"""#925 Q9 variants: (a) header = label + font size, box grows; (b) old box, separator between label and content.

(a) runs with the PR head, (b) with a patched copy of it (tree-q9b: old top margin, header to the middle); argument: a|b.
"""
import sys
from pathlib import Path

import pyTooling.Graph.Layout
print(pyTooling.Graph.Layout.__file__)

from pyTooling.Cartesian2D                   import ArcCorner, Point2D
from pyTooling.Cartesian2D.Drawing           import LineSegment2D
from pyTooling.Graph                         import Graph, Vertex
from pyTooling.Graph.Layout.Layered          import LayeredLayout
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer, MatplotlibFormat

OUT =     Path(__file__).parent
variant = sys.argv[1]
MARGIN =  10

for padding in (10, 3):
	graph = Graph()
	v = {n: Vertex(vertexID=n, value=n, graph=graph) for n in ("Idle", "Busy", "A", "B")}
	for s, d, label in (("Idle", "Busy", "go"), ("Busy", "A", "enter"), ("A", "B", None), ("B", "Busy", "leave"), ("Busy", "Idle", "done")):
		v[s].EdgeToVertex(v[d], edgeValue=label)
	layouter = LayeredLayout(
		label=lambda vertex: vertex.Value,
		edgeLabel=lambda edge: edge.Value,
		group=lambda vertex: "Busy" if vertex.ID in ("Busy", "A", "B") else None,
		groupVertex=lambda vertex: vertex.ID == "Busy",
		groupPadding=padding,
	)
	layout =  layouter.Compute(graph)
	builder = CanvasBuilder(margin=MARGIN, vertexCorner=ArcCorner(6))
	canvas =  builder.Build(layout)
	group =   layout.GetGroup("Busy")
	box =     group.BoundingBox
	print(variant, padding, box)
	(OUT / f"q9-{variant}-padding{padding}.png").write_bytes(MatplotlibRenderer(canvas).Render(MatplotlibFormat.PNG))
