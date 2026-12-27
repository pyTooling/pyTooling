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
Unit tests for :mod:`pyTooling.Graph.Layout.Grouping`: groups of the layered layout.
"""
from typing                         import Optional as Nullable

from pyTooling.Cartesian2D          import Point2D, Size2D, BoundingBox2D
from pyTooling.Cartesian2D.Drawing  import Font
from pyTooling.Graph                import Graph, Vertex
from pyTooling.Graph.Layout         import LayoutDirection, LayoutError, PortSide, Port, EdgeRoute, GroupPlacement, \
                                           GraphLayout
from pyTooling.Graph.Layout.Layered import ExitPointRanking, NodePlacement, EdgeRouting, GroupLayout, \
                                           BoxStyle, LayeredLayout
from pyTooling.Testing              import Testcase

from tests.unit.Graph.Layout.Corpus import stateMachine, controlFlow, blockDiagram, namedPorts, edgePort, boxOverlaps, \
                                           routesThroughBoxes, routeOverlaps, endsOffBorders, portsOffSides, \
                                           labelOverlaps, junctionsOffRoutes, frameErrors, randomGroups, corpus


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def libraries() -> Graph:
	"""
	Return a graph of two libraries: units named ``<library>.<unit>``, using units of their own and the other library.

	:returns: The graph.
	"""
	graph = Graph()
	names = ("a.top", "a.mid", "a.pkg", "b.util", "b.pkg", "c")
	vertices = {name: Vertex(vertexID=name, graph=graph) for name in names}
	for source, destination in (
		("a.top", "a.mid"), ("a.mid", "a.pkg"), ("a.top", "b.util"), ("b.util", "b.pkg"), ("a.mid", "b.pkg"),
		("a.pkg", "c"), ("b.pkg", "c")
	):
		vertices[source].EdgeToVertex(vertices[destination])

	return graph


def library(vertex: Vertex) -> Nullable[str]:
	"""
	Return the library of a unit as its group.

	:param vertex: The unit.
	:returns:      The library's name, or ``None`` for a vertex without library.
	"""
	return vertex.ID.split(".")[0] if "." in vertex.ID else None


def inside(inner: BoundingBox2D, outer: BoundingBox2D, distance: float) -> bool:
	"""
	Return, if a box is inside another one, at least a distance away from its border.

	:param inner:    The inner box.
	:param outer:    The outer box.
	:param distance: The smallest distance.
	:returns:        ``True``, if the inner box is inside.
	"""
	return (
		inner.MinX >= outer.MinX + distance - 1e-6 and inner.MaxX <= outer.MaxX - distance + 1e-6 and
		inner.MinY >= outer.MinY + distance - 1e-6 and inner.MaxY <= outer.MaxY - distance + 1e-6
	)


def linesThrough(route: EdgeRoute, box: BoundingBox2D) -> int:
	"""
	Return the number of a route's lines through the inside of a box.

	:param route: The route.
	:param box:   The box.
	:returns:     The number of lines.
	"""
	count = 0
	for start, end in zip(route.Points, route.Points[1:]):
		if (
			min(start.X, end.X) < box.MaxX - 1e-6 and max(start.X, end.X) > box.MinX + 1e-6 and
			min(start.Y, end.Y) < box.MaxY - 1e-6 and max(start.Y, end.Y) > box.MinY + 1e-6
		):
			count += 1

	return count


def throughBoxes(layout: GraphLayout) -> int:
	"""
	Return the number of route lines through the inside of a vertex' box; a group's vertex' box is the group's frame.

	:param layout: The layout.
	:returns:      The number of lines.
	"""
	groupVertices = {group.Vertex for group in layout.Groups}
	count =         0
	for route in layout.Routes:
		for placement in layout.Placements:
			if placement.Vertex not in groupVertices:
				count += linesThrough(route, placement.BoundingBox)

	return count


class Groups(Testcase):
	def test_Settings(self) -> None:
		self.assertEqual(10, LayeredLayout().GroupPadding)
		self.assertEqual(4, LayeredLayout(groupPadding=4).GroupPadding)

	def test_Groups(self) -> None:
		graph =  libraries()
		layout = LayeredLayout(group=library, groupPadding=8).Compute(graph)

		self.assertEqual(["a", "b"], [group.Path for group in layout.Groups])
		self.assertEqual(2, layout.GroupCount)
		first =  layout.GetGroup("a").BoundingBox
		second = layout.GetGroup("b").BoundingBox
		self.assertFalse(
			min(first.MaxX, second.MaxX) > max(first.MinX, second.MinX) and
			min(first.MaxY, second.MaxY) > max(first.MinY, second.MinY)
		)
		for placement in layout.Placements:
			path = library(placement.Vertex)
			if path is None:
				for group in layout.Groups:
					self.assertFalse(inside(placement.BoundingBox, group.BoundingBox, 0))
			else:
				self.assertTrue(inside(placement.BoundingBox, layout.GetGroup(path).BoundingBox, 8))

	def test_LabelWidth(self) -> None:
		"""A group is at least as wide as its label plus the padding on both sides, also around a narrow content."""
		name =  "a_rather_long_library_name"
		graph = Graph()
		Vertex(vertexID="x", graph=graph)
		layout = LayeredLayout(group=lambda vertex: name, groupPadding=8).Compute(graph)
		font =   layout.Font
		box =    layout.GetGroup(name).BoundingBox

		self.assertGreaterEqual(box.MaxX - box.MinX, len(name) * font.CharacterWidth * font.Size + 2 * 8)

	def test_LabelWidth_Horizontal(self) -> None:
		"""A horizontal layout grows the group to its label's width, too."""
		name =  "a_rather_long_library_name"
		graph = Graph()
		Vertex(vertexID="x", graph=graph)
		layout = LayeredLayout(
			direction=LayoutDirection.LeftToRight,
			group=lambda vertex: name,
			groupPadding=8
		).Compute(graph)
		font = layout.Font
		box =  layout.GetGroup(name).BoundingBox

		self.assertGreaterEqual(box.MaxX - box.MinX, len(name) * font.CharacterWidth * font.Size + 2 * 8)

	def test_Nested(self) -> None:
		graph =  libraries()
		paths =  {"a.top": "a/x", "a.mid": "a/x"}
		layout = LayeredLayout(group=lambda vertex: paths.get(vertex.ID, library(vertex))).Compute(graph)
		inner =  layout.GetGroup("a/x").BoundingBox

		self.assertEqual(["a", "a/x", "b"], [group.Path for group in layout.Groups])
		self.assertEqual("x", layout.GetGroup("a/x").Label)
		self.assertEqual(1, layout.GetGroup("a/x").Depth)
		self.assertTrue(inside(inner, layout.GetGroup("a").BoundingBox, 10))
		self.assertTrue(inside(layout.GetPlacement(graph.GetVertexByID("a.top")).BoundingBox, inner, 10))

	def test_Routes(self) -> None:
		graph = libraries()
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(direction=direction, group=library).Compute(graph)

				self.assertEqual(graph.EdgeCount, layout.RouteCount)
				self.assertEqual(0, throughBoxes(layout))
				for route in layout.Routes:
					source =      layout.GetPlacement(route.Edge.Source).BoundingBox
					destination = layout.GetPlacement(route.Edge.Destination).BoundingBox
					self.assertTrue(source.MinX - 1e-6 <= route.Start.X <= source.MaxX + 1e-6)
					self.assertTrue(source.MinY - 1e-6 <= route.Start.Y <= source.MaxY + 1e-6)
					self.assertTrue(destination.MinX - 1e-6 <= route.End.X <= destination.MaxX + 1e-6)
					self.assertTrue(destination.MinY - 1e-6 <= route.End.Y <= destination.MaxY + 1e-6)
					for start, end in zip(route.Points, route.Points[1:]):
						self.assertTrue(abs(start.X - end.X) < 1e-6 or abs(start.Y - end.Y) < 1e-6, repr(route))

	def test_NamedPorts(self) -> None:
		"""A vertex inside nested groups has its named ports on its box, in the layout's coordinates; routes end at them."""
		graph = libraries()
		mid =   graph.GetVertexByID("a.mid")
		pins =  {"i": Port(PortSide.North), "o": Port(PortSide.South), "x": Port(PortSide.East), "nc": Port(PortSide.West)}
		paths = {"a.top": "a/x", "a.mid": "a/x"}
		for edge in mid.IterateInboundEdges():
			edge["pin"] = "i"

		for edge in mid.IterateOutboundEdges():
			edge["pin"] = "o" if edge.Destination.ID == "a.pkg" else "x"

		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction,
					group=lambda vertex: paths.get(vertex.ID, library(vertex)),
					ports=lambda vertex: pins if vertex is mid else None,
					edgePort=lambda vertex, edge: edge["pin"] if vertex is mid else None
				).Compute(graph)
				box =   layout.GetPlacement(mid).BoundingBox
				ports = layout.GetPlacement(mid).Ports

				self.assertTrue(inside(box, layout.GetGroup("a/x").BoundingBox, 10))
				self.assertEqual(["i", "o", "x", "nc"], list(ports))
				for name, port in ports.items():
					self.assertIs(pins[name].Side, port.Side)
					if port.Side is PortSide.North or port.Side is PortSide.South:
						self.assertAlmostEqual(box.MinY if port.Side is PortSide.North else box.MaxY, port.Position.Y)
						self.assertTrue(box.MinX < port.Position.X < box.MaxX)
					else:
						self.assertAlmostEqual(box.MinX if port.Side is PortSide.West else box.MaxX, port.Position.X)
						self.assertTrue(box.MinY < port.Position.Y < box.MaxY)

				for edge in mid.IterateInboundEdges():
					route = layout.GetRoute(edge)
					port =  ports[edge["pin"]]
					self.assertIs(port.Side, route.DestinationSide)
					self.assertEqual((port.Position.X, port.Position.Y), (route.End.X, route.End.Y))

				for edge in mid.IterateOutboundEdges():
					route = layout.GetRoute(edge)
					port =  ports[edge["pin"]]
					self.assertIs(port.Side, route.SourceSide)
					self.assertEqual((port.Position.X, port.Position.Y), (route.Start.X, route.Start.Y))

	def test_RoutePorts(self) -> None:
		"""A route crossing group borders names the named ports of the vertices at its ends, never a port of a group."""
		graph =    libraries()
		top =      graph.GetVertexByID("a.top")
		mid =      graph.GetVertexByID("a.mid")
		util =     graph.GetVertexByID("b.util")
		pkg =      graph.GetVertexByID("b.pkg")
		leaving =  next(edge for edge in mid.IterateOutboundEdges() if edge.Destination is pkg)
		entering = next(edge for edge in top.IterateOutboundEdges() if edge.Destination is util)
		back =     pkg.EdgeToVertex(mid)
		loop =     mid.EdgeToVertex(mid)
		pins =     {mid: {"o": Port(PortSide.South), "r": Port(PortSide.North)}, util: {"i": Port(PortSide.North)}}
		names =    {(mid, leaving): "o", (mid, back): "r", (util, entering): "i"}
		paths =    {"a.top": "a/x", "a.mid": "a/x"}
		for mergeEdges in (False, True):
			for direction in LayoutDirection:
				with self.subTest(mergeEdges=mergeEdges, direction=direction.name):
					layout = LayeredLayout(
						direction=direction,
						mergeEdges=mergeEdges,
						group=lambda vertex: paths.get(vertex.ID, library(vertex)),
						ports=pins.get,
						edgePort=lambda vertex, edge: names.get((vertex, edge), None)
					).Compute(graph)
					portsMid =  layout.GetPlacement(mid).Ports
					portsUtil = layout.GetPlacement(util).Ports

					self.assertIs(portsMid["o"], layout.GetRoute(leaving).SourcePort)
					self.assertIsNone(layout.GetRoute(leaving).DestinationPort)
					self.assertIsNone(layout.GetRoute(entering).SourcePort)
					self.assertIs(portsUtil["i"], layout.GetRoute(entering).DestinationPort)
					self.assertIsNone(layout.GetRoute(back).SourcePort)
					self.assertIs(portsMid["r"], layout.GetRoute(back).DestinationPort)
					self.assertIsNone(layout.GetRoute(loop).SourcePort)
					self.assertIsNone(layout.GetRoute(loop).DestinationPort)

					route = layout.GetRoute(leaving)
					start = route.SourcePort.Position
					self.assertEqual((start.X, start.Y), (route.Start.X, route.Start.Y))

					route = layout.GetRoute(entering)
					end =   route.DestinationPort.Position
					self.assertEqual((end.X, end.Y), (route.End.X, route.End.Y))

					route = layout.GetRoute(back)
					end =   route.DestinationPort.Position
					self.assertEqual((end.X, end.Y), (route.End.X, route.End.Y))

	def test_NamedPorts_UnknownName(self) -> None:
		graph = libraries()
		mid =   graph.GetVertexByID("a.mid")

		with self.assertRaises(LayoutError) as context:
			LayeredLayout(
				group=library,
				ports=lambda vertex: {"i": Port(PortSide.North)} if vertex is mid else None,
				edgePort=lambda vertex, edge: "o" if vertex is mid else None
			).Compute(graph)
		self.assertEqual("Edge port function returned an unknown port name.", str(context.exception))
		self.assertListEqual([f"Got name 'o' for vertex {mid!r}.", "Known names: 'i'."], context.exception.__notes__)

	def test_Ungrouped(self) -> None:
		graph =   libraries()
		grouped = LayeredLayout(group=lambda vertex: None).Compute(graph)
		plain =   LayeredLayout().Compute(graph)

		self.assertEqual(0, grouped.GroupCount)
		self.assertEqual(
			[placement.BoundingBox.MinX for placement in plain.Placements],
			[placement.BoundingBox.MinX for placement in grouped.Placements]
		)

	def test_GroupFunction_NoString(self) -> None:
		with self.assertRaises(TypeError) as context:
			LayeredLayout(group=lambda vertex: 1).Compute(libraries())
		self.assertEqual("Group function returned no 'str'.", str(context.exception))

	def test_Corpus_NoOverlap(self) -> None:
		"""The lines leading around a group's frame from its border points don't run over each other."""
		names =  ("CliquesInChain", "K20", "StopWatch.Units", "Random30x1.5", "Random30x1.5.Merged")
		graphs = [graph for graph in corpus() if graph.Name in names]
		self.assertEqual(len(names), len(graphs))
		for corpusGraph in graphs:
			with self.subTest(graph=corpusGraph.Name):
				graph =  corpusGraph.Build()
				layout = LayeredLayout(group=randomGroups(graph), **corpusGraph.Settings).Compute(graph)

				self.assertEqual([], routeOverlaps(layout, True))



