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
Ports and edge routes of a layered graph layout.

:class:`RoutingMixin` provides the steps of :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout`, which connect the
edges to the boxes and route them through the channels between the ranks:

* **Ports:** each end of an edge gets a connection point on a side of its box. Without a named port or a
  :class:`~pyTooling.Graph.Layout.Port` requested by the caller, an edge leaves its box on the side facing the later
  ranks and enters it on the side facing the earlier ranks; a reversed edge leaves on the side facing its
  destination. The ports of a side are spread evenly; a box grows, if its ports need more room. Ports, whose order isn't
  given, are sorted by the position of their other end, its port included, so that their lines meet the channel in that
  order (Schulze, Spoenemann and von Hanxleden, 2014). Edges using one named port share its connection point; a named
  port, which no edge uses, takes room on its side, too. A port on a side facing along the rank, or on the side facing
  away from the edge's other end, is connected through a lane beside the box. A line leading around the box takes the
  lane on the side of its other end; if a port on its side has a given order or offset, the lines of the side take the
  lanes with the fewest crossings.
* **Port ranks:** for the crossing reduction, the ends of the edges at a vertex are ranked in the order, in which their
  lines meet the channel in a walk around the box, by their sides, lanes, given orders and offsets; ports, whose order
  the layout chooses, share a rank.
* **Orthogonal routes** (Sander, 2003): between two ranks, a route runs down from its upper end, horizontally on a
  track of the channel, and down into its lower end. Two horizontal lines, which overlap, get different tracks; for each
  such pair, the order causing fewer crossings with the vertical lines is chosen, cycles are broken, and the tracks are
  numbered by the longest path. If two routes or buses would still overlap - their vertical lines mirror each other -
  one of them gets a dogleg: it changes its track on a vertical line in a gap between the channel's vertical lines,
  which few other horizontal lines span, passing the other route's track there. A channel is as high as its tracks
  need. A long edge runs vertically through each rank at its own point.
* **Polyline routes:** a route runs straight from its upper end to its lower end, and vertically through each rank it
  passes; it leaves or enters a box vertically up to the rank's border, where a straight line would cross a thicker box
  or a label beside it, and beside its own label at its start.
* **Buses:** merged edges, which share a port, share the line from it to the track and the track itself; the points,
  where a route branches off its bus, are its junctions. A bus with a dogleg has its part from the shared port on one
  track and its branches on the other; its junctions move to the dogleg. Without merging, each edge leaves a shared
  named port on its own line to its own track, through its own lane, if the port needs one.

All steps work in abstract coordinates: *along* a rank and *across* the ranks, in which the first rank is on top. A
side is named as for :attr:`~pyTooling.Graph.Layout.LayoutDirection.TopToBottom`: north faces the earlier ranks, west
the smaller coordinates along a rank.

.. seealso::

   :mod:`pyTooling.Graph.Layout.Layered`
      |rarr| The layered layout using these steps.
"""
from __future__              import annotations

from bisect                  import bisect_left, bisect_right, insort
from typing                  import Callable, ClassVar, Hashable, Mapping, Optional as Nullable

from pyTooling.Common        import getFullyQualifiedName
from pyTooling.Decorators    import export
from pyTooling.MetaClasses   import ExtendedType
from pyTooling.Graph         import Vertex, Edge
from pyTooling.Graph.Layout  import LayoutDirection, LayoutError, PortSide, Port


_Connections = tuple[
	list[PortSide], list[Hashable], list[Hashable], dict[Hashable, list[int]], dict[Hashable, list[int]],
	dict[tuple[int, PortSide], list[Hashable]], dict[Hashable, PortSide], dict[Hashable, int],
	list[dict[Hashable, Hashable]], dict[Hashable, float], list[int]
]
"""
The connections of the chains' ends to the boxes: an 11-tuple consisting of:

* For each end, its abstract side.
* For each end, the key of its line leaving the box.
* For each end, the key of its connection point.
* A dictionary of the connection points:

  * Key: the key of the connection point.
  * Value: the ends connected there; empty for a named port, which no end uses.

* A dictionary of the lines leaving the boxes:

  * Key: the key of the line.
  * Value: the ends sharing the line.

* A dictionary of the sides, at which lines leave a box:

  * Key: a 2-tuple consisting of:

    * The number of the node.
    * The abstract side of its box.

  * Value: the keys of the lines leaving the box there.

* A dictionary of the lines on the west and east side, which lead through a lane beside the box:

  * Key: the key of the line.
  * Value: the abstract side of the box, on which the lane is.

* A dictionary of the nodes, to which the lines lead:

  * Key: the key of the line.
  * Value: the number of the node at the other end of the line's first segment.

* For each vertex, a dictionary of its named ports; empty, if it has none:

  * Key: the name of the port.
  * Value: the key of its connection point.

* A dictionary of the room, which the named ports with an offset and a label need up to the end of their side:

  * Key: the key of the connection point.
  * Value: half the size of the label along the side plus the padding.

* For each end, the number of the next node of its chain; it can differ among the ends sharing a line.

The key of a connection point is a tuple. It starts with these four elements:

* The number of the node.
* The abstract side of the box.
* The order given by the port, or ``None``.
* The offset given by the port, or ``None``.

The elements behind them distinguish connection points of the same side, order and offset:

* At a named port: ``None`` and the name of the port.
* At no named port, with merging: ``True`` for the ends at the source of their edges, otherwise ``False``.
* At no named port, without merging: the same, and the number of the end, so each end has a connection point of its own.

The key of a line depends on merging:

* With merging, it's a 3-tuple consisting of:

  * The key of the connection point.
  * ``True``, if the line leaves the box towards the later ranks, ``False`` for the earlier ranks.
  * ``True`` for the ends at the source of their edges, otherwise ``False``.

* Without merging at a named port, it's a 2-tuple consisting of:

  * The key of the connection point.
  * The number of the end.

* Without merging at no named port, it's the key of the connection point.
"""


@export
class RoutingMixin(
	metaclass=ExtendedType,
	mixin=True,
	expects=(
		"_direction", "_edgeSpacing", "_channelMargin", "_arrowLength", "_portMarkerLength", "_portSpacing", "_mergeEdges",
		"_port", "_ports", "_edgePort", "_padding", "_BreakCycles", "_TextSize"
	)
):
	"""
	A mixin providing the ports and edge routes of a layered layout.

	The host provides the settings ``_direction``, ``_edgeSpacing``, ``_channelMargin``, ``_arrowLength``,
	``_portMarkerLength``, ``_portSpacing``, ``_mergeEdges`` and ``_padding``, the functions ``_port``, ``_ports`` and
	``_edgePort`` requesting ports, the cycle breaking ``_BreakCycles``, which orders the tracks of a channel, and
	``_TextSize``, which measures the ports' labels.
	"""

	_ABSTRACT_SIDES: ClassVar[dict[LayoutDirection, dict[PortSide, PortSide]]] = {
		LayoutDirection.TopToBottom: {
			PortSide.North: PortSide.North,
			PortSide.East:  PortSide.East,
			PortSide.South: PortSide.South,
			PortSide.West:  PortSide.West
		},
		LayoutDirection.BottomToTop: {
			PortSide.North: PortSide.South,
			PortSide.East:  PortSide.East,
			PortSide.South: PortSide.North,
			PortSide.West:  PortSide.West
		},
		LayoutDirection.LeftToRight: {
			PortSide.North: PortSide.West,
			PortSide.East:  PortSide.South,
			PortSide.South: PortSide.East,
			PortSide.West:  PortSide.North
		},
		LayoutDirection.RightToLeft: {
			PortSide.North: PortSide.West,
			PortSide.East:  PortSide.North,
			PortSide.South: PortSide.East,
			PortSide.West:  PortSide.South
		}
	}  #: The abstract side of each side of a box, by layout direction.
	_WALK:          ClassVar[dict[tuple[bool, PortSide], int]] = {
		(True, PortSide.North):  -1,
		(True, PortSide.West):   1,
		(True, PortSide.South):  1,
		(True, PortSide.East):   -1,
		(False, PortSide.South): -1,
		(False, PortSide.West):  -1,
		(False, PortSide.North): 1,
		(False, PortSide.East):  1
	}  #: Walk direction around a box, by line direction (``True``: downwards) and side; ``1`` from the first corner.
	_LANES:         ClassVar[dict[Nullable[PortSide], int]] = {
		PortSide.West: 0,
		None:          1,
		PortSide.East: 2
	}  #: Place of a line on the north or south side by its lane; ``None``: it leads straight into the channel.
	_LANE_PASSES:    ClassVar[int] = 2     #: Largest number of passes choosing the lanes of the lines around the boxes.
	_CRITICAL:       ClassVar[int] = 1000  #: Cost of a track order, in which vertical lines overlap or run close.

	def _NamedPorts(self, vertex: Vertex) -> Nullable[dict[Hashable, Port]]:
		"""
		Return the named ports of a vertex, which the ports function gives.

		:param vertex:      The vertex.
		:returns:           The named ports by name, or ``None``, if the vertex has no named ports.
		:raises TypeError:  If the ports function returns no :class:`~typing.Mapping`.
		:raises ValueError: If the ports function returns a port named ``None``.
		:raises TypeError:  If the ports function returns a port, which is no :class:`~pyTooling.Graph.Layout.Port`.
		"""
		if self._ports is None:
			return None

		ports = self._ports(vertex)
		if ports is None:
			return None
		elif not isinstance(ports, Mapping):
			ex = TypeError("Ports function returned no 'Mapping'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(ports)}' for vertex {vertex!r}.")
			raise ex

		for name, port in ports.items():
			if name is None:
				ex = ValueError("Ports function returned a port named None.")
				ex.add_note(f"Got vertex {vertex!r}.")
				raise ex
			elif not isinstance(port, Port):
				ex = TypeError("Ports function returned a port, which is no 'Port'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(port)}' for port {name!r} of vertex {vertex!r}.")
				raise ex

		return dict(ports)

	def _RequestPort(
		self,
		vertex: Vertex,
		edge:   Edge,
		ports:  Nullable[dict[Hashable, Port]]
	) -> tuple[Nullable[Port], Hashable]:
		"""
		Return the port requested for the end of an edge at a vertex, and its name, if it is a named port.

		A name returned by the edge port function wins over a port returned by the port function.

		:param vertex:       The vertex at the edge's end.
		:param edge:         The edge.
		:param ports:        The vertex' named ports by name, or ``None``, if it has none.
		:returns:            A 2-tuple consisting of:

		                     * The requested port, or ``None`` to let the layout choose it.
		                     * The name of the named port, or ``None``, if the port isn't a named port.
		:raises TypeError:   If the edge port function returns a name, which isn't hashable.
		:raises LayoutError: If the edge port function returns a name, which isn't a named port of the vertex.
		:raises TypeError:   If the port function returns no :class:`~pyTooling.Graph.Layout.Port`.
		:raises LayoutError: If the port function returns a port with a label. |br|
		                     Return a port with a label from the ports function as a named port.
		"""
		if self._edgePort is not None and (name := self._edgePort(vertex, edge)) is not None:
			if not isinstance(name, Hashable):
				ex = TypeError("Edge port function returned a name, which isn't hashable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(name)}' for vertex {vertex!r}.")
				raise ex
			elif ports is None:
				ex = LayoutError("Edge port function returned an unknown port name.")
				ex.add_note(f"Got name {name!r} for vertex {vertex!r}.")
				ex.add_note("Vertex has no named ports.")
				raise ex

			try:
				return ports[name], name
			except KeyError as cause:
				ex = LayoutError("Edge port function returned an unknown port name.")
				ex.add_note(f"Got name {name!r} for vertex {vertex!r}.")
				ex.add_note(f"Known names: {', '.join(repr(known) for known in ports)}.")
				raise ex from cause

		if self._port is None:
			return None, None

		port = self._port(vertex, edge)
		if port is None:
			return None, None
		elif not isinstance(port, Port):
			ex = TypeError("Port function returned no 'Port'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(port)}' for vertex {vertex!r}.")
			raise ex
		elif port._label is not None:
			ex = LayoutError("Port function returned a port with a label.")
			ex.add_note(f"Got {port!r} for vertex {vertex!r}.")
			ex.add_note("Return a port with a label from the ports function as a named port.")
			raise ex

		return port, None

	@staticmethod
	def _PortPoint(
		side:     PortSide,
		position: float,
		along:    float,
		across:   float,
		size:     float,
		depth:    float
	) -> tuple[float, float]:
		"""
		Return the point of a port on the border of its box, in abstract coordinates.

		:param side:     The abstract side of the port.
		:param position: The position of the port relative to the box' center, along the rank on the north and south side,
		                 across the ranks on the west and east side.
		:param along:    The coordinate of the box' center along its rank.
		:param across:   The coordinate of the box' center across the ranks.
		:param size:     The size of the box along its rank.
		:param depth:    The size of the box across the ranks.
		:returns:        A 2-tuple consisting of:

		                 * The coordinate along the rank.
		                 * The coordinate across the ranks.
		"""
		if side is PortSide.North or side is PortSide.South:
			return along + position, across + (depth / 2 if side is PortSide.South else -depth / 2)

		return along + (size / 2 if side is PortSide.East else -size / 2), across + position

	def _ConnectPorts(
		self,
		chains:   list[list[int]],
		requests: list[Nullable[Port]],
		names:    list[Hashable],
		sources:  list[bool],
		named:    list[Nullable[dict[Hashable, Port]]]
	) -> _Connections:
		"""
		Connect each end of a chain to a connection point on a side of its box, and to a line leaving the box there.

		The ends of chain ``n`` are numbered ``2 * n`` (at its first node, leaving towards the later ranks) and
		``2 * n + 1`` (at its last node, entering from the earlier ranks). A key names a connection point: a named port is
		one connection point, shared by all ends using it, as are the ends of merged edges. A line leaves the box at a
		connection point: without merging, each end of a named port leaves it on its own line; with merging, only the ends
		of one direction share a line: of the same edge direction (leaving or entering the vertex) and the same chain
		direction (towards the later or from the earlier ranks). A named port, which no end uses, is a connection point
		without ends.

		:param chains:   The nodes of each chain, from its first to its last rank.
		:param requests: The port the caller requests for each end, or ``None``.
		:param names:    For each end, the name of its named port, or ``None``.
		:param sources:  For each end, if it is at the source of its edge (else at its destination).
		:param named:    For each vertex, its named ports by name, or ``None``.
		:returns:        An 11-tuple of the connections of the ends to the boxes, as described at :data:`_Connections`.
		"""
		toAbstract = self._ABSTRACT_SIDES[self._direction]
		endCount =   2 * len(chains)

		endSide:   list[PortSide]                             = [PortSide.South] * endCount
		endKey:    list[Hashable]                             = [None] * endCount
		endPoint:  list[Hashable]                             = [None] * endCount
		points:    dict[Hashable, list[int]]                  = {}
		slots:     dict[Hashable, list[int]]                  = {}
		lines:     dict[tuple[int, PortSide], list[Hashable]] = {}
		lane:      dict[Hashable, PortSide]                   = {}
		other:     dict[Hashable, int]                        = {}
		namedKeys: list[dict[Hashable, Hashable]]             = []
		rooms:     dict[Hashable, float]                      = {}
		nextNodes: list[int]                                  = [0] * endCount
		for node, ports in enumerate(named):
			keys = {}
			if ports is not None:
				for name, port in ports.items():
					keys[name] =  key = (node, toAbstract[port._side], port._order, port._offset, None, name)
					points[key] = []
					if port._offset is not None and port._label is not None:
						labelWidth, labelHeight = self._TextSize(port._label)
						isAlongX =                port._side is PortSide.North or port._side is PortSide.South
						rooms[key] =              (labelWidth if isAlongX else labelHeight) / 2 + self._padding

			namedKeys.append(keys)

		for chainNumber, chain in enumerate(chains):
			for end in (2 * chainNumber, 2 * chainNumber + 1):
				atTop = end % 2 == 0
				node =  chain[0] if atTop else chain[-1]
				port =  requests[end]
				if port is None:
					side =   PortSide.South if atTop else PortSide.North
					order =  None
					offset = None
				else:
					side =   toAbstract[port._side]
					order =  port._order
					offset = port._offset

				if names[end] is not None:
					key: Hashable = namedKeys[node][names[end]]
				elif self._mergeEdges:
					key = (node, side, order, offset, sources[end])
				else:
					key = (node, side, order, offset, sources[end], end)

				if self._mergeEdges:
					line: Hashable = (key, atTop, sources[end])
				elif names[end] is None:
					line = key
				else:
					line = (key, end)

				endSide[end] =   side
				endKey[end] =    line
				endPoint[end] =  key
				nextNodes[end] = chain[1] if atTop else chain[-2]
				if line not in other:
					slots[line] = []
					lines.setdefault((node, side), []).append(line)
					other[line] = chain[1] if atTop else chain[-2]
					if side is PortSide.West or side is PortSide.East:
						lane[line] = side

				points.setdefault(key, []).append(end)
				slots[line].append(end)

		return endSide, endKey, endPoint, points, slots, lines, lane, other, namedKeys, rooms, nextNodes

	def _GrowBoxes(
		self,
		sides:    dict[tuple[int, PortSide], list[Hashable]],
		rooms:    dict[Hashable, float],
		sizes:    list[float],
		depths:   list[float],
		reserves: list[float]
	) -> dict[tuple[int, PortSide], float]:
		"""
		Grow the boxes, until each side has the length its connection points need.

		Connection points spread evenly need the port spacing between two of them and up to the ends of the side. An offset
		beyond the side needs the offset plus the room of the connection point up to the end of the side: the port spacing,
		or half its label plus the padding, whichever is larger, so its label is beside it. An offset on the side needs only
		half the label plus the padding up to the end of the side; without a label, it doesn't grow the box.

		:param sides:    The connection points of each side of a node.
		:param rooms:    The room of the connection points with a label up to the end of their side.
		:param sizes:    The size of each vertex' box along its rank, grown in place.
		:param depths:   The size of each vertex' box across the ranks, grown in place.
		:param reserves: The height of each vertex' header row, above the ports of its west and east side on the screen,
		                 or ``0.0``; no connection point is spread there, and their offsets count from the separator.
		:returns:        The length of each side, on which its connection points are placed: the length of the grown box'
		                 side, if one of them has an offset or an offset grew the box, else a part of it in its middle.
		"""
		lengths: dict[tuple[int, PortSide], float] = {}
		for (node, side), keys in sides.items():
			alongRank =  side is PortSide.North or side is PortSide.South
			boxLengths = sizes if alongRank else depths
			if len(keys) > 1 and any(key[3] is None for key in keys):
				reserve =          reserves[node] if alongRank is self._direction.IsHorizontal else 0.0
				boxLengths[node] = max(boxLengths[node], reserve + (len(keys) + 1) * self._portSpacing)

			lengths[(node, side)] = boxLengths[node]

		needs: dict[tuple[int, bool], float] = {}
		for (node, side), keys in sides.items():
			alongRank = side is PortSide.North or side is PortSide.South
			reserve =   reserves[node] if alongRank is self._direction.IsHorizontal else 0.0
			length =    sizes[node] if alongRank else depths[node]
			for key in keys:
				if key[3] is None:
					continue

				position = reserve + key[3]
				room =     rooms.get(key, 0.0)
				if position > length + 1e-6:
					room = max(self._portSpacing, room)
				elif position + room <= length + 1e-6:
					continue

				needs[(node, alongRank)] = max(needs.get((node, alongRank), 0.0), position + room)

		for (node, alongRank), need in needs.items():
			if alongRank:
				sizes[node] = need
			else:
				depths[node] = need

		for (node, side), keys in sides.items():
			alongRank = side is PortSide.North or side is PortSide.South
			if (node, alongRank) in needs or any(key[3] is not None for key in keys):
				lengths[(node, side)] = sizes[node] if alongRank else depths[node]

		return lengths

	def _SpreadRange(self, length: float, reserve: float) -> tuple[float, float]:
		"""
		Return the part of a side of a box, on which connection points are spread: the side without a header row's end.

		A header row is at the box' top on the screen, so it takes the upper end of the box' west and east side on the
		screen: of an abstract side across the ranks for a vertical layout direction, along the rank for a horizontal one.
		That end is the side's end with the larger coordinate for :attr:`LayoutDirection.BottomToTop
		<pyTooling.Graph.Layout.LayoutDirection.BottomToTop>`, else the one with the smaller coordinate.

		:param length:  Length of the side.
		:param reserve: Height of the box' header row, if the side is the box' west or east side on the screen, or ``0.0``.
		:returns:       A 2-tuple consisting of:

		                * The smallest position, relative to the side's center.
		                * The largest position, relative to the side's center.
		"""
		if reserve == 0:
			return -length / 2, length / 2
		elif self._direction is LayoutDirection.BottomToTop:
			return -length / 2, length / 2 - reserve

		return -length / 2 + reserve, length / 2

	@staticmethod
	def _ApplyOrders(keys: list[Hashable], flipped: bool) -> list[Hashable]:
		"""
		Return the connection points of a side of a box, those with a given order in this order.

		The connection points with a given order swap their places among each other; the others keep theirs. Connection
		points of equal order keep their sequence.

		:param keys:    The connection points in the sequence, in which their lines meet the channel.
		:param flipped: If ``True``, the side's first corner on the screen is its end with the larger coordinate.
		:returns:       The connection points, by their position on the side.
		"""
		ordered = iter(sorted(
			(key for key in keys if key[2] is not None), key=lambda key: -key[2] if flipped else key[2]
		))
		return [key if key[2] is None else next(ordered) for key in keys]

	@staticmethod
	def _SpreadPositions(count: int, fixed: list[float], low: float, high: float) -> list[float]:
		"""
		Return the positions of the connection points spread evenly on a part of a side of a box, between the fixed ones.

		The fixed connection points divide the part into gaps. Each spread connection point in turn goes into the gap, in
		which it leaves the largest distance to its neighbours; the connection points of a gap are spread evenly in it. So
		the spread connection points keep their order, and, without fixed ones, divide the part into equal parts. A fixed
		connection point outside the part divides no gap.

		:param count: Number of connection points spread evenly.
		:param fixed: Positions of the fixed connection points, relative to the side's center.
		:param low:   Smallest position of the part, relative to the side's center.
		:param high:  Largest position of the part, relative to the side's center.
		:returns:     The position of each spread connection point, relative to the side's center, in their order.
		"""
		bounds = [low] + sorted(position for position in fixed if low <= position <= high) + [high]
		counts = [0] * (len(bounds) - 1)
		for _ in range(count):
			gap = max(range(len(counts)), key=lambda number: (bounds[number + 1] - bounds[number]) / (counts[number] + 2))
			counts[gap] += 1

		positions = []
		for number, gapCount in enumerate(counts):
			start = bounds[number]
			width = bounds[number + 1] - start
			for slot in range(1, gapCount + 1):
				positions.append(start + width * slot / (gapCount + 1))

		return positions

	def _RankPorts(
		self,
		chains:      list[list[int]],
		connections: _Connections,
		sizes:       list[float],
		depths:      list[float],
		reserves:    list[float]
	) -> tuple[list[float], list[float]]:
		"""
		Rank the ends of each node by the order, in which their lines meet the channel, for the crossing reduction.

		The lines leaving a box towards the later ranks meet the channel below it in the order of a walk counterclockwise
		around the box, which starts in the middle of its north side: the lines leading around the box on the west, the
		west side from top to bottom, the south side from west to east, the east side from bottom to top, and the lines
		leading around the box on the east. The lines entering a box from the earlier ranks meet the channel above it in
		the order of a clockwise walk, which starts in the middle of its south side. A connection point's position on its
		side follows from its given order or offset; connection points, which the layout orders, share their mean position.
		An end, whose line leads around the box, gets a rank on each side, as its lane is chosen after the crossing
		reduction.

		The rank of an end is a fraction of the node's position in its rank, between ``-0.5`` (first) and ``0.5`` (last),
		``0`` for a node, whose ends all have the same rank (node-relative rank of Schulze, Spoenemann and von Hanxleden).

		:param chains:      The nodes of each chain, from its first to its last rank.
		:param connections: The connections of the chains' ends to the boxes.
		:param sizes:       The size of each vertex' box along its rank.
		:param depths:      The size of each vertex' box across the ranks.
		:param reserves:    The height of each vertex' header row, above the ports of its west and east side on the screen,
		                    or ``0.0``; their offsets count from the separator.
		:returns:           A 2-tuple consisting of:

		                    * For each end, its rank, if its line leads around the box on the west.
		                    * For each end, its rank, if its line leads around the box on the east. It equals the first one,
		                      if the line doesn't lead around the box.
		"""
		endSide, _, endPoint, points, _, _, _, _, _, rooms, _ = connections
		flipped =  self._direction is LayoutDirection.BottomToTop or self._direction is LayoutDirection.RightToLeft
		endCount = len(endSide)

		# Positions of the connection points on their sides, as far as the layout doesn't choose them.
		sides: dict[tuple[int, PortSide], list[Hashable]] = {}
		for key in points:
			sides.setdefault((key[0], key[1]), []).append(key)

		lengths = self._GrowBoxes(sides, rooms, list(sizes), list(depths), reserves)
		estimate: dict[Hashable, float] = {}
		for (node, side), keys in sides.items():
			alongRank = side is PortSide.North or side is PortSide.South
			groups =    {
				key: 1 if alongRank or len(points[key]) == 0 or points[key][0] % 2 == 0 else 0 for key in keys
			}
			ordered =   self._ApplyOrders(
				sorted(keys, key=lambda key: (groups[key], 0 if key[2] is not None else 1)), flipped and not alongRank
			)
			spread =  [key for key in ordered if key[3] is None]
			fixed =   [key for key in ordered if key[3] is not None]
			reserve = reserves[node] if alongRank is self._direction.IsHorizontal else 0.0
			length =  lengths[(node, side)]
			for key in fixed:
				offset =        reserve + key[3]
				estimate[key] = length / 2 - offset if flipped and not alongRank else -length / 2 + offset

			positions = self._SpreadPositions(
				len(spread), [estimate[key] for key in fixed], *self._SpreadRange(length, reserve)
			)
			start =     0
			while start < len(spread):
				stop = start + 1
				if spread[start][2] is None:
					while stop < len(spread) and spread[stop][2] is None and groups[spread[stop]] == groups[spread[start]]:
						stop += 1

				value = sum(positions[start:stop]) / (stop - start)
				for key in spread[start:stop]:
					estimate[key] = value

				start = stop

		# Ranks: the order of a walk around the box, the lines around the box on the west first, on the east last.
		ends: dict[tuple[int, bool], list[int]] = {}
		for end in range(endCount):
			atTop = end % 2 == 0
			ends.setdefault((chains[end // 2][0] if atTop else chains[end // 2][-1], atTop), []).append(end)

		westRanks: list[float] = [0.0] * endCount
		eastRanks: list[float] = [0.0] * endCount
		for (node, atTop), nodeEnds in ends.items():
			away =  PortSide.North if atTop else PortSide.South
			walks = {}
			for end in nodeEnds:
				side =  endSide[end]
				value = self._WALK[(atTop, side)] * estimate[endPoint[end]]
				if side is away:
					walks[end] = ((0, value), (4, value))
				elif side is PortSide.West:
					walks[end] = ((1, value), (1, value))
				elif side is PortSide.East:
					walks[end] = ((3, value), (3, value))
				else:
					walks[end] = ((2, value), (2, value))

			ranked = sorted({walk for pair in walks.values() for walk in pair})
			number = {walk: (index + 1) / (len(ranked) + 1) - 0.5 for index, walk in enumerate(ranked)}
			for end, (west, east) in walks.items():
				westRanks[end] = number[west]
				eastRanks[end] = number[east]

		return westRanks, eastRanks

	def _AssignPorts(
		self,
		connections:  _Connections,
		sources:      list[bool],
		westRanks:    list[float],
		eastRanks:    list[float],
		ranks:        list[list[int]],
		rankOf:       list[int],
		position:     list[int],
		sizes:        list[float],
		depths:       list[float],
		westLoopRoom: list[float],
		eastLoopRoom: list[float],
		reserves:     list[float]
	) -> tuple[
		list[PortSide], list[float], list[float], list[float], list[Hashable], list[float], list[float],
		list[dict[Hashable, tuple[PortSide, float]]]
	]:
		"""
		Place the connection points of the chains' ends on the sides of their boxes, and the named ports.

		A box grows, if the ports of a side need more room than it has; a port on the west or east side, or on the side
		facing away from the chain, gets a lane beside the box, which reserves room along the rank. A named port, which no
		end uses, takes room on its side, too. The connection points, whose order isn't given, are sorted by the position
		of their line's other end, its port included, in the order, in which their lines meet the channel.

		:param connections:  The connections of the chains' ends to the boxes.
		:param sources:      For each end, if it is at the source of its edge (else at its destination).
		:param westRanks:    For each end, its rank among the ends of its node, if its line leads around the box on the
		                     west.
		:param eastRanks:    For each end, its rank among the ends of its node, if its line leads around the box on the
		                     east.
		:param ranks:        The nodes of each rank, in order.
		:param rankOf:       The rank of each node.
		:param position:     The index of each node in its rank.
		:param sizes:        The size of each vertex' box along its rank, grown in place.
		:param depths:       The size of each vertex' box across the ranks, grown in place.
		:param westLoopRoom: For each vertex, the room of its self-loops and their labels on its west side.
		:param eastLoopRoom: For each vertex, the room of its self-loops and their labels on its east side.
		:param reserves:     The height of each vertex' header row, above the ports of its west and east side on the screen,
		                     or ``0.0``; no port is spread there, and their offsets count from the separator.
		:returns:            An 8-tuple consisting of:

		                     * For each end, its abstract side.
		                     * For each end, its position relative to the box' center: along the rank on the north and south
		                       side, across the ranks on the west and east side.
		                     * For each end, the offset along the rank, at which the route meets the channel, relative to
		                       the box' center.
		                     * For each end, the distance of the line leading around the box from the box' border; ``0`` for
		                       other lines.
		                     * For each end, the key of its line leaving the box.
		                     * For each vertex, the room its lanes need on its west side.
		                     * For each vertex, the room its lanes need on its east side.
		                     * For each vertex, the abstract side and position of each named port by name.
		"""
		endSide, endKey, _, points, slots, lines, lane, other, namedKeys, rooms, _ = connections
		flipped =     self._direction is LayoutDirection.BottomToTop or self._direction is LayoutDirection.RightToLeft
		vertexCount = len(sizes)
		endCount =    len(endSide)

		endPosition: list[float]           = [0.0] * endCount
		endEntry:    list[float]           = [0.0] * endCount
		endAround:   list[float]           = [0.0] * endCount
		lowRoom:     list[float]           = [0.0] * vertexCount
		highRoom:    list[float]           = [0.0] * vertexCount
		keyValue:    dict[Hashable, float] = {}

		def relative(node: int, portRank: float = 0.0) -> float:
			"""
			Nested function returning the position of a node in its rank, from ``0`` (first) to ``1`` (last).

			:param node:     The node.
			:param portRank: Optional, the rank of a port among the node's ends, added to the node's position. Default:
			                 ``0.0``.
			:returns:        The relative position.
			"""
			rank = ranks[rankOf[node]]
			return (position[node] + portRank) / (len(rank) - 1) if len(rank) > 1 else 0.5 + portRank

		# Lanes of the lines leading around the box: on the side of the line's other end.
		lane = dict(lane)
		for (node, side), nodeLines in lines.items():
			if side is PortSide.North or side is PortSide.South:
				for line in nodeLines:
					if (slots[line][0] % 2 == 0) is (side is PortSide.North):
						lane[line] = PortSide.West if relative(other[line]) < relative(node) else PortSide.East

		# Order the connection points of each side: on the north and south side, those with a lane on the west first, those
		# with a lane on the east last; on the west and east side, those towards the earlier ranks first.
		sides: dict[tuple[int, PortSide], list[Hashable]] = {}
		for key in points:
			sides.setdefault((key[0], key[1]), []).append(key)

		def sortKey(key: Hashable) -> tuple[int, int, float, int]:
			"""
			Nested function returning the sort key of a connection point on its side.

			:param key: The connection point.
			:returns:   A 4-tuple consisting of:

			            * The group, decided by the line of the first end.
			            * ``0``, if an order is given, otherwise ``1``.
			            * The position of the other end.
			            * The number of the first end. A named port, which no end uses, sorts as an end after all others.
			"""
			node, side, order, _, _ = key[:5]
			end =  points[key][0] if len(points[key]) > 0 else endCount
			line = endKey[end] if end < endCount else None
			if side is PortSide.West or side is PortSide.East:
				group = 0 if end % 2 == 1 else 1
			elif line in lane:
				group = 0 if lane[line] is PortSide.West else 2
			else:
				group = 1

			if line in other:
				opposite = end ^ 1
				portRank = 0.0
				if other[line] < vertexCount:
					portRank = eastRanks[opposite] if lane.get(endKey[opposite], None) is PortSide.East else westRanks[opposite]

				nearby = self._WALK[(end % 2 == 0, side)] * relative(other[line], portRank)
			else:
				nearby = 0.5

			return group, 0 if order is not None else 1, nearby, end

		lengths = self._GrowBoxes(sides, rooms, sizes, depths, reserves)
		for (node, side), keys in sides.items():
			alongRank = side is PortSide.North or side is PortSide.South
			ordered =   self._ApplyOrders(sorted(keys, key=sortKey), flipped and not alongRank)
			spread =    [key for key in ordered if key[3] is None]
			fixed =     [key for key in ordered if key[3] is not None]
			reserve =   reserves[node] if alongRank is self._direction.IsHorizontal else 0.0
			length =    lengths[(node, side)]
			for key in fixed:
				value = -length / 2 + reserve + key[3]
				if flipped and (side is PortSide.West or side is PortSide.East):
					value = -value

				keyValue[key] = value
				for end in points[key]:
					endPosition[end] = value

			low, high = self._SpreadRange(length, reserve)
			for key, value in zip(spread, self._SpreadPositions(len(spread), [keyValue[key] for key in fixed], low, high)):
				keyValue[key] = value
				for end in points[key]:
					endPosition[end] = value

		# Lanes of the lines leading around the box from sides with ports of a given order or offset; chosen again, if one
		# changed, as they depend on the lanes at the lines' other ends.
		for _ in range(self._LANE_PASSES):
			if not self._ChooseLanes(connections, lane, endPosition, westRanks, eastRanks, position, sizes, relative):
				break

		# Ports leading around the box: the nearer to the lane's side, the nearer its line to the box; behind the room of an
		# arrowhead, if an edge enters the box at one of their ports. If a given order or offset makes such a line pass
		# another port of its side, the lines of both lanes have different distances, behind the arrowheads of all ports of
		# the side.
		for (node, side), nodeLines in lines.items():
			if side is PortSide.West or side is PortSide.East or not any(line in lane for line in nodeLines):
				continue

			west = [line for line in nodeLines if lane.get(line, None) is PortSide.West]
			east = [line for line in nodeLines if lane.get(line, None) is PortSide.East]
			west.sort(key=lambda line: endPosition[slots[line][0]])
			east.sort(key=lambda line: endPosition[slots[line][0]], reverse=True)
			lanes =   sorted((endPosition[slots[line][0]], self._LANES[lane.get(line, None)]) for line in nodeLines)
			entries = {endPosition[slots[line][0]] for line in nodeLines if any(not sources[end] for end in slots[line])}
			if any(first[1] > second[1] for first, second in zip(lanes, lanes[1:])):
				bundles = ((west + east, entries), )
			else:
				bundles = (
					(west, entries.intersection(endPosition[slots[line][0]] for line in west)),
					(east, entries.intersection(endPosition[slots[line][0]] for line in east))
				)

			for bundle, passed in bundles:
				arrow = self._arrowLength if len(passed) > 0 else 0.0
				for number, line in enumerate(bundle, start=1):
					for end in slots[line]:
						endAround[end] = (
							self._portMarkerLength + arrow + self._channelMargin * number / (len(bundle) + 1)
						)

		# Lanes beside the box: first the ports of the west and east side, the one nearest to the channel innermost, then
		# the ports leading around the box. The innermost lane is portMarkerLength + max(edgeSpacing, arrowLength) from the
		# box, the others edgeSpacing apart; the lanes follow the self-loops.
		innermost = self._portMarkerLength + max(self._edgeSpacing, self._arrowLength)
		for node in range(vertexCount):
			for laneSide in (PortSide.West, PortSide.East):
				direct = [key for key in lines.get((node, laneSide), ()) if key in lane]
				down =   sorted((key for key in direct if slots[key][0] % 2 == 0), key=lambda key: -endPosition[slots[key][0]])
				up =     sorted((key for key in direct if slots[key][0] % 2 == 1), key=lambda key: endPosition[slots[key][0]])

				loopWidth = eastLoopRoom[node] if laneSide is PortSide.East else westLoopRoom[node]
				if loopWidth == 0:
					nearest = sizes[node] / 2 + innermost
				else:
					nearest = sizes[node] / 2 + loopWidth + self._edgeSpacing

				for number, key in enumerate(down + up):
					distance = nearest + number * self._edgeSpacing
					for end in slots[key]:
						endEntry[end] = distance if laneSide is PortSide.East else -distance

				around = [
					key for side in (PortSide.North, PortSide.South) for key in lines.get((node, side), ())
					if lane.get(key, None) is laneSide
				]
				around.sort(key=lambda key: endAround[slots[key][0]])
				for number, key in enumerate(around, start=len(down) + len(up)):
					distance = nearest + number * self._edgeSpacing
					for end in slots[key]:
						endEntry[end] = distance if laneSide is PortSide.East else -distance

				laneCount = len(down) + len(up) + len(around)
				if laneCount == 0:
					room = 0.0
				elif loopWidth == 0:
					room = innermost + (laneCount - 1) * self._edgeSpacing
				else:
					room = laneCount * self._edgeSpacing

				if laneSide is PortSide.East:
					highRoom[node] = room
				else:
					lowRoom[node] = room

		for key, ends in slots.items():
			if key not in lane:
				for end in ends:
					endEntry[end] = endPosition[end]

		namedPositions = [{name: (key[1], keyValue[key]) for name, key in keys.items()} for keys in namedKeys]
		return endSide, endPosition, endEntry, endAround, endKey, lowRoom, highRoom, namedPositions

	def _ChooseLanes(
		self,
		connections: _Connections,
		lane:        dict[Hashable, PortSide],
		endPosition: list[float],
		westRanks:   list[float],
		eastRanks:   list[float],
		position:    list[int],
		sizes:       list[float],
		relative:    Callable[[int], float]
	) -> bool:
		"""
		Choose the lanes of the lines leading around a box from a side, on which a port has a given order or offset.

		The lines take the lanes with the fewest crossings with the other lines of the box, then the shorter way. A line
		leading around the box on one of its sides crosses

		* the lines of the ports, which it passes on its own side,
		* the lines, which lead from the box' side facing the lane to the other channel,
		* the lines leading around the box on the same side from the opposite side, and
		* the lines meeting its channel in the opposite order of their other ends.

		:param connections: The connections of the chains' ends to the boxes.
		:param lane:        The side of the lane of each line beside a box, changed in place.
		:param endPosition: For each end, its position relative to the box' center.
		:param westRanks:   For each end, its rank among the ends of its node, if its line leads around the box on the west.
		:param eastRanks:   For each end, its rank among the ends of its node, if its line leads around the box on the east.
		:param position:    The index of each node in its rank.
		:param sizes:       The size of each vertex' box along its rank.
		:param relative:    Function returning the position of a node in its rank, from ``0`` (first) to ``1`` (last).
		:returns:           ``True``, if a lane changed.
		"""
		_, endKey, endPoint, _, slots, lines, _, _, _, _, nextNodes = connections
		changed = False

		def target(line: Hashable) -> tuple[float, float]:
			"""
			Nested function returning, where a line's other ends are in the next rank.

			:param line: The line.
			:returns:    A 2-tuple consisting of:

			             * The smallest position of an end: its node's position plus its rank among the node's ends.
			             * The largest position of an end; it differs from the smallest one for a bus.
			"""
			places = []
			for end in slots[line]:
				place = position[nextNodes[end]]
				if nextNodes[end] < len(sizes):
					place += eastRanks[end ^ 1] if lane.get(endKey[end ^ 1], None) is PortSide.East else westRanks[end ^ 1]

				places.append(place)

			return min(places), max(places)

		for (node, side), nodeLines in lines.items():
			if side is PortSide.West or side is PortSide.East:
				continue

			around = [line for line in nodeLines if line in lane]
			points = [endPoint[slots[line][0]] for line in around]
			if all(point[2] is None and point[3] is None for point in points):
				continue

			# The other lines of the box: crossed on the way around the box on the west or on the east, or by the order in the
			# channel.
			isNorth =   side is PortSide.North
			westCount = 0
			eastCount = 0
			lows:  list[float] = []
			highs: list[float] = []
			for otherSide in (PortSide.West, PortSide.East, PortSide.South if isNorth else PortSide.North):
				for line in lines.get((node, otherSide), ()):
					if otherSide is PortSide.West or otherSide is PortSide.East:
						crossed = otherSide if (slots[line][0] % 2 == 0) is not isNorth else None
					else:
						crossed = lane.get(line, None)

					if crossed is PortSide.West:
						westCount += 1
					elif crossed is PortSide.East:
						eastCount += 1
					else:
						low, high = target(line)
						lows.append(low)
						highs.append(high)

			lows.sort()
			highs.sort()
			straight = sorted(endPosition[slots[line][0]] for line in nodeLines if line not in lane)

			# For each line, what the way on the west costs more than the way on the east.
			placed =  sorted((endPosition[slots[line][0]], target(line), number) for number, line in enumerate(around))
			half =    sizes[node] / 2
			nodeAt =  relative(node)
			targets = []
			costs =   []
			for place, (low, high), number in placed:
				otherAt =    relative(nextNodes[slots[around[number]][0]])
				westLength = 0.0 if otherAt < nodeAt else half + place
				eastLength = 0.0 if otherAt > nodeAt else half - place
				if otherAt != nodeAt:
					westLength *= 2
					eastLength *= 2

				targets.append((low, high))
				costs.append((
					westCount + bisect_left(straight, place) + bisect_left(lows, high) -
					eastCount - (len(straight) - bisect_right(straight, place)) - (len(highs) - bisect_right(highs, low)),
					westLength - eastLength
				))

			split = self._SplitLanes(targets, costs, [lane[around[number]] is PortSide.West for _, _, number in placed])
			if split is not None:
				changed = True
				for index, (_, _, number) in enumerate(placed):
					lane[around[number]] = PortSide.West if index < split else PortSide.East

		return changed

	@staticmethod
	def _SplitLanes(
		targets: list[tuple[float, float]],
		costs:   list[tuple[int, float]],
		isWest:  list[bool]
	) -> Nullable[int]:
		"""
		Split the lines leading around a box from one of its sides into those on the west and those on the east.

		The first lines lead around the box on the west, the others on the east. The split with the fewest crossings is
		taken, then the one with the shortest way.

		Two lines on one side of the box meet the channel in the opposite order of their ports. A line on the west meets it
		before a line on the east; they cross beside the box, if the port of the line on the east is the first one. In the
		channel, two lines cross, if they meet it in the opposite order of their targets.

		:param targets: For each line, in the order of the ports, the smallest and the largest position of its other ends.
		:param costs:   For each line, the number of crossings and the length, which the way on the west costs more than the
		                way on the east.
		:param isWest:  For each line, if it leads around the box on the west now.
		:returns:       The number of lines on the west, or ``None``, if no split is better than the lines' current ways.
		"""
		def inversions(sequence: list[tuple[float, float]]) -> int:
			"""
			Nested function counting the pairs of a sequence, which are in the wrong order.

			:param sequence: The smallest and the largest value of each element.
			:returns:        The number of pairs, in which the first element's largest value is above the second element's
			                 smallest one.
			"""
			count = 0
			seen: list[float] = []
			for low, high in sequence:
				count += len(seen) - bisect_right(seen, low)
				insort(seen, high)

			return count

		west =          [number for number, value in enumerate(isWest) if value]
		east =          [number for number, value in enumerate(isWest) if not value]
		meeting =       [targets[number] for number in reversed(west)] + [targets[number] for number in reversed(east)]
		sides =         [(0, 0) if value else (1, 1) for value in isWest]
		bestLength =    sum(costs[number][1] for number in west)
		bestCrossings = inversions(meeting) + inversions(sides) + sum(costs[number][0] for number in west)

		# From all lines on the east, one line after the other moves to the west; its crossings with the lines before and
		# after it change.
		split =      None
		crossings =  inversions(targets[::-1])
		length =     0.0
		lowsAfter =  sorted(low for low, _ in targets)
		highsAfter = sorted(high for _, high in targets)
		lowsBefore:  list[float] = []
		highsBefore: list[float] = []
		for number in range(len(targets) + 1):
			if crossings < bestCrossings or (crossings == bestCrossings and length < bestLength - 1e-6):
				split =         number
				bestCrossings = crossings
				bestLength =    length

			if number == len(targets):
				break

			low, high = targets[number]
			del lowsAfter[bisect_left(lowsAfter, low)]
			del highsAfter[bisect_left(highsAfter, high)]
			crossings += (
				costs[number][0] +
				bisect_left(lowsBefore, high) - (len(highsBefore) - bisect_right(highsBefore, low)) +
				bisect_left(lowsAfter, high) - (len(highsAfter) - bisect_right(highsAfter, low))
			)
			length += costs[number][1]
			insort(lowsBefore, low)
			insort(highsBefore, high)

		return split

	@classmethod
	def _AssignTracks(
		cls,
		nets: list[tuple[float, float, tuple[float, ...], tuple[float, ...]]],
		near: float
	) -> tuple[list[int], int, list[Nullable[tuple[float, int]]]]:
		"""
		Assign each net of a channel a track (Sander), so that overlapping horizontal lines are on different tracks.

		A net is the set of routes sharing a horizontal line in the channel: its extent along the rank, and the
		coordinates of its vertical lines from the upper rank and to the lower rank. For each pair of overlapping nets,
		the order with fewer crossings of the one's horizontal line with the other's vertical lines is chosen; an order,
		in which a vertical line of the one would overlap or run close beside one of the other, is avoided. Cycles of this
		relation are broken, keeping the orders the other one costs most for, then the tracks are numbered by the longest
		path from the upper rank.

		If two nets still have vertical lines, which overlap or run close, the one with fewer vertical lines gets a dogleg:
		its horizontal line is split in the middle of a gap between the channel's vertical lines, which is at least twice
		the distance ``near`` wide, where the two parts run side by side the shortest, spanned by the fewest other nets,
		the widest of these. Its two parts are on two tracks, joined by a vertical line, the first part with the vertical
		lines from the upper rank above the other net, the second part with the vertical lines to the lower rank below it.
		A bus is split like a net of one route: its part from the shared port on one track, its branches on the other.

		:param nets: Per net: its smallest and largest coordinate along the rank, the coordinates of its vertical lines
		             from the upper rank and those of its lines to the lower rank.
		:param near: Distance, below which two vertical lines count as overlapping.
		:returns:    A 3-tuple consisting of:

		             * For each net, its track, counted from the upper rank; ``-1`` for a net without a horizontal line.
		             * The number of tracks.
		             * For each net, the coordinate of its dogleg along the rank and the track of the second part; ``None``
		               for a net without a dogleg.
		"""
		bent =       [number for number, net in enumerate(nets) if net[1] - net[0] > 1e-6]
		lines =      sorted({line for net in nets for line in (*net[2], *net[3])})
		lineCounts = [len(net[2]) + len(net[3]) for net in nets]

		doglegs: dict[int, float]                                                = {}
		parts:   list[tuple[float, float, tuple[float, ...], tuple[float, ...]]] = []
		partOf:  list[int]                                                       = []

		def cost(upper: int, lower: int) -> int:
			"""
			Nested function returning the crossings and overlaps caused by putting a part of a net above another one.

			:param upper: The part above.
			:param lower: The part below.
			:returns:     The number of crossings, plus a high cost per overlap of two vertical lines.
			"""
			upperLow, upperHigh, _, upperBottoms = parts[upper]
			lowerLow, lowerHigh, lowerTops, _ =   parts[lower]
			value = 0
			for coordinate in upperBottoms:
				if lowerLow + 1e-6 < coordinate < lowerHigh - 1e-6:
					value += 1

				for top in lowerTops:
					if abs(top - coordinate) < near:
						value += cls._CRITICAL

			for coordinate in lowerTops:
				if upperLow + 1e-6 < coordinate < upperHigh - 1e-6:
					value += 1

			return value

		def dogleg(net: int) -> Nullable[float]:
			"""
			Nested function returning the coordinate of a dogleg of a net: the middle of a gap between the channel's
			vertical lines, which is at least twice the distance ``near`` wide, where the net's two parts run side by side
			the shortest, spanned by the fewest other nets, the widest of these.

			:param net: The net.
			:returns:   The coordinate, or ``None``, if no gap is wide enough.
			"""
			low, high, tops, bottoms = nets[net]
			inside =     [line for line in lines if low - 1e-6 <= line <= high + 1e-6]
			sharedLow =  max(tops[0], bottoms[0])
			sharedHigh = min(tops[-1], bottoms[-1])
			best =       None
			rating =     None
			for left, right in zip(inside, inside[1:]):
				if right - left >= 2 * near:
					middle =   (left + right) / 2
					covered =  sum(1 for other in bent if other != net and nets[other][0] < middle < nets[other][1])
					parallel = max(0.0, sharedHigh - middle) + max(0.0, middle - sharedLow)
					if rating is None or (parallel, covered, left - right) < rating:
						best =   middle
						rating = (parallel, covered, left - right)

			return best

		while True:
			parts.clear()
			partOf.clear()
			for net in bent:
				_, _, tops, bottoms = nets[net]
				if net in doglegs:
					split = doglegs[net]
					parts.append((min(tops[0], split), max(tops[-1], split), tops, (split, )))
					parts.append((min(split, bottoms[0]), max(split, bottoms[-1]), (split, ), bottoms))
					partOf.extend((net, net))
				else:
					parts.append(nets[net])
					partOf.append(net)

			above:   list[tuple[int, int]] = []
			weights: list[int]             = []
			costs:   list[int]             = []
			for first, part in enumerate(parts):
				for second in range(first + 1, len(parts)):
					if partOf[first] == partOf[second]:
						above.append((first, second))
						weights.append(cls._CRITICAL * cls._CRITICAL)
						costs.append(0)
					elif part[0] <= parts[second][1] + 1e-6 and parts[second][0] <= part[1] + 1e-6:
						firstAbove =  cost(first, second)
						secondAbove = cost(second, first)
						if firstAbove <= secondAbove:
							above.append((first, second))
						else:
							above.append((second, first))

						weights.append(1 + abs(firstAbove - secondAbove))
						costs.append(min(firstAbove, secondAbove))

			sequence = cls._BreakCycles(len(parts), above, weights)
			position = [0] * len(parts)
			for number, node in enumerate(sequence):
				position[node] = number

			# A pair of nets, whose vertical lines overlap in the order kept: the net with fewer vertical lines, which has no
			# dogleg yet, gets one.
			split = None
			for (first, second), pairCost in zip(above, costs):
				if position[first] > position[second]:
					pairCost = cost(second, first)

				if pairCost >= cls._CRITICAL:
					for part in sorted((first, second), key=lambda candidate: lineCounts[partOf[candidate]]):
						net = partOf[part]
						if net not in doglegs:
							split = dogleg(net)
							if split is not None:
								doglegs[net] = split
								break

					if split is not None:
						break

			if split is None:
				break

			lines = sorted({*lines, split})

		lower: list[list[int]] = [[] for _ in parts]
		for upper, below in above:
			if position[upper] < position[below]:
				lower[upper].append(below)
			else:
				lower[below].append(upper)

		track = [0] * len(parts)
		for node in sequence:
			for below in lower[node]:
				track[below] = max(track[below], track[node] + 1)

		result:     list[int]                         = [-1] * len(nets)
		secondPart: list[Nullable[tuple[float, int]]] = [None] * len(nets)
		for part, net in enumerate(partOf):
			if result[net] < 0:
				result[net] = track[part]
			else:
				secondPart[net] = (doglegs[net], track[part])

		return result, 1 + max(track, default=-1), secondPart

	def _AssignChannels(
		self,
		chains:   list[list[int]],
		endEntry: list[float],
		endKey:   list[Hashable],
		rankOf:   list[int],
		along:    list[float],
		channels: int
	) -> tuple[
		list[list[int]], list[list[list[float]]], list[int], list[list[Nullable[tuple[float, int, list[float]]]]]
	]:
		"""
		Assign the tracks of each channel to the chains passing it, joining chains with a common port to a bus.

		A junction is a point on a track, where a route branches off its bus. If a bus has a dogleg, the part from its
		shared port and the branches are on different tracks: the junctions of the branches with the part from the shared
		port move to the dogleg.

		:param chains:   The nodes of each chain, from its first to its last rank.
		:param endEntry: For each end, the offset along the rank, at which its route meets the channel.
		:param endKey:   For each end, the key of its line leaving the box.
		:param rankOf:   The rank of each node.
		:param along:    The coordinate of each node's center along its rank.
		:param channels: The number of channels.
		:returns:        A 4-tuple consisting of:

		                 * Per chain and channel it passes, the track of its net; ``-1`` for a net of vertical lines only.
		                 * Per chain and channel it passes, the coordinates of its junctions on the track (before its
		                   dogleg).
		                 * The number of tracks of each channel.
		                 * Per chain and channel it passes, the coordinate of its dogleg along the rank, the track after it
		                   and the coordinates of the junctions on that track; ``None`` without a dogleg.
		"""
		segments: list[list[tuple[int, int, float, float, Hashable, Hashable]]] = [[] for _ in range(channels)]
		for number, chain in enumerate(chains):
			last = len(chain) - 1
			for step in range(last):
				top =       along[chain[step]] + (endEntry[2 * number] if step == 0 else 0.0)
				bottom =    along[chain[step + 1]] + (endEntry[2 * number + 1] if step + 1 == last else 0.0)
				topKey =    endKey[2 * number] if step == 0 else chain[step]
				bottomKey = endKey[2 * number + 1] if step + 1 == last else chain[step + 1]
				segments[rankOf[chain[step]]].append((number, step, top, bottom, topKey, bottomKey))

		tracks:    list[list[int]]                                      = [[-1] * (len(chain) - 1) for chain in chains]
		junctions: list[list[list[float]]]                              = [
			[[] for _ in range(len(chain) - 1)] for chain in chains
		]
		doglegs:   list[list[Nullable[tuple[float, int, list[float]]]]] = [[None] * (len(chain) - 1) for chain in chains]
		counts = [0] * channels

		def branchPoints(tops: tuple[float, ...], bottoms: tuple[float, ...]) -> list[float]:
			"""
			Nested function returning the junctions of a horizontal line: the coordinates, where three or more of its lines
			meet.

			Vertical lines, whose coordinates differ by a rounding error only, are at the same place.

			:param tops:    The coordinates of its vertical lines from the upper rank, sorted.
			:param bottoms: The coordinates of its vertical lines to the lower rank, sorted.
			:returns:       The coordinates of the junctions along the rank.
			"""
			low =      min(tops[0], bottoms[0])
			high =     max(tops[-1], bottoms[-1])
			dots =     []
			previous = low - 1
			for coordinate in sorted((*tops, *bottoms)):
				if coordinate - previous <= 1e-6:
					continue

				previous = coordinate
				degree =   sum(any(abs(line - coordinate) <= 1e-6 for line in lines) for lines in (tops, bottoms))
				if low + 1e-6 < coordinate < high - 1e-6:
					degree += 2
				elif high - low > 1e-6:
					degree += 1

				if degree >= 3:
					dots.append(coordinate)

			return dots

		for channel, channelSegments in enumerate(segments):
			# Nets: the segments entering a shared port, then the remaining segments leaving a shared port. A segment joins
			# one bus only, so a track never connects the sources of one bus with the destinations of another one.
			entering: dict[Hashable, list[int]] = {}
			for number, segment in enumerate(channelSegments):
				entering.setdefault(segment[5], []).append(number)

			members: dict[Hashable, list[int]] = {}
			for key, group in entering.items():
				if len(group) > 1:
					members[("bottom", key)] = group
				else:
					members.setdefault(("top", channelSegments[group[0]][4]), []).append(group[0])

			groups = list(members.values())
			nets =   []
			for group in groups:
				tops =    tuple(sorted({channelSegments[number][2] for number in group}))
				bottoms = tuple(sorted({channelSegments[number][3] for number in group}))
				nets.append((min(tops[0], bottoms[0]), max(tops[-1], bottoms[-1]), tops, bottoms))

			netTracks, counts[channel], netDoglegs = self._AssignTracks(nets, self._edgeSpacing / 2)
			for group, net, track, netDogleg in zip(groups, nets, netTracks, netDoglegs):
				_, _, tops, bottoms = net
				if netDogleg is None:
					dots = branchPoints(tops, bottoms)
				else:
					turn, second = netDogleg
					dots =      branchPoints(tops, (turn, ))
					afterDots = branchPoints((turn, ), bottoms)

				for number in group:
					chainNumber, step, top, bottom, _, _ = channelSegments[number]
					end =                          bottom if netDogleg is None else turn
					tracks[chainNumber][step] =    track
					junctions[chainNumber][step] = [dot for dot in dots if min(top, end) - 1e-6 <= dot <= max(top, end) + 1e-6]
					if netDogleg is not None:
						doglegs[chainNumber][step] = (
							turn, second, [dot for dot in afterDots if min(turn, bottom) - 1e-6 <= dot <= max(turn, bottom) + 1e-6]
						)

		return tracks, junctions, counts, doglegs

	def _RouteChain(
		self,
		chain:       list[int],
		number:      int,
		endSide:     list[PortSide],
		endPosition: list[float],
		endEntry:    list[float],
		endAround:   list[float],
		along:       list[float],
		across:      list[float],
		sizes:       list[float],
		depths:      list[float],
		rankOf:      list[int],
		bandStart:   list[float],
		thickness:   list[float],
		tracks:      Nullable[list[float]],
		doglegs:     Nullable[list[Nullable[tuple[float, float, list[float]]]]],
		junctions:   Nullable[list[list[float]]],
		obstacles:   Nullable[list[list[tuple[int, float, float, float, float]]]],
		stubs:       Nullable[set[int]]
	) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
		"""
		Return the points of a chain's route, from its first to its last node, and the junctions on it.

		:param chain:       The nodes of the chain.
		:param number:      The number of the chain.
		:param endSide:     For each end, its abstract side.
		:param endPosition: For each end, its position relative to the box' center.
		:param endEntry:    For each end, the offset along the rank, at which its route meets the channel.
		:param endAround:   For each end, the distance of the line leading around the box from the box' border.
		:param along:       The coordinate of each node's center along its rank.
		:param across:      The coordinate of each vertex' center across the ranks.
		:param sizes:       The size of each vertex' box along its rank.
		:param depths:      The size of each vertex' box across the ranks.
		:param rankOf:      The rank of each node.
		:param bandStart:   The coordinate across the ranks, where each rank starts.
		:param thickness:   The size of each rank across the ranks.
		:param tracks:      For an orthogonal route, the coordinate across the ranks of its track in each channel it
		                    passes; ``None`` for a polyline.
		:param doglegs:     For an orthogonal route, in each channel it passes, the coordinate along the rank of its
		                    dogleg, the coordinate across the ranks of the track after it and the coordinates along the
		                    rank of the junctions on that track, or ``None``; ``None`` for a polyline.
		:param junctions:   For an orthogonal route, the coordinates along the rank of the junctions of each channel the
		                    chain passes, on the track before a dogleg; ``None`` for a polyline.
		:param obstacles:   For a polyline, the boxes and labels of each rank: node, smallest and largest coordinate along
		                    the rank and across the ranks; ``None`` for an orthogonal route.
		:param stubs:       For a polyline, the ends, whose route is vertical up to the rank's border; ``None`` for an
		                    orthogonal route.
		:returns:           A 2-tuple consisting of:

		                    * The points, in abstract coordinates.
		                    * The junctions, in abstract coordinates.
		"""
		ends = []
		for end in (2 * number, 2 * number + 1):
			atTop =    end % 2 == 0
			node =     chain[0] if atTop else chain[-1]
			side =     endSide[end]
			center =   along[node]
			middle =   across[node]
			entry =    center + endEntry[end]
			outwards = 1 if atTop else -1
			port =     self._PortPoint(side, endPosition[end], center, middle, sizes[node], depths[node])
			if side is PortSide.North or side is PortSide.South:
				if (side is PortSide.South) is atTop:
					path = [port]
				else:
					turn = port[1] - outwards * endAround[end]
					path = [port, (port[0], turn), (entry, turn)]
			else:
				path = [port, (entry, port[1])]

			if not atTop:
				path.reverse()

			ends.append((path, entry, len(path) == 1))

		(startPath, startEntry, startDirect), (endPath, endEntryAlong, endDirect) = ends
		points = list(startPath)
		dots: list[tuple[float, float]] = []
		last = len(chain) - 1
		if tracks is None:
			def crosses(start: tuple[float, float], end: tuple[float, float], node: int) -> bool:
				"""
				Nested function checking, if a line crosses a box or a label of a node's rank, other than the node's box.

				:param start: The first point of the line.
				:param end:   The last point of the line.
				:param node:  The node, whose rank is checked.
				:returns:     ``True``, if the line crosses the inside of a box or a label.
				"""
				for other, alongLow, alongHigh, acrossLow, acrossHigh in obstacles[rankOf[node]]:
					if other == node:
						continue

					low =  0.0
					high = 1.0
					for delta, distance in (
						(start[0] - end[0], start[0] - alongLow - 1e-6),
						(end[0] - start[0], alongHigh - 1e-6 - start[0]),
						(start[1] - end[1], start[1] - acrossLow - 1e-6),
						(end[1] - start[1], acrossHigh - 1e-6 - start[1])
					):
						if delta == 0:
							if distance < 0:
								high = -1.0
						elif delta < 0:
							low = max(low, distance / delta)
						else:
							high = min(high, distance / delta)

					if low < high:
						return True

				return False

			startBand =   rankOf[chain[0]]
			endBand =     rankOf[chain[-1]]
			startBorder = (startEntry, bandStart[startBand] + thickness[startBand])
			endBorder =   (endEntryAlong, bandStart[endBand])
			startStub =   not startDirect or 2 * number in stubs
			endStub =     not endDirect or 2 * number + 1 in stubs
			passing =     []
			for dummy in chain[1:-1]:
				band = rankOf[dummy]
				passing.append((along[dummy], bandStart[band]))
				passing.append((along[dummy], bandStart[band] + thickness[band]))

			# A stub at one end changes the line at the other end of a chain without dummy nodes: check both twice.
			for _ in range(2):
				following = passing[0] if len(passing) > 0 else (endBorder if endStub else endPath[0])
				if not startStub and crosses(startPath[-1], following, chain[0]):
					startStub = True

				preceding = passing[-1] if len(passing) > 0 else (startBorder if startStub else startPath[-1])
				if not endStub and crosses(preceding, endPath[0], chain[-1]):
					endStub = True

			if startStub:
				points.append(startBorder)

			points.extend(passing)
			if endStub:
				points.append(endBorder)
		else:
			for step in range(last):
				top =    startEntry if step == 0 else along[chain[step]]
				bottom = endEntryAlong if step + 1 == last else along[chain[step + 1]]
				track =  tracks[step]
				if doglegs[step] is not None:
					turn, second, after = doglegs[step]
					points.append((top, track))
					points.append((turn, track))
					points.append((turn, second))
					points.append((bottom, second))
					for dot in after:
						dots.append((dot, second))
				elif abs(top - bottom) > 1e-6:
					points.append((top, track))
					points.append((bottom, track))

				for dot in junctions[step]:
					dots.append((dot, track))

		points.extend(endPath)

		# Drop repeated points and points in the middle of a straight line.
		result = [points[0]]
		for point in points[1:]:
			if abs(point[0] - result[-1][0]) < 1e-6 and abs(point[1] - result[-1][1]) < 1e-6:
				continue

			if len(result) >= 2:
				before = result[-2]
				middle = result[-1]
				if (
					(abs(before[0] - middle[0]) < 1e-6 and abs(middle[0] - point[0]) < 1e-6) or
					(abs(before[1] - middle[1]) < 1e-6 and abs(middle[1] - point[1]) < 1e-6)
				) and tracks is not None:
					result[-1] = point
					continue

			result.append(point)

		return result, dots
