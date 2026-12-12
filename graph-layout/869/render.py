"""Pictures for pyTooling #869: ports of the canvas' vertex groups. Run with PYTHONPATH=<#869 tree> <out dir>."""
import sys
from math  import hypot, sqrt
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

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

BLACK =  RGBAColor(0, 0, 0)
WHITE =  RGBAColor(255, 255, 255)
GREY =   RGBAColor(140, 140, 140)
RED =    RGBAColor(200, 0, 0)
BLUE =   RGBAColor(0, 80, 200)
GREEN =  RGBAColor(0, 140, 60)
YELLOW = RGBAColor(255, 200, 0)
BOXES =  RGBAColor(225, 238, 255)

DIRECTIONS = {PortSide.North: Vector2D(0, -1), PortSide.East: Vector2D(1, 0), PortSide.South: Vector2D(0, 1), PortSide.West: Vector2D(-1, 0)}
SIDES =      {(v.XOffset, v.YOffset): side for side, v in DIRECTIONS.items()}


def sideOf(port: Port) -> PortSide:
	return SIDES[(port.Direction.XOffset, port.Direction.YOffset)]


def write(canvas: Canvas2D, name: str) -> None:
	MatplotlibRenderer(canvas, dpi=200).Write(OUT / f"{name}.png")
	print(f"written {name}.png")


# ---------------------------------------------------------------------------------------------------------------------
# Drawing helpers (annotations)
# ---------------------------------------------------------------------------------------------------------------------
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


def panels(items, gap=16.0, top=18.0, pad=4.0) -> Canvas2D:
	"""Put several canvases side by side, each with a title above it; a canvas' area is its size united with its drawing."""
	areas = []
	for title, canvas in items:
		box = canvas.DecoratedBoundingBox
		minX, minY = min(0, box.MinX), min(0, box.MinY)
		maxX, maxY = max(canvas.Size.Width, box.MaxX), max(canvas.Size.Height, box.MaxY)
		areas.append((minX, minY, max(maxX - minX, len(title) * 7 * 0.55), maxY - minY))
	width =  sum(area[2] for area in areas) + gap * (len(items) - 1) + 2 * pad
	height = max(area[3] for area in areas) + top + 2 * pad
	result = Canvas2D(YAxisDirection.Down, Size2D(width, height))
	x = pad
	for (title, canvas), (minX, minY, w, h) in zip(items, areas):
		group = Group2D(Offset2D(x - minX, top + pad - minY), parent=result)
		for child in tuple(canvas.Children):
			child.Parent = group
		if len(items) > 1:
			Rectangle(Point2D(x, top + pad), Point2D(x + w, top + pad), Point2D(x + w, top + pad + h), Point2D(x, top + pad + h), stroke=Stroke(0.4, GREY, LineStyle.Dotted), parent=result)
		text(result, x + w / 2, top - 5, title, size=7, align=TextAlignment.Center, anchor=VerticalAnchor.Bottom)
		x += w + gap
	return result


def legend(canvas: Canvas2D, lines, y=None, x=4.0, size=5.5) -> None:
	"""Write colored lines below the canvas' area."""
	y = canvas.Size.Height + 4 if y is None else y
	for number, (content, color) in enumerate(lines):
		text(canvas, x, y + number * size * 1.4, content, size=size, color=color, anchor=VerticalAnchor.Top)


def groupsOf(canvas: Canvas2D) -> dict:
	return {child.Value: child for child in canvas.Children if isinstance(child.Value, Vertex)}


def edgeGroupsOf(canvas: Canvas2D) -> dict:
	return {child.Value: child for child in canvas.Children if isinstance(child, Group2D) and not isinstance(child.Value, Vertex) and child.Value is not None}