class Combinations(Testcase):
	"""Groups together with the other features of the layered layout."""

	def test_EdgeLabels(self) -> None:
		"""An edge's label is inside the innermost group holding both its ends; labels overlap no box, line or label."""
		graph =  libraries()
		paths =  {"a.top": "a/x", "a.mid": "a/x"}
		groups = {vertex: paths.get(vertex.ID, library(vertex) or "").split("/") for vertex in graph.IterateVertices()}
		for routing in EdgeRouting:
			for direction in LayoutDirection:
				with self.subTest(routing=routing.name, direction=direction.name):
					layout = LayeredLayout(
						direction=direction,
						edgeRouting=routing,
						group=lambda vertex: paths.get(vertex.ID, library(vertex)),
						edgeLabel=lambda edge: f"{edge.Source.ID}>{edge.Destination.ID}"
					).Compute(graph)

					self.assertEqual([], boxOverlaps(layout))
					self.assertEqual([], routesThroughBoxes(layout))
					self.assertEqual([], endsOffBorders(layout))
					self.assertEqual([], labelOverlaps(layout))
					for route in layout.Routes:
						edge = route.Edge
						self.assertEqual([f"{edge.Source.ID}>{edge.Destination.ID}"], [label.Label for label in route.Labels])

						common = []
						for source, destination in zip(groups[edge.Source], groups[edge.Destination]):
							if source != destination or source == "":
								break

							common.append(source)

						box = route.Labels[0].BoundingBox
						if len(common) > 0:
							self.assertTrue(inside(box, layout.GetGroup("/".join(common)).BoundingBox, 10), repr(route))
						else:
							for group in layout.Groups:
								self.assertFalse(inside(box, group.BoundingBox, 0), repr(route))

	def test_NamedPorts(self) -> None:
		"""The corpus' block diagram in nested groups: its routes end at the named ports, which are on their sides."""
		graph = blockDiagram()
		paths = {
			"button": "input", "mirror": "input", "sync": "input", "debounce": "input",
			"control": "core/count", "counter": "core/count", "encoder": "core"
		}
		for placement in NodePlacement:
			for routing in EdgeRouting:
				with self.subTest(placement=placement.name, routing=routing.name):
					layout = LayeredLayout(
						direction=LayoutDirection.LeftToRight,
						nodePlacement=placement,
						edgeRouting=routing,
						ports=namedPorts,
						edgePort=edgePort,
						group=lambda vertex: paths.get(vertex.ID, None)
					).Compute(graph)

					self.assertEqual(["input", "core", "core/count"], [group.Path for group in layout.Groups])
					self.assertEqual(graph.EdgeCount, layout.RouteCount)
					self.assertEqual([], boxOverlaps(layout))
					self.assertEqual([], routesThroughBoxes(layout))
					self.assertEqual([], routeOverlaps(layout))
					self.assertEqual([], endsOffBorders(layout))
					self.assertEqual([], portsOffSides(layout))
					for route in layout.Routes:
						start = route.SourcePort.Position
						end =   route.DestinationPort.Position
						self.assertEqual(route.Edge["sourcePort"], route.SourcePort.Name)
						self.assertEqual(route.Edge["destinationPort"], route.DestinationPort.Name)
						self.assertEqual((start.X, start.Y), (route.Start.X, route.Start.Y))
						self.assertEqual((end.X, end.Y), (route.End.X, route.End.Y))

	def test_EntryPoints(self) -> None:
		"""A state machine inside nested groups breaks its cycles from its entry point, as without groups."""
		graph =             stateMachine()
		graph.EntryPoints = [graph.GetVertexByID("Check")]
		plain =             LayeredLayout().Compute(graph)
		grouped =           LayeredLayout(group=lambda vertex: "outer/fsm").Compute(graph)

		self.assertEqual(
			{placement.Vertex.ID: placement.Rank for placement in plain.Placements},
			{placement.Vertex.ID: placement.Rank for placement in grouped.Placements}
		)
		self.assertEqual(
			{(route.Edge.Source.ID, route.Edge.Destination.ID) for route in plain.Routes if route.IsReversed},
			{(route.Edge.Source.ID, route.Edge.Destination.ID) for route in grouped.Routes if route.IsReversed}
		)

	def test_ExitPoints(self) -> None:
		"""A control flow graph inside nested groups puts its exit point into the last rank, as without groups."""
		graph =             controlFlow()
		graph.EntryPoints = [graph.GetVertexByID("entry")]
		graph.ExitPoints =  [graph.GetVertexByID("exit")]
		plain =             LayeredLayout(exitPointRanking=ExitPointRanking.Last).Compute(graph)
		grouped =           LayeredLayout(
			exitPointRanking=ExitPointRanking.Last,
			group=lambda vertex: "outer/cfg"
		).Compute(graph)
		ranks =             {placement.Vertex.ID: placement.Rank for placement in grouped.Placements}

		self.assertEqual({placement.Vertex.ID: placement.Rank for placement in plain.Placements}, ranks)
		self.assertEqual(5, ranks["exit"])


