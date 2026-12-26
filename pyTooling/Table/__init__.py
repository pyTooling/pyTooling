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
A **table** data structure for Python: rows and columns, whose cells hold values of any type.

A :class:`Table` holds an ordered list of row groups (:class:`RowGroup`) and an ordered list of column groups
(:class:`ColumnGroup`). Each group is a header, a body or a footer (:class:`GroupKind`). A row group holds rows
(:class:`Row`), a column group holds columns (:class:`Column`). A row holds one cell (:class:`Cell`) per column of its
table, in the order of the columns. A column holds the same cells: one per row of its table, in the order of the rows.
A cell can span several columns and rows; the positions it covers hold a :class:`SpannedCell`.

All elements carry a value of any type and arbitrary key-value-pairs. A :class:`Visitor` walks a table, e.g. a renderer
of :mod:`pyTooling.Table.Markdown` or :mod:`pyTooling.Table.ReST`.

.. hint::

   See :ref:`high-level help <STRUCT/Table>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Tree`
      |rarr| A tree data structure.
   :mod:`pyTooling.Graph`
      |rarr| A graph data structure.
"""
from __future__             import annotations

from enum                   import Enum
from pathlib                import Path
from typing                 import TYPE_CHECKING, Any, Callable, Generator, Hashable, Iterable, Mapping, \
                                   Optional as Nullable

from pyTooling.Common       import getFullyQualifiedName
from pyTooling.DataModel    import KeyValuePairsMixin, Predicate
from pyTooling.Decorators   import export, readonly
from pyTooling.Exceptions   import AlreadyInHierarchyError, DuplicateElementError, EmptyError, NotAChildError, \
                                   ToolingException
from pyTooling.MetaClasses  import ExtendedType, abstractclass

if TYPE_CHECKING:  # pragma: no cover
	from pyTooling.Table.CSV  import Dialect
	from pyTooling.Table.JSON import JSONDialect


@export
class TableError(ToolingException):
	"""Base-exception of all exceptions raised by :mod:`pyTooling.Table`."""


@export
class AlreadyAttachedError(TableError, AlreadyInHierarchyError):
	"""
	The exception is raised when an element is attached to an element, but it's attached to another element already.

	For example, a row added to a row group, while another row group holds it.
	"""


@export
class NotAttachedError(TableError, NotAChildError):
	"""
	The exception is raised when an element is detached from or looked up in an element, to which it isn't attached.

	For example, a row removed from a row group, which doesn't hold it.
	"""


@export
class CellCountError(TableError):
	"""
	The exception is raised when a row has not one cell per column of its table, or a column not one cell per row.
	"""


@export
class SpanError(TableError):
	"""
	The exception is raised when a cell's span leaves its table or its row group, or covers a cell of another span or a
	cell with a value.
	"""


@export
class EmptyTableError(TableError, EmptyError):
	"""The exception is raised when an operation needs a row of a table, but the table has none."""


@export
class DuplicateRowError(TableError, DuplicateElementError):
	"""The exception is raised when a row's ID is the ID of another row of the same table."""

	_rowID: Hashable  #: ID of the rejected row.

	def __init__(self, message: str, /, *, rowID: Hashable) -> None:
		"""
		Initializes the exception with the ID of the rejected row.

		:param message: The exception's message.
		:param rowID:   The ID of the rejected row.
		"""
		super().__init__(message)
		self._rowID = rowID

	@readonly
	def RowID(self) -> Hashable:
		"""
		Read-only property to access the ID of the rejected row (:attr:`_rowID`).

		:returns: The row's ID.
		"""
		return self._rowID


@export
class DuplicateColumnError(TableError, DuplicateElementError):
	"""The exception is raised when a column's ID is the ID of another column of the same table."""

	_columnID: Hashable  #: ID of the rejected column.

	def __init__(self, message: str, /, *, columnID: Hashable) -> None:
		"""
		Initializes the exception with the ID of the rejected column.

		:param message:  The exception's message.
		:param columnID: The ID of the rejected column.
		"""
		super().__init__(message)
		self._columnID = columnID

	@readonly
	def ColumnID(self) -> Hashable:
		"""
		Read-only property to access the ID of the rejected column (:attr:`_columnID`).

		:returns: The column's ID.
		"""
		return self._columnID


@export
class GroupKind(Enum):
	"""
	Kind of a row group or a column group: the role of its rows or columns.

	The kind doesn't decide the position: a table orders its groups as they were added.
	"""
	Header = 0  #: Rows or columns holding titles, e.g. the column titles at the top.
	Body =   1  #: Rows or columns holding the data.
	Footer = 2  #: Rows or columns summarizing the data, e.g. a sum at the bottom.


@export
class HorizontalAlignment(Enum):
	"""Horizontal alignment of a value in its cell."""

	Left =   0  #: The value starts at the cell's left border.
	Center = 1  #: The value is centered between the cell's left and right border.
	Right =  2  #: The value ends at the cell's right border.


@export
class VerticalAlignment(Enum):
	"""Vertical alignment of a value in its cell."""

	Top =    0  #: The value is in the cell's top line.
	Center = 1  #: The value is in the cell's middle line.
	Bottom = 2  #: The value is in the cell's bottom line.


_HorizontalAlignment = HorizontalAlignment
"""Alias of :class:`HorizontalAlignment` for annotations in a class with a property named ``HorizontalAlignment``."""

_VerticalAlignment = VerticalAlignment
"""Alias of :class:`VerticalAlignment` for annotations in a class with a property named ``VerticalAlignment``."""


@export
class AlignmentMixin(metaclass=ExtendedType, mixin=True, expects=("_AlignmentParents", )):
	"""
	Mixin-class adding a horizontal and a vertical alignment to cells, rows, columns and tables.

	An alignment of ``None`` means the element has none of its own: the properties :attr:`HorizontalAlignment` and
	:attr:`VerticalAlignment` look it up in the elements holding it. The class using this mixin names these elements by
	a method ``_AlignmentParents()`` (``expects``), returning them in the order of the lookup:

	* a cell: its row, its column and its table;
	* a row and a column: its table;
	* a table: none.
	"""

	_horizontalAlignment: Nullable[_HorizontalAlignment]  #: Horizontal alignment of the element, or ``None``.
	_verticalAlignment:   Nullable[_VerticalAlignment]    #: Vertical alignment of the element, or ``None``.

	def __init__(
		self,
		horizontalAlignment: Nullable[_HorizontalAlignment],
		verticalAlignment:   Nullable[_VerticalAlignment]
	) -> None:
		"""
		Initializes the horizontal and the vertical alignment.

		:param horizontalAlignment: Horizontal alignment of the element, or ``None`` to look it up.
		:param verticalAlignment:   Vertical alignment of the element, or ``None`` to look it up.
		:raises TypeError:          If parameter 'horizontalAlignment' is not of type :class:`HorizontalAlignment`.
		:raises TypeError:          If parameter 'verticalAlignment' is not of type :class:`VerticalAlignment`.
		"""
		if horizontalAlignment is not None and not isinstance(horizontalAlignment, HorizontalAlignment):
			ex = TypeError("Parameter 'horizontalAlignment' is not of type 'HorizontalAlignment'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(horizontalAlignment)}'.")
			raise ex

		if verticalAlignment is not None and not isinstance(verticalAlignment, VerticalAlignment):
			ex = TypeError("Parameter 'verticalAlignment' is not of type 'VerticalAlignment'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(verticalAlignment)}'.")
			raise ex

		self._horizontalAlignment = horizontalAlignment
		self._verticalAlignment =   verticalAlignment

	@property
	def HorizontalAlignment(self) -> Nullable[_HorizontalAlignment]:
		"""
		Property to access the horizontal alignment of the element (:attr:`_horizontalAlignment`).

		An element without an alignment of its own (``None``) takes the alignment of the first element holding it, which
		has one (:meth:`_AlignmentParents`): a cell its row's, else its column's, else its table's; a row and a column
		their table's. A table is held by no element, so ``None`` is a valid alignment of a table. Assigning ``None``
		removes the element's own alignment.

		:returns:          The element's horizontal alignment, else the inherited one, else ``None``.
		:raises TypeError: If the assigned alignment is not of type :class:`HorizontalAlignment`.
		"""
		if (alignment := self._horizontalAlignment) is not None:
			return alignment

		for element in self._AlignmentParents():
			if element is not None and (alignment := element._horizontalAlignment) is not None:
				return alignment

		return None

	@HorizontalAlignment.setter
	def HorizontalAlignment(self, alignment: Nullable[_HorizontalAlignment]) -> None:
		if alignment is not None and not isinstance(alignment, HorizontalAlignment):
			ex = TypeError("Parameter 'alignment' is not of type 'HorizontalAlignment'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(alignment)}'.")
			raise ex

		self._horizontalAlignment = alignment

	@property
	def VerticalAlignment(self) -> Nullable[_VerticalAlignment]:
		"""
		Property to access the vertical alignment of the element (:attr:`_verticalAlignment`).

		An element without an alignment of its own (``None``) takes the alignment of the first element holding it, which
		has one (:meth:`_AlignmentParents`): a cell its row's, else its column's, else its table's; a row and a column
		their table's. A table is held by no element, so ``None`` is a valid alignment of a table. Assigning ``None``
		removes the element's own alignment.

		:returns:          The element's vertical alignment, else the inherited one, else ``None``.
		:raises TypeError: If the assigned alignment is not of type :class:`VerticalAlignment`.
		"""
		if (alignment := self._verticalAlignment) is not None:
			return alignment

		for element in self._AlignmentParents():
			if element is not None and (alignment := element._verticalAlignment) is not None:
				return alignment

		return None

	@VerticalAlignment.setter
	def VerticalAlignment(self, alignment: Nullable[_VerticalAlignment]) -> None:
		if alignment is not None and not isinstance(alignment, VerticalAlignment):
			ex = TypeError("Parameter 'alignment' is not of type 'VerticalAlignment'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(alignment)}'.")
			raise ex

		self._verticalAlignment = alignment


@export
class Base(KeyValuePairsMixin, metaclass=ExtendedType, slots=True):
	"""
	Base-class of all table elements: tables, groups, rows, columns and cells.

	Every element carries a value of any type and arbitrary key-value-pairs: :pycode:`cell["format"] = "bold"`. The
	element's dunder methods serve the key-value-pairs.
	"""

	_value: Nullable[Any]  #: Any value attached to the element, or ``None``.

	def __init__(self, value: Nullable[Any] = None, keyValuePairs: Nullable[Mapping[Hashable, Any]] = None) -> None:
		"""
		Initializes the value and the key-value-pairs of an element.

		:param value:         Optional, any value attached to the element. Default: ``None``.
		:param keyValuePairs: Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:raises TypeError:    If parameter 'keyValuePairs' is not a mapping.
		"""
		super().__init__(keyValuePairs)

		self._value = value

	@property
	def Value(self) -> Nullable[Any]:
		"""
		Property to access the value attached to the element (:attr:`_value`).

		:returns: The value, or ``None`` if none is attached.
		"""
		return self._value

	@Value.setter
	def Value(self, value: Nullable[Any]) -> None:
		self._value = value


