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
A box for structured data: a header with a name, and compartments of rows, whose cells are aligned in columns.

A :class:`StructureBox` shows a structure in memory, a class, or a type of a schema. It holds compartments
(:class:`Compartment`), and a compartment holds rows (:class:`Row`). A row holds a :class:`Cell` per column, showing a
text (:class:`TextCell`) or a drawable element (:class:`ElementCell`), and nested rows. A :class:`Member` is a row made
from texts. The box computes its size from the texts and elements in its cells.

.. code-block:: Python

   box = StructureBox("Node", "struct", compartments=(
     Compartment(rows=(
       Member("next",  "Node*", rowID="next"),
       Member("value", "int")
     )),
   ))

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())

.. hint::

   See :ref:`high-level help <STRUCT/Cartesian2D/Components/Structure>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Cartesian2D.Components.Style`
      |rarr| The style of a box.
"""
from __future__                             import annotations

from enum                                   import Flag
from textwrap                               import wrap
from typing                                 import ClassVar, Generator, Hashable, Iterable, Optional as Nullable, Union

from pyTooling.Decorators                   import InheritDocString, export, readonly
from pyTooling.Exceptions                   import DuplicateElementError, ElementNotFoundError
from pyTooling.MetaClasses                  import ExtendedType, abstractclass, abstractmethod
from pyTooling.Common                       import getFullyQualifiedName
from pyTooling.Cartesian2D                  import AlreadyOwnedError, BoundingBox2D, Cartesian2DError, Element2D, \
                                                   Offset2D, Point2D, Size2D, Vector2D
from pyTooling.Cartesian2D.Shapes           import Port
from pyTooling.Cartesian2D.Groups           import Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing          import CorneredPolygon, Fill, Font, LineSegment2D, Polyline, Text, \
                                                   TextAlignment, VerticalAnchor
from pyTooling.Cartesian2D.Components       import Component
from pyTooling.Cartesian2D.Components.Style import StructureStyle, TextStyle


@export
class DuplicateRowIDError(Cartesian2DError, DuplicateElementError):
	"""The exception is raised when a structure box gets a row with an ID, which another of its rows has already."""


@export
class RowNotFoundError(Cartesian2DError, ElementNotFoundError):
	"""The exception is raised when a structure box has no row with the requested ID."""


@export
class RowSide(Flag):
	"""
	The sides of a structure box, at which a row has ports.

	A row says by it, where it has ports, and a port's ID says by it, on which side the port is.
	"""

	Left =  1 << 0        #: The left side of the box.
	Right = 1 << 1        #: The right side of the box.
	Both =  Left | Right  #: The left and the right side of the box.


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
	parent's initializer. A row added to a box after it was drawn is in the next drawing.
	"""

	_PARENT_TYPE: ClassVar[tuple[type, ...]]  #: Types a parent of this class can have.

	_parent: Nullable[Union[StructureBox, BaseWithRows]]  #: The element holding this element, or ``None``.
	_box:    Nullable[StructureBox]                       #: The box this element is in, or ``None``.
	_rows:   list[Row]                                    #: Rows from top to bottom.

	def __init__(
		self,
		rows:   Nullable[Iterable[Row]] = None,
		*,
		parent: Nullable[Union[StructureBox, BaseWithRows]] = None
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
		self._box =    None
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
	def Parent(self) -> Nullable[Union[StructureBox, BaseWithRows]]:
		"""
		Read-only property to access the element holding this element (:attr:`_parent`).

		:returns: The box of a compartment, the compartment or row of a row, or ``None``, if it has no parent.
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

		:param row:                  The row.
		:raises DuplicateRowIDError: If the box has a row with the ID of the row or of one of its nested rows.
		"""
		if self._box is not None:
			self._box._RegisterRows((row, *row.IterateRows()))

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
		rows:     Nullable[Iterable[Row]] = None,
		parent:   Nullable[StructureBox] = None
	) -> None:
		"""
		Initializes a compartment from its headline and rows.

		:param headline:             Optional, text centered above the rows. Default: ``None``, no headline.
		:param rows:                 Optional, rows from top to bottom. Default: ``None``, no rows.
		:param parent:               Optional, the box the compartment is added to. Default: ``None``, no parent.
		:raises TypeError:           If parameter 'headline' is not of type :class:`str`.
		:raises ValueError:          If parameter 'headline' is empty.
		:raises TypeError:           If parameter 'rows' is not iterable.
		:raises ValueError:          If an element of parameter 'rows' is None.
		:raises TypeError:           If an element of parameter 'rows' is not of type :class:`Row`.
		:raises AlreadyOwnedError:   If an element of parameter 'rows' belongs to a compartment or row already.
		:raises TypeError:           If parameter 'parent' is not of type :class:`StructureBox`.
		:raises DuplicateRowIDError: If parameter 'parent' has a row with the ID of one of the rows.
		"""
		super().__init__(rows, parent=parent)

		if headline is not None:
			if not isinstance(headline, str):
				ex = TypeError("Parameter 'headline' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(headline)}'.")
				raise ex
			elif headline == "":
				raise ValueError("Parameter 'headline' is empty.")

		self._headline = headline

		if parent is not None:
			parent._AddCompartment(self)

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
	_portSides: RowSide                     #: Sides of the box, at which the row has ports.
	_isSection: bool                        #: ``True``, if a line is above the row.
	_style:     Nullable[TextStyle]         #: Style of the row's texts, or ``None`` for the style of the box.

	def __init__(
		self,
		cells:     Iterable[Nullable[Cell]],
		*,
		rowID:     Nullable[Hashable] = None,
		rows:      Nullable[Iterable[Row]] = None,
		portSides: RowSide = RowSide.Both,
		isSection: bool = False,
		style:     Nullable[TextStyle] = None,
		parent:    Nullable[Union[Compartment, Row]] = None
	) -> None:
		"""
		Initializes a row from its cells and nested rows.

		:param cells:                Cells from left to right, ``None`` for an empty one. Further columns are empty, too.
		:param rowID:                Optional, ID of the row, unique in its box. Default: ``None``, no ID.
		:param rows:                 Optional, nested rows from top to bottom. Default: ``None``, no nested rows.
		:param portSides:            Optional, sides of the box, at which the row has ports, if it has an ID. Default:
		                             ``RowSide.Both``.
		:param isSection:            Optional, if ``True``, a line above the row separates it from the rows above. Default:
		                             ``False``.
		:param style:                Optional, style of the row's texts. Default: ``None``, the style of the box.
		:param parent:               Optional, the compartment or row this row is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'cells' is None.
		:raises TypeError:           If parameter 'cells' is not iterable.
		:raises TypeError:           If an element of parameter 'cells' is not of type :class:`Cell`.
		:raises TypeError:           If parameter 'rowID' is not hashable.
		:raises TypeError:           If parameter 'rows' is not iterable.
		:raises ValueError:          If an element of parameter 'rows' is None.
		:raises TypeError:           If an element of parameter 'rows' is not of type :class:`Row`.
		:raises AlreadyOwnedError:   If an element of parameter 'rows' belongs to a compartment or row already.
		:raises ValueError:          If parameter 'portSides' is None.
		:raises TypeError:           If parameter 'portSides' is not of type :class:`RowSide`.
		:raises ValueError:          If parameter 'isSection' is None.
		:raises TypeError:           If parameter 'isSection' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'style' is not of type
		                             :class:`~pyTooling.Cartesian2D.Components.Style.TextStyle`.
		:raises TypeError:           If parameter 'parent' is not of type :class:`Compartment` or :class:`Row`.
		:raises DuplicateRowIDError: If the box of parameter 'parent' has a row with the ID of this row or of a nested row.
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

		if portSides is None:
			raise ValueError("Parameter 'portSides' is None.")
		elif not isinstance(portSides, RowSide):
			ex = TypeError("Parameter 'portSides' is not of type 'RowSide'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(portSides)}'.")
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
		self._portSides = portSides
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
	def PortSides(self) -> RowSide:
		"""
		Read-only property to access the sides of the box, at which the row has ports (:attr:`_portSides`).

		:returns: The sides. A row without an ID has no ports.
		"""
		return self._portSides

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
		portSides:    RowSide = RowSide.Both,
		isSection:    bool = False,
		style:        Nullable[TextStyle] = None,
		parent:       Nullable[Union[Compartment, Row]] = None
	) -> None:
		"""
		Initializes a row from the texts of a member.

		:param name:                 Name of the member.
		:param typeName:             Optional, name of the member's type. Default: ``None``, an empty cell.
		:param value:                Optional, value of the member. Default: ``None``, an empty cell.
		:param multiplicity:         Optional, how often the member occurs. Default: ``None``, an empty cell.
		:param rowID:                Optional, ID of the row, unique in its box. Default: ``None``, no ID.
		:param rows:                 Optional, nested rows from top to bottom. Default: ``None``, no nested rows.
		:param portSides:            Optional, sides of the box, at which the row has ports, if it has an ID. Default:
		                             ``RowSide.Both``.
		:param isSection:            Optional, if ``True``, a line above the row separates it from the rows above. Default:
		                             ``False``.
		:param style:                Optional, style of the row's texts. Default: ``None``, the style of the box.
		:param parent:               Optional, the compartment or row this row is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'name' is None.
		:raises TypeError:           If parameter 'name' is not of type :class:`str`.
		:raises ValueError:          If parameter 'name' is empty.
		:raises TypeError:           If parameter 'typeName' is not of type :class:`str`.
		:raises ValueError:          If parameter 'typeName' is empty.
		:raises TypeError:           If parameter 'value' is not of type :class:`str`.
		:raises ValueError:          If parameter 'value' is empty.
		:raises TypeError:           If parameter 'multiplicity' is not of type :class:`str`.
		:raises ValueError:          If parameter 'multiplicity' is empty.
		:raises TypeError:           If parameter 'rowID' is not hashable.
		:raises TypeError:           If parameter 'rows' is not iterable.
		:raises ValueError:          If an element of parameter 'rows' is None.
		:raises TypeError:           If an element of parameter 'rows' is not of type :class:`Row`.
		:raises AlreadyOwnedError:   If an element of parameter 'rows' belongs to a compartment or row already.
		:raises ValueError:          If parameter 'portSides' is None.
		:raises TypeError:           If parameter 'portSides' is not of type :class:`RowSide`.
		:raises ValueError:          If parameter 'isSection' is None.
		:raises TypeError:           If parameter 'isSection' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'style' is not of type
		                             :class:`~pyTooling.Cartesian2D.Components.Style.TextStyle`.
		:raises TypeError:           If parameter 'parent' is not of type :class:`Compartment` or :class:`Row`.
		:raises DuplicateRowIDError: If the box of parameter 'parent' has a row with the ID of this row or of a nested row.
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

		super().__init__(
			cells, rowID=rowID, rows=rows, portSides=portSides, isSection=isSection, style=style, parent=parent
		)


