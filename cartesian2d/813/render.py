"""Pictures for pyTooling #813 Q4: MoveTo(keepPosition=True) of a text and a shape into a rotated group. Run with PYTHONPATH=<#813 tree> <out dir>."""
import sys
from pathlib import Path

from pyTooling.Cartesian2D                   import Point2D, Offset2D, Size2D
from pyTooling.Cartesian2D.Groups            import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing           import Rectangle, Text, Stroke, Fill, RGBAColor, Font, LineStyle, LineSegment2D
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
BLACK = Stroke(1, RGBAColor(0, 0, 0))
GREY =  Stroke(1, RGBAColor(160, 160, 160))
BLUE =  Stroke(1.5, RGBAColor(0, 90, 200))


def scene(move: str) -> Canvas2D:
	"""A label 'Clock' and a box at the left; a group rotated by 30 degrees at the right, with its axes drawn."""
	canvas = Canvas2D(YAxisDirection.Up, Size2D(160, 80))
	source = Group2D(Offset2D(10, 30), parent=canvas)
	box =    Rectangle(Point2D(0, 0), Point2D(40, 0), Point2D(40, 15), Point2D(0, 15), stroke=BLUE, parent=source)
	text =   Text(Point2D(4, 4), "Clock", font=Font("sans-serif", 9), parent=source)
	target = Group2D(Offset2D(90, 10), rotation=30, parent=canvas)
	LineSegment2D(Point2D(0, 0), Point2D(60, 0), stroke=GREY, parent=target)
	LineSegment2D(Point2D(0, 0), Point2D(0, 40), stroke=GREY, parent=target)
	if move == "before":
		return canvas

	box.MoveTo(target, keepPosition=True)
	if move == "a":
		text.MoveTo(target, keepPosition=True)
	elif move == "c":
		# (c) emulated: a text with its own rotation of -30 degrees inside the target keeps its glyphs as before. A holder
		# group rotated by -30 degrees at the text's position in the target frame stands in for the text's own rotation.
		text.MoveTo(target, keepPosition=True)
		position = text.Position
		text.Parent = None
		holder = Group2D(Offset2D(position.X, position.Y), rotation=-30, parent=target)
		Text(Point2D(0, 0), "Clock", font=Font("sans-serif", 9), parent=holder)
	return canvas


for name in ("before", "a", "c"):
	canvas = scene(name)
	MatplotlibRenderer(canvas, dpi=200).Write(OUT / f"q4-{name}.png")
	print("written", name)
