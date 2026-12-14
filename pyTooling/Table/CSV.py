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
Writing a :class:`~pyTooling.Table.Table` as comma-separated values (CSV).

A :class:`CSVWriter` writes a table as CSV, following a :class:`Dialect`: the delimiter, the quoting and the line
terminator. :meth:`Table.ToCSV() <pyTooling.Table.Table.ToCSV>` is a shortcut for it.

.. hint::

   See :ref:`high-level help <STRUCT/Table/CSV>` for explanations and usage examples.

.. seealso::

   :mod:`csv`
      |rarr| The standard library's module reading and writing the records of a CSV text.
   :mod:`pyTooling.Table.Markdown`
      |rarr| A renderer writing a table as a Markdown table.
"""
from csv                   import Error as csv_Error, QUOTE_ALL, QUOTE_MINIMAL, QUOTE_NONE, QUOTE_NONNUMERIC, \
                                  writer as csv_writer
from enum                  import Enum
from io                    import StringIO
from pathlib               import Path
from typing                import Any, Optional as Nullable, Self

from pyTooling.Common      import getFullyQualifiedName
from pyTooling.Decorators  import export, readonly
from pyTooling.MetaClasses import ExtendedType
from pyTooling.Table       import GroupKind, TableError, Cell, Row, Table, Visitor


@export
class CSVTableError(TableError):
	"""
	The exception is raised when a table can't be written as CSV.

	For example, a table with a cell spanning several columns can't be written as CSV.
	"""


@export
class Quoting(Enum):
	"""
	Fields a :class:`CSVWriter` encloses in quote characters.

	The members mirror the standard library's constants ``csv.QUOTE_*``.
	"""

	Minimal =    QUOTE_MINIMAL     #: Quote fields with a delimiter, a quote character or a line break.
	All =        QUOTE_ALL         #: Quote all fields.
	NonNumeric = QUOTE_NONNUMERIC  #: Quote all fields, which aren't numbers. Reading converts unquoted fields to float.
	Never =      QUOTE_NONE        #: Quote no field. The escape character precedes a delimiter or a quote character.


_Quoting = Quoting
"""Alias of :class:`Quoting` for annotations in a class with a property named ``Quoting``."""


@export
class Unchanged:
	"""
	Sentinel for a parameter of :meth:`Dialect.With`, which isn't given: the derived dialect keeps the setting.

	It's the default of every parameter of :meth:`Dialect.With`, so ``None`` can be given to remove a quote character
	or an escape character.
	"""


@export
class Dialect(metaclass=ExtendedType, slots=True):
	"""
	The syntax of a CSV text: the delimiter between fields, the quoting, the escaping and the line terminator.

	A dialect is immutable. :meth:`Excel`, :meth:`ExcelTab` and :meth:`Unix` return the standard library's dialects
	``excel``, ``excel-tab`` and ``unix``; :meth:`With` derives a dialect with other settings, e.g. a semicolon as
	delimiter: :pycode:`Dialect.Excel().With(delimiter=";")`.

	.. admonition:: csv parameterization

	   :func:`csv.writer` is called with these named parameters:

	   * ``delimiter=Delimiter``
	   * ``quotechar=QuoteCharacter``
	   * ``escapechar=EscapeCharacter``
	   * ``doublequote=DoubleQuote``
	   * ``skipinitialspace=SkipInitialSpace``
	   * ``lineterminator=LineTerminator``
	   * ``quoting=Quoting.value``
	"""

	_delimiter:        str             #: Character separating the fields of a line.
	_quoteCharacter:   Nullable[str]   #: Character enclosing a quoted field, or ``None``.
	_escapeCharacter:  Nullable[str]   #: Character preceding a character to take literally, or ``None``.
	_doubleQuote:      bool            #: A quote character in a quoted field is doubled.
	_skipInitialSpace: bool            #: Reading skips the blanks following a delimiter.
	_lineTerminator:   str             #: Characters ending a written line.
	_quoting:          _Quoting        #: Fields enclosed in quote characters.
	_formatParameters: dict[str, Any]  #: The settings as named parameters of :func:`csv.writer`.

	def __init__(
		self,
		delimiter:        str           = ",",
		quoteCharacter:   Nullable[str] = "\"",
		escapeCharacter:  Nullable[str] = None,
		doubleQuote:      bool          = True,
		skipInitialSpace: bool          = False,
		lineTerminator:   str           = "\r\n",
		quoting:          _Quoting      = Quoting.Minimal
	) -> None:
		"""
		Initializes a dialect of CSV texts.

		The defaults are the settings of :meth:`Excel`.

		:param delimiter:        Optional, character separating the fields of a line. Default: ``,``.
		:param quoteCharacter:   Optional, character enclosing a quoted field, or ``None``. Default: ``"``.
		:param escapeCharacter:  Optional, character preceding a character to take literally, or ``None``. Default:
		                         ``None``.
		:param doubleQuote:      Optional, a quote character in a quoted field is doubled. Default: ``True``.
		:param skipInitialSpace: Optional, reading skips the blanks following a delimiter. Default: ``False``.
		:param lineTerminator:   Optional, characters ending a written line. Default: ``\\r\\n``.
		:param quoting:          Optional, fields enclosed in quote characters. Default: :attr:`Quoting.Minimal`.
		:raises ValueError:      If parameter 'delimiter' is None.
		:raises TypeError:       If parameter 'delimiter' is not of type :class:`str`.
		:raises ValueError:      If parameter 'delimiter' isn't one character.
		:raises ValueError:      If parameter 'delimiter' is a line break.
		:raises TypeError:       If parameter 'quoteCharacter' is not of type :class:`str`.
		:raises ValueError:      If parameter 'quoteCharacter' isn't one character.
		:raises ValueError:      If parameter 'quoteCharacter' is a line break.
		:raises ValueError:      If parameter 'quoteCharacter' is the delimiter.
		:raises TypeError:       If parameter 'escapeCharacter' is not of type :class:`str`.
		:raises ValueError:      If parameter 'escapeCharacter' isn't one character.
		:raises ValueError:      If parameter 'escapeCharacter' is a line break.
		:raises ValueError:      If parameter 'escapeCharacter' is the delimiter.
		:raises ValueError:      If parameter 'escapeCharacter' is the quote character.
		:raises ValueError:      If parameter 'doubleQuote' is None.
		:raises TypeError:       If parameter 'doubleQuote' is not of type :class:`bool`.
		:raises ValueError:      If parameter 'skipInitialSpace' is None.
		:raises TypeError:       If parameter 'skipInitialSpace' is not of type :class:`bool`.
		:raises ValueError:      If parameter 'lineTerminator' is None.
		:raises TypeError:       If parameter 'lineTerminator' is not of type :class:`str`.
		:raises ValueError:      If parameter 'lineTerminator' is empty.
		:raises ValueError:      If parameter 'quoting' is None.
		:raises TypeError:       If parameter 'quoting' is not of type :class:`Quoting`.
		:raises ValueError:      If parameter 'quoting' isn't :attr:`Quoting.Never`, while parameter 'quoteCharacter'
		                         is None.
		"""
		super().__init__()

		if delimiter is None:
			raise ValueError("Parameter 'delimiter' is None.")
		elif not isinstance(delimiter, str):
			ex = TypeError("Parameter 'delimiter' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(delimiter)}'.")
			raise ex
		elif len(delimiter) != 1:
			ex = ValueError("Parameter 'delimiter' isn't one character.")
			ex.add_note(f"Got value '{delimiter}'.")
			raise ex
		elif delimiter in "\r\n":
			raise ValueError("Parameter 'delimiter' is a line break.")

		for name, character in (
			("quoteCharacter",  quoteCharacter),
			("escapeCharacter", escapeCharacter)
		):
			if character is not None:
				if not isinstance(character, str):
					ex = TypeError(f"Parameter '{name}' is not of type 'str'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(character)}'.")
					raise ex
				elif len(character) != 1:
					ex = ValueError(f"Parameter '{name}' isn't one character.")
					ex.add_note(f"Got value '{character}'.")
					raise ex
				elif character in "\r\n":
					raise ValueError(f"Parameter '{name}' is a line break.")
				elif character == delimiter:
					ex = ValueError(f"Parameter '{name}' is the delimiter.")
					ex.add_note(f"Got value '{character}'.")
					raise ex

		if escapeCharacter is not None and escapeCharacter == quoteCharacter:
			ex = ValueError("Parameter 'escapeCharacter' is the quote character.")
			ex.add_note(f"Got value '{escapeCharacter}'.")
			raise ex

		for name, flag in (
			("doubleQuote",      doubleQuote),
			("skipInitialSpace", skipInitialSpace)
		):
			if flag is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(flag, bool):
				ex = TypeError(f"Parameter '{name}' is not of type 'bool'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(flag)}'.")
				raise ex

		if lineTerminator is None:
			raise ValueError("Parameter 'lineTerminator' is None.")
		elif not isinstance(lineTerminator, str):
			ex = TypeError("Parameter 'lineTerminator' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(lineTerminator)}'.")
			raise ex
		elif lineTerminator == "":
			raise ValueError("Parameter 'lineTerminator' is empty.")

		if quoting is None:
			raise ValueError("Parameter 'quoting' is None.")
		elif not isinstance(quoting, Quoting):
			ex = TypeError("Parameter 'quoting' is not of type 'Quoting'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(quoting)}'.")
			raise ex
		elif quoting is not Quoting.Never and quoteCharacter is None:
			ex = ValueError("Parameter 'quoting' isn't 'Quoting.Never', but parameter 'quoteCharacter' is None.")
			ex.add_note(f"Got value '{quoting}'.")
			ex.add_note("Give a quote character, or quote no field: 'Quoting.Never'.")
			raise ex

		self._delimiter =        delimiter
		self._quoteCharacter =   quoteCharacter
		self._escapeCharacter =  escapeCharacter
		self._doubleQuote =      doubleQuote
		self._skipInitialSpace = skipInitialSpace
		self._lineTerminator =   lineTerminator
		self._quoting =          quoting
		self._formatParameters = {
			"delimiter":        delimiter,
			"quotechar":        quoteCharacter,
			"escapechar":       escapeCharacter,
			"doublequote":      doubleQuote,
			"skipinitialspace": skipInitialSpace,
			"lineterminator":   lineTerminator,
			"quoting":          quoting.value
		}

	@classmethod
	def Excel(cls) -> Self:
		"""
		Return the dialect of a CSV file written by Microsoft Excel: the standard library's dialect ``excel``.

		Fields are separated by ``,`` and quoted by ``"``, if needed; a quote character in a field is doubled. Lines end
		with ``\\r\\n``.

		:returns: The dialect.
		"""
		return cls(",", "\"", None, True, False, "\r\n", Quoting.Minimal)

	@classmethod
	def ExcelTab(cls) -> Self:
		"""
		Return the dialect of a tab-separated file written by Microsoft Excel: the standard library's dialect
		``excel-tab``.

		Fields are separated by a tab and quoted by ``"``, if needed; a quote character in a field is doubled. Lines end
		with ``\\r\\n``.

		:returns: The dialect.
		"""
		return cls("\t", "\"", None, True, False, "\r\n", Quoting.Minimal)

	@classmethod
	def Unix(cls) -> Self:
		"""
		Return the dialect of a CSV file written on Unix: the standard library's dialect ``unix``.

		Fields are separated by ``,``, every field is quoted by ``"``; a quote character in a field is doubled. Lines end
		with ``\\n``.

		:returns: The dialect.
		"""
		return cls(",", "\"", None, True, False, "\n", Quoting.All)

	def With(
		self,
		delimiter:        str | type[Unchanged]           = Unchanged,
		quoteCharacter:   Nullable[str] | type[Unchanged] = Unchanged,
		escapeCharacter:  Nullable[str] | type[Unchanged] = Unchanged,
		doubleQuote:      bool | type[Unchanged]          = Unchanged,
		skipInitialSpace: bool | type[Unchanged]          = Unchanged,
		lineTerminator:   str | type[Unchanged]           = Unchanged,
		quoting:          _Quoting | type[Unchanged]      = Unchanged
	) -> Self:
		"""
		Derive a dialect: this dialect's settings, some of them changed.

		A parameter, which isn't given (:class:`Unchanged`), takes this dialect's setting. ``None`` removes the quote
		character or the escape character.

		:param delimiter:        Optional, character separating the fields of a line. Default: :class:`Unchanged`.
		:param quoteCharacter:   Optional, character enclosing a quoted field, or ``None`` for none. Default:
		                         :class:`Unchanged`.
		:param escapeCharacter:  Optional, character preceding a character to take literally, or ``None`` for none.
		                         Default: :class:`Unchanged`.
		:param doubleQuote:      Optional, a quote character in a quoted field is doubled. Default: :class:`Unchanged`.
		:param skipInitialSpace: Optional, reading skips the blanks following a delimiter. Default: :class:`Unchanged`.
		:param lineTerminator:   Optional, characters ending a written line. Default: :class:`Unchanged`.
		:param quoting:          Optional, fields enclosed in quote characters. Default: :class:`Unchanged`.
		:returns:                The derived dialect.
		:raises ValueError:      If parameter 'delimiter' is None.
		:raises TypeError:       If parameter 'delimiter' is not of type :class:`str`.
		:raises ValueError:      If parameter 'delimiter' isn't one character.
		:raises ValueError:      If parameter 'delimiter' is a line break.
		:raises TypeError:       If parameter 'quoteCharacter' is not of type :class:`str`.
		:raises ValueError:      If parameter 'quoteCharacter' isn't one character.
		:raises ValueError:      If parameter 'quoteCharacter' is a line break.
		:raises TypeError:       If parameter 'escapeCharacter' is not of type :class:`str`.
		:raises ValueError:      If parameter 'escapeCharacter' isn't one character.
		:raises ValueError:      If parameter 'escapeCharacter' is a line break.
		:raises ValueError:      If parameter 'doubleQuote' is None.
		:raises TypeError:       If parameter 'doubleQuote' is not of type :class:`bool`.
		:raises ValueError:      If parameter 'skipInitialSpace' is None.
		:raises TypeError:       If parameter 'skipInitialSpace' is not of type :class:`bool`.
		:raises ValueError:      If parameter 'lineTerminator' is None.
		:raises TypeError:       If parameter 'lineTerminator' is not of type :class:`str`.
		:raises ValueError:      If parameter 'lineTerminator' is empty.
		:raises ValueError:      If parameter 'quoting' is None.
		:raises TypeError:       If parameter 'quoting' is not of type :class:`Quoting`.
		:raises ValueError:      If the derived dialect's quote character is its delimiter.
		:raises ValueError:      If the derived dialect's escape character is its delimiter.
		:raises ValueError:      If the derived dialect's escape character is its quote character.
		:raises ValueError:      If the derived dialect quotes fields, but has no quote character.
		"""
		return self.__class__(
			self._delimiter if delimiter is Unchanged else delimiter,
			self._quoteCharacter if quoteCharacter is Unchanged else quoteCharacter,
			self._escapeCharacter if escapeCharacter is Unchanged else escapeCharacter,
			self._doubleQuote if doubleQuote is Unchanged else doubleQuote,
			self._skipInitialSpace if skipInitialSpace is Unchanged else skipInitialSpace,
			self._lineTerminator if lineTerminator is Unchanged else lineTerminator,
			self._quoting if quoting is Unchanged else quoting
		)

	@readonly
	def Delimiter(self) -> str:
		"""
		Read-only property to access the character separating the fields of a line (:attr:`_delimiter`).

		:returns: The delimiter.
		"""
		return self._delimiter

	@readonly
	def QuoteCharacter(self) -> Nullable[str]:
		"""
		Read-only property to access the character enclosing a quoted field (:attr:`_quoteCharacter`).

		:returns: The quote character, or ``None``.
		"""
		return self._quoteCharacter

	@readonly
	def EscapeCharacter(self) -> Nullable[str]:
		"""
		Read-only property to access the character preceding a character to take literally (:attr:`_escapeCharacter`).

		:returns: The escape character, or ``None``.
		"""
		return self._escapeCharacter

	@readonly
	def DoubleQuote(self) -> bool:
		"""
		Read-only property to access whether a quote character in a quoted field is doubled (:attr:`_doubleQuote`).

		:returns: ``True``, if a quote character in a quoted field is doubled; else the escape character precedes it.
		"""
		return self._doubleQuote

	@readonly
	def SkipInitialSpace(self) -> bool:
		"""
		Read-only property to access whether reading skips the blanks following a delimiter (:attr:`_skipInitialSpace`).

		:returns: ``True``, if reading skips the blanks following a delimiter.
		"""
		return self._skipInitialSpace

	@readonly
	def LineTerminator(self) -> str:
		"""
		Read-only property to access the characters ending a written line (:attr:`_lineTerminator`).

		Reading recognizes ``\\r\\n``, ``\\n`` and ``\\r`` as line ends, whatever the line terminator is.

		:returns: The line terminator.
		"""
		return self._lineTerminator

	@readonly
	def Quoting(self) -> _Quoting:
		"""
		Read-only property to access the fields enclosed in quote characters (:attr:`_quoting`).

		:returns: The quoting.
		"""
		return self._quoting


_Dialect = Dialect
"""Alias of :class:`Dialect` for annotations in a class with a property named ``Dialect``."""


@export
class CSVWriter(Visitor):
	"""
	A writer of tables as CSV texts and files: each row becomes a line, each cell a field.

	The rows of the header row groups are written first, then the rows of the body row groups, then the rows of the
	footer row groups, each kind in the order of the table. A cell's value is written as the :mod:`csv` module writes it:
	:pycode:`str(value)`, an empty field for a cell without a value. A CSV text has no spans, so a table with a cell
	spanning several columns or rows can't be written (:meth:`IsValid`). A writer is configured once and writes many
	tables.

	.. attention::

	   A CSV text has no title, no column groups, no IDs, no alignment and no key-value-pairs: they aren't written.
	"""

	_dialect:    _Dialect         #: The syntax of the CSV texts.
	_headerRows: list[list[Any]]  #: Values of the header rows visited by :meth:`Render`.
	_bodyRows:   list[list[Any]]  #: Values of the body rows visited by :meth:`Render`.
	_footerRows: list[list[Any]]  #: Values of the footer rows visited by :meth:`Render`.
	_values:     list[Any]        #: Values of the row being visited.

	def __init__(self, dialect: _Dialect = Dialect.Excel()) -> None:
		"""
		Initializes a writer of CSV texts and files.

		:param dialect:     Optional, the syntax of the CSV texts. Default: :meth:`Dialect.Excel`.
		:raises ValueError: If parameter 'dialect' is None.
		:raises TypeError:  If parameter 'dialect' is not of type :class:`Dialect`.
		"""
		super().__init__()

		if dialect is None:
			raise ValueError("Parameter 'dialect' is None.")
		elif not isinstance(dialect, Dialect):
			ex = TypeError("Parameter 'dialect' is not of type 'Dialect'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(dialect)}'.")
			raise ex

		self._dialect =    dialect
		self._headerRows = []
		self._bodyRows =   []
		self._footerRows = []
		self._values =     []

	@readonly
	def Dialect(self) -> _Dialect:
		"""
		Read-only property to access the syntax of the CSV texts (:attr:`_dialect`).

		:returns: The dialect.
		"""
		return self._dialect

	def IsValid(self, table: Table) -> bool:
		"""
		Check if a table can be written as CSV: no cell spans several columns or rows.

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

		for row in table.IterateRows():
			for cell in row._cells:
				if cell._columnSpan > 1 or cell._rowSpan > 1:
					return False

		return True

	def Render(self, table: Table) -> str:
		"""
		Write a table as a CSV text.

		A table without columns is written as an empty text.

		:param table:          The table to write.
		:returns:              The CSV text.
		:raises ValueError:    If parameter 'table' is None.
		:raises TypeError:     If parameter 'table' is not of type :class:`~pyTooling.Table.Table`.
		:raises CSVTableError: If a cell of the table spans several columns or rows. |br|
		                       Set the cell's :attr:`~pyTooling.Table.Cell.ColumnSpan` and
		                       :attr:`~pyTooling.Table.Cell.RowSpan` to ``1``.
		:raises CSVTableError: If a value can't be written in the writer's dialect. |br|
		                       Quote the fields, or give the dialect an escape character.
		"""
		if not self.IsValid(table):
			for rowIndex, row in enumerate(table.IterateRows()):
				for columnIndex, cell in enumerate(row._cells):
					if cell._columnSpan > 1 or cell._rowSpan > 1:
						ex = CSVTableError("Table has a cell spanning several columns or rows.")
						ex.add_note(
							f"Got the cell in row {rowIndex}, column {columnIndex} spanning {cell._columnSpan} columns and "
							f"{cell._rowSpan} rows."
						)
						ex.add_note("A CSV text has no spans: set the cell's 'ColumnSpan' and 'RowSpan' to 1.")
						raise ex

		self._headerRows = []
		self._bodyRows =   []
		self._footerRows = []
		self._values =     []
		if table.ColumnCount == 0:
			return ""

		table.Visit(self)

		stream =    StringIO(newline="")
		csvWriter = csv_writer(stream, **self._dialect._formatParameters)
		try:
			csvWriter.writerows(self._headerRows)
			csvWriter.writerows(self._bodyRows)
			csvWriter.writerows(self._footerRows)
		except csv_Error as cause:
			ex = CSVTableError("Table can't be written in the writer's dialect.")
			ex.add_note(f"The csv module reports: {cause}")
			ex.add_note("Quote the fields, or give the dialect an escape character.")
			raise ex from cause

		return stream.getvalue()

	def Write(self, table: Table, path: Path, encoding: str = "utf-8") -> None:
		"""
		Write a table as a CSV file.

		The table is written as a CSV text before the file is opened, so a failing table leaves an existing file intact.
		Missing parent directories are created.

		:param table:          The table to write.
		:param path:           Path of the CSV file.
		:param encoding:       Optional, encoding of the file. Default: ``utf-8``.
		:raises ValueError:    If parameter 'table' is None.
		:raises TypeError:     If parameter 'table' is not of type :class:`~pyTooling.Table.Table`.
		:raises ValueError:    If parameter 'path' is None.
		:raises TypeError:     If parameter 'path' is not of type :class:`~pathlib.Path`.
		:raises ValueError:    If parameter 'encoding' is None.
		:raises TypeError:     If parameter 'encoding' is not of type :class:`str`.
		:raises ValueError:    If parameter 'encoding' names no known encoding.
		:raises CSVTableError: If the table can't be written as CSV, see :meth:`Render`.
		:raises CSVTableError: If the CSV text can't be encoded in parameter 'encoding'.
		:raises CSVTableError: If the parent directories couldn't be created.
		:raises CSVTableError: If the file couldn't be written.
		"""
		if path is None:
			raise ValueError("Parameter 'path' is None.")
		elif not isinstance(path, Path):
			ex = TypeError("Parameter 'path' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(path)}'.")
			raise ex

		if encoding is None:
			raise ValueError("Parameter 'encoding' is None.")
		elif not isinstance(encoding, str):
			ex = TypeError("Parameter 'encoding' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(encoding)}'.")
			raise ex

		text = self.Render(table)
		try:
			content = text.encode(encoding)
		except LookupError as cause:
			ex = ValueError("Parameter 'encoding' names no known encoding.")
			ex.add_note(f"Got value '{encoding}'.")
			raise ex from cause
		except UnicodeEncodeError as cause:
			ex = CSVTableError(f"Table can't be encoded in '{encoding}'.")
			ex.add_note(str(cause))
			raise ex from cause

		try:
			path.parent.mkdir(parents=True, exist_ok=True)
		except OSError as cause:
			raise CSVTableError(f"Directory '{path.parent}' couldn't be created.") from cause

		try:
			with path.open("wb") as file:
				file.write(content)
		except OSError as cause:
			raise CSVTableError(f"File '{path}' couldn't be written.") from cause

	def VisitRow(self, row: Row) -> None:
		"""
		Start a row.

		:param row: The row.
		"""
		self._values = []

	def DepartRow(self, row: Row) -> None:
		"""
		End a row, and add its values to the rows of its row group's kind.

		:param row: The row.
		"""
		kind = row._parent._kind
		if kind is GroupKind.Header:
			self._headerRows.append(self._values)
		elif kind is GroupKind.Body:
			self._bodyRows.append(self._values)
		else:
			self._footerRows.append(self._values)

	def VisitCell(self, cell: Cell) -> None:
		"""
		Add a cell's value to the values of the row.

		:param cell: The cell.
		"""
		self._values.append(cell._value)
