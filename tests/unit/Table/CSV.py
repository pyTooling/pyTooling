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
Unit tests for :mod:`pyTooling.Table.CSV`: dialects, writing tables as CSV and reading CSV texts into tables.
"""
from csv                 import excel, excel_tab, unix_dialect
from pathlib             import Path
from tempfile            import TemporaryDirectory

from pyTooling.Table     import GroupKind, Cell, Row, Column, RowGroup, ColumnGroup, Table
from pyTooling.Table.CSV import CSVTableError, Quoting, Dialect, CSVReader, CSVWriter
from pyTooling.Testing   import Testcase

from .                   import rowValues


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def createTable() -> Table:
	"""
	Create a table of a name column and a value column, with a header row, two body rows and a footer row.

	:returns: The table.
	"""
	return Table(
		title="Results",
		columnGroups=(ColumnGroup(GroupKind.Body, (Column(columnID="name"), Column(columnID="value"))), ),
		rowGroups=(
			RowGroup(GroupKind.Header, (Row((Cell("Name"), Cell("Value"))), )),
			RowGroup(GroupKind.Body, (Row((Cell("alpha"), Cell(1))), Row((Cell("beta, gamma"), Cell())))),
			RowGroup(GroupKind.Footer, (Row((Cell("sum"), Cell(1.5))), ))
		)
	)


class Dialects(Testcase):
	def test_Excel(self) -> None:
		dialect = Dialect.Excel()

		self.assertEqual(excel.delimiter, dialect.Delimiter)
		self.assertEqual(excel.quotechar, dialect.QuoteCharacter)
		self.assertEqual(excel.escapechar, dialect.EscapeCharacter)
		self.assertEqual(excel.doublequote, dialect.DoubleQuote)
		self.assertEqual(excel.skipinitialspace, dialect.SkipInitialSpace)
		self.assertEqual(excel.lineterminator, dialect.LineTerminator)
		self.assertEqual(excel.quoting, dialect.Quoting.value)

	def test_ExcelTab(self) -> None:
		dialect = Dialect.ExcelTab()

		self.assertEqual(excel_tab.delimiter, dialect.Delimiter)
		self.assertEqual(excel_tab.quotechar, dialect.QuoteCharacter)
		self.assertEqual(excel_tab.escapechar, dialect.EscapeCharacter)
		self.assertEqual(excel_tab.doublequote, dialect.DoubleQuote)
		self.assertEqual(excel_tab.skipinitialspace, dialect.SkipInitialSpace)
		self.assertEqual(excel_tab.lineterminator, dialect.LineTerminator)
		self.assertEqual(excel_tab.quoting, dialect.Quoting.value)

	def test_Unix(self) -> None:
		dialect = Dialect.Unix()

		self.assertEqual(unix_dialect.delimiter, dialect.Delimiter)
		self.assertEqual(unix_dialect.quotechar, dialect.QuoteCharacter)
		self.assertEqual(unix_dialect.escapechar, dialect.EscapeCharacter)
		self.assertEqual(unix_dialect.doublequote, dialect.DoubleQuote)
		self.assertEqual(unix_dialect.skipinitialspace, dialect.SkipInitialSpace)
		self.assertEqual(unix_dialect.lineterminator, dialect.LineTerminator)
		self.assertEqual(unix_dialect.quoting, dialect.Quoting.value)

	def test_Default(self) -> None:
		dialect = Dialect()
		excel =   Dialect.Excel()

		self.assertEqual(excel.Delimiter, dialect.Delimiter)
		self.assertEqual(excel.QuoteCharacter, dialect.QuoteCharacter)
		self.assertEqual(excel.EscapeCharacter, dialect.EscapeCharacter)
		self.assertEqual(excel.DoubleQuote, dialect.DoubleQuote)
		self.assertEqual(excel.SkipInitialSpace, dialect.SkipInitialSpace)
		self.assertEqual(excel.LineTerminator, dialect.LineTerminator)
		self.assertIs(excel.Quoting, dialect.Quoting)

	def test_Construct(self) -> None:
		dialect = Dialect(";", "'", "\\", False, True, "\n", Quoting.NonNumeric)

		self.assertEqual(";", dialect.Delimiter)
		self.assertEqual("'", dialect.QuoteCharacter)
		self.assertEqual("\\", dialect.EscapeCharacter)
		self.assertFalse(dialect.DoubleQuote)
		self.assertTrue(dialect.SkipInitialSpace)
		self.assertEqual("\n", dialect.LineTerminator)
		self.assertIs(Quoting.NonNumeric, dialect.Quoting)

	def test_NoQuoteCharacter(self) -> None:
		dialect = Dialect(quoteCharacter=None, escapeCharacter="\\", quoting=Quoting.Never)

		self.assertIsNone(dialect.QuoteCharacter)
		self.assertIs(Quoting.Never, dialect.Quoting)

	def test_With(self) -> None:
		excel =   Dialect.Excel()
		dialect = excel.With(delimiter=";", escapeCharacter="\\", lineTerminator="\n", quoting=Quoting.All)

		self.assertEqual(";", dialect.Delimiter)
		self.assertEqual("\"", dialect.QuoteCharacter)
		self.assertEqual("\\", dialect.EscapeCharacter)
		self.assertTrue(dialect.DoubleQuote)
		self.assertFalse(dialect.SkipInitialSpace)
		self.assertEqual("\n", dialect.LineTerminator)
		self.assertIs(Quoting.All, dialect.Quoting)
		self.assertEqual(",", excel.Delimiter)

	def test_With_Flags(self) -> None:
		dialect = Dialect.Excel().With(quoteCharacter="'", doubleQuote=False, skipInitialSpace=True)

		self.assertEqual("'", dialect.QuoteCharacter)
		self.assertFalse(dialect.DoubleQuote)
		self.assertTrue(dialect.SkipInitialSpace)

	def test_With_Nothing(self) -> None:
		unix =    Dialect.Unix()
		dialect = unix.With()

		self.assertIsNot(unix, dialect)
		self.assertEqual("\n", dialect.LineTerminator)
		self.assertIs(Quoting.All, dialect.Quoting)

	def test_With_RemoveCharacters(self) -> None:
		"""None removes the escape character or the quote character; a parameter not given keeps the setting."""
		escaping =  Dialect.Excel().With(escapeCharacter="\\")
		dialect =   escaping.With(escapeCharacter=None)
		unquoted =  escaping.With(quoteCharacter=None, quoting=Quoting.Never)

		self.assertIsNone(dialect.EscapeCharacter)
		self.assertEqual("\"", dialect.QuoteCharacter)
		self.assertIsNone(unquoted.QuoteCharacter)
		self.assertEqual("\\", unquoted.EscapeCharacter)
		self.assertIs(Quoting.Never, unquoted.Quoting)

	def test_With_None(self) -> None:
		"""None for a setting, which a dialect must have, is rejected like by the constructor."""
		with self.assertRaises(ValueError) as context:
			_ = Dialect.Excel().With(delimiter=None)
		self.assertEqual("Parameter 'delimiter' is None.", str(context.exception))

	def test_Delimiter(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Dialect(None)
		self.assertEqual("Parameter 'delimiter' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = Dialect(1)
		self.assertEqual("Parameter 'delimiter' is not of type 'str'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = Dialect(";;")
		self.assertEqual("Parameter 'delimiter' isn't one character.", str(context.exception))

	def test_QuoteCharacter(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Dialect(quoteCharacter=1)
		self.assertEqual("Parameter 'quoteCharacter' is not of type 'str'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = Dialect(quoteCharacter="")
		self.assertEqual("Parameter 'quoteCharacter' isn't one character.", str(context.exception))

	def test_EscapeCharacter(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Dialect(escapeCharacter=1)
		self.assertEqual("Parameter 'escapeCharacter' is not of type 'str'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = Dialect(escapeCharacter="\\\\")
		self.assertEqual("Parameter 'escapeCharacter' isn't one character.", str(context.exception))

	def test_DoubleQuote(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Dialect(doubleQuote=None)
		self.assertEqual("Parameter 'doubleQuote' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = Dialect(doubleQuote=1)
		self.assertEqual("Parameter 'doubleQuote' is not of type 'bool'.", str(context.exception))

	def test_SkipInitialSpace(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Dialect(skipInitialSpace=None)
		self.assertEqual("Parameter 'skipInitialSpace' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = Dialect(skipInitialSpace="yes")
		self.assertEqual("Parameter 'skipInitialSpace' is not of type 'bool'.", str(context.exception))

	def test_LineTerminator(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Dialect(lineTerminator=None)
		self.assertEqual("Parameter 'lineTerminator' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = Dialect(lineTerminator=10)
		self.assertEqual("Parameter 'lineTerminator' is not of type 'str'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = Dialect(lineTerminator="")
		self.assertEqual("Parameter 'lineTerminator' is empty.", str(context.exception))

	def test_Quoting(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Dialect(quoting=None)
		self.assertEqual("Parameter 'quoting' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = Dialect(quoting=0)
		self.assertEqual("Parameter 'quoting' is not of type 'Quoting'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = Dialect(quoteCharacter=None)
		self.assertEqual(
			"Parameter 'quoting' isn't 'Quoting.Never', but parameter 'quoteCharacter' is None.",
			str(context.exception)
		)

	def test_LineBreak(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Dialect(delimiter="\n")
		self.assertEqual("Parameter 'delimiter' is a line break.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = Dialect(quoteCharacter="\r")
		self.assertEqual("Parameter 'quoteCharacter' is a line break.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = Dialect.Excel().With(escapeCharacter="\n")
		self.assertEqual("Parameter 'escapeCharacter' is a line break.", str(context.exception))

	def test_Collision(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Dialect(delimiter="\"")
		self.assertEqual("Parameter 'quoteCharacter' is the delimiter.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = Dialect.Excel().With(escapeCharacter=",")
		self.assertEqual("Parameter 'escapeCharacter' is the delimiter.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = Dialect(escapeCharacter="\"")
		self.assertEqual("Parameter 'escapeCharacter' is the quote character.", str(context.exception))

		dialect = Dialect(delimiter="\"", quoteCharacter=None, quoting=Quoting.Never)
		self.assertEqual("\"", dialect.Delimiter)


class Writing(Testcase):
	def test_Render(self) -> None:
		text = CSVWriter().Render(createTable())

		self.assertEqual("Name,Value\r\nalpha,1\r\n\"beta, gamma\",\r\nsum,1.5\r\n", text)

	def test_Render_Unix(self) -> None:
		text = CSVWriter(Dialect.Unix()).Render(createTable())

		self.assertEqual("\"Name\",\"Value\"\n\"alpha\",\"1\"\n\"beta, gamma\",\"\"\n\"sum\",\"1.5\"\n", text)

	def test_Render_ExcelTab(self) -> None:
		text = CSVWriter(Dialect.ExcelTab()).Render(createTable())

		self.assertEqual("Name\tValue\r\nalpha\t1\r\nbeta, gamma\t\r\nsum\t1.5\r\n", text)

	def test_Render_NonNumeric(self) -> None:
		text = CSVWriter(Dialect(quoting=Quoting.NonNumeric)).Render(createTable())

		self.assertEqual("\"Name\",\"Value\"\r\n\"alpha\",1\r\n\"beta, gamma\",\"\"\r\n\"sum\",1.5\r\n", text)

	def test_Render_Quotes(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ),
			rowGroups=(RowGroup(GroupKind.Body, (
				Row((Cell("say \"hi\""), )),
				Row((Cell("two\nlines"), )),
				Row((Cell(""), ))
			)), )
		)

		self.assertEqual("\"say \"\"hi\"\"\"\r\n\"two\nlines\"\r\n\"\"\r\n", CSVWriter().Render(table))

	def test_Render_GroupOrder(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ),
			rowGroups=(
				RowGroup(GroupKind.Footer, (Row((Cell("footer"), )), )),
				RowGroup(GroupKind.Body, (Row((Cell("body 1"), )), )),
				RowGroup(GroupKind.Header, (Row((Cell("header 1"), )), )),
				RowGroup(GroupKind.Body, (Row((Cell("body 2"), )), )),
				RowGroup(GroupKind.Header, (Row((Cell("header 2"), )), ))
			)
		)

		self.assertEqual("header 1\r\nheader 2\r\nbody 1\r\nbody 2\r\nfooter\r\n", CSVWriter().Render(table))

	def test_Render_Empty(self) -> None:
		self.assertEqual("", CSVWriter().Render(Table()))
		self.assertEqual("", CSVWriter().Render(Table(rowGroups=(RowGroup(GroupKind.Body, (Row(), )), ))))
		self.assertEqual("", CSVWriter().Render(Table(columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ))))

	def test_Render_Spans(self) -> None:
		table = createTable()
		table.Rows[2].Cells[0].ColumnSpan = 2

		self.assertFalse(CSVWriter().IsValid(table))
		with self.assertRaises(CSVTableError) as context:
			_ = CSVWriter().Render(table)
		self.assertEqual("Table has a cell spanning several columns or rows.", str(context.exception))
		self.assertIn("Got the cell in row 2, column 0 spanning 2 columns and 1 rows.", context.exception.__notes__)

	def test_Render_RowSpans(self) -> None:
		table = createTable()
		table.Rows[1].Cells[1].RowSpan = 2

		self.assertFalse(CSVWriter().IsValid(table))
		with self.assertRaises(CSVTableError) as context:
			_ = CSVWriter().Render(table)
		self.assertIn("Got the cell in row 1, column 1 spanning 1 columns and 2 rows.", context.exception.__notes__)

	def test_Render_NeedsEscape(self) -> None:
		writer = CSVWriter(Dialect(quoteCharacter=None, quoting=Quoting.Never))

		with self.assertRaises(CSVTableError) as context:
			_ = writer.Render(createTable())
		self.assertEqual("Table can't be written in the writer's dialect.", str(context.exception))

		writer = CSVWriter(Dialect(quoteCharacter=None, escapeCharacter="\\", quoting=Quoting.Never))
		self.assertEqual("Name,Value\r\nalpha,1\r\nbeta\\, gamma,\r\nsum,1.5\r\n", writer.Render(createTable()))

	def test_Dialect(self) -> None:
		dialect = Dialect.Unix()

		self.assertIs(dialect, CSVWriter(dialect).Dialect)
		self.assertEqual(",", CSVWriter().Dialect.Delimiter)

	def test_Reuse(self) -> None:
		writer = CSVWriter()

		self.assertEqual(writer.Render(createTable()), writer.Render(createTable()))

	def test_Write(self) -> None:
		with TemporaryDirectory() as directory:
			path = Path(directory) / "sub" / "Results.csv"
			CSVWriter().Write(createTable(), path)

			self.assertEqual(b"Name,Value\r\nalpha,1\r\n\"beta, gamma\",\r\nsum,1.5\r\n", path.read_bytes())

	def test_Write_Encoding(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), )), ),
			rowGroups=(RowGroup(GroupKind.Body, (Row((Cell("25 °C"), )), )), )
		)

		with TemporaryDirectory() as directory:
			path = Path(directory) / "Temperature.csv"
			CSVWriter().Write(table, path, "latin-1")
			self.assertEqual("25 °C\r\n".encode("latin-1"), path.read_bytes())

			with self.assertRaises(CSVTableError) as context:
				CSVWriter().Write(table, path, "ascii")
			self.assertEqual("Table can't be encoded in 'ascii'.", str(context.exception))

			with self.assertRaises(ValueError) as context:
				CSVWriter().Write(table, path, "no-encoding")
			self.assertEqual("Parameter 'encoding' names no known encoding.", str(context.exception))

	def test_Write_Failing(self) -> None:
		with TemporaryDirectory() as directory:
			path = Path(directory) / "File"
			path.write_bytes(b"")

			with self.assertRaises(CSVTableError) as context:
				CSVWriter().Write(createTable(), path / "Results.csv")
			self.assertEqual(f"Directory '{path}' couldn't be created.", str(context.exception))

			with self.assertRaises(CSVTableError) as context:
				CSVWriter().Write(createTable(), Path(directory))
			self.assertEqual(f"File '{directory}' couldn't be written.", str(context.exception))

	def test_Table_ToCSV(self) -> None:
		with TemporaryDirectory() as directory:
			path = Path(directory) / "Results.csv"
			createTable().ToCSV(path, Dialect.Unix(), "utf-8")

			self.assertEqual(CSVWriter(Dialect.Unix()).Render(createTable()), path.read_text(encoding="utf-8"))

			createTable().ToCSV(path)
			self.assertEqual(CSVWriter().Render(createTable()).encode(), path.read_bytes())

	def test_Parameters(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CSVWriter(None)
		self.assertEqual("Parameter 'dialect' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = CSVWriter("excel")
		self.assertEqual("Parameter 'dialect' is not of type 'Dialect'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = CSVWriter().IsValid(None)
		self.assertEqual("Parameter 'table' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = CSVWriter().Render("table")
		self.assertEqual("Parameter 'table' is not of type 'Table'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			CSVWriter().Write(createTable(), None)
		self.assertEqual("Parameter 'path' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			CSVWriter().Write(createTable(), "Results.csv")
		self.assertEqual("Parameter 'path' is not of type 'Path'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			CSVWriter().Write(createTable(), Path("Results.csv"), None)
		self.assertEqual("Parameter 'encoding' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			CSVWriter().Write(createTable(), Path("Results.csv"), 8)
		self.assertEqual("Parameter 'encoding' is not of type 'str'.", str(context.exception))


class Reading(Testcase):
	def test_Parse(self) -> None:
		table = CSVReader().Parse("Name,Value\r\nalpha,1\r\n\"beta, gamma\",\r\n")

		self.assertEqual(2, table.RowGroupCount)
		self.assertIs(GroupKind.Header, table.RowGroups[0].Kind)
		self.assertIs(GroupKind.Body, table.RowGroups[1].Kind)
		self.assertEqual(1, table.ColumnGroupCount)
		self.assertIs(GroupKind.Body, table.ColumnGroups[0].Kind)
		self.assertEqual(["Name", "Value"], [column.ID for column in table.Columns])
		self.assertEqual(
			[["Name", "Value"], ["alpha", "1"], ["beta, gamma", ""]],
			rowValues(table)
		)

	def test_Parse_NoHeader(self) -> None:
		table = CSVReader(header=False).Parse("Name,Value\nalpha,1\n")

		self.assertEqual(1, table.RowGroupCount)
		self.assertIs(GroupKind.Body, table.RowGroups[0].Kind)
		self.assertEqual([None, None], [column.ID for column in table.Columns])
		self.assertEqual([["Name", "Value"], ["alpha", "1"]], rowValues(table))

	def test_Parse_HeaderOnly(self) -> None:
		table = CSVReader().Parse("Name,Value")

		self.assertEqual(1, table.RowGroups[0].RowCount)
		self.assertEqual(0, table.RowGroups[1].RowCount)

	def test_Parse_Empty(self) -> None:
		for text in ("", "\r\n", "\n\n"):
			table = CSVReader().Parse(text)

			self.assertEqual(0, table.ColumnCount)
			self.assertEqual(0, table.RowCount)

	def test_Parse_EmptyLines(self) -> None:
		table = CSVReader().Parse("\nName\n\nalpha\n\n\"\"\n")

		self.assertEqual([["Name"], ["alpha"], [""]], rowValues(table))

	def test_Parse_Quoted(self) -> None:
		table = CSVReader(header=False).Parse("\"say \"\"hi\"\"\",\"two\nlines\"\r\n")

		self.assertEqual([["say \"hi\"", "two\nlines"]], rowValues(table))

	def test_Parse_EmptyHeaderText(self) -> None:
		table = CSVReader().Parse(",Value,\nx,1,2\n")

		self.assertEqual([None, "Value", None], [column.ID for column in table.Columns])

	def test_Parse_DuplicateHeaderText(self) -> None:
		with self.assertRaises(CSVTableError) as context:
			_ = CSVReader().Parse("Name,Value,Name\nx,1,2\n")
		self.assertEqual("Header line 1 has the text 'Name' twice.", str(context.exception))
		self.assertIn("Got it in column 0 and in column 2.", context.exception.__notes__)

	def test_Parse_FieldCount(self) -> None:
		with self.assertRaises(CSVTableError) as context:
			_ = CSVReader().Parse("\nName,Value\nx,1\ny\n")
		self.assertEqual("Line 4 has 1 fields, but line 2 has 2.", str(context.exception))

	def test_Parse_Invalid(self) -> None:
		reader = CSVReader(dialect=Dialect.Excel().With(quoting=Quoting.NonNumeric))

		with self.assertRaises(CSVTableError) as context:
			_ = reader.Parse("\"Name\",\"Value\"\n\"x\",one\n")
		self.assertEqual("Line 2 isn't valid CSV.", str(context.exception))

	def test_Parse_NonNumeric(self) -> None:
		reader = CSVReader(dialect=Dialect.Excel().With(quoting=Quoting.NonNumeric))
		table =  reader.Parse("\"Name\",\"Value\"\n\"x\",1\n")

		self.assertEqual(["x", 1.0], [cell.Value for cell in table.Rows[1].Cells])

	def test_Parse_Dialect(self) -> None:
		reader = CSVReader(dialect=Dialect(";", skipInitialSpace=True))
		table =  reader.Parse("Name; Value\nx; 1,5\n")

		self.assertEqual(["Name", "Value"], [column.ID for column in table.Columns])
		self.assertEqual(["x", "1,5"], [cell.Value for cell in table.Rows[1].Cells])

	def test_Converters(self) -> None:
		reader = CSVReader(converters={"Value": int, 2: float, 0: str.upper})
		table =  reader.Parse("Name,Value,Weight\nalpha,1,0.5\nbeta,2,1.5\n")

		self.assertEqual(
			[["Name", "Value", "Weight"], ["ALPHA", 1, 0.5], ["BETA", 2, 1.5]],
			rowValues(table)
		)

	def test_Converters_NoHeader(self) -> None:
		table = CSVReader(header=False, converters={1: int}).Parse("alpha,1\nbeta,2\n")

		self.assertEqual([["alpha", 1], ["beta", 2]], rowValues(table))

	def test_Converters_NoColumn(self) -> None:
		with self.assertRaises(CSVTableError) as context:
			_ = CSVReader(converters={"Weight": float}).Parse("Name,Value\nalpha,1\n")
		self.assertEqual("Converter for 'Weight' names no column.", str(context.exception))
		self.assertIn("Got 2 columns, 2 of them with an ID.", context.exception.__notes__)

		for key in (2, -1, True):
			with self.assertRaises(CSVTableError):
				_ = CSVReader(converters={key: float}).Parse("Name,Value\nalpha,1\n")

	def test_Converters_Twice(self) -> None:
		with self.assertRaises(CSVTableError) as context:
			_ = CSVReader(converters={"Value": int, 1: float}).Parse("Name,Value\nalpha,1\n")
		self.assertEqual("Column 1 has a converter by its ID and one by its index.", str(context.exception))

	def test_Converters_Failing(self) -> None:
		with self.assertRaises(CSVTableError) as context:
			_ = CSVReader(converters={"Value": int}).Parse("Name,Value\nalpha,1\nbeta,two\n")
		self.assertEqual("Field 1 of line 3 couldn't be converted.", str(context.exception))
		self.assertIn("Got text 'two'.", context.exception.__notes__)
		self.assertIsInstance(context.exception.__cause__, ValueError)

	def test_Converters_Property(self) -> None:
		converters = {"Value": int}
		reader =     CSVReader(converters=converters)

		converters["Name"] = str

		self.assertEqual({"Value": int}, reader.Converters)
		self.assertEqual({}, CSVReader().Converters)

	def test_Properties(self) -> None:
		dialect = Dialect.Unix()
		reader =  CSVReader(False, None, dialect)

		self.assertFalse(reader.Header)
		self.assertIs(dialect, reader.Dialect)
		self.assertEqual(",", CSVReader().Dialect.Delimiter)

	def test_Read(self) -> None:
		with TemporaryDirectory() as directory:
			path = Path(directory) / "Results.csv"
			path.write_bytes("Name,Value\r\n25 °C,\"a\r\nb\"\r\n".encode("latin-1"))

			table = CSVReader().Read(path, "latin-1")

			self.assertEqual([["Name", "Value"], ["25 °C", "a\r\nb"]], rowValues(table))

			with self.assertRaises(CSVTableError) as context:
				_ = CSVReader().Read(path)
			self.assertEqual(f"File '{path}' isn't encoded in 'utf-8'.", str(context.exception))

			with self.assertRaises(ValueError) as context:
				_ = CSVReader().Read(path, "no-encoding")
			self.assertEqual("Parameter 'encoding' names no known encoding.", str(context.exception))

			with self.assertRaises(CSVTableError) as context:
				_ = CSVReader().Read(Path(directory) / "Missing.csv")
			self.assertEqual(f"File '{Path(directory) / 'Missing.csv'}' couldn't be read.", str(context.exception))
			self.assertIsInstance(context.exception.__cause__, FileNotFoundError)

	def test_Table_FromCSV(self) -> None:
		with TemporaryDirectory() as directory:
			path = Path(directory) / "Results.csv"
			path.write_text("Name;Value\nalpha;1\n", encoding="utf-8")

			table = Table.FromCSV(path, True, {"Value": int}, Dialect.Excel().With(delimiter=";"), "utf-8")
			self.assertEqual([["Name", "Value"], ["alpha", 1]], rowValues(table))

			table = Table.FromCSV(path)
			self.assertEqual([["Name;Value"], ["alpha;1"]], rowValues(table))

	def test_Parameters(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CSVReader(None)
		self.assertEqual("Parameter 'header' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = CSVReader(1)
		self.assertEqual("Parameter 'header' is not of type 'bool'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = CSVReader(converters=[int])
		self.assertEqual("Parameter 'converters' is not a mapping.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = CSVReader(converters={"Value": "int"})
		self.assertEqual("A value of parameter 'converters' is not callable.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = CSVReader(dialect=None)
		self.assertEqual("Parameter 'dialect' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = CSVReader(dialect="excel")
		self.assertEqual("Parameter 'dialect' is not of type 'Dialect'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = CSVReader().Parse(None)
		self.assertEqual("Parameter 'text' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = CSVReader().Parse(b"Name")
		self.assertEqual("Parameter 'text' is not of type 'str'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = CSVReader().Read(None)
		self.assertEqual("Parameter 'path' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = CSVReader().Read("Results.csv")
		self.assertEqual("Parameter 'path' is not of type 'Path'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = CSVReader().Read(Path("Results.csv"), None)
		self.assertEqual("Parameter 'encoding' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = CSVReader().Read(Path("Results.csv"), 8)
		self.assertEqual("Parameter 'encoding' is not of type 'str'.", str(context.exception))


class RoundTrip(Testcase):
	def test_Dialects(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column(), Column())), ),
			rowGroups=(
				RowGroup(GroupKind.Header, (Row((Cell("Name"), Cell("Text"), Cell("Empty"))), )),
				RowGroup(GroupKind.Body, (
					Row((Cell("comma"), Cell("a, b"), Cell(""))),
					Row((Cell("quote"), Cell("say \"hi\""), Cell(""))),
					Row((Cell("lines"), Cell("one\ntwo"), Cell(""))),
					Row((Cell("tab"), Cell("a\tb"), Cell("")))
				))
			)
		)
		values = rowValues(table)

		for dialect in (
			Dialect.Excel(),
			Dialect.ExcelTab(),
			Dialect.Unix(),
			Dialect(";", "'", "\\", False, False, "\n", Quoting.All),
			Dialect("|", None, "\\", False, False, "\n", Quoting.Never)
		):
			text =   CSVWriter(dialect).Render(table)
			result = CSVReader(dialect=dialect).Parse(text)

			self.assertEqual(values, rowValues(result))
			self.assertEqual(["Name", "Text", "Empty"], [column.ID for column in result.Columns])
			self.assertEqual(text, CSVWriter(dialect).Render(result))

	def test_File(self) -> None:
		with TemporaryDirectory() as directory:
			path = Path(directory) / "Results.csv"
			createTable().ToCSV(path)
			table = Table.FromCSV(path, converters={"Value": lambda text: None if text == "" else float(text)})

			self.assertEqual(
				[["Name", "Value"], ["alpha", 1.0], ["beta, gamma", None], ["sum", 1.5]],
				rowValues(table)
			)
