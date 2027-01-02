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
from typing                         import Hashable

from pytest                         import mark

from pyTooling.Cartesian2D          import Size2D, BoundingBox2D
from pyTooling.Cartesian2D.Drawing  import Font
from pyTooling.ControlFlow          import ControlFlowGraph, BasicBlock, Edge, BlockKind, EdgeKind
from pyTooling.Graph                import Graph, Subgraph, Vertex, Edge as GraphEdge, NotInSameGraph
from pyTooling.Graph.Layout         import LayoutDirection, LayoutError, PortSide, Port, EdgeLabelPlacement, \
                                           GraphLayout
from pyTooling.Graph.Layout.Layered import CycleBreaking, Ranking, ExitPointRanking, NodePlacement, EdgeRouting, \
                                           EdgeLabelPosition, GroupLayout, BoxStyle, LayeredLayout
from pyTooling.Testing              import Testcase

from tests.unit.Graph.Layout.Corpus import chain, ring, longSkipEdge, twoCycle, completeBipartite, crossedMatching, \
                                           binaryTree, ladder, exampleGraph, stateMachine, controlFlow, randomGraph, \
                                           randomGroups, crossings, bends, boxOverlaps, routesThroughBoxes, \
                                           routeOverlaps, junctionsOffRoutes, endsOffBorders, labelOverlaps, frameErrors


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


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


def layoutGeometry(
	layout: GraphLayout
) -> tuple[list[tuple[Hashable, int, int, float, float]], list[list[tuple[float, float]]]]:
	"""
	Return the placements and the route points of a layout, to compare two layouts.

	:param layout: The layout.
	:returns:      Each vertex' ID, rank, order and box corner, and each route's points.
	"""
	return (
		[
			(placement.Vertex.ID, placement.Rank, placement.Order, placement.BoundingBox.MinX, placement.BoundingBox.MinY)
			for placement in layout.Placements
		],
		[[(point.X, point.Y) for point in route.Points] for route in layout.Routes]
	)


def eventLabel(edge: GraphEdge) -> str:
	"""
	Return an edge's value as its label.

	:param edge: The edge.
	:returns:    The value as text.
	"""
	return str(edge.Value)


