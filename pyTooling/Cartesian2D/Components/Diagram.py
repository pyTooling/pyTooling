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
# Copyright 2026-2027 Patrick Lehmann - Boetzingen, Germany                                                            #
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
A diagram: axes with ticks and labels, grid lines, titles and a legend around an empty plot area.

A :class:`DiagramBox` draws everything around the data, but doesn't know the data: the caller draws its shapes in the
plot area. An :class:`Axis` converts a value into a coordinate of the plot area. A :class:`TimeAxis` and a
:class:`NumberAxis` choose their ticks, and a :class:`CategoryAxis` has a name per category. Each of them can be
horizontal or vertical.

.. code-block:: Python

   timeAxis = TimeAxis(0, 600, 400, title="runtime", unit=TimeUnit.Minutes)
   rowAxis =  CategoryAxis(18, (Category("Build", categoryID="build"), Category("Test", categoryID="test")))
   box =      DiagramBox((timeAxis, rowAxis), title="Pipeline")

   left =   timeAxis.Position(150)
   right =  timeAxis.Position(420)
   middle = rowAxis.Position("test")
   LineSegment2D(Point2D(left, middle), Point2D(right, middle), stroke=Stroke(10), parent=box.PlotArea)

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())

.. hint::

   See :ref:`high-level help <STRUCT/Cartesian2D/Components/Diagram>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Cartesian2D.Components.Structure`
      |rarr| A box for structured data, which can be the legend of a diagram.
   :mod:`pyTooling.Cartesian2D.Components.Style`
      |rarr| The style of a diagram.
"""
from __future__                             import annotations

from decimal                                import Decimal
from enum                                   import Enum, Flag
from math                                   import ceil, floor, isclose, isfinite, log10
from typing                                 import ClassVar, Generator, Hashable, Iterable, Optional as Nullable, Self

from pyTooling.Decorators                   import InheritDocString, export, readonly
from pyTooling.Exceptions                   import DuplicateElementError, ElementNotFoundError, EmptyError, \
                                                   NotInSameHierarchyError
from pyTooling.MetaClasses                  import ExtendedType, abstractclass, abstractmethod
from pyTooling.Common                       import getFullyQualifiedName
from pyTooling.Warning                      import Warning, WarningCollector
from pyTooling.Cartesian2D                  import AlreadyOwnedError, BoundingBox2D, Cartesian2DError, Element2D, \
                                                   Offset2D, Point2D, Size2D
from pyTooling.Cartesian2D.Groups           import Canvas2D, Group2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing          import Fill, Font, LineSegment2D, Polyline, Rectangle, Text, \
                                                   TextAlignment, VerticalAnchor
from pyTooling.Cartesian2D.Components       import Component
from pyTooling.Cartesian2D.Components.Style import DiagramStyle, TextStyle


@export
class DuplicateCategoryIDError(Cartesian2DError, DuplicateElementError):
	"""The exception is raised when an axis gets a category with an ID, which another of its categories has already."""


@export
class CategoryNotFoundError(Cartesian2DError, ElementNotFoundError):
	"""The exception is raised when an axis has no category with the requested ID."""


@export
class EmptyAxisError(Cartesian2DError, EmptyError):
	"""The exception is raised when a diagram is measured or drawn, whose category axis has no categories."""


@export
class DuplicateAxisError(Cartesian2DError, DuplicateElementError):
	"""The exception is raised when a diagram gets an axis at a side, at which it has an axis already."""


@export
class MissingAxisError(Cartesian2DError):
	"""The exception is raised when a diagram is measured or drawn, which has no horizontal or no vertical axis."""


@export
class AxisLengthError(Cartesian2DError):
	"""The exception is raised when a diagram is measured or drawn, whose opposite axes have different lengths."""


@export
class NotInSameDiagramError(Cartesian2DError, NotInSameHierarchyError):
	"""The exception is raised when a diagram gets an element, whose axes aren't both in this diagram."""


@export
class OutOfRangeError(Cartesian2DError):
	"""The exception is raised when a diagram is drawn, and a value is outside of its axis."""


@export
class LegendOverlapWarning(Warning):
	"""
	Warning emitted when a diagram is drawn, whose legend covers shapes in the plot area, or is larger than the plot area.

	.. attention::

	   It's a non-critical warning: without a :class:`~pyTooling.Warning.WarningCollector` up the call-hierarchy, it's
	   dropped silently. The legend is drawn nevertheless.
	"""

	_shapeCount: int  #: Number of the covered shapes and parts of a line.

	def __init__(self, message: str, /, *, shapeCount: int) -> None:
		"""
		Initializes the warning with the number of covered shapes.

		:param message:    The warning's message.
		:param shapeCount: Number of the covered shapes and parts of a line.
		"""
		super().__init__(message)
		self._shapeCount = shapeCount

	@readonly
	def ShapeCount(self) -> int:
		"""
		Read-only property to access the number of the covered shapes and parts of a line (:attr:`_shapeCount`).

		:returns: The number. It's ``0``, if the legend is only larger than the plot area.
		"""
		return self._shapeCount


@export
class AxisSide(Flag):
	"""The sides of the plot area, at which an axis is drawn. A long diagram can have the same axis on both sides."""

	Top =    1 << 0  #: Above the plot area.
	Bottom = 1 << 1  #: Below the plot area.
	Left =   1 << 2  #: On the left of the plot area.
	Right =  1 << 3  #: On the right of the plot area.


@export
class AxisCrossing(Enum):
	"""
	The place, at which the line of an axis crosses the plot area.

	The labels are always beside the plot area, so they don't cover the data.
	"""

	Side = 0  #: At the side of the plot area.
	Zero = 1  #: At the zero of the crossed axis, if it's between its ends, else at the side of the plot area.


@export
class LegendPosition(Enum):
	"""
	The position of a diagram's legend: below the diagram, or in a corner of the plot area.

	In a corner, the legend is in front of the data, and the grid lines end at it.
	"""

	Below =      0  #: Below the diagram, in a room of its own.
	UpperRight = 1  #: In the upper right corner of the plot area.
	UpperLeft =  2  #: In the upper left corner of the plot area.
	LowerLeft =  3  #: In the lower left corner of the plot area.
	LowerRight = 4  #: In the lower right corner of the plot area.


@export
class TimeUnit(Enum):
	"""The unit of the labels of a time axis."""

	Milliseconds = 0, "ms",  0.001  #: Milliseconds.
	Seconds =      1, "s",   1      #: Seconds.
	Minutes =      2, "min", 60     #: Minutes.
	Hours =        3, "h",   3600   #: Hours.
	Days =         4, "d",   86400  #: Days.

	def __new__(cls, value: int, symbol: str, seconds: float) -> Self:
		"""
		Create a member from its number, symbol and duration.

		:param value:   Number of the member.
		:param symbol:  Symbol of the unit.
		:param seconds: Duration of the unit in seconds.
		:returns:       The member.
		"""
		member =          object.__new__(cls)
		member._value_ =  value
		member._symbol =  symbol
		member._seconds = seconds
		return member

	@readonly
	def Symbol(self) -> str:
		"""
		Read-only property to access the symbol of the unit.

		:returns: The symbol.
		"""
		return self._symbol

	@readonly
	def InSeconds(self) -> float:
		"""
		Read-only property to access the duration of the unit.

		:returns: The duration in seconds.
		"""
		return self._seconds


_TimeUnit = TimeUnit
"""
Alias of :class:`TimeUnit` for annotations in a class with a property named ``TimeUnit``, which the class body binds.
"""

_LegendPosition = LegendPosition
"""Alias of :class:`LegendPosition` for the same reason."""


@export
class Tick(metaclass=ExtendedType, slots=True):
	"""
	A tick of an axis: its coordinate, the value there, and the label beside it.

	A **primary** tick has a label, and a grid line in the plot area. A **secondary** tick between two primary ones is
	shorter, and has neither.

	The axis computes its ticks for a style (:meth:`RangeAxis.ComputeTicks`) and doesn't own them, so a tick has no
	parent.

	It can't be changed after creation.
	"""

	_position: float          #: Coordinate in the plot area.
	_value:    float          #: Value on the axis.
	_label:    Nullable[str]  #: Text beside the tick, or ``None`` for a secondary tick.

	def __init__(self, position: float, value: float, label: Nullable[str] = None) -> None:
		"""
		Initializes a tick.

		:param position:    Coordinate in the plot area.
		:param value:       Value on the axis.
		:param label:       Optional, text beside the tick. Default: ``None``, which creates a secondary tick.
		:raises ValueError: If parameter 'position' is None.
		:raises TypeError:  If parameter 'position' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'value' is None.
		:raises TypeError:  If parameter 'value' is not of type :class:`float` or :class:`int`.
		:raises TypeError:  If parameter 'label' is not of type :class:`str`.
		"""
		for name, number in (
			("position", position),
			("value",    value)
		):
			if number is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(number, (int, float)):
				ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(number)}'.")
				raise ex

		if label is not None and not isinstance(label, str):
			ex = TypeError("Parameter 'label' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(label)}'.")
			raise ex

		self._position = position
		self._value =    value
		self._label =    label

	@readonly
	def Position(self) -> float:
		"""
		Read-only property to access the coordinate in the plot area (:attr:`_position`).

		:returns: The coordinate.
		"""
		return self._position

	@readonly
	def Value(self) -> float:
		"""
		Read-only property to access the value on the axis (:attr:`_value`).

		:returns: The value.
		"""
		return self._value

	@readonly
	def Label(self) -> Nullable[str]:
		"""
		Read-only property to access the text beside the tick (:attr:`_label`).

		:returns: The text, or ``None`` for a secondary tick.
		"""
		return self._label

	@readonly
	def IsPrimary(self) -> bool:
		"""
		Read-only property to return, if it's a primary tick, which has a label (:attr:`_label`).

		:returns: ``True`` for a primary tick, ``False`` for a secondary one.
		"""
		return self._label is not None


