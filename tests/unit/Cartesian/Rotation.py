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
Unit tests for rotated groups of :mod:`pyTooling.Cartesian2D.Groups` - absolute coordinates, bounding boxes, mirroring,
moving and copies.
"""
from copy                          import copy, deepcopy
from math                          import cos, radians, sin, sqrt

from pyTooling.Cartesian2D         import Angle, Point2D, Vector2D, Offset2D, Size2D, BoundingBox2D, Alignment2D, \
                                          Line2D, VerticalLine2D, HorizontalLine2D, LineSegment2D, ArcSegment2D, \
                                          EllipticalArcSegment2D, QuadraticBezierSegment2D, CubicBezierSegment2D, \
                                          SweepDirection, toSineAndCosine
from pyTooling.Cartesian2D.Shapes  import Port, Polygon, Polyline, Circle, Ellipse, CircularSector, CircularSegment, \
                                          Annulus, AnnularSector, EllipticalSector, EllipticalSegment, Path, Triangle
from pyTooling.Cartesian2D.Groups  import Group2D, Canvas2D, YAxisDirection, EmptyGroupError
from pyTooling.Cartesian2D.Drawing import Font, Text, TextAlignment
from pyTooling.Testing             import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def _Rounded(values: tuple[float, ...]) -> tuple[float, ...]:
	return tuple(round(value, 9) + 0.0 for value in values)


def _Rectangle(x: float, y: float, width: float, height: float) -> Polygon:
	return Polygon((Point2D(x, y), Point2D(x + width, y), Point2D(x + width, y + height), Point2D(x, y + height)))


class SineAndCosine(Testcase):
	def test_QuarterTurns(self) -> None:
		"""Multiples of 90 degrees give exact integers, also negative and beyond 360 degrees."""
		self.assertTupleEqual((0, 1), toSineAndCosine(0))
		self.assertTupleEqual((1, 0), toSineAndCosine(90))
		self.assertTupleEqual((0, -1), toSineAndCosine(180))
		self.assertTupleEqual((-1, 0), toSineAndCosine(270))
		self.assertTupleEqual((0, 1), toSineAndCosine(360))
		self.assertTupleEqual((-1, 0), toSineAndCosine(-90))
		self.assertTupleEqual((1, 0), toSineAndCosine(450))

	def test_OtherAngles(self) -> None:
		"""Other angles are computed with math.sin and math.cos, sine first."""
		for angle in (30, 45, -60, 123.5):
			with self.subTest(angle=angle):
				self.assertTupleEqual((sin(radians(angle)), cos(radians(angle))), toSineAndCosine(angle))


class Instantiation(Testcase):
	def test_Default(self) -> None:
		group = Group2D()

		self.assertEqual(0.0, group.Rotation)

	def test_Rotation(self) -> None:
		group = Group2D(Offset2D(1, 2), rotation=90)

		self.assertEqual(90, group.Rotation)
		self.assertTupleEqual((1, 2), group.Offset.ToTuple())

	def test_Int(self) -> None:
		group = Group2D(rotation=1)

		self.assertEqual(1, group.Rotation)

	def test_Normalized(self) -> None:
		"""An angle is stored from 0 to less than 360 degrees."""
		self.assertEqual(270, Group2D(rotation=-90).Rotation)
		self.assertEqual(90, Group2D(rotation=450).Rotation)
		self.assertEqual(0, Group2D(rotation=360).Rotation)

	def test_None(self) -> None:
		circle = Circle(Point2D(0, 0), 1)

		with self.assertRaises(ValueError) as context:
			_ = Group2D(children=(circle, ), rotation=None)

		self.assertEqual("Parameter 'rotation' is None.", str(context.exception))
		self.assertIsNone(circle.Parent)

	def test_String(self) -> None:
		circle = Circle(Point2D(0, 0), 1)

		with self.assertRaises(TypeError) as context:
			_ = Group2D(children=(circle, ), rotation="90")

		self.assertEqual("Parameter 'rotation' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertIsNone(circle.Parent)

	def test_repr(self) -> None:
		group = Group2D(Offset2D(1, 2), (Circle(Point2D(1, 1), 1), ), rotation=0.5)

		self.assertEqual("Group2D((1, 2), rotation=0.5, children=1)", repr(group))


class Property(Testcase):
	def test_Rotation(self) -> None:
		circle = Circle(Point2D(1, 0), 1)
		group =  Group2D(children=(circle, ))

		group.Rotation = 180

		self.assertEqual(180, group.Rotation)
		self.assertTupleEqual((1, 0), circle.Center.ToTuple())
		self.assertTupleEqual((-1, 0), _Rounded(circle.Center.Absolute.ToTuple()))

	def test_Rotation_Normalized(self) -> None:
		group = Group2D()

		group.Rotation = -30

		self.assertEqual(330, group.Rotation)

	def test_Rotation_None(self) -> None:
		group = Group2D(rotation=1.0)

		with self.assertRaises(ValueError) as context:
			group.Rotation = None

		self.assertEqual("Parameter 'rotation' is None.", str(context.exception))
		self.assertEqual(1.0, group.Rotation)

	def test_Rotation_String(self) -> None:
		group = Group2D()

		with self.assertRaises(TypeError) as context:
			group.Rotation = "90"

		self.assertEqual("Parameter 'rotation' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertEqual(0.0, group.Rotation)


class Absolute(Testcase):
	def test_Point_90(self) -> None:
		circle = Circle(Point2D(1, 0), 1)
		_ =      Group2D(Offset2D(10, 0), (circle, ), rotation=90)

		self.assertTupleEqual((10, 1), _Rounded(circle.Center.Absolute.ToTuple()))
		self.assertTupleEqual((1, 0), circle.Center.ToTuple())

	def test_Point_180(self) -> None:
		circle = Circle(Point2D(1, 2), 1)
		_ =      Group2D(Offset2D(10, 0), (circle, ), rotation=180)

		self.assertTupleEqual((9, -2), _Rounded(circle.Center.Absolute.ToTuple()))

	def test_Point_QuarterTurns(self) -> None:
		"""A multiple of 90 degrees rotates exactly: integer coordinates stay integers."""
		circle = Circle(Point2D(1, 0), 1)
		group =  Group2D(Offset2D(10, 0), (circle, ), rotation=90)

		self.assertTupleEqual((10, 1), circle.Center.Absolute.ToTuple())
		self.assertIsInstance(circle.Center.Absolute.X, int)

		group.Rotation = 270

		self.assertTupleEqual((10, -1), circle.Center.Absolute.ToTuple())
		self.assertIsInstance(circle.Center.Absolute.Y, int)

	def test_Point_Arbitrary(self) -> None:
		circle = Circle(Point2D(2, 0), 1)
		_ =      Group2D(Offset2D(10, 0), (circle, ), rotation=30)

		self.assertTupleEqual(_Rounded((10 + sqrt(3), 1)), _Rounded(circle.Center.Absolute.ToTuple()))

	def test_Point_Nested(self) -> None:
		circle = Circle(Point2D(1, 0), 1)
		inner =  Group2D(Offset2D(1, 0), (circle, ), rotation=90)
		_ =      Group2D(Offset2D(10, 0), (inner, ), rotation=90)

		self.assertTupleEqual((9, 1), _Rounded(circle.Center.Absolute.ToTuple()))

	def test_AbsoluteOffset(self) -> None:
		inner = Group2D(Offset2D(1, 0), rotation=90)
		outer = Group2D(Offset2D(10, 0), (inner, ), rotation=90)

		self.assertTupleEqual((10, 1), _Rounded(inner.AbsoluteOffset.ToTuple()))
		self.assertTupleEqual((10, 0), outer.AbsoluteOffset.ToTuple())

	def test_AbsoluteRotation(self) -> None:
		inner =  Group2D(rotation=90)
		outer =  Group2D(children=(inner, ), rotation=45)
		canvas = Canvas2D(children=(outer, ))

		self.assertEqual(135, inner.AbsoluteRotation)
		self.assertEqual(45, outer.AbsoluteRotation)
		self.assertEqual(0.0, canvas.AbsoluteRotation)

	def test_AbsoluteRotation_Normalized(self) -> None:
		inner = Group2D(rotation=270)
		_ =     Group2D(children=(inner, ), rotation=180)

		self.assertEqual(90, inner.AbsoluteRotation)

	def test_Port(self) -> None:
		circle = Circle(Point2D(1, 0), 1)
		port =   Port("east", Offset2D(1, 0), direction=Vector2D(1, 0), parent=circle)
		_ =      Group2D(Offset2D(10, 0), (circle, ), rotation=90)

		self.assertTupleEqual((10, 2), _Rounded(port.AbsolutePosition.ToTuple()))
		self.assertTupleEqual((10, 2), _Rounded(port.AbsoluteOffset.ToTuple()))
		self.assertEqual(90, port.AbsoluteRotation)
		self.assertTupleEqual((0, 1), _Rounded(port.AbsoluteDirection.ToTuple()))
		self.assertTupleEqual((1, 0), port.Direction.ToTuple())

	def test_Port_OfGroup(self) -> None:
		group = Group2D(Offset2D(10, 0), rotation=180)
		port =  Port("west", Offset2D(1, 0), direction=Vector2D(1, 0), parent=group)

		self.assertTupleEqual((9, 0), _Rounded(port.AbsolutePosition.ToTuple()))
		self.assertTupleEqual((-1, 0), _Rounded(port.AbsoluteDirection.ToTuple()))

	def test_Port_NoDirection(self) -> None:
		group = Group2D(rotation=180)
		port =  Port("west", Offset2D(1, 0), parent=group)

		self.assertIsNone(port.AbsoluteDirection)

	def test_Port_NoRotation(self) -> None:
		group = Group2D(Offset2D(10, 0))
		port =  Port("east", Offset2D(1, 0), direction=Vector2D(1, 0), parent=group)

		self.assertIs(port.Direction, port.AbsoluteDirection)
		self.assertEqual(0, port.AbsoluteRotation)

	def test_Port_NoParent(self) -> None:
		port = Port("east", Offset2D(1, 0))

		self.assertEqual(0.0, port.AbsoluteRotation)


class BoundingBoxes(Testcase):
	def test_Rectangle_90(self) -> None:
		rectangle = _Rectangle(0, 0, 4, 2)
		group =     Group2D(Offset2D(10, 0), (rectangle, ), rotation=90)

		self.assertTupleEqual((8, 0, 10, 4), _Rounded(group.BoundingBox.ToTuple()))
		self.assertTupleEqual((8, 0, 10, 4), _Rounded(rectangle.AbsoluteBoundingBox.ToTuple()))
		self.assertTupleEqual((0, 0, 4, 2), rectangle.BoundingBox.ToTuple())

	def test_Rectangle_45(self) -> None:
		square = _Rectangle(-1, -1, 2, 2)
		group =  Group2D(children=(square, ), rotation=45)

		self.assertTupleEqual(_Rounded((-sqrt(2), -sqrt(2), sqrt(2), sqrt(2))), _Rounded(group.BoundingBox.ToTuple()))

	def test_Circle(self) -> None:
		circle = Circle(Point2D(3, 0), 1)
		group =  Group2D(children=(circle, ), rotation=90)

		self.assertTupleEqual((-1, 2, 1, 4), _Rounded(group.BoundingBox.ToTuple()))

	def test_Ellipse(self) -> None:
		ellipse = Ellipse(Point2D(0, 0), 3, 1)
		group =   Group2D(children=(ellipse, ), rotation=90)

		self.assertTupleEqual((-1, -3, 1, 3), _Rounded(group.BoundingBox.ToTuple()))

	def test_CircularSector(self) -> None:
		sector = CircularSector(Point2D(3, 0), 1, Angle.FromDegrees(0), Angle.FromDegrees(90))
		group =  Group2D(children=(sector, ), rotation=90)

		self.assertTupleEqual((-1, 3, 0, 4), _Rounded(group.BoundingBox.ToTuple()))

	def test_CircularSector_30(self) -> None:
		"""Turned by 30 degrees, the sector's arc passes the topmost point of its circle."""
		sector = CircularSector(Point2D(0, 0), 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		group =  Group2D(children=(sector, ), rotation=30)

		self.assertTupleEqual(_Rounded((-1, 0, sqrt(3), 2)), _Rounded(group.BoundingBox.ToTuple()))

	def test_CircularSegment(self) -> None:
		"""Turned by 90 degrees, the quarter segment is bounded by its arc's end points."""
		segment = CircularSegment(Point2D(3, 0), 1, Angle.FromDegrees(0), Angle.FromDegrees(90))
		group =   Group2D(children=(segment, ), rotation=90)

		self.assertTupleEqual((-1, 3, 0, 4), _Rounded(group.BoundingBox.ToTuple()))

	def test_Annulus(self) -> None:
		annulus = Annulus(Point2D(3, 0), 1, 2)
		group =   Group2D(children=(annulus, ), rotation=90)

		self.assertTupleEqual((-2, 1, 2, 5), _Rounded(group.BoundingBox.ToTuple()))

	def test_AnnularSector(self) -> None:
		sector = AnnularSector(Point2D(0, 0), 1, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		group =  Group2D(children=(sector, ), rotation=45)

		self.assertTupleEqual(_Rounded((-sqrt(2), sqrt(2) / 2, sqrt(2), 2)), _Rounded(group.BoundingBox.ToTuple()))

	def test_EllipticalSector(self) -> None:
		sector = EllipticalSector(Point2D(0, 0), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		group =  Group2D(children=(sector, ), rotation=90)

		self.assertTupleEqual((-2, 0, 0, 4), _Rounded(group.BoundingBox.ToTuple()))

	def test_EllipticalSegment(self) -> None:
		segment = EllipticalSegment(Point2D(0, 0), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		group =   Group2D(children=(segment, ), rotation=-90)

		self.assertTupleEqual((0, -4, 2, 0), _Rounded(group.BoundingBox.ToTuple()))

	def test_ArcSegment(self) -> None:
		arc =   ArcSegment2D(Point2D(1, 0), Point2D(-1, 0), center=Point2D(0, 0), direction=SweepDirection.Counterclockwise)
		group = Group2D(children=(arc, ), rotation=90)

		self.assertTupleEqual((-1, -1, 0, 1), _Rounded(group.BoundingBox.ToTuple()))

	def test_EllipticalArcSegment(self) -> None:
		arc =   EllipticalArcSegment2D(Point2D(4, 0), Point2D(-4, 0), Point2D(0, 0), 4, 2)
		group = Group2D(children=(arc, ), rotation=90)

		self.assertTupleEqual((-2, -4, 0, 4), _Rounded(group.BoundingBox.ToTuple()))

	def test_EllipticalArcSegment_30(self) -> None:
		"""Turned by 30 degrees, the half ellipse's box is the one of its rotated extreme points."""
		arc =     EllipticalArcSegment2D(Point2D(4, 0), Point2D(-4, 0), Point2D(0, 0), 4, 2)
		group =   Group2D(children=(arc, ), rotation=30)
		box =     group.BoundingBox
		rotated = EllipticalArcSegment2D.FromAngles(
			Point2D(0, 0),
			4,
			2,
			Angle.FromDegrees(0),
			Angle.FromDegrees(180),
			axisDirection=Vector2D(cos(radians(30)), sin(radians(30)))
		)

		self.assertTupleEqual(_Rounded(rotated.BoundingBox.ToTuple()), _Rounded(box.ToTuple()))

	def test_QuadraticBezierSegment(self) -> None:
		curve = QuadraticBezierSegment2D(Point2D(0, 0), Point2D(1, 2), Point2D(2, 0))
		group = Group2D(children=(curve, ), rotation=90)

		self.assertTupleEqual((-1, 0, 0, 2), _Rounded(group.BoundingBox.ToTuple()))

	def test_CubicBezierSegment(self) -> None:
		curve = CubicBezierSegment2D(Point2D(0, 0), Point2D(0, 4), Point2D(4, 4), Point2D(4, 0))
		group = Group2D(children=(curve, ), rotation=90)

		self.assertTupleEqual((-3, 0, 0, 4), _Rounded(group.BoundingBox.ToTuple()))

	def test_LineSegment(self) -> None:
		line =  LineSegment2D(Point2D(1, 0), Point2D(2, 0))
		group = Group2D(children=(line, ), rotation=180)

		self.assertTupleEqual((-2, 0, -1, 0), _Rounded(group.BoundingBox.ToTuple()))

	def test_Polyline(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(2, 0), Point2D(2, 1)))
		group =    Group2D(children=(polyline, ), rotation=-90)

		self.assertTupleEqual((0, -2, 1, 0), _Rounded(group.BoundingBox.ToTuple()))

	def test_Text(self) -> None:
		text =  Text(Point2D(0, 0), "ab", font=Font("monospace", 10))
		group = Group2D(children=(text, ), rotation=90)

		self.assertTupleEqual((0, -2, 12, 8), _Rounded(text.BoundingBox.ToTuple()))
		self.assertTupleEqual((-8, 0, 2, 12), _Rounded(group.BoundingBox.ToTuple()))

	def test_Nested(self) -> None:
		rectangle = _Rectangle(0, 0, 4, 2)
		inner =     Group2D(Offset2D(1, 0), (rectangle, ), rotation=90)
		outer =     Group2D(Offset2D(10, 0), (inner, ), rotation=90)

		self.assertTupleEqual((6, -1, 10, 1), _Rounded(outer.BoundingBox.ToTuple()))
		self.assertTupleEqual((6, -1, 10, 1), _Rounded(rectangle.AbsoluteBoundingBox.ToTuple()))

	def test_Nested_Unrotated(self) -> None:
		rectangle = _Rectangle(0, 0, 4, 2)
		inner =     Group2D(Offset2D(1, 0), (rectangle, ))
		outer =     Group2D(Offset2D(10, 0), (inner, ), rotation=180)

		self.assertTupleEqual((5, -2, 9, 0), _Rounded(outer.BoundingBox.ToTuple()))
		self.assertTupleEqual((-5, -2, -1, 0), _Rounded(inner._RotatedBoundingBox(0, -1).ToTuple()))

	def test_Empty(self) -> None:
		group = Group2D(rotation=90)

		with self.assertRaises(EmptyGroupError) as context:
			_ = group.BoundingBox

		self.assertEqual("Group2D has no children.", str(context.exception))

	def test_Empty_Nested(self) -> None:
		outer = Group2D(children=(Group2D(), ), rotation=90)

		with self.assertRaises(EmptyGroupError):
			_ = outer.DecoratedBoundingBox

	def test_DecoratedBoundingBox(self) -> None:
		circle = Circle(Point2D(0, 0), 1)
		_ =      Port("east", Offset2D(1, 0), marker=Circle(Point2D(1, 0), 1), parent=circle)
		group =  Group2D(Offset2D(10, 0), (circle, ), rotation=90)

		self.assertTupleEqual((9, -1, 11, 1), _Rounded(group.BoundingBox.ToTuple()))
		self.assertTupleEqual((9, -1, 11, 3), _Rounded(group.DecoratedBoundingBox.ToTuple()))
		self.assertTupleEqual((9, -1, 11, 3), _Rounded(circle.AbsoluteDecoratedBoundingBox.ToTuple()))

	def test_DecoratedBoundingBox_GroupPort(self) -> None:
		group = Group2D(Offset2D(10, 0), (Circle(Point2D(0, 0), 1), ), rotation=180)
		_ =     Port("east", Offset2D(2, 0), marker=Circle(Point2D(0, 0), 1), parent=group)

		self.assertTupleEqual((7, -1, 11, 1), _Rounded(group.DecoratedBoundingBox.ToTuple()))

	def test_DecoratedBoundingBox_Nested(self) -> None:
		inner = Group2D(Offset2D(1, 0), (Circle(Point2D(0, 0), 1), ))
		_ =     Port("east", Offset2D(2, 0), marker=Circle(Point2D(0, 0), 1), parent=inner)
		outer = Group2D(children=(inner, ), rotation=90)

		self.assertTupleEqual((-1, 0, 1, 4), _Rounded(outer.DecoratedBoundingBox.ToTuple()))


class Mirroring(Testcase):
	def test_MirrorX(self) -> None:
		circle = Circle(Point2D(2, 0), 1)
		group =  Group2D(Offset2D(10, 0), (circle, ), rotation=30)
		before = circle.Center.Absolute
		axis =   group.BoundingBox.MinX

		group.MirrorX(Alignment2D.MinX)

		after = circle.Center.Absolute
		self.assertEqual(330, group.Rotation)
		self.assertAlmostEqual(2 * axis - before.X, after.X)
		self.assertAlmostEqual(before.Y, after.Y)

	def test_MirrorY(self) -> None:
		circle = Circle(Point2D(2, 0), 1)
		group =  Group2D(Offset2D(10, 0), (circle, ), rotation=30)

		group.MirrorY(Alignment2D.CenterY, 3)

		self.assertEqual(330, group.Rotation)
		self.assertTupleEqual(_Rounded((10 + sqrt(3), 7)), _Rounded(circle.Center.Absolute.ToTuple()))

	def test_MirrorAt_Group(self) -> None:
		circle =   Circle(Point2D(2, 0), 1)
		group =    Group2D(Offset2D(10, 0), (circle, ), rotation=30)
		diagonal = Line2D.FromPoints(Point2D(0, 0), Point2D(1, 1))
		before =   circle.Center.Absolute

		group.MirrorAt(diagonal)

		self.assertEqual(330, group.Rotation)
		self.assertTupleEqual(_Rounded((before.Y, before.X)), _Rounded(circle.Center.Absolute.ToTuple()))

	def test_MirrorAt_Child(self) -> None:
		polygon = _Rectangle(1, 0, 2, 1)
		group =   Group2D(Offset2D(10, 0), (polygon, ), rotation=45)
		before =  [point.Absolute for point in polygon.Points]

		polygon.MirrorAt(VerticalLine2D(5))

		self.assertEqual(45, group.Rotation)
		for previous, point in zip(before, polygon.Points):
			self.assertTupleEqual(_Rounded((10 - previous.X, previous.Y)), _Rounded(point.Absolute.ToTuple()))

	def test_MirrorAt_Child_Horizontal(self) -> None:
		circle = Circle(Point2D(2, 0), 1)
		_ =      Group2D(Offset2D(10, 0), (circle, ), rotation=90)

		circle.MirrorAt(HorizontalLine2D(1))

		self.assertTupleEqual((10, 0), _Rounded(circle.Center.Absolute.ToTuple()))

	def test_Canvas(self) -> None:
		circle = Circle(Point2D(2, 0), 1)
		group =  Group2D(Offset2D(10, 5), (circle, ), rotation=30)
		canvas = Canvas2D(YAxisDirection.Up, children=(group, ))
		before = circle.Center.Absolute

		canvas.Mirror()

		self.assertEqual(330, group.Rotation)
		self.assertTupleEqual(_Rounded((before.X, -before.Y)), _Rounded(circle.Center.Absolute.ToTuple()))

	def test_Unrotated(self) -> None:
		group = Group2D(Offset2D(10, 0), (Circle(Point2D(2, 0), 1), ))

		group.MirrorX()

		self.assertEqual(0, group.Rotation)
		self.assertEqual("0.0", str(group.Rotation))


class Moving(Testcase):
	def test_MoveTo_Polygon(self) -> None:
		polygon = _Rectangle(1, 0, 2, 1)
		group =   Group2D(Offset2D(10, 0), (polygon, ), rotation=60)
		canvas =  Canvas2D()
		before =  [point.Absolute.ToTuple() for point in polygon.Points]

		polygon.MoveTo(canvas)

		self.assertIs(canvas, polygon.Parent)
		self.assertTupleEqual((), group.Children)
		for previous, point in zip(before, polygon.Points):
			self.assertTupleEqual(_Rounded(previous), _Rounded(point.Absolute.ToTuple()))

	def test_MoveTo_Rotated(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 1)
		source =  Group2D(Offset2D(10, 0), (ellipse, ), rotation=60)
		target =  Group2D(Offset2D(0, 5), rotation=-45)
		before =  ellipse.AbsoluteBoundingBox

		ellipse.MoveTo(target)

		self.assertIs(target, ellipse.Parent)
		self.assertTupleEqual(_Rounded(before.ToTuple()), _Rounded(ellipse.AbsoluteBoundingBox.ToTuple()))
		self.assertTupleEqual((), source.Children)

	def test_MoveTo_Group(self) -> None:
		circle = Circle(Point2D(2, 0), 1)
		inner =  Group2D(Offset2D(1, 0), (circle, ), rotation=30)
		source = Group2D(Offset2D(10, 0), (inner, ), rotation=90)
		target = Group2D(Offset2D(0, 5), rotation=45)
		before = circle.Center.Absolute

		inner.MoveTo(target)

		self.assertAlmostEqual(75, inner.Rotation)
		self.assertTupleEqual((2, 0), circle.Center.ToTuple())
		self.assertTupleEqual(_Rounded(before.ToTuple()), _Rounded(circle.Center.Absolute.ToTuple()))
		self.assertTupleEqual((), source.Children)

	def test_MoveTo_None(self) -> None:
		circle = Circle(Point2D(2, 0), 1)
		_ =      Group2D(Offset2D(10, 0), (circle, ), rotation=90)

		circle.MoveTo(None)

		self.assertIsNone(circle.Parent)
		self.assertTupleEqual((10, 2), _Rounded(circle.Center.ToTuple()))

	def test_MoveTo_KeepCoordinates(self) -> None:
		circle = Circle(Point2D(2, 0), 1)
		_ =      Group2D(Offset2D(10, 0), (circle, ), rotation=90)

		circle.MoveTo(None, keepPosition=False)

		self.assertTupleEqual((2, 0), circle.Center.ToTuple())

	def test_MoveTo_Text(self) -> None:
		text =   Text(Point2D(2, 0), "a")
		_ =      Group2D(Offset2D(10, 0), (text, ), rotation=90)
		canvas = Canvas2D()

		text.MoveTo(canvas)

		self.assertTupleEqual((10, 2), _Rounded(text.Position.ToTuple()))
		self.assertEqual(90, text.Rotation, "The glyphs keep their absolute direction.")

	def test_AlignTo(self) -> None:
		circle =    Circle(Point2D(2, 0), 1)
		_ =         Group2D(Offset2D(10, 0), (circle, ), rotation=90)
		reference = Circle(Point2D(0, 20), 3)

		circle.AlignTo(reference, Alignment2D.MaxY)

		self.assertAlmostEqual(23, circle.AbsoluteBoundingBox.MaxY)
		self.assertAlmostEqual(10, circle.Center.Absolute.X)

	def test_Rotate(self) -> None:
		group = Group2D(Offset2D(1, 0), rotation=45)

		group._Rotate(90)

		self.assertEqual(135, group.Rotation)
		self.assertTupleEqual((0, 1), _Rounded(group.Offset.ToTuple()))


class Rotating(Testcase):
	"""Rotate(angle, center): coordinates rewritten in place, exact for multiples of 90 degrees."""

	def test_LineSegment(self) -> None:
		segment = LineSegment2D(Point2D(1, 2), Point2D(3, 2))

		result = segment.Rotate(90, Point2D(0, 0))

		self.assertIs(segment, result)
		self.assertTupleEqual(((-2, 1), (-2, 3)), segment.ToTuple())
		self.assertIs(int, type(segment.Start.X))

	def test_Center(self) -> None:
		segment = LineSegment2D(Point2D(1, 2), Point2D(3, 2))

		segment.Rotate(180, Point2D(1, 1))

		self.assertTupleEqual(((1, 0), (-1, 0)), segment.ToTuple())

	def test_BoundingBoxCenter(self) -> None:
		"""Without a center, the element rotates about the center of its bounding box."""
		polygon = _Rectangle(0, 0, 4, 2)

		polygon.Rotate(90)

		self.assertTupleEqual(((3, -1), (3, 3), (1, 3), (1, -1)), tuple(point.ToTuple() for point in polygon.Points))

	def test_Angle(self) -> None:
		segment = LineSegment2D(Point2D(1, 0), Point2D(2, 0))

		segment.Rotate(30, Point2D(0, 0))

		self.assertTupleEqual(_Rounded((cos(radians(30)), sin(radians(30)))), _Rounded(segment.Start.ToTuple()))

	def test_QuarterTurns(self) -> None:
		"""Four quarter turns are the identity, without rounding."""
		polygon = _Rectangle(1, 2, 3, 4)
		before =  tuple(point.ToTuple() for point in polygon.Points)

		for _ in range(4):
			polygon.Rotate(90, Point2D(0, 0))

		self.assertTupleEqual(before, tuple(point.ToTuple() for point in polygon.Points))

	def test_Ports(self) -> None:
		polygon = _Rectangle(0, 0, 2, 2)
		port =    Port("east", Offset2D(2, 1), direction=Vector2D(1, 0), parent=polygon)

		polygon.Rotate(90, Point2D(0, 0))

		self.assertTupleEqual((-1, 2), port.Offset.ToTuple())
		self.assertTupleEqual((0, 1), port.Direction.ToTuple())

	def test_Circle(self) -> None:
		circle = Circle(Point2D(2, 0), 1)

		circle.Rotate(90, Point2D(0, 0))

		self.assertTupleEqual((0, 2), circle.Center.ToTuple())

	def test_Ellipse(self) -> None:
		"""The direction turns too; it stays in the half-plane of a non-negative first component."""
		ellipse = Ellipse(Point2D(2, 0), 3, 1)

		ellipse.Rotate(90, Point2D(0, 0))

		self.assertTupleEqual((0, 2), ellipse.Center.ToTuple())
		self.assertTupleEqual((0, 1), ellipse.AxisDirection.ToTuple())

	def test_EllipticalArc(self) -> None:
		"""The ellipse turns with the end points; the parametric angles stay."""
		arc = EllipticalArcSegment2D(Point2D(4, 0), Point2D(0, 2), Point2D(0, 0), 4, 2)

		arc.Rotate(90, Point2D(0, 0))

		self.assertTupleEqual(((0, 4), (-2, 0)), (arc.Start.ToTuple(), arc.End.ToTuple()))
		self.assertTupleEqual((0, 1), arc.AxisDirection.ToTuple())
		self.assertEqual(Angle.FromDegrees(0), arc.StartAngle)
		self.assertEqual(Angle.FromDegrees(90), arc.SweepAngle)
		self.assertEqual(BoundingBox2D(-2, 0, 0, 4), arc.BoundingBox)

	def test_EllipticalArc_Reversed(self) -> None:
		"""Rotated by 180 degrees, the direction is normalized back: the parametric angles turn by 180 degrees."""
		arc = EllipticalArcSegment2D(Point2D(4, 0), Point2D(1, 2), Point2D(1, 0), 3, 2)

		arc.Rotate(180, Point2D(0, 0))

		self.assertTupleEqual(((-4, 0), (-1, -2)), (arc.Start.ToTuple(), arc.End.ToTuple()))
		self.assertTupleEqual((-1, 0), arc.Center.ToTuple())
		self.assertTupleEqual((1, 0), arc.AxisDirection.ToTuple())
		self.assertEqual(Angle.FromDegrees(180), arc.StartAngle)
		self.assertEqual(Angle.FromDegrees(90), arc.SweepAngle)

	def test_Bezier(self) -> None:
		curve = QuadraticBezierSegment2D(Point2D(0, 0), Point2D(1, 1), Point2D(2, 0))

		curve.Rotate(180, Point2D(0, 0))

		self.assertTupleEqual(((0, 0), (-1, -1), (-2, 0)), curve.ToTuple())

	def test_Path(self) -> None:
		"""A path rotates its joints once and its edges' other points."""
		path = Path((
			LineSegment2D(Point2D(0, 0), Point2D(2, 0)),
			QuadraticBezierSegment2D(Point2D(2, 0), Point2D(3, 1), Point2D(2, 2))
		))

		path.Rotate(90, Point2D(0, 0))

		self.assertTupleEqual(((0, 0), (0, 2), (-2, 2)), tuple(point.ToTuple() for point in path.Points))
		self.assertTupleEqual(((0, 2), (-1, 3), (-2, 2)), path.Segments[1].ToTuple())

	def test_Group(self) -> None:
		"""A group turns its offset and its rotation; its children keep their coordinates."""
		circle = Circle(Point2D(1, 0), 1)
		group =  Group2D(Offset2D(2, 0), (circle, ), rotation=30)

		group.Rotate(90, Point2D(0, 0))

		self.assertEqual(120, group.Rotation)
		self.assertTupleEqual((0, 2), group.Offset.ToTuple())
		self.assertTupleEqual((1, 0), circle.Center.ToTuple())

	def test_Text(self) -> None:
		"""A text rotates its position and turns its glyphs."""
		text = Text(Point2D(2, 0), "a", rotation=30)

		text.Rotate(90, Point2D(0, 0))

		self.assertTupleEqual((0, 2), text.Position.ToTuple())
		self.assertEqual(120, text.Rotation)

	def test_Triangle_DerivedElements(self) -> None:
		"""A triangle's derived elements rotate with it and stay its derived elements."""
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
		incircle = triangle.Incircle

		triangle.Rotate(90, Point2D(0, 0))

		self.assertIs(incircle, triangle.Incircle)
		self.assertTupleEqual((-1, 1), _Rounded(incircle.Center.ToTuple()))

	def test_DerivedElement(self) -> None:
		"""A derived element rotated on its own disconnects."""
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
		incircle = triangle.Incircle

		incircle.Rotate(45)

		self.assertIsNone(incircle.DerivedFrom)
		self.assertIsNot(incircle, triangle.Incircle)

	def test_MoveTo_QuarterTurn(self) -> None:
		"""Moving an element between frames of rotations 90 degrees apart keeps integer coordinates exact."""
		polygon = _Rectangle(1, 0, 2, 1)
		_ =       Group2D(Offset2D(10, 0), (polygon, ), rotation=90)
		canvas =  Canvas2D()

		polygon.MoveTo(canvas)

		self.assertTupleEqual(((10, 1), (10, 3), (9, 3), (9, 1)), tuple(point.ToTuple() for point in polygon.Points))

	def test_Angle_None(self) -> None:
		segment = LineSegment2D(Point2D(1, 0), Point2D(2, 0))

		with self.assertRaises(ValueError) as context:
			segment.Rotate(None)

		self.assertEqual("Parameter 'angle' is None.", str(context.exception))

	def test_Angle_str(self) -> None:
		segment = LineSegment2D(Point2D(1, 0), Point2D(2, 0))

		with self.assertRaises(TypeError) as context:
			segment.Rotate("90")

		self.assertEqual("Parameter 'angle' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Center_tuple(self) -> None:
		segment = LineSegment2D(Point2D(1, 0), Point2D(2, 0))

		with self.assertRaises(TypeError) as context:
			segment.Rotate(90, (0, 0))

		self.assertEqual("Parameter 'center' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)


class Copies(Testcase):
	def test_Copy(self) -> None:
		group = Group2D(Offset2D(1, 2), (Circle(Point2D(1, 0), 1), ), rotation=60)

		groupCopy = group.Copy()

		self.assertEqual(60, groupCopy.Rotation)
		self.assertTupleEqual(_Rounded(group.BoundingBox.ToTuple()), _Rounded(groupCopy.BoundingBox.ToTuple()))

	def test_copy(self) -> None:
		group = Group2D(rotation=60)

		self.assertEqual(60, copy(group).Rotation)

	def test_deepcopy(self) -> None:
		group = Group2D(Offset2D(1, 2), (Circle(Point2D(1, 0), 1), ), rotation=60)

		groupCopy = deepcopy(group)

		self.assertEqual(60, groupCopy.Rotation)
		self.assertTupleEqual(
			_Rounded(group.Children[0].Center.Absolute.ToTuple()),
			_Rounded(groupCopy.Children[0].Center.Absolute.ToTuple())
		)

	def test_Copy_Independent(self) -> None:
		group =     Group2D(rotation=60)
		groupCopy = group.Copy()

		groupCopy.Rotation = 0.0

		self.assertEqual(60, group.Rotation)


class CanvasRotation(Testcase):
	def test_Default(self) -> None:
		canvas = Canvas2D()

		self.assertEqual(0, canvas.Rotation)
		self.assertEqual(0, canvas.AbsoluteRotation)

	def test_Rotation(self) -> None:
		circle = Circle(Point2D(1, 0), 1)
		canvas = Canvas2D(children=(circle, ), rotation=-270)

		self.assertEqual(90, canvas.Rotation)
		self.assertEqual(90, canvas.AbsoluteRotation)
		self.assertTupleEqual((0, 1), circle.Center.Absolute.ToTuple())
		self.assertEqual("Canvas2D(Up, None, rotation=90, children=1)", repr(canvas))

	def test_Rotation_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Canvas2D(rotation=None)

		self.assertEqual("Parameter 'rotation' is None.", str(context.exception))

	def test_Rotation_String(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Canvas2D(rotation="90")

		self.assertEqual("Parameter 'rotation' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Property(self) -> None:
		circle = Circle(Point2D(1, 0), 1)
		canvas = Canvas2D(children=(circle, ))

		canvas.Rotation = -90

		self.assertEqual(270, canvas.Rotation)
		self.assertTupleEqual((0, -1), circle.Center.Absolute.ToTuple())

	def test_Property_None(self) -> None:
		canvas = Canvas2D(rotation=30)

		with self.assertRaises(ValueError) as context:
			canvas.Rotation = None

		self.assertEqual("Parameter 'rotation' is None.", str(context.exception))
		self.assertEqual(30, canvas.Rotation)

	def test_Group(self) -> None:
		group = Group2D(Offset2D(10, 0), rotation=90)
		_ =     Canvas2D(children=(group, ), rotation=90)

		self.assertEqual(180, group.AbsoluteRotation)
		self.assertTupleEqual((0, 10), group.AbsoluteOffset.ToTuple())

	def test_BoundingBox(self) -> None:
		canvas = Canvas2D(children=(_Rectangle(0, 0, 4, 2), ), rotation=90)

		self.assertEqual(BoundingBox2D(-2, 0, 0, 4), canvas.BoundingBox)
		self.assertEqual(BoundingBox2D(-2, 0, 0, 4), canvas.DecoratedBoundingBox)

	def test_BoundingBox_Empty(self) -> None:
		canvas = Canvas2D(rotation=90)

		with self.assertRaises(EmptyGroupError):
			_ = canvas.BoundingBox

		with self.assertRaises(EmptyGroupError):
			_ = canvas.DecoratedBoundingBox

	def test_Mirror(self) -> None:
		"""A mirrored rotated canvas keeps the drawing's appearance: a point at y is at height - y afterwards."""
		circle = Circle(Point2D(1, 2), 1)
		canvas = Canvas2D(YAxisDirection.Up, Size2D(10, 10), (circle, ), rotation=90)

		canvas.Mirror()

		self.assertEqual(270, canvas.Rotation)
		self.assertIs(YAxisDirection.Down, canvas.Direction)
		self.assertTupleEqual((-2, 9), circle.Center.Absolute.ToTuple())

	def test_Copy(self) -> None:
		canvas = Canvas2D(children=(Circle(Point2D(1, 0), 1), ), rotation=30)

		self.assertEqual(30, canvas.Copy().Rotation)
		self.assertEqual(30, copy(canvas).Rotation)
		self.assertEqual(30, deepcopy(canvas).Rotation)


class TextRotation(Testcase):
	def test_Default(self) -> None:
		self.assertEqual(0, Text(Point2D(0, 0), "a").Rotation)

	def test_Parameter(self) -> None:
		self.assertEqual(270, Text(Point2D(0, 0), "a", rotation=-90).Rotation)

	def test_Parameter_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Text(Point2D(0, 0), "a", rotation=None)

		self.assertEqual("Parameter 'rotation' is None.", str(context.exception))

	def test_Parameter_WrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Text(Point2D(0, 0), "a", rotation="90")

		self.assertEqual("Parameter 'rotation' is not of type 'float' or 'int'.", str(context.exception))

	def test_Setter(self) -> None:
		text = Text(Point2D(0, 0), "a")

		text.Rotation = 450

		self.assertEqual(90, text.Rotation)

	def test_Setter_None(self) -> None:
		text = Text(Point2D(0, 0), "a")

		with self.assertRaises(ValueError):
			text.Rotation = None

	def test_BoundingBox(self) -> None:
		"""The estimate (0..12 by -2..8, baseline at the position) turned by 90 degrees about the position."""
		text = Text(Point2D(0, 0), "ab", font=Font("monospace", 10), rotation=90)

		self.assertTupleEqual((-8, 0, 2, 12), _Rounded(text.BoundingBox.ToTuple()))

	def test_BoundingBox_InRotatedGroup(self) -> None:
		"""A text turned by -90 degrees in a group turned by 90 degrees is upright on the canvas."""
		text =  Text(Point2D(0, 0), "ab", font=Font("monospace", 10), rotation=-90)
		group = Group2D(children=(text, ), rotation=90)

		self.assertTupleEqual((0, -2, 12, 8), _Rounded(group.BoundingBox.ToTuple()))

	def test_FlipX(self) -> None:
		text = Text(Point2D(2, 0), "a", rotation=30)

		text.FlipX()

		self.assertEqual(330, text.Rotation)
		self.assertIs(TextAlignment.Right, text.Alignment)

	def test_FlipY(self) -> None:
		"""Flipping negates the rotation, as a group's mirroring does; the glyphs read normally."""
		text = Text(Point2D(0, 2), "a", rotation=30)

		text.FlipY()

		self.assertEqual(330, text.Rotation)

	def test_Copy(self) -> None:
		self.assertEqual(45, Text(Point2D(0, 0), "a", rotation=45).Copy().Rotation)

