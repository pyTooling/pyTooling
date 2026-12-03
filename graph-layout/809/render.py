"""Pictures for pyTooling #809, Q1.1, Q1.2 and Q4.2. Run with PYTHONPATH=<#755 tree, with or without the Q1.1 fix> <out dir>."""
import sys
from pathlib import Path

from pyTooling.Graph                         import Graph, Vertex
from pyTooling.Graph.Layout                  import LayoutDirection, Port, PortSide, GraphLayout, VertexPlacement, PortPlacement, EdgeRoute
from pyTooling.Graph.Layout.Layered          import LayeredLayout
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder
from pyTooling.Cartesian2D                   import Point2D
from pyTooling.Cartesian2D.Drawing           import Circle, Fill, RGBAColor
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
RED = RGBAColor(200, 0, 0)


def write(name: str, layout: GraphLayout, captions: list[str], marks: list = ()) -> None:
	builder = CanvasBuilder()
	canvas =  builder.Build(layout)
	box =     layout.BoundingBox
	dx =      builder._margin - box.MinX
	dy =      builder._margin - box.MinY
	for point in marks:
		Circle(Point2D(point.X + dx, point.Y + dy), 2.5, fill=Fill(RED), parent=canvas)
	print(name, "|", " / ".join(captions))
	MatplotlibRenderer(canvas, dpi=200).Write(OUT / f"{name}.png")


def inout() -> tuple[Graph, Vertex]:
	"""A drives B.io; B.io drives C and D - an inout pin used in both directions."""
	graph = Graph()
	a = Vertex(vertexID="A", graph=graph)
	b = Vertex(vertexID="B", graph=graph)
	c = Vertex(vertexID="C", graph=graph)
	d = Vertex(vertexID="D", graph=graph)
	a.EdgeToVertex(b)
	b.EdgeToVertex(c)
	b.EdgeToVertex(d)
	return graph, b


def fan() -> tuple[Graph, Vertex]:
	"""S.y drives T1, T2, T3 (T2 straight below, T1 and T3 aside)."""
	graph = Graph()
	s = Vertex(vertexID="S", graph=graph)
	for name in ("T1", "T2", "T3"):
		s.EdgeToVertex(Vertex(vertexID=name, graph=graph))
	return graph, s


# Q1.1: inout port 'io' on the south side of B, with mergeEdges
graph, b = inout()
layout = LayeredLayout(
	mergeEdges=True, ports=lambda v: {"io": Port(PortSide.South)} if v is b else None, edgePort=lambda v, e: "io" if v is b else None
).Compute(graph)
write("q1.1-inout-merged", layout, [f"Q1.1: B.io (south) used in both directions, mergeEdges=True"], [layout.GetPlacement(b).Ports["io"].Position])

# Q1.2: named port 'y' shared by three edges, without and with mergeEdges
for merge in (False, True):
	graph, s = fan()
	layout = LayeredLayout(
		mergeEdges=merge, ports=lambda v: {"y": Port(PortSide.South)} if v is s else None, edgePort=lambda v, e: "y" if v is s else None
	).Compute(graph)
	write(f"q1.2-shared-merge-{merge}", layout, [f"Q1.2: S.y shared by 3 edges, mergeEdges={merge}"], [layout.GetPlacement(s).Ports["y"].Position])

# Q4.2: hand-built routes from the named port 'q' on the east side of A
graph = Graph()
a =     Vertex(vertexID="A", graph=graph)
b =     Vertex(vertexID="B", graph=graph)
edge =  a.EdgeToVertex(b)
computed = LayeredLayout(ports=lambda v: {"q": Port(PortSide.East)} if v is a else None, edgePort=lambda v, e: "q" if v is a else None).Compute(graph)


def handBuilt(points: list[Point2D]) -> tuple[GraphLayout, EdgeRoute]:
	layout = GraphLayout(graph, computed.Direction, computed.Font)
	ports =  {}
	for placement in computed.Placements:
		copy = VertexPlacement(placement.Vertex, placement.Label, placement.BoundingBox, placement.Rank, placement.Order, parent=layout)
		if placement.Ports is not None:
			for port in placement.Ports.values():
				ports[port.Name] = PortPlacement(port.Name, port.Side, Point2D(port.Position.X, port.Position.Y), parent=copy)
	route = EdgeRoute(edge, points, sourcePort=ports["q"], destinationPort=None, parent=layout)
	return layout, route


port = computed.GetPlacement(a).Ports["q"].Position
original = computed.GetRoute(edge)
write("q4.2-0-computed", computed, [f"Q4.2 reference: computed route, SourceSide={original.SourceSide.name}, SourcePort=q (east)"], [port])

# case 1: starts at the port, but heads down along the box border
end = original.End
layout, route = handBuilt([Point2D(port.X, port.Y), Point2D(port.X, end.Y - 10), Point2D(end.X, end.Y - 10), Point2D(end.X, end.Y)])
write("q4.2-1-heading", layout, [
	"Q4.2 case 1: starts at q, first line heads down",
	f"(a) SourceSide={route.SourceSide.name} (from the first line), SourcePort=q",
	"(b) SourceSide=East (from the port)"
], [port])

# case 2: claims port q, but starts at the bottom of A
box = computed.GetPlacement(a).BoundingBox
layout, route = handBuilt([Point2D(box.Center.X, box.MaxY), Point2D(end.X, end.Y)] if abs(box.Center.X - end.X) < 1e-6 else
	[Point2D(box.Center.X, box.MaxY), Point2D(box.Center.X, end.Y - 10), Point2D(end.X, end.Y - 10), Point2D(end.X, end.Y)])
write("q4.2-2-elsewhere", layout, [
	"Q4.2 case 2: SourcePort=q, but the route starts at A's bottom",
	f"(a) accepted: SourceSide={route.SourceSide.name}, SourcePort=q (red dot)",
	"(b) LayoutError: Start isn't the port's position"
], [port])
print("written", sorted(p.name for p in OUT.iterdir()))
