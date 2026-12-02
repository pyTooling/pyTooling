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
Coordinate assignment of a layered graph layout: each node gets a coordinate along its rank.

:class:`PlacementMixin` provides the algorithms :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout` chooses from by
its :class:`~pyTooling.Graph.Layout.Layered.NodePlacement` setting:

* **Brandes-Koepf** (Brandes and Koepf, 2001 [#Brandes2001]_): each node is aligned with a median neighbour in the
  previous rank, so chains of nodes form vertical blocks; an edge between two nodes of a block runs straight. Edges
  between points of long edges win over edges crossing them, so long edges run straight. The blocks are compacted
  towards one side, keeping the smallest distances in each rank; four such layouts (aligned upwards or downwards,
  compacted to the left or to the right) are balanced: each node gets the mean of its two median coordinates. The
  alignment is port-aware: an edge is straight, if its ports, not its boxes' centers, are above each other.
* **Network simplex** (Gansner, Koutsofios, North and Vo, 1993 [#Gansner1993]_): the coordinates, for which the edges'
  horizontal extents, weighted by their kind, are the smallest in total, keeping the smallest distances in each rank. An
  edge between two points of a long edge weighs 8, an edge from or to such a point 2, other edges 1, so long edges run
  straight. Like Brandes-Koepf, it measures an edge between its ports.
* **Priority method** (Sugiyama, Tagawa and Toda, 1981 [#Sugiyama1981]_): passes down and up move each node towards the
  mean position of its neighbours; points of long edges move first, then the vertices with the most neighbours.

Both work on the nodes of one component, the vertices numbered from ``0``, followed by the points of long edges, and
on each node's extent to its left and to its right, which includes the room for its self-loops and lanes.

.. seealso::

   :mod:`pyTooling.Graph.Layout.Layered`
      |rarr| The layered layout using this coordinate assignment.

.. rubric:: References

.. [#Brandes2001] U. Brandes, B. Koepf: *Fast and Simple Horizontal Coordinate Assignment*. Graph Drawing (GD 2001),
   Lecture Notes in Computer Science 2265, Springer, 2002, pp. 31-44,
   `doi:10.1007/3-540-45848-4_3 <https://doi.org/10.1007/3-540-45848-4_3>`__.