class Settings(Testcase):
	def test_Defaults(self) -> None:
		layout = LayeredLayout()

		self.assertIs(LayoutDirection.TopToBottom, layout.Direction)
		self.assertIs(CycleBreaking.Automatic, layout.CycleBreaking)
		self.assertIs(Ranking.NetworkSimplex, layout.Ranking)
		self.assertIs(ExitPointRanking.Free, layout.ExitPointRanking)
		self.assertIs(NodePlacement.NetworkSimplex, layout.NodePlacement)
		self.assertIs(EdgeRouting.Orthogonal, layout.EdgeRouting)
		self.assertIs(EdgeLabelPosition.Center, layout.EdgeLabelPosition)
		self.assertEqual(Font("monospace", 10, isMonospaced=True), layout.Font)
		self.assertEqual(4, layout.Padding)
		self.assertEqual(BoxStyle(), layout.DefaultBoxStyle)
		self.assertEqual(20, layout.VertexSpacing)
		self.assertEqual(30, layout.ComponentSpacing)
		self.assertEqual(30, layout.RankSpacing)
		self.assertEqual(10, layout.EdgeSpacing)
		self.assertEqual(4, layout.EdgeLabelSpacing)
		self.assertEqual(7, layout.ChannelMargin)
		self.assertEqual(8, layout.ArrowLength)
		self.assertEqual(0, layout.PortMarkerLength)
		self.assertEqual(10, layout.PortSpacing)
		self.assertEqual(12, layout.Sweeps)
		self.assertFalse(layout.ModelOrder)
		self.assertFalse(layout.FeedbackEdges)
		self.assertFalse(layout.MergeEdges)
		self.assertIs(GroupLayout.Recursive, layout.GroupLayout)
		self.assertFalse(layout.BorderPorts)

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
			({"edgeLabelPosition": None}, ValueError, "Parameter 'edgeLabelPosition' is None."),
			(
				{"edgeLabelPosition": "tail"},
				TypeError,
				"Parameter 'edgeLabelPosition' is not of type 'EdgeLabelPosition'."
			),
			({"font": None},             ValueError, "Parameter 'font' is None."),
			({"font": "monospace"},      TypeError,  "Parameter 'font' is not of type 'Font'."),
			({"padding": None},          ValueError, "Parameter 'padding' is None."),
			({"padding": "4"},           TypeError,  "Parameter 'padding' is not of type 'float' or 'int'."),
			({"padding": -1},            ValueError, "Parameter 'padding' is negative."),
			({"defaultBoxStyle": None},  ValueError, "Parameter 'defaultBoxStyle' is None."),
			({"defaultBoxStyle": True},  TypeError,  "Parameter 'defaultBoxStyle' is not of type 'BoxStyle'."),
			({"vertexSpacing": -1},      ValueError, "Parameter 'vertexSpacing' is negative."),
			({"componentSpacing": -1},   ValueError, "Parameter 'componentSpacing' is negative."),
			({"rankSpacing": None},     ValueError, "Parameter 'rankSpacing' is None."),
			({"rankSpacing": "30"},     TypeError,  "Parameter 'rankSpacing' is not of type 'float' or 'int'."),
			({"rankSpacing": 0},        ValueError, "Parameter 'rankSpacing' isn't positive."),
			({"edgeSpacing": 0},         ValueError, "Parameter 'edgeSpacing' isn't positive."),
			({"edgeLabelSpacing": None}, ValueError, "Parameter 'edgeLabelSpacing' is None."),
			({"edgeLabelSpacing": "4"},  TypeError,  "Parameter 'edgeLabelSpacing' is not of type 'float' or 'int'."),
			({"edgeLabelSpacing": -1},   ValueError, "Parameter 'edgeLabelSpacing' is negative."),
			({"channelMargin": None},    ValueError, "Parameter 'channelMargin' is None."),
			({"channelMargin": -1},      ValueError, "Parameter 'channelMargin' is negative."),
			({"arrowLength": None},      ValueError, "Parameter 'arrowLength' is None."),
			({"arrowLength": "8"},       TypeError,  "Parameter 'arrowLength' is not of type 'float' or 'int'."),
			({"arrowLength": 0},         ValueError, "Parameter 'arrowLength' isn't positive."),
			({"portMarkerLength": None}, ValueError, "Parameter 'portMarkerLength' is None."),
			({"portMarkerLength": "8"},  TypeError,  "Parameter 'portMarkerLength' is not of type 'float' or 'int'."),
			({"portMarkerLength": -1},   ValueError, "Parameter 'portMarkerLength' is negative."),
			({"portSpacing": "10"},      TypeError,  "Parameter 'portSpacing' is not of type 'float' or 'int'."),
			({"portSpacing": -1},        ValueError, "Parameter 'portSpacing' is negative."),
			({"sweeps": None},           ValueError, "Parameter 'sweeps' is None."),
			({"sweeps": 1.0},            TypeError,  "Parameter 'sweeps' is not of type 'int'."),
			({"sweeps": -1},             ValueError, "Parameter 'sweeps' is negative."),
			({"modelOrder": None},       ValueError, "Parameter 'modelOrder' is None."),
			({"modelOrder": 1},          TypeError,  "Parameter 'modelOrder' is not of type 'bool'."),
			({"feedbackEdges": None},    ValueError, "Parameter 'feedbackEdges' is None."),
			({"feedbackEdges": 1},       TypeError,  "Parameter 'feedbackEdges' is not of type 'bool'."),
			({"mergeEdges": None},       ValueError, "Parameter 'mergeEdges' is None."),
			({"mergeEdges": 1},          TypeError,  "Parameter 'mergeEdges' is not of type 'bool'."),
			({"groupPadding": None},     ValueError, "Parameter 'groupPadding' is None."),
			({"groupPadding": -1},       ValueError, "Parameter 'groupPadding' is negative."),
			({"groupLayout": None},      ValueError, "Parameter 'groupLayout' is None."),
			({"groupLayout": "nested"},  TypeError,  "Parameter 'groupLayout' is not of type 'GroupLayout'."),
			({"borderPorts": None},      ValueError, "Parameter 'borderPorts' is None."),
			({"borderPorts": 1},         TypeError,  "Parameter 'borderPorts' is not of type 'bool'."),
			({"label": "ID"},            TypeError,  "Parameter 'label' is not callable."),
			({"size": (10, 10)},         TypeError,  "Parameter 'size' is not callable."),
			({"boxStyle": BoxStyle()},   TypeError,  "Parameter 'boxStyle' is not callable."),
			({"edgeLabel": "event"},     TypeError,  "Parameter 'edgeLabel' is not callable."),
			({"port": "West"},           TypeError,  "Parameter 'port' is not callable."),
			({"ports": "West"},          TypeError,  "Parameter 'ports' is not callable."),
			({"edgePort": "out"},        TypeError,  "Parameter 'edgePort' is not callable."),
			({"group": "lib"},           TypeError,  "Parameter 'group' is not callable."),
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					LayeredLayout(**keywords)
				self.assertEqual(message, str(context.exception))

	def test_BorderPortsWithIntegratedGroups(self) -> None:
		with self.assertRaises(ValueError) as context:
			LayeredLayout(group=lambda vertex: "lib", groupLayout=GroupLayout.Integrated, borderPorts=True)

		self.assertEqual("Parameter 'borderPorts' isn't supported with groups laid out integrated.", str(context.exception))
		self.assertEqual(
			["Use 'groupLayout=GroupLayout.Recursive' for border ports with groups."],
			context.exception.__notes__
		)

		for keywords in (
			{"group": lambda vertex: "lib", "groupLayout": GroupLayout.Recursive,  "borderPorts": True},
			{"group": None,                 "groupLayout": GroupLayout.Integrated, "borderPorts": True},
			{"group": lambda vertex: "lib", "groupLayout": GroupLayout.Integrated, "borderPorts": False}
		):
			with self.subTest(keywords=keywords):
				LayeredLayout(**keywords)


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
		graph =        Graph()
		otherGraph =   Graph()
		subgraph =     Subgraph(graph)
		foreign =      "Element of parameter 'vertices' isn't a vertex of parameter 'graph'."
		typeMessage =  "Element of parameter 'vertices' is not of type 'Vertex'."
		singleVertex = "Parameter 'vertices' is a single element, not an iterable of elements."
		for arguments, exceptionType, message in (
			((None, ),                             ValueError,     "Parameter 'graph' is None."),
			((1, ),                                TypeError,      "Parameter 'graph' is not of type 'BaseGraph'."),
			((graph, 1),                           TypeError,      "Parameter 'vertices' is not iterable."),
			((graph, Vertex(graph=graph)),         TypeError,      singleVertex),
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


def overlaps(first: BoundingBox2D, second: BoundingBox2D) -> bool:
	"""
	Return, if the insides of two boxes overlap.

	:param first:  The first box.
	:param second: The second box.
	:returns:      ``True``, if the boxes overlap.
	"""
	return (
		first.MinX < second.MaxX - 1e-6 and second.MinX < first.MaxX - 1e-6 and
		first.MinY < second.MaxY - 1e-6 and second.MinY < first.MaxY - 1e-6
	)


class Sizes(Testcase):
	"""Parameter ``size``: the minimum size of a vertex' box; a longer label grows the box."""

	def test_Size(self) -> None:
		graph = Graph()
		Vertex(vertexID="A", graph=graph)
		Vertex(vertexID="B", graph=graph)

		layout = LayeredLayout(
			label=lambda vertex: vertex.ID,
			size=lambda vertex: Size2D(60, 30) if vertex.ID == "A" else None
		).Compute(graph)
		first =  layout.Placements[0].BoundingBox
		second = layout.Placements[1].BoundingBox

		self.assertAlmostEqual(60, first.Width)
		self.assertAlmostEqual(30, first.Height)
		self.assertAlmostEqual(6 + 8, second.Width)
		self.assertAlmostEqual(10 + 8, second.Height)

	def test_Size_LongerLabel(self) -> None:
		"""A label longer than the size grows the box' width; the size keeps the height."""
		graph = Graph()
		Vertex(vertexID="WaitForAcknowledge", graph=graph)

		layout = LayeredLayout(label=lambda vertex: vertex.ID, size=lambda vertex: Size2D(80, 30)).Compute(graph)
		box =    layout.Placements[0].BoundingBox

		self.assertAlmostEqual(18 * 6 + 8, box.Width)
		self.assertAlmostEqual(30, box.Height)

	def test_Size_EmptyLabel(self) -> None:
		"""An empty label keeps one line's height plus the padding in a box with a size, like a pseudo-state."""
		graph = Graph()
		Vertex(vertexID="initial", graph=graph)
		Vertex(vertexID="dot", graph=graph)
		Vertex(vertexID="unsized", graph=graph)
		sizes = {"initial": Size2D(12, 12), "dot": Size2D(18, 18)}

		layout = LayeredLayout(label=lambda vertex: "", size=lambda vertex: sizes.get(vertex.ID)).Compute(graph)

		self.assertAlmostEqual(12, layout.Placements[0].BoundingBox.Width)
		self.assertAlmostEqual(10 + 8, layout.Placements[0].BoundingBox.Height)
		self.assertAlmostEqual(18, layout.Placements[1].BoundingBox.Width)
		self.assertAlmostEqual(18, layout.Placements[1].BoundingBox.Height)
		self.assertAlmostEqual(8, layout.Placements[2].BoundingBox.Width)
		self.assertAlmostEqual(10 + 8, layout.Placements[2].BoundingBox.Height)

	def test_Size_Directions(self) -> None:
		"""Width and height of the size are those of the box on the screen, in every direction."""
		graph = Graph()
		Vertex(vertexID="A", graph=graph).EdgeToVertex(Vertex(vertexID="B", graph=graph))
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(direction=direction, size=lambda vertex: Size2D(50, 20)).Compute(graph)
				for placement in layout.Placements:
					self.assertAlmostEqual(50, placement.BoundingBox.Width)
					self.assertAlmostEqual(20, placement.BoundingBox.Height)

	def test_Size_Ports(self) -> None:
		"""Ports, which need more room than the size, still grow the box."""
		graph =  Graph()
		source = Vertex(vertexID="S", graph=graph)
		for number in range(5):
			source.EdgeToVertex(Vertex(vertexID=f"D{number}", graph=graph))

		layout = LayeredLayout(
			label=lambda vertex: vertex.ID,
			size=lambda vertex: Size2D(20, 20) if vertex is source else None
		).Compute(graph)
		box =    layout.GetPlacement(source).BoundingBox

		self.assertAlmostEqual(6 * 10, box.Width)
		self.assertAlmostEqual(20, box.Height)

	def test_Size_NoSize2D(self) -> None:
		graph = Graph()
		Vertex(vertexID="A", graph=graph)

		with self.assertRaises(TypeError) as context:
			LayeredLayout(size=lambda vertex: (10, 10)).Compute(graph)
		self.assertEqual("Size function returned neither None nor a 'Size2D'.", str(context.exception))
		self.assertEqual(["Got type 'tuple' for vertex <vertex: vertexID='A'>."], context.exception.__notes__)

	def test_Size_Negative(self) -> None:
		graph = Graph()
		Vertex(vertexID="A", graph=graph)
		for size in (Size2D(-1, 10), Size2D(10, -1)):
			with self.subTest(size=size):
				with self.assertRaises(ValueError) as context:
					LayeredLayout(size=lambda vertex: size).Compute(graph)
				self.assertEqual("Size function returned a size with a negative width or height.", str(context.exception))


class PortLabels(Testcase):
	"""A named port's label inside the box next to the port; the box holds the labels and the vertex' label."""

	@staticmethod
	def _Block(ports: dict[str, Port], label: str = "add", **keywords) -> GraphLayout:
		"""
		Return the layout of a single block with named ports.

		:param ports:    The named ports.
		:param label:    The block's label.
		:param keywords: Further settings of the layout.
		:returns:        The layout.
		"""
		graph = Graph()
		Vertex(vertexID="block", graph=graph)

		return LayeredLayout(label=lambda vertex: label, ports=lambda vertex: ports, **keywords).Compute(graph)

	def test_Label(self) -> None:
		layout = self._Block({
			"a": Port(PortSide.West, order=0, label="a"),
			"b": Port(PortSide.West, order=1, label="b"),
			"s": Port(PortSide.East, label="sum"),
			"x": Port(PortSide.East)
		})
		placement = layout.Placements[0]
		box =       placement.BoundingBox
		ports =     placement.Ports

		self.assertEqual(["a", "b", "sum", None], [port.Label for port in ports.values()])
		self.assertIsNone(ports["x"].LabelBoundingBox)
		for name in ("a", "b"):
			labelBox = ports[name].LabelBoundingBox
			self.assertAlmostEqual(box.MinX + 4, labelBox.MinX)
			self.assertAlmostEqual(6, labelBox.Width)
			self.assertAlmostEqual(ports[name].Position.Y, labelBox.Center.Y)

		labelBox = ports["s"].LabelBoundingBox
		self.assertAlmostEqual(box.MaxX - 4, labelBox.MaxX)
		self.assertAlmostEqual(18, labelBox.Width)
		self.assertAlmostEqual(10, labelBox.Height)
		self.assertAlmostEqual(ports["s"].Position.Y, labelBox.Center.Y)

	def test_BoxSize(self) -> None:
		"""The vertex' label is centered between the longer label of each pair of opposite sides."""
		layout = self._Block({"a": Port(PortSide.West, label="a"), "s": Port(PortSide.East, label="sum")})
		box =    layout.Placements[0].BoundingBox

		self.assertAlmostEqual(18 + 2 * 4 + 2 * (18 + 4), box.Width)
		self.assertAlmostEqual(10 + 2 * 4, box.Height)

		layout = self._Block({"n": Port(PortSide.North, label="in"), "s": Port(PortSide.South, label="out\nbus")})
		box =    layout.Placements[0].BoundingBox

		self.assertAlmostEqual(18 + 2 * 4, box.Width)
		self.assertAlmostEqual(10 + 2 * 4 + 2 * (22 + 4), box.Height)

	def test_NoOverlap(self) -> None:
		"""The labels of the ports and the vertex' label, centered in the box, don't overlap."""
		layout = self._Block(
			{
				"a":  Port(PortSide.West, label="a"),
				"d":  Port(PortSide.West, label="data_in"),
				"b":  Port(PortSide.West, label="b"),
				"q":  Port(PortSide.East, label="q"),
				"en": Port(PortSide.North, label="en"),
				"o":  Port(PortSide.South, label="out")
			},
			label="register"
		)
		box =         layout.Placements[0].BoundingBox
		center =      box.Center
		vertexLabel = BoundingBox2D(center.X - 8 * 3, center.Y - 5, center.X + 8 * 3, center.Y + 5)
		labelBoxes =  [port.LabelBoundingBox for port in layout.Placements[0].Ports.values()]

		for labelBox in labelBoxes:
			self.assertFalse(overlaps(vertexLabel, labelBox))
			self.assertTrue(box.MinX <= labelBox.MinX and labelBox.MaxX <= box.MaxX)
			self.assertTrue(box.MinY <= labelBox.MinY and labelBox.MaxY <= box.MaxY)

		for number, first in enumerate(labelBoxes):
			for second in labelBoxes[number + 1:]:
				self.assertFalse(overlaps(first, second))

	def test_Clamped(self) -> None:
		"""A label of a port near a corner stays inside its side."""
		layout = self._Block({
			"n": Port(PortSide.North, offset=0, label="north"),
			"w": Port(PortSide.West, offset=0, label="w")
		})
		box =   layout.Placements[0].BoundingBox
		north = layout.Placements[0].Ports["n"].LabelBoundingBox
		west =  layout.Placements[0].Ports["w"].LabelBoundingBox

		self.assertAlmostEqual(box.MinX + 4, north.MinX)
		self.assertAlmostEqual(box.MinY + 4, north.MinY)
		self.assertAlmostEqual(box.MinY + 4, west.MinY)
		self.assertAlmostEqual(box.MinX + 4, west.MinX)

	def test_LargeOffset(self) -> None:
		"""A box grows by a port's offset beyond its side plus the port's room; the label stays beside the port."""
		for side in PortSide:
			isAlongX = side is PortSide.North or side is PortSide.South
			for label, portSpacing, room in (
				(None,             10, 10),
				("p",              10, 10),
				("p",              25, 25),
				("enable",         10, 18 + 4 if isAlongX else 10),
				("one\ntwo\nthree", 10, 15 + 4 if isAlongX else 17 + 4)
			):
				pins = {"near": Port(side, offset=80 - 2 * room, label="p"), "far": Port(side, offset=80, label=label)}
				for direction in LayoutDirection:
					for style in (BoxStyle(), BoxStyle(header=True)):
						with self.subTest(
							side=side.name, label=label, spacing=portSpacing, direction=direction.name, header=style.Header
						):
							layout =    self._Block(pins, "r", direction=direction, portSpacing=portSpacing, defaultBoxStyle=style)
							placement = layout.Placements[0]
							box =       placement.BoundingBox
							far =       placement.Ports["far"]
							near =      placement.Ports["near"]
							if isAlongX:
								self.assertAlmostEqual(80 + room, box.Width)
								self.assertAlmostEqual(box.MinX + 80, far.Position.X)
							else:
								header = placement.Header or 0.0
								self.assertAlmostEqual(header + 80 + room, box.Height)
								self.assertAlmostEqual(box.MinY + header + 80, far.Position.Y)

							if label is not None:
								center = far.LabelBoundingBox.Center
								self.assertAlmostEqual(
									far.Position.X if isAlongX else far.Position.Y, center.X if isAlongX else center.Y
								)
								self.assertFalse(overlaps(near.LabelBoundingBox, far.LabelBoundingBox))

	def test_LargeOffset_BothSides(self) -> None:
		"""Offsets beyond opposite sides both get their room, whichever port is named first."""
		west = {"w": Port(PortSide.West, offset=50, label="w")}
		east = {"e": Port(PortSide.East, offset=55, label="e")}
		for pins in ({**west, **east}, {**east, **west}):
			for direction in LayoutDirection:
				with self.subTest(first=next(iter(pins)), direction=direction.name):
					placement = self._Block(pins, direction=direction).Placements[0]
					box =       placement.BoundingBox

					self.assertAlmostEqual(55 + 10, box.Height)
					self.assertAlmostEqual(box.MinY + 50, placement.Ports["w"].Position.Y)
					self.assertAlmostEqual(box.MinY + 55, placement.Ports["e"].Position.Y)

	def test_LargeOffset_Inside(self) -> None:
		"""A box, whose side is long enough for an offset, doesn't grow for a port without a label near or on the corner."""
		for offset in (45, 58, 60):
			with self.subTest(offset=offset):
				pins =   {"n": Port(PortSide.North, offset=offset), "w": Port(PortSide.West, offset=offset)}
				layout = self._Block(pins, size=lambda vertex: Size2D(60, 60))
				box =    layout.Placements[0].BoundingBox

				self.assertAlmostEqual(60, box.Width)
				self.assertAlmostEqual(60, box.Height)
				self.assertAlmostEqual(box.MinX + offset, layout.Placements[0].Ports["n"].Position.X)
				self.assertAlmostEqual(box.MinY + offset, layout.Placements[0].Ports["w"].Position.Y)

		pins =   {number: Port(PortSide.West) for number in range(4)}
		layout = self._Block({"e": Port(PortSide.East, offset=45), **pins})

		self.assertAlmostEqual(5 * 10, layout.Placements[0].BoundingBox.Height)

	def test_OffsetNearCorner_Neighbour(self) -> None:
		"""The labels of two ports, which are more than the port spacing apart, don't overlap near the last corner."""
		layout =    self._Block(
			{"en": Port(PortSide.West, offset=46, label="en"), "clk": Port(PortSide.West, offset=58, label="clk")},
			size=lambda vertex: Size2D(90, 60)
		)
		placement = layout.Placements[0]

		self.assertAlmostEqual(90, placement.BoundingBox.Width)
		self.assertAlmostEqual(58 + 5 + 4, placement.BoundingBox.Height)
		self.assertFalse(overlaps(placement.Ports["en"].LabelBoundingBox, placement.Ports["clk"].LabelBoundingBox))

	def test_OffsetNearCorner_LabelFits(self) -> None:
		"""A box doesn't grow for an offset on its side, if the port's label fits, whatever the port spacing is."""
		for portSpacing in (10, 25):
			for offset, height in ((9, 18), (10, 19), (18, 27), (19, 19 + max(portSpacing, 9))):
				with self.subTest(portSpacing=portSpacing, offset=offset):
					layout =    self._Block({"a": Port(PortSide.West, offset=offset, label="a")}, portSpacing=portSpacing)
					placement = layout.Placements[0]

					self.assertAlmostEqual(height, placement.BoundingBox.Height)
					self.assertAlmostEqual(placement.BoundingBox.MinY + offset, placement.Ports["a"].Position.Y)

	def test_OffsetNearCorner(self) -> None:
		"""A box with a minimum size grows as far as a port's label needs, if the port is on its side near the corner."""
		for side in PortSide:
			isAlongX = side is PortSide.North or side is PortSide.South
			for offset, label, width, height in (
				(46, "clk",    60,          60),
				(51, "clk",    51 + 9 + 4,  60),
				(58, "clk",    58 + 9 + 4,  58 + 5 + 4),
				(60, "clk",    60 + 9 + 4,  60 + 5 + 4),
				(46, "enable", 46 + 18 + 4, 60)
			):
				pins = {"near": Port(side, offset=offset - 30, label="en"), "last": Port(side, offset=offset, label=label)}
				for direction in LayoutDirection:
					for style in (BoxStyle(), BoxStyle(header=True)):
						with self.subTest(
							side=side.name, offset=offset, label=label, direction=direction.name, header=style.Header
						):
							header =    18 if style.Header else 0
							layout =    self._Block(
								pins, "reg", direction=direction, defaultBoxStyle=style, size=lambda vertex: Size2D(60, 60 + header)
							)
							placement = layout.Placements[0]
							box =       placement.BoundingBox
							last =      placement.Ports["last"]
							center =    last.LabelBoundingBox.Center
							if isAlongX:
								self.assertAlmostEqual(width, box.Width)
								self.assertAlmostEqual(box.MinX + offset, last.Position.X)
								self.assertAlmostEqual(last.Position.X, center.X)
							else:
								self.assertAlmostEqual(header + height, box.Height)
								self.assertAlmostEqual(box.MinY + header + offset, last.Position.Y)
								self.assertAlmostEqual(last.Position.Y, center.Y)

							self.assertFalse(overlaps(placement.Ports["near"].LabelBoundingBox, last.LabelBoundingBox))

	def test_Directions(self) -> None:
		"""A port's side and its label's place are those on the screen, in every direction."""
		ports = {"a": Port(PortSide.West, label="a"), "s": Port(PortSide.East, label="sum")}
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout =    self._Block(ports, direction=direction)
				placement = layout.Placements[0]
				box =       placement.BoundingBox

				self.assertAlmostEqual(18 + 2 * 4 + 2 * (18 + 4), box.Width)
				self.assertAlmostEqual(box.MinX + 4, placement.Ports["a"].LabelBoundingBox.MinX)
				self.assertAlmostEqual(box.MaxX - 4, placement.Ports["s"].LabelBoundingBox.MaxX)

	def test_Size(self) -> None:
		"""The port labels grow a box with a smaller size."""
		ports =  {"a": Port(PortSide.West, label="a"), "s": Port(PortSide.East, label="sum")}
		layout = self._Block(ports, label="", size=lambda vertex: Size2D(20, 40))
		box =    layout.Placements[0].BoundingBox

		self.assertAlmostEqual(2 * 4 + 2 * (18 + 4), box.Width)
		self.assertAlmostEqual(40, box.Height)

	def test_Routes(self) -> None:
		"""Edges between labelled pins end at the pins."""
		graph = Graph()
		add =   Vertex(vertexID="add", graph=graph)
		reg =   Vertex(vertexID="reg", graph=graph)
		edge =  add.EdgeToVertex(reg)
		pins =  {
			add: {"s": Port(PortSide.East, label="sum")},
			reg: {"d": Port(PortSide.West, label="d"), "q": Port(PortSide.East, label="q")}
		}
		layout = LayeredLayout(
			direction=LayoutDirection.LeftToRight,
			ports=lambda vertex: pins[vertex],
			edgePort=lambda vertex, edge: "s" if vertex is add else "d"
		).Compute(graph)
		route = layout.GetRoute(edge)

		self.assertIs(layout.GetPlacement(add).Ports["s"], route.SourcePort)
		self.assertIs(layout.GetPlacement(reg).Ports["d"], route.DestinationPort)
		self.assertEqual([], endsOffBorders(layout))

	def test_PortFunction(self) -> None:
		"""A port with a label isn't a named port, if the port function returns it."""
		graph = Graph()
		Vertex(vertexID="A", graph=graph).EdgeToVertex(Vertex(vertexID="B", graph=graph))

		with self.assertRaises(LayoutError) as context:
			LayeredLayout(port=lambda vertex, edge: Port(PortSide.East, label="q")).Compute(graph)
		self.assertEqual("Port function returned a port with a label.", str(context.exception))
		self.assertEqual(
			[
				"Got <Port East label='q'> for vertex <vertex: vertexID='A'>.",
				"Return a port with a label from the ports function as a named port."
			],
			context.exception.__notes__
		)


class BoxStyles(Testcase):
	"""The style of a vertex' box: its label centered or in a header row."""

	def test_BoxStyle(self) -> None:
		self.assertFalse(BoxStyle().Header)
		self.assertTrue(BoxStyle(header=True).Header)
		self.assertFalse(BoxStyle(False).Header)
		self.assertEqual("BoxStyle(header=True)", repr(BoxStyle(header=True)))

	def test_BoxStyle_Parameters(self) -> None:
		with self.assertRaises(ValueError) as context:
			BoxStyle(header=None)
		self.assertEqual("Parameter 'header' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			BoxStyle(header=1)
		self.assertEqual("Parameter 'header' is not of type 'bool'.", str(context.exception))
		self.assertEqual(["Got type 'int'."], context.exception.__notes__)

	def test_BoxStyle_Equality(self) -> None:
		self.assertTrue(BoxStyle() == BoxStyle(header=False))
		self.assertTrue(BoxStyle(header=True) == BoxStyle(header=True))
		self.assertFalse(BoxStyle() == BoxStyle(header=True))
		self.assertTrue(BoxStyle() != BoxStyle(header=True))
		self.assertFalse(BoxStyle(header=True) != BoxStyle(header=True))
		self.assertEqual(hash(BoxStyle(header=True)), hash(BoxStyle(header=True)))
		self.assertEqual(2, len({BoxStyle(), BoxStyle(header=False), BoxStyle(header=True)}))

		for operator, compare in (("==", lambda style: style == True), ("!=", lambda style: style != True)):
			with self.subTest(operator=operator):
				with self.assertRaises(TypeError) as context:
					compare(BoxStyle())
				self.assertEqual(f"Second operand is not supported by {operator} operator.", str(context.exception))
				self.assertEqual(
					["Got type 'bool'.", "Supported types for second operand: BoxStyle"],
					context.exception.__notes__
				)


class HeaderRows(Testcase):
	"""The vertex' label in a header row above the ports of the box' west and east side (BoxStyle(header=True))."""

	@staticmethod
	def _Block(ports: dict[str, Port], label: str = "add", **keywords) -> GraphLayout:
		"""
		Return the layout of a single block with named ports and a header row.

		:param ports:    The named ports.
		:param label:    The block's label.
		:param keywords: Further settings of the layout.
		:returns:        The layout.
		"""
		graph = Graph()
		Vertex(vertexID="block", graph=graph)

		return LayeredLayout(
			label=lambda vertex: label, ports=lambda vertex: ports, defaultBoxStyle=BoxStyle(header=True), **keywords
		).Compute(graph)

	def test_Header(self) -> None:
		"""The header row is the label plus the padding; the box is as wide as the label or the longest pair of labels."""
		layout = self._Block({
			"a": Port(PortSide.West, order=0, label="a"),
			"b": Port(PortSide.West, order=1, label="b"),
			"s": Port(PortSide.East, label="s")
		})
		placement = layout.Placements[0]
		box =       placement.BoundingBox

		self.assertAlmostEqual(10 + 2 * 4, placement.Header)
		self.assertAlmostEqual(18 + 2 * 4, box.Width)
		self.assertAlmostEqual(18 + 3 * 10, box.Height)
		for name, offset in (("a", 18 + 10), ("b", 18 + 20), ("s", 18 + 15)):
			self.assertAlmostEqual(box.MinY + offset, placement.Ports[name].Position.Y)

		layout = self._Block({"a": Port(PortSide.West, label="data"), "s": Port(PortSide.East, label="sum")}, label="r")
		box =    layout.Placements[0].BoundingBox

		self.assertAlmostEqual((24 + 4) + (18 + 4) + 4, box.Width)
		self.assertAlmostEqual(18 + 18, box.Height)

	def test_Header_NoPorts(self) -> None:
		"""A box without ports has a header row and a body of one line plus the padding."""
		layout =    self._Block({}, label="idle")
		placement = layout.Placements[0]

		self.assertAlmostEqual(24 + 2 * 4, placement.BoundingBox.Width)
		self.assertAlmostEqual(18 + 18, placement.BoundingBox.Height)
		self.assertAlmostEqual(18, placement.Header)

	def test_Header_Labels(self) -> None:
		"""The labels of the ports are below the separator."""
		layout = self._Block({
			"w":  Port(PortSide.West, offset=0, label="w"),
			"e":  Port(PortSide.East, label="e"),
			"n":  Port(PortSide.North, label="n"),
			"s":  Port(PortSide.South, label="s")
		})
		placement = layout.Placements[0]
		box =       placement.BoundingBox
		separator = box.MinY + placement.Header
		ports =     placement.Ports

		self.assertAlmostEqual(separator, ports["w"].Position.Y)
		self.assertAlmostEqual(separator + 4, ports["w"].LabelBoundingBox.MinY)
		self.assertAlmostEqual(separator + 4, ports["n"].LabelBoundingBox.MinY)
		self.assertAlmostEqual(box.MaxY - 4, ports["s"].LabelBoundingBox.MaxY)
		self.assertAlmostEqual(box.MinY, ports["n"].Position.Y)
		self.assertAlmostEqual(18 + (10 + 4) + 18 + (10 + 4), box.Height)
		for name in ("w", "e", "n", "s"):
			self.assertTrue(ports[name].LabelBoundingBox.MinY >= separator + 4 - 1e-6)

	def test_Header_Offsets(self) -> None:
		"""The offset of a port on the west and east side counts from the separator; on the north side from the corner."""
		layout = self._Block({
			"a": Port(PortSide.West, offset=6, label="a"),
			"b": Port(PortSide.West, offset=16, label="b"),
			"s": Port(PortSide.East, offset=11, label="s"),
			"n": Port(PortSide.North, offset=5)
		})
		placement = layout.Placements[0]
		box =       placement.BoundingBox
		separator = box.MinY + placement.Header

		self.assertAlmostEqual(18, placement.Header)
		for name, offset in (("a", 6), ("b", 16), ("s", 11)):
			self.assertAlmostEqual(separator + offset, placement.Ports[name].Position.Y)
			self.assertAlmostEqual(offset, placement.Ports[name].Position.Y - separator)

		self.assertAlmostEqual(box.MinX + 5, placement.Ports["n"].Position.X)

		layout =    self._Block({"a": Port(PortSide.West, offset=40, label="a")})
		placement = layout.Placements[0]

		self.assertAlmostEqual(18 + 40 + 10, placement.BoundingBox.Height)
		self.assertAlmostEqual(placement.BoundingBox.MinY + 18 + 40, placement.Ports["a"].Position.Y)

	def test_Header_Offsets_Directions(self) -> None:
		"""The offsets count from the separator in every direction; a font's size doesn't move the ports."""
		graph = Graph()
		block = Vertex(vertexID="add", graph=graph)
		pins =  {
			"a": Port(PortSide.West, offset=5, label="a"),
			"b": Port(PortSide.West, offset=15, label="b"),
			"s": Port(PortSide.East, offset=10, label="s")
		}
		Vertex(vertexID="in", graph=graph).EdgeToVertex(block)
		block.EdgeToVertex(Vertex(vertexID="out", graph=graph))

		for direction in LayoutDirection:
			for size in (10, 16):
				with self.subTest(direction=direction.name, size=size):
					layout = LayeredLayout(
						direction=direction,
						font=Font("monospace", size),
						ports=lambda vertex: pins if vertex is block else None,
						boxStyle=lambda vertex: BoxStyle(header=True) if vertex is block else None
					).Compute(graph)
					placement = layout.GetPlacement(block)
					separator = placement.BoundingBox.MinY + placement.Header

					self.assertAlmostEqual(size + 2 * 4, placement.Header)
					for name, offset in (("a", 5), ("b", 15), ("s", 10)):
						self.assertAlmostEqual(separator + offset, placement.Ports[name].Position.Y)

					self.assertEqual([], endsOffBorders(layout))
					self.assertEqual([], boxOverlaps(layout))

	def test_Header_Directions(self) -> None:
		"""The header row is at the box' top on the screen, the ports of the west and east side below it."""
		graph = Graph()
		block = Vertex(vertexID="add", graph=graph)
		pins =  {
			"a": Port(PortSide.West, label="a"),
			"b": Port(PortSide.West, label="b"),
			"s": Port(PortSide.East, label="s")
		}
		for number in range(3):
			Vertex(vertexID=f"in{number}", graph=graph).EdgeToVertex(block)
			block.EdgeToVertex(Vertex(vertexID=f"out{number}", graph=graph))

		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction,
					ports=lambda vertex: pins if vertex is block else None,
					defaultBoxStyle=BoxStyle(header=True)
				).Compute(graph)
				placement = layout.GetPlacement(block)
				separator = placement.BoundingBox.MinY + placement.Header

				for port in placement.Ports.values():
					self.assertTrue(port.Position.Y > separator)
					self.assertTrue(port.LabelBoundingBox.MinY >= separator + 4 - 1e-6)

				for route in layout.Routes:
					if route.SourceSide in (PortSide.West, PortSide.East) and route.Edge.Source is block:
						self.assertTrue(route.Start.Y > separator)

					if route.DestinationSide in (PortSide.West, PortSide.East) and route.Edge.Destination is block:
						self.assertTrue(route.End.Y > separator)

				self.assertEqual([], endsOffBorders(layout))
				self.assertEqual([], boxOverlaps(layout))

	def test_Header_Size(self) -> None:
		"""A size grows the box below the header row."""
		layout =    self._Block({"a": Port(PortSide.West, label="a")}, size=lambda vertex: Size2D(60, 80))
		placement = layout.Placements[0]

		self.assertAlmostEqual(60, placement.BoundingBox.Width)
		self.assertAlmostEqual(80, placement.BoundingBox.Height)
		self.assertAlmostEqual(18, placement.Header)

	def test_Header_Center(self) -> None:
		"""A centered label has no header row."""
		graph = Graph()
		Vertex(vertexID="block", graph=graph)

		layout = LayeredLayout(defaultBoxStyle=BoxStyle()).Compute(graph)

		self.assertIsNone(layout.Placements[0].Header)

	def test_Header_Function(self) -> None:
		"""The box style function gives each vertex its style; ``None`` falls back to the default box style."""
		graph = Graph()
		x =     Vertex(vertexID="x", graph=graph)
		block = Vertex(vertexID="add", graph=graph)
		y =     Vertex(vertexID="y", graph=graph)
		x.EdgeToVertex(block)
		block.EdgeToVertex(y)
		pins =   {"a": Port(PortSide.West, label="a"), "s": Port(PortSide.East, label="s")}
		styles = {block: BoxStyle(header=True), y: BoxStyle()}

		layout = LayeredLayout(
			ports=lambda vertex: pins if vertex is block else None,
			boxStyle=lambda vertex: styles.get(vertex, None)
		).Compute(graph)

		self.assertAlmostEqual(18, layout.GetPlacement(block).Header)
		self.assertIsNone(layout.GetPlacement(x).Header)
		self.assertIsNone(layout.GetPlacement(y).Header)

		layout = LayeredLayout(
			ports=lambda vertex: pins if vertex is block else None,
			defaultBoxStyle=BoxStyle(header=True),
			boxStyle=lambda vertex: styles.get(vertex, None)
		).Compute(graph)

		self.assertAlmostEqual(18, layout.GetPlacement(block).Header)
		self.assertAlmostEqual(18, layout.GetPlacement(x).Header)
		self.assertIsNone(layout.GetPlacement(y).Header)
		self.assertEqual([], boxOverlaps(layout))

	def test_Header_Mixed(self) -> None:
		"""Blocks with header rows beside terminals with centered labels: each box sized by its own style."""
		graph = Graph()
		x =     Vertex(vertexID="x", graph=graph)
		add =   Vertex(vertexID="add", graph=graph)
		reg =   Vertex(vertexID="reg", graph=graph)
		y =     Vertex(vertexID="y", graph=graph)
		x.EdgeToVertex(add)
		add.EdgeToVertex(reg)
		reg.EdgeToVertex(y)
		pins =   {"in": Port(PortSide.West, label="d"), "out": Port(PortSide.East, label="q")}
		blocks = (add, reg)

		layout = LayeredLayout(
			direction=LayoutDirection.LeftToRight,
			ports=lambda vertex: pins if vertex in blocks else None,
			edgePort=lambda vertex, edge: ("in" if edge.Destination is vertex else "out") if vertex in blocks else None,
			boxStyle=lambda vertex: BoxStyle(header=True) if vertex in blocks else None
		).Compute(graph)

		for vertex in (x, y):
			placement = layout.GetPlacement(vertex)
			self.assertIsNone(placement.Header)
			self.assertAlmostEqual(10 + 2 * 4, placement.BoundingBox.Height)

		for vertex in blocks:
			placement = layout.GetPlacement(vertex)
			separator = placement.BoundingBox.MinY + placement.Header

			self.assertAlmostEqual(18, placement.Header)
			for port in placement.Ports.values():
				self.assertTrue(port.Position.Y > separator)

		self.assertEqual([], endsOffBorders(layout))
		self.assertEqual([], boxOverlaps(layout))

	def test_Header_FunctionResult(self) -> None:
		"""A box style function returning neither None nor a BoxStyle raises TypeError."""
		graph = Graph()
		Vertex(vertexID="block", graph=graph)

		with self.assertRaises(TypeError) as context:
			LayeredLayout(boxStyle=lambda vertex: True).Compute(graph)

		self.assertEqual("Box style function returned neither None nor a 'BoxStyle'.", str(context.exception))
		self.assertEqual(["Got type 'bool' for vertex <vertex: vertexID='block'>."], context.exception.__notes__)


class EdgeLabels(Testcase):
	def test_Default(self) -> None:
		layout = LayeredLayout().Compute(stateMachine())

		for route in layout.Routes:
			self.assertEqual([], route.Labels)

	def test_Label(self) -> None:
		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		edge =  a.EdgeToVertex(b, edgeValue="go")

		settings = LayeredLayout(edgeLabel=eventLabel)
		layout =   settings.Compute(graph)
		route =    layout.GetRoute(edge)
		label =    route.Labels[0]
		box =      label.BoundingBox

		self.assertEqual(1, len(route.Labels))
		self.assertIs(route, label.Parent)
		self.assertEqual("go", label.Label)
		self.assertEqual(0, layout.GetPlacement(a).Rank)
		self.assertEqual(2, layout.GetPlacement(b).Rank)
		self.assertEqual(2, len(route.Points))
		self.assertAlmostEqual(route.Start.X + settings.EdgeLabelSpacing, box.MinX)
		self.assertAlmostEqual(2 * layout.Font.CharacterWidth * layout.Font.Size, box.Width)
		self.assertAlmostEqual(layout.Font.Size, box.Height)
		self.assertLess(route.Start.Y, box.MinY)
		self.assertLess(box.MaxY, route.End.Y)
		self.assertEqual(layout.BoundingBox, layout.BoundingBox.Union(box))

	def test_Spacing(self) -> None:
		graph = Graph()
		edge =  Vertex(vertexID="A", graph=graph).EdgeToVertex(Vertex(vertexID="B", graph=graph), edgeValue="go")

		for spacing in (0, 4, 12.5):
			with self.subTest(spacing=spacing):
				layout = LayeredLayout(edgeLabelSpacing=spacing, edgeLabel=eventLabel).Compute(graph)
				route =  layout.GetRoute(edge)

				self.assertAlmostEqual(route.Start.X + spacing, route.Labels[0].BoundingBox.MinX)
				self.assertEqual([], labelOverlaps(layout))

	def test_Label_MultiLine(self) -> None:
		graph = Graph()
		edge =  Vertex(vertexID="A", graph=graph).EdgeToVertex(Vertex(vertexID="B", graph=graph), edgeValue="go\nnow")

		layout = LayeredLayout(edgeLabel=eventLabel).Compute(graph)
		box =    layout.GetRoute(edge).Labels[0].BoundingBox

		self.assertAlmostEqual(3 * layout.Font.CharacterWidth * layout.Font.Size, box.Width)
		self.assertAlmostEqual(layout.Font.Size * 2.2, box.Height)

	def test_Label_Empty(self) -> None:
		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		edge =  a.EdgeToVertex(b)

		for text in (None, ""):
			with self.subTest(text=text):
				layout = LayeredLayout(edgeLabel=lambda edge: text).Compute(graph)

				self.assertEqual([], layout.GetRoute(edge).Labels)
				self.assertEqual(1, layout.GetPlacement(b).Rank)

	def test_Label_NoString(self) -> None:
		graph = Graph()
		Vertex(vertexID="A", graph=graph).EdgeToVertex(Vertex(vertexID="B", graph=graph))

		with self.assertRaises(TypeError) as context:
			LayeredLayout(edgeLabel=lambda edge: 1).Compute(graph)
		self.assertEqual("Edge label function returned neither None nor a 'str'.", str(context.exception))

	def test_LongEdge(self) -> None:
		graph =    Graph()
		vertices = [Vertex(vertexID=number, graph=graph) for number in range(5)]
		for source, destination in zip(vertices, vertices[1:]):
			source.EdgeToVertex(destination)

		edge = vertices[0].EdgeToVertex(vertices[-1], edgeValue="skip")

		layout = LayeredLayout(edgeLabel=lambda edge: edge.Value).Compute(graph)
		box =    layout.GetRoute(edge).Labels[0].BoundingBox

		self.assertEqual(4, layout.GetPlacement(vertices[-1]).Rank)
		self.assertTrue(layout.GetPlacement(vertices[1]).BoundingBox.MaxY < box.MinY)
		self.assertTrue(box.MaxY < layout.GetPlacement(vertices[3]).BoundingBox.MinY)
		self.assertEqual([], labelOverlaps(layout))

	def test_Ranking(self) -> None:
		for ranking in Ranking:
			with self.subTest(ranking=ranking.name):
				graph = Graph()
				a =     Vertex(vertexID="A", graph=graph)
				b =     Vertex(vertexID="B", graph=graph)
				c =     Vertex(vertexID="C", graph=graph)
				a.EdgeToVertex(b, edgeValue="x")
				b.EdgeToVertex(c)

				layout = LayeredLayout(ranking=ranking, edgeLabel=lambda edge: edge.Value).Compute(graph)

				self.assertEqual([0, 2, 3], [layout.GetPlacement(vertex).Rank for vertex in (a, b, c)])

	def test_Ranking_Unlabelled(self) -> None:
		"""An edge without label spans one rank, also beside labelled edges; the ranks keep the rank spacing."""
		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		c =     Vertex(vertexID="C", graph=graph)
		d =     Vertex(vertexID="D", graph=graph)
		edge =  a.EdgeToVertex(b, edgeValue="x")
		c.EdgeToVertex(d)

		for routing in EdgeRouting:
			with self.subTest(routing=routing.name):
				layout = LayeredLayout(edgeRouting=routing, edgeLabel=lambda edge: edge.Value).Compute(graph)

				self.assertEqual([0, 2, 0, 1], [layout.GetPlacement(vertex).Rank for vertex in (a, b, c, d)])
				self.assertEqual(3, layout.RankCount)

		settings = LayeredLayout(edgeRouting=EdgeRouting.Polyline, rankSpacing=30, edgeLabel=lambda edge: edge.Value)
		layout =   settings.Compute(graph)
		top =      layout.GetPlacement(a).BoundingBox
		label =    layout.GetRoute(edge).Labels[0].BoundingBox
		upper =    layout.GetPlacement(c).BoundingBox
		lower =    layout.GetPlacement(d).BoundingBox

		self.assertAlmostEqual(upper.Height + 30, lower.MinY - upper.MinY)
		self.assertAlmostEqual(30 + label.Height + 30, layout.GetPlacement(b).BoundingBox.MinY - top.MaxY)

	def test_Reversed(self) -> None:
		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		a.EdgeToVertex(b, edgeValue="there")
		back =  b.EdgeToVertex(a, edgeValue="back")

		layout = LayeredLayout(edgeLabel=eventLabel).Compute(graph)
		route =  layout.GetRoute(back)

		self.assertTrue(route.IsReversed)
		self.assertEqual("back", route.Labels[0].Label)
		self.assertEqual([], labelOverlaps(layout))

	def test_SelfLoop(self) -> None:
		graph =  Graph()
		vertex = Vertex(vertexID="A", graph=graph)
		inner =  vertex.EdgeToVertex(vertex, edgeValue="tick")
		middle = vertex.EdgeToVertex(vertex)
		outer =  vertex.EdgeToVertex(vertex, edgeValue="two\nlines")

		settings =    LayeredLayout(edgeLabel=lambda edge: edge.Value)
		layout =      settings.Compute(graph)
		box =         layout.GetPlacement(vertex).BoundingBox
		innerRoute =  layout.GetRoute(inner)
		middleRoute = layout.GetRoute(middle)
		outerRoute =  layout.GetRoute(outer)

		innerBox = innerRoute.Labels[0].BoundingBox
		outerBox = outerRoute.Labels[0].BoundingBox

		self.assertEqual([], middleRoute.Labels)
		self.assertAlmostEqual(innerRoute.BoundingBox.MaxX + settings.EdgeLabelSpacing, innerBox.MinX)
		self.assertAlmostEqual(outerRoute.BoundingBox.MaxX + settings.EdgeLabelSpacing, outerBox.MinX)
		self.assertLess(innerBox.MaxX, middleRoute.BoundingBox.MaxX)
		self.assertLess(middleRoute.BoundingBox.MinY, innerBox.MinY)
		self.assertLess(innerBox.MaxY, middleRoute.BoundingBox.MaxY)
		self.assertLessEqual(box.MinY, outerBox.MinY)
		self.assertLessEqual(outerBox.MaxY, box.MaxY)
		self.assertEqual([], labelOverlaps(layout))

	def test_MergeEdges(self) -> None:
		graph =    Graph()
		a =        Vertex(vertexID="A", graph=graph)
		b =        Vertex(vertexID="B", graph=graph)
		first =    a.EdgeToVertex(b)
		second =   a.EdgeToVertex(b)
		labelled = a.EdgeToVertex(b, edgeValue="x")

		layout = LayeredLayout(mergeEdges=True, edgeLabel=lambda edge: edge.Value).Compute(graph)
		points = {
			edge: [(point.X, point.Y) for point in layout.GetRoute(edge).Points] for edge in (first, second, labelled)
		}

		self.assertEqual(points[first], points[second])
		self.assertNotEqual(points[first], points[labelled])
		self.assertEqual("x", layout.GetRoute(labelled).Labels[0].Label)
		self.assertEqual([], labelOverlaps(layout))

	def test_StateMachine(self) -> None:
		for routing in EdgeRouting:
			for direction in LayoutDirection:
				with self.subTest(routing=routing.name, direction=direction.name):
					settings = LayeredLayout(direction=direction, edgeRouting=routing, edgeLabel=eventLabel)
					layout =   settings.Compute(stateMachine())

					self.assertEqual(
						14, sum(1 for route in layout.Routes for label in route.Labels if label.Label == str(route.Edge.Value))
					)
					self.assertEqual([], labelOverlaps(layout))

	def test_NoOverlap(self) -> None:
		graph = randomGraph(40, 40, 6)
		for vertex in list(graph.IterateVertices())[::5]:
			vertex.EdgeToVertex(vertex)

		def label(edge: GraphEdge) -> str:
			number = int(edge.Source.ID[1:]) + int(edge.Destination.ID[1:])
			return "\n".join(["x" * (1 + number % 7)] * (1 + number % 3)) if number % 4 != 0 else None

		for routing in EdgeRouting:
			for placement in NodePlacement:
				for mergeEdges in (False, True):
					with self.subTest(routing=routing.name, placement=placement.name, mergeEdges=mergeEdges):
						layout = LayeredLayout(
							nodePlacement=placement, edgeRouting=routing, mergeEdges=mergeEdges, edgeLabel=label
						).Compute(graph)

						self.assertEqual([], labelOverlaps(layout))

	def test_Deterministic(self) -> None:
		first =  LayeredLayout(edgeLabel=eventLabel).Compute(stateMachine())
		second = LayeredLayout(edgeLabel=eventLabel).Compute(stateMachine())

		self.assertEqual(
			[(label.Label, label.BoundingBox) for route in first.Routes for label in route.Labels],
			[(label.Label, label.BoundingBox) for route in second.Routes for label in route.Labels]
		)


class FeedbackEdges(Testcase):
	_SIDES = {
		LayoutDirection.TopToBottom: PortSide.East,
		LayoutDirection.BottomToTop: PortSide.East,
		LayoutDirection.LeftToRight: PortSide.South,
		LayoutDirection.RightToLeft: PortSide.South
	}  #: The side of the feedback edges, by layout direction.

	def test_Ring(self) -> None:
		"""The edge back leaves, runs and enters on one side with two bends, the edges forwards run straight."""
		graph =    ring(5)
		vertices = list(graph.IterateVertices())
		for direction, side in self._SIDES.items():
			for routing in EdgeRouting:
				with self.subTest(direction=direction.name, routing=routing.name):
					layout = LayeredLayout(direction=direction, edgeRouting=routing, feedbackEdges=True).Compute(graph)
					route =  layout.GetRoute(vertices[-1].OutboundEdges[0])
					column = route.BoundingBox.MaxY if direction.IsHorizontal else route.BoundingBox.MaxX
					boxes =  [placement.BoundingBox for placement in layout.Placements]

					self.assertTrue(route.IsReversed)
					self.assertIs(side, route.SourceSide)
					self.assertIs(side, route.DestinationSide)
					self.assertTrue(all((box.MaxY if direction.IsHorizontal else box.MaxX) < column for box in boxes))
					self.assertEqual(2, bends(layout))
					self.assertEqual(layout.BoundingBox, layout.BoundingBox.Union(route.BoundingBox))

	def test_NeighbourRanks(self) -> None:
		graph = twoCycle()

		layout = LayeredLayout(feedbackEdges=True).Compute(graph)
		routes = {route.IsReversed: route for route in layout.Routes}

		self.assertEqual(2, len(routes[False].Points))
		self.assertEqual(4, len(routes[True].Points))
		self.assertIs(PortSide.East, routes[True].SourceSide)
		self.assertIs(PortSide.East, routes[True].DestinationSide)

	def test_Nested(self) -> None:
		"""The shorter edge runs nearer to the ranks, so nested edges don't cross; both end at the first vertex."""
		graph =    chain(6)
		vertices = list(graph.IterateVertices())
		outer =    vertices[5].EdgeToVertex(vertices[0])
		inner =    vertices[3].EdgeToVertex(vertices[0])

		graph.EntryPoints = [vertices[0]]

		layout = LayeredLayout(feedbackEdges=True).Compute(graph)

		self.assertLess(layout.GetRoute(inner).BoundingBox.MaxX, layout.GetRoute(outer).BoundingBox.MaxX)
		self.assertLess(layout.GetRoute(outer).End.Y, layout.GetRoute(inner).End.Y)
		self.assertEqual(0, crossings(layout))
		self.assertEqual([], endsOffBorders(layout))

	def test_InnerBox(self) -> None:
		"""A long edge passes between the box and the feedback edges' side: the edge leaves towards the next rank."""
		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		c =     Vertex(vertexID="C", graph=graph)
		d =     Vertex(vertexID="D", graph=graph)
		a.EdgeToVertex(b)
		a.EdgeToVertex(c)
		b.EdgeToVertex(d)
		c.EdgeToVertex(d)
		first =  b.EdgeToVertex(a)
		second = c.EdgeToVertex(a)

		layout = LayeredLayout(feedbackEdges=True).Compute(graph)

		self.assertIs(PortSide.North, layout.GetRoute(first).SourceSide)
		self.assertIs(PortSide.South, layout.GetRoute(first).DestinationSide)
		self.assertIs(PortSide.East, layout.GetRoute(second).SourceSide)
		self.assertIs(PortSide.East, layout.GetRoute(second).DestinationSide)
		self.assertEqual([], routesThroughBoxes(layout))

	def test_RequestedPort(self) -> None:
		graph =    ring(4)
		vertices = list(graph.IterateVertices())
		edge =     vertices[-1].OutboundEdges[0]

		layout = LayeredLayout(
			feedbackEdges=True, port=lambda vertex, _: Port(PortSide.West) if vertex is edge.Source else None
		).Compute(graph)
		route =  layout.GetRoute(edge)

		self.assertIs(PortSide.West, route.SourceSide)
		self.assertIs(PortSide.East, route.DestinationSide)
		self.assertEqual([], routesThroughBoxes(layout))

	def test_SelfLoop(self) -> None:
		"""A box with a self-loop has the loop and its label on the feedback edges' side."""
		graph =    ring(4)
		vertices = list(graph.IterateVertices())
		vertices[-1].EdgeToVertex(vertices[-1])

		layout = LayeredLayout(feedbackEdges=True, edgeLabel=lambda edge: "event").Compute(graph)
		route =  layout.GetRoute(vertices[-1].OutboundEdges[0])

		self.assertIs(PortSide.North, route.SourceSide)
		self.assertIs(PortSide.East, route.DestinationSide)
		self.assertEqual([], labelOverlaps(layout))

	def test_Acyclic(self) -> None:
		graph = randomGraph(30, 20, 0)

		self.assertEqual(
			layoutGeometry(LayeredLayout().Compute(graph)), layoutGeometry(LayeredLayout(feedbackEdges=True).Compute(graph))
		)

	def test_FindFeedbackEdges(self) -> None:
		"""Edge ``2 -> 0`` closes the cycle ``0 -> 1 -> 2``; the reversed edge ``3 -> 1`` closes none."""
		pairs = [(0, 1), (1, 2), (2, 0), (3, 1)]

		self.assertEqual({2}, LayeredLayout._FindFeedbackEdges(4, pairs, [False, False, True, True]))
		self.assertEqual(set(), LayeredLayout._FindFeedbackEdges(4, pairs, [False, False, False, False]))

	def test_MergeEdges(self) -> None:
		"""Two edges back into one port form a bus, which enters the box from the next rank."""
		graph =    chain(5)
		vertices = list(graph.IterateVertices())
		edges =    [vertices[number].EdgeToVertex(vertices[0]) for number in (2, 4)]

		graph.EntryPoints = [vertices[0]]

		layout =        LayeredLayout(feedbackEdges=True, mergeEdges=True).Compute(graph)
		first, second = [layout.GetRoute(edge) for edge in edges]

		self.assertEqual((first.End.X, first.End.Y), (second.End.X, second.End.Y))
		self.assertIs(PortSide.South, first.DestinationSide)
		self.assertIs(PortSide.East, first.SourceSide)
		self.assertEqual([], junctionsOffRoutes(layout))

	def test_NoOverlap(self) -> None:
		graph = randomGraph(25, 12, 12)
		for vertex in list(graph.IterateVertices())[::5]:
			vertex.EdgeToVertex(vertex)

		for routing in EdgeRouting:
			for placement in NodePlacement:
				for position in EdgeLabelPosition:
					for mergeEdges in (False, True):
						with self.subTest(
							routing=routing.name, placement=placement.name, position=position.name, mergeEdges=mergeEdges
						):
							layout = LayeredLayout(
								nodePlacement=placement,
								edgeRouting=routing,
								edgeLabelPosition=position,
								feedbackEdges=True,
								mergeEdges=mergeEdges,
								edgeLabel=lambda edge: f"{edge.Source.ID}\n{edge.Destination.ID}" if edge.Source.ID < "v2" else None
							).Compute(graph)

							self.assertEqual([], boxOverlaps(layout))
							self.assertEqual([], labelOverlaps(layout))
							self.assertEqual([], routesThroughBoxes(layout))
							self.assertEqual([], endsOffBorders(layout))
							if routing is EdgeRouting.Orthogonal:
								self.assertEqual([], routeOverlaps(layout, mergeEdges))

	def test_Groups(self) -> None:
		graph = randomGraph(25, 10, 8)
		group = randomGroups(graph)
		for groupLayout in GroupLayout:
			for placement in NodePlacement:
				with self.subTest(groupLayout=groupLayout.name, placement=placement.name):
					layout = LayeredLayout(
						nodePlacement=placement, feedbackEdges=True, groupLayout=groupLayout, group=group
					).Compute(graph)

					self.assertEqual([], frameErrors(layout, group))
					self.assertEqual([], boxOverlaps(layout))
					self.assertEqual([], endsOffBorders(layout))


class LabelPositions(Testcase):
	def _Distance(self, layout: GraphLayout) -> float:
		"""
		Return the sum of the distances between the labels and the starts of their routes.

		:param layout: The layout.
		:returns:      The sum of the distances along x and y.
		"""
		distance = 0.0
		for route in layout.Routes:
			start = route.Start
			for label in route.Labels:
				box = label.BoundingBox
				distance += max(box.MinX - start.X, 0.0, start.X - box.MaxX) + max(box.MinY - start.Y, 0.0, start.Y - box.MaxY)

		return distance

	def test_Source(self) -> None:
		"""The label of a long edge is below its source, beside the edge's first piece."""
		graph =    chain(6)
		vertices = list(graph.IterateVertices())
		edge =     vertices[0].EdgeToVertex(vertices[-1], edgeValue="skip")

		layout = LayeredLayout(edgeLabelPosition=EdgeLabelPosition.Source, edgeLabel=lambda edge: edge.Value).Compute(graph)
		route =  layout.GetRoute(edge)
		label =  route.Labels[0]

		self.assertEqual([0, 1, 2, 3, 4, 5], [layout.GetPlacement(vertex).Rank for vertex in vertices])
		self.assertAlmostEqual(layout.GetPlacement(vertices[0]).BoundingBox.MaxY + 4, label.BoundingBox.MinY)
		self.assertAlmostEqual(route.Start.X + 4, label.BoundingBox.MinX)
		self.assertEqual([], labelOverlaps(layout))

	def test_Source_Reversed(self) -> None:
		"""The label of a reversed edge is above its source, beside the edge's first piece."""
		graph =    chain(6)
		vertices = list(graph.IterateVertices())
		edge =     vertices[-1].EdgeToVertex(vertices[0], edgeValue="back")

		layout = LayeredLayout(edgeLabelPosition=EdgeLabelPosition.Source, edgeLabel=lambda edge: edge.Value).Compute(graph)
		route =  layout.GetRoute(edge)

		self.assertTrue(route.IsReversed)
		self.assertAlmostEqual(layout.GetPlacement(vertices[5]).BoundingBox.MinY - 4, route.Labels[0].BoundingBox.MaxY)
		self.assertAlmostEqual(route.Start.X + 4, route.Labels[0].BoundingBox.MinX)
		self.assertEqual([], labelOverlaps(layout))

	def test_Source_ShortEdge(self) -> None:
		"""An edge between neighbouring ranks needs no rank for its label: the lines bend behind the longest label."""
		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		c =     Vertex(vertexID="C", graph=graph)
		left =  a.EdgeToVertex(b, edgeValue="left")
		right = a.EdgeToVertex(c, edgeValue="two\nlines")

		layout = LayeredLayout(edgeLabelPosition=EdgeLabelPosition.Source, edgeLabel=eventLabel).Compute(graph)
		labels = [layout.GetRoute(edge).Labels[0].BoundingBox for edge in (left, right)]
		starts = [layout.GetRoute(edge).Start for edge in (left, right)]

		self.assertAlmostEqual(starts[0].X - 4, labels[0].MaxX)
		self.assertAlmostEqual(starts[1].X + 4, labels[1].MinX)
		for start, label in zip(starts, labels):
			self.assertAlmostEqual(start.Y + 4, label.MinY)

		for edge in (left, right):
			bend = layout.GetRoute(edge).Points[1]

			self.assertGreaterEqual(bend.Y, max(label.MaxY for label in labels))

	def test_Source_Sides(self) -> None:
		"""Both lines of each side have their label outside, a single line has it above or right of the line."""
		for direction in LayoutDirection:
			for routing in EdgeRouting:
				with self.subTest(direction=direction.name, routing=routing.name):
					graph = Graph()
					a =     Vertex(vertexID="A", graph=graph)
					b =     Vertex(vertexID="B", graph=graph)
					c =     Vertex(vertexID="C", graph=graph)
					there = a.EdgeToVertex(b, edgeValue="there")
					back =  b.EdgeToVertex(a, edgeValue="back")
					go =    b.EdgeToVertex(c, edgeValue="go")

					layout = LayeredLayout(
						direction=direction, edgeRouting=routing, edgeLabelPosition=EdgeLabelPosition.Source, edgeLabel=eventLabel
					).Compute(graph)
					sides =  []
					for edge in (there, back, go):
						route = layout.GetRoute(edge)
						box =   route.Labels[0].BoundingBox
						if direction.IsHorizontal:
							before = route.Start.Y - box.MaxY
							after =  box.MinY - route.Start.Y
						else:
							before = route.Start.X - box.MaxX
							after =  box.MinX - route.Start.X

						sides.append(-1 if before > 0 else 1)

						self.assertAlmostEqual(4, max(before, after))

					self.assertEqual(0, sides[0] + sides[1])
					self.assertEqual(-1 if direction.IsHorizontal else 1, sides[2])
					self.assertEqual([], labelOverlaps(layout))

	def test_Source_Boxes(self) -> None:
		"""The boxes are as large as without labels."""
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				graph =     stateMachine()
				unlabeled = LayeredLayout(direction=direction).Compute(graph)
				labeled =   LayeredLayout(
					direction=direction, edgeLabelPosition=EdgeLabelPosition.Source, edgeLabel=eventLabel
				).Compute(graph)

				for placement in unlabeled.Placements:
					box = labeled.GetPlacement(placement.Vertex).BoundingBox

					self.assertAlmostEqual(placement.BoundingBox.Width, box.Width)
					self.assertAlmostEqual(placement.BoundingBox.Height, box.Height)

	def test_Source_InnerLines(self) -> None:
		"""Labels of lines between two others are in the rank after the source; the destinations stay in one rank."""
		graph =  Graph()
		source = Vertex(vertexID="S", graph=graph)
		edges =  [source.EdgeToVertex(Vertex(vertexID=name, graph=graph), edgeValue=f"to {name}") for name in "ABCD"]

		layout = LayeredLayout(edgeLabelPosition=EdgeLabelPosition.Source, edgeLabel=eventLabel).Compute(graph)
		bottom = layout.GetPlacement(source).BoundingBox.MaxY
		tops =   sorted(layout.GetRoute(edge).Labels[0].BoundingBox.MinY for edge in edges)

		self.assertEqual({2}, {layout.GetPlacement(edge.Destination).Rank for edge in edges})
		self.assertAlmostEqual(bottom + 4, tops[0])
		self.assertAlmostEqual(bottom + 4, tops[1])
		self.assertGreater(tops[2], tops[1] + 10)
		self.assertAlmostEqual(tops[2], tops[3])
		self.assertEqual([], labelOverlaps(layout))

	def test_Source_PortSpacing(self) -> None:
		"""With room between the lines, the inner labels are at the start of their lines, too, and no edge needs a rank."""
		graph =  Graph()
		source = Vertex(vertexID="S", graph=graph)
		edges =  [source.EdgeToVertex(Vertex(vertexID=name, graph=graph), edgeValue=f"to {name}") for name in "ABCD"]

		for direction in (LayoutDirection.LeftToRight, LayoutDirection.RightToLeft):
			for portSpacing, rank in ((10, 2), (13, 2), (14, 1), (20, 1)):
				with self.subTest(direction=direction.name, portSpacing=portSpacing):
					layout = LayeredLayout(
						direction=direction,
						edgeLabelPosition=EdgeLabelPosition.Source,
						portSpacing=portSpacing,
						edgeLabel=eventLabel
					).Compute(graph)
					box =    layout.GetPlacement(source).BoundingBox

					self.assertEqual({rank}, {layout.GetPlacement(edge.Destination).Rank for edge in edges})
					self.assertAlmostEqual(5 * portSpacing, box.Height)
					self.assertEqual([], labelOverlaps(layout))
					if rank == 1:
						for edge in edges:
							label = layout.GetRoute(edge).Labels[0].BoundingBox

							self.assertAlmostEqual(4, label.MinX - box.MaxX if box.MaxX < label.MinX else box.MinX - label.MaxX)

	def test_Source_PortSpacing_Arrowhead(self) -> None:
		"""A label beside an arrowhead needs half the arrow's length more."""
		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		edges = [b.EdgeToVertex(a), a.EdgeToVertex(b, edgeValue="go"), b.EdgeToVertex(a)]
		graph.EntryPoints = (a, )

		for portSpacing, rank in ((14, 2), (17, 2), (18, 1)):
			with self.subTest(portSpacing=portSpacing):
				layout = LayeredLayout(
					direction=LayoutDirection.LeftToRight,
					edgeLabelPosition=EdgeLabelPosition.Source,
					portSpacing=portSpacing,
					edgeLabel=eventLabel,
					port=lambda vertex, edge: Port(PortSide.East, order=edges.index(edge)) if vertex is a else None
				).Compute(graph)

				self.assertEqual(rank, layout.GetPlacement(b).Rank)
				self.assertEqual(1, len(layout.GetRoute(edges[1]).Labels))
				self.assertEqual([], labelOverlaps(layout))

	def test_Source_MixedDistances(self) -> None:
		"""Each label uses the gap, which is wide enough: before its line, or after it."""
		graph =  Graph()
		source = Vertex(vertexID="S", graph=graph)
		edges =  [source.EdgeToVertex(Vertex(vertexID=name, graph=graph), edgeValue=f"to {name}") for name in "ABCD"]

		for offsets, sides in (
			((10, 30, 50, 70), (-1, -1, -1, 1)),
			((10, 16, 40, 70), (-1, 1, 1, 1)),
			((10, 30, 36, 42), None),
			((10, 16, 36, 42), None)
		):
			with self.subTest(offsets=offsets):
				layout = LayeredLayout(
					direction=LayoutDirection.LeftToRight,
					edgeLabelPosition=EdgeLabelPosition.Source,
					edgeLabel=eventLabel,
					port=lambda vertex, edge: Port(PortSide.East, offset=offsets[edges.index(edge)]) if vertex is source else None
				).Compute(graph)
				routes = [layout.GetRoute(edge) for edge in edges]
				places = tuple(-1 if route.Labels[0].BoundingBox.MaxY < route.Start.Y else 1 for route in routes)
				rank =   layout.GetPlacement(edges[0].Destination).Rank

				self.assertEqual([], labelOverlaps(layout))
				if sides is None:
					self.assertEqual(2, rank)
				else:
					self.assertEqual(1, rank)
					self.assertEqual(sides, places)

	def test_Source_SharedPort(self) -> None:
		"""Two lines share the first piece at a named port, so their labels are behind it."""
		graph =  Graph()
		source = Vertex(vertexID="S", graph=graph)
		edges =  [source.EdgeToVertex(Vertex(vertexID=name, graph=graph), edgeValue=f"to {name}") for name in "AB"]

		layout = LayeredLayout(
			edgeLabelPosition=EdgeLabelPosition.Source,
			edgeLabel=eventLabel,
			ports=lambda vertex: {"q": Port(PortSide.South)} if vertex is source else None,
			edgePort=lambda vertex, edge: "q" if vertex is source else None
		).Compute(graph)

		self.assertEqual({2}, {layout.GetPlacement(edge.Destination).Rank for edge in edges})
		self.assertEqual([], labelOverlaps(layout))

	def test_Source_AroundBox(self) -> None:
		"""A line leading around the box from the side of the labelled line leaves no place for the label."""
		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		c =     Vertex(vertexID="C", graph=graph)
		a.EdgeToVertex(b)
		edge = b.EdgeToVertex(c, edgeValue="go")

		for side, rank in ((PortSide.North, 2), (PortSide.South, 3)):
			with self.subTest(side=side.name):
				layout = LayeredLayout(
					edgeLabelPosition=EdgeLabelPosition.Source,
					edgeLabel=eventLabel,
					port=lambda vertex, edge: Port(side) if vertex is b and edge.Source is a else None
				).Compute(graph)

				self.assertEqual(rank, layout.GetPlacement(c).Rank)
				self.assertEqual(1, len(layout.GetRoute(edge).Labels))
				self.assertEqual([], labelOverlaps(layout))

	def test_Source_LaneBesideBox(self) -> None:
		"""A label wider than the box doesn't cover the line of an east port leading down beside the box."""
		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		c =     Vertex(vertexID="C", graph=graph)
		down =  a.EdgeToVertex(b, edgeValue="a wide label")
		lane =  a.EdgeToVertex(c)

		layout = LayeredLayout(
			edgeLabelPosition=EdgeLabelPosition.Source,
			edgeLabel=eventLabel,
			port=lambda vertex, edge: Port(PortSide.East) if vertex is a and edge is lane else None
		).Compute(graph)

		self.assertLess(layout.GetRoute(down).Labels[0].BoundingBox.MaxX, layout.GetRoute(down).Start.X)
		self.assertEqual([], labelOverlaps(layout))

	def test_Source_SelfLoop(self) -> None:
		graph =  Graph()
		vertex = Vertex(vertexID="A", graph=graph)
		edge =   vertex.EdgeToVertex(vertex, edgeValue="tick")

		center, source = [
			LayeredLayout(edgeLabelPosition=position, edgeLabel=eventLabel).Compute(graph) for position in EdgeLabelPosition
		]

		self.assertEqual(center.GetRoute(edge).Labels[0].BoundingBox, source.GetRoute(edge).Labels[0].BoundingBox)

	def test_Source_StateMachine(self) -> None:
		"""In every direction and routing, the labels are nearer to their edges' sources and overlap nothing."""
		for direction in LayoutDirection:
			for routing in EdgeRouting:
				with self.subTest(direction=direction.name, routing=routing.name):
					center, source = [
						LayeredLayout(
							direction=direction, edgeRouting=routing, edgeLabelPosition=position, edgeLabel=eventLabel
						).Compute(stateMachine())
						for position in EdgeLabelPosition
					]

					self.assertLess(self._Distance(source), self._Distance(center))
					self.assertEqual([], labelOverlaps(source))
					self.assertEqual([], routesThroughBoxes(source))

	def test_Source_NoOverlap(self) -> None:
		graph = randomGraph(40, 40, 6)
		for routing in EdgeRouting:
			for placement in NodePlacement:
				for mergeEdges in (False, True):
					with self.subTest(routing=routing.name, placement=placement.name, mergeEdges=mergeEdges):
						layout = LayeredLayout(
							nodePlacement=placement,
							edgeRouting=routing,
							edgeLabelPosition=EdgeLabelPosition.Source,
							mergeEdges=mergeEdges,
							edgeLabel=lambda edge: f"{edge.Source.ID}\n{edge.Destination.ID}"
						).Compute(graph)

						self.assertEqual([], labelOverlaps(layout))

	def test_Source_Directions(self) -> None:
		"""Random graphs with labels of several sizes and self-loops: no label is missing or overlaps anything."""
		texts = ("a", "guard > 0 / action", "two\nlines", None)
		for seed in range(5):
			graph =    randomGraph(12, 6, 3, seed=seed)
			vertices = list(graph.IterateVertices())
			vertices[seed].EdgeToVertex(vertices[seed])
			labels =   {edge: texts[(number + seed) % 4] for number, edge in enumerate(graph.IterateEdges())}
			for direction in LayoutDirection:
				for borderPorts in (False, True):
					with self.subTest(seed=seed, direction=direction.name, borderPorts=borderPorts):
						layout = LayeredLayout(
							direction=direction,
							edgeLabelPosition=EdgeLabelPosition.Source,
							borderPorts=borderPorts,
							edgeLabel=labels.get
						).Compute(graph, vertices[:-2] if borderPorts else None)

						for route in layout.Routes:
							self.assertEqual(0 if labels[route.Edge] is None else 1, len(route.Labels))

						self.assertEqual([], labelOverlaps(layout))
						self.assertEqual([], routesThroughBoxes(layout))

	def test_Source_Groups(self) -> None:
		graph = randomGraph(30, 15, 4)
		group = randomGroups(graph)
		for groupLayout in GroupLayout:
			for direction in LayoutDirection:
				with self.subTest(groupLayout=groupLayout.name, direction=direction.name):
					layout = LayeredLayout(
						direction=direction,
						edgeLabelPosition=EdgeLabelPosition.Source,
						groupLayout=groupLayout,
						edgeLabel=lambda edge: edge.Destination.ID,
						group=group
					).Compute(graph)

					self.assertEqual(sum(1 for _ in graph.IterateEdges()), sum(len(route.Labels) for route in layout.Routes))
					self.assertEqual([], labelOverlaps(layout))
					self.assertEqual([], frameErrors(layout, group))

	def test_Source_InsideGroup(self) -> None:
		"""Integrated groups: the label of an edge leaving a group is inside the group's frame, next to the source."""
		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		edge =  a.EdgeToVertex(b, edgeValue="a wide label")

		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction,
					edgeLabelPosition=EdgeLabelPosition.Source,
					groupLayout=GroupLayout.Integrated,
					edgeLabel=eventLabel,
					group=lambda vertex: "group" if vertex is a else None
				).Compute(graph)
				frame =  layout.Groups[0].BoundingBox
				label =  layout.GetRoute(edge).Labels[0].BoundingBox

				self.assertLessEqual(frame.MinX + 10, label.MinX + 1e-6)
				self.assertLessEqual(frame.MinY + 10, label.MinY + 1e-6)
				self.assertLessEqual(label.MaxX, frame.MaxX - 10 + 1e-6)
				self.assertLessEqual(label.MaxY, frame.MaxY - 10 + 1e-6)