class Integrated(Testcase):
	"""Groups laid out integrated: all vertices ranked, ordered and placed at once, each group framed."""

	def test_Setting(self) -> None:
		self.assertIs(GroupLayout.Integrated, LayeredLayout(groupLayout=GroupLayout.Integrated).GroupLayout)

	def test_Frames(self) -> None:
		"""Each vertex in its groups' frames, padding away; no other vertex in them; frames of other groups apart."""
		graph = libraries()
		paths = {"a.top": "a/x", "a.mid": "a/x"}
		for name, group, groups in (
			("library", library,                                              ["a", "b"]),
			("nested",  lambda vertex: paths.get(vertex.ID, library(vertex)), ["a", "a/x", "b"])
		):
			for direction in LayoutDirection:
				for placement in NodePlacement:
					for routing in EdgeRouting:
						with self.subTest(groups=name, direction=direction.name, placement=placement.name, routing=routing.name):
							layout = LayeredLayout(
								direction=direction,
								nodePlacement=placement,
								edgeRouting=routing,
								group=group,
								groupLayout=GroupLayout.Integrated
							).Compute(graph)

							self.assertEqual(groups, [frame.Path for frame in layout.Groups])
							self.assertEqual(graph.EdgeCount, layout.RouteCount)
							self.assertEqual([], frameErrors(layout, group))
							self.assertEqual([], boxOverlaps(layout))
							self.assertEqual([], routesThroughBoxes(layout))
							self.assertEqual([], routeOverlaps(layout))
							self.assertEqual([], endsOffBorders(layout))
							for vertexPlacement in layout.Placements:
								path = group(vertexPlacement.Vertex)
								if path is not None:
									self.assertTrue(inside(vertexPlacement.BoundingBox, layout.GetGroup(path).BoundingBox, 10))

	def test_HeaderRows(self) -> None:
		"""Boxes with header rows in groups laid out integrated."""
		graph = libraries()
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction,
					group=library,
					groupLayout=GroupLayout.Integrated,
					defaultBoxStyle=BoxStyle(header=True)
				).Compute(graph)

				for placement in layout.Placements:
					self.assertAlmostEqual(18, placement.Header)

				self.assertEqual([], frameErrors(layout, library))
				self.assertEqual([], boxOverlaps(layout))
				self.assertEqual([], endsOffBorders(layout))

	def test_Deterministic(self) -> None:
		graph =  libraries()
		paths =  {"a.top": "a/x", "a.mid": "a/x"}
		layouts = [
			LayeredLayout(
				group=lambda vertex: paths.get(vertex.ID, library(vertex)),
				groupLayout=GroupLayout.Integrated
			).Compute(graph)
			for _ in range(2)
		]

		self.assertEqual(
			[(frame.Path, frame.BoundingBox.MinX, frame.BoundingBox.MinY) for frame in layouts[0].Groups],
			[(frame.Path, frame.BoundingBox.MinX, frame.BoundingBox.MinY) for frame in layouts[1].Groups]
		)
		self.assertEqual(
			[[(point.X, point.Y) for point in route.Points] for route in layouts[0].Routes],
			[[(point.X, point.Y) for point in route.Points] for route in layouts[1].Routes]
		)

	def test_Ranks(self) -> None:
		"""Groups don't change the ranks."""
		graph =   libraries()
		paths =   {"a.top": "a/x", "a.mid": "a/x"}
		plain =   LayeredLayout().Compute(graph)
		grouped = LayeredLayout(
			group=lambda vertex: paths.get(vertex.ID, library(vertex)),
			groupLayout=GroupLayout.Integrated
		).Compute(graph)

		self.assertEqual(
			{placement.Vertex.ID: placement.Rank for placement in plain.Placements},
			{placement.Vertex.ID: placement.Rank for placement in grouped.Placements}
		)

	def test_Components(self) -> None:
		"""A group in two components: one frame around both parts, no vertex of a third component in it."""
		graph =    Graph()
		vertices = {name: Vertex(vertexID=name, graph=graph) for name in ("a.1", "a.2", "x", "y", "a.3", "z")}
		for source, destination in (("a.1", "x"), ("y", "a.2"), ("a.2", "a.3")):
			vertices[source].EdgeToVertex(vertices[destination])

		for routing in EdgeRouting:
			with self.subTest(routing=routing.name):
				layout = LayeredLayout(edgeRouting=routing, group=library, groupLayout=GroupLayout.Integrated).Compute(graph)

				self.assertEqual(["a"], [frame.Path for frame in layout.Groups])
				self.assertEqual([], frameErrors(layout, library))
				self.assertEqual([], boxOverlaps(layout))

	def test_EdgeLabels(self) -> None:
		"""An edge's label is inside the innermost group holding both its ends; labels overlap no box, line or label."""
		graph =  libraries()
		paths =  {"a.top": "a/x", "a.mid": "a/x"}
		groups = {vertex: paths.get(vertex.ID, library(vertex) or "").split("/") for vertex in graph.IterateVertices()}
		for routing in EdgeRouting:
			for direction in LayoutDirection:
				with self.subTest(routing=routing.name, direction=direction.name):
					layout = LayeredLayout(
						direction=direction,
						edgeRouting=routing,
						group=lambda vertex: paths.get(vertex.ID, library(vertex)),
						groupLayout=GroupLayout.Integrated,
						edgeLabel=lambda edge: f"{edge.Source.ID}>{edge.Destination.ID}"
					).Compute(graph)

					self.assertEqual([], boxOverlaps(layout))
					self.assertEqual([], routesThroughBoxes(layout))
					self.assertEqual([], endsOffBorders(layout))
					self.assertEqual([], labelOverlaps(layout))
					for route in layout.Routes:
						edge =   route.Edge
						common = []
						for source, destination in zip(groups[edge.Source], groups[edge.Destination]):
							if source != destination or source == "":
								break

							common.append(source)

						box = route.Labels[0].BoundingBox
						if len(common) > 0:
							self.assertTrue(inside(box, layout.GetGroup("/".join(common)).BoundingBox, 10), repr(route))
						else:
							for group in layout.Groups:
								self.assertFalse(inside(box, group.BoundingBox, 0), repr(route))

	def test_GroupFunction_NoString(self) -> None:
		with self.assertRaises(TypeError) as context:
			LayeredLayout(group=lambda vertex: 1, groupLayout=GroupLayout.Integrated).Compute(libraries())
		self.assertEqual("Group function returned no 'str'.", str(context.exception))

	def test_Corpus(self) -> None:
		"""The corpus' graphs in random nested groups, every node placement and edge routing: the corpus' invariants."""
		for corpusGraph in corpus():
			graph =  corpusGraph.Build()
			groups = randomGroups(graph)
			for placement in NodePlacement:
				for routing in EdgeRouting:
					with self.subTest(graph=corpusGraph.Name, placement=placement.name, routing=routing.name):
						layout = LayeredLayout(
							nodePlacement=placement,
							edgeRouting=routing,
							group=groups,
							groupLayout=GroupLayout.Integrated,
							**corpusGraph.Settings
						).Compute(graph)

						self.assertEqual(graph.VertexCount, layout.PlacementCount)
						self.assertEqual(graph.EdgeCount, layout.RouteCount)
						self.assertEqual([], frameErrors(layout, groups))
						self.assertEqual([], boxOverlaps(layout))
						self.assertEqual([], routesThroughBoxes(layout))
						self.assertEqual([], endsOffBorders(layout))
						self.assertEqual([], portsOffSides(layout))
						self.assertEqual([], routeOverlaps(layout, corpusGraph.Settings.get("mergeEdges", False)))
						self.assertEqual([], junctionsOffRoutes(layout))


