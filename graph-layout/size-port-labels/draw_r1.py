"""
Sketches for pyTooling #930, review round 1 (Q1, Q2, Q3), and the redrawn Box Sizes picture (Q5 b).

Variants the code produces are rendered by CanvasBuilder; the others take the layout of a nearby setting (ports without
labels, a `size`, port offsets) and add the missing parts with Cartesian2D primitives (Text, LineSegment2D) at the
layout's coordinates. Run with PYTHONPATH=/work/_worktrees/pyTooling-size-port-labels.
"""
import sys
from pathlib  import Path
from typing   import Hashable

sys.path.insert(0, str(Path(__file__).parent))

import pyTooling.Graph.Layout
print(pyTooling.Graph.Layout.__file__)

from matplotlib.font_manager                 import findfont, FontProperties
from PIL                                     import Image, ImageDraw, ImageFont

from pyTooling.Cartesian2D                   import Point2D, Size2D, ArcCorner
from pyTooling.Cartesian2D.Drawing           import Fill, RGBAColor, Square, Stroke, LineStyle, Text, TextAlignment
from pyTooling.Cartesian2D.Drawing           import VerticalAnchor, LineSegment2D
from pyTooling.Graph                         import Graph, Vertex
from pyTooling.Graph.Layout                  import Port, PortSide, VertexPlacement
from pyTooling.Graph.Layout.Layered          import LayeredLayout
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer, MatplotlibFormat

from accumulator                             import BLOCKS, buildGraph, layoutB

OUT =     Path(__file__).parent
INK =     Fill(RGBAColor(0, 0, 0))
RED =     Fill(RGBAColor(200, 40, 40))
PADDING = 4
FONT =    10
CHAR =    6     # Font("monospace", 10) with characterWidth 0.6
SPACING = 10    # portSpacing
HEADER =  FONT + 2 * PADDING
COLLISIONS = set()


def textWidth(text: str) -> float:
	return len(text) * CHAR


class PinBuilder(CanvasBuilder):
	"""A square marker per named port; labels of the vertices in `COLLISIONS` red."""

	def _PortMarker(self, placement: VertexPlacement, portID: Hashable, side: PortSide):
		if placement.Ports is None or portID not in placement.Ports:
			return None

		return Square(Point2D(-2, -2), Point2D(2, -2), Point2D(2, 2), Point2D(-2, 2), fill=INK)

	def _LabelFill(self, placement: VertexPlacement):
		return RED if placement.Vertex in COLLISIONS else super()._LabelFill(placement)


def offsets(builder: CanvasBuilder, layout):
	box = layout.BoundingBox
	return builder.Margin - box.MinX, builder.Margin - box.MinY


def render(name: str, canvas) -> Path:
	path = OUT / f"{name}.png"
	path.write_bytes(MatplotlibRenderer(canvas).Render(MatplotlibFormat.PNG))
	print(path.name)
	return path


