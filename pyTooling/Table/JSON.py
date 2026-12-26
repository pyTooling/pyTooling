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
Reading and writing a :class:`~pyTooling.Table.Table` as JSON.

A :class:`JSONWriter` writes a table as a JSON document, a :class:`JSONReader` reads one into a table.
:meth:`Table.ToJSON() <pyTooling.Table.Table.ToJSON>` and :meth:`Table.FromJSON() <pyTooling.Table.Table.FromJSON>` are
shortcuts for both. The document holds the whole table - title, IDs, groups with their kinds, spans, alignment, values
and key-value-pairs - and states its format version (:class:`FormatVersion`), so a table is read back as it was written.
As other dialects (:class:`JSONDialect`), both write and read **records** - a list of objects, one per body row, keyed
by column ID - and **grouped records** - the column IDs and a list of records per row-group kind.

.. hint::

   See :ref:`high-level help <STRUCT/Table/JSON>` for explanations and usage examples.

.. seealso::

   :ref:`SCHEMAS/Table-v1.0`
      |rarr| The JSON Schema of a table's document.
   :mod:`pyTooling.Table.CSV`
      |rarr| Reading and writing a table as CSV.
"""
from json                  import JSONDecodeError, dumps as json_dumps, loads as json_loads
from math                  import isfinite
from pathlib               import Path
from typing                import Any, Generator, Hashable, Optional as Nullable, Self

from pyTooling             import Resources
from pyTooling.Common      import StringEnum, getFullyQualifiedName, readResourceFile
from pyTooling.Decorators  import export, readonly
from pyTooling.Exceptions  import MissingDependencyError, ToolingException
from pyTooling.MetaClasses import ExtendedType
from pyTooling.Table       import GroupKind, HorizontalAlignment, VerticalAlignment, TableError, DuplicateRowError, \
                                  DuplicateColumnError, SpanError, Base, AlignmentMixin, Cell, SpannedCell, Row, \
                                  Column, RowGroup, ColumnGroup, Table, Visitor


__all__ = ["SCHEMA_VERSION_LATEST", "SCHEMA_FILES"]


@export
class JSONTableError(TableError):
	"""
	The exception is raised when a table can't be written as JSON or read from a JSON document.

	For example, a cell's value JSON can't encode - like a :class:`~datetime.datetime` - can't be written, and a document
	of an unknown format version can't be read.
	"""


@export
class FormatVersion(StringEnum):
	"""
	Version of the JSON format of a table, as a document's ``format`` states it.

	Each version has its JSON Schema in :mod:`pyTooling.Resources`.
	"""

	_schema: Path  #: The JSON Schema a document of this version is validated against.

	Version1_0 = "1.0", "Table-v1.0.schema.json"  #: Format version 1.0.

	def __new__(cls, value: str, schema: str) -> Self:
		"""
		Create a member from its value and its schema.

		:param value:  The member's value.
		:param schema: The file name of the JSON Schema a document of this version is validated against.
		:returns:      The member.
		"""
		member =         str.__new__(cls, value)
		member._value_ = value
		member._schema = Path(schema)

		return member

	@readonly
	def Schema(self) -> Path:
		"""
		Read-only property to access the file name of the JSON Schema a document of this version is validated against
		(:attr:`_schema`).

		:returns: The schema's file name in :mod:`pyTooling.Resources`.
		"""
		return self._schema


@export
class JSONDialect(StringEnum):
	"""
	Dialect of the JSON text a :class:`JSONWriter` writes and a :class:`JSONReader` reads.

	.. seealso::

	   :ref:`STRUCT/Table/JSON`
	      |rarr| The dialects with examples.
	"""

	Document =       "document"         #: A JSON object holding the whole table, as its JSON Schema describes it.
	Records =        "records"          #: A JSON array of objects, one per body row, keyed by column ID.
	GroupedRecords = "grouped-records"  #: A JSON object of the column IDs and the records of each row-group kind.

	DEFAULT = Document                  #: The dialect used if none is given.


SCHEMA_VERSION_LATEST: FormatVersion = FormatVersion.Version1_0
"""Latest format version, and the one a :class:`JSONWriter` writes."""

SCHEMA_FILES: dict[FormatVersion, Path] = {version: version.Schema for version in FormatVersion}
"""JSON Schema file per format version, in :mod:`pyTooling.Resources`. Built from :attr:`FormatVersion.Schema`."""

_GROUPED_RECORDS_KEYS: dict[GroupKind, str] = {
	GroupKind.Header: "headers",
	GroupKind.Body:   "body",
	GroupKind.Footer: "footers"
}
"""Key of the records of each row-group kind in grouped records, in the order of the keys."""


@export
class JSONWriter(Visitor):
	"""
	A writer of tables as JSON documents and files.

	A **document** is a JSON object holding the whole table: its format version (``format``), ID, title, value,
	alignment and key-value-pairs, its column groups with their columns and its row groups with their rows and the rows'
	cells. A group states its kind. An element states only what it has: no ``id`` for an element without an ID, no
	``value`` for an element without a value. An alignment is an element's own, not the looked up one. A cell spanning
	several columns or rows states its ``columnSpan`` and ``rowSpan``; a position covered by a span is ``null``.

	**Records** are a JSON array of objects: one per row of the body row groups, mapping each column's ID to the row's
	value in that column. Every column needs an ID of type :class:`str`, and no cell may span several columns or rows
	(:meth:`IsValid`).

	**Grouped records** are a JSON object: the format version (``format``), the table's ID and title, if it has them, the
	column IDs (``columns``), and the records of the header, body and footer rows (``headers``, ``body``, ``footers``).
	The rows of several row groups of one kind are one list; a kind without rows is left out, like a missing ID or title.
	Besides the needs of records, the row groups must be in the order header, body, footer (:meth:`IsValid`).

	A value is written as the :mod:`json` module writes it: a tuple as an array, the keys of a dictionary as texts. A
	value JSON can't encode - a :class:`~datetime.datetime`, a :class:`~pathlib.Path`, an own class, a ``NaN`` - raises
	a :exc:`JSONTableError` naming its element. A writer is configured once and writes many tables.

	.. attention::

	   Records hold the body rows' values only: no title, no groups, no row IDs, no alignment and no key-value-pairs, no
	   header and no footer rows. Grouped records hold the table's ID and title, the column IDs and all rows' values by
	   row-group kind: no boundaries between row groups of one kind, no column groups, no row IDs, no values of the
	   table, its groups, rows and columns, no alignment and no key-value-pairs.
	"""

	_dialect:      JSONDialect           #: Dialect of the JSON texts written.
	_indent:       Nullable[int]         #: Number of blanks indenting a nesting level, or ``None`` for one line.
	_document:     Any                   #: The document, the records or the grouped records built by :meth:`Render`.
	_columnGroups: list[dict[str, Any]]  #: Column groups of the document built by :meth:`Render`.
	_columns:      list[dict[str, Any]]  #: Columns of the column group being visited.
	_rowGroups:    list[dict[str, Any]]  #: Row groups of the document built by :meth:`Render`.
	_rows:         list[dict[str, Any]]  #: Rows of the row group being visited, or the list its grouped records go to.
	_cells:        list[Any]             #: Cells of the row being visited, or its values for records.
	_columnIDs:    list[str]             #: IDs of the table's columns, the keys of records.

	def __init__(self, dialect: JSONDialect = JSONDialect.DEFAULT, indent: Nullable[int] = 2) -> None:
		"""
		Initializes a writer of JSON documents and files.

		:param dialect:     Optional, dialect of the JSON texts written. Default: :attr:`JSONDialect.Document
		                    <pyTooling.Table.JSON.JSONDialect.Document>`.
		:param indent:      Optional, number of blanks indenting a nesting level, or ``None`` for one line. Default:
		                    ``2``.
		:raises ValueError: If parameter 'dialect' is None.
		:raises TypeError:  If parameter 'dialect' is not of type :class:`~pyTooling.Table.JSON.JSONDialect`.
		:raises TypeError:  If parameter 'indent' is not of type :class:`int`.
		:raises ValueError: If parameter 'indent' is negative.
		"""
		super().__init__()

		if dialect is None:
			raise ValueError("Parameter 'dialect' is None.")
		elif not isinstance(dialect, JSONDialect):
			ex = TypeError("Parameter 'dialect' is not of type 'JSONDialect'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(dialect)}'.")
			raise ex

		if indent is not None:
			if not isinstance(indent, int) or isinstance(indent, bool):
				ex = TypeError("Parameter 'indent' is not of type 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(indent)}'.")
				raise ex
			elif indent < 0:
				ex = ValueError("Parameter 'indent' is negative.")
				ex.add_note(f"Got value '{indent}'.")
				raise ex

		self._dialect =      dialect
		self._indent =       indent
		self._document =     None
		self._columnGroups = []
		self._columns =      []
		self._rowGroups =    []
		self._rows =         []
		self._cells =        []
		self._columnIDs =    []

	@readonly
	def Dialect(self) -> JSONDialect:
		"""
		Read-only property to access the dialect of the JSON texts written (:attr:`_dialect`).

		:returns: The dialect of the writer.
		"""
		return self._dialect

	@readonly
	def Indent(self) -> Nullable[int]:
		"""
		Read-only property to access the number of blanks indenting a nesting level (:attr:`_indent`).

		:returns: The number of blanks, or ``None`` for one line.
		"""
		return self._indent

	def IsValid(self, table: Table) -> bool:
		"""
		Check if a table can be written in the writer's dialect.

		A document expresses every table. Records need an ID of type :class:`str` for each column and no cell spanning
		several columns or rows. Grouped records need the same, and the row groups in the order header, body, footer.
		Values are checked by :meth:`Render`.

		:param table:       The table to check.
		:returns:           ``True``, if the table can be written.
		:raises ValueError: If parameter 'table' is None.
		:raises TypeError:  If parameter 'table' is not of type :class:`~pyTooling.Table.Table`.
		"""
		if table is None:
			raise ValueError("Parameter 'table' is None.")
		elif not isinstance(table, Table):
			ex = TypeError("Parameter 'table' is not of type 'Table'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(table)}'.")
			raise ex

		if self._dialect is JSONDialect.Document:
			return True

		for column in table.IterateColumns():
			if not isinstance(column._id, str):
				return False

		for row in table.IterateRows():
			for cell in row._cells:
				if cell._columnSpan > 1 or cell._rowSpan > 1:
					return False

		if self._dialect is JSONDialect.GroupedRecords:
			for previousGroup, rowGroup in zip(table._rowGroups, table._rowGroups[1:]):
				if rowGroup._kind.value < previousGroup._kind.value:
					return False

		return True

	def Render(self, table: Table) -> str:
		"""
		Write a table as a JSON document, as records or as grouped records.

		:param table:           The table to write.
		:returns:               The JSON text.
		:raises ValueError:     If parameter 'table' is None.
		:raises TypeError:      If parameter 'table' is not of type :class:`~pyTooling.Table.Table`.
		:raises JSONTableError: If a column has no ID of type :class:`str`, while records or grouped records are written.
		:raises JSONTableError: If a cell spans several columns or rows, while records or grouped records are written.
		:raises JSONTableError: If a row group follows one of a later kind, while grouped records are written. |br|
		                        Grouped records hold the header rows first, then the body rows, then the footer rows.
		:raises JSONTableError: If an ID isn't a text, a number or a boolean.
		:raises JSONTableError: If a value is no JSON value.
		:raises JSONTableError: If a key-value-pair's key is not of type :class:`str`.
		:raises JSONTableError: If a key-value-pair's value is no JSON value.
		"""
		if not self.IsValid(table):
			for columnIndex, column in enumerate(table.IterateColumns()):
				if not isinstance(column._id, str):
					ex = JSONTableError(f"Column {columnIndex} has no ID of type 'str', which records need as key.")
					ex.add_note(f"Got ID '{column._id}' of type '{getFullyQualifiedName(column._id)}'.")
					raise ex

			for rowIndex, row in enumerate(table.IterateRows()):
				for columnIndex, cell in enumerate(row._cells):
					if cell._columnSpan > 1 or cell._rowSpan > 1:
						ex = JSONTableError("Table has a cell spanning several columns or rows, which records can't hold.")
						ex.add_note(
							f"Got the cell in row {rowIndex}, column {columnIndex} spanning {cell._columnSpan} columns and "
							f"{cell._rowSpan} rows."
						)
						raise ex

			for groupIndex, (previousGroup, rowGroup) in enumerate(zip(table._rowGroups, table._rowGroups[1:]), start=1):
				if rowGroup._kind.value < previousGroup._kind.value:
					ex = JSONTableError(
						f"Row group {groupIndex} of kind '{rowGroup._kind.name}' follows one of kind '{previousGroup._kind.name}', "
						"which grouped records can't hold."
					)
					ex.add_note("Grouped records hold the header rows first, then the body rows, then the footer rows.")
					raise ex

		def iterateElements() -> Generator[tuple[str, Base, Nullable[Hashable]], None, None]:
			"""
			Nested function iterating the table's elements, each with its name in a message and its ID.

			:returns: A generator to iterate the elements, each as a 3-tuple of its name in a message, the element itself and
			          its ID (``None`` for an element without an ID).
			"""
			yield "Table", table, table._id

			columnIndex = 0
			for groupIndex, columnGroup in enumerate(table._columnGroups):
				yield f"Column group {groupIndex}", columnGroup, None
				for column in columnGroup._columns:
					yield f"Column {columnIndex}", column, column._id
					columnIndex += 1

			rowIndex = 0
			for groupIndex, rowGroup in enumerate(table._rowGroups):
				yield f"Row group {groupIndex}", rowGroup, None
				for row in rowGroup._rows:
					yield f"Row {rowIndex}", row, row._id
					for columnIndex, cell in enumerate(row._cells):
						yield f"Cell in row {rowIndex}, column {columnIndex}", cell, None

					rowIndex += 1

		if self._dialect is not JSONDialect.Document:
			if self._dialect is JSONDialect.GroupedRecords and table._id is not None and (
				not isinstance(table._id, (str, int, float)) or (isinstance(table._id, float) and not isfinite(table._id))
			):
				ex = JSONTableError("Table has an ID JSON can't encode.")
				ex.add_note(f"Got ID '{table._id}' of type '{getFullyQualifiedName(table._id)}'.")
				ex.add_note("An ID is written as a text, a number or a boolean.")
				raise ex

			for rowIndex, row in enumerate(table.IterateRows()):
				if self._dialect is JSONDialect.Records and row._parent._kind is not GroupKind.Body:
					continue

				for columnIndex, cell in enumerate(row._cells):
					try:
						json_dumps(cell._value, allow_nan=False)
					except (TypeError, ValueError) as cause:
						ex = JSONTableError(f"Cell in row {rowIndex}, column {columnIndex} has a value JSON can't encode.")
						ex.add_note(f"Got value '{cell._value}' of type '{getFullyQualifiedName(cell._value)}'.")
						raise ex from cause
		else:
			for location, element, elementID in iterateElements():
				if elementID is not None and (
					not isinstance(elementID, (str, int, float)) or (isinstance(elementID, float) and not isfinite(elementID))
				):
					ex = JSONTableError(f"{location} has an ID JSON can't encode.")
					ex.add_note(f"Got ID '{elementID}' of type '{getFullyQualifiedName(elementID)}'.")
					ex.add_note("An ID is written as a text, a number or a boolean.")
					raise ex

				try:
					json_dumps(element._value, allow_nan=False)
				except (TypeError, ValueError) as cause:
					ex = JSONTableError(f"{location} has a value JSON can't encode.")
					ex.add_note(f"Got value '{element._value}' of type '{getFullyQualifiedName(element._value)}'.")
					raise ex from cause

				for key, value in element._dict.items():
					if not isinstance(key, str):
						ex = JSONTableError(f"{location} has a key-value-pair, whose key is not of type 'str'.")
						ex.add_note(f"Got key '{key}' of type '{getFullyQualifiedName(key)}'.")
						raise ex

					try:
						json_dumps(value, allow_nan=False)
					except (TypeError, ValueError) as cause:
						ex = JSONTableError(f"{location} has a key-value-pair '{key}', whose value JSON can't encode.")
						ex.add_note(f"Got value '{value}' of type '{getFullyQualifiedName(value)}'.")
						raise ex from cause

		self._document =     None
		self._columnGroups = []
		self._columns =      []
		self._rowGroups =    []
		self._rows =         []
		self._cells =        []
		self._columnIDs =    []
		table.Visit(self)

		if self._dialect is JSONDialect.GroupedRecords:
			for key in _GROUPED_RECORDS_KEYS.values():
				if len(self._document[key]) == 0:
					del self._document[key]

		return json_dumps(self._document, indent=self._indent, ensure_ascii=False, allow_nan=False)

	def Write(self, table: Table, path: Path) -> None:
		"""
		Write a table as a JSON file, encoded in UTF-8.

		The table is written as a JSON text before the file is opened, so a failing table leaves an existing file intact.
		Missing parent directories are created.

		:param table:           The table to write.
		:param path:            Path of the JSON file.
		:raises ValueError:     If parameter 'table' is None.
		:raises TypeError:      If parameter 'table' is not of type :class:`~pyTooling.Table.Table`.
		:raises ValueError:     If parameter 'path' is None.
		:raises TypeError:      If parameter 'path' is not of type :class:`~pathlib.Path`.
		:raises JSONTableError: If the table can't be written as JSON, see :meth:`Render`.
		:raises JSONTableError: If the parent directories couldn't be created.
		:raises JSONTableError: If the file couldn't be written.
		"""
		if path is None:
			raise ValueError("Parameter 'path' is None.")
		elif not isinstance(path, Path):
			ex = TypeError("Parameter 'path' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(path)}'.")
			raise ex

		content = self.Render(table).encode("utf-8")

		try:
			path.parent.mkdir(parents=True, exist_ok=True)
		except OSError as cause:
			raise JSONTableError(f"Directory '{path.parent}' couldn't be created.") from cause

		try:
			with path.open("wb") as file:
				file.write(content)
		except OSError as cause:
			raise JSONTableError(f"File '{path}' couldn't be written.") from cause

	def _AddValues(self, node: dict[str, Any], element: Base) -> None:
		"""
		Add an element's value and key-value-pairs to its JSON object, if it has them.

		:param node:    The element's JSON object.
		:param element: The element.
		"""
		if element._value is not None:
			node["value"] = element._value

		if len(element._dict) > 0:
			node["keyValuePairs"] = dict(element._dict)

	def _AddAlignment(self, node: dict[str, Any], element: AlignmentMixin) -> None:
		"""
		Add an element's own horizontal and vertical alignment to its JSON object, if it has them.

		:param node:    The element's JSON object.
		:param element: The element.
		"""
		if (horizontalAlignment := element._horizontalAlignment) is not None:
			node["horizontalAlignment"] = horizontalAlignment.name

		if (verticalAlignment := element._verticalAlignment) is not None:
			node["verticalAlignment"] = verticalAlignment.name

	def VisitTable(self, table: Table) -> None:
		"""
		Start the document with the table's format version, ID, title, value, alignment and key-value-pairs, or start the
		records or the grouped records.

		:param table: The table.
		"""
		if self._dialect is JSONDialect.Records:
			self._document =  []
			self._columnIDs = [column._id for column in table.IterateColumns()]
			return

		self._document = node = {"format": SCHEMA_VERSION_LATEST.value}
		if table._id is not None:
			node["id"] = table._id

		if table._title is not None:
			node["title"] = table._title

		if self._dialect is JSONDialect.GroupedRecords:
			node["columns"] = self._columnIDs = [column._id for column in table.IterateColumns()]
			for key in _GROUPED_RECORDS_KEYS.values():
				node[key] = []

			return

		self._AddValues(node, table)
		self._AddAlignment(node, table)
		node["columnGroups"] = self._columnGroups
		node["rowGroups"] =    self._rowGroups

	def VisitColumnGroup(self, columnGroup: ColumnGroup) -> None:
		"""
		Add a column group with its kind, value and key-value-pairs to the document.

		:param columnGroup: The column group.
		"""
		if self._dialect is not JSONDialect.Document:
			return

		node = {"kind": columnGroup._kind.name}
		self._AddValues(node, columnGroup)
		node["columns"] = self._columns = []
		self._columnGroups.append(node)

	def VisitColumn(self, column: Column) -> None:
		"""
		Add a column with its ID, value, alignment and key-value-pairs to the document.

		:param column: The column.
		"""
		if self._dialect is not JSONDialect.Document:
			return

		node = {} if column._id is None else {"id": column._id}
		self._AddValues(node, column)
		self._AddAlignment(node, column)
		self._columns.append(node)

	def VisitRowGroup(self, rowGroup: RowGroup) -> None:
		"""
		Add a row group with its kind, value and key-value-pairs to the document, or select the list of grouped records its
		rows are added to.

		:param rowGroup: The row group.
		"""
		if self._dialect is JSONDialect.GroupedRecords:
			self._rows = self._document[_GROUPED_RECORDS_KEYS[rowGroup._kind]]
			return
		elif self._dialect is JSONDialect.Records:
			return

		node = {"kind": rowGroup._kind.name}
		self._AddValues(node, rowGroup)
		node["rows"] = self._rows = []
		self._rowGroups.append(node)

	def VisitRow(self, row: Row) -> None:
		"""
		Add a row with its ID, value, alignment and key-value-pairs to the document, or start a record.

		:param row: The row.
		"""
		self._cells = []
		if self._dialect is not JSONDialect.Document:
			return

		node = {} if row._id is None else {"id": row._id}
		self._AddValues(node, row)
		self._AddAlignment(node, row)
		node["cells"] = self._cells
		self._rows.append(node)

	def DepartRow(self, row: Row) -> None:
		"""
		End a row, and add a body row's values as a record, or a row's values as a grouped record.

		:param row: The row.
		"""
		if self._dialect is JSONDialect.Records and row._parent._kind is GroupKind.Body:
			self._document.append(dict(zip(self._columnIDs, self._cells)))
		elif self._dialect is JSONDialect.GroupedRecords:
			self._rows.append(dict(zip(self._columnIDs, self._cells)))

	def VisitCell(self, cell: Cell) -> None:
		"""
		Add a cell with its value, span, alignment and key-value-pairs to the row, or its value to the record.

		:param cell: The cell.
		"""
		if self._dialect is not JSONDialect.Document:
			self._cells.append(cell._value)
			return

		node = {}
		self._AddValues(node, cell)
		if cell._columnSpan > 1:
			node["columnSpan"] = cell._columnSpan

		if cell._rowSpan > 1:
			node["rowSpan"] = cell._rowSpan

		self._AddAlignment(node, cell)
		self._cells.append(node)

	def VisitSpannedCell(self, cell: SpannedCell) -> None:
		"""
		Add a position covered by a span to the row as ``null``.

		:param cell: The spanned cell.
		"""
		self._cells.append(None)


@export
class JSONReader(metaclass=ExtendedType, slots=True):
	"""
	A reader of JSON documents and files into tables.

	A **document** is read as :class:`JSONWriter` writes it. It's validated against the JSON Schema of the format version
	it states (:data:`SCHEMA_FILES`), so reading a document needs the package ``jsonschema``. Then the table is built
	as the document describes it.

	**Records** - a JSON array of objects - are read into a table of a body column group and a body row group: one
	column per key, in the order the keys appear first, and one row per record. A record without a key gets a cell
	without a value in that key's column.

	**Grouped records** are read as :class:`JSONWriter` writes them, into a table of the ID and title they state, a body
	column group of a column per column ID, and a header, a body and a footer row group. The body row group is always
	created, the header and footer row groups only if their list has records. Missing ``headers``, ``body`` and
	``footers`` are read as empty lists; a record without a column's key gets a cell without a value in that column.

	A reader is configured once and reads many texts and files.
	"""

	_dialect: JSONDialect  #: Dialect of the JSON texts read.

	def __init__(self, dialect: JSONDialect = JSONDialect.DEFAULT) -> None:
		"""
		Initializes a reader of JSON documents and files.

		:param dialect:     Optional, dialect of the JSON texts read. Default: :attr:`JSONDialect.Document
		                    <pyTooling.Table.JSON.JSONDialect.Document>`.
		:raises ValueError: If parameter 'dialect' is None.
		:raises TypeError:  If parameter 'dialect' is not of type :class:`~pyTooling.Table.JSON.JSONDialect`.
		"""
		super().__init__()

		if dialect is None:
			raise ValueError("Parameter 'dialect' is None.")
		elif not isinstance(dialect, JSONDialect):
			ex = TypeError("Parameter 'dialect' is not of type 'JSONDialect'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(dialect)}'.")
			raise ex

		self._dialect = dialect

	@readonly
	def Dialect(self) -> JSONDialect:
		"""
		Read-only property to access the dialect of the JSON texts read (:attr:`_dialect`).

		:returns: The dialect of the reader.
		"""
		return self._dialect

	def Parse(self, text: str) -> Table:
		"""
		Read a JSON text - a document, records or grouped records - into a new table.

		:param text:                    The JSON text.
		:returns:                       The table.
		:raises ValueError:             If parameter 'text' is None.
		:raises TypeError:              If parameter 'text' is not of type :class:`str`.
		:raises JSONTableError:         If the text isn't valid JSON.
		:raises JSONTableError:         If records aren't an array of objects.
		:raises JSONTableError:         If grouped records aren't an object.
		:raises JSONTableError:         If grouped records state no format version, or an unknown one. |br|
		                                The note lists the known format versions.
		:raises JSONTableError:         If grouped records have an unknown key. |br|
		                                The note lists the known keys.
		:raises JSONTableError:         If grouped records have an ID, which isn't a text, a number or a boolean.
		:raises JSONTableError:         If grouped records have a title, which isn't a text.
		:raises JSONTableError:         If grouped records have no column IDs.
		:raises JSONTableError:         If the column IDs of grouped records aren't an array.
		:raises JSONTableError:         If a column ID of grouped records isn't a text.
		:raises JSONTableError:         If two columns of grouped records have the same ID.
		:raises JSONTableError:         If the records of a row-group kind aren't an array.
		:raises JSONTableError:         If a record of grouped records isn't an object.
		:raises JSONTableError:         If a record of grouped records has a key, which isn't a column ID. |br|
		                                The note lists the column IDs.
		:raises JSONTableError:         If the document isn't an object.
		:raises JSONTableError:         If the document states no format version, or an unknown one. |br|
		                                The note lists the known format versions.
		:raises MissingDependencyError: If package ``jsonschema`` isn't installed. |br|
		                                Install the extra ``pyTooling[table]``.
		:raises JSONTableError:         If the JSON Schema can't be read from the package resources.
		:raises JSONTableError:         If the document isn't valid according to the JSON Schema. |br|
		                                A note per violation names its position in the document.
		:raises JSONTableError:         If a row has not one cell per column.
		:raises JSONTableError:         If two rows or two columns have the same ID.
		:raises JSONTableError:         If a cell's span leaves the table or the row group, or covers another span.
		:raises JSONTableError:         If a position is ``null``, but no span covers it.
		:raises JSONTableError:         If a span covers a position, which isn't ``null``.
		"""
		if text is None:
			raise ValueError("Parameter 'text' is None.")
		elif not isinstance(text, str):
			ex = TypeError("Parameter 'text' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(text)}'.")
			raise ex

		try:
			document = json_loads(text)
		except JSONDecodeError as cause:
			ex = JSONTableError("Text isn't valid JSON.")
			ex.add_note(str(cause))
			raise ex from cause

		if self._dialect is JSONDialect.Records:
			return self._ParseRecords(document)
		elif self._dialect is JSONDialect.GroupedRecords:
			return self._ParseGroupedRecords(document)

		return self._ParseDocument(document)

	def Read(self, path: Path) -> Table:
		"""
		Read a JSON file - a document, records or grouped records, encoded in UTF-8 - into a new table.

		The file is read as a whole, then parsed by :meth:`Parse`.

		:param path:            Path of the JSON file.
		:returns:               The table.
		:raises ValueError:     If parameter 'path' is None.
		:raises TypeError:      If parameter 'path' is not of type :class:`~pathlib.Path`.
		:raises JSONTableError: If the file couldn't be read.
		:raises JSONTableError: If the file isn't encoded in UTF-8.
		:raises JSONTableError: If the file's text can't be read as a table, see :meth:`Parse`.
		"""
		if path is None:
			raise ValueError("Parameter 'path' is None.")
		elif not isinstance(path, Path):
			ex = TypeError("Parameter 'path' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(path)}'.")
			raise ex

		try:
			with path.open("r", encoding="utf-8") as file:
				text = file.read()
		except UnicodeDecodeError as cause:
			ex = JSONTableError(f"File '{path}' isn't encoded in UTF-8.")
			ex.add_note(str(cause))
			raise ex from cause
		except OSError as cause:
			raise JSONTableError(f"File '{path}' couldn't be read.") from cause

		return self.Parse(text)

	def _ParseRecords(self, document: Any) -> Table:
		"""
		Read records - a JSON array of objects - into a new table.

		:param document:        The records, as :func:`json.loads` returns them.
		:returns:               The table.
		:raises JSONTableError: If the records aren't an array of objects.
		"""
		if not isinstance(document, list):
			ex = JSONTableError("Records aren't a JSON array.")
			ex.add_note(f"Got a JSON value of type '{getFullyQualifiedName(document)}'.")
			raise ex

		columnIDs: dict[str, None] = {}
		for index, record in enumerate(document):
			if not isinstance(record, dict):
				ex = JSONTableError(f"Record {index} isn't a JSON object.")
				ex.add_note(f"Got a JSON value of type '{getFullyQualifiedName(record)}'.")
				raise ex

			for key in record:
				columnIDs[key] = None

		return Table(
			columnGroups=(ColumnGroup(GroupKind.Body, [Column(columnID=columnID) for columnID in columnIDs]), ),
			rowGroups=(RowGroup(
				GroupKind.Body,
				[Row([Cell(record.get(columnID, None)) for columnID in columnIDs]) for record in document]
			), )
		)

	def _ParseGroupedRecords(self, document: Any) -> Table:
		"""
		Read grouped records - a JSON object of column IDs and records per row-group kind - into a new table.

		:param document:                The grouped records, as :func:`json.loads` returns them.
		:returns:                       The table.
		:raises JSONTableError:         If grouped records aren't an object.
		:raises JSONTableError:         If grouped records state no format version, or an unknown one. |br|
		                                The note lists the known format versions.
		:raises JSONTableError:         If grouped records have an unknown key. |br|
		                                The note lists the known keys.
		:raises JSONTableError:         If grouped records have an ID, which isn't a text, a number or a boolean.
		:raises JSONTableError:         If grouped records have a title, which isn't a text.
		:raises JSONTableError:         If grouped records have no column IDs.
		:raises JSONTableError:         If the column IDs of grouped records aren't an array.
		:raises JSONTableError:         If a column ID of grouped records isn't a text.
		:raises JSONTableError:         If two columns of grouped records have the same ID.
		:raises JSONTableError:         If the records of a row-group kind aren't an array.
		:raises JSONTableError:         If a record of grouped records isn't an object.
		:raises JSONTableError:         If a record of grouped records has a key, which isn't a column ID. |br|
		                                The note lists the column IDs.
		"""
		if not isinstance(document, dict):
			ex = JSONTableError("Grouped records aren't a JSON object.")
			ex.add_note(f"Got a JSON value of type '{getFullyQualifiedName(document)}'.")
			raise ex

		formatValue = document.get("format", None)
		try:
			formatVersion = FormatVersion.Parse(formatValue)
		except (TypeError, ValueError) as cause:
			ex = JSONTableError(f"Grouped records state the unknown format version '{formatValue}'.")
			ex.add_note(f"Known format versions: {', '.join(FormatVersion)}.")
			raise ex from cause

		if formatVersion is None:
			ex = JSONTableError("Grouped records state no format version.")
			ex.add_note(f"Known format versions: {', '.join(FormatVersion)}.")
			raise ex

		knownKeys = ("format", "id", "title", "columns", *_GROUPED_RECORDS_KEYS.values())
		for key in document:
			if key not in knownKeys:
				ex = JSONTableError(f"Grouped records have the unknown key '{key}'.")
				ex.add_note(f"Known keys: {', '.join(knownKeys)}.")
				raise ex

		if (tableID := document.get("id", None)) is not None and not isinstance(tableID, (str, int, float)):
			ex = JSONTableError("Grouped records have an ID, which isn't a text, a number or a boolean.")
			ex.add_note(f"Got a JSON value of type '{getFullyQualifiedName(tableID)}'.")
			raise ex

		if (title := document.get("title", None)) is not None and not isinstance(title, str):
			ex = JSONTableError("Grouped records have a title, which isn't a text.")
			ex.add_note(f"Got a JSON value of type '{getFullyQualifiedName(title)}'.")
			raise ex

		columnIDs = document.get("columns", None)
		if columnIDs is None:
			raise JSONTableError("Grouped records have no column IDs ('columns').")
		elif not isinstance(columnIDs, list):
			ex = JSONTableError("Column IDs ('columns') of grouped records aren't a JSON array.")
			ex.add_note(f"Got a JSON value of type '{getFullyQualifiedName(columnIDs)}'.")
			raise ex

		for index, columnID in enumerate(columnIDs):
			if not isinstance(columnID, str):
				ex = JSONTableError(f"Column ID {index} of grouped records isn't a text.")
				ex.add_note(f"Got a JSON value of type '{getFullyQualifiedName(columnID)}'.")
				raise ex
			elif columnIDs.index(columnID) != index:
				raise JSONTableError(f"Grouped records have two columns with ID '{columnID}'.")

		rowGroups = []
		for kind, key in _GROUPED_RECORDS_KEYS.items():
			if not isinstance(records := document.get(key, []), list):
				ex = JSONTableError(f"Records '{key}' of grouped records aren't a JSON array.")
				ex.add_note(f"Got a JSON value of type '{getFullyQualifiedName(records)}'.")
				raise ex

			rows = []
			for index, record in enumerate(records):
				if not isinstance(record, dict):
					ex = JSONTableError(f"Record {index} of '{key}' isn't a JSON object.")
					ex.add_note(f"Got a JSON value of type '{getFullyQualifiedName(record)}'.")
					raise ex

				for recordKey in record:
					if recordKey not in columnIDs:
						ex = JSONTableError(f"Record {index} of '{key}' has the key '{recordKey}', which isn't a column ID.")
						ex.add_note(f"Column IDs: {', '.join(columnIDs)}.")
						raise ex

				rows.append(Row([Cell(record.get(columnID, None)) for columnID in columnIDs]))

			if len(rows) > 0 or kind is GroupKind.Body:
				rowGroups.append(RowGroup(kind, rows))

		return Table(
			tableID,
			title,
			(ColumnGroup(GroupKind.Body, [Column(columnID=columnID) for columnID in columnIDs]), ),
			rowGroups
		)

	def _ParseDocument(self, document: Any) -> Table:
		"""
		Validate a document against the JSON Schema of its format version, and read it into a new table.

		:param document:                The document, as :func:`json.loads` returns it.
		:returns:                       The table.
		:raises JSONTableError:         If the document isn't an object.
		:raises JSONTableError:         If the document states no format version, or an unknown one.
		:raises MissingDependencyError: If package ``jsonschema`` isn't installed. |br|
		                                Install the extra ``pyTooling[table]``.
		:raises JSONTableError:         If the JSON Schema can't be read from the package resources.
		:raises JSONTableError:         If the document isn't valid according to the JSON Schema.
		:raises JSONTableError:         If a row has not one cell per column.
		:raises JSONTableError:         If two rows or two columns have the same ID.
		:raises JSONTableError:         If a cell's span leaves the table or the row group, or covers another span.
		:raises JSONTableError:         If a position is ``null``, but no span covers it.
		:raises JSONTableError:         If a span covers a position, which isn't ``null``.
		"""
		if not isinstance(document, dict):
			ex = JSONTableError("Document isn't a JSON object.")
			ex.add_note(f"Got a JSON value of type '{getFullyQualifiedName(document)}'.")
			raise ex

		formatValue = document.get("format", None)
		try:
			formatVersion = FormatVersion.Parse(formatValue)
		except (TypeError, ValueError) as cause:
			ex = JSONTableError(f"Document states the unknown format version '{formatValue}'.")
			ex.add_note(f"Known format versions: {', '.join(FormatVersion)}.")
			raise ex from cause

		if formatVersion is None:
			ex = JSONTableError("Document states no format version.")
			ex.add_note(f"Known format versions: {', '.join(FormatVersion)}.")
			raise ex

		try:
			from jsonschema import Draft202012Validator
		except ImportError as cause:  # pragma: no cover
			raise MissingDependencyError(dependency="jsonschema", extra="table") from cause

		schemaFile = SCHEMA_FILES[formatVersion]
		try:
			schema = json_loads(readResourceFile(Resources, schemaFile))
		except (ToolingException, OSError, JSONDecodeError) as cause:
			raise JSONTableError(f"JSON Schema '{schemaFile}' couldn't be read from the package resources.") from cause

		errors = list(Draft202012Validator(schema).iter_errors(document))
		if len(errors) > 0:
			ex = JSONTableError(f"Document isn't valid according to JSON Schema '{schemaFile}'.")
			for error in errors:
				ex.add_note(f"document/{'/'.join(str(part) for part in error.absolute_path)}: {error.message}")
			raise ex

		columnGroups = []
		for groupNode in document.get("columnGroups", []):
			columns = []
			for columnNode in groupNode.get("columns", []):
				columns.append(Column(
					columnID=columnNode.get("id", None),
					value=columnNode.get("value", None),
					horizontalAlignment=self._ParseHorizontalAlignment(columnNode),
					verticalAlignment=self._ParseVerticalAlignment(columnNode),
					keyValuePairs=columnNode.get("keyValuePairs", None)
				))

			columnGroups.append(ColumnGroup(
				GroupKind[groupNode["kind"]],
				columns,
				groupNode.get("value", None),
				groupNode.get("keyValuePairs", None)
			))

		columnCount = sum(len(columnGroup._columns) for columnGroup in columnGroups)
		rowGroups =   []
		anchors =     []
		nulls =       set()
		rowIndex =    0
		for groupNode in document.get("rowGroups", []):
			rows = []
			for rowNode in groupNode.get("rows", []):
				cellNodes = rowNode.get("cells", [])
				if len(cellNodes) != columnCount:
					ex = JSONTableError(f"Row {rowIndex} has {len(cellNodes)} cells, but the table has {columnCount} columns.")
					ex.add_note("A position covered by a span is 'null'.")
					raise ex

				cells = []
				for columnIndex, cellNode in enumerate(cellNodes):
					if cellNode is None:
						cells.append(Cell())
						nulls.add((rowIndex, columnIndex))
						continue

					cell = Cell(
						cellNode.get("value", None),
						self._ParseHorizontalAlignment(cellNode),
						self._ParseVerticalAlignment(cellNode),
						cellNode.get("keyValuePairs", None)
					)
					columnSpan = cellNode.get("columnSpan", 1)
					rowSpan =    cellNode.get("rowSpan", 1)
					if columnSpan > 1 or rowSpan > 1:
						anchors.append((cell, rowIndex, columnIndex, columnSpan, rowSpan))

					cells.append(cell)

				rows.append(Row(
					cells,
					rowNode.get("id", None),
					rowNode.get("value", None),
					self._ParseHorizontalAlignment(rowNode),
					self._ParseVerticalAlignment(rowNode),
					rowNode.get("keyValuePairs", None)
				))
				rowIndex += 1

			rowGroups.append(RowGroup(
				GroupKind[groupNode["kind"]],
				rows,
				groupNode.get("value", None),
				groupNode.get("keyValuePairs", None)
			))

		try:
			table = Table(
				document.get("id", None),
				document.get("title", None),
				columnGroups,
				rowGroups,
				document.get("value", None),
				self._ParseHorizontalAlignment(document),
				self._ParseVerticalAlignment(document),
				document.get("keyValuePairs", None)
			)
		except DuplicateRowError as cause:
			raise JSONTableError(f"Document has two rows with ID '{cause.RowID}'.") from cause
		except DuplicateColumnError as cause:
			raise JSONTableError(f"Document has two columns with ID '{cause.ColumnID}'.") from cause

		spanned = set()
		for cell, rowIndex, columnIndex, columnSpan, rowSpan in anchors:
			try:
				cell.SetSpan(columnSpan, rowSpan)
			except SpanError as cause:
				ex = JSONTableError(f"Span of the cell in row {rowIndex}, column {columnIndex} doesn't fit the table.")
				ex.add_note(f"Got a span of {columnSpan} columns and {rowSpan} rows.")
				ex.add_note(str(cause))
				raise ex from cause

			for spannedRow in range(rowIndex, rowIndex + rowSpan):
				for spannedColumn in range(columnIndex, columnIndex + columnSpan):
					spanned.add((spannedRow, spannedColumn))

			spanned.remove((rowIndex, columnIndex))

		if len(unspanned := nulls - spanned) > 0:
			rowIndex, columnIndex = min(unspanned)
			raise JSONTableError(f"Cell in row {rowIndex}, column {columnIndex} is 'null', but no span covers it.")

		if len(covered := spanned - nulls) > 0:
			rowIndex, columnIndex = min(covered)
			raise JSONTableError(f"Span covers the cell in row {rowIndex}, column {columnIndex}, which isn't 'null'.")

		return table

	@staticmethod
	def _ParseHorizontalAlignment(node: dict[str, Any]) -> Nullable[HorizontalAlignment]:
		"""
		Return the horizontal alignment a JSON object states.

		:param node: The JSON object of a table, a column, a row or a cell.
		:returns:    The horizontal alignment, or ``None``, if the object states none.
		"""
		if (name := node.get("horizontalAlignment", None)) is None:
			return None

		return HorizontalAlignment[name]

	@staticmethod
	def _ParseVerticalAlignment(node: dict[str, Any]) -> Nullable[VerticalAlignment]:
		"""
		Return the vertical alignment a JSON object states.

		:param node: The JSON object of a table, a column, a row or a cell.
		:returns:    The vertical alignment, or ``None``, if the object states none.
		"""
		if (name := node.get("verticalAlignment", None)) is None:
			return None

		return VerticalAlignment[name]
