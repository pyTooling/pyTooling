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

from pyTooling.Cartesian2D          import BoundingBox2D
from pyTooling.Graph                import Graph, Vertex
from pyTooling.Graph.Layout         import LayoutDirection, LayoutError, PortSide, Port, GraphLayout
from pyTooling.Graph.Layout.Layered import ExitPointRanking, NodePlacement, EdgeRouting, GroupLayout, LayeredLayout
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


def throughBoxes(layout: GraphLayout) -> int:
	"""
	Return the number of route lines through the inside of a vertex' box.

	:param layout: The layout.
	:returns:      The number of lines.
	"""
	count = 0
	for route in layout.Routes:
		for start, end in zip(route.Points, route.Points[1:]):
			for placement in layout.Placements:
				box = placement.BoundingBox
				if (
					min(start.X, end.X) < box.MaxX - 1e-6 and max(start.X, end.X) > box.MinX + 1e-6 and
					min(start.Y, end.Y) < box.MaxY - 1e-6 and max(start.Y, end.Y) > box.MinY + 1e-6
				):
					count += 1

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
