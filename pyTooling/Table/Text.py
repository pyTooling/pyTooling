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
A renderer writing a :class:`~pyTooling.Table.Table` as plain text: aligned columns for command line output.

.. hint::

   See :ref:`high-level help <STRUCT/Table/Text>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Table.Markdown`
      |rarr| A renderer writing a table as a Markdown table.
   :mod:`pyTooling.Table.ReST`
      |rarr| A renderer writing a table as a reStructuredText table.
"""
from typing               import ClassVar, Optional as Nullable

from pyTooling.Common     import getFullyQualifiedName
from pyTooling.Decorators import export, readonly
from pyTooling.Table      import GroupKind, HorizontalAlignment, VerticalAlignment, Cell, SpannedCell, Row, Table, \
                                 Visitor
from pyTooling.Table.ReST import _GridCanvas


@export
class TextRenderer(Visitor):
	"""
	A renderer writing a table as plain text: a line per row, the columns aligned and joined by a separator.

	The text has no escape sequences and no trailing blanks, so it suits a terminal, a pipe and a file alike.
	:meth:`TerminalApplication.WriteTable() <pyTooling.TerminalUI.TerminalApplication.WriteTable>` writes a table with
	it.

	* A column is as wide as its longest cell (:attr:`~pyTooling.Table.Column.MaxLength`), at least 1 character; the
	  last column of a span is wider, if the text of the span's anchor needs more space.
	* A cell's text is :pycode:`str(value)`, or empty for a cell without a value, padded by the cell's horizontal
	  alignment (:attr:`~pyTooling.Table.AlignmentMixin.HorizontalAlignment`), left without an alignment. Blanks at the
	  end of a line are removed, so a left aligned last column isn't padded.
	* A cell spanning several columns covers the separators between them. The text of a cell spanning several rows is
	  in its top, middle or bottom row by the cell's vertical alignment
	  (:attr:`~pyTooling.Table.AlignmentMixin.VerticalAlignment`), top without an alignment.
	* The header rows, the body rows and the footer rows follow each other. A line of the :attr:`HeaderRule` character
	  (default ``-``), as wide as the table, follows the header rows: the rows of the header row groups at the top. A
	  table without header rows, or a renderer without a header rule, has no such line.
	* The table's title and its column groups aren't written.

	A plain-text table expresses every table, so the renderer has no ``IsValid`` method.
	"""

	_FORMATS: ClassVar[dict[Nullable[HorizontalAlignment], str]] = {
		None:                       "<",
		HorizontalAlignment.Left:   "<",
		HorizontalAlignment.Center: "^",
		HorizontalAlignment.Right:  ">"
	}  #: Format specification padding a cell's text, by horizontal alignment.

	_separator:   str                                #: Text between two columns.
	_headerRule:  Nullable[str]                      #: Character of the line below the header rows, or ``None``.
	_widths:      list[int]                          #: Width of each column.
	_headerRows:  int                                #: Number of header rows of the table being written.
	_segments:    list[list[tuple[int, str]]]        #: Per row: the first column and the padded text of each cell.
	_rowIndex:    int                                #: Index of the row being written.
	_columnIndex: int                                #: Index of the next column of the row being written.

	def __init__(self, separator: str = "  ", headerRule: Nullable[str] = "-") -> None:
		"""
		Initializes a plain-text renderer.

		:param separator:   Optional, text between two columns; empty to join the columns directly. Default: two blanks.
		:param headerRule:  Optional, character of the line below the header rows; ``None`` for no line. Default: ``"-"``.
		:raises ValueError: If parameter 'separator' is None.
		:raises TypeError:  If parameter 'separator' is not of type :class:`str`.
		:raises ValueError: If parameter 'separator' has a line break.
		:raises TypeError:  If parameter 'headerRule' is not of type :class:`str`.
		:raises ValueError: If parameter 'headerRule' isn't a single character other than a line break.
		"""
		super().__init__()

		if separator is None:
			raise ValueError("Parameter 'separator' is None.")
		elif not isinstance(separator, str):
			ex = TypeError("Parameter 'separator' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(separator)}'.")
			raise ex
		elif "\n" in separator:
			ex = ValueError("Parameter 'separator' has a line break.")
			ex.add_note(f"Got value '{separator!r}'.")
			raise ex

		if headerRule is not None:
			if not isinstance(headerRule, str):
				ex = TypeError("Parameter 'headerRule' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(headerRule)}'.")
				raise ex
			elif len(headerRule) != 1 or headerRule == "\n":
				ex = ValueError("Parameter 'headerRule' isn't a single character other than a line break.")
				ex.add_note(f"Got value '{headerRule!r}'.")
				raise ex

		self._separator =   separator
		self._headerRule =  headerRule
		self._widths =      []
		self._headerRows =  0
		self._segments =    []
		self._rowIndex =    0
		self._columnIndex = 0

	@readonly
	def Separator(self) -> str:
		"""
		Read-only property to access the text between two columns (:attr:`_separator`).

		:returns: The separator.
		"""
		return self._separator

	@readonly
	def HeaderRule(self) -> Nullable[str]:
		"""
		Read-only property to access the character of the line below the header rows (:attr:`_headerRule`).

		:returns: The character, or ``None``, if no line is written.
		"""
		return self._headerRule

	def Render(self, table: Table) -> str:
		"""
		Render a table as plain text.

		A table without columns or without rows is rendered as an empty text.

		:param table:       The table to render.
		:returns:           The lines of the table, each ending with a line break.
		:raises ValueError: If parameter 'table' is None.
		:raises TypeError:  If parameter 'table' is not of type :class:`~pyTooling.Table.Table`.
		:raises TypeError:  If a value of the table has no length.
		:raises ValueError: If the text of a cell has a line break.
		"""
		if table is None:
			raise ValueError("Parameter 'table' is None.")
		elif not isinstance(table, Table):
			ex = TypeError("Parameter 'table' is not of type 'Table'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(table)}'.")
			raise ex

		self._widths =      []
		self._headerRows =  0
		self._segments =    []
		self._rowIndex =    0
		self._columnIndex = 0
		table.Visit(self)

		if len(self._widths) == 0 or len(self._segments) == 0:
			return ""

		lines = []
		for rowIndex, segments in enumerate(self._segments):
			lines.append(f"{self._separator.join(segment for _, segment in sorted(segments)).rstrip()}\n")
			if self._headerRule is not None and rowIndex + 1 == self._headerRows:
				width = sum(self._widths) + len(self._separator) * (len(self._widths) - 1)
				lines.append(f"{self._headerRule * width}\n")

		return "".join(lines)

	def VisitTable(self, table: Table) -> None:
		"""
		Count the header rows, and compute the width of each column.

		:param table: The table.
		"""
		if table.ColumnCount == 0 or (rowCount := table.RowCount) == 0:
			return

		self._widths =   _GridCanvas.ComputeWidths(table, len(self._separator))
		self._segments = [[] for _ in range(rowCount)]
		for rowGroup in table._rowGroups:
			if rowGroup._kind is not GroupKind.Header:
				break

			self._headerRows += len(rowGroup._rows)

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
		Write a cell's text, padded by the cell's horizontal alignment, in the row chosen by its vertical alignment.

		The other rows of a cell spanning several rows get blanks at its columns.

		:param cell:        The cell.
		:raises ValueError: If the text of the cell has a line break.
		"""
		text = "" if cell._value is None else str(cell._value)
		if "\n" in text:
			ex = ValueError("Text of a cell has a line break.")
			ex.add_note(f"Got text '{text}'.")
			raise ex

		columnIndex = self._columnIndex
		columnSpan =  cell._columnSpan
		rowSpan =     cell._rowSpan
		width =       sum(self._widths[columnIndex:columnIndex + columnSpan]) + len(self._separator) * (columnSpan - 1)
		padding =     self._FORMATS[cell.HorizontalAlignment]

		vertical = cell.VerticalAlignment
		if vertical is VerticalAlignment.Bottom:
			textRow = rowSpan - 1
		elif vertical is VerticalAlignment.Center:
			textRow = (rowSpan - 1) // 2
		else:
			textRow = 0

		for spanRow in range(rowSpan):
			segment = f"{text:{padding}{width}}" if spanRow == textRow else " " * width
			self._segments[self._rowIndex + spanRow].append((columnIndex, segment))

		self._columnIndex += 1

	def VisitSpannedCell(self, cell: SpannedCell) -> None:
		"""
		Skip a position covered by the span of another cell: the anchor wrote the span.

		:param cell: The spanned cell.
		"""
		self._columnIndex += 1
