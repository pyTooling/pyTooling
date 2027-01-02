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
Unit tests for :mod:`pyTooling.Cartesian2D.Render.SVG`.
"""
from math                             import cos, radians, sin
from pathlib                          import Path
from re                               import findall
from tempfile                         import TemporaryDirectory
from xml.etree.ElementTree            import Element, fromstring

from pyTooling.Cartesian2D            import Angle, Point2D, Offset2D, Size2D, Vector2D, SweepDirection, Shapes, \
                                             ArcCorner, ChamferCorner, DuplicateIdentifierError, \
                                             LineSegment2D as GeometricLineSegment2D, \
                                             ArcSegment2D as GeometricArcSegment2D, \
                                             EllipticalArcSegment2D as GeometricEllipticalArcSegment2D, \
                                             QuadraticBezierSegment2D as GeometricQuadraticBezierSegment2D, \
                                             CubicBezierSegment2D as GeometricCubicBezierSegment2D
from pyTooling.Cartesian2D.Groups     import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing    import TextAlignment, VerticalAnchor, LineStyle, FontStyle, RGBAColor, \
                                             CurrentColor, Stroke, Fill, PatternFill, HatchFill, CrossHatchFill, \
                                             DotFill, Font, LineSegment2D, ArcSegment2D, EllipticalArcSegment2D, \
                                             QuadraticBezierSegment2D, CubicBezierSegment2D, Polygon, RightTriangle, \
                                             Rectangle, Kite, RegularPolygon, CorneredPolygon, Circle, Ellipse, \
                                             CircularSector, CircularSegment, Annulus, AnnularSector, \
                                             EllipticalSector, EllipticalSegment, Path as DrawablePath, Polyline, \
                                             Text, ShapeMarker
from pyTooling.Cartesian2D.Render.SVG import SVGRenderer
from pyTooling.Testing                import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


NS = "{http://www.w3.org/2000/svg}"
BLACK = Stroke(1, RGBAColor(0, 0, 0))


def _CorneredPolygon() -> CorneredPolygon:
	return CorneredPolygon(
		(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2)),
		{0: ChamferCorner(0.5), 2: ArcCorner(1)},
		stroke=BLACK
	)


def _Render(*children: object, direction: YAxisDirection = YAxisDirection.Down) -> Element:
	canvas = Canvas2D(direction, Size2D(100, 50), children)
	return fromstring(SVGRenderer(canvas).Render())


def _Child(*children: object, direction: YAxisDirection = YAxisDirection.Down) -> Element:
	return list(_Render(*children, direction=direction))[0]


class Construction(Testcase):
	def test_Title(self) -> None:
		renderer = SVGRenderer(Canvas2D(), title="Example")

		self.assertEqual("Example", renderer.Title)

	def test_Title_Default(self) -> None:
		renderer = SVGRenderer(Canvas2D())

		self.assertIsNone(renderer.Title)

	def test_TitleInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = SVGRenderer(Canvas2D(), title=1)

		self.assertEqual("Parameter 'title' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_IdentifierPrefix(self) -> None:
		renderer = SVGRenderer(Canvas2D(), identifierPrefix="chart1-")

		self.assertEqual("chart1-", renderer.IdentifierPrefix)

	def test_IdentifierPrefix_Default(self) -> None:
		renderer = SVGRenderer(Canvas2D())

		self.assertIsNone(renderer.IdentifierPrefix)

	def test_IdentifierPrefix_Int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = SVGRenderer(Canvas2D(), identifierPrefix=1)

		self.assertEqual("Parameter 'identifierPrefix' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_IdentifierPrefix_Empty(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = SVGRenderer(Canvas2D(), identifierPrefix="")

		self.assertEqual("Parameter 'identifierPrefix' is empty.", str(context.exception))

	def test_IdentifierPrefix_Invalid(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = SVGRenderer(Canvas2D(), identifierPrefix="1-")

		self.assertEqual("Parameter 'identifierPrefix' isn't a valid begin of an identifier.", str(context.exception))
		self.assertListEqual(
			[
				"Got value '1-'.",
				"An identifier starts with a letter or underscore, followed by letters, digits, underscores and hyphens."
			],
			context.exception.__notes__
		)


class Document(Testcase):
	def test_Root(self) -> None:
		root = _Render()

		self.assertEqual(f"{NS}svg", root.tag)
		self.assertEqual("1.1", root.get("version"))
		self.assertEqual("100pt", root.get("width"))
		self.assertEqual("50pt", root.get("height"))
		self.assertEqual("0 0 100 50", root.get("viewBox"))
		self.assertEqual("10", root.get("stroke-miterlimit"))
		self.assertEqual(0, len(root))

	def test_Up(self) -> None:
		root = _Render(direction=YAxisDirection.Up)

		self.assertEqual("0 -50 100 50", root.get("viewBox"))

	def test_Margin(self) -> None:
		root = fromstring(SVGRenderer(Canvas2D(size=Size2D(100, 50)), margin=5).Render())

		self.assertEqual("110pt", root.get("width"))
		self.assertEqual("-5 -55 110 60", root.get("viewBox"))

	def test_Title(self) -> None:
		root = fromstring(SVGRenderer(Canvas2D(size=Size2D(1, 1)), title="A & B").Render())

		self.assertEqual("A & B", root.find(f"{NS}title").text)

	def test_Element(self) -> None:
		canvas = Canvas2D(YAxisDirection.Down)
		group =  Group2D(Offset2D(100, 200), parent=canvas)
		circle = Circle(Point2D(10, 20), 5, parent=group)
		root =   fromstring(SVGRenderer(circle).Render())
		frame =  list(root)[0]

		self.assertEqual("105 215 10 10", root.get("viewBox"))
		self.assertEqual("translate(100,200)", frame.get("transform"))
		self.assertEqual(f"{NS}circle", list(frame)[0].tag)

	def test_Unsupported(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = _Render(Shapes.Circle(Point2D(0, 0), 1))

		self.assertEqual("Element is not supported by 'SVGRenderer'.", str(context.exception))

	def test_Write(self) -> None:
		canvas = Canvas2D(size=Size2D(10, 10))
		Circle(Point2D(5, 5), 2, stroke=BLACK, parent=canvas)

		with TemporaryDirectory() as directory:
			path = Path(directory) / "Drawing.svg"
			SVGRenderer(canvas).Write(path)

			self.assertEqual(SVGRenderer(canvas).Render(), path.read_text(encoding="utf-8"))


class Elements(Testcase):
	def test_LineSegment(self) -> None:
		line = _Child(LineSegment2D(Point2D(1, 2), Point2D(3, 4), stroke=BLACK))

		self.assertEqual(f"{NS}line", line.tag)
		self.assertEqual(("1", "2", "3", "4"), (line.get("x1"), line.get("y1"), line.get("x2"), line.get("y2")))

	def test_LineSegment_Up(self) -> None:
		line = _Child(LineSegment2D(Point2D(1, 2), Point2D(3, 4), stroke=BLACK), direction=YAxisDirection.Up)

		self.assertEqual(("-2", "-4"), (line.get("y1"), line.get("y2")))

	def test_ArcSegment(self) -> None:
		arc = ArcSegment2D(
			Point2D(0, 0), Point2D(20, 0), center=Point2D(10, 0), direction=SweepDirection.Counterclockwise, stroke=BLACK
		)
		path = _Child(arc)

		self.assertEqual(f"{NS}path", path.tag)
		self.assertEqual("M 0,0 A 10,10 0 0,1 20,0", path.get("d"))

	def test_ArcSegment_Up(self) -> None:
		arc = ArcSegment2D(
			Point2D(0, 0), Point2D(20, 0), center=Point2D(10, 0), direction=SweepDirection.Counterclockwise, stroke=BLACK
		)
		path = _Child(arc, direction=YAxisDirection.Up)

		self.assertEqual("M 0,0 A 10,10 0 0,0 20,0", path.get("d"))

	def test_ArcSegment_Large(self) -> None:
		arc =  ArcSegment2D(Point2D(0, 0), Point2D(20, 0), height=-15, stroke=BLACK)
		path = _Child(arc)

		self.assertRegex(path.get("d"), r"^M 0,0 A [0-9.]+,[0-9.]+ 0 1,[01] 20,0$")

	def test_EllipticalArcSegment(self) -> None:
		path = _Child(EllipticalArcSegment2D(Point2D(4, 0), Point2D(0, 2), Point2D(0, 0), 4, 2, stroke=BLACK))

		self.assertEqual(f"{NS}path", path.tag)
		self.assertEqual("M 4,0 A 4,2 0 0,1 0,2", path.get("d"))

	def test_EllipticalArcSegment_Up(self) -> None:
		path = _Child(
			EllipticalArcSegment2D(Point2D(4, 0), Point2D(0, 2), Point2D(0, 0), 4, 2, stroke=BLACK),
			direction=YAxisDirection.Up
		)

		self.assertEqual("M 4,0 A 4,2 0 0,0 0,-2", path.get("d"))

	def test_EllipticalArcSegment_Tilted(self) -> None:
		"""The arc command takes the angle of the first axis; a clockwise arc has the other sweep flag."""
		arc =  EllipticalArcSegment2D(
			Point2D(0, 4),
			Point2D(2, 0),
			Point2D(0, 0),
			4,
			2,
			axisDirection=Vector2D(0, 1),
			direction=SweepDirection.Clockwise,
			stroke=BLACK
		)
		path = _Child(arc)

		self.assertEqual("M 0,4 A 4,2 90 0,0 2,0", path.get("d"))

	def test_EllipticalArcSegment_Large(self) -> None:
		arc =  EllipticalArcSegment2D.FromAngles(Point2D(0, 0), 4, 2, Angle(degrees=0), Angle(degrees=270), stroke=BLACK)
		path = _Child(arc)

		self.assertEqual("M 4,0 A 4,2 0 1,1 0,-2", path.get("d"))

	def test_QuadraticBezierSegment(self) -> None:
		path = _Child(QuadraticBezierSegment2D(Point2D(0, 0), Point2D(5, 10), Point2D(10, 0), stroke=BLACK))

		self.assertEqual("M 0,0 Q 5,10 10,0", path.get("d"))

	def test_CubicBezierSegment(self) -> None:
		path = _Child(
			CubicBezierSegment2D(Point2D(0, 0), Point2D(0, 10), Point2D(10, 10), Point2D(10, 0), stroke=BLACK)
		)

		self.assertEqual("M 0,0 C 0,10 10,10 10,0", path.get("d"))

	def test_Polygon(self) -> None:
		polygon = _Child(Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(0, 3)), stroke=BLACK))

		self.assertEqual(f"{NS}polygon", polygon.tag)
		self.assertEqual("0,0 4,0 0,3", polygon.get("points"))

	def test_RightTriangle(self) -> None:
		triangle = RightTriangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3), stroke=BLACK)
		polygon =  _Child(triangle)

		self.assertEqual(f"{NS}polygon", polygon.tag)
		self.assertEqual("0,0 4,0 0,3", polygon.get("points"))

	def test_Rectangle(self) -> None:
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2), stroke=BLACK)
		polygon =   _Child(rectangle)

		self.assertEqual(f"{NS}polygon", polygon.tag)
		self.assertEqual("0,0 4,0 4,2 0,2", polygon.get("points"))

	def test_CorneredPolygon(self) -> None:
		"""A cornered polygon is a path of its outline: a line and an arc per cut corner."""
		element = _Child(_CorneredPolygon())

		self.assertEqual(f"{NS}path", element.tag)
		self.assertEqual("M 0.5,0 L 4,0 L 4,1 A 1,1 0 0,1 3,2 L 0,2 L 0,0.5 L 0.5,0 Z", element.get("d"))

	def test_CorneredPolygon_Up(self) -> None:
		element = _Child(_CorneredPolygon(), direction=YAxisDirection.Up)

		self.assertEqual("M 0.5,0 L 4,0 L 4,-1 A 1,1 0 0,0 3,-2 L 0,-2 L 0,-0.5 L 0.5,0 Z", element.get("d"))

	def test_Kite(self) -> None:
		kite =    Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3), stroke=BLACK)
		polygon = _Child(kite)

		self.assertEqual(f"{NS}polygon", polygon.tag)
		self.assertEqual("0,0 2,3 0,5 -2,3", polygon.get("points"))

	def test_RegularPolygon(self) -> None:
		regular =        RegularPolygon.FromCenter(Point2D(0, 0), 4, 2)
		regular.Stroke = BLACK
		polygon =        _Child(regular)

		self.assertEqual(f"{NS}polygon", polygon.tag)
		self.assertEqual("2,0 0,2 -2,0 0,-2", polygon.get("points"))

	def test_Circle(self) -> None:
		circle = _Child(Circle(Point2D(5, 6), 2.5, stroke=BLACK))

		self.assertEqual(f"{NS}circle", circle.tag)
		self.assertEqual(("5", "6", "2.5"), (circle.get("cx"), circle.get("cy"), circle.get("r")))

	def test_Ellipse(self) -> None:
		ellipse = _Child(Ellipse(Point2D(5, 6), 4, 2, stroke=BLACK))

		self.assertEqual(f"{NS}ellipse", ellipse.tag)
		self.assertEqual(("5", "6", "4", "2"), (ellipse.get("cx"), ellipse.get("cy"), ellipse.get("rx"), ellipse.get("ry")))
		self.assertIsNone(ellipse.get("transform"))

	def test_Ellipse_Rotated(self) -> None:
		ellipse = _Child(Ellipse(Point2D(5, 6), 4, 2, direction=Vector2D(1, 1), stroke=BLACK))

		self.assertEqual("rotate(45 5 6)", ellipse.get("transform"))

	def test_Ellipse_RotatedUp(self) -> None:
		ellipse = _Child(Ellipse(Point2D(5, 6), 4, 2, direction=Vector2D(1, 1), stroke=BLACK), direction=YAxisDirection.Up)

		self.assertEqual("rotate(-45 5 -6)", ellipse.get("transform"))

	def test_CircularSector(self) -> None:
		path = _Child(CircularSector(Point2D(5, 6), 2, Angle.FromDegrees(0), Angle.FromDegrees(270), stroke=BLACK))

		self.assertEqual(f"{NS}path", path.tag)
		self.assertEqual("M 5,6 L 7,6 A 2,2 0 1,1 5,4 Z", path.get("d"))

	def test_CircularSector_Up(self) -> None:
		path = _Child(
			CircularSector(Point2D(5, 6), 2, Angle.FromDegrees(0), Angle.FromDegrees(90), stroke=BLACK),
			direction=YAxisDirection.Up
		)

		self.assertEqual("M 5,-6 L 7,-6 A 2,2 0 0,0 5,-8 Z", path.get("d"))

	def test_CircularSegment(self) -> None:
		path = _Child(CircularSegment(Point2D(5, 6), 2, Angle.FromDegrees(0), Angle.FromDegrees(90), stroke=BLACK))

		self.assertEqual(f"{NS}path", path.tag)
		self.assertEqual("M 7,6 A 2,2 0 0,1 5,8 Z", path.get("d"))

	def test_CircularSegment_Up(self) -> None:
		path = _Child(
			CircularSegment(Point2D(5, 6), 2, Angle.FromDegrees(0), Angle.FromDegrees(270), stroke=BLACK),
			direction=YAxisDirection.Up
		)

		self.assertEqual("M 7,-6 A 2,2 0 1,0 5,-4 Z", path.get("d"))

	def test_Annulus(self) -> None:
		path = _Child(Annulus(Point2D(5, 6), 1, 2, stroke=BLACK))

		self.assertEqual(f"{NS}path", path.tag)
		self.assertEqual("M 7,6 A 2,2 0 0,1 3,6 A 2,2 0 0,1 7,6 Z M 6,6 A 1,1 0 0,1 4,6 A 1,1 0 0,1 6,6 Z", path.get("d"))
		self.assertEqual("evenodd", path.get("fill-rule"))

	def test_AnnularSector(self) -> None:
		path = _Child(AnnularSector(Point2D(5, 6), 1, 2, Angle.FromDegrees(0), Angle.FromDegrees(90), stroke=BLACK))

		self.assertEqual(f"{NS}path", path.tag)
		self.assertEqual("M 7,6 A 2,2 0 0,1 5,8 L 5,7 A 1,1 0 0,0 6,6 Z", path.get("d"))

	def test_AnnularSector_Up(self) -> None:
		path = _Child(
			AnnularSector(Point2D(5, 6), 1, 2, Angle.FromDegrees(0), Angle.FromDegrees(270), stroke=BLACK),
			direction=YAxisDirection.Up
		)

		self.assertEqual("M 7,-6 A 2,2 0 1,0 5,-4 L 5,-5 A 1,1 0 1,1 6,-6 Z", path.get("d"))

	def test_EllipticalSector(self) -> None:
		path = _Child(EllipticalSector(Point2D(5, 6), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90), stroke=BLACK))

		self.assertEqual(f"{NS}path", path.tag)
		self.assertEqual("M 5,6 L 9,6 A 4,2 0 0,1 5,8 Z", path.get("d"))

	def test_EllipticalSector_Rotated(self) -> None:
		sector = EllipticalSector(
			Point2D(5, 6),
			4,
			2,
			Angle.FromDegrees(0),
			Angle.FromDegrees(90),
			axisDirection=Vector2D(0, 1),
			stroke=BLACK
		)
		path =   _Child(sector)

		self.assertEqual("M 5,6 L 5,10 A 4,2 90 0,1 3,6 Z", path.get("d"))

	def test_EllipticalSector_RotatedUp(self) -> None:
		sector = EllipticalSector(
			Point2D(5, 6),
			4,
			2,
			Angle.FromDegrees(0),
			Angle.FromDegrees(270),
			axisDirection=Vector2D(0, 1),
			stroke=BLACK
		)
		path =   _Child(sector, direction=YAxisDirection.Up)

		self.assertEqual("M 5,-6 L 5,-10 A 4,2 -90 1,0 7,-6 Z", path.get("d"))

	def test_EllipticalSegment(self) -> None:
		segment = EllipticalSegment(
			Point2D(5, 6),
			4,
			2,
			Angle.FromDegrees(0),
			Angle.FromDegrees(90),
			axisDirection=Vector2D(0, 1),
			stroke=BLACK
		)
		path = _Child(segment)

		self.assertEqual(f"{NS}path", path.tag)
		self.assertEqual("M 5,10 A 4,2 90 0,1 3,6 Z", path.get("d"))

	def test_EllipticalSegment_Large(self) -> None:
		"""A sweep of more than 180 degrees across 0 degrees sets the large-arc flag."""
		segment = EllipticalSegment(Point2D(0, 0), 4, 2, Angle.FromDegrees(300), Angle.FromDegrees(200), stroke=BLACK)
		path =    _Child(segment)

		self.assertEqual("M 2,-1.732 A 4,2 0 1,1 -3.064,1.286 Z", path.get("d"))

	def test_Path(self) -> None:
		segments = (
			GeometricLineSegment2D(Point2D(0, 0), Point2D(10, 0)),
			GeometricArcSegment2D(Point2D(10, 0), Point2D(10, 10), center=Point2D(10, 5), direction=SweepDirection.Clockwise),
			GeometricQuadraticBezierSegment2D(Point2D(10, 10), Point2D(5, 15), Point2D(0, 10)),
			GeometricCubicBezierSegment2D(Point2D(0, 10), Point2D(-5, 8), Point2D(-5, 2), Point2D(0, 0))
		)
		path = _Child(DrawablePath(segments, closed=True, stroke=BLACK))

		self.assertEqual("M 0,0 L 10,0 A 5,5 0 0,0 10,10 Q 5,15 0,10 C -5,8 -5,2 0,0 Z", path.get("d"))

	def test_Path_EllipticalArc(self) -> None:
		segments = (
			GeometricLineSegment2D(Point2D(0, 0), Point2D(4, 0)),
			GeometricEllipticalArcSegment2D(Point2D(4, 0), Point2D(0, 2), Point2D(0, 0), 4, 2),
			GeometricLineSegment2D(Point2D(0, 2), Point2D(0, 0))
		)
		path = _Child(DrawablePath(segments, closed=True, stroke=BLACK))

		self.assertEqual("M 0,0 L 4,0 A 4,2 0 0,1 0,2 L 0,0 Z", path.get("d"))

	def test_Polyline(self) -> None:
		path = _Child(Polyline((Point2D(0, 0), Point2D(10, 0), Point2D(10, 5)), stroke=BLACK))

		self.assertEqual("M 0,0 L 10,0 L 10,5", path.get("d"))

	def test_Text(self) -> None:
		text = _Child(Text(Point2D(5, 20), "a < b", alignment=TextAlignment.Center, font=Font("monospace", 8)))

		self.assertEqual(f"{NS}text", text.tag)
		self.assertEqual("a < b", text.text)
		self.assertEqual(("5", "20"), (text.get("x"), text.get("y")))
		self.assertEqual("middle", text.get("text-anchor"))
		self.assertEqual("monospace", text.get("font-family"))
		self.assertEqual("8", text.get("font-size"))
		self.assertEqual("#000000", text.get("fill"))

	def test_Text_Rotation(self) -> None:
		"""Turned about the position; the angle as a group's (y-axis down)."""
		text = _Child(Text(Point2D(5, 20), "a", rotation=90))

		self.assertEqual("rotate(90,5,20)", text.get("transform"))

	def test_Text_Rotation_Up(self) -> None:
		text = _Child(Text(Point2D(5, 20), "a", rotation=90), direction=YAxisDirection.Up)

		self.assertEqual("rotate(-90,5,-20)", text.get("transform"))

	def test_Text_Anchor(self) -> None:
		text = _Child(Text(Point2D(5, 20), "a", anchor=VerticalAnchor.Top, alignment=TextAlignment.Right))

		self.assertEqual("28", text.get("y"))
		self.assertEqual("end", text.get("text-anchor"))

	def test_Text_Lines(self) -> None:
		text =  _Child(Text(Point2D(5, 20), "a\nb", font=Font("serif", 10), lineHeight=1.5))
		spans = list(text)

		self.assertEqual(2, len(spans))
		self.assertEqual(("a", "5", "20"), (spans[0].text, spans[0].get("x"), spans[0].get("y")))
		self.assertEqual(("b", "5", "35"), (spans[1].text, spans[1].get("x"), spans[1].get("y")))

	def test_Text_Monospaced(self) -> None:
		"""Each line has its computed width; a single character has no distance to adjust."""
		font = Font("monospace", 10, isMonospaced=True)
		text = Text(Point2D(5, 20), "Nullable[Graph]", font=font)

		self.assertEqual("90", _Child(text).get("textLength"))
		self.assertAlmostEqual(90.0, text.BoundingBox.Width)
		self.assertIsNone(_Child(Text(Point2D(5, 20), "Nullable[Graph]", font=Font("monospace", 10))).get("textLength"))

		lines = _Child(Text(Point2D(5, 40), "a\nbcd", font=font))
		self.assertIsNone(lines.get("textLength"))
		self.assertListEqual([None, "18"], [span.get("textLength") for span in lines])

	def test_Text_Up(self) -> None:
		text =  _Child(Text(Point2D(5, 20), "a\nb", font=Font("serif", 10), lineHeight=1.5), direction=YAxisDirection.Up)
		spans = list(text)

		self.assertEqual(("-20", "-5"), (spans[0].get("y"), spans[1].get("y")))

	def test_Text_Font(self) -> None:
		font = Font("DejaVu Sans", 10, bold=True, smallCaps=True, fontStyle=FontStyle.Italic)
		text = _Child(Text(Point2D(0, 0), "a", font=font))

		self.assertEqual("DejaVu Sans", text.get("font-family"))
		self.assertEqual("bold", text.get("font-weight"))
		self.assertEqual("small-caps", text.get("font-variant"))
		self.assertEqual("italic", text.get("font-style"))

	def test_Text_Slanted(self) -> None:
		text = _Child(Text(Point2D(0, 0), "a", font=Font("serif", 10, fontStyle=FontStyle.Slanted)))

		self.assertEqual("oblique", text.get("font-style"))

	def test_Group(self) -> None:
		group = Group2D(Offset2D(10, 20), (Circle(Point2D(0, 0), 1, stroke=BLACK), ))
		frame = _Child(group)

		self.assertEqual(f"{NS}g", frame.tag)
		self.assertEqual("translate(10,20)", frame.get("transform"))
		self.assertEqual(f"{NS}circle", list(frame)[0].tag)

	def test_Group_Up(self) -> None:
		frame = _Child(Group2D(Offset2D(10, 20)), direction=YAxisDirection.Up)

		self.assertEqual("translate(10,-20)", frame.get("transform"))

	def test_Group_Origin(self) -> None:
		frame = _Child(Group2D())

		self.assertIsNone(frame.get("transform"))

	def test_Marker(self) -> None:
		circle = Circle(Point2D(5, 5), 3, stroke=BLACK)
		_ =      Shapes.Port("north", Offset2D(0, 3), marker=Circle(Point2D(0, 0), 1, stroke=BLACK), parent=circle)

		elements = list(_Render(circle))

		self.assertEqual(f"{NS}circle", elements[0].tag)
		self.assertEqual(f"{NS}g", elements[1].tag)
		self.assertEqual("translate(5,8)", elements[1].get("transform"))
		self.assertEqual(f"{NS}circle", list(elements[1])[0].tag)
		self.assertEqual("0", list(elements[1])[0].get("cx"))

	def test_Marker_Up(self) -> None:
		circle = Circle(Point2D(5, 5), 3, stroke=BLACK)
		_ =      Shapes.Port("north", Offset2D(0, 3), marker=Circle(Point2D(0, 0), 1, stroke=BLACK), parent=circle)

		self.assertEqual("translate(5,-8)", list(_Render(circle, direction=YAxisDirection.Up))[1].get("transform"))

	def test_Marker_OfGroup(self) -> None:
		group = Group2D(Offset2D(10, 20), (Circle(Point2D(0, 0), 1, stroke=BLACK), ))
		_ =     Shapes.Port("out", Offset2D(1, 0), marker=Circle(Point2D(0, 0), 1, stroke=BLACK), parent=group)

		frame =  _Child(group)
		marker = list(frame)[1]
		self.assertEqual("translate(10,20)", frame.get("transform"))
		self.assertEqual(f"{NS}g", marker.tag)
		self.assertEqual("translate(1,0)", marker.get("transform"))

	def test_Marker_Group(self) -> None:
		circle = Circle(Point2D(5, 5), 3, stroke=BLACK)
		marker = Group2D(Offset2D(1, 0), (Circle(Point2D(0, 0), 1, stroke=BLACK), Circle(Point2D(0, 0), 2, stroke=BLACK)))
		_ =      Shapes.Port("north", Offset2D(0, 3), marker=marker, parent=circle)

		markerElement = list(_Render(circle))[1]
		groupElement =  list(markerElement)[0]
		self.assertEqual("translate(5,8)", markerElement.get("transform"))
		self.assertEqual(f"{NS}g", groupElement.tag)
		self.assertEqual("translate(1,0)", groupElement.get("transform"))
		self.assertEqual(2, len(list(groupElement)))

	def test_Marker_WithoutMarker(self) -> None:
		circle = Circle(Point2D(5, 5), 3, stroke=BLACK)
		_ =      Shapes.Port("north", Offset2D(0, 3), parent=circle)

		self.assertEqual(1, len(list(_Render(circle))))


	def test_Label(self) -> None:
		rectangle = Rectangle(Point2D(0, 0), Point2D(0, 20), Point2D(40, 20), Point2D(40, 0), stroke=BLACK)
		_ =         Shapes.AreaLabel(
			"ab",
			Text(Point2D(0, 0), "ab"),
			Shapes.AreaLabelPlacement.OutsideTop,
			margin=2,
			parent=rectangle
		)

		elements = list(_Render(rectangle))
		label =    elements[1]
		text =     list(label)[0]
		self.assertEqual(f"{NS}polygon", elements[0].tag)
		self.assertEqual(f"{NS}g", label.tag)
		self.assertEqual("translate(20,-2)", label.get("transform"))
		self.assertEqual(f"{NS}text", text.tag)
		self.assertEqual("middle", text.get("text-anchor"))
		self.assertEqual("-2", text.get("y"))
		self.assertEqual("ab", text.text)

	def test_Label_Up(self) -> None:
		rectangle = Rectangle(Point2D(0, 0), Point2D(0, 20), Point2D(40, 20), Point2D(40, 0), stroke=BLACK)
		_ =         Shapes.AreaLabel(
			"ab",
			Text(Point2D(0, 0), "ab"),
			Shapes.AreaLabelPlacement.OutsideTop,
			margin=2,
			parent=rectangle
		)

		self.assertEqual("translate(20,-22)", list(_Render(rectangle, direction=YAxisDirection.Up))[1].get("transform"))

	def test_Label_AfterMarker(self) -> None:
		circle = Circle(Point2D(5, 5), 3, stroke=BLACK)
		_ =      Shapes.AreaLabel("c", Text(Point2D(0, 0), "c"), parent=circle)
		_ =      Shapes.Port("north", Offset2D(0, 3), marker=Circle(Point2D(0, 0), 1, stroke=BLACK), parent=circle)

		elements = list(_Render(circle))
		self.assertEqual(3, len(elements))
		self.assertEqual("translate(5,8)", elements[1].get("transform"))
		self.assertEqual("translate(5,5)", elements[2].get("transform"))
		self.assertEqual(f"{NS}text", list(elements[2])[0].tag)

	def test_Label_OfGroup(self) -> None:
		"""A group's label is drawn inside the group, after its children, so it turns with the group."""
		group = Group2D(Offset2D(10, 20), (Circle(Point2D(0, 0), 1, stroke=BLACK), ), rotation=90)
		_ =     Shapes.AreaLabel("g", Text(Point2D(0, 0), "g"), parent=group)

		elements = list(_Render(group))
		children = list(elements[0])
		self.assertEqual(1, len(elements))
		self.assertEqual("translate(10,20) rotate(90)", elements[0].get("transform"))
		self.assertEqual(f"{NS}circle", children[0].tag)
		self.assertEqual(f"{NS}g", children[1].tag)
		self.assertEqual(f"{NS}text", list(children[1])[0].tag)


