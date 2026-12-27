# ==================================================================================================================== #
#             _____           _ _               ____           _            _             _____ ____                   #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  / ___|__ _ _ __| |_ ___  ___(_) __ _ _ __ |___ /|  _ \                  #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` || |   / _` | '__| __/ _ \/ __| |/ _` | '_ \  |_ \| | | |                 #
# | |_) | |_| || | (_) | (_) | | | | | | (_| || |__| (_| | |  | ||  __/\__ \ | (_| | | | |___) | |_| |                 #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)____\__,_|_|   \__\___||___/_|\__,_|_| |_|____/|____/                  #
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
Unit tests for :mod:`pyTooling.Cartesian3D`: points, offsets and sizes, their copies, comparisons and
arithmetic.
"""
from copy                         import copy, deepcopy
from math                         import isclose, pi, sqrt

from pyTooling.Cartesian3D        import Base3D, Element3D, Origin3D, Point3D, BaseVector3D, Vector3D, Offset3D, \
                                         Size3D, BoundingBox3D, Segment3D, LineSegment3D, Alignment3D, Plane3D, \
                                         YZPlane3D, XZPlane3D, XYPlane3D, Ray3D
from pyTooling.Cartesian3D.Groups import Group3D
from pyTooling.Cartesian2D        import Point2D, Offset2D, Alignment2D, VerticalLine2D, Ray2D, AlreadyOwnedError, \
                                         DuplicatePointError
from pyTooling.Exceptions         import AlreadyInHierarchyError, DuplicateElementError, InvalidOperationError
from pyTooling.MetaClasses        import AbstractClassError
from pyTooling.Testing            import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Instantiation(Testcase):
	def test_Origin(self) -> None:
		origin = Origin3D()

		self.assertIsInstance(origin.X, int)
		self.assertIsInstance(origin.Y, int)
		self.assertIsInstance(origin.Z, int)
		self.assertEqual(0, origin.X)
		self.assertEqual(0, origin.Y)
		self.assertEqual(0, origin.Z)
		self.assertTupleEqual((0, 0, 0), origin.ToTuple())
		self.assertEqual("Origin3D(0, 0, 0)", repr(origin))

	def test_Point_int(self) -> None:
		point = Point3D(1, 2, 3)

		self.assertIsInstance(point.X, int)
		self.assertIsInstance(point.Y, int)
		self.assertIsInstance(point.Z, int)
		self.assertEqual(1, point.X)
		self.assertEqual(2, point.Y)
		self.assertEqual(3, point.Z)
		self.assertTupleEqual((1, 2, 3), point.ToTuple())
		self.assertEqual("Point3D(1, 2, 3)", repr(point))

	def test_Point_float(self) -> None:
		point = Point3D(1.0, 2.0, 3.0)

		self.assertIsInstance(point.X, float)
		self.assertIsInstance(point.Y, float)
		self.assertIsInstance(point.Z, float)
		self.assertEqual(1.0, point.X)
		self.assertEqual(2.0, point.Y)
		self.assertEqual(3.0, point.Z)
		self.assertTupleEqual((1.0, 2.0, 3.0), point.ToTuple())
		self.assertEqual("Point3D(1.0, 2.0, 3.0)", repr(point))

	def test_Point_str1(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Point3D("1", 2, 3)

		self.assertEqual("Parameter 'x' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Point_str2(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Point3D(1, "2", 3)

		self.assertEqual("Parameter 'y' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Point_str3(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Point3D(1, 2, "3")

		self.assertEqual("Parameter 'z' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Offset_int(self) -> None:
		offset = Offset3D(1, 2, 3)

		self.assertIsInstance(offset.XOffset, int)
		self.assertIsInstance(offset.YOffset, int)
		self.assertIsInstance(offset.ZOffset, int)
		self.assertEqual(1, offset.XOffset)
		self.assertEqual(2, offset.YOffset)
		self.assertEqual(3, offset.ZOffset)
		self.assertTupleEqual((1, 2, 3), offset.ToTuple())
		self.assertEqual("Offset3D(1, 2, 3)", repr(offset))

	def test_Offset_float(self) -> None:
		offset = Offset3D(1.0, 2.0, 3.0)

		self.assertIsInstance(offset.XOffset, float)
		self.assertIsInstance(offset.YOffset, float)
		self.assertIsInstance(offset.ZOffset, float)
		self.assertEqual(1.0, offset.XOffset)
		self.assertEqual(2.0, offset.YOffset)
		self.assertEqual(3.0, offset.ZOffset)
		self.assertTupleEqual((1.0, 2.0, 3.0), offset.ToTuple())
		self.assertEqual("Offset3D(1.0, 2.0, 3.0)", repr(offset))

	def test_Offset_str1(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Offset3D("1", 2, 3)

		self.assertEqual("Parameter 'xOffset' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Offset_str2(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Offset3D(1, "2", 3)

		self.assertEqual("Parameter 'yOffset' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Offset_str3(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Offset3D(1, 2, "3")

		self.assertEqual("Parameter 'zOffset' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Size_int(self) -> None:
		size = Size3D(1, 2, 3)

		self.assertIsInstance(size.Width, int)
		self.assertIsInstance(size.Height, int)
		self.assertIsInstance(size.Depth, int)
		self.assertEqual(1, size.Width)
		self.assertEqual(2, size.Height)
		self.assertEqual(3, size.Depth)
		self.assertTupleEqual((1, 2, 3), size.ToTuple())
		self.assertEqual("Size3D(1, 2, 3)", repr(size))

	def test_Size_float(self) -> None:
		size = Size3D(1.0, 2.0, 3.0)

		self.assertIsInstance(size.Width, float)
		self.assertIsInstance(size.Height, float)
		self.assertIsInstance(size.Depth, float)
		self.assertEqual(1.0, size.Width)
		self.assertEqual(2.0, size.Height)
		self.assertEqual(3.0, size.Depth)
		self.assertTupleEqual((1.0, 2.0, 3.0), size.ToTuple())
		self.assertEqual("Size3D(1.0, 2.0, 3.0)", repr(size))

	def test_Size_str1(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Size3D("1", 2, 3)

		self.assertEqual("Parameter 'width' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Size_str2(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Size3D(1, "2", 3)

		self.assertEqual("Parameter 'height' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Size_str3(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Size3D(1, 2, "3")

		self.assertEqual("Parameter 'depth' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_LineSegment(self) -> None:
		point1 = Point3D(1, 2, 3)
		point2 = Point3D(2, 3, 4)

		line = LineSegment3D(point1, point2)

		offset = Offset3D(1, 1, 1)

		self.assertEqual(sqrt(3), line.Length)
		self.assertEqual(offset, line.ToOffset())
		self.assertIs(Vector3D, type(line.ToVector()))
		self.assertEqual(Vector3D(1, 1, 1), line.ToVector())
		self.assertTupleEqual(((1, 2, 3), (2, 3, 4)), line.ToTuple())

	def test_Point_None1(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Point3D(None, 2, 3)

		self.assertEqual("Parameter 'x' is None.", str(context.exception))

	def test_Point_None2(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Point3D(1, None, 3)

		self.assertEqual("Parameter 'y' is None.", str(context.exception))

	def test_Point_None3(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Point3D(1, 2, None)

		self.assertEqual("Parameter 'z' is None.", str(context.exception))

	def test_Offset_None1(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Offset3D(None, 2, 3)

		self.assertEqual("Parameter 'xOffset' is None.", str(context.exception))

	def test_Offset_None2(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Offset3D(1, None, 3)

		self.assertEqual("Parameter 'yOffset' is None.", str(context.exception))

	def test_Offset_None3(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Offset3D(1, 2, None)

		self.assertEqual("Parameter 'zOffset' is None.", str(context.exception))

	def test_Size_None1(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Size3D(None, 2, 3)

		self.assertEqual("Parameter 'width' is None.", str(context.exception))

	def test_Size_None2(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Size3D(1, None, 3)

		self.assertEqual("Parameter 'height' is None.", str(context.exception))

	def test_Size_None3(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Size3D(1, 2, None)

		self.assertEqual("Parameter 'depth' is None.", str(context.exception))

	def test_LineSegment_None1(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = LineSegment3D(None, Point3D(1, 2, 3))

		self.assertEqual("Parameter 'start' is None.", str(context.exception))

	def test_LineSegment_None2(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = LineSegment3D(Point3D(1, 2, 3), None)

		self.assertEqual("Parameter 'end' is None.", str(context.exception))


class Properties(Testcase):
	def test_Point_X(self) -> None:
		point = Point3D(1, 2, 3)

		point.X = 3.5

		self.assertEqual(3.5, point.X)
		self.assertTupleEqual((3.5, 2, 3), point.ToTuple())

	def test_Point_x_None(self) -> None:
		point = Point3D(1, 2, 3)

		with self.assertRaises(ValueError) as context:
			point.X = None

		self.assertEqual("Parameter 'x' is None.", str(context.exception))
		self.assertTupleEqual((1, 2, 3), point.ToTuple())

	def test_Point_x_str(self) -> None:
		point = Point3D(1, 2, 3)

		with self.assertRaises(TypeError) as context:
			point.X = "3.5"

		self.assertEqual("Parameter 'x' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual((1, 2, 3), point.ToTuple())

	def test_Point_Y(self) -> None:
		point = Point3D(1, 2, 3)

		point.Y = 3.5

		self.assertEqual(3.5, point.Y)
		self.assertTupleEqual((1, 3.5, 3), point.ToTuple())

	def test_Point_y_None(self) -> None:
		point = Point3D(1, 2, 3)

		with self.assertRaises(ValueError) as context:
			point.Y = None

		self.assertEqual("Parameter 'y' is None.", str(context.exception))
		self.assertTupleEqual((1, 2, 3), point.ToTuple())

	def test_Point_y_str(self) -> None:
		point = Point3D(1, 2, 3)

		with self.assertRaises(TypeError) as context:
			point.Y = "3.5"

		self.assertEqual("Parameter 'y' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual((1, 2, 3), point.ToTuple())

	def test_Point_Z(self) -> None:
		point = Point3D(1, 2, 3)

		point.Z = 3.5

		self.assertEqual(3.5, point.Z)
		self.assertTupleEqual((1, 2, 3.5), point.ToTuple())

	def test_Point_z_None(self) -> None:
		point = Point3D(1, 2, 3)

		with self.assertRaises(ValueError) as context:
			point.Z = None

		self.assertEqual("Parameter 'z' is None.", str(context.exception))
		self.assertTupleEqual((1, 2, 3), point.ToTuple())

	def test_Point_z_str(self) -> None:
		point = Point3D(1, 2, 3)

		with self.assertRaises(TypeError) as context:
			point.Z = "3.5"

		self.assertEqual("Parameter 'z' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual((1, 2, 3), point.ToTuple())

	def test_Offset_XOffset(self) -> None:
		offset = Offset3D(1, 2, 3)

		offset.XOffset = 3.5

		self.assertEqual(3.5, offset.XOffset)
		self.assertTupleEqual((3.5, 2, 3), offset.ToTuple())

	def test_Offset_xOffset_None(self) -> None:
		offset = Offset3D(1, 2, 3)

		with self.assertRaises(ValueError) as context:
			offset.XOffset = None

		self.assertEqual("Parameter 'xOffset' is None.", str(context.exception))
		self.assertTupleEqual((1, 2, 3), offset.ToTuple())

	def test_Offset_xOffset_str(self) -> None:
		offset = Offset3D(1, 2, 3)

		with self.assertRaises(TypeError) as context:
			offset.XOffset = "3.5"

		self.assertEqual("Parameter 'xOffset' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual((1, 2, 3), offset.ToTuple())

	def test_Offset_YOffset(self) -> None:
		offset = Offset3D(1, 2, 3)

		offset.YOffset = 3.5

		self.assertEqual(3.5, offset.YOffset)
		self.assertTupleEqual((1, 3.5, 3), offset.ToTuple())

	def test_Offset_yOffset_None(self) -> None:
		offset = Offset3D(1, 2, 3)

		with self.assertRaises(ValueError) as context:
			offset.YOffset = None

		self.assertEqual("Parameter 'yOffset' is None.", str(context.exception))
		self.assertTupleEqual((1, 2, 3), offset.ToTuple())

	def test_Offset_yOffset_str(self) -> None:
		offset = Offset3D(1, 2, 3)

		with self.assertRaises(TypeError) as context:
			offset.YOffset = "3.5"

		self.assertEqual("Parameter 'yOffset' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual((1, 2, 3), offset.ToTuple())

	def test_Offset_ZOffset(self) -> None:
		offset = Offset3D(1, 2, 3)

		offset.ZOffset = 3.5

		self.assertEqual(3.5, offset.ZOffset)
		self.assertTupleEqual((1, 2, 3.5), offset.ToTuple())

	def test_Offset_zOffset_None(self) -> None:
		offset = Offset3D(1, 2, 3)

		with self.assertRaises(ValueError) as context:
			offset.ZOffset = None

		self.assertEqual("Parameter 'zOffset' is None.", str(context.exception))
		self.assertTupleEqual((1, 2, 3), offset.ToTuple())

	def test_Offset_zOffset_str(self) -> None:
		offset = Offset3D(1, 2, 3)

		with self.assertRaises(TypeError) as context:
			offset.ZOffset = "3.5"

		self.assertEqual("Parameter 'zOffset' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual((1, 2, 3), offset.ToTuple())

	def test_Size_Width(self) -> None:
		size = Size3D(1, 2, 3)

		size.Width = 3.5

		self.assertEqual(3.5, size.Width)
		self.assertTupleEqual((3.5, 2, 3), size.ToTuple())

	def test_Size_width_None(self) -> None:
		size = Size3D(1, 2, 3)

		with self.assertRaises(ValueError) as context:
			size.Width = None

		self.assertEqual("Parameter 'width' is None.", str(context.exception))
		self.assertTupleEqual((1, 2, 3), size.ToTuple())

	def test_Size_width_str(self) -> None:
		size = Size3D(1, 2, 3)

		with self.assertRaises(TypeError) as context:
			size.Width = "3.5"

		self.assertEqual("Parameter 'width' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual((1, 2, 3), size.ToTuple())

	def test_Size_Height(self) -> None:
		size = Size3D(1, 2, 3)

		size.Height = 3.5

		self.assertEqual(3.5, size.Height)
		self.assertTupleEqual((1, 3.5, 3), size.ToTuple())

	def test_Size_height_None(self) -> None:
		size = Size3D(1, 2, 3)

		with self.assertRaises(ValueError) as context:
			size.Height = None

		self.assertEqual("Parameter 'height' is None.", str(context.exception))
		self.assertTupleEqual((1, 2, 3), size.ToTuple())

	def test_Size_height_str(self) -> None:
		size = Size3D(1, 2, 3)

		with self.assertRaises(TypeError) as context:
			size.Height = "3.5"

		self.assertEqual("Parameter 'height' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual((1, 2, 3), size.ToTuple())

	def test_Size_Depth(self) -> None:
		size = Size3D(1, 2, 3)

		size.Depth = 3.5

		self.assertEqual(3.5, size.Depth)
		self.assertTupleEqual((1, 2, 3.5), size.ToTuple())

	def test_Size_depth_None(self) -> None:
		size = Size3D(1, 2, 3)

		with self.assertRaises(ValueError) as context:
			size.Depth = None

		self.assertEqual("Parameter 'depth' is None.", str(context.exception))
		self.assertTupleEqual((1, 2, 3), size.ToTuple())

	def test_Size_depth_str(self) -> None:
		size = Size3D(1, 2, 3)

		with self.assertRaises(TypeError) as context:
			size.Depth = "3.5"

		self.assertEqual("Parameter 'depth' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual((1, 2, 3), size.ToTuple())

	def test_LineSegment_Start(self) -> None:
		line =  LineSegment3D(Point3D(1, 2, 3), Point3D(4, 5, 6))
		point = Point3D(7, 8, 9)

		line.Start = point

		self.assertIs(point, line.Start)
		self.assertTupleEqual(((7, 8, 9), (4, 5, 6)), line.ToTuple())

	def test_LineSegment_start_None(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 5, 6))

		with self.assertRaises(ValueError) as context:
			line.Start = None

		self.assertEqual("Parameter 'start' is None.", str(context.exception))
		self.assertTupleEqual(((1, 2, 3), (4, 5, 6)), line.ToTuple())

	def test_LineSegment_start_tuple(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 5, 6))

		with self.assertRaises(TypeError) as context:
			line.Start = (7, 8, 9)

		self.assertEqual("Parameter 'start' is not of type 'Point3D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)
		self.assertTupleEqual(((1, 2, 3), (4, 5, 6)), line.ToTuple())

	def test_LineSegment_End(self) -> None:
		line =  LineSegment3D(Point3D(1, 2, 3), Point3D(4, 5, 6))
		point = Point3D(7, 8, 9)

		line.End = point

		self.assertIs(point, line.End)
		self.assertTupleEqual(((1, 2, 3), (7, 8, 9)), line.ToTuple())

	def test_LineSegment_end_None(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 5, 6))

		with self.assertRaises(ValueError) as context:
			line.End = None

		self.assertEqual("Parameter 'end' is None.", str(context.exception))
		self.assertTupleEqual(((1, 2, 3), (4, 5, 6)), line.ToTuple())

	def test_LineSegment_end_tuple(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 5, 6))

		with self.assertRaises(TypeError) as context:
			line.End = (7, 8, 9)

		self.assertEqual("Parameter 'end' is not of type 'Point3D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)
		self.assertTupleEqual(((1, 2, 3), (4, 5, 6)), line.ToTuple())


class Aliases(Testcase):
	def test_Point(self) -> None:
		"""The deprecated aliases ``x``, ``y`` and ``z`` warn, when read or assigned."""
		point = Point3D(1, 2, 3)

		for alias in ("x", "y", "z"):
			name =    alias[0].upper() + alias[1:]
			message = (
				f"Property 'Point3D.{alias}' is deprecated since pyTooling v10.2.0, use 'Point3D.{name}'. "
				"It's removed in pyTooling v11."
			)

			with self.subTest(alias=alias):
				with self.assertWarns(DeprecationWarning) as context:
					setattr(point, alias, 7.5)

				self.assertEqual(message, str(context.warning))
				self.assertEqual(__file__, context.filename)
				self.assertEqual(7.5, getattr(point, name))

				with self.assertWarns(DeprecationWarning) as context:
					value = getattr(point, alias)

				self.assertEqual(message, str(context.warning))
				self.assertEqual(__file__, context.filename)
				self.assertEqual(7.5, value)
				self.assertEqual(message, getattr(Point3D, alias).fget.__deprecated__)
				self.assertEqual(message, getattr(Point3D, alias).fset.__deprecated__)

	def test_Offset(self) -> None:
		"""The deprecated aliases ``xOffset``, ``yOffset`` and ``zOffset`` warn, when read or assigned."""
		offset = Offset3D(1, 2, 3)

		for alias in ("xOffset", "yOffset", "zOffset"):
			name =    alias[0].upper() + alias[1:]
			message = (
				f"Property 'Offset3D.{alias}' is deprecated since pyTooling v10.2.0, use 'Offset3D.{name}'. "
				"It's removed in pyTooling v11."
			)

			with self.subTest(alias=alias):
				with self.assertWarns(DeprecationWarning) as context:
					setattr(offset, alias, 7.5)

				self.assertEqual(message, str(context.warning))
				self.assertEqual(__file__, context.filename)
				self.assertEqual(7.5, getattr(offset, name))

				with self.assertWarns(DeprecationWarning) as context:
					value = getattr(offset, alias)

				self.assertEqual(message, str(context.warning))
				self.assertEqual(__file__, context.filename)
				self.assertEqual(7.5, value)
				self.assertEqual(message, getattr(Offset3D, alias).fget.__deprecated__)
				self.assertEqual(message, getattr(Offset3D, alias).fset.__deprecated__)

	def test_Size(self) -> None:
		"""The deprecated aliases ``width``, ``height`` and ``depth`` warn, when read or assigned."""
		size = Size3D(1, 2, 3)

		for alias in ("width", "height", "depth"):
			name =    alias[0].upper() + alias[1:]
			message = (
				f"Property 'Size3D.{alias}' is deprecated since pyTooling v10.2.0, use 'Size3D.{name}'. "
				"It's removed in pyTooling v11."
			)

			with self.subTest(alias=alias):
				with self.assertWarns(DeprecationWarning) as context:
					setattr(size, alias, 7.5)

				self.assertEqual(message, str(context.warning))
				self.assertEqual(__file__, context.filename)
				self.assertEqual(7.5, getattr(size, name))

				with self.assertWarns(DeprecationWarning) as context:
					value = getattr(size, alias)

				self.assertEqual(message, str(context.warning))
				self.assertEqual(__file__, context.filename)
				self.assertEqual(7.5, value)
				self.assertEqual(message, getattr(Size3D, alias).fget.__deprecated__)
				self.assertEqual(message, getattr(Size3D, alias).fset.__deprecated__)

	def test_LineSegment(self) -> None:
		"""The deprecated aliases ``start`` and ``end`` warn, when read or assigned."""
		line =  LineSegment3D(Point3D(1, 2, 3), Point3D(2, 3, 4))
		start = Point3D(4, 5, 6)
		end =   Point3D(7, 8, 9)

		with self.assertWarns(DeprecationWarning) as context:
			line.start = start

		self.assertEqual(
			"Property 'Segment3D.start' is deprecated since pyTooling v10.2.0, use 'Segment3D.Start'. "
			"It's removed in pyTooling v11.",
			str(context.warning)
		)
		self.assertEqual(__file__, context.filename)
		self.assertIs(start, line.Start)

		with self.assertWarns(DeprecationWarning) as context:
			value = line.start

		self.assertEqual(
			"Property 'Segment3D.start' is deprecated since pyTooling v10.2.0, use 'Segment3D.Start'. "
			"It's removed in pyTooling v11.",
			str(context.warning)
		)
		self.assertIs(start, value)

		with self.assertWarns(DeprecationWarning) as context:
			line.end = end

		self.assertEqual(
			"Property 'Segment3D.end' is deprecated since pyTooling v10.2.0, use 'Segment3D.End'. "
			"It's removed in pyTooling v11.",
			str(context.warning)
		)
		self.assertEqual(__file__, context.filename)
		self.assertIs(end, line.End)

		with self.assertWarns(DeprecationWarning) as context:
			value = line.end

		self.assertEqual(
			"Property 'Segment3D.end' is deprecated since pyTooling v10.2.0, use 'Segment3D.End'. "
			"It's removed in pyTooling v11.",
			str(context.warning)
		)
		self.assertIs(end, value)


class LineSegment(Testcase):
	def test_Length(self) -> None:
		"""Every axis contributes its own difference: 2² + 3² + 6² = 7²."""
		line = LineSegment3D(Point3D(0, 0, 0), Point3D(2, 3, 6))

		self.assertEqual(7.0, line.Length)

	def test_AngleTo_Perpendicular(self) -> None:
		line1 = LineSegment3D(Point3D(0, 0, 0), Point3D(2, 0, 0))
		line2 = LineSegment3D(Point3D(2, 0, 0), Point3D(2, 0, 2))

		self.assertEqual(pi / 2, line1.AngleTo(line2))

	def test_AngleTo_Parallel(self) -> None:
		"""Same direction, different lengths: the cosine of the angle rounds to 1.0000000000000002, outside acos' domain."""
		line1 = LineSegment3D(Point3D(0, 0, 0), Point3D(1, 1, 1))
		line2 = LineSegment3D(Point3D(0, 0, 0), Point3D(2, 2, 2))

		self.assertEqual(0.0, line1.AngleTo(line2))

	def test_AngleTo_Opposite(self) -> None:
		"""Opposite directions: the cosine of the angle rounds to -1.0000000000000002, outside acos' domain."""
		line1 = LineSegment3D(Point3D(0, 0, 0), Point3D(1, 1, 1))
		line2 = LineSegment3D(Point3D(0, 0, 0), Point3D(-2, -2, -2))

		self.assertEqual(pi, line1.AngleTo(line2))

	def test_AngleTo_None(self) -> None:
		line = LineSegment3D(Point3D(0, 0, 0), Point3D(2, 0, 0))

		with self.assertRaises(ValueError) as context:
			_ = line.AngleTo(None)

		self.assertEqual("Parameter 'other' is None.", str(context.exception))

	def test_AngleTo_Type(self) -> None:
		line = LineSegment3D(Point3D(0, 0, 0), Point3D(2, 0, 0))

		with self.assertRaises(TypeError) as context:
			_ = line.AngleTo(Point3D(2, 0, 0))

		self.assertEqual("Parameter 'other' is not of type 'LineSegment3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian3D.Point3D'."], context.exception.__notes__)

	def test_AngleTo_ZeroLength(self) -> None:
		line1 = LineSegment3D(Point3D(1, 1, 1), Point3D(1, 1, 1))
		line2 = LineSegment3D(Point3D(0, 0, 0), Point3D(2, 0, 0))

		with self.assertRaises(ValueError) as context:
			_ = line1.AngleTo(line2)

		self.assertEqual("Line segment has length 0.", str(context.exception))
		self.assertListEqual([
			"Got line segment ((1, 1, 1) → (1, 1, 1)).",
			"Can't determine an angle between two lines if one of the lines has no direction, due to a zero-length."
		], context.exception.__notes__)

	def test_AngleTo_ZeroLengthOther(self) -> None:
		line1 = LineSegment3D(Point3D(0, 0, 0), Point3D(2, 0, 0))
		line2 = LineSegment3D(Point3D(1, 1, 1), Point3D(1, 1, 1))

		with self.assertRaises(ValueError) as context:
			_ = line1.AngleTo(line2)

		self.assertEqual("Parameter 'other' has length 0.", str(context.exception))
		self.assertListEqual([
			"Got line segment ((1, 1, 1) → (1, 1, 1)).",
			"Can't determine an angle between two lines if one of the lines has no direction, due to a zero-length."
		], context.exception.__notes__)


