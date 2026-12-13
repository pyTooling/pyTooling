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
from pyTooling.ControlFlow          import ControlFlowGraph, BasicBlock, Edge, BlockKind, EdgeKind
from pyTooling.Graph                import Graph, Subgraph, Vertex, NotInSameGraph
from pyTooling.Graph.Layout         import LayoutDirection, LayoutError, PortSide, Port
from pyTooling.Graph.Layout.Layered import CycleBreaking, Ranking, ExitPointRanking, NodePlacement, EdgeRouting, \
                                           LayeredLayout
from pyTooling.Testing              import Testcase

from tests.unit.Graph.Layout.Corpus import crossings, boxOverlaps, endsOffBorders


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


def controlFlowGraph() -> Graph:
	"""
	Return the control flow graph of a loop: ``3`` is the loop's head, ``7 -> 3`` its back edge.

	:returns: A graph of 9 vertices and 10 edges.
	"""
	graph =    Graph()
	vertices = {name: Vertex(vertexID=name, graph=graph) for name in ("entry", "2", "3", "4", "5", "6", "7", "8", "exit")}
	for source, destination in (
		("entry", "2"), ("2", "3"), ("3", "4"), ("4", "5"), ("4", "6"), ("5", "7"), ("6", "7"), ("7", "3"), ("3", "8"),
		("8", "exit")
	):
		vertices[source].EdgeToVertex(vertices[destination])

	return graph


def stateMachineGraph() -> Graph:
	"""
	Return the example state machine of :mod:`pyTooling.StateMachine`'s documentation; ``Idle`` is its start state.

	:returns: A graph of 9 vertices and 14 edges.
	"""
	graph =    Graph()
	names =    ("Idle", "Check", "Prepare", "Read", "Finished", "Write", "Retry", "WriteWait", "ReadWait")
	vertices = {name: Vertex(vertexID=name, graph=graph) for name in names}
	for source, destination in (
		("Idle", "Check"), ("Check", "Prepare"), ("Prepare", "Write"), ("Write", "WriteWait"), ("WriteWait", "Finished"),
		("Check", "Retry"), ("Retry", "Check"), ("Retry", "Idle"), ("Idle", "Prepare"), ("Read", "Idle"),
		("Prepare", "Read"), ("Read", "ReadWait"), ("ReadWait", "Finished"), ("Finished", "Idle")
	):
		vertices[source].EdgeToVertex(vertices[destination])

	return graph


def convertedControlFlowGraph() -> Graph:
	"""
	Return a loop, which can raise an exception, converted by :meth:`~pyTooling.ControlFlow.ControlFlowGraph.ToGraph`.

	``while`` is the loop's head, ``call -> while`` its back edge; ``call -> unwind`` is the exception's edge.

	:returns: A graph of 6 vertices and 6 edges.
	"""
	cfg =       ControlFlowGraph("main")
	condition = BasicBlock(cfg, "while")
	body =      BasicBlock(cfg, "body")
	call =      BasicBlock(cfg, "call")
	unwind =    BasicBlock(cfg, "unwind", kind=BlockKind.Unwind)
	Edge(cfg.Entry, condition, EdgeKind.FallThrough)
	Edge(condition, body, EdgeKind.FallThrough)
	Edge(body, call, EdgeKind.FallThrough)
	Edge(call, condition, EdgeKind.Jump)
	Edge(call, unwind, EdgeKind.Exception)
	Edge(condition, cfg.Exit, EdgeKind.Jump)

	return cfg.ToGraph()


