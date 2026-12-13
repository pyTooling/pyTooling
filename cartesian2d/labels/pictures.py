"""Render one picture per label placement family with the MatplotlibRenderer (PYTHONPATH=<worktree>)."""
from pathlib import Path

from pyTooling.Cartesian2D                   import Point2D, Offset2D, Size2D
from pyTooling.Cartesian2D.Shapes            import Label, LabelModel, LabelPlacement, Port
from pyTooling.Cartesian2D.Groups            import Canvas2D, Group2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing           import Circle, Fill, Font, Polyline, Rectangle, RGBAColor, Stroke, Text
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer

OUTPUT = Path(__file__).parent / "png"
BLACK =  Stroke(1, RGBAColor(0, 0, 0))
GRAY =   Stroke(0.5, RGBAColor(128, 128, 128))
BLUE =   Fill(RGBAColor(0, 70, 160))
RED =    Fill(RGBAColor(190, 30, 30))
FONT =   Font("sans-serif", 8)


def text(content: str, fill: Fill = BLUE, x: float = 0, y: float = 0) -> Text:
	return Text(Point2D(x, y), content, font=FONT, fill=fill)


def box(x: float, y: float, width: float, height: float, parent) -> Rectangle:
	return Rectangle(Point2D(x, y), Point2D(x, y + height), Point2D(x + width, y + height), Point2D(x + width, y), stroke=BLACK, parent=parent)


def write(canvas: Canvas2D, name: str) -> None:
	MatplotlibRenderer(canvas, margin=10, dpi=200, background=RGBAColor(255, 255, 255)).Write(OUTPUT / f"{name}.png")
	print(OUTPUT / f"{name}.png")


def caption(canvas: Canvas2D, content: str, x: float, y: float) -> None:
	Text(Point2D(x, y), content, font=Font("sans-serif", 9, bold=True), parent=canvas)


# Inside: 9 placements in one box
canvas = Canvas2D(YAxisDirection.Down)
caption(canvas, "LabelModel.Inside (margin=4)", 0, -8)
rectangle = box(0, 0, 260, 110, canvas)
for placement in LabelPlacement:
	if placement.Model is LabelModel.Inside:
		Label(text(placement.name), placement, margin=4, parent=rectangle)
write(canvas, "1-Inside")

# Outside: 8 placements around one box
canvas = Canvas2D(YAxisDirection.Down)
caption(canvas, "LabelModel.Outside (margin=4)", -100, -40)
rectangle = box(0, 0, 160, 60, canvas)
for placement in LabelPlacement:
	if placement.Model is LabelModel.Outside:
		Label(text(placement.name), placement, margin=4, parent=rectangle)
write(canvas, "2-Outside")

# Path: polyline (a connection) and a circle's outline
canvas = Canvas2D(YAxisDirection.Down)
caption(canvas, "LabelModel.Path: LeftOfPath / OnPath / RightOfPath (margin=3)", 0, -30)
line = Polyline((Point2D(0, 0), Point2D(160, 0), Point2D(160, 80), Point2D(300, 80)), stroke=BLACK, parent=canvas)
for fraction in (0.0, 0.5, 1.0):
	Label(text(f"left {fraction}"), LabelPlacement.LeftOfPath, margin=3, fraction=fraction, parent=line)
	Label(text(f"right {fraction}", RED), LabelPlacement.RightOfPath, margin=3, fraction=fraction, parent=line)
Label(text("on 0.25", Fill(RGBAColor(0, 120, 0))), LabelPlacement.OnPath, fraction=0.25, parent=line)
circle = Circle(Point2D(440, 40), 70, stroke=BLACK, parent=canvas)
for index in range(4):
	Label(text(f"left {index / 4}"), LabelPlacement.LeftOfPath, margin=3, fraction=index / 4, parent=circle)
	Label(text(f"right {index / 4}", RED), LabelPlacement.RightOfPath, margin=3, fraction=index / 4, parent=circle)
write(canvas, "3-Path")

# Free: offsets from the reference point (shape: first corner, circle: center, group: offset)
canvas = Canvas2D(YAxisDirection.Down)
caption(canvas, "LabelPlacement.Free: text position = offset from the label origin (red dot)", 0, -30)
rectangle = box(0, 0, 120, 50, canvas)
Label(text("Free (6, 14)", x=6, y=14), LabelPlacement.Free, parent=rectangle)
Label(text("Free (-10, -6)", RED, x=-10, y=-6), LabelPlacement.Free, parent=rectangle)
Circle(Point2D(0, 0), 2, fill=RED, parent=canvas)
circle = Circle(Point2D(220, 25), 25, stroke=BLACK, parent=canvas)
Label(text("Free (30, -20)", x=30, y=-20), LabelPlacement.Free, parent=circle)
Circle(Point2D(220, 25), 2, fill=RED, parent=canvas)
write(canvas, "4-Free")

# Transformations: a box with labels A (TopLeft), B (OutsideRight), C (OutsideBottomLeft) and a port marker, each
# showing its placement after the transformation;
# mirrored at a vertical axis, rotated, and a rotated group (the shape's label turns with the group, the group's not)
canvas = Canvas2D(YAxisDirection.Down)
for index, transform in enumerate(("original", "MirrorX()", "Rotate(90)")):
	caption(canvas, transform, index * 300, -60)
	rectangle = box(index * 300, 0, 90, 40, canvas)
	labels = (
		Label(text("A"), LabelPlacement.TopLeft, margin=3, parent=rectangle),
		Label(text("B", RED), LabelPlacement.OutsideRight, margin=3, parent=rectangle),
		Label(text("C"), LabelPlacement.OutsideBottomLeft, margin=3, parent=rectangle)
	)
	Port("east", Offset2D(90, 10), marker=Circle(Point2D(0, 0), 2.5, fill=RED), parent=rectangle)
	if transform == "MirrorX()":
		rectangle.MirrorX()
	elif transform == "Rotate(90)":
		rectangle.Rotate(90)
	# each label names its placement after the transformation
	for label in labels:
		label.Text.Content = f"{label.Text.Content} ({label.Placement.name})"
caption(canvas, "Group2D(rotation=30)", 900, -60)
group = Group2D(Offset2D(920, 0), rotation=30, parent=canvas)
inner = box(0, 0, 90, 40, group)
Label(text("shape label", RED), LabelPlacement.Center, parent=inner)
Label(text("group label"), LabelPlacement.OutsideBottom, margin=3, parent=group)
write(canvas, "5-Transformations")
