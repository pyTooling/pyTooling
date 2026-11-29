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
Layer assignment of a layered graph layout: each node gets a layer, so that each edge points from a layer to a later
one.

:class:`RankingMixin` provides the algorithms :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout` chooses from by its
:class:`~pyTooling.Graph.Layout.Layered.Layering` setting:

* **Longest path:** each node goes into the layer after its deepest predecessor, then moves between its predecessors
  and successors, while that shortens its edges in total. Fast, but long edges stay long, if a node has as many
  predecessors as successors.
* **Network simplex** (Gansner, Koutsofios, North and Vo, 1993): the layers, for which the edges span as few layers as
  possible in total, so the layout gets few points of long edges. Afterwards, a node with as many inbound as outbound
  edges moves to the layer with the fewest nodes, which keeps its edges as short.

Both work on the nodes of one component, numbered from ``0``, and on edges as pairs of node numbers, which already point
forwards in an order of the nodes (cycles broken).

.. seealso::

   :mod:`pyTooling.Graph.Layout.Layered`
      |rarr| The layered layout using this layer assignment.
"""
from pyTooling.Decorators  import export
from pyTooling.MetaClasses import ExtendedType


@export
class RankingMixin(metaclass=ExtendedType, mixin=True):
	"""
	A mixin providing the layer assignments of a layered layout.

	The methods are static: they get the nodes and edges of one component and return the layer of each node; the first
	layer is ``0`` and no layer is empty.
	"""

	@staticmethod
	def _AssignLayersLongestPath(count: int, sequence: list[int], oriented: list[tuple[int, int]]) -> list[int]:
		"""
		Assign each node to a layer by the longest path to it, then move nodes, while that shortens their edges.

		Each node starts in the layer after its deepest predecessor. Then each node moves between its predecessors and
		successors to the end with more edges, while that shortens its edges in total, until no node moves. Empty layers are
		removed.

		:param count:    Number of nodes.
		:param sequence: The nodes in an order, in which every edge points forwards.
		:param oriented: Edges as pairs of the earlier and the later node.
		:returns:        The layer of each node.
		"""
		successors: list[list[int]] = [[] for _ in range(count)]
		predecessors: list[list[int]] = [[] for _ in range(count)]
		for top, bottom in oriented:
			successors[top].append(bottom)
			predecessors[bottom].append(top)

		layer = [0] * count
		for node in sequence:
			for predecessor in predecessors[node]:
				layer[node] = max(layer[node], layer[predecessor] + 1)

		deepest = max(layer, default=0)
		moved =   True
		while moved:
			moved = False
			for node in sequence:
				inCount =  len(predecessors[node])
				outCount = len(successors[node])
				if outCount > inCount:
					target = min((layer[successor] for successor in successors[node]), default=deepest + 1) - 1
				elif inCount > outCount:
					target = max((layer[predecessor] for predecessor in predecessors[node]), default=-1) + 1
				else:
					continue

				if target != layer[node]:
					layer[node] = target
					moved =       True

		used =    sorted(set(layer))
		compact = {value: number for number, value in enumerate(used)}
		return [compact[value] for value in layer]

	@staticmethod
	def _AssignLayersNetworkSimplex(count: int, sequence: list[int], oriented: list[tuple[int, int]]) -> list[int]:
		"""
		Assign each node to a layer, so that the edges span as few layers as possible in total (network simplex).

		The algorithm of Gansner, Koutsofios, North and Vo starts with each node in the layer after its deepest
		predecessor, and builds a spanning tree of edges spanning one layer (tight edges), moving parts of the tree, until
		every node is in it. Then it exchanges a tree edge, whose cut value is negative (moving the nodes on its one side
		would shorten the edges), with the non-tree edge spanning the fewest layers across the same cut, until no cut value
		is negative. Parallel edges count as one edge of their number as weight. At last, each node with as many inbound as
		outbound edges moves to the possible layer with the fewest nodes.

		:param count:    Number of nodes, which the edges connect to one component.
		:param sequence: The nodes in an order, in which every edge points forwards.
		:param oriented: Edges as pairs of the earlier and the later node; parallel edges allowed, no self-loops.
		:returns:        The layer of each node.
		"""
		weights: dict[tuple[int, int], int] = {}
		for pair in oriented:
			weights[pair] = weights.get(pair, 0) + 1

		tails: list[int] = []
		heads: list[int] = []
		weight: list[int] = []
		for (top, bottom), multiplicity in weights.items():
			tails.append(top)
			heads.append(bottom)
			weight.append(multiplicity)

		edgeCount = len(tails)
		incident: list[list[int]] = [[] for _ in range(count)]
		for edge in range(edgeCount):
			incident[tails[edge]].append(edge)
			incident[heads[edge]].append(edge)

		rank = [0] * count
		for node in sequence:
			for edge in incident[node]:
				if heads[edge] == node:
					rank[node] = max(rank[node], rank[tails[edge]] + 1)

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
					if not inTree[other] and rank[heads[edge]] - rank[tails[edge]] == 1:
						inTree[other] =  True
						treeEdge[edge] = True
						treeNodes.append(other)
						stack.append(other)

		grow()
		while len(treeNodes) < count:
			nearest =      -1
			nearestSlack = 0
			for edge in range(edgeCount):
				if inTree[tails[edge]] != inTree[heads[edge]]:
					slack = rank[heads[edge]] - rank[tails[edge]] - 1
					if nearest < 0 or slack < nearestSlack:
						nearest =      edge
						nearestSlack = slack

			delta = nearestSlack if inTree[tails[nearest]] else -nearestSlack
			for node in treeNodes:
				rank[node] += delta

			grow()

		# Number the tree from the root: 'low' and 'lim' (postorder) tell, if a node is in the subtree of another one.
		treeAdjacent: list[list[int]] = [[] for _ in range(count)]
		for edge in range(edgeCount):
			if treeEdge[edge]:
				treeAdjacent[tails[edge]].append(edge)
				treeAdjacent[heads[edge]].append(edge)

		parentEdge = [-1] * count
		low =        [0] * count
		lim =        [0] * count
		cut =        [0] * edgeCount
		position =   [0] * count

		def number() -> list[int]:
			"""
			Nested function numbering the tree's nodes and returning them in preorder.

			:returns: The nodes, each after its parent.
			"""
			preorder =         [root]
			stack =            [root]
			nextLim =          1
			parentEdge[root] = -1
			position[root] =   0
			low[root] =        nextLim
			while len(stack) > 0:
				node =     stack[-1]
				adjacent = treeAdjacent[node]
				if position[node] < len(adjacent):
					edge =           adjacent[position[node]]
					position[node] += 1
					if edge != parentEdge[node]:
						child =             heads[edge] if tails[edge] == node else tails[edge]
						parentEdge[child] = edge
						position[child] =   0
						low[child] =        nextLim
						preorder.append(child)
						stack.append(child)
				else:
					lim[node] = nextLim
					nextLim +=  1
					stack.pop()

			return preorder

		def cutValues(preorder: list[int]) -> None:
			"""
			Nested function computing the cut value of each tree edge, from the leaves towards the root.

			The cut value of a tree edge is the weight of the edges from its tail's side to its head's side, minus the weight
			of the edges in the opposite direction.

			:param preorder: The tree's nodes, each after its parent.
			"""
			for child in reversed(preorder[1:]):
				edge =        parentEdge[child]
				childIsTail = tails[edge] == child
				value =       weight[edge]
				for other in incident[child]:
					if other != edge:
						pointsToHead = (tails[other] == child) is childIsTail
						if pointsToHead:
							value += weight[other]
							if treeEdge[other]:
								value -= cut[other]
						else:
							value -= weight[other]
							if treeEdge[other]:
								value += cut[other]

				cut[edge] = value

		preorder = number()
		cutValues(preorder)
		for _ in range(4 * edgeCount + 4):
			leaving = -1
			for edge in range(edgeCount):
				if treeEdge[edge] and cut[edge] < 0:
					leaving = edge
					break
			else:
				break

			# The side of the leaving edge, which is a subtree, decides the direction of the entering edge.
			if lim[tails[leaving]] > lim[heads[leaving]]:
				subtree = heads[leaving]
				flip =    True
			else:
				subtree = tails[leaving]
				flip =    False

			entering =      -1
			enteringSlack = 0
			for edge in range(edgeCount):
				tailInside = low[subtree] <= lim[tails[edge]] <= lim[subtree]
				headInside = low[subtree] <= lim[heads[edge]] <= lim[subtree]
				if tailInside is flip and headInside is not flip:
					slack = rank[heads[edge]] - rank[tails[edge]] - 1
					if entering < 0 or slack < enteringSlack:
						entering =      edge
						enteringSlack = slack

			treeEdge[leaving] =  False
			treeEdge[entering] = True
			treeAdjacent[tails[leaving]].remove(leaving)
			treeAdjacent[heads[leaving]].remove(leaving)
			treeAdjacent[tails[entering]].append(entering)
			treeAdjacent[heads[entering]].append(entering)

			preorder = number()
			cutValues(preorder)
			for child in preorder[1:]:
				edge = parentEdge[child]
				if tails[edge] == child:
					rank[child] = rank[heads[edge]] - 1
				else:
					rank[child] = rank[tails[edge]] + 1

		# Balance: a node with as many inbound as outbound edges goes to the possible layer with the fewest nodes.
		least =     min(rank)
		rank =      [value - least for value in rank]
		inWeight =  [0] * count
		outWeight = [0] * count
		for edge in range(edgeCount):
			outWeight[tails[edge]] += weight[edge]
			inWeight[heads[edge]] +=  weight[edge]

		layerSizes: dict[int, int] = {}
		for value in rank:
			layerSizes[value] = layerSizes.get(value, 0) + 1

		for node in sequence:
			if inWeight[node] == outWeight[node] and inWeight[node] > 0:
				first =    max(rank[tails[edge]] + 1 for edge in incident[node] if heads[edge] == node)
				last =     min(rank[heads[edge]] - 1 for edge in incident[node] if tails[edge] == node)
				best =     rank[node]
				bestSize = layerSizes[best] - 1
				for candidate in range(first, last + 1):
					if layerSizes.get(candidate, 0) < bestSize:
						best =     candidate
						bestSize = layerSizes[candidate]

				if best != rank[node]:
					layerSizes[rank[node]] -= 1
					layerSizes[best] = layerSizes.get(best, 0) + 1
					rank[node] =       best

		used =    sorted(set(rank))
		compact = {value: number for number, value in enumerate(used)}
		return [compact[value] for value in rank]
