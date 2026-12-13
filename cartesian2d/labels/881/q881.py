"""
Renderings for the discussion of pyTooling #881 (Q6, Q8, Q10, Q11) with the MatplotlibRenderer.

Run with PYTHONPATH=/work/_worktrees/pyTooling-shape-labels (branch claude/cartesian2d-labels-shapes). Options that
aren't built are prototyped here: computed positions on free labels, or a nested group for "turns with the frame".
"""
from math import hypot, sqrt
from pathlib import Path

from pyTooling.Cartesian2D                   import Point2D, Offset2D
from pyTooling.Cartesian2D.Shapes            import Label, LabelPlacement, Port
from pyTooling.Cartesian2D.Groups            import Canvas2D, Group2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing           import Circle, Fill, Font, LineSegment2D, LineStyle, Polygon, Polyline, \
                                                    Rectangle, RGBAColor, Stroke, Text, TextAlignment, VerticalAnchor
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer

OUTPUT = Path(__file__).parent / "png" / "q881"
BLACK =  Stroke(1, RGBAColor(0, 0, 0))
GRAY =   Stroke(0.6, RGBAColor(150, 150, 150), LineStyle.Dotted)
BLUE =   Fill(RGBAColor(0, 70, 160))
RED =    Fill(RGBAColor(190, 30, 30))
GREEN =  Fill(RGBAColor(0, 120, 0))
FONT =   Font("sans-serif", 8)
SMALL =  Font("sans-serif", 6.5)
MARGIN = 3


def text(content: str, fill: Fill = BLUE, x: float = 0, y: float = 0, font: Font = FONT) -> Text:
	return Text(Point2D(x, y), content, font=font, fill=fill)


def box(x: float, y: float, width: float, height: float, parent=None) -> Rectangle:
	return Rectangle(
		Point2D(x, y), Point2D(x, y + height), Point2D(x + width, y + height), Point2D(x + width, y),
		stroke=BLACK, parent=parent
	)


def caption(canvas: Canvas2D, content: str, x: float, y: float, size: float = 9) -> None:
	Text(Point2D(x, y), content, font=Font("sans-serif", size, bold=True), parent=canvas)


def note(canvas: Canvas2D, content: str, x: float, y: float, fill: Fill = Fill(RGBAColor(90, 90, 90))) -> None:
	Text(Point2D(x, y), content, font=SMALL, fill=fill, parent=canvas)


def dot(canvas, x: float, y: float, fill: Fill = RED, radius: float = 1.8) -> None:
	Circle(Point2D(x, y), radius, fill=fill, parent=canvas)


def arrow(canvas, x0: float, y0: float, x1: float, y1: float, fill: Fill = GREEN) -> None:
	length = hypot(x1 - x0, y1 - y0)
	if length == 0:
		return
	ux = (x1 - x0) / length
	uy = (y1 - y0) / length
	head = min(4.0, length / 2)
	bx =   x1 - ux * head
	by =   y1 - uy * head
	LineSegment2D(Point2D(x0, y0), Point2D(bx, by), stroke=Stroke(0.8, fill.Color), parent=canvas)
	Polygon((Point2D(x1, y1), Point2D(bx - uy * head / 2, by + ux * head / 2), Point2D(bx + uy * head / 2, by - ux * head / 2)), fill=fill, parent=canvas)


def write(canvas: Canvas2D, name: str) -> None:
	path = OUTPUT / f"{name}.png"
	MatplotlibRenderer(canvas, margin=12, dpi=200, background=RGBAColor(255, 255, 255)).Write(path)
	print(path)


def textSize(content: str, font: Font = FONT) -> tuple[float, float]:
	"""Estimated width and height of a one-line text, as Text.BoundingBox computes it."""
	return len(content) * font.CharacterWidth * font.Size, font.Size


def freeLabel(shape, content: str, x: float, y: float, fill: Fill = BLUE, alignment=TextAlignment.Center,
              anchor=VerticalAnchor.Middle, font: Font = FONT) -> Label:
	"""Prototype: a label at an absolute point of the shape's frame, as a free label relative to the label origin."""
	origin = shape.ReferencePoint
	t =      Text(Point2D(x - origin.X, y - origin.Y), content, font=font, fill=fill, alignment=alignment, anchor=anchor)
	return Label(t, LabelPlacement.Free, parent=shape)


