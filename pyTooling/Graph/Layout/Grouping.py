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
Groups of a layered graph layout: vertices, which belong together, drawn inside a frame.

:class:`GroupingMixin` provides the methods :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout` chooses from by its
:class:`~pyTooling.Graph.Layout.Layered.GroupLayout` setting:

* **Recursive**, bottom-up: the content of each group (its own vertices and its subgroups) is laid out on its own, then
  the group is one box in the layout of its enclosing group. An edge leaving or entering a group ends inside the group
  at a point in its last or first rank, and continues from the group's border, where its port is fixed at that point's
  position, so it runs straight across the group's border.
* **Integrated** (Sander, 1996 [#Sander1996]_): all vertices are ranked, ordered and placed at once. The members of a
  group stay together in each rank, sibling groups keep one order in every rank, and each group's frame has one left and
  one right border in all its ranks, which the coordinate assignment keeps apart from the other nodes. Each edge is
  routed once. The :term:`Eclipse Layout Kernel` lays out compound graphs in one run with its option
  ``org.eclipse.elk.hierarchyHandling`` set to ``INCLUDE_CHILDREN`` [#ELK]_.

A group may have a vertex, which is drawn as the group's frame, like a composite state around its region: on the
enclosing level, an edge between it and a vertex outside of the group ends at the group's box; inside the group, an edge
between it and a member of the group ends at a point in the group's first or last rank, and continues straight to the
group's border, or on the top side to the separator below the header with the vertex' label. Only the recursive method
supports it.

With border ports, the layout's top level is a frame, too: an edge to a vertex left out of the layout ends at a point in
the top level's last rank (leaving) or first rank (entering), and continues straight to a port on the frame's border.

.. seealso::

   :mod:`pyTooling.Graph.Layout.Layered`
      |rarr| The layered layout using these groups.

.. rubric:: References

.. [#Sander1996] G. Sander: *Layout of compound directed graphs*. Technical Report A/03/96, Universitaet des Saarlandes,
   1996, :doi:`10.22028/D291-25806`.
.. [#ELK] Eclipse Layout Kernel: option *Hierarchy Handling* (``org.eclipse.elk.hierarchyHandling``),
   `eclipse.dev/elk <https://eclipse.dev/elk/reference/options/org-eclipse-elk-hierarchyHandling.html>`__.
