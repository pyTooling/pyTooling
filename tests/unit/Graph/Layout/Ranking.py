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
Unit tests for :mod:`pyTooling.Graph.Layout.Ranking`: the layer assignments of a layered layout.
"""
from itertools                      import product
from random                         import Random

from pyTooling.Graph.Layout.Layered import LayeredLayout
from pyTooling.Graph.Layout.Ranking import RankingMixin
from pyTooling.Testing              import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def span(layer: list[int], edges: list[tuple[int, int]]) -> int:
	"""
	Return the number of layers the edges span in total.

	:param layer: The layer of each node.
	:param edges: Edges as pairs of the earlier and the later node.
	:returns:     The total span.
	"""
	return sum(layer[bottom] - layer[top] for top, bottom in edges)


class NetworkSimplex(Testcase):
	def test_Optimal(self) -> None:
		"""The total span equals the smallest one of every layer assignment of small random graphs."""
		random = Random(4711)
		for trial in range(150):
			count = random.randint(2, 5)
			edges = [(top, bottom) for top in range(count) for bottom in range(top + 1, count) if random.random() < 0.5]
			for node in range(1, count):
				edges.append((random.randrange(node), node))

			edges = sorted(set(edges))

			with self.subTest(trial=trial, edges=edges):
				layer = RankingMixin._AssignLayersNetworkSimplex(count, list(range(count)), edges)

				best = min(
					span(list(candidate), edges)
					for candidate in product(range(count), repeat=count)
					if all(candidate[bottom] > candidate[top] for top, bottom in edges)
				)
				self.assertEqual(best, span(layer, edges))
				for top, bottom in edges:
					self.assertLess(layer[top], layer[bottom])

				self.assertEqual(list(range(1 + max(layer))), sorted(set(layer)))

	def test_NotWorse(self) -> None:
		"""The total span is never larger than the one of the longest path."""
		random = Random(4711)
		count =  200
		edges =  [(random.randrange(max(0, node - 20), node), node) for node in range(1, count)]
		for _ in range(200):
			top =    random.randrange(count)
			bottom = random.randrange(count)
			if top < bottom:
				edges.append((top, bottom))

		simplex =     RankingMixin._AssignLayersNetworkSimplex(count, list(range(count)), edges)
		longestPath = RankingMixin._AssignLayersLongestPath(count, list(range(count)), edges)

		self.assertLessEqual(span(simplex, edges), span(longestPath, edges))

	def test_ParallelEdges(self) -> None:
		"""Parallel edges weigh more: the node between two chains goes to the end with two edges."""
		edges = [(0, 1), (1, 2), (2, 3), (0, 4), (4, 3), (4, 3)]
		layer = RankingMixin._AssignLayersNetworkSimplex(5, [0, 1, 2, 4, 3], edges)

		self.assertEqual(2, layer[4])

	def test_Balance(self) -> None:
		"""A node with as many inbound as outbound edges goes to the possible layer with the fewest nodes."""
		edges = [(0, 1), (1, 2), (2, 3), (0, 4), (0, 5), (5, 3), (0, 6), (6, 3)]
		layer = RankingMixin._AssignLayersNetworkSimplex(7, [0, 1, 2, 4, 5, 6, 3], edges)

		self.assertEqual([1, 2, 3], [layer[1], layer[2], layer[3]])
		self.assertEqual([2, 3], sorted([layer.count(1), layer.count(2)]))

	def test_SingleNode(self) -> None:
		self.assertEqual([0], RankingMixin._AssignLayersNetworkSimplex(1, [0], []))

	def test_WeightsAndLengths(self) -> None:
		"""Heavy edges get their minimal length, an edge of a negative minimal length is allowed."""
		rank = RankingMixin._NetworkSimplex(3, [0, 2, 1], [0, 0, 2], [1, 2, 1], [1, 1, 5], [2.5, 1, 1])

		self.assertEqual([0.0, 2.5, 1.5], [value - rank[0] for value in rank])

		rank = RankingMixin._NetworkSimplex(3, [2, 0, 1], [2, 2], [0, 1], [1, 1], [-4, 3])

		self.assertEqual(7, rank[1] - rank[0])


class LongestPath(Testcase):
	def test_SourcePulledDown(self) -> None:
		layer = RankingMixin._AssignLayersLongestPath(5, [0, 1, 2, 4, 3], [(0, 1), (1, 2), (2, 3), (4, 3)])

		self.assertEqual([0, 1, 2, 3, 2], layer)

	def test_MixinOfLayeredLayout(self) -> None:
		self.assertTrue(issubclass(LayeredLayout, RankingMixin))
