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
Unit tests for the border ports of :mod:`pyTooling.Graph.Layout.Layered`: edges to vertices left out, routed to the
layout's frame.
"""
from typing                         import ClassVar

from pyTooling.Graph                import Graph, Vertex
from pyTooling.Graph.Layout         import LayoutDirection, PortSide, EdgeEnd, GraphLayout
from pyTooling.Graph.Layout.Layered import NodePlacement, EdgeRouting, LayeredLayout
from pyTooling.Testing              import Testcase

from tests.unit.Graph.Layout.Corpus import corpus, blockDiagram, namedPorts, edgePort, boxOverlaps, \
                                           routesThroughBoxes, routeOverlaps, endsOffBorders, portsOffSides, \
                                           borderPortsOffFrame, labelOverlaps


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


INBOUND_SIDES = {
	LayoutDirection.TopToBottom: PortSide.North,
	LayoutDirection.BottomToTop: PortSide.South,
	LayoutDirection.LeftToRight: PortSide.West,
	LayoutDirection.RightToLeft: PortSide.East
}
"""Side of the first rank per direction, where the border ports of inbound edges are."""

OUTBOUND_SIDES = {
	LayoutDirection.TopToBottom: PortSide.South,
	LayoutDirection.BottomToTop: PortSide.North,
	LayoutDirection.LeftToRight: PortSide.East,
	LayoutDirection.RightToLeft: PortSide.West
}
"""Side of the last rank per direction, where the border ports of outbound edges are."""


def design() -> tuple[Graph, list[Vertex]]:
	"""
	Return a graph of three blocks ``a``, ``b`` and ``c`` with the inputs ``in1`` and ``in2`` and the output ``out``.

	``in1`` drives ``a`` and ``c``, ``in2`` drives ``a``; ``b`` and ``c`` drive ``out``.

	:returns: The graph and its blocks.
	"""
	graph =    Graph()
	vertices = {name: Vertex(vertexID=name, graph=graph) for name in ("in1", "in2", "a", "b", "c", "out")}
	for source, destination in (
		("in1", "a"), ("in2", "a"), ("in1", "c"), ("a", "b"), ("b", "c"), ("b", "out"), ("c", "out")
	):
		vertices[source].EdgeToVertex(vertices[destination])

	return graph, [vertices[name] for name in "abc"]


class BorderPorts(Testcase):
	_OVERLAPPING: ClassVar[frozenset[str]] = frozenset(("K3,3", "K5,5", "CliquesInChain"))  #: Orthogonal routes overlap.
	_LARGE:       ClassVar[frozenset[str]] = frozenset(("Chain100", "FanOut100", "FanIn100", "Tree255", "K20"))  #: Slow.

	def _Check(self, layout: GraphLayout) -> None:
		"""
		Check the invariants of a layout with border ports: one per omitted edge, on the side of the first rank for an
		inbound edge, of the last rank for an outbound edge, at its route's end; no box overlaps, no route through a box or
		on another one; everything inside the frame, the labels outside.

		:param layout: The layout.
		"""
		self.assertEqual(len(layout.OmittedEdges), layout.BorderPortCount)
		for edge in layout.OmittedEdges:
			borderPort = layout.GetBorderPort(edge)
			route =      layout.GetRoute(edge)
			if layout.ContainsVertex(edge.Source):
				self.assertIs(EdgeEnd.Destination, borderPort.End)
				self.assertIs(OUTBOUND_SIDES[layout.Direction], borderPort.Side)
				inner = route.Points[-2]
			else:
				self.assertIs(EdgeEnd.Source, borderPort.End)
				self.assertIs(INBOUND_SIDES[layout.Direction], borderPort.Side)
				inner = route.Points[1]

			self.assertEqual(str(borderPort.Vertex.ID), borderPort.Label)
			if layout.Direction.IsHorizontal:
				self.assertAlmostEqual(borderPort.Position.Y, inner.Y)
			else:
				self.assertAlmostEqual(borderPort.Position.X, inner.X)

		self.assertEqual([], boxOverlaps(layout))
		self.assertEqual([], routesThroughBoxes(layout))
		self.assertEqual([], endsOffBorders(layout))
		self.assertEqual([], portsOffSides(layout))
		self.assertEqual([], borderPortsOffFrame(layout))
		self.assertAlmostEqual(0.0, layout.BoundingBox.MinX)
		self.assertAlmostEqual(0.0, layout.BoundingBox.MinY)

	def test_Off(self) -> None:
		"""Without border ports, an edge to a vertex left out is listed, but not routed, and the layout has no frame."""
		graph, blocks = design()
		layout = LayeredLayout().Compute(graph, blocks)

		self.assertFalse(LayeredLayout().BorderPorts)
		self.assertTrue(LayeredLayout(borderPorts=True).BorderPorts)
		self.assertEqual(5, len(layout.OmittedEdges))
		self.assertEqual(2, layout.RouteCount)
		self.assertEqual(0, layout.BorderPortCount)
		self.assertIsNone(layout.Frame)

	def test_Frame(self) -> None:
		"""Without vertices left out, the frame is the layout's bounding box, the group padding away from the boxes."""
		graph, _ = design()
		layout = LayeredLayout(borderPorts=True, groupPadding=12).Compute(graph)
		frame =  layout.Frame
		boxes =  [placement.BoundingBox for placement in layout.Placements]

		self.assertEqual(0, layout.BorderPortCount)
		self.assertEqual(layout.BoundingBox, frame)
		self.assertEqual((0.0, 0.0), (frame.MinX, frame.MinY))
		self.assertAlmostEqual(12, min(box.MinX for box in boxes) - frame.MinX)
		self.assertAlmostEqual(12, min(box.MinY for box in boxes) - frame.MinY)
		self.assertAlmostEqual(12, frame.MaxX - max(box.MaxX for box in boxes))
		self.assertAlmostEqual(12, frame.MaxY - max(box.MaxY for box in boxes))

	def test_Directions(self) -> None:
		"""Inbound edges end on the first rank's side of the frame, outbound edges on the last rank's side."""
		graph, blocks = design()
		for routing in EdgeRouting:
			for direction in LayoutDirection:
				with self.subTest(routing=routing.name, direction=direction.name):
					settings = {"direction": direction, "edgeRouting": routing, "borderPorts": True}
					layout =   LayeredLayout(**settings).Compute(graph, blocks)
					again =    LayeredLayout(**settings).Compute(graph, blocks)

					self._Check(layout)
					self.assertEqual([], routeOverlaps(layout))
					self.assertEqual(7, layout.RouteCount)
					self.assertEqual(
						[("in1", "a"), ("in2", "a"), ("b", "out"), ("c", "out"), ("in1", "c")],
						[(port.Edge.Source.ID, port.Edge.Destination.ID) for port in layout.BorderPorts]
					)
					self.assertEqual(
						[[(point.X, point.Y) for point in route.Points] for route in layout.Routes],
						[[(point.X, point.Y) for point in route.Points] for route in again.Routes]
					)

	def test_Labels(self) -> None:
		"""
		A border port is named by the label function; its label is the edge label spacing away from the frame, and the
		labels of several ports of one vertex don't overlap.
		"""
		graph, blocks = design()
		layout = LayeredLayout(
			borderPorts=True,
			edgeLabelSpacing=5,
			label=lambda vertex: f"[{vertex.ID}]"
		).Compute(graph, blocks)

		self.assertEqual(
			["[in1]", "[in2]", "[out]", "[out]", "[in1]"], [borderPort.Label for borderPort in layout.BorderPorts]
		)
		self.assertEqual([], borderPortsOffFrame(layout))
		for borderPort in layout.BorderPorts:
			box = borderPort.LabelBoundingBox
			if borderPort.Side is PortSide.North:
				self.assertAlmostEqual(5, layout.Frame.MinY - box.MaxY)
			else:
				self.assertAlmostEqual(5, box.MinY - layout.Frame.MaxY)

			self.assertAlmostEqual(borderPort.Position.X, (box.MinX + box.MaxX) / 2)
			self.assertAlmostEqual(5 * 0.6 * 10, box.MaxX - box.MinX)

	def test_EdgeLabels(self) -> None:
		"""An edge to a vertex left out keeps its label, which overlaps no box, line or label, inside the frame."""
		graph, blocks = design()
		for routing in EdgeRouting:
			for direction in LayoutDirection:
				with self.subTest(routing=routing.name, direction=direction.name):
					layout = LayeredLayout(
						direction=direction,
						edgeRouting=routing,
						borderPorts=True,
						edgeLabel=lambda edge: f"{edge.Source.ID}>{edge.Destination.ID}"
					).Compute(graph, blocks)

					self._Check(layout)
					self.assertEqual([], labelOverlaps(layout))
					for route in layout.Routes:
						edge = route.Edge
						self.assertEqual([f"{edge.Source.ID}>{edge.Destination.ID}"], [label.Label for label in route.Labels])

	def test_Groups(self) -> None:
		"""An edge from a grouped vertex crosses its groups' borders, then ends at its port on the frame."""
		graph, blocks = design()
		paths = {"a": "g/h", "b": "g/h", "c": "g"}
		for routing in EdgeRouting:
			for direction in LayoutDirection:
				with self.subTest(routing=routing.name, direction=direction.name):
					layout = LayeredLayout(
						direction=direction,
						edgeRouting=routing,
						borderPorts=True,
						group=lambda vertex: paths.get(vertex.ID, None),
						edgeLabel=lambda edge: f"{edge.Source.ID}>{edge.Destination.ID}"
					).Compute(graph, blocks)

					self._Check(layout)
					self.assertEqual([], routeOverlaps(layout))
					self.assertEqual([], labelOverlaps(layout))
					self.assertEqual(["g", "g/h"], [group.Path for group in layout.Groups])

	def test_NamedPorts(self) -> None:
		"""The corpus' block diagram without its first and last block: the border ports' routes start at named ports."""
		graph =  blockDiagram()
		blocks = [vertex for vertex in graph.IterateVertices() if vertex.ID not in ("button", "display")]
		for grouped in (False, True):
			for placement in NodePlacement:
				for routing in EdgeRouting:
					with self.subTest(grouped=grouped, placement=placement.name, routing=routing.name):
						layout = LayeredLayout(
							direction=LayoutDirection.LeftToRight,
							nodePlacement=placement,
							edgeRouting=routing,
							ports=namedPorts,
							edgePort=edgePort,
							borderPorts=True,
							group=(lambda vertex: "core" if vertex.ID in ("control", "counter") else None) if grouped else None
						).Compute(graph, blocks)

						self._Check(layout)
						self.assertEqual([], routeOverlaps(layout))
						self.assertEqual(["button", "display"], [borderPort.Label for borderPort in layout.BorderPorts])
						for route in layout.Routes:
							start = route.SourcePort
							end =   route.DestinationPort
							if start is None:
								self.assertEqual("button", route.Edge.Source.ID)
							else:
								self.assertEqual(route.Edge["sourcePort"], start.Name)
								self.assertEqual((start.Position.X, start.Position.Y), (route.Start.X, route.Start.Y))

							if end is None:
								self.assertEqual("display", route.Edge.Destination.ID)
							else:
								self.assertEqual(route.Edge["destinationPort"], end.Name)
								self.assertEqual((end.Position.X, end.Position.Y), (route.End.X, route.End.Y))

	def test_Corpus(self) -> None:
		"""Every second vertex of each small graph of the corpus, laid out with border ports."""
		for corpusGraph in corpus((5, 30)):
			if corpusGraph.Group not in ("corner", "ports", "fsm") or corpusGraph.Name in self._LARGE:
				continue

			graph =    corpusGraph.Build()
			vertices = [vertex for number, vertex in enumerate(graph.IterateVertices()) if number % 2 == 0]
			for routing in EdgeRouting:
				for direction in LayoutDirection:
					with self.subTest(graph=corpusGraph.Name, routing=routing.name, direction=direction.name):
						settings = {**corpusGraph.Settings, "direction": direction}
						layout =   LayeredLayout(edgeRouting=routing, borderPorts=True, **settings).Compute(graph, vertices)

						self._Check(layout)
						if not settings.get("mergeEdges", False) and not (
							routing is EdgeRouting.Orthogonal and corpusGraph.Name in self._OVERLAPPING
						):
							self.assertEqual([], routeOverlaps(layout))
