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
Unit tests for :mod:`pyTooling.Table`: constructing cells, rows, columns and groups, and the checks of their parameters.
"""
from pyTooling.Table   import GroupKind, AlreadyAttachedError, Cell, Row, Column, RowGroup, ColumnGroup
from pyTooling.Testing import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Elements(Testcase):
	def test_Cell(self) -> None:
		cell = Cell()

		self.assertIsNone(cell.Value)
		self.assertIsNone(cell.Parent)
		self.assertIsNone(cell.Column)
		self.assertEqual(0, cell.Length)
		self.assertEqual(0, len(cell), "A new cell has no key-value-pairs.")

	def test_Cell_Value(self) -> None:
		cell = Cell("text", None, None, {"format": "bold"})

		self.assertEqual("text", cell.Value)
		self.assertEqual(4, cell.Length)
		self.assertEqual("bold", cell["format"])

		cell.Value = (1, 2)
		self.assertEqual(2, cell.Length)

		cell.Value = 5
		with self.assertRaises(TypeError):
			_ = cell.Length

	def test_Cell_KeyValuePairs(self) -> None:
		with self.assertRaises(TypeError):
			_ = Cell("text", keyValuePairs=["format"])

	def test_Row(self) -> None:
		row = Row()

		self.assertIsNone(row.ID)
		self.assertIsNone(row.Value)
		self.assertIsNone(row.Parent)
		self.assertTupleEqual((), row.Cells)
		self.assertEqual(0, row.CellCount)
		self.assertEqual(0, row.Length)

	def test_Row_Cells(self) -> None:
		cell1 = Cell("ab")
		cell2 = Cell("cde")
		row =   Row((cell1, cell2), "r1", "value", None, None, {"key": 1})

		self.assertEqual("r1", row.ID)
		self.assertEqual("value", row.Value)
		self.assertEqual(1, row["key"])
		self.assertTupleEqual((cell1, cell2), row.Cells)
		self.assertEqual(2, row.CellCount)
		self.assertEqual(5, row.Length)
		self.assertIs(row, cell1.Parent)
		self.assertIsNone(cell1.Column)

	def test_Row_Checks(self) -> None:
		cell = Cell()

		with self.assertRaises(TypeError) as context:
			_ = Row(1)
		self.assertEqual("Parameter 'cells' is not iterable.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = Row((None, ))
		self.assertEqual("An element of parameter 'cells' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = Row(("text", ))
		self.assertEqual("An element of parameter 'cells' is not of type 'Cell'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = Row((cell, cell))
		self.assertEqual("An element of parameter 'cells' is given twice.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = Row(rowID=[1])
		self.assertEqual("Parameter 'rowID' is not hashable.", str(context.exception))

		_ = Row((cell, ))
		with self.assertRaises(AlreadyAttachedError) as context:
			_ = Row((cell, ))
		self.assertEqual("Cell belongs to a row or a column already.", str(context.exception))
		self.assertIsInstance(context.exception.__cause__, ValueError)

	def test_Column(self) -> None:
		column = Column()

		self.assertIsNone(column.ID)
		self.assertIsNone(column.Value)
		self.assertIsNone(column.Parent)
		self.assertTupleEqual((), column.Cells)
		self.assertEqual(0, column.CellCount)
		self.assertEqual(0, column.MinLength)
		self.assertEqual(0, column.MaxLength)

	def test_Column_Cells(self) -> None:
		cell1 =  Cell("ab")
		cell2 =  Cell("cde")
		cell3 =  Cell()
		column = Column((cell1, cell2, cell3), "c1", "value", None, None, {"key": 1})

		self.assertEqual("c1", column.ID)
		self.assertEqual("value", column.Value)
		self.assertEqual(1, column["key"])
		self.assertTupleEqual((cell1, cell2, cell3), column.Cells)
		self.assertEqual(3, column.CellCount)
		self.assertEqual(0, column.MinLength)
		self.assertEqual(3, column.MaxLength)
		self.assertIs(column, cell1.Column)
		self.assertIsNone(cell1.Parent)

	def test_Column_Checks(self) -> None:
		cell = Cell()

		with self.assertRaises(TypeError) as context:
			_ = Column(1)
		self.assertEqual("Parameter 'cells' is not iterable.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = Column(columnID={})
		self.assertEqual("Parameter 'columnID' is not hashable.", str(context.exception))

		_ = Row((cell, ))
		with self.assertRaises(AlreadyAttachedError) as context:
			_ = Column((cell, ))
		self.assertEqual("Cell belongs to a row or a column already.", str(context.exception))

	def test_RowGroup(self) -> None:
		row1 =  Row()
		row2 =  Row()
		group = RowGroup(GroupKind.Header, (row1, row2), "value", {"key": 1})

		self.assertIs(GroupKind.Header, group.Kind)
		self.assertEqual("value", group.Value)
		self.assertEqual(1, group["key"])
		self.assertTupleEqual((row1, row2), group.Rows)
		self.assertEqual(2, group.RowCount)
		self.assertIs(group, row1.Parent)

	def test_RowGroup_Checks(self) -> None:
		row = Row()

		with self.assertRaises(ValueError) as context:
			_ = RowGroup(None)
		self.assertEqual("Parameter 'kind' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = RowGroup("Body")
		self.assertEqual("Parameter 'kind' is not of type 'GroupKind'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = RowGroup(GroupKind.Body, 1)
		self.assertEqual("Parameter 'rows' is not iterable.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = RowGroup(GroupKind.Body, (None, ))
		self.assertEqual("An element of parameter 'rows' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = RowGroup(GroupKind.Body, (Column(), ))
		self.assertEqual("An element of parameter 'rows' is not of type 'Row'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = RowGroup(GroupKind.Body, (row, row))
		self.assertEqual("An element of parameter 'rows' is given twice.", str(context.exception))

		_ = RowGroup(GroupKind.Body, (row, ))
		with self.assertRaises(AlreadyAttachedError) as context:
			_ = RowGroup(GroupKind.Body, (row, ))
		self.assertEqual("Row belongs to a row group already.", str(context.exception))

	def test_ColumnGroup(self) -> None:
		column1 = Column()
		column2 = Column()
		group =   ColumnGroup(GroupKind.Footer, (column1, column2), "value", {"key": 1})

		self.assertIs(GroupKind.Footer, group.Kind)
		self.assertEqual("value", group.Value)
		self.assertEqual(1, group["key"])
		self.assertTupleEqual((column1, column2), group.Columns)
		self.assertEqual(2, group.ColumnCount)
		self.assertIs(group, column1.Parent)

	def test_ColumnGroup_Checks(self) -> None:
		column = Column()

		with self.assertRaises(ValueError) as context:
			_ = ColumnGroup(None)
		self.assertEqual("Parameter 'kind' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = ColumnGroup(GroupKind.Body, 1)
		self.assertEqual("Parameter 'columns' is not iterable.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = ColumnGroup(GroupKind.Body, (None, ))
		self.assertEqual("An element of parameter 'columns' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = ColumnGroup(GroupKind.Body, (Row(), ))
		self.assertEqual("An element of parameter 'columns' is not of type 'Column'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = ColumnGroup(GroupKind.Body, (column, column))
		self.assertEqual("An element of parameter 'columns' is given twice.", str(context.exception))

		_ = ColumnGroup(GroupKind.Body, (column, ))
		with self.assertRaises(AlreadyAttachedError) as context:
			_ = ColumnGroup(GroupKind.Body, (column, ))
		self.assertEqual("Column belongs to a column group already.", str(context.exception))