class Copy(Testcase):
	def test_Origin(self) -> None:
		origin = Origin3D()

		with self.assertRaises(InvalidOperationError) as context:
			_ = origin.Copy()

		self.assertEqual("An origin can't be copied.", str(context.exception))
		self.assertIsInstance(context.exception, RuntimeError)

	def test_Point_int(self) -> None:
		point = Point3D(1, 2, 3)

		newPoint = point.Copy()

		self.assertIsInstance(newPoint.X, int)
		self.assertIsInstance(newPoint.Y, int)
		self.assertIsInstance(newPoint.Z, int)
		self.assertEqual(1, newPoint.X)
		self.assertEqual(2, newPoint.Y)
		self.assertEqual(3, newPoint.Z)
		self.assertTupleEqual((1, 2, 3), newPoint.ToTuple())
		self.assertEqual("Point3D(1, 2, 3)", repr(newPoint))

	def test_Point_float(self) -> None:
		point = Point3D(1.0, 2.0, 3.0)

		newPoint = point.Copy()

		self.assertIsInstance(newPoint.X, float)
		self.assertIsInstance(newPoint.Y, float)
		self.assertIsInstance(newPoint.Z, float)
		self.assertEqual(1.0, newPoint.X)
		self.assertEqual(2.0, newPoint.Y)
		self.assertEqual(3.0, newPoint.Z)
		self.assertTupleEqual((1.0, 2.0, 3.0), newPoint.ToTuple())
		self.assertEqual("Point3D(1.0, 2.0, 3.0)", repr(newPoint))

	def test_Offset_int(self) -> None:
		offset = Offset3D(1, 2, 3)

		newOffset = offset.Copy()

		self.assertIsInstance(newOffset.XOffset, int)
		self.assertIsInstance(newOffset.YOffset, int)
		self.assertIsInstance(newOffset.ZOffset, int)
		self.assertEqual(1, newOffset.XOffset)
		self.assertEqual(2, newOffset.YOffset)
		self.assertEqual(3, newOffset.ZOffset)
		self.assertTupleEqual((1, 2, 3), newOffset.ToTuple())
		self.assertEqual("Offset3D(1, 2, 3)", repr(newOffset))

	def test_Offset_float(self) -> None:
		offset = Offset3D(1.0, 2.0, 3.0)

		newOffset = offset.Copy()

		self.assertIsInstance(newOffset.XOffset, float)
		self.assertIsInstance(newOffset.YOffset, float)
		self.assertIsInstance(newOffset.ZOffset, float)
		self.assertEqual(1.0, newOffset.XOffset)
		self.assertEqual(2.0, newOffset.YOffset)
		self.assertEqual(3.0, newOffset.ZOffset)
		self.assertTupleEqual((1.0, 2.0, 3.0), newOffset.ToTuple())
		self.assertEqual("Offset3D(1.0, 2.0, 3.0)", repr(newOffset))

	def test_Size_int(self) -> None:
		size = Size3D(1, 2, 3)

		newSize = size.Copy()

		self.assertIsInstance(newSize.Width, int)
		self.assertIsInstance(newSize.Height, int)
		self.assertIsInstance(newSize.Depth, int)
		self.assertEqual(1, newSize.Width)
		self.assertEqual(2, newSize.Height)
		self.assertEqual(3, newSize.Depth)
		self.assertTupleEqual((1, 2, 3), newSize.ToTuple())
		self.assertEqual("Size3D(1, 2, 3)", repr(newSize))

	def test_Size_float(self) -> None:
		size = Size3D(1.0, 2.0, 3.0)

		newSize = size.Copy()

		self.assertIsInstance(newSize.Width, float)
		self.assertIsInstance(newSize.Height, float)
		self.assertIsInstance(newSize.Depth, float)
		self.assertEqual(1.0, newSize.Width)
		self.assertEqual(2.0, newSize.Height)
		self.assertEqual(3.0, newSize.Depth)
		self.assertTupleEqual((1.0, 2.0, 3.0), newSize.ToTuple())
		self.assertEqual("Size3D(1.0, 2.0, 3.0)", repr(newSize))

	def test_Origin_Coordinates(self) -> None:
		"""An origin can't be moved by assigning a coordinate, also not by the deprecated lower-case properties."""
		origin = Origin3D()

		for name in ("X", "Y", "Z"):
			with self.subTest(name=name):
				with self.assertRaises(InvalidOperationError) as context:
					setattr(origin, name, 1)

				self.assertEqual("An origin can't be moved.", str(context.exception))
				self.assertEqual(0, getattr(origin, name))

		for name in ("x", "y", "z"):
			with self.subTest(name=name):
				with self.assertWarns(DeprecationWarning):
					with self.assertRaises(InvalidOperationError):
						setattr(origin, name, 1)

		self.assertTupleEqual((0, 0, 0), origin.ToTuple())

	def test_Origin_InplaceAdd(self) -> None:
		origin = Origin3D()

		with self.assertRaises(InvalidOperationError) as context:
			origin += Offset3D(1, 1, 1)

		self.assertEqual("An origin can't be moved.", str(context.exception))
		self.assertListEqual(["Use operator '+' to create a new point."], context.exception.__notes__)
		self.assertTupleEqual((0, 0, 0), origin.ToTuple())

	def test_Origin_InplaceSubtract(self) -> None:
		origin = Origin3D()

		with self.assertRaises(InvalidOperationError) as context:
			origin -= Offset3D(1, 1, 1)

		self.assertEqual("An origin can't be moved.", str(context.exception))
		self.assertListEqual(["Use operator '-' to create a new point."], context.exception.__notes__)
		self.assertTupleEqual((0, 0, 0), origin.ToTuple())

	def test_Origin_copy(self) -> None:
		origin = Origin3D()

		with self.assertRaises(InvalidOperationError):
			_ = copy(origin)

	def test_Origin_deepcopy(self) -> None:
		origin = Origin3D()

		with self.assertRaises(InvalidOperationError):
			_ = deepcopy(origin)

	def test_Point_Independent(self) -> None:
		point = Point3D(1, 2, 3)

		newPoint =  point.Copy()
		newPoint += (5, 5, 5)

		self.assertIsNot(point, newPoint)
		self.assertTupleEqual((1, 2, 3), point.ToTuple())
		self.assertTupleEqual((6, 7, 8), newPoint.ToTuple())

	def test_Point_copy(self) -> None:
		point = Point3D(1, 2, 3)

		newPoint = copy(point)

		self.assertIs(Point3D, type(newPoint))
		self.assertIsNot(point, newPoint)
		self.assertTupleEqual((1, 2, 3), newPoint.ToTuple())

	def test_Point_deepcopy(self) -> None:
		point = Point3D(1, 2, 3)

		newPoint = deepcopy(point)

		self.assertIs(Point3D, type(newPoint))
		self.assertIsNot(point, newPoint)
		self.assertTupleEqual((1, 2, 3), newPoint.ToTuple())

	def test_Offset_copy(self) -> None:
		offset = Offset3D(1, 2, 3)

		newOffset = copy(offset)

		self.assertIs(Offset3D, type(newOffset))
		self.assertIsNot(offset, newOffset)
		self.assertEqual(offset, newOffset)

	def test_Offset_deepcopy(self) -> None:
		offset = Offset3D(1, 2, 3)

		newOffset = deepcopy(offset)

		self.assertIs(Offset3D, type(newOffset))
		self.assertIsNot(offset, newOffset)
		self.assertEqual(offset, newOffset)

	def test_Size_copy(self) -> None:
		size = Size3D(1, 2, 3)

		newSize = copy(size)

		self.assertIs(Size3D, type(newSize))
		self.assertIsNot(size, newSize)
		self.assertTupleEqual((1, 2, 3), newSize.ToTuple())

	def test_Size_deepcopy(self) -> None:
		size = Size3D(1, 2, 3)

		newSize = deepcopy(size)

		self.assertIs(Size3D, type(newSize))
		self.assertIsNot(size, newSize)
		self.assertTupleEqual((1, 2, 3), newSize.ToTuple())

	def test_LineSegment(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(2, 3, 4))

		newLine =       line.Copy()
		newLine.Start += (5, 5, 5)
		newLine.End +=   (5, 5, 5)

		self.assertIs(LineSegment3D, type(newLine))
		self.assertIsNot(line, newLine)
		self.assertIsNot(line.Start, newLine.Start)
		self.assertIsNot(line.End, newLine.End)
		self.assertTupleEqual(((1, 2, 3), (2, 3, 4)), line.ToTuple())
		self.assertTupleEqual(((6, 7, 8), (7, 8, 9)), newLine.ToTuple())

	def test_LineSegment_copy(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(2, 3, 4))

		newLine = copy(line)

		self.assertIs(LineSegment3D, type(newLine))
		self.assertIsNot(line.Start, newLine.Start)
		self.assertIsNot(line.End, newLine.End)
		self.assertTupleEqual(((1, 2, 3), (2, 3, 4)), newLine.ToTuple())

	def test_LineSegment_deepcopy(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(2, 3, 4))

		newLine = deepcopy(line)

		self.assertIs(LineSegment3D, type(newLine))
		self.assertIsNot(line.Start, newLine.Start)
		self.assertIsNot(line.End, newLine.End)
		self.assertTupleEqual(((1, 2, 3), (2, 3, 4)), newLine.ToTuple())

	def test_LineSegment_deepcopy_Group(self) -> None:
		"""A deep copy owns its points and isn't in the group of the original."""
		group = Group3D()
		line =  LineSegment3D(Point3D(1, 2, 3), Point3D(2, 3, 4), parent=group)

		newLine = deepcopy(line)

		self.assertIsNone(newLine.Parent)
		self.assertIs(newLine, newLine.Start.Parent)
		self.assertIs(newLine, newLine.End.Parent)
		self.assertTupleEqual((line, ), group.Children)

	def test_LineSegment_Origin(self) -> None:
		"""A segment moves its points, so it doesn't take an origin."""
		with self.assertRaises(InvalidOperationError) as context:
			_ = LineSegment3D(Origin3D(), Point3D(2, 3, 4))

		self.assertEqual("An origin can't be copied.", str(context.exception))
		self.assertListEqual(["Use 'Point3D(0, 0, 0)' as a point of a segment."], context.exception.__notes__)

	def test_LineSegment_Origin_NotCopied(self) -> None:
		origin = Origin3D()

		for start, end in (
			(origin, Point3D(2, 3, 4)),
			(Point3D(2, 3, 4), origin)
		):
			with self.subTest(start=start):
				with self.assertRaises(InvalidOperationError) as context:
					_ = LineSegment3D(start, end, copyPoints=False)

				self.assertEqual("An origin can't be a point of a segment.", str(context.exception))
				self.assertListEqual(["Use 'Point3D(0, 0, 0)' instead."], context.exception.__notes__)
				self.assertIsNone(origin.Parent)


class Comparison(Testcase):
	def test_Offset_Equal_Offset(self) -> None:
		offset1 = Offset3D(1, 2, 3)
		offset2 = Offset3D(1, 2, 3)

		self.assertEqual(offset1, offset2)

	def test_Offset_Equal_Tuple(self) -> None:
		offset1 = Offset3D(1, 2, 3)
		offset2 = (1, 2, 3)

		self.assertEqual(offset1, offset2)

	def test_Offset_Equal_int(self) -> None:
		offset1 = Offset3D(1, 2, 3)
		offset2 = 2

		with self.assertRaises(TypeError):
			_ = offset1 == offset2

	def test_Offset_Unequal_Offset(self) -> None:
		offset1 = Offset3D(1, 2, 3)
		offset2 = Offset3D(2, 3, 4)

		self.assertTrue(offset1 != offset2)


class PointArithmetic(Testcase):
	def test_Origin_Plus_Offset(self) -> None:
		"""Adding to an origin creates a new point; the origin stays."""
		origin = Origin3D()

		newPoint = origin + Offset3D(1, 2, 3)

		self.assertIs(Point3D, type(newPoint))
		self.assertEqual(1, newPoint.X)
		self.assertEqual(2, newPoint.Y)
		self.assertEqual(3, newPoint.Z)
		self.assertTupleEqual((0, 0, 0), origin.ToTuple())

	def test_Origin_Plus_Tuple(self) -> None:
		newPoint = Origin3D() + (1, 2, 3)

		self.assertIs(Point3D, type(newPoint))
		self.assertEqual(1, newPoint.X)
		self.assertEqual(2, newPoint.Y)
		self.assertEqual(3, newPoint.Z)

	def test_Point_Plus_Point(self) -> None:
		point1 = Point3D(1, 2, 3)
		point2 = Point3D(2, 3, 4)

		with self.assertRaises(TypeError):
			_ = point1 + point2

	def test_Point_Plus_Offset(self) -> None:
		point = Point3D(1, 2, 3)
		offset = Offset3D(2, 3, 4)

		newPoint = point + offset

		self.assertEqual(3, newPoint.X)
		self.assertEqual(5, newPoint.Y)
		self.assertEqual(7, newPoint.Z)

	def test_Point_Plus_Tuple(self) -> None:
		point = Point3D(1, 2, 3)
		offset = (2, 3, 4)

		newPoint = point + offset

		self.assertEqual(3, newPoint.X)
		self.assertEqual(5, newPoint.Y)
		self.assertEqual(7, newPoint.Z)

	def test_Point_InplacePlus_Offset(self) -> None:
		point = Point3D(1, 2, 3)
		offset = Offset3D(2, 3, 4)

		point += offset

		self.assertEqual(3, point.X)
		self.assertEqual(5, point.Y)
		self.assertEqual(7, point.Z)

	def test_Point_InplacePlus_Tuple(self) -> None:
		point = Point3D(1, 2, 3)
		offset = (2, 3, 4)

		point += offset

		self.assertEqual(3, point.X)
		self.assertEqual(5, point.Y)
		self.assertEqual(7, point.Z)

	def test_Point_InplacePlus_TupleComplex(self) -> None:
		point = Point3D(1, 2, 3)

		with self.assertRaises(TypeError) as context:
			point += (1j, 1, 1)

		self.assertEqual("Parameter 'x' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'complex'."], context.exception.__notes__)

	def test_Point_InplacePlus_Int(self) -> None:
		point = Point3D(1, 2, 3)

		with self.assertRaises(TypeError):
			point += 2

	def test_Point_Minus_Offset(self) -> None:
		point = Point3D(1, 2, 3)
		offset = Offset3D(2, 3, 4)

		newPoint = point + -offset

		self.assertEqual(-1, newPoint.X)
		self.assertEqual(-1, newPoint.Y)
		self.assertEqual(-1, newPoint.Z)

	def test_Point_Minus_Point(self) -> None:
		point1 = Point3D(1, 2, 3)
		point2 = Point3D(2, 3, 4)

		offset = point2 - point1

		self.assertEqual(1, offset.XOffset)
		self.assertEqual(1, offset.YOffset)
		self.assertEqual(1, offset.ZOffset)

	def test_Point_Minus_Tuple(self) -> None:
		point = Point3D(1, 2, 3)

		with self.assertRaises(TypeError):
			_ = point - 2

	def test_Point_InplaceMinus_Offset(self) -> None:
		point = Point3D(1, 2, 3)
		offset = Offset3D(2, 3, 4)

		point -= offset

		self.assertEqual(-1, point.X)
		self.assertEqual(-1, point.Y)
		self.assertEqual(-1, point.Z)

	def test_Point_InplaceMinus_Tuple(self) -> None:
		point = Point3D(1, 2, 3)
		offset = (2, 3, 4)

		point -= offset

		self.assertEqual(-1, point.X)
		self.assertEqual(-1, point.Y)
		self.assertEqual(-1, point.Z)

	def test_Point_InplaceMinus_TupleComplex(self) -> None:
		point = Point3D(1, 2, 3)

		with self.assertRaises(TypeError) as context:
			point -= (1j, 1, 1)

		self.assertEqual("Parameter 'x' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'complex'."], context.exception.__notes__)

	def test_Point_InplaceMinus_Int(self) -> None:
		point = Point3D(1, 2, 3)

		with self.assertRaises(TypeError):
			point -= 2


