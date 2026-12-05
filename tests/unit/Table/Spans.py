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
Unit tests for :mod:`pyTooling.Table`: cells spanning several columns and rows, and how adding and removing rows and
columns changes the spans.
"""
from pyTooling.Table   import GroupKind, SpanError, Cell, SpannedCell, Row, Column, RowGroup, ColumnGroup, Table
from pyTooling.Testing import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def createTable() -> Table:
	"""
	Create a table with a header row group of one row and a body row group of three rows, and four columns.

	The cells of the header row hold ``"h<column>"``, the cells of the body's first column ``"b<row>"``, the other body
	cells have no value.

	:returns: A table of 4 rows and 4 columns.
	"""
	return Table(
		columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column(), Column(), Column())), ),
		rowGroups=(
			RowGroup(GroupKind.Header, (Row((Cell("h0"), Cell(), Cell(), Cell("h3"))), )),
			RowGroup(GroupKind.Body, (
				Row((Cell("b1"), Cell(), Cell(), Cell())),
				Row((Cell("b2"), Cell(), Cell(), Cell())),
				Row((Cell("b3"), Cell(), Cell(), Cell()))
			))
		)
	)


def layout(table: Table) -> list[str]:
	"""
	Describe each position of a table: an anchor by its value and span, a spanned cell by its anchor's value.

	:param table: The table.
	:returns:     A string per row: ``"<value>:<columns>x<rows>"`` for a cell, ``"<<value>>"`` for a spanned cell.
	"""
	result = []
	for row in table.Rows:
		positions = []
		for cell in row.Cells:
			if isinstance(cell, SpannedCell):
				positions.append(f"<{cell.Anchor.Value}>")
			else:
				positions.append(f"{cell.Value}:{cell.ColumnSpan}x{cell.RowSpan}")

		result.append(" ".join(positions))

	return result


class Spans(Testcase):
	def test_Cell(self) -> None:
		cell = Cell("text")

		self.assertEqual(1, cell.ColumnSpan)
		self.assertEqual(1, cell.RowSpan)

		cell.SetSpan(1, 1)
		self.assertEqual(1, cell.ColumnSpan)

		with self.assertRaises(SpanError) as context:
			cell.ColumnSpan = 2
		self.assertEqual("Cell belongs to no table, so it can't span several columns or rows.", str(context.exception))

	def test_ColumnSpan(self) -> None:
		table = createTable()
		title = table.Rows[0].Cells[0]

		title.ColumnSpan = 3

		self.assertEqual(3, title.ColumnSpan)
		self.assertListEqual(["h0:3x1 <h0> <h0> h3:1x1", "b1:1x1 None:1x1 None:1x1 None:1x1"], layout(table)[:2])
		spanned = table.Rows[0].Cells[1]
		self.assertIsInstance(spanned, SpannedCell)
		self.assertIs(title, spanned.Anchor)
		self.assertIs(table.Rows[0], spanned.Parent)
		self.assertIs(table.Columns[1], spanned.Column)
		self.assertIs(spanned, table.Columns[1].Cells[0])

	def test_RowSpan(self) -> None:
		table = createTable()
		cell =  table.Rows[1].Cells[1]

		cell.RowSpan = 3

		self.assertListEqual(
			["b1:1x1 None:1x3 None:1x1 None:1x1", "b2:1x1 <None> None:1x1 None:1x1", "b3:1x1 <None> None:1x1 None:1x1"],
			layout(table)[1:]
		)

	def test_SetSpan(self) -> None:
		table = createTable()
		cell =  table.Rows[1].Cells[1]

		cell.SetSpan(3, 2)
		self.assertListEqual(
			["b1:1x1 None:3x2 <None> <None>", "b2:1x1 <None> <None> <None>", "b3:1x1 None:1x1 None:1x1 None:1x1"],
			layout(table)[1:]
		)

		cell.SetSpan(2, 3)
		self.assertListEqual(
			["b1:1x1 None:2x3 <None> None:1x1", "b2:1x1 <None> <None> None:1x1", "b3:1x1 <None> <None> None:1x1"],
			layout(table)[1:]
		)

		cell.SetSpan(1, 1)
		self.assertListEqual(
			["b1:1x1 None:1x1 None:1x1 None:1x1", "b2:1x1 None:1x1 None:1x1 None:1x1", "b3:1x1 None:1x1 None:1x1 None:1x1"],
			layout(table)[1:]
		)
		self.assertTrue(all(not isinstance(cell, SpannedCell) for cell in table.Columns[2].Cells))

	def test_Lengths(self) -> None:
		table = createTable()
		table.Rows[0].Cells[0].Value = "Title"
		table.Rows[0].Cells[0].ColumnSpan = 2

		self.assertEqual(2, table.Columns[0].MaxLength)
		self.assertEqual(2, table.Columns[0].MinLength)
		self.assertEqual(0, table.Columns[1].MaxLength)
		self.assertEqual(7, table.Rows[0].Length)

	def test_Checks(self) -> None:
		table = createTable()
		cell =  table.Rows[1].Cells[1]

		with self.assertRaises(ValueError) as context:
			cell.SetSpan(None, 1)
		self.assertEqual("Parameter 'columnSpan' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			cell.SetSpan(1, "2")
		self.assertEqual("Parameter 'rowSpan' is not of type 'int'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			cell.ColumnSpan = 0
		self.assertEqual("Parameter 'columnSpan' isn't positive.", str(context.exception))

		with self.assertRaises(SpanError) as context:
			cell.ColumnSpan = 4
		self.assertEqual("Span of 4 columns leaves the table.", str(context.exception))
		self.assertIsInstance(context.exception.__cause__, ValueError)

		with self.assertRaises(SpanError) as context:
			cell.RowSpan = 4
		self.assertEqual("Span of 4 rows leaves the row group.", str(context.exception))

		with self.assertRaises(SpanError) as context:
			table.Rows[0].Cells[0].RowSpan = 2
		self.assertEqual("Span of 2 rows leaves the row group.", str(context.exception))

		with self.assertRaises(SpanError) as context:
			table.Rows[0].Cells[2].ColumnSpan = 2
		self.assertEqual("Span covers a cell with a value or key-value-pairs.", str(context.exception))

		table.Rows[2].Cells[2]["format"] = "bold"
		with self.assertRaises(SpanError) as context:
			cell.SetSpan(2, 2)
		self.assertEqual("Span covers a cell with a value or key-value-pairs.", str(context.exception))

	def test_Overlap(self) -> None:
		table = createTable()
		table.Rows[1].Cells[1].SetSpan(2, 2)

		with self.assertRaises(SpanError) as context:
			table.Rows[1].Cells[0].ColumnSpan = 2
		self.assertEqual("Span covers a cell of another span.", str(context.exception))

		with self.assertRaises(SpanError) as context:
			table.Rows[2].Cells[0].ColumnSpan = 3
		self.assertEqual("Span covers a cell of another span.", str(context.exception))

		with self.assertRaises(SpanError) as context:
			table.Rows[2].Cells[1].ColumnSpan = 1
		self.assertEqual("Spanned cell has no span of its own.", str(context.exception))

	def test_SpannedCell_Checks(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = SpannedCell(None)
		self.assertEqual("Parameter 'anchor' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = SpannedCell(Row())
		self.assertEqual("Parameter 'anchor' is not of type 'Cell'.", str(context.exception))


class InsertIntoSpans(Testcase):
	def test_InsertRow(self) -> None:
		table = createTable()
		table.Rows[1].Cells[1].SetSpan(2, 2)

		table.InsertRow(2, Row((Cell("new"), Cell(), Cell(), Cell("x"))))

		self.assertListEqual(
			[
				"b1:1x1 None:2x3 <None> None:1x1",
				"new:1x1 <None> <None> x:1x1",
				"b2:1x1 <None> <None> None:1x1",
				"b3:1x1 None:1x1 None:1x1 None:1x1"
			],
			layout(table)[1:]
		)

	def test_InsertRow_Outside(self) -> None:
		table = createTable()
		table.Rows[1].Cells[1].SetSpan(2, 2)

		table.InsertRow(1, Row((Cell("above"), Cell("x"), Cell(), Cell())))
		table.InsertRow(5, Row((Cell("below"), Cell("y"), Cell(), Cell())))

		self.assertEqual(2, table.Rows[2].Cells[1].RowSpan)
		self.assertListEqual(["above", "b1", "b2", "b3", "below"], [row.Cells[0].Value for row in table.Rows[1:]])

	def test_InsertRow_Value(self) -> None:
		table = createTable()
		table.Rows[1].Cells[1].SetSpan(2, 2)

		with self.assertRaises(SpanError) as context:
			table.InsertRow(2, Row((Cell(), Cell(), Cell("x"), Cell())))
		self.assertEqual("Row is inserted into a span, but has a value at the span's columns.", str(context.exception))
		self.assertEqual(4, table.RowCount)

	def test_InsertColumn(self) -> None:
		table = createTable()
		table.Rows[0].Cells[0].ColumnSpan = 3

		table.InsertColumn(2, Column((Cell(), Cell("c1"), Cell("c2"), Cell("c3"))))

		self.assertListEqual(
			["h0:4x1 <h0> <h0> <h0> h3:1x1", "b1:1x1 None:1x1 c1:1x1 None:1x1 None:1x1"],
			layout(table)[:2]
		)

	def test_InsertColumn_Value(self) -> None:
		table = createTable()
		table.Rows[0].Cells[0].ColumnSpan = 3

		with self.assertRaises(SpanError) as context:
			table.InsertColumn(1, Column((Cell("x"), Cell(), Cell(), Cell())))
		self.assertEqual("Column is inserted into a span, but has a value at the span's rows.", str(context.exception))
		self.assertEqual(4, table.ColumnCount)

	def test_InsertColumnGroup(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Header, (Column(), )), ColumnGroup(GroupKind.Body, (Column(), ))),
			rowGroups=(RowGroup(GroupKind.Header, (Row((Cell("title"), Cell())), )), )
		)
		table.Rows[0].Cells[0].ColumnSpan = 2

		table.InsertColumnGroup(1, ColumnGroup(GroupKind.Body, (Column((Cell(), )), Column((Cell(), )))))

		self.assertListEqual(["title:4x1 <title> <title> <title>"], layout(table))

		with self.assertRaises(SpanError) as context:
			table.InsertColumnGroup(1, ColumnGroup(GroupKind.Body, (Column((Cell("x"), )), )))
		self.assertEqual("Column is inserted into a span, but has a value at the span's rows.", str(context.exception))


class RemoveFromSpans(Testcase):
	def test_RemoveRow_Covered(self) -> None:
		table = createTable()
		table.Rows[1].Cells[1].SetSpan(2, 3)
		row = table.Rows[2]

		table.RemoveRow(row)

		self.assertListEqual(["b1:1x1 None:2x2 <None> None:1x1", "b3:1x1 <None> <None> None:1x1"], layout(table)[1:])
		self.assertFalse(any(isinstance(cell, SpannedCell) for cell in row.Cells))

	def test_RemoveRow_Anchor(self) -> None:
		table =        createTable()
		anchor =       table.Rows[1].Cells[1]
		anchor.Value = "span"
		anchor.SetSpan(2, 3)
		row =          table.Rows[1]

		table.RemoveRow(row)

		self.assertListEqual(
			["b2:1x1 None:1x1 None:1x1 None:1x1", "b3:1x1 None:1x1 None:1x1 None:1x1"],
			layout(table)[1:]
		)
		self.assertIs(row, anchor.Parent)
		self.assertEqual(1, anchor.ColumnSpan)
		self.assertEqual(1, anchor.RowSpan)
		self.assertListEqual(["b1", "span", None, None], [cell.Value for cell in row.Cells])
		self.assertFalse(any(isinstance(cell, SpannedCell) for cell in row.Cells))

	def test_RemoveRow_Within(self) -> None:
		table =            createTable()
		title =            table.Rows[0].Cells[0]
		title.ColumnSpan = 3
		row =              table.Rows[0]

		table.RemoveRow(row)

		self.assertEqual(1, title.ColumnSpan)
		self.assertIs(row, title.Parent)
		self.assertFalse(any(isinstance(cell, SpannedCell) for cell in row.Cells))

	def test_RemoveRowGroup(self) -> None:
		table = createTable()
		body =  table.RowGroups[1]
		table.Rows[1].Cells[1].SetSpan(2, 3)

		table.RemoveRowGroup(body)

		self.assertEqual(1, body.Rows[0].Cells[1].RowSpan)
		self.assertFalse(any(isinstance(cell, SpannedCell) for row in body.Rows for cell in row.Cells))

	def test_RemoveColumn_Covered(self) -> None:
		table =            createTable()
		title =            table.Rows[0].Cells[0]
		title.ColumnSpan = 3
		column =           table.Columns[1]

		table.RemoveColumn(column)

		self.assertListEqual(["h0:2x1 <h0> h3:1x1"], layout(table)[:1])
		self.assertFalse(any(isinstance(cell, SpannedCell) for cell in column.Cells))

	def test_RemoveColumn_Anchor(self) -> None:
		table =        createTable()
		anchor =       table.Rows[1].Cells[1]
		anchor.Value = "span"
		anchor.SetSpan(2, 2)
		column =       table.Columns[1]

		table.RemoveColumn(column)

		self.assertListEqual(["b1:1x1 None:1x1 None:1x1", "b2:1x1 None:1x1 None:1x1"], layout(table)[1:3])
		self.assertIs(column, anchor.Column)
		self.assertEqual(1, anchor.ColumnSpan)
		self.assertEqual(1, anchor.RowSpan)
		self.assertListEqual([None, "span", None, None], [cell.Value for cell in column.Cells])
		self.assertFalse(any(isinstance(cell, SpannedCell) for cell in column.Cells))

	def test_RemoveColumnGroup(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Header, (Column(), Column())), ColumnGroup(GroupKind.Body, (Column(), ))),
			rowGroups=(RowGroup(GroupKind.Header, (Row((Cell("a"), Cell(), Cell())), Row((Cell("b"), Cell(), Cell())))), )
		)
		table.Rows[0].Cells[0].ColumnSpan = 3
		table.Rows[1].Cells[0].ColumnSpan = 2
		header = table.ColumnGroups[0]

		table.RemoveColumnGroup(header)

		self.assertListEqual(["None:1x1", "None:1x1"], layout(table))
		self.assertListEqual(["a", "b"], [cell.Value for cell in header.Columns[0].Cells])
		self.assertTrue(all(cell.ColumnSpan == 1 for cell in header.Columns[0].Cells))
		self.assertFalse(any(isinstance(cell, SpannedCell) for column in header.Columns for cell in column.Cells))

	def test_RemoveColumnGroup_Covered(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Header, (Column(), )), ColumnGroup(GroupKind.Body, (Column(), Column()))),
			rowGroups=(RowGroup(GroupKind.Header, (Row((Cell("a"), Cell(), Cell())), )), )
		)
		table.Rows[0].Cells[0].ColumnSpan = 3
		body = table.ColumnGroups[1]

		table.RemoveColumnGroup(body)

		self.assertListEqual(["a:1x1"], layout(table))
		self.assertFalse(any(isinstance(cell, SpannedCell) for column in body.Columns for cell in column.Cells))
