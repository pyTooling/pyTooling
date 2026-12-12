# ==================================================================================================================== #
#             _____           _ _               ____                 _                                                 #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  / ___|_ __ __ _ _ __ | |__                                              #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` || |  _| '__/ _` | '_ \| '_ \                                             #
# | |_) | |_| || | (_) | (_) | | | | | | (_| || |_| | | | (_| | |_) | | | |                                            #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)____|_|  \__,_| .__/|_| |_|                                            #
# |_|    |___/                          |___/                 |_|                                                      #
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
Drawing a graph layout on a :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.

:class:`CanvasBuilder` turns a :class:`~pyTooling.Graph.Layout.GraphLayout` into a canvas of drawable shapes from
:mod:`pyTooling.Cartesian2D.Drawing`: a group per edge with its line, its arrowhead and its label, and a group per
vertex with its box and its label. A renderer then writes the canvas in a picture format.

.. code-block:: python

   from pyTooling.Graph.Layout.Layered import LayeredLayout
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   layout = LayeredLayout().Compute(graph)
   canvas = CanvasBuilder().Build(layout)

.. seealso::

   :mod:`pyTooling.Graph.Layout`
      |rarr| The layout's data model.
   :mod:`pyTooling.Cartesian2D.Drawing`
      |rarr| Drawable shapes, texts and their styles.
