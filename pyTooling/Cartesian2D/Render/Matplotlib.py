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
Render a drawing of :mod:`pyTooling.Cartesian2D.Drawing` as an image with :term:`matplotlib`.

.. code-block:: python

   from pathlib import Path
   from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer

   png = MatplotlibRenderer(canvas).Render()
   MatplotlibRenderer(canvas, dpi=288).Write(Path("Example.png"))

:term:`matplotlib` is an :ref:`optional dependency <DEP/diagram>`, installed by the extra ``pyTooling[diagram]``. It is
imported when a drawing is rendered, so this module imports without it.

.. hint::

   See :ref:`high-level help <RENDER/Cartesian2D/Matplotlib>` for explanations and usage examples.
"""
from __future__                    import annotations

from io                            import BytesIO
from math                          import atan2, degrees
from typing                        import TYPE_CHECKING, Any, ClassVar, Iterator, Optional as Nullable, Union

from pyTooling.Decorators          import export, readonly
from pyTooling.Exceptions          import MissingDependencyError
from pyTooling.Common              import getFullyQualifiedName, StringEnum
from pyTooling                     import Cartesian2D
from pyTooling.Cartesian2D         import Element2D, Segment2D
from pyTooling.Cartesian2D.Groups  import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Shapes  import Port, Label
from pyTooling.Cartesian2D.Drawing import TextAlignment, LineStyle, FontStyle, Color, RGBAColor, Stroke, Fill, \
                                          StyleMixin, PatternFill, HatchFill, CrossHatchFill, DotFill, LineSegment2D, \
                                          ArcSegment2D, EllipticalArcSegment2D, QuadraticBezierSegment2D, \
                                          CubicBezierSegment2D, Polygon, Triangle, RightTriangle, IsoscelesTriangle, \
                                          EquilateralTriangle, Trapezium, Parallelogram, Rectangle, Square, Rhombus, \
                                          Kite, Circle, Ellipse, RegularPolygon, CorneredPolygon, CircularSector, \
                                          CircularSegment, Annulus, AnnularSector, EllipticalSector, \
                                          EllipticalSegment, Path as DrawablePath, Polyline, Text
from pyTooling.Cartesian2D.Render  import Renderer

if TYPE_CHECKING:
	from matplotlib.artist           import Artist
	from matplotlib.patches          import Patch
	from matplotlib.path             import Path as MatplotlibPath
	from matplotlib.transforms       import Affine2D


@export
class MatplotlibFormat(StringEnum):
	"""Image format of a :class:`MatplotlibRenderer`, by file suffix."""

	PNG = "png"    #: A PNG image (raster graphics).
	PDF = "pdf"    #: A PDF document (vector graphics).
	SVG = "svg"    #: An SVG image (vector graphics).

	DEFAULT = PNG  #: The format used if none is given.


@export
class MatplotlibRenderer(Renderer[bytes, "Artist"]):
	"""
	Renders a canvas, a group or a drawable element with :term:`matplotlib` as PNG, PDF or SVG image.

	The figure is as large as the drawn area: one unit of the coordinates is one point (1/72 inch) of the figure, and the
	resolution of a PNG image is :attr:`DPI`. The background is :attr:`Background`, white by default.
	:class:`CurrentColor <pyTooling.Cartesian2D.Drawing.CurrentColor>` is drawn in its :meth:`ToRGBA
	<pyTooling.Cartesian2D.Drawing.CurrentColor.ToRGBA>` color, black. A font's family is handed to matplotlib, which
	resolves a generic family like ``monospace`` and a font name.

	matplotlib's object API is used, so no global :mod:`~matplotlib.pyplot` state is touched and no display is needed.
	Every element is drawn at its absolute coordinates: the coordinates of its frame are rotated and moved by an
	:class:`~matplotlib.transforms.Affine2D` transform.

	A pattern (:class:`~pyTooling.Cartesian2D.Drawing.PatternFill`) is drawn as lines or circles, which are cut off at the
	area's border. matplotlib's own ``hatch`` isn't used, as it has no exact angle and distance.
	"""

	FORMATS: ClassVar[type[MatplotlibFormat]] = MatplotlibFormat  #: The file formats this renderer writes, by file suffix.

	_ALIGNMENTS: ClassVar[dict[TextAlignment, str]] = {
		TextAlignment.Left:   "left",
		TextAlignment.Center: "center",
		TextAlignment.Right:  "right"
	}  #: Horizontal alignment of matplotlib per alignment.
	_FONT_STYLES: ClassVar[dict[FontStyle, str]] = {
		FontStyle.Upright: "normal",
		FontStyle.Italic:  "italic",
		FontStyle.Slanted: "oblique"
	}  #: Font style of matplotlib per posture of the letters.

	_dpi:        int              #: Resolution of a PNG image in dots per inch.
	_background: Nullable[Color]  #: Color of the background, or ``None`` for a transparent background.

	def __init__(
		self,
		element:    Union[Canvas2D, Element2D],
		*,
		margin:     float = 0.0,
		dpi:        int = 144,
		background: Nullable[Color] = RGBAColor(255, 255, 255)
	) -> None:
		"""
		Initializes a matplotlib renderer for a canvas, a group or a drawable element.

		:param element:     The canvas, group or drawable element to draw.
		:param margin:      Optional, space added on each side of the drawn area. Default: ``0.0``.
		:param dpi:         Optional, resolution of a PNG image in dots per inch. Default: ``144``, two pixels per point.
		:param background:  Optional, color of the background, or ``None`` for a transparent background. Default:
		                    ``RGBAColor(255, 255, 255)``, white.
		:raises ValueError: If parameter 'element' is None.
		:raises TypeError:  If parameter 'element' is not of type :class:`~pyTooling.Cartesian2D.Groups.Canvas2D` or
		                    :class:`~pyTooling.Cartesian2D.Element2D`.
		:raises ValueError: If parameter 'margin' is None.
		:raises TypeError:  If parameter 'margin' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'margin' is negative.
		:raises ValueError: If parameter 'dpi' is None.
		:raises TypeError:  If parameter 'dpi' is not of type :class:`int`.
		:raises ValueError: If parameter 'dpi' isn't positive.
		:raises TypeError:  If parameter 'background' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Color`.
		"""
		super().__init__(element, margin=margin)

		if dpi is None:
			raise ValueError("Parameter 'dpi' is None.")
		elif not isinstance(dpi, int):
			ex = TypeError("Parameter 'dpi' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(dpi)}'.")
			raise ex
		elif dpi <= 0:
			ex = ValueError("Parameter 'dpi' isn't positive.")
			ex.add_note(f"Got value '{dpi}'.")
			raise ex

		if background is not None and not isinstance(background, Color):
			ex = TypeError("Parameter 'background' is not of type 'Color'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(background)}'.")
			raise ex

		self._dpi =        dpi
		self._background = background

	@readonly
	def DPI(self) -> int:
		"""
		Read-only property to access the resolution of a PNG image (:attr:`_dpi`).

		:returns: Resolution in dots per inch.
		"""
		return self._dpi

	@readonly
	def Background(self) -> Nullable[Color]:
		"""
		Read-only property to access the color of the background (:attr:`_background`).

		:returns: The background's color, or ``None`` for a transparent background.
		"""
		return self._background

	def Render(self, fileFormat: MatplotlibFormat = MatplotlibFormat.DEFAULT) -> bytes:
		"""
		Render the drawing as an image.

		:param fileFormat:              Optional, the image format. Default: :attr:`MatplotlibFormat.DEFAULT`, a PNG image.
		:returns:                       The image file's content.
		:raises ValueError:             If parameter 'fileFormat' is None.
		:raises TypeError:              If parameter 'fileFormat' is not of type :class:`MatplotlibFormat`.
		:raises MissingDependencyError: If matplotlib isn't installed. |br|
		                                Install the extra ``pyTooling[diagram]``.
		:raises EmptyGroupError:        If the drawn area is the bounding box of a canvas or group without children.
		:raises TypeError:              If the drawing holds an element, which isn't drawable.
		:raises TypeError:              If the drawing holds an area with a pattern of an unknown class.
		"""
		if fileFormat is None:
			raise ValueError("Parameter 'fileFormat' is None.")
		elif not isinstance(fileFormat, MatplotlibFormat):
			ex = TypeError("Parameter 'fileFormat' is not of type 'MatplotlibFormat'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fileFormat)}'.")
			raise ex

		try:
			from matplotlib        import rc_context
			from matplotlib.figure import Figure
		except ImportError as ex:
			raise MissingDependencyError(dependency="matplotlib", extra="diagram") from ex

		extent =     self.Extent
		width =      extent._maxX - extent._minX
		height =     extent._maxY - extent._minY
		background = "none" if self._background is None else self._Color(self._background)
		with rc_context({"lines.scale_dashes": False, "svg.fonttype": "none", "text.hinting": "none"}):
			figure = Figure(figsize=(width / 72, height / 72), facecolor=background)
			axes =   figure.add_axes((0.0, 0.0, 1.0, 1.0))
			axes.set_xlim(extent._minX, extent._maxX)
			if self._direction is YAxisDirection.Up:
				axes.set_ylim(extent._minY, extent._maxY)
			else:
				axes.set_ylim(extent._maxY, extent._minY)

			axes.set_axis_off()

			element = self._element
			for child in element._children if isinstance(element, Canvas2D) else (element, ):
				for artist in self._RenderElement(child):
					clipPath, _ = artist.get_transformed_clip_path_and_affine()
					axes.add_artist(artist)
					if clipPath is not None:
						artist.set_clip_path(clipPath, axes.transData)

			buffer = BytesIO()
			figure.savefig(buffer, format=fileFormat.value, dpi=self._dpi, facecolor=background)

		return buffer.getvalue()

	def _Encode(self, fileFormat: MatplotlibFormat) -> bytes:
		"""
		Render the drawing as the content of an image file.

		:param fileFormat: The file format, a member of :class:`MatplotlibFormat`.
		:returns:          The image file's content.
		"""
		return self.Render(fileFormat)

	@staticmethod
	def _Color(color: Color) -> tuple[float, float, float, float]:
		"""
		Convert a color to matplotlib's RGBA tuple.

		:param color: The color.
		:returns:     A 4-tuple consisting of:

		              * The red component, from 0.0 to 1.0.
		              * The green component, from 0.0 to 1.0.
		              * The blue component, from 0.0 to 1.0.
		              * The opacity, from 0.0 to 1.0.
		"""
		rgba = color.ToRGBA()
		return (rgba._red / 255, rgba._green / 255, rgba._blue / 255, rgba._alpha)

	def _Style(self, stroke: Nullable[Stroke], fill: Nullable[Fill]) -> dict[str, Any]:
		"""
		Compute the keyword arguments of a patch drawing an element's stroke and fill.

		:param stroke: The element's stroke, or ``None`` for no outline.
		:param fill:   The element's fill, or ``None`` for a transparent area. The area of a pattern is transparent, as
		               :meth:`_RenderArea` draws the pattern.
		:returns:      The keyword arguments ``edgecolor``, ``linewidth``, ``linestyle`` and ``facecolor``.
		"""
		if stroke is None:
			style = {"edgecolor": "none", "linewidth": 0.0, "linestyle": "solid"}
		else:
			style = {
				"edgecolor": self._Color(stroke._color),
				"linewidth": stroke._width,
				"linestyle": "solid" if stroke._lineStyle is LineStyle.Solid else (0.0, self._DashPattern(stroke))
			}

		style["facecolor"] = "none" if fill is None or isinstance(fill, PatternFill) else self._Color(fill._color)
		return style

	def _RenderArea(self, element: StyleMixin, patch: Patch) -> Iterator[Artist]:
		"""
		Render the area of an element, which can be filled by a pattern.

		The artists of a pattern have the area's border as clip path, in absolute coordinates like the artists themselves.

		:param element:    The element.
		:param patch:      The patch drawing the element.
		:returns:          The patch; before it for a pattern, a patch of the background and a patch of the lines or dots.
		:raises TypeError: If the element is filled by a pattern of an unknown class.
		"""
		from matplotlib.patches    import PathPatch
		from matplotlib.transforms import IdentityTransform

		fill = element._fill
		if isinstance(fill, PatternFill):
			border = patch.get_patch_transform().transform_path(patch.get_path())
			if fill._background is not None:
				yield PathPatch(border, **self._Style(None, Fill(fill._background)))

			if isinstance(fill, DotFill):
				style = self._Style(None, Fill(fill._color))
			elif isinstance(fill, HatchFill):
				style = self._Style(Stroke(fill._lineWidth, fill._color), None)
			else:
				ex = TypeError(f"Pattern is not supported by '{self.__class__.__name__}'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(fill)}'.")
				raise ex

			marks = PathPatch(self._PatternPath(element, fill), capstyle="butt", snap=False, **style)
			marks.set_clip_path(border, IdentityTransform())
			yield marks

		yield patch

	def _PatternPath(self, element: StyleMixin, fill: Union[HatchFill, DotFill]) -> MatplotlibPath:
		"""
		Compute the matplotlib path of a pattern's lines or dots in the bounding box of an element.

		:param element: The element.
		:param fill:    The pattern.
		:returns:       The path, in absolute coordinates.
		"""
		from matplotlib.path       import Path as MatplotlibPath
		from matplotlib.transforms import Affine2D

		angle, box, columns, rows = self._PatternGrid(element, fill)
		if isinstance(fill, DotFill):
			circle = MatplotlibPath.circle((0, 0), fill._radius)
			path =   MatplotlibPath.make_compound_path(
				*(circle.transformed(Affine2D().translate(x, y)) for x in columns for y in rows)
			)
		else:
			vertices = []
			for y in rows:
				vertices.extend(((box._minX, y), (box._maxX, y)))

			if isinstance(fill, CrossHatchFill):
				for x in columns:
					vertices.extend(((x, box._minY), (x, box._maxY)))

			path = MatplotlibPath(vertices, [MatplotlibPath.MOVETO, MatplotlibPath.LINETO] * (len(vertices) // 2))

		return path.transformed(Affine2D().rotate_deg(angle) + self._FrameTransform(element))

	def _FrameTransform(self, element: Element2D) -> Affine2D:
		"""
		Create the transform from the coordinates of an element's frame to absolute coordinates.

		:param element: The element.
		:returns:       A transform rotating by the frame's absolute rotation, then moving by its absolute offset.
		"""
		from matplotlib.transforms import Affine2D

		offset = self._AbsoluteOffset(element)
		return Affine2D().rotate_deg(self._AbsoluteRotation(element)).translate(offset._xOffset, offset._yOffset)

	def _SegmentPath(self, segment: Segment2D) -> tuple[list[tuple[float, float]], list[int]]:
		"""
		Compute the vertices and codes of a matplotlib path drawing a segment from its start point.

		An arc segment is approximated by cubic Bezier curves, as matplotlib does for every arc. An elliptical arc segment
		is approximated by the image of the curves of the circular arc with its parametric angles on the ellipse.

		:param segment:    The line segment, arc segment, elliptical arc segment or Bezier segment.
		:returns:          A 2-tuple consisting of:

		                   * The x- and y-coordinate of each vertex in the segment's frame, without the start point.
		                   * The path code of each vertex, without the start point.
		:raises TypeError: If parameter 'segment' is not a line segment, arc segment, elliptical arc segment or Bezier
		                   segment.
		"""
		from matplotlib.path import Path as MatplotlibPath

		if isinstance(segment, Cartesian2D.LineSegment2D):
			end = segment._end
			return [(end._x, end._y)], [MatplotlibPath.LINETO]
		elif isinstance(segment, Cartesian2D.ArcSegment2D):
			center = segment.Center
			radius = segment.Radius
			start =  degrees(segment.StartAngle)
			sweep =  degrees(segment.SweepAngle)
			if sweep > 0:
				arc = MatplotlibPath.arc(start, start + sweep).vertices
			else:
				arc = MatplotlibPath.arc(start + sweep, start).vertices[::-1]

			vertices = [(center._x + radius * x, center._y + radius * y) for x, y in arc[1:]]
			return vertices, [MatplotlibPath.CURVE4] * len(vertices)
		elif isinstance(segment, Cartesian2D.EllipticalArcSegment2D):
			center =                 segment._center
			directionX =             segment._axisDirection._xOffset
			directionY =             segment._axisDirection._yOffset
			firstRadius =            segment._firstRadius
			secondRadius =           segment._secondRadius
			startAngle, sweepAngle = segment._Angles()
			if sweepAngle > 0:
				arc = MatplotlibPath.arc(startAngle, startAngle + sweepAngle).vertices
			else:
				arc = MatplotlibPath.arc(startAngle + sweepAngle, startAngle).vertices[::-1]

			vertices = [
				(
					center._x + firstRadius * x * directionX - secondRadius * y * directionY,
					center._y + firstRadius * x * directionY + secondRadius * y * directionX
				)
				for x, y in arc[1:]
			]
			return vertices, [MatplotlibPath.CURVE4] * len(vertices)
		elif isinstance(segment, Cartesian2D.QuadraticBezierSegment2D):
			control = segment._controlPoints[0]
			end =     segment._end
			return [(control._x, control._y), (end._x, end._y)], [MatplotlibPath.CURVE3] * 2
		elif isinstance(segment, Cartesian2D.CubicBezierSegment2D):
			vertices = [(point._x, point._y) for point in (*segment._controlPoints, segment._end)]
			return vertices, [MatplotlibPath.CURVE4] * 3

		ex = TypeError(f"Segment is not supported by '{self.__class__.__name__}'.")
		ex.add_note(f"Got type '{getFullyQualifiedName(segment)}'.")
		raise ex

	def _PathPatch(
		self,
		segments:  tuple[Segment2D, ...],
		closed:    bool,
		transform: Affine2D,
		stroke:    Nullable[Stroke],
		fill:      Nullable[Fill]
	) -> Artist:
		"""
		Create a patch drawing a chain of segments.

		:param segments:  The segments, each starting at the end point of the previous one.
		:param closed:    If ``True``, the path is closed.
		:param transform: Transform from the segments' frame to absolute coordinates.
		:param stroke:    The stroke, or ``None`` for no outline.
		:param fill:      The fill, or ``None`` for a transparent area.
		:returns:         A matplotlib path patch.
		"""
		from matplotlib.patches import PathPatch
		from matplotlib.path    import Path as MatplotlibPath

		start =    segments[0]._start
		vertices = [(start._x, start._y)]
		codes =    [MatplotlibPath.MOVETO]
		for segment in segments:
			segmentVertices, segmentCodes = self._SegmentPath(segment)
			vertices.extend(segmentVertices)
			codes.extend(segmentCodes)

		if closed:
			vertices.append(vertices[0])
			codes.append(MatplotlibPath.CLOSEPOLY)

		path = MatplotlibPath(vertices, codes).transformed(transform)
		return PathPatch(path, capstyle="butt", **self._Style(stroke, fill))

	def _RenderLineSegment(self, segment: LineSegment2D) -> Iterator[Artist]:
		"""
		Render a drawable line segment as a path patch.

		:param segment: The line segment.
		:returns:       The element's patch.
		"""
		yield self._PathPatch((segment, ), False, self._FrameTransform(segment), segment._stroke, None)

	def _RenderArcSegment(self, segment: ArcSegment2D) -> Iterator[Artist]:
		"""
		Render a drawable arc segment as a path patch.

		:param segment: The arc segment.
		:returns:       The element's patch.
		"""
		yield self._PathPatch((segment, ), False, self._FrameTransform(segment), segment._stroke, None)

	def _RenderEllipticalArcSegment(self, segment: EllipticalArcSegment2D) -> Iterator[Artist]:
		"""
		Render a drawable elliptical arc segment as a path patch.

		:param segment: The elliptical arc segment.
		:returns:       The element's patch.
		"""
		yield self._PathPatch((segment, ), False, self._FrameTransform(segment), segment._stroke, None)

	def _RenderQuadraticBezierSegment(self, segment: QuadraticBezierSegment2D) -> Iterator[Artist]:
		"""
		Render a drawable quadratic Bezier segment as a path patch.

		:param segment: The quadratic Bezier segment.
		:returns:       The element's patch.
		"""
		yield self._PathPatch((segment, ), False, self._FrameTransform(segment), segment._stroke, None)

	def _RenderCubicBezierSegment(self, segment: CubicBezierSegment2D) -> Iterator[Artist]:
		"""
		Render a drawable cubic Bezier segment as a path patch.

		:param segment: The cubic Bezier segment.
		:returns:       The element's patch.
		"""
		yield self._PathPatch((segment, ), False, self._FrameTransform(segment), segment._stroke, None)

	def _RenderPolygon(
		self,
		polygon: Union[
			Polygon, Triangle, RightTriangle, IsoscelesTriangle, EquilateralTriangle, Trapezium, Parallelogram, Rectangle,
			Square, Rhombus, Kite, RegularPolygon
		]
	) -> Iterator[Artist]:
		"""
		Render a drawable polygon, trapezium, rectangle or square as a polygon patch.

		:param polygon: The polygon.
		:returns:       The element's patch, after the patches of its pattern.
		"""
		from matplotlib.patches import Polygon as PolygonPatch

		patch = PolygonPatch(
			self._FrameTransform(polygon).transform([(point._x, point._y) for point in polygon._points]),
			closed=True,
			**self._Style(polygon._stroke, polygon._fill)
		)
		yield from self._RenderArea(polygon, patch)

	def _RenderCorneredPolygon(self, polygon: CorneredPolygon) -> Iterator[Artist]:
		"""
		Render a drawable cornered polygon as a path patch of its outline.

		:param polygon: The cornered polygon.
		:returns:       The element's patch, after the patches of its pattern.
		"""
		outline = polygon.Outline
		patch =   self._PathPatch(outline._segments, True, self._FrameTransform(polygon), polygon._stroke, polygon._fill)
		yield from self._RenderArea(polygon, patch)

	def _RenderCircle(self, circle: Circle) -> Iterator[Artist]:
		"""
		Render a drawable circle as a circle patch.

		:param circle: The circle.
		:returns:      The element's patch, after the patches of its pattern.
		"""
		from matplotlib.patches import Circle as CirclePatch

		center = circle._center
		patch = CirclePatch(
			tuple(self._FrameTransform(circle).transform_point((center._x, center._y)).tolist()),
			circle._radius,
			**self._Style(circle._stroke, circle._fill)
		)
		yield from self._RenderArea(circle, patch)

	def _RenderEllipse(self, ellipse: Ellipse) -> Iterator[Artist]:
		"""
		Render a drawable ellipse as an ellipse patch, rotated in the direction of its first axis and by its frame's
		rotation.

		:param ellipse: The ellipse.
		:returns:       The element's patch, after the patches of its pattern.
		"""
		from matplotlib.patches import Ellipse as EllipsePatch

		center =    ellipse._center
		direction = ellipse._axisDirection
		patch = EllipsePatch(
			tuple(self._FrameTransform(ellipse).transform_point((center._x, center._y)).tolist()),
			2 * ellipse._firstRadius,
			2 * ellipse._secondRadius,
			angle=degrees(atan2(direction._yOffset, direction._xOffset)) + self._AbsoluteRotation(ellipse),
			**self._Style(ellipse._stroke, ellipse._fill)
		)
		yield from self._RenderArea(ellipse, patch)

	def _RenderCircularSector(self, sector: CircularSector) -> Iterator[Artist]:
		"""
		Render a drawable circular sector as a wedge patch, its angles turned by its frame's rotation.

		:param sector: The circular sector.
		:returns:      The element's patch, after the patches of its pattern.
		"""
		from matplotlib.patches import Wedge

		center =     sector._center
		startAngle = sector._startAngle + self._AbsoluteRotation(sector)
		patch = Wedge(
			tuple(self._FrameTransform(sector).transform_point((center._x, center._y)).tolist()),
			sector._radius,
			startAngle,
			startAngle + sector._sweepAngle,
			**self._Style(sector._stroke, sector._fill)
		)
		yield from self._RenderArea(sector, patch)

	def _RenderCircularSegment(self, segment: CircularSegment) -> Iterator[Artist]:
		"""
		Render a drawable circular segment as a path patch of its outline; matplotlib has no patch of a segment.

		:param segment: The circular segment.
		:returns:       The element's patch, after the patches of its pattern.
		"""
		outline = segment.Outline
		patch =   self._PathPatch(outline._segments, True, self._FrameTransform(segment), segment._stroke, segment._fill)
		yield from self._RenderArea(segment, patch)

	def _RenderAnnulus(self, annulus: Annulus) -> Iterator[Artist]:
		"""
		Render a drawable annulus as an annulus patch, its outer radius and the ring's width.

		:param annulus: The annulus.
		:returns:       The element's patch, after the patches of its pattern.
		"""
		from matplotlib.patches import Annulus as AnnulusPatch

		center = annulus._center
		patch = AnnulusPatch(
			tuple(self._FrameTransform(annulus).transform_point((center._x, center._y)).tolist()),
			annulus._outerRadius,
			annulus._outerRadius - annulus._innerRadius,
			**self._Style(annulus._stroke, annulus._fill)
		)
		yield from self._RenderArea(annulus, patch)

	def _RenderAnnularSector(self, sector: AnnularSector) -> Iterator[Artist]:
		"""
		Render a drawable annular sector as a wedge patch with a width, its angles turned by its frame's rotation.

		:param sector: The annular sector.
		:returns:      The element's patch, after the patches of its pattern.
		"""
		from matplotlib.patches import Wedge

		center =     sector._center
		startAngle = sector._startAngle + self._AbsoluteRotation(sector)
		patch = Wedge(
			tuple(self._FrameTransform(sector).transform_point((center._x, center._y)).tolist()),
			sector._outerRadius,
			startAngle,
			startAngle + sector._sweepAngle,
			width=sector._outerRadius - sector._innerRadius,
			**self._Style(sector._stroke, sector._fill)
		)
		yield from self._RenderArea(sector, patch)

	def _RenderEllipticalSector(self, sector: EllipticalSector) -> Iterator[Artist]:
		"""
		Render a drawable elliptical sector as a path patch of its outline; matplotlib has no filled elliptical wedge.

		:param sector: The elliptical sector.
		:returns:      The element's patch, after the patches of its pattern.
		"""
		outline = sector.Outline
		patch =   self._PathPatch(outline._segments, True, self._FrameTransform(sector), sector._stroke, sector._fill)
		yield from self._RenderArea(sector, patch)

	def _RenderEllipticalSegment(self, segment: EllipticalSegment) -> Iterator[Artist]:
		"""
		Render a drawable elliptical segment as a path patch of its outline; matplotlib has no patch of a segment.

		:param segment: The elliptical segment.
		:returns:       The element's patch, after the patches of its pattern.
		"""
		outline = segment.Outline
		patch =   self._PathPatch(outline._segments, True, self._FrameTransform(segment), segment._stroke, segment._fill)
		yield from self._RenderArea(segment, patch)

	def _RenderPath(self, path: Union[DrawablePath, Polyline]) -> Iterator[Artist]:
		"""
		Render a drawable path or polyline as a path patch.

		:param path: The path.
		:returns:    The element's patch, after the patches of its pattern.
		"""
		patch = self._PathPatch(path._segments, path._closed, self._FrameTransform(path), path._stroke, path._fill)
		yield from self._RenderArea(path, patch)

	def _RenderText(self, text: Text) -> Iterator[Artist]:
		"""
		Render a text as a matplotlib text per line, aligned on the line's baseline.

		A stroke outlines the glyphs with a path effect. Each line is rotated about its anchor by the text's
		:attr:`~pyTooling.Cartesian2D.Drawing.Text.Rotation` and its frame's rotation; the angle is negated on a canvas with
		the y-axis pointing down, as matplotlib measures it on the screen.

		:param text: The text.
		:returns:    A text per line of the text.
		"""
		from matplotlib.patheffects import withStroke
		from matplotlib.text        import Text as MatplotlibText

		transform = self._FrameTransform(text)
		angle =     self._AbsoluteRotation(text) + text._rotation
		font =      text._font
		stroke =    text._stroke
		color =     (0.0, 0.0, 0.0, 0.0) if text._fill is None else self._Color(text._fill._color)
		effects =   [] if stroke is None else [withStroke(linewidth=stroke._width, foreground=self._Color(stroke._color))]
		for line, anchor in zip(text.Lines, self._LineAnchors(text)):
			position = transform.transform_point(anchor).tolist()
			yield MatplotlibText(
				position[0],
				position[1],
				line,
				rotation=angle if self._direction is YAxisDirection.Up else -angle,
				rotation_mode="anchor",
				color=color,
				horizontalalignment=self._ALIGNMENTS[text._alignment],
				verticalalignment="baseline",
				fontfamily=font._family,
				fontsize=font._size,
				fontweight="bold" if font._bold else "normal",
				fontstyle=self._FONT_STYLES[font._fontStyle],
				fontvariant="small-caps" if font._smallCaps else "normal",
				path_effects=effects,
				parse_math=False
			)

	def _RenderGroup(self, group: Group2D) -> Iterator[Artist]:
		"""
		Render a group's children, the markers of its ports and its labels; matplotlib draws them at their absolute
		positions.

		:param group:      The group.
		:returns:          The artists of the group's children.
		:raises TypeError: If the group holds an element, which isn't drawable.
		"""
		for child in group._children:
			yield from self._RenderElement(child)

		yield from self._RenderMarkers(group)
		yield from self._RenderLabels(group)

	def _RenderMarker(self, port: Port) -> Iterator[Artist]:
		"""
		Render the marker of a port; matplotlib draws it at its absolute position.

		:param port:       The port.
		:returns:          The artists of the marker.
		:raises TypeError: If the marker isn't drawable.
		"""
		for shape in port._MarkerShapes():
			yield from self._RenderElement(shape)

	def _RenderLabel(self, label: Label) -> Iterator[Artist]:
		"""
		Render the text of a label; matplotlib draws it at its absolute position.

		:param label: The label.
		:returns:     A text per line of the label's text.
		"""
		yield from self._RenderText(label._text)
