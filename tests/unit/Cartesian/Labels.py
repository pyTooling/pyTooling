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
from pyTooling.Cartesian2D         import Point2D, Offset2D, Line2D, LineSegment2D, AlreadyOwnedError
from pyTooling.Cartesian2D.Shapes  import Label, LabelModel, LabelPlacement, Rectangle, Circle, Path, Polyline
from pyTooling.Cartesian2D.Groups  import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing import TextAlignment, VerticalAnchor, Text
from pyTooling.Exceptions          import InvalidOperationError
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
	def test_Models(self) -> None:
		inside =  [placement for placement in LabelPlacement if placement.Model is LabelModel.Inside]
		outside = [placement for placement in LabelPlacement if placement.Model is LabelModel.Outside]
		path =    [placement for placement in LabelPlacement if placement.Model is LabelModel.Path]
		free =    [placement for placement in LabelPlacement if placement.Model is LabelModel.Free]

		self.assertEqual(9, len(inside))
		self.assertEqual(8, len(outside))
		self.assertListEqual([LabelPlacement.LeftOfPath, LabelPlacement.OnPath, LabelPlacement.RightOfPath], path)
		self.assertListEqual([LabelPlacement.Free], free)

	def test_Sides(self) -> None:
		self.assertEqual(-1, LabelPlacement.TopLeft.Horizontal)
		self.assertEqual(1, LabelPlacement.TopLeft.Vertical)
		self.assertEqual(1, LabelPlacement.OutsideBottomRight.Horizontal)
		self.assertEqual(-1, LabelPlacement.OutsideBottomRight.Vertical)
		self.assertEqual(0, LabelPlacement.Center.Horizontal)
		self.assertEqual(0, LabelPlacement.Center.Vertical)