class OffsetArithmetic(Testcase):
	def test_Offset_Plus_Offset(self) -> None:
		offset1 = Offset3D(1, 2, 3)
		offset2 = Offset3D(2, 3, 4)

		newOffset = offset1 + offset2

		self.assertEqual(3, newOffset.XOffset)
		self.assertEqual(5, newOffset.YOffset)
		self.assertEqual(7, newOffset.ZOffset)

	def test_Offset_Plus_Tuple(self) -> None:
		offset1 = Offset3D(1, 2, 3)
		offset2 = (2, 3, 4)

		newOffset = offset1 + offset2

		self.assertEqual(3, newOffset.XOffset)
		self.assertEqual(5, newOffset.YOffset)
		self.assertEqual(7, newOffset.ZOffset)

	def test_Offset_Plus_int(self) -> None:
		offset1 = Offset3D(1, 2, 3)
		offset2 = 2

		with self.assertRaises(TypeError):
			_ = offset1 + offset2

	def test_Offset_InplacePlus_Offset(self) -> None:
		offset1 = Offset3D(1, 2, 3)
		offset2 = Offset3D(2, 3, 4)

		offset1 += offset2

		self.assertEqual(3, offset1.XOffset)
		self.assertEqual(5, offset1.YOffset)
		self.assertEqual(7, offset1.ZOffset)

	def test_Offset_InplacePlus_Tuple(self) -> None:
		offset1 = Offset3D(1, 2, 3)
		offset2 = (2, 3, 4)

		offset1 += offset2

		self.assertEqual(3, offset1.XOffset)
		self.assertEqual(5, offset1.YOffset)
		self.assertEqual(7, offset1.ZOffset)

	def test_Offset_InplacePlus_TupleComplex(self) -> None:
		offset = Offset3D(1, 2, 3)

		with self.assertRaises(TypeError) as context:
			offset += (1j, 1, 1)

		self.assertEqual("Parameter 'xOffset' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'complex'."], context.exception.__notes__)

	def test_Offset_InplacePlus_Int(self) -> None:
		offset = Offset3D(1, 2, 3)

		with self.assertRaises(TypeError):
			offset += 2

	def test_Offset_Minus_Offset(self) -> None:
		offset1 = Offset3D(1, 2, 3)
		offset2 = Offset3D(2, 3, 4)

		newOffset = offset1 - offset2

		self.assertEqual(-1, newOffset.XOffset)
		self.assertEqual(-1, newOffset.YOffset)
		self.assertEqual(-1, newOffset.ZOffset)

	def test_Offset_Minus_Tuple(self) -> None:
		offset1 = Offset3D(1, 2, 3)
		offset2 = (2, 3, 4)

		newOffset = offset1 - offset2

		self.assertEqual(-1, newOffset.XOffset)
		self.assertEqual(-1, newOffset.YOffset)
		self.assertEqual(-1, newOffset.ZOffset)

	def test_Offset_Minus_int(self) -> None:
		offset1 = Offset3D(1, 2, 3)
		offset2 = 2

		with self.assertRaises(TypeError):
			_ = offset1 - offset2

	def test_Offset_InplaceMinus_Offset(self) -> None:
		offset1 = Offset3D(1, 2, 3)
		offset2 = Offset3D(2, 3, 4)

		offset1 -= offset2

		self.assertEqual(-1, offset1.XOffset)
		self.assertEqual(-1, offset1.YOffset)
		self.assertEqual(-1, offset1.ZOffset)

	def test_Offset_InplaceMinus_Tuple(self) -> None:
		offset1 = Offset3D(1, 2, 3)
		offset2 = (2, 3, 4)

		offset1 -= offset2

		self.assertEqual(-1, offset1.XOffset)
		self.assertEqual(-1, offset1.YOffset)
		self.assertEqual(-1, offset1.ZOffset)

	def test_Offset_InplaceMinus_TupleComplex(self) -> None:
		offset = Offset3D(1, 2, 3)

		with self.assertRaises(TypeError) as context:
			offset -= (1j, 1, 1)

		self.assertEqual("Parameter 'xOffset' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'complex'."], context.exception.__notes__)

	def test_Offset_InplaceMinus_Int(self) -> None:
		offset = Offset3D(1, 2, 3)

		with self.assertRaises(TypeError):
			offset -= 2


class OffsetVectors(Testcase):
	def test_Length_int(self) -> None:
		offset = Offset3D(2, 3, 6)

		self.assertIsInstance(offset.Length, float)
		self.assertEqual(7.0, offset.Length)

	def test_Length_Zero(self) -> None:
		self.assertEqual(0.0, Offset3D(0, 0, 0).Length)

	def test_Length_ReadOnly(self) -> None:
		offset = Offset3D(2, 3, 6)

		with self.assertRaises(AttributeError):
			offset.Length = 1

	def test_ScalarProduct(self) -> None:
		dot = Offset3D(1, 2, 3).ScalarProduct(Offset3D(4, 5, 6))

		self.assertIsInstance(dot, int)
		self.assertEqual(32, dot)

	def test_ScalarProduct_Perpendicular(self) -> None:
		self.assertEqual(0, Offset3D(1, 2, 3).ScalarProduct(Offset3D(-2, 1, 0)))

	def test_ScalarProduct_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			Offset3D(1, 2, 3).ScalarProduct(None)

		self.assertEqual("Parameter 'other' is None.", str(context.exception))

	def test_ScalarProduct_Offset2D(self) -> None:
		with self.assertRaises(TypeError) as context:
			Offset3D(1, 2, 3).ScalarProduct(Offset2D(1, 2))

		self.assertEqual("Parameter 'other' is not of type 'BaseVector3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Offset2D'."], context.exception.__notes__)

	def test_VectorProduct(self) -> None:
		first =  Offset3D(1, 2, 3)
		second = Offset3D(4, 5, 6)

		cross = first.VectorProduct(second)

		self.assertIsInstance(cross, Offset3D)
		self.assertIsNot(first, cross)
		self.assertIsNot(second, cross)
		self.assertEqual(Offset3D(-3, 6, -3), cross)
		self.assertEqual(0, cross.ScalarProduct(first))
		self.assertEqual(0, cross.ScalarProduct(second))

	def test_VectorProduct_RightHanded(self) -> None:
		self.assertEqual(Offset3D(0, 0, 1), Offset3D(1, 0, 0).VectorProduct(Offset3D(0, 1, 0)))
		self.assertEqual(Offset3D(1, 0, 0), Offset3D(0, 1, 0).VectorProduct(Offset3D(0, 0, 1)))
		self.assertEqual(Offset3D(0, 1, 0), Offset3D(0, 0, 1).VectorProduct(Offset3D(1, 0, 0)))
		self.assertEqual(Offset3D(0, 0, -1), Offset3D(0, 1, 0).VectorProduct(Offset3D(1, 0, 0)))

	def test_VectorProduct_Parallel(self) -> None:
		self.assertEqual(Offset3D(0, 0, 0), Offset3D(1, 2, 3).VectorProduct(Offset3D(-2, -4, -6)))

	def test_VectorProduct_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			Offset3D(1, 2, 3).VectorProduct(None)

		self.assertEqual("Parameter 'other' is None.", str(context.exception))

	def test_VectorProduct_Tuple(self) -> None:
		with self.assertRaises(TypeError) as context:
			Offset3D(1, 2, 3).VectorProduct((4, 5, 6))

		self.assertEqual("Parameter 'other' is not of type 'BaseVector3D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_Normalized(self) -> None:
		offset = Offset3D(2, 3, 6)

		normalized = offset.Normalized()

		self.assertIsNot(offset, normalized)
		self.assertIsInstance(normalized, Offset3D)
		self.assertIsInstance(normalized.XOffset, float)
		self.assertIsInstance(normalized.YOffset, float)
		self.assertIsInstance(normalized.ZOffset, float)
		self.assertEqual(Offset3D(2 / 7, 3 / 7, 6 / 7), normalized)
		self.assertEqual(Offset3D(2, 3, 6), offset)

	def test_Normalized_Length(self) -> None:
		self.assertTrue(isclose(1.0, Offset3D(-2, 7, 1).Normalized().Length))

	def test_Normalized_Zero(self) -> None:
		with self.assertRaises(InvalidOperationError) as context:
			Offset3D(0, 0, 0).Normalized()

		self.assertEqual("A zero vector can't be normalized.", str(context.exception))
		self.assertListEqual(["Got vector (0, 0, 0).", "A zero vector has no direction."], context.exception.__notes__)

	def test_Multiply_int(self) -> None:
		offset = Offset3D(1, 2, 3)

		product = offset * 3

		self.assertIsNot(offset, product)
		self.assertIsInstance(product, Offset3D)
		self.assertIsInstance(product.XOffset, int)
		self.assertEqual(Offset3D(3, 6, 9), product)
		self.assertEqual(Offset3D(1, 2, 3), offset)

	def test_Multiply_float(self) -> None:
		product = Offset3D(1, 2, 3) * 0.5

		self.assertIsInstance(product.XOffset, float)
		self.assertEqual(Offset3D(0.5, 1.0, 1.5), product)

	def test_Multiply_Offset(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Offset3D(1, 2, 3) * Offset3D(4, 5, 6)

		self.assertEqual("Second operand is not supported by * operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'pyTooling.Cartesian3D.Offset3D'.", "Supported types for second operand: float, int"],
			context.exception.__notes__
		)

	def test_Multiply_str(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Offset3D(1, 2, 3) * "2"

		self.assertEqual("Second operand is not supported by * operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'str'.", "Supported types for second operand: float, int"],
			context.exception.__notes__
		)

	def test_ReflectedMultiply_int(self) -> None:
		offset = Offset3D(1, 2, 3)

		product = 3 * offset

		self.assertIsNot(offset, product)
		self.assertIsInstance(product, Offset3D)
		self.assertEqual(Offset3D(3, 6, 9), product)
		self.assertEqual(Offset3D(1, 2, 3), offset)

	def test_ReflectedMultiply_float(self) -> None:
		self.assertEqual(Offset3D(-0.5, -1.0, -1.5), -0.5 * Offset3D(1, 2, 3))

	def test_ReflectedMultiply_str(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = "2" * Offset3D(1, 2, 3)

		self.assertEqual("First operand is not supported by * operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'str'.", "Supported types for first operand: float, int"],
			context.exception.__notes__
		)

	def test_InplaceMultiply_int(self) -> None:
		offset =   Offset3D(1, 2, 3)
		original = offset

		offset *= 3

		self.assertIs(original, offset)
		self.assertEqual(Offset3D(3, 6, 9), offset)

	def test_InplaceMultiply_float(self) -> None:
		offset = Offset3D(1, 2, 3)

		offset *= 1.5

		self.assertIsInstance(offset.XOffset, float)
		self.assertEqual(Offset3D(1.5, 3.0, 4.5), offset)

	def test_InplaceMultiply_Tuple(self) -> None:
		offset = Offset3D(1, 2, 3)

		with self.assertRaises(TypeError) as context:
			offset *= (2, 3, 4)

		self.assertEqual("Second operand is not supported by *= operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'tuple'.", "Supported types for second operand: float, int"],
			context.exception.__notes__
		)
		self.assertEqual(Offset3D(1, 2, 3), offset)


class Vectors(Testcase):
	def test_BaseVector(self) -> None:
		with self.assertRaises(AbstractClassError) as context:
			_ = BaseVector3D(1, 2, 3)

		self.assertEqual("Class 'BaseVector3D' is abstract and needs to be derived.", str(context.exception))

	def test_Vector_int(self) -> None:
		vector = Vector3D(1, 2, 3)

		self.assertIsInstance(vector, BaseVector3D)
		self.assertNotIsInstance(vector, Offset3D)
		self.assertEqual(1, vector.XOffset)
		self.assertEqual(2, vector.YOffset)
		self.assertEqual(3, vector.ZOffset)
		self.assertTupleEqual((1, 2, 3), vector.ToTuple())

	def test_Vector_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Vector3D(1, 2, None)

		self.assertEqual("Parameter 'zOffset' is None.", str(context.exception))

	def test_Vector_str(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Vector3D(1, 2, "3")

		self.assertEqual("Parameter 'zOffset' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Offset(self) -> None:
		self.assertIsInstance(Offset3D(1, 2, 3), BaseVector3D)
		self.assertNotIsInstance(Offset3D(1, 2, 3), Vector3D)

	def test_ReadOnly_XOffset(self) -> None:
		vector = Vector3D(1, 2, 3)

		with self.assertRaises(AttributeError):
			vector.XOffset = 4

		self.assertEqual(Vector3D(1, 2, 3), vector)

	def test_ReadOnly_YOffset(self) -> None:
		vector = Vector3D(1, 2, 3)

		with self.assertRaises(AttributeError):
			vector.YOffset = 4

		self.assertEqual(Vector3D(1, 2, 3), vector)

	def test_ReadOnly_ZOffset(self) -> None:
		vector = Vector3D(1, 2, 3)

		with self.assertRaises(AttributeError):
			vector.ZOffset = 4

		self.assertEqual(Vector3D(1, 2, 3), vector)

	def test_Representation(self) -> None:
		self.assertEqual("Vector3D(1, 2, 3)", repr(Vector3D(1, 2, 3)))
		self.assertEqual("(1, 2, 3)", str(Vector3D(1, 2, 3)))
		self.assertEqual("Offset3D(1, 2, 3)", repr(Offset3D(1, 2, 3)))

	def test_Copy(self) -> None:
		vector = Vector3D(1, 2, 3)

		for newVector in (copy(vector), deepcopy(vector)):
			self.assertIs(Vector3D, type(newVector))
			self.assertEqual(vector, newVector)


class VectorComparison(Testcase):
	def test_Equal_Offset(self) -> None:
		self.assertTrue(Vector3D(1, 2, 3) == Offset3D(1, 2, 3))
		self.assertTrue(Offset3D(1, 2, 3) == Vector3D(1, 2, 3))
		self.assertTrue(Vector3D(1, 2, 3) != Offset3D(1, 2, 4))

	def test_Equal_Tuple(self) -> None:
		self.assertTrue(Vector3D(1, 2, 3) == (1, 2, 3))

	def test_Equal_int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Vector3D(1, 2, 3) == 2

		self.assertEqual("Second operand is not supported by == operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'int'.", "Supported types for second operand: BaseVector3D, tuple"],
			context.exception.__notes__
		)

	def test_NotEqual(self) -> None:
		self.assertFalse(Vector3D(1, 2, 3) != Offset3D(1, 2, 3))
		self.assertTrue(Vector3D(1, 2, 3) != (4, 2, 3))

	def test_NotEqual_int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Vector3D(1, 2, 3) != 2

		self.assertEqual("Second operand is not supported by != operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'int'.", "Supported types for second operand: BaseVector3D, tuple"],
			context.exception.__notes__
		)

	def test_Hash(self) -> None:
		self.assertEqual(hash(Vector3D(1, 2, 3)), hash(Vector3D(1.0, 2.0, 3.0)))
		self.assertEqual(hash((1, 2, 3)), hash(Vector3D(1, 2, 3)))

	def test_Hash_DictionaryKey(self) -> None:
		names = {Vector3D(0, 0, 1): "up", Vector3D(1, 0, 0): "east"}

		self.assertEqual("up", names[Vector3D(0.0, 0.0, 1.0)])
		self.assertNotIn(Vector3D(0, 0, -1), names)

	def test_Hash_Set(self) -> None:
		vectors = {Vector3D(1, 2, 3), Vector3D(1.0, 2.0, 3.0), Vector3D(3, 2, 1)}

		self.assertEqual(2, len(vectors))

	def test_Hash_Offset(self) -> None:
		self.assertIsNone(Offset3D.__hash__)

		with self.assertRaises(TypeError) as context:
			_ = hash(Offset3D(1, 2, 3))

		self.assertEqual("unhashable type: 'Offset3D'", str(context.exception))


