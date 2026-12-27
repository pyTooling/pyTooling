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
# Copyright 2025-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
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
Unit tests for :mod:`pyTooling.Cartesian2D.Shapes` - polygon, polyline, triangles, trapezium, rectangle, square, circle,
ellipse and path.
"""
from copy                         import copy, deepcopy
from math                         import asin, asinh, cos, degrees, isclose, pi, radians, sin, sqrt, tan
from typing                       import ClassVar

from pyTooling.Cartesian2D        import Angle, Point2D, Origin2D, DerivedPoint2D, Vector2D, Offset2D, Size2D, \
                                         BoundingBox2D, Segment2D, LineSegment2D, ArcSegment2D, \
                                         EllipticalArcSegment2D, QuadraticBezierSegment2D, CubicBezierSegment2D, \
                                         Alignment2D, SweepDirection, Line2D, VerticalLine2D, HorizontalLine2D, \
                                         AlreadyOwnedError, DuplicatePointError, NotEnoughCornersError, NotOwnedError, \
                                         NotInSameFrameError, CrossingEdgesError, Cartesian2DError, ArcCorner, \
                                         BezierCorner, ChamferCorner
from pyTooling.Cartesian2D.Shapes import Shape, Geometry2D, EllipticalGeometry2D, Polygon, Polyline, Triangle, \
                                         RightTriangle, IsoscelesTriangle, EquilateralTriangle, Trapezium, \
                                         Parallelogram, Rectangle, Square, Rhombus, Kite, RegularPolygon, \
                                         EquilateralMixin, RegularPolygonMixin, Circle, Ellipse, ArcAnglesMixin, \
                                         CircularArcGeometry2D, CircularSector, CircularSegment, Annulus, \
                                         AnnularSector, EllipticalArcGeometry2D, EllipticalSector, EllipticalSegment, \
                                         Path, CorneredPolygon
from pyTooling.Cartesian2D.Groups import Group2D, Canvas2D, YAxisDirection
from pyTooling.Exceptions         import DataInconsistencyError, InvalidOperationError
from pyTooling.MetaClasses        import ExtendedType, AbstractClassError, UnfulfilledExpectationError
from pyTooling.Testing            import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Instantiation(Testcase):
	def test_Shape(self) -> None:
		with self.assertRaises(AbstractClassError) as context:
			_ = Shape()

		self.assertEqual(
			"Class 'Shape' is abstract. The following methods: 'BoundingBox', '_Move', '_MirrorX', "
			"'_MirrorY', '_MirrorAt', 'ReferencePoint', 'Outline' need to be overridden in a derived class.",
			str(context.exception)
		)

	def test_Geometry2D(self) -> None:
		with self.assertRaises(AbstractClassError) as context:
			_ = Geometry2D()

		self.assertEqual(
			"Class 'Geometry2D' is abstract. The following methods: 'BoundingBox', '_Move', '_MirrorX', '_MirrorY', "
			"'_MirrorAt', 'ReferencePoint', 'Outline', 'Area', 'Perimeter' need to be overridden in a derived class.",
			str(context.exception)
		)

	def test_EllipticalGeometry2D(self) -> None:
		with self.assertRaises(AbstractClassError) as context:
			_ = EllipticalGeometry2D(Point2D(1, 2))

		self.assertEqual(
			"Class 'EllipticalGeometry2D' is abstract. The following methods: 'BoundingBox', 'Outline', 'Area', "
			"'Perimeter' need to be overridden in a derived class.",
			str(context.exception)
		)

	def test_Hierarchy(self) -> None:
		"""Closed shapes are geometries; a path is a shape only."""
		self.assertTrue(issubclass(Geometry2D, Shape))
		for geometry in (Polygon, Trapezium, Rectangle, Square, Circle, Ellipse):
			with self.subTest(geometry=geometry):
				self.assertTrue(issubclass(geometry, Geometry2D))

		self.assertTrue(issubclass(Trapezium, Polygon))
		self.assertIsInstance(Square(Point2D(1, 1), Point2D(3, 1), Point2D(3, 3), Point2D(1, 3)), Polygon)
		self.assertFalse(issubclass(Path, Geometry2D))
		self.assertTrue(issubclass(Path, Shape))
		self.assertTrue(issubclass(Polyline, Path))
		self.assertFalse(issubclass(Polyline, Geometry2D))
		self.assertIsInstance(Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3))), Geometry2D)
		self.assertIsInstance(Circle(Point2D(1, 2), 3), Geometry2D)
		self.assertIsInstance(Ellipse(Point2D(1, 2), 3, 2), Geometry2D)
		self.assertFalse(issubclass(Circle, Ellipse))

	def test_Hierarchy_Elliptical(self) -> None:
		"""A circle and an ellipse share their base-class, but neither is the other."""
		self.assertTrue(issubclass(EllipticalGeometry2D, Geometry2D))
		self.assertTrue(issubclass(Circle, EllipticalGeometry2D))
		self.assertTrue(issubclass(Ellipse, EllipticalGeometry2D))
		self.assertIsInstance(Circle(Point2D(1, 2), 3), EllipticalGeometry2D)
		self.assertIsInstance(Ellipse(Point2D(1, 2), 3, 2), EllipticalGeometry2D)
		self.assertNotIsInstance(Circle(Point2D(1, 2), 3), Ellipse)
		self.assertNotIsInstance(Ellipse(Point2D(1, 2), 3, 3), Circle)
		self.assertFalse(issubclass(Ellipse, Circle))
		self.assertFalse(issubclass(Polygon, EllipticalGeometry2D))
		self.assertFalse(hasattr(Circle, "FirstRadius"))
		self.assertFalse(hasattr(Circle, "SecondRadius"))
		self.assertFalse(hasattr(Ellipse, "Radius"))

	def test_Polygon(self) -> None:
		point0 = Point2D(0, 0)
		point1 = Point2D(4, 0)
		point2 = Point2D(2, 3)

		polygon = Polygon((point0, point1, point2))

		self.assertIsInstance(polygon, Shape)
		self.assertEqual(3, len(polygon.Points))
		self.assertEqual(3, len(polygon.Segments))

	def test_Polygon_Pentagon(self) -> None:
		points = [Point2D(0, 0), Point2D(4, 0), Point2D(5, 3), Point2D(2, 5), Point2D(-1, 3)]

		polygon = Polygon(points)

		self.assertEqual(5, len(polygon.Points))
		self.assertEqual(5, len(polygon.Segments))

	def test_Polygon_Generator(self) -> None:
		"""The corners are consumed from any iterable, also from a generator."""
		polygon = Polygon(Point2D(x, y) for x, y in ((0, 0), (4, 0), (2, 3)))

		self.assertTupleEqual(((0, 0), (4, 0), (2, 3)), tuple(point.ToTuple() for point in polygon.Points))

	def test_Polygon_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Polygon(None)

		self.assertEqual("Parameter 'points' is None.", str(context.exception))

	def test_Polygon_Origin(self) -> None:
		for copyPoints in (True, False):
			with self.subTest(copyPoints=copyPoints):
				with self.assertRaises(InvalidOperationError):
					_ = Polygon((Origin2D(), Point2D(4, 0), Point2D(0, 4)), copyPoints=copyPoints)

	def test_Circle_Origin(self) -> None:
		for copyPoints in (True, False):
			with self.subTest(copyPoints=copyPoints):
				with self.assertRaises(InvalidOperationError):
					_ = Circle(Origin2D(), 5, copyPoints=copyPoints)

	def test_Polygon_Element(self) -> None:
		"""An element iterates its key-value-pairs, so it isn't an iterable of elements."""
		with self.assertRaises(TypeError) as context:
			_ = Polygon(LineSegment2D(Point2D(0, 0), Point2D(1, 1)))

		self.assertEqual("Parameter 'points' is a single element, not an iterable of elements.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.LineSegment2D'."], context.exception.__notes__)

	def test_Polygon_int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Polygon(3)

		self.assertEqual("Parameter 'points' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Polygon_NoneElement(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Polygon((Point2D(0, 0), None, Point2D(2, 3)))

		self.assertEqual("An element of parameter 'points' is None.", str(context.exception))

	def test_Polygon_strElement(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Polygon((Point2D(0, 0), "4, 0", Point2D(2, 3)))

		self.assertEqual("An element of parameter 'points' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Polygon_TwoPoints(self) -> None:
		with self.assertRaises(NotEnoughCornersError) as context:
			_ = Polygon((Point2D(0, 0), Point2D(4, 0)))

		self.assertEqual("Polygon has fewer than 3 corners.", str(context.exception))
		self.assertListEqual(["Got 2 points."], context.exception.__notes__)
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual("Parameter 'points' has fewer than 3 points.", str(context.exception.__cause__))

	def test_Polygon_copyPointsNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), copyPoints=None)

		self.assertEqual("Parameter 'copyPoints' is None.", str(context.exception))

	def test_Polygon_copyPointsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), copyPoints=1)

		self.assertEqual("Parameter 'copyPoints' is not of type 'bool'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Polyline(self) -> None:
		point0 = Point2D(0, 0)
		point1 = Point2D(4, 0)
		point2 = Point2D(2, 3)

		polyline = Polyline((point0, point1, point2))

		self.assertIsInstance(polyline, Shape)
		self.assertEqual(3, len(polyline.Points))
		self.assertEqual(2, len(polyline.Segments))

	def test_Polyline_TwoPoints(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0)))

		self.assertEqual(2, len(polyline.Points))
		self.assertEqual(1, len(polyline.Segments))

	def test_Polyline_Generator(self) -> None:
		"""The points are consumed from any iterable, also from a generator."""
		polyline = Polyline(Point2D(x, y) for x, y in ((0, 0), (4, 0), (2, 3)))

		self.assertTupleEqual(((0, 0), (4, 0), (2, 3)), tuple(point.ToTuple() for point in polyline.Points))

	def test_Polyline_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Polyline(None)

		self.assertEqual("Parameter 'points' is None.", str(context.exception))

	def test_Polyline_int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Polyline(2)

		self.assertEqual("Parameter 'points' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Polyline_NoneElement(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Polyline((Point2D(0, 0), None))

		self.assertEqual("An element of parameter 'points' is None.", str(context.exception))

	def test_Polyline_strElement(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Polyline((Point2D(0, 0), "4, 0"))

		self.assertEqual("An element of parameter 'points' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Polyline_OnePoint(self) -> None:
		with self.assertRaises(NotEnoughCornersError) as context:
			_ = Polyline((Point2D(0, 0), ))

		self.assertEqual("Polyline has fewer than 2 points.", str(context.exception))
		self.assertListEqual(["Got 1 points."], context.exception.__notes__)
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual("Parameter 'points' has fewer than 2 points.", str(context.exception.__cause__))

	def test_Polyline_Empty(self) -> None:
		with self.assertRaises(NotEnoughCornersError) as context:
			_ = Polyline(())

		self.assertEqual("Polyline has fewer than 2 points.", str(context.exception))
		self.assertListEqual(["Got 0 points."], context.exception.__notes__)

	def test_Polyline_copyPointsNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Polyline((Point2D(0, 0), Point2D(4, 0)), copyPoints=None)

		self.assertEqual("Parameter 'copyPoints' is None.", str(context.exception))

	def test_Polyline_copyPointsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Polyline((Point2D(0, 0), Point2D(4, 0)), copyPoints=1)

		self.assertEqual("Parameter 'copyPoints' is not of type 'bool'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Trapezium(self) -> None:
		point00 = Point2D(1, 1)
		point01 = Point2D(3, 1)
		point11 = Point2D(3, 3)
		point10 = Point2D(1, 3)

		trapezium = Trapezium(point00, point01, point11, point10)

		self.assertIsInstance(trapezium, Shape)
		self.assertEqual(4, len(trapezium.Points))
		self.assertEqual(4, len(trapezium.Segments))

	def test_Trapezium_str1(self) -> None:
		point01 = Point2D(3, 1)
		point11 = Point2D(3, 3)
		point10 = Point2D(1, 3)

		with self.assertRaises(TypeError) as context:
			_ = Trapezium("1, 1", point01, point11, point10)

		self.assertEqual("An element of parameter 'points' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Trapezium_str2(self) -> None:
		point00 = Point2D(1, 1)
		point11 = Point2D(3, 3)
		point10 = Point2D(1, 3)

		with self.assertRaises(TypeError) as context:
			_ = Trapezium(point00, "3, 1", point11, point10)

		self.assertEqual("An element of parameter 'points' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Trapezium_str3(self) -> None:
		point00 = Point2D(1, 1)
		point01 = Point2D(3, 1)
		point10 = Point2D(1, 3)

		with self.assertRaises(TypeError) as context:
			_ = Trapezium(point00, point01, "3, 3", point10)

		self.assertEqual("An element of parameter 'points' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Trapezium_str4(self) -> None:
		point00 = Point2D(1, 1)
		point01 = Point2D(3, 1)
		point11 = Point2D(3, 3)

		with self.assertRaises(TypeError) as context:
			_ = Trapezium(point00, point01, point11, "1, 3")

		self.assertEqual("An element of parameter 'points' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Trapezium_None1(self) -> None:
		point01 = Point2D(1, 1)
		point11 = Point2D(2, 2)
		point10 = Point2D(3, 3)

		with self.assertRaises(ValueError) as context:
			_ = Trapezium(None, point01, point11, point10)

		self.assertEqual("An element of parameter 'points' is None.", str(context.exception))

	def test_Trapezium_None2(self) -> None:
		point00 = Point2D(0, 0)
		point11 = Point2D(2, 2)
		point10 = Point2D(3, 3)

		with self.assertRaises(ValueError) as context:
			_ = Trapezium(point00, None, point11, point10)

		self.assertEqual("An element of parameter 'points' is None.", str(context.exception))

	def test_Trapezium_None3(self) -> None:
		point00 = Point2D(0, 0)
		point01 = Point2D(1, 1)
		point10 = Point2D(3, 3)

		with self.assertRaises(ValueError) as context:
			_ = Trapezium(point00, point01, None, point10)

		self.assertEqual("An element of parameter 'points' is None.", str(context.exception))

	def test_Trapezium_None4(self) -> None:
		point00 = Point2D(0, 0)
		point01 = Point2D(1, 1)
		point11 = Point2D(2, 2)

		with self.assertRaises(ValueError) as context:
			_ = Trapezium(point00, point01, point11, None)

		self.assertEqual("An element of parameter 'points' is None.", str(context.exception))

	def test_Rectangle(self) -> None:
		"""A rectangle rotated against the axes: edges 4/2 and -1/2 are perpendicular."""
		point00 = Point2D(0, 0)
		point01 = Point2D(4, 2)
		point11 = Point2D(3, 4)
		point10 = Point2D(-1, 2)

		rectangle = Rectangle(point00, point01, point11, point10)

		self.assertIsInstance(rectangle, Trapezium)
		self.assertTupleEqual(
			((0, 0), (4, 2), (3, 4), (-1, 2)),
			tuple(point.ToTuple() for point in rectangle.Points)
		)

	def test_Rectangle_AxisAligned(self) -> None:
		"""Two edges are parallel to the y-axis."""
		point00 = Point2D(0, 0)
		point01 = Point2D(4, 0)
		point11 = Point2D(4, 2)
		point10 = Point2D(0, 2)

		rectangle = Rectangle(point00, point01, point11, point10)

		self.assertEqual(4, len(rectangle.Segments))
		self.assertTupleEqual((4.0, 2.0, 4.0, 2.0), tuple(segment.Length for segment in rectangle.Segments))

	def test_Rectangle_OppositeEdges(self) -> None:
		point00 = Point2D(0, 0)
		point01 = Point2D(4, 0)
		point11 = Point2D(5, 3)
		point10 = Point2D(0, 3)

		with self.assertRaises(ValueError) as context:
			_ = Rectangle(point00, point01, point11, point10)

		self.assertEqual("Opposite line segments (edges) have different lengths.", str(context.exception))
		self.assertListEqual(["Got lengths 4.0 and 5.0."], context.exception.__notes__)

	def test_Rectangle_Float(self) -> None:
		"""A rectangle rotated by 3 degrees: the lengths of opposite edges differ in the last digit."""
		angle = radians(3)
		point00 = Point2D(0.0, 0.0)
		point01 = Point2D(4 * cos(angle), 4 * sin(angle))
		point11 = Point2D(4 * cos(angle) - 2 * sin(angle), 4 * sin(angle) + 2 * cos(angle))
		point10 = Point2D(-2 * sin(angle), 2 * cos(angle))

		rectangle = Rectangle(point00, point01, point11, point10)

		self.assertEqual(4, len(rectangle.Segments))
		for segment, length in zip(rectangle.Segments, (4.0, 2.0, 4.0, 2.0)):
			self.assertTrue(isclose(length, segment.Length))

	def test_Rectangle_Parallelogram(self) -> None:
		"""Opposite edges are parallel and equally long, but no angle is 90 degrees."""
		point00 = Point2D(0, 0)
		point01 = Point2D(4, 0)
		point11 = Point2D(5, 2)
		point10 = Point2D(1, 2)

		with self.assertRaises(ValueError) as context:
			_ = Rectangle(point00, point01, point11, point10)

		self.assertEqual("Inner angle of a rectangle is not 90°.", str(context.exception))
		self.assertListEqual(["Got 116.57° at corner (4, 0)."], context.exception.__notes__)

	def test_Rectangle_Crossed(self) -> None:
		"""Opposite edges are equally long and two opposite angles are 90 degrees, but the edges cross each other."""
		point00 = Point2D(0, 0)
		point01 = Point2D(4, 0)
		point11 = Point2D(4, 3)
		point10 = Point2D(2.88, -0.84)

		with self.assertRaises(CrossingEdgesError) as context:
			_ = Rectangle(point00, point01, point11, point10)

		self.assertEqual("Polygon has crossing edges.", str(context.exception))
		self.assertListEqual(["Got edges ((0, 0) → (4, 0)) and ((4, 3) → (2.88, -0.84))."], context.exception.__notes__)

	def test_Rectangle_SameCorners(self) -> None:
		"""Two pairs of consecutive corners are the same point: the edges between them touch each other."""
		point00 = Point2D(0, 0)
		point01 = Point2D(0, 0)
		point11 = Point2D(4, 2)
		point10 = Point2D(4, 2)

		with self.assertRaises(CrossingEdgesError) as context:
			_ = Rectangle(point00, point01, point11, point10)

		self.assertEqual("Polygon has crossing edges.", str(context.exception))
		self.assertListEqual(["Got edges ((0, 0) → (4, 2)) and ((4, 2) → (0, 0))."], context.exception.__notes__)

	def test_Rectangle_str(self) -> None:
		point00 = Point2D(0, 0)
		point01 = Point2D(4, 2)
		point11 = Point2D(3, 4)

		with self.assertRaises(TypeError) as context:
			_ = Rectangle(point00, point01, point11, "-1, 2")

		self.assertEqual("An element of parameter 'points' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Square(self) -> None:
		"""A square rotated by 45 degrees: all edges are sqrt(2) long."""
		point00 = Point2D(0, 0)
		point01 = Point2D(1, 1)
		point11 = Point2D(0, 2)
		point10 = Point2D(-1, 1)

		square = Square(point00, point01, point11, point10)

		self.assertIsInstance(square, Rectangle)
		self.assertTupleEqual(
			((0, 0), (1, 1), (0, 2), (-1, 1)),
			tuple(point.ToTuple() for point in square.Points)
		)

	def test_Square_AxisAligned(self) -> None:
		point00 = Point2D(1, 1)
		point01 = Point2D(3, 1)
		point11 = Point2D(3, 3)
		point10 = Point2D(1, 3)

		square = Square(point00, point01, point11, point10)

		self.assertEqual(4, len(square.Segments))
		self.assertTupleEqual((2.0, 2.0, 2.0, 2.0), tuple(segment.Length for segment in square.Segments))

	def test_Square_Rotated(self) -> None:
		"""A square rotated against the axes: all edges are sqrt(5) long, their x-differences are 2 and 1."""
		point00 = Point2D(0, 0)
		point01 = Point2D(2, 1)
		point11 = Point2D(1, 3)
		point10 = Point2D(-1, 2)

		square = Square(point00, point01, point11, point10)

		self.assertEqual(4, len(square.Segments))
		for segment in square.Segments:
			self.assertTrue(isclose(sqrt(5), segment.Length))

	def test_Square_Rectangle(self) -> None:
		point00 = Point2D(0, 0)
		point01 = Point2D(4, 2)
		point11 = Point2D(3, 4)
		point10 = Point2D(-1, 2)

		with self.assertRaises(ValueError) as context:
			_ = Square(point00, point01, point11, point10)

		self.assertEqual("Line segments (edges) of a square have different lengths.", str(context.exception))
		self.assertListEqual(
			[f"Got lengths {sqrt(20)}, {sqrt(5)}, {sqrt(20)} and {sqrt(5)}."],
			context.exception.__notes__
		)

	def test_Square_Rhombus(self) -> None:
		"""All edges are sqrt(5) long, but no angle is 90 degrees."""
		point00 = Point2D(0, 0)
		point01 = Point2D(2, 1)
		point11 = Point2D(3, 3)
		point10 = Point2D(1, 2)

		with self.assertRaises(ValueError) as context:
			_ = Square(point00, point01, point11, point10)

		self.assertEqual("Inner angle of a rectangle is not 90°.", str(context.exception))
		self.assertListEqual(["Got 143.13° at corner (2, 1)."], context.exception.__notes__)

	def test_Square_str(self) -> None:
		point01 = Point2D(1, 1)
		point11 = Point2D(0, 2)
		point10 = Point2D(-1, 1)

		with self.assertRaises(TypeError) as context:
			_ = Square("0, 0", point01, point11, point10)

		self.assertEqual("An element of parameter 'points' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Parallelogram(self) -> None:
		parallelogram = Parallelogram(Point2D(0, 0), Point2D(4, 0), Point2D(5, 2), Point2D(1, 2))

		self.assertIsInstance(parallelogram, Trapezium)
		self.assertTupleEqual(
			((0, 0), (4, 0), (5, 2), (1, 2)),
			tuple(point.ToTuple() for point in parallelogram.Points)
		)

	def test_Parallelogram_Rectangle(self) -> None:
		"""A rectangle is a parallelogram."""
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2))

		self.assertIsInstance(rectangle, Parallelogram)

	def test_Parallelogram_OppositeEdges(self) -> None:
		"""Two edges are parallel, but have different lengths: a trapezium."""
		with self.assertRaises(ValueError) as context:
			_ = Parallelogram(Point2D(0, 0), Point2D(6, 0), Point2D(4, 2), Point2D(2, 2))

		self.assertEqual("Opposite line segments (edges) have different lengths.", str(context.exception))
		self.assertListEqual(["Got lengths 6.0 and 2.0."], context.exception.__notes__)

	def test_Rhombus(self) -> None:
		"""All edges are sqrt(5) long, no angle is 90 degrees."""
		rhombus = Rhombus(Point2D(0, 0), Point2D(2, 1), Point2D(3, 3), Point2D(1, 2))

		self.assertIsInstance(rhombus, Parallelogram)
		self.assertIsInstance(rhombus, EquilateralMixin)
		self.assertNotIsInstance(rhombus, RegularPolygonMixin)
		self.assertTupleEqual(
			((0, 0), (2, 1), (3, 3), (1, 2)),
			tuple(point.ToTuple() for point in rhombus.Points)
		)

	def test_Rhombus_Parallelogram(self) -> None:
		"""Opposite edges are equally long, but adjacent ones aren't."""
		with self.assertRaises(ValueError) as context:
			_ = Rhombus(Point2D(0, 0), Point2D(4, 0), Point2D(5, 2), Point2D(1, 2))

		self.assertEqual("Line segments (edges) of a rhombus have different lengths.", str(context.exception))
		self.assertListEqual(
			[f"Got lengths 4.0, {sqrt(5)}, 4.0 and {sqrt(5)}."],
			context.exception.__notes__
		)

	def test_Rhombus_Kite(self) -> None:
		"""Adjacent edges are pairwise equally long, but opposite ones aren't: the parallelogram check fails first."""
		with self.assertRaises(ValueError) as context:
			_ = Rhombus(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3))

		self.assertEqual("Opposite line segments (edges) have different lengths.", str(context.exception))

	def test_Square_Regular(self) -> None:
		"""A square is equilateral and regular, but no rhombus."""
		square = Square(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2))

		self.assertIsInstance(square, EquilateralMixin)
		self.assertIsInstance(square, RegularPolygonMixin)
		self.assertNotIsInstance(square, Rhombus)

	def test_RegularPolygonMixin_Expects(self) -> None:
		"""A class using the mixin sets the indices of the circles."""
		class Pentagon(Polygon, EquilateralMixin, RegularPolygonMixin):
			_CIRCUMCIRCLE: ClassVar[int] = 6
			_SHAPE_NAME:   ClassVar[str] = "a pentagon"

		with self.assertRaises(UnfulfilledExpectationError) as context:
			_ = Pentagon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		self.assertEqual("Class 'Pentagon' doesn't provide every expected member.", str(context.exception))
		self.assertListEqual(["Missing '_INCIRCLE', expected by 'RegularPolygonMixin'."], context.exception.__notes__)

	def test_EquilateralMixin_Expects(self) -> None:
		"""A class using the mixin names the shape for the message of the check."""
		class Equilateral(Polygon, EquilateralMixin):
			pass

		with self.assertRaises(UnfulfilledExpectationError) as context:
			_ = Equilateral((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		self.assertEqual("Class 'Equilateral' doesn't provide every expected member.", str(context.exception))
		self.assertListEqual(["Missing '_SHAPE_NAME', expected by 'EquilateralMixin'."], context.exception.__notes__)

	def test_RegularPolygon(self) -> None:
		"""A square rotated by 45 degrees, given as a regular polygon."""
		polygon = RegularPolygon((Point2D(1, 0), Point2D(0, 1), Point2D(-1, 0), Point2D(0, -1)))

		self.assertIsInstance(polygon, Polygon)
		self.assertIsInstance(polygon, EquilateralMixin)
		self.assertIsInstance(polygon, RegularPolygonMixin)
		self.assertTupleEqual(((1, 0), (0, 1), (-1, 0), (0, -1)), tuple(point.ToTuple() for point in polygon.Points))

	def test_RegularPolygon_Copies(self) -> None:
		"""The corners are copies."""
		points =  (Point2D(1, 0), Point2D(0, 1), Point2D(-1, 0), Point2D(0, -1))
		polygon = RegularPolygon(points)

		for given, corner in zip(points, polygon.Points):
			self.assertIsNot(given, corner)
			self.assertIsNone(given.Parent)

	def test_RegularPolygon_CopyPointsFalse(self) -> None:
		"""The corners are referenced and owned by the regular polygon."""
		points =  (Point2D(1, 0), Point2D(0, 1), Point2D(-1, 0), Point2D(0, -1))
		polygon = RegularPolygon(points, copyPoints=False)

		for given, corner in zip(points, polygon.Points):
			self.assertIs(given, corner)
			self.assertIs(polygon, given.Parent)

	def test_RegularPolygon_CopyPointsNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = RegularPolygon((Point2D(1, 0), Point2D(0, 1), Point2D(-1, 0), Point2D(0, -1)), copyPoints=None)

		self.assertEqual("Parameter 'copyPoints' is None.", str(context.exception))

	def test_RegularPolygon_Rhombus(self) -> None:
		"""All edges are sqrt(5) long, but the inner angles differ."""
		with self.assertRaises(ValueError) as context:
			_ = RegularPolygon((Point2D(0, 0), Point2D(2, 1), Point2D(3, 3), Point2D(1, 2)))

		self.assertEqual("Inner angle of a regular polygon with 4 corners is not 90 degrees.", str(context.exception))
		self.assertListEqual(["Got 143.13 degrees at corner (2, 1)."], context.exception.__notes__)

	def test_RegularPolygon_Rectangle(self) -> None:
		"""All inner angles are 90 degrees, but the edges have different lengths."""
		with self.assertRaises(ValueError) as context:
			_ = RegularPolygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2)))

		self.assertEqual("Line segments (edges) of a regular polygon have different lengths.", str(context.exception))
		self.assertListEqual(["Got lengths 4.0, 2.0, 4.0 and 2.0."], context.exception.__notes__)

	def test_RegularPolygon_TwoPoints(self) -> None:
		with self.assertRaises(NotEnoughCornersError) as context:
			_ = RegularPolygon((Point2D(0, 0), Point2D(4, 0)))

		self.assertEqual("Polygon has fewer than 3 corners.", str(context.exception))

	def test_RegularPolygon_FromCenter(self) -> None:
		"""The corners of a pentagon are on the circumcircle, the first one in the direction of the x-axis."""
		polygon = RegularPolygon.FromCenter(Point2D(1, 2), 5, 2)

		self.assertIs(RegularPolygon, type(polygon))
		self.assertEqual(5, len(polygon.Points))
		self.assertTupleEqual((3, 2), polygon.Points[0].ToTuple())
		for corner in polygon.Points:
			self.assertTrue(isclose(2.0, sqrt((corner.X - 1) ** 2 + (corner.Y - 2) ** 2)))

	def test_RegularPolygon_FromCenter_Owned(self) -> None:
		"""The regular polygon owns its new corners; the center stays unowned."""
		center =  Point2D(1, 2)
		polygon = RegularPolygon.FromCenter(center, 5, 2)

		for corner in polygon.Points:
			self.assertIs(polygon, corner.Parent)
		self.assertIsNone(center.Parent)

	def test_RegularPolygon_FromCenter_Square(self) -> None:
		"""Multiples of 90 degrees are exact."""
		polygon = RegularPolygon.FromCenter(Point2D(0, 0), 4, 1)

		self.assertTupleEqual(((1, 0), (0, 1), (-1, 0), (0, -1)), tuple(point.ToTuple() for point in polygon.Points))

	def test_RegularPolygon_FromCenter_Rotation(self) -> None:
		polygon = RegularPolygon.FromCenter(Point2D(0, 0), 3, 2, Angle.FromDegrees(90))

		self.assertTupleEqual((0, 2), polygon.Points[0].ToTuple())
		self.assertTrue(isclose(-sqrt(3), polygon.Points[1].X))
		self.assertTrue(isclose(-1.0, polygon.Points[1].Y))

	def test_RegularPolygon_FromCenter_Data(self) -> None:
		group =   Group2D()
		polygon = RegularPolygon.FromCenter(Point2D(0, 0), 6, 2, value=1, keyValuePairs={"layer": 2}, parent=group)

		self.assertEqual(1, polygon.Value)
		self.assertEqual(2, polygon["layer"])
		self.assertIs(group, polygon.Parent)

	def test_RegularPolygon_FromCenter_CenterNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = RegularPolygon.FromCenter(None, 4, 1)

		self.assertEqual("Parameter 'center' is None.", str(context.exception))

	def test_RegularPolygon_FromCenter_CenterTuple(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = RegularPolygon.FromCenter((0, 0), 4, 1)

		self.assertEqual("Parameter 'center' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_RegularPolygon_FromCenter_CornerCountNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = RegularPolygon.FromCenter(Point2D(0, 0), None, 1)

		self.assertEqual("Parameter 'cornerCount' is None.", str(context.exception))

	def test_RegularPolygon_FromCenter_CornerCountFloat(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = RegularPolygon.FromCenter(Point2D(0, 0), 4.0, 1)

		self.assertEqual("Parameter 'cornerCount' is not of type 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'float'."], context.exception.__notes__)

	def test_RegularPolygon_FromCenter_CornerCountBool(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = RegularPolygon.FromCenter(Point2D(0, 0), True, 1)

		self.assertEqual("Parameter 'cornerCount' is not of type 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'bool'."], context.exception.__notes__)

	def test_RegularPolygon_FromCenter_CornerCountTwo(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = RegularPolygon.FromCenter(Point2D(0, 0), 2, 1)

		self.assertEqual("Parameter 'cornerCount' is less than 3.", str(context.exception))
		self.assertListEqual(["Got value '2'."], context.exception.__notes__)

	def test_RegularPolygon_FromCenter_CircumradiusNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = RegularPolygon.FromCenter(Point2D(0, 0), 4, None)

		self.assertEqual("Parameter 'circumradius' is None.", str(context.exception))

	def test_RegularPolygon_FromCenter_CircumradiusStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = RegularPolygon.FromCenter(Point2D(0, 0), 4, "1")

		self.assertEqual("Parameter 'circumradius' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_RegularPolygon_FromCenter_CircumradiusZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = RegularPolygon.FromCenter(Point2D(0, 0), 4, 0)

		self.assertEqual("Parameter 'circumradius' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '0'."], context.exception.__notes__)

	def test_RegularPolygon_FromCenter_RotationNone(self) -> None:
		"""Without a rotation, the first corner is in the direction of the x-axis."""
		polygon = RegularPolygon.FromCenter(Point2D(0, 0), 4, 1, None)

		self.assertTupleEqual((1, 0), polygon.Points[0].ToTuple())

	def test_RegularPolygon_FromCenter_RotationRadians(self) -> None:
		"""A quarter turn given in radians is exact too."""
		polygon = RegularPolygon.FromCenter(Point2D(0, 0), 4, 1, Angle.FromRadians(pi / 2))

		self.assertTupleEqual(((0, 1), (-1, 0), (0, -1), (1, 0)), tuple(point.ToTuple() for point in polygon.Points))

	def test_RegularPolygon_FromCenter_RotationInt(self) -> None:
		"""A number of degrees isn't an angle."""
		with self.assertRaises(TypeError) as context:
			_ = RegularPolygon.FromCenter(Point2D(0, 0), 4, 1, 45)

		self.assertEqual("Parameter 'rotation' is not of type 'Angle'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Kite(self) -> None:
		"""Edges of the same length meet at the first and the third corner."""
		kite = Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3))

		self.assertIsInstance(kite, Polygon)
		self.assertNotIsInstance(kite, Trapezium)
		self.assertTupleEqual(
			((0, 0), (2, 3), (0, 5), (-2, 3)),
			tuple(point.ToTuple() for point in kite.Points)
		)

	def test_Kite_SecondAxis(self) -> None:
		"""Edges of the same length meet at the second and the fourth corner."""
		kite = Kite(Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3), Point2D(0, 0))

		self.assertEqual(4, len(kite.Segments))

	def test_Kite_Dart(self) -> None:
		"""A concave kite: the inner angle at the third corner is larger than 180 degrees."""
		kite = Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 1), Point2D(-2, 3))

		self.assertEqual(2.0, kite.Area)

	def test_Kite_Rhombus(self) -> None:
		"""A rhombus' corners describe a kite too."""
		kite = Kite(Point2D(0, 0), Point2D(2, 1), Point2D(3, 3), Point2D(1, 2))

		self.assertEqual(4, len(kite.Segments))

	def test_Kite_Parallelogram(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Kite(Point2D(0, 0), Point2D(4, 0), Point2D(5, 2), Point2D(1, 2))

		self.assertEqual(
			"No two pairs of adjacent line segments (edges) of a kite have the same length.",
			str(context.exception)
		)
		self.assertListEqual([f"Got lengths 4.0, {sqrt(5)}, 4.0 and {sqrt(5)}."], context.exception.__notes__)

	def test_Kite_str(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Kite(Point2D(0, 0), Point2D(2, 3), "0, 5", Point2D(-2, 3))

		self.assertEqual("An element of parameter 'points' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Circle_int(self) -> None:
		center = Point2D(1, 2)

		circle = Circle(center, 3)

		self.assertIsInstance(circle, Shape)
		self.assertTupleEqual((1, 2), circle.Center.ToTuple())
		self.assertEqual(3, circle.Radius)

	def test_Circle_float(self) -> None:
		center = Point2D(1.5, 2.5)

		circle = Circle(center, 0.5)

		self.assertTupleEqual((1.5, 2.5), circle.Center.ToTuple())
		self.assertEqual(0.5, circle.Radius)

	def test_Circle_CenterNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle(None, 3)

		self.assertEqual("Parameter 'center' is None.", str(context.exception))

	def test_Circle_CenterStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Circle("1, 2", 3)

		self.assertEqual("Parameter 'center' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Circle_RadiusNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle(Point2D(1, 2), None)

		self.assertEqual("Parameter 'radius' is None.", str(context.exception))

	def test_Circle_RadiusStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Circle(Point2D(1, 2), "3")

		self.assertEqual("Parameter 'radius' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Circle_RadiusZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle(Point2D(1, 2), 0)

		self.assertEqual("Parameter 'radius' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '0'."], context.exception.__notes__)

	def test_Circle_RadiusNegative(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle(Point2D(1, 2), -1.5)

		self.assertEqual("Parameter 'radius' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '-1.5'."], context.exception.__notes__)

	def test_Circle_copyPointsNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle(Point2D(1, 2), 3, copyPoints=None)

		self.assertEqual("Parameter 'copyPoints' is None.", str(context.exception))

	def test_Circle_copyPointsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Circle(Point2D(1, 2), 3, copyPoints=1)

		self.assertEqual("Parameter 'copyPoints' is not of type 'bool'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Ellipse_int(self) -> None:
		center = Point2D(1, 2)

		ellipse = Ellipse(center, 3, 2)

		self.assertIsInstance(ellipse, Shape)
		self.assertTupleEqual((1, 2), ellipse.Center.ToTuple())
		self.assertEqual(3, ellipse.FirstRadius)
		self.assertEqual(2, ellipse.SecondRadius)

	def test_Ellipse_DefaultDirection(self) -> None:
		"""Without a direction, the first axis points in x-direction; integer radii give integer axes."""
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		self.assertIs(Vector2D, type(ellipse.AxisDirection))
		self.assertTupleEqual((1, 0), ellipse.AxisDirection.ToTuple())
		self.assertIs(int, type(ellipse.AxisDirection.XOffset))
		self.assertIs(int, type(ellipse.AxisDirection.YOffset))
		self.assertIs(Vector2D, type(ellipse.FirstAxis))
		self.assertIs(Vector2D, type(ellipse.SecondAxis))
		self.assertTupleEqual((3, 0), ellipse.FirstAxis.ToTuple())
		self.assertIs(int, type(ellipse.FirstAxis.XOffset))
		self.assertTupleEqual((0, 2), ellipse.SecondAxis.ToTuple())
		self.assertIs(int, type(ellipse.SecondAxis.YOffset))

	def test_Ellipse_DirectionNone(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=None)

		self.assertTupleEqual((1, 0), ellipse.AxisDirection.ToTuple())

	def test_Ellipse_Direction(self) -> None:
		"""A direction of another length than 1 is normalized; the given offset isn't referenced."""
		direction = Offset2D(3, 4)

		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=direction)

		self.assertIsNot(direction, ellipse.AxisDirection)
		self.assertTupleEqual((3, 4), direction.ToTuple())
		self.assertTupleEqual((0.6, 0.8), ellipse.AxisDirection.ToTuple())
		self.assertAlmostEqual(1.8, ellipse.FirstAxis.XOffset)
		self.assertAlmostEqual(2.4, ellipse.FirstAxis.YOffset)
		self.assertAlmostEqual(-1.6, ellipse.SecondAxis.XOffset)
		self.assertAlmostEqual(1.2, ellipse.SecondAxis.YOffset)
		self.assertEqual(3, ellipse.FirstRadius)
		self.assertEqual(2, ellipse.SecondRadius)

	def test_Ellipse_Direction_Deprecated(self) -> None:
		"""The deprecated property Direction warns and returns the AxisDirection, also after the ellipse is turned."""
		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(3, 4))

		with self.assertWarns(DeprecationWarning) as context:
			direction = ellipse.Direction

		self.assertIs(ellipse.AxisDirection, direction)
		self.assertEqual(
			"Property 'Ellipse.Direction' is deprecated since pyTooling v10.4.0, use 'Ellipse.AxisDirection'. "
			"It's removed in pyTooling v11.",
			str(context.warning)
		)
		self.assertEqual(__file__, context.filename)
		self.assertEqual(str(context.warning), Ellipse.Direction.fget.__deprecated__)

		ellipse.Rotate(90, Point2D(0, 0))

		with self.assertWarns(DeprecationWarning):
			direction = ellipse.Direction

		self.assertIs(ellipse.AxisDirection, direction)
		self.assertTupleEqual((0.8, -0.6), tuple(round(value, 9) + 0 for value in direction.ToTuple()))

		with self.assertRaises(AttributeError):
			ellipse.Direction = Offset2D(1, 0)

	def test_Ellipse_DirectionUnit(self) -> None:
		"""A direction of length 1 keeps its values, but is copied."""
		direction = Offset2D(0, 1)

		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=direction)

		self.assertIsNot(direction, ellipse.AxisDirection)
		self.assertTupleEqual((0, 1), ellipse.AxisDirection.ToTuple())
		self.assertIs(int, type(ellipse.AxisDirection.YOffset))
		self.assertTupleEqual((0, 3), ellipse.FirstAxis.ToTuple())
		self.assertTupleEqual((-2, 0), ellipse.SecondAxis.ToTuple())

	def test_Ellipse_DirectionReversed(self) -> None:
		"""A direction whose first non-zero component is negative is reversed."""
		ellipse1 = Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(0, -1))
		ellipse2 = Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(-3, 4))
		ellipse3 = Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(-2, 0))

		self.assertTupleEqual((0, 1), ellipse1.AxisDirection.ToTuple())
		self.assertIs(int, type(ellipse1.AxisDirection.XOffset))
		self.assertIs(int, type(ellipse1.AxisDirection.YOffset))
		self.assertTupleEqual((0.6, -0.8), ellipse2.AxisDirection.ToTuple())
		self.assertTupleEqual((1.0, 0.0), ellipse3.AxisDirection.ToTuple())
		self.assertEqual("0.0", str(ellipse3.AxisDirection.YOffset))

	def test_Ellipse_DirectionTuple(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Ellipse(Point2D(1, 2), 3, 2, direction=(1, 1))

		self.assertEqual("Parameter 'direction' is not of type 'BaseVector2D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_Ellipse_DirectionZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(0, 0))

		self.assertEqual("Parameter 'direction' is a zero vector.", str(context.exception))
		self.assertListEqual(
			["Got vector (0, 0).", "An ellipse needs a direction of its first axis."],
			context.exception.__notes__
		)

	def test_Ellipse_DirectionAfterRadii(self) -> None:
		"""The radii are checked before the direction, in parameter order."""
		with self.assertRaises(ValueError) as context:
			_ = Ellipse(Point2D(1, 2), 3, 0, direction=Offset2D(0, 0))

		self.assertEqual("Parameter 'secondRadius' isn't positive.", str(context.exception))

	def test_Ellipse_float(self) -> None:
		ellipse = Ellipse(Point2D(1.5, 2.5), 0.5, 1.25)

		self.assertTupleEqual((1.5, 2.5), ellipse.Center.ToTuple())
		self.assertEqual(0.5, ellipse.FirstRadius)
		self.assertEqual(1.25, ellipse.SecondRadius)

	def test_Ellipse_EqualRadii(self) -> None:
		"""An ellipse with equal radii is allowed, it is a circle."""
		ellipse = Ellipse(Point2D(1, 2), 3, 3)

		self.assertEqual(ellipse.FirstRadius, ellipse.SecondRadius)

	def test_Ellipse_CenterNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Ellipse(None, 3, 2)

		self.assertEqual("Parameter 'center' is None.", str(context.exception))

	def test_Ellipse_CenterStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Ellipse("1, 2", 3, 2)

		self.assertEqual("Parameter 'center' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Ellipse_FirstRadiusNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Ellipse(Point2D(1, 2), None, 2)

		self.assertEqual("Parameter 'firstRadius' is None.", str(context.exception))

	def test_Ellipse_FirstRadiusStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Ellipse(Point2D(1, 2), "3", 2)

		self.assertEqual("Parameter 'firstRadius' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Ellipse_FirstRadiusZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Ellipse(Point2D(1, 2), 0, 2)

		self.assertEqual("Parameter 'firstRadius' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '0'."], context.exception.__notes__)

	def test_Ellipse_SecondRadiusNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Ellipse(Point2D(1, 2), 3, None)

		self.assertEqual("Parameter 'secondRadius' is None.", str(context.exception))

	def test_Ellipse_SecondRadiusStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Ellipse(Point2D(1, 2), 3, "2")

		self.assertEqual("Parameter 'secondRadius' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Ellipse_SecondRadiusNegative(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Ellipse(Point2D(1, 2), 3, -1.5)

		self.assertEqual("Parameter 'secondRadius' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '-1.5'."], context.exception.__notes__)

	def test_Ellipse_copyPointsNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Ellipse(Point2D(1, 2), 3, 2, copyPoints=None)

		self.assertEqual("Parameter 'copyPoints' is None.", str(context.exception))

	def test_Ellipse_copyPointsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Ellipse(Point2D(1, 2), 3, 2, copyPoints=1)

		self.assertEqual("Parameter 'copyPoints' is not of type 'bool'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)


class Triangles(Testcase):
	def test_Triangle(self) -> None:
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(2, 3))

		self.assertIsInstance(triangle, Polygon)
		self.assertTupleEqual(((0, 0), (4, 0), (2, 3)), tuple(point.ToTuple() for point in triangle.Points))
		self.assertEqual(3, len(triangle.Segments))
		self.assertEqual(6.0, triangle.Area)

	def test_Triangle_InnerAngles(self) -> None:
		"""The inner angles are given in the order of the corners and add up to 180 degrees."""
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))

		angles = triangle.InnerAngles

		self.assertTrue(isclose(90.0, angles[0]))
		self.assertTrue(isclose(degrees(asin(3 / 5)), angles[1]))
		self.assertTrue(isclose(degrees(asin(4 / 5)), angles[2]))
		self.assertTrue(isclose(180.0, sum(angles)))

	def test_Triangle_Classification(self) -> None:
		"""A plain triangle reports which special triangle its corners describe."""
		scalene =     Triangle(Point2D(0, 0), Point2D(6, 0), Point2D(1, 3))
		right =       Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
		isosceles =   Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(2, 3))
		rightIso =    Triangle(Point2D(0, 0), Point2D(3, 0), Point2D(0, 3))
		equilateral = Triangle(Point2D(0.0, 0.0), Point2D(2.0, 0.0), Point2D(1.0, sqrt(3)))

		self.assertFalse(scalene.IsRightTriangle)
		self.assertFalse(scalene.IsIsoscelesTriangle)
		self.assertFalse(scalene.IsEquilateralTriangle)

		self.assertTrue(right.IsRightTriangle)
		self.assertFalse(right.IsIsoscelesTriangle)
		self.assertFalse(right.IsEquilateralTriangle)

		self.assertFalse(isosceles.IsRightTriangle)
		self.assertTrue(isosceles.IsIsoscelesTriangle)
		self.assertFalse(isosceles.IsEquilateralTriangle)

		self.assertTrue(rightIso.IsRightTriangle)
		self.assertTrue(rightIso.IsIsoscelesTriangle)
		self.assertFalse(rightIso.IsEquilateralTriangle)

		self.assertFalse(equilateral.IsRightTriangle)
		self.assertTrue(equilateral.IsIsoscelesTriangle)
		self.assertTrue(equilateral.IsEquilateralTriangle)

	def test_Triangle_AltitudeFoot(self) -> None:
		"""The foot of the altitude from the right angle lies on the hypotenuse."""
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))

		foot = triangle.AltitudeFoot(triangle.Points[0])

		self.assertIsNone(foot.Parent)
		self.assertTrue(isclose(1.44, foot.X))
		self.assertTrue(isclose(1.92, foot.Y))

	def test_Triangle_AltitudeFoot_Obtuse(self) -> None:
		"""For an obtuse triangle, the foot from an acute corner lies on the extension of the opposite edge."""
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(5, 3))

		foot = triangle.AltitudeFoot(triangle.Points[0])

		self.assertTrue(isclose(3.6, foot.X))
		self.assertTrue(isclose(-1.2, foot.Y))

	def test_Triangle_AltitudeFoot_NotACorner(self) -> None:
		"""A point equal to a corner, but not the corner itself, is rejected."""
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))

		with self.assertRaises(ValueError) as context:
			_ = triangle.AltitudeFoot(Point2D(0, 0))

		self.assertEqual("Parameter 'corner' is not a corner of the triangle.", str(context.exception))
		self.assertListEqual(["Got point (0, 0)."], context.exception.__notes__)

	def test_Triangle_AltitudeFoot_None(self) -> None:
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))

		with self.assertRaises(ValueError) as context:
			_ = triangle.AltitudeFoot(None)

		self.assertEqual("Parameter 'corner' is None.", str(context.exception))

	def test_Triangle_Altitude(self) -> None:
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))

		altitude = triangle.Altitude(triangle.Points[0])

		self.assertIsNone(altitude.Parent)
		self.assertIsNot(triangle.Points[0], altitude.Start)
		self.assertTupleEqual((0, 0), altitude.Start.ToTuple())
		self.assertTrue(isclose(2.4, altitude.Length))

	def test_Triangle_Altitude_str(self) -> None:
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))

		with self.assertRaises(TypeError) as context:
			_ = triangle.Altitude("0, 0")

		self.assertEqual("Parameter 'corner' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Triangle_AltitudeVector(self) -> None:
		"""The altitude from the corner (1, 3) to the edge on the x-axis points straight down."""
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(1, 3))

		vector = triangle.AltitudeVector(triangle.Points[2])

		self.assertIs(Vector2D, type(vector))
		self.assertTrue(isclose(0, vector.XOffset, abs_tol=1e-12))
		self.assertTrue(isclose(-3, vector.YOffset))
		self.assertTrue(isclose(3, vector.Length))

	def test_Triangle_AltitudeVector_NotACorner(self) -> None:
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(1, 3))

		with self.assertRaises(ValueError) as context:
			_ = triangle.AltitudeVector(Point2D(1, 3))

		self.assertEqual("Parameter 'corner' is not a corner of the triangle.", str(context.exception))
		self.assertListEqual(["Got point (1, 3)."], context.exception.__notes__)

	def test_Triangle_AltitudeOffset(self) -> None:
		"""The corner plus the offset is the foot of the altitude."""
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
		corner =   triangle.Points[0]

		offset = triangle.AltitudeOffset(corner)
		foot =   triangle.AltitudeFoot(corner)

		self.assertIs(Offset2D, type(offset))
		self.assertTrue(isclose(foot.X, (corner + offset).X))
		self.assertTrue(isclose(foot.Y, (corner + offset).Y))
		self.assertTrue(isclose(2.4, offset.Length))

	def test_Triangle_AltitudeOffset_None(self) -> None:
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))

		with self.assertRaises(ValueError) as context:
			_ = triangle.AltitudeOffset(None)

		self.assertEqual("Parameter 'corner' is None.", str(context.exception))

	def test_Triangle_Incircle(self) -> None:
		"""The 3-4-5 triangle has the inradius 1, its incircle touches both legs."""
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))

		incircle = triangle.Incircle

		self.assertIsNone(incircle.Parent)
		self.assertTrue(isclose(1.0, triangle.Inradius))
		self.assertTrue(isclose(1.0, incircle.Radius))
		self.assertTrue(isclose(1.0, incircle.Center.X))
		self.assertTrue(isclose(1.0, incircle.Center.Y))

	def test_Triangle_Circumcircle(self) -> None:
		"""The circumcircle of a right triangle is centered on the hypotenuse's midpoint."""
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))

		circumcircle = triangle.Circumcircle

		self.assertIsNone(circumcircle.Parent)
		self.assertTrue(isclose(2.5, triangle.Circumradius))
		self.assertTrue(isclose(2.5, circumcircle.Radius))
		self.assertTrue(isclose(2.0, circumcircle.Center.X))
		self.assertTrue(isclose(1.5, circumcircle.Center.Y))

	def test_EquilateralTriangle_Circles(self) -> None:
		"""Both circles of an equilateral triangle are centered on its centroid; the circumradius is twice the inradius."""
		triangle = EquilateralTriangle(Point2D(0.0, 0.0), Point2D(2.0, 0.0), Point2D(1.0, sqrt(3)))

		for circle in (triangle.Incircle, triangle.Circumcircle):
			self.assertTrue(isclose(1.0, circle.Center.X))
			self.assertTrue(isclose(sqrt(3) / 3, circle.Center.Y))

		self.assertTrue(isclose(sqrt(3) / 3, triangle.Inradius))
		self.assertTrue(isclose(2 * sqrt(3) / 3, triangle.Circumradius))

	def test_RightTriangle_Legs(self) -> None:
		"""Hypotenuse and legs are the triangle's own edges, at any position of the right angle."""
		for corners in (
			(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3)),
			(Point2D(0, 3), Point2D(0, 0), Point2D(4, 0)),
			(Point2D(4, 0), Point2D(0, 3), Point2D(0, 0))
		):
			with self.subTest(corners=corners):
				triangle = RightTriangle(*corners)
				corner40 = [corner for corner in triangle.Points if corner.ToTuple() == (4, 0)][0]
				corner03 = [corner for corner in triangle.Points if corner.ToTuple() == (0, 3)][0]

				self.assertIn(triangle.Hypotenuse, triangle.Segments)
				self.assertEqual(5.0, triangle.Hypotenuse.Length)
				self.assertEqual(4.0, triangle.AdjacentLeg(corner40).Length)
				self.assertEqual(3.0, triangle.OppositeLeg(corner40).Length)
				self.assertEqual(3.0, triangle.AdjacentLeg(corner03).Length)
				self.assertEqual(4.0, triangle.OppositeLeg(corner03).Length)
				self.assertIs(triangle.AdjacentLeg(corner40), triangle.OppositeLeg(corner03))

	def test_RightTriangle_AdjacentLeg_RightAngle(self) -> None:
		triangle = RightTriangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))

		with self.assertRaises(ValueError) as context:
			_ = triangle.AdjacentLeg(triangle.RightAngleCorner)

		self.assertEqual("Parameter 'corner' is the corner with the right angle.", str(context.exception))

	def test_RightTriangle_OppositeLeg_NotACorner(self) -> None:
		triangle = RightTriangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))

		with self.assertRaises(ValueError) as context:
			_ = triangle.OppositeLeg(Point2D(4, 0))

		self.assertEqual("Parameter 'corner' is not a corner of the triangle.", str(context.exception))

	def test_Triangle_Collinear(self) -> None:
		"""Three corners on one line make the edges run back along each other."""
		with self.assertRaises(CrossingEdgesError) as context:
			_ = Triangle(Point2D(0, 0), Point2D(2, 0), Point2D(4, 0))

		self.assertEqual("Polygon has overlapping edges.", str(context.exception))

	def test_Triangle_str(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Triangle(Point2D(0, 0), Point2D(4, 0), "2, 3")

		self.assertEqual("An element of parameter 'points' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Triangle_Copy(self) -> None:
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(2, 3), value=1)

		newTriangle = triangle.Copy()

		self.assertIs(Triangle, type(newTriangle))
		self.assertIsNot(triangle.Points[0], newTriangle.Points[0])
		self.assertTupleEqual(((0, 0), (4, 0), (2, 3)), tuple(point.ToTuple() for point in newTriangle.Points))
		self.assertEqual(1, newTriangle.Value)

	def test_RightTriangle(self) -> None:
		"""The right angle is at the first corner."""
		triangle = RightTriangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))

		self.assertIsInstance(triangle, Triangle)
		self.assertEqual(12.0, triangle.Perimeter)

	def test_RightTriangle_AnyCorner(self) -> None:
		"""The right angle may be at any corner."""
		for index, corners in enumerate((
			(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3)),
			(Point2D(0, 3), Point2D(0, 0), Point2D(4, 0)),
			(Point2D(4, 0), Point2D(0, 3), Point2D(0, 0))
		)):
			with self.subTest(corners=corners):
				triangle = RightTriangle(*corners)

				self.assertIs(triangle.Points[index], triangle.RightAngleCorner)
				self.assertTupleEqual((0, 0), triangle.RightAngleCorner.ToTuple())

	def test_RightTriangle_Rotated(self) -> None:
		"""A right triangle rotated by 30 degrees, with floating-point corners."""
		angle = radians(30)
		triangle = RightTriangle(
			Point2D(0.0, 0.0),
			Point2D(4 * cos(angle), 4 * sin(angle)),
			Point2D(-3 * sin(angle), 3 * cos(angle))
		)

		self.assertTrue(isclose(90.0, triangle.InnerAngles[0]))

	def test_RightTriangle_Copy(self) -> None:
		"""The copy's right angle corner is one of the copy's corners."""
		triangle = RightTriangle(Point2D(0, 3), Point2D(0, 0), Point2D(4, 0))

		newTriangle = triangle.Copy()

		self.assertIs(newTriangle.Points[1], newTriangle.RightAngleCorner)
		self.assertIsNot(triangle.RightAngleCorner, newTriangle.RightAngleCorner)

	def test_RightTriangle_NoRightAngle(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = RightTriangle(Point2D(0, 0), Point2D(4, 0), Point2D(2, 3))

		self.assertEqual("No inner angle of a right triangle is 90°.", str(context.exception))
		self.assertListEqual(["Got 56.31°, 56.31° and 67.38°."], context.exception.__notes__)

	def test_RightTriangle_Parent(self) -> None:
		"""A triangle failing the check isn't added to the group."""
		group = Group2D()

		with self.assertRaises(ValueError):
			_ = RightTriangle(Point2D(0, 0), Point2D(4, 0), Point2D(2, 3), parent=group)

		self.assertTupleEqual((), group.Children)

	def test_IsoscelesTriangle(self) -> None:
		triangle = IsoscelesTriangle(Point2D(0, 0), Point2D(4, 0), Point2D(2, 3))

		self.assertIsInstance(triangle, Triangle)
		self.assertNotIsInstance(triangle, RightTriangle)

	def test_IsoscelesTriangle_AnyEdges(self) -> None:
		"""The two equally long edges may be any two of the three edges."""
		for corners in (
			(Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)),
			(Point2D(2, 3), Point2D(0, 0), Point2D(4, 0)),
			(Point2D(4, 0), Point2D(2, 3), Point2D(0, 0))
		):
			with self.subTest(corners=corners):
				_ = IsoscelesTriangle(*corners)

	def test_IsoscelesTriangle_RightTriangle(self) -> None:
		"""A right triangle with two equally long legs is isosceles too."""
		_ = IsoscelesTriangle(Point2D(0, 0), Point2D(3, 0), Point2D(0, 3))

	def test_IsoscelesTriangle_Scalene(self) -> None:
		"""No two edges are equally long."""
		with self.assertRaises(ValueError) as context:
			_ = IsoscelesTriangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))

		self.assertEqual(
			"No two line segments (edges) of an isosceles triangle have the same length.",
			str(context.exception)
		)
		self.assertListEqual(["Got lengths 4.0, 5.0 and 3.0."], context.exception.__notes__)

	def test_EquilateralTriangle(self) -> None:
		triangle = EquilateralTriangle(Point2D(0.0, 0.0), Point2D(2.0, 0.0), Point2D(1.0, sqrt(3)))

		self.assertIsInstance(triangle, IsoscelesTriangle)
		self.assertTupleEqual((60.0, 60.0, 60.0), triangle.InnerAngles)
		self.assertTrue(triangle.IsEquilateralTriangle)
		self.assertTrue(triangle.IsIsoscelesTriangle)
		self.assertFalse(triangle.IsRightTriangle)

	def test_EquilateralTriangle_Isosceles(self) -> None:
		"""Two edges are equally long, the third one isn't."""
		with self.assertRaises(ValueError) as context:
			_ = EquilateralTriangle(Point2D(0, 0), Point2D(4, 0), Point2D(2, 3))

		self.assertEqual("Line segments (edges) of an equilateral triangle have different lengths.", str(context.exception))
		self.assertListEqual(
			["Got lengths 4.0, 3.605551275463989 and 3.605551275463989."],
			context.exception.__notes__
		)

	def test_EquilateralTriangle_Scalene(self) -> None:
		"""No two edges are equally long: the isosceles check fails first."""
		with self.assertRaises(ValueError) as context:
			_ = EquilateralTriangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))

		self.assertEqual(
			"No two line segments (edges) of an isosceles triangle have the same length.",
			str(context.exception)
		)

	def test_EquilateralTriangle_deepcopy(self) -> None:
		triangle = EquilateralTriangle(Point2D(0.0, 0.0), Point2D(2.0, 0.0), Point2D(1.0, sqrt(3)), value=[1])

		newTriangle = deepcopy(triangle)

		self.assertIs(EquilateralTriangle, type(newTriangle))
		self.assertIsNot(triangle.Value, newTriangle.Value)
		self.assertListEqual([1], newTriangle.Value)


class DerivedElements(Testcase):
	def test_Lazy(self) -> None:
		"""A triangle has no list of derived elements before the first access, then entries up to the accessed index."""
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))

		self.assertIsNone(triangle._derivedElements)

		incircle = triangle.Incircle

		self.assertListEqual([None, None, None, None, None, None, None, incircle], triangle._derivedElements)

	def test_Layout(self) -> None:
		"""A triangle's altitudes, incircle and circumcircle follow the polygon's centroid and edge midpoints."""
		triangle =     Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
		circumcircle = triangle.Circumcircle
		incircle =     triangle.Incircle
		altitudes =    [triangle.Altitude(corner) for corner in triangle.Points]
		midpoints =    [triangle.EdgeMidpoint(edge) for edge in triangle.Segments]
		centroid =     triangle.Centroid

		self.assertListEqual([centroid, *midpoints, *altitudes, incircle, circumcircle], triangle._derivedElements)

	def test_Altitude(self) -> None:
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
		corner =   triangle.Points[0]

		altitude = triangle.Altitude(corner)

		self.assertIs(altitude, triangle.Altitude(corner))
		self.assertIs(triangle, altitude.DerivedFrom)
		self.assertIsNot(altitude, triangle.Altitude(triangle.Points[1]))

	def test_Incircle(self) -> None:
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))

		incircle = triangle.Incircle

		self.assertIs(incircle, triangle.Incircle)
		self.assertIs(triangle, incircle.DerivedFrom)

	def test_Circumcircle(self) -> None:
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))

		circumcircle = triangle.Circumcircle

		self.assertIs(circumcircle, triangle.Circumcircle)
		self.assertIs(triangle, circumcircle.DerivedFrom)

	def test_NotDerived(self) -> None:
		segment = LineSegment2D(Point2D(0, 0), Point2D(4, 0))

		self.assertIsNone(segment.DerivedFrom)

	def test_Move(self) -> None:
		"""Derived elements move with the triangle and stay its derived elements."""
		triangle =     Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
		altitude =     triangle.Altitude(triangle.Points[0])
		circumcircle = triangle.Circumcircle

		triangle.Move(Offset2D(10, 20))

		self.assertIs(altitude, triangle.Altitude(triangle.Points[0]))
		self.assertIs(circumcircle, triangle.Circumcircle)
		self.assertTupleEqual((10, 20), altitude.Start.ToTuple())
		self.assertTrue(isclose(11.44, altitude.End.X))
		self.assertTrue(isclose(21.92, altitude.End.Y))
		self.assertTupleEqual((12.0, 21.5), circumcircle.Center.ToTuple())

	def test_MirrorX(self) -> None:
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
		altitude = triangle.Altitude(triangle.Points[0])
		incircle = triangle.Incircle

		triangle.MirrorX(Alignment2D.MinX)

		self.assertIs(altitude, triangle.Altitude(triangle.Points[0]))
		self.assertTrue(isclose(-1.44, altitude.End.X))
		self.assertTupleEqual((-1.0, 1.0), incircle.Center.ToTuple())

	def test_MirrorAt(self) -> None:
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
		incircle = triangle.Incircle

		triangle.MirrorAt(HorizontalLine2D(-1))

		self.assertIs(incircle, triangle.Incircle)
		self.assertTupleEqual((1.0, -3.0), incircle.Center.ToTuple())

	def test_Group(self) -> None:
		"""A group mirroring the triangle mirrors its derived elements too."""
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
		incircle = triangle.Incircle
		group =    Group2D(children=(triangle, ))

		group.MirrorY(Alignment2D.MinY)

		self.assertIs(incircle, triangle.Incircle)
		self.assertTupleEqual((1.0, -1.0), incircle.Center.ToTuple())

	def test_Disconnect_Move(self) -> None:
		"""A derived element moved on its own disconnects, the next access creates a new one."""
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
		altitude = triangle.Altitude(triangle.Points[0])
		incircle = triangle.Incircle

		altitude.Move(Offset2D(1, 1))

		self.assertIsNone(altitude.DerivedFrom)
		self.assertIsNot(altitude, triangle.Altitude(triangle.Points[0]))
		self.assertIs(incircle, triangle.Incircle)

		triangle.Move(Offset2D(10, 0))

		self.assertTupleEqual((1, 1), altitude.Start.ToTuple())

	def test_Disconnect_MirrorX(self) -> None:
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
		incircle = triangle.Incircle

		incircle.MirrorX()

		self.assertIsNone(incircle.DerivedFrom)
		self.assertIsNot(incircle, triangle.Incircle)

	def test_Disconnect_MirrorY(self) -> None:
		triangle =     Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
		circumcircle = triangle.Circumcircle

		circumcircle.MirrorY()

		self.assertIsNone(circumcircle.DerivedFrom)
		self.assertIsNot(circumcircle, triangle.Circumcircle)

	def test_Disconnect_MirrorAt(self) -> None:
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
		altitude = triangle.Altitude(triangle.Points[1])

		altitude.MirrorAt(VerticalLine2D(5))

		self.assertIsNone(altitude.DerivedFrom)
		self.assertIsNot(altitude, triangle.Altitude(triangle.Points[1]))

	def test_Disconnect_Parent(self) -> None:
		"""A derived element added to a group disconnects and stays where it is, when the triangle moves."""
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
		incircle = triangle.Incircle
		group =    Group2D()

		incircle.Parent = group

		self.assertIsNone(incircle.DerivedFrom)
		self.assertIs(group, incircle.Parent)
		self.assertIsNot(incircle, triangle.Incircle)

		triangle.Move(Offset2D(10, 0))

		self.assertTupleEqual((1.0, 1.0), incircle.Center.ToTuple())

	def test_Disconnect_NotKept(self) -> None:
		"""An element referencing a shape, which doesn't keep it, breaks an invariant of the model."""
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
		_ =        triangle.Incircle
		circle =   Circle(Point2D(0, 0), 1)

		circle._derivedFrom = triangle

		with self.assertRaises(DataInconsistencyError) as context:
			circle.Move(Offset2D(1, 0))

		self.assertEqual("Derived element isn't kept by the shape it's derived from.", str(context.exception))

	def test_Disconnect_NoList(self) -> None:
		"""Before the first access, a shape keeps no derived element at all."""
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
		circle =   Circle(Point2D(0, 0), 1)

		with self.assertRaises(DataInconsistencyError) as context:
			triangle._DisconnectDerivedElement(circle)

		self.assertEqual("Shape has no derived elements yet.", str(context.exception))

	def test_Copy(self) -> None:
		"""A copy of a triangle has its own derived elements, a copy of a derived element has no source."""
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
		incircle = triangle.Incircle

		triangleCopy = triangle.Copy()
		incircleCopy = incircle.Copy()

		self.assertIsNone(triangleCopy._derivedElements)
		self.assertIs(triangleCopy, triangleCopy.Incircle.DerivedFrom)
		self.assertIsNone(incircleCopy.DerivedFrom)
		self.assertIs(triangle, incircle.DerivedFrom)

	def test_Polygon_Centroid(self) -> None:
		"""The centroid of an L-shaped polygon is the center of mass of its area, not the average of its corners."""
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 1), Point2D(1, 1), Point2D(1, 3), Point2D(0, 3)))

		centroid = polygon.Centroid

		self.assertIsInstance(centroid, DerivedPoint2D)
		self.assertIs(centroid, polygon.Centroid)
		self.assertIs(polygon, centroid.DerivedFrom)
		self.assertIsNone(centroid.Parent)
		self.assertTupleEqual((1.5, 1.0), centroid.ToTuple())

	def test_Polygon_Centroid_Clockwise(self) -> None:
		polygon = Polygon((Point2D(0, 3), Point2D(1, 3), Point2D(1, 1), Point2D(4, 1), Point2D(4, 0), Point2D(0, 0)))

		self.assertTupleEqual((1.5, 1.0), polygon.Centroid.ToTuple())

	def test_Triangle_Centroid(self) -> None:
		"""A triangle's centroid is the average of its corners."""
		triangle = Triangle(Point2D(0, 0), Point2D(6, 0), Point2D(0, 3))

		centroid = triangle.Centroid

		self.assertIsInstance(centroid, DerivedPoint2D)
		self.assertIs(centroid, triangle.Centroid)
		self.assertIs(triangle, centroid.DerivedFrom)
		self.assertTupleEqual((2.0, 1.0), centroid.ToTuple())

	def test_Triangle_Centroid_Polygon(self) -> None:
		"""The corners' average is the center of mass a polygon computes from its edges."""
		corners =  ((0.5, -1.25), (6.75, 2.0), (1.5, 4.5))
		centroid = Triangle(*(Point2D(x, y) for x, y in corners)).Centroid
		general =  Polygon.Centroid.fget(Triangle(*(Point2D(x, y) for x, y in corners)))

		self.assertTrue(isclose(general.X, centroid.X))
		self.assertTrue(isclose(general.Y, centroid.Y))

	def test_RightTriangle_Circumcircle(self) -> None:
		"""The circumcircle of a right triangle is centered on the hypotenuse's midpoint (Thales' theorem)."""
		triangle = RightTriangle(Point2D(4, 0), Point2D(0, 0), Point2D(0, 3))

		circumcircle = triangle.Circumcircle

		self.assertIs(circumcircle, triangle.Circumcircle)
		self.assertIs(triangle, circumcircle.DerivedFrom)
		self.assertTupleEqual((2.0, 1.5), circumcircle.Center.ToTuple())
		self.assertEqual(2.5, circumcircle.Radius)

	def test_EquilateralTriangle_Incircle(self) -> None:
		triangle = EquilateralTriangle(Point2D(0, 0), Point2D(2, 0), Point2D(1, sqrt(3)))

		incircle = triangle.Incircle

		self.assertIs(incircle, triangle.Incircle)
		self.assertIs(triangle, incircle.DerivedFrom)
		self.assertTrue(isclose(1.0, incircle.Center.X))
		self.assertTrue(isclose(sqrt(3) / 3, incircle.Center.Y))
		self.assertTrue(isclose(sqrt(3) / 3, incircle.Radius))

	def test_EquilateralTriangle_Circumcircle(self) -> None:
		triangle = EquilateralTriangle(Point2D(0, 0), Point2D(2, 0), Point2D(1, sqrt(3)))

		circumcircle = triangle.Circumcircle

		self.assertIs(circumcircle, triangle.Circumcircle)
		self.assertIs(triangle, circumcircle.DerivedFrom)
		self.assertTrue(isclose(1.0, circumcircle.Center.X))
		self.assertTrue(isclose(sqrt(3) / 3, circumcircle.Center.Y))
		self.assertTrue(isclose(2 * sqrt(3) / 3, circumcircle.Radius))

	def test_Polygon_EdgeMidpoint(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2)))
		edge =    polygon.Segments[1]

		midpoint = polygon.EdgeMidpoint(edge)

		self.assertIsInstance(midpoint, DerivedPoint2D)
		self.assertIs(midpoint, polygon.EdgeMidpoint(edge))
		self.assertIs(polygon, midpoint.DerivedFrom)
		self.assertTupleEqual((4.0, 1.0), midpoint.ToTuple())
		self.assertIsNot(midpoint, polygon.EdgeMidpoint(polygon.Segments[0]))

	def test_Polygon_EdgeMidpoint_None(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 2)))

		with self.assertRaises(ValueError) as context:
			_ = polygon.EdgeMidpoint(None)

		self.assertEqual("Parameter 'edge' is None.", str(context.exception))

	def test_Polygon_EdgeMidpoint_Type(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 2)))

		with self.assertRaises(TypeError) as context:
			_ = polygon.EdgeMidpoint(polygon.Points[0])

		self.assertEqual("Parameter 'edge' is not of type 'LineSegment2D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Point2D'."], context.exception.__notes__)

	def test_Polygon_EdgeMidpoint_NotAnEdge(self) -> None:
		"""An equal line segment isn't an edge of the polygon."""
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 2)))

		with self.assertRaises(ValueError) as context:
			_ = polygon.EdgeMidpoint(LineSegment2D(Point2D(0, 0), Point2D(4, 0)))

		self.assertEqual("Parameter 'edge' is not an edge of the polygon.", str(context.exception))
		self.assertListEqual(["Got line segment ((0, 0) → (4, 0))."], context.exception.__notes__)

	def test_Polygon_Move(self) -> None:
		polygon =  Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2)))
		centroid = polygon.Centroid
		midpoint = polygon.EdgeMidpoint(polygon.Segments[0])

		polygon.Move(Offset2D(10, 20))

		self.assertIs(centroid, polygon.Centroid)
		self.assertTupleEqual((12.0, 21.0), centroid.ToTuple())
		self.assertTupleEqual((12.0, 20.0), midpoint.ToTuple())

	def test_Polygon_MirrorX(self) -> None:
		polygon =  Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2)))
		midpoint = polygon.EdgeMidpoint(polygon.Segments[1])

		polygon.MirrorX(Alignment2D.MinX)

		self.assertIs(midpoint, polygon.EdgeMidpoint(polygon.Segments[1]))
		self.assertTupleEqual((-4.0, 1.0), midpoint.ToTuple())

	def test_Polygon_MirrorY(self) -> None:
		polygon =  Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2)))
		centroid = polygon.Centroid

		polygon.MirrorY(Alignment2D.MaxY)

		self.assertTupleEqual((2.0, 3.0), centroid.ToTuple())

	def test_Polygon_MirrorAt(self) -> None:
		polygon =  Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2)))
		centroid = polygon.Centroid

		polygon.MirrorAt(VerticalLine2D(5))

		self.assertIs(centroid, polygon.Centroid)
		self.assertTupleEqual((8.0, 1.0), centroid.ToTuple())

	def test_Polygon_Rotate(self) -> None:
		polygon =  Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2)))
		centroid = polygon.Centroid
		midpoint = polygon.EdgeMidpoint(polygon.Segments[1])

		polygon.Rotate(90, Point2D(0, 0))

		self.assertIs(centroid, polygon.Centroid)
		self.assertTupleEqual((-1.0, 2.0), centroid.ToTuple())
		self.assertTupleEqual((-1.0, 4.0), midpoint.ToTuple())

	def test_Polygon_Group(self) -> None:
		"""A group mirroring the polygon mirrors its derived points too."""
		polygon =  Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2)))
		centroid = polygon.Centroid
		group =    Group2D(children=(polygon, ))

		group.MirrorY(Alignment2D.MinY)

		self.assertIs(centroid, polygon.Centroid)
		self.assertTupleEqual((2.0, -1.0), centroid.ToTuple())

	def test_Polygon_Copy(self) -> None:
		polygon =  Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2)))
		centroid = polygon.Centroid

		polygonCopy = polygon.Copy()

		self.assertIsNone(polygonCopy._derivedElements)
		self.assertIsNot(centroid, polygonCopy.Centroid)
		self.assertIs(polygon, centroid.DerivedFrom)

	def test_Trapezium_Diagonals(self) -> None:
		trapezium = Trapezium(Point2D(0, 0), Point2D(6, 0), Point2D(4, 2), Point2D(2, 2))

		first, second = trapezium.Diagonals

		self.assertTupleEqual((first, second), trapezium.Diagonals)
		self.assertIs(trapezium, first.DerivedFrom)
		self.assertIs(trapezium, second.DerivedFrom)
		self.assertIsNone(first.Parent)
		self.assertTupleEqual(((0, 0), (4, 2)), first.ToTuple())
		self.assertTupleEqual(((6, 0), (2, 2)), second.ToTuple())
		self.assertIsNot(trapezium.Points[0], first.Start)

	def test_Trapezium_Diagonals_Disconnect(self) -> None:
		"""A diagonal moved on its own disconnects, the other one stays."""
		trapezium =     Trapezium(Point2D(0, 0), Point2D(6, 0), Point2D(4, 2), Point2D(2, 2))
		first, second = trapezium.Diagonals

		first.Move(Offset2D(1, 0))
		newFirst, newSecond = trapezium.Diagonals

		self.assertIsNone(first.DerivedFrom)
		self.assertIsNot(first, newFirst)
		self.assertIs(second, newSecond)
		self.assertTupleEqual(((0, 0), (4, 2)), newFirst.ToTuple())

	def test_Trapezium_Diagonal(self) -> None:
		"""The first and third corner share the first diagonal, the second and fourth corner the second one."""
		trapezium = Trapezium(Point2D(0, 0), Point2D(6, 0), Point2D(4, 2), Point2D(2, 2))
		first, second = trapezium.Diagonals
		corners =       trapezium.Points

		self.assertIs(first, trapezium.Diagonal(corners[0]))
		self.assertIs(second, trapezium.Diagonal(corners[1]))
		self.assertIs(first, trapezium.Diagonal(corners[2]))
		self.assertIs(second, trapezium.Diagonal(corners[3]))

	def test_Trapezium_Diagonal_None(self) -> None:
		trapezium = Trapezium(Point2D(0, 0), Point2D(6, 0), Point2D(4, 2), Point2D(2, 2))

		with self.assertRaises(ValueError) as context:
			_ = trapezium.Diagonal(None)

		self.assertEqual("Parameter 'corner' is None.", str(context.exception))

	def test_Trapezium_Diagonal_WrongType(self) -> None:
		trapezium = Trapezium(Point2D(0, 0), Point2D(6, 0), Point2D(4, 2), Point2D(2, 2))

		with self.assertRaises(TypeError) as context:
			_ = trapezium.Diagonal(0)

		self.assertEqual("Parameter 'corner' is not of type 'Point2D'.", str(context.exception))

	def test_Trapezium_Diagonal_NotACorner(self) -> None:
		"""An equal point isn't the corner: corners are compared by identity."""
		trapezium = Trapezium(Point2D(0, 0), Point2D(6, 0), Point2D(4, 2), Point2D(2, 2))

		with self.assertRaises(ValueError) as context:
			_ = trapezium.Diagonal(Point2D(0, 0))

		self.assertEqual("Parameter 'corner' is not a corner of the trapezium.", str(context.exception))

	def test_Trapezium_DiagonalIntersection(self) -> None:
		trapezium = Trapezium(Point2D(0, 0), Point2D(6, 0), Point2D(4, 2), Point2D(2, 2))

		intersection = trapezium.DiagonalIntersectionPoint

		self.assertIsInstance(intersection, DerivedPoint2D)
		self.assertIs(intersection, trapezium.DiagonalIntersectionPoint)
		self.assertIs(trapezium, intersection.DerivedFrom)
		self.assertTupleEqual((3.0, 1.5), intersection.ToTuple())

	def test_Trapezium_DiagonalIntersection_Concave(self) -> None:
		"""For a concave trapezium, the intersection lies on the extension of the diagonal outside the shape."""
		trapezium = Trapezium(Point2D(0, 0), Point2D(4, 0), Point2D(1, 1), Point2D(0, 4))

		self.assertTupleEqual((2.0, 2.0), trapezium.DiagonalIntersectionPoint.ToTuple())

	def test_Trapezium_MirrorAt(self) -> None:
		trapezium =    Trapezium(Point2D(0, 0), Point2D(6, 0), Point2D(4, 2), Point2D(2, 2))
		first, _ =     trapezium.Diagonals
		intersection = trapezium.DiagonalIntersectionPoint

		trapezium.MirrorAt(HorizontalLine2D(-1))

		self.assertIs(intersection, trapezium.DiagonalIntersectionPoint)
		self.assertTupleEqual((3.0, -3.5), intersection.ToTuple())
		self.assertTupleEqual(((0, -2), (4, -4)), first.ToTuple())

	def test_Rectangle_DiagonalIntersection(self) -> None:
		"""A rotated rectangle's diagonals intersect at a diagonal's midpoint, as the trapezium computes it."""
		corners =      ((0, 0), (4, 3), (-2, 11), (-6, 8))
		intersection = Rectangle(*(Point2D(x, y) for x, y in corners)).DiagonalIntersectionPoint
		general =      Trapezium.DiagonalIntersectionPoint.fget(Rectangle(*(Point2D(x, y) for x, y in corners)))

		self.assertTupleEqual((-1.0, 5.5), intersection.ToTuple())
		self.assertTrue(isclose(general.X, intersection.X))
		self.assertTrue(isclose(general.Y, intersection.Y))

	def test_Rectangle_Center(self) -> None:
		"""The center of a rectangle is the intersection point of its diagonals, the same derived point."""
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 3), Point2D(0, 3))

		center = rectangle.Center

		self.assertIs(center, rectangle.DiagonalIntersectionPoint)
		self.assertIs(rectangle, center.DerivedFrom)
		self.assertTupleEqual((2.0, 1.5), center.ToTuple())

	def test_Rectangle_Centroid(self) -> None:
		"""Centroid, diagonal intersection and center coincide in a rectangle: one derived point, no duplicate."""
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 3), Point2D(0, 3))

		self.assertIs(rectangle.Center, rectangle.Centroid)
		self.assertIs(rectangle.DiagonalIntersectionPoint, rectangle.Centroid)
		self.assertTupleEqual((2.0, 1.5), rectangle.Centroid.ToTuple())

	def test_Square_Centroid(self) -> None:
		square = Square(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2))

		self.assertIs(square.Center, square.Centroid)

	def test_Rectangle_Diagonals(self) -> None:
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 3), Point2D(0, 3))

		first, second = rectangle.Diagonals

		self.assertEqual(5.0, first.Length)
		self.assertEqual(5.0, second.Length)

	def test_Rectangle_Circumcircle(self) -> None:
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 3), Point2D(0, 3))

		circumcircle = rectangle.Circumcircle

		self.assertIs(circumcircle, rectangle.Circumcircle)
		self.assertIs(rectangle, circumcircle.DerivedFrom)
		self.assertTupleEqual((2.0, 1.5), circumcircle.Center.ToTuple())
		self.assertEqual(2.5, circumcircle.Radius)

	def test_Rectangle_Rotate(self) -> None:
		rectangle =    Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 3), Point2D(0, 3))
		center =       rectangle.Center
		circumcircle = rectangle.Circumcircle

		rectangle.Rotate(180, Point2D(0, 0))

		self.assertIs(circumcircle, rectangle.Circumcircle)
		self.assertTupleEqual((-2.0, -1.5), center.ToTuple())
		self.assertTupleEqual((-2.0, -1.5), circumcircle.Center.ToTuple())

	def test_Square_Incircle(self) -> None:
		square = Square(Point2D(0, 0), Point2D(4, 0), Point2D(4, 4), Point2D(0, 4))

		incircle = square.Incircle

		self.assertIs(incircle, square.Incircle)
		self.assertIs(square, incircle.DerivedFrom)
		self.assertTupleEqual((2.0, 2.0), incircle.Center.ToTuple())
		self.assertEqual(2.0, incircle.Radius)
		self.assertIsNot(incircle, square.Circumcircle)

	def test_Square_Move(self) -> None:
		square =   Square(Point2D(0, 0), Point2D(4, 0), Point2D(4, 4), Point2D(0, 4))
		incircle = square.Incircle

		square.Move(Offset2D(1, 1))

		self.assertIs(incircle, square.Incircle)
		self.assertTupleEqual((3.0, 3.0), incircle.Center.ToTuple())

	def test_Square_Layout(self) -> None:
		"""A square's incircle follows the polygon's, the trapezium's and the rectangle's derived elements."""
		square = Square(Point2D(0, 0), Point2D(4, 0), Point2D(4, 4), Point2D(0, 4))

		incircle = square.Incircle

		self.assertEqual(9, len(square._derivedElements))
		self.assertIs(incircle, square._derivedElements[8])

	def test_Rectangle_Layout(self) -> None:
		"""Centroid, center and diagonal intersection coincide in a rectangle and share the polygon's centroid index."""
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 3), Point2D(0, 3))

		center = rectangle.Center

		self.assertEqual(1, len(rectangle._derivedElements))
		self.assertIs(center, rectangle._derivedElements[0])

		circumcircle = rectangle.Circumcircle

		self.assertEqual(8, len(rectangle._derivedElements))
		self.assertIs(circumcircle, rectangle._derivedElements[7])

	def test_Parallelogram_Center(self) -> None:
		"""Centroid, center and diagonal intersection coincide in a parallelogram and share the centroid's index."""
		parallelogram = Parallelogram(Point2D(0, 0), Point2D(4, 0), Point2D(5, 2), Point2D(1, 2))

		center = parallelogram.Center

		self.assertIs(center, parallelogram.DiagonalIntersectionPoint)
		self.assertIs(center, parallelogram.Centroid)
		self.assertIs(parallelogram, center.DerivedFrom)
		self.assertEqual(1, len(parallelogram._derivedElements))
		self.assertTupleEqual((2.5, 1.0), center.ToTuple())

	def test_Rhombus_Diagonals(self) -> None:
		"""The diagonals of a rhombus are perpendicular."""
		rhombus = Rhombus(Point2D(0, 0), Point2D(2, 1), Point2D(3, 3), Point2D(1, 2))

		first, second = rhombus.Diagonals

		self.assertTupleEqual(((0, 0), (3, 3)), first.ToTuple())
		self.assertTupleEqual(((2, 1), (1, 2)), second.ToTuple())
		self.assertTrue(isclose(pi / 2, first.AngleTo(second)))

	def test_Rhombus_Incircle(self) -> None:
		rhombus = Rhombus(Point2D(0, 0), Point2D(2, 1), Point2D(3, 3), Point2D(1, 2))

		incircle = rhombus.Incircle

		self.assertIs(incircle, rhombus.Incircle)
		self.assertIs(rhombus, incircle.DerivedFrom)
		self.assertIs(incircle, rhombus._derivedElements[7])
		self.assertTupleEqual((1.5, 1.5), incircle.Center.ToTuple())
		self.assertTrue(isclose(3 / (2 * sqrt(5)), incircle.Radius))

	def test_Rhombus_Rotate(self) -> None:
		rhombus =  Rhombus(Point2D(0, 0), Point2D(2, 1), Point2D(3, 3), Point2D(1, 2))
		incircle = rhombus.Incircle

		rhombus.Rotate(180, Point2D(0, 0))

		self.assertIs(incircle, rhombus.Incircle)
		self.assertTupleEqual((-1.5, -1.5), incircle.Center.ToTuple())

	def test_Square_Circumcircle(self) -> None:
		"""A square's circumcircle is the regular polygon's, at the rectangle's index."""
		square = Square(Point2D(0, 0), Point2D(4, 0), Point2D(4, 4), Point2D(0, 4))

		circumcircle = square.Circumcircle

		self.assertIs(circumcircle, square.Circumcircle)
		self.assertIs(square, circumcircle.DerivedFrom)
		self.assertIs(circumcircle, square._derivedElements[7])
		self.assertTupleEqual((2.0, 2.0), circumcircle.Center.ToTuple())
		self.assertTrue(isclose(sqrt(32) / 2, circumcircle.Radius))

	def test_Square_Center(self) -> None:
		"""The regular polygon's center is the parallelogram's center: one derived point."""
		square = Square(Point2D(0, 0), Point2D(4, 0), Point2D(4, 4), Point2D(0, 4))

		center = square.Center

		self.assertIs(center, RegularPolygonMixin.Center.fget(square))
		self.assertIs(center, square.DiagonalIntersectionPoint)

	def test_EquilateralTriangle_Center(self) -> None:
		"""The center of an equilateral triangle is its centroid: one derived point."""
		triangle = EquilateralTriangle(Point2D(0, 0), Point2D(2, 0), Point2D(1, sqrt(3)))

		center = triangle.Center

		self.assertIsInstance(center, DerivedPoint2D)
		self.assertIs(center, triangle.Centroid)
		self.assertIs(triangle, center.DerivedFrom)
		self.assertTrue(isclose(1.0, center.X))
		self.assertTrue(isclose(sqrt(3) / 3, center.Y))

	def test_EquilateralTriangle_Layout(self) -> None:
		"""The regular polygon's circles take the triangle's indices."""
		triangle = EquilateralTriangle(Point2D(0, 0), Point2D(2, 0), Point2D(1, sqrt(3)))

		incircle =     triangle.Incircle
		circumcircle = triangle.Circumcircle

		self.assertIs(incircle, triangle._derivedElements[7])
		self.assertIs(circumcircle, triangle._derivedElements[8])

	def test_Kite_Diagonals(self) -> None:
		"""The diagonals of a kite are perpendicular."""
		kite = Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3))

		first, second = kite.Diagonals

		self.assertTupleEqual((first, second), kite.Diagonals)
		self.assertIs(kite, first.DerivedFrom)
		self.assertIs(kite, second.DerivedFrom)
		self.assertIs(first, kite._derivedElements[5])
		self.assertIs(second, kite._derivedElements[6])
		self.assertTupleEqual(((0, 0), (0, 5)), first.ToTuple())
		self.assertTupleEqual(((2, 3), (-2, 3)), second.ToTuple())
		self.assertTrue(isclose(pi / 2, first.AngleTo(second)))

	def test_Kite_Diagonal(self) -> None:
		"""The first and third corner share the first diagonal, the second and fourth corner the second one."""
		kite =          Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3))
		first, second = kite.Diagonals
		corners =       kite.Points

		self.assertIs(first, kite.Diagonal(corners[0]))
		self.assertIs(second, kite.Diagonal(corners[1]))
		self.assertIs(first, kite.Diagonal(corners[2]))
		self.assertIs(second, kite.Diagonal(corners[3]))

	def test_Kite_Diagonal_None(self) -> None:
		kite = Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3))

		with self.assertRaises(ValueError) as context:
			_ = kite.Diagonal(None)

		self.assertEqual("Parameter 'corner' is None.", str(context.exception))

	def test_Kite_Diagonal_WrongType(self) -> None:
		kite = Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3))

		with self.assertRaises(TypeError) as context:
			_ = kite.Diagonal(0)

		self.assertEqual("Parameter 'corner' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Kite_Diagonal_NotACorner(self) -> None:
		"""An equal point isn't the corner: corners are compared by identity."""
		kite = Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3))

		with self.assertRaises(ValueError) as context:
			_ = kite.Diagonal(Point2D(0, 0))

		self.assertEqual("Parameter 'corner' is not a corner of the kite.", str(context.exception))
		self.assertListEqual(["Got point (0, 0)."], context.exception.__notes__)

	def test_Kite_SymmetryAxis(self) -> None:
		"""Edges of the same length meet at the first and the third corner: the first diagonal is the axis."""
		kite = Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3))

		axis = kite.SymmetryAxis

		self.assertIs(kite.Diagonals[0], axis)
		self.assertTupleEqual(((0, 0), (0, 5)), axis.ToTuple())

	def test_Kite_SymmetryAxis_Second(self) -> None:
		"""Edges of the same length meet at the second and the fourth corner: the second diagonal is the axis."""
		kite = Kite(Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3), Point2D(0, 0))

		axis = kite.SymmetryAxis

		self.assertIs(kite.Diagonals[1], axis)
		self.assertTupleEqual(((0, 5), (0, 0)), axis.ToTuple())

	def test_Kite_DiagonalIntersection(self) -> None:
		"""The axis of symmetry bisects the other diagonal."""
		kite = Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3))

		intersection = kite.DiagonalIntersectionPoint

		self.assertIsInstance(intersection, DerivedPoint2D)
		self.assertIs(intersection, kite.DiagonalIntersectionPoint)
		self.assertIs(intersection, kite._derivedElements[7])
		self.assertIs(kite, intersection.DerivedFrom)
		self.assertTupleEqual((0.0, 3.0), intersection.ToTuple())

	def test_Kite_DiagonalIntersection_Second(self) -> None:
		kite = Kite(Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3), Point2D(0, 0))

		self.assertTupleEqual((0.0, 3.0), kite.DiagonalIntersectionPoint.ToTuple())

	def test_Kite_DiagonalIntersection_Dart(self) -> None:
		"""For a concave kite, the intersection lies on the extension of the axis outside the shape."""
		kite = Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 1), Point2D(-2, 3))

		self.assertTupleEqual((0.0, 3.0), kite.DiagonalIntersectionPoint.ToTuple())

	def test_Kite_Incircle(self) -> None:
		"""The center of the incircle is on the axis of symmetry, at the radius from each edge."""
		kite = Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3))

		incircle = kite.Incircle
		radius =   20 / (2 * sqrt(13) + 2 * sqrt(8))

		self.assertIs(incircle, kite.Incircle)
		self.assertIs(kite, incircle.DerivedFrom)
		self.assertIs(incircle, kite._derivedElements[8])
		self.assertTrue(isclose(radius, incircle.Radius))
		self.assertEqual(0.0, incircle.Center.X)
		self.assertTrue(isclose(radius, (5 - incircle.Center.Y) / sqrt(2)))
		self.assertTrue(isclose(radius, 2 * incircle.Center.Y / sqrt(13)))

	def test_Kite_Incircle_SecondAxis(self) -> None:
		kite = Kite(Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3), Point2D(0, 0))

		incircle = kite.Incircle

		self.assertEqual(0.0, incircle.Center.X)
		self.assertTrue(isclose(20 / (2 * sqrt(13) + 2 * sqrt(8)), incircle.Radius))

	def test_Kite_Incircle_Rhombus(self) -> None:
		"""The incircle of a rhombus' corners as a kite is the rhombus' incircle."""
		kite =    Kite(Point2D(0, 0), Point2D(2, 1), Point2D(3, 3), Point2D(1, 2))
		rhombus = Rhombus(Point2D(0, 0), Point2D(2, 1), Point2D(3, 3), Point2D(1, 2))

		self.assertTrue(isclose(rhombus.Incircle.Radius, kite.Incircle.Radius))
		self.assertTrue(isclose(rhombus.Incircle.Center.X, kite.Incircle.Center.X))
		self.assertTrue(isclose(rhombus.Incircle.Center.Y, kite.Incircle.Center.Y))

	def test_Kite_Incircle_Dart(self) -> None:
		kite = Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 1), Point2D(-2, 3))

		with self.assertRaises(InvalidOperationError) as context:
			_ = kite.Incircle

		self.assertEqual("Kite is concave, a dart.", str(context.exception))
		self.assertListEqual(["No circle inside a dart touches all four edges."], context.exception.__notes__)

	def test_Kite_IsConcave(self) -> None:
		kite = Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3))

		self.assertFalse(kite.IsConcave)

	def test_Kite_IsConcave_Dart(self) -> None:
		"""The reflex angle is at the first corner, or at the third corner."""
		dart =        Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 1), Point2D(-2, 3))
		reverseDart = Kite(Point2D(0, 1), Point2D(-2, 3), Point2D(0, 0), Point2D(2, 3))

		self.assertTrue(dart.IsConcave)
		self.assertTrue(reverseDart.IsConcave)

	def test_Kite_Move(self) -> None:
		kite =         Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3))
		axis =         kite.SymmetryAxis
		intersection = kite.DiagonalIntersectionPoint

		kite.Move(Offset2D(1, 1))

		self.assertIs(axis, kite.SymmetryAxis)
		self.assertTupleEqual(((1, 1), (1, 6)), axis.ToTuple())
		self.assertTupleEqual((1.0, 4.0), intersection.ToTuple())

	def test_RegularPolygon_Circles(self) -> None:
		"""The circles of a hexagon are centered on its center."""
		polygon = RegularPolygon.FromCenter(Point2D(1, 2), 6, 2)

		incircle =     polygon.Incircle
		circumcircle = polygon.Circumcircle

		self.assertIs(incircle, polygon.Incircle)
		self.assertIs(circumcircle, polygon.Circumcircle)
		self.assertIs(polygon, incircle.DerivedFrom)
		self.assertIs(polygon, circumcircle.DerivedFrom)
		self.assertTrue(isclose(sqrt(3), incircle.Radius))
		self.assertTrue(isclose(2.0, circumcircle.Radius))
		self.assertTrue(isclose(1.0, circumcircle.Center.X))
		self.assertTrue(isclose(2.0, circumcircle.Center.Y))

	def test_RegularPolygon_Center(self) -> None:
		"""The center of a regular polygon is its centroid: one derived point."""
		polygon = RegularPolygon((Point2D(1, 0), Point2D(0, 1), Point2D(-1, 0), Point2D(0, -1)))

		center = polygon.Center

		self.assertIs(center, polygon.Centroid)
		self.assertTupleEqual((0.0, 0.0), center.ToTuple())

	def test_RegularPolygon_Layout(self) -> None:
		"""The circles follow the centroid, the edges' midpoints follow the circles."""
		polygon = RegularPolygon((Point2D(1, 0), Point2D(0, 1), Point2D(-1, 0), Point2D(0, -1)))

		center =       polygon.Center
		incircle =     polygon.Incircle
		circumcircle = polygon.Circumcircle
		midpoint =     polygon.EdgeMidpoint(polygon.Segments[3])

		self.assertEqual(7, len(polygon._derivedElements))
		self.assertIs(center, polygon._derivedElements[0])
		self.assertIs(incircle, polygon._derivedElements[1])
		self.assertIs(circumcircle, polygon._derivedElements[2])
		self.assertIs(midpoint, polygon._derivedElements[6])

	def test_RegularPolygon_Rotate(self) -> None:
		polygon =  RegularPolygon((Point2D(1, 0), Point2D(0, 1), Point2D(-1, 0), Point2D(0, -1)))
		incircle = polygon.Incircle

		polygon.Rotate(90, Point2D(1, 0))

		self.assertIs(incircle, polygon.Incircle)
		self.assertTupleEqual((1.0, -1.0), incircle.Center.ToTuple())

	def test_Ellipse_Foci(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 5, 3)

		first, second = ellipse.Foci

		self.assertIsInstance(first, DerivedPoint2D)
		self.assertTupleEqual((first, second), ellipse.Foci)
		self.assertIs(ellipse, first.DerivedFrom)
		self.assertIs(ellipse, second.DerivedFrom)
		self.assertTupleEqual((5.0, 2.0), first.ToTuple())
		self.assertTupleEqual((-3.0, 2.0), second.ToTuple())

	def test_Ellipse_Focus(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 5, 3)

		self.assertIs(ellipse.Foci[0], ellipse.Focus(0))
		self.assertIs(ellipse.Foci[1], ellipse.Focus(1))

	def test_Ellipse_Focus_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Ellipse(Point2D(1, 2), 5, 3).Focus(None)

		self.assertEqual("Parameter 'index' is None.", str(context.exception))

	def test_Ellipse_Focus_WrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Ellipse(Point2D(1, 2), 5, 3).Focus(1.0)

		self.assertEqual("Parameter 'index' is not of type 'int'.", str(context.exception))

	def test_Ellipse_Focus_OutOfRange(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Ellipse(Point2D(1, 2), 5, 3).Focus(2)

		self.assertEqual("Parameter 'index' is out of range 0..1.", str(context.exception))

	def test_Ellipse_Foci_SecondAxis(self) -> None:
		"""With the larger second radius, the foci lie on the second axis, turned by +90 degrees."""
		ellipse = Ellipse(Point2D(0, 0), 3, 5)

		first, second = ellipse.Foci

		self.assertTupleEqual((0.0, 4.0), first.ToTuple())
		self.assertTupleEqual((0.0, -4.0), second.ToTuple())

	def test_Ellipse_Foci_Direction(self) -> None:
		ellipse = Ellipse(Point2D(0, 0), 5, 3, direction=Vector2D(0, 1))

		first, second = ellipse.Foci

		self.assertTupleEqual((0, 4.0), first.ToTuple())
		self.assertTupleEqual((0, -4.0), second.ToTuple())

	def test_Ellipse_Foci_EqualRadii(self) -> None:
		"""An ellipse with equal radii has both foci at its center, as two points."""
		ellipse = Ellipse(Point2D(1, 2), 3, 3)

		first, second = ellipse.Foci

		self.assertIsNot(first, second)
		self.assertTupleEqual((1.0, 2.0), first.ToTuple())
		self.assertTupleEqual((1.0, 2.0), second.ToTuple())

	def test_Ellipse_Move(self) -> None:
		ellipse =       Ellipse(Point2D(1, 2), 5, 3)
		first, second = ellipse.Foci

		ellipse.Move(Offset2D(10, 0))

		self.assertTupleEqual((first, second), ellipse.Foci)
		self.assertTupleEqual((15.0, 2.0), first.ToTuple())
		self.assertTupleEqual((7.0, 2.0), second.ToTuple())

	def test_Ellipse_MirrorX(self) -> None:
		ellipse =  Ellipse(Point2D(1, 2), 5, 3)
		first, _ = ellipse.Foci

		ellipse.MirrorX(Alignment2D.MinX)

		self.assertTupleEqual((-13.0, 2.0), first.ToTuple())

	def test_Ellipse_MirrorY(self) -> None:
		ellipse =  Ellipse(Point2D(1, 2), 5, 3)
		first, _ = ellipse.Foci

		ellipse.MirrorY(Alignment2D.MinY, -1)

		self.assertTupleEqual((5.0, -6.0), first.ToTuple())

	def test_Ellipse_Rotate(self) -> None:
		ellipse =       Ellipse(Point2D(1, 2), 5, 3)
		first, second = ellipse.Foci

		ellipse.Rotate(90, Point2D(0, 0))

		self.assertTupleEqual((first, second), ellipse.Foci)
		self.assertTupleEqual((-2.0, 5.0), first.ToTuple())
		self.assertTupleEqual((-2.0, -3.0), second.ToTuple())

	def test_Ellipse_Copy(self) -> None:
		ellipse =  Ellipse(Point2D(1, 2), 5, 3)
		first, _ = ellipse.Foci

		ellipseCopy = ellipse.Copy()

		self.assertIsNone(ellipseCopy._derivedElements)
		self.assertIsNot(first, ellipseCopy.Foci[0])


class CrossingEdges(Testcase):
	def test_BowTie(self) -> None:
		corners = (Point2D(0, 0), Point2D(2, 2), Point2D(2, 0), Point2D(0, 2))

		with self.assertRaises(CrossingEdgesError) as context:
			_ = Polygon(corners, copyPoints=False)

		self.assertEqual("Polygon has crossing edges.", str(context.exception))
		self.assertListEqual(["Got edges ((0, 0) → (2, 2)) and ((2, 0) → (0, 2))."], context.exception.__notes__)
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual(
			"Parameter 'points' describes edges crossing or touching each other.",
			str(context.exception.__cause__)
		)
		self.assertIsNone(corners[0].Parent)

	def test_TouchingCorner(self) -> None:
		"""The corner (3, 0) lies on the first edge."""
		with self.assertRaises(CrossingEdgesError) as context:
			_ = Polygon((Point2D(0, 0), Point2D(6, 0), Point2D(6, 4), Point2D(3, 0), Point2D(0, 4)))

		self.assertEqual("Polygon has crossing edges.", str(context.exception))
		self.assertListEqual(["Got edges ((0, 0) → (6, 0)) and ((6, 4) → (3, 0))."], context.exception.__notes__)

	def test_SamePosition(self) -> None:
		"""A figure eight with its crossing given twice: two corners at the same position touch each other."""
		with self.assertRaises(CrossingEdgesError) as context:
			_ = Polygon((Point2D(0, 0), Point2D(2, 2), Point2D(4, 0), Point2D(4, 4), Point2D(2, 2), Point2D(0, 4)))

		self.assertEqual("Polygon has crossing edges.", str(context.exception))
		self.assertListEqual(["Got edges ((0, 0) → (2, 2)) and ((4, 4) → (2, 2))."], context.exception.__notes__)

	def test_BackTracking(self) -> None:
		"""The second edge runs back along the first one."""
		with self.assertRaises(CrossingEdgesError) as context:
			_ = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 0), Point2D(2, 3)))

		self.assertEqual("Polygon has overlapping edges.", str(context.exception))
		self.assertListEqual(["Got edges ((0, 0) → (4, 0)) and ((4, 0) → (2, 0))."], context.exception.__notes__)
		self.assertEqual(
			"Parameter 'points' describes edges running back along each other.",
			str(context.exception.__cause__)
		)

	def test_Collinear(self) -> None:
		"""Three corners on one line: the closing edge runs back along the others."""
		with self.assertRaises(CrossingEdgesError) as context:
			_ = Polygon((Point2D(0, 0), Point2D(2, 0), Point2D(4, 0)))

		self.assertEqual("Polygon has overlapping edges.", str(context.exception))
		self.assertListEqual(["Got edges ((2, 0) → (4, 0)) and ((4, 0) → (0, 0))."], context.exception.__notes__)

	def test_Concave(self) -> None:
		"""A concave polygon has no crossing edges."""
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 1), Point2D(1, 1), Point2D(1, 3), Point2D(0, 3)))

		self.assertEqual(6, len(polygon.Segments))

	def test_Trapezium(self) -> None:
		"""A trapezium is a polygon, so its edges must not cross either."""
		with self.assertRaises(CrossingEdgesError) as context:
			_ = Trapezium(Point2D(0, 0), Point2D(4, 4), Point2D(4, 0), Point2D(0, 4))

		self.assertEqual("Polygon has crossing edges.", str(context.exception))
		self.assertListEqual(["Got edges ((0, 0) → (4, 4)) and ((4, 0) → (0, 4))."], context.exception.__notes__)

	def test_Error(self) -> None:
		self.assertTrue(issubclass(CrossingEdgesError, Cartesian2DError))


class CircleConstructors(Testcase):
	def test_FromPoints(self) -> None:
		first = Point2D(0, 0)

		circle = Circle.FromPoints((first, Point2D(2, 0), Point2D(1, 1)))

		self.assertIs(Circle, type(circle))
		self.assertTupleEqual((1.0, 0.0), circle.Center.ToTuple())
		self.assertEqual(1.0, circle.Radius)
		self.assertIs(circle, circle.Center.Parent)
		self.assertIsNone(first.Parent)

	def test_FromPoints_RightTriangle(self) -> None:
		"""The center of a right triangle's circumcircle is the midpoint of its hypotenuse."""
		circle = Circle.FromPoints((Point2D(0, 0), Point2D(4, 0), Point2D(0, 3)))

		self.assertTupleEqual((2.0, 1.5), circle.Center.ToTuple())
		self.assertEqual(2.5, circle.Radius)

	def test_FromPoints_FourPoints(self) -> None:
		circle = Circle.FromPoints((Point2D(0, 0), Point2D(2, 0), Point2D(1, 1), Point2D(1, -1)))

		self.assertTupleEqual((1.0, 0.0), circle.Center.ToTuple())
		self.assertEqual(1.0, circle.Radius)

	def test_FromPoints_FivePoints(self) -> None:
		circle = Circle.FromPoints((Point2D(5, 0), Point2D(0, 5), Point2D(-5, 0), Point2D(3, 4), Point2D(-4, -3)))

		self.assertAlmostEqual(0, circle.Center.X)
		self.assertAlmostEqual(0, circle.Center.Y)
		self.assertEqual(5.0, circle.Radius)

	def test_FromPoints_Generator(self) -> None:
		circle = Circle.FromPoints(Point2D(x, y) for x, y in ((0, 0), (4, 0), (0, 3)))

		self.assertTupleEqual((2.0, 1.5), circle.Center.ToTuple())

	def test_FromPoints_Data(self) -> None:
		group = Group2D()
		value = object()

		circle = Circle.FromPoints(
			(Point2D(0, 0), Point2D(2, 0), Point2D(1, 1)), value=value, keyValuePairs={"layer": 1}, parent=group
		)

		self.assertIs(value, circle.Value)
		self.assertEqual(1, circle["layer"])
		self.assertTupleEqual((circle, ), group.Children)

	def test_FromPoints_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle.FromPoints(None)

		self.assertEqual("Parameter 'points' is None.", str(context.exception))

	def test_FromPoints_Element(self) -> None:
		"""An element iterates its key-value-pairs, so it isn't an iterable of elements."""
		with self.assertRaises(TypeError) as context:
			_ = Circle.FromPoints(LineSegment2D(Point2D(0, 0), Point2D(1, 1)))

		self.assertEqual("Parameter 'points' is a single element, not an iterable of elements.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.LineSegment2D'."], context.exception.__notes__)

	def test_FromPoints_Int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Circle.FromPoints(3)

		self.assertEqual("Parameter 'points' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_FromPoints_ElementNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle.FromPoints((Point2D(0, 0), None, Point2D(1, 1)))

		self.assertEqual("An element of parameter 'points' is None.", str(context.exception))

	def test_FromPoints_ElementTuple(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Circle.FromPoints((Point2D(0, 0), Point2D(2, 0), (1, 1)))

		self.assertEqual("An element of parameter 'points' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_FromPoints_Empty(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle.FromPoints(())

		self.assertEqual("Parameter 'points' has fewer than 3 points.", str(context.exception))
		self.assertListEqual(["Got 0 points."], context.exception.__notes__)

	def test_FromPoints_TwoPoints(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle.FromPoints((Point2D(0, 0), Point2D(2, 0)))

		self.assertEqual("Parameter 'points' has fewer than 3 points.", str(context.exception))
		self.assertListEqual(["Got 2 points."], context.exception.__notes__)

	def test_FromPoints_SamePosition01(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle.FromPoints((Point2D(0, 0), Point2D(0, 0), Point2D(1, 1)))

		self.assertEqual(
			"Two of the first three points of parameter 'points' are at the same position.",
			str(context.exception)
		)
		self.assertListEqual(["Got point (0, 0) at index 0 and 1."], context.exception.__notes__)

	def test_FromPoints_SamePosition12(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle.FromPoints((Point2D(0, 0), Point2D(2, 0), Point2D(2, 0)))

		self.assertEqual(
			"Two of the first three points of parameter 'points' are at the same position.",
			str(context.exception)
		)
		self.assertListEqual(["Got point (2, 0) at index 1 and 2."], context.exception.__notes__)

	def test_FromPoints_Collinear(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle.FromPoints((Point2D(0, 0), Point2D(1, 1), Point2D(3, 3), Point2D(4, 4)))

		self.assertEqual("The first three points of parameter 'points' are on one line.", str(context.exception))
		self.assertListEqual(["Got points (0, 0), (1, 1) and (3, 3)."], context.exception.__notes__)

	def test_FromPoints_OffCircle(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle.FromPoints((Point2D(0, 0), Point2D(2, 0), Point2D(1, 1), Point2D(3, 0)))

		self.assertEqual(
			"Parameter 'points' has points, which aren't on the circle through the first three points.",
			str(context.exception)
		)
		self.assertListEqual(
			["Got point (3, 0) at index 3 with distance 2.0 to the center, while the radius is 1.0."],
			context.exception.__notes__
		)

	def test_FromPoints_OffCircle_Several(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle.FromPoints((Point2D(0, 0), Point2D(2, 0), Point2D(1, 1), Point2D(3, 0), Point2D(1, -1), Point2D(1, 3)))

		self.assertEqual(
			"Parameter 'points' has points, which aren't on the circle through the first three points.",
			str(context.exception)
		)
		self.assertListEqual(
			[
				"Got point (3, 0) at index 3 with distance 2.0 to the center, while the radius is 1.0.",
				"Got point (1, 3) at index 5 with distance 3.0 to the center, while the radius is 1.0."
			],
			context.exception.__notes__
		)

	def test_FromChord(self) -> None:
		"""The circle passes (2, 1) above the chord's midpoint: center (2, -1.5), radius 2.5."""
		start = Point2D(0, 0)

		circle = Circle.FromChord(start, Point2D(4, 0), 1)

		self.assertIs(Circle, type(circle))
		self.assertTupleEqual((2.0, -1.5), circle.Center.ToTuple())
		self.assertEqual(2.5, circle.Radius)
		self.assertIs(circle, circle.Center.Parent)
		self.assertIsNone(start.Parent)

	def test_FromChord_Negative(self) -> None:
		"""A negative height is on the right of the chord: the circle passes (2, -1)."""
		circle = Circle.FromChord(Point2D(0, 0), Point2D(4, 0), -1)

		self.assertTupleEqual((2.0, 1.5), circle.Center.ToTuple())
		self.assertEqual(2.5, circle.Radius)

	def test_FromChord_ChordPosition(self) -> None:
		"""The root point (1, 0) at a quarter of the chord; the circle passes (1, 1): center (2, -1)."""
		circle = Circle.FromChord(Point2D(0, 0), Point2D(4, 0), 1, 0.25)

		self.assertTupleEqual((2.0, -1.0), circle.Center.ToTuple())
		self.assertTrue(isclose(sqrt(5), circle.Radius))

	def test_FromChord_Arc(self) -> None:
		"""The circle of an arc with the same chord and height."""
		arc = ArcSegment2D(Point2D(0, 0), Point2D(4, 2), chordPosition=0.3, height=1.5)

		circle = Circle.FromChord(Point2D(0, 0), Point2D(4, 2), 1.5, 0.3)

		self.assertTupleEqual(arc.Center.ToTuple(), circle.Center.ToTuple())
		self.assertEqual(arc.Radius, circle.Radius)

	def test_FromChord_Data(self) -> None:
		group = Group2D()

		circle = Circle.FromChord(Point2D(0, 0), Point2D(4, 0), 1, value=1, keyValuePairs={"layer": 1}, parent=group)

		self.assertEqual(1, circle.Value)
		self.assertEqual(1, circle["layer"])
		self.assertIs(group, circle.Parent)

	def test_FromChord_StartNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle.FromChord(None, Point2D(4, 0), 1)

		self.assertEqual("Parameter 'start' is None.", str(context.exception))

	def test_FromChord_EndStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Circle.FromChord(Point2D(0, 0), "4, 0", 1)

		self.assertEqual("Parameter 'end' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_FromChord_NoChord(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle.FromChord(Point2D(1, 2), Point2D(1, 2), 1)

		self.assertEqual("Parameter 'end' is at the position of parameter 'start'.", str(context.exception))
		self.assertListEqual(["Got point (1, 2)."], context.exception.__notes__)

	def test_FromChord_HeightNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle.FromChord(Point2D(0, 0), Point2D(4, 0), None)

		self.assertEqual("Parameter 'height' is None.", str(context.exception))

	def test_FromChord_HeightStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Circle.FromChord(Point2D(0, 0), Point2D(4, 0), "1")

		self.assertEqual("Parameter 'height' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_FromChord_HeightZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle.FromChord(Point2D(0, 0), Point2D(4, 0), 0)

		self.assertEqual("Parameter 'height' is 0.", str(context.exception))

	def test_FromChord_ChordPositionNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle.FromChord(Point2D(0, 0), Point2D(4, 0), 1, None)

		self.assertEqual("Parameter 'chordPosition' is None.", str(context.exception))

	def test_FromChord_ChordPositionStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Circle.FromChord(Point2D(0, 0), Point2D(4, 0), 1, "0.5")

		self.assertEqual("Parameter 'chordPosition' is not of type 'float'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_FromChord_ChordPositionRange(self) -> None:
		for chordPosition in (-0.25, 1.5):
			with self.subTest(chordPosition=chordPosition):
				with self.assertRaises(ValueError) as context:
					_ = Circle.FromChord(Point2D(0, 0), Point2D(4, 0), 1, chordPosition)

				self.assertEqual("Parameter 'chordPosition' is out of range 0..1.", str(context.exception))
				self.assertListEqual([f"Got value '{chordPosition}'."], context.exception.__notes__)


class CircularSectors(Testcase):
	def test_CircularSector(self) -> None:
		sector = CircularSector(Point2D(1, 2), 3, Angle.FromDegrees(30), Angle.FromDegrees(90))

		self.assertIsInstance(sector, CircularArcGeometry2D)
		self.assertIsInstance(sector, EllipticalGeometry2D)
		self.assertIsInstance(sector, ArcAnglesMixin)
		self.assertTupleEqual((1, 2), sector.Center.ToTuple())
		self.assertIs(sector, sector.Center.Parent)
		self.assertEqual(3, sector.Radius)
		self.assertEqual(Angle.FromDegrees(30), sector.StartAngle)
		self.assertEqual(Angle.FromDegrees(90), sector.SweepAngle)
		self.assertEqual(Angle.FromDegrees(120), sector.EndAngle)

	def test_CircularSector_StartAngleNormalized(self) -> None:
		quarter =  Angle.FromDegrees(90)
		negative = CircularSector(Point2D(0, 0), 1, Angle.FromDegrees(-90), quarter)
		large =    CircularSector(Point2D(0, 0), 1, Angle.FromDegrees(450), quarter)
		wrapping = CircularSector(Point2D(0, 0), 1, Angle.FromDegrees(300), quarter)

		self.assertEqual(Angle.FromDegrees(270), negative.StartAngle)
		self.assertEqual(Angle.FromDegrees(90), large.StartAngle)
		self.assertEqual(Angle.FromDegrees(30), wrapping.EndAngle)

	def test_CircularArcGeometry2D(self) -> None:
		with self.assertRaises(AbstractClassError) as context:
			_ = CircularArcGeometry2D(Point2D(1, 2), 3, 0, 90)

		self.assertEqual(
			"Class 'CircularArcGeometry2D' is abstract. The following methods: 'BoundingBox', 'Outline', 'Area', "
			"'Perimeter' need to be overridden in a derived class.",
			str(context.exception)
		)

	def test_Slots(self) -> None:
		"""The angles are slots of the mixin, the radius and the derived elements slots of the base-class."""
		slots = ("_radius", "_startAngle", "_sweepAngle", "_derivedElements")

		self.assertTupleEqual(slots, CircularArcGeometry2D.__slots__)
		self.assertTupleEqual((), CircularSector.__slots__)

		class LabeledSector(CircularSector, metaclass=ExtendedType, slots=True):
			_label: str

		sector = LabeledSector(Point2D(1, 2), 3, Angle.FromDegrees(0), Angle.FromDegrees(90))

		self.assertTupleEqual(("_label", ), LabeledSector.__slots__)
		self.assertFalse(hasattr(sector, "__dict__"))

	def test_copyPoints(self) -> None:
		center = Point2D(1, 2)

		sector = CircularSector(center, 3, Angle.FromDegrees(0), Angle.FromDegrees(90), copyPoints=False)

		self.assertIs(center, sector.Center)
		self.assertIs(sector, center.Parent)

	def test_CenterOwned(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		with self.assertRaises(AlreadyOwnedError):
			_ = CircularSector(circle.Center, 3, Angle.FromDegrees(0), Angle.FromDegrees(90), copyPoints=False)

		self.assertIs(circle, circle.Center.Parent)

	def test_CenterStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = CircularSector("1, 2", 3, Angle.FromDegrees(0), Angle.FromDegrees(90))

		self.assertEqual("Parameter 'center' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_RadiusNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CircularSector(Point2D(1, 2), None, Angle.FromDegrees(0), Angle.FromDegrees(90))

		self.assertEqual("Parameter 'radius' is None.", str(context.exception))

	def test_RadiusStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = CircularSector(Point2D(1, 2), "3", Angle.FromDegrees(0), Angle.FromDegrees(90))

		self.assertEqual("Parameter 'radius' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_RadiusZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CircularSector(Point2D(1, 2), 0, Angle.FromDegrees(0), Angle.FromDegrees(90))

		self.assertEqual("Parameter 'radius' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '0'."], context.exception.__notes__)

	def test_StartAngleNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CircularSector(Point2D(1, 2), 3, None, Angle.FromDegrees(90))

		self.assertEqual("Parameter 'startAngle' is None.", str(context.exception))

	def test_StartAngleStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = CircularSector(Point2D(1, 2), 3, "0", Angle.FromDegrees(90))

		self.assertEqual("Parameter 'startAngle' is not of type 'Angle'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_SweepAngleNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CircularSector(Point2D(1, 2), 3, Angle.FromDegrees(0), None)

		self.assertEqual("Parameter 'sweepAngle' is None.", str(context.exception))

	def test_SweepAngleStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = CircularSector(Point2D(1, 2), 3, Angle.FromDegrees(0), "90")

		self.assertEqual("Parameter 'sweepAngle' is not of type 'Angle'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_SweepAngleOutOfRange(self) -> None:
		for sweepAngle in (0, -90, 360, 450.5):
			with self.subTest(sweepAngle=sweepAngle):
				with self.assertRaises(ValueError) as context:
					_ = CircularSector(Point2D(1, 2), 3, Angle.FromDegrees(0), Angle.FromDegrees(sweepAngle))

				self.assertEqual(
					"Parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.",
					str(context.exception)
				)
				self.assertListEqual([f"Got angle '{sweepAngle}°'."], context.exception.__notes__)

	def test_Measurements(self) -> None:
		sector = CircularSector(Point2D(1, 2), 2, Angle.FromDegrees(30), Angle.FromDegrees(90))

		self.assertAlmostEqual(pi, sector.ArcLength)
		self.assertAlmostEqual(pi, sector.Area)
		self.assertAlmostEqual(pi + 4, sector.Perimeter)

	def test_Arc(self) -> None:
		sector = CircularSector(Point2D(1, 2), 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		arc = sector.Arc

		self.assertIsInstance(arc, ArcSegment2D)
		self.assertIs(arc, sector.Arc)
		self.assertIs(sector, arc.DerivedFrom)
		self.assertIsNone(arc.Parent)
		self.assertTupleEqual((3, 2), arc.Start.ToTuple())
		self.assertTupleEqual((1, 4), arc.End.ToTuple())
		self.assertIs(SweepDirection.Counterclockwise, arc.Direction)
		self.assertAlmostEqual(sector.ArcLength, arc.Length)

	def test_Chord(self) -> None:
		sector = CircularSector(Point2D(1, 2), 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		chord = sector.Chord

		self.assertIsInstance(chord, LineSegment2D)
		self.assertIs(chord, sector.Chord)
		self.assertIs(sector, chord.DerivedFrom)
		self.assertTupleEqual((3, 2), chord.Start.ToTuple())
		self.assertTupleEqual((1, 4), chord.End.ToTuple())

	def test_Centroid(self) -> None:
		sector = CircularSector(Point2D(1, 2), 3, Angle.FromDegrees(0), Angle.FromDegrees(180))

		centroid = sector.Centroid

		self.assertIsInstance(centroid, DerivedPoint2D)
		self.assertIs(centroid, sector.Centroid)
		self.assertIs(sector, centroid.DerivedFrom)
		self.assertEqual(1, centroid.X)
		self.assertAlmostEqual(2 + 4 / pi, centroid.Y)

	def test_DerivedElements(self) -> None:
		sector = CircularSector(Point2D(1, 2), 3, Angle.FromDegrees(0), Angle.FromDegrees(90))

		centroid = sector.Centroid
		arc =      sector.Arc
		chord =    sector.Chord

		self.assertListEqual([arc, chord, centroid], sector._derivedElements)

	def test_BoundingBox(self) -> None:
		sector = CircularSector(Point2D(0, 0), 2, Angle.FromDegrees(45), Angle.FromDegrees(90))

		box = sector.BoundingBox

		self.assertAlmostEqual(-sqrt(2), box.MinX)
		self.assertEqual(0, box.MinY)
		self.assertAlmostEqual(sqrt(2), box.MaxX)
		self.assertEqual(2, box.MaxY)

	def test_BoundingBox_Large(self) -> None:
		sector = CircularSector(Point2D(1, 2), 2, Angle.FromDegrees(0), Angle.FromDegrees(270))

		box = sector.BoundingBox

		self.assertTupleEqual((-1, 0, 3, 4), (box.MinX, box.MinY, box.MaxX, box.MaxY))

	def test_BoundingBox_Small(self) -> None:
		"""A sector passing no axis point is bounded by its center and its arc's end points."""
		sector = CircularSector(Point2D(0, 0), 2, Angle.FromDegrees(0), Angle.FromDegrees(45))

		box = sector.BoundingBox

		self.assertTupleEqual((0, 0, 2), (box.MinX, box.MinY, box.MaxX))
		self.assertAlmostEqual(sqrt(2), box.MaxY)

	def test_Move(self) -> None:
		sector =   CircularSector(Point2D(1, 2), 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		arc =      sector.Arc
		centroid = sector.Centroid

		sector.Move(Offset2D(10, 20))

		self.assertTupleEqual((11, 22), sector.Center.ToTuple())
		self.assertIs(arc, sector.Arc)
		self.assertTupleEqual((13, 22), arc.Start.ToTuple())
		self.assertAlmostEqual(11 + 8 / (3 * pi), centroid.X)

	def test_MirrorX(self) -> None:
		sector = CircularSector(Point2D(1, 2), 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		chord =  sector.Chord

		sector.MirrorX()

		self.assertTupleEqual((3, 2), sector.Center.ToTuple())
		self.assertEqual(Angle.FromDegrees(90), sector.StartAngle)
		self.assertEqual(Angle.FromDegrees(90), sector.SweepAngle)
		self.assertTupleEqual((1, 2), chord.Start.ToTuple())
		self.assertTupleEqual((3, 4), chord.End.ToTuple())

	def test_MirrorY(self) -> None:
		sector = CircularSector(Point2D(1, 2), 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		sector.MirrorY()

		self.assertTupleEqual((1, 4), sector.Center.ToTuple())
		self.assertEqual(Angle.FromDegrees(270), sector.StartAngle)
		self.assertEqual(Angle.FromDegrees(90), sector.SweepAngle)

	def test_MirrorAt(self) -> None:
		sector = CircularSector(Point2D(0, 0), 2, Angle.FromDegrees(0), Angle.FromDegrees(30))

		sector.MirrorAt(Line2D.FromPoints(Point2D(0, 0), Point2D(1, 1)))

		self.assertTrue(Angle.FromDegrees(60).IsClose(sector.StartAngle))
		self.assertEqual(Angle.FromDegrees(30), sector.SweepAngle)

	def test_Rotate(self) -> None:
		sector =   CircularSector(Point2D(1, 0), 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		centroid = sector.Centroid

		sector.Rotate(90, Point2D(0, 0))

		self.assertTupleEqual((0, 1), sector.Center.ToTuple())
		self.assertEqual(Angle.FromDegrees(90), sector.StartAngle)
		self.assertIs(centroid, sector.Centroid)
		self.assertAlmostEqual(-8 / (3 * pi), centroid.X)

	def test_Copy(self) -> None:
		sector = CircularSector(
			Point2D(1, 2),
			2,
			Angle.FromDegrees(30),
			Angle.FromDegrees(90),
			value="pie",
			keyValuePairs={"layer": 1}
		)
		_ = sector.Arc

		sectorCopy = sector.Copy()

		self.assertIsInstance(sectorCopy, CircularSector)
		self.assertIsNot(sector.Center, sectorCopy.Center)
		self.assertIs(sectorCopy, sectorCopy.Center.Parent)
		self.assertTupleEqual((1, 2, 2), (sectorCopy.Center.X, sectorCopy.Center.Y, sectorCopy.Radius))
		self.assertEqual(Angle.FromDegrees(30), sectorCopy.StartAngle)
		self.assertEqual(Angle.FromDegrees(90), sectorCopy.SweepAngle)
		self.assertEqual("pie", sectorCopy.Value)
		self.assertEqual(1, sectorCopy["layer"])
		self.assertIsNone(sectorCopy._derivedElements)

	def test_CopyFunctions(self) -> None:
		sector = CircularSector(Point2D(1, 2), 2, Angle.FromDegrees(30), Angle.FromDegrees(90), value=["pie"])

		shallow = copy(sector)
		deep =    deepcopy(sector)

		self.assertIs(sector.Value, shallow.Value)
		self.assertIsNot(sector.Value, deep.Value)
		self.assertEqual(Angle.FromDegrees(90), deep.SweepAngle)

	def test_FromPoints(self) -> None:
		sector = CircularSector.FromPoints(Point2D(1, 2), Point2D(1, 4), Point2D(3, 2), value="pie")

		self.assertTupleEqual((1, 2), sector.Center.ToTuple())
		self.assertEqual(2.0, sector.Radius)
		self.assertEqual(Angle.FromDegrees(90.0), sector.StartAngle)
		self.assertEqual(Angle.FromDegrees(270.0), sector.SweepAngle)
		self.assertEqual("pie", sector.Value)

	def test_FromPoints_None(self) -> None:
		for name, points in (
			("center", (None,           Point2D(1, 4), Point2D(3, 2))),
			("start",  (Point2D(1, 2), None,           Point2D(3, 2))),
			("end",    (Point2D(1, 2), Point2D(1, 4), None))
		):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = CircularSector.FromPoints(*points)

				self.assertEqual(f"Parameter '{name}' is None.", str(context.exception))

	def test_FromPoints_Str(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = CircularSector.FromPoints(Point2D(1, 2), "1, 4", Point2D(3, 2))

		self.assertEqual("Parameter 'start' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_FromPoints_StartAtCenter(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CircularSector.FromPoints(Point2D(1, 2), Point2D(1, 2), Point2D(3, 2))

		self.assertEqual("Parameter 'start' is at the position of parameter 'center'.", str(context.exception))
		self.assertListEqual(["Got point (1, 2)."], context.exception.__notes__)

	def test_FromPoints_EndAtStart(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CircularSector.FromPoints(Point2D(1, 2), Point2D(1, 4), Point2D(1, 4))

		self.assertEqual("Parameter 'end' is at the position of parameter 'start'.", str(context.exception))
		self.assertListEqual(["Got point (1, 4)."], context.exception.__notes__)

	def test_FromPoints_EndOffCircle(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CircularSector.FromPoints(Point2D(1, 2), Point2D(1, 4), Point2D(4, 2))

		self.assertEqual(
			"Parameter 'end' has another distance to parameter 'center' than parameter 'start'.",
			str(context.exception)
		)
		self.assertListEqual(["Got distance 3.0, while the radius is 2.0."], context.exception.__notes__)

	def test_Representation(self) -> None:
		sector = CircularSector(Point2D(1, 2), 3, Angle.FromDegrees(30), Angle.FromDegrees(90))

		self.assertEqual("CircularSector((1, 2), 3, Angle(degrees=30), Angle(degrees=90))", repr(sector))
		self.assertEqual("((1, 2), r=3, start=30°, sweep=90°)", str(sector))


class CircularSegments(Testcase):
	def test_CircularSegment(self) -> None:
		segment = CircularSegment(Point2D(1, 2), 3, Angle.FromDegrees(30), Angle.FromDegrees(90))

		self.assertIsInstance(segment, CircularArcGeometry2D)
		self.assertNotIsInstance(segment, CircularSector)
		self.assertTupleEqual((1, 2), segment.Center.ToTuple())
		self.assertIs(segment, segment.Center.Parent)
		self.assertEqual(3, segment.Radius)
		self.assertEqual(Angle.FromDegrees(30), segment.StartAngle)
		self.assertEqual(Angle.FromDegrees(90), segment.SweepAngle)
		self.assertEqual(Angle.FromDegrees(120), segment.EndAngle)

	def test_SweepAngleOutOfRange(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CircularSegment(Point2D(1, 2), 3, Angle.FromDegrees(0), Angle.FromDegrees(360))

		self.assertEqual("Parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.", str(context.exception))
		self.assertListEqual(["Got angle '360°'."], context.exception.__notes__)

	def test_RadiusNegative(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CircularSegment(Point2D(1, 2), -3, Angle.FromDegrees(0), Angle.FromDegrees(90))

		self.assertEqual("Parameter 'radius' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '-3'."], context.exception.__notes__)

	def test_Measurements(self) -> None:
		segment = CircularSegment(Point2D(1, 2), 2, Angle.FromDegrees(30), Angle.FromDegrees(180))

		self.assertAlmostEqual(2 * pi, segment.ArcLength)
		self.assertAlmostEqual(2 * pi, segment.Area)
		self.assertAlmostEqual(2 * pi + 4, segment.Perimeter)

	def test_Measurements_Small(self) -> None:
		"""A quarter segment is the quarter sector minus the right triangle of the center and the chord."""
		segment = CircularSegment(Point2D(0, 0), 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		self.assertAlmostEqual(pi - 2, segment.Area)
		self.assertAlmostEqual(pi + 2 * sqrt(2), segment.Perimeter)

	def test_Measurements_Large(self) -> None:
		"""A three-quarter segment is the three-quarter sector plus the right triangle of the center and the chord."""
		segment = CircularSegment(Point2D(0, 0), 2, Angle.FromDegrees(0), Angle.FromDegrees(270))

		self.assertAlmostEqual(3 * pi + 2, segment.Area)
		self.assertAlmostEqual(3 * pi + 2 * sqrt(2), segment.Perimeter)

	def test_Arc(self) -> None:
		segment = CircularSegment(Point2D(1, 2), 2, Angle.FromDegrees(90), Angle.FromDegrees(180))

		arc = segment.Arc

		self.assertIsInstance(arc, ArcSegment2D)
		self.assertIs(segment, arc.DerivedFrom)
		self.assertTupleEqual((1, 4), arc.Start.ToTuple())
		self.assertTupleEqual((1, 0), arc.End.ToTuple())
		self.assertIs(SweepDirection.Counterclockwise, arc.Direction)

	def test_Chord(self) -> None:
		segment = CircularSegment(Point2D(1, 2), 2, Angle.FromDegrees(90), Angle.FromDegrees(180))

		chord = segment.Chord

		self.assertIs(chord, segment.Chord)
		self.assertIs(segment, chord.DerivedFrom)
		self.assertEqual(4.0, chord.Length)

	def test_Centroid(self) -> None:
		segment = CircularSegment(Point2D(1, 2), 3, Angle.FromDegrees(0), Angle.FromDegrees(180))

		centroid = segment.Centroid

		self.assertIsInstance(centroid, DerivedPoint2D)
		self.assertIs(centroid, segment.Centroid)
		self.assertIs(segment, centroid.DerivedFrom)
		self.assertEqual(1, centroid.X)
		self.assertAlmostEqual(2 + 4 / pi, centroid.Y)

	def test_Centroid_Large(self) -> None:
		"""Above 180 degrees, the centroid is on the arc's side of the center, nearer to it than a smaller segment's."""
		segment = CircularSegment(Point2D(0, 0), 2, Angle.FromDegrees(0), Angle.FromDegrees(270))

		centroid = segment.Centroid
		distance = 4 * 2 * sqrt(2) ** 3 / 8 / (3 * (3 * pi / 2 + 1))

		self.assertAlmostEqual(-distance * sqrt(2) / 2, centroid.X)
		self.assertAlmostEqual(distance * sqrt(2) / 2, centroid.Y)

	def test_DerivedElements(self) -> None:
		segment = CircularSegment(Point2D(1, 2), 3, Angle.FromDegrees(0), Angle.FromDegrees(90))

		centroid = segment.Centroid
		chord =    segment.Chord

		self.assertListEqual([None, chord, centroid], segment._derivedElements)

	def test_BoundingBox(self) -> None:
		"""The center isn't part of a segment of at most 180 degrees."""
		segment = CircularSegment(Point2D(1, 2), 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		box = segment.BoundingBox

		self.assertTupleEqual((1, 2, 3, 4), (box.MinX, box.MinY, box.MaxX, box.MaxY))

	def test_BoundingBox_Small(self) -> None:
		segment = CircularSegment(Point2D(0, 0), 2, Angle.FromDegrees(30), Angle.FromDegrees(30))

		box = segment.BoundingBox

		self.assertAlmostEqual(1, box.MinX)
		self.assertAlmostEqual(1, box.MinY)
		self.assertAlmostEqual(sqrt(3), box.MaxX)
		self.assertAlmostEqual(sqrt(3), box.MaxY)

	def test_MirrorY(self) -> None:
		segment =  CircularSegment(Point2D(0, 0), 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		centroid = segment.Centroid
		x =        centroid.X
		y =        centroid.Y

		segment.MirrorY(Alignment2D.MinY)

		self.assertTupleEqual((0, 0), segment.Center.ToTuple())
		self.assertEqual(Angle.FromDegrees(270), segment.StartAngle)
		self.assertIs(centroid, segment.Centroid)
		self.assertTupleEqual((x, -y), centroid.ToTuple())

	def test_Rotate(self) -> None:
		segment = CircularSegment(Point2D(1, 0), 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		chord =   segment.Chord

		segment.Rotate(180, Point2D(0, 0))

		self.assertTupleEqual((-1, 0), segment.Center.ToTuple())
		self.assertEqual(Angle.FromDegrees(180), segment.StartAngle)
		self.assertTupleEqual((-3, 0), chord.Start.ToTuple())

	def test_Copy(self) -> None:
		segment = CircularSegment(Point2D(1, 2), 2, Angle.FromDegrees(30), Angle.FromDegrees(90), value="cap")

		segmentCopy = segment.Copy()

		self.assertIsInstance(segmentCopy, CircularSegment)
		self.assertIsNot(segment.Center, segmentCopy.Center)
		self.assertEqual("cap", segmentCopy.Value)
		self.assertEqual(Angle.FromDegrees(30), segmentCopy.StartAngle)

	def test_FromCircle(self) -> None:
		circle = Circle(Point2D(1, 2), 2)
		chord =  LineSegment2D(Point2D(3, 2), Point2D(1, 4))

		segment = CircularSegment.FromCircle(circle, chord, value="cap")

		self.assertIsNot(circle.Center, segment.Center)
		self.assertTupleEqual((1, 2), segment.Center.ToTuple())
		self.assertEqual(2, segment.Radius)
		self.assertEqual(Angle.FromDegrees(0.0), segment.StartAngle)
		self.assertEqual(Angle.FromDegrees(90.0), segment.SweepAngle)
		self.assertEqual("cap", segment.Value)

	def test_FromCircle_Reversed(self) -> None:
		"""The reversed chord cuts off the other segment: on the right of the chord, seen from its start point."""
		segment = CircularSegment.FromCircle(Circle(Point2D(1, 2), 2), LineSegment2D(Point2D(1, 4), Point2D(3, 2)))

		self.assertEqual(Angle.FromDegrees(90.0), segment.StartAngle)
		self.assertEqual(Angle.FromDegrees(270.0), segment.SweepAngle)

	def test_FromCircle_CircleNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CircularSegment.FromCircle(None, LineSegment2D(Point2D(3, 2), Point2D(1, 4)))

		self.assertEqual("Parameter 'circle' is None.", str(context.exception))

	def test_FromCircle_CircleEllipse(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = CircularSegment.FromCircle(Ellipse(Point2D(1, 2), 2, 2), LineSegment2D(Point2D(3, 2), Point2D(1, 4)))

		self.assertEqual("Parameter 'circle' is not of type 'Circle'.", str(context.exception))
		self.assertListEqual(
			["Got type 'pyTooling.Cartesian2D.Shapes.Ellipse'."],
			context.exception.__notes__
		)

	def test_FromCircle_ChordNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CircularSegment.FromCircle(Circle(Point2D(1, 2), 2), None)

		self.assertEqual("Parameter 'chord' is None.", str(context.exception))

	def test_FromCircle_ChordArc(self) -> None:
		arc = ArcSegment2D(Point2D(3, 2), Point2D(1, 4), center=Point2D(1, 2), direction=SweepDirection.Counterclockwise)

		with self.assertRaises(TypeError) as context:
			_ = CircularSegment.FromCircle(Circle(Point2D(1, 2), 2), arc)

		self.assertEqual("Parameter 'chord' is not of type 'LineSegment2D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.ArcSegment2D'."], context.exception.__notes__)

	def test_FromCircle_OtherFrame(self) -> None:
		circle = Circle(Point2D(1, 2), 2)
		group =  Group2D(Offset2D(10, 0))
		chord =  LineSegment2D(Point2D(3, 2), Point2D(1, 4), parent=group)

		with self.assertRaises(NotInSameFrameError) as context:
			_ = CircularSegment.FromCircle(circle, chord)

		self.assertEqual("Circle and chord are in different frames.", str(context.exception))
		self.assertEqual(
			"Parameter 'chord' is in another frame than parameter 'circle'.",
			str(context.exception.__cause__)
		)

	def test_FromCircle_ChordLength0(self) -> None:
		chord = LineSegment2D(Point2D(3, 2), Point2D(3, 2))

		with self.assertRaises(ValueError) as context:
			_ = CircularSegment.FromCircle(Circle(Point2D(1, 2), 2), chord)

		self.assertEqual("Parameter 'chord' has length 0.", str(context.exception))
		self.assertListEqual([f"Got line segment {chord}."], context.exception.__notes__)

	def test_FromCircle_ChordOffCircle(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CircularSegment.FromCircle(Circle(Point2D(1, 2), 2), LineSegment2D(Point2D(3, 2), Point2D(1, 5)))

		self.assertEqual("An end point of parameter 'chord' isn't on parameter 'circle'.", str(context.exception))
		self.assertListEqual(
			["Got point (1, 5) with distance 3.0 to the center, while the radius is 2."],
			context.exception.__notes__
		)

	def test_FromChord(self) -> None:
		"""A positive height is on the left of the chord: the upper half circle, its arc from (2, 0) to (-2, 0)."""
		start = Point2D(-2, 0)

		segment = CircularSegment.FromChord(start, Point2D(2, 0), 2, value="cap")

		self.assertIs(CircularSegment, type(segment))
		self.assertTupleEqual((0.0, 0.0), segment.Center.ToTuple())
		self.assertEqual(2.0, segment.Radius)
		self.assertEqual(Angle(degrees=0), segment.StartAngle)
		self.assertEqual(Angle(degrees=180), segment.SweepAngle)
		self.assertTupleEqual((2.0, 0.0), segment.Chord.Start.ToTuple())
		self.assertTupleEqual((-2.0, 0.0), segment.Chord.End.ToTuple())
		self.assertEqual("cap", segment.Value)
		self.assertIs(segment, segment.Center.Parent)
		self.assertIsNone(start.Parent)

	def test_FromChord_Negative(self) -> None:
		"""A negative height is on the right of the chord: the lower half circle, its arc from (-2, 0) to (2, 0)."""
		segment = CircularSegment.FromChord(Point2D(-2, 0), Point2D(2, 0), -2)

		self.assertTupleEqual((0.0, 0.0), segment.Center.ToTuple())
		self.assertEqual(Angle(degrees=180), segment.StartAngle)
		self.assertEqual(Angle(degrees=180), segment.SweepAngle)
		self.assertTupleEqual((-2.0, 0.0), segment.Chord.Start.ToTuple())
		self.assertTupleEqual((2.0, 0.0), segment.Chord.End.ToTuple())

	def test_FromChord_Circle(self) -> None:
		"""The segment the reversed chord cuts off the circle of the same chord and height; larger than a half circle."""
		circle =   Circle.FromChord(Point2D(0, 0), Point2D(4, 0), 4)
		expected = CircularSegment.FromCircle(circle, LineSegment2D(Point2D(4, 0), Point2D(0, 0)))

		segment = CircularSegment.FromChord(Point2D(0, 0), Point2D(4, 0), 4)

		self.assertTupleEqual((2.0, 1.5), segment.Center.ToTuple())
		self.assertEqual(2.5, segment.Radius)
		self.assertTrue(expected.StartAngle.IsClose(segment.StartAngle))
		self.assertTrue(expected.SweepAngle.IsClose(segment.SweepAngle))
		self.assertGreater(segment.SweepAngle, Angle(degrees=180))

	def test_FromChord_Data(self) -> None:
		group = Group2D()

		segment = CircularSegment.FromChord(Point2D(0, 0), Point2D(4, 0), 1, keyValuePairs={"layer": 1}, parent=group)

		self.assertEqual(1, segment["layer"])
		self.assertIs(group, segment.Parent)

	def test_FromChord_StartNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CircularSegment.FromChord(None, Point2D(4, 0), 1)

		self.assertEqual("Parameter 'start' is None.", str(context.exception))

	def test_FromChord_EndStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = CircularSegment.FromChord(Point2D(0, 0), "4, 0", 1)

		self.assertEqual("Parameter 'end' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_FromChord_NoChord(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CircularSegment.FromChord(Point2D(1, 2), Point2D(1, 2), 1)

		self.assertEqual("Parameter 'end' is at the position of parameter 'start'.", str(context.exception))
		self.assertListEqual(["Got point (1, 2)."], context.exception.__notes__)

	def test_FromChord_HeightNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CircularSegment.FromChord(Point2D(0, 0), Point2D(4, 0), None)

		self.assertEqual("Parameter 'height' is None.", str(context.exception))

	def test_FromChord_HeightStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = CircularSegment.FromChord(Point2D(0, 0), Point2D(4, 0), "1")

		self.assertEqual("Parameter 'height' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_FromChord_HeightZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CircularSegment.FromChord(Point2D(0, 0), Point2D(4, 0), 0)

		self.assertEqual("Parameter 'height' is 0.", str(context.exception))

	def test_Representation(self) -> None:
		segment = CircularSegment(Point2D(1, 2), 3, Angle.FromDegrees(30), Angle.FromDegrees(90))

		self.assertEqual("CircularSegment((1, 2), 3, Angle(degrees=30), Angle(degrees=90))", repr(segment))
		self.assertEqual("((1, 2), r=3, start=30°, sweep=90°)", str(segment))


class Annuli(Testcase):
	def test_Annulus(self) -> None:
		annulus = Annulus(Point2D(1, 2), 1, 3)

		self.assertIsInstance(annulus, EllipticalGeometry2D)
		self.assertNotIsInstance(annulus, Circle)
		self.assertTupleEqual((1, 2), annulus.Center.ToTuple())
		self.assertIs(annulus, annulus.Center.Parent)
		self.assertEqual(1, annulus.InnerRadius)
		self.assertEqual(3, annulus.OuterRadius)
		self.assertEqual(2, annulus.Width)

	def test_copyPoints(self) -> None:
		center = Point2D(1, 2)

		annulus = Annulus(center, 1, 3, copyPoints=False)

		self.assertIs(center, annulus.Center)

	def test_InnerRadiusNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Annulus(Point2D(1, 2), None, 3)

		self.assertEqual("Parameter 'innerRadius' is None.", str(context.exception))

	def test_InnerRadiusStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Annulus(Point2D(1, 2), "1", 3)

		self.assertEqual("Parameter 'innerRadius' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_InnerRadiusZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Annulus(Point2D(1, 2), 0, 3)

		self.assertEqual("Parameter 'innerRadius' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '0'."], context.exception.__notes__)

	def test_OuterRadiusNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Annulus(Point2D(1, 2), 1, None)

		self.assertEqual("Parameter 'outerRadius' is None.", str(context.exception))

	def test_OuterRadiusNegative(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Annulus(Point2D(1, 2), 1, -3)

		self.assertEqual("Parameter 'outerRadius' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '-3'."], context.exception.__notes__)

	def test_OuterRadiusNotLarger(self) -> None:
		for outerRadius in (1, 0.5):
			with self.subTest(outerRadius=outerRadius):
				with self.assertRaises(ValueError) as context:
					_ = Annulus(Point2D(1, 2), 1, outerRadius)

				self.assertEqual(
					"Parameter 'outerRadius' isn't larger than parameter 'innerRadius'.",
					str(context.exception)
				)
				self.assertListEqual(
					[f"Got inner radius '1' and outer radius '{outerRadius}'."],
					context.exception.__notes__
				)

	def test_Measurements(self) -> None:
		annulus = Annulus(Point2D(1, 2), 1, 3)

		self.assertAlmostEqual(8 * pi, annulus.Area)
		self.assertAlmostEqual(8 * pi, annulus.Perimeter)

	def test_Circles(self) -> None:
		annulus = Annulus(Point2D(1, 2), 1, 3)

		inner = annulus.InnerCircle
		outer = annulus.OuterCircle

		self.assertIsInstance(inner, Circle)
		self.assertIs(inner, annulus.InnerCircle)
		self.assertIs(outer, annulus.OuterCircle)
		self.assertIs(annulus, inner.DerivedFrom)
		self.assertIs(annulus, outer.DerivedFrom)
		self.assertIsNot(annulus.Center, inner.Center)
		self.assertTupleEqual(((1, 2), 1), (inner.Center.ToTuple(), inner.Radius))
		self.assertTupleEqual(((1, 2), 3), (outer.Center.ToTuple(), outer.Radius))
		self.assertListEqual([inner, outer], annulus._derivedElements)

	def test_BoundingBox(self) -> None:
		annulus = Annulus(Point2D(1, 2), 1, 3)

		self.assertEqual(BoundingBox2D(-2, -1, 4, 5), annulus.BoundingBox)

	def test_Move(self) -> None:
		annulus = Annulus(Point2D(1, 2), 1, 3)
		inner =   annulus.InnerCircle

		annulus.Move(Offset2D(10, 0))

		self.assertTupleEqual((11, 2), annulus.Center.ToTuple())
		self.assertIs(inner, annulus.InnerCircle)
		self.assertTupleEqual((11, 2), inner.Center.ToTuple())

	def test_MirrorX(self) -> None:
		annulus = Annulus(Point2D(1, 2), 1, 3)
		outer =   annulus.OuterCircle

		annulus.MirrorX(Alignment2D.MinX)

		self.assertTupleEqual((-5, 2), annulus.Center.ToTuple())
		self.assertTupleEqual((-5, 2), outer.Center.ToTuple())

	def test_Rotate(self) -> None:
		annulus = Annulus(Point2D(1, 2), 1, 3)
		outer =   annulus.OuterCircle

		annulus.Rotate(90, Point2D(0, 0))

		self.assertTupleEqual((-2, 1), annulus.Center.ToTuple())
		self.assertTupleEqual((-2, 1), outer.Center.ToTuple())

	def test_Copy(self) -> None:
		annulus = Annulus(Point2D(1, 2), 1, 3, value="ring")
		_ =       annulus.InnerCircle

		annulusCopy = annulus.Copy()

		self.assertIsInstance(annulusCopy, Annulus)
		self.assertIsNot(annulus.Center, annulusCopy.Center)
		self.assertTupleEqual((1, 3), (annulusCopy.InnerRadius, annulusCopy.OuterRadius))
		self.assertEqual("ring", annulusCopy.Value)
		self.assertIsNone(annulusCopy._derivedElements)

	def test_DeepCopy(self) -> None:
		annulus = Annulus(Point2D(1, 2), 1, 3, value=["ring"])

		self.assertIs(annulus.Value, copy(annulus).Value)
		self.assertIsNot(annulus.Value, deepcopy(annulus).Value)

	def test_Representation(self) -> None:
		annulus = Annulus(Point2D(1, 2), 1, 3)

		self.assertEqual("Annulus((1, 2), 1, 3)", repr(annulus))
		self.assertEqual("((1, 2), r=1..3)", str(annulus))


class AnnularSectors(Testcase):
	def test_AnnularSector(self) -> None:
		sector = AnnularSector(Point2D(1, 2), 1, 3, Angle.FromDegrees(30), Angle.FromDegrees(90))

		self.assertIsInstance(sector, EllipticalGeometry2D)
		self.assertIsInstance(sector, ArcAnglesMixin)
		self.assertNotIsInstance(sector, Annulus)
		self.assertNotIsInstance(sector, CircularSector)
		self.assertTupleEqual((1, 2), sector.Center.ToTuple())
		self.assertIs(sector, sector.Center.Parent)
		self.assertTupleEqual((1, 3, 2), (sector.InnerRadius, sector.OuterRadius, sector.Width))
		self.assertTupleEqual(
			(Angle.FromDegrees(30), Angle.FromDegrees(90), Angle.FromDegrees(120)),
			(sector.StartAngle, sector.SweepAngle, sector.EndAngle)
		)

	def test_InnerRadiusStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = AnnularSector(Point2D(1, 2), "1", 3, Angle.FromDegrees(0), Angle.FromDegrees(90))

		self.assertEqual("Parameter 'innerRadius' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_OuterRadiusNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = AnnularSector(Point2D(1, 2), 1, None, Angle.FromDegrees(0), Angle.FromDegrees(90))

		self.assertEqual("Parameter 'outerRadius' is None.", str(context.exception))

	def test_OuterRadiusNotLarger(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = AnnularSector(Point2D(1, 2), 3, 1, Angle.FromDegrees(0), Angle.FromDegrees(90))

		self.assertEqual("Parameter 'outerRadius' isn't larger than parameter 'innerRadius'.", str(context.exception))
		self.assertListEqual(["Got inner radius '3' and outer radius '1'."], context.exception.__notes__)

	def test_SweepAngleOutOfRange(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = AnnularSector(Point2D(1, 2), 1, 3, Angle.FromDegrees(0), Angle.FromDegrees(0))

		self.assertEqual("Parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.", str(context.exception))
		self.assertListEqual(["Got angle '0°'."], context.exception.__notes__)

	def test_Measurements(self) -> None:
		sector = AnnularSector(Point2D(1, 2), 1, 3, Angle.FromDegrees(30), Angle.FromDegrees(90))

		self.assertAlmostEqual(2 * pi, sector.Area)
		self.assertAlmostEqual(2 * pi + 4, sector.Perimeter)

	def test_Arcs(self) -> None:
		sector = AnnularSector(Point2D(1, 2), 1, 3, Angle.FromDegrees(0), Angle.FromDegrees(90))

		inner = sector.InnerArc
		outer = sector.OuterArc

		self.assertIsInstance(inner, ArcSegment2D)
		self.assertIs(inner, sector.InnerArc)
		self.assertIs(outer, sector.OuterArc)
		self.assertIs(sector, inner.DerivedFrom)
		self.assertTupleEqual(((2, 2), (1, 3)), (inner.Start.ToTuple(), inner.End.ToTuple()))
		self.assertTupleEqual(((4, 2), (1, 5)), (outer.Start.ToTuple(), outer.End.ToTuple()))
		self.assertIs(SweepDirection.Counterclockwise, outer.Direction)
		self.assertListEqual([inner, outer], sector._derivedElements)

	def test_Centroid(self) -> None:
		sector = AnnularSector(Point2D(1, 2), 1, 3, Angle.FromDegrees(0), Angle.FromDegrees(180))

		centroid = sector.Centroid

		self.assertIsInstance(centroid, DerivedPoint2D)
		self.assertIs(centroid, sector.Centroid)
		self.assertIs(sector, centroid.DerivedFrom)
		self.assertEqual(1, centroid.X)
		self.assertAlmostEqual(2 + 4 * 26 / (3 * pi * 8), centroid.Y)

	def test_Centroid_Sectors(self) -> None:
		"""The centroid is the outer circular sector's centroid and the inner one's, weighted by their areas."""
		sector = AnnularSector(Point2D(0, 0), 1, 3, Angle.FromDegrees(20), Angle.FromDegrees(100))
		outer =  CircularSector(Point2D(0, 0), 3, Angle.FromDegrees(20), Angle.FromDegrees(100))
		inner =  CircularSector(Point2D(0, 0), 1, Angle.FromDegrees(20), Angle.FromDegrees(100))

		centroid = sector.Centroid

		self.assertAlmostEqual(outer.Area * outer.Centroid.X - inner.Area * inner.Centroid.X, sector.Area * centroid.X)
		self.assertAlmostEqual(outer.Area * outer.Centroid.Y - inner.Area * inner.Centroid.Y, sector.Area * centroid.Y)

	def test_BoundingBox(self) -> None:
		sector = AnnularSector(Point2D(0, 0), 1, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		self.assertEqual(BoundingBox2D(0, 0, 2, 2), sector.BoundingBox)

	def test_BoundingBox_InnerArc(self) -> None:
		"""Below the start angle's quadrant, the inner arc's end points bound the sector."""
		sector = AnnularSector(Point2D(0, 0), 1, 2, Angle.FromDegrees(30), Angle.FromDegrees(30))

		box = sector.BoundingBox

		self.assertAlmostEqual(0.5, box.MinX)
		self.assertAlmostEqual(0.5, box.MinY)
		self.assertAlmostEqual(sqrt(3), box.MaxX)
		self.assertAlmostEqual(sqrt(3), box.MaxY)

	def test_BoundingBox_Large(self) -> None:
		sector = AnnularSector(Point2D(1, 2), 1, 2, Angle.FromDegrees(90), Angle.FromDegrees(270))

		self.assertEqual(BoundingBox2D(-1, 0, 3, 4), sector.BoundingBox)

	def test_MirrorX(self) -> None:
		sector = AnnularSector(Point2D(0, 0), 1, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		outer =  sector.OuterArc

		sector.MirrorX(Alignment2D.MinX)

		self.assertEqual(Angle.FromDegrees(90), sector.StartAngle)
		self.assertTupleEqual((-2, 0), outer.Start.ToTuple())
		self.assertIs(SweepDirection.Clockwise, outer.Direction)

	def test_Rotate(self) -> None:
		sector =   AnnularSector(Point2D(1, 0), 1, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		centroid = sector.Centroid
		distance = centroid.X - 1

		sector.Rotate(90, Point2D(0, 0))

		self.assertTupleEqual((0, 1), sector.Center.ToTuple())
		self.assertEqual(Angle.FromDegrees(90), sector.StartAngle)
		self.assertAlmostEqual(-distance, centroid.X)

	def test_Copy(self) -> None:
		sector = AnnularSector(Point2D(1, 2), 1, 3, Angle.FromDegrees(30), Angle.FromDegrees(90), value="c")
		_ =      sector.Centroid

		sectorCopy = sector.Copy()

		self.assertIsInstance(sectorCopy, AnnularSector)
		self.assertIsNot(sector.Center, sectorCopy.Center)
		self.assertTupleEqual((1, 3), (sectorCopy.InnerRadius, sectorCopy.OuterRadius))
		self.assertEqual(Angle.FromDegrees(30), sectorCopy.StartAngle)
		self.assertEqual(Angle.FromDegrees(90), sectorCopy.SweepAngle)
		self.assertEqual("c", sectorCopy.Value)
		self.assertIsNone(sectorCopy._derivedElements)

	def test_DeepCopy(self) -> None:
		sector = AnnularSector(Point2D(1, 2), 1, 3, Angle.FromDegrees(30), Angle.FromDegrees(90), value=["c"])

		self.assertIs(sector.Value, copy(sector).Value)
		self.assertIsNot(sector.Value, deepcopy(sector).Value)

	def test_Representation(self) -> None:
		sector = AnnularSector(Point2D(1, 2), 1, 3, Angle.FromDegrees(30), Angle.FromDegrees(90))

		self.assertEqual("AnnularSector((1, 2), 1, 3, Angle(degrees=30), Angle(degrees=90))", repr(sector))
		self.assertEqual("((1, 2), r=1..3, start=30°, sweep=90°)", str(sector))


class EllipticalSectors(Testcase):
	def test_EllipticalSector(self) -> None:
		sector = EllipticalSector(Point2D(1, 2), 4, 2, Angle.FromDegrees(30), Angle.FromDegrees(90))

		self.assertIsInstance(sector, EllipticalArcGeometry2D)
		self.assertIsInstance(sector, EllipticalGeometry2D)
		self.assertIsInstance(sector, ArcAnglesMixin)
		self.assertNotIsInstance(sector, Ellipse)
		self.assertTupleEqual((1, 2), sector.Center.ToTuple())
		self.assertIs(sector, sector.Center.Parent)
		self.assertTupleEqual((4, 2), (sector.FirstRadius, sector.SecondRadius))
		self.assertTupleEqual((1, 0), sector.AxisDirection.ToTuple())
		self.assertTupleEqual(
			(Angle.FromDegrees(30), Angle.FromDegrees(90), Angle.FromDegrees(120)),
			(sector.StartAngle, sector.SweepAngle, sector.EndAngle)
		)

	def test_EllipticalArcGeometry2D(self) -> None:
		with self.assertRaises(AbstractClassError) as context:
			_ = EllipticalArcGeometry2D(Point2D(1, 2), 4, 2, 0, 90)

		self.assertEqual(
			"Class 'EllipticalArcGeometry2D' is abstract. The following methods: 'BoundingBox', 'Outline', 'Area', "
			"'Perimeter' need to be overridden in a derived class.",
			str(context.exception)
		)

	def test_AxisDirection(self) -> None:
		sector = EllipticalSector(
			Point2D(0, 0),
			4,
			2,
			Angle.FromDegrees(0),
			Angle.FromDegrees(90),
			axisDirection=Offset2D(0, 3)
		)

		self.assertIs(Vector2D, type(sector.AxisDirection))
		self.assertTupleEqual((0.0, 1.0), sector.AxisDirection.ToTuple())
		self.assertEqual(BoundingBox2D(-2.0, 0, 0, 4.0), sector.BoundingBox)

	def test_AxisDirection_Reversed(self) -> None:
		"""A reversed direction turns the start angle by 180 degrees, so the sector stays where it is."""
		sector = EllipticalSector(
			Point2D(0, 0),
			4,
			2,
			Angle.FromDegrees(0),
			Angle.FromDegrees(90),
			axisDirection=Vector2D(-1, 0)
		)

		self.assertTupleEqual((1, 0), sector.AxisDirection.ToTuple())
		self.assertEqual(Angle.FromDegrees(180), sector.StartAngle)
		self.assertTupleEqual((-4, 0), sector.Chord.Start.ToTuple())

	def test_AxisDirectionZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = EllipticalSector(
				Point2D(0, 0),
				4,
				2,
				Angle.FromDegrees(0),
				Angle.FromDegrees(90),
				axisDirection=Vector2D(0, 0)
			)

		self.assertEqual("Parameter 'axisDirection' is a zero vector.", str(context.exception))
		self.assertListEqual(
			["Got vector (0, 0).", "An ellipse needs a direction of its first axis."],
			context.exception.__notes__
		)

	def test_AxisDirectionTuple(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = EllipticalSector(
				Point2D(0, 0),
				4,
				2,
				Angle.FromDegrees(0),
				Angle.FromDegrees(90),
				axisDirection=(1, 0)
			)

		self.assertEqual("Parameter 'axisDirection' is not of type 'BaseVector2D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_SecondRadiusZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = EllipticalSector(Point2D(0, 0), 4, 0, Angle.FromDegrees(0), Angle.FromDegrees(90))

		self.assertEqual("Parameter 'secondRadius' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '0'."], context.exception.__notes__)

	def test_SweepAngleOutOfRange(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = EllipticalSector(Point2D(0, 0), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(400))

		self.assertEqual("Parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.", str(context.exception))
		self.assertListEqual(["Got angle '400°'."], context.exception.__notes__)

	def test_Measurements(self) -> None:
		sector = EllipticalSector(Point2D(1, 2), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		self.assertAlmostEqual(2 * pi, sector.Area)
		self.assertAlmostEqual(sector.ArcLength + 6, sector.Perimeter)

	def test_ArcLength(self) -> None:
		"""The quadrature matches a fine midpoint sum of the speed along the arc."""
		sector = EllipticalSector(Point2D(1, 2), 4, 1, Angle.FromDegrees(20), Angle.FromDegrees(250))
		count =  100000
		width =  radians(250) / count
		length = 0.0
		for step in range(count):
			angle =  radians(20) + (step + 0.5) * width
			length += sqrt((4 * sin(angle)) ** 2 + cos(angle) ** 2) * width

		self.assertAlmostEqual(length, sector.ArcLength, places=6)

	def test_ArcLength_Flat(self) -> None:
		"""Near the end of the longer axis of a flat ellipse, the speed along the arc changes fast."""
		sector = EllipticalSector(Point2D(0, 0), 10, 1, Angle.FromDegrees(-5), Angle.FromDegrees(10))
		count =  200000
		width =  radians(10) / count
		length = 0.0
		for step in range(count):
			angle =  radians(-5) + (step + 0.5) * width
			length += sqrt((10 * sin(angle)) ** 2 + cos(angle) ** 2) * width

		self.assertLess(abs(length - sector.ArcLength), 1e-8 * length)

	def test_ArcLength_Circle(self) -> None:
		sector = EllipticalSector(Point2D(1, 2), 3, 3, Angle.FromDegrees(10), Angle.FromDegrees(120))

		self.assertAlmostEqual(2 * pi, sector.ArcLength)

	def test_Arc(self) -> None:
		sector = EllipticalSector(Point2D(1, 2), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		arc = sector.Arc

		self.assertIsInstance(arc, EllipticalArcSegment2D)
		self.assertIs(arc, sector.Arc)
		self.assertIs(sector, arc.DerivedFrom)
		self.assertIsNone(arc.Parent)
		self.assertTupleEqual((5, 2), arc.Start.ToTuple())
		self.assertTupleEqual((1, 4), arc.End.ToTuple())
		self.assertTupleEqual((1, 2), arc.Center.ToTuple())
		self.assertTupleEqual((4, 2), (arc.FirstRadius, arc.SecondRadius))
		self.assertEqual(sector.StartAngle, arc.StartAngle)
		self.assertEqual(sector.SweepAngle, arc.SweepAngle)
		self.assertAlmostEqual(sector.ArcLength, arc.Length)

	def test_Arc_Tilted(self) -> None:
		sector = EllipticalSector(
			Point2D(1, 2),
			4,
			2,
			Angle.FromDegrees(30),
			Angle.FromDegrees(250),
			axisDirection=Vector2D(3, 4)
		)

		arc = sector.Arc

		self.assertTupleEqual(sector.AxisDirection.ToTuple(), arc.AxisDirection.ToTuple())
		self.assertTrue(sector.StartAngle.IsClose(arc.StartAngle))
		self.assertTrue(sector.SweepAngle.IsClose(arc.SweepAngle))
		self.assertTupleEqual(sector.Chord.Start.ToTuple(), arc.Start.ToTuple())
		self.assertTupleEqual(sector.Chord.End.ToTuple(), arc.End.ToTuple())

	def test_Arc_MirrorX(self) -> None:
		"""The arc mirrors with the sector: it runs clockwise from the mirrored start point to the mirrored end point."""
		sector = EllipticalSector(Point2D(0, 0), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		arc =    sector.Arc

		sector.MirrorX(Alignment2D.MinX)

		self.assertIs(arc, sector.Arc)
		self.assertTupleEqual(((-4, 0), (0, 2)), (arc.Start.ToTuple(), arc.End.ToTuple()))
		self.assertEqual(Angle.FromDegrees(-90), arc.SweepAngle)
		self.assertEqual(BoundingBox2D(-4, 0, 0, 2), arc.BoundingBox)

	def test_Arc_Rotate(self) -> None:
		sector = EllipticalSector(Point2D(0, 0), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		arc =    sector.Arc

		sector.Rotate(90, Point2D(0, 0))

		self.assertIs(arc, sector.Arc)
		self.assertTupleEqual(sector.AxisDirection.ToTuple(), arc.AxisDirection.ToTuple())
		self.assertEqual(sector.StartAngle, arc.StartAngle)
		self.assertTupleEqual(((0, 4), (-2, 0)), (arc.Start.ToTuple(), arc.End.ToTuple()))

	def test_Arc_Move(self) -> None:
		sector = EllipticalSector(Point2D(0, 0), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		arc =    sector.Arc

		sector.Move(Offset2D(1, 2))

		self.assertIs(arc, sector.Arc)
		self.assertTupleEqual((1, 2), arc.Center.ToTuple())
		self.assertTupleEqual(((5, 2), (1, 4)), (arc.Start.ToTuple(), arc.End.ToTuple()))

	def test_Arc_Disconnected(self) -> None:
		"""Moved on its own, the arc disconnects, and the next access creates a new one."""
		sector = EllipticalSector(Point2D(0, 0), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		arc =    sector.Arc

		arc.Move(Offset2D(1, 0))

		self.assertIsNone(arc.DerivedFrom)
		self.assertIsNot(arc, sector.Arc)
		self.assertTupleEqual((4, 0), sector.Arc.Start.ToTuple())

	def test_DerivedElements(self) -> None:
		sector = EllipticalSector(Point2D(1, 2), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		centroid = sector.Centroid
		arc =      sector.Arc
		chord =    sector.Chord

		self.assertListEqual([arc, chord, centroid], sector._derivedElements)

	def test_Chord(self) -> None:
		sector = EllipticalSector(Point2D(1, 2), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		chord = sector.Chord

		self.assertIsInstance(chord, LineSegment2D)
		self.assertIs(chord, sector.Chord)
		self.assertIs(sector, chord.DerivedFrom)
		self.assertTupleEqual(((5, 2), (1, 4)), (chord.Start.ToTuple(), chord.End.ToTuple()))

	def test_Centroid(self) -> None:
		sector = EllipticalSector(Point2D(1, 2), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		centroid = sector.Centroid

		self.assertIsInstance(centroid, DerivedPoint2D)
		self.assertIs(centroid, sector.Centroid)
		self.assertIs(sector, centroid.DerivedFrom)
		self.assertAlmostEqual(1 + 16 / (3 * pi), centroid.X)
		self.assertAlmostEqual(2 + 8 / (3 * pi), centroid.Y)
		self.assertListEqual([None, None, centroid], sector._derivedElements)

	def test_BoundingBox(self) -> None:
		sector = EllipticalSector(Point2D(1, 2), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		self.assertEqual(BoundingBox2D(1, 2, 5, 4), sector.BoundingBox)

	def test_BoundingBox_Rotated(self) -> None:
		"""Along a tilted first axis, the extreme points are found at their parametric angles."""
		sector =  EllipticalSector(
			Point2D(0, 0),
			4,
			2,
			Angle.FromDegrees(0),
			Angle.FromDegrees(359),
			axisDirection=Vector2D(1, 1)
		)
		ellipse = Ellipse(Point2D(0, 0), 4, 2, direction=Vector2D(1, 1))

		box =      sector.BoundingBox
		expected = ellipse.BoundingBox

		self.assertAlmostEqual(expected.MinX, box.MinX)
		self.assertAlmostEqual(expected.MaxY, box.MaxY)

	def test_MirrorX(self) -> None:
		sector = EllipticalSector(Point2D(0, 0), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		chord =  sector.Chord

		sector.MirrorX(Alignment2D.MinX)

		self.assertTupleEqual((1, 0), sector.AxisDirection.ToTuple())
		self.assertEqual(Angle.FromDegrees(90), sector.StartAngle)
		self.assertEqual(BoundingBox2D(-4, 0, 0, 2), sector.BoundingBox)
		self.assertTupleEqual(((-4, 0), (0, 2)), (chord.Start.ToTuple(), chord.End.ToTuple()))

	def test_MirrorY(self) -> None:
		sector = EllipticalSector(Point2D(0, 0), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		sector.MirrorY(Alignment2D.MinY)

		self.assertEqual(Angle.FromDegrees(270), sector.StartAngle)
		self.assertEqual(BoundingBox2D(0, -2, 4, 0), sector.BoundingBox)

	def test_MirrorAt(self) -> None:
		sector = EllipticalSector(Point2D(0, 0), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		sector.MirrorAt(Line2D.FromPoints(Point2D(0, 0), Point2D(1, 1)))
		box = sector.BoundingBox

		self.assertAlmostEqual(0, sector.AxisDirection.XOffset)
		self.assertAlmostEqual(1, sector.AxisDirection.YOffset)
		self.assertTupleEqual((0, 0, 2, 4), tuple(round(value, 9) + 0 for value in box.ToTuple()))

	def test_Rotate(self) -> None:
		sector = EllipticalSector(Point2D(0, 0), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		sector.Rotate(90, Point2D(0, 0))

		self.assertTupleEqual((0, 1), sector.AxisDirection.ToTuple())
		self.assertEqual(Angle.FromDegrees(0), sector.StartAngle)
		self.assertEqual(BoundingBox2D(-2, 0, 0, 4), sector.BoundingBox)

	def test_Rotate_Reversed(self) -> None:
		"""Rotated by 180 degrees, the direction is reversed back, so the start angle turns by 180 degrees."""
		sector =   EllipticalSector(Point2D(0, 0), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		centroid = sector.Centroid
		x =        centroid.X

		sector.Rotate(180, Point2D(0, 0))

		self.assertTupleEqual((1, 0), sector.AxisDirection.ToTuple())
		self.assertEqual(Angle.FromDegrees(180), sector.StartAngle)
		self.assertEqual(BoundingBox2D(-4, -2, 0, 0), sector.BoundingBox)
		self.assertAlmostEqual(-x, centroid.X)

	def test_Copy(self) -> None:
		sector = EllipticalSector(
			Point2D(1, 2),
			4,
			2,
			Angle.FromDegrees(30),
			Angle.FromDegrees(90),
			axisDirection=Vector2D(0, 1),
			value="e"
		)
		_ =      sector.Chord

		sectorCopy = sector.Copy()

		self.assertIsInstance(sectorCopy, EllipticalSector)
		self.assertIsNot(sector.Center, sectorCopy.Center)
		self.assertTupleEqual((0, 1), sectorCopy.AxisDirection.ToTuple())
		self.assertEqual(Angle.FromDegrees(30), sectorCopy.StartAngle)
		self.assertEqual("e", sectorCopy.Value)
		self.assertIsNone(sectorCopy._derivedElements)

	def test_DeepCopy(self) -> None:
		sector = EllipticalSector(Point2D(1, 2), 4, 2, Angle.FromDegrees(30), Angle.FromDegrees(90), value=["e"])

		self.assertIs(sector.Value, copy(sector).Value)
		self.assertIsNot(sector.Value, deepcopy(sector).Value)

	def test_Representation(self) -> None:
		sector = EllipticalSector(Point2D(1, 2), 4, 2, Angle.FromDegrees(30), Angle.FromDegrees(90))
		tilted = EllipticalSector(
			Point2D(1, 2),
			4,
			2,
			Angle.FromDegrees(30),
			Angle.FromDegrees(90),
			axisDirection=Vector2D(0, 1)
		)

		self.assertEqual("EllipticalSector((1, 2), 4, 2, Angle(degrees=30), Angle(degrees=90))", repr(sector))
		self.assertEqual(
			"EllipticalSector((1, 2), 4, 2, Angle(degrees=30), Angle(degrees=90), axisDirection=(0, 1))",
			repr(tilted)
		)
		self.assertEqual(
			"((1, 2), r1=4, r2=2, start=30°, sweep=90°, axisDirection=(1, 0))",
			str(sector)
		)


class EllipticalSegments(Testcase):
	def test_EllipticalSegment(self) -> None:
		segment = EllipticalSegment(
			Point2D(1, 2),
			4,
			2,
			Angle.FromDegrees(30),
			Angle.FromDegrees(90),
			axisDirection=Vector2D(0, 1)
		)

		self.assertIsInstance(segment, EllipticalArcGeometry2D)
		self.assertNotIsInstance(segment, EllipticalSector)
		self.assertIs(segment, segment.Center.Parent)
		self.assertTupleEqual((4, 2), (segment.FirstRadius, segment.SecondRadius))
		self.assertTupleEqual((0, 1), segment.AxisDirection.ToTuple())
		self.assertEqual(Angle.FromDegrees(30), segment.StartAngle)
		self.assertEqual(Angle.FromDegrees(90), segment.SweepAngle)

	def test_FirstRadiusStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = EllipticalSegment(Point2D(1, 2), "4", 2, Angle.FromDegrees(30), Angle.FromDegrees(90))

		self.assertEqual("Parameter 'firstRadius' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Measurements(self) -> None:
		segment = EllipticalSegment(Point2D(1, 2), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		self.assertAlmostEqual(2 * pi - 4, segment.Area)
		self.assertAlmostEqual(segment.ArcLength + 2 * sqrt(5), segment.Perimeter)

	def test_Measurements_Large(self) -> None:
		"""Above 180 degrees, the triangle of the center and the chord is added to the elliptical sector's area."""
		segment = EllipticalSegment(Point2D(1, 2), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(270))

		self.assertAlmostEqual(6 * pi + 4, segment.Area)

	def test_Centroid(self) -> None:
		segment =  EllipticalSegment(Point2D(1, 2), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		distance = 4 * (sqrt(2) / 2) ** 3 / (3 * (pi / 2 - 1)) * sqrt(2) / 2

		centroid = segment.Centroid

		self.assertIsInstance(centroid, DerivedPoint2D)
		self.assertIs(centroid, segment.Centroid)
		self.assertIs(segment, centroid.DerivedFrom)
		self.assertAlmostEqual(1 + 4 * distance, centroid.X)
		self.assertAlmostEqual(2 + 2 * distance, centroid.Y)

	def test_Arc(self) -> None:
		segment = EllipticalSegment(Point2D(1, 2), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		arc = segment.Arc

		self.assertIsInstance(arc, EllipticalArcSegment2D)
		self.assertIs(arc, segment.Arc)
		self.assertIs(segment, arc.DerivedFrom)
		self.assertTupleEqual(((5, 2), (1, 4)), (arc.Start.ToTuple(), arc.End.ToTuple()))
		self.assertEqual(Angle.FromDegrees(90), arc.SweepAngle)
		self.assertAlmostEqual(segment.ArcLength, arc.Length)

	def test_Arc_Rotate(self) -> None:
		segment = EllipticalSegment(Point2D(0, 0), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		arc =     segment.Arc

		segment.Rotate(90, Point2D(0, 0))

		self.assertIs(arc, segment.Arc)
		self.assertTupleEqual(((0, 4), (-2, 0)), (arc.Start.ToTuple(), arc.End.ToTuple()))
		self.assertTupleEqual(segment.AxisDirection.ToTuple(), arc.AxisDirection.ToTuple())

	def test_DerivedElements(self) -> None:
		segment = EllipticalSegment(Point2D(1, 2), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		centroid = segment.Centroid
		arc =      segment.Arc
		chord =    segment.Chord

		self.assertListEqual([arc, chord, centroid], segment._derivedElements)

	def test_Chord(self) -> None:
		segment = EllipticalSegment(Point2D(1, 2), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		chord = segment.Chord

		self.assertIs(segment, chord.DerivedFrom)
		self.assertTupleEqual(((5, 2), (1, 4)), (chord.Start.ToTuple(), chord.End.ToTuple()))

	def test_BoundingBox(self) -> None:
		"""The center isn't part of a segment of at most 180 degrees."""
		segment = EllipticalSegment(Point2D(1, 2), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		self.assertEqual(BoundingBox2D(1, 2, 5, 4), segment.BoundingBox)

	def test_MirrorX(self) -> None:
		segment =  EllipticalSegment(Point2D(0, 0), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		centroid = segment.Centroid
		x =        centroid.X

		segment.MirrorX(Alignment2D.MinX)

		self.assertEqual(Angle.FromDegrees(90), segment.StartAngle)
		self.assertEqual(BoundingBox2D(-4, 0, 0, 2), segment.BoundingBox)
		self.assertAlmostEqual(-x, centroid.X)

	def test_Rotate(self) -> None:
		segment = EllipticalSegment(Point2D(0, 0), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))

		segment.Rotate(-90, Point2D(0, 0))

		self.assertTupleEqual((0, 1), segment.AxisDirection.ToTuple())
		self.assertEqual(Angle.FromDegrees(180), segment.StartAngle)
		self.assertEqual(BoundingBox2D(0, -4, 2, 0), segment.BoundingBox)

	def test_Copy(self) -> None:
		segment = EllipticalSegment(Point2D(1, 2), 4, 2, Angle.FromDegrees(30), Angle.FromDegrees(90), value="e")

		segmentCopy = segment.Copy()

		self.assertIsInstance(segmentCopy, EllipticalSegment)
		self.assertIsNot(segment.Center, segmentCopy.Center)
		self.assertEqual("e", segmentCopy.Value)

	def test_FromEllipse(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 4, 2, direction=Vector2D(0, 1))

		segment = EllipticalSegment.FromEllipse(ellipse, Angle(degrees=30), Angle(degrees=90), value="cap")

		self.assertIsInstance(segment, EllipticalSegment)
		self.assertIsNot(ellipse.Center, segment.Center)
		self.assertTupleEqual((1, 2), segment.Center.ToTuple())
		self.assertEqual(4, segment.FirstRadius)
		self.assertEqual(2, segment.SecondRadius)
		self.assertTupleEqual((0, 1), segment.AxisDirection.ToTuple())
		self.assertEqual(Angle(degrees=30), segment.StartAngle)
		self.assertEqual(Angle(degrees=90), segment.SweepAngle)
		self.assertEqual("cap", segment.Value)

	def test_FromEllipse_EllipseNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = EllipticalSegment.FromEllipse(None, Angle(degrees=30), Angle(degrees=90))

		self.assertEqual("Parameter 'ellipse' is None.", str(context.exception))

	def test_FromEllipse_EllipseCircle(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = EllipticalSegment.FromEllipse(Circle(Point2D(1, 2), 2), Angle(degrees=30), Angle(degrees=90))

		self.assertEqual("Parameter 'ellipse' is not of type 'Ellipse'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Shapes.Circle'."], context.exception.__notes__)

	def test_FromEllipse_SweepAngleRange(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = EllipticalSegment.FromEllipse(Ellipse(Point2D(1, 2), 4, 2), Angle(degrees=30), Angle(degrees=360))

		self.assertEqual("Parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.", str(context.exception))

	def test_Representation(self) -> None:
		segment = EllipticalSegment(Point2D(1, 2), 4, 2, Angle.FromDegrees(30), Angle.FromDegrees(90))

		self.assertEqual("EllipticalSegment((1, 2), 4, 2, Angle(degrees=30), Angle(degrees=90))", repr(segment))


class Slots(Testcase):
	"""A class derived from a shape with ``slots=True`` gets its own slots and no instance dictionary."""

	def test_Shapes(self) -> None:
		for shapeClass in (
			Shape, Polygon, Polyline, Trapezium, Parallelogram, Rectangle, Square, Rhombus, Kite, RegularPolygon,
			EllipticalGeometry2D, Circle, Ellipse
		):
			self.assertIsInstance(shapeClass, ExtendedType)
			self.assertNotIn("__dict__", dir(shapeClass))

	def test_EllipticalGeometry2D(self) -> None:
		"""The center is a slot of the base-class, the radii and the direction are slots of the derived classes."""
		self.assertTupleEqual(("_center", ), EllipticalGeometry2D.__slots__)
		self.assertTupleEqual(("_radius", ), Circle.__slots__)
		self.assertTupleEqual(("_axisDirection", "_firstRadius", "_secondRadius", "_derivedElements"), Ellipse.__slots__)

	def test_Polygon(self) -> None:
		class LabeledPolygon(Polygon, metaclass=ExtendedType, slots=True):
			_label: str

			def __init__(self, points: tuple[Point2D, ...], label: str) -> None:
				super().__init__(points)
				self._label = label

		polygon = LabeledPolygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), "triangle")

		self.assertTupleEqual(("_label", ), LabeledPolygon.__slots__)
		self.assertFalse(hasattr(polygon, "__dict__"))
		self.assertEqual("triangle", polygon._label)

	def test_Polyline(self) -> None:
		class LabeledPolyline(Polyline, metaclass=ExtendedType, slots=True):
			_label: str

			def __init__(self, points: tuple[Point2D, ...], label: str) -> None:
				super().__init__(points)
				self._label = label

		polyline = LabeledPolyline((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), "path")

		self.assertTupleEqual(("_label", ), LabeledPolyline.__slots__)
		self.assertFalse(hasattr(polyline, "__dict__"))
		self.assertEqual("path", polyline._label)

	def test_Triangle(self) -> None:
		class LabeledTriangle(RightTriangle, metaclass=ExtendedType, slots=True):
			_label: str

			def __init__(self, p0: Point2D, p1: Point2D, p2: Point2D, label: str) -> None:
				super().__init__(p0, p1, p2)
				self._label = label

		triangle = LabeledTriangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3), "triangle")

		self.assertTupleEqual(("_label", ), LabeledTriangle.__slots__)
		self.assertFalse(hasattr(triangle, "__dict__"))
		self.assertEqual("triangle", triangle._label)

	def test_Trapezium(self) -> None:
		class LabeledTrapezium(Trapezium, metaclass=ExtendedType, slots=True):
			_label: str

			def __init__(self, p00: Point2D, p01: Point2D, p11: Point2D, p10: Point2D, label: str) -> None:
				super().__init__(p00, p01, p11, p10)
				self._label = label

		trapezium = LabeledTrapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3), "trapezium")

		self.assertTupleEqual(("_label", ), LabeledTrapezium.__slots__)
		self.assertFalse(hasattr(trapezium, "__dict__"))
		self.assertEqual("trapezium", trapezium._label)

	def test_Rectangle(self) -> None:
		class LabeledRectangle(Rectangle, metaclass=ExtendedType, slots=True):
			_label: str

			def __init__(self, p00: Point2D, p01: Point2D, p11: Point2D, p10: Point2D, label: str) -> None:
				super().__init__(p00, p01, p11, p10)
				self._label = label

		rectangle = LabeledRectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2), "rectangle")

		self.assertTupleEqual(("_label", ), LabeledRectangle.__slots__)
		self.assertFalse(hasattr(rectangle, "__dict__"))
		self.assertEqual("rectangle", rectangle._label)

	def test_Square(self) -> None:
		class LabeledSquare(Square, metaclass=ExtendedType, slots=True):
			_label: str

			def __init__(self, p00: Point2D, p01: Point2D, p11: Point2D, p10: Point2D, label: str) -> None:
				super().__init__(p00, p01, p11, p10)
				self._label = label

		square = LabeledSquare(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2), "square")

		self.assertTupleEqual(("_label", ), LabeledSquare.__slots__)
		self.assertFalse(hasattr(square, "__dict__"))
		self.assertEqual("square", square._label)

	def test_Kite(self) -> None:
		"""The index of the axis of symmetry is a slot of the kite."""
		class LabeledKite(Kite, metaclass=ExtendedType, slots=True):
			_label: str

			def __init__(self, p0: Point2D, p1: Point2D, p2: Point2D, p3: Point2D, label: str) -> None:
				super().__init__(p0, p1, p2, p3)
				self._label = label

		kite = LabeledKite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3), "kite")

		self.assertTupleEqual(("_axisIndex", ), Kite.__slots__)
		self.assertTupleEqual(("_label", ), LabeledKite.__slots__)
		self.assertFalse(hasattr(kite, "__dict__"))
		self.assertEqual("kite", kite._label)

	def test_Mixins(self) -> None:
		"""The equilateral and the regular polygon add no slots."""
		self.assertTupleEqual((), Square.__slots__)
		self.assertTupleEqual((), Rhombus.__slots__)
		self.assertTupleEqual((), EquilateralTriangle.__slots__)
		self.assertTupleEqual((), RegularPolygon.__slots__)

	def test_Circle(self) -> None:
		class LabeledCircle(Circle, metaclass=ExtendedType, slots=True):
			_label: str

			def __init__(self, center: Point2D, radius: int, label: str) -> None:
				super().__init__(center, radius)
				self._label = label

		circle = LabeledCircle(Point2D(1, 2), 3, "circle")

		self.assertTupleEqual(("_label", ), LabeledCircle.__slots__)
		self.assertFalse(hasattr(circle, "__dict__"))
		self.assertEqual("circle", circle._label)

	def test_Ellipse(self) -> None:
		class LabeledEllipse(Ellipse, metaclass=ExtendedType, slots=True):
			_label: str

			def __init__(self, center: Point2D, firstRadius: int, secondRadius: int, label: str) -> None:
				super().__init__(center, firstRadius, secondRadius)
				self._label = label

		ellipse = LabeledEllipse(Point2D(1, 2), 3, 2, "ellipse")

		self.assertTupleEqual(("_label", ), LabeledEllipse.__slots__)
		self.assertFalse(hasattr(ellipse, "__dict__"))
		self.assertEqual("ellipse", ellipse._label)


class Corners(Testcase):
	def test_Polygon(self) -> None:
		points = (Point2D(0, 0), Point2D(4, 0), Point2D(5, 3), Point2D(2, 5), Point2D(-1, 3))

		polygon = Polygon(points)

		for point in polygon.Points:
			self.assertIsInstance(point, Point2D)

		self.assertTupleEqual(
			((0, 0), (4, 0), (5, 3), (2, 5), (-1, 3)),
			tuple(point.ToTuple() for point in polygon.Points)
		)

	def test_Polygon_Copy(self) -> None:
		"""The corners are copies: moving a given point afterwards doesn't change the shape."""
		point0 = Point2D(0, 0)
		point1 = Point2D(4, 0)
		point2 = Point2D(2, 3)

		polygon = Polygon((point0, point1, point2))
		point0 += (5, 5)

		for given, corner in zip((point0, point1, point2), polygon.Points):
			self.assertIsNot(given, corner)

		self.assertTupleEqual((5, 5), point0.ToTuple())
		self.assertTupleEqual((0, 0), polygon.Points[0].ToTuple())

	def test_Polygon_Reference(self) -> None:
		"""With ``copyPoints=False``, the corners are the given points."""
		points = (Point2D(0, 0), Point2D(4, 0), Point2D(2, 3))

		polygon = Polygon(points, copyPoints=False)

		for given, corner in zip(points, polygon.Points):
			self.assertIs(given, corner)

	def test_Polyline(self) -> None:
		points = (Point2D(0, 0), Point2D(4, 0), Point2D(5, 3), Point2D(2, 5))

		polyline = Polyline(points)

		for point in polyline.Points:
			self.assertIsInstance(point, Point2D)

		self.assertTupleEqual(((0, 0), (4, 0), (5, 3), (2, 5)), tuple(point.ToTuple() for point in polyline.Points))

	def test_Polyline_Copy(self) -> None:
		"""The points are copies: moving a given point afterwards doesn't change the polyline."""
		point0 = Point2D(0, 0)
		point1 = Point2D(4, 0)

		polyline = Polyline((point0, point1))
		point0 += (5, 5)

		for given, vertex in zip((point0, point1), polyline.Points):
			self.assertIsNot(given, vertex)

		self.assertTupleEqual((5, 5), point0.ToTuple())
		self.assertTupleEqual((0, 0), polyline.Points[0].ToTuple())

	def test_Polyline_Reference(self) -> None:
		"""With ``copyPoints=False``, the points are the given points."""
		points = (Point2D(0, 0), Point2D(4, 0), Point2D(2, 3))

		polyline = Polyline(points, copyPoints=False)

		for given, vertex in zip(points, polyline.Points):
			self.assertIs(given, vertex)

	def test_Circle_Copy(self) -> None:
		"""The center is a copy: moving the given point afterwards doesn't change the circle."""
		center = Point2D(1, 2)

		circle = Circle(center, 3)
		center += (5, 5)

		self.assertIsNot(center, circle.Center)
		self.assertTupleEqual((6, 7), center.ToTuple())
		self.assertTupleEqual((1, 2), circle.Center.ToTuple())

	def test_Circle_Reference(self) -> None:
		"""With ``copyPoints=False``, the center is the given point."""
		center = Point2D(1, 2)

		circle = Circle(center, 3, copyPoints=False)

		self.assertIs(center, circle.Center)

	def test_Ellipse_Copy(self) -> None:
		"""The center is a copy: moving the given point afterwards doesn't change the ellipse."""
		center = Point2D(1, 2)

		ellipse = Ellipse(center, 3, 2)
		center += (5, 5)

		self.assertIsNot(center, ellipse.Center)
		self.assertTupleEqual((6, 7), center.ToTuple())
		self.assertTupleEqual((1, 2), ellipse.Center.ToTuple())

	def test_Ellipse_Reference(self) -> None:
		"""With ``copyPoints=False``, the center is the given point."""
		center = Point2D(1, 2)

		ellipse = Ellipse(center, 3, 2, copyPoints=False)

		self.assertIs(center, ellipse.Center)

	def test_Trapezium(self) -> None:
		point00 = Point2D(1, 1)
		point01 = Point2D(3, 1)
		point11 = Point2D(4, 3)
		point10 = Point2D(0, 3)

		trapezium = Trapezium(point00, point01, point11, point10)

		for point in trapezium.Points:
			self.assertIsInstance(point, Point2D)

		self.assertTupleEqual(((1, 1), (3, 1), (4, 3), (0, 3)), tuple(point.ToTuple() for point in trapezium.Points))

	def test_Trapezium_Copy(self) -> None:
		"""The corners are copies: moving a given point afterwards doesn't change the shape."""
		point00 = Point2D(1, 1)
		point01 = Point2D(3, 1)
		point11 = Point2D(4, 3)
		point10 = Point2D(0, 3)

		trapezium = Trapezium(point00, point01, point11, point10)
		point00 += (5, 5)

		for given, corner in zip((point00, point01, point11, point10), trapezium.Points):
			self.assertIsNot(given, corner)

		self.assertTupleEqual((6, 6), point00.ToTuple())
		self.assertTupleEqual((1, 1), trapezium.Points[0].ToTuple())


class Edges(Testcase):
	def test_Polygon(self) -> None:
		points = (Point2D(0, 0), Point2D(4, 0), Point2D(5, 3), Point2D(2, 5), Point2D(-1, 3))

		polygon = Polygon(points)

		for segment in polygon.Segments:
			self.assertIsInstance(segment, LineSegment2D)

		self.assertTupleEqual(
			(
				((0, 0), (4, 0)),
				((4, 0), (5, 3)),
				((5, 3), (2, 5)),
				((2, 5), (-1, 3)),
				((-1, 3), (0, 0))
			),
			tuple(segment.ToTuple() for segment in polygon.Segments)
		)

	def test_Polygon_SharedCorners(self) -> None:
		"""Each edge ends in the corner the next edge starts in, and both are the shape's corner object."""
		points = (Point2D(0, 0), Point2D(4, 0), Point2D(5, 3), Point2D(2, 5))

		polygon = Polygon(points)

		for index, segment in enumerate(polygon.Segments):
			self.assertIs(polygon.Points[index], segment.Start)
			self.assertIs(polygon.Points[(index + 1) % 4], segment.End)

	def test_Polyline(self) -> None:
		points = (Point2D(0, 0), Point2D(4, 0), Point2D(5, 3), Point2D(2, 5))

		polyline = Polyline(points)

		for segment in polyline.Segments:
			self.assertIsInstance(segment, LineSegment2D)

		self.assertTupleEqual(
			(
				((0, 0), (4, 0)),
				((4, 0), (5, 3)),
				((5, 3), (2, 5))
			),
			tuple(segment.ToTuple() for segment in polyline.Segments)
		)

	def test_Polyline_SharedPoints(self) -> None:
		"""Each edge ends in the point the next edge starts in, and both are the polyline's point object."""
		points = (Point2D(0, 0), Point2D(4, 0), Point2D(5, 3), Point2D(2, 5))

		polyline = Polyline(points)

		for index, segment in enumerate(polyline.Segments):
			self.assertIs(polyline.Points[index], segment.Start)
			self.assertIs(polyline.Points[index + 1], segment.End)

	def test_Polyline_Open(self) -> None:
		"""No edge connects the last point back to the first one."""
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		self.assertIs(polyline.Points[0], polyline.Segments[0].Start)
		self.assertIs(polyline.Points[-1], polyline.Segments[-1].End)
		for segment in polyline.Segments:
			self.assertIsNot(polyline.Points[0], segment.End)

	def test_Trapezium(self) -> None:
		point00 = Point2D(1, 1)
		point01 = Point2D(3, 1)
		point11 = Point2D(4, 3)
		point10 = Point2D(0, 3)

		trapezium = Trapezium(point00, point01, point11, point10)

		for segment in trapezium.Segments:
			self.assertIsInstance(segment, LineSegment2D)

		self.assertTupleEqual(
			(
				((1, 1), (3, 1)),
				((3, 1), (4, 3)),
				((4, 3), (0, 3)),
				((0, 3), (1, 1))
			),
			tuple(segment.ToTuple() for segment in trapezium.Segments)
		)

	def test_Trapezium_SharedCorners(self) -> None:
		"""Each edge ends in the corner the next edge starts in, and both are the shape's corner object."""
		point00 = Point2D(1, 1)
		point01 = Point2D(3, 1)
		point11 = Point2D(4, 3)
		point10 = Point2D(0, 3)

		trapezium = Trapezium(point00, point01, point11, point10)

		for index, segment in enumerate(trapezium.Segments):
			self.assertIs(trapezium.Points[index], segment.Start)
			self.assertIs(trapezium.Points[(index + 1) % 4], segment.End)


class Properties(Testcase):
	def test_Trapezium_Points(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))

		with self.assertRaises(AttributeError):
			trapezium.Points = (Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2))

		self.assertTupleEqual(((1, 1), (3, 1), (4, 3), (0, 3)), tuple(point.ToTuple() for point in trapezium.Points))

	def test_Trapezium_Segments(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))
		segments =  trapezium.Segments

		with self.assertRaises(AttributeError):
			trapezium.Segments = ()

		self.assertIs(segments, trapezium.Segments)

	def test_Polyline_Points(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0)))
		points =   polyline.Points

		with self.assertRaises(AttributeError):
			polyline.Points = (Point2D(1, 1), Point2D(2, 2))

		self.assertIs(points, polyline.Points)

	def test_Polyline_Segments(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0)))
		segments = polyline.Segments

		with self.assertRaises(AttributeError):
			polyline.Segments = ()

		self.assertIs(segments, polyline.Segments)

	def test_Ellipse_Radii(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		with self.assertRaises(AttributeError):
			ellipse.FirstRadius = 4

		with self.assertRaises(AttributeError):
			ellipse.SecondRadius = 4

		self.assertEqual(3, ellipse.FirstRadius)
		self.assertEqual(2, ellipse.SecondRadius)

	def test_Ellipse_Direction(self) -> None:
		"""The direction is the stored offset; the axes are new offsets."""
		ellipse =   Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(3, 4))
		direction = ellipse.AxisDirection

		with self.assertRaises(AttributeError):
			ellipse.AxisDirection = Offset2D(1, 0)

		with self.assertRaises(AttributeError):
			ellipse.FirstAxis = Offset2D(1, 0)

		with self.assertRaises(AttributeError):
			ellipse.SecondAxis = Offset2D(0, 1)

		self.assertIs(direction, ellipse.AxisDirection)
		self.assertIsNot(ellipse.FirstAxis, ellipse.FirstAxis)
		self.assertIsNot(ellipse.SecondAxis, ellipse.SecondAxis)
		self.assertTupleEqual((0.6, 0.8), ellipse.AxisDirection.ToTuple())


class Aliases(Testcase):
	def test_Trapezium_SameValue(self) -> None:
		"""The deprecated aliases ``points`` and ``segments`` warn, when read, and return the same tuples."""
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))

		with self.assertWarns(DeprecationWarning) as context:
			points = trapezium.points

		self.assertEqual(
			"Property 'Trapezium.points' is deprecated since pyTooling v10.2.0, use 'Trapezium.Points'. "
			"It's removed in pyTooling v11.",
			str(context.warning)
		)
		self.assertEqual(__file__, context.filename)
		self.assertEqual(str(context.warning), Trapezium.points.fget.__deprecated__)
		self.assertIs(trapezium.Points, points)

		with self.assertWarns(DeprecationWarning) as context:
			segments = trapezium.segments

		self.assertEqual(
			"Property 'Trapezium.segments' is deprecated since pyTooling v10.2.0, use 'Trapezium.Segments'. "
			"It's removed in pyTooling v11.",
			str(context.warning)
		)
		self.assertEqual(__file__, context.filename)
		self.assertEqual(str(context.warning), Trapezium.segments.fget.__deprecated__)
		self.assertIs(trapezium.Segments, segments)

	def test_Trapezium_points(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))
		corners =   [Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2)]

		with self.assertWarns(DeprecationWarning) as context:
			trapezium.points = corners

		self.assertEqual(
			"Property 'Trapezium.points' is deprecated since pyTooling v10.2.0, use 'Trapezium.Points'. "
			"It's removed in pyTooling v11.",
			str(context.warning)
		)
		self.assertEqual(__file__, context.filename)
		self.assertEqual(str(context.warning), Trapezium.points.fset.__deprecated__)
		self.assertIsInstance(trapezium.Points, tuple)
		self.assertEqual(4, len(trapezium.Points))
		for given, corner in zip(corners, trapezium.Points):
			self.assertIs(given, corner)

	def test_Trapezium_points_None(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))
		points =    trapezium.Points

		with self.assertWarns(DeprecationWarning), self.assertRaises(ValueError) as context:
			trapezium.points = None

		self.assertEqual("Parameter 'points' is None.", str(context.exception))
		self.assertIs(points, trapezium.Points)

	def test_Trapezium_points_int(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))
		points =    trapezium.Points

		with self.assertWarns(DeprecationWarning), self.assertRaises(TypeError) as context:
			trapezium.points = 4

		self.assertEqual("Parameter 'points' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertIs(points, trapezium.Points)

	def test_Trapezium_points_NoneElement(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))
		points =    trapezium.Points

		with self.assertWarns(DeprecationWarning), self.assertRaises(ValueError) as context:
			trapezium.points = (points[0], None, points[2], points[3])

		self.assertEqual("An element of parameter 'points' is None.", str(context.exception))
		self.assertIs(points, trapezium.Points)

	def test_Trapezium_points_strElement(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))
		points =    trapezium.Points

		with self.assertWarns(DeprecationWarning), self.assertRaises(TypeError) as context:
			trapezium.points = (points[0], "3, 1", points[2], points[3])

		self.assertEqual("An element of parameter 'points' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertIs(points, trapezium.Points)

	def test_Trapezium_segments(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))
		edges =     [LineSegment2D(Point2D(0, 0), Point2D(2, 0)), LineSegment2D(Point2D(2, 0), Point2D(2, 2)),
		             LineSegment2D(Point2D(2, 2), Point2D(0, 2)), LineSegment2D(Point2D(0, 2), Point2D(0, 0))]

		with self.assertWarns(DeprecationWarning) as context:
			trapezium.segments = edges

		self.assertEqual(
			"Property 'Trapezium.segments' is deprecated since pyTooling v10.2.0, use 'Trapezium.Segments'. "
			"It's removed in pyTooling v11.",
			str(context.warning)
		)
		self.assertEqual(__file__, context.filename)
		self.assertEqual(str(context.warning), Trapezium.segments.fset.__deprecated__)
		self.assertIsInstance(trapezium.Segments, tuple)
		self.assertEqual(4, len(trapezium.Segments))
		for given, edge in zip(edges, trapezium.Segments):
			self.assertIs(given, edge)

	def test_Trapezium_segments_None(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))
		segments =  trapezium.Segments

		with self.assertWarns(DeprecationWarning), self.assertRaises(ValueError) as context:
			trapezium.segments = None

		self.assertEqual("Parameter 'segments' is None.", str(context.exception))
		self.assertIs(segments, trapezium.Segments)

	def test_Trapezium_segments_int(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))
		segments =  trapezium.Segments

		with self.assertWarns(DeprecationWarning), self.assertRaises(TypeError) as context:
			trapezium.segments = 4

		self.assertEqual("Parameter 'segments' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertIs(segments, trapezium.Segments)

	def test_Trapezium_segments_NoneElement(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))
		segments =  trapezium.Segments

		with self.assertWarns(DeprecationWarning), self.assertRaises(ValueError) as context:
			trapezium.segments = (segments[0], None, segments[2], segments[3])

		self.assertEqual("An element of parameter 'segments' is None.", str(context.exception))
		self.assertIs(segments, trapezium.Segments)

	def test_Trapezium_segments_strElement(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))
		segments =  trapezium.Segments

		with self.assertWarns(DeprecationWarning), self.assertRaises(TypeError) as context:
			trapezium.segments = (segments[0], "(3, 1) → (4, 3)", segments[2], segments[3])

		self.assertEqual("An element of parameter 'segments' is not of type 'LineSegment2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertIs(segments, trapezium.Segments)


class Measurements(Testcase):
	def test_Circle_Diameter(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		self.assertEqual(6, circle.Diameter)
		self.assertIsInstance(circle.Diameter, int)

	def test_Circle_Diameter_float(self) -> None:
		circle = Circle(Point2D(1.0, 2.0), 1.25)

		self.assertEqual(2.5, circle.Diameter)

	def test_Circle_Perimeter(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		self.assertTrue(isclose(6 * pi, circle.Perimeter))

	def test_Circle_Area(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		self.assertTrue(isclose(9 * pi, circle.Area))

	def test_Polygon_Triangle(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		self.assertEqual(6.0, polygon.Area)
		self.assertTrue(isclose(4 + 2 * sqrt(13), polygon.Perimeter))

	def test_Polygon_Clockwise(self) -> None:
		"""The corners in clockwise order enclose the same area."""
		polygon = Polygon((Point2D(0, 0), Point2D(2, 3), Point2D(4, 0)))

		self.assertEqual(6.0, polygon.Area)

	def test_Polygon_Concave(self) -> None:
		"""An L-shape: a 4 x 1 bar and a 1 x 2 bar on top of it."""
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 1), Point2D(1, 1), Point2D(1, 3), Point2D(0, 3)))

		self.assertEqual(6.0, polygon.Area)
		self.assertEqual(14.0, polygon.Perimeter)

	def test_Polygon_Float(self) -> None:
		polygon = Polygon((Point2D(0.5, 0.5), Point2D(2.5, 0.5), Point2D(2.5, 1.5), Point2D(0.5, 1.5)))

		self.assertEqual(2.0, polygon.Area)
		self.assertEqual(6.0, polygon.Perimeter)

	def test_Polygon_StraightCorner(self) -> None:
		"""A corner in the middle of a straight side is allowed."""
		polygon = Polygon((Point2D(0, 0), Point2D(2, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2)))

		self.assertEqual(8.0, polygon.Area)
		self.assertEqual(12.0, polygon.Perimeter)

	def test_Trapezium(self) -> None:
		"""Parallel sides 6 and 3, height 2; the legs are sqrt(8) and sqrt(5) long."""
		trapezium = Trapezium(Point2D(0, 0), Point2D(6, 0), Point2D(4, 2), Point2D(1, 2))

		self.assertEqual(9.0, trapezium.Area)
		self.assertTrue(isclose(9 + sqrt(8) + sqrt(5), trapezium.Perimeter))

	def test_Trapezium_Clockwise(self) -> None:
		trapezium = Trapezium(Point2D(1, 2), Point2D(4, 2), Point2D(6, 0), Point2D(0, 0))

		self.assertEqual(9.0, trapezium.Area)

	def test_Rectangle(self) -> None:
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2))

		self.assertEqual(8.0, rectangle.Area)
		self.assertEqual(12.0, rectangle.Perimeter)

	def test_Rectangle_Rotated(self) -> None:
		"""A 2 x 1 rectangle rotated by 45 degrees."""
		rectangle = Rectangle(
			Point2D(0, 0),
			Point2D(sqrt(2), sqrt(2)),
			Point2D(sqrt(2) / 2, 3 * sqrt(2) / 2),
			Point2D(-sqrt(2) / 2, sqrt(2) / 2)
		)

		self.assertTrue(isclose(2, rectangle.Area))
		self.assertTrue(isclose(6, rectangle.Perimeter))

	def test_Square(self) -> None:
		square = Square(Point2D(1, 1), Point2D(3, 1), Point2D(3, 3), Point2D(1, 3))

		self.assertEqual(4.0, square.Area)
		self.assertEqual(8.0, square.Perimeter)

	def test_Rhombus(self) -> None:
		rhombus = Rhombus(Point2D(0, 0), Point2D(2, 1), Point2D(3, 3), Point2D(1, 2))

		self.assertEqual(3.0, rhombus.Area)
		self.assertTrue(isclose(4 * sqrt(5), rhombus.Perimeter))

	def test_Kite(self) -> None:
		"""The area of a kite is half the product of its diagonals' lengths."""
		kite = Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3))

		self.assertEqual(10.0, kite.Area)
		self.assertTrue(isclose(2 * sqrt(13) + 2 * sqrt(8), kite.Perimeter))

	def test_Square_Regular(self) -> None:
		square = Square(Point2D(0, 0), Point2D(4, 0), Point2D(4, 4), Point2D(0, 4))

		self.assertEqual(4.0, square.SideLength)
		self.assertEqual(Angle.FromDegrees(90), square.InnerAngle)
		self.assertIsInstance(square.InnerAngle.Degrees, int)
		self.assertEqual(2.0, square.Apothem)
		self.assertTrue(isclose(sqrt(8), square.Circumradius))

	def test_EquilateralTriangle_Regular(self) -> None:
		"""The apothem of an equilateral triangle is its inradius."""
		triangle = EquilateralTriangle(Point2D(0, 0), Point2D(2, 0), Point2D(1, sqrt(3)))

		self.assertEqual(2.0, triangle.SideLength)
		self.assertEqual(Angle.FromDegrees(60), triangle.InnerAngle)
		self.assertTrue(isclose(triangle.Inradius, triangle.Apothem))
		self.assertTrue(isclose(2 * sqrt(3) / 3, RegularPolygonMixin.Circumradius.fget(triangle)))

	def test_Rhombus_SideLength(self) -> None:
		rhombus = Rhombus(Point2D(0, 0), Point2D(2, 1), Point2D(3, 3), Point2D(1, 2))

		self.assertEqual(sqrt(5), rhombus.SideLength)

	def test_RegularPolygon(self) -> None:
		"""A hexagon with circumradius 2: six equilateral triangles with edges of length 2."""
		polygon = RegularPolygon.FromCenter(Point2D(0, 0), 6, 2)

		self.assertTrue(isclose(6 * sqrt(3), polygon.Area))
		self.assertTrue(isclose(12.0, polygon.Perimeter))
		self.assertTrue(isclose(2.0, polygon.SideLength))
		self.assertEqual(Angle.FromDegrees(120), polygon.InnerAngle)
		self.assertTrue(isclose(sqrt(3), polygon.Apothem))
		self.assertTrue(isclose(2.0, polygon.Circumradius))

	def test_Polyline_Length(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(3, 4), Point2D(3, 0), Point2D(1, 0)))

		self.assertEqual(11.0, polyline.Length)
		self.assertIsInstance(polyline.Length, float)

	def test_Polyline_Length_Moved(self) -> None:
		"""The length is computed on every access: it follows a moved point."""
		polyline = Polyline((Point2D(0, 0), Point2D(3, 0)))
		vertex =   polyline.Points[1]

		vertex += (0, 4)

		self.assertEqual(5.0, polyline.Length)

	def test_Ellipse_Area(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		self.assertTrue(isclose(6 * pi, ellipse.Area))

	def test_Ellipse_Perimeter(self) -> None:
		"""Ramanujan's approximation, compared with the exact value of the elliptic integral."""
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		self.assertTrue(isclose(15.865439589290589, ellipse.Perimeter, rel_tol=1e-9))

	def test_Ellipse_Perimeter_Flat(self) -> None:
		"""The approximation is slightly too small, at most by 0.04 %, for a very flat ellipse."""
		ellipse = Ellipse(Point2D(0, 0), 1, 0.000001)

		self.assertLess(ellipse.Perimeter, 4.0)
		self.assertTrue(isclose(4.0, ellipse.Perimeter, rel_tol=4.1e-4))

	def test_Ellipse_Rotated(self) -> None:
		"""A rotated ellipse has the area and perimeter of the axis-aligned one."""
		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(1, 1))
		aligned = Ellipse(Point2D(1, 2), 3, 2)

		self.assertEqual(aligned.Area, ellipse.Area)
		self.assertEqual(aligned.Perimeter, ellipse.Perimeter)

	def test_Ellipse_Perimeter_Circle(self) -> None:
		"""With equal radii, the approximation is the circle's perimeter."""
		ellipse = Ellipse(Point2D(1, 2), 3, 3)
		circle =  Circle(Point2D(1, 2), 3)

		self.assertTrue(isclose(circle.Perimeter, ellipse.Perimeter))
		self.assertTrue(isclose(circle.Area, ellipse.Area))


class Bounds(Testcase):
	def test_Polygon(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, -1), Point2D(5, 3), Point2D(-2, 5)))

		box = polygon.BoundingBox

		self.assertIs(BoundingBox2D, type(box))
		self.assertTupleEqual((-2, -1, 5, 5), box.ToTuple())

	def test_Polygon_Moved(self) -> None:
		"""The bounding box is computed on every access: it follows a moved corner."""
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))
		corner =  polygon.Points[2]

		corner += (0, 2)

		self.assertTupleEqual((0, 0, 4, 5), polygon.BoundingBox.ToTuple())

	def test_Polyline(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, -1), Point2D(5, 3), Point2D(-2, 5)))

		box = polyline.BoundingBox

		self.assertIs(BoundingBox2D, type(box))
		self.assertTupleEqual((-2, -1, 5, 5), box.ToTuple())

	def test_Polyline_Line(self) -> None:
		"""A horizontal polyline has a bounding box without height."""
		polyline = Polyline((Point2D(0, 1), Point2D(4, 1)))

		self.assertTupleEqual((0, 1, 4, 1), polyline.BoundingBox.ToTuple())

	def test_Trapezium(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))

		self.assertTupleEqual((0, 1, 4, 3), trapezium.BoundingBox.ToTuple())

	def test_Rectangle(self) -> None:
		"""A rectangle rotated against the axes: its bounding box is larger than the rectangle."""
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 2), Point2D(3, 4), Point2D(-1, 2))

		self.assertTupleEqual((-1, 0, 4, 4), rectangle.BoundingBox.ToTuple())

	def test_Circle(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		self.assertTupleEqual((-2, -1, 4, 5), circle.BoundingBox.ToTuple())

	def test_Ellipse(self) -> None:
		"""The default direction gives the exact values of the axis-aligned box, as floats."""
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		box = ellipse.BoundingBox

		self.assertTupleEqual((-2, 0, 4, 4), box.ToTuple())
		for value in box.ToTuple():
			self.assertIs(float, type(value))

	def test_Ellipse_Vertical(self) -> None:
		"""With the direction (0, 1), the first radius reaches in y-direction."""
		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(0, 1))

		self.assertTupleEqual((-1, -1, 3, 5), ellipse.BoundingBox.ToTuple())

	def test_Ellipse_Rotated(self) -> None:
		"""Rotated by 45 degrees, the box reaches sqrt(2 ** 2 / 2 + 1 ** 2 / 2) in both directions."""
		ellipse = Ellipse(Point2D(1, 2), 2, 1, direction=Offset2D(1, 1))

		box = ellipse.BoundingBox

		self.assertAlmostEqual(1 - sqrt(2.5), box.MinX)
		self.assertAlmostEqual(2 - sqrt(2.5), box.MinY)
		self.assertAlmostEqual(1 + sqrt(2.5), box.MaxX)
		self.assertAlmostEqual(2 + sqrt(2.5), box.MaxY)

	def test_Ellipse_Rotated_Asymmetric(self) -> None:
		"""With the direction (3, 4), the box reaches sqrt(1.8 ** 2 + 1.6 ** 2) and sqrt(2.4 ** 2 + 1.2 ** 2)."""
		ellipse = Ellipse(Point2D(0, 0), 3, 2, direction=Offset2D(3, 4))

		box = ellipse.BoundingBox

		self.assertAlmostEqual(-sqrt(5.8), box.MinX)
		self.assertAlmostEqual(-sqrt(7.2), box.MinY)
		self.assertAlmostEqual(sqrt(5.8), box.MaxX)
		self.assertAlmostEqual(sqrt(7.2), box.MaxY)

	def test_ReadOnly(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		with self.assertRaises(AttributeError):
			circle.BoundingBox = BoundingBox2D(0, 0, 1, 1)


class Chaining(Testcase):
	"""Move and the Mirror methods change the element in place and return it, so calls can be chained."""

	def test_Polygon(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		self.assertIs(polygon, polygon.Move(Offset2D(1, 1)))
		self.assertIs(polygon, polygon.MirrorX())
		self.assertIs(polygon, polygon.MirrorY())
		self.assertIs(polygon, polygon.MirrorAt(VerticalLine2D(0)))

	def test_Circle(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		self.assertIs(circle, circle.Move(Offset2D(1, 1)))
		self.assertIs(circle, circle.MirrorX())

	def test_Path(self) -> None:
		path = openPath()

		self.assertIs(path, path.Move(Offset2D(1, 1)))
		self.assertIs(path, path.MirrorY())

	def test_LineSegment(self) -> None:
		line = LineSegment2D(Point2D(0, 0), Point2D(4, 2))

		self.assertIs(line, line.Move(Offset2D(1, 1)))
		self.assertIs(line, line.MirrorAt(VerticalLine2D(0)))

	def test_Group(self) -> None:
		group = Group2D()

		self.assertIs(group, group.Move(Offset2D(1, 1)))

	def test_Canvas(self) -> None:
		canvas = Canvas2D()

		self.assertIs(canvas, canvas.Mirror())

	def test_Chain(self) -> None:
		"""A mirrored and moved copy, in one expression."""
		square = Square(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2))

		moved = square.Copy().MirrorX(Alignment2D.MaxX).Move(Offset2D(0, 1))

		self.assertIsInstance(moved, Square)
		self.assertIsNot(square, moved)
		self.assertTupleEqual(((4, 1), (2, 1), (2, 3), (4, 3)), tuple(point.ToTuple() for point in moved.Points))


class Moving(Testcase):
	def test_Polygon(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))
		corners = polygon.Points

		polygon.Move(Offset2D(1, 2))

		for corner, newCorner in zip(corners, polygon.Points):
			self.assertIs(corner, newCorner)

		self.assertTupleEqual(((1, 2), (5, 2), (3, 5)), tuple(point.ToTuple() for point in polygon.Points))
		self.assertTupleEqual(((1, 2), (5, 2)), polygon.Segments[0].ToTuple())

	def test_Polygon_None(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		with self.assertRaises(ValueError) as context:
			polygon.Move(None)

		self.assertEqual("Parameter 'offset' is None.", str(context.exception))

	def test_Polygon_tuple(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		with self.assertRaises(TypeError) as context:
			polygon.Move((1, 2))

		self.assertEqual("Parameter 'offset' is not of type 'BaseVector2D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)
		self.assertTupleEqual(((0, 0), (4, 0), (2, 3)), tuple(point.ToTuple() for point in polygon.Points))

	def test_Polyline(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))
		vertices = polyline.Points

		polyline.Move(Offset2D(1, 2))

		for vertex, newVertex in zip(vertices, polyline.Points):
			self.assertIs(vertex, newVertex)

		self.assertTupleEqual(((1, 2), (5, 2), (3, 5)), tuple(point.ToTuple() for point in polyline.Points))
		self.assertTupleEqual(((5, 2), (3, 5)), polyline.Segments[1].ToTuple())

	def test_Polyline_None(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0)))

		with self.assertRaises(ValueError) as context:
			polyline.Move(None)

		self.assertEqual("Parameter 'offset' is None.", str(context.exception))

	def test_Polyline_tuple(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0)))

		with self.assertRaises(TypeError) as context:
			polyline.Move((1, 2))

		self.assertEqual("Parameter 'offset' is not of type 'BaseVector2D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)
		self.assertTupleEqual(((0, 0), (4, 0)), tuple(point.ToTuple() for point in polyline.Points))

	def test_Polyline_Edge(self) -> None:
		"""Moving an edge moves the polyline's points it references."""
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		polyline.Segments[1].Move(Offset2D(0, -1))

		self.assertTupleEqual(((0, 0), (4, -1), (2, 2)), tuple(point.ToTuple() for point in polyline.Points))
		self.assertTupleEqual(((0, 0), (4, -1)), polyline.Segments[0].ToTuple())

	def test_Trapezium(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))

		trapezium.Move(Offset2D(-1, -1))

		self.assertTupleEqual(((0, 0), (2, 0), (3, 2), (-1, 2)), tuple(point.ToTuple() for point in trapezium.Points))
		self.assertTupleEqual(((-1, 2), (0, 0)), trapezium.Segments[3].ToTuple())

	def test_Trapezium_None(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))

		with self.assertRaises(ValueError) as context:
			trapezium.Move(None)

		self.assertEqual("Parameter 'offset' is None.", str(context.exception))

	def test_Trapezium_tuple(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))

		with self.assertRaises(TypeError) as context:
			trapezium.Move((1, 2))

		self.assertEqual("Parameter 'offset' is not of type 'BaseVector2D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_Square(self) -> None:
		square = Square(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2))

		square.Move(Offset2D(0.5, 1))

		self.assertTupleEqual((0.5, 1, 2.5, 3), square.BoundingBox.ToTuple())

	def test_Circle(self) -> None:
		circle = Circle(Point2D(1, 2), 3)
		center = circle.Center

		circle.Move(Offset2D(2, -2))

		self.assertIs(center, circle.Center)
		self.assertTupleEqual((3, 0), circle.Center.ToTuple())
		self.assertEqual(3, circle.Radius)

	def test_Circle_None(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		with self.assertRaises(ValueError) as context:
			circle.Move(None)

		self.assertEqual("Parameter 'offset' is None.", str(context.exception))

	def test_Circle_tuple(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		with self.assertRaises(TypeError) as context:
			circle.Move((1, 2))

		self.assertEqual("Parameter 'offset' is not of type 'BaseVector2D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)
		self.assertTupleEqual((1, 2), circle.Center.ToTuple())

	def test_Ellipse(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2)
		center =  ellipse.Center

		ellipse.Move(Offset2D(2, -2))

		self.assertIs(center, ellipse.Center)
		self.assertTupleEqual((3, 0), ellipse.Center.ToTuple())
		self.assertEqual(3, ellipse.FirstRadius)
		self.assertEqual(2, ellipse.SecondRadius)
		self.assertTupleEqual((1, 0), ellipse.AxisDirection.ToTuple())

	def test_Ellipse_None(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		with self.assertRaises(ValueError) as context:
			ellipse.Move(None)

		self.assertEqual("Parameter 'offset' is None.", str(context.exception))

	def test_Ellipse_tuple(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		with self.assertRaises(TypeError) as context:
			ellipse.Move((1, 2))

		self.assertEqual("Parameter 'offset' is not of type 'BaseVector2D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)
		self.assertTupleEqual((1, 2), ellipse.Center.ToTuple())


class Mirroring(Testcase):
	def test_Polygon_MirrorX(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))

		polygon.MirrorX(Alignment2D.MinX)

		self.assertTupleEqual(((0, 0), (-4, 1), (-2, 3)), tuple(point.ToTuple() for point in polygon.Points))
		self.assertTupleEqual(((0, 0), (-4, 1)), polygon.Segments[0].ToTuple())

	def test_Polygon_MirrorX_Default(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))

		polygon.MirrorX()

		self.assertTupleEqual(((4, 0), (0, 1), (2, 3)), tuple(point.ToTuple() for point in polygon.Points))
		self.assertEqual(BoundingBox2D(0, 0, 4, 3), polygon.BoundingBox)

	def test_Polygon_MirrorX_Edge(self) -> None:
		"""An edge mirrors the polygon's corners it references."""
		polygon = Polygon((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))

		polygon.Segments[1].MirrorX(Alignment2D.MaxX)

		self.assertTupleEqual(((0, 0), (4, 1), (6, 3)), tuple(point.ToTuple() for point in polygon.Points))

	def test_Polygon_MirrorX_AxisMinY(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))

		with self.assertRaises(ValueError) as context:
			polygon.MirrorX(Alignment2D.MinY)

		self.assertEqual(
			"Parameter 'axis' is not Alignment2D.MinX, Alignment2D.CenterX or Alignment2D.MaxX.",
			str(context.exception)
		)
		self.assertListEqual(["Got value 'Alignment2D.MinY'."], context.exception.__notes__)
		self.assertTupleEqual(((0, 0), (4, 1), (2, 3)), tuple(point.ToTuple() for point in polygon.Points))

	def test_Polygon_MirrorY(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))

		polygon.MirrorY(Alignment2D.MaxY)

		self.assertTupleEqual(((0, 6), (4, 5), (2, 3)), tuple(point.ToTuple() for point in polygon.Points))
		self.assertTupleEqual(((0, 6), (4, 5)), polygon.Segments[0].ToTuple())

	def test_Polygon_MirrorY_Default(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))

		polygon.MirrorY()

		self.assertTupleEqual(((0, 3), (4, 2), (2, 0)), tuple(point.ToTuple() for point in polygon.Points))
		self.assertEqual(BoundingBox2D(0, 0, 4, 3), polygon.BoundingBox)

	def test_Polygon_MirrorY_Edge(self) -> None:
		"""An edge mirrors the polygon's corners it references."""
		polygon = Polygon((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))

		polygon.Segments[0].MirrorY(Alignment2D.MinY)

		self.assertTupleEqual(((0, 0), (4, -1), (2, 3)), tuple(point.ToTuple() for point in polygon.Points))

	def test_Polygon_MirrorY_AxisNone(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))

		with self.assertRaises(ValueError) as context:
			polygon.MirrorY(None)

		self.assertEqual("Parameter 'axis' is None.", str(context.exception))
		self.assertTupleEqual(((0, 0), (4, 1), (2, 3)), tuple(point.ToTuple() for point in polygon.Points))

	def test_Polyline_MirrorX(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))

		polyline.MirrorX(Alignment2D.MinX, 1)

		self.assertTupleEqual(((2, 0), (-2, 1), (0, 3)), tuple(point.ToTuple() for point in polyline.Points))
		self.assertTupleEqual(((-2, 1), (0, 3)), polyline.Segments[1].ToTuple())

	def test_Polyline_MirrorX_Default(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))

		polyline.MirrorX()

		self.assertTupleEqual(((4, 0), (0, 1), (2, 3)), tuple(point.ToTuple() for point in polyline.Points))
		self.assertEqual(BoundingBox2D(0, 0, 4, 3), polyline.BoundingBox)

	def test_Polyline_MirrorX_Edge(self) -> None:
		"""An edge mirrors the polyline's points it references."""
		polyline = Polyline((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))

		polyline.Segments[1].MirrorX(Alignment2D.MaxX)

		self.assertTupleEqual(((0, 0), (4, 1), (6, 3)), tuple(point.ToTuple() for point in polyline.Points))

	def test_Polyline_MirrorX_AxisMinY(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))

		with self.assertRaises(ValueError) as context:
			polyline.MirrorX(Alignment2D.MinY)

		self.assertEqual(
			"Parameter 'axis' is not Alignment2D.MinX, Alignment2D.CenterX or Alignment2D.MaxX.",
			str(context.exception)
		)
		self.assertListEqual(["Got value 'Alignment2D.MinY'."], context.exception.__notes__)
		self.assertTupleEqual(((0, 0), (4, 1), (2, 3)), tuple(point.ToTuple() for point in polyline.Points))

	def test_Polyline_MirrorY(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))

		polyline.MirrorY(Alignment2D.MaxY)

		self.assertTupleEqual(((0, 6), (4, 5), (2, 3)), tuple(point.ToTuple() for point in polyline.Points))
		self.assertTupleEqual(((0, 6), (4, 5)), polyline.Segments[0].ToTuple())

	def test_Polyline_MirrorY_Default(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))

		polyline.MirrorY()

		self.assertTupleEqual(((0, 3), (4, 2), (2, 0)), tuple(point.ToTuple() for point in polyline.Points))
		self.assertEqual(BoundingBox2D(0, 0, 4, 3), polyline.BoundingBox)

	def test_Polyline_MirrorY_AxisNone(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))

		with self.assertRaises(ValueError) as context:
			polyline.MirrorY(None)

		self.assertEqual("Parameter 'axis' is None.", str(context.exception))
		self.assertTupleEqual(((0, 0), (4, 1), (2, 3)), tuple(point.ToTuple() for point in polyline.Points))

	def test_Trapezium_MirrorX(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))

		trapezium.MirrorX(Alignment2D.CenterX)

		self.assertTupleEqual(((3, 1), (1, 1), (0, 3), (4, 3)), tuple(point.ToTuple() for point in trapezium.Points))
		self.assertTupleEqual(((3, 1), (1, 1)), trapezium.Segments[0].ToTuple())

	def test_Trapezium_MirrorX_OffsetNone(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))

		with self.assertRaises(ValueError) as context:
			trapezium.MirrorX(Alignment2D.MinX, None)

		self.assertEqual("Parameter 'offset' is None.", str(context.exception))
		self.assertTupleEqual(((1, 1), (3, 1), (4, 3), (0, 3)), tuple(point.ToTuple() for point in trapezium.Points))

	def test_Trapezium_MirrorY(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))

		trapezium.MirrorY(Alignment2D.MinY, 1)

		self.assertTupleEqual(((1, 3), (3, 3), (4, 1), (0, 1)), tuple(point.ToTuple() for point in trapezium.Points))

	def test_Trapezium_MirrorY_OffsetStr(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))

		with self.assertRaises(TypeError) as context:
			trapezium.MirrorY(Alignment2D.MinY, "1")

		self.assertEqual("Parameter 'offset' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual(((1, 1), (3, 1), (4, 3), (0, 3)), tuple(point.ToTuple() for point in trapezium.Points))

	def test_Circle_MirrorX(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		circle.MirrorX(Alignment2D.MaxX, 1)

		self.assertTupleEqual((9, 2), circle.Center.ToTuple())
		self.assertEqual(3, circle.Radius)

	def test_Circle_MirrorX_MinX(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		circle.MirrorX(Alignment2D.MinX)

		self.assertTupleEqual((-5, 2), circle.Center.ToTuple())

	def test_Circle_MirrorX_AxisMaxY(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		with self.assertRaises(ValueError) as context:
			circle.MirrorX(Alignment2D.MaxY)

		self.assertEqual(
			"Parameter 'axis' is not Alignment2D.MinX, Alignment2D.CenterX or Alignment2D.MaxX.",
			str(context.exception)
		)
		self.assertListEqual(["Got value 'Alignment2D.MaxY'."], context.exception.__notes__)
		self.assertTupleEqual((1, 2), circle.Center.ToTuple())

	def test_Circle_MirrorY(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		circle.MirrorY(Alignment2D.MaxY)

		self.assertTupleEqual((1, 8), circle.Center.ToTuple())
		self.assertEqual(3, circle.Radius)

	def test_Circle_MirrorY_Default(self) -> None:
		"""A circle mirrored at its center stays in place."""
		circle = Circle(Point2D(1, 2), 3)

		circle.MirrorY()

		self.assertTupleEqual((1, 2), circle.Center.ToTuple())

	def test_Circle_MirrorY_AxisStr(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		with self.assertRaises(TypeError) as context:
			circle.MirrorY("MaxY")

		self.assertEqual("Parameter 'axis' is not of type 'Alignment2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual((1, 2), circle.Center.ToTuple())

	def test_Ellipse_MirrorX(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		ellipse.MirrorX(Alignment2D.MaxX, 1)

		self.assertTupleEqual((9, 2), ellipse.Center.ToTuple())
		self.assertEqual(3, ellipse.FirstRadius)
		self.assertEqual(2, ellipse.SecondRadius)
		self.assertTupleEqual((1, 0), ellipse.AxisDirection.ToTuple())

	def test_Ellipse_MirrorX_Rotated(self) -> None:
		"""Mirrored at its right edge, a rotated ellipse starts there and negates the direction's y-component."""
		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(3, 4))
		maxX =    ellipse.BoundingBox.MaxX

		ellipse.MirrorX(Alignment2D.MaxX)

		self.assertAlmostEqual(maxX, ellipse.BoundingBox.MinX)
		self.assertAlmostEqual(2, ellipse.Center.Y)
		self.assertTupleEqual((0.6, -0.8), ellipse.AxisDirection.ToTuple())

	def test_Ellipse_MirrorX_MinX(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		ellipse.MirrorX(Alignment2D.MinX)

		self.assertTupleEqual((-5, 2), ellipse.Center.ToTuple())

	def test_Ellipse_MirrorX_OffsetNone(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		with self.assertRaises(ValueError) as context:
			ellipse.MirrorX(Alignment2D.MinX, None)

		self.assertEqual("Parameter 'offset' is None.", str(context.exception))
		self.assertTupleEqual((1, 2), ellipse.Center.ToTuple())

	def test_Ellipse_MirrorY(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		ellipse.MirrorY(Alignment2D.MaxY)

		self.assertTupleEqual((1, 6), ellipse.Center.ToTuple())
		self.assertEqual(3, ellipse.FirstRadius)
		self.assertEqual(2, ellipse.SecondRadius)
		self.assertTupleEqual((1, 0), ellipse.AxisDirection.ToTuple())

	def test_Ellipse_MirrorY_Rotated(self) -> None:
		"""Mirrored at its center, a rotated ellipse keeps its center and negates the direction's y-component."""
		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(3, 4))

		ellipse.MirrorY()

		self.assertAlmostEqual(1, ellipse.Center.X)
		self.assertAlmostEqual(2, ellipse.Center.Y)
		self.assertTupleEqual((0.6, -0.8), ellipse.AxisDirection.ToTuple())

	def test_Ellipse_MirrorY_Default(self) -> None:
		"""An ellipse mirrored at its center stays in place."""
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		ellipse.MirrorY()

		self.assertTupleEqual((1, 2), ellipse.Center.ToTuple())

	def test_Ellipse_MirrorY_AxisStr(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		with self.assertRaises(TypeError) as context:
			ellipse.MirrorY("MaxY")

		self.assertEqual("Parameter 'axis' is not of type 'Alignment2D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual((1, 2), ellipse.Center.ToTuple())


class EllipseVectors(Testcase):
	def test_Direction_Vector(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=Vector2D(3, 4))

		self.assertIs(Vector2D, type(ellipse.AxisDirection))
		self.assertEqual(Vector2D(0.6, 0.8), ellipse.AxisDirection)

	def test_Direction_ReadOnly(self) -> None:
		"""The direction can't be changed, so it keeps length 1 and its sign rule."""
		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(0, 1))

		with self.assertRaises(AttributeError):
			ellipse.AxisDirection.YOffset = -1

		self.assertEqual(Vector2D(0, 1), ellipse.AxisDirection)

	def test_MirrorX_NewDirection(self) -> None:
		"""Mirroring replaces the direction; a direction taken before stays unchanged."""
		ellipse =   Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(3, 4))
		direction = ellipse.AxisDirection

		ellipse.MirrorX()

		self.assertIsNot(direction, ellipse.AxisDirection)
		self.assertIs(Vector2D, type(ellipse.AxisDirection))
		self.assertEqual(Vector2D(0.6, 0.8), direction)
		self.assertEqual(Vector2D(0.6, -0.8), ellipse.AxisDirection)

	def test_MirrorY_NewDirection(self) -> None:
		ellipse =   Ellipse(Point2D(1, 2), 3, 2, direction=Vector2D(3, 4))
		direction = ellipse.AxisDirection

		ellipse.MirrorY()

		self.assertIsNot(direction, ellipse.AxisDirection)
		self.assertEqual(Vector2D(0.6, 0.8), direction)
		self.assertEqual(Vector2D(0.6, -0.8), ellipse.AxisDirection)

	def test_MirrorAt_NewDirection(self) -> None:
		ellipse =   Ellipse(Point2D(1, 2), 3, 2)
		direction = ellipse.AxisDirection

		ellipse.MirrorAt(Line2D.FromPoints(Point2D(0, 0), Point2D(1, 1)))

		self.assertIsNot(direction, ellipse.AxisDirection)
		self.assertIs(Vector2D, type(ellipse.AxisDirection))
		self.assertEqual(Vector2D(1, 0), direction)
		self.assertTrue(isclose(0, ellipse.AxisDirection.XOffset, abs_tol=1e-15))
		self.assertTrue(isclose(1, ellipse.AxisDirection.YOffset))

	def test_Copy_SharesDirection(self) -> None:
		"""An immutable direction can be shared by a copy."""
		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=Vector2D(0, 1))

		for newEllipse in (ellipse.Copy(), copy(ellipse), deepcopy(ellipse)):
			self.assertEqual(ellipse.AxisDirection, newEllipse.AxisDirection)


class Ownership(Testcase):
	def test_Polygon(self) -> None:
		points = (Point2D(0, 0), Point2D(4, 0), Point2D(2, 3))

		polygon = Polygon(points)

		self.assertIsNone(polygon.Frame)
		for point in points:
			self.assertIsNone(point.Parent)

		for corner in polygon.Points:
			self.assertIs(polygon, corner.Parent)

	def test_Polygon_Edges(self) -> None:
		"""The edges are views: their parent is the polygon, which owns the corners."""
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		for segment in polygon.Segments:
			self.assertIs(polygon, segment.Parent)
			self.assertIs(polygon, segment.Start.Parent)
			self.assertIs(polygon, segment.End.Parent)

	def test_Polygon_Reference(self) -> None:
		points = (Point2D(0, 0), Point2D(4, 0), Point2D(2, 3))

		polygon = Polygon(points, copyPoints=False)

		for point in points:
			self.assertIs(polygon, point.Parent)

	def test_Polygon_Owned(self) -> None:
		circle = Circle(Point2D(1, 1), 1)
		point0 = Point2D(4, 0)

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = Polygon((point0, circle.Center, Point2D(2, 3)), copyPoints=False)

		self.assertEqual("Point is owned by another element already.", str(context.exception))
		self.assertListEqual(
			["Got point (1, 1) owned by Circle((1, 1), 1).", "Use 'copyPoints=True' to copy the point."],
			context.exception.__notes__
		)
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual("An element of parameter 'points' is owned by another element.", str(context.exception.__cause__))
		self.assertIs(circle, circle.Center.Parent)
		self.assertIsNone(point0.Parent)

	def test_Polygon_Owned_Copy(self) -> None:
		"""Owned points are fine to copy."""
		circle = Circle(Point2D(1, 1), 1)

		polygon = Polygon((Point2D(4, 0), circle.Center, Point2D(2, 3)))

		self.assertIs(circle, circle.Center.Parent)
		self.assertIs(polygon, polygon.Points[1].Parent)

	def test_Polygon_Twice(self) -> None:
		point = Point2D(0, 0)

		with self.assertRaises(DuplicatePointError) as context:
			_ = Polygon((point, Point2D(4, 0), point), copyPoints=False)

		self.assertEqual("Point is given twice.", str(context.exception))
		self.assertListEqual(
			["Got point (0, 0).", "Use 'copyPoints=True' to copy the points."],
			context.exception.__notes__
		)
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual("An element of parameter 'points' is given twice.", str(context.exception.__cause__))
		self.assertIsNone(point.Parent)

	def test_Polyline(self) -> None:
		points = (Point2D(0, 0), Point2D(4, 0), Point2D(2, 3))

		polyline = Polyline(points)

		self.assertIsNone(polyline.Frame)
		for point in points:
			self.assertIsNone(point.Parent)

		for vertex in polyline.Points:
			self.assertIs(polyline, vertex.Parent)

	def test_Polyline_Edges(self) -> None:
		"""The edges are views: their parent is the polyline, which owns the points."""
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		for segment in polyline.Segments:
			self.assertIs(polyline, segment.Parent)
			self.assertIs(polyline, segment.Start.Parent)
			self.assertIs(polyline, segment.End.Parent)

	def test_Polyline_Reference(self) -> None:
		points = (Point2D(0, 0), Point2D(4, 0), Point2D(2, 3))

		polyline = Polyline(points, copyPoints=False)

		for point in points:
			self.assertIs(polyline, point.Parent)

	def test_Polyline_Owned(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))
		point0 =  Point2D(5, 5)

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = Polyline((point0, polygon.Points[1]), copyPoints=False)

		self.assertEqual("Point is owned by another element already.", str(context.exception))
		self.assertListEqual(
			["Got point (4, 0) owned by Polygon((0, 0), (4, 0), (2, 3)).", "Use 'copyPoints=True' to copy the point."],
			context.exception.__notes__
		)
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual("An element of parameter 'points' is owned by another element.", str(context.exception.__cause__))
		self.assertIs(polygon, polygon.Points[1].Parent)
		self.assertIsNone(point0.Parent)

	def test_Polyline_Owned_Copy(self) -> None:
		"""Owned points are fine to copy."""
		circle = Circle(Point2D(1, 1), 1)

		polyline = Polyline((Point2D(4, 0), circle.Center))

		self.assertIs(circle, circle.Center.Parent)
		self.assertIs(polyline, polyline.Points[1].Parent)

	def test_Polyline_Twice(self) -> None:
		point = Point2D(0, 0)

		with self.assertRaises(DuplicatePointError) as context:
			_ = Polyline((point, Point2D(4, 0), point), copyPoints=False)

		self.assertEqual("Point is given twice.", str(context.exception))
		self.assertListEqual(
			["Got point (0, 0).", "Use 'copyPoints=True' to copy the points."],
			context.exception.__notes__
		)
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual("An element of parameter 'points' is given twice.", str(context.exception.__cause__))
		self.assertIsNone(point.Parent)

	def test_Polyline_Copy(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		newPolyline = polyline.Copy()

		for vertex in newPolyline.Points:
			self.assertIs(newPolyline, vertex.Parent)

		for vertex in polyline.Points:
			self.assertIs(polyline, vertex.Parent)

	def test_Polyline_copyPointsPositional(self) -> None:
		with self.assertRaises(TypeError):
			_ = Polyline((Point2D(0, 0), Point2D(4, 0)), False)

	def test_Polyline_Edge_Start(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0)))
		edge =     polyline.Segments[0]
		start =    edge.Start

		with self.assertRaises(NotOwnedError) as context:
			edge.Start = Point2D(1, 1)

		self.assertEqual("Segment doesn't own its start point.", str(context.exception))
		self.assertListEqual(
			["The segment is an edge of Polyline((0, 0), (4, 0)), which owns the point."],
			context.exception.__notes__
		)
		self.assertIs(start, edge.Start)

	def test_Trapezium(self) -> None:
		point00 = Point2D(1, 1)

		trapezium = Trapezium(point00, Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))

		self.assertIsNone(point00.Parent)
		for corner in trapezium.Points:
			self.assertIs(trapezium, corner.Parent)

		for segment in trapezium.Segments:
			self.assertIs(trapezium, segment.Parent)

	def test_Trapezium_points(self) -> None:
		"""The deprecated setter takes ownership of the assigned points and releases the previous corners."""
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))
		previous =  trapezium.Points
		corners =   (Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2))

		with self.assertWarns(DeprecationWarning):
			trapezium.points = corners

		for corner in corners:
			self.assertIs(trapezium, corner.Parent)

		for corner in previous:
			self.assertIsNone(corner.Parent)

	def test_Trapezium_points_Reordered(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))
		corners =   tuple(reversed(trapezium.Points))

		with self.assertWarns(DeprecationWarning):
			trapezium.points = corners

		self.assertTupleEqual(((0, 3), (4, 3), (3, 1), (1, 1)), tuple(point.ToTuple() for point in trapezium.Points))
		for corner in corners:
			self.assertIs(trapezium, corner.Parent)

	def test_Trapezium_points_Owned(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))
		circle =    Circle(Point2D(1, 1), 1)
		previous =  trapezium.Points

		with self.assertWarns(DeprecationWarning), self.assertRaises(AlreadyOwnedError) as context:
			trapezium.points = (Point2D(0, 0), circle.Center, Point2D(2, 2), Point2D(0, 2))

		self.assertEqual("Point is owned by another element already.", str(context.exception))
		self.assertListEqual(["Got point (1, 1) owned by Circle((1, 1), 1)."], context.exception.__notes__)
		self.assertEqual("An element of parameter 'points' is owned by another element.", str(context.exception.__cause__))
		self.assertIs(previous, trapezium.Points)

	def test_Trapezium_points_Twice(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))
		point =     Point2D(0, 0)

		with self.assertWarns(DeprecationWarning), self.assertRaises(DuplicatePointError) as context:
			trapezium.points = (point, Point2D(2, 0), point, Point2D(0, 2))

		self.assertEqual("Point is given twice.", str(context.exception))
		self.assertListEqual(["Got point (0, 0)."], context.exception.__notes__)
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual("An element of parameter 'points' is given twice.", str(context.exception.__cause__))
		self.assertIsNone(point.Parent)

	def test_Circle(self) -> None:
		center = Point2D(1, 2)

		circle = Circle(center, 3)

		self.assertIsNone(center.Parent)
		self.assertIs(circle, circle.Center.Parent)

	def test_Circle_Reference(self) -> None:
		center = Point2D(1, 2)

		circle = Circle(center, 3, copyPoints=False)

		self.assertIs(circle, center.Parent)

	def test_Circle_Reference_Failing(self) -> None:
		"""A failing radius check doesn't take ownership of the given center."""
		center = Point2D(1, 2)

		with self.assertRaises(ValueError) as context:
			_ = Circle(center, 0, copyPoints=False)

		self.assertEqual("Parameter 'radius' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '0'."], context.exception.__notes__)
		self.assertIsNone(center.Parent)

	def test_Circle_Owned(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = Circle(polygon.Points[2], 1, copyPoints=False)

		self.assertEqual("Point is owned by another element already.", str(context.exception))
		self.assertListEqual(
			["Got point (2, 3) owned by Polygon((0, 0), (4, 0), (2, 3)).", "Use 'copyPoints=True' to copy the point."],
			context.exception.__notes__
		)
		self.assertEqual("Parameter 'center' is owned by another element.", str(context.exception.__cause__))
		self.assertIs(polygon, polygon.Points[2].Parent)

	def test_Ellipse(self) -> None:
		center = Point2D(1, 2)

		ellipse = Ellipse(center, 3, 2)

		self.assertIsNone(center.Parent)
		self.assertIs(ellipse, ellipse.Center.Parent)

	def test_Ellipse_Reference(self) -> None:
		center = Point2D(1, 2)

		ellipse = Ellipse(center, 3, 2, copyPoints=False)

		self.assertIs(ellipse, center.Parent)

	def test_Ellipse_Reference_Failing(self) -> None:
		"""A failing radius check doesn't take ownership of the given center."""
		center = Point2D(1, 2)

		with self.assertRaises(ValueError) as context:
			_ = Ellipse(center, 3, 0, copyPoints=False)

		self.assertEqual("Parameter 'secondRadius' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '0'."], context.exception.__notes__)
		self.assertIsNone(center.Parent)

	def test_Ellipse_Owned(self) -> None:
		circle = Circle(Point2D(1, 1), 1)

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = Ellipse(circle.Center, 3, 2, copyPoints=False)

		self.assertEqual("Point is owned by another element already.", str(context.exception))
		self.assertListEqual(
			["Got point (1, 1) owned by Circle((1, 1), 1).", "Use 'copyPoints=True' to copy the point."],
			context.exception.__notes__
		)
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual("Parameter 'center' is owned by another element.", str(context.exception.__cause__))
		self.assertIs(circle, circle.Center.Parent)

	def test_Ellipse_Owned_Copy(self) -> None:
		"""An owned center is fine to copy."""
		circle = Circle(Point2D(1, 1), 1)

		ellipse = Ellipse(circle.Center, 3, 2)

		self.assertIs(circle, circle.Center.Parent)
		self.assertIs(ellipse, ellipse.Center.Parent)

	def test_Copy(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		newPolygon = polygon.Copy()

		for corner in newPolygon.Points:
			self.assertIs(newPolygon, corner.Parent)

		for corner in polygon.Points:
			self.assertIs(polygon, corner.Parent)

	def test_Edge(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		edge = LineSegment2D(polygon.Points[0], polygon.Points[2], copyPoints=False, parent=polygon)

		self.assertIs(polygon, edge.Parent)
		self.assertIs(polygon, edge.Start.Parent)
		self.assertEqual(3, len(polygon.Segments))

	def test_Polygon_copyPointsPositional(self) -> None:
		with self.assertRaises(TypeError):
			_ = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), False)

	def test_Circle_copyPointsPositional(self) -> None:
		with self.assertRaises(TypeError):
			_ = Circle(Point2D(1, 2), 3, False)

	def test_Ellipse_copyPointsPositional(self) -> None:
		with self.assertRaises(TypeError):
			_ = Ellipse(Point2D(1, 2), 3, 2, False)

	def test_Edge_copyPoints(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		with self.assertRaises(ValueError) as context:
			_ = LineSegment2D(polygon.Points[0], polygon.Points[2], parent=polygon)

		self.assertEqual("Parameter 'parent' is a shape, while 'copyPoints' is True.", str(context.exception))
		self.assertListEqual(
			["An edge references the points of its parent shape: use 'copyPoints=False'."],
			context.exception.__notes__
		)

	def test_Edge_NotOwned(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))
		start =   Point2D(0, 0)

		with self.assertRaises(NotOwnedError) as context:
			_ = LineSegment2D(start, polygon.Points[2], copyPoints=False, parent=polygon)

		self.assertEqual("Point isn't owned by the parent shape.", str(context.exception))
		self.assertListEqual(["Got point (0, 0) owned by None."], context.exception.__notes__)
		self.assertEqual("Parameter 'start' isn't owned by parameter 'parent'.", str(context.exception.__cause__))
		self.assertIsNone(start.Parent)

	def test_Edge_Start(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))
		edge =    polygon.Segments[0]
		start =   edge.Start

		with self.assertRaises(NotOwnedError) as context:
			edge.Start = Point2D(1, 1)

		self.assertEqual("Segment doesn't own its start point.", str(context.exception))
		self.assertListEqual(
			["The segment is an edge of Polygon((0, 0), (4, 0), (2, 3)), which owns the point."],
			context.exception.__notes__
		)
		self.assertIs(start, edge.Start)

	def test_Edge_End(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))
		edge =    polygon.Segments[0]
		end =     edge.End

		with self.assertRaises(NotOwnedError) as context:
			edge.End = Point2D(1, 1)

		self.assertEqual("Segment doesn't own its end point.", str(context.exception))
		self.assertIs(end, edge.End)

	def test_Edge_Move(self) -> None:
		"""Moving an edge moves the polygon's corners it references."""
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		polygon.Segments[0].Move(Offset2D(0, -1))

		self.assertTupleEqual(((0, -1), (4, -1), (2, 3)), tuple(point.ToTuple() for point in polygon.Points))


class Hashing(Testcase):
	"""Points, segments and shapes define no ``__eq__``: they hash by identity."""

	def test_Point(self) -> None:
		point1 = Point2D(1, 2)
		point2 = Point2D(1, 2)

		points = {point1, point2}

		self.assertEqual(2, len(points))
		self.assertIn(point1, points)
		self.assertIn(point2, points)

	def test_LineSegment(self) -> None:
		self.assertEqual(2, len({
			LineSegment2D(Point2D(1, 2), Point2D(4, 6)),
			LineSegment2D(Point2D(1, 2), Point2D(4, 6))
		}))

	def test_Polygon(self) -> None:
		self.assertEqual(2, len({
			Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3))),
			Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))
		}))

	def test_Polyline(self) -> None:
		self.assertEqual(2, len({
			Polyline((Point2D(0, 0), Point2D(4, 0))),
			Polyline((Point2D(0, 0), Point2D(4, 0)))
		}))

	def test_Trapezium(self) -> None:
		self.assertEqual(2, len({
			Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3)),
			Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))
		}))

	def test_Rectangle(self) -> None:
		self.assertEqual(2, len({
			Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2)),
			Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2))
		}))

	def test_Square(self) -> None:
		self.assertEqual(2, len({
			Square(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2)),
			Square(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2))
		}))

	def test_Circle(self) -> None:
		self.assertEqual(2, len({Circle(Point2D(1, 2), 3), Circle(Point2D(1, 2), 3)}))

	def test_Ellipse(self) -> None:
		self.assertEqual(2, len({Ellipse(Point2D(1, 2), 3, 2), Ellipse(Point2D(1, 2), 3, 2)}))

	def test_Offset2D(self) -> None:
		"""An offset compares by value, so it isn't hashable."""
		with self.assertRaises(TypeError):
			_ = hash(Offset2D(1, 2))

	def test_BoundingBox(self) -> None:
		"""A bounding box compares by value, so it isn't hashable."""
		with self.assertRaises(TypeError):
			_ = hash(BoundingBox2D(0, 0, 1, 1))


class Frames(Testcase):
	def test_Point(self) -> None:
		frame =   Group2D()
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), parent=frame)

		for corner in polygon.Points:
			self.assertIs(frame, corner.Frame)

		for segment in polygon.Segments:
			self.assertIs(frame, segment.Frame)

	def test_Point_Minus_Point(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), parent=Group2D())

		offset = polygon.Points[2] - polygon.Points[0]

		self.assertTupleEqual((2, 3), offset.ToTuple())

	def test_Point_Minus_Point_OtherFrame(self) -> None:
		polygon1 = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), parent=Group2D())
		polygon2 = Polygon((Point2D(1, 1), Point2D(5, 1), Point2D(3, 4)), parent=Group2D())

		with self.assertRaises(NotInSameFrameError) as context:
			_ = polygon2.Points[0] - polygon1.Points[0]

		self.assertEqual("Points are in different frames.", str(context.exception))
		self.assertListEqual(
			["Got points (1, 1) and (0, 0).", "Subtract the points' 'Absolute' positions instead."],
			context.exception.__notes__
		)
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual("Second operand is in another frame.", str(context.exception.__cause__))

	def test_Point_Minus_Point_NoFrame(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), parent=Group2D())

		with self.assertRaises(NotInSameFrameError):
			_ = polygon.Points[0] - Point2D(1, 1)

	def test_AngleTo_OtherFrame(self) -> None:
		polygon1 = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), parent=Group2D())
		polygon2 = Polygon((Point2D(1, 1), Point2D(5, 1), Point2D(3, 4)), parent=Group2D())

		with self.assertRaises(NotInSameFrameError) as context:
			_ = polygon1.Segments[0].AngleTo(polygon2.Segments[0])

		self.assertEqual("Line segments are in different frames.", str(context.exception))
		self.assertListEqual(["Got line segments ((0, 0) → (4, 0)) and ((1, 1) → (5, 1))."], context.exception.__notes__)
		self.assertEqual("Parameter 'other' is in another frame.", str(context.exception.__cause__))

	def test_AngleTo_SameFrame(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 3)), parent=Group2D())

		angle = polygon.Segments[0].AngleTo(polygon.Segments[1])

		self.assertTrue(isclose(pi / 2, angle))


class FramedPoints(Testcase):
	def test_Parent(self) -> None:
		"""A point with a shape as parent is in the shape's frame, but not one of its points."""
		frame =   Group2D()
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), parent=frame)

		point = Point2D(1, 1, parent=polygon)

		self.assertIs(polygon, point.Parent)
		self.assertIs(frame, point.Frame)
		self.assertEqual(3, len(polygon.Points))
		self.assertTupleEqual((1, 1), (point - polygon.Points[0]).ToTuple())


class Copy(Testcase):
	def test_Polygon(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(5, 3), Point2D(2, 5), Point2D(-1, 3)))

		newPolygon =   polygon.Copy()
		movedCorner =  newPolygon.Points[0]
		movedCorner += (1, 1)

		self.assertIs(Polygon, type(newPolygon))
		self.assertIsNot(polygon, newPolygon)
		for corner, newCorner in zip(polygon.Points, newPolygon.Points):
			self.assertIsNot(corner, newCorner)

		self.assertTupleEqual((0, 0), polygon.Points[0].ToTuple())
		self.assertTupleEqual((1, 1), newPolygon.Points[0].ToTuple())

	def test_Polygon_SharedCorners(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(5, 3), Point2D(2, 5), Point2D(-1, 3)))

		newPolygon = polygon.Copy()

		points = newPolygon.Points
		for index, segment in enumerate(newPolygon.Segments):
			self.assertIs(points[index], segment.Start)
			self.assertIs(points[(index + 1) % len(points)], segment.End)

	def test_Polygon_copy(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		newPolygon = copy(polygon)

		self.assertIs(Polygon, type(newPolygon))
		self.assertTupleEqual(((0, 0), (4, 0), (2, 3)), tuple(point.ToTuple() for point in newPolygon.Points))
		for corner, newCorner in zip(polygon.Points, newPolygon.Points):
			self.assertIsNot(corner, newCorner)

	def test_Polygon_deepcopy(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		newPolygon = deepcopy(polygon)

		self.assertIs(Polygon, type(newPolygon))
		self.assertTupleEqual(((0, 0), (4, 0), (2, 3)), tuple(point.ToTuple() for point in newPolygon.Points))
		for corner, newCorner in zip(polygon.Points, newPolygon.Points):
			self.assertIsNot(corner, newCorner)

		points = newPolygon.Points
		for index, segment in enumerate(newPolygon.Segments):
			self.assertIs(points[index], segment.Start)
			self.assertIs(points[(index + 1) % len(points)], segment.End)

	def test_Polygon_deepcopy_Group(self) -> None:
		"""A deep copy owns its corners and isn't in the group of the original."""
		group =   Group2D()
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), parent=group)

		newPolygon = deepcopy(polygon)

		self.assertIs(Polygon, type(newPolygon))
		self.assertIsNone(newPolygon.Parent)
		for corner in newPolygon.Points:
			self.assertIs(newPolygon, corner.Parent)

		for segment in newPolygon.Segments:
			self.assertIs(newPolygon, segment.Parent)

		self.assertTupleEqual((polygon, ), group.Children)

	def test_Polyline(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(5, 3), Point2D(2, 5)))

		newPolyline = polyline.Copy()
		movedVertex = newPolyline.Points[0]
		movedVertex += (1, 1)

		self.assertIs(Polyline, type(newPolyline))
		self.assertIsNot(polyline, newPolyline)
		for vertex, newVertex in zip(polyline.Points, newPolyline.Points):
			self.assertIsNot(vertex, newVertex)

		self.assertEqual(3, len(newPolyline.Segments))
		self.assertTupleEqual((0, 0), polyline.Points[0].ToTuple())
		self.assertTupleEqual((1, 1), newPolyline.Points[0].ToTuple())

	def test_Polyline_SharedPoints(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(5, 3), Point2D(2, 5)))

		newPolyline = polyline.Copy()

		points = newPolyline.Points
		for index, segment in enumerate(newPolyline.Segments):
			self.assertIs(points[index], segment.Start)
			self.assertIs(points[index + 1], segment.End)

	def test_Polyline_copy(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		newPolyline = copy(polyline)

		self.assertIs(Polyline, type(newPolyline))
		self.assertTupleEqual(((0, 0), (4, 0), (2, 3)), tuple(point.ToTuple() for point in newPolyline.Points))
		for vertex, newVertex in zip(polyline.Points, newPolyline.Points):
			self.assertIsNot(vertex, newVertex)

	def test_Polyline_deepcopy(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		newPolyline = deepcopy(polyline)

		self.assertIs(Polyline, type(newPolyline))
		self.assertTupleEqual(((0, 0), (4, 0), (2, 3)), tuple(point.ToTuple() for point in newPolyline.Points))
		for vertex, newVertex in zip(polyline.Points, newPolyline.Points):
			self.assertIsNot(vertex, newVertex)

		points = newPolyline.Points
		for index, segment in enumerate(newPolyline.Segments):
			self.assertIs(points[index], segment.Start)
			self.assertIs(points[index + 1], segment.End)

	def test_Trapezium(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))

		newTrapezium = trapezium.Copy()
		movedCorner =  newTrapezium.Points[0]
		movedCorner += (1, 1)

		self.assertIs(Trapezium, type(newTrapezium))
		self.assertIsNot(trapezium, newTrapezium)
		for corner, newCorner in zip(trapezium.Points, newTrapezium.Points):
			self.assertIsNot(corner, newCorner)

		self.assertTupleEqual((1, 1), trapezium.Points[0].ToTuple())
		self.assertTupleEqual((2, 2), newTrapezium.Points[0].ToTuple())

	def test_Trapezium_SharedCorners(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))

		newTrapezium = trapezium.Copy()

		points = newTrapezium.Points
		for index, segment in enumerate(newTrapezium.Segments):
			self.assertIs(points[index], segment.Start)
			self.assertIs(points[(index + 1) % 4], segment.End)

	def test_Trapezium_copy(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))

		newTrapezium = copy(trapezium)

		self.assertIs(Trapezium, type(newTrapezium))
		self.assertTupleEqual(((1, 1), (3, 1), (4, 3), (0, 3)), tuple(point.ToTuple() for point in newTrapezium.Points))
		for corner, newCorner in zip(trapezium.Points, newTrapezium.Points):
			self.assertIsNot(corner, newCorner)

	def test_Trapezium_deepcopy(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))

		newTrapezium = deepcopy(trapezium)

		self.assertIs(Trapezium, type(newTrapezium))
		self.assertTupleEqual(((1, 1), (3, 1), (4, 3), (0, 3)), tuple(point.ToTuple() for point in newTrapezium.Points))
		for corner, newCorner in zip(trapezium.Points, newTrapezium.Points):
			self.assertIsNot(corner, newCorner)

		points = newTrapezium.Points
		for index, segment in enumerate(newTrapezium.Segments):
			self.assertIs(points[index], segment.Start)
			self.assertIs(points[(index + 1) % 4], segment.End)

	def test_Trapezium_deepcopy_Group(self) -> None:
		"""A deep copy owns its corners and isn't in the group of the original."""
		group =     Group2D()
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3), parent=group)

		newTrapezium = deepcopy(trapezium)

		self.assertIs(Trapezium, type(newTrapezium))
		self.assertIsNone(newTrapezium.Parent)
		for corner in newTrapezium.Points:
			self.assertIs(newTrapezium, corner.Parent)

		self.assertTupleEqual((trapezium, ), group.Children)

	def test_Rectangle(self) -> None:
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2))

		newRectangle = rectangle.Copy()

		self.assertIs(Rectangle, type(newRectangle))
		self.assertTupleEqual(((0, 0), (4, 0), (4, 2), (0, 2)), tuple(point.ToTuple() for point in newRectangle.Points))

	def test_Rectangle_copy(self) -> None:
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2))

		newRectangle = copy(rectangle)

		self.assertIs(Rectangle, type(newRectangle))
		self.assertTupleEqual(((0, 0), (4, 0), (4, 2), (0, 2)), tuple(point.ToTuple() for point in newRectangle.Points))

	def test_Rectangle_deepcopy(self) -> None:
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2))

		newRectangle = deepcopy(rectangle)

		self.assertIs(Rectangle, type(newRectangle))
		self.assertTupleEqual(((0, 0), (4, 0), (4, 2), (0, 2)), tuple(point.ToTuple() for point in newRectangle.Points))

	def test_Rectangle_deepcopy_Group(self) -> None:
		"""A deep copy owns its corners and isn't in the group of the original."""
		group =     Group2D()
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2), parent=group)

		newRectangle = deepcopy(rectangle)

		self.assertIs(Rectangle, type(newRectangle))
		self.assertIsNone(newRectangle.Parent)
		for corner in newRectangle.Points:
			self.assertIs(newRectangle, corner.Parent)

		self.assertTupleEqual((rectangle, ), group.Children)

	def test_Rectangle_MovedCorner(self) -> None:
		"""A copy checks the corners again: a rectangle whose corner was moved isn't a rectangle anymore."""
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2))
		corner =    rectangle.Points[2]
		corner +=   (1, 0)

		with self.assertRaises(ValueError):
			_ = rectangle.Copy()

	def test_Square(self) -> None:
		square = Square(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2))

		newSquare = square.Copy()

		self.assertIs(Square, type(newSquare))
		self.assertTupleEqual(((0, 0), (2, 0), (2, 2), (0, 2)), tuple(point.ToTuple() for point in newSquare.Points))

	def test_Square_copy(self) -> None:
		square = Square(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2))

		newSquare = copy(square)

		self.assertIs(Square, type(newSquare))
		self.assertTupleEqual(((0, 0), (2, 0), (2, 2), (0, 2)), tuple(point.ToTuple() for point in newSquare.Points))

	def test_Square_deepcopy(self) -> None:
		square = Square(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2))

		newSquare = deepcopy(square)

		self.assertIs(Square, type(newSquare))
		self.assertTupleEqual(((0, 0), (2, 0), (2, 2), (0, 2)), tuple(point.ToTuple() for point in newSquare.Points))

	def test_Square_deepcopy_Group(self) -> None:
		"""A deep copy owns its corners and isn't in the group of the original."""
		group =  Group2D()
		square = Square(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2), parent=group)

		newSquare = deepcopy(square)

		self.assertIs(Square, type(newSquare))
		self.assertIsNone(newSquare.Parent)
		for corner in newSquare.Points:
			self.assertIs(newSquare, corner.Parent)

		self.assertTupleEqual((square, ), group.Children)

	def test_Circle(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		newCircle =  circle.Copy()
		newCenter =  newCircle.Center
		newCenter += (1, 1)

		self.assertIs(Circle, type(newCircle))
		self.assertIsNot(circle, newCircle)
		self.assertIsNot(circle.Center, newCircle.Center)
		self.assertEqual(3, newCircle.Radius)
		self.assertTupleEqual((1, 2), circle.Center.ToTuple())
		self.assertTupleEqual((2, 3), newCircle.Center.ToTuple())

	def test_Circle_copy(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		newCircle = copy(circle)

		self.assertIs(Circle, type(newCircle))
		self.assertIsNot(circle.Center, newCircle.Center)
		self.assertEqual(3, newCircle.Radius)
		self.assertTupleEqual((1, 2), newCircle.Center.ToTuple())

	def test_Circle_deepcopy(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		newCircle = deepcopy(circle)

		self.assertIs(Circle, type(newCircle))
		self.assertIsNot(circle.Center, newCircle.Center)
		self.assertEqual(3, newCircle.Radius)
		self.assertTupleEqual((1, 2), newCircle.Center.ToTuple())

	def test_Circle_deepcopy_Group(self) -> None:
		"""A deep copy owns its center and isn't in the group of the original."""
		group =  Group2D()
		circle = Circle(Point2D(1, 2), 3, parent=group)

		newCircle = deepcopy(circle)

		self.assertIs(Circle, type(newCircle))
		self.assertIsNone(newCircle.Parent)
		self.assertIs(newCircle, newCircle.Center.Parent)
		self.assertTupleEqual((circle, ), group.Children)

	def test_Ellipse(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		newEllipse = ellipse.Copy()
		newCenter =  newEllipse.Center
		newCenter += (1, 1)

		self.assertIs(Ellipse, type(newEllipse))
		self.assertIsNot(ellipse, newEllipse)
		self.assertIsNot(ellipse.Center, newEllipse.Center)
		self.assertIs(newEllipse, newEllipse.Center.Parent)
		self.assertEqual(3, newEllipse.FirstRadius)
		self.assertEqual(2, newEllipse.SecondRadius)
		self.assertTupleEqual((1, 2), ellipse.Center.ToTuple())
		self.assertTupleEqual((2, 3), newEllipse.Center.ToTuple())
		self.assertTupleEqual((1, 0), newEllipse.AxisDirection.ToTuple())
		self.assertIs(int, type(newEllipse.AxisDirection.XOffset))

	def test_Ellipse_Direction(self) -> None:
		"""The copy holds a copy of the direction with the same values."""
		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(1, 2))

		newEllipse = ellipse.Copy()

		self.assertIsNot(ellipse.AxisDirection, newEllipse.AxisDirection)
		self.assertEqual(ellipse.AxisDirection, newEllipse.AxisDirection)

	def test_Ellipse_copy(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		newEllipse = copy(ellipse)

		self.assertIs(Ellipse, type(newEllipse))
		self.assertIsNot(ellipse.Center, newEllipse.Center)
		self.assertEqual(3, newEllipse.FirstRadius)
		self.assertEqual(2, newEllipse.SecondRadius)
		self.assertTupleEqual((1, 2), newEllipse.Center.ToTuple())

	def test_Ellipse_copy_Direction(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(1, 1))

		newEllipse = copy(ellipse)

		self.assertIsNot(ellipse.AxisDirection, newEllipse.AxisDirection)
		self.assertEqual(ellipse.AxisDirection, newEllipse.AxisDirection)

	def test_Ellipse_deepcopy(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		newEllipse = deepcopy(ellipse)

		self.assertIs(Ellipse, type(newEllipse))
		self.assertIsNot(ellipse.Center, newEllipse.Center)
		self.assertEqual(3, newEllipse.FirstRadius)
		self.assertEqual(2, newEllipse.SecondRadius)
		self.assertTupleEqual((1, 2), newEllipse.Center.ToTuple())

	def test_Ellipse_deepcopy_Direction(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(-7, 1))

		newEllipse = deepcopy(ellipse)

		self.assertIsNot(ellipse.AxisDirection, newEllipse.AxisDirection)
		self.assertEqual(ellipse.AxisDirection, newEllipse.AxisDirection)

	def test_Ellipse_deepcopy_Group(self) -> None:
		"""A deep copy owns its center and isn't in the group of the original."""
		group =   Group2D()
		ellipse = Ellipse(Point2D(1, 2), 3, 2, parent=group)

		newEllipse = deepcopy(ellipse)

		self.assertIs(Ellipse, type(newEllipse))
		self.assertIsNone(newEllipse.Parent)
		self.assertIs(newEllipse, newEllipse.Center.Parent)
		self.assertTupleEqual((ellipse, ), group.Children)


class Representation(Testcase):
	def test_Trapezium_repr(self) -> None:
		trapezium = Trapezium(Point2D(0, 0), Point2D(6, 0), Point2D(4, 2), Point2D(1, 2))

		self.assertEqual("Trapezium((0, 0), (6, 0), (4, 2), (1, 2))", repr(trapezium))

	def test_Rectangle_str(self) -> None:
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2))

		self.assertEqual("((0, 0) → (4, 0) → (4, 2) → (0, 2) → (0, 0))", str(rectangle))

	def test_Polygon_repr(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		self.assertEqual("Polygon((0, 0), (4, 0), (2, 3))", repr(polygon))

	def test_Polygon_str(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		self.assertEqual("((0, 0) → (4, 0) → (2, 3) → (0, 0))", str(polygon))

	def test_Polyline_repr(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		self.assertEqual("Polyline((0, 0), (4, 0), (2, 3))", repr(polyline))

	def test_Polyline_str(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		self.assertEqual("((0, 0) → (4, 0) → (2, 3))", str(polyline))

	def test_Circle_repr(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		self.assertEqual("Circle((1, 2), 3)", repr(circle))

	def test_Circle_str(self) -> None:
		circle = Circle(Point2D(1.5, 2), 0.5)

		self.assertEqual("((1.5, 2), r=0.5)", str(circle))

	def test_Ellipse_repr(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		self.assertEqual("Ellipse((1, 2), 3, 2)", repr(ellipse))

	def test_Ellipse_repr_Direction(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(3, 4))

		self.assertEqual("Ellipse((1, 2), 3, 2, direction=(0.6, 0.8))", repr(ellipse))

	def test_Ellipse_repr_DefaultDirection(self) -> None:
		"""A given direction equal to the default isn't shown."""
		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(2, 0))

		self.assertEqual("Ellipse((1, 2), 3, 2)", repr(ellipse))

	def test_Ellipse_str(self) -> None:
		ellipse = Ellipse(Point2D(1.5, 2), 0.5, 1.25)

		self.assertEqual("((1.5, 2), r1=0.5, r2=1.25)", str(ellipse))

	def test_Ellipse_str_Direction(self) -> None:
		ellipse = Ellipse(Point2D(1.5, 2), 0.5, 1.25, direction=Offset2D(0, -1))

		self.assertEqual("((1.5, 2), r1=0.5, r2=1.25, direction=(0, 1))", str(ellipse))


class ElementData(Testcase):
	def test_Polygon(self) -> None:
		value =   object()
		pairs =   {"layer": 1}
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), value=value, keyValuePairs=pairs)

		self.assertIs(value, polygon.Value)
		self.assertEqual(1, polygon["layer"])
		self.assertIsNot(pairs, polygon._dict)

	def test_Polygon_Default(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		self.assertIsNone(polygon.Value)
		self.assertEqual(0, len(polygon))

	def test_Polygon_keyValuePairsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Polygon_Value(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), value=1)

		polygon.Value = "triangle"

		self.assertEqual("triangle", polygon.Value)

	def test_Polygon_Pairs(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		polygon["layer"] = 1

		self.assertEqual(1, len(polygon))
		self.assertIn("layer", polygon)
		self.assertEqual(1, polygon.get("layer"))
		self.assertListEqual(["layer"], list(polygon))

		del polygon["layer"]

		self.assertNotIn("layer", polygon)

	def test_Polygon_Copy(self) -> None:
		value =   [1, 2]
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), value=value, keyValuePairs={"layer": 1})

		newPolygon =          polygon.Copy()
		newPolygon["layer"] = 2

		self.assertIs(value, newPolygon.Value)
		self.assertEqual(1, polygon["layer"])
		self.assertEqual(2, newPolygon["layer"])

	def test_Polygon_copy(self) -> None:
		value =   [1, 2]
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), value=value, keyValuePairs={"layer": 1})

		newPolygon = copy(polygon)

		self.assertIs(value, newPolygon.Value)
		self.assertEqual(1, newPolygon["layer"])
		self.assertIsNot(polygon._dict, newPolygon._dict)

	def test_Polygon_deepcopy(self) -> None:
		value =   [1, 2]
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), value=value, keyValuePairs={"nets": ["a"]})

		newPolygon = deepcopy(polygon)

		self.assertIsNot(value, newPolygon.Value)
		self.assertListEqual([1, 2], newPolygon.Value)
		self.assertIsNot(polygon["nets"], newPolygon["nets"])

	def test_Polyline(self) -> None:
		value =    object()
		pairs =    {"layer": 1}
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), value=value, keyValuePairs=pairs)

		self.assertIs(value, polyline.Value)
		self.assertEqual(1, polyline["layer"])
		self.assertIsNot(pairs, polyline._dict)

	def test_Polyline_Default(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0)))

		self.assertIsNone(polyline.Value)
		self.assertEqual(0, len(polyline))

	def test_Polyline_keyValuePairsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Polyline((Point2D(0, 0), Point2D(4, 0)), keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Polyline_Value(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0)), value=1)

		polyline.Value = "wire"

		self.assertEqual("wire", polyline.Value)

	def test_Polyline_Pairs(self) -> None:
		"""The dictionary syntax addresses the key-value-pairs, not the points."""
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		polyline["layer"] = 1

		self.assertEqual(1, len(polyline))
		self.assertIn("layer", polyline)
		self.assertListEqual(["layer"], list(polyline))
		self.assertEqual(3, len(polyline.Points))

		del polyline["layer"]

		self.assertNotIn("layer", polyline)

	def test_Polyline_Copy(self) -> None:
		value =    [1, 2]
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0)), value=value, keyValuePairs={"layer": 1})

		newPolyline =          polyline.Copy()
		newPolyline["layer"] = 2

		self.assertIs(value, newPolyline.Value)
		self.assertEqual(1, polyline["layer"])
		self.assertEqual(2, newPolyline["layer"])

	def test_Polyline_copy(self) -> None:
		value =    [1, 2]
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0)), value=value, keyValuePairs={"layer": 1})

		newPolyline = copy(polyline)

		self.assertIs(value, newPolyline.Value)
		self.assertEqual(1, newPolyline["layer"])
		self.assertIsNot(polyline._dict, newPolyline._dict)

	def test_Polyline_deepcopy(self) -> None:
		value =    [1, 2]
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0)), value=value, keyValuePairs={"nets": ["a"]})

		newPolyline = deepcopy(polyline)

		self.assertIsNot(value, newPolyline.Value)
		self.assertListEqual([1, 2], newPolyline.Value)
		self.assertIsNot(polyline["nets"], newPolyline["nets"])

	def test_Polyline_Edges(self) -> None:
		"""The edges of a polyline carry no value and no key-value-pairs of their own."""
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), value=1, keyValuePairs={"layer": 1})

		for segment in polyline.Segments:
			self.assertIsNone(segment.Value)
			self.assertEqual(0, len(segment))

	def test_Trapezium(self) -> None:
		value =     object()
		trapezium = Trapezium(
			Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3),
			value=value,
			keyValuePairs={"layer": 1}
		)

		self.assertIs(value, trapezium.Value)
		self.assertEqual(1, trapezium["layer"])

	def test_Trapezium_keyValuePairsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3), keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Trapezium_Value(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))

		trapezium.Value =    "trapezium"
		trapezium["layer"] = 1

		self.assertEqual("trapezium", trapezium.Value)
		self.assertEqual(1, len(trapezium))

	def test_Trapezium_Copy(self) -> None:
		value =     [1, 2]
		trapezium = Trapezium(
			Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3),
			value=value,
			keyValuePairs={"layer": 1}
		)

		newTrapezium =          trapezium.Copy()
		newTrapezium["layer"] = 2

		self.assertIs(value, newTrapezium.Value)
		self.assertEqual(1, trapezium["layer"])
		self.assertEqual(2, newTrapezium["layer"])

	def test_Trapezium_deepcopy(self) -> None:
		value =     [1, 2]
		trapezium = Trapezium(
			Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3),
			value=value,
			keyValuePairs={"nets": ["a"]}
		)

		newTrapezium = deepcopy(trapezium)

		self.assertIs(Trapezium, type(newTrapezium))
		self.assertIsNot(value, newTrapezium.Value)
		self.assertListEqual([1, 2], newTrapezium.Value)
		self.assertIsNot(trapezium["nets"], newTrapezium["nets"])
		self.assertListEqual(["a"], newTrapezium["nets"])

	def test_Kite_Copy(self) -> None:
		value = [1, 2]
		kite =  Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3), value=value, keyValuePairs={"layer": 1})

		newKite =          kite.Copy()
		newKite["layer"] = 2

		self.assertIs(Kite, type(newKite))
		self.assertIsNot(kite.Points[0], newKite.Points[0])
		self.assertTupleEqual(((0, 0), (2, 3), (0, 5), (-2, 3)), tuple(point.ToTuple() for point in newKite.Points))
		self.assertIs(value, newKite.Value)
		self.assertEqual(1, kite["layer"])
		self.assertEqual(2, newKite["layer"])

	def test_Kite_deepcopy(self) -> None:
		value = [1, 2]
		kite =  Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3), value=value)

		newKite = deepcopy(kite)

		self.assertIs(Kite, type(newKite))
		self.assertIsNot(value, newKite.Value)
		self.assertListEqual([1, 2], newKite.Value)

	def test_RegularPolygon_Copy(self) -> None:
		polygon = RegularPolygon.FromCenter(Point2D(0, 0), 4, 1, value=[1, 2])

		newPolygon = polygon.Copy()

		self.assertIs(RegularPolygon, type(newPolygon))
		self.assertIsNot(polygon.Points[0], newPolygon.Points[0])
		self.assertTupleEqual(((1, 0), (0, 1), (-1, 0), (0, -1)), tuple(point.ToTuple() for point in newPolygon.Points))
		self.assertIs(polygon.Value, newPolygon.Value)

	def test_RegularPolygon_deepcopy(self) -> None:
		polygon = RegularPolygon.FromCenter(Point2D(0, 0), 4, 1, value=[1, 2])

		newPolygon = deepcopy(polygon)

		self.assertIs(RegularPolygon, type(newPolygon))
		self.assertIsNot(polygon.Value, newPolygon.Value)
		self.assertListEqual([1, 2], newPolygon.Value)

	def test_Rectangle(self) -> None:
		value =     object()
		rectangle = Rectangle(
			Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2),
			value=value,
			keyValuePairs={"layer": 1}
		)

		self.assertIs(value, rectangle.Value)
		self.assertEqual(1, rectangle["layer"])

	def test_Rectangle_keyValuePairsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2), keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Rectangle_Value(self) -> None:
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2))

		rectangle.Value =    "rectangle"
		rectangle["layer"] = 1

		self.assertEqual("rectangle", rectangle.Value)
		self.assertEqual(1, len(rectangle))

	def test_Rectangle_Copy(self) -> None:
		value =     [1, 2]
		rectangle = Rectangle(
			Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2),
			value=value,
			keyValuePairs={"layer": 1}
		)

		newRectangle =          rectangle.Copy()
		newRectangle["layer"] = 2

		self.assertIs(Rectangle, type(newRectangle))
		self.assertIs(value, newRectangle.Value)
		self.assertEqual(1, rectangle["layer"])
		self.assertEqual(2, newRectangle["layer"])

	def test_Rectangle_deepcopy(self) -> None:
		value =     [1, 2]
		rectangle = Rectangle(
			Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2),
			value=value,
			keyValuePairs={"nets": ["a"]}
		)

		newRectangle = deepcopy(rectangle)

		self.assertIs(Rectangle, type(newRectangle))
		self.assertIsNot(value, newRectangle.Value)
		self.assertListEqual([1, 2], newRectangle.Value)
		self.assertIsNot(rectangle["nets"], newRectangle["nets"])
		self.assertListEqual(["a"], newRectangle["nets"])

	def test_Square(self) -> None:
		value =  object()
		square = Square(
			Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2),
			value=value,
			keyValuePairs={"layer": 1}
		)

		self.assertIs(value, square.Value)
		self.assertEqual(1, square["layer"])

	def test_Square_keyValuePairsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Square(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2), keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Square_Value(self) -> None:
		square = Square(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2))

		square.Value =    "square"
		square["layer"] = 1

		self.assertEqual("square", square.Value)
		self.assertEqual(1, len(square))

	def test_Square_Copy(self) -> None:
		value =  [1, 2]
		square = Square(
			Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2),
			value=value,
			keyValuePairs={"layer": 1}
		)

		newSquare =          square.Copy()
		newSquare["layer"] = 2

		self.assertIs(Square, type(newSquare))
		self.assertIs(value, newSquare.Value)
		self.assertEqual(1, square["layer"])
		self.assertEqual(2, newSquare["layer"])

	def test_Square_deepcopy(self) -> None:
		value =  [1, 2]
		square = Square(
			Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2),
			value=value,
			keyValuePairs={"nets": ["a"]}
		)

		newSquare = deepcopy(square)

		self.assertIs(Square, type(newSquare))
		self.assertIsNot(value, newSquare.Value)
		self.assertListEqual([1, 2], newSquare.Value)
		self.assertIsNot(square["nets"], newSquare["nets"])
		self.assertListEqual(["a"], newSquare["nets"])

	def test_Circle(self) -> None:
		value =  object()
		circle = Circle(Point2D(1, 2), 3, value=value, keyValuePairs={"layer": 1})

		self.assertIs(value, circle.Value)
		self.assertEqual(1, circle["layer"])

	def test_Circle_keyValuePairsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Circle(Point2D(1, 2), 3, keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Circle_Value(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		circle.Value =    "circle"
		circle["layer"] = 1

		self.assertEqual("circle", circle.Value)
		self.assertEqual(1, len(circle))

	def test_Circle_Copy(self) -> None:
		value =  [1, 2]
		circle = Circle(Point2D(1, 2), 3, value=value, keyValuePairs={"layer": 1})

		newCircle =          circle.Copy()
		newCircle["layer"] = 2

		self.assertIs(value, newCircle.Value)
		self.assertEqual(1, circle["layer"])
		self.assertEqual(2, newCircle["layer"])

	def test_Circle_copy(self) -> None:
		value =  [1, 2]
		circle = Circle(Point2D(1, 2), 3, value=value, keyValuePairs={"layer": 1})

		newCircle = copy(circle)

		self.assertIs(value, newCircle.Value)
		self.assertIsNot(circle._dict, newCircle._dict)

	def test_Circle_deepcopy(self) -> None:
		value =  [1, 2]
		circle = Circle(Point2D(1, 2), 3, value=value, keyValuePairs={"nets": ["a"]})

		newCircle = deepcopy(circle)

		self.assertIs(Circle, type(newCircle))
		self.assertIsNot(value, newCircle.Value)
		self.assertListEqual([1, 2], newCircle.Value)
		self.assertIsNot(circle["nets"], newCircle["nets"])
		self.assertListEqual(["a"], newCircle["nets"])

	def test_Ellipse(self) -> None:
		value =   object()
		ellipse = Ellipse(Point2D(1, 2), 3, 2, value=value, keyValuePairs={"layer": 1})

		self.assertIs(value, ellipse.Value)
		self.assertEqual(1, ellipse["layer"])

	def test_Ellipse_keyValuePairsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Ellipse(Point2D(1, 2), 3, 2, keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Ellipse_Value(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		ellipse.Value =    "ellipse"
		ellipse["layer"] = 1

		self.assertEqual("ellipse", ellipse.Value)
		self.assertEqual(1, len(ellipse))

	def test_Ellipse_Copy(self) -> None:
		value =   [1, 2]
		ellipse = Ellipse(Point2D(1, 2), 3, 2, value=value, keyValuePairs={"layer": 1})

		newEllipse =          ellipse.Copy()
		newEllipse["layer"] = 2

		self.assertIs(value, newEllipse.Value)
		self.assertEqual(1, ellipse["layer"])
		self.assertEqual(2, newEllipse["layer"])

	def test_Ellipse_copy(self) -> None:
		value =   [1, 2]
		ellipse = Ellipse(Point2D(1, 2), 3, 2, value=value, keyValuePairs={"layer": 1})

		newEllipse = copy(ellipse)

		self.assertIs(value, newEllipse.Value)
		self.assertIsNot(ellipse._dict, newEllipse._dict)

	def test_Ellipse_deepcopy(self) -> None:
		value =   [1, 2]
		ellipse = Ellipse(Point2D(1, 2), 3, 2, value=value, keyValuePairs={"nets": ["a"]})

		newEllipse = deepcopy(ellipse)

		self.assertIs(Ellipse, type(newEllipse))
		self.assertIsNot(value, newEllipse.Value)
		self.assertListEqual([1, 2], newEllipse.Value)
		self.assertIsNot(ellipse["nets"], newEllipse["nets"])
		self.assertListEqual(["a"], newEllipse["nets"])

	def test_Path(self) -> None:
		value = object()
		pairs = {"layer": 1}
		path =  Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ), value=value, keyValuePairs=pairs)

		self.assertIs(value, path.Value)
		self.assertEqual(1, path["layer"])
		self.assertIsNot(pairs, path._dict)

	def test_Path_keyValuePairsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ), keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Path_Edges(self) -> None:
		"""An edge references the given segment's value and holds a shallow copy of its key-value-pairs."""
		value = object()
		line =  LineSegment2D(Point2D(0, 0), Point2D(4, 0), value=value, keyValuePairs={"net": "a"})
		arc =   ArcSegment2D(Point2D(4, 0), Point2D(0, 0), height=2, value=2, keyValuePairs={"net": "b"})

		path = Path((line, arc), closed=True)
		path.Segments[0]["net"] = "c"

		self.assertIs(value, path.Segments[0].Value)
		self.assertEqual(2, path.Segments[1].Value)
		self.assertEqual("b", path.Segments[1]["net"])
		self.assertEqual("a", line["net"])
		self.assertEqual(0, len(path))

	def test_Path_Copy(self) -> None:
		value = [1, 2]
		path =  Path(
			(QuadraticBezierSegment2D(Point2D(0, 0), Point2D(2, 4), Point2D(4, 0), value=3, keyValuePairs={"a": 1}), ),
			value=value,
			keyValuePairs={"layer": 1}
		)

		newPath =          path.Copy()
		newPath["layer"] = 2

		self.assertIs(value, newPath.Value)
		self.assertEqual(1, path["layer"])
		self.assertEqual(2, newPath["layer"])
		self.assertEqual(3, newPath.Segments[0].Value)
		self.assertEqual(1, newPath.Segments[0]["a"])
		self.assertIs(value, copy(path).Value)

	def test_Path_deepcopy(self) -> None:
		value = [1, 2]
		path =  Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ), value=value, keyValuePairs={"nets": ["a"]})

		newPath = deepcopy(path)

		self.assertIsNot(value, newPath.Value)
		self.assertListEqual([1, 2], newPath.Value)
		self.assertIsNot(path["nets"], newPath["nets"])
		self.assertIs(newPath, newPath.Points[0].Parent)


def openPath() -> Path:
	"""A line, a semicircle bulging to the right and a quadratic curve bulging upwards."""
	return Path((
		LineSegment2D(Point2D(0, 0), Point2D(4, 0)),
		ArcSegment2D(Point2D(4, 0), Point2D(4, 4), center=Point2D(4, 2), direction=SweepDirection.Counterclockwise),
		QuadraticBezierSegment2D(Point2D(4, 4), Point2D(2, 6), Point2D(0, 4))
	))


def closedPath() -> Path:
	"""A line and the upper semicircle back to its start."""
	return Path((
		LineSegment2D(Point2D(0, 0), Point2D(4, 0)),
		ArcSegment2D(Point2D(4, 0), Point2D(0, 0), center=Point2D(2, 0), direction=SweepDirection.Counterclockwise)
	), closed=True)


class PathInstantiation(Testcase):
	def test_Open(self) -> None:
		path = openPath()

		self.assertIsInstance(path, Shape)
		self.assertFalse(path.IsClosed)
		self.assertTupleEqual(((0, 0), (4, 0), (4, 4), (0, 4)), tuple(point.ToTuple() for point in path.Points))
		self.assertIs(LineSegment2D, type(path.Segments[0]))
		self.assertIs(ArcSegment2D, type(path.Segments[1]))
		self.assertIs(QuadraticBezierSegment2D, type(path.Segments[2]))

	def test_Open_Joints(self) -> None:
		"""Consecutive edges share their joint; the path owns every point."""
		path = openPath()
		line, arc, curve = path.Segments

		self.assertIs(path.Points[0], line.Start)
		self.assertIs(line.End, arc.Start)
		self.assertIs(arc.End, curve.Start)
		self.assertIs(path.Points[3], curve.End)
		for point in path.Points:
			self.assertIs(path, point.Parent)

		self.assertIsNone(arc.Center.Parent)
		self.assertIs(path, curve.ControlPoint.Parent)

	def test_Closed(self) -> None:
		path = closedPath()
		line, arc = path.Segments

		self.assertTrue(path.IsClosed)
		self.assertTupleEqual(((0, 0), (4, 0)), tuple(point.ToTuple() for point in path.Points))
		self.assertIs(line.Start, arc.End)
		self.assertIs(line.End, arc.Start)

	def test_Closed_Circle(self) -> None:
		"""Two semicircles close a path to a full circle."""
		path = Path((
			ArcSegment2D(Point2D(1, 0), Point2D(-1, 0), height=1),
			ArcSegment2D(Point2D(-1, 0), Point2D(1, 0), height=1)
		), closed=True)

		self.assertEqual(2, len(path.Points))
		self.assertIs(path.Segments[0].Start, path.Segments[1].End)
		self.assertEqual(BoundingBox2D(-1, -1, 1, 1), path.BoundingBox)

	def test_Segments_Copied(self) -> None:
		"""The given segments keep their points."""
		line = LineSegment2D(Point2D(0, 0), Point2D(4, 0))
		arc =  ArcSegment2D(Point2D(4, 0), Point2D(0, 0), center=Point2D(2, 0), direction=SweepDirection.Counterclockwise)

		path = Path((line, arc), closed=True)

		self.assertIsNot(line, path.Segments[0])
		self.assertIs(line, line.End.Parent)
		self.assertIs(arc, arc.End.Parent)
		self.assertIsNot(arc.End, path.Segments[1].End)

	def test_SegmentsNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Path(None)

		self.assertEqual("Parameter 'segments' is None.", str(context.exception))

	def test_SegmentsElement(self) -> None:
		"""An element iterates its key-value-pairs, so it isn't an iterable of elements."""
		with self.assertRaises(TypeError) as context:
			_ = Path(LineSegment2D(Point2D(0, 0), Point2D(1, 1)))

		self.assertEqual("Parameter 'segments' is a single element, not an iterable of elements.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.LineSegment2D'."], context.exception.__notes__)

	def test_SegmentsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Path(1)

		self.assertEqual("Parameter 'segments' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_SegmentNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), None))

		self.assertEqual("An element of parameter 'segments' is None.", str(context.exception))

	def test_SegmentPoint(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Path((Point2D(0, 0), ))

		self.assertEqual("An element of parameter 'segments' is not of type 'Segment2D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Point2D'."], context.exception.__notes__)

	def test_Gap(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), LineSegment2D(Point2D(4, 1), Point2D(4, 4))))

		self.assertEqual(
			"An element of parameter 'segments' doesn't start at the end point of the previous element.",
			str(context.exception)
		)
		self.assertListEqual(["Got end point (4, 0) and start point (4, 1)."], context.exception.__notes__)

	def test_Empty(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Path(())

		self.assertEqual("Parameter 'segments' is empty.", str(context.exception))

	def test_ClosedNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ), closed=None)

		self.assertEqual("Parameter 'closed' is None.", str(context.exception))

	def test_ClosedInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ), closed=1)

		self.assertEqual("Parameter 'closed' is not of type 'bool'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Closed_Open(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), LineSegment2D(Point2D(4, 0), Point2D(4, 4))), closed=True)

		self.assertEqual(
			"Parameter 'closed' is True, while the last segment doesn't end at the first segment's start.",
			str(context.exception)
		)
		self.assertListEqual(["Got start point (0, 0) and end point (4, 4)."], context.exception.__notes__)

	def test_ClosedPositional(self) -> None:
		with self.assertRaises(TypeError):
			_ = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ), True)

	def test_Open_EndAtStart(self) -> None:
		"""An open path ending at its start keeps two joints at that position."""
		path = Path((
			LineSegment2D(Point2D(0, 0), Point2D(4, 0)),
			ArcSegment2D(Point2D(4, 0), Point2D(0, 0), center=Point2D(2, 0), direction=SweepDirection.Counterclockwise)
		))

		self.assertEqual(3, len(path.Points))
		self.assertIsNot(path.Segments[0].Start, path.Segments[1].End)


class PathAppending(Testcase):
	def test_Append(self) -> None:
		"""The new edge starts at the path's last joint; the given segment stays as it is."""
		path =    Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ))
		arc =     ArcSegment2D(Point2D(4, 0), Point2D(4, 4), height=-2)
		lastEnd = path.Points[-1]

		path.AppendSegment(arc)

		line, edge = path.Segments

		self.assertIs(ArcSegment2D, type(edge))
		self.assertIsNot(arc, edge)
		self.assertIs(path, edge.Parent)
		self.assertIs(lastEnd, edge.Start)
		self.assertIs(line.End, edge.Start)
		self.assertTupleEqual(((0, 0), (4, 0), (4, 4)), tuple(point.ToTuple() for point in path.Points))
		self.assertIs(edge.End, path.Points[-1])
		self.assertIs(path, edge.End.Parent)
		self.assertIsNone(edge.Center.Parent)
		self.assertIs(arc, arc.Start.Parent)
		self.assertEqual(BoundingBox2D(0, 0, 6, 4), path.BoundingBox)

	def test_Append_Data(self) -> None:
		value = object()
		path =  Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ))

		path.AppendSegment(LineSegment2D(Point2D(4, 0), Point2D(4, 4), value=value, keyValuePairs={"net": "a"}))

		self.assertIs(value, path.Segments[1].Value)
		self.assertEqual("a", path.Segments[1]["net"])

	def test_Append_Edge(self) -> None:
		"""A segment owned by another element is copied, as by the initializer."""
		polygon = Polygon((Point2D(4, 0), Point2D(4, 4), Point2D(8, 0)))
		path =    Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ))

		path.AppendSegment(polygon.Segments[0])

		self.assertIs(path, path.Segments[1].Parent)
		self.assertIs(polygon, polygon.Segments[0].Parent)
		self.assertIs(polygon, polygon.Points[0].Parent)

	def test_Append_Move(self) -> None:
		"""The new joint is moved once."""
		path = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ))
		path.AppendSegment(QuadraticBezierSegment2D(Point2D(4, 0), Point2D(6, 2), Point2D(4, 4)))

		path.Move(Offset2D(1, 1))

		self.assertTupleEqual(((1, 1), (5, 1), (5, 5)), tuple(point.ToTuple() for point in path.Points))
		self.assertTupleEqual((7, 3), path.Segments[1].ControlPoint.ToTuple())

	def test_Append_None(self) -> None:
		path = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ))

		with self.assertRaises(ValueError) as context:
			path.AppendSegment(None)

		self.assertEqual("Parameter 'segment' is None.", str(context.exception))

	def test_Append_Point(self) -> None:
		path = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ))

		with self.assertRaises(TypeError) as context:
			path.AppendSegment(Point2D(4, 4))

		self.assertEqual("Parameter 'segment' is not of type 'Segment2D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Point2D'."], context.exception.__notes__)

	def test_Append_Gap(self) -> None:
		path = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ))

		with self.assertRaises(ValueError) as context:
			path.AppendSegment(LineSegment2D(Point2D(4, 1), Point2D(4, 4)))

		self.assertEqual("Parameter 'segment' doesn't start at the end point of the path.", str(context.exception))
		self.assertListEqual(["Got start point (4, 1), expected (4, 0)."], context.exception.__notes__)
		self.assertEqual(1, len(path.Segments))
		self.assertEqual(2, len(path.Points))

	def test_Append_Closed(self) -> None:
		path = closedPath()

		with self.assertRaises(InvalidOperationError) as context:
			path.AppendSegment(LineSegment2D(Point2D(0, 0), Point2D(-4, 0)))

		self.assertEqual("Path is closed.", str(context.exception))
		self.assertListEqual(["A closed path doesn't get opened by appending a segment."], context.exception.__notes__)
		self.assertEqual(2, len(path.Segments))

	def test_Prepend(self) -> None:
		"""The new edge ends at the path's first joint."""
		path =       Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ))
		firstStart = path.Points[0]

		path.PrependSegment(CubicBezierSegment2D(Point2D(-4, 0), Point2D(-4, 2), Point2D(0, 2), Point2D(0, 0)))

		edge, line = path.Segments

		self.assertIs(CubicBezierSegment2D, type(edge))
		self.assertIs(firstStart, edge.End)
		self.assertIs(line.Start, edge.End)
		self.assertTupleEqual(((-4, 0), (0, 0), (4, 0)), tuple(point.ToTuple() for point in path.Points))
		self.assertIs(edge.Start, path.Points[0])
		self.assertIs(path, edge.Start.Parent)
		self.assertIs(path, edge.ControlPoint1.Parent)

	def test_Prepend_None(self) -> None:
		path = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ))

		with self.assertRaises(ValueError) as context:
			path.PrependSegment(None)

		self.assertEqual("Parameter 'segment' is None.", str(context.exception))

	def test_Prepend_Tuple(self) -> None:
		path = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ))

		with self.assertRaises(TypeError) as context:
			path.PrependSegment((Point2D(-4, 0), Point2D(0, 0)))

		self.assertEqual("Parameter 'segment' is not of type 'Segment2D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_Prepend_Gap(self) -> None:
		path = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ))

		with self.assertRaises(ValueError) as context:
			path.PrependSegment(LineSegment2D(Point2D(-4, 0), Point2D(0, 1)))

		self.assertEqual("Parameter 'segment' doesn't end at the start point of the path.", str(context.exception))
		self.assertListEqual(["Got end point (0, 1), expected (0, 0)."], context.exception.__notes__)
		self.assertEqual(1, len(path.Segments))

	def test_Prepend_Closed(self) -> None:
		path = closedPath()

		with self.assertRaises(InvalidOperationError) as context:
			path.PrependSegment(LineSegment2D(Point2D(-4, 0), Point2D(0, 0)))

		self.assertEqual("Path is closed.", str(context.exception))
		self.assertListEqual(["A closed path doesn't get opened by prepending a segment."], context.exception.__notes__)


class PathGeometry(Testcase):
	def test_Length(self) -> None:
		self.assertEqual(4 + 2 * pi, closedPath().Length)

	def test_Length_Bezier(self) -> None:
		"""A line of length 4, a semicircle of length 2 pi and a parabola of length 2 sqrt(2) + 2 asinh(1)."""
		self.assertAlmostEqual(4 + 2 * pi + 2 * sqrt(2) + 2 * asinh(1), openPath().Length, places=9)

	def test_BoundingBox_Open(self) -> None:
		"""The arc bulges to x = 6, the curve to y = 5."""
		self.assertEqual(BoundingBox2D(0, 0, 6, 5), openPath().BoundingBox)

	def test_BoundingBox_Closed(self) -> None:
		self.assertEqual(BoundingBox2D(0, 0, 4, 2), closedPath().BoundingBox)

	def test_BoundingBox_Cubic(self) -> None:
		path = Path((
			CubicBezierSegment2D(Point2D(0, 0), Point2D(6, 0), Point2D(6, 6), Point2D(0, 6)),
			LineSegment2D(Point2D(0, 6), Point2D(0, 0))
		), closed=True)

		self.assertEqual(BoundingBox2D(0, 0, 4.5, 6), path.BoundingBox)

	def test_ReadOnly(self) -> None:
		path = closedPath()

		with self.assertRaises(AttributeError):
			path.Segments = ()

		with self.assertRaises(AttributeError):
			path.IsClosed = False


class PathOwnership(Testcase):
	def test_MoveJoint(self) -> None:
		"""Moving a joint moves the arc's start point; the arc keeps its relative height, so its circle follows."""
		path =  closedPath()
		line, arc = path.Segments
		joint = line.End

		joint += Offset2D(4, 0)

		self.assertIs(joint, arc.Start)
		self.assertEqual(-4, arc.Height)
		self.assertTupleEqual((4.0, 0.0), arc.Center.ToTuple())
		self.assertEqual(4, arc.Radius)
		self.assertIs(SweepDirection.Counterclockwise, arc.Direction)
		self.assertEqual(BoundingBox2D(0, 0, 8, 4), path.BoundingBox)

	def test_Edge_ToGroup(self) -> None:
		path = closedPath()

		with self.assertRaises(AlreadyOwnedError):
			path.Segments[0].Parent = Group2D()

		self.assertIs(path, path.Segments[0].Parent)

	def test_Edge_Start(self) -> None:
		"""An edge doesn't own its points, so it can't replace them."""
		path = openPath()
		line = path.Segments[0]

		with self.assertRaises(NotOwnedError):
			line.Start = Point2D(-1, 0)

		self.assertIs(path.Points[0], line.Start)

	def test_Edge_Arc_End(self) -> None:
		path = openPath()
		arc =  path.Segments[1]

		with self.assertRaises(NotOwnedError):
			arc.End = Point2D(6, 2)

	def test_Edge_Move(self) -> None:
		"""Moving an edge moves the joints it shares with its neighbours."""
		path = openPath()

		path.Segments[0].Move(Offset2D(0, -1))

		self.assertTupleEqual((4, -1), path.Segments[1].Start.ToTuple())


class PathMoving(Testcase):
	def test_Move(self) -> None:
		"""Each joint moves once, the arc's center and the curve's control point move along."""
		path = openPath()

		path.Move(Offset2D(10, 20))

		self.assertTupleEqual(((10, 20), (14, 20), (14, 24), (10, 24)), tuple(point.ToTuple() for point in path.Points))
		self.assertTupleEqual((14, 22), path.Segments[1].Center.ToTuple())
		self.assertTupleEqual((12, 26), path.Segments[2].ControlPoint.ToTuple())
		self.assertEqual(BoundingBox2D(10, 20, 16, 25), path.BoundingBox)

	def test_Move_None(self) -> None:
		path = openPath()

		with self.assertRaises(ValueError) as context:
			path.Move(None)

		self.assertEqual("Parameter 'offset' is None.", str(context.exception))

	def test_Move_Tuple(self) -> None:
		path = openPath()

		with self.assertRaises(TypeError) as context:
			path.Move((1, 1))

		self.assertEqual("Parameter 'offset' is not of type 'BaseVector2D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)


class ObliqueMirroring(Testcase):
	def test_Polygon(self) -> None:
		"""Mirroring at the line x = y swaps the coordinates of all corners; the edges follow."""
		polygon = Polygon((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))

		polygon.MirrorAt(Line2D.FromPoints(Point2D(0, 0), Point2D(1, 1)))

		self.assertTupleEqual(
			((0, 0), (1, 4), (3, 2)),
			tuple((round(point.X, 9), round(point.Y, 9)) for point in polygon.Points)
		)

		self.assertIs(polygon.Points[1], polygon.Segments[0].End)

	def test_Trapezium(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3))

		trapezium.MirrorAt(Line2D(Offset2D(3, 4), 0))

		self.assertIs(Trapezium, type(trapezium))
		self.assertAlmostEqual(6.0, trapezium.Area)

	def test_Rectangle(self) -> None:
		"""A rectangle stays a rectangle: it keeps its edge lengths and right angles."""
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2))

		rectangle.MirrorAt(Line2D(Offset2D(1, 2), 3))

		self.assertIs(Rectangle, type(rectangle))
		self.assertAlmostEqual(4.0, rectangle.Segments[0].Length)
		self.assertAlmostEqual(2.0, rectangle.Segments[1].Length)
		self.assertAlmostEqual(pi / 2, rectangle.Segments[0].AngleTo(rectangle.Segments[1]))
		self.assertAlmostEqual(8.0, rectangle.Area)

	def test_Square(self) -> None:
		square = Square(Point2D(1, 1), Point2D(3, 1), Point2D(3, 3), Point2D(1, 3))

		square.MirrorAt(Line2D.FromPoints(Point2D(0, 0), Point2D(1, 1)))

		self.assertIs(Square, type(square))
		self.assertTupleEqual(
			((1, 1), (1, 3), (3, 3), (3, 1)),
			tuple((round(point.X, 9), round(point.Y, 9)) for point in square.Points)
		)

	def test_Circle(self) -> None:
		circle = Circle(Point2D(0, 0), 2)

		circle.MirrorAt(Line2D(Offset2D(3, 4), 25))

		self.assertAlmostEqual(6, circle.Center.X)
		self.assertAlmostEqual(8, circle.Center.Y)
		self.assertEqual(2, circle.Radius)

	def test_Ellipse(self) -> None:
		"""Mirroring at the diagonal x = y swaps the center's coordinates and turns the direction (1, 0) into (0, 1)."""
		ellipse = Ellipse(Point2D(1, 2), 3, 2)
		swapped = Ellipse(Point2D(2, 1), 3, 2, direction=Offset2D(0, 1))

		ellipse.MirrorAt(Line2D.FromPoints(Point2D(0, 0), Point2D(1, 1)))

		self.assertAlmostEqual(2, ellipse.Center.X)
		self.assertAlmostEqual(1, ellipse.Center.Y)
		self.assertAlmostEqual(0, ellipse.AxisDirection.XOffset)
		self.assertAlmostEqual(1, ellipse.AxisDirection.YOffset)
		self.assertEqual(3, ellipse.FirstRadius)
		self.assertEqual(2, ellipse.SecondRadius)
		for value, expected in zip(ellipse.BoundingBox.ToTuple(), swapped.BoundingBox.ToTuple()):
			self.assertAlmostEqual(expected, value)

	def test_Ellipse_Oblique(self) -> None:
		"""The center is mirrored as a point, the direction as a vector."""
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		ellipse.MirrorAt(Line2D(Offset2D(3, 4), 10))

		self.assertAlmostEqual(0.76, ellipse.Center.X)
		self.assertAlmostEqual(1.68, ellipse.Center.Y)
		self.assertAlmostEqual(0.28, ellipse.AxisDirection.XOffset)
		self.assertAlmostEqual(-0.96, ellipse.AxisDirection.YOffset)
		self.assertAlmostEqual(1, ellipse.AxisDirection.Length)
		self.assertEqual(3, ellipse.FirstRadius)
		self.assertEqual(2, ellipse.SecondRadius)

	def test_Ellipse_Line2D(self) -> None:
		"""A general line with normal (1, 0) or (0, 1) mirrors an ellipse like a vertical or horizontal line."""
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		ellipse.MirrorAt(Line2D(Offset2D(0, -2), -10))
		ellipse.MirrorAt(Line2D.FromPoints(Point2D(4, 0), Point2D(4, 1)))

		self.assertTupleEqual((7.0, 8.0), ellipse.Center.ToTuple())
		self.assertTupleEqual((1, 0), ellipse.AxisDirection.ToTuple())
		self.assertEqual(3, ellipse.FirstRadius)

	def test_Ellipse_MirrorAtHook(self) -> None:
		"""The hook mirrors the center and the direction at any line in the ellipse's frame."""
		ellipse = Ellipse(Point2D(1, 2), 3, 2)

		ellipse._MirrorAt(Offset2D(1, 0), 4)
		ellipse._MirrorAt(Offset2D(0, 1), -1)

		self.assertTupleEqual((7, -4), ellipse.Center.ToTuple())
		self.assertTupleEqual((1, 0), ellipse.AxisDirection.ToTuple())

		ellipse._MirrorAt(Offset2D(0.6, 0.8), 2.0)

		self.assertAlmostEqual(8.2, ellipse.Center.X)
		self.assertAlmostEqual(-2.4, ellipse.Center.Y)
		self.assertAlmostEqual(0.28, ellipse.AxisDirection.XOffset)
		self.assertAlmostEqual(-0.96, ellipse.AxisDirection.YOffset)

	def test_Path(self) -> None:
		"""Each joint is mirrored once; the arc reverses its direction, the control point is mirrored."""
		path = openPath()

		path.MirrorAt(Line2D.FromPoints(Point2D(0, 0), Point2D(1, 1)))

		self.assertTupleEqual(
			((0, 0), (0, 4), (4, 4), (4, 0)),
			tuple((round(point.X, 9), round(point.Y, 9)) for point in path.Points)
		)

		self.assertIs(SweepDirection.Clockwise, path.Segments[1].Direction)
		self.assertAlmostEqual(2, path.Segments[1].Center.X)
		self.assertAlmostEqual(4, path.Segments[1].Center.Y)
		self.assertAlmostEqual(6, path.Segments[2].ControlPoint.X)
		self.assertAlmostEqual(2, path.Segments[2].ControlPoint.Y)

	def test_Polyline(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))

		polyline.MirrorAt(Line2D.FromPoints(Point2D(0, 0), Point2D(1, 1)))

		self.assertTupleEqual(
			((0, 0), (1, 4), (3, 2)),
			tuple((round(point.X, 9), round(point.Y, 9)) for point in polyline.Points)
		)

	def test_TwoAxes(self) -> None:
		"""Mirroring a polygon at x = y and at x = -y equals mirroring it at both axes."""
		polygon1 = Polygon((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))
		polygon2 = Polygon((Point2D(0, 0), Point2D(4, 1), Point2D(2, 3)))

		polygon1.MirrorAt(Line2D(Offset2D(1, -1), 0))
		polygon1.MirrorAt(Line2D(Offset2D(1, 1), 0))
		polygon2.MirrorAt(VerticalLine2D(0))
		polygon2.MirrorAt(HorizontalLine2D(0))

		self.assertTupleEqual(
			tuple(point.ToTuple() for point in polygon2.Points),
			tuple((round(point.X, 9), round(point.Y, 9)) for point in polygon1.Points)
		)


class PathMirroring(Testcase):
	def test_MirrorX(self) -> None:
		"""Each joint is mirrored once; the arc reverses its direction and bulges to the left."""
		path = openPath()

		path.MirrorX(Alignment2D.MinX)

		self.assertTupleEqual(((0, 0), (-4, 0), (-4, 4), (0, 4)), tuple(point.ToTuple() for point in path.Points))
		self.assertTupleEqual((-4, 2), path.Segments[1].Center.ToTuple())
		self.assertIs(SweepDirection.Clockwise, path.Segments[1].Direction)
		self.assertTupleEqual((-2, 6), path.Segments[2].ControlPoint.ToTuple())
		self.assertEqual(BoundingBox2D(-6, 0, 0, 5), path.BoundingBox)

	def test_MirrorY(self) -> None:
		path = closedPath()

		path.MirrorY(Alignment2D.MinY)

		self.assertTupleEqual(((0, 0), (4, 0)), tuple(point.ToTuple() for point in path.Points))
		self.assertIs(SweepDirection.Clockwise, path.Segments[1].Direction)
		self.assertEqual(BoundingBox2D(0, -2, 4, 0), path.BoundingBox)

	def test_Canvas(self) -> None:
		path =   closedPath()
		canvas = Canvas2D(YAxisDirection.Up, Size2D(10, 10), (path, ))

		canvas.Mirror()

		self.assertTupleEqual(((0, 10), (4, 10)), tuple(point.ToTuple() for point in path.Points))
		self.assertEqual(BoundingBox2D(0, 8, 4, 10), path.BoundingBox)


class PathCopy(Testcase):
	def test_Copy(self) -> None:
		path = closedPath()

		for newPath in (path.Copy(), copy(path), deepcopy(path)):
			self.assertIs(Path, type(newPath))
			self.assertTrue(newPath.IsClosed)
			self.assertIsNot(path.Points[0], newPath.Points[0])
			self.assertIs(newPath.Segments[0].Start, newPath.Segments[1].End)
			self.assertIs(newPath, newPath.Segments[1].Start.Parent)
			self.assertEqual(path.BoundingBox, newPath.BoundingBox)

	def test_Copy_Independent(self) -> None:
		path =    openPath()
		newPath = path.Copy()

		newPath.Move(Offset2D(1, 1))

		self.assertEqual(BoundingBox2D(0, 0, 6, 5), path.BoundingBox)
		self.assertEqual(BoundingBox2D(1, 1, 7, 6), newPath.BoundingBox)

	def test_deepcopy_Group(self) -> None:
		group = Group2D()
		path =  Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ), parent=group)

		newPath = deepcopy(path)

		self.assertIsNone(newPath.Parent)
		self.assertTupleEqual((path, ), group.Children)


class PathGroups(Testcase):
	def test_Parent(self) -> None:
		group = Group2D(Offset2D(10, 20))

		path = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ), parent=group)

		self.assertIs(group, path.Parent)
		self.assertTupleEqual((path, ), group.Children)
		self.assertIs(group, path.Segments[0].Frame)
		self.assertEqual(BoundingBox2D(10, 20, 14, 20), path.AbsoluteBoundingBox)

	def test_Parent_Failing(self) -> None:
		group = Group2D()

		with self.assertRaises(ValueError):
			_ = Path((), parent=group)

		self.assertTupleEqual((), group.Children)

	def test_Parent_Int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ), parent=1)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)


class PathRepresentation(Testcase):
	def test_repr(self) -> None:
		path = closedPath()

		self.assertEqual(
			"Path(LineSegment2D((0, 0), (4, 0)), ArcSegment2D((4, 0), (0, 0), chordPosition=0.5, height=-2.0), closed=True)",
			repr(path)
		)

	def test_str_Open(self) -> None:
		path = Path((
			LineSegment2D(Point2D(0, 0), Point2D(4, 0)),
			QuadraticBezierSegment2D(Point2D(4, 0), Point2D(6, 2), Point2D(4, 4))
		))

		self.assertEqual("(((0, 0) → (4, 0)), ((4, 0) .. controls (6, 2) .. (4, 4)))", str(path))

	def test_str_Closed(self) -> None:
		path = closedPath()

		self.assertEqual(
			"(((0, 0) → (4, 0)), ((4, 0) → (0, 0), height -2.0 at 0.5), closed)",
			str(path)
		)


class ClosedPolyline(Testcase):
	def test_Closed(self) -> None:
		"""The last point connects back to the first one; the first and last edge share it."""
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(4, 3)), closed=True)

		self.assertTrue(polyline.IsClosed)
		self.assertEqual(3, len(polyline.Points))
		self.assertEqual(3, len(polyline.Segments))
		self.assertIs(polyline.Points[0], polyline.Segments[2].End)
		self.assertIs(polyline.Segments[0].Start, polyline.Segments[2].End)
		self.assertEqual(12.0, polyline.Length)
		self.assertEqual(BoundingBox2D(0, 0, 4, 3), polyline.BoundingBox)

	def test_Open(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(4, 3)))

		self.assertFalse(polyline.IsClosed)
		self.assertEqual(2, len(polyline.Segments))
		self.assertEqual(7.0, polyline.Length)

	def test_Closed_TwoPoints(self) -> None:
		with self.assertRaises(NotEnoughCornersError) as context:
			_ = Polyline((Point2D(0, 0), Point2D(4, 0)), closed=True)

		self.assertEqual("Closed polyline has fewer than 3 points.", str(context.exception))
		self.assertListEqual(["Got 2 points."], context.exception.__notes__)
		self.assertEqual(
			"Parameter 'points' has fewer than 3 points, while parameter 'closed' is True.",
			str(context.exception.__cause__)
		)

	def test_ClosedNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Polyline((Point2D(0, 0), Point2D(4, 0)), closed=None)

		self.assertEqual("Parameter 'closed' is None.", str(context.exception))

	def test_ClosedInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Polyline((Point2D(0, 0), Point2D(4, 0)), closed=1)

		self.assertEqual("Parameter 'closed' is not of type 'bool'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Move(self) -> None:
		"""The shared point moves once."""
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(4, 3)), closed=True)

		polyline.Move(Offset2D(1, 1))

		self.assertTupleEqual(((1, 1), (5, 1), (5, 4)), tuple(point.ToTuple() for point in polyline.Points))
		self.assertTupleEqual(((5, 4), (1, 1)), polyline.Segments[2].ToTuple())

	def test_MirrorX(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(4, 3)), closed=True)

		polyline.MirrorX(Alignment2D.MinX)

		self.assertTupleEqual(((0, 0), (-4, 0), (-4, 3)), tuple(point.ToTuple() for point in polyline.Points))

	def test_Copy(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(4, 3)), closed=True, value=1, keyValuePairs={"a": 1})

		for newPolyline in (polyline.Copy(), copy(polyline), deepcopy(polyline)):
			self.assertIs(Polyline, type(newPolyline))
			self.assertTrue(newPolyline.IsClosed)
			self.assertIsNot(polyline.Points[0], newPolyline.Points[0])
			self.assertIs(newPolyline.Points[0], newPolyline.Segments[2].End)
			self.assertEqual(1, newPolyline.Value)
			self.assertEqual(1, newPolyline["a"])

	def test_repr(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(4, 3)), closed=True)

		self.assertEqual("Polyline((0, 0), (4, 0), (4, 3), closed=True)", repr(polyline))

	def test_str(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(4, 3)), closed=True)

		self.assertEqual("((0, 0) → (4, 0) → (4, 3) → (0, 0))", str(polyline))


class Conversions(Testcase):
	def test_Polyline_ToPolygon(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(4, 3)), closed=True, value=1, keyValuePairs={"a": 1})

		polygon = polyline.ToPolygon()

		self.assertIs(Polygon, type(polygon))
		self.assertTupleEqual(((0, 0), (4, 0), (4, 3)), tuple(point.ToTuple() for point in polygon.Points))
		self.assertIsNot(polyline.Points[0], polygon.Points[0])
		self.assertIs(polygon, polygon.Points[0].Parent)
		self.assertEqual(1, polygon.Value)
		self.assertEqual(1, polygon["a"])
		self.assertEqual(6.0, polygon.Area)

	def test_Polyline_ToPolygon_Open(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(4, 3)))

		with self.assertRaises(InvalidOperationError) as context:
			_ = polyline.ToPolygon()

		self.assertEqual("Polyline is open.", str(context.exception))
		self.assertListEqual(["Only a closed path encloses an area."], context.exception.__notes__)

	def test_Polyline_ToPolygon_Crossing(self) -> None:
		"""A polyline may cross itself, a polygon may not."""
		polyline = Polyline((Point2D(0, 0), Point2D(2, 2), Point2D(2, 0), Point2D(0, 2)), closed=True)

		with self.assertRaises(CrossingEdgesError):
			_ = polyline.ToPolygon()

	def test_Polygon_ToPolyline(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), value=1)

		polyline = polygon.ToPolyline()

		self.assertIs(Polyline, type(polyline))
		self.assertTrue(polyline.IsClosed)
		self.assertTupleEqual(((0, 0), (4, 0), (2, 3)), tuple(point.ToTuple() for point in polyline.Points))
		self.assertIsNot(polygon.Points[0], polyline.Points[0])
		self.assertEqual(1, polyline.Value)
		self.assertTrue(isclose(polygon.Perimeter, polyline.Length))

	def test_Rectangle_ToPolyline(self) -> None:
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2))

		polyline = rectangle.ToPolyline()

		self.assertEqual("Polyline((0, 0), (4, 0), (4, 2), (0, 2), closed=True)", repr(polyline))

	def test_Path_ToPolyline(self) -> None:
		path = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), LineSegment2D(Point2D(4, 0), Point2D(4, 3))), value=1)

		polyline = path.ToPolyline()

		self.assertIs(Polyline, type(polyline))
		self.assertFalse(polyline.IsClosed)
		self.assertTupleEqual(((0, 0), (4, 0), (4, 3)), tuple(point.ToTuple() for point in polyline.Points))
		self.assertEqual(1, polyline.Value)

	def test_Path_ToPolyline_Closed(self) -> None:
		path = Path((
			LineSegment2D(Point2D(0, 0), Point2D(4, 0)),
			LineSegment2D(Point2D(4, 0), Point2D(4, 3)),
			LineSegment2D(Point2D(4, 3), Point2D(0, 0))
		), closed=True)

		polyline = path.ToPolyline()

		self.assertTrue(polyline.IsClosed)
		self.assertEqual(3, len(polyline.Points))

	def test_Path_ToPolyline_Curve(self) -> None:
		path = openPath()

		with self.assertRaises(InvalidOperationError) as context:
			_ = path.ToPolyline()

		self.assertEqual("Path has a segment, which isn't a line segment.", str(context.exception))
		self.assertListEqual(
			[f"Got {path.Segments[1]!r}.", "A curved segment can't be converted without an approximation."],
			context.exception.__notes__
		)

	def test_Path_ToPolygon(self) -> None:
		path = Path((
			LineSegment2D(Point2D(0, 0), Point2D(4, 0)),
			LineSegment2D(Point2D(4, 0), Point2D(4, 3)),
			LineSegment2D(Point2D(4, 3), Point2D(0, 0))
		), closed=True, keyValuePairs={"a": 1})

		polygon = path.ToPolygon()

		self.assertIs(Polygon, type(polygon))
		self.assertTupleEqual(((0, 0), (4, 0), (4, 3)), tuple(point.ToTuple() for point in polygon.Points))
		self.assertEqual(1, polygon["a"])

	def test_Path_ToPolygon_Open(self) -> None:
		path = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ))

		with self.assertRaises(InvalidOperationError) as context:
			_ = path.ToPolygon()

		self.assertEqual("Path is open.", str(context.exception))
		self.assertListEqual(["Only a closed path encloses an area."], context.exception.__notes__)

	def test_Path_ToPolygon_Curve(self) -> None:
		path = closedPath()

		with self.assertRaises(InvalidOperationError) as context:
			_ = path.ToPolygon()

		self.assertEqual("Path has a segment, which isn't a line segment.", str(context.exception))


def _Route() -> Polyline:
	return Polyline((Point2D(0, 0), Point2D(40, 0), Point2D(40, 30), Point2D(80, 30)))


def _Box() -> tuple[Point2D, ...]:
	return Point2D(0, 0), Point2D(40, 0), Point2D(40, 20), Point2D(0, 20)


def _Ends(segment: Segment2D) -> tuple[tuple[float, float], tuple[float, float]]:
	return segment.Start.ToTuple(), segment.End.ToTuple()


def _Kinds(path: Path) -> list[tuple[type, tuple[tuple[float, float], tuple[float, float]]]]:
	return [(type(segment), _Ends(segment)) for segment in path.Segments]


class CornerCutting(Testcase):
	def test_ArcCorner(self) -> None:
		"""A right angle is rounded by a quarter circle touching both edges the radius away from the corner."""
		path = Polyline((Point2D(0, 0), Point2D(40, 0), Point2D(40, 30))).CutCorners({1: ArcCorner(10)})
		line1, arc, line2 = path.Segments

		self.assertIs(Path, type(path))
		self.assertFalse(path.IsClosed)
		self.assertIs(LineSegment2D, type(line1))
		self.assertIs(ArcSegment2D, type(arc))
		self.assertIs(LineSegment2D, type(line2))
		self.assertTupleEqual(((0, 0), (30.0, 0.0)), _Ends(line1))
		self.assertTupleEqual(((30.0, 0.0), (40.0, 10.0)), _Ends(arc))
		self.assertTupleEqual(((40.0, 10.0), (40, 30)), _Ends(line2))
		self.assertAlmostEqual(10, arc.Radius)
		self.assertAlmostEqual(30, arc.Center.X)
		self.assertAlmostEqual(10, arc.Center.Y)
		self.assertIs(SweepDirection.Counterclockwise, arc.Direction)

	def test_ArcCorner_Clockwise(self) -> None:
		"""A turn to the right is rounded clockwise."""
		path = Polyline((Point2D(0, 0), Point2D(40, 0), Point2D(40, -30))).CutCorners({1: ArcCorner(10)})
		arc =  path.Segments[1]

		self.assertTupleEqual(((30.0, 0.0), (40.0, -10.0)), _Ends(arc))
		self.assertAlmostEqual(-10, arc.Center.Y)
		self.assertIs(SweepDirection.Clockwise, arc.Direction)

	def test_ArcCorner_Oblique(self) -> None:
		"""A turn by 60 degrees: the arc touches both edges ``radius * tan(30)`` away from the corner."""
		end =      Point2D(10 + 10 * cos(radians(60)), 10 * sin(radians(60)))
		path =     Polyline((Point2D(0, 0), Point2D(10, 0), end)).CutCorners({1: ArcCorner(4)})
		arc =      path.Segments[1]
		distance = 4 * tan(radians(30))

		self.assertAlmostEqual(10 - distance, arc.Start.X)
		self.assertAlmostEqual(distance, sqrt((arc.End.X - 10) ** 2 + arc.End.Y ** 2))
		self.assertAlmostEqual(4, arc.Radius)

	def test_ArcCorner_Limited(self) -> None:
		"""A radius larger than half the shorter edge is limited: the arc touches that edge's midpoint."""
		path = _Route().CutCorners({1: ArcCorner(100), 2: ArcCorner(100)})
		line1, arc1, arc2, line2 = path.Segments

		self.assertTupleEqual(((0, 0), (25.0, 0.0)), _Ends(line1))
		self.assertTupleEqual(((25.0, 0.0), (40.0, 15.0)), _Ends(arc1))
		self.assertTupleEqual(((40.0, 15.0), (55.0, 30.0)), _Ends(arc2))
		self.assertTupleEqual(((55.0, 30.0), (80, 30)), _Ends(line2))
		self.assertAlmostEqual(15, arc1.Radius)

	def test_BezierCorner(self) -> None:
		"""A finite radius approximates the arc: the control points are ``radius * kappa`` from the curve's ends."""
		kappa = 4 * (sqrt(2) - 1) / 3
		path =  Polyline((Point2D(0, 0), Point2D(40, 0), Point2D(40, 30))).CutCorners({1: BezierCorner(10)})
		curve = path.Segments[1]

		self.assertIs(CubicBezierSegment2D, type(curve))
		self.assertTupleEqual(((30.0, 0.0), (40.0, 10.0)), _Ends(curve))
		control1, control2 = curve.ControlPoints
		self.assertAlmostEqual(30 + 10 * kappa, control1.X)
		self.assertAlmostEqual(0, control1.Y)
		self.assertAlmostEqual(40, control2.X)
		self.assertAlmostEqual(10 - 10 * kappa, control2.Y)

	def test_BezierCorner_Smooth(self) -> None:
		"""An infinite radius cuts from midpoint to midpoint, the control points two thirds towards the corner."""
		path = _Route().CutCorners({1: BezierCorner(), 2: BezierCorner()})
		line1, curve1, curve2, line2 = path.Segments

		self.assertTupleEqual(((0, 0), (20.0, 0.0)), _Ends(line1))
		self.assertTupleEqual(((20.0, 0.0), (40.0, 15.0)), _Ends(curve1))
		control1, control2 = curve1.ControlPoints
		self.assertAlmostEqual(20 + 40 / 3, control1.X)
		self.assertAlmostEqual(0, control1.Y)
		self.assertAlmostEqual(40, control2.X)
		self.assertAlmostEqual(5, control2.Y)
		self.assertTupleEqual(((40.0, 15.0), (60.0, 30.0)), _Ends(curve2))
		self.assertTupleEqual(((60.0, 30.0), (80, 30)), _Ends(line2))

	def test_ChamferCorner(self) -> None:
		path = Polyline((Point2D(0, 0), Point2D(40, 0), Point2D(40, 30))).CutCorners({1: ChamferCorner(5)})

		self.assertListEqual(
			[((0, 0), (35.0, 0.0)), ((35.0, 0.0), (40.0, 5.0)), ((40.0, 5.0), (40, 30))],
			[_Ends(segment) for segment in path.Segments]
		)

	def test_ChamferCorner_Limited(self) -> None:
		path = Polyline((Point2D(0, 0), Point2D(40, 0), Point2D(40, 10))).CutCorners({1: ChamferCorner(8)})

		self.assertListEqual(
			[((0, 0), (35.0, 0.0)), ((35.0, 0.0), (40.0, 5.0)), ((40.0, 5.0), (40, 10))],
			[_Ends(segment) for segment in path.Segments]
		)

	def test_Mixed(self) -> None:
		"""Each corner has its own form; a corner without a form stays sharp."""
		points = (Point2D(0, 0), Point2D(40, 0), Point2D(40, 30), Point2D(80, 30), Point2D(80, 60))
		path =   Polyline(points).CutCorners({1: ChamferCorner(5), 3: ArcCorner(5)})

		self.assertListEqual(
			[LineSegment2D, LineSegment2D, LineSegment2D, LineSegment2D, ArcSegment2D, LineSegment2D],
			[type(segment) for segment in path.Segments]
		)
		self.assertTupleEqual(((40.0, 5.0), (40, 30)), _Ends(path.Segments[2]))
		self.assertTupleEqual(((40, 30), (75.0, 30.0)), _Ends(path.Segments[3]))

	def test_Straight(self) -> None:
		"""A point on a straight line through its neighbors isn't a corner."""
		path = Polyline((Point2D(0, 0), Point2D(20, 0), Point2D(40, 0))).CutCorners({1: ArcCorner(10)})

		self.assertListEqual([((0, 0), (20, 0)), ((20, 0), (40, 0))], [_Ends(segment) for segment in path.Segments])

	def test_Reversal(self) -> None:
		"""A point, where the polyline turns back, stays sharp."""
		path = Polyline((Point2D(0, 0), Point2D(40, 0), Point2D(20, 0))).CutCorners({1: ArcCorner(10)})

		self.assertListEqual([((0, 0), (40, 0)), ((40, 0), (20, 0))], [_Ends(segment) for segment in path.Segments])

	def test_EdgeWithoutLength(self) -> None:
		"""A corner next to an edge without length stays sharp."""
		points = (Point2D(0, 0), Point2D(40, 0), Point2D(40, 0), Point2D(40, 30))
		path =   Polyline(points).CutCorners({1: ArcCorner(10), 2: ArcCorner(10)})

		self.assertListEqual(
			[((0, 0), (40, 0)), ((40, 0), (40, 0)), ((40, 0), (40, 30))],
			[_Ends(segment) for segment in path.Segments]
		)

	def test_Empty(self) -> None:
		path = _Route().CutCorners({})

		self.assertListEqual(
			[((0, 0), (40, 0)), ((40, 0), (40, 30)), ((40, 30), (80, 30))],
			[_Ends(segment) for segment in path.Segments]
		)

	def test_ClosedPolyline(self) -> None:
		"""A closed polyline's first point is a corner; the path starts at the end of its segment."""
		polyline = Polyline(_Box(), closed=True)
		path =     polyline.CutCorners({0: ChamferCorner(5)})

		self.assertTrue(path.IsClosed)
		self.assertListEqual(
			[
				((5.0, 0.0), (40, 0)), ((40, 0), (40, 20)), ((40, 20), (0, 20)), ((0, 20), (0.0, 5.0)),
				((0.0, 5.0), (5.0, 0.0))
			],
			[_Ends(segment) for segment in path.Segments]
		)

	def test_Polygon(self) -> None:
		path = Polygon(_Box()).CutCorners({0: ArcCorner(5), 2: ArcCorner(5)})

		self.assertIs(Path, type(path))
		self.assertTrue(path.IsClosed)
		self.assertListEqual(
			[LineSegment2D, LineSegment2D, ArcSegment2D, LineSegment2D, LineSegment2D, ArcSegment2D],
			[type(segment) for segment in path.Segments]
		)
		self.assertTupleEqual((5.0, 0.0), path.Points[0].ToTuple())
		self.assertAlmostEqual(800 - (4 - pi) * 25 / 2, abs(path.SignedArea))

	def test_Polygon_SharpFirstCorner(self) -> None:
		"""The path starts at the first corner, if it stays sharp."""
		path = Polygon(_Box()).CutCorners({1: ChamferCorner(5)})

		self.assertListEqual(
			[
				((0, 0), (35.0, 0.0)), ((35.0, 0.0), (40.0, 5.0)), ((40.0, 5.0), (40, 20)), ((40, 20), (0, 20)),
				((0, 20), (0, 0))
			],
			[_Ends(segment) for segment in path.Segments]
		)

	def test_Polygon_Smooth(self) -> None:
		"""Smooth curves at all corners meet at the edges' midpoints: no line segment is left."""
		path = Polygon(_Box()).CutCorners(dict.fromkeys(range(4), BezierCorner()))

		self.assertListEqual([CubicBezierSegment2D] * 4, [type(segment) for segment in path.Segments])
		self.assertTupleEqual((40.0, 10.0), path.Points[1].ToTuple())

	def test_Geometric(self) -> None:
		"""The path is a new geometric path without parent, ports and values."""
		group =    Group2D()
		polyline = Polyline(_Route().Points, value="route", parent=group)
		path =     polyline.CutCorners({1: ArcCorner(5)})

		self.assertIsNone(path.Parent)
		self.assertIsNone(path.Value)
		self.assertEqual(4, len(polyline.Points))


class CornerCuttingChecks(Testcase):
	def test_CornersNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = _Route().CutCorners(None)

		self.assertEqual("Parameter 'corners' is None.", str(context.exception))

	def test_CornersList(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = _Route().CutCorners([ArcCorner(5)])

		self.assertEqual("Parameter 'corners' is not a mapping.", str(context.exception))
		self.assertListEqual(["Got type 'list'."], context.exception.__notes__)

	def test_KeyNone(self) -> None:
		"""Key None gives the corner form of every corner not named."""
		self.assertListEqual(
			_Kinds(_Route().CutCorners({1: ArcCorner(5), 2: ArcCorner(5)})),
			_Kinds(_Route().CutCorners({None: ArcCorner(5)}))
		)
		self.assertListEqual(
			_Kinds(_Route().CutCorners({1: ArcCorner(5), 2: ChamferCorner(3)})),
			_Kinds(_Route().CutCorners({None: ArcCorner(5), 2: ChamferCorner(3)}))
		)

	def test_KeyStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = _Route().CutCorners({"1": ArcCorner(5)})

		self.assertEqual("A key of parameter 'corners' is not of type 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_KeyFirstPoint(self) -> None:
		"""The first point of an open polyline isn't a corner."""
		with self.assertRaises(ValueError) as context:
			_ = _Route().CutCorners({0: ArcCorner(5)})

		self.assertEqual("A key of parameter 'corners' is out of range 1..2.", str(context.exception))
		self.assertListEqual(["Got value '0'."], context.exception.__notes__)

	def test_KeyLastPoint(self) -> None:
		"""The last point of an open polyline isn't a corner."""
		with self.assertRaises(ValueError) as context:
			_ = _Route().CutCorners({3: ArcCorner(5)})

		self.assertEqual("A key of parameter 'corners' is out of range 1..2.", str(context.exception))
		self.assertListEqual(["Got value '3'."], context.exception.__notes__)

	def test_KeyClosedPolyline(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Polyline(_Box(), closed=True).CutCorners({4: ArcCorner(5)})

		self.assertEqual("A key of parameter 'corners' is out of range 0..3.", str(context.exception))
		self.assertListEqual(["Got value '4'."], context.exception.__notes__)

	def test_CutAllCorners(self) -> None:
		"""One corner form for every corner is 'CutCorners' with key None."""
		self.assertListEqual(
			_Kinds(_Route().CutCorners({None: ArcCorner(5)})),
			_Kinds(_Route().CutAllCorners(ArcCorner(5)))
		)
		self.assertListEqual(
			_Kinds(Polygon(_Box()).CutCorners({None: ChamferCorner(3)})),
			_Kinds(Polygon(_Box()).CutAllCorners(ChamferCorner(3)))
		)

	def test_CutAllCorners_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = _Route().CutAllCorners(None)

		self.assertEqual("Parameter 'corner' is None.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = Polygon(_Box()).CutAllCorners(None)

		self.assertEqual("Parameter 'corner' is None.", str(context.exception))

	def test_CutAllCorners_Float(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = _Route().CutAllCorners(5.0)

		self.assertEqual("Parameter 'corner' is not of type 'Corner'.", str(context.exception))
		self.assertListEqual(["Got type 'float'."], context.exception.__notes__)

		with self.assertRaises(TypeError) as context:
			_ = Polygon(_Box()).CutAllCorners(5.0)

		self.assertEqual("Parameter 'corner' is not of type 'Corner'.", str(context.exception))
		self.assertListEqual(["Got type 'float'."], context.exception.__notes__)

	def test_ValueNone(self) -> None:
		"""Value None keeps a corner sharp, also against key None."""
		self.assertListEqual(
			_Kinds(_Route().CutCorners({})),
			_Kinds(_Route().CutCorners({1: None}))
		)
		self.assertListEqual(
			_Kinds(_Route().CutCorners({1: ArcCorner(5)})),
			_Kinds(_Route().CutCorners({None: ArcCorner(5), 2: None}))
		)

	def test_ValueFloat(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = _Route().CutCorners({1: 5.0})

		self.assertEqual("A value of parameter 'corners' is not of type 'Corner'.", str(context.exception))
		self.assertListEqual(["Got type 'float'."], context.exception.__notes__)

	def test_Polygon_CornersNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Polygon(_Box()).CutCorners(None)

		self.assertEqual("Parameter 'corners' is None.", str(context.exception))

	def test_Polygon_CornersList(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Polygon(_Box()).CutCorners([ArcCorner(5)])

		self.assertEqual("Parameter 'corners' is not a mapping.", str(context.exception))
		self.assertListEqual(["Got type 'list'."], context.exception.__notes__)

	def test_Polygon_KeyNone(self) -> None:
		"""Key None gives the corner form of every corner not named."""
		self.assertListEqual(
			_Kinds(Polygon(_Box()).CutCorners(dict.fromkeys(range(4), ArcCorner(5)))),
			_Kinds(Polygon(_Box()).CutCorners({None: ArcCorner(5)}))
		)

	def test_Polygon_KeyStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Polygon(_Box()).CutCorners({"0": ArcCorner(5)})

		self.assertEqual("A key of parameter 'corners' is not of type 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Polygon_KeyNegative(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Polygon(_Box()).CutCorners({-1: ArcCorner(5)})

		self.assertEqual("A key of parameter 'corners' is out of range 0..3.", str(context.exception))
		self.assertListEqual(["Got value '-1'."], context.exception.__notes__)

	def test_Polygon_KeyLarge(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Polygon(_Box()).CutCorners({4: ArcCorner(5)})

		self.assertEqual("A key of parameter 'corners' is out of range 0..3.", str(context.exception))
		self.assertListEqual(["Got value '4'."], context.exception.__notes__)

	def test_Polygon_ValueNone(self) -> None:
		"""Value None keeps a corner sharp, also against key None."""
		self.assertListEqual(
			_Kinds(Polygon(_Box()).CutCorners({1: ArcCorner(5), 2: ArcCorner(5), 3: ArcCorner(5)})),
			_Kinds(Polygon(_Box()).CutCorners({None: ArcCorner(5), 0: None}))
		)

	def test_Polygon_ValueFloat(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Polygon(_Box()).CutCorners({0: 5.0})

		self.assertEqual("A value of parameter 'corners' is not of type 'Corner'.", str(context.exception))
		self.assertListEqual(["Got type 'float'."], context.exception.__notes__)


class CorneredPolygons(Testcase):
	def test_CorneredPolygon(self) -> None:
		corner =  ArcCorner(5)
		polygon = CorneredPolygon(_Box(), {0: corner, 2: corner})

		self.assertIsInstance(polygon, Polygon)
		self.assertTupleEqual(((0, 0), (40, 0), (40, 20), (0, 20)), tuple(point.ToTuple() for point in polygon.Points))
		self.assertDictEqual({0: corner, 2: corner}, polygon.Corners)
		self.assertEqual(4, len(polygon.Segments))

	def test_Corners_Copied(self) -> None:
		"""The polygon keeps a copy of the mapping."""
		corners = {0: ArcCorner(5)}
		polygon = CorneredPolygon(_Box(), corners)

		corners[1] = ArcCorner(5)

		self.assertDictEqual({0: ArcCorner(5)}, polygon.Corners)

	def test_Centroid(self) -> None:
		"""Centroid and edge midpoints are the polygon's."""
		polygon = CorneredPolygon(_Box(), {0: ChamferCorner(10)})

		self.assertTupleEqual((20.0, 10.0), polygon.Centroid.ToTuple())
		self.assertTupleEqual((20.0, 0.0), polygon.EdgeMidpoint(polygon.Segments[0]).ToTuple())

	def test_Area_ArcCorner(self) -> None:
		polygon = CorneredPolygon(_Box(), dict.fromkeys(range(4), ArcCorner(5)))

		self.assertAlmostEqual(800 - (4 - pi) * 25, polygon.Area)

	def test_Area_ChamferCorner(self) -> None:
		polygon = CorneredPolygon(_Box(), {0: ChamferCorner(4), 1: ChamferCorner(6)})

		self.assertAlmostEqual(800 - 8 - 18, polygon.Area)

	def test_Area_BezierCorner(self) -> None:
		"""A Bezier curve approximates the arc of its radius."""
		polygon = CorneredPolygon(_Box(), dict.fromkeys(range(4), BezierCorner(5)))

		self.assertAlmostEqual(800 - (4 - pi) * 25, polygon.Area, places=1)

	def test_Area_Sharp(self) -> None:
		self.assertEqual(800, CorneredPolygon(_Box(), {}).Area)

	def test_Perimeter_ArcCorner(self) -> None:
		polygon = CorneredPolygon(_Box(), dict.fromkeys(range(4), ArcCorner(5)))

		self.assertAlmostEqual(120 - (8 - 2 * pi) * 5, polygon.Perimeter)

	def test_Perimeter_ChamferCorner(self) -> None:
		polygon = CorneredPolygon(_Box(), {3: ChamferCorner(4)})

		self.assertAlmostEqual(120 - 8 + 4 * sqrt(2), polygon.Perimeter)

	def test_Perimeter_Limited(self) -> None:
		"""A radius larger than half the shorter edge is limited: the shorter edges become half circles."""
		polygon = CorneredPolygon(_Box(), dict.fromkeys(range(4), ArcCorner(50)))

		self.assertAlmostEqual(2 * 20 + 10 * 2 * pi, polygon.Perimeter)

	def test_BoundingBox(self) -> None:
		polygon = CorneredPolygon(_Box(), dict.fromkeys(range(4), ArcCorner(5)))
		box =     polygon.BoundingBox

		self.assertAlmostEqual(0, box.MinX)
		self.assertAlmostEqual(0, box.MinY)
		self.assertAlmostEqual(40, box.MaxX)
		self.assertAlmostEqual(20, box.MaxY)

	def test_BoundingBox_CutCorner(self) -> None:
		"""A cut corner on the box' edge makes the box smaller than the corners' box."""
		polygon = CorneredPolygon((Point2D(0, 0), Point2D(40, 0), Point2D(20, 30)), {2: ChamferCorner(10)})
		box =     polygon.BoundingBox

		self.assertAlmostEqual(30 - 10 * 30 / sqrt(1300), box.MaxY)

	def test_RotatedBoundingBox(self) -> None:
		"""Rotated by 45 degrees, the box encloses the arcs, not the corners."""
		points =  (Point2D(0, 0), Point2D(40, 0), Point2D(40, 40), Point2D(0, 40))
		polygon = CorneredPolygon(points, dict.fromkeys(range(4), ArcCorner(10)))
		box =     polygon._RotatedBoundingBox(sin(radians(45)), cos(radians(45)))
		reach =   10 * sqrt(2) + 10

		self.assertAlmostEqual(-reach, box.MinX)
		self.assertAlmostEqual(reach, box.MaxX)
		self.assertAlmostEqual(20 * sqrt(2) - reach, box.MinY)
		self.assertAlmostEqual(20 * sqrt(2) + reach, box.MaxY)

	def test_Outline(self) -> None:
		polygon = CorneredPolygon(_Box(), dict.fromkeys(range(4), ArcCorner(5)))
		outline = polygon.Outline

		self.assertIs(Path, type(outline))
		self.assertTrue(outline.IsClosed)
		self.assertListEqual([LineSegment2D, ArcSegment2D] * 4, [type(segment) for segment in outline.Segments])
		self.assertTupleEqual(((5.0, 0.0), (35.0, 0.0)), _Ends(outline.Segments[0]))
		self.assertIsNone(outline.Parent)

	def test_Moving(self) -> None:
		"""The outline follows the moved corners."""
		polygon = CorneredPolygon(_Box(), {0: ChamferCorner(5)})
		polygon.Move(Offset2D(10, 10))

		self.assertTupleEqual(((15.0, 10.0), (50, 10)), _Ends(polygon.Outline.Segments[0]))

	def test_Mirroring(self) -> None:
		"""A mirrored polygon keeps its corner forms by index; its arcs turn the other way."""
		polygon = CorneredPolygon(_Box(), {0: ArcCorner(5)})
		polygon.MirrorX(Alignment2D.CenterX)

		self.assertDictEqual({0: ArcCorner(5)}, polygon.Corners)
		self.assertIs(SweepDirection.Clockwise, polygon.Outline.Segments[-1].Direction)

	def test_Copy(self) -> None:
		polygon = CorneredPolygon(_Box(), {0: ArcCorner(5)}, value="state", keyValuePairs={"a": 1})

		for newPolygon in (polygon.Copy(), copy(polygon), deepcopy(polygon)):
			self.assertIs(CorneredPolygon, type(newPolygon))
			self.assertDictEqual({0: ArcCorner(5)}, newPolygon.Corners)
			self.assertEqual("state", newPolygon.Value)
			self.assertEqual(1, newPolygon["a"])
			self.assertIsNot(polygon.Points[0], newPolygon.Points[0])

	def test_Repr(self) -> None:
		polygon = CorneredPolygon(_Box(), {0: ArcCorner(5), 2: ChamferCorner(3)})

		self.assertEqual(
			"CorneredPolygon((0, 0), (40, 0), (40, 20), (0, 20), {0: ArcCorner(5), 2: ChamferCorner(3)})",
			repr(polygon)
		)

	def test_Parent(self) -> None:
		group =   Group2D()
		polygon = CorneredPolygon(_Box(), {0: ArcCorner(5)}, parent=group)

		self.assertIs(group, polygon.Parent)
		self.assertTupleEqual((polygon, ), group.Children)

	def test_CornersNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CorneredPolygon(_Box(), None)

		self.assertEqual("Parameter 'corners' is None.", str(context.exception))

	def test_CornersList(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = CorneredPolygon(_Box(), [ArcCorner(5)])

		self.assertEqual("Parameter 'corners' is not a mapping.", str(context.exception))
		self.assertListEqual(["Got type 'list'."], context.exception.__notes__)

	def test_KeyNone(self) -> None:
		"""Key None gives the corner form of every corner not named; the polygon keeps a form per corner."""
		polygon = CorneredPolygon(_Box(), {None: ArcCorner(5), 2: ChamferCorner(3)})

		self.assertDictEqual({0: ArcCorner(5), 1: ArcCorner(5), 2: ChamferCorner(3), 3: ArcCorner(5)}, polygon.Corners)

	def test_KeyStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = CorneredPolygon(_Box(), {"0": ArcCorner(5)})

		self.assertEqual("A key of parameter 'corners' is not of type 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_KeyLarge(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CorneredPolygon(_Box(), {4: ArcCorner(5)})

		self.assertEqual("A key of parameter 'corners' is out of range 0..3.", str(context.exception))
		self.assertListEqual(["Got value '4'."], context.exception.__notes__)

	def test_ValueNone(self) -> None:
		"""Value None keeps a corner sharp: the corner has no form."""
		polygon = CorneredPolygon(_Box(), {None: ArcCorner(5), 0: None})

		self.assertDictEqual({1: ArcCorner(5), 2: ArcCorner(5), 3: ArcCorner(5)}, polygon.Corners)
		self.assertDictEqual({}, CorneredPolygon(_Box(), {0: None}).Corners)

	def test_ValueFloat(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = CorneredPolygon(_Box(), {0: 5.0})

		self.assertEqual("A value of parameter 'corners' is not of type 'Corner'.", str(context.exception))
		self.assertListEqual(["Got type 'float'."], context.exception.__notes__)
