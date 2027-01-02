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
:mod:`pyTooling.Cartesian2D.Drawing`: a group per edge with its line, which carries the edge's labels, and the markers
at its ends, like its arrowhead, a rectangle per vertex with its label and its ports, a dashed rectangle per group, or a
group's vertex drawn as its frame with a separator below its label, and the layout's frame with its border ports. A
compound vertex is a rectangle below the vertices and edges of its regions, with a dashed separator between two regions.
A renderer then writes the canvas in a picture format.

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
from typing                        import ClassVar, Hashable, Iterable, Optional as Nullable, Sequence, Union
from warnings                      import warn

from pyTooling.Common              import getFullyQualifiedName
from pyTooling.Decorators          import deprecated, export, readonly
from pyTooling.MetaClasses         import ExtendedType
from pyTooling.Cartesian2D         import Point2D, Offset2D, Size2D, Vector2D, Corner
from pyTooling.Cartesian2D.Shapes  import Shape, Port, MarkerPlacement, AreaLabel, AreaLabelPlacement
from pyTooling.Cartesian2D.Groups  import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing import RGBAColor, LineStyle, Stroke, Fill, PatternFill, Marker, ArrowMarker, \
                                          LineSegment2D, Circle, Path, CorneredPolygon, Polyline, Rectangle, Text, \
                                          TextAlignment, VerticalAnchor
from pyTooling.Graph               import Vertex
from pyTooling.Graph.Layout        import LayoutError, PortSide, EdgeEnd, GraphLayout, VertexPlacement, PortPlacement, \
                                          RegionPlacement, EdgeRoute, EdgeLabelPlacement, GroupPlacement, \
                                          BorderPortPlacement


