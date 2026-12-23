"""Render the group-vertex drawings: the prototype statemachine and the edge cases."""
from pathlib import Path
from sys     import argv

from pyTooling.Graph                         import Graph, Vertex
from pyTooling.Graph.Layout                  import LayoutDirection
from pyTooling.Graph.Layout.Layered          import LayeredLayout
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer, MatplotlibFormat

import pyTooling.Graph.Layout
print(pyTooling.Graph.Layout.__file__)

OUT = Path("/work/_scratchpad/agents/layout-group-vertices")


def render(name, graph, **settings):
	layout = LayeredLayout(
		label=lambda vertex: vertex.Value,
		edgeLabel=lambda edge: edge.Value,
		**settings
	).Compute(graph)
	canvas = CanvasBuilder(margin=10).Build(layout)
	(OUT / f"{name}.png").write_bytes(MatplotlibRenderer(canvas).Render(MatplotlibFormat.PNG))
	return layout


def plain(edges, groups, frames, vertexIDs=None):
	graph = Graph()
	names = vertexIDs or list(dict.fromkeys(name for edge in edges for name in edge[:2]))
	vertices = {name: Vertex(vertexID=name, value=name, graph=graph) for name in names}
	for source, destination, *label in edges:
		vertices[source].EdgeToVertex(vertices[destination], edgeValue=label[0] if label else None)
	return graph, dict(group=lambda vertex: groups.get(vertex.ID, None), groupVertex=lambda vertex: vertex.ID in frames)

# The prototype's statemachine (pyTooling #924 Q13): Busy is a composite state around Address and Data.
g, s = plain([("Idle", "Busy", "start = '1'"), ("Busy", "Idle", "done = '1'"), ("Address", "Data"), ("Data", "Address")],
	{"Busy": "Busy", "Address": "Busy", "Data": "Busy"}, {"Busy"}, ["Idle", "Busy", "Address", "Data"])
render("statemachine", g, **s)

# Edge cases.
g, s = plain([("Idle", "Busy", "go"), ("Busy", "A", "enter"), ("A", "B"), ("B", "Busy", "leave"), ("Busy", "Idle", "done")],
	{"Busy": "Busy", "A": "Busy", "B": "Busy"}, {"Busy"})
render("internal", g, **s)
g, s = plain([("Idle", "Busy"), ("Busy", "Busy", "tick"), ("A", "B"), ("Busy", "Idle")],
	{"Busy": "Busy", "A": "Busy", "B": "Busy"}, {"Busy"})
render("selfloop", g, **s)
g, s = plain([("Idle", "Outer"), ("Outer", "Inner", "deep"), ("Inner", "X"), ("X", "Y"), ("Y", "Idle", "abort"), ("Inner", "Outer")],
	{"Outer": "Outer", "Inner": "Outer/Inner", "X": "Outer/Inner", "Y": "Outer"}, {"Outer", "Inner"})
render("nested", g, **s)
g, s = plain([("Idle", "Empty", "go"), ("Empty", "Idle", "back")], {"Empty": "Empty with a long label"}, {"Empty"})
render("empty", g, **s)
for direction in LayoutDirection:
	g, s = plain([("Idle", "Busy", "go"), ("Busy", "A", "enter"), ("A", "B"), ("B", "Busy", "leave"), ("Busy", "Idle", "done")],
		{"Busy": "Busy", "A": "Busy", "B": "Busy"}, {"Busy"})
	render(f"direction-{direction.name}", g, direction=direction, **s)

# The prototype's statemachine, left to right.
g, s = plain([("Idle", "Busy", "start = '1'"), ("Busy", "Idle", "done = '1'"), ("Address", "Data"), ("Data", "Address")],
	{"Busy": "Busy", "Address": "Busy", "Data": "Busy"}, {"Busy"}, ["Idle", "Busy", "Address", "Data"])
render("statemachine-LeftToRight", g, direction=LayoutDirection.LeftToRight, **s)

# Named ports on the group's vertex: 'in' on the west, 'out' on the east side of the frame.
from pyTooling.Graph.Layout import Port, PortSide
g, s = plain([("Idle", "Busy", "go"), ("Busy", "Idle", "done"), ("A", "B")], {"Busy": "Busy", "A": "Busy", "B": "Busy"}, {"Busy"})
pins = {"in": Port(PortSide.West), "out": Port(PortSide.East)}
render(
	"namedports", g,
	ports=lambda vertex: pins if vertex.ID == "Busy" else None,
	edgePort=lambda vertex, edge: ("in" if edge.Source.ID == "Idle" else "out") if vertex.ID == "Busy" else None,
	**s
)