@export
@abstractclass
class Axis(metaclass=ExtendedType, slots=True):
	"""
	Abstract base-class of a diagram's axis.

	An axis has a :attr:`Length`, and a method ``Position``, which converts a value into a coordinate from 0 to this
	length. The coordinates of a horizontal axis are counted from left to right, those of a vertical one from top to
	bottom. The :attr:`Unit` of its values is drawn behind the title, like *runtime in min*.

	The :attr:`Side` says, if the axis is horizontal or vertical (:attr:`IsHorizontal`). The :attr:`Crossing` says, where
	its line crosses the plot area, if the crossed axis has negative values.

	An axis belongs to one diagram, its :attr:`Parent`. It's added to the diagram either by creating it with parameter
	``parent``, or by giving it to the diagram's initializer.

	A derived class draws itself: its labels at a side in :meth:`_CreateLabels`, and its lines or stripes behind the data
	in :meth:`_CreateGrid`. It registers itself in its parent as the last step of its initializer.
	"""

	_side:     AxisSide              #: Sides of the plot area, at which the axis is drawn.
	_title:    Nullable[str]         #: Title of the axis, or ``None``.
	_hasGrid:  bool                  #: ``True``, if grid lines or stripes of the axis are drawn in the plot area.
	_crossing: AxisCrossing          #: Place, at which the line of the axis crosses the plot area.
	_parent:   Nullable[DiagramBox]  #: The diagram this axis belongs to, or ``None``.

	def __init__(
		self,
		side:     AxisSide,
		title:    Nullable[str] = None,
		*,
		hasGrid:  bool = True,
		crossing: AxisCrossing = AxisCrossing.Zero,
		parent:   Nullable[DiagramBox] = None
	) -> None:
		"""
		Initializes the side and the title of an axis; the derived class registers itself in its parent.

		:param side:        Sides of the plot area, at which the axis is drawn.
		:param title:       Optional, title of the axis. Default: ``None``, no title.
		:param hasGrid:     Optional, ``False`` leaves out the grid lines or stripes of the axis. Default: ``True``.
		:param crossing:    Optional, place, at which the line of the axis crosses the plot area. Default:
		                    ``AxisCrossing.Zero``.
		:param parent:      Optional, the diagram this axis is added to. Default: ``None``, no parent.
		:raises ValueError: If parameter 'side' is None.
		:raises TypeError:  If parameter 'side' is not of type :class:`AxisSide`.
		:raises ValueError: If parameter 'side' is neither horizontal nor vertical. |br|
		                    Use ``AxisSide.Top``, ``AxisSide.Bottom`` or both, or use ``AxisSide.Left``,
		                    ``AxisSide.Right`` or both.
		:raises TypeError:  If parameter 'title' is not of type :class:`str`.
		:raises ValueError: If parameter 'title' is empty.
		:raises ValueError: If parameter 'hasGrid' is None.
		:raises TypeError:  If parameter 'hasGrid' is not of type :class:`bool`.
		:raises ValueError: If parameter 'crossing' is None.
		:raises TypeError:  If parameter 'crossing' is not of type :class:`AxisCrossing`.
		:raises TypeError:  If parameter 'parent' is not of type :class:`DiagramBox`.
		"""
		if side is None:
			raise ValueError("Parameter 'side' is None.")
		elif not isinstance(side, AxisSide):
			ex = TypeError("Parameter 'side' is not of type 'AxisSide'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(side)}'.")
			raise ex
		elif side == AxisSide(0) or not any(side in pair for pair in (
			AxisSide.Top | AxisSide.Bottom,
			AxisSide.Left | AxisSide.Right
		)):
			ex = ValueError("Parameter 'side' is neither horizontal nor vertical.")
			ex.add_note(f"Got value '{side}'.")
			ex.add_note("Use 'AxisSide.Top', 'AxisSide.Bottom' or both, or use 'AxisSide.Left', 'AxisSide.Right' or both.")
			raise ex

		if title is not None:
			if not isinstance(title, str):
				ex = TypeError("Parameter 'title' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(title)}'.")
				raise ex
			elif title == "":
				raise ValueError("Parameter 'title' is empty.")

		if hasGrid is None:
			raise ValueError("Parameter 'hasGrid' is None.")
		elif not isinstance(hasGrid, bool):
			ex = TypeError("Parameter 'hasGrid' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(hasGrid)}'.")
			raise ex

		if crossing is None:
			raise ValueError("Parameter 'crossing' is None.")
		elif not isinstance(crossing, AxisCrossing):
			ex = TypeError("Parameter 'crossing' is not of type 'AxisCrossing'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(crossing)}'.")
			raise ex

		if parent is not None and not isinstance(parent, DiagramBox):
			ex = TypeError("Parameter 'parent' is not of type 'DiagramBox'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
			raise ex

		self._side =     side
		self._title =    title
		self._hasGrid =  hasGrid
		self._crossing = crossing
		self._parent =   None

	@readonly
	def Side(self) -> AxisSide:
		"""
		Read-only property to access the sides of the plot area, at which the axis is drawn (:attr:`_side`).

		:returns: One side, or two opposite sides.
		"""
		return self._side

	@readonly
	def IsHorizontal(self) -> bool:
		"""
		Read-only property to return, if the axis is horizontal (:attr:`_side`).

		:returns: ``True`` for an axis at the top or bottom, ``False`` for an axis on the left or right.
		"""
		return self._side in AxisSide.Top | AxisSide.Bottom

	@readonly
	def Title(self) -> Nullable[str]:
		"""
		Read-only property to access the title of the axis (:attr:`_title`).

		:returns: The title, or ``None``, if the axis has no title.
		"""
		return self._title

	@readonly
	def HasGrid(self) -> bool:
		"""
		Read-only property to access, if the grid lines or stripes of the axis are drawn in the plot area
		(:attr:`_hasGrid`).

		:returns: ``True``, if they are drawn. The style of the diagram can leave them out nevertheless.
		"""
		return self._hasGrid

	@readonly
	def Crossing(self) -> AxisCrossing:
		"""
		Read-only property to access the place, at which the line of the axis crosses the plot area (:attr:`_crossing`).

		:returns: The place. The line is at the side, if the crossed axis has no zero between its ends.
		"""
		return self._crossing

	@readonly
	def Parent(self) -> Nullable[DiagramBox]:
		"""
		Read-only property to access the diagram this axis belongs to (:attr:`_parent`).

		:returns: The diagram, or ``None``, if the axis has no parent.
		"""
		return self._parent

	@readonly
	def Unit(self) -> Nullable[str]:
		"""
		Read-only property to return the unit of the values, as it's drawn behind the title.

		:returns: The unit, or ``None``, if the values have no unit. By default, an axis has no unit.
		"""
		return None

	@readonly
	@abstractmethod
	def Length(self) -> float:
		"""
		Read-only property to return the length of the axis, which is the width or height of the plot area.

		:returns: The length.
		"""

	@abstractmethod
	def ComputeThickness(self, style: DiagramStyle) -> float:
		"""
		Compute the room, which the axis with its labels and title needs at each of its sides.

		It's the height of a horizontal axis, and the width of a vertical one. It's computed from the fonts'
		:attr:`~pyTooling.Cartesian2D.Drawing.Font.CharacterWidth`.

		:param style:       The style of the diagram.
		:returns:           The height or width.
		:raises ValueError: If parameter 'style' is None.
		:raises TypeError:  If parameter 'style' is not of type
		                    :class:`~pyTooling.Cartesian2D.Components.Style.DiagramStyle`.
		"""

	@abstractmethod
	def _LabelDistance(self, style: DiagramStyle) -> float:
		"""
		Compute the distance of a label from the side of the plot area.

		:param style: The style of the diagram.
		:returns:     The distance.
		"""

	def _Overhang(self, style: DiagramStyle) -> tuple[float, float]:
		"""
		Compute how far the labels and the title reach beyond both ends of the axis.

		:param style: The style of the diagram.
		:returns:     A 2-tuple consisting of:

		              * The distance at the left or upper end.
		              * The distance at the right or lower end. By default, both are 0, if the title fits.
		"""
		if self._CornerCaption() is not None or (caption := self._Caption()) is None:
			return 0.0, 0.0

		overhang = max(0.0, (self._TextWidth(caption, style._smallFont) - self.Length) / 2)
		return overhang, overhang

	def _ZeroPosition(self) -> Nullable[float]:
		"""
		Return the coordinate of zero.

		:returns: The coordinate, or ``None``, if zero isn't between the ends. By default, an axis has no zero.
		"""
		return None

	def _CrossingPosition(self) -> Nullable[float]:
		"""
		Return the coordinate of the crossed axis, at which the line of this axis is drawn.

		If two different axes are crossed, the one at the top or on the left is taken first.

		:returns: The coordinate, or ``None``, if the line is at the side of the plot area.
		"""
		if self._crossing is AxisCrossing.Side or (parent := self._parent) is None:
			return None

		for axis in (parent.LeftAxis, parent.RightAxis) if self.IsHorizontal else (parent.TopAxis, parent.BottomAxis):
			if axis is not None and (position := axis._ZeroPosition()) is not None:
				return position

		return None

	@abstractmethod
	def _CreateLine(self, style: DiagramStyle, side: AxisSide, left: float, top: float) -> list[Element2D[float]]:
		"""
		Draw the line of the axis with its ticks.

		:param style: The style of the diagram.
		:param side:  The side, a single one.
		:param left:  Left end of the line of a horizontal axis, or horizontal position of a vertical one.
		:param top:   Upper end of the line of a vertical axis, or vertical position of a horizontal one.
		:returns:     A list of new elements. It's empty, if the style has no line.
		"""

	@abstractmethod
	def _CreateLabels(
		self, style: DiagramStyle, side: AxisSide, left: float, top: float, thickness: float
	) -> list[Element2D[float]]:
		"""
		Draw the axis with its labels at one side of the plot area. Its line is drawn, if it's at this side.

		:param style:     The style of the diagram.
		:param side:      The side, a single one.
		:param left:      Left side of the room for the axis.
		:param top:       Upper side of the room for the axis.
		:param thickness: Height of the room for a horizontal axis, width of the room for a vertical one.
		:returns:         A list of new elements, from back to front.
		"""

	@abstractmethod
	def _CreateGrid(
		self, style: DiagramStyle, left: float, top: float, right: float, bottom: float
	) -> list[Element2D[float]]:
		"""
		Draw the lines or stripes of the axis, which are behind the data.

		:param style:  The style of the diagram.
		:param left:   Left side of the plot area.
		:param top:    Upper side of the plot area.
		:param right:  Right side of the plot area.
		:param bottom: Lower side of the plot area.
		:returns:      A list of new elements. It's empty, if the style has no lines or stripes.
		"""

	def _Caption(self) -> Nullable[str]:
		"""
		Compose the text describing the axis: the title and the unit.

		:returns: The text, or ``None``, if nothing is drawn.
		"""
		if self._title is None or (unit := self.Unit) is None:
			return self._title

		return f"{self._title} in {unit}"

	def _CornerCaption(self) -> Nullable[str]:
		"""
		Return the text describing the axis, if it's drawn in the corner beside the labels of the crossing axis.

		:returns: The text, or ``None``, if the axis draws it itself. By default, an axis draws it behind its labels.
		"""
		return None

	def _CreateCaption(self, caption: str, style: DiagramStyle, side: AxisSide, left: float, top: float) -> Text[float]:
		"""
		Create the title of the axis at its middle. The title of a vertical axis is read from bottom to top.

		:param caption: The title with the unit.
		:param style:   The style of the diagram.
		:param side:    The side, a single one.
		:param left:    Left side of the plot area, or for a vertical axis the side of the title facing the labels.
		:param top:     Upper side of the plot area, or for a horizontal axis the side of the title facing the labels.
		:returns:       A new text.
		"""
		if self.IsHorizontal:
			position = Point2D(left + self.Length / 2, top)
			rotation = 0
		else:
			position = Point2D(left, top + self.Length / 2)
			rotation = -90

		return Text(
			position, caption, font=style._smallFont, fill=style._mutedFill, alignment=TextAlignment.Center,
			anchor=VerticalAnchor.Bottom if side in AxisSide.Top | AxisSide.Left else VerticalAnchor.Top, rotation=rotation
		)

	@staticmethod
	def _CreateArea(minX: float, minY: float, maxX: float, maxY: float, fill: Nullable[Fill] = None) -> Rectangle[float]:
		"""
		Create a rectangle without an outline.

		:param minX: Left side.
		:param minY: Upper side.
		:param maxX: Right side.
		:param maxY: Lower side.
		:param fill: Optional, color of the area. Default: ``None``, transparent.
		:returns:    A new rectangle.
		"""
		return Rectangle(Point2D(minX, minY), Point2D(maxX, minY), Point2D(maxX, maxY), Point2D(minX, maxY), fill=fill)

	@staticmethod
	def _TextWidth(content: str, font: Font) -> float:
		"""
		Estimate the width of a text.

		:param content: The text.
		:param font:    The text's font.
		:returns:       The width.
		"""
		return Text(Point2D(0, 0), content, font=font).BoundingBox.Width


@export
@abstractclass
class RangeAxis(Axis):
	"""
	Abstract base-class of an axis of numbers between a begin and an end, like a :class:`TimeAxis` or :class:`NumberAxis`.

	A horizontal axis begins at its left end, and a vertical one at its lower end.

	The axis chooses the distance of its ticks (:meth:`ComputeTicks`): round, and far enough apart, so the labels don't
	overlap. A derived class formats a value as label in :meth:`_FormatLabel`, and can have further round distances in
	:meth:`_IterateSteps`.
	"""

	_DECIMAL_STEPS:      ClassVar[tuple[tuple[int, int], ...]] = (
		(10, 2),
		(20, 5),
		(50, 10)
	)                                             #: Distances of primary and secondary ticks, times a power of ten.
	_LABEL_GAP:          ClassVar[float] = 2.0    #: Distance of a label from its tick.
	_PRIMARY_DISTANCE:   ClassVar[float] = 30.0   #: Smallest distance of two primary ticks of a horizontal axis.
	_SECONDARY_DISTANCE: ClassVar[float] = 4.0    #: Smallest distance of two secondary ticks.

	_begin:  float  #: Value at the left or lower end.
	_end:    float  #: Value at the right or upper end.
	_length: float  #: Length of the axis.

	def __init__(
		self,
		begin:    float,
		end:      float,
		length:   float,
		side:     AxisSide,
		title:    Nullable[str] = None,
		*,
		hasGrid:  bool = True,
		crossing: AxisCrossing = AxisCrossing.Zero,
		parent:   Nullable[DiagramBox] = None
	) -> None:
		"""
		Initializes the range and the length of an axis; the derived class registers itself in its parent.

		:param begin:       Value at the left or lower end.
		:param end:         Value at the right or upper end.
		:param length:      Length of the axis, which is the width or height of the plot area.
		:param side:        Sides of the plot area, at which the axis is drawn.
		:param title:       Optional, title of the axis. Default: ``None``, no title.
		:param hasGrid:     Optional, ``False`` leaves out the grid lines at the primary ticks. Default: ``True``.
		:param crossing:    Optional, place, at which the line of the axis crosses the plot area. Default:
		                    ``AxisCrossing.Zero``.
		:param parent:      Optional, the diagram this axis is added to. Default: ``None``, no parent.
		:raises ValueError: If parameter 'begin' is None.
		:raises TypeError:  If parameter 'begin' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'begin' isn't finite.
		:raises ValueError: If parameter 'end' is None.
		:raises TypeError:  If parameter 'end' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'end' isn't finite.
		:raises ValueError: If parameter 'end' isn't greater than parameter 'begin'.
		:raises ValueError: If parameter 'length' is None.
		:raises TypeError:  If parameter 'length' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'length' isn't finite.
		:raises ValueError: If parameter 'length' isn't positive.
		:raises ValueError: If parameter 'side' is None.
		:raises TypeError:  If parameter 'side' is not of type :class:`AxisSide`.
		:raises ValueError: If parameter 'side' is neither horizontal nor vertical.
		:raises TypeError:  If parameter 'title' is not of type :class:`str`.
		:raises ValueError: If parameter 'title' is empty.
		:raises ValueError: If parameter 'hasGrid' is None.
		:raises TypeError:  If parameter 'hasGrid' is not of type :class:`bool`.
		:raises ValueError: If parameter 'crossing' is None.
		:raises TypeError:  If parameter 'crossing' is not of type :class:`AxisCrossing`.
		:raises TypeError:  If parameter 'parent' is not of type :class:`DiagramBox`.
		"""
		super().__init__(side, title, hasGrid=hasGrid, crossing=crossing, parent=parent)

		for name, number in (
			("begin",  begin),
			("end",    end),
			("length", length)
		):
			if number is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(number, (int, float)):
				ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(number)}'.")
				raise ex
			elif not isfinite(number):
				ex = ValueError(f"Parameter '{name}' isn't finite.")
				ex.add_note(f"Got value '{number}'.")
				raise ex

		if end <= begin:
			ex = ValueError("Parameter 'end' isn't greater than parameter 'begin'.")
			ex.add_note(f"Got begin '{begin}' and end '{end}'.")
			raise ex

		if length <= 0:
			ex = ValueError("Parameter 'length' isn't positive.")
			ex.add_note(f"Got value '{length}'.")
			raise ex

		self._begin =  begin
		self._end =    end
		self._length = length

	@readonly
	def Begin(self) -> float:
		"""
		Read-only property to access the value at the left or lower end (:attr:`_begin`).

		:returns: The value.
		"""
		return self._begin

	@readonly
	def End(self) -> float:
		"""
		Read-only property to access the value at the right or upper end (:attr:`_end`).

		:returns: The value.
		"""
		return self._end

	@readonly
	def Length(self) -> float:
		"""
		Read-only property to access the length of the axis: the width or height of the plot area (:attr:`_length`).

		:returns: The length.
		"""
		return self._length

	def Position(self, value: float) -> float:
		"""
		Convert a value into a coordinate of the plot area.

		:param value:       The value. A value outside of the axis gives a coordinate outside of the plot area.
		:returns:           The distance from the left side of the plot area, or from the upper side for a vertical axis.
		:raises ValueError: If parameter 'value' is None.
		:raises TypeError:  If parameter 'value' is not of type :class:`float` or :class:`int`.
		"""
		if value is None:
			raise ValueError("Parameter 'value' is None.")
		elif not isinstance(value, (int, float)):
			ex = TypeError("Parameter 'value' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(value)}'.")
			raise ex

		distance = value - self._begin if self.IsHorizontal else self._end - value
		return distance / (self._end - self._begin) * self._length

	def ComputeTicks(self, style: DiagramStyle) -> tuple[Tick, ...]:
		"""
		Compute the primary and secondary ticks.

		For the primary ticks, the smallest round distance is taken, at which their labels don't overlap. On a horizontal
		axis, it's at least 30 points.

		Each distance of the primary ticks has one of the secondary ticks, e.g. a secondary tick every 2 seconds for a
		primary tick every 10 seconds. Secondary ticks are left out, if they are closer than 4 points, or if the style gives
		them no length.

		:param style:       The style of the diagram.
		:returns:           A tuple containing the primary and secondary ticks, in the order of their values.
		:raises ValueError: If parameter 'style' is None.
		:raises TypeError:  If parameter 'style' is not of type
		                    :class:`~pyTooling.Cartesian2D.Components.Style.DiagramStyle`.
		"""
		if style is None:
			raise ValueError("Parameter 'style' is None.")
		elif not isinstance(style, DiagramStyle):
			ex = TypeError("Parameter 'style' is not of type 'DiagramStyle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(style)}'.")
			raise ex

		step, distance, digits = self._ChooseStep(style)
		unit =  self._UnitSize()
		begin = self._begin / unit
		end =   self._end / unit
		if style._secondaryTickLength == 0 or distance / (end - begin) * self._length < self._SECONDARY_DISTANCE:
			distance = step

		# the tolerance keeps a tick at the end of the axis, if the division isn't exact
		first =    ceil(begin / distance - 1e-6)
		last =     floor(end / distance + 1e-6)
		count =    round(step / distance)
		decimals = 6 - floor(log10(distance))
		ticks =    []
		for index in range(first, last + 1):
			number = round(index * distance, decimals)
			value =  number * unit
			label =  self._FormatLabel(number, digits) if index % count == 0 else None
			ticks.append(Tick(self.Position(value), value, label))

		return tuple(ticks)

	@InheritDocString(Axis)
	def ComputeThickness(self, style: DiagramStyle) -> float:
		if style is None:
			raise ValueError("Parameter 'style' is None.")
		elif not isinstance(style, DiagramStyle):
			ex = TypeError("Parameter 'style' is not of type 'DiagramStyle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(style)}'.")
			raise ex

		thickness = self._CaptionDistance(style)
		if self._Caption() is None:
			return thickness - self._CaptionGap(style)

		return thickness + style._smallFont._size

	@InheritDocString(Axis)
	def _LabelDistance(self, style: DiagramStyle) -> float:
		return max(style._primaryTickLength, style._secondaryTickLength) + self._LABEL_GAP

	def _CaptionGap(self, style: DiagramStyle) -> float:
		"""
		Compute the distance between the labels and the title.

		:param style: The style of the diagram.
		:returns:     The distance.
		"""
		return style._padding / 2 if self.IsHorizontal else style._padding

	def _CaptionDistance(self, style: DiagramStyle) -> float:
		"""
		Compute the distance of the title from the side of the plot area: the labels are between them.

		:param style: The style of the diagram.
		:returns:     The distance.
		"""
		if self.IsHorizontal:
			size = style._smallFont._size
		else:
			widths = [self._TextWidth(tick._label, style._smallFont) for tick in self.ComputeTicks(style) if tick.IsPrimary]
			size =   max(widths, default=0.0)

		return self._LabelDistance(style) + size + self._CaptionGap(style)

	@InheritDocString(Axis)
	def _Overhang(self, style: DiagramStyle) -> tuple[float, float]:
		first, last = super()._Overhang(style)
		for tick in self.ComputeTicks(style):
			if tick._label is not None:
				half =  (self._TextWidth(tick._label, style._smallFont) if self.IsHorizontal else style._smallFont._size) / 2
				first = max(first, half - tick._position)
				last =  max(last, half + tick._position - self._length)

		return first, last

	@InheritDocString(Axis)
	def _ZeroPosition(self) -> Nullable[float]:
		return self.Position(0) if self._begin < 0 < self._end else None

	@InheritDocString(Axis)
	def _CreateLine(self, style: DiagramStyle, side: AxisSide, left: float, top: float) -> list[Element2D[float]]:
		if style._axisLine is None:
			return []

		direction = -1 if side in AxisSide.Top | AxisSide.Left else 1
		if self.IsHorizontal:
			lines = [(Point2D(left, top), Point2D(left + self._length, top))]
		else:
			lines = [(Point2D(left, top), Point2D(left, top + self._length))]

		for tick in self.ComputeTicks(style):
			length = direction * (style._secondaryTickLength if tick._label is None else style._primaryTickLength)
			if length == 0:
				continue

			if self.IsHorizontal:
				x = left + tick._position
				lines.append((Point2D(x, top), Point2D(x, top + length)))
			else:
				y = top + tick._position
				lines.append((Point2D(left, y), Point2D(left + length, y)))

		return [LineSegment2D(start, end, stroke=style._axisLine) for start, end in lines]

	@InheritDocString(Axis)
	def _CreateLabels(
		self, style: DiagramStyle, side: AxisSide, left: float, top: float, thickness: float
	) -> list[Element2D[float]]:
		isHorizontal = self.IsHorizontal
		isFirst =      side in AxisSide.Top | AxisSide.Left
		direction =    -1 if isFirst else 1
		line =         (top if isHorizontal else left) + (thickness if isFirst else 0)
		shapes =       []
		if self._CrossingPosition() is None:
			shapes = self._CreateLine(style, side, left, line) if isHorizontal else self._CreateLine(style, side, line, top)

		if isHorizontal:
			alignment = TextAlignment.Center
			anchor =    VerticalAnchor.Bottom if isFirst else VerticalAnchor.Top
		else:
			alignment = TextAlignment.Right if isFirst else TextAlignment.Left
			anchor =    VerticalAnchor.Middle

		across = line + direction * self._LabelDistance(style)
		for tick in self.ComputeTicks(style):
			if tick._label is not None:
				position = Point2D(left + tick._position, across) if isHorizontal else Point2D(across, top + tick._position)
				shapes.append(Text(
					position, tick._label, font=style._smallFont, fill=style._textFill, alignment=alignment, anchor=anchor
				))

		if (caption := self._Caption()) is not None:
			across = line + direction * self._CaptionDistance(style)
			if isHorizontal:
				shapes.append(self._CreateCaption(caption, style, side, left, across))
			else:
				shapes.append(self._CreateCaption(caption, style, side, across, top))

		return shapes

	@InheritDocString(Axis)
	def _CreateGrid(
		self, style: DiagramStyle, left: float, top: float, right: float, bottom: float
	) -> list[Element2D[float]]:
		if style._gridLine is None:
			return []

		positions = [tick._position for tick in self.ComputeTicks(style) if tick._label is not None]
		if self.IsHorizontal:
			lines = [(Point2D(left + position, top), Point2D(left + position, bottom)) for position in positions]
		else:
			lines = [(Point2D(left, top + position), Point2D(right, top + position)) for position in positions]

		return [LineSegment2D(start, end, stroke=style._gridLine) for start, end in lines]

	def _UnitSize(self) -> float:
		"""
		Return the size of the unit, in which the labels are written, and in which the ticks are round.

		:returns: The value of one unit. By default, it's 1, so the labels are the values.
		"""
		return 1

	def _ChooseStep(self, style: DiagramStyle) -> tuple[float, float, int]:
		"""
		Choose the smallest round distance of the primary ticks, at which their labels don't overlap.

		:param style: The style of the diagram.
		:returns:     A 3-tuple consisting of:

		              * The distance of the primary ticks in the unit of the labels.
		              * The distance of the secondary ticks.
		              * The number of decimals of a label. It's negative, if the distance is a multiple of a power of ten.
		"""
		unit =   self._UnitSize()
		begin =  self._begin / unit
		end =    self._end / unit
		factor = self._length / (end - begin)
		font =   style._smallFont
		room =   font._size + 2 * style._padding
		for step, distance, digits in self._IterateSteps(1 / factor):
			if self.IsHorizontal:
				widest = max(self._TextWidth(self._FormatLabel(number, digits), font) for number in (begin, end))
				room =   max(widest + 2 * style._padding, self._PRIMARY_DISTANCE)

			if step * factor >= room:
				break

		return step, distance, digits

	def _IterateSteps(self, smallest: float) -> Generator[tuple[float, float, int], None, None]:
		"""
		Iterate the round distances of two ticks, without an end.

		:param smallest: Smallest useful distance in the unit of the labels.
		:returns:        A generator of 3-tuples in ascending order, each consisting of:

		                 * The distance of the primary ticks.
		                 * The distance of the secondary ticks.
		                 * The number of decimals, which the labels of the primary ticks need. It's negative, if the
		                   distance is a multiple of a power of ten.
		"""
		exponent = floor(log10(smallest))
		while True:
			for step, distance in self._DECIMAL_STEPS:
				yield float(f"{step}e{exponent - 1}"), float(f"{distance}e{exponent - 1}"), -exponent

			exponent += 1

	@abstractmethod
	def _FormatLabel(self, number: float, digits: int) -> str:
		"""
		Format a number as the label of a tick.

		:param number: The number in the unit of the labels.
		:param digits: Number of decimals. It's negative, if all labels are multiples of a power of ten.
		:returns:      The label.
		"""


