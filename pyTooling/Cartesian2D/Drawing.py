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
Drawable 2D cartesian shapes, texts and their styles: colors, strokes, fills and fonts.

A drawable shape is its geometry class from :mod:`pyTooling.Cartesian2D.Shapes` with a style, and has the same name:
:class:`Rectangle` is a :class:`pyTooling.Cartesian2D.Shapes.Rectangle` with a :class:`Stroke` and a :class:`Fill`.

The style classes are values: they can't be changed after creation, compare by value and can be shared by any number
of elements.

.. seealso::

   :mod:`pyTooling.Cartesian2D.Shapes`
      |rarr| The geometry of the shapes.
   :mod:`pyTooling.Cartesian2D.Groups`
      |rarr| Groups and canvases holding drawable shapes.
"""
from __future__                   import annotations

from copy                         import deepcopy
from enum                         import Enum
from math                         import atan2, degrees, hypot, isfinite
from typing                       import Any, ClassVar, Generic, Hashable, Iterable, Mapping, \
                                         Optional as Nullable, Self, Union

from pyTooling                    import Cartesian2D
from pyTooling.Decorators         import InheritDocString, export, readonly
from pyTooling.MetaClasses        import ExtendedType, abstractclass, abstractmethod
from pyTooling.Common             import getFullyQualifiedName
from pyTooling.Exceptions         import InvalidOperationError
from pyTooling.Cartesian2D        import Coordinate, Point2D, BaseVector2D, Vector2D, Offset2D, BoundingBox2D, \
                                         Element2D, Segment2D, Shapes, AlreadyOwnedError, SweepDirection, \
                                         toSineAndCosine, Alignment2D, Line2D, Angle, Corner
from pyTooling.Cartesian2D.Groups import Group2D, Canvas2D, Container2DMixin, YAxisDirection


@export
class TextAlignment(Enum):
	"""Horizontal alignment of the lines of a text at the text's position."""

	Left =   0  #: Every line starts at the position.
	Center = 1  #: Every line is centered on the position.
	Right =  2  #: Every line ends at the position.


@export
class VerticalAnchor(Enum):
	"""Vertical point of a text, which is placed at the text's position."""

	Top =      0  #: The top of the text, the top of its first line.
	Middle =   1  #: The middle of the text, halfway between its top and bottom.
	Baseline = 2  #: The baseline of the first line.
	Bottom =   3  #: The bottom of the text, the bottom of its last line.


@export
class LineStyle(Enum):
	"""Pattern of a line or an outline."""

	Solid =  0  #: A continuous line.
	Dashed = 1  #: A line of dashes.
	Dotted = 2  #: A line of dots.


@export
class FontStyle(Enum):
	"""Posture of the letters of a font."""

	Upright = 0  #: Upright letters.
	Italic =  1  #: Letters of the font's italic design.
	Slanted = 2  #: Upright letters, slanted to the right (oblique).


@export
@abstractclass
class Color(metaclass=ExtendedType, slots=True):
	"""
	Abstract base-class of all colors.

	A color is given in a color system, like red, green and blue components (:class:`RGBAColor`). A renderer converts any
	color to red, green, blue and opacity by :meth:`ToRGBA`.

	A derived class implements :meth:`ToRGBA`.
	"""

	@abstractmethod
	def ToRGBA(self) -> RGBAColor:
		"""
		Convert the color to red, green and blue components and an opacity.

		:returns: The color as an RGBA color.
		"""


@export
class RGBAColor(Color):
	"""
	A color as red, green and blue component and an opacity (alpha).

	The components are integers from 0 to 255, the opacity is a number from ``0.0`` (transparent) to ``1.0`` (opaque).
	"""

	_red:   int    #: Red component, 0 to 255.
	_green: int    #: Green component, 0 to 255.
	_blue:  int    #: Blue component, 0 to 255.
	_alpha: float  #: Opacity, 0.0 (transparent) to 1.0 (opaque).

	def __init__(self, red: int, green: int, blue: int, alpha: float = 1.0) -> None:
		"""
		Initializes an RGBA color from its components.

		:param red:         Red component, 0 to 255.
		:param green:       Green component, 0 to 255.
		:param blue:        Blue component, 0 to 255.
		:param alpha:       Optional, opacity from ``0.0`` (transparent) to ``1.0`` (opaque). Default: ``1.0``.
		:raises ValueError: If parameter 'red' is None.
		:raises TypeError:  If parameter 'red' is not of type :class:`int`.
		:raises ValueError: If parameter 'red' is out of range 0..255.
		:raises ValueError: If parameter 'green' is None.
		:raises TypeError:  If parameter 'green' is not of type :class:`int`.
		:raises ValueError: If parameter 'green' is out of range 0..255.
		:raises ValueError: If parameter 'blue' is None.
		:raises TypeError:  If parameter 'blue' is not of type :class:`int`.
		:raises ValueError: If parameter 'blue' is out of range 0..255.
		:raises ValueError: If parameter 'alpha' is None.
		:raises TypeError:  If parameter 'alpha' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'alpha' is out of range 0.0..1.0.
		"""
		super().__init__()

		for name, component in (
			("red",   red),
			("green", green),
			("blue",  blue)
		):
			if component is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(component, int):
				ex = TypeError(f"Parameter '{name}' is not of type 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(component)}'.")
				raise ex
			elif not 0 <= component <= 255:
				ex = ValueError(f"Parameter '{name}' is out of range 0..255.")
				ex.add_note(f"Got value '{component}'.")
				raise ex

		if alpha is None:
			raise ValueError("Parameter 'alpha' is None.")
		elif not isinstance(alpha, (int, float)):
			ex = TypeError("Parameter 'alpha' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(alpha)}'.")
			raise ex
		elif not 0.0 <= alpha <= 1.0:
			ex = ValueError("Parameter 'alpha' is out of range 0.0..1.0.")
			ex.add_note(f"Got value '{alpha}'.")
			raise ex

		self._red =   red
		self._green = green
		self._blue =  blue
		self._alpha = alpha

	@classmethod
	def Parse(cls, value: str) -> Self:
		"""
		Create an RGBA color from a hexadecimal color string.

		The string is ``#rrggbb`` or ``#rrggbbaa``, with two hexadecimal digits per component, as in CSS and SVG. The
		opacity ``aa`` is scaled from 0..255 to 0.0..1.0; without it, the color is opaque.

		:param value:       The color string.
		:returns:           A new RGBA color.
		:raises ValueError: If parameter 'value' is None.
		:raises TypeError:  If parameter 'value' is not of type :class:`str`.
		:raises ValueError: If parameter 'value' is not of the form ``#rrggbb`` or ``#rrggbbaa``.
		"""
		if value is None:
			raise ValueError("Parameter 'value' is None.")
		elif not isinstance(value, str):
			ex = TypeError("Parameter 'value' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(value)}'.")
			raise ex
		elif (l := len(value)) not in (7, 9) or value[0] != "#" or not set(value[1:]).issubset("0123456789abcdefABCDEF"):
			ex = ValueError("Parameter 'value' is not of the form '#rrggbb' or '#rrggbbaa'.")
			ex.add_note(f"Got value '{value}'.")
			raise ex

		alpha = 1.0 if l == 7 else int(value[7:9], 16) / 255
		return cls(int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16), alpha)

	@readonly
	def Red(self) -> int:
		"""
		Read-only property to access the red component (:attr:`_red`).

		:returns: The red component, 0 to 255.
		"""
		return self._red

	@readonly
	def Green(self) -> int:
		"""
		Read-only property to access the green component (:attr:`_green`).

		:returns: The green component, 0 to 255.
		"""
		return self._green

	@readonly
	def Blue(self) -> int:
		"""
		Read-only property to access the blue component (:attr:`_blue`).

		:returns: The blue component, 0 to 255.
		"""
		return self._blue

	@readonly
	def Alpha(self) -> float:
		"""
		Read-only property to access the opacity (:attr:`_alpha`).

		:returns: The opacity, 0.0 (transparent) to 1.0 (opaque).
		"""
		return self._alpha

	def ToRGBA(self) -> RGBAColor:
		"""
		Convert the color to red, green and blue components and an opacity.

		:returns: The color itself.
		"""
		return self

	def ToHex(self) -> str:
		"""
		Convert the color to a hexadecimal color string.

		The opacity is written with two hexadecimal digits, so it's rounded to a multiple of 1/255.

		:returns: ``#rrggbb`` for an opaque color, else ``#rrggbbaa`` with the opacity scaled to 0..255.
		"""
		if self._alpha == 1.0:
			return f"#{self._red:02x}{self._green:02x}{self._blue:02x}"

		return f"#{self._red:02x}{self._green:02x}{self._blue:02x}{round(self._alpha * 255):02x}"

	def __eq__(self, other: Any) -> bool:
		"""
		Compare an RGBA color with another color for equality.

		A color of another class, like :class:`CurrentColor`, is another color, even if it's converted to the same red,
		green and blue components.

		:param other:      Operand to compare against.
		:returns:          ``True``, if both are RGBA colors with the same components and opacity.
		:raises TypeError: If the second operand is not of type :class:`Color`.
		"""
		if isinstance(other, RGBAColor):
			return (
				self._red == other._red and self._green == other._green and
				self._blue == other._blue and self._alpha == other._alpha
			)
		elif isinstance(other, Color):
			return False
		else:
			ex = TypeError("Second operand is not supported by == operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: Color")
			raise ex

	def __ne__(self, other: Any) -> bool:
		"""
		Compare an RGBA color with another color for inequality.

		A color of another class, like :class:`CurrentColor`, is another color, even if it's converted to the same red,
		green and blue components.

		:param other:      Operand to compare against.
		:returns:          ``True``, if the colors differ in a component or the opacity, or if the other isn't an RGBA
		                   color.
		:raises TypeError: If the second operand is not of type :class:`Color`.
		"""
		if isinstance(other, RGBAColor):
			return (
				self._red != other._red or self._green != other._green or
				self._blue != other._blue or self._alpha != other._alpha
			)
		elif isinstance(other, Color):
			return True
		else:
			ex = TypeError("Second operand is not supported by != operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: Color")
			raise ex

	def __hash__(self) -> int:
		"""
		Returns a hash of the color's components and opacity, so equal colors have the same hash.

		:returns: The hash value.
		"""
		return hash((self._red, self._green, self._blue, self._alpha))

	def __repr__(self) -> str:
		"""
		Returns the color's string representation.

		:returns: The string representation of the color.
		"""
		return f"RGBAColor({self._red}, {self._green}, {self._blue}, {self._alpha})"

	def __str__(self) -> str:
		"""
		Returns the color's string equivalent as a hexadecimal color string.

		:returns: The color as a hexadecimal color string (:meth:`ToHex`).
		"""
		return self.ToHex()


@export
class CurrentColor(Color, singleton=True):
	"""
	The foreground color of the medium a drawing is rendered to, like ``currentColor`` in CSS and SVG.

	A renderer draws it in its medium's foreground color: ``currentColor`` in SVG, the current color in TikZ. A medium
	without a foreground color of its own, like a PNG image, gets the color of :meth:`ToRGBA`. There is only one current
	color: every instantiation returns the same object.
	"""

	def ToRGBA(self) -> RGBAColor:
		"""
		Convert the color to red, green and blue components and an opacity.

		:returns: Opaque black, the foreground color of a medium without a color of its own.
		"""
		return RGBAColor(0, 0, 0)

	def __repr__(self) -> str:
		"""
		Returns the color's string representation.

		:returns: The string representation of the color.
		"""
		return "CurrentColor()"

	def __str__(self) -> str:
		"""
		Returns the color's string equivalent, the name of the color in CSS and SVG.

		:returns: ``currentColor``.
		"""
		return "currentColor"


@export
class Stroke(metaclass=ExtendedType, slots=True):
	"""The style of a line or an outline: its width, color and pattern."""

	_width:     float      #: Width of the line.
	_color:     Color      #: Color of the line.
	_lineStyle: LineStyle  #: Pattern of the line.

	def __init__(self, width: float, color: Color, lineStyle: LineStyle = LineStyle.Solid) -> None:
		"""
		Initializes a stroke from its width, color and pattern.

		:param width:       Width of the line, in the unit of the coordinates.
		:param color:       Color of the line, in any color system.
		:param lineStyle:   Optional, pattern of the line. Default: ``LineStyle.Solid``.
		:raises ValueError: If parameter 'width' is None.
		:raises TypeError:  If parameter 'width' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'width' isn't positive.
		:raises ValueError: If parameter 'color' is None.
		:raises TypeError:  If parameter 'color' is not of type :class:`Color`.
		:raises ValueError: If parameter 'lineStyle' is None.
		:raises TypeError:  If parameter 'lineStyle' is not of type :class:`LineStyle`.
		"""
		if width is None:
			raise ValueError("Parameter 'width' is None.")
		elif not isinstance(width, (int, float)):
			ex = TypeError("Parameter 'width' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(width)}'.")
			raise ex
		elif width <= 0:
			ex = ValueError("Parameter 'width' isn't positive.")
			ex.add_note(f"Got value '{width}'.")
			raise ex

		if color is None:
			raise ValueError("Parameter 'color' is None.")
		elif not isinstance(color, Color):
			ex = TypeError("Parameter 'color' is not of type 'Color'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(color)}'.")
			raise ex

		if lineStyle is None:
			raise ValueError("Parameter 'lineStyle' is None.")
		elif not isinstance(lineStyle, LineStyle):
			ex = TypeError("Parameter 'lineStyle' is not of type 'LineStyle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(lineStyle)}'.")
			raise ex

		self._width =     width
		self._color =     color
		self._lineStyle = lineStyle

	@readonly
	def Width(self) -> float:
		"""
		Read-only property to access the width of the line (:attr:`_width`).

		:returns: The width, in the unit of the coordinates.
		"""
		return self._width

	@readonly
	def Color(self) -> Color:
		"""
		Read-only property to access the color of the line (:attr:`_color`).

		:returns: The line's color.
		"""
		return self._color

	@readonly
	def LineStyle(self) -> LineStyle:
		"""
		Read-only property to access the pattern of the line (:attr:`_lineStyle`).

		:returns: The line's pattern.
		"""
		return self._lineStyle

	def __eq__(self, other: Any) -> bool:
		"""
		Compare two strokes for equality.

		:param other:      Operand to compare against.
		:returns:          ``True``, if both strokes have the same width, color and pattern.
		:raises TypeError: If the second operand is not of type :class:`Stroke`.
		"""
		if not isinstance(other, Stroke):
			ex = TypeError("Second operand is not supported by == operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: Stroke")
			raise ex

		return self._width == other._width and self._color == other._color and self._lineStyle is other._lineStyle

	def __ne__(self, other: Any) -> bool:
		"""
		Compare two strokes for inequality.

		:param other:      Operand to compare against.
		:returns:          ``True``, if the strokes differ in width, color or pattern.
		:raises TypeError: If the second operand is not of type :class:`Stroke`.
		"""
		if not isinstance(other, Stroke):
			ex = TypeError("Second operand is not supported by != operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: Stroke")
			raise ex

		return self._width != other._width or self._color != other._color or self._lineStyle is not other._lineStyle

	def __hash__(self) -> int:
		"""
		Returns a hash of the stroke's width, color and pattern, so equal strokes have the same hash.

		:returns: The hash value.
		"""
		return hash((self._width, self._color, self._lineStyle))

	def __repr__(self) -> str:
		"""
		Returns the stroke's string representation.

		:returns: The string representation of the stroke.
		"""
		return f"Stroke({self._width}, {self._color!r}, {self._lineStyle})"


@export
class Fill(metaclass=ExtendedType, slots=True):
	"""
	The style of an area: its color.

	.. seealso::

	   :class:`PatternFill`
	      |rarr| An area with a pattern of lines or dots, like :class:`HatchFill`.
	"""

	_color: Color  #: Color of the area.

	def __init__(self, color: Color) -> None:
		"""
		Initializes a fill from its color.

		:param color:       Color of the area, in any color system.
		:raises ValueError: If parameter 'color' is None.
		:raises TypeError:  If parameter 'color' is not of type :class:`Color`.
		"""
		if color is None:
			raise ValueError("Parameter 'color' is None.")
		elif not isinstance(color, Color):
			ex = TypeError("Parameter 'color' is not of type 'Color'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(color)}'.")
			raise ex

		self._color = color

	@readonly
	def Color(self) -> Color:
		"""
		Read-only property to access the color of the area (:attr:`_color`).

		:returns: The area's color.
		"""
		return self._color

	def __eq__(self, other: Any) -> bool:
		"""
		Compare two fills for equality.

		:param other:      Operand to compare against.
		:returns:          ``True``, if both fills are of the same class and have the same color.
		:raises TypeError: If the second operand is not of type :class:`Fill`.
		"""
		if not isinstance(other, Fill):
			ex = TypeError("Second operand is not supported by == operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: Fill")
			raise ex

		return self.__class__ is other.__class__ and self._color == other._color

	def __ne__(self, other: Any) -> bool:
		"""
		Compare two fills for inequality.

		:param other:      Operand to compare against.
		:returns:          ``True``, if the fills differ in class, color or pattern.
		:raises TypeError: If the second operand is not of type :class:`Fill`.
		"""
		if not isinstance(other, Fill):
			ex = TypeError("Second operand is not supported by != operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: Fill")
			raise ex

		return not self == other

	def __hash__(self) -> int:
		"""
		Returns a hash of the fill's class and color, so equal fills have the same hash.

		:returns: The hash value.
		"""
		return hash((self.__class__, self._color))

	def __repr__(self) -> str:
		"""
		Returns the fill's string representation.

		:returns: The string representation of the fill.
		"""
		return f"Fill({self._color!r})"


@export
@abstractclass
class PatternFill(Fill):
	"""
	Abstract base-class of a fill with a pattern of lines or dots on an optional background.

	The pattern is a grid of square cells. It is fixed to the origin of the drawing, not to the filled area: the lines of
	areas side by side continue, also if the areas are in different groups. Moving an area moves its border over the
	pattern, and rotating an area or its group doesn't rotate the pattern.

	:attr:`~Fill.Color` is the color of the lines or dots. Without a background, what is behind the area is seen between
	them.

	Texts can't have a pattern.
	"""

	_SYMMETRY: ClassVar[int] = 90  #: Angle in degrees, by which a turned pattern looks the same.

	_background: Nullable[Color]  #: Color between the lines or dots, or ``None`` for a transparent background.
	_distance:   float            #: Distance of two neighboring lines or dots.
	_angle:      float            #: Angle of the pattern in degrees, counterclockwise with the y-axis up.

	def __init__(
		self,
		color:      Color,
		*,
		background: Nullable[Color] = None,
		distance:   float = 4.0,
		angle:      float = 45.0
	) -> None:
		"""
		Initializes a pattern from its colors, its distance and its angle.

		:param color:       Color of the lines or dots, in any color system.
		:param background:  Optional, color between the lines or dots. Default: ``None``, transparent.
		:param distance:    Optional, distance between the centers of two neighboring lines or dots, in the unit of the
		                    coordinates. Default: ``4.0``.
		:param angle:       Optional, angle of the pattern in degrees, counterclockwise with the y-axis up. Default:
		                    ``45.0``.
		:raises ValueError: If parameter 'color' is None.
		:raises TypeError:  If parameter 'color' is not of type :class:`Color`.
		:raises TypeError:  If parameter 'background' is not of type :class:`Color`.
		:raises ValueError: If parameter 'distance' is None.
		:raises TypeError:  If parameter 'distance' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'distance' isn't positive.
		:raises ValueError: If parameter 'distance' isn't finite.
		:raises ValueError: If parameter 'angle' is None.
		:raises TypeError:  If parameter 'angle' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'angle' isn't finite.
		"""
		super().__init__(color)

		if background is not None and not isinstance(background, Color):
			ex = TypeError("Parameter 'background' is not of type 'Color'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(background)}'.")
			raise ex

		if distance is None:
			raise ValueError("Parameter 'distance' is None.")
		elif not isinstance(distance, (float, int)):
			ex = TypeError("Parameter 'distance' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(distance)}'.")
			raise ex
		elif distance <= 0:
			ex = ValueError("Parameter 'distance' isn't positive.")
			ex.add_note(f"Got value '{distance}'.")
			raise ex
		elif not isfinite(distance):
			ex = ValueError("Parameter 'distance' isn't finite.")
			ex.add_note(f"Got value '{distance}'.")
			raise ex

		if angle is None:
			raise ValueError("Parameter 'angle' is None.")
		elif not isinstance(angle, (float, int)):
			ex = TypeError("Parameter 'angle' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(angle)}'.")
			raise ex
		elif not isfinite(angle):
			ex = ValueError("Parameter 'angle' isn't finite.")
			ex.add_note(f"Got value '{angle}'.")
			raise ex

		self._background = background
		self._distance =   distance
		self._angle =      angle % self._SYMMETRY

	@readonly
	def Background(self) -> Nullable[Color]:
		"""
		Read-only property to access the color between the lines or dots (:attr:`_background`).

		:returns: The background's color, or ``None``, if the background is transparent.
		"""
		return self._background

	@readonly
	def Distance(self) -> float:
		"""
		Read-only property to access the distance between the centers of two neighboring lines or dots (:attr:`_distance`).

		:returns: The distance, in the unit of the coordinates.
		"""
		return self._distance

	@readonly
	def Angle(self) -> float:
		"""
		Read-only property to access the angle of the pattern (:attr:`_angle`).

		The angle is reduced to the smallest one, which gives the same pattern: from 0 to less than 180 degrees for parallel
		lines, and from 0 to less than 90 degrees for crossed lines and dots.

		:returns: The angle in degrees, counterclockwise with the y-axis up.
		"""
		return self._angle

	def __eq__(self, other: Any) -> bool:
		"""
		Compare two fills for equality.

		:param other:      Operand to compare against.
		:returns:          ``True``, if both fills are of the same class and have the same colors, distance and angle.
		:raises TypeError: If the second operand is not of type :class:`Fill`.
		"""
		if not super().__eq__(other) or self._distance != other._distance or self._angle != other._angle:
			return False
		elif self._background is None or other._background is None:
			return self._background is other._background

		return self._background == other._background

	def __hash__(self) -> int:
		"""
		Returns a hash of the fill's class, colors, distance and angle, so equal fills have the same hash.

		:returns: The hash value.
		"""
		return hash((self.__class__, self._color, self._background, self._distance, self._angle))


@export
class HatchFill(PatternFill):
	"""
	A hatched area: a pattern of parallel lines.

	An angle of 0 degrees gives horizontal lines, and an angle of 90 degrees vertical lines.
	"""

	_SYMMETRY: ClassVar[int] = 180  #: Angle in degrees, by which a turned pattern looks the same.

	_lineWidth: float  #: Width of the lines.

	def __init__(
		self,
		color:      Color,
		*,
		background: Nullable[Color] = None,
		distance:   float = 4.0,
		lineWidth:  float = 1.0,
		angle:      float = 45.0
	) -> None:
		"""
		Initializes a hatched fill from its colors, and the distance, width and angle of its lines.

		:param color:       Color of the lines, in any color system.
		:param background:  Optional, color between the lines. Default: ``None``, transparent.
		:param distance:    Optional, distance between the centers of two neighboring lines, in the unit of the coordinates.
		                    Default: ``4.0``.
		:param lineWidth:   Optional, width of the lines, in the unit of the coordinates. Default: ``1.0``.
		:param angle:       Optional, angle of the lines in degrees, counterclockwise with the y-axis up. Default: ``45.0``.
		:raises ValueError: If parameter 'color' is None.
		:raises TypeError:  If parameter 'color' is not of type :class:`Color`.
		:raises TypeError:  If parameter 'background' is not of type :class:`Color`.
		:raises ValueError: If parameter 'distance' is None.
		:raises TypeError:  If parameter 'distance' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'distance' isn't positive.
		:raises ValueError: If parameter 'distance' isn't finite.
		:raises ValueError: If parameter 'lineWidth' is None.
		:raises TypeError:  If parameter 'lineWidth' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'lineWidth' isn't positive.
		:raises ValueError: If parameter 'lineWidth' isn't smaller than parameter 'distance'. |br|
		                    Use :class:`Fill` for an area without gaps.
		:raises ValueError: If parameter 'angle' is None.
		:raises TypeError:  If parameter 'angle' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'angle' isn't finite.
		"""
		super().__init__(color, background=background, distance=distance, angle=angle)

		if lineWidth is None:
			raise ValueError("Parameter 'lineWidth' is None.")
		elif not isinstance(lineWidth, (float, int)):
			ex = TypeError("Parameter 'lineWidth' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(lineWidth)}'.")
			raise ex
		elif lineWidth <= 0:
			ex = ValueError("Parameter 'lineWidth' isn't positive.")
			ex.add_note(f"Got value '{lineWidth}'.")
			raise ex
		elif not lineWidth < distance:
			ex = ValueError("Parameter 'lineWidth' isn't smaller than parameter 'distance'.")
			ex.add_note(f"Got line width '{lineWidth}' and distance '{distance}'.")
			ex.add_note("Use 'Fill' for an area without gaps.")
			raise ex

		self._lineWidth = lineWidth

	@readonly
	def LineWidth(self) -> float:
		"""
		Read-only property to access the width of the lines (:attr:`_lineWidth`).

		:returns: The width, in the unit of the coordinates.
		"""
		return self._lineWidth

	def __eq__(self, other: Any) -> bool:
		"""
		Compare two fills for equality.

		:param other:      Operand to compare against.
		:returns:          ``True``, if both fills are of the same class and have the same colors, distance, line width and
		                   angle.
		:raises TypeError: If the second operand is not of type :class:`Fill`.
		"""
		return super().__eq__(other) and self._lineWidth == other._lineWidth

	def __hash__(self) -> int:
		"""
		Returns a hash of the fill's class, colors, distance, line width and angle, so equal fills have the same hash.

		:returns: The hash value.
		"""
		return hash((self.__class__, self._color, self._background, self._distance, self._lineWidth, self._angle))

	def __repr__(self) -> str:
		"""
		Returns the fill's string representation.

		:returns: The string representation of the fill, its colors, and the distance, width and angle of its lines.
		"""
		background = "" if self._background is None else f"background={self._background!r}, "
		return (
			f"{self.__class__.__name__}({self._color!r}, {background}distance={self._distance}, "
			f"lineWidth={self._lineWidth}, angle={self._angle})"
		)