def compositeState() -> Graph:
	"""
	Return a state machine with a composite state ``Busy``: its region holds ``A`` and ``B``; ``Busy`` enters ``A``, and
	``B`` leaves to ``Busy``'s border.

	:returns: The graph.
	"""
	graph =    Graph()
	vertices = {name: Vertex(vertexID=name, graph=graph) for name in ("Idle", "Busy", "A", "B")}
	for source, destination in (("Idle", "Busy"), ("Busy", "A"), ("A", "B"), ("B", "Busy"), ("Busy", "Idle")):
		vertices[source].EdgeToVertex(vertices[destination], edgeValue=f"{source}>{destination}")

	return graph


def region(vertex: Vertex) -> Nullable[str]:
	"""
	Return the group of a vertex of :func:`compositeState`: ``Busy`` for the composite state and its region.

	:param vertex: The vertex.
	:returns:      The group's path, or ``None`` for ``Idle``.
	"""
	return None if vertex.ID == "Idle" else "Busy"


def onBorder(point: Point2D, box: BoundingBox2D, side: PortSide) -> bool:
	"""
	Return, if a point is on a side of a box.

	:param point: The point.
	:param box:   The box.
	:param side:  The side.
	:returns:     ``True``, if the point is on the side.
	"""
	if side is PortSide.North or side is PortSide.South:
		return (
			abs(point.Y - (box.MinY if side is PortSide.North else box.MaxY)) < 1e-6 and
			box.MinX - 1e-6 <= point.X <= box.MaxX + 1e-6
		)

	return (
		abs(point.X - (box.MinX if side is PortSide.West else box.MaxX)) < 1e-6 and
		box.MinY - 1e-6 <= point.Y <= box.MaxY + 1e-6
	)