@export
class StructureBox(Component):
	"""
	A box for structured data: a header, and compartments of rows from top to bottom.

	The header shows the box' name on the left, its kind on the right, and a description below them. The cells of all rows
	are aligned in columns, which are as wide as their widest cell; the last column reaches to the right side of the box.

	The position of a row (:meth:`RowPosition`) is computed before the box is drawn, so a graph layout can connect rows.
	The group created by :meth:`Draw` has a :class:`~pyTooling.Cartesian2D.Shapes.Port` on both sides of a row with an ID,
	or on one, if the row says so (:attr:`Row.PortSides`). The port's ID is the tuple ``(rowID, RowSide.Left)`` or
	``(rowID, RowSide.Right)``. The ports of the header have ``None`` as row ID.
	"""

	_DESCRIPTION_WIDTH: ClassVar[int] = 37  #: Number of characters, to which a long description widens the box.

	_name:         str                             #: Name on the left of the header.
	_kind:         Nullable[str]                   #: Kind on the right of the header, or ``None``.
	_description:  Nullable[str]                   #: Text below the name, or ``None``.
	_style:        StructureStyle                  #: Style of the box.
	_compartments: list[Compartment]               #: Compartments from top to bottom.
	_rowsByID:     dict[Hashable, Row]             #: Rows having an ID, by their ID.
	_headerHeight: float                           #: Height of the header without the description.
	_lines:        Nullable[str]                   #: Description broken into lines, or ``None``.
	_bodyTop:      float                           #: Upper side of the first compartment.
	_columns:      list[tuple[float, float]]       #: Left and right side of each column.
	_separators:   list[float]                     #: Vertical positions of the lines, relative to the first compartment.
	_headlines:    list[tuple[str, float]]         #: Headlines and their vertical positions, likewise.
	_positions:    dict[Row, tuple[int, float]]    #: Nesting depth and vertical middle of each row, likewise.
	_brackets:     list[tuple[int, float, float]]  #: Nesting depth, first and last middle of nested rows, likewise.

	def __init__(
		self,
		name:         str,
		kind:         Nullable[str] = None,
		description:  Nullable[str] = None,
		*,
		compartments: Nullable[Iterable[Compartment]] = None,
		style:        Nullable[StructureStyle] = None
	) -> None:
		"""
		Initializes a box with its header and compartments.

		:param name:                 Name on the left of the header.
		:param kind:                 Optional, kind on the right of the header. Default: ``None``, no kind.
		:param description:          Optional, text below the name, which is wrapped to the width of the box. Default:
		                             ``None``, no description.
		:param compartments:         Optional, compartments from top to bottom. Default: ``None``, no compartments.
		:param style:                Optional, style of the box. Default: ``None``, the default style.
		:raises ValueError:          If parameter 'name' is None.
		:raises TypeError:           If parameter 'name' is not of type :class:`str`.
		:raises ValueError:          If parameter 'name' is empty.
		:raises TypeError:           If parameter 'kind' is not of type :class:`str`.
		:raises ValueError:          If parameter 'kind' is empty.
		:raises TypeError:           If parameter 'description' is not of type :class:`str`.
		:raises ValueError:          If parameter 'description' is empty.
		:raises TypeError:           If parameter 'compartments' is not iterable.
		:raises ValueError:          If an element of parameter 'compartments' is None.
		:raises TypeError:           If an element of parameter 'compartments' is not of type :class:`Compartment`.
		:raises AlreadyOwnedError:   If an element of parameter 'compartments' belongs to a box already.
		:raises DuplicateRowIDError: If two rows have the same ID.
		:raises TypeError:           If parameter 'style' is not of type
		                             :class:`~pyTooling.Cartesian2D.Components.Style.StructureStyle`.
		"""
		super().__init__()

		if name is None:
			raise ValueError("Parameter 'name' is None.")
		elif not isinstance(name, str):
			ex = TypeError("Parameter 'name' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
			raise ex
		elif name == "":
			raise ValueError("Parameter 'name' is empty.")

		for parameterName, text in (
			("kind",        kind),
			("description", description)
		):
			if text is not None:
				if not isinstance(text, str):
					ex = TypeError(f"Parameter '{parameterName}' is not of type 'str'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(text)}'.")
					raise ex
				elif text == "":
					raise ValueError(f"Parameter '{parameterName}' is empty.")

		if compartments is not None and not isinstance(compartments, Iterable):
			ex = TypeError("Parameter 'compartments' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(compartments)}'.")
			raise ex

		if style is not None and not isinstance(style, StructureStyle):
			ex = TypeError("Parameter 'style' is not of type 'StructureStyle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(style)}'.")
			raise ex

		self._name =         name
		self._kind =         kind
		self._description =  description
		self._style =        StructureStyle() if style is None else style
		self._compartments = []
		self._rowsByID =     {}

		if compartments is not None:
			for compartment in compartments:
				if compartment is None:
					raise ValueError("An element of parameter 'compartments' is None.")
				elif not isinstance(compartment, Compartment):
					ex = TypeError("An element of parameter 'compartments' is not of type 'Compartment'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(compartment)}'.")
					raise ex
				elif compartment._parent is not None:
					ex = AlreadyOwnedError("Compartment is owned by a box already.")
					ex.add_note(f"Got a compartment of box '{compartment._parent._name}'.")
					raise ex from ValueError("An element of parameter 'compartments' belongs to a box.")

				self._AddCompartment(compartment)
				compartment._parent = self

	@readonly
	def Name(self) -> str:
		"""
		Read-only property to access the box' name (:attr:`_name`).

		:returns: The name.
		"""
		return self._name

	@readonly
	def Kind(self) -> Nullable[str]:
		"""
		Read-only property to access the box' kind (:attr:`_kind`).

		:returns: The kind, or ``None``, if the header shows no kind.
		"""
		return self._kind

	@readonly
	def Description(self) -> Nullable[str]:
		"""
		Read-only property to access the box' description (:attr:`_description`).

		:returns: The description as given, or ``None``, if the box has no description.
		"""
		return self._description

	@readonly
	def Compartments(self) -> tuple[Compartment, ...]:
		"""
		Read-only property to return the compartments (:attr:`_compartments`).

		:returns: A tuple containing the compartments, from top to bottom.
		"""
		return tuple(self._compartments)

	@readonly
	def Style(self) -> StructureStyle:
		"""
		Read-only property to access the box' style (:attr:`_style`).

		:returns: The style.
		"""
		return self._style

	def IterateRows(self) -> Generator[Row, None, None]:
		"""
		Iterate all rows of the box, nested rows after the row holding them.

		:returns: A generator to iterate the rows from top to bottom.
		"""
		for compartment in self._compartments:
			yield from compartment.IterateRows()

	def RowPosition(self, rowID: Nullable[Hashable]) -> float:
		"""
		Return the vertical middle of a row, where a line starts or ends.

		:param rowID:             ID of the row, or ``None`` for the header with the box' name.
		:returns:                 The distance from the box' upper side.
		:raises TypeError:        If parameter 'rowID' is not hashable.
		:raises RowNotFoundError: If the box has no row with this ID.
		"""
		if not isinstance(rowID, Hashable):
			ex = TypeError("Parameter 'rowID' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rowID)}'.")
			raise ex

		if self._size is None:
			self._Arrange()

		if rowID is None:
			return self._headerHeight / 2

		try:
			row = self._rowsByID[rowID]
		except KeyError as cause:
			ex = RowNotFoundError("Structure box has no row with this ID.")
			ex.add_note(f"Got ID '{rowID}'.")
			raise ex from cause

		return self._bodyTop + self._positions[row][1]

	@InheritDocString(Component)
	def _CreateElements(self) -> list[Element2D[float]]:
		style =   self._style
		width =   self._size._width
		height =  self._size._height
		outline = (Point2D(0, 0), Point2D(width, 0), Point2D(width, height), Point2D(0, height))
		corners = {None: style._corner}

		shapes: list[Element2D[float]] = []
		if style._bodyFill is not None:
			shapes.append(CorneredPolygon(outline, corners, fill=style._bodyFill))

		if style._headerFill is not None:
			bottom = self._headerHeight
			shapes.append(CorneredPolygon(
				(Point2D(0, 0), Point2D(width, 0), Point2D(width, bottom), Point2D(0, bottom)),
				corners if height == bottom else {0: style._corner, 1: style._corner},
				fill=style._headerFill
			))

		self._DrawTexts(shapes)
		if style._separator is not None:
			self._DrawLines(shapes)

		self._DrawCells(shapes)
		if style._outline is not None:
			shapes.append(CorneredPolygon(outline, corners, stroke=style._outline))

		return shapes

	def _AddCompartment(self, compartment: Compartment) -> None:
		"""
		Add a compartment below the others.

		:param compartment:          The compartment.
		:raises DuplicateRowIDError: If the box has a row with the ID of one of the compartment's rows.
		"""
		self._RegisterRows(tuple(compartment.IterateRows()))
		self._compartments.append(compartment)
		compartment._box = self

	def _RegisterRows(self, rows: tuple[Row, ...]) -> None:
		"""
		Register new rows, so they are found by their ID and the box is arranged again.

		:param rows:                 The rows, including their nested rows.
		:raises DuplicateRowIDError: If the box has a row with the ID of a row, or two rows have the same ID.
		"""
		rowsByID = dict(self._rowsByID)
		for row in rows:
			if row._id is not None:
				if row._id in rowsByID:
					ex = DuplicateRowIDError("Structure box has a row with this ID already.")
					ex.add_note(f"Got ID '{row._id}' in box '{self._name}'.")
					raise ex

				rowsByID[row._id] = row

		for row in rows:
			row._box = self

		self._rowsByID = rowsByID
		self._size =     None

	def _Arrange(self) -> None:
		"""
		Compute the box' size, the columns, and the positions of everything in the box from the texts and elements.

		A row is as high as its highest cell plus the distance, which the row height leaves between two lines of text.
		"""
		style =       self._style
		distance =    style._rowHeight - style._font._size
		indentation = style._indentation

		def measure(content: str, font: Font) -> Size2D[float]:
			"""
			Nested function estimating the size of a text.

			:param content: The text.
			:param font:    The text's font.
			:returns:       The size.
			"""
			box = Text(Point2D(0, 0), content, font=font).BoundingBox
			return Size2D(box.Width, box.Height)

		self._separators = separators = []
		self._headlines =  headlines = []
		self._positions =  positions = {}
		self._brackets =   brackets = []

		widths: list[float] = []
		y =                   0

		def arrange(rows: Iterable[Row], depth: int) -> float:
			"""
			Nested function for recursion: it places rows below each other and widens the columns.

			:param rows:  The rows, at least one.
			:param depth: Number of rows they are nested in.
			:returns:     The vertical middle of the last row, which can be a nested one.
			"""
			nonlocal y

			for row in rows:
				if row._isSection and y > separators[-1]:
					separators.append(y)

				height = 0
				for index, cell in enumerate(row._cells):
					if cell is None:
						continue

					widths.extend([0] * (index + 1 - len(widths)))
					box =           cell._CreateElement(style, row._style)[1]
					height =        max(height, box.Height)
					widths[index] = max(widths[index], box.Width + (depth * indentation if index == 0 else 0))

				height =         max(style._rowHeight, height + distance)
				middle =         y + height / 2
				positions[row] = (depth, middle)
				y +=             height
				if len(row._rows) > 0:
					last = arrange(row._rows, depth + 1)
					brackets.append((depth, middle, last))
					middle = last

			return middle

		nameSize = measure(self._name, style._nameFont)
		width =    nameSize._width
		if self._kind is not None:
			width += style._columnGap + measure(self._kind, style._smallFont)._width

		for compartment in self._compartments:
			top = y
			separators.append(top)
			if (headline := compartment._headline) is not None:
				size =   measure(headline, style._smallFont)
				width =  max(width, size._width)
				height = size._height + distance
				headlines.append((headline, y + height / 2))
				y += height

			if len(compartment._rows) > 0:
				arrange(compartment._rows, 0)
			elif y == top:
				y += style._rowHeight / 2

		used =  [columnWidth for columnWidth in widths if columnWidth > 0]
		width = max(width, sum(used) + (len(used) - 1) * style._columnGap)

		self._lines =        None
		self._headerHeight = self._bodyTop = nameSize._height + distance + style._padding / 2
		if (description := self._description) is not None:
			font =           style._smallFont
			characterWidth = font._characterWidth * font._size
			paragraphs =     description.split("\n")
			characters =     max(
				int(width / characterWidth),
				min(self._DESCRIPTION_WIDTH, max(len(paragraph) for paragraph in paragraphs))
			)
			width =       max(width, characters * characterWidth)
			self._lines = "\n".join("\n".join(wrap(paragraph, characters)) for paragraph in paragraphs)
			self._bodyTop += measure(self._lines, font)._height + style._padding

		x =             style._padding
		self._columns = columns = []
		for columnWidth in widths:
			columns.append((x, x + columnWidth))
			if columnWidth > 0:
				x += columnWidth + style._columnGap

		if len(columns) > 0:
			columns[-1] = (columns[-1][0], style._padding + width)

		self._size = Size2D(width + 2 * style._padding, self._bodyTop + y)

	def _DrawTexts(self, shapes: list[Element2D[float]]) -> None:
		"""
		Draw the name, the kind, the description and the headlines.

		:param shapes: The shapes of the drawing, to which the texts are added.
		"""
		style =  self._style
		left =   style._padding
		right =  self._size._width - left
		middle = self._headerHeight / 2

		def addText(x: float, y: float, content: str, font: Font, fill: Fill, alignment: TextAlignment) -> None:
			"""
			Nested function adding a text, centered vertically.

			:param x:         Horizontal position of the text.
			:param y:         Vertical middle of the text.
			:param content:   The text.
			:param font:      The text's font.
			:param fill:      The text's color.
			:param alignment: Alignment at the horizontal position.
			"""
			shapes.append(Text(
				Point2D(x, y), content, font=font, alignment=alignment, anchor=VerticalAnchor.Middle, fill=fill
			))

		addText(left, middle, self._name, style._nameFont, style._textFill, TextAlignment.Left)
		if self._kind is not None:
			addText(right, middle, self._kind, style._smallFont, style._textFill, TextAlignment.Right)

		if self._lines is not None:
			middle = (self._headerHeight + self._bodyTop) / 2
			addText(left, middle, self._lines, style._smallFont, style._mutedFill, TextAlignment.Left)

		for headline, y in self._headlines:
			addText(
				(left + right) / 2, self._bodyTop + y, headline, style._smallFont, style._mutedFill, TextAlignment.Center
			)

	def _DrawLines(self, shapes: list[Element2D[float]]) -> None:
		"""
		Draw the lines above compartments and sections, and the lines beside nested rows.

		:param shapes: The shapes of the drawing, to which the lines are added.
		"""
		style = self._style
		width = self._size._width
		for separator in self._separators:
			y = self._bodyTop + separator
			shapes.append(LineSegment2D(Point2D(0, y), Point2D(width, y), stroke=style._separator))

		for depth, first, last in self._brackets:
			x =      style._padding + (depth + 0.25) * style._indentation
			top =    self._bodyTop + first + style._font._size / 2
			bottom = self._bodyTop + last
			shapes.append(Polyline(
				(Point2D(x, top), Point2D(x, bottom), Point2D(x + style._indentation / 2, bottom)), stroke=style._separator
			))

	def _DrawCells(self, shapes: list[Element2D[float]]) -> None:
		"""
		Draw the cells of all rows.

		:param shapes: The shapes of the drawing, to which the elements in the cells are added.
		"""
		style = self._style
		for row, (depth, middle) in self._positions.items():
			for index, cell in enumerate(row._cells):
				if cell is None:
					continue

				element, box = cell._CreateElement(style, row._style)
				left, right =  self._columns[index]
				if index == 0:
					left += depth * style._indentation

				if cell._alignment is TextAlignment.Left:
					x = left - box._minX
				elif cell._alignment is TextAlignment.Center:
					x = (left + right - box._minX - box._maxX) / 2
				else:
					x = right - box._maxX

				element.Move(Offset2D(x, self._bodyTop + middle - (box._minY + box._maxY) / 2))
				shapes.append(element)

	def _CreatePorts(self) -> list[Port[float]]:
		"""
		Create the ports of the header, and of the rows having an ID.

		:returns: A list of the ports, one for each side, pointing out of the box.
		"""
		width = self._size._width
		ports = []

		def addPorts(rowID: Nullable[Hashable], sides: RowSide) -> None:
			"""
			Nested function adding the ports of a row.

			:param rowID: ID of the row, or ``None`` for the header.
			:param sides: Sides of the box, at which the row has ports.
			"""
			y = self.RowPosition(rowID)
			if RowSide.Left in sides:
				ports.append(Port((rowID, RowSide.Left), Offset2D(0, y), direction=Vector2D(-1, 0)))

			if RowSide.Right in sides:
				ports.append(Port((rowID, RowSide.Right), Offset2D(width, y), direction=Vector2D(1, 0)))

		addPorts(None, RowSide.Both)
		for rowID, row in self._rowsByID.items():
			addPorts(rowID, row._portSides)

		return ports


Compartment._PARENT_TYPE = (StructureBox, )
Row._PARENT_TYPE =         (Compartment, Row)
