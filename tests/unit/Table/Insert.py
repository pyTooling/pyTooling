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
Unit tests for :mod:`pyTooling.Table`: adding and inserting rows and columns into a table and its groups.
"""
from pyTooling.Table   import GroupKind, AlreadyAttachedError, NotAttachedError, CellCountError, DuplicateRowError, \
                              DuplicateColumnError, Cell, Row, Column, RowGroup, ColumnGroup, Table
from pyTooling.Testing import Testcase

from .                 import rowValues, columnValues


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class InsertRows(Testcase):
	def test_Parent(self) -> None:
		table =   Table()
		columns = ColumnGroup(GroupKind.Body, parent=table)
		columnA = Column(columnID="a", parent=columns)
		columnB = Column(parent=columns)
		header =  RowGroup(GroupKind.Header, parent=table)
		row =     Row((Cell("Name"), Cell("Value")), "title", parent=header)

		self.assertTupleEqual((columnA, columnB), table.Columns)
		self.assertIs(header, row.Parent)
		self.assertIs(table, row.Root)
		self.assertIs(row, row.Cells[0].Parent)
		self.assertIs(columnA, row.Cells[0].Column)
		self.assertIs(row, table.GetRow("title"))
		self.assertIs(columnA, table.GetColumn("a"))

		with self.assertRaises(TypeError) as context:
			_ = Row(parent=table)
		self.assertEqual("Parameter 'parent' is not of type 'RowGroup'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = Column(parent=header)
		self.assertEqual("Parameter 'parent' is not of type 'ColumnGroup'.", str(context.exception))

		with self.assertRaises(TypeError):
			_ = Row(None, None, None, None, None, None, header)

	def test_RowGroup(self) -> None:
		table = Table(columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ))
		group = RowGroup(GroupKind.Body, parent=table)
		row2 =  Row((Cell(2), ))
		row4 =  Row((Cell(4), ))

		group.AddRow(row2)
		group.AddRow(row4)
		group.InsertRow(0, Row((Cell(1), )))
		group.AddRowBefore(Row((Cell(3), )), row4)
		group.AddRowAfter(Row((Cell(5), )), row4)

		self.assertListEqual([[1], [2], [3], [4], [5]], rowValues(table))
		self.assertListEqual([[1, 2, 3, 4, 5]], columnValues(table))
		self.assertEqual(5, group.RowCount)

	def test_RowGroup_Free(self) -> None:
		group = RowGroup(GroupKind.Body)
		row =   Row((Cell(1), Cell(2)), parent=group)

		self.assertIs(group, row.Parent)
		self.assertIsNone(row.Root)
		self.assertIsNone(row.Cells[0].Column)

	def test_RowGroup_Checks(self) -> None:
		table = Table(columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ))
		group = RowGroup(GroupKind.Body, (Row((Cell(1), ), "r1"), ), parent=table)
		other = RowGroup(GroupKind.Body)
		row =   Row((Cell(), ), parent=other)

		with self.assertRaises(ValueError) as context:
			group.InsertRow(2, Row((Cell(), )))
		self.assertEqual("Parameter 'index' is out of range 0..1.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			group.AddRow(None)
		self.assertEqual("Parameter 'row' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			group.AddRow(Column())
		self.assertEqual("Parameter 'row' is not of type 'Row'.", str(context.exception))

		with self.assertRaises(AlreadyAttachedError) as context:
			group.AddRow(row)
		self.assertEqual("Row belongs to a row group already.", str(context.exception))

		with self.assertRaises(CellCountError) as context:
			group.AddRow(Row())
		self.assertEqual("Row has 0 cells, but its table has 1 columns.", str(context.exception))

		with self.assertRaises(DuplicateRowError) as context:
			group.AddRow(Row((Cell(), ), "r1"))
		self.assertEqual("Table has a row with ID 'r1' already.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			group.AddRowBefore(Row((Cell(), )), None)
		self.assertEqual("Parameter 'before' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			group.AddRowAfter(Row((Cell(), )), Cell())
		self.assertEqual("Parameter 'after' is not of type 'Row'.", str(context.exception))

		with self.assertRaises(NotAttachedError) as context:
			group.AddRowAfter(Row((Cell(), )), row)
		self.assertEqual("Row isn't a row of this row group.", str(context.exception))
		self.assertIsInstance(context.exception.__cause__, ValueError)

	def test_Table(self) -> None:
		table =  Table(columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ))
		header = RowGroup(GroupKind.Header, (Row((Cell("h"), )), ), parent=table)
		body =   RowGroup(GroupKind.Body, parent=table)
		row2 =   Row((Cell(2), ))

		table.AddRow(row2)
		table.InsertRow(1, Row((Cell(1), )))
		table.AddRowAfter(Row((Cell(3), )), row2)
		table.AddRowBefore(Row((Cell("g"), )), header.Rows[0])
		table.InsertRow(table.RowCount, Row((Cell(4), )))

		self.assertListEqual([["g"], ["h"], [1], [2], [3], [4]], rowValues(table))
		self.assertListEqual([["g", "h", 1, 2, 3, 4]], columnValues(table))
		self.assertEqual(2, header.RowCount)
		self.assertEqual(4, body.RowCount)

	def test_Table_NoGroup(self) -> None:
		table = Table()
		table.AddRow(Row())
		table.InsertRow(0, Row())

		self.assertEqual(1, table.RowGroupCount)
		self.assertIs(GroupKind.Body, table.RowGroups[0].Kind)
		self.assertEqual(2, table.RowCount)

	def test_Table_Checks(self) -> None:
		table = Table()
		other = Table()
		row =   Row(parent=RowGroup(GroupKind.Body, parent=other))

		with self.assertRaises(ValueError) as context:
			table.InsertRow(None, Row())
		self.assertEqual("Parameter 'index' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			table.InsertRow("0", Row())
		self.assertEqual("Parameter 'index' is not of type 'int'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			table.InsertRow(1, Row())
		self.assertEqual("Parameter 'index' is out of range 0..0.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			table.AddRowBefore(Row(), None)
		self.assertEqual("Parameter 'before' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			table.AddRowBefore(Row(), Column())
		self.assertEqual("Parameter 'before' is not of type 'Row'.", str(context.exception))

		with self.assertRaises(NotAttachedError) as context:
			table.AddRowBefore(Row(), row)
		self.assertEqual("Row isn't a row of this table.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			table.AddRowAfter(Row(), None)
		self.assertEqual("Parameter 'after' is None.", str(context.exception))

		with self.assertRaises(NotAttachedError) as context:
			table.AddRowAfter(Row(), row)
		self.assertEqual("Row isn't a row of this table.", str(context.exception))


class InsertColumns(Testcase):
	def test_ColumnGroup(self) -> None:
		table =   Table(rowGroups=(RowGroup(GroupKind.Body, (Row(), Row())), ))
		group =   ColumnGroup(GroupKind.Body, parent=table)
		column2 = Column((Cell("b1"), Cell("b2")))
		column4 = Column((Cell("d1"), Cell("d2")))

		group.AddColumn(column2)
		group.AddColumn(column4)
		group.InsertColumn(0, Column((Cell("a1"), Cell("a2"))))
		group.AddColumnBefore(Column((Cell("c1"), Cell("c2"))), column4)
		group.AddColumnAfter(Column((Cell("e1"), Cell("e2"))), column4)

		self.assertListEqual([["a1", "b1", "c1", "d1", "e1"], ["a2", "b2", "c2", "d2", "e2"]], rowValues(table))
		self.assertListEqual([["a1", "a2"], ["b1", "b2"], ["c1", "c2"], ["d1", "d2"], ["e1", "e2"]], columnValues(table))
		self.assertIs(table.Rows[1], column4.Cells[1].Parent)

	def test_ColumnGroup_Checks(self) -> None:
		table =  Table(rowGroups=(RowGroup(GroupKind.Body, (Row(), )), ))
		group =  ColumnGroup(GroupKind.Body, (Column((Cell(), ), "c1"), ), parent=table)
		other =  ColumnGroup(GroupKind.Body)
		column = Column((Cell(), ), parent=other)

		with self.assertRaises(ValueError) as context:
			group.InsertColumn(-1, Column((Cell(), )))
		self.assertEqual("Parameter 'index' is out of range 0..1.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			group.AddColumn(None)
		self.assertEqual("Parameter 'column' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			group.AddColumn(Row())
		self.assertEqual("Parameter 'column' is not of type 'Column'.", str(context.exception))

		with self.assertRaises(AlreadyAttachedError) as context:
			group.AddColumn(column)
		self.assertEqual("Column belongs to a column group already.", str(context.exception))

		with self.assertRaises(CellCountError) as context:
			group.AddColumn(Column())
		self.assertEqual("Column has 0 cells, but its table has 1 rows.", str(context.exception))

		with self.assertRaises(DuplicateColumnError) as context:
			group.AddColumn(Column((Cell(), ), "c1"))
		self.assertEqual("Table has a column with ID 'c1' already.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			group.AddColumnBefore(Column((Cell(), )), None)
		self.assertEqual("Parameter 'before' is None.", str(context.exception))

		with self.assertRaises(NotAttachedError) as context:
			group.AddColumnBefore(Column((Cell(), )), column)
		self.assertEqual("Column isn't a column of this column group.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			group.AddColumnAfter(Column((Cell(), )), Row())
		self.assertEqual("Parameter 'after' is not of type 'Column'.", str(context.exception))

	def test_Table(self) -> None:
		table =   Table(rowGroups=(RowGroup(GroupKind.Body, (Row(), )), ))
		header =  ColumnGroup(GroupKind.Header, (Column((Cell("h"), )), ), parent=table)
		body =    ColumnGroup(GroupKind.Body, parent=table)
		column2 = Column((Cell(2), ))

		table.AddColumn(column2)
		table.InsertColumn(1, Column((Cell(1), )))
		table.AddColumnAfter(Column((Cell(3), )), column2)
		table.AddColumnBefore(Column((Cell("g"), )), header.Columns[0])
		table.InsertColumn(table.ColumnCount, Column((Cell(4), )))

		self.assertListEqual([["g", "h", 1, 2, 3, 4]], rowValues(table))
		self.assertListEqual([["g"], ["h"], [1], [2], [3], [4]], columnValues(table))
		self.assertEqual(2, header.ColumnCount)
		self.assertEqual(4, body.ColumnCount)

	def test_Table_NoGroup(self) -> None:
		table = Table()
		table.AddColumn(Column())
		table.InsertColumn(0, Column())

		self.assertEqual(1, table.ColumnGroupCount)
		self.assertIs(GroupKind.Body, table.ColumnGroups[0].Kind)
		self.assertEqual(2, table.ColumnCount)

	def test_Table_Checks(self) -> None:
		table =  Table()
		column = Column(parent=ColumnGroup(GroupKind.Body, parent=Table()))

		with self.assertRaises(ValueError) as context:
			table.InsertColumn(None, Column())
		self.assertEqual("Parameter 'index' is None.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			table.InsertColumn(2, Column())
		self.assertEqual("Parameter 'index' is out of range 0..0.", str(context.exception))

		with self.assertRaises(NotAttachedError) as context:
			table.AddColumnBefore(Column(), column)
		self.assertEqual("Column isn't a column of this table.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			table.AddColumnAfter(Column(), None)
		self.assertEqual("Parameter 'after' is None.", str(context.exception))

		with self.assertRaises(NotAttachedError) as context:
			table.AddColumnAfter(Column(), column)
		self.assertEqual("Column isn't a column of this table.", str(context.exception))
