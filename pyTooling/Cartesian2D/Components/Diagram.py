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
The axes of a diagram: a time axis, which chooses its primary and secondary ticks, and an axis of named categories.

An :class:`Axis` converts a value into a coordinate of the diagram's plot area, so the shapes in the plot area are
placed by it.

.. code-block:: Python

   timeAxis = TimeAxis(0, 600, 400, title="runtime", unit=TimeUnit.Minutes)
   rowAxis =  CategoryAxis(18, (Category("Build", categoryID="build"), Category("Test", categoryID="test")))

   x = timeAxis.Position(150)      # 100.0
   y = rowAxis.Position("test")    # 27.0

.. hint::

   See :ref:`high-level help <STRUCT/Cartesian2D/Components/Diagram>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Cartesian2D.Components.Style`
      |rarr| The style of a diagram.
"""
from __future__                             import annotations

from enum                                   import Enum, Flag
from math                                   import ceil, floor, log10
from typing                                 import ClassVar, Generator, Hashable, Iterable, Optional as Nullable, Self

from pyTooling.Decorators                   import InheritDocString, export, readonly
from pyTooling.Exceptions                   import DuplicateElementError, ElementNotFoundError
from pyTooling.MetaClasses                  import ExtendedType, abstractclass, abstractmethod
from pyTooling.Common                       import getFullyQualifiedName
from pyTooling.Cartesian2D                  import AlreadyOwnedError, Cartesian2DError, Element2D, Point2D
from pyTooling.Cartesian2D.Groups           import Group2D
from pyTooling.Cartesian2D.Drawing          import Fill, Font, LineSegment2D, Rectangle, Text, TextAlignment, \
                                                   VerticalAnchor
from pyTooling.Cartesian2D.Components.Style import DiagramStyle, TextStyle


@export
class DuplicateCategoryIDError(Cartesian2DError, DuplicateElementError):
	"""The exception is raised when an axis gets a category with an ID, which another of its categories has already."""


@export
class CategoryNotFoundError(Cartesian2DError, ElementNotFoundError):
	"""The exception is raised when an axis has no category with the requested ID."""


@export
class AxisSide(Flag):
	"""The sides of the plot area, at which an axis is drawn. A long diagram can have the same axis on both sides."""

	Top =    1 << 0  #: Above the plot area.
	Bottom = 1 << 1  #: Below the plot area.
	Left =   1 << 2  #: On the left of the plot area.
	Right =  1 << 3  #: On the right of the plot area.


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


@export
class Tick(metaclass=ExtendedType, slots=True):
	"""
	A tick of an axis: its coordinate, the value there, and the label beside it.

	A **primary** tick has a label, and a grid line in the plot area. A **secondary** tick between two primary ones is
	shorter, and has neither.

	The axis computes its ticks for a style (:meth:`TimeAxis.ComputeTicks`) and doesn't own them, so a tick has no parent.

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
	length. A horizontal axis is counted from left to right, a vertical one from top to bottom. The :attr:`Unit` of its
	values is drawn behind the title, like *runtime in min*.

	A derived class draws itself: its labels at a side in :meth:`_CreateLabels`, and its lines or stripes behind the data
	in :meth:`_CreateGrid`.
	"""

	_side:  AxisSide       #: Sides of the plot area, at which the axis is drawn.
	_title: Nullable[str]  #: Title of the axis, or ``None``.

	def __init__(self, side: AxisSide, title: Nullable[str] = None) -> None:
		"""
		Initializes the side and the title of an axis.

		:param side:        Sides of the plot area, at which the axis is drawn.
		:param title:       Optional, title of the axis. Default: ``None``, no title.
		:raises ValueError: If parameter 'side' is None.
		:raises TypeError:  If parameter 'side' is not of type :class:`AxisSide`.
		:raises TypeError:  If parameter 'title' is not of type :class:`str`.
		:raises ValueError: If parameter 'title' is empty.
		"""
		if side is None:
			raise ValueError("Parameter 'side' is None.")
		elif not isinstance(side, AxisSide):
			ex = TypeError("Parameter 'side' is not of type 'AxisSide'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(side)}'.")
			raise ex

		if title is not None:
			if not isinstance(title, str):
				ex = TypeError("Parameter 'title' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(title)}'.")
				raise ex
			elif title == "":
				raise ValueError("Parameter 'title' is empty.")

		self._side =  side
		self._title = title

	@readonly
	def Side(self) -> AxisSide:
		"""
		Read-only property to access the sides of the plot area, at which the axis is drawn (:attr:`_side`).

		:returns: One or several sides.
		"""
		return self._side

	@readonly
	def Title(self) -> Nullable[str]:
		"""
		Read-only property to access the title of the axis (:attr:`_title`).

		:returns: The title, or ``None``, if the axis has no title.
		"""
		return self._title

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
		              * The distance at the right or lower end. By default, both are 0.
		"""
		return 0.0, 0.0

	@abstractmethod
	def _CreateLabels(
		self, style: DiagramStyle, side: AxisSide, left: float, top: float, thickness: float
	) -> list[Element2D[float]]:
		"""
		Draw the axis with its labels at one side of the plot area.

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
class TimeAxis(Axis):
	"""
	A horizontal axis of times in seconds.

	It chooses the distance of its ticks (:meth:`ComputeTicks`): round in hours, minutes or seconds, and far enough apart,
	so the labels don't overlap. With a :class:`TimeUnit`, the labels are plain numbers, and the distances are round in
	this unit. Without one, a label is written as ``m:ss``, or as ``h:mm:ss`` on an axis reaching one hour.
	"""

	_STEPS:             ClassVar[tuple[tuple[int, float], ...]] = (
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
	)                                             #: Distances of primary and of secondary ticks up to a day, in seconds.
	_DECIMAL_STEPS:     ClassVar[tuple[tuple[int, int], ...]] = (
		(10, 2),
		(20, 5),
		(50, 10)
	)                                             #: The same for plain numbers, to be multiplied by a power of ten.
	_DAY:               ClassVar[int] =   86400   #: Seconds of a day.
	_LABEL_GAP:         ClassVar[float] = 2.0     #: Distance of a label from its tick.
	_PRIMARY_DISTANCE:   ClassVar[float] = 30.0   #: Smallest distance of two primary ticks, if their labels are short.
	_SECONDARY_DISTANCE: ClassVar[float] = 4.0    #: Smallest distance of two secondary ticks.

	_begin:    float                #: Time at the left end in seconds.
	_end:      float                #: Time at the right end in seconds.
	_length:   float                #: Length of the axis.
	_timeUnit: Nullable[_TimeUnit]  #: Unit of the labels, or ``None`` for minutes and seconds in one label.

	def __init__(
		self,
		begin:  float,
		end:    float,
		length: float,
		*,
		title:  Nullable[str] = None,
		unit:   Nullable[_TimeUnit] = None,
		side:   AxisSide = AxisSide.Top
	) -> None:
		"""
		Initializes a time axis from its range and length.

		:param begin:       Time at the left end in seconds.
		:param end:         Time at the right end in seconds.
		:param length:      Length of the axis, which is the width of the plot area.
		:param title:       Optional, title of the axis. Default: ``None``, no title.
		:param unit:        Optional, unit of the labels, which are plain numbers then. Default: ``None``, labels as
		                    ``m:ss`` or ``h:mm:ss``.
		:param side:        Optional, sides of the plot area, at which the axis is drawn: at the top, at the bottom,
		                    or both. Default: ``AxisSide.Top``.
		:raises ValueError: If parameter 'begin' is None.
		:raises TypeError:  If parameter 'begin' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'end' is None.
		:raises TypeError:  If parameter 'end' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'end' isn't greater than parameter 'begin'.
		:raises ValueError: If parameter 'length' is None.
		:raises TypeError:  If parameter 'length' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'length' isn't positive.
		:raises TypeError:  If parameter 'title' is not of type :class:`str`.
		:raises ValueError: If parameter 'title' is empty.
		:raises TypeError:  If parameter 'unit' is not of type :class:`TimeUnit`.
		:raises ValueError: If parameter 'side' is None.
		:raises TypeError:  If parameter 'side' is not of type :class:`AxisSide`.
		:raises ValueError: If parameter 'side' isn't a combination of ``AxisSide.Top`` and ``AxisSide.Bottom``.
		"""
		super().__init__(side, title)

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

		if end <= begin:
			ex = ValueError("Parameter 'end' isn't greater than parameter 'begin'.")
			ex.add_note(f"Got begin '{begin}' and end '{end}'.")
			raise ex

		if length <= 0:
			ex = ValueError("Parameter 'length' isn't positive.")
			ex.add_note(f"Got value '{length}'.")
			raise ex

		if unit is not None and not isinstance(unit, TimeUnit):
			ex = TypeError("Parameter 'unit' is not of type 'TimeUnit'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(unit)}'.")
			raise ex

		if side == AxisSide(0) or side not in AxisSide.Top | AxisSide.Bottom:
			ex = ValueError("Parameter 'side' isn't a combination of 'AxisSide.Top' and 'AxisSide.Bottom'.")
			ex.add_note(f"Got value '{side}'.")
			raise ex

		self._begin =    begin
		self._end =      end
		self._length =   length
		self._timeUnit = unit

	@readonly
	def Begin(self) -> float:
		"""
		Read-only property to access the time at the left end (:attr:`_begin`).

		:returns: The time in seconds.
		"""
		return self._begin

	@readonly
	def End(self) -> float:
		"""
		Read-only property to access the time at the right end (:attr:`_end`).

		:returns: The time in seconds.
		"""
		return self._end

	@readonly
	def Length(self) -> float:
		"""
		Read-only property to access the length of the axis, which is the width of the plot area (:attr:`_length`).

		:returns: The length.
		"""
		return self._length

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

	def Position(self, seconds: float) -> float:
		"""
		Convert a time into a coordinate of the plot area.

		:param seconds:     The time in seconds. A time outside of the axis gives a coordinate outside of the plot area.
		:returns:           The distance from the left side of the plot area.
		:raises ValueError: If parameter 'seconds' is None.
		:raises TypeError:  If parameter 'seconds' is not of type :class:`float` or :class:`int`.
		"""
		if seconds is None:
			raise ValueError("Parameter 'seconds' is None.")
		elif not isinstance(seconds, (int, float)):
			ex = TypeError("Parameter 'seconds' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(seconds)}'.")
			raise ex

		return (seconds - self._begin) / (self._end - self._begin) * self._length

	def ComputeTicks(self, style: DiagramStyle) -> tuple[Tick, ...]:
		"""
		Compute the primary and secondary ticks.

		For the primary ticks, the smallest round distance is taken, at which their labels don't overlap, but at least 30
		points. It's 1, 2, 5, 10, 15 or 30 seconds or minutes, 1, 2, 4, 6 or 12 hours, or 1, 2, 5, 10, 20 days and so on.
		With a unit, and for parts of a second, it's 1, 2, 5, 10, 20 and so on.

		Each distance of the primary ticks has one of the secondary ticks, e.g. a secondary tick every 2 seconds for a
		primary tick every 10 seconds. Secondary ticks are left out, if they are closer than 4 points, or if the style gives
		them no length.

		:param style:       The style of the diagram.
		:returns:           A tuple containing the primary and secondary ticks from left to right.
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

		unit =   1 if self._timeUnit is None else self._timeUnit._seconds
		begin =  self._begin / unit
		end =    self._end / unit
		factor = self._length / (end - begin)
		font =   style._smallFont
		for step, distance, digits in self._IterateSteps(1 / factor):
			widest = max(self._TextWidth(self._FormatTime(time, digits), font) for time in (begin, end))
			if step * factor >= max(widest + 2 * style._padding, self._PRIMARY_DISTANCE):
				break

		if style._secondaryTickLength == 0 or distance * factor < self._SECONDARY_DISTANCE:
			distance = step

		# the tolerance keeps a tick at the end of the axis, if the division isn't exact
		first = ceil(begin / distance - 1e-6)
		last =  floor(end / distance + 1e-6)
		count = round(step / distance)
		ticks = []
		for index in range(first, last + 1):
			time =    round(index * distance, 12)
			seconds = time * unit
			label =   self._FormatTime(time, digits) if index % count == 0 else None
			ticks.append(Tick(self.Position(seconds), seconds, label))

		return tuple(ticks)

	@InheritDocString(Axis)
	def ComputeThickness(self, style: DiagramStyle) -> float:
		if style is None:
			raise ValueError("Parameter 'style' is None.")
		elif not isinstance(style, DiagramStyle):
			ex = TypeError("Parameter 'style' is not of type 'DiagramStyle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(style)}'.")
			raise ex

		size =      style._smallFont._size
		thickness = self._LabelDistance(style) + size
		if self._Caption() is not None:
			thickness += style._padding / 2 + size

		return thickness

	@InheritDocString(Axis)
	def _LabelDistance(self, style: DiagramStyle) -> float:
		return max(style._primaryTickLength, style._secondaryTickLength) + self._LABEL_GAP

	@InheritDocString(Axis)
	def _Overhang(self, style: DiagramStyle) -> tuple[float, float]:
		left =  0.0
		right = 0.0
		if (caption := self._Caption()) is not None:
			left = right = max(0.0, (self._TextWidth(caption, style._smallFont) - self._length) / 2)

		ticks = [tick for tick in self.ComputeTicks(style) if tick._label is not None]
		if len(ticks) > 0:
			first = ticks[0]
			last =  ticks[-1]
			left =  max(left, self._TextWidth(first._label, style._smallFont) / 2 - first._position)
			right = max(right, self._TextWidth(last._label, style._smallFont) / 2 + last._position - self._length)

		return left, right

	@InheritDocString(Axis)
	def _CreateLabels(
		self, style: DiagramStyle, side: AxisSide, left: float, top: float, thickness: float
	) -> list[Element2D[float]]:
		if side is AxisSide.Top:
			direction = -1
			anchor =    VerticalAnchor.Bottom
			line =      top + thickness
		else:
			direction = 1
			anchor =    VerticalAnchor.Top
			line =      top

		ticks = self.ComputeTicks(style)

		shapes: list[Element2D[float]] = []
		if style._axisLine is not None:
			shapes.append(LineSegment2D(Point2D(left, line), Point2D(left + self._length, line), stroke=style._axisLine))
			for tick in ticks:
				length = style._secondaryTickLength if tick._label is None else style._primaryTickLength
				if length > 0:
					x = left + tick._position
					shapes.append(LineSegment2D(Point2D(x, line), Point2D(x, line + direction * length), stroke=style._axisLine))

		y = line + direction * self._LabelDistance(style)
		for tick in ticks:
			if tick._label is not None:
				shapes.append(Text(
					Point2D(left + tick._position, y), tick._label, font=style._smallFont, fill=style._textFill,
					alignment=TextAlignment.Center, anchor=anchor
				))

		if (caption := self._Caption()) is not None:
			y += direction * (style._smallFont._size + style._padding / 2)
			shapes.append(Text(
				Point2D(left + self._length / 2, y), caption, font=style._smallFont, fill=style._mutedFill,
				alignment=TextAlignment.Center, anchor=anchor
			))

		return shapes

	@InheritDocString(Axis)
	def _CreateGrid(
		self, style: DiagramStyle, left: float, top: float, right: float, bottom: float
	) -> list[Element2D[float]]:
		if style._gridLine is None:
			return []

		return [
			LineSegment2D(
				Point2D(left + tick._position, top), Point2D(left + tick._position, bottom), stroke=style._gridLine
			)
			for tick in self.ComputeTicks(style) if tick._label is not None
		]

	@InheritDocString(Axis)
	def _Caption(self) -> Nullable[str]:
		if self._title is None and self._timeUnit is not None:
			return self._timeUnit._symbol

		return super()._Caption()

	def _IterateSteps(self, smallest: float) -> Generator[tuple[float, float, int], None, None]:
		"""
		Iterate the round distances of two ticks, without an end.

		:param smallest: Smallest useful distance in the unit of the labels, or in seconds without a unit.
		:returns:        A generator of 3-tuples in ascending order, each consisting of:

		                 * The distance of the primary ticks.
		                 * The distance of the secondary ticks.
		                 * The number of decimals, which the labels of the primary ticks need.
		"""
		exponent = floor(log10(smallest))
		factor =   1
		if self._timeUnit is None:
			for power in range(exponent, 0):
				for step, distance in self._DECIMAL_STEPS:
					yield float(f"{step}e{power - 1}"), float(f"{distance}e{power - 1}"), -power

			for step, distance in self._STEPS:
				yield step, distance, 0

			exponent = 0
			factor =   self._DAY

		while True:
			for step, distance in self._DECIMAL_STEPS:
				yield (
					float(f"{step}e{exponent - 1}") * factor, float(f"{distance}e{exponent - 1}") * factor, max(0, -exponent)
				)

			exponent += 1

	def _FormatTime(self, time: float, digits: int) -> str:
		"""
		Format a time as the label of a tick.

		:param time:   The time in the unit of the labels, or in seconds without a unit.
		:param digits: Number of decimals.
		:returns:      The time as plain number, or as ``m:ss`` or ``h:mm:ss`` without a unit, followed by the decimals.
		"""
		if self._timeUnit is not None:
			return f"{time:.{digits}f}"

		scale = 10 ** digits
		total = round(abs(time) * scale)

		whole, fraction =    divmod(total, scale)
		minutes, remaining = divmod(whole, 60)
		label =              "-" if time < 0 and total > 0 else ""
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
class Category(metaclass=ExtendedType, slots=True):
	"""
	An item on a :class:`CategoryAxis`, like the row of a chart: a name, which can be indented.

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
		                                  drawing. On an axis on both sides, the second one gets the suffix ``-right``.
		                                  Default: ``None``, no identifier.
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
	A vertical axis on the left or right of the plot area, or on both sides: categories from top to bottom, each of the
	same height.

	The names are aligned to the left, and indented by the category's :attr:`~Category.Depth`.
	"""

	_categorySize:   float                     #: Height of a category.
	_categories:     list[Category]            #: Categories from top to bottom.
	_categoriesByID: dict[Hashable, Category]  #: Categories having an ID, by their ID.

	def __init__(
		self,
		categorySize: float,
		categories:   Nullable[Iterable[Category]] = None,
		*,
		title:        Nullable[str] = None,
		side:         AxisSide = AxisSide.Left
	) -> None:
		"""
		Initializes an axis from the height of a category and the categories.

		:param categorySize:              Height of a category.
		:param categories:                Optional, categories from top to bottom. Default: ``None``, no categories.
		:param title:                     Optional, title of the axis. Default: ``None``, no title.
		:param side:                      Optional, sides of the plot area, at which the axis is drawn: on the left, on the
		                                  right, or both. Default: ``AxisSide.Left``.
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
		:raises ValueError:               If parameter 'side' isn't a combination of ``AxisSide.Left`` and
		                                  ``AxisSide.Right``.
		"""
		super().__init__(side, title)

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

		if side == AxisSide(0) or side not in AxisSide.Left | AxisSide.Right:
			ex = ValueError("Parameter 'side' isn't a combination of 'AxisSide.Left' and 'AxisSide.Right'.")
			ex.add_note(f"Got value '{side}'.")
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

	@readonly
	def CategorySize(self) -> float:
		"""
		Read-only property to access the height of a category (:attr:`_categorySize`).

		:returns: The height.
		"""
		return self._categorySize

	@readonly
	def Categories(self) -> tuple[Category, ...]:
		"""
		Read-only property to return the categories (:attr:`_categories`).

		:returns: A tuple containing the categories, from top to bottom.
		"""
		return tuple(self._categories)

	@readonly
	def Length(self) -> float:
		"""
		Read-only property to return the length of the axis, which is the height of the plot area.

		:returns: The height of all categories.
		"""
		return len(self._categories) * self._categorySize

	def Position(self, categoryID: Hashable) -> float:
		"""
		Convert the ID of a category into a coordinate of the plot area: the middle of the category.

		:param categoryID:             ID of the category.
		:returns:                      The distance from the upper side of the plot area.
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

		width = 0.0 if self._title is None else self._TextWidth(self._title, style._smallFont)
		for category in self._categories:
			textStyle = category._style
			font =      style._font if textStyle is None or textStyle._font is None else textStyle._font
			width =     max(width, category._depth * style._indentation + self._TextWidth(category._name, font))

		return width + 2 * style._padding

	@InheritDocString(Axis)
	def _LabelDistance(self, style: DiagramStyle) -> float:
		return style._padding

	@InheritDocString(Axis)
	def _CreateLabels(
		self, style: DiagramStyle, side: AxisSide, left: float, top: float, thickness: float
	) -> list[Element2D[float]]:
		shapes = self._CreateGrid(style, left, top, left + thickness, top + self.Length)
		for category in self._categories:
			font = style._font
			fill = style._textFill
			if (textStyle := category._style) is not None:
				if textStyle._font is not None:
					font = textStyle._font

				if textStyle._fill is not None:
					fill = textStyle._fill

			x =    left + self._LabelDistance(style) + category._depth * style._indentation
			y =    top + (category._index + 0.5) * self._categorySize
			name = Text(Point2D(x, y), category._name, font=font, fill=fill, anchor=VerticalAnchor.Middle)
			if category._identifier is None:
				shapes.append(name)
			else:
				isSecond =   side is AxisSide.Right and AxisSide.Left in self._side
				identifier = f"{category._identifier}-right" if isSecond else category._identifier
				shapes.append(Group2D(None, (name, ), identifier=identifier))

		return shapes

	@InheritDocString(Axis)
	def _CreateGrid(
		self, style: DiagramStyle, left: float, top: float, right: float, bottom: float
	) -> list[Element2D[float]]:
		if style._stripeFill is None:
			return []

		stripes: list[Element2D[float]] = []
		for index in range(0, len(self._categories), 2):
			upper = top + index * self._categorySize
			stripes.append(self._CreateArea(left, upper, right, upper + self._categorySize, style._stripeFill))

		return stripes

	def _AddCategory(self, category: Category) -> None:
		"""
		Add a category below the others.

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