@export
class CanvasBuilder(metaclass=ExtendedType, slots=True):
	"""
	Builds a canvas from a graph layout.

	The canvas' y-axis points down, like the layout's, and the canvas is as large as the layout plus :attr:`Margin` on
	each side. The frame comes first in the canvas' children, then the groups and compound vertices, those of a region
	after the ones enclosing it, then the edges, then the boxes, so a renderer drawing in this order puts the boxes on
	top.

	* A layout's frame becomes a :class:`~pyTooling.Cartesian2D.Drawing.Rectangle` in the canvas' coordinates, whose
	  value is the laid out graph. It has a :class:`~pyTooling.Cartesian2D.Shapes.Port` per border port, pointing out of
	  its side, and an :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` per border port, whose text in the layout's font
	  is centered in the port's label box; both are named by the tuple ``(edge, EdgeEnd.Source)`` or
	  ``(edge, EdgeEnd.Destination)`` of the edge's end at the vertex left out.

	* Each group becomes a dashed :class:`~pyTooling.Cartesian2D.Drawing.Rectangle` in the canvas' coordinates, whose
	  value is the group's path. Its :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` ``"label"`` writes the group's
	  label in the layout's font, in the frame's top left corner; enclosing groups come first. A group with a vertex
	  (:attr:`GroupPlacement.Vertex <pyTooling.Graph.Layout.GroupPlacement.Vertex>`) becomes a
	  :class:`~pyTooling.Cartesian2D.Groups.Group2D` instead, whose value is the group's path, holding the vertex' shape
	  (:meth:`_DrawGroupVertex`), a rectangle styled like a group's frame with the corners of a box, whose value is the
	  vertex, with the vertex' label in the top left corner and the vertex' ports, and with a
	  :attr:`GroupPlacement.Header <pyTooling.Graph.Layout.GroupPlacement.Header>` the separator below the label
	  (:meth:`_DrawGroupVertexSeparator`), like a UML composite state's name compartment.

	* Each edge becomes a :class:`~pyTooling.Cartesian2D.Groups.Group2D` in the canvas' coordinates, whose value is the
	  edge, holding a :class:`~pyTooling.Cartesian2D.Drawing.Polyline`, or with an :attr:`EdgeCorner` a
	  :class:`~pyTooling.Cartesian2D.Drawing.Path`, whose bends are cut by the corner form, the shapes of the
	  :attr:`EdgeStartMarker` and the :attr:`EdgeEndMarker`, and a filled :class:`~pyTooling.Cartesian2D.Drawing.Circle`
	  per junction, where the edge branches off its bus. By default, an edge has no marker at its start, and a filled
	  arrowhead at its end, a :class:`~pyTooling.Cartesian2D.Drawing.Polygon`. The line starts at the source's port and
	  the arrowhead's drawn tip is at the destination's port. The line has an
	  :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` per label of the edge, whose ID is the label's index in
	  :attr:`EdgeRoute.Labels <pyTooling.Graph.Layout.EdgeRoute.Labels>`: its text in the layout's font is centered in the
	  label's box.
	* Each vertex becomes a :class:`~pyTooling.Cartesian2D.Drawing.Rectangle` in the canvas' coordinates, or with a
	  corner form from :meth:`_VertexCorner` a :class:`~pyTooling.Cartesian2D.Drawing.CorneredPolygon`, whose value is
	  the vertex. Its :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` ``"label"`` writes the vertex' label in the
	  layout's font, centered in the box. It has a :class:`~pyTooling.Cartesian2D.Shapes.Port` per port the layout placed
	  on the box, pointing out of its side: first the named ports, by their name, then the ends of edges at no named port,
	  by the tuple ``(edge, EdgeEnd.Source)`` or ``(edge, EdgeEnd.Destination)``
	  (:class:`~pyTooling.Graph.Layout.EdgeEnd`). A named port with a label has an
	  :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` ``(name, "label")``, which writes the label in the layout's font in
	  the port's label box (:meth:`_DrawPortLabel`). A box with a :attr:`VertexPlacement.Header
	  <pyTooling.Graph.Layout.VertexPlacement.Header>` writes the label centered in the header row and becomes a
	  :class:`~pyTooling.Cartesian2D.Groups.Group2D` holding the box and the separator below the header row
	  (:meth:`_DrawVertexSeparator`); the box' shape is the group's first child.

	The styles of a box, its separator, a label, a port's label, an edge, an edge's label, a group, a group's vertex, its
	separator and the frame are returned by :meth:`_VertexStroke`, :meth:`_VertexFill`, :meth:`_VertexSeparatorStroke`,
	:meth:`_LabelFill`, :meth:`_PortLabelFill`, :meth:`_EdgeStroke`, :meth:`_EdgeLabelFill`, :meth:`_GroupStroke`,
	:meth:`_GroupVertexStroke`, :meth:`_GroupVertexFill`, :meth:`_GroupVertexSeparatorStroke` and :meth:`_FrameStroke`,
	the corners of a box by :meth:`_VertexCorner`, which a derived class overrides to style each element, e.g. by a
	vertex' key-value-pairs. The markers at an edge's start and end are returned by :meth:`_EdgeStartMarker` and
	:meth:`_EdgeEndMarker`. A derived class draws a marker at a port, like a pin, by overriding :meth:`_PortMarker`, and
	at a border port, like an off-page connector, by overriding :meth:`_BorderPortMarker`.
	"""

	_PORT_DIRECTIONS: ClassVar[dict[PortSide, tuple[int, int]]] = {
		PortSide.North: (0, -1),
		PortSide.East:  (1, 0),
		PortSide.South: (0, 1),
		PortSide.West:  (-1, 0)
	}  #: Direction of a port out of each side of a box, as x and y.

	_margin:          float                 #: Distance between the layout and the canvas' border.
	_vertexStroke:    Stroke                #: Outline of the boxes.
	_vertexFill:      Nullable[Fill]        #: Area of the boxes.
	_labelFill:       Fill                  #: Glyphs of the labels.
	_edgeStroke:      Stroke                #: Line of the edges, and outline of their markers.
	_junctionSize:    float                 #: Diameter of a junction's dot.
	_groupStroke:     Stroke                #: Outline of the groups.
	_frameStroke:     Stroke                #: Outline of the layout's frame.
	_vertexCorner:    Nullable[Corner]      #: Corner form of the boxes' corners.
	_edgeCorner:      Nullable[Corner]      #: Corner form of the routes' bends.
	_edgeStartMarker: Nullable[Marker]      #: Marker at the start of the edges, or ``None``.
	_edgeEndMarker:   Nullable[Marker]      #: Marker at the end of the edges, or ``None``.

	def __init__(
		self,
		*,
		margin:          float = 10,
		vertexStroke:    Stroke = Stroke(1, RGBAColor(0, 0, 0)),
		vertexFill:      Nullable[Fill] = None,
		labelFill:       Fill = Fill(RGBAColor(0, 0, 0)),
		edgeStroke:      Stroke = Stroke(1, RGBAColor(0, 0, 0)),
		arrowLength:     Nullable[float] = None,
		arrowWidth:      Nullable[float] = None,
		junctionSize:    float = 5,
		groupStroke:     Stroke = Stroke(1, RGBAColor(0, 0, 0), LineStyle.Dashed),
		frameStroke:     Stroke = Stroke(1, RGBAColor(0, 0, 0)),
		vertexCorner:    Nullable[Corner] = None,
		edgeCorner:      Nullable[Corner] = None,
		edgeStartMarker: Nullable[Marker] = None,
		edgeEndMarker:   Nullable[Marker] = ArrowMarker()
	) -> None:
		"""
		Initializes a canvas builder with its styles.

		The parameters ``arrowLength`` and ``arrowWidth`` are deprecated: ``edgeEndMarker=ArrowMarker(length, width)`` gives
		the size of the arrowheads. They are removed in v11.0.0; using one emits a :exc:`DeprecationWarning`.

		:param margin:          Optional, distance between the layout and the canvas' border. Default: ``10``.
		:param vertexStroke:    Optional, outline of the boxes. Default: a black line of width ``1``.
		:param vertexFill:      Optional, area of the boxes. Default: ``None``, transparent.
		:param labelFill:       Optional, glyphs of the labels. Default: black.
		:param edgeStroke:      Optional, line of the edges, and outline of their markers, which are filled in its color.
		                        Default: a black line of width ``1``.
		:param arrowLength:     Optional, deprecated, length of a filled arrowhead at the end of the edges. Default:
		                        ``None``.
		:param arrowWidth:      Optional, deprecated, width of a filled arrowhead at the end of the edges. Default:
		                        ``None``.
		:param junctionSize:    Optional, diameter of the dot marking a junction of a bus. Default: ``5``.
		:param groupStroke:     Optional, outline of the groups. Default: a black dashed line of width ``1``.
		:param frameStroke:     Optional, outline of the layout's frame. Default: a black line of width ``1``.
		:param vertexCorner:    Optional, corner form of the boxes' corners, limited to half the box' shorter side. Default:
		                        ``None``, sharp corners.
		:param edgeCorner:      Optional, corner form of the routes' bends, limited to half the shorter line at a bend.
		                        Default: ``None``, straight lines.
		:param edgeStartMarker: Optional, marker at the start of the edges, or ``None`` for no marker. Default: ``None``.
		:param edgeEndMarker:   Optional, marker at the end of the edges, or ``None`` for no marker. Default: a filled
		                        arrowhead, 8 long and 6 wide.
		:raises ValueError:     If parameter 'margin' is None.
		:raises TypeError:      If parameter 'margin' is not of type :class:`float` or :class:`int`.
		:raises ValueError:     If parameter 'margin' is negative.
		:raises ValueError:     If parameter 'vertexStroke' is None.
		:raises TypeError:      If parameter 'vertexStroke' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Stroke`.
		:raises TypeError:      If parameter 'vertexFill' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Fill`.
		:raises ValueError:     If parameter 'labelFill' is None.
		:raises TypeError:      If parameter 'labelFill' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Fill`.
		:raises TypeError:      If parameter 'labelFill' is of type :class:`~pyTooling.Cartesian2D.Drawing.PatternFill`.
		:raises ValueError:     If parameter 'edgeStroke' is None.
		:raises TypeError:      If parameter 'edgeStroke' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Stroke`.
		:raises TypeError:      If parameter 'arrowLength' is not of type :class:`float` or :class:`int`.
		:raises ValueError:     If parameter 'arrowLength' isn't positive.
		:raises TypeError:      If parameter 'arrowWidth' is not of type :class:`float` or :class:`int`.
		:raises ValueError:     If parameter 'arrowWidth' isn't positive.
		:raises ValueError:     If parameter 'junctionSize' is None.
		:raises TypeError:      If parameter 'junctionSize' is not of type :class:`float` or :class:`int`.
		:raises ValueError:     If parameter 'junctionSize' isn't positive.
		:raises ValueError:     If parameter 'groupStroke' is None.
		:raises TypeError:      If parameter 'groupStroke' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Stroke`.
		:raises ValueError:     If parameter 'frameStroke' is None.
		:raises TypeError:      If parameter 'frameStroke' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Stroke`.
		:raises TypeError:      If parameter 'vertexCorner' is not of type :class:`~pyTooling.Cartesian2D.Corner`.
		:raises TypeError:      If parameter 'edgeCorner' is not of type :class:`~pyTooling.Cartesian2D.Corner`.
		:raises TypeError:      If parameter 'edgeStartMarker' is not of type
		                        :class:`~pyTooling.Cartesian2D.Drawing.Marker`.
		:raises TypeError:      If parameter 'edgeEndMarker' is not of type
		                        :class:`~pyTooling.Cartesian2D.Drawing.Marker`.
		:raises ValueError:     If parameter 'edgeEndMarker' is given together with a deprecated size parameter.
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
		elif isinstance(labelFill, PatternFill):
			ex = TypeError("Parameter 'labelFill' is a pattern.")
			ex.add_note(f"Got type '{getFullyQualifiedName(labelFill)}'.")
			ex.add_note("Use 'Fill' for a text.")
			raise ex

		if edgeStroke is None:
			raise ValueError("Parameter 'edgeStroke' is None.")
		elif not isinstance(edgeStroke, Stroke):
			ex = TypeError("Parameter 'edgeStroke' is not of type 'Stroke'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(edgeStroke)}'.")
			raise ex

		for name, size in (
			("arrowLength", arrowLength),
			("arrowWidth",  arrowWidth)
		):
			if size is not None:
				if not isinstance(size, (float, int)):
					ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(size)}'.")
					raise ex
				elif size <= 0:
					ex = ValueError(f"Parameter '{name}' isn't positive.")
					ex.add_note(f"Got value '{size}'.")
					raise ex

		if junctionSize is None:
			raise ValueError("Parameter 'junctionSize' is None.")
		elif not isinstance(junctionSize, (float, int)):
			ex = TypeError("Parameter 'junctionSize' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(junctionSize)}'.")
			raise ex
		elif junctionSize <= 0:
			ex = ValueError("Parameter 'junctionSize' isn't positive.")
			ex.add_note(f"Got value '{junctionSize}'.")
			raise ex

		for name, stroke in (
			("groupStroke", groupStroke),
			("frameStroke", frameStroke)
		):
			if stroke is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(stroke, Stroke):
				ex = TypeError(f"Parameter '{name}' is not of type 'Stroke'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(stroke)}'.")
				raise ex

		for name, corner in (
			("vertexCorner", vertexCorner),
			("edgeCorner",   edgeCorner)
		):
			if corner is not None and not isinstance(corner, Corner):
				ex = TypeError(f"Parameter '{name}' is not of type 'Corner'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(corner)}'.")
				raise ex

		for name, marker in (
			("edgeStartMarker", edgeStartMarker),
			("edgeEndMarker",   edgeEndMarker)
		):
			if marker is not None and not isinstance(marker, Marker):
				ex = TypeError(f"Parameter '{name}' is not of type 'Marker'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(marker)}'.")
				raise ex

		if arrowLength is not None or arrowWidth is not None:
			if edgeEndMarker is None or edgeEndMarker != ArrowMarker():
				ex = ValueError("Parameter 'arrowLength' or 'arrowWidth' is given together with parameter 'edgeEndMarker'.")
				ex.add_note("Give the arrowhead's size to the marker: 'edgeEndMarker=ArrowMarker(length, width)'.")
				raise ex

			warn(
				"Parameters 'arrowLength' and 'arrowWidth' of 'CanvasBuilder' are deprecated since pyTooling v10.11.0, use "
				"'edgeEndMarker=ArrowMarker(length, width)'. They're removed in pyTooling v11.",
				DeprecationWarning,
				stacklevel=2
			)
			edgeEndMarker = ArrowMarker(
				edgeEndMarker._length if arrowLength is None else arrowLength,
				edgeEndMarker._width if arrowWidth is None else arrowWidth
			)

		self._margin =          margin
		self._vertexStroke =    vertexStroke
		self._vertexFill =      vertexFill
		self._labelFill =       labelFill
		self._edgeStroke =      edgeStroke
		self._junctionSize =    junctionSize
		self._groupStroke =     groupStroke
		self._frameStroke =     frameStroke
		self._vertexCorner =    vertexCorner
		self._edgeCorner =      edgeCorner
		self._edgeStartMarker = edgeStartMarker
		self._edgeEndMarker =   edgeEndMarker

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
	@deprecated(
		"Property 'CanvasBuilder.ArrowLength' is deprecated since pyTooling v10.11.0, use 'CanvasBuilder.EdgeEndMarker'. "
		"It's removed in pyTooling v11."
	)
	def ArrowLength(self) -> Nullable[float]:
		"""
		Read-only property to return the length of the marker at the end of the edges.

		This property is deprecated; it is removed in v11.0.0. Use :attr:`EdgeEndMarker`.

		:returns: The length along the edge, or ``None``, if the edges have no marker at their end.
		"""
		return None if self._edgeEndMarker is None else self._edgeEndMarker._length

	@readonly
	@deprecated(
		"Property 'CanvasBuilder.ArrowWidth' is deprecated since pyTooling v10.11.0, use 'CanvasBuilder.EdgeEndMarker'. "
		"It's removed in pyTooling v11."
	)
	def ArrowWidth(self) -> Nullable[float]:
		"""
		Read-only property to return the width of the marker at the end of the edges.

		This property is deprecated; it is removed in v11.0.0. Use :attr:`EdgeEndMarker`.

		:returns: The width across the edge, or ``None``, if the edges have no marker at their end.
		"""
		return None if self._edgeEndMarker is None else self._edgeEndMarker._width

	@readonly
	def JunctionSize(self) -> float:
		"""
		Read-only property to access the diameter of a junction's dot (:attr:`_junctionSize`).

		:returns: The diameter.
		"""
		return self._junctionSize

	@readonly
	def GroupStroke(self) -> Stroke:
		"""
		Read-only property to access the outline of the groups (:attr:`_groupStroke`).

		:returns: The stroke.
		"""
		return self._groupStroke

	@readonly
	def FrameStroke(self) -> Stroke:
		"""
		Read-only property to access the outline of the layout's frame (:attr:`_frameStroke`).

		:returns: The stroke.
		"""
		return self._frameStroke

	@readonly
	def VertexCorner(self) -> Nullable[Corner]:
		"""
		Read-only property to access the corner form of the boxes' corners (:attr:`_vertexCorner`).

		:returns: The corner form, or ``None`` for sharp corners.
		"""
		return self._vertexCorner

	@readonly
	def EdgeCorner(self) -> Nullable[Corner]:
		"""
		Read-only property to access the corner form of the routes' bends (:attr:`_edgeCorner`).

		:returns: The corner form, or ``None`` for straight lines.
		"""
		return self._edgeCorner

	@readonly
	def EdgeStartMarker(self) -> Nullable[Marker]:
		"""
		Read-only property to access the marker at the start of the edges (:attr:`_edgeStartMarker`).

		:returns: The marker, or ``None`` for no marker.
		"""
		return self._edgeStartMarker

	@readonly
	def EdgeEndMarker(self) -> Nullable[Marker]:
		"""
		Read-only property to access the marker at the end of the edges (:attr:`_edgeEndMarker`).

		:returns: The marker, or ``None`` for no marker.
		"""
		return self._edgeEndMarker

	def Build(self, layout: GraphLayout) -> Canvas2D[float]:
		"""
		Build a canvas from a graph layout, with the layouts of its compound vertices' regions.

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

		frame: Nullable[Shape[float]] = None
		if layout._frame is not None:
			frame = self._DrawFrame(layout, xOffset, yOffset)
			canvas.AddChild(frame)

		# The layout and the layouts of the regions in it, an enclosing one first.
		layouts =    [layout]
		placements = layout._placements
		if len(layout._regions) > 0:
			placements = dict(placements)
			for inner in layouts:
				for placement in inner._placements.values():
					for region in placement.Regions:
						if region._layout is not None:
							layouts.append(region._layout)
							placements.update(region._layout._placements)

		routeEnds: list[tuple[EdgeRoute, Hashable, Hashable]]                    = []
		edgeEnds:  dict[Vertex, list[tuple[Hashable, PortSide, Point2D[float]]]] = {}
		for route in (route for inner in layouts for route in inner._routes.values()):
			edge = route._edge
			if route._sourcePort is None:
				sourceID: Hashable = (edge, EdgeEnd.Source)
				if edge._source in placements:
					edgeEnds.setdefault(edge._source, []).append((sourceID, route._sourceSide, route._points[0]))
			else:
				sourceID = route._sourcePort._name

			if route._destinationPort is None:
				destinationID: Hashable = (edge, EdgeEnd.Destination)
				if edge._destination in placements:
					edgeEnds.setdefault(edge._destination, []).append(
						(destinationID, route._destinationSide, route._points[-1])
					)
			else:
				destinationID = route._destinationPort._name

			routeEnds.append((route, sourceID, destinationID))

		# The groups and compound vertices of each layout are on top of those of the layouts enclosing it.
		vertexShapes: dict[Vertex, Shape[float]] = {}
		boxes:        list[Shape[float]]         = []
		for inner in layouts:
			for group in inner._groups.values():
				vertex = group._vertex
				if vertex is None:
					canvas.AddChild(self._DrawGroup(group, layout, xOffset, yOffset))
					continue

				placement =            placements[vertex]
				vertexShapes[vertex] = shape = self._DrawGroupVertex(
					placement, group, edgeEnds.get(vertex, ()), layout, xOffset, yOffset
				)
				shapes: list[Union[Shape[float], LineSegment2D[float]]] = [shape]
				if group._header is not None:
					shapes.append(self._DrawGroupVertexSeparator(placement, group, xOffset, yOffset))

				canvas.AddChild(Group2D(None, shapes, value=group._path))

			for vertex, placement in inner._placements.items():
				if vertex not in vertexShapes:
					vertexShapes[vertex] = shape = self._DrawVertex(
						placement, edgeEnds.get(vertex, ()), layout, xOffset, yOffset
					)
					if placement._regions is not None:
						canvas.AddChild(self._DrawCompoundVertex(placement, shape, layout, xOffset, yOffset))
					elif placement._header is None:
						boxes.append(shape)
					else:
						boxes.append(Group2D(None, [shape, self._DrawVertexSeparator(placement, xOffset, yOffset)]))

		for route, sourceID, destinationID in routeEnds:
			edge =   route._edge
			points = route._points
			canvas.AddChild(self._DrawEdge(
				route,
				self._LineEnd(vertexShapes.get(edge._source, frame)._ports[sourceID], points[0], points[1]),
				self._LineEnd(vertexShapes.get(edge._destination, frame)._ports[destinationID], points[-1], points[-2]),
				layout,
				xOffset,
				yOffset
			))

		for shape in boxes:
			canvas.AddChild(shape)

		return canvas

	@staticmethod
	def _LineEnd(port: Port[float], end: Point2D[float], neighbour: Point2D[float]) -> Point2D[float]:
		"""
		Return where the line of an edge starts or ends at a port: at the port, or at the end of its marker.

		The line ends at the marker's outer end, if it gets to the port from outside of the shape, and at its inner end, if
		it is inside, like the edge to a border port or in a region of a compound vertex.

		:param port:      The port.
		:param end:       The point of the edge's route at the port.
		:param neighbour: The point of the edge's route next to it.
		:returns:         The absolute position.
		"""
		direction = port._direction
		towards =   (neighbour._x - end._x) * direction._xOffset + (neighbour._y - end._y) * direction._yOffset
		return port._AbsoluteLineEnd(towards < 0)

	def _DrawEdge(
		self,
		route:   EdgeRoute,
		start:   Point2D[float],
		end:     Point2D[float],
		layout:  GraphLayout,
		xOffset: float,
		yOffset: float
	) -> Group2D[float]:
		"""
		Return the group an edge's route becomes: a line with the edge's labels, the shapes of the markers at its start and
		end, and a dot per junction.

		The group is in the canvas' coordinates. The line is a polyline, or with an :attr:`EdgeCorner` a path, whose bends
		are cut by the corner form (:meth:`Polyline.CutCorners <pyTooling.Cartesian2D.Shapes.Polyline.CutCorners>`); a point
		at the position of the previous one is left out. A bend at a junction stays sharp, and no corner form reaches beyond
		a junction, so the junction's dot is on the line. The markers returned by :meth:`_EdgeStartMarker` and
		:meth:`_EdgeEndMarker` point at the ports. The line stops at the base of an arrowhead, so a wide line doesn't stick
		out of the arrowhead's tip (:class:`~pyTooling.Cartesian2D.Drawing.Marker`). Where the route's first or last
		segment is horizontal or vertical, the route's point next to the port takes the port's coordinate on that axis. Each
		label of the route becomes an :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` of the line, whose ID is the label's
		index in :attr:`EdgeRoute.Labels <pyTooling.Graph.Layout.EdgeRoute.Labels>`: at :attr:`AreaLabelPlacement.Free
		<pyTooling.Cartesian2D.Shapes.AreaLabelPlacement.Free>`, its text's position is the offset of the label box' center
		from the line's start.

		:param route:        The edge's route.
		:param start:        Absolute position of the source's port, or of the end of its marker, where the line starts.
		:param end:          Absolute position of the destination's port, or of the end of its marker, where the arrowhead's
		                     drawn tip is.
		:param layout:       The layout, whose font the label is written in.
		:param xOffset:      Offset of the layout's x-coordinates on the canvas.
		:param yOffset:      Offset of the layout's y-coordinates on the canvas.
		:returns:            The group, whose value is the edge.
		:raises LayoutError: If all points of the route are the same point.
		"""
		stroke = self._EdgeStroke(route)
		points = route._points
		innerX = [point._x + xOffset for point in points[1:-1]]
		innerY = [point._y + yOffset for point in points[1:-1]]
		if len(innerX) > 0:
			if points[0]._x == points[1]._x:
				innerX[0] = start._x
			elif points[0]._y == points[1]._y:
				innerY[0] = start._y

			if points[-2]._x == points[-1]._x:
				innerX[-1] = end._x
			elif points[-2]._y == points[-1]._y:
				innerY[-1] = end._y

		routeLine = Polyline(
			(start, *(Point2D(x, y) for x, y in zip(innerX, innerY)), end),
			stroke=stroke,
			startMarker=self._EdgeStartMarker(route),
			endMarker=self._EdgeEndMarker(route)
		)
		drawn, markers = routeLine._DrawnParts()
		if drawn is not None:
			linePoints = (drawn._points[0], *routeLine._points[1:-1], drawn._points[-1])
		elif len(markers) > 0:
			linePoints = (start, start)
		else:
			ex = LayoutError("Route of an edge has no length.")
			ex.add_note(f"Got route {route!r}.")
			raise ex

		lineStart = linePoints[0]
		labels =    []
		for number, label in enumerate(route._labels):
			box = label._boundingBox
			labels.append(AreaLabel(
				number,
				Text(
					Point2D(
						(box._minX + box._maxX) / 2 + xOffset - lineStart._x,
						(box._minY + box._maxY) / 2 + yOffset - lineStart._y
					),
					label._label,
					copyPoints=False,
					font=layout._font,
					alignment=TextAlignment.Center,
					anchor=VerticalAnchor.Middle,
					fill=self._EdgeLabelFill(label)
				),
				AreaLabelPlacement.Free
			))

		bendPoints = [lineStart]
		for point in linePoints[1:]:
			if point._x != bendPoints[-1]._x or point._y != bendPoints[-1]._y:
				bendPoints.append(point)

		if self._edgeCorner is None or len(bendPoints) < 3:
			line: Shape[float] = Polyline(linePoints, stroke=stroke, labels=labels)
		else:
			junctions = [Point2D(point._x + xOffset, point._y + yOffset) for point in route._junctions]
			splitPoints, indices = self._SplitAtJunctions(bendPoints, junctions)

			corners = {None: self._edgeCorner, **dict.fromkeys(indices)}
			line =    Path(Polyline(splitPoints).CutCorners(corners).Segments, stroke=stroke, labels=labels)

		shapes = [line, *markers]
		for junction in route._junctions:
			shapes.append(Circle(
				Point2D(junction._x + xOffset, junction._y + yOffset),
				self._junctionSize / 2,
				copyPoints=False,
				fill=Fill(stroke.Color)
			))

		return Group2D(None, shapes, value=route._edge)

	@staticmethod
	def _SplitAtJunctions(
		points:    Sequence[Point2D[float]],
		junctions: Sequence[Point2D[float]]
	) -> tuple[list[Point2D[float]], list[int]]:
		"""
		Insert the junctions on a line into the line's points.

		:param points:    The points of the line, of which no two consecutive ones are at the same position.
		:param junctions: The junctions. A junction off the line is left out.
		:returns:         A 2-tuple consisting of:

		                  * The points of the line, including the junctions.
		                  * The indices of the inner points at a junction.
		"""
		tolerance =   1e-6
		start =       points[0]
		splitPoints = [start]
		indices =     []
		for end in points[1:]:
			dx =     end._x - start._x
			dy =     end._y - start._y
			length = hypot(dx, dy)

			between =    {}
			atJunction = False
			for junction in junctions:
				x =        junction._x - start._x
				y =        junction._y - start._y
				position = (x * dx + y * dy) / length
				if abs(x * dy - y * dx) > tolerance * length:
					continue
				elif abs(position - length) <= tolerance:
					atJunction = True
				elif tolerance < position < length:
					between[position] = junction

			for position in sorted(between):
				indices.append(len(splitPoints))
				splitPoints.append(between[position])

			if atJunction:
				indices.append(len(splitPoints))

			splitPoints.append(end)
			start = end

		# the last point is no corner
		if len(indices) > 0 and indices[-1] == len(splitPoints) - 1:
			del indices[-1]

		return splitPoints, indices

	def _DrawVertex(
		self,
		placement: VertexPlacement,
		edgeEnds:  Iterable[tuple[Hashable, PortSide, Point2D[float]]],
		layout:    GraphLayout,
		xOffset:   float,
		yOffset:   float
	) -> Shape[float]:
		"""
		Return the shape a vertex' placement becomes: its box with its label, centered in the box, and its ports with their
		labels.

		The box' corners are the layout's corners moved by the offsets. With a corner form from :meth:`_VertexCorner`, the
		box is a cornered polygon with that form at each corner. With a :attr:`VertexPlacement.Header
		<pyTooling.Graph.Layout.VertexPlacement.Header>`, the label is centered in the header row instead, at
		:attr:`AreaLabelPlacement.Free <pyTooling.Cartesian2D.Shapes.AreaLabelPlacement.Free>`: its position is the
		offset of the header's center from the box' top left corner. In the header row of a compound vertex, the label
		starts at the left, half the font's size from the box' border.

		:param placement: The vertex' placement.
		:param edgeEnds:  The ends of edges at the vertex, but at no named port: ID, side and position of each port.
		:param layout:    The layout, whose font the label is written in.
		:param xOffset:   Offset of the layout's x-coordinates on the canvas.
		:param yOffset:   Offset of the layout's y-coordinates on the canvas.
		:returns:         The rectangle or cornered polygon in the canvas' coordinates, whose value is the vertex.
		"""
		box =    placement._boundingBox
		left =   box._minX + xOffset
		top =    box._minY + yOffset
		right =  box._maxX + xOffset
		bottom = box._maxY + yOffset
		if placement._header is None:
			text =   Text(
				Point2D(0, 0),
				placement._label,
				copyPoints=False,
				font=layout._font,
				fill=self._LabelFill(placement)
			)
			labels = [AreaLabel("label", text, AreaLabelPlacement.Center)]
		else:
			text =   Text(
				Point2D(
					(right - left) / 2 if placement._regions is None else layout._font._size / 2, placement._header / 2
				),
				placement._label,
				copyPoints=False,
				font=layout._font,
				alignment=TextAlignment.Center if placement._regions is None else TextAlignment.Left,
				anchor=VerticalAnchor.Middle,
				fill=self._LabelFill(placement)
			)
			labels = [AreaLabel("label", text, AreaLabelPlacement.Free)]

		ports = []
		if placement._ports is not None:
			for port in placement._ports.values():
				ports.append(self._DrawPort(placement, port._name, port._side, port._position, xOffset, yOffset))
				if port._label is not None:
					labels.append(self._DrawPortLabel(placement, port, layout))

		for portID, side, position in edgeEnds:
			ports.append(self._DrawPort(placement, portID, side, position, xOffset, yOffset))

		if (corner := self._VertexCorner(placement)) is not None:
			return CorneredPolygon(
				(Point2D(left, top), Point2D(right, top), Point2D(right, bottom), Point2D(left, bottom)),
				{None: corner},
				stroke=self._VertexStroke(placement),
				fill=self._VertexFill(placement),
				labels=labels,
				ports=ports,
				value=placement._vertex
			)

		return Rectangle(
			Point2D(left, top), Point2D(right, top), Point2D(right, bottom), Point2D(left, bottom),
			stroke=self._VertexStroke(placement),
			fill=self._VertexFill(placement),
			labels=labels,
			ports=ports,
			value=placement._vertex
		)

	def _DrawVertexSeparator(self, placement: VertexPlacement, xOffset: float, yOffset: float) -> LineSegment2D[float]:
		"""
		Return the separator of a vertex' box with a header row: a line across the box, which closes the header row.

		The line runs from the box' left to its right side, :attr:`VertexPlacement.Header
		<pyTooling.Graph.Layout.VertexPlacement.Header>` below the box' top, moved by the offsets, with the stroke of
		:meth:`_VertexSeparatorStroke`.

		:param placement: The vertex' placement, which has a header row.
		:param xOffset:   Offset of the layout's x-coordinates on the canvas.
		:param yOffset:   Offset of the layout's y-coordinates on the canvas.
		:returns:         The line segment in the canvas' coordinates.
		"""
		box = placement._boundingBox
		y =   box._minY + placement._header + yOffset
		return LineSegment2D(
			Point2D(box._minX + xOffset, y),
			Point2D(box._maxX + xOffset, y),
			copyPoints=False,
			stroke=self._VertexSeparatorStroke(placement)
		)

	def _DrawCompoundVertex(
		self,
		placement: VertexPlacement,
		shape:     Shape[float],
		layout:    GraphLayout,
		xOffset:   float,
		yOffset:   float
	) -> Group2D[float]:
		"""
		Return the group a compound vertex becomes: its box, the separator below its header row, and a separator between
		two regions.

		The separator of a region runs along the region's border to the next region, moved by the offsets, with the stroke
		of :meth:`_RegionSeparatorStroke`. The vertices and edges in the regions aren't part of the group.

		:param placement: The placement of the compound vertex.
		:param shape:     The vertex' box.
		:param layout:    The layout, whose direction decides, how the regions follow each other.
		:param xOffset:   Offset of the layout's x-coordinates on the canvas.
		:param yOffset:   Offset of the layout's y-coordinates on the canvas.
		:returns:         The group in the canvas' coordinates.
		"""
		shapes: list[Union[Shape[float], LineSegment2D[float]]] = [shape]
		if placement._header is not None:
			shapes.append(self._DrawVertexSeparator(placement, xOffset, yOffset))

		for region in placement._regions[:-1]:
			box = region._boundingBox
			if layout._direction.IsHorizontal:
				start = Point2D(box._minX + xOffset, box._maxY + yOffset)
			else:
				start = Point2D(box._maxX + xOffset, box._minY + yOffset)

			shapes.append(LineSegment2D(
				start,
				Point2D(box._maxX + xOffset, box._maxY + yOffset),
				copyPoints=False,
				stroke=self._RegionSeparatorStroke(region)
			))

		return Group2D(None, shapes)

	def _DrawGroupVertex(
		self,
		placement: VertexPlacement,
		group:     GroupPlacement,
		edgeEnds:  Iterable[tuple[Hashable, PortSide, Point2D[float]]],
		layout:    GraphLayout,
		xOffset:   float,
		yOffset:   float
	) -> Shape[float]:
		"""
		Return the shape a group's vertex becomes: the group's frame with the vertex' label in its top left corner, and the
		vertex' ports with their labels.

		The frame is drawn like a group's frame (:meth:`_GroupVertexStroke`, :meth:`_GroupVertexFill`: dashed, without
		fill by default), with the corners of a vertex' box: with a corner form from :meth:`_VertexCorner`, it is a
		:class:`~pyTooling.Cartesian2D.Drawing.CorneredPolygon`, like a UML composite state's rounded rectangle. Its corners
		are the layout's corners moved by the offsets; the label keeps half the font's size from the frame.

		:param placement: The vertex' placement, whose box is the group's box.
		:param group:     The group's placement.
		:param edgeEnds:  The ends of edges at the vertex, but at no named port: ID, side and position of each port.
		:param layout:    The layout, whose font the label is written in.
		:param xOffset:   Offset of the layout's x-coordinates on the canvas.
		:param yOffset:   Offset of the layout's y-coordinates on the canvas.
		:returns:         The rectangle or cornered polygon in the canvas' coordinates, whose value is the vertex.
		"""
		box =    group._boundingBox
		left =   box._minX + xOffset
		top =    box._minY + yOffset
		right =  box._maxX + xOffset
		bottom = box._maxY + yOffset
		text =   Text(
			Point2D(0, 0),
			placement._label,
			copyPoints=False,
			font=layout._font,
			fill=self._LabelFill(placement)
		)

		labels = [AreaLabel("label", text, AreaLabelPlacement.TopLeft, margin=layout._font._size / 2)]
		ports =  []
		if placement._ports is not None:
			for port in placement._ports.values():
				ports.append(self._DrawPort(placement, port._name, port._side, port._position, xOffset, yOffset))
				if port._label is not None:
					labels.append(self._DrawPortLabel(placement, port, layout))

		for portID, side, position in edgeEnds:
			ports.append(self._DrawPort(placement, portID, side, position, xOffset, yOffset))

		if (corner := self._VertexCorner(placement)) is not None:
			return CorneredPolygon(
				(Point2D(left, top), Point2D(right, top), Point2D(right, bottom), Point2D(left, bottom)),
				{None: corner},
				stroke=self._GroupVertexStroke(group, placement),
				fill=self._GroupVertexFill(group, placement),
				labels=labels,
				ports=ports,
				value=placement._vertex
			)

		return Rectangle(
			Point2D(left, top), Point2D(right, top), Point2D(right, bottom), Point2D(left, bottom),
			stroke=self._GroupVertexStroke(group, placement),
			fill=self._GroupVertexFill(group, placement),
			labels=labels,
			ports=ports,
			value=placement._vertex
		)

	def _DrawGroupVertexSeparator(
		self,
		placement: VertexPlacement,
		group:     GroupPlacement,
		xOffset:   float,
		yOffset:   float
	) -> LineSegment2D[float]:
		"""
		Return the separator of a group's vertex: a line across the frame, which closes the header with the vertex' label.

		The line runs from the frame's left to its right side, :attr:`GroupPlacement.Header
		<pyTooling.Graph.Layout.GroupPlacement.Header>` below the frame's top, moved by the offsets, with the stroke of
		:meth:`_GroupVertexSeparatorStroke`. An edge between the group's vertex and a member of the group, which ends at the
		frame's top side from the inside, ends at it.

		:param placement: The vertex' placement, whose box is the group's box.
		:param group:     The group's placement, which has a header.
		:param xOffset:   Offset of the layout's x-coordinates on the canvas.
		:param yOffset:   Offset of the layout's y-coordinates on the canvas.
		:returns:         The line segment in the canvas' coordinates.
		"""
		box = group._boundingBox
		y =   box._minY + group._header + yOffset
		return LineSegment2D(
			Point2D(box._minX + xOffset, y),
			Point2D(box._maxX + xOffset, y),
			copyPoints=False,
			stroke=self._GroupVertexSeparatorStroke(group, placement)
		)

	def _DrawPort(
		self,
		placement: VertexPlacement,
		portID:    Hashable,
		side:      PortSide,
		position:  Point2D[float],
		xOffset:   float,
		yOffset:   float
	) -> Port[float]:
		"""
		Return the port of a vertex' shape at a position on the box' border, pointing out of the box' side.

		The port's offset is the difference between its position and the box' top left corner, both moved by the offsets.

		:param placement: The vertex' placement.
		:param portID:    ID of the port.
		:param side:      The side of the box, the port is on.
		:param position:  Position of the port in the layout's coordinates.
		:param xOffset:   Offset of the layout's x-coordinates on the canvas.
		:param yOffset:   Offset of the layout's y-coordinates on the canvas.
		:returns:         The port, relative to the box' top left corner (the rectangle's reference point), with the
		                  marker of :meth:`_PortMarker`.
		"""
		box =       placement._boundingBox
		offset =    Offset2D(
			(position._x + xOffset) - (box._minX + xOffset), (position._y + yOffset) - (box._minY + yOffset)
		)
		direction = Vector2D(*self._PORT_DIRECTIONS[side])
		marker =    self._PortMarker(placement, portID, side)
		if not isinstance(marker, Marker):
			return Port(portID, offset, direction=direction, marker=marker)

		return Port(
			portID,
			offset,
			direction=direction,
			marker=marker,
			markerPlacement=self._PortMarkerPlacement(placement, portID, side),
			markerPointsInwards=self._PortMarkerPointsInwards(placement, portID, side)
		)

	def _DrawPortLabel(self, placement: VertexPlacement, port: PortPlacement, layout: GraphLayout) -> AreaLabel[float]:
		"""
		Return the label of a named port: its text in the port's label box, written in the layout's font.

		At :attr:`AreaLabelPlacement.Free <pyTooling.Cartesian2D.Shapes.AreaLabelPlacement.Free>`, the text's position is
		an offset from the box' top left corner (the shape's reference point): on the west side, the text starts at the
		label box' left side, on the east side, it ends at the label box' right side, and on the north and south side, it
		is centered in the label box; it is centered on the label box' middle line.

		:param placement: The vertex' placement.
		:param port:      The named port, which has a label.
		:param layout:    The layout, whose font the label is written in.
		:returns:         The area label with the ID ``(name, "label")`` and the fill of :meth:`_PortLabelFill`.
		"""
		box =      placement._boundingBox
		labelBox = port._labelBoundingBox
		y =        (labelBox._minY + labelBox._maxY) / 2 - box._minY
		if port._side is PortSide.West:
			x =         labelBox._minX - box._minX
			alignment = TextAlignment.Left
		elif port._side is PortSide.East:
			x =         labelBox._maxX - box._minX
			alignment = TextAlignment.Right
		else:
			x =         (labelBox._minX + labelBox._maxX) / 2 - box._minX
			alignment = TextAlignment.Center

		return AreaLabel(
			(port._name, "label"),
			Text(
				Point2D(x, y),
				port._label,
				copyPoints=False,
				font=layout._font,
				alignment=alignment,
				anchor=VerticalAnchor.Middle,
				fill=self._PortLabelFill(port)
			),
			AreaLabelPlacement.Free
		)

	def _DrawGroup(self, group: GroupPlacement, layout: GraphLayout, xOffset: float, yOffset: float) -> Shape[float]:
		"""
		Return the shape a group's placement becomes: its frame with its label in the frame's top left corner.

		The frame's corners are the layout's corners moved by the offsets; the label keeps half the font's size from the
		frame.

		:param group:   The group's placement.
		:param layout:  The layout, whose font the label is written in.
		:param xOffset: Offset of the layout's x-coordinates on the canvas.
		:param yOffset: Offset of the layout's y-coordinates on the canvas.
		:returns:       The rectangle in the canvas' coordinates, whose value is the group's path.
		"""
		box =    group._boundingBox
		left =   box._minX + xOffset
		top =    box._minY + yOffset
		right =  box._maxX + xOffset
		bottom = box._maxY + yOffset
		text =   Text(
			Point2D(0, 0),
			group.Label,
			copyPoints=False,
			font=layout._font,
			fill=self._labelFill
		)

		return Rectangle(
			Point2D(left, top), Point2D(right, top), Point2D(right, bottom), Point2D(left, bottom),
			stroke=self._GroupStroke(group),
			labels=[AreaLabel("label", text, AreaLabelPlacement.TopLeft, margin=layout._font._size / 2)],
			value=group._path
		)

	def _DrawFrame(self, layout: GraphLayout, xOffset: float, yOffset: float) -> Shape[float]:
		"""
		Return the shape a layout's frame becomes: its rectangle with a port and a label per border port.

		The frame's corners are the layout's corners moved by the offsets. A port points out of its side of the frame; at
		:attr:`AreaLabelPlacement.Free <pyTooling.Cartesian2D.Shapes.AreaLabelPlacement.Free>`, a label's text position is
		the offset of the label box' center from the frame's top left corner.

		:param layout:  The layout, whose frame is drawn, and whose font the labels are written in.
		:param xOffset: Offset of the layout's x-coordinates on the canvas.
		:param yOffset: Offset of the layout's y-coordinates on the canvas.
		:returns:       The rectangle in the canvas' coordinates, whose value is the laid out graph.
		"""
		box =    layout._frame
		left =   box._minX + xOffset
		top =    box._minY + yOffset
		right =  box._maxX + xOffset
		bottom = box._maxY + yOffset
		labels = []
		ports =  []
		for borderPort in layout._borderPorts.values():
			portID =   (borderPort._edge, borderPort._end)
			labelBox = borderPort._labelBoundingBox
			labels.append(AreaLabel(
				portID,
				Text(
					Point2D(
						(labelBox._minX + labelBox._maxX) / 2 + xOffset - left,
						(labelBox._minY + labelBox._maxY) / 2 + yOffset - top
					),
					borderPort._label,
					copyPoints=False,
					font=layout._font,
					alignment=TextAlignment.Center,
					anchor=VerticalAnchor.Middle,
					fill=self._labelFill
				),
				AreaLabelPlacement.Free
			))

			offset =    Offset2D(borderPort._position._x + xOffset - left, borderPort._position._y + yOffset - top)
			direction = Vector2D(*self._PORT_DIRECTIONS[borderPort._side])
			marker =    self._BorderPortMarker(borderPort)
			if not isinstance(marker, Marker):
				ports.append(Port(portID, offset, direction=direction, marker=marker))
			else:
				ports.append(Port(
					portID,
					offset,
					direction=direction,
					marker=marker,
					markerPlacement=self._BorderPortMarkerPlacement(borderPort),
					markerPointsInwards=self._BorderPortMarkerPointsInwards(borderPort)
				))

		return Rectangle(
			Point2D(left, top), Point2D(right, top), Point2D(right, bottom), Point2D(left, bottom),
			stroke=self._FrameStroke(layout),
			labels=labels,
			ports=ports,
			value=layout._graph
		)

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

	def _VertexCorner(self, placement: VertexPlacement) -> Nullable[Corner]:
		"""
		Return the corner form of a vertex' box.

		A derived class overrides this method to shape each box, e.g. rounded states beside sharp pseudo-states.

		:param placement: The vertex' placement.
		:returns:         The corner form, :attr:`VertexCorner` by default; ``None`` for sharp corners.
		"""
		return self._vertexCorner

	def _VertexSeparatorStroke(self, placement: VertexPlacement) -> Stroke:
		"""
		Return the line of the separator below the header row of a vertex' box.

		A derived class overrides this method, e.g. to return a thinner line than the box' outline.

		:param placement: The vertex' placement, which has a header row.
		:returns:         The stroke of the box' outline (:meth:`_VertexStroke`) by default.
		"""
		return self._VertexStroke(placement)

	def _RegionSeparatorStroke(self, region: RegionPlacement) -> Stroke:
		"""
		Return the line of the separator between a region of a compound vertex and the next region.

		A derived class overrides this method, e.g. to return a solid line.

		:param region: The region before the separator, whose :attr:`~pyTooling.Graph.Layout.RegionPlacement.Parent` is the
		               placement of the compound vertex.
		:returns:      A dashed line in the width and color of the box' outline (:meth:`_VertexStroke`) by default.
		"""
		stroke = self._VertexStroke(region._parent)
		return Stroke(stroke._width, stroke._color, LineStyle.Dashed)

	def _LabelFill(self, placement: VertexPlacement) -> Fill:
		"""
		Return the glyphs of a vertex' label.

		A derived class overrides this method to style each label, e.g. by the vertex' key-value-pairs.

		:param placement: The vertex' placement.
		:returns:         The fill, :attr:`LabelFill` by default.
		"""
		return self._labelFill

	def _PortLabelFill(self, port: PortPlacement) -> Fill:
		"""
		Return the glyphs of a named port's label.

		A derived class overrides this method to style each port's label, e.g. by the key-value-pairs of the vertex, whose
		placement is the port's :attr:`~pyTooling.Graph.Layout.PortPlacement.Parent`.

		:param port: The named port.
		:returns:    The fill, :attr:`LabelFill` by default.
		"""
		return self._labelFill

	def _PortMarker(
		self,
		placement: VertexPlacement,
		portID:    Hashable,
		side:      PortSide
	) -> Nullable[Union[Shape[float], Group2D[float], Marker]]:
		"""
		Return the marker drawn at a port of a vertex' box.

		A derived class overrides this method to draw pins, e.g. a :class:`~pyTooling.Cartesian2D.Drawing.RectangleMarker`
		at each named port. All ports can share a :class:`~pyTooling.Cartesian2D.Drawing.Marker`, which is placed by
		:meth:`_PortMarkerPlacement` and :meth:`_PortMarkerPointsInwards`. A shape or group belongs to one port, so each
		call returns a new one; its coordinates are relative to the port's position.

		:param placement: The vertex' placement.
		:param portID:    ID of the port: a named port's name, or the tuple of an edge and its end.
		:param side:      The side of the box, the port is on.
		:returns:         The marker, ``None`` by default for no marker.
		"""
		return None

	def _PortMarkerPlacement(self, placement: VertexPlacement, portID: Hashable, side: PortSide) -> MarkerPlacement:
		"""
		Return where the marker of a port of a vertex' box is drawn, if it is a
		:class:`~pyTooling.Cartesian2D.Drawing.Marker`.

		:param placement: The vertex' placement.
		:param portID:    ID of the port: a named port's name, or the tuple of an edge and its end.
		:param side:      The side of the box, the port is on.
		:returns:         The placement, ``MarkerPlacement.Centered`` by default.
		"""
		return MarkerPlacement.Centered

	def _PortMarkerPointsInwards(self, placement: VertexPlacement, portID: Hashable, side: PortSide) -> bool:
		"""
		Return whether the marker of a port of a vertex' box points into the box, if it is a
		:class:`~pyTooling.Cartesian2D.Drawing.Marker`.

		:param placement: The vertex' placement.
		:param portID:    ID of the port: a named port's name, or the tuple of an edge and its end.
		:param side:      The side of the box, the port is on.
		:returns:         ``False`` by default: the marker points out of the box.
		"""
		return False

	def _EdgeStroke(self, route: EdgeRoute) -> Stroke:
		"""
		Return the line of an edge; its markers are drawn in the line's width and color.

		A derived class overrides this method to style each edge, e.g. by the edge's key-value-pairs or by
		:attr:`EdgeRoute.IsReversed <pyTooling.Graph.Layout.EdgeRoute.IsReversed>`.

		:param route: The edge's route.
		:returns:     The stroke, :attr:`EdgeStroke` by default.
		"""
		return self._edgeStroke

	def _EdgeStartMarker(self, route: EdgeRoute) -> Nullable[Marker]:
		"""
		Return the marker at the start of an edge, at its source.

		A derived class overrides this method to choose the marker of each edge, e.g. a diamond for a UML composition.

		:param route: The edge's route.
		:returns:     The marker, :attr:`EdgeStartMarker` by default; ``None`` for no marker.
		"""
		return self._edgeStartMarker

	def _EdgeEndMarker(self, route: EdgeRoute) -> Nullable[Marker]:
		"""
		Return the marker at the end of an edge, at its destination.

		A derived class overrides this method to choose the marker of each edge, e.g. a hollow arrowhead for a UML
		generalization.

		:param route: The edge's route.
		:returns:     The marker, :attr:`EdgeEndMarker` by default; ``None`` for no marker.
		"""
		return self._edgeEndMarker

	def _EdgeLabelFill(self, label: EdgeLabelPlacement) -> Fill:
		"""
		Return the glyphs of an edge's label.

		A derived class overrides this method to style each edge's label, e.g. by the key-value-pairs of the edge, whose
		route is the label's :attr:`~pyTooling.Graph.Layout.EdgeLabelPlacement.Parent`.

		:param label: The edge's label.
		:returns:     The fill, :attr:`LabelFill` by default.
		"""
		return self._labelFill

	def _GroupStroke(self, group: GroupPlacement) -> Stroke:
		"""
		Return the outline of a group's frame.

		A derived class overrides this method to style each group, e.g. by its depth.

		:param group: The group's placement.
		:returns:     The stroke, :attr:`GroupStroke` by default.
		"""
		return self._groupStroke

	def _GroupVertexStroke(self, group: GroupPlacement, placement: VertexPlacement) -> Stroke:
		"""
		Return the outline of a group's vertex, drawn as the group's frame.

		A derived class overrides this method, e.g. to return :meth:`_VertexStroke` for a UML composite state's solid
		outline.

		:param group:     The group's placement.
		:param placement: The placement of the group's vertex.
		:returns:         The stroke of the group's frame (:meth:`_GroupStroke`) by default.
		"""
		return self._GroupStroke(group)

	def _GroupVertexFill(self, group: GroupPlacement, placement: VertexPlacement) -> Nullable[Fill]:
		"""
		Return the fill of a group's vertex, drawn as the group's frame.

		A derived class overrides this method, e.g. to return :meth:`_VertexFill` for a filled composite state.

		:param group:     The group's placement.
		:param placement: The placement of the group's vertex.
		:returns:         ``None`` by default, no fill, as a group's frame.
		"""
		return None

	def _GroupVertexSeparatorStroke(self, group: GroupPlacement, placement: VertexPlacement) -> Stroke:
		"""
		Return the line of the separator below the header of a group's vertex.

		A derived class overrides this method, e.g. to return a solid line below a dashed frame.

		:param group:     The group's placement.
		:param placement: The placement of the group's vertex.
		:returns:         The stroke of the group vertex' frame (:meth:`_GroupVertexStroke`) by default.
		"""
		return self._GroupVertexStroke(group, placement)

	def _FrameStroke(self, layout: GraphLayout) -> Stroke:
		"""
		Return the outline of a layout's frame.

		A derived class overrides this method to style the frame, e.g. by the laid out graph.

		:param layout: The layout.
		:returns:      The stroke, :attr:`FrameStroke` by default.
		"""
		return self._frameStroke

	def _BorderPortMarker(
		self,
		borderPort: BorderPortPlacement
	) -> Nullable[Union[Shape[float], Group2D[float], Marker]]:
		"""
		Return the marker drawn at a border port of the layout's frame.

		A derived class overrides this method to draw an off-page connector, e.g. an arrow at each border port. All ports
		can share a :class:`~pyTooling.Cartesian2D.Drawing.Marker`, which is placed by :meth:`_BorderPortMarkerPlacement`
		and :meth:`_BorderPortMarkerPointsInwards`. A shape or group belongs to one port, so each call returns a new one;
		its coordinates are relative to the port's position.

		:param borderPort: The border port.
		:returns:          The marker, ``None`` by default for no marker.
		"""
		return None

	def _BorderPortMarkerPlacement(self, borderPort: BorderPortPlacement) -> MarkerPlacement:
		"""
		Return where the marker of a border port is drawn, if it is a :class:`~pyTooling.Cartesian2D.Drawing.Marker`.

		:param borderPort: The border port.
		:returns:          The placement, ``MarkerPlacement.Centered`` by default.
		"""
		return MarkerPlacement.Centered

	def _BorderPortMarkerPointsInwards(self, borderPort: BorderPortPlacement) -> bool:
		"""
		Return whether the marker of a border port points into the frame, if it is a
		:class:`~pyTooling.Cartesian2D.Drawing.Marker`.

		:param borderPort: The border port.
		:returns:          ``False`` by default: the marker points out of the frame.
		"""
		return False
