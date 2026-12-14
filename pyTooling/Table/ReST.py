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
A renderer writing a :class:`~pyTooling.Table.Table` as a reStructuredText table: a grid table, a simple table or a
``list-table`` directive.

.. hint::

   See :ref:`high-level help <STRUCT/Table/Rendering>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Table.Markdown`
      |rarr| A renderer writing a table as a pipe table of GitHub Flavored Markdown.
"""
from typing                import Optional as Nullable

from pyTooling.Common      import StringEnum, getFullyQualifiedName
from pyTooling.Decorators  import export, readonly
from pyTooling.MetaClasses import ExtendedType
from pyTooling.Table       import GroupKind, HorizontalAlignment, VerticalAlignment, TableError, Cell, SpannedCell, \
                                  Row, Table, Visitor


@export
class ReSTTableError(TableError):
	"""
	The exception is raised when a table can't be written in the style of a :class:`ReSTRenderer`.

	For example, a cell spanning several rows can't be written as a simple table, but as a grid table.
	"""


@export
class ReSTTableStyle(StringEnum):
	"""
	Syntax of the table a :class:`ReSTRenderer` writes.

	.. seealso::

	   `Tables <https://docutils.sourceforge.io/docs/ref/rst/restructuredtext.html#tables>`__
	      |rarr| The specification of grid tables and simple tables.
	   `List Table <https://docutils.sourceforge.io/docs/ref/rst/directives.html#list-table>`__
	      |rarr| The specification of the ``list-table`` directive.
	"""

	Grid =      "grid"        #: A grid table: cells spanning several columns and rows, horizontal and vertical alignment.
	Simple =    "simple"      #: A simple table: cells spanning several columns, horizontal alignment.
	ListTable = "list-table"  #: A ``list-table`` directive: no spans, no alignment.
	Auto =      "auto"        #: A simple table, if the table fits, else a grid table.

	DEFAULT = Grid            #: The style used if none is given.


class _GridCanvas(metaclass=ExtendedType, slots=True):
	"""
	The characters of a grid table: a border line above, between and below the rows of a table, and a text line per row.

	reStructuredText and Pandoc's Markdown share the grid table syntax: :class:`ReSTRenderer` and
	:class:`~pyTooling.Table.Markdown.MarkdownRenderer` draw each cell of a table on a canvas and mark the border lines
	below the header rows and above the footer rows.
	"""

	_offsets: list[int]        #: Position of the left border of each column, and of the right border of the table.
	_lines:   list[list[str]]  #: Characters of the grid table: border lines and a text line per row.

	def __init__(self, table: Table) -> None:
		"""
		Initializes an empty canvas for a table of at least one column and one row.

		:param table: The table to draw.
		"""
		self._offsets = offsets = [0]
		for width in self.ComputeWidths(table, 3):
			offsets.append(offsets[-1] + width + 3)

		self._lines = [[" "] * (offsets[-1] + 1) for _ in range(2 * table.RowCount + 1)]

	@staticmethod
	def ComputeWidths(table: Table, gap: int) -> list[int]:
		"""
		Compute the width of each column: its longest cell, at least 1 character.

		The last column of a span is wider, if the text of the span's anchor needs more space.

		:param table: The table.
		:param gap:   Number of characters between the texts of two columns.
		:returns:     The width of each column, without the characters between the columns.
		"""
		widths = [max(1, column.MaxLength) for column in table.IterateColumns()]
		for row in table.IterateRows():
			for columnIndex, cell in enumerate(row._cells):
				if cell._columnSpan > 1:
					lastIndex = columnIndex + cell._columnSpan - 1
					available = sum(widths[columnIndex:lastIndex + 1]) + gap * (cell._columnSpan - 1)
					if (length := cell.Length) > available:
						widths[lastIndex] += length - available

		return widths

	def DrawCell(self, rowIndex: int, columnIndex: int, cell: Cell) -> None:
		"""
		Draw a cell: the borders of its span and its text.

		The text is placed by the cell's horizontal alignment (left without an alignment) and, in a cell spanning several
		rows, by its vertical alignment (top without an alignment).

		:param rowIndex:    Index of the cell's row.
		:param columnIndex: Index of the cell's column.
		:param cell:        The cell.
		:raises ValueError: If the text of the cell is longer than the cell's length.
		:raises ValueError: If the text of the cell has a line break.
		"""
		text =   "" if cell._value is None else str(cell._value)
		left =   self._offsets[columnIndex]
		right =  self._offsets[columnIndex + cell._columnSpan]
		top =    2 * rowIndex
		bottom = 2 * (rowIndex + cell._rowSpan)
		if len(text) > right - left - 3:
			ex = ValueError("Text of a cell is longer than the cell's length.")
			ex.add_note(f"Got text '{text}' of a cell with length {cell.Length}.")
			raise ex
		elif "\n" in text:
			ex = ValueError("Text of a cell has a line break.")
			ex.add_note(f"Got text '{text}'.")
			raise ex

		lines = self._lines
		for line in (top, bottom):
			for position in range(left + 1, right):
				if lines[line][position] != "+":
					lines[line][position] = "-"

			lines[line][left] =  "+"
			lines[line][right] = "+"

		for line in range(top + 1, bottom):
			for position in (left, right):
				if lines[line][position] != "+":
					lines[line][position] = "|"

		horizontal = cell.HorizontalAlignment
		if horizontal is HorizontalAlignment.Right:
			position = right - 1 - len(text)
		elif horizontal is HorizontalAlignment.Center:
			position = left + 2 + (right - left - 3 - len(text)) // 2
		else:
			position = left + 2

		vertical = cell.VerticalAlignment
		if vertical is VerticalAlignment.Bottom:
			textLine = bottom - 1
		elif vertical is VerticalAlignment.Center:
			textLine = (top + bottom) // 2
		else:
			textLine = top + 1

		lines[textLine][position:position + len(text)] = text

	def MarkBorder(self, rowIndex: int, character: str) -> None:
		"""
		Replace the ``-`` of the border line above a row by another character.

		E.g. a line of ``=`` separates the header rows from the body rows.

		:param rowIndex:  Index of the row below the border line; the row count for the bottom border line.
		:param character: The character replacing ``-``.
		"""
		border = self._lines[2 * rowIndex]
		for position, borderCharacter in enumerate(border):
			if borderCharacter == "-":
				border[position] = character

	def MarkAlignments(self, rowIndex: int, alignments: list[Nullable[HorizontalAlignment]]) -> None:
		"""
		Mark the horizontal alignment of each column by a colon at the ends of its part of a border line, as Pandoc does.

		Left is ``:==``, center ``:=:``, right ``==:``, no alignment ``===``.

		:param rowIndex:   Index of the row below the border line.
		:param alignments: The horizontal alignment of each column.
		"""
		border = self._lines[2 * rowIndex]
		for columnIndex, alignment in enumerate(alignments):
			if alignment is HorizontalAlignment.Left or alignment is HorizontalAlignment.Center:
				border[self._offsets[columnIndex] + 1] = ":"

			if alignment is HorizontalAlignment.Right or alignment is HorizontalAlignment.Center:
				border[self._offsets[columnIndex + 1] - 1] = ":"

	def Lines(self) -> list[str]:
		"""
		Return the lines of the grid table.

		:returns: The lines, each ending with a newline.
		"""
		return [f"{''.join(line)}\n" for line in self._lines]


@export
class ReSTRenderer(Visitor):
	"""
	A renderer writing a table as a reStructuredText table in one of the styles of :class:`ReSTTableStyle`.

	The rows of the row groups at the top, which are header row groups, are the header rows. A grid table and a simple
	table separate them from the body rows by a line of ``=``, a list table counts them in its ``:header-rows:`` option.
	A table needs a body row, so a table of header rows only is written without header rows. Further header rows and
	the footer rows are written as body rows. Column groups aren't written. A table with a title is written as a
	``table`` directive with the title as its argument, a list table has the title as its argument.

	A style expresses only some tables (:meth:`IsValid`), rendering another table raises a :exc:`ReSTTableError`:

	* A grid table expresses every table. A cell spanning several columns or rows is one cell of the grid table.
	* A simple table expresses cells spanning several columns (underlined by ``-``), but no cell spanning several rows
	  and no table of one column, which reads as a section title. An empty cell in the first column is written as an
	  empty comment (``..``), because a blank first column continues the row above.
	* A list table expresses no cell spanning several columns or rows.

	A cell's text is :pycode:`str(value)`, or empty for a cell without a value. It's reStructuredText, so markup in it is
	interpreted. In a grid table and a simple table, a column is as wide as its longest cell
	(:attr:`~pyTooling.Table.Column.MaxLength`), at least 1 character (2 in a simple table's first column); the last
	column of a span is wider, if the text of the span's anchor needs more space. A cell's text is placed by the cell's
	horizontal alignment (:attr:`~pyTooling.Table.AlignmentMixin.HorizontalAlignment`), left without an alignment. In a
	grid table, the text of a cell spanning several rows is in its top, middle or bottom line by the cell's vertical
	alignment (:attr:`~pyTooling.Table.AlignmentMixin.VerticalAlignment`), top without an alignment. A list table has no
	alignment.
	"""

	_style:         ReSTTableStyle         #: Syntax of the tables written.
	_renderedStyle: ReSTTableStyle         #: Syntax of the last table written, or :attr:`_style` before the first.
	_title:         str                    #: Title of the table being written, or an empty string.
	_widths:        list[int]              #: Width of each column, without the spaces around the text.
	_offsets:       list[int]              #: Position of the left border of each column of a simple table.
	_canvas:        Nullable[_GridCanvas]  #: The grid table being drawn, or ``None``.
	_lines:         list[list[str]]        #: Characters of a simple table or list table: its lines.
	_headerRows:    int                    #: Number of header rows.
	_rowCount:      int                    #: Number of rows of the table being written.
	_rowIndex:      int                    #: Index of the row being written.
	_columnIndex:   int                    #: Index of the next column of the row being written.

	def __init__(self, style: ReSTTableStyle = ReSTTableStyle.DEFAULT) -> None:
		"""
		Initializes a reStructuredText renderer.

		:param style:       Optional, syntax of the tables written. Default: :attr:`ReSTTableStyle.Grid`.
		:raises ValueError: If parameter 'style' is None.
		:raises TypeError:  If parameter 'style' is not of type :class:`ReSTTableStyle`.
		"""
		super().__init__()

		if style is None:
			raise ValueError("Parameter 'style' is None.")
		elif not isinstance(style, ReSTTableStyle):
			ex = TypeError("Parameter 'style' is not of type 'ReSTTableStyle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(style)}'.")
			raise ex

		self._style =         style
		self._renderedStyle = style
		self._title =         ""
		self._widths =        []
		self._offsets =       []
		self._canvas =        None
		self._lines =         []
		self._headerRows =    0
		self._rowCount =      0
		self._rowIndex =      0
		self._columnIndex =   0

	@readonly
	def Style(self) -> ReSTTableStyle:
		"""
		Read-only property to access the syntax of the tables written (:attr:`_style`).

		:returns: The style of the renderer.
		"""
		return self._style

	@readonly
	def RenderedStyle(self) -> ReSTTableStyle:
		"""
		Read-only property to access the syntax of the last table written (:attr:`_renderedStyle`).

		It differs from :attr:`Style` only for :attr:`ReSTTableStyle.Auto`, which picks a style per table. Before the first
		table is written, it's :attr:`Style`.

		:returns: The style of the last rendered table.
		"""
		return self._renderedStyle

	def IsValid(self, table: Table) -> bool:
		"""
		Check if a table can be written in the renderer's style.

		A grid table expresses every table, a simple table no cell spanning several rows and no table of one column, and a
		list table no cell spanning several columns or rows. :attr:`ReSTTableStyle.Auto` writes every table: as a simple
		table, if it fits, else as a grid table.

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

		return self._Fits(table, self._style)

	@staticmethod
	def _Fits(table: Table, style: ReSTTableStyle) -> bool:
		"""
		Check if a table can be written in a style.

		:param table: The table to check.
		:param style: The style to check.
		:returns:     ``True``, if the table can be written in the style.
		"""
		if style is ReSTTableStyle.Simple:
			if table.ColumnCount == 1:
				return False

			for row in table.IterateRows():
				for cell in row._cells:
					if cell._rowSpan > 1:
						return False
		elif style is ReSTTableStyle.ListTable:
			for row in table.IterateRows():
				for cell in row._cells:
					if cell._rowSpan > 1 or cell._columnSpan > 1:
						return False

		return True

	def Render(self, table: Table) -> str:
		"""
		Render a table in the renderer's style.

		A table without columns or without rows is rendered as an empty text.

		:param table:           The table to render.
		:returns:               The table, in a ``table`` directive, if the table has a title and isn't a list table.
		:raises ValueError:     If parameter 'table' is None.
		:raises TypeError:      If parameter 'table' is not of type :class:`~pyTooling.Table.Table`.
		:raises ReSTTableError: If the table has a span or a shape, which the renderer's style can't express. |br|
		                        Use style :attr:`ReSTTableStyle.Grid`, which expresses every table.
		:raises TypeError:      If a value of the table has no length.
		:raises ValueError:     If the text of a cell is longer than the cell's length.
		:raises ValueError:     If the text of a cell has a line break.
		"""
		if not self.IsValid(table):
			if self._style is ReSTTableStyle.Simple and table.ColumnCount == 1:
				ex = ReSTTableError("Table has one column, which a simple table can't express.")
			elif self._style is ReSTTableStyle.Simple:
				ex = ReSTTableError("Table has a cell spanning several rows, which a simple table can't express.")
			else:
				ex = ReSTTableError("Table has a cell spanning several columns or rows, which a list table can't express.")

			ex.add_note("Use style 'ReSTTableStyle.Grid', which expresses every table.")
			raise ex

		if self._style is not ReSTTableStyle.Auto:
			self._renderedStyle = self._style
		elif self._Fits(table, ReSTTableStyle.Simple):
			self._renderedStyle = ReSTTableStyle.Simple
		else:
			self._renderedStyle = ReSTTableStyle.Grid

		self._title =       ""
		self._widths =      []
		self._offsets =     []
		self._canvas =      None
		self._lines =       []
		self._headerRows =  0
		self._rowCount =    0
		self._rowIndex =    0
		self._columnIndex = 0
		table.Visit(self)

		if len(self._widths) == 0 or self._rowCount == 0:
			return ""

		if self._renderedStyle is ReSTTableStyle.Grid:
			if 0 < self._headerRows < self._rowCount:
				self._canvas.MarkBorder(self._headerRows, "=")

			lines = self._canvas.Lines()
		else:
			lines = [f"{''.join(line).rstrip()}\n" for line in self._lines]

		if self._renderedStyle is ReSTTableStyle.ListTable:
			directive = f".. list-table:: {self._title}".rstrip()
			options =   f"   :header-rows: {self._headerRows}\n" if 0 < self._headerRows < self._rowCount else ""
			return f"{directive}\n{options}\n" + "".join(f"   {line}" for line in lines)
		elif self._title == "":
			return "".join(lines)

		return f".. table:: {self._title}\n\n" + "".join(f"   {line}" for line in lines)

	def VisitTable(self, table: Table) -> None:
		"""
		Count the header rows, compute the width of each column, and prepare the lines of the table.

		:param table: The table.
		"""
		self._title =    "" if table._title is None else table._title
		self._rowCount = rowCount = table.RowCount
		self._widths =   widths = [max(1, column.MaxLength) for column in table.IterateColumns()]
		if len(widths) == 0 or rowCount == 0:
			return

		for rowGroup in table._rowGroups:
			if rowGroup._kind is not GroupKind.Header:
				break

			self._headerRows += len(rowGroup._rows)

		if self._renderedStyle is ReSTTableStyle.ListTable:
			return
		elif self._renderedStyle is ReSTTableStyle.Grid:
			self._canvas = _GridCanvas(table)
			return

		self._widths = widths = _GridCanvas.ComputeWidths(table, 2)
		widths[0] =    max(2, widths[0])

		self._offsets = offsets = [0]
		for width in widths:
			offsets.append(offsets[-1] + width + 2)

		self._lines = [list("  ".join("=" * width for width in widths))]

	def VisitRow(self, row: Row) -> None:
		"""
		Start a row: a line of a simple table.

		:param row: The row.
		"""
		self._columnIndex = 0
		if self._renderedStyle is ReSTTableStyle.Simple and len(self._widths) > 0:
			self._lines.append([" "] * self._offsets[-1])

	def DepartRow(self, row: Row) -> None:
		"""
		End a row.

		In a simple table, the row is underlined by ``-``, if a cell spans several columns, and the header rows are followed
		by a line of ``=``. The last row is followed by the bottom border.

		:param row: The row.
		"""
		self._rowIndex += 1
		if self._renderedStyle is not ReSTTableStyle.Simple or len(self._widths) == 0:
			return

		border = self._lines[0]
		if any(cell._columnSpan > 1 for cell in row._cells):
			underline = [" "] * self._offsets[-1]
			for columnIndex, cell in enumerate(row._cells):
				if not isinstance(cell, SpannedCell):
					end = self._offsets[columnIndex + cell._columnSpan] - 2
					underline[self._offsets[columnIndex]:end] = "-" * (end - self._offsets[columnIndex])

			self._lines.append(underline)

		if self._rowIndex == self._rowCount or self._rowIndex == self._headerRows < self._rowCount:
			self._lines.append(list(border))

	def VisitCell(self, cell: Cell) -> None:
		"""
		Write a cell: its text, and in a grid table its borders.

		A cell spanning several columns or rows is written with the borders of its span. The text is placed by the cell's
		horizontal alignment (left without an alignment) and, in a grid table's cell spanning several rows, by its
		vertical alignment (top without an alignment). In a list table, the cell is an item of the row's list.

		:param cell:        The cell.
		:raises ValueError: If the text of the cell is longer than the cell's length.
		:raises ValueError: If the text of the cell has a line break.
		"""
		if self._renderedStyle is ReSTTableStyle.Grid:
			self._canvas.DrawCell(self._rowIndex, self._columnIndex, cell)
			self._columnIndex += 1
			return

		text = "" if cell._value is None else str(cell._value)
		if "\n" in text:
			ex = ValueError("Text of a cell has a line break.")
			ex.add_note(f"Got text '{text}'.")
			raise ex

		if self._renderedStyle is ReSTTableStyle.ListTable:
			self._lines.append(list(f"{'* -' if self._columnIndex == 0 else '  -'} {text}"))
			self._columnIndex += 1
			return

		left =  self._offsets[self._columnIndex]
		width = self._offsets[self._columnIndex + cell._columnSpan] - left - 2
		if len(text) > width:
			ex = ValueError("Text of a cell is longer than the cell's length.")
			ex.add_note(f"Got text '{text}' of a cell with length {cell.Length}.")
			raise ex

		horizontal = cell.HorizontalAlignment
		if self._columnIndex == 0 and text == "":
			text =     ".."
			position = left
		elif horizontal is HorizontalAlignment.Right:
			position = left + width - len(text)
		elif horizontal is HorizontalAlignment.Center:
			position = left + (width - len(text)) // 2
		else:
			position = left

		self._lines[-1][position:position + len(text)] = text
		self._columnIndex += 1

	def VisitSpannedCell(self, cell: SpannedCell) -> None:
		"""
		Skip a position covered by the span of another cell: the anchor wrote the span.

		:param cell: The spanned cell.
		"""
		self._columnIndex += 1
