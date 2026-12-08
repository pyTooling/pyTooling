"""Pictures for pyTooling #845 (star polygons): option (a) regular star polygons {n/k}, option (b) stars with an outer
and an inner radius. Rendered by pyTooling's own Matplotlib renderer (run with PYTHONPATH=/work/pyTooling)."""
import sys
from math                                    import cos, sin, radians
from pathlib                                 import Path

from pyTooling.Cartesian2D                   import Point2D, LineSegment2D as GeometricLineSegment2D
from pyTooling.Cartesian2D.Drawing           import RGBAColor, Stroke, Fill, LineStyle, Circle, Text, TextAlignment, \
                                                    Polygon, Path as DrawablePath, RegularPolygon
from pyTooling.Cartesian2D.Groups            import Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer

OUT =    Path(sys.argv[1])
R =      80                                              # circumradius
GAP =    230                                             # distance of two pictures
SHAPE =  Stroke(2, RGBAColor(0, 0, 0))
AREA =   Fill(RGBAColor(0xcc, 0xe0, 0xff))
AREA2 =  Fill(RGBAColor(0xff, 0xdd, 0xcc))
OUTER =  Stroke(1, RGBAColor(0x90, 0x20, 0x90), LineStyle.Dotted)
INNER =  Stroke(1, RGBAColor(0x20, 0x90, 0x20), LineStyle.Dotted)
BLACK =  Fill(RGBAColor(0, 0, 0))


def corner(cx, cy, radius, angle):
	return Point2D(cx + radius * cos(radians(angle)), cy + radius * sin(radians(angle)))


def label(canvas, cx, cy, text):
	Text(Point2D(cx, cy - R - 28), text, alignment=TextAlignment.Center, fill=BLACK, parent=canvas)


def starPolygon(canvas, cx, cy, n, k):
	"""{n/k}: connect every k-th of n points; one closed, self-intersecting path."""
	points =   [corner(cx, cy, R, 90 + 360 * i * k / n) for i in range(n)]
	segments = [GeometricLineSegment2D(points[i], points[(i + 1) % n]) for i in range(n)]
	DrawablePath(segments, closed=True, stroke=SHAPE, fill=AREA, parent=canvas)
	Circle(Point2D(cx, cy), R, stroke=OUTER, parent=canvas)
	label(canvas, cx, cy, f"(a) {{{n}/{k}}}")


def compound(canvas, cx, cy, n, k):
	"""{n/k} with gcd(n, k) > 1: k regular polygons of n/k corners."""
	count = n // k
	for index in range(k):
		RegularPolygon(
			[corner(cx, cy, R, 90 + 360 * (index + k * i) / n) for i in range(count)],
			stroke=SHAPE,
			fill=AREA if index % 2 == 0 else AREA2,
			parent=canvas
		)
	Circle(Point2D(cx, cy), R, stroke=OUTER, parent=canvas)
	label(canvas, cx, cy, f"(a) compound {{{n}/{k}}}")


def star(canvas, cx, cy, tips, innerRadius):
	"""Simple polygon of 2 * tips corners, alternating between the outer and the inner radius."""
	points = [corner(cx, cy, R if i % 2 == 0 else innerRadius, 90 + 180 * i / tips) for i in range(2 * tips)]
	Polygon(points, stroke=SHAPE, fill=AREA, parent=canvas)
	Circle(Point2D(cx, cy), R, stroke=OUTER, parent=canvas)
	Circle(Point2D(cx, cy), innerRadius, stroke=INNER, parent=canvas)
	label(canvas, cx, cy, f"(b) {tips} tips, inner {innerRadius / R:.2f} R")


canvas = Canvas2D(YAxisDirection.Up)
starPolygon(canvas, 0 * GAP, 0, 5, 2)
starPolygon(canvas, 1 * GAP, 0, 7, 2)
starPolygon(canvas, 2 * GAP, 0, 7, 3)
starPolygon(canvas, 3 * GAP, 0, 8, 3)
compound(canvas, 4 * GAP, 0, 6, 2)
MatplotlibRenderer(canvas, margin=20).Write(OUT / "a-star-polygons.png")

canvas = Canvas2D(YAxisDirection.Up)
star(canvas, 0 * GAP, 0, 5, R * 0.382)
star(canvas, 1 * GAP, 0, 5, R * 0.5)
star(canvas, 2 * GAP, 0, 6, R * 0.5)
star(canvas, 3 * GAP, 0, 8, R * 0.6)
star(canvas, 4 * GAP, 0, 12, R * 0.75)
MatplotlibRenderer(canvas, margin=20).Write(OUT / "b-stars.png")
print("ok")
