"""Pictures for pyTooling #872: polyline routes crossing a neighbour box. Run with PYTHONPATH=<dev or #872 tree> <out dir> [--probe]."""
import sys
from pathlib import Path

from pyTooling.Graph                         import Graph, Vertex
from pyTooling.Graph.Layout                  import LayoutDirection, GraphLayout
from pyTooling.Graph.Layout.Layered          import LayeredLayout, EdgeRouting
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder
from pyTooling.Cartesian2D                   import Point2D
from pyTooling.Cartesian2D.Drawing           import Circle, Fill, RGBAColor
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
RED = RGBAColor(200, 0, 0)


def fan(count: int) -> Graph:
	graph = Graph()
	center = Vertex(vertexID="c", graph=graph)
	for number in range(count):
		center.EdgeToVertex(Vertex(vertexID=f"v{number}", graph=graph))
	return graph


def crossings(layout: GraphLayout) -> list[Point2D]:
	"""Points, where a route segment enters a box other than its own two ends' boxes (Liang-Barsky clipping)."""
	marks = []
	for route in layout.Routes:
		ends = {route.Edge.Source, route.Edge.Destination}
		points = list(route.Points)
		for start, end in zip(points, points[1:]):
			for placement in layout.Placements:
				if placement.Vertex in ends:
					continue
				box = placement.BoundingBox
				low, high = 0.0, 1.0
				dx, dy = end.X - start.X, end.Y - start.Y
				ok = True
				for p, q in ((-dx, start.X - box.MinX - 1e-6), (dx, box.MaxX - 1e-6 - start.X), (-dy, start.Y - box.MinY - 1e-6), (dy, box.MaxY - 1e-6 - start.Y)):
					if p == 0:
						if q < 0:
							ok = False
					else:
						t = q / p
						if p < 0:
							low = max(low, t)
						else:
							high = min(high, t)
				if ok and low < high:
					marks.append(Point2D(start.X + low * dx, start.Y + low * dy))
	return marks


CASES = {
	"tb-fan8-labels":  dict(count=8,  direction=LayoutDirection.TopToBottom, label=lambda v: v.ID if v.ID in ("c", "v0", "v7") else f"{v.ID}\n\n"),
	"tb-fan12-labels": dict(count=12, direction=LayoutDirection.TopToBottom, label=lambda v: v.ID if v.ID in ("c", "v0", "v11") else f"{v.ID}\n\n"),
}

for name, case in CASES.items():
	layout = LayeredLayout(direction=case["direction"], edgeRouting=EdgeRouting.Polyline, label=case["label"]).Compute(fan(case["count"]))
	marks = crossings(layout)
	print(f"{name}: {len(marks)} crossing(s)")
	if "--probe" in sys.argv:
		continue
	builder = CanvasBuilder()
	canvas =  builder.Build(layout)
	box =     layout.BoundingBox
	dx =      builder._margin - box.MinX
	dy =      builder._margin - box.MinY
	for point in marks:
		Circle(Point2D(point.X + dx, point.Y + dy), 2.5, fill=Fill(RED), parent=canvas)
	MatplotlibRenderer(canvas, dpi=200).Write(OUT / f"{name}.png")