class GroupAttributes(Testcase):
	"""The identifier, the CSS classes and the tooltip of a group."""

	def test_NoAttributes(self) -> None:
		self.assertEqual(
			"<g />",
			SVGRenderer(Canvas2D(YAxisDirection.Down, Size2D(1, 1), (Group2D(), ))).Render().split("\n")[1].strip()
		)

	def test_Document(self) -> None:
		"""The attributes' order, the tooltip as first child and the indentation."""
		group =  Group2D(
			Offset2D(10, 20),
			(Circle(Point2D(0, 0), 1, stroke=BLACK), ),
			rotation=90,
			identifier="axis",
			cssClasses=("pytooling-diagram-axis", "pytooling-sticky-top"),
			tooltip="time since the trace began"
		)
		canvas = Canvas2D(YAxisDirection.Down, Size2D(100, 50), (group, ))

		self.assertEqual(
			(
				'<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="100pt" height="50pt" viewBox="0 0 100 50" '
				'stroke-miterlimit="10">\n'
				'\t<g id="axis" class="pytooling-diagram-axis pytooling-sticky-top" transform="translate(10,20) rotate(90)">\n'
				'\t\t<title>time since the trace began</title>\n'
				'\t\t<circle cx="0" cy="0" r="1" fill="none" stroke="#000000" stroke-width="1" />\n'
				'\t</g>\n'
				'</svg>\n'
			),
			SVGRenderer(canvas).Render()
		)

	def test_Identifier(self) -> None:
		frame = _Child(Group2D(identifier="bar"))

		self.assertDictEqual({"id": "bar"}, frame.attrib)
		self.assertEqual(0, len(frame))

	def test_CSSClasses(self) -> None:
		frame = _Child(Group2D(cssClasses=("job", "failed")))

		self.assertDictEqual({"class": "job failed"}, frame.attrib)
		self.assertEqual(0, len(frame))

	def test_Tooltip(self) -> None:
		"""A group without shapes keeps its tooltip."""
		frame = _Child(Group2D(tooltip="Unit testing"))

		self.assertDictEqual({}, frame.attrib)
		self.assertListEqual([f"{NS}title"], [child.tag for child in frame])
		self.assertEqual("Unit testing", frame[0].text)

	def test_Tooltip_Escaped(self) -> None:
		canvas = Canvas2D(YAxisDirection.Down, Size2D(1, 1), (Group2D(tooltip='</title><a href="x">&amp;'), ))

		svg = SVGRenderer(canvas).Render()

		self.assertIn('<title>&lt;/title&gt;&lt;a href="x"&gt;&amp;amp;</title>', svg)
		self.assertEqual('</title><a href="x">&amp;', fromstring(svg).find(f"{NS}g/{NS}title").text)

	def test_Tooltip_Lines(self) -> None:
		frame = _Child(Group2D(tooltip="Unit testing\n  Begin: 1:40\n  End:   3:20"))

		self.assertEqual("Unit testing\n  Begin: 1:40\n  End:   3:20", frame[0].text)

	def test_Nested(self) -> None:
		inner = Group2D(Offset2D(1, 0), identifier="bar", tooltip="Unit testing")
		outer = Group2D(Offset2D(0, 1), (inner, ), identifier="row", tooltip="Pipeline")

		outerFrame = _Child(outer)
		innerFrame = outerFrame[1]

		self.assertDictEqual({"id": "row", "transform": "translate(0,1)"}, outerFrame.attrib)
		self.assertEqual("Pipeline", outerFrame[0].text)
		self.assertDictEqual({"id": "bar", "transform": "translate(1,0)"}, innerFrame.attrib)
		self.assertEqual("Unit testing", innerFrame[0].text)

	def test_Element(self) -> None:
		"""A group rendered on its own is wrapped by a group moved to its frame."""
		canvas = Canvas2D(YAxisDirection.Down)
		outer =  Group2D(Offset2D(5, 5), identifier="row", parent=canvas)
		inner =  Group2D(
			Offset2D(1, 0), (Circle(Point2D(0, 0), 1, stroke=BLACK), ), identifier="bar", cssClasses=("job", ), parent=outer
		)

		frame = fromstring(SVGRenderer(inner).Render())[0]

		self.assertDictEqual({"transform": "translate(5,5)"}, frame.attrib)
		self.assertDictEqual({"id": "bar", "class": "job", "transform": "translate(1,0)"}, frame[0].attrib)

	def test_Identifier_Twice(self) -> None:
		"""A copy keeps the identifier, also inside of another group."""
		bar =    Group2D(identifier="bar", cssClasses=("job", ))
		canvas = Canvas2D(YAxisDirection.Down, Size2D(1, 1), (bar, Group2D(children=(bar.Copy(), ))))

		with self.assertRaises(DuplicateIdentifierError) as context:
			_ = SVGRenderer(canvas).Render()

		self.assertEqual("Two groups of the drawing have the same identifier.", str(context.exception))
		self.assertListEqual(
			[
				"Got identifier 'bar'.",
				"Put a copied group without identifier into a group with its own identifier."
			],
			context.exception.__notes__
		)

	def test_Identifier_Marker(self) -> None:
		"""A marker drawn at both ends of a line can't have an identifier."""
		marker = ShapeMarker(Group2D(children=(Circle(Point2D(0, 0), 1, stroke=BLACK), ), identifier="end"))
		line =   LineSegment2D(Point2D(0, 0), Point2D(10, 0), stroke=BLACK, startMarker=marker, endMarker=marker)

		with self.assertRaises(DuplicateIdentifierError) as context:
			_ = _Render(line)

		self.assertEqual("Got identifier 'end'.", context.exception.__notes__[0])

	def test_Identifier_Copies(self) -> None:
		"""Copies of a group without identifier, each in a group with its own identifier."""
		template = Group2D(children=(Circle(Point2D(0, 0), 1, stroke=BLACK), ), cssClasses=("job", ))

		root = _Render(*(Group2D(children=(template.Copy(), ), identifier=f"bar-{number}") for number in range(2)))

		self.assertListEqual(["bar-0", "bar-1"], [frame.get("id") for frame in root])
		self.assertListEqual(["job", "job"], [frame[0].get("class") for frame in root])

	def test_CSSClasses_Shared(self) -> None:
		root = _Render(Group2D(cssClasses=("job", )), Group2D(cssClasses=("job", )))

		self.assertListEqual(["job", "job"], [frame.get("class") for frame in root])

	def test_IdentifierPrefix(self) -> None:
		"""The same canvas rendered twice for one HTML page."""
		inner =  Group2D(identifier="bar", cssClasses=("job", ))
		canvas = Canvas2D(YAxisDirection.Down, Size2D(1, 1), (Group2D(children=(inner, ), identifier="row"), Group2D()))

		identifiers = []
		for prefix in ("chart1-", "chart2-"):
			root = fromstring(SVGRenderer(canvas, identifierPrefix=prefix).Render())
			self.assertEqual("job", root[0][0].get("class"))
			self.assertIsNone(root[1].get("id"))
			for frame in root.iter(f"{NS}g"):
				if (identifier := frame.get("id")) is not None:
					identifiers.append(identifier)

		self.assertListEqual(["chart1-row", "chart1-bar", "chart2-row", "chart2-bar"], identifiers)


