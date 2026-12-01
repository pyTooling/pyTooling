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
Unit tests for :mod:`pyTooling.Table.Markdown`: rendering a table as a pipe table of GitHub Flavored Markdown, and
making a table's first row a header row for it.
"""
from textwrap                 import dedent

from pyTooling.Table          import GroupKind, EmptyTableError, Cell, SpannedCell, Row, Column, RowGroup, \
                                     ColumnGroup, Table
from pyTooling.Table.Markdown import MarkdownTableError, MarkdownRenderer
from pyTooling.Testing        import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def createTable(header: bool = True) -> Table:
	"""
	Create a table of a name column and a value column, with a header row, two body rows and a footer row.

	:param header: Optional, add the header row group. Default: ``True``.
	:returns:      The table.
	"""
	table = Table(title="Results", columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column())), ))
	if header:
		RowGroup(GroupKind.Header, (Row((Cell("Name"), Cell("Value"))), ), parent=table)

	RowGroup(GroupKind.Body, (Row((Cell("alpha"), Cell("1"))), Row((Cell("beta|gamma"), Cell()))), parent=table)
	RowGroup(GroupKind.Footer, (Row((Cell("sum"), Cell("1"))), ), parent=table)

	return table


class Render(Testcase):
	def test_Table(self) -> None:
		markdown = MarkdownRenderer().Render(createTable())

		self.assertEqual(dedent("""\
			| Name       | Value |
			|------------|-------|
			| alpha      | 1     |
			| beta\\|gamma |       |
			| sum        | 1     |
			"""),
			markdown
		)

	def test_NoHeader(self) -> None:
		table = createTable(header=False)

		self.assertFalse(MarkdownRenderer().IsValid(table))
		with self.assertRaises(MarkdownTableError) as context:
			_ = MarkdownRenderer().Render(table)
		self.assertEqual("Table has no header row of its own at the top.", str(context.exception))
		self.assertIn(
			"Call 'Table.MoveFirstRowToHeader()' to make the first row a header row.",
			context.exception.__notes__
		)

	def test_TwoHeaderRows(self) -> None:
		table = createTable()
		table.RowGroups[0].AddRow(Row((Cell("Unit"), Cell("ms"))))

		self.assertFalse(MarkdownRenderer().IsValid(table))
		with self.assertRaises(MarkdownTableError):
			_ = MarkdownRenderer().Render(table)

	def test_EmptyHeaderGroup(self) -> None:
		table = createTable()
		table.InsertRowGroup(0, RowGroup(GroupKind.Header))

		self.assertTrue(MarkdownRenderer().IsValid(table))
		self.assertEqual(MarkdownRenderer().Render(createTable()), MarkdownRenderer().Render(table))

	def test_Spans(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column(), Column())), ),
			rowGroups=(
				RowGroup(GroupKind.Header, (Row((Cell("Measurements"), Cell(), Cell())), )),
				RowGroup(GroupKind.Header, (Row((Cell("min"), Cell("avg"), Cell("max"))), )),
				RowGroup(GroupKind.Body, (Row((Cell("1"), Cell("2"), Cell("3"))), ))
			)
		)
		table.Rows[0].Cells[0].ColumnSpan = 3

		markdown = MarkdownRenderer().Render(table)

		self.assertEqual(dedent("""\
			| Measurements |     |     |
			|--------------|-----|-----|
			| min          | avg | max |
			| 1            | 2   | 3   |
			"""),
			markdown
		)

	def test_Empty(self) -> None:
		self.assertEqual("", MarkdownRenderer().Render(Table()))
		self.assertEqual("", MarkdownRenderer().Render(Table(rowGroups=(RowGroup(GroupKind.Body, (Row(), )), ))))

	def test_NoRows(self) -> None:
		table = Table(columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ))

		self.assertFalse(MarkdownRenderer().IsValid(table))
		with self.assertRaises(MarkdownTableError):
			_ = MarkdownRenderer().Render(table)

	def test_Reuse(self) -> None:
		renderer = MarkdownRenderer()
		first =    renderer.Render(createTable())
		second =   renderer.Render(createTable())

		self.assertEqual(first, second)

	def test_Checks(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = MarkdownRenderer().Render(None)
		self.assertEqual("Parameter 'table' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = MarkdownRenderer().Render(Row())
		self.assertEqual("Parameter 'table' is not of type 'Table'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = MarkdownRenderer().IsValid(None)
		self.assertEqual("Parameter 'table' is None.", str(context.exception))


class MoveFirstRowToHeader(Testcase):
	def test_Body(self) -> None:
		table =  createTable(header=False)
		body =   table.RowGroups[0]
		row =    body.Rows[0]
		cell =   row.Cells[0]
		column = table.Columns[0]

		header = table.MoveFirstRowToHeader()

		self.assertIs(GroupKind.Header, header.Kind)
		self.assertIs(table, header.Parent)
		self.assertTupleEqual((header, body, table.RowGroups[2]), table.RowGroups)
		self.assertTupleEqual((row, ), header.Rows)
		self.assertIs(header, row.Parent)
		self.assertIs(row, table.Rows[0])
		self.assertEqual(1, body.RowCount)
		self.assertIs(cell, column.Cells[0])
		self.assertIs(column, cell.Column)
		self.assertTrue(MarkdownRenderer().IsValid(table))
		self.assertEqual(dedent("""\
			| alpha      | 1   |
			|------------|-----|
			| beta\\|gamma |     |
			| sum        | 1   |
			"""),
			MarkdownRenderer().Render(table)
		)

	def test_ID(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ),
			rowGroups=(RowGroup(GroupKind.Body, (Row((Cell("a"), ), "first"), Row((Cell("b"), )))), )
		)

		header = table.MoveFirstRowToHeader()

		self.assertIs(header.Rows[0], table.GetRow("first"))
		self.assertIs(header, table.GetRow("first").Parent)

	def test_Header(self) -> None:
		table =  createTable()
		header = table.RowGroups[0]

		self.assertIs(header, table.MoveFirstRowToHeader())
		self.assertEqual(3, table.RowGroupCount)

	def test_TwoHeaderRows(self) -> None:
		table = createTable()
		old =   table.RowGroups[0]
		old.AddRow(Row((Cell("Unit"), Cell("ms"))))

		header = table.MoveFirstRowToHeader()

		self.assertIsNot(old, header)
		self.assertTupleEqual((header, old), table.RowGroups[:2])
		self.assertListEqual(["Name"], [row.Cells[0].Value for row in header.Rows])
		self.assertListEqual(["Unit"], [row.Cells[0].Value for row in old.Rows])

	def test_Spans(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column())), ),
			rowGroups=(RowGroup(GroupKind.Body, (
				Row((Cell("a"), Cell("title"))),
				Row((Cell(), Cell())),
				Row((Cell("b"), Cell("c")))
			)), )
		)
		table.Rows[0].Cells[0].RowSpan = 2

		table.MoveFirstRowToHeader()

		self.assertEqual(1, table.Rows[0].Cells[0].RowSpan)
		self.assertFalse(isinstance(table.Rows[1].Cells[0], SpannedCell))
		self.assertTrue(MarkdownRenderer().IsValid(table))

	def test_ColumnSpan(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column())), ),
			rowGroups=(RowGroup(GroupKind.Body, (Row((Cell("title"), Cell())), Row((Cell("a"), Cell("b"))))), )
		)
		table.Rows[0].Cells[0].ColumnSpan = 2

		table.MoveFirstRowToHeader()

		self.assertEqual(2, table.Rows[0].Cells[0].ColumnSpan)
		self.assertIsInstance(table.Rows[0].Cells[1], SpannedCell)

	def test_Empty(self) -> None:
		table = Table(rowGroups=(RowGroup(GroupKind.Body), ))

		with self.assertRaises(EmptyTableError) as context:
			_ = table.MoveFirstRowToHeader()
		self.assertEqual("Table has no rows.", str(context.exception))


class MoveLastRowToFooter(Testcase):
	def test_Body(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column())), ),
			rowGroups=(
				RowGroup(GroupKind.Header, (Row((Cell("Name"), Cell("Value"))), )),
				RowGroup(GroupKind.Body, (Row((Cell("alpha"), Cell("1"))), Row((Cell("sum"), Cell("1")))))
			)
		)
		body =   table.RowGroups[1]
		row =    body.Rows[1]
		cell =   row.Cells[0]
		column = table.Columns[0]

		footer = table.MoveLastRowToFooter()

		self.assertIs(GroupKind.Footer, footer.Kind)
		self.assertIs(table, footer.Parent)
		self.assertTupleEqual((table.RowGroups[0], body, footer), table.RowGroups)
		self.assertTupleEqual((row, ), footer.Rows)
		self.assertIs(footer, row.Parent)
		self.assertIs(row, table.Rows[-1])
		self.assertEqual(1, body.RowCount)
		self.assertIs(cell, column.Cells[-1])
		self.assertIs(column, cell.Column)

	def test_ID(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ),
			rowGroups=(RowGroup(GroupKind.Body, (Row((Cell("a"), )), Row((Cell("b"), ), "last"))), )
		)

		footer = table.MoveLastRowToFooter()

		self.assertIs(footer.Rows[0], table.GetRow("last"))
		self.assertIs(footer, table.GetRow("last").Parent)

	def test_Footer(self) -> None:
		table =  createTable()
		footer = table.RowGroups[-1]

		self.assertIs(footer, table.MoveLastRowToFooter())
		self.assertEqual(3, table.RowGroupCount)

	def test_TwoFooterRows(self) -> None:
		table = createTable()
		old =   table.RowGroups[-1]
		old.AddRow(Row((Cell("mean"), Cell("0.5"))))

		footer = table.MoveLastRowToFooter()

		self.assertIsNot(old, footer)
		self.assertTupleEqual((old, footer), table.RowGroups[-2:])
		self.assertListEqual(["mean"], [row.Cells[0].Value for row in footer.Rows])
		self.assertListEqual(["sum"], [row.Cells[0].Value for row in old.Rows])

	def test_Spans(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column())), ),
			rowGroups=(RowGroup(GroupKind.Body, (
				Row((Cell("a"), Cell("b"))),
				Row((Cell("title"), Cell())),
				Row((Cell(), Cell()))
			)), )
		)
		anchor = table.Rows[1].Cells[0]
		anchor.SetSpan(2, 2)

		table.MoveLastRowToFooter()

		self.assertEqual(2, anchor.ColumnSpan)
		self.assertEqual(1, anchor.RowSpan)
		self.assertIsInstance(table.Rows[1].Cells[1], SpannedCell)
		self.assertFalse(isinstance(table.Rows[2].Cells[0], SpannedCell))
		self.assertFalse(isinstance(table.Rows[2].Cells[1], SpannedCell))

	def test_ColumnSpan(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column())), ),
			rowGroups=(RowGroup(GroupKind.Body, (Row((Cell("a"), Cell("b"))), Row((Cell("sum"), Cell())))), )
		)
		table.Rows[1].Cells[0].ColumnSpan = 2

		table.MoveLastRowToFooter()

		self.assertEqual(2, table.Rows[1].Cells[0].ColumnSpan)
		self.assertIsInstance(table.Rows[1].Cells[1], SpannedCell)

	def test_Empty(self) -> None:
		table = Table(rowGroups=(RowGroup(GroupKind.Body), ))

		with self.assertRaises(EmptyTableError) as context:
			_ = table.MoveLastRowToFooter()
		self.assertEqual("Table has no rows.", str(context.exception))
