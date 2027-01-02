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
Styles of components: fonts, colors, lines and distances.

A style can't be changed after creation, so one object can be shared by any number of components.

.. hint::

   See :ref:`high-level help <STRUCT/Cartesian2D/Components/Style>` for explanations and usage examples.
"""
from __future__                    import annotations

from typing                        import ClassVar, Optional as Nullable

from pyTooling.Decorators          import export, readonly
from pyTooling.MetaClasses         import ExtendedType
from pyTooling.Common              import getFullyQualifiedName
from pyTooling.Cartesian2D         import ArcCorner, Corner
from pyTooling.Cartesian2D.Drawing import CurrentColor, Fill, Font, PatternFill, RGBAColor, Stroke


_Font = Font
"""
Alias of :class:`~pyTooling.Cartesian2D.Drawing.Font` for annotations in a class with a property named ``Font``, which
the class body binds.
"""

_Fill = Fill
"""Alias of :class:`~pyTooling.Cartesian2D.Drawing.Fill` for the same reason."""

_Corner = Corner
"""Alias of :class:`~pyTooling.Cartesian2D.Corner` for the same reason."""


@export
class TextStyle(metaclass=ExtendedType, slots=True):
	"""
	The style of the texts in a row, cell or category, where it differs from the style of the box or diagram.

	It can't be changed after creation, so any number of rows, cells and categories can share it.
	"""

	_font: Nullable[_Font]  #: Font of the texts, or ``None`` for the font of the box.
	_fill: Nullable[_Fill]  #: Color of the texts, or ``None`` for the color of the box' texts.

	def __init__(self, font: Nullable[_Font] = None, fill: Nullable[_Fill] = None) -> None:
		"""
		Initializes a text style from a font and a color.

		:param font:       Optional, font of the texts. Default: ``None``, the :attr:`~StructureStyle.Font` of the box.
		:param fill:       Optional, color of the texts. Default: ``None``, the :attr:`~StructureStyle.TextFill` of the
		                   box.
		:raises TypeError: If parameter 'font' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Font`.
		:raises TypeError: If parameter 'fill' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Fill`.
		:raises TypeError: If parameter 'fill' is of type :class:`~pyTooling.Cartesian2D.Drawing.PatternFill`.
		"""
		if font is not None and not isinstance(font, Font):
			ex = TypeError("Parameter 'font' is not of type 'Font'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(font)}'.")
			raise ex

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

		self._font = font
		self._fill = fill

	@readonly
	def Font(self) -> Nullable[_Font]:
		"""
		Read-only property to access the font of the texts (:attr:`_font`).

		:returns: The font, or ``None`` for the font of the box.
		"""
		return self._font

	@readonly
	def Fill(self) -> Nullable[_Fill]:
		"""
		Read-only property to access the color of the texts (:attr:`_fill`).

		:returns: The color, or ``None`` for the color of the box' texts.
		"""
		return self._fill


@export
class StructureStyle(metaclass=ExtendedType, slots=True):
	"""
	The style of a structure box: its fonts, colors, lines and distances.

	It can't be changed after creation, so any number of boxes can share it. The distances follow from the font's size, if
	they aren't given. By default, texts and lines have the :class:`~pyTooling.Cartesian2D.Drawing.CurrentColor` and the
	header is translucent, so a box fits a light and a dark page.
	"""

	_SMALL: ClassVar[float] = 0.8  #: Size of the small font, relative to the font.

	_font:        _Font              #: Font of the rows.
	_nameFont:    _Font              #: Font of the box' name.
	_smallFont:   _Font              #: Font of the kind, the description and the headlines.
	_textFill:    Fill               #: Color of the texts.
	_mutedFill:   Fill               #: Color of the description and the headlines.
	_headerFill:  Nullable[Fill]     #: Area of the header, or ``None``.
	_bodyFill:    Nullable[Fill]     #: Area of the whole box, or ``None``.
	_outline:     Nullable[Stroke]   #: Outline of the box, or ``None``.
	_separator:   Nullable[Stroke]   #: Lines in the box, or ``None``.
	_corner:      Nullable[_Corner]  #: Form of the box' corners, or ``None``.
	_rowHeight:   float              #: Smallest height of a row.
	_padding:     float              #: Distance of the texts from the left and right side of the box.
	_columnGap:   float              #: Distance of two columns.
	_indentation: float              #: Indentation of nested rows.

	def __init__(
		self,
		font:        _Font = Font("monospace", 10, isMonospaced=True),
		*,
		nameFont:    Nullable[_Font] = None,
		textFill:    Fill = Fill(CurrentColor()),
		mutedFill:   Fill = Fill(RGBAColor(118, 118, 118)),
		headerFill:  Nullable[Fill] = Fill(RGBAColor(0, 114, 178, 0.25)),
		bodyFill:    Nullable[Fill] = None,
		outline:     Nullable[Stroke] = Stroke(1, CurrentColor()),
		separator:   Nullable[Stroke] = Stroke(0.5, RGBAColor(128, 128, 128, 0.7)),
		corner:      Nullable[_Corner] = ArcCorner(4),
		rowHeight:   Nullable[float] = None,
		padding:     Nullable[float] = None,
		columnGap:   Nullable[float] = None,
		indentation: Nullable[float] = None
	) -> None:
		"""
		Initializes a style from fonts, colors, lines and distances.

		:param font:        Optional, font of the rows. The kind, the description and the headlines are written in a smaller
		                    size of it. Default: ``Font("monospace", 10, isMonospaced=True)``.
		:param nameFont:    Optional, font of the box' name. Default: ``None``, the bold font.
		:param textFill:    Optional, color of the texts. Default: ``Fill(CurrentColor())``.
		:param mutedFill:   Optional, color of the description and the headlines. Default:
		                    ``Fill(RGBAColor(118, 118, 118))``, a gray.
		:param headerFill:  Optional, area of the header, or ``None`` for a transparent one. Default:
		                    ``Fill(RGBAColor(0, 114, 178, 0.25))``, a translucent blue.
		:param bodyFill:    Optional, area of the whole box, on which the header is drawn. Default: ``None``, transparent.
		:param outline:     Optional, outline of the box, or ``None`` for no outline. Default:
		                    ``Stroke(1, CurrentColor())``.
		:param separator:   Optional, lines above compartments and sections, and beside nested rows, or ``None`` for no
		                    lines. Default: ``Stroke(0.5, RGBAColor(128, 128, 128, 0.7))``, a thin gray line.
		:param corner:      Optional, form of the box' corners, or ``None`` for sharp corners. Default: ``ArcCorner(4)``.
		:param rowHeight:   Optional, smallest height of a row. Default: ``None``, 1.5 times the font's size.
		:param padding:     Optional, distance of the texts from the left and right side of the box. Default: ``None``, 0.8
		                    times the font's size.
		:param columnGap:   Optional, distance of two columns. Default: ``None``, two characters.
		:param indentation: Optional, indentation of nested rows. Default: ``None``, two characters.
		:raises ValueError: If parameter 'font' is None.
		:raises TypeError:  If parameter 'font' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Font`.
		:raises TypeError:  If parameter 'nameFont' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Font`.
		:raises ValueError: If parameter 'textFill' is None.
		:raises TypeError:  If parameter 'textFill' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Fill`.
		:raises TypeError:  If parameter 'textFill' is of type :class:`~pyTooling.Cartesian2D.Drawing.PatternFill`.
		:raises ValueError: If parameter 'mutedFill' is None.
		:raises TypeError:  If parameter 'mutedFill' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Fill`.
		:raises TypeError:  If parameter 'mutedFill' is of type :class:`~pyTooling.Cartesian2D.Drawing.PatternFill`.
		:raises TypeError:  If parameter 'headerFill' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Fill`.
		:raises TypeError:  If parameter 'bodyFill' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Fill`.
		:raises TypeError:  If parameter 'outline' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Stroke`.
		:raises TypeError:  If parameter 'separator' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Stroke`.
		:raises TypeError:  If parameter 'corner' is not of type :class:`~pyTooling.Cartesian2D.Corner`.
		:raises TypeError:  If parameter 'rowHeight' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'rowHeight' is smaller than the font's size.
		:raises TypeError:  If parameter 'padding' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'padding' is negative.
		:raises TypeError:  If parameter 'columnGap' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'columnGap' is negative.
		:raises TypeError:  If parameter 'indentation' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'indentation' is negative.
		"""
		if font is None:
			raise ValueError("Parameter 'font' is None.")
		elif not isinstance(font, Font):
			ex = TypeError("Parameter 'font' is not of type 'Font'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(font)}'.")
			raise ex

		if nameFont is not None and not isinstance(nameFont, Font):
			ex = TypeError("Parameter 'nameFont' is not of type 'Font'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(nameFont)}'.")
			raise ex

		for name, fill in (
			("textFill",  textFill),
			("mutedFill", mutedFill)
		):
			if fill is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(fill, Fill):
				ex = TypeError(f"Parameter '{name}' is not of type 'Fill'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(fill)}'.")
				raise ex
			elif isinstance(fill, PatternFill):
				ex = TypeError(f"Parameter '{name}' is a pattern.")
				ex.add_note(f"Got type '{getFullyQualifiedName(fill)}'.")
				ex.add_note("Use 'Fill' for a text.")
				raise ex

		for name, area in (
			("headerFill", headerFill),
			("bodyFill",   bodyFill)
		):
			if area is not None and not isinstance(area, Fill):
				ex = TypeError(f"Parameter '{name}' is not of type 'Fill'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(area)}'.")
				raise ex

		for name, stroke in (
			("outline",   outline),
			("separator", separator)
		):
			if stroke is not None and not isinstance(stroke, Stroke):
				ex = TypeError(f"Parameter '{name}' is not of type 'Stroke'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(stroke)}'.")
				raise ex

		if corner is not None and not isinstance(corner, Corner):
			ex = TypeError("Parameter 'corner' is not of type 'Corner'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(corner)}'.")
			raise ex

		size = font.Size
		if rowHeight is not None:
			if not isinstance(rowHeight, (int, float)):
				ex = TypeError("Parameter 'rowHeight' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(rowHeight)}'.")
				raise ex
			elif rowHeight < size:
				ex = ValueError("Parameter 'rowHeight' is smaller than the font's size.")
				ex.add_note(f"Got value '{rowHeight}' for a font of size {size}.")
				raise ex

		for name, distance in (
			("padding",     padding),
			("columnGap",   columnGap),
			("indentation", indentation)
		):
			if distance is not None:
				if not isinstance(distance, (int, float)):
					ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(distance)}'.")
					raise ex
				elif distance < 0:
					ex = ValueError(f"Parameter '{name}' is negative.")
					ex.add_note(f"Got value '{distance}'.")
					raise ex

		characterWidth =  font.CharacterWidth
		isMonospaced =    font.IsMonospaced
		twoCharacters =   2 * characterWidth * size
		self._font =      font
		self._smallFont = Font(font.Family, self._SMALL * size, characterWidth=characterWidth, isMonospaced=isMonospaced)
		self._nameFont =  nameFont
		if nameFont is None:
			self._nameFont = Font(font.Family, size, bold=True, characterWidth=characterWidth, isMonospaced=isMonospaced)

		self._textFill =    textFill
		self._mutedFill =   mutedFill
		self._headerFill =  headerFill
		self._bodyFill =    bodyFill
		self._outline =     outline
		self._separator =   separator
		self._corner =      corner
		self._rowHeight =   1.5 * size if rowHeight is None else rowHeight
		self._padding =     0.8 * size if padding is None else padding
		self._columnGap =   twoCharacters if columnGap is None else columnGap
		self._indentation = twoCharacters if indentation is None else indentation

	@readonly
	def Font(self) -> _Font:
		"""
		Read-only property to access the font of the rows (:attr:`_font`).

		:returns: The font.
		"""
		return self._font

	@readonly
	def NameFont(self) -> _Font:
		"""
		Read-only property to access the font of the box' name (:attr:`_nameFont`).

		:returns: The font.
		"""
		return self._nameFont

	@readonly
	def TextFill(self) -> Fill:
		"""
		Read-only property to access the color of the texts (:attr:`_textFill`).

		:returns: The color.
		"""
		return self._textFill

	@readonly
	def MutedFill(self) -> Fill:
		"""
		Read-only property to access the color of the description and the headlines (:attr:`_mutedFill`).

		:returns: The color.
		"""
		return self._mutedFill

	@readonly
	def HeaderFill(self) -> Nullable[Fill]:
		"""
		Read-only property to access the area of the header (:attr:`_headerFill`).

		:returns: The area, or ``None``, if it's transparent.
		"""
		return self._headerFill

	@readonly
	def BodyFill(self) -> Nullable[Fill]:
		"""
		Read-only property to access the area of the whole box (:attr:`_bodyFill`).

		:returns: The area, or ``None``, if it's transparent.
		"""
		return self._bodyFill

	@readonly
	def Outline(self) -> Nullable[Stroke]:
		"""
		Read-only property to access the outline of the box (:attr:`_outline`).

		:returns: The outline, or ``None``, if the box has no outline.
		"""
		return self._outline

	@readonly
	def Separator(self) -> Nullable[Stroke]:
		"""
		Read-only property to access the lines above compartments and sections, and beside nested rows
		(:attr:`_separator`).

		:returns: The line, or ``None``, if no lines are drawn.
		"""
		return self._separator

	@readonly
	def Corner(self) -> Nullable[_Corner]:
		"""
		Read-only property to access the form of the box' corners (:attr:`_corner`).

		:returns: The form, or ``None`` for sharp corners.
		"""
		return self._corner

	@readonly
	def RowHeight(self) -> float:
		"""
		Read-only property to access the smallest height of a row (:attr:`_rowHeight`).

		:returns: The height.
		"""
		return self._rowHeight

	@readonly
	def Padding(self) -> float:
		"""
		Read-only property to access the distance of the texts from the left and right side of the box (:attr:`_padding`).

		:returns: The distance.
		"""
		return self._padding

	@readonly
	def ColumnGap(self) -> float:
		"""
		Read-only property to access the distance of two columns (:attr:`_columnGap`).

		:returns: The distance.
		"""
		return self._columnGap

	@readonly
	def Indentation(self) -> float:
		"""
		Read-only property to access the indentation of nested rows (:attr:`_indentation`).

		:returns: The distance.
		"""
		return self._indentation


@export
class DiagramStyle(metaclass=ExtendedType, slots=True):
	"""
	The style of a diagram: its fonts, colors, lines and distances.

	It can't be changed after creation, so any number of diagrams can share it. The other fonts and the distances follow
	from the font, if they aren't given. By default, texts and the lines of an axis have the
	:class:`~pyTooling.Cartesian2D.Drawing.CurrentColor`, while grid lines and stripes are translucent, so a diagram fits
	a light and a dark page.
	"""

	_BOLD:  ClassVar[float] = 1.1   #: Average width of a bold character, relative to the font.
	_SMALL: ClassVar[float] = 0.85  #: Size of the small font, relative to the font.

	_font:                _Font             #: Font of the categories.
	_titleFont:           _Font             #: Font of the diagram's title.
	_smallFont:           _Font             #: Font of the tick labels and the axes' titles.
	_textFill:            Fill              #: Color of the texts.
	_mutedFill:           Fill              #: Color of the axes' titles.
	_axisLine:            Nullable[Stroke]  #: Line and ticks of an axis, or ``None``.
	_gridLine:            Nullable[Stroke]  #: Lines in the plot area at the ticks of an axis, or ``None``.
	_stripeFill:          Nullable[Fill]    #: Area of every second category, or ``None``.
	_padding:             float             #: Distance of the texts from each other and from the plot area.
	_indentation:         float             #: Indentation of nested categories.
	_primaryTickLength:   float             #: Length of a tick with a label.
	_secondaryTickLength: float             #: Length of a tick between them, or ``0`` for no secondary ticks.

	def __init__(
		self,
		font:                _Font = Font("sans-serif", 9, characterWidth=0.55),
		*,
		titleFont:           Nullable[_Font] = None,
		smallFont:           Nullable[_Font] = None,
		textFill:            Fill = Fill(CurrentColor()),
		mutedFill:           Fill = Fill(RGBAColor(118, 118, 118)),
		axisLine:            Nullable[Stroke] = Stroke(1, CurrentColor()),
		gridLine:            Nullable[Stroke] = Stroke(0.5, RGBAColor(128, 128, 128, 0.35)),
		stripeFill:          Nullable[Fill] = Fill(RGBAColor(128, 128, 128, 0.08)),
		padding:             Nullable[float] = None,
		indentation:         Nullable[float] = None,
		primaryTickLength:   float = 4.0,
		secondaryTickLength: float = 0.0
	) -> None:
		"""
		Initializes a style from fonts, colors, lines and distances.

		:param font:                Optional, font of the categories. Default:
		                            ``Font("sans-serif", 9, characterWidth=0.55)``.
		:param titleFont:           Optional, font of the diagram's title. Default: ``None``, the bold font.
		:param smallFont:           Optional, font of the tick labels and the axes' titles. Default: ``None``, the font in
		                            0.85 times its size.
		:param textFill:            Optional, color of the texts. Default: ``Fill(CurrentColor())``.
		:param mutedFill:           Optional, color of the axes' titles. Default: ``Fill(RGBAColor(118, 118, 118))``,
		                            a gray.
		:param axisLine:            Optional, line and ticks of an axis, or ``None`` for no lines. Default:
		                            ``Stroke(1, CurrentColor())``.
		:param gridLine:            Optional, lines in the plot area at the primary ticks, or ``None`` for no lines.
		                            Default: ``Stroke(0.5, RGBAColor(128, 128, 128, 0.35))``, a thin translucent gray line.
		:param stripeFill:          Optional, area of every second category, or ``None`` for no stripes. Default:
		                            ``Fill(RGBAColor(128, 128, 128, 0.08))``, a translucent gray.
		:param padding:             Optional, distance of the texts from each other and from the plot area. Default:
		                            ``None``, 0.6 times the font's size.
		:param indentation:         Optional, indentation of nested categories. Default: ``None``, 1.3 times the font's
		                            size.
		:param primaryTickLength:   Optional, length of a tick with a label, or ``0`` to draw only the label. Default:
		                            ``4.0``.
		:param secondaryTickLength: Optional, length of a tick between them, or ``0`` for no secondary ticks. Default:
		                            ``0``.
		:raises ValueError:         If parameter 'font' is None.
		:raises TypeError:          If parameter 'font' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Font`.
		:raises TypeError:          If parameter 'titleFont' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Font`.
		:raises TypeError:          If parameter 'smallFont' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Font`.
		:raises ValueError:         If parameter 'textFill' is None.
		:raises TypeError:          If parameter 'textFill' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Fill`.
		:raises TypeError:          If parameter 'textFill' is of type :class:`~pyTooling.Cartesian2D.Drawing.PatternFill`.
		:raises ValueError:         If parameter 'mutedFill' is None.
		:raises TypeError:          If parameter 'mutedFill' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Fill`.
		:raises TypeError:          If parameter 'mutedFill' is of type :class:`~pyTooling.Cartesian2D.Drawing.PatternFill`.
		:raises TypeError:          If parameter 'axisLine' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Stroke`.
		:raises TypeError:          If parameter 'gridLine' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Stroke`.
		:raises TypeError:          If parameter 'stripeFill' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Fill`.
		:raises TypeError:          If parameter 'padding' is not of type :class:`float` or :class:`int`.
		:raises ValueError:         If parameter 'padding' is negative.
		:raises TypeError:          If parameter 'indentation' is not of type :class:`float` or :class:`int`.
		:raises ValueError:         If parameter 'indentation' is negative.
		:raises ValueError:         If parameter 'primaryTickLength' is None.
		:raises TypeError:          If parameter 'primaryTickLength' is not of type :class:`float` or :class:`int`.
		:raises ValueError:         If parameter 'primaryTickLength' is negative.
		:raises ValueError:         If parameter 'secondaryTickLength' is None.
		:raises TypeError:          If parameter 'secondaryTickLength' is not of type :class:`float` or :class:`int`.
		:raises ValueError:         If parameter 'secondaryTickLength' is negative.
		"""
		if font is None:
			raise ValueError("Parameter 'font' is None.")
		elif not isinstance(font, Font):
			ex = TypeError("Parameter 'font' is not of type 'Font'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(font)}'.")
			raise ex

		for name, otherFont in (
			("titleFont", titleFont),
			("smallFont", smallFont)
		):
			if otherFont is not None and not isinstance(otherFont, Font):
				ex = TypeError(f"Parameter '{name}' is not of type 'Font'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(otherFont)}'.")
				raise ex

		for name, fill in (
			("textFill",  textFill),
			("mutedFill", mutedFill)
		):
			if fill is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(fill, Fill):
				ex = TypeError(f"Parameter '{name}' is not of type 'Fill'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(fill)}'.")
				raise ex
			elif isinstance(fill, PatternFill):
				ex = TypeError(f"Parameter '{name}' is a pattern.")
				ex.add_note(f"Got type '{getFullyQualifiedName(fill)}'.")
				ex.add_note("Use 'Fill' for a text.")
				raise ex

		for name, stroke in (
			("axisLine", axisLine),
			("gridLine", gridLine)
		):
			if stroke is not None and not isinstance(stroke, Stroke):
				ex = TypeError(f"Parameter '{name}' is not of type 'Stroke'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(stroke)}'.")
				raise ex

		if stripeFill is not None and not isinstance(stripeFill, Fill):
			ex = TypeError("Parameter 'stripeFill' is not of type 'Fill'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(stripeFill)}'.")
			raise ex

		for name, distance in (
			("padding",     padding),
			("indentation", indentation)
		):
			if distance is not None:
				if not isinstance(distance, (int, float)):
					ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(distance)}'.")
					raise ex
				elif distance < 0:
					ex = ValueError(f"Parameter '{name}' is negative.")
					ex.add_note(f"Got value '{distance}'.")
					raise ex

		for name, length in (
			("primaryTickLength",   primaryTickLength),
			("secondaryTickLength", secondaryTickLength)
		):
			if length is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(length, (int, float)):
				ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(length)}'.")
				raise ex
			elif length < 0:
				ex = ValueError(f"Parameter '{name}' is negative.")
				ex.add_note(f"Got value '{length}'.")
				raise ex

		size =            font.Size
		characterWidth =  font.CharacterWidth
		self._font =      font
		self._titleFont = titleFont
		self._smallFont = smallFont
		if titleFont is None:
			self._titleFont = Font(font.Family, size, bold=True, characterWidth=self._BOLD * characterWidth)

		if smallFont is None:
			self._smallFont = Font(font.Family, self._SMALL * size, characterWidth=characterWidth)

		self._textFill =    textFill
		self._mutedFill =   mutedFill
		self._axisLine =    axisLine
		self._gridLine =    gridLine
		self._stripeFill =  stripeFill
		self._padding =     0.6 * size if padding is None else padding
		self._indentation = 1.3 * size if indentation is None else indentation

		self._primaryTickLength =   primaryTickLength
		self._secondaryTickLength = secondaryTickLength

	@readonly
	def Font(self) -> _Font:
		"""
		Read-only property to access the font of the categories (:attr:`_font`).

		:returns: The font.
		"""
		return self._font

	@readonly
	def TitleFont(self) -> _Font:
		"""
		Read-only property to access the font of the diagram's title (:attr:`_titleFont`).

		:returns: The font.
		"""
		return self._titleFont

	@readonly
	def SmallFont(self) -> _Font:
		"""
		Read-only property to access the font of the tick labels and the axes' titles (:attr:`_smallFont`).

		:returns: The font.
		"""
		return self._smallFont

	@readonly
	def TextFill(self) -> Fill:
		"""
		Read-only property to access the color of the texts (:attr:`_textFill`).

		:returns: The color.
		"""
		return self._textFill

	@readonly
	def MutedFill(self) -> Fill:
		"""
		Read-only property to access the color of the axes' titles (:attr:`_mutedFill`).

		:returns: The color.
		"""
		return self._mutedFill

	@readonly
	def AxisLine(self) -> Nullable[Stroke]:
		"""
		Read-only property to access the line and ticks of an axis (:attr:`_axisLine`).

		:returns: The line, or ``None``, if no lines are drawn.
		"""
		return self._axisLine

	@readonly
	def GridLine(self) -> Nullable[Stroke]:
		"""
		Read-only property to access the lines in the plot area at the primary ticks (:attr:`_gridLine`).

		:returns: The line, or ``None``, if no lines are drawn.
		"""
		return self._gridLine

	@readonly
	def StripeFill(self) -> Nullable[Fill]:
		"""
		Read-only property to access the area of every second category (:attr:`_stripeFill`).

		:returns: The area, or ``None``, if no stripes are drawn.
		"""
		return self._stripeFill

	@readonly
	def Padding(self) -> float:
		"""
		Read-only property to access the distance of the texts from each other and from the plot area (:attr:`_padding`).

		:returns: The distance.
		"""
		return self._padding

	@readonly
	def Indentation(self) -> float:
		"""
		Read-only property to access the indentation of nested categories (:attr:`_indentation`).

		:returns: The distance.
		"""
		return self._indentation

	@readonly
	def PrimaryTickLength(self) -> float:
		"""
		Read-only property to access the length of a tick with a label (:attr:`_primaryTickLength`).

		:returns: The length.
		"""
		return self._primaryTickLength

	@readonly
	def SecondaryTickLength(self) -> float:
		"""
		Read-only property to access the length of a tick between those with a label (:attr:`_secondaryTickLength`).

		:returns: The length.
		"""
		return self._secondaryTickLength