def beside(shape, content: str, px: float, py: float, nx: float, ny: float, fill: Fill = BLUE, margin: float = MARGIN) -> None:
	"""Prototype: a centered label beside a point along a unit normal, its estimated box 'margin' away (like LeftOfPath)."""
	width, height = textSize(content)
	distance =      margin + (abs(nx) * width + abs(ny) * height) / 2
	freeLabel(shape, content, px + distance * nx, py + distance * ny, fill)


def leftNormal(dx: float, dy: float) -> tuple[float, float]:
	"""Visual left of a direction on a canvas with the y-axis pointing down (unit vector)."""
	length = hypot(dx, dy)
	return dy / length, -dx / length


# ==================================================================================================================== #
# Q6 - rotation: (a) upright (built) vs. (b) turning with the element
# ==================================================================================================================== #
canvas = Canvas2D(YAxisDirection.Down)
caption(canvas, "Q6 - a rectangle with an inside, an outside and a free label, rotated by 0, 30, 90 degrees", 0, -70, 10)
for column, angle in enumerate((0, 30, 90)):
	x = 90 + column * 230
	caption(canvas, f"rotation {angle}", x - 25, -45, 8)

caption(canvas, "(a) labels upright (as built): Rotate(angle)", -80, -18, 8)
caption(canvas, "(b) labels turn with the element: glyph angle += rotation, position turns too", -80, 132, 8)
for column, angle in enumerate((0, 30, 90)):
	cx = 90 + column * 230
	# (a) built: the shape's points rotate, the labels are recomputed and stay upright
	rectangle = box(cx - 45, 40, 90, 40, canvas)
	Label(text("inside"), LabelPlacement.Center, parent=rectangle)
	Label(text("outside", RED), LabelPlacement.OutsideTop, margin=MARGIN, parent=rectangle)
	Label(text("free (0, +52)", GREEN, x=0, y=52), LabelPlacement.Free, parent=rectangle)
	rectangle.Rotate(angle)
	dot(canvas, rectangle.ReferencePoint.X, rectangle.ReferencePoint.Y)

	# (b) prototype: the same rectangle in a group rotated by the angle - its labels turn with the group's frame
	group =     Group2D(Offset2D(cx, 210), rotation=angle, parent=canvas)
	rectangle = box(-45, -20, 90, 40, group)
	Label(text("inside"), LabelPlacement.Center, parent=rectangle)
	Label(text("outside", RED), LabelPlacement.OutsideTop, margin=MARGIN, parent=rectangle)
	Label(text("free (0, +52)", GREEN, x=0, y=52), LabelPlacement.Free, parent=rectangle)
	dot(group, -45, -20)

note(canvas, "red dot: the rectangle's reference point (first corner), the origin of the free label (text left-aligned, on its baseline)", -80, 300)
write(canvas, "q6-rotation")


# ==================================================================================================================== #
# Q8 - group labels: (a) group's frame, upright (built) vs. (b) children's coordinates, turning like the ports
# ==================================================================================================================== #
canvas = Canvas2D(YAxisDirection.Down)
caption(canvas, "Q8 - a group (rectangle + circle) with two labels and a port, group rotation 0 and 30 degrees", 0, -70, 10)
caption(canvas, "rotation 0", 60, -45, 8)
caption(canvas, "rotation 30", 330, -45, 8)
caption(canvas, "(a) group labels in the group's frame, placed at its bounding box, upright (as built)", -40, -18, 8)
caption(canvas, "(b) group labels in the children's coordinates, turning with the group like its ports", -40, 152, 8)
for column, angle in enumerate((0, 30)):
	x = 40 + column * 270
	# (a) built
	group = Group2D(Offset2D(x, 30), rotation=angle, parent=canvas)
	box(0, 0, 100, 50, group)
	Circle(Point2D(140, 25), 20, stroke=BLACK, parent=group)
	Port("out", Offset2D(160, 25), marker=Circle(Point2D(0, 0), 2.5, fill=RED), parent=group)
	Label(text("TopLeft (inside)"), LabelPlacement.TopLeft, margin=MARGIN, parent=group)
	Label(text("OutsideBottom", RED), LabelPlacement.OutsideBottom, margin=MARGIN, parent=group)

	# (b) prototype: an outer group carries the rotation; the labels belong to an unrotated inner group in its children's
	#     coordinates, so they are placed at the unrotated bounding box and turn with the outer group's frame
	outer = Group2D(Offset2D(x, 200), rotation=angle, parent=canvas)
	inner = Group2D(parent=outer)
	box(0, 0, 100, 50, inner)
	Circle(Point2D(140, 25), 20, stroke=BLACK, parent=inner)
	Port("out", Offset2D(160, 25), marker=Circle(Point2D(0, 0), 2.5, fill=RED), parent=inner)
	Label(text("TopLeft (inside)"), LabelPlacement.TopLeft, margin=MARGIN, parent=inner)
	Label(text("OutsideBottom", RED), LabelPlacement.OutsideBottom, margin=MARGIN, parent=inner)

