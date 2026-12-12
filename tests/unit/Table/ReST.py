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
Unit tests for :mod:`pyTooling.Table.ReST`: rendering a table as a reStructuredText grid table, simple table or list
table.

The rendered grid tables are parsed by docutils, so a test fails, if docutils doesn't read the table as intended.
"""
from textwrap             import dedent

from docutils.core        import publish_doctree
from docutils.nodes       import Element, entry, row, table as tableNode, tbody, thead, title

from pyTooling.Table      import GroupKind, HorizontalAlignment, Cell, Row, Column, RowGroup, ColumnGroup, Table
from pyTooling.Table.ReST import ReSTTableStyle, ReSTTableError, ReSTRenderer
from pyTooling.Testing    import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def parse(text: str) -> Element:
	"""
	Parse reStructuredText with docutils, which raises on any warning.

	:param text: The reStructuredText.
	:returns:    The table node of the document.
	"""
	document = publish_doctree(text, settings_overrides={"halt_level": 2, "report_level": 2})
	return next(iter(document.findall(tableNode)))


def entries(rows: Element) -> list[list[str]]:
	"""
	Describe the entries of a ``thead`` or ``tbody`` node: their text and the columns and rows they span more.

	:param rows: The ``thead`` or ``tbody`` node.
	:returns:    A list per row of strings ``"<text>"``, ``"<text>+<morecols>c"`` or ``"<text>+<morerows>r"``.
	"""
	result = []
	for rowNode in rows.findall(row):
		descriptions = []
		for entryNode in rowNode.findall(entry):
			description = entryNode.astext()
			if "morecols" in entryNode.attributes:
				description += f"+{entryNode['morecols']}c"

			if "morerows" in entryNode.attributes:
				description += f"+{entryNode['morerows']}r"

			descriptions.append(description)

		result.append(descriptions)

	return result


def createTable() -> Table:
	"""
	Create a table of a name column and three value columns, with two header rows, three body rows and a footer row.

	The first header row holds a title spanning the value columns, the name spans both header rows. A name in the body
	spans two rows.

	:returns: The table.
	"""
	table = Table(
		title="Results",
		columnGroups=(
			ColumnGroup(GroupKind.Header, (Column(), )),
			ColumnGroup(GroupKind.Body, (Column(), Column(), Column()))
		),
		rowGroups=(
			RowGroup(GroupKind.Header, (
				Row((Cell("Name"), Cell("Measurements"), Cell(), Cell())),
				Row((Cell(), Cell("min"), Cell("avg"), Cell("max")))
			)),
			RowGroup(GroupKind.Body, (
				Row((Cell("alpha"), Cell("1"), Cell("2"), Cell("3"))),
				Row((Cell("beta"), Cell("10"), Cell("20"), Cell("30"))),
				Row((Cell(), Cell("4"), Cell("5"), Cell("6")))
			)),
			RowGroup(GroupKind.Footer, (Row((Cell("sum"), Cell("15"), Cell("27"), Cell("39"))), ))
		)
	)
	table.Rows[0].Cells[0].RowSpan =    2
	table.Rows[0].Cells[1].ColumnSpan = 3
	table.Rows[3].Cells[0].RowSpan =    2

	return table


class Render(Testcase):
	def test_Table(self) -> None:
		rest = ReSTRenderer().Render(createTable())

		self.assertEqual(dedent("""\
			.. table:: Results

			   +-------+-----------------+
			   | Name  | Measurements    |
			   |       +-----+-----+-----+
			   |       | min | avg | max |
			   +=======+=====+=====+=====+
			   | alpha | 1   | 2   | 3   |
			   +-------+-----+-----+-----+
			   | beta  | 10  | 20  | 30  |
			   |       +-----+-----+-----+
			   |       | 4   | 5   | 6   |
			   +-------+-----+-----+-----+
			   | sum   | 15  | 27  | 39  |
			   +-------+-----+-----+-----+
			"""),
			rest
		)

	def test_Table_Docutils(self) -> None:
		tableElement = parse(ReSTRenderer().Render(createTable()))

		self.assertEqual("Results", next(iter(tableElement.findall(title))).astext())
		self.assertListEqual(
			[["Name+1r", "Measurements+2c"], ["min", "avg", "max"]],
			entries(next(iter(tableElement.findall(thead))))
		)
		self.assertListEqual(
			[["alpha", "1", "2", "3"], ["beta+1r", "10", "20", "30"], ["4", "5", "6"], ["sum", "15", "27", "39"]],
			entries(next(iter(tableElement.findall(tbody))))
		)

	def test_WideSpan(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column())), ),
			rowGroups=(
				RowGroup(GroupKind.Header, (Row((Cell("A long title"), Cell())), )),
				RowGroup(GroupKind.Body, (Row((Cell("a"), Cell("b"))), ))
			)
		)
		table.Rows[0].Cells[0].ColumnSpan = 2

		rest = ReSTRenderer().Render(table)

		self.assertEqual(dedent("""\
			+--------------+
			| A long title |
			+===+==========+
			| a | b        |
			+---+----------+
			"""),
			rest
		)
		self.assertListEqual([["A long title+1c"]], entries(next(iter(parse(rest).findall(thead)))))

	def test_NoHeader(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column())), ),
			rowGroups=(RowGroup(GroupKind.Body, (Row((Cell("a"), Cell("b"))), Row((Cell("c"), Cell("d"))))), )
		)

		rest = ReSTRenderer().Render(table)

		self.assertEqual("+---+---+\n| a | b |\n+---+---+\n| c | d |\n+---+---+\n", rest)
		tableElement = parse(rest)
		self.assertListEqual([], list(tableElement.findall(thead)))
		self.assertListEqual([["a", "b"], ["c", "d"]], entries(next(iter(tableElement.findall(tbody)))))

	def test_HeaderOnly(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ),
			rowGroups=(RowGroup(GroupKind.Header, (Row((Cell("a"), )), )), )
		)

		rest = ReSTRenderer().Render(table)

		self.assertEqual("+---+\n| a |\n+---+\n", rest)
		self.assertListEqual([["a"]], entries(next(iter(parse(rest).findall(tbody)))))

	def test_Empty(self) -> None:
		self.assertEqual("", ReSTRenderer().Render(Table()))
		self.assertEqual("", ReSTRenderer().Render(Table(columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ))))

	def test_Text(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ),
			rowGroups=(RowGroup(GroupKind.Body, (Row((Cell(("x", "y")), )), )), )
		)

		with self.assertRaises(ValueError) as context:
			_ = ReSTRenderer().Render(table)
		self.assertEqual("Text of a cell is longer than the cell's length.", str(context.exception))

		table.Rows[0].Cells[0].Value = "x\ny"
		with self.assertRaises(ValueError) as context:
			_ = ReSTRenderer().Render(table)
		self.assertEqual("Text of a cell has a line break.", str(context.exception))

	def test_Checks(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = ReSTRenderer().Render(None)
		self.assertEqual("Parameter 'table' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = ReSTRenderer().Render(Column())
		self.assertEqual("Parameter 'table' is not of type 'Table'.", str(context.exception))


def createSpanTable() -> Table:
	"""
	Create a table of a name column and two value columns, with two header rows and two body rows.

	The first header row holds a title spanning the value columns. The first column of the second header row and of
	the last body row is empty.

	:returns: The table.
	"""
	table = Table(
		title="Results",
		columnGroups=(
			ColumnGroup(GroupKind.Header, (Column(), )),
			ColumnGroup(GroupKind.Body, (Column(horizontalAlignment=HorizontalAlignment.Center), Column()))
		),
		rowGroups=(
			RowGroup(GroupKind.Header, (
				Row((Cell("Name"), Cell("Measurements"), Cell())),
				Row((Cell(), Cell("min"), Cell("max")))
			)),
			RowGroup(GroupKind.Body, (
				Row((Cell("alpha"), Cell("1"), Cell("2"))),
				Row((Cell(), Cell("10"), Cell("20", HorizontalAlignment.Right)))
			))
		)
	)
	table.Rows[0].Cells[1].ColumnSpan = 2

	return table


class Style(Testcase):
	def test_Default(self) -> None:
		self.assertIs(ReSTTableStyle.Grid, ReSTTableStyle.DEFAULT)
		self.assertIs(ReSTTableStyle.Grid, ReSTRenderer().Style)
		self.assertIs(ReSTTableStyle.ListTable, ReSTTableStyle.Parse("list-table"))

	def test_Checks(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = ReSTRenderer(None)
		self.assertEqual("Parameter 'style' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = ReSTRenderer("simple")
		self.assertEqual("Parameter 'style' is not of type 'ReSTTableStyle'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = ReSTRenderer().IsValid(None)
		self.assertEqual("Parameter 'table' is None.", str(context.exception))

	def test_IsValid(self) -> None:
		rowSpan = createTable()
		colSpan = createSpanTable()

		self.assertTrue(ReSTRenderer(ReSTTableStyle.Grid).IsValid(rowSpan))
		self.assertFalse(ReSTRenderer(ReSTTableStyle.Simple).IsValid(rowSpan))
		self.assertTrue(ReSTRenderer(ReSTTableStyle.Simple).IsValid(colSpan))
		self.assertFalse(ReSTRenderer(ReSTTableStyle.ListTable).IsValid(colSpan))


class Simple(Testcase):
	def test_Table(self) -> None:
		rest = ReSTRenderer(ReSTTableStyle.Simple).Render(createSpanTable())

		self.assertEqual(dedent("""\
			.. table:: Results

			   =====  ===  =======
			   Name   Measurements
			   -----  ------------
			   ..     min  max
			   =====  ===  =======
			   alpha   1   2
			   ..     10        20
			   =====  ===  =======
			"""),
			rest
		)

	def test_Table_Docutils(self) -> None:
		tableElement = parse(ReSTRenderer(ReSTTableStyle.Simple).Render(createSpanTable()))

		self.assertEqual("Results", next(iter(tableElement.findall(title))).astext())
		self.assertListEqual(
			[["Name", "Measurements+1c"], ["", "min", "max"]],
			entries(next(iter(tableElement.findall(thead))))
		)
		self.assertListEqual([["alpha", "1", "2"], ["", "10", "20"]], entries(next(iter(tableElement.findall(tbody)))))

	def test_HeaderOnly(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column())), ),
			rowGroups=(RowGroup(GroupKind.Header, (Row((Cell("a"), Cell("b"))), )), )
		)

		rest = ReSTRenderer(ReSTTableStyle.Simple).Render(table)

		self.assertEqual("==  =\na   b\n==  =\n", rest)
		self.assertListEqual([["a", "b"]], entries(next(iter(parse(rest).findall(tbody)))))

	def test_OneColumn(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ),
			rowGroups=(RowGroup(GroupKind.Body, (Row((Cell("a"), )), Row((Cell("b"), )))), )
		)

		self.assertFalse(ReSTRenderer(ReSTTableStyle.Simple).IsValid(table))
		with self.assertRaises(ReSTTableError) as context:
			_ = ReSTRenderer(ReSTTableStyle.Simple).Render(table)
		self.assertEqual("Table has one column, which a simple table can't express.", str(context.exception))

	def test_RowSpan(self) -> None:
		with self.assertRaises(ReSTTableError) as context:
			_ = ReSTRenderer(ReSTTableStyle.Simple).Render(createTable())
		self.assertEqual(
			"Table has a cell spanning several rows, which a simple table can't express.",
			str(context.exception)
		)
		self.assertIn("Use style 'ReSTTableStyle.Grid', which expresses every table.", context.exception.__notes__)


class ListTable(Testcase):
	def test_Table(self) -> None:
		table = createSpanTable()
		table.Rows[0].Cells[1].ColumnSpan = 1

		rest = ReSTRenderer(ReSTTableStyle.ListTable).Render(table)

		self.assertEqual(dedent("""\
			.. list-table:: Results
			   :header-rows: 2

			   * - Name
			     - Measurements
			     -
			   * -
			     - min
			     - max
			   * - alpha
			     - 1
			     - 2
			   * -
			     - 10
			     - 20
			"""),
			rest
		)
		tableElement = parse(rest)
		self.assertEqual("Results", next(iter(tableElement.findall(title))).astext())
		self.assertListEqual(
			[["Name", "Measurements", ""], ["", "min", "max"]],
			entries(next(iter(tableElement.findall(thead))))
		)

	def test_NoTitle(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ),
			rowGroups=(RowGroup(GroupKind.Header, (Row((Cell("a"), )), )), )
		)

		rest = ReSTRenderer(ReSTTableStyle.ListTable).Render(table)

		self.assertEqual(".. list-table::\n\n   * - a\n", rest)
		self.assertListEqual([["a"]], entries(next(iter(parse(rest).findall(tbody)))))

	def test_Span(self) -> None:
		with self.assertRaises(ReSTTableError) as context:
			_ = ReSTRenderer(ReSTTableStyle.ListTable).Render(createSpanTable())
		self.assertEqual(
			"Table has a cell spanning several columns or rows, which a list table can't express.",
			str(context.exception)
		)

	def test_Empty(self) -> None:
		self.assertEqual("", ReSTRenderer(ReSTTableStyle.ListTable).Render(Table()))
		self.assertEqual("", ReSTRenderer(ReSTTableStyle.Simple).Render(Table()))


class Auto(Testcase):
	def test_Style(self) -> None:
		renderer = ReSTRenderer(ReSTTableStyle.Auto)

		self.assertIs(ReSTTableStyle.Auto, ReSTTableStyle.Parse("auto"))
		self.assertIs(ReSTTableStyle.Auto, renderer.Style)
		self.assertIs(ReSTTableStyle.Auto, renderer.RenderedStyle)

	def test_Simple(self) -> None:
		renderer = ReSTRenderer(ReSTTableStyle.Auto)

		self.assertTrue(renderer.IsValid(createSpanTable()))
		self.assertEqual(ReSTRenderer(ReSTTableStyle.Simple).Render(createSpanTable()), renderer.Render(createSpanTable()))
		self.assertIs(ReSTTableStyle.Simple, renderer.RenderedStyle)
		self.assertIs(ReSTTableStyle.Auto, renderer.Style)

	def test_Grid_RowSpan(self) -> None:
		renderer = ReSTRenderer(ReSTTableStyle.Auto)

		self.assertTrue(renderer.IsValid(createTable()))
		self.assertEqual(ReSTRenderer(ReSTTableStyle.Grid).Render(createTable()), renderer.Render(createTable()))
		self.assertIs(ReSTTableStyle.Grid, renderer.RenderedStyle)

	def test_Grid_OneColumn(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ),
			rowGroups=(RowGroup(GroupKind.Body, (Row((Cell("a"), )), Row((Cell("b"), )))), )
		)
		renderer = ReSTRenderer(ReSTTableStyle.Auto)

		rest = renderer.Render(table)

		self.assertIs(ReSTTableStyle.Grid, renderer.RenderedStyle)
		self.assertListEqual([["a"], ["b"]], entries(next(iter(parse(rest).findall(tbody)))))

	def test_PerTable(self) -> None:
		renderer = ReSTRenderer(ReSTTableStyle.Auto)

		_ = renderer.Render(createSpanTable())
		self.assertIs(ReSTTableStyle.Simple, renderer.RenderedStyle)

		_ = renderer.Render(createTable())
		self.assertIs(ReSTTableStyle.Grid, renderer.RenderedStyle)

	def test_RenderedStyle(self) -> None:
		renderer = ReSTRenderer(ReSTTableStyle.ListTable)

		_ = renderer.Render(Table())
		self.assertIs(ReSTTableStyle.ListTable, renderer.RenderedStyle)
