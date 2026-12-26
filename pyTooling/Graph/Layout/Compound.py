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

A link crossing the border of a region ends there at an *end point*: a small node in the region's first or last rank,
from which the route continues straight to the border of the compound vertex, like an edge leaving a group in
:mod:`pyTooling.Graph.Layout.Grouping`. There, the link's part on the enclosing level starts, whose port is fixed at
this position. On the innermost level holding both ends, the link connects two vertices like an edge. A link between a
compound vertex and a vertex in its region ends at the border. A named port of the compound vertex is one end point,
shared by all links ending at it: its position in the region decides the port's position on the border, so the edges
outside continue at it.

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

from typing                  import TYPE_CHECKING, Hashable, Optional as Nullable, Sequence, Union

from pyTooling.Common        import getFullyQualifiedName
from pyTooling.Decorators    import export
from pyTooling.MetaClasses   import ExtendedType
from pyTooling.Graph         import BaseGraph, Graph, Subgraph, Vertex, Edge, Link, NotInSameGraph
from pyTooling.Cartesian2D   import Point2D, BoundingBox2D
from pyTooling.Graph.Layout  import LayoutError, PortSide, Port

if TYPE_CHECKING:
	from pyTooling.Graph.Layout.Layered import _Route


_PlacedPort = tuple[PortSide, Point2D[float]]
"""A named port, as the layout computes it: its side and its position."""

_PlacedBorderPort = tuple[PortSide, Point2D[float], BoundingBox2D[float]]
"""A border port, as the layout computes it: its side of the frame, its position and its label's box."""


@export
class EndPoint(metaclass=ExtendedType, slots=True):
	"""
	A small node in the first or last rank of a region, from which routes continue to the border of the compound vertex.

	The node has one port, at which its routes end. It is as large as the label of the compound vertex' port needs beside
	the routes.
	"""

	_isFirst:  bool                            #: If ``True``, the node is in the first rank, else in the last one.
	_name:     Hashable                        #: Name of the compound vertex' port; ``None``, if it isn't a named port.
	_crosses:  bool                            #: If ``True``, the routes continue outside of the compound vertex.
	_label:    Nullable[str]                   #: The label of the compound vertex' port, or ``None``.
	_along:    float                           #: Size along the rank.
	_across:   float                           #: Size across the ranks.
	_box:      Nullable[BoundingBox2D[float]]  #: The box of the node in the region's layout.
	_position: Nullable[Point2D[float]]        #: The position of the node's port in the region's layout.

	def __init__(self, isFirst: bool, name: Hashable, crosses: bool, label: Nullable[str]) -> None:
		"""
		Initializes an end point without size.

		:param isFirst: If ``True``, the node is in the first rank, else in the last one.
		:param name:    The name of the compound vertex' port, or ``None``, if it isn't a named port.
		:param crosses: If ``True``, the routes continue outside of the compound vertex.
		:param label:   The label of the compound vertex' port, or ``None``.
		"""
		self._isFirst =  isFirst
		self._name =     name
		self._crosses =  crosses
		self._label =    label
		self._along =    0.0
		self._across =   0.0
		self._box =      None
		self._position = None


@export
class LinkPart(metaclass=ExtendedType, slots=True):
	"""
	The part of a link on one level, laid out like an edge.

	It points from the first towards the last rank at an end point, so it may point against its link.
	"""

	_source:      Union[Vertex, EndPoint]  #: Where the part starts.
	_destination: Union[Vertex, EndPoint]  #: Where the part ends.
	_link:        Link                     #: The link.
	_isReversed:  bool                     #: If ``True``, the part points against the link.
	_isLabelled:  bool                     #: If ``True``, the link's label is placed beside this part.

	def __init__(
		self,
		source:      Union[Vertex, EndPoint],
		destination: Union[Vertex, EndPoint],
		link:        Link,
		isReversed:  bool,
		isLabelled:  bool
	) -> None:
		"""
		Initializes a part of a link.

		:param source:      Where the part starts.
		:param destination: Where the part ends.
		:param link:        The link.
		:param isReversed:  If ``True``, the part points against the link.
		:param isLabelled:  If ``True``, the link's label is placed beside this part.
		"""
		self._source =      source
		self._destination = destination
		self._link =        link
		self._isReversed =  isReversed
		self._isLabelled =  isLabelled


