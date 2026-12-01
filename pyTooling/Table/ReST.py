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
A renderer writing a :class:`~pyTooling.Table.Table` as a reStructuredText grid table.

.. hint::

   See :ref:`high-level help <STRUCT/Table/Rendering>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Table.Markdown`
      |rarr| A renderer writing a table as a pipe table of GitHub Flavored Markdown.
"""
from pyTooling.Common     import getFullyQualifiedName
from pyTooling.Decorators import export
from pyTooling.Table      import GroupKind, HorizontalAlignment, VerticalAlignment, Cell, SpannedCell, Row, RowGroup, \
                                 Table, Visitor


@export
class ReSTRenderer(Visitor):
	"""
	A renderer writing a table as a reStructuredText grid table.

	The rows of the row groups at the top, which are header row groups, are the header rows: a line of ``=`` separates
	them from the body rows. A grid table needs a body row, so a table of header rows only is written without that line.
	Further header rows and the footer rows are written as body rows. A cell spanning several columns or rows is one cell
	of the grid table. Column groups aren't written. A table with a title is written as a ``table`` directive with the
	title as its argument.

	A cell's text is :pycode:`str(value)`, or empty for a cell without a value. It's reStructuredText, so markup in it is
	interpreted. A column is as wide as its longest cell (:attr:`~pyTooling.Table.Column.MaxLength`), at least 1
	character; the last column of a span is wider, if the text of the span's anchor needs more space.

	A cell's text is placed by the cell's horizontal alignment
	(:attr:`~pyTooling.Table.AlignmentMixin.HorizontalAlignment`), left without an alignment. In a cell spanning several
	rows, the text is in the top, middle or bottom line by the cell's vertical alignment
	(:attr:`~pyTooling.Table.AlignmentMixin.VerticalAlignment`), top without an alignment.

	.. seealso::

	   `Grid Tables <https://docutils.sourceforge.io/docs/ref/rst/restructuredtext.html#grid-tables>`__
	      |rarr| The specification of grid tables.
	"""

	_title:       str              #: Title of the table being written, or an empty string.
	_widths:      list[int]        #: Width of each column, without the spaces around the text.
	_offsets:     list[int]        #: Position of the left border of each column, and of the right border of the table.
	_lines:       list[list[str]]  #: Characters of the grid table: border lines and a text line per row.
	_headerRows:  int              #: Number of header rows.
	_inHeader:    bool             #: The row groups visited so far are header row groups.
	_rowIndex:    int              #: Index of the row being written.
	_columnIndex: int              #: Index of the next column of the row being written.

	def __init__(self) -> None:
		"""
		Initializes a reStructuredText renderer.
		"""
		super().__init__()

		self._title =       ""
		self._widths =      []
		self._offsets =     []
		self._lines =       []
		self._headerRows =  0
		self._inHeader =    True
		self._rowIndex =    0
		self._columnIndex = 0

	def Render(self, table: Table) -> str:
		"""
		Render a table as a grid table.

		A table without columns or without rows is rendered as an empty text.

		:param table:       The table to render.
		:returns:           The grid table, in a ``table`` directive, if the table has a title.
		:raises ValueError: If parameter 'table' is None.
		:raises TypeError:  If parameter 'table' is not of type :class:`~pyTooling.Table.Table`.
		:raises TypeError:  If a value of the table has no length.
		:raises ValueError: If the text of a cell is longer than the cell's length.
		:raises ValueError: If the text of a cell has a line break.
		"""
		if table is None:
			raise ValueError("Parameter 'table' is None.")
		elif not isinstance(table, Table):
			ex = TypeError("Parameter 'table' is not of type 'Table'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(table)}'.")
			raise ex

		self._title =       ""
		self._widths =      []
		self._offsets =     []
		self._lines =       []
		self._headerRows =  0
		self._inHeader =    True
		self._rowIndex =    0
		self._columnIndex = 0
		table.Visit(self)

		if len(self._lines) == 0:
			return ""

		if 0 < self._headerRows < self._rowIndex:
			separator = self._lines[2 * self._headerRows]
			for index, character in enumerate(separator):
				if character == "-":
					separator[index] = "="

		if self._title == "":
			return "".join(f"{''.join(line)}\n" for line in self._lines)

		return f".. table:: {self._title}\n\n" + "".join(f"   {''.join(line)}\n" for line in self._lines)

	def VisitTable(self, table: Table) -> None:
		"""
		Compute the width of each column, and prepare the lines of the grid table.

		:param table: The table.
		"""
		self._title =  "" if table._title is None else table._title
		self._widths = widths = [max(1, column.MaxLength) for column in table.IterateColumns()]
		rowCount =     table.RowCount
		if len(widths) == 0 or rowCount == 0:
			return

		for row in table.IterateRows():
			for columnIndex, cell in enumerate(row._cells):
				if cell._columnSpan > 1:
					lastIndex = columnIndex + cell._columnSpan - 1
					available = sum(widths[columnIndex:lastIndex + 1]) + 3 * (cell._columnSpan - 1)
					if (length := cell.Length) > available:
						widths[lastIndex] += length - available

		self._offsets = offsets = [0]
		for width in widths:
			offsets.append(offsets[-1] + width + 3)

		self._lines = [[" "] * (offsets[-1] + 1) for _ in range(2 * rowCount + 1)]

	def VisitRowGroup(self, rowGroup: RowGroup) -> None:
		"""
		Count the rows of a header row group at the top as header rows.

		:param rowGroup: The row group.
		"""
		if self._inHeader and rowGroup._kind is GroupKind.Header:
			self._headerRows += len(rowGroup._rows)
		else:
			self._inHeader = False

	def VisitRow(self, row: Row) -> None:
		"""
		Start a row.

		:param row: The row.
		"""
		self._columnIndex = 0

	def DepartRow(self, row: Row) -> None:
		"""
		End a row.

		:param row: The row.
		"""
		self._rowIndex += 1

	def VisitCell(self, cell: Cell) -> None:
		"""
		Write a cell: its borders and its text.

		A cell spanning several columns or rows is written with the borders of its span. The text is placed by the cell's
		horizontal alignment (left without an alignment) and, in a cell spanning several rows, by its vertical alignment
		(top without an alignment).

		:param cell:        The cell.
		:raises ValueError: If the text of the cell is longer than the cell's length.
		:raises ValueError: If the text of the cell has a line break.
		"""
		text =   "" if cell._value is None else str(cell._value)
		left =   self._offsets[self._columnIndex]
		right =  self._offsets[self._columnIndex + cell._columnSpan]
		top =    2 * self._rowIndex
		bottom = 2 * (self._rowIndex + cell._rowSpan)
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
		self._columnIndex += 1

	def VisitSpannedCell(self, cell: SpannedCell) -> None:
		"""
		Skip a position covered by the span of another cell: the anchor wrote the span.

		:param cell: The spanned cell.
		"""
		self._columnIndex += 1
