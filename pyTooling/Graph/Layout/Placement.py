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
  straight. Like Brandes-Koepf, it measures an edge between its ports. It starts from the Brandes-Koepf coordinates.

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
"""
from typing                import ClassVar

from pyTooling.Decorators  import export
from pyTooling.MetaClasses import ExtendedType


@export
class PlacementMixin(metaclass=ExtendedType, mixin=True, expects=("_vertexSpacing", "_edgeSpacing", "_NetworkSimplex")):
	"""
	A mixin providing the coordinate assignments of a layered layout.

	The host provides the settings ``_vertexSpacing`` (gap between two boxes) and ``_edgeSpacing`` (gap next to a point of
	a long edge), and the network simplex ``_NetworkSimplex``.
	"""

	_EDGE_WEIGHTS: ClassVar[tuple[int, int, int, int]] = (1, 2, 3, 8)  #: Weight of a segment by its kinds of nodes.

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

		The network simplex starts from the coordinates of :meth:`_AssignCoordinatesBrandesKoepf`; each edge's node starts
		at the smaller of its ends' port coordinates.

		:param ranks:       The nodes of each rank, in order.
		:param segments:    The edges between neighbouring ranks: upper node, lower node, and the offset of the edge's
		                    port from the upper and from the lower node's center.
		:param vertexCount: Number of nodes, which are vertices; the following ones are points of long edges.
		:param leftExtent:  Size of each node from its center to its left.
		:param rightExtent: Size of each node from its center to its right.
		:returns:           The coordinate of each node's center along its rank.
		"""
		count =   len(leftExtent)
		initial = self._AssignCoordinatesBrandesKoepf(ranks, segments, vertexCount, leftExtent, rightExtent)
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
			initial.append(min(initial[upper] + upperOffset, initial[lower] + lowerOffset))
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

		return self._NetworkSimplex(count + len(segments), sequence, tails, heads, weights, lengths, initial)[:count]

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
