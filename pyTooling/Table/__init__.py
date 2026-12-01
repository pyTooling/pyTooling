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

A table holds an ordered list of row groups (:class:`RowGroup`) and an ordered list of column groups
(:class:`ColumnGroup`). Each group is a header, a body or a footer (:class:`GroupKind`). A row group holds rows
(:class:`Row`), a column group holds columns (:class:`Column`). A row holds one cell (:class:`Cell`) per column of its
table, in the order of the columns. A column holds the same cells: one per row of its table, in the order of the rows.

All elements carry a value of any type and arbitrary key-value-pairs.

.. hint::

   See :ref:`high-level help <STRUCT/Table>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Tree`
      |rarr| A tree data structure.
   :mod:`pyTooling.Graph`
      |rarr| A graph data structure.
"""
from __future__            import annotations

from enum                  import Enum
from typing                import Any, Hashable, Iterable, Mapping, Optional as Nullable

from pyTooling.Common      import getFullyQualifiedName
from pyTooling.DataModel   import KeyValuePairsMixin
from pyTooling.Decorators  import export, readonly
from pyTooling.Exceptions  import AlreadyInHierarchyError, ToolingException
from pyTooling.MetaClasses import ExtendedType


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
class TableError(ToolingException):
	"""Base-exception of all exceptions raised by :mod:`pyTooling.Table`."""


@export
class AlreadyAttachedError(TableError, AlreadyInHierarchyError):
	"""
	The exception is raised when an element is attached to an element, but it's attached to another element already.

	For example, a row added to a row group, while another row group holds it.
	"""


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
class Cell(Base):
	"""
	A cell of a table: the value at a row and a column.

	A cell belongs to a row (:attr:`Parent`) and, in a table, to a column (:attr:`Column`). It's given to a row or a
	column by their constructors.
	"""

	_parent: Nullable[Row]     #: Row holding the cell, or ``None``.
	_column: Nullable[Column]  #: Column holding the cell, or ``None``.

	def __init__(self, value: Nullable[Any] = None, keyValuePairs: Nullable[Mapping[Hashable, Any]] = None) -> None:
		"""
		Initializes a cell, which belongs to no row and no column yet.

		:param value:         Optional, the cell's value. Default: ``None``.
		:param keyValuePairs: Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:raises TypeError:    If parameter 'keyValuePairs' is not a mapping.
		"""
		super().__init__(value, keyValuePairs)

		self._parent = None
		self._column = None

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


@export
class BaseWithCells(Base):
	"""
	Base-class of rows and columns: an ID and a sequence of cells.

	A row's cells are in the order of the columns, a column's cells in the order of the rows. In a table, a row and a
	column share the cell at their crossing.
	"""

	_id:    Nullable[Hashable]  #: ID of the row or column, unique within its table, or ``None``.
	_cells: list[Cell]          #: Cells of the row or column.

	def __init__(
		self,
		cells:         Nullable[Iterable[Cell]]         = None,
		value:         Nullable[Any]                    = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> None:
		"""
		Initializes the cells, the value and the key-value-pairs of a row or column.

		The cells must belong to no row and no column. They are checked and stored here; the derived class sets their
		owner as its last step, so a failing check of that class leaves them free.

		:param cells:                 Optional, the cells of the row or column. Default: ``None``.
		:param value:                 Optional, any value attached to the row or column. Default: ``None``.
		:param keyValuePairs:         Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:raises TypeError:            If parameter 'cells' is not iterable.
		:raises ValueError:           If an element of parameter 'cells' is None.
		:raises TypeError:            If an element of parameter 'cells' is not of type :class:`Cell`.
		:raises AlreadyAttachedError: If an element of parameter 'cells' belongs to a row or a column.
		:raises ValueError:           If an element of parameter 'cells' is given twice.
		:raises TypeError:            If parameter 'keyValuePairs' is not a mapping.
		"""
		super().__init__(value, keyValuePairs)

		if cells is not None and not isinstance(cells, Iterable):
			ex = TypeError("Parameter 'cells' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(cells)}'.")
			raise ex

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
	def Cells(self) -> tuple[Cell, ...]:
		"""
		Read-only property to return the cells of the row or column.

		:returns: The cells of a row in the order of the columns, of a column in the order of the rows.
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
		cells:         Nullable[Iterable[Cell]]         = None,
		rowID:         Nullable[Hashable]               = None,
		value:         Nullable[Any]                    = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> None:
		"""
		Initializes a row.

		:param cells:                 Optional, the row's cells, one per column of its table. Default: ``None``.
		:param rowID:                 Optional, ID of the row, unique within its table. Default: ``None``.
		:param value:                 Optional, any value attached to the row. Default: ``None``.
		:param keyValuePairs:         Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:raises TypeError:            If parameter 'cells' is not iterable.
		:raises ValueError:           If an element of parameter 'cells' is None.
		:raises TypeError:            If an element of parameter 'cells' is not of type :class:`Cell`.
		:raises AlreadyAttachedError: If an element of parameter 'cells' belongs to a row or a column.
		:raises ValueError:           If an element of parameter 'cells' is given twice.
		:raises TypeError:            If parameter 'rowID' is not hashable.
		:raises TypeError:            If parameter 'keyValuePairs' is not a mapping.
		"""
		super().__init__(cells, value, keyValuePairs)

		if rowID is not None and not isinstance(rowID, Hashable):
			ex = TypeError("Parameter 'rowID' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rowID)}'.")
			raise ex

		self._id =     rowID
		self._parent = None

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


