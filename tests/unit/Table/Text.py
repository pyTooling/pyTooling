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
Unit tests for :mod:`pyTooling.Table.Text`: rendering a table as plain text for command line output.
"""
from textwrap             import dedent

from pyTooling.Table      import GroupKind, HorizontalAlignment, VerticalAlignment, Cell, Row, Column, RowGroup, \
                                 ColumnGroup, Table
from pyTooling.Table.Text import TextRenderer
from pyTooling.Testing    import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def createTable() -> Table:
	"""
	Create the table of issue #768: an ID, a priority and a title column, a header row and two body rows.

	:returns: The table.
	"""
	return Table(
		columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column(), Column())), ),
		rowGroups=(
			RowGroup(GroupKind.Header, (Row((Cell("ID"), Cell("PRIORITY"), Cell("TITLE"))), )),
			RowGroup(GroupKind.Body, (
				Row((Cell("VM1"), Cell("high"), Cell("Name resolution ignores context items"))),
				Row((Cell("VM2"), Cell("low"), Cell("Typo")))
			))
		)
	)


class Render(Testcase):
	def test_Issue768_NoHeaderRule(self) -> None:
		"""Without a header rule, the output is the one issue #768 expects."""
		text = TextRenderer(headerRule=None).Render(createTable())

		self.assertEqual(dedent("""\
			ID   PRIORITY  TITLE
			VM1  high      Name resolution ignores context items
			VM2  low       Typo
			"""),
			text
		)

	def test_NoTrailingBlanks(self) -> None:
		table = createTable()
		table.Rows[2].Cells[2].Value = None

		for line in TextRenderer().Render(table).split("\n"):
			self.assertEqual(line.rstrip(), line)

		self.assertNotIn("\x1b", TextRenderer().Render(table))

	def test_Separator(self) -> None:
		renderer = TextRenderer(" | ", None)

		self.assertEqual(" | ", renderer.Separator)
		self.assertEqual(dedent("""\
			ID  | PRIORITY | TITLE
			VM1 | high     | Name resolution ignores context items
			VM2 | low      | Typo
			"""),
			renderer.Render(createTable())
		)

	def test_EmptySeparator(self) -> None:
		self.assertEqual(
			"ID PRIORITYTITLE\nVM1high    Name resolution ignores context items\nVM2low     Typo\n",
			TextRenderer("", None).Render(createTable())
		)

	def test_HeaderRule(self) -> None:
		renderer = TextRenderer()

		self.assertEqual("-", renderer.HeaderRule)
		self.assertEqual(dedent("""\
			ID   PRIORITY  TITLE
			----------------------------------------------------
			VM1  high      Name resolution ignores context items
			VM2  low       Typo
			"""),
			renderer.Render(createTable())
		)
		self.assertIsNone(TextRenderer(headerRule=None).HeaderRule)
		self.assertEqual("=" * 52, TextRenderer(headerRule="=").Render(createTable()).split("\n")[1])

	def test_HeaderRule_NoHeader(self) -> None:
		table = createTable()
		table.RemoveRowGroup(table.RowGroups[0])

		self.assertEqual(
			"VM1  high  Name resolution ignores context items\nVM2  low   Typo\n",
			TextRenderer().Render(table)
		)

	def test_Footer(self) -> None:
		table = createTable()
		RowGroup(GroupKind.Footer, (Row((Cell(), Cell(), Cell("2 issues"))), ), parent=table)

		self.assertEqual("               2 issues\n", TextRenderer().Render(table).split("\n", 4)[4])

	def test_Alignment(self) -> None:
		table = createTable()
		table.Columns[1].HorizontalAlignment =       HorizontalAlignment.Right
		table.Rows[0].Cells[1].HorizontalAlignment = HorizontalAlignment.Center
		table.Columns[2].HorizontalAlignment =       HorizontalAlignment.Right

		self.assertEqual(dedent("""\
			ID   PRIORITY                                  TITLE
			VM1      high  Name resolution ignores context items
			VM2       low                                   Typo
			"""),
			TextRenderer(headerRule=None).Render(table)
		)

	def test_ColumnSpan(self) -> None:
		table = createTable()
		table.Rows[2].Cells[2].Value = None
		table.Rows[2].Cells[1].Value = "low, no title given"
		table.Rows[2].Cells[1].ColumnSpan = 2

		self.assertEqual(
			"VM2  low, no title given\n",
			TextRenderer(headerRule=None).Render(table).split("\n", 2)[2]
		)

	def test_WideColumnSpan(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column())), ),
			rowGroups=(RowGroup(GroupKind.Body, (Row((Cell("A long title"), Cell())), Row((Cell("a"), Cell("b"))))), )
		)
		table.Rows[0].Cells[0].ColumnSpan = 2

		self.assertEqual("A long title\na  b\n", TextRenderer().Render(table))

	def test_RowSpan(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column())), ),
			rowGroups=(RowGroup(GroupKind.Body, (
				Row((Cell("top"), Cell("1"))),
				Row((Cell(), Cell("2"))),
				Row((Cell(), Cell("3")))
			)), )
		)
		anchor =         table.Rows[0].Cells[0]
		anchor.RowSpan = 3

		self.assertEqual("top  1\n     2\n     3\n", TextRenderer().Render(table))

		anchor.VerticalAlignment = VerticalAlignment.Center
		self.assertEqual("     1\ntop  2\n     3\n", TextRenderer().Render(table))

		anchor.VerticalAlignment = VerticalAlignment.Bottom
		self.assertEqual("     1\n     2\ntop  3\n", TextRenderer().Render(table))

	def test_Empty(self) -> None:
		self.assertEqual("", TextRenderer().Render(Table()))
		self.assertEqual("", TextRenderer().Render(Table(columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ))))

	def test_Text(self) -> None:
		table = createTable()
		table.Rows[1].Cells[2].Value = "two\nlines"

		with self.assertRaises(ValueError) as context:
			_ = TextRenderer().Render(table)
		self.assertEqual("Text of a cell has a line break.", str(context.exception))


class Checks(Testcase):
	def test_Separator(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = TextRenderer(None)
		self.assertEqual("Parameter 'separator' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = TextRenderer(2)
		self.assertEqual("Parameter 'separator' is not of type 'str'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = TextRenderer("\n")
		self.assertEqual("Parameter 'separator' has a line break.", str(context.exception))

	def test_HeaderRule(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = TextRenderer(headerRule=1)
		self.assertEqual("Parameter 'headerRule' is not of type 'str'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = TextRenderer(headerRule="")
		self.assertEqual(
			"Parameter 'headerRule' isn't a single character other than a line break.",
			str(context.exception)
		)

		with self.assertRaises(ValueError) as context:
			_ = TextRenderer(headerRule="--")
		self.assertEqual(
			"Parameter 'headerRule' isn't a single character other than a line break.",
			str(context.exception)
		)

	def test_Table(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = TextRenderer().Render(None)
		self.assertEqual("Parameter 'table' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = TextRenderer().Render(Row())
		self.assertEqual("Parameter 'table' is not of type 'Table'.", str(context.exception))
