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
The axes of a diagram: a time axis, which chooses its primary and secondary ticks.

An :class:`Axis` converts a value into a coordinate of the diagram's plot area, so the shapes in the plot area are
placed by it.

.. code-block:: Python

   timeAxis = TimeAxis(0, 600, 400, title="runtime", unit=TimeUnit.Minutes)
   timeAxis.Position(150)    # 100.0

.. hint::

   See :ref:`high-level help <STRUCT/Cartesian2D/Components/Diagram>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Cartesian2D.Components.Style`
      |rarr| The style of a diagram.
"""
from __future__                             import annotations

from enum                                   import Enum, Flag
from math                                   import ceil, floor, log10
from typing                                 import ClassVar, Generator, Optional as Nullable, Self

from pyTooling.Decorators                   import InheritDocString, export, readonly
from pyTooling.MetaClasses                  import ExtendedType, abstractclass, abstractmethod
from pyTooling.Common                       import getFullyQualifiedName
from pyTooling.Cartesian2D                  import Point2D
from pyTooling.Cartesian2D.Drawing          import Font, Text
from pyTooling.Cartesian2D.Components.Style import DiagramStyle


@export
class AxisSide(Flag):
	"""The sides of the plot area, at which an axis is drawn. A long diagram can have the same axis on both sides."""

	Top =    1 << 0  #: Above the plot area.
	Bottom = 1 << 1  #: Below the plot area.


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

	def _Caption(self) -> Nullable[str]:
		"""
		Compose the text describing the axis: the title and the unit.

		:returns: The text, or ``None``, if nothing is drawn.
		"""
		if self._title is None or (unit := self.Unit) is None:
			return self._title

		return f"{self._title} in {unit}"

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

		:returns: The symbol of the unit. Without a unit, it's ``min:s``, or ``h:min:s`` on an axis reaching one hour.
		"""
		if self._timeUnit is not None:
			return self._timeUnit._symbol

		return "h:min:s" if self._HasHours() else "min:s"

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

	def _LabelDistance(self, style: DiagramStyle) -> float:
		"""
		Compute the distance of a label from the line of the axis.

		:param style: The style of the diagram.
		:returns:     The length of the longer ticks, and the gap between a tick and its label.
		"""
		return max(style._primaryTickLength, style._secondaryTickLength) + self._LABEL_GAP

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
