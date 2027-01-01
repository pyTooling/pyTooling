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
Unit tests for :mod:`pyTooling.Cartesian2D.Components.Structure`.
"""
from typing                                     import Iterable, Optional as Nullable

from pyTooling.Cartesian2D                      import AlreadyOwnedError, Offset2D, Point2D
from pyTooling.Cartesian2D.Drawing              import Circle, CorneredPolygon, CurrentColor, Fill, Font, FontStyle, \
                                                       LineSegment2D, Polyline, RGBAColor, Stroke, Text, TextAlignment
from pyTooling.Cartesian2D.Groups               import Canvas2D, EmptyGroupError, Group2D, YAxisDirection
from pyTooling.Cartesian2D.Render.SVG           import SVGRenderer
from pyTooling.Cartesian2D.Components.Structure import Cell, Compartment, DuplicateRowIDError, ElementCell, Member, \
                                                       Row, RowNotFoundError, RowSide, StructureBox, TextCell
from pyTooling.Cartesian2D.Components.Style     import StructureStyle, TextStyle
from pyTooling.MetaClasses                      import AbstractClassError
from pyTooling.Testing                          import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


RED =    Fill(RGBAColor(255, 0, 0))
GREEN =  Fill(RGBAColor(0, 255, 0))
ITALIC = Font("monospace", 10, fontStyle=FontStyle.Italic)
CIRCLE = Circle(Point2D(5, 5), 5, stroke=Stroke(2, CurrentColor()))

# The default font is 10 high and 6 wide: a row is 15 high, the header 19, the padding is 8, and the column gap 12.


class Cells(Testcase):
	def test_AbstractClass(self) -> None:
		with self.assertRaises(AbstractClassError):
			_ = Cell()

	def test_TextCell(self) -> None:
		cell = TextCell("next")

		self.assertEqual("next", cell.Text)
		self.assertIsNone(cell.Style)
		self.assertIs(TextAlignment.Left, cell.Alignment)

	def test_TextCell_Style(self) -> None:
		style = TextStyle()
		cell =  TextCell("next", style, alignment=TextAlignment.Right)

		self.assertIs(style, cell.Style)
		self.assertIs(TextAlignment.Right, cell.Alignment)

	def test_TextCell_Parameters(self) -> None:
		for parameters, exceptionType, message in (
			({"text": None},                   ValueError, "Parameter 'text' is None."),
			({"text": 1},                      TypeError,  "Parameter 'text' is not of type 'str'."),
			({"text": ""},                     ValueError, "Parameter 'text' is empty."),
			({"text": "a", "style": 1},        TypeError,  "Parameter 'style' is not of type 'TextStyle'."),
			({"text": "a", "alignment": None}, ValueError, "Parameter 'alignment' is None."),
			({"text": "a", "alignment": 1},    TypeError,  "Parameter 'alignment' is not of type 'TextAlignment'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					_ = TextCell(**parameters)

				self.assertEqual(message, str(context.exception))

	def test_ElementCell(self) -> None:
		"""The cell holds a copy, so changing the element doesn't change the cell."""
		circle = Circle(Point2D(5, 5), 5)
		cell =   ElementCell(circle, alignment=TextAlignment.Center)

		circle.Move(Offset2D(1, 1))

		self.assertIsNone(circle.Parent)
		self.assertIs(TextAlignment.Center, cell.Alignment)
		self.assertIsInstance(cell.Element, Circle)
		self.assertIsNot(circle, cell.Element)
		self.assertIsNone(cell.Element.Parent)
		self.assertEqual(5, cell.Element.Center.X)

	def test_ElementCell_Parameters(self) -> None:
		for element, exceptionType, message in (
			(None,      ValueError,      "Parameter 'element' is None."),
			("circle",  TypeError,       "Parameter 'element' is not of type 'Element2D'."),
			(Group2D(), EmptyGroupError, "Group2D has no children.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					_ = ElementCell(element)

				self.assertEqual(message, str(context.exception))


class Rows(Testcase):
	def test_Defaults(self) -> None:
		row = Row(())

		self.assertTupleEqual((), row.Cells)
		self.assertIsNone(row.ID)
		self.assertIs(RowSide.Both, row.PortSides)
		self.assertTupleEqual((), row.Rows)
		self.assertFalse(row.IsSection)
		self.assertIsNone(row.Style)
		self.assertIsNone(row.Parent)

	def test_Properties(self) -> None:
		cells = (TextCell("a"), None, ElementCell(CIRCLE))
		style = TextStyle()
		row =   Row(iter(cells), rowID=("a", 1), isSection=True, style=style)

		self.assertTupleEqual(cells, row.Cells)
		self.assertTupleEqual(("a", 1), row.ID)
		self.assertTrue(row.IsSection)
		self.assertIs(style, row.Style)

	def test_Nested(self) -> None:
		inner =  Member("c")
		middle = Member("b", rows=(inner, ))
		outer =  Member("a", rows=(middle, ))
		last =   Member("d", parent=outer)

		self.assertTupleEqual((middle, last), outer.Rows)
		self.assertListEqual([middle, inner, last], list(outer.IterateRows()))
		self.assertIs(outer, middle.Parent)
		self.assertIs(middle, inner.Parent)
		self.assertIs(outer, last.Parent)

	def test_Parameters(self) -> None:
		for parameters, exceptionType, message in (
			({"cells": None},                  ValueError, "Parameter 'cells' is None."),
			({"cells": 1},                     TypeError,  "Parameter 'cells' is not iterable."),
			({"cells": ("a", )},               TypeError,  "An element of parameter 'cells' is not of type 'Cell'."),
			({"cells": (), "rowID": []},       TypeError,  "Parameter 'rowID' is not hashable."),
			({"cells": (), "rows": 1},         TypeError,  "Parameter 'rows' is not iterable."),
			({"cells": (), "rows": (None, )},  ValueError, "An element of parameter 'rows' is None."),
			({"cells": (), "rows": ("a", )},   TypeError,  "An element of parameter 'rows' is not of type 'Row'."),
			({"cells": (), "portSides": None}, ValueError, "Parameter 'portSides' is None."),
			({"cells": (), "portSides": 1},    TypeError,  "Parameter 'portSides' is not of type 'RowSide'."),
			({"cells": (), "isSection": None}, ValueError, "Parameter 'isSection' is None."),
			({"cells": (), "isSection": 1},    TypeError,  "Parameter 'isSection' is not of type 'bool'."),
			({"cells": (), "style": 1},        TypeError,  "Parameter 'style' is not of type 'TextStyle'."),
			({"cells": (), "parent": 1},       TypeError,  "Parameter 'parent' is not of type 'Compartment' or 'Row'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					_ = Row(**parameters)

				self.assertEqual(message, str(context.exception))

	def test_AlreadyOwned(self) -> None:
		row = Member("a", parent=Compartment())

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = Compartment(rows=(row, ))

		self.assertEqual("Row is owned by a compartment or row already.", str(context.exception))

		row = Member("b")
		with self.assertRaises(AlreadyOwnedError):
			_ = Compartment(rows=(row, row))


class Members(Testcase):
	def test_Cells(self) -> None:
		name, typeName, value, multiplicity = Member("next", "Node*", "0x10", "0..1").Cells

		self.assertEqual("next", name.Text)
		self.assertEqual("Node*", typeName.Text)
		self.assertEqual("0x10", value.Text)
		self.assertEqual("0..1", multiplicity.Text)
		self.assertIs(TextAlignment.Left, value.Alignment)
		self.assertIs(TextAlignment.Right, multiplicity.Alignment)

	def test_Cells_Empty(self) -> None:
		member = Member("next", value="0x10")

		self.assertIsNone(member.Cells[1])
		self.assertEqual("0x10", member.Cells[2].Text)
		self.assertIsNone(member.Cells[3])

	def test_Properties(self) -> None:
		style =  TextStyle()
		nested = Member("b")
		member = Member("a", rowID=5, rows=(nested, ), isSection=True, style=style)

		self.assertEqual(5, member.ID)
		self.assertTupleEqual((nested, ), member.Rows)
		self.assertTrue(member.IsSection)
		self.assertIs(style, member.Style)

	def test_Parameters(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Member(None)

		self.assertEqual("Parameter 'name' is None.", str(context.exception))

		for name in ("name", "typeName", "value", "multiplicity"):
			with self.subTest(name=name):
				with self.assertRaises(TypeError) as context:
					_ = Member(**{"name": "a", name: 1})

				self.assertEqual(f"Parameter '{name}' is not of type 'str'.", str(context.exception))

				with self.assertRaises(ValueError) as context:
					_ = Member(**{"name": "a", name: ""})

				self.assertEqual(f"Parameter '{name}' is empty.", str(context.exception))


class Compartments(Testcase):
	def test_Defaults(self) -> None:
		compartment = Compartment()

		self.assertIsNone(compartment.Headline)
		self.assertTupleEqual((), compartment.Rows)
		self.assertIsNone(compartment.Parent)

	def test_Parent(self) -> None:
		box =    StructureBox("Node")
		first =  Compartment("attributes", rows=(Member("a"), ), parent=box)
		second = Compartment("operations", parent=box)
		row =    Member("b", parent=second)

		self.assertEqual("attributes", first.Headline)
		self.assertTupleEqual((first, second), box.Compartments)
		self.assertIs(box, first.Parent)
		self.assertTupleEqual((row, ), second.Rows)
		self.assertIs(second, row.Parent)

	def test_Duplicate(self) -> None:
		"""A row with an ID in use isn't added, neither is any row nested in it."""
		box =         StructureBox("Node")
		compartment = Compartment(rows=(Member("a", rowID="a"), ), parent=box)

		with self.assertRaises(DuplicateRowIDError) as context:
			_ = Member("b", rowID="b", rows=(Member("c", rowID="a"), ), parent=compartment)

		self.assertEqual("Structure box has a row with this ID already.", str(context.exception))
		self.assertEqual(1, len(compartment.Rows))

		_ = Member("b", rowID="b", parent=compartment)
		self.assertEqual(2, len(compartment.Rows))

	def test_Parameters(self) -> None:
		for parameters, exceptionType, message in (
			({"headline": 1},      TypeError,  "Parameter 'headline' is not of type 'str'."),
			({"headline": ""},     ValueError, "Parameter 'headline' is empty."),
			({"rows": 1},          TypeError,  "Parameter 'rows' is not iterable."),
			({"parent": Row(())},  TypeError,  "Parameter 'parent' is not of type 'StructureBox'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					_ = Compartment(**parameters)

				self.assertEqual(message, str(context.exception))


def _Box(*rows: Row, style: Nullable[StructureStyle] = None) -> StructureBox:
	"""A box with a short name and one compartment."""
	return StructureBox("Box", compartments=(Compartment(rows=rows), ), style=style)


class DrawingTestcase(Testcase):
	def _Text(self, group: Group2D, content: str) -> Text:
		"""Return the drawn text with this content, and check there is only one."""
		(text, ) = (child for child in group.Children if isinstance(child, Text) and child.Content == content)
		return text

	def _AssertPosition(self, x: float, y: float, text: Text) -> None:
		self.assertAlmostEqual(x, text.Position.X)
		self.assertAlmostEqual(y, text.Position.Y)

	def _AssertSize(self, width: float, height: float, box: StructureBox) -> None:
		self.assertAlmostEqual(width, box.Size.Width)
		self.assertAlmostEqual(height, box.Size.Height)

	def _AssertPoints(self, expected: Iterable[tuple[float, float]], points: Iterable[Point2D]) -> None:
		for (x, y), point in zip(expected, points, strict=True):
			self.assertAlmostEqual(x, point.X)
			self.assertAlmostEqual(y, point.Y)


class Parameters(Testcase):
	def test_Defaults(self) -> None:
		box = StructureBox("Node")

		self.assertEqual("Node", box.Name)
		self.assertIsNone(box.Kind)
		self.assertIsNone(box.Description)
		self.assertTupleEqual((), box.Compartments)
		self.assertIsInstance(box.Style, StructureStyle)
		self.assertListEqual([], list(box.IterateRows()))

	def test_Properties(self) -> None:
		inner =  Member("b")
		outer =  Member("a", rows=(inner, ))
		last =   Member("c")
		first =  Compartment(rows=(outer, ))
		second = Compartment(rows=(last, ))
		style =  StructureStyle()
		box =    StructureBox("Node", "struct", "A node.", compartments=iter((first, second)), style=style)

		self.assertEqual("struct", box.Kind)
		self.assertEqual("A node.", box.Description)
		self.assertTupleEqual((first, second), box.Compartments)
		self.assertIs(box, first.Parent)
		self.assertIs(style, box.Style)
		self.assertListEqual([outer, inner, last], list(box.IterateRows()))

	def test_Invalid(self) -> None:
		for parameters, exceptionType, message in (
			({"name": None},           ValueError, "Parameter 'name' is None."),
			({"name": 1},              TypeError,  "Parameter 'name' is not of type 'str'."),
			({"name": ""},             ValueError, "Parameter 'name' is empty."),
			({"kind": 1},              TypeError,  "Parameter 'kind' is not of type 'str'."),
			({"kind": ""},             ValueError, "Parameter 'kind' is empty."),
			({"description": 1},       TypeError,  "Parameter 'description' is not of type 'str'."),
			({"description": ""},      ValueError, "Parameter 'description' is empty."),
			({"compartments": 1},      TypeError,  "Parameter 'compartments' is not iterable."),
			({"compartments": [None]}, ValueError, "An element of parameter 'compartments' is None."),
			({"compartments": [1]},    TypeError,  "An element of parameter 'compartments' is not of type 'Compartment'."),
			({"style": 1},             TypeError,  "Parameter 'style' is not of type 'StructureStyle'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					_ = StructureBox(**{"name": "Node", **parameters})

				self.assertEqual(message, str(context.exception))

	def test_AlreadyOwned(self) -> None:
		compartment = Compartment()

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = StructureBox("Node", compartments=(compartment, compartment))

		self.assertEqual("Compartment is owned by a box already.", str(context.exception))

	def test_Duplicate(self) -> None:
		with self.assertRaises(DuplicateRowIDError):
			_ = StructureBox("Node", compartments=(
				Compartment(rows=(Member("a", rowID=1), )),
				Compartment(rows=(Member("b", rows=(Member("c", rowID=1), )), ))
			))


class Sizes(DrawingTestcase):
	def test_Header(self) -> None:
		self._AssertSize(16 + 4 * 6, 19, StructureBox("Node"))

	def test_Header_Kind(self) -> None:
		"""The kind is written in the small font, a column gap away from the name."""
		self._AssertSize(16 + 4 * 6 + 12 + 6 * 4.8, 19, StructureBox("Node", "struct"))

	def test_Header_NameFont(self) -> None:
		self._AssertSize(16 + 4 * 12, 29, StructureBox("Node", style=StructureStyle(nameFont=Font("monospace", 20))))

	def test_Description(self) -> None:
		"""A short description isn't wrapped: the box gets as wide as needed."""
		self._AssertSize(16 + 30 * 4.8, 19 + 8 + 8, StructureBox("Node", None, "word " * 5 + "words"))

	def test_Description_Wrapped(self) -> None:
		"""A long description is wrapped to at least 37 characters. A newline is kept."""
		box = StructureBox("Node", None, "word " * 10 + "\n" + "second paragraph")

		self._AssertSize(16 + 37 * 4.8, 19 + 8 + 2 * 1.2 * 8 + 8, box)

	def test_Description_Wide(self) -> None:
		"""A description is wrapped to the width given by the rows."""
		box = StructureBox("Node", None, "word " * 12 + "word", compartments=(Compartment(rows=(Member("a" * 52), )), ))

		self._AssertSize(16 + 52 * 6, 19 + 16 + 15, box)

	def test_Compartments(self) -> None:
		"""An empty compartment is half a row high, a headline is written in the small font."""
		box = StructureBox("Node", compartments=(
			Compartment("a headline as widest text"),
			Compartment(),
			Compartment(rows=(Member("a"), Member("b")))
		))

		self._AssertSize(16 + 25 * 4.8, 19 + 13 + 7.5 + 30, box)

	def test_Columns(self) -> None:
		"""A column is as wide as its widest cell, nested rows are indented, and an unused column takes no room."""
		box = _Box(
			Member("abc", multiplicity="1..*", rows=(Member("abcde", "int"), )),
			Member("a", "double")
		)

		self._AssertSize(16 + (12 + 30) + 12 + 36 + 12 + 24, 19 + 3 * 15, box)

	def test_Rows(self) -> None:
		"""A row grows with its highest cell, and keeps the distance between two texts."""
		circle = Circle(Point2D(0, 0), 14, stroke=Stroke(2, CurrentColor()))
		box =    _Box(
			Row((TextCell("a"), ElementCell(circle)), rowID="circle"),
			Row((TextCell("two\nlines"), ), rowID="text"),
			Row((TextCell("a", TextStyle(Font("monospace", 5))), ), rowID="small")
		)

		self._AssertSize(16 + 30 + 12 + 30, 19 + 35 + 27 + 15, box)
		self.assertAlmostEqual(19 + 17.5, box.RowPosition("circle"))
		self.assertAlmostEqual(19 + 35 + 13.5, box.RowPosition("text"))
		self.assertAlmostEqual(19 + 35 + 27 + 7.5, box.RowPosition("small"))

	def test_Style(self) -> None:
		style = StructureStyle(rowHeight=20, padding=5, columnGap=1, indentation=3)
		box =   _Box(Member("a", "b", rows=(Member("cd", rowID=1), )), style=style)

		self._AssertSize(10 + 15 + 1 + 6, 22.5 + 40, box)
		self.assertAlmostEqual(22.5 + 30, box.RowPosition(1))

	def test_Copy(self) -> None:
		"""The size is a copy, so changing it doesn't change the box."""
		box =            StructureBox("Node")
		box.Size.Width = 1

		self.assertAlmostEqual(40, box.Size.Width)


class Positions(DrawingTestcase):
	def test_Header(self) -> None:
		"""The header's position is in the middle of the name, also with a description."""
		self.assertAlmostEqual(9.5, StructureBox("Node", None, "A node.").RowPosition(None))

	def test_Rows(self) -> None:
		box = _Box(Member("a", rowID="a", rows=(Member("b", rowID="b"), )), Member("c", rowID=("c", 1)))

		self.assertAlmostEqual(19 + 7.5, box.RowPosition("a"))
		self.assertAlmostEqual(19 + 22.5, box.RowPosition("b"))
		self.assertAlmostEqual(19 + 37.5, box.RowPosition(("c", 1)))

	def test_AddedRow(self) -> None:
		"""A row added after the box was arranged moves the rows below it."""
		first = Compartment(rows=(Member("a"), ))
		box =   StructureBox("Box", compartments=(first, Compartment(rows=(Member("b", rowID="b"), ))))
		self.assertAlmostEqual(19 + 22.5, box.RowPosition("b"))

		_ = Member("c", rowID="c", parent=first)

		self.assertAlmostEqual(19 + 22.5, box.RowPosition("c"))
		self.assertAlmostEqual(19 + 37.5, box.RowPosition("b"))
		self._AssertSize(16 + 18, 19 + 45, box)

	def test_Unknown(self) -> None:
		with self.assertRaises(RowNotFoundError) as context:
			_ = _Box(Member("a")).RowPosition("a")

		self.assertEqual("Structure box has no row with this ID.", str(context.exception))

	def test_NotHashable(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = StructureBox("Box").RowPosition([])

		self.assertEqual("Parameter 'rowID' is not hashable.", str(context.exception))


class Drawing(DrawingTestcase):
	def test_Group(self) -> None:
		box =   StructureBox("Node")
		group = box.Draw(Offset2D(10, 20))

		self.assertIs(box, group.Value)
		self.assertIsNone(group.Parent)
		self.assertTupleEqual((10, 20), (group.Offset.XOffset, group.Offset.YOffset))
		self.assertTupleEqual((0, 0), (box.Draw().Offset.XOffset, box.Draw().Offset.YOffset))

		area = group.BoundingBox
		self.assertAlmostEqual(10, area.MinX)
		self.assertAlmostEqual(20, area.MinY)
		self.assertAlmostEqual(50, area.MaxX)
		self.assertAlmostEqual(39, area.MaxY)

	def test_Offset(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = StructureBox("Node").Draw((1, 2))

		self.assertEqual("Parameter 'offset' is not of type 'Offset2D'.", str(context.exception))

	def test_Twice(self) -> None:
		"""Each drawing is a new group, so both are on one canvas."""
		box =    _Box(Row((TextCell("a"), ElementCell(Circle(Point2D(0, 0), 3))), rowID="a"))
		canvas = Canvas2D(YAxisDirection.Down)
		first =  box.Draw()
		second = box.Draw(Offset2D(0, 100))
		canvas.AddChild(first)
		canvas.AddChild(second)

		self.assertEqual(len(first.Children), len(second.Children))
		self.assertEqual(2, SVGRenderer(canvas).Render().count(">Box<"))

	def test_Header(self) -> None:
		group = StructureBox("Node", "struct", "A node of a list.").Draw()

		name =        self._Text(group, "Node")
		kind =        self._Text(group, "struct")
		description = self._Text(group, "A node of a list.")

		self._AssertPosition(8, 9.5, name)
		self.assertTrue(name.Font.Bold)
		self._AssertPosition(16 + 17 * 4.8 - 8, 9.5, kind)
		self.assertIs(TextAlignment.Right, kind.Alignment)
		self.assertAlmostEqual(8, kind.Font.Size)
		self._AssertPosition(8, 19 + 8, description)
		self.assertEqual(Fill(RGBAColor(118, 118, 118)), description.Fill)

	def test_Areas(self) -> None:
		"""The body is drawn first, then the header, and the outline last."""
		outline = Stroke(3, RGBAColor(1, 2, 3))
		group =   _Box(Member("a"), style=StructureStyle(headerFill=RED, bodyFill=GREEN, outline=outline)).Draw()

		body, header, *_, border = group.Children

		self.assertIsInstance(body, CorneredPolygon)
		self.assertEqual(GREEN, body.Fill)
		self.assertEqual(34, body.BoundingBox.MaxY)
		self.assertEqual(RED, header.Fill)
		self.assertEqual(19, header.BoundingBox.MaxY)
		self.assertEqual(outline, border.Stroke)
		self.assertIsNone(border.Fill)

	def test_Areas_None(self) -> None:
		style = StructureStyle(headerFill=None, outline=None, separator=None, corner=None)
		group = _Box(Member("a", rows=(Member("b"), )), style=style).Draw()

		self.assertListEqual(["Box", "a", "b"], [child.Content for child in group.Children])

	def test_Separators(self) -> None:
		"""A line is above each compartment and section, but only one, where both begin."""
		group = StructureBox("Box", compartments=(
			Compartment(rows=(Member("a", isSection=True), Member("b", isSection=True))),
			Compartment("c", rows=(Member("d", isSection=True), ))
		)).Draw()
		lines = [child for child in group.Children if isinstance(child, LineSegment2D)]

		self.assertListEqual([19, 34, 49, 62], [line.Start.Y for line in lines])
		for line in lines:
			self.assertEqual(0, line.Start.X)
			self.assertEqual(34, line.End.X)

	def test_Headline(self) -> None:
		group =    StructureBox("Box", compartments=(Compartment("operations"), )).Draw()
		headline = self._Text(group, "operations")

		self._AssertPosition(8 + 24, 19 + 6.5, headline)
		self.assertIs(TextAlignment.Center, headline.Alignment)

	def test_Columns(self) -> None:
		"""Cells are aligned over all compartments, and the last column reaches to the right side of the box."""
		group = StructureBox("A long name of a box", compartments=(
			Compartment(rows=(Member("a", "type", "1", "0..1"), )),
			Compartment(rows=(Member("name", "b", "42", "*"), Row((None, TextCell("c", alignment=TextAlignment.Center)))))
		)).Draw()

		for content, x, y in (
			("a",    8,   26.5),
			("type", 44,  26.5),
			("1",    80,  26.5),
			("0..1", 128, 26.5),
			("name", 8,   41.5),
			("b",    44,  41.5),
			("42",   80,  41.5),
			("*",    128, 41.5),
			("c",    56,  56.5)
		):
			with self.subTest(content=content):
				self._AssertPosition(x, y, self._Text(group, content))

	def test_Nested(self) -> None:
		"""A line beside nested rows runs from the row holding them to the last row nested in it at any depth."""
		group = _Box(
			Member("a", "x", rows=(
				Member("b"),
				Member("c", rows=(Member("d", "y"), ))
			)),
			Member("e")
		).Draw()
		brackets = [child for child in group.Children if isinstance(child, Polyline)]

		for content, x in (("a", 8), ("b", 20), ("c", 20), ("d", 32), ("e", 8), ("x", 50), ("y", 50)):
			with self.subTest(content=content):
				self.assertAlmostEqual(x, self._Text(group, content).Position.X)

		self.assertEqual(2, len(brackets))
		self._AssertPoints(((23, 61.5), (23, 71.5), (29, 71.5)), brackets[0].Points)
		self._AssertPoints(((11, 31.5), (11, 71.5), (17, 71.5)), brackets[1].Points)

	def test_TextStyle(self) -> None:
		"""A cell's style replaces the one of the row. What a style leaves open, is taken from the box."""
		group = _Box(
			Row((TextCell("a"), TextCell("b", TextStyle(fill=GREEN))), style=TextStyle(ITALIC, RED)),
			Member("c"),
			style=StructureStyle(textFill=RED)
		).Draw()

		for content, font, fill in (
			("a", ITALIC,                                   RED),
			("b", Font("monospace", 10, isMonospaced=True), GREEN),
			("c", Font("monospace", 10, isMonospaced=True), RED)
		):
			with self.subTest(content=content):
				text = self._Text(group, content)

				self.assertEqual(font, text.Font)
				self.assertEqual(fill, text.Fill)

	def test_Element(self) -> None:
		"""An element is placed by its area with the stroke, wherever its coordinates are."""
		circle = Circle(Point2D(100, -50), 5, stroke=Stroke(2, CurrentColor()))
		for alignment, x in (
			(TextAlignment.Left,   26 + 6),
			(TextAlignment.Center, 26 + 18),
			(TextAlignment.Right,  26 + 30)
		):
			with self.subTest(alignment=alignment.name):
				group =   _Box(Row((TextCell("a"), ElementCell(circle, alignment=alignment))), Member("b", "column")).Draw()
				(drawn, ) = (child for child in group.Children if isinstance(child, Circle))

				self.assertAlmostEqual(x, drawn.Center.X)
				self.assertAlmostEqual(19 + 8.5, drawn.Center.Y)

	def test_Element_Text(self) -> None:
		"""The area of a text depends on the direction of the y-axis, which points down in a box."""
		group = _Box(Row((ElementCell(Text(Point2D(0, 0), "a")), ))).Draw()

		canvas = Canvas2D(YAxisDirection.Down)
		canvas.AddChild(group)
		area = self._Text(group, "a").BoundingBox

		self.assertAlmostEqual(19 + 7.5, (area.MinY + area.MaxY) / 2)


class Ports(DrawingTestcase):
	def test_Header(self) -> None:
		ports = StructureBox("Node").Draw().Ports

		self.assertListEqual([(None, RowSide.Left), (None, RowSide.Right)], list(ports))
		self._AssertPoints(((0, 9.5), (40, 9.5)), (port.Position for port in ports.values()))

	def test_Rows(self) -> None:
		"""A row without an ID has no ports."""
		group = _Box(Member("a", rowID="a"), Member("b", rows=(Member("c", rowID=1), ))).Draw(Offset2D(100, 200))

		self.assertEqual(6, len(group.Ports))
		self._AssertPoints(((100, 226.5), (134, 226.5), (134, 256.5)), (
			group.Ports["a", RowSide.Left].AbsolutePosition,
			group.Ports["a", RowSide.Right].AbsolutePosition,
			group.Ports[1, RowSide.Right].AbsolutePosition
		))
		self.assertEqual(-1, group.Ports["a", RowSide.Left].Direction.XOffset)
		self.assertEqual(1, group.Ports["a", RowSide.Right].Direction.XOffset)


	def test_PortSides(self) -> None:
		"""A row has ports only on its sides. The IDs name a single side."""
		group = _Box(
			Member("a", rowID="a", portSides=RowSide.Left),
			Member("b", rowID="b", portSides=RowSide.Right),
			Member("c", rowID="c", portSides=RowSide.Both),
			Member("d", portSides=RowSide.Left)
		).Draw()

		self.assertListEqual([
			(None, RowSide.Left), (None, RowSide.Right),
			("a", RowSide.Left),
			("b", RowSide.Right),
			("c", RowSide.Left), ("c", RowSide.Right)
		], list(group.Ports))


class Styles(DrawingTestcase):
	def test_Shared(self) -> None:
		style =  StructureStyle(Font("monospace", 20), headerFill=RED)
		first =  StructureBox("A", style=style)
		second = StructureBox("B", style=style)

		self.assertIs(first.Style, second.Style)
		self._AssertSize(32 + 12, 38, first)
		self.assertEqual(RED, second.Draw().Children[0].Fill)
