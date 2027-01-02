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
Annotations in the plot area of a diagram: a line marking a value, and a line measuring the distance of two values.

An annotation is a :class:`~pyTooling.Cartesian2D.Components.Diagram.PlotElement`, so the diagram draws it like a plot.

.. code-block:: Python

   MarkerLine(memory, platform, 1500, "limit", parent=box)
   MeasurementLine(memory, platform, 812, 1540, "Linux", "+728 MiB", parent=box)

.. hint::

   See :ref:`high-level help <STRUCT/Cartesian2D/Components/Annotation>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Cartesian2D.Components.Plot`
      |rarr| The data in the plot area of a diagram.
"""
from __future__                               import annotations

from typing                                   import ClassVar, Hashable, Optional as Nullable

from pyTooling.Decorators                     import InheritDocString, export, readonly
from pyTooling.MetaClasses                    import abstractclass
from pyTooling.Common                         import getFullyQualifiedName
from pyTooling.Cartesian2D                    import Element2D, Point2D
from pyTooling.Cartesian2D.Drawing            import ArrowMarker, CurrentColor, LineSegment2D, LineStyle, Marker, \
                                                     Stroke, Text, TextAlignment, VerticalAnchor
from pyTooling.Cartesian2D.Components.Diagram import Axis, DiagramBox, OutOfRangeError, PlotElement, RangeAxis
from pyTooling.Cartesian2D.Components.Style   import DiagramStyle


_Marker = Marker
"""
Alias of :class:`~pyTooling.Cartesian2D.Drawing.Marker` for annotations in a class with a property named ``Marker``,
which the class body binds.
"""

_Stroke = Stroke
"""Alias of :class:`~pyTooling.Cartesian2D.Drawing.Stroke` for the same reason."""

_Text = Text
"""Alias of :class:`~pyTooling.Cartesian2D.Drawing.Text` for the same reason."""

_Axis = Axis
"""Alias of :class:`~pyTooling.Cartesian2D.Components.Diagram.Axis` for the same reason."""


@export
@abstractclass
class Annotation(PlotElement):
	"""
	Abstract base-class of a line with a text, which explains the data in the plot area of a diagram.

	The axis of an annotation says what its values are, and the crossed axis is perpendicular to it. Both can be any axis,
	so an annotation can have either direction.
	"""

	_AXES:     ClassVar[tuple[tuple[str, type[_Axis]], ...]] = (
		("axis",        Axis),
		("crossedAxis", Axis)
	)                                 #: Parameter name and type of both axes.
	_TEXT_GAP: ClassVar[float] = 2.0  #: Distance of the text from the line.

	_text:   Nullable[str]  #: Text beside the line, or ``None``.
	_stroke: _Stroke        #: Style of the line.

	def __init__(
		self,
		axis:        _Axis,
		crossedAxis: _Axis,
		text:        Nullable[str],
		stroke:      _Stroke,
		*,
		parent:      Nullable[DiagramBox] = None
	) -> None:
		"""
		Initializes the axes, the text and the line; the derived class registers itself in its parent.

		:param axis:        Axis of the values.
		:param crossedAxis: The other axis, which is perpendicular to it.
		:param text:        Text beside the line, or ``None`` for no text.
		:param stroke:      Style of the line.
		:param parent:      Optional, the diagram this line is added to. Default: ``None``, no parent.
		:raises ValueError: If parameter 'axis' is None.
		:raises TypeError:  If parameter 'axis' is not of type :class:`~pyTooling.Cartesian2D.Components.Diagram.Axis`.
		:raises ValueError: If parameter 'crossedAxis' is None.
		:raises TypeError:  If parameter 'crossedAxis' is not of type
		                    :class:`~pyTooling.Cartesian2D.Components.Diagram.Axis`.
		:raises ValueError: If parameter 'crossedAxis' has the same direction as parameter 'axis'.
		:raises TypeError:  If parameter 'text' is not of type :class:`str`.
		:raises ValueError: If parameter 'text' is empty.
		:raises ValueError: If parameter 'stroke' is None.
		:raises TypeError:  If parameter 'stroke' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Stroke`.
		:raises TypeError:  If parameter 'parent' is not of type
		                    :class:`~pyTooling.Cartesian2D.Components.Diagram.DiagramBox`.
		"""
		super().__init__(axis, crossedAxis, parent=parent)

		if text is not None:
			if not isinstance(text, str):
				ex = TypeError("Parameter 'text' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(text)}'.")
				raise ex
			elif text == "":
				raise ValueError("Parameter 'text' is empty.")

		if stroke is None:
			raise ValueError("Parameter 'stroke' is None.")
		elif not isinstance(stroke, Stroke):
			ex = TypeError("Parameter 'stroke' is not of type 'Stroke'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(stroke)}'.")
			raise ex

		self._text =   text
		self._stroke = stroke

	@readonly
	def Axis(self) -> _Axis:
		"""
		Read-only property to access the axis of the values (:attr:`_axis`).

		:returns: The axis.
		"""
		return self._axis

	@readonly
	def CrossedAxis(self) -> _Axis:
		"""
		Read-only property to access the other axis, which is perpendicular to the axis of the values
		(:attr:`_crossedAxis`).

		:returns: The axis.
		"""
		return self._crossedAxis

	@readonly
	def Text(self) -> Nullable[str]:
		"""
		Read-only property to access the text beside the line (:attr:`_text`).

		:returns: The text, or ``None``, if there is none.
		"""
		return self._text

	@readonly
	def Stroke(self) -> _Stroke:
		"""
		Read-only property to access the style of the line (:attr:`_stroke`).

		:returns: The style.
		"""
		return self._stroke

	def _Width(self) -> float:
		"""
		Return the width of the plot area.

		:returns: The length of the horizontal axis.
		"""
		return self._axis.Length if self._axis.IsHorizontal else self._crossedAxis.Length

	def _CreateText(
		self,
		style:     DiagramStyle,
		x:         float,
		y:         float,
		alignment: TextAlignment,
		anchor:    VerticalAnchor,
		rotation:  float = 0
	) -> _Text[float]:
		"""
		Create the text in the style of the tick labels.

		:param style:     The style of the diagram.
		:param x:         Horizontal position.
		:param y:         Vertical position.
		:param alignment: Horizontal alignment at the position.
		:param anchor:    Vertical point of the text at the position.
		:param rotation:  Optional, angle of the text in degrees. Default: ``0``.
		:returns:         A new text.
		"""
		return Text(
			Point2D(x, y), self._text, font=style._smallFont, fill=style._textFill, alignment=alignment, anchor=anchor,
			rotation=rotation
		)


@export
class MarkerLine(Annotation):
	"""
	A line across the plot area at a value of an axis, like a limit or a date, with an optional text.

	The line is vertical, if the axis is horizontal, and horizontal else. The text is beside the upper end of a vertical
	line, or above the right end of a horizontal one. If there is no room, it's on the other side of the line.
	"""

	_CSS_CLASS: ClassVar[str] = "pytooling-diagram-marker"  #: CSS class of the drawn group in an SVG image.

	_value: Hashable  #: Value on the axis, or ID of a category.

	def __init__(
		self,
		axis:        _Axis,
		crossedAxis: _Axis,
		value:       Hashable,
		text:        Nullable[str] = None,
		*,
		stroke:      _Stroke = Stroke(1, CurrentColor(), LineStyle.Dashed),
		parent:      Nullable[DiagramBox] = None
	) -> None:
		"""
		Initializes a line from its value.

		:param axis:                   Axis of the value.
		:param crossedAxis:            The other axis, which is as long as the line.
		:param value:                  Number on the axis, or ID of a category.
		:param text:                   Optional, text beside the line. Default: ``None``, no text.
		:param stroke:                 Optional, style of the line. Default: ``Stroke(1, CurrentColor(),
		                               LineStyle.Dashed)``.
		:param parent:                 Optional, the diagram this line is added to. Default: ``None``, no parent.
		:raises ValueError:            If parameter 'axis' is None.
		:raises TypeError:             If parameter 'axis' is not of type
		                               :class:`~pyTooling.Cartesian2D.Components.Diagram.Axis`.
		:raises ValueError:            If parameter 'crossedAxis' is None.
		:raises TypeError:             If parameter 'crossedAxis' is not of type
		                               :class:`~pyTooling.Cartesian2D.Components.Diagram.Axis`.
		:raises ValueError:            If parameter 'crossedAxis' has the same direction as parameter 'axis'.
		:raises ValueError:            If parameter 'value' is None.
		:raises TypeError:             If parameter 'text' is not of type :class:`str`.
		:raises ValueError:            If parameter 'text' is empty.
		:raises ValueError:            If parameter 'stroke' is None.
		:raises TypeError:             If parameter 'stroke' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Stroke`.
		:raises TypeError:             If parameter 'parent' is not of type
		                               :class:`~pyTooling.Cartesian2D.Components.Diagram.DiagramBox`.
		:raises NotInSameDiagramError: If an axis isn't an axis of parameter 'parent'.
		"""
		super().__init__(axis, crossedAxis, text, stroke, parent=parent)

		if value is None:
			raise ValueError("Parameter 'value' is None.")

		self._value = value

		if parent is not None:
			parent._AddPlot(self)

	@readonly
	def Value(self) -> Hashable:
		"""
		Read-only property to access the marked value (:attr:`_value`).

		:returns: The number, or the ID of a category.
		"""
		return self._value

	@InheritDocString(PlotElement)
	def _CreateElements(self, style: DiagramStyle) -> list[Element2D[float]]:
		axis = self._axis
		if isinstance(axis, RangeAxis) and not self._IsInRange(axis, self._value):
			ex = OutOfRangeError(f"Value {self._value} is outside of the axis from {axis._begin} to {axis._end}.")
			ex.add_note(f"Got marker line with text '{self._text}'.")
			raise ex

		along = axis.Position(self._value)

		elements: list[Element2D[float]] = [
			LineSegment2D(self._At(along, 0), self._At(along, self._crossedAxis.Length), stroke=self._stroke)
		]
		if self._text is None:
			return elements

		gap =  self._TEXT_GAP
		font = style._smallFont
		if self._axis.IsHorizontal:
			if along + gap + Axis._TextWidth(self._text, font) <= self._Width():
				elements.append(self._CreateText(style, along + gap, gap, TextAlignment.Left, VerticalAnchor.Top))
			else:
				elements.append(self._CreateText(style, along - gap, gap, TextAlignment.Right, VerticalAnchor.Top))
		else:
			right = self._Width() - gap
			if along >= gap + font._size:
				elements.append(self._CreateText(style, right, along - gap, TextAlignment.Right, VerticalAnchor.Bottom))
			else:
				elements.append(self._CreateText(style, right, along + gap, TextAlignment.Right, VerticalAnchor.Top))

		return elements


@export
class MeasurementLine(Annotation):
	"""
	A line between two values of an axis, which shows their distance, like a dimension line in a technical drawing.

	It has a marker and a short crossbar at both ends, and a text in its middle: above a horizontal line, and on the left
	of a vertical one, read from bottom to top. Like in a technical drawing, the markers of a short line are outside and
	point to its ends. A text, which is longer than the line, is written beside it.
	"""

	_CSS_CLASS: ClassVar[str] =   "pytooling-diagram-measurement"  #: CSS class of the drawn group in an SVG image.
	_CROSSBAR:  ClassVar[float] = 4.0                              #: Length of a crossbar on each side of the line.

	_begin:    Hashable  #: First value on the axis, or ID of a category.
	_end:      Hashable  #: Second value on the axis, or ID of a category.
	_position: Hashable  #: Value on the crossed axis, or ID of a category, at which the line is drawn.
	_marker:   _Marker   #: Marker at both ends.

	def __init__(
		self,
		axis:        _Axis,
		crossedAxis: _Axis,
		begin:       Hashable,
		end:         Hashable,
		position:    Hashable,
		text:        str,
		*,
		marker:      _Marker = ArrowMarker(6, 4),
		stroke:      _Stroke = Stroke(0.75, CurrentColor()),
		parent:      Nullable[DiagramBox] = None
	) -> None:
		"""
		Initializes a line from the two values.

		:param axis:                   Axis of both values.
		:param crossedAxis:            The other axis, which places the line.
		:param begin:                  First value: a number on the axis, or the ID of a category.
		:param end:                    Second value: a number on the axis, or the ID of a category.
		:param position:               Number on the crossed axis, or ID of a category, at which the line is drawn.
		:param text:                   Text beside the line, like the distance.
		:param marker:                 Optional, marker at both ends. Default: ``ArrowMarker(6, 4)``.
		:param stroke:                 Optional, style of the line. Default: ``Stroke(0.75, CurrentColor())``.
		:param parent:                 Optional, the diagram this line is added to. Default: ``None``, no parent.
		:raises ValueError:            If parameter 'axis' is None.
		:raises TypeError:             If parameter 'axis' is not of type
		                               :class:`~pyTooling.Cartesian2D.Components.Diagram.Axis`.
		:raises ValueError:            If parameter 'crossedAxis' is None.
		:raises TypeError:             If parameter 'crossedAxis' is not of type
		                               :class:`~pyTooling.Cartesian2D.Components.Diagram.Axis`.
		:raises ValueError:            If parameter 'crossedAxis' has the same direction as parameter 'axis'.
		:raises ValueError:            If parameter 'begin' is None.
		:raises ValueError:            If parameter 'end' is None.
		:raises ValueError:            If parameter 'end' equals parameter 'begin'.
		:raises ValueError:            If parameter 'position' is None.
		:raises ValueError:            If parameter 'text' is None.
		:raises TypeError:             If parameter 'text' is not of type :class:`str`.
		:raises ValueError:            If parameter 'text' is empty.
		:raises ValueError:            If parameter 'marker' is None.
		:raises TypeError:             If parameter 'marker' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Marker`.
		:raises ValueError:            If parameter 'stroke' is None.
		:raises TypeError:             If parameter 'stroke' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Stroke`.
		:raises TypeError:             If parameter 'parent' is not of type
		                               :class:`~pyTooling.Cartesian2D.Components.Diagram.DiagramBox`.
		:raises NotInSameDiagramError: If an axis isn't an axis of parameter 'parent'.
		"""
		super().__init__(axis, crossedAxis, text, stroke, parent=parent)

		for name, value in (
			("begin",    begin),
			("end",      end),
			("position", position),
			("text",     text)
		):
			if value is None:
				raise ValueError(f"Parameter '{name}' is None.")

		if begin == end:
			ex = ValueError("Parameter 'end' equals parameter 'begin'.")
			ex.add_note(f"Got value '{begin}'.")
			raise ex

		if marker is None:
			raise ValueError("Parameter 'marker' is None.")
		elif not isinstance(marker, Marker):
			ex = TypeError("Parameter 'marker' is not of type 'Marker'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(marker)}'.")
			raise ex

		self._begin =    begin
		self._end =      end
		self._position = position
		self._marker =   marker

		if parent is not None:
			parent._AddPlot(self)

	@readonly
	def Begin(self) -> Hashable:
		"""
		Read-only property to access the first value (:attr:`_begin`).

		:returns: The number, or the ID of a category.
		"""
		return self._begin

	@readonly
	def End(self) -> Hashable:
		"""
		Read-only property to access the second value (:attr:`_end`).

		:returns: The number, or the ID of a category.
		"""
		return self._end

	@readonly
	def Position(self) -> Hashable:
		"""
		Read-only property to access the value on the crossed axis, at which the line is drawn (:attr:`_position`).

		:returns: The number, or the ID of a category.
		"""
		return self._position

	@readonly
	def Marker(self) -> _Marker:
		"""
		Read-only property to access the marker at both ends (:attr:`_marker`).

		:returns: The marker.
		"""
		return self._marker

	@InheritDocString(PlotElement)
	def _CreateElements(self, style: DiagramStyle) -> list[Element2D[float]]:
		for axis, value in (
			(self._axis,        self._begin),
			(self._axis,        self._end),
			(self._crossedAxis, self._position)
		):
			if isinstance(axis, RangeAxis) and not self._IsInRange(axis, value):
				ex = OutOfRangeError(f"Value {value} is outside of the axis from {axis._begin} to {axis._end}.")
				ex.add_note(f"Got measurement line with text '{self._text}'.")
				raise ex

		first, last = sorted((self._axis.Position(self._begin), self._axis.Position(self._end)))
		across = self._crossedAxis.Position(self._position)
		marker = self._marker
		stroke = self._stroke
		upper =  across - self._CROSSBAR
		lower =  across + self._CROSSBAR
		elements: list[Element2D[float]] = [
			LineSegment2D(self._At(along, upper), self._At(along, lower), stroke=stroke) for along in (first, last)
		]

		outside = 0.0
		if last - first >= 3 * marker._length:
			elements.append(LineSegment2D(
				self._At(first, across), self._At(last, across), stroke=stroke, startMarker=marker, endMarker=marker
			))
		else:
			outside = 2 * marker._length
			elements.append(LineSegment2D(self._At(first, across), self._At(last, across), stroke=stroke))
			for begin, end in (
				(first - outside, first),
				(last + outside,  last)
			):
				elements.append(LineSegment2D(
					self._At(begin, across), self._At(end, across), stroke=stroke, endMarker=marker
				))

		elements.append(self._CreateMeasure(style, first, last, across, outside))
		return elements

	def _CreateMeasure(
		self, style: DiagramStyle, first: float, last: float, across: float, outside: float
	) -> _Text[float]:
		"""
		Write the text in the middle of the line, or beside it, if the text is longer than the line.

		:param style:   The style of the diagram.
		:param first:   Coordinate of the left or upper end.
		:param last:    Coordinate of the right or lower end.
		:param across:  Coordinate of the line on the crossed axis.
		:param outside: Length of the markers outside of both ends.
		:returns:       A new text.
		"""
		gap =    self._TEXT_GAP
		width =  Axis._TextWidth(self._text, style._smallFont)
		middle = (first + last) / 2
		isLong = width > last - first
		if self._axis.IsHorizontal:
			if not isLong:
				return self._CreateText(style, middle, across - gap, TextAlignment.Center, VerticalAnchor.Bottom)
			elif last + outside + gap + width <= self._Width():
				return self._CreateText(style, last + outside + gap, across, TextAlignment.Left, VerticalAnchor.Middle)

			return self._CreateText(style, first - outside - gap, across, TextAlignment.Right, VerticalAnchor.Middle)

		if not isLong:
			return self._CreateText(style, across - gap, middle, TextAlignment.Center, VerticalAnchor.Bottom, -90)

		gap += self._CROSSBAR
		if across + gap + width <= self._Width():
			return self._CreateText(style, across + gap, middle, TextAlignment.Left, VerticalAnchor.Middle)

		return self._CreateText(style, across - gap, middle, TextAlignment.Right, VerticalAnchor.Middle)
