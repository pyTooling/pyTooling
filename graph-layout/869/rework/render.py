"""
Pictures for pyTooling #869 (rework): a vertex is one Rectangle with its label and its ports.

Run: PYTHONPATH=<worktree>:<this dir> python3 render.py <out dir>
"""
import sys
from math    import hypot, sqrt
from pathlib import Path

from pyTooling.Graph                         import Graph, Vertex
from pyTooling.Graph.Layout                  import LayoutDirection, Port as LayoutPort, PortSide
from pyTooling.Graph.Layout.Layered          import LayeredLayout
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder
from pyTooling.Cartesian2D                   import Point2D, Offset2D, Size2D, Vector2D, LineSegment2D, ArcSegment2D
from pyTooling.Cartesian2D.Shapes            import Port
from pyTooling.Cartesian2D.Groups            import Canvas2D, Group2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing           import Circle, Fill, Font, LineStyle, Path as DrawnPath, Polygon, Polyline, \
                                                Rectangle, RGBAColor, Square, Stroke, Text, TextAlignment, VerticalAnchor
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer

from q2measure                               import OptionC, exactGraph

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

BLACK =  RGBAColor(0, 0, 0)
WHITE =  RGBAColor(255, 255, 255)
GREY =   RGBAColor(140, 140, 140)
RED =    RGBAColor(200, 0, 0)
BLUE =   RGBAColor(0, 80, 200)
GREEN =  RGBAColor(0, 140, 60)
BOXES =  RGBAColor(225, 238, 255)

DIRECTIONS = {PortSide.North: Vector2D(0, -1), PortSide.East: Vector2D(1, 0), PortSide.South: Vector2D(0, 1), PortSide.West: Vector2D(-1, 0)}


def write(canvas: Canvas2D, name: str) -> None:
	MatplotlibRenderer(canvas, dpi=200).Write(OUT / f"{name}.png")
	print(f"written {name}.png")


def text(parent, x, y, content, *, size=6.0, color=BLACK, align=TextAlignment.Left, anchor=VerticalAnchor.Middle):
	Text(Point2D(x, y), content, font=Font("sans-serif", size), alignment=align, anchor=anchor, fill=Fill(color), parent=parent)


def dot(parent, x, y, color, radius=1.6):
	Circle(Point2D(x, y), radius, fill=Fill(color), parent=parent)


def arrow(parent, x0, y0, x1, y1, color, width=0.7, head=4.0):
	dx, dy = x1 - x0, y1 - y0
	length = hypot(dx, dy)
	ux, uy = dx / length, dy / length
	bx, by = x1 - ux * head, y1 - uy * head
	Polyline([Point2D(x0, y0), Point2D(bx, by)], stroke=Stroke(width, color), parent=parent)
	half = head / 3
	Polygon((Point2D(x1, y1), Point2D(bx - uy * half, by + ux * half), Point2D(bx + uy * half, by - ux * half)), fill=Fill(color), parent=parent)


def framed(canvas: Canvas2D, title: str, below: float = 0.0, pad: float = 4.0, top: float = 18.0) -> Canvas2D:
	"""Put a canvas below a title; its area is its size united with its decorated drawing, plus room below."""
	box = canvas.DecoratedBoundingBox
	minX, minY = min(0, box.MinX), min(0, box.MinY)
	maxX, maxY = max(canvas.Size.Width, box.MaxX), max(canvas.Size.Height + below, box.MaxY)
	width = max(maxX - minX, len(title) * 7 * 0.55) + 2 * pad
	result = Canvas2D(YAxisDirection.Down, Size2D(width, maxY - minY + top + 2 * pad))
	group = Group2D(Offset2D(pad - minX, top + pad - minY), parent=result)
	for child in tuple(canvas.Children):
		child.Parent = group
	text(result, width / 2, top - 5, title, size=7, align=TextAlignment.Center, anchor=VerticalAnchor.Bottom)
	return result


