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

A plot belongs to a :class:`~pyTooling.Cartesian2D.Components.Diagram.DiagramBox`, which draws it. It converts the
values of its series into shapes by two axes of the diagram.

.. code-block:: Python

   names =    (Category("Linux", categoryID="lin"), Category("macOS", categoryID="mac"))
   platform = CategoryAxis(60, names, side=AxisSide.Bottom)
   memory =   NumberAxis(0, 1000, 120, title="memory", unit="MiB")
   box =      DiagramBox((platform, memory))

   plot = BarPlot(platform, memory, valueFormat=str, parent=box)
   BarSeries("v1.0", {"lin": 812, "mac": 977}, Fill(RGBAColor(0, 114, 178)), parent=plot)

.. hint::

   See :ref:`high-level help <STRUCT/Cartesian2D/Components/Plot>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Cartesian2D.Components.Diagram`
      |rarr| The diagram with its axes.
"""
from __future__                               import annotations

from enum                                     import Enum
from math                                     import isfinite
from typing                                   import Callable, ClassVar, Generic, Hashable, Iterable, Mapping, \
                                                     Optional as Nullable, TypeVar

from pyTooling.Decorators                     import InheritDocString, export, readonly
from pyTooling.Exceptions                     import DuplicateElementError
from pyTooling.MetaClasses                    import ExtendedType, abstractclass
from pyTooling.Common                         import getFullyQualifiedName
from pyTooling.Warning                        import Warning, WarningCollector
from pyTooling.Cartesian2D                    import AlreadyOwnedError, Cartesian2DError, Element2D
from pyTooling.Cartesian2D.Groups             import Group2D
from pyTooling.Cartesian2D.Drawing            import CurrentColor, Fill, PatternFill, RGBAColor, Rectangle, Text, \
                                                     TextAlignment, VerticalAnchor
from pyTooling.Cartesian2D.Components.Diagram import Axis, CategoryAxis, DiagramBox, OutOfRangeError, PlotElement, \
                                                     RangeAxis
from pyTooling.Cartesian2D.Components.Style   import DiagramStyle


__all__ = ["ValueFormat", "SeriesType"]

ValueFormat = Callable[[float], str]
"""A function, which formats a value as the text drawn beside it, like :class:`str`."""

SeriesType = TypeVar("SeriesType", bound="Series")
"""Type variable for the series of a plot."""

_Fill = Fill
"""
Alias of :class:`~pyTooling.Cartesian2D.Drawing.Fill` for annotations in a class with a property named ``Fill``, which
the class body binds.
"""


@export
class DuplicateBarError(Cartesian2DError, DuplicateElementError):
	"""The exception is raised when a series gets a bar for a category, for which it has a value already."""


@export
class TruncatedBarsWarning(Warning):
	"""
	Warning emitted when the bars of a plot can't begin at zero, as it's outside of the axis.

	Then the lengths of the bars don't have the ratio of their values.

	.. attention::

	   It's a non-critical warning: without a :class:`~pyTooling.Warning.WarningCollector` up the call-hierarchy, it's
	   dropped silently.
	"""


@export
class ValueOmittedWarning(Warning):
	"""
	Warning emitted when the text of a value isn't drawn, because there is no room for it.

	.. attention::

	   It's a non-critical warning: without a :class:`~pyTooling.Warning.WarningCollector` up the call-hierarchy, it's
	   dropped silently. The value is still in the tooltip of its shape in an SVG image.
	"""

	_series: _Series  #: The series, the value belongs to.
	_text:   str      #: The text, which isn't drawn.

	def __init__(self, message: str, /, *, series: _Series, text: str) -> None:
		"""
		Initializes the warning with the series and the text.

		:param message: The warning's message.
		:param series:  The series, the value belongs to.
		:param text:    The text, which isn't drawn.
		"""
		super().__init__(message)
		self._series = series
		self._text =   text

	@readonly
	def Series(self) -> _Series:
		"""
		Read-only property to access the series, the value belongs to (:attr:`_series`).

		:returns: The series.
		"""
		return self._series

	@readonly
	def Text(self) -> str:
		"""
		Read-only property to access the text, which isn't drawn (:attr:`_text`).

		:returns: The text.
		"""
		return self._text


@export
class BarArrangement(Enum):
	"""The arrangement of the bars of several series in a category."""

	SideBySide = 0  #: The bars are beside each other, and each begins at zero.
	Stacked =    1  #: A bar begins at the end of the one before. Positive and negative values are stacked separately.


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


_Series = Series
"""Alias of :class:`Series` for annotations in a class with a property named ``Series``, which the class body binds."""


@export
@abstractclass
class Plot(PlotElement, Generic[SeriesType]):
	"""
	Abstract base-class of a plot: several series, whose values are drawn by an axis of keys and an axis of values.

	A key is what the method ``Position`` of its axis takes: the ID of a category, or a number.

	A value can be written beside its shape. Parameter ``valueFormat`` is the function, which formats it, e.g.
	``valueFormat=str``. If it returns an empty text, the value isn't written.
	"""

	_AXES:        ClassVar[tuple[tuple[str, type[Axis]], ...]] = (
		("keyAxis",   Axis),
		("valueAxis", RangeAxis)
	)                                     #: Parameter name and type of both axes.
	_SERIES_TYPE: ClassVar[type[Series]]  #: Type of the series of this plot.
	_TEXT_GAP:    ClassVar[float] = 2.0   #: Distance of a value from its shape.

	_series:      list[SeriesType]       #: Series of the plot, from back to front.
	_valueFormat: Nullable[ValueFormat]  #: Function formatting a value, or ``None``, if values aren't written.

	def __init__(
		self,
		keyAxis:     Axis,
		valueAxis:   RangeAxis,
		series:      Nullable[Iterable[SeriesType]] = None,
		*,
		valueFormat: Nullable[ValueFormat] = None,
		parent:      Nullable[DiagramBox] = None
	) -> None:
		"""
		Initializes a plot from its axes and series; the derived class registers itself in its parent.

		:param keyAxis:            Axis of the keys.
		:param valueAxis:          Axis of the values, perpendicular to the other one.
		:param series:             Optional, series of the plot. Default: ``None``, no series.
		:param valueFormat:        Optional, function formatting a value, which is written beside its shape. Default:
		                           ``None``, values aren't written.
		:param parent:             Optional, the diagram this plot is added to. Default: ``None``, no parent.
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
		:raises TypeError:         If parameter 'valueFormat' is not callable.
		:raises TypeError:         If parameter 'parent' is not of type
		                           :class:`~pyTooling.Cartesian2D.Components.Diagram.DiagramBox`.
		"""
		super().__init__(keyAxis, valueAxis, parent=parent)

		if series is not None and not isinstance(series, Iterable):
			ex = TypeError("Parameter 'series' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(series)}'.")
			raise ex

		if valueFormat is not None and not callable(valueFormat):
			ex = TypeError("Parameter 'valueFormat' is not callable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(valueFormat)}'.")
			raise ex

		self._series =      []
		self._valueFormat = valueFormat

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
		text = str(value) if self._valueFormat is None else self._valueFormat(value)
		return f"{series._name}\n{name}: {text}"


@export
class BarSeries(Series):
	"""
	The bars of a :class:`BarPlot` in one color: a value per category.

	A single bar can have another color. Then it's added as an object of class :class:`Bar`.
	"""

	_fill: _Fill                #: Color of the bars.
	_bars: dict[Hashable, Bar]  #: Bars, which were added as objects, by the ID of their category.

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
		self._bars = {}

		if parent is not None:
			parent._AddSeries(self)

	@readonly
	def Fill(self) -> _Fill:
		"""
		Read-only property to access the color of the bars (:attr:`_fill`).

		:returns: The color.
		"""
		return self._fill

	@readonly
	def Bars(self) -> tuple[Bar, ...]:
		"""
		Read-only property to return the bars, which were added as objects (:attr:`_bars`).

		:returns: A tuple containing the bars, in the order they were added. The values of the bars are in :attr:`Values`,
		          too.
		"""
		return tuple(self._bars.values())

	def _AddBar(self, bar: Bar) -> None:
		"""
		Add a bar and its value.

		:param bar:                The bar, which has no parent.
		:raises DuplicateBarError: If the series has a value for this category already.
		"""
		if bar._categoryID in self._values:
			ex = DuplicateBarError("Series has a value for this category already.")
			ex.add_note(f"Got series '{self._name}' and category with ID '{bar._categoryID}'.")
			raise ex

		self._values[bar._categoryID] = bar._value
		self._bars[bar._categoryID] =   bar
		bar._parent =                   self

	def _FillOf(self, categoryID: Hashable) -> _Fill:
		"""
		Return the color of the bar in a category.

		:param categoryID: ID of the category.
		:returns:          The color of the bar, if it has one of its own, else the one of the series.
		"""
		bar = self._bars.get(categoryID, None)
		return self._fill if bar is None or bar._fill is None else bar._fill


@export
class Bar(metaclass=ExtendedType, slots=True):
	"""
	A single bar of a :class:`BarSeries`, which can have a color of its own.

	So a value can be highlighted.

	A bar belongs to one series, its :attr:`Parent`. It's added to the series by creating it with parameter ``parent``.
	"""

	_categoryID: Hashable             #: ID of the category.
	_value:      float                #: Value of the bar.
	_fill:       Nullable[_Fill]      #: Color of the bar, or ``None`` for the color of the series.
	_parent:     Nullable[BarSeries]  #: The series this bar belongs to, or ``None``.

	def __init__(
		self,
		categoryID: Hashable,
		value:      float,
		*,
		fill:       Nullable[_Fill] = None,
		parent:     Nullable[BarSeries] = None
	) -> None:
		"""
		Initializes a bar.

		:param categoryID:         ID of the category.
		:param value:              Value of the bar.
		:param fill:               Optional, color of the bar. Default: ``None``, the color of the series.
		:param parent:             Optional, the series this bar is added to. Default: ``None``, no parent.
		:raises ValueError:        If parameter 'categoryID' is None.
		:raises TypeError:         If parameter 'categoryID' is not hashable.
		:raises ValueError:        If parameter 'value' is None.
		:raises TypeError:         If parameter 'value' is not of type :class:`float` or :class:`int`.
		:raises ValueError:        If parameter 'value' isn't finite.
		:raises TypeError:         If parameter 'fill' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Fill`.
		:raises TypeError:         If parameter 'parent' is not of type :class:`BarSeries`.
		:raises DuplicateBarError: If parameter 'parent' has a value for this category already.
		"""
		if categoryID is None:
			raise ValueError("Parameter 'categoryID' is None.")
		elif not isinstance(categoryID, Hashable):
			ex = TypeError("Parameter 'categoryID' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(categoryID)}'.")
			raise ex

		if value is None:
			raise ValueError("Parameter 'value' is None.")
		elif not isinstance(value, (int, float)):
			ex = TypeError("Parameter 'value' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(value)}'.")
			raise ex
		elif not isfinite(value):
			ex = ValueError("Parameter 'value' isn't finite.")
			ex.add_note(f"Got value '{value}'.")
			raise ex

		if fill is not None and not isinstance(fill, Fill):
			ex = TypeError("Parameter 'fill' is not of type 'Fill'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fill)}'.")
			raise ex

		if parent is not None and not isinstance(parent, BarSeries):
			ex = TypeError("Parameter 'parent' is not of type 'BarSeries'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
			raise ex

		self._categoryID = categoryID
		self._value =      value
		self._fill =       fill
		self._parent =     None

		if parent is not None:
			parent._AddBar(self)

	@readonly
	def CategoryID(self) -> Hashable:
		"""
		Read-only property to access the ID of the category (:attr:`_categoryID`).

		:returns: The ID.
		"""
		return self._categoryID

	@readonly
	def Value(self) -> float:
		"""
		Read-only property to access the value (:attr:`_value`).

		:returns: The value.
		"""
		return self._value

	@readonly
	def Fill(self) -> Nullable[_Fill]:
		"""
		Read-only property to access the color of the bar (:attr:`_fill`).

		:returns: The color, or ``None``, if the bar has the color of the series.
		"""
		return self._fill

	@readonly
	def Parent(self) -> Nullable[BarSeries]:
		"""
		Read-only property to access the series this bar belongs to (:attr:`_parent`).

		:returns: The series, or ``None``, if the bar has no parent.
		"""
		return self._parent


@export
class BarPlot(Plot[BarSeries]):
	"""
	Bars in the categories of an axis. They are vertical, if the category axis is horizontal, and horizontal else.

	A bar begins at zero, and ends at its value, so bars of negative values grow to the other side. The bars of several
	series are beside each other, or stacked (:class:`BarArrangement`).

	A value is written at the outer end of its bar. If it doesn't fit into the plot area there, it's written within the
	bar, or on the other side of zero. If one value is wider than a vertical bar, all values are turned, and read from
	bottom to top. The value of a stacked bar is written in its middle. A value without room isn't written, and a
	:class:`ValueOmittedWarning` reports it.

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
		barWidth:    float = 0.7,
		valueFormat: Nullable[ValueFormat] = None,
		parent:      Nullable[DiagramBox] = None
	) -> None:
		"""
		Initializes a plot of bars from its axes and series.

		:param keyAxis:                Axis of the categories.
		:param valueAxis:              Axis of the values, perpendicular to the other one.
		:param series:                 Optional, series of the plot. Default: ``None``, no series.
		:param arrangement:            Optional, arrangement of the bars of several series. Default:
		                               ``BarArrangement.SideBySide``.
		:param barWidth:               Optional, width of all bars of a category, relative to the size of the category.
		                               Default: ``0.7``.
		:param valueFormat:            Optional, function formatting a value, which is written at its bar. Default:
		                               ``None``, values aren't written.
		:param parent:                 Optional, the diagram this plot is added to. Default: ``None``, no parent.
		:raises ValueError:            If parameter 'keyAxis' is None.
		:raises TypeError:             If parameter 'keyAxis' is not of type
		                               :class:`~pyTooling.Cartesian2D.Components.Diagram.CategoryAxis`.
		:raises ValueError:            If parameter 'valueAxis' is None.
		:raises TypeError:             If parameter 'valueAxis' is not of type
		                               :class:`~pyTooling.Cartesian2D.Components.Diagram.RangeAxis`.
		:raises ValueError:            If parameter 'valueAxis' has the same direction as parameter 'keyAxis'.
		:raises TypeError:             If parameter 'series' is not iterable.
		:raises ValueError:            If an element of parameter 'series' is None.
		:raises TypeError:             If an element of parameter 'series' is not of type :class:`BarSeries`.
		:raises AlreadyOwnedError:     If an element of parameter 'series' belongs to a plot already.
		:raises ValueError:            If parameter 'arrangement' is None.
		:raises TypeError:             If parameter 'arrangement' is not of type :class:`BarArrangement`.
		:raises ValueError:            If parameter 'barWidth' is None.
		:raises TypeError:             If parameter 'barWidth' is not of type :class:`float` or :class:`int`.
		:raises ValueError:            If parameter 'barWidth' isn't greater than 0 and at most 1.
		:raises TypeError:             If parameter 'valueFormat' is not callable.
		:raises TypeError:             If parameter 'parent' is not of type
		                               :class:`~pyTooling.Cartesian2D.Components.Diagram.DiagramBox`.
		:raises NotInSameDiagramError: If an axis isn't an axis of parameter 'parent'.
		"""
		super().__init__(keyAxis, valueAxis, series, valueFormat=valueFormat, parent=parent)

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

		if parent is not None:
			parent._AddPlot(self)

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

	@InheritDocString(PlotElement)
	def _CreateElements(self, style: DiagramStyle) -> list[Element2D[float]]:
		if len(self._series) == 0:
			return []

		valueAxis = self._crossedAxis
		base =      min(max(0, valueAxis._begin), valueAxis._end)
		if base != 0:
			WarningCollector.Raise(
				TruncatedBarsWarning("Bars don't begin at zero, which is outside of the axis."),
				notes=(f"Got an axis from {valueAxis._begin} to {valueAxis._end}.", f"The bars begin at {base}.")
			)

		isStacked = self._arrangement is BarArrangement.Stacked
		room =      self._barWidth * self._axis._categorySize
		first =     -room / 2
		if not isStacked:
			room /= len(self._series)

		isTurned = self._axis.IsHorizontal and self._WidestValue(style) > room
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

				if not self._IsInRange(valueAxis, end):
					ex = OutOfRangeError(f"Value {end} is outside of the axis from {valueAxis._begin} to {valueAxis._end}.")
					ex.add_note(f"Got series '{series._name}' and category with ID '{key}'.")
					raise ex

				begin = valueAxis.Position(base if begin == 0 else begin)
				bars.append(
					self._CreateBar(style, series, key, value, left, room, begin, valueAxis.Position(end), isTurned)
				)

		return bars

	def _WidestValue(self, style: DiagramStyle) -> float:
		"""
		Compute the width of the widest value.

		:param style: The style of the diagram.
		:returns:     The width, or ``0``, if values aren't written.
		"""
		if self._valueFormat is None:
			return 0

		return max((
			Axis._TextWidth(self._valueFormat(value), style._smallFont)
			for series in self._series for value in series._values.values() if value is not None
		), default=0)

	def _CreateBar(
		self,
		style:    DiagramStyle,
		series:   BarSeries,
		key:      Hashable,
		value:    float,
		left:     float,
		room:     float,
		begin:    float,
		end:      float,
		isTurned: bool
	) -> Group2D[float]:
		"""
		Draw a bar with its value.

		:param style:    The style of the diagram.
		:param series:   The series.
		:param key:      ID of the category.
		:param value:    The value.
		:param left:     Coordinate on the category axis, at which the room of the bar begins.
		:param room:     Width of the room.
		:param begin:    Coordinate on the value axis, at which the bar begins.
		:param end:      Coordinate on the value axis, at which the bar ends.
		:param isTurned: ``True``, if the value is read from bottom to top.
		:returns:        A new group with a tooltip.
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
				fill=series._FillOf(key)
			))

		if self._valueFormat is not None and (content := self._valueFormat(value)) != "":
			middle = left + room / 2
			text =   self._CreateValue(style, content, series._FillOf(key), value, middle, room, begin, end, isTurned)
			if text is not None:
				shapes.append(text)
			else:
				message = f"No room for the value '{content}' of series '{series._name}'."
				WarningCollector.Raise(
					ValueOmittedWarning(message, series=series, text=content), notes=f"Got category with ID '{key}'."
				)

		return Group2D(children=shapes, tooltip=self._CreateTooltip(series, key, value))

	def _CreateValue(
		self,
		style:    DiagramStyle,
		content:  str,
		barFill:  _Fill,
		value:    float,
		middle:   float,
		room:     float,
		begin:    float,
		end:      float,
		isTurned: bool
	) -> Nullable[Text[float]]:
		"""
		Write a value at its bar.

		:param style:    The style of the diagram.
		:param content:  The formatted value.
		:param barFill:  Color of the bar.
		:param value:    The value.
		:param middle:   Coordinate of the bar's middle on the category axis.
		:param room:     Width of the bar's room.
		:param begin:    Coordinate on the value axis, at which the bar begins.
		:param end:      Coordinate on the value axis, at which the bar ends.
		:param isTurned: ``True``, if the value is read from bottom to top.
		:returns:        A new text, or ``None``, if there is no room.
		"""
		font =   style._smallFont
		width =  Axis._TextWidth(content, font)
		isHigh = self._axis.IsHorizontal and not isTurned
		size =   font._size if isHigh else width
		if (width if isHigh else font._size) > room:
			return None

		gap =       self._TEXT_GAP
		isUpwards = self._axis.IsHorizontal
		direction = -1 if (value >= 0) == isUpwards else 1
		if self._arrangement is BarArrangement.Stacked:
			if abs(end - begin) < size + gap:
				return None

			edge =      (begin + end - size) / 2
			direction = 1
			fill =      self._ContrastFill(barFill, style)
		else:
			edge = end + direction * gap
			fill = style._textFill
			if not self._IsInside(edge + direction * size):
				if abs(end - begin) >= size + 2 * gap:
					edge = end - direction * gap
					fill = self._ContrastFill(barFill, style)
				elif self._IsInside(begin - direction * (gap + size)):
					edge = begin - direction * gap
				else:
					return None

				direction = -direction

		if isHigh:
			alignment = TextAlignment.Center
			anchor =    VerticalAnchor.Bottom if direction < 0 else VerticalAnchor.Top
		else:
			alignment = TextAlignment.Left if (direction > 0) != isTurned else TextAlignment.Right
			anchor =    VerticalAnchor.Middle

		return Text(
			self._At(middle, edge), content, font=font, fill=fill, alignment=alignment, anchor=anchor,
			rotation=-90 if isTurned else 0
		)

	def _IsInside(self, position: float) -> bool:
		"""
		Check if a coordinate is on the value axis.

		:param position: The coordinate.
		:returns:        ``True``, if it's in the plot area.
		"""
		return -1e-6 <= position <= self._crossedAxis._length + 1e-6

	@staticmethod
	def _ContrastFill(fill: Fill, style: DiagramStyle) -> Fill:
		"""
		Choose the color of a text on a bar: black or white, whichever has the higher contrast.

		:param fill:  Color of the bar.
		:param style: Style of the diagram.
		:returns:     The color. On a translucent bar, on a pattern without a background, and on a bar in the color of the
		              page's text, it's the one of the style.
		"""
		color = fill._background if isinstance(fill, PatternFill) else fill._color
		if color is None or isinstance(color, CurrentColor) or (color := color.ToRGBA())._alpha < 0.5:
			return style._textFill

		red, green, blue = (
			level / 12.92 if level <= 0.03928 else ((level + 0.055) / 1.055) ** 2.4
			for level in (color._red / 255, color._green / 255, color._blue / 255)
		)
		# the relative luminance of WCAG 2: black and white have the same contrast at 0.179
		isBright = 0.2126 * red + 0.7152 * green + 0.0722 * blue > 0.179
		return Fill(RGBAColor(0, 0, 0)) if isBright else Fill(RGBAColor(255, 255, 255))


# the series and the plots refer to each other, so the type of the parent is set below both classes
BarSeries._PARENT_TYPE = BarPlot
