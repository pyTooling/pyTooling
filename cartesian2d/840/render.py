"""Pictures for pyTooling #840 Q1: a text turned by 30 degrees, mirrored. Run with PYTHONPATH=<#840 tree> <out dir>."""
import sys
from pathlib import Path

from pyTooling.Cartesian2D                   import Point2D, Offset2D, Size2D
from pyTooling.Cartesian2D.Groups            import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing           import LineSegment2D, Circle, Text, TextAlignment, Stroke, Fill, \
                                                RGBAColor, Font, LineStyle
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
AXIS =    Stroke(0.6, RGBAColor(150, 150, 150), LineStyle.Dashed)
BLACK =   RGBAColor(0, 0, 0)
BLUE =    RGBAColor(0, 90, 200)
ORANGE =  RGBAColor(220, 110, 0)
FONT =    Font("sans-serif", 6)
CAPTION = Font("sans-serif", 5)
ANGLE =   30
LEFT =    TextAlignment.Left
RIGHT =   TextAlignment.Right
VARIANTS = {  # caption                                                     MirrorX (x flips)    MirrorY (y flips)
	"a": ("(a) negated, as a group's rotation",                       -ANGLE,      LEFT,  -ANGLE),
	"b": ("(b) kept, only the position moves",                        ANGLE,       LEFT,  ANGLE),
	"c": ("(c) as a true reflection",                                 180 - ANGLE, LEFT,  -ANGLE),
	"d": ("(d) negated, and MirrorX swaps Left and Right alignment",  -ANGLE,      RIGHT, -ANGLE)
}


def text(group: Group2D, x: float, y: float, content: str, rotation: float, alignment: TextAlignment,
         color: RGBAColor) -> None:
	"""Draw a text and a dot at its position."""
	Text(Point2D(x, y), content, font=FONT, alignment=alignment, rotation=rotation, fill=Fill(color), parent=group)
	Circle(Point2D(x, y), 0.8, stroke=None, fill=Fill(color), parent=group)


def scene(name: str) -> Canvas2D:
	caption, mirrorX, alignmentX, mirrorY = VARIANTS[name]
	canvas = Canvas2D(YAxisDirection.Up, Size2D(170, 120))
	group =  Group2D(Offset2D(85, 62), parent=canvas)
	LineSegment2D(Point2D(0, -52), Point2D(0, 52), stroke=AXIS, parent=group)
	LineSegment2D(Point2D(-80, 0), Point2D(80, 0), stroke=AXIS, parent=group)
	text(group, 8, 8, f"original {ANGLE}", ANGLE, LEFT, BLACK)
	text(group, -8, 8, f"MirrorX {mirrorX}", mirrorX, alignmentX, BLUE)
	text(group, 8, -8, f"MirrorY {mirrorY}", mirrorY, LEFT, ORANGE)
	Text(Point2D(-80, -58), caption, font=CAPTION, parent=group)
	return canvas


for name in VARIANTS:
	MatplotlibRenderer(scene(name), dpi=220).Write(OUT / f"q1-{name}.png")
	print("written", name)


def trueReflection() -> None:
	"""Draw variant (e) with matplotlib itself: a true reflection mirrors the glyphs, which pyTooling never does."""
	from matplotlib                     import pyplot
	from matplotlib.font_manager        import FontProperties
	from matplotlib.patches             import PathPatch
	from matplotlib.textpath            import TextPath
	from matplotlib.transforms          import Affine2D

	figure = pyplot.figure(figsize=(170 / 72, 120 / 72), dpi=220)
	axes =   figure.add_axes((0, 0, 1, 1))
	axes.set_xlim(-85, 85)
	axes.set_ylim(-62, 58)
	axes.set_axis_off()
	axes.plot((0, 0), (-52, 52), color="#969696", linewidth=0.6, linestyle="--")
	axes.plot((-80, 80), (0, 0), color="#969696", linewidth=0.6, linestyle="--")
	font =     FontProperties(family=["sans-serif"])
	original = Affine2D().rotate_deg(ANGLE).translate(8, 8)
	for content, mirror, color in (
		(f"original {ANGLE}",    Affine2D(),                "#000000"),
		("MirrorX (reflected)", Affine2D().scale(-1, 1), "#005ac8"),
		("MirrorY (reflected)", Affine2D().scale(1, -1), "#dc6e00")
	):
		path = TextPath((0, 0), content, size=6, prop=font)
		axes.add_patch(PathPatch((original + mirror).transform_path(path), facecolor=color, edgecolor="none"))
		dot = mirror.transform((8, 8))
		axes.plot(dot[0], dot[1], marker="o", markersize=1.6, color=color)

	axes.text(-80, -58, "(e) a true reflection: the glyphs are mirrored too", fontsize=5, family="sans-serif")
	figure.savefig(OUT / "q1-e.png", dpi=220)
	print("written e")


trueReflection()
