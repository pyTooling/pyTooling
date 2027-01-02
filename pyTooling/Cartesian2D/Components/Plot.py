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
# Copyright 2027-2027 Patrick Lehmann - Boetzingen, Germany                                                            #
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
Plots: the data of a diagram, drawn as bars in its plot area.

A plot is a :class:`~pyTooling.Cartesian2D.Components.Component`, which converts the values of its series into shapes by
two axes of a diagram. It is drawn and added to the diagram's
:attr:`~pyTooling.Cartesian2D.Components.Diagram.DiagramBox.PlotArea`, so the diagram doesn't know what it shows.

.. code-block:: Python

   names =    (Category("Linux", categoryID="lin"), Category("macOS", categoryID="mac"))
   platform = CategoryAxis(60, names, side=AxisSide.Bottom)
   memory =   NumberAxis(0, 1000, 120, title="memory", unit="MiB")
   box =      DiagramBox((platform, memory))

   plot = BarPlot(platform, memory)
   BarSeries("v1.0", {"lin": 812, "mac": 977}, Fill(RGBAColor(0, 114, 178)), parent=plot)
   box.PlotArea.AddChild(plot.Draw())

.. hint::

   See :ref:`high-level help <STRUCT/Cartesian2D/Components/Plot>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Cartesian2D.Components.Diagram`
      |rarr| The diagram with its axes.
