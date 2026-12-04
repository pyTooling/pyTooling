"""Pictures for pyTooling #823 Q4.3: a cached altitude and incircle when the triangle moves. Run with PYTHONPATH=<#823 tree> <out dir>."""
import sys
from pathlib import Path

from pyTooling.Cartesian2D                   import Point2D, Offset2D, Size2D
from pyTooling.Cartesian2D.Groups            import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Shapes            import RightTriangle as GeometricRightTriangle
from pyTooling.Cartesian2D.Drawing           import RightTriangle, LineSegment2D, Circle, Text, Stroke, RGBAColor, Font, \
                                                LineStyle
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
BLACK =  Stroke(1.2, RGBAColor(0, 0, 0))
GHOST =  Stroke(0.8, RGBAColor(170, 170, 170), LineStyle.Dashed)
BLUE =   Stroke(1.2, RGBAColor(0, 90, 200))
ORANGE = Stroke(1.2, RGBAColor(220, 110, 0))
STALE =  Stroke(1.2, RGBAColor(200, 0, 0), LineStyle.Dotted)
FONT =   Font("sans-serif", 6)
CORNERS = ((0, 0), (40, 0), (0, 30))
MOVE =    60


def derived(group: Group2D, dx: float, altitudeStroke: Stroke, circleStroke: Stroke) -> None:
	"""Draw the altitude from the right angle and the incircle of the triangle moved by dx."""
	triangle = GeometricRightTriangle(*(Point2D(x + dx, y) for x, y in CORNERS))
	altitude = triangle.Altitude(triangle.Points[0])
	incircle = triangle.Incircle
	LineSegment2D(altitude.Start.Copy(), altitude.End.Copy(), stroke=altitudeStroke, parent=group)
	Circle(incircle.Center.Copy(), incircle.Radius, stroke=circleStroke, parent=group)


def scene(name: str) -> Canvas2D:
	canvas = Canvas2D(YAxisDirection.Up, Size2D(150, 52))
	group =  Group2D(Offset2D(8, 12), parent=canvas)
	if name == "before":
		RightTriangle(*(Point2D(x, y) for x, y in CORNERS), stroke=BLACK, parent=group)
		derived(group, 0, BLUE, ORANGE)
		Text(Point2D(0, -9), "before: altitude (blue), incircle (orange)", font=FONT, parent=group)
		return canvas

	RightTriangle(*(Point2D(x, y) for x, y in CORNERS), stroke=GHOST, parent=group)
	RightTriangle(*(Point2D(x + MOVE, y) for x, y in CORNERS), stroke=BLACK, parent=group)
	if name == "a":
		derived(group, MOVE, BLUE, ORANGE)
		Text(Point2D(0, -9), "(a) the cached objects move along", font=FONT, parent=group)
	else:
		derived(group, 0, STALE, STALE)
		derived(group, MOVE, BLUE, ORANGE)
		Text(Point2D(0, -9), "(b) old objects stay behind (red)", font=FONT, parent=group)
	return canvas


for name in ("before", "a", "b"):
	MatplotlibRenderer(scene(name), dpi=220).Write(OUT / f"q43-{name}.png")
	print("written", name)
