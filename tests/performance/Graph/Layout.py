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
Performance tests for :mod:`pyTooling.Graph.Layout.Layered` - layouts of the large random graphs of the layout corpus.
"""
from time                           import perf_counter_ns

from pyTooling.Graph.Layout.Layered import NodePlacement, LayeredLayout
from pyTooling.Testing              import Testcase

from tests.unit.Graph.Layout.Corpus import RANDOM_DENSITIES, randomCorpusGraph, boxOverlaps, endsOffBorders


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class RandomGraphs(Testcase):
	def _Layout(self, placement: NodePlacement, counts: tuple[int, ...]) -> None:
		"""
		Lay out the random graphs of the corpus with a node placement, print the run times, and check the boxes.

		:param placement: The node placement.
		:param counts:    The vertex counts of the random graphs.
		"""
		print()
		for count in counts:
			for density in RANDOM_DENSITIES:
				with self.subTest(count=count, density=density):
					graph =    randomCorpusGraph(count, density)
					start =    perf_counter_ns()
					layout =   LayeredLayout(nodePlacement=placement).Compute(graph)
					duration = (perf_counter_ns() - start) / 1e9
					print(f"{count:>5} vertices, {graph.EdgeCount:>5} edges: {duration:7.2f} s")

					self.assertEqual(count, layout.PlacementCount)
					self.assertEqual([], boxOverlaps(layout))
					self.assertEqual([], endsOffBorders(layout))

	def test_BrandesKoepf(self) -> None:
		self._Layout(NodePlacement.BrandesKoepf, (300, 3000))

	def test_BrandesKoepfCompacted(self) -> None:
		self._Layout(NodePlacement.BrandesKoepfCompacted, (300, 3000))

	def test_NetworkSimplex(self) -> None:
		"""The network simplex placement is laid out on 300 vertices."""
		self._Layout(NodePlacement.NetworkSimplex, (300, ))
