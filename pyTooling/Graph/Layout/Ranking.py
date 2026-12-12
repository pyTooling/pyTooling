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
Rank assignment of a layered graph layout: each node gets a rank, so that each edge points from a rank to a later
one.

:class:`RankingMixin` provides the algorithms :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout` chooses from by its
:class:`~pyTooling.Graph.Layout.Layered.Ranking` setting:

* **Longest path:** each node goes into the rank after its deepest predecessor, then moves between its predecessors
  and successors, while that shortens its edges in total. Fast, but long edges stay long, if a node has as many
  predecessors as successors.
* **Network simplex** (Gansner, Koutsofios, North and Vo, 1993 [#Gansner1993]_): the ranks, for which the edges span as
  few ranks as possible in total, so the layout gets few points of long edges. Afterwards, a node with as many inbound
  as outbound edges moves to the rank with the fewest nodes, which keeps its edges as short.

Both work on the nodes of one component, numbered from ``0``, and on edges as pairs of node numbers, which already point
forwards in an order of the nodes (cycles broken).

.. seealso::

   :mod:`pyTooling.Graph.Layout.Layered`
      |rarr| The layered layout using this rank assignment.

.. rubric:: References

.. [#Gansner1993] E. R. Gansner, E. Koutsofios, S. C. North, K.-P. Vo: *A technique for drawing directed graphs*. IEEE
   Transactions on Software Engineering 19 (3), 1993, pp. 214-230,
   `doi:10.1109/32.221135 <https://doi.org/10.1109/32.221135>`__.
