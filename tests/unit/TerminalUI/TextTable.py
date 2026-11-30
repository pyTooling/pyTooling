# ==================================================================================================================== #
#             _____           _ _             _____                   _             _ _   _ ___                        #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _|_   _|__ _ __ _ __ ___ (_)_ __   __ _| | | | |_ _|                       #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` | | |/ _ \ '__| '_ ` _ \| | '_ \ / _` | | | | || |                        #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |_| |  __/ |  | | | | | | | | | | (_| | | |_| || |                        #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)_|\___|_|  |_| |_| |_|_|_| |_|\__,_|_|\___/|___|                       #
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
Unit tests for :class:`pyTooling.TerminalUI.TextTable`.
"""
from pyTooling.TerminalUI import TextTable
from pyTooling.Testing    import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Instantiation(Testcase):
	def test_Header(self) -> None:
		table = TextTable("ID", "TITLE")

		self.assertTupleEqual(("ID", "TITLE"), table.Header)
		self.assertListEqual([], table.Rows)
		self.assertEqual("  ", table.Separator)
		self.assertEqual(0, len(table))

	def test_Separator(self) -> None:
		table = TextTable("ID", "TITLE", separator=" | ")

		self.assertEqual(" | ", table.Separator)

	def test_Header_Empty(self) -> None:
		with self.assertRaises(ValueError) as context:
			TextTable()

		self.assertEqual("Parameter 'header' is empty.", str(context.exception))

	def test_Header_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			TextTable("ID", None)

		self.assertEqual("Column title 1 in parameter 'header' is None.", str(context.exception))

	def test_Header_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			TextTable("ID", 2)

		self.assertEqual("Column title 1 in parameter 'header' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Separator_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			TextTable("ID", separator=None)

		self.assertEqual("Parameter 'separator' is None.", str(context.exception))

	def test_Separator_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			TextTable("ID", separator=2)

		self.assertEqual("Parameter 'separator' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)


class AddRow(Testcase):
	def test_AddRow(self) -> None:
		table = TextTable("ID", "TITLE")
		table.AddRow("VM1", "A finding")
		table.AddRow("VM2", "Another finding")

		self.assertEqual(2, len(table))
		self.assertListEqual([("VM1", "A finding"), ("VM2", "Another finding")], table.Rows)

	def test_AddRow_CellCount(self) -> None:
		table = TextTable("ID", "TITLE")

		with self.assertRaises(ValueError) as context:
			table.AddRow("VM1")

		self.assertEqual("Parameter 'cells' doesn't contain 2 cells.", str(context.exception))
		self.assertListEqual(["Got 1 cells."], context.exception.__notes__)
		self.assertEqual(0, len(table))

	def test_AddRow_None(self) -> None:
		table = TextTable("ID", "TITLE")

		with self.assertRaises(ValueError) as context:
			table.AddRow("VM1", None)

		self.assertEqual("Cell 1 in parameter 'cells' is None.", str(context.exception))
		self.assertEqual(0, len(table))

	def test_AddRow_Type(self) -> None:
		table = TextTable("ID", "TITLE")

		with self.assertRaises(TypeError) as context:
			table.AddRow(1, "A finding")

		self.assertEqual("Cell 0 in parameter 'cells' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertEqual(0, len(table))


class AddRows(Testcase):
	def test_AddRows(self) -> None:
		table = TextTable("ID", "TITLE")
		table.AddRows([("VM1", "A finding"), ["VM2", "Another finding"]])
		table.AddRows(("VM3", title) for title in ("Third finding", ))

		self.assertEqual(3, len(table))
		self.assertListEqual(
			[("VM1", "A finding"), ("VM2", "Another finding"), ("VM3", "Third finding")],
			table.Rows
		)

	def test_AddRows_None(self) -> None:
		table = TextTable("ID", "TITLE")

		with self.assertRaises(ValueError) as context:
			table.AddRows(None)

		self.assertEqual("Parameter 'rows' is None.", str(context.exception))

	def test_AddRows_Type(self) -> None:
		table = TextTable("ID", "TITLE")

		with self.assertRaises(TypeError) as context:
			table.AddRows(1)

		self.assertEqual("Parameter 'rows' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_AddRows_RowNone(self) -> None:
		table = TextTable("ID", "TITLE")

		with self.assertRaises(ValueError) as context:
			table.AddRows([("VM1", "A finding"), None])

		self.assertEqual("Row 1 in parameter 'rows' is None.", str(context.exception))

	def test_AddRows_RowString(self) -> None:
		table = TextTable("ID", "TITLE")

		with self.assertRaises(TypeError) as context:
			table.AddRows(["ab"])

		self.assertEqual("Row 0 in parameter 'rows' is a string or not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertEqual(0, len(table))

	def test_AddRows_RowType(self) -> None:
		table = TextTable("ID", "TITLE")

		with self.assertRaises(TypeError) as context:
			table.AddRows([1])

		self.assertEqual("Row 0 in parameter 'rows' is a string or not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_AddRows_CellCount(self) -> None:
		table = TextTable("ID", "TITLE")

		with self.assertRaises(ValueError) as context:
			table.AddRows([("VM1", "A finding", "high")])

		self.assertEqual("Row 0 in parameter 'rows' doesn't contain 2 cells.", str(context.exception))
		self.assertListEqual(["Got 3 cells."], context.exception.__notes__)

	def test_AddRows_CellNone(self) -> None:
		table = TextTable("ID", "TITLE")

		with self.assertRaises(ValueError) as context:
			table.AddRows([("VM1", "A finding"), ("VM2", None)])

		self.assertEqual("Cell 1 of row 1 in parameter 'rows' is None.", str(context.exception))
		self.assertEqual(0, len(table), "A rejected row leaves the table unchanged, also the valid rows before it.")

	def test_AddRows_CellType(self) -> None:
		table = TextTable("ID", "TITLE")

		with self.assertRaises(TypeError) as context:
			table.AddRows([(2, "A finding")])

		self.assertEqual("Cell 0 of row 0 in parameter 'rows' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)


class Formatting(Testcase):
	def test_Str(self) -> None:
		table = TextTable("ID", "PRIORITY", "TITLE")
		table.AddRow("VM1", "high", "Name resolution ignores context items")
		table.AddRows([("VM2", "low", "Typo")])

		self.assertEqual(
			"ID   PRIORITY  TITLE\n"
			"VM1  high      Name resolution ignores context items\n"
			"VM2  low       Typo",
			str(table)
		)

	def test_Str_HeaderOnly(self) -> None:
		table = TextTable("ID", "TITLE")

		self.assertEqual("ID  TITLE", str(table))

	def test_Str_OneColumn(self) -> None:
		table = TextTable("TITLE")
		table.AddRow("A finding")

		self.assertEqual("TITLE\nA finding", str(table))

	def test_Str_WideCell(self) -> None:
		"""A cell wider than its column title widens the column."""
		table = TextTable("ID", "TITLE")
		table.AddRow("VM100", "A finding")

		self.assertEqual("ID     TITLE\nVM100  A finding", str(table))

	def test_Str_LastColumnNotPadded(self) -> None:
		table = TextTable("ID", "TITLE")
		table.AddRow("VM1", "A long title of a finding")
		table.AddRow("VM2", "")

		for line in str(table).split("\n"):
			with self.subTest(line=line):
				self.assertEqual(line.rstrip(), line)

	def test_Str_Separator(self) -> None:
		table = TextTable("ID", "PRIORITY", "TITLE", separator=" | ")
		table.AddRow("VM1", "high", "A finding")

		self.assertEqual("ID  | PRIORITY | TITLE\nVM1 | high     | A finding", str(table))
