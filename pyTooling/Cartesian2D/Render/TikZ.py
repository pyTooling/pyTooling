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
Render a drawing of :mod:`pyTooling.Cartesian2D.Drawing` as a :term:`TikZ` picture.

.. code-block:: python

   from pathlib import Path
   from pyTooling.Cartesian2D.Render.TikZ import TikZRenderer

   tikz = TikZRenderer(canvas).Render()
   TikZRenderer(canvas).Write(Path("Example.tex"))

The output is a ``tikzpicture`` environment and needs no third-party package; a LaTeX document needs only
``\\usepackage{tikz}``. A group is a ``scope``, moved and rotated by its options, the same drawing gives the same text.

.. hint::

   See :ref:`high-level help <RENDER/Cartesian2D/TikZ>` for explanations and usage examples.
"""
from __future__                    import annotations

from math                          import atan2, degrees
from re                            import Pattern, compile as re_compile, escape as re_escape
from typing                        import ClassVar, Iterator, Mapping, Optional as Nullable, Union

from pyTooling.Decorators          import export, readonly
from pyTooling.Common              import getFullyQualifiedName, StringEnum
from pyTooling.Warning             import WarningCollector
from pyTooling                     import Cartesian2D
from pyTooling.Cartesian2D         import Point2D, BaseVector2D, Offset2D, Element2D, Segment2D
from pyTooling.Cartesian2D.Groups  import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Shapes  import Port, Label
from pyTooling.Cartesian2D.Drawing import TextAlignment, LineStyle, FontStyle, Color, CurrentColor, Stroke, Fill, \
                                          StyleMixin, PatternFill, HatchFill, CrossHatchFill, DotFill, LineSegment2D, \
                                          ArcSegment2D, EllipticalArcSegment2D, QuadraticBezierSegment2D, \
                                          CubicBezierSegment2D, Polygon, Triangle, RightTriangle, IsoscelesTriangle, \
                                          EquilateralTriangle, Trapezium, Parallelogram, Rectangle, Square, Rhombus, \
                                          Kite, Circle, Ellipse, RegularPolygon, CorneredPolygon, CircularSector, \
                                          CircularSegment, Annulus, AnnularSector, EllipticalSector, \
                                          EllipticalSegment, Path as DrawablePath, Polyline, Text
from pyTooling.Cartesian2D.Render  import Renderer, UnsupportedCharacterWarning


@export
class TikZFormat(StringEnum):
	"""File format of a :class:`TikZRenderer`, by file suffix; both hold the same ``tikzpicture`` environment."""

	TeX =  "tex"   #: A LaTeX file.
	TikZ = "tikz"  #: A TikZ picture, e.g. for ``\input`` or ``\includestandalone``.


@export
class TikZRenderer(Renderer[str, str]):
	"""
	Renders a canvas, a group or a drawable element as a TikZ picture.

	One unit of the coordinates is one point (``x=1pt, y=1pt``). On a canvas with the y-axis pointing down, the
	y-coordinates are negated, so the drawing isn't upside down. A ``\\useasboundingbox`` sets the picture's size to the
	drawn area.

	A color is written as an RGB color of the LaTeX package ``xcolor`` with an opacity option, if it is translucent;
	:class:`CurrentColor <pyTooling.Cartesian2D.Drawing.CurrentColor>` is TikZ's current color, so the picture takes the
	color of the surrounding text. A font's family is mapped to a LaTeX font command by :attr:`FontFamilies`.

	A pattern (:class:`~pyTooling.Cartesian2D.Drawing.PatternFill`) is drawn as lines by the option ``path
	picture``, which cuts them off at the area's border. It needs no TikZ library.

	A text's lines are nodes anchored on their baselines. TikZ can't outline the glyphs of a text, so a text with a
	stroke raises :exc:`ValueError`.

	LaTeX accepts no control characters. An empty box is drawn at the place of such a character, and an
	:class:`~pyTooling.Cartesian2D.Render.UnsupportedCharacterWarning` reports it. Any other character is written as is,
	also an emoji; whether it's typeset depends on the LaTeX engine and the fonts of the document. :attr:`Characters` can
	name LaTeX code for a character, which is written instead.
	"""

	FORMATS: ClassVar[type[TikZFormat]] = TikZFormat  #: The file formats this renderer writes, by file suffix.

	FONT_FAMILIES: ClassVar[dict[str, str]] = {
		"monospace":  r"\ttfamily",
		"sans-serif": r"\sffamily",
		"serif":      r"\rmfamily"
	}  #: The default LaTeX font command per font family: the generic families of CSS.

	_ANCHORS: ClassVar[dict[TextAlignment, str]] = {
		TextAlignment.Left:   "base west",
		TextAlignment.Center: "base",
		TextAlignment.Right:  "base east"
	}  #: Anchor of a line's node per alignment.
	_FONT_STYLES: ClassVar[dict[FontStyle, str]] = {
		FontStyle.Upright: "",
		FontStyle.Italic:  r"\itshape",
		FontStyle.Slanted: r"\slshape"
	}  #: LaTeX font command per posture of the letters.
	_SPECIAL_CHARACTERS: ClassVar[dict[int, str]] = str.maketrans({
		"\\": r"\textbackslash{}",
		"{":  r"\{",
		"}":  r"\}",
		"_":  r"\_",
		"#":  r"\#",
		"%":  r"\%",
		"&":  r"\&",
		"$":  r"\$",
		"~":  r"\textasciitilde{}",
		"^":  r"\textasciicircum{}",
		"\u202F": r"\,",
		"⁻":  r"\textsuperscript{\textminus}",
		"⁰":  r"\textsuperscript{0}",
		"¹":  r"\textsuperscript{1}",
		"²":  r"\textsuperscript{2}",
		"³":  r"\textsuperscript{3}",
		"⁴":  r"\textsuperscript{4}",
		"⁵":  r"\textsuperscript{5}",
		"⁶":  r"\textsuperscript{6}",
		"⁷":  r"\textsuperscript{7}",
		"⁸":  r"\textsuperscript{8}",
		"⁹":  r"\textsuperscript{9}"
	})  #: Translation table for special characters of LaTeX, and for characters missing in its standard fonts.
	_UNSUPPORTED:        ClassVar[str] = (
		r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F\uD800-\uDFFF]"
	)  #: Pattern of a character replaced by a box: a control character, or a surrogate.
	_BOX:                ClassVar[str] = (
		r"{\fboxsep=0pt\framebox[0.55em]{\rule{0pt}{0.7em}}}"
	)  #: LaTeX code of the empty box drawn for a character, which can't be typeset.

	_fontFamilies: dict[str, str]  #: LaTeX font command per font family.
	_characters:   dict[str, str]  #: LaTeX code per character.
	_replaced:     Pattern[str]    #: Pattern of the characters written as LaTeX code or as an empty box.
	_yFactor:      int             #: Factor turning a y-coordinate of the drawing into the picture's: ``-1`` or ``1``.

	def __init__(
		self,
		element:      Union[Canvas2D, Element2D],
		*,
		margin:       float = 0.0,
		fontFamilies: Nullable[Mapping[str, str]] = None,
		characters:   Nullable[Mapping[str, str]] = None
	) -> None:
		"""
		Initializes a TikZ renderer for a canvas, a group or a drawable element.

		:param element:      The canvas, group or drawable element to draw.
		:param margin:       Optional, space added on each side of the drawn area. Default: ``0.0``.
		:param fontFamilies: Optional, LaTeX font command per font family, like ``{"monospace": r"\\ttfamily"}``. Default:
		                     ``None``, the generic families of :attr:`FONT_FAMILIES`.
		:param characters:   Optional, LaTeX code per character, like ``{"→": r"$\\rightarrow$"}``. Default: ``None``, no
		                     characters.
		:raises ValueError:  If parameter 'element' is None.
		:raises TypeError:   If parameter 'element' is not of type :class:`~pyTooling.Cartesian2D.Groups.Canvas2D` or
		                     :class:`~pyTooling.Cartesian2D.Element2D`.
		:raises ValueError:  If parameter 'margin' is None.
		:raises TypeError:   If parameter 'margin' is not of type :class:`float` or :class:`int`.
		:raises ValueError:  If parameter 'margin' is negative.
		:raises TypeError:   If parameter 'fontFamilies' is not a mapping.
		:raises TypeError:   If a key of parameter 'fontFamilies' is not of type :class:`str`.
		:raises TypeError:   If a value of parameter 'fontFamilies' is not of type :class:`str`.
		:raises TypeError:   If parameter 'characters' is not a mapping.
		:raises TypeError:   If a key of parameter 'characters' is not of type :class:`str`.
		:raises ValueError:  If a key of parameter 'characters' is empty.
		:raises TypeError:   If a value of parameter 'characters' is not of type :class:`str`.
		"""
		super().__init__(element, margin=margin)

		if fontFamilies is None:
			fontFamilies = self.FONT_FAMILIES
		elif not isinstance(fontFamilies, Mapping):
			ex = TypeError("Parameter 'fontFamilies' is not a mapping.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fontFamilies)}'.")
			raise ex
		else:
			for family, command in fontFamilies.items():
				if not isinstance(family, str):
					ex = TypeError("A key of parameter 'fontFamilies' is not of type 'str'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(family)}'.")
					raise ex
				elif not isinstance(command, str):
					ex = TypeError("A value of parameter 'fontFamilies' is not of type 'str'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(command)}' for font family '{family}'.")
					raise ex

		if characters is None:
			characters = {}
		elif not isinstance(characters, Mapping):
			ex = TypeError("Parameter 'characters' is not a mapping.")
			ex.add_note(f"Got type '{getFullyQualifiedName(characters)}'.")
			raise ex
		else:
			for character, code in characters.items():
				if not isinstance(character, str):
					ex = TypeError("A key of parameter 'characters' is not of type 'str'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(character)}'.")
					raise ex
				elif character == "":
					raise ValueError("A key of parameter 'characters' is empty.")
				elif not isinstance(code, str):
					ex = TypeError("A value of parameter 'characters' is not of type 'str'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(code)}' for character '{character}'.")
					raise ex

		patterns = [re_escape(character) for character in sorted(characters, key=len, reverse=True)]
		patterns.append(self._UNSUPPORTED)

		self._fontFamilies = dict(fontFamilies)
		self._characters =   dict(characters)
		self._replaced =     re_compile("|".join(patterns))
		self._yFactor =      1 if self._direction is YAxisDirection.Up else -1

	@readonly
	def FontFamilies(self) -> dict[str, str]:
		"""
		Read-only property to access the LaTeX font command per font family (:attr:`_fontFamilies`).

		:returns: The font command per font family.
		"""
		return self._fontFamilies

	@readonly
	def Characters(self) -> dict[str, str]:
		"""
		Read-only property to access the LaTeX code per character (:attr:`_characters`).

		:returns: The LaTeX code per character.
		"""
		return self._characters

	def Render(self) -> str:
		"""
		Render the drawing as a TikZ picture.

		A character, which LaTeX can't typeset, is reported by an
		:class:`~pyTooling.Cartesian2D.Render.UnsupportedCharacterWarning`.

		:returns:                The ``tikzpicture`` environment as text.
		:raises EmptyGroupError: If the drawn area is the bounding box of a canvas or group without children.
		:raises TypeError:       If the drawing holds an element, which isn't drawable.
		:raises TypeError:       If the drawing holds an area with a pattern of an unknown class.
		:raises ValueError:      If the drawing holds a text with a stroke.
		:raises ValueError:      If the drawing holds a text with a font family, which :attr:`FontFamilies` doesn't map.
		"""
		extent = self.Extent
		number = self._FormatNumber
		lines = [
			"\\begin{tikzpicture}[x=1pt, y=1pt]",
			f"\t\\useasboundingbox ({number(extent._minX)},{number(self._yFactor * extent._minY)}) "
			f"rectangle ({number(extent._maxX)},{number(self._yFactor * extent._maxY)});"
		]
		element = self._element
		if isinstance(element, Canvas2D) and element._rotation == 0:
			for child in element._children:
				for line in self._RenderElement(child):
					lines.append(f"\t{line}")
		elif isinstance(element, Canvas2D):
			lines.append(f"\t\\begin{{scope}}{self._Transform(Offset2D(0, 0), element._rotation)}")
			for child in element._children:
				for line in self._RenderElement(child):
					lines.append(f"\t\t{line}")

			lines.append("\t\\end{scope}")
		else:
			transform = self._Transform(self._AbsoluteOffset(element), self._AbsoluteRotation(element))
			lines.append(f"\t\\begin{{scope}}{transform}")
			for line in self._RenderElement(element):
				lines.append(f"\t\t{line}")

			lines.append("\t\\end{scope}")

		lines.append("\\end{tikzpicture}")
		return "\n".join(lines) + "\n"

	def _Encode(self, fileFormat: TikZFormat) -> bytes:
		"""
		Render the drawing as the content of a LaTeX file.

		:param fileFormat: The file format, a member of :class:`TikZFormat`.
		:returns:          The ``tikzpicture`` environment, encoded in UTF-8.
		"""
		return self.Render().encode("utf-8")

	def _Point(self, point: Point2D) -> str:
		"""
		Write a point's coordinates in the picture.

		:param point: The point.
		:returns:     The coordinates as ``(x,y)``.
		"""
		return f"({self._FormatNumber(point._x)},{self._FormatNumber(self._yFactor * point._y)})"

	def _Transform(self, offset: Offset2D, rotation: float) -> str:
		"""
		Write the options rotating a scope by an angle, then moving it by an offset.

		With the y-coordinates negated, the angle of ``rotate`` is negated too, so a counterclockwise rotation on a canvas
		with the y-axis pointing up stays counterclockwise in the picture. A rotated scope adds ``transform shape``, so the
		nodes of a text are rotated too.

		:param offset:   The offset.
		:param rotation: The angle in degrees, counterclockwise with the y-axis up.
		:returns:        The options ``shift``, ``rotate`` and ``transform shape`` in brackets, or an empty string for a
		                 zero offset and angle.
		"""
		number =  self._FormatNumber
		options = []
		if offset._xOffset != 0 or offset._yOffset != 0:
			options.append(f"shift={{({number(offset._xOffset)},{number(self._yFactor * offset._yOffset)})}}")

		if (angle := number(self._yFactor * rotation)) != "0":
			options.append(f"rotate={angle}")
			options.append("transform shape")

		return f"[{', '.join(options)}]" if len(options) > 0 else ""

	def _Paint(self, name: str, color: Color) -> list[str]:
		"""
		Write the options painting with a color: the color and, if it's translucent, its opacity.

		:param name:  Name of the option, ``draw``, ``fill`` or ``text``.
		:param color: The color.
		:returns:     The options, ``draw`` and ``fill`` alone for the current color, no option for a text in the current
		              color.
		"""
		if isinstance(color, CurrentColor):
			return [] if name == "text" else [name]

		rgba =    color.ToRGBA()
		options = [f"{name}={{rgb,255:red,{rgba._red};green,{rgba._green};blue,{rgba._blue}}}"]
		if rgba._alpha != 1.0:
			options.append(f"{name} opacity={self._FormatNumber(rgba._alpha)}")

		return options

	def _Options(self, stroke: Nullable[Stroke], fill: Nullable[Fill]) -> str:
		"""
		Write the options of a path drawing an element's stroke and fill.

		:param stroke: The element's stroke, or ``None`` for no outline.
		:param fill:   The element's fill, or ``None`` for a transparent area.
		:returns:      The options in brackets, or an empty string if there are none.
		"""
		options = []
		if stroke is not None:
			options.extend(self._Paint("draw", stroke._color))
			options.append(f"line width={self._FormatNumber(stroke._width)}pt")
			if stroke._lineStyle is not LineStyle.Solid:
				dash, gap = self._DashPattern(stroke)
				options.append(f"dash pattern=on {self._FormatNumber(dash)}pt off {self._FormatNumber(gap)}pt")

		if fill is not None:
			options.extend(self._Paint("fill", fill._color))

		return f"[{', '.join(options)}]" if len(options) > 0 else ""

	def _AreaOptions(self, element: StyleMixin) -> str:
		"""
		Write the options of a path drawing the stroke and fill of an element, whose area can be filled by a pattern.

		:param element:    The element.
		:returns:          The options in brackets, or an empty string if there are none.
		:raises TypeError: If the element is filled by a pattern of an unknown class.
		"""
		fill = element._fill
		if not isinstance(fill, PatternFill):
			return self._Options(element._stroke, fill)

		options = self._Options(element._stroke, None if fill._background is None else Fill(fill._background))
		picture = f"path picture={{{self._Pattern(element, fill)}}}"
		return f"[{picture}]" if options == "" else f"{options[:-1]}, {picture}]"

	def _Pattern(self, element: StyleMixin, fill: PatternFill) -> str:
		"""
		Write the path drawing a pattern in an element's area: the lines or dots in its bounding box.

		TikZ draws it between the background and the outline, and cuts it off at the area's border. The pattern inherits the
		options of the element's path, so it sets its own opacity and dash pattern.

		A row of dots is a line with dashes of no length and round ends, as LaTeX is much slower for a circle per dot.

		:param element:    The element.
		:param fill:       The pattern.
		:returns:          The path.
		:raises TypeError: If the pattern is of an unknown class.
		"""
		angle, box, columns, rows = self._PatternGrid(element, fill)
		number =   self._FormatNumber
		distance = number(fill._distance)
		y =        rows[0] if self._yFactor > 0 else -rows[-1]
		bottom =   box._minY if self._yFactor > 0 else -box._maxY
		top =      box._maxY if self._yFactor > 0 else -box._minY
		column =   f"{{{number(columns[0])}+{distance}*\\x}}"
		row =      f"{{{number(y)}+{distance}*\\y}}"
		forX =     f"\\foreach \\x in {{0,...,{len(columns) - 1}}}"
		forY =     f"\\foreach \\y in {{0,...,{len(rows) - 1}}}"
		if isinstance(fill, DotFill):
			end =        number(columns[-1] + fill._distance / 4)
			options =    [
				f"line width={number(2 * fill._radius)}pt", "line cap=round", f"dash pattern=on 0pt off {distance}pt"
			]
			operations = [f"{forY} {{({number(columns[0])},{row}) -- ({end},{row})}}"]
		elif isinstance(fill, HatchFill):
			options =    [f"line width={number(fill._lineWidth)}pt", "solid"]
			operations = [f"{forY} {{({number(box._minX)},{row}) -- ({number(box._maxX)},{row})}}"]
			if isinstance(fill, CrossHatchFill):
				operations.append(f"{forX} {{({column},{number(bottom)}) -- ({column},{number(top)})}}")
		else:
			ex = TypeError(f"Pattern is not supported by '{self.__class__.__name__}'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fill)}'.")
			raise ex

		color = fill._color
		if isinstance(color, CurrentColor):
			paint = ["draw=.", "draw opacity=1"]
		else:
			paint = self._Paint("draw", color)
			if len(paint) == 1:
				paint.append("draw opacity=1")

		if (turn := number(self._yFactor * angle)) != "0":
			options.append(f"rotate={turn}")

		return f"\\path[{', '.join((*paint, *options))}] {' '.join(operations)};"

	def _SegmentOperation(self, segment: Segment2D) -> str:
		"""
		Write the path operation drawing a segment from its start point.

		A quadratic Bezier segment is written as the cubic one with the same curve, as TikZ's ``.. controls (c) ..`` uses
		one control point twice.

		:param segment:    The line segment, arc segment, elliptical arc segment or Bezier segment.
		:returns:          The operation and its target.
		:raises TypeError: If parameter 'segment' is not a line segment, arc segment, elliptical arc segment or Bezier
		                   segment.
		"""
		if isinstance(segment, Cartesian2D.LineSegment2D):
			return f"-- {self._Point(segment._end)}"
		elif isinstance(segment, Cartesian2D.ArcSegment2D):
			number = self._FormatNumber
			return (
				f"arc[start angle={number(self._yFactor * degrees(segment.StartAngle))}, "
				f"delta angle={number(self._yFactor * degrees(segment.SweepAngle))}, radius={number(segment.Radius)}]"
			)
		elif isinstance(segment, Cartesian2D.EllipticalArcSegment2D):
			startAngle, sweepAngle = segment._Angles()
			return self._EllipticalArcOperation(
				segment._firstRadius,
				segment._secondRadius,
				segment._axisDirection,
				startAngle,
				sweepAngle
			)
		elif isinstance(segment, Cartesian2D.QuadraticBezierSegment2D):
			start =   segment._start
			control = segment._controlPoints[0]
			end =     segment._end
			first =   Point2D(start._x + 2 * (control._x - start._x) / 3, start._y + 2 * (control._y - start._y) / 3)
			second =  Point2D(end._x + 2 * (control._x - end._x) / 3, end._y + 2 * (control._y - end._y) / 3)
			return f".. controls {self._Point(first)} and {self._Point(second)} .. {self._Point(end)}"
		elif isinstance(segment, Cartesian2D.CubicBezierSegment2D):
			controlPoints = segment._controlPoints
			return (
				f".. controls {self._Point(controlPoints[0])} and {self._Point(controlPoints[1])} .. "
				f"{self._Point(segment._end)}"
			)

		ex = TypeError(f"Segment is not supported by '{self.__class__.__name__}'.")
		ex.add_note(f"Got type '{getFullyQualifiedName(segment)}'.")
		raise ex

	def _EllipticalArcOperation(
		self,
		firstRadius:  float,
		secondRadius: float,
		direction:    BaseVector2D,
		startAngle:   float,
		sweepAngle:   float
	) -> str:
		"""
		Write the path operation drawing an elliptical arc from its start point: an ``arc`` with both radii.

		An arc with a tilted first axis is written in a scope inside the path, ``{[rotate=...] arc[...]}``: the rotation
		turns the arc's axes, while it starts at the current point.

		:param firstRadius:  Radius of the ellipse along its first axis.
		:param secondRadius: Radius of the ellipse along its second axis.
		:param direction:    Unit direction of the ellipse's first axis.
		:param startAngle:   Parametric angle of the arc's start point in degrees.
		:param sweepAngle:   Parametric angle the arc sweeps in degrees, positive counterclockwise, negative clockwise.
		:returns:            The operation.
		"""
		number = self._FormatNumber
		angle =  number(degrees(atan2(self._yFactor * direction._yOffset, direction._xOffset)))
		arc =    (
			f"arc[start angle={number(self._yFactor * startAngle)}, delta angle={number(self._yFactor * sweepAngle)}, "
			f"x radius={number(firstRadius)}, y radius={number(secondRadius)}]"
		)
		return arc if angle == "0" else f"{{[rotate={angle}] {arc}}}"

	def _RenderLineSegment(self, segment: LineSegment2D) -> Iterator[str]:
		"""
		Render a drawable line segment as a path of one line.

		:param segment: The line segment.
		:returns:       The element's line.
		"""
		yield (
			f"\\path{self._Options(segment._stroke, None)} {self._Point(segment._start)} "
			f"{self._SegmentOperation(segment)};"
		)

	def _RenderArcSegment(self, segment: ArcSegment2D) -> Iterator[str]:
		"""
		Render a drawable arc segment as a path of one arc.

		:param segment: The arc segment.
		:returns:       The element's line.
		"""
		yield (
			f"\\path{self._Options(segment._stroke, None)} {self._Point(segment._start)} "
			f"{self._SegmentOperation(segment)};"
		)

	def _RenderEllipticalArcSegment(self, segment: EllipticalArcSegment2D) -> Iterator[str]:
		"""
		Render a drawable elliptical arc segment as a path of one elliptical arc.

		:param segment: The elliptical arc segment.
		:returns:       The element's line.
		"""
		yield (
			f"\\path{self._Options(segment._stroke, None)} {self._Point(segment._start)} "
			f"{self._SegmentOperation(segment)};"
		)

	def _RenderQuadraticBezierSegment(self, segment: QuadraticBezierSegment2D) -> Iterator[str]:
		"""
		Render a drawable quadratic Bezier segment as a path of one curve.

		:param segment: The quadratic Bezier segment.
		:returns:       The element's line.
		"""
		yield (
			f"\\path{self._Options(segment._stroke, None)} {self._Point(segment._start)} "
			f"{self._SegmentOperation(segment)};"
		)

	def _RenderCubicBezierSegment(self, segment: CubicBezierSegment2D) -> Iterator[str]:
		"""
		Render a drawable cubic Bezier segment as a path of one curve.

		:param segment: The cubic Bezier segment.
		:returns:       The element's line.
		"""
		yield (
			f"\\path{self._Options(segment._stroke, None)} {self._Point(segment._start)} "
			f"{self._SegmentOperation(segment)};"
		)

	def _RenderPolygon(
		self,
		polygon: Union[
			Polygon, Triangle, RightTriangle, IsoscelesTriangle, EquilateralTriangle, Trapezium, Parallelogram, Rectangle,
			Square, Rhombus, Kite, RegularPolygon
		]
	) -> Iterator[str]:
		"""
		Render a drawable polygon, trapezium, rectangle or square as a closed path of lines.

		:param polygon: The polygon.
		:returns:       The element's line.
		"""
		corners = " -- ".join(self._Point(point) for point in polygon._points)
		yield f"\\path{self._AreaOptions(polygon)} {corners} -- cycle;"

	def _RenderCorneredPolygon(self, polygon: CorneredPolygon) -> Iterator[str]:
		"""
		Render a drawable cornered polygon as a closed path of its outline, with an operation per segment.

		:param polygon: The cornered polygon.
		:returns:       The element's line.
		"""
		segments =   polygon.Outline._segments
		operations = [self._Point(segments[0]._start)]
		for segment in segments:
			operations.append(self._SegmentOperation(segment))

		operations.append("-- cycle")

		yield f"\\path{self._AreaOptions(polygon)} {' '.join(operations)};"

	def _RenderCircle(self, circle: Circle) -> Iterator[str]:
		"""
		Render a drawable circle as a path with a ``circle`` operation.

		:param circle: The circle.
		:returns:      The element's line.
		"""
		yield (
			f"\\path{self._AreaOptions(circle)} {self._Point(circle._center)} "
			f"circle[radius={self._FormatNumber(circle._radius)}];"
		)

	def _RenderEllipse(self, ellipse: Ellipse) -> Iterator[str]:
		"""
		Render a drawable ellipse as a path with an ``ellipse`` operation, rotated in the direction of its first axis.

		:param ellipse: The ellipse.
		:returns:       The element's line.
		"""
		number =    self._FormatNumber
		direction = ellipse._axisDirection
		angle =     number(degrees(atan2(self._yFactor * direction._yOffset, direction._xOffset)))
		rotation =  "" if angle == "0" else f", rotate={angle}"
		yield (
			f"\\path{self._AreaOptions(ellipse)} {self._Point(ellipse._center)} "
			f"ellipse[x radius={number(ellipse._firstRadius)}, y radius={number(ellipse._secondRadius)}{rotation}];"
		)

	def _RenderCircularSector(self, sector: CircularSector) -> Iterator[str]:
		"""
		Render a drawable circular sector as a closed path: a line from the center and an ``arc`` operation.

		:param sector: The circular sector.
		:returns:      The element's line.
		"""
		number = self._FormatNumber
		yield (
			f"\\path{self._AreaOptions(sector)} {self._Point(sector._center)} "
			f"-- {self._Point(sector._ArcPoint(sector._startAngle))} "
			f"arc[start angle={number(self._yFactor * sector._startAngle)}, "
			f"delta angle={number(self._yFactor * sector._sweepAngle)}, radius={number(sector._radius)}] -- cycle;"
		)

	def _RenderCircularSegment(self, segment: CircularSegment) -> Iterator[str]:
		"""
		Render a drawable circular segment as a closed path: an ``arc`` operation and the chord back.

		:param segment: The circular segment.
		:returns:       The element's line.
		"""
		number = self._FormatNumber
		yield (
			f"\\path{self._AreaOptions(segment)} {self._Point(segment._ArcPoint(segment._startAngle))} "
			f"arc[start angle={number(self._yFactor * segment._startAngle)}, "
			f"delta angle={number(self._yFactor * segment._sweepAngle)}, radius={number(segment._radius)}] -- cycle;"
		)

	def _RenderAnnulus(self, annulus: Annulus) -> Iterator[str]:
		"""
		Render a drawable annulus as a path of two ``circle`` operations, filled by the ``even odd rule``.

		The even-odd rule leaves the inner circle, the hole, free; the stroke draws both circles.

		:param annulus: The annulus.
		:returns:       The element's line.
		"""
		number =  self._FormatNumber
		center =  self._Point(annulus._center)
		options = self._AreaOptions(annulus)
		yield (
			f"\\path[even odd rule{'' if options == '' else ', ' + options[1:-1]}] "
			f"{center} circle[radius={number(annulus._outerRadius)}] {center} circle[radius={number(annulus._innerRadius)}];"
		)

	def _RenderAnnularSector(self, sector: AnnularSector) -> Iterator[str]:
		"""
		Render a drawable annular sector as a closed path: the outer ``arc``, a line and the inner ``arc`` back.

		:param sector: The annular sector.
		:returns:      The element's line.
		"""
		number =   self._FormatNumber
		endAngle = sector._startAngle + sector._sweepAngle
		sweep =    number(self._yFactor * sector._sweepAngle)
		yield (
			f"\\path{self._AreaOptions(sector)} "
			f"{self._Point(sector._PointAt(sector._outerRadius, sector._startAngle))} "
			f"arc[start angle={number(self._yFactor * sector._startAngle)}, delta angle={sweep}, "
			f"radius={number(sector._outerRadius)}] -- {self._Point(sector._PointAt(sector._innerRadius, endAngle))} "
			f"arc[start angle={number(self._yFactor * endAngle)}, delta angle={number(-self._yFactor * sector._sweepAngle)}, "
			f"radius={number(sector._innerRadius)}] -- cycle;"
		)

	def _RenderEllipticalSector(self, sector: EllipticalSector) -> Iterator[str]:
		"""
		Render a drawable elliptical sector as a closed path: a line from the center and an elliptical ``arc`` operation.

		The ``arc``'s angles are the sector's parametric angles; a sector with a tilted first axis rotates the ``arc`` in a
		scope inside the path.

		:param sector: The elliptical sector.
		:returns:      The element's line.
		"""
		arc = self._EllipticalArcOperation(
			sector._firstRadius,
			sector._secondRadius,
			sector._axisDirection,
			sector._startAngle,
			sector._sweepAngle
		)
		yield (
			f"\\path{self._AreaOptions(sector)} {self._Point(sector._center)} -- "
			f"{self._Point(sector._ArcPoint(sector._startAngle))} {arc} -- cycle;"
		)

	def _RenderEllipticalSegment(self, segment: EllipticalSegment) -> Iterator[str]:
		"""
		Render a drawable elliptical segment as a closed path: an elliptical ``arc`` operation and the chord back.

		The ``arc``'s angles are the segment's parametric angles; a segment with a tilted first axis rotates the ``arc`` in
		a scope inside the path.

		:param segment: The elliptical segment.
		:returns:       The element's line.
		"""
		arc = self._EllipticalArcOperation(
			segment._firstRadius,
			segment._secondRadius,
			segment._axisDirection,
			segment._startAngle,
			segment._sweepAngle
		)
		yield (
			f"\\path{self._AreaOptions(segment)} "
			f"{self._Point(segment._ArcPoint(segment._startAngle))} {arc} -- cycle;"
		)

	def _RenderPath(self, path: Union[DrawablePath, Polyline]) -> Iterator[str]:
		"""
		Render a drawable path or polyline as a path with an operation per segment.

		:param path: The path.
		:returns:    The element's line.
		"""
		operations = [self._Point(path._segments[0]._start)]
		for segment in path._segments:
			operations.append(self._SegmentOperation(segment))

		if path._closed:
			operations.append("-- cycle")

		yield f"\\path{self._AreaOptions(path)} {' '.join(operations)};"

	def _RenderText(self, text: Text) -> Iterator[str]:
		"""
		Render a text as a node per line, anchored on the line's baseline.

		:param text:        The text.
		:returns:           A line per line of the text.
		:raises ValueError: If the text has a stroke.
		:raises ValueError: If the text's font family isn't mapped by :attr:`FontFamilies`. |br|
		                    Add the family to parameter 'fontFamilies'.
		"""
		if text._stroke is not None:
			ex = ValueError(f"Text with a stroke is not supported by '{self.__class__.__name__}'.")
			ex.add_note(f"Got {text!r}.")
			raise ex

		font = text._font
		try:
			family = self._fontFamilies[font._family]
		except KeyError as cause:
			ex = ValueError(f"Font family is not supported by '{self.__class__.__name__}'.")
			ex.add_note(f"Got font family '{font._family}'.")
			ex.add_note("Add the family to parameter 'fontFamilies'.")
			raise ex from cause

		number =   self._FormatNumber
		size =     number(font._size)
		commands = [f"\\fontsize{{{size}}}{{{number(font._size * text._lineHeight)}}}\\selectfont", family]
		if font._bold:
			commands.append(r"\bfseries")

		if font._fontStyle is not FontStyle.Upright:
			commands.append(self._FONT_STYLES[font._fontStyle])

		if font._smallCaps:
			commands.append(r"\scshape")

		options = [
			f"anchor={self._ANCHORS[text._alignment]}",
			"inner sep=0pt",
			"outer sep=0pt",
			f"font={''.join(commands)}"
		]
		if text._fill is None:
			options.append("text opacity=0")
		else:
			options.extend(self._Paint("text", text._fill._color))

		if (angle := number(self._yFactor * text._rotation)) != "0":
			options.append(f"rotate={angle}")

		for line, (x, y) in zip(text.Lines, self._LineAnchors(text)):
			yield (
				f"\\node[{', '.join(options)}] at ({number(x)},{number(self._yFactor * y)}) "
				f"{{{self._EncodeText(line)}}};"
			)

	def _EncodeText(self, line: str) -> str:
		"""
		Write a line of a text as LaTeX code.

		The special characters of LaTeX are escaped. A character of :attr:`Characters` is written as its LaTeX code, and a
		control character as an empty box, which is reported by an
		:class:`~pyTooling.Cartesian2D.Render.UnsupportedCharacterWarning`.

		:param line: The line.
		:returns:    The LaTeX code.
		"""
		code =     ""
		position = 0
		for match in self._replaced.finditer(line):
			character = match[0]
			code +=     line[position:match.start()].translate(self._SPECIAL_CHARACTERS)
			position =  match.end()
			if character in self._characters:
				code += self._characters[character]
				continue

			code += self._BOX
			WarningCollector.Raise(UnsupportedCharacterWarning(
				f"Character {character!a} can't be typeset by LaTeX.", character=character, text=line
			), notes=(
				f"Got text {line!r}.",
				"An empty box is drawn at its place.",
				"Name LaTeX code for the character by parameter 'characters'."
			))

		return code + line[position:].translate(self._SPECIAL_CHARACTERS)

	def _RenderGroup(self, group: Group2D) -> Iterator[str]:
		"""
		Render a group as a ``scope``, rotated by its rotation and moved by its offset, holding its children, the markers
		of its ports and its labels.

		:param group:      The group.
		:returns:          The group's lines, its children indented.
		:raises TypeError: If the group holds an element, which isn't drawable.
		"""
		yield f"\\begin{{scope}}{self._Transform(group._offset, group._rotation)}"
		for child in group._children:
			for line in self._RenderElement(child):
				yield f"\t{line}"

		for line in self._RenderMarkers(group):
			yield f"\t{line}"

		for line in self._RenderLabels(group):
			yield f"\t{line}"

		yield "\\end{scope}"

	def _RenderMarker(self, port: Port) -> Iterator[str]:
		"""
		Render the marker of a port in a ``scope``, moved to the port's position.

		:param port:       The port.
		:returns:          The lines of the scope.
		:raises TypeError: If the marker isn't drawable.
		"""
		position = port.Position
		yield f"\\begin{{scope}}{self._Transform(Offset2D(position._x, position._y), 0)}"
		for shape in port._MarkerShapes():
			for line in self._RenderElement(shape):
				yield f"\t{line}"

		yield "\\end{scope}"

	def _RenderLabel(self, label: Label) -> Iterator[str]:
		"""
		Render the text of a label in a ``scope``, moved to the label's position.

		:param label:       The label.
		:returns:           The lines of the scope.
		:raises ValueError: If the label's text has a stroke.
		:raises ValueError: If the font family of the label's text isn't mapped by :attr:`FontFamilies`. |br|
		                    Add the family to parameter 'fontFamilies'.
		"""
		position = label.Position
		yield f"\\begin{{scope}}{self._Transform(Offset2D(position._x, position._y), 0)}"
		for line in self._RenderText(label._text):
			yield f"\t{line}"

		yield "\\end{scope}"