def onFrame(point: Point2D, group: GroupPlacement, side: PortSide) -> bool:
	"""
	Return, if a point is on a side of a group's frame from the inside: on the top side at the separator below the header.

	:param point: The point.
	:param group: The group's placement.
	:param side:  The side.
	:returns:     ``True``, if the point is on the side.
	"""
	box = group.BoundingBox
	if side is PortSide.North and group.Header is not None:
		return onBorder(point, BoundingBox2D(box.MinX, box.MinY + group.Header, box.MaxX, box.MaxY), side)

	return onBorder(point, box, side)


FIRST_SIDES = {
	LayoutDirection.TopToBottom: PortSide.North,
	LayoutDirection.BottomToTop: PortSide.South,
	LayoutDirection.LeftToRight: PortSide.West,
	LayoutDirection.RightToLeft: PortSide.East
}
"""The side of a box facing the first rank, by layout direction."""

LAST_SIDES = {
	LayoutDirection.TopToBottom: PortSide.South,
	LayoutDirection.BottomToTop: PortSide.North,
	LayoutDirection.LeftToRight: PortSide.East,
	LayoutDirection.RightToLeft: PortSide.West
}
"""The side of a box facing the last rank, by layout direction."""


class GroupVertices(Testcase):
	"""A vertex drawn as its group's frame, like a composite state around its region."""

	def test_Settings(self) -> None:
		with self.assertRaises(TypeError) as context:
			LayeredLayout(group=region, groupVertex=1)
		self.assertEqual("Parameter 'groupVertex' is not callable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

		with self.assertRaises(ValueError) as context:
			LayeredLayout(groupVertex=lambda vertex: False)
		self.assertEqual("Parameter 'groupVertex' is given without parameter 'group'.", str(context.exception))
		self.assertListEqual(["Return the group paths from a group function."], context.exception.__notes__)

		with self.assertRaises(ValueError) as context:
			LayeredLayout(group=region, groupVertex=lambda vertex: False, groupLayout=GroupLayout.Integrated)
		self.assertEqual("Parameter 'groupVertex' isn't supported with groups laid out integrated.", str(context.exception))
		self.assertListEqual(
			["Use 'groupLayout=GroupLayout.Recursive' for groups with vertices."], context.exception.__notes__
		)

	def test_GroupVertex(self) -> None:
		"""The group's vertex has the group's box; the group's members are inside it, padding away."""
		graph = compositeState()
		busy =  graph.GetVertexByID("Busy")
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction,
					group=region,
					groupVertex=lambda vertex: vertex is busy
				).Compute(graph)
				group =  layout.GetGroup("Busy")

				self.assertIs(busy, group.Vertex)
				self.assertAlmostEqual(layout.Font.Size * 2, group.Header)
				self.assertEqual(graph.VertexCount, layout.PlacementCount)
				self.assertEqual(graph.EdgeCount, layout.RouteCount)
				self.assertEqual(group.BoundingBox, layout.GetPlacement(busy).BoundingBox)
				self.assertEqual("Busy", layout.GetPlacement(busy).Label)
				self.assertTrue(inside(layout.GetPlacement(graph.GetVertexByID("A")).BoundingBox, group.BoundingBox, 10))
				self.assertTrue(inside(layout.GetPlacement(graph.GetVertexByID("B")).BoundingBox, group.BoundingBox, 10))
				self.assertFalse(inside(layout.GetPlacement(graph.GetVertexByID("Idle")).BoundingBox, group.BoundingBox, 0))
				self.assertEqual(0, throughBoxes(layout))
				self.assertEqual([], endsOffBorders(layout))

	def test_Routes(self) -> None:
		"""Edges to and from the group's vertex end at the frame: outside from the outside, inside from its members."""
		graph = compositeState()
		busy =  graph.GetVertexByID("Busy")
		for routing in EdgeRouting:
			for direction in LayoutDirection:
				with self.subTest(routing=routing.name, direction=direction.name):
					layout = LayeredLayout(
						direction=direction,
						edgeRouting=routing,
						group=region,
						groupVertex=lambda vertex: vertex is busy
					).Compute(graph)
					group =  layout.GetGroup("Busy")
					frame =  group.BoundingBox
					routes = {(route.Edge.Source.ID, route.Edge.Destination.ID): route for route in layout.Routes}

					for key in (("Idle", "Busy"), ("Busy", "Idle")):
						self.assertEqual(0, linesThrough(routes[key], frame), repr(routes[key]))

					for key in (("Busy", "A"), ("A", "B"), ("B", "Busy")):
						for point in routes[key].Points:
							self.assertTrue(inside(BoundingBox2D(point.X, point.Y, point.X, point.Y), frame, 0), repr(routes[key]))

					entering = routes[("Busy", "A")]
					leaving =  routes[("B", "Busy")]
					self.assertIs(FIRST_SIDES[direction], entering.SourceSide)
					self.assertTrue(onFrame(entering.Start, group, FIRST_SIDES[direction]), repr(entering))
					self.assertIsNone(entering.SourcePort)
					self.assertIs(LAST_SIDES[direction], leaving.DestinationSide)
					self.assertTrue(onFrame(leaving.End, group, LAST_SIDES[direction]), repr(leaving))
					self.assertIsNone(leaving.DestinationPort)
					self.assertEqual([], endsOffBorders(layout))
					self.assertEqual([], routeOverlaps(layout))

	def test_Separator(self) -> None:
		"""An edge between the group's vertex and a member on the header's side ends at the separator below the header."""
		graph = compositeState()
		busy =  graph.GetVertexByID("Busy")
		for direction, key, end in (
			(LayoutDirection.TopToBottom, ("Busy", "A"), "Start"),
			(LayoutDirection.BottomToTop, ("B", "Busy"), "End")
		):
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction,
					group=region,
					groupVertex=lambda vertex: vertex is busy
				).Compute(graph)
				group =  layout.GetGroup("Busy")
				box =    group.BoundingBox
				routes = {(route.Edge.Source.ID, route.Edge.Destination.ID): route for route in layout.Routes}
				point =  getattr(routes[key], end)

				self.assertAlmostEqual(box.MinY + group.Header, point.Y, msg=repr(routes[key]))
				self.assertLess(box.MinX, point.X)
				self.assertLess(point.X, box.MaxX)
				self.assertEqual(0, linesThrough(routes[key], BoundingBox2D(box.MinX, box.MinY, box.MaxX, point.Y)))

	def test_Separator_Horizontal(self) -> None:
		"""In a horizontal layout, the edges between the group's vertex and its members end at the left and right border."""
		graph = compositeState()
		busy =  graph.GetVertexByID("Busy")
		for direction in (LayoutDirection.LeftToRight, LayoutDirection.RightToLeft):
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction,
					group=region,
					groupVertex=lambda vertex: vertex is busy
				).Compute(graph)
				group =  layout.GetGroup("Busy")
				box =    group.BoundingBox
				routes = {(route.Edge.Source.ID, route.Edge.Destination.ID): route for route in layout.Routes}

				self.assertTrue(onBorder(routes[("Busy", "A")].Start, box, FIRST_SIDES[direction]))
				self.assertTrue(onBorder(routes[("B", "Busy")].End, box, LAST_SIDES[direction]))
				self.assertGreater(routes[("Busy", "A")].Start.Y, box.MinY + group.Header)
				self.assertGreater(routes[("B", "Busy")].End.Y, box.MinY + group.Header)

	def test_Header(self) -> None:
		"""The header holds the label half a font size from the top and the separator; the content is a padding below."""
		graph = compositeState()
		busy =  graph.GetVertexByID("Busy")
		for padding, size in ((10, 10), (0, 10), (2, 40)):
			with self.subTest(groupPadding=padding, fontSize=size):
				layout = LayeredLayout(
					font=Font("monospace", size),
					group=region,
					groupVertex=lambda vertex: vertex is busy,
					groupPadding=padding,
					label=lambda vertex: "Busy\nworking" if vertex is busy else vertex.ID
				).Compute(graph)
				group =     layout.GetGroup("Busy")
				labelEnd =  group.BoundingBox.MinY + size / 2 + size * (1 + 1.2)
				separator = group.BoundingBox.MinY + group.Header

				self.assertAlmostEqual(size * (1 + 1.2) + size, group.Header)
				self.assertAlmostEqual(labelEnd + size / 2, separator)
				for name in ("A", "B"):
					self.assertGreaterEqual(
						layout.GetPlacement(graph.GetVertexByID(name)).BoundingBox.MinY, separator + padding - 1e-6, name
					)

	def test_PortsApart(self) -> None:
		"""An edge from outside and an edge to a member at the same side of the frame don't share a point."""
		graph = compositeState()
		busy =  graph.GetVertexByID("Busy")
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout =   LayeredLayout(
					direction=direction,
					group=region,
					groupVertex=lambda vertex: vertex is busy
				).Compute(graph)
				routes =   {(route.Edge.Source.ID, route.Edge.Destination.ID): route for route in layout.Routes}
				outside =  routes[("Idle", "Busy")].End
				entering = routes[("Busy", "A")].Start

				self.assertGreaterEqual(abs(outside.X - entering.X) + abs(outside.Y - entering.Y), 9)

	def test_EdgeLabels(self) -> None:
		"""The label of an edge between the group's vertex and a member is inside the frame; any other one outside."""
		graph = compositeState()
		busy =  graph.GetVertexByID("Busy")
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction,
					group=region,
					groupVertex=lambda vertex: vertex is busy,
					edgeLabel=lambda edge: edge.Value
				).Compute(graph)
				frame =   layout.GetGroup("Busy").BoundingBox
				atFrame = f"box of {layout.GetPlacement(busy)!r}"

				self.assertEqual([], [overlap for overlap in labelOverlaps(layout) if not overlap.endswith(atFrame)])
				for route in layout.Routes:
					self.assertEqual([route.Edge.Value], [label.Label for label in route.Labels])
					box = route.Labels[0].BoundingBox
					if route.Edge.Source.ID == "Idle" or route.Edge.Destination.ID == "Idle":
						self.assertFalse(inside(box, frame, 0), repr(route))
					else:
						self.assertTrue(inside(box, frame, 10), repr(route))

	def test_SelfLoop(self) -> None:
		"""A self-loop of the group's vertex is a loop beside the frame."""
		graph = compositeState()
		busy =  graph.GetVertexByID("Busy")
		loop =  busy.EdgeToVertex(busy)
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction,
					group=region,
					groupVertex=lambda vertex: vertex is busy
				).Compute(graph)
				route = layout.GetRoute(loop)
				frame = layout.GetGroup("Busy").BoundingBox

				self.assertTrue(route.IsSelfLoop)
				self.assertEqual(0, linesThrough(route, frame))
				self.assertEqual([], endsOffBorders(layout))

	def test_Nested(self) -> None:
		"""A group's vertex inside another group: edges to the enclosing group's vertex end inside its frame."""
		graph =    Graph()
		vertices = {name: Vertex(vertexID=name, graph=graph) for name in ("Idle", "Outer", "Inner", "X", "Y")}
		paths =    {"Outer": "Outer", "Inner": "Outer/Inner", "X": "Outer/Inner", "Y": "Outer"}
		for source, destination in (
			("Idle", "Outer"), ("Outer", "Inner"), ("Inner", "X"), ("X", "Y"), ("Y", "Idle"), ("Inner", "Outer")
		):
			vertices[source].EdgeToVertex(vertices[destination])

		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction,
					group=lambda vertex: paths.get(vertex.ID, None),
					groupVertex=lambda vertex: vertex.ID in ("Outer", "Inner")
				).Compute(graph)
				outer =  layout.GetGroup("Outer")
				inner =  layout.GetGroup("Outer/Inner")
				routes = {(route.Edge.Source.ID, route.Edge.Destination.ID): route for route in layout.Routes}

				self.assertIs(vertices["Outer"], outer.Vertex)
				self.assertIs(vertices["Inner"], inner.Vertex)
				self.assertEqual(inner.BoundingBox, layout.GetPlacement(vertices["Inner"]).BoundingBox)
				self.assertTrue(inside(inner.BoundingBox, outer.BoundingBox, 10))
				self.assertTrue(onFrame(routes[("Outer", "Inner")].Start, outer, FIRST_SIDES[direction]))
				self.assertTrue(onFrame(routes[("Inner", "Outer")].End, outer, LAST_SIDES[direction]))
				self.assertEqual(0, linesThrough(routes[("Outer", "Inner")], inner.BoundingBox))
				self.assertEqual(0, linesThrough(routes[("Idle", "Outer")], outer.BoundingBox))
				self.assertEqual(0, throughBoxes(layout))
				self.assertEqual([], endsOffBorders(layout))

	def test_Empty(self) -> None:
		"""A group without other members is the header's height and the vertex' label's width, plus the padding."""
		graph = Graph()
		idle =  Vertex(vertexID="Idle", graph=graph)
		empty = Vertex(vertexID="Empty", graph=graph)
		idle.EdgeToVertex(empty)
		empty.EdgeToVertex(idle)

		layout = LayeredLayout(
			group=lambda vertex: "region" if vertex is empty else None,
			groupVertex=lambda vertex: vertex is empty,
			label=lambda vertex: f"{vertex.ID} state"
		).Compute(graph)
		box =    layout.GetPlacement(empty).BoundingBox

		self.assertEqual(layout.GetGroup("region").BoundingBox, box)
		self.assertAlmostEqual(len("Empty state") * layout.Font.CharacterWidth * layout.Font.Size + 20, box.Width)
		self.assertAlmostEqual(layout.Font.Size * 2 + 20, box.Height)
		self.assertEqual([], endsOffBorders(layout))

	def test_LabelLines(self) -> None:
		"""A vertex' label of two lines makes the frame's header two lines high."""
		graph = compositeState()
		busy =  graph.GetVertexByID("Busy")
		one =   LayeredLayout(group=region, groupVertex=lambda vertex: vertex is busy).Compute(graph)
		two =   LayeredLayout(
			group=region,
			groupVertex=lambda vertex: vertex is busy,
			label=lambda vertex: "Busy\nworking" if vertex is busy else vertex.ID
		).Compute(graph)

		self.assertAlmostEqual(
			one.GetGroup("Busy").BoundingBox.Height + one.Font.Size * 1.2,
			two.GetGroup("Busy").BoundingBox.Height
		)

	def test_NamedPorts(self) -> None:
		"""A group's vertex has its named ports on the frame; edges from outside end at them."""
		graph =     compositeState()
		busy =      graph.GetVertexByID("Busy")
		idle =      graph.GetVertexByID("Idle")
		pins =      {"in": Port(PortSide.West), "out": Port(PortSide.East)}
		portNames = {next(idle.IterateOutboundEdges()): "in", next(idle.IterateInboundEdges()): "out"}
		layout =    LayeredLayout(
			group=region,
			groupVertex=lambda vertex: vertex is busy,
			ports=lambda vertex: pins if vertex is busy else None,
			edgePort=lambda vertex, edge: portNames.get(edge, None) if vertex is busy else None
		).Compute(graph)
		frame = layout.GetGroup("Busy").BoundingBox
		ports = layout.GetPlacement(busy).Ports

		self.assertEqual(["in", "out"], list(ports))
		self.assertTrue(onBorder(ports["in"].Position, frame, PortSide.West))
		self.assertTrue(onBorder(ports["out"].Position, frame, PortSide.East))
		self.assertIs(ports["in"], layout.GetRoute(next(idle.IterateOutboundEdges())).DestinationPort)
		self.assertIs(ports["out"], layout.GetRoute(next(idle.IterateInboundEdges())).SourcePort)
		self.assertEqual([], endsOffBorders(layout))

	def test_Size(self) -> None:
		"""The size function doesn't apply to a group's vertex: its frame is as large as its content."""
		graph = compositeState()
		busy =  graph.GetVertexByID("Busy")
		plain = LayeredLayout(group=region, groupVertex=lambda vertex: vertex is busy).Compute(graph)
		frame = plain.GetGroup("Busy").BoundingBox
		for size in (Size2D(300, 200), Size2D(10, 10)):
			with self.subTest(size=size):
				layout = LayeredLayout(
					group=region,
					groupVertex=lambda vertex: vertex is busy,
					size=lambda vertex: size if vertex is busy else None
				).Compute(graph)

				self.assertEqual(frame, layout.GetGroup("Busy").BoundingBox)
				self.assertEqual(frame, layout.GetPlacement(busy).BoundingBox)

	def test_PortLabels(self) -> None:
		"""A group vertex' port labels are inside the frame; the content keeps off them."""
		graph = compositeState()
		busy =  graph.GetVertexByID("Busy")
		idle =  graph.GetVertexByID("Idle")
		pins =  {
			"in":   Port(PortSide.West, label="start"),
			"out":  Port(PortSide.East, label="done"),
			"halt": Port(PortSide.North),
			"err":  Port(PortSide.South, label="error")
		}
		portNames = {next(idle.IterateOutboundEdges()): "in", next(idle.IterateInboundEdges()): "out"}
		layout =    LayeredLayout(
			group=region,
			groupVertex=lambda vertex: vertex is busy,
			ports=lambda vertex: pins if vertex is busy else None,
			edgePort=lambda vertex, edge: portNames.get(edge, None) if vertex is busy else None
		).Compute(graph)
		group =   layout.GetGroup("Busy")
		frame =   group.BoundingBox
		ports =   layout.GetPlacement(busy).Ports
		members = [layout.GetPlacement(graph.GetVertexByID(name)).BoundingBox for name in ("A", "B")]

		self.assertAlmostEqual(frame.MinX + 4, ports["in"].LabelBoundingBox.MinX)
		self.assertAlmostEqual(frame.MaxX - 4, ports["out"].LabelBoundingBox.MaxX)
		self.assertIsNone(ports["halt"].Label)
		self.assertAlmostEqual(frame.MaxY - 4, ports["err"].LabelBoundingBox.MaxY)
		for box in members:
			self.assertTrue(box.MinX >= ports["in"].LabelBoundingBox.MaxX + 10 - 1e-6)
			self.assertTrue(box.MaxX <= ports["out"].LabelBoundingBox.MinX - 10 + 1e-6)
			self.assertTrue(box.MinY >= frame.MinY + group.Header + 10 - 1e-6)
			self.assertTrue(box.MaxY <= ports["err"].LabelBoundingBox.MinY - 10 + 1e-6)

		self.assertEqual(0, throughBoxes(layout))
		self.assertEqual([], endsOffBorders(layout))

	def test_HeaderRows(self) -> None:
		"""A group's vertex keeps its label in the group's header; the members get header rows."""
		graph = compositeState()
		busy =  graph.GetVertexByID("Busy")
		plain = LayeredLayout(group=region, groupVertex=lambda vertex: vertex is busy).Compute(graph)
		pins =  {"in": Port(PortSide.West, label="start")}
		ports = {graph.GetVertexByID("A"): pins, graph.GetVertexByID("B"): {"out": Port(PortSide.East, label="done")}}
		layout = LayeredLayout(
			group=region,
			groupVertex=lambda vertex: vertex is busy,
			ports=lambda vertex: ports.get(vertex, None),
			defaultBoxStyle=BoxStyle(header=True)
		).Compute(graph)

		self.assertIsNone(layout.GetPlacement(busy).Header)
		self.assertEqual(plain.GetGroup("Busy").Header, layout.GetGroup("Busy").Header)
		for name in ("Idle", "A", "B"):
			placement = layout.GetPlacement(graph.GetVertexByID(name))
			self.assertAlmostEqual(18, placement.Header)
			for port in (placement.Ports or {}).values():
				self.assertTrue(port.Position.Y > placement.BoundingBox.MinY + placement.Header)

		self.assertEqual(0, throughBoxes(layout))
		self.assertEqual([], endsOffBorders(layout))

	def test_LargeOffset(self) -> None:
		"""The frame of a group's vertex grows by a port's offset beyond its side plus the port's room."""
		graph = compositeState()
		busy =  graph.GetVertexByID("Busy")
		pins =  {
			"in":  Port(PortSide.West, offset=300, label="start"),
			"err": Port(PortSide.South, offset=400, label="error")
		}
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction,
					group=region,
					groupVertex=lambda vertex: vertex is busy,
					ports=lambda vertex: pins if vertex is busy else None
				).Compute(graph)
				frame = layout.GetGroup("Busy").BoundingBox
				ports = layout.GetPlacement(busy).Ports

				self.assertAlmostEqual(300 + 10, frame.Height)
				self.assertAlmostEqual(400 + 15 + 4, frame.Width)
				self.assertAlmostEqual(frame.MinY + 300, ports["in"].LabelBoundingBox.Center.Y)
				self.assertAlmostEqual(frame.MinX + 400, ports["err"].LabelBoundingBox.Center.X)
				self.assertEqual(0, throughBoxes(layout))
				self.assertEqual([], endsOffBorders(layout))

	def test_ManyPorts(self) -> None:
		"""The edges between a group's vertex and the members end at the frame grown by the ports."""
		graph =    compositeState()
		busy =     graph.GetVertexByID("Busy")
		settings = {"group": region, "groupVertex": lambda vertex: vertex is busy}
		pins =     {
			**{f"west{number}": Port(PortSide.West) for number in range(20)},
			**{f"south{number}": Port(PortSide.South) for number in range(40)}
		}
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				plain =  LayeredLayout(direction=direction, **settings).Compute(graph)
				layout = LayeredLayout(
					direction=direction, ports=lambda vertex: pins if vertex is busy else None, **settings
				).Compute(graph)
				frame =  layout.GetGroup("Busy").BoundingBox

				self.assertGreater(frame.Width, plain.GetGroup("Busy").BoundingBox.Width)
				self.assertGreater(frame.Height, plain.GetGroup("Busy").BoundingBox.Height)
				self.assertEqual(0, throughBoxes(layout))
				self.assertEqual([], endsOffBorders(layout))

	def test_OffsetNearCorner(self) -> None:
		"""The frame of a group's vertex grows as far as a port's label needs, if the port is near the last corner."""
		graph =    compositeState()
		busy =     graph.GetVertexByID("Busy")
		settings = {"group": region, "groupVertex": lambda vertex: vertex is busy}
		for direction in LayoutDirection:
			height = LayeredLayout(direction=direction, **settings).Compute(graph).GetGroup("Busy").BoundingBox.Height
			for label, room in ((None, 2), ("start", 5 + 4)):
				with self.subTest(direction=direction.name, label=label):
					pins =   {"in": Port(PortSide.West, offset=height - 2, label=label)}
					layout = LayeredLayout(
						direction=direction, ports=lambda vertex: pins if vertex is busy else None, **settings
					).Compute(graph)
					frame = layout.GetGroup("Busy").BoundingBox
					port =  layout.GetPlacement(busy).Ports["in"]

					self.assertAlmostEqual(height - 2 + room, frame.Height)
					self.assertAlmostEqual(frame.MinY + height - 2, port.Position.Y)
					if label is not None:
						self.assertAlmostEqual(port.Position.Y, port.LabelBoundingBox.Center.Y)

	def test_PortLabels_North(self) -> None:
		"""A label of a group vertex' north port raises a LayoutError: the header holds the vertex' label."""
		graph = compositeState()
		busy =  graph.GetVertexByID("Busy")
		pins =  {"halt": Port(PortSide.North, label="halt")}
		with self.assertRaises(LayoutError) as context:
			LayeredLayout(
				group=region,
				groupVertex=lambda vertex: vertex is busy,
				ports=lambda vertex: pins if vertex is busy else None
			).Compute(graph)

		self.assertEqual("Ports function returned a north port with a label for a group's vertex.", str(context.exception))
		self.assertListEqual(
			[f"Got port 'halt' of vertex {busy!r}.", "Return the port without a label, or place it on another side."],
			context.exception.__notes__
		)

	def test_EntryPoints(self) -> None:
		"""A group's vertex as the graph's entry point makes its group the entry point of the enclosing level."""
		graph =             compositeState()
		busy =              graph.GetVertexByID("Busy")
		graph.EntryPoints = [busy]
		layout =            LayeredLayout(group=region, groupVertex=lambda vertex: vertex is busy).Compute(graph)

		self.assertEqual(0, layout.GetPlacement(busy).Rank)
		self.assertEqual(1, layout.GetPlacement(graph.GetVertexByID("Idle")).Rank)

	def test_GroupVertexFunction_NoBool(self) -> None:
		graph = compositeState()

		with self.assertRaises(TypeError) as context:
			LayeredLayout(group=region, groupVertex=lambda vertex: 1).Compute(graph)
		self.assertEqual("Group vertex function returned no 'bool'.", str(context.exception))
		self.assertListEqual(
			[f"Got type 'int' for vertex {graph.GetVertexByID('Idle')!r}."], context.exception.__notes__
		)

	def test_GroupVertexFunction_Ungrouped(self) -> None:
		graph = compositeState()
		idle =  graph.GetVertexByID("Idle")

		with self.assertRaises(LayoutError) as context:
			LayeredLayout(group=region, groupVertex=lambda vertex: vertex is idle).Compute(graph)
		self.assertEqual("Group vertex function returned True for a vertex outside of groups.", str(context.exception))
		self.assertListEqual(
			[
				f"Got vertex {idle!r}.",
				"Return a group path for the vertex from the group function, or False from the group vertex function."
			],
			context.exception.__notes__
		)

	def test_GroupVertexFunction_Twice(self) -> None:
		graph = compositeState()
		busy =  graph.GetVertexByID("Busy")
		a =     graph.GetVertexByID("A")

		with self.assertRaises(LayoutError) as context:
			LayeredLayout(group=region, groupVertex=lambda vertex: vertex in (busy, a)).Compute(graph)
		self.assertEqual("Group vertex function returned True for two vertices of one group.", str(context.exception))
		self.assertListEqual([f"Got vertices {busy!r} and {a!r}.", "Got group 'Busy'."], context.exception.__notes__)

	def test_Corpus(self) -> None:
		"""
		The corpus' graphs in random nested groups, the first member of each group its vertex: the invariants; orthogonal
		routes pass no box of a group's member.
		"""
		for corpusGraph in corpus():
			graph =    corpusGraph.Build()
			groups =   randomGroups(graph)
			vertices = {}
			for vertex in graph.IterateVertices():
				path = groups(vertex)
				if path is not None:
					vertices.setdefault(path, vertex)

			isGroupVertex = set(vertices.values()).__contains__
			for routing in EdgeRouting:
				with self.subTest(graph=corpusGraph.Name, routing=routing.name):
					layout = LayeredLayout(
						edgeRouting=routing,
						group=groups,
						groupVertex=isGroupVertex,
						**corpusGraph.Settings
					).Compute(graph)

					self.assertEqual(graph.VertexCount, layout.PlacementCount)
					self.assertEqual(graph.EdgeCount, layout.RouteCount)
					self.assertEqual(len(vertices), len([group for group in layout.Groups if group.Vertex is not None]))
					self.assertEqual([], endsOffBorders(layout))
					self.assertEqual([], portsOffSides(layout))
					self.assertEqual([], junctionsOffRoutes(layout))
					if routing is EdgeRouting.Orthogonal:
						self.assertEqual(0, throughBoxes(layout))
