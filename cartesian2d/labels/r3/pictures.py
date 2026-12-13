"""Render one picture per label placement family with the MatplotlibRenderer (PYTHONPATH=<worktree>)."""
from pathlib import Path

from pyTooling.Cartesian2D                   import Point2D, Offset2D
from pyTooling.Cartesian2D.Shapes            import AreaLabel, AreaLabelPlacement, PathLabel, PathLabelPlacement, \
                                                    PathPosition, Port
from pyTooling.Cartesian2D.Groups            import Canvas2D, Group2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing           import Circle, Fill, Font, Polyline, Rectangle, RGBAColor, Stroke, Text
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer

OUTPUT = Path(__file__).parent / "png"
BLACK =  Stroke(1, RGBAColor(0, 0, 0))
BLUE =   Fill(RGBAColor(0, 70, 160))
RED =    Fill(RGBAColor(190, 30, 30))
GREEN =  Fill(RGBAColor(0, 120, 0))
FONT =   Font("sans-serif", 8)


def text(content: str, fill: Fill = BLUE, x: float = 0, y: float = 0) -> Text:
	return Text(Point2D(x, y), content, font=FONT, fill=fill)


def box(x: float, y: float, width: float, height: float, parent) -> Rectangle:
	return Rectangle(
		Point2D(x, y), Point2D(x, y + height), Point2D(x + width, y + height), Point2D(x + width, y),
		stroke=BLACK, parent=parent
	)


def dot(parent, x: float, y: float, fill: Fill = RED) -> None:
	Circle(Point2D(x, y), 1.8, fill=fill, parent=parent)


def write(canvas: Canvas2D, name: str) -> None:
	MatplotlibRenderer(canvas, margin=10, dpi=200, background=RGBAColor(255, 255, 255)).Write(OUTPUT / f"{name}.png")
	print(OUTPUT / f"{name}.png")


def caption(canvas: Canvas2D, content: str, x: float, y: float, size: float = 9) -> None:
	Text(Point2D(x, y), content, font=Font("sans-serif", size, bold=True), parent=canvas)


# Inside: 9 placements in one box
canvas = Canvas2D(YAxisDirection.Down)
caption(canvas, "AreaLabel, inside placements (margin=4)", 0, -8)
rectangle = box(0, 0, 260, 110, canvas)
for placement in AreaLabelPlacement:
	if placement.Outward == -1:
		AreaLabel(placement.name, text(placement.name), placement, margin=4, parent=rectangle)
write(canvas, "1-Inside")

# Outside: 8 placements around one box
canvas = Canvas2D(YAxisDirection.Down)
caption(canvas, "AreaLabel, outside placements (margin=4)", -100, -40)
rectangle = box(0, 0, 160, 60, canvas)
for placement in AreaLabelPlacement:
	if placement.Outward == 1:
		AreaLabel(placement.name, text(placement.name), placement, margin=4, parent=rectangle)
write(canvas, "2-Outside")

# Path: one polyline per kind of PathPosition, Left / On / Right
POINTS = ((0, 0), (200, 0), (200, 60), (300, 140), (380, 140))  # long, short, oblique, short segment


def polyline(canvas: Canvas2D, y: float) -> Polyline:
	return Polyline(tuple(Point2D(px, py + y) for px, py in POINTS), stroke=BLACK, parent=canvas)


def side(line: Polyline, name: str, position: PathPosition) -> None:
	point = PathLabel(f"dot-{name}", text(""), position=position, parent=line).Position
	dot(line.Parent, point.X, point.Y)
	PathLabel(f"L-{name}", text(f"{name} L"), PathLabelPlacement.Left, position=position, margin=3, parent=line)
	PathLabel(f"R-{name}", text(f"{name} R", RED), PathLabelPlacement.Right, position=position, margin=3, parent=line)


