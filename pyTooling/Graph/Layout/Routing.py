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
  destination. The ports of a side are spread evenly, sorted by the position of their other end; a box grows, if its
  ports need more room. Edges using one named port share its connection point; a named port, which no edge uses, takes
  room on its side, too. A port on a side facing along the rank, or on the side facing away from the edge's other end,
  is connected through a lane beside the box.
* **Orthogonal routes** (Sander, 2003): between two ranks, a route runs down from its upper end, horizontally on a
  track of the channel, and down into its lower end. Two horizontal lines, which overlap, get different tracks; for each
  such pair, the order causing fewer crossings with the vertical lines is chosen, cycles are broken, and the tracks are
  numbered by the longest path. A channel is as high as its tracks need. A long edge runs vertically through each rank
  at its own point.
* **Polyline routes:** a route runs straight from its upper end to its lower end, and vertically through each rank it
  passes; it leaves or enters a box vertically up to the rank's border, where a straight line would cross a thicker box
  or a label beside it.
* **Buses:** merged edges, which share a port, share the line from it to the track and the track itself; the points,
  where a route branches off its bus, are its junctions. Without merging, each edge leaves a shared named port on its
  own line to its own track, through its own lane, if the port needs one.

All steps work in abstract coordinates: *along* a rank and *across* the ranks, in which the first rank is on top. A
side is named as for :attr:`~pyTooling.Graph.Layout.LayoutDirection.TopToBottom`: north faces the earlier ranks, west
the smaller coordinates along a rank.

.. seealso::

   :mod:`pyTooling.Graph.Layout.Layered`
      |rarr| The layered layout using these steps.
