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
from pyTooling.Cartesian2D         import Point2D, Offset2D, AlreadyOwnedError, DuplicateLabelError
from pyTooling.Cartesian2D.Shapes  import Label, AreaLabel, AreaLabelPlacement, Rectangle, Circle
from pyTooling.Cartesian2D.Groups  import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing import TextAlignment, VerticalAnchor, Text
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


class Representations(Testcase):
	def test_Repr(self) -> None:
		label = AreaLabel("name", _Text(), AreaLabelPlacement.OutsideTop)

		self.assertEqual("AreaLabel('name', 'ab', AreaLabelPlacement.OutsideTop)", repr(label))

	def test_Str(self) -> None:
		self.assertEqual("ab", str(AreaLabel("name", _Text())))
