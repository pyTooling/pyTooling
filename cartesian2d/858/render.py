"""Pictures for pyTooling #858 Q3: an elliptical arc segment given (a) by its end points, (b) by center, radii and
parametric angles; (c) the three descriptions of a circular ArcSegment2D. Run with PYTHONPATH=<worktree of #858>."""
import sys
from math                                    import cos, sin, radians, atan2, degrees
from pathlib                                 import Path

from pyTooling.Cartesian2D                   import Point2D, Vector2D, Angle, SweepDirection, Shapes
from pyTooling.Cartesian2D.Drawing           import RGBAColor, Stroke, Fill, LineStyle, Circle, Ellipse, Text, \
                                                    TextAlignment, LineSegment2D, ArcSegment2D, EllipticalArcSegment2D
from pyTooling.Cartesian2D.Groups            import Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer

OUT =   Path(sys.argv[1])
S =     40                                        # points per unit
THIN =  Stroke(1, RGBAColor(0x99, 0x99, 0x99))
DOT =   Stroke(1, RGBAColor(0x99, 0x99, 0x99), LineStyle.Dotted)
DASH =  Stroke(1.2, RGBAColor(0x20, 0x60, 0xc0), LineStyle.Dashed)
ARC =   Stroke(3, RGBAColor(0xd0, 0x20, 0x20))
BLACK = Fill(RGBAColor(0, 0, 0))
BLUE =  Fill(RGBAColor(0x20, 0x60, 0xc0))
RED =   Fill(RGBAColor(0xd0, 0x20, 0x20))
A, B, TILT = 4, 2, 20                             # radii, axis angle in degrees

def p(x, y):
	return Point2D(x * S, y * S)

def onEllipse(cx, cy, t):                         # parametric angle t in degrees, tilted axis
	u = (cos(radians(TILT)), sin(radians(TILT)))
	v = (-u[1], u[0])
	x = A * cos(radians(t))
	y = B * sin(radians(t))
	return (cx + x * u[0] + y * v[0], cy + x * u[1] + y * v[1])

def dot(canvas, xy, fill=BLACK):
	Circle(p(*xy), 4, fill=fill, parent=canvas)

def text(canvas, xy, content, fill=BLACK, alignment=TextAlignment.Left):
	Text(p(*xy), content, fill=fill, alignment=alignment, parent=canvas)

def ellipseBase(canvas, cx, cy):
	Ellipse(p(cx, cy), A * S, B * S, direction=Vector2D(cos(radians(TILT)), sin(radians(TILT))), stroke=THIN, parent=canvas)
	a = onEllipse(cx, cy, 0)
	b = onEllipse(cx, cy, 90)
	LineSegment2D(p(cx, cy), p(*a), stroke=DASH, parent=canvas)
	LineSegment2D(p(cx, cy), p(*b), stroke=DASH, parent=canvas)
	text(canvas, ((cx + a[0]) / 2, (cy + a[1]) / 2 - 0.45), "firstRadius", BLUE)
	text(canvas, ((cx + b[0]) / 2 - 1.9, (cy + b[1]) / 2), "secondRadius", BLUE)
	dot(canvas, (cx, cy))
	text(canvas, (cx + 0.15, cy - 0.45), "center")
	text(canvas, (a[0] + 0.2, a[1] - 0.1), "direction (axis)", BLUE)

T0, W = 40, 110                                   # parametric start and sweep
axis = Vector2D(cos(radians(TILT)), sin(radians(TILT)))

# (a) end points first
canvas = Canvas2D(YAxisDirection.Up)
ellipseBase(canvas, 0, 0)
s = onEllipse(0, 0, T0)
e = onEllipse(0, 0, T0 + W)
EllipticalArcSegment2D(p(*s), p(*e), p(0, 0), A * S, B * S, direction=axis, sweepDirection=SweepDirection.Counterclockwise, stroke=ARC, parent=canvas)
dot(canvas, s, RED); dot(canvas, e, RED)
text(canvas, (s[0] + 0.2, s[1] + 0.1), "start", RED); text(canvas, (e[0] - 0.2, e[1] + 0.15), "end", RED, TextAlignment.Right)
text(canvas, (0, -3.4), "(a) EllipticalArcSegment2D(start, end, center, firstRadius, secondRadius, direction=..., sweepDirection=...)", alignment=TextAlignment.Center)
MatplotlibRenderer(canvas, margin=20).Write(OUT / "q3-a-points.png")

