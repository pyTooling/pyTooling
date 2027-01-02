# ==================================================================================================================== #
#             _____           _ _               ____           _            _             ____  ____                   #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  / ___|__ _ _ __| |_ ___  ___(_) __ _ _ __ |___ \|  _ \                  #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` || |   / _` | '__| __/ _ \/ __| |/ _` | '_ \  __) | | | |                 #
# | |_) | |_| || | (_) | (_) | | | | | | (_| || |__| (_| | |  | ||  __/\__ \ | (_| | | | |/ __/| |_| |                 #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)____\__,_|_|   \__\___||___/_|\__,_|_| |_|_____|____/                  #
# |_|    |___/                          |___/                                                                          #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany                                                            #
#                                                                                                                      #
# Licensed under the Apache License, Version 2.0 (the "License");                                                      #
# you may not use this file except in compliance with the License.                                                     #
# You may obtain a copy of the License at                                                                              #
#                                                                                                                      #
#   http://www.apache.org/licenses/LICENSE-2.0                                                                         #
#                                                                                                                      #
# Unless required by applicable law or agreed to in writing, software                                                  #
# distributed under the License is distributed on an "AS IS" BASIS,                                                    #
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.                                             #
# See the License for the specific language governing permissions and                                                  #
# limitations under the License.                                                                                       #
#                                                                                                                      #
# SPDX-License-Identifier: Apache-2.0                                                                                  #
# ==================================================================================================================== #
#
"""
Unit tests for :mod:`pyTooling.Cartesian2D.Render.TikZ`.
"""
from math                              import cos, radians, sin
from pathlib                           import Path
from re                                import search
from tempfile                          import TemporaryDirectory

from pyTooling.Cartesian2D             import Angle, Point2D, Offset2D, Size2D, Vector2D, SweepDirection, Shapes, \
                                              ArcCorner, ChamferCorner, \
                                              LineSegment2D as GeometricLineSegment2D, \
                                              ArcSegment2D as GeometricArcSegment2D, \
                                              EllipticalArcSegment2D as GeometricEllipticalArcSegment2D, \
                                              QuadraticBezierSegment2D as GeometricQuadraticBezierSegment2D, \
                                              CubicBezierSegment2D as GeometricCubicBezierSegment2D
from pyTooling.Cartesian2D.Groups      import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing     import TextAlignment, VerticalAnchor, LineStyle, FontStyle, RGBAColor, \
                                              CurrentColor, Stroke, Fill, PatternFill, HatchFill, CrossHatchFill, \
                                              DotFill, Font, LineSegment2D, ArcSegment2D, EllipticalArcSegment2D, \
                                              QuadraticBezierSegment2D, CubicBezierSegment2D, Polygon, Rectangle, \
                                              CorneredPolygon, Circle, Ellipse, CircularSector, CircularSegment, \
                                              Annulus, AnnularSector, EllipticalSector, EllipticalSegment, \
                                              Path as DrawablePath, Polyline, Text
from pyTooling.Cartesian2D.Render      import UnsupportedCharacterWarning
from pyTooling.Cartesian2D.Render.TikZ import TikZRenderer
from pyTooling.Warning                 import WarningCollector
from pyTooling.Testing                 import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


BLACK = Stroke(1, RGBAColor(0, 0, 0))


def _CorneredPolygon() -> CorneredPolygon:
	return CorneredPolygon(
		(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2)),
		{0: ChamferCorner(0.5), 2: ArcCorner(1)},
		stroke=BLACK
	)


def _Lines(*children: object, direction: YAxisDirection = YAxisDirection.Up) -> list[str]:
	canvas = Canvas2D(direction, Size2D(100, 50), children)
	return TikZRenderer(canvas).Render().splitlines()


def _Child(*children: object, direction: YAxisDirection = YAxisDirection.Up) -> str:
	return _Lines(*children, direction=direction)[2].strip()


