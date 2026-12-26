"""
Pictures for pyTooling #930, review round 3: BoxStyle per vertex (Q7 c, Q8 b, Q11 c2) and port offsets counted from the
separator (Q9 b), rendered by CanvasBuilder from the real code. Run with PYTHONPATH set to the pyTooling checkout.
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
from pyTooling.Cartesian2D.Drawing           import Fill, Font, RGBAColor, Square
from pyTooling.Graph                         import Graph, Vertex
from pyTooling.Graph.Layout                  import PortSide, Port, VertexPlacement
from pyTooling.Graph.Layout.Layered          import BoxStyle, LayeredLayout
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer, MatplotlibFormat

from accumulator                             import buildGraph, layoutAll

OUT = Path(__file__).parent
INK = Fill(RGBAColor(0, 0, 0))


class PinBuilder(CanvasBuilder):
	"""A square marker per named port."""

	def _PortMarker(self, placement: VertexPlacement, portID: Hashable, side: PortSide):
		if placement.Ports is None or portID not in placement.Ports:
			return None

		return Square(Point2D(-2, -2), Point2D(2, -2), Point2D(2, 2), Point2D(-2, 2), fill=INK)


def render(name: str, canvas) -> Path:
	path = OUT / f"{name}.png"
	path.write_bytes(MatplotlibRenderer(canvas).Render(MatplotlibFormat.PNG))
	print(path.name)
	return path


def montage(name: str, parts) -> None:
	"""Paste PNGs side by side on white, each with its caption lines below it."""
	font =    ImageFont.truetype(findfont(FontProperties(family="DejaVu Sans")), 15)
	images =  [Image.open(path).convert("RGBA") for path, _ in parts]
	gap =     30
	lines =   max(len(caption) for _, caption in parts)
	height =  max(image.height for image in images) + 20 + lines * 20 + 10
	columns = [
		max(image.width, *(int(font.getlength(line)) + 1 for line in caption))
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


# Q7 c, Q8 b, Q11 c2: the whole accumulator, blocks with header rows, terminals x, coef and y with centered labels.
graph, blocks, pins, terminals = buildGraph()
layout = layoutAll(graph, pins, boxStyle=lambda vertex: BoxStyle(header=True) if vertex in pins else None)
print(" ", {p.Vertex.ID: (p.BoundingBox.Width, p.BoundingBox.Height, p.Header) for p in layout.Placements})
render("mixed-box-styles", PinBuilder(vertexCorner=ArcCorner(4)).Build(layout))

# The drawing of Layout.rst's "Header Rows" section (the builder's defaults).
render("layout-rst-header-rows", CanvasBuilder(vertexCorner=ArcCorner(4)).Build(layout))

# Q9 b: a register with pins at offsets 10, 30, 50 (west) and 10 (east) from the separator, in two font sizes; a
# minimum height of 90 keeps the last pin off the corner.
offsets = {"d": 10, "en": 30, "clk": 50}
pinSet =  {name: Port(PortSide.West, offset=offset, label=name) for name, offset in offsets.items()}
pinSet["q"] = Port(PortSide.East, offset=10, label="q")
parts = []
for size in (10, 16):
	single = Graph()
	Vertex(vertexID="reg", graph=single)
	layout =    LayeredLayout(
		font=Font("monospace", size),
		size=lambda vertex: Size2D(0, 90),
		ports=lambda vertex: pinSet,
		defaultBoxStyle=BoxStyle(header=True)
	).Compute(single)
	placement = layout.Placements[0]
	separator = placement.BoundingBox.MinY + placement.Header
	distances = {name: port.Position.Y - separator for name, port in placement.Ports.items()}
	print(" ", size, placement.Header, distances)
	parts.append((
		render(f"offsets-font{size}", PinBuilder().Build(layout)),
		[f"Font size {size}: header {placement.Header:g}, size Size2D(0, 90)", "below the separator: " + ", ".join(
			f"{name} {distance:g}" for name, distance in distances.items()
		)]
	))

montage("offsets-from-separator", parts)