class Instantiation(Testcase):
	def test_Label(self) -> None:
		text =  _Text()
		label = Label(text)

		self.assertIs(text, label.Text)
		self.assertIs(label, text.Parent)
		self.assertIs(label, text.Frame)
		self.assertIs(LabelPlacement.Center, label.Placement)
		self.assertEqual(0, label.Margin)
		self.assertEqual(0.5, label.Fraction)
		self.assertIsNone(label.Parent)
		self.assertIsNone(label.Frame)
		self.assertTupleEqual((0, 0), label.Position.ToTuple())
		self.assertIs(TextAlignment.Center, text.Alignment)
		self.assertIs(VerticalAnchor.Middle, text.Anchor)

	def test_Label_Options(self) -> None:
		label = Label(_Text(), LabelPlacement.OnPath, margin=2, fraction=0.25)

		self.assertIs(LabelPlacement.OnPath, label.Placement)
		self.assertEqual(2, label.Margin)
		self.assertEqual(0.25, label.Fraction)

	def test_Label_Parent(self) -> None:
		rectangle = _Rectangle()
		label =     Label(_Text(), parent=rectangle)

		self.assertIs(rectangle, label.Parent)
		self.assertTupleEqual((label, ), rectangle.Labels)

	def test_Alignment_Inside(self) -> None:
		expected = {
			LabelPlacement.TopLeft:     (TextAlignment.Left,   VerticalAnchor.Top),
			LabelPlacement.Top:         (TextAlignment.Center, VerticalAnchor.Top),
			LabelPlacement.TopRight:    (TextAlignment.Right,  VerticalAnchor.Top),
			LabelPlacement.Left:        (TextAlignment.Left,   VerticalAnchor.Middle),
			LabelPlacement.Center:      (TextAlignment.Center, VerticalAnchor.Middle),
			LabelPlacement.Right:       (TextAlignment.Right,  VerticalAnchor.Middle),
			LabelPlacement.BottomLeft:  (TextAlignment.Left,   VerticalAnchor.Bottom),
			LabelPlacement.Bottom:      (TextAlignment.Center, VerticalAnchor.Bottom),
			LabelPlacement.BottomRight: (TextAlignment.Right,  VerticalAnchor.Bottom)
		}
		for placement, (alignment, anchor) in expected.items():
			with self.subTest(placement=placement):
				text = Label(_Text(), placement).Text

				self.assertIs(alignment, text.Alignment)
				self.assertIs(anchor, text.Anchor)

	def test_Alignment_Outside(self) -> None:
		expected = {
			LabelPlacement.OutsideTopLeft:     (TextAlignment.Right,  VerticalAnchor.Bottom),
			LabelPlacement.OutsideTop:         (TextAlignment.Center, VerticalAnchor.Bottom),
			LabelPlacement.OutsideTopRight:    (TextAlignment.Left,   VerticalAnchor.Bottom),
			LabelPlacement.OutsideLeft:        (TextAlignment.Right,  VerticalAnchor.Middle),
			LabelPlacement.OutsideRight:       (TextAlignment.Left,   VerticalAnchor.Middle),
			LabelPlacement.OutsideBottomLeft:  (TextAlignment.Right,  VerticalAnchor.Top),
			LabelPlacement.OutsideBottom:      (TextAlignment.Center, VerticalAnchor.Top),
			LabelPlacement.OutsideBottomRight: (TextAlignment.Left,   VerticalAnchor.Top)
		}
		for placement, (alignment, anchor) in expected.items():
			with self.subTest(placement=placement):
				text = Label(_Text(), placement).Text

				self.assertIs(alignment, text.Alignment)
				self.assertIs(anchor, text.Anchor)

	def test_Alignment_Path(self) -> None:
		for placement in (LabelPlacement.LeftOfPath, LabelPlacement.OnPath, LabelPlacement.RightOfPath):
			with self.subTest(placement=placement):
				text = Label(_Text(), placement).Text

				self.assertIs(TextAlignment.Center, text.Alignment)
				self.assertIs(VerticalAnchor.Middle, text.Anchor)

	def test_Alignment_Free(self) -> None:
		text = Text(Point2D(0, 0), "ab", alignment=TextAlignment.Right, anchor=VerticalAnchor.Top)
		_ =    Label(text, LabelPlacement.Free)

		self.assertIs(TextAlignment.Right, text.Alignment)
		self.assertIs(VerticalAnchor.Top, text.Anchor)

	def test_TextNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Label(None)

		self.assertEqual("Parameter 'text' is None.", str(context.exception))

	def test_TextStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Label("ab")

		self.assertEqual("Parameter 'text' is not of type 'Text'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_TextOwned(self) -> None:
		canvas = Canvas2D()
		text =   Text(Point2D(0, 0), "ab", parent=canvas)

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = Label(text)

		self.assertEqual("Element is owned by another element already.", str(context.exception))
		self.assertListEqual([f"Got {text!r} owned by {canvas!r}."], context.exception.__notes__)
		self.assertEqual("Parameter 'text' belongs to another element.", str(context.exception.__cause__))

	def test_TextOfLabel(self) -> None:
		text = _Text()
		_ =    Label(text)

		with self.assertRaises(AlreadyOwnedError):
			_ = Label(text)

	def test_PlacementNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Label(_Text(), None)

		self.assertEqual("Parameter 'placement' is None.", str(context.exception))

	def test_PlacementStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Label(_Text(), "Center")

		self.assertEqual("Parameter 'placement' is not of type 'LabelPlacement'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_MarginNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Label(_Text(), margin=None)

		self.assertEqual("Parameter 'margin' is None.", str(context.exception))

	def test_MarginStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Label(_Text(), margin="2")

		self.assertEqual("Parameter 'margin' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_MarginNegative(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Label(_Text(), margin=-1)

		self.assertEqual("Parameter 'margin' is negative.", str(context.exception))
		self.assertListEqual(["Got value '-1'."], context.exception.__notes__)

	def test_FractionNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Label(_Text(), fraction=None)

		self.assertEqual("Parameter 'fraction' is None.", str(context.exception))

	def test_FractionStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Label(_Text(), fraction="0.5")

		self.assertEqual("Parameter 'fraction' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_FractionRange(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Label(_Text(), fraction=1.5)

		self.assertEqual("Parameter 'fraction' is out of range 0..1.", str(context.exception))
		self.assertListEqual(["Got value '1.5'."], context.exception.__notes__)

	def test_ParentCanvas(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Label(_Text(), parent=Canvas2D())

		self.assertEqual("Parameter 'parent' is not of type 'Shape' or 'Group2D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Groups.Canvas2D'."], context.exception.__notes__)

	def test_ParentReadOnly(self) -> None:
		label = Label(_Text())

		with self.assertRaises(TypeError) as context:
			label.Parent = _Rectangle()

		self.assertEqual("The parent of a 'pyTooling.Cartesian2D.Shapes.Label' is read-only.", str(context.exception))
		self.assertListEqual(
			[
				"Got type 'pyTooling.Cartesian2D.Shapes.Rectangle'.",
				"A label is added to a shape or group, when it's created with it as parent."
			],
			context.exception.__notes__
		)

	def test_TextParentReadOnly(self) -> None:
		label = Label(_Text())

		with self.assertRaises(AlreadyOwnedError):
			label.Text.Parent = Canvas2D()


class ShapeLabels(Testcase):
	def test_NoLabels(self) -> None:
		self.assertTupleEqual((), _Rectangle().Labels)

	def test_Parent(self) -> None:
		rectangle = _Rectangle()
		first =     Label(_Text("a"), parent=rectangle)
		second =    Label(_Text("b"), LabelPlacement.OutsideTop, parent=rectangle)

		self.assertTupleEqual((first, second), rectangle.Labels)
		self.assertIs(rectangle, first.Parent)



class GroupLabels(Testcase):
	def test_NoLabels(self) -> None:
		self.assertTupleEqual((), Group2D().Labels)

	def test_LabelsParameter(self) -> None:
		first =  Label(_Text("a"))
		second = Label(_Text("b"), LabelPlacement.OutsideTop)
		group =  Group2D(labels=(first, second))

		self.assertTupleEqual((first, second), group.Labels)
		self.assertIs(group, first.Parent)
		self.assertIs(group, second.Parent)

	def test_LabelsAndParent(self) -> None:
		first =  Label(_Text("a"))
		group =  Group2D(labels=(first, ))
		second = Label(_Text("b"), parent=group)

		self.assertTupleEqual((first, second), group.Labels)

	def test_EmptyLabels(self) -> None:
		self.assertTupleEqual((), Group2D(labels=()).Labels)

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
		label = Label(_Text(), parent=owner)
		free =  Label(_Text())

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = Group2D(labels=(free, label))

		self.assertEqual("Label is owned by another element already.", str(context.exception))
		self.assertListEqual([f"Got {label!r} owned by {owner!r}."], context.exception.__notes__)
		self.assertEqual(
			"An element of parameter 'labels' belongs to another shape or group.",
			str(context.exception.__cause__)
		)
		self.assertIsNone(free.Parent)

	def test_LabelsTwice(self) -> None:
		label = Label(_Text())

		with self.assertRaises(ValueError) as context:
			_ = Group2D(labels=(label, label))

		self.assertEqual("An element of parameter 'labels' is given twice.", str(context.exception))
		self.assertListEqual([f"Got {label!r}."], context.exception.__notes__)
		self.assertIsNone(label.Parent)


class Positions(Testcase):
	def test_Rectangle_Inside(self) -> None:
		expected = {
			LabelPlacement.TopLeft:     (2, 18),
			LabelPlacement.Top:         (20, 18),
			LabelPlacement.TopRight:    (38, 18),
			LabelPlacement.Left:        (2, 10),
			LabelPlacement.Center:      (20, 10),
			LabelPlacement.Right:       (38, 10),
			LabelPlacement.BottomLeft:  (2, 2),
			LabelPlacement.Bottom:      (20, 2),
			LabelPlacement.BottomRight: (38, 2)
		}
		rectangle = _Rectangle()
		for placement, position in expected.items():
			with self.subTest(placement=placement):
				label = Label(_Text(), placement, margin=2, parent=rectangle)

				self.assertTupleEqual(position, label.Position.ToTuple())

	def test_Rectangle_Outside(self) -> None:
		expected = {
			LabelPlacement.OutsideTopLeft:     (-2, 22),
			LabelPlacement.OutsideTop:         (20, 22),
			LabelPlacement.OutsideTopRight:    (42, 22),
			LabelPlacement.OutsideLeft:        (-2, 10),
			LabelPlacement.OutsideRight:       (42, 10),
			LabelPlacement.OutsideBottomLeft:  (-2, -2),
			LabelPlacement.OutsideBottom:      (20, -2),
			LabelPlacement.OutsideBottomRight: (42, -2)
		}
		rectangle = _Rectangle()
		for placement, position in expected.items():
			with self.subTest(placement=placement):
				label = Label(_Text(), placement, margin=2, parent=rectangle)

				self.assertTupleEqual(position, label.Position.ToTuple())

	def test_Rectangle_Path(self) -> None:
		"""The outline runs from (0, 0) up to (0, 20); at a quarter, (10, 20) towards the right."""
		expected = {
			LabelPlacement.LeftOfPath:  (10, 26),
			LabelPlacement.OnPath:      (10, 20),
			LabelPlacement.RightOfPath: (10, 14)
		}
		rectangle = _Rectangle()
		for placement, position in expected.items():
			with self.subTest(placement=placement):
				label = Label(_Text(), placement, margin=1, fraction=0.25, parent=rectangle)

				self.assertTupleEqual(position, label.Position.ToTuple())

	def test_Rectangle_Free(self) -> None:
		label = Label(_Text(x=5, y=3), LabelPlacement.Free, parent=_Rectangle())

		self.assertTupleEqual((0, 0), label.Position.ToTuple())
		self.assertTupleEqual((5, 3), label.Text.Position.ToTuple())

	def test_Rectangle_Down(self) -> None:
		"""Top is the smallest y-coordinate on a canvas with the y-axis pointing down."""
		canvas =    Canvas2D(YAxisDirection.Down)
		rectangle = _Rectangle(parent=canvas)
		top =       Label(_Text(), LabelPlacement.TopLeft, margin=2, parent=rectangle)
		above =     Label(_Text(), LabelPlacement.OutsideTop, margin=2, parent=rectangle)

		self.assertTupleEqual((2, 2), top.Position.ToTuple())
		self.assertTupleEqual((20, -2), above.Position.ToTuple())

	def test_Circle(self) -> None:
		circle = Circle(Point2D(10, 10), 5)
		top =    Label(_Text(), LabelPlacement.Top, margin=1, parent=circle)
		right =  Label(_Text(), LabelPlacement.OutsideRight, margin=1, parent=circle)
		free =   Label(_Text(), LabelPlacement.Free, parent=circle)

		self.assertTupleEqual((10, 14), top.Position.ToTuple())
		self.assertTupleEqual((16, 10), right.Position.ToTuple())
		self.assertTupleEqual((10, 10), free.Position.ToTuple())

	def test_Circle_Path(self) -> None:
		"""The outline starts at (15, 10) counterclockwise; at a quarter, (10, 15) towards the left."""
		expected = {
			LabelPlacement.LeftOfPath:  (10, 9),
			LabelPlacement.OnPath:      (10, 15),
			LabelPlacement.RightOfPath: (10, 21)
		}
		circle = Circle(Point2D(10, 10), 5)
		for placement, (x, y) in expected.items():
			with self.subTest(placement=placement):
				position = Label(_Text(), placement, margin=1, fraction=0.25, parent=circle).Position

				self.assertAlmostEqual(x, position.X)
				self.assertAlmostEqual(y, position.Y)

	def test_Polyline(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(20, 0), Point2D(20, 10)))
		left =     Label(_Text(), LabelPlacement.LeftOfPath, margin=1, fraction=0.25, parent=polyline)
		on =       Label(_Text(), LabelPlacement.OnPath, fraction=0.25, parent=polyline)
		right =    Label(_Text(), LabelPlacement.RightOfPath, margin=1, fraction=0.25, parent=polyline)
		free =     Label(_Text(), LabelPlacement.Free, parent=polyline)

		self.assertTupleEqual((7.5, 6), left.Position.ToTuple())
		self.assertTupleEqual((7.5, 0), on.Position.ToTuple())
		self.assertTupleEqual((7.5, -6), right.Position.ToTuple())
		self.assertTupleEqual((0, 0), free.Position.ToTuple())

	def test_Polyline_End(self) -> None:
		"""At the end, the label is beside the last segment, the text's half width away."""
		polyline = Polyline((Point2D(0, 0), Point2D(20, 0), Point2D(20, 10)))
		head =     Label(_Text(), LabelPlacement.LeftOfPath, margin=1, fraction=1, parent=polyline)
		tail =     Label(_Text(), LabelPlacement.RightOfPath, margin=1, fraction=0, parent=polyline)

		self.assertTupleEqual((13, 10), head.Position.ToTuple())
		self.assertTupleEqual((0, -6), tail.Position.ToTuple())

	def test_Polyline_Down(self) -> None:
		"""Left of the path is seen on the canvas: with the y-axis pointing down, the larger y-coordinates."""
		canvas =   Canvas2D(YAxisDirection.Down)
		polyline = Polyline((Point2D(0, 0), Point2D(20, 0)), parent=canvas)
		left =     Label(_Text(), LabelPlacement.LeftOfPath, margin=1, parent=polyline)

		self.assertTupleEqual((10, -6), left.Position.ToTuple())

	def test_Path(self) -> None:
		path =  Path((LineSegment2D(Point2D(0, 0), Point2D(10, 0)), LineSegment2D(Point2D(10, 0), Point2D(10, 10))))
		on =    Label(_Text(), LabelPlacement.OnPath, fraction=0.75, parent=path)
		right = Label(_Text(), LabelPlacement.RightOfPath, margin=1, fraction=0.75, parent=path)
		top =   Label(_Text(), LabelPlacement.OutsideTop, parent=path)
		free =  Label(_Text(), LabelPlacement.Free, parent=path)

		self.assertTupleEqual((10, 5), on.Position.ToTuple())
		self.assertTupleEqual((17, 5), right.Position.ToTuple())
		self.assertTupleEqual((5, 10), top.Position.ToTuple())
		self.assertTupleEqual((0, 0), free.Position.ToTuple())

	def test_Path_NoLength(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(0, 0)))
		label =    Label(_Text(), LabelPlacement.OnPath, parent=polyline)

		with self.assertRaises(InvalidOperationError) as context:
			_ = label.Position

		self.assertEqual("Outline of the element has no length.", str(context.exception))
		self.assertListEqual([f"Got {polyline!r}."], context.exception.__notes__)

	def test_Group(self) -> None:
		group =  Group2D(Offset2D(100, 50), (_Rectangle(), ))
		center = Label(_Text(), parent=group)
		below =  Label(_Text(), LabelPlacement.OutsideBottom, margin=2, parent=group)
		on =     Label(_Text(), LabelPlacement.OnPath, fraction=0.5, parent=group)
		free =   Label(_Text(x=5), LabelPlacement.Free, parent=group)

		self.assertTupleEqual((120, 60), center.Position.ToTuple())
		self.assertTupleEqual((120, 48), below.Position.ToTuple())
		self.assertTupleEqual((140, 70), on.Position.ToTuple())
		self.assertTupleEqual((100, 50), free.Position.ToTuple())

	def test_Group_Rotated(self) -> None:
		"""A group's labels are in the group's frame: placed at its rotated bounding box, upright."""
		group = Group2D(Offset2D(100, 50), (_Rectangle(), ), rotation=90)
		top =   Label(_Text(), LabelPlacement.Top, parent=group)

		self.assertTupleEqual((90, 90), top.Position.ToTuple())
		self.assertEqual(0, top.Text.Rotation)

	def test_AbsoluteOffset(self) -> None:
		group = Group2D(Offset2D(100, 50), rotation=90)
		label = Label(_Text(), parent=_Rectangle(parent=group))

		self.assertEqual(Offset2D(90, 70), label.AbsoluteOffset)
		self.assertEqual(90, label.AbsoluteRotation)
		self.assertEqual(Offset2D(20, 10), Label(_Text(), parent=_Rectangle()).AbsoluteOffset)
		self.assertEqual(0, Label(_Text()).AbsoluteRotation)

	def test_BoundingBox(self) -> None:
		label = Label(_Text(), parent=_Rectangle())

		self.assertTupleEqual((14, 5, 26, 15), label.BoundingBox.ToTuple())


class Transformations(Testcase):
	def test_Move(self) -> None:
		rectangle = _Rectangle()
		label =     Label(_Text(), parent=rectangle)

		rectangle.Move(Offset2D(10, 5))

		self.assertTupleEqual((30, 15), label.Position.ToTuple())

	def test_Rotate_Group(self) -> None:
		group = Group2D(Offset2D(10, 0), (_Rectangle(), ))
		free =  Label(_Text(x=5), LabelPlacement.Free, parent=group)

		group.Rotate(90, Point2D(0, 0))

		self.assertTupleEqual((0, 10), free.Position.ToTuple())
		self.assertTupleEqual((0, 5), free.Text.Position.ToTuple())
		self.assertEqual(0, free.Text.Rotation)

	def test_MirrorX_Group(self) -> None:
		group = Group2D(Offset2D(10, 0), (_Rectangle(), ))
		label = Label(_Text(), LabelPlacement.OutsideLeft, parent=group)

		group.MirrorX()

		self.assertIs(LabelPlacement.OutsideRight, label.Placement)

	def test_MirrorY_Group(self) -> None:
		group = Group2D(Offset2D(10, 0), (_Rectangle(), ))
		label = Label(_Text(x=5, y=3), LabelPlacement.Free, parent=group)

		group.MirrorY()

		self.assertTupleEqual((5, -3), label.Text.Position.ToTuple())

	def test_MirrorAt_Group(self) -> None:
		group = Group2D(Offset2D(10, 0), (_Rectangle(), ))
		label = Label(_Text(x=5), LabelPlacement.Free, parent=group)

		group.MirrorAt(Line2D.FromPoints(Point2D(0, 0), Point2D(1, 1)))

		self.assertAlmostEqual(5, label.Text.Position.Y)

	def test_CanvasMirror(self) -> None:
		"""The label stays on top of the drawing."""
		canvas =    Canvas2D()
		rectangle = _Rectangle(parent=canvas)
		label =     Label(_Text(), LabelPlacement.Top, parent=rectangle)

		canvas.Mirror()

		self.assertIs(LabelPlacement.Top, label.Placement)
		self.assertTupleEqual((20, -20), label.Position.ToTuple())

	def test_Mirrorable(self) -> None:
		"""A label's text doesn't block mirroring the shape or group."""
		rectangle = _Rectangle()
		_ =         Label(_Text(), parent=rectangle)
		group =     Group2D(children=(rectangle, ), labels=(Label(_Text()), ))

		group.MirrorX()


class DecoratedBoundingBoxes(Testcase):
	def test_WithoutLabels(self) -> None:
		rectangle = _Rectangle()

		self.assertEqual(rectangle.BoundingBox, rectangle.DecoratedBoundingBox)

	def test_Shape(self) -> None:
		rectangle = _Rectangle()
		_ =         Label(_Text(), LabelPlacement.OutsideRight, margin=2, parent=rectangle)

		self.assertTupleEqual((0, 0, 40, 20), rectangle.BoundingBox.ToTuple())
		self.assertTupleEqual((0, 0, 54, 20), rectangle.DecoratedBoundingBox.ToTuple())

	def test_Shape_InRotatedGroup(self) -> None:
		group = Group2D(rotation=90)
		_ =     Label(_Text(), LabelPlacement.OutsideRight, margin=2, parent=_Rectangle(parent=group))

		box = group.DecoratedBoundingBox
		self.assertAlmostEqual(-20, box.MinX)
		self.assertAlmostEqual(54, box.MaxY)

	def test_Group(self) -> None:
		group = Group2D(Offset2D(100, 50), (_Rectangle(), ))
		_ =     Label(_Text(), LabelPlacement.OutsideTop, parent=group)

		self.assertTupleEqual((100, 50, 140, 80), group.DecoratedBoundingBox.ToTuple())

	def test_Group_Rotated(self) -> None:
		group = Group2D(Offset2D(100, 50), (_Rectangle(), ), rotation=90)
		_ =     Label(_Text(), LabelPlacement.OutsideTop, parent=group)

		box = group.DecoratedBoundingBox
		self.assertAlmostEqual(80, box.MinX)
		self.assertAlmostEqual(100, box.MaxY)

	def test_Canvas(self) -> None:
		canvas = Canvas2D()
		_ =      Label(_Text(), LabelPlacement.OutsideBottom, parent=_Rectangle(parent=canvas))

		self.assertTupleEqual((0, -10, 40, 20), canvas.DecoratedBoundingBox.ToTuple())

	def test_Absolute(self) -> None:
		group = Group2D(Offset2D(100, 50))
		_ =     Label(_Text(), LabelPlacement.OutsideBottom, parent=_Rectangle(parent=group))

		self.assertTupleEqual((100, 40, 140, 70), group.Children[0].AbsoluteDecoratedBoundingBox.ToTuple())


class Representations(Testcase):
	def test_Repr(self) -> None:
		self.assertEqual("Label('ab', LabelPlacement.OutsideTop)", repr(Label(_Text(), LabelPlacement.OutsideTop)))

	def test_Str(self) -> None:
		self.assertEqual("ab", str(Label(_Text())))