@export
class CrossHatchFill(HatchFill):
	"""
	A crosshatched area: a pattern of parallel lines, crossed by perpendicular lines of the same distance and width.

	An angle of 0 degrees gives horizontal and vertical lines.
	"""

	_SYMMETRY: ClassVar[int] = 90  #: Angle in degrees, by which a turned pattern looks the same.


@export
class DotFill(PatternFill):
	"""
	A dotted area: a pattern of dots at the corners of squares.

	An angle of 0 degrees gives horizontal rows and vertical columns of dots. With 45 degrees, each row is shifted by half
	the distance of its dots.
	"""

	_radius: float  #: Radius of the dots.

	def __init__(
		self,
		color:      Color,
		*,
		background: Nullable[Color] = None,
		distance:   float = 4.0,
		radius:     float = 1.0,
		angle:      float = 45.0
	) -> None:
		"""
		Initializes a dotted fill from its colors, the distance and radius of its dots, and the angle of their rows.

		:param color:       Color of the dots, in any color system.
		:param background:  Optional, color between the dots. Default: ``None``, transparent.
		:param distance:    Optional, distance between the centers of two neighboring dots, in the unit of the coordinates.
		                    Default: ``4.0``.
		:param radius:      Optional, radius of the dots, in the unit of the coordinates. Default: ``1.0``.
		:param angle:       Optional, angle of the rows of dots in degrees, counterclockwise with the y-axis up. Default:
		                    ``45.0``.
		:raises ValueError: If parameter 'color' is None.
		:raises TypeError:  If parameter 'color' is not of type :class:`Color`.
		:raises TypeError:  If parameter 'background' is not of type :class:`Color`.
		:raises ValueError: If parameter 'distance' is None.
		:raises TypeError:  If parameter 'distance' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'distance' isn't positive.
		:raises ValueError: If parameter 'distance' isn't finite.
		:raises ValueError: If parameter 'radius' is None.
		:raises TypeError:  If parameter 'radius' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'radius' isn't positive.
		:raises ValueError: If parameter 'radius' is larger than half of parameter 'distance'. |br|
		                    Use a larger distance, so the dots don't overlap.
		:raises ValueError: If parameter 'angle' is None.
		:raises TypeError:  If parameter 'angle' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'angle' isn't finite.
		"""
		super().__init__(color, background=background, distance=distance, angle=angle)

		if radius is None:
			raise ValueError("Parameter 'radius' is None.")
		elif not isinstance(radius, (float, int)):
			ex = TypeError("Parameter 'radius' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(radius)}'.")
			raise ex
		elif radius <= 0:
			ex = ValueError("Parameter 'radius' isn't positive.")
			ex.add_note(f"Got value '{radius}'.")
			raise ex
		elif not 2 * radius <= distance:
			ex = ValueError("Parameter 'radius' is larger than half of parameter 'distance'.")
			ex.add_note(f"Got radius '{radius}' and distance '{distance}'.")
			ex.add_note("Use a larger distance, so the dots don't overlap.")
			raise ex

		self._radius = radius

	@readonly
	def Radius(self) -> float:
		"""
		Read-only property to access the radius of the dots (:attr:`_radius`).

		:returns: The radius, in the unit of the coordinates.
		"""
		return self._radius

	def __eq__(self, other: Any) -> bool:
		"""
		Compare two fills for equality.

		:param other:      Operand to compare against.
		:returns:          ``True``, if both fills are of the same class and have the same colors, distance, radius and
		                   angle.
		:raises TypeError: If the second operand is not of type :class:`Fill`.
		"""
		return super().__eq__(other) and self._radius == other._radius

	def __hash__(self) -> int:
		"""
		Returns a hash of the fill's class, colors, distance, radius and angle, so equal fills have the same hash.

		:returns: The hash value.
		"""
		return hash((self.__class__, self._color, self._background, self._distance, self._radius, self._angle))

	def __repr__(self) -> str:
		"""
		Returns the fill's string representation.

		:returns: The string representation of the fill, its colors, the distance and radius of its dots, and its angle.
		"""
		background = "" if self._background is None else f"background={self._background!r}, "
		return (
			f"{self.__class__.__name__}({self._color!r}, {background}distance={self._distance}, radius={self._radius}, "
			f"angle={self._angle})"
		)


@export
class Font(metaclass=ExtendedType, slots=True):
	"""
	The font of a text: its family, size and style.

	The family is a font name or a generic family, as in CSS: for example ``"DejaVu Sans Mono"`` or ``"monospace"``. A
	renderer maps it to its format.

	Bold, small caps and the posture of the letters (:class:`FontStyle`) are independent of each other, as in CSS.

	The average width of a character, :attr:`CharacterWidth`, is used to estimate the width of a text. In a monospaced
	font (:attr:`IsMonospaced`), it's the width of each character, so the width of a text is known.
	"""

	_family:         str        #: Font name or generic font family.
	_size:           float      #: Font size in points.
	_bold:           bool       #: If ``True``, the font is bold.
	_smallCaps:      bool       #: If ``True``, the lower-case letters are small capitals.
	_fontStyle:      FontStyle  #: Posture of the letters.
	_characterWidth: float      #: Average advance width of a character, as a factor of the font size.
	_isMonospaced:   bool       #: If ``True``, each character has the same width.

	def __init__(
		self,
		family:         str,
		size:           float,
		*,
		bold:           bool = False,
		smallCaps:      bool = False,
		fontStyle:      FontStyle = FontStyle.Upright,
		characterWidth: float = 0.6,
		isMonospaced:   bool = False
	) -> None:
		"""
		Initializes a font from its family, size and style.

		:param family:         Font name or generic font family.
		:param size:           Font size in points.
		:param bold:           Optional, if ``True``, the font is bold. Default: ``False``.
		:param smallCaps:      Optional, if ``True``, the lower-case letters are small capitals. Default: ``False``.
		:param fontStyle:      Optional, posture of the letters. Default: ``FontStyle.Upright``.
		:param characterWidth: Optional, average advance width of a character, as a factor of the font size. Default:
		                       ``0.6``, the advance width of common monospace fonts.
		:param isMonospaced:   Optional, if ``True``, each character has the same width. Default: ``False``.
		:raises ValueError:    If parameter 'family' is None.
		:raises TypeError:     If parameter 'family' is not of type :class:`str`.
		:raises ValueError:    If parameter 'family' is empty.
		:raises ValueError:    If parameter 'size' is None.
		:raises TypeError:     If parameter 'size' is not of type :class:`float` or :class:`int`.
		:raises ValueError:    If parameter 'size' isn't positive.
		:raises ValueError:    If parameter 'bold' is None.
		:raises TypeError:     If parameter 'bold' is not of type :class:`bool`.
		:raises ValueError:    If parameter 'smallCaps' is None.
		:raises TypeError:     If parameter 'smallCaps' is not of type :class:`bool`.
		:raises ValueError:    If parameter 'fontStyle' is None.
		:raises TypeError:     If parameter 'fontStyle' is not of type :class:`FontStyle`.
		:raises ValueError:    If parameter 'characterWidth' is None.
		:raises TypeError:     If parameter 'characterWidth' is not of type :class:`float` or :class:`int`.
		:raises ValueError:    If parameter 'characterWidth' isn't positive.
		:raises ValueError:    If parameter 'isMonospaced' is None.
		:raises TypeError:     If parameter 'isMonospaced' is not of type :class:`bool`.
		"""
		if family is None:
			raise ValueError("Parameter 'family' is None.")
		elif not isinstance(family, str):
			ex = TypeError("Parameter 'family' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(family)}'.")
			raise ex
		elif family == "":
			raise ValueError("Parameter 'family' is empty.")

		if size is None:
			raise ValueError("Parameter 'size' is None.")
		elif not isinstance(size, (int, float)):
			ex = TypeError("Parameter 'size' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(size)}'.")
			raise ex
		elif size <= 0:
			ex = ValueError("Parameter 'size' isn't positive.")
			ex.add_note(f"Got value '{size}'.")
			raise ex

		for name, flag in (
			("bold",         bold),
			("smallCaps",    smallCaps),
			("isMonospaced", isMonospaced)
		):
			if flag is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(flag, bool):
				ex = TypeError(f"Parameter '{name}' is not of type 'bool'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(flag)}'.")
				raise ex

		if fontStyle is None:
			raise ValueError("Parameter 'fontStyle' is None.")
		elif not isinstance(fontStyle, FontStyle):
			ex = TypeError("Parameter 'fontStyle' is not of type 'FontStyle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fontStyle)}'.")
			raise ex

		if characterWidth is None:
			raise ValueError("Parameter 'characterWidth' is None.")
		elif not isinstance(characterWidth, (int, float)):
			ex = TypeError("Parameter 'characterWidth' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(characterWidth)}'.")
			raise ex
		elif characterWidth <= 0:
			ex = ValueError("Parameter 'characterWidth' isn't positive.")
			ex.add_note(f"Got value '{characterWidth}'.")
			raise ex

		self._family =         family
		self._size =           size
		self._bold =           bold
		self._smallCaps =      smallCaps
		self._fontStyle =      fontStyle
		self._characterWidth = characterWidth
		self._isMonospaced =   isMonospaced

	@readonly
	def Family(self) -> str:
		"""
		Read-only property to access the font name or generic font family (:attr:`_family`).

		:returns: The font's family.
		"""
		return self._family

	@readonly
	def Size(self) -> float:
		"""
		Read-only property to access the font size (:attr:`_size`).

		:returns: The font size in points.
		"""
		return self._size

	@readonly
	def Bold(self) -> bool:
		"""
		Read-only property to access, if the font is bold (:attr:`_bold`).

		:returns: ``True``, if the font is bold.
		"""
		return self._bold

	@readonly
	def SmallCaps(self) -> bool:
		"""
		Read-only property to access, if the lower-case letters are small capitals (:attr:`_smallCaps`).

		:returns: ``True``, if the lower-case letters are small capitals.
		"""
		return self._smallCaps

	@readonly
	def FontStyle(self) -> FontStyle:
		"""
		Read-only property to access the posture of the letters (:attr:`_fontStyle`).

		:returns: The font's posture.
		"""
		return self._fontStyle

	@readonly
	def CharacterWidth(self) -> float:
		"""
		Read-only property to access the average advance width of a character (:attr:`_characterWidth`).

		:returns: The average width of a character, as a factor of the font size.
		"""
		return self._characterWidth

	@readonly
	def IsMonospaced(self) -> bool:
		"""
		Read-only property to access, if each character has the same width (:attr:`_isMonospaced`).

		:returns: ``True``, if the font is monospaced.
		"""
		return self._isMonospaced

	def __eq__(self, other: Any) -> bool:
		"""
		Compare two fonts for equality.

		:param other:      Operand to compare against.
		:returns:          ``True``, if both fonts have the same family, size, style and character width, and both or
		                   none are monospaced.
		:raises TypeError: If the second operand is not of type :class:`Font`.
		"""
		if not isinstance(other, Font):
			ex = TypeError("Second operand is not supported by == operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: Font")
			raise ex

		return (
			self._family == other._family and self._size == other._size and self._bold is other._bold and
			self._smallCaps is other._smallCaps and self._fontStyle is other._fontStyle and
			self._characterWidth == other._characterWidth and self._isMonospaced is other._isMonospaced
		)

	def __ne__(self, other: Any) -> bool:
		"""
		Compare two fonts for inequality.

		:param other:      Operand to compare against.
		:returns:          ``True``, if the fonts differ in family, size, style or character width, or one is monospaced.
		:raises TypeError: If the second operand is not of type :class:`Font`.
		"""
		if not isinstance(other, Font):
			ex = TypeError("Second operand is not supported by != operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: Font")
			raise ex

		return (
			self._family != other._family or self._size != other._size or self._bold is not other._bold or
			self._smallCaps is not other._smallCaps or self._fontStyle is not other._fontStyle or
			self._characterWidth != other._characterWidth or self._isMonospaced is not other._isMonospaced
		)

	def __hash__(self) -> int:
		"""
		Returns a hash of the font's family, size, style, character width and whether it's monospaced, so equal fonts have
		the same hash.

		:returns: The hash value.
		"""
		return hash((
			self._family, self._size, self._bold, self._smallCaps, self._fontStyle, self._characterWidth, self._isMonospaced
		))

	def __repr__(self) -> str:
		"""
		Returns the font's string representation.

		:returns: The string representation of the font.
		"""
		return (
			f"Font({self._family!r}, {self._size}, bold={self._bold}, smallCaps={self._smallCaps}, "
			f"fontStyle={self._fontStyle}, characterWidth={self._characterWidth}, isMonospaced={self._isMonospaced})"
		)


@export
@abstractclass
class Marker(metaclass=ExtendedType, slots=True):
	"""
	Abstract base-class of a marker at the start or end of a line, or at a port, like an arrowhead.

	By default, a marker is drawn in the width and color of the line's :class:`Stroke`, with a solid outline. A
	:attr:`Stroke` or :attr:`Fill` of its own replaces the one derived from the line.

	The outline ends at the line's end point, so the drawn tip of an arrowhead is there, whatever the width of the stroke.
	The outline is centered on the marker's edge, so the marker's front is before the end point, and the marker reaches
	:attr:`Length` back from there. It points out of the line; on a curve, it is turned so its rear is on the curve too.

	The line is drawn up to the rear of a marker enclosing an area, so it isn't seen in a hollow marker, and a wide line
	doesn't stick out of a tip. A marker is at most as long as the segment it's on; markers at both ends of a segment
	share its length.

	A marker is a value: it can't be changed after creation, compares by its class, sizes and style, and can be shared by
	any number of lines. It creates new shapes for each line.

	A derived class implements :meth:`_CreateShapes`, and overrides :meth:`_Overhang`, if its front isn't flat or round.

	.. seealso::

	   :class:`LineMarkersMixin`
	      |rarr| The lines, which can have a marker at their start and end.
	   :class:`~pyTooling.Cartesian2D.Shapes.Port`
	      |rarr| A point of a shape or group, which can have a marker.
	"""

	_MITER_LIMIT:   ClassVar[int] = 10      #: Longest tip of an outline in widths of its stroke; renderers cut off a longer one.
	_SHORTENS_LINE: ClassVar[bool] = True   #: ``True``, if the line is drawn up to the marker's rear, not to its front.
	_ACCEPTS_ZERO:  ClassVar[bool] = False  #: ``True``, if the marker can have no length or no width, like a bar.

	_length: float             #: Length of the marker along the line.
	_width:  float             #: Width of the marker across the line.
	_filled: bool              #: ``True``, if the marker's area is filled.
	_stroke: Nullable[Stroke]  #: Style of the outline, or ``None`` for the line's width and color.
	_fill:   Nullable[Fill]    #: Style of the area, or ``None`` for the line's color.

	def __init__(
		self,
		length: float,
		width:  float,
		filled: bool,
		*,
		stroke: Nullable[Stroke] = None,
		fill:   Nullable[Fill] = None
	) -> None:
		"""
		Initializes a marker from its size and style.

		:param length:      Length of the marker along the line.
		:param width:       Width of the marker across the line.
		:param filled:      If ``True``, the marker's area is filled.
		:param stroke:      Optional, style of the outline. Default: ``None``, solid in the width and color of the line.
		:param fill:        Optional, style of the area. Default: ``None``, the color of the line, if the marker is filled.
		:raises ValueError: If parameter 'length' is None.
		:raises TypeError:  If parameter 'length' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'length' isn't positive.
		:raises ValueError: If parameter 'length' isn't finite.
		:raises ValueError: If parameter 'width' is None.
		:raises TypeError:  If parameter 'width' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'width' isn't positive.
		:raises ValueError: If parameter 'width' isn't finite.
		:raises ValueError: If parameter 'filled' is None.
		:raises TypeError:  If parameter 'filled' is not of type :class:`bool`.
		:raises TypeError:  If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:  If parameter 'fill' is not of type :class:`Fill`.
		:raises ValueError: If parameter 'fill' is given, while the marker isn't filled.
		"""
		for name, size in (
			("length", length),
			("width",  width)
		):
			if size is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(size, (float, int)):
				ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(size)}'.")
				raise ex
			elif size < 0 and self._ACCEPTS_ZERO:
				ex = ValueError(f"Parameter '{name}' is negative.")
				ex.add_note(f"Got value '{size}'.")
				raise ex
			elif size <= 0 and not self._ACCEPTS_ZERO:
				ex = ValueError(f"Parameter '{name}' isn't positive.")
				ex.add_note(f"Got value '{size}'.")
				raise ex
			elif not isfinite(size):
				ex = ValueError(f"Parameter '{name}' isn't finite.")
				ex.add_note(f"Got value '{size}'.")
				raise ex

		if filled is None:
			raise ValueError("Parameter 'filled' is None.")
		elif not isinstance(filled, bool):
			ex = TypeError("Parameter 'filled' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(filled)}'.")
			raise ex

		if stroke is not None and not isinstance(stroke, Stroke):
			ex = TypeError("Parameter 'stroke' is not of type 'Stroke'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(stroke)}'.")
			raise ex

		if fill is not None:
			if not isinstance(fill, Fill):
				ex = TypeError("Parameter 'fill' is not of type 'Fill'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(fill)}'.")
				raise ex
			elif not filled:
				raise ValueError("Parameter 'fill' is given, while the marker isn't filled.")

		self._length = length
		self._width =  width
		self._filled = filled
		self._stroke = stroke
		self._fill =   fill

	@readonly
	def Length(self) -> float:
		"""
		Read-only property to access the length of the marker along the line (:attr:`_length`).

		:returns: The length, before it's limited by the segment the marker is on.
		"""
		return self._length

	@readonly
	def Width(self) -> float:
		"""
		Read-only property to access the width of the marker across the line (:attr:`_width`).

		:returns: The width.
		"""
		return self._width

	@readonly
	def IsFilled(self) -> bool:
		"""
		Read-only property to access, if the marker's area is filled (:attr:`_filled`).

		:returns: ``True`` for a filled marker, ``False`` for a hollow one or one without an area.
		"""
		return self._filled

	@readonly
	def Stroke(self) -> Nullable[Stroke]:
		"""
		Read-only property to access the style of the marker's outline (:attr:`_stroke`).

		:returns: The stroke, or ``None``, if the outline is solid in the width and color of the line.
		"""
		return self._stroke

	@readonly
	def Fill(self) -> Nullable[Fill]:
		"""
		Read-only property to access the style of the marker's area (:attr:`_fill`).

		:returns: The fill, or ``None``, if a filled marker has the color of the line.
		"""
		return self._fill

	def _Overhang(self, strokeWidth: float) -> float:
		"""
		Compute how far the marker's outline reaches beyond the marker's front.

		:param strokeWidth: Width of the outline.
		:returns:           The distance: half the width of the outline for a flat or round front.
		"""
		return strokeWidth / 2

	def _OverhangAt(self, stroke: Stroke) -> float:
		"""
		Compute how far the marker's outline reaches beyond the marker's front at a line.

		:param stroke: Stroke of the line.
		:returns:      The distance for the marker's own stroke, or for the line's one, if the marker has none.
		"""
		return self._Overhang(stroke._width if self._stroke is None else self._stroke._width)

	def _TipOverhang(self, length: float, strokeWidth: float) -> float:
		"""
		Compute how far an outline reaches beyond a tip in the marker's middle.

		:param length:      Length of the tip's sides along the line, from the tip to their widest point.
		:param strokeWidth: Width of the outline.
		:returns:           The distance.
		"""
		halfWidth = self._width / 2
		ratio =     hypot(length, halfWidth) / halfWidth
		return strokeWidth / 2 * (ratio if ratio <= self._MITER_LIMIT else 1 / ratio)

	def _Draw(
		self,
		x:          float,
		y:          float,
		directionX: float,
		directionY: float,
		length:     float,
		stroke:     Stroke
	) -> tuple[Union[Shapes.Shape[float], Segment2D[float]], ...]:
		"""
		Create the drawable shapes of the marker at an end of a line, in the marker's style.

		:param x:          X-coordinate of the marker's front.
		:param y:          Y-coordinate of the marker's front.
		:param directionX: X-component of the unit vector pointing from the marker's rear to its front.
		:param directionY: Y-component of the unit vector pointing from the marker's rear to its front.
		:param length:     Length of the marker, at most :attr:`Length`.
		:param stroke:     Stroke of the line.
		:returns:          A tuple containing the new shapes without parent, in drawing order.
		"""
		if not self._filled:
			fill = None
		elif self._fill is None:
			fill = Fill(stroke._color)
		else:
			fill = self._fill

		if self._stroke is not None:
			stroke = self._stroke
		elif stroke._lineStyle is not LineStyle.Solid:
			stroke = Stroke(stroke._width, stroke._color)

		return self._CreateShapes(x, y, directionX, directionY, length, stroke, fill)

	def _ShapesAt(self, port: Shapes.Port[float]) -> tuple[Union[Shapes.Shape[float], Segment2D[float]], ...]:
		"""
		Create the shapes of the marker at a port, at the port's placement.

		A marker without a stroke of its own is drawn in the stroke of the port's shape. A group has none.

		:param port: The port, which has a direction.
		:returns:    A tuple containing the new shapes without parent. Their coordinates are relative to the port's
		             position. It is empty, if neither the marker nor the port's shape has a stroke.
		"""
		stroke = self._stroke
		if stroke is None and (stroke := getattr(port._parent, "_stroke", None)) is None:
			return ()

		length = self._length
		if port._markerPlacement is Shapes.MarkerPlacement.Outside:
			front = 0 if port._markerPointsInwards else length
		elif port._markerPlacement is Shapes.MarkerPlacement.Inside:
			front = -length if port._markerPointsInwards else 0
		else:
			front = -length / 2 if port._markerPointsInwards else length / 2

		direction = port._direction
		size =      hypot(direction._xOffset, direction._yOffset)
		x =         direction._xOffset / size
		y =         direction._yOffset / size
		sign =      -1 if port._markerPointsInwards else 1
		return self._Draw(front * x, front * y, sign * x, sign * y, length, stroke)

	def _Mirrored(self) -> Marker:
		"""
		Return the marker of a mirrored line: this marker, because it is symmetric about the line.

		A marker, which isn't symmetric, returns a new one.

		:returns: This marker.
		"""
		return self

	@abstractmethod
	def _CreateShapes(
		self,
		x:          float,
		y:          float,
		directionX: float,
		directionY: float,
		length:     float,
		stroke:     Stroke,
		fill:       Nullable[Fill]
	) -> tuple[Union[Shapes.Shape[float], Segment2D[float]], ...]:
		"""
		Create the drawable shapes of the marker at an end of a line.

		:param x:          X-coordinate of the marker's front.
		:param y:          Y-coordinate of the marker's front.
		:param directionX: X-component of the unit vector pointing from the marker's rear to its front.
		:param directionY: Y-component of the unit vector pointing from the marker's rear to its front.
		:param length:     Length of the marker, at most :attr:`Length`.
		:param stroke:     Style of the outline.
		:param fill:       Style of the area, or ``None`` for a hollow marker.
		:returns:          A tuple containing the new shapes without parent, in drawing order.
		"""

	def __eq__(self, other: Any) -> bool:
		"""
		Compare two line markers for equality.

		:param other:      Operand to compare against.
		:returns:          ``True``, if both markers are of the same class, and have the same size and style.
		:raises TypeError: If the second operand is not of type :class:`Marker`.
		"""
		if not isinstance(other, Marker):
			ex = TypeError("Second operand is not supported by == operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: Marker")
			raise ex

		if (
			self.__class__ is not other.__class__ or self._length != other._length or self._width != other._width or
			self._filled is not other._filled
		):
			return False

		for style, otherStyle in (
			(self._stroke, other._stroke),
			(self._fill,   other._fill)
		):
			if style is None or otherStyle is None:
				if style is not otherStyle:
					return False
			elif style != otherStyle:
				return False

		return True

	def __ne__(self, other: Any) -> bool:
		"""
		Compare two line markers for inequality.

		:param other:      Operand to compare against.
		:returns:          ``True``, if the markers differ in class, size or style.
		:raises TypeError: If the second operand is not of type :class:`Marker`.
		"""
		if not isinstance(other, Marker):
			ex = TypeError("Second operand is not supported by != operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: Marker")
			raise ex

		return not self == other

	def __hash__(self) -> int:
		"""
		Returns a hash of the marker's class, size and style, so equal markers have the same hash.

		:returns: The hash value.
		"""
		return hash((self.__class__, self._length, self._width, self._filled, self._stroke, self._fill))

	def __repr__(self) -> str:
		"""
		Returns the marker's string representation.

		:returns: The string representation of the marker, its size and whether it is filled, and its own style, if given.
		"""
		stroke = "" if self._stroke is None else f", stroke={self._stroke!r}"
		fill =   "" if self._fill is None else f", fill={self._fill!r}"
		return (
			f"{self.__class__.__name__}(length={self._length}, width={self._width}, filled={self._filled}{stroke}{fill})"
		)