@export
class TimeAxis(RangeAxis):
	"""
	An axis of times in seconds, horizontal by default.

	The distances of its ticks are 1, 2, 5, 10, 15 or 30 seconds or minutes, 1, 2, 4, 6 or 12 hours, or 1, 2, 5, 10, 20
	days and so on. Parts of a second are 1, 2, 5, 10, 20 and so on. A label is written as ``m:ss``, or as ``h:mm:ss`` on
	an axis reaching one hour.

	With a :class:`TimeUnit`, the labels are plain numbers, and the distances are 1, 2, 5, 10, 20 and so on in this unit.
	"""

	_STEPS: ClassVar[tuple[tuple[int, float], ...]] = (
		(1,     0.2),
		(2,     0.5),
		(5,     1),
		(10,    2),
		(15,    5),
		(30,    10),
		(60,    10),
		(120,   30),
		(300,   60),
		(600,   120),
		(900,   300),
		(1800,  600),
		(3600,  600),
		(7200,  1800),
		(14400, 3600),
		(21600, 3600),
		(43200, 7200),
		(86400, 21600)
	)                              #: Distances of primary and of secondary ticks up to a day, in seconds.
	_DAY:   ClassVar[int] = 86400  #: Seconds of a day.

	_timeUnit: Nullable[_TimeUnit]  #: Unit of the labels, or ``None`` for minutes and seconds in one label.

	def __init__(
		self,
		begin:    float,
		end:      float,
		length:   float,
		*,
		title:    Nullable[str] = None,
		unit:     Nullable[_TimeUnit] = None,
		side:     AxisSide = AxisSide.Top,
		hasGrid:  bool = True,
		crossing: AxisCrossing = AxisCrossing.Zero,
		parent:   Nullable[DiagramBox] = None
	) -> None:
		"""
		Initializes a time axis from its range and length.

		:param begin:               Time at the left or lower end in seconds.
		:param end:                 Time at the right or upper end in seconds.
		:param length:              Length of the axis, which is the width or height of the plot area.
		:param title:               Optional, title of the axis. Default: ``None``, no title.
		:param unit:                Optional, unit of the labels, which are plain numbers then. Default: ``None``, labels as
		                            ``m:ss`` or ``h:mm:ss``.
		:param side:                Optional, sides of the plot area, at which the axis is drawn: one side, or two opposite
		                            ones. Default: ``AxisSide.Top``.
		:param hasGrid:             Optional, ``False`` leaves out the grid lines at the primary ticks. Default: ``True``.
		:param crossing:            Optional, place, at which the line of the axis crosses the plot area. Default:
		                            ``AxisCrossing.Zero``.
		:param parent:              Optional, the diagram this axis is added to. Default: ``None``, no parent.
		:raises ValueError:         If parameter 'begin' is None.
		:raises TypeError:          If parameter 'begin' is not of type :class:`float` or :class:`int`.
		:raises ValueError:         If parameter 'begin' isn't finite.
		:raises ValueError:         If parameter 'end' is None.
		:raises TypeError:          If parameter 'end' is not of type :class:`float` or :class:`int`.
		:raises ValueError:         If parameter 'end' isn't finite.
		:raises ValueError:         If parameter 'end' isn't greater than parameter 'begin'.
		:raises ValueError:         If parameter 'length' is None.
		:raises TypeError:          If parameter 'length' is not of type :class:`float` or :class:`int`.
		:raises ValueError:         If parameter 'length' isn't finite.
		:raises ValueError:         If parameter 'length' isn't positive.
		:raises TypeError:          If parameter 'title' is not of type :class:`str`.
		:raises ValueError:         If parameter 'title' is empty.
		:raises TypeError:          If parameter 'unit' is not of type :class:`TimeUnit`.
		:raises ValueError:         If parameter 'side' is None.
		:raises TypeError:          If parameter 'side' is not of type :class:`AxisSide`.
		:raises ValueError:         If parameter 'side' is neither horizontal nor vertical.
		:raises ValueError:         If parameter 'hasGrid' is None.
		:raises TypeError:          If parameter 'hasGrid' is not of type :class:`bool`.
		:raises ValueError:         If parameter 'crossing' is None.
		:raises TypeError:          If parameter 'crossing' is not of type :class:`AxisCrossing`.
		:raises TypeError:          If parameter 'parent' is not of type :class:`DiagramBox`.
		:raises DuplicateAxisError: If parameter 'parent' has an axis at one of the sides already.
		"""
		super().__init__(begin, end, length, side, title, hasGrid=hasGrid, crossing=crossing, parent=parent)

		if unit is not None and not isinstance(unit, TimeUnit):
			ex = TypeError("Parameter 'unit' is not of type 'TimeUnit'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(unit)}'.")
			raise ex

		self._timeUnit = unit

		if parent is not None:
			parent._AddAxis(self)

	@readonly
	def TimeUnit(self) -> Nullable[_TimeUnit]:
		"""
		Read-only property to access the unit of the labels (:attr:`_timeUnit`).

		:returns: The unit, or ``None``, if a label is written as ``m:ss`` or ``h:mm:ss``.
		"""
		return self._timeUnit

	@readonly
	def Unit(self) -> str:
		"""
		Read-only property to return the unit, as it's drawn behind the title.

		:returns: The symbol of the unit. Without a unit, it's ``m:ss``, or ``h:mm:ss`` on an axis reaching one hour.
		"""
		if self._timeUnit is not None:
			return self._timeUnit._symbol

		return "h:mm:ss" if self._HasHours() else "m:ss"

	@InheritDocString(Axis)
	def _Caption(self) -> Nullable[str]:
		if self._title is None and self._timeUnit is not None:
			return self._timeUnit._symbol

		return super()._Caption()

	@InheritDocString(RangeAxis)
	def _UnitSize(self) -> float:
		return 1 if self._timeUnit is None else self._timeUnit._seconds

	@InheritDocString(RangeAxis)
	def _IterateSteps(self, smallest: float) -> Generator[tuple[float, float, int], None, None]:
		if self._timeUnit is not None:
			yield from super()._IterateSteps(smallest)
			return

		for step, distance, digits in super()._IterateSteps(smallest):
			if step >= 1:
				break

			yield step, distance, digits

		for step, distance in self._STEPS:
			yield step, distance, 0

		for step, distance, _ in super()._IterateSteps(1):
			yield step * self._DAY, distance * self._DAY, 0

	@InheritDocString(RangeAxis)
	def _FormatLabel(self, number: float, digits: int) -> str:
		digits = max(0, digits)
		if self._timeUnit is not None:
			return f"{number:.{digits}f}"

		scale = 10 ** digits
		total = round(abs(number) * scale)

		whole, fraction =    divmod(total, scale)
		minutes, remaining = divmod(whole, 60)
		label =              "-" if number < 0 and total > 0 else ""
		if self._HasHours():
			label += f"{minutes // 60}:{minutes % 60:02d}:{remaining:02d}"
		else:
			label += f"{minutes}:{remaining:02d}"

		if digits > 0:
			label += f".{fraction:0{digits}d}"

		return label

	def _HasHours(self) -> bool:
		"""
		Check if the axis reaches one hour, so labels without a unit have the hour.

		:returns: ``True``, if the absolute begin or end is one hour or more.
		"""
		return max(abs(self._begin), abs(self._end)) >= 3600