"""
from __future__                               import annotations

from enum                                     import Enum
from math                                     import isfinite
from typing                                   import ClassVar, Generic, Hashable, Iterable, Mapping, \
                                                     Optional as Nullable, TypeVar

from pyTooling.Decorators                     import InheritDocString, export, readonly
from pyTooling.MetaClasses                    import ExtendedType, abstractclass, abstractmethod
from pyTooling.Common                         import getFullyQualifiedName
from pyTooling.Warning                        import Warning, WarningCollector
from pyTooling.Cartesian2D                    import AlreadyOwnedError, Element2D, Offset2D, Point2D, Size2D
from pyTooling.Cartesian2D.Groups             import Group2D
from pyTooling.Cartesian2D.Drawing            import Fill, Rectangle
from pyTooling.Cartesian2D.Components         import Component
from pyTooling.Cartesian2D.Components.Diagram import Axis, CategoryAxis, RangeAxis


__all__ = ["SeriesType"]

SeriesType = TypeVar("SeriesType", bound="Series")
"""Type variable for the series of a plot."""

_Fill = Fill
"""
Alias of :class:`~pyTooling.Cartesian2D.Drawing.Fill` for annotations in a class with a property named ``Fill``, which
the class body binds.
"""


@export
class OutOfRangeWarning(Warning):
	"""
	Warning emitted when a value is drawn outside of its axis, or if the bars can't begin at zero.

	.. attention::

	   It's a non-critical warning: without a :class:`~pyTooling.Warning.WarningCollector` up the call-hierarchy, it's
	   dropped silently. The shape is drawn outside of the plot area, so the drawing shows it, too.
	"""

	_value: float  #: The value, which is outside of the axis.

	def __init__(self, message: str, /, *, value: float) -> None:
		"""
		Initializes the warning with the value.

		:param message: The warning's message.
		:param value:   The value, which is outside of the axis.
		"""
		super().__init__(message)
		self._value = value

	@readonly
	def Value(self) -> float:
		"""
		Read-only property to access the value, which is outside of the axis (:attr:`_value`).

		:returns: The value.
		"""
		return self._value


@export
class BarArrangement(Enum):
	"""The arrangement of the bars of several series in a category."""

	SideBySide = 0  #: The bars are beside each other, and each begins at zero.
	Stacked =    1  #: A bar begins at the end of the one before. Positive and negative values are stacked separately.


@export
@abstractclass
class PlotComponent(Component):
	"""
	Abstract base-class of a component, which is drawn in the plot area of a diagram.

	It's placed by two axes, a horizontal and a vertical one. Its :attr:`Size` is the one of the plot area, and its upper
	left corner is the one of the plot area. So the drawing is added to the
	:attr:`~pyTooling.Cartesian2D.Components.Diagram.DiagramBox.PlotArea` without an offset.

	The axes are read, when the component is drawn.
	"""

	_AXES:      ClassVar[tuple[tuple[str, type[Axis]], ...]]  #: Parameter name and type of both axes.
	_CSS_CLASS: ClassVar[str]                                 #: CSS class of the drawn group in an SVG image.

	_axis:        Axis  #: Axis of the keys.
	_crossedAxis: Axis  #: The other axis, which is perpendicular to it.

	def __init__(self, axis: Axis, crossedAxis: Axis) -> None:
		"""
		Initializes the axes.

		The messages name both axes as the derived class names them.

		:param axis:        Axis of the keys.
		:param crossedAxis: The other axis, which is perpendicular to it.
		:raises ValueError: If parameter 'axis' is None.
		:raises TypeError:  If parameter 'axis' is not of the needed type of axis.
		:raises ValueError: If parameter 'crossedAxis' is None.
		:raises TypeError:  If parameter 'crossedAxis' is not of the needed type of axis.
		:raises ValueError: If parameter 'crossedAxis' has the same direction as parameter 'axis'.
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

		self._axis =        axis
		self._crossedAxis = crossedAxis

	@readonly
	def Size(self) -> Size2D[float]:
		"""
		Read-only property to return the size of the plot area, which follows from the lengths of the axes.

		:returns: A new size.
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
			cssClasses = (self._CSS_CLASS, )
		elif isinstance(cssClasses, Iterable) and not isinstance(cssClasses, str):
			cssClasses = (self._CSS_CLASS, *cssClasses)

		self._size = None
		return super().Draw(offset, identifier=identifier, cssClasses=cssClasses, tooltip=tooltip)

	@InheritDocString(Component)
	def _Arrange(self) -> None:
		width =  self._axis.Length
		height = self._crossedAxis.Length
		if not self._axis.IsHorizontal:
			width, height = height, width

		self._size = Size2D(width, height)

	def _At(self, along: float, across: float) -> Point2D[float]:
		"""
		Convert a position into a point of the plot area.

		:param along:  Coordinate on the axis of the keys.
		:param across: Coordinate on the other axis.
		:returns:      A new point.
		"""
		return Point2D(along, across) if self._axis.IsHorizontal else Point2D(across, along)


@export
@abstractclass
class Series(metaclass=ExtendedType, slots=True):
	"""
	Abstract base-class of the data of a plot, which is drawn in one style: a name, and a value per key.

	A series belongs to one plot, its :attr:`Parent`. It's added to the plot either by creating it with parameter
	``parent``, or by giving it to the plot's initializer.
	"""

	_PARENT_TYPE: ClassVar[type[Plot]]  #: Type of the plot this series can belong to.

	_name:   str                              #: Name of the series.
	_values: dict[Hashable, Nullable[float]]  #: Values by their key. ``None`` is a missing value.
	_parent: Nullable[Plot]                   #: The plot this series belongs to, or ``None``.

	def __init__(
		self,
		name:   str,
		values: Mapping[Hashable, Nullable[float]],
		*,
		parent: Nullable[Plot] = None
	) -> None:
		"""
		Initializes the name and the values; the derived class registers itself in its parent.

		:param name:        Name of the series.
		:param values:      Values by their key, which the axis of the keys converts into a coordinate. ``None`` is a
		                    missing value.
		:param parent:      Optional, the plot this series is added to. Default: ``None``, no parent.
		:raises ValueError: If parameter 'name' is None.
		:raises TypeError:  If parameter 'name' is not of type :class:`str`.
		:raises ValueError: If parameter 'name' is empty.
		:raises ValueError: If parameter 'values' is None.
		:raises TypeError:  If parameter 'values' is not a mapping.
		:raises TypeError:  If a value of parameter 'values' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If a value of parameter 'values' isn't finite.
		:raises TypeError:  If parameter 'parent' is not of the needed type of plot.
		"""
		if name is None:
			raise ValueError("Parameter 'name' is None.")
		elif not isinstance(name, str):
			ex = TypeError("Parameter 'name' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
			raise ex
		elif name == "":
			raise ValueError("Parameter 'name' is empty.")

		if values is None:
			raise ValueError("Parameter 'values' is None.")
		elif not isinstance(values, Mapping):
			ex = TypeError("Parameter 'values' is not a mapping.")
			ex.add_note(f"Got type '{getFullyQualifiedName(values)}'.")
			raise ex

		for key, value in values.items():
			if value is None:
				continue
			elif not isinstance(value, (int, float)):
				ex = TypeError("A value of parameter 'values' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(value)}' for key '{key}'.")
				raise ex
			elif not isfinite(value):
				ex = ValueError("A value of parameter 'values' isn't finite.")
				ex.add_note(f"Got value '{value}' for key '{key}'. Use 'None' for a missing value.")
				raise ex

		if parent is not None and not isinstance(parent, self._PARENT_TYPE):
			ex = TypeError(f"Parameter 'parent' is not of type '{self._PARENT_TYPE.__name__}'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
			raise ex

		self._name =   name
		self._values = dict(values)
		self._parent = None

	@readonly
	def Name(self) -> str:
		"""
		Read-only property to access the name of the series (:attr:`_name`).

		:returns: The name.
		"""
		return self._name

	@readonly
	def Values(self) -> Mapping[Hashable, Nullable[float]]:
		"""
		Read-only property to access the values by their key (:attr:`_values`).

		:returns: The dictionary. A missing value is ``None``.
		"""
		return self._values

	@readonly
	def Parent(self) -> Nullable[Plot]:
		"""
		Read-only property to access the plot this series belongs to (:attr:`_parent`).

		:returns: The plot, or ``None``, if the series has no parent.
		"""
		return self._parent


@export
@abstractclass
class Plot(PlotComponent, Generic[SeriesType]):
	"""
	Abstract base-class of a plot: several series, whose values are drawn by an axis of keys and an axis of values.

	A key is what the method ``Position`` of its axis takes: the ID of a category, or a number.
	"""

	_AXES:        ClassVar[tuple[tuple[str, type[Axis]], ...]] = (
		("keyAxis",   Axis),
		("valueAxis", RangeAxis)
	)                                     #: Parameter name and type of both axes.
	_SERIES_TYPE: ClassVar[type[Series]]  #: Type of the series of this plot.
	_TOLERANCE:   ClassVar[float] = 1e-9  #: Distance of a value from its axis, which is ignored, relative to the axis.

	_series: list[SeriesType]  #: Series of the plot, from back to front.

	def __init__(
		self,
		keyAxis:   Axis,
		valueAxis: RangeAxis,
		series:    Nullable[Iterable[SeriesType]] = None
	) -> None:
		"""
		Initializes a plot from its axes and series.

		:param keyAxis:            Axis of the keys.
		:param valueAxis:          Axis of the values, perpendicular to the other one.
		:param series:             Optional, series of the plot. Default: ``None``, no series.
		:raises ValueError:        If parameter 'keyAxis' is None.
		:raises TypeError:         If parameter 'keyAxis' is not of the needed type of axis.
		:raises ValueError:        If parameter 'valueAxis' is None.
		:raises TypeError:         If parameter 'valueAxis' is not of type
		                           :class:`~pyTooling.Cartesian2D.Components.Diagram.RangeAxis`.
		:raises ValueError:        If parameter 'valueAxis' has the same direction as parameter 'keyAxis'.
		:raises TypeError:         If parameter 'series' is not iterable.
		:raises ValueError:        If an element of parameter 'series' is None.
		:raises TypeError:         If an element of parameter 'series' is not of the plot's type of series.
		:raises AlreadyOwnedError: If an element of parameter 'series' belongs to a plot already.
		"""
		super().__init__(keyAxis, valueAxis)

		if series is not None and not isinstance(series, Iterable):
			ex = TypeError("Parameter 'series' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(series)}'.")
			raise ex

		self._series = []

		if series is not None:
			for element in series:
				if element is None:
					raise ValueError("An element of parameter 'series' is None.")
				elif not isinstance(element, self._SERIES_TYPE):
					ex = TypeError(f"An element of parameter 'series' is not of type '{self._SERIES_TYPE.__name__}'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
					raise ex
				elif element._parent is not None:
					ex = AlreadyOwnedError("Series is owned by a plot already.")
					ex.add_note(f"Got series '{element._name}'.")
					raise ex from ValueError("An element of parameter 'series' belongs to a plot.")

				self._AddSeries(element)

	@readonly
	def KeyAxis(self) -> Axis:
		"""
		Read-only property to access the axis of the keys (:attr:`_axis`).

		:returns: The axis.
		"""
		return self._axis

	@readonly
	def ValueAxis(self) -> RangeAxis:
		"""
		Read-only property to access the axis of the values (:attr:`_crossedAxis`).

		:returns: The axis.
		"""
		return self._crossedAxis

	@readonly
	def Series(self) -> tuple[SeriesType, ...]:
		"""
		Read-only property to return the series (:attr:`_series`).

		:returns: A tuple containing the series, in the order they were added.
		"""
		return tuple(self._series)

	def _AddSeries(self, series: SeriesType) -> None:
		"""
		Add a series in front of the others.

		:param series: The series, which has no parent.
		"""
		series._parent = self
		self._series.append(series)

	def _CheckRange(self, value: float) -> None:
		"""
		Report a value, which is outside of its axis.

		A sum of values has a rounding error, which isn't reported.

		:param value: The value.
		"""
		axis =      self._crossedAxis
		tolerance = (axis._end - axis._begin) * self._TOLERANCE
		if not axis._begin - tolerance <= value <= axis._end + tolerance:
			WarningCollector.Raise(
				OutOfRangeWarning(f"Value {value} is outside of the axis from {axis._begin} to {axis._end}.", value=value)
			)

	def _CreateTooltip(self, series: SeriesType, key: Hashable, value: float) -> str:
		"""
		Compose the tooltip of a value.

		:param series: The series.
		:param key:    The key of the value.
		:param value:  The value.
		:returns:      The name of the series, and the key with its value.
		"""
		axis = self._axis
		name = axis._categoriesByID[key]._name if isinstance(axis, CategoryAxis) else key
		return f"{series._name}\n{name}: {value}"


@export
class BarSeries(Series):
	"""The bars of a :class:`BarPlot` in one color: a value per category."""

	_fill: _Fill  #: Color of the bars.

	def __init__(
		self,
		name:   str,
		values: Mapping[Hashable, Nullable[float]],
		fill:   _Fill,
		*,
		parent: Nullable[BarPlot] = None
	) -> None:
		"""
		Initializes a series from its values and its color.

		:param name:        Name of the series.
		:param values:      Values by the ID of their category. A category without a value, or with ``None``, has no bar.
		:param fill:        Color of the bars.
		:param parent:      Optional, the plot this series is added to. Default: ``None``, no parent.
		:raises ValueError: If parameter 'name' is None.
		:raises TypeError:  If parameter 'name' is not of type :class:`str`.
		:raises ValueError: If parameter 'name' is empty.
		:raises ValueError: If parameter 'values' is None.
		:raises TypeError:  If parameter 'values' is not a mapping.
		:raises TypeError:  If a value of parameter 'values' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If a value of parameter 'values' isn't finite.
		:raises ValueError: If parameter 'fill' is None.
		:raises TypeError:  If parameter 'fill' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Fill`.
		:raises TypeError:  If parameter 'parent' is not of type :class:`BarPlot`.
		"""
		super().__init__(name, values, parent=parent)

		if fill is None:
			raise ValueError("Parameter 'fill' is None.")
		elif not isinstance(fill, Fill):
			ex = TypeError("Parameter 'fill' is not of type 'Fill'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fill)}'.")
			raise ex

		self._fill = fill

		if parent is not None:
			parent._AddSeries(self)

	@readonly
	def Fill(self) -> _Fill:
		"""
		Read-only property to access the color of the bars (:attr:`_fill`).

		:returns: The color.
		"""
		return self._fill


@export
class BarPlot(Plot[BarSeries]):
	"""
	Bars in the categories of an axis. They are vertical, if the category axis is horizontal, and horizontal else.

	A bar begins at zero, and ends at its value, so bars of negative values grow to the other side. The bars of several
	series are beside each other, or stacked (:class:`BarArrangement`).

	In an SVG image, each bar has a tooltip with the name of the series, the name of the category, and the value.
	"""

	_AXES:        ClassVar[tuple[tuple[str, type[Axis]], ...]] = (
		("keyAxis",   CategoryAxis),
		("valueAxis", RangeAxis)
	)                                                                 #: Parameter name and type of both axes.
	_CSS_CLASS:   ClassVar[str] =          "pytooling-diagram-bars"   #: CSS class of the drawn group in an SVG image.
	_SERIES_TYPE: ClassVar[type[Series]] = BarSeries                  #: Type of the series of this plot.
	_BAR_GAP:     ClassVar[float] =        1.0                        #: Distance of bars beside each other.

	_arrangement: BarArrangement  #: Arrangement of the bars of several series.
	_barWidth:    float           #: Width of all bars of a category, relative to the category.

	def __init__(
		self,
		keyAxis:     CategoryAxis,
		valueAxis:   RangeAxis,
		series:      Nullable[Iterable[BarSeries]] = None,
		*,
		arrangement: BarArrangement = BarArrangement.SideBySide,
		barWidth:    float = 0.7
	) -> None:
		"""
		Initializes a plot of bars from its axes and series.

		:param keyAxis:            Axis of the categories.
		:param valueAxis:          Axis of the values, perpendicular to the other one.
		:param series:             Optional, series of the plot. Default: ``None``, no series.
		:param arrangement:        Optional, arrangement of the bars of several series. Default:
		                           ``BarArrangement.SideBySide``.
		:param barWidth:           Optional, width of all bars of a category, relative to the size of the category. Default:
		                           ``0.7``.
		:raises ValueError:        If parameter 'keyAxis' is None.
		:raises TypeError:         If parameter 'keyAxis' is not of type
		                           :class:`~pyTooling.Cartesian2D.Components.Diagram.CategoryAxis`.
		:raises ValueError:        If parameter 'valueAxis' is None.
		:raises TypeError:         If parameter 'valueAxis' is not of type
		                           :class:`~pyTooling.Cartesian2D.Components.Diagram.RangeAxis`.
		:raises ValueError:        If parameter 'valueAxis' has the same direction as parameter 'keyAxis'.
		:raises TypeError:         If parameter 'series' is not iterable.
		:raises ValueError:        If an element of parameter 'series' is None.
		:raises TypeError:         If an element of parameter 'series' is not of type :class:`BarSeries`.
		:raises AlreadyOwnedError: If an element of parameter 'series' belongs to a plot already.
		:raises ValueError:        If parameter 'arrangement' is None.
		:raises TypeError:         If parameter 'arrangement' is not of type :class:`BarArrangement`.
		:raises ValueError:        If parameter 'barWidth' is None.
		:raises TypeError:         If parameter 'barWidth' is not of type :class:`float` or :class:`int`.
		:raises ValueError:        If parameter 'barWidth' isn't greater than 0 and at most 1.
		"""
		super().__init__(keyAxis, valueAxis, series)

		if arrangement is None:
			raise ValueError("Parameter 'arrangement' is None.")
		elif not isinstance(arrangement, BarArrangement):
			ex = TypeError("Parameter 'arrangement' is not of type 'BarArrangement'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(arrangement)}'.")
			raise ex

		if barWidth is None:
			raise ValueError("Parameter 'barWidth' is None.")
		elif not isinstance(barWidth, (int, float)):
			ex = TypeError("Parameter 'barWidth' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(barWidth)}'.")
			raise ex
		elif not 0 < barWidth <= 1:
			ex = ValueError("Parameter 'barWidth' isn't greater than 0 and at most 1.")
			ex.add_note(f"Got value '{barWidth}'.")
			raise ex

		self._arrangement = arrangement
		self._barWidth =    barWidth

	@readonly
	def Arrangement(self) -> BarArrangement:
		"""
		Read-only property to access the arrangement of the bars of several series (:attr:`_arrangement`).

		:returns: The arrangement.
		"""
		return self._arrangement

	@readonly
	def BarWidth(self) -> float:
		"""
		Read-only property to access the width of all bars of a category, relative to the category (:attr:`_barWidth`).

		:returns: The factor, greater than 0 and at most 1.
		"""
		return self._barWidth

	@InheritDocString(Component)
	def _CreateElements(self) -> list[Element2D[float]]:
		if len(self._series) == 0:
			return []

		valueAxis = self._crossedAxis
		base =      min(max(0, valueAxis._begin), valueAxis._end)
		if base != 0:
			WarningCollector.Raise(
				OutOfRangeWarning("Bars don't begin at zero, which is outside of the axis.", value=0),
				notes=(f"Got an axis from {valueAxis._begin} to {valueAxis._end}.", f"The bars begin at {base}.")
			)

		isStacked = self._arrangement is BarArrangement.Stacked
		room =      self._barWidth * self._axis._categorySize
		first =     -room / 2
		if not isStacked:
			room /= len(self._series)

		ends: dict[tuple[Hashable, bool], float] = {}
		bars: list[Element2D[float]] = []
		for index, series in enumerate(self._series):
			for key, value in series._values.items():
				if value is None:
					continue

				left = self._axis.Position(key) + first + (0 if isStacked else index * room)
				if isStacked:
					begin =                  ends.get((key, value < 0), 0)
					end =                    begin + value
					ends[(key, value < 0)] = end
				else:
					begin = 0
					end =   value

				self._CheckRange(end)
				begin = valueAxis.Position(base if begin == 0 else begin)
				bars.append(self._CreateBar(series, key, value, left, room, begin, valueAxis.Position(end)))

		return bars

	def _CreateBar(
		self,
		series: BarSeries,
		key:    Hashable,
		value:  float,
		left:   float,
		room:   float,
		begin:  float,
		end:    float
	) -> Group2D[float]:
		"""
		Draw a bar.

		:param series: The series.
		:param key:    ID of the category.
		:param value:  The value.
		:param left:   Coordinate on the category axis, at which the room of the bar begins.
		:param room:   Width of the room.
		:param begin:  Coordinate on the value axis, at which the bar begins.
		:param end:    Coordinate on the value axis, at which the bar ends.
		:returns:      A new group with a tooltip.
		"""
		shapes: list[Element2D[float]] = []
		# a rectangle without a height isn't allowed
		if abs(end - begin) > 1e-3:
			margin = 0.0
			if self._arrangement is BarArrangement.SideBySide and len(self._series) > 1:
				margin = min(self._BAR_GAP, room / 4) / 2

			right = left + room - margin
			shapes.append(Rectangle(
				self._At(left + margin, begin), self._At(right, begin), self._At(right, end), self._At(left + margin, end),
				fill=series._fill
			))

		return Group2D(children=shapes, tooltip=self._CreateTooltip(series, key, value))


# the series and the plots refer to each other, so the type of the parent is set below both classes
BarSeries._PARENT_TYPE = BarPlot