@export
class ArrowMarker(Marker):
	"""
	A closed arrowhead: a triangle, whose tip is at the line's end, either filled or hollow.

	UML draws a generalization with a hollow one.
	"""

	def __init__(
		self,
		length: float = 8,
		width:  float = 6,
		filled: bool = True,
		*,
		stroke: Nullable[Stroke] = None,
		fill:   Nullable[Fill] = None
	) -> None:
		"""
		Initializes a closed arrowhead from its size and style.

		:param length:      Optional, length of the arrowhead along the line. Default: ``8``.
		:param width:       Optional, width of the arrowhead across the line. Default: ``6``.
		:param filled:      Optional, if ``True``, the arrowhead is filled, otherwise it is hollow. Default: ``True``.
		:param stroke:      Optional, style of the outline. Default: ``None``, solid in the width and color of the line.
		:param fill:        Optional, style of the area. Default: ``None``, the color of the line, if the arrowhead is
		                    filled.
		:raises ValueError: If parameter 'length' is None.
		:raises TypeError:  If parameter 'length' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'length' isn't positive.
		:raises ValueError: If parameter 'length' isn't finite.
		:raises ValueError: If parameter 'width' is None.
		:raises TypeError:  If parameter 'width' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'width' isn't positive.
		:raises ValueError: If parameter 'width' isn't finite.
		:raises ValueError: If parameter 'filled' is None.
		:raises TypeError:  If parameter 'filled' is not of type :class:`bool`.
		:raises TypeError:  If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:  If parameter 'fill' is not of type :class:`Fill`.
		:raises ValueError: If parameter 'fill' is given, while the marker isn't filled.
		"""
		super().__init__(length, width, filled, stroke=stroke, fill=fill)

	def _Overhang(self, strokeWidth: float) -> float:
		"""
		Compute how far the arrowhead's outline reaches beyond its tip.

		:param strokeWidth: Width of the outline.
		:returns:           The distance; the more acute the tip, the longer.
		"""
		return self._TipOverhang(self._length, strokeWidth)

	def _CreateShapes(
		self,
		x:          float,
		y:          float,
		directionX: float,
		directionY: float,
		length:     float,
		stroke:     Stroke,
		fill:       Nullable[Fill]
	) -> tuple[Polygon[float]]:
		"""
		Create the triangle of the arrowhead.

		:param x:          X-coordinate of the arrowhead's tip.
		:param y:          Y-coordinate of the arrowhead's tip.
		:param directionX: X-component of the unit vector pointing from the arrowhead's rear to its tip.
		:param directionY: Y-component of the unit vector pointing from the arrowhead's rear to its tip.
		:param length:     Length of the arrowhead, at most :attr:`Length`.
		:param stroke:     Style of the outline.
		:param fill:       Style of the area, or ``None`` for a hollow marker.
		:returns:          A tuple containing the new triangle, whose first corner is the tip.
		"""
		baseX =     x - directionX * length
		baseY =     y - directionY * length
		halfWidth = self._width / 2
		return (Polygon(
			(
				Point2D(x, y),
				Point2D(baseX - directionY * halfWidth, baseY + directionX * halfWidth),
				Point2D(baseX + directionY * halfWidth, baseY - directionX * halfWidth)
			),
			copyPoints=False,
			stroke=stroke,
			fill=fill
		), )


@export
class OpenArrowMarker(Marker):
	"""
	An open arrowhead: two strokes meeting in a tip at the line's end, up to which the line is drawn.

	UML draws a dependency with one.
	"""

	_SHORTENS_LINE: ClassVar[bool] = False  #: The line runs to the arrowhead's tip.

	def __init__(
		self,
		length: float = 8,
		width:  float = 6,
		*,
		stroke: Nullable[Stroke] = None
	) -> None:
		"""
		Initializes an open arrowhead from its size and style.

		:param length:      Optional, length of the arrowhead along the line. Default: ``8``.
		:param width:       Optional, width of the arrowhead across the line. Default: ``6``.
		:param stroke:      Optional, style of the two strokes. Default: ``None``, solid in the width and color of the line.
		:raises ValueError: If parameter 'length' is None.
		:raises TypeError:  If parameter 'length' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'length' isn't positive.
		:raises ValueError: If parameter 'length' isn't finite.
		:raises ValueError: If parameter 'width' is None.
		:raises TypeError:  If parameter 'width' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'width' isn't positive.
		:raises ValueError: If parameter 'width' isn't finite.
		:raises TypeError:  If parameter 'stroke' is not of type :class:`Stroke`.
		"""
		super().__init__(length, width, False, stroke=stroke)

	def _Overhang(self, strokeWidth: float) -> float:
		"""
		Compute how far the arrowhead's outline reaches beyond its tip.

		:param strokeWidth: Width of the outline.
		:returns:           The distance; the more acute the tip, the longer.
		"""
		return self._TipOverhang(self._length, strokeWidth)

	def _CreateShapes(
		self,
		x:          float,
		y:          float,
		directionX: float,
		directionY: float,
		length:     float,
		stroke:     Stroke,
		fill:       Nullable[Fill]
	) -> tuple[Polyline[float]]:
		"""
		Create the strokes of the arrowhead.

		:param x:          X-coordinate of the arrowhead's tip.
		:param y:          Y-coordinate of the arrowhead's tip.
		:param directionX: X-component of the unit vector pointing from the arrowhead's rear to its tip.
		:param directionY: Y-component of the unit vector pointing from the arrowhead's rear to its tip.
		:param length:     Length of the arrowhead, at most :attr:`Length`.
		:param stroke:     Style of the two strokes.
		:param fill:       ``None``, as the marker has no area.
		:returns:          A tuple containing the new polyline, whose second point is the tip.
		"""
		baseX =     x - directionX * length
		baseY =     y - directionY * length
		halfWidth = self._width / 2
		return (Polyline(
			(
				Point2D(baseX - directionY * halfWidth, baseY + directionX * halfWidth),
				Point2D(x, y),
				Point2D(baseX + directionY * halfWidth, baseY - directionX * halfWidth)
			),
			copyPoints=False,
			stroke=stroke
		), )


@export
class DiamondMarker(Marker):
	"""
	A diamond, whose front corner is at the line's end, either filled or hollow.

	UML draws a composition with a filled one, an aggregation with a hollow one.
	"""

	def __init__(
		self,
		length: float = 12,
		width:  float = 6,
		filled: bool = True,
		*,
		stroke: Nullable[Stroke] = None,
		fill:   Nullable[Fill] = None
	) -> None:
		"""
		Initializes a diamond from its size and style.

		:param length:      Optional, length of the diamond along the line. Default: ``12``.
		:param width:       Optional, width of the diamond across the line. Default: ``6``.
		:param filled:      Optional, if ``True``, the diamond is filled, otherwise it is hollow. Default: ``True``.
		:param stroke:      Optional, style of the outline. Default: ``None``, solid in the width and color of the line.
		:param fill:        Optional, style of the area. Default: ``None``, the color of the line, if the marker is filled.
		:raises ValueError: If parameter 'length' is None.
		:raises TypeError:  If parameter 'length' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'length' isn't positive.
		:raises ValueError: If parameter 'length' isn't finite.
		:raises ValueError: If parameter 'width' is None.
		:raises TypeError:  If parameter 'width' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'width' isn't positive.
		:raises ValueError: If parameter 'width' isn't finite.
		:raises ValueError: If parameter 'filled' is None.
		:raises TypeError:  If parameter 'filled' is not of type :class:`bool`.
		:raises TypeError:  If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:  If parameter 'fill' is not of type :class:`Fill`.
		:raises ValueError: If parameter 'fill' is given, while the marker isn't filled.
		"""
		super().__init__(length, width, filled, stroke=stroke, fill=fill)

	def _Overhang(self, strokeWidth: float) -> float:
		"""
		Compute how far the diamond's outline reaches beyond its front corner.

		:param strokeWidth: Width of the outline.
		:returns:           The distance; the more acute the tip, the longer.
		"""
		return self._TipOverhang(self._length / 2, strokeWidth)

	def _CreateShapes(
		self,
		x:          float,
		y:          float,
		directionX: float,
		directionY: float,
		length:     float,
		stroke:     Stroke,
		fill:       Nullable[Fill]
	) -> tuple[Polygon[float]]:
		"""
		Create the diamond.

		:param x:          X-coordinate of the marker's front.
		:param y:          Y-coordinate of the marker's front.
		:param directionX: X-component of the unit vector pointing from the marker's rear to its front.
		:param directionY: Y-component of the unit vector pointing from the marker's rear to its front.
		:param length:     Length of the marker, at most :attr:`Length`.
		:param stroke:     Style of the outline.
		:param fill:       Style of the area, or ``None`` for a hollow marker.
		:returns:          A tuple containing the new diamond, whose first corner is its front.
		"""
		middleX =   x - directionX * length / 2
		middleY =   y - directionY * length / 2
		halfWidth = self._width / 2
		return (Polygon(
			(
				Point2D(x, y),
				Point2D(middleX - directionY * halfWidth, middleY + directionX * halfWidth),
				Point2D(x - directionX * length, y - directionY * length),
				Point2D(middleX + directionY * halfWidth, middleY - directionX * halfWidth)
			),
			copyPoints=False,
			stroke=stroke,
			fill=fill
		), )


@export
class RectangleMarker(Marker):
	"""
	A rectangle, whose front side is at the line's end, either filled or hollow; by default, it's a square.
	"""

	def __init__(
		self,
		length: float = 6,
		width:  float = 6,
		filled: bool = True,
		*,
		stroke: Nullable[Stroke] = None,
		fill:   Nullable[Fill] = None
	) -> None:
		"""
		Initializes a rectangle from its size and style.

		:param length:      Optional, length of the rectangle along the line. Default: ``6``.
		:param width:       Optional, width of the rectangle across the line. Default: ``6``.
		:param filled:      Optional, if ``True``, the rectangle is filled, otherwise it is hollow. Default: ``True``.
		:param stroke:      Optional, style of the outline. Default: ``None``, solid in the width and color of the line.
		:param fill:        Optional, style of the area. Default: ``None``, the color of the line, if the marker is filled.
		:raises ValueError: If parameter 'length' is None.
		:raises TypeError:  If parameter 'length' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'length' isn't positive.
		:raises ValueError: If parameter 'length' isn't finite.
		:raises ValueError: If parameter 'width' is None.
		:raises TypeError:  If parameter 'width' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'width' isn't positive.
		:raises ValueError: If parameter 'width' isn't finite.
		:raises ValueError: If parameter 'filled' is None.
		:raises TypeError:  If parameter 'filled' is not of type :class:`bool`.
		:raises TypeError:  If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:  If parameter 'fill' is not of type :class:`Fill`.
		:raises ValueError: If parameter 'fill' is given, while the marker isn't filled.
		"""
		super().__init__(length, width, filled, stroke=stroke, fill=fill)

	def _CreateShapes(
		self,
		x:          float,
		y:          float,
		directionX: float,
		directionY: float,
		length:     float,
		stroke:     Stroke,
		fill:       Nullable[Fill]
	) -> tuple[Polygon[float]]:
		"""
		Create the rectangle.

		:param x:          X-coordinate of the marker's front.
		:param y:          Y-coordinate of the marker's front.
		:param directionX: X-component of the unit vector pointing from the marker's rear to its front.
		:param directionY: Y-component of the unit vector pointing from the marker's rear to its front.
		:param length:     Length of the marker, at most :attr:`Length`.
		:param stroke:     Style of the outline.
		:param fill:       Style of the area, or ``None`` for a hollow marker.
		:returns:          A tuple containing the new rectangle, whose first corner is at the left of its front.
		"""
		rearX = x - directionX * length
		rearY = y - directionY * length
		sideX = directionY * self._width / 2
		sideY = directionX * self._width / 2
		return (Polygon(
			(
				Point2D(x - sideX, y + sideY),
				Point2D(rearX - sideX, rearY + sideY),
				Point2D(rearX + sideX, rearY - sideY),
				Point2D(x + sideX, y - sideY)
			),
			copyPoints=False,
			stroke=stroke,
			fill=fill
		), )


@export
class CircleMarker(Marker):
	"""
	A circle touching the line's end point, either filled or hollow.

	A circle on a segment shorter than its diameter is smaller.
	"""

	def __init__(
		self,
		diameter: float = 6,
		filled:   bool = True,
		*,
		stroke:   Nullable[Stroke] = None,
		fill:     Nullable[Fill] = None
	) -> None:
		"""
		Initializes a circle from its diameter.

		:param diameter:    Optional, diameter of the circle. Default: ``6``.
		:param filled:      Optional, if ``True``, the circle is filled, otherwise it is hollow. Default: ``True``.
		:param stroke:      Optional, style of the outline. Default: ``None``, solid in the width and color of the line.
		:param fill:        Optional, style of the area. Default: ``None``, the color of the line, if the marker is filled.
		:raises ValueError: If parameter 'diameter' is None.
		:raises TypeError:  If parameter 'diameter' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'diameter' isn't positive.
		:raises ValueError: If parameter 'diameter' isn't finite.
		:raises ValueError: If parameter 'filled' is None.
		:raises TypeError:  If parameter 'filled' is not of type :class:`bool`.
		:raises TypeError:  If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:  If parameter 'fill' is not of type :class:`Fill`.
		:raises ValueError: If parameter 'fill' is given, while the marker isn't filled.
		"""
		if diameter is None:
			raise ValueError("Parameter 'diameter' is None.")
		elif not isinstance(diameter, (float, int)):
			ex = TypeError("Parameter 'diameter' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(diameter)}'.")
			raise ex
		elif diameter <= 0:
			ex = ValueError("Parameter 'diameter' isn't positive.")
			ex.add_note(f"Got value '{diameter}'.")
			raise ex
		elif not isfinite(diameter):
			ex = ValueError("Parameter 'diameter' isn't finite.")
			ex.add_note(f"Got value '{diameter}'.")
			raise ex

		super().__init__(diameter, diameter, filled, stroke=stroke, fill=fill)

	def _CreateShapes(
		self,
		x:          float,
		y:          float,
		directionX: float,
		directionY: float,
		length:     float,
		stroke:     Stroke,
		fill:       Nullable[Fill]
	) -> tuple[Circle[float]]:
		"""
		Create the circle.

		:param x:          X-coordinate of the marker's front.
		:param y:          Y-coordinate of the marker's front.
		:param directionX: X-component of the unit vector pointing from the marker's rear to its front.
		:param directionY: Y-component of the unit vector pointing from the marker's rear to its front.
		:param length:     Diameter of the circle, at most :attr:`Length`.
		:param stroke:     Style of the outline.
		:param fill:       Style of the area, or ``None`` for a hollow marker.
		:returns:          A tuple containing the new circle.
		"""
		return (Circle(
			Point2D(x - directionX * length / 2, y - directionY * length / 2),
			length / 2,
			copyPoints=False,
			stroke=stroke,
			fill=fill
		), )


@export
class BarMarker(Marker):
	"""
	A bar across the line at its end point, like at the ends of a dimension line.

	The bar has no length.
	"""

	_ACCEPTS_ZERO: ClassVar[bool] = True  #: The bar has no length.

	def __init__(
		self,
		width:  float = 8,
		*,
		stroke: Nullable[Stroke] = None
	) -> None:
		"""
		Initializes a bar from its width.

		:param width:       Optional, width of the bar across the line. Default: ``8``.
		:param stroke:      Optional, style of the bar. Default: ``None``, solid in the width and color of the line.
		:raises ValueError: If parameter 'width' is None.
		:raises TypeError:  If parameter 'width' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'width' is negative.
		:raises ValueError: If parameter 'width' isn't finite.
		:raises TypeError:  If parameter 'stroke' is not of type :class:`Stroke`.
		"""
		super().__init__(0, width, False, stroke=stroke)

	def _CreateShapes(
		self,
		x:          float,
		y:          float,
		directionX: float,
		directionY: float,
		length:     float,
		stroke:     Stroke,
		fill:       Nullable[Fill]
	) -> tuple[LineSegment2D[float]]:
		"""
		Create the bar.

		:param x:          X-coordinate of the marker's front.
		:param y:          Y-coordinate of the marker's front.
		:param directionX: X-component of the unit vector pointing from the marker's rear to its front.
		:param directionY: Y-component of the unit vector pointing from the marker's rear to its front.
		:param length:     Length of the marker, ``0``.
		:param stroke:     Style of the bar.
		:param fill:       ``None``, as the marker has no area.
		:returns:          A tuple containing the new line segment.
		"""
		halfWidth = self._width / 2
		return (LineSegment2D(
			Point2D(x - directionY * halfWidth, y + directionX * halfWidth),
			Point2D(x + directionY * halfWidth, y - directionX * halfWidth),
			copyPoints=False,
			stroke=stroke
		), )


@export
class CrossMarker(Marker):
	"""
	A cross on the line right before its end point, up to which the line is drawn.

	UML marks an end, which can't be navigated to, with one.
	"""

	_SHORTENS_LINE: ClassVar[bool] = False  #: The line runs through the cross to its end point.

	def __init__(
		self,
		length: float = 6,
		width:  float = 6,
		*,
		stroke: Nullable[Stroke] = None
	) -> None:
		"""
		Initializes a cross from its size and style.

		:param length:      Optional, length of the cross along the line. Default: ``6``.
		:param width:       Optional, width of the cross across the line. Default: ``6``.
		:param stroke:      Optional, style of the two strokes. Default: ``None``, solid in the width and color of the line.
		:raises ValueError: If parameter 'length' is None.
		:raises TypeError:  If parameter 'length' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'length' isn't positive.
		:raises ValueError: If parameter 'length' isn't finite.
		:raises ValueError: If parameter 'width' is None.
		:raises TypeError:  If parameter 'width' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'width' isn't positive.
		:raises ValueError: If parameter 'width' isn't finite.
		:raises TypeError:  If parameter 'stroke' is not of type :class:`Stroke`.
		"""
		super().__init__(length, width, False, stroke=stroke)

	def _Overhang(self, strokeWidth: float) -> float:
		"""
		Return how far the marker's outline reaches beyond the marker's front.

		:param strokeWidth: Width of the line's stroke.
		:returns:           ``0``, because the line is drawn up to its end point between the cross' strokes.
		"""
		return 0

	def _CreateShapes(
		self,
		x:          float,
		y:          float,
		directionX: float,
		directionY: float,
		length:     float,
		stroke:     Stroke,
		fill:       Nullable[Fill]
	) -> tuple[LineSegment2D[float], LineSegment2D[float]]:
		"""
		Create the strokes of the cross.

		:param x:          X-coordinate of the line's end point.
		:param y:          Y-coordinate of the line's end point.
		:param directionX: X-component of the unit vector pointing from the marker's rear to its front.
		:param directionY: Y-component of the unit vector pointing from the marker's rear to its front.
		:param length:     Length of the marker, at most :attr:`Length`.
		:param stroke:     Style of the two strokes.
		:param fill:       ``None``, as the marker has no area.
		:returns:          A tuple containing the two new line segments.
		"""
		baseX = x - directionX * length
		baseY = y - directionY * length
		sideX = directionY * self._width / 2
		sideY = directionX * self._width / 2
		return (
			LineSegment2D(
				Point2D(baseX - sideX, baseY + sideY), Point2D(x + sideX, y - sideY), copyPoints=False, stroke=stroke
			),
			LineSegment2D(
				Point2D(baseX + sideX, baseY - sideY), Point2D(x - sideX, y + sideY), copyPoints=False, stroke=stroke
			)
		)


@export
class ShapeMarker(Marker):
	"""
	A marker drawing any shape, or a group combining several shapes.

	The shape's coordinates are relative to the line's end point: the x-axis points out of the line, so the line comes
	from the negative side, and the y-axis points to the left, seen along the line with the y-axis up. The marker holds a
	copy of the shape, and draws a further copy at each line end. If a line is mirrored, its marker's shape is mirrored
	too.

	The shape keeps its size and its own stroke and fill; the line's stroke isn't applied to it. A shape without a style
	isn't seen.
	"""

	_ACCEPTS_ZERO: ClassVar[bool] = True  #: The line can be drawn up to its end point.

	_shape: Union[Shapes.Shape[float], Group2D[float]]  #: The shape or group drawn at the line's end.

	def __init__(self, shape: Union[Shapes.Shape[float], Group2D[float]], length: float = 0) -> None:
		"""
		Initializes a marker from a shape or group.

		:param shape:       The shape or group, which is copied.
		:param length:      Optional, length of the line's end covered by the shape: the line is drawn up to this distance
		                    from its end point. Default: ``0``, the line is drawn up to its end point.
		:raises ValueError: If parameter 'shape' is None.
		:raises TypeError:  If parameter 'shape' is not of type :class:`~pyTooling.Cartesian2D.Shapes.Shape` or
		                    :class:`~pyTooling.Cartesian2D.Groups.Group2D`.
		:raises ValueError: If parameter 'length' is None.
		:raises TypeError:  If parameter 'length' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'length' is negative.
		:raises ValueError: If parameter 'length' isn't finite.
		"""
		if shape is None:
			raise ValueError("Parameter 'shape' is None.")
		elif not isinstance(shape, (Shapes.Shape, Group2D)):
			ex = TypeError("Parameter 'shape' is not of type 'Shape' or 'Group2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(shape)}'.")
			raise ex

		super().__init__(length, shape.DecoratedBoundingBox.Height, False)

		self._shape = shape.Copy()

	@readonly
	def Shape(self) -> Union[Shapes.Shape[float], Group2D[float]]:
		"""
		Read-only property to return a copy of the shape or group drawn at the line's end (:attr:`_shape`).

		:returns: A new shape or group without parent.
		"""
		return self._shape.Copy()

	def _Overhang(self, strokeWidth: float) -> float:
		"""
		Return how far the marker's outline reaches beyond the marker's front.

		:param strokeWidth: Width of the line's stroke.
		:returns:           ``0``, because the shape is drawn where its coordinates are.
		"""
		return 0

	def _Mirrored(self) -> Self:
		"""
		Create the marker of a mirrored line, whose shape is mirrored at the line.

		:returns: A new marker.
		"""
		shape = self._shape.Copy()
		shape._MirrorY(0)
		return self.__class__(shape, self._length)

	def _CreateShapes(
		self,
		x:          float,
		y:          float,
		directionX: float,
		directionY: float,
		length:     float,
		stroke:     Stroke,
		fill:       Nullable[Fill]
	) -> tuple[Union[Shapes.Shape[float], Group2D[float]]]:
		"""
		Create a copy of the shape, turned in the direction of the line and moved to its end point.

		:param x:          X-coordinate of the line's end point.
		:param y:          Y-coordinate of the line's end point.
		:param directionX: X-component of the unit vector pointing from the marker's rear to its front.
		:param directionY: Y-component of the unit vector pointing from the marker's rear to its front.
		:param length:     Length of the line's end covered by the shape; the shape keeps its size.
		:param stroke:     Stroke of the line, which isn't applied to the shape.
		:param fill:       ``None``, as the shape has its own fill.
		:returns:          A tuple containing the new shape or group.
		"""
		shape = self._shape.Copy()
		shape._Rotate(degrees(atan2(directionY, directionX)))
		shape._Move(Offset2D(x, y))
		return (shape, )

	def __eq__(self, other: Any) -> bool:
		"""
		Compare two line markers for equality.

		:param other:      Operand to compare against.
		:returns:          ``True``, if both markers draw the same shape object and cover the same length of the line.
		:raises TypeError: If the second operand is not of type :class:`Marker`.
		"""
		return super().__eq__(other) and self._shape is other._shape

	def __hash__(self) -> int:
		"""
		Returns a hash of the marker's class, size and shape object, so equal markers have the same hash.

		:returns: The hash value.
		"""
		return hash((super().__hash__(), id(self._shape)))

	def __repr__(self) -> str:
		"""
		Returns the marker's string representation.

		:returns: The string representation of the marker, its shape and the covered length.
		"""
		return f"{self.__class__.__name__}({self._shape!r}, length={self._length})"


Shapes.Port._MARKER_TYPE = (Shapes.Shape, Group2D, Marker)


@export
class StrokeMixin(metaclass=ExtendedType, mixin=True, expects=("_strokeMargin", )):
	"""
	Mixin-class for drawable elements with a line or an outline, drawn with a :class:`Stroke`.

	Without a stroke, the element has no line or outline.

	The stroke is part of the element's :attr:`~pyTooling.Cartesian2D.Element2D.DecoratedBoundingBox`.
	"""

	_stroke: Nullable[Stroke]  #: Style of the line or outline, or ``None`` for no outline.

	def __init__(self, *, stroke: Nullable[Stroke] = None) -> None:
		"""
		Initializes the style of the line or outline.

		:param stroke:     Optional, style of the line or outline. Default: ``None``, no outline.
		:raises TypeError: If parameter 'stroke' is not of type :class:`Stroke`.
		"""
		if stroke is not None and not isinstance(stroke, Stroke):
			ex = TypeError("Parameter 'stroke' is not of type 'Stroke'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(stroke)}'.")
			raise ex

		self._stroke =       stroke
		self._strokeMargin = 0 if stroke is None else stroke._width / 2

	@property
	def Stroke(self) -> Nullable[Stroke]:
		"""
		Property to access the style of the line or outline (:attr:`_stroke`).

		Assigning ``None`` removes the outline.

		:returns:          The stroke, or ``None``, if the element has no outline.
		:raises TypeError: If an assigned value is not of type :class:`Stroke`.
		"""
		return self._stroke

	@Stroke.setter
	def Stroke(self, stroke: Nullable[Stroke]) -> None:
		if stroke is not None and not isinstance(stroke, Stroke):
			ex = TypeError("Parameter 'stroke' is not of type 'Stroke'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(stroke)}'.")
			raise ex

		self._stroke =       stroke
		self._strokeMargin = 0 if stroke is None else stroke._width / 2