class VectorArithmetic(Testcase):
	def test_Negate(self) -> None:
		negated = -Vector3D(1, -2, 3)

		self.assertIs(Vector3D, type(negated))
		self.assertEqual(Vector3D(-1, 2, -3), negated)

	def test_Plus_Offset(self) -> None:
		result = Vector3D(1, 2, 3) + Offset3D(2, 3, 4)

		self.assertIs(Vector3D, type(result))
		self.assertEqual(Vector3D(3, 5, 7), result)

	def test_Plus_int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Vector3D(1, 2, 3) + 2

		self.assertEqual("Second operand is not supported by + operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'int'.", "Supported types for second operand: BaseVector3D, tuple"],
			context.exception.__notes__
		)

	def test_Minus_Tuple(self) -> None:
		result = Vector3D(1, 2, 3) - (2, 3, 4)

		self.assertIs(Vector3D, type(result))
		self.assertEqual(Vector3D(-1, -1, -1), result)

	def test_Multiply(self) -> None:
		vector = Vector3D(1, 2, 3)

		for product in (vector * 2, 2 * vector):
			self.assertIs(Vector3D, type(product))
			self.assertEqual(Vector3D(2, 4, 6), product)

	def test_InplacePlus(self) -> None:
		vector =   Vector3D(1, 2, 3)
		original = vector

		vector += Offset3D(1, 1, 1)

		self.assertIsNot(original, vector)
		self.assertIs(Vector3D, type(vector))
		self.assertEqual(Vector3D(2, 3, 4), vector)
		self.assertEqual(Vector3D(1, 2, 3), original)

	def test_InplaceMultiply(self) -> None:
		vector =   Vector3D(1, 2, 3)
		original = vector

		vector *= 2

		self.assertIsNot(original, vector)
		self.assertEqual(Vector3D(2, 4, 6), vector)
		self.assertEqual(Vector3D(1, 2, 3), original)

	def test_Offset_Plus_Vector(self) -> None:
		result = Offset3D(1, 2, 3) + Vector3D(2, 3, 4)

		self.assertIs(Offset3D, type(result))
		self.assertEqual(Offset3D(3, 5, 7), result)

	def test_Offset_InplaceMinus_Vector(self) -> None:
		offset =   Offset3D(1, 2, 3)
		original = offset

		offset -= Vector3D(2, 3, 4)

		self.assertIs(original, offset)
		self.assertEqual(Offset3D(-1, -1, -1), offset)

	def test_Length_Cached(self) -> None:
		"""The length is computed on its first read and kept; a new vector computes its own."""
		vector = Vector3D(2, 3, 6)
		self.assertIsNone(vector._length)

		self.assertEqual(7.0, vector.Length)
		self.assertEqual(7.0, vector._length)
		self.assertEqual(7.0, vector.Length)

		self.assertIsNone((vector + Vector3D(0, 0, 1))._length)

	def test_Normalized(self) -> None:
		normalized = Vector3D(2, 3, 6).Normalized()

		self.assertIs(Vector3D, type(normalized))
		self.assertEqual(Vector3D(2 / 7, 3 / 7, 6 / 7), normalized)

	def test_Normalized_Zero(self) -> None:
		with self.assertRaises(InvalidOperationError) as context:
			Vector3D(0, 0, 0).Normalized()

		self.assertEqual("A zero vector can't be normalized.", str(context.exception))
		self.assertListEqual(["Got vector (0, 0, 0).", "A zero vector has no direction."], context.exception.__notes__)

	def test_ScalarProduct_Offset(self) -> None:
		self.assertEqual(20, Vector3D(1, 2, 3).ScalarProduct(Offset3D(2, 3, 4)))
		self.assertEqual(20, Offset3D(1, 2, 3).ScalarProduct(Vector3D(2, 3, 4)))

	def test_VectorProduct_Offset(self) -> None:
		cross = Vector3D(1, 0, 0).VectorProduct(Offset3D(0, 1, 0))

		self.assertIs(Vector3D, type(cross))
		self.assertEqual(Vector3D(0, 0, 1), cross)

	def test_VectorProduct_Vector(self) -> None:
		cross = Offset3D(1, 0, 0).VectorProduct(Vector3D(0, 1, 0))

		self.assertIs(Offset3D, type(cross))
		self.assertEqual(Offset3D(0, 0, 1), cross)

	def test_VectorProduct_Tuple(self) -> None:
		with self.assertRaises(TypeError) as context:
			Vector3D(1, 0, 0).VectorProduct((0, 1, 0))

		self.assertEqual("Parameter 'other' is not of type 'BaseVector3D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_Point_Plus_Vector(self) -> None:
		newPoint = Point3D(1, 2, 3) + Vector3D(2, 3, 4)

		self.assertIs(Point3D, type(newPoint))
		self.assertTupleEqual((3, 5, 7), newPoint.ToTuple())

	def test_Point_Minus_Vector(self) -> None:
		point = Point3D(1, 2, 3)

		newPoint = point - Vector3D(2, 3, 4)

		self.assertIs(Point3D, type(newPoint))
		self.assertTupleEqual((-1, -1, -1), newPoint.ToTuple())
		self.assertTupleEqual((1, 2, 3), point.ToTuple())

	def test_Point_Minus_Offset(self) -> None:
		newPoint = Point3D(1, 2, 3) - Offset3D(2, 3, 4)

		self.assertIs(Point3D, type(newPoint))
		self.assertTupleEqual((-1, -1, -1), newPoint.ToTuple())

	def test_Point_Minus_int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Point3D(1, 2, 3) - 2

		self.assertEqual("Second operand is not supported by - operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'int'.", "Supported types for second operand: Point3D, BaseVector3D"],
			context.exception.__notes__
		)

	def test_Point_InplacePlus_Vector(self) -> None:
		point =    Point3D(1, 2, 3)
		original = point

		point += Vector3D(2, 3, 4)

		self.assertIs(original, point)
		self.assertTupleEqual((3, 5, 7), point.ToTuple())

	def test_Point_InplaceMinus_Vector(self) -> None:
		point =    Point3D(1, 2, 3)
		original = point

		point -= Vector3D(2, 3, 4)

		self.assertIs(original, point)
		self.assertTupleEqual((-1, -1, -1), point.ToTuple())

	def test_BoundingBox_Plus_Vector(self) -> None:
		newBox = BoundingBox3D(1, 2, 3, 4, 6, 8) + Vector3D(10, -2, 1)

		self.assertIs(BoundingBox3D, type(newBox))
		self.assertTupleEqual((11, 0, 4, 14, 4, 9), newBox.ToTuple())

	def test_LineSegment_Move_Vector(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.Move(Vector3D(1, -1, 2))

		self.assertTupleEqual(((2, 1, 5), (5, 5, 10)), line.ToTuple())


class Bounds(Testcase):
	def test_BoundingBox_int(self) -> None:
		box = BoundingBox3D(1, 2, 3, 4, 6, 8)

		self.assertEqual(1, box.MinX)
		self.assertEqual(2, box.MinY)
		self.assertEqual(3, box.MinZ)
		self.assertEqual(4, box.MaxX)
		self.assertEqual(6, box.MaxY)
		self.assertEqual(8, box.MaxZ)
		self.assertEqual(3, box.Width)
		self.assertEqual(4, box.Height)
		self.assertEqual(5, box.Depth)
		self.assertTupleEqual((2.5, 4.0, 5.5), box.Center.ToTuple())
		self.assertTupleEqual((1, 2, 3, 4, 6, 8), box.ToTuple())

	def test_BoundingBox_float(self) -> None:
		box = BoundingBox3D(-1.5, -2.5, -3.5, 0.5, 0.5, 0.5)

		self.assertEqual(2.0, box.Width)
		self.assertEqual(3.0, box.Height)
		self.assertEqual(4.0, box.Depth)
		self.assertTupleEqual((-0.5, -1.0, -1.5), box.Center.ToTuple())

	def test_BoundingBox_Point(self) -> None:
		"""A bounding box may have no extent."""
		box = BoundingBox3D(1, 2, 3, 1, 2, 3)

		self.assertEqual(0, box.Width)
		self.assertEqual(0, box.Height)
		self.assertEqual(0, box.Depth)

	def test_BoundingBox_None1(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = BoundingBox3D(None, 2, 3, 4, 6, 8)

		self.assertEqual("Parameter 'minX' is None.", str(context.exception))

	def test_BoundingBox_None3(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = BoundingBox3D(1, 2, None, 4, 6, 8)

		self.assertEqual("Parameter 'minZ' is None.", str(context.exception))

	def test_BoundingBox_None6(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = BoundingBox3D(1, 2, 3, 4, 6, None)

		self.assertEqual("Parameter 'maxZ' is None.", str(context.exception))

	def test_BoundingBox_str1(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = BoundingBox3D("1", 2, 3, 4, 6, 8)

		self.assertEqual("Parameter 'minX' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_BoundingBox_str6(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = BoundingBox3D(1, 2, 3, 4, 6, "8")

		self.assertEqual("Parameter 'maxZ' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_BoundingBox_MaxXLess(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = BoundingBox3D(4, 2, 3, 1, 6, 8)

		self.assertEqual("Parameter 'maxX' is less than parameter 'minX'.", str(context.exception))
		self.assertListEqual(["Got minX=4 and maxX=1."], context.exception.__notes__)

	def test_BoundingBox_MaxYLess(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = BoundingBox3D(1, 6, 3, 4, 2, 8)

		self.assertEqual("Parameter 'maxY' is less than parameter 'minY'.", str(context.exception))
		self.assertListEqual(["Got minY=6 and maxY=2."], context.exception.__notes__)

	def test_BoundingBox_MaxZLess(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = BoundingBox3D(1, 2, 8, 4, 6, 3)

		self.assertEqual("Parameter 'maxZ' is less than parameter 'minZ'.", str(context.exception))
		self.assertListEqual(["Got minZ=8 and maxZ=3."], context.exception.__notes__)

	def test_BoundingBox_ReadOnly(self) -> None:
		box = BoundingBox3D(1, 2, 3, 4, 6, 8)

		with self.assertRaises(AttributeError):
			box.MinZ = 0

		self.assertEqual(3, box.MinZ)

	def test_FromPoints(self) -> None:
		box = BoundingBox3D.FromPoints((Point3D(3, -1, 0), Point3D(-2, 4, 5), Point3D(1, 1, -6)))

		self.assertIs(BoundingBox3D, type(box))
		self.assertTupleEqual((-2, -1, -6, 3, 4, 5), box.ToTuple())

	def test_FromPoints_Generator(self) -> None:
		box = BoundingBox3D.FromPoints(Point3D(x, 2 * x, 3 * x) for x in range(4))

		self.assertTupleEqual((0, 0, 0, 3, 6, 9), box.ToTuple())

	def test_FromPoints_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = BoundingBox3D.FromPoints(None)

		self.assertEqual("Parameter 'points' is None.", str(context.exception))

	def test_FromPoints_Element(self) -> None:
		"""An element iterates its key-value-pairs, so it isn't an iterable of elements."""
		with self.assertRaises(TypeError) as context:
			_ = BoundingBox3D.FromPoints(LineSegment3D(Point3D(0, 0, 0), Point3D(1, 1, 1)))

		self.assertEqual("Parameter 'points' is a single element, not an iterable of elements.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian3D.LineSegment3D'."], context.exception.__notes__)

	def test_FromPoints_int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = BoundingBox3D.FromPoints(3)

		self.assertEqual("Parameter 'points' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_FromPoints_NoneFirst(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = BoundingBox3D.FromPoints((None, Point3D(0, 0, 0)))

		self.assertEqual("An element of parameter 'points' is None.", str(context.exception))

	def test_FromPoints_NoneElement(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = BoundingBox3D.FromPoints((Point3D(0, 0, 0), None))

		self.assertEqual("An element of parameter 'points' is None.", str(context.exception))

	def test_FromPoints_tupleFirst(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = BoundingBox3D.FromPoints(((1, 1, 1), Point3D(0, 0, 0)))

		self.assertEqual("An element of parameter 'points' is not of type 'Point3D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_FromPoints_tupleElement(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = BoundingBox3D.FromPoints((Point3D(0, 0, 0), (1, 1, 1)))

		self.assertEqual("An element of parameter 'points' is not of type 'Point3D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_FromPoints_Empty(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = BoundingBox3D.FromPoints(())

		self.assertEqual("Parameter 'points' is empty.", str(context.exception))

	def test_FromBoxes(self) -> None:
		box = BoundingBox3D.FromBoxes((
			BoundingBox3D(0, 0, 0, 2, 2, 2),
			BoundingBox3D(1, -1, 1, 4, 1, 5),
			BoundingBox3D(-3, 0, 0, -1, 5, 1)
		))

		self.assertTupleEqual((-3, -1, 0, 4, 5, 5), box.ToTuple())

	def test_FromBoxes_Single(self) -> None:
		first = BoundingBox3D(0, 0, 0, 2, 2, 2)
		box =   BoundingBox3D.FromBoxes((first, ))

		self.assertTupleEqual((0, 0, 0, 2, 2, 2), box.ToTuple())
		self.assertIsNot(first, box)

	def test_FromBoxes_Generator(self) -> None:
		box = BoundingBox3D.FromBoxes(box for box in (
			BoundingBox3D(0, 0, 0, 2, 2, 2),
			BoundingBox3D(1, -1, 1, 4, 1, 5),
			BoundingBox3D(-3, 0, 0, -1, 5, 1)
		))

		self.assertTupleEqual((-3, -1, 0, 4, 5, 5), box.ToTuple())

	def test_FromBoxes_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = BoundingBox3D.FromBoxes(None)

		self.assertEqual("Parameter 'boxes' is None.", str(context.exception))

	def test_FromBoxes_int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = BoundingBox3D.FromBoxes(1)

		self.assertEqual("Parameter 'boxes' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_FromBoxes_NoneFirst(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = BoundingBox3D.FromBoxes((None, BoundingBox3D(0, 0, 0, 2, 2, 2)))

		self.assertEqual("An element of parameter 'boxes' is None.", str(context.exception))

	def test_FromBoxes_NoneElement(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = BoundingBox3D.FromBoxes((BoundingBox3D(0, 0, 0, 2, 2, 2), None))

		self.assertEqual("An element of parameter 'boxes' is None.", str(context.exception))

	def test_FromBoxes_tupleFirst(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = BoundingBox3D.FromBoxes(((0, 0, 0, 2, 2, 2), BoundingBox3D(0, 0, 0, 2, 2, 2)))

		self.assertEqual("An element of parameter 'boxes' is not of type 'BoundingBox3D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_FromBoxes_tupleElement(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = BoundingBox3D.FromBoxes((BoundingBox3D(0, 0, 0, 2, 2, 2), (0, 0, 0, 2, 2, 2)))

		self.assertEqual("An element of parameter 'boxes' is not of type 'BoundingBox3D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_FromBoxes_Empty(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = BoundingBox3D.FromBoxes(())

		self.assertEqual("Parameter 'boxes' is empty.", str(context.exception))

	def test_Or(self) -> None:
		box1 = BoundingBox3D(0, 0, 0, 2, 2, 2)
		box2 = BoundingBox3D(1, -1, 1, 4, 1, 5)

		box = box1 | box2

		self.assertTupleEqual((0, -1, 0, 4, 2, 5), box.ToTuple())
		self.assertTupleEqual((0, 0, 0, 2, 2, 2), box1.ToTuple())
		self.assertTupleEqual((1, -1, 1, 4, 1, 5), box2.ToTuple())

	def test_Or_tuple(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = BoundingBox3D(0, 0, 0, 2, 2, 2) | (1, -1, 1, 4, 1, 5)

		self.assertEqual("Second operand is not supported by | operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'tuple'.", "Supported types for second operand: BoundingBox3D"],
			context.exception.__notes__
		)

	def test_InplaceOr(self) -> None:
		box1 = BoundingBox3D(0, 0, 0, 2, 2, 2)
		box2 = BoundingBox3D(1, -1, 1, 4, 1, 5)
		box =  box1

		box |= box2

		self.assertIs(box1, box)
		self.assertTupleEqual((0, -1, 0, 4, 2, 5), box1.ToTuple())
		self.assertTupleEqual((1, -1, 1, 4, 1, 5), box2.ToTuple())

	def test_InplaceOr_tuple(self) -> None:
		box = BoundingBox3D(0, 0, 0, 2, 2, 2)

		with self.assertRaises(TypeError) as context:
			box |= (1, -1, 1, 4, 1, 5)

		self.assertEqual("Second operand is not supported by |= operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'tuple'.", "Supported types for second operand: BoundingBox3D"],
			context.exception.__notes__
		)

	def test_Union(self) -> None:
		box1 = BoundingBox3D(0, 0, 0, 2, 2, 2)
		box2 = BoundingBox3D(1, -1, 1, 4, 1, 5)

		box = box1.Union(box2)

		self.assertTupleEqual((0, -1, 0, 4, 2, 5), box.ToTuple())
		self.assertTupleEqual((0, 0, 0, 2, 2, 2), box1.ToTuple())
		self.assertTupleEqual((1, -1, 1, 4, 1, 5), box2.ToTuple())

	def test_Union_None(self) -> None:
		box = BoundingBox3D(0, 0, 0, 2, 2, 2)

		with self.assertRaises(ValueError) as context:
			_ = box.Union(None)

		self.assertEqual("Parameter 'other' is None.", str(context.exception))

	def test_Union_tuple(self) -> None:
		box = BoundingBox3D(0, 0, 0, 2, 2, 2)

		with self.assertRaises(TypeError) as context:
			_ = box.Union((1, 1, 1, 3, 3, 3))

		self.assertEqual("Parameter 'other' is not of type 'BoundingBox3D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_HasOverlap(self) -> None:
		box = BoundingBox3D(0, 0, 0, 2, 2, 2)

		self.assertTrue(box.HasOverlap(BoundingBox3D(1, 1, 1, 3, 3, 3)))
		self.assertTrue(box.HasOverlap(BoundingBox3D(-1, -1, -1, 3, 3, 3)))
		self.assertFalse(box.HasOverlap(BoundingBox3D(3, 0, 0, 4, 2, 2)))
		self.assertFalse(box.HasOverlap(BoundingBox3D(0, -2, 0, 2, -1, 2)))
		self.assertFalse(box.HasOverlap(BoundingBox3D(0, 0, 3, 2, 2, 4)))

	def test_HasOverlap_Touching(self) -> None:
		box = BoundingBox3D(0, 0, 0, 2, 2, 2)

		self.assertFalse(box.HasOverlap(BoundingBox3D(2, 0, 0, 4, 2, 2)))
		self.assertFalse(box.HasOverlap(BoundingBox3D(0, -2, 0, 2, 0, 2)))
		self.assertFalse(box.HasOverlap(BoundingBox3D(0, 0, 2, 2, 2, 4)))
		self.assertFalse(box.HasOverlap(BoundingBox3D(0, 0, -2, 2, 2, 0)))
		self.assertFalse(box.HasOverlap(BoundingBox3D(2, 2, 2, 3, 3, 3)))

	def test_HasOverlap_None(self) -> None:
		box = BoundingBox3D(0, 0, 0, 2, 2, 2)

		with self.assertRaises(ValueError) as context:
			_ = box.HasOverlap(None)

		self.assertEqual("Parameter 'other' is None.", str(context.exception))

	def test_HasOverlap_tuple(self) -> None:
		box = BoundingBox3D(0, 0, 0, 2, 2, 2)

		with self.assertRaises(TypeError) as context:
			_ = box.HasOverlap((1, 1, 1, 3, 3, 3))

		self.assertEqual("Parameter 'other' is not of type 'BoundingBox3D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_ContainsPoint(self) -> None:
		box = BoundingBox3D(0, 0, 0, 2, 2, 2)

		self.assertTrue(box.ContainsPoint(Point3D(1, 1, 1)))
		self.assertTrue(box.ContainsPoint(Point3D(2, 0, 2)))
		self.assertFalse(box.ContainsPoint(Point3D(3, 1, 1)))
		self.assertFalse(box.ContainsPoint(Point3D(1, -0.5, 1)))
		self.assertFalse(box.ContainsPoint(Point3D(1, 1, 2.5)))

	def test_ContainsPoint_None(self) -> None:
		box = BoundingBox3D(0, 0, 0, 2, 2, 2)

		with self.assertRaises(ValueError) as context:
			_ = box.ContainsPoint(None)

		self.assertEqual("Parameter 'point' is None.", str(context.exception))

	def test_ContainsPoint_tuple(self) -> None:
		box = BoundingBox3D(0, 0, 0, 2, 2, 2)

		with self.assertRaises(TypeError) as context:
			_ = box.ContainsPoint((1, 1, 1))

		self.assertEqual("Parameter 'point' is not of type 'Point3D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_In(self) -> None:
		box = BoundingBox3D(0, 0, 0, 2, 2, 2)

		self.assertIn(Point3D(1, 1, 1), box)
		self.assertIn(Point3D(2, 0, 2), box)
		self.assertNotIn(Point3D(1, 1, 3), box)

	def test_In_tuple(self) -> None:
		box = BoundingBox3D(0, 0, 0, 2, 2, 2)

		with self.assertRaises(TypeError) as context:
			_ = (1, 1, 1) in box

		self.assertEqual("First operand is not supported by in operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'tuple'.", "Supported types for first operand: Point3D"],
			context.exception.__notes__
		)

	def test_In_None(self) -> None:
		box = BoundingBox3D(0, 0, 0, 2, 2, 2)

		with self.assertRaises(TypeError) as context:
			_ = None in box

		self.assertEqual("First operand is not supported by in operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'NoneType'.", "Supported types for first operand: Point3D"],
			context.exception.__notes__
		)

	def test_Equal(self) -> None:
		box = BoundingBox3D(1, 2, 3, 4, 6, 8)

		self.assertTrue(box == BoundingBox3D(1, 2, 3, 4, 6, 8))
		self.assertFalse(box == BoundingBox3D(1, 2, 3, 4, 6, 9))
		self.assertFalse(box != BoundingBox3D(1, 2, 3, 4, 6, 8))
		self.assertTrue(box != BoundingBox3D(1, 2, 0, 4, 6, 8))

	def test_Equal_tuple(self) -> None:
		box = BoundingBox3D(1, 2, 3, 4, 6, 8)

		with self.assertRaises(TypeError) as context:
			_ = box == (1, 2, 3, 4, 6, 8)

		self.assertEqual("Second operand is not supported by == operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'tuple'.", "Supported types for second operand: BoundingBox3D"],
			context.exception.__notes__
		)

	def test_Unequal_tuple(self) -> None:
		box = BoundingBox3D(1, 2, 3, 4, 6, 8)

		with self.assertRaises(TypeError) as context:
			_ = box != (1, 2, 3, 4, 6, 8)

		self.assertEqual("Second operand is not supported by != operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'tuple'.", "Supported types for second operand: BoundingBox3D"],
			context.exception.__notes__
		)

	def test_Plus_Offset(self) -> None:
		box = BoundingBox3D(1, 2, 3, 4, 6, 8)

		newBox = box + Offset3D(10, -2, 1)

		self.assertIs(BoundingBox3D, type(newBox))
		self.assertTupleEqual((11, 0, 4, 14, 4, 9), newBox.ToTuple())
		self.assertTupleEqual((1, 2, 3, 4, 6, 8), box.ToTuple())

	def test_Plus_tuple(self) -> None:
		box = BoundingBox3D(1, 2, 3, 4, 6, 8)

		with self.assertRaises(TypeError) as context:
			_ = box + (10, -2, 1)

		self.assertEqual("Second operand is not supported by + operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'tuple'.", "Supported types for second operand: BaseVector3D"],
			context.exception.__notes__
		)

	def test_Copy(self) -> None:
		box = BoundingBox3D(1, 2, 3, 4, 6, 8)

		for newBox in (box.Copy(), copy(box), deepcopy(box)):
			self.assertIs(BoundingBox3D, type(newBox))
			self.assertIsNot(box, newBox)
			self.assertEqual(box, newBox)

	def test_repr(self) -> None:
		box = BoundingBox3D(1, 2, 3, 4.5, 6, 8)

		self.assertEqual("BoundingBox3D(1, 2, 3, 4.5, 6, 8)", repr(box))

	def test_str(self) -> None:
		box = BoundingBox3D(1, 2, 3, 4.5, 6, 8)

		self.assertEqual("((1, 2, 3), (4.5, 6, 8))", str(box))

	def test_LineSegment(self) -> None:
		line = LineSegment3D(Point3D(4, 1, -2), Point3D(-1, 3, 5))

		box = line.BoundingBox

		self.assertTupleEqual((-1, 1, -2, 4, 3, 5), box.ToTuple())

	def test_LineSegment_ReadOnly(self) -> None:
		line = LineSegment3D(Point3D(4, 1, -2), Point3D(-1, 3, 5))

		with self.assertRaises(AttributeError):
			line.BoundingBox = BoundingBox3D(0, 0, 0, 1, 1, 1)


class Moving(Testcase):
	def test_LineSegment(self) -> None:
		start = Point3D(1, 2, 3)
		end =   Point3D(4, 6, 8)
		line =  LineSegment3D(start, end, copyPoints=False)

		line.Move(Offset3D(1, -1, 2))

		self.assertIs(start, line.Start)
		self.assertIs(end, line.End)
		self.assertTupleEqual(((2, 1, 5), (5, 5, 10)), line.ToTuple())

	def test_LineSegment_None(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(ValueError) as context:
			line.Move(None)

		self.assertEqual("Parameter 'offset' is None.", str(context.exception))
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_LineSegment_tuple(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(TypeError) as context:
			line.Move((1, 1, 1))

		self.assertEqual("Parameter 'offset' is not of type 'BaseVector3D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())


class Hierarchy(Testcase):
	def test_Base(self) -> None:
		with self.assertRaises(AbstractClassError):
			_ = Base3D()

	def test_Element3D(self) -> None:
		with self.assertRaises(AbstractClassError):
			_ = Element3D()

	def test_Point(self) -> None:
		self.assertIsInstance(Point3D(1, 2, 3), Base3D)
		self.assertNotIsInstance(Point3D(1, 2, 3), Element3D)

	def test_Origin(self) -> None:
		origin = Origin3D()

		self.assertIsInstance(origin, Base3D)
		self.assertIsNone(origin.Parent)
		self.assertIsNone(origin.Frame)

	def test_Segment(self) -> None:
		with self.assertRaises(AbstractClassError) as context:
			_ = Segment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		self.assertEqual("Class 'Segment3D' is abstract and needs to be derived.", str(context.exception))

	def test_LineSegment(self) -> None:
		self.assertIsInstance(LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8)), Segment3D)
		self.assertIsInstance(LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8)), Element3D)

	def test_Slots(self) -> None:
		"""The parent is a slot of the base-class only, value and key-value-pairs are slots of elements only."""
		self.assertTupleEqual(("_parent", ), Base3D.__slots__)
		self.assertTupleEqual(("_value", "_dict"), Element3D.__slots__)
		self.assertTupleEqual(("_x", "_y", "_z"), Point3D.__slots__)
		self.assertNotIn("_parent", Segment3D.__slots__)
		self.assertNotIn("_value", Segment3D.__slots__)


class Ownership(Testcase):
	def test_Point(self) -> None:
		point = Point3D(1, 2, 3)

		self.assertIsNone(point.Parent)
		self.assertIsNone(point.Frame)

	def test_Point_Parent(self) -> None:
		"""The parent parameter sets the owner, but the point isn't registered."""
		line =  LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		start = line.Start
		end =   line.End

		point = Point3D(7, 8, 9, parent=line)

		self.assertIs(line, point.Parent)
		self.assertIs(start, line.Start)
		self.assertIs(end, line.End)
		self.assertIs(line, start.Parent)

	def test_Point_ParentNone(self) -> None:
		point = Point3D(1, 2, 3, parent=None)

		self.assertIsNone(point.Parent)

	def test_Point_ParentInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Point3D(1, 2, 3, parent=1)

		self.assertEqual("Parameter 'parent' is not of type 'Element3D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Point_ParentPoint(self) -> None:
		"""A point can't own another point."""
		with self.assertRaises(TypeError) as context:
			_ = Point3D(1, 2, 3, parent=Point3D(4, 5, 6))

		self.assertEqual("Parameter 'parent' is not of type 'Element3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian3D.Point3D'."], context.exception.__notes__)

	def test_Point_ParentPositional(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(TypeError):
			_ = Point3D(1, 2, 3, line)

	def test_Point_Parent_Copy(self) -> None:
		line =  LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		point = Point3D(7, 8, 9, parent=line)

		self.assertIsNone(point.Copy().Parent)
		self.assertIsNone(copy(point).Parent)
		self.assertIsNone(deepcopy(point).Parent)

	def test_Point_Parent_ToOtherSegment(self) -> None:
		"""A point with a parent is owned, so another segment can't take it without copying."""
		line =  LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		point = Point3D(7, 8, 9, parent=line)

		with self.assertRaises(AlreadyOwnedError):
			_ = LineSegment3D(point, Point3D(9, 9, 9), copyPoints=False)

		other = LineSegment3D(point, Point3D(9, 9, 9))

		self.assertIs(other, other.Start.Parent)
		self.assertIsNot(point, other.Start)
		self.assertIs(line, point.Parent)

	def test_Point_Parent_ToParentSegment(self) -> None:
		"""The parent segment can replace its points with a point of which it is the owner."""
		line =     LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		start =    line.Start
		end =      line.End
		newStart = Point3D(7, 8, 9, parent=line)
		newEnd =   Point3D(9, 9, 9, parent=line)

		line.Start = newStart
		line.End =   newEnd

		self.assertIs(newStart, line.Start)
		self.assertIs(newEnd, line.End)
		self.assertIsNone(start.Parent)
		self.assertIsNone(end.Parent)

	def test_Point_ReadOnly(self) -> None:
		point = Point3D(1, 2, 3)

		with self.assertRaises(TypeError) as context:
			point.Parent = LineSegment3D(Point3D(0, 0, 0), Point3D(1, 1, 1))

		self.assertEqual("The parent of a 'pyTooling.Cartesian3D.Point3D' is read-only.", str(context.exception))
		self.assertListEqual(
			[
				"Got type 'pyTooling.Cartesian3D.LineSegment3D'.",
				"A segment takes ownership of a point, when it's given the point."
			],
			context.exception.__notes__
		)
		self.assertIsNone(point.Parent)

	def test_Point_Copy(self) -> None:
		"""A copy of an owned point has no owner."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		point = line.Start.Copy()

		self.assertIsNone(point.Parent)

	def test_LineSegment_Copy(self) -> None:
		"""A segment owns copies of the given points; the given points stay without owner."""
		start = Point3D(1, 2, 3)
		end =   Point3D(4, 6, 8)

		line = LineSegment3D(start, end)

		self.assertIsNone(line.Parent)
		self.assertIsNone(line.Frame)
		self.assertIs(line, line.Start.Parent)
		self.assertIs(line, line.End.Parent)
		self.assertIsNone(start.Parent)
		self.assertIsNone(end.Parent)

	def test_LineSegment_Reference(self) -> None:
		start = Point3D(1, 2, 3)
		end =   Point3D(4, 6, 8)

		line = LineSegment3D(start, end, copyPoints=False)

		self.assertIs(line, start.Parent)
		self.assertIs(line, end.Parent)

	def test_LineSegment_OwnedStart(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = LineSegment3D(line.Start, Point3D(7, 8, 9), copyPoints=False)

		self.assertEqual("Point is owned by another element already.", str(context.exception))
		self.assertListEqual(
			[
				"Got point (1, 2, 3) owned by LineSegment3D((1, 2, 3), (4, 6, 8)).",
				"Use 'copyPoints=True' to copy the point."
			],
			context.exception.__notes__
		)
		self.assertIsInstance(context.exception, AlreadyInHierarchyError)
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual("Parameter 'start' is owned by another element.", str(context.exception.__cause__))
		self.assertIs(line, line.Start.Parent)

	def test_LineSegment_OwnedEnd(self) -> None:
		line =  LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		start = Point3D(7, 8, 9)

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = LineSegment3D(start, line.End, copyPoints=False)

		self.assertEqual("Point is owned by another element already.", str(context.exception))
		self.assertEqual("Parameter 'end' is owned by another element.", str(context.exception.__cause__))
		self.assertIsNone(start.Parent)
		self.assertIs(line, line.End.Parent)

	def test_LineSegment_SamePoint(self) -> None:
		point = Point3D(1, 2, 3)

		with self.assertRaises(DuplicatePointError) as context:
			_ = LineSegment3D(point, point, copyPoints=False)

		self.assertIsInstance(context.exception, DuplicateElementError)
		self.assertEqual("Point is given twice.", str(context.exception))
		self.assertListEqual(
			["Got point (1, 2, 3).", "Use 'copyPoints=True' to copy the points."],
			context.exception.__notes__
		)
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual("Parameter 'end' is the same point as parameter 'start'.", str(context.exception.__cause__))
		self.assertIsNone(point.Parent)

	def test_LineSegment_EqualCoordinates(self) -> None:
		"""Two different point objects with equal coordinates aren't a duplicate."""
		start = Point3D(1, 2, 3)
		end =   Point3D(1, 2, 3)

		line = LineSegment3D(start, end, copyPoints=False)

		self.assertIs(start, line.Start)
		self.assertIs(end, line.End)
		self.assertEqual(0.0, line.Length)

	def test_LineSegment_SamePoint_Copy(self) -> None:
		point = Point3D(1, 2, 3)

		line = LineSegment3D(point, point)

		self.assertIsNot(line.Start, line.End)
		self.assertEqual(0.0, line.Length)

	def test_Segment_copyPointsPositional(self) -> None:
		with self.assertRaises(TypeError):
			_ = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8), False)

	def test_LineSegment_copyPointsPositional(self) -> None:
		with self.assertRaises(TypeError):
			_ = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8), False)

	def test_LineSegment_copyPointsNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8), copyPoints=None)

		self.assertEqual("Parameter 'copyPoints' is None.", str(context.exception))

	def test_LineSegment_copyPointsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8), copyPoints=0)

		self.assertEqual("Parameter 'copyPoints' is not of type 'bool'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_LineSegment_Start(self) -> None:
		"""An assigned start point is owned by the segment, the previous one is released."""
		line =     LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		previous = line.Start
		point =    Point3D(7, 8, 9)

		line.Start = point

		self.assertIs(line, point.Parent)
		self.assertIsNone(previous.Parent)

	def test_LineSegment_Start_Same(self) -> None:
		line =  LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		start = line.Start

		line.Start = start

		self.assertIs(start, line.Start)
		self.assertIs(line, start.Parent)

	def test_LineSegment_Start_Owned(self) -> None:
		line1 = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		line2 = LineSegment3D(Point3D(7, 8, 9), Point3D(9, 9, 9))
		start = line1.Start

		with self.assertRaises(AlreadyOwnedError) as context:
			line1.Start = line2.Start

		self.assertEqual("Point is owned by another element already.", str(context.exception))
		self.assertListEqual(
			["Got point (7, 8, 9) owned by LineSegment3D((7, 8, 9), (9, 9, 9))."],
			context.exception.__notes__
		)
		self.assertEqual("Parameter 'start' is owned by another element.", str(context.exception.__cause__))
		self.assertIs(start, line1.Start)
		self.assertIs(line2, line2.Start.Parent)

	def test_LineSegment_Start_End(self) -> None:
		"""The segment's own end point can't become its start point."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(DuplicatePointError) as context:
			line.Start = line.End

		self.assertEqual("Point is given twice.", str(context.exception))
		self.assertListEqual(["Got point (4, 6, 8)."], context.exception.__notes__)
		self.assertEqual("Parameter 'start' is the segment's end point.", str(context.exception.__cause__))

	def test_LineSegment_End(self) -> None:
		line =     LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		previous = line.End
		point =    Point3D(7, 8, 9)

		line.End = point

		self.assertIs(line, point.Parent)
		self.assertIsNone(previous.Parent)

	def test_LineSegment_End_Start(self) -> None:
		"""The segment's own start point can't become its end point."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(DuplicatePointError) as context:
			line.End = line.Start

		self.assertEqual("Point is given twice.", str(context.exception))
		self.assertListEqual(["Got point (1, 2, 3)."], context.exception.__notes__)
		self.assertEqual("Parameter 'end' is the segment's start point.", str(context.exception.__cause__))

	def test_LineSegment_End_Same(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		end =  line.End

		line.End = end

		self.assertIs(end, line.End)
		self.assertIs(line, end.Parent)

	def test_LineSegment_End_Owned(self) -> None:
		line1 = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		line2 = LineSegment3D(Point3D(7, 8, 9), Point3D(9, 9, 9))
		end =   line1.End

		with self.assertRaises(AlreadyOwnedError) as context:
			line1.End = line2.End

		self.assertEqual("Point is owned by another element already.", str(context.exception))
		self.assertListEqual(
			["Got point (9, 9, 9) owned by LineSegment3D((7, 8, 9), (9, 9, 9))."],
			context.exception.__notes__
		)
		self.assertEqual("Parameter 'end' is owned by another element.", str(context.exception.__cause__))
		self.assertIs(end, line1.End)


class Node(Base3D):
	"""A class with a parent, using the setter of :class:`Base3D`."""

	_PARENT_TYPE = (Point3D, )


class ParentSetter(Testcase):
	def test_Assign(self) -> None:
		point = Point3D(1, 2, 3)
		node =  Node()

		node.Parent = point

		self.assertIs(point, node.Parent)

	def test_AssignNone(self) -> None:
		node = Node(parent=Point3D(1, 2, 3))

		node.Parent = None

		self.assertIsNone(node.Parent)

	def test_AssignInt(self) -> None:
		node = Node()

		with self.assertRaises(TypeError) as context:
			node.Parent = 1

		self.assertEqual("Parameter 'parent' is not of type 'Point3D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertIsNone(node.Parent)


class ParentTypes(Testcase):
	def test_Point(self) -> None:
		self.assertTupleEqual((Element3D, ), Point3D._PARENT_TYPE)

	def test_Origin(self) -> None:
		self.assertTupleEqual((Element3D, ), Origin3D._PARENT_TYPE)

	def test_Segment(self) -> None:
		self.assertTupleEqual((Group3D, ), Segment3D._PARENT_TYPE)

	def test_LineSegment(self) -> None:
		self.assertTupleEqual((Group3D, ), LineSegment3D._PARENT_TYPE)

	def test_Group(self) -> None:
		self.assertTupleEqual((Group3D, ), Group3D._PARENT_TYPE)


class Frames(Testcase):
	def test_Point_Minus_Point(self) -> None:
		"""Points of two standalone segments have no frame, so they can be subtracted."""
		line1 = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		line2 = LineSegment3D(Point3D(7, 8, 9), Point3D(9, 9, 9))

		offset = line2.Start - line1.Start

		self.assertTupleEqual((6, 6, 6), offset.ToTuple())

	def test_LineSegment_AngleTo(self) -> None:
		line1 = LineSegment3D(Point3D(0, 0, 0), Point3D(1, 0, 0))
		line2 = LineSegment3D(Point3D(5, 5, 5), Point3D(5, 5, 7))

		self.assertTrue(isclose(pi / 2, line1.AngleTo(line2)))


class Aligning(Testcase):
	def test_MinX(self) -> None:
		reference = LineSegment3D(Point3D(0, 0, 0), Point3D(4, 2, 6))
		line =      LineSegment3D(Point3D(9, 9, 9), Point3D(11, 11, 11))

		line.AlignTo(reference, Alignment3D.MinX)

		self.assertEqual(BoundingBox3D(0, 9, 9, 2, 11, 11), line.BoundingBox)

	def test_CenterX(self) -> None:
		reference = LineSegment3D(Point3D(0, 0, 0), Point3D(4, 2, 6))
		line =      LineSegment3D(Point3D(9, 9, 9), Point3D(11, 11, 11))

		line.AlignTo(reference, Alignment3D.CenterX)

		self.assertEqual(BoundingBox3D(1, 9, 9, 3, 11, 11), line.BoundingBox)

	def test_MaxX(self) -> None:
		reference = LineSegment3D(Point3D(0, 0, 0), Point3D(4, 2, 6))
		line =      LineSegment3D(Point3D(9, 9, 9), Point3D(11, 11, 11))

		line.AlignTo(reference, Alignment3D.MaxX)

		self.assertEqual(BoundingBox3D(2, 9, 9, 4, 11, 11), line.BoundingBox)

	def test_MinY(self) -> None:
		reference = LineSegment3D(Point3D(0, 0, 0), Point3D(4, 2, 6))
		line =      LineSegment3D(Point3D(9, 9, 9), Point3D(11, 11, 11))

		line.AlignTo(reference, Alignment3D.MinY)

		self.assertEqual(BoundingBox3D(9, 0, 9, 11, 2, 11), line.BoundingBox)

	def test_CenterY(self) -> None:
		reference = LineSegment3D(Point3D(0, 0, 0), Point3D(4, 4, 6))
		line =      LineSegment3D(Point3D(9, 9, 9), Point3D(11, 11, 11))

		line.AlignTo(reference, Alignment3D.CenterY)

		self.assertEqual(BoundingBox3D(9, 1, 9, 11, 3, 11), line.BoundingBox)

	def test_MaxY(self) -> None:
		reference = LineSegment3D(Point3D(0, 0, 0), Point3D(4, 2, 6))
		line =      LineSegment3D(Point3D(9, 9, 9), Point3D(11, 11, 11))

		line.AlignTo(reference, Alignment3D.MaxY)

		self.assertEqual(BoundingBox3D(9, 0, 9, 11, 2, 11), line.BoundingBox)

	def test_MinZ(self) -> None:
		reference = LineSegment3D(Point3D(0, 0, 0), Point3D(4, 2, 6))
		line =      LineSegment3D(Point3D(9, 9, 9), Point3D(11, 11, 11))

		line.AlignTo(reference, Alignment3D.MinZ)

		self.assertEqual(BoundingBox3D(9, 9, 0, 11, 11, 2), line.BoundingBox)

	def test_CenterZ(self) -> None:
		reference = LineSegment3D(Point3D(0, 0, 0), Point3D(4, 2, 6))
		line =      LineSegment3D(Point3D(9, 9, 9), Point3D(11, 11, 11))

		line.AlignTo(reference, Alignment3D.CenterZ)

		self.assertEqual(BoundingBox3D(9, 9, 2, 11, 11, 4), line.BoundingBox)

	def test_MaxZ(self) -> None:
		reference = LineSegment3D(Point3D(0, 0, 0), Point3D(4, 2, 6))
		line =      LineSegment3D(Point3D(9, 9, 9), Point3D(11, 11, 11))

		line.AlignTo(reference, Alignment3D.MaxZ)

		self.assertEqual(BoundingBox3D(9, 9, 4, 11, 11, 6), line.BoundingBox)

	def test_OtherGroup(self) -> None:
		"""Elements of different groups are aligned by their absolute bounding boxes."""
		reference = LineSegment3D(Point3D(0, 0, 0), Point3D(4, 2, 6))
		line =      LineSegment3D(Point3D(0, 0, 0), Point3D(2, 2, 2))
		_ =         Group3D(Offset3D(10, 0, 0), (reference, ))
		_ =         Group3D(Offset3D(0, 50, 0), (line, ))

		line.AlignTo(reference, Alignment3D.MaxX)

		self.assertEqual(BoundingBox3D(12, 50, 0, 14, 52, 2), line.AbsoluteBoundingBox)
		self.assertEqual(BoundingBox3D(12, 0, 0, 14, 2, 2), line.BoundingBox)

	def test_Group(self) -> None:
		"""Aligning a group changes its offset."""
		reference = LineSegment3D(Point3D(0, 0, 0), Point3D(4, 2, 6))
		group =     Group3D(Offset3D(10, 10, 10), (LineSegment3D(Point3D(0, 0, 0), Point3D(2, 2, 2)), ))

		group.AlignTo(reference, Alignment3D.MaxZ)

		self.assertTupleEqual((10, 10, 4), group.Offset.ToTuple())

	def test_ReferenceNone(self) -> None:
		line = LineSegment3D(Point3D(9, 9, 9), Point3D(11, 11, 11))

		with self.assertRaises(ValueError) as context:
			line.AlignTo(None, Alignment3D.MinX)

		self.assertEqual("Parameter 'reference' is None.", str(context.exception))

	def test_ReferencePoint(self) -> None:
		line = LineSegment3D(Point3D(9, 9, 9), Point3D(11, 11, 11))

		with self.assertRaises(TypeError) as context:
			line.AlignTo(Point3D(0, 0, 0), Alignment3D.MinX)

		self.assertEqual("Parameter 'reference' is not of type 'Element3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian3D.Point3D'."], context.exception.__notes__)

	def test_AlignmentNone(self) -> None:
		line = LineSegment3D(Point3D(9, 9, 9), Point3D(11, 11, 11))

		with self.assertRaises(ValueError) as context:
			line.AlignTo(LineSegment3D(Point3D(0, 0, 0), Point3D(1, 1, 1)), None)

		self.assertEqual("Parameter 'alignment' is None.", str(context.exception))

	def test_AlignmentStr(self) -> None:
		line = LineSegment3D(Point3D(9, 9, 9), Point3D(11, 11, 11))

		with self.assertRaises(TypeError) as context:
			line.AlignTo(LineSegment3D(Point3D(0, 0, 0), Point3D(1, 1, 1)), "MinX")

		self.assertEqual("Parameter 'alignment' is not of type 'Alignment3D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual(((9, 9, 9), (11, 11, 11)), line.ToTuple())

	def test_Alignment2D(self) -> None:
		"""The 2D alignment isn't accepted."""
		line = LineSegment3D(Point3D(9, 9, 9), Point3D(11, 11, 11))

		with self.assertRaises(TypeError) as context:
			line.AlignTo(LineSegment3D(Point3D(0, 0, 0), Point3D(1, 1, 1)), Alignment2D.MinX)

		self.assertEqual("Parameter 'alignment' is not of type 'Alignment3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Alignment2D'."], context.exception.__notes__)


class Mirroring(Testcase):
	def test_MirrorX(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorX()

		self.assertTupleEqual(((4, 2, 3), (1, 6, 8)), line.ToTuple())

	def test_MirrorX_MinX(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorX(Alignment3D.MinX)

		self.assertTupleEqual(((1, 2, 3), (-2, 6, 8)), line.ToTuple())

	def test_MirrorX_MaxX(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorX(Alignment3D.MaxX)

		self.assertTupleEqual(((7, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorX_Offset(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorX(Alignment3D.MinX, 1)

		self.assertTupleEqual(((3, 2, 3), (0, 6, 8)), line.ToTuple())

	def test_MirrorX_FloatOffset(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorX(Alignment3D.MaxX, -0.5)

		self.assertTupleEqual(((6.0, 2, 3), (3.0, 6, 8)), line.ToTuple())

	def test_MirrorX_Int(self) -> None:
		"""A plane between two integer coordinates keeps integer coordinates."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(6, 6, 8))

		line.MirrorX(Alignment3D.CenterX)

		self.assertTupleEqual(((6, 2, 3), (1, 6, 8)), line.ToTuple())
		self.assertIs(int, type(line.Start.X))
		self.assertIs(int, type(line.End.X))

	def test_MirrorX_PlaneNone(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(ValueError) as context:
			line.MirrorX(None)

		self.assertEqual("Parameter 'plane' is None.", str(context.exception))
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorX_PlaneStr(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(TypeError) as context:
			line.MirrorX("MinX")

		self.assertEqual("Parameter 'plane' is not of type 'Alignment3D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorX_Plane2D(self) -> None:
		"""The 2D alignment isn't accepted."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(TypeError) as context:
			line.MirrorX(Alignment2D.MinX)

		self.assertEqual("Parameter 'plane' is not of type 'Alignment3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Alignment2D'."], context.exception.__notes__)
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorX_PlaneYZ(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		for plane in (
			Alignment3D.MinY,
			Alignment3D.CenterY,
			Alignment3D.MaxY,
			Alignment3D.MinZ,
			Alignment3D.CenterZ,
			Alignment3D.MaxZ
		):
			with self.subTest(plane=plane):
				with self.assertRaises(ValueError) as context:
					line.MirrorX(plane)

				self.assertEqual(
					"Parameter 'plane' is not Alignment3D.MinX, Alignment3D.CenterX or Alignment3D.MaxX.",
					str(context.exception)
				)
				self.assertListEqual([f"Got value 'Alignment3D.{plane.name}'."], context.exception.__notes__)

		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorX_OffsetNone(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(ValueError) as context:
			line.MirrorX(Alignment3D.MinX, None)

		self.assertEqual("Parameter 'offset' is None.", str(context.exception))
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorX_OffsetStr(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(TypeError) as context:
			line.MirrorX(Alignment3D.MinX, "1")

		self.assertEqual("Parameter 'offset' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorY(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorY()

		self.assertTupleEqual(((1, 6, 3), (4, 2, 8)), line.ToTuple())

	def test_MirrorY_MinY(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorY(Alignment3D.MinY)

		self.assertTupleEqual(((1, 2, 3), (4, -2, 8)), line.ToTuple())

	def test_MirrorY_MaxY(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorY(Alignment3D.MaxY)

		self.assertTupleEqual(((1, 10, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorY_Offset(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorY(Alignment3D.MinY, 1)

		self.assertTupleEqual(((1, 4, 3), (4, 0, 8)), line.ToTuple())

	def test_MirrorY_FloatOffset(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorY(Alignment3D.MaxY, -0.5)

		self.assertTupleEqual(((1, 9.0, 3), (4, 5.0, 8)), line.ToTuple())

	def test_MirrorY_Int(self) -> None:
		"""A plane between two integer coordinates keeps integer coordinates."""
		line = LineSegment3D(Point3D(1, 1, 3), Point3D(4, 6, 8))

		line.MirrorY(Alignment3D.CenterY)

		self.assertTupleEqual(((1, 6, 3), (4, 1, 8)), line.ToTuple())
		self.assertIs(int, type(line.Start.Y))
		self.assertIs(int, type(line.End.Y))

	def test_MirrorY_PlaneNone(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(ValueError) as context:
			line.MirrorY(None)

		self.assertEqual("Parameter 'plane' is None.", str(context.exception))
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorY_PlaneStr(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(TypeError) as context:
			line.MirrorY("MinY")

		self.assertEqual("Parameter 'plane' is not of type 'Alignment3D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorY_Plane2D(self) -> None:
		"""The 2D alignment isn't accepted."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(TypeError) as context:
			line.MirrorY(Alignment2D.MinY)

		self.assertEqual("Parameter 'plane' is not of type 'Alignment3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Alignment2D'."], context.exception.__notes__)
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorY_PlaneXZ(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		for plane in (
			Alignment3D.MinX,
			Alignment3D.CenterX,
			Alignment3D.MaxX,
			Alignment3D.MinZ,
			Alignment3D.CenterZ,
			Alignment3D.MaxZ
		):
			with self.subTest(plane=plane):
				with self.assertRaises(ValueError) as context:
					line.MirrorY(plane)

				self.assertEqual(
					"Parameter 'plane' is not Alignment3D.MinY, Alignment3D.CenterY or Alignment3D.MaxY.",
					str(context.exception)
				)
				self.assertListEqual([f"Got value 'Alignment3D.{plane.name}'."], context.exception.__notes__)

		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorY_OffsetNone(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(ValueError) as context:
			line.MirrorY(Alignment3D.MinY, None)

		self.assertEqual("Parameter 'offset' is None.", str(context.exception))
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorY_OffsetStr(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(TypeError) as context:
			line.MirrorY(Alignment3D.MinY, "1")

		self.assertEqual("Parameter 'offset' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorZ(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorZ()

		self.assertTupleEqual(((1, 2, 8), (4, 6, 3)), line.ToTuple())

	def test_MirrorZ_MinZ(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorZ(Alignment3D.MinZ)

		self.assertTupleEqual(((1, 2, 3), (4, 6, -2)), line.ToTuple())

	def test_MirrorZ_MaxZ(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorZ(Alignment3D.MaxZ)

		self.assertTupleEqual(((1, 2, 13), (4, 6, 8)), line.ToTuple())

	def test_MirrorZ_Offset(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorZ(Alignment3D.MinZ, 1)

		self.assertTupleEqual(((1, 2, 5), (4, 6, 0)), line.ToTuple())

	def test_MirrorZ_FloatOffset(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorZ(Alignment3D.MaxZ, -0.5)

		self.assertTupleEqual(((1, 2, 12.0), (4, 6, 7.0)), line.ToTuple())

	def test_MirrorZ_Int(self) -> None:
		"""A plane between two integer coordinates keeps integer coordinates."""
		line = LineSegment3D(Point3D(1, 2, 1), Point3D(4, 6, 6))

		line.MirrorZ(Alignment3D.CenterZ)

		self.assertTupleEqual(((1, 2, 6), (4, 6, 1)), line.ToTuple())
		self.assertIs(int, type(line.Start.Z))
		self.assertIs(int, type(line.End.Z))

	def test_MirrorZ_PlaneNone(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(ValueError) as context:
			line.MirrorZ(None)

		self.assertEqual("Parameter 'plane' is None.", str(context.exception))
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorZ_PlaneStr(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(TypeError) as context:
			line.MirrorZ("MinZ")

		self.assertEqual("Parameter 'plane' is not of type 'Alignment3D'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorZ_Plane2D(self) -> None:
		"""The 2D alignment isn't accepted."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(TypeError) as context:
			line.MirrorZ(Alignment2D.MinX)

		self.assertEqual("Parameter 'plane' is not of type 'Alignment3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Alignment2D'."], context.exception.__notes__)
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorZ_PlaneXY(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		for plane in (
			Alignment3D.MinX,
			Alignment3D.CenterX,
			Alignment3D.MaxX,
			Alignment3D.MinY,
			Alignment3D.CenterY,
			Alignment3D.MaxY
		):
			with self.subTest(plane=plane):
				with self.assertRaises(ValueError) as context:
					line.MirrorZ(plane)

				self.assertEqual(
					"Parameter 'plane' is not Alignment3D.MinZ, Alignment3D.CenterZ or Alignment3D.MaxZ.",
					str(context.exception)
				)
				self.assertListEqual([f"Got value 'Alignment3D.{plane.name}'."], context.exception.__notes__)

		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorZ_OffsetNone(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(ValueError) as context:
			line.MirrorZ(Alignment3D.MinZ, None)

		self.assertEqual("Parameter 'offset' is None.", str(context.exception))
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorZ_OffsetStr(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(TypeError) as context:
			line.MirrorZ(Alignment3D.MinZ, "1")

		self.assertEqual("Parameter 'offset' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())


class Planes(Testcase):
	def test_Plane3D(self) -> None:
		plane = Plane3D(Offset3D(0, 0.6, 0.8), 2.0)

		self.assertEqual(Offset3D(0, 0.6, 0.8), plane.Normal)
		self.assertEqual(2.0, plane.Distance)

	def test_Normalize(self) -> None:
		"""A normal of another length is normalized, and the distance is divided by its length."""
		plane = Plane3D(Offset3D(2, 3, 6), 14)

		self.assertIsInstance(plane.Normal.XOffset, float)
		self.assertEqual(Offset3D(2 / 7, 3 / 7, 6 / 7), plane.Normal)
		self.assertEqual(2.0, plane.Distance)

	def test_Normalize_Copy(self) -> None:
		"""The plane stores its own normal, the given one is unchanged."""
		normal = Offset3D(2, 3, 6)

		plane = Plane3D(normal, 14)

		self.assertIsNot(normal, plane.Normal)
		self.assertEqual(Offset3D(2, 3, 6), normal)

	def test_UnitNormal_Int(self) -> None:
		"""A normal of length 1 keeps its values, so integers stay integers."""
		plane = Plane3D(Offset3D(0, 0, 1), 5)

		self.assertIs(int, type(plane.Normal.ZOffset))
		self.assertIs(int, type(plane.Distance))

	def test_SignRule(self) -> None:
		"""The first non-zero component of the normal is positive: normal and distance are negated otherwise."""
		plane = Plane3D(Offset3D(-2, 3, 6), 14)

		self.assertEqual(Offset3D(2 / 7, -3 / 7, -6 / 7), plane.Normal)
		self.assertEqual(-2.0, plane.Distance)

	def test_SignRule_SecondComponent(self) -> None:
		plane = Plane3D(Offset3D(0, -3, 4), 10)

		self.assertEqual(Offset3D(0, 0.6, -0.8), plane.Normal)
		self.assertEqual(-2.0, plane.Distance)

	def test_SignRule_ThirdComponent(self) -> None:
		plane = Plane3D(Offset3D(0, 0, -2), 4)

		self.assertEqual(Offset3D(0, 0, 1), plane.Normal)
		self.assertEqual(-2.0, plane.Distance)

	def test_SignRule_NoNegativeZero(self) -> None:
		plane = Plane3D(Offset3D(-1.0, 0.0, 0.0), 0.0)

		self.assertEqual("Plane3D((1.0, 0.0, 0.0), 0.0)", repr(plane))

	def test_NormalNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			Plane3D(None, 1)

		self.assertEqual("Parameter 'normal' is None.", str(context.exception))

	def test_NormalOffset2D(self) -> None:
		with self.assertRaises(TypeError) as context:
			Plane3D(Offset2D(1, 0), 1)

		self.assertEqual("Parameter 'normal' is not of type 'BaseVector3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Offset2D'."], context.exception.__notes__)

	def test_NormalZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			Plane3D(Offset3D(0, 0, 0), 1)

		self.assertEqual("Parameter 'normal' is a zero vector.", str(context.exception))
		self.assertListEqual(["Got vector (0, 0, 0).", "A plane needs a normal direction."], context.exception.__notes__)

	def test_DistanceNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			Plane3D(Offset3D(1, 0, 0), None)

		self.assertEqual("Parameter 'distance' is None.", str(context.exception))

	def test_DistanceStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			Plane3D(Offset3D(1, 0, 0), "1")

		self.assertEqual("Parameter 'distance' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Immutable(self) -> None:
		plane = Plane3D(Offset3D(2, 3, 6), 14)

		with self.assertRaises(AttributeError):
			plane.Normal = Offset3D(1, 0, 0)

		with self.assertRaises(AttributeError):
			plane.Distance = 1

	def test_Derived(self) -> None:
		self.assertIsInstance(YZPlane3D(5), Plane3D)
		self.assertIsInstance(XZPlane3D(5), Plane3D)
		self.assertIsInstance(XYPlane3D(5), Plane3D)

	def test_FromPoints(self) -> None:
		plane = Plane3D.FromPoints(Point3D(7, 0, 0), Point3D(0, 7, -2), Point3D(1, 4, 0))

		self.assertIs(Plane3D, type(plane))
		self.assertTrue(isclose(0.0, plane.SignedDistance(Point3D(7, 0, 0)), abs_tol=1e-12))
		self.assertTrue(isclose(0.0, plane.SignedDistance(Point3D(0, 7, -2)), abs_tol=1e-12))
		self.assertTrue(isclose(0.0, plane.SignedDistance(Point3D(1, 4, 0)), abs_tol=1e-12))
		self.assertTrue(isclose(1.0, plane.Normal.Length))

	def test_FromPoints_Exact(self) -> None:
		"""Points spanning a plane parallel to a coordinate plane give a unit normal, which keeps integers."""
		plane = Plane3D.FromPoints(Point3D(5, 0, 0), Point3D(5, 1, 0), Point3D(5, 0, 1))

		self.assertEqual("Plane3D((1, 0, 0), 5)", repr(plane))
		self.assertEqual(YZPlane3D(5), plane)

	def test_FromPoints_Group(self) -> None:
		"""The points are taken in absolute coordinates."""
		line = LineSegment3D(Point3D(0, 0, 0), Point3D(1, 0, 0))
		Group3D(Offset3D(0, 0, 4), (line, ))

		plane = Plane3D.FromPoints(line.Start, line.End, Point3D(0, 1, 4))

		self.assertEqual(XYPlane3D(4), plane)

	def test_FromPoints_Derived(self) -> None:
		"""A derived class creates a plane of its own class."""
		plane = YZPlane3D.FromPoints(Point3D(5, 0, 0), Point3D(5, 1, 0), Point3D(5, 0, 1))

		self.assertIs(YZPlane3D, type(plane))
		self.assertIs(int, type(plane.X))
		self.assertEqual(Plane3D.FromPoints(Point3D(5, 0, 0), Point3D(5, 1, 0), Point3D(5, 0, 1)), plane)

	def test_FromPoints_FirstNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			Plane3D.FromPoints(None, Point3D(1, 0, 0), Point3D(0, 1, 0))

		self.assertEqual("Parameter 'first' is None.", str(context.exception))

	def test_FromPoints_ThirdPoint2D(self) -> None:
		with self.assertRaises(TypeError) as context:
			Plane3D.FromPoints(Point3D(0, 0, 0), Point3D(1, 0, 0), Point2D(0, 1))

		self.assertEqual("Parameter 'third' is not of type 'Point3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Point2D'."], context.exception.__notes__)

	def test_FromPoints_OneLine(self) -> None:
		with self.assertRaises(ValueError) as context:
			Plane3D.FromPoints(Point3D(0, 0, 0), Point3D(1, 2, 3), Point3D(2, 4, 6))

		self.assertEqual("Parameters 'first', 'second' and 'third' are on one line.", str(context.exception))
		self.assertListEqual(
			["Got points (0, 0, 0), (1, 2, 3) and (2, 4, 6).", "Three points on one line don't define a plane."],
			context.exception.__notes__
		)

	def test_FromPointAndSpanningVectors(self) -> None:
		plane = Plane3D.FromPointAndSpanningVectors(Point3D(1, 2, 3), Offset3D(1, 0, 0), Offset3D(0, 2, 0))

		self.assertIs(Plane3D, type(plane))
		self.assertEqual(XYPlane3D(3), plane)

	def test_FromPointAndSpanningVectors_Points(self) -> None:
		"""The plane through a point and two spanning vectors is the plane through three points."""
		plane = Plane3D.FromPointAndSpanningVectors(Point3D(7, 0, 0), Offset3D(-7, 7, -2), Offset3D(-6, 4, 0))

		self.assertEqual(Plane3D.FromPoints(Point3D(7, 0, 0), Point3D(0, 7, -2), Point3D(1, 4, 0)), plane)

	def test_FromPointAndSpanningVectors_PointNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			Plane3D.FromPointAndSpanningVectors(None, Offset3D(1, 0, 0), Offset3D(0, 1, 0))

		self.assertEqual("Parameter 'point' is None.", str(context.exception))

	def test_FromPointAndSpanningVectors_PointOffset(self) -> None:
		with self.assertRaises(TypeError) as context:
			Plane3D.FromPointAndSpanningVectors(Offset3D(1, 2, 3), Offset3D(1, 0, 0), Offset3D(0, 1, 0))

		self.assertEqual("Parameter 'point' is not of type 'Point3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian3D.Offset3D'."], context.exception.__notes__)

	def test_FromPointAndSpanningVectors_FirstNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			Plane3D.FromPointAndSpanningVectors(Point3D(1, 2, 3), None, Offset3D(0, 1, 0))

		self.assertEqual("Parameter 'firstSpanningVector' is None.", str(context.exception))

	def test_FromPointAndSpanningVectors_SecondTuple(self) -> None:
		with self.assertRaises(TypeError) as context:
			Plane3D.FromPointAndSpanningVectors(Point3D(1, 2, 3), Offset3D(1, 0, 0), (0, 1, 0))

		self.assertEqual("Parameter 'secondSpanningVector' is not of type 'BaseVector3D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_FromPointAndSpanningVectors_Parallel(self) -> None:
		with self.assertRaises(ValueError) as context:
			Plane3D.FromPointAndSpanningVectors(Point3D(1, 2, 3), Offset3D(1, 2, 3), Offset3D(-2, -4, -6))

		self.assertEqual(
			"Parameters 'firstSpanningVector' and 'secondSpanningVector' are parallel.",
			str(context.exception)
		)
		self.assertListEqual(
			["Got vectors (1, 2, 3) and (-2, -4, -6).", "Two parallel vectors don't span a plane."],
			context.exception.__notes__
		)

	def test_FromPointAndSpanningVectors_Zero(self) -> None:
		with self.assertRaises(ValueError) as context:
			Plane3D.FromPointAndSpanningVectors(Point3D(1, 2, 3), Offset3D(0, 0, 0), Offset3D(0, 1, 0))

		self.assertEqual(
			"Parameters 'firstSpanningVector' and 'secondSpanningVector' are parallel.",
			str(context.exception)
		)

	def test_FromPointAndNormal(self) -> None:
		plane = Plane3D.FromPointAndNormal(Point3D(2, 3, 6), Offset3D(-2, -3, -6))

		self.assertIs(Plane3D, type(plane))
		self.assertEqual(Offset3D(2 / 7, 3 / 7, 6 / 7), plane.Normal)
		self.assertEqual(7.0, plane.Distance)

	def test_FromPointAndNormal_PointNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			Plane3D.FromPointAndNormal(None, Offset3D(1, 0, 0))

		self.assertEqual("Parameter 'point' is None.", str(context.exception))

	def test_FromPointAndNormal_PointTuple(self) -> None:
		with self.assertRaises(TypeError) as context:
			Plane3D.FromPointAndNormal((1, 2, 3), Offset3D(1, 0, 0))

		self.assertEqual("Parameter 'point' is not of type 'Point3D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_FromPointAndNormal_NormalNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			Plane3D.FromPointAndNormal(Point3D(1, 2, 3), None)

		self.assertEqual("Parameter 'normal' is None.", str(context.exception))

	def test_FromPointAndNormal_NormalPoint(self) -> None:
		with self.assertRaises(TypeError) as context:
			Plane3D.FromPointAndNormal(Point3D(1, 2, 3), Point3D(1, 0, 0))

		self.assertEqual("Parameter 'normal' is not of type 'BaseVector3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian3D.Point3D'."], context.exception.__notes__)

	def test_FromPointAndNormal_NormalZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			Plane3D.FromPointAndNormal(Point3D(1, 2, 3), Offset3D(0, 0, 0))

		self.assertEqual("Parameter 'normal' is a zero vector.", str(context.exception))
		self.assertListEqual(["Got vector (0, 0, 0).", "A plane needs a normal direction."], context.exception.__notes__)

	def test_SignedDistance(self) -> None:
		plane = Plane3D(Offset3D(2, 3, 6), 14)

		self.assertTrue(isclose(-2.0, plane.SignedDistance(Point3D(0, 0, 0))))
		self.assertTrue(isclose(5.0, plane.SignedDistance(Point3D(2, 3, 6))))

	def test_SignedDistance_Int(self) -> None:
		distance = XZPlane3D(5).SignedDistance(Point3D(2, 7, 1))

		self.assertIs(int, type(distance))
		self.assertEqual(2, distance)

	def test_SignedDistance_Group(self) -> None:
		"""The point is taken in absolute coordinates."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 5, 6))
		Group3D(Offset3D(10, 20, 30), (line, ))

		self.assertEqual(28, XYPlane3D(5).SignedDistance(line.Start))

	def test_SignedDistance_PointNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			XYPlane3D(5).SignedDistance(None)

		self.assertEqual("Parameter 'point' is None.", str(context.exception))

	def test_SignedDistance_PointTuple(self) -> None:
		with self.assertRaises(TypeError) as context:
			XYPlane3D(5).SignedDistance((1, 2, 3))

		self.assertEqual("Parameter 'point' is not of type 'Point3D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_Project(self) -> None:
		plane = Plane3D(Offset3D(2, 3, 6), 14)
		point = Point3D(2, 3, 6)

		projection = plane.Project(point)

		self.assertIsNot(point, projection)
		self.assertIsNone(projection.Parent)
		self.assertTrue(isclose(4 / 7, projection.X))
		self.assertTrue(isclose(6 / 7, projection.Y))
		self.assertTrue(isclose(12 / 7, projection.Z))
		self.assertTrue(isclose(0.0, plane.SignedDistance(projection), abs_tol=1e-12))

	def test_Project_Group(self) -> None:
		"""The point is taken in absolute coordinates, the projection is in absolute coordinates."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 5, 6))
		Group3D(Offset3D(10, 20, 30), (line, ))

		self.assertTupleEqual((11, 0, 33), XZPlane3D(0).Project(line.Start).ToTuple())

	def test_Project_PointNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			XYPlane3D(5).Project(None)

		self.assertEqual("Parameter 'point' is None.", str(context.exception))

	def test_Project_PointOffset(self) -> None:
		with self.assertRaises(TypeError) as context:
			XYPlane3D(5).Project(Offset3D(1, 2, 3))

		self.assertEqual("Parameter 'point' is not of type 'Point3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian3D.Offset3D'."], context.exception.__notes__)

	def test_Intersection(self) -> None:
		plane = Plane3D(Offset3D(1, 1, 1), 6)
		ray =   Ray3D(Point3D(0, 0, 0), Offset3D(1, 2, 3))

		self.assertTrue(plane.Intersects(ray))
		intersection = plane.Intersection(ray)
		self.assertIsNone(intersection.Parent)
		self.assertTrue(isclose(1.0, intersection.X))
		self.assertTrue(isclose(2.0, intersection.Y))
		self.assertTrue(isclose(3.0, intersection.Z))

	def test_Intersection_Int(self) -> None:
		plane = XYPlane3D(4)
		ray =   Ray3D(Point3D(0, 1, 0), Offset3D(2, 1, 2))

		self.assertTrue(plane.Intersects(ray))
		self.assertTupleEqual((4.0, 3.0, 4.0), plane.Intersection(ray).ToTuple())

	def test_Intersection_StartOnPlane(self) -> None:
		plane = XYPlane3D(4)
		ray =   Ray3D(Point3D(1, 2, 4), Offset3D(-2, 1, -1))

		self.assertTrue(plane.Intersects(ray))
		intersection = plane.Intersection(ray)
		self.assertIsNot(ray.Start, intersection)
		self.assertTupleEqual((1, 2, 4), intersection.ToTuple())

	def test_Intersection_WithinPlane(self) -> None:
		"""A ray running within the plane hits it at its start point."""
		plane = XYPlane3D(4)
		ray =   Ray3D(Point3D(1, 2, 4), Offset3D(-2, 1, 0))

		self.assertTrue(plane.Intersects(ray))
		self.assertTupleEqual((1, 2, 4), plane.Intersection(ray).ToTuple())

	def test_Intersection_Parallel(self) -> None:
		plane = XYPlane3D(4)
		ray =   Ray3D(Point3D(1, 2, 3), Offset3D(-2, 1, 0))

		self.assertFalse(plane.Intersects(ray))
		with self.assertRaises(ValueError) as context:
			plane.Intersection(ray)

		self.assertEqual("Parameter 'ray' is parallel to the plane.", str(context.exception))
		self.assertListEqual(
			["Got ray Ray3D((1, 2, 3), (-2, 1, 0)) and plane XYPlane3D(4).", "Check with 'Intersects' first."],
			context.exception.__notes__
		)

	def test_Intersection_Behind(self) -> None:
		plane = YZPlane3D(4)
		ray =   Ray3D(Point3D(0, 0, 0), Offset3D(-1, 1, 1))

		self.assertFalse(plane.Intersects(ray))
		with self.assertRaises(ValueError) as context:
			plane.Intersection(ray)

		self.assertEqual("Parameter 'ray' points away from the plane.", str(context.exception))
		self.assertListEqual(
			["Got ray Ray3D((0, 0, 0), (-1, 1, 1)) and plane YZPlane3D(4).", "Check with 'Intersects' first."],
			context.exception.__notes__
		)

	def test_Intersects_RayNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			XYPlane3D(5).Intersects(None)

		self.assertEqual("Parameter 'ray' is None.", str(context.exception))

	def test_Intersects_Ray2D(self) -> None:
		with self.assertRaises(TypeError) as context:
			XYPlane3D(5).Intersects(Ray2D(Point2D(0, 0), Offset2D(1, 0)))

		self.assertEqual("Parameter 'ray' is not of type 'Ray3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Ray2D'."], context.exception.__notes__)

	def test_Intersection_RayNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			XYPlane3D(5).Intersection(None)

		self.assertEqual("Parameter 'ray' is None.", str(context.exception))

	def test_Intersection_Ray2D(self) -> None:
		with self.assertRaises(TypeError) as context:
			XYPlane3D(5).Intersection(Ray2D(Point2D(0, 0), Offset2D(1, 0)))

		self.assertEqual("Parameter 'ray' is not of type 'Ray3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Ray2D'."], context.exception.__notes__)

	def test_Equal(self) -> None:
		"""Equality is geometric: planes created by different classes and constructors are equal."""
		self.assertTrue(YZPlane3D(5) == Plane3D(Offset3D(1, 0, 0), 5))
		self.assertTrue(YZPlane3D(5) == Plane3D(Offset3D(-2, 0, 0), -10))
		self.assertTrue(XZPlane3D(5) == Plane3D.FromPointAndNormal(Point3D(1, 5, 2), Offset3D(0, 3, 0)))
		self.assertTrue(Plane3D(Offset3D(2, 3, 6), 14) == Plane3D(Offset3D(-4, -6, -12), -28))
		self.assertFalse(Plane3D(Offset3D(2, 3, 6), 14) == Plane3D(Offset3D(2, 3, 6), -14))

	def test_Unequal(self) -> None:
		self.assertTrue(Plane3D(Offset3D(2, 3, 6), 14) != Plane3D(Offset3D(2, 3, 6), -14))
		self.assertTrue(Plane3D(Offset3D(2, 3, 6), 14) != Plane3D(Offset3D(6, 3, 2), 14))
		self.assertFalse(XYPlane3D(5) != Plane3D(Offset3D(0, 0, 2), 10))

	def test_EqualRay(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = XYPlane3D(5) == Ray3D(Point3D(1, 2, 3), Offset3D(3, 4, 5))

		self.assertEqual("Second operand is not supported by == operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'pyTooling.Cartesian3D.Ray3D'.", "Supported types for second operand: Plane3D"],
			context.exception.__notes__
		)

	def test_UnequalNone(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Plane3D(Offset3D(2, 3, 6), 14) != None

		self.assertEqual("Second operand is not supported by != operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'NoneType'.", "Supported types for second operand: Plane3D"],
			context.exception.__notes__
		)

	def test_Hash(self) -> None:
		"""Equal planes hash alike, also across the hierarchy and for 1 and 1.0."""
		planes = {
			YZPlane3D(5),
			Plane3D(Offset3D(1, 0, 0), 5),
			Plane3D.FromPoints(Point3D(5, 0, 0), Point3D(5, 1, 0), Point3D(5, 0, 1)),
			Plane3D(Offset3D(3.0, 0.0, 0.0), 15.0),
			YZPlane3D(5.0),
			XZPlane3D(5)
		}

		self.assertEqual(2, len(planes))

	def test_repr(self) -> None:
		self.assertEqual("Plane3D((0.0, 0.6, 0.8), 2.0)", repr(Plane3D(Offset3D(0, 3, 4), 10)))

	def test_str(self) -> None:
		self.assertEqual("0.0 * x + 0.6 * y + 0.8 * z = 2.0", str(Plane3D(Offset3D(0, 3, 4), 10)))

	def test_str_Negative(self) -> None:
		self.assertEqual("0.6 * x - 0.8 * y + 0.0 * z = -2.0", str(Plane3D(Offset3D(-3, 4, 0), 10)))


class YZPlanes(Testcase):
	def test_YZPlane3D(self) -> None:
		plane = YZPlane3D(5)

		self.assertEqual(5, plane.X)

	def test_YZPlane3D_Float(self) -> None:
		plane = YZPlane3D(-2.5)

		self.assertEqual(-2.5, plane.X)

	def test_XNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			YZPlane3D(None)

		self.assertEqual("Parameter 'x' is None.", str(context.exception))

	def test_XStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			YZPlane3D("5")

		self.assertEqual("Parameter 'x' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Equal(self) -> None:
		self.assertTrue(YZPlane3D(5) == YZPlane3D(5.0))
		self.assertFalse(YZPlane3D(5) == YZPlane3D(6))
		self.assertFalse(YZPlane3D(5) == XZPlane3D(5))
		self.assertFalse(YZPlane3D(5) == XYPlane3D(5))

	def test_Unequal(self) -> None:
		self.assertTrue(YZPlane3D(5) != YZPlane3D(6))
		self.assertTrue(YZPlane3D(5) != XZPlane3D(5))
		self.assertTrue(YZPlane3D(5) != XYPlane3D(5))
		self.assertFalse(YZPlane3D(5) != YZPlane3D(5))

	def test_repr(self) -> None:
		self.assertEqual("YZPlane3D(5)", repr(YZPlane3D(5)))

	def test_str(self) -> None:
		self.assertEqual("x = -2.5", str(YZPlane3D(-2.5)))

	def test_FromElement_MinX(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		self.assertEqual(YZPlane3D(1), YZPlane3D.FromElement(line, Alignment3D.MinX))

	def test_FromElement_CenterX(self) -> None:
		"""The coordinate of a center is a float, as the center of a bounding box."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		center = YZPlane3D.FromElement(line, Alignment3D.CenterX)

		self.assertEqual(YZPlane3D(2.5), center)
		self.assertIs(float, type(center.X))

	def test_FromElement_MaxX(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		self.assertEqual(YZPlane3D(4), YZPlane3D.FromElement(line, Alignment3D.MaxX))

	def test_FromElement_Group(self) -> None:
		"""The plane runs through the absolute bounding box of an element inside a group."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		_ =    Group3D(Offset3D(10, 20, 30), (line, ))

		self.assertEqual(YZPlane3D(14), YZPlane3D.FromElement(line, Alignment3D.MaxX))

	def test_FromElement_AlignmentMinY(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(ValueError) as context:
			YZPlane3D.FromElement(line, Alignment3D.MinY)

		self.assertEqual(
			"Parameter 'alignment' is not Alignment3D.MinX, Alignment3D.CenterX or Alignment3D.MaxX.",
			str(context.exception)
		)
		self.assertListEqual(
			[
				"Got value 'Alignment3D.MinY'.",
				"Use 'XZPlane3D.FromElement' or 'XYPlane3D.FromElement' for the other alignments."
			],
			context.exception.__notes__
		)

	def test_Immutable(self) -> None:
		plane = YZPlane3D(5)

		with self.assertRaises(AttributeError):
			plane.X = 6

		self.assertEqual(YZPlane3D(5), plane)

	def test_EqualLine(self) -> None:
		"""A 2D line isn't a 3D plane."""
		with self.assertRaises(TypeError) as context:
			_ = YZPlane3D(5) == VerticalLine2D(5)

		self.assertEqual("Second operand is not supported by == operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'pyTooling.Cartesian2D.VerticalLine2D'.", "Supported types for second operand: Plane3D"],
			context.exception.__notes__
		)

	def test_UnequalNone(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = YZPlane3D(5) != None

		self.assertEqual("Second operand is not supported by != operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'NoneType'.", "Supported types for second operand: Plane3D"],
			context.exception.__notes__
		)

	def test_Hash(self) -> None:
		planes = {YZPlane3D(5), YZPlane3D(5.0), YZPlane3D(6)}

		self.assertEqual(2, len(planes))

	def test_FromElement_ElementNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			YZPlane3D.FromElement(None, Alignment3D.MinX)

		self.assertEqual("Parameter 'element' is None.", str(context.exception))

	def test_FromElement_ElementPoint(self) -> None:
		with self.assertRaises(TypeError) as context:
			YZPlane3D.FromElement(Point3D(1, 2, 3), Alignment3D.MinX)

		self.assertEqual("Parameter 'element' is not of type 'Element3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian3D.Point3D'."], context.exception.__notes__)

	def test_FromElement_AlignmentNone(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(ValueError) as context:
			YZPlane3D.FromElement(line, None)

		self.assertEqual("Parameter 'alignment' is None.", str(context.exception))

	def test_FromElement_Alignment2D(self) -> None:
		"""A 2D alignment isn't a 3D alignment."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(TypeError) as context:
			YZPlane3D.FromElement(line, Alignment2D.MinX)

		self.assertEqual("Parameter 'alignment' is not of type 'Alignment3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Alignment2D'."], context.exception.__notes__)


class XZPlanes(Testcase):
	def test_XZPlane3D(self) -> None:
		plane = XZPlane3D(5)

		self.assertEqual(5, plane.Y)

	def test_XZPlane3D_Float(self) -> None:
		plane = XZPlane3D(-2.5)

		self.assertEqual(-2.5, plane.Y)

	def test_YNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			XZPlane3D(None)

		self.assertEqual("Parameter 'y' is None.", str(context.exception))

	def test_YStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			XZPlane3D("5")

		self.assertEqual("Parameter 'y' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Equal(self) -> None:
		self.assertTrue(XZPlane3D(5) == XZPlane3D(5.0))
		self.assertFalse(XZPlane3D(5) == XZPlane3D(6))
		self.assertFalse(XZPlane3D(5) == YZPlane3D(5))
		self.assertFalse(XZPlane3D(5) == XYPlane3D(5))

	def test_Unequal(self) -> None:
		self.assertTrue(XZPlane3D(5) != XZPlane3D(6))
		self.assertTrue(XZPlane3D(5) != YZPlane3D(5))
		self.assertTrue(XZPlane3D(5) != XYPlane3D(5))
		self.assertFalse(XZPlane3D(5) != XZPlane3D(5))

	def test_repr(self) -> None:
		self.assertEqual("XZPlane3D(5)", repr(XZPlane3D(5)))

	def test_str(self) -> None:
		self.assertEqual("y = -2.5", str(XZPlane3D(-2.5)))

	def test_FromElement_MinY(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		self.assertEqual(XZPlane3D(2), XZPlane3D.FromElement(line, Alignment3D.MinY))

	def test_FromElement_CenterY(self) -> None:
		"""The coordinate of a center is a float, as the center of a bounding box."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		center = XZPlane3D.FromElement(line, Alignment3D.CenterY)

		self.assertEqual(XZPlane3D(4), center)
		self.assertIs(float, type(center.Y))

	def test_FromElement_MaxY(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		self.assertEqual(XZPlane3D(6), XZPlane3D.FromElement(line, Alignment3D.MaxY))

	def test_FromElement_Group(self) -> None:
		"""The plane runs through the absolute bounding box of an element inside a group."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		_ =    Group3D(Offset3D(10, 20, 30), (line, ))

		self.assertEqual(XZPlane3D(26), XZPlane3D.FromElement(line, Alignment3D.MaxY))

	def test_FromElement_AlignmentMinZ(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(ValueError) as context:
			XZPlane3D.FromElement(line, Alignment3D.MinZ)

		self.assertEqual(
			"Parameter 'alignment' is not Alignment3D.MinY, Alignment3D.CenterY or Alignment3D.MaxY.",
			str(context.exception)
		)
		self.assertListEqual(
			[
				"Got value 'Alignment3D.MinZ'.",
				"Use 'YZPlane3D.FromElement' or 'XYPlane3D.FromElement' for the other alignments."
			],
			context.exception.__notes__
		)


class XYPlanes(Testcase):
	def test_XYPlane3D(self) -> None:
		plane = XYPlane3D(5)

		self.assertEqual(5, plane.Z)

	def test_XYPlane3D_Float(self) -> None:
		plane = XYPlane3D(-2.5)

		self.assertEqual(-2.5, plane.Z)

	def test_ZNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			XYPlane3D(None)

		self.assertEqual("Parameter 'z' is None.", str(context.exception))

	def test_ZStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			XYPlane3D("5")

		self.assertEqual("Parameter 'z' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Equal(self) -> None:
		self.assertTrue(XYPlane3D(5) == XYPlane3D(5.0))
		self.assertFalse(XYPlane3D(5) == XYPlane3D(6))
		self.assertFalse(XYPlane3D(5) == YZPlane3D(5))
		self.assertFalse(XYPlane3D(5) == XZPlane3D(5))

	def test_Unequal(self) -> None:
		self.assertTrue(XYPlane3D(5) != XYPlane3D(6))
		self.assertTrue(XYPlane3D(5) != YZPlane3D(5))
		self.assertTrue(XYPlane3D(5) != XZPlane3D(5))
		self.assertFalse(XYPlane3D(5) != XYPlane3D(5))

	def test_repr(self) -> None:
		self.assertEqual("XYPlane3D(5)", repr(XYPlane3D(5)))

	def test_str(self) -> None:
		self.assertEqual("z = -2.5", str(XYPlane3D(-2.5)))

	def test_FromElement_MinZ(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		self.assertEqual(XYPlane3D(3), XYPlane3D.FromElement(line, Alignment3D.MinZ))

	def test_FromElement_CenterZ(self) -> None:
		"""The coordinate of a center is a float, as the center of a bounding box."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		center = XYPlane3D.FromElement(line, Alignment3D.CenterZ)

		self.assertEqual(XYPlane3D(5.5), center)
		self.assertIs(float, type(center.Z))

	def test_FromElement_MaxZ(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		self.assertEqual(XYPlane3D(8), XYPlane3D.FromElement(line, Alignment3D.MaxZ))

	def test_FromElement_Group(self) -> None:
		"""The plane runs through the absolute bounding box of an element inside a group."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		_ =    Group3D(Offset3D(10, 20, 30), (line, ))

		self.assertEqual(XYPlane3D(38), XYPlane3D.FromElement(line, Alignment3D.MaxZ))

	def test_FromElement_AlignmentMinX(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(ValueError) as context:
			XYPlane3D.FromElement(line, Alignment3D.MinX)

		self.assertEqual(
			"Parameter 'alignment' is not Alignment3D.MinZ, Alignment3D.CenterZ or Alignment3D.MaxZ.",
			str(context.exception)
		)
		self.assertListEqual(
			[
				"Got value 'Alignment3D.MinX'.",
				"Use 'YZPlane3D.FromElement' or 'XZPlane3D.FromElement' for the other alignments."
			],
			context.exception.__notes__
		)


class PlaneVectors(Testcase):
	def test_Normal(self) -> None:
		plane = Plane3D(Offset3D(2, 3, 6), 14)

		self.assertIs(Vector3D, type(plane.Normal))
		self.assertIs(plane.Normal, plane.Normal)
		self.assertEqual(Vector3D(2 / 7, 3 / 7, 6 / 7), plane.Normal)

	def test_Normal_ReadOnly(self) -> None:
		"""The normal can't be changed, so the plane keeps its hash and its Hesse normal form."""
		plane =  Plane3D(Vector3D(0, 0, 1), 5)
		planes = {plane: "top"}

		with self.assertRaises(AttributeError):
			plane.Normal.ZOffset = 2

		self.assertEqual(Vector3D(0, 0, 1), plane.Normal)
		self.assertEqual("top", planes[XYPlane3D(5)])

	def test_FromPointAndSpanningVectors_Keywords(self) -> None:
		plane = Plane3D.FromPointAndSpanningVectors(
			Point3D(1, 2, 3),
			firstSpanningVector=Vector3D(1, 0, 0),
			secondSpanningVector=Offset3D(0, 2, 0)
		)

		self.assertIs(Plane3D, type(plane))
		self.assertEqual(XYPlane3D(3), plane)

	def test_FromPointAndNormal_Vector(self) -> None:
		plane = Plane3D.FromPointAndNormal(Point3D(5, 0, 0), Vector3D(-2, 0, 0))

		self.assertIs(Plane3D, type(plane))
		self.assertEqual(YZPlane3D(5), plane)

	def test_Ray_Vector(self) -> None:
		"""A ray stores its direction as a new, immutable vector."""
		ray1 = Ray3D(Point3D(0, 0, 0), Vector3D(1, 2, 3))
		ray2 = Ray3D(Point3D(0, 0, 0), Offset3D(1, 2, 3))

		self.assertIs(Vector3D, type(ray1.Direction))
		self.assertEqual(Vector3D(1, 2, 3), ray1.Direction)
		self.assertIs(Vector3D, type(ray2.Direction))
		self.assertEqual(Vector3D(1, 2, 3), ray2.Direction)
		with self.assertRaises(AttributeError):
			ray2.Direction.XOffset = 7


class YZPlaneClassmethods(Testcase):
	def test_FromPoints(self) -> None:
		plane = YZPlane3D.FromPoints(Point3D(5, 0, 0), Point3D(5, 3, 0), Point3D(5, 0, 2))

		self.assertIs(YZPlane3D, type(plane))
		self.assertIs(int, type(plane.X))
		self.assertEqual(5, plane.X)

	def test_FromPoints_DifferentX(self) -> None:
		with self.assertRaises(ValueError) as context:
			YZPlane3D.FromPoints(Point3D(5, 0, 0), Point3D(5, 3, 0), Point3D(6, 0, 2))

		self.assertEqual("Parameters 'first', 'second' and 'third' have different x-coordinates.", str(context.exception))
		self.assertListEqual(
			[
				"Got points (5, 0, 0), (5, 3, 0) and (6, 0, 2), at (5, 0, 0), (5, 3, 0) and (6, 0, 2) in absolute coordinates.",
				"Use 'Plane3D.FromPoints' for a plane in any direction."
			],
			context.exception.__notes__
		)

	def test_FromPoints_OneLine(self) -> None:
		with self.assertRaises(ValueError) as context:
			YZPlane3D.FromPoints(Point3D(5, 0, 0), Point3D(5, 1, 1), Point3D(5, 2, 2))

		self.assertEqual("Parameters 'first', 'second' and 'third' are on one line.", str(context.exception))

	def test_FromPointAndSpanningVectors(self) -> None:
		plane = YZPlane3D.FromPointAndSpanningVectors(Point3D(5, 1, 2), Vector3D(0, 1, 0), Offset3D(0, 1, 1))

		self.assertIs(YZPlane3D, type(plane))
		self.assertIs(int, type(plane.X))
		self.assertEqual(5, plane.X)

	def test_FromPointAndSpanningVectors_NotParallel(self) -> None:
		with self.assertRaises(ValueError) as context:
			YZPlane3D.FromPointAndSpanningVectors(Point3D(5, 1, 2), Vector3D(0, 1, 0), Vector3D(1, 0, 1))

		self.assertEqual(
			"Parameters 'firstSpanningVector' and 'secondSpanningVector' aren't parallel to the yz-plane.",
			str(context.exception)
		)
		self.assertListEqual(
			[
				"Got vectors (0, 1, 0) and (1, 0, 1).",
				"Use 'Plane3D.FromPointAndSpanningVectors' for a plane in any direction."
			],
			context.exception.__notes__
		)

	def test_FromPointAndSpanningVectors_Parallel(self) -> None:
		with self.assertRaises(ValueError) as context:
			YZPlane3D.FromPointAndSpanningVectors(Point3D(5, 1, 2), Vector3D(0, 1, 0), Vector3D(0, -2, 0))

		self.assertEqual(
			"Parameters 'firstSpanningVector' and 'secondSpanningVector' are parallel.",
			str(context.exception)
		)

	def test_FromPointAndSpanningVectors_SecondNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			YZPlane3D.FromPointAndSpanningVectors(Point3D(5, 1, 2), Vector3D(0, 1, 0), None)

		self.assertEqual("Parameter 'secondSpanningVector' is None.", str(context.exception))

	def test_FromPointAndNormal(self) -> None:
		plane = YZPlane3D.FromPointAndNormal(Point3D(5, 1, 2), Vector3D(-1, 0, 0))

		self.assertIs(YZPlane3D, type(plane))
		self.assertIs(int, type(plane.X))
		self.assertEqual(5, plane.X)

	def test_FromPointAndNormal_NotParallel(self) -> None:
		with self.assertRaises(ValueError) as context:
			YZPlane3D.FromPointAndNormal(Point3D(5, 1, 2), Offset3D(1, 0, 1))

		self.assertEqual("Parameter 'normal' isn't parallel to the x-axis.", str(context.exception))
		self.assertListEqual(
			["Got vector (1, 0, 1).", "Use 'Plane3D.FromPointAndNormal' for a plane in any direction."],
			context.exception.__notes__
		)


class XZPlaneClassmethods(Testcase):
	def test_FromPoints(self) -> None:
		plane = XZPlane3D.FromPoints(Point3D(0, 7, 0), Point3D(1, 7, 0), Point3D(0, 7, 1))

		self.assertIs(XZPlane3D, type(plane))
		self.assertIs(int, type(plane.Y))
		self.assertEqual(7, plane.Y)

	def test_FromPointAndSpanningVectors(self) -> None:
		plane = XZPlane3D.FromPointAndSpanningVectors(Point3D(1, 7, 2), Vector3D(1, 0, 0), Offset3D(0, 0, 3))

		self.assertIs(XZPlane3D, type(plane))
		self.assertEqual(7, plane.Y)

	def test_FromPointAndNormal(self) -> None:
		plane = XZPlane3D.FromPointAndNormal(Point3D(1, 7, 2), Vector3D(0, 2, 0))

		self.assertIs(XZPlane3D, type(plane))
		self.assertEqual(7, plane.Y)

	def test_FromPointAndNormal_NotParallel(self) -> None:
		with self.assertRaises(ValueError) as context:
			XZPlane3D.FromPointAndNormal(Point3D(1, 7, 2), Vector3D(0, 2, 1))

		self.assertEqual("Parameter 'normal' isn't parallel to the y-axis.", str(context.exception))


class XYPlaneClassmethods(Testcase):
	def test_FromPoints(self) -> None:
		plane = XYPlane3D.FromPoints(Point3D(0, 0, -2), Point3D(1, 0, -2), Point3D(0, 1, -2))

		self.assertIs(XYPlane3D, type(plane))
		self.assertIs(int, type(plane.Z))
		self.assertEqual(-2, plane.Z)

	def test_FromPoints_DifferentZ(self) -> None:
		with self.assertRaises(ValueError) as context:
			XYPlane3D.FromPoints(Point3D(0, 0, -2), Point3D(1, 0, -2), Point3D(0, 1, 2))

		self.assertEqual("Parameters 'first', 'second' and 'third' have different z-coordinates.", str(context.exception))

	def test_FromPointAndSpanningVectors(self) -> None:
		plane = XYPlane3D.FromPointAndSpanningVectors(Point3D(1, 2, -2), Vector3D(1, 1, 0), Vector3D(0, 1, 0))

		self.assertIs(XYPlane3D, type(plane))
		self.assertEqual(-2, plane.Z)

	def test_FromPointAndSpanningVectors_NotParallel(self) -> None:
		with self.assertRaises(ValueError) as context:
			XYPlane3D.FromPointAndSpanningVectors(Point3D(1, 2, -2), Vector3D(1, 1, 0), Vector3D(0, 1, 1))

		self.assertEqual(
			"Parameters 'firstSpanningVector' and 'secondSpanningVector' aren't parallel to the xy-plane.",
			str(context.exception)
		)

	def test_FromPointAndNormal(self) -> None:
		plane = XYPlane3D.FromPointAndNormal(Point3D(4, 1, -2), Vector3D(0, 0, -3))

		self.assertIs(XYPlane3D, type(plane))
		self.assertEqual(-2, plane.Z)


class Rays(Testcase):
	def test_Ray3D(self) -> None:
		ray = Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4))

		self.assertTupleEqual((1, 2, 3), ray.Start.ToTuple())
		self.assertTupleEqual((0, 3, 4), ray.Direction.ToTuple())

	def test_Copies(self) -> None:
		"""The ray copies the given point and offset; its properties return the stored objects."""
		start =     Point3D(1, 2, 3)
		direction = Offset3D(0, 3, 4)
		ray =       Ray3D(start, direction)

		start += Offset3D(0, 3, 4)
		direction.XOffset = 7

		self.assertTupleEqual((1, 2, 3), ray.Start.ToTuple())
		self.assertTupleEqual((0, 3, 4), ray.Direction.ToTuple())
		self.assertIsNone(ray.Start.Parent)
		self.assertIs(ray.Start, ray.Start)
		self.assertIs(ray.Direction, ray.Direction)

	def test_StartInGroup(self) -> None:
		"""A start point inside a group is taken in absolute coordinates."""
		group = Group3D(Offset3D(10, 20, 30))
		start = Point3D(1, 2, 3, parent=group)

		ray = Ray3D(start, Offset3D(0, 3, 4))

		self.assertTupleEqual((11, 22, 33), ray.Start.ToTuple())
		self.assertIs(group, start.Parent)

	def test_StartNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			Ray3D(None, Offset3D(0, 3, 4))

		self.assertEqual("Parameter 'start' is None.", str(context.exception))

	def test_StartOffset(self) -> None:
		with self.assertRaises(TypeError) as context:
			Ray3D(Offset3D(1, 2, 3), Offset3D(0, 3, 4))

		self.assertEqual("Parameter 'start' is not of type 'Point3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian3D.Offset3D'."], context.exception.__notes__)

	def test_Start2D(self) -> None:
		with self.assertRaises(TypeError) as context:
			Ray3D(Point2D(1, 2), Offset3D(0, 3, 4))

		self.assertEqual("Parameter 'start' is not of type 'Point3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Point2D'."], context.exception.__notes__)

	def test_DirectionNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			Ray3D(Point3D(1, 2, 3), None)

		self.assertEqual("Parameter 'direction' is None.", str(context.exception))

	def test_Direction2D(self) -> None:
		with self.assertRaises(TypeError) as context:
			Ray3D(Point3D(1, 2, 3), Offset2D(3, 4))

		self.assertEqual("Parameter 'direction' is not of type 'BaseVector3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Offset2D'."], context.exception.__notes__)

	def test_DirectionZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			Ray3D(Point3D(1, 2, 3), Offset3D(0, 0, 0))

		self.assertEqual("Parameter 'direction' is a zero vector.", str(context.exception))
		self.assertListEqual(["Got vector (0, 0, 0).", "A ray needs a direction."], context.exception.__notes__)

	def test_Immutable(self) -> None:
		ray = Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4))

		with self.assertRaises(AttributeError):
			ray.Start = Point3D(0, 0, 0)

		with self.assertRaises(AttributeError):
			ray.Direction = Offset3D(0, 6, 8)

		self.assertEqual(Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4)), ray)

	def test_PointAt(self) -> None:
		ray = Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4))

		point = ray.PointAt(5)

		self.assertTupleEqual((1.0, 5.0, 7.0), point.ToTuple())
		self.assertIsNone(point.Parent)

	def test_PointAt_Zero(self) -> None:
		ray = Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4))

		self.assertTupleEqual((1, 2, 3), ray.PointAt(0).ToTuple())

	def test_PointAt_DirectionLength(self) -> None:
		"""The distance doesn't depend on the length of the direction."""
		ray1 = Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4))
		ray2 = Ray3D(Point3D(1, 2, 3), Offset3D(0, 6, 8))

		self.assertTupleEqual(ray1.PointAt(10).ToTuple(), ray2.PointAt(10).ToTuple())

	def test_PointAt_DistanceNone(self) -> None:
		ray = Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4))

		with self.assertRaises(ValueError) as context:
			ray.PointAt(None)

		self.assertEqual("Parameter 'distance' is None.", str(context.exception))

	def test_PointAt_DistanceStr(self) -> None:
		ray = Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4))

		with self.assertRaises(TypeError) as context:
			ray.PointAt("5")

		self.assertEqual("Parameter 'distance' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_PointAt_DistanceNegative(self) -> None:
		ray = Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4))

		with self.assertRaises(ValueError) as context:
			ray.PointAt(-1)

		self.assertEqual("Parameter 'distance' is negative.", str(context.exception))
		self.assertListEqual(
			["Got value '-1'.", "A point before the start point isn't on the ray."],
			context.exception.__notes__
		)

	def test_Equal(self) -> None:
		self.assertTrue(Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4)) == Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4)))
		self.assertFalse(Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4)) == Ray3D(Point3D(0, 3, 4), Offset3D(0, 3, 4)))

	def test_Equal_Scaled(self) -> None:
		"""Directions pointing the same way are equal, whatever their lengths."""
		self.assertTrue(Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4)) == Ray3D(Point3D(1, 2, 3), Offset3D(0, 6, 8)))
		self.assertTrue(Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4)) == Ray3D(Point3D(1, 2, 3), Offset3D(0, 1.5, 2.0)))

	def test_Equal_Opposite(self) -> None:
		self.assertFalse(Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4)) == Ray3D(Point3D(1, 2, 3), Offset3D(0, -3, -4)))

	def test_Equal_OtherDirection(self) -> None:
		self.assertFalse(Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4)) == Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 5)))

	def test_Unequal(self) -> None:
		self.assertTrue(Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4)) != Ray3D(Point3D(0, 3, 4), Offset3D(0, 3, 4)))
		self.assertTrue(Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4)) != Ray3D(Point3D(1, 2, 3), Offset3D(0, -3, -4)))
		self.assertTrue(Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4)) != Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 5)))
		self.assertFalse(Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4)) != Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4)))
		self.assertFalse(Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4)) != Ray3D(Point3D(1, 2, 3), Offset3D(0, 6, 8)))

	def test_EqualTuple(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4)) == ((1, 2, 3), (0, 3, 4))

		self.assertEqual("Second operand is not supported by == operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'tuple'.", "Supported types for second operand: Ray3D"],
			context.exception.__notes__
		)

	def test_UnequalNone(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4)) != None

		self.assertEqual("Second operand is not supported by != operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'NoneType'.", "Supported types for second operand: Ray3D"],
			context.exception.__notes__
		)

	def test_Hash(self) -> None:
		"""A ray is unhashable, as its start point and direction can be changed."""
		ray = Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4))

		with self.assertRaises(TypeError) as context:
			hash(ray)

		self.assertEqual("unhashable type: 'Ray3D'", str(context.exception))

	def test_repr(self) -> None:
		self.assertEqual("Ray3D((1, 2, 3), (0, 3, 4))", repr(Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4))))

	def test_str(self) -> None:
		self.assertEqual("(1, 2, 3) + t * (0, 3, 4), t >= 0", str(Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4))))