write(canvas, "q8-group")


# ==================================================================================================================== #
# Q10 - labels along a polyline
# ==================================================================================================================== #
POINTS = ((0, 0), (200, 0), (200, 40), (300, 120), (360, 120))  # long, short, oblique, short segment


def polyline(canvas: Canvas2D, x: float, y: float) -> Polyline:
	return Polyline(tuple(Point2D(px + x, py + y) for px, py in POINTS), stroke=BLACK, parent=canvas)


def bends(x: float, y: float, points=POINTS) -> list[tuple[float, float]]:
	return [(px + x, py + y) for px, py in points]


BEND_POINTS = ((0, 0), (200, 0), (200, 90), (300, 170), (400, 170))  # the bends further apart


def bendline(canvas: Canvas2D, x: float, y: float) -> Polyline:
	return Polyline(tuple(Point2D(px + x, py + y) for px, py in BEND_POINTS), stroke=BLACK, parent=canvas)


# --- whole path (built) ----------------------------------------------------------------------------------------------
canvas = Canvas2D(YAxisDirection.Down)
caption(canvas, "Q10 (as built) - one fraction of the whole path: 0, 0.5, 1  x  left / on / right of the path", 0, -50, 10)
note(canvas, "left / right are seen in the path's direction (start -> end): on the first segment left = above; at 0.5 the path runs down, so left = right side of the page", 0, -32)
line = polyline(canvas, 0, 0)
for fraction in (0.0, 0.5, 1.0):
	point = line.PointAtFraction(fraction)
	dot(canvas, point.X, point.Y)
	Label(text(f"{fraction} left"), LabelPlacement.LeftOfPath, margin=14, fraction=fraction, parent=line)
	Label(text(f"{fraction} on", GREEN), LabelPlacement.OnPath, fraction=fraction, parent=line)
	Label(text(f"{fraction} right", RED), LabelPlacement.RightOfPath, margin=14, fraction=fraction, parent=line)
note(canvas, "Label(text, LabelPlacement.LeftOfPath | OnPath | RightOfPath, fraction=f, margin=14)  -  f of the whole length (428 = 200 + 40 + 128 + 60)", 0, 160)
write(canvas, "q10-whole")


# --- bend points: two readings -----------------------------------------------------------------------------------------
canvas = Canvas2D(YAxisDirection.Down)
caption(canvas, "Q10 - labels at the bend points: left / center / right of bend k", 0, -50, 10)
caption(canvas, "(i) along the bisector: left / right side of the path at the bend (outside / inside of the corner), center on the point", 0, -25, 8)
line = bendline(canvas, 0, 0)
points = bends(0, 0, BEND_POINTS)
for k in range(1, len(points) - 1):
	(ax, ay), (bx, by), (cx, cy) = points[k - 1], points[k], points[k + 1]
	n1 = leftNormal(bx - ax, by - ay)
	n2 = leftNormal(cx - bx, cy - by)
	length = hypot(n1[0] + n2[0], n1[1] + n2[1])
	nx, ny = (n1[0] + n2[0]) / length, (n1[1] + n2[1]) / length
	dot(canvas, bx, by)
	beside(line, f"bend {k} left", bx, by, nx, ny)
	beside(line, f"bend {k} right", bx, by, -nx, -ny, RED)
	freeLabel(line, f"bend {k}", bx, by, GREEN, anchor=VerticalAnchor.Bottom)

