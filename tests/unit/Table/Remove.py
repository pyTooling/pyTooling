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
Unit tests for :mod:`pyTooling.Table`: removing and deleting rows, columns and groups.
"""
from pyTooling.Table   import GroupKind, NotAttachedError, Cell, Row, Column, RowGroup, ColumnGroup, Table
from pyTooling.Testing import Testcase

from .                 import rowValues, columnValues


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def createTable() -> Table:
	"""
	Create a table with a header and a body row group, and a header and a body column group.

	:returns: A table of 3 rows and 3 columns, whose cells hold ``"<column><row>"``.
	"""
	return Table(
		columnGroups=(
			ColumnGroup(GroupKind.Header, (Column(columnID="a"), )),
			ColumnGroup(GroupKind.Body, (Column(columnID="b"), Column(columnID="c")))
		),
		rowGroups=(
			RowGroup(GroupKind.Header, (Row((Cell("a1"), Cell("b1"), Cell("c1")), 1), )),
			RowGroup(GroupKind.Body, (
				Row((Cell("a2"), Cell("b2"), Cell("c2")), 2),
				Row((Cell("a3"), Cell("b3"), Cell("c3")), 3)
			))
		)
	)


class RemoveRows(Testcase):
	def test_RemoveRow(self) -> None:
		table = createTable()
		row =   table.GetRow(2)
		cell =  row.Cells[1]

		table.RemoveRow(row)

		self.assertListEqual([["a1", "b1", "c1"], ["a3", "b3", "c3"]], rowValues(table))
		self.assertListEqual([["a1", "a3"], ["b1", "b3"], ["c1", "c3"]], columnValues(table))
		self.assertFalse(table.ContainsRow(2))
		self.assertIsNone(row.Parent)
		self.assertIsNone(row.Root)
		self.assertListEqual(["a2", "b2", "c2"], [cell.Value for cell in row.Cells])
		self.assertIs(row, cell.Parent)
		self.assertIsNone(cell.Column)
		self.assertIsNone(cell.Root)

	def test_RemoveRow_ReAdd(self) -> None:
		table = createTable()
		row =   table.GetRow(1)

		table.RowGroups[0].RemoveRow(row)
		table.AddRow(row)

		self.assertListEqual([["a2", "b2", "c2"], ["a3", "b3", "c3"], ["a1", "b1", "c1"]], rowValues(table))
		self.assertListEqual([["a2", "a3", "a1"], ["b2", "b3", "b1"], ["c2", "c3", "c1"]], columnValues(table))
		self.assertIs(row, table.GetRow(1))

	def test_DeleteRow(self) -> None:
		table =       createTable()
		row =         table.GetRow(3)
		cell =        row.Cells[0]
		row["key"] =  1
		cell["key"] = 2

		table.DeleteRow(row)

		self.assertListEqual([["a1", "b1", "c1"], ["a2", "b2", "c2"]], rowValues(table))
		self.assertTupleEqual((), row.Cells)
		self.assertEqual(0, len(row))
		self.assertIsNone(cell.Parent)
		self.assertIsNone(cell.Column)
		self.assertEqual(0, len(cell))
		self.assertEqual("a3", cell.Value)

	def test_RemoveRowGroup(self) -> None:
		table =  createTable()
		header = table.RowGroups[0]

		table.RemoveRowGroup(header)

		self.assertListEqual([["a2", "b2", "c2"], ["a3", "b3", "c3"]], rowValues(table))
		self.assertListEqual([["a2", "a3"], ["b2", "b3"], ["c2", "c3"]], columnValues(table))
		self.assertIsNone(header.Parent)
		self.assertIs(header, header.Rows[0].Parent)
		self.assertIsNone(header.Rows[0].Root)
		self.assertFalse(table.ContainsRow(1))

	def test_RowGroup_Free(self) -> None:
		group = RowGroup(GroupKind.Body)
		row =   Row((Cell(), ), parent=group)

		group.RemoveRow(row)

		self.assertEqual(0, group.RowCount)
		self.assertIsNone(row.Parent)

	def test_Checks(self) -> None:
		table = createTable()
		row =   Row()

		group = table.RowGroups[0]
		for remove in (table.RemoveRow, table.DeleteRow, group.RemoveRow, group.DeleteRow):
			with self.subTest(remove.__name__):
				with self.assertRaises(ValueError) as context:
					remove(None)
				self.assertEqual("Parameter 'row' is None.", str(context.exception))

				with self.assertRaises(TypeError) as context:
					remove(Column())
				self.assertEqual("Parameter 'row' is not of type 'Row'.", str(context.exception))

				with self.assertRaises(NotAttachedError):
					remove(row)

		with self.assertRaises(NotAttachedError) as context:
			table.RowGroups[0].RemoveRow(table.GetRow(2))
		self.assertEqual("Row isn't a row of this row group.", str(context.exception))

		with self.assertRaises(NotAttachedError) as context:
			table.RemoveRow(row)
		self.assertEqual("Row isn't a row of this table.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			table.RemoveRowGroup(None)
		self.assertEqual("Parameter 'rowGroup' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			table.RemoveRowGroup(table.ColumnGroups[0])
		self.assertEqual("Parameter 'rowGroup' is not of type 'RowGroup'.", str(context.exception))

		with self.assertRaises(NotAttachedError) as context:
			table.RemoveRowGroup(RowGroup(GroupKind.Body))
		self.assertEqual("Row group isn't a row group of this table.", str(context.exception))


class RemoveColumns(Testcase):
	def test_RemoveColumn(self) -> None:
		table =  createTable()
		column = table.GetColumn("b")
		cell =   column.Cells[2]

		table.RemoveColumn(column)

		self.assertListEqual([["a1", "c1"], ["a2", "c2"], ["a3", "c3"]], rowValues(table))
		self.assertFalse(table.ContainsColumn("b"))
		self.assertIsNone(column.Parent)
		self.assertIsNone(column.Root)
		self.assertListEqual(["b1", "b2", "b3"], [cell.Value for cell in column.Cells])
		self.assertIs(column, cell.Column)
		self.assertIsNone(cell.Parent)
		self.assertIsNone(cell.Root)

	def test_RemoveColumn_ReAdd(self) -> None:
		table =  createTable()
		column = table.GetColumn("a")

		table.ColumnGroups[0].RemoveColumn(column)
		table.InsertColumn(1, column)

		self.assertListEqual([["b1", "a1", "c1"], ["b2", "a2", "c2"], ["b3", "a3", "c3"]], rowValues(table))
		self.assertListEqual([["b1", "b2", "b3"], ["a1", "a2", "a3"], ["c1", "c2", "c3"]], columnValues(table))

	def test_DeleteColumn(self) -> None:
		table =         createTable()
		column =        table.GetColumn("c")
		cell =          column.Cells[0]
		column["key"] = 1
		cell["key"] =   2

		table.DeleteColumn(column)

		self.assertListEqual([["a1", "b1"], ["a2", "b2"], ["a3", "b3"]], rowValues(table))
		self.assertTupleEqual((), column.Cells)
		self.assertEqual(0, len(column))
		self.assertIsNone(cell.Parent)
		self.assertIsNone(cell.Column)
		self.assertEqual(0, len(cell))
		self.assertEqual("c1", cell.Value)

	def test_RemoveColumnGroup(self) -> None:
		table = createTable()
		body =  table.ColumnGroups[1]

		table.RemoveColumnGroup(body)

		self.assertListEqual([["a1"], ["a2"], ["a3"]], rowValues(table))
		self.assertListEqual(["b1", "b2", "b3"], [cell.Value for cell in body.Columns[0].Cells])
		self.assertListEqual(["c1", "c2", "c3"], [cell.Value for cell in body.Columns[1].Cells])
		self.assertIsNone(body.Parent)
		self.assertIsNone(body.Columns[0].Cells[0].Parent)
		self.assertFalse(table.ContainsColumn("b"))

	def test_Checks(self) -> None:
		table =  createTable()
		column = Column()

		group = table.ColumnGroups[0]
		for remove in (table.RemoveColumn, table.DeleteColumn, group.RemoveColumn, group.DeleteColumn):
			with self.subTest(remove.__name__):
				with self.assertRaises(ValueError) as context:
					remove(None)
				self.assertEqual("Parameter 'column' is None.", str(context.exception))

				with self.assertRaises(TypeError) as context:
					remove(Row())
				self.assertEqual("Parameter 'column' is not of type 'Column'.", str(context.exception))

				with self.assertRaises(NotAttachedError):
					remove(column)

		with self.assertRaises(NotAttachedError) as context:
			table.ColumnGroups[0].RemoveColumn(table.GetColumn("b"))
		self.assertEqual("Column isn't a column of this column group.", str(context.exception))

		with self.assertRaises(NotAttachedError) as context:
			table.RemoveColumn(column)
		self.assertEqual("Column isn't a column of this table.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			table.RemoveColumnGroup(None)
		self.assertEqual("Parameter 'columnGroup' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			table.RemoveColumnGroup(table.RowGroups[0])
		self.assertEqual("Parameter 'columnGroup' is not of type 'ColumnGroup'.", str(context.exception))

		with self.assertRaises(NotAttachedError) as context:
			table.RemoveColumnGroup(ColumnGroup(GroupKind.Body))
		self.assertEqual("Column group isn't a column group of this table.", str(context.exception))
