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
Unit tests for the markers at the start and end of a line in :mod:`pyTooling.Cartesian2D.Drawing`.
"""
from copy                                    import copy, deepcopy
from math                                    import hypot
from xml.etree.ElementTree                   import fromstring

from pyTooling.Cartesian2D                   import Angle, Point2D, Offset2D, Vector2D, SweepDirection, Line2D, \
                                                    LineSegment2D as GeometricLineSegment2D, \
                                                    ArcSegment2D as GeometricArcSegment2D, \
                                                    EllipticalArcSegment2D as GeometricEllipticalArcSegment2D, \
                                                    QuadraticBezierSegment2D as GeometricQuadraticBezierSegment2D, \
                                                    CubicBezierSegment2D as GeometricCubicBezierSegment2D
from pyTooling.Cartesian2D.Groups            import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing           import RGBAColor, LineStyle, Stroke, Fill, Marker, LineMarkersMixin, \
                                                    ArrowMarker, OpenArrowMarker, DiamondMarker, RectangleMarker, \
                                                    CircleMarker, BarMarker, CrossMarker, ShapeMarker, LineSegment2D, \
                                                    ArcSegment2D, EllipticalArcSegment2D, QuadraticBezierSegment2D, \
                                                    CubicBezierSegment2D, Polygon, Rectangle, Circle, Path, Polyline
from pyTooling.Cartesian2D.Render.SVG        import SVGRenderer
from pyTooling.Cartesian2D.Render.TikZ       import TikZRenderer
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer
from pyTooling.MetaClasses                   import AbstractClassError
from pyTooling.Testing                       import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


BLACK =  RGBAColor(0, 0, 0)
RED =    RGBAColor(255, 0, 0)
LINE =   Stroke(1, BLACK)
FILLED = ArrowMarker()
HOLLOW = ArrowMarker(filled=False)
TIP =    hypot(8, 3) / 6
"""Distance of the drawn tip from the triangle's tip of an 8 by 6 arrowhead with an outline of width 1."""


def _Lines(**arguments: object) -> list[LineMarkersMixin]:
	"""A line of each drawable class from (0, 0) to (40, 0)."""
	start = Point2D(0, 0)
	end =   Point2D(40, 0)
	return [
		LineSegment2D(start, end, **arguments),
		ArcSegment2D(start, end, height=20, **arguments),
		EllipticalArcSegment2D(start, end, Point2D(20, 0), 20, 10, **arguments),
		QuadraticBezierSegment2D(start, Point2D(20, 30), end, **arguments),
		CubicBezierSegment2D(start, Point2D(10, 30), Point2D(30, -30), end, **arguments),
		Path((GeometricLineSegment2D(start, Point2D(20, 0)), GeometricLineSegment2D(Point2D(20, 0), end)), **arguments),
		Polyline((start, Point2D(20, 0), end), **arguments)
	]


