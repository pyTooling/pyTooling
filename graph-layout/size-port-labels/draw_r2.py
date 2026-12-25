"""
Pictures for pyTooling #930, review round 2: the accumulator with VertexLabelPosition.Center and .Header (Q1), rendered
by CanvasBuilder from the real code. Run with PYTHONPATH=<checkout of the PR branch>.
"""
import sys
from pathlib  import Path
from typing   import Hashable

sys.path.insert(0, str(Path(__file__).parent))

import pyTooling.Graph.Layout
print(pyTooling.Graph.Layout.__file__)

from matplotlib.font_manager                 import findfont, FontProperties
from PIL                                     import Image, ImageDraw, ImageFont

from pyTooling.Cartesian2D                   import Point2D, ArcCorner
from pyTooling.Cartesian2D.Drawing           import Fill, RGBAColor, Square
from pyTooling.Graph.Layout                  import LayoutDirection, PortSide, VertexPlacement
from pyTooling.Graph.Layout.Layered          import VertexLabelPosition
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer, MatplotlibFormat

from accumulator                             import buildGraph, layoutB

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


graph, blocks, pins, terminals = buildGraph()
parts = []
for position, caption in (
	(VertexLabelPosition.Center, ["(b) labelPosition=VertexLabelPosition.Center", "(default, as before)"]),
	(VertexLabelPosition.Header, ["(c) labelPosition=VertexLabelPosition.Header", "header row, ports below the separator"]),
):
	layout = layoutB(graph, blocks, pins, labelPosition=position)
	print(" ", position.name, {p.Vertex.ID: (p.BoundingBox.Width, p.BoundingBox.Height, p.Header) for p in layout.Placements})
	parts.append((render(f"q1-{position.name.lower()}", PinBuilder(vertexCorner=ArcCorner(4)).Build(layout)), caption))

montage("q1-center-header", parts)

# The header in the other directions: ports below the separator on the screen's west and east side.
directions = []
for direction in LayoutDirection:
	layout = layoutB(graph, blocks, pins, labelPosition=VertexLabelPosition.Header, direction=direction)
	directions.append((render(f"q1-header-{direction.name}", PinBuilder(vertexCorner=ArcCorner(4)).Build(layout)), [direction.name]))

montage("q1-header-directions", directions)

# The new drawing of Layout.rst's "Header Rows" section: the accumulator with header rows, the builder's defaults.
layout = layoutB(graph, blocks, pins, labelPosition=VertexLabelPosition.Header)
render("layout-rst-header-rows", CanvasBuilder(vertexCorner=ArcCorner(4)).Build(layout))