def ringGraph(count: int) -> Graph:
	"""
	Return a ring: a cycle through all vertices, in their order.

	:param count: Number of vertices.
	:returns:     The graph.
	"""
	graph =    Graph()
	vertices = [Vertex(vertexID=number, graph=graph) for number in range(count)]
	for number, source in enumerate(vertices):
		source.EdgeToVertex(vertices[(number + 1) % count])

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
		self.assertIs(CycleBreaking.DepthFirst, layout.CycleBreaking)
		self.assertIs(Ranking.NetworkSimplex, layout.Ranking)
		self.assertIs(ExitPointRanking.Free, layout.ExitPointRanking)
		self.assertIs(NodePlacement.NetworkSimplex, layout.NodePlacement)
		self.assertIs(EdgeRouting.Orthogonal, layout.EdgeRouting)
		self.assertEqual(Font("monospace", 10), layout.Font)
		self.assertEqual(4, layout.Padding)
		self.assertEqual(20, layout.VertexSpacing)
		self.assertEqual(30, layout.ComponentSpacing)
		self.assertEqual(30, layout.RankSpacing)
		self.assertEqual(10, layout.EdgeSpacing)
		self.assertEqual(7, layout.ChannelMargin)
		self.assertEqual(8, layout.ArrowLength)
		self.assertEqual(10, layout.PortSpacing)
		self.assertEqual(12, layout.Sweeps)
		self.assertFalse(layout.MergeEdges)

	def test_Parameters(self) -> None:
		for keywords, exceptionType, message in (
			({"direction": None},        ValueError, "Parameter 'direction' is None."),
			({"direction": "TB"},        TypeError,  "Parameter 'direction' is not of type 'LayoutDirection'."),
			({"cycleBreaking": None},    ValueError, "Parameter 'cycleBreaking' is None."),
			({"cycleBreaking": "DFS"},   TypeError,  "Parameter 'cycleBreaking' is not of type 'CycleBreaking'."),
			({"ranking": None},         ValueError, "Parameter 'ranking' is None."),
			({"ranking": "simplex"},    TypeError,  "Parameter 'ranking' is not of type 'Ranking'."),
			({"exitPointRanking": None}, ValueError, "Parameter 'exitPointRanking' is None."),
			({"exitPointRanking": True}, TypeError,  "Parameter 'exitPointRanking' is not of type 'ExitPointRanking'."),
			({"nodePlacement": None},    ValueError, "Parameter 'nodePlacement' is None."),
			({"nodePlacement": "BK"},    TypeError,  "Parameter 'nodePlacement' is not of type 'NodePlacement'."),
			({"edgeRouting": None},      ValueError, "Parameter 'edgeRouting' is None."),
			({"edgeRouting": "ortho"},   TypeError,  "Parameter 'edgeRouting' is not of type 'EdgeRouting'."),
			({"font": None},             ValueError, "Parameter 'font' is None."),
			({"font": "monospace"},      TypeError,  "Parameter 'font' is not of type 'Font'."),
			({"padding": None},          ValueError, "Parameter 'padding' is None."),
			({"padding": "4"},           TypeError,  "Parameter 'padding' is not of type 'float' or 'int'."),
			({"padding": -1},            ValueError, "Parameter 'padding' is negative."),
			({"vertexSpacing": -1},      ValueError, "Parameter 'vertexSpacing' is negative."),
			({"componentSpacing": -1},   ValueError, "Parameter 'componentSpacing' is negative."),
			({"rankSpacing": None},     ValueError, "Parameter 'rankSpacing' is None."),
			({"rankSpacing": "30"},     TypeError,  "Parameter 'rankSpacing' is not of type 'float' or 'int'."),
			({"rankSpacing": 0},        ValueError, "Parameter 'rankSpacing' isn't positive."),
			({"edgeSpacing": 0},         ValueError, "Parameter 'edgeSpacing' isn't positive."),
			({"channelMargin": None},    ValueError, "Parameter 'channelMargin' is None."),
			({"channelMargin": -1},      ValueError, "Parameter 'channelMargin' is negative."),
			({"arrowLength": None},      ValueError, "Parameter 'arrowLength' is None."),
			({"arrowLength": "8"},       TypeError,  "Parameter 'arrowLength' is not of type 'float' or 'int'."),
			({"arrowLength": 0},         ValueError, "Parameter 'arrowLength' isn't positive."),
			({"portSpacing": "10"},      TypeError,  "Parameter 'portSpacing' is not of type 'float' or 'int'."),
			({"portSpacing": -1},        ValueError, "Parameter 'portSpacing' is negative."),
			({"sweeps": None},           ValueError, "Parameter 'sweeps' is None."),
			({"sweeps": 1.0},            TypeError,  "Parameter 'sweeps' is not of type 'int'."),
			({"sweeps": -1},             ValueError, "Parameter 'sweeps' is negative."),
			({"mergeEdges": None},       ValueError, "Parameter 'mergeEdges' is None."),
			({"mergeEdges": 1},          TypeError,  "Parameter 'mergeEdges' is not of type 'bool'."),
			({"label": "ID"},            TypeError,  "Parameter 'label' is not callable."),
			({"port": "West"},           TypeError,  "Parameter 'port' is not callable."),
			({"ports": "West"},          TypeError,  "Parameter 'ports' is not callable."),
			({"edgePort": "out"},        TypeError,  "Parameter 'edgePort' is not callable."),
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
		self.assertEqual(0, layout.RouteCount)

	def test_Vertices(self) -> None:
		graph =    exampleGraph()
		vertices = [graph.GetVertexByID(name) for name in "FGH"]
		layout =   LayeredLayout().Compute(graph, reversed(vertices))

		self.assertEqual(vertices, [placement.Vertex for placement in layout.Placements])
		self.assertEqual(2, layout.RouteCount)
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
		self.assertEqual(1, layout.RouteCount)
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


class Ranks(Testcase):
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
		layout = LayeredLayout(ranking=Ranking.NetworkSimplex).Compute(graph)

		self.assertEqual(3, layout.GetPlacement(first).Rank)
		self.assertEqual(4, layout.GetPlacement(second).Rank)

	def test_LongestPath(self) -> None:
		graph, first, second = self._Stretched()
		layout = LayeredLayout(ranking=Ranking.LongestPath).Compute(graph)

		self.assertIs(Ranking.LongestPath, LayeredLayout(ranking=Ranking.LongestPath).Ranking)
		self.assertEqual(0, layout.GetPlacement(first).Rank)
		self.assertEqual(1, layout.GetPlacement(second).Rank)

	def test_Chain(self) -> None:
		graph =    Graph()
		vertices = [Vertex(vertexID=number, graph=graph) for number in range(4)]
		for source, destination in zip(vertices, vertices[1:]):
			source.EdgeToVertex(destination)

		layout = LayeredLayout().Compute(graph)

		self.assertEqual(4, layout.RankCount)
		self.assertEqual([0, 1, 2, 3], [layout.GetPlacement(vertex).Rank for vertex in vertices])
		self.assertEqual(0, layout.ReversedEdgeCount)

	def test_EdgesPointDown(self) -> None:
		for name, graph in (
			("example", exampleGraph()),
			("random",  randomGraph(60, 60, 8))
		):
			with self.subTest(graph=name):
				layout = LayeredLayout().Compute(graph)
				for route in layout.Routes:
					sourceRank =      layout.GetPlacement(route.Edge.Source).Rank
					destinationRank = layout.GetPlacement(route.Edge.Destination).Rank
					if route.IsReversed:
						self.assertLess(destinationRank, sourceRank)
					else:
						self.assertGreater(destinationRank, sourceRank)

				for route in layout.Routes:
					if route.IsReversed:
						self.assertGreater(route.Start.Y, route.End.Y)
					else:
						self.assertLess(route.Start.Y, route.End.Y)

	def test_SourcePulledDown(self) -> None:
		graph = Graph()
		a, b, c, d, e = (Vertex(vertexID=name, graph=graph) for name in "ABCDE")
		a.EdgeToVertex(b)
		b.EdgeToVertex(c)
		c.EdgeToVertex(d)
		e.EdgeToVertex(d)

		layout = LayeredLayout().Compute(graph)

		self.assertEqual(2, layout.GetPlacement(e).Rank)

	def test_Acyclic(self) -> None:
		graph = randomGraph(80, 80, 0)
		for ranking in Ranking:
			for cycleBreaking in CycleBreaking:
				with self.subTest(ranking=ranking.name, cycleBreaking=cycleBreaking.name):
					layout = LayeredLayout(cycleBreaking=cycleBreaking, ranking=ranking).Compute(graph)

					self.assertEqual(0, layout.ReversedEdgeCount)
					for edge in graph.IterateEdges():
						self.assertLess(layout.GetPlacement(edge.Source).Rank, layout.GetPlacement(edge.Destination).Rank)

	def test_Cycle(self) -> None:
		graph = Graph()
		a, b, c = (Vertex(vertexID=name, graph=graph) for name in "ABC")
		a.EdgeToVertex(b)
		b.EdgeToVertex(c)
		back = c.EdgeToVertex(a)

		layout = LayeredLayout().Compute(graph)

		self.assertEqual(1, layout.ReversedEdgeCount)
		self.assertTrue(layout.GetRoute(back).IsReversed)
		self.assertEqual(3, layout.RankCount)

	def test_ExampleCycles(self) -> None:
		layout = LayeredLayout().Compute(exampleGraph())

		self.assertEqual(3, layout.ReversedEdgeCount)
		self.assertEqual(
			{("B", "E"), ("G", "F"), ("H", "D")},
			{(route.Edge.Source.ID, route.Edge.Destination.ID) for route in layout.Routes if route.IsReversed}
		)

	def test_ExampleCycles_Greedy(self) -> None:
		layout = LayeredLayout(cycleBreaking=CycleBreaking.Greedy).Compute(exampleGraph())

		self.assertIs(CycleBreaking.Greedy, LayeredLayout(cycleBreaking=CycleBreaking.Greedy).CycleBreaking)
		self.assertEqual(2, layout.ReversedEdgeCount)


class EntryPoints(Testcase):
	def test_ControlFlow(self) -> None:
		"""The loop's back edge is reversed, the entry is on the first rank."""
		layout = LayeredLayout().Compute(controlFlowGraph())

		self.assertEqual(
			{"entry": 0, "2": 1, "3": 2, "4": 3, "5": 4, "6": 4, "7": 5, "8": 3, "exit": 4},
			{placement.Vertex.ID: placement.Rank for placement in layout.Placements}
		)
		self.assertEqual(
			[("7", "3")],
			[(route.Edge.Source.ID, route.Edge.Destination.ID) for route in layout.Routes if route.IsReversed]
		)

	def test_ControlFlow_Converted(self) -> None:
		"""A converted control flow graph is drawn from its entry block by default; the loop's back edge is reversed."""
		layout = LayeredLayout().Compute(convertedControlFlowGraph())

		self.assertEqual(
			{"entry": 0, "exit": 2, "while": 1, "body": 2, "call": 3, "unwind": 4},
			{placement.Vertex.ID: placement.Rank for placement in layout.Placements}
		)
		self.assertEqual(
			[("call", "while")],
			[(route.Edge.Source.ID, route.Edge.Destination.ID) for route in layout.Routes if route.IsReversed]
		)

	def test_StateMachine(self) -> None:
		"""The start state is on the first rank; the transitions back to it are reversed."""
		layout = LayeredLayout().Compute(stateMachineGraph())
		ranks =  {placement.Vertex.ID: placement.Rank for placement in layout.Placements}

		self.assertEqual(0, ranks["Idle"])
		self.assertEqual(1, ranks["Check"])
		self.assertEqual(
			{("Read", "Idle"), ("Finished", "Idle"), ("Retry", "Idle"), ("Retry", "Check")},
			{(route.Edge.Source.ID, route.Edge.Destination.ID) for route in layout.Routes if route.IsReversed}
		)

	def test_StateMachine_EntryPoint(self) -> None:
		"""The search starts at the entry point: the edges back to it are reversed, it is alone on the first rank."""
		graph =             stateMachineGraph()
		graph.EntryPoints = [graph.GetVertexByID("Check")]

		layout = LayeredLayout().Compute(graph)
		ranks =  {placement.Vertex.ID: placement.Rank for placement in layout.Placements}

		self.assertEqual(0, ranks["Check"])
		self.assertEqual(1, list(ranks.values()).count(0))
		self.assertEqual(5, ranks["Idle"])
		self.assertEqual(
			{("Idle", "Check"), ("Idle", "Prepare"), ("Retry", "Check")},
			{(route.Edge.Source.ID, route.Edge.Destination.ID) for route in layout.Routes if route.IsReversed}
		)

	def test_StateMachine_EntryPoint_Greedy(self) -> None:
		"""The greedy cycle breaking ignores the entry points."""
		graph =   stateMachineGraph()
		without = LayeredLayout(cycleBreaking=CycleBreaking.Greedy).Compute(graph)

		graph.EntryPoints = [graph.GetVertexByID("Check")]
		layout =            LayeredLayout(cycleBreaking=CycleBreaking.Greedy).Compute(graph)

		self.assertEqual(
			[(placement.Rank, placement.Order, placement.BoundingBox.MinX) for placement in without.Placements],
			[(placement.Rank, placement.Order, placement.BoundingBox.MinX) for placement in layout.Placements]
		)

	def test_Ring(self) -> None:
		layout = LayeredLayout().Compute(ringGraph(10))

		self.assertEqual(list(range(10)), [placement.Rank for placement in layout.Placements])
		self.assertEqual(1, layout.ReversedEdgeCount)
		self.assertEqual(9, layout.Routes[-1].Edge.Source.ID)

	def test_Ring_EntryPoint(self) -> None:
		graph =             ringGraph(10)
		graph.EntryPoints = [graph.GetVertexByID(5)]

		for ranking in Ranking:
			with self.subTest(ranking=ranking.name):
				layout = LayeredLayout(ranking=ranking).Compute(graph)

				self.assertEqual(
					[(number - 5) % 10 for number in range(10)],
					[placement.Rank for placement in layout.Placements]
				)
				self.assertEqual(
					[(4, 5)],
					[(route.Edge.Source.ID, route.Edge.Destination.ID) for route in layout.Routes if route.IsReversed]
				)

	def test_EntryPoint_InboundEdge(self) -> None:
		"""An entry point with an inbound edge outside a cycle keeps it: no edge of a directed acyclic graph is reversed."""
		graph =   Graph()
		a, b, c = (Vertex(vertexID=name, graph=graph) for name in "ABC")
		a.EdgeToVertex(b)
		b.EdgeToVertex(c)
		graph.EntryPoints = [b]

		layout = LayeredLayout().Compute(graph)

		self.assertEqual([0, 1, 2], [placement.Rank for placement in layout.Placements])
		self.assertEqual(0, layout.ReversedEdgeCount)

	def test_EntryPoint_Rank(self) -> None:
		"""An entry point without inbound edges goes to the rank the rank assignment gives it."""
		graph =         Graph()
		a, b, c, d, e = (Vertex(vertexID=name, graph=graph) for name in "ABCDE")
		a.EdgeToVertex(b)
		b.EdgeToVertex(c)
		c.EdgeToVertex(d)
		e.EdgeToVertex(d)
		graph.EntryPoints = [e]

		for ranking in Ranking:
			with self.subTest(ranking=ranking.name):
				layout = LayeredLayout(ranking=ranking).Compute(graph)

				self.assertEqual(0, layout.GetPlacement(a).Rank)
				self.assertEqual(2, layout.GetPlacement(e).Rank)
				self.assertEqual(3, layout.GetPlacement(d).Rank)
				self.assertEqual(0, layout.ReversedEdgeCount)

	def test_EntryPoint_NotLaidOut(self) -> None:
		"""An entry point left out of the laid out vertices is ignored; the search starts at the next one."""
		graph = ringGraph(10)
		graph.GetVertexByID(4).EdgeToVertex(graph.GetVertexByID(2))
		vertices = [vertex for vertex in graph.IterateVertices() if vertex.ID < 5]

		layout = LayeredLayout().Compute(graph, vertices)

		self.assertEqual(
			[(4, 2)],
			[(route.Edge.Source.ID, route.Edge.Destination.ID) for route in layout.Routes if route.IsReversed]
		)

		graph.EntryPoints = [graph.GetVertexByID(5), graph.GetVertexByID(3)]
		layout =            LayeredLayout().Compute(graph, vertices)

		self.assertEqual(
			[(2, 3)],
			[(route.Edge.Source.ID, route.Edge.Destination.ID) for route in layout.Routes if route.IsReversed]
		)

	def test_EntryPoint_Subgraph(self) -> None:
		"""A subgraph is laid out from its own entry points."""
		graph =    Graph()
		subgraph = Subgraph(graph=graph)
		vertices = [Vertex(vertexID=number, subgraph=subgraph) for number in range(4)]
		for number, source in enumerate(vertices):
			source.EdgeToVertex(vertices[(number + 1) % 4])

		subgraph.EntryPoints = [vertices[2]]

		layout = LayeredLayout().Compute(subgraph)

		self.assertEqual([2, 3, 0, 1], [placement.Rank for placement in layout.Placements])
		self.assertEqual(
			[(1, 2)],
			[(route.Edge.Source.ID, route.Edge.Destination.ID) for route in layout.Routes if route.IsReversed]
		)

	def test_Acyclic_SameLayout(self) -> None:
		"""A directed acyclic graph gets the same layout from both cycle breakings."""
		graph =  randomGraph(150, 150, 0)
		first =  LayeredLayout(cycleBreaking=CycleBreaking.DepthFirst).Compute(graph)
		second = LayeredLayout(cycleBreaking=CycleBreaking.Greedy).Compute(graph)

		self.assertEqual(
			[(placement.Rank, placement.Order, placement.BoundingBox.MinX) for placement in first.Placements],
			[(placement.Rank, placement.Order, placement.BoundingBox.MinX) for placement in second.Placements]
		)


class ExitPoints(Testcase):
	def test_Last(self) -> None:
		"""An exit point without outbound edges goes to the last rank; one with outbound edges keeps its rank."""
		graph =         Graph()
		a, b, c, d, e = (Vertex(vertexID=name, graph=graph) for name in "ABCDE")
		a.EdgeToVertex(b)
		b.EdgeToVertex(c)
		c.EdgeToVertex(d)
		a.EdgeToVertex(e)
		graph.ExitPoints = [e, b]

		for ranking in Ranking:
			with self.subTest(ranking=ranking.name):
				before = LayeredLayout(ranking=ranking).Compute(graph)
				layout = LayeredLayout(ranking=ranking, exitPointRanking=ExitPointRanking.Last).Compute(graph)

				self.assertIs(ExitPointRanking.Last, LayeredLayout(exitPointRanking=ExitPointRanking.Last).ExitPointRanking)
				self.assertEqual(1, before.GetPlacement(e).Rank)
				self.assertEqual(3, layout.GetPlacement(e).Rank)
				self.assertEqual(1, layout.GetPlacement(b).Rank)
				self.assertEqual(4, layout.RankCount)
				self.assertEqual(0, layout.ReversedEdgeCount)

	def test_Last_ControlFlow(self) -> None:
		"""The exit block goes to the last rank, below the loop."""
		graph =             controlFlowGraph()
		graph.EntryPoints = [graph.GetVertexByID("entry")]
		graph.ExitPoints =  [graph.GetVertexByID("exit")]

		layout = LayeredLayout(exitPointRanking=ExitPointRanking.Last).Compute(graph)

		self.assertEqual(
			{"entry": 0, "2": 1, "3": 2, "4": 3, "5": 4, "6": 4, "7": 5, "8": 3, "exit": 5},
			{placement.Vertex.ID: placement.Rank for placement in layout.Placements}
		)

	def test_Last_ControlFlow_Converted(self) -> None:
		"""The exit and the unwind block of a converted control flow graph go to the last rank, without an assignment."""
		layout = LayeredLayout(exitPointRanking=ExitPointRanking.Last).Compute(convertedControlFlowGraph())

		self.assertEqual(
			{"entry": 0, "exit": 4, "while": 1, "body": 2, "call": 3, "unwind": 4},
			{placement.Vertex.ID: placement.Rank for placement in layout.Placements}
		)

	def test_Last_BackEdge(self) -> None:
		"""An exit point, whose outbound edge the cycle breaking reverses, has no outbound edges left: it goes last."""
		graph =      Graph()
		a, b, c, d = (Vertex(vertexID=name, graph=graph) for name in "ABCD")
		a.EdgeToVertex(b)
		b.EdgeToVertex(c)
		a.EdgeToVertex(d)
		d.EdgeToVertex(a)
		graph.EntryPoints = [a]
		graph.ExitPoints =  [d]

		layout = LayeredLayout(exitPointRanking=ExitPointRanking.Last).Compute(graph)

		self.assertEqual(2, layout.GetPlacement(d).Rank)
		self.assertTrue(layout.GetRoute(d.OutboundEdges[0]).IsReversed)

	def test_Free(self) -> None:
		"""By default, exit points keep the rank the rank assignment gives them."""
		graph =            controlFlowGraph()
		graph.ExitPoints = [graph.GetVertexByID("exit")]

		layout = LayeredLayout().Compute(graph)

		self.assertEqual(4, layout.GetPlacement(graph.GetVertexByID("exit")).Rank)


class Geometry(Testcase):
	def test_NoOverlap(self) -> None:
		for direction in LayoutDirection:
			for name, graph in (
				("example", exampleGraph()),
				("random",  randomGraph(80, 80, 10))
			):
				with self.subTest(direction=direction.name, graph=name):
					self.assertEqual([], boxOverlaps(LayeredLayout(direction=direction).Compute(graph)))

	def test_BoundingBox(self) -> None:
		layout = LayeredLayout().Compute(exampleGraph())
		box =    layout.BoundingBox

		self.assertAlmostEqual(0, box.MinX)
		self.assertAlmostEqual(0, box.MinY)

	def test_Endpoints(self) -> None:
		self.assertEqual([], endsOffBorders(LayeredLayout().Compute(exampleGraph())))

	def test_LongEdgeStraight(self) -> None:
		graph =    Graph()
		vertices = [Vertex(vertexID=number, graph=graph) for number in range(5)]
		for source, destination in zip(vertices, vertices[1:]):
			source.EdgeToVertex(destination)
		long = vertices[0].EdgeToVertex(vertices[4])

		layout = LayeredLayout(edgeRouting=EdgeRouting.Polyline).Compute(graph)
		route =  layout.GetRoute(long)

		self.assertEqual(8, len(route.Points))
		self.assertEqual(1, len({round(point.X, 6) for point in route.Points[1:-1]}))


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


class Crossings(Testcase):
	def test_Tree(self) -> None:
		graph =    Graph()
		vertices = [Vertex(vertexID=number, graph=graph) for number in range(15)]
		for number in range(1, 15):
			vertices[(number - 1) // 2].EdgeToVertex(vertices[number])

		self.assertEqual(0, crossings(LayeredLayout().Compute(graph)))

	def test_Untangle(self) -> None:
		graph = Graph()
		upper = [Vertex(vertexID=f"u{number}", graph=graph) for number in range(4)]
		lower = [Vertex(vertexID=f"l{number}", graph=graph) for number in range(4)]
		for number in range(4):
			upper[number].EdgeToVertex(lower[3 - number])

		layout = LayeredLayout().Compute(graph)

		self.assertEqual(0, crossings(layout))

	def test_CompleteBipartite(self) -> None:
		graph = Graph()
		upper = [Vertex(vertexID=f"u{number}", graph=graph) for number in range(3)]
		lower = [Vertex(vertexID=f"l{number}", graph=graph) for number in range(3)]
		for source in upper:
			for destination in lower:
				source.EdgeToVertex(destination)

		self.assertEqual(9, crossings(LayeredLayout(edgeRouting=EdgeRouting.Polyline).Compute(graph)))
		self.assertLessEqual(crossings(LayeredLayout().Compute(graph)), 9)

	def test_Ladder(self) -> None:
		graph =    Graph()
		vertices = [Vertex(vertexID=number, graph=graph) for number in range(12)]
		for number in range(0, 10, 2):
			vertices[number].EdgeToVertex(vertices[number + 3])
			vertices[number + 1].EdgeToVertex(vertices[number + 2])

		self.assertEqual(0, crossings(LayeredLayout().Compute(graph)))

	def test_CountCrossings(self) -> None:
		lowerEnds = [[1, 3], [5, 7], [], []]
		endAt =     [0, 0, 0, 1, 1, 0, 1, 1]

		self.assertEqual(1, LayeredLayout._CountCrossings([[0, 1], [2, 3]], lowerEnds, endAt))

	def test_CountCrossings_Ports(self) -> None:
		"""Two edges into different ports of one node cross, if their ports are in the other order than their sources."""
		lowerEnds = [[1], [3], []]

		self.assertEqual(0, LayeredLayout._CountCrossings([[0, 1], [2]], lowerEnds, [0, 0, 1, 0]))
		self.assertEqual(0, LayeredLayout._CountCrossings([[0, 1], [2]], lowerEnds, [0, -0.25, 1, 0.25]))
		self.assertEqual(1, LayeredLayout._CountCrossings([[0, 1], [2]], lowerEnds, [0, 0.25, 1, -0.25]))

	def test_SweepsReduce(self) -> None:
		graph = randomGraph(80, 80, 0)

		unsorted = crossings(LayeredLayout(sweeps=0).Compute(graph))
		sorted =   crossings(LayeredLayout().Compute(graph))

		self.assertLessEqual(sorted, unsorted)

	def test_PortOrder(self) -> None:
		"""A block's outputs feed blocks in the graph's reverse order: the blocks follow the outputs' order."""
		graph =  Graph()
		block =  Vertex(vertexID="A", graph=graph)
		others = [Vertex(vertexID=name, graph=graph) for name in "BCD"]
		for number, other in enumerate(reversed(others)):
			block.EdgeToVertex(other)["pin"] = f"o{number}"

		pins = {f"o{number}": Port(PortSide.East, order=number) for number in range(3)}
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction,
					ports=lambda vertex: pins if vertex is block else None,
					edgePort=lambda vertex, edge: edge["pin"] if vertex is block else None
				).Compute(graph)

				self.assertEqual(0, crossings(layout))

	def test_PortOrder_Inputs(self) -> None:
		"""Blocks in the graph's order feed a block's inputs in reverse: the blocks follow the inputs' order."""
		graph =  Graph()
		block =  Vertex(vertexID="A", graph=graph)
		others = [Vertex(vertexID=name, graph=graph) for name in "BCD"]
		for number, other in enumerate(reversed(others)):
			other.EdgeToVertex(block)["pin"] = f"i{number}"

		pins = {f"i{number}": Port(PortSide.West, order=number) for number in range(3)}
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction,
					ports=lambda vertex: pins if vertex is block else None,
					edgePort=lambda vertex, edge: edge["pin"] if vertex is block else None
				).Compute(graph)

				self.assertEqual(0, crossings(layout))

	def test_SidePorts(self) -> None:
		"""The ports on one side of a box, which the layout orders, are sorted, so their lines don't cross."""
		for outbound in (True, False):
			graph =  Graph()
			center = Vertex(vertexID="c", graph=graph)
			for number in range(4):
				other = Vertex(vertexID=number, graph=graph)
				if outbound:
					center.EdgeToVertex(other)
				else:
					other.EdgeToVertex(center)

			for side in PortSide:
				for direction in LayoutDirection:
					with self.subTest(outbound=outbound, side=side.name, direction=direction.name):
						layout = LayeredLayout(
							direction=direction,
							port=lambda vertex, edge: Port(side) if vertex is center else None
						).Compute(graph)

						self.assertEqual(0, crossings(layout))