class Markers(Testcase):
	def test_LineMarker(self) -> None:
		with self.assertRaises(AbstractClassError):
			_ = Marker(8, 6, True)

	def test_Arrow(self) -> None:
		marker = ArrowMarker(10, 7, filled=False)

		self.assertEqual(10, marker.Length)
		self.assertEqual(7, marker.Width)
		self.assertFalse(marker.IsFilled)

	def test_Arrow_Default(self) -> None:
		marker = ArrowMarker()

		self.assertEqual(8, marker.Length)
		self.assertEqual(6, marker.Width)
		self.assertTrue(marker.IsFilled)
		self.assertIsNone(marker.Stroke)
		self.assertIsNone(marker.Fill)

	def test_Style(self) -> None:
		stroke = Stroke(2, RED)
		fill =   Fill(RED)
		marker = ArrowMarker(stroke=stroke, fill=fill)

		self.assertIs(stroke, marker.Stroke)
		self.assertIs(fill, marker.Fill)

	def test_Sizes(self) -> None:
		for marker, length, width, isFilled in (
			(OpenArrowMarker(9, 5),       9, 5, False),
			(DiamondMarker(10, 4),       10, 4, True),
			(DiamondMarker(10, 4, False), 10, 4, False),
			(RectangleMarker(7, 5),       7, 5, True),
			(CircleMarker(5),             5, 5, True),
			(CircleMarker(5, False),      5, 5, False),
			(BarMarker(7),                0, 7, False),
			(CrossMarker(4, 5),           4, 5, False)
		):
			with self.subTest(marker=marker):
				self.assertEqual(length, marker.Length)
				self.assertEqual(width, marker.Width)
				self.assertIs(isFilled, marker.IsFilled)

	def test_Style_Kinds(self) -> None:
		"""Each kind of marker draws its shapes in its own stroke, and a filled one its area in its own fill."""
		stroke = Stroke(2, RED)
		fill =   Fill(RED)
		for markerClass in (
			ArrowMarker, OpenArrowMarker, DiamondMarker, RectangleMarker, CircleMarker, BarMarker, CrossMarker
		):
			with self.subTest(markerClass=markerClass.__name__):
				marker =    markerClass(stroke=stroke)
				_, shapes = LineSegment2D(Point2D(0, 0), Point2D(40, 0), stroke=LINE, endMarker=marker)._DrawnParts()

				self.assertIs(stroke, marker.Stroke)
				for shape in shapes:
					self.assertIs(stroke, shape.Stroke)

		for markerClass in (ArrowMarker, DiamondMarker, RectangleMarker, CircleMarker):
			with self.subTest(markerClass=markerClass.__name__, style="fill"):
				marker =       markerClass(fill=fill)
				_, (shape, ) = LineSegment2D(Point2D(0, 0), Point2D(40, 0), stroke=LINE, endMarker=marker)._DrawnParts()

				self.assertIs(fill, shape.Fill)
				self.assertIs(LINE, shape.Stroke)

	def test_CircleParameters(self) -> None:
		for diameter, exceptionType, message in (
			(None,         ValueError, "Parameter 'diameter' is None."),
			("6",          TypeError,  "Parameter 'diameter' is not of type 'float' or 'int'."),
			(0,            ValueError, "Parameter 'diameter' isn't positive."),
			(float("inf"), ValueError, "Parameter 'diameter' isn't finite.")
		):
			with self.subTest(diameter=diameter):
				with self.assertRaises(exceptionType) as context:
					_ = CircleMarker(diameter)

				self.assertEqual(message, str(context.exception))

	def test_BarParameters(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = BarMarker(-1)

		self.assertEqual("Parameter 'width' is negative.", str(context.exception))

	def test_Parameters(self) -> None:
		for arguments, exceptionType, message in (
			({"length": None},         ValueError, "Parameter 'length' is None."),
			({"length": "8"},          TypeError,  "Parameter 'length' is not of type 'float' or 'int'."),
			({"length": 0},            ValueError, "Parameter 'length' isn't positive."),
			({"length": float("inf")}, ValueError, "Parameter 'length' isn't finite."),
			({"width": None},          ValueError, "Parameter 'width' is None."),
			({"width": "6"},           TypeError,  "Parameter 'width' is not of type 'float' or 'int'."),
			({"width": -1},            ValueError, "Parameter 'width' isn't positive."),
			({"width": float("inf")},  ValueError, "Parameter 'width' isn't finite."),
			({"filled": None},         ValueError, "Parameter 'filled' is None."),
			({"filled": 1},            TypeError,  "Parameter 'filled' is not of type 'bool'."),
			({"stroke": BLACK},        TypeError,  "Parameter 'stroke' is not of type 'Stroke'."),
			({"fill": BLACK},          TypeError,  "Parameter 'fill' is not of type 'Fill'."),
			(
				{"filled": False, "fill": Fill(BLACK)}, ValueError,
				"Parameter 'fill' is given, while the marker isn't filled."
			)
		):
			with self.subTest(arguments=arguments):
				with self.assertRaises(exceptionType) as context:
					_ = ArrowMarker(**arguments)

				self.assertEqual(message, str(context.exception))

	def test_Immutable(self) -> None:
		marker = ArrowMarker()

		for name in ("Length", "Width", "IsFilled", "Stroke", "Fill"):
			with self.subTest(name=name), self.assertRaises(AttributeError):
				setattr(marker, name, 1)

	def test_Comparison(self) -> None:
		self.assertTrue(ArrowMarker(8, 6) == ArrowMarker(8, 6))
		self.assertFalse(ArrowMarker(8, 6) != ArrowMarker(8, 6))
		self.assertEqual(hash(ArrowMarker(8, 6)), hash(ArrowMarker(8, 6)))
		self.assertTrue(ArrowMarker(8, 6) != ArrowMarker(9, 6))
		self.assertTrue(ArrowMarker(8, 6) != ArrowMarker(8, 7))
		self.assertTrue(ArrowMarker(8, 6) != ArrowMarker(8, 6, filled=False))

	def test_Comparison_Style(self) -> None:
		plain =  ArrowMarker()
		stroke = ArrowMarker(stroke=LINE)
		fill =   ArrowMarker(fill=Fill(BLACK))

		self.assertTrue(stroke == ArrowMarker(stroke=Stroke(1, BLACK)))
		self.assertTrue(fill == ArrowMarker(fill=Fill(BLACK)))
		self.assertEqual(hash(stroke), hash(ArrowMarker(stroke=Stroke(1, BLACK))))
		self.assertTrue(plain != stroke)
		self.assertTrue(stroke != plain)
		self.assertTrue(plain != fill)
		self.assertTrue(stroke != fill)
		self.assertTrue(stroke != ArrowMarker(stroke=Stroke(2, BLACK)))
		self.assertTrue(fill != ArrowMarker(fill=Fill(RED)))

	def test_Comparison_TypeError(self) -> None:
		for operator, compare in (
			("==", lambda marker: marker == LINE),
			("!=", lambda marker: marker != LINE)
		):
			with self.subTest(operator=operator):
				with self.assertRaises(TypeError) as context:
					_ = compare(ArrowMarker())

				self.assertEqual(f"Second operand is not supported by {operator} operator.", str(context.exception))

	def test_Comparison_Class(self) -> None:
		self.assertTrue(ArrowMarker(6, 6, filled=False) != CrossMarker(6, 6))

	def test_repr(self) -> None:
		fill = Fill(RED)

		self.assertEqual("ArrowMarker(length=8, width=6, filled=True)", repr(ArrowMarker()))
		self.assertEqual(
			f"ArrowMarker(length=8, width=6, filled=True, stroke={LINE!r}, fill={fill!r})",
			repr(ArrowMarker(stroke=LINE, fill=fill))
		)


class ShapeMarkers(Testcase):
	def test_Shape(self) -> None:
		canvas = Canvas2D()
		shape =  Rectangle(Point2D(0, 1), Point2D(-4, 1), Point2D(-4, -1), Point2D(0, -1), fill=Fill(BLACK), parent=canvas)
		marker = ShapeMarker(shape, 4)

		shape.Move(Offset2D(100, 0))
		self.assertEqual(4, marker.Length)
		self.assertEqual(2, marker.Width)
		self.assertFalse(marker.IsFilled)
		self.assertIsNone(marker.Shape.Parent)
		self.assertTupleEqual((0, 1), marker.Shape.Points[0].ToTuple())
		self.assertIsNot(marker.Shape, marker.Shape)

	def test_Group(self) -> None:
		circles = (Circle(Point2D(-3, 0), 3, fill=Fill(BLACK)), Circle(Point2D(-9, 0), 3, stroke=LINE))
		group =   Group2D(None, circles)
		line, (drawn, ) = LineSegment2D(
			Point2D(0, 0), Point2D(0, 40), stroke=LINE, endMarker=ShapeMarker(group, 12)
		)._DrawnParts()

		self.assertIsInstance(drawn, Group2D)
		self.assertAlmostEqual(28, line.Points[-1].Y)
		for child, y in zip(drawn.Children, (37, 31)):
			center = child.Center.Absolute
			self.assertAlmostEqual(0, center.X)
			self.assertAlmostEqual(y, center.Y)

	def test_Parameters(self) -> None:
		for arguments, exceptionType, message in (
			((None, ),                     ValueError, "Parameter 'shape' is None."),
			((LINE, ),                     TypeError,  "Parameter 'shape' is not of type 'Shape' or 'Group2D'."),
			((Circle(Point2D(0, 0), 1), None), ValueError, "Parameter 'length' is None."),
			((Circle(Point2D(0, 0), 1), -1),   ValueError, "Parameter 'length' is negative.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					_ = ShapeMarker(*arguments)

				self.assertEqual(message, str(context.exception))

	def test_Comparison(self) -> None:
		"""Two markers are equal, if they draw the same shape object."""
		circle = Circle(Point2D(0, 0), 1)
		marker = ShapeMarker(circle)

		self.assertTrue(marker == copy(marker))
		self.assertEqual(hash(marker), hash(copy(marker)))
		self.assertTrue(marker != ShapeMarker(circle))
		self.assertTrue(marker != CrossMarker())

	def test_repr(self) -> None:
		circle = Circle(Point2D(0, 0), 1)

		self.assertEqual(f"ShapeMarker({circle!r}, length=2)", repr(ShapeMarker(circle, 2)))

	def test_Mirror(self) -> None:
		"""A half arrowhead changes the side, if its line is mirrored; a symmetric marker stays the same."""
		half =   Polygon((Point2D(0, 0), Point2D(-8, 4), Point2D(-8, 0)), fill=Fill(BLACK))
		marker = ShapeMarker(half)
		for line in _Lines(stroke=LINE, startMarker=FILLED, endMarker=marker):
			with self.subTest(line=line.__class__.__name__):
				for mirror in (
					lambda element: element.MirrorX(),
					lambda element: element.MirrorY(),
					lambda element: element.MirrorAt(Line2D(Vector2D(1, 1), 0))
				):
					mirrored = line.Copy()
					mirror(mirrored)

					self.assertIs(FILLED, mirrored.StartMarker)
					self.assertAlmostEqual(-4, mirrored.EndMarker.Shape.Points[1].Y)
					self.assertAlmostEqual(-8, mirrored.EndMarker.Shape.Points[1].X)

				self.assertIs(marker, line.EndMarker)


class Lines(Testcase):
	def test_Default(self) -> None:
		for line in _Lines(stroke=LINE):
			with self.subTest(line=line.__class__.__name__):
				self.assertIsNone(line.StartMarker)
				self.assertIsNone(line.EndMarker)

	def test_Parameters(self) -> None:
		for line in _Lines(stroke=LINE, startMarker=HOLLOW, endMarker=FILLED):
			with self.subTest(line=line.__class__.__name__):
				self.assertIs(HOLLOW, line.StartMarker)
				self.assertIs(FILLED, line.EndMarker)

	def test_FromAngles(self) -> None:
		arc = EllipticalArcSegment2D.FromAngles(
			Point2D(0, 0), 20, 10, Angle.FromDegrees(0), Angle.FromDegrees(90),
			stroke=LINE, startMarker=HOLLOW, endMarker=FILLED
		)

		self.assertIs(HOLLOW, arc.StartMarker)
		self.assertIs(FILLED, arc.EndMarker)

	def test_Setter(self) -> None:
		for line in _Lines(stroke=LINE):
			with self.subTest(line=line.__class__.__name__):
				line.StartMarker = FILLED
				line.EndMarker =   HOLLOW
				self.assertIs(FILLED, line.StartMarker)
				self.assertIs(HOLLOW, line.EndMarker)

				line.StartMarker = None
				line.EndMarker =   None
				self.assertIsNone(line.StartMarker)
				self.assertIsNone(line.EndMarker)

	def test_TypeError(self) -> None:
		for name in ("startMarker", "endMarker"):
			with self.subTest(name=name):
				start = Point2D(0, 0)
				end =   Point2D(40, 0)
				with self.assertRaises(TypeError) as context:
					_ = LineSegment2D(start, end, copyPoints=False, stroke=LINE, **{name: "arrow"})

				self.assertEqual(f"Parameter '{name}' is not of type 'Marker'.", str(context.exception))
				self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
				self.assertIsNone(start.Parent)
				self.assertIsNone(end.Parent)

	def test_Setter_TypeError(self) -> None:
		line = LineSegment2D(Point2D(0, 0), Point2D(40, 0))

		with self.assertRaises(TypeError) as context:
			line.StartMarker = "arrow"

		self.assertEqual("Parameter 'startMarker' is not of type 'Marker'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			line.EndMarker = "arrow"

		self.assertEqual("Parameter 'endMarker' is not of type 'Marker'.", str(context.exception))

	def test_Closed(self) -> None:
		points = (Point2D(0, 0), Point2D(40, 0), Point2D(40, 30))
		for name in ("startMarker", "endMarker"):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = Polyline(points, closed=True, **{name: FILLED})

				self.assertEqual(f"Parameter '{name}' is given, while the line is closed.", str(context.exception))
				self.assertListEqual(["A closed line has no ends."], context.exception.__notes__)

	def test_Closed_Setter(self) -> None:
		line = Path(Polyline((Point2D(0, 0), Point2D(40, 0), Point2D(40, 30)), closed=True).Outline.Segments, closed=True)

		with self.assertRaises(ValueError) as context:
			line.StartMarker = FILLED

		self.assertEqual("Parameter 'startMarker' is given, while the line is closed.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			line.EndMarker = FILLED

		self.assertEqual("Parameter 'endMarker' is given, while the line is closed.", str(context.exception))

	def test_Copy(self) -> None:
		for line in _Lines(stroke=LINE, startMarker=HOLLOW, endMarker=FILLED):
			for copied in (line.Copy(), copy(line), deepcopy(line)):
				with self.subTest(line=line.__class__.__name__):
					self.assertIs(HOLLOW, copied.StartMarker)
					self.assertIs(FILLED, copied.EndMarker)

	def test_Geometry(self) -> None:
		"""A marker doesn't change the line's end points, length and bounding box."""
		for plain, line in zip(_Lines(stroke=LINE), _Lines(stroke=LINE, startMarker=FILLED, endMarker=FILLED)):
			with self.subTest(line=line.__class__.__name__):
				self.assertEqual(plain.Length, line.Length)
				self.assertEqual(plain.BoundingBox, line.BoundingBox)


class DrawnParts(Testcase):
	def _AssertPoints(self, expected: tuple[tuple[float, float], ...], points: tuple[Point2D, ...]) -> None:
		self.assertEqual(len(expected), len(points))
		for (x, y), point in zip(expected, points):
			self.assertAlmostEqual(x, point.X)
			self.assertAlmostEqual(y, point.Y)

	def test_End(self) -> None:
		line, (arrow, ) = LineSegment2D(Point2D(0, 0), Point2D(40, 0), stroke=LINE, endMarker=FILLED)._DrawnParts()

		self.assertIsInstance(arrow, Polygon)
		self._AssertPoints(((0, 0), (32 - TIP, 0)), line.Points)
		self._AssertPoints(((40 - TIP, 0), (32 - TIP, 3), (32 - TIP, -3)), arrow.Points)
		self.assertIs(LINE, line.Stroke)
		self.assertIs(LINE, arrow.Stroke)
		self.assertEqual(Fill(BLACK), arrow.Fill)

	def test_Start(self) -> None:
		line, (arrow, ) = LineSegment2D(Point2D(0, 0), Point2D(0, 40), stroke=LINE, startMarker=HOLLOW)._DrawnParts()

		self._AssertPoints(((0, 8 + TIP), (0, 40)), line.Points)
		self._AssertPoints(((0, TIP), (3, 8 + TIP), (-3, 8 + TIP)), arrow.Points)
		self.assertIsNone(arrow.Fill)

	def test_Diagonal(self) -> None:
		marker = ArrowMarker(20, 30)
		stroke = Stroke(6, BLACK)

		line, (arrow, ) = LineSegment2D(Point2D(0, 0), Point2D(30, 40), stroke=stroke, endMarker=marker)._DrawnParts()

		self._AssertPoints(((0, 0), (15, 20)), line.Points)
		self._AssertPoints(((27, 36), (3, 29), (27, 11)), arrow.Points)

	def test_Tip(self) -> None:
		"""The drawn tip is at the line's end point for every width of the stroke, also if the renderer cuts it off."""
		for length, width in ((8, 6), (4, 12), (30, 7), (31, 6), (60, 3)):
			for strokeWidth in (0.5, 1, 3):
				with self.subTest(length=length, width=width, strokeWidth=strokeWidth):
					_, (arrow, ) = LineSegment2D(
						Point2D(0, 0), Point2D(100, 0), stroke=Stroke(strokeWidth, BLACK), endMarker=ArrowMarker(length, width)
					)._DrawnParts()
					tip, left, right = arrow.Points

					sine = width / 2 / hypot(length, width / 2)
					if 1 / sine <= 10:
						drawn = tip.X + strokeWidth / 2 / sine
					else:
						drawn = tip.X + strokeWidth / 2 * sine

					self.assertAlmostEqual(100, drawn)
					self.assertAlmostEqual(length, tip.X - left.X)
					self.assertAlmostEqual(width, abs(left.Y - right.Y))

	def test_OpenArrow(self) -> None:
		"""The line runs to the tip."""
		line, (arrow, ) = LineSegment2D(
			Point2D(0, 0), Point2D(40, 0), stroke=LINE, endMarker=OpenArrowMarker()
		)._DrawnParts()

		self._AssertPoints(((0, 0), (40 - TIP, 0)), line.Points)
		self._AssertPoints(((32 - TIP, 3), (40 - TIP, 0), (32 - TIP, -3)), arrow.Points)
		self.assertFalse(arrow.IsClosed)

	def test_Diamond(self) -> None:
		tip = hypot(6, 3) / 6
		for marker, fill in (
			(DiamondMarker(),             Fill(BLACK)),
			(DiamondMarker(filled=False), None)
		):
			with self.subTest(marker=marker):
				line, (diamond, ) = LineSegment2D(Point2D(0, 0), Point2D(40, 0), stroke=LINE, endMarker=marker)._DrawnParts()

				self._AssertPoints(((0, 0), (28 - tip, 0)), line.Points)
				self._AssertPoints(((40 - tip, 0), (34 - tip, 3), (28 - tip, 0), (34 - tip, -3)), diamond.Points)
				self.assertTrue(diamond.Fill is None if fill is None else diamond.Fill == fill)

	def test_Rectangle(self) -> None:
		"""The outline of the front side is at the line's end point."""
		line, (rectangle, ) = LineSegment2D(
			Point2D(0, 0), Point2D(40, 0), stroke=LINE, endMarker=RectangleMarker(6, 8)
		)._DrawnParts()

		self._AssertPoints(((0, 0), (33.5, 0)), line.Points)
		self._AssertPoints(((39.5, 4), (33.5, 4), (33.5, -4), (39.5, -4)), rectangle.Points)

	def test_Circle(self) -> None:
		"""The outline touches the line's end point."""
		for marker, fill in (
			(CircleMarker(),             Fill(BLACK)),
			(CircleMarker(filled=False), None)
		):
			with self.subTest(marker=marker):
				line, (circle, ) = LineSegment2D(Point2D(0, 0), Point2D(0, 40), stroke=LINE, startMarker=marker)._DrawnParts()

				self._AssertPoints(((0, 6.5), (0, 40)), line.Points)
				self._AssertPoints(((0, 3.5), ), (circle.Center, ))
				self.assertEqual(3, circle.Radius)
				self.assertTrue(circle.Fill is None if fill is None else circle.Fill == fill)

	def test_Bar(self) -> None:
		"""The bar's outer side is at the line's end point."""
		marker =          BarMarker()
		line, (bar, end) = LineSegment2D(
			Point2D(20, 0), Point2D(40, 0), stroke=Stroke(2, BLACK), startMarker=marker, endMarker=marker
		)._DrawnParts()

		self._AssertPoints(((21, 0), (39, 0)), line.Points)
		self._AssertPoints(((21, -4), (21, 4)), (bar.Start, bar.End))
		self._AssertPoints(((39, 4), (39, -4)), (end.Start, end.End))

	def test_Bar_Arc(self) -> None:
		"""The bar is at a right angle to the arc."""
		center =     Point2D(20, 20)
		_, (bar, ) = ArcSegment2D(
			Point2D(20, 0), Point2D(40, 20), center=center, direction=SweepDirection.Counterclockwise,
			stroke=LINE, startMarker=BarMarker()
		)._DrawnParts()

		self.assertAlmostEqual(8, abs(
			hypot(bar.Start.X - center.X, bar.Start.Y - center.Y) - hypot(bar.End.X - center.X, bar.End.Y - center.Y)
		), 2)

	def test_Cross(self) -> None:
		"""The line runs through the cross to its end point."""
		line, (first, second) = LineSegment2D(
			Point2D(0, 0), Point2D(40, 0), stroke=LINE, endMarker=CrossMarker()
		)._DrawnParts()

		self._AssertPoints(((0, 0), (40, 0)), line.Points)
		self._AssertPoints(((34, 3), (40, -3), (34, -3), (40, 3)), (first.Start, first.End, second.Start, second.End))

	def test_Shape_SameMarker(self) -> None:
		"""One marker at both ends points out of the line at each of them."""
		marker =              ShapeMarker(Circle(Point2D(5, 0), 1, fill=Fill(BLACK)))
		_, (atStart, atEnd) = LineSegment2D(
			Point2D(0, 0), Point2D(40, 0), stroke=LINE, startMarker=marker, endMarker=marker
		)._DrawnParts()

		self._AssertPoints(((-5, 0), (45, 0)), (atStart.Center, atEnd.Center))

	def test_Dashed(self) -> None:
		"""The line stays dashed, the marker's outline is solid."""
		stroke =          Stroke(2, BLACK, LineStyle.Dashed)
		line, (arrow, ) = LineSegment2D(Point2D(0, 0), Point2D(40, 0), stroke=stroke, endMarker=FILLED)._DrawnParts()

		self.assertIs(stroke, line.Stroke)
		self.assertEqual(Stroke(2, BLACK), arrow.Stroke)

	def test_Style_Line(self) -> None:
		"""Without a style of its own, a marker takes the line's width and color."""
		stroke =     Stroke(2, RED)
		_, (arrow, ) = LineSegment2D(Point2D(0, 0), Point2D(40, 0), stroke=stroke, endMarker=FILLED)._DrawnParts()

		self.assertEqual(stroke, arrow.Stroke)
		self.assertEqual(Fill(RED), arrow.Fill)

	def test_Style_Stroke(self) -> None:
		"""A marker's own stroke replaces the outline, also its line style; the drawn tip stays at the end point."""
		stroke = Stroke(2, RED, LineStyle.Dashed)
		marker = ArrowMarker(stroke=stroke)

		line, (arrow, ) = LineSegment2D(Point2D(0, 0), Point2D(40, 0), stroke=LINE, endMarker=marker)._DrawnParts()

		self.assertIs(LINE, line.Stroke)
		self.assertIs(stroke, arrow.Stroke)
		self.assertEqual(Fill(BLACK), arrow.Fill)
		self.assertAlmostEqual(40 - 2 * TIP, arrow.Points[0].X)
		self.assertAlmostEqual(32 - 2 * TIP, line.Points[-1].X)

	def test_Style_Fill(self) -> None:
		"""A marker's own fill replaces the area only."""
		fill =   Fill(RED)
		marker = ArrowMarker(fill=fill)

		_, (arrow, ) = LineSegment2D(Point2D(0, 0), Point2D(40, 0), stroke=LINE, endMarker=marker)._DrawnParts()

		self.assertIs(fill, arrow.Fill)
		self.assertIs(LINE, arrow.Stroke)

	def test_Curve(self) -> None:
		"""On a curve, the marker's rear is at the end of the drawn line, and the line is shorter by the marker's length."""
		for line in _Lines(stroke=LINE, startMarker=FILLED, endMarker=FILLED):
			with self.subTest(line=line.__class__.__name__):
				drawn, (startArrow, endArrow) = line._DrawnParts()

				self.assertAlmostEqual(line.Length - 16 - 2 * TIP, drawn.Length, 6)
				for arrow, end, x in ((startArrow, drawn.Points[0], 0), (endArrow, drawn.Points[-1], 40)):
					tip, left, right = arrow.Points
					self.assertAlmostEqual(hypot(end.X - x, end.Y) * TIP / (8 + TIP), hypot(tip.X - x, tip.Y))
					self.assertAlmostEqual(end.X, (left.X + right.X) / 2)
					self.assertAlmostEqual(end.Y, (left.Y + right.Y) / 2)
					self.assertAlmostEqual(6, hypot(left.X - right.X, left.Y - right.Y))

	def test_ShortSegment(self) -> None:
		"""A marker is at most as long as the segment it's on."""
		points =          (Point2D(0, 0), Point2D(40, 0), Point2D(40, 5))
		line, (arrow, ) = Polyline(points, stroke=LINE, endMarker=FILLED)._DrawnParts()

		self._AssertPoints(((0, 0), (40, 0)), line.Points)
		tip = 5 - 5 * TIP / (8 + TIP)
		self._AssertPoints(((40, tip), (37, 0), (43, 0)), arrow.Points)

	def test_SharedSegment(self) -> None:
		"""Two markers longer than their segment share its length in the ratio of their lengths."""
		line, (start, end) = LineSegment2D(
			Point2D(0, 0), Point2D(12, 0), stroke=LINE, startMarker=ArrowMarker(16, 12), endMarker=ArrowMarker(8, 6)
		)._DrawnParts()

		startLength = 16 + TIP
		middle =      12 * startLength / (startLength + 8 + TIP)
		self.assertIsNone(line)
		self._AssertPoints(((middle * TIP / startLength, 0), (middle, -6), (middle, 6)), start.Points)
		self._AssertPoints(((12 - (12 - middle) * TIP / (8 + TIP), 0), (middle, 3), (middle, -3)), end.Points)

	def test_SegmentWithoutLength(self) -> None:
		"""The marker is on the last segment having a length."""
		for y in (0, 1e-14):
			with self.subTest(y=y):
				points =          (Point2D(0, 0), Point2D(40, 0), Point2D(40, y))
				line, (arrow, ) = Polyline(points, stroke=LINE, endMarker=FILLED)._DrawnParts()

				self._AssertPoints(((0, 0), (32 - TIP, 0)), line.Points)
				self._AssertPoints(((40 - TIP, 0), (32 - TIP, 3), (32 - TIP, -3)), arrow.Points)

	def test_ClosedCurve(self) -> None:
		"""A marker covering a curve, which ends at its start point, points along the curve's tangent."""
		start = Point2D(0, 0)
		curve = CubicBezierSegment2D(start, Point2D(3, 3), Point2D(-3, 3), start, stroke=LINE, endMarker=FILLED)
		line, (arrow, ) = curve._DrawnParts()

		self.assertIsNone(line)
		self.assertAlmostEqual(curve.Length * TIP / (8 + TIP), hypot(arrow.Points[0].X, arrow.Points[0].Y))
		self.assertGreater(arrow.Points[1].Y, 0)
		self.assertGreater(arrow.Points[2].Y, 0)

	def test_NoLength(self) -> None:
		line = LineSegment2D(Point2D(5, 5), Point2D(5, 5), stroke=LINE, endMarker=FILLED)

		self.assertTupleEqual((None, ()), line._DrawnParts())

	def test_Changes(self) -> None:
		"""The markers follow a line, which is moved, rotated and mirrored."""
		line = LineSegment2D(Point2D(0, 0), Point2D(40, 0), stroke=LINE, endMarker=FILLED)

		line.Move(Offset2D(10, 5))
		_, (arrow, ) = line._DrawnParts()
		self._AssertPoints(((50 - TIP, 5), (42 - TIP, 8), (42 - TIP, 2)), arrow.Points)

		line.Rotate(90, Point2D(10, 5))
		_, (arrow, ) = line._DrawnParts()
		self._AssertPoints(((10, 45 - TIP), (7, 37 - TIP), (13, 37 - TIP)), arrow.Points)

		line.MirrorAt(Line2D(Vector2D(0, 1), 0))
		_, (arrow, ) = line._DrawnParts()
		self._AssertPoints(((10, TIP - 45), (13, TIP - 37), (7, TIP - 37)), arrow.Points)


class Parts(Testcase):
	def test_Part(self) -> None:
		"""A part of a segment starts and ends on the segment and has the distance's length."""
		start = Point2D(0, 0)
		end =   Point2D(40, 0)
		for segment in (
			GeometricLineSegment2D(start, end),
			GeometricArcSegment2D(start, end, height=30),
			GeometricArcSegment2D(start, end, center=Point2D(20, 10), direction=SweepDirection.Clockwise),
			GeometricEllipticalArcSegment2D(start, end, Point2D(20, 0), 20, 8, direction=SweepDirection.Clockwise),
			GeometricQuadraticBezierSegment2D(start, Point2D(10, 30), end),
			GeometricCubicBezierSegment2D(start, Point2D(0, 40), Point2D(20, -30), end)
		):
			with self.subTest(segment=str(segment)):
				length = segment.Length
				part =   segment._Part(length / 4, length / 2, length)

				self.assertIs(segment.__class__, part.__class__)
				self.assertIsNone(part.Parent)
				self.assertAlmostEqual(length / 4, part.Length, 6)
				for distance, partDistance in ((length / 4, 0), (3 * length / 8, length / 8), (length / 2, length / 4)):
					point, direction =         segment._PointAndDirectionAt(distance, length)
					partPoint, partDirection = part._PointAndDirectionAt(partDistance, part.Length)
					self.assertAlmostEqual(point.X, partPoint.X, 6)
					self.assertAlmostEqual(point.Y, partPoint.Y, 6)
					self.assertAlmostEqual(direction.XOffset, partDirection.XOffset, 6)
					self.assertAlmostEqual(direction.YOffset, partDirection.YOffset, 6)

				whole = segment._Part(0, length, length)
				self.assertTupleEqual((0, 0), whole.Start.ToTuple())
				self.assertTupleEqual((40, 0), whole.End.ToTuple())


class BoundingBoxes(Testcase):
	def test_LineSegment(self) -> None:
		line = LineSegment2D(Point2D(0, 0), Point2D(40, 0), stroke=LINE, endMarker=ArrowMarker(8, 10))

		self.assertTupleEqual((-0.5, -5.5, 40.5, 5.5), line.DecoratedBoundingBox.ToTuple())

	def test_Polyline(self) -> None:
		line = Polyline((Point2D(0, 0), Point2D(40, 0)), stroke=LINE, endMarker=ArrowMarker(8, 10))

		self.assertTupleEqual((-0.5, -5.5, 40.5, 5.5), line.DecoratedBoundingBox.ToTuple())

	def test_NoStroke(self) -> None:
		"""Without a stroke, no marker is drawn."""
		line = Polyline((Point2D(0, 0), Point2D(40, 0)), endMarker=ArrowMarker(8, 10))

		self.assertTupleEqual((0, 0, 40, 0), line.DecoratedBoundingBox.ToTuple())

	def test_Rotated(self) -> None:
		for lineClass in (LineSegment2D, None):
			with self.subTest(lineClass=lineClass):
				group = Group2D(Offset2D(100, 0), rotation=90)
				if lineClass is None:
					line = Polyline((Point2D(0, 0), Point2D(40, 0)), stroke=LINE, endMarker=ArrowMarker(8, 10), parent=group)
				else:
					line = lineClass(Point2D(0, 0), Point2D(40, 0), stroke=LINE, endMarker=ArrowMarker(8, 10), parent=group)

				box = line.AbsoluteDecoratedBoundingBox
				self.assertAlmostEqual(94.5, box.MinX)
				self.assertAlmostEqual(-0.5, box.MinY)
				self.assertAlmostEqual(105.5, box.MaxX)
				self.assertAlmostEqual(40.5, box.MaxY)


class Rendering(Testcase):
	def test_SVG(self) -> None:
		canvas =     Canvas2D(YAxisDirection.Down)
		LineSegment2D(Point2D(0, 0), Point2D(40, 0), stroke=LINE, endMarker=HOLLOW, parent=canvas)
		line, head = fromstring(SVGRenderer(canvas).Render())

		self.assertEqual("M 0,0 L 30.576,0", line.get("d"))
		self.assertEqual("38.576,0 30.576,3 30.576,-3", head.get("points"))
		self.assertEqual("none", head.get("fill"))

	def test_SVG_NoStroke(self) -> None:
		line = LineSegment2D(Point2D(0, 0), Point2D(40, 0), endMarker=HOLLOW)
		root = fromstring(SVGRenderer(line, margin=1).Render())

		self.assertListEqual(["line"], [element.tag.rpartition("}")[2] for element in root[0]])

	def test_SVG_Covered(self) -> None:
		"""A line covered by its markers completely isn't drawn."""
		line = LineSegment2D(Point2D(0, 0), Point2D(8, 0), stroke=LINE, endMarker=FILLED)
		root = fromstring(SVGRenderer(line).Render())

		self.assertListEqual(["polygon"], [element.tag.rpartition("}")[2] for element in root[0]])

	def test_TikZ(self) -> None:
		canvas = Canvas2D(YAxisDirection.Up)
		Polyline((Point2D(0, 0), Point2D(40, 0)), stroke=LINE, startMarker=FILLED, parent=canvas)
		lines =  TikZRenderer(canvas).Render().splitlines()

		self.assertTrue(lines[2].endswith("(9.424,0) -- (40,0);"))
		self.assertTrue(lines[3].endswith("(1.424,0) -- (9.424,-3) -- (9.424,3) -- cycle;"))

	def test_Matplotlib(self) -> None:
		"""The markers are drawn in the frame of the line."""
		canvas = Canvas2D()
		group =  Group2D(Offset2D(100, 50), rotation=90, parent=canvas)
		line =   LineSegment2D(Point2D(0, 0), Point2D(40, 0), stroke=LINE, endMarker=FILLED, parent=group)
		path, head = MatplotlibRenderer(canvas)._RenderElement(line)

		self.assertAlmostEqual(100, path.get_path().vertices[-1][0])
		self.assertAlmostEqual(82 - TIP, path.get_path().vertices[-1][1])
		self.assertAlmostEqual(100, head.get_xy()[0][0])
		self.assertAlmostEqual(90 - TIP, head.get_xy()[0][1])