"""
from bisect                import bisect_left
from typing                import ClassVar

from pyTooling.Decorators  import export
from pyTooling.MetaClasses import ExtendedType


@export
class RankingMixin(metaclass=ExtendedType, mixin=True):
	"""
	A mixin providing the rank assignments of a layered layout.

	The methods get the nodes and edges of one component and return the rank of each node; the first rank is ``0`` and
	no rank is empty. :meth:`_NetworkSimplex` solves the general problem behind the network simplex ranking: ranks for
	edges of any weight and minimal length.
	"""

	_SEARCH_SIZE:   ClassVar[int] = 30       #: Negative cut values compared for the leaving edge (network simplex).
	_LABEL_SPACING: ClassVar[int] = 1 << 32  #: Distance of the tree's labels after a relabelling (network simplex).

	@staticmethod
	def _AssignRanksLongestPath(count: int, sequence: list[int], oriented: list[tuple[int, int]]) -> list[int]:
		"""
		Assign each node to a rank by the longest path to it, then move nodes, while that shortens their edges.

		Each node starts in the rank after its deepest predecessor. Then each node moves between its predecessors and
		successors to the end with more edges, while that shortens its edges in total, until no node moves. Empty ranks are
		removed.

		:param count:    Number of nodes.
		:param sequence: The nodes in an order, in which every edge points forwards.
		:param oriented: Edges as pairs of the earlier and the later node.
		:returns:        The rank of each node.
		"""
		successors:   list[list[int]] = [[] for _ in range(count)]
		predecessors: list[list[int]] = [[] for _ in range(count)]
		for top, bottom in oriented:
			successors[top].append(bottom)
			predecessors[bottom].append(top)

		rank = [0] * count
		for node in sequence:
			for predecessor in predecessors[node]:
				rank[node] = max(rank[node], rank[predecessor] + 1)

		deepest = max(rank, default=0)
		moved =   True
		while moved:
			moved = False
			for node in sequence:
				inCount =  len(predecessors[node])
				outCount = len(successors[node])
				if outCount > inCount:
					target = min((rank[successor] for successor in successors[node]), default=deepest + 1) - 1
				elif inCount > outCount:
					target = max((rank[predecessor] for predecessor in predecessors[node]), default=-1) + 1
				else:
					continue

				if target != rank[node]:
					rank[node] = target
					moved =      True

		used =    sorted(set(rank))
		compact = {value: number for number, value in enumerate(used)}
		return [compact[value] for value in rank]

	@classmethod
	def _AssignRanksNetworkSimplex(cls, count: int, sequence: list[int], oriented: list[tuple[int, int]]) -> list[int]:
		"""
		Assign each node to a rank, so that the edges span as few ranks as possible in total (network simplex).

		The ranks are the optimal ranks of :meth:`_NetworkSimplex` for edges of length ``1``, parallel edges counting as
		one edge of their number as weight. Afterwards, each node with as many inbound as outbound edges moves to the
		possible rank with the fewest nodes, which keeps its edges as short.

		:param count:    Number of nodes, which the edges connect to one component.
		:param sequence: The nodes in an order, in which every edge points forwards.
		:param oriented: Edges as pairs of the earlier and the later node; parallel edges allowed, no self-loops.
		:returns:        The rank of each node.
		"""
		weights: dict[tuple[int, int], int] = {}
		for pair in oriented:
			weights[pair] = weights.get(pair, 0) + 1

		tails:  list[int] = []
		heads:  list[int] = []
		weight: list[int] = []
		for (top, bottom), multiplicity in weights.items():
			tails.append(top)
			heads.append(bottom)
			weight.append(multiplicity)

		rank = cls._NetworkSimplex(count, sequence, tails, heads, weight, [1] * len(tails), [0] * count)

		# Balance: a node with as many inbound as outbound edges goes to the possible rank with the fewest nodes.
		least =     min(rank)
		rank =      [value - least for value in rank]
		inWeight =  [0] * count
		outWeight = [0] * count
		incident: list[list[int]] = [[] for _ in range(count)]
		for edge in range(len(tails)):
			outWeight[tails[edge]] += weight[edge]
			inWeight[heads[edge]] +=  weight[edge]
			incident[tails[edge]].append(edge)
			incident[heads[edge]].append(edge)

		rankSizes: dict[int, int] = {}
		for value in rank:
			rankSizes[value] = rankSizes.get(value, 0) + 1

		for node in sequence:
			if inWeight[node] == outWeight[node] and inWeight[node] > 0:
				first =    max(rank[tails[edge]] + 1 for edge in incident[node] if heads[edge] == node)
				last =     min(rank[heads[edge]] - 1 for edge in incident[node] if tails[edge] == node)
				best =     rank[node]
				bestSize = rankSizes[best] - 1
				for candidate in range(first, last + 1):
					if rankSizes.get(candidate, 0) < bestSize:
						best =     candidate
						bestSize = rankSizes[candidate]

				if best != rank[node]:
					rankSizes[rank[node]] -= 1
					rankSizes[best] = rankSizes.get(best, 0) + 1
					rank[node] =      best

		used =    sorted(set(rank))
		compact = {value: number for number, value in enumerate(used)}
		return [compact[value] for value in rank]

	@classmethod
	def _NetworkSimplex(
		cls,
		count:    int,
		sequence: list[int],
		tails:    list[int],
		heads:    list[int],
		weights:  list[float],
		lengths:  list[float],
		initial:  list[float]
	) -> list[float]:
		"""
		Return ranks of the nodes, which minimize the weighted lengths of the edges (network simplex).

		The algorithm of Gansner, Koutsofios, North and Vo finds ranks, so that each edge is at least as long as its minimal
		length (its head's rank minus its tail's rank), and the sum of the edges' lengths times their weights is the
		smallest. It starts with each node at its initial rank, raised to the smallest rank its inbound edges allow, and
		builds a spanning tree of edges of their minimal length (tight edges), moving parts of the tree, until every node is
		in it. Then it exchanges a tree edge, whose cut value is negative (moving the nodes on its one side would shorten
		the edges), with the non-tree edge of the least slack across the same cut, until no cut value is negative. Like
		Graphviz, it takes the most negative of the next :attr:`_SEARCH_SIZE` negative cut values, searching on from the
		previous exchange, and ends the search for the entering edge at an edge of slack ``0``. The tree is kept as a list
		of its nodes in postorder with increasing labels, a subtree as a slice of it, so the labels tell, which side of a
		tree edge a node is on; an exchange updates the cut values on the tree path between the entering edge's ends, and
		moves the subtree below the leaving edge, rooted anew, into the gap before the entering edge's other end, so only
		the subtree's nodes get new labels. All nodes get new labels, when a gap is too small.

		:param count:    Number of nodes, which the edges connect to one component.
		:param sequence: The nodes in an order, in which every edge points forwards.
		:param tails:    The tail of each edge.
		:param heads:    The head of each edge.
		:param weights:  The weight of each edge, ``0`` or more.
		:param lengths:  The minimal length of each edge; it may be negative.
		:param initial:  The rank of each node to start with.
		:returns:        The rank of each node.
		"""
		edgeCount = len(tails)
		incident: list[list[int]] = [[] for _ in range(count)]
		for edge in range(edgeCount):
			incident[tails[edge]].append(edge)
			incident[heads[edge]].append(edge)

		rank = list(initial)
		for node in sequence:
			for edge in incident[node]:
				if heads[edge] == node and rank[tails[edge]] + lengths[edge] > rank[node]:
					rank[node] = rank[tails[edge]] + lengths[edge]

		# Feasible tree: grow a tree of tight edges from the first node; while nodes are missing, move the tree towards
		# the nearest node outside of it, so the edge to that node becomes tight.
		root =         sequence[0]
		inTree =       [False] * count
		treeEdge =     [False] * edgeCount
		treeNodes =    [root]
		inTree[root] = True

		def grow() -> None:
			"""
			Nested function adding every node to the tree, which a tight edge connects to it.
			"""
			stack = list(treeNodes)
			while len(stack) > 0:
				node = stack.pop()
				for edge in incident[node]:
					other = heads[edge] if tails[edge] == node else tails[edge]
					if not inTree[other] and abs(rank[heads[edge]] - rank[tails[edge]] - lengths[edge]) < 1e-9:
						inTree[other] =  True
						treeEdge[edge] = True
						treeNodes.append(other)
						stack.append(other)

		grow()
		while len(treeNodes) < count:
			nearest =      -1
			nearestSlack = 0.0
			for edge in range(edgeCount):
				if inTree[tails[edge]] != inTree[heads[edge]]:
					slack = rank[heads[edge]] - rank[tails[edge]] - lengths[edge]
					if nearest < 0 or slack < nearestSlack:
						nearest =      edge
						nearestSlack = slack

			delta = nearestSlack if inTree[tails[nearest]] else -nearestSlack
			for node in treeNodes:
				rank[node] += delta

			grow()

		treeAdjacent: list[list[int]] = [[] for _ in range(count)]
		treeEdges:    list[int]       = []
		treeIndex:    list[int]       = [-1] * edgeCount
		for edge in range(edgeCount):
			if treeEdge[edge]:
				treeAdjacent[tails[edge]].append(edge)
				treeAdjacent[heads[edge]].append(edge)
				treeIndex[edge] = len(treeEdges)
				treeEdges.append(edge)

		outbound: list[list[int]] = [[] for _ in range(count)]
		inbound:  list[list[int]] = [[] for _ in range(count)]
		for edge in range(edgeCount):
			outbound[tails[edge]].append(edge)
			inbound[heads[edge]].append(edge)

		# Tree in postorder: a subtree is a slice of 'order', from its first node to its root. The labels increase along
		# 'order' with gaps, so a moved subtree gets new labels without changing the others.
		parentEdge = [-1] * count
		firstNode =  list(range(count))
		order:  list[int] = []
		starts: list[int] = [0]
		stack =             [(root, -1, iter(treeAdjacent[root]))]
		while len(stack) > 0:
			node, parent, edges = stack[-1]
			for edge in edges:
				if edge != parent:
					child =             tails[edge] + heads[edge] - node
					parentEdge[child] = edge
					stack.append((child, edge, iter(treeAdjacent[child])))
					starts.append(len(order))
					break
			else:
				begin = starts.pop()
				if begin < len(order):
					firstNode[node] = order[begin]

				order.append(node)
				stack.pop()

		labels = [(index + 1) * cls._LABEL_SPACING for index in range(count)]
		label =  [0] * count
		for node, value in zip(order, labels):
			label[node] = value

		# Cut value of a tree edge: weight of the edges from its tail's side to its head's side, minus the opposite ones;
		# in postorder, each node after the nodes below it.
		cut: list[float] = [0] * edgeCount
		for child in order[:-1]:
			edge =        parentEdge[child]
			childIsTail = tails[edge] == child
			value =       weights[edge]
			for other in incident[child]:
				if other != edge:
					if (tails[other] == child) is childIsTail:
						value += weights[other]
						if treeEdge[other]:
							value -= cut[other]
					else:
						value -= weights[other]
						if treeEdge[other]:
							value += cut[other]

			cut[edge] = value

		def update(node: int, other: int, value: float, direction: bool) -> None:
			"""
			Nested function adding a cut value to the tree edges from a node upwards, until the other node is below.

			:param node:      The node to start at.
			:param other:     The node, whose ancestor ends the walk.
			:param value:     The cut value of the leaving edge.
			:param direction: If ``True``, the value is added to edges pointing upwards, else to edges pointing downwards.
			"""
			while not label[firstNode[node]] <= label[other] <= label[node]:
				edge = parentEdge[node]
				if (node == tails[edge]) is direction:
					cut[edge] += value
				else:
					cut[edge] -= value

				node = tails[edge] + heads[edge] - node

		def renewFirstNodes(node: int) -> None:
			"""
			Nested function setting the first node of a subtree from its children, and of its ancestors, while it changes.

			:param node: The subtree's root.
			"""
			while True:
				parent =      parentEdge[node]
				lowest =      node
				lowestLabel = label[node]
				for edge in treeAdjacent[node]:
					if edge != parent:
						childFirst = firstNode[tails[edge] + heads[edge] - node]
						if label[childFirst] < lowestLabel:
							lowest =      childFirst
							lowestLabel = label[childFirst]

				if firstNode[node] == lowest or parent < 0:
					firstNode[node] = lowest
					return

				firstNode[node] = lowest
				node =            tails[parent] + heads[parent] - node

		treeCount = len(treeEdges)
		start =     0
		while True:
			# Leaving edge: the most negative cut value among the next ones found, searching on from the last exchange.
			leaving = -1
			found =   0
			for step in range(treeCount):
				edge = treeEdges[(start + step) % treeCount]
				if cut[edge] < -1e-9:
					if leaving < 0 or cut[edge] < cut[leaving]:
						leaving = edge

					found += 1
					if found == cls._SEARCH_SIZE:
						break

			if leaving < 0:
				break

			start = (start + step) % treeCount

			# The side of the leaving edge, which is a subtree, decides the direction of the entering edge; an entering edge
			# of slack 0 ends the search.
			if label[tails[leaving]] > label[heads[leaving]]:
				subtree = heads[leaving]
				flip =    True
			else:
				subtree = tails[leaving]
				flip =    False

			low =           label[firstNode[subtree]]
			high =          label[subtree]
			first =         bisect_left(labels, low)
			last =          bisect_left(labels, high)
			nodes =         order[first:last + 1]
			crossing =      outbound if flip else inbound
			outer =         heads if flip else tails
			entering =      -1
			enteringSlack = 0.0
			for node in nodes:
				for edge in crossing[node]:
					if not low <= label[outer[edge]] <= high:
						slack = rank[heads[edge]] - rank[tails[edge]] - lengths[edge]
						if entering < 0 or slack < enteringSlack:
							entering =      edge
							enteringSlack = slack

				if entering >= 0 and enteringSlack < 1e-9:
					break

			# Move the subtree, so the entering edge becomes tight, then exchange the edges.
			if enteringSlack != 0:
				delta = enteringSlack if flip else -enteringSlack
				for node in nodes:
					rank[node] += delta

			value = cut[leaving]
			update(tails[entering], heads[entering], value, True)
			update(heads[entering], tails[entering], value, False)
			cut[entering] =                  -value
			cut[leaving] =                   0
			treeIndex[entering] =            treeIndex[leaving]
			treeEdges[treeIndex[entering]] = entering
			treeAdjacent[tails[leaving]].remove(leaving)
			treeAdjacent[heads[leaving]].remove(leaving)
			treeAdjacent[tails[entering]].append(entering)
			treeAdjacent[heads[entering]].append(entering)

			# The subtree, rooted anew at the entering edge's inner end: for each node on the tree path from there up to the
			# subtree's root, the part of its old subtree without the path's lower part, from the top down, then the inner
			# end's old subtree. It goes right before the entering edge's outer end, labelled within the gap there.
			inner =   tails[entering] if flip else heads[entering]
			outside = heads[entering] if flip else tails[entering]
			above =   tails[leaving] + heads[leaving] - subtree
			path =    [inner]
			while path[-1] != subtree:
				edge = parentEdge[path[-1]]
				path.append(tails[edge] + heads[edge] - path[-1])

			ends =   [bisect_left(labels, label[node]) for node in path]
			begins = [bisect_left(labels, label[firstNode[node]]) for node in path]
			moved =  []
			for index in range(len(path) - 1, 0, -1):
				moved.extend(order[begins[index]:begins[index - 1]])
				moved.extend(order[ends[index - 1] + 1:ends[index] + 1])

			moved.extend(order[begins[0]:ends[0] + 1])
			del order[first:last + 1]
			del labels[first:last + 1]
			for index in range(len(path) - 1, 0, -1):
				parentEdge[path[index]] = parentEdge[path[index - 1]]

			parentEdge[inner] = entering
			for node in path:
				firstNode[node] = moved[0]

			position =    bisect_left(labels, label[outside])
			predecessor = labels[position - 1] if position > 0 else 0
			gap =         (label[outside] - predecessor) // (len(moved) + 1)

			order[position:position] = moved
			if gap > 0:
				movedLabels =               [predecessor + gap * (index + 1) for index in range(len(moved))]
				labels[position:position] = movedLabels
				for node, value in zip(moved, movedLabels):
					label[node] = value
			else:
				labels[:] = [(index + 1) * cls._LABEL_SPACING for index in range(count)]
				for node, value in zip(order, labels):
					label[node] = value

			renewFirstNodes(above)
			renewFirstNodes(outside)

		return rank