def legend(canvas: Canvas2D, lines, y, x=4.0, size=5.5) -> None:
	for number, (content, color) in enumerate(lines):
		text(canvas, x, y + number * size * 1.4, content, size=size, color=color, anchor=VerticalAnchor.Top)


def shapesOf(canvas: Canvas2D) -> dict:
	children = canvas.Children
	if len(children) == 1 and isinstance(children[0], Group2D) and children[0].Value is None:
		children = children[0].Children
	return {child.Value: child for child in children if isinstance(child.Value, Vertex)}


def edgeGroupsOf(canvas: Canvas2D) -> dict:
	children = canvas.Children
	if len(children) == 1 and isinstance(children[0], Group2D) and children[0].Value is None:
		children = children[0].Children
	return {child.Value: child for child in children if isinstance(child, Group2D) and child.Value is not None}


# ---------------------------------------------------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------------------------------------------------
class PinBuilder(CanvasBuilder):
	"""Block diagram: a black square + the pin's name at each named port, a small open circle at each other edge end."""

	def _VertexFill(self, placement):
		return Fill(BOXES)

	def _PortMarker(self, placement, portID, side):
		if placement.Ports is not None and portID in placement.Ports:
			pin =  Square(Point2D(-2.5, -2.5), Point2D(2.5, -2.5), Point2D(2.5, 2.5), Point2D(-2.5, 2.5), fill=Fill(BLACK))
			inward = -DIRECTIONS[side].XOffset
			name = Text(
				Point2D(inward * 5, 0), portID, font=Font("sans-serif", 6),
				alignment=TextAlignment.Left if inward > 0 else TextAlignment.Right, anchor=VerticalAnchor.Middle
			)
			return Group2D(None, (pin, name))

		return Circle(Point2D(0, 0), 2, stroke=Stroke(0.6, BLUE), fill=Fill(WHITE))


class RoundedBuilder(PinBuilder):
	"""A derived builder replacing the rectangle by a rounded rectangle: a closed Path of 4 lines and 4 arcs.

	The label is copied. The path's reference point is its start point (r, 0) relative to the box' corner, not the corner
	itself, so the ports are copied with their offsets moved by (-r, 0).
	"""

	def _DrawVertex(self, placement, edgeEnds, layout, xOffset, yOffset):
		rectangle = super()._DrawVertex(placement, edgeEnds, layout, xOffset, yOffset)
		box = rectangle.BoundingBox
		x0, y0, x1, y1 = box.MinX, box.MinY, box.MaxX, box.MaxY
		r, s = 8.0, 8.0 * (1 - sqrt(0.5))
		P = Point2D
		segments = (
			LineSegment2D(P(x0 + r, y0), P(x1 - r, y0)),
			ArcSegment2D(P(x1 - r, y0), P(x1, y0 + r), arcPoint=P(x1 - s, y0 + s)),
			LineSegment2D(P(x1, y0 + r), P(x1, y1 - r)),
			ArcSegment2D(P(x1, y1 - r), P(x1 - r, y1), arcPoint=P(x1 - s, y1 - s)),
			LineSegment2D(P(x1 - r, y1), P(x0 + r, y1)),
			ArcSegment2D(P(x0 + r, y1), P(x0, y1 - r), arcPoint=P(x0 + s, y1 - s)),
			LineSegment2D(P(x0, y1 - r), P(x0, y0 + r)),
			ArcSegment2D(P(x0, y0 + r), P(x0 + r, y0), arcPoint=P(x0 + s, y0 + s)),
		)
		shift = Offset2D(-r, 0)
		ports = [
			Port(port.ID, port.Offset + shift, direction=port.Direction, marker=None if port.Marker is None else port.Marker.Copy())
			for port in rectangle.Ports.values()
		]
		return DrawnPath(
			segments, closed=True, stroke=Stroke(1, BLACK), fill=Fill(RGBAColor(225, 250, 225)),
			labels=rectangle._CopyLabels(), ports=ports, value=rectangle.Value
		)


class FramesBuilder(CanvasBuilder):
	def _VertexFill(self, placement):
		return Fill(BOXES)


