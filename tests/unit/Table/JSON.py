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
Unit tests for :mod:`pyTooling.Table.JSON`: writing tables as JSON documents, records and grouped records, and reading
them.
"""
from datetime             import datetime
from json                 import dumps as json_dumps, loads as json_loads
from pathlib              import Path
from tempfile             import TemporaryDirectory

from pytest               import mark

from pyTooling            import Resources
from pyTooling.Common     import readResourceFile
from pyTooling.Table      import GroupKind, HorizontalAlignment, VerticalAlignment, Cell, Row, Column, RowGroup, \
                                 ColumnGroup, Table
from pyTooling.Table.JSON import SCHEMA_VERSION_LATEST, SCHEMA_FILES, JSONTableError, FormatVersion, JSONDialect, \
                                 JSONWriter, JSONReader
from pyTooling.Testing    import Testcase

from .                    import rowValues

# 'jsonschema' needs 'rpds-py', a Rust extension without a PyPy wheel for Windows; its source build fails to link there.
try:
	from jsonschema         import Draft202012Validator
	HAS_JSONSCHEMA = True
except ImportError:  # pragma: no cover
	HAS_JSONSCHEMA = False

if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


skipWithoutJSONSchema = mark.skipif(
	not HAS_JSONSCHEMA,
	reason="Needs 'jsonschema', which can't be installed on PyPy for Windows."
)
"""Skip a testcase validating a document against its JSON schema, where 'jsonschema' isn't installed."""


def createTable() -> Table:
	"""
	Create a table of a name column and two value columns, with a header row, two body rows and a footer row.

	:returns: The table.
	"""
	return Table(
		columnGroups=(
			ColumnGroup(GroupKind.Body, (Column(columnID="name"), Column(columnID="min"), Column(columnID="max"))),
		),
		rowGroups=(
			RowGroup(GroupKind.Header, (Row((Cell("Name"), Cell("Min"), Cell("Max"))), )),
			RowGroup(GroupKind.Body, (Row((Cell("alpha"), Cell(1), Cell(2.5))), Row((Cell("beta"), Cell(), Cell(True))))),
			RowGroup(GroupKind.Footer, (Row((Cell("all"), Cell(1), Cell(2.5))), ))
		)
	)


def createFullTable() -> Table:
	"""
	Create a table using every part of the model: IDs, a title, values, alignment, key-value-pairs, groups and spans.

	:returns: The table.
	"""
	table = Table(
		"results",
		"Results",
		(
			ColumnGroup(GroupKind.Header, (Column(columnID="name", horizontalAlignment=HorizontalAlignment.Left), )),
			ColumnGroup(GroupKind.Body, (Column(columnID=1, value=[1, 2]), Column(columnID=2.5)), "values", {"unit": "ms"})
		),
		(
			RowGroup(GroupKind.Header, (Row((Cell("Name"), Cell("Values"), Cell())), )),
			RowGroup(GroupKind.Body, (
				Row((Cell("alpha"), Cell(1), Cell(None, keyValuePairs={"missing": True})), "a", {"x": 1}),
				Row((Cell("beta", verticalAlignment=VerticalAlignment.Bottom), Cell(), Cell()), True)
			), None, {"sorted": False}),
			RowGroup(GroupKind.Footer, (Row((Cell("sum"), Cell(1.5), Cell(None))), ))
		),
		{"source": "test"},
		HorizontalAlignment.Right,
		VerticalAlignment.Top,
		{"owner": "pyTooling", "tags": ["a", "b"]}
	)
	table.Rows[0].Cells[1].ColumnSpan = 2
	table.Rows[3].Cells[1].SetSpan(2, 1)

	return table


def createGroceries() -> Table:
	"""
	Create a table of groceries with a header row group, two body row groups - fruit and vegetables - and a footer row
	group.

	:returns: The table.
	"""
	return Table(
		"groceries",
		"Groceries",
		(ColumnGroup(GroupKind.Body, (Column(columnID="item"), Column(columnID="count"), Column(columnID="price"))), ),
		(
			RowGroup(GroupKind.Header, (Row((Cell("Item"), Cell("Count"), Cell("Price"))), )),
			RowGroup(GroupKind.Body, (Row((Cell("apple"), Cell(6), Cell(0.5))), Row((Cell("pear"), Cell(2), Cell(0.7))))),
			RowGroup(GroupKind.Body, (Row((Cell("carrot"), Cell(10), Cell(0.1))), )),
			RowGroup(GroupKind.Footer, (Row((Cell("total"), Cell(18), Cell(5.4))), ))
		)
	)


