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
Compound vertices of a layered graph layout: vertices, whose box holds the layouts of subgraphs.

A compound vertex is a vertex like any other, e.g. a composite state with its regions or a hierarchical block with its
architecture: edges end at it, and it has named ports. A function names its subgraphs, the *regions*. The layout runs
bottom-up, like the :term:`Eclipse Layout Kernel` with its option ``org.eclipse.elk.hierarchyHandling`` set to
``SEPARATE_CHILDREN`` [#ELKSeparate]_:

1. The subgraphs are collected from the outermost graph inwards. Each of them is a *level* like the outermost graph.
2. Each region is laid out on its own, the innermost ones first.
3. The box of a compound vertex is as large as its regions, plus a header row for its label.
4. The placements and routes of all regions are moved into the boxes of their compound vertices.

The regions of a compound vertex follow each other along its ranks, so the first and the last rank of each region face
the border of the box.

Each level has its own groups: the group function is called for the vertices of every level, and a compound vertex is a
member of a group like any other vertex.

.. seealso::

   :mod:`pyTooling.Graph.Layout.Layered`
      |rarr| The layered layout.
   :mod:`pyTooling.Graph.Layout.Grouping`
      |rarr| Groups: frames around vertices of one graph.

.. rubric:: References

.. [#ELKSeparate] Eclipse Layout Kernel: option *Hierarchy Handling* (``org.eclipse.elk.hierarchyHandling``),
   `eclipse.dev/elk <https://eclipse.dev/elk/reference/options/org-eclipse-elk-hierarchyHandling.html>`__.
"""
from __future__              import annotations

from typing                  import TYPE_CHECKING, Hashable, Optional as Nullable, Sequence

from pyTooling.Common        import getFullyQualifiedName
from pyTooling.Decorators    import export
from pyTooling.MetaClasses   import ExtendedType
from pyTooling.Graph         import BaseGraph, Graph, Subgraph, Vertex, Edge, Link, NotInSameGraph
from pyTooling.Cartesian2D   import Point2D, BoundingBox2D
from pyTooling.Graph.Layout  import LayoutError, PortSide, Port

if TYPE_CHECKING:
	from pyTooling.Graph.Layout.Layered import _Route


_PlacedPort = tuple[PortSide, Point2D[float]]
"""
A named port, as the layout computes it: a 2-tuple consisting of:

* The side of the box.
* The position.
"""

_PlacedBorderPort = tuple[PortSide, Point2D[float], BoundingBox2D[float]]
"""
A border port, as the layout computes it: a 3-tuple consisting of:

* The side of the frame.
* The position.
* The box of its label.
"""


@export
class Level(metaclass=ExtendedType, slots=True):
	"""
	A graph laid out on its own: the outermost graph, or the subgraph of a compound vertex' region.

	A level is filled in two steps: its vertices and regions are collected first, then its layout is computed in
	coordinates starting at ``(0, 0)`` and moved into the box of its compound vertex.
	"""

	_graph:         BaseGraph                             #: The graph or subgraph.
	_vertices:      list[Vertex]                          #: The vertices to lay out, in the graph's order.
	_owner:         Nullable[Vertex]                      #: The compound vertex holding the region, or ``None``.
	_regions:       dict[Vertex, list[Level]]             #: The regions of each compound vertex.
	_omittedLinks:  list[Link]                            #: Links, which aren't routed; only at the outermost level.
	_edges:         list[Edge]                            #: The edges between the vertices.
	_omittedEdges:  list[Edge]                            #: The edges to vertices left out.
	_borderEdges:   list[Edge]                            #: The edges, which end at a border port.
	_leftOut:       list[Vertex]                          #: The vertex left out of each edge in :attr:`_borderEdges`.
	_labels:        dict[Vertex, str]                     #: The label of each vertex, also of those left out.
	_headers:       list[float]                           #: The height of each vertex' header row, or ``0.0``.
	_namedPorts:    list[Nullable[dict[Hashable, Port]]]  #: The named ports of each vertex.
	_boxes:         list[BoundingBox2D[float]]            #: The box of each vertex.
	_ranks:         list[int]                             #: The rank of each vertex.
	_orders:        list[int]                             #: The order of each vertex.
	_ports:         list[dict[Hashable, _PlacedPort]]     #: Each vertex' placed ports.
	_routes:        dict[Edge, _Route]                    #: The route of each edge.
	_groups:        dict[str, BoundingBox2D[float]]       #: The box of each group.
	_groupVertices: dict[str, tuple[Vertex, float]]       #: Vertex and header per group.
	_borderPorts:   dict[Edge, _PlacedBorderPort]         #: The border port of each edge.
	_frame:         Nullable[BoundingBox2D[float]]        #: The frame of border ports.
	_box:           Nullable[BoundingBox2D[float]]        #: The region's box, relative to its compound vertex' box.
	_content:       Nullable[Point2D[float]]              #: Where the layout starts in its compound vertex' box.

	def __init__(self, graph: BaseGraph, vertices: list[Vertex], owner: Nullable[Vertex] = None) -> None:
		"""
		Initializes a level without a layout.

		:param graph:    The graph or subgraph.
		:param vertices: The vertices to lay out, in the graph's order.
		:param owner:    Optional, the compound vertex holding the region. Default: ``None``, the outermost level.
		"""
		self._graph =         graph
		self._vertices =      vertices
		self._owner =         owner
		self._regions =       {}
		self._omittedLinks =  []
		self._edges =         []
		self._omittedEdges =  []
		self._borderEdges =   []
		self._leftOut =       []
		self._labels =        {}
		self._headers =       []
		self._namedPorts =    []
		self._boxes =         []
		self._ranks =         []
		self._orders =        []
		self._ports =         []
		self._routes =        {}
		self._groups =        {}
		self._groupVertices = {}
		self._borderPorts =   {}
		self._frame =         None
		self._box =           None
		self._content =       None

	def Extent(self) -> tuple[float, float]:
		"""
		Return the size of the level's layout: up to its rightmost and lowest box, group, route or edge label.

		:returns: A 2-tuple consisting of:

		          * The width.
		          * The height.
		"""
		boxes =  [*self._boxes, *self._groups.values()]
		boxes += [route[7][1] for route in self._routes.values() if route[7] is not None]
		points = [point for route in self._routes.values() for point in route[0]]
		return (
			max([box._maxX for box in boxes] + [point._x for point in points], default=0.0),
			max([box._maxY for box in boxes] + [point._y for point in points], default=0.0)
		)

	def Move(self, dx: float, dy: float) -> None:
		"""
		Move the level's layout by an offset.

		:param dx: Offset along x.
		:param dy: Offset along y.
		"""
		def point(position: Point2D[float]) -> Point2D[float]:
			"""
			Nested function returning a moved point.

			:param position: The point.
			:returns:        A new point.
			"""
			return Point2D(position._x + dx, position._y + dy)

		def box(boundingBox: BoundingBox2D[float]) -> BoundingBox2D[float]:
			"""
			Nested function returning a moved box.

			:param boundingBox: The box.
			:returns:           A new box.
			"""
			return BoundingBox2D(
				boundingBox._minX + dx, boundingBox._minY + dy, boundingBox._maxX + dx, boundingBox._maxY + dy
			)

		self._boxes =  [box(boundingBox) for boundingBox in self._boxes]
		self._groups = {path: box(boundingBox) for path, boundingBox in self._groups.items()}
		self._ports =  [
			{name: (side, point(position)) for name, (side, position) in ports.items()} for ports in self._ports
		]
		for edge, route in self._routes.items():
			points, isReversed, sourceSide, destinationSide, sourceName, destinationName, junctions, label = route
			self._routes[edge] = (
				[point(position) for position in points],
				isReversed,
				sourceSide,
				destinationSide,
				sourceName,
				destinationName,
				[point(position) for position in junctions],
				None if label is None else (label[0], box(label[1]))
			)


@export
class CompoundMixin(
	metaclass=ExtendedType,
	mixin=True,
	expects=("_direction", "_font", "_padding", "_children", "_regionPadding", "_TextSize", "_ArrangeLevel")
):
	"""
	A mixin providing the compound vertices of a layered layout.

	The host provides the settings ``_direction``, ``_font``, ``_padding`` and ``_regionPadding``, the function
	``_children`` returning the subgraphs of a vertex, ``_TextSize``, which measures a label, and ``_ArrangeLevel``, which
	lays out a level.
	"""

	def _CollectLevels(self, graph: BaseGraph, vertexList: list[Vertex], isSelection: bool) -> Level:
		"""
		Collect the regions of the compound vertices from the outermost graph inwards, and the links, which aren't routed.

		:param graph:           The outermost graph.
		:param vertexList:      The vertices of the outermost graph to lay out, in the graph's order.
		:param isSelection:     If ``True``, the vertices were selected, so subgraphs may be left out.
		:returns:               The outermost level, holding the levels of the regions.
		:raises TypeError:      If the children function returns neither ``None`` nor a :class:`~typing.Sequence`.
		:raises TypeError:      If the children function returns an element, which is no :class:`~pyTooling.Graph.Subgraph`.
		:raises NotInSameGraph: If the children function returns a subgraph of another graph.
		:raises LayoutError:    If the children function returns a subgraph twice, or one enclosing the vertex.
		:raises LayoutError:    If no compound vertex holds a subgraph of the graph, while parameter 'isSelection' is
		                        ``False``.
		"""
		root = Level(graph, vertexList)
		if self._children is None:
			return root

		rootGraph = graph if isinstance(graph, Graph) else graph._graph
		owners: dict[BaseGraph, Nullable[Vertex]] = {graph: None}
		levels: list[Level]                       = [root]
		for level in levels:
			for vertex in level._vertices:
				subgraphs = self._children(vertex)
				if subgraphs is None:
					continue
				elif not isinstance(subgraphs, Sequence) or isinstance(subgraphs, str):
					ex = TypeError("Children function returned neither None nor a 'Sequence'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(subgraphs)}' for vertex {vertex!r}.")
					raise ex

				regions = []
				for subgraph in subgraphs:
					if not isinstance(subgraph, Subgraph):
						ex = TypeError("Children function returned an element, which is no 'Subgraph'.")
						ex.add_note(f"Got type '{getFullyQualifiedName(subgraph)}' for vertex {vertex!r}.")
						raise ex
					elif subgraph._graph is not rootGraph:
						ex = NotInSameGraph("Children function returned a subgraph of another graph.")
						ex.add_note(f"Got subgraph '{subgraph}' for vertex {vertex!r}.")
						raise ex
					elif subgraph in owners:
						ex = LayoutError("Children function returned a subgraph, which is laid out already.")
						ex.add_note(f"Got subgraph '{subgraph}' for vertex {vertex!r}.")
						if owners[subgraph] is None:
							ex.add_note("The subgraph is the outermost graph of the layout.")
						else:
							ex.add_note(f"The subgraph is a region of vertex {owners[subgraph]!r}.")
						raise ex

					owners[subgraph] = vertex
					regions.append(Level(subgraph, list(subgraph.IterateVertices()), vertex))

				if len(regions) > 0:
					level._regions[vertex] = regions
					levels.extend(regions)

		if not isSelection and isinstance(graph, Graph):
			missing = [subgraph for subgraph in graph._subgraphs if subgraph not in owners]
			if len(missing) > 0:
				ex = LayoutError("Graph has subgraphs, which no compound vertex holds.")
				ex.add_note(f"Got {len(missing)} subgraphs: {', '.join(sorted(repr(str(subgraph)) for subgraph in missing))}.")
				ex.add_note("Return them from the children function, or pass the vertices to lay out in parameter 'vertices'.")
				raise ex

		links = {link: None for level in levels for vertex in level._vertices for link in vertex._outboundLinks}
		links.update((link, None) for level in levels for vertex in level._vertices for link in vertex._inboundLinks)
		root._omittedLinks = list(links)
		return root

	def _ArrangeRegions(
		self,
		regions: list[Level],
		label:   str,
		rooms:   dict[PortSide, float]
	) -> tuple[float, float, float]:
		"""
		Lay out the regions of a compound vertex and place them in its box, below its header row.

		The regions follow each other along the ranks. The layout of each region is :attr:`RegionPadding` away from the
		region's border, and at least the padding away from the labels of the vertex' ports.

		:param regions: The regions.
		:param label:   The label of the compound vertex.
		:param rooms:   The room of the port labels on each side of the box: the longest label across the side plus the
		                padding, or ``0.0``.
		:returns:       A 3-tuple consisting of:

		                * The width of the box.
		                * The height of the box.
		                * The height of the header row; ``0.0`` for an empty label.
		"""
		horizontal = self._direction.IsHorizontal
		margins =    {
			side: max(self._regionPadding, room + self._padding if room > 0 else 0.0) for side, room in rooms.items()
		}
		if label == "":
			header = 0.0
			width =  0.0
		else:
			width, height = self._TextSize(label)
			width +=        self._font._size
			header =        height + 2 * self._padding

		# Each region with its padding: regions side by side are as high as the highest one, regions below each other as
		# wide as the widest one. The first and the last region touch the box' border along the ranks.
		position = 0.0 if not horizontal else header
		across =   0.0
		spans:   list[tuple[float, float]] = []
		for number, region in enumerate(regions):
			self._ArrangeLevel(region)
			regionWidth, regionHeight = region.Extent()
			before =                    self._regionPadding
			after =                     self._regionPadding
			if horizontal:
				if number == 0:
					before = margins[PortSide.North]

				if number == len(regions) - 1:
					after = margins[PortSide.South]

				region._content = Point2D(margins[PortSide.West], position + before)
				length =          regionHeight
				across =          max(across, regionWidth)
			else:
				if number == 0:
					before = margins[PortSide.West]

				if number == len(regions) - 1:
					after = margins[PortSide.East]

				region._content = Point2D(position + before, header + margins[PortSide.North])
				length =          regionWidth
				across =          max(across, regionHeight)

			spans.append((position, position + before + length + after))
			position += before + length + after

		if horizontal:
			width =  max(width, margins[PortSide.West] + across + margins[PortSide.East])
			height = position
			for region, (start, end) in zip(regions, spans):
				region._box = BoundingBox2D(0.0, start, width, end)
		else:
			width =  max(width, position)
			height = header + margins[PortSide.North] + across + margins[PortSide.South]
			for region, (start, end) in zip(regions, spans):
				region._box = BoundingBox2D(start, header, end, height)

		return width, height, header

	def _PlaceRegion(self, region: Level, isLast: bool, box: BoundingBox2D[float]) -> BoundingBox2D[float]:
		"""
		Move a region's layout into the box of its compound vertex.

		The size function or the ports may have grown the box: the region is as wide as the box across the regions' order,
		and the last region ends at the box' border.

		:param region: The region, whose layout is computed.
		:param isLast: If ``True``, the region is the last one of its compound vertex.
		:param box:    The placed box of the compound vertex.
		:returns:      The box of the region.
		"""
		region.Move(box._minX + region._content._x, box._minY + region._content._y)
		inner = region._box
		if self._direction.IsHorizontal:
			return BoundingBox2D(
				box._minX, box._minY + inner._minY, box._maxX, box._maxY if isLast else box._minY + inner._maxY
			)

		return BoundingBox2D(
			box._minX + inner._minX, box._minY + inner._minY, box._maxX if isLast else box._minX + inner._maxX, box._maxY
		)
