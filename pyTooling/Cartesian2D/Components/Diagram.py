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
The axes of a diagram: a time axis, which chooses its ticks.

An :class:`Axis` converts a value into a coordinate of the diagram's plot area, so the shapes in the plot area are
placed by it.

.. code-block:: Python

   timeAxis = TimeAxis(0, 600, 400, title="time")
   timeAxis.Position(150)    # 100.0

.. hint::

   See :ref:`high-level help <STRUCT/Cartesian2D/Components/Diagram>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Cartesian2D.Components.Style`
      |rarr| The style of a diagram.
"""
from __future__                             import annotations

from enum                                   import Enum
from math                                   import ceil, floor, log10
from typing                                 import ClassVar, Generator, Optional as Nullable

from pyTooling.Decorators                   import InheritDocString, export, readonly
from pyTooling.MetaClasses                  import ExtendedType, abstractclass, abstractmethod
from pyTooling.Common                       import getFullyQualifiedName
from pyTooling.Cartesian2D                  import Point2D
from pyTooling.Cartesian2D.Drawing          import Font, Text
from pyTooling.Cartesian2D.Components.Style import DiagramStyle


@export
class AxisSide(Enum):
	"""The side of the plot area, at which an axis is drawn."""

	Top =    0  #: Above the plot area.
	Bottom = 1  #: Below the plot area.


@export
class Tick(metaclass=ExtendedType, slots=True):
	"""
	A tick of an axis: a value, its coordinate, and the label beside it.

	It can't be changed after creation.
	"""

	_value:    float  #: Value on the axis.
	_position: float  #: Coordinate in the plot area.
	_label:    str    #: Text beside the tick.

	def __init__(self, value: float, position: float, label: str) -> None:
		"""
		Initializes a tick.

		:param value:       Value on the axis.
		:param position:    Coordinate in the plot area.
		:param label:       Text beside the tick.
		:raises ValueError: If parameter 'value' is None.
		:raises TypeError:  If parameter 'value' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'position' is None.
		:raises TypeError:  If parameter 'position' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'label' is None.
		:raises TypeError:  If parameter 'label' is not of type :class:`str`.
		"""
		for name, number in (
			("value",    value),
			("position", position)
		):
			if number is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(number, (int, float)):
				ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(number)}'.")
				raise ex

		if label is None:
			raise ValueError("Parameter 'label' is None.")
		elif not isinstance(label, str):
			ex = TypeError("Parameter 'label' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(label)}'.")
			raise ex

		self._value =    value
		self._position = position
		self._label =    label

	@readonly
	def Value(self) -> float:
		"""
		Read-only property to access the value on the axis (:attr:`_value`).

		:returns: The value.
		"""
		return self._value

	@readonly
	def Position(self) -> float:
		"""
		Read-only property to access the coordinate in the plot area (:attr:`_position`).

		:returns: The coordinate.
		"""
		return self._position

	@readonly
	def Label(self) -> str:
		"""
		Read-only property to access the text beside the tick (:attr:`_label`).

		:returns: The text.
		"""
		return self._label


@export
@abstractclass
class Axis(metaclass=ExtendedType, slots=True):
	"""
	Abstract base-class of a diagram's axis.

	An axis has a :attr:`Length`, and a method ``Position``, which converts a value into a coordinate from 0 to this
	length. A horizontal axis is counted from left to right, a vertical one from top to bottom.
	"""

	_side:  AxisSide       #: Side of the plot area, at which the axis is drawn.
	_title: Nullable[str]  #: Title of the axis, or ``None``.

	def __init__(self, side: AxisSide, title: Nullable[str] = None) -> None:
		"""
		Initializes the side and the title of an axis.

		:param side:        Side of the plot area, at which the axis is drawn.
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
		Read-only property to access the side of the plot area, at which the axis is drawn (:attr:`_side`).

		:returns: The side.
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
	@abstractmethod
	def Length(self) -> float:
		"""
		Read-only property to return the length of the axis, which is the width or height of the plot area.

		:returns: The length.
		"""

	@abstractmethod
	def ComputeThickness(self, style: DiagramStyle) -> float:
		"""
		Compute the room, which the axis with its labels and title needs beside the plot area.

		It's the height of a horizontal axis, and the width of a vertical one. It's computed from the fonts'
		:attr:`~pyTooling.Cartesian2D.Drawing.Font.CharacterWidth`.

		:param style:       The style of the diagram.
		:returns:           The height or width.
		:raises ValueError: If parameter 'style' is None.
		:raises TypeError:  If parameter 'style' is not of type
		                    :class:`~pyTooling.Cartesian2D.Components.Style.DiagramStyle`.
		"""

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
	so the labels don't overlap.
	"""

	_STEPS:       ClassVar[tuple[int, ...]] = (
		1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 900, 1800, 3600, 7200, 14400, 21600, 43200
	)                                                #: Distances of two ticks from a second to 12 hours, in seconds.
	_DAY:         ClassVar[int] =   86400            #: Seconds of a day.
	_TICK_LENGTH: ClassVar[float] = 4.0              #: Length of a tick.
	_LABEL_GAP:   ClassVar[float] = 2.0              #: Distance of a label from its tick.

	_begin:  float  #: Time at the left end in seconds.
	_end:    float  #: Time at the right end in seconds.
	_length: float  #: Length of the axis.

	def __init__(
		self,
		begin:  float,
		end:    float,
		length: float,
		*,
		title:  Nullable[str] = None,
		side:   AxisSide = AxisSide.Top
	) -> None:
		"""
		Initializes a time axis from its range and length.

		:param begin:       Time at the left end in seconds.
		:param end:         Time at the right end in seconds.
		:param length:      Length of the axis, which is the width of the plot area.
		:param title:       Optional, title of the axis. Default: ``None``, no title.
		:param side:        Optional, side of the plot area, at which the axis is drawn: at the top or at the bottom.
		                    Default: ``AxisSide.Top``.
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
		:raises ValueError: If parameter 'side' is None.
		:raises TypeError:  If parameter 'side' is not of type :class:`AxisSide`.
		:raises ValueError: If parameter 'side' is neither ``AxisSide.Top`` nor ``AxisSide.Bottom``.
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

		if side is not AxisSide.Top and side is not AxisSide.Bottom:
			ex = ValueError("Parameter 'side' is neither 'AxisSide.Top' nor 'AxisSide.Bottom'.")
			ex.add_note(f"Got value '{side}'.")
			raise ex

		self._begin =  begin
		self._end =    end
		self._length = length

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
		Compute the ticks: the smallest round distance is taken, at which the labels don't overlap.

		The distances are 1, 2, 5, 10, 15 and 30 seconds or minutes, and 1, 2, 4, 6 and 12 hours. Days and parts of a
		second are counted by 1, 2, 5, 10, 20 and so on. A label is written as ``m:ss``, or as ``h:mm:ss`` on an axis
		reaching one hour.

		:param style:       The style of the diagram.
		:returns:           A tuple containing the ticks from left to right.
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

		begin =  self._begin
		end =    self._end
		factor = self._length / (end - begin)
		for step, digits in self._IterateSteps(1 / factor):
			widest = max(self._TextWidth(self._FormatTime(time, digits), style._smallFont) for time in (begin, end))
			if step * factor >= widest + 2 * style._padding:
				break

		# the tolerance keeps a tick at the end of the axis, if the division isn't exact
		first = ceil(begin / step - 1e-6)
		last =  floor(end / step + 1e-6)
		ticks = []
		for index in range(first, last + 1):
			value = round(index * step, digits)
			ticks.append(Tick(value, self.Position(value), self._FormatTime(value, digits)))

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
		thickness = self._TICK_LENGTH + self._LABEL_GAP + size
		if self._title is not None:
			thickness += style._padding / 2 + size

		return thickness

	def _IterateSteps(self, smallest: float) -> Generator[tuple[float, int], None, None]:
		"""
		Iterate the round distances of two ticks, without an end.

		:param smallest: Smallest useful distance in seconds.
		:returns:        A generator of 2-tuples in ascending order, each consisting of:

		                 * The distance in seconds.
		                 * The number of decimals, which the labels of these ticks need.
		"""
		for exponent in range(floor(log10(smallest)), 0):
			for mantissa in (1, 2, 5):
				yield float(f"{mantissa}e{exponent}"), -exponent

		for step in self._STEPS:
			yield step, 0

		days = 1
		while True:
			for mantissa in (1, 2, 5):
				yield mantissa * days * self._DAY, 0

			days *= 10

	def _FormatTime(self, seconds: float, digits: int) -> str:
		"""
		Format a time as the label of a tick.

		:param seconds: The time in seconds.
		:param digits:  Number of decimals.
		:returns:       The time as ``m:ss``, or as ``h:mm:ss`` on an axis reaching one hour, followed by the decimals.
		"""
		scale = 10 ** digits
		total = round(abs(seconds) * scale)

		whole, fraction =    divmod(total, scale)
		minutes, remaining = divmod(whole, 60)
		label =              "-" if seconds < 0 and total > 0 else ""
		if max(abs(self._begin), abs(self._end)) < 3600:
			label += f"{minutes}:{remaining:02d}"
		else:
			label += f"{minutes // 60}:{minutes % 60:02d}:{remaining:02d}"

		if digits > 0:
			label += f".{fraction:0{digits}d}"

		return label