def idText(portID) -> str:
	return portID if isinstance(portID, str) else f'({portID[0].ID}, "{portID[1]}")'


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
	"""Q1 (a): a derived builder replacing the rectangle by a rounded rectangle; the group's ports stay as they are."""

	def _DrawVertex(self, placement, edgeEnds, layout, xOffset, yOffset):
		group = super()._DrawVertex(placement, edgeEnds, layout, xOffset, yOffset)
		rectangle, label = group.Children
		w, h = placement.BoundingBox.Width, placement.BoundingBox.Height
		r, s = 8.0, 8.0 * (1 - sqrt(0.5))
		P = Point2D
		segments = (
			LineSegment2D(P(r, 0), P(w - r, 0)),
			ArcSegment2D(P(w - r, 0), P(w, r), arcPoint=P(w - s, s)),
			LineSegment2D(P(w, r), P(w, h - r)),
			ArcSegment2D(P(w, h - r), P(w - r, h), arcPoint=P(w - s, h - s)),
			LineSegment2D(P(w - r, h), P(r, h)),
			ArcSegment2D(P(r, h), P(0, h - r), arcPoint=P(s, h - s)),
			LineSegment2D(P(0, h - r), P(0, r)),
			ArcSegment2D(P(0, r), P(r, 0), arcPoint=P(s, s)),
		)
		shape = DrawnPath(segments, closed=True, stroke=Stroke(1, BLACK), fill=Fill(RGBAColor(225, 250, 225)))
		group.RemoveChild(rectangle)
		group.RemoveChild(label)
		group.AddChild(shape)
		group.AddChild(label)
		return group


class HighlightBuilder(CanvasBuilder):
	"""Q1 draw order: a large yellow disc at each port, so it overlaps the label."""

	def _VertexFill(self, placement):
		return Fill(BOXES)

	def _PortMarker(self, placement, portID, side):
		return Circle(Point2D(0, 0), 9, stroke=Stroke(0.8, BLACK), fill=Fill(YELLOW))


class EndsBuilder(CanvasBuilder):
	"""Q3: a semi-transparent disc at each edge end, so stacked ports show darker."""

	def _VertexFill(self, placement):
		return Fill(BOXES)

	def _PortMarker(self, placement, portID, side):
		return Circle(Point2D(0, 0), 4, fill=Fill(RGBAColor(200, 0, 0, 0.2)))


class OldEdgeFrames(CanvasBuilder):
	"""Q2 (b): edge groups at the margin shift, points in the layout's coordinates (the frames before #869)."""

	def _DrawEdge(self, route, start, end, xOffset, yOffset):
		first, last = route.Points[0], route.Points[-1]
		group = super()._DrawEdge(route, Point2D(first.X, first.Y), Point2D(last.X, last.Y), 0, 0)
		group.Offset = Offset2D(xOffset, yOffset)
		return group


class LayoutFrames(OldEdgeFrames):
	"""Q2 (c): every group at the margin shift, shapes and ports in the layout's coordinates."""

	def _DrawVertex(self, placement, edgeEnds, layout, xOffset, yOffset):
		box = placement.BoundingBox
		rectangle = Rectangle(
			Point2D(box.MinX, box.MinY), Point2D(box.MaxX, box.MinY), Point2D(box.MaxX, box.MaxY), Point2D(box.MinX, box.MaxY),
			stroke=self._VertexStroke(placement), fill=self._VertexFill(placement)
		)
		label = Text(
			Point2D((box.MinX + box.MaxX) / 2, (box.MinY + box.MaxY) / 2), placement.Label, font=layout.Font,
			alignment=TextAlignment.Center, anchor=VerticalAnchor.Middle, fill=self._LabelFill(placement)
		)
		ends = [] if placement.Ports is None else [(port.Name, port.Side, port.Position) for port in placement.Ports.values()]
		ends.extend(edgeEnds)
		ports = [
			Port(portID, Offset2D(position.X, position.Y), direction=DIRECTIONS[side], marker=self._PortMarker(placement, portID, side))
			for portID, side, position in ends
		]
		return Group2D(Offset2D(xOffset, yOffset), (rectangle, label), ports=ports, value=placement.Vertex)


class FramesBuilder(CanvasBuilder):
	"""Q2 (a): the frames of #869, boxes filled."""

	def _VertexFill(self, placement):
		return Fill(BOXES)


class OldFramesB(OldEdgeFrames):
	"""Q2 (b), boxes filled."""

	def _VertexFill(self, placement):
		return Fill(BOXES)


class LayoutFramesC(LayoutFrames):
	"""Q2 (c), boxes filled."""

	def _VertexFill(self, placement):
		return Fill(BOXES)


# ---------------------------------------------------------------------------------------------------------------------
# Post-processing: other port models on a built canvas
# ---------------------------------------------------------------------------------------------------------------------
def replaceGroup(canvas: Canvas2D, old: Group2D, new: Group2D, keep=()) -> None:
	for child in keep:
		child.Parent = new
	canvas.RemoveChild(old)
	canvas.AddChild(new)