class Writing(Testcase):
	def test_Render(self) -> None:
		document = json_loads(JSONWriter().Render(createTable()))

		self.assertEqual(
			{
				"format": "1.0",
				"columnGroups": [{"kind": "Body", "columns": [{"id": "name"}, {"id": "min"}, {"id": "max"}]}],
				"rowGroups": [
					{"kind": "Header", "rows": [{"cells": [{"value": "Name"}, {"value": "Min"}, {"value": "Max"}]}]},
					{"kind": "Body", "rows": [
						{"cells": [{"value": "alpha"}, {"value": 1}, {"value": 2.5}]},
						{"cells": [{"value": "beta"}, {}, {"value": True}]}
					]},
					{"kind": "Footer", "rows": [{"cells": [{"value": "all"}, {"value": 1}, {"value": 2.5}]}]}
				]
			},
			document
		)

	def test_Render_Full(self) -> None:
		document = json_loads(JSONWriter().Render(createFullTable()))

		self.assertEqual("1.0", document["format"])
		self.assertEqual("results", document["id"])
		self.assertEqual("Results", document["title"])
		self.assertEqual({"source": "test"}, document["value"])
		self.assertEqual("Right", document["horizontalAlignment"])
		self.assertEqual("Top", document["verticalAlignment"])
		self.assertEqual({"owner": "pyTooling", "tags": ["a", "b"]}, document["keyValuePairs"])
		self.assertEqual(
			[
				{"kind": "Header", "columns": [{"id": "name", "horizontalAlignment": "Left"}]},
				{
					"kind":          "Body",
					"value":         "values",
					"keyValuePairs": {"unit": "ms"},
					"columns":       [{"id": 1, "value": [1, 2]}, {"id": 2.5}]
				}
			],
			document["columnGroups"]
		)
		self.assertEqual(
			[{"value": "Name"}, {"value": "Values", "columnSpan": 2}, None],
			document["rowGroups"][0]["rows"][0]["cells"]
		)
		self.assertEqual({"sorted": False}, document["rowGroups"][1]["keyValuePairs"])
		self.assertEqual("a", document["rowGroups"][1]["rows"][0]["id"])
		self.assertEqual({"x": 1}, document["rowGroups"][1]["rows"][0]["value"])
		self.assertEqual({"keyValuePairs": {"missing": True}}, document["rowGroups"][1]["rows"][0]["cells"][2])
		self.assertIs(True, document["rowGroups"][1]["rows"][1]["id"])
		self.assertEqual({"value": "beta", "verticalAlignment": "Bottom"}, document["rowGroups"][1]["rows"][1]["cells"][0])
		self.assertEqual(
			[{"value": "sum"}, {"value": 1.5, "columnSpan": 2}, None],
			document["rowGroups"][2]["rows"][0]["cells"]
		)

	def test_Render_Empty(self) -> None:
		self.assertEqual({"format": "1.0", "columnGroups": [], "rowGroups": []}, json_loads(JSONWriter().Render(Table())))

	def test_Render_Indent(self) -> None:
		table = Table(title="Empty")

		self.assertEqual(
			"{\"format\": \"1.0\", \"title\": \"Empty\", \"columnGroups\": [], \"rowGroups\": []}",
			JSONWriter(indent=None).Render(table)
		)
		self.assertEqual(
			"{\n \"format\": \"1.0\",\n \"title\": \"Empty\",\n \"columnGroups\": [],\n \"rowGroups\": []\n}",
			JSONWriter(indent=1).Render(table)
		)

	@skipWithoutJSONSchema
	def test_Render_Schema(self) -> None:
		schema =    json_loads(readResourceFile(Resources, SCHEMA_FILES[SCHEMA_VERSION_LATEST]))
		validator = Draft202012Validator(schema)

		for table in (createTable(), createFullTable(), Table()):
			self.assertEqual([], list(validator.iter_errors(json_loads(JSONWriter().Render(table)))))

	def test_Render_Value(self) -> None:
		table = createTable()
		table.Rows[2].Cells[1].Value = datetime(2026, 12, 14)

		with self.assertRaises(JSONTableError) as context:
			_ = JSONWriter().Render(table)
		self.assertEqual("Cell in row 2, column 1 has a value JSON can't encode.", str(context.exception))
		self.assertIsInstance(context.exception.__cause__, TypeError)

		table.Rows[2].Cells[1].Value = float("nan")
		with self.assertRaises(JSONTableError) as context:
			_ = JSONWriter().Render(table)
		self.assertEqual("Cell in row 2, column 1 has a value JSON can't encode.", str(context.exception))
		self.assertIsInstance(context.exception.__cause__, ValueError)

	def test_Render_ElementValues(self) -> None:
		for element, message in (
			(lambda table: table,                 "Table has a value JSON can't encode."),
			(lambda table: table.ColumnGroups[0], "Column group 0 has a value JSON can't encode."),
			(lambda table: table.Columns[2],      "Column 2 has a value JSON can't encode."),
			(lambda table: table.RowGroups[2],    "Row group 2 has a value JSON can't encode."),
			(lambda table: table.Rows[3],         "Row 3 has a value JSON can't encode.")
		):
			table = createTable()
			element(table).Value = Path("Results.json")

			with self.assertRaises(JSONTableError) as context:
				_ = JSONWriter().Render(table)
			self.assertEqual(message, str(context.exception))

	def test_Render_KeyValuePairs(self) -> None:
		table = createTable()
		table.Rows[1]["format"] = {"bold"}

		with self.assertRaises(JSONTableError) as context:
			_ = JSONWriter().Render(table)
		self.assertEqual("Row 1 has a key-value-pair 'format', whose value JSON can't encode.", str(context.exception))

		table = createTable()
		table.Columns[0][1] = "first"

		with self.assertRaises(JSONTableError) as context:
			_ = JSONWriter().Render(table)
		self.assertEqual("Column 0 has a key-value-pair, whose key is not of type 'str'.", str(context.exception))

	def test_Render_IDs(self) -> None:
		table = Table(tableID=("a", 1))

		with self.assertRaises(JSONTableError) as context:
			_ = JSONWriter().Render(table)
		self.assertEqual("Table has an ID JSON can't encode.", str(context.exception))

		table = Table(columnGroups=(ColumnGroup(GroupKind.Body, (Column(columnID=float("inf")), )), ))
		with self.assertRaises(JSONTableError) as context:
			_ = JSONWriter().Render(table)
		self.assertEqual("Column 0 has an ID JSON can't encode.", str(context.exception))

		table = Table(rowGroups=(RowGroup(GroupKind.Body, (Row(rowID=None), Row(rowID=frozenset()))), ))
		with self.assertRaises(JSONTableError) as context:
			_ = JSONWriter().Render(table)
		self.assertEqual("Row 1 has an ID JSON can't encode.", str(context.exception))

	def test_Records(self) -> None:
		writer = JSONWriter(JSONDialect.Records)
		table =  createTable()
		table.Rows[1]["format"] = {"bold"}
		table.Rows[0].Cells[0].Value = datetime(2026, 12, 14)

		self.assertTrue(writer.IsValid(table))
		self.assertEqual(
			[{"name": "alpha", "min": 1, "max": 2.5}, {"name": "beta", "min": None, "max": True}],
			json_loads(writer.Render(table))
		)

	def test_Records_Value(self) -> None:
		table = createTable()
		table.Rows[2].Cells[0].Value = datetime(2026, 12, 14)

		with self.assertRaises(JSONTableError) as context:
			_ = JSONWriter(JSONDialect.Records).Render(table)
		self.assertEqual("Cell in row 2, column 0 has a value JSON can't encode.", str(context.exception))

	def test_Records_IDs(self) -> None:
		table = Table(columnGroups=(ColumnGroup(GroupKind.Body, (Column(columnID="a"), Column(columnID=1))), ))

		self.assertFalse(JSONWriter(JSONDialect.Records).IsValid(table))
		self.assertTrue(JSONWriter().IsValid(table))
		with self.assertRaises(JSONTableError) as context:
			_ = JSONWriter(JSONDialect.Records).Render(table)
		self.assertEqual("Column 1 has no ID of type 'str', which records need as key.", str(context.exception))

	def test_Records_Spans(self) -> None:
		table = createTable()
		table.Rows[2].Cells[0].ColumnSpan = 2

		self.assertFalse(JSONWriter(JSONDialect.Records).IsValid(table))
		with self.assertRaises(JSONTableError) as context:
			_ = JSONWriter(JSONDialect.Records).Render(table)
		self.assertEqual(
			"Table has a cell spanning several columns or rows, which records can't hold.",
			str(context.exception)
		)
		self.assertIn("Got the cell in row 2, column 0 spanning 2 columns and 1 rows.", context.exception.__notes__)

	def test_Records_Empty(self) -> None:
		self.assertEqual("[]", JSONWriter(JSONDialect.Records).Render(Table()))

	def test_GroupedRecords(self) -> None:
		writer = JSONWriter(JSONDialect.GroupedRecords)
		table =  createGroceries()

		self.assertTrue(writer.IsValid(table))
		self.assertEqual(
			{
				"format":  "1.0",
				"id":      "groceries",
				"title":   "Groceries",
				"columns": ["item", "count", "price"],
				"headers": [
					{"item": "Item",   "count": "Count", "price": "Price"}
				],
				"body": [
					{"item": "apple",  "count": 6,       "price": 0.5},
					{"item": "pear",   "count": 2,       "price": 0.7},
					{"item": "carrot", "count": 10,      "price": 0.1}
				],
				"footers": [
					{"item": "total",  "count": 18,      "price": 5.4}
				]
			},
			json_loads(writer.Render(table))
		)
		self.assertEqual(
			["format", "id", "title", "columns", "headers", "body", "footers"],
			list(json_loads(writer.Render(table)))
		)

	def test_GroupedRecords_NoIDNoTitle(self) -> None:
		table = createTable()
		table.RemoveRowGroup(table.RowGroups[2])
		table.RemoveRowGroup(table.RowGroups[0])

		self.assertEqual(
			{
				"format":  "1.0",
				"columns": ["name", "min", "max"],
				"body":    [{"name": "alpha", "min": 1, "max": 2.5}, {"name": "beta", "min": None, "max": True}]
			},
			json_loads(JSONWriter(JSONDialect.GroupedRecords).Render(table))
		)

	def test_GroupedRecords_Order(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(columnID="item"), )), ),
			rowGroups=(
				RowGroup(GroupKind.Body, (Row((Cell("apple"), )), )),
				RowGroup(GroupKind.Header, (Row((Cell("Vegetables"), )), )),
				RowGroup(GroupKind.Body, (Row((Cell("carrot"), )), ))
			)
		)

		self.assertFalse(JSONWriter(JSONDialect.GroupedRecords).IsValid(table))
		self.assertTrue(JSONWriter(JSONDialect.Records).IsValid(table))
		with self.assertRaises(JSONTableError) as context:
			_ = JSONWriter(JSONDialect.GroupedRecords).Render(table)
		self.assertEqual(
			"Row group 1 of kind 'Header' follows one of kind 'Body', which grouped records can't hold.",
			str(context.exception)
		)
		self.assertIn(
			"Grouped records hold the header rows first, then the body rows, then the footer rows.",
			context.exception.__notes__
		)

	def test_GroupedRecords_Value(self) -> None:
		table = createGroceries()
		table.Rows[0].Cells[2].Value = datetime(2026, 12, 14)

		with self.assertRaises(JSONTableError) as context:
			_ = JSONWriter(JSONDialect.GroupedRecords).Render(table)
		self.assertEqual("Cell in row 0, column 2 has a value JSON can't encode.", str(context.exception))

	def test_GroupedRecords_IDs(self) -> None:
		table = Table(("groceries", 2026))

		with self.assertRaises(JSONTableError) as context:
			_ = JSONWriter(JSONDialect.GroupedRecords).Render(table)
		self.assertEqual("Table has an ID JSON can't encode.", str(context.exception))

		table = Table(columnGroups=(ColumnGroup(GroupKind.Body, (Column(columnID="a"), Column())), ))

		self.assertFalse(JSONWriter(JSONDialect.GroupedRecords).IsValid(table))
		with self.assertRaises(JSONTableError) as context:
			_ = JSONWriter(JSONDialect.GroupedRecords).Render(table)
		self.assertEqual("Column 1 has no ID of type 'str', which records need as key.", str(context.exception))

	def test_GroupedRecords_Spans(self) -> None:
		table = createGroceries()
		table.Rows[4].Cells[1].Value = None
		table.Rows[4].Cells[0].ColumnSpan = 2

		self.assertFalse(JSONWriter(JSONDialect.GroupedRecords).IsValid(table))
		with self.assertRaises(JSONTableError) as context:
			_ = JSONWriter(JSONDialect.GroupedRecords).Render(table)
		self.assertEqual(
			"Table has a cell spanning several columns or rows, which records can't hold.",
			str(context.exception)
		)

	def test_GroupedRecords_Empty(self) -> None:
		self.assertEqual(
			"{\"format\": \"1.0\", \"columns\": []}",
			JSONWriter(JSONDialect.GroupedRecords, None).Render(Table())
		)

	def test_Reuse(self) -> None:
		writer = JSONWriter()

		self.assertEqual(writer.Render(createFullTable()), writer.Render(createFullTable()))
		self.assertEqual(writer.Render(createTable()), writer.Render(createTable()))

	def test_Write(self) -> None:
		with TemporaryDirectory() as directory:
			path = Path(directory) / "sub" / "Results.json"
			JSONWriter().Write(createFullTable(), path)

			self.assertEqual(JSONWriter().Render(createFullTable()).encode("utf-8"), path.read_bytes())

	def test_Write_Failing(self) -> None:
		with TemporaryDirectory() as directory:
			path = Path(directory) / "File"
			path.write_bytes(b"")

			with self.assertRaises(JSONTableError) as context:
				JSONWriter().Write(createTable(), path / "Results.json")
			self.assertEqual(f"Directory '{path}' couldn't be created.", str(context.exception))

			with self.assertRaises(JSONTableError) as context:
				JSONWriter().Write(createTable(), Path(directory))
			self.assertEqual(f"File '{directory}' couldn't be written.", str(context.exception))

	def test_Table_ToJSON(self) -> None:
		with TemporaryDirectory() as directory:
			path = Path(directory) / "Results.json"
			createTable().ToJSON(path, JSONDialect.Records, None)

			self.assertEqual(JSONWriter(JSONDialect.Records, None).Render(createTable()), path.read_text(encoding="utf-8"))

			createGroceries().ToJSON(path, JSONDialect.GroupedRecords)
			self.assertEqual(
				JSONWriter(JSONDialect.GroupedRecords).Render(createGroceries()),
				path.read_text(encoding="utf-8")
			)

			createTable().ToJSON(path)
			self.assertEqual(JSONWriter().Render(createTable()), path.read_text(encoding="utf-8"))

			createTable().ToJSON(path, None)
			self.assertEqual(JSONWriter().Render(createTable()), path.read_text(encoding="utf-8"))

	def test_Properties(self) -> None:
		writer = JSONWriter(JSONDialect.GroupedRecords, 4)

		self.assertIs(JSONDialect.GroupedRecords, writer.Dialect)
		self.assertEqual(4, writer.Indent)
		self.assertIs(JSONDialect.Document, JSONWriter().Dialect)
		self.assertIs(JSONDialect.Document, JSONDialect.DEFAULT)
		self.assertEqual(2, JSONWriter().Indent)
		self.assertEqual("Table-v1.0.schema.json", FormatVersion.Version1_0.Schema.name)
		self.assertEqual({FormatVersion.Version1_0: Path("Table-v1.0.schema.json")}, SCHEMA_FILES)

	def test_Parameters(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = JSONWriter(None)
		self.assertEqual("Parameter 'dialect' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = JSONWriter("records")
		self.assertEqual("Parameter 'dialect' is not of type 'JSONDialect'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = JSONWriter(True)
		self.assertEqual("Parameter 'dialect' is not of type 'JSONDialect'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = JSONWriter(indent="\t")
		self.assertEqual("Parameter 'indent' is not of type 'int'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = JSONWriter(indent=True)
		self.assertEqual("Parameter 'indent' is not of type 'int'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = JSONWriter(indent=-1)
		self.assertEqual("Parameter 'indent' is negative.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = JSONWriter().IsValid(None)
		self.assertEqual("Parameter 'table' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = JSONWriter().Render("table")
		self.assertEqual("Parameter 'table' is not of type 'Table'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			JSONWriter().Write(createTable(), None)
		self.assertEqual("Parameter 'path' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			JSONWriter().Write(createTable(), "Results.json")
		self.assertEqual("Parameter 'path' is not of type 'Path'.", str(context.exception))


class Reading(Testcase):
	@skipWithoutJSONSchema
	def test_Parse(self) -> None:
		table = JSONReader().Parse(JSONWriter().Render(createTable()))

		self.assertEqual(rowValues(createTable()), rowValues(table))
		self.assertEqual(["name", "min", "max"], [column.ID for column in table.Columns])
		self.assertEqual([GroupKind.Header, GroupKind.Body, GroupKind.Footer], [group.Kind for group in table.RowGroups])

	@skipWithoutJSONSchema
	def test_Parse_Full(self) -> None:
		text =  JSONWriter().Render(createFullTable())
		table = JSONReader().Parse(text)

		self.assertEqual(text, JSONWriter().Render(table))
		self.assertEqual("results", table.ID)
		self.assertEqual("Results", table.Title)
		self.assertEqual({"source": "test"}, table.Value)
		self.assertIs(HorizontalAlignment.Right, table.HorizontalAlignment)
		self.assertIs(VerticalAlignment.Top, table.VerticalAlignment)
		self.assertEqual("pyTooling", table["owner"])
		self.assertEqual([GroupKind.Header, GroupKind.Body], [group.Kind for group in table.ColumnGroups])
		self.assertEqual("ms", table.ColumnGroups[1]["unit"])
		self.assertEqual("values", table.ColumnGroups[1].Value)
		self.assertEqual(["name", 1, 2.5], [column.ID for column in table.Columns])
		self.assertEqual([None, "a", True, None], [row.ID for row in table.Rows])
		self.assertIs(table.Rows[1], table.GetRow("a"))
		self.assertEqual(2, table.Rows[0].Cells[1].ColumnSpan)
		self.assertIs(table.Rows[0].Cells[1], table.Rows[0].Cells[2].Anchor)
		self.assertEqual(2, table.Rows[3].Cells[1].ColumnSpan)
		self.assertIs(VerticalAlignment.Bottom, table.Rows[2].Cells[0].VerticalAlignment)
		self.assertTrue(table.Rows[1].Cells[2]["missing"])

	@skipWithoutJSONSchema
	def test_Parse_Minimal(self) -> None:
		table = JSONReader().Parse("{\"format\": \"1.0\"}")

		self.assertEqual(0, table.ColumnCount)
		self.assertEqual(0, table.RowCount)
		self.assertIsNone(table.Title)

	@skipWithoutJSONSchema
	def test_Parse_RowSpan(self) -> None:
		table = Table(
			columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column())), ),
			rowGroups=(RowGroup(GroupKind.Body, (Row((Cell("a"), Cell("b"))), Row((Cell(), Cell("c"))))), )
		)
		table.Rows[0].Cells[0].SetSpan(1, 2)
		text = JSONWriter().Render(table)

		self.assertEqual(text, JSONWriter().Render(JSONReader().Parse(text)))

	def test_Parse_InvalidJSON(self) -> None:
		with self.assertRaises(JSONTableError) as context:
			_ = JSONReader().Parse("{\"format\": ")
		self.assertEqual("Text isn't valid JSON.", str(context.exception))

	def test_Parse_NoObject(self) -> None:
		with self.assertRaises(JSONTableError) as context:
			_ = JSONReader().Parse("[]")
		self.assertEqual("Document isn't a JSON object.", str(context.exception))

	def test_Parse_FormatVersion(self) -> None:
		with self.assertRaises(JSONTableError) as context:
			_ = JSONReader().Parse("{}")
		self.assertEqual("Document states no format version.", str(context.exception))
		self.assertIn("Known format versions: 1.0.", context.exception.__notes__)

		with self.assertRaises(JSONTableError) as context:
			_ = JSONReader().Parse("{\"format\": \"0.9\"}")
		self.assertEqual("Document states the unknown format version '0.9'.", str(context.exception))

		with self.assertRaises(JSONTableError) as context:
			_ = JSONReader().Parse("{\"format\": 1.0}")
		self.assertEqual("Document states the unknown format version '1.0'.", str(context.exception))

	@skipWithoutJSONSchema
	def test_Parse_Schema(self) -> None:
		with self.assertRaises(JSONTableError) as context:
			_ = JSONReader().Parse("{\"format\": \"1.0\", \"rowGroups\": [{\"kind\": \"Middle\"}], \"color\": 1}")
		self.assertEqual("Document isn't valid according to JSON Schema 'Table-v1.0.schema.json'.", str(context.exception))
		self.assertEqual(2, len(context.exception.__notes__))
		self.assertTrue(context.exception.__notes__[1].startswith("document/rowGroups/0/kind: 'Middle' is not one of"))

	@skipWithoutJSONSchema
	def test_Parse_CellCount(self) -> None:
		document = {
			"format":       "1.0",
			"columnGroups": [{"kind": "Body", "columns": [{}, {}]}],
			"rowGroups":    [{"kind": "Body", "rows": [{"cells": [{}, {}]}, {"cells": [{}]}]}]
		}

		with self.assertRaises(JSONTableError) as context:
			_ = JSONReader().Parse(json_dumps(document))
		self.assertEqual("Row 1 has 1 cells, but the table has 2 columns.", str(context.exception))

	@skipWithoutJSONSchema
	def test_Parse_DuplicateIDs(self) -> None:
		document = {
			"format":       "1.0",
			"columnGroups": [{"kind": "Body", "columns": [{"id": "a"}]}],
			"rowGroups":    [{"kind": "Body", "rows": [{"id": 1, "cells": [{}]}, {"id": 1, "cells": [{}]}]}]
		}

		with self.assertRaises(JSONTableError) as context:
			_ = JSONReader().Parse(json_dumps(document))
		self.assertEqual("Document has two rows with ID '1'.", str(context.exception))

		document = {
			"format":       "1.0",
			"columnGroups": [{"kind": "Body", "columns": [{"id": "a"}]}, {"kind": "Footer", "columns": [{"id": "a"}]}]
		}

		with self.assertRaises(JSONTableError) as context:
			_ = JSONReader().Parse(json_dumps(document))
		self.assertEqual("Document has two columns with ID 'a'.", str(context.exception))

	@skipWithoutJSONSchema
	def test_Parse_Spans(self) -> None:
		document = {
			"format":       "1.0",
			"columnGroups": [{"kind": "Body", "columns": [{}, {}]}],
			"rowGroups":    [{"kind": "Body", "rows": [{"cells": [{"columnSpan": 3}, None]}]}]
		}

		with self.assertRaises(JSONTableError) as context:
			_ = JSONReader().Parse(json_dumps(document))
		self.assertEqual("Span of the cell in row 0, column 0 doesn't fit the table.", str(context.exception))

		document["rowGroups"][0]["rows"][0]["cells"] = [{}, None]
		with self.assertRaises(JSONTableError) as context:
			_ = JSONReader().Parse(json_dumps(document))
		self.assertEqual("Cell in row 0, column 1 is 'null', but no span covers it.", str(context.exception))

		document["rowGroups"][0]["rows"][0]["cells"] = [{"columnSpan": 2}, {}]
		with self.assertRaises(JSONTableError) as context:
			_ = JSONReader().Parse(json_dumps(document))
		self.assertEqual("Span covers the cell in row 0, column 1, which isn't 'null'.", str(context.exception))

	def test_Records(self) -> None:
		table = JSONReader(JSONDialect.Records).Parse(
			"[{\"name\": \"alpha\", \"min\": 1}, {\"max\": 2.5, \"name\": \"beta\"}]"
		)

		self.assertEqual(["name", "min", "max"], [column.ID for column in table.Columns])
		self.assertEqual([["alpha", 1, None], ["beta", None, 2.5]], rowValues(table))
		self.assertEqual(1, table.RowGroupCount)
		self.assertIs(GroupKind.Body, table.RowGroups[0].Kind)

	def test_Records_RoundTrip(self) -> None:
		text = JSONWriter(JSONDialect.Records).Render(createTable())

		self.assertEqual(text, JSONWriter(JSONDialect.Records).Render(JSONReader(JSONDialect.Records).Parse(text)))

	def test_Records_Invalid(self) -> None:
		with self.assertRaises(JSONTableError) as context:
			_ = JSONReader(JSONDialect.Records).Parse("{\"format\": \"1.0\"}")
		self.assertEqual("Records aren't a JSON array.", str(context.exception))

		with self.assertRaises(JSONTableError) as context:
			_ = JSONReader(JSONDialect.Records).Parse("[{}, 1]")
		self.assertEqual("Record 1 isn't a JSON object.", str(context.exception))

	def test_Records_Empty(self) -> None:
		table = JSONReader(JSONDialect.Records).Parse("[]")

		self.assertEqual(0, table.ColumnCount)
		self.assertEqual(0, table.RowCount)

	def test_GroupedRecords(self) -> None:
		text =  JSONWriter(JSONDialect.GroupedRecords).Render(createGroceries())
		table = JSONReader(JSONDialect.GroupedRecords).Parse(text)

		self.assertEqual("groceries", table.ID)
		self.assertEqual("Groceries", table.Title)
		self.assertEqual(["item", "count", "price"], [column.ID for column in table.Columns])
		self.assertEqual([GroupKind.Body], [group.Kind for group in table.ColumnGroups])
		self.assertEqual([GroupKind.Header, GroupKind.Body, GroupKind.Footer], [group.Kind for group in table.RowGroups])
		self.assertEqual(rowValues(createGroceries()), rowValues(table))
		self.assertEqual(3, table.RowGroups[1].RowCount)

	def test_GroupedRecords_RoundTrip(self) -> None:
		writer = JSONWriter(JSONDialect.GroupedRecords)
		text =   writer.Render(createGroceries())

		self.assertEqual(text, writer.Render(JSONReader(JSONDialect.GroupedRecords).Parse(text)))

	def test_GroupedRecords_Minimal(self) -> None:
		table = JSONReader(JSONDialect.GroupedRecords).Parse(
			"{\"format\": \"1.0\", \"columns\": [\"a\", \"b\"], \"body\": [{\"b\": 2}, {}]}"
		)

		self.assertIsNone(table.ID)
		self.assertIsNone(table.Title)
		self.assertEqual([GroupKind.Body], [group.Kind for group in table.RowGroups])
		self.assertEqual([[None, 2], [None, None]], rowValues(table))

		table = JSONReader(JSONDialect.GroupedRecords).Parse("{\"format\": \"1.0\", \"columns\": [], \"headers\": []}")

		self.assertEqual(0, table.ColumnCount)
		self.assertEqual([GroupKind.Body], [group.Kind for group in table.RowGroups])
		self.assertEqual(0, table.RowCount)

	def test_GroupedRecords_Invalid(self) -> None:
		reader = JSONReader(JSONDialect.GroupedRecords)

		with self.assertRaises(JSONTableError) as context:
			_ = reader.Parse("[]")
		self.assertEqual("Grouped records aren't a JSON object.", str(context.exception))

		with self.assertRaises(JSONTableError) as context:
			_ = reader.Parse("{\"columns\": []}")
		self.assertEqual("Grouped records state no format version.", str(context.exception))
		self.assertIn("Known format versions: 1.0.", context.exception.__notes__)

		with self.assertRaises(JSONTableError) as context:
			_ = reader.Parse("{\"format\": \"0.9\", \"columns\": []}")
		self.assertEqual("Grouped records state the unknown format version '0.9'.", str(context.exception))

		with self.assertRaises(JSONTableError) as context:
			_ = reader.Parse("{\"format\": \"1.0\", \"columns\": [], \"footer\": []}")
		self.assertEqual("Grouped records have the unknown key 'footer'.", str(context.exception))
		self.assertIn("Known keys: format, id, title, columns, headers, body, footers.", context.exception.__notes__)

		with self.assertRaises(JSONTableError) as context:
			_ = reader.Parse("{\"format\": \"1.0\", \"id\": [1], \"columns\": []}")
		self.assertEqual("Grouped records have an ID, which isn't a text, a number or a boolean.", str(context.exception))

		with self.assertRaises(JSONTableError) as context:
			_ = reader.Parse("{\"format\": \"1.0\", \"title\": 1, \"columns\": []}")
		self.assertEqual("Grouped records have a title, which isn't a text.", str(context.exception))

	def test_GroupedRecords_Columns(self) -> None:
		reader = JSONReader(JSONDialect.GroupedRecords)

		with self.assertRaises(JSONTableError) as context:
			_ = reader.Parse("{\"format\": \"1.0\", \"body\": []}")
		self.assertEqual("Grouped records have no column IDs ('columns').", str(context.exception))

		with self.assertRaises(JSONTableError) as context:
			_ = reader.Parse("{\"format\": \"1.0\", \"columns\": {\"a\": 1}}")
		self.assertEqual("Column IDs ('columns') of grouped records aren't a JSON array.", str(context.exception))

		with self.assertRaises(JSONTableError) as context:
			_ = reader.Parse("{\"format\": \"1.0\", \"columns\": [\"a\", 1]}")
		self.assertEqual("Column ID 1 of grouped records isn't a text.", str(context.exception))

		with self.assertRaises(JSONTableError) as context:
			_ = reader.Parse("{\"format\": \"1.0\", \"columns\": [\"a\", \"b\", \"a\"]}")
		self.assertEqual("Grouped records have two columns with ID 'a'.", str(context.exception))

	def test_GroupedRecords_Rows(self) -> None:
		reader = JSONReader(JSONDialect.GroupedRecords)

		with self.assertRaises(JSONTableError) as context:
			_ = reader.Parse("{\"format\": \"1.0\", \"columns\": [\"a\"], \"footers\": {\"a\": 1}}")
		self.assertEqual("Records 'footers' of grouped records aren't a JSON array.", str(context.exception))

		with self.assertRaises(JSONTableError) as context:
			_ = reader.Parse("{\"format\": \"1.0\", \"columns\": [\"a\"], \"headers\": [{}, [\"A\"]]}")
		self.assertEqual("Record 1 of 'headers' isn't a JSON object.", str(context.exception))

		with self.assertRaises(JSONTableError) as context:
			_ = reader.Parse("{\"format\": \"1.0\", \"columns\": [\"a\", \"b\"], \"body\": [{\"a\": 1, \"c\": 3}]}")
		self.assertEqual("Record 0 of 'body' has the key 'c', which isn't a column ID.", str(context.exception))
		self.assertIn("Column IDs: a, b.", context.exception.__notes__)

	@skipWithoutJSONSchema
	def test_Read(self) -> None:
		with TemporaryDirectory() as directory:
			path = Path(directory) / "Results.json"
			JSONWriter().Write(createFullTable(), path)

			self.assertEqual(JSONWriter().Render(createFullTable()), JSONWriter().Render(JSONReader().Read(path)))

			path.write_bytes("[{\"name\": \"25 °C\"}]".encode("latin-1"))
			with self.assertRaises(JSONTableError) as context:
				_ = JSONReader(JSONDialect.Records).Read(path)
			self.assertEqual(f"File '{path}' isn't encoded in UTF-8.", str(context.exception))

			with self.assertRaises(JSONTableError) as context:
				_ = JSONReader().Read(Path(directory) / "Missing.json")
			self.assertEqual(f"File '{Path(directory) / 'Missing.json'}' couldn't be read.", str(context.exception))

	@skipWithoutJSONSchema
	def test_Table_FromJSON(self) -> None:
		with TemporaryDirectory() as directory:
			path = Path(directory) / "Results.json"
			createFullTable().ToJSON(path)
			self.assertEqual("Results", Table.FromJSON(path).Title)
			self.assertEqual("Results", Table.FromJSON(path, None).Title)

			createTable().ToJSON(path, JSONDialect.Records)
			self.assertEqual([["alpha", 1, 2.5], ["beta", None, True]], rowValues(Table.FromJSON(path, JSONDialect.Records)))

			createGroceries().ToJSON(path, JSONDialect.GroupedRecords)
			self.assertEqual(rowValues(createGroceries()), rowValues(Table.FromJSON(path, JSONDialect.GroupedRecords)))

	def test_Properties(self) -> None:
		self.assertIs(JSONDialect.GroupedRecords, JSONReader(JSONDialect.GroupedRecords).Dialect)
		self.assertIs(JSONDialect.Document, JSONReader().Dialect)

	def test_Parameters(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = JSONReader(None)
		self.assertEqual("Parameter 'dialect' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = JSONReader("records")
		self.assertEqual("Parameter 'dialect' is not of type 'JSONDialect'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = JSONReader(True)
		self.assertEqual("Parameter 'dialect' is not of type 'JSONDialect'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = JSONReader().Parse(None)
		self.assertEqual("Parameter 'text' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = JSONReader().Parse(b"{}")
		self.assertEqual("Parameter 'text' is not of type 'str'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = JSONReader().Read(None)
		self.assertEqual("Parameter 'path' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = JSONReader().Read("Results.json")
		self.assertEqual("Parameter 'path' is not of type 'Path'.", str(context.exception))