@export
class NumberAxis(RangeAxis):
	"""
	An axis of numbers, vertical by default.

	The distances of its ticks are 1, 2, 5, 10, 20 and so on. All labels of an axis have the same number of decimals.
	If the axis reaches one million, or if it's within one thousandth, a power of ten is drawn behind the title, and the
	labels are written without it: the labels ``0.5`` and ``1.0`` on an axis with the title *size in 10⁶ B*.
	"""

	_LARGEST:      ClassVar[float] = 1e6   #: From this number on, the axis has a power of ten.
	_SMALLEST:     ClassVar[float] = 1e-3  #: If the axis is within this number, it has a power of ten.
	_PRECISION:    ClassVar[float] = 1e-2  #: Smallest range of an axis with a power of ten, relative to its numbers.
	_SUPERSCRIPTS: ClassVar[dict[int, str]] = str.maketrans(
		"-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"
	)  #: Translation table writing an exponent by superscript characters.

	_unit:               Nullable[str]  #: Unit of the numbers, or ``None``.
	_thousandsSeparator: str            #: Text between the groups of three digits in a label.

	def __init__(
		self,
		begin:              float,
		end:                float,
		length:             float,
		*,
		title:              Nullable[str] = None,
		unit:               Nullable[str] = None,
		thousandsSeparator: str = "",
		side:               AxisSide = AxisSide.Left,
		hasGrid:            bool = True,
		crossing:           AxisCrossing = AxisCrossing.Zero,
		parent:             Nullable[DiagramBox] = None
	) -> None:
		"""
		Initializes an axis of numbers from its range and length.

		:param begin:               Number at the left or lower end.
		:param end:                 Number at the right or upper end.
		:param length:              Length of the axis, which is the width or height of the plot area.
		:param title:               Optional, title of the axis. Default: ``None``, no title.
		:param unit:                Optional, unit of the numbers, which is drawn behind the title. Default: ``None``, no
		                            unit.
		:param thousandsSeparator:  Optional, text between the groups of three digits in a label, like a narrow space
		                            ``"\\u202F"``. Default: ``""``, no separator.
		:param side:                Optional, sides of the plot area, at which the axis is drawn: one side, or two opposite
		                            ones. Default: ``AxisSide.Left``.
		:param hasGrid:             Optional, ``False`` leaves out the grid lines at the primary ticks. Default: ``True``.
		:param crossing:            Optional, place, at which the line of the axis crosses the plot area. Default:
		                            ``AxisCrossing.Zero``.
		:param parent:              Optional, the diagram this axis is added to. Default: ``None``, no parent.
		:raises ValueError:         If parameter 'begin' is None.
		:raises TypeError:          If parameter 'begin' is not of type :class:`float` or :class:`int`.
		:raises ValueError:         If parameter 'begin' isn't finite.
		:raises ValueError:         If parameter 'end' is None.
		:raises TypeError:          If parameter 'end' is not of type :class:`float` or :class:`int`.
		:raises ValueError:         If parameter 'end' isn't finite.
		:raises ValueError:         If parameter 'end' isn't greater than parameter 'begin'.
		:raises ValueError:         If parameter 'length' is None.
		:raises TypeError:          If parameter 'length' is not of type :class:`float` or :class:`int`.
		:raises ValueError:         If parameter 'length' isn't finite.
		:raises ValueError:         If parameter 'length' isn't positive.
		:raises TypeError:          If parameter 'title' is not of type :class:`str`.
		:raises ValueError:         If parameter 'title' is empty.
		:raises TypeError:          If parameter 'unit' is not of type :class:`str`.
		:raises ValueError:         If parameter 'unit' is empty.
		:raises ValueError:         If parameter 'thousandsSeparator' is None.
		:raises TypeError:          If parameter 'thousandsSeparator' is not of type :class:`str`.
		:raises ValueError:         If parameter 'thousandsSeparator' has a digit, a minus sign or a decimal point.
		:raises ValueError:         If parameter 'side' is None.
		:raises TypeError:          If parameter 'side' is not of type :class:`AxisSide`.
		:raises ValueError:         If parameter 'side' is neither horizontal nor vertical.
		:raises ValueError:         If parameter 'hasGrid' is None.
		:raises TypeError:          If parameter 'hasGrid' is not of type :class:`bool`.
		:raises ValueError:         If parameter 'crossing' is None.
		:raises TypeError:          If parameter 'crossing' is not of type :class:`AxisCrossing`.
		:raises TypeError:          If parameter 'parent' is not of type :class:`DiagramBox`.
		:raises DuplicateAxisError: If parameter 'parent' has an axis at one of the sides already.
		"""
		super().__init__(begin, end, length, side, title, hasGrid=hasGrid, crossing=crossing, parent=parent)

		if unit is not None:
			if not isinstance(unit, str):
				ex = TypeError("Parameter 'unit' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(unit)}'.")
				raise ex
			elif unit == "":
				raise ValueError("Parameter 'unit' is empty.")

		if thousandsSeparator is None:
			raise ValueError("Parameter 'thousandsSeparator' is None.")
		elif not isinstance(thousandsSeparator, str):
			ex = TypeError("Parameter 'thousandsSeparator' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(thousandsSeparator)}'.")
			raise ex
		elif any(character in "0123456789-." for character in thousandsSeparator):
			ex = ValueError("Parameter 'thousandsSeparator' has a digit, a minus sign or a decimal point.")
			ex.add_note(f"Got value '{thousandsSeparator}'.")
			raise ex

		self._unit =               unit
		self._thousandsSeparator = thousandsSeparator

		if parent is not None:
			parent._AddAxis(self)

	@classmethod
	def FromValues(
		cls,
		values:             Iterable[float],
		length:             float,
		*,
		hasZero:            bool = True,
		style:              Nullable[DiagramStyle] = None,
		title:              Nullable[str] = None,
		unit:               Nullable[str] = None,
		thousandsSeparator: str = "",
		side:               AxisSide = AxisSide.Left,
		hasGrid:            bool = True,
		crossing:           AxisCrossing = AxisCrossing.Zero,
		parent:             Nullable[DiagramBox] = None
	) -> Self:
		"""
		Create an axis, whose range encloses the values, and begins and ends at a primary tick.

		If all values are equal, and zero isn't enclosed, the range reaches the half of the value to both sides.

		:param values:              The numbers, which are drawn in the diagram.
		:param length:              Length of the axis, which is the width or height of the plot area.
		:param hasZero:             Optional, if ``True``, the range encloses zero, as needed for bars. Default: ``True``.
		:param style:               Optional, style of the diagram, whose fonts decide about the distance of the ticks.
		                            Default: ``None``, the default style.
		:param title:               Optional, title of the axis. Default: ``None``, no title.
		:param unit:                Optional, unit of the numbers, which is drawn behind the title. Default: ``None``, no
		                            unit.
		:param thousandsSeparator:  Optional, text between the groups of three digits in a label, like a narrow space
		                            ``"\\u202F"``. Default: ``""``, no separator.
		:param side:                Optional, sides of the plot area, at which the axis is drawn: one side, or two opposite
		                            ones. Default: ``AxisSide.Left``.
		:param hasGrid:             Optional, ``False`` leaves out the grid lines at the primary ticks. Default: ``True``.
		:param crossing:            Optional, place, at which the line of the axis crosses the plot area. Default:
		                            ``AxisCrossing.Zero``.
		:param parent:              Optional, the diagram this axis is added to. Default: ``None``, no parent.
		:returns:                   A new axis.
		:raises ValueError:         If parameter 'values' is None.
		:raises TypeError:          If parameter 'values' is not iterable.
		:raises ValueError:         If parameter 'values' is empty.
		:raises ValueError:         If an element of parameter 'values' is None.
		:raises TypeError:          If an element of parameter 'values' is not of type :class:`float` or :class:`int`.
		:raises ValueError:         If an element of parameter 'values' isn't finite.
		:raises ValueError:         If parameter 'hasZero' is None.
		:raises TypeError:          If parameter 'hasZero' is not of type :class:`bool`.
		:raises TypeError:          If parameter 'style' is not of type
		                            :class:`~pyTooling.Cartesian2D.Components.Style.DiagramStyle`.
		:raises DuplicateAxisError: If parameter 'parent' has an axis at one of the sides already.
		"""
		if values is None:
			raise ValueError("Parameter 'values' is None.")
		elif not isinstance(values, Iterable):
			ex = TypeError("Parameter 'values' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(values)}'.")
			raise ex

		numbers = list(values)
		if len(numbers) == 0:
			raise ValueError("Parameter 'values' is empty.")

		for number in numbers:
			if number is None:
				raise ValueError("An element of parameter 'values' is None.")
			elif not isinstance(number, (int, float)):
				ex = TypeError("An element of parameter 'values' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(number)}'.")
				raise ex
			elif not isfinite(number):
				ex = ValueError("An element of parameter 'values' isn't finite.")
				ex.add_note(f"Got value '{number}'.")
				raise ex

		if hasZero is None:
			raise ValueError("Parameter 'hasZero' is None.")
		elif not isinstance(hasZero, bool):
			ex = TypeError("Parameter 'hasZero' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(hasZero)}'.")
			raise ex

		if style is not None and not isinstance(style, DiagramStyle):
			ex = TypeError("Parameter 'style' is not of type 'DiagramStyle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(style)}'.")
			raise ex

		if hasZero:
			numbers.append(0)

		begin = min(numbers)
		end =   max(numbers)
		if begin == end:
			margin = 0.5 if begin == 0 else abs(begin) / 2
			begin -= 0 if hasZero else margin
			end +=   margin

		axis = cls(begin, end, length, thousandsSeparator=thousandsSeparator, side=side)
		axis._RoundRange(DiagramStyle() if style is None else style)
		return cls(
			axis._begin, axis._end, length, title=title, unit=unit, thousandsSeparator=thousandsSeparator, side=side,
			hasGrid=hasGrid, crossing=crossing, parent=parent
		)

	@readonly
	def Unit(self) -> Nullable[str]:
		"""
		Read-only property to access the unit of the numbers (:attr:`_unit`).

		:returns: The unit, or ``None``, if the numbers have no unit.
		"""
		return self._unit

	@readonly
	def ThousandsSeparator(self) -> str:
		"""
		Read-only property to access the text between the groups of three digits in a label (:attr:`_thousandsSeparator`).

		:returns: The separator. It's empty, if there is none.
		"""
		return self._thousandsSeparator

	@readonly
	def Exponent(self) -> int:
		"""
		Read-only property to return the exponent of the power of ten, which is drawn behind the title.

		A label multiplied by this power is the value of its tick. An axis with a small range of large numbers has no power,
		as its labels would need too many decimals.

		:returns: The exponent, a multiple of 3. It's 0, if the axis has no power of ten.
		"""
		largest = max(abs(self._begin), abs(self._end))
		if self._SMALLEST <= largest < self._LARGEST or self._end - self._begin < largest * self._PRECISION:
			return 0

		return 3 * floor(log10(largest) / 3)

	@InheritDocString(Axis)
	def _Caption(self) -> Nullable[str]:
		unit = self._unit
		if (exponent := self.Exponent) != 0:
			power = f"10{str(exponent).translate(self._SUPERSCRIPTS)}"
			unit =  power if unit is None else f"{power} {unit}"

		if self._title is None or unit is None:
			return unit if self._title is None else self._title

		return f"{self._title} in {unit}"

	def _RoundRange(self, style: DiagramStyle) -> None:
		"""
		Widen the range of the axis, so it begins and ends at a primary tick.

		:param style: The style of the diagram.
		"""
		while True:
			step, _, _ = self._ChooseStep(style)
			decimals =   6 - floor(log10(step))
			# the tolerance keeps an end, which is at a tick, if the division isn't exact
			begin = round(floor(self._begin / step + 1e-6) * step, decimals)
			end =   round(ceil(self._end / step - 1e-6) * step, decimals)
			if begin == self._begin and end == self._end:
				return

			self._begin = begin
			self._end =   end

	@InheritDocString(RangeAxis)
	def _FormatLabel(self, number: float, digits: int) -> str:
		exponent = self.Exponent
		label =    f"{Decimal(repr(number)).scaleb(-exponent):,.{max(0, digits + exponent)}f}"
		return label.replace(",", self._thousandsSeparator)