@export
class Cell(Base, AlignmentMixin):
	"""
	A cell of a table: the value at a row and a column.

	A cell belongs to a row (:attr:`Parent`) and, in a table, to a column (:attr:`Column`). It's given to a row or a
	column by their constructors.

	In a table, a cell can span several columns and rows (:meth:`SetSpan`). A cell without an alignment of its own takes
	the alignment of its row, its column or its table.
	"""

	_parent:     Nullable[Row]     #: Row holding the cell, or ``None``.
	_column:     Nullable[Column]  #: Column holding the cell, or ``None``.
	_root:       Nullable[Table]   #: Table holding the cell, or ``None``.
	_columnSpan: int               #: Number of columns the cell spans, ``1`` for its own column.
	_rowSpan:    int               #: Number of rows the cell spans, ``1`` for its own row.

	def __init__(
		self,
		value:               Nullable[Any]                    = None,
		horizontalAlignment: Nullable[HorizontalAlignment]    = None,
		verticalAlignment:   Nullable[VerticalAlignment]      = None,
		keyValuePairs:       Nullable[Mapping[Hashable, Any]] = None
	) -> None:
		"""
		Initializes a cell, which belongs to no row and no column yet.

		:param value:               Optional, the cell's value. Default: ``None``.
		:param horizontalAlignment: Optional, horizontal alignment of the cell's value. Default: ``None``, look it up.
		:param verticalAlignment:   Optional, vertical alignment of the cell's value. Default: ``None``, look it up.
		:param keyValuePairs:       Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:raises TypeError:          If parameter 'horizontalAlignment' is not of type :class:`HorizontalAlignment`.
		:raises TypeError:          If parameter 'verticalAlignment' is not of type :class:`VerticalAlignment`.
		:raises TypeError:          If parameter 'keyValuePairs' is not a mapping.
		"""
		super().__init__(value, keyValuePairs)
		AlignmentMixin.__init__(self, horizontalAlignment, verticalAlignment)

		self._parent =     None
		self._column =     None
		self._root =       None
		self._columnSpan = 1
		self._rowSpan =    1

	def _AlignmentParents(self) -> tuple[Nullable[AlignmentMixin], ...]:
		"""
		Return the elements to look an alignment up in, if the cell has none of its own: its row, its column and its table.

		:returns: A 3-tuple consisting of:

		          * The cell's row, or ``None``, if it belongs to none.
		          * The cell's column, or ``None``, if it belongs to none.
		          * The cell's table, or ``None``, if it belongs to none.
		"""
		return (self._parent, self._column, self._root)

	@readonly
	def Parent(self) -> Nullable[Row]:
		"""
		Read-only property to access the row holding the cell (:attr:`_parent`).

		:returns: The row, or ``None`` if the cell belongs to no row.
		"""
		return self._parent

	@readonly
	def Column(self) -> Nullable[Column]:
		"""
		Read-only property to access the column holding the cell (:attr:`_column`).

		:returns: The column, or ``None`` if the cell belongs to no column.
		"""
		return self._column

	@readonly
	def Root(self) -> Nullable[Table]:
		"""
		Read-only property to access the table holding the cell (:attr:`_root`).

		:returns: The table, or ``None`` if the cell belongs to no table.
		"""
		return self._root

	@readonly
	def Length(self) -> int:
		"""
		Read-only property to return the length of the cell's value: :pycode:`len(value)`.

		A text's length is its number of characters.

		:returns:          The length of the value, or ``0`` if the cell has no value.
		:raises TypeError: If the value has no length.
		"""
		if self._value is None:
			return 0

		return len(self._value)

	@property
	def ColumnSpan(self) -> int:
		"""
		Property to access the number of columns the cell spans (:attr:`_columnSpan`).

		Assigning a number of columns calls :meth:`SetSpan` with the cell's row span.

		:returns:           Number of columns, ``1`` for the cell's own column.
		:raises ValueError: If the assigned span is None.
		:raises TypeError:  If the assigned span is not of type :class:`int`.
		:raises ValueError: If the assigned span isn't positive.
		:raises SpanError:  If the cell belongs to no table.
		:raises SpanError:  If the span leaves the table.
		:raises SpanError:  If the span covers a cell of another span.
		:raises SpanError:  If the span covers a cell with a value or key-value-pairs.
		"""
		return self._columnSpan

	@ColumnSpan.setter
	def ColumnSpan(self, columnSpan: int) -> None:
		self.SetSpan(columnSpan, self._rowSpan)

	@property
	def RowSpan(self) -> int:
		"""
		Property to access the number of rows the cell spans (:attr:`_rowSpan`).

		Assigning a number of rows calls :meth:`SetSpan` with the cell's column span.

		:returns:           Number of rows, ``1`` for the cell's own row.
		:raises ValueError: If the assigned span is None.
		:raises TypeError:  If the assigned span is not of type :class:`int`.
		:raises ValueError: If the assigned span isn't positive.
		:raises SpanError:  If the cell belongs to no table.
		:raises SpanError:  If the span leaves the row group of the cell's row.
		:raises SpanError:  If the span covers a cell of another span.
		:raises SpanError:  If the span covers a cell with a value or key-value-pairs.
		"""
		return self._rowSpan

	@RowSpan.setter
	def RowSpan(self, rowSpan: int) -> None:
		self.SetSpan(self._columnSpan, rowSpan)

	def SetSpan(self, columnSpan: int, rowSpan: int) -> None:
		"""
		Set the number of columns and rows the cell spans.

		The cell is the anchor of its span: the top-left cell. The other positions of the span hold a :class:`SpannedCell`
		referencing the anchor. A position the span covers no longer gets a new cell without a value. A span of one column
		and one row is the cell's own position.

		A span crosses column groups, but not row groups. A covered cell must have no value and no key-value-pairs, so
		no data is dropped; it's replaced by a :class:`SpannedCell`.

		:param columnSpan:  Number of columns, ``1`` for the cell's own column.
		:param rowSpan:     Number of rows, ``1`` for the cell's own row.
		:raises ValueError: If parameter 'columnSpan' is None.
		:raises TypeError:  If parameter 'columnSpan' is not of type :class:`int`.
		:raises ValueError: If parameter 'columnSpan' isn't positive.
		:raises SpanError:  If parameter 'columnSpan' leaves the table.
		:raises ValueError: If parameter 'rowSpan' is None.
		:raises TypeError:  If parameter 'rowSpan' is not of type :class:`int`.
		:raises ValueError: If parameter 'rowSpan' isn't positive.
		:raises SpanError:  If parameter 'rowSpan' leaves the row group of the cell's row.
		:raises SpanError:  If the cell belongs to no table.
		:raises SpanError:  If the span covers a cell of another span.
		:raises SpanError:  If the span covers a cell with a value or key-value-pairs.
		"""
		for name, span in (
			("columnSpan", columnSpan),
			("rowSpan",    rowSpan)
		):
			if span is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(span, int):
				ex = TypeError(f"Parameter '{name}' is not of type 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(span)}'.")
				raise ex
			elif span < 1:
				ex = ValueError(f"Parameter '{name}' isn't positive.")
				ex.add_note(f"Got value '{span}'.")
				raise ex

		table = self._root
		if table is None:
			if columnSpan > 1 or rowSpan > 1:
				raise SpanError("Cell belongs to no table, so it can't span several columns or rows.")

			return

		rows =        table.Rows
		rowGroup =    self._parent._parent
		rowIndex =    rows.index(self._parent)
		columnIndex = self._parent._cells.index(self)
		if columnIndex + columnSpan > (columnCount := len(self._parent._cells)):
			ex = SpanError(f"Span of {columnSpan} columns leaves the table.")
			ex.add_note(f"Got the cell in column {columnIndex} of {columnCount} columns.")
			raise ex from ValueError("Parameter 'columnSpan' is too large.")
		elif (groupIndex := rowGroup._rows.index(self._parent)) + rowSpan > (rowCount := len(rowGroup._rows)):
			ex = SpanError(f"Span of {rowSpan} rows leaves the row group.")
			ex.add_note(f"Got the cell in row {groupIndex} of {rowCount} rows of its row group.")
			raise ex from ValueError("Parameter 'rowSpan' is too large.")

		for row in rows[rowIndex:rowIndex + rowSpan]:
			for cell in row._cells[columnIndex:columnIndex + columnSpan]:
				if cell is self:
					continue
				elif isinstance(cell, SpannedCell):
					if cell._anchor is not self:
						ex = SpanError("Span covers a cell of another span.")
						ex.add_note(f"Got a cell spanned by {cell._anchor!r}.")
						raise ex from ValueError("Parameters 'columnSpan' and 'rowSpan' cover a cell of another span.")
				elif cell._columnSpan > 1 or cell._rowSpan > 1:
					ex = SpanError("Span covers a cell of another span.")
					ex.add_note(f"Got {cell!r} spanning {cell._columnSpan} columns and {cell._rowSpan} rows.")
					raise ex from ValueError("Parameters 'columnSpan' and 'rowSpan' cover a cell of another span.")
				elif cell._value is not None or len(cell._dict) > 0:
					ex = SpanError("Span covers a cell with a value or key-value-pairs.")
					ex.add_note(f"Got {cell!r} with value '{cell._value}'.")
					raise ex from ValueError("Parameters 'columnSpan' and 'rowSpan' cover a cell with a value.")

		table._Respan(self, rows, rowIndex, columnIndex, columnSpan, rowSpan)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this cell with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitCell(self)
		visitor.DepartCell(self)


@export
class SpannedCell(Cell):
	"""
	A position of a table covered by the span of another cell: its anchor.

	A table creates spanned cells, when a cell's span is set (:meth:`Cell.SetSpan`). A spanned cell has no value of its
	own and no span; a renderer writes the anchor's value and leaves the spanned cells out or empty.
	"""

	_anchor: Cell  #: Cell spanning this position.

	def __init__(self, anchor: Cell) -> None:
		"""
		Initializes a spanned cell referencing its anchor.

		:param anchor:      The cell spanning this position.
		:raises ValueError: If parameter 'anchor' is None.
		:raises TypeError:  If parameter 'anchor' is not of type :class:`Cell`.
		"""
		super().__init__()

		if anchor is None:
			raise ValueError("Parameter 'anchor' is None.")
		elif not isinstance(anchor, Cell):
			ex = TypeError("Parameter 'anchor' is not of type 'Cell'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(anchor)}'.")
			raise ex

		self._anchor = anchor

	@readonly
	def Anchor(self) -> Cell:
		"""
		Read-only property to access the cell spanning this position (:attr:`_anchor`).

		:returns: The anchor: the top-left cell of the span.
		"""
		return self._anchor

	@readonly
	def HorizontalAlignment(self) -> Nullable[HorizontalAlignment]:
		"""
		Read-only property to access the horizontal alignment of the anchor (:attr:`_anchor`).

		A spanned cell has no alignment of its own.

		:returns: The anchor's horizontal alignment, looked up like :attr:`AlignmentMixin.HorizontalAlignment`.
		"""
		return self._anchor.HorizontalAlignment

	@readonly
	def VerticalAlignment(self) -> Nullable[VerticalAlignment]:
		"""
		Read-only property to access the vertical alignment of the anchor (:attr:`_anchor`).

		A spanned cell has no alignment of its own.

		:returns: The anchor's vertical alignment, looked up like :attr:`AlignmentMixin.VerticalAlignment`.
		"""
		return self._anchor.VerticalAlignment

	def SetSpan(self, columnSpan: int, rowSpan: int) -> None:
		"""
		Raise always, because a spanned cell is a position of its anchor's span.

		:param columnSpan: Number of columns.
		:param rowSpan:    Number of rows.
		:raises SpanError: Always, because a spanned cell has no span of its own. |br|
		                   Set the span of its anchor.
		"""
		ex = SpanError("Spanned cell has no span of its own.")
		ex.add_note("Set the span of its anchor.")
		raise ex

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this spanned cell with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitSpannedCell(self)
		visitor.DepartSpannedCell(self)


@export
class BaseWithCells(Base, AlignmentMixin):
	"""
	Base-class of rows and columns: an ID, an alignment and a sequence of cells.

	A row's cells are in the order of the columns, a column's cells in the order of the rows. In a table, a row and a
	column share the cell at their crossing.
	"""

	_id:    Nullable[Hashable]  #: ID of the row or column, unique within its table, or ``None``.
	_root:  Nullable[Table]     #: Table holding the row or column, or ``None``.
	_cells: list[Cell]          #: Cells of the row or column.

	def __init__(
		self,
		cells:               Nullable[Iterable[Cell]],
		value:               Nullable[Any],
		horizontalAlignment: Nullable[HorizontalAlignment],
		verticalAlignment:   Nullable[VerticalAlignment],
		keyValuePairs:       Nullable[Mapping[Hashable, Any]]
	) -> None:
		"""
		Initializes the cells, the value, the alignment and the key-value-pairs of a row or column.

		The cells must belong to no row and no column. They are checked and stored here; the derived class sets their
		owner as its last step, so a failing check of that class leaves them free.

		:param cells:                 The cells of the row or column, or ``None``.
		:param value:                 Any value attached to the row or column, or ``None``.
		:param horizontalAlignment:   Horizontal alignment of the row or column, or ``None`` to look it up.
		:param verticalAlignment:     Vertical alignment of the row or column, or ``None`` to look it up.
		:param keyValuePairs:         Mapping (dictionary) of key-value-pairs, or ``None``.
		:raises TypeError:            If parameter 'cells' is not iterable.
		:raises ValueError:           If an element of parameter 'cells' is None.
		:raises TypeError:            If an element of parameter 'cells' is not of type :class:`Cell`.
		:raises AlreadyAttachedError: If an element of parameter 'cells' belongs to a row or a column.
		:raises ValueError:           If an element of parameter 'cells' is given twice.
		:raises TypeError:            If parameter 'horizontalAlignment' is not of type :class:`HorizontalAlignment`.
		:raises TypeError:            If parameter 'verticalAlignment' is not of type :class:`VerticalAlignment`.
		:raises TypeError:            If parameter 'keyValuePairs' is not a mapping.
		"""
		super().__init__(value, keyValuePairs)
		AlignmentMixin.__init__(self, horizontalAlignment, verticalAlignment)

		if cells is not None and not isinstance(cells, Iterable):
			ex = TypeError("Parameter 'cells' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(cells)}'.")
			raise ex

		self._root =  None
		self._cells = cellList = []

		if cells is None:
			return

		givenCells = set()
		for cell in cells:
			if cell is None:
				raise ValueError("An element of parameter 'cells' is None.")
			elif not isinstance(cell, Cell):
				ex = TypeError("An element of parameter 'cells' is not of type 'Cell'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(cell)}'.")
				raise ex
			elif cell._parent is not None or cell._column is not None:
				ex = AlreadyAttachedError("Cell belongs to a row or a column already.")
				ex.add_note(f"Got {cell!r} of row {cell._parent!r} and column {cell._column!r}.")
				raise ex from ValueError("An element of parameter 'cells' belongs to a row or a column.")
			elif cell in givenCells:
				ex = ValueError("An element of parameter 'cells' is given twice.")
				ex.add_note(f"Got {cell!r}.")
				raise ex

			givenCells.add(cell)
			cellList.append(cell)

	@readonly
	def ID(self) -> Nullable[Hashable]:
		"""
		Read-only property to access the ID of the row or column (:attr:`_id`).

		:returns: ID of the row or column, unique within its table, or ``None``.
		"""
		return self._id

	@readonly
	def Root(self) -> Nullable[Table]:
		"""
		Read-only property to access the table holding the row or column (:attr:`_root`).

		:returns: The table, or ``None`` if the row or column belongs to no table.
		"""
		return self._root

	def _AlignmentParents(self) -> tuple[Nullable[AlignmentMixin], ...]:
		"""
		Return the elements to look an alignment up in, if the row or column has none of its own: its table.

		:returns: A 1-tuple consisting of:

		          * The table, or ``None``, if the row or column belongs to no table.
		"""
		return (self._root, )

	@readonly
	def Cells(self) -> tuple[Cell, ...]:
		"""
		Read-only property to return the cells of the row or column.

		:returns: A tuple containing the cells: of a row in the order of the columns, of a column in the order of the rows.
		"""
		return tuple(self._cells)

	@readonly
	def CellCount(self) -> int:
		"""
		Read-only property to return the number of cells of the row or column.

		:returns: Number of cells.
		"""
		return len(self._cells)