class FramesBuilderC(OptionC):
	def _VertexFill(self, placement):
		return Fill(BOXES)


# ---------------------------------------------------------------------------------------------------------------------
# Graphs
# ---------------------------------------------------------------------------------------------------------------------
def blockDiagram():
	graph = Graph()
	cpu =  Vertex(vertexID="cpu", graph=graph)
	mem =  Vertex(vertexID="mem", graph=graph)
	uart = Vertex(vertexID="uart", graph=graph)
	cpu.EdgeToVertex(mem, edgeID="addr", keyValuePairs={"signal": "addr"})
	cpu.EdgeToVertex(mem, edgeID="wdata", keyValuePairs={"signal": "wdata"})
	mem.EdgeToVertex(cpu, edgeID="rdata", keyValuePairs={"signal": "rdata"})
	uart.EdgeToVertex(cpu, edgeID="irq", keyValuePairs={"signal": "irq"})
	pins = {
		cpu: {"addr": LayoutPort(PortSide.East), "wdata": LayoutPort(PortSide.East), "rdata": LayoutPort(PortSide.West), "irq": LayoutPort(PortSide.West), "rst": LayoutPort(PortSide.West)},
		mem: {"addr": LayoutPort(PortSide.West), "wdata": LayoutPort(PortSide.West), "rdata": LayoutPort(PortSide.East)},
	}
	return LayeredLayout(
		direction=LayoutDirection.LeftToRight,
		font=Font("sans-serif", 9),
		portSpacing=14,
		ports=pins.get,
		edgePort=lambda vertex, edge: edge["signal"] if vertex in pins else None,
		label=lambda vertex: f"\n\n        {vertex.ID}        \n\n" if vertex in pins else vertex.ID
	).Compute(graph)


def framesGraph():
	graph = Graph()
	a = Vertex(vertexID="a", graph=graph)
	a.EdgeToVertex(Vertex(vertexID="b", graph=graph), edgeID="ab")
	a.EdgeToVertex(Vertex(vertexID="c", graph=graph), edgeID="ac")
	return LayeredLayout(font=Font("sans-serif", 10), vertexSpacing=50, label=lambda vertex: f"vertex {vertex.ID}").Compute(graph)


def fmt(x, y) -> str:
	return f"({x:g}, {y:g})"


# ---------------------------------------------------------------------------------------------------------------------
# Block diagram and the rounded derived builder
# ---------------------------------------------------------------------------------------------------------------------
layout = blockDiagram()
canvas = PinBuilder(margin=12).Build(layout)
for shape in shapesOf(canvas).values():
	assert isinstance(shape, Rectangle) and shape.Labels is not None
write(canvas, "pins")

layout = blockDiagram()
canvas = RoundedBuilder(margin=12).Build(layout)
for vertex, shape in shapesOf(canvas).items():
	assert isinstance(shape, DrawnPath)
for edge, group in edgeGroupsOf(canvas).items():
	route = layout.GetRoute(edge)
	shapes = shapesOf(canvas)
	source = shapes[edge.Source].Ports[(edge, "source") if route.SourcePort is None else route.SourcePort.Name].AbsolutePosition
	start = group.Children[0].Points[0]
	assert (source.X, source.Y) == (start.X, start.Y)
write(canvas, "rounded")


# ---------------------------------------------------------------------------------------------------------------------
# Q2: frames of the new model
# ---------------------------------------------------------------------------------------------------------------------
MARGIN = 30