class Construction(Testcase):
	def test_FontFamilies_Default(self) -> None:
		renderer = TikZRenderer(Canvas2D())

		self.assertDictEqual(TikZRenderer.FONT_FAMILIES, renderer.FontFamilies)

	def test_FontFamilies(self) -> None:
		renderer = TikZRenderer(Canvas2D(), fontFamilies={"DejaVu Sans": r"\sffamily"})

		self.assertDictEqual({"DejaVu Sans": r"\sffamily"}, renderer.FontFamilies)

	def test_FontFamiliesList(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = TikZRenderer(Canvas2D(), fontFamilies=[])

		self.assertEqual("Parameter 'fontFamilies' is not a mapping.", str(context.exception))
		self.assertListEqual(["Got type 'list'."], context.exception.__notes__)

	def test_FontFamiliesKeyInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = TikZRenderer(Canvas2D(), fontFamilies={1: r"\sffamily"})

		self.assertEqual("A key of parameter 'fontFamilies' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_FontFamiliesValueNone(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = TikZRenderer(Canvas2D(), fontFamilies={"serif": None})

		self.assertEqual("A value of parameter 'fontFamilies' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'NoneType' for font family 'serif'."], context.exception.__notes__)


class Picture(Testcase):
	def test_Picture(self) -> None:
		lines = _Lines()

		self.assertListEqual(
			["\\begin{tikzpicture}[x=1pt, y=1pt]", "\t\\useasboundingbox (0,0) rectangle (100,50);", "\\end{tikzpicture}"],
			lines
		)

	def test_Down(self) -> None:
		lines = _Lines(direction=YAxisDirection.Down)

		self.assertEqual("\t\\useasboundingbox (0,0) rectangle (100,-50);", lines[1])

	def test_Margin(self) -> None:
		lines = TikZRenderer(Canvas2D(size=Size2D(100, 50)), margin=5).Render().splitlines()

		self.assertEqual("\t\\useasboundingbox (-5,-5) rectangle (105,55);", lines[1])

	def test_Element(self) -> None:
		canvas = Canvas2D()
		group =  Group2D(Offset2D(100, 200), parent=canvas)
		circle = Circle(Point2D(10, 20), 5, parent=group)
		lines =  TikZRenderer(circle).Render().splitlines()

		self.assertEqual("\t\\useasboundingbox (105,215) rectangle (115,225);", lines[1])
		self.assertEqual("\t\\begin{scope}[shift={(100,200)}]", lines[2])
		self.assertEqual("\t\t\\path (10,20) circle[radius=5];", lines[3])
		self.assertEqual("\t\\end{scope}", lines[4])

	def test_Unsupported(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = _Lines(Shapes.Circle(Point2D(0, 0), 1))

		self.assertEqual("Element is not supported by 'TikZRenderer'.", str(context.exception))

	def test_Write(self) -> None:
		canvas = Canvas2D(size=Size2D(10, 10))
		Circle(Point2D(5, 5), 2, stroke=BLACK, parent=canvas)

		with TemporaryDirectory() as directory:
			path = Path(directory) / "Drawing.tex"
			TikZRenderer(canvas).Write(path)

			self.assertEqual(TikZRenderer(canvas).Render(), path.read_text(encoding="utf-8"))


class Elements(Testcase):
	def test_LineSegment(self) -> None:
		line = _Child(LineSegment2D(Point2D(1, 2), Point2D(3, 4)))

		self.assertEqual("\\path (1,2) -- (3,4);", line)

	def test_LineSegment_Down(self) -> None:
		line = _Child(LineSegment2D(Point2D(1, 2), Point2D(3, 4)), direction=YAxisDirection.Down)

		self.assertEqual("\\path (1,-2) -- (3,-4);", line)

	def test_ArcSegment(self) -> None:
		arc = ArcSegment2D(Point2D(0, 0), Point2D(20, 0), center=Point2D(10, 0), direction=SweepDirection.Counterclockwise)

		self.assertEqual("\\path (0,0) arc[start angle=180, delta angle=180, radius=10];", _Child(arc))

	def test_ArcSegment_Down(self) -> None:
		arc = ArcSegment2D(Point2D(0, 0), Point2D(20, 0), center=Point2D(10, 0), direction=SweepDirection.Counterclockwise)

		self.assertEqual(
			"\\path (0,0) arc[start angle=-180, delta angle=-180, radius=10];",
			_Child(arc, direction=YAxisDirection.Down)
		)

	def test_EllipticalArcSegment(self) -> None:
		arc = EllipticalArcSegment2D(Point2D(4, 0), Point2D(0, 2), Point2D(0, 0), 4, 2)

		self.assertEqual("\\path (4,0) arc[start angle=0, delta angle=90, x radius=4, y radius=2];", _Child(arc))

	def test_EllipticalArcSegment_Down(self) -> None:
		arc = EllipticalArcSegment2D(Point2D(4, 0), Point2D(0, 2), Point2D(0, 0), 4, 2)

		self.assertEqual(
			"\\path (4,0) arc[start angle=0, delta angle=-90, x radius=4, y radius=2];",
			_Child(arc, direction=YAxisDirection.Down)
		)

	def test_EllipticalArcSegment_Tilted(self) -> None:
		"""A tilted first axis rotates the arc in a scope inside the path."""
		arc = EllipticalArcSegment2D(
			Point2D(0, 4),
			Point2D(2, 0),
			Point2D(0, 0),
			4,
			2,
			axisDirection=Vector2D(0, 1),
			direction=SweepDirection.Clockwise,
			stroke=BLACK
		)

		self.assertEqual(
			"\\path[draw={rgb,255:red,0;green,0;blue,0}, line width=1pt] (0,4) "
			"{[rotate=90] arc[start angle=0, delta angle=-90, x radius=4, y radius=2]};",
			_Child(arc)
		)

	def test_QuadraticBezierSegment(self) -> None:
		line = _Child(QuadraticBezierSegment2D(Point2D(0, 0), Point2D(6, 9), Point2D(12, 0)))

		self.assertEqual("\\path (0,0) .. controls (4,6) and (8,6) .. (12,0);", line)

	def test_CubicBezierSegment(self) -> None:
		line = _Child(CubicBezierSegment2D(Point2D(0, 0), Point2D(0, 10), Point2D(10, 10), Point2D(10, 0)))

		self.assertEqual("\\path (0,0) .. controls (0,10) and (10,10) .. (10,0);", line)

	def test_Polygon(self) -> None:
		line = _Child(Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))))

		self.assertEqual("\\path (0,0) -- (4,0) -- (0,3) -- cycle;", line)

	def test_Rectangle(self) -> None:
		line = _Child(Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2)))

		self.assertEqual("\\path (0,0) -- (4,0) -- (4,2) -- (0,2) -- cycle;", line)

	def test_CorneredPolygon(self) -> None:
		"""A cornered polygon is a closed path of its outline: a line and an arc per cut corner."""
		line = _Child(_CorneredPolygon())

		self.assertEqual(
			"\\path[draw={rgb,255:red,0;green,0;blue,0}, line width=1pt] (0.5,0) -- (4,0) -- (4,1) "
			"arc[start angle=0, delta angle=90, radius=1] -- (0,2) -- (0,0.5) -- (0.5,0) -- cycle;",
			line
		)

	def test_CorneredPolygon_Down(self) -> None:
		line = _Child(_CorneredPolygon(), direction=YAxisDirection.Down)

		self.assertIn("(4,-1) arc[start angle=0, delta angle=-90, radius=1] -- (0,-2)", line)

	def test_Circle(self) -> None:
		line = _Child(Circle(Point2D(5, 6), 2.5))

		self.assertEqual("\\path (5,6) circle[radius=2.5];", line)

	def test_Ellipse(self) -> None:
		line = _Child(Ellipse(Point2D(5, 6), 4, 2))

		self.assertEqual("\\path (5,6) ellipse[x radius=4, y radius=2];", line)

	def test_Ellipse_Rotated(self) -> None:
		line = _Child(Ellipse(Point2D(5, 6), 4, 2, direction=Vector2D(1, 1)))

		self.assertEqual("\\path (5,6) ellipse[x radius=4, y radius=2, rotate=45];", line)

	def test_Ellipse_RotatedDown(self) -> None:
		line = _Child(Ellipse(Point2D(5, 6), 4, 2, direction=Vector2D(1, 1)), direction=YAxisDirection.Down)

		self.assertEqual("\\path (5,-6) ellipse[x radius=4, y radius=2, rotate=-45];", line)

	def test_CircularSector(self) -> None:
		line = _Child(CircularSector(Point2D(5, 6), 2, Angle.FromDegrees(30), Angle.FromDegrees(90)))

		self.assertEqual("\\path (5,6) -- (6.732,7) arc[start angle=30, delta angle=90, radius=2] -- cycle;", line)

	def test_CircularSector_Down(self) -> None:
		line = _Child(
			CircularSector(Point2D(5, 6), 2, Angle.FromDegrees(0), Angle.FromDegrees(90)),
			direction=YAxisDirection.Down
		)

		self.assertEqual("\\path (5,-6) -- (7,-6) arc[start angle=0, delta angle=-90, radius=2] -- cycle;", line)

	def test_CircularSegment(self) -> None:
		line = _Child(CircularSegment(Point2D(5, 6), 2, Angle.FromDegrees(90), Angle.FromDegrees(180)))

		self.assertEqual("\\path (5,8) arc[start angle=90, delta angle=180, radius=2] -- cycle;", line)

	def test_Annulus(self) -> None:
		line = _Child(Annulus(Point2D(5, 6), 1, 2))

		self.assertEqual("\\path[even odd rule] (5,6) circle[radius=2] (5,6) circle[radius=1];", line)

	def test_Annulus_Styled(self) -> None:
		line = _Child(Annulus(Point2D(5, 6), 1, 2, fill=Fill(CurrentColor())))

		self.assertEqual("\\path[even odd rule, fill] (5,6) circle[radius=2] (5,6) circle[radius=1];", line)

	def test_AnnularSector(self) -> None:
		line = _Child(AnnularSector(Point2D(5, 6), 1, 2, Angle.FromDegrees(0), Angle.FromDegrees(90)))

		self.assertEqual(
			"\\path (7,6) arc[start angle=0, delta angle=90, radius=2] -- (5,7) "
			"arc[start angle=90, delta angle=-90, radius=1] -- cycle;",
			line
		)

	def test_AnnularSector_Down(self) -> None:
		line = _Child(
			AnnularSector(Point2D(5, 6), 1, 2, Angle.FromDegrees(0), Angle.FromDegrees(90)),
			direction=YAxisDirection.Down
		)

		self.assertEqual(
			"\\path (7,-6) arc[start angle=0, delta angle=-90, radius=2] -- (5,-7) "
			"arc[start angle=-90, delta angle=90, radius=1] -- cycle;",
			line
		)

	def test_EllipticalSector(self) -> None:
		line = _Child(EllipticalSector(Point2D(5, 6), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90)))

		self.assertEqual(
			"\\path (5,6) -- (9,6) arc[start angle=0, delta angle=90, x radius=4, y radius=2] -- cycle;",
			line
		)

	def test_EllipticalSector_Rotated(self) -> None:
		"""A tilted first axis rotates the arc in a scope inside the path; the arc starts at its start point."""
		quarter = Angle.FromDegrees(90)
		fill =    Fill(CurrentColor())
		line =    _Child(EllipticalSector(Point2D(5, 6), 4, 2, quarter, quarter, axisDirection=Vector2D(0, 1), fill=fill))

		self.assertEqual(
			"\\path[fill] (5,6) -- (3,6) {[rotate=90] arc[start angle=90, delta angle=90, x radius=4, y radius=2]} "
			"-- cycle;",
			line
		)

	def test_EllipticalSector_RotatedDown(self) -> None:
		line = _Child(
			EllipticalSector(Point2D(5, 6), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90), axisDirection=Vector2D(0, 1)),
			direction=YAxisDirection.Down
		)

		self.assertEqual(
			"\\path (5,-6) -- (5,-10) {[rotate=-90] arc[start angle=0, delta angle=-90, x radius=4, y radius=2]} -- cycle;",
			line
		)

	def test_EllipticalSegment(self) -> None:
		line = _Child(EllipticalSegment(Point2D(5, 6), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90)))

		self.assertEqual("\\path (9,6) arc[start angle=0, delta angle=90, x radius=4, y radius=2] -- cycle;", line)

	def test_EllipticalSegment_Rotated(self) -> None:
		segment = EllipticalSegment(
			Point2D(5, 6),
			4,
			2,
			Angle.FromDegrees(0),
			Angle.FromDegrees(90),
			axisDirection=Vector2D(0, 1)
		)
		line = _Child(segment)

		self.assertEqual(
			"\\path (5,10) {[rotate=90] arc[start angle=0, delta angle=90, x radius=4, y radius=2]} -- cycle;",
			line
		)

	def test_EllipticalSegment_RotatedDown(self) -> None:
		"""With the y-axis pointing down, the angles and the rotation are negated."""
		segment = EllipticalSegment(
			Point2D(5, 6),
			4,
			2,
			Angle.FromDegrees(300),
			Angle.FromDegrees(200),
			axisDirection=Vector2D(0, 1)
		)
		line =    _Child(segment, direction=YAxisDirection.Down)

		self.assertEqual(
			"\\path (6.732,-8) {[rotate=-90] arc[start angle=-300, delta angle=-200, x radius=4, y radius=2]} -- cycle;",
			line
		)

	def test_Path(self) -> None:
		segments = (
			GeometricLineSegment2D(Point2D(0, 0), Point2D(10, 0)),
			GeometricArcSegment2D(Point2D(10, 0), Point2D(10, 10), center=Point2D(10, 5), direction=SweepDirection.Clockwise),
			GeometricQuadraticBezierSegment2D(Point2D(10, 10), Point2D(4, 10), Point2D(1, 10)),
			GeometricCubicBezierSegment2D(Point2D(1, 10), Point2D(-5, 8), Point2D(-5, 2), Point2D(0, 0))
		)
		line = _Child(DrawablePath(segments, closed=True))

		self.assertEqual(
			"\\path (0,0) -- (10,0) arc[start angle=-90, delta angle=-180, radius=5] .. controls (6,10) and (3,10) .. (1,10) "
			".. controls (-5,8) and (-5,2) .. (0,0) -- cycle;",
			line
		)

	def test_Path_EllipticalArc(self) -> None:
		segments = (
			GeometricLineSegment2D(Point2D(0, 0), Point2D(4, 0)),
			GeometricEllipticalArcSegment2D(Point2D(4, 0), Point2D(0, 2), Point2D(0, 0), 4, 2),
			GeometricLineSegment2D(Point2D(0, 2), Point2D(0, 0))
		)
		line = _Child(DrawablePath(segments, closed=True))

		self.assertEqual(
			"\\path (0,0) -- (4,0) arc[start angle=0, delta angle=90, x radius=4, y radius=2] -- (0,0) -- cycle;",
			line
		)

	def test_Polyline(self) -> None:
		line = _Child(Polyline((Point2D(0, 0), Point2D(10, 0), Point2D(10, 5))))

		self.assertEqual("\\path (0,0) -- (10,0) -- (10,5);", line)

	def test_Text(self) -> None:
		line = _Child(Text(Point2D(5, 20), "50% of $x_1$", alignment=TextAlignment.Center, font=Font("monospace", 8)))

		self.assertEqual(
			"\\node[anchor=base, inner sep=0pt, outer sep=0pt, font=\\fontsize{8}{9.6}\\selectfont\\ttfamily, "
			"text={rgb,255:red,0;green,0;blue,0}] at (5,20) {50\\% of \\$x\\_1\\$};",
			line
		)

	def test_Text_Lines(self) -> None:
		lines = _Lines(Text(Point2D(5, 20), "a\nb", font=Font("serif", 10), lineHeight=1.5, anchor=VerticalAnchor.Top))

		self.assertIn("] at (5,12) {a};", lines[2])
		self.assertIn("] at (5,-3) {b};", lines[3])

	def test_Text_Rotation(self) -> None:
		"""Each line's node is rotated, at its anchor turned about the position (y-axis up)."""
		text =  Text(Point2D(5, 20), "a\nb", font=Font("serif", 10), lineHeight=1.5, anchor=VerticalAnchor.Top, rotation=90)
		lines = _Lines(text)

		self.assertIn("rotate=90", lines[2])
		self.assertIn("] at (13,20) {a};", lines[2])
		self.assertIn("] at (28,20) {b};", lines[3])

	def test_Text_Right(self) -> None:
		line = _Child(Text(Point2D(0, 0), "a", alignment=TextAlignment.Right))

		self.assertIn("anchor=base east", line)

	def test_Text_Font(self) -> None:
		font = Font("sans-serif", 10, bold=True, smallCaps=True, fontStyle=FontStyle.Slanted)
		line = _Child(Text(Point2D(0, 0), "a", font=font))

		self.assertIn("font=\\fontsize{10}{12}\\selectfont\\sffamily\\bfseries\\slshape\\scshape,", line)

	def test_Text_Italic(self) -> None:
		line = _Child(Text(Point2D(0, 0), "a", font=Font("serif", 10, fontStyle=FontStyle.Italic)))

		self.assertIn("\\rmfamily\\itshape,", line)

	def test_Text_CurrentColor(self) -> None:
		line = _Child(Text(Point2D(0, 0), "a", fill=Fill(CurrentColor())))

		self.assertNotIn("text", line.split("]")[0])

	def test_Text_Transparent(self) -> None:
		line = _Child(Text(Point2D(0, 0), "a", fill=None))

		self.assertIn("text opacity=0", line)

	def test_Text_Stroke(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = _Lines(Text(Point2D(0, 0), "a", stroke=BLACK))

		self.assertEqual("Text with a stroke is not supported by 'TikZRenderer'.", str(context.exception))

	def test_Text_UnknownFamily(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = _Lines(Text(Point2D(0, 0), "a", font=Font("DejaVu Sans", 10)))

		self.assertEqual("Font family is not supported by 'TikZRenderer'.", str(context.exception))
		self.assertListEqual(
			["Got font family 'DejaVu Sans'.", "Add the family to parameter 'fontFamilies'."],
			context.exception.__notes__
		)

	def test_Text_MappedFamily(self) -> None:
		canvas = Canvas2D(size=Size2D(10, 10))
		Text(Point2D(0, 0), "a", font=Font("DejaVu Sans", 10), parent=canvas)
		line = TikZRenderer(canvas, fontFamilies={"DejaVu Sans": r"\sffamily"}).Render().splitlines()[2]

		self.assertIn("\\selectfont\\sffamily,", line)

	def test_Group(self) -> None:
		lines = _Lines(Group2D(Offset2D(10, 20), (Circle(Point2D(0, 0), 1), )))

		self.assertEqual("\t\\begin{scope}[shift={(10,20)}]", lines[2])
		self.assertEqual("\t\t\\path (0,0) circle[radius=1];", lines[3])
		self.assertEqual("\t\\end{scope}", lines[4])

	def test_Group_SVGAttributes(self) -> None:
		"""The identifier, the CSS classes and the tooltip of a group are for SVG images only."""
		lines = _Lines(Group2D(Offset2D(10, 20), identifier="axis", cssClasses=("top", ), tooltip="Time"))

		self.assertListEqual(_Lines(Group2D(Offset2D(10, 20))), lines)

	def test_Group_Down(self) -> None:
		lines = _Lines(Group2D(Offset2D(10, 20)), direction=YAxisDirection.Down)

		self.assertEqual("\t\\begin{scope}[shift={(10,-20)}]", lines[2])

	def test_Group_Origin(self) -> None:
		lines = _Lines(Group2D())

		self.assertEqual("\t\\begin{scope}", lines[2])

	def test_Marker(self) -> None:
		circle = Circle(Point2D(5, 5), 3, stroke=BLACK)
		_ =      Shapes.Port("north", Offset2D(0, 3), marker=Circle(Point2D(0, 0), 1), parent=circle)
		lines =  _Lines(circle)

		self.assertEqual("\t\\begin{scope}[shift={(5,8)}]", lines[3])
		self.assertEqual("\t\t\\path (0,0) circle[radius=1];", lines[4])
		self.assertEqual("\t\\end{scope}", lines[5])

	def test_Marker_OfGroup(self) -> None:
		group = Group2D(Offset2D(10, 20), (Circle(Point2D(0, 0), 1), ))
		_ =     Shapes.Port("out", Offset2D(1, 0), marker=Circle(Point2D(0, 0), 1), parent=group)

		lines = _Lines(group)
		self.assertEqual("\t\\begin{scope}[shift={(10,20)}]", lines[2])
		self.assertEqual("\t\t\\begin{scope}[shift={(1,0)}]", lines[4])
		self.assertEqual("\t\t\t\\path (0,0) circle[radius=1];", lines[5])
		self.assertEqual("\t\t\\end{scope}", lines[6])
		self.assertEqual("\t\\end{scope}", lines[7])


	def test_Label(self) -> None:
		rectangle = Rectangle(Point2D(0, 0), Point2D(0, 20), Point2D(40, 20), Point2D(40, 0), stroke=BLACK)
		_ =         Shapes.AreaLabel(
			"ab",
			Text(Point2D(0, 0), "ab"),
			Shapes.AreaLabelPlacement.OutsideTop,
			margin=2,
			parent=rectangle
		)
		lines =     _Lines(rectangle)

		self.assertEqual("\t\\begin{scope}[shift={(20,22)}]", lines[3])
		self.assertTrue(lines[4].startswith("\t\t\\node[anchor=base, "))
		self.assertTrue(lines[4].endswith("at (0,2) {ab};"))
		self.assertEqual("\t\\end{scope}", lines[5])

	def test_Label_OfGroup(self) -> None:
		"""A group's label is drawn inside the group, after its children."""
		group = Group2D(Offset2D(10, 20), (Circle(Point2D(0, 0), 1), ))
		_ =     Shapes.AreaLabel("g", Text(Point2D(0, 0), "g"), parent=group)
		lines = _Lines(group)

		self.assertEqual("\t\\begin{scope}[shift={(10,20)}]", lines[2])
		self.assertEqual("\t\t\\begin{scope}", lines[4])
		self.assertTrue(lines[5].endswith("{g};"))
		self.assertEqual("\t\t\\end{scope}", lines[6])
		self.assertEqual("\t\\end{scope}", lines[7])


class Styles(Testcase):
	def test_NoStyle(self) -> None:
		self.assertEqual("\\path (0,0) circle[radius=1];", _Child(Circle(Point2D(0, 0), 1)))

	def test_Stroke(self) -> None:
		line = _Child(Circle(Point2D(0, 0), 1, stroke=Stroke(1.5, RGBAColor(255, 128, 0))))

		self.assertEqual("\\path[draw={rgb,255:red,255;green,128;blue,0}, line width=1.5pt] (0,0) circle[radius=1];", line)

	def test_Stroke_Translucent(self) -> None:
		line = _Child(Circle(Point2D(0, 0), 1, stroke=Stroke(1, RGBAColor(0, 0, 0, 0.25))))

		self.assertIn("draw opacity=0.25", line)

	def test_Stroke_Dashed(self) -> None:
		line = _Child(Circle(Point2D(0, 0), 1, stroke=Stroke(2, RGBAColor(0, 0, 0), LineStyle.Dashed)))

		self.assertIn("dash pattern=on 8pt off 4pt", line)

	def test_Stroke_Dotted(self) -> None:
		line = _Child(Circle(Point2D(0, 0), 1, stroke=Stroke(2, RGBAColor(0, 0, 0), LineStyle.Dotted)))

		self.assertIn("dash pattern=on 2pt off 4pt", line)

	def test_Stroke_CurrentColor(self) -> None:
		line = _Child(Circle(Point2D(0, 0), 1, stroke=Stroke(1, CurrentColor())))

		self.assertEqual("\\path[draw, line width=1pt] (0,0) circle[radius=1];", line)

	def test_Fill(self) -> None:
		line = _Child(Circle(Point2D(0, 0), 1, fill=Fill(RGBAColor(0, 0, 255, 0.5))))

		self.assertEqual("\\path[fill={rgb,255:red,0;green,0;blue,255}, fill opacity=0.5] (0,0) circle[radius=1];", line)

	def test_Fill_CurrentColor(self) -> None:
		line = _Child(Circle(Point2D(0, 0), 1, fill=Fill(CurrentColor())))

		self.assertEqual("\\path[fill] (0,0) circle[radius=1];", line)


class WaveFill(PatternFill):
	"""A pattern no renderer knows."""


class Patterns(Testcase):
	def _Square(self, fill: Fill, direction: YAxisDirection = YAxisDirection.Up) -> str:
		"""The options of a square from (0,0) to (8,8)."""
		square = Rectangle(Point2D(0, 0), Point2D(8, 0), Point2D(8, 8), Point2D(0, 8), fill=fill)
		line =   _Child(square, direction=direction)
		y =      8 if direction is YAxisDirection.Up else -8
		end =    f" (0,0) -- (8,0) -- (8,{y}) -- (0,{y}) -- cycle;"

		self.assertStartsWith(line, "\\path[")
		self.assertEndsWith(line, f"]{end}")
		return line.removeprefix("\\path[").removesuffix(f"]{end}")

	def test_HatchFill(self) -> None:
		self.assertEqual(
			"path picture={\\path[draw={rgb,255:red,0;green,0;blue,255}, draw opacity=1, line width=1pt, solid] "
			"\\foreach \\y in {0,...,2} {(0,{2+4*\\y}) -- (8,{2+4*\\y})};}",
			self._Square(HatchFill(RGBAColor(0, 0, 255), angle=0))
		)

	def test_HatchFill_Angle(self) -> None:
		"""The lines cover the bounding box on the axes of the pattern."""
		self.assertEqual(
			"path picture={\\path[draw={rgb,255:red,0;green,0;blue,255}, draw opacity=0.5, line width=1.5pt, solid, "
			"rotate=45] "
			"\\foreach \\y in {0,...,3} {(0,{-6+4*\\y}) -- (11.314,{-6+4*\\y})};}",
			self._Square(HatchFill(RGBAColor(0, 0, 255, 0.5), lineWidth=1.5))
		)

	def test_HatchFill_Background(self) -> None:
		options = self._Square(HatchFill(CurrentColor(), background=RGBAColor(255, 255, 0, 0.5), angle=0))

		self.assertStartsWith(
			options,
			"fill={rgb,255:red,255;green,255;blue,0}, fill opacity=0.5, path picture={\\path[draw=., draw opacity=1, line "
		)

	def test_CrossHatchFill(self) -> None:
		self.assertEqual(
			"path picture={\\path[draw=., draw opacity=1, line width=1pt, solid] "
			"\\foreach \\y in {0,...,2} {(0,{2+4*\\y}) -- (8,{2+4*\\y})} "
			"\\foreach \\x in {0,...,2} {({2+4*\\x},0) -- ({2+4*\\x},8)};}",
			self._Square(CrossHatchFill(CurrentColor(), angle=0))
		)

	def test_DotFill(self) -> None:
		"""A row of dots is a line with dashes of no length and round ends. It ends behind its last dot."""
		self.assertEqual(
			"path picture={\\path[draw=., draw opacity=1, line width=1.5pt, line cap=round, dash pattern=on 0pt off 4pt] "
			"\\foreach \\y in {0,...,2} {(2,{2+4*\\y}) -- (11,{2+4*\\y})};}",
			self._Square(DotFill(CurrentColor(), radius=0.75, angle=0))
		)

	def test_Down(self) -> None:
		"""The y-coordinates and the angle are negated."""
		self.assertEqual(
			"path picture={\\path[draw=., draw opacity=1, line width=1pt, solid, rotate=-45] "
			"\\foreach \\y in {0,...,3} {(0,{-6+4*\\y}) -- (11.314,{-6+4*\\y})};}",
			self._Square(HatchFill(CurrentColor()), YAxisDirection.Down)
		)

	def test_Stroke(self) -> None:
		"""TikZ draws the outline after the pattern."""
		line = _Child(Circle(Point2D(0, 0), 1, stroke=BLACK, fill=HatchFill(CurrentColor(), angle=0)))

		self.assertStartsWith(line, "\\path[draw={rgb,255:red,0;green,0;blue,0}, line width=1pt, path picture={")

	def test_Annulus(self) -> None:
		line = _Child(Annulus(Point2D(0, 0), 1, 2, fill=DotFill(CurrentColor())))

		self.assertStartsWith(line, "\\path[even odd rule, path picture={")
		self.assertEndsWith(line, "}] (0,0) circle[radius=2] (0,0) circle[radius=1];")

	def test_Frame(self) -> None:
		"""A pattern is fixed to the origin of the drawing: the offset and the rotation of the group are taken back."""
		for direction in YAxisDirection:
			with self.subTest(direction=direction):
				fill =  HatchFill(CurrentColor(), distance=7, angle=20)
				group = Group2D(Offset2D(13, 11), (Circle(Point2D(1, 2), 9, fill=fill), ), rotation=65)
				line =  _Lines(group, direction=direction)[3]
				match = search(r"solid, rotate=([-.\d]+)\].*\(([-.\d]+),\{([-.\d]+)\+7\*.*--", line)
				sign =  1 if direction is YAxisDirection.Up else -1
				angle = radians(sign * float(match[1]) + 65)
				left =  float(match[2])
				row =   sign * float(match[3])
				x =     13 + left * cos(angle) - row * sin(angle)
				y =     11 + left * sin(angle) + row * cos(angle)

				self.assertAlmostEqual(3.5, (y * cos(radians(20)) - x * sin(radians(20))) % 7, 2)

	def test_Unsupported(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = _Child(Circle(Point2D(0, 0), 1, fill=WaveFill(RGBAColor(0, 0, 0))))

		self.assertEqual("Pattern is not supported by 'TikZRenderer'.", str(context.exception))
		self.assertEqual(1, len(context.exception.__notes__))


class Rotation(Testcase):
	def test_Group(self) -> None:
		lines = _Lines(Group2D(Offset2D(10, 20), (Circle(Point2D(0, 0), 1), ), rotation=90))

		self.assertEqual("\t\\begin{scope}[shift={(10,20)}, rotate=90, transform shape]", lines[2])
		self.assertEqual("\t\t\\path (0,0) circle[radius=1];", lines[3])

	def test_Group_Down(self) -> None:
		lines = _Lines(Group2D(Offset2D(10, 20), rotation=90), direction=YAxisDirection.Down)

		self.assertEqual("\t\\begin{scope}[shift={(10,-20)}, rotate=-90, transform shape]", lines[2])

	def test_Group_Origin(self) -> None:
		lines = _Lines(Group2D(rotation=30))

		self.assertEqual("\t\\begin{scope}[rotate=30, transform shape]", lines[2])

	def test_Element(self) -> None:
		canvas = Canvas2D()
		group =  Group2D(Offset2D(10, 20), rotation=90, parent=canvas)
		circle = Circle(Point2D(5, 0), 1, parent=group)

		lines = TikZRenderer(circle).Render().splitlines()
		self.assertEqual("\t\\useasboundingbox (9,24) rectangle (11,26);", lines[1])
		self.assertEqual("\t\\begin{scope}[shift={(10,20)}, rotate=90, transform shape]", lines[2])
		self.assertEqual("\t\t\\path (5,0) circle[radius=1];", lines[3])

	def test_Canvas(self) -> None:
		canvas = Canvas2D(children=(Circle(Point2D(5, 0), 1), ), rotation=90)

		lines = TikZRenderer(canvas).Render().splitlines()
		self.assertEqual("\t\\begin{scope}[rotate=90, transform shape]", lines[2])
		self.assertEqual("\t\t\\path (5,0) circle[radius=1];", lines[3])
		self.assertEqual("\t\\end{scope}", lines[4])


class Characters(Testcase):
	"""Characters, which LaTeX can't typeset, are drawn as an empty box and reported."""

	BOX = r"{\fboxsep=0pt\framebox[0.55em]{\rule{0pt}{0.7em}}}"

	def _Render(self, content: str, **arguments: object) -> tuple[str, list[UnsupportedCharacterWarning]]:
		"""
		Render a text.

		:param content:   The text.
		:param arguments: Further arguments of the renderer.
		:returns:         A 2-tuple consisting of:

		                  * The LaTeX code of the text.
		                  * The reported warnings.
		"""
		canvas = Canvas2D(YAxisDirection.Down, children=(Text(Point2D(0, 0), content), ))
		with WarningCollector() as collector:
			line = TikZRenderer(canvas, **arguments).Render().splitlines()[2]

		return line[line.index(") {") + 3:-2], collector.Warnings

	def test_Supported(self) -> None:
		"""Letters, punctuation, symbols and the special characters of LaTeX aren't reported."""
		for content in ("Übung – 5 €", "Größe ≤ 10", "→ ✓ ⚠", "日本語", "Привет"):
			with self.subTest(content=content):
				self.assertEqual((content, []), self._Render(content))

		self.assertEqual((r"100\% \& more", []), self._Render("100% & more"))

	def test_Emoji(self) -> None:
		"""An emoji is written as is, also one composed of several code points, and isn't reported."""
		for content in (
			"🐍 Python",
			"\u2705",                      # in the BMP
			"\u26A0\uFE0F",                # a text symbol requested as emoji
			"\U0001F44D\U0001F3FD",        # with a skin tone
			"\U0001F468\u200D\U0001F4BB",  # two emoji joined to one
			"\U0001F1E9\U0001F1EA",        # a flag
			"1\uFE0F\u20E3"                # a key
		):
			with self.subTest(content=ascii(content)):
				self.assertEqual((content, []), self._Render(content))

	def test_Superscripts(self) -> None:
		"""LaTeX' standard fonts leave out most superscript characters without an error."""
		self.assertEqual(
			(r"10\textsuperscript{\textminus}\textsuperscript{1}\textsuperscript{5} m\textsuperscript{2}", []),
			self._Render("10⁻¹⁵ m²")
		)
		self.assertEqual((r"200\,000", []), self._Render("200\u202F000"))

	def test_ControlCharacter(self) -> None:
		code, warnings = self._Render("\x1B[31m Python_3")

		self.assertEqual(self.BOX + r"[31m Python\_3", code)
		self.assertEqual(1, len(warnings))
		self.assertIsInstance(warnings[0], UnsupportedCharacterWarning)
		self.assertEqual("Character '\\x1b' can't be typeset by LaTeX.", str(warnings[0]))
		self.assertEqual((
			"Got text '\\x1b[31m Python_3'.",
			"An empty box is drawn at its place.",
			"Name LaTeX code for the character by parameter 'characters'."
		), warnings[0].Notes)
		self.assertEqual("\x1B", warnings[0].Character)
		self.assertEqual("\x1B[31m Python_3", warnings[0].Text)

	def test_SeveralControlCharacters(self) -> None:
		code, warnings = self._Render("\x00\x7F \uD800")

		self.assertEqual(f"{self.BOX}{self.BOX} {self.BOX}", code)
		self.assertEqual(["\x00", "\x7F", "\uD800"], [warning.Character for warning in warnings])

	def test_NoCollector(self) -> None:
		"""Without a collector, the box is drawn, and no exception is raised."""
		self.assertIn(self.BOX, "\n".join(_Lines(Text(Point2D(0, 0), "\x1B"))))

	def test_Characters(self) -> None:
		"""The longest given character is replaced by its LaTeX code, which isn't escaped. Others are reported."""
		characters = {"→": r"$\rightarrow$", "🐍": r"\emoji{snake}", "⚠": "!", "⚠️": "!!", ".": "."}
		code, warnings = self._Render("🐍 → ⚠ ⚠️ 🐢. & \x1B", characters=characters)

		self.assertEqual(rf"\emoji{{snake}} $\rightarrow$ ! !! 🐢. \& {self.BOX}", code)
		self.assertEqual(["\x1B"], [warning.Character for warning in warnings])

	def test_Characters_Property(self) -> None:
		self.assertEqual({}, TikZRenderer(Canvas2D()).Characters)
		self.assertEqual({"→": "->"}, TikZRenderer(Canvas2D(), characters={"→": "->"}).Characters)

	def test_Characters_Parameter(self) -> None:
		note = ["Got type 'int' for character '→'."]
		for characters, exceptionType, message, notes in (
			([],        TypeError,  "Parameter 'characters' is not a mapping.",                ["Got type 'list'."]),
			({1: "a"},  TypeError,  "A key of parameter 'characters' is not of type 'str'.",   ["Got type 'int'."]),
			({"": "a"}, ValueError, "A key of parameter 'characters' is empty.",               None),
			({"→": 1},  TypeError,  "A value of parameter 'characters' is not of type 'str'.", note)
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					_ = TikZRenderer(Canvas2D(), characters=characters)

				self.assertEqual(message, str(context.exception))
				self.assertEqual(notes, getattr(context.exception, "__notes__", None))