class MirroringAtPlane(Testcase):
	def test_X(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorAt(YZPlane3D(10))

		self.assertTupleEqual(((19, 2, 3), (16, 6, 8)), line.ToTuple())

	def test_Y(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorAt(XZPlane3D(0))

		self.assertTupleEqual(((1, -2, 3), (4, -6, 8)), line.ToTuple())

	def test_Z(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorAt(XYPlane3D(5))

		self.assertTupleEqual(((1, 2, 7), (4, 6, 2)), line.ToTuple())

	def test_Float(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorAt(XYPlane3D(0.5))

		self.assertTupleEqual(((1, 2, -2.0), (4, 6, -7.0)), line.ToTuple())

	def test_Int(self) -> None:
		"""A plane at an integer coordinate keeps integer coordinates."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorAt(YZPlane3D(3))

		self.assertTupleEqual(((5, 2, 3), (2, 6, 8)), line.ToTuple())
		self.assertIs(int, type(line.Start.X))
		self.assertIs(int, type(line.End.X))

	def test_Twice(self) -> None:
		line =   LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		mirror = XZPlane3D(-3)

		line.MirrorAt(mirror)
		line.MirrorAt(mirror)

		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_MirrorZ(self) -> None:
		"""Mirroring at the plane through a face of the element equals mirroring at that face."""
		line1 = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		line2 = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line1.MirrorAt(XYPlane3D.FromElement(line1, Alignment3D.MinZ))
		line2.MirrorZ(Alignment3D.MinZ)

		self.assertTupleEqual(line2.ToTuple(), line1.ToTuple())

	def test_Plane3D_X(self) -> None:
		"""A general plane with normal (1, 0, 0) mirrors like a plane parallel to the yz-plane."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorAt(Plane3D(Offset3D(-1, 0, 0), -10))

		self.assertTupleEqual(((19, 2, 3), (16, 6, 8)), line.ToTuple())
		self.assertIs(int, type(line.Start.X))

	def test_Plane3D_Y(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorAt(Plane3D.FromPointAndNormal(Point3D(7, 1, 7), Offset3D(0, 2, 0)))

		self.assertTupleEqual(((1, 0.0, 3), (4, -4.0, 8)), line.ToTuple())

	def test_Plane3D_Z(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		Group3D(Offset3D(0, 0, 10), (line, ))

		line.MirrorAt(Plane3D.FromPoints(Point3D(0, 0, 15), Point3D(1, 0, 15), Point3D(0, 1, 15)))

		self.assertTupleEqual(((1, 2, 7), (4, 6, 2)), line.ToTuple())

	def test_Oblique(self) -> None:
		"""Mirroring at the plane x = y swaps the x- and y-coordinates."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line.MirrorAt(Plane3D(Offset3D(1, -1, 0), 0))

		self.assertTupleEqual(
			((2, 1, 3), (6, 4, 8)),
			tuple(tuple(round(value, 9) for value in point.ToTuple()) for point in (line.Start, line.End))
		)

	def test_Oblique_OffsetPlane(self) -> None:
		"""Mirroring at the plane 2x + 3y + 6z = 49, which doesn't run through the origin."""
		line = LineSegment3D(Point3D(0, 0, 0), Point3D(2, 3, 6))

		line.MirrorAt(Plane3D(Offset3D(2, 3, 6), 49))

		self.assertTupleEqual((4, 6, 12), tuple(round(value, 9) for value in line.Start.ToTuple()))
		self.assertTupleEqual((2, 3, 6), tuple(round(value, 9) for value in line.End.ToTuple()))

	def test_Oblique_Twice(self) -> None:
		line =  LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		plane = Plane3D(Offset3D(1, 2, 3), 4)

		line.MirrorAt(plane)
		line.MirrorAt(plane)

		self.assertTupleEqual(
			((1, 2, 3), (4, 6, 8)),
			tuple(tuple(round(value, 9) for value in point.ToTuple()) for point in (line.Start, line.End))
		)

	def test_Oblique_SignedDistance(self) -> None:
		"""A mirrored point has the negated signed distance, and both have the same projection."""
		plane = Plane3D(Offset3D(1, 2, 3), 4)
		line =  LineSegment3D(Point3D(4, 1, -2), Point3D(-2, 5, 1))
		start = line.Start.Copy()

		line.MirrorAt(plane)

		self.assertAlmostEqual(-plane.SignedDistance(start), plane.SignedDistance(line.Start))
		self.assertTupleEqual(
			tuple(round(value, 9) for value in plane.Project(start).ToTuple()),
			tuple(round(value, 9) for value in plane.Project(line.Start).ToTuple())
		)

	def test_Oblique_TwoPlanes(self) -> None:
		"""Mirroring at x = y and at x = -y equals mirroring at the yz-plane and the xz-plane."""
		line1 = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		line2 = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line1.MirrorAt(Plane3D(Offset3D(1, -1, 0), 0))
		line1.MirrorAt(Plane3D(Offset3D(1, 1, 0), 0))
		line2.MirrorAt(YZPlane3D(0))
		line2.MirrorAt(XZPlane3D(0))

		self.assertTupleEqual(((-1, -2, 3), (-4, -6, 8)), line2.ToTuple())
		self.assertTupleEqual(
			line2.ToTuple(),
			tuple(tuple(round(value, 9) for value in point.ToTuple()) for point in (line1.Start, line1.End))
		)

	def test_Oblique_Group(self) -> None:
		"""The plane is in absolute coordinates, an element in a group is mirrored in its frame."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))
		Group3D(Offset3D(10, 20, 30), (line, ))

		line.MirrorAt(Plane3D(Offset3D(1, -1, 0), 0))

		self.assertTupleEqual((22, 11, 33), tuple(round(value, 9) for value in line.Start.Absolute.ToTuple()))
		self.assertTupleEqual((12, -9, 3), tuple(round(value, 9) for value in line.Start.ToTuple()))

	def test_PlaneNone(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(ValueError) as context:
			line.MirrorAt(None)

		self.assertEqual("Parameter 'plane' is None.", str(context.exception))
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())

	def test_PlaneLine(self) -> None:
		"""A 2D line isn't a 3D plane."""
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		with self.assertRaises(TypeError) as context:
			line.MirrorAt(VerticalLine2D(5))

		self.assertEqual("Parameter 'plane' is not of type 'Plane3D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.VerticalLine2D'."], context.exception.__notes__)
		self.assertTupleEqual(((1, 2, 3), (4, 6, 8)), line.ToTuple())


class ElementData(Testcase):
	def test_Segment(self) -> None:
		value =   object()
		pairs =   {"layer": 1}
		segment = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8), value=value, keyValuePairs=pairs)

		self.assertIs(value, segment.Value)
		self.assertEqual(1, segment["layer"])
		self.assertIsNot(pairs, segment._dict)

	def test_Segment_Default(self) -> None:
		segment = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		self.assertIsNone(segment.Value)
		self.assertEqual(0, len(segment))

	def test_Segment_keyValuePairsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8), keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_LineSegment(self) -> None:
		value = object()
		line =  LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8), value=value, keyValuePairs={"layer": 1})

		self.assertIs(value, line.Value)
		self.assertEqual(1, line["layer"])

	def test_LineSegment_Value(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8), value=1)

		line.Value = "wire"

		self.assertEqual("wire", line.Value)

	def test_LineSegment_Pairs(self) -> None:
		line = LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8))

		line["layer"] = 1
		line["net"] =   "clock"

		self.assertEqual(2, len(line))
		self.assertIn("layer", line)
		self.assertEqual("clock", line["net"])
		self.assertEqual("clock", line.get("net"))
		self.assertIsNone(line.get("width"))
		self.assertEqual(1.0, line.get("width", 1.0))
		self.assertListEqual(["layer", "net"], list(line))

		del line["layer"]

		self.assertNotIn("layer", line)
		self.assertEqual(1, len(line))

	def test_LineSegment_Copy(self) -> None:
		value = [1, 2]
		line =  LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8), value=value, keyValuePairs={"layer": 1, "nets": ["a"]})

		newLine =          line.Copy()
		newLine["layer"] = 2

		self.assertIs(value, newLine.Value)
		self.assertEqual(1, line["layer"])
		self.assertEqual(2, newLine["layer"])
		self.assertIs(line["nets"], newLine["nets"])

	def test_LineSegment_copy(self) -> None:
		value = [1, 2]
		line =  LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8), value=value, keyValuePairs={"layer": 1})

		newLine = copy(line)

		self.assertIs(value, newLine.Value)
		self.assertEqual(1, newLine["layer"])
		self.assertIsNot(line._dict, newLine._dict)

	def test_LineSegment_deepcopy(self) -> None:
		"""A deep copy copies the value and the values of the key-value-pairs too."""
		value = [1, 2]
		line =  LineSegment3D(Point3D(1, 2, 3), Point3D(4, 6, 8), value=value, keyValuePairs={"nets": ["a"]})

		newLine = deepcopy(line)

		self.assertIsNot(value, newLine.Value)
		self.assertListEqual([1, 2], newLine.Value)
		self.assertIsNot(line["nets"], newLine["nets"])
		self.assertListEqual(["a"], newLine["nets"])