@export
class Row(BaseWithCells):
	"""
	A row of a table: one cell per column of its table, in the order of the columns.

	A row belongs to a row group (:attr:`Parent`). Its ID is unique within its table.
	"""

	_parent: Nullable[RowGroup]  #: Row group holding the row, or ``None``.

	def __init__(
		self,
		cells:               Nullable[Iterable[Cell]]         = None,
		rowID:               Nullable[Hashable]               = None,
		value:               Nullable[Any]                    = None,
		horizontalAlignment: Nullable[HorizontalAlignment]    = None,
		verticalAlignment:   Nullable[VerticalAlignment]      = None,
		keyValuePairs:       Nullable[Mapping[Hashable, Any]] = None,
		*,
		parent:              Nullable[RowGroup]               = None
	) -> None:
		"""
		Initializes a row, and adds it to a row group, if a parent is given.

		:param cells:                 Optional, the row's cells, one per column of its table. Default: ``None``.
		:param rowID:                 Optional, ID of the row, unique within its table. Default: ``None``.
		:param value:                 Optional, any value attached to the row. Default: ``None``.
		:param horizontalAlignment:   Optional, horizontal alignment of the row's cells. Default: ``None``, look it up.
		:param verticalAlignment:     Optional, vertical alignment of the row's cells. Default: ``None``, look it up.
		:param keyValuePairs:         Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:                Optional, the row group the row is added to. Default: ``None``.
		:raises TypeError:            If parameter 'cells' is not iterable.
		:raises ValueError:           If an element of parameter 'cells' is None.
		:raises TypeError:            If an element of parameter 'cells' is not of type :class:`Cell`.
		:raises AlreadyAttachedError: If an element of parameter 'cells' belongs to a row or a column.
		:raises ValueError:           If an element of parameter 'cells' is given twice.
		:raises TypeError:            If parameter 'rowID' is not hashable.
		:raises TypeError:            If parameter 'horizontalAlignment' is not of type :class:`HorizontalAlignment`.
		:raises TypeError:            If parameter 'verticalAlignment' is not of type :class:`VerticalAlignment`.
		:raises TypeError:            If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:            If parameter 'parent' is not of type :class:`RowGroup`.
		:raises CellCountError:       If the row has not one cell per column of the parent's table.
		:raises DuplicateRowError:    If the parent's table has a row with that ID already.
		"""
		super().__init__(cells, value, horizontalAlignment, verticalAlignment, keyValuePairs)

		if rowID is not None and not isinstance(rowID, Hashable):
			ex = TypeError("Parameter 'rowID' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rowID)}'.")
			raise ex

		if parent is not None and not isinstance(parent, RowGroup):
			ex = TypeError("Parameter 'parent' is not of type 'RowGroup'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
			raise ex

		self._id =     rowID
		self._parent = None

		if parent is not None:
			parent.AddRow(self)

		for cell in self._cells:
			cell._parent = self

	@readonly
	def Parent(self) -> Nullable[RowGroup]:
		"""
		Read-only property to access the row group holding the row (:attr:`_parent`).

		:returns: The row group, or ``None`` if the row belongs to no row group.
		"""
		return self._parent

	@readonly
	def Length(self) -> int:
		"""
		Read-only property to return the sum of the lengths of the row's cells.

		:returns:          The total length of the row's values.
		:raises TypeError: If a value has no length.
		"""
		return sum(cell.Length for cell in self._cells)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this row and its cells with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitRow(self)
		for cell in self._cells:
			cell.Visit(visitor)
		visitor.DepartRow(self)


@export
class Column(BaseWithCells):
	"""
	A column of a table: one cell per row of its table, in the order of the rows.

	A column belongs to a column group (:attr:`Parent`). Its ID is unique within its table.
	"""

	_parent: Nullable[ColumnGroup]  #: Column group holding the column, or ``None``.

	def __init__(
		self,
		cells:               Nullable[Iterable[Cell]]         = None,
		columnID:            Nullable[Hashable]               = None,
		value:               Nullable[Any]                    = None,
		horizontalAlignment: Nullable[HorizontalAlignment]    = None,
		verticalAlignment:   Nullable[VerticalAlignment]      = None,
		keyValuePairs:       Nullable[Mapping[Hashable, Any]] = None,
		*,
		parent:              Nullable[ColumnGroup]            = None
	) -> None:
		"""
		Initializes a column, and adds it to a column group, if a parent is given.

		:param cells:                 Optional, the column's cells, one per row of its table. Default: ``None``.
		:param columnID:              Optional, ID of the column, unique within its table. Default: ``None``.
		:param value:                 Optional, any value attached to the column. Default: ``None``.
		:param horizontalAlignment:   Optional, horizontal alignment of the column's cells. Default: ``None``, look it up.
		:param verticalAlignment:     Optional, vertical alignment of the column's cells. Default: ``None``, look it up.
		:param keyValuePairs:         Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:                Optional, the column group the column is added to. Default: ``None``.
		:raises TypeError:            If parameter 'cells' is not iterable.
		:raises ValueError:           If an element of parameter 'cells' is None.
		:raises TypeError:            If an element of parameter 'cells' is not of type :class:`Cell`.
		:raises AlreadyAttachedError: If an element of parameter 'cells' belongs to a row or a column.
		:raises ValueError:           If an element of parameter 'cells' is given twice.
		:raises TypeError:            If parameter 'columnID' is not hashable.
		:raises TypeError:            If parameter 'horizontalAlignment' is not of type :class:`HorizontalAlignment`.
		:raises TypeError:            If parameter 'verticalAlignment' is not of type :class:`VerticalAlignment`.
		:raises TypeError:            If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:            If parameter 'parent' is not of type :class:`ColumnGroup`.
		:raises CellCountError:       If the column has not one cell per row of the parent's table.
		:raises DuplicateColumnError: If the parent's table has a column with that ID already.
		"""
		super().__init__(cells, value, horizontalAlignment, verticalAlignment, keyValuePairs)

		if columnID is not None and not isinstance(columnID, Hashable):
			ex = TypeError("Parameter 'columnID' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(columnID)}'.")
			raise ex

		if parent is not None and not isinstance(parent, ColumnGroup):
			ex = TypeError("Parameter 'parent' is not of type 'ColumnGroup'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
			raise ex

		self._id =     columnID
		self._parent = None

		if parent is not None:
			parent.AddColumn(self)

		for cell in self._cells:
			cell._column = self

	@readonly
	def Parent(self) -> Nullable[ColumnGroup]:
		"""
		Read-only property to access the column group holding the column (:attr:`_parent`).

		:returns: The column group, or ``None`` if the column belongs to no column group.
		"""
		return self._parent

	@readonly
	def MinLength(self) -> int:
		"""
		Read-only property to return the smallest length of the column's cells.

		Cells spanning several columns and spanned cells are left out.

		:returns:          The smallest length of the column's values, or ``0`` if the column has no such cells.
		:raises TypeError: If a value has no length.
		"""
		return min(
			(cell.Length for cell in self._cells if cell._columnSpan == 1 and not isinstance(cell, SpannedCell)),
			default=0
		)

	@readonly
	def MaxLength(self) -> int:
		"""
		Read-only property to return the largest length of the column's cells.

		E.g. a renderer makes the column as wide as its largest value. Cells spanning several columns and spanned cells are
		left out.

		:returns:          The largest length of the column's values, or ``0`` if the column has no such cells.
		:raises TypeError: If a value has no length.
		"""
		return max(
			(cell.Length for cell in self._cells if cell._columnSpan == 1 and not isinstance(cell, SpannedCell)),
			default=0
		)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this column with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitColumn(self)
		visitor.DepartColumn(self)


@export
class BaseGroup(Base):
	"""
	Base-class of row groups and column groups: a kind and a table holding the group.
	"""

	_kind:   GroupKind        #: Kind of the group.
	_parent: Nullable[Table]  #: Table holding the group, or ``None``.

	def __init__(
		self,
		kind:          GroupKind,
		value:         Nullable[Any]                    = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> None:
		"""
		Initializes the kind, the value and the key-value-pairs of a group.

		:param kind:          Kind of the group.
		:param value:         Optional, any value attached to the group. Default: ``None``.
		:param keyValuePairs: Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:raises ValueError:   If parameter 'kind' is None.
		:raises TypeError:    If parameter 'kind' is not of type :class:`GroupKind`.
		:raises TypeError:    If parameter 'keyValuePairs' is not a mapping.
		"""
		super().__init__(value, keyValuePairs)

		if kind is None:
			raise ValueError("Parameter 'kind' is None.")
		elif not isinstance(kind, GroupKind):
			ex = TypeError("Parameter 'kind' is not of type 'GroupKind'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(kind)}'.")
			raise ex

		self._kind =   kind
		self._parent = None

	@readonly
	def Kind(self) -> GroupKind:
		"""
		Read-only property to access the group's kind (:attr:`_kind`).

		:returns: Kind of the group.
		"""
		return self._kind

	@readonly
	def Parent(self) -> Nullable[Table]:
		"""
		Read-only property to access the table holding the group (:attr:`_parent`).

		:returns: The table, or ``None`` if the group belongs to no table.
		"""
		return self._parent


@export
class RowGroup(BaseGroup):
	"""
	A group of rows of a table: a header, a body or a footer (:attr:`Kind`).

	A row group belongs to a table (:attr:`Parent`). A table orders its row groups from top to bottom.
	"""

	_rows: list[Row]  #: Rows of the row group, from top to bottom.

	def __init__(
		self,
		kind:          GroupKind,
		rows:          Nullable[Iterable[Row]]          = None,
		value:         Nullable[Any]                    = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		*,
		parent:        Nullable[Table]                  = None
	) -> None:
		"""
		Initializes a row group, and adds it to a table, if a parent is given.

		:param kind:                  Kind of the row group.
		:param rows:                  Optional, the row group's rows, from top to bottom. Default: ``None``.
		:param value:                 Optional, any value attached to the row group. Default: ``None``.
		:param keyValuePairs:         Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:                Optional, the table the row group is added to. Default: ``None``.
		:raises ValueError:           If parameter 'kind' is None.
		:raises TypeError:            If parameter 'kind' is not of type :class:`GroupKind`.
		:raises TypeError:            If parameter 'rows' is not iterable.
		:raises ValueError:           If an element of parameter 'rows' is None.
		:raises TypeError:            If an element of parameter 'rows' is not of type :class:`Row`.
		:raises AlreadyAttachedError: If an element of parameter 'rows' belongs to a row group.
		:raises ValueError:           If an element of parameter 'rows' is given twice.
		:raises TypeError:            If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:            If parameter 'parent' is not of type :class:`Table`.
		:raises CellCountError:       If a row has not one cell per column of the parent table.
		:raises DuplicateRowError:    If two rows have the same ID.
		:raises DuplicateRowError:    If the parent table has a row with the ID of a row already.
		"""
		super().__init__(kind, value, keyValuePairs)

		if rows is not None and not isinstance(rows, Iterable):
			ex = TypeError("Parameter 'rows' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rows)}'.")
			raise ex

		if parent is not None and not isinstance(parent, Table):
			ex = TypeError("Parameter 'parent' is not of type 'Table'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
			raise ex

		self._rows = rowList = []

		if rows is not None:
			givenRows = set()
			for row in rows:
				if row is None:
					raise ValueError("An element of parameter 'rows' is None.")
				elif not isinstance(row, Row):
					ex = TypeError("An element of parameter 'rows' is not of type 'Row'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(row)}'.")
					raise ex
				elif row._parent is not None:
					ex = AlreadyAttachedError("Row belongs to a row group already.")
					ex.add_note(f"Got {row!r} of row group {row._parent!r}.")
					raise ex from ValueError("An element of parameter 'rows' belongs to a row group.")
				elif row in givenRows:
					ex = ValueError("An element of parameter 'rows' is given twice.")
					ex.add_note(f"Got {row!r}.")
					raise ex

				givenRows.add(row)
				rowList.append(row)

		if parent is not None:
			parent.AddRowGroup(self)

		for row in rowList:
			row._parent = self

	@readonly
	def Rows(self) -> tuple[Row, ...]:
		"""
		Read-only property to return the row group's rows.

		:returns: A tuple containing the rows, from top to bottom.
		"""
		return tuple(self._rows)

	@readonly
	def RowCount(self) -> int:
		"""
		Read-only property to return the number of the row group's rows.

		:returns: Number of rows.
		"""
		return len(self._rows)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this row group and its rows with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitRowGroup(self)
		for row in self._rows:
			row.Visit(visitor)
		visitor.DepartRowGroup(self)

	def AddRow(self, row: Row) -> None:
		"""
		Add a row below the last row of the row group.

		In a table, each of the row's cells is added to the column at its position.

		:param row:                   The row to add.
		:raises ValueError:           If parameter 'row' is None.
		:raises TypeError:            If parameter 'row' is not of type :class:`Row`.
		:raises AlreadyAttachedError: If parameter 'row' belongs to a row group.
		:raises CellCountError:       If parameter 'row' has not one cell per column of the table.
		:raises DuplicateRowError:    If the table has a row with the ID of parameter 'row' already.
		"""
		self.InsertRow(len(self._rows), row)

	def InsertRow(self, index: int, row: Row) -> None:
		"""
		Insert a row at an index of the row group.

		The row at that index and the rows below it move down by one. In a table, each of the row's cells is added to the
		column at its position. A row inserted between two rows of a span enlarges the span: its cells at the span's
		columns are replaced by spanned cells.

		:param index:                 The index of the row in the row group, ``0`` for the top.
		:param row:                   The row to insert.
		:raises ValueError:           If parameter 'index' is None.
		:raises TypeError:            If parameter 'index' is not of type :class:`int`.
		:raises ValueError:           If parameter 'index' is out of range ``0`` to :attr:`RowCount`.
		:raises ValueError:           If parameter 'row' is None.
		:raises TypeError:            If parameter 'row' is not of type :class:`Row`.
		:raises AlreadyAttachedError: If parameter 'row' belongs to a row group.
		:raises CellCountError:       If parameter 'row' has not one cell per column of the table.
		:raises DuplicateRowError:    If the table has a row with the ID of parameter 'row' already.
		:raises SpanError:            If parameter 'row' is inserted into a span, and has a cell with a value or
		                              key-value-pairs at the span's columns.
		"""
		if index is None:
			raise ValueError("Parameter 'index' is None.")
		elif not isinstance(index, int):
			ex = TypeError("Parameter 'index' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
			raise ex
		elif not 0 <= index <= len(self._rows):
			ex = ValueError(f"Parameter 'index' is out of range 0..{len(self._rows)}.")
			ex.add_note(f"Got value '{index}'.")
			raise ex

		if row is None:
			raise ValueError("Parameter 'row' is None.")
		elif not isinstance(row, Row):
			ex = TypeError("Parameter 'row' is not of type 'Row'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(row)}'.")
			raise ex
		elif row._parent is not None:
			ex = AlreadyAttachedError("Row belongs to a row group already.")
			ex.add_note(f"Got {row!r} of row group {row._parent!r}.")
			raise ex from ValueError("Parameter 'row' belongs to a row group.")

		table = self._parent
		if table is not None:
			columnCount = table.ColumnCount
			if len(row._cells) != columnCount:
				ex = CellCountError(f"Row has {len(row._cells)} cells, but its table has {columnCount} columns.")
				ex.add_note(f"Got {row!r}.")
				raise ex from ValueError("Parameter 'row' has not one cell per column.")
			elif row._id is not None and row._id in table._rowsWithID:
				ex = DuplicateRowError(f"Table has a row with ID '{row._id}' already.", rowID=row._id)
				raise ex from ValueError("Parameter 'row' has the ID of another row.")

			spans = table._CrossingRowSpans(self, index)
			for anchor, columnIndex in spans:
				for cell in row._cells[columnIndex:columnIndex + anchor._columnSpan]:
					if cell._value is not None or len(cell._dict) > 0:
						ex = SpanError("Row is inserted into a span, but has a value at the span's columns.")
						ex.add_note(f"Got {cell!r} with value '{cell._value}' in the span of {anchor!r}.")
						raise ex from ValueError("Parameter 'row' has a value at the span's columns.")

		self._rows.insert(index, row)
		row._parent = self
		if table is not None:
			table._ConnectRow(row, table._RowIndex(self) + index)
			for anchor, columnIndex in spans:
				anchor._rowSpan += 1
				for spanColumnIndex in range(columnIndex, columnIndex + anchor._columnSpan):
					table._ReplaceCell(row, spanColumnIndex, SpannedCell(anchor))

	def AddRowBefore(self, row: Row, before: Row) -> None:
		"""
		Add a row above a row of the row group.

		:param row:                   The row to add.
		:param before:                The row of the row group, above which the row is added.
		:raises ValueError:           If parameter 'row' is None.
		:raises TypeError:            If parameter 'row' is not of type :class:`Row`.
		:raises AlreadyAttachedError: If parameter 'row' belongs to a row group.
		:raises CellCountError:       If parameter 'row' has not one cell per column of the table.
		:raises DuplicateRowError:    If the table has a row with the ID of parameter 'row' already.
		:raises ValueError:           If parameter 'before' is None.
		:raises TypeError:            If parameter 'before' is not of type :class:`Row`.
		:raises NotAttachedError:     If parameter 'before' isn't a row of this row group.
		"""
		if before is None:
			raise ValueError("Parameter 'before' is None.")
		elif not isinstance(before, Row):
			ex = TypeError("Parameter 'before' is not of type 'Row'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(before)}'.")
			raise ex
		elif before._parent is not self:
			ex = NotAttachedError("Row isn't a row of this row group.")
			ex.add_note(f"Got {before!r} of row group {before._parent!r}.")
			raise ex from ValueError("Parameter 'before' isn't a row of this row group.")

		self.InsertRow(self._rows.index(before), row)

	def AddRowAfter(self, row: Row, after: Row) -> None:
		"""
		Add a row below a row of the row group.

		:param row:                   The row to add.
		:param after:                 The row of the row group, below which the row is added.
		:raises ValueError:           If parameter 'row' is None.
		:raises TypeError:            If parameter 'row' is not of type :class:`Row`.
		:raises AlreadyAttachedError: If parameter 'row' belongs to a row group.
		:raises CellCountError:       If parameter 'row' has not one cell per column of the table.
		:raises DuplicateRowError:    If the table has a row with the ID of parameter 'row' already.
		:raises ValueError:           If parameter 'after' is None.
		:raises TypeError:            If parameter 'after' is not of type :class:`Row`.
		:raises NotAttachedError:     If parameter 'after' isn't a row of this row group.
		"""
		if after is None:
			raise ValueError("Parameter 'after' is None.")
		elif not isinstance(after, Row):
			ex = TypeError("Parameter 'after' is not of type 'Row'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(after)}'.")
			raise ex
		elif after._parent is not self:
			ex = NotAttachedError("Row isn't a row of this row group.")
			ex.add_note(f"Got {after!r} of row group {after._parent!r}.")
			raise ex from ValueError("Parameter 'after' isn't a row of this row group.")

		self.InsertRow(self._rows.index(after) + 1, row)

	def RemoveRow(self, row: Row) -> None:
		"""
		Remove a row from the row group.

		The row keeps its cells. In a table, each of the row's cells is removed from its column. A span, whose anchor is in
		the row, is removed: the anchor leaves with the row, the other positions of the span get cells without a value. A
		span covering the row from a row above shrinks by one row. The row leaves without spans: its cells at a span's
		positions are replaced by cells without a value.

		:param row:               The row to remove.
		:raises ValueError:       If parameter 'row' is None.
		:raises TypeError:        If parameter 'row' is not of type :class:`Row`.
		:raises NotAttachedError: If parameter 'row' isn't a row of this row group.
		"""
		if row is None:
			raise ValueError("Parameter 'row' is None.")
		elif not isinstance(row, Row):
			ex = TypeError("Parameter 'row' is not of type 'Row'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(row)}'.")
			raise ex
		elif row._parent is not self:
			ex = NotAttachedError("Row isn't a row of this row group.")
			ex.add_note(f"Got {row!r} of row group {row._parent!r}.")
			raise ex from ValueError("Parameter 'row' isn't a row of this row group.")

		index = self._rows.index(row)
		table = self._parent
		if table is not None:
			rowIndex = table._RowIndex(self) + index
			table._UnspanRows(rowIndex, 1)
			table._DisconnectRow(row, rowIndex)

		del self._rows[index]
		row._parent = None

	def DeleteRow(self, row: Row) -> None:
		"""
		Delete a row and its cells.

		The row is removed like :meth:`RemoveRow` does. Then the row and its cells are disconnected: the row has no cells,
		a cell has no row, and their key-value-pairs are removed. Their values are kept.

		:param row:               The row to delete.
		:raises ValueError:       If parameter 'row' is None.
		:raises TypeError:        If parameter 'row' is not of type :class:`Row`.
		:raises NotAttachedError: If parameter 'row' isn't a row of this row group.
		"""
		self.RemoveRow(row)

		for cell in row._cells:
			cell._parent = None
			cell._dict.clear()

		row._cells = []
		row._dict.clear()


@export
class ColumnGroup(BaseGroup):
	"""
	A group of columns of a table: a header, a body or a footer (:attr:`Kind`).

	A column group belongs to a table (:attr:`Parent`). A table orders its column groups from left to right.
	"""

	_columns: list[Column]  #: Columns of the column group, from left to right.

	def __init__(
		self,
		kind:          GroupKind,
		columns:       Nullable[Iterable[Column]]       = None,
		value:         Nullable[Any]                    = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		*,
		parent:        Nullable[Table]                  = None
	) -> None:
		"""
		Initializes a column group, and adds it to a table, if a parent is given.

		:param kind:                  Kind of the column group.
		:param columns:               Optional, the column group's columns, from left to right. Default: ``None``.
		:param value:                 Optional, any value attached to the column group. Default: ``None``.
		:param keyValuePairs:         Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:                Optional, the table the column group is added to. Default: ``None``.
		:raises ValueError:           If parameter 'kind' is None.
		:raises TypeError:            If parameter 'kind' is not of type :class:`GroupKind`.
		:raises TypeError:            If parameter 'columns' is not iterable.
		:raises ValueError:           If an element of parameter 'columns' is None.
		:raises TypeError:            If an element of parameter 'columns' is not of type :class:`Column`.
		:raises AlreadyAttachedError: If an element of parameter 'columns' belongs to a column group.
		:raises ValueError:           If an element of parameter 'columns' is given twice.
		:raises TypeError:            If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:            If parameter 'parent' is not of type :class:`Table`.
		:raises CellCountError:       If a column has not one cell per row of the parent table.
		:raises DuplicateColumnError: If two columns have the same ID.
		:raises DuplicateColumnError: If the parent table has a column with the ID of a column already.
		"""
		super().__init__(kind, value, keyValuePairs)

		if columns is not None and not isinstance(columns, Iterable):
			ex = TypeError("Parameter 'columns' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(columns)}'.")
			raise ex

		if parent is not None and not isinstance(parent, Table):
			ex = TypeError("Parameter 'parent' is not of type 'Table'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
			raise ex

		self._columns = columnList = []

		if columns is not None:
			givenColumns = set()
			for column in columns:
				if column is None:
					raise ValueError("An element of parameter 'columns' is None.")
				elif not isinstance(column, Column):
					ex = TypeError("An element of parameter 'columns' is not of type 'Column'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(column)}'.")
					raise ex
				elif column._parent is not None:
					ex = AlreadyAttachedError("Column belongs to a column group already.")
					ex.add_note(f"Got {column!r} of column group {column._parent!r}.")
					raise ex from ValueError("An element of parameter 'columns' belongs to a column group.")
				elif column in givenColumns:
					ex = ValueError("An element of parameter 'columns' is given twice.")
					ex.add_note(f"Got {column!r}.")
					raise ex

				givenColumns.add(column)
				columnList.append(column)

		if parent is not None:
			parent.AddColumnGroup(self)

		for column in columnList:
			column._parent = self

	@readonly
	def Columns(self) -> tuple[Column, ...]:
		"""
		Read-only property to return the column group's columns.

		:returns: A tuple containing the columns, from left to right.
		"""
		return tuple(self._columns)

	@readonly
	def ColumnCount(self) -> int:
		"""
		Read-only property to return the number of the column group's columns.

		:returns: Number of columns.
		"""
		return len(self._columns)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this column group and its columns with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitColumnGroup(self)
		for column in self._columns:
			column.Visit(visitor)
		visitor.DepartColumnGroup(self)

	def AddColumn(self, column: Column) -> None:
		"""
		Add a column right of the last column of the column group.

		In a table, each of the column's cells is added to the row at its position.

		:param column:                The column to add.
		:raises ValueError:           If parameter 'column' is None.
		:raises TypeError:            If parameter 'column' is not of type :class:`Column`.
		:raises AlreadyAttachedError: If parameter 'column' belongs to a column group.
		:raises CellCountError:       If parameter 'column' has not one cell per row of the table.
		:raises DuplicateColumnError: If the table has a column with the ID of parameter 'column' already.
		"""
		self.InsertColumn(len(self._columns), column)

	def InsertColumn(self, index: int, column: Column) -> None:
		"""
		Insert a column at an index of the column group.

		The column at that index and the columns right of it move right by one. In a table, each of the column's cells is
		added to the row at its position. A column inserted between two columns of a span enlarges the span: its cells at
		the span's rows are replaced by spanned cells.

		:param index:                 The index of the column in the column group, ``0`` for the leftmost.
		:param column:                The column to insert.
		:raises ValueError:           If parameter 'index' is None.
		:raises TypeError:            If parameter 'index' is not of type :class:`int`.
		:raises ValueError:           If parameter 'index' is out of range ``0`` to :attr:`ColumnCount`.
		:raises ValueError:           If parameter 'column' is None.
		:raises TypeError:            If parameter 'column' is not of type :class:`Column`.
		:raises AlreadyAttachedError: If parameter 'column' belongs to a column group.
		:raises CellCountError:       If parameter 'column' has not one cell per row of the table.
		:raises DuplicateColumnError: If the table has a column with the ID of parameter 'column' already.
		:raises SpanError:            If parameter 'column' is inserted into a span, and has a cell with a value or
		                              key-value-pairs at the span's rows.
		"""
		if index is None:
			raise ValueError("Parameter 'index' is None.")
		elif not isinstance(index, int):
			ex = TypeError("Parameter 'index' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
			raise ex
		elif not 0 <= index <= len(self._columns):
			ex = ValueError(f"Parameter 'index' is out of range 0..{len(self._columns)}.")
			ex.add_note(f"Got value '{index}'.")
			raise ex

		if column is None:
			raise ValueError("Parameter 'column' is None.")
		elif not isinstance(column, Column):
			ex = TypeError("Parameter 'column' is not of type 'Column'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(column)}'.")
			raise ex
		elif column._parent is not None:
			ex = AlreadyAttachedError("Column belongs to a column group already.")
			ex.add_note(f"Got {column!r} of column group {column._parent!r}.")
			raise ex from ValueError("Parameter 'column' belongs to a column group.")

		table = self._parent
		if table is not None:
			rowCount = table.RowCount
			if len(column._cells) != rowCount:
				ex = CellCountError(f"Column has {len(column._cells)} cells, but its table has {rowCount} rows.")
				ex.add_note(f"Got {column!r}.")
				raise ex from ValueError("Parameter 'column' has not one cell per row.")
			elif column._id is not None and column._id in table._columnsWithID:
				ex = DuplicateColumnError(f"Table has a column with ID '{column._id}' already.", columnID=column._id)
				raise ex from ValueError("Parameter 'column' has the ID of another column.")

			columnIndex = table._ColumnIndex(self) + index
			spans =       table._CrossingColumnSpans(columnIndex)
			for anchor, rowIndex in spans:
				for cell in column._cells[rowIndex:rowIndex + anchor._rowSpan]:
					if cell._value is not None or len(cell._dict) > 0:
						ex = SpanError("Column is inserted into a span, but has a value at the span's rows.")
						ex.add_note(f"Got {cell!r} with value '{cell._value}' in the span of {anchor!r}.")
						raise ex from ValueError("Parameter 'column' has a value at the span's rows.")

		self._columns.insert(index, column)
		column._parent = self
		if table is not None:
			table._ConnectColumn(column, columnIndex)
			rows = table.Rows
			for anchor, rowIndex in spans:
				anchor._columnSpan += 1
				for row in rows[rowIndex:rowIndex + anchor._rowSpan]:
					table._ReplaceCell(row, columnIndex, SpannedCell(anchor))

	def AddColumnBefore(self, column: Column, before: Column) -> None:
		"""
		Add a column left of a column of the column group.

		:param column:                The column to add.
		:param before:                The column of the column group, left of which the column is added.
		:raises ValueError:           If parameter 'column' is None.
		:raises TypeError:            If parameter 'column' is not of type :class:`Column`.
		:raises AlreadyAttachedError: If parameter 'column' belongs to a column group.
		:raises CellCountError:       If parameter 'column' has not one cell per row of the table.
		:raises DuplicateColumnError: If the table has a column with the ID of parameter 'column' already.
		:raises ValueError:           If parameter 'before' is None.
		:raises TypeError:            If parameter 'before' is not of type :class:`Column`.
		:raises NotAttachedError:     If parameter 'before' isn't a column of this column group.
		"""
		if before is None:
			raise ValueError("Parameter 'before' is None.")
		elif not isinstance(before, Column):
			ex = TypeError("Parameter 'before' is not of type 'Column'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(before)}'.")
			raise ex
		elif before._parent is not self:
			ex = NotAttachedError("Column isn't a column of this column group.")
			ex.add_note(f"Got {before!r} of column group {before._parent!r}.")
			raise ex from ValueError("Parameter 'before' isn't a column of this column group.")

		self.InsertColumn(self._columns.index(before), column)

	def AddColumnAfter(self, column: Column, after: Column) -> None:
		"""
		Add a column right of a column of the column group.

		:param column:                The column to add.
		:param after:                 The column of the column group, right of which the column is added.
		:raises ValueError:           If parameter 'column' is None.
		:raises TypeError:            If parameter 'column' is not of type :class:`Column`.
		:raises AlreadyAttachedError: If parameter 'column' belongs to a column group.
		:raises CellCountError:       If parameter 'column' has not one cell per row of the table.
		:raises DuplicateColumnError: If the table has a column with the ID of parameter 'column' already.
		:raises ValueError:           If parameter 'after' is None.
		:raises TypeError:            If parameter 'after' is not of type :class:`Column`.
		:raises NotAttachedError:     If parameter 'after' isn't a column of this column group.
		"""
		if after is None:
			raise ValueError("Parameter 'after' is None.")
		elif not isinstance(after, Column):
			ex = TypeError("Parameter 'after' is not of type 'Column'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(after)}'.")
			raise ex
		elif after._parent is not self:
			ex = NotAttachedError("Column isn't a column of this column group.")
			ex.add_note(f"Got {after!r} of column group {after._parent!r}.")
			raise ex from ValueError("Parameter 'after' isn't a column of this column group.")

		self.InsertColumn(self._columns.index(after) + 1, column)

	def RemoveColumn(self, column: Column) -> None:
		"""
		Remove a column from the column group.

		The column keeps its cells. In a table, each of the column's cells is removed from its row. A span, whose anchor is
		in the column, is removed: the anchor leaves with the column, the other positions of the span get cells without a
		value. A span covering the column from a column left of it shrinks by one column. The column leaves without spans:
		its cells at a span's positions are replaced by cells without a value.

		:param column:            The column to remove.
		:raises ValueError:       If parameter 'column' is None.
		:raises TypeError:        If parameter 'column' is not of type :class:`Column`.
		:raises NotAttachedError: If parameter 'column' isn't a column of this column group.
		"""
		if column is None:
			raise ValueError("Parameter 'column' is None.")
		elif not isinstance(column, Column):
			ex = TypeError("Parameter 'column' is not of type 'Column'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(column)}'.")
			raise ex
		elif column._parent is not self:
			ex = NotAttachedError("Column isn't a column of this column group.")
			ex.add_note(f"Got {column!r} of column group {column._parent!r}.")
			raise ex from ValueError("Parameter 'column' isn't a column of this column group.")

		index = self._columns.index(column)
		table = self._parent
		if table is not None:
			columnIndex = table._ColumnIndex(self) + index
			table._UnspanColumns(columnIndex, 1)
			table._DisconnectColumn(column, columnIndex)

		del self._columns[index]
		column._parent = None

	def DeleteColumn(self, column: Column) -> None:
		"""
		Delete a column and its cells.

		The column is removed like :meth:`RemoveColumn` does. Then the column and its cells are disconnected: the column
		has no cells, a cell has no column, and their key-value-pairs are removed. Their values are kept.

		:param column:            The column to delete.
		:raises ValueError:       If parameter 'column' is None.
		:raises TypeError:        If parameter 'column' is not of type :class:`Column`.
		:raises NotAttachedError: If parameter 'column' isn't a column of this column group.
		"""
		self.RemoveColumn(column)

		for cell in column._cells:
			cell._column = None
			cell._dict.clear()

		column._cells = []
		column._dict.clear()


@export
class Table(Base, AlignmentMixin):
	"""
	A table: rows and columns, whose cells hold values of any type.

	A table holds an ordered list of row groups (top to bottom) and an ordered list of column groups (left to right).
	Its rows and columns are the rows and columns of its groups, in this order. Row IDs and column IDs are unique within
	a table.

	A row of a table holds one cell per column, a column one cell per row. A row is added with its cells, a column is
	added with its cells.
	"""

	_id:            Nullable[Hashable]      #: ID of the table, or ``None``.
	_title:         Nullable[str]           #: Title of the table, or ``None``.
	_rowGroups:     list[RowGroup]          #: Row groups of the table, from top to bottom.
	_columnGroups:  list[ColumnGroup]       #: Column groups of the table, from left to right.
	_rowsWithID:    dict[Hashable, Row]     #: Rows of the table with an ID, by ID.
	_columnsWithID: dict[Hashable, Column]  #: Columns of the table with an ID, by ID.

	def __init__(
		self,
		tableID:             Nullable[Hashable]               = None,
		title:               Nullable[str]                    = None,
		columnGroups:        Nullable[Iterable[ColumnGroup]]  = None,
		rowGroups:           Nullable[Iterable[RowGroup]]     = None,
		value:               Nullable[Any]                    = None,
		horizontalAlignment: Nullable[HorizontalAlignment]    = None,
		verticalAlignment:   Nullable[VerticalAlignment]      = None,
		keyValuePairs:       Nullable[Mapping[Hashable, Any]] = None
	) -> None:
		"""
		Initializes a table.

		The column groups are added before the row groups. So the columns of the column groups have no cells, while the
		rows of the row groups have one cell per column.

		:param tableID:               Optional, ID of the table. Default: ``None``.
		:param title:                 Optional, title of the table. Default: ``None``.
		:param columnGroups:          Optional, the table's column groups, from left to right. Default: ``None``.
		:param rowGroups:             Optional, the table's row groups, from top to bottom. Default: ``None``.
		:param value:                 Optional, any value attached to the table. Default: ``None``.
		:param horizontalAlignment:   Optional, horizontal alignment of the table's cells. Default: ``None``.
		:param verticalAlignment:     Optional, vertical alignment of the table's cells. Default: ``None``.
		:param keyValuePairs:         Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:raises TypeError:            If parameter 'tableID' is not hashable.
		:raises TypeError:            If parameter 'title' is not of type :class:`str`.
		:raises TypeError:            If parameter 'columnGroups' is not iterable.
		:raises ValueError:           If an element of parameter 'columnGroups' is None.
		:raises TypeError:            If an element of parameter 'columnGroups' is not of type :class:`ColumnGroup`.
		:raises AlreadyAttachedError: If an element of parameter 'columnGroups' belongs to a table.
		:raises CellCountError:       If a column of an element of parameter 'columnGroups' has cells.
		:raises DuplicateColumnError: If two columns of the elements of parameter 'columnGroups' have the same ID.
		:raises TypeError:            If parameter 'rowGroups' is not iterable.
		:raises ValueError:           If an element of parameter 'rowGroups' is None.
		:raises TypeError:            If an element of parameter 'rowGroups' is not of type :class:`RowGroup`.
		:raises AlreadyAttachedError: If an element of parameter 'rowGroups' belongs to a table.
		:raises CellCountError:       If a row of an element of parameter 'rowGroups' has not one cell per column.
		:raises DuplicateRowError:    If two rows of the elements of parameter 'rowGroups' have the same ID.
		:raises TypeError:            If parameter 'horizontalAlignment' is not of type :class:`HorizontalAlignment`.
		:raises TypeError:            If parameter 'verticalAlignment' is not of type :class:`VerticalAlignment`.
		:raises TypeError:            If parameter 'keyValuePairs' is not a mapping.
		"""
		super().__init__(value, keyValuePairs)
		AlignmentMixin.__init__(self, horizontalAlignment, verticalAlignment)

		if tableID is not None and not isinstance(tableID, Hashable):
			ex = TypeError("Parameter 'tableID' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(tableID)}'.")
			raise ex

		if title is not None and not isinstance(title, str):
			ex = TypeError("Parameter 'title' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(title)}'.")
			raise ex

		if columnGroups is not None and not isinstance(columnGroups, Iterable):
			ex = TypeError("Parameter 'columnGroups' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(columnGroups)}'.")
			raise ex

		if rowGroups is not None and not isinstance(rowGroups, Iterable):
			ex = TypeError("Parameter 'rowGroups' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rowGroups)}'.")
			raise ex

		self._id =            tableID
		self._title =         title
		self._rowGroups =     []
		self._columnGroups =  []
		self._rowsWithID =    {}
		self._columnsWithID = {}

		if columnGroups is not None:
			for columnGroup in columnGroups:
				if columnGroup is None:
					raise ValueError("An element of parameter 'columnGroups' is None.")
				elif not isinstance(columnGroup, ColumnGroup):
					ex = TypeError("An element of parameter 'columnGroups' is not of type 'ColumnGroup'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(columnGroup)}'.")
					raise ex
				elif columnGroup._parent is not None:
					ex = AlreadyAttachedError("Column group belongs to a table already.")
					ex.add_note(f"Got {columnGroup!r} of table {columnGroup._parent!r}.")
					raise ex from ValueError("An element of parameter 'columnGroups' belongs to a table.")

				self.AddColumnGroup(columnGroup)

		if rowGroups is not None:
			for rowGroup in rowGroups:
				if rowGroup is None:
					raise ValueError("An element of parameter 'rowGroups' is None.")
				elif not isinstance(rowGroup, RowGroup):
					ex = TypeError("An element of parameter 'rowGroups' is not of type 'RowGroup'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(rowGroup)}'.")
					raise ex
				elif rowGroup._parent is not None:
					ex = AlreadyAttachedError("Row group belongs to a table already.")
					ex.add_note(f"Got {rowGroup!r} of table {rowGroup._parent!r}.")
					raise ex from ValueError("An element of parameter 'rowGroups' belongs to a table.")

				self.AddRowGroup(rowGroup)

	@readonly
	def ID(self) -> Nullable[Hashable]:
		"""
		Read-only property to access the table's ID (:attr:`_id`).

		:returns: ID of the table, or ``None``.
		"""
		return self._id

	@property
	def Title(self) -> Nullable[str]:
		"""
		Property to access the table's title (:attr:`_title`).

		:returns:          Title of the table, or ``None``.
		:raises TypeError: If the assigned title is not of type :class:`str`.
		"""
		return self._title

	@Title.setter
	def Title(self, title: Nullable[str]) -> None:
		if title is not None and not isinstance(title, str):
			ex = TypeError("Parameter 'title' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(title)}'.")
			raise ex

		self._title = title

	def _AlignmentParents(self) -> tuple[Nullable[AlignmentMixin], ...]:
		"""
		Return the elements to look an alignment up in, if the table has none of its own: none.

		:returns: An empty tuple, because no element holds a table.
		"""
		return ()

	@readonly
	def RowGroups(self) -> tuple[RowGroup, ...]:
		"""
		Read-only property to return the table's row groups.

		:returns: A tuple containing the row groups, from top to bottom.
		"""
		return tuple(self._rowGroups)

	@readonly
	def RowGroupCount(self) -> int:
		"""
		Read-only property to return the number of the table's row groups.

		:returns: Number of row groups.
		"""
		return len(self._rowGroups)

	@readonly
	def ColumnGroups(self) -> tuple[ColumnGroup, ...]:
		"""
		Read-only property to return the table's column groups.

		:returns: A tuple containing the column groups, from left to right.
		"""
		return tuple(self._columnGroups)

	@readonly
	def ColumnGroupCount(self) -> int:
		"""
		Read-only property to return the number of the table's column groups.

		:returns: Number of column groups.
		"""
		return len(self._columnGroups)

	@readonly
	def Rows(self) -> tuple[Row, ...]:
		"""
		Read-only property to return the rows of all row groups.

		:returns: A tuple containing the rows, from top to bottom.
		"""
		return tuple(self.IterateRows())

	@readonly
	def RowCount(self) -> int:
		"""
		Read-only property to return the number of rows of all row groups.

		:returns: Number of rows.
		"""
		return sum(len(rowGroup._rows) for rowGroup in self._rowGroups)

	@readonly
	def Columns(self) -> tuple[Column, ...]:
		"""
		Read-only property to return the columns of all column groups.

		:returns: A tuple containing the columns, from left to right.
		"""
		return tuple(self.IterateColumns())

	@readonly
	def ColumnCount(self) -> int:
		"""
		Read-only property to return the number of columns of all column groups.

		:returns: Number of columns.
		"""
		return sum(len(columnGroup._columns) for columnGroup in self._columnGroups)

	def ContainsRow(self, rowID: Hashable) -> bool:
		"""
		Check if the table has a row with the given ID.

		:param rowID: ID of the row.
		:returns:     ``True``, if the table has a row with that ID.
		"""
		return rowID in self._rowsWithID

	def GetRow(self, rowID: Hashable) -> Row:
		"""
		Return the row with the given ID.

		:param rowID:     ID of the row.
		:returns:         The row with that ID.
		:raises KeyError: If the table has no row with that ID.
		"""
		return self._rowsWithID[rowID]

	def ContainsColumn(self, columnID: Hashable) -> bool:
		"""
		Check if the table has a column with the given ID.

		:param columnID: ID of the column.
		:returns:        ``True``, if the table has a column with that ID.
		"""
		return columnID in self._columnsWithID

	def GetColumn(self, columnID: Hashable) -> Column:
		"""
		Return the column with the given ID.

		:param columnID:  ID of the column.
		:returns:         The column with that ID.
		:raises KeyError: If the table has no column with that ID.
		"""
		return self._columnsWithID[columnID]

	def IterateRows(self, predicate: Nullable[Predicate[Row]] = None) -> Generator[Row, None, None]:
		"""
		Iterate all or selected rows of all row groups.

		If parameter ``predicate`` is not None, the given filter function is used to skip rows in the generator.

		:param predicate: Optional, filter function accepting any row and returning a boolean.
		:returns:         A generator to iterate the rows, from top to bottom.
		"""
		if predicate is None:
			for rowGroup in self._rowGroups:
				yield from rowGroup._rows
		else:
			for rowGroup in self._rowGroups:
				for row in rowGroup._rows:
					if predicate(row):
						yield row

	def IterateColumns(self, predicate: Nullable[Predicate[Column]] = None) -> Generator[Column, None, None]:
		"""
		Iterate all or selected columns of all column groups.

		If parameter ``predicate`` is not None, the given filter function is used to skip columns in the generator.

		:param predicate: Optional, filter function accepting any column and returning a boolean.
		:returns:         A generator to iterate the columns, from left to right.
		"""
		if predicate is None:
			for columnGroup in self._columnGroups:
				yield from columnGroup._columns
		else:
			for columnGroup in self._columnGroups:
				for column in columnGroup._columns:
					if predicate(column):
						yield column

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this table: its column groups, then its row groups with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitTable(self)
		for columnGroup in self._columnGroups:
			columnGroup.Visit(visitor)

		for rowGroup in self._rowGroups:
			rowGroup.Visit(visitor)
		visitor.DepartTable(self)

	def MoveFirstRowToHeader(self) -> RowGroup:
		"""
		Make the table's first row a header row: move it into a new header row group above all row groups.

		Nothing changes, if the first row group holding rows is a header row group of one row. The moved row keeps its
		position among all rows, its cells and its ID, so the columns don't change. A cell of the row spanning rows below
		it spans its row only afterwards, because a span doesn't cross row groups. A row group left without rows stays.

		E.g. a pipe table of :mod:`pyTooling.Table.Markdown` needs such a header row.

		:returns:                The header row group holding the first row.
		:raises EmptyTableError: If the table has no rows.
		"""
		for rowGroup in self._rowGroups:
			if len(rowGroup._rows) > 0:
				break
		else:
			raise EmptyTableError("Table has no rows.")

		if rowGroup._kind is GroupKind.Header and len(rowGroup._rows) == 1:
			return rowGroup

		rows = self.Rows
		row =  rows[0]
		for columnIndex, cell in enumerate(row._cells):
			if cell._rowSpan > 1:
				self._Respan(cell, rows, 0, columnIndex, cell._columnSpan, 1)

		del rowGroup._rows[0]
		row._parent = None

		header =         RowGroup(GroupKind.Header, (row, ))
		header._parent = self
		self._rowGroups.insert(0, header)

		return header

	def MoveLastRowToFooter(self) -> RowGroup:
		"""
		Make the table's last row a footer row: move it into a new footer row group below all row groups.

		Nothing changes, if the last row group holding rows is a footer row group of one row. The moved row keeps its
		position among all rows, its cells and its ID, so the columns don't change. A cell above it spanning rows into
		the moved row spans the rows above it only afterwards, because a span doesn't cross row groups. A row group left
		without rows stays.

		:returns:                The footer row group holding the last row.
		:raises EmptyTableError: If the table has no rows.
		"""
		for rowGroup in reversed(self._rowGroups):
			if len(rowGroup._rows) > 0:
				break
		else:
			raise EmptyTableError("Table has no rows.")

		if rowGroup._kind is GroupKind.Footer and len(rowGroup._rows) == 1:
			return rowGroup

		rows =      self.Rows
		row =       rows[-1]
		respanned = set()
		for cell in tuple(row._cells):
			if isinstance(cell, SpannedCell) and cell._anchor._parent is not row and cell._anchor not in respanned:
				anchor =    cell._anchor
				anchorRow = anchor._parent
				respanned.add(anchor)
				self._Respan(
					anchor,
					rows,
					rows.index(anchorRow),
					anchorRow._cells.index(anchor),
					anchor._columnSpan,
					anchor._rowSpan - 1
				)

		del rowGroup._rows[-1]
		row._parent = None

		footer =         RowGroup(GroupKind.Footer, (row, ))
		footer._parent = self
		self._rowGroups.append(footer)

		return footer

	@classmethod
	def FromCSV(
		cls,
		path:       Path,
		header:     bool                                              = True,
		converters: Nullable[Mapping[Hashable, Callable[[str], Any]]] = None,
		dialect:    Nullable[Dialect]                                 = None,
		encoding:   str                                               = "utf-8"
	) -> Table:
		"""
		Read a table from a CSV file.

		A shortcut for :pycode:`CSVReader(header, converters, dialect).Read(path, encoding)`: see
		:class:`~pyTooling.Table.CSV.CSVReader` for how a CSV file becomes a table.

		:param path:           Path of the CSV file.
		:param header:         Optional, the first line becomes the header row, and its texts the column IDs. Default:
		                       ``True``.
		:param converters:     Optional, mapping (dictionary) of a converter per column ID or column index. Default:
		                       ``None``.
		:param dialect:        Optional, the syntax of the CSV file. Default: ``None``, :meth:`Dialect.Excel()
		                       <pyTooling.Table.CSV.Dialect.Excel>`.
		:param encoding:       Optional, encoding of the file. Default: ``utf-8``.
		:returns:              The table.
		:raises ValueError:    If parameter 'path' is None.
		:raises TypeError:     If parameter 'path' is not of type :class:`~pathlib.Path`.
		:raises ValueError:    If parameter 'header' is None.
		:raises TypeError:     If parameter 'header' is not of type :class:`bool`.
		:raises TypeError:     If parameter 'converters' is not a mapping.
		:raises TypeError:     If a value of parameter 'converters' is not callable.
		:raises TypeError:     If parameter 'dialect' is not of type :class:`~pyTooling.Table.CSV.Dialect`.
		:raises ValueError:    If parameter 'encoding' is None.
		:raises TypeError:     If parameter 'encoding' is not of type :class:`str`.
		:raises ValueError:    If parameter 'encoding' names no known encoding.
		:raises CSVTableError: If the file couldn't be read.
		:raises CSVTableError: If the file isn't encoded in parameter 'encoding'.
		:raises CSVTableError: If the file's text can't be read as a table, see :meth:`CSVReader.Parse()
		                       <pyTooling.Table.CSV.CSVReader.Parse>`.
		"""
		from pyTooling.Table.CSV import CSVReader, Dialect

		reader = CSVReader(header, converters, Dialect.Excel() if dialect is None else dialect)
		return reader.Read(path, encoding)

	def ToCSV(self, path: Path, dialect: Nullable[Dialect] = None, encoding: str = "utf-8") -> None:
		"""
		Write the table as a CSV file.

		A shortcut for :pycode:`CSVWriter(dialect).Write(table, path, encoding)`: see
		:class:`~pyTooling.Table.CSV.CSVWriter` for how a table becomes a CSV file.

		:param path:           Path of the CSV file.
		:param dialect:        Optional, the syntax of the CSV file. Default: ``None``, :meth:`Dialect.Excel()
		                       <pyTooling.Table.CSV.Dialect.Excel>`.
		:param encoding:       Optional, encoding of the file. Default: ``utf-8``.
		:raises ValueError:    If parameter 'path' is None.
		:raises TypeError:     If parameter 'path' is not of type :class:`~pathlib.Path`.
		:raises TypeError:     If parameter 'dialect' is not of type :class:`~pyTooling.Table.CSV.Dialect`.
		:raises ValueError:    If parameter 'encoding' is None.
		:raises TypeError:     If parameter 'encoding' is not of type :class:`str`.
		:raises ValueError:    If parameter 'encoding' names no known encoding.
		:raises CSVTableError: If the table can't be written as CSV, see :meth:`CSVWriter.Render()
		                       <pyTooling.Table.CSV.CSVWriter.Render>`.
		:raises CSVTableError: If the CSV text can't be encoded in parameter 'encoding'.
		:raises CSVTableError: If the parent directories couldn't be created.
		:raises CSVTableError: If the file couldn't be written.
		"""
		from pyTooling.Table.CSV import CSVWriter, Dialect

		CSVWriter(Dialect.Excel() if dialect is None else dialect).Write(self, path, encoding)

	@classmethod
	def FromJSON(cls, path: Path, dialect: Nullable[JSONDialect] = None) -> Table:
		"""
		Read a table from a JSON file: a document, records or grouped records.

		A shortcut for :pycode:`JSONReader(dialect).Read(path)`: see :class:`~pyTooling.Table.JSON.JSONReader` for how a
		JSON file becomes a table.

		:param path:                    Path of the JSON file.
		:param dialect:                 Optional, dialect of the JSON file. Default: ``None``, :attr:`JSONDialect.Document
		                                <pyTooling.Table.JSON.JSONDialect.Document>`.
		:returns:                       The table.
		:raises ValueError:             If parameter 'path' is None.
		:raises TypeError:              If parameter 'path' is not of type :class:`~pathlib.Path`.
		:raises TypeError:              If parameter 'dialect' is not of type :class:`~pyTooling.Table.JSON.JSONDialect`.
		:raises JSONTableError:         If the file couldn't be read.
		:raises JSONTableError:         If the file isn't encoded in UTF-8.
		:raises MissingDependencyError: If package ``jsonschema`` isn't installed. |br|
		                                Install the extra ``pyTooling[table]``.
		:raises JSONTableError:         If the file's text can't be read as a table, see :meth:`JSONReader.Parse()
		                                <pyTooling.Table.JSON.JSONReader.Parse>`.
		"""
		from pyTooling.Table.JSON import JSONDialect, JSONReader

		return JSONReader(JSONDialect.DEFAULT if dialect is None else dialect).Read(path)

	def ToJSON(self, path: Path, dialect: Nullable[JSONDialect] = None, indent: Nullable[int] = 2) -> None:
		"""
		Write the table as a JSON file: a document, records or grouped records.

		A shortcut for :pycode:`JSONWriter(dialect, indent).Write(table, path)`: see
		:class:`~pyTooling.Table.JSON.JSONWriter` for how a table becomes a JSON file.

		:param path:            Path of the JSON file.
		:param dialect:         Optional, dialect of the JSON file. Default: ``None``, :attr:`JSONDialect.Document
		                        <pyTooling.Table.JSON.JSONDialect.Document>`.
		:param indent:          Optional, number of blanks indenting a nesting level, or ``None`` for one line. Default:
		                        ``2``.
		:raises ValueError:     If parameter 'path' is None.
		:raises TypeError:      If parameter 'path' is not of type :class:`~pathlib.Path`.
		:raises TypeError:      If parameter 'dialect' is not of type :class:`~pyTooling.Table.JSON.JSONDialect`.
		:raises TypeError:      If parameter 'indent' is not of type :class:`int`.
		:raises ValueError:     If parameter 'indent' is negative.
		:raises JSONTableError: If the table can't be written as JSON, see :meth:`JSONWriter.Render()
		                        <pyTooling.Table.JSON.JSONWriter.Render>`.
		:raises JSONTableError: If the parent directories couldn't be created.
		:raises JSONTableError: If the file couldn't be written.
		"""
		from pyTooling.Table.JSON import JSONDialect, JSONWriter

		JSONWriter(JSONDialect.DEFAULT if dialect is None else dialect, indent).Write(self, path)

	def _RowIndex(self, rowGroup: RowGroup) -> int:
		"""
		Compute the index of a row group's first row among all rows of the table.

		:param rowGroup: A row group of the table.
		:returns:        The index of the row group's first row.
		"""
		index = 0
		for group in self._rowGroups:
			if group is rowGroup:
				break

			index += len(group._rows)

		return index

	def _ColumnIndex(self, columnGroup: ColumnGroup) -> int:
		"""
		Compute the index of a column group's first column among all columns of the table.

		:param columnGroup: A column group of the table.
		:returns:           The index of the column group's first column.
		"""
		index = 0
		for group in self._columnGroups:
			if group is columnGroup:
				break

			index += len(group._columns)

		return index

	def _ConnectRow(self, row: Row, rowIndex: int) -> None:
		"""
		Register a row added to a row group of the table, and add each of its cells to the column at its position.

		:param row:      The row.
		:param rowIndex: The index of the row among all rows of the table.
		"""
		if row._id is not None:
			self._rowsWithID[row._id] = row

		row._root = self
		for cell, column in zip(row._cells, self.IterateColumns()):
			cell._column = column
			cell._root =   self
			column._cells.insert(rowIndex, cell)

	def _DisconnectRow(self, row: Row, rowIndex: int) -> None:
		"""
		Unregister a row removed from a row group of the table, and remove each of its cells from its column.

		:param row:      The row.
		:param rowIndex: The index of the row among all rows of the table.
		"""
		if row._id is not None:
			del self._rowsWithID[row._id]

		row._root = None
		for cell in row._cells:
			del cell._column._cells[rowIndex]
			cell._column = None
			cell._root =   None

	def _ReplaceCell(self, row: Row, columnIndex: int, cell: Cell) -> None:
		"""
		Replace the cell of a row at a column by another cell, which belongs to no row and no column.

		The replaced cell belongs to no row, no column and no table afterwards.

		:param row:         A row of the table.
		:param columnIndex: The index of the column among all columns of the table.
		:param cell:        The cell taking the place.
		"""
		replaced = row._cells[columnIndex]
		column =   replaced._column
		rowIndex = column._cells.index(replaced)

		row._cells[columnIndex] = cell
		column._cells[rowIndex] = cell

		cell._parent =     row
		cell._column =     column
		cell._root =       self
		replaced._parent = None
		replaced._column = None
		replaced._root =   None

	def _Respan(
		self,
		anchor:      Cell,
		rows:        tuple[Row, ...],
		rowIndex:    int,
		columnIndex: int,
		columnSpan:  int,
		rowSpan:     int
	) -> None:
		"""
		Change the span of a cell: positions outside the new span get new cells, new positions get spanned cells.

		:param anchor:      The cell.
		:param rows:        All rows of the table.
		:param rowIndex:    The index of the cell's row among all rows.
		:param columnIndex: The index of the cell's column among all columns.
		:param columnSpan:  New number of columns.
		:param rowSpan:     New number of rows.
		"""
		for spanRowIndex in range(rowIndex, rowIndex + anchor._rowSpan):
			for spanColumnIndex in range(columnIndex, columnIndex + anchor._columnSpan):
				if spanRowIndex >= rowIndex + rowSpan or spanColumnIndex >= columnIndex + columnSpan:
					self._ReplaceCell(rows[spanRowIndex], spanColumnIndex, Cell())

		anchor._columnSpan = columnSpan
		anchor._rowSpan =    rowSpan
		for row in rows[rowIndex:rowIndex + rowSpan]:
			for spanColumnIndex in range(columnIndex, columnIndex + columnSpan):
				cell = row._cells[spanColumnIndex]
				if cell is not anchor and not isinstance(cell, SpannedCell):
					self._ReplaceCell(row, spanColumnIndex, SpannedCell(anchor))

	def _CrossingRowSpans(self, rowGroup: RowGroup, index: int) -> list[tuple[Cell, int]]:
		"""
		Find the spans, which a row inserted at an index of a row group enlarges.

		:param rowGroup: A row group of the table.
		:param index:    The index of the inserted row in the row group.
		:returns:        A list containing a 2-tuple for each span: its anchor and the index of its column among all
		                 columns.
		"""
		spans = []
		for rowIndex, row in enumerate(rowGroup._rows[:index]):
			for columnIndex, cell in enumerate(row._cells):
				if rowIndex + cell._rowSpan > index:
					spans.append((cell, columnIndex))

		return spans

	def _CrossingColumnSpans(self, index: int) -> list[tuple[Cell, int]]:
		"""
		Find the spans, which a column inserted at an index of all columns enlarges.

		:param index: The index of the inserted column among all columns.
		:returns:     A list containing a 2-tuple for each span: its anchor and the index of its row among all rows.
		"""
		spans = []
		for rowIndex, row in enumerate(self.IterateRows()):
			for columnIndex, cell in enumerate(row._cells[:index]):
				if columnIndex + cell._columnSpan > index:
					spans.append((cell, rowIndex))

		return spans

	def _UnspanRows(self, start: int, count: int) -> None:
		"""
		Shrink or remove the spans covering rows, before the rows are removed.

		A span with its anchor in the rows is removed: its other positions get cells without a value. A span covering the
		rows from a row above them shrinks; its positions in the rows get cells without a value.

		:param start: The index of the first row among all rows.
		:param count: The number of rows.
		"""
		end =  start + count
		rows = self.Rows
		for rowIndex, row in enumerate(rows[:end]):
			for columnIndex, cell in enumerate(row._cells):
				if rowIndex + cell._rowSpan <= start or (cell._rowSpan == 1 and cell._columnSpan == 1):
					continue
				elif rowIndex >= start:
					self._Respan(cell, rows, rowIndex, columnIndex, 1, 1)
					continue

				for spanRow in rows[start:min(rowIndex + cell._rowSpan, end)]:
					for spanColumnIndex in range(columnIndex, columnIndex + cell._columnSpan):
						self._ReplaceCell(spanRow, spanColumnIndex, Cell())

				cell._rowSpan -= min(rowIndex + cell._rowSpan, end) - start

	def _UnspanColumns(self, start: int, count: int) -> None:
		"""
		Shrink or remove the spans covering columns, before the columns are removed.

		A span with its anchor in the columns is removed: its other positions get cells without a value. A span covering
		the columns from a column left of them shrinks; its positions in the columns get cells without a value.

		:param start: The index of the first column among all columns.
		:param count: The number of columns.
		"""
		end =  start + count
		rows = self.Rows
		for rowIndex, row in enumerate(rows):
			for columnIndex in range(min(end, len(row._cells))):
				cell = row._cells[columnIndex]
				if columnIndex + cell._columnSpan <= start or (cell._rowSpan == 1 and cell._columnSpan == 1):
					continue
				elif columnIndex >= start:
					self._Respan(cell, rows, rowIndex, columnIndex, 1, 1)
					continue

				for spanRow in rows[rowIndex:rowIndex + cell._rowSpan]:
					for spanColumnIndex in range(start, min(columnIndex + cell._columnSpan, end)):
						self._ReplaceCell(spanRow, spanColumnIndex, Cell())

				cell._columnSpan -= min(columnIndex + cell._columnSpan, end) - start

	def _ConnectColumn(self, column: Column, columnIndex: int) -> None:
		"""
		Register a column added to a column group of the table, and add each of its cells to the row at its position.

		:param column:      The column.
		:param columnIndex: The index of the column among all columns of the table.
		"""
		if column._id is not None:
			self._columnsWithID[column._id] = column

		column._root = self
		for cell, row in zip(column._cells, self.IterateRows()):
			cell._parent = row
			cell._root =   self
			row._cells.insert(columnIndex, cell)

	def _DisconnectColumn(self, column: Column, columnIndex: int) -> None:
		"""
		Unregister a column removed from a column group of the table, and remove each of its cells from its row.

		:param column:      The column.
		:param columnIndex: The index of the column among all columns of the table.
		"""
		if column._id is not None:
			del self._columnsWithID[column._id]

		column._root = None
		for cell in column._cells:
			del cell._parent._cells[columnIndex]
			cell._parent = None
			cell._root =   None

	def AddRowGroup(self, rowGroup: RowGroup) -> None:
		"""
		Add a row group below the last row group of the table.

		:param rowGroup:              The row group to add.
		:raises ValueError:           If parameter 'rowGroup' is None.
		:raises TypeError:            If parameter 'rowGroup' is not of type :class:`RowGroup`.
		:raises AlreadyAttachedError: If parameter 'rowGroup' belongs to a table.
		:raises CellCountError:       If a row of parameter 'rowGroup' has not one cell per column.
		:raises DuplicateRowError:    If two rows of parameter 'rowGroup' have the same ID.
		:raises DuplicateRowError:    If the table has a row with the ID of a row of parameter 'rowGroup' already.
		"""
		self.InsertRowGroup(len(self._rowGroups), rowGroup)

	def InsertRowGroup(self, index: int, rowGroup: RowGroup) -> None:
		"""
		Insert a row group at an index of the table's row groups.

		Each cell of the row group's rows is added to the column at its position.

		:param index:                 The index of the row group, ``0`` for the top.
		:param rowGroup:              The row group to insert.
		:raises ValueError:           If parameter 'index' is None.
		:raises TypeError:            If parameter 'index' is not of type :class:`int`.
		:raises ValueError:           If parameter 'index' is out of range ``0`` to :attr:`RowGroupCount`.
		:raises ValueError:           If parameter 'rowGroup' is None.
		:raises TypeError:            If parameter 'rowGroup' is not of type :class:`RowGroup`.
		:raises AlreadyAttachedError: If parameter 'rowGroup' belongs to a table.
		:raises CellCountError:       If a row of parameter 'rowGroup' has not one cell per column.
		:raises DuplicateRowError:    If two rows of parameter 'rowGroup' have the same ID.
		:raises DuplicateRowError:    If the table has a row with the ID of a row of parameter 'rowGroup' already.
		"""
		if index is None:
			raise ValueError("Parameter 'index' is None.")
		elif not isinstance(index, int):
			ex = TypeError("Parameter 'index' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
			raise ex
		elif not 0 <= index <= len(self._rowGroups):
			ex = ValueError(f"Parameter 'index' is out of range 0..{len(self._rowGroups)}.")
			ex.add_note(f"Got value '{index}'.")
			raise ex

		if rowGroup is None:
			raise ValueError("Parameter 'rowGroup' is None.")
		elif not isinstance(rowGroup, RowGroup):
			ex = TypeError("Parameter 'rowGroup' is not of type 'RowGroup'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rowGroup)}'.")
			raise ex
		elif rowGroup._parent is not None:
			ex = AlreadyAttachedError("Row group belongs to a table already.")
			ex.add_note(f"Got {rowGroup!r} of table {rowGroup._parent!r}.")
			raise ex from ValueError("Parameter 'rowGroup' belongs to a table.")

		columnCount = self.ColumnCount
		rowIDs =      set()
		for row in rowGroup._rows:
			if len(row._cells) != columnCount:
				ex = CellCountError(f"Row has {len(row._cells)} cells, but the table has {columnCount} columns.")
				ex.add_note(f"Got {row!r}.")
				raise ex from ValueError("Parameter 'rowGroup' has a row with not one cell per column.")
			elif row._id is not None:
				if row._id in rowIDs:
					ex = DuplicateRowError(f"Row group has two rows with ID '{row._id}'.", rowID=row._id)
					raise ex from ValueError("Parameter 'rowGroup' has two rows with the same ID.")
				elif row._id in self._rowsWithID:
					ex = DuplicateRowError(f"Table has a row with ID '{row._id}' already.", rowID=row._id)
					raise ex from ValueError("Parameter 'rowGroup' has a row with the ID of another row.")

				rowIDs.add(row._id)

		self._rowGroups.insert(index, rowGroup)
		rowGroup._parent = self

		rowIndex = self._RowIndex(rowGroup)
		for row in rowGroup._rows:
			self._ConnectRow(row, rowIndex)
			rowIndex += 1

	def RemoveRowGroup(self, rowGroup: RowGroup) -> None:
		"""
		Remove a row group from the table.

		The row group keeps its rows, and the rows keep their cells. Each cell is removed from its column. The spans of
		the rows are removed: their positions get cells without a value.

		:param rowGroup:          The row group to remove.
		:raises ValueError:       If parameter 'rowGroup' is None.
		:raises TypeError:        If parameter 'rowGroup' is not of type :class:`RowGroup`.
		:raises NotAttachedError: If parameter 'rowGroup' isn't a row group of this table.
		"""
		if rowGroup is None:
			raise ValueError("Parameter 'rowGroup' is None.")
		elif not isinstance(rowGroup, RowGroup):
			ex = TypeError("Parameter 'rowGroup' is not of type 'RowGroup'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rowGroup)}'.")
			raise ex
		elif rowGroup._parent is not self:
			ex = NotAttachedError("Row group isn't a row group of this table.")
			ex.add_note(f"Got {rowGroup!r} of table {rowGroup._parent!r}.")
			raise ex from ValueError("Parameter 'rowGroup' isn't a row group of this table.")

		rowIndex = self._RowIndex(rowGroup)
		self._UnspanRows(rowIndex, len(rowGroup._rows))
		for row in rowGroup._rows:
			self._DisconnectRow(row, rowIndex)

		self._rowGroups.remove(rowGroup)
		rowGroup._parent = None

	def AddColumnGroup(self, columnGroup: ColumnGroup) -> None:
		"""
		Add a column group right of the last column group of the table.

		:param columnGroup:           The column group to add.
		:raises ValueError:           If parameter 'columnGroup' is None.
		:raises TypeError:            If parameter 'columnGroup' is not of type :class:`ColumnGroup`.
		:raises AlreadyAttachedError: If parameter 'columnGroup' belongs to a table.
		:raises CellCountError:       If a column of parameter 'columnGroup' has not one cell per row.
		:raises DuplicateColumnError: If two columns of parameter 'columnGroup' have the same ID.
		:raises DuplicateColumnError: If the table has a column with the ID of a column of parameter 'columnGroup'
		                              already.
		"""
		self.InsertColumnGroup(len(self._columnGroups), columnGroup)

	def InsertColumnGroup(self, index: int, columnGroup: ColumnGroup) -> None:
		"""
		Insert a column group at an index of the table's column groups.

		Each cell of the column group's columns is added to the row at its position. A column group inserted between two
		columns of a span enlarges the span like :meth:`ColumnGroup.InsertColumn` describes.

		:param index:                 The index of the column group, ``0`` for the leftmost.
		:param columnGroup:           The column group to insert.
		:raises ValueError:           If parameter 'index' is None.
		:raises TypeError:            If parameter 'index' is not of type :class:`int`.
		:raises ValueError:           If parameter 'index' is out of range ``0`` to :attr:`ColumnGroupCount`.
		:raises ValueError:           If parameter 'columnGroup' is None.
		:raises TypeError:            If parameter 'columnGroup' is not of type :class:`ColumnGroup`.
		:raises AlreadyAttachedError: If parameter 'columnGroup' belongs to a table.
		:raises CellCountError:       If a column of parameter 'columnGroup' has not one cell per row.
		:raises DuplicateColumnError: If two columns of parameter 'columnGroup' have the same ID.
		:raises DuplicateColumnError: If the table has a column with the ID of a column of parameter 'columnGroup'
		                              already.
		:raises SpanError:            If parameter 'columnGroup' is inserted into a span, and a column has a cell with a
		                              value or key-value-pairs at the span's rows.
		"""
		if index is None:
			raise ValueError("Parameter 'index' is None.")
		elif not isinstance(index, int):
			ex = TypeError("Parameter 'index' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
			raise ex
		elif not 0 <= index <= len(self._columnGroups):
			ex = ValueError(f"Parameter 'index' is out of range 0..{len(self._columnGroups)}.")
			ex.add_note(f"Got value '{index}'.")
			raise ex

		if columnGroup is None:
			raise ValueError("Parameter 'columnGroup' is None.")
		elif not isinstance(columnGroup, ColumnGroup):
			ex = TypeError("Parameter 'columnGroup' is not of type 'ColumnGroup'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(columnGroup)}'.")
			raise ex
		elif columnGroup._parent is not None:
			ex = AlreadyAttachedError("Column group belongs to a table already.")
			ex.add_note(f"Got {columnGroup!r} of table {columnGroup._parent!r}.")
			raise ex from ValueError("Parameter 'columnGroup' belongs to a table.")

		rowCount =  self.RowCount
		columnIDs = set()
		for column in columnGroup._columns:
			if len(column._cells) != rowCount:
				ex = CellCountError(f"Column has {len(column._cells)} cells, but the table has {rowCount} rows.")
				ex.add_note(f"Got {column!r}.")
				raise ex from ValueError("Parameter 'columnGroup' has a column with not one cell per row.")
			elif column._id is not None:
				if column._id in columnIDs:
					ex = DuplicateColumnError(f"Column group has two columns with ID '{column._id}'.", columnID=column._id)
					raise ex from ValueError("Parameter 'columnGroup' has two columns with the same ID.")
				elif column._id in self._columnsWithID:
					ex = DuplicateColumnError(f"Table has a column with ID '{column._id}' already.", columnID=column._id)
					raise ex from ValueError("Parameter 'columnGroup' has a column with the ID of another column.")

				columnIDs.add(column._id)

		columnIndex = sum(len(group._columns) for group in self._columnGroups[:index])
		spans =       self._CrossingColumnSpans(columnIndex)
		for anchor, rowIndex in spans:
			for column in columnGroup._columns:
				for cell in column._cells[rowIndex:rowIndex + anchor._rowSpan]:
					if cell._value is not None or len(cell._dict) > 0:
						ex = SpanError("Column is inserted into a span, but has a value at the span's rows.")
						ex.add_note(f"Got {cell!r} with value '{cell._value}' in the span of {anchor!r}.")
						raise ex from ValueError("Parameter 'columnGroup' has a value at the span's rows.")

		self._columnGroups.insert(index, columnGroup)
		columnGroup._parent = self

		for offset, column in enumerate(columnGroup._columns):
			self._ConnectColumn(column, columnIndex + offset)

		rows = self.Rows
		for anchor, rowIndex in spans:
			anchor._columnSpan += len(columnGroup._columns)
			for row in rows[rowIndex:rowIndex + anchor._rowSpan]:
				for offset in range(len(columnGroup._columns)):
					self._ReplaceCell(row, columnIndex + offset, SpannedCell(anchor))

	def RemoveColumnGroup(self, columnGroup: ColumnGroup) -> None:
		"""
		Remove a column group from the table.

		The column group keeps its columns, and the columns keep their cells. Each cell is removed from its row. A span
		with its anchor in the group is removed, a span covering columns of the group from a column left of it shrinks, like
		:meth:`ColumnGroup.RemoveColumn` describes.

		:param columnGroup:       The column group to remove.
		:raises ValueError:       If parameter 'columnGroup' is None.
		:raises TypeError:        If parameter 'columnGroup' is not of type :class:`ColumnGroup`.
		:raises NotAttachedError: If parameter 'columnGroup' isn't a column group of this table.
		"""
		if columnGroup is None:
			raise ValueError("Parameter 'columnGroup' is None.")
		elif not isinstance(columnGroup, ColumnGroup):
			ex = TypeError("Parameter 'columnGroup' is not of type 'ColumnGroup'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(columnGroup)}'.")
			raise ex
		elif columnGroup._parent is not self:
			ex = NotAttachedError("Column group isn't a column group of this table.")
			ex.add_note(f"Got {columnGroup!r} of table {columnGroup._parent!r}.")
			raise ex from ValueError("Parameter 'columnGroup' isn't a column group of this table.")

		columnIndex = self._ColumnIndex(columnGroup)
		self._UnspanColumns(columnIndex, len(columnGroup._columns))
		for column in columnGroup._columns:
			self._DisconnectColumn(column, columnIndex)

		self._columnGroups.remove(columnGroup)
		columnGroup._parent = None

	def AddRow(self, row: Row) -> None:
		"""
		Add a row below the last row of the last row group.

		If the table has no row group, a body row group is added first. Each of the row's cells is added to the column at
		its position.

		:param row:                   The row to add.
		:raises ValueError:           If parameter 'row' is None.
		:raises TypeError:            If parameter 'row' is not of type :class:`Row`.
		:raises AlreadyAttachedError: If parameter 'row' belongs to a row group.
		:raises CellCountError:       If parameter 'row' has not one cell per column.
		:raises DuplicateRowError:    If the table has a row with the ID of parameter 'row' already.
		"""
		if len(self._rowGroups) == 0:
			self.AddRowGroup(RowGroup(GroupKind.Body))

		self._rowGroups[-1].AddRow(row)

	def InsertRow(self, index: int, row: Row) -> None:
		"""
		Insert a row at an index of all rows of the table.

		The row is inserted into the row group of the row at that index, which moves down by one. An index of
		:attr:`RowCount` adds the row below the last row of the last row group. If the table has no row group, a body row
		group is added first.

		:param index:                 The index of the row among all rows, ``0`` for the top.
		:param row:                   The row to insert.
		:raises ValueError:           If parameter 'index' is None.
		:raises TypeError:            If parameter 'index' is not of type :class:`int`.
		:raises ValueError:           If parameter 'index' is out of range ``0`` to :attr:`RowCount`.
		:raises ValueError:           If parameter 'row' is None.
		:raises TypeError:            If parameter 'row' is not of type :class:`Row`.
		:raises AlreadyAttachedError: If parameter 'row' belongs to a row group.
		:raises CellCountError:       If parameter 'row' has not one cell per column.
		:raises DuplicateRowError:    If the table has a row with the ID of parameter 'row' already.
		"""
		if index is None:
			raise ValueError("Parameter 'index' is None.")
		elif not isinstance(index, int):
			ex = TypeError("Parameter 'index' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
			raise ex
		elif not 0 <= index <= (rowCount := self.RowCount):
			ex = ValueError(f"Parameter 'index' is out of range 0..{rowCount}.")
			ex.add_note(f"Got value '{index}'.")
			raise ex

		if len(self._rowGroups) == 0:
			self.AddRowGroup(RowGroup(GroupKind.Body))

		for rowGroup in self._rowGroups:
			if index < len(rowGroup._rows):
				rowGroup.InsertRow(index, row)
				return

			index -= len(rowGroup._rows)

		self._rowGroups[-1].AddRow(row)

	def AddRowBefore(self, row: Row, before: Row) -> None:
		"""
		Add a row above a row of the table, into the row group of that row.

		:param row:                   The row to add.
		:param before:                The row of the table, above which the row is added.
		:raises ValueError:           If parameter 'row' is None.
		:raises TypeError:            If parameter 'row' is not of type :class:`Row`.
		:raises AlreadyAttachedError: If parameter 'row' belongs to a row group.
		:raises CellCountError:       If parameter 'row' has not one cell per column.
		:raises DuplicateRowError:    If the table has a row with the ID of parameter 'row' already.
		:raises ValueError:           If parameter 'before' is None.
		:raises TypeError:            If parameter 'before' is not of type :class:`Row`.
		:raises NotAttachedError:     If parameter 'before' isn't a row of this table.
		"""
		if before is None:
			raise ValueError("Parameter 'before' is None.")
		elif not isinstance(before, Row):
			ex = TypeError("Parameter 'before' is not of type 'Row'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(before)}'.")
			raise ex
		elif before._root is not self:
			ex = NotAttachedError("Row isn't a row of this table.")
			ex.add_note(f"Got {before!r} of table {before._root!r}.")
			raise ex from ValueError("Parameter 'before' isn't a row of this table.")

		before._parent.AddRowBefore(row, before)

	def AddRowAfter(self, row: Row, after: Row) -> None:
		"""
		Add a row below a row of the table, into the row group of that row.

		:param row:                   The row to add.
		:param after:                 The row of the table, below which the row is added.
		:raises ValueError:           If parameter 'row' is None.
		:raises TypeError:            If parameter 'row' is not of type :class:`Row`.
		:raises AlreadyAttachedError: If parameter 'row' belongs to a row group.
		:raises CellCountError:       If parameter 'row' has not one cell per column.
		:raises DuplicateRowError:    If the table has a row with the ID of parameter 'row' already.
		:raises ValueError:           If parameter 'after' is None.
		:raises TypeError:            If parameter 'after' is not of type :class:`Row`.
		:raises NotAttachedError:     If parameter 'after' isn't a row of this table.
		"""
		if after is None:
			raise ValueError("Parameter 'after' is None.")
		elif not isinstance(after, Row):
			ex = TypeError("Parameter 'after' is not of type 'Row'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(after)}'.")
			raise ex
		elif after._root is not self:
			ex = NotAttachedError("Row isn't a row of this table.")
			ex.add_note(f"Got {after!r} of table {after._root!r}.")
			raise ex from ValueError("Parameter 'after' isn't a row of this table.")

		after._parent.AddRowAfter(row, after)

	def RemoveRow(self, row: Row) -> None:
		"""
		Remove a row from its row group.

		The row keeps its cells. Each of the row's cells is removed from its column.

		:param row:               The row to remove.
		:raises ValueError:       If parameter 'row' is None.
		:raises TypeError:        If parameter 'row' is not of type :class:`Row`.
		:raises NotAttachedError: If parameter 'row' isn't a row of this table.
		"""
		if row is None:
			raise ValueError("Parameter 'row' is None.")
		elif not isinstance(row, Row):
			ex = TypeError("Parameter 'row' is not of type 'Row'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(row)}'.")
			raise ex
		elif row._root is not self:
			ex = NotAttachedError("Row isn't a row of this table.")
			ex.add_note(f"Got {row!r} of table {row._root!r}.")
			raise ex from ValueError("Parameter 'row' isn't a row of this table.")

		row._parent.RemoveRow(row)

	def DeleteRow(self, row: Row) -> None:
		"""
		Delete a row and its cells, like :meth:`RowGroup.DeleteRow` does.

		:param row:               The row to delete.
		:raises ValueError:       If parameter 'row' is None.
		:raises TypeError:        If parameter 'row' is not of type :class:`Row`.
		:raises NotAttachedError: If parameter 'row' isn't a row of this table.
		"""
		if row is None:
			raise ValueError("Parameter 'row' is None.")
		elif not isinstance(row, Row):
			ex = TypeError("Parameter 'row' is not of type 'Row'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(row)}'.")
			raise ex
		elif row._root is not self:
			ex = NotAttachedError("Row isn't a row of this table.")
			ex.add_note(f"Got {row!r} of table {row._root!r}.")
			raise ex from ValueError("Parameter 'row' isn't a row of this table.")

		row._parent.DeleteRow(row)

	def AddColumn(self, column: Column) -> None:
		"""
		Add a column right of the last column of the last column group.

		If the table has no column group, a body column group is added first. Each of the column's cells is added to the row
		at its position.

		:param column:                The column to add.
		:raises ValueError:           If parameter 'column' is None.
		:raises TypeError:            If parameter 'column' is not of type :class:`Column`.
		:raises AlreadyAttachedError: If parameter 'column' belongs to a column group.
		:raises CellCountError:       If parameter 'column' has not one cell per row.
		:raises DuplicateColumnError: If the table has a column with the ID of parameter 'column' already.
		"""
		if len(self._columnGroups) == 0:
			self.AddColumnGroup(ColumnGroup(GroupKind.Body))

		self._columnGroups[-1].AddColumn(column)

	def InsertColumn(self, index: int, column: Column) -> None:
		"""
		Insert a column at an index of all columns of the table.

		The column is inserted into the column group of the column at that index, which moves right by one. An index of
		:attr:`ColumnCount` adds the column right of the last column of the last column group. If the table has no column
		group, a body column group is added first.

		:param index:                 The index of the column among all columns, ``0`` for the leftmost.
		:param column:                The column to insert.
		:raises ValueError:           If parameter 'index' is None.
		:raises TypeError:            If parameter 'index' is not of type :class:`int`.
		:raises ValueError:           If parameter 'index' is out of range ``0`` to :attr:`ColumnCount`.
		:raises ValueError:           If parameter 'column' is None.
		:raises TypeError:            If parameter 'column' is not of type :class:`Column`.
		:raises AlreadyAttachedError: If parameter 'column' belongs to a column group.
		:raises CellCountError:       If parameter 'column' has not one cell per row.
		:raises DuplicateColumnError: If the table has a column with the ID of parameter 'column' already.
		"""
		if index is None:
			raise ValueError("Parameter 'index' is None.")
		elif not isinstance(index, int):
			ex = TypeError("Parameter 'index' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
			raise ex
		elif not 0 <= index <= (columnCount := self.ColumnCount):
			ex = ValueError(f"Parameter 'index' is out of range 0..{columnCount}.")
			ex.add_note(f"Got value '{index}'.")
			raise ex

		if len(self._columnGroups) == 0:
			self.AddColumnGroup(ColumnGroup(GroupKind.Body))

		for columnGroup in self._columnGroups:
			if index < len(columnGroup._columns):
				columnGroup.InsertColumn(index, column)
				return

			index -= len(columnGroup._columns)

		self._columnGroups[-1].AddColumn(column)

	def AddColumnBefore(self, column: Column, before: Column) -> None:
		"""
		Add a column left of a column of the table, into the column group of that column.

		:param column:                The column to add.
		:param before:                The column of the table, left of which the column is added.
		:raises ValueError:           If parameter 'column' is None.
		:raises TypeError:            If parameter 'column' is not of type :class:`Column`.
		:raises AlreadyAttachedError: If parameter 'column' belongs to a column group.
		:raises CellCountError:       If parameter 'column' has not one cell per row.
		:raises DuplicateColumnError: If the table has a column with the ID of parameter 'column' already.
		:raises ValueError:           If parameter 'before' is None.
		:raises TypeError:            If parameter 'before' is not of type :class:`Column`.
		:raises NotAttachedError:     If parameter 'before' isn't a column of this table.
		"""
		if before is None:
			raise ValueError("Parameter 'before' is None.")
		elif not isinstance(before, Column):
			ex = TypeError("Parameter 'before' is not of type 'Column'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(before)}'.")
			raise ex
		elif before._root is not self:
			ex = NotAttachedError("Column isn't a column of this table.")
			ex.add_note(f"Got {before!r} of table {before._root!r}.")
			raise ex from ValueError("Parameter 'before' isn't a column of this table.")

		before._parent.AddColumnBefore(column, before)

	def AddColumnAfter(self, column: Column, after: Column) -> None:
		"""
		Add a column right of a column of the table, into the column group of that column.

		:param column:                The column to add.
		:param after:                 The column of the table, right of which the column is added.
		:raises ValueError:           If parameter 'column' is None.
		:raises TypeError:            If parameter 'column' is not of type :class:`Column`.
		:raises AlreadyAttachedError: If parameter 'column' belongs to a column group.
		:raises CellCountError:       If parameter 'column' has not one cell per row.
		:raises DuplicateColumnError: If the table has a column with the ID of parameter 'column' already.
		:raises ValueError:           If parameter 'after' is None.
		:raises TypeError:            If parameter 'after' is not of type :class:`Column`.
		:raises NotAttachedError:     If parameter 'after' isn't a column of this table.
		"""
		if after is None:
			raise ValueError("Parameter 'after' is None.")
		elif not isinstance(after, Column):
			ex = TypeError("Parameter 'after' is not of type 'Column'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(after)}'.")
			raise ex
		elif after._root is not self:
			ex = NotAttachedError("Column isn't a column of this table.")
			ex.add_note(f"Got {after!r} of table {after._root!r}.")
			raise ex from ValueError("Parameter 'after' isn't a column of this table.")

		after._parent.AddColumnAfter(column, after)

	def RemoveColumn(self, column: Column) -> None:
		"""
		Remove a column from its column group.

		The column keeps its cells. Each of the column's cells is removed from its row.

		:param column:            The column to remove.
		:raises ValueError:       If parameter 'column' is None.
		:raises TypeError:        If parameter 'column' is not of type :class:`Column`.
		:raises NotAttachedError: If parameter 'column' isn't a column of this table.
		"""
		if column is None:
			raise ValueError("Parameter 'column' is None.")
		elif not isinstance(column, Column):
			ex = TypeError("Parameter 'column' is not of type 'Column'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(column)}'.")
			raise ex
		elif column._root is not self:
			ex = NotAttachedError("Column isn't a column of this table.")
			ex.add_note(f"Got {column!r} of table {column._root!r}.")
			raise ex from ValueError("Parameter 'column' isn't a column of this table.")

		column._parent.RemoveColumn(column)

	def DeleteColumn(self, column: Column) -> None:
		"""
		Delete a column and its cells, like :meth:`ColumnGroup.DeleteColumn` does.

		:param column:            The column to delete.
		:raises ValueError:       If parameter 'column' is None.
		:raises TypeError:        If parameter 'column' is not of type :class:`Column`.
		:raises NotAttachedError: If parameter 'column' isn't a column of this table.
		"""
		if column is None:
			raise ValueError("Parameter 'column' is None.")
		elif not isinstance(column, Column):
			ex = TypeError("Parameter 'column' is not of type 'Column'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(column)}'.")
			raise ex
		elif column._root is not self:
			ex = NotAttachedError("Column isn't a column of this table.")
			ex.add_note(f"Got {column!r} of table {column._root!r}.")
			raise ex from ValueError("Parameter 'column' isn't a column of this table.")

		column._parent.DeleteColumn(column)


@export
@abstractclass
class Visitor(metaclass=ExtendedType, slots=True):
	"""
	Base-class of all visitors walking a table.

	A renderer of a table is a visitor. A table element walks itself: :meth:`Table.Visit` reports the table, then its
	column groups with their columns, then its row groups with their rows and the rows' cells, each as a pair of events to
	the visitor:

	``Visit<Class>(element)``
	   The walk enters an element of class ``<Class>``, before its first child.

	``Depart<Class>(element)``
	   The walk leaves an element of class ``<Class>``, after its last child.

	A position covered by a span reports a :class:`SpannedCell`, not a :class:`Cell`. Every event does nothing: a visitor
	overrides the events it needs.
	"""

	def VisitTable(self, table: Table) -> None:
		"""
		Visit a table, before its column groups and row groups.

		:param table: The table.
		"""

	def DepartTable(self, table: Table) -> None:
		"""
		Depart a table, after its column groups and row groups.

		:param table: The table.
		"""

	def VisitColumnGroup(self, columnGroup: ColumnGroup) -> None:
		"""
		Visit a column group, before its columns.

		:param columnGroup: The column group.
		"""

	def DepartColumnGroup(self, columnGroup: ColumnGroup) -> None:
		"""
		Depart a column group, after its columns.

		:param columnGroup: The column group.
		"""

	def VisitColumn(self, column: Column) -> None:
		"""
		Visit a column. Its cells are visited with the rows.

		:param column: The column.
		"""

	def DepartColumn(self, column: Column) -> None:
		"""
		Depart a column.

		:param column: The column.
		"""

	def VisitRowGroup(self, rowGroup: RowGroup) -> None:
		"""
		Visit a row group, before its rows.

		:param rowGroup: The row group.
		"""

	def DepartRowGroup(self, rowGroup: RowGroup) -> None:
		"""
		Depart a row group, after its rows.

		:param rowGroup: The row group.
		"""

	def VisitRow(self, row: Row) -> None:
		"""
		Visit a row, before its cells.

		:param row: The row.
		"""

	def DepartRow(self, row: Row) -> None:
		"""
		Depart a row, after its cells.

		:param row: The row.
		"""

	def VisitCell(self, cell: Cell) -> None:
		"""
		Visit a cell, which no span of another cell covers.

		:param cell: The cell.
		"""

	def DepartCell(self, cell: Cell) -> None:
		"""
		Depart a cell.

		:param cell: The cell.
		"""

	def VisitSpannedCell(self, cell: SpannedCell) -> None:
		"""
		Visit a position covered by the span of another cell.

		:param cell: The spanned cell.
		"""

	def DepartSpannedCell(self, cell: SpannedCell) -> None:
		"""
		Depart a position covered by the span of another cell.

		:param cell: The spanned cell.
		"""