@export
class Column(BaseWithCells):
	"""
	A column of a table: one cell per row of its table, in the order of the rows.

	A column belongs to a column group (:attr:`Parent`). Its ID is unique within its table.
	"""

	_parent: Nullable[ColumnGroup]  #: Column group holding the column, or ``None``.

	def __init__(
		self,
		cells:         Nullable[Iterable[Cell]]         = None,
		columnID:      Nullable[Hashable]               = None,
		value:         Nullable[Any]                    = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> None:
		"""
		Initializes a column.

		:param cells:                 Optional, the column's cells, one per row of its table. Default: ``None``.
		:param columnID:              Optional, ID of the column, unique within its table. Default: ``None``.
		:param value:                 Optional, any value attached to the column. Default: ``None``.
		:param keyValuePairs:         Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:raises TypeError:            If parameter 'cells' is not iterable.
		:raises ValueError:           If an element of parameter 'cells' is None.
		:raises TypeError:            If an element of parameter 'cells' is not of type :class:`Cell`.
		:raises AlreadyAttachedError: If an element of parameter 'cells' belongs to a row or a column.
		:raises ValueError:           If an element of parameter 'cells' is given twice.
		:raises TypeError:            If parameter 'columnID' is not hashable.
		:raises TypeError:            If parameter 'keyValuePairs' is not a mapping.
		"""
		super().__init__(cells, value, keyValuePairs)

		if columnID is not None and not isinstance(columnID, Hashable):
			ex = TypeError("Parameter 'columnID' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(columnID)}'.")
			raise ex

		self._id =     columnID
		self._parent = None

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

		:returns:          The smallest length of the column's values, or ``0`` if the column has no cells.
		:raises TypeError: If a value has no length.
		"""
		return min((cell.Length for cell in self._cells), default=0)

	@readonly
	def MaxLength(self) -> int:
		"""
		Read-only property to return the largest length of the column's cells.

		E.g. a renderer makes the column as wide as its largest value.

		:returns:          The largest length of the column's values, or ``0`` if the column has no cells.
		:raises TypeError: If a value has no length.
		"""
		return max((cell.Length for cell in self._cells), default=0)


@export
class BaseGroup(Base):
	"""
	Base-class of row groups and column groups: a kind.
	"""

	_kind: GroupKind  #: Kind of the group.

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

		self._kind = kind

	@readonly
	def Kind(self) -> GroupKind:
		"""
		Read-only property to access the group's kind (:attr:`_kind`).

		:returns: Kind of the group.
		"""
		return self._kind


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
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> None:
		"""
		Initializes a row group.

		:param kind:                  Kind of the row group.
		:param rows:                  Optional, the row group's rows, from top to bottom. Default: ``None``.
		:param value:                 Optional, any value attached to the row group. Default: ``None``.
		:param keyValuePairs:         Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:raises ValueError:           If parameter 'kind' is None.
		:raises TypeError:            If parameter 'kind' is not of type :class:`GroupKind`.
		:raises TypeError:            If parameter 'rows' is not iterable.
		:raises ValueError:           If an element of parameter 'rows' is None.
		:raises TypeError:            If an element of parameter 'rows' is not of type :class:`Row`.
		:raises AlreadyAttachedError: If an element of parameter 'rows' belongs to a row group.
		:raises ValueError:           If an element of parameter 'rows' is given twice.
		:raises TypeError:            If parameter 'keyValuePairs' is not a mapping.
		"""
		super().__init__(kind, value, keyValuePairs)

		if rows is not None and not isinstance(rows, Iterable):
			ex = TypeError("Parameter 'rows' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rows)}'.")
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

		for row in rowList:
			row._parent = self

	@readonly
	def Rows(self) -> tuple[Row, ...]:
		"""
		Read-only property to return the row group's rows.

		:returns: The rows, from top to bottom.
		"""
		return tuple(self._rows)

	@readonly
	def RowCount(self) -> int:
		"""
		Read-only property to return the number of the row group's rows.

		:returns: Number of rows.
		"""
		return len(self._rows)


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
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> None:
		"""
		Initializes a column group.

		:param kind:                  Kind of the column group.
		:param columns:               Optional, the column group's columns, from left to right. Default: ``None``.
		:param value:                 Optional, any value attached to the column group. Default: ``None``.
		:param keyValuePairs:         Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:raises ValueError:           If parameter 'kind' is None.
		:raises TypeError:            If parameter 'kind' is not of type :class:`GroupKind`.
		:raises TypeError:            If parameter 'columns' is not iterable.
		:raises ValueError:           If an element of parameter 'columns' is None.
		:raises TypeError:            If an element of parameter 'columns' is not of type :class:`Column`.
		:raises AlreadyAttachedError: If an element of parameter 'columns' belongs to a column group.
		:raises ValueError:           If an element of parameter 'columns' is given twice.
		:raises TypeError:            If parameter 'keyValuePairs' is not a mapping.
		"""
		super().__init__(kind, value, keyValuePairs)

		if columns is not None and not isinstance(columns, Iterable):
			ex = TypeError("Parameter 'columns' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(columns)}'.")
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

		for column in columnList:
			column._parent = self

	@readonly
	def Columns(self) -> tuple[Column, ...]:
		"""
		Read-only property to return the column group's columns.

		:returns: The columns, from left to right.
		"""
		return tuple(self._columns)

	@readonly
	def ColumnCount(self) -> int:
		"""
		Read-only property to return the number of the column group's columns.

		:returns: Number of columns.
		"""
		return len(self._columns)