def portsOnRectangle(canvas: Canvas2D, layout, builder: CanvasBuilder) -> None:
	"""Q1 (b): move each vertex group's ports to its rectangle (the rectangle's reference point is its first corner (0, 0))."""
	for vertex, group in groupsOf(canvas).items():
		placement = layout.GetPlacement(vertex)
		rectangle, label = group.Children
		ports = [
			Port(port.ID, port.Offset, direction=port.Direction, marker=builder._PortMarker(placement, port.ID, sideOf(port)))
			for port in group.Ports.values()
		]
		newRectangle = Rectangle(*(Point2D(p.X, p.Y) for p in rectangle.Points), stroke=rectangle.Stroke, fill=rectangle.Fill, ports=ports)
		new = Group2D(group.Offset, (newRectangle,), value=vertex)
		replaceGroup(canvas, group, new, keep=(label,))


def renamePorts(canvas: Canvas2D, layout, builder: CanvasBuilder, rename) -> None:
	"""Replace each vertex group by one with the ports rename(group) returns as (ID, port) pairs (Q3 (b), Q4 (c))."""
	for vertex, group in groupsOf(canvas).items():
		placement = layout.GetPlacement(vertex)
		ports = [
			Port(newID, port.Offset, direction=port.Direction, marker=builder._PortMarker(placement, newID, sideOf(port)))
			for newID, port in rename(group)
		]
		new = Group2D(group.Offset, (), ports=ports, value=vertex)
		replaceGroup(canvas, group, new, keep=tuple(group.Children))


def onePortPerPoint(group: Group2D):
	"""Q3 (b): the first port at each distinct position, by its ID."""
	seen = {}
	for port in group.Ports.values():
		seen.setdefault((port.Offset.XOffset, port.Offset.YOffset), port)
	return [(port.ID, port) for port in seen.values()]


def sideAndIndex(group: Group2D):
	"""Q4 (c): IDs like "South0": side and index along the side (left to right, top to bottom)."""
	result = []
	for side in PortSide:
		ports = sorted((port for port in group.Ports.values() if sideOf(port) is side), key=lambda port: (port.Offset.XOffset, port.Offset.YOffset))
		result.extend((f"{side.name}{index}", port) for index, port in enumerate(ports))
	return result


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


def q4Graph():
	graph = Graph()
	a = Vertex(vertexID="a", graph=graph)
	b = Vertex(vertexID="b", graph=graph)
	c = Vertex(vertexID="c", graph=graph)
	a.EdgeToVertex(b, edgeID="e1")
	a.EdgeToVertex(b, edgeID="e2")
	a.EdgeToVertex(a, edgeID="e3")
	b.EdgeToVertex(c, edgeID="e4")
	return LayeredLayout(font=Font("sans-serif", 10), portSpacing=64, rankSpacing=40, label=lambda vertex: f"\nvertex {vertex.ID}\n").Compute(graph)


def fan(count: int):
	graph =  Graph()
	center = Vertex(vertexID="c", graph=graph)
	for number in range(count):
		center.EdgeToVertex(Vertex(vertexID=f"v{number}", graph=graph), edgeID=f"e{number}")
	return LayeredLayout(font=Font("sans-serif", 10), mergeEdges=True).Compute(graph)


# ---------------------------------------------------------------------------------------------------------------------
# Q1: ports on the Group2D (a) or on the Rectangle (b)
# ---------------------------------------------------------------------------------------------------------------------
layout = blockDiagram()
canvas = PinBuilder(margin=12).Build(layout)
write(canvas, "q1-a-pins")

layout = blockDiagram()
canvas = RoundedBuilder(margin=12).Build(layout)
write(canvas, "q1-a-rounded")

graph = Graph()
Vertex(vertexID="a", graph=graph).EdgeToVertex(Vertex(vertexID="b", graph=graph))
smallLayout = LayeredLayout(font=Font("sans-serif", 14), label=lambda vertex: f"label {vertex.ID}").Compute(graph)
canvasA =     HighlightBuilder(margin=12).Build(smallLayout)
builderB =    HighlightBuilder(margin=12)
canvasB =     builderB.Build(smallLayout)
before =      {vertex: {port.ID: (port.AbsolutePosition.X, port.AbsolutePosition.Y) for port in group.Ports.values()} for vertex, group in groupsOf(canvasB).items()}
portsOnRectangle(canvasB, smallLayout, builderB)
for vertex, group in groupsOf(canvasB).items():
	rectangle = group.Children[0]
	assert group.Ports is None and isinstance(rectangle, Rectangle)
	for port in rectangle.Ports.values():
		assert (port.AbsolutePosition.X, port.AbsolutePosition.Y) == before[vertex][port.ID]
