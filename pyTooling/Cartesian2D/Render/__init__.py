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
Renderers drawing a model of :mod:`pyTooling.Cartesian2D.Drawing`: a canvas, a group or a single drawable element.

:class:`Renderer` holds what every output format shares: the element drawn, the direction of its y-axis, the area
drawn, the placement of a text's lines, the dash patterns, and the choice of the method rendering an element by its
class. A derived class like :class:`~pyTooling.Cartesian2D.Render.SVG.SVGRenderer` writes each kind of element in its
format.

.. hint::

   See :ref:`high-level help <RENDER/Cartesian2D>` for explanations and usage examples.
"""
from __future__                    import annotations

from math                          import floor
from pathlib                       import Path
from typing                        import ClassVar, Generic, Iterator, TypeVar, Union

from pyTooling.Decorators          import export, readonly
from pyTooling.MetaClasses         import ExtendedType, abstractclass, abstractmethod
from pyTooling.Common              import getFullyQualifiedName, StringEnum
from pyTooling.Warning             import Warning
from pyTooling.Cartesian2D         import Offset2D, BoundingBox2D, Element2D, Cartesian2DError, toSineAndCosine
from pyTooling.Cartesian2D.Groups  import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Shapes  import Shape, Port, PortsMixin, Label, LabelsMixin
from pyTooling.Cartesian2D.Drawing import VerticalAnchor, LineStyle, Stroke, PatternFill, LineMarkersMixin, \
                                          LineSegment2D, ArcSegment2D, EllipticalArcSegment2D, \
                                          QuadraticBezierSegment2D, CubicBezierSegment2D, Polygon, Triangle, \
                                          RightTriangle, IsoscelesTriangle, EquilateralTriangle, Trapezium, \
                                          Parallelogram, Rectangle, Square, Rhombus, Kite, Circle, Ellipse, \
                                          RegularPolygon, CorneredPolygon, CircularSector, CircularSegment, Annulus, \
                                          AnnularSector, EllipticalSector, EllipticalSegment, Path as DrawablePath, \
                                          Polyline, Text


_Content = TypeVar("_Content")
"""Type of a rendered drawing: the text of an SVG image or a TikZ picture, the bytes of a PNG image."""

_Item = TypeVar("_Item")
"""Type of the parts an element is rendered to: the lines of a text format, the artists of matplotlib."""


@export
class UnsupportedCharacterWarning(Warning):
	"""
	A character of a text can't be written in the output format, so a replacement is drawn at its place.

	For example, LaTeX accepts no control characters (:class:`~pyTooling.Cartesian2D.Render.TikZ.TikZRenderer`).

	.. attention::

	   As a non-critical warning, it's dropped, if no :class:`~pyTooling.Warning.WarningCollector` collects it. The
	   replacement in the drawing still shows, that a character is missing.
	"""

	_character: str  #: The character, which can't be written.
	_text:      str  #: The text with the character.

	def __init__(self, message: str, /, *, character: str, text: str) -> None:
		"""
		Initializes the warning with the character and its text.

		:param message:   The warning's message.
		:param character: The character, which can't be written.
		:param text:      The text with the character.
		"""
		super().__init__(message)
		self._character = character
		self._text =      text

	@readonly
	def Character(self) -> str:
		"""
		Read-only property to access the character, which can't be written (:attr:`_character`).

		:returns: The character.
		"""
		return self._character

	@readonly
	def Text(self) -> str:
		"""
		Read-only property to access the text with the character (:attr:`_text`).

		:returns: The text.
		"""
		return self._text


@export
@abstractclass
class Renderer(Generic[_Content, _Item], metaclass=ExtendedType, slots=True):
	"""
	Abstract base-class of a renderer drawing a canvas, a group or a drawable element.

	One unit of the coordinates is one point (1/72 inch) of the rendered drawing, like the size of a font and the width
	of a stroke. The drawing keeps the direction of its canvas' y-axis: what is on top of the canvas is on top of the
	rendered drawing. An element without a canvas is drawn with the y-axis pointing up.

	A derived class names the file formats it writes as a :class:`~pyTooling.Common.StringEnum` of file suffixes in
	:attr:`FORMATS` and implements :meth:`Render`, :meth:`_Encode`
	and a method per kind of element, like :meth:`_RenderCircle`. :meth:`_RenderElement` chooses the method by the
	element's class, so a class derived from a drawable class is rendered like its base-class.

	A marker at the start or end of a line is drawn after the line, which ends where the marker covers it. The markers of
	a shape's ports are drawn after the shape, the markers of a group's ports inside the group after its
	children, by :meth:`_RenderMarker`. The labels of a shape are drawn after the shape and its markers, the labels of a
	group inside the group after its markers, by :meth:`_RenderLabel`.

	A pattern (:class:`~pyTooling.Cartesian2D.Drawing.PatternFill`) is fixed to the origin of the drawing.
	:meth:`_PatternFrame` computes where it is in the frame of an area, and :meth:`_PatternGrid` the lines or dots
	crossing the area. A pattern of an unknown class raises :exc:`TypeError`.
	"""

	FORMATS: ClassVar[type[StringEnum]]  #: The file formats this renderer writes, an enumeration of their file suffixes.

	DASH_PATTERN: ClassVar[tuple[float, float]] = (4.0, 2.0)  #: Length of a dash and a gap, as multiples of the width.
	DOT_PATTERN:  ClassVar[tuple[float, float]] = (1.0, 2.0)  #: Length of a dot and a gap, as multiples of the width.

	_ELEMENT_METHODS: ClassVar[dict[type, str]] = {
		LineSegment2D:            "_RenderLineSegment",
		ArcSegment2D:             "_RenderArcSegment",
		EllipticalArcSegment2D:   "_RenderEllipticalArcSegment",
		QuadraticBezierSegment2D: "_RenderQuadraticBezierSegment",
		CubicBezierSegment2D:     "_RenderCubicBezierSegment",
		Polygon:                  "_RenderPolygon",
		Triangle:                 "_RenderPolygon",
		RightTriangle:            "_RenderPolygon",
		IsoscelesTriangle:        "_RenderPolygon",
		EquilateralTriangle:      "_RenderPolygon",
		Trapezium:                "_RenderPolygon",
		Parallelogram:            "_RenderPolygon",
		Rectangle:                "_RenderPolygon",
		Square:                   "_RenderPolygon",
		Rhombus:                  "_RenderPolygon",
		Kite:                     "_RenderPolygon",
		RegularPolygon:           "_RenderPolygon",
		CorneredPolygon:          "_RenderCorneredPolygon",
		Circle:                   "_RenderCircle",
		Ellipse:                  "_RenderEllipse",
		CircularSector:           "_RenderCircularSector",
		CircularSegment:          "_RenderCircularSegment",
		Annulus:                  "_RenderAnnulus",
		AnnularSector:            "_RenderAnnularSector",
		EllipticalSector:         "_RenderEllipticalSector",
		EllipticalSegment:        "_RenderEllipticalSegment",
		DrawablePath:             "_RenderPath",
		Polyline:                 "_RenderPath",
		Text:                     "_RenderText",
		Group2D:                  "_RenderGroup"
	}  #: Name of the method rendering an element, by the element's class.

	_element:   Union[Canvas2D, Element2D]  #: The canvas or element drawn.
	_direction: YAxisDirection              #: Direction of the y-axis of the drawn element's canvas.
	_margin:    float                       #: Space around the drawn area.

	def __init__(self, element: Union[Canvas2D, Element2D], *, margin: float = 0.0) -> None:
		"""
		Initializes a renderer for a canvas, a group or a drawable element.

		:param element:     The canvas, group or drawable element to draw.
		:param margin:      Optional, space added on each side of the drawn area. Default: ``0.0``.
		:raises ValueError: If parameter 'element' is None.
		:raises TypeError:  If parameter 'element' is not of type :class:`~pyTooling.Cartesian2D.Groups.Canvas2D` or
		                    :class:`~pyTooling.Cartesian2D.Element2D`.
		:raises ValueError: If parameter 'margin' is None.
		:raises TypeError:  If parameter 'margin' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'margin' is negative.
		"""
		if element is None:
			raise ValueError("Parameter 'element' is None.")
		elif not isinstance(element, (Canvas2D, Element2D)):
			ex = TypeError("Parameter 'element' is not of type 'Canvas2D' or 'Element2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
			raise ex

		if margin is None:
			raise ValueError("Parameter 'margin' is None.")
		elif not isinstance(margin, (int, float)):
			ex = TypeError("Parameter 'margin' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(margin)}'.")
			raise ex
		elif margin < 0:
			ex = ValueError("Parameter 'margin' is negative.")
			ex.add_note(f"Got value '{margin}'.")
			raise ex

		canvas = element
		while canvas is not None and not isinstance(canvas, Canvas2D):
			canvas = canvas.Frame

		self._element =   element
		self._direction = YAxisDirection.Up if canvas is None else canvas._direction
		self._margin =    margin

	@readonly
	def Element(self) -> Union[Canvas2D, Element2D]:
		"""
		Read-only property to access the canvas or element drawn (:attr:`_element`).

		:returns: The canvas, group or drawable element.
		"""
		return self._element

	@readonly
	def Direction(self) -> YAxisDirection:
		"""
		Read-only property to access the direction of the y-axis of the drawn element's canvas (:attr:`_direction`).

		:returns: The y-axis direction, ``YAxisDirection.Up`` for an element without a canvas.
		"""
		return self._direction

	@readonly
	def Margin(self) -> float:
		"""
		Read-only property to access the space added on each side of the drawn area (:attr:`_margin`).

		:returns: The margin, in the unit of the coordinates.
		"""
		return self._margin

	@readonly
	def Extent(self) -> BoundingBox2D[float]:
		"""
		Read-only property to return the drawn area relative to the origin.

		The area is the canvas' :attr:`~pyTooling.Cartesian2D.Groups.Canvas2D.Size` from the origin, if a canvas with a
		size is drawn, else the absolute decorated bounding box of the canvas' children or the element, which includes
		strokes and the markers of ports, and encloses rotated groups. :attr:`Margin` is added on each side.

		:returns:                A new bounding box.
		:raises EmptyGroupError: If the drawn area is the bounding box of a canvas or group without children.
		"""
		element = self._element
		if isinstance(element, Canvas2D):
			size = element._size
			box =  element.DecoratedBoundingBox if size is None else BoundingBox2D(0, 0, size._width, size._height)
		else:
			box = element.AbsoluteDecoratedBoundingBox

		margin = self._margin
		return BoundingBox2D(box._minX - margin, box._minY - margin, box._maxX + margin, box._maxY + margin)

	@abstractmethod
	def Render(self) -> _Content:
		"""
		Render the drawing.

		:returns: The rendered drawing.
		"""

	def Write(self, path: Path) -> None:
		"""
		Render the drawing and write it to a file.

		The file format is chosen by the file's suffix, one of :attr:`FORMATS`. Missing parent directories are created. The
		drawing is rendered before the file is opened, so a failing rendering leaves an existing file intact.

		:param path:              Path of the file to write.
		:raises ValueError:       If parameter 'path' is None.
		:raises TypeError:        If parameter 'path' is not of type :class:`~pathlib.Path`.
		:raises ValueError:       If parameter 'path' has a suffix, which isn't one of :attr:`FORMATS`.
		:raises Cartesian2DError: If the parent directories couldn't be created.
		:raises Cartesian2DError: If the file couldn't be written.
		"""
		if path is None:
			raise ValueError("Parameter 'path' is None.")
		elif not isinstance(path, Path):
			ex = TypeError("Parameter 'path' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(path)}'.")
			raise ex
		elif (suffix := path.suffix.lower().lstrip(".")) not in {fileFormat.value for fileFormat in self.FORMATS}:
			ex = ValueError("Parameter 'path' has an unsupported file suffix.")
			ex.add_note(f"Got path '{path}'.")
			ex.add_note(f"Supported file suffixes: {', '.join(f'.{fileFormat.value}' for fileFormat in self.FORMATS)}")
			raise ex

		content = self._Encode(self.FORMATS(suffix))

		try:
			path.parent.mkdir(parents=True, exist_ok=True)
		except OSError as ex:
			raise Cartesian2DError(f"Directory '{path.parent}' couldn't be created.") from ex

		try:
			with path.open("wb") as file:
				file.write(content)
		except OSError as ex:
			raise Cartesian2DError(f"File '{path}' couldn't be written.") from ex

	@abstractmethod
	def _Encode(self, fileFormat: StringEnum) -> bytes:
		"""
		Render the drawing as the content of a file.

		:param fileFormat: The file format, a member of :attr:`FORMATS`.
		:returns:          The file's content.
		"""

	def _RenderElement(self, element: Element2D) -> Iterator[_Item]:
		"""
		Render an element with the method :attr:`_ELEMENT_METHODS` names for the element's class or its nearest
		base-class.

		A line with a marker at its start or end is rendered as a path with the markers' shapes. A shape with ports or
		labels is followed by the markers of its ports and by its labels.

		:param element:    The element to render.
		:returns:          The parts the element is rendered to.
		:raises TypeError: If parameter 'element' is not of a class of :attr:`_ELEMENT_METHODS` or derived from one. |br|
		                   Draw it with a drawable class of :mod:`pyTooling.Cartesian2D.Drawing`.
		"""
		methods = self._ELEMENT_METHODS
		for cls in element.__class__.__mro__:
			if cls in methods:
				if isinstance(element, LineMarkersMixin) and element._HasMarkers():
					items = self._RenderWithLineMarkers(element)
				else:
					items = getattr(self, methods[cls])(element)

				if isinstance(element, Shape) and (element._ports is not None or element._labels is not None):
					return self._RenderWithDecorations(items, element)

				return items

		ex = TypeError(f"Element is not supported by '{self.__class__.__name__}'.")
		ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
		ex.add_note("Draw it with a drawable class of 'pyTooling.Cartesian2D.Drawing'.")
		raise ex

	def _RenderWithLineMarkers(self, line: LineMarkersMixin) -> Iterator[_Item]:
		"""
		Render a line with a marker at its start or end: a path, which ends where a marker covers the line, and the markers.

		:param line: The line segment, arc segment, Bezier segment, path or polyline.
		:returns:    The path's parts and the markers' parts.
		"""
		path, shapes = line._DrawnParts()
		if path is not None:
			yield from self._RenderPath(path)

		for shape in shapes:
			yield from self._RenderElement(shape)

	def _RenderWithDecorations(self, items: Iterator[_Item], shape: Shape) -> Iterator[_Item]:
		"""
		Render a shape's parts, followed by the markers of its ports and by its labels.

		:param items: The parts the shape is rendered to.
		:param shape: The shape.
		:returns:     The shape's parts, the markers' parts and the labels' parts.
		"""
		yield from items
		yield from self._RenderMarkers(shape)
		yield from self._RenderLabels(shape)

	def _RenderMarkers(self, element: PortsMixin) -> Iterator[_Item]:
		"""
		Render the markers of a shape's or group's ports.

		:param element: The shape or group.
		:returns:       The markers' parts.
		"""
		if element._ports is not None:
			for port in element._ports.values():
				if port._marker is not None:
					yield from self._RenderMarker(port)

	def _RenderLabels(self, element: LabelsMixin) -> Iterator[_Item]:
		"""
		Render the labels of a shape or group, in insertion order.

		:param element: The shape or group.
		:returns:       The labels' parts.
		"""
		if element._labels is not None:
			for label in element._labels.values():
				yield from self._RenderLabel(label)

	@staticmethod
	def _AbsoluteOffset(element: Element2D) -> Offset2D[float]:
		"""
		Compute the offset of an element's frame relative to the origin.

		:param element: The element.
		:returns:       A new 2D-offset, ``(0, 0)`` for an element without a frame.
		"""
		frame = element.Frame
		return Offset2D(0, 0) if frame is None else frame.AbsoluteOffset

	@staticmethod
	def _AbsoluteRotation(element: Element2D) -> float:
		"""
		Compute the angle of an element's frame relative to the origin's axes.

		:param element: The element.
		:returns:       The angle in degrees, counterclockwise with the y-axis up, ``0.0`` for an element without a frame.
		"""
		frame = element.Frame
		return 0.0 if frame is None else frame.AbsoluteRotation

	def _Baselines(self, text: Text) -> tuple[float, ...]:
		"""
		Compute the y-coordinates of the baselines of a text's lines, in the text's frame.

		The lines are placed like in :attr:`Text.BoundingBox <pyTooling.Cartesian2D.Drawing.Text.BoundingBox>`: a line is
		one font size high, 0.8 of it above the baseline, and consecutive baselines are :attr:`Text.LineHeight
		<pyTooling.Cartesian2D.Drawing.Text.LineHeight>` times the font size apart, downwards on the canvas.

		:param text: The text.
		:returns:    A tuple containing the baselines' y-coordinates, from the first to the last line.
		"""
		size =   text._font._size
		step =   text._lineHeight * size
		ascent = text._ASCENT * size
		count =  text.LineCount
		anchor = text._anchor
		if anchor is VerticalAnchor.Top:
			first = ascent
		elif anchor is VerticalAnchor.Middle:
			first = ascent - (size + (count - 1) * step) / 2
		elif anchor is VerticalAnchor.Baseline:
			first = 0.0
		else:
			first = ascent - size - (count - 1) * step

		down = -1 if self._direction is YAxisDirection.Up else 1
		y =    text._position._y
		return tuple(y + down * (first + line * step) for line in range(count))

	def _LineAnchors(self, text: Text) -> tuple[tuple[float, float], ...]:
		"""
		Compute the points the lines of a text are anchored at - aligned on the baseline -, in the text's frame.

		Each point is the line's anchor (the position's x-coordinate on the line's :meth:`baseline <_Baselines>`), turned
		about the position by :attr:`Text.Rotation <pyTooling.Cartesian2D.Drawing.Text.Rotation>`. A renderer drawing
		each line on its own rotates it by the same angle about its anchor.

		:param text: The text.
		:returns:    A tuple containing the anchors, each as a 2-tuple of its x- and y-coordinate, from the first to the
		             last line.
		"""
		x = text._position._x
		y = text._position._y
		if text._rotation == 0:
			return tuple((x, baseline) for baseline in self._Baselines(text))

		sine, cosine = toSineAndCosine(text._rotation)
		return tuple((x - (baseline - y) * sine, y + (baseline - y) * cosine) for baseline in self._Baselines(text))

	def _DashPattern(self, stroke: Stroke) -> tuple[float, float]:
		"""
		Compute the length of a dash or dot and of a gap of a dashed or dotted stroke.

		:param stroke: The dashed or dotted stroke.
		:returns:      A 2-tuple consisting of:

		               * The length of a dash or dot, in the unit of the coordinates.
		               * The length of a gap, in the unit of the coordinates.
		"""
		pattern = self.DASH_PATTERN if stroke._lineStyle is LineStyle.Dashed else self.DOT_PATTERN
		width =   stroke._width
		return (pattern[0] * width, pattern[1] * width)

	@staticmethod
	def _PatternFrame(fill: PatternFill, offset: Offset2D, rotation: float) -> tuple[float, float, float]:
		"""
		Compute the angle and the origin of a pattern in a frame.

		The pattern is a grid of square cells fixed to the origin of the drawing. So another cell's corner near the frame's
		origin can be the origin of the grid too.

		:param fill:     The pattern.
		:param offset:   Offset of the frame relative to the origin of the drawing.
		:param rotation: Angle of the frame in degrees, counterclockwise with the y-axis up.
		:returns:        A 3-tuple consisting of:

		                 * The angle of the grid in the frame, in degrees.
		                 * The x-coordinate of a cell's corner on the grid's axes, from 0 to less than the distance.
		                 * The y-coordinate of a cell's corner on the grid's axes, from 0 to less than the distance.
		"""
		angle = (fill._angle - rotation) % fill._SYMMETRY
		sine, cosine = toSineAndCosine(angle + rotation)
		return (
			angle,
			(-offset._xOffset * cosine - offset._yOffset * sine) % fill._distance,
			(offset._xOffset * sine - offset._yOffset * cosine) % fill._distance
		)

	def _PatternGrid(
		self,
		element: Element2D,
		fill:    PatternFill
	) -> tuple[float, BoundingBox2D[float], tuple[float, ...], tuple[float, ...]]:
		"""
		Compute the lines or dots of a pattern, which cross the bounding box of an area.

		The line or dot of a cell is in the middle of the cell. All coordinates are on the grid's axes: the axes of the
		area's frame rotated by the returned angle.

		:param element: The element with the area.
		:param fill:    The pattern.
		:returns:       A 4-tuple consisting of:

		                * The angle of the grid in the element's frame, in degrees.
		                * The bounding box of the area on the grid's axes.
		                * The x-coordinates of the columns of cells.
		                * The y-coordinates of the rows of cells.
		"""
		angle, x, y = self._PatternFrame(fill, self._AbsoluteOffset(element), self._AbsoluteRotation(element))
		sine, cosine = toSineAndCosine(angle)
		box =      element._RotatedBoundingBox(-sine, cosine)
		distance = fill._distance
		columns =  range(floor((box._minX - x) / distance), floor((box._maxX - x) / distance) + 1)
		rows =     range(floor((box._minY - y) / distance), floor((box._maxY - y) / distance) + 1)
		return (
			angle,
			box,
			tuple(x + (column + 0.5) * distance for column in columns),
			tuple(y + (row + 0.5) * distance for row in rows)
		)

	@staticmethod
	def _FormatNumber(value: float) -> str:
		"""
		Format a coordinate or length with at most three decimals, without trailing zeros.

		:param value: The number.
		:returns:     The number as text, ``0`` for a value rounding to zero.
		"""
		text = f"{value:.3f}".rstrip("0").rstrip(".")
		return "0" if text == "-0" else text

	@abstractmethod
	def _RenderLineSegment(self, segment: LineSegment2D) -> Iterator[_Item]:
		"""
		Render a drawable line segment.

		:param segment: The line segment.
		:returns:       The parts the line segment is rendered to.
		"""

	@abstractmethod
	def _RenderArcSegment(self, segment: ArcSegment2D) -> Iterator[_Item]:
		"""
		Render a drawable arc segment.

		:param segment: The arc segment.
		:returns:       The parts the arc segment is rendered to.
		"""

	@abstractmethod
	def _RenderEllipticalArcSegment(self, segment: EllipticalArcSegment2D) -> Iterator[_Item]:
		"""
		Render a drawable elliptical arc segment.

		:param segment: The elliptical arc segment.
		:returns:       The parts the elliptical arc segment is rendered to.
		"""

	@abstractmethod
	def _RenderQuadraticBezierSegment(self, segment: QuadraticBezierSegment2D) -> Iterator[_Item]:
		"""
		Render a drawable quadratic Bezier segment.

		:param segment: The quadratic Bezier segment.
		:returns:       The parts the Bezier segment is rendered to.
		"""

	@abstractmethod
	def _RenderCubicBezierSegment(self, segment: CubicBezierSegment2D) -> Iterator[_Item]:
		"""
		Render a drawable cubic Bezier segment.

		:param segment: The cubic Bezier segment.
		:returns:       The parts the Bezier segment is rendered to.
		"""

	@abstractmethod
	def _RenderPolygon(
		self,
		polygon: Union[
			Polygon, Triangle, RightTriangle, IsoscelesTriangle, EquilateralTriangle, Trapezium, Parallelogram, Rectangle,
			Square, Rhombus, Kite, RegularPolygon
		]
	) -> Iterator[_Item]:
		"""
		Render a drawable polygon, trapezium, rectangle or square.

		:param polygon: The polygon.
		:returns:       The parts the polygon is rendered to.
		"""

	@abstractmethod
	def _RenderCorneredPolygon(self, polygon: CorneredPolygon) -> Iterator[_Item]:
		"""
		Render a drawable cornered polygon.

		:param polygon: The cornered polygon.
		:returns:       The parts the cornered polygon is rendered to.
		"""

	@abstractmethod
	def _RenderCircle(self, circle: Circle) -> Iterator[_Item]:
		"""
		Render a drawable circle.

		:param circle: The circle.
		:returns:      The parts the circle is rendered to.
		"""

	@abstractmethod
	def _RenderEllipse(self, ellipse: Ellipse) -> Iterator[_Item]:
		"""
		Render a drawable ellipse.

		:param ellipse: The ellipse.
		:returns:       The parts the ellipse is rendered to.
		"""

	@abstractmethod
	def _RenderCircularSector(self, sector: CircularSector) -> Iterator[_Item]:
		"""
		Render a drawable circular sector.

		:param sector: The circular sector.
		:returns:      The parts the sector is rendered to.
		"""

	@abstractmethod
	def _RenderCircularSegment(self, segment: CircularSegment) -> Iterator[_Item]:
		"""
		Render a drawable circular segment.

		:param segment: The circular segment.
		:returns:       The parts the segment is rendered to.
		"""

	@abstractmethod
	def _RenderAnnulus(self, annulus: Annulus) -> Iterator[_Item]:
		"""
		Render a drawable annulus, its ring filled and its hole left free.

		:param annulus: The annulus.
		:returns:       The parts the annulus is rendered to.
		"""

	@abstractmethod
	def _RenderAnnularSector(self, sector: AnnularSector) -> Iterator[_Item]:
		"""
		Render a drawable annular sector.

		:param sector: The annular sector.
		:returns:      The parts the sector is rendered to.
		"""

	@abstractmethod
	def _RenderEllipticalSector(self, sector: EllipticalSector) -> Iterator[_Item]:
		"""
		Render a drawable elliptical sector.

		:param sector: The elliptical sector.
		:returns:      The parts the sector is rendered to.
		"""

	@abstractmethod
	def _RenderEllipticalSegment(self, segment: EllipticalSegment) -> Iterator[_Item]:
		"""
		Render a drawable elliptical segment.

		:param segment: The elliptical segment.
		:returns:       The parts the segment is rendered to.
		"""

	@abstractmethod
	def _RenderPath(self, path: Union[DrawablePath, Polyline]) -> Iterator[_Item]:
		"""
		Render a drawable path or polyline.

		:param path: The path.
		:returns:    The parts the path is rendered to.
		"""

	@abstractmethod
	def _RenderText(self, text: Text) -> Iterator[_Item]:
		"""
		Render a text.

		:param text: The text.
		:returns:    The parts the text is rendered to.
		"""

	@abstractmethod
	def _RenderGroup(self, group: Group2D) -> Iterator[_Item]:
		"""
		Render a group, its children, the markers of its ports and its labels.

		:param group: The group.
		:returns:     The parts the group is rendered to.
		"""

	@abstractmethod
	def _RenderMarker(self, port: Port) -> Iterator[_Item]:
		"""
		Render the marker of a port at the port's position.

		The marker's coordinates are relative to :attr:`Port.Position <pyTooling.Cartesian2D.Shapes.Port.Position>`.

		:param port: The port.
		:returns:    The parts the marker is rendered to.
		"""

	@abstractmethod
	def _RenderLabel(self, label: Label) -> Iterator[_Item]:
		"""
		Render the text of a label at the label's position.

		The text's coordinates are relative to :attr:`Label.Position <pyTooling.Cartesian2D.Shapes.Label.Position>`, in
		the coordinates of the ports of the label's shape or group.

		:param label: The label.
		:returns:     The parts the label's text is rendered to.
		"""