.. [#Gansner1993] E. R. Gansner, E. Koutsofios, S. C. North, K.-P. Vo: *A technique for drawing directed graphs*. IEEE
   Transactions on Software Engineering 19 (3), 1993, pp. 214-230,
   `doi:10.1109/32.221135 <https://doi.org/10.1109/32.221135>`__.
.. [#Sugiyama1981] K. Sugiyama, S. Tagawa, M. Toda: *Methods for Visual Understanding of Hierarchical System
   Structures*. IEEE Transactions on Systems, Man, and Cybernetics 11 (2), 1981, pp. 109-125,
   `doi:10.1109/TSMC.1981.4308636 <https://doi.org/10.1109/TSMC.1981.4308636>`__.
"""
from math                  import inf
from typing                import Callable, ClassVar

from pyTooling.Decorators  import export
from pyTooling.MetaClasses import ExtendedType


@export
class PlacementMixin(metaclass=ExtendedType, mixin=True, expects=("_vertexSpacing", "_edgeSpacing", "_NetworkSimplex")):
	"""
	A mixin providing the coordinate assignments of a layered layout.

	The host provides the settings ``_vertexSpacing`` (gap between two boxes) and ``_edgeSpacing`` (gap next to a point of
	a long edge), and the network simplex ``_NetworkSimplex``.
	"""

	_DUMMY_PRIORITY:   ClassVar[int] =                  1 << 30    #: Priority of a long edge's point (priority method).
	_PLACEMENT_PASSES: ClassVar[int] =                  4          #: Number of down and up passes (priority method).
	_EDGE_WEIGHTS:     ClassVar[tuple[int, int, int, int]] = (1, 2, 3, 8)  #: Weight of a segment by its kinds of nodes.

	def _AssignCoordinatesNetworkSimplex(
		self,
		ranks:       list[list[int]],
		segments:    list[tuple[int, int, float, float]],
		vertexCount: int,
		leftExtent:  list[float],
		rightExtent: list[float]
	) -> list[float]:
		"""
		Assign each node a coordinate along its rank, so that the edges' weighted horizontal extents are the smallest.

		Gansner et al. solve this with the network simplex on an auxiliary graph: the nodes of each rank, in order, are
		chained by edges of the smallest distance of two neighbours as minimal length and weight ``0``; each edge between
		two ranks becomes a node with an edge to each of the edge's ends, of the negative port offset as minimal length and
		the edge's weight. The network simplex values of a rank's nodes are their coordinates.

		An edge weighs ``1`` between two vertices and ``8`` between two points of a long edge, so long edges run straight;
		between a vertex and a long edge's point ``2``, or ``3`` if the vertex is below - a long edge enters its lower end
		straight, its horizontal step stays near its upper end.

		:param ranks:       The nodes of each rank, in order.
		:param segments:    The edges between neighbouring ranks: upper node, lower node, and the offset of the edge's
		                    port from the upper and from the lower node's center.
		:param vertexCount: Number of nodes, which are vertices; the following ones are points of long edges.
		:param leftExtent:  Size of each node from its center to its left.
		:param rightExtent: Size of each node from its center to its right.
		:returns:           The coordinate of each node's center along its rank.
		"""
		count = len(leftExtent)
		tails:   list[int]   = []
		heads:   list[int]   = []
		weights: list[float] = []
		lengths: list[float] = []
		for rank in ranks:
			for left, right in zip(rank, rank[1:]):
				gap = self._vertexSpacing if left < vertexCount and right < vertexCount else self._edgeSpacing
				tails.append(left)
				heads.append(right)
				weights.append(0)
				lengths.append(rightExtent[left] + gap + leftExtent[right])

		for number, (upper, lower, upperOffset, lowerOffset) in enumerate(segments):
			weight = self._EDGE_WEIGHTS[2 * (upper >= vertexCount) + (lower >= vertexCount)]
			for node, offset in (
				(upper, upperOffset),
				(lower, lowerOffset)
			):
				tails.append(count + number)
				heads.append(node)
				weights.append(weight)
				lengths.append(-offset)

		sequence = list(range(count, count + len(segments)))
		for rank in ranks:
			sequence.extend(rank)

		return self._NetworkSimplex(count + len(segments), sequence, tails, heads, weights, lengths)[:count]

	def _AssignCoordinatesBrandesKoepf(
		self,
		ranks:       list[list[int]],
		segments:    list[tuple[int, int, float, float]],
		vertexCount: int,
		leftExtent:  list[float],
		rightExtent: list[float]
	) -> list[float]:
		"""
		Assign each node a coordinate along its rank (Brandes and Koepf), so that many edges run straight.

		:param ranks:       The nodes of each rank, in order.
		:param segments:    The edges between neighbouring ranks: upper node, lower node, and the offset of the edge's
		                    port from the upper and from the lower node's center.
		:param vertexCount: Number of nodes, which are vertices; the following ones are points of long edges.
		:param leftExtent:  Size of each node from its center to its left.
		:param rightExtent: Size of each node from its center to its right.
		:returns:           The coordinate of each node's center along its rank.
		"""
		count =    len(leftExtent)
		position = [0] * count
		for rank in ranks:
			for order, node in enumerate(rank):
				position[node] = order

		above: list[list[int]] = [[] for _ in range(count)]
		below: list[list[int]] = [[] for _ in range(count)]
		for number, (upper, lower, _, _) in enumerate(segments):
			below[upper].append(number)
			above[lower].append(number)

		# Type 1 conflicts: an edge between two points of long edges (inner segment) wins over an edge crossing it.
		marked = [False] * len(segments)
		for rank in ranks[:-1]:
			inner = []
			outer = []
			for node in rank:
				for number in below[node]:
					if node >= vertexCount and segments[number][1] >= vertexCount:
						inner.append(number)
					else:
						outer.append(number)

			for number in outer:
				upper = position[segments[number][0]]
				lower = position[segments[number][1]]
				for other in inner:
					if (upper - position[segments[other][0]]) * (lower - position[segments[other][1]]) < 0:
						marked[number] = True
						break

		def separation(left: int, right: int, extents: tuple[list[float], list[float]]) -> float:
			"""
			Nested function returning the smallest distance between the centers of two neighbouring nodes.

			:param left:    The left node.
			:param right:   The right node.
			:param extents: The extents of the nodes to their left and to their right.
			:returns:       The distance.
			"""
			gap = self._vertexSpacing if left < vertexCount and right < vertexCount else self._edgeSpacing
			return extents[1][left] + gap + extents[0][right]

		def place(downwards: bool, leftwards: bool) -> list[float]:
			"""
			Nested function computing one of the four layouts: aligned to the upper or lower neighbours, compacted to the
			left or to the right.

			:param downwards: If ``True``, nodes align with their upper neighbours, rank by rank downwards.
			:param leftwards: If ``True``, the layout is compacted to the left, else to the right.
			:returns:         The coordinate of each node's center.
			"""
			sign =    1.0 if leftwards else -1.0
			extents = (leftExtent, rightExtent) if leftwards else (rightExtent, leftExtent)
			order =   [list(rank) if leftwards else rank[::-1] for rank in ranks]
			if not downwards:
				order.reverse()

			indexInRank = [0] * count
			for rank in order:
				for index, node in enumerate(rank):
					indexInRank[node] = index

			# Vertical alignment: each node joins the block of a median neighbour, unless that crosses an alignment made.
			root =  list(range(count))
			align = list(range(count))
			shift = [0.0] * count
			for rank in order[1:]:
				least = -1
				for node in rank:
					if downwards:
						neighbours = [(segments[edge][0], segments[edge][2], segments[edge][3], edge) for edge in above[node]]
					else:
						neighbours = [(segments[edge][1], segments[edge][3], segments[edge][2], edge) for edge in below[node]]

					if len(neighbours) == 0:
						continue

					neighbours.sort(key=lambda neighbour: (indexInRank[neighbour[0]], sign * neighbour[1]))
					middle = len(neighbours) - 1
					for median in sorted({middle // 2, (middle + 1) // 2}):
						other, otherOffset, ownOffset, number = neighbours[median]
						if align[node] == node and not marked[number] and least < indexInRank[other]:
							align[other] = node
							root[node] =   root[other]
							align[node] =  root[node]
							shift[node] =  shift[other] + sign * (otherOffset - ownOffset)
							least =        indexInRank[other]

			# Horizontal compaction: blocks as far to one side as their neighbours in each rank allow, then pulled towards
			# their right neighbours.
			successors:   dict[int, dict[int, float]] = {}
			predecessors: dict[int, int]              = {}
			for rank in order:
				for left, right in zip(rank, rank[1:]):
					distance = shift[left] - shift[right] + separation(left, right, extents)
					edges =    successors.setdefault(root[left], {})
					if root[right] in edges:
						edges[root[right]] = max(edges[root[right]], distance)
					else:
						edges[root[right]] = distance
						predecessors[root[right]] = predecessors.get(root[right], 0) + 1

			blocks =   [node for node in range(count) if root[node] == node]
			sequence = [block for block in blocks if predecessors.get(block, 0) == 0]
			for block in sequence:
				for successor in successors.get(block, {}):
					predecessors[successor] -= 1
					if predecessors[successor] == 0:
						sequence.append(successor)

			coordinate = [0.0] * count
			for block in sequence:
				for successor, distance in successors.get(block, {}).items():
					coordinate[successor] = max(coordinate[successor], coordinate[block] + distance)

			for block in reversed(sequence):
				edges = successors.get(block, {})
				if len(edges) > 0:
					coordinate[block] = max(
						coordinate[block],
						min(coordinate[successor] - distance for successor, distance in edges.items())
					)

			return [sign * (coordinate[root[node]] + shift[node]) for node in range(count)]

		layouts = [place(downwards, leftwards) for downwards in (True, False) for leftwards in (True, False)]

		# Balance: move the layouts onto the narrowest one, the leftwards ones at its left end, the others at its right
		# end; each node gets the mean of its two median coordinates.
		lows =   [min(layout[node] - leftExtent[node] for node in range(count)) for layout in layouts]
		highs =  [max(layout[node] + rightExtent[node] for node in range(count)) for layout in layouts]
		narrow = min(range(4), key=lambda number: highs[number] - lows[number])
		for number, layout in enumerate(layouts):
			delta =           lows[narrow] - lows[number] if number % 2 == 0 else highs[narrow] - highs[number]
			layouts[number] = [value + delta for value in layout]

		along = [0.0] * count
		for node in range(count):
			values =      sorted(layout[node] for layout in layouts)
			along[node] = (values[1] + values[2]) / 2

		return along

	def _AssignCoordinatesPriority(
		self,
		ranks:       list[list[int]],
		upper:       list[list[int]],
		lower:       list[list[int]],
		vertexCount: int,
		leftExtent:  list[float],
		rightExtent: list[float]
	) -> list[float]:
		"""
		Assign each node a coordinate along its rank (priority method of Sugiyama, Tagawa and Toda).

		Each rank starts packed and centered. Then passes downwards and upwards move each node towards the mean position of
		its neighbours in the previous rank, a last pass towards the mean of all its neighbours. In a rank, the points of
		long edges move first, then the vertices with the most neighbours; a node pushes the nodes, which move after it, but
		never one, which moved before it. At last, the points of each long edge move to their median coordinate, if their
		neighbours leave room for it, so the edge runs straight.

		:param ranks:       The nodes of each rank, in order.
		:param upper:       Neighbours of each node in the rank above, one per edge.
		:param lower:       Neighbours of each node in the rank below, one per edge.
		:param vertexCount: Number of nodes, which are vertices; the following ones are points of long edges.
		:param leftExtent:  Size of each node from its center to its left.
		:param rightExtent: Size of each node from its center to its right.
		:returns:           The coordinate of each node's center along its rank.
		"""
		along = [0.0] * len(upper)

		def separation(left: int, right: int) -> float:
			"""
			Nested function returning the smallest distance between the centers of two neighbouring nodes.

			:param left:  The left node.
			:param right: The right node.
			:returns:     The distance.
			"""
			gap = self._vertexSpacing if left < vertexCount and right < vertexCount else self._edgeSpacing
			return rightExtent[left] + gap + leftExtent[right]

		for rank in ranks:
			coordinate = 0.0
			for order, node in enumerate(rank):
				if order > 0:
					coordinate += separation(rank[order - 1], node)

				along[node] = coordinate

			center = (along[rank[0]] - leftExtent[rank[0]] + along[rank[-1]] + rightExtent[rank[-1]]) / 2
			for node in rank:
				along[node] -= center

		def place(rank: list[int], neighbours: Callable[[int], list[int]]) -> None:
			"""
			Nested function moving the nodes of a rank towards the mean position of their neighbours.

			:param rank:       The nodes of the rank, in order.
			:param neighbours: Function returning the neighbours of a node, which pull it.
			"""
			size = len(rank)
			priority = [
				self._DUMMY_PRIORITY if node >= vertexCount else len(neighbours(node)) for node in rank
			]
			fixed = [False] * size
			for order in sorted(range(size), key=lambda order: (-priority[order], order)):
				node =           rank[order]
				nodeNeighbours = neighbours(node)
				if len(nodeNeighbours) > 0:
					target = sum(along[neighbour] for neighbour in nodeNeighbours) / len(nodeNeighbours)
					if target > along[node]:
						distance = 0.0
						for other in range(order + 1, size):
							distance += separation(rank[other - 1], rank[other])
							if fixed[other]:
								target = min(target, along[rank[other]] - distance)
								break

						along[node] = target
						for other in range(order + 1, size):
							least = along[rank[other - 1]] + separation(rank[other - 1], rank[other])
							if along[rank[other]] >= least:
								break

							along[rank[other]] = least
					elif target < along[node]:
						distance = 0.0
						for other in range(order - 1, -1, -1):
							distance += separation(rank[other], rank[other + 1])
							if fixed[other]:
								target = max(target, along[rank[other]] + distance)
								break

						along[node] = target
						for other in range(order - 1, -1, -1):
							most = along[rank[other + 1]] - separation(rank[other], rank[other + 1])
							if along[rank[other]] <= most:
								break

							along[rank[other]] = most

				fixed[order] = True

		for _ in range(self._PLACEMENT_PASSES):
			for rank in ranks[1:]:
				place(rank, upper.__getitem__)

			for rank in reversed(ranks[:-1]):
				place(rank, lower.__getitem__)

		for rank in ranks:
			place(rank, lambda node: upper[node] + lower[node])

		# Straighten long edges: all points of a long edge move to one coordinate, if their neighbours leave room for it.
		rankOf =  [0] * len(upper)
		orderOf = [0] * len(upper)
		for number, rank in enumerate(ranks):
			for order, node in enumerate(rank):
				rankOf[node] =  number
				orderOf[node] = order

		for node in range(vertexCount):
			for first in lower[node]:
				if first < vertexCount:
					continue

				chain = [first]
				while lower[chain[-1]][0] >= vertexCount:
					chain.append(lower[chain[-1]][0])

				least = -inf
				most =  inf
				for dummy in chain:
					rank =  ranks[rankOf[dummy]]
					order = orderOf[dummy]
					if order > 0:
						least = max(least, along[rank[order - 1]] + separation(rank[order - 1], dummy))

					if order < len(rank) - 1:
						most = min(most, along[rank[order + 1]] - separation(dummy, rank[order + 1]))

				if least <= most:
					coordinates = sorted(along[dummy] for dummy in chain)
					target =      min(max(coordinates[len(coordinates) // 2], least), most)
					for dummy in chain:
						along[dummy] = target

		return along