# (b) angles: parametric angles shown on the auxiliary circle of radius a
canvas = Canvas2D(YAxisDirection.Up)
ellipseBase(canvas, 0, 0)
Circle(p(0, 0), A * S, stroke=DOT, parent=canvas)
EllipticalArcSegment2D.FromAngles(p(0, 0), A * S, B * S, Angle(degrees=T0), Angle(degrees=W), direction=axis, stroke=ARC, parent=canvas)
for t, name in ((T0, "startAngle"), (T0 + W, "startAngle + sweepAngle")):
	u = (cos(radians(TILT)), sin(radians(TILT)))
	v = (-u[1], u[0])
	c = (A * cos(radians(t)) * u[0] + A * sin(radians(t)) * v[0], A * cos(radians(t)) * u[1] + A * sin(radians(t)) * v[1])
	q = onEllipse(0, 0, t)
	LineSegment2D(p(0, 0), p(*c), stroke=DOT, parent=canvas)
	LineSegment2D(p(*c), p(*q), stroke=DOT, parent=canvas)
	dot(canvas, c, BLUE); dot(canvas, q, RED)
	text(canvas, (c[0] + (0.2 if t < 90 else -0.2), c[1] + 0.2), f"{name} = {t}°", BLUE, TextAlignment.Left if t < 90 else TextAlignment.Right)
polar = degrees(atan2(*reversed(onEllipse(0, 0, T0)))) - TILT
text(canvas, (0, -4.6), f"(b) EllipticalArcSegment2D(center, firstRadius, secondRadius, startAngle, sweepAngle, direction=...)", alignment=TextAlignment.Center)
text(canvas, (0, -5.2), f"parametric angle {T0}° (on the dotted circle), the direction from the center to the point is {polar:.1f}°", alignment=TextAlignment.Center)
MatplotlibRenderer(canvas, margin=20).Write(OUT / "q3-b-angles.png")

# (c) circular ArcSegment2D: three descriptions
canvas = Canvas2D(YAxisDirection.Up)
R = 2.5
for i, title in enumerate(("start, end, center=..., direction=...", "start, end, arcPoint=...", "start, end, chordPosition=..., height=...")):
	cx = i * 7.5
	Circle(p(cx, 0), R * S, stroke=THIN, parent=canvas)
	s = (cx + R * cos(radians(20)), R * sin(radians(20)))
	e = (cx + R * cos(radians(150)), R * sin(radians(150)))
	ArcSegment2D(p(*s), p(*e), center=p(cx, 0), direction=SweepDirection.Counterclockwise, stroke=ARC, parent=canvas)
	dot(canvas, s, RED); dot(canvas, e, RED)
	text(canvas, (s[0] + 0.15, s[1] - 0.1), "start", RED); text(canvas, (e[0] - 0.15, e[1] + 0.1), "end", RED, TextAlignment.Right)
	if i == 0:
		dot(canvas, (cx, 0)); text(canvas, (cx + 0.15, -0.45), "center")
		text(canvas, (cx, R + 0.4), "direction = counterclockwise", alignment=TextAlignment.Center)
	elif i == 1:
		m = (cx + R * cos(radians(80)), R * sin(radians(80)))
		dot(canvas, m, BLUE); text(canvas, (m[0] + 0.15, m[1] + 0.15), "arcPoint", BLUE)
	else:
		LineSegment2D(p(*s), p(*e), stroke=DASH, parent=canvas)
		mid = ((s[0] + e[0]) / 2, (s[1] + e[1]) / 2)
		dx, dy = e[0] - s[0], e[1] - s[1]
		length = (dx * dx + dy * dy) ** 0.5
		nx, ny = dy / length, -dx / length
		top = (cx + R * nx, R * ny)
		LineSegment2D(p(*mid), p(*top), stroke=DASH, parent=canvas)
		text(canvas, (mid[0] + 0.1, mid[1] - 0.5), "chordPosition 0.5", BLUE)
		text(canvas, ((mid[0] + top[0]) / 2 + 0.15, (mid[1] + top[1]) / 2), "height", BLUE)
	text(canvas, (cx, -R - 0.7), f"ArcSegment2D({title})", alignment=TextAlignment.Center)
text(canvas, (7.5, -R - 1.4), "(c) the three descriptions of a circular arc segment, all the same arc", alignment=TextAlignment.Center)
MatplotlibRenderer(canvas, margin=20).Write(OUT / "q3-c-circular.png")
print("ok")