class LabelSides(Testcase):
	def _Sides(self, layout: GraphLayout) -> dict[EdgeLabelPlacement, int]:
		"""
		Return the side of each label: -1 before its line (smaller coordinate along the rank), 1 after it.

		:param layout: The layout.
		:returns:      The side by label.
		"""
		horizontal = layout.Direction.IsHorizontal
		sides =      {}
		for route in layout.Routes:
			for label in route.Labels:
				box =    label.BoundingBox
				center = box.MinX + box.Width / 2 if horizontal else box.MinY + box.Height / 2
				for start, end in zip(route.Points, route.Points[1:]):
					startAlong =  start.Y if horizontal else start.X
					endAlong =    end.Y if horizontal else end.X
					startAcross = start.X if horizontal else start.Y
					endAcross =   end.X if horizontal else end.Y
					passes =      min(startAcross, endAcross) <= center <= max(startAcross, endAcross)
					if abs(startAlong - endAlong) < 1e-6 and passes:
						low =  box.MinY if horizontal else box.MinX
						high = box.MaxY if horizontal else box.MaxX

						sides[label] = -1 if high <= startAlong + 1e-6 else 1
						self.assertTrue(high <= startAlong + 1e-6 or startAlong - 1e-6 <= low)
						break

		return sides

	def test_Select(self) -> None:
		ranks = [[0, 1], [10, 2, 11, 12], [13, 14, 15, 3], [16], [17, 4]]
		for labelNodes, before in (
			((10, 11, 12),         {10, 11}),
			((13, 14, 15),         {13, 14}),
			((16, ),               set()),
			((17, ),               {17}),
			((11, 12, 13, 14, 15), {11, 13, 14}),
		):
			with self.subTest(labelNodes=labelNodes):
				self.assertEqual(before, LayeredLayout._SelectLabelSides(ranks, labelNodes))

	def test_Single(self) -> None:
		graph = Graph()
		Vertex(vertexID="A", graph=graph).EdgeToVertex(Vertex(vertexID="B", graph=graph), edgeValue="go")

		for direction in LayoutDirection:
			for routing in EdgeRouting:
				with self.subTest(direction=direction.name, routing=routing.name):
					layout = LayeredLayout(direction=direction, edgeRouting=routing, edgeLabel=eventLabel).Compute(graph)

					self.assertEqual([1], list(self._Sides(layout).values()))

	def test_Parallel(self) -> None:
		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		for event in ("read", "write", "erase", "copy"):
			a.EdgeToVertex(b, edgeValue=event)

		for direction in LayoutDirection:
			for routing in EdgeRouting:
				with self.subTest(direction=direction.name, routing=routing.name):
					layout = LayeredLayout(direction=direction, edgeRouting=routing, edgeLabel=eventLabel).Compute(graph)
					sides =  self._Sides(layout)
					order =  sorted(
						(label for route in layout.Routes for label in route.Labels),
						key=lambda label: label.Center.Y if direction.IsHorizontal else label.Center.X
					)

					self.assertEqual([-1, -1, 1, 1], [sides[label] for label in order])
					self.assertEqual([], labelOverlaps(layout))

	def test_Fan(self) -> None:
		graph = Graph()
		cpu =   Vertex(vertexID="CPU", graph=graph)
		for name, event in (("RAM", "load"), ("ROM", "fetch"), ("UART", "tx"), ("GPIO", "set"), ("SPI", "cs")):
			cpu.EdgeToVertex(Vertex(vertexID=name, graph=graph), edgeValue=event)

		for direction in LayoutDirection:
			for routing in EdgeRouting:
				with self.subTest(direction=direction.name, routing=routing.name):
					layout = LayeredLayout(direction=direction, edgeRouting=routing, edgeLabel=eventLabel).Compute(graph)
					sides =  self._Sides(layout)
					order =  sorted(
						(label for route in layout.Routes for label in route.Labels),
						key=lambda label: label.Center.Y if direction.IsHorizontal else label.Center.X
					)

					self.assertEqual([-1, -1, 1, 1, 1], [sides[label] for label in order])
					self.assertEqual([], labelOverlaps(layout))

	def test_StateMachine(self) -> None:
		for direction in LayoutDirection:
			for routing in EdgeRouting:
				with self.subTest(direction=direction.name, routing=routing.name):
					settings = LayeredLayout(direction=direction, edgeRouting=routing, edgeLabel=eventLabel)
					first =    settings.Compute(stateMachine())
					second =   settings.Compute(stateMachine())

					self.assertEqual(14, len(self._Sides(first)))
					self.assertEqual(
						[label.BoundingBox for route in first.Routes for label in route.Labels],
						[label.BoundingBox for route in second.Routes for label in route.Labels]
					)
					self.assertEqual([], labelOverlaps(first))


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
		graph =    chain(4)
		vertices = list(graph.IterateVertices())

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

	def test_ExampleCycles_DepthFirst(self) -> None:
		layout = LayeredLayout(cycleBreaking=CycleBreaking.DepthFirst).Compute(exampleGraph())

		self.assertIs(CycleBreaking.DepthFirst, LayeredLayout(cycleBreaking=CycleBreaking.DepthFirst).CycleBreaking)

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
		"""The depth-first search reverses the loop's back edge; the entry is on the first rank."""
		layout = LayeredLayout(cycleBreaking=CycleBreaking.DepthFirst).Compute(controlFlow())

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
		"""The depth-first search puts the start state on the first rank; the transitions back to it are reversed."""
		layout = LayeredLayout(cycleBreaking=CycleBreaking.DepthFirst).Compute(stateMachine())
		ranks =  {placement.Vertex.ID: placement.Rank for placement in layout.Placements}

		self.assertEqual(0, ranks["Idle"])
		self.assertEqual(1, ranks["Check"])
		self.assertEqual(
			{("Read", "Idle"), ("Finished", "Idle"), ("Retry", "Idle"), ("Retry", "Check")},
			{(route.Edge.Source.ID, route.Edge.Destination.ID) for route in layout.Routes if route.IsReversed}
		)

	def test_StateMachine_EntryPoint(self) -> None:
		"""The search starts at the entry point: the edges back to it are reversed, it is alone on the first rank."""
		graph =             stateMachine()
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
		graph =   stateMachine()
		without = LayeredLayout(cycleBreaking=CycleBreaking.Greedy).Compute(graph)

		graph.EntryPoints = [graph.GetVertexByID("Check")]
		layout =            LayeredLayout(cycleBreaking=CycleBreaking.Greedy).Compute(graph)

		self.assertEqual(
			[(placement.Rank, placement.Order, placement.BoundingBox.MinX) for placement in without.Placements],
			[(placement.Rank, placement.Order, placement.BoundingBox.MinX) for placement in layout.Placements]
		)

	def test_Ring(self) -> None:
		layout = LayeredLayout().Compute(ring(10))

		self.assertEqual(list(range(10)), [placement.Rank for placement in layout.Placements])
		self.assertEqual(1, layout.ReversedEdgeCount)
		self.assertEqual(9, layout.Routes[-1].Edge.Source.ID)

	def test_Ring_EntryPoint(self) -> None:
		graph =             ring(10)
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
		graph = ring(10)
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