"""
from __future__              import annotations

from typing                  import ClassVar, Hashable, Mapping, Optional as Nullable

from pyTooling.Common        import getFullyQualifiedName
from pyTooling.Decorators    import export
from pyTooling.MetaClasses   import ExtendedType
from pyTooling.Graph         import Vertex, Edge
from pyTooling.Graph.Layout  import LayoutDirection, LayoutError, PortSide, Port


@export
class RoutingMixin(
	metaclass=ExtendedType,
	mixin=True,
	expects=(
		"_direction", "_edgeSpacing", "_channelMargin", "_portSpacing", "_mergeEdges", "_port", "_ports", "_edgePort",
		"_BreakCycles"
	)
):
	"""
	A mixin providing the ports and edge routes of a layered layout.

	The host provides the settings ``_direction``, ``_edgeSpacing``, ``_channelMargin``, ``_portSpacing`` and
	``_mergeEdges``, the functions ``_port``, ``_ports`` and ``_edgePort`` requesting ports, and the cycle breaking
	``_BreakCycles``, which orders the tracks of a channel.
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
		:returns:            The requested port, or ``None`` to let the layout choose it; and the name of the named port,
		                     or ``None``, if it isn't one.
		:raises TypeError:   If the edge port function returns a name, which isn't hashable.
		:raises LayoutError: If the edge port function returns a name, which isn't a named port of the vertex.
		:raises TypeError:   If the port function returns no :class:`~pyTooling.Graph.Layout.Port`.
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
		if port is not None and not isinstance(port, Port):
			ex = TypeError("Port function returned no 'Port'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(port)}' for vertex {vertex!r}.")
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
		:returns:        The coordinates along the rank and across the ranks.
		"""
		if side is PortSide.North or side is PortSide.South:
			return along + position, across + (depth / 2 if side is PortSide.South else -depth / 2)

		return along + (size / 2 if side is PortSide.East else -size / 2), across + position

	def _AssignPorts(
		self,
		chains:   list[list[int]],
		requests: list[Nullable[Port]],
		names:    list[Hashable],
		sources:  list[bool],
		named:    list[Nullable[dict[Hashable, Port]]],
		ranks:    list[list[int]],
		rankOf:   list[int],
		position: list[int],
		sizes:    list[float],
		depths:   list[float],
		loopRoom: list[float]
	) -> tuple[
		list[PortSide], list[float], list[float], list[float], list[Hashable], list[float], list[float],
		list[dict[Hashable, tuple[PortSide, float]]]
	]:
		"""
		Assign each end of a chain a port on a side of its box, and place the named ports.

		The ends of chain ``n`` are numbered ``2 * n`` (at its first node, leaving towards the later ranks) and
		``2 * n + 1`` (at its last node, entering from the earlier ranks). A box grows, if the ports of a side need more
		room than it has; a port on the west or east side, or on the side facing away from the chain, gets a lane beside the
		box, which reserves room along the rank. A named port is one connection point, shared by all ends using it; without
		merging, each of them leaves it on its own line; with merging, only the ends of one direction share a line: of the
		same edge direction (leaving or entering the vertex) and the same chain direction (towards the later or from the
		earlier ranks). A named port, which no end uses, takes room on its side, too.

		:param chains:   The nodes of each chain, from its first to its last rank.
		:param requests: The port the caller requests for each end, or ``None``.
		:param names:    For each end, the name of its named port, or ``None``.
		:param sources:  For each end, if it is at the source of its edge (else at its destination).
		:param named:    For each vertex, its named ports by name, or ``None``.
		:param ranks:    The nodes of each rank, in order.
		:param rankOf:   The rank of each node.
		:param position: The index of each node in its rank.
		:param sizes:    The size of each vertex' box along its rank, grown in place.
		:param depths:   The size of each vertex' box across the ranks, grown in place.
		:param loopRoom: The room of each vertex' self-loops and their labels on its east side.
		:returns:        For each end: its abstract side, its position relative to the box' center (along the rank on the
		                 north and south side, across the ranks on the west and east side), the offset along the rank,
		                 at which the route meets the channel, relative to the box' center, the distance of the line
		                 leading around the box from the box' border (``0`` for others), and the key of its line leaving
		                 the box; for each vertex: the room its lanes need on its west and on its east side, and the
		                 abstract side and position of each named port.
		"""
		toAbstract =  self._ABSTRACT_SIDES[self._direction]
		flipped =     self._direction is LayoutDirection.BottomToTop or self._direction is LayoutDirection.RightToLeft
		vertexCount = len(sizes)
		endCount =    2 * len(chains)

		endSide:     list[PortSide] = [PortSide.South] * endCount
		endKey:      list[Hashable] = [None] * endCount
		endPosition: list[float]    = [0.0] * endCount
		endEntry:    list[float]    = [0.0] * endCount
		endAround:   list[float]    = [0.0] * endCount
		lowRoom:     list[float]    = [0.0] * vertexCount
		highRoom:    list[float]    = [0.0] * vertexCount

		def relative(node: int) -> float:
			"""
			Nested function returning the position of a node in its rank, from ``0`` (first) to ``1`` (last).

			:param node: The node.
			:returns:    The relative position.
			"""
			rank = ranks[rankOf[node]]
			return position[node] / (len(rank) - 1) if len(rank) > 1 else 0.5

		# Sides, keys, lines and lanes: a key names a connection point, shared by merged edges and by the ends using a named
		# port; a line leaves the box at a connection point, shared by merged edges, but one per end of a named port without
		# merging, and one per direction of a named port with merging.
		points:    dict[Hashable, list[int]]                  = {}
		slots:     dict[Hashable, list[int]]                  = {}
		lines:     dict[tuple[int, PortSide], list[Hashable]] = {}
		lane:      dict[Hashable, PortSide]                   = {}
		other:     dict[Hashable, int]                        = {}
		namedKeys: list[dict[Hashable, Hashable]]             = []
		keyValue:  dict[Hashable, float]                      = {}
		for node, ports in enumerate(named):
			keys = {}
			if ports is not None:
				for name, port in ports.items():
					keys[name] =  key = (node, toAbstract[port._side], port._order, port._offset, None, name)
					points[key] = []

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

				if names[end] is None:
					line: Hashable = key
				elif self._mergeEdges:
					line = (key, atTop, sources[end])
				else:
					line = (key, end)

				endSide[end] = side
				endKey[end] =  line
				if line not in other:
					slots[line] = []
					lines.setdefault((node, side), []).append(line)
					other[line] = chain[1] if atTop else chain[-2]
					if (atTop and side is PortSide.North) or (not atTop and side is PortSide.South):
						lane[line] = PortSide.West if relative(other[line]) < relative(node) else PortSide.East
					elif side is PortSide.West or side is PortSide.East:
						lane[line] = side

				points.setdefault(key, []).append(end)
				slots[line].append(end)

		# Order the connection points of each side: on the north and south side, those with a lane on the west first, those
		# with a lane on the east last; on the west and east side, those towards the earlier ranks first.
		sides: dict[tuple[int, PortSide], list[Hashable]] = {}
		for key in points:
			sides.setdefault((key[0], key[1]), []).append(key)

		def sortKey(key: Hashable) -> tuple:
			"""
			Nested function returning the sort key of a connection point on its side.

			:param key: The connection point.
			:returns:   Group, given order, position of the other end and number of the first end, decided by the line of
			            the first end; a named port, which no end uses, sorts as an end after all others.
			"""
			node, side, order, _, _ = key[:5]
			end =  points[key][0] if len(points[key]) > 0 else endCount
			line = endKey[end] if end < endCount else None
			if side is PortSide.West or side is PortSide.East:
				group = 0 if end % 2 == 1 else 1
				if flipped and order is not None:
					order = -order
			elif line in lane:
				group = 0 if lane[line] is PortSide.West else 2
			else:
				group = 1

			nearby = relative(other[line]) if line in other else 0.5
			return group, 0 if order is not None else 1, order if order is not None else 0, nearby, end

		for (node, side), keys in sides.items():
			keys.sort(key=sortKey)
			spread = [key for key in keys if key[3] is None]
			fixed =  [key for key in keys if key[3] is not None]
			least =  max([(len(spread) + 1) * self._portSpacing if len(spread) > 1 else 0.0] + [key[3] for key in fixed])
			if side is PortSide.North or side is PortSide.South:
				sizes[node] = max(sizes[node], least)
				length =      sizes[node]
			else:
				depths[node] = max(depths[node], least)
				length =       depths[node]

			for number, key in enumerate(spread, start=1):
				keyValue[key] = value = -length / 2 + length * number / (len(spread) + 1)
				for end in points[key]:
					endPosition[end] = value

			for key in fixed:
				value = -length / 2 + key[3]
				if flipped and (side is PortSide.West or side is PortSide.East):
					value = -value

				keyValue[key] = value
				for end in points[key]:
					endPosition[end] = value

		# Lanes beside the box: first the ports of the west and east side, the one nearest to the channel innermost, then
		# the ports leading around the box.
		for node in range(vertexCount):
			for laneSide in (PortSide.West, PortSide.East):
				direct = [key for key in lines.get((node, laneSide), ()) if key in lane]
				down =   sorted((key for key in direct if slots[key][0] % 2 == 0), key=lambda key: -endPosition[slots[key][0]])
				up =     sorted((key for key in direct if slots[key][0] % 2 == 1), key=lambda key: endPosition[slots[key][0]])

				loopWidth = loopRoom[node] if laneSide is PortSide.East else 0.0
				for number, key in enumerate(down + up, start=1):
					distance = sizes[node] / 2 + loopWidth + number * self._edgeSpacing
					for end in slots[key]:
						endEntry[end] = distance if laneSide is PortSide.East else -distance

				# A port leading around the box: the nearer to the lane's side, the nearer its line to the box.
				around = []
				for side in (PortSide.North, PortSide.South):
					keys = [key for key in lines.get((node, side), ()) if lane.get(key, None) is laneSide]
					keys.sort(key=lambda key: endPosition[slots[key][0]], reverse=laneSide is PortSide.East)
					for number, key in enumerate(keys, start=1):
						for end in slots[key]:
							endAround[end] = self._channelMargin * number / (len(keys) + 1)

					around.extend(keys)

				around.sort(key=lambda key: endAround[slots[key][0]])
				for number, key in enumerate(around, start=len(down) + len(up) + 1):
					distance = sizes[node] / 2 + loopWidth + number * self._edgeSpacing
					for end in slots[key]:
						endEntry[end] = distance if laneSide is PortSide.East else -distance

				room = (len(down) + len(up) + len(around)) * self._edgeSpacing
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

	@classmethod
	def _AssignTracks(
		cls,
		nets: list[tuple[float, float, tuple[float, ...], tuple[float, ...]]],
		near: float
	) -> tuple[list[int], int]:
		"""
		Assign each net of a channel a track (Sander), so that overlapping horizontal lines are on different tracks.

		A net is the set of routes sharing a horizontal line in the channel: its extent along the rank, and the
		coordinates of its vertical lines from the upper rank and to the lower rank. For each pair of overlapping nets,
		the order with fewer crossings of the one's horizontal line with the other's vertical lines is chosen; an order,
		in which a vertical line of the one would overlap or run close beside one of the other, is avoided. Cycles of this
		relation are broken, keeping the orders the other one costs most for, then the tracks are numbered by the longest
		path from the upper rank.

		:param nets: Per net: its smallest and largest coordinate along the rank, the coordinates of its vertical lines
		             from the upper rank and those of its lines to the lower rank.
		:param near: Distance, below which two vertical lines count as overlapping.
		:returns:    The track of each net, counted from the upper rank, ``-1`` for a net without a horizontal line, and
		             the number of tracks.
		"""
		bent =  [number for number, net in enumerate(nets) if net[1] - net[0] > 1e-6]
		local = {net: number for number, net in enumerate(bent)}

		def cost(upper: int, lower: int) -> int:
			"""
			Nested function returning the crossings and overlaps caused by putting a net above another one.

			:param upper: The net above.
			:param lower: The net below.
			:returns:     The number of crossings, plus a high cost per overlap of two vertical lines.
			"""
			upperLow, upperHigh, _, upperBottoms = nets[upper]
			lowerLow, lowerHigh, lowerTops, _ =   nets[lower]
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

		above:   list[tuple[int, int]] = []
		weights: list[int]             = []
		for first, net in enumerate(bent):
			for second in bent[first + 1:]:
				if nets[net][0] <= nets[second][1] + 1e-6 and nets[second][0] <= nets[net][1] + 1e-6:
					netAbove =    cost(net, second)
					secondAbove = cost(second, net)
					if netAbove <= secondAbove:
						above.append((local[net], local[second]))
					else:
						above.append((local[second], local[net]))

					weights.append(1 + abs(netAbove - secondAbove))

		sequence = cls._BreakCycles(len(bent), above, weights)
		position = [0] * len(bent)
		for number, node in enumerate(sequence):
			position[node] = number

		lower: list[list[int]] = [[] for _ in bent]
		for upper, below in above:
			if position[upper] < position[below]:
				lower[upper].append(below)
			else:
				lower[below].append(upper)

		track = [0] * len(bent)
		for node in sequence:
			for below in lower[node]:
				track[below] = max(track[below], track[node] + 1)

		result = [-1] * len(nets)
		for number, net in enumerate(bent):
			result[net] = track[number]

		return result, 1 + max(track, default=-1)

	def _AssignChannels(
		self,
		chains:   list[list[int]],
		endEntry: list[float],
		endKey:   list[Hashable],
		rankOf:   list[int],
		along:    list[float],
		channels: int
	) -> tuple[list[list[int]], list[list[list[float]]], list[int]]:
		"""
		Assign the tracks of each channel to the chains passing it, joining chains with a common port to a bus.

		:param chains:   The nodes of each chain, from its first to its last rank.
		:param endEntry: For each end, the offset along the rank, at which its route meets the channel.
		:param endKey:   For each end, the key of its line leaving the box.
		:param rankOf:   The rank of each node.
		:param along:    The coordinate of each node's center along its rank.
		:param channels: The number of channels.
		:returns:        Per chain and channel it passes: the track of its net (``-1`` for a net of vertical lines only),
		                 and the coordinates of its junctions on the track; the number of tracks of each channel.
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

		tracks:    list[list[int]]         = [[-1] * (len(chain) - 1) for chain in chains]
		junctions: list[list[list[float]]] = [[[] for _ in range(len(chain) - 1)] for chain in chains]
		counts = [0] * channels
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

			netTracks, counts[channel] = self._AssignTracks(nets, self._edgeSpacing / 2)
			for group, net, track in zip(groups, nets, netTracks):
				low, high, tops, bottoms = net
				dots = []
				for coordinate in sorted({*tops, *bottoms}):
					degree = (coordinate in tops) + (coordinate in bottoms)
					if low + 1e-6 < coordinate < high - 1e-6:
						degree += 2
					elif high - low > 1e-6:
						degree += 1

					if degree >= 3:
						dots.append(coordinate)

				for number in group:
					chainNumber, step, top, bottom, _, _ = channelSegments[number]
					tracks[chainNumber][step] = track
					junctions[chainNumber][step] = [
						dot for dot in dots if min(top, bottom) - 1e-6 <= dot <= max(top, bottom) + 1e-6
					]

		return tracks, junctions, counts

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
		junctions:   Nullable[list[list[float]]],
		obstacles:   Nullable[list[list[tuple[int, float, float, float, float]]]]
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
		:param junctions:   For an orthogonal route, the coordinates along the rank of the junctions of each channel the
		                    chain passes; ``None`` for a polyline.
		:param obstacles:   For a polyline, the boxes and labels of each rank: node, smallest and largest coordinate along
		                    the rank and across the ranks; ``None`` for an orthogonal route.
		:returns:           The points and the junctions, in abstract coordinates.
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
			startStub =   not startDirect
			endStub =     not endDirect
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
				if abs(top - bottom) > 1e-6:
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