canvas = Canvas2D(YAxisDirection.Down)
caption(canvas, "PathLabel - Left (L, blue) / Right (R, red) of the outline, seen in its direction; red dot: On", 0, -50)
caption(canvas, "PathPosition.OfPath(f): Start, Center, End of the whole outline (length 428)", 0, -25, 8)
line = polyline(canvas, 0)
for name, position in (("Start", PathPosition.Start), ("Center", PathPosition.Center), ("End", PathPosition.End)):
	side(line, name, position)

caption(canvas, "PathPosition.OfSegment(k, 0.5): the middle of each segment, whatever its length", 0, 205, 8)
line = polyline(canvas, 230)
for index in range(4):
	side(line, f"k={index}", PathPosition.OfSegment(index, 0.5))

caption(canvas, "PathPosition.AtBend(k): left / right along the bisector of both segments' normals", 0, 435, 8)
line = polyline(canvas, 460)
for index in range(1, 4):
	side(line, f"bend {index}", PathPosition.AtBend(index))

caption(canvas, "a circle's outline (closed): AtBend(0) at its start point, OfPath(0.25 / 0.5 / 0.75)", 480, -25, 8)
circle = Circle(Point2D(580, 70), 70, stroke=BLACK, parent=canvas)
side(circle, "bend 0", PathPosition.AtBend(0))
for fraction in (0.25, 0.5, 0.75):
	side(circle, f"{fraction}", PathPosition.OfPath(fraction))
write(canvas, "3-Path")

# Free: offsets from the reference point
canvas = Canvas2D(YAxisDirection.Down)
caption(canvas, "AreaLabelPlacement.Free: the text's position is the offset from the reference point (red dot)", 0, -30)
rectangle = box(0, 0, 120, 50, canvas)
AreaLabel("a", text("Free (6, 14)", x=6, y=14), AreaLabelPlacement.Free, parent=rectangle)
AreaLabel("b", text("Free (-10, -6)", RED, x=-10, y=-6), AreaLabelPlacement.Free, parent=rectangle)
dot(canvas, 0, 0)
circle = Circle(Point2D(220, 25), 25, stroke=BLACK, parent=canvas)
AreaLabel("c", text("Free (30, -20)", x=30, y=-20), AreaLabelPlacement.Free, parent=circle)
dot(canvas, 220, 25)
write(canvas, "4-Free")

# Transformations: each label names its placement after the transformation
canvas = Canvas2D(YAxisDirection.Down)
for index, transform in enumerate(("original", "MirrorX()", "Rotate(30)", "Rotate(90)")):
	caption(canvas, transform, index * 260, -130)
	rectangle = box(index * 260, 0, 90, 40, canvas)
	labels = (
		AreaLabel("A", text("A"), AreaLabelPlacement.TopLeft, margin=3, parent=rectangle),
		AreaLabel("B", text("B", RED), AreaLabelPlacement.OutsideRight, margin=3, parent=rectangle),
		AreaLabel("C", text("C"), AreaLabelPlacement.OutsideBottomLeft, margin=3, parent=rectangle)
	)
	Port("east", Offset2D(90, 10), marker=Circle(Point2D(0, 0), 2.5, fill=RED), parent=rectangle)
	if transform == "MirrorX()":
		rectangle.MirrorX()
	elif transform == "Rotate(30)":
		rectangle.Rotate(30)
	elif transform == "Rotate(90)":
		rectangle.Rotate(90)

	for label in labels:
		label.Text.Content = f"{label.ID} ({label.Placement.name})"

caption(canvas, "Group2D(rotation=30): the group's labels turn with its children, like its port", 0, 170)
group = Group2D(Offset2D(60, 230), rotation=30, parent=canvas)
box(0, 0, 100, 50, group)
Circle(Point2D(140, 25), 20, stroke=BLACK, parent=group)
Port("out", Offset2D(160, 25), marker=Circle(Point2D(0, 0), 2.5, fill=RED), parent=group)
AreaLabel("title", text("TopLeft (group)"), AreaLabelPlacement.TopLeft, margin=3, parent=group)
AreaLabel("caption", text("OutsideBottom (group)", RED), AreaLabelPlacement.OutsideBottom, margin=3, parent=group)
write(canvas, "5-Transformations")