class Styles(Testcase):
	def test_NoStroke(self) -> None:
		circle = _Child(Circle(Point2D(0, 0), 1))

		self.assertIsNone(circle.get("stroke"))
		self.assertEqual("none", circle.get("fill"))

	def test_Stroke(self) -> None:
		circle = _Child(Circle(Point2D(0, 0), 1, stroke=Stroke(1.5, RGBAColor(255, 128, 0))))

		self.assertEqual("#ff8000", circle.get("stroke"))
		self.assertEqual("1.5", circle.get("stroke-width"))
		self.assertIsNone(circle.get("stroke-opacity"))
		self.assertIsNone(circle.get("stroke-dasharray"))

	def test_Stroke_Translucent(self) -> None:
		circle = _Child(Circle(Point2D(0, 0), 1, stroke=Stroke(1, RGBAColor(0, 0, 0, 0.25))))

		self.assertEqual("0.25", circle.get("stroke-opacity"))

	def test_Stroke_Dashed(self) -> None:
		circle = _Child(Circle(Point2D(0, 0), 1, stroke=Stroke(2, RGBAColor(0, 0, 0), LineStyle.Dashed)))

		self.assertEqual("8 4", circle.get("stroke-dasharray"))

	def test_Stroke_Dotted(self) -> None:
		circle = _Child(Circle(Point2D(0, 0), 1, stroke=Stroke(2, RGBAColor(0, 0, 0), LineStyle.Dotted)))

		self.assertEqual("2 4", circle.get("stroke-dasharray"))

	def test_Stroke_CurrentColor(self) -> None:
		circle = _Child(Circle(Point2D(0, 0), 1, stroke=Stroke(1, CurrentColor())))

		self.assertEqual("currentColor", circle.get("stroke"))

	def test_Fill(self) -> None:
		circle = _Child(Circle(Point2D(0, 0), 1, fill=Fill(RGBAColor(0, 0, 255, 0.5))))

		self.assertEqual("#0000ff", circle.get("fill"))
		self.assertEqual("0.5", circle.get("fill-opacity"))

	def test_Fill_CurrentColor(self) -> None:
		circle = _Child(Circle(Point2D(0, 0), 1, fill=Fill(CurrentColor())))

		self.assertEqual("currentColor", circle.get("fill"))


