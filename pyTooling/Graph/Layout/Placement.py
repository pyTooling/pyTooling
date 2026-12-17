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
  towards one side, keeping the smallest distances in each rank: a longest path in the graph of the blocks, without the
  paper's classes, whose shifts Brandes, Walter and Zink corrected in 2020 [#Brandes2020]_. Four such layouts (aligned
  upwards or downwards, compacted to the left or to the right) are balanced: each node gets the mean of its two median
  coordinates. The alignment is port-aware: an edge is straight, if its ports, not its boxes' centers, are above each
  other.
* **Compaction** of the Brandes-Koepf coordinates
  (:attr:`~pyTooling.Graph.Layout.Layered.NodePlacement.BrandesKoepfCompacted`): straight long edges can chain the
  ranks into a staircase, much wider than the widest rank, an effect of the alignment Brandes and Koepf point out
  [#Brandes2001]_. The blocks of straight edges move as a whole; while the narrowest width is more than 1.5 times the
  widest rank, the blocks on the longest paths are cut, so their edges bend. Each block then goes as near to its
  coordinate as the narrowest width allows, and towards the weighted median of its edges' other ends.
* **Network simplex** (Gansner, Koutsofios, North and Vo, 1993 [#Gansner1993]_): the coordinates, for which the edges'
  horizontal extents, weighted by their kind, are the smallest in total, keeping the smallest distances in each rank. An
  edge between two points of a long edge weighs 8, an edge from or to such a point 2, other edges 1, so long edges run
  straight. Like Brandes-Koepf, it measures an edge between its ports. It starts from the Brandes-Koepf coordinates.

All work on the nodes of one component, the vertices numbered from ``0``, followed by the points of long edges, and
on each node's extent to its left and to its right, which includes the room for its self-loops and lanes.

.. seealso::

   :mod:`pyTooling.Graph.Layout.Layered`
      |rarr| The layered layout using this coordinate assignment.

.. rubric:: References

.. [#Brandes2001] U. Brandes, B. Koepf: *Fast and Simple Horizontal Coordinate Assignment*. Graph Drawing (GD 2001),
   Lecture Notes in Computer Science 2265, Springer, 2002, pp. 31-44, :doi:`10.1007/3-540-45848-4_3`.
.. [#Brandes2020] U. Brandes, J. Walter, J. Zink: *Erratum: Fast and Simple Horizontal Coordinate Assignment*. arXiv
   preprint 2008.01252, 2020, :doi:`10.48550/arXiv.2008.01252`.
.. [#Gansner1993] E. R. Gansner, E. Koutsofios, S. C. North, K.-P. Vo: *A technique for drawing directed graphs*. IEEE
   Transactions on Software Engineering 19 (3), 1993, pp. 214-230, :doi:`10.1109/32.221135`.
"""
from typing                 import ClassVar, Optional as Nullable

from pyTooling.Decorators   import export
from pyTooling.MetaClasses  import ExtendedType
from pyTooling.Graph.Layout import LayoutError


@export
class PlacementMixin(metaclass=ExtendedType, mixin=True, expects=("_vertexSpacing", "_edgeSpacing", "_NetworkSimplex")):
	"""
	A mixin providing the coordinate assignments of a layered layout.

	The host provides the settings ``_vertexSpacing`` (gap between two boxes) and ``_edgeSpacing`` (gap next to a point of
	a long edge), and the network simplex ``_NetworkSimplex``.
	"""

	_EDGE_WEIGHTS:      ClassVar[tuple[int, int, int, int]] = (1, 2, 3, 8)  #: Weight of a segment by its kinds of nodes.
	_COMPACTION_RATIO:  ClassVar[float]                     = 1.5           #: Width of a compaction per widest rank.
	_COMPACTION_SWEEPS: ClassVar[int]                       = 4             #: Sweeps moving a compaction's blocks.

	def _AssignCoordinatesNetworkSimplex(
		self,
		ranks:       list[list[int]],
		segments:    list[tuple[int, int, float, float]],
		vertexCount: int,
		leftExtent:  list[float],
		rightExtent: list[float],
		separations: Nullable[list[tuple[int, int, float]]]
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

		Separations, e.g. the borders of group frames, replace the chains of the ranks' nodes: they are edges of weight
		``0`` between the nodes and further variables, numbered after the nodes. The start is then moved apart by
		:meth:`_SeparateCoordinates`.

		:param ranks:       The nodes of each rank, in order.
		:param segments:    The edges between neighbouring ranks: upper node, lower node, and the offset of the edge's
		                    port from the upper and from the lower node's center.
		:param vertexCount: Number of nodes, which are vertices; the following ones are points of long edges.
		:param leftExtent:  Size of each node from its center to its left.
		:param rightExtent: Size of each node from its center to its right.
		:param separations: The smallest distances as tail, head and length, which replace the chains of the ranks; or
		                    ``None``.
		:returns:           The coordinate of each node's center along its rank.
		"""
		count =   len(leftExtent)
		initial = self._AssignCoordinatesBrandesKoepf(ranks, segments, vertexCount, leftExtent, rightExtent)
		tails:   list[int]   = []
		heads:   list[int]   = []
		weights: list[float] = []
		lengths: list[float] = []
		if separations is None:
			for rank in ranks:
				for left, right in zip(rank, rank[1:]):
					gap = self._vertexSpacing if left < vertexCount and right < vertexCount else self._edgeSpacing
					tails.append(left)
					heads.append(right)
					weights.append(0)
					lengths.append(rightExtent[left] + gap + leftExtent[right])
		else:
			initial = self._SeparateCoordinates(initial, separations)
			for tail, head, length in separations:
				tails.append(tail)
				heads.append(head)
				weights.append(0)
				lengths.append(length)

		variableCount = len(initial)
		for number, (upper, lower, upperOffset, lowerOffset) in enumerate(segments):
			weight = self._EDGE_WEIGHTS[2 * (upper >= vertexCount) + (lower >= vertexCount)]
			initial.append(min(initial[upper] + upperOffset, initial[lower] + lowerOffset))
			for node, offset in (
				(upper, upperOffset),
				(lower, lowerOffset)
			):
				tails.append(variableCount + number)
				heads.append(node)
				weights.append(weight)
				lengths.append(-offset)

		sequence = list(range(variableCount, variableCount + len(segments)))
		for rank in ranks:
			sequence.extend(rank)

		sequence.extend(range(count, variableCount))
		return self._NetworkSimplex(
			variableCount + len(segments), sequence, tails, heads, weights, lengths, initial
		)[:count]

	@staticmethod
	def _SeparateCoordinates(along: list[float], separations: list[tuple[int, int, float]]) -> list[float]:
		"""
		Move coordinates apart, so that they keep the smallest distances given as separations (a longest path).

		Each separation's head is at least its length after its tail. In an order, in which every separation points
		forwards, each coordinate moves to the largest one its tails allow, if that is larger. A further variable, which
		has no tail, gets the largest coordinate its heads allow.

		:param along:        The coordinate of each node.
		:param separations:  The smallest distances as tail, head and length, between the nodes and further variables,
		                     numbered after the nodes.
		:returns:            The coordinates of the nodes and the further variables.
		:raises LayoutError: If the separations form a cycle.
		"""
		count =      max([len(along) - 1] + [max(tail, head) for tail, head, _ in separations]) + 1
		coordinate = list(along) + [float("-inf")] * (count - len(along))
		inDegree =   [0] * count
		successors:   list[list[tuple[int, float]]] = [[] for _ in range(count)]
		predecessors: list[list[tuple[int, float]]] = [[] for _ in range(count)]
		for tail, head, length in separations:
			successors[tail].append((head, length))
			predecessors[head].append((tail, length))
			inDegree[head] += 1

		sequence = [node for node in range(count) if inDegree[node] == 0]
		for node in sequence:
			for head, _ in successors[node]:
				inDegree[head] -= 1
				if inDegree[head] == 0:
					sequence.append(head)

		if len(sequence) < count:
			ex = LayoutError("Separations form a cycle.")
			ex.add_note(f"Got {count - len(sequence)} variables on or after a cycle.")
			raise ex

		for node in sequence:
			for tail, length in predecessors[node]:
				coordinate[node] = max(coordinate[node], coordinate[tail] + length)

		for node in reversed(sequence):
			if coordinate[node] == float("-inf"):
				coordinate[node] = min(coordinate[head] - length for head, length in successors[node])

		return coordinate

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

	def _CompactCoordinates(
		self,
		along:       list[float],
		ranks:       list[list[int]],
		segments:    list[tuple[int, int, float, float]],
		vertexCount: int,
		leftExtent:  list[float],
		rightExtent: list[float]
	) -> list[float]:
		"""
		Narrow a coordinate assignment: blocks of straight edges move as a whole, blocks on its widest paths are cut.

		A block is a chain of nodes, whose edges run straight: each node's only straight edge leads to the next node, the
		next node's only straight edge comes from it. The narrowest width with these blocks is the longest path in the
		graph of the blocks, whose edges keep the smallest distances in each rank. While this width is more than
		:attr:`_COMPACTION_RATIO` times the widest rank, each block on a longest path is cut between a rank, where the
		path enters it, and a rank, where the path leaves it. The cut edge is the one of the smallest weight, nearest to
		the middle of the two ranks.

		Each block then takes its coordinate in the narrowest width, as near to its given coordinate as the blocks of the
		longest paths allow, and is moved :attr:`_COMPACTION_SWEEPS` times towards the weighted median of its other edges'
		ends, as far as its neighbours allow.

		:param along:       The coordinate of each node's center along its rank.
		:param ranks:       The nodes of each rank, in order.
		:param segments:    The edges between neighbouring ranks: upper node, lower node, and the offset of the edge's
		                    port from the upper and from the lower node's center.
		:param vertexCount: Number of nodes, which are vertices; the following ones are points of long edges.
		:param leftExtent:  Size of each node from its center to its left.
		:param rightExtent: Size of each node from its center to its right.
		:returns:           The coordinate of each node's center along its rank.
		"""
		count =  len(along)
		rankOf = [0] * count
		for number, rank in enumerate(ranks):
			for node in rank:
				rankOf[node] = number

		weights = [
			self._EDGE_WEIGHTS[2 * (upper >= vertexCount) + (lower >= vertexCount)] for upper, lower, _, _ in segments
		]

		def separation(left: int, right: int) -> float:
			"""
			Nested function returning the smallest distance between the centers of two neighbouring nodes.

			:param left:  The left node.
			:param right: The right node.
			:returns:     The distance.
			"""
			gap = self._vertexSpacing if left < vertexCount and right < vertexCount else self._edgeSpacing
			return rightExtent[left] + gap + leftExtent[right]

		target = self._COMPACTION_RATIO * max(
			leftExtent[rank[0]] + sum(separation(left, right) for left, right in zip(rank, rank[1:])) + rightExtent[rank[-1]]
			for rank in ranks
		)

		# Blocks: each node's link is the straight edge to the next node of its block.
		straightBelow = [0] * count
		straightAbove = [0] * count
		below =         [-1] * count
		for number, (upper, lower, upperOffset, lowerOffset) in enumerate(segments):
			if abs(along[upper] + upperOffset - along[lower] - lowerOffset) <= 1e-6:
				straightBelow[upper] += 1
				straightAbove[lower] += 1
				below[upper] = number

		link = [-1] * count
		for node in range(count):
			if straightBelow[node] == 1 and straightAbove[segments[below[node]][1]] == 1:
				link[node] = below[node]

		while True:
			block =  list(range(count))
			offset = [0.0] * count
			for rank in ranks:
				for node in rank:
					if link[node] >= 0:
						_, lower, upperOffset, lowerOffset = segments[link[node]]
						block[lower] =  block[node]
						offset[lower] = offset[node] + upperOffset - lowerOffset

			# Longest paths: the earliest and the latest coordinate of each block within the narrowest width.
			successors: list[list[tuple[int, float, int, int]]] = [[] for _ in range(count)]

			blocks =   [node for node in range(count) if block[node] == node]
			lowest =   [float("-inf")] * count
			reach =    [float("-inf")] * count
			inDegree = [0] * count
			for node in range(count):
				lowest[block[node]] = max(lowest[block[node]], leftExtent[node] - offset[node])
				reach[block[node]] =  max(reach[block[node]], offset[node] + rightExtent[node])

			for rank in ranks:
				for left, right in zip(rank, rank[1:]):
					distance = offset[left] + separation(left, right) - offset[right]
					successors[block[left]].append((block[right], distance, left, right))
					inDegree[block[right]] += 1

			sequence = [node for node in blocks if inDegree[node] == 0]
			for node in sequence:
				for successor, _, _, _ in successors[node]:
					inDegree[successor] -= 1
					if inDegree[successor] == 0:
						sequence.append(successor)

			earliest = list(lowest)
			for node in sequence:
				for successor, distance, _, _ in successors[node]:
					earliest[successor] = max(earliest[successor], earliest[node] + distance)

			width =  max(earliest[node] + reach[node] for node in blocks)
			latest = [width - extent for extent in reach]
			for node in reversed(sequence):
				for successor, distance, _, _ in successors[node]:
					latest[node] = min(latest[node], latest[successor] - distance)

			if width <= target + 1e-6:
				break

			# The ranks, where a longest path enters (from the left border or a left neighbour) or leaves a block.
			entering: dict[int, set[int]] = {}
			leaving:  dict[int, set[int]] = {}
			for node in range(count):
				root = block[node]
				if latest[root] - earliest[root] <= 1e-6:
					if earliest[root] + offset[node] - leftExtent[node] <= 1e-6:
						entering.setdefault(root, set()).add(rankOf[node])

					if width - earliest[root] - offset[node] - rightExtent[node] <= 1e-6:
						leaving.setdefault(root, set()).add(rankOf[node])

			for node in blocks:
				if latest[node] - earliest[node] <= 1e-6:
					for successor, distance, left, right in successors[node]:
						if (
							latest[successor] - earliest[successor] <= 1e-6 and
							earliest[successor] - earliest[node] - distance <= 1e-6
						):
							leaving.setdefault(node, set()).add(rankOf[left])
							entering.setdefault(successor, set()).add(rankOf[right])

			cuts: list[int] = []
			for root, enters in entering.items():
				leaves = leaving.get(root, set())
				if len(leaves) == 0:
					continue

				links: dict[int, int] = {}
				node = root
				while link[node] >= 0:
					links[rankOf[node]] = link[node]
					node =                segments[link[node]][1]

				events = sorted(enters | leaves)
				for upperRank, lowerRank in zip(events, events[1:]):
					if (upperRank in enters and lowerRank in leaves) or (upperRank in leaves and lowerRank in enters):
						cuts.append(min(
							(links[number] for number in range(upperRank, lowerRank)),
							key=lambda edge: (weights[edge], abs(2 * rankOf[segments[edge][0]] + 1 - upperRank - lowerRank))
						))

			if len(cuts) == 0:
				break

			for number in cuts:
				link[segments[number][0]] = -1

		# Placement: each block as near to its given coordinate as its earliest and latest coordinates allow, centered.
		low =        min(along[node] - leftExtent[node] for node in range(count))
		high =       max(along[node] + rightExtent[node] for node in range(count))
		move =       (width - high - low) / 2
		coordinate = [min(max(along[node] + move, earliest[node]), latest[node]) for node in range(count)]

		predecessors: list[list[tuple[int, float]]]      = [[] for _ in range(count)]
		ends:         list[list[tuple[int, float, int]]] = [[] for _ in range(count)]
		for node in blocks:
			for successor, distance, _, _ in successors[node]:
				predecessors[successor].append((node, distance))

		for number, (upper, lower, upperOffset, lowerOffset) in enumerate(segments):
			if block[upper] != block[lower]:
				delta = offset[lower] + lowerOffset - offset[upper] - upperOffset
				ends[block[upper]].append((block[lower], delta, weights[number]))
				ends[block[lower]].append((block[upper], -delta, weights[number]))

		for sweep in range(self._COMPACTION_SWEEPS):
			for node in (sequence if sweep % 2 == 0 else reversed(sequence)):
				if len(ends[node]) == 0:
					continue

				minimum = lowest[node]
				for predecessor, distance in predecessors[node]:
					minimum = max(minimum, coordinate[predecessor] + distance)

				maximum = width - reach[node]
				for successor, distance, _, _ in successors[node]:
					maximum = min(maximum, coordinate[successor] - distance)

				targets =     sorted((coordinate[other] + delta, weight) for other, delta, weight in ends[node])
				total =       sum(weight for _, weight in targets)
				median =      targets[-1][0]
				accumulated = 0
				for value, weight in targets:
					accumulated += weight
					if 2 * accumulated >= total:
						median = value
						break

				coordinate[node] = min(max(median, minimum), maximum)

		return [coordinate[block[node]] + offset[node] for node in range(count)]
