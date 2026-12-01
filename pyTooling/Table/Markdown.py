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
A renderer writing a :class:`~pyTooling.Table.Table` as a pipe table of GitHub Flavored Markdown.

.. hint::

   See :ref:`high-level help <STRUCT/Table/Rendering>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Table.ReST`
      |rarr| A renderer writing a table as a reStructuredText grid table.
"""
from typing               import ClassVar, Optional as Nullable

from pyTooling.Common     import getFullyQualifiedName
from pyTooling.Decorators import export
from pyTooling.Table      import GroupKind, HorizontalAlignment, TableError, Cell, SpannedCell, Row, Table, Visitor


@export
class MarkdownTableError(TableError):
	"""
	The exception is raised when a table can't be written as a pipe table, because it has no header row of its own.

	:meth:`Table.MoveFirstRowToHeader() <pyTooling.Table.Table.MoveFirstRowToHeader>` makes the first row a header row.
	"""


@export
class MarkdownRenderer(Visitor):
	"""
	A renderer writing a table as a pipe table of GitHub Flavored Markdown.

	A pipe table has one header row: the table's first row. The first row group holding rows must be a header row group
	of one row (:meth:`IsValid`), else rendering raises a :exc:`MarkdownTableError`.
	:meth:`Table.MoveFirstRowToHeader() <pyTooling.Table.Table.MoveFirstRowToHeader>` makes the first row such a header
	row. A pipe table has no spans, no column groups and no title, so:

	* Further header rows and the footer rows are written as body rows.
	* A cell spanning several columns or rows is written at its own position; the positions its span covers are empty.
	* Column groups and the table's title aren't written.

	A cell's text is :pycode:`str(value)`, or empty for a cell without a value; a ``|`` is escaped as ``\\|``. A column is
	as wide as its longest cell (:attr:`~pyTooling.Table.Column.MaxLength`), at least 3 characters.

	The delimiter row states each column's horizontal alignment
	(:attr:`~pyTooling.Table.AlignmentMixin.HorizontalAlignment`): ``:---`` left, ``:---:`` center, ``---:`` right,
	``---`` without an alignment. A cell's text is padded by the cell's horizontal alignment
	(:attr:`~pyTooling.Table.AlignmentMixin.HorizontalAlignment`), left without an alignment. A pipe table has no vertical
	alignment.

	.. seealso::

	   `GitHub Flavored Markdown: Tables <https://github.github.com/gfm/#tables-extension->`__
	      |rarr| The specification of pipe tables.
	"""

	_FORMATS: ClassVar[dict[Nullable[HorizontalAlignment], str]] = {
		None:                       "<",
		HorizontalAlignment.Left:   "<",
		HorizontalAlignment.Center: "^",
		HorizontalAlignment.Right:  ">"
	}  #: Format specification padding a cell's text, by horizontal alignment.

	_buffer:        list[str]  #: Fragments of the Markdown text written by :meth:`Render`.
	_widths:        list[int]  #: Width of each column, without the spaces around the text.
	_delimiterRow:  str        #: The delimiter row below the header row.
	_columnIndex:   int        #: Index of the next column of the row being written.
	_headerPending: bool       #: The delimiter row follows the row being written.

	def __init__(self) -> None:
		"""
		Initializes a Markdown renderer.
		"""
		super().__init__()

		self._buffer =        []
		self._widths =        []
		self._delimiterRow =  ""
		self._columnIndex =   0
		self._headerPending = False

	def IsValid(self, table: Table) -> bool:
		"""
		Check if a table can be written as a pipe table: the first row group holding rows is a header row group of one row.

		A table without columns is valid: it's written as an empty text.

		:param table:       The table to check.
		:returns:           ``True``, if the table can be rendered.
		:raises ValueError: If parameter 'table' is None.
		:raises TypeError:  If parameter 'table' is not of type :class:`~pyTooling.Table.Table`.
		"""
		if table is None:
			raise ValueError("Parameter 'table' is None.")
		elif not isinstance(table, Table):
			ex = TypeError("Parameter 'table' is not of type 'Table'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(table)}'.")
			raise ex

		if table.ColumnCount == 0:
			return True

		for rowGroup in table._rowGroups:
			if len(rowGroup._rows) > 0:
				return rowGroup._kind is GroupKind.Header and len(rowGroup._rows) == 1

		return False

	def Render(self, table: Table) -> str:
		"""
		Render a table as a pipe table.

		A table without columns is rendered as an empty text.

		:param table:               The table to render.
		:returns:                   The pipe table: one line per row and a delimiter row below the header row.
		:raises ValueError:         If parameter 'table' is None.
		:raises TypeError:          If parameter 'table' is not of type :class:`~pyTooling.Table.Table`.
		:raises MarkdownTableError: If the first row group holding rows isn't a header row group of one row. |br|
		                            Call :meth:`Table.MoveFirstRowToHeader() <pyTooling.Table.Table.MoveFirstRowToHeader>`
		                            to make the first row a header row.
		:raises TypeError:          If a value of the table has no length.
		"""
		if not self.IsValid(table):
			ex = MarkdownTableError("Table has no header row of its own at the top.")
			ex.add_note("A pipe table's first row is its header: the first row group with rows must be a header of one row.")
			ex.add_note("Call 'Table.MoveFirstRowToHeader()' to make the first row a header row.")
			raise ex

		self._buffer =        []
		self._widths =        []
		self._delimiterRow =  ""
		self._columnIndex =   0
		self._headerPending = False
		table.Visit(self)

		return "".join(self._buffer)

	def VisitTable(self, table: Table) -> None:
		"""
		Compute the width of each column and the delimiter row.

		A cell spanning several columns is written at its own position, so its column is as wide as its text too. The
		delimiter row states each column's horizontal alignment.

		:param table: The table.
		"""
		self._widths = widths = [max(3, column.MaxLength) for column in table.IterateColumns()]
		if len(widths) == 0:
			return

		for row in table.IterateRows():
			for columnIndex, cell in enumerate(row._cells):
				if cell._columnSpan > 1 and (length := cell.Length) > widths[columnIndex]:
					widths[columnIndex] = length

		delimiters = []
		for column, width in zip(table.IterateColumns(), widths):
			alignment = column.HorizontalAlignment
			if alignment is HorizontalAlignment.Left:
				delimiters.append(f":{'-' * (width + 1)}")
			elif alignment is HorizontalAlignment.Center:
				delimiters.append(f":{'-' * width}:")
			elif alignment is HorizontalAlignment.Right:
				delimiters.append(f"{'-' * (width + 1)}:")
			else:
				delimiters.append("-" * (width + 2))

		self._delimiterRow =  f"|{'|'.join(delimiters)}|\n"
		self._headerPending = True

	def VisitRow(self, row: Row) -> None:
		"""
		Start a row.

		:param row: The row.
		"""
		if len(self._widths) == 0:
			return

		self._columnIndex = 0
		self._buffer.append("|")

	def DepartRow(self, row: Row) -> None:
		"""
		End a row, and write the delimiter row below the header row.

		:param row: The row.
		"""
		if len(self._widths) == 0:
			return

		self._buffer.append("\n")
		if self._headerPending:
			self._headerPending = False
			self._buffer.append(self._delimiterRow)

	def VisitCell(self, cell: Cell) -> None:
		"""
		Write a cell's text, padded by the cell's horizontal alignment.

		:param cell: The cell.
		"""
		text =    "" if cell._value is None else str(cell._value).replace("|", "\\|")
		padding = self._FORMATS[cell.HorizontalAlignment]
		self._buffer.append(f" {text:{padding}{self._widths[self._columnIndex]}} |")
		self._columnIndex += 1

	def VisitSpannedCell(self, cell: SpannedCell) -> None:
		"""
		Write an empty position covered by the span of another cell.

		:param cell: The spanned cell.
		"""
		self._buffer.append(f" {' ' * self._widths[self._columnIndex]} |")
		self._columnIndex += 1
