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
A renderer writing a :class:`~pyTooling.Table.Table` as a Markdown table: a pipe table of GitHub Flavored Markdown or
a grid table of Pandoc's Markdown.

.. hint::

   See :ref:`high-level help <STRUCT/Table/Rendering>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Table.ReST`
      |rarr| A renderer writing a table as a reStructuredText grid table.
"""
from typing               import ClassVar, Optional as Nullable

from pyTooling.Common     import StringEnum, getFullyQualifiedName
from pyTooling.Decorators import export, readonly
from pyTooling.Table      import GroupKind, HorizontalAlignment, TableError, Cell, SpannedCell, Row, Table, Visitor
from pyTooling.Table.ReST import _GridCanvas


@export
class MarkdownTableError(TableError):
	"""
	The exception is raised when a table can't be written in the style of a :class:`MarkdownRenderer`.

	For example, a table without a header row of its own can't be written as a pipe table.

	:meth:`Table.MoveFirstRowToHeader() <pyTooling.Table.Table.MoveFirstRowToHeader>` makes the first row a header row.
	"""


@export
class MarkdownTableStyle(StringEnum):
	"""
	Syntax of the table a :class:`MarkdownRenderer` writes.

	.. seealso::

	   `GitHub Flavored Markdown: Tables <https://github.github.com/gfm/#tables-extension->`__
	      |rarr| The specification of pipe tables.
	   `Pandoc: Grid Tables <https://pandoc.org/MANUAL.html#extension-grid_tables>`__
	      |rarr| The specification of Pandoc's grid tables.
	"""

	Pipe = "pipe"  #: A pipe table of GitHub Flavored Markdown: one header row, no spans, column alignment.
	Grid = "grid"  #: A grid table of Pandoc's Markdown: header and footer rows, spans, column alignment.

	DEFAULT = Pipe  #: The style used if none is given.


@export
class MarkdownRenderer(Visitor):
	"""
	A renderer writing a table as a Markdown table in one of the styles of :class:`MarkdownTableStyle`.

	**Pipe table** (GitHub Flavored Markdown, the default). A pipe table has one header row: the table's first row. The
	first row group holding rows must be a header row group of one row (:meth:`IsValid`), else rendering raises a
	:exc:`MarkdownTableError`. :meth:`Table.MoveFirstRowToHeader() <pyTooling.Table.Table.MoveFirstRowToHeader>` makes the
	first row such a header row. A pipe table has no spans, no column groups and no title, so:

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

	**Grid table** (Pandoc's Markdown). A grid table expresses every table, like a reStructuredText grid table: a cell
	spanning several columns or rows is one cell of the grid table. The rows of the header row groups at the top are the
	header rows, separated from the body rows by a line of ``=``; the rows of the footer row groups at the bottom are the
	footer rows, enclosed in lines of ``=``. Pandoc reads the first line of ``=`` as the end of the header rows, so a
	table without header rows has no footer rows. Further header and footer rows are written as body rows, column groups
	aren't written. A table with a title is followed by a caption (``: title``). The line below the header rows - or the
	top line of a table without header rows - states each column's horizontal alignment: ``:==`` left, ``:=:`` center,
	``==:`` right. A cell's text is placed by the cell's horizontal and vertical alignment, like
	:class:`~pyTooling.Table.ReST.ReSTRenderer` does. """

	_FORMATS: ClassVar[dict[Nullable[HorizontalAlignment], str]] = {
		None:                       "<",
		HorizontalAlignment.Left:   "<",
		HorizontalAlignment.Center: "^",
		HorizontalAlignment.Right:  ">"
	}  #: Format specification padding a cell's text, by horizontal alignment.

	_style:         MarkdownTableStyle     #: Syntax of the tables written.
	_buffer:        list[str]              #: Fragments of the Markdown text written by :meth:`Render`.
	_widths:        list[int]              #: Width of each column, without the spaces around the text.
	_delimiterRow:  str                    #: The delimiter row below the header row of a pipe table.
	_canvas:        Nullable[_GridCanvas]  #: The grid table being drawn, or ``None``.
	_headerRows:    int                    #: Number of header rows of a grid table.
	_footerRows:    int                    #: Number of footer rows of a grid table.
	_rowIndex:      int                    #: Index of the row being written.
	_columnIndex:   int                    #: Index of the next column of the row being written.
	_headerPending: bool                   #: The delimiter row follows the row being written.

	def __init__(self, style: MarkdownTableStyle = MarkdownTableStyle.DEFAULT) -> None:
		"""
		Initializes a Markdown renderer.

		:param style:       Optional, syntax of the tables written. Default: :attr:`MarkdownTableStyle.Pipe`.
		:raises ValueError: If parameter 'style' is None.
		:raises TypeError:  If parameter 'style' is not of type :class:`MarkdownTableStyle`.
		"""
		super().__init__()

		if style is None:
			raise ValueError("Parameter 'style' is None.")
		elif not isinstance(style, MarkdownTableStyle):
			ex = TypeError("Parameter 'style' is not of type 'MarkdownTableStyle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(style)}'.")
			raise ex

		self._style =         style
		self._buffer =        []
		self._widths =        []
		self._delimiterRow =  ""
		self._canvas =        None
		self._headerRows =    0
		self._footerRows =    0
		self._rowIndex =      0
		self._columnIndex =   0
		self._headerPending = False

	@readonly
	def Style(self) -> MarkdownTableStyle:
		"""
		Read-only property to access the syntax of the tables written (:attr:`_style`).

		:returns: The style of the renderer.
		"""
		return self._style

	def IsValid(self, table: Table) -> bool:
		"""
		Check if a table can be written in the renderer's style.

		A pipe table needs a header row of its own: the first row group holding rows is a header row group of one row. A
		table without columns is valid: it's written as an empty text. A grid table expresses every table.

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

		if self._style is MarkdownTableStyle.Grid or table.ColumnCount == 0:
			return True

		for rowGroup in table._rowGroups:
			if len(rowGroup._rows) > 0:
				return rowGroup._kind is GroupKind.Header and len(rowGroup._rows) == 1

		return False

	def Render(self, table: Table) -> str:
		"""
		Render a table in the renderer's style.

		A table without columns, or a grid table without rows, is rendered as an empty text.

		:param table:               The table to render.
		:returns:                   The pipe table or grid table.
		:raises ValueError:         If parameter 'table' is None.
		:raises TypeError:          If parameter 'table' is not of type :class:`~pyTooling.Table.Table`.
		:raises MarkdownTableError: If a pipe table's first row group holding rows isn't a header row group of one row. |br|
		                            Call :meth:`Table.MoveFirstRowToHeader() <pyTooling.Table.Table.MoveFirstRowToHeader>`
		                            to make the first row a header row.
		:raises TypeError:          If a value of the table has no length.
		:raises ValueError:         If the text of a grid table's cell is longer than the cell's length.
		:raises ValueError:         If the text of a grid table's cell has a line break.
		"""
		if not self.IsValid(table):
			ex = MarkdownTableError("Table has no header row of its own at the top.")
			ex.add_note("A pipe table's first row is its header: the first row group with rows must be a header of one row.")
			ex.add_note("Call 'Table.MoveFirstRowToHeader()' to make the first row a header row.")
			raise ex

		self._buffer =        []
		self._widths =        []
		self._delimiterRow =  ""
		self._canvas =        None
		self._headerRows =    0
		self._footerRows =    0
		self._rowIndex =      0
		self._columnIndex =   0
		self._headerPending = False
		table.Visit(self)

		if self._style is MarkdownTableStyle.Pipe:
			return "".join(self._buffer)
		elif self._canvas is None:
			return ""

		rowCount = self._rowIndex
		if self._headerRows > 0:
			self._canvas.MarkBorder(self._headerRows, "=")

		if self._footerRows > 0:
			self._canvas.MarkBorder(rowCount - self._footerRows, "=")
			self._canvas.MarkBorder(rowCount, "=")

		self._canvas.MarkAlignments(self._headerRows, [column.HorizontalAlignment for column in table.IterateColumns()])
		lines = "".join(self._canvas.Lines())
		if table._title is None:
			return lines

		return f"{lines}\n: {table._title}\n"

	def VisitTable(self, table: Table) -> None:
		"""
		Compute the width of each column and the delimiter row of a pipe table, or prepare the canvas of a grid table.

		In a pipe table, a cell spanning several columns is written at its own position, so its column is as wide as its
		text too. The delimiter row states each column's horizontal alignment. A grid table counts the header rows at the
		top and, if it has header rows, the footer rows at the bottom.

		:param table: The table.
		"""
		if self._style is MarkdownTableStyle.Grid:
			if table.ColumnCount > 0 and table.RowCount > 0:
				self._canvas = _GridCanvas(table)
				for rowGroup in table._rowGroups:
					if rowGroup._kind is not GroupKind.Header:
						break

					self._headerRows += len(rowGroup._rows)

				for rowGroup in reversed(table._rowGroups):
					if rowGroup._kind is not GroupKind.Footer or self._headerRows == 0:
						break

					self._footerRows += len(rowGroup._rows)

			return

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
		self._columnIndex = 0
		if self._style is MarkdownTableStyle.Pipe and len(self._widths) > 0:
			self._buffer.append("|")

	def DepartRow(self, row: Row) -> None:
		"""
		End a row, and write the delimiter row below a pipe table's header row.

		:param row: The row.
		"""
		self._rowIndex += 1
		if self._style is MarkdownTableStyle.Grid or len(self._widths) == 0:
			return

		self._buffer.append("\n")
		if self._headerPending:
			self._headerPending = False
			self._buffer.append(self._delimiterRow)

	def VisitCell(self, cell: Cell) -> None:
		"""
		Write a cell's text, padded by the cell's horizontal alignment, and in a grid table the borders of its span.

		:param cell:        The cell.
		:raises ValueError: If the text of a grid table's cell is longer than the cell's length.
		:raises ValueError: If the text of a grid table's cell has a line break.
		"""
		if self._style is MarkdownTableStyle.Grid:
			self._canvas.DrawCell(self._rowIndex, self._columnIndex, cell)
			self._columnIndex += 1
			return

		text =    "" if cell._value is None else str(cell._value).replace("|", "\\|")
		padding = self._FORMATS[cell.HorizontalAlignment]
		self._buffer.append(f" {text:{padding}{self._widths[self._columnIndex]}} |")
		self._columnIndex += 1

	def VisitSpannedCell(self, cell: SpannedCell) -> None:
		"""
		Write an empty position covered by the span of another cell; a grid table's anchor drew the span.

		:param cell: The spanned cell.
		"""
		if self._style is MarkdownTableStyle.Grid:
			self._columnIndex += 1
			return

		self._buffer.append(f" {' ' * self._widths[self._columnIndex]} |")
		self._columnIndex += 1