caption(canvas, "(ii) beside the point on the page: left = left of the point (right-aligned), right = right of it, center = above", 0, 225, 8)
line = bendline(canvas, 0, 270)
points = bends(0, 270, BEND_POINTS)
for k in range(1, len(points) - 1):
	bx, by = points[k]
	dot(canvas, bx, by)
	freeLabel(line, f"bend {k} left", bx - MARGIN, by, BLUE, alignment=TextAlignment.Right)
	freeLabel(line, f"bend {k} right", bx + MARGIN, by, RED, alignment=TextAlignment.Left)
	freeLabel(line, f"bend {k} center", bx, by - MARGIN, GREEN, anchor=VerticalAnchor.Bottom)
note(canvas, "(i) follows the path (mirrors and rotates with it, never on the line); (ii) is page-oriented and may lie on a segment (bend 1 right / bend 3 right)", 0, 480)
write(canvas, "q10-bends")


# --- segment fraction vs. whole-path fraction -------------------------------------------------------------------------
canvas = Canvas2D(YAxisDirection.Down)
caption(canvas, "Q10 - segment-relative fraction vs. whole-path fraction", 0, -50, 10)
caption(canvas, "(a) segment k, t = 0.5 within the segment: always the segment's middle", 0, -25, 8)
line =   polyline(canvas, 0, 0)
points = bends(0, 0)
for k in range(len(points) - 1):
	(ax, ay), (bx, by) = points[k], points[k + 1]
	px, py = ax + (bx - ax) / 2, ay + (by - ay) / 2
	nx, ny = leftNormal(bx - ax, by - ay)
	dot(canvas, px, py)
	beside(line, f"k={k}, t=0.5", px, py, nx, ny)

caption(canvas, "(b) whole-path fraction (k + 0.5) / 4 = 0.125, 0.375, 0.625, 0.875: lands by length, not by segment", 0, 175, 8)
line = polyline(canvas, 0, 220)
for k in range(4):
	fraction = (k + 0.5) / 4
	point =    line.PointAtFraction(fraction)
	dot(canvas, point.X, point.Y)
	Label(text(f"f={fraction}"), LabelPlacement.LeftOfPath, margin=MARGIN, fraction=fraction, parent=line)
note(canvas, "segment lengths 200, 40, 128, 60: f=0.125 and f=0.375 are both on the first segment; the short segments 1 and 3 get no label in (b)", 0, 380)
write(canvas, "q10-segments")


# ==================================================================================================================== #
# Q11 - margin vs. an additional offset (built: the text's position is the offset from the label's position)
# ==================================================================================================================== #
canvas = Canvas2D(YAxisDirection.Down)
caption(canvas, "Q11 - margin (along the outward direction) and an offset (dx, dy) applied after the placement", 0, -60, 10)
note(canvas, "red: anchor point with margin 0   green arrow: margin   purple arrow: offset (the text's own position, relative to the label's position)", 0, -42)
PURPLE = Fill(RGBAColor(130, 40, 160))


def show(shape, placement: LabelPlacement, offset: tuple[float, float], margin: float = 14, **kwargs) -> None:
	content = f"{placement.name}, margin {margin}, offset {offset}"
	bare =    Label(text(""), placement, margin=0, parent=shape, **kwargs).Position
	label =   Label(text(content, x=offset[0], y=offset[1]), placement, margin=margin, parent=shape, **kwargs)
	placed =  label.Position
	dot(canvas, bare.X, bare.Y)
	arrow(canvas, bare.X, bare.Y, placed.X, placed.Y, GREEN)
	dot(canvas, placed.X, placed.Y, GREEN, 1.2)
	arrow(canvas, placed.X, placed.Y, placed.X + offset[0], placed.Y + offset[1], PURPLE)


rectangle = box(0, 0, 220, 100, canvas)
show(rectangle, LabelPlacement.TopLeft, (20, 10))
show(rectangle, LabelPlacement.OutsideRight, (10, -20))
line = Polyline((Point2D(0, 190), Point2D(320, 190)), stroke=BLACK, parent=canvas)
show(line, LabelPlacement.LeftOfPath, (40, -15), fraction=0.2)
note(canvas, "path placement (fraction 0.2): the margin arrow ends at the text's center: margin + half the text's height", 0, 215)
write(canvas, "q11-offset")