def montage(name: str, parts, *, width: int = 0) -> None:
	"""Paste PNGs side by side on white, each with its caption lines below it."""
	font =    ImageFont.truetype(findfont(FontProperties(family="DejaVu Sans")), 15)
	images =  [Image.open(path).convert("RGBA") for path, _ in parts]
	gap =     30
	lines =   max(len(caption) for _, caption in parts)
	height =  max(image.height for image in images) + 20 + lines * 20 + 10
	columns = [
		max(image.width, width, *(int(font.getlength(line)) + 1 for line in caption))
		for image, (_, caption) in zip(images, parts)
	]
	result =  Image.new("RGB", (sum(columns) + gap * (len(images) + 1), height), "white")
	draw =    ImageDraw.Draw(result)
	x = gap
	for (path, caption), image, column in zip(parts, images, columns):
		result.paste(image, (x + (column - image.width) // 2, 10), image)
		y = 10 + max(i.height for i in images) + 10
		for line in caption:
			draw.text((x, y), line, fill="black", font=font)
			y += 20

		x += column + gap

	result.save(OUT / f"{name}.png")
	print(f"{name}.png")


def labelBox(placement, port, label):
	"""The box of a port label as CanvasBuilder places it: `padding` from the border, centered on the port."""
	box = placement.BoundingBox
	y =   port.Position.Y
	if port.Side is PortSide.West:
		return box.MinX + PADDING, y - FONT / 2, box.MinX + PADDING + textWidth(label), y + FONT / 2

	return box.MaxX - PADDING - textWidth(label), y - FONT / 2, box.MaxX - PADDING, y + FONT / 2


def overlap(first, second) -> bool:
	return first[0] < second[2] and second[0] < first[2] and first[1] < second[3] and second[1] < first[3]


def drawPortLabels(canvas, layout, xOffset, yOffset, centered: bool):
	"""Write each block's pin names; red, where a pin name overlaps the centered vertex label."""
	collisions = set()
	texts =      []
	for placement in layout.Placements:
		if placement.Ports is None:
			continue

		box =   placement.BoundingBox
		label = placement.Label
		cx =    (box.MinX + box.MaxX) / 2
		cy =    (box.MinY + box.MaxY) / 2
		own =   (cx - textWidth(label) / 2, cy - FONT / 2, cx + textWidth(label) / 2, cy + FONT / 2)
		for port in placement.Ports.values():
			x0, y0, x1, y1 = labelBox(placement, port, port.Name)
			hit =            centered and overlap(own, (x0, y0, x1, y1))
			if hit:
				collisions.add(placement.Vertex)

			texts.append((port, (x0, x1), (y0 + y1) / 2, hit))

	for port, (x0, x1), y, hit in texts:
		west = port.Side is PortSide.West
		Text(
			Point2D((x0 if west else x1) + xOffset, y + yOffset),
			port.Name,
			font=layout.Font,
			fill=RED if hit else INK,
			alignment=TextAlignment.Left if west else TextAlignment.Right,
			anchor=VerticalAnchor.Middle,
			parent=canvas
		)

	return collisions


# ---------------------------------------------------------------------------------------------------------------------
# Q1: room for the port labels on the accumulator.
graph, blocks, pins, terminals = buildGraph()
counts = {name: (inputs, outputs) for name, inputs, outputs in BLOCKS}


def issueWidth(name: str) -> float:
	"""The issue's rule: the larger of the label and the longest pin pair plus padding."""
	inputs, outputs = counts[name]
	west =            max((textWidth(pin) for pin in inputs), default=0)
	east =            max((textWidth(pin) for pin in outputs), default=0)
	pair =            west + east + (3 if west > 0 and east > 0 else 2) * PADDING
	return max(textWidth(name) + 2 * PADDING, pair)


unlabelled = {vertex: {name: Port(port.Side, order=port.Order) for name, port in ports.items()} for vertex, ports in pins.items()}

# (b) as implemented.
layout =  layoutB(graph, blocks, pins)
q1b =     render("q1-b", PinBuilder(vertexCorner=ArcCorner(4)).Build(layout))
widthsB = {placement.Vertex.ID: placement.BoundingBox.Width for placement in layout.Placements}

# (a) the issue's width rule, the label centered: pin names drawn at the ports, overlaps red.
layout =     layoutB(
	graph, blocks, unlabelled,
	size=lambda vertex: Size2D(issueWidth(vertex.ID), 0) if vertex.ID in counts else None
)
builder =    PinBuilder(vertexCorner=ArcCorner(4))
probe =      builder.Build(layout)
collisions = drawPortLabels(probe, layout, *offsets(builder, layout), centered=True)
COLLISIONS.update(collisions)
builder =    PinBuilder(vertexCorner=ArcCorner(4))
canvas =     builder.Build(layout)
drawPortLabels(canvas, layout, *offsets(builder, layout), centered=True)
q1a =        render("q1-a", canvas)
widthsA =    {placement.Vertex.ID: placement.BoundingBox.Width for placement in layout.Placements}
print("  collisions:", sorted(vertex.ID for vertex in collisions))


# (c) the issue's width rule, the label in a header row with a separator, the ports below it (port offsets).
def headerPorts(vertex):
	if vertex not in pins:
		return None

	inputs, outputs = counts[vertex.ID]
	area =            max(FONT + 2 * PADDING, (max(len(inputs), len(outputs)) + 1) * SPACING)
	ports =           {}
	for side, names in ((PortSide.West, inputs), (PortSide.East, outputs)):
		for order, name in enumerate(names):
			ports[name] = Port(side, offset=HEADER + area * (order + 1) / (len(names) + 1))

	return ports


def headerHeight(name: str) -> float:
	inputs, outputs = counts[name]
	return HEADER + max(FONT + 2 * PADDING, (max(len(inputs), len(outputs)) + 1) * SPACING)


portsC =  {vertex: headerPorts(vertex) for vertex in pins}
layout =  layoutB(
	graph, blocks, portsC,
	label=lambda vertex: "" if vertex.ID in counts else vertex.ID,
	size=lambda vertex: Size2D(issueWidth(vertex.ID), headerHeight(vertex.ID)) if vertex.ID in counts else None
)
builder = PinBuilder(vertexCorner=ArcCorner(4))
canvas =  builder.Build(layout)
xOffset, yOffset = offsets(builder, layout)
for placement in layout.Placements:
	box = placement.BoundingBox
	Text(
		Point2D((box.MinX + box.MaxX) / 2 + xOffset, box.MinY + HEADER / 2 + yOffset),
		placement.Vertex.ID,
		font=layout.Font,
		fill=INK,
		alignment=TextAlignment.Center,
		anchor=VerticalAnchor.Middle,
		parent=canvas
	)
	LineSegment2D(
		Point2D(box.MinX + xOffset, box.MinY + HEADER + yOffset),
		Point2D(box.MaxX + xOffset, box.MinY + HEADER + yOffset),
		stroke=Stroke(1, RGBAColor(0, 0, 0)),
		parent=canvas
	)

drawPortLabels(canvas, layout, xOffset, yOffset, centered=False)
q1c =     render("q1-c", canvas)
sizesC =  {p.Vertex.ID: (p.BoundingBox.Width, p.BoundingBox.Height) for p in layout.Placements}

print("  widths a:", widthsA)
print("  widths b:", widthsB)
print("  sizes  c:", sizesC)
montage("q1-compare", [
	(q1a, ["(a) issue's rule, label centered:", "red = vertex label over a pin name"]),
	(q1b, ["(b) label centered between the", "labels of opposite sides (as built)"]),
	(q1c, ["(c) issue's rule, label in a header", "row, ports below the separator"]),
])


# ---------------------------------------------------------------------------------------------------------------------
# Q2 and Q3: the composite state of the unit tests.
def compositeState():
	graph =    Graph()
	vertices = {name: Vertex(vertexID=name, graph=graph) for name in ("Idle", "Busy", "A", "B")}
	for source, destination in (("Idle", "Busy"), ("Busy", "A"), ("A", "B"), ("B", "Busy"), ("Busy", "Idle")):
		vertices[source].EdgeToVertex(vertices[destination])

	return graph, vertices


def region(vertex):
	return None if vertex.ID == "Idle" else "Busy"


SIZE = Size2D(160, 180)

graph, vertices = compositeState()
busy =   vertices["Busy"]
q2 =     []
for name, size in (("q2-a", lambda vertex: SIZE if vertex is busy else None), ("q2-b", None)):
	layout = LayeredLayout(group=region, groupVertex=lambda vertex: vertex is busy, size=size).Compute(graph)
	frame =  layout.GetGroup("Busy").BoundingBox
	print(f"  {name} frame {frame.Width:.0f} x {frame.Height:.0f}")
	q2.append(render(name, CanvasBuilder(vertexCorner=ArcCorner(6)).Build(layout)))

montage("q2-compare", [
	(q2[0], ["(a) size = frame's minimum: Busy's", f"frame is {SIZE.Width:.0f} x {SIZE.Height:.0f} (as built)"]),
	(q2[1], ["(b) size ignored for a group's", "vertex: the frame fits its content"]),
])


graph, vertices = compositeState()
busy =      vertices["Busy"]
idle =      vertices["Idle"]
portNames = {next(idle.IterateOutboundEdges()): "in", next(idle.IterateInboundEdges()): "out"}


def busyPorts(northLabel):
	return {
		"in":   Port(PortSide.West, label="start"),
		"out":  Port(PortSide.East, label="done"),
		"halt": Port(PortSide.North, label=northLabel),
		"err":  Port(PortSide.South, label="error")
	}


def layoutQ3(northLabel):
	ports = busyPorts(northLabel)
	return LayeredLayout(
		group=region,
		groupVertex=lambda vertex: vertex is busy,
		ports=lambda vertex: ports if vertex is busy else None,
		edgePort=lambda vertex, edge: portNames.get(edge, None) if vertex is busy else None
	).Compute(graph)


# (a) as built: the north port's label below the separator.
q3a = render("q3-a", PinBuilder(vertexCorner=ArcCorner(6)).Build(layoutQ3("halt")))

# (b) in the header, next to the port below the top border; the header doesn't grow.
layout =  layoutQ3(None)
builder = PinBuilder(vertexCorner=ArcCorner(6))
canvas =  builder.Build(layout)
xOffset, yOffset = offsets(builder, layout)
group =   layout.GetGroup("Busy")
frame =   group.BoundingBox
port =    layout.GetPlacement(busy).Ports["halt"]
own =     (frame.MinX + FONT / 2, frame.MinY + FONT / 2, frame.MinX + FONT / 2 + textWidth("Busy"), frame.MinY + 1.5 * FONT)
x =       port.Position.X + PADDING
y =       frame.MinY + group.Header / 2
hit =     overlap((own[0], own[1], own[2] + PADDING, own[3]), (x, y - FONT / 2, x + textWidth("halt"), y + FONT / 2))
Text(
	Point2D(x + xOffset, y + yOffset), "halt", font=layout.Font, fill=RED if hit else INK, alignment=TextAlignment.Left,
	anchor=VerticalAnchor.Middle, parent=canvas
)
print(f"  q3-b header {group.Header}, halt at x={port.Position.X - frame.MinX:.1f} of {frame.Width:.0f}, overlap {hit}")
q3b = render("q3-b", canvas)

# (c) not supported: the north port has no label; Compute raises LayoutError.
q3c = render("q3-c", PinBuilder(vertexCorner=ArcCorner(6)).Build(layoutQ3(None)))

montage("q3-compare", [
	(q3a, ["(a) below the separator", "(as built)"]),
	(q3b, ["(b) in the header, right of the", "port; header unchanged; red =", "closer to the vertex' label", "than the padding"]),
	(q3c, [
		"(c) not supported, Compute raises:",
		"LayoutError: Ports function",
		"returned a north port with a",
		"label for a group's vertex.",
		"Note: Return the port without a",
		"label, or place it on another side."
	]),
], width=0)


# ---------------------------------------------------------------------------------------------------------------------
# Q5 b: the UART receiver of the Box Sizes section; the initial pseudo-state is an 18 x 18 dot.
class StateBuilder(CanvasBuilder):
	def _VertexFill(self, placement: VertexPlacement):
		return INK if placement.Vertex.ID == "initial" else super()._VertexFill(placement)

	def _VertexCorner(self, placement: VertexPlacement):
		box = placement.BoundingBox
		return ArcCorner(min(box.Width, box.Height) / 2) if placement.Vertex.ID == "initial" else super()._VertexCorner(placement)


graph =  Graph()
states = {name: Vertex(vertexID=name, graph=graph) for name in ("initial", "Idle", "Start", "Data", "Parity", "Stop")}
for source, destination, event in (
	("initial", "Idle",   None),
	("Idle",    "Start",  "rx = '0'"),
	("Start",   "Data",   "tick"),
	("Data",    "Data",   "bit < 7"),
	("Data",    "Parity", "bit = 7"),
	("Parity",  "Stop",   "tick"),
	("Stop",    "Idle",   "rx = '1'"),
):
	states[source].EdgeToVertex(states[destination], edgeValue=event)

graph.EntryPoints = [states["initial"]]
for name, size in (("fsm-pseudo-state-size", Size2D(18, 18)), ("fsm-pseudo-state-12x12", Size2D(12, 12))):
	layout = LayeredLayout(
		label=lambda vertex: "" if vertex.ID == "initial" else vertex.ID,
		size=lambda vertex: size if vertex.ID == "initial" else None,
		edgeLabel=lambda edge: edge.Value
	).Compute(graph)
	box =    layout.GetPlacement(states["initial"]).BoundingBox
	print(f"  {name}: initial {box.Width:.0f} x {box.Height:.0f}")
	render(name, StateBuilder(vertexCorner=ArcCorner(6), edgeCorner=ArcCorner(8)).Build(layout))