@export
class StyleMixin(StrokeMixin, mixin=True):
	"""
	Mixin-class for drawable elements with an area, drawn with an outline (:class:`Stroke`) and a :class:`Fill`.

	Without a fill, the area is transparent.
	"""

	_fill: Nullable[Fill]  #: Style of the area, or ``None`` for a transparent area.

	def __init__(self, *, stroke: Nullable[Stroke] = None, fill: Nullable[Fill] = None) -> None:
		"""
		Initializes the styles of the outline and the area.

		:param stroke:     Optional, style of the outline. Default: ``None``, no outline.
		:param fill:       Optional, style of the area. Default: ``None``, transparent.
		:raises TypeError: If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError: If parameter 'fill' is not of type :class:`Fill`.
		"""
		StrokeMixin.__init__(self, stroke=stroke)

		if fill is not None and not isinstance(fill, Fill):
			ex = TypeError("Parameter 'fill' is not of type 'Fill'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fill)}'.")
			raise ex

		self._fill = fill

	@property
	def Fill(self) -> Nullable[Fill]:
		"""
		Property to access the style of the area (:attr:`_fill`).

		Assigning ``None`` makes the area transparent.

		:returns:          The fill, or ``None``, if the area is transparent.
		:raises TypeError: If an assigned value is not of type :class:`Fill`.
		"""
		return self._fill

	@Fill.setter
	def Fill(self, fill: Nullable[Fill]) -> None:
		if fill is not None and not isinstance(fill, Fill):
			ex = TypeError("Parameter 'fill' is not of type 'Fill'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fill)}'.")
			raise ex

		self._fill = fill


@export
class LineMarkersMixin(metaclass=ExtendedType, mixin=True, expects=("_stroke", "_parent", "_OpenSegments")):
	"""
	Mixin-class for drawable lines, which can have a :class:`Marker` at their start and at their end.

	The markers are drawn with the line's :class:`Stroke`; without a stroke, neither the line nor its markers are drawn.
	They follow every change of the line and its stroke, and are part of the line's
	:attr:`~pyTooling.Cartesian2D.Element2D.DecoratedBoundingBox`. The line's geometry isn't changed by a marker: its
	start and end point, its length and its :attr:`~pyTooling.Cartesian2D.Element2D.BoundingBox` stay the same.

	A closed line has no ends, so it has no markers.
	"""

	_startMarker: Nullable[Marker]  #: Marker at the start of the line, or ``None``.
	_endMarker:   Nullable[Marker]  #: Marker at the end of the line, or ``None``.

	def __init__(
		self,
		*,
		startMarker: Nullable[Marker] = None,
		endMarker:   Nullable[Marker] = None
	) -> None:
		"""
		Initializes the markers of the line.

		:param startMarker: Optional, marker at the start of the line. Default: ``None``, no marker.
		:param endMarker:   Optional, marker at the end of the line. Default: ``None``, no marker.
		:raises TypeError:  If parameter 'startMarker' is not of type :class:`Marker`.
		:raises ValueError: If parameter 'startMarker' is given, while the line is closed.
		:raises TypeError:  If parameter 'endMarker' is not of type :class:`Marker`.
		:raises ValueError: If parameter 'endMarker' is given, while the line is closed.
		"""
		for name, marker in (
			("startMarker", startMarker),
			("endMarker",   endMarker)
		):
			if marker is not None:
				if not isinstance(marker, Marker):
					ex = TypeError(f"Parameter '{name}' is not of type 'Marker'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(marker)}'.")
					raise ex
				elif len(self._OpenSegments()) == 0:
					ex = ValueError(f"Parameter '{name}' is given, while the line is closed.")
					ex.add_note("A closed line has no ends.")
					raise ex

		self._startMarker = startMarker
		self._endMarker =   endMarker

	@property
	def StartMarker(self) -> Nullable[Marker]:
		"""
		Property to access the marker at the start of the line (:attr:`_startMarker`).

		Assigning ``None`` removes the marker.

		:returns:           The marker, or ``None``, if the line's start has no marker.
		:raises TypeError:  If an assigned value is not of type :class:`Marker`.
		:raises ValueError: If a marker is assigned, while the line is closed.
		"""
		return self._startMarker

	@StartMarker.setter
	def StartMarker(self, startMarker: Nullable[Marker]) -> None:
		if startMarker is not None:
			if not isinstance(startMarker, Marker):
				ex = TypeError("Parameter 'startMarker' is not of type 'Marker'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(startMarker)}'.")
				raise ex
			elif len(self._OpenSegments()) == 0:
				ex = ValueError("Parameter 'startMarker' is given, while the line is closed.")
				ex.add_note("A closed line has no ends.")
				raise ex

		self._startMarker = startMarker

	@property
	def EndMarker(self) -> Nullable[Marker]:
		"""
		Property to access the marker at the end of the line (:attr:`_endMarker`).

		Assigning ``None`` removes the marker.

		:returns:           The marker, or ``None``, if the line's end has no marker.
		:raises TypeError:  If an assigned value is not of type :class:`Marker`.
		:raises ValueError: If a marker is assigned, while the line is closed.
		"""
		return self._endMarker

	@EndMarker.setter
	def EndMarker(self, endMarker: Nullable[Marker]) -> None:
		if endMarker is not None:
			if not isinstance(endMarker, Marker):
				ex = TypeError("Parameter 'endMarker' is not of type 'Marker'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(endMarker)}'.")
				raise ex
			elif len(self._OpenSegments()) == 0:
				ex = ValueError("Parameter 'endMarker' is given, while the line is closed.")
				ex.add_note("A closed line has no ends.")
				raise ex

		self._endMarker = endMarker

	def _HasMarkers(self) -> bool:
		"""
		Return whether a marker is drawn at an end of the line.

		:returns: ``True``, if the line has a stroke and a marker.
		"""
		return self._stroke is not None and (self._startMarker is not None or self._endMarker is not None)

	def _DrawnParts(self) -> tuple[Nullable[Path[float]], tuple[Union[Shapes.Shape[float], Segment2D[float]], ...]]:
		"""
		Create the parts a line with a marker is drawn as.

		The parts are in the line's frame: their parent is the line's parent, which doesn't know them. A segment at an end,
		which has no length besides a rounding error, is left out, because it has no direction.

		:returns: A 2-tuple consisting of:

		          * The new path drawing the line between the rears of its markers, or ``None``, if the markers cover the
		            whole line or the line has no length.
		          * The shapes of the markers, those of the start marker first. The inner tuple is empty, if the line has no
		            length.
		"""
		segments = self._OpenSegments()
		lengths =  [segment.Length for segment in segments]
		shortest = 1e-9 * sum(lengths)
		indices =  [index for index, length in enumerate(lengths) if length > shortest]
		if len(indices) == 0:
			return None, ()

		first =       indices[0]
		last =        indices[-1]
		startMarker = self._startMarker
		endMarker =   self._endMarker
		startLength = 0 if startMarker is None else startMarker._length + startMarker._OverhangAt(self._stroke)
		endLength =   0 if endMarker is None else endMarker._length + endMarker._OverhangAt(self._stroke)
		if first == last and startLength + endLength > lengths[first]:
			ratio = lengths[first] / (startLength + endLength)
			startLength *= ratio
			endLength *= ratio
		else:
			startLength = min(startLength, lengths[first])
			endLength =   min(endLength, lengths[last])

		lineEnd = lengths[last] - endLength
		shapes =  []
		cuts =    []
		for marker, segment, tip, length, tipDistance, rearDistance, sign in (
			(startMarker, segments[first], segments[first]._start, lengths[first], 0,             startLength, -1),
			(endMarker,   segments[last],  segments[last]._end,    lengths[last],  lengths[last], lineEnd,      1)
		):
			cut = 0
			if marker is not None:
				rear, _ = segment._PointAndDirectionAt(rearDistance, length)
				x =    tip._x - rear._x
				y =    tip._y - rear._y
				size = hypot(x, y)
				if size > shortest:
					x /= size
					y /= size
				else:
					# The rear is at the front, like of a shape on the line, or on a closed curve shorter than the marker.
					_, direction = segment._PointAndDirectionAt(tipDistance, length)
					x =    sign * direction._xOffset
					y =    sign * direction._yOffset
					size = abs(tipDistance - rearDistance)

				overhang = marker._OverhangAt(self._stroke)
				if size > 0:
					overhang *= size / (marker._length + overhang)

				shapes.extend(marker._Draw(
					tip._x - x * overhang, tip._y - y * overhang, x, y, size - overhang, self._stroke
				))
				cut = abs(tipDistance - rearDistance) if marker._SHORTENS_LINE else overhang

			cuts.append(cut)

		startCut, endCut = cuts

		parts = []
		for index in range(first, last + 1):
			length = lengths[index]
			start =  startCut if index == first else 0
			end =    length - endCut if index == last else length
			if end - start > 1e-9 * length:
				parts.append(segments[index]._Part(start, end, length))

		line = None if len(parts) == 0 else Path(parts, stroke=self._stroke)
		for element in shapes if line is None else (line, *shapes):
			element._parent = self._parent

		return line, tuple(shapes)

	def _MirrorLineMarkers(self) -> None:
		"""
		Mirror the line's markers, as the line is mirrored (inplace).

		A marker, which is symmetric about the line, stays the same.
		"""
		if self._startMarker is not None:
			self._startMarker = self._startMarker._Mirrored()

		if self._endMarker is not None:
			self._endMarker = self._endMarker._Mirrored()

	def _UniteLineMarkerBoxes(self, box: BoundingBox2D, sine: float, cosine: float) -> BoundingBox2D:
		"""
		Unite a new bounding box with the boxes of the line's markers rotated about the line's frame's origin (inplace).

		:param box:    A new bounding box of the rotated line, in the line's frame.
		:param sine:   Sine of the angle, counterclockwise with the y-axis up.
		:param cosine: Cosine of the angle.
		:returns:      The bounding box, enlarged by the rotated markers' boxes.
		"""
		if self._HasMarkers():
			for shape in self._DrawnParts()[1]:
				box |= shape._RotatedDecoratedBoundingBox(sine, cosine)

		return box