write(panels([("(a) ports on the Group2D", canvasA), ("(b) ports on the Rectangle", canvasB)], gap=24), "q1-draw-order")


# ---------------------------------------------------------------------------------------------------------------------
# Q2: frames
# ---------------------------------------------------------------------------------------------------------------------
def framesGraph():
	graph = Graph()
	a = Vertex(vertexID="a", graph=graph)
	a.EdgeToVertex(Vertex(vertexID="b", graph=graph), edgeID="ab")
	a.EdgeToVertex(Vertex(vertexID="c", graph=graph), edgeID="ac")
	return LayeredLayout(font=Font("sans-serif", 10), vertexSpacing=50, label=lambda vertex: f"vertex {vertex.ID}").Compute(graph)


def fmt(x, y) -> str:
	return f"({x:g}, {y:g})"


def annotateFrames(canvas: Canvas2D, layout, option: str) -> list[str]:
	"""Annotate vertex a's group, its port of edge 'ac', and edge 'ac's group; return the values as a table row."""
	margin =  30
	box =     layout.BoundingBox
	shiftX =  margin - box.MinX
	shiftY =  margin - box.MinY
	vertex =  layout.Placements[0].Vertex
	edge =    next(route.Edge for route in layout.Routes if route.Edge.ID == "ac")
	group =   groupsOf(canvas)[vertex]
	port =    group.Ports[(edge, "source")]
	eGroup =  edgeGroupsOf(canvas)[edge]
	gx, gy =  group.Offset.XOffset, group.Offset.YOffset
	ox, oy =  port.Offset.XOffset, port.Offset.YOffset
	pa =      port.AbsolutePosition
	ex, ey =  eGroup.Offset.XOffset, eGroup.Offset.YOffset
	start =   eGroup.Children[0].Points[0]

	w, h = box.MaxX - box.MinX, box.MaxY - box.MinY
	Rectangle(Point2D(shiftX, shiftY), Point2D(shiftX + w, shiftY), Point2D(shiftX + w, shiftY + h), Point2D(shiftX, shiftY + h), stroke=Stroke(0.6, GREY, LineStyle.Dashed), parent=canvas)
	if (ex, ey) != (0, 0):
		arrow(canvas, 0, 0, ex, ey, GREEN, width=1.4, head=5)
		dot(canvas, ex, ey, GREEN, 2.2)
	arrow(canvas, 0, 0, gx, gy, RED)
	dot(canvas, gx, gy, RED)
	arrow(canvas, gx, gy, pa.X, pa.Y, BLUE)
	dot(canvas, pa.X, pa.Y, BLUE)
	dot(canvas, 0, 0, BLACK, 2)

	legend(canvas, (
		("black dot: canvas (0, 0)", BLACK),
		(f"grey dashed: the layout's bounding box, at the margin shift {fmt(shiftX, shiftY)}", GREY),
		(f"red: vertex a's Group2D.Offset {fmt(gx, gy)}" + (" = its box' top left corner" if (gx, gy) != (shiftX, shiftY) else " = the margin shift"), RED),
		(f'blue: Port.Offset {fmt(ox, oy)} of port (ac, "source"); AbsolutePosition {fmt(pa.X, pa.Y)}', BLUE),
		(f"green: edge ac's Group2D.Offset {fmt(ex, ey)}; its line's Points[0] {fmt(start.X, start.Y)}", GREEN),
	), y=shiftY + h + 12)
	return [option, fmt(gx, gy), fmt(ox, oy), fmt(pa.X, pa.Y), fmt(ex, ey), fmt(start.X, start.Y)]


TITLES = {
	"a": "(a) edge groups at the canvas' origin, vertex groups at their box' corner",
	"b": "(b) edge groups at the margin shift, vertex groups at their box' corner",
	"c": "(c) every group at the margin shift",
}
rows = []
for option, builder in (("a", FramesBuilder(margin=30)), ("b", OldFramesB(margin=30)), ("c", LayoutFramesC(margin=30))):
	frameLayout = framesGraph()
	canvas = builder.Build(frameLayout)
	rows.append(annotateFrames(canvas, frameLayout, f"({option})"))
	write(panels([(TITLES[option], canvas)]), f"q2-frames-{option}")
