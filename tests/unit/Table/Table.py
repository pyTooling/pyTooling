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
Unit tests for :mod:`pyTooling.Table`: constructing a table from its groups, the IDs of rows and columns, and adding
groups.
"""
from pyTooling.Table   import GroupKind, AlreadyAttachedError, CellCountError, DuplicateRowError, \
                              DuplicateColumnError, Cell, Row, Column, RowGroup, ColumnGroup, Table
from pyTooling.Testing import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Construction(Testcase):
	def test_Table(self) -> None:
		table = Table()

		self.assertIsNone(table.ID)
		self.assertIsNone(table.Title)
		self.assertIsNone(table.Value)
		self.assertTupleEqual((), table.RowGroups)
		self.assertTupleEqual((), table.ColumnGroups)
		self.assertEqual(0, table.RowGroupCount)
		self.assertEqual(0, table.ColumnGroupCount)
		self.assertTupleEqual((), table.Rows)
		self.assertTupleEqual((), table.Columns)
		self.assertEqual(0, table.RowCount)
		self.assertEqual(0, table.ColumnCount)
		self.assertEqual(0, len(table), "A new table has no key-value-pairs.")

	def test_Table_Title(self) -> None:
		table = Table("t1", "Results", None, None, "value", None, None, {"key": 1})

		self.assertEqual("t1", table.ID)
		self.assertEqual("Results", table.Title)
		self.assertEqual("value", table.Value)
		self.assertEqual(1, table["key"])

		table.Title = "Summary"
		self.assertEqual("Summary", table.Title)

		with self.assertRaises(TypeError) as context:
			table.Title = 1
		self.assertEqual("Parameter 'title' is not of type 'str'.", str(context.exception))

	def test_Table_Groups(self) -> None:
		columnA = Column(columnID="a")
		columnB = Column(columnID="b")
		columns = ColumnGroup(GroupKind.Body, (columnA, columnB))
		cellA1 =  Cell("Name")
		cellB1 =  Cell("Value")
		cellA2 =  Cell("x")
		cellB2 =  Cell("12")
		row1 =    Row((cellA1, cellB1), "title")
		row2 =    Row((cellA2, cellB2), 2)
		header =  RowGroup(GroupKind.Header, (row1, ))
		body =    RowGroup(GroupKind.Body, (row2, ))
		table =   Table(columnGroups=(columns, ), rowGroups=(header, body))

		self.assertTupleEqual((header, body), table.RowGroups)
		self.assertTupleEqual((columns, ), table.ColumnGroups)
		self.assertTupleEqual((row1, row2), table.Rows)
		self.assertTupleEqual((columnA, columnB), table.Columns)
		self.assertEqual(2, table.RowCount)
		self.assertEqual(2, table.ColumnCount)
		self.assertIs(table, header.Parent)
		self.assertIs(table, columns.Parent)
		self.assertIs(table, row1.Root)
		self.assertIs(table, columnA.Root)
		self.assertIs(table, cellB2.Root)
		self.assertIs(row2, cellB2.Parent)
		self.assertIs(columnB, cellB2.Column)
		self.assertTupleEqual((cellA1, cellA2), columnA.Cells)
		self.assertTupleEqual((cellB1, cellB2), columnB.Cells)
		self.assertEqual(4, columnA.MaxLength)
		self.assertEqual(1, columnA.MinLength)

	def test_Table_IDs(self) -> None:
		row1 = Row((Cell(), Cell()), "r1")
		row2 = Row((Cell(), Cell()))
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(columnID="c1"), Column())), ),
			rowGroups=(RowGroup(GroupKind.Body, (row1, row2)), )
		)

		self.assertTrue(table.ContainsRow("r1"))
		self.assertFalse(table.ContainsRow("r2"))
		self.assertIs(row1, table.GetRow("r1"))
		self.assertTrue(table.ContainsColumn("c1"))
		self.assertFalse(table.ContainsColumn("c2"))
		self.assertIs(table.Columns[0], table.GetColumn("c1"))

		with self.assertRaises(KeyError):
			_ = table.GetRow("r2")

		with self.assertRaises(KeyError):
			_ = table.GetColumn("c2")

	def test_Table_Iterate(self) -> None:
		table =  Table(
			columnGroups=(ColumnGroup(GroupKind.Header, (Column(columnID=1), )), ColumnGroup(GroupKind.Body, (Column(), ))),
			rowGroups=(RowGroup(GroupKind.Header), RowGroup(GroupKind.Body))
		)

		self.assertListEqual(list(table.Columns), list(table.IterateColumns()))
		self.assertListEqual([table.Columns[0]], list(table.IterateColumns(lambda column: column.ID is not None)))
		self.assertListEqual([], list(table.IterateRows()))
		self.assertListEqual([], list(table.IterateRows(lambda row: True)))

	def test_Table_Checks(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Table([1])
		self.assertEqual("Parameter 'tableID' is not hashable.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = Table(title=1)
		self.assertEqual("Parameter 'title' is not of type 'str'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = Table(columnGroups=1)
		self.assertEqual("Parameter 'columnGroups' is not iterable.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = Table(columnGroups=(None, ))
		self.assertEqual("An element of parameter 'columnGroups' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = Table(columnGroups=(RowGroup(GroupKind.Body), ))
		self.assertEqual("An element of parameter 'columnGroups' is not of type 'ColumnGroup'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = Table(rowGroups=1)
		self.assertEqual("Parameter 'rowGroups' is not iterable.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = Table(rowGroups=(None, ))
		self.assertEqual("An element of parameter 'rowGroups' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = Table(rowGroups=(ColumnGroup(GroupKind.Body), ))
		self.assertEqual("An element of parameter 'rowGroups' is not of type 'RowGroup'.", str(context.exception))

	def test_Table_Owned(self) -> None:
		columns = ColumnGroup(GroupKind.Body)
		rows =    RowGroup(GroupKind.Body)
		_ =       Table(columnGroups=(columns, ), rowGroups=(rows, ))

		with self.assertRaises(AlreadyAttachedError) as context:
			_ = Table(columnGroups=(columns, ))
		self.assertEqual("Column group belongs to a table already.", str(context.exception))

		with self.assertRaises(AlreadyAttachedError) as context:
			_ = Table(rowGroups=(rows, ))
		self.assertEqual("Row group belongs to a table already.", str(context.exception))

	def test_Table_CellCount(self) -> None:
		with self.assertRaises(CellCountError) as context:
			_ = Table(columnGroups=(ColumnGroup(GroupKind.Body, (Column((Cell(), )), )), ))
		self.assertEqual("Column has 1 cells, but the table has 0 rows.", str(context.exception))

		with self.assertRaises(CellCountError) as context:
			_ = Table(rowGroups=(RowGroup(GroupKind.Body, (Row((Cell(), )), )), ))
		self.assertEqual("Row has 1 cells, but the table has 0 columns.", str(context.exception))

	def test_Table_DuplicateIDs(self) -> None:
		with self.assertRaises(DuplicateColumnError) as context:
			_ = Table(columnGroups=(ColumnGroup(GroupKind.Body, (Column(columnID="c"), Column(columnID="c"))), ))
		self.assertEqual("Column group has two columns with ID 'c'.", str(context.exception))
		self.assertEqual("c", context.exception.ColumnID)

		with self.assertRaises(DuplicateColumnError) as context:
			_ = Table(columnGroups=(
				ColumnGroup(GroupKind.Header, (Column(columnID="c"), )),
				ColumnGroup(GroupKind.Body, (Column(columnID="c"), ))
			))
		self.assertEqual("Table has a column with ID 'c' already.", str(context.exception))

		with self.assertRaises(DuplicateRowError) as context:
			_ = Table(rowGroups=(RowGroup(GroupKind.Body, (Row(rowID=1), Row(rowID=1))), ))
		self.assertEqual("Row group has two rows with ID '1'.", str(context.exception))
		self.assertEqual(1, context.exception.RowID)

		with self.assertRaises(DuplicateRowError) as context:
			_ = Table(rowGroups=(RowGroup(GroupKind.Header, (Row(rowID=1), )), RowGroup(GroupKind.Body, (Row(rowID=1), ))))
		self.assertEqual("Table has a row with ID '1' already.", str(context.exception))


class Groups(Testcase):
	def test_Parent(self) -> None:
		table =   Table()
		columns = ColumnGroup(GroupKind.Body, parent=table)
		header =  RowGroup(GroupKind.Header, parent=table)

		self.assertIs(table, columns.Parent)
		self.assertIs(table, header.Parent)
		self.assertTupleEqual((columns, ), table.ColumnGroups)
		self.assertTupleEqual((header, ), table.RowGroups)

		with self.assertRaises(TypeError) as context:
			_ = RowGroup(GroupKind.Body, parent=columns)
		self.assertEqual("Parameter 'parent' is not of type 'Table'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = ColumnGroup(GroupKind.Body, parent=header)
		self.assertEqual("Parameter 'parent' is not of type 'Table'.", str(context.exception))

		with self.assertRaises(TypeError):
			_ = RowGroup(GroupKind.Body, None, None, None, table)

	def test_AddRowGroup(self) -> None:
		table =  Table(columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ))
		body =   RowGroup(GroupKind.Body, (Row((Cell("b"), )), ))
		header = RowGroup(GroupKind.Header, (Row((Cell("h"), )), ))
		footer = RowGroup(GroupKind.Footer, (Row((Cell("f"), )), ))

		table.AddRowGroup(body)
		table.InsertRowGroup(0, header)
		table.AddRowGroup(footer)

		self.assertTupleEqual((header, body, footer), table.RowGroups)
		self.assertListEqual(["h", "b", "f"], [cell.Value for cell in table.Columns[0].Cells])

	def test_InsertRowGroup(self) -> None:
		table = Table(columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ))
		body1 = RowGroup(GroupKind.Body, (Row((Cell(1), )), Row((Cell(2), ))))
		body2 = RowGroup(GroupKind.Body, (Row((Cell(5), )), ))
		body3 = RowGroup(GroupKind.Body, (Row((Cell(3), )), Row((Cell(4), ))))

		table.AddRowGroup(body1)
		table.AddRowGroup(body2)
		table.InsertRowGroup(1, body3)

		self.assertListEqual([1, 2, 3, 4, 5], [cell.Value for cell in table.Columns[0].Cells])
		self.assertListEqual([1, 2, 3, 4, 5], [row.Cells[0].Value for row in table.Rows])

	def test_InsertRowGroup_Checks(self) -> None:
		table = Table()

		with self.assertRaises(ValueError) as context:
			table.InsertRowGroup(None, RowGroup(GroupKind.Body))
		self.assertEqual("Parameter 'index' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			table.InsertRowGroup("0", RowGroup(GroupKind.Body))
		self.assertEqual("Parameter 'index' is not of type 'int'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			table.InsertRowGroup(1, RowGroup(GroupKind.Body))
		self.assertEqual("Parameter 'index' is out of range 0..0.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			table.AddRowGroup(None)
		self.assertEqual("Parameter 'rowGroup' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			table.AddRowGroup(ColumnGroup(GroupKind.Body))
		self.assertEqual("Parameter 'rowGroup' is not of type 'RowGroup'.", str(context.exception))

	def test_AddColumnGroup(self) -> None:
		table =  Table(rowGroups=(RowGroup(GroupKind.Body, (Row(), Row())), ))
		body =   ColumnGroup(GroupKind.Body, (Column((Cell("b1"), Cell("b2"))), ))
		header = ColumnGroup(GroupKind.Header, (Column((Cell("h1"), Cell("h2"))), ))

		table.AddColumnGroup(body)
		table.InsertColumnGroup(0, header)

		self.assertTupleEqual((header, body), table.ColumnGroups)
		self.assertListEqual([["h1", "b1"], ["h2", "b2"]], [[cell.Value for cell in row.Cells] for row in table.Rows])
		self.assertIs(table.Rows[1], table.Columns[0].Cells[1].Parent)

	def test_InsertColumnGroup_Checks(self) -> None:
		table = Table()

		with self.assertRaises(ValueError) as context:
			table.InsertColumnGroup(None, ColumnGroup(GroupKind.Body))
		self.assertEqual("Parameter 'index' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			table.InsertColumnGroup(0.0, ColumnGroup(GroupKind.Body))
		self.assertEqual("Parameter 'index' is not of type 'int'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			table.InsertColumnGroup(-1, ColumnGroup(GroupKind.Body))
		self.assertEqual("Parameter 'index' is out of range 0..0.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			table.AddColumnGroup(None)
		self.assertEqual("Parameter 'columnGroup' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			table.AddColumnGroup(RowGroup(GroupKind.Body))
		self.assertEqual("Parameter 'columnGroup' is not of type 'ColumnGroup'.", str(context.exception))