"""
from __future__                    import annotations

from math                          import hypot
from typing                        import Optional as Nullable

from pyTooling.Common              import getFullyQualifiedName
from pyTooling.Decorators          import export, readonly
from pyTooling.MetaClasses         import ExtendedType
from pyTooling.Cartesian2D         import Point2D, Offset2D, Size2D
from pyTooling.Cartesian2D.Groups  import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing import RGBAColor, Stroke, Fill, Circle, Polygon, Polyline, Rectangle, Text, \
                                          TextAlignment, VerticalAnchor
from pyTooling.Graph.Layout        import LayoutError, GraphLayout, VertexPlacement, EdgeRoute


@export
class CanvasBuilder(metaclass=ExtendedType, slots=True):
	"""
	Builds a canvas from a graph layout.

	The canvas' y-axis points down, like the layout's, and the canvas is as large as the layout plus :attr:`Margin` on
	each side. The edges come first in the canvas' children, so a renderer drawing in this order puts the boxes on top
	of them.

	* Each edge becomes a :class:`~pyTooling.Cartesian2D.Groups.Group2D`, whose value is the edge, holding a
	  :class:`~pyTooling.Cartesian2D.Drawing.Polyline`, an arrowhead :class:`~pyTooling.Cartesian2D.Drawing.Polygon`,
	  a filled :class:`~pyTooling.Cartesian2D.Drawing.Circle` per junction, where the edge branches off its bus, and
	  for an edge with a label a :class:`~pyTooling.Cartesian2D.Drawing.Text` in the layout's font, centered in the
	  label's box.
	* Each vertex becomes a :class:`~pyTooling.Cartesian2D.Groups.Group2D` at the box' top left corner, whose value is the
	  vertex, holding a :class:`~pyTooling.Cartesian2D.Drawing.Rectangle` and a centered
	  :class:`~pyTooling.Cartesian2D.Drawing.Text` in the layout's font.

	The styles of a box, a label, an edge and an edge's label are returned by :meth:`_VertexStroke`, :meth:`_VertexFill`,
	:meth:`_LabelFill`, :meth:`_EdgeStroke` and :meth:`_EdgeLabelFill`, which a derived class overrides to style each
	element, e.g. by a vertex' key-value-pairs.
	"""

	_margin:       float           #: Distance between the layout and the canvas' border.
	_vertexStroke: Stroke          #: Outline of the boxes.
	_vertexFill:   Nullable[Fill]  #: Area of the boxes.
	_labelFill:    Fill            #: Glyphs of the labels.
	_edgeStroke:   Stroke          #: Line of the edges, and outline of the arrowheads.
	_arrowLength:  float           #: Length of an arrowhead.
	_arrowWidth:   float           #: Width of an arrowhead.
	_junctionSize: float           #: Diameter of a junction's dot.

	def __init__(
		self,
		*,
		margin:       float = 10,
		vertexStroke: Stroke = Stroke(1, RGBAColor(0, 0, 0)),
		vertexFill:   Nullable[Fill] = None,
		labelFill:    Fill = Fill(RGBAColor(0, 0, 0)),
		edgeStroke:   Stroke = Stroke(1, RGBAColor(0, 0, 0)),
		arrowLength:  float = 8,
		arrowWidth:   float = 6,
		junctionSize: float = 5
	) -> None:
		"""
		Initializes a canvas builder with its styles.

		:param margin:       Optional, distance between the layout and the canvas' border. Default: ``10``.
		:param vertexStroke: Optional, outline of the boxes. Default: a black line of width ``1``.
		:param vertexFill:   Optional, area of the boxes. Default: ``None``, transparent.
		:param labelFill:    Optional, glyphs of the labels. Default: black.
		:param edgeStroke:   Optional, line of the edges, and outline of the arrowheads, which are filled in its color.
		                     Default: a black line of width ``1``.
		:param arrowLength:  Optional, length of an arrowhead along its edge. Default: ``8``.
		:param arrowWidth:   Optional, width of an arrowhead across its edge. Default: ``6``.
		:param junctionSize: Optional, diameter of the dot marking a junction of a bus. Default: ``5``.
		:raises ValueError:  If parameter 'margin' is None.
		:raises TypeError:   If parameter 'margin' is not of type :class:`float` or :class:`int`.
		:raises ValueError:  If parameter 'margin' is negative.
		:raises ValueError:  If parameter 'vertexStroke' is None.
		:raises TypeError:   If parameter 'vertexStroke' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Stroke`.
		:raises TypeError:   If parameter 'vertexFill' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Fill`.
		:raises ValueError:  If parameter 'labelFill' is None.
		:raises TypeError:   If parameter 'labelFill' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Fill`.
		:raises ValueError:  If parameter 'edgeStroke' is None.
		:raises TypeError:   If parameter 'edgeStroke' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Stroke`.
		:raises ValueError:  If parameter 'arrowLength' is None.
		:raises TypeError:   If parameter 'arrowLength' is not of type :class:`float` or :class:`int`.
		:raises ValueError:  If parameter 'arrowLength' isn't positive.
		:raises ValueError:  If parameter 'arrowWidth' is None.
		:raises TypeError:   If parameter 'arrowWidth' is not of type :class:`float` or :class:`int`.
		:raises ValueError:  If parameter 'arrowWidth' isn't positive.
		:raises ValueError:  If parameter 'junctionSize' is None.
		:raises TypeError:   If parameter 'junctionSize' is not of type :class:`float` or :class:`int`.
		:raises ValueError:  If parameter 'junctionSize' isn't positive.
		"""
		if margin is None:
			raise ValueError("Parameter 'margin' is None.")
		elif not isinstance(margin, (float, int)):
			ex = TypeError("Parameter 'margin' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(margin)}'.")
			raise ex
		elif margin < 0:
			ex = ValueError("Parameter 'margin' is negative.")
			ex.add_note(f"Got value '{margin}'.")
			raise ex

		if vertexStroke is None:
			raise ValueError("Parameter 'vertexStroke' is None.")
		elif not isinstance(vertexStroke, Stroke):
			ex = TypeError("Parameter 'vertexStroke' is not of type 'Stroke'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(vertexStroke)}'.")
			raise ex

		if vertexFill is not None and not isinstance(vertexFill, Fill):
			ex = TypeError("Parameter 'vertexFill' is not of type 'Fill'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(vertexFill)}'.")
			raise ex

		if labelFill is None:
			raise ValueError("Parameter 'labelFill' is None.")
		elif not isinstance(labelFill, Fill):
			ex = TypeError("Parameter 'labelFill' is not of type 'Fill'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(labelFill)}'.")
			raise ex

		if edgeStroke is None:
			raise ValueError("Parameter 'edgeStroke' is None.")
		elif not isinstance(edgeStroke, Stroke):
			ex = TypeError("Parameter 'edgeStroke' is not of type 'Stroke'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(edgeStroke)}'.")
			raise ex

		for name, size in (
			("arrowLength",  arrowLength),
			("arrowWidth",   arrowWidth),
			("junctionSize", junctionSize)
		):
			if size is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(size, (float, int)):
				ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(size)}'.")
				raise ex
			elif size <= 0:
				ex = ValueError(f"Parameter '{name}' isn't positive.")
				ex.add_note(f"Got value '{size}'.")
				raise ex

		self._margin =       margin
		self._vertexStroke = vertexStroke
		self._vertexFill =   vertexFill
		self._labelFill =    labelFill
		self._edgeStroke =   edgeStroke
		self._arrowLength =  arrowLength
		self._arrowWidth =   arrowWidth
		self._junctionSize = junctionSize

	@readonly
	def Margin(self) -> float:
		"""
		Read-only property to access the distance between the layout and the canvas' border (:attr:`_margin`).

		:returns: The margin.
		"""
		return self._margin

	@readonly
	def VertexStroke(self) -> Stroke:
		"""
		Read-only property to access the outline of the boxes (:attr:`_vertexStroke`).

		:returns: The stroke.
		"""
		return self._vertexStroke

	@readonly
	def VertexFill(self) -> Nullable[Fill]:
		"""
		Read-only property to access the area of the boxes (:attr:`_vertexFill`).

		:returns: The fill, or ``None`` for transparent boxes.
		"""
		return self._vertexFill

	@readonly
	def LabelFill(self) -> Fill:
		"""
		Read-only property to access the glyphs of the labels (:attr:`_labelFill`).

		:returns: The fill.
		"""
		return self._labelFill

	@readonly
	def EdgeStroke(self) -> Stroke:
		"""
		Read-only property to access the line of the edges (:attr:`_edgeStroke`).

		:returns: The stroke.
		"""
		return self._edgeStroke

	@readonly
	def ArrowLength(self) -> float:
		"""
		Read-only property to access the length of an arrowhead (:attr:`_arrowLength`).

		:returns: The length along the edge.
		"""
		return self._arrowLength

	@readonly
	def ArrowWidth(self) -> float:
		"""
		Read-only property to access the width of an arrowhead (:attr:`_arrowWidth`).

		:returns: The width across the edge.
		"""
		return self._arrowWidth

	@readonly
	def JunctionSize(self) -> float:
		"""
		Read-only property to access the diameter of a junction's dot (:attr:`_junctionSize`).

		:returns: The diameter.
		"""
		return self._junctionSize

	def Build(self, layout: GraphLayout) -> Canvas2D[float]:
		"""
		Build a canvas from a graph layout.

		:param layout:       The layout to draw.
		:returns:            A new canvas, whose y-axis points down.
		:raises ValueError:  If parameter 'layout' is None.
		:raises TypeError:   If parameter 'layout' is not of type :class:`~pyTooling.Graph.Layout.GraphLayout`.
		:raises LayoutError: If all points of a route are the same point.
		"""
		if layout is None:
			raise ValueError("Parameter 'layout' is None.")
		elif not isinstance(layout, GraphLayout):
			ex = TypeError("Parameter 'layout' is not of type 'GraphLayout'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(layout)}'.")
			raise ex

		box = layout.BoundingBox
		canvas = Canvas2D(
			YAxisDirection.Down,
			Size2D(box._maxX - box._minX + 2 * self._margin, box._maxY - box._minY + 2 * self._margin)
		)
		xOffset = self._margin - box._minX
		yOffset = self._margin - box._minY

		for route in layout._routes.values():
			canvas.AddChild(self._DrawEdge(route, layout, xOffset, yOffset))

		for placement in layout._placements.values():
			canvas.AddChild(self._DrawVertex(placement, layout, xOffset, yOffset))

		return canvas

	def _DrawEdge(self, route: EdgeRoute, layout: GraphLayout, xOffset: float, yOffset: float) -> Group2D[float]:
		"""
		Return the group an edge's route becomes: a line, an arrowhead at its end, a dot per junction, and its label.

		The line stops at the base of the arrowhead, so a wide line doesn't stick out of the arrowhead's tip.

		:param route:        The edge's route.
		:param layout:       The layout, whose font the label is written in.
		:param xOffset:      Offset of the layout's x-coordinates on the canvas.
		:param yOffset:      Offset of the layout's y-coordinates on the canvas.
		:returns:            The group, whose value is the edge.
		:raises LayoutError: If all points of the route are the same point.
		"""
		stroke = self._EdgeStroke(route)
		points = route._points
		tip =    points[-1]
		for last in reversed(points[:-1]):
			dx =     tip._x - last._x
			dy =     tip._y - last._y
			length = hypot(dx, dy)
			if length > 0:
				break
		else:
			ex = LayoutError("Route of an edge has no length.")
			ex.add_note(f"Got route {route!r}.")
			raise ex

		arrowLength = min(self._arrowLength, length)
		ux =          dx / length
		uy =          dy / length
		baseX =       tip._x - ux * arrowLength
		baseY =       tip._y - uy * arrowLength
		halfWidth =   self._arrowWidth / 2

		linePoints = [Point2D(point._x, point._y) for point in points[:-1]]
		linePoints.append(Point2D(baseX, baseY))
		line = Polyline(linePoints, copyPoints=False, stroke=stroke)
		arrowhead = Polygon(
			(
				Point2D(tip._x, tip._y),
				Point2D(baseX - uy * halfWidth, baseY + ux * halfWidth),
				Point2D(baseX + uy * halfWidth, baseY - ux * halfWidth)
			),
			copyPoints=False,
			stroke=stroke,
			fill=Fill(stroke.Color)
		)

		shapes = [line, arrowhead]
		for junction in route._junctions:
			shapes.append(
				Circle(Point2D(junction._x, junction._y), self._junctionSize / 2, copyPoints=False, fill=Fill(stroke.Color))
			)

		if route._label is not None:
			box = route._labelBoundingBox
			shapes.append(Text(
				Point2D((box._minX + box._maxX) / 2, (box._minY + box._maxY) / 2),
				route._label,
				copyPoints=False,
				font=layout._font,
				alignment=TextAlignment.Center,
				anchor=VerticalAnchor.Middle,
				fill=self._EdgeLabelFill(route)
			))

		return Group2D(Offset2D(xOffset, yOffset), shapes, value=route._edge)

	def _DrawVertex(
		self,
		placement: VertexPlacement,
		layout:    GraphLayout,
		xOffset:   float,
		yOffset:   float
	) -> Group2D[float]:
		"""
		Return the group a vertex' placement becomes: its box and its label, centered in the box.

		:param placement: The vertex' placement.
		:param layout:    The layout, whose font the label is written in.
		:param xOffset:   Offset of the layout's x-coordinates on the canvas.
		:param yOffset:   Offset of the layout's y-coordinates on the canvas.
		:returns:         The group at the box' top left corner, whose value is the vertex.
		"""
		box =    placement._boundingBox
		width =  box._maxX - box._minX
		height = box._maxY - box._minY
		rectangle = Rectangle(
			Point2D(0, 0), Point2D(width, 0), Point2D(width, height), Point2D(0, height),
			stroke=self._VertexStroke(placement),
			fill=self._VertexFill(placement)
		)
		text = Text(
			Point2D(width / 2, height / 2),
			placement._label,
			copyPoints=False,
			font=layout._font,
			alignment=TextAlignment.Center,
			anchor=VerticalAnchor.Middle,
			fill=self._LabelFill(placement)
		)

		return Group2D(Offset2D(xOffset + box._minX, yOffset + box._minY), (rectangle, text), value=placement._vertex)

	def _VertexStroke(self, placement: VertexPlacement) -> Stroke:
		"""
		Return the outline of a vertex' box.

		A derived class overrides this method to style each box, e.g. by the vertex' key-value-pairs.

		:param placement: The vertex' placement.
		:returns:         The stroke, :attr:`VertexStroke` by default.
		"""
		return self._vertexStroke

	def _VertexFill(self, placement: VertexPlacement) -> Nullable[Fill]:
		"""
		Return the area of a vertex' box.

		A derived class overrides this method to style each box, e.g. by the vertex' key-value-pairs.

		:param placement: The vertex' placement.
		:returns:         The fill, :attr:`VertexFill` by default; ``None`` for a transparent box.
		"""
		return self._vertexFill

	def _LabelFill(self, placement: VertexPlacement) -> Fill:
		"""
		Return the glyphs of a vertex' label.

		A derived class overrides this method to style each label, e.g. by the vertex' key-value-pairs.

		:param placement: The vertex' placement.
		:returns:         The fill, :attr:`LabelFill` by default.
		"""
		return self._labelFill

	def _EdgeStroke(self, route: EdgeRoute) -> Stroke:
		"""
		Return the line of an edge; its arrowhead is filled in the line's color.

		A derived class overrides this method to style each edge, e.g. by the edge's key-value-pairs or by
		:attr:`EdgeRoute.IsReversed <pyTooling.Graph.Layout.EdgeRoute.IsReversed>`.

		:param route: The edge's route.
		:returns:     The stroke, :attr:`EdgeStroke` by default.
		"""
		return self._edgeStroke

	def _EdgeLabelFill(self, route: EdgeRoute) -> Fill:
		"""
		Return the glyphs of an edge's label.

		A derived class overrides this method to style each edge's label, e.g. by the edge's key-value-pairs.

		:param route: The edge's route.
		:returns:     The fill, :attr:`LabelFill` by default.
		"""
		return self._labelFill
