"""#925 Q8 variants: (a) separator in every group with a vertex, (b) only where an edge ends at it on the top side."""
from pathlib import Path

import pyTooling.Graph.Layout
print(pyTooling.Graph.Layout.__file__)

from pyTooling.Graph                         import Graph, Vertex
from pyTooling.Graph.Layout.Layered          import LayeredLayout
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder
from pyTooling.Cartesian2D                   import ArcCorner
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer, MatplotlibFormat

OUT = Path(__file__).parent
MEMBERS = {"Busy": ("Busy", "A", "B"), "Error": ("Error", "X", "Y")}

for variant in ("a", "b"):
	graph = Graph()
	v = {n: Vertex(vertexID=n, value=n, graph=graph) for n in ("Idle", "Busy", "A", "B", "Error", "X", "Y")}
	for s, d, label in (
		("Idle", "Busy", "go"), ("Busy", "A", "enter"), ("A", "B", None), ("B", "Idle", "done"),
		("Idle", "Error", "fail"), ("X", "Y", None), ("Error", "Idle", "reset")
	):
		v[s].EdgeToVertex(v[d], edgeValue=label)
	layout = LayeredLayout(
		label=lambda vertex: vertex.Value,
		edgeLabel=lambda edge: edge.Value,
		group=lambda vertex: next((g for g, m in MEMBERS.items() if vertex.ID in m), None),
		groupVertex=lambda vertex: vertex.ID in MEMBERS,
	).Compute(graph)
	if variant == "b":
		layout.GetGroup("Error")._header = None  # no edge between 'Error' and a member: no separator, same box
	canvas = CanvasBuilder(margin=10, vertexCorner=ArcCorner(6)).Build(layout)
	(OUT / f"q8-{variant}.png").write_bytes(MatplotlibRenderer(canvas).Render(MatplotlibFormat.PNG))