@export
class Category(metaclass=ExtendedType, slots=True):
	"""
	An item on a :class:`CategoryAxis`, like the row or column of a chart: a name, which can be indented.

	A category belongs to one axis, its :attr:`Parent`. It's added to the axis either by creating it with parameter
	``parent``, or by giving it to the axis' initializer.
	"""

	_name:       str                     #: Name of the category.
	_depth:      int                     #: Number of categories it's nested in.
	_id:         Nullable[Hashable]      #: ID of the category, unique on its axis, or ``None``.
	_identifier: Nullable[str]           #: Identifier of the name in an SVG image, or ``None``.
	_style:      Nullable[TextStyle]     #: Style of the name, or ``None`` for the style of the diagram.
	_parent:     Nullable[CategoryAxis]  #: The axis this category belongs to, or ``None``.
	_index:      int                     #: Position among the categories of the axis, counted from 0.

	def __init__(
		self,
		name:       str,
		*,
		depth:      int = 0,
		categoryID: Nullable[Hashable] = None,
		identifier: Nullable[str] = None,
		style:      Nullable[TextStyle] = None,
		parent:     Nullable[CategoryAxis] = None
	) -> None:
		"""
		Initializes a category.

		:param name:                      Name of the category.
		:param depth:                     Optional, number of categories it's nested in, which indents the name. Default:
		                                  ``0``.
		:param categoryID:                Optional, ID of the category, unique on its axis. Default: ``None``, no ID.
		:param identifier:                Optional, identifier of the name's group in an SVG image, unique within the
		                                  drawing. On an axis on both sides, the second one gets the suffix ``-right`` or
		                                  ``-bottom``. Default: ``None``, no identifier.
		:param style:                     Optional, style of the name. Default: ``None``, the style of the diagram.
		:param parent:                    Optional, the axis this category is added to. Default: ``None``, no parent.
		:raises ValueError:               If parameter 'name' is None.
		:raises TypeError:                If parameter 'name' is not of type :class:`str`.
		:raises ValueError:               If parameter 'name' is empty.
		:raises ValueError:               If parameter 'depth' is None.
		:raises TypeError:                If parameter 'depth' is not of type :class:`int`.
		:raises ValueError:               If parameter 'depth' is negative.
		:raises TypeError:                If parameter 'categoryID' is not hashable.
		:raises TypeError:                If parameter 'identifier' is not of type :class:`str`.
		:raises TypeError:                If parameter 'style' is not of type
		                                  :class:`~pyTooling.Cartesian2D.Components.Style.TextStyle`.
		:raises TypeError:                If parameter 'parent' is not of type :class:`CategoryAxis`.
		:raises DuplicateCategoryIDError: If parameter 'parent' has a category with the same ID.
		"""
		if name is None:
			raise ValueError("Parameter 'name' is None.")
		elif not isinstance(name, str):
			ex = TypeError("Parameter 'name' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
			raise ex
		elif name == "":
			raise ValueError("Parameter 'name' is empty.")

		if depth is None:
			raise ValueError("Parameter 'depth' is None.")
		elif not isinstance(depth, int):
			ex = TypeError("Parameter 'depth' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(depth)}'.")
			raise ex
		elif depth < 0:
			ex = ValueError("Parameter 'depth' is negative.")
			ex.add_note(f"Got value '{depth}'.")
			raise ex

		if categoryID is not None and not isinstance(categoryID, Hashable):
			ex = TypeError("Parameter 'categoryID' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(categoryID)}'.")
			raise ex

		if identifier is not None and not isinstance(identifier, str):
			ex = TypeError("Parameter 'identifier' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(identifier)}'.")
			raise ex

		if style is not None and not isinstance(style, TextStyle):
			ex = TypeError("Parameter 'style' is not of type 'TextStyle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(style)}'.")
			raise ex

		if parent is not None and not isinstance(parent, CategoryAxis):
			ex = TypeError("Parameter 'parent' is not of type 'CategoryAxis'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
			raise ex

		self._name =       name
		self._depth =      depth
		self._id =         categoryID
		self._identifier = identifier
		self._style =      style
		self._parent =     None
		self._index =      0

		if parent is not None:
			parent._AddCategory(self)

	@readonly
	def Name(self) -> str:
		"""
		Read-only property to access the name (:attr:`_name`).

		:returns: The name.
		"""
		return self._name

	@readonly
	def Depth(self) -> int:
		"""
		Read-only property to access the number of categories it's nested in (:attr:`_depth`).

		:returns: The depth, 0 for a category, which isn't indented.
		"""
		return self._depth

	@readonly
	def ID(self) -> Nullable[Hashable]:
		"""
		Read-only property to access the ID (:attr:`_id`).

		:returns: The ID, unique on the category's axis, or ``None``, if the category has no ID.
		"""
		return self._id

	@readonly
	def Identifier(self) -> Nullable[str]:
		"""
		Read-only property to access the identifier of the name's group in an SVG image (:attr:`_identifier`).

		:returns: The identifier, or ``None``, if the name isn't in a group of its own.
		"""
		return self._identifier

	@readonly
	def Style(self) -> Nullable[TextStyle]:
		"""
		Read-only property to access the style of the name (:attr:`_style`).

		:returns: The style, or ``None`` for the style of the diagram.
		"""
		return self._style

	@readonly
	def Parent(self) -> Nullable[CategoryAxis]:
		"""
		Read-only property to access the axis this category belongs to (:attr:`_parent`).

		:returns: The axis, or ``None``, if the category has no parent.
		"""
		return self._parent


@export
class CategoryAxis(Axis):
	"""
	An axis of categories, each of the same size: from top to bottom on the left or right of the plot area, or from left
	to right above or below it.

	The names beside a vertical axis are aligned to the left, and indented by the category's :attr:`~Category.Depth`. The
	names of a horizontal axis are centered. If one of them is wider than its category, all are turned, and read from
	bottom to top. The name of a nested category is farther away from the plot area.

	A horizontal axis has a line. A vertical one has a line only, if it crosses the plot area at zero.
	"""

	_categorySize:   float                     #: Height of a category of a vertical axis, or width of a horizontal one's.
	_categories:     list[Category]            #: Categories from top to bottom, or from left to right.
	_categoriesByID: dict[Hashable, Category]  #: Categories having an ID, by their ID.

	def __init__(
		self,
		categorySize: float,
		categories:   Nullable[Iterable[Category]] = None,
		*,
		title:        Nullable[str] = None,
		side:         AxisSide = AxisSide.Left,
		hasGrid:      bool = True,
		crossing:     AxisCrossing = AxisCrossing.Zero,
		parent:       Nullable[DiagramBox] = None
	) -> None:
		"""
		Initializes an axis from the size of a category and the categories.

		:param categorySize:              Height of a category of a vertical axis, or width of a category of a horizontal
		                                  one.
		:param categories:                Optional, categories from top to bottom, or from left to right. Default: ``None``,
		                                  no categories.
		:param title:                     Optional, title of the axis. Default: ``None``, no title.
		:param side:                      Optional, sides of the plot area, at which the axis is drawn: one side, or two
		                                  opposite ones. Default: ``AxisSide.Left``.
		:param hasGrid:                   Optional, ``False`` leaves out the stripes of the categories. Default: ``True``.
		:param crossing:                  Optional, place, at which the line of the axis crosses the plot area. Default:
		                                  ``AxisCrossing.Zero``.
		:param parent:                    Optional, the diagram this axis is added to. Default: ``None``, no parent.
		:raises ValueError:               If parameter 'categorySize' is None.
		:raises TypeError:                If parameter 'categorySize' is not of type :class:`float` or :class:`int`.
		:raises ValueError:               If parameter 'categorySize' isn't positive.
		:raises TypeError:                If parameter 'categories' is not iterable.
		:raises ValueError:               If an element of parameter 'categories' is None.
		:raises TypeError:                If an element of parameter 'categories' is not of type :class:`Category`.
		:raises AlreadyOwnedError:        If an element of parameter 'categories' belongs to an axis already.
		:raises DuplicateCategoryIDError: If two categories have the same ID.
		:raises TypeError:                If parameter 'title' is not of type :class:`str`.
		:raises ValueError:               If parameter 'title' is empty.
		:raises ValueError:               If parameter 'side' is None.
		:raises TypeError:                If parameter 'side' is not of type :class:`AxisSide`.
		:raises ValueError:               If parameter 'side' is neither horizontal nor vertical.
		:raises ValueError:               If parameter 'hasGrid' is None.
		:raises TypeError:                If parameter 'hasGrid' is not of type :class:`bool`.
		:raises ValueError:               If parameter 'crossing' is None.
		:raises TypeError:                If parameter 'crossing' is not of type :class:`AxisCrossing`.
		:raises TypeError:                If parameter 'parent' is not of type :class:`DiagramBox`.
		:raises DuplicateAxisError:       If parameter 'parent' has an axis at one of the sides already.
		"""
		super().__init__(side, title, hasGrid=hasGrid, crossing=crossing, parent=parent)

		if categorySize is None:
			raise ValueError("Parameter 'categorySize' is None.")
		elif not isinstance(categorySize, (int, float)):
			ex = TypeError("Parameter 'categorySize' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(categorySize)}'.")
			raise ex
		elif categorySize <= 0:
			ex = ValueError("Parameter 'categorySize' isn't positive.")
			ex.add_note(f"Got value '{categorySize}'.")
			raise ex

		if categories is not None and not isinstance(categories, Iterable):
			ex = TypeError("Parameter 'categories' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(categories)}'.")
			raise ex

		self._categorySize =   categorySize
		self._categories =     []
		self._categoriesByID = {}

		if categories is not None:
			for category in categories:
				if category is None:
					raise ValueError("An element of parameter 'categories' is None.")
				elif not isinstance(category, Category):
					ex = TypeError("An element of parameter 'categories' is not of type 'Category'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(category)}'.")
					raise ex
				elif category._parent is not None:
					ex = AlreadyOwnedError("Category is owned by an axis already.")
					ex.add_note(f"Got category '{category._name}'.")
					raise ex from ValueError("An element of parameter 'categories' belongs to an axis.")

				self._AddCategory(category)

		if parent is not None:
			parent._AddAxis(self)

	@readonly
	def CategorySize(self) -> float:
		"""
		Read-only property to access the height or width of a category (:attr:`_categorySize`).

		:returns: The height of a category of a vertical axis, or the width of a category of a horizontal one.
		"""
		return self._categorySize

	@readonly
	def Categories(self) -> tuple[Category, ...]:
		"""
		Read-only property to return the categories (:attr:`_categories`).

		:returns: A tuple containing the categories, from top to bottom, or from left to right.
		"""
		return tuple(self._categories)

	@readonly
	def Length(self) -> float:
		"""
		Read-only property to return the length of the axis, which is the height or width of the plot area.

		:returns: The size of all categories.
		"""
		return len(self._categories) * self._categorySize

	def Position(self, categoryID: Hashable) -> float:
		"""
		Convert the ID of a category into a coordinate of the plot area: the middle of the category.

		:param categoryID:             ID of the category.
		:returns:                      The distance from the upper side of the plot area, or from the left side for a
		                               horizontal axis.
		:raises ValueError:            If parameter 'categoryID' is None.
		:raises TypeError:             If parameter 'categoryID' is not hashable.
		:raises CategoryNotFoundError: If the axis has no category with this ID.
		"""
		if categoryID is None:
			raise ValueError("Parameter 'categoryID' is None.")
		elif not isinstance(categoryID, Hashable):
			ex = TypeError("Parameter 'categoryID' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(categoryID)}'.")
			raise ex

		try:
			category = self._categoriesByID[categoryID]
		except KeyError as cause:
			ex = CategoryNotFoundError("Axis has no category with this ID.")
			ex.add_note(f"Got ID '{categoryID}'.")
			raise ex from cause

		return (category._index + 0.5) * self._categorySize

	@InheritDocString(Axis)
	def ComputeThickness(self, style: DiagramStyle) -> float:
		if style is None:
			raise ValueError("Parameter 'style' is None.")
		elif not isinstance(style, DiagramStyle):
			ex = TypeError("Parameter 'style' is not of type 'DiagramStyle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(style)}'.")
			raise ex

		size = self._NameRoom(style)
		if (caption := self._CornerCaption()) is not None:
			size = max(size, self._TextWidth(caption, style._smallFont) + 2 * style._padding)
		elif self._title is not None:
			size += style._smallFont._size + style._padding / 2

		return size

	@InheritDocString(Axis)
	def _CornerCaption(self) -> Nullable[str]:
		return None if self.IsHorizontal else self._Caption()

	@InheritDocString(Axis)
	def _LabelDistance(self, style: DiagramStyle) -> float:
		return style._padding

	def _IsTurned(self, style: DiagramStyle) -> bool:
		"""
		Check if the names are read from bottom to top, because one of them is wider than its category.

		:param style: The style of the diagram.
		:returns:     ``True``, if the names of a horizontal axis are turned.
		"""
		room = self._categorySize - style._padding
		return self.IsHorizontal and any(
			self._CreateName(category, style, 0, 0).BoundingBox.Width > room for category in self._categories
		)

	def _NameRoom(self, style: DiagramStyle) -> float:
		"""
		Compute the room of the names beside the plot area, without the title.

		:param style: The style of the diagram.
		:returns:     The width for a vertical axis, and the height for a horizontal one.
		"""
		isHigh = self.IsHorizontal and not self._IsTurned(style)
		size =   0.0
		for category in self._categories:
			box =  self._CreateName(category, style, 0, 0).BoundingBox
			size = max(size, category._depth * style._indentation + (box.Height if isHigh else box.Width))

		return size + 2 * style._padding

	@staticmethod
	def _CreateName(category: Category, style: DiagramStyle, x: float, y: float) -> Text[float]:
		"""
		Create the name of a category in its style, aligned to the left.

		:param category: The category.
		:param style:    The style of the diagram.
		:param x:        Horizontal position.
		:param y:        Vertical position.
		:returns:        A new text.
		"""
		font = style._font
		fill = style._textFill
		if (textStyle := category._style) is not None:
			if textStyle._font is not None:
				font = textStyle._font

			if textStyle._fill is not None:
				fill = textStyle._fill

		return Text(Point2D(x, y), category._name, font=font, fill=fill, anchor=VerticalAnchor.Middle)

	@InheritDocString(Axis)
	def _CreateLabels(
		self, style: DiagramStyle, side: AxisSide, left: float, top: float, thickness: float
	) -> list[Element2D[float]]:
		if not self.IsHorizontal:
			return self._CreateLeftAlignedNames(style, side, left, top, thickness)

		isFirst =   side is AxisSide.Top
		direction = -1 if isFirst else 1
		line =      top + thickness if isFirst else top
		right =     left + self.Length
		end =       line + direction * self._NameRoom(style)
		shapes =    []
		if self._HasStripes():
			shapes = self._CreateGrid(style, left, min(line, end), right, max(line, end))

		if self._CrossingPosition() is None:
			shapes += self._CreateLine(style, side, left, line)

		isTurned = self._IsTurned(style)
		for category in self._categories:
			x =    left + (category._index + 0.5) * self._categorySize
			y =    line + direction * (self._LabelDistance(style) + category._depth * style._indentation)
			name = self._CreateName(category, style, x, y)
			if isTurned:
				name.Rotation =  -90
				name.Alignment = TextAlignment.Left if isFirst else TextAlignment.Right
			else:
				name.Alignment = TextAlignment.Center
				name.Anchor =    VerticalAnchor.Bottom if isFirst else VerticalAnchor.Top

			shapes.append(self._WithIdentifier(name, category, side))

		if self._title is not None:
			shapes.append(self._CreateCaption(self._title, style, side, left, end + direction * style._padding / 2))

		return shapes

	@InheritDocString(Axis)
	def _CreateLine(self, style: DiagramStyle, side: AxisSide, left: float, top: float) -> list[Element2D[float]]:
		if style._axisLine is None:
			return []

		end = Point2D(left + self.Length, top) if self.IsHorizontal else Point2D(left, top + self.Length)
		return [LineSegment2D(Point2D(left, top), end, stroke=style._axisLine)]

	def _CreateLeftAlignedNames(
		self, style: DiagramStyle, side: AxisSide, left: float, top: float, thickness: float
	) -> list[Element2D[float]]:
		"""
		Draw the names of a vertical axis.

		:param style:     The style of the diagram.
		:param side:      The side, a single one.
		:param left:      Left side of the room for the axis.
		:param top:       Upper side of the room for the axis.
		:param thickness: Width of the room.
		:returns:         A list of new elements, from back to front.
		"""
		shapes = self._CreateGrid(style, left, top, left + thickness, top + self.Length) if self._HasStripes() else []
		for category in self._categories:
			x =    left + self._LabelDistance(style) + category._depth * style._indentation
			y =    top + (category._index + 0.5) * self._categorySize
			name = self._CreateName(category, style, x, y)
			shapes.append(self._WithIdentifier(name, category, side))

		return shapes

	def _HasStripes(self) -> bool:
		"""
		Check if stripes are drawn in the plot area for this axis or the one on the opposite side.

		:returns: ``True``, if there are stripes, which continue behind the names.
		"""
		axes = (self, )
		if (parent := self._parent) is not None:
			axes += (parent.TopAxis, parent.BottomAxis) if self.IsHorizontal else (parent.LeftAxis, parent.RightAxis)

		return any(axis is not None and axis._hasGrid for axis in axes)

	def _WithIdentifier(self, name: Text[float], category: Category, side: AxisSide) -> Element2D[float]:
		"""
		Put a name into a group with the identifier of its category, if it has one.

		:param name:     The name.
		:param category: The category.
		:param side:     The side, a single one. An axis on both sides needs different identifiers.
		:returns:        The name, or a new group.
		"""
		if (identifier := category._identifier) is None:
			return name

		if side is AxisSide.Right and AxisSide.Left in self._side:
			identifier += "-right"
		elif side is AxisSide.Bottom and AxisSide.Top in self._side:
			identifier += "-bottom"

		return Group2D(None, (name, ), identifier=identifier)

	@InheritDocString(Axis)
	def _CreateGrid(
		self, style: DiagramStyle, left: float, top: float, right: float, bottom: float
	) -> list[Element2D[float]]:
		if style._stripeFill is None:
			return []

		size = self._categorySize

		stripes: list[Element2D[float]] = []
		for index in range(0, len(self._categories), 2):
			if self.IsHorizontal:
				stripe = self._CreateArea(left + index * size, top, left + (index + 1) * size, bottom, style._stripeFill)
			else:
				stripe = self._CreateArea(left, top + index * size, right, top + (index + 1) * size, style._stripeFill)

			stripes.append(stripe)

		return stripes

	def _AddCategory(self, category: Category) -> None:
		"""
		Add a category below the others, or on their right.

		:param category:                  The category, which has no parent.
		:raises DuplicateCategoryIDError: If the axis has a category with the same ID.
		"""
		if category._id is not None:
			if category._id in self._categoriesByID:
				ex = DuplicateCategoryIDError("Axis has a category with this ID already.")
				ex.add_note(f"Got ID '{category._id}'.")
				raise ex

			self._categoriesByID[category._id] = category

		category._parent = self
		category._index =  len(self._categories)
		self._categories.append(category)


@export
@abstractclass
class PlotElement(metaclass=ExtendedType, slots=True):
	"""
	Abstract base-class of everything a diagram draws in its plot area by two of its axes, like the bars of a plot.

	The axes are a horizontal and a vertical one of the same diagram. They are read, when the diagram is drawn.

	An element belongs to one diagram, its :attr:`Parent`. It's added to the diagram either by creating it with parameter
	``parent``, or by giving it to the diagram's initializer.

	A derived class draws itself in :meth:`_CreateElements`, and registers itself in its parent as the last step of its
	initializer.
	"""

	_AXES:      ClassVar[tuple[tuple[str, type[Axis]], ...]]  #: Parameter name and type of both axes.
	_CSS_CLASS: ClassVar[str]                                 #: CSS class of the drawn group in an SVG image.
	_TOLERANCE: ClassVar[float] = 1e-9                        #: Ignored distance of a value from its axis.

	_axis:        Axis                  #: Axis of the keys.
	_crossedAxis: Axis                  #: The other axis, which is perpendicular to it.
	_parent:      Nullable[DiagramBox]  #: The diagram this element belongs to, or ``None``.

	def __init__(self, axis: Axis, crossedAxis: Axis, *, parent: Nullable[DiagramBox] = None) -> None:
		"""
		Initializes the axes; the derived class registers itself in its parent.

		The messages name both axes as the derived class names them.

		:param axis:        Axis of the keys.
		:param crossedAxis: The other axis, which is perpendicular to it.
		:param parent:      Optional, the diagram this element is added to. Default: ``None``, no parent.
		:raises ValueError: If parameter 'axis' is None.
		:raises TypeError:  If parameter 'axis' is not of the needed type of axis.
		:raises ValueError: If parameter 'crossedAxis' is None.
		:raises TypeError:  If parameter 'crossedAxis' is not of the needed type of axis.
		:raises ValueError: If parameter 'crossedAxis' has the same direction as parameter 'axis'.
		:raises TypeError:  If parameter 'parent' is not of type :class:`DiagramBox`.
		"""
		super().__init__()

		(axisName, _), (crossedName, _) = self._AXES
		for (name, axisType), value in zip(self._AXES, (axis, crossedAxis)):
			if value is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(value, axisType):
				ex = TypeError(f"Parameter '{name}' is not of type '{axisType.__name__}'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(value)}'.")
				raise ex

		if axis.IsHorizontal == crossedAxis.IsHorizontal:
			ex = ValueError(f"Parameter '{crossedName}' has the same direction as parameter '{axisName}'.")
			ex.add_note(f"Got axes at the sides '{axis._side}' and '{crossedAxis._side}'.")
			raise ex

		if parent is not None and not isinstance(parent, DiagramBox):
			ex = TypeError("Parameter 'parent' is not of type 'DiagramBox'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
			raise ex

		self._axis =        axis
		self._crossedAxis = crossedAxis
		self._parent =      None

	@readonly
	def Parent(self) -> Nullable[DiagramBox]:
		"""
		Read-only property to access the diagram this element belongs to (:attr:`_parent`).

		:returns: The diagram, or ``None``, if the element has no parent.
		"""
		return self._parent

	@abstractmethod
	def _CreateElements(self, style: DiagramStyle) -> list[Element2D[float]]:
		"""
		Draw the element by its axes. The origin is the upper left corner of the plot area.

		:param style:                  The style of the diagram.
		:returns:                      A list of new elements.
		:raises CategoryNotFoundError: If a category axis has no category with a used ID.
		:raises OutOfRangeError:       If a value is outside of its axis.
		"""

	def _At(self, along: float, across: float) -> Point2D[float]:
		"""
		Convert a position into a point of the plot area.

		:param along:  Coordinate on the axis of the keys.
		:param across: Coordinate on the other axis.
		:returns:      A new point.
		"""
		return Point2D(along, across) if self._axis.IsHorizontal else Point2D(across, along)

	def _IsInRange(self, axis: RangeAxis, value: float) -> bool:
		"""
		Check if a value is between the ends of an axis.

		The rounding error of a sum is ignored.

		:param axis:  The axis.
		:param value: The value.
		:returns:     ``True``, if the value is on the axis.
		"""
		tolerance = (axis._end - axis._begin) * self._TOLERANCE
		return axis._begin - tolerance <= value <= axis._end + tolerance


@export
class DiagramBox(Component):
	"""
	A diagram: axes around a plot area, a title above, and a legend below or in a corner of the plot area.

	A diagram has at least one horizontal axis at the top or bottom, and at least one vertical axis on the left or right.
	Opposite sides can have the same axis, or two different ones of the same length.

	The data is drawn by the diagram's :attr:`Plots`, like a :class:`~pyTooling.Cartesian2D.Components.Plot.BarPlot`. For
	everything else, the caller adds its shapes to the :attr:`PlotArea`, and places them by the method ``Position`` of the
	axes. They are in front of the plots. Grid lines at the primary ticks of a range, and a stripe in every second
	category are drawn behind the plots. Each axis draws its own, unless it's created with ``hasGrid=False``.

	Axes, categories, plots, shapes in the plot area, and rows of the legend can be added after the diagram was drawn;
	they are in the next drawing.

	Each part of the drawing is a group with a CSS class, so a script finds it in an SVG image. The axes and the
	corners between them are marked as sticky, so they can stay in view, while the diagram is moved. The first child of a
	sticky group is its background: a transparent area, which a stylesheet can fill.
	"""

	_axes:           dict[AxisSide, Axis]   #: Axis at each side, by a single side.
	_plots:          list[PlotElement]      #: Plots drawing the data, from back to front.
	_title:          Nullable[str]          #: Title above the diagram, or ``None``.
	_legend:         Nullable[Component]    #: Legend of the diagram, or ``None``.
	_legendPosition: _LegendPosition        #: Position of the legend.
	_style:          DiagramStyle           #: Style of the diagram.
	_plotArea:       Group2D[float]         #: Shapes in the plot area, a child of a canvas, whose y-axis points down.
	_corner:         Offset2D[float]        #: Upper left corner of the plot area.
	_plotSize:       Size2D[float]          #: Size of the plot area.
	_rooms:          dict[AxisSide, float]  #: Room at each side of the plot area.
	_leftOverhang:   float                  #: How far the labels of the horizontal axes reach beyond the left side.
	_rightOverhang:  float                  #: How far they reach beyond the right side.
	_upperOverhang:  float                  #: How far the labels of the vertical axes reach above the plot area.
	_lowerOverhang:  float                  #: How far they reach below the plot area.

	def __init__(
		self,
		axes:           Nullable[Iterable[Axis]] = None,
		*,
		plots:          Nullable[Iterable[PlotElement]] = None,
		title:          Nullable[str] = None,
		legend:         Nullable[Component] = None,
		legendPosition: _LegendPosition = LegendPosition.Below,
		style:          Nullable[DiagramStyle] = None
	) -> None:
		"""
		Initializes a diagram with its axes, plots, title and legend.

		:param axes:                   Optional, axes of the diagram, each at the sides it names. Default: ``None``, no
		                               axes.
		:param plots:                  Optional, plots drawing the data by these axes, from back to front. Default:
		                               ``None``, no plots.
		:param title:                  Optional, title above the diagram. Default: ``None``, no title.
		:param legend:                 Optional, component explaining the diagram, like a
		                               :class:`~pyTooling.Cartesian2D.Components.Structure.StructureBox`. Default: ``None``,
		                               no legend.
		:param legendPosition:         Optional, position of the legend: below the diagram, or in a corner of the plot area.
		                               Default: ``LegendPosition.Below``.
		:param style:                  Optional, style of the diagram. Default: ``None``, the default style.
		:raises TypeError:             If parameter 'axes' is not iterable.
		:raises ValueError:            If an element of parameter 'axes' is None.
		:raises TypeError:             If an element of parameter 'axes' is not of type :class:`Axis`.
		:raises AlreadyOwnedError:     If an element of parameter 'axes' belongs to a diagram already.
		:raises DuplicateAxisError:    If two axes are at the same side.
		:raises TypeError:             If parameter 'plots' is not iterable.
		:raises ValueError:            If an element of parameter 'plots' is None.
		:raises TypeError:             If an element of parameter 'plots' is not of type :class:`PlotElement`.
		:raises AlreadyOwnedError:     If an element of parameter 'plots' belongs to a diagram already.
		:raises NotInSameDiagramError: If an axis of a plot isn't an axis of this diagram.
		:raises TypeError:             If parameter 'title' is not of type :class:`str`.
		:raises ValueError:            If parameter 'title' is empty.
		:raises TypeError:             If parameter 'legend' is not of type
		                               :class:`~pyTooling.Cartesian2D.Components.Component`.
		:raises ValueError:            If parameter 'legendPosition' is None.
		:raises TypeError:             If parameter 'legendPosition' is not of type :class:`LegendPosition`.
		:raises TypeError:             If parameter 'style' is not of type
		                               :class:`~pyTooling.Cartesian2D.Components.Style.DiagramStyle`.
		"""
		super().__init__()

		if axes is not None and not isinstance(axes, Iterable):
			ex = TypeError("Parameter 'axes' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(axes)}'.")
			raise ex

		if plots is not None and not isinstance(plots, Iterable):
			ex = TypeError("Parameter 'plots' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(plots)}'.")
			raise ex

		if title is not None:
			if not isinstance(title, str):
				ex = TypeError("Parameter 'title' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(title)}'.")
				raise ex
			elif title == "":
				raise ValueError("Parameter 'title' is empty.")

		if legend is not None and not isinstance(legend, Component):
			ex = TypeError("Parameter 'legend' is not of type 'Component'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(legend)}'.")
			raise ex

		if legendPosition is None:
			raise ValueError("Parameter 'legendPosition' is None.")
		elif not isinstance(legendPosition, LegendPosition):
			ex = TypeError("Parameter 'legendPosition' is not of type 'LegendPosition'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(legendPosition)}'.")
			raise ex

		if style is not None and not isinstance(style, DiagramStyle):
			ex = TypeError("Parameter 'style' is not of type 'DiagramStyle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(style)}'.")
			raise ex

		self._axes =           {}
		self._plots =          []
		self._title =          title
		self._legend =         legend
		self._legendPosition = legendPosition
		self._style =          DiagramStyle() if style is None else style
		self._plotArea =       Group2D(parent=Canvas2D(YAxisDirection.Down))

		if axes is not None:
			for axis in axes:
				if axis is None:
					raise ValueError("An element of parameter 'axes' is None.")
				elif not isinstance(axis, Axis):
					ex = TypeError("An element of parameter 'axes' is not of type 'Axis'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(axis)}'.")
					raise ex
				elif axis._parent is not None:
					ex = AlreadyOwnedError("Axis is owned by a diagram already.")
					ex.add_note(f"Got axis with title '{axis._title}' and side '{axis._side}'.")
					raise ex from ValueError("An element of parameter 'axes' belongs to a diagram.")

				self._AddAxis(axis)

		if plots is not None:
			for plot in plots:
				if plot is None:
					raise ValueError("An element of parameter 'plots' is None.")
				elif not isinstance(plot, PlotElement):
					ex = TypeError("An element of parameter 'plots' is not of type 'PlotElement'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(plot)}'.")
					raise ex
				elif plot._parent is not None:
					raise AlreadyOwnedError(
						"Plot is owned by a diagram already."
					) from ValueError("An element of parameter 'plots' belongs to a diagram.")

				self._AddPlot(plot)

	@readonly
	def TopAxis(self) -> Nullable[Axis]:
		"""
		Read-only property to return the axis above the plot area.

		:returns: The axis, or ``None``, if there is none.
		"""
		return self._axes.get(AxisSide.Top, None)

	@readonly
	def BottomAxis(self) -> Nullable[Axis]:
		"""
		Read-only property to return the axis below the plot area.

		:returns: The axis, or ``None``, if there is none. It's the same as :attr:`TopAxis`, if it's drawn on both sides.
		"""
		return self._axes.get(AxisSide.Bottom, None)

	@readonly
	def LeftAxis(self) -> Nullable[Axis]:
		"""
		Read-only property to return the axis on the left of the plot area.

		:returns: The axis, or ``None``, if there is none.
		"""
		return self._axes.get(AxisSide.Left, None)

	@readonly
	def RightAxis(self) -> Nullable[Axis]:
		"""
		Read-only property to return the axis on the right of the plot area.

		:returns: The axis, or ``None``, if there is none. It's the same as :attr:`LeftAxis`, if it's drawn on both sides.
		"""
		return self._axes.get(AxisSide.Right, None)

	@readonly
	def Title(self) -> Nullable[str]:
		"""
		Read-only property to access the title above the diagram (:attr:`_title`).

		:returns: The title, or ``None``, if the diagram has no title.
		"""
		return self._title

	@readonly
	def Legend(self) -> Nullable[Component]:
		"""
		Read-only property to access the legend (:attr:`_legend`).

		:returns: The legend, or ``None``, if the diagram has no legend.
		"""
		return self._legend

	@readonly
	def LegendPosition(self) -> _LegendPosition:
		"""
		Read-only property to access the position of the legend (:attr:`_legendPosition`).

		:returns: The position.
		"""
		return self._legendPosition

	@readonly
	def Style(self) -> DiagramStyle:
		"""
		Read-only property to access the diagram's style (:attr:`_style`).

		:returns: The style.
		"""
		return self._style

	@readonly
	def Plots(self) -> tuple[PlotElement, ...]:
		"""
		Read-only property to return the plots, which draw the data (:attr:`_plots`).

		:returns: A tuple containing the plots, from back to front, which is the order they were added.
		"""
		return tuple(self._plots)

	@readonly
	def PlotArea(self) -> Group2D[float]:
		"""
		Read-only property to access the group, to which the caller adds its shapes (:attr:`_plotArea`).

		The coordinates are relative to the upper left corner of the plot area, with the y-axis pointing down, as the axes'
		methods ``Position`` return them. :meth:`Draw` draws a copy of the group. A shape outside of the plot area is drawn,
		but isn't part of the diagram's :attr:`Size`.

		:returns: The group.
		"""
		return self._plotArea

	@readonly
	def Size(self) -> Size2D[float]:
		"""
		Read-only property to return the size of the diagram with its labels, title and legend.

		It's computed from the lengths of the axes and the fonts'
		:attr:`~pyTooling.Cartesian2D.Drawing.Font.CharacterWidth`.

		:returns:                 A new size.
		:raises MissingAxisError: If the diagram has no horizontal or no vertical axis.
		:raises EmptyAxisError:   If a category axis has no categories.
		:raises AxisLengthError:  If axes on opposite sides have different lengths.
		"""
		self._Arrange()

		return self._size.Copy()

	@InheritDocString(Component)
	def Draw(
		self,
		offset:     Nullable[Offset2D[float]] = None,
		*,
		identifier: Nullable[str] = None,
		cssClasses: Nullable[Iterable[str]] = None,
		tooltip:    Nullable[str] = None
	) -> Group2D[float]:
		if cssClasses is None:
			cssClasses = ("pytooling-diagram", )
		elif isinstance(cssClasses, Iterable) and not isinstance(cssClasses, str):
			cssClasses = ("pytooling-diagram", *cssClasses)

		self._size = None
		return super().Draw(offset, identifier=identifier, cssClasses=cssClasses, tooltip=tooltip)

	def _AddAxis(self, axis: Axis) -> None:
		"""
		Add an axis at each side it names.

		:param axis:                The axis, which has no parent.
		:raises DuplicateAxisError: If the diagram has an axis at one of the sides already.
		"""
		for side in axis._side:
			if side in self._axes:
				ex = DuplicateAxisError("Diagram has an axis at this side already.")
				ex.add_note(f"Got side '{side}'.")
				raise ex

		for side in axis._side:
			self._axes[side] = axis

		axis._parent = self

	def _AddPlot(self, plot: PlotElement) -> None:
		"""
		Add a plot in front of the others.

		:param plot:                   The plot, which has no parent.
		:raises NotInSameDiagramError: If an axis of the plot isn't an axis of this diagram.
		"""
		for (name, _), axis in zip(plot._AXES, (plot._axis, plot._crossedAxis)):
			if axis._parent is not self:
				ex = NotInSameDiagramError(f"Axis '{name}' of the plot isn't an axis of this diagram.")
				ex.add_note(f"Got axis with title '{axis._title}' and side '{axis._side}'.")
				raise ex

		self._plots.append(plot)
		plot._parent = self

	def _AxisLength(self, first: AxisSide, second: AxisSide, direction: str) -> float:
		"""
		Return the common length of the axes on two opposite sides.

		:param first:             The top or left side.
		:param second:            The bottom or right side.
		:param direction:         Direction of the axes for the message, ``horizontal`` or ``vertical``.
		:returns:                 The length.
		:raises MissingAxisError: If there is no axis at both sides.
		:raises EmptyAxisError:   If a category axis has no categories.
		:raises AxisLengthError:  If the axes have different lengths.
		"""
		axes = [self._axes[side] for side in (first, second) if side in self._axes]
		if len(axes) == 0:
			ex = MissingAxisError(f"Diagram has no {direction} axis.")
			ex.add_note(f"Add an axis at side '{first}' or '{second}'.")
			raise ex

		lengths = [axis.Length for axis in axes]
		if 0 in lengths:
			raise EmptyAxisError("Category axis has no categories.")
		elif not isclose(lengths[0], lengths[-1]):
			ex = AxisLengthError(f"Axes on opposite sides have different lengths: {lengths[0]} and {lengths[1]}.")
			ex.add_note(f"Got the {direction} axes at side '{first}' and '{second}'.")
			raise ex

		return lengths[0]

	def _Arrange(self) -> None:
		"""
		Compute the diagram's size, the position of the plot area, and the rooms for the axes at its sides.

		:raises MissingAxisError: If the diagram has no horizontal or no vertical axis.
		:raises EmptyAxisError:   If a category axis has no categories.
		:raises AxisLengthError:  If axes on opposite sides have different lengths.
		"""
		style =  self._style
		width =  self._AxisLength(AxisSide.Top, AxisSide.Bottom, "horizontal")
		height = self._AxisLength(AxisSide.Left, AxisSide.Right, "vertical")
		axes =   self._axes

		horizontal = [axes[side]._Overhang(style) for side in (AxisSide.Top, AxisSide.Bottom) if side in axes]
		vertical =   [axes[side]._Overhang(style) for side in (AxisSide.Left, AxisSide.Right) if side in axes]
		left =       max(overhang[0] for overhang in horizontal)
		right =      max(overhang[1] for overhang in horizontal)
		upper =      max(overhang[0] for overhang in vertical)
		lower =      max(overhang[1] for overhang in vertical)

		self._rooms = rooms = {side: 0.0 for side in AxisSide}
		for side, axis in axes.items():
			rooms[side] = axis.ComputeThickness(style)

		rooms[AxisSide.Top] =    max(rooms[AxisSide.Top], upper)
		rooms[AxisSide.Bottom] = max(rooms[AxisSide.Bottom], lower)

		# the title of a vertical axis can be in the corner beside the labels of the horizontal axes
		for side, overhang in (
			(AxisSide.Left,  left),
			(AxisSide.Right, right)
		):
			room = overhang
			if side in axes:
				room += 2 * style._padding
				if (caption := axes[side]._CornerCaption()) is not None:
					room += Axis._TextWidth(caption, style._smallFont)
			rooms[side] = max(rooms[side], room)

		top =        rooms[AxisSide.Top]
		totalWidth = rooms[AxisSide.Left] + width + rooms[AxisSide.Right]
		if self._title is not None:
			top +=       style._titleFont._size + 1.5 * style._padding
			totalWidth = max(totalWidth, style._padding + Axis._TextWidth(self._title, style._titleFont))

		bottom = top + height + rooms[AxisSide.Bottom]
		if self._legend is not None and self._legendPosition is LegendPosition.Below:
			legendSize = self._legend.Size
			bottom +=    2 * style._padding + legendSize._height
			totalWidth = max(totalWidth, legendSize._width)

		self._corner =        Offset2D(rooms[AxisSide.Left], top)
		self._plotSize =      Size2D(width, height)
		self._leftOverhang =  left
		self._rightOverhang = right
		self._upperOverhang = upper
		self._lowerOverhang = lower
		self._size =          Size2D(totalWidth, bottom)

	@InheritDocString(Component)
	def _CreateElements(self) -> list[Element2D[float]]:
		style =           self._style
		plots =           [
			Group2D(children=plot._CreateElements(style), cssClasses=(plot._CSS_CLASS, )) for plot in self._plots
		]
		if self._legend is not None and self._legendPosition is not LegendPosition.Below:
			self._CheckLegend(self._LegendBox(), plots)

		elements =        [self._CreatePlot(plots)]
		verticalSides =   [side for side in (AxisSide.Right, AxisSide.Left) if side in self._axes]
		horizontalSides = [side for side in (AxisSide.Top, AxisSide.Bottom) if side in self._axes]
		for side in verticalSides:
			elements.append(self._CreateVerticalAxis(side))

		for side in horizontalSides:
			elements.append(self._CreateHorizontalAxis(side))

		for horizontal in horizontalSides:
			# a long title of a vertical axis can take the whole room
			if self._rooms[horizontal] > (self._upperOverhang if horizontal is AxisSide.Top else self._lowerOverhang):
				for vertical in verticalSides:
					elements.append(self._CreateCorner(horizontal, vertical))

		if self._title is not None:
			elements.append(Text(
				Point2D(style._padding, 0), self._title, font=style._titleFont, fill=style._textFill, anchor=VerticalAnchor.Top
			))

		if self._legend is not None:
			if self._legendPosition is LegendPosition.Below:
				offset = Offset2D(0, self._size._height - self._legend.Size._height)
			else:
				box =    self._LegendBox()
				offset = Offset2D(self._corner._xOffset + box._minX, self._corner._yOffset + box._minY)

			elements.append(self._legend.Draw(offset, cssClasses=("pytooling-diagram-legend", )))

		return elements

	def _LegendBox(self) -> BoundingBox2D[float]:
		"""
		Compute the place of the legend in a corner of the plot area.

		:returns: The box, whose coordinates are relative to the plot area.
		"""
		padding = self._style._padding
		size =    self._legend.Size
		left =    padding
		top =     padding
		if self._legendPosition in (LegendPosition.UpperRight, LegendPosition.LowerRight):
			left = self._plotSize._width - padding - size._width

		if self._legendPosition in (LegendPosition.LowerLeft, LegendPosition.LowerRight):
			top = self._plotSize._height - padding - size._height

		return BoundingBox2D(left, top, left + size._width, top + size._height)

	def _CheckLegend(self, box: BoundingBox2D[float], plots: Iterable[Group2D[float]]) -> None:
		"""
		Report a legend in the plot area, which covers shapes, or is larger than the plot area.

		:param box:   Place of the legend.
		:param plots: The drawn plots, whose origin is the upper left corner of the plot area.
		"""
		size = self._plotSize
		if box._minX < 0 or box._minY < 0 or box._maxX > size._width or box._maxY > size._height:
			WarningCollector.Raise(
				LegendOverlapWarning("Legend is larger than the plot area.", shapeCount=0),
				notes="Use 'LegendPosition.Below', or a longer axis."
			)

		count = sum(self._CountCovered(group, 0, 0, box) for group in (*plots, self._plotArea))
		if count > 0:
			WarningCollector.Raise(
				LegendOverlapWarning(f"Legend covers {count} shapes in the plot area.", shapeCount=count),
				notes="Use another corner, 'LegendPosition.Below', or a wider range of an axis."
			)

	@classmethod
	def _CountCovered(cls, group: Group2D[float], left: float, top: float, box: BoundingBox2D[float]) -> int:
		"""
		Count the shapes of a group, which are within a box.

		Each part of a polyline is checked on its own. Of each other shape, and of a rotated group, the bounding box is
		checked.

		:param group: The group.
		:param left:  Horizontal offset of the group in the plot area.
		:param top:   Vertical offset of the group in the plot area.
		:param box:   The box in the plot area.
		:returns:     The number of shapes and parts of polylines.
		"""
		count = 0
		for child in group._children:
			if isinstance(child, Group2D) and (len(child._children) == 0 or child._rotation == 0):
				count += cls._CountCovered(child, left + child._offset._xOffset, top + child._offset._yOffset, box)
			elif isinstance(child, (LineSegment2D, Polyline)):
				points = (child._start, child._end) if isinstance(child, LineSegment2D) else child._points
				count += sum(
					box._IsTouchedBy(left + start._x, top + start._y, left + end._x, top + end._y)
					for start, end in zip(points, points[1:])
				)
			else:
				bounds = child.BoundingBox
				count += box.HasOverlap(BoundingBox2D(
					left + bounds._minX, top + bounds._minY, left + bounds._maxX, top + bounds._maxY
				))

		return count

	@staticmethod
	def _CutLine(line: LineSegment2D[float], box: BoundingBox2D[float]) -> list[LineSegment2D[float]]:
		"""
		Cut out the part of a horizontal or vertical line, which is within a box.

		:param line: The line.
		:param box:  The box.
		:returns:    A list of the line, if it's outside of the box, else of the parts on both sides of the box.
		"""
		start = line._start
		end =   line._end
		if not box._IsTouchedBy(start._x, start._y, end._x, end._y):
			return [line]

		if start._x == end._x:
			parts = (
				((start._x, start._y), (start._x, box._minY)),
				((start._x, box._maxY), (start._x, end._y))
			)
		else:
			parts = (
				((start._x, start._y), (box._minX, start._y)),
				((box._maxX, start._y), (end._x, start._y))
			)

		return [
			LineSegment2D(Point2D(*first), Point2D(*last), stroke=line._stroke)
			for first, last in parts if first[0] < last[0] or first[1] < last[1]
		]

	@staticmethod
	def _CreateBackground(minX: float, minY: float, maxX: float, maxY: float) -> Group2D[float]:
		"""
		Create the background of a sticky group: a transparent area in a group of its own.

		:param minX: Left side.
		:param minY: Upper side.
		:param maxX: Right side.
		:param maxY: Lower side.
		:returns:    A new group.
		"""
		return Group2D(children=(Axis._CreateArea(minX, minY, maxX, maxY), ), cssClasses=("pytooling-sticky-background", ))

	def _CreatePlot(self, plots: Iterable[Group2D[float]]) -> Group2D[float]:
		"""
		Create the plot area: its transparent area, the stripes, the grid lines, the plots, the shapes of the caller, and
		the lines of the axes, which cross each other at zero.

		:param plots: The drawn plots, whose origin is the upper left corner of the plot area.
		:returns:     A new group.
		"""
		axes =   self._axes
		left =   self._corner._xOffset
		top =    self._corner._yOffset
		right =  left + self._plotSize._width
		bottom = top + self._plotSize._height

		shapes: list[Element2D[float]] = [Axis._CreateArea(left, top, right, bottom)]
		# an axis on both sides is drawn once, and the stripes are behind the grid lines
		sides = (AxisSide.Left, AxisSide.Right, AxisSide.Top, AxisSide.Bottom)
		for axis in dict.fromkeys(axes[side] for side in sides if side in axes):
			if axis._hasGrid:
				shapes += axis._CreateGrid(self._style, left, top, right, bottom)

		if self._legend is not None and self._legendPosition is not LegendPosition.Below:
			box = self._LegendBox()
			box = BoundingBox2D(left + box._minX, top + box._minY, left + box._maxX, top + box._maxY)
			shapes = [
				part for shape in shapes
				for part in (self._CutLine(shape, box) if isinstance(shape, LineSegment2D) else (shape, ))
			]

		for group in plots:
			if len(group._children) > 0:
				group.Move(self._corner)
				shapes.append(group)

		if len(self._plotArea._children) > 0:
			plotArea = self._plotArea.Copy()
			plotArea.Move(self._corner)
			shapes.append(plotArea)

		lines: list[Element2D[float]] = []
		# the line of an axis on both sides is drawn once, with the ticks of the upper or left side
		for axis, side in {axes[side]: side for side in reversed(sides) if side in axes}.items():
			if (position := axis._CrossingPosition()) is not None:
				if axis.IsHorizontal:
					lines += axis._CreateLine(self._style, side, left, top + position)
				else:
					lines += axis._CreateLine(self._style, side, left + position, top)

		if len(lines) > 0:
			shapes.append(Group2D(children=lines, cssClasses=("pytooling-diagram-zero", )))

		return Group2D(children=shapes, cssClasses=("pytooling-diagram-plot", ))

	def _CreateVerticalAxis(self, side: AxisSide) -> Group2D[float]:
		"""
		Create the vertical axis at one side.

		:param side: The left or right side.
		:returns:    A new sticky group.
		"""
		top =  self._corner._yOffset
		room = self._rooms[side]
		if side is AxisSide.Left:
			left = 0.0
			mark = "pytooling-sticky-left"
		else:
			left = self._corner._xOffset + self._plotSize._width
			mark = "pytooling-sticky-right"

		shapes: list[Element2D[float]] = [self._CreateBackground(
			left, top - self._upperOverhang, left + room, top + self._plotSize._height + self._lowerOverhang
		)]
		shapes += self._axes[side]._CreateLabels(self._style, side, left, top, room)
		return Group2D(children=shapes, cssClasses=("pytooling-diagram-labels", mark))

	def _CreateHorizontalAxis(self, side: AxisSide) -> Group2D[float]:
		"""
		Create the horizontal axis at one side.

		:param side: The top or bottom side.
		:returns:    A new sticky group.
		"""
		left =  self._corner._xOffset
		right = left + self._plotSize._width
		room =  self._rooms[side]
		if side is AxisSide.Top:
			top =  self._corner._yOffset - room
			mark = "pytooling-sticky-top"
		else:
			top =  self._corner._yOffset + self._plotSize._height
			mark = "pytooling-sticky-bottom"

		shapes: list[Element2D[float]] = [
			self._CreateBackground(left - self._leftOverhang, top, right + self._rightOverhang, top + room)
		]
		shapes += self._axes[side]._CreateLabels(self._style, side, left, top, room)
		return Group2D(children=shapes, cssClasses=("pytooling-diagram-axis", mark))

	def _CreateCorner(self, horizontal: AxisSide, vertical: AxisSide) -> Group2D[float]:
		"""
		Create the corner between a horizontal and a vertical axis, which can hold the title of the vertical one.

		:param horizontal: The side of the horizontal axis, the top or bottom one.
		:param vertical:   The side of the vertical axis, the left or right one.
		:returns:          A new sticky group.
		"""
		room = self._rooms[horizontal]
		if horizontal is AxisSide.Top:
			top =    self._corner._yOffset - room
			bottom = self._corner._yOffset - self._upperOverhang
		else:
			top =    self._corner._yOffset + self._plotSize._height + self._lowerOverhang
			bottom = self._corner._yOffset + self._plotSize._height + room

		if vertical is AxisSide.Left:
			left =  0.0
			right = self._corner._xOffset - self._leftOverhang
		else:
			left =  self._corner._xOffset + self._plotSize._width + self._rightOverhang
			right = self._corner._xOffset + self._plotSize._width + self._rooms[AxisSide.Right]

		shapes: list[Element2D[float]] = [self._CreateBackground(left, top, right, bottom)]
		if (caption := self._axes[vertical]._CornerCaption()) is not None:
			shapes.append(self._CreateVerticalCaption(caption, horizontal, left + self._style._padding))

		return Group2D(children=shapes, cssClasses=("pytooling-diagram-corner", "pytooling-sticky-corner"))

	def _CreateVerticalCaption(self, caption: str, side: AxisSide, x: float) -> Text[float]:
		"""
		Create the title of a vertical axis, which is beside the tick labels of a horizontal axis.

		:param caption: The title with the unit.
		:param side:    The side of the horizontal axis, the top or bottom one.
		:param x:       Left side of the text.
		:returns:       A new text.
		"""
		style =    self._style
		distance = self._axes[side]._LabelDistance(style)
		if side is AxisSide.Top:
			y =      self._corner._yOffset - distance
			anchor = VerticalAnchor.Bottom
		else:
			y =      self._corner._yOffset + self._plotSize._height + distance
			anchor = VerticalAnchor.Top

		return Text(Point2D(x, y), caption, font=style._smallFont, fill=style._mutedFill, anchor=anchor)