class Automatic(Testcase):
	def test_EntryPoint(self) -> None:
		"""A graph with an entry point gets the layout of the depth-first search, not the one of the greedy heuristic."""
		machine =             stateMachine()
		machine.EntryPoints = [machine.GetVertexByID("Check")]
		example =             exampleGraph()
		example.EntryPoints = [example.GetVertexByID("I")]
		flow =                controlFlow()
		flow.EntryPoints =    [flow.GetVertexByID("entry")]

		for name, graph in (
			("stateMachine", machine),
			("example",      example),
			("controlFlow",  flow)
		):
			with self.subTest(graph=name):
				automatic =  layoutGeometry(LayeredLayout().Compute(graph))
				depthFirst = layoutGeometry(LayeredLayout(cycleBreaking=CycleBreaking.DepthFirst).Compute(graph))
				greedy =     layoutGeometry(LayeredLayout(cycleBreaking=CycleBreaking.Greedy).Compute(graph))

				self.assertEqual(depthFirst, automatic)
				self.assertNotEqual(greedy, automatic)

	def test_NoEntryPoint(self) -> None:
		"""A graph without entry points gets the layout of the greedy heuristic, not the one of the depth-first search."""
		noEntryPoints =             stateMachine()
		noEntryPoints.EntryPoints = []

		for name, graph in (
			("stateMachine",  stateMachine()),
			("noEntryPoints", noEntryPoints),
			("example",       exampleGraph()),
			("controlFlow",   controlFlow())
		):
			with self.subTest(graph=name):
				automatic =  layoutGeometry(LayeredLayout().Compute(graph))
				depthFirst = layoutGeometry(LayeredLayout(cycleBreaking=CycleBreaking.DepthFirst).Compute(graph))
				greedy =     layoutGeometry(LayeredLayout(cycleBreaking=CycleBreaking.Greedy).Compute(graph))

				self.assertEqual(greedy, automatic)
				self.assertNotEqual(depthFirst, automatic)

	def test_EntryPoint_NotLaidOut(self) -> None:
		"""An entry point, which isn't laid out, doesn't count: the greedy heuristic breaks the cycles."""
		graph =             exampleGraph()
		graph.EntryPoints = [graph.GetVertexByID("I")]
		vertices =          [vertex for vertex in graph.IterateVertices() if vertex.ID != "I"]

		automatic =  layoutGeometry(LayeredLayout().Compute(graph, vertices))
		depthFirst = layoutGeometry(LayeredLayout(cycleBreaking=CycleBreaking.DepthFirst).Compute(graph, vertices))
		greedy =     layoutGeometry(LayeredLayout(cycleBreaking=CycleBreaking.Greedy).Compute(graph, vertices))

		self.assertEqual(greedy, automatic)
		self.assertNotEqual(depthFirst, automatic)

	def test_Components(self) -> None:
		"""A component with an entry point is broken by the depth-first search, any other one by the greedy heuristic."""
		graph = Graph()
		for prefix in ("first.", "second."):
			vertices = {name: Vertex(vertexID=f"{prefix}{name}", graph=graph) for name in "ABCDEFGHI"}
			for source, destination in ("AB", "BE", "GF", "AC", "CG", "GH", "HD", "DA", "DB", "FB", "IE", "EF", "FD"):
				vertices[source].EdgeToVertex(vertices[destination])

		graph.EntryPoints = [graph.GetVertexByID("first.I")]

		layout = LayeredLayout().Compute(graph)

		self.assertEqual(
			{
				("first.B",  "first.E"),
				("first.G",  "first.F"),
				("first.H",  "first.D"),
				("second.D", "second.A"),
				("second.E", "second.F")
			},
			{(route.Edge.Source.ID, route.Edge.Destination.ID) for route in layout.Routes if route.IsReversed}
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
		graph =             controlFlow()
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
		graph =             controlFlow()
		graph.EntryPoints = [graph.GetVertexByID("entry")]
		graph.ExitPoints =  [graph.GetVertexByID("exit")]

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
		graph = longSkipEdge(5)
		long =  graph.GetVertexByID(0).OutboundEdges[-1]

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
		self.assertEqual(0, crossings(LayeredLayout().Compute(binaryTree(15))))

	def test_Untangle(self) -> None:
		self.assertEqual(0, crossings(LayeredLayout().Compute(crossedMatching(4))))

	def test_CompleteBipartite(self) -> None:
		graph = completeBipartite(3, 3)

		self.assertEqual(9, crossings(LayeredLayout(edgeRouting=EdgeRouting.Polyline).Compute(graph)))
		self.assertLessEqual(crossings(LayeredLayout().Compute(graph)), 9)

	def test_Ladder(self) -> None:
		self.assertEqual(0, crossings(LayeredLayout().Compute(ladder(5))))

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
		"""
		A block's outputs feed blocks in the graph's reverse order: the blocks follow the outputs' order.

		From right to left, the lines lead around the block; keeping the outputs' order, all of them take the same way.
		"""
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
				places = [port.Position.Y for port in layout.GetPlacement(block).Ports.values()]

				self.assertEqual(sorted(places), places)
				self.assertEqual(0, crossings(layout))

	def test_PortOrder_Inputs(self) -> None:
		"""
		Blocks in the graph's order feed a block's inputs in reverse: the blocks follow the inputs' order.

		From right to left, the lines lead around the block; keeping the inputs' order, all of them take the same way.
		"""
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
				places = [port.Position.Y for port in layout.GetPlacement(block).Ports.values()]

				self.assertEqual(sorted(places), places)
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


class ModelOrder(Testcase):
	def _Decoder(self) -> tuple[Graph, Vertex]:
		"""
		Return a vertex with four outbound edges, the second one spanning two ranks.

		:returns: A 2-tuple consisting of:

		          * The graph.
		          * The vertex.
		"""
		graph =    Graph()
		vertices = {
			name: Vertex(vertexID=name, graph=graph) for name in ("Decode", "Operand", "Execute", "Branch", "Halt")
		}
		for source, destination in (
			("Decode", "Operand"), ("Decode", "Execute"), ("Decode", "Branch"), ("Decode", "Halt"), ("Operand", "Execute")
		):
			vertices[source].EdgeToVertex(vertices[destination])

		return graph, vertices["Decode"]

	def _Order(self, random: Random, modelOrder: bool, points: int) -> tuple[int, int]:
		"""
		Order four ranks of nodes with random edges between them.

		:param random:     The random numbers.
		:param modelOrder: If ``True``, the graph's order breaks ties.
		:param points:     Number of nodes, which are points of long edges.
		:returns:          A 2-tuple consisting of:

		                   * The number of crossings.
		                   * The number of inversions.
		"""
		rankOf = [random.randrange(4) for _ in range(20)]
		ranks =  [[node for node in range(20) if rankOf[node] == rank] for rank in range(4)]
		edges =  [
			(upper, lower)
			for upper in range(20) for lower in range(20) if rankOf[lower] == rankOf[upper] + 1 and random.random() < 0.3
		]

		upperEnds: list[list[int]] = [[] for _ in rankOf]
		lowerEnds: list[list[int]] = [[] for _ in rankOf]
		for number, (upper, lower) in enumerate(edges):
			upperEnds[lower].append(2 * number)
			lowerEnds[upper].append(2 * number + 1)

		count = 20 - points
		order = LayeredLayout._OrderRanks(
			ranks, upperEnds, lowerEnds, [0.0] * (2 * len(edges)), [], 12, None, count if modelOrder else 0, 20
		)
		position = {node: place for rank in order for place, node in enumerate(rank)}
		endAt =    [position[node] for edge in edges for node in edge]

		self.assertEqual([sorted(rank) for rank in ranks], [sorted(rank) for rank in order])

		return (
			LayeredLayout._CountCrossings(order, lowerEnds, endAt),
			LayeredLayout._CountInversions(order, lowerEnds, endAt, count)
		)

	def test_Edges(self) -> None:
		"""The edges leave a vertex in the graph's order, with as many crossings."""
		graph, decode = self._Decoder()
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(direction=direction, modelOrder=True).Compute(graph)
				starts = [layout.GetRoute(edge).Start for edge in decode.OutboundEdges]
				alongs = [start.Y if direction.IsHorizontal else start.X for start in starts]

				self.assertEqual(sorted(alongs), alongs)
				self.assertEqual(0, crossings(layout))

	def test_Vertices(self) -> None:
		"""The vertices of each rank are in the graph's order, with as many crossings."""
		graph =    Graph()
		vertices = {name: Vertex(vertexID=name, graph=graph) for name in "abcde"}
		for source, destination in ("ab", "ad", "be", "ce"):
			vertices[source].EdgeToVertex(vertices[destination])

		for modelOrder in (False, True):
			with self.subTest(modelOrder=modelOrder):
				layout = LayeredLayout(modelOrder=modelOrder).Compute(graph)
				ranks =  {}
				for placement in sorted(layout.Placements, key=lambda placement: placement.Order):
					ranks.setdefault(placement.Rank, []).append(placement.Vertex.ID)

				self.assertEqual(modelOrder, all(names == sorted(names) for names in ranks.values()))
				self.assertEqual(0, crossings(layout))

	def test_CountInversions(self) -> None:
		"""Vertices ``0`` to ``3``, and the points ``4`` and ``5``, which have no place in the graph's order."""
		lowerEnds = [[1, 3, 5], [], [], [], [], []]
		for ranks, endAt, inversions in (
			([[0], [1, 2, 4, 3, 5]], [0, 0, 0, 2, 0, 4], 0),
			([[0], [1, 5, 2, 4, 3]], [0, 0, 0, 3, 0, 1], 1),
			([[0], [3, 2, 1, 5, 4]], [0, 2, 0, 4, 0, 3], 4),
			([[0], [1, 2, 3, 4, 5]], [0, 0, 0, 0, 0, 0], 0)
		):
			with self.subTest(ranks=ranks):
				self.assertEqual(inversions, LayeredLayout._CountInversions(ranks, lowerEnds, endAt, 4))

	def test_NoMoreCrossings(self) -> None:
		"""The model order never costs a crossing between neighbouring ranks, and leaves fewer inversions in total."""
		for points in (0, 8):
			defaultInversions = 0
			modelInversions =   0
			for seed in range(50):
				with self.subTest(points=points, seed=seed):
					default = self._Order(Random(seed), False, points)
					model =   self._Order(Random(seed), True, points)
					defaultInversions += default[1]
					modelInversions += model[1]

					self.assertLessEqual(model, default)

			self.assertLess(modelInversions, defaultInversions)

	def test_NoSweeps(self) -> None:
		graph, _ = self._Decoder()

		self.assertEqual(
			layoutGeometry(LayeredLayout(sweeps=0).Compute(graph)),
			layoutGeometry(LayeredLayout(sweeps=0, modelOrder=True).Compute(graph))
		)

	def test_Groups(self) -> None:
		"""The vertices of a group stay together."""
		graph = randomGraph(40, 20, 4)
		group = randomGroups(graph)
		for groupLayout in GroupLayout:
			with self.subTest(groupLayout=groupLayout.name):
				layout = LayeredLayout(modelOrder=True, groupLayout=groupLayout, group=group).Compute(graph)

				self.assertEqual([], frameErrors(layout, group))
				self.assertEqual([], boxOverlaps(layout))

	def test_Deterministic(self) -> None:
		settings = LayeredLayout(modelOrder=True)

		self.assertEqual(
			layoutGeometry(settings.Compute(randomGraph(60, 40, 6))), layoutGeometry(settings.Compute(randomGraph(60, 40, 6)))
		)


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