@export
class LineSegment2D(Cartesian2D.LineSegment2D[Coordinate], StrokeMixin, LineMarkersMixin, Generic[Coordinate]):
	"""
	A drawable line segment: a :class:`pyTooling.Cartesian2D.LineSegment2D` drawn with a :class:`Stroke`.

	A line has no area, so it has no fill.

	The start and the end can have a marker (:class:`LineMarkersMixin`).
	"""

	def __init__(
		self,
		start:         Point2D[Coordinate],
		end:           Point2D[Coordinate],
		*,
		copyPoints:    bool = True,
		stroke:        Nullable[Stroke] = None,
		startMarker:   Nullable[Marker] = None,
		endMarker:     Nullable[Marker] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable line segment from its start and end point and its style.

		:param start:                Start point of the line segment.
		:param end:                  End point of the line segment.
		:param copyPoints:           Optional, if ``True``, the given points are copied instead of referenced. Default:
		                             ``True``.
		:param stroke:               Optional, style of the line. Default: ``None``, no line.
		:param startMarker:          Optional, marker at the start of the line segment. Default: ``None``, no marker.
		:param endMarker:            Optional, marker at the end of the line segment. Default: ``None``, no marker.
		:param value:                Optional, value of the line segment. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the line segment is added to. Default: ``None``, no
		                             parent.
		:raises ValueError:          If parameter 'start' is None.
		:raises TypeError:           If parameter 'start' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'start' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'end' is None.
		:raises TypeError:           If parameter 'end' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises DuplicatePointError: If parameter 'end' is the same point as parameter 'start', while 'copyPoints' is
		                             ``False``. |br|
		                             Use ``copyPoints=True`` to copy the points.
		:raises AlreadyOwnedError:   If parameter 'end' is owned by another element, while 'copyPoints' is ``False``. |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'startMarker' is not of type :class:`Marker`.
		:raises TypeError:           If parameter 'endMarker' is not of type :class:`Marker`.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			start,
			end,
			copyPoints=copyPoints,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)

		try:
			StrokeMixin.__init__(self, stroke=stroke)
			LineMarkersMixin.__init__(self, startMarker=startMarker, endMarker=endMarker)
		except TypeError:
			self._start._parent = None
			self._end._parent =   None

			raise

		self.Parent = parent

	@InheritDocString(LineMarkersMixin)
	def _UniteLineMarkerBoxes(self, box: BoundingBox2D, sine: float, cosine: float) -> BoundingBox2D:
		return LineMarkersMixin._UniteLineMarkerBoxes(self, box, sine, cosine)

	@InheritDocString(LineMarkersMixin)
	def _MirrorLineMarkers(self) -> None:
		LineMarkersMixin._MirrorLineMarkers(self)

	def Copy(self) -> Self:
		"""
		Create a new drawable line segment as a copy of this line segment.

		The copy holds copies of the start and end point, and the same stroke and markers. It references the same
		:attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this line segment.
		"""
		return self.__class__(
			self._start,
			self._end,
			stroke=self._stroke,
			startMarker=self._startMarker,
			endMarker=self._endMarker,
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this line segment for :func:`copy.deepcopy`.

		The copy holds copies of the start and end point, and the same stroke and markers. It holds deep copies of the
		:attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this line segment.
		"""
		return self.__class__(
			self._start,
			self._end,
			stroke=self._stroke,
			startMarker=self._startMarker,
			endMarker=self._endMarker,
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


LineSegment2D._PARENT_TYPE = (Group2D, Canvas2D)


@export
class ArcSegment2D(Cartesian2D.ArcSegment2D[Coordinate], StrokeMixin, LineMarkersMixin, Generic[Coordinate]):
	"""
	A drawable arc segment: a :class:`pyTooling.Cartesian2D.ArcSegment2D` drawn with a :class:`Stroke`.

	An arc has no area, so it has no fill.

	The start and the end can have a marker (:class:`LineMarkersMixin`).
	"""

	def __init__(
		self,
		start:         Point2D[Coordinate],
		end:           Point2D[Coordinate],
		*,
		center:        Nullable[Point2D[Coordinate]] = None,
		direction:     Nullable[SweepDirection] = None,
		arcPoint:      Nullable[Point2D[Coordinate]] = None,
		chordPosition: Nullable[float] = None,
		height:        Nullable[Coordinate] = None,
		copyPoints:    bool = True,
		stroke:        Nullable[Stroke] = None,
		startMarker:   Nullable[Marker] = None,
		endMarker:     Nullable[Marker] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable arc segment from its start and end point, one group of parameters for its circle and its
		style.

		Exactly one group of parameters describes the arc's circle, as for a :class:`pyTooling.Cartesian2D.ArcSegment2D`:
		``center`` and ``direction``, or ``arcPoint``, or ``height`` and optionally ``chordPosition``.

		:param start:                Start point of the arc.
		:param end:                  End point of the arc.
		:param center:               Optional, center point of the arc's circle. Default: ``None``.
		:param direction:            Optional, direction, in which the arc sweeps from its start point to its end point.
		                             Default: ``None``.
		:param arcPoint:             Optional, a point of the arc between the start and the end point. Default: ``None``.
		:param chordPosition:        Optional, the root point's position on the chord, as a fraction from 0 (start point)
		                             to 1 (end point). Default: ``None``, which uses ``0.5``, the chord's midpoint.
		:param height:               Optional, the arc's signed distance from the chord at the root point. Default:
		                             ``None``.
		:param copyPoints:           Optional, if ``True``, the given points are copied instead of referenced. Default:
		                             ``True``.
		:param stroke:               Optional, style of the line. Default: ``None``, no line.
		:param startMarker:          Optional, marker at the start of the arc. Default: ``None``, no marker.
		:param endMarker:            Optional, marker at the end of the arc. Default: ``None``, no marker.
		:param value:                Optional, value of the arc. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the arc is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'start' is None.
		:raises TypeError:           If parameter 'start' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'start' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'end' is None.
		:raises TypeError:           If parameter 'end' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises DuplicatePointError: If parameter 'end' is the same point as parameter 'start', while 'copyPoints' is
		                             ``False``. |br|
		                             Use ``copyPoints=True`` to copy the points.
		:raises AlreadyOwnedError:   If parameter 'end' is owned by another element, while 'copyPoints' is ``False``. |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'end' is at the position of parameter 'start'. |br|
		                             An arc needs a chord from the start point to the end point.
		:raises ValueError:          If parameter 'center' is None, while 'direction' is given.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'center' is at the position of parameter 'start'.
		:raises ValueError:          If parameter 'center' has another distance to parameter 'end' than to parameter
		                             'start'.
		:raises ValueError:          If parameter 'direction' is None, while 'center' is given.
		:raises TypeError:           If parameter 'direction' is not of type
		                             :class:`~pyTooling.Cartesian2D.SweepDirection`.
		:raises TypeError:           If parameter 'arcPoint' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'arcPoint' is on the line through parameter 'start' and parameter 'end'.
		:raises TypeError:           If parameter 'chordPosition' is not of type :class:`float`.
		:raises ValueError:          If parameter 'chordPosition' is out of range 0..1.
		:raises ValueError:          If parameter 'height' is None, while 'chordPosition' is given.
		:raises TypeError:           If parameter 'height' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'height' is 0.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'startMarker' is not of type :class:`Marker`.
		:raises TypeError:           If parameter 'endMarker' is not of type :class:`Marker`.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:          If no group of parameters for the circle is given. |br|
		                             Give 'center' and 'direction', or 'arcPoint', or 'height' and optionally
		                             'chordPosition'.
		:raises ValueError:          If parameters of more than one group for the circle are given. |br|
		                             Give 'center' and 'direction', or 'arcPoint', or 'height' and optionally
		                             'chordPosition'.
		"""
		super().__init__(
			start,
			end,
			center=center,
			direction=direction,
			arcPoint=arcPoint,
			chordPosition=chordPosition,
			height=height,
			copyPoints=copyPoints,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)

		try:
			StrokeMixin.__init__(self, stroke=stroke)
			LineMarkersMixin.__init__(self, startMarker=startMarker, endMarker=endMarker)
		except TypeError:
			self._start._parent = None
			self._end._parent =   None

			raise

		self.Parent = parent

	@InheritDocString(LineMarkersMixin)
	def _UniteLineMarkerBoxes(self, box: BoundingBox2D, sine: float, cosine: float) -> BoundingBox2D:
		return LineMarkersMixin._UniteLineMarkerBoxes(self, box, sine, cosine)

	@InheritDocString(LineMarkersMixin)
	def _MirrorLineMarkers(self) -> None:
		LineMarkersMixin._MirrorLineMarkers(self)

	def Copy(self) -> Self:
		"""
		Create a new drawable arc segment as a copy of this arc segment.

		The copy holds copies of the start and end point, has the same chord position and height, and the same stroke and
		markers. It references the same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this arc segment.
		"""
		return self.__class__(
			self._start,
			self._end,
			chordPosition=self._chordPosition,
			height=self.Height,
			stroke=self._stroke,
			startMarker=self._startMarker,
			endMarker=self._endMarker,
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this drawable arc segment for :func:`copy.deepcopy`.

		The copy holds copies of the start and end point, has the same chord position, height, stroke and markers, and deep
		copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this arc segment.
		"""
		return self.__class__(
			self._start,
			self._end,
			chordPosition=self._chordPosition,
			height=self.Height,
			stroke=self._stroke,
			startMarker=self._startMarker,
			endMarker=self._endMarker,
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


ArcSegment2D._PARENT_TYPE = (Group2D, Canvas2D)


@export
class EllipticalArcSegment2D(
	Cartesian2D.EllipticalArcSegment2D[Coordinate],
	StrokeMixin,
	LineMarkersMixin,
	Generic[Coordinate]
):
	"""
	A drawable elliptical arc segment: a :class:`pyTooling.Cartesian2D.EllipticalArcSegment2D` drawn with a
	:class:`Stroke`.

	An arc has no area, so it has no fill.

	The start and the end can have a marker (:class:`LineMarkersMixin`).
	"""

	def __init__(
		self,
		start:          Point2D[Coordinate],
		end:            Point2D[Coordinate],
		center:         Point2D[Coordinate],
		firstRadius:    Coordinate,
		secondRadius:   Coordinate,
		*,
		axisDirection:  Nullable[BaseVector2D[Coordinate]] = None,
		direction:      SweepDirection = SweepDirection.Counterclockwise,
		copyPoints:     bool = True,
		stroke:         Nullable[Stroke] = None,
		startMarker:    Nullable[Marker] = None,
		endMarker:      Nullable[Marker] = None,
		value:          Any = None,
		keyValuePairs:  Nullable[Mapping[Hashable, Any]] = None,
		parent:         Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable elliptical arc segment from its start and end point, its ellipse and its style.

		Both points must lie on the ellipse, as for a :class:`pyTooling.Cartesian2D.EllipticalArcSegment2D`.

		:param start:                Start point of the arc.
		:param end:                  End point of the arc.
		:param center:               Center point of the arc's ellipse.
		:param firstRadius:          Radius of the ellipse along its first axis.
		:param secondRadius:         Radius of the ellipse along its second axis.
		:param axisDirection:        Optional, direction of the first axis. Default: ``None``, the direction ``(1, 0)``.
		:param direction:            Optional, direction, in which the arc sweeps from its start point to its end point.
		                             Default: ``SweepDirection.Counterclockwise``.
		:param copyPoints:           Optional, if ``True``, the given start and end point are copied instead of
		                             referenced. Default: ``True``.
		:param stroke:               Optional, style of the line. Default: ``None``, no line.
		:param startMarker:          Optional, marker at the start of the arc. Default: ``None``, no marker.
		:param endMarker:            Optional, marker at the end of the arc. Default: ``None``, no marker.
		:param value:                Optional, value of the arc. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the arc is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'start' is None.
		:raises TypeError:           If parameter 'start' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'start' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'start' isn't on the ellipse.
		:raises ValueError:          If parameter 'end' is None.
		:raises TypeError:           If parameter 'end' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises DuplicatePointError: If parameter 'end' is the same point as parameter 'start', while 'copyPoints' is
		                             ``False``. |br|
		                             Use ``copyPoints=True`` to copy the points.
		:raises AlreadyOwnedError:   If parameter 'end' is owned by another element, while 'copyPoints' is ``False``. |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'end' is at the position of parameter 'start'. |br|
		                             An arc needs a chord from the start point to the end point.
		:raises ValueError:          If parameter 'end' isn't on the ellipse.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'firstRadius' is None.
		:raises TypeError:           If parameter 'firstRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'firstRadius' isn't positive.
		:raises ValueError:          If parameter 'secondRadius' is None.
		:raises TypeError:           If parameter 'secondRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'secondRadius' isn't positive.
		:raises TypeError:           If parameter 'axisDirection' is not of type
		                             :class:`~pyTooling.Cartesian2D.BaseVector2D`.
		:raises ValueError:          If parameter 'axisDirection' is a zero vector. |br|
		                             An ellipse needs a direction of its first axis.
		:raises ValueError:          If parameter 'direction' is None.
		:raises TypeError:           If parameter 'direction' is not of type
		                             :class:`~pyTooling.Cartesian2D.SweepDirection`.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'startMarker' is not of type :class:`Marker`.
		:raises TypeError:           If parameter 'endMarker' is not of type :class:`Marker`.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			start,
			end,
			center,
			firstRadius,
			secondRadius,
			axisDirection=axisDirection,
			direction=direction,
			copyPoints=copyPoints,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)

		try:
			StrokeMixin.__init__(self, stroke=stroke)
			LineMarkersMixin.__init__(self, startMarker=startMarker, endMarker=endMarker)
		except TypeError:
			self._start._parent = None
			self._end._parent =   None

			raise

		self.Parent = parent

	@classmethod
	def FromAngles(
		cls,
		center:        Point2D[Coordinate],
		firstRadius:   Coordinate,
		secondRadius:  Coordinate,
		startAngle:    Angle,
		sweepAngle:    Angle,
		*,
		axisDirection: Nullable[BaseVector2D[Coordinate]] = None,
		stroke:        Nullable[Stroke] = None,
		startMarker:   Nullable[Marker] = None,
		endMarker:     Nullable[Marker] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> Self:
		"""
		Create a drawable elliptical arc segment from its ellipse, its parametric start and sweep angle and its style.

		The start and end point are computed from the ellipse, as in
		:meth:`pyTooling.Cartesian2D.EllipticalArcSegment2D.FromAngles`. A positive sweep angle runs counterclockwise, a
		negative one clockwise.

		:param center:        Center point of the arc's ellipse.
		:param firstRadius:   Radius of the ellipse along its first axis.
		:param secondRadius:  Radius of the ellipse along its second axis.
		:param startAngle:    Parametric angle of the arc's start point, relative to the first axis.
		:param sweepAngle:    Parametric angle the arc sweeps, positive counterclockwise, negative clockwise.
		:param axisDirection: Optional, direction of the first axis. Default: ``None``, the direction ``(1, 0)``.
		:param stroke:        Optional, style of the line. Default: ``None``, no line.
		:param startMarker:   Optional, marker at the start of the arc. Default: ``None``, no marker.
		:param endMarker:     Optional, marker at the end of the arc. Default: ``None``, no marker.
		:param value:         Optional, value of the arc. Default: ``None``.
		:param keyValuePairs: Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:        Optional, the group or canvas the arc is added to. Default: ``None``, no parent.
		:returns:             A new drawable elliptical arc segment.
		:raises ValueError:   If parameter 'center' is None.
		:raises TypeError:    If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:   If parameter 'firstRadius' is None.
		:raises TypeError:    If parameter 'firstRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:   If parameter 'firstRadius' isn't positive.
		:raises ValueError:   If parameter 'secondRadius' is None.
		:raises TypeError:    If parameter 'secondRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:   If parameter 'secondRadius' isn't positive.
		:raises ValueError:   If parameter 'startAngle' is None.
		:raises TypeError:    If parameter 'startAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:   If parameter 'sweepAngle' is None.
		:raises TypeError:    If parameter 'sweepAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:   If parameter 'sweepAngle' is out of range -360..360 degrees, both excluded.
		:raises ValueError:   If parameter 'sweepAngle' is 0 degrees.
		:raises TypeError:    If parameter 'axisDirection' is not of type :class:`~pyTooling.Cartesian2D.BaseVector2D`.
		:raises ValueError:   If parameter 'axisDirection' is a zero vector. |br|
		                      An ellipse needs a direction of its first axis.
		:raises TypeError:    If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:    If parameter 'startMarker' is not of type :class:`Marker`.
		:raises TypeError:    If parameter 'endMarker' is not of type :class:`Marker`.
		:raises TypeError:    If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:    If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                      :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		segment = super().FromAngles(
			center,
			firstRadius,
			secondRadius,
			startAngle,
			sweepAngle,
			axisDirection=axisDirection,
			value=value,
			keyValuePairs=keyValuePairs
		)
		StrokeMixin.__init__(segment, stroke=stroke)
		LineMarkersMixin.__init__(segment, startMarker=startMarker, endMarker=endMarker)
		segment.Parent = parent

		return segment

	@InheritDocString(LineMarkersMixin)
	def _UniteLineMarkerBoxes(self, box: BoundingBox2D, sine: float, cosine: float) -> BoundingBox2D:
		return LineMarkersMixin._UniteLineMarkerBoxes(self, box, sine, cosine)

	@InheritDocString(LineMarkersMixin)
	def _MirrorLineMarkers(self) -> None:
		LineMarkersMixin._MirrorLineMarkers(self)

	def Copy(self) -> Self:
		"""
		Create a new drawable elliptical arc segment as a copy of this arc segment.

		The copy holds copies of the start and end point, has the same ellipse and sweep direction, and the same stroke and
		markers. It references the same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this arc segment.
		"""
		return self.__class__(
			self._start,
			self._end,
			self._center,
			self._firstRadius,
			self._secondRadius,
			axisDirection=self._axisDirection,
			direction=self._sweepDirection,
			stroke=self._stroke,
			startMarker=self._startMarker,
			endMarker=self._endMarker,
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this drawable elliptical arc segment for :func:`copy.deepcopy`.

		The copy holds copies of the start and end point, has the same ellipse, sweep direction, stroke and markers, and
		deep copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this arc segment.
		"""
		return self.__class__(
			self._start,
			self._end,
			self._center,
			self._firstRadius,
			self._secondRadius,
			axisDirection=self._axisDirection,
			direction=self._sweepDirection,
			stroke=self._stroke,
			startMarker=self._startMarker,
			endMarker=self._endMarker,
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


EllipticalArcSegment2D._PARENT_TYPE = (Group2D, Canvas2D)


@export
class QuadraticBezierSegment2D(
	Cartesian2D.QuadraticBezierSegment2D[Coordinate],
	StrokeMixin,
	LineMarkersMixin,
	Generic[Coordinate]
):
	"""
	A drawable quadratic Bezier curve segment: a :class:`pyTooling.Cartesian2D.QuadraticBezierSegment2D` drawn with a
	:class:`Stroke`.

	A curve has no area, so it has no fill.

	The start and the end can have a marker (:class:`LineMarkersMixin`).
	"""

	def __init__(
		self,
		start:         Point2D[Coordinate],
		controlPoint:  Point2D[Coordinate],
		end:           Point2D[Coordinate],
		*,
		copyPoints:    bool = True,
		stroke:        Nullable[Stroke] = None,
		startMarker:   Nullable[Marker] = None,
		endMarker:     Nullable[Marker] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable quadratic Bezier curve segment from its start point, control point, end point and style.

		:param start:                Start point of the curve.
		:param controlPoint:         Control point of the curve.
		:param end:                  End point of the curve.
		:param copyPoints:           Optional, if ``True``, the given points are copied instead of referenced. Default:
		                             ``True``.
		:param stroke:               Optional, style of the line. Default: ``None``, no line.
		:param startMarker:          Optional, marker at the start of the curve. Default: ``None``, no marker.
		:param endMarker:            Optional, marker at the end of the curve. Default: ``None``, no marker.
		:param value:                Optional, value of the curve. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the curve is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'start' is None.
		:raises TypeError:           If parameter 'start' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'start' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'controlPoint' is None.
		:raises TypeError:           If parameter 'controlPoint' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises DuplicatePointError: If parameter 'controlPoint' is the same point as parameter 'start' or 'end', while
		                             'copyPoints' is ``False``. |br|
		                             Use ``copyPoints=True`` to copy the points.
		:raises AlreadyOwnedError:   If parameter 'controlPoint' is owned by another element, while 'copyPoints' is
		                             ``False``. |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'end' is None.
		:raises TypeError:           If parameter 'end' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises DuplicatePointError: If parameter 'end' is the same point as parameter 'start', while 'copyPoints' is
		                             ``False``. |br|
		                             Use ``copyPoints=True`` to copy the points.
		:raises AlreadyOwnedError:   If parameter 'end' is owned by another element, while 'copyPoints' is ``False``. |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'startMarker' is not of type :class:`Marker`.
		:raises TypeError:           If parameter 'endMarker' is not of type :class:`Marker`.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			start,
			controlPoint,
			end,
			copyPoints=copyPoints,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)

		try:
			StrokeMixin.__init__(self, stroke=stroke)
			LineMarkersMixin.__init__(self, startMarker=startMarker, endMarker=endMarker)
		except TypeError:
			for point in (self._start, *self._controlPoints, self._end):
				point._parent = None

			raise

		self.Parent = parent

	@InheritDocString(LineMarkersMixin)
	def _UniteLineMarkerBoxes(self, box: BoundingBox2D, sine: float, cosine: float) -> BoundingBox2D:
		return LineMarkersMixin._UniteLineMarkerBoxes(self, box, sine, cosine)

	@InheritDocString(LineMarkersMixin)
	def _MirrorLineMarkers(self) -> None:
		LineMarkersMixin._MirrorLineMarkers(self)

	def Copy(self) -> Self:
		"""
		Create a new drawable quadratic Bezier curve segment as a copy of this one.

		The copy holds copies of the start point, control point and end point, and the same stroke and markers. It
		references the same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this quadratic Bezier curve segment.
		"""
		return self.__class__(
			self._start,
			self._controlPoints[0],
			self._end,
			stroke=self._stroke,
			startMarker=self._startMarker,
			endMarker=self._endMarker,
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this drawable quadratic Bezier curve segment for :func:`copy.deepcopy`.

		The copy holds copies of the start point, control point and end point, the same stroke and markers, and deep copies
		of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this quadratic Bezier curve segment.
		"""
		return self.__class__(
			self._start,
			self._controlPoints[0],
			self._end,
			stroke=self._stroke,
			startMarker=self._startMarker,
			endMarker=self._endMarker,
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


QuadraticBezierSegment2D._PARENT_TYPE = (Group2D, Canvas2D)


@export
class CubicBezierSegment2D(
	Cartesian2D.CubicBezierSegment2D[Coordinate],
	StrokeMixin,
	LineMarkersMixin,
	Generic[Coordinate]
):
	"""
	A drawable cubic Bezier curve segment: a :class:`pyTooling.Cartesian2D.CubicBezierSegment2D` drawn with a
	:class:`Stroke`.

	A curve has no area, so it has no fill.

	The start and the end can have a marker (:class:`LineMarkersMixin`).
	"""

	def __init__(
		self,
		start:         Point2D[Coordinate],
		controlPoint1: Point2D[Coordinate],
		controlPoint2: Point2D[Coordinate],
		end:           Point2D[Coordinate],
		*,
		copyPoints:    bool = True,
		stroke:        Nullable[Stroke] = None,
		startMarker:   Nullable[Marker] = None,
		endMarker:     Nullable[Marker] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable cubic Bezier curve segment from its start point, two control points, end point and style.

		:param start:                Start point of the curve.
		:param controlPoint1:        First control point of the curve, next to the start point.
		:param controlPoint2:        Second control point of the curve, next to the end point.
		:param end:                  End point of the curve.
		:param copyPoints:           Optional, if ``True``, the given points are copied instead of referenced. Default:
		                             ``True``.
		:param stroke:               Optional, style of the line. Default: ``None``, no line.
		:param startMarker:          Optional, marker at the start of the curve. Default: ``None``, no marker.
		:param endMarker:            Optional, marker at the end of the curve. Default: ``None``, no marker.
		:param value:                Optional, value of the curve. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the curve is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'start' is None.
		:raises TypeError:           If parameter 'start' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'start' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'controlPoint1' is None.
		:raises TypeError:           If parameter 'controlPoint1' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises DuplicatePointError: If parameter 'controlPoint1' is the same point as parameter 'start' or 'end', while
		                             'copyPoints' is ``False``. |br|
		                             Use ``copyPoints=True`` to copy the points.
		:raises AlreadyOwnedError:   If parameter 'controlPoint1' is owned by another element, while 'copyPoints' is
		                             ``False``. |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'controlPoint2' is None.
		:raises TypeError:           If parameter 'controlPoint2' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises DuplicatePointError: If parameter 'controlPoint2' is the same point as parameter 'start', 'end' or
		                             'controlPoint1', while 'copyPoints' is ``False``. |br|
		                             Use ``copyPoints=True`` to copy the points.
		:raises AlreadyOwnedError:   If parameter 'controlPoint2' is owned by another element, while 'copyPoints' is
		                             ``False``. |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'end' is None.
		:raises TypeError:           If parameter 'end' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises DuplicatePointError: If parameter 'end' is the same point as parameter 'start', while 'copyPoints' is
		                             ``False``. |br|
		                             Use ``copyPoints=True`` to copy the points.
		:raises AlreadyOwnedError:   If parameter 'end' is owned by another element, while 'copyPoints' is ``False``. |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'startMarker' is not of type :class:`Marker`.
		:raises TypeError:           If parameter 'endMarker' is not of type :class:`Marker`.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			start,
			controlPoint1,
			controlPoint2,
			end,
			copyPoints=copyPoints,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)

		try:
			StrokeMixin.__init__(self, stroke=stroke)
			LineMarkersMixin.__init__(self, startMarker=startMarker, endMarker=endMarker)
		except TypeError:
			for point in (self._start, *self._controlPoints, self._end):
				point._parent = None

			raise

		self.Parent = parent

	@InheritDocString(LineMarkersMixin)
	def _UniteLineMarkerBoxes(self, box: BoundingBox2D, sine: float, cosine: float) -> BoundingBox2D:
		return LineMarkersMixin._UniteLineMarkerBoxes(self, box, sine, cosine)

	@InheritDocString(LineMarkersMixin)
	def _MirrorLineMarkers(self) -> None:
		LineMarkersMixin._MirrorLineMarkers(self)

	def Copy(self) -> Self:
		"""
		Create a new drawable cubic Bezier curve segment as a copy of this one.

		The copy holds copies of the start point, both control points and the end point, and the same stroke and markers. It
		references the same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this cubic Bezier curve segment.
		"""
		return self.__class__(
			self._start,
			self._controlPoints[0],
			self._controlPoints[1],
			self._end,
			stroke=self._stroke,
			startMarker=self._startMarker,
			endMarker=self._endMarker,
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this drawable cubic Bezier curve segment for :func:`copy.deepcopy`.

		The copy holds copies of the start point, both control points and the end point, the same stroke and markers, and
		deep copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this cubic Bezier curve segment.
		"""
		return self.__class__(
			self._start,
			self._controlPoints[0],
			self._controlPoints[1],
			self._end,
			stroke=self._stroke,
			startMarker=self._startMarker,
			endMarker=self._endMarker,
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


CubicBezierSegment2D._PARENT_TYPE = (Group2D, Canvas2D)


@export
class Polygon(Shapes.Polygon[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable polygon: a :class:`pyTooling.Cartesian2D.Shapes.Polygon` drawn with an outline and a fill.
	"""

	def __init__(
		self,
		points:        Iterable[Point2D[Coordinate]],
		*,
		copyPoints:    bool = True,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable polygon from its corners and its styles.

		:param points:                 Corners of the polygon.
		:param copyPoints:             Optional, if ``True``, the given points are copied instead of referenced. Default:
		                               ``True``.
		:param stroke:                 Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                   Optional, style of the area. Default: ``None``, transparent.
		:param labels:                 Optional, labels of the polygon. Default: ``None``, no labels.
		:param ports:                  Optional, ports of the polygon. Default: ``None``, no ports.
		:param value:                  Optional, value of the polygon. Default: ``None``.
		:param keyValuePairs:          Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:                 Optional, the group or canvas the polygon is added to. Default: ``None``, no parent.
		:raises ValueError:            If parameter 'points' is None.
		:raises TypeError:             If parameter 'points' is not iterable.
		:raises ValueError:            If an element of parameter 'points' is None.
		:raises TypeError:             If an element of parameter 'points' is not of type
		                               :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:     If an element of parameter 'points' is owned by another element, while
		                               'copyPoints' is ``False``. |br|
		                               Use ``copyPoints=True`` to copy the point.
		:raises DuplicatePointError:   If an element of parameter 'points' is given twice, while 'copyPoints' is
		                               ``False``. |br|
		                               Use ``copyPoints=True`` to copy the points.
		:raises NotEnoughCornersError: If parameter 'points' has fewer than 3 points.
		:raises ValueError:            If parameter 'copyPoints' is None.
		:raises TypeError:             If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:             If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:             If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:             If parameter 'labels' is not iterable.
		:raises ValueError:            If an element of parameter 'labels' is None.
		:raises TypeError:             If an element of parameter 'labels' is not of type
		                               :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:     If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError:   If two elements of parameter 'labels' have the same ID.
		:raises TypeError:             If parameter 'ports' is not iterable.
		:raises ValueError:            If an element of parameter 'ports' is None.
		:raises TypeError:             If an element of parameter 'ports' is not of type
		                               :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:     If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:    If two elements of parameter 'ports' have the same ID.
		:raises TypeError:             If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:             If parameter 'parent' is not of type
		                               :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                               :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			points,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)

		try:
			StyleMixin.__init__(self, stroke=stroke, fill=fill)
		except TypeError:
			for point in self._points:
				point._parent = None

			raise

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new drawable polygon as a copy of this polygon.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. It references the same
		:attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this polygon.
		"""
		return self.__class__(
			self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this polygon for :func:`copy.deepcopy`.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. It holds deep copies of
		the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this polygon.
		"""
		return self.__class__(
			self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class Triangle(Shapes.Triangle[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable triangle: a :class:`pyTooling.Cartesian2D.Shapes.Triangle` drawn with an outline and a fill.
	"""

	def __init__(
		self,
		p0:            Point2D[Coordinate],
		p1:            Point2D[Coordinate],
		p2:            Point2D[Coordinate],
		*,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable triangle with 3 corners and its styles.

		:param p0:                   First corner.
		:param p1:                   Second corner.
		:param p2:                   Third corner.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the triangle. Default: ``None``, no labels.
		:param ports:                Optional, ports of the triangle. Default: ``None``, no ports.
		:param value:                Optional, value of the triangle. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the triangle is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'p0' is None.
		:raises TypeError:           If parameter 'p0' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p1' is None.
		:raises TypeError:           If parameter 'p1' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p2' is None.
		:raises TypeError:           If parameter 'p2' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises CrossingEdgesError:  If two edges have a point in common, which isn't their shared corner. |br|
		                             This happens, if the three corners are on one line.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			p0,
			p1,
			p2,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)
		StyleMixin.__init__(self, stroke=stroke, fill=fill)

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new drawable triangle as a copy of this triangle.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. It references the same
		:attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this triangle.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this triangle for :func:`copy.deepcopy`.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. It holds deep copies of
		the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this triangle.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class RightTriangle(Shapes.RightTriangle[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable right triangle: a :class:`pyTooling.Cartesian2D.Shapes.RightTriangle` drawn with an outline and a fill.
	"""

	def __init__(
		self,
		p0:            Point2D[Coordinate],
		p1:            Point2D[Coordinate],
		p2:            Point2D[Coordinate],
		*,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable right triangle with 3 corners and its styles.

		:param p0:                   First corner.
		:param p1:                   Second corner.
		:param p2:                   Third corner.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the triangle. Default: ``None``, no labels.
		:param ports:                Optional, ports of the triangle. Default: ``None``, no ports.
		:param value:                Optional, value of the triangle. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the triangle is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'p0' is None.
		:raises TypeError:           If parameter 'p0' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p1' is None.
		:raises TypeError:           If parameter 'p1' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p2' is None.
		:raises TypeError:           If parameter 'p2' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises CrossingEdgesError:  If two edges have a point in common, which isn't their shared corner. |br|
		                             This happens, if the three corners are on one line.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:          If no inner angle is 90 |degree|.
		"""
		super().__init__(
			p0,
			p1,
			p2,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)
		StyleMixin.__init__(self, stroke=stroke, fill=fill)

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new drawable right triangle as a copy of this right triangle.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. Its corners are checked
		again. It references the same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this right triangle.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this right triangle for :func:`copy.deepcopy`.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. Its corners are checked
		again. It holds deep copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this right triangle.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class IsoscelesTriangle(Shapes.IsoscelesTriangle[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable isosceles triangle: a :class:`pyTooling.Cartesian2D.Shapes.IsoscelesTriangle` drawn with an outline and a
	fill.
	"""

	def __init__(
		self,
		p0:            Point2D[Coordinate],
		p1:            Point2D[Coordinate],
		p2:            Point2D[Coordinate],
		*,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes an drawable isosceles triangle with 3 corners and its styles.

		:param p0:                   First corner.
		:param p1:                   Second corner.
		:param p2:                   Third corner.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the triangle. Default: ``None``, no labels.
		:param ports:                Optional, ports of the triangle. Default: ``None``, no ports.
		:param value:                Optional, value of the triangle. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the triangle is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'p0' is None.
		:raises TypeError:           If parameter 'p0' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p1' is None.
		:raises TypeError:           If parameter 'p1' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p2' is None.
		:raises TypeError:           If parameter 'p2' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises CrossingEdgesError:  If two edges have a point in common, which isn't their shared corner. |br|
		                             This happens, if the three corners are on one line.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:          If no two edges have the same length.
		"""
		super().__init__(
			p0,
			p1,
			p2,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)
		StyleMixin.__init__(self, stroke=stroke, fill=fill)

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new drawable isosceles triangle as a copy of this isosceles triangle.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. Its corners are checked
		again. It references the same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this isosceles triangle.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this isosceles triangle for :func:`copy.deepcopy`.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. Its corners are checked
		again. It holds deep copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this isosceles triangle.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class EquilateralTriangle(Shapes.EquilateralTriangle[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable equilateral triangle: a :class:`pyTooling.Cartesian2D.Shapes.EquilateralTriangle` drawn with an outline
	and a fill.
	"""

	def __init__(
		self,
		p0:            Point2D[Coordinate],
		p1:            Point2D[Coordinate],
		p2:            Point2D[Coordinate],
		*,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes an drawable equilateral triangle with 3 corners and its styles.

		:param p0:                   First corner.
		:param p1:                   Second corner.
		:param p2:                   Third corner.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the triangle. Default: ``None``, no labels.
		:param ports:                Optional, ports of the triangle. Default: ``None``, no ports.
		:param value:                Optional, value of the triangle. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the triangle is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'p0' is None.
		:raises TypeError:           If parameter 'p0' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p1' is None.
		:raises TypeError:           If parameter 'p1' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p2' is None.
		:raises TypeError:           If parameter 'p2' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises CrossingEdgesError:  If two edges have a point in common, which isn't their shared corner. |br|
		                             This happens, if the three corners are on one line.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:          If no two edges have the same length.
		:raises ValueError:          If the edges have different lengths.
		"""
		super().__init__(
			p0,
			p1,
			p2,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)
		StyleMixin.__init__(self, stroke=stroke, fill=fill)

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new drawable equilateral triangle as a copy of this equilateral triangle.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. Its corners are checked
		again. It references the same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this equilateral triangle.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this equilateral triangle for :func:`copy.deepcopy`.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. Its corners are checked
		again. It holds deep copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this equilateral triangle.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class Trapezium(Shapes.Trapezium[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable trapezium: a :class:`pyTooling.Cartesian2D.Shapes.Trapezium` drawn with an outline and a fill.
	"""

	def __init__(
		self,
		p00:           Point2D[Coordinate],
		p01:           Point2D[Coordinate],
		p11:           Point2D[Coordinate],
		p10:           Point2D[Coordinate],
		*,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable trapezium with 4 corners and its styles.

		:param p00:                  First corner.
		:param p01:                  Second corner.
		:param p11:                  Third corner.
		:param p10:                  Fourth corner.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the trapezium. Default: ``None``, no labels.
		:param ports:                Optional, ports of the trapezium. Default: ``None``, no ports.
		:param value:                Optional, value of the trapezium. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the trapezium is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'p00' is None.
		:raises TypeError:           If parameter 'p00' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p01' is None.
		:raises TypeError:           If parameter 'p01' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p11' is None.
		:raises TypeError:           If parameter 'p11' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p10' is None.
		:raises TypeError:           If parameter 'p10' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			p00,
			p01,
			p11,
			p10,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)
		StyleMixin.__init__(self, stroke=stroke, fill=fill)

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new drawable trapezium as a copy of this trapezium.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. It references the same
		:attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this trapezium.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this trapezium for :func:`copy.deepcopy`.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. It holds deep copies of
		the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this trapezium.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class Parallelogram(Shapes.Parallelogram[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable parallelogram: a :class:`pyTooling.Cartesian2D.Shapes.Parallelogram` drawn with an outline and a fill.
	"""

	def __init__(
		self,
		p00:           Point2D[Coordinate],
		p01:           Point2D[Coordinate],
		p11:           Point2D[Coordinate],
		p10:           Point2D[Coordinate],
		*,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable parallelogram with 4 corners and its styles.

		:param p00:                  First corner.
		:param p01:                  Second corner.
		:param p11:                  Third corner.
		:param p10:                  Fourth corner.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the parallelogram. Default: ``None``, no labels.
		:param ports:                Optional, ports of the parallelogram. Default: ``None``, no ports.
		:param value:                Optional, value of the parallelogram. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the parallelogram is added to. Default: ``None``, no
		                             parent.
		:raises ValueError:          If parameter 'p00' is None.
		:raises TypeError:           If parameter 'p00' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p01' is None.
		:raises TypeError:           If parameter 'p01' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p11' is None.
		:raises TypeError:           If parameter 'p11' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p10' is None.
		:raises TypeError:           If parameter 'p10' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:          If opposite edges have different lengths.
		"""
		super().__init__(
			p00,
			p01,
			p11,
			p10,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)
		StyleMixin.__init__(self, stroke=stroke, fill=fill)

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new drawable parallelogram as a copy of this parallelogram.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. Its corners are checked
		again. It references the same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this parallelogram.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this parallelogram for :func:`copy.deepcopy`.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. Its corners are checked
		again. It holds deep copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this parallelogram.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class Rectangle(Shapes.Rectangle[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable rectangle: a :class:`pyTooling.Cartesian2D.Shapes.Rectangle` drawn with an outline and a fill.
	"""

	def __init__(
		self,
		p00:           Point2D[Coordinate],
		p01:           Point2D[Coordinate],
		p11:           Point2D[Coordinate],
		p10:           Point2D[Coordinate],
		*,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable rectangle with 4 corners and its styles.

		:param p00:                  First corner.
		:param p01:                  Second corner.
		:param p11:                  Third corner.
		:param p10:                  Fourth corner.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the rectangle. Default: ``None``, no labels.
		:param ports:                Optional, ports of the rectangle. Default: ``None``, no ports.
		:param value:                Optional, value of the rectangle. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the rectangle is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'p00' is None.
		:raises TypeError:           If parameter 'p00' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p01' is None.
		:raises TypeError:           If parameter 'p01' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p11' is None.
		:raises TypeError:           If parameter 'p11' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p10' is None.
		:raises TypeError:           If parameter 'p10' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:          If opposite edges have different lengths.
		:raises ValueError:          If two consecutive corners are the same point.
		:raises ValueError:          If an inner angle isn't 90 |degree|.
		"""
		super().__init__(
			p00,
			p01,
			p11,
			p10,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)
		StyleMixin.__init__(self, stroke=stroke, fill=fill)

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new drawable rectangle as a copy of this rectangle.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. Its corners are checked
		again. It references the same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this rectangle.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this rectangle for :func:`copy.deepcopy`.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. Its corners are checked
		again. It holds deep copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this rectangle.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class Square(Shapes.Square[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable square: a :class:`pyTooling.Cartesian2D.Shapes.Square` drawn with an outline and a fill.
	"""

	def __init__(
		self,
		p00:           Point2D[Coordinate],
		p01:           Point2D[Coordinate],
		p11:           Point2D[Coordinate],
		p10:           Point2D[Coordinate],
		*,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable square with 4 corners and its styles.

		:param p00:                  First corner.
		:param p01:                  Second corner.
		:param p11:                  Third corner.
		:param p10:                  Fourth corner.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the square. Default: ``None``, no labels.
		:param ports:                Optional, ports of the square. Default: ``None``, no ports.
		:param value:                Optional, value of the square. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the square is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'p00' is None.
		:raises TypeError:           If parameter 'p00' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p01' is None.
		:raises TypeError:           If parameter 'p01' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p11' is None.
		:raises TypeError:           If parameter 'p11' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p10' is None.
		:raises TypeError:           If parameter 'p10' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:          If opposite edges have different lengths.
		:raises ValueError:          If two consecutive corners are the same point.
		:raises ValueError:          If an inner angle isn't 90 |degree|.
		:raises ValueError:          If the edges have different lengths.
		"""
		super().__init__(
			p00,
			p01,
			p11,
			p10,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)
		StyleMixin.__init__(self, stroke=stroke, fill=fill)

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new drawable square as a copy of this square.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. Its corners are checked
		again. It references the same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this square.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this square for :func:`copy.deepcopy`.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. Its corners are checked
		again. It holds deep copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this square.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class Rhombus(Shapes.Rhombus[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable rhombus: a :class:`pyTooling.Cartesian2D.Shapes.Rhombus` drawn with an outline and a fill.
	"""

	def __init__(
		self,
		p00:           Point2D[Coordinate],
		p01:           Point2D[Coordinate],
		p11:           Point2D[Coordinate],
		p10:           Point2D[Coordinate],
		*,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable rhombus with 4 corners and its styles.

		:param p00:                  First corner.
		:param p01:                  Second corner.
		:param p11:                  Third corner.
		:param p10:                  Fourth corner.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the rhombus. Default: ``None``, no labels.
		:param ports:                Optional, ports of the rhombus. Default: ``None``, no ports.
		:param value:                Optional, value of the rhombus. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the rhombus is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'p00' is None.
		:raises TypeError:           If parameter 'p00' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p01' is None.
		:raises TypeError:           If parameter 'p01' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p11' is None.
		:raises TypeError:           If parameter 'p11' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p10' is None.
		:raises TypeError:           If parameter 'p10' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:          If opposite edges have different lengths.
		:raises ValueError:          If the edges have different lengths.
		"""
		super().__init__(
			p00,
			p01,
			p11,
			p10,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)
		StyleMixin.__init__(self, stroke=stroke, fill=fill)

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new drawable rhombus as a copy of this rhombus.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. Its corners are checked
		again. It references the same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this rhombus.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this rhombus for :func:`copy.deepcopy`.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. Its corners are checked
		again. It holds deep copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this rhombus.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class Kite(Shapes.Kite[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable kite: a :class:`pyTooling.Cartesian2D.Shapes.Kite` drawn with an outline and a fill.
	"""

	def __init__(
		self,
		p0:            Point2D[Coordinate],
		p1:            Point2D[Coordinate],
		p2:            Point2D[Coordinate],
		p3:            Point2D[Coordinate],
		*,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable kite with 4 corners and its styles.

		:param p0:                   First corner.
		:param p1:                   Second corner.
		:param p2:                   Third corner.
		:param p3:                   Fourth corner.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the kite. Default: ``None``, no labels.
		:param ports:                Optional, ports of the kite. Default: ``None``, no ports.
		:param value:                Optional, value of the kite. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the kite is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'p0' is None.
		:raises TypeError:           If parameter 'p0' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p1' is None.
		:raises TypeError:           If parameter 'p1' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p2' is None.
		:raises TypeError:           If parameter 'p2' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p3' is None.
		:raises TypeError:           If parameter 'p3' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:          If no two pairs of adjacent edges have the same length.
		"""
		super().__init__(
			p0,
			p1,
			p2,
			p3,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)
		StyleMixin.__init__(self, stroke=stroke, fill=fill)

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new drawable kite as a copy of this kite.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. Its corners are checked
		again. It references the same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this kite.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this kite for :func:`copy.deepcopy`.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. Its corners are checked
		again. It holds deep copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this kite.
		"""
		return self.__class__(
			*self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class RegularPolygon(Shapes.RegularPolygon[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable regular polygon: a :class:`pyTooling.Cartesian2D.Shapes.RegularPolygon` drawn with an outline and a fill.
	"""

	def __init__(
		self,
		points:        Iterable[Point2D[Coordinate]],
		*,
		copyPoints:    bool = True,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable regular polygon from its corners and its styles.

		:param points:                 Corners of the regular polygon.
		:param copyPoints:             Optional, if ``True``, the given points are copied instead of referenced. Default:
		                               ``True``.
		:param stroke:                 Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                   Optional, style of the area. Default: ``None``, transparent.
		:param labels:                 Optional, labels of the regular polygon. Default: ``None``, no labels.
		:param ports:                  Optional, ports of the regular polygon. Default: ``None``, no ports.
		:param value:                  Optional, value of the regular polygon. Default: ``None``.
		:param keyValuePairs:          Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:                 Optional, the group or canvas the regular polygon is added to. Default: ``None``, no
		                               parent.
		:raises ValueError:            If parameter 'points' is None.
		:raises TypeError:             If parameter 'points' is not iterable.
		:raises ValueError:            If an element of parameter 'points' is None.
		:raises TypeError:             If an element of parameter 'points' is not of type
		                               :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:     If an element of parameter 'points' is owned by another element, while
		                               'copyPoints' is ``False``. |br|
		                               Use ``copyPoints=True`` to copy the point.
		:raises DuplicatePointError:   If an element of parameter 'points' is given twice, while 'copyPoints' is
		                               ``False``. |br|
		                               Use ``copyPoints=True`` to copy the points.
		:raises NotEnoughCornersError: If parameter 'points' has fewer than 3 points.
		:raises CrossingEdgesError:    If two edges have a point in common, which isn't their shared corner.
		:raises ValueError:            If parameter 'copyPoints' is None.
		:raises TypeError:             If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:             If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:             If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:             If parameter 'labels' is not iterable.
		:raises ValueError:            If an element of parameter 'labels' is None.
		:raises TypeError:             If an element of parameter 'labels' is not of type
		                               :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:     If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError:   If two elements of parameter 'labels' have the same ID.
		:raises TypeError:             If parameter 'ports' is not iterable.
		:raises ValueError:            If an element of parameter 'ports' is None.
		:raises TypeError:             If an element of parameter 'ports' is not of type
		                               :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:     If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:    If two elements of parameter 'ports' have the same ID.
		:raises TypeError:             If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:             If parameter 'parent' is not of type
		                               :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                               :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:            If the edges have different lengths.
		:raises ValueError:            If an inner angle isn't the inner angle of a regular polygon.
		"""
		super().__init__(
			points,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)
		try:
			StyleMixin.__init__(self, stroke=stroke, fill=fill)
		except TypeError:
			for point in self._points:
				point._parent = None

			raise

		self.Parent = parent

	@classmethod
	def FromCenter(
		cls,
		center:        Point2D[Coordinate],
		cornerCount:   int,
		circumradius:  Coordinate,
		rotation:      Nullable[Angle] = None,
		*,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> Self:
		"""
		Create a drawable regular polygon from its center, the number of its corners, its circumradius and its styles.

		The first corner is at the circumradius from the center, in the direction of the rotation; the others follow
		counterclockwise (y-axis up), as in :meth:`pyTooling.Cartesian2D.Shapes.RegularPolygon.FromCenter`. Only the
		center's coordinates are used: the regular polygon owns new corners.

		:param center:               Center of the regular polygon.
		:param cornerCount:          Number of corners.
		:param circumradius:         Distance of the corners from the center.
		:param rotation:             Optional, angle of the first corner, counterclockwise from the x-axis (y-axis up).
		                             Default: ``None``, the first corner in the direction of the x-axis.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the regular polygon. Default: ``None``, no labels.
		:param ports:                Optional, ports of the regular polygon. Default: ``None``, no ports.
		:param value:                Optional, value of the regular polygon. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the regular polygon is added to. Default: ``None``, no
		                             parent.
		:returns:                    A new drawable regular polygon.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'cornerCount' is None.
		:raises TypeError:           If parameter 'cornerCount' is not of type :class:`int`.
		:raises ValueError:          If parameter 'cornerCount' is less than 3.
		:raises ValueError:          If parameter 'circumradius' is None.
		:raises TypeError:           If parameter 'circumradius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'circumradius' isn't positive.
		:raises TypeError:           If parameter 'rotation' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type
		                             :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		polygon = super().FromCenter(
			center,
			cornerCount,
			circumradius,
			rotation,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs
		)
		StyleMixin.__init__(polygon, stroke=stroke, fill=fill)
		polygon.Parent = parent

		return polygon

	def Copy(self) -> Self:
		"""
		Create a new drawable regular polygon as a copy of this regular polygon.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. Its corners are checked
		again. It references the same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this regular polygon.
		"""
		return self.__class__(
			self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this regular polygon for :func:`copy.deepcopy`.

		The copy holds copies of the corners, shared by its edges, and the same stroke and fill. Its corners are checked
		again. It holds deep copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this regular polygon.
		"""
		return self.__class__(
			self._points,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class CorneredPolygon(Shapes.CorneredPolygon[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable cornered polygon: a :class:`pyTooling.Cartesian2D.Shapes.CorneredPolygon` drawn with an outline and a
	fill.
	"""

	def __init__(
		self,
		points:        Iterable[Point2D[Coordinate]],
		corners:       Mapping[Nullable[int], Nullable[Corner]],
		*,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable cornered polygon from its corners, a corner form per corner and its styles.

		:param points:                 Corners of the polygon.
		:param corners:                Corner forms by the index of their corner in ``points``, ``0`` for the first
		                               corner. Key ``None`` gives the form of every corner not named, value ``None``
		                               keeps a corner sharp, as does a corner without a form.
		:param stroke:                 Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                   Optional, style of the area. Default: ``None``, transparent.
		:param labels:                 Optional, labels of the cornered polygon. Default: ``None``, no labels.
		:param ports:                  Optional, ports of the cornered polygon. Default: ``None``, no ports.
		:param value:                  Optional, value of the cornered polygon. Default: ``None``.
		:param keyValuePairs:          Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:                 Optional, the group or canvas the cornered polygon is added to. Default: ``None``,
		                               no parent.
		:raises ValueError:            If parameter 'points' is None.
		:raises TypeError:             If parameter 'points' is not iterable.
		:raises ValueError:            If an element of parameter 'points' is None.
		:raises TypeError:             If an element of parameter 'points' is not of type
		                               :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises NotEnoughCornersError: If parameter 'points' has fewer than 3 points.
		:raises CrossingEdgesError:    If two edges have a point in common, which isn't their shared corner.
		:raises ValueError:            If parameter 'corners' is None.
		:raises TypeError:             If parameter 'corners' is not a mapping.
		:raises TypeError:             If a key of parameter 'corners' is not of type :class:`int`.
		:raises ValueError:            If a key of parameter 'corners' is out of range of the corners' indices.
		:raises TypeError:             If a value of parameter 'corners' is not of type
		                               :class:`~pyTooling.Cartesian2D.Corner`.
		:raises TypeError:             If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:             If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:             If parameter 'labels' is not iterable.
		:raises ValueError:            If an element of parameter 'labels' is None.
		:raises TypeError:             If an element of parameter 'labels' is not of type
		                               :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:     If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError:   If two elements of parameter 'labels' have the same ID.
		:raises TypeError:             If parameter 'ports' is not iterable.
		:raises ValueError:            If an element of parameter 'ports' is None.
		:raises TypeError:             If an element of parameter 'ports' is not of type
		                               :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:     If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:    If two elements of parameter 'ports' have the same ID.
		:raises TypeError:             If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:             If parameter 'parent' is not of type
		                               :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                               :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			points,
			corners,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)
		StyleMixin.__init__(self, stroke=stroke, fill=fill)

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new drawable cornered polygon as a copy of this cornered polygon.

		The copy holds copies of the corners, shared by its edges, and the same corner forms, stroke and fill. It
		references the same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this cornered polygon.
		"""
		return self.__class__(
			self._points,
			self._corners,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this cornered polygon for :func:`copy.deepcopy`.

		The copy holds copies of the corners, shared by its edges, and the same corner forms, stroke and fill. It holds
		deep copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this cornered polygon.
		"""
		return self.__class__(
			self._points,
			self._corners,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class Circle(Shapes.Circle[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable circle: a :class:`pyTooling.Cartesian2D.Shapes.Circle` drawn with an outline and a fill.
	"""

	def __init__(
		self,
		center:        Point2D[Coordinate],
		radius:        Coordinate,
		*,
		copyPoints:    bool = True,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable circle by its center, radius and styles.

		:param center:               Center point of the circle.
		:param radius:               Radius of the circle.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the circle. Default: ``None``, no labels.
		:param ports:                Optional, ports of the circle. Default: ``None``, no ports.
		:param value:                Optional, value of the circle. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the circle is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'radius' is None.
		:raises TypeError:           If parameter 'radius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'radius' isn't positive.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			center,
			radius,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)

		try:
			StyleMixin.__init__(self, stroke=stroke, fill=fill)
		except TypeError:
			self._center._parent = None

			raise

		self.Parent = parent

	@classmethod
	def FromPoints(
		cls,
		points:        Iterable[Point2D[Coordinate]],
		*,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> Self:
		"""
		Create a drawable circle with its styles through three or more points.

		The first three points define the circle; every further point must be on it, as in
		:meth:`pyTooling.Cartesian2D.Shapes.Circle.FromPoints`. Only the points' coordinates are used: the circle owns a new
		center point.

		:param points:               Points of the circle.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the circle. Default: ``None``, no labels.
		:param ports:                Optional, ports of the circle. Default: ``None``, no ports.
		:param value:                Optional, value of the circle. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the circle is added to. Default: ``None``, no parent.
		:returns:                    A new drawable circle through the points.
		:raises ValueError:          If parameter 'points' is None.
		:raises TypeError:           If parameter 'points' is not iterable.
		:raises ValueError:          If an element of parameter 'points' is None.
		:raises TypeError:           If an element of parameter 'points' is not of type
		                             :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'points' has fewer than 3 points.
		:raises ValueError:          If two of the first three points of parameter 'points' are at the same position.
		:raises ValueError:          If the first three points of parameter 'points' are on one line.
		:raises ValueError:          If further points of parameter 'points' aren't on the circle through the first three
		                             points.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		circle = super().FromPoints(points, labels=labels, ports=ports, value=value, keyValuePairs=keyValuePairs)
		StyleMixin.__init__(circle, stroke=stroke, fill=fill)
		circle.Parent = parent

		return circle

	@classmethod
	def FromChord(
		cls,
		start:         Point2D[Coordinate],
		end:           Point2D[Coordinate],
		height:        Coordinate,
		chordPosition: float = 0.5,
		*,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> Self:
		"""
		Create a drawable circle with its styles through the end points of a chord and a point at a height over it.

		The height is measured perpendicular to the chord at the root point at the fraction ``chordPosition`` of the chord
		from the start point, as in :meth:`pyTooling.Cartesian2D.Shapes.Circle.FromChord`. Only the points' coordinates are
		used: the circle owns a new center point.

		:param start:                Start point of the chord.
		:param end:                  End point of the chord.
		:param height:               Signed distance of a point of the circle from the chord at the root point.
		:param chordPosition:        Optional, the root point's position on the chord, as a fraction from 0 (start point) to
		                             1 (end point). Default: ``0.5``, the chord's midpoint.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the circle. Default: ``None``, no labels.
		:param ports:                Optional, ports of the circle. Default: ``None``, no ports.
		:param value:                Optional, value of the circle. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the circle is added to. Default: ``None``, no parent.
		:returns:                    A new drawable circle through both end points of the chord.
		:raises ValueError:          If parameter 'start' is None.
		:raises TypeError:           If parameter 'start' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'end' is None.
		:raises TypeError:           If parameter 'end' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'end' is at the position of parameter 'start'.
		:raises ValueError:          If parameter 'height' is None.
		:raises TypeError:           If parameter 'height' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'height' is 0.
		:raises ValueError:          If parameter 'chordPosition' is None.
		:raises TypeError:           If parameter 'chordPosition' is not of type :class:`float`.
		:raises ValueError:          If parameter 'chordPosition' is out of range 0..1.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		circle = super().FromChord(
			start,
			end,
			height,
			chordPosition,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs
		)
		StyleMixin.__init__(circle, stroke=stroke, fill=fill)
		circle.Parent = parent

		return circle

	def Copy(self) -> Self:
		"""
		Create a new drawable circle as a copy of this circle.

		The copy holds a copy of the center point, and the same stroke and fill. It references the same :attr:`Value` and
		holds a shallow copy of the key-value-pairs.

		:returns: Copy of this circle.
		"""
		return self.__class__(
			self._center,
			self._radius,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this circle for :func:`copy.deepcopy`.

		The copy holds a copy of the center point, and the same stroke and fill. It holds deep copies of the
		:attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this circle.
		"""
		return self.__class__(
			self._center,
			self._radius,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class Ellipse(Shapes.Ellipse[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable ellipse: a :class:`pyTooling.Cartesian2D.Shapes.Ellipse` drawn with an outline and a fill.
	"""

	def __init__(
		self,
		center:        Point2D[Coordinate],
		firstRadius:   Coordinate,
		secondRadius:  Coordinate,
		*,
		direction:     Nullable[BaseVector2D[Coordinate]] = None,
		copyPoints:    bool = True,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable ellipse by its center, its two radii, the direction of its first axis and its styles.

		:param center:               Center point of the ellipse.
		:param firstRadius:          Radius of the ellipse along its first axis.
		:param secondRadius:         Radius of the ellipse along its second axis.
		:param direction:            Optional, direction of the first axis. Default: ``None``, the direction ``(1, 0)``.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the ellipse. Default: ``None``, no labels.
		:param ports:                Optional, ports of the ellipse. Default: ``None``, no ports.
		:param value:                Optional, value of the ellipse. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the ellipse is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'firstRadius' is None.
		:raises TypeError:           If parameter 'firstRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'firstRadius' isn't positive.
		:raises ValueError:          If parameter 'secondRadius' is None.
		:raises TypeError:           If parameter 'secondRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'secondRadius' isn't positive.
		:raises TypeError:           If parameter 'direction' is not of type :class:`~pyTooling.Cartesian2D.BaseVector2D`.
		:raises ValueError:          If parameter 'direction' is a zero vector. |br|
		                             An ellipse needs a direction of its first axis.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			center,
			firstRadius,
			secondRadius,
			direction=direction,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)

		try:
			StyleMixin.__init__(self, stroke=stroke, fill=fill)
		except TypeError:
			self._center._parent = None

			raise

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new drawable ellipse as a copy of this ellipse.

		The copy holds a copy of the center point and of the direction, and the same stroke and fill. It references the
		same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this ellipse.
		"""
		return self.__class__(
			self._center,
			self._firstRadius,
			self._secondRadius,
			direction=self._axisDirection,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this ellipse for :func:`copy.deepcopy`.

		The copy holds a copy of the center point and of the direction, and the same stroke and fill. It holds deep
		copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this ellipse.
		"""
		return self.__class__(
			self._center,
			self._firstRadius,
			self._secondRadius,
			direction=self._axisDirection,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class CircularSector(Shapes.CircularSector[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable circular sector: a :class:`pyTooling.Cartesian2D.Shapes.CircularSector` drawn with an outline and a fill.
	"""

	def __init__(
		self,
		center:        Point2D[Coordinate],
		radius:        Coordinate,
		startAngle:    Angle,
		sweepAngle:    Angle,
		*,
		copyPoints:    bool = True,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable circular sector by its center, radius, angles and styles.

		:param center:               Center point of the sector's circle.
		:param radius:               Radius of the sector.
		:param startAngle:           Angle of the first radius, counterclockwise with the y-axis up.
		:param sweepAngle:           Angle from the first to the second radius, counterclockwise.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the sector. Default: ``None``, no labels.
		:param ports:                Optional, ports of the sector. Default: ``None``, no ports.
		:param value:                Optional, value of the sector. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the sector is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'radius' is None.
		:raises TypeError:           If parameter 'radius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'radius' isn't positive.
		:raises ValueError:          If parameter 'startAngle' is None.
		:raises TypeError:           If parameter 'startAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is None.
		:raises TypeError:           If parameter 'sweepAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			center,
			radius,
			startAngle,
			sweepAngle,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)

		try:
			StyleMixin.__init__(self, stroke=stroke, fill=fill)
		except TypeError:
			self._center._parent = None

			raise

		self.Parent = parent

	@classmethod
	def FromPoints(
		cls,
		center:        Point2D[Coordinate],
		start:         Point2D[Coordinate],
		end:           Point2D[Coordinate],
		*,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> Self:
		"""
		Create a drawable circular sector from its center, the end points of its radii and its styles.

		The sector runs counterclockwise from the radius to the start point to the radius to the end point. The start point
		sets the radius and the start angle; the end point must have the start point's distance to the center, as in
		:meth:`pyTooling.Cartesian2D.Shapes.CircularSector.FromPoints`. Only the points' coordinates are used: the sector
		owns a copy of the center.

		:param center:               Center point of the sector's circle.
		:param start:                End point of the first radius, where the arc starts.
		:param end:                  End point of the second radius, where the arc ends.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the sector. Default: ``None``, no labels.
		:param ports:                Optional, ports of the sector. Default: ``None``, no ports.
		:param value:                Optional, value of the sector. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the sector is added to. Default: ``None``, no parent.
		:returns:                    A new drawable circular sector.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'start' is None.
		:raises TypeError:           If parameter 'start' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'start' is at the position of parameter 'center'.
		:raises ValueError:          If parameter 'end' is None.
		:raises TypeError:           If parameter 'end' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'end' is at the position of parameter 'start'.
		:raises ValueError:          If parameter 'end' has another distance to parameter 'center' than parameter 'start'.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		sector = super().FromPoints(
			center,
			start,
			end,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs
		)
		StyleMixin.__init__(sector, stroke=stroke, fill=fill)
		sector.Parent = parent

		return sector

	def Copy(self) -> Self:
		"""
		Create a new drawable circular sector as a copy of this sector.

		The copy holds a copy of the center point, and the same stroke and fill. It references the same :attr:`Value` and
		holds a shallow copy of the key-value-pairs.

		:returns: Copy of this sector.
		"""
		return self.__class__(
			self._center,
			self._radius,
			self.StartAngle,
			self.SweepAngle,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this sector for :func:`copy.deepcopy`.

		The copy holds a copy of the center point, and the same stroke and fill. It holds deep copies of the
		:attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this sector.
		"""
		return self.__class__(
			self._center,
			self._radius,
			self.StartAngle,
			self.SweepAngle,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class CircularSegment(Shapes.CircularSegment[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable circular segment: a :class:`pyTooling.Cartesian2D.Shapes.CircularSegment` drawn with an outline and a fill.
	"""

	def __init__(
		self,
		center:        Point2D[Coordinate],
		radius:        Coordinate,
		startAngle:    Angle,
		sweepAngle:    Angle,
		*,
		copyPoints:    bool = True,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable circular segment by the center and radius of its circle, its angles and styles.

		:param center:               Center point of the segment's circle.
		:param radius:               Radius of the segment's circle.
		:param startAngle:           Angle of the arc's start point, counterclockwise with the y-axis up.
		:param sweepAngle:           Angle the arc sweeps counterclockwise.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the segment. Default: ``None``, no labels.
		:param ports:                Optional, ports of the segment. Default: ``None``, no ports.
		:param value:                Optional, value of the segment. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the segment is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'radius' is None.
		:raises TypeError:           If parameter 'radius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'radius' isn't positive.
		:raises ValueError:          If parameter 'startAngle' is None.
		:raises TypeError:           If parameter 'startAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is None.
		:raises TypeError:           If parameter 'sweepAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			center,
			radius,
			startAngle,
			sweepAngle,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)

		try:
			StyleMixin.__init__(self, stroke=stroke, fill=fill)
		except TypeError:
			self._center._parent = None

			raise

		self.Parent = parent

	@classmethod
	def FromCircle(
		cls,
		circle:        Shapes.Circle[Coordinate],
		chord:         Cartesian2D.LineSegment2D[Coordinate],
		*,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> Self:
		"""
		Create a drawable circular segment with its styles, which a chord cuts off a circle.

		The chord's end points must be on the circle, their distances to the center compared with the radius by
		:func:`math.isclose`. The segment's arc runs counterclockwise from the chord's start point to its end point, as in
		:meth:`pyTooling.Cartesian2D.Shapes.CircularSegment.FromCircle`. Only the coordinates are used: the segment owns a
		copy of the circle's center.

		:param circle:               The circle the segment is cut off.
		:param chord:                The line segment cutting the circle, from the arc's start point to its end point.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the segment. Default: ``None``, no labels.
		:param ports:                Optional, ports of the segment. Default: ``None``, no ports.
		:param value:                Optional, value of the segment. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the segment is added to. Default: ``None``, no parent.
		:returns:                    A new drawable circular segment.
		:raises ValueError:          If parameter 'circle' is None.
		:raises TypeError:           If parameter 'circle' is not of type :class:`~pyTooling.Cartesian2D.Shapes.Circle`.
		:raises ValueError:          If parameter 'chord' is None.
		:raises TypeError:           If parameter 'chord' is not of type :class:`~pyTooling.Cartesian2D.LineSegment2D`.
		:raises NotInSameFrameError: If parameter 'chord' is in another frame than parameter 'circle'.
		:raises ValueError:          If parameter 'chord' has length 0.
		:raises ValueError:          If an end point of parameter 'chord' isn't on parameter 'circle'.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		segment = super().FromCircle(circle, chord, labels=labels, ports=ports, value=value, keyValuePairs=keyValuePairs)
		StyleMixin.__init__(segment, stroke=stroke, fill=fill)
		segment.Parent = parent

		return segment

	@classmethod
	def FromChord(
		cls,
		start:         Point2D[Coordinate],
		end:           Point2D[Coordinate],
		height:        Coordinate,
		*,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> Self:
		"""
		Create a drawable circular segment of a chord, its height and its styles.

		The height is the segment's sagitta: a positive height is on the left of the chord, seen from the start point, a
		negative height on the right, as in :meth:`pyTooling.Cartesian2D.Shapes.CircularSegment.FromChord`; the segment is
		on the side of its height. Only the points' coordinates are used: the segment owns a new center point.

		:param start:                Start point of the chord.
		:param end:                  End point of the chord.
		:param height:               Signed distance of the arc from the chord's midpoint.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the segment. Default: ``None``, no labels.
		:param ports:                Optional, ports of the segment. Default: ``None``, no ports.
		:param value:                Optional, value of the segment. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the segment is added to. Default: ``None``, no parent.
		:returns:                    A new drawable circular segment, whose chord runs between both points.
		:raises ValueError:          If parameter 'start' is None.
		:raises TypeError:           If parameter 'start' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'end' is None.
		:raises TypeError:           If parameter 'end' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'end' is at the position of parameter 'start'.
		:raises ValueError:          If parameter 'height' is None.
		:raises TypeError:           If parameter 'height' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'height' is 0.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		segment = super().FromChord(
			start,
			end,
			height,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs
		)
		StyleMixin.__init__(segment, stroke=stroke, fill=fill)
		segment.Parent = parent

		return segment

	def Copy(self) -> Self:
		"""
		Create a new drawable circular segment as a copy of this segment.

		The copy holds a copy of the center point, and the same stroke and fill. It references the same :attr:`Value` and
		holds a shallow copy of the key-value-pairs.

		:returns: Copy of this segment.
		"""
		return self.__class__(
			self._center,
			self._radius,
			self.StartAngle,
			self.SweepAngle,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this segment for :func:`copy.deepcopy`.

		The copy holds a copy of the center point, and the same stroke and fill. It holds deep copies of the
		:attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this segment.
		"""
		return self.__class__(
			self._center,
			self._radius,
			self.StartAngle,
			self.SweepAngle,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class Annulus(Shapes.Annulus[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable annulus: a :class:`pyTooling.Cartesian2D.Shapes.Annulus` drawn with its outlines and a fill.

	The fill covers the ring between both circles, not the hole; the stroke draws both circles.
	"""

	def __init__(
		self,
		center:        Point2D[Coordinate],
		innerRadius:   Coordinate,
		outerRadius:   Coordinate,
		*,
		copyPoints:    bool = True,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable annulus by its center, its radii and its styles.

		:param center:               Center point of both circles.
		:param innerRadius:          Radius of the inner circle, the hole.
		:param outerRadius:          Radius of the outer circle.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param stroke:               Optional, style of the outlines. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the annulus. Default: ``None``, no labels.
		:param ports:                Optional, ports of the annulus. Default: ``None``, no ports.
		:param value:                Optional, value of the annulus. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the annulus is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'innerRadius' is None.
		:raises TypeError:           If parameter 'innerRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'innerRadius' isn't positive.
		:raises ValueError:          If parameter 'outerRadius' is None.
		:raises TypeError:           If parameter 'outerRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'outerRadius' isn't positive.
		:raises ValueError:          If parameter 'outerRadius' isn't larger than parameter 'innerRadius'.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			center,
			innerRadius,
			outerRadius,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)

		try:
			StyleMixin.__init__(self, stroke=stroke, fill=fill)
		except TypeError:
			self._center._parent = None

			raise

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new drawable annulus as a copy of this annulus.

		The copy holds a copy of the center point, and the same stroke and fill. It references the same :attr:`Value` and
		holds a shallow copy of the key-value-pairs.

		:returns: Copy of this annulus.
		"""
		return self.__class__(
			self._center,
			self._innerRadius,
			self._outerRadius,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this annulus for :func:`copy.deepcopy`.

		The copy holds a copy of the center point, and the same stroke and fill. It holds deep copies of the
		:attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this annulus.
		"""
		return self.__class__(
			self._center,
			self._innerRadius,
			self._outerRadius,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class AnnularSector(Shapes.AnnularSector[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable annular sector: a :class:`pyTooling.Cartesian2D.Shapes.AnnularSector` drawn with an outline and a fill.
	"""

	def __init__(
		self,
		center:        Point2D[Coordinate],
		innerRadius:   Coordinate,
		outerRadius:   Coordinate,
		startAngle:    Angle,
		sweepAngle:    Angle,
		*,
		copyPoints:    bool = True,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable annular sector by its center, its radii, its angles and its styles.

		:param center:               Center point of both arcs.
		:param innerRadius:          Radius of the inner arc.
		:param outerRadius:          Radius of the outer arc.
		:param startAngle:           Angle of the first radial line, counterclockwise with the y-axis up.
		:param sweepAngle:           Angle from the first to the second radial line, counterclockwise.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the sector. Default: ``None``, no labels.
		:param ports:                Optional, ports of the sector. Default: ``None``, no ports.
		:param value:                Optional, value of the sector. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the sector is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'innerRadius' is None.
		:raises TypeError:           If parameter 'innerRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'innerRadius' isn't positive.
		:raises ValueError:          If parameter 'outerRadius' is None.
		:raises TypeError:           If parameter 'outerRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'outerRadius' isn't positive.
		:raises ValueError:          If parameter 'outerRadius' isn't larger than parameter 'innerRadius'.
		:raises ValueError:          If parameter 'startAngle' is None.
		:raises TypeError:           If parameter 'startAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is None.
		:raises TypeError:           If parameter 'sweepAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			center,
			innerRadius,
			outerRadius,
			startAngle,
			sweepAngle,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)

		try:
			StyleMixin.__init__(self, stroke=stroke, fill=fill)
		except TypeError:
			self._center._parent = None

			raise

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new drawable annular sector as a copy of this sector.

		The copy holds a copy of the center point, and the same stroke and fill. It references the same :attr:`Value` and
		holds a shallow copy of the key-value-pairs.

		:returns: Copy of this sector.
		"""
		return self.__class__(
			self._center,
			self._innerRadius,
			self._outerRadius,
			self.StartAngle,
			self.SweepAngle,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this annular sector for :func:`copy.deepcopy`.

		The copy holds a copy of the center point, and the same stroke and fill. It holds deep copies of the
		:attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this sector.
		"""
		return self.__class__(
			self._center,
			self._innerRadius,
			self._outerRadius,
			self.StartAngle,
			self.SweepAngle,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class EllipticalSector(Shapes.EllipticalSector[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable elliptical sector: a :class:`pyTooling.Cartesian2D.Shapes.EllipticalSector` drawn with an outline and a
	fill.
	"""

	def __init__(
		self,
		center:        Point2D[Coordinate],
		firstRadius:   Coordinate,
		secondRadius:  Coordinate,
		startAngle:    Angle,
		sweepAngle:    Angle,
		*,
		axisDirection: Nullable[BaseVector2D[Coordinate]] = None,
		copyPoints:    bool = True,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable elliptical sector by its center, its radii, its angles, the direction of its first axis and
		its styles.

		:param center:               Center point of the sector's ellipse.
		:param firstRadius:          Radius of the ellipse along its first axis.
		:param secondRadius:         Radius of the ellipse along its second axis.
		:param startAngle:           Parametric angle of the arc's start point, relative to the first axis.
		:param sweepAngle:           Parametric angle the arc sweeps counterclockwise.
		:param axisDirection:        Optional, direction of the first axis. Default: ``None``, the direction ``(1, 0)``.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the sector. Default: ``None``, no labels.
		:param ports:                Optional, ports of the sector. Default: ``None``, no ports.
		:param value:                Optional, value of the sector. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the sector is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'firstRadius' is None.
		:raises TypeError:           If parameter 'firstRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'firstRadius' isn't positive.
		:raises ValueError:          If parameter 'secondRadius' is None.
		:raises TypeError:           If parameter 'secondRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'secondRadius' isn't positive.
		:raises ValueError:          If parameter 'startAngle' is None.
		:raises TypeError:           If parameter 'startAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is None.
		:raises TypeError:           If parameter 'sweepAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.
		:raises TypeError:           If parameter 'axisDirection' is not of type
		                             :class:`~pyTooling.Cartesian2D.BaseVector2D`.
		:raises ValueError:          If parameter 'axisDirection' is a zero vector. |br|
		                             An ellipse needs a direction of its first axis.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			center,
			firstRadius,
			secondRadius,
			startAngle,
			sweepAngle,
			axisDirection=axisDirection,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)

		try:
			StyleMixin.__init__(self, stroke=stroke, fill=fill)
		except TypeError:
			self._center._parent = None

			raise

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new drawable elliptical sector as a copy of this sector.

		The copy holds a copy of the center point and of the direction, and the same stroke and fill. It references the same
		:attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this sector.
		"""
		return self.__class__(
			self._center,
			self._firstRadius,
			self._secondRadius,
			self.StartAngle,
			self.SweepAngle,
			axisDirection=self._axisDirection,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this elliptical sector for :func:`copy.deepcopy`.

		The copy holds a copy of the center point and of the direction, and the same stroke and fill. It holds deep copies
		of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this sector.
		"""
		return self.__class__(
			self._center,
			self._firstRadius,
			self._secondRadius,
			self.StartAngle,
			self.SweepAngle,
			axisDirection=self._axisDirection,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class EllipticalSegment(Shapes.EllipticalSegment[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A drawable elliptical segment: a :class:`pyTooling.Cartesian2D.Shapes.EllipticalSegment` drawn with an outline and a
	fill.
	"""

	def __init__(
		self,
		center:        Point2D[Coordinate],
		firstRadius:   Coordinate,
		secondRadius:  Coordinate,
		startAngle:    Angle,
		sweepAngle:    Angle,
		*,
		axisDirection: Nullable[BaseVector2D[Coordinate]] = None,
		copyPoints:    bool = True,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable elliptical segment by its center, its radii, its angles, the direction of its first axis and
		its styles.

		:param center:               Center point of the segment's ellipse.
		:param firstRadius:          Radius of the ellipse along its first axis.
		:param secondRadius:         Radius of the ellipse along its second axis.
		:param startAngle:           Parametric angle of the arc's start point, relative to the first axis.
		:param sweepAngle:           Parametric angle the arc sweeps counterclockwise.
		:param axisDirection:        Optional, direction of the first axis. Default: ``None``, the direction ``(1, 0)``.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the segment. Default: ``None``, no labels.
		:param ports:                Optional, ports of the segment. Default: ``None``, no ports.
		:param value:                Optional, value of the segment. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the segment is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'firstRadius' is None.
		:raises TypeError:           If parameter 'firstRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'firstRadius' isn't positive.
		:raises ValueError:          If parameter 'secondRadius' is None.
		:raises TypeError:           If parameter 'secondRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'secondRadius' isn't positive.
		:raises ValueError:          If parameter 'startAngle' is None.
		:raises TypeError:           If parameter 'startAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is None.
		:raises TypeError:           If parameter 'sweepAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.
		:raises TypeError:           If parameter 'axisDirection' is not of type
		                             :class:`~pyTooling.Cartesian2D.BaseVector2D`.
		:raises ValueError:          If parameter 'axisDirection' is a zero vector. |br|
		                             An ellipse needs a direction of its first axis.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			center,
			firstRadius,
			secondRadius,
			startAngle,
			sweepAngle,
			axisDirection=axisDirection,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)

		try:
			StyleMixin.__init__(self, stroke=stroke, fill=fill)
		except TypeError:
			self._center._parent = None

			raise

		self.Parent = parent

	@classmethod
	def FromEllipse(
		cls,
		ellipse:       Shapes.Ellipse[Coordinate],
		startAngle:    Angle,
		sweepAngle:    Angle,
		*,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> Self:
		"""
		Create a drawable elliptical segment with its styles of an ellipse between the parametric angles of its arc.

		The segment's ellipse has the ellipse's center, radii and direction of the first axis, as in
		:meth:`pyTooling.Cartesian2D.Shapes.EllipticalSegment.FromEllipse`. Only the coordinates are used: the segment owns
		a copy of the ellipse's center.

		:param ellipse:              The ellipse the segment is cut off.
		:param startAngle:           Parametric angle of the arc's start point, relative to the ellipse's first axis.
		:param sweepAngle:           Parametric angle the arc sweeps counterclockwise.
		:param stroke:               Optional, style of the outline. Default: ``None``, no outline.
		:param fill:                 Optional, style of the area. Default: ``None``, transparent.
		:param labels:               Optional, labels of the segment. Default: ``None``, no labels.
		:param ports:                Optional, ports of the segment. Default: ``None``, no ports.
		:param value:                Optional, value of the segment. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the segment is added to. Default: ``None``, no parent.
		:returns:                    A new drawable elliptical segment.
		:raises ValueError:          If parameter 'ellipse' is None.
		:raises TypeError:           If parameter 'ellipse' is not of type :class:`~pyTooling.Cartesian2D.Shapes.Ellipse`.
		:raises ValueError:          If parameter 'startAngle' is None.
		:raises TypeError:           If parameter 'startAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is None.
		:raises TypeError:           If parameter 'sweepAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		segment = super().FromEllipse(
			ellipse,
			startAngle,
			sweepAngle,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs
		)
		StyleMixin.__init__(segment, stroke=stroke, fill=fill)
		segment.Parent = parent

		return segment

	def Copy(self) -> Self:
		"""
		Create a new drawable elliptical segment as a copy of this segment.

		The copy holds a copy of the center point and of the direction, and the same stroke and fill. It references the same
		:attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this segment.
		"""
		return self.__class__(
			self._center,
			self._firstRadius,
			self._secondRadius,
			self.StartAngle,
			self.SweepAngle,
			axisDirection=self._axisDirection,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this elliptical segment for :func:`copy.deepcopy`.

		The copy holds a copy of the center point and of the direction, and the same stroke and fill. It holds deep copies
		of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this segment.
		"""
		return self.__class__(
			self._center,
			self._firstRadius,
			self._secondRadius,
			self.StartAngle,
			self.SweepAngle,
			axisDirection=self._axisDirection,
			stroke=self._stroke,
			fill=self._fill,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class Path(Shapes.Path[Coordinate], StyleMixin, LineMarkersMixin, Generic[Coordinate]):
	"""
	A drawable path: a :class:`pyTooling.Cartesian2D.Shapes.Path` drawn with a :class:`Stroke`, and with a :class:`Fill`,
	if it is closed.

	An open path has no area, so it has no fill. Its start and its end can have a marker (:class:`LineMarkersMixin`).
	"""

	def __init__(
		self,
		segments:      Iterable[Segment2D[Coordinate]],
		*,
		closed:        bool = False,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		startMarker:   Nullable[Marker] = None,
		endMarker:     Nullable[Marker] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable path from its segments and its styles.

		:param segments:             Segments of the path, in drawing order.
		:param closed:               Optional, if ``True``, the last segment ends at the start point of the first segment.
		                             Default: ``False``.
		:param stroke:               Optional, style of the line or outline. Default: ``None``, no line.
		:param fill:                 Optional, style of the area of a closed path. Default: ``None``, transparent.
		:param startMarker:          Optional, marker at the start of an open path. Default: ``None``, no marker.
		:param endMarker:            Optional, marker at the end of an open path. Default: ``None``, no marker.
		:param labels:               Optional, labels of the path. Default: ``None``, no labels.
		:param ports:                Optional, ports of the path. Default: ``None``, no ports.
		:param value:                Optional, value of the path. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the path is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'segments' is None.
		:raises TypeError:           If parameter 'segments' is not iterable.
		:raises ValueError:          If an element of parameter 'segments' is None.
		:raises TypeError:           If an element of parameter 'segments' is not of type
		                             :class:`~pyTooling.Cartesian2D.Segment2D`.
		:raises ValueError:          If an element of parameter 'segments' doesn't start at the end point of the previous
		                             element.
		:raises ValueError:          If parameter 'segments' is empty.
		:raises ValueError:          If parameter 'closed' is None.
		:raises TypeError:           If parameter 'closed' is not of type :class:`bool`.
		:raises ValueError:          If parameter 'closed' is ``True``, while the last segment doesn't end at the start
		                             point of the first segment.
		:raises TypeError:           If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:           If parameter 'fill' is not of type :class:`Fill`.
		:raises ValueError:          If parameter 'fill' is given, while 'closed' is ``False``. |br|
		                             Only a closed path encloses an area.
		:raises TypeError:           If parameter 'startMarker' is not of type :class:`Marker`.
		:raises ValueError:          If parameter 'startMarker' is given, while 'closed' is ``True``. |br|
		                             A closed path has no ends.
		:raises TypeError:           If parameter 'endMarker' is not of type :class:`Marker`.
		:raises ValueError:          If parameter 'endMarker' is given, while 'closed' is ``True``. |br|
		                             A closed path has no ends.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			segments,
			closed=closed,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)
		StyleMixin.__init__(self, stroke=stroke, fill=fill)

		if fill is not None and not closed:
			ex = ValueError("Parameter 'fill' is given, while 'closed' is False.")
			ex.add_note("Only a closed path encloses an area.")
			raise ex

		LineMarkersMixin.__init__(self, startMarker=startMarker, endMarker=endMarker)

		self.Parent = parent

	@property
	def Fill(self) -> Nullable[Fill]:
		"""
		Property to access the style of the area of a closed path (:attr:`_fill`).

		Assigning ``None`` makes the area transparent.

		:returns:           The fill, or ``None``, if the area is transparent or the path is open.
		:raises TypeError:  If an assigned value is not of type :class:`Fill`.
		:raises ValueError: If a fill is assigned, while the path is open. |br|
		                    Only a closed path encloses an area.
		"""
		return self._fill

	@Fill.setter
	def Fill(self, fill: Nullable[Fill]) -> None:
		if fill is not None:
			if not isinstance(fill, Fill):
				ex = TypeError("Parameter 'fill' is not of type 'Fill'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(fill)}'.")
				raise ex
			elif not self._closed:
				ex = ValueError("Parameter 'fill' is given, while the path is open.")
				ex.add_note("Only a closed path encloses an area.")
				raise ex

		self._fill = fill

	@InheritDocString(LineMarkersMixin)
	def _UniteLineMarkerBoxes(self, box: BoundingBox2D, sine: float, cosine: float) -> BoundingBox2D:
		return LineMarkersMixin._UniteLineMarkerBoxes(self, box, sine, cosine)

	@InheritDocString(LineMarkersMixin)
	def _MirrorLineMarkers(self) -> None:
		LineMarkersMixin._MirrorLineMarkers(self)

	def Copy(self) -> Self:
		"""
		Create a new drawable path as a copy of this path.

		The copy holds copies of all points, its edges share the copied joints, and it has the same stroke, fill and
		markers. It references the same :attr:`Value` and holds a shallow copy of the key-value-pairs; so do its edges.

		:returns: Copy of this path.
		"""
		return self.__class__(
			self._segments,
			closed=self._closed,
			stroke=self._stroke,
			fill=self._fill,
			startMarker=self._startMarker,
			endMarker=self._endMarker,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this drawable path for :func:`copy.deepcopy`.

		The copy holds copies of all points, the same stroke, fill and markers, and deep copies of the :attr:`Value` and the
		key-value-pairs. Its edges are copied as by :meth:`Copy`.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this path.
		"""
		return self.__class__(
			self._segments,
			closed=self._closed,
			stroke=self._stroke,
			fill=self._fill,
			startMarker=self._startMarker,
			endMarker=self._endMarker,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class Polyline(Shapes.Polyline[Coordinate], StyleMixin, LineMarkersMixin, Generic[Coordinate]):
	"""
	A drawable polyline: a :class:`pyTooling.Cartesian2D.Shapes.Polyline` drawn with a :class:`Stroke`, and with a
	:class:`Fill`, if it is closed.

	An open polyline has no area, so it has no fill. Its start and its end can have a marker (:class:`LineMarkersMixin`).
	"""

	def __init__(
		self,
		points:        Iterable[Point2D[Coordinate]],
		*,
		closed:        bool = False,
		copyPoints:    bool = True,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = None,
		startMarker:   Nullable[Marker] = None,
		endMarker:     Nullable[Marker] = None,
		labels:        Nullable[Iterable[Shapes.Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Shapes.Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a drawable polyline from its points and its styles.

		:param points:                 Points of the polyline.
		:param closed:                 Optional, if ``True``, the last point is connected back to the first point. Default:
		                               ``False``.
		:param copyPoints:             Optional, if ``True``, the given points are copied instead of referenced. Default:
		                               ``True``.
		:param stroke:                 Optional, style of the line or outline. Default: ``None``, no line.
		:param fill:                   Optional, style of the area of a closed polyline. Default: ``None``, transparent.
		:param startMarker:            Optional, marker at the start of an open polyline. Default: ``None``, no marker.
		:param endMarker:              Optional, marker at the end of an open polyline. Default: ``None``, no marker.
		:param labels:                 Optional, labels of the polyline. Default: ``None``, no labels.
		:param ports:                  Optional, ports of the polyline. Default: ``None``, no ports.
		:param value:                  Optional, value of the polyline. Default: ``None``.
		:param keyValuePairs:          Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:                 Optional, the group or canvas the polyline is added to. Default: ``None``, no
		                               parent.
		:raises ValueError:            If parameter 'points' is None.
		:raises TypeError:             If parameter 'points' is not iterable.
		:raises ValueError:            If an element of parameter 'points' is None.
		:raises TypeError:             If an element of parameter 'points' is not of type
		                               :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:     If an element of parameter 'points' is owned by another element, while
		                               'copyPoints' is ``False``. |br|
		                               Use ``copyPoints=True`` to copy the point.
		:raises DuplicatePointError:   If an element of parameter 'points' is given twice, while 'copyPoints' is
		                               ``False``. |br|
		                               Use ``copyPoints=True`` to copy the points.
		:raises NotEnoughCornersError: If parameter 'points' has fewer than 2 points.
		:raises ValueError:            If parameter 'closed' is None.
		:raises TypeError:             If parameter 'closed' is not of type :class:`bool`.
		:raises NotEnoughCornersError: If parameter 'closed' is ``True``, while parameter 'points' has fewer than 3
		                               points.
		:raises ValueError:            If parameter 'copyPoints' is None.
		:raises TypeError:             If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:             If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:             If parameter 'fill' is not of type :class:`Fill`.
		:raises ValueError:            If parameter 'fill' is given, while 'closed' is ``False``. |br|
		                               Only a closed polyline encloses an area.
		:raises TypeError:             If parameter 'startMarker' is not of type :class:`Marker`.
		:raises ValueError:            If parameter 'startMarker' is given, while 'closed' is ``True``. |br|
		                               A closed polyline has no ends.
		:raises TypeError:             If parameter 'endMarker' is not of type :class:`Marker`.
		:raises ValueError:            If parameter 'endMarker' is given, while 'closed' is ``True``. |br|
		                               A closed polyline has no ends.
		:raises TypeError:             If parameter 'labels' is not iterable.
		:raises ValueError:            If an element of parameter 'labels' is None.
		:raises TypeError:             If an element of parameter 'labels' is not of type
		                               :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:     If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError:   If two elements of parameter 'labels' have the same ID.
		:raises TypeError:             If parameter 'ports' is not iterable.
		:raises ValueError:            If an element of parameter 'ports' is None.
		:raises TypeError:             If an element of parameter 'ports' is not of type
		                               :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:     If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:    If two elements of parameter 'ports' have the same ID.
		:raises TypeError:             If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:             If parameter 'parent' is not of type
		                               :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                               :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			points,
			closed=closed,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=None if isinstance(parent, Container2DMixin) else parent
		)

		try:
			StyleMixin.__init__(self, stroke=stroke, fill=fill)

			if fill is not None and not closed:
				ex = ValueError("Parameter 'fill' is given, while 'closed' is False.")
				ex.add_note("Only a closed polyline encloses an area.")
				raise ex

			LineMarkersMixin.__init__(self, startMarker=startMarker, endMarker=endMarker)
		except (TypeError, ValueError):
			for point in self._points:
				point._parent = None

			raise

		self.Parent = parent

	@property
	def Fill(self) -> Nullable[Fill]:
		"""
		Property to access the style of the area of a closed polyline (:attr:`_fill`).

		Assigning ``None`` makes the area transparent.

		:returns:           The fill, or ``None``, if the area is transparent or the polyline is open.
		:raises TypeError:  If an assigned value is not of type :class:`Fill`.
		:raises ValueError: If a fill is assigned, while the polyline is open. |br|
		                    Only a closed polyline encloses an area.
		"""
		return self._fill

	@Fill.setter
	def Fill(self, fill: Nullable[Fill]) -> None:
		if fill is not None:
			if not isinstance(fill, Fill):
				ex = TypeError("Parameter 'fill' is not of type 'Fill'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(fill)}'.")
				raise ex
			elif not self._closed:
				ex = ValueError("Parameter 'fill' is given, while the polyline is open.")
				ex.add_note("Only a closed polyline encloses an area.")
				raise ex

		self._fill = fill

	@InheritDocString(LineMarkersMixin)
	def _UniteLineMarkerBoxes(self, box: BoundingBox2D, sine: float, cosine: float) -> BoundingBox2D:
		return LineMarkersMixin._UniteLineMarkerBoxes(self, box, sine, cosine)

	@InheritDocString(LineMarkersMixin)
	def _MirrorLineMarkers(self) -> None:
		LineMarkersMixin._MirrorLineMarkers(self)

	def Copy(self) -> Self:
		"""
		Create a new drawable polyline as a copy of this polyline.

		The copy holds copies of the points, shared by its edges, and the same stroke, fill and markers. It references the
		same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this polyline.
		"""
		return self.__class__(
			self._points,
			closed=self._closed,
			stroke=self._stroke,
			fill=self._fill,
			startMarker=self._startMarker,
			endMarker=self._endMarker,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this drawable polyline for :func:`copy.deepcopy`.

		The copy holds copies of the points, the same stroke, fill and markers, and deep copies of the :attr:`Value` and the
		key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this polyline.
		"""
		return self.__class__(
			self._points,
			closed=self._closed,
			stroke=self._stroke,
			fill=self._fill,
			startMarker=self._startMarker,
			endMarker=self._endMarker,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class Text(Element2D[Coordinate], StyleMixin, Generic[Coordinate]):
	"""
	A text of one or more lines, placed at a position.

	The lines are separated by newlines in :attr:`Content`. Each line is aligned at the position's x-coordinate by
	:attr:`Alignment`, and :attr:`Anchor` names the vertical point of the text at the position's y-coordinate.
	Consecutive baselines are :attr:`LineHeight` times the font size apart. The glyphs are drawn with :attr:`Fill`, black
	by default, an outline around them with :attr:`Stroke`.

	Top and bottom are those of the canvas holding the text: with the y-axis pointing down, the top of a text has its
	smallest y-coordinate. Without a canvas, the y-axis points up. :attr:`Rotation` turns the glyphs about the position;
	:meth:`~pyTooling.Cartesian2D.Element2D.Rotate` turns them too. A text can't be mirrored - its glyphs would be
	mirror-written: :meth:`FlipX` and :meth:`FlipY` mirror its position and keep the glyphs readable, and a group holding
	a text can't be mirrored either.

	The glyphs are filled with a color; a :class:`PatternFill` isn't accepted, as it makes them unreadable.

	The text owns its position point, like a circle owns its center.
	"""

	_ASCENT: ClassVar[float] = 0.8  #: Height of a line above its baseline, as a factor of the font size.

	_position:   Point2D[Coordinate]  #: Position of the text.
	_content:    str                  #: The text, lines separated by newlines.
	_font:       Font                 #: Font of the text.
	_alignment:  TextAlignment        #: Horizontal alignment of the lines at the position.
	_anchor:     VerticalAnchor       #: Vertical point of the text at the position.
	_lineHeight: float                #: Distance of two baselines, as a factor of the font size.
	_rotation:   float                #: Angle of the glyphs in degrees, counterclockwise with the y-axis up.

	def __init__(
		self,
		position:      Point2D[Coordinate],
		content:       str,
		*,
		copyPoints:    bool = True,
		font:          Font = Font("sans-serif", 10),
		alignment:     TextAlignment = TextAlignment.Left,
		anchor:        VerticalAnchor = VerticalAnchor.Baseline,
		lineHeight:    float = 1.2,
		rotation:      float = 0,
		stroke:        Nullable[Stroke] = None,
		fill:          Nullable[Fill] = Fill(RGBAColor(0, 0, 0)),
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a text at a position.

		:param position:           Position of the text.
		:param content:            The text, lines separated by newlines.
		:param copyPoints:         Optional, if ``True``, the given position is copied instead of referenced. Default:
		                           ``True``.
		:param font:               Optional, font of the text. Default: ``Font("sans-serif", 10)``.
		:param alignment:          Optional, horizontal alignment of the lines at the position. Default:
		                           ``TextAlignment.Left``.
		:param anchor:             Optional, vertical point of the text at the position. Default:
		                           ``VerticalAnchor.Baseline``.
		:param lineHeight:         Optional, distance of two baselines, as a factor of the font size. Default: ``1.2``.
		:param rotation:           Optional, angle of the glyphs in degrees, counterclockwise with the y-axis up, about the
		                           position. Default: ``0``.
		:param stroke:             Optional, style of the glyphs' outline. Default: ``None``, no outline.
		:param fill:               Optional, style of the glyphs, or ``None`` for transparent glyphs. Default:
		                           ``Fill(RGBAColor(0, 0, 0))``, black.
		:param value:              Optional, value of the text. Default: ``None``.
		:param keyValuePairs:      Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:             Optional, the group or canvas the text is added to. Default: ``None``, no parent.
		:raises ValueError:        If parameter 'position' is None.
		:raises TypeError:         If parameter 'position' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError: If parameter 'position' is owned by another element, while 'copyPoints' is ``False``.
		                           |br|
		                           Use ``copyPoints=True`` to copy the point.
		:raises ValueError:        If parameter 'content' is None.
		:raises TypeError:         If parameter 'content' is not of type :class:`str`.
		:raises ValueError:        If parameter 'copyPoints' is None.
		:raises TypeError:         If parameter 'copyPoints' is not of type :class:`bool`.
		:raises ValueError:        If parameter 'font' is None.
		:raises TypeError:         If parameter 'font' is not of type :class:`Font`.
		:raises ValueError:        If parameter 'alignment' is None.
		:raises TypeError:         If parameter 'alignment' is not of type :class:`TextAlignment`.
		:raises ValueError:        If parameter 'anchor' is None.
		:raises TypeError:         If parameter 'anchor' is not of type :class:`VerticalAnchor`.
		:raises ValueError:        If parameter 'lineHeight' is None.
		:raises TypeError:         If parameter 'lineHeight' is not of type :class:`float` or :class:`int`.
		:raises ValueError:        If parameter 'lineHeight' isn't positive.
		:raises ValueError:        If parameter 'rotation' is None.
		:raises TypeError:         If parameter 'rotation' is not of type :class:`float` or :class:`int`.
		:raises TypeError:         If parameter 'stroke' is not of type :class:`Stroke`.
		:raises TypeError:         If parameter 'fill' is not of type :class:`Fill`.
		:raises TypeError:         If parameter 'fill' is of type :class:`PatternFill`. |br|
		                           Use :class:`Fill` for a text.
		:raises TypeError:         If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:         If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                           :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(value=value, keyValuePairs=keyValuePairs, parent=parent)
		StyleMixin.__init__(self, stroke=stroke, fill=fill)

		if position is None:
			raise ValueError("Parameter 'position' is None.")
		elif not isinstance(position, Point2D):
			ex = TypeError("Parameter 'position' is not of type 'Point2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(position)}'.")
			raise ex

		if content is None:
			raise ValueError("Parameter 'content' is None.")
		elif not isinstance(content, str):
			ex = TypeError("Parameter 'content' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(content)}'.")
			raise ex

		if copyPoints is None:
			raise ValueError("Parameter 'copyPoints' is None.")
		elif not isinstance(copyPoints, bool):
			ex = TypeError("Parameter 'copyPoints' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(copyPoints)}'.")
			raise ex

		if font is None:
			raise ValueError("Parameter 'font' is None.")
		elif not isinstance(font, Font):
			ex = TypeError("Parameter 'font' is not of type 'Font'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(font)}'.")
			raise ex

		if alignment is None:
			raise ValueError("Parameter 'alignment' is None.")
		elif not isinstance(alignment, TextAlignment):
			ex = TypeError("Parameter 'alignment' is not of type 'TextAlignment'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(alignment)}'.")
			raise ex

		if anchor is None:
			raise ValueError("Parameter 'anchor' is None.")
		elif not isinstance(anchor, VerticalAnchor):
			ex = TypeError("Parameter 'anchor' is not of type 'VerticalAnchor'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(anchor)}'.")
			raise ex

		if lineHeight is None:
			raise ValueError("Parameter 'lineHeight' is None.")
		elif not isinstance(lineHeight, (int, float)):
			ex = TypeError("Parameter 'lineHeight' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(lineHeight)}'.")
			raise ex
		elif lineHeight <= 0:
			ex = ValueError("Parameter 'lineHeight' isn't positive.")
			ex.add_note(f"Got value '{lineHeight}'.")
			raise ex

		if rotation is None:
			raise ValueError("Parameter 'rotation' is None.")
		elif not isinstance(rotation, (int, float)):
			ex = TypeError("Parameter 'rotation' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rotation)}'.")
			raise ex

		if isinstance(fill, PatternFill):
			ex = TypeError("Parameter 'fill' is a pattern.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fill)}'.")
			ex.add_note("Use 'Fill' for a text.")
			raise ex

		if not copyPoints and position._parent is not None:
			ex = AlreadyOwnedError("Point is owned by another element already.")
			ex.add_note(f"Got point {position} owned by {position._parent!r}.")
			ex.add_note("Use 'copyPoints=True' to copy the point.")
			raise ex from ValueError("Parameter 'position' is owned by another element.")

		self._position =   position.Copy() if copyPoints else position
		self._content =    content
		self._font =       font
		self._alignment =  alignment
		self._anchor =     anchor
		self._lineHeight = lineHeight
		self._rotation =   rotation % 360
		self._position._SetOwner(self)

		self.Parent = parent

	@readonly
	def Position(self) -> Point2D[Coordinate]:
		"""
		Read-only property to access the text's position (:attr:`_position`).

		:returns: Position of the text.
		"""
		return self._position

	@property
	def Content(self) -> str:
		"""
		Property to access the text (:attr:`_content`).

		:returns:           The text, lines separated by newlines.
		:raises ValueError: If ``None`` is assigned.
		:raises TypeError:  If an assigned value is not of type :class:`str`.
		"""
		return self._content

	@Content.setter
	def Content(self, content: str) -> None:
		if content is None:
			raise ValueError("Parameter 'content' is None.")
		elif not isinstance(content, str):
			ex = TypeError("Parameter 'content' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(content)}'.")
			raise ex

		self._content = content

	@readonly
	def Lines(self) -> tuple[str, ...]:
		"""
		Read-only property to return the lines of the text.

		A text without a newline has one line.

		:returns: A tuple containing the lines, without the newlines.
		"""
		return tuple(self._content.split("\n"))

	@readonly
	def LineCount(self) -> int:
		"""
		Read-only property to return the number of lines of the text.

		:returns: Number of lines, at least 1.
		"""
		return self._content.count("\n") + 1

	@property
	def Font(self) -> Font:
		"""
		Property to access the font of the text (:attr:`_font`).

		:returns:           The text's font.
		:raises ValueError: If ``None`` is assigned.
		:raises TypeError:  If an assigned value is not of type :class:`Font`.
		"""
		return self._font

	@Font.setter
	def Font(self, font: Font) -> None:
		if font is None:
			raise ValueError("Parameter 'font' is None.")
		elif not isinstance(font, Font):
			ex = TypeError("Parameter 'font' is not of type 'Font'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(font)}'.")
			raise ex

		self._font = font

	@property
	def Alignment(self) -> TextAlignment:
		"""
		Property to access the horizontal alignment of the lines at the position (:attr:`_alignment`).

		:returns:           The lines' alignment.
		:raises ValueError: If ``None`` is assigned.
		:raises TypeError:  If an assigned value is not of type :class:`TextAlignment`.
		"""
		return self._alignment

	@Alignment.setter
	def Alignment(self, alignment: TextAlignment) -> None:
		if alignment is None:
			raise ValueError("Parameter 'alignment' is None.")
		elif not isinstance(alignment, TextAlignment):
			ex = TypeError("Parameter 'alignment' is not of type 'TextAlignment'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(alignment)}'.")
			raise ex

		self._alignment = alignment

	@property
	def Anchor(self) -> VerticalAnchor:
		"""
		Property to access the vertical point of the text at the position (:attr:`_anchor`).

		:returns:           The text's vertical anchor.
		:raises ValueError: If ``None`` is assigned.
		:raises TypeError:  If an assigned value is not of type :class:`VerticalAnchor`.
		"""
		return self._anchor

	@Anchor.setter
	def Anchor(self, anchor: VerticalAnchor) -> None:
		if anchor is None:
			raise ValueError("Parameter 'anchor' is None.")
		elif not isinstance(anchor, VerticalAnchor):
			ex = TypeError("Parameter 'anchor' is not of type 'VerticalAnchor'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(anchor)}'.")
			raise ex

		self._anchor = anchor

	@property
	def LineHeight(self) -> float:
		"""
		Property to access the distance of two baselines (:attr:`_lineHeight`).

		:returns:           The distance of two baselines, as a factor of the font size.
		:raises ValueError: If ``None`` is assigned.
		:raises TypeError:  If an assigned value is not of type :class:`float` or :class:`int`.
		:raises ValueError: If an assigned value isn't positive.
		"""
		return self._lineHeight

	@LineHeight.setter
	def LineHeight(self, lineHeight: float) -> None:
		if lineHeight is None:
			raise ValueError("Parameter 'lineHeight' is None.")
		elif not isinstance(lineHeight, (int, float)):
			ex = TypeError("Parameter 'lineHeight' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(lineHeight)}'.")
			raise ex
		elif lineHeight <= 0:
			ex = ValueError("Parameter 'lineHeight' isn't positive.")
			ex.add_note(f"Got value '{lineHeight}'.")
			raise ex

		self._lineHeight = lineHeight

	@property
	def Rotation(self) -> float:
		"""
		Property to access the angle of the glyphs (:attr:`_rotation`).

		The glyphs are turned about the position, counterclockwise with the y-axis up; an assigned angle is stored from 0
		to less than 360.

		:returns:           The angle in degrees.
		:raises ValueError: If ``None`` is assigned.
		:raises TypeError:  If an assigned value is not of type :class:`float` or :class:`int`.
		"""
		return self._rotation

	@Rotation.setter
	def Rotation(self, rotation: float) -> None:
		if rotation is None:
			raise ValueError("Parameter 'rotation' is None.")
		elif not isinstance(rotation, (int, float)):
			ex = TypeError("Parameter 'rotation' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rotation)}'.")
			raise ex

		self._rotation = rotation % 360

	@property
	def Fill(self) -> Nullable[Fill]:
		"""
		Property to access the style of the glyphs (:attr:`_fill`).

		Assigning ``None`` makes the glyphs transparent.

		:returns:          The fill, or ``None``, if the glyphs are transparent.
		:raises TypeError: If an assigned value is not of type :class:`Fill`.
		:raises TypeError: If an assigned value is of type :class:`PatternFill`. |br|
		                   Use :class:`Fill` for a text.
		"""
		return self._fill

	@Fill.setter
	def Fill(self, fill: Nullable[Fill]) -> None:
		if fill is not None:
			if not isinstance(fill, Fill):
				ex = TypeError("Parameter 'fill' is not of type 'Fill'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(fill)}'.")
				raise ex
			elif isinstance(fill, PatternFill):
				ex = TypeError("Parameter 'fill' is a pattern.")
				ex.add_note(f"Got type '{getFullyQualifiedName(fill)}'.")
				ex.add_note("Use 'Fill' for a text.")
				raise ex

		self._fill = fill

	@readonly
	def BoundingBox(self) -> BoundingBox2D[float]:
		"""
		Read-only property to return an estimate of the smallest axis-aligned bounding box enclosing the text.

		The width is the number of characters of the longest line times the font's
		:attr:`~Font.CharacterWidth` and size. A line is one font size high, 0.8 of it above the baseline; the height of
		the text adds :attr:`LineHeight` times the font size for each further line. A renderer measuring the glyphs gets
		other values, for a proportional font especially. A rotated text is enclosed by the box of the rotated estimate.

		:returns: A new bounding box.
		"""
		size =   self._font._size
		width =  max(len(line) for line in self._content.split("\n")) * self._font._characterWidth * size
		height = size + self._content.count("\n") * self._lineHeight * size

		x = self._position._x
		if self._alignment is TextAlignment.Left:
			minX = x
		elif self._alignment is TextAlignment.Center:
			minX = x - width / 2
		else:
			minX = x - width

		if self._anchor is VerticalAnchor.Top:
			above = 0
		elif self._anchor is VerticalAnchor.Middle:
			above = height / 2
		elif self._anchor is VerticalAnchor.Baseline:
			above = self._ASCENT * size
		else:
			above = height

		frame = self.Frame
		while frame is not None and not isinstance(frame, Canvas2D):
			frame = frame.Frame

		y = self._position._y
		if frame is None or frame._direction is YAxisDirection.Up:
			minY = y + above - height
		else:
			minY = y - above

		if self._rotation == 0:
			return BoundingBox2D(minX, minY, minX + width, minY + height)

		sine, cosine = toSineAndCosine(self._rotation)
		xs = []
		ys = []
		for cornerX, cornerY in ((minX, minY), (minX + width, minY), (minX, minY + height), (minX + width, minY + height)):
			dx = cornerX - x
			dy = cornerY - y
			xs.append(x + dx * cosine - dy * sine)
			ys.append(y + dx * sine + dy * cosine)

		return BoundingBox2D(min(xs), min(ys), max(xs), max(ys))

	def _Move(self, offset: BaseVector2D[Coordinate]) -> None:
		"""
		Move the text by moving its position (inplace).

		:param offset: The 2D-vector or 2D-offset to move by.
		"""
		self._position += offset

	def _MirrorX(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the text at a vertical axis by mirroring its position and negating its rotation (inplace).

		The glyphs aren't mirrored.

		:param twiceAxis: Twice the x-coordinate of the axis.
		"""
		self._position._x = twiceAxis - self._position._x
		self._rotation =    -self._rotation % 360

	def _MirrorY(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the text at a horizontal axis by mirroring its position and negating its rotation (inplace).

		The glyphs aren't mirrored.

		:param twiceAxis: Twice the y-coordinate of the axis.
		"""
		self._position._y = twiceAxis - self._position._y
		self._rotation =    -self._rotation % 360

	def _MirrorAt(self, normal: Vector2D[float], distance: float) -> None:
		"""
		Mirror the text at a line by mirroring its position and negating its rotation (inplace).

		The glyphs aren't mirrored, and the alignment and anchor stay.

		:param normal:   The normal of the line, of length 1.
		:param distance: The signed distance of the line from the frame's origin.
		"""
		self._position._MirrorAt(normal, distance)
		self._rotation = -self._rotation % 360

	def _Rotate(self, angle: float) -> None:
		"""
		Rotate the text about its frame's origin by rotating its position and turning its glyphs (inplace).

		:param angle: The angle in degrees, counterclockwise with the y-axis up.
		"""
		self._position._RotateBy(*toSineAndCosine(angle))
		self._rotation = (self._rotation + angle) % 360

	def MirrorX(self, axis: Alignment2D = Alignment2D.CenterX, offset: Coordinate = 0) -> Self:
		"""
		Refuse to mirror the text: its glyphs would be mirror-written.

		A true reflection mirrors the glyphs too, which no output format of this package draws.

		:param axis:                   Optional, unused.
		:param offset:                 Optional, unused.
		:raises InvalidOperationError: Always, because a text can't be mirrored. |br|
		                               Use :meth:`FlipX` to flip the text at a vertical axis.

		.. seealso::

		   :meth:`FlipX`
		      |rarr| Flip the text at a vertical axis, keeping its glyphs readable.
		   :meth:`FlipY`
		      |rarr| Flip the text at a horizontal axis, keeping its glyphs readable.
		"""
		ex = InvalidOperationError("A text can't be mirrored, its glyphs would be mirror-written.")
		ex.add_note("Use 'FlipX()' to flip the text at a vertical axis.")
		raise ex

	def MirrorY(self, axis: Alignment2D = Alignment2D.CenterY, offset: Coordinate = 0) -> Self:
		"""
		Refuse to mirror the text: its glyphs would be mirror-written.

		A true reflection mirrors the glyphs too, which no output format of this package draws.

		:param axis:                   Optional, unused.
		:param offset:                 Optional, unused.
		:raises InvalidOperationError: Always, because a text can't be mirrored. |br|
		                               Use :meth:`FlipY` to flip the text at a horizontal axis.

		.. seealso::

		   :meth:`FlipX`
		      |rarr| Flip the text at a vertical axis, keeping its glyphs readable.
		   :meth:`FlipY`
		      |rarr| Flip the text at a horizontal axis, keeping its glyphs readable.
		"""
		ex = InvalidOperationError("A text can't be mirrored, its glyphs would be mirror-written.")
		ex.add_note("Use 'FlipY()' to flip the text at a horizontal axis.")
		raise ex

	def MirrorAt(self, line: Line2D[Coordinate]) -> Self:
		"""
		Refuse to mirror the text: its glyphs would be mirror-written.

		A true reflection mirrors the glyphs too, which no output format of this package draws.

		:param line:                   Unused.
		:raises InvalidOperationError: Always, because a text can't be mirrored. |br|
		                               Use :meth:`FlipX` or :meth:`FlipY` to flip the text at a vertical or horizontal axis.

		.. seealso::

		   :meth:`FlipX`
		      |rarr| Flip the text at a vertical axis, keeping its glyphs readable.
		   :meth:`FlipY`
		      |rarr| Flip the text at a horizontal axis, keeping its glyphs readable.
		"""
		ex = InvalidOperationError("A text can't be mirrored, its glyphs would be mirror-written.")
		ex.add_note("Use 'FlipX()' or 'FlipY()' to flip the text at a vertical or horizontal axis.")
		raise ex

	def FlipX(self, axis: Alignment2D = Alignment2D.CenterX, offset: Coordinate = 0) -> Self:
		"""
		Flip the text at a vertical axis through its bounding box, keeping its glyphs readable (inplace).

		The axis is chosen as for :meth:`~pyTooling.Cartesian2D.Element2D.MirrorX`. The position is mirrored, the rotation
		negated, and the alignment ``Left`` and ``Right`` swapped (``Center`` stays): the text covers the mirror image of
		its area, but its glyphs read normally - a mirror would write them mirror-inverted.

		:param axis:        Optional, the edge or center of the bounding box the axis runs through. Default:
		                    ``Alignment2D.CenterX``.
		:param offset:      Optional, the distance of the axis from that edge or center in x-direction. Default: ``0``.
		:returns:           The text itself.
		:raises ValueError: If parameter 'axis' is None.
		:raises TypeError:  If parameter 'axis' is not of type :class:`~pyTooling.Cartesian2D.Alignment2D`.
		:raises ValueError: If parameter 'axis' is not ``MinX``, ``CenterX`` or ``MaxX``.
		:raises ValueError: If parameter 'offset' is None.
		:raises TypeError:  If parameter 'offset' is not of type :class:`float` or :class:`int`.
		"""
		if axis is None:
			raise ValueError("Parameter 'axis' is None.")
		elif not isinstance(axis, Alignment2D):
			ex = TypeError("Parameter 'axis' is not of type 'Alignment2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(axis)}'.")
			raise ex
		elif axis is not Alignment2D.MinX and axis is not Alignment2D.CenterX and axis is not Alignment2D.MaxX:
			ex = ValueError("Parameter 'axis' is not Alignment2D.MinX, Alignment2D.CenterX or Alignment2D.MaxX.")
			ex.add_note(f"Got value '{axis}'.")
			raise ex

		if offset is None:
			raise ValueError("Parameter 'offset' is None.")
		elif not isinstance(offset, (int, float)):
			ex = TypeError("Parameter 'offset' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(offset)}'.")
			raise ex

		box = self.BoundingBox
		if axis is Alignment2D.MinX:
			twiceAxis = 2 * box._minX
		elif axis is Alignment2D.CenterX:
			twiceAxis = box._minX + box._maxX
		else:
			twiceAxis = 2 * box._maxX

		self._position._x = twiceAxis + 2 * offset - self._position._x
		self._rotation =    -self._rotation % 360
		if self._alignment is TextAlignment.Left:
			self._alignment = TextAlignment.Right
		elif self._alignment is TextAlignment.Right:
			self._alignment = TextAlignment.Left

		if self._derivedFrom is not None:
			self._derivedFrom._DisconnectDerivedElement(self)

		return self

	def FlipY(self, axis: Alignment2D = Alignment2D.CenterY, offset: Coordinate = 0) -> Self:
		"""
		Flip the text at a horizontal axis through its bounding box, keeping its glyphs readable (inplace).

		The axis is chosen as for :meth:`~pyTooling.Cartesian2D.Element2D.MirrorY`. The position is mirrored and the
		rotation negated; the alignment and the anchor stay. The glyphs read normally - a mirror would turn them upside
		down and write them mirror-inverted.

		:param axis:        Optional, the edge or center of the bounding box the axis runs through. Default:
		                    ``Alignment2D.CenterY``.
		:param offset:      Optional, the distance of the axis from that edge or center in y-direction. Default: ``0``.
		:returns:           The text itself.
		:raises ValueError: If parameter 'axis' is None.
		:raises TypeError:  If parameter 'axis' is not of type :class:`~pyTooling.Cartesian2D.Alignment2D`.
		:raises ValueError: If parameter 'axis' is not ``MinY``, ``CenterY`` or ``MaxY``.
		:raises ValueError: If parameter 'offset' is None.
		:raises TypeError:  If parameter 'offset' is not of type :class:`float` or :class:`int`.
		"""
		if axis is None:
			raise ValueError("Parameter 'axis' is None.")
		elif not isinstance(axis, Alignment2D):
			ex = TypeError("Parameter 'axis' is not of type 'Alignment2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(axis)}'.")
			raise ex
		elif axis is not Alignment2D.MinY and axis is not Alignment2D.CenterY and axis is not Alignment2D.MaxY:
			ex = ValueError("Parameter 'axis' is not Alignment2D.MinY, Alignment2D.CenterY or Alignment2D.MaxY.")
			ex.add_note(f"Got value '{axis}'.")
			raise ex

		if offset is None:
			raise ValueError("Parameter 'offset' is None.")
		elif not isinstance(offset, (int, float)):
			ex = TypeError("Parameter 'offset' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(offset)}'.")
			raise ex

		box = self.BoundingBox
		if axis is Alignment2D.MinY:
			twiceAxis = 2 * box._minY
		elif axis is Alignment2D.CenterY:
			twiceAxis = box._minY + box._maxY
		else:
			twiceAxis = 2 * box._maxY

		self._position._y = twiceAxis + 2 * offset - self._position._y
		self._rotation =    -self._rotation % 360

		if self._derivedFrom is not None:
			self._derivedFrom._DisconnectDerivedElement(self)

		return self

	def _IsMirrorable(self) -> bool:
		"""
		Return whether the element can be mirrored: a text can't.

		:returns: ``False``
		"""
		return False

	def Copy(self) -> Self:
		"""
		Create a new text as a copy of this text.

		The copy holds a copy of the position, and the same font and styles. It references the same :attr:`Value` and holds
		a shallow copy of the key-value-pairs.

		:returns: Copy of this text.
		"""
		return self.__class__(
			self._position,
			self._content,
			font=self._font,
			alignment=self._alignment,
			anchor=self._anchor,
			lineHeight=self._lineHeight,
			rotation=self._rotation,
			stroke=self._stroke,
			fill=self._fill,
			value=self._value,
			keyValuePairs=self._dict
		)

	def __copy__(self) -> Self:
		"""
		Returns a copy of this text for :func:`copy.copy`.

		:returns: Copy of this text.
		"""
		return self.Copy()

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this text for :func:`copy.deepcopy`.

		The copy holds a copy of the position, and the same font and styles. It holds deep copies of the :attr:`Value`
		and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this text.
		"""
		return self.__class__(
			self._position,
			self._content,
			font=self._font,
			alignment=self._alignment,
			anchor=self._anchor,
			lineHeight=self._lineHeight,
			rotation=self._rotation,
			stroke=self._stroke,
			fill=self._fill,
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)

	def __repr__(self) -> str:
		"""
		Returns the text's string representation.

		:returns: The string representation of the text.
		"""
		return f"Text({self._position}, {self._content!r})"

	def __str__(self) -> str:
		"""
		Returns the text's string equivalent.

		:returns: The text.
		"""
		return self._content