@export
class Level(metaclass=ExtendedType, slots=True):
	"""
	A graph laid out on its own: the outermost graph, or the subgraph of a compound vertex' region.

	A level is filled in two steps: its vertices and regions are collected first, then its layout is computed in
	coordinates starting at ``(0, 0)`` and moved into the box of its compound vertex.
	"""

	_graph:         BaseGraph                             #: The graph or subgraph.
	_vertices:      list[Vertex]                          #: The vertices to lay out, in the graph's order.
	_index:         dict[Vertex, int]                     #: The number of each vertex in :attr:`_vertices`.
	_owner:         Nullable[Vertex]                      #: The compound vertex holding the region, or ``None``.
	_parent:        Nullable[Level]                       #: The level of the compound vertex, or ``None``.
	_regions:       dict[Vertex, list[Level]]             #: The regions of each compound vertex.
	_omittedLinks:  list[Link]                            #: Links, which aren't routed; only at the outermost level.
	_links:         dict[Link, list[Level]]               #: Per link routed on this level, the levels it crosses.
	_crossings:     dict[Link, tuple[Vertex, bool]]       #: Per link crossing the border, its vertex, and if it enters.
	_endPoints:     dict[Hashable, EndPoint]              #: End points by port name, or by link without a named port.
	_linkParts:     dict[Link, LinkPart]                  #: The parts of links on this level.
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
	_routes:        dict[Union[Edge, LinkPart], _Route]   #: The route of each edge and part of a link.
	_groups:        dict[str, BoundingBox2D[float]]       #: The box of each group.
	_groupVertices: dict[str, tuple[Vertex, float]]       #: Vertex and header per group.
	_borderPorts:   dict[Edge, _PlacedBorderPort]         #: The border port of each edge.
	_frame:         Nullable[BoundingBox2D[float]]        #: The frame of border ports.
	_box:           Nullable[BoundingBox2D[float]]        #: The region's box, relative to its compound vertex' box.
	_content:       Nullable[Point2D[float]]              #: Where the layout starts in its compound vertex' box.

	def __init__(
		self,
		graph:    BaseGraph,
		vertices: list[Vertex],
		owner:    Nullable[Vertex] = None,
		*,
		parent:   Nullable[Level] = None
	) -> None:
		"""
		Initializes a level without a layout.

		:param graph:    The graph or subgraph.
		:param vertices: The vertices to lay out, in the graph's order.
		:param owner:    Optional, the compound vertex holding the region. Default: ``None``, the outermost level.
		:param parent:   Optional, the level of the compound vertex. Default: ``None``, the outermost level.
		"""
		self._graph =         graph
		self._vertices =      vertices
		self._index =         {vertex: number for number, vertex in enumerate(vertices)}
		self._owner =         owner
		self._parent =        parent
		self._regions =       {}
		self._omittedLinks =  []
		self._links =         {}
		self._crossings =     {}
		self._endPoints =     {}
		self._linkParts =     {}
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
		Return the size of the level's layout: up to its rightmost and lowest box, route or edge label.

		:returns: A 2-tuple consisting of:

		          * The width.
		          * The height.
		"""
		boxes =  self._boxes + [route[7][1] for route in self._routes.values() if route[7] is not None]
		boxes += [endPoint._box for endPoint in self._endPoints.values()]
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

		self._boxes = [box(boundingBox) for boundingBox in self._boxes]
		self._ports = [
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
	expects=(
		"_direction", "_font", "_padding", "_edgeLabelSpacing", "_children", "_regionPadding", "_ABSTRACT_SIDES",
		"_RequestPort", "_TextSize", "_ArrangeLevel"
	)
):
	"""
	A mixin providing the compound vertices of a layered layout.

	The host provides the settings ``_direction``, ``_font``, ``_padding``, ``_edgeLabelSpacing`` and ``_regionPadding``,
	the function ``_children`` returning the subgraphs of a vertex, the sides ``_ABSTRACT_SIDES``, ``_RequestPort``, which
	returns the port requested for an edge's end at a vertex, ``_TextSize``, which measures a label, and
	``_ArrangeLevel``, which lays out a level.
	"""

	def _CollectLevels(self, graph: BaseGraph, vertexList: list[Vertex], isSelection: bool) -> Level:
		"""
		Collect the regions of the compound vertices from the outermost graph inwards, and the links between their vertices.

		A link is routed on the innermost level holding both ends, directly or in regions. It is recorded there, and in
		each region it crosses. A link to a vertex left out, or between two regions of one compound vertex, isn't routed,
		and is recorded at the outermost level.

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
		owners:  dict[BaseGraph, Nullable[Vertex]] = {graph: None}
		levels:  list[Level]                       = [root]
		levelOf: dict[Vertex, Level]               = {}
		for level in levels:
			for vertex in level._vertices:
				levelOf[vertex] = level
				subgraphs =       self._children(vertex)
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
					regions.append(Level(subgraph, list(subgraph.IterateVertices()), vertex, parent=level))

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
		for link in links:
			if link._source not in levelOf or link._destination not in levelOf or not self._RecordLink(link, levelOf):
				root._omittedLinks.append(link)

		return root

	@staticmethod
	def _RecordLink(link: Link, levelOf: dict[Vertex, Level]) -> bool:
		"""
		Record a link at the innermost level holding both ends, directly or in regions, and in each region it crosses.

		:param link:    The link.
		:param levelOf: The level of each vertex.
		:returns:       ``False``, if the link isn't routed, because it connects two regions of one compound vertex.
		"""
		# From each end outwards: the levels enclosing it, each with its vertex holding the end.
		chains: list[dict[Level, Vertex]] = []
		for vertex in (link._source, link._destination):
			chain = {}
			level = levelOf[vertex]
			while level is not None:
				chain[level] = vertex
				vertex =       level._owner
				level =        level._parent

			chains.append(chain)

		sources, destinations = chains
		common =      next(level for level in sources if level in destinations)
		source =      sources[common]
		destination = destinations[common]
		if source is destination and source is not link._source and source is not link._destination:
			return False

		leaving =  [level for level in sources if level not in destinations]
		entering = [level for level in destinations if level not in sources]
		for level in leaving:
			level._crossings[link] = (sources[level], False)

		for level in entering:
			level._crossings[link] = (destinations[level], True)

		if source is destination:
			common._links[link] = leaving + entering[::-1]
		else:
			common._linkParts[link] = LinkPart(source, destination, link, False, True)
			common._links[link] =     leaving + [common] + entering[::-1]

		return True

	def _ConnectRegion(self, region: Level, vertexPorts: Nullable[dict[Hashable, Port]]) -> None:
		"""
		Create the end points of a region for the links crossing its border, and the parts of these links in the region.

		A link entering the region starts in the first rank, a link leaving it ends in the last one. A link ending at the
		compound vertex itself ends in the rank facing the side of the port requested for it.

		:param region:       The region.
		:param vertexPorts:  The named ports of the compound vertex, or ``None``.
		:raises LayoutError: If a link ends at a port on a side of the compound vertex, which no rank faces.
		"""
		owner =     region._owner
		abstract =  self._ABSTRACT_SIDES[self._direction]
		endPoints = region._endPoints
		for link, (member, enters) in region._crossings.items():
			key =     link
			name =    None
			label =   None
			isFirst = enters
			crosses = (link._source if enters else link._destination) is not owner
			if not crosses:
				port, name = self._RequestPort(owner, link, vertexPorts)
				if port is not None:
					side = abstract[port._side]
					if side is PortSide.West or side is PortSide.East:
						ex = LayoutError("Link into a region ends at a port, whose side no rank faces.")
						ex.add_note(f"Got {port!r} of vertex {owner!r}.")
						ex.add_note(f"Use one of the sides facing the first and last rank of direction '{self._direction.name}'.")
						raise ex

					isFirst = side is PortSide.North
					if name is not None:
						key =   name
						label = port._label

			if key not in endPoints:
				endPoints[key] = EndPoint(isFirst, name, crosses, label)

			endPoint = endPoints[key]
			if endPoint._isFirst:
				region._linkParts[link] = LinkPart(endPoint, member, link, not enters, not crosses)
			else:
				region._linkParts[link] = LinkPart(member, endPoint, link, enters, not crosses)

	def _ArrangeRegions(
		self,
		regions:     list[Level],
		label:       str,
		vertexPorts: Nullable[dict[Hashable, Port]]
	) -> tuple[float, float, float, Nullable[dict[Hashable, Port]]]:
		"""
		Lay out the regions of a compound vertex and place them in its box, below its header row.

		The regions follow each other along the ranks. The layout of each region is :attr:`RegionPadding` away from the
		region's border, and at least the padding away from the labels of the vertex' ports. The label of a port, at which
		a link into a region ends, is beside the route, so the region reserves its room. A route crossing the header row
		is beside the label of the vertex.

		:param regions:      The regions.
		:param label:        The label of the compound vertex.
		:param vertexPorts:  The named ports of the compound vertex, or ``None``.
		:returns:            A 4-tuple consisting of:

		                     * The width of the box.
		                     * The height of the box.
		                     * The height of the header row; ``0.0`` for an empty label.
		                     * The named ports of the compound vertex, or ``None``: a port, at which a link into a region
		                       ends, has a fixed position; a link, which crosses the border or ends at it, but at no named
		                       port, has a port named by the link.
		:raises LayoutError: If the links into two regions end at the same named port.
		"""
		horizontal = self._direction.IsHorizontal
		toSide =     {abstract: side for side, abstract in self._ABSTRACT_SIDES[self._direction].items()}
		firstSide =  toSide[PortSide.North]
		lastSide =   toSide[PortSide.South]
		padding =    self._padding
		connected: dict[Hashable, Level] = {}
		for region in regions:
			self._ConnectRegion(region, vertexPorts)
			for name, endPoint in region._endPoints.items():
				if name in connected:
					ex = LayoutError("Links into two regions of a compound vertex end at the same named port.")
					ex.add_note(f"Got port {name!r} of vertex {region._owner!r}.")
					ex.add_note(f"Got regions '{connected[name]._graph}' and '{region._graph}'.")
					raise ex

				connected[name] = region

		# The content keeps off the labels of the ports, at which no link into a region ends.
		margins = {side: self._regionPadding for side in PortSide}
		for name, port in ({} if vertexPorts is None else vertexPorts).items():
			if port._label is not None and name not in connected:
				labelWidth, labelHeight = self._TextSize(port._label)
				size =                labelWidth if port._side in (PortSide.West, PortSide.East) else labelHeight
				margins[port._side] = max(margins[port._side], size + 2 * padding)

		for side in (firstSide, lastSide):
			self._SizeEndPoints(
				[
					endPoint for region in regions for endPoint in region._endPoints.values()
					if endPoint._isFirst is (side is firstSide) and endPoint._label is not None
				],
				margins[side]
			)

		if label == "":
			header = 0.0
			width =  0.0
		else:
			width, height = self._TextSize(label)
			width +=        self._font._size
			header =        height + 2 * padding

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

				# Routes crossing the header row are beside the label of the compound vertex.
				if header > 0:
					for endPoint in region._endPoints.values():
						side = firstSide if endPoint._isFirst else lastSide
						if side is PortSide.North and (endPoint._crosses or endPoint._name is not None):
							clearance = width - self._font._size / 2 + self._edgeLabelSpacing
							before =    max(before, clearance - position - endPoint._position._x)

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

		if len(connected) == 0:
			return width, height, header, vertexPorts

		# The end points fix the positions of the ports; an offset on the west or east side counts from the header row.
		ports = {} if vertexPorts is None else dict(vertexPorts)
		for region in regions:
			for name, endPoint in region._endPoints.items():
				if horizontal:
					offset = region._content._y + endPoint._position._y - header
				else:
					offset = region._content._x + endPoint._position._x

				ports[name] = Port(firstSide if endPoint._isFirst else lastSide, offset=offset, label=endPoint._label)

		return width, height, header, ports

	def _SizeEndPoints(self, endPoints: list[EndPoint], margin: float) -> None:
		"""
		Size the end points of ports with a label on one side of a compound vertex.

		The label is written beside the route: above it on the west and east side, right of it on the north and south
		side. The end points are of equal size across the ranks, so their labels start at the same distance from the border.

		:param endPoints: The end points, each with a label.
		:param margin:    The distance of the end points from the border.
		"""
		across = 0.0
		for endPoint in endPoints:
			width, height =    self._TextSize(endPoint._label)
			endPoint._along = (height if self._direction.IsHorizontal else width) + self._edgeLabelSpacing
			across =          max(across, (width if self._direction.IsHorizontal else height) + 2 * self._padding - margin)

		for endPoint in endPoints:
			endPoint._across = across

	def _RequestLevelPort(
		self,
		vertex: Union[Vertex, EndPoint],
		edge:   Union[Edge, LinkPart],
		ports:  Nullable[dict[Hashable, Port]]
	) -> tuple[Nullable[Port], Hashable]:
		"""
		Return the port requested for the end of an edge or of a link's part on a level, and its name.

		A link, which crosses the border of a compound vertex, crosses it at the port named by the link.

		:param vertex: The vertex or end point.
		:param edge:   The edge or the part of a link.
		:param ports:  The named ports of the vertex or end point by name, or ``None``, if it has none.
		:returns:      A 2-tuple consisting of:

		               * The requested port, or ``None`` to let the layout choose it.
		               * The name of the named port, or ``None``, if the port isn't a named port.
		"""
		if isinstance(vertex, EndPoint):
			return ports[vertex], vertex
		elif isinstance(edge, LinkPart):
			link = edge._link
			if ports is not None and link in ports:
				return ports[link], link

			return self._RequestPort(vertex, link, ports)

		return self._RequestPort(vertex, edge, ports)

	def _ArrangeLinks(
		self,
		level:       Level,
		edges:       list[Edge],
		alongSizes:  list[float],
		acrossSizes: list[float],
		headers:     list[float],
		namedPorts:  list[Nullable[dict[Hashable, Port]]],
		edgeLabels:  dict[Union[Edge, LinkPart], tuple[str, float, float]],
		entryPoints: list[int],
		exitPoints:  list[int]
	) -> tuple[
		list[BoundingBox2D[float]], list[int], list[int], list[dict[Hashable, _PlacedPort]],
		dict[Union[Edge, LinkPart], _Route]
	]:
		"""
		Lay out the vertices of a level with its end points, and the edges and parts of links between them.

		:param level:       The level, whose end points receive their positions.
		:param edges:       The edges between the vertices, in the graph's order.
		:param alongSizes:  Size of each box along a rank.
		:param acrossSizes: Size of each box across the ranks.
		:param headers:     Height of each box' header row.
		:param namedPorts:  Named ports of each vertex by name, or ``None``.
		:param edgeLabels:  Text, size along a rank and size across the ranks of each label, by edge or part of a link.
		:param entryPoints: Indices of the entry points, in their order.
		:param exitPoints:  Indices of the exit points, which go to the last rank.
		:returns:           A 5-tuple consisting of:

		                    * The box of each vertex.
		                    * The rank of each vertex; an end point in the first rank counts as a rank.
		                    * The order of each vertex.
		                    * The side and position of each vertex' named ports by name.
		                    * The route of each edge and part of a link.
		"""
		count =     len(level._vertices)
		endPoints = list(level._endPoints.values())
		toSide =    {abstract: side for side, abstract in self._ABSTRACT_SIDES[self._direction].items()}
		pinned =    {number: endPoint._isFirst for number, endPoint in enumerate(endPoints, start=count)}
		endPorts =  []
		for endPoint in endPoints:
			side = toSide[PortSide.South if endPoint._isFirst else PortSide.North]
			endPorts.append({endPoint: Port(side, offset=endPoint._along if self._direction.IsHorizontal else 0.0)})

		boxes, ranks, orders, ports, routes, _ = self._Arrange(
			level._vertices + endPoints,
			edges + list(level._linkParts.values()),
			alongSizes + [endPoint._along for endPoint in endPoints],
			acrossSizes + [endPoint._across for endPoint in endPoints],
			headers + [0.0] * len(endPoints),
			namedPorts + endPorts,
			edgeLabels,
			entryPoints,
			exitPoints,
			pinned,
			self._RequestLevelPort,
			None
		)
		for endPoint, box, endPointPorts in zip(endPoints, boxes[count:], ports[count:]):
			endPoint._box =      box
			endPoint._position = endPointPorts[endPoint][1]

		return boxes[:count], ranks[:count], orders[:count], ports[:count], routes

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

	@staticmethod
	def _LinkEnd(level: Level, link: Link, region: Level) -> tuple[PortSide, Hashable, Point2D[float]]:
		"""
		Return the end of a link at a compound vertex, whose region holds the other end.

		:param level:  The level of the compound vertex.
		:param link:   The link.
		:param region: The region of the compound vertex.
		:returns:      A 3-tuple consisting of:

		               * The side of the compound vertex' box.
		               * The name of the named port, or ``None``, if the link ends at no named port.
		               * The position: the port, or, on the top side without a named port, a point on the separator below
		                 the header row.
		"""
		part =   region._linkParts[link]
		name =   (part._source if isinstance(part._source, EndPoint) else part._destination)._name
		number = level._index[region._owner]
		side, position = level._ports[number][link if name is None else name]
		if name is None and side is PortSide.North:
			position = Point2D(position._x, level._boxes[number]._minY + level._headers[number])

		return side, name, position

	def _JoinLink(self, level: Level, link: Link, crossed: list[Level]) -> _Route:
		"""
		Join the route of a link from its parts on the levels it crosses, after they were moved into the compound vertices.

		A part ends at an end point of its region; from there, the route continues straight to the compound vertex' border,
		where the part on the enclosing level starts.

		:param level:   The level, on which the link is routed.
		:param link:    The link.
		:param crossed: The levels with a part of the link, from its source to its destination.
		:returns:       The route.
		"""
		points:    list[Point2D[float]]                       = []
		junctions: list[Point2D[float]]                       = []
		ends:      list[tuple[PortSide, Hashable]]            = []
		label:     Nullable[tuple[str, BoundingBox2D[float]]] = None
		isReversed = False
		for inner in crossed:
			part =  inner._linkParts[link]
			route = inner._routes[part]
			if part._isReversed:
				points.extend(reversed(route[0]))
				ends.append((route[3], route[5]))
				ends.append((route[2], route[4]))
			else:
				points.extend(route[0])
				ends.append((route[2], route[4]))
				ends.append((route[3], route[5]))

			isReversed = isReversed or route[1] is not part._isReversed
			junctions.extend(route[6])
			if route[7] is not None:
				label = route[7]

		sourceSide, sourceName =           ends[0]
		destinationSide, destinationName = ends[-1]
		if crossed[0]._owner is link._source:
			sourceSide, sourceName, position = self._LinkEnd(level, link, crossed[0])
			points.insert(0, position)
		elif crossed[-1]._owner is link._destination:
			destinationSide, destinationName, position = self._LinkEnd(level, link, crossed[-1])
			points.append(position)

		return (
			self._Simplify(points), isReversed, sourceSide, destinationSide, sourceName, destinationName, junctions, label
		)

	def _HierarchicalLabelPosition(
		self,
		side:     PortSide,
		position: Point2D[float],
		width:    float,
		height:   float,
		box:      BoundingBox2D[float],
		header:   float
	) -> tuple[float, float]:
		"""
		Return the position of the label of a hierarchical port: inside the box, beside the route continuing from the port.

		The label is above the route on the west and east side, and right of it on the north and south side.

		:param side:     The side of the port.
		:param position: The position of the port.
		:param width:    The width of the label.
		:param height:   The height of the label.
		:param box:      The box of the compound vertex.
		:param header:   The height of the header row.
		:returns:        A 2-tuple consisting of:

		                 * The x-coordinate of the label's upper left corner.
		                 * The y-coordinate of the label's upper left corner.
		"""
		gap =     self._edgeLabelSpacing
		padding = self._padding
		if side is PortSide.West or side is PortSide.East:
			x = box._minX + padding if side is PortSide.West else box._maxX - padding - width
			y = max(position._y - gap - height, box._minY + header)
		else:
			x = min(position._x + gap, box._maxX - padding - width)
			y = box._minY + header + padding if side is PortSide.North else box._maxY - padding - height

		return x, y
