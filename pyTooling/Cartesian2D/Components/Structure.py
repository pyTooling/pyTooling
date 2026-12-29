# ==================================================================================================================== #
#             _____           _ _               ____           _            _             ____  ____                   #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  / ___|__ _ _ __| |_ ___  ___(_) __ _ _ __ |___ \|  _ \                  #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` || |   / _` | '__| __/ _ \/ __| |/ _` | '_ \  __) | | | |                 #
# | |_) | |_| || | (_) | (_) | | | | | | (_| || |__| (_| | |  | ||  __/\__ \ | (_| | | | |/ __/| |_| |                 #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)____\__,_|_|   \__\___||___/_|\__,_|_| |_|_____|____/                  #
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
Compartments of rows, whose cells are aligned in columns: the content of a box for structured data.

A :class:`Compartment` holds rows (:class:`Row`). A row holds a :class:`Cell` per column, showing a text
(:class:`TextCell`) or a drawable element (:class:`ElementCell`), and nested rows. A :class:`Member` is a row made from
texts.

.. seealso::

   :mod:`pyTooling.Cartesian2D.Components.Style`
      |rarr| The style of the texts.
"""
from __future__                             import annotations

from typing                                 import ClassVar, Generator, Hashable, Iterable, Optional as Nullable, Union

from pyTooling.Decorators                   import InheritDocString, export, readonly
from pyTooling.MetaClasses                  import ExtendedType, abstractclass, abstractmethod
from pyTooling.Common                       import getFullyQualifiedName
from pyTooling.Cartesian2D                  import AlreadyOwnedError, BoundingBox2D, Element2D, Point2D
from pyTooling.Cartesian2D.Groups           import Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing          import Text, TextAlignment, VerticalAnchor
from pyTooling.Cartesian2D.Components.Style import StructureStyle, TextStyle


@export
@abstractclass
class Cell(metaclass=ExtendedType, slots=True):
	"""
	Abstract base-class of a row's cell: its content, and the content's alignment in the column.

	A cell can't be changed after creation, so any number of rows can share it.
	"""

	_alignment: TextAlignment  #: Alignment of the content in the column.

	def __init__(self, alignment: TextAlignment = TextAlignment.Left) -> None:
		"""
		Initializes the alignment of a cell.

		:param alignment:   Optional, alignment of the content in the column. Default: ``TextAlignment.Left``.
		:raises ValueError: If parameter 'alignment' is None.
		:raises TypeError:  If parameter 'alignment' is not of type :class:`~pyTooling.Cartesian2D.Drawing.TextAlignment`.
		"""
		if alignment is None:
			raise ValueError("Parameter 'alignment' is None.")
		elif not isinstance(alignment, TextAlignment):
			ex = TypeError("Parameter 'alignment' is not of type 'TextAlignment'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(alignment)}'.")
			raise ex

		self._alignment = alignment

	@readonly
	def Alignment(self) -> TextAlignment:
		"""
		Read-only property to access the alignment of the content in the column (:attr:`_alignment`).

		:returns: The alignment.
		"""
		return self._alignment

	@abstractmethod
	def _CreateElement(
		self,
		style:    StructureStyle,
		rowStyle: Nullable[TextStyle]
	) -> tuple[Element2D[float], BoundingBox2D[float]]:
		"""
		Create the element, which shows the cell's content in a drawing.

		:param style:    The style of the box.
		:param rowStyle: The style of the row's texts, or ``None``.
		:returns:        A 2-tuple consisting of:

		                 * A new element without parent.
		                 * The area of the element in a drawing, whose y-axis points down.
		"""


@export
class TextCell(Cell):
	"""A cell showing a text."""

	_text:  str                  #: The text.
	_style: Nullable[TextStyle]  #: Style of the text, or ``None`` for the style of the row.

	def __init__(
		self,
		text:      str,
		style:     Nullable[TextStyle] = None,
		*,
		alignment: TextAlignment = TextAlignment.Left
	) -> None:
		"""
		Initializes a cell from a text.

		:param text:        The text, lines separated by newlines.
		:param style:       Optional, style of the text, which replaces the one of the row. Default: ``None``, the style of
		                    the row.
		:param alignment:   Optional, alignment of the text in the column. Default: ``TextAlignment.Left``.
		:raises ValueError: If parameter 'text' is None.
		:raises TypeError:  If parameter 'text' is not of type :class:`str`.
		:raises ValueError: If parameter 'text' is empty.
		:raises TypeError:  If parameter 'style' is not of type :class:`~pyTooling.Cartesian2D.Components.Style.TextStyle`.
		:raises ValueError: If parameter 'alignment' is None.
		:raises TypeError:  If parameter 'alignment' is not of type :class:`~pyTooling.Cartesian2D.Drawing.TextAlignment`.
		"""
		super().__init__(alignment)

		if text is None:
			raise ValueError("Parameter 'text' is None.")
		elif not isinstance(text, str):
			ex = TypeError("Parameter 'text' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(text)}'.")
			raise ex
		elif text == "":
			raise ValueError("Parameter 'text' is empty.")

		if style is not None and not isinstance(style, TextStyle):
			ex = TypeError("Parameter 'style' is not of type 'TextStyle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(style)}'.")
			raise ex

		self._text =  text
		self._style = style

	@readonly
	def Text(self) -> str:
		"""
		Read-only property to access the text (:attr:`_text`).

		:returns: The text, lines separated by newlines.
		"""
		return self._text

	@readonly
	def Style(self) -> Nullable[TextStyle]:
		"""
		Read-only property to access the style of the text (:attr:`_style`).

		:returns: The style, or ``None`` for the style of the row.
		"""
		return self._style

	@InheritDocString(Cell)
	def _CreateElement(
		self,
		style:    StructureStyle,
		rowStyle: Nullable[TextStyle]
	) -> tuple[Element2D[float], BoundingBox2D[float]]:
		font =      style._font
		fill =      style._textFill
		textStyle = rowStyle if self._style is None else self._style
		if textStyle is not None:
			if textStyle._font is not None:
				font = textStyle._font

			if textStyle._fill is not None:
				fill = textStyle._fill

		text = Text(
			Point2D(0, 0), self._text, font=font, alignment=self._alignment, anchor=VerticalAnchor.Middle, fill=fill
		)
		return text, text.BoundingBox


@export
class ElementCell(Cell):
	"""
	A cell showing a drawable element, like an icon.

	The cell holds a copy of the element, and a further copy is drawn. The element keeps its size and style. Its
	coordinates have the y-axis pointing down, and don't matter otherwise.
	"""

	_element:     Element2D[float]      #: Copy of the element, a child of a canvas, whose y-axis points down.
	_boundingBox: BoundingBox2D[float]  #: Area of the element with its strokes and markers.

	def __init__(self, element: Element2D[float], *, alignment: TextAlignment = TextAlignment.Left) -> None:
		"""
		Initializes a cell from an element.

		:param element:          The drawable shape, segment, text or group, which is copied.
		:param alignment:        Optional, alignment of the element in the column. Default: ``TextAlignment.Left``.
		:raises ValueError:      If parameter 'element' is None.
		:raises TypeError:       If parameter 'element' is not of type :class:`~pyTooling.Cartesian2D.Element2D`.
		:raises EmptyGroupError: If parameter 'element' is a group without children.
		:raises ValueError:      If parameter 'alignment' is None.
		:raises TypeError:       If parameter 'alignment' is not of type
		                         :class:`~pyTooling.Cartesian2D.Drawing.TextAlignment`.
		"""
		super().__init__(alignment)

		if element is None:
			raise ValueError("Parameter 'element' is None.")
		elif not isinstance(element, Element2D):
			ex = TypeError("Parameter 'element' is not of type 'Element2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
			raise ex

		self._element =     element.Copy()
		self._boundingBox = Canvas2D(YAxisDirection.Down, children=(self._element, )).DecoratedBoundingBox

	@readonly
	def Element(self) -> Element2D[float]:
		"""
		Read-only property to return a copy of the element (:attr:`_element`).

		:returns: A new element without parent.
		"""
		return self._element.Copy()

	@InheritDocString(Cell)
	def _CreateElement(
		self,
		style:    StructureStyle,
		rowStyle: Nullable[TextStyle]
	) -> tuple[Element2D[float], BoundingBox2D[float]]:
		return self._element.Copy(), self._boundingBox


@export
@abstractclass
class BaseWithRows(metaclass=ExtendedType, slots=True):
	"""
	Abstract base-class of the elements holding rows: a compartment holds rows, a row holds nested rows.

	An element is added to its :attr:`Parent` either by creating it with parameter ``parent``, or by giving it to the
	parent's initializer.
	"""

	_PARENT_TYPE: ClassVar[tuple[type, ...]]  #: Types a parent of this class can have.

	_parent: Nullable[BaseWithRows]  #: The element holding this element, or ``None``.
	_rows:   list[Row]               #: Rows from top to bottom.

	def __init__(
		self,
		rows:   Nullable[Iterable[Row]] = None,
		*,
		parent: Nullable[BaseWithRows] = None
	) -> None:
		"""
		Initializes the parent relation and the rows; the derived class registers itself in its parent.

		:param rows:               Optional, rows from top to bottom. Default: ``None``, no rows.
		:param parent:             Optional, the element holding this element. Default: ``None``, no parent.
		:raises TypeError:         If parameter 'rows' is not iterable.
		:raises ValueError:        If an element of parameter 'rows' is None.
		:raises TypeError:         If an element of parameter 'rows' is not of type :class:`Row`.
		:raises AlreadyOwnedError: If an element of parameter 'rows' belongs to a compartment or row already.
		:raises TypeError:         If parameter 'parent' is not of a type in :attr:`_PARENT_TYPE`.
		"""
		if rows is not None and not isinstance(rows, Iterable):
			ex = TypeError("Parameter 'rows' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rows)}'.")
			raise ex

		if parent is not None and not isinstance(parent, self._PARENT_TYPE):
			typeNames = " or ".join(f"'{parentType.__name__}'" for parentType in self._PARENT_TYPE)

			ex = TypeError(f"Parameter 'parent' is not of type {typeNames}.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
			raise ex

		self._parent = parent
		self._rows =   rowList = []

		if rows is not None:
			for row in rows:
				if row is None:
					raise ValueError("An element of parameter 'rows' is None.")
				elif not isinstance(row, Row):
					ex = TypeError("An element of parameter 'rows' is not of type 'Row'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(row)}'.")
					raise ex
				elif row._parent is not None:
					ex = AlreadyOwnedError("Row is owned by a compartment or row already.")
					ex.add_note(f"Got row with ID '{row._id}'.")
					raise ex from ValueError("An element of parameter 'rows' belongs to a compartment or row.")

				row._parent = self
				rowList.append(row)

	@readonly
	def Parent(self) -> Nullable[BaseWithRows]:
		"""
		Read-only property to access the element holding this element (:attr:`_parent`).

		:returns: The compartment or row holding a row, or ``None``, if it has no parent.
		"""
		return self._parent

	@readonly
	def Rows(self) -> tuple[Row, ...]:
		"""
		Read-only property to return the rows (:attr:`_rows`).

		:returns: A tuple containing the rows, from top to bottom, without the rows nested in them.
		"""
		return tuple(self._rows)

	def IterateRows(self) -> Generator[Row, None, None]:
		"""
		Iterate all rows, nested rows after the row holding them.

		:returns: A generator to iterate the rows from top to bottom.
		"""
		for row in self._rows:
			yield row
			yield from row.IterateRows()

	def _AddRow(self, row: Row) -> None:
		"""
		Add a row below the others.

		:param row: The row.
		"""
		self._rows.append(row)


@export
class Compartment(BaseWithRows):
	"""
	A part of a structure box, separated by a line from the part above it: an optional headline, and rows.

	For example, the attributes and the operations of a class are two compartments.
	"""

	_headline: Nullable[str]  #: Text above the rows, or ``None``.

	def __init__(
		self,
		headline: Nullable[str] = None,
		*,
		rows:     Nullable[Iterable[Row]] = None
	) -> None:
		"""
		Initializes a compartment from its headline and rows.

		:param headline:           Optional, text centered above the rows. Default: ``None``, no headline.
		:param rows:               Optional, rows from top to bottom. Default: ``None``, no rows.
		:raises TypeError:         If parameter 'headline' is not of type :class:`str`.
		:raises ValueError:        If parameter 'headline' is empty.
		:raises TypeError:         If parameter 'rows' is not iterable.
		:raises ValueError:        If an element of parameter 'rows' is None.
		:raises TypeError:         If an element of parameter 'rows' is not of type :class:`Row`.
		:raises AlreadyOwnedError: If an element of parameter 'rows' belongs to a compartment or row already.
		"""
		super().__init__(rows)

		if headline is not None:
			if not isinstance(headline, str):
				ex = TypeError("Parameter 'headline' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(headline)}'.")
				raise ex
			elif headline == "":
				raise ValueError("Parameter 'headline' is empty.")

		self._headline = headline

	@readonly
	def Headline(self) -> Nullable[str]:
		"""
		Read-only property to access the text above the rows (:attr:`_headline`).

		:returns: The headline, or ``None``, if the compartment has no headline.
		"""
		return self._headline


@export
class Row(BaseWithRows):
	"""
	A row of a structure box: a cell per column, and nested rows.

	Nested rows are indented, and a line on their left connects them with the row holding them.
	"""

	_cells:     tuple[Nullable[Cell], ...]  #: Cells from left to right, ``None`` for an empty one.
	_id:        Nullable[Hashable]          #: ID of the row, unique in its box, or ``None``.
	_isSection: bool                        #: ``True``, if a line is above the row.
	_style:     Nullable[TextStyle]         #: Style of the row's texts, or ``None`` for the style of the box.

	def __init__(
		self,
		cells:     Iterable[Nullable[Cell]],
		*,
		rowID:     Nullable[Hashable] = None,
		rows:      Nullable[Iterable[Row]] = None,
		isSection: bool = False,
		style:     Nullable[TextStyle] = None,
		parent:    Nullable[Union[Compartment, Row]] = None
	) -> None:
		"""
		Initializes a row from its cells and nested rows.

		:param cells:              Cells from left to right, ``None`` for an empty one. Further columns are empty, too.
		:param rowID:              Optional, ID of the row, unique in its box. Default: ``None``, no ID.
		:param rows:               Optional, nested rows from top to bottom. Default: ``None``, no nested rows.
		:param isSection:          Optional, if ``True``, a line above the row separates it from the rows above. Default:
		                           ``False``.
		:param style:              Optional, style of the row's texts. Default: ``None``, the style of the box.
		:param parent:             Optional, the compartment or row this row is added to. Default: ``None``, no parent.
		:raises ValueError:        If parameter 'cells' is None.
		:raises TypeError:         If parameter 'cells' is not iterable.
		:raises TypeError:         If an element of parameter 'cells' is not of type :class:`Cell`.
		:raises TypeError:         If parameter 'rowID' is not hashable.
		:raises TypeError:         If parameter 'rows' is not iterable.
		:raises ValueError:        If an element of parameter 'rows' is None.
		:raises TypeError:         If an element of parameter 'rows' is not of type :class:`Row`.
		:raises AlreadyOwnedError: If an element of parameter 'rows' belongs to a compartment or row already.
		:raises ValueError:        If parameter 'isSection' is None.
		:raises TypeError:         If parameter 'isSection' is not of type :class:`bool`.
		:raises TypeError:         If parameter 'style' is not of type
		                           :class:`~pyTooling.Cartesian2D.Components.Style.TextStyle`.
		:raises TypeError:         If parameter 'parent' is not of type :class:`Compartment` or :class:`Row`.
		"""
		super().__init__(rows, parent=parent)

		if cells is None:
			raise ValueError("Parameter 'cells' is None.")
		elif not isinstance(cells, Iterable):
			ex = TypeError("Parameter 'cells' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(cells)}'.")
			raise ex

		cellList = []
		for cell in cells:
			if cell is not None and not isinstance(cell, Cell):
				ex = TypeError("An element of parameter 'cells' is not of type 'Cell'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(cell)}'.")
				raise ex

			cellList.append(cell)

		if rowID is not None and not isinstance(rowID, Hashable):
			ex = TypeError("Parameter 'rowID' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rowID)}'.")
			raise ex

		if isSection is None:
			raise ValueError("Parameter 'isSection' is None.")
		elif not isinstance(isSection, bool):
			ex = TypeError("Parameter 'isSection' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(isSection)}'.")
			raise ex

		if style is not None and not isinstance(style, TextStyle):
			ex = TypeError("Parameter 'style' is not of type 'TextStyle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(style)}'.")
			raise ex

		self._cells =     tuple(cellList)
		self._id =        rowID
		self._isSection = isSection
		self._style =     style

		if parent is not None:
			parent._AddRow(self)

	@readonly
	def ID(self) -> Nullable[Hashable]:
		"""
		Read-only property to access the row's ID (:attr:`_id`).

		:returns: The ID, unique in the row's box, or ``None``, if the row has no ID.
		"""
		return self._id

	@readonly
	def Cells(self) -> tuple[Nullable[Cell], ...]:
		"""
		Read-only property to access the row's cells (:attr:`_cells`).

		:returns: A tuple containing the cells from left to right, ``None`` for an empty one.
		"""
		return self._cells

	@readonly
	def IsSection(self) -> bool:
		"""
		Read-only property to access, if a line is above the row (:attr:`_isSection`).

		:returns: ``True``, if the row starts a section.
		"""
		return self._isSection

	@readonly
	def Style(self) -> Nullable[TextStyle]:
		"""
		Read-only property to access the style of the row's texts (:attr:`_style`).

		:returns: The style, or ``None`` for the style of the box.
		"""
		return self._style


@export
class Member(Row):
	"""
	A row made from texts: the name of a member, and optionally its type, value and multiplicity, a column each.

	The multiplicity is aligned to the right side of its column. A column, which no row of the box uses, takes no room.
	"""

	def __init__(
		self,
		name:         str,
		typeName:     Nullable[str] = None,
		value:        Nullable[str] = None,
		multiplicity: Nullable[str] = None,
		*,
		rowID:        Nullable[Hashable] = None,
		rows:         Nullable[Iterable[Row]] = None,
		isSection:    bool = False,
		style:        Nullable[TextStyle] = None,
		parent:       Nullable[Union[Compartment, Row]] = None
	) -> None:
		"""
		Initializes a row from the texts of a member.

		:param name:               Name of the member.
		:param typeName:           Optional, name of the member's type. Default: ``None``, an empty cell.
		:param value:              Optional, value of the member. Default: ``None``, an empty cell.
		:param multiplicity:       Optional, how often the member occurs. Default: ``None``, an empty cell.
		:param rowID:              Optional, ID of the row, unique in its box. Default: ``None``, no ID.
		:param rows:               Optional, nested rows from top to bottom. Default: ``None``, no nested rows.
		:param isSection:          Optional, if ``True``, a line above the row separates it from the rows above. Default:
		                           ``False``.
		:param style:              Optional, style of the row's texts. Default: ``None``, the style of the box.
		:param parent:             Optional, the compartment or row this row is added to. Default: ``None``, no parent.
		:raises ValueError:        If parameter 'name' is None.
		:raises TypeError:         If parameter 'name' is not of type :class:`str`.
		:raises ValueError:        If parameter 'name' is empty.
		:raises TypeError:         If parameter 'typeName' is not of type :class:`str`.
		:raises ValueError:        If parameter 'typeName' is empty.
		:raises TypeError:         If parameter 'value' is not of type :class:`str`.
		:raises ValueError:        If parameter 'value' is empty.
		:raises TypeError:         If parameter 'multiplicity' is not of type :class:`str`.
		:raises ValueError:        If parameter 'multiplicity' is empty.
		:raises TypeError:         If parameter 'rowID' is not hashable.
		:raises TypeError:         If parameter 'rows' is not iterable.
		:raises ValueError:        If an element of parameter 'rows' is None.
		:raises TypeError:         If an element of parameter 'rows' is not of type :class:`Row`.
		:raises AlreadyOwnedError: If an element of parameter 'rows' belongs to a compartment or row already.
		:raises ValueError:        If parameter 'isSection' is None.
		:raises TypeError:         If parameter 'isSection' is not of type :class:`bool`.
		:raises TypeError:         If parameter 'style' is not of type
		                           :class:`~pyTooling.Cartesian2D.Components.Style.TextStyle`.
		:raises TypeError:         If parameter 'parent' is not of type :class:`Compartment` or :class:`Row`.
		"""
		if name is None:
			raise ValueError("Parameter 'name' is None.")

		cells = []
		for parameterName, text, alignment in (
			("name",         name,         TextAlignment.Left),
			("typeName",     typeName,     TextAlignment.Left),
			("value",        value,        TextAlignment.Left),
			("multiplicity", multiplicity, TextAlignment.Right)
		):
			if text is None:
				cells.append(None)
				continue
			elif not isinstance(text, str):
				ex = TypeError(f"Parameter '{parameterName}' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(text)}'.")
				raise ex
			elif text == "":
				raise ValueError(f"Parameter '{parameterName}' is empty.")

			cells.append(TextCell(text, alignment=alignment))

		super().__init__(cells, rowID=rowID, rows=rows, isSection=isSection, style=style, parent=parent)


Row._PARENT_TYPE = (Compartment, Row)
