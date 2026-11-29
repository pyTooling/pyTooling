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
Unit tests for :mod:`pyTooling.Graph.Layout.Layered`: the layered layout of a directed graph.
"""
from random                         import Random
from sys                            import gettrace
from time                           import perf_counter

from pytest                         import mark

from pyTooling.Cartesian2D.Drawing  import Font
from pyTooling.Graph                import Graph, Subgraph, Vertex, NotInSameGraph
from pyTooling.Graph.Layout         import LayoutDirection, LayoutError
from pyTooling.Graph.Layout.Layered import Layering, LayeredLayout
from pyTooling.Testing              import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def exampleGraph() -> Graph:
	"""
	Return the example graph of :mod:`pyTooling.Graph`'s documentation, with three cycles.

	:returns: A graph of 9 vertices and 13 edges.
	"""
	graph = Graph()
	vertices = {name: Vertex(vertexID=name, graph=graph) for name in "ABCDEFGHI"}
	for source, destination in ("AB", "BE", "GF", "AC", "CG", "GH", "HD", "DA", "DB", "FB", "IE", "EF", "FD"):
		vertices[source].EdgeToVertex(vertices[destination])

	return graph


def randomGraph(count: int, extraEdges: int, backEdges: int, seed: int = 4711) -> Graph:
	"""
	Return a connected random graph: a random tree, plus forward edges and edges closing cycles.

	:param count:      Number of vertices.
	:param extraEdges: Number of tries to add a forward edge.
	:param backEdges:  Number of tries to add an edge closing a cycle.
	:param seed:       Seed of the random numbers.
	:returns:          The graph.
	"""
	random = Random(seed)
	graph = Graph()
	vertices = [Vertex(vertexID=f"v{number}", graph=graph) for number in range(count)]
	for number in range(1, count):
		vertices[random.randrange(max(0, number - 20), number)].EdgeToVertex(vertices[number])

	for _ in range(extraEdges):
		source =      random.randrange(count)
		destination = random.randrange(count)
		if source < destination:
			vertices[source].EdgeToVertex(vertices[destination])

	for _ in range(backEdges):
		source =      random.randrange(count)
		destination = random.randrange(count)
		if source > destination:
			vertices[source].EdgeToVertex(vertices[destination])

	return graph


class Settings(Testcase):
	def test_Defaults(self) -> None:
		layout = LayeredLayout()

		self.assertIs(LayoutDirection.TopToBottom, layout.Direction)
		self.assertIs(Layering.NetworkSimplex, layout.Layering)
		self.assertEqual(Font("monospace", 10), layout.Font)
		self.assertEqual(4, layout.Padding)
		self.assertEqual(20, layout.VertexSpacing)
		self.assertEqual(30, layout.ComponentSpacing)
		self.assertEqual(30, layout.LayerSpacing)

	def test_Parameters(self) -> None:
		for keywords, exceptionType, message in (
			({"direction": None},        ValueError, "Parameter 'direction' is None."),
			({"direction": "TB"},        TypeError,  "Parameter 'direction' is not of type 'LayoutDirection'."),
			({"layering": None},         ValueError, "Parameter 'layering' is None."),
			({"layering": "simplex"},    TypeError,  "Parameter 'layering' is not of type 'Layering'."),
			({"font": None},             ValueError, "Parameter 'font' is None."),
			({"font": "monospace"},      TypeError,  "Parameter 'font' is not of type 'Font'."),
			({"padding": None},          ValueError, "Parameter 'padding' is None."),
			({"padding": "4"},           TypeError,  "Parameter 'padding' is not of type 'float' or 'int'."),
			({"padding": -1},            ValueError, "Parameter 'padding' is negative."),
			({"vertexSpacing": -1},      ValueError, "Parameter 'vertexSpacing' is negative."),
			({"componentSpacing": -1},   ValueError, "Parameter 'componentSpacing' is negative."),
			({"layerSpacing": None},     ValueError, "Parameter 'layerSpacing' is None."),
			({"layerSpacing": "30"},     TypeError,  "Parameter 'layerSpacing' is not of type 'float' or 'int'."),
			({"layerSpacing": 0},        ValueError, "Parameter 'layerSpacing' isn't positive."),
			({"label": "ID"},            TypeError,  "Parameter 'label' is not callable."),
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					LayeredLayout(**keywords)
				self.assertEqual(message, str(context.exception))


class Selection(Testcase):
	def test_Empty(self) -> None:
		graph =  Graph()
		layout = LayeredLayout().Compute(graph)

		self.assertIs(graph, layout.Graph)
		self.assertEqual(0, layout.PlacementCount)

	def test_Vertices(self) -> None:
		graph =    exampleGraph()
		vertices = [graph.GetVertexByID(name) for name in "FGH"]
		layout =   LayeredLayout().Compute(graph, reversed(vertices))

		self.assertEqual(vertices, [placement.Vertex for placement in layout.Placements])
		self.assertEqual(
			{("C", "G"), ("H", "D"), ("F", "B"), ("F", "D"), ("E", "F")},
			{(edge.Source.ID, edge.Destination.ID) for edge in layout.OmittedEdges}
		)

	def test_Subgraph(self) -> None:
		graph =    Graph()
		subgraph = Subgraph(graph)
		first =    Vertex(subgraph=subgraph)
		first.EdgeToVertex(Vertex(subgraph=subgraph))

		layout = LayeredLayout().Compute(subgraph)

		self.assertEqual(2, layout.PlacementCount)
		self.assertEqual(1, LayeredLayout().Compute(subgraph, [first]).PlacementCount)

	def test_GraphWithSubgraphs(self) -> None:
		graph = Graph()
		Vertex(graph=graph)
		Vertex(subgraph=Subgraph(graph))

		with self.assertRaises(LayoutError) as context:
			LayeredLayout().Compute(graph)
		self.assertEqual("Graph has subgraphs, whose vertices aren't laid out with it.", str(context.exception))

		self.assertEqual(1, LayeredLayout().Compute(graph, graph.IterateVertices()).PlacementCount)

	def test_Parameters(self) -> None:
		graph =       Graph()
		otherGraph =  Graph()
		subgraph =    Subgraph(graph)
		foreign =     "Element of parameter 'vertices' isn't a vertex of parameter 'graph'."
		typeMessage = "Element of parameter 'vertices' is not of type 'Vertex'."
		for arguments, exceptionType, message in (
			((None, ),                             ValueError,     "Parameter 'graph' is None."),
			((1, ),                                TypeError,      "Parameter 'graph' is not of type 'BaseGraph'."),
			((graph, 1),                           TypeError,      "Parameter 'vertices' is not iterable."),
			((graph, [1]),                         TypeError,      typeMessage),
			((graph, [Vertex(graph=otherGraph)]),  NotInSameGraph, foreign),
			((graph, [Vertex(subgraph=subgraph)]), NotInSameGraph, foreign),
			((subgraph, [Vertex(graph=graph)]),    NotInSameGraph, foreign),
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					LayeredLayout().Compute(*arguments)
				self.assertEqual(message, str(context.exception))


class Labels(Testcase):
	def test_Default(self) -> None:
		graph = Graph()
		Vertex(vertexID="id", value="value", graph=graph)
		Vertex(vertexID="id2", graph=graph)
		Vertex(graph=graph)

		layout = LayeredLayout().Compute(graph)

		self.assertEqual(["", "value", "id2"], [placement.Label for placement in layout.Placements])

	def test_Function(self) -> None:
		graph = Graph()
		Vertex(vertexID="lib.entity", value=1, graph=graph)

		layout = LayeredLayout(label=lambda vertex: vertex.ID.upper()).Compute(graph)

		self.assertEqual("LIB.ENTITY", layout.Placements[0].Label)

	def test_Function_NoString(self) -> None:
		graph = Graph()
		Vertex(vertexID=1, graph=graph)

		with self.assertRaises(TypeError) as context:
			LayeredLayout(label=lambda vertex: vertex.ID).Compute(graph)
		self.assertEqual("Label function returned no 'str'.", str(context.exception))

	def test_BoxSize(self) -> None:
		graph = Graph()
		Vertex(value="abcde", graph=graph)
		Vertex(value="ab\ncdefghijkl", graph=graph)

		layout = LayeredLayout(font=Font("monospace", 10, characterWidth=0.5), padding=3).Compute(graph)
		first =  layout.Placements[0].BoundingBox
		second = layout.Placements[1].BoundingBox

		self.assertAlmostEqual(5 * 5 + 6, first.Width)
		self.assertAlmostEqual(10 + 6, first.Height)
		self.assertAlmostEqual(10 * 5 + 6, second.Width)
		self.assertAlmostEqual(10 + 12 + 6, second.Height)


class Layers(Testcase):
	def _Stretched(self) -> tuple[Graph, Vertex, Vertex]:
		"""
		Return a chain of six vertices, and two vertices in a row before its end, which are pulled down only together.

		:returns: The graph and the two vertices.
		"""
		graph =    Graph()
		vertices = [Vertex(vertexID=number, graph=graph) for number in range(6)]
		for source, destination in zip(vertices, vertices[1:]):
			source.EdgeToVertex(destination)

		first =  Vertex(vertexID="first", graph=graph)
		second = Vertex(vertexID="second", graph=graph)
		first.EdgeToVertex(second)
		second.EdgeToVertex(vertices[-1])

		return graph, first, second

	def test_NetworkSimplex(self) -> None:
		graph, first, second = self._Stretched()
		layout = LayeredLayout(layering=Layering.NetworkSimplex).Compute(graph)

		self.assertEqual(3, layout.GetPlacement(first).Layer)
		self.assertEqual(4, layout.GetPlacement(second).Layer)

	def test_LongestPath(self) -> None:
		graph, first, second = self._Stretched()
		layout = LayeredLayout(layering=Layering.LongestPath).Compute(graph)

		self.assertIs(Layering.LongestPath, LayeredLayout(layering=Layering.LongestPath).Layering)
		self.assertEqual(0, layout.GetPlacement(first).Layer)
		self.assertEqual(1, layout.GetPlacement(second).Layer)

	def test_Chain(self) -> None:
		graph =    Graph()
		vertices = [Vertex(vertexID=number, graph=graph) for number in range(4)]
		for source, destination in zip(vertices, vertices[1:]):
			source.EdgeToVertex(destination)

		layout = LayeredLayout().Compute(graph)

		self.assertEqual(4, layout.LayerCount)
		self.assertEqual([0, 1, 2, 3], [layout.GetPlacement(vertex).Layer for vertex in vertices])

	def test_EdgesDifferInLayer(self) -> None:
		for name, graph in (
			("example", exampleGraph()),
			("random",  randomGraph(60, 60, 8))
		):
			with self.subTest(graph=name):
				layout = LayeredLayout().Compute(graph)
				for edge in graph.IterateEdges():
					sourceLayer =      layout.GetPlacement(edge.Source).Layer
					destinationLayer = layout.GetPlacement(edge.Destination).Layer
					self.assertNotEqual(sourceLayer, destinationLayer)

	def test_SourcePulledDown(self) -> None:
		graph = Graph()
		a, b, c, d, e = (Vertex(vertexID=name, graph=graph) for name in "ABCDE")
		a.EdgeToVertex(b)
		b.EdgeToVertex(c)
		c.EdgeToVertex(d)
		e.EdgeToVertex(d)

		layout = LayeredLayout().Compute(graph)

		self.assertEqual(2, layout.GetPlacement(e).Layer)

	def test_Acyclic(self) -> None:
		graph = randomGraph(80, 80, 0)
		for layering in Layering:
			with self.subTest(layering=layering.name):
				layout = LayeredLayout(layering=layering).Compute(graph)
				for edge in graph.IterateEdges():
					self.assertLess(layout.GetPlacement(edge.Source).Layer, layout.GetPlacement(edge.Destination).Layer)

	def test_Cycle(self) -> None:
		graph = Graph()
		a, b, c = (Vertex(vertexID=name, graph=graph) for name in "ABC")
		a.EdgeToVertex(b)
		b.EdgeToVertex(c)
		c.EdgeToVertex(a)

		layout = LayeredLayout().Compute(graph)

		self.assertEqual(3, layout.LayerCount)
		self.assertEqual([0, 1, 2], [layout.GetPlacement(vertex).Layer for vertex in (a, b, c)])

	def test_ExampleCycles(self) -> None:
		graph =  exampleGraph()
		layout = LayeredLayout().Compute(graph)
		upwards = [
			edge for edge in graph.IterateEdges()
			if layout.GetPlacement(edge.Source).Layer > layout.GetPlacement(edge.Destination).Layer
		]

		self.assertEqual(2, len(upwards))


class Geometry(Testcase):
	def test_NoOverlap(self) -> None:
		for direction in LayoutDirection:
			for name, graph in (
				("example", exampleGraph()),
				("random",  randomGraph(80, 80, 10))
			):
				with self.subTest(direction=direction.name, graph=name):
					layout = LayeredLayout(direction=direction).Compute(graph)
					boxes =  [placement.BoundingBox for placement in layout.Placements]
					for number, first in enumerate(boxes):
						for second in boxes[number + 1:]:
							overlap = (
								min(first.MaxX, second.MaxX) - max(first.MinX, second.MinX) > 1e-6 and
								min(first.MaxY, second.MaxY) - max(first.MinY, second.MinY) > 1e-6
							)
							self.assertFalse(overlap, f"{first!r} overlaps {second!r}")

	def test_BoundingBox(self) -> None:
		layout = LayeredLayout().Compute(exampleGraph())
		box =    layout.BoundingBox

		self.assertAlmostEqual(0, box.MinX)
		self.assertAlmostEqual(0, box.MinY)

class Directions(Testcase):
	def test_Directions(self) -> None:
		for direction, check in (
			(LayoutDirection.TopToBottom, lambda first, second: first.MaxY < second.MinY),
			(LayoutDirection.BottomToTop, lambda first, second: first.MinY > second.MaxY),
			(LayoutDirection.LeftToRight, lambda first, second: first.MaxX < second.MinX),
			(LayoutDirection.RightToLeft, lambda first, second: first.MinX > second.MaxX),
		):
			with self.subTest(direction=direction.name):
				graph = Graph()
				a =     Vertex(vertexID="first", graph=graph)
				b =     Vertex(vertexID="second", graph=graph)
				a.EdgeToVertex(b)

				layout = LayeredLayout(direction=direction).Compute(graph)

				self.assertIs(direction, layout.Direction)
				self.assertTrue(check(layout.GetPlacement(a).BoundingBox, layout.GetPlacement(b).BoundingBox))

	def test_Horizontal_BoxSize(self) -> None:
		graph =  Graph()
		vertex = Vertex(value="a long label", graph=graph)

		vertical =   LayeredLayout().Compute(graph).GetPlacement(vertex).BoundingBox
		horizontal = LayeredLayout(direction=LayoutDirection.LeftToRight).Compute(graph).GetPlacement(vertex).BoundingBox

		self.assertAlmostEqual(vertical.Width, horizontal.Width)
		self.assertAlmostEqual(vertical.Height, horizontal.Height)


class Special(Testcase):
	def test_Components(self) -> None:
		graph =  Graph()
		first =  [Vertex(vertexID=f"a{number}", graph=graph) for number in range(3)]
		second = [Vertex(vertexID=f"b{number}", graph=graph) for number in range(2)]
		single = Vertex(vertexID="c", graph=graph)
		first[0].EdgeToVertex(first[1])
		first[1].EdgeToVertex(first[2])
		second[0].EdgeToVertex(second[1])

		layout = LayeredLayout(componentSpacing=50).Compute(graph)

		firstRight =  max(layout.GetPlacement(vertex).BoundingBox.MaxX for vertex in first)
		secondLeft =  min(layout.GetPlacement(vertex).BoundingBox.MinX for vertex in second)
		secondRight = max(layout.GetPlacement(vertex).BoundingBox.MaxX for vertex in second)
		self.assertAlmostEqual(firstRight + 50, secondLeft)
		self.assertAlmostEqual(secondRight + 50, layout.GetPlacement(single).BoundingBox.MinX)
		for vertex in (first[0], second[0], single):
			self.assertEqual(0, layout.GetPlacement(vertex).Layer)
			self.assertAlmostEqual(0, layout.GetPlacement(vertex).BoundingBox.MinY)


class Determinism(Testcase):
	def test_SameGraph(self) -> None:
		graph =  randomGraph(60, 60, 8)
		first =  LayeredLayout().Compute(graph)
		second = LayeredLayout().Compute(graph)

		self.assertEqual(
			[(placement.BoundingBox.MinX, placement.BoundingBox.MinY) for placement in first.Placements],
			[(placement.BoundingBox.MinX, placement.BoundingBox.MinY) for placement in second.Placements]
		)

	def test_EqualGraph(self) -> None:
		first =  LayeredLayout().Compute(randomGraph(60, 60, 8))
		second = LayeredLayout().Compute(randomGraph(60, 60, 8))

		self.assertEqual(
			[(placement.Vertex.ID, placement.BoundingBox.MinX, placement.BoundingBox.MinY) for placement in first.Placements],
			[(placement.Vertex.ID, placement.BoundingBox.MinX, placement.BoundingBox.MinY) for placement in second.Placements]
		)


class Performance(Testcase):
	@mark.skipif(
		gettrace() is not None,
		reason="A trace function, e.g. coverage on Python < 3.14 or on PyPy, slows the layout too much for a time limit."
	)
	def test_300Vertices(self) -> None:
		graph = randomGraph(300, 300, 10)

		start =    perf_counter()
		layout =   LayeredLayout().Compute(graph)
		duration = perf_counter() - start

		self.assertEqual(300, layout.PlacementCount)
		self.assertLess(duration, 20.0)
