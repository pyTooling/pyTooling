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
Unit tests for :mod:`pyTooling.Graph.Layout.Placement`: the coordinate assignments of the layered layout.
"""
from random                         import Random

from pyTooling.Graph                import Graph, Vertex
from pyTooling.Graph.Layout         import LayoutDirection, GraphLayout
from pyTooling.Graph.Layout.Layered import NodePlacement, LayeredLayout
from pyTooling.Testing              import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def randomGraph(count: int, extraEdges: int, seed: int = 4711) -> Graph:
	"""
	Return a connected random directed acyclic graph: a random tree, plus forward edges.

	:param count:      Number of vertices.
	:param extraEdges: Number of tries to add a forward edge.
	:param seed:       Seed of the random numbers.
	:returns:          The graph.
	"""
	random =   Random(seed)
	graph =    Graph()
	vertices = [Vertex(vertexID=number, value="x" * random.randrange(1, 12), graph=graph) for number in range(count)]
	for number in range(1, count):
		vertices[random.randrange(max(0, number - 10), number)].EdgeToVertex(vertices[number])

	for _ in range(extraEdges):
		source =      random.randrange(count)
		destination = random.randrange(count)
		if source < destination:
			vertices[source].EdgeToVertex(vertices[destination])

	return graph


def chainGraph() -> Graph:
	"""
	Return a chain of vertices with labels of different lengths.

	:returns: The graph.
	"""
	graph =    Graph()
	vertices = [Vertex(value=label, graph=graph) for label in ("a", "a much longer label", "bc", "medium label")]
	for source, destination in zip(vertices, vertices[1:]):
		source.EdgeToVertex(destination)

	return graph


def width(along: list[float], leftExtent: list[float], rightExtent: list[float]) -> float:
	"""
	Return the width of a placement.

	:param along:       The coordinate of each node's center.
	:param leftExtent:  Size of each node from its center to its left.
	:param rightExtent: Size of each node from its center to its right.
	:returns:           The width.
	"""
	return max(a + r for a, r in zip(along, rightExtent)) - min(a - l for a, l in zip(along, leftExtent))


def overlapping(layout: GraphLayout) -> int:
	"""
	Return the number of overlapping pairs of boxes.

	:param layout: The layout.
	:returns:      The number of pairs.
	"""
	boxes = [placement.BoundingBox for placement in layout.Placements]
	count = 0
	for number, first in enumerate(boxes):
		for second in boxes[number + 1:]:
			if (
				min(first.MaxX, second.MaxX) - max(first.MinX, second.MinX) > 1e-6 and
				min(first.MaxY, second.MaxY) - max(first.MinY, second.MinY) > 1e-6
			):
				count += 1

	return count


class Placements(Testcase):
	def test_Default(self) -> None:
		self.assertIs(NodePlacement.NetworkSimplex, LayeredLayout().NodePlacement)
		self.assertIs(NodePlacement.BrandesKoepf, LayeredLayout(nodePlacement=NodePlacement.BrandesKoepf).NodePlacement)
		self.assertIs(
			NodePlacement.BrandesKoepfCompacted,
			LayeredLayout(nodePlacement=NodePlacement.BrandesKoepfCompacted).NodePlacement
		)

	def test_NoOverlap(self) -> None:
		graph = randomGraph(60, 60)
		for placement in NodePlacement:
			for direction in LayoutDirection:
				with self.subTest(placement=placement.name, direction=direction.name):
					self.assertEqual(0, overlapping(LayeredLayout(nodePlacement=placement, direction=direction).Compute(graph)))

	def test_StraightChain(self) -> None:
		"""A chain of boxes of different widths: their ports align, every edge is one vertical line."""
		for placement in NodePlacement:
			with self.subTest(placement=placement.name):
				layout = LayeredLayout(nodePlacement=placement).Compute(chainGraph())
				for route in layout.Routes:
					self.assertEqual(2, len(route.Points))
					self.assertAlmostEqual(route.Start.X, route.End.X)

	def test_LongEdgeStraight(self) -> None:
		graph =    Graph()
		vertices = [Vertex(vertexID=number, graph=graph) for number in range(5)]
		for source, destination in zip(vertices, vertices[1:]):
			source.EdgeToVertex(destination)
		long = vertices[0].EdgeToVertex(vertices[4])

		for placement in NodePlacement:
			with self.subTest(placement=placement.name):
				route = LayeredLayout(nodePlacement=placement).Compute(graph).GetRoute(long)
				xs =    {round(point.X, 6) for point in route.Points[1:-1]}

				self.assertLessEqual(len(xs), 2)

	def test_Narrower(self) -> None:
		"""The network simplex placement is not wider than Brandes-Koepf's."""
		graph =        randomGraph(80, 80)
		simplex =      LayeredLayout(nodePlacement=NodePlacement.NetworkSimplex).Compute(graph).BoundingBox
		brandesKoepf = LayeredLayout(nodePlacement=NodePlacement.BrandesKoepf).Compute(graph).BoundingBox

		self.assertLessEqual(simplex.Width, brandesKoepf.Width)

	def test_Deterministic(self) -> None:
		graph = randomGraph(40, 40)
		for placement in NodePlacement:
			with self.subTest(placement=placement.name):
				first =  LayeredLayout(nodePlacement=placement).Compute(graph)
				second = LayeredLayout(nodePlacement=placement).Compute(graph)

				self.assertEqual(
					[vertexPlacement.BoundingBox.MinX for vertexPlacement in first.Placements],
					[vertexPlacement.BoundingBox.MinX for vertexPlacement in second.Placements]
				)