"""
from __future__              import annotations

from typing                  import TYPE_CHECKING, Callable, Container, Hashable, Optional as Nullable, Union

from pyTooling.Common        import getFullyQualifiedName
from pyTooling.Decorators    import export
from pyTooling.MetaClasses   import ExtendedType
from pyTooling.Graph         import Graph, Vertex, Edge
from pyTooling.Cartesian2D   import Point2D, BoundingBox2D
from pyTooling.Graph.Layout  import LayoutError, PortSide, Port, EdgeEnd

if TYPE_CHECKING:
	from pyTooling.Graph.Layout.Layered  import _Route, _PortRequest
	from pyTooling.Graph.Layout.Compound import EndPoint, LinkPart


@export
class GroupingMixin(
	metaclass=ExtendedType,
	mixin=True,
	expects=(
		"_direction", "_font", "_padding", "_group", "_groupVertex", "_groupPadding", "_vertexSpacing", "_edgeSpacing",
		"_edgeLabelSpacing", "_LINE_HEIGHT",
		"_ABSTRACT_SIDES", "_Arrange", "_TextSize"
	)
):
	"""
	A mixin providing the groups and the border ports of a layered layout.

	The host provides the settings ``_direction``, ``_font``, ``_padding``, ``_group``, ``_groupVertex``,
	``_groupPadding``, ``_vertexSpacing``, ``_edgeSpacing`` and ``_edgeLabelSpacing``, the label's line height
	``_LINE_HEIGHT``, the sides ``_ABSTRACT_SIDES``, ``_Arrange``, which lays out a set of vertices, and ``_TextSize``,
	which measures a label.
	"""

	def _ArrangeGroups(
		self,
		vertexList:   list[Union[Vertex, EndPoint]],
		edges:        list[Union[Edge, LinkPart]],
		alongSizes:   list[float],
		acrossSizes:  list[float],
		headers:      list[float],
		namedPorts:   list[Nullable[dict[Hashable, Port]]],
		edgeLabels:   dict[Union[Edge, LinkPart], tuple[str, float, float]],
		entryPoints:  list[int],
		exitPoints:   list[int],
		pinned:       dict[int, bool],
		requestPort:  _PortRequest,
		borderLabels: dict[Edge, tuple[str, float, float]],
		labels:       dict[Vertex, str],
		portRooms:    list[dict[PortSide, float]],
		compounds:    Container[Vertex],
		hasFrame:     bool
	) -> tuple[
		list[BoundingBox2D[float]], list[int], list[int], list[dict[Hashable, tuple[PortSide, Point2D[float]]]],
		dict[Union[Edge, LinkPart], _Route], dict[str, BoundingBox2D[float]], dict[str, tuple[Vertex, float]],
		dict[Edge, tuple[PortSide, Point2D[float], BoundingBox2D[float]]], BoundingBox2D[float]
	]:
		"""
		Lay out vertices in their groups, and the edges between them, starting at ``(0, 0)``.

		Each group's content is laid out on its own; a group's box is as large as its content, plus the padding on each
		side and a line for its label on top. In the enclosing group, the group is a box of that size. An edge leaving a
		group gets an end point in the group's last rank (entering: first rank); in the enclosing group, its port on the
		group's box is fixed at that point's position. The route of an edge is joined from the parts of each level; its
		label is placed on the level of the innermost group holding both its ends. On each level, an item holding an entry
		or exit point is an entry or exit point of the level.

		A group's vertex, for which the group vertex function returns ``True``, gets no box of its own: its box is the
		group's box, its label the group's label, sized by its text. The group's header holds the label, half a font size
		away from the top border and from the separator below it; the content is ``groupPadding`` below the separator. The
		labels of the vertex' named ports are inside the frame, between its border and the content, which keeps
		``groupPadding`` from them; a north port has no label, as the header holds the vertex' label. The size function
		doesn't apply to a group's vertex. On the enclosing level, an edge between it and a vertex outside of the group ends
		at the group's box, at the port requested for the vertex. Inside the group, an edge between it and a member of the
		group ends at a point in the group's first rank (an edge from the group's vertex) or last rank (an edge to it), and
		continues straight to the group's border, or on the top side to the separator; its label is placed inside the
		group.

		With border ports, the top level is framed like a group, without a label line: an edge to a vertex left out ends at
		a point in the top level's last rank (leaving) or first rank (entering), as wide along the rank as the border
		port's label, and continues straight to its port on the frame. The label's box is outside the frame, beyond the
		port; the frame is as far from the layout's border as the labels need. Such an edge's label is placed on the top
		level.

		An end point of a compound vertex' region is outside of all groups, in the first or last rank of the top level.

		:param vertexList:   The vertices, in the graph's order, followed by the end points.
		:param edges:        The edges between them, in the graph's order, followed by the parts of links.
		:param alongSizes:   Size of each box along a rank.
		:param acrossSizes:  Size of each box across the ranks.
		:param headers:      Height of each box' header row on the screen, above the ports of its west and east side, or
		                     ``0.0``.
		:param namedPorts:   Named ports of each vertex by name, or ``None``.
		:param edgeLabels:   Text, size along a rank and size across the ranks of each edge's label, by edge.
		:param entryPoints:  Indices of the entry points, in their order.
		:param exitPoints:   Indices of the exit points, which go to the last rank.
		:param pinned:       End points (by index), which go into the first (``True``) or last rank (``False``).
		:param requestPort:  Function returning the port requested for an edge's end at a vertex, and its name.
		:param borderLabels: Text, size along a rank and size across the ranks of the border port's label of each edge to a
		                     vertex left out, by edge; empty without border ports.
		:param labels:       The label of each vertex, by vertex.
		:param portRooms:    The room of each vertex' port labels on each side of its box: the longest label across the
		                     side plus the padding, or ``0.0``.
		:param compounds:    The compound vertices.
		:param hasFrame:     If ``True``, the top level is framed.
		:returns:            A 9-tuple consisting of:

		                     * The box of each vertex.
		                     * The rank of each vertex.
		                     * The order of each vertex.
		                     * The side and position of each vertex' named ports by name.
		                     * The route of each edge.
		                     * The box of each group by path, enclosing groups first.
		                     * The vertex and the header's height of each group having a vertex, by path.
		                     * The side, position and label box of each border port by edge.
		                     * The frame.
		:raises TypeError:   If the group function returns neither a :class:`str` nor ``None``.
		:raises TypeError:   If the group vertex function returns no :class:`bool`.
		:raises LayoutError: If the group vertex function returns ``True`` for a vertex outside of groups. |br|
		                     Return a group path for the vertex from the group function, or ``False`` from the group vertex
		                     function.
		:raises LayoutError: If the group vertex function returns ``True`` for two vertices of one group.
		:raises LayoutError: If the group vertex function returns ``True`` for a compound vertex. |br|
		                     Return ``False`` from the group vertex function, or ``None`` from the children function.
		:raises LayoutError: If the ports function returns a north port with a label for a group's vertex. |br|
		                     Return the port without a label, or place it on another side.
		"""
		paths: list[tuple[str, ...]] = []
		for number, vertex in enumerate(vertexList):
			path = None if self._group is None or number in pinned else self._group(vertex)
			if path is None:
				paths.append(())
			elif not isinstance(path, str):
				ex = TypeError("Group function returned no 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(path)}' for vertex {vertex!r}.")
				raise ex
			else:
				paths.append(tuple(name for name in path.split("/") if name != ""))

		# The vertex of each group having one, by path.
		groupVertices: dict[tuple[str, ...], int] = {}
		if self._groupVertex is not None:
			for number, vertex in enumerate(vertexList):
				if number in pinned:
					continue

				isGroupVertex = self._groupVertex(vertex)
				if not isinstance(isGroupVertex, bool):
					ex = TypeError("Group vertex function returned no 'bool'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(isGroupVertex)}' for vertex {vertex!r}.")
					raise ex
				elif not isGroupVertex:
					continue
				elif len(paths[number]) == 0:
					ex = LayoutError("Group vertex function returned True for a vertex outside of groups.")
					ex.add_note(f"Got vertex {vertex!r}.")
					ex.add_note(
						"Return a group path for the vertex from the group function, or False from the group vertex function."
					)
					raise ex
				elif paths[number] in groupVertices:
					ex = LayoutError("Group vertex function returned True for two vertices of one group.")
					ex.add_note(f"Got vertices {vertexList[groupVertices[paths[number]]]!r} and {vertex!r}.")
					ex.add_note(f"Got group '{'/'.join(paths[number])}'.")
					raise ex
				elif vertex in compounds:
					ex = LayoutError("Group vertex function returned True for a compound vertex.")
					ex.add_note(f"Got vertex {vertex!r}.")
					ex.add_note("Return False from the group vertex function, or None from the children function.")
					raise ex

				groupVertices[paths[number]] = number

				# The header holds the vertex' label: a north port's label has no room.
				if (vertexPorts := namedPorts[number]) is not None:
					for name, port in vertexPorts.items():
						if port._side is PortSide.North and port._label is not None:
							ex = LayoutError("Ports function returned a north port with a label for a group's vertex.")
							ex.add_note(f"Got port {name!r} of vertex {vertex!r}.")
							ex.add_note("Return the port without a label, or place it on another side.")
							raise ex

		# The header of each group's vertex, by path: its label, half a font size from the top border and the separator.
		groupHeaders = {
			path: self._TextSize(labels[vertexList[number]])[1] + self._font._size for path, number in groupVertices.items()
		}

		index =      {vertex: number for number, vertex in enumerate(vertexList)}
		horizontal = self._direction.IsHorizontal
		toSide =     {abstract: side for side, abstract in self._ABSTRACT_SIDES[self._direction].items()}
		outSide =    toSide[PortSide.South]
		inSide =     toSide[PortSide.North]
		padding =    self._groupPadding
		header =     self._font._size * self._LINE_HEIGHT
		gap =        self._edgeLabelSpacing

		# Room for the border ports' labels beyond the frame: on the first rank's side for entering edges, on the last
		# rank's side for leaving edges.
		room = {PortSide.North: 0.0, PortSide.East: 0.0, PortSide.South: 0.0, PortSide.West: 0.0}
		for edge, (_, _, across) in borderLabels.items():
			side =       outSide if edge._source in index else inSide
			room[side] = max(room[side], across + gap)

		if hasFrame:
			frameMargins = (
				padding + room[PortSide.West], padding + room[PortSide.North], padding + room[PortSide.East],
				padding + room[PortSide.South]
			)
		else:
			frameMargins = (0.0, 0.0, 0.0, 0.0)

		def shift(point: Point2D[float], dx: float, dy: float) -> Point2D[float]:
			"""
			Nested function returning a point moved by an offset.

			:param point: The point.
			:param dx:    Offset along x.
			:param dy:    Offset along y.
			:returns:     A new point.
			"""
			return Point2D(point._x + dx, point._y + dy)

		def move(box: BoundingBox2D[float], dx: float, dy: float) -> BoundingBox2D[float]:
			"""
			Nested function returning a box moved by an offset.

			:param box: The box.
			:param dx:  Offset along x.
			:param dy:  Offset along y.
			:returns:   A new box.
			"""
			return BoundingBox2D(box._minX + dx, box._minY + dy, box._maxX + dx, box._maxY + dy)

		def arrange(level: tuple[str, ...]) -> tuple:
			"""
			Nested function for recursion: lay out a group's content, relative to the group box' upper left corner.

			:param level: The group's path; empty for the top level.
			:returns:     An 11-tuple consisting of:

			              * The width of the group's box.
			              * The height of the group's box.
			              * The boxes of the vertices inside.
			              * The ranks of the vertices inside.
			              * The orders of the vertices inside.
			              * The named ports of the vertices inside.
			              * The routes of the edges inside.
			              * The boxes of the groups inside.
			              * The parts of the routes leaving or entering the group.
			              * The points, where these routes cross the group's last or first rank.
			              * The side and point of each route between the group's vertex and a member at the group's border.
			"""
			depth =       len(level)
			groupVertex = groupVertices.get(level, None)
			members =     [
				number for number in range(len(vertexList)) if paths[number][:depth] == level and number != groupVertex
			]
			if depth == 0:
				margins = frameMargins
			elif groupVertex is None:
				labelWidth = self._TextSize(level[-1])[0]
				margins =    (padding, padding + header, padding, padding)
			else:
				rooms =      portRooms[groupVertex]
				labelWidth = self._TextSize(labels[vertexList[groupVertex]])[0]
				margins =    (
					padding + rooms[PortSide.West], groupHeaders[level] + padding, padding + rooms[PortSide.East],
					padding + rooms[PortSide.South]
				)

			def itemOf(number: int) -> Hashable:
				"""
				Nested function returning the item on this level holding a vertex: the vertex or a subgroup.

				:param number: Index of the vertex.
				:returns:      The vertex index, or the subgroup's path.
				"""
				return number if len(paths[number]) == depth else paths[number][:depth + 1]

			children: dict[tuple[str, ...], tuple] = {}
			items:    dict[Hashable, Vertex]       = {}
			graph = Graph()
			for number in members:
				item = itemOf(number)
				if item not in items:
					if isinstance(item, tuple):
						children[item] = arrange(item)

					items[item] = Vertex(value=item, graph=graph)

			itemList =    list(items)
			itemIndex =   {item: number for number, item in enumerate(itemList)}
			tempList =    [items[item] for item in itemList]
			tempAlong =   []
			tempAcross =  []
			tempHeaders = []
			tempNamed =   []
			for item in itemList:
				if isinstance(item, tuple):
					width, height = children[item][:2]
					tempAlong.append(height if horizontal else width)
					tempAcross.append(width if horizontal else height)
					tempHeaders.append(0.0)
					if item in groupVertices:
						# Its vertex' named ports, and a port at each route between its vertex and a member, so the
						# routes outside start and end beside them.
						vertexPorts = namedPorts[groupVertices[item]]
						named =       {} if vertexPorts is None else dict(vertexPorts)
						for key, (side, point) in children[item][10].items():
							named[key] = Port(side, offset=point._x if side is PortSide.North or side is PortSide.South else point._y)

						tempNamed.append(named if len(named) > 0 else None)
					else:
						tempNamed.append(None)
				else:
					tempAlong.append(alongSizes[item])
					tempAcross.append(acrossSizes[item])
					tempHeaders.append(headers[item])
					tempNamed.append(namedPorts[item])

			def inside(vertex: Vertex) -> bool:
				"""
				Nested function returning, if a vertex is inside this level: a member of the group, but not its vertex.

				:param vertex: The vertex.
				:returns:      ``True``, if the vertex is inside.
				"""
				number = index.get(vertex, None)
				return number is not None and number != groupVertex and paths[number][:depth] == level

			# Edges on this level: between two items, or to an end point in the first or last rank, if they cross the border.
			# An edge between the group's vertex and a member ends at the group's border; a self-loop of a subgroup's vertex
			# is a self-loop of the subgroup.
			tempEdges:  list[Edge]                                    = []
			original:   dict[Edge, tuple[Union[Edge, LinkPart], int]] = {}
			tempPinned: dict[int, bool]                               = {}
			tempLabels: dict[Edge, tuple[str, float, float]]          = {}
			borderEnds: dict[Vertex, float]                           = {}
			framed:     set[Edge]                                     = set()
			if depth == 0:
				tempPinned.update((itemIndex[number], isFirst) for number, isFirst in pinned.items())

			for edge in edges + list(borderLabels):
				sourceInside =      inside(edge._source)
				destinationInside = inside(edge._destination)
				if sourceInside and destinationInside:
					source =      itemOf(index[edge._source])
					destination = itemOf(index[edge._destination])
					if source == destination and isinstance(source, tuple) and (
						edge._source is not edge._destination or groupVertices.get(source, None) != index[edge._source]
					):
						continue

					temp = items[source].EdgeToVertex(items[destination])
					kind = 0
				elif sourceInside or destinationInside:
					end =                       Vertex(graph=graph)
					along =                     borderLabels[edge][1] if depth == 0 else 0.0
					tempPinned[len(tempList)] = destinationInside
					borderEnds[end] =           along / 2
					tempList.append(end)
					tempAlong.append(along)
					tempAcross.append(0.0)
					tempHeaders.append(0.0)
					tempNamed.append(None)
					if sourceInside:
						temp = items[itemOf(index[edge._source])].EdgeToVertex(end)
						kind = 1
					else:
						temp = end.EdgeToVertex(items[itemOf(index[edge._destination])])
						kind = 2
				else:
					continue

				isFramed = groupVertex is not None and (
					edge._source is vertexList[groupVertex] or edge._destination is vertexList[groupVertex]
				)
				if isFramed:
					framed.add(temp)

				if edge in edgeLabels and (kind == 0 or depth == 0 or isFramed):
					tempLabels[temp] = edgeLabels[edge]

				tempEdges.append(temp)
				original[temp] = (edge, kind)

			def request(
				vertex: Vertex,
				temp:   Edge,
				ports:  Nullable[dict[Hashable, Port]]
			) -> tuple[Nullable[Port], Hashable]:
				"""
				Nested function returning the port of an edge's end: fixed at a subgroup's end point, else the requested one;
				at a subgroup's box for its vertex, the one requested for the vertex.

				:param vertex: The item's vertex.
				:param temp:   The edge on this level.
				:param ports:  The vertex' named ports by name, or ``None``, if it has none.
				:returns:      A 2-tuple consisting of:

				               * The port, or ``None`` to let the layout choose it.
				               * The name of the named port, or ``None``, if the port isn't a named port.
				"""
				item = vertex._value
				edge = original[temp][0]
				if item is None:
					if depth > 0:
						return None, None

					return Port(inSide if vertex is temp._destination else outSide, offset=borderEnds[vertex]), None
				elif not isinstance(item, tuple):
					return requestPort(vertexList[item], edge, ports)

				leaving = vertex is temp._source
				end =     edge._source if leaving else edge._destination
				if item in groupVertices and vertexList[groupVertices[item]] is end:
					return requestPort(end, edge, namedPorts[groupVertices[item]])

				point =   children[item][9][(edge, leaving)]
				side =    outSide if leaving else inSide
				offset =  point._x if side is PortSide.North or side is PortSide.South else point._y
				return Port(side, offset=offset), None

			# Entry and exit points on this level: the items holding them, in their order.
			tempEntries = list(dict.fromkeys(
				itemIndex[itemOf(number)] for number in entryPoints if inside(vertexList[number])
			))
			tempExits =   list(dict.fromkeys(
				itemIndex[itemOf(number)] for number in exitPoints if inside(vertexList[number])
			))

			boxes, ranks, orders, ports, routes, _ = self._Arrange(
				tempList, tempEdges, tempAlong, tempAcross, tempHeaders, tempNamed, tempLabels, tempEntries, tempExits,
				tempPinned, request, None
			)

			dx = margins[0]
			dy = margins[1]
			resultBoxes:  dict[int, BoundingBox2D[float]]                                                                = {}
			resultRanks:  dict[int, int]                                                                                 = {}
			resultOrders: dict[int, int]                                                                                 = {}
			resultPorts:  dict[int, dict[Hashable, tuple[PortSide, Point2D[float]]]]                                     = {}
			resultRoutes: dict[Edge, _Route]                                                                             = {}
			resultGroups: dict[str, BoundingBox2D[float]]                                                                = {}
			parts:        dict[tuple[Edge, bool], tuple[list[Point2D[float]], PortSide, Hashable, list[Point2D[float]]]] = {}
			ends:         dict[tuple[Edge, bool], Point2D[float]]                                                        = {}
			for number, item in enumerate(itemList):
				box = move(boxes[number], dx, dy)
				if not isinstance(item, tuple):
					resultBoxes[item] =  box
					resultRanks[item] =  ranks[number]
					resultOrders[item] = orders[number]
					resultPorts[item] =  {name: (side, shift(point, dx, dy)) for name, (side, point) in ports[number].items()}
					continue

				# The subgroup's vertex is placed at the subgroup's box; move the subgroup's content into its box.
				if item in groupVertices:
					vertex =               groupVertices[item]
					resultBoxes[vertex] =  box
					resultRanks[vertex] =  ranks[number]
					resultOrders[vertex] = orders[number]
					resultPorts[vertex] =  {
						name: (side, shift(point, dx, dy)) for name, (side, point) in ports[number].items()
						if name not in children[item][10]
					}

				childBoxes, childRanks, childOrders, childPorts, childRoutes, childGroups, childParts = children[item][2:9]
				resultGroups["/".join(item)] = box
				for vertex, childBox in childBoxes.items():
					resultBoxes[vertex] = move(childBox, box._minX, box._minY)

				resultRanks.update(childRanks)
				resultOrders.update(childOrders)
				for vertex, childPoints in childPorts.items():
					resultPorts[vertex] = {
						name: (side, shift(point, box._minX, box._minY)) for name, (side, point) in childPoints.items()
					}

				for path, childBox in childGroups.items():
					resultGroups[path] = move(childBox, box._minX, box._minY)

				for edge, route in childRoutes.items():
					points, isReversed, sourceSide, destinationSide, sourceName, destinationName, junctions, label = route
					resultRoutes[edge] = (
						[shift(point, box._minX, box._minY) for point in points],
						isReversed,
						sourceSide,
						destinationSide,
						sourceName,
						destinationName,
						[shift(point, box._minX, box._minY) for point in junctions],
						None if label is None else (label[0], move(label[1], box._minX, box._minY))
					)

				# The ports of the subgroup's vertex can grow the box to the right and downwards: the edges between the vertex
				# and a member end at the grown box.
				for (edge, end), (side, point) in children[item][10].items():
					if side is PortSide.East:
						border = Point2D(box._maxX, point._y + box._minY)
					elif side is PortSide.South:
						border = Point2D(point._x + box._minX, box._maxY)
					else:
						continue

					resultRoutes[edge][0][0 if end is EdgeEnd.Source else -1] = border

				for key, (points, side, name, junctions) in childParts.items():
					parts[key] = (
						[shift(point, box._minX, box._minY) for point in points],
						side,
						name,
						[shift(point, box._minX, box._minY) for point in junctions]
					)

			# Join each edge's route from the parts inside the subgroups and the part on this level.
			framedRoutes: list[tuple[Edge, int, _Route]] = []
			for temp in tempEdges:
				edge, kind = original[temp]
				points, isReversed, sourceSide, destinationSide, sourceName, destinationName, junctions, label = routes[temp]
				points =    [shift(point, dx, dy) for point in points]
				junctions = [shift(point, dx, dy) for point in junctions]
				label =     None if label is None else (label[0], move(label[1], dx, dy))
				if (edge, True) in parts and kind != 2:
					inner, sourceSide, sourceName, innerJunctions = parts.pop((edge, True))
					points =    inner + points
					junctions = innerJunctions + junctions

				if (edge, False) in parts and kind != 1:
					inner, destinationSide, destinationName, innerJunctions = parts.pop((edge, False))
					points =    points + inner
					junctions = junctions + innerJunctions

				if kind == 0 or depth == 0:
					resultRoutes[edge] = (
						points, isReversed, sourceSide, destinationSide, sourceName, destinationName, junctions, label
					)
				elif temp in framed:
					framedRoutes.append((
						edge,
						kind,
						(points, isReversed, sourceSide, destinationSide, sourceName, destinationName, junctions, label)
					))
				elif kind == 1:
					parts[(edge, True)] = (points, sourceSide, sourceName, junctions)
					ends[(edge, True)] =  points[-1]
				else:
					parts[(edge, False)] = (points, destinationSide, destinationName, junctions)
					ends[(edge, False)] =  points[0]

			labelBoxes =  [route[7][1] for route in routes.values() if route[7] is not None]
			routePoints = [point for route in routes.values() for point in route[0]]
			width =       dx + margins[2] + max(
				[box._maxX for box in boxes + labelBoxes] + [point._x for point in routePoints], default=0.0
			)
			height =      dy + margins[3] + max(
				[box._maxY for box in boxes + labelBoxes] + [point._y for point in routePoints], default=0.0
			)
			if depth > 0:
				width = max(width, labelWidth + 2 * padding)

			# Continue each edge between the group's vertex and a member straight from its end point to the group's border, on
			# the top side to the separator below the header.
			borders: dict[tuple[Edge, EdgeEnd], tuple[PortSide, Point2D[float]]] = {}
			for edge, kind, route in framedRoutes:
				points, isReversed, sourceSide, destinationSide, sourceName, destinationName, junctions, label = route
				side =  inSide if kind == 2 else outSide
				inner = points[0] if kind == 2 else points[-1]
				if side is PortSide.North:
					border = Point2D(inner._x, groupHeaders[level])
				elif side is PortSide.South:
					border = Point2D(inner._x, height)
				elif side is PortSide.West:
					border = Point2D(0.0, inner._y)
				else:
					border = Point2D(width, inner._y)

				if kind == 2:
					borders[(edge, EdgeEnd.Source)] = (side, border)
					resultRoutes[edge] = (
						[border] + points, isReversed, side, destinationSide, None, destinationName, junctions, label
					)
				else:
					borders[(edge, EdgeEnd.Destination)] = (side, border)
					resultRoutes[edge] = (
						points + [border], isReversed, sourceSide, side, sourceName, None, junctions, label
					)

			return (
				width, height, resultBoxes, resultRanks, resultOrders, resultPorts, resultRoutes, resultGroups, parts, ends,
				borders
			)

		width, height, boxes, ranks, orders, ports, routes, groups, _, _, _ = arrange(())
		if hasFrame:
			frame = BoundingBox2D(
				frameMargins[0] - padding,
				frameMargins[1] - padding,
				width - frameMargins[2] + padding,
				height - frameMargins[3] + padding
			)
		else:
			frame = BoundingBox2D(0.0, 0.0, width, height)

		# Continue each edge to a vertex left out straight to its port on the frame, and put the port's label beyond it.
		borderPorts: dict[Edge, tuple[PortSide, Point2D[float], BoundingBox2D[float]]] = {}
		for edge, (_, along, across) in borderLabels.items():
			points, isReversed, sourceSide, destinationSide, sourceName, destinationName, junctions, label = routes[edge]
			leaving =     edge._source in index
			side =        outSide if leaving else inSide
			inner =       points[-1] if leaving else points[0]
			labelWidth =  across if horizontal else along
			labelHeight = along if horizontal else across
			if side is PortSide.North:
				port = Point2D(inner._x, frame._minY)
				box =  BoundingBox2D(
					port._x - labelWidth / 2, port._y - gap - labelHeight, port._x + labelWidth / 2, port._y - gap
				)
			elif side is PortSide.South:
				port = Point2D(inner._x, frame._maxY)
				box =  BoundingBox2D(
					port._x - labelWidth / 2, port._y + gap, port._x + labelWidth / 2, port._y + gap + labelHeight
				)
			elif side is PortSide.West:
				port = Point2D(frame._minX, inner._y)
				box =  BoundingBox2D(
					port._x - gap - labelWidth, port._y - labelHeight / 2, port._x - gap, port._y + labelHeight / 2
				)
			else:
				port = Point2D(frame._maxX, inner._y)
				box =  BoundingBox2D(
					port._x + gap, port._y - labelHeight / 2, port._x + gap + labelWidth, port._y + labelHeight / 2
				)

			routes[edge] = (
				points + [port] if leaving else [port] + points,
				isReversed,
				sourceSide,
				destinationSide,
				sourceName,
				destinationName,
				junctions,
				label
			)
			borderPorts[edge] = (side, port, box)

		for edge, route in routes.items():
			points, isReversed, sourceSide, destinationSide, sourceName, destinationName, junctions, label = route
			routes[edge] = (
				self._Simplify(points), isReversed, sourceSide, destinationSide, sourceName, destinationName, junctions, label
			)

		return (
			[boxes[number] for number in range(len(vertexList))],
			[ranks[number] for number in range(len(vertexList))],
			[orders[number] for number in range(len(vertexList))],
			[ports[number] for number in range(len(vertexList))],
			routes,
			groups,
			{"/".join(path): (vertexList[number], groupHeaders[path]) for path, number in groupVertices.items()},
			borderPorts,
			frame
		)

	@staticmethod
	def _Simplify(points: list[Point2D[float]]) -> list[Point2D[float]]:
		"""
		Return the points of a route joined from parts, without repeated points and points inside a straight line.

		:param points: The points.
		:returns:      The remaining points.
		"""
		result = [points[0]]
		for point in points[1:]:
			last = result[-1]
			if abs(point._x - last._x) < 1e-6 and abs(point._y - last._y) < 1e-6:
				continue

			if len(result) >= 2:
				before = result[-2]
				if (
					(abs(before._x - last._x) < 1e-6 and abs(last._x - point._x) < 1e-6) or
					(abs(before._y - last._y) < 1e-6 and abs(last._y - point._y) < 1e-6)
				):
					result[-1] = point
					continue

			result.append(point)

		return result

	def _ArrangeIntegrated(
		self,
		vertexList:  list[Union[Vertex, EndPoint]],
		edges:       list[Union[Edge, LinkPart]],
		alongSizes:  list[float],
		acrossSizes: list[float],
		headers:     list[float],
		namedPorts:  list[Nullable[dict[Hashable, Port]]],
		edgeLabels:  dict[Union[Edge, LinkPart], tuple[str, float, float]],
		entryPoints: list[int],
		exitPoints:  list[int],
		pinned:      dict[int, bool],
		requestPort: _PortRequest
	) -> tuple[
		list[BoundingBox2D[float]], list[int], list[int], list[dict[Hashable, tuple[PortSide, Point2D[float]]]],
		dict[Union[Edge, LinkPart], _Route], dict[str, BoundingBox2D[float]]
	]:
		"""
		Lay out vertices in their groups, and the edges between them, all at once, starting at ``(0, 0)``.

		Each group gets a number in the order, in which its path first appears, so an enclosing group's number is smaller
		than its subgroups' numbers. The vertices are ranked, ordered and placed together, like without groups, but the
		members of each group stay together in each rank; a group's frame encloses its members in the ranks from its first
		to its last vertex, plus the padding on each side and a line for its label on top. Each edge is routed once, from
		its source to its destination. An end point of a compound vertex' region is outside of all groups.

		:param vertexList:  The vertices, in the graph's order, followed by the end points.
		:param edges:       The edges between them, in the graph's order, followed by the parts of links.
		:param alongSizes:  Size of each box along a rank.
		:param acrossSizes: Size of each box across the ranks.
		:param headers:     Height of each box' header row on the screen, above the ports of its west and east side, or
		                    ``0.0``.
		:param namedPorts:  Named ports of each vertex by name, or ``None``.
		:param edgeLabels:  Text, size along a rank and size across the ranks of each edge's label, by edge.
		:param entryPoints: Indices of the entry points, in their order.
		:param exitPoints:  Indices of the exit points, which go to the last rank.
		:param pinned:      End points (by index), which go into the first (``True``) or last rank (``False``).
		:param requestPort: Function returning the port requested for an edge's end at a vertex, and its name.
		:returns:           A 6-tuple consisting of:

		                    * The box of each vertex.
		                    * The rank of each vertex.
		                    * The order of each vertex.
		                    * The side and position of each vertex' named ports by name.
		                    * The route of each edge.
		                    * The box of each group by path, enclosing groups first.
		:raises TypeError:  If the group function returns neither a :class:`str` nor ``None``.
		"""
		groups:     dict[tuple[str, ...], int] = {}
		groupPaths: list[tuple[int, ...]]      = []
		for number, vertex in enumerate(vertexList):
			path = None if number in pinned else self._group(vertex)
			if path is None:
				groupPaths.append(())
				continue
			elif not isinstance(path, str):
				ex = TypeError("Group function returned no 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(path)}' for vertex {vertex!r}.")
				raise ex

			names = tuple(name for name in path.split("/") if name != "")
			groupPaths.append(tuple(groups.setdefault(names[:depth], len(groups)) for depth in range(1, len(names) + 1)))

		boxes, ranks, orders, ports, routes, frames = self._Arrange(
			vertexList, edges, alongSizes, acrossSizes, headers, namedPorts, edgeLabels, entryPoints, exitPoints, pinned,
			requestPort, groupPaths
		)
		return boxes, ranks, orders, ports, routes, {"/".join(path): frames[number] for path, number in groups.items()}

	@staticmethod
	def _FrameNodes(
		vertexPaths: list[tuple[int, ...]],
		rank:        list[int],
		chains:      list[list[int]]
	) -> tuple[list[tuple[int, ...]], dict[int, tuple[int, int, int]]]:
		"""
		Return the groups of each node of a component, whose groups are laid out integrated, and the ranks of each group.

		A group spans the ranks from its first to its last vertex. A point of a long edge belongs to the innermost group
		holding both of the edge's ends, so the edge leaves its upper end's groups and enters its lower end's groups in the
		channels next to its ends. A rank, which a group spans, but in which it has no node, gets a placeholder node of the
		group, a point without size, so the group's frame is kept free in this rank, too.

		:param vertexPaths: The numbers of each vertex' groups, enclosing groups first.
		:param rank:        The rank of each node: vertices, then points of long edges; placeholder nodes are appended.
		:param chains:      The nodes of each chain, from its first to its last rank.
		:returns:           A 2-tuple consisting of:

		                    * The numbers of each node's groups, enclosing groups first.
		                    * For each group, the first rank, the last rank and the enclosing group's number; ``-1`` for
		                      none.
		"""
		nodePaths = list(vertexPaths) + [()] * (len(rank) - len(vertexPaths))
		low:   dict[int, int]             = {}
		high:  dict[int, int]             = {}
		paths: dict[int, tuple[int, ...]] = {}
		for node, path in enumerate(vertexPaths):
			for depth, group in enumerate(path):
				low[group] =   min(low.get(group, rank[node]), rank[node])
				high[group] =  max(high.get(group, rank[node]), rank[node])
				paths[group] = path[:depth + 1]

		for chain in chains:
			top =    nodePaths[chain[0]]
			bottom = nodePaths[chain[-1]]
			common = 0
			while common < min(len(top), len(bottom)) and top[common] == bottom[common]:
				common += 1

			for node in chain[1:-1]:
				nodePaths[node] = top[:common]

		present = {(group, rank[node]) for node, path in enumerate(nodePaths) for group in path}
		for group in sorted(paths, reverse=True):
			for groupRank in range(low[group], high[group] + 1):
				if (group, groupRank) not in present:
					rank.append(groupRank)
					nodePaths.append(paths[group])
					for enclosing in paths[group]:
						present.add((enclosing, groupRank))

		return nodePaths, {
			group: (low[group], high[group], path[-2] if len(path) > 1 else -1) for group, path in paths.items()
		}

	def _FrameSeparations(
		self,
		ranks:       list[list[int]],
		nodePaths:   list[tuple[int, ...]],
		vertexCount: int,
		leftExtent:  list[float],
		rightExtent: list[float]
	) -> list[tuple[int, int, float]]:
		"""
		Return the smallest distances between the nodes of a component and the borders of its groups' frames.

		Each group's frame has a left and a right border, two variables numbered after the nodes, the same in every rank,
		so the frame is a rectangle. In each rank, the nodes and borders follow each other in order: a node is the padding
		away from the borders of the frames enclosing it, two frames or a frame and a node outside of it keep the spacing
		of two boxes, two nodes the spacing they keep without groups. A node of a rank, which a frame spans, is outside of
		the frame, as the frame's border keeps it off in this rank. As sibling groups have one order in every rank (Sander,
		1996), these distances have no cycle.

		:param ranks:       The nodes of each rank, in order.
		:param nodePaths:   The numbers of each node's groups, enclosing groups first.
		:param vertexCount: Number of nodes, which are vertices; the following ones are points of long edges or placeholder
		                    nodes.
		:param leftExtent:  Size of each node from its center to its left.
		:param rightExtent: Size of each node from its center to its right.
		:returns:           A list containing a 3-tuple for each smallest distance: the number of the left node or border
		                    (tail), the number of the right node or border (head) and the distance.
		"""
		count =   len(leftExtent)
		padding = self._groupPadding
		borders: dict[int, int]               = {}
		lengths: dict[tuple[int, int], float] = {}
		for path in nodePaths:
			for group in path:
				if group not in borders:
					borders[group] = count + 2 * len(borders)

		for rankNodes in ranks:
			previous =     -1
			isNode =       False
			isOpening =    False
			previousPath = ()
			for node in [*rankNodes, -1]:
				path =   () if node < 0 else nodePaths[node]
				common = 0
				while common < min(len(path), len(previousPath)) and path[common] == previousPath[common]:
					common += 1

				pairs = []
				for group in reversed(previousPath[common:]):
					pairs.append((previous, borders[group] + 1, (rightExtent[previous] if isNode else 0.0) + padding))
					previous =  borders[group] + 1
					isNode =    False
					isOpening = False

				for group in path[common:]:
					if previous >= 0:
						if isNode:
							length = rightExtent[previous] + (self._vertexSpacing if previous < vertexCount else self._edgeSpacing)
						elif isOpening:
							length = padding
						else:
							length = self._vertexSpacing

						pairs.append((previous, borders[group], length))

					previous =  borders[group]
					isNode =    False
					isOpening = True

				if node >= 0:
					if previous >= 0:
						if isNode:
							gap =    self._vertexSpacing if previous < vertexCount and node < vertexCount else self._edgeSpacing
							length = rightExtent[previous] + gap + leftExtent[node]
						elif isOpening:
							length = padding + leftExtent[node]
						else:
							length = (self._vertexSpacing if node < vertexCount else self._edgeSpacing) + leftExtent[node]

						pairs.append((previous, node, length))

					previous =  node
					isNode =    True
					isOpening = False

				for tail, head, length in pairs:
					lengths[(tail, head)] = max(lengths.get((tail, head), length), length)

				previousPath = path

		return [(tail, head, length) for (tail, head), length in lengths.items()]

	def _FrameExtents(
		self,
		along:       list[float],
		leftExtent:  list[float],
		rightExtent: list[float],
		nodePaths:   list[tuple[int, ...]]
	) -> dict[int, tuple[float, float]]:
		"""
		Return the smallest and largest coordinate along the ranks of each group's frame: its nodes, plus the padding of
		each frame from the node outwards.

		:param along:       The coordinate of each node's center along its rank.
		:param leftExtent:  Size of each node from its center to its left.
		:param rightExtent: Size of each node from its center to its right.
		:param nodePaths:   The numbers of each node's groups, enclosing groups first.
		:returns:           A dictionary mapping each group's number to a 2-tuple of the smallest and largest coordinate of
		                    its frame.
		"""
		extents: dict[int, tuple[float, float]] = {}
		for node, path in enumerate(nodePaths):
			for depth, group in enumerate(path):
				distance = (len(path) - depth) * self._groupPadding
				low =      along[node] - leftExtent[node] - distance
				high =     along[node] + rightExtent[node] + distance
				if group in extents:
					extents[group] = (min(extents[group][0], low), max(extents[group][1], high))
				else:
					extents[group] = (low, high)

		return extents

	def _FrameRooms(
		self,
		spans:     dict[int, tuple[int, int, int]],
		rankCount: int
	) -> tuple[list[float], list[float], dict[int, int], dict[int, int]]:
		"""
		Return the room each rank needs above it for the frames starting and below it for the frames ending there.

		A frame's border is the padding plus a line for its label above its first rank, and the padding below its last
		rank; an enclosing frame starting or ending in the same rank is that much further out.

		:param spans:     The first rank, the last rank and the enclosing group's number (``-1`` for none) of each group.
		:param rankCount: Number of ranks.
		:returns:         A 4-tuple consisting of:

		                  * The room above each rank.
		                  * The room below each rank.
		                  * Per group, the number of frames from it inwards, which start in its first rank.
		                  * Per group, the number of frames from it inwards, which end in its last rank.
		"""
		header = self._font._size * self._LINE_HEIGHT
		starts = {group: 1 for group in spans}
		ends =   {group: 1 for group in spans}
		for group in sorted(spans, reverse=True):
			first, last, parent = spans[group]
			if parent >= 0:
				if spans[parent][0] == first:
					starts[parent] = max(starts[parent], starts[group] + 1)

				if spans[parent][1] == last:
					ends[parent] = max(ends[parent], ends[group] + 1)

		opening = [0.0] * rankCount
		closing = [0.0] * rankCount
		for group, (first, last, _) in spans.items():
			opening[first] = max(opening[first], starts[group] * (self._groupPadding + header))
			closing[last] =  max(closing[last], ends[group] * self._groupPadding)

		return opening, closing, starts, ends