class Special(Testcase):
	def test_SelfLoop(self) -> None:
		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		c =     Vertex(vertexID="C", graph=graph)
		a.EdgeToVertex(b)
		a.EdgeToVertex(c)
		loops = [b.EdgeToVertex(b), b.EdgeToVertex(b)]

		layout = LayeredLayout().Compute(graph)
		box =    layout.GetPlacement(b).BoundingBox
		other =  layout.GetPlacement(c).BoundingBox

		self.assertEqual(4, layout.RouteCount)
		reaches = []
		for loop in loops:
			route = layout.GetRoute(loop)
			self.assertTrue(route.IsSelfLoop)
			self.assertFalse(route.IsReversed)
			self.assertEqual(4, len(route.Points))
			self.assertAlmostEqual(box.MaxX, route.Start.X)
			self.assertAlmostEqual(box.MaxX, route.End.X)
			reaches.append(route.BoundingBox.MaxX)

		self.assertLess(reaches[0], reaches[1])
		if other.MinX > box.MaxX:
			self.assertLess(reaches[1], other.MinX)

	def test_MultiEdge(self) -> None:
		graph =  Graph()
		a =      Vertex(vertexID="A", graph=graph)
		b =      Vertex(vertexID="B", graph=graph)
		first =  a.EdgeToVertex(b)
		second = a.EdgeToVertex(b)
		back =   b.EdgeToVertex(a)

		layout = LayeredLayout().Compute(graph)
		starts = {round(layout.GetRoute(edge).Start.X, 6) for edge in (first, second)}

		self.assertEqual(3, layout.RouteCount)
		self.assertEqual(2, len(starts))
		self.assertTrue(layout.GetRoute(back).IsReversed)
		self.assertEqual(0, crossings(layout))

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
			self.assertEqual(0, layout.GetPlacement(vertex).Rank)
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
		self.assertEqual(
			[[(point.X, point.Y) for point in route.Points] for route in first.Routes],
			[[(point.X, point.Y) for point in route.Points] for route in second.Routes]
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
