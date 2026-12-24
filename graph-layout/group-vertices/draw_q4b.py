"""Render the Q4 example with the name compartment (Q4 b) per direction, with vertexCorner=ArcCorner(6)."""
from pathlib import Path

import pyTooling.Graph.Layout
print(pyTooling.Graph.Layout.__file__)

from pyTooling.Cartesian2D                   import ArcCorner
from pyTooling.Graph                         import Graph, Vertex
from pyTooling.Graph.Layout                  import LayoutDirection
from pyTooling.Graph.Layout.Layered          import LayeredLayout
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer, MatplotlibFormat

OUT = Path(__file__).parent

for direction in LayoutDirection:
	graph = Graph()
	v = {name: Vertex(vertexID=name, value=name, graph=graph) for name in ("Idle", "Busy", "A", "B")}
	for s, d, label in (("Idle", "Busy", "go"), ("Busy", "A", "enter"), ("A", "B", None), ("B", "Busy", "leave"), ("Busy", "Idle", "done")):
		v[s].EdgeToVertex(v[d], edgeValue=label)
	layout = LayeredLayout(
		direction=direction,
		label=lambda vertex: vertex.Value,
		edgeLabel=lambda edge: edge.Value,
		group=lambda vertex: "Busy" if vertex.ID in ("Busy", "A", "B") else None,
		groupVertex=lambda vertex: vertex.ID == "Busy",
	).Compute(graph)
	group = layout.GetGroup("Busy")
	print(direction.name, group.BoundingBox, group.Header)
	canvas = CanvasBuilder(margin=10, vertexCorner=ArcCorner(6)).Build(layout)
	(OUT / f"q4b-{direction.name}.png").write_bytes(MatplotlibRenderer(canvas).Render(MatplotlibFormat.PNG))
