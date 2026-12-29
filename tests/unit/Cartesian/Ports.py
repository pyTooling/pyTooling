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
Unit tests for :class:`pyTooling.Cartesian2D.Shapes.Port` - ports of shapes.
"""
from copy                          import copy, deepcopy

from pyTooling.Cartesian2D         import Point2D, Vector2D, Offset2D, Line2D, LineSegment2D, AlreadyOwnedError, \
                                          DuplicatePortError
from pyTooling.Cartesian2D.Shapes  import Decoration, Port, Polygon, Rectangle, Circle, Ellipse, Path, Polyline
from pyTooling.Cartesian2D.Groups  import Group2D, Canvas2D, EmptyGroupError
from pyTooling.Cartesian2D.Drawing import Square as DrawableSquare, Rectangle as DrawableRectangle, \
                                          Circle as DrawableCircle, Stroke, RGBAColor
from pyTooling.MetaClasses         import AbstractClassError
from pyTooling.Testing             import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def _Rectangle(**kwargs) -> Rectangle:
	return Rectangle(Point2D(0, 0), Point2D(0, 20), Point2D(40, 20), Point2D(40, 0), **kwargs)


def _Marker() -> DrawableSquare:
	return DrawableSquare(Point2D(-2, -2), Point2D(-2, 2), Point2D(2, 2), Point2D(2, -2))


class Instantiation(Testcase):
	def test_Port(self) -> None:
		port = Port("east", Offset2D(40, 10))

		self.assertEqual("east", port.ID)
		self.assertEqual(Offset2D(40, 10), port.Offset)
		self.assertIsNone(port.Direction)
		self.assertIsNone(port.Marker)
		self.assertIsNone(port.Parent)
		self.assertIsNone(port.Frame)
		self.assertTupleEqual((40, 10), port.Position.ToTuple())
		self.assertTupleEqual((40, 10), port.AbsolutePosition.ToTuple())

	def test_Port_OffsetCopied(self) -> None:
		offset = Offset2D(40, 10)
		port =   Port("east", offset)

		offset.XOffset = 0

		self.assertEqual(Offset2D(40, 10), port.Offset)

	def test_Port_Direction(self) -> None:
		port = Port("east", Offset2D(40, 10), direction=Vector2D(1, 0))

		self.assertEqual(Vector2D(1, 0), port.Direction)

	def test_Port_Marker(self) -> None:
		marker = _Marker()
		port =   Port("east", Offset2D(40, 10), marker=marker)

		self.assertIs(marker, port.Marker)
		self.assertIs(port, marker.Parent)
		self.assertIs(port, marker.Frame)

	def test_Port_Parent(self) -> None:
		rectangle = _Rectangle()
		port =      Port("east", Offset2D(40, 10), parent=rectangle)

		self.assertIs(rectangle, port.Parent)
		self.assertDictEqual({"east": port}, rectangle.Ports)

	def test_PortIDNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Port(None, Offset2D(0, 0))

		self.assertEqual("Parameter 'portID' is None.", str(context.exception))

	def test_PortIDList(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Port(["east"], Offset2D(0, 0))

		self.assertEqual("Parameter 'portID' is not hashable.", str(context.exception))
		self.assertListEqual(["Got type 'list'."], context.exception.__notes__)

	def test_OffsetNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Port("east", None)

		self.assertEqual("Parameter 'offset' is None.", str(context.exception))

	def test_OffsetPoint(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Port("east", Point2D(0, 0))

		self.assertEqual("Parameter 'offset' is not of type 'Offset2D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Point2D'."], context.exception.__notes__)

	def test_DirectionOffset(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Port("east", Offset2D(0, 0), direction=Offset2D(1, 0))

		self.assertEqual("Parameter 'direction' is not of type 'Vector2D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Offset2D'."], context.exception.__notes__)

	def test_DirectionZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Port("east", Offset2D(0, 0), direction=Vector2D(0, 0))

		self.assertEqual("Parameter 'direction' has no length.", str(context.exception))
		self.assertListEqual(["Got Vector2D(0, 0)."], context.exception.__notes__)

	def test_MarkerPoint(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Port("east", Offset2D(0, 0), marker=Point2D(0, 0))

		self.assertEqual("Parameter 'marker' is not of type 'Shape', 'Group2D' or 'PortMarker'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Point2D'."], context.exception.__notes__)

	def test_MarkerOwned(self) -> None:
		marker = _Marker()
		_ =      Group2D(children=(marker, ))

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = Port("east", Offset2D(0, 0), marker=marker)

		self.assertEqual("Element is owned by another element already.", str(context.exception))
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual("Parameter 'marker' belongs to another element.", str(context.exception.__cause__))

	def test_ParentCanvas(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Port("east", Offset2D(0, 0), parent=Canvas2D())

		self.assertEqual("Parameter 'parent' is not of type 'Shape' or 'Group2D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Groups.Canvas2D'."], context.exception.__notes__)

	def test_ParentDuplicateID(self) -> None:
		rectangle = _Rectangle()
		port =      Port("east", Offset2D(40, 10), parent=rectangle)

		with self.assertRaises(DuplicatePortError) as context:
			_ = Port("east", Offset2D(40, 0), parent=rectangle)

		self.assertEqual("Element has a port with this ID already.", str(context.exception))
		self.assertListEqual(["Got ID 'east'."], context.exception.__notes__)
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual("Parameter 'parent' has a port with the same ID.", str(context.exception.__cause__))
		self.assertDictEqual({"east": port}, rectangle.Ports)

	def test_ParentReadOnly(self) -> None:
		port = Port("east", Offset2D(40, 10), parent=_Rectangle())

		with self.assertRaises(TypeError) as context:
			port.Parent = _Rectangle()

		self.assertEqual("The parent of a 'pyTooling.Cartesian2D.Shapes.Port' is read-only.", str(context.exception))

	def test_MarkerParent(self) -> None:
		marker = _Marker()
		_ =      Port("east", Offset2D(40, 10), marker=marker)

		with self.assertRaises(AlreadyOwnedError):
			marker.Parent = Group2D()


class ShapePorts(Testcase):
	def test_NoPorts(self) -> None:
		self.assertIsNone(_Rectangle().Ports)

	def test_Ports(self) -> None:
		rectangle = _Rectangle()
		east =      Port("east", Offset2D(40, 10), parent=rectangle)
		west =      Port("west", Offset2D(0, 10), parent=rectangle)

		self.assertDictEqual({"east": east, "west": west}, rectangle.Ports)
		self.assertListEqual(["east", "west"], list(rectangle.Ports))



	def test_PortsParameter(self) -> None:
		east =      Port("east", Offset2D(40, 10))
		west =      Port("west", Offset2D(0, 10))
		rectangle = _Rectangle(ports=(east, west))

		self.assertDictEqual({"east": east, "west": west}, rectangle.Ports)
		self.assertIs(rectangle, east.Parent)
		self.assertIs(rectangle, west.Parent)

	def test_EmptyPorts(self) -> None:
		self.assertIsNone(_Rectangle(ports=[]).Ports)

	def test_PortsAndParent(self) -> None:
		east =      Port("east", Offset2D(40, 10))
		rectangle = _Rectangle(ports=(east, ))
		west =      Port("west", Offset2D(0, 10), parent=rectangle)

		self.assertListEqual(["east", "west"], list(rectangle.Ports))
		self.assertIs(west, rectangle.Ports["west"])

	def test_PortsElement(self) -> None:
		"""An element iterates its key-value-pairs, so it isn't an iterable of elements."""
		with self.assertRaises(TypeError) as context:
			_ = _Rectangle(ports=_Rectangle())

		self.assertEqual("Parameter 'ports' is a single element, not an iterable of elements.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Shapes.Rectangle'."], context.exception.__notes__)

	def test_PortsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = _Rectangle(ports=1)

		self.assertEqual("Parameter 'ports' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_PortsElementNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = _Rectangle(ports=(None, ))

		self.assertEqual("An element of parameter 'ports' is None.", str(context.exception))

	def test_PortsElementPoint(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = _Rectangle(ports=(Point2D(0, 0), ))

		self.assertEqual("An element of parameter 'ports' is not of type 'Port'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Point2D'."], context.exception.__notes__)

	def test_PortsElementOwned(self) -> None:
		port = Port("east", Offset2D(40, 10), parent=_Rectangle())

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = _Rectangle(ports=(port, ))

		self.assertEqual("Port is owned by another element already.", str(context.exception))
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual(
			"An element of parameter 'ports' belongs to another shape or group.",
			str(context.exception.__cause__)
		)

	def test_PortsDuplicateID(self) -> None:
		first =  Port("east", Offset2D(40, 10))
		second = Port("east", Offset2D(40, 0))

		with self.assertRaises(DuplicatePortError) as context:
			_ = _Rectangle(ports=(first, second))

		self.assertEqual("Element has a port with this ID already.", str(context.exception))
		self.assertListEqual(["Got ID 'east'."], context.exception.__notes__)
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual("Two elements of parameter 'ports' have the same ID.", str(context.exception.__cause__))
		self.assertIsNone(first.Parent)
		self.assertIsNone(second.Parent)

	def test_Drawable(self) -> None:
		port =      Port("east", Offset2D(40, 10))
		rectangle = DrawableRectangle(
			Point2D(0, 0), Point2D(0, 20), Point2D(40, 20), Point2D(40, 0),
			stroke=Stroke(1, RGBAColor(0, 0, 0)),
			ports=(port, )
		)

		self.assertIs(rectangle, port.Parent)

	def test_CircleFromPoints(self) -> None:
		port =   Port("east", Offset2D(1, 0))
		circle = Circle.FromPoints((Point2D(0, 1), Point2D(1, 0), Point2D(-1, 0)), ports=(port, ))

		self.assertIs(circle, port.Parent)
		self.assertTupleEqual((1, 0), port.Position.ToTuple())


class ReferencePoints(Testcase):
	def test_Polygon(self) -> None:
		polygon = Polygon((Point2D(1, 2), Point2D(5, 2), Point2D(3, 6)))

		self.assertIs(polygon.Points[0], polygon.ReferencePoint)

	def test_Rectangle(self) -> None:
		rectangle = _Rectangle()

		self.assertTupleEqual((0, 0), rectangle.ReferencePoint.ToTuple())

	def test_Circle(self) -> None:
		circle = Circle(Point2D(5, 5), 3)

		self.assertIs(circle.Center, circle.ReferencePoint)

	def test_Ellipse(self) -> None:
		ellipse = Ellipse(Point2D(5, 5), 3, 2)

		self.assertIs(ellipse.Center, ellipse.ReferencePoint)

	def test_Path(self) -> None:
		path = Path((LineSegment2D(Point2D(1, 2), Point2D(5, 2)), ))

		self.assertTupleEqual((1, 2), path.ReferencePoint.ToTuple())

	def test_Polyline(self) -> None:
		polyline = Polyline((Point2D(1, 2), Point2D(5, 2), Point2D(5, 6)))

		self.assertTupleEqual((1, 2), polyline.ReferencePoint.ToTuple())


class Positions(Testcase):
	def test_Position(self) -> None:
		circle = Circle(Point2D(5, 5), 3)
		port =   Port("north", Offset2D(0, 3), parent=circle)

		self.assertTupleEqual((5, 8), port.Position.ToTuple())
		self.assertIsNone(port.Position.Parent)

	def test_Position_InGroup(self) -> None:
		group =  Group2D(Offset2D(100, 50))
		circle = Circle(Point2D(5, 5), 3, parent=group)
		port =   Port("north", Offset2D(0, 3), parent=circle)

		self.assertIs(group, port.Frame)
		self.assertTupleEqual((5, 8), port.Position.ToTuple())
		self.assertTupleEqual((105, 58), port.AbsolutePosition.ToTuple())
		self.assertEqual(Offset2D(105, 58), port.AbsoluteOffset)

	def test_Position_NestedGroups(self) -> None:
		outer =  Group2D(Offset2D(100, 50))
		inner =  Group2D(Offset2D(10, 20), parent=outer)
		circle = Circle(Point2D(5, 5), 3, parent=inner)
		port =   Port("north", Offset2D(0, 3), parent=circle)

		self.assertTupleEqual((115, 78), port.AbsolutePosition.ToTuple())

	def test_Move(self) -> None:
		rectangle = _Rectangle()
		port =      Port("east", Offset2D(40, 10), parent=rectangle)
		rectangle.Move(Offset2D(5, 5))

		self.assertEqual(Offset2D(40, 10), port.Offset)
		self.assertTupleEqual((45, 15), port.Position.ToTuple())

	def test_Marker(self) -> None:
		group =     Group2D(Offset2D(100, 50))
		rectangle = _Rectangle(parent=group)
		marker =    _Marker()
		_ =         Port("east", Offset2D(40, 10), marker=marker, parent=rectangle)

		self.assertTupleEqual((138, 58), marker.Points[0].Absolute.ToTuple())
		self.assertEqual(138, marker.AbsoluteBoundingBox.MinX)
		self.assertEqual(62, marker.AbsoluteBoundingBox.MaxY)


class Mirroring(Testcase):
	def test_MirrorX(self) -> None:
		rectangle = _Rectangle()
		east =      Port("east", Offset2D(40, 10), direction=Vector2D(1, 0), marker=_Marker(), parent=rectangle)
		marker =    DrawableSquare(Point2D(0, 0), Point2D(0, 2), Point2D(2, 2), Point2D(2, 0))
		north =     Port("north", Offset2D(30, 20), direction=Vector2D(0, 1), marker=marker, parent=rectangle)
		rectangle.MirrorX()

		self.assertTupleEqual((0, 10), east.Position.ToTuple())
		self.assertEqual(Vector2D(-1, 0), east.Direction)
		self.assertTupleEqual((10, 20), north.Position.ToTuple())
		self.assertEqual(Vector2D(0, 1), north.Direction)
		self.assertTupleEqual((-2, 2), marker.Points[2].ToTuple())

	def test_MirrorY(self) -> None:
		rectangle = _Rectangle()
		marker =    DrawableSquare(Point2D(0, 0), Point2D(0, 2), Point2D(2, 2), Point2D(2, 0))
		north =     Port("north", Offset2D(30, 20), direction=Vector2D(0, 1), marker=marker, parent=rectangle)
		rectangle.MirrorY()

		self.assertTupleEqual((30, 0), north.Position.ToTuple())
		self.assertEqual(Vector2D(0, -1), north.Direction)
		self.assertTupleEqual((2, -2), marker.Points[2].ToTuple())

	def test_MirrorAt(self) -> None:
		rectangle = _Rectangle()
		marker =    DrawableSquare(Point2D(0, 0), Point2D(0, 2), Point2D(2, 2), Point2D(2, 0))
		east =      Port("east", Offset2D(40, 10), direction=Vector2D(1, 0), marker=marker, parent=rectangle)
		rectangle.MirrorAt(Line2D.FromPoints(Point2D(0, 0), Point2D(1, 1)))

		self.assertAlmostEqual(10, east.Position.X)
		self.assertAlmostEqual(40, east.Position.Y)
		self.assertAlmostEqual(0, east.Direction.XOffset)
		self.assertAlmostEqual(1, east.Direction.YOffset)
		self.assertAlmostEqual(2, marker.Points[1].X)
		self.assertAlmostEqual(0, marker.Points[1].Y)

	def test_Circle(self) -> None:
		circle = Circle(Point2D(5, 5), 3)
		port =   Port("east", Offset2D(3, 0), direction=Vector2D(1, 0), parent=circle)
		circle.MirrorX(offset=10)

		self.assertTupleEqual((22, 5), port.Position.ToTuple())
		self.assertEqual(Vector2D(-1, 0), port.Direction)

	def test_Ellipse(self) -> None:
		ellipse = Ellipse(Point2D(5, 5), 3, 2)
		port =    Port("north", Offset2D(0, 2), parent=ellipse)
		ellipse.MirrorY()

		self.assertTupleEqual((5, 3), port.Position.ToTuple())

	def test_Path(self) -> None:
		path = Path((LineSegment2D(Point2D(0, 0), Point2D(10, 0)), LineSegment2D(Point2D(10, 0), Point2D(10, 10))))
		port = Port("end", Offset2D(10, 10), direction=Vector2D(0, 1), parent=path)
		path.MirrorY()

		self.assertTupleEqual((10, 0), port.Position.ToTuple())
		self.assertEqual(Vector2D(0, -1), port.Direction)

	def test_Group(self) -> None:
		group =     Group2D()
		rectangle = _Rectangle(parent=group)
		port =      Port("east", Offset2D(40, 10), parent=rectangle)
		group.MirrorX()

		self.assertTupleEqual((-40, 10), port.Position.ToTuple())
		self.assertTupleEqual((0, 10), port.AbsolutePosition.ToTuple())


class GroupPorts(Testcase):
	def test_NoPorts(self) -> None:
		self.assertIsNone(Group2D().Ports)

	def test_Ports(self) -> None:
		group = Group2D(Offset2D(100, 50))
		port =  Port("in", Offset2D(-10, 5), direction=Vector2D(-1, 0), parent=group)

		self.assertIs(group, port.Parent)
		self.assertIs(group, port.Frame)
		self.assertDictEqual({"in": port}, group.Ports)
		self.assertTupleEqual((0, 0), group.ReferencePoint.ToTuple())
		self.assertTupleEqual((-10, 5), port.Position.ToTuple())
		self.assertTupleEqual((90, 55), port.AbsolutePosition.ToTuple())

	def test_NestedGroups(self) -> None:
		outer = Group2D(Offset2D(100, 50))
		inner = Group2D(Offset2D(10, 20), parent=outer)
		port =  Port("in", Offset2D(-10, 5), parent=inner)

		self.assertTupleEqual((100, 75), port.AbsolutePosition.ToTuple())

	def test_DuplicateID(self) -> None:
		group = Group2D()
		_ =     Port("in", Offset2D(0, 0), parent=group)

		with self.assertRaises(DuplicatePortError):
			_ = Port("in", Offset2D(1, 0), parent=group)

	def test_Move(self) -> None:
		group = Group2D(Offset2D(100, 50))
		port =  Port("in", Offset2D(-10, 5), parent=group)
		group.Move(Offset2D(5, 5))

		self.assertTupleEqual((-10, 5), port.Position.ToTuple())
		self.assertTupleEqual((95, 60), port.AbsolutePosition.ToTuple())

	def test_MirrorX(self) -> None:
		group =  Group2D()
		_ =      _Rectangle(parent=group)
		marker = DrawableSquare(Point2D(0, 0), Point2D(0, 2), Point2D(2, 2), Point2D(2, 0))
		port =   Port("east", Offset2D(40, 10), direction=Vector2D(1, 0), marker=marker, parent=group)
		group.MirrorX()

		self.assertTupleEqual((0, 10), port.AbsolutePosition.ToTuple())
		self.assertEqual(Vector2D(-1, 0), port.Direction)
		self.assertTupleEqual((-2, 2), marker.Points[2].ToTuple())

	def test_MirrorY(self) -> None:
		group = Group2D(Offset2D(0, 100))
		_ =     _Rectangle(parent=group)
		port =  Port("north", Offset2D(20, 20), direction=Vector2D(0, 1), parent=group)
		group.MirrorY()

		self.assertTupleEqual((20, 100), port.AbsolutePosition.ToTuple())
		self.assertEqual(Vector2D(0, -1), port.Direction)

	def test_MirrorAt(self) -> None:
		group = Group2D()
		_ =     _Rectangle(parent=group)
		port =  Port("east", Offset2D(40, 10), parent=group)
		group.MirrorAt(Line2D.FromPoints(Point2D(0, 0), Point2D(1, 1)))

		self.assertAlmostEqual(10, port.AbsolutePosition.X)
		self.assertAlmostEqual(40, port.AbsolutePosition.Y)

	def test_Marker(self) -> None:
		group =  Group2D(Offset2D(100, 50))
		marker = _Marker()
		_ =      Port("in", Offset2D(-10, 5), marker=marker, parent=group)

		self.assertTupleEqual((88, 53), marker.Points[0].Absolute.ToTuple())

	def test_PortsParameter(self) -> None:
		port =  Port("in", Offset2D(-10, 5))
		group = Group2D(Offset2D(100, 50), ports=(port, ))

		self.assertIs(group, port.Parent)
		self.assertDictEqual({"in": port}, group.Ports)

	def test_PortsElementOwned(self) -> None:
		port = Port("in", Offset2D(0, 0), parent=Group2D())

		with self.assertRaises(AlreadyOwnedError):
			_ = Group2D(ports=(port, ))



class DecoratedBoundingBoxes(Testcase):
	def test_WithoutMarkers(self) -> None:
		rectangle = _Rectangle()
		_ =         Port("east", Offset2D(40, 10), parent=rectangle)

		self.assertEqual(rectangle.BoundingBox, rectangle.DecoratedBoundingBox)

	def test_Shape(self) -> None:
		rectangle = _Rectangle()
		_ =         Port("east", Offset2D(40, 10), marker=_Marker(), parent=rectangle)

		self.assertTupleEqual((0, 0, 40, 20), rectangle.BoundingBox.ToTuple())
		self.assertTupleEqual((0, 0, 42, 20), rectangle.DecoratedBoundingBox.ToTuple())

	def test_Shape_InGroup(self) -> None:
		group =     Group2D(Offset2D(100, 50))
		rectangle = _Rectangle(parent=group)
		_ =         Port("east", Offset2D(40, 10), marker=_Marker(), parent=rectangle)

		self.assertTupleEqual((0, 0, 42, 20), rectangle.DecoratedBoundingBox.ToTuple())
		self.assertTupleEqual((100, 50, 142, 70), rectangle.AbsoluteDecoratedBoundingBox.ToTuple())
		self.assertTupleEqual((100, 50, 142, 70), group.DecoratedBoundingBox.ToTuple())
		self.assertTupleEqual((100, 50, 140, 70), group.BoundingBox.ToTuple())

	def test_Group(self) -> None:
		group = Group2D(Offset2D(10, 10), (_Rectangle(), ))
		_ =     Port("in", Offset2D(-5, 0), marker=_Marker(), parent=group)

		self.assertTupleEqual((3, 8, 50, 30), group.DecoratedBoundingBox.ToTuple())

	def test_Canvas(self) -> None:
		canvas =    Canvas2D()
		rectangle = _Rectangle(parent=canvas)
		_ =         Port("east", Offset2D(40, 10), marker=_Marker(), parent=rectangle)

		self.assertTupleEqual((0, 0, 42, 20), canvas.DecoratedBoundingBox.ToTuple())

	def test_Marker_WithMarkers(self) -> None:
		rectangle = _Rectangle()
		marker =    _Marker()
		_ =         Port("tip", Offset2D(0, 2), marker=_Marker(), parent=marker)
		_ =         Port("east", Offset2D(40, 10), marker=marker, parent=rectangle)

		self.assertTupleEqual((0, 0, 42, 20), rectangle.DecoratedBoundingBox.ToTuple())

	def test_Empty(self) -> None:
		with self.assertRaises(EmptyGroupError):
			_ = Group2D().DecoratedBoundingBox



def _GroupMarker() -> Group2D:
	return Group2D(Offset2D(1, 0), (_Marker(), DrawableCircle(Point2D(0, 0), 3)))


class GroupMarkers(Testcase):
	def test_Marker(self) -> None:
		marker = _GroupMarker()
		port =   Port("east", Offset2D(40, 10), marker=marker, parent=_Rectangle())

		self.assertIs(marker, port.Marker)
		self.assertIs(port, marker.Parent)
		self.assertIs(port, marker.Frame)

	def test_MarkerOwned(self) -> None:
		marker = _GroupMarker()
		_ =      Group2D(children=(marker, ))

		with self.assertRaises(AlreadyOwnedError):
			_ = Port("east", Offset2D(0, 0), marker=marker)

	def test_ParentReadOnly(self) -> None:
		marker = _GroupMarker()
		_ =      Port("east", Offset2D(40, 10), marker=marker)

		with self.assertRaises(AlreadyOwnedError):
			marker.Parent = Group2D()

	def test_AbsolutePositions(self) -> None:
		group =     Group2D(Offset2D(100, 50))
		rectangle = _Rectangle(parent=group)
		marker =    _GroupMarker()
		_ =         Port("east", Offset2D(40, 10), marker=marker, parent=rectangle)

		self.assertEqual(Offset2D(141, 60), marker.AbsoluteOffset)
		self.assertTupleEqual((139, 58), marker.Children[0].Points[0].Absolute.ToTuple())

	def test_DecoratedBoundingBox(self) -> None:
		rectangle = _Rectangle()
		_ =         Port("east", Offset2D(40, 10), marker=_GroupMarker(), parent=rectangle)

		self.assertTupleEqual((0, 0, 44, 20), rectangle.DecoratedBoundingBox.ToTuple())

	def test_EmptyGroup(self) -> None:
		rectangle = _Rectangle()
		_ =         Port("east", Offset2D(40, 10), marker=Group2D(), parent=rectangle)

		with self.assertRaises(EmptyGroupError):
			_ = rectangle.DecoratedBoundingBox

	def test_MirrorX(self) -> None:
		rectangle = _Rectangle()
		marker =    _GroupMarker()
		_ =         Port("east", Offset2D(40, 10), marker=marker, parent=rectangle)
		rectangle.MirrorX()

		self.assertEqual(Offset2D(-1, 0), marker.Offset)
		self.assertTupleEqual((2, -2), marker.Children[0].Points[0].ToTuple())

	def test_Copy(self) -> None:
		marker = _GroupMarker()
		port =   Port("east", Offset2D(40, 10), marker=marker)
		other =  port.Copy()
		deep =   deepcopy(port)

		self.assertIsInstance(other.Marker, Group2D)
		self.assertIsNot(marker, other.Marker)
		self.assertEqual(2, len(other.Marker.Children))
		self.assertIs(other, other.Marker.Parent)
		self.assertIsNot(marker.Children[0], deep.Marker.Children[0])


class Copies(Testcase):
	def test_Port_Copy(self) -> None:
		marker = _Marker()
		port =   Port("east", Offset2D(40, 10), direction=Vector2D(1, 0), marker=marker, parent=_Rectangle())
		other =  port.Copy()

		self.assertEqual("east", other.ID)
		self.assertEqual(Offset2D(40, 10), other.Offset)
		self.assertIsNot(port.Offset, other.Offset)
		self.assertEqual(Vector2D(1, 0), other.Direction)
		self.assertIsNone(other.Parent)
		self.assertIsNot(marker, other.Marker)
		self.assertIs(other, other.Marker.Parent)
		self.assertIsInstance(copy(port), Port)

	def test_Port_DeepCopy(self) -> None:
		port =  Port("east", Offset2D(40, 10), marker=_Marker(), parent=_Rectangle())
		other = deepcopy(port)

		self.assertIsNone(other.Parent)
		self.assertIsNot(port.Marker, other.Marker)
		self.assertListEqual(
			[point.ToTuple() for point in port.Marker.Points],
			[point.ToTuple() for point in other.Marker.Points]
		)

	def test_Shape_Copy(self) -> None:
		rectangle = _Rectangle()
		port =      Port("east", Offset2D(40, 10), parent=rectangle)
		other =     rectangle.Copy()

		self.assertListEqual(["east"], list(other.Ports))
		self.assertIsNot(port, other.Ports["east"])
		self.assertIs(other, other.Ports["east"].Parent)
		self.assertIs(rectangle, port.Parent)

	def test_Shape_CopyWithoutPorts(self) -> None:
		self.assertIsNone(_Rectangle().Copy().Ports)

	def test_Shape_DeepCopy(self) -> None:
		circle = Circle(Point2D(5, 5), 3)
		_ =      Port("north", Offset2D(0, 3), marker=_Marker(), parent=circle)
		other =  deepcopy(circle)

		self.assertIs(other, other.Ports["north"].Parent)
		self.assertTupleEqual((5, 8), other.Ports["north"].Position.ToTuple())

	def test_Conversions(self) -> None:
		polygon =  Polygon((Point2D(1, 2), Point2D(5, 2), Point2D(3, 6)))
		_ =        Port("tip", Offset2D(2, 4), parent=polygon)
		polyline = polygon.ToPolyline()
		other =    polyline.ToPolygon()

		self.assertIs(polyline, polyline.Ports["tip"].Parent)
		self.assertTupleEqual((3, 6), polyline.Ports["tip"].Position.ToTuple())
		self.assertIs(other, other.Ports["tip"].Parent)
		self.assertTupleEqual((3, 6), other.Ports["tip"].Position.ToTuple())

	def test_Drawable_Copy(self) -> None:
		square = _Marker()
		_ =      Port("corner", Offset2D(4, 4), parent=square)

		self.assertListEqual(["corner"], list(square.Copy().Ports))
		self.assertListEqual(["corner"], list(deepcopy(square).Ports))

	def test_Group_Copy(self) -> None:
		group = Group2D(Offset2D(100, 50), (_Rectangle(), ))
		port =  Port("in", Offset2D(-10, 5), marker=_Marker(), parent=group)
		other = group.Copy()
		deep =  deepcopy(group)

		self.assertIsNot(port, other.Ports["in"])
		self.assertIs(other, other.Ports["in"].Parent)
		self.assertTupleEqual((90, 55), other.Ports["in"].AbsolutePosition.ToTuple())
		self.assertIs(deep, deep.Ports["in"].Parent)
		self.assertIsNot(port.Marker, deep.Ports["in"].Marker)


class Decorations(Testcase):
	def test_Port(self) -> None:
		"""A port is a decoration of its shape or group."""
		port = Port("east", Offset2D(40, 10))

		self.assertIsInstance(port, Decoration)
		self.assertIs(port, port._ChildFrame)

	def test_Decoration(self) -> None:
		with self.assertRaises(AbstractClassError):
			_ = Decoration("east")

	def test_ParentReadOnly(self) -> None:
		"""The read-only parent of a decoration names its kind in the note."""
		port = Port("east", Offset2D(40, 10), parent=_Rectangle())

		with self.assertRaises(TypeError) as context:
			port.Parent = None

		self.assertEqual("The parent of a 'pyTooling.Cartesian2D.Shapes.Port' is read-only.", str(context.exception))
		self.assertListEqual(
			["Got type 'NoneType'.", "A port is added to a shape or group, when it's created with it as parent."],
			context.exception.__notes__
		)


class Representations(Testcase):
	def test_Repr(self) -> None:
		self.assertEqual("Port('east', Offset2D(40, 10))", repr(Port("east", Offset2D(40, 10))))

	def test_Str(self) -> None:
		self.assertEqual("Port east at (40, 10)", str(Port("east", Offset2D(40, 10))))
