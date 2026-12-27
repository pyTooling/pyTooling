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
Unit tests for :class:`pyTooling.Cartesian2D.Shapes.Label` - labels of shapes and groups.
"""
from copy                          import copy, deepcopy
from math                          import sqrt

from pyTooling.Cartesian2D         import Point2D, Offset2D, Line2D, LineSegment2D, AlreadyOwnedError, \
                                          DuplicateLabelError
from pyTooling.Cartesian2D.Shapes  import Decoration, Label, AreaLabel, AreaLabelPlacement, PathLabel, \
                                          PathLabelPlacement, PathPosition, PathPositionOfPath, PathPositionOfSegment, \
                                          PathPositionAtBend, Polygon, Rectangle, Circle, Path, Polyline
from pyTooling.Cartesian2D.Groups  import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing import TextAlignment, VerticalAnchor, Text, Rectangle as DrawableRectangle
from pyTooling.Exceptions          import InvalidOperationError
from pyTooling.MetaClasses         import AbstractClassError
from pyTooling.Testing             import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def _Rectangle(**kwargs) -> Rectangle:
	return Rectangle(Point2D(0, 0), Point2D(0, 20), Point2D(40, 20), Point2D(40, 0), **kwargs)


def _Text(content: str = "ab", x: float = 0, y: float = 0) -> Text:
	"""A text of 10 points: 6 points per character wide, 10 points high."""
	return Text(Point2D(x, y), content)


class Placements(Testcase):
	def test_Inside(self) -> None:
		inside = [placement for placement in AreaLabelPlacement if placement.Outward == -1]

		self.assertEqual(9, len(inside))
		self.assertIs(AreaLabelPlacement.TopLeft, inside[0])
		self.assertIs(AreaLabelPlacement.BottomRight, inside[-1])

	def test_Outside(self) -> None:
		outside = [placement for placement in AreaLabelPlacement if placement.Outward == 1]

		self.assertEqual(8, len(outside))
		self.assertIs(AreaLabelPlacement.OutsideTopLeft, outside[0])
		self.assertIs(AreaLabelPlacement.OutsideBottomRight, outside[-1])

	def test_Free(self) -> None:
		free = [placement for placement in AreaLabelPlacement if placement.Outward == 0]

		self.assertListEqual([AreaLabelPlacement.Free], free)

	def test_Sides(self) -> None:
		self.assertEqual(-1, AreaLabelPlacement.TopLeft.Horizontal)
		self.assertEqual(1, AreaLabelPlacement.TopLeft.Vertical)
		self.assertEqual(1, AreaLabelPlacement.OutsideBottomRight.Horizontal)
		self.assertEqual(-1, AreaLabelPlacement.OutsideBottomRight.Vertical)
		self.assertEqual(0, AreaLabelPlacement.Center.Horizontal)
		self.assertEqual(0, AreaLabelPlacement.Center.Vertical)


class Instantiation(Testcase):
	def test_AreaLabel(self) -> None:
		text =  _Text()
		label = AreaLabel("name", text)

		self.assertEqual("name", label.ID)
		self.assertIs(text, label.Text)
		self.assertIs(label, text.Parent)
		self.assertIs(label, text.Frame)
		self.assertIs(AreaLabelPlacement.Center, label.Placement)
		self.assertEqual(0, label.Margin)
		self.assertEqual(0, label.Rotation)
		self.assertEqual(Offset2D(0, 0), label.Offset)
		self.assertIsNone(label.Parent)
		self.assertIsNone(label.Frame)
		self.assertTupleEqual((0, 0), label.Position.ToTuple())
		self.assertIs(TextAlignment.Center, text.Alignment)
		self.assertIs(VerticalAnchor.Middle, text.Anchor)

	def test_AreaLabel_Options(self) -> None:
		label = AreaLabel("name", _Text(x=5, y=3), AreaLabelPlacement.OutsideTop, margin=2, rotation=-90)

		self.assertIs(AreaLabelPlacement.OutsideTop, label.Placement)
		self.assertEqual(2, label.Margin)
		self.assertEqual(270, label.Rotation)
		self.assertEqual(Offset2D(5, 3), label.Offset)

	def test_AreaLabel_Parent(self) -> None:
		rectangle = _Rectangle()
		label =     AreaLabel("name", _Text(), parent=rectangle)

		self.assertIs(rectangle, label.Parent)
		self.assertDictEqual({"name": label}, rectangle.Labels)

	def test_Label(self) -> None:
		with self.assertRaises(AbstractClassError):
			_ = Label("name", _Text())

	def test_Alignment_Inside(self) -> None:
		expected = {
			AreaLabelPlacement.TopLeft:     (TextAlignment.Left,   VerticalAnchor.Top),
			AreaLabelPlacement.Top:         (TextAlignment.Center, VerticalAnchor.Top),
			AreaLabelPlacement.TopRight:    (TextAlignment.Right,  VerticalAnchor.Top),
			AreaLabelPlacement.Left:        (TextAlignment.Left,   VerticalAnchor.Middle),
			AreaLabelPlacement.Center:      (TextAlignment.Center, VerticalAnchor.Middle),
			AreaLabelPlacement.Right:       (TextAlignment.Right,  VerticalAnchor.Middle),
			AreaLabelPlacement.BottomLeft:  (TextAlignment.Left,   VerticalAnchor.Bottom),
			AreaLabelPlacement.Bottom:      (TextAlignment.Center, VerticalAnchor.Bottom),
			AreaLabelPlacement.BottomRight: (TextAlignment.Right,  VerticalAnchor.Bottom)
		}
		for placement, (alignment, anchor) in expected.items():
			with self.subTest(placement=placement):
				text = AreaLabel("name", _Text(), placement).Text

				self.assertIs(alignment, text.Alignment)
				self.assertIs(anchor, text.Anchor)

	def test_Alignment_Outside(self) -> None:
		expected = {
			AreaLabelPlacement.OutsideTopLeft:     (TextAlignment.Right,  VerticalAnchor.Bottom),
			AreaLabelPlacement.OutsideTop:         (TextAlignment.Center, VerticalAnchor.Bottom),
			AreaLabelPlacement.OutsideTopRight:    (TextAlignment.Left,   VerticalAnchor.Bottom),
			AreaLabelPlacement.OutsideLeft:        (TextAlignment.Right,  VerticalAnchor.Middle),
			AreaLabelPlacement.OutsideRight:       (TextAlignment.Left,   VerticalAnchor.Middle),
			AreaLabelPlacement.OutsideBottomLeft:  (TextAlignment.Right,  VerticalAnchor.Top),
			AreaLabelPlacement.OutsideBottom:      (TextAlignment.Center, VerticalAnchor.Top),
			AreaLabelPlacement.OutsideBottomRight: (TextAlignment.Left,   VerticalAnchor.Top)
		}
		for placement, (alignment, anchor) in expected.items():
			with self.subTest(placement=placement):
				text = AreaLabel("name", _Text(), placement).Text

				self.assertIs(alignment, text.Alignment)
				self.assertIs(anchor, text.Anchor)

	def test_Alignment_Free(self) -> None:
		text = Text(Point2D(0, 0), "ab", alignment=TextAlignment.Right, anchor=VerticalAnchor.Top)
		_ =    AreaLabel("name", text, AreaLabelPlacement.Free)

		self.assertIs(TextAlignment.Right, text.Alignment)
		self.assertIs(VerticalAnchor.Top, text.Anchor)

	def test_LabelIDNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = AreaLabel(None, _Text())

		self.assertEqual("Parameter 'labelID' is None.", str(context.exception))

	def test_LabelIDList(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = AreaLabel(["name"], _Text())

		self.assertEqual("Parameter 'labelID' is not hashable.", str(context.exception))
		self.assertListEqual(["Got type 'list'."], context.exception.__notes__)

	def test_TextNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = AreaLabel("name", None)

		self.assertEqual("Parameter 'text' is None.", str(context.exception))

	def test_TextStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = AreaLabel("name", "ab")

		self.assertEqual("Parameter 'text' is not of type 'Text'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_TextOwned(self) -> None:
		canvas = Canvas2D()
		text =   Text(Point2D(0, 0), "ab", parent=canvas)

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = AreaLabel("name", text)

		self.assertEqual("Element is owned by another element already.", str(context.exception))
		self.assertListEqual([f"Got {text!r} owned by {canvas!r}."], context.exception.__notes__)
		self.assertEqual("Parameter 'text' belongs to another element.", str(context.exception.__cause__))

	def test_TextOfLabel(self) -> None:
		text = _Text()
		_ =    AreaLabel("name", text)

		with self.assertRaises(AlreadyOwnedError):
			_ = AreaLabel("other", text)

	def test_PlacementNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = AreaLabel("name", _Text(), None)

		self.assertEqual("Parameter 'placement' is None.", str(context.exception))

	def test_PlacementStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = AreaLabel("name", _Text(), "Center")

		self.assertEqual("Parameter 'placement' is not of type 'AreaLabelPlacement'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_MarginNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = AreaLabel("name", _Text(), margin=None)

		self.assertEqual("Parameter 'margin' is None.", str(context.exception))

	def test_MarginStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = AreaLabel("name", _Text(), margin="2")

		self.assertEqual("Parameter 'margin' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_MarginNegative(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = AreaLabel("name", _Text(), margin=-1)

		self.assertEqual("Parameter 'margin' is negative.", str(context.exception))
		self.assertListEqual(["Got value '-1'."], context.exception.__notes__)

	def test_RotationNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = AreaLabel("name", _Text(), rotation=None)

		self.assertEqual("Parameter 'rotation' is None.", str(context.exception))

	def test_RotationStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = AreaLabel("name", _Text(), rotation="90")

		self.assertEqual("Parameter 'rotation' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_ParentCanvas(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = AreaLabel("name", _Text(), parent=Canvas2D())

		self.assertEqual("Parameter 'parent' is not of type 'Shape' or 'Group2D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Groups.Canvas2D'."], context.exception.__notes__)

	def test_ParentDuplicateID(self) -> None:
		rectangle = _Rectangle()
		_ =         AreaLabel("name", _Text(), parent=rectangle)

		with self.assertRaises(DuplicateLabelError) as context:
			_ = AreaLabel("name", _Text(), parent=rectangle)

		self.assertEqual("Element has a label with this ID already.", str(context.exception))
		self.assertListEqual(["Got ID 'name'."], context.exception.__notes__)
		self.assertEqual("Parameter 'parent' has a label with the same ID.", str(context.exception.__cause__))

	def test_ParentReadOnly(self) -> None:
		label = AreaLabel("name", _Text())

		with self.assertRaises(TypeError) as context:
			label.Parent = _Rectangle()

		self.assertEqual("The parent of a 'pyTooling.Cartesian2D.Shapes.AreaLabel' is read-only.", str(context.exception))
		self.assertListEqual(
			[
				"Got type 'pyTooling.Cartesian2D.Shapes.Rectangle'.",
				"A label is added to a shape or group, when it's created with it as parent."
			],
			context.exception.__notes__
		)

	def test_TextParentReadOnly(self) -> None:
		label = AreaLabel("name", _Text())

		with self.assertRaises(AlreadyOwnedError):
			label.Text.Parent = Canvas2D()


class ShapeLabels(Testcase):
	def test_NoLabels(self) -> None:
		self.assertIsNone(_Rectangle().Labels)

	def test_Parent(self) -> None:
		rectangle = _Rectangle()
		first =     AreaLabel("first", _Text("a"), parent=rectangle)
		second =    AreaLabel("second", _Text("b"), AreaLabelPlacement.OutsideTop, parent=rectangle)

		self.assertListEqual([first, second], list(rectangle.Labels.values()))
		self.assertIs(rectangle, first.Parent)

	def test_LabelsParameter(self) -> None:
		first =     AreaLabel("first", _Text("a"))
		second =    AreaLabel("second", _Text("b"), AreaLabelPlacement.OutsideTop)
		rectangle = _Rectangle(labels=(first, second))

		self.assertDictEqual({"first": first, "second": second}, rectangle.Labels)
		self.assertIs(rectangle, first.Parent)
		self.assertIs(rectangle, second.Parent)

	def test_EmptyLabels(self) -> None:
		self.assertIsNone(_Rectangle(labels=()).Labels)

	def test_LabelsElement(self) -> None:
		"""An element iterates its key-value-pairs, so it isn't an iterable of elements."""
		with self.assertRaises(TypeError) as context:
			_ = _Rectangle(labels=_Rectangle())

		self.assertEqual("Parameter 'labels' is a single element, not an iterable of elements.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Shapes.Rectangle'."], context.exception.__notes__)

	def test_LabelsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = _Rectangle(labels=1)

		self.assertEqual("Parameter 'labels' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_LabelsElementNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = _Rectangle(labels=(None, ))

		self.assertEqual("An element of parameter 'labels' is None.", str(context.exception))

	def test_LabelsElementText(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = _Rectangle(labels=(_Text(), ))

		self.assertEqual("An element of parameter 'labels' is not of type 'Label'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Drawing.Text'."], context.exception.__notes__)

	def test_LabelsElementOwned(self) -> None:
		owner = _Rectangle()
		label = AreaLabel("owned", _Text(), parent=owner)

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = _Rectangle(labels=(label, ))

		self.assertEqual("Label is owned by another element already.", str(context.exception))
		self.assertListEqual([f"Got {label!r} owned by {owner!r}."], context.exception.__notes__)

	def test_LabelsDuplicateID(self) -> None:
		with self.assertRaises(DuplicateLabelError) as context:
			_ = _Rectangle(labels=(AreaLabel("name", _Text("a")), AreaLabel("name", _Text("b"))))

		self.assertEqual("Element has a label with this ID already.", str(context.exception))
		self.assertListEqual(["Got ID 'name'."], context.exception.__notes__)
		self.assertEqual("Two elements of parameter 'labels' have the same ID.", str(context.exception.__cause__))

	def test_Drawable(self) -> None:
		label =     AreaLabel("name", _Text())
		rectangle = DrawableRectangle(Point2D(0, 0), Point2D(0, 20), Point2D(40, 20), Point2D(40, 0), labels=(label, ))

		self.assertIs(rectangle, label.Parent)

	def test_CircleFromPoints(self) -> None:
		label =  AreaLabel("name", _Text())
		circle = Circle.FromPoints((Point2D(0, 0), Point2D(10, 0), Point2D(5, 5)), labels=(label, ))

		self.assertIs(circle, label.Parent)


class GroupLabels(Testcase):
	def test_NoLabels(self) -> None:
		self.assertIsNone(Group2D().Labels)

	def test_LabelsParameter(self) -> None:
		first =  AreaLabel("first", _Text("a"))
		second = AreaLabel("second", _Text("b"), AreaLabelPlacement.OutsideTop)
		group =  Group2D(labels=(first, second))

		self.assertDictEqual({"first": first, "second": second}, group.Labels)
		self.assertIs(group, first.Parent)
		self.assertIs(group, second.Parent)

	def test_LabelsAndParent(self) -> None:
		first =  AreaLabel("first", _Text("a"))
		group =  Group2D(labels=(first, ))
		second = AreaLabel("second", _Text("b"), parent=group)

		self.assertListEqual([first, second], list(group.Labels.values()))

	def test_EmptyLabels(self) -> None:
		self.assertIsNone(Group2D(labels=()).Labels)

	def test_LabelsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Group2D(labels=1)

		self.assertEqual("Parameter 'labels' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_LabelsElementNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Group2D(labels=(None, ))

		self.assertEqual("An element of parameter 'labels' is None.", str(context.exception))

	def test_LabelsElementText(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Group2D(labels=(_Text(), ))

		self.assertEqual("An element of parameter 'labels' is not of type 'Label'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Drawing.Text'."], context.exception.__notes__)

	def test_LabelsElementOwned(self) -> None:
		owner = _Rectangle()
		label = AreaLabel("owned", _Text(), parent=owner)
		free =  AreaLabel("free", _Text())

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = Group2D(labels=(free, label))

		self.assertEqual("Label is owned by another element already.", str(context.exception))
		self.assertListEqual([f"Got {label!r} owned by {owner!r}."], context.exception.__notes__)
		self.assertEqual(
			"An element of parameter 'labels' belongs to another shape or group.",
			str(context.exception.__cause__)
		)
		self.assertIsNone(free.Parent)

	def test_LabelsDuplicateID(self) -> None:
		first = AreaLabel("name", _Text("a"))

		with self.assertRaises(DuplicateLabelError) as context:
			_ = Group2D(labels=(first, AreaLabel("name", _Text("b"))))

		self.assertEqual("Element has a label with this ID already.", str(context.exception))
		self.assertListEqual(["Got ID 'name'."], context.exception.__notes__)
		self.assertEqual("Two elements of parameter 'labels' have the same ID.", str(context.exception.__cause__))
		self.assertIsNone(first.Parent)


class Positions(Testcase):
	def test_Rectangle_Inside(self) -> None:
		expected = {
			AreaLabelPlacement.TopLeft:     (2, 18),
			AreaLabelPlacement.Top:         (20, 18),
			AreaLabelPlacement.TopRight:    (38, 18),
			AreaLabelPlacement.Left:        (2, 10),
			AreaLabelPlacement.Center:      (20, 10),
			AreaLabelPlacement.Right:       (38, 10),
			AreaLabelPlacement.BottomLeft:  (2, 2),
			AreaLabelPlacement.Bottom:      (20, 2),
			AreaLabelPlacement.BottomRight: (38, 2)
		}
		rectangle = _Rectangle()
		for placement, position in expected.items():
			with self.subTest(placement=placement):
				label = AreaLabel(placement.name, _Text(), placement, margin=2, parent=rectangle)

				self.assertTupleEqual(position, label.Position.ToTuple())

	def test_Rectangle_Outside(self) -> None:
		expected = {
			AreaLabelPlacement.OutsideTopLeft:     (-2, 22),
			AreaLabelPlacement.OutsideTop:         (20, 22),
			AreaLabelPlacement.OutsideTopRight:    (42, 22),
			AreaLabelPlacement.OutsideLeft:        (-2, 10),
			AreaLabelPlacement.OutsideRight:       (42, 10),
			AreaLabelPlacement.OutsideBottomLeft:  (-2, -2),
			AreaLabelPlacement.OutsideBottom:      (20, -2),
			AreaLabelPlacement.OutsideBottomRight: (42, -2)
		}
		rectangle = _Rectangle()
		for placement, position in expected.items():
			with self.subTest(placement=placement):
				label = AreaLabel(placement.name, _Text(), placement, margin=2, parent=rectangle)

				self.assertTupleEqual(position, label.Position.ToTuple())

	def test_Rectangle_Free(self) -> None:
		label = AreaLabel("name", _Text(x=5, y=3), AreaLabelPlacement.Free, parent=_Rectangle())

		self.assertTupleEqual((0, 0), label.Position.ToTuple())
		self.assertEqual(Offset2D(5, 3), label.Offset)

	def test_Rectangle_Down(self) -> None:
		"""Top is the smallest y-coordinate on a canvas with the y-axis pointing down."""
		canvas =    Canvas2D(YAxisDirection.Down)
		rectangle = _Rectangle(parent=canvas)
		top =       AreaLabel("top", _Text(), AreaLabelPlacement.TopLeft, margin=2, parent=rectangle)
		above =     AreaLabel("above", _Text(), AreaLabelPlacement.OutsideTop, margin=2, parent=rectangle)

		self.assertTupleEqual((2, 2), top.Position.ToTuple())
		self.assertTupleEqual((20, -2), above.Position.ToTuple())

	def test_Rectangle_Rotation(self) -> None:
		"""A label turned by 90 degrees: its top left is the rectangle's bottom left corner (y-axis up)."""
		label = AreaLabel("name", _Text(), AreaLabelPlacement.TopLeft, margin=2, rotation=90, parent=_Rectangle())

		position = label.Position
		self.assertAlmostEqual(2, position.X)
		self.assertAlmostEqual(2, position.Y)

	def test_Circle(self) -> None:
		circle = Circle(Point2D(10, 10), 5)
		top =    AreaLabel("top", _Text(), AreaLabelPlacement.Top, margin=1, parent=circle)
		right =  AreaLabel("right", _Text(), AreaLabelPlacement.OutsideRight, margin=1, parent=circle)
		free =   AreaLabel("free", _Text(), AreaLabelPlacement.Free, parent=circle)

		self.assertTupleEqual((10, 14), top.Position.ToTuple())
		self.assertTupleEqual((16, 10), right.Position.ToTuple())
		self.assertTupleEqual((10, 10), free.Position.ToTuple())

	def test_Group(self) -> None:
		"""A group's labels are in its children's coordinates, like its ports."""
		group =  Group2D(Offset2D(100, 50), (_Rectangle(), ))
		center = AreaLabel("center", _Text(), parent=group)
		below =  AreaLabel("below", _Text(), AreaLabelPlacement.OutsideBottom, margin=2, parent=group)
		free =   AreaLabel("free", _Text(x=5), AreaLabelPlacement.Free, parent=group)

		self.assertTupleEqual((20, 10), center.Position.ToTuple())
		self.assertTupleEqual((20, -2), below.Position.ToTuple())
		self.assertTupleEqual((0, 0), free.Position.ToTuple())
		self.assertIs(group, center.Frame)

	def test_Group_Rotated(self) -> None:
		"""A rotated group turns its labels with its children."""
		group = Group2D(Offset2D(100, 50), (_Rectangle(), ), rotation=90)
		top =   AreaLabel("top", _Text(), AreaLabelPlacement.OutsideTop, parent=group)

		self.assertTupleEqual((20, 20), top.Position.ToTuple())
		self.assertEqual(Offset2D(80, 70), top.AbsoluteOffset)
		self.assertEqual(90, top.AbsoluteRotation)

	def test_AbsoluteOffset(self) -> None:
		group = Group2D(Offset2D(100, 50), rotation=90)
		label = AreaLabel("name", _Text(), parent=_Rectangle(parent=group))

		self.assertEqual(Offset2D(90, 70), label.AbsoluteOffset)
		self.assertEqual(90, label.AbsoluteRotation)
		self.assertEqual(Offset2D(20, 10), AreaLabel("name", _Text(), parent=_Rectangle()).AbsoluteOffset)
		self.assertEqual(0, AreaLabel("name", _Text()).AbsoluteRotation)

	def test_BoundingBox(self) -> None:
		label = AreaLabel("name", _Text(), parent=_Rectangle())

		self.assertTupleEqual((14, 5, 26, 15), label.BoundingBox.ToTuple())

	def test_Move(self) -> None:
		rectangle = _Rectangle()
		label =     AreaLabel("name", _Text(), parent=rectangle)

		rectangle.Move(Offset2D(10, 5))

		self.assertTupleEqual((30, 15), label.Position.ToTuple())


class Transformations(Testcase):
	def test_MirrorX(self) -> None:
		rectangle = _Rectangle()
		label =     AreaLabel("name", _Text(), AreaLabelPlacement.TopLeft, margin=2, parent=rectangle)

		rectangle.MirrorX()

		self.assertIs(AreaLabelPlacement.TopRight, label.Placement)
		self.assertIs(TextAlignment.Right, label.Text.Alignment)
		self.assertTupleEqual((38, 18), label.Position.ToTuple())

	def test_MirrorX_Free(self) -> None:
		rectangle = _Rectangle()
		label =     AreaLabel("name", _Text(x=5, y=3), AreaLabelPlacement.Free, parent=rectangle)

		rectangle.MirrorX()

		self.assertIs(AreaLabelPlacement.Free, label.Placement)
		self.assertIs(TextAlignment.Right, label.Text.Alignment)
		self.assertEqual(Offset2D(-5, 3), label.Offset)
		self.assertTupleEqual((40, 0), label.Position.ToTuple())

	def test_MirrorX_Rotation(self) -> None:
		"""The label's rotation is negated; the glyph angle is the text's own."""
		label = AreaLabel("name", _Text(), rotation=30, parent=_Rectangle())

		label.Parent.MirrorX()

		self.assertEqual(330, label.Rotation)
		self.assertEqual(0, label.Text.Rotation)

	def test_MirrorY(self) -> None:
		"""The placement and the anchor stay, like for 'Text.FlipY()'; the rotation is negated."""
		rectangle = _Rectangle()
		top =       AreaLabel("top", _Text(), AreaLabelPlacement.TopLeft, rotation=30, parent=rectangle)
		free =      AreaLabel("free", _Text(x=5, y=3), AreaLabelPlacement.Free, parent=rectangle)

		rectangle.MirrorY()

		self.assertIs(AreaLabelPlacement.TopLeft, top.Placement)
		self.assertIs(VerticalAnchor.Top, top.Text.Anchor)
		self.assertEqual(330, top.Rotation)
		self.assertEqual(Offset2D(5, -3), free.Offset)

	def test_MirrorAt_Vertical(self) -> None:
		rectangle = _Rectangle()
		label =     AreaLabel("name", _Text(), AreaLabelPlacement.Left, parent=rectangle)

		rectangle.MirrorAt(Line2D.FromPoints(Point2D(0, 0), Point2D(0, 1)))

		self.assertIs(AreaLabelPlacement.Right, label.Placement)

	def test_MirrorAt_Oblique(self) -> None:
		"""At the diagonal (direction 45 degrees), an angle r becomes 90 - r."""
		rectangle = _Rectangle()
		left =      AreaLabel("left", _Text(), AreaLabelPlacement.Left, rotation=30, parent=rectangle)
		free =      AreaLabel("free", _Text(x=5), AreaLabelPlacement.Free, parent=rectangle)

		rectangle.MirrorAt(Line2D.FromPoints(Point2D(0, 0), Point2D(1, 1)))

		self.assertIs(AreaLabelPlacement.Left, left.Placement)
		self.assertAlmostEqual(60, left.Rotation)
		self.assertAlmostEqual(90, left.Text.Rotation)
		self.assertAlmostEqual(0, free.Offset.XOffset)
		self.assertAlmostEqual(5, free.Offset.YOffset)

	def test_Rotate(self) -> None:
		"""The label turns with the rectangle: placement, offset and glyphs."""
		rectangle = _Rectangle()
		top =       AreaLabel("top", _Text(), AreaLabelPlacement.TopLeft, margin=2, parent=rectangle)
		free =      AreaLabel("free", _Text(x=5, y=3), AreaLabelPlacement.Free, parent=rectangle)

		rectangle.Rotate(90, Point2D(0, 0))

		self.assertTupleEqual((-18, 2), top.Position.ToTuple())
		self.assertEqual(90, top.Rotation)
		self.assertEqual(90, top.Text.Rotation)
		self.assertEqual(Offset2D(-3, 5), free.Offset)
		self.assertTupleEqual((0, 0), free.Position.ToTuple())

	def test_Rotate_Group(self) -> None:
		"""A rotated group keeps its labels' coordinates; they turn with its children."""
		group = Group2D(Offset2D(10, 0), (_Rectangle(), ))
		free =  AreaLabel("free", _Text(x=5), AreaLabelPlacement.Free, parent=group)

		group.Rotate(90, Point2D(0, 0))

		self.assertEqual(0, free.Rotation)
		self.assertEqual(Offset2D(5, 0), free.Offset)
		self.assertEqual(90, free.AbsoluteRotation)

	def test_MirrorX_Group(self) -> None:
		group = Group2D(Offset2D(10, 0), (_Rectangle(), ))
		label = AreaLabel("name", _Text(), AreaLabelPlacement.OutsideLeft, parent=group)

		group.MirrorX()

		self.assertIs(AreaLabelPlacement.OutsideRight, label.Placement)

	def test_MirrorY_Group(self) -> None:
		group = Group2D(Offset2D(10, 0), (_Rectangle(), ))
		label = AreaLabel("name", _Text(x=5, y=3), AreaLabelPlacement.Free, parent=group)

		group.MirrorY()

		self.assertEqual(Offset2D(5, -3), label.Offset)

	def test_MirrorAt_Group(self) -> None:
		group = Group2D(Offset2D(10, 0), (_Rectangle(), ))
		label = AreaLabel("name", _Text(x=5), AreaLabelPlacement.Free, parent=group)

		group.MirrorAt(Line2D.FromPoints(Point2D(0, 0), Point2D(1, 1)))

		self.assertAlmostEqual(5, label.Offset.YOffset)

	def test_CanvasMirror(self) -> None:
		"""The label stays on top of the drawing."""
		canvas =    Canvas2D()
		rectangle = _Rectangle(parent=canvas)
		label =     AreaLabel("name", _Text(), AreaLabelPlacement.Top, parent=rectangle)

		canvas.Mirror()

		self.assertIs(AreaLabelPlacement.Top, label.Placement)
		self.assertTupleEqual((20, -20), label.Position.ToTuple())

	def test_Mirrorable(self) -> None:
		"""A label's text doesn't block mirroring the shape or group."""
		rectangle = _Rectangle()
		_ =         AreaLabel("name", _Text(), parent=rectangle)
		group =     Group2D(children=(rectangle, ), labels=(AreaLabel("name", _Text()), ))

		group.MirrorX()


class Copies(Testcase):
	def test_Label_Copy(self) -> None:
		label = AreaLabel("name", _Text(x=5), AreaLabelPlacement.OutsideTop, margin=2, rotation=30, parent=_Rectangle())

		for duplicate in (label.Copy(), copy(label), deepcopy(label)):
			with self.subTest(duplicate=duplicate):
				self.assertIsNone(duplicate.Parent)
				self.assertEqual("name", duplicate.ID)
				self.assertIsNot(label.Text, duplicate.Text)
				self.assertIs(duplicate, duplicate.Text.Parent)
				self.assertEqual("ab", duplicate.Text.Content)
				self.assertEqual(Offset2D(5, 0), duplicate.Offset)
				self.assertIs(AreaLabelPlacement.OutsideTop, duplicate.Placement)
				self.assertEqual(2, duplicate.Margin)
				self.assertEqual(30, duplicate.Rotation)

	def test_Shape_Copy(self) -> None:
		label =     AreaLabel("name", _Text(), AreaLabelPlacement.OutsideTop)
		rectangle = _Rectangle(labels=(label, ))

		for duplicate in (rectangle.Copy(), copy(rectangle), deepcopy(rectangle)):
			with self.subTest(duplicate=duplicate):
				self.assertListEqual(["name"], list(duplicate.Labels))
				self.assertIsNot(label, duplicate.Labels["name"])
				self.assertIs(duplicate, duplicate.Labels["name"].Parent)
				self.assertIs(AreaLabelPlacement.OutsideTop, duplicate.Labels["name"].Placement)

	def test_Shape_CopyWithoutLabels(self) -> None:
		self.assertIsNone(_Rectangle().Copy().Labels)

	def test_Conversions(self) -> None:
		polygon =  Polygon((Point2D(0, 0), Point2D(10, 0), Point2D(10, 10)), labels=(AreaLabel("name", _Text()), ))
		polyline = polygon.ToPolyline()

		self.assertListEqual(["name"], list(polyline.Labels))
		self.assertIs(polyline, polyline.Labels["name"].Parent)

	def test_Drawable_Copy(self) -> None:
		label =     AreaLabel("name", _Text())
		rectangle = DrawableRectangle(Point2D(0, 0), Point2D(0, 20), Point2D(40, 20), Point2D(40, 0), labels=(label, ))

		self.assertListEqual(["name"], list(rectangle.Copy().Labels))
		self.assertListEqual(["name"], list(deepcopy(rectangle).Labels))

	def test_Group_Copy(self) -> None:
		group = Group2D(Offset2D(100, 50), (_Rectangle(), ), labels=(AreaLabel("name", _Text()), ))

		for duplicate in (group.Copy(), deepcopy(group)):
			with self.subTest(duplicate=duplicate):
				self.assertListEqual(["name"], list(duplicate.Labels))
				self.assertIs(duplicate, duplicate.Labels["name"].Parent)
				self.assertIsNot(group.Labels["name"], duplicate.Labels["name"])


class DecoratedBoundingBoxes(Testcase):
	def test_WithoutLabels(self) -> None:
		rectangle = _Rectangle()

		self.assertEqual(rectangle.BoundingBox, rectangle.DecoratedBoundingBox)

	def test_Shape(self) -> None:
		rectangle = _Rectangle()
		_ =         AreaLabel("name", _Text(), AreaLabelPlacement.OutsideRight, margin=2, parent=rectangle)

		self.assertTupleEqual((0, 0, 40, 20), rectangle.BoundingBox.ToTuple())
		self.assertTupleEqual((0, 0, 54, 20), rectangle.DecoratedBoundingBox.ToTuple())

	def test_Shape_InRotatedGroup(self) -> None:
		group = Group2D(rotation=90)
		_ =     AreaLabel("name", _Text(), AreaLabelPlacement.OutsideRight, margin=2, parent=_Rectangle(parent=group))

		box = group.DecoratedBoundingBox
		self.assertAlmostEqual(-20, box.MinX)
		self.assertAlmostEqual(54, box.MaxY)

	def test_Group(self) -> None:
		group = Group2D(Offset2D(100, 50), (_Rectangle(), ))
		_ =     AreaLabel("name", _Text(), AreaLabelPlacement.OutsideTop, parent=group)

		self.assertTupleEqual((100, 50, 140, 80), group.DecoratedBoundingBox.ToTuple())

	def test_Group_Rotated(self) -> None:
		"""The label turns with the group: its box is left of the rotated rectangle."""
		group = Group2D(Offset2D(100, 50), (_Rectangle(), ), rotation=90)
		_ =     AreaLabel("name", _Text(), AreaLabelPlacement.OutsideTop, parent=group)

		box = group.DecoratedBoundingBox
		self.assertAlmostEqual(70, box.MinX)
		self.assertAlmostEqual(90, box.MaxY)

	def test_Canvas(self) -> None:
		canvas = Canvas2D()
		_ =      AreaLabel("name", _Text(), AreaLabelPlacement.OutsideBottom, parent=_Rectangle(parent=canvas))

		self.assertTupleEqual((0, -10, 40, 20), canvas.DecoratedBoundingBox.ToTuple())

	def test_Absolute(self) -> None:
		group = Group2D(Offset2D(100, 50))
		_ =     AreaLabel("name", _Text(), AreaLabelPlacement.OutsideBottom, parent=_Rectangle(parent=group))

		self.assertTupleEqual((100, 40, 140, 70), group.Children[0].AbsoluteDecoratedBoundingBox.ToTuple())


class Decorations(Testcase):
	def test_AreaLabel(self) -> None:
		"""A label is a decoration of its shape or group, like a port."""
		label = AreaLabel("name", _Text())

		self.assertIsInstance(label, Decoration)
		self.assertIs(label, label._ChildFrame)


class Representations(Testcase):
	def test_Repr(self) -> None:
		label = AreaLabel("name", _Text(), AreaLabelPlacement.OutsideTop)

		self.assertEqual("AreaLabel('name', 'ab', AreaLabelPlacement.OutsideTop)", repr(label))

	def test_Str(self) -> None:
		self.assertEqual("ab", str(AreaLabel("name", _Text())))


def _Polyline(**kwargs) -> Polyline:
	"""A polyline of a long segment (20) to the right and a short one (10) upwards."""
	return Polyline((Point2D(0, 0), Point2D(20, 0), Point2D(20, 10)), **kwargs)


class PathPositions(Testcase):
	def test_OfPath(self) -> None:
		position = PathPosition.OfPath(0.25)

		self.assertIs(PathPositionOfPath, type(position))
		self.assertEqual(0.25, position.Fraction)

	def test_OfSegment(self) -> None:
		position = PathPosition.OfSegment(2, 0.5)

		self.assertIs(PathPositionOfSegment, type(position))
		self.assertEqual(2, position.Segment)
		self.assertEqual(0.5, position.Fraction)

	def test_AtBend(self) -> None:
		position = PathPosition.AtBend(1)

		self.assertIs(PathPositionAtBend, type(position))
		self.assertEqual(1, position.Bend)

	def test_Constants(self) -> None:
		self.assertEqual(PathPositionOfPath(0), PathPosition.Start)
		self.assertEqual(PathPositionOfPath(0.5), PathPosition.Center)
		self.assertEqual(PathPositionOfPath(1), PathPosition.End)

	def test_PathPosition(self) -> None:
		with self.assertRaises(AbstractClassError):
			_ = PathPosition()

	def test_Equality(self) -> None:
		self.assertEqual(PathPositionOfSegment(1, 0.5), PathPositionOfSegment(1, 0.5))
		self.assertNotEqual(PathPositionOfSegment(0, 0.5), PathPositionOfPath(0.5))
		self.assertNotEqual(PathPositionAtBend(1), PathPositionOfSegment(1, 0))
		self.assertEqual(hash(PathPositionAtBend(1)), hash(PathPositionAtBend(1)))

	def test_EqualityInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = PathPosition.Start == 0

		self.assertEqual("Second operand is not supported by == operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'int'.", "Supported types for second operand: PathPosition"],
			context.exception.__notes__
		)

	def test_InequalityInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = PathPosition.Start != 0

		self.assertEqual("Second operand is not supported by != operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'int'.", "Supported types for second operand: PathPosition"],
			context.exception.__notes__
		)

	def test_PathFraction_FractionNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = PathPositionOfPath(None)

		self.assertEqual("Parameter 'fraction' is None.", str(context.exception))

	def test_PathFraction_FractionStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = PathPositionOfPath("0.5")

		self.assertEqual("Parameter 'fraction' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_PathFraction_FractionRange(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = PathPosition.OfPath(1.5)

		self.assertEqual("Parameter 'fraction' is out of range 0..1.", str(context.exception))
		self.assertListEqual(["Got value '1.5'."], context.exception.__notes__)

	def test_SegmentFraction_SegmentNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = PathPositionOfSegment(None, 0.5)

		self.assertEqual("Parameter 'segment' is None.", str(context.exception))

	def test_SegmentFraction_SegmentFloat(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = PathPositionOfSegment(1.0, 0.5)

		self.assertEqual("Parameter 'segment' is not of type 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'float'."], context.exception.__notes__)

	def test_SegmentFraction_SegmentBool(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = PathPositionOfSegment(True, 0.5)

		self.assertEqual("Parameter 'segment' is not of type 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'bool'."], context.exception.__notes__)

	def test_SegmentFraction_SegmentNegative(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = PathPosition.OfSegment(-1, 0.5)

		self.assertEqual("Parameter 'segment' is negative.", str(context.exception))
		self.assertListEqual(["Got value '-1'."], context.exception.__notes__)

	def test_SegmentFraction_FractionNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = PathPositionOfSegment(0, None)

		self.assertEqual("Parameter 'fraction' is None.", str(context.exception))

	def test_SegmentFraction_FractionStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = PathPositionOfSegment(0, "0.5")

		self.assertEqual("Parameter 'fraction' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_SegmentFraction_FractionRange(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = PathPositionOfSegment(0, -0.5)

		self.assertEqual("Parameter 'fraction' is out of range 0..1.", str(context.exception))
		self.assertListEqual(["Got value '-0.5'."], context.exception.__notes__)

	def test_BendPosition_BendNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = PathPositionAtBend(None)

		self.assertEqual("Parameter 'bend' is None.", str(context.exception))

	def test_BendPosition_BendFloat(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = PathPosition.AtBend(1.0)

		self.assertEqual("Parameter 'bend' is not of type 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'float'."], context.exception.__notes__)

	def test_BendPosition_BendBool(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = PathPositionAtBend(True)

		self.assertEqual("Parameter 'bend' is not of type 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'bool'."], context.exception.__notes__)

	def test_BendPosition_BendNegative(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = PathPositionAtBend(-1)

		self.assertEqual("Parameter 'bend' is negative.", str(context.exception))
		self.assertListEqual(["Got value '-1'."], context.exception.__notes__)

	def test_Repr(self) -> None:
		self.assertEqual("PathPositionOfPath(0.25)", repr(PathPosition.OfPath(0.25)))
		self.assertEqual("PathPositionOfSegment(2, 0.5)", repr(PathPosition.OfSegment(2, 0.5)))
		self.assertEqual("PathPositionAtBend(1)", repr(PathPosition.AtBend(1)))


class PathLabels(Testcase):
	def test_PathLabel(self) -> None:
		text =  Text(Point2D(0, 0), "ab", alignment=TextAlignment.Left, anchor=VerticalAnchor.Top)
		label = PathLabel("name", text)

		self.assertEqual("name", label.ID)
		self.assertIs(PathLabelPlacement.On, label.Placement)
		self.assertIs(PathPosition.Center, label.PathPosition)
		self.assertIs(TextAlignment.Center, text.Alignment)
		self.assertIs(VerticalAnchor.Middle, text.Anchor)
		self.assertTupleEqual((0, 0), label.Position.ToTuple())

	def test_Sides(self) -> None:
		self.assertEqual(-1, PathLabelPlacement.Left.Side)
		self.assertEqual(0, PathLabelPlacement.On.Side)
		self.assertEqual(1, PathLabelPlacement.Right.Side)

	def test_PlacementNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = PathLabel("name", _Text(), None)

		self.assertEqual("Parameter 'placement' is None.", str(context.exception))

	def test_PlacementArea(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = PathLabel("name", _Text(), AreaLabelPlacement.Top)

		self.assertEqual("Parameter 'placement' is not of type 'PathLabelPlacement'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Shapes.AreaLabelPlacement'."], context.exception.__notes__)

	def test_PositionNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = PathLabel("name", _Text(), position=None)

		self.assertEqual("Parameter 'position' is None.", str(context.exception))

	def test_PositionFloat(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = PathLabel("name", _Text(), position=0.5)

		self.assertEqual("Parameter 'position' is not of type 'PathPosition'.", str(context.exception))
		self.assertListEqual(["Got type 'float'."], context.exception.__notes__)

	def test_ParentGroup(self) -> None:
		"""A group has no outline: a path label belongs to a shape."""
		with self.assertRaises(TypeError) as context:
			_ = PathLabel("name", _Text(), parent=Group2D())

		self.assertEqual("Parameter 'parent' is not of type 'Shape'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Groups.Group2D'."], context.exception.__notes__)

	def test_LabelsOfGroup(self) -> None:
		label = PathLabel("name", _Text())

		with self.assertRaises(TypeError) as context:
			_ = Group2D(labels=(label, ))

		self.assertEqual("An element of parameter 'labels' can't be a label of a 'Group2D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Shapes.PathLabel'."], context.exception.__notes__)
		self.assertIsNone(label.Parent)

	def test_LabelsOfShape(self) -> None:
		label =    PathLabel("name", _Text())
		polyline = _Polyline(labels=(label, ))

		self.assertIs(polyline, label.Parent)

	def test_Repr(self) -> None:
		label = PathLabel("name", _Text(), PathLabelPlacement.Left, position=PathPosition.AtBend(1))

		self.assertEqual(
			"PathLabel('name', 'ab', PathLabelPlacement.Left, PathPositionAtBend(1))",
			repr(label)
		)


class PathLabelPositions(Testcase):
	def test_OfPath(self) -> None:
		"""Start, center and end of the whole outline (length 30); the end is on the upward segment."""
		expected = {
			PathPosition.Start:  ((0, 6), (0, 0), (0, -6)),
			PathPosition.Center: ((15, 6), (15, 0), (15, -6)),
			PathPosition.End:    ((13, 10), (20, 10), (27, 10))
		}
		polyline = _Polyline()
		for position, points in expected.items():
			for placement, point in zip(PathLabelPlacement, points):
				with self.subTest(position=position, placement=placement):
					label = PathLabel(f"{position}{placement}", _Text(), placement, position=position, margin=1, parent=polyline)

					self.assertTupleEqual(point, label.Position.ToTuple())

	def test_OfSegment(self) -> None:
		"""The middle of each segment, whatever its length; the end of segment 0 keeps its direction."""
		expected = {
			PathPosition.OfSegment(0, 0.5): ((10, 6), (10, 0), (10, -6)),
			PathPosition.OfSegment(0, 1):   ((20, 6), (20, 0), (20, -6)),
			PathPosition.OfSegment(1, 0.5): ((13, 5), (20, 5), (27, 5))
		}
		polyline = _Polyline()
		for position, points in expected.items():
			for placement, point in zip(PathLabelPlacement, points):
				with self.subTest(position=position, placement=placement):
					label = PathLabel(f"{position}{placement}", _Text(), placement, position=position, margin=1, parent=polyline)

					self.assertTupleEqual(point, label.Position.ToTuple())

	def test_AtBend(self) -> None:
		"""Left / right along the bisector of both segments' normals, on the bend's point."""
		polyline = _Polyline()
		bend =     PathPosition.AtBend(1)
		left =     PathLabel("left", _Text(), PathLabelPlacement.Left, position=bend, margin=1, parent=polyline)
		on =       PathLabel("on", _Text(), PathLabelPlacement.On, position=bend, parent=polyline)
		right =    PathLabel("right", _Text(), PathLabelPlacement.Right, position=bend, margin=1, parent=polyline)

		distance = 1 + (sqrt(0.5) * 12 + sqrt(0.5) * 10) / 2
		self.assertAlmostEqual(20 - sqrt(0.5) * distance, left.Position.X)
		self.assertAlmostEqual(sqrt(0.5) * distance, left.Position.Y)
		self.assertTupleEqual((20, 0), on.Position.ToTuple())
		self.assertAlmostEqual(20 + sqrt(0.5) * distance, right.Position.X)
		self.assertAlmostEqual(-sqrt(0.5) * distance, right.Position.Y)

	def test_AtBend_Closed(self) -> None:
		"""A closed outline has bend 0 at its start point: a circle's at (10, 0), its left side inside."""
		circle = Circle(Point2D(0, 0), 10)
		bend =   PathPosition.AtBend(0)
		label =  PathLabel("name", _Text(), PathLabelPlacement.Left, position=bend, margin=1, parent=circle)

		self.assertAlmostEqual(3, label.Position.X)
		self.assertAlmostEqual(0, label.Position.Y)

	def test_Path(self) -> None:
		path =  Path((LineSegment2D(Point2D(0, 0), Point2D(10, 0)), LineSegment2D(Point2D(10, 0), Point2D(10, 10))))
		on =    PathLabel("on", _Text(), position=PathPosition.OfPath(0.75), parent=path)
		right = PathLabel("right", _Text(), PathLabelPlacement.Right, position=on.PathPosition, margin=1, parent=path)

		self.assertTupleEqual((10, 5), on.Position.ToTuple())
		self.assertTupleEqual((17, 5), right.Position.ToTuple())

	def test_Down(self) -> None:
		"""Left of the path is seen on the canvas: with the y-axis pointing down, the larger y-coordinates."""
		canvas =   Canvas2D(YAxisDirection.Down)
		polyline = Polyline((Point2D(0, 0), Point2D(20, 0)), parent=canvas)
		left =     PathLabel("left", _Text(), PathLabelPlacement.Left, margin=1, parent=polyline)

		self.assertTupleEqual((10, -6), left.Position.ToTuple())

	def test_NoLength(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(0, 0)))
		label =    PathLabel("name", _Text(), parent=polyline)

		with self.assertRaises(InvalidOperationError) as context:
			_ = label.Position

		self.assertEqual("Outline of the shape has no length.", str(context.exception))
		self.assertListEqual([f"Got {polyline!r}."], context.exception.__notes__)

	def test_NoSegment(self) -> None:
		polyline = _Polyline()
		label =    PathLabel("name", _Text(), position=PathPosition.OfSegment(2, 0.5), parent=polyline)

		with self.assertRaises(InvalidOperationError) as context:
			_ = label.Position

		self.assertEqual("Outline has no segment 2.", str(context.exception))
		self.assertListEqual([f"Got 2 segments of {polyline!r}."], context.exception.__notes__)

	def test_NoBend(self) -> None:
		"""An open outline has no bend 0 and none at its end."""
		polyline = _Polyline()
		start =    PathLabel("start", _Text(), position=PathPosition.AtBend(0), parent=polyline)
		end =      PathLabel("end", _Text(), position=PathPosition.AtBend(2), parent=polyline)

		with self.assertRaises(InvalidOperationError) as context:
			_ = start.Position

		self.assertEqual("Outline has no bend 0.", str(context.exception))
		self.assertListEqual([f"Got 2 segments of {polyline!r}, open."], context.exception.__notes__)

		with self.assertRaises(InvalidOperationError) as context:
			_ = end.Position

		self.assertEqual("Outline has no bend 2.", str(context.exception))


class PathLabelTransformations(Testcase):
	def test_MirrorX(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(20, 0)))
		label =    PathLabel("name", _Text(), PathLabelPlacement.Left, parent=polyline)

		polyline.MirrorX()

		self.assertIs(PathLabelPlacement.Right, label.Placement)
		self.assertTupleEqual((10, 5), label.Position.ToTuple())

	def test_Rotate(self) -> None:
		"""The point follows the outline; the glyphs turn with the shape."""
		polyline = Polyline((Point2D(0, 0), Point2D(20, 0)))
		label =    PathLabel("name", _Text(), PathLabelPlacement.Left, margin=1, parent=polyline)

		polyline.Rotate(90, Point2D(0, 0))

		self.assertEqual(90, label.Rotation)
		self.assertEqual(90, label.Text.Rotation)
		self.assertAlmostEqual(-6, label.Position.X)
		self.assertAlmostEqual(10, label.Position.Y)

	def test_Copy(self) -> None:
		bend =  PathPosition.AtBend(1)
		label = PathLabel("name", _Text(), PathLabelPlacement.Right, position=bend, margin=2, parent=_Polyline())

		for duplicate in (label.Copy(), copy(label), deepcopy(label)):
			with self.subTest(duplicate=duplicate):
				self.assertIsNone(duplicate.Parent)
				self.assertEqual("name", duplicate.ID)
				self.assertIs(PathLabelPlacement.Right, duplicate.Placement)
				self.assertEqual(PathPosition.AtBend(1), duplicate.PathPosition)
				self.assertEqual(2, duplicate.Margin)

	def test_Shape_Copy(self) -> None:
		polyline = _Polyline(labels=(PathLabel("name", _Text()), ))

		self.assertIsInstance(polyline.Copy().Labels["name"], PathLabel)
