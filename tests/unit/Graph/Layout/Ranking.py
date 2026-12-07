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
Unit tests for :mod:`pyTooling.Graph.Layout.Ranking`: the rank assignments of a layered layout.
"""
from itertools                      import product
from random                         import Random
from typing                         import ClassVar

from pyTooling.Graph.Layout.Layered import LayeredLayout
from pyTooling.Graph.Layout.Ranking import RankingMixin
from pyTooling.Testing              import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def span(rank: list[int], edges: list[tuple[int, int]]) -> int:
	"""
	Return the number of ranks the edges span in total.

	:param rank: The rank of each node.
	:param edges: Edges as pairs of the earlier and the later node.
	:returns:     The total span.
	"""
	return sum(rank[bottom] - rank[top] for top, bottom in edges)


class FirstNegative(LayeredLayout):
	"""A layered layout, whose network simplex exchanges the first tree edge of a negative cut value found."""

	_SEARCH_SIZE: ClassVar[int] = 1  #: Number of negative cut values compared for the leaving edge.


class TightLabels(LayeredLayout):
	"""A layered layout, whose network simplex labels all nodes anew after each exchange: no gap between two labels."""

	_LABEL_SPACING: ClassVar[int] = 1  #: Distance of two labels of the tree's nodes after a relabelling.


class NetworkSimplex(Testcase):
	def test_Optimal(self) -> None:
		"""The total span equals the smallest one of every rank assignment of small random graphs."""
		random = Random(4711)
		for trial in range(150):
			count = random.randint(2, 5)
			edges = [(top, bottom) for top in range(count) for bottom in range(top + 1, count) if random.random() < 0.5]
			for node in range(1, count):
				edges.append((random.randrange(node), node))

			edges = sorted(set(edges))

			with self.subTest(trial=trial, edges=edges):
				rank = RankingMixin._AssignRanksNetworkSimplex(count, list(range(count)), edges)

				best = min(
					span(list(candidate), edges)
					for candidate in product(range(count), repeat=count)
					if all(candidate[bottom] > candidate[top] for top, bottom in edges)
				)
				self.assertEqual(best, span(rank, edges))
				for top, bottom in edges:
					self.assertLess(rank[top], rank[bottom])

				self.assertEqual(list(range(1 + max(rank))), sorted(set(rank)))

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

		simplex =     RankingMixin._AssignRanksNetworkSimplex(count, list(range(count)), edges)
		longestPath = RankingMixin._AssignRanksLongestPath(count, list(range(count)), edges)

		self.assertLessEqual(span(simplex, edges), span(longestPath, edges))

	def test_ParallelEdges(self) -> None:
		"""Parallel edges weigh more: the node between two chains goes to the end with two edges."""
		edges = [(0, 1), (1, 2), (2, 3), (0, 4), (4, 3), (4, 3)]
		rank =  RankingMixin._AssignRanksNetworkSimplex(5, [0, 1, 2, 4, 3], edges)

		self.assertEqual(2, rank[4])

	def test_Balance(self) -> None:
		"""A node with as many inbound as outbound edges goes to the possible rank with the fewest nodes."""
		edges = [(0, 1), (1, 2), (2, 3), (0, 4), (0, 5), (5, 3), (0, 6), (6, 3)]
		rank =  RankingMixin._AssignRanksNetworkSimplex(7, [0, 1, 2, 4, 5, 6, 3], edges)

		self.assertEqual([1, 2, 3], [rank[1], rank[2], rank[3]])
		self.assertEqual([2, 3], sorted([rank.count(1), rank.count(2)]))

	def test_SingleNode(self) -> None:
		self.assertEqual([0], RankingMixin._AssignRanksNetworkSimplex(1, [0], []))

	def test_WeightsAndLengths(self) -> None:
		"""Heavy edges get their minimal length, an edge of a negative minimal length is allowed."""
		rank = RankingMixin._NetworkSimplex(3, [0, 2, 1], [0, 0, 2], [1, 2, 1], [1, 1, 5], [2.5, 1, 1], [0, 0, 0])

		self.assertEqual([0.0, 2.5, 1.5], [value - rank[0] for value in rank])

		rank = RankingMixin._NetworkSimplex(3, [2, 0, 1], [2, 2], [0, 1], [1, 1], [-4, 3], [0, 0, 0])

		self.assertEqual(7, rank[1] - rank[0])

	def test_Initial(self) -> None:
		"""Any initial ranks, feasible or not, lead to the optimal ranks."""
		for initial in ([0, 0, 0], [0, 2.5, 1.5], [10, -3, 7], [-5, 20, 0.25]):
			with self.subTest(initial=initial):
				rank = RankingMixin._NetworkSimplex(3, [0, 2, 1], [0, 0, 2], [1, 2, 1], [1, 1, 5], [2.5, 1, 1], initial)

				self.assertEqual([0.0, 2.5, 1.5], [value - rank[0] for value in rank])

	def test_Large(self) -> None:
		"""Every start, search size and label spacing reach the same total weighted length; each edge is long enough."""
		random =  Random(4711)
		count =   300
		tails =   []
		heads =   []
		weights = []
		lengths = []
		for node in range(1, count):
			tails.append(random.randrange(max(0, node - 20), node))
			heads.append(node)

		for _ in range(300):
			tail = random.randrange(count)
			head = random.randrange(count)
			if tail < head:
				tails.append(tail)
				heads.append(head)

		for _ in tails:
			weights.append(random.randint(0, 8))
			lengths.append(random.randint(-6, 10) / 2)

		totals = []
		for layout in (RankingMixin, FirstNegative, TightLabels):
			for initial in ([0.0] * count, [random.uniform(-50, 50) for _ in range(count)]):
				rank = layout._NetworkSimplex(count, list(range(count)), tails, heads, weights, lengths, initial)
				for edge in range(len(tails)):
					self.assertGreaterEqual(rank[heads[edge]] - rank[tails[edge]], lengths[edge] - 1e-9)

				totals.append(sum(weights[edge] * (rank[heads[edge]] - rank[tails[edge]]) for edge in range(len(tails))))

		for total in totals[1:]:
			self.assertAlmostEqual(totals[0], total)


class LongestPath(Testcase):
	def test_SourcePulledDown(self) -> None:
		rank = RankingMixin._AssignRanksLongestPath(5, [0, 1, 2, 4, 3], [(0, 1), (1, 2), (2, 3), (4, 3)])

		self.assertEqual([0, 1, 2, 3, 2], rank)

	def test_MixinOfLayeredLayout(self) -> None:
		self.assertTrue(issubclass(LayeredLayout, RankingMixin))
