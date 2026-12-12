# ==================================================================================================================== #
#             _____           _ _             _____     _     _                                                        #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _|_   _|_ _| |__ | | ___                                                   #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` | | |/ _` | '_ \| |/ _ \                                                  #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |_| | (_| | |_) | |  __/                                                  #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)_|\__,_|_.__/|_|\___|                                                  #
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
Unit tests for :mod:`pyTooling.Table`: the horizontal and vertical alignment of cells, rows, columns and tables, and
how the renderers write it.
"""
from textwrap                 import dedent

from docutils.core            import publish_doctree

from pyTooling.MetaClasses    import ExtendedType, UnfulfilledExpectationError
from pyTooling.Table          import GroupKind, HorizontalAlignment, VerticalAlignment, AlignmentMixin, Cell, \
                                     SpannedCell, Row, Column, RowGroup, ColumnGroup, Table
from pyTooling.Table.Markdown import MarkdownRenderer
from pyTooling.Table.ReST     import ReSTRenderer
from pyTooling.Testing        import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def createTable() -> Table:
	"""
	Create a table of three columns with a header row and two body rows.

	:returns: The table.
	"""
	return Table(
		columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column(), Column())), ),
		rowGroups=(
			RowGroup(GroupKind.Header, (Row((Cell("Name"), Cell("Value"), Cell("Unit"))), )),
			RowGroup(GroupKind.Body, (
				Row((Cell("a"), Cell("1"), Cell("ms"))),
				Row((Cell("b"), Cell("12345"), Cell("s")))
			))
		)
	)


def createSpanTable() -> Table:
	"""
	Create a table of two columns and three rows, whose first cell spans the three rows.

	:returns: The table.
	"""
	table = Table(
		columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column())), ),
		rowGroups=(RowGroup(GroupKind.Body, (
			Row((Cell("top"), Cell("1"))),
			Row((Cell(), Cell("2"))),
			Row((Cell(), Cell("3")))
		)), )
	)
	table.Rows[0].Cells[0].RowSpan = 3

	return table


class Enumerations(Testcase):
	def test_HorizontalAlignment(self) -> None:
		self.assertListEqual(["Left", "Center", "Right"], [member.name for member in HorizontalAlignment])

	def test_VerticalAlignment(self) -> None:
		self.assertListEqual(["Top", "Center", "Bottom"], [member.name for member in VerticalAlignment])


class Fields(Testcase):
	def test_Default(self) -> None:
		cell =   Cell()
		row =    Row()
		column = Column()
		table =  Table()

		self.assertIsNone(cell.HorizontalAlignment)
		self.assertIsNone(cell.VerticalAlignment)
		self.assertIsNone(row.HorizontalAlignment)
		self.assertIsNone(row.VerticalAlignment)
		self.assertIsNone(column.HorizontalAlignment)
		self.assertIsNone(column.VerticalAlignment)
		self.assertIsNone(table.HorizontalAlignment)
		self.assertIsNone(table.VerticalAlignment)

	def test_Parameters(self) -> None:
		cell =   Cell("x", HorizontalAlignment.Right, VerticalAlignment.Bottom)
		row =    Row(None, "r", None, HorizontalAlignment.Center, VerticalAlignment.Top)
		column = Column(None, "c", None, HorizontalAlignment.Left, VerticalAlignment.Center)
		table =  Table("t", "Title", None, None, None, HorizontalAlignment.Right, VerticalAlignment.Center)

		self.assertIs(HorizontalAlignment.Right, cell.HorizontalAlignment)
		self.assertIs(VerticalAlignment.Bottom, cell.VerticalAlignment)
		self.assertIs(HorizontalAlignment.Center, row.HorizontalAlignment)
		self.assertIs(VerticalAlignment.Top, row.VerticalAlignment)
		self.assertIs(HorizontalAlignment.Left, column.HorizontalAlignment)
		self.assertIs(VerticalAlignment.Center, column.VerticalAlignment)
		self.assertIs(HorizontalAlignment.Right, table.HorizontalAlignment)
		self.assertIs(VerticalAlignment.Center, table.VerticalAlignment)
		self.assertEqual(0, len(cell), "Alignments are no key-value-pairs.")

	def test_Checks(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Cell("x", "left")
		self.assertEqual("Parameter 'horizontalAlignment' is not of type 'HorizontalAlignment'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = Row(verticalAlignment=HorizontalAlignment.Left)
		self.assertEqual("Parameter 'verticalAlignment' is not of type 'VerticalAlignment'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = Column(horizontalAlignment=VerticalAlignment.Top)
		self.assertEqual("Parameter 'horizontalAlignment' is not of type 'HorizontalAlignment'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = Table(verticalAlignment="top")
		self.assertEqual("Parameter 'verticalAlignment' is not of type 'VerticalAlignment'.", str(context.exception))

	def test_Setter(self) -> None:
		cell =                     Cell()
		cell.HorizontalAlignment = HorizontalAlignment.Center
		cell.VerticalAlignment =   VerticalAlignment.Bottom

		self.assertIs(HorizontalAlignment.Center, cell.HorizontalAlignment)
		self.assertIs(VerticalAlignment.Bottom, cell.VerticalAlignment)

		cell.HorizontalAlignment = None
		self.assertIsNone(cell.HorizontalAlignment)

		with self.assertRaises(TypeError) as context:
			cell.HorizontalAlignment = VerticalAlignment.Top
		self.assertEqual("Parameter 'alignment' is not of type 'HorizontalAlignment'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			Table().VerticalAlignment = 1
		self.assertEqual("Parameter 'alignment' is not of type 'VerticalAlignment'.", str(context.exception))


class Mixin(Testcase):
	def test_Polymorphic(self) -> None:
		table =  createTable()
		row =    table.Rows[1]
		column = table.Columns[1]
		cell =   row.Cells[1]

		self.assertIsInstance(cell, AlignmentMixin)
		self.assertIsInstance(row, AlignmentMixin)
		self.assertIsInstance(column, AlignmentMixin)
		self.assertIsInstance(table, AlignmentMixin)
		self.assertIs(AlignmentMixin.HorizontalAlignment, Cell.HorizontalAlignment)
		self.assertIs(AlignmentMixin.VerticalAlignment, Row.VerticalAlignment)
		self.assertIs(AlignmentMixin.HorizontalAlignment, Column.HorizontalAlignment)
		self.assertIs(AlignmentMixin.VerticalAlignment, Table.VerticalAlignment)

		tableElement: AlignmentMixin = table
		tableElement.HorizontalAlignment = HorizontalAlignment.Right
		self.assertIs(HorizontalAlignment.Right, cell.HorizontalAlignment)

		rowElement: AlignmentMixin = row
		rowElement.HorizontalAlignment = HorizontalAlignment.Center
		self.assertIs(HorizontalAlignment.Center, cell.HorizontalAlignment)

	def test_AlignmentParents(self) -> None:
		table =  createTable()
		row =    table.Rows[1]
		column = table.Columns[2]
		cell =   row.Cells[2]

		self.assertTupleEqual((row, column, table), cell._AlignmentParents())
		self.assertTupleEqual((table, ), row._AlignmentParents())
		self.assertTupleEqual((table, ), column._AlignmentParents())
		self.assertTupleEqual((), table._AlignmentParents())
		self.assertTupleEqual((None, None, None), Cell()._AlignmentParents())

	def test_Expects(self) -> None:
		class Element(AlignmentMixin, metaclass=ExtendedType, slots=True):
			def __init__(self) -> None:
				AlignmentMixin.__init__(self, None, None)

		with self.assertRaises(UnfulfilledExpectationError) as context:
			_ = Element()
		self.assertIn("Missing '_AlignmentParents', expected by 'AlignmentMixin'.", context.exception.__notes__)


class Lookup(Testcase):
	def test_Table(self) -> None:
		table =                     createTable()
		table.HorizontalAlignment = HorizontalAlignment.Right
		table.VerticalAlignment =   VerticalAlignment.Bottom

		for row in table.Rows:
			for cell in row.Cells:
				self.assertIs(HorizontalAlignment.Right, cell.HorizontalAlignment)
				self.assertIs(VerticalAlignment.Bottom, cell.VerticalAlignment)

		self.assertIs(HorizontalAlignment.Right, table.Rows[0].HorizontalAlignment)
		self.assertIs(VerticalAlignment.Bottom, table.Columns[0].VerticalAlignment)

	def test_Column(self) -> None:
		table =  createTable()
		column = table.Columns[1]

		table.HorizontalAlignment =  HorizontalAlignment.Left
		column.HorizontalAlignment = HorizontalAlignment.Right

		self.assertListEqual([HorizontalAlignment.Right] * 3, [cell.HorizontalAlignment for cell in column.Cells])
		self.assertIs(HorizontalAlignment.Left, table.Rows[1].Cells[0].HorizontalAlignment)

	def test_Row(self) -> None:
		table = createTable()
		row =   table.Rows[0]

		table.Columns[1].HorizontalAlignment = HorizontalAlignment.Right
		row.HorizontalAlignment =              HorizontalAlignment.Center

		self.assertListEqual([HorizontalAlignment.Center] * 3, [cell.HorizontalAlignment for cell in row.Cells])
		self.assertIs(HorizontalAlignment.Right, table.Rows[1].Cells[1].HorizontalAlignment)

	def test_Cell(self) -> None:
		table = createTable()
		row =   table.Rows[1]

		row.HorizontalAlignment =          HorizontalAlignment.Left
		row.Cells[2].HorizontalAlignment = HorizontalAlignment.Right

		self.assertListEqual(
			[HorizontalAlignment.Left, HorizontalAlignment.Left, HorizontalAlignment.Right],
			[cell.HorizontalAlignment for cell in row.Cells]
		)

		row.Cells[2].HorizontalAlignment = None
		self.assertIs(HorizontalAlignment.Left, row.Cells[2].HorizontalAlignment)

	def test_None(self) -> None:
		table = createTable()
		table.Rows[0].HorizontalAlignment = HorizontalAlignment.Center
		table.Rows[0].HorizontalAlignment = None

		self.assertIsNone(table.Rows[0].Cells[0].HorizontalAlignment)
		self.assertIsNone(table.Rows[0].HorizontalAlignment)
		self.assertIsNone(table.Columns[0].HorizontalAlignment)

	def test_FreeElements(self) -> None:
		row = Row((Cell("x"), ), horizontalAlignment=HorizontalAlignment.Right)

		self.assertIs(HorizontalAlignment.Right, row.Cells[0].HorizontalAlignment)
		self.assertIsNone(row.Cells[0].VerticalAlignment)

	def test_SpannedCell(self) -> None:
		table =  createTable()
		anchor = table.Rows[0].Cells[1]

		table.Rows[0].Cells[2].Value = None
		anchor.ColumnSpan =          2
		anchor.HorizontalAlignment = HorizontalAlignment.Center

		spanned = table.Rows[0].Cells[2]

		self.assertIsInstance(spanned, SpannedCell)
		self.assertIs(HorizontalAlignment.Center, spanned.HorizontalAlignment)
		self.assertIsNone(spanned.VerticalAlignment)

		with self.assertRaises(AttributeError):
			spanned.HorizontalAlignment = HorizontalAlignment.Left


class Markdown(Testcase):
	def test_Alignment(self) -> None:
		table = createTable()
		table.Columns[1].HorizontalAlignment = HorizontalAlignment.Center
		table.Columns[2].HorizontalAlignment = HorizontalAlignment.Right
		table.Rows[2].Cells[2].HorizontalAlignment = HorizontalAlignment.Left

		self.assertEqual(dedent("""\
			| Name | Value | Unit |
			|------|:-----:|-----:|
			| a    |   1   |   ms |
			| b    | 12345 | s    |
			"""),
			MarkdownRenderer().Render(table)
		)

	def test_LeftAndTable(self) -> None:
		table =                     createTable()
		table.HorizontalAlignment = HorizontalAlignment.Right
		table.Columns[0].HorizontalAlignment = HorizontalAlignment.Left

		self.assertEqual(dedent("""\
			| Name | Value | Unit |
			|:-----|------:|-----:|
			| a    |     1 |   ms |
			| b    | 12345 |    s |
			"""),
			MarkdownRenderer().Render(table)
		)


class ReST(Testcase):
	def test_Horizontal(self) -> None:
		table = createTable()
		table.Columns[1].HorizontalAlignment = HorizontalAlignment.Center
		table.Columns[2].HorizontalAlignment = HorizontalAlignment.Right

		rest = ReSTRenderer().Render(table)

		self.assertEqual(dedent("""\
			+------+-------+------+
			| Name | Value | Unit |
			+======+=======+======+
			| a    |   1   |   ms |
			+------+-------+------+
			| b    | 12345 |    s |
			+------+-------+------+
			"""),
			rest
		)
		_ = publish_doctree(rest, settings_overrides={"halt_level": 2, "report_level": 2})

	def test_Vertical_Top(self) -> None:
		table = createSpanTable()
		rest =  ReSTRenderer().Render(table)

		self.assertListEqual(
			["| top | 1 |", "|     +---+", "|     | 2 |", "|     +---+", "|     | 3 |"],
			rest.split("\n")[1:6]
		)
		_ = publish_doctree(rest, settings_overrides={"halt_level": 2, "report_level": 2})

		table.Rows[0].Cells[0].VerticalAlignment = VerticalAlignment.Top
		self.assertEqual(rest, ReSTRenderer().Render(table))

	def test_Vertical_Center(self) -> None:
		table = createSpanTable()
		table.Rows[0].Cells[0].VerticalAlignment = VerticalAlignment.Center

		rest = ReSTRenderer().Render(table)

		self.assertListEqual(
			["|     | 1 |", "|     +---+", "| top | 2 |", "|     +---+", "|     | 3 |"],
			rest.split("\n")[1:6]
		)
		_ = publish_doctree(rest, settings_overrides={"halt_level": 2, "report_level": 2})

	def test_Vertical_Bottom(self) -> None:
		table =                   createSpanTable()
		table.VerticalAlignment = VerticalAlignment.Bottom

		rest = ReSTRenderer().Render(table)

		self.assertListEqual(
			["|     | 1 |", "|     +---+", "|     | 2 |", "|     +---+", "| top | 3 |"],
			rest.split("\n")[1:6]
		)
		_ = publish_doctree(rest, settings_overrides={"halt_level": 2, "report_level": 2})
