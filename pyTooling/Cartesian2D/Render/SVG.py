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
Render a drawing of :mod:`pyTooling.Cartesian2D.Drawing` as an SVG image.

.. code-block:: python

   from pathlib import Path
   from pyTooling.Cartesian2D.Render.SVG import SVGRenderer

   svg = SVGRenderer(canvas).Render()
   SVGRenderer(canvas, title="Example").Write(Path("Example.svg"))

The image is :term:`SVG` 1.1 without external resources, built as an :mod:`xml.etree.ElementTree` element tree; it needs
no third-party package. A group is an SVG group ``<g>``, moved and rotated by its ``transform``, texts stay text
(selectable and searchable), and the same drawing gives the same text.

.. hint::

   See :ref:`high-level help <RENDER/Cartesian2D/SVG>` for explanations and usage examples.
"""
from __future__                    import annotations

from math                          import atan2, degrees, pi
from typing                        import ClassVar, Iterator, Optional as Nullable, Union
from xml.etree.ElementTree         import Element, SubElement, indent, tostring

from pyTooling.Decorators          import export, readonly
from pyTooling.Common              import getFullyQualifiedName, StringEnum
from pyTooling                     import Cartesian2D
from pyTooling.Cartesian2D         import Point2D, BaseVector2D, Offset2D, Element2D, Segment2D, SweepDirection, \
                                          DuplicateIdentifierError, toSineAndCosine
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
from pyTooling.Cartesian2D.Render  import Renderer


@export
class SVGFormat(StringEnum):
	"""File format of an :class:`SVGRenderer`, by file suffix."""

	SVG = "svg"  #: An SVG image.


@export
class SVGRenderer(Renderer[str, Element]):
	"""
	Renders a canvas, a group or a drawable element as an SVG 1.1 image.

	One unit of the coordinates is one user unit of the image; ``width`` and ``height`` state the size in points, and
	a ``viewBox`` lets the image scale. On a canvas with the y-axis pointing up, the y-coordinates are negated, so the
	drawing isn't upside down.

	A color is written as ``#rrggbb`` with an opacity attribute, if it is translucent; :class:`CurrentColor
	<pyTooling.Cartesian2D.Drawing.CurrentColor>` is written as ``currentColor``, so the image takes the text color of
	the page it is embedded in. A font's family is written as is, e.g. ``monospace``.

	A pattern (:class:`~pyTooling.Cartesian2D.Drawing.PatternFill`) is written as ``<pattern>`` in the image's ``<defs>``,
	once for all areas it looks the same in. Its identifier is composed of the values of the pattern.

	Each drawable element is rendered to an :class:`~xml.etree.ElementTree.Element`; :mod:`xml.etree.ElementTree` escapes
	texts and attribute values and writes the document.
	"""

	FORMATS: ClassVar[type[SVGFormat]] = SVGFormat  #: The file formats this renderer writes, by file suffix.

	_ALIGNMENTS: ClassVar[dict[TextAlignment, str]] = {
		TextAlignment.Left:   "start",
		TextAlignment.Center: "middle",
		TextAlignment.Right:  "end"
	}  #: Value of the attribute ``text-anchor`` per alignment.
	_FONT_STYLES: ClassVar[dict[FontStyle, dict[str, str]]] = {
		FontStyle.Upright: {},
		FontStyle.Italic:  {"font-style": "italic"},
		FontStyle.Slanted: {"font-style": "oblique"}
	}  #: Attribute ``font-style`` per posture of the letters.

	_title:            Nullable[str]       #: Title of the image, or ``None``.
	_identifierPrefix: Nullable[str]       #: Text put before each group's and pattern's identifier, or ``None``.
	_yFactor:          int                 #: Factor from a y-coordinate of the drawing to the image's: ``-1`` or ``1``.
	_patterns:         dict[str, Element]  #: The patterns of the rendered image, by identifier.

	def __init__(
		self,
		element:          Union[Canvas2D, Element2D],
		*,
		margin:           float = 0.0,
		title:            Nullable[str] = None,
		identifierPrefix: Nullable[str] = None
	) -> None:
		"""
		Initializes an SVG renderer for a canvas, a group or a drawable element.

		An identifier is unique in the whole HTML page. When a page embeds several images inline, each image needs another
		prefix.

		:param element:          The canvas, group or drawable element to draw.
		:param margin:           Optional, space added on each side of the drawn area. Default: ``0.0``.
		:param title:            Optional, title of the image, written as ``<title>``. Default: ``None``, no title.
		:param identifierPrefix: Optional, text put before the identifier of each group and pattern. Default: ``None``, no
		                         prefix.
		:raises ValueError:      If parameter 'element' is None.
		:raises TypeError:       If parameter 'element' is not of type :class:`~pyTooling.Cartesian2D.Groups.Canvas2D` or
		                         :class:`~pyTooling.Cartesian2D.Element2D`.
		:raises ValueError:      If parameter 'margin' is None.
		:raises TypeError:       If parameter 'margin' is not of type :class:`float` or :class:`int`.
		:raises ValueError:      If parameter 'margin' is negative.
		:raises TypeError:       If parameter 'title' is not of type :class:`str`.
		:raises TypeError:       If parameter 'identifierPrefix' is not of type :class:`str`.
		:raises ValueError:      If parameter 'identifierPrefix' is empty.
		:raises ValueError:      If parameter 'identifierPrefix' isn't a valid begin of an identifier. |br|
		                         An identifier starts with a letter or underscore, followed by letters, digits, underscores
		                         and hyphens.
		"""
		super().__init__(element, margin=margin)

		if title is not None and not isinstance(title, str):
			ex = TypeError("Parameter 'title' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(title)}'.")
			raise ex

		if identifierPrefix is not None:
			if not isinstance(identifierPrefix, str):
				ex = TypeError("Parameter 'identifierPrefix' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(identifierPrefix)}'.")
				raise ex
			elif identifierPrefix == "":
				raise ValueError("Parameter 'identifierPrefix' is empty.")
			elif Group2D._NAME_PATTERN.fullmatch(identifierPrefix) is None:
				ex = ValueError("Parameter 'identifierPrefix' isn't a valid begin of an identifier.")
				ex.add_note(f"Got value '{identifierPrefix}'.")
				ex.add_note(
					"An identifier starts with a letter or underscore, followed by letters, digits, underscores and hyphens."
				)
				raise ex

		self._title =            title
		self._identifierPrefix = identifierPrefix
		self._yFactor =          -1 if self._direction is YAxisDirection.Up else 1
		self._patterns =         {}

	@readonly
	def Title(self) -> Nullable[str]:
		"""
		Read-only property to access the title of the image (:attr:`_title`).

		:returns: The title, or ``None``, if the image has no title.
		"""
		return self._title

	@readonly
	def IdentifierPrefix(self) -> Nullable[str]:
		"""
		Read-only property to access the text put before each group's and pattern's identifier
		(:attr:`_identifierPrefix`).

		:returns: The prefix, or ``None``, if the identifiers are written as they are.
		"""
		return self._identifierPrefix

	def Render(self) -> str:
		"""
		Render the drawing as an SVG image.

		The document is indented by tabs. The lines of a text of several lines stay on the line of their ``<text>``
		element, because whitespace in a text with ``xml:space="preserve"`` is drawn.

		:returns:                         The SVG document as text, without XML declaration.
		:raises EmptyGroupError:          If the drawn area is the bounding box of a canvas or group without children.
		:raises TypeError:                If the drawing holds an element, which isn't drawable.
		:raises TypeError:                If the drawing holds an area with a pattern of an unknown class.
		:raises DuplicateIdentifierError: If two groups of the drawing have the same identifier. |br|
		                                  Put a copied group without identifier into a group with its own identifier.
		:raises DuplicateIdentifierError: If a group and a pattern of the drawing have the same identifier.
		"""
		self._patterns = {}

		extent = self.Extent
		number = self._FormatNumber
		width =  number(extent._maxX - extent._minX)
		height = number(extent._maxY - extent._minY)
		top =    number(-extent._maxY if self._yFactor < 0 else extent._minY)
		root =   Element("svg", {
			"xmlns":             "http://www.w3.org/2000/svg",
			"version":           "1.1",
			"width":             f"{width}pt",
			"height":            f"{height}pt",
			"viewBox":           f"{number(extent._minX)} {top} {width} {height}",
			"stroke-miterlimit": "10"
		})
		if self._title is not None:
			SubElement(root, "title").text = self._title

		# WORKAROUND: Python <3.12
		# 'Element.extend' replaces a TypeError raised by a generator, so the elements are collected by 'tuple' before.
		element = self._element
		if isinstance(element, Canvas2D) and element._rotation == 0:
			for child in element._children:
				root.extend(tuple(self._RenderElement(child)))  # WORKAROUND: Python <3.12
		elif isinstance(element, Canvas2D):
			frame = SubElement(root, "g", self._Transform(Offset2D(0, 0), element._rotation))
			for child in element._children:
				frame.extend(tuple(self._RenderElement(child)))  # WORKAROUND: Python <3.12
		else:
			frame = SubElement(root, "g", self._Transform(self._AbsoluteOffset(element), self._AbsoluteRotation(element)))
			frame.extend(tuple(self._RenderElement(element)))  # WORKAROUND: Python <3.12

		if len(self._patterns) > 0:
			definitions = Element("defs")
			definitions.extend(self._patterns.values())
			root.insert(0 if self._title is None else 1, definitions)

		identifiers = set()
		for group in root.iter("g"):
			if (identifier := group.get("id")) is None:
				continue
			elif identifier in self._patterns:
				ex = DuplicateIdentifierError("A group and a pattern of the drawing have the same identifier.")
				ex.add_note(f"Got identifier '{identifier}'.")
				raise ex
			elif identifier in identifiers:
				ex = DuplicateIdentifierError("Two groups of the drawing have the same identifier.")
				ex.add_note(f"Got identifier '{identifier}'.")
				ex.add_note("Put a copied group without identifier into a group with its own identifier.")
				raise ex

			identifiers.add(identifier)

		indent(root, space="\t")
		for text in root.iter("text"):
			if len(text) > 0:
				text.text = None
				for line in text:
					line.tail = None

		document = tostring(root, encoding="unicode")
		return f"{document}\n"

	def _Encode(self, fileFormat: SVGFormat) -> bytes:
		"""
		Render the drawing as the content of an SVG file.

		:param fileFormat: The file format, :attr:`SVGFormat.SVG`.
		:returns:          The SVG document, encoded in UTF-8.
		"""
		return self.Render().encode("utf-8")

	def _Point(self, point: Point2D) -> str:
		"""
		Write a point's coordinates in the image.

		:param point: The point.
		:returns:     The coordinates as ``x,y``.
		"""
		return f"{self._FormatNumber(point._x)},{self._FormatNumber(self._yFactor * point._y)}"

	def _Transform(self, offset: Offset2D, rotation: float) -> dict[str, str]:
		"""
		Create the attribute rotating a group by an angle, then moving it by an offset.

		With the y-coordinates negated, the angle of ``rotate`` is negated too, so a counterclockwise rotation on a canvas
		with the y-axis pointing up stays counterclockwise in the image.

		:param offset:   The offset.
		:param rotation: The angle in degrees, counterclockwise with the y-axis up.
		:returns:        The attribute ``transform`` with ``translate`` and ``rotate``, or no attribute for a zero offset
		                 and angle.
		"""
		number =     self._FormatNumber
		transforms = []
		if offset._xOffset != 0 or offset._yOffset != 0:
			transforms.append(f"translate({number(offset._xOffset)},{number(self._yFactor * offset._yOffset)})")

		if (angle := number(self._yFactor * rotation)) != "0":
			transforms.append(f"rotate({angle})")

		return {} if len(transforms) == 0 else {"transform": " ".join(transforms)}

	def _Paint(self, name: str, color: Color) -> dict[str, str]:
		"""
		Create the attributes painting a stroke or a fill in a color: the color and, if it's translucent, its opacity.

		:param name:  Name of the attribute, ``stroke`` or ``fill``.
		:param color: The color.
		:returns:     The attributes.
		"""
		if isinstance(color, CurrentColor):
			return {name: "currentColor"}

		rgba =       color.ToRGBA()
		attributes = {name: f"#{rgba._red:02x}{rgba._green:02x}{rgba._blue:02x}"}
		if rgba._alpha != 1.0:
			attributes[f"{name}-opacity"] = self._FormatNumber(rgba._alpha)

		return attributes

	def _Style(self, stroke: Nullable[Stroke], fill: Nullable[Fill]) -> dict[str, str]:
		"""
		Create the attributes of an element's stroke and fill.

		:param stroke: The element's stroke, or ``None`` for no outline.
		:param fill:   The element's fill, or ``None`` for a transparent area.
		:returns:      The attributes.
		"""
		attributes = {"fill": "none"} if fill is None else self._Paint("fill", fill._color)
		if stroke is not None:
			attributes.update(self._Paint("stroke", stroke._color))
			attributes["stroke-width"] = self._FormatNumber(stroke._width)
			if stroke._lineStyle is not LineStyle.Solid:
				dash, gap = self._DashPattern(stroke)
				attributes["stroke-dasharray"] = f"{self._FormatNumber(dash)} {self._FormatNumber(gap)}"

		return attributes

	def _AreaStyle(self, element: StyleMixin) -> dict[str, str]:
		"""
		Create the attributes of the stroke and fill of an element, whose area can be filled by a pattern.

		:param element:    The element.
		:returns:          The attributes.
		:raises TypeError: If the element is filled by a pattern of an unknown class.
		"""
		fill = element._fill
		if not isinstance(fill, PatternFill):
			return self._Style(element._stroke, fill)

		attributes =         self._Style(element._stroke, None)
		attributes["fill"] = f"url(#{self._Pattern(element, fill)})"
		return attributes

	def _Pattern(self, element: StyleMixin, fill: PatternFill) -> str:
		"""
		Create the ``<pattern>`` filling an element's area, if the image has no equal one.

		A browser draws a pattern in the coordinates of the element it fills. So the ``patternTransform`` takes back the
		offset and the rotation of the element's groups, and the rotation of an ellipse.

		The identifier names all values of the pattern. So two patterns with the same identifier are equal, also if they are
		in several images of one HTML page.

		:param element:    The element.
		:param fill:       The pattern.
		:returns:          The identifier of the ``<pattern>``.
		:raises TypeError: If the pattern is of an unknown class.
		"""
		offset =   self._AbsoluteOffset(element)
		rotation = self._AbsoluteRotation(element)
		if isinstance(element, Ellipse):
			center =    Offset2D(element._center._x, element._center._y)
			direction = element._axisDirection
			tilt =      degrees(atan2(direction._yOffset, direction._xOffset))
			moved =     center - center._Rotated(*toSineAndCosine(tilt))
			offset =    offset + moved._Rotated(*toSineAndCosine(rotation))
			rotation += tilt

		angle, x, y = self._PatternFrame(fill, offset, rotation)

		number = self._FormatNumber
		size =   number(fill._distance)
		middle = number(fill._distance / 2)
		turn =   number(self._yFactor * angle)
		if isinstance(fill, DotFill):
			kind =  "dots"
			width = number(fill._radius)
			paint = self._Paint("fill", fill._color)
			mark =  Element("circle", {"cx": middle, "cy": middle, "r": width})
		elif isinstance(fill, HatchFill):
			width = number(fill._lineWidth)
			paint = self._Paint("stroke", fill._color)
			if isinstance(fill, CrossHatchFill):
				kind = "crosshatch"
				mark = Element("path", {"d": f"M 0,{middle} H {size} M {middle},0 V {size}", "stroke-width": width})
			else:
				kind = "hatch"
				mark = Element("path", {"d": f"M 0,{middle} H {size}", "stroke-width": width})
				x =    0
		else:
			ex = TypeError(f"Pattern is not supported by '{self.__class__.__name__}'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fill)}'.")
			raise ex

		mark.attrib.update(paint)
		marks = [mark]
		parts = [kind, turn, size, width, "_".join(paint.values())]
		if fill._background is not None:
			background = self._Paint("fill", fill._background)
			marks.insert(0, Element("rect", {"width": size, "height": size, **background}))
			parts.extend(("on", "_".join(background.values())))

		attributes = {"width": size, "height": size, "patternUnits": "userSpaceOnUse"}
		transforms = [] if turn == "0" else [f"rotate({turn})"]
		shiftX =     number(x)
		shiftY =     number(self._yFactor * y % fill._distance)
		if shiftX not in ("0", size) or shiftY not in ("0", size):
			transforms.append(f"translate({shiftX},{shiftY})")
			parts.extend(("at", shiftX, shiftY))

		if len(transforms) > 0:
			attributes["patternTransform"] = " ".join(transforms)

		identifier = "-".join(parts).replace("#", "").replace(".", "_")
		if self._identifierPrefix is not None:
			identifier = f"{self._identifierPrefix}{identifier}"

		if identifier not in self._patterns:
			self._patterns[identifier] = pattern = Element("pattern", {"id": identifier, **attributes})
			pattern.extend(marks)

		return identifier

	def _SegmentCommand(self, segment: Segment2D) -> str:
		"""
		Write the command of path data drawing a segment from its start point.

		:param segment:    The line segment, arc segment, elliptical arc segment or Bezier segment.
		:returns:          The command and its parameters.
		:raises TypeError: If parameter 'segment' is not a line segment, arc segment, elliptical arc segment or Bezier
		                   segment.
		"""
		if isinstance(segment, Cartesian2D.LineSegment2D):
			return f"L {self._Point(segment._end)}"
		elif isinstance(segment, Cartesian2D.ArcSegment2D):
			radius = self._FormatNumber(segment.Radius)
			large =  1 if abs(segment.SweepAngle) > pi else 0
			sweep =  1 if (segment.Direction is SweepDirection.Counterclockwise) is (self._yFactor > 0) else 0
			return f"A {radius},{radius} 0 {large},{sweep} {self._Point(segment._end)}"
		elif isinstance(segment, Cartesian2D.EllipticalArcSegment2D):
			_, sweepAngle = segment._Angles()
			return self._EllipticalArcCommand(
				segment._firstRadius,
				segment._secondRadius,
				segment._axisDirection,
				sweepAngle,
				segment._end
			)
		elif isinstance(segment, Cartesian2D.QuadraticBezierSegment2D):
			return f"Q {self._Point(segment._controlPoints[0])} {self._Point(segment._end)}"
		elif isinstance(segment, Cartesian2D.CubicBezierSegment2D):
			controlPoints = segment._controlPoints
			return f"C {self._Point(controlPoints[0])} {self._Point(controlPoints[1])} {self._Point(segment._end)}"

		ex = TypeError(f"Segment is not supported by '{self.__class__.__name__}'.")
		ex.add_note(f"Got type '{getFullyQualifiedName(segment)}'.")
		raise ex

	def _EllipticalArcCommand(
		self,
		firstRadius:  float,
		secondRadius: float,
		direction:    BaseVector2D,
		sweepAngle:   float,
		end:          Point2D
	) -> str:
		"""
		Write the command ``A`` of path data drawing an elliptical arc from its start point, with both radii and the angle
		of the first axis.

		:param firstRadius:  Radius of the ellipse along its first axis.
		:param secondRadius: Radius of the ellipse along its second axis.
		:param direction:    Unit direction of the ellipse's first axis.
		:param sweepAngle:   Parametric angle the arc sweeps in degrees, positive counterclockwise, negative clockwise.
		:param end:          End point of the arc.
		:returns:            The command and its parameters.
		"""
		number = self._FormatNumber
		angle =  number(degrees(atan2(self._yFactor * direction._yOffset, direction._xOffset)))
		large =  1 if abs(sweepAngle) > 180 else 0
		sweep =  1 if (sweepAngle > 0) is (self._yFactor > 0) else 0
		return f"A {number(firstRadius)},{number(secondRadius)} {angle} {large},{sweep} {self._Point(end)}"

	def _RenderLineSegment(self, segment: LineSegment2D) -> Iterator[Element]:
		"""
		Render a drawable line segment as ``<line>``.

		:param segment: The line segment.
		:returns:       The element.
		"""
		number =     self._FormatNumber
		start =      segment._start
		end =        segment._end
		attributes = {
			"x1": number(start._x),
			"y1": number(self._yFactor * start._y),
			"x2": number(end._x),
			"y2": number(self._yFactor * end._y)
		}
		attributes.update(self._Style(segment._stroke, None))
		yield Element("line", attributes)

	def _RenderArcSegment(self, segment: ArcSegment2D) -> Iterator[Element]:
		"""
		Render a drawable arc segment as ``<path>``.

		:param segment: The arc segment.
		:returns:       The element.
		"""
		attributes = {"d": f"M {self._Point(segment._start)} {self._SegmentCommand(segment)}"}
		attributes.update(self._Style(segment._stroke, None))
		yield Element("path", attributes)

	def _RenderEllipticalArcSegment(self, segment: EllipticalArcSegment2D) -> Iterator[Element]:
		"""
		Render a drawable elliptical arc segment as ``<path>``.

		:param segment: The elliptical arc segment.
		:returns:       The element.
		"""
		attributes = {"d": f"M {self._Point(segment._start)} {self._SegmentCommand(segment)}"}
		attributes.update(self._Style(segment._stroke, None))
		yield Element("path", attributes)

	def _RenderQuadraticBezierSegment(self, segment: QuadraticBezierSegment2D) -> Iterator[Element]:
		"""
		Render a drawable quadratic Bezier segment as ``<path>``.

		:param segment: The quadratic Bezier segment.
		:returns:       The element.
		"""
		attributes = {"d": f"M {self._Point(segment._start)} {self._SegmentCommand(segment)}"}
		attributes.update(self._Style(segment._stroke, None))
		yield Element("path", attributes)

	def _RenderCubicBezierSegment(self, segment: CubicBezierSegment2D) -> Iterator[Element]:
		"""
		Render a drawable cubic Bezier segment as ``<path>``.

		:param segment: The cubic Bezier segment.
		:returns:       The element.
		"""
		attributes = {"d": f"M {self._Point(segment._start)} {self._SegmentCommand(segment)}"}
		attributes.update(self._Style(segment._stroke, None))
		yield Element("path", attributes)

	def _RenderPolygon(
		self,
		polygon: Union[
			Polygon, Triangle, RightTriangle, IsoscelesTriangle, EquilateralTriangle, Trapezium, Parallelogram, Rectangle,
			Square, Rhombus, Kite, RegularPolygon
		]
	) -> Iterator[Element]:
		"""
		Render a drawable polygon, trapezium, rectangle or square as ``<polygon>``.

		:param polygon: The polygon.
		:returns:       The element.
		"""
		attributes = {"points": " ".join(self._Point(point) for point in polygon._points)}
		attributes.update(self._AreaStyle(polygon))
		yield Element("polygon", attributes)

	def _RenderCorneredPolygon(self, polygon: CorneredPolygon) -> Iterator[Element]:
		"""
		Render a drawable cornered polygon as ``<path>`` of its outline.

		:param polygon: The cornered polygon.
		:returns:       The element.
		"""
		segments = polygon.Outline._segments
		commands = [f"M {self._Point(segments[0]._start)}"]
		for segment in segments:
			commands.append(self._SegmentCommand(segment))

		commands.append("Z")

		attributes = {"d": " ".join(commands)}
		attributes.update(self._AreaStyle(polygon))
		yield Element("path", attributes)

	def _RenderCircle(self, circle: Circle) -> Iterator[Element]:
		"""
		Render a drawable circle as ``<circle>``.

		:param circle: The circle.
		:returns:      The element.
		"""
		number =     self._FormatNumber
		center =     circle._center
		attributes = {
			"cx": number(center._x),
			"cy": number(self._yFactor * center._y),
			"r":  number(circle._radius)
		}
		attributes.update(self._AreaStyle(circle))
		yield Element("circle", attributes)

	def _RenderEllipse(self, ellipse: Ellipse) -> Iterator[Element]:
		"""
		Render a drawable ellipse as ``<ellipse>``, rotated in the direction of its first axis.

		:param ellipse: The ellipse.
		:returns:       The element.
		"""
		number =     self._FormatNumber
		center =     ellipse._center
		x =          number(center._x)
		y =          number(self._yFactor * center._y)
		direction =  ellipse._axisDirection
		angle =      number(degrees(atan2(self._yFactor * direction._yOffset, direction._xOffset)))
		attributes = {
			"cx": x,
			"cy": y,
			"rx": number(ellipse._firstRadius),
			"ry": number(ellipse._secondRadius)
		}
		if angle != "0":
			attributes["transform"] = f"rotate({angle} {x} {y})"

		attributes.update(self._AreaStyle(ellipse))
		yield Element("ellipse", attributes)

	def _RenderCircularSector(self, sector: CircularSector) -> Iterator[Element]:
		"""
		Render a drawable circular sector as ``<path>``: a line from the center, an arc command ``A`` and ``Z``.

		:param sector: The circular sector.
		:returns:      The element.
		"""
		radius =     self._FormatNumber(sector._radius)
		large =      1 if sector._sweepAngle > 180 else 0
		sweep =      1 if self._yFactor > 0 else 0
		start =      self._Point(sector._ArcPoint(sector._startAngle))
		end =        self._Point(sector._ArcPoint(sector._startAngle + sector._sweepAngle))
		attributes = {"d": f"M {self._Point(sector._center)} L {start} A {radius},{radius} 0 {large},{sweep} {end} Z"}
		attributes.update(self._AreaStyle(sector))
		yield Element("path", attributes)

	def _RenderCircularSegment(self, segment: CircularSegment) -> Iterator[Element]:
		"""
		Render a drawable circular segment as ``<path>``: an arc command ``A`` and ``Z`` along the chord.

		:param segment: The circular segment.
		:returns:       The element.
		"""
		radius =     self._FormatNumber(segment._radius)
		large =      1 if segment._sweepAngle > 180 else 0
		sweep =      1 if self._yFactor > 0 else 0
		start =      self._Point(segment._ArcPoint(segment._startAngle))
		end =        self._Point(segment._ArcPoint(segment._startAngle + segment._sweepAngle))
		attributes = {"d": f"M {start} A {radius},{radius} 0 {large},{sweep} {end} Z"}
		attributes.update(self._AreaStyle(segment))
		yield Element("path", attributes)

	def _RenderAnnulus(self, annulus: Annulus) -> Iterator[Element]:
		"""
		Render a drawable annulus as ``<path>`` of two circles, each of two arc commands ``A``, filled by the even-odd rule.

		The even-odd rule leaves the inner circle, the hole, free; the stroke draws both circles.

		:param annulus: The annulus.
		:returns:       The element.
		"""
		center =   annulus._center
		commands = []
		for radius in (annulus._outerRadius, annulus._innerRadius):
			arcRadius = self._FormatNumber(radius)
			right =     self._Point(Point2D(center._x + radius, center._y))
			left =      self._Point(Point2D(center._x - radius, center._y))
			commands.append(f"M {right} A {arcRadius},{arcRadius} 0 0,1 {left} A {arcRadius},{arcRadius} 0 0,1 {right} Z")

		attributes = {"d": " ".join(commands), "fill-rule": "evenodd"}
		attributes.update(self._AreaStyle(annulus))
		yield Element("path", attributes)

	def _RenderAnnularSector(self, sector: AnnularSector) -> Iterator[Element]:
		"""
		Render a drawable annular sector as ``<path>``: the outer arc ``A``, a line ``L``, the inner arc ``A`` and ``Z``.

		:param sector: The annular sector.
		:returns:      The element.
		"""
		number =     self._FormatNumber
		outer =      number(sector._outerRadius)
		inner =      number(sector._innerRadius)
		large =      1 if sector._sweepAngle > 180 else 0
		sweep =      1 if self._yFactor > 0 else 0
		endAngle =   sector._startAngle + sector._sweepAngle
		outerStart = self._Point(sector._PointAt(sector._outerRadius, sector._startAngle))
		outerEnd =   self._Point(sector._PointAt(sector._outerRadius, endAngle))
		innerStart = self._Point(sector._PointAt(sector._innerRadius, sector._startAngle))
		innerEnd =   self._Point(sector._PointAt(sector._innerRadius, endAngle))
		attributes = {
			"d": (
				f"M {outerStart} A {outer},{outer} 0 {large},{sweep} {outerEnd} L {innerEnd} "
				f"A {inner},{inner} 0 {large},{1 - sweep} {innerStart} Z"
			)
		}
		attributes.update(self._AreaStyle(sector))
		yield Element("path", attributes)

	def _RenderEllipticalSector(self, sector: EllipticalSector) -> Iterator[Element]:
		"""
		Render a drawable elliptical sector as ``<path>``: a line from the center, an elliptical arc ``A`` and ``Z``.

		The arc command takes both radii and the angle of the first axis.

		:param sector: The elliptical sector.
		:returns:      The element.
		"""
		start =      self._Point(sector._ArcPoint(sector._startAngle))
		arc =        self._EllipticalArcCommand(
			sector._firstRadius,
			sector._secondRadius,
			sector._axisDirection,
			sector._sweepAngle,
			sector._ArcPoint(sector._startAngle + sector._sweepAngle)
		)
		attributes = {"d": f"M {self._Point(sector._center)} L {start} {arc} Z"}
		attributes.update(self._AreaStyle(sector))
		yield Element("path", attributes)

	def _RenderEllipticalSegment(self, segment: EllipticalSegment) -> Iterator[Element]:
		"""
		Render a drawable elliptical segment as ``<path>``: an elliptical arc command ``A`` and ``Z`` along the chord.

		The arc command takes both radii and the angle of the first axis.

		:param segment: The elliptical segment.
		:returns:       The element.
		"""
		start =      self._Point(segment._ArcPoint(segment._startAngle))
		arc =        self._EllipticalArcCommand(
			segment._firstRadius,
			segment._secondRadius,
			segment._axisDirection,
			segment._sweepAngle,
			segment._ArcPoint(segment._startAngle + segment._sweepAngle)
		)
		attributes = {"d": f"M {start} {arc} Z"}
		attributes.update(self._AreaStyle(segment))
		yield Element("path", attributes)

	def _RenderPath(self, path: Union[DrawablePath, Polyline]) -> Iterator[Element]:
		"""
		Render a drawable path or polyline as ``<path>``.

		:param path: The path.
		:returns:    The element.
		"""
		commands = [f"M {self._Point(path._segments[0]._start)}"]
		for segment in path._segments:
			commands.append(self._SegmentCommand(segment))

		if path._closed:
			commands.append("Z")

		attributes = {"d": " ".join(commands)}
		attributes.update(self._AreaStyle(path))
		yield Element("path", attributes)

	def _RenderText(self, text: Text) -> Iterator[Element]:
		"""
		Render a text as ``<text>``, a text of several lines with a ``<tspan>`` per line; a rotated text turned about its
		position by ``transform="rotate(...)"``.

		In a monospaced font, each line has its width as ``textLength``.

		:param text: The text.
		:returns:    The element.
		"""
		number =     self._FormatNumber
		font =       text._font
		x =          number(text._position._x)
		baselines =  self._Baselines(text)
		attributes = {
			"x":           x,
			"y":           number(self._yFactor * baselines[0]),
			"text-anchor": self._ALIGNMENTS[text._alignment],
			"font-family": font._family,
			"font-size":   number(font._size)
		}
		if font._bold:
			attributes["font-weight"] = "bold"

		attributes.update(self._FONT_STYLES[font._fontStyle])
		if font._smallCaps:
			attributes["font-variant"] = "small-caps"

		attributes.update(self._Style(text._stroke, text._fill))
		if (angle := number(self._yFactor * text._rotation)) != "0":
			attributes["transform"] = f"rotate({angle},{x},{number(self._yFactor * text._position._y)})"

		attributes["{http://www.w3.org/XML/1998/namespace}space"] = "preserve"
		element =                                                   Element("text", attributes)

		lines =          text.Lines
		characterWidth = font._characterWidth * font._size
		if len(lines) == 1:
			element.text = lines[0]
			if font._isMonospaced and len(lines[0]) > 1:
				element.set("textLength", number(len(lines[0]) * characterWidth))
		else:
			for line, baseline in zip(lines, baselines):
				lineElement =      SubElement(element, "tspan", {"x": x, "y": number(self._yFactor * baseline)})
				lineElement.text = line
				if font._isMonospaced and len(line) > 1:
					lineElement.set("textLength", number(len(line) * characterWidth))

		yield element

	def _RenderGroup(self, group: Group2D) -> Iterator[Element]:
		"""
		Render a group as ``<g>``, rotated by its rotation and moved by its offset, holding its children, the markers of
		its ports and its labels.

		The group's identifier is written as ``id``, behind the :attr:`IdentifierPrefix`, its CSS classes as ``class``, and
		its tooltip as ``<title>``, the first child.

		:param group:      The group.
		:returns:          The element.
		:raises TypeError: If the group holds an element, which isn't drawable.
		"""
		attributes = {}
		if group._identifier is not None:
			if self._identifierPrefix is None:
				attributes["id"] = group._identifier
			else:
				attributes["id"] = f"{self._identifierPrefix}{group._identifier}"

		if len(group._cssClasses) > 0:
			attributes["class"] = " ".join(group._cssClasses)

		attributes.update(self._Transform(group._offset, group._rotation))

		element = Element("g", attributes)
		if group._tooltip is not None:
			SubElement(element, "title").text = group._tooltip

		for child in group._children:
			element.extend(tuple(self._RenderElement(child)))  # WORKAROUND: Python <3.12

		element.extend(tuple(self._RenderMarkers(group)))  # WORKAROUND: Python <3.12
		element.extend(tuple(self._RenderLabels(group)))  # WORKAROUND: Python <3.12
		yield element

	def _RenderMarker(self, port: Port) -> Iterator[Element]:
		"""
		Render the marker of a port as ``<g>``, moved to the port's position.

		:param port:       The port.
		:returns:          The element.
		:raises TypeError: If the marker isn't drawable.
		"""
		position = port.Position
		element =  Element("g", self._Transform(Offset2D(position._x, position._y), 0))
		for shape in port._MarkerShapes():
			element.extend(tuple(self._RenderElement(shape)))  # WORKAROUND: Python <3.12

		yield element

	def _RenderLabel(self, label: Label) -> Iterator[Element]:
		"""
		Render the text of a label in a ``<g>``, moved to the label's position.

		:param label: The label.
		:returns:     The element.
		"""
		position = label.Position
		element =  Element("g", self._Transform(Offset2D(position._x, position._y), 0))
		element.extend(tuple(self._RenderText(label._text)))  # WORKAROUND: Python <3.12

		yield element