def annotate(canvas: Canvas2D, layout, groupOffset) -> None:
	"""Vertex a's rectangle (reference point), its port of edge 'ac', edge 'ac's group origin."""
	box =     layout.BoundingBox
	shiftX =  MARGIN - box.MinX
	shiftY =  MARGIN - box.MinY
	vertex =  layout.Placements[0].Vertex
	edge =    next(route.Edge for route in layout.Routes if route.Edge.ID == "ac")
	shape =   shapesOf(canvas)[vertex]
	port =    shape.Ports[(edge, "source")]
	eGroup =  edgeGroupsOf(canvas)[edge]
	gx, gy =  groupOffset
	ref =     shape.Points[0].Absolute
	local =   shape.Points[0]
	pa =      port.AbsolutePosition
	start =   eGroup.Children[0].Points[0]
	second =  eGroup.Children[0].Points[1]

	w, h = box.MaxX - box.MinX, box.MaxY - box.MinY
	Rectangle(Point2D(shiftX, shiftY), Point2D(shiftX + w, shiftY), Point2D(shiftX + w, shiftY + h), Point2D(shiftX, shiftY + h), stroke=Stroke(0.6, GREY, LineStyle.Dashed), parent=canvas)
	if (gx, gy) != (0, 0):
		arrow(canvas, 0, 0, gx, gy, GREEN, width=1.4, head=5)
		dot(canvas, gx, gy, GREEN, 2.2)
	arrow(canvas, gx, gy, ref.X, ref.Y, RED)
	dot(canvas, ref.X, ref.Y, RED)
	arrow(canvas, ref.X, ref.Y, pa.X, pa.Y, BLUE)
	dot(canvas, pa.X, pa.Y, BLUE)
	dot(canvas, 0, 0, BLACK, 2)

	lines = [
		("black dot: canvas (0, 0)", BLACK),
		(f"grey dashed: the layout's bounding box, at the margin shift {fmt(shiftX, shiftY)}", GREY),
	]
	if (gx, gy) != (0, 0):
		lines.append((f"green: the one Group2D's Offset {fmt(gx, gy)} = the margin shift; it holds all rectangles and edge groups", GREEN))
		lines.append((f"red: vertex a's Rectangle, ReferencePoint (first corner) {fmt(local.X, local.Y)} in the group = layout coordinates", RED))
	else:
		lines.append((f"red: vertex a's Rectangle on the canvas, ReferencePoint (first corner) {fmt(ref.X, ref.Y)}", RED))
	lines.append((f'blue: Port.Offset {fmt(port.Offset.XOffset, port.Offset.YOffset)} of port (ac, "source"); AbsolutePosition {fmt(pa.X, pa.Y)}', BLUE))
	lines.append((f"edge ac's line: Points[0] {fmt(start.X, start.Y)} (copy of the port), Points[1] {fmt(second.X, second.Y)}", BLACK))
	legend(canvas, lines, y=shiftY + h + 12)


frameLayout = framesGraph()
canvas = FramesBuilder(margin=MARGIN).Build(frameLayout)
annotate(canvas, frameLayout, (0, 0))
example = [
	("test_Exact graph, TopToBottom, edge 0 -> 2: port at layout x = 348.7999999999998, margin shift x = 7.7 - minX", BLACK),
	("(a) Port.Offset.x = p - box.MinX = 127.80000000000001;   port x = 356.4999999999998,  Points[1].x = p + shift = 356.49999999999983: slanted", RED),
	("(b) Points[0].x = p + shift = 356.49999999999983, port x = 356.4999999999998: line end off its port", RED),
	("(d) Points[1].x := port x = 356.4999999999998: axis-parallel, the copy moves the route point", BLUE),
	("(e) Port.Offset.x = (p + shift) - (box.MinX + shift) = 127.80000000000004;   port x = Points[1].x = 356.49999999999983", GREEN),
]
legend(canvas, example, y=canvas.Size.Height + 30, size=5)
write(framed(canvas, "(a), (b), (d), (e): each vertex a Rectangle on the canvas, each edge a Group2D at the canvas' origin", below=72), "q2-frames")

frameLayout = framesGraph()
box =         frameLayout.BoundingBox
canvas =      FramesBuilderC(margin=MARGIN).Build(frameLayout)
annotate(canvas, frameLayout, (MARGIN - box.MinX, MARGIN - box.MinY))
write(framed(canvas, "(c): one Group2D at the margin shift, rectangles and edges in the layout's coordinates", below=50), "q2-frames-c")