class WaveFill(PatternFill):
	"""A pattern no renderer knows."""


class Patterns(Testcase):
	def _Patterns(self, *children: object, direction: YAxisDirection = YAxisDirection.Down, **options: object) -> list:
		canvas = Canvas2D(direction, Size2D(100, 50), children)
		return fromstring(SVGRenderer(canvas, **options).Render()).findall(f"{NS}defs/{NS}pattern")

	def _Absolute(self, x: float, y: float, *transforms: str) -> tuple[float, float]:
		"""Apply the transforms of nested SVG elements, the innermost first."""
		for transform in transforms:
			for name, arguments in reversed(findall(r"(\w+)\(([^)]+)\)", transform)):
				numbers = [float(number) for number in arguments.split(",")]
				if name == "translate":
					x += numbers[0]
					y += numbers[1]
				else:
					angle =    radians(numbers[0])
					rotatedX = x * cos(angle) - y * sin(angle)
					y =        x * sin(angle) + y * cos(angle)
					x =        rotatedX

		return x, y

	def test_HatchFill(self) -> None:
		circle = Circle(Point2D(0, 0), 1, stroke=BLACK, fill=HatchFill(RGBAColor(0, 0, 255)))
		root =   _Render(circle)

		self.assertListEqual([f"{NS}defs", f"{NS}circle"], [element.tag for element in root])
		self.assertEqual("url(#hatch-45-4-1-0000ff)", root[1].get("fill"))
		self.assertIsNone(root[1].get("fill-opacity"))
		self.assertEqual("#000000", root[1].get("stroke"))

		pattern = root[0][0]
		self.assertDictEqual({
			"id":               "hatch-45-4-1-0000ff",
			"width":            "4",
			"height":           "4",
			"patternUnits":     "userSpaceOnUse",
			"patternTransform": "rotate(45)"
		}, pattern.attrib)
		self.assertEqual(1, len(pattern))
		self.assertEqual(f"{NS}path", pattern[0].tag)
		self.assertDictEqual({"d": "M 0,2 H 4", "stroke": "#0000ff", "stroke-width": "1"}, pattern[0].attrib)

	def test_HatchFill_Background(self) -> None:
		fill =    HatchFill(
			CurrentColor(), background=RGBAColor(255, 255, 0, 0.5), distance=3, lineWidth=0.5, angle=0
		)
		pattern = self._Patterns(Circle(Point2D(0, 0), 1, fill=fill))[0]

		self.assertEqual("hatch-0-3-0_5-currentColor-on-ffff00_0_5", pattern.get("id"))
		self.assertIsNone(pattern.get("patternTransform"))
		self.assertListEqual([f"{NS}rect", f"{NS}path"], [element.tag for element in pattern])
		self.assertDictEqual(
			{"width": "3", "height": "3", "fill": "#ffff00", "fill-opacity": "0.5"}, pattern[0].attrib
		)
		self.assertDictEqual({"d": "M 0,1.5 H 3", "stroke": "currentColor", "stroke-width": "0.5"}, pattern[1].attrib)

	def test_CrossHatchFill(self) -> None:
		"""Both lines are one path, so a translucent color isn't darker at the crossings."""
		pattern = self._Patterns(Circle(Point2D(0, 0), 1, fill=CrossHatchFill(RGBAColor(0, 0, 255, 0.5))))[0]

		self.assertEqual("crosshatch-45-4-1-0000ff_0_5", pattern.get("id"))
		self.assertEqual(1, len(pattern))
		self.assertDictEqual(
			{"d": "M 0,2 H 4 M 2,0 V 4", "stroke": "#0000ff", "stroke-opacity": "0.5", "stroke-width": "1"},
			pattern[0].attrib
		)

	def test_DotFill(self) -> None:
		pattern = self._Patterns(Circle(Point2D(0, 0), 1, fill=DotFill(RGBAColor(0, 0, 255), radius=0.75)))[0]

		self.assertEqual("dots-45-4-0_75-0000ff", pattern.get("id"))
		self.assertEqual(1, len(pattern))
		self.assertEqual(f"{NS}circle", pattern[0].tag)
		self.assertDictEqual({"cx": "2", "cy": "2", "r": "0.75", "fill": "#0000ff"}, pattern[0].attrib)

	def test_Up(self) -> None:
		"""The angle is counterclockwise with the y-axis up."""
		pattern = self._Patterns(
			Circle(Point2D(0, 0), 1, fill=HatchFill(RGBAColor(0, 0, 255), angle=30)), direction=YAxisDirection.Up
		)[0]

		self.assertEqual("rotate(-30)", pattern.get("patternTransform"))

	def test_NoPattern(self) -> None:
		self.assertIsNone(_Render(Circle(Point2D(0, 0), 1, fill=Fill(RGBAColor(0, 0, 255)))).find(f"{NS}defs"))

	def test_Title(self) -> None:
		"""The title stays the first child of the image."""
		canvas = Canvas2D(size=Size2D(1, 1), children=(Circle(Point2D(0, 0), 1, fill=HatchFill(RGBAColor(0, 0, 0))), ))
		root =   fromstring(SVGRenderer(canvas, title="Example").Render())

		self.assertListEqual([f"{NS}title", f"{NS}defs", f"{NS}circle"], [element.tag for element in root])

	def test_Equal(self) -> None:
		"""Equal patterns are written once, in the order of their first use."""
		root = _Render(
			Circle(Point2D(0, 0), 1, fill=HatchFill(RGBAColor(0, 0, 0))),
			Circle(Point2D(9, 0), 1, fill=DotFill(RGBAColor(0, 0, 0))),
			Circle(Point2D(0, 9), 1, fill=HatchFill(RGBAColor(0, 0, 0), angle=225)),
			Group2D(None, (Circle(Point2D(9, 9), 1, fill=HatchFill(RGBAColor(0, 0, 0))), ))
		)

		self.assertListEqual(
			["hatch-45-4-1-000000", "dots-45-4-1-000000"], [pattern.get("id") for pattern in root.find(f"{NS}defs")]
		)
		self.assertListEqual(
			[
				"url(#hatch-45-4-1-000000)",
				"url(#dots-45-4-1-000000)",
				"url(#hatch-45-4-1-000000)",
				"url(#hatch-45-4-1-000000)"
			],
			[circle.get("fill") for circle in (*root.findall(f"{NS}circle"), *root.findall(f"{NS}g/{NS}circle"))]
		)

	def test_RenderTwice(self) -> None:
		canvas =   Canvas2D(size=Size2D(1, 1), children=(Circle(Point2D(0, 0), 1, fill=HatchFill(RGBAColor(0, 0, 0))), ))
		renderer = SVGRenderer(canvas)
		first =    renderer.Render()

		self.assertEqual(first, renderer.Render())

		canvas.Children[0].Fill = None
		self.assertNotIn("<defs>", renderer.Render())

	def test_IdentifierPrefix(self) -> None:
		circle = Circle(Point2D(0, 0), 1, fill=HatchFill(RGBAColor(0, 0, 0)))
		canvas = Canvas2D(YAxisDirection.Down, Size2D(1, 1), (circle, ))
		root =   fromstring(SVGRenderer(canvas, identifierPrefix="chart1-").Render())

		self.assertEqual("chart1-hatch-45-4-1-000000", root[0][0].get("id"))
		self.assertEqual("url(#chart1-hatch-45-4-1-000000)", root[1].get("fill"))

	def test_DuplicateIdentifier(self) -> None:
		circle = Circle(Point2D(0, 0), 1, fill=HatchFill(RGBAColor(0, 0, 0)))
		with self.assertRaises(DuplicateIdentifierError) as context:
			_ = _Render(Group2D(None, (circle, ), identifier="hatch-45-4-1-000000"))

		self.assertEqual("A group and a pattern of the drawing have the same identifier.", str(context.exception))
		self.assertListEqual(["Got identifier 'hatch-45-4-1-000000'."], context.exception.__notes__)

	def test_Frame(self) -> None:
		"""A pattern is fixed to the origin of the drawing: the offset and the rotation of the groups are taken back."""
		for direction in YAxisDirection:
			for fill, points in (
				(HatchFill(RGBAColor(0, 0, 0), distance=7, angle=20),      ((0, 3.5), (7, 3.5))),
				(CrossHatchFill(RGBAColor(0, 0, 0), distance=7, angle=20), ((3.5, 3.5), ))
			):
				with self.subTest(direction=direction, fill=fill):
					inner =   Group2D(Offset2D(5, -3), (Circle(Point2D(0, 0), 9, fill=fill), ), rotation=40)
					root =    _Render(Group2D(Offset2D(13, 11), (inner, ), rotation=65), direction=direction)
					pattern = root.find(f"{NS}defs/{NS}pattern").get("patternTransform")
					outer =   root.find(f"{NS}g")
					sign =    1 if direction is YAxisDirection.Down else -1
					for point in points:
						x, y = self._Absolute(*point, pattern, outer[0].get("transform"), outer.get("transform"))

						self.assertAlmostEqual(3.5, (sign * y * cos(radians(20)) - x * sin(radians(20))) % 7, 2)
						if isinstance(fill, CrossHatchFill):
							self.assertAlmostEqual(3.5, (x * cos(radians(20)) + sign * y * sin(radians(20))) % 7, 2)

	def test_Ellipse(self) -> None:
		"""An ellipse is rotated by its own transform, which is taken back too."""
		for direction in YAxisDirection:
			with self.subTest(direction=direction):
				ellipse = Ellipse(
					Point2D(30, 20), 9, 4, direction=Vector2D(3, 1), fill=HatchFill(RGBAColor(0, 0, 0), distance=7, angle=20)
				)
				root =    _Render(ellipse, direction=direction)
				pattern = root[0][0].get("patternTransform")
				angle, centerX, centerY = findall(r"[-.\d]+", root[1].get("transform"))
				sign =    1 if direction is YAxisDirection.Down else -1
				for point in ((0, 3.5), (7, 3.5)):
					x, y = self._Absolute(
						*point, pattern, f"translate({-float(centerX)},{-float(centerY)})", f"rotate({angle})",
						f"translate({centerX},{centerY})"
					)

					self.assertAlmostEqual(3.5, (sign * y * cos(radians(20)) - x * sin(radians(20))) % 7, 2)

	def test_Unsupported(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = _Render(Circle(Point2D(0, 0), 1, fill=WaveFill(RGBAColor(0, 0, 0))))

		self.assertEqual("Pattern is not supported by 'SVGRenderer'.", str(context.exception))
		self.assertEqual(1, len(context.exception.__notes__))


class Rotation(Testcase):
	def test_Group(self) -> None:
		frame = _Child(Group2D(Offset2D(10, 20), (Circle(Point2D(0, 0), 1, stroke=BLACK), ), rotation=90))

		self.assertEqual("translate(10,20) rotate(90)", frame.get("transform"))
		self.assertEqual("0", list(frame)[0].get("cx"))

	def test_Group_Up(self) -> None:
		frame = _Child(Group2D(Offset2D(10, 20), rotation=90), direction=YAxisDirection.Up)

		self.assertEqual("translate(10,-20) rotate(-90)", frame.get("transform"))

	def test_Group_Origin(self) -> None:
		frame = _Child(Group2D(rotation=30))

		self.assertEqual("rotate(30)", frame.get("transform"))

	def test_Element(self) -> None:
		canvas = Canvas2D(YAxisDirection.Down)
		group =  Group2D(Offset2D(10, 20), rotation=90, parent=canvas)
		circle = Circle(Point2D(5, 0), 1, stroke=BLACK, parent=group)

		root =  fromstring(SVGRenderer(circle).Render())
		frame = list(root)[0]
		self.assertEqual("8.5 23.5 3 3", root.get("viewBox"))
		self.assertEqual("translate(10,20) rotate(90)", frame.get("transform"))
		self.assertEqual("5", list(frame)[0].get("cx"))

	def test_Canvas(self) -> None:
		canvas = Canvas2D(YAxisDirection.Down, children=(Circle(Point2D(5, 0), 1, stroke=BLACK), ), rotation=90)

		root =  fromstring(SVGRenderer(canvas).Render())
		frame = list(root)[0]
		self.assertEqual("-1.5 3.5 3 3", root.get("viewBox"))
		self.assertEqual("rotate(90)", frame.get("transform"))
		self.assertEqual("5", list(frame)[0].get("cx"))