class BrandesKoepf(Testcase):
	def test_Aligned(self) -> None:
		"""Two ranks, one edge: the lower node aligns its port with the upper node's port."""
		along = LayeredLayout()._AssignCoordinatesBrandesKoepf([[0], [1]], [(0, 1, 5.0, -3.0)], 2, [10, 10], [10, 10])

		self.assertAlmostEqual(along[0] + 5.0, along[1] - 3.0)

	def test_Separation(self) -> None:
		along = LayeredLayout(vertexSpacing=20)._AssignCoordinatesBrandesKoepf(
			[[0, 1], [2]], [(0, 2, 0.0, 0.0), (1, 2, 0.0, 0.0)], 3, [10, 15, 5], [10, 15, 5]
		)

		self.assertGreaterEqual(along[1] - along[0], 10 + 20 + 15 - 1e-6)
		self.assertTrue(along[0] - 1e-6 <= along[2] <= along[1] + 1e-6)


class Compaction(Testcase):
	def test_Staircase(self) -> None:
		"""A straight long edge with three boxes left of it in the upper rank and three right of it in the lower rank."""
		ranks =       [[0, 1, 2, 6], [7], [8, 3, 4, 5]]
		segments =    [(6, 7, 0.0, 0.0), (7, 8, 0.0, 0.0)]
		leftExtent =  [10.0] * 6 + [0.0] * 3
		rightExtent = [10.0] * 6 + [0.0] * 3
		layout =      LayeredLayout(vertexSpacing=20, edgeSpacing=10)
		straight =    layout._AssignCoordinatesBrandesKoepf(ranks, segments, 6, leftExtent, rightExtent)
		along =       layout._CompactCoordinates(straight, ranks, segments, 6, leftExtent, rightExtent)
		widest =      10 + 40 + 40 + 20

		self.assertAlmostEqual(straight[6], straight[8])
		self.assertGreater(width(straight, leftExtent, rightExtent), layout._COMPACTION_RATIO * widest)
		self.assertLessEqual(width(along, leftExtent, rightExtent), layout._COMPACTION_RATIO * widest + 1e-6)
		self.assertNotAlmostEqual(along[6], along[7])
		self.assertAlmostEqual(along[7], along[8])
		for rank in ranks:
			for left, right in zip(rank, rank[1:]):
				gap = 20 if left < 6 and right < 6 else 10
				self.assertGreaterEqual(along[right] - along[left], rightExtent[left] + gap + leftExtent[right] - 1e-6)

	def test_KeepStraight(self) -> None:
		"""Two boxes above each other and one beside: the drawing is narrow enough, the edge stays straight."""
		layout = LayeredLayout(vertexSpacing=20)
		along =  layout._CompactCoordinates(
			[0.0, 50.0, 0.0], [[0, 1], [2]], [(0, 2, 0.0, 0.0)], 3, [10.0, 10.0, 10.0], [10.0, 10.0, 10.0]
		)

		self.assertAlmostEqual(along[0], along[2])
		self.assertAlmostEqual(along[1] - along[0], 10 + 20 + 10)

	def test_NotWider(self) -> None:
		"""The compacted placement is not wider than Brandes-Koepf's and keeps the separations."""
		graph =        randomGraph(80, 80)
		compacted =    LayeredLayout(nodePlacement=NodePlacement.BrandesKoepfCompacted).Compute(graph)
		brandesKoepf = LayeredLayout(nodePlacement=NodePlacement.BrandesKoepf).Compute(graph)

		self.assertLessEqual(compacted.BoundingBox.Width, brandesKoepf.BoundingBox.Width)
		self.assertEqual(0, overlapping(compacted))


class NetworkSimplex(Testcase):
	def test_Aligned(self) -> None:
		along = LayeredLayout()._AssignCoordinatesNetworkSimplex([[0], [1]], [(0, 1, 5.0, -3.0)], 2, [10, 10], [10, 10])

		self.assertAlmostEqual(along[0] + 5.0, along[1] - 3.0)

	def test_Centered(self) -> None:
		"""A node between two neighbours of equal weight goes anywhere between them; separation holds."""
		along = LayeredLayout(vertexSpacing=20)._AssignCoordinatesNetworkSimplex(
			[[0, 1], [2]], [(0, 2, 0.0, 0.0), (1, 2, 0.0, 0.0)], 3, [10, 15, 5], [10, 15, 5]
		)

		self.assertAlmostEqual(10 + 20 + 15, along[1] - along[0])
		self.assertTrue(along[0] - 1e-6 <= along[2] <= along[1] + 1e-6)