print("| Option | a: Group2D.Offset | Port.Offset | Port.AbsolutePosition | ac: Group2D.Offset | ac: Points[0] |")
for row in rows:
	print("| " + " | ".join(row) + " |")


# the numeric reason: the graph of test_Exact
def exactGraph():
	graph =    Graph()
	vertices = [Vertex(vertexID=number, graph=graph) for number in range(30)]
	for number in range(1, 30):
		vertices[(number * 7) % number].EdgeToVertex(vertices[number])
		vertices[(number * 5) % 30].EdgeToVertex(vertices[number])
	return graph


def lineEnds(eGroup):
	line, arrowhead = eGroup.Children[0], eGroup.Children[1]
	return line.Points[0].Absolute, line.Points[1].Absolute, arrowhead.Points[0].Absolute


graph = exactGraph()
example = None
for option, builder in (("(a)", CanvasBuilder(margin=7.7)), ("(b)", OldEdgeFrames(margin=7.7)), ("(c)", LayoutFrames(margin=7.7))):
	offPort = offBorder = offAxis = offAxisLast = total = 0
	for direction in LayoutDirection:
		exactLayout = LayeredLayout(direction=direction, font=Font("sans-serif", 11.3), padding=3.3, portSpacing=7.1).Compute(graph)
		canvas =      builder.Build(exactLayout)
		groups =      groupsOf(canvas)
		for edge, eGroup in edgeGroupsOf(canvas).items():
			route =  exactLayout.GetRoute(edge)
			source = groups[edge.Source].Ports[(edge, "source") if route.SourcePort is None else route.SourcePort.Name]
			dest =   groups[edge.Destination].Ports[(edge, "destination") if route.DestinationPort is None else route.DestinationPort.Name]
			start, second, tip = lineEnds(eGroup)
			for port, point, vertex in ((source, start, edge.Source), (dest, tip, edge.Destination)):
				total += 1
				pa = port.AbsolutePosition
				if (pa.X, pa.Y) != (point.X, point.Y):
					offPort += 1
					if example is None and option == "(b)":
						example = (direction.name, edge.Source.ID, edge.Destination.ID, pa, point)
				rectangle = groups[vertex].Children[0]
				low, high = rectangle.Points[0].Absolute, rectangle.Points[2].Absolute
				side = sideOf(port)
				border = {PortSide.North: (low.Y, pa.Y), PortSide.South: (high.Y, pa.Y), PortSide.West: (low.X, pa.X), PortSide.East: (high.X, pa.X)}[side]
				if border[0] != border[1]:
					offBorder += 1
			p0, p1 = route.Points[0], route.Points[1]
			if (p0.X == p1.X and start.X != second.X) or (p0.Y == p1.Y and start.Y != second.Y):
				offAxis += 1
			q0, q1 = route.Points[-2], route.Points[-1]
			beforeTip = eGroup.Children[0].Points[-2].Absolute
			if (q0.X == q1.X and beforeTip.X != tip.X) or (q0.Y == q1.Y and beforeTip.Y != tip.Y):
				offAxisLast += 1
	print(f"test_Exact graph {option}: {total} line ends of {total // 2} routes, {offPort} off their port, {offBorder} ports off their box' border, {offAxis} first / {offAxisLast} last segments off axis-parallel")

direction, source, destination, pa, point = example
print(f"example (b), {direction}, edge {source} -> {destination}:")
print(f"  port.AbsolutePosition = ({pa.X!r}, {pa.Y!r})")
print(f"  line end              = ({point.X!r}, {point.Y!r})")


# ---------------------------------------------------------------------------------------------------------------------
# Q3: merged edges
# ---------------------------------------------------------------------------------------------------------------------
def countLabel(canvas: Canvas2D, vertexID: str) -> Group2D:
	"""Write the number of ports at each position of a vertex' group."""
	group = next(group for vertex, group in groupsOf(canvas).items() if vertex.ID == vertexID)
	counts = {}
	for port in group.Ports.values():
		position = port.AbsolutePosition
		counts.setdefault((position.X, position.Y), []).append(port)
	for (x, y), ports in counts.items():
		text(canvas, x + 8, y - 2, f"{len(ports)} port{'s' if len(ports) > 1 else ''}", size=6, color=RED, anchor=VerticalAnchor.Bottom)
	return group


layoutA =  fan(5)
canvasA =  EndsBuilder(margin=12).Build(layoutA)
centerA =  countLabel(canvasA, "c")
builderB = EndsBuilder(margin=12)
layoutB =  fan(5)
canvasB =  builderB.Build(layoutB)
renamePorts(canvasB, layoutB, builderB, onePortPerPoint)
centerB =  countLabel(canvasB, "c")
edges =    [route.Edge for route in layoutB.Routes]
assert all((edge, "source") in centerA.Ports for edge in [route.Edge for route in layoutA.Routes])
assert list(centerB.Ports) == [(edges[0], "source")]
legend(canvasA, [
	("c.Ports: " + ", ".join(idText(portID) for portID in centerA.Ports), RED),
	('c.Ports[(edge, "source")] finds the port of every edge', BLACK),
], size=5)
legend(canvasB, [
	("c.Ports: " + ", ".join(idText(portID) for portID in centerB.Ports), RED),
	('c.Ports[(e1, "source")] .. [(e4, "source")]: KeyError, found only by position', BLACK),
], size=5)
write(panels([("(a) one port per edge end", canvasA), ("(b) one port per point", canvasB)], gap=20), "q3-merge")


# ---------------------------------------------------------------------------------------------------------------------
# Q4: IDs of the edge ends
# ---------------------------------------------------------------------------------------------------------------------
def labelPorts(canvas: Canvas2D) -> None:
	for vertex, group in groupsOf(canvas).items():
		for port in group.Ports.values():
			pa = port.AbsolutePosition
			side = sideOf(port)
			if side is PortSide.North:
				text(canvas, pa.X, pa.Y + 2.5, idText(port.ID), size=5, color=BLUE, align=TextAlignment.Center, anchor=VerticalAnchor.Top)
			elif side is PortSide.South:
				text(canvas, pa.X, pa.Y - 2.5, idText(port.ID), size=5, color=BLUE, align=TextAlignment.Center, anchor=VerticalAnchor.Bottom)
			elif side is PortSide.East:
				text(canvas, pa.X - 3, pa.Y, idText(port.ID), size=5, color=BLUE, align=TextAlignment.Right)
			else:
				text(canvas, pa.X + 3, pa.Y, idText(port.ID), size=5, color=BLUE)


def labelEdges(canvas: Canvas2D) -> None:
	for edge, eGroup in edgeGroupsOf(canvas).items():
		points = eGroup.Children[0].Points
		if len(points) == 2:
			a, b = points[0].Absolute, points[1].Absolute
			text(canvas, (a.X + b.X) / 2 + 3, (a.Y + b.Y) / 2, f"edge {edge.ID}", size=6, color=GREY)
		else:
			a, b = points[1].Absolute, points[2].Absolute
			text(canvas, (a.X + b.X) / 2 + 3, (a.Y + b.Y) / 2, f"edge {edge.ID}", size=6, color=GREY)


class DotBuilder(CanvasBuilder):
	def _VertexFill(self, placement):
		return Fill(BOXES)

	def _PortMarker(self, placement, portID, side):
		return Circle(Point2D(0, 0), 1.5, fill=Fill(BLUE))


layoutA = q4Graph()
canvasA = DotBuilder(margin=12).Build(layoutA)
labelPorts(canvasA)
labelEdges(canvasA)
builderC = DotBuilder(margin=12)
layoutC = q4Graph()
canvasC = builderC.Build(layoutC)
renamePorts(canvasC, layoutC, builderC, sideAndIndex)
labelPorts(canvasC)
labelEdges(canvasC)
legend(canvasA, [
	('port of e2\'s source: a.Ports[(e2, "source")], from the edge alone', BLUE),
	('self-loop e3: (e3, "source") and (e3, "destination")', BLUE),
], y=canvasA.Size.Height - 6)
legend(canvasC, [
	("port of e2's source: South0 or South1? Compare route.Points[0] with each port's position", BLUE),
	("self-loop e3: East0 and East1 - which one is the source? Compare positions again", BLUE),
], y=canvasC.Size.Height - 6)
write(panels([('(a) (edge, "source") / (edge, "destination")', canvasA), ('(c) side and index', canvasC)], gap=20), "q4-ids")
