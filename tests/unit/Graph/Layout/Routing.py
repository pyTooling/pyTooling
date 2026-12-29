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
Unit tests for :mod:`pyTooling.Graph.Layout.Routing`: ports and edge routes of the layered layout.
"""
from random                         import Random
from typing                         import Any, Hashable, Iterable

from pyTooling.Cartesian2D          import Size2D
from pyTooling.Graph                import Graph, Vertex
from pyTooling.Graph.Layout         import LayoutDirection, LayoutError, PortSide, Port, GraphLayout
from pyTooling.Graph.Layout.Layered import BoxStyle, EdgeRouting, LayeredLayout
from pyTooling.Testing              import Testcase

from tests.unit.Graph.Layout.Corpus import longSkipEdge, fan, randomGraph, completeBipartite, routesThroughBoxes, \
                                           routeOverlaps, junctionsOffRoutes, endsOffBorders, crossings, labelOverlaps


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def crossedArrowheads(layout: GraphLayout) -> list[str]:
	"""
	Return the arrowheads, which a line of a route touches or crosses: not farther from the box' border than the layout's
	arrow length.

	:param layout: The layout.
	:returns:      Descriptions of the crossed arrowheads.
	"""
	outwards = {PortSide.North: (0, -1), PortSide.East: (1, 0), PortSide.South: (0, 1), PortSide.West: (-1, 0)}
	lines =    [(start, end) for route in layout.Routes for start, end in zip(route.Points, route.Points[1:])]
	found =    []
	for route in layout.Routes:
		tip =    route.End
		dx, dy = outwards[route.DestinationSide]
		for start, end in lines:
			if dx == 0 and abs(start.Y - end.Y) < 1e-6:
				distance = (start.Y - tip.Y) * dy
				crossing = min(start.X, end.X) - 1e-6 <= tip.X <= max(start.X, end.X) + 1e-6
			elif dy == 0 and abs(start.X - end.X) < 1e-6:
				distance = (start.X - tip.X) * dx
				crossing = min(start.Y, end.Y) - 1e-6 <= tip.Y <= max(start.Y, end.Y) + 1e-6
			else:
				continue

			if crossing and 1e-6 < distance < layout.ArrowLength + 1e-6:
				found.append(f"{route!r} by a line at distance {distance}")

	return found


class Orthogonal(Testcase):
	def test_AxisParallel(self) -> None:
		graph = randomGraph(60, 60, 8)
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(direction=direction).Compute(graph)
				for route in layout.Routes:
					points = route.Points
					for start, end in zip(points, points[1:]):
						self.assertTrue(abs(start.X - end.X) < 1e-6 or abs(start.Y - end.Y) < 1e-6, repr(route))

	def test_Perpendicular(self) -> None:
		graph = randomGraph(60, 60, 8)
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(direction=direction).Compute(graph)
				for route in layout.Routes:
					first = route.Points[1]
					last =  route.Points[-2]
					for side, dx, dy in (
						(route.SourceSide,      first.X - route.Start.X, first.Y - route.Start.Y),
						(route.DestinationSide, last.X - route.End.X,    last.Y - route.End.Y)
					):
						if side is PortSide.North:
							self.assertTrue(abs(dx) < 1e-6 and dy < 0, repr(route))
						elif side is PortSide.South:
							self.assertTrue(abs(dx) < 1e-6 and dy > 0, repr(route))
						elif side is PortSide.West:
							self.assertTrue(abs(dy) < 1e-6 and dx < 0, repr(route))
						else:
							self.assertTrue(abs(dy) < 1e-6 and dx > 0, repr(route))

	def test_NoRouteThroughBox(self) -> None:
		graph = randomGraph(60, 60, 8)
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				self.assertEqual([], routesThroughBoxes(LayeredLayout(direction=direction).Compute(graph)))

	def test_NoOverlap(self) -> None:
		graph = randomGraph(60, 60, 8)
		self.assertEqual([], routeOverlaps(LayeredLayout().Compute(graph)))

	def test_ChannelGrows(self) -> None:
		graph, center, others = fan(12)
		layout = LayeredLayout(rankSpacing=5, channelMargin=10, edgeSpacing=4, arrowLength=6).Compute(graph)
		upper =  layout.GetPlacement(center).BoundingBox
		lower =  layout.GetPlacement(others[0]).BoundingBox
		tracks = {round(point.Y, 6) for route in layout.Routes for point in route.Points[1:-1]}

		self.assertGreater(len(tracks), 1)
		self.assertAlmostEqual(2 * 10 + (len(tracks) - 1) * 4 + 6, lower.MinY - upper.MaxY)
		self.assertAlmostEqual(lower.MinY - 6 - 10, max(tracks))
		self.assertAlmostEqual(upper.MaxY + 10, min(tracks))

	def test_LongEdge(self) -> None:
		graph = longSkipEdge(5)
		long =  graph.GetVertexByID(0).OutboundEdges[-1]

		layout = LayeredLayout().Compute(graph)
		route =  layout.GetRoute(long)
		for placement in layout.Placements[1:4]:
			box = placement.BoundingBox
			for start, end in zip(route.Points, route.Points[1:]):
				if min(start.Y, end.Y) < box.MinY and max(start.Y, end.Y) > box.MaxY:
					self.assertAlmostEqual(start.X, end.X)


	def test_Dogleg(self) -> None:
		"""Two edges, whose ends mirror each other in a channel, don't overlap: one changes its track on a dogleg."""
		graph = Graph()
		upper = [Vertex(vertexID=f"u{number}", graph=graph) for number in range(3)]
		lower = [Vertex(vertexID=f"l{number}", graph=graph) for number in range(3)]
		for source in upper:
			for destination in lower:
				source.EdgeToVertex(destination)

		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(direction=direction).Compute(graph)

				self.assertEqual([], routeOverlaps(layout))
				self.assertTrue(any(len(route.Points) == 6 for route in layout.Routes))
				for route in layout.Routes:
					points = route.Points
					for start, end in zip(points, points[1:]):
						self.assertTrue(abs(start.X - end.X) < 1e-6 or abs(start.Y - end.Y) < 1e-6, repr(route))


class Polyline(Testcase):
	def test_Polyline(self) -> None:
		graph, center, others = fan(3)
		layout = LayeredLayout(edgeRouting=EdgeRouting.Polyline).Compute(graph)

		self.assertIs(EdgeRouting.Polyline, LayeredLayout(edgeRouting=EdgeRouting.Polyline).EdgeRouting)
		for route in layout.Routes:
			self.assertEqual(2, len(route.Points))
			self.assertIs(PortSide.South, route.SourceSide)
			self.assertIs(PortSide.North, route.DestinationSide)

	def test_Polyline_ThickerNeighbours(self) -> None:
		for direction in (LayoutDirection.TopToBottom, LayoutDirection.LeftToRight, LayoutDirection.RightToLeft):
			with self.subTest(direction=direction.name):
				graph, center, others = fan(100)
				layout = LayeredLayout(direction=direction, edgeRouting=EdgeRouting.Polyline).Compute(graph)

				self.assertEqual([], routesThroughBoxes(layout))

				graph, center, others = fan(40)
				layout = LayeredLayout(
					direction=direction,
					edgeRouting=EdgeRouting.Polyline,
					label=lambda vertex: vertex.ID if vertex.ID in ("c", "v0", "v39") else f"{vertex.ID}\n\n"
				).Compute(graph)

				self.assertEqual([], routesThroughBoxes(layout))


class Ports(Testcase):
	def test_Free(self) -> None:
		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		c =     Vertex(vertexID="C", graph=graph)
		a.EdgeToVertex(b)
		b.EdgeToVertex(c)
		back = c.EdgeToVertex(a)

		layout = LayeredLayout().Compute(graph)
		route =  layout.GetRoute(back)

		self.assertTrue(route.IsReversed)
		self.assertIs(PortSide.North, route.SourceSide)
		self.assertIs(PortSide.South, route.DestinationSide)
		self.assertAlmostEqual(layout.GetPlacement(c).BoundingBox.MinY, route.Start.Y)
		self.assertAlmostEqual(layout.GetPlacement(a).BoundingBox.MaxY, route.End.Y)

	def test_SidePort(self) -> None:
		graph, center, others = fan(3)
		for side in (PortSide.West, PortSide.East):
			with self.subTest(side=side.name):
				layout = LayeredLayout(port=lambda vertex, edge: Port(side) if vertex is center else None).Compute(graph)
				box =    layout.GetPlacement(center).BoundingBox
				for route in layout.Routes:
					self.assertIs(side, route.SourceSide)
					self.assertAlmostEqual(box.MinX if side is PortSide.West else box.MaxX, route.Start.X)
					self.assertTrue(box.MinY < route.Start.Y < box.MaxY)

				self.assertEqual([], routesThroughBoxes(layout))

	def test_AroundBox(self) -> None:
		"""An edge leaving its box on the side facing away from its destination leads around the box."""
		graph, center, others = fan(3)
		layout = LayeredLayout(port=lambda vertex, edge: Port(PortSide.North) if vertex is center else None).Compute(graph)
		box =    layout.GetPlacement(center).BoundingBox

		self.assertGreaterEqual(box.MinY, 0)
		for route in layout.Routes:
			self.assertIs(PortSide.North, route.SourceSide)
			self.assertAlmostEqual(box.MinY, route.Start.Y)
			self.assertLess(route.Points[1].Y, box.MinY)

		self.assertEqual([], routesThroughBoxes(layout))
		self.assertEqual([], routeOverlaps(layout))

	def test_AroundBox_Entering(self) -> None:
		"""An edge entering its box on the side facing away from its source leads around the box behind its arrowhead."""
		graph, center, others = fan(3, outbound=False)
		layout = LayeredLayout(
			channelMargin=6,
			arrowLength=8,
			port=lambda vertex, edge: Port(PortSide.South) if vertex is center else None
		).Compute(graph)
		box =    layout.GetPlacement(center).BoundingBox

		for route in layout.Routes:
			self.assertIs(PortSide.South, route.DestinationSide)
			self.assertAlmostEqual(box.MaxY, route.End.Y)
			self.assertAlmostEqual(route.End.X, route.Points[-2].X)
			self.assertTrue(8 < route.Points[-2].Y - box.MaxY < 8 + 6)

		self.assertEqual([], routesThroughBoxes(layout))
		self.assertEqual([], crossedArrowheads(layout))

	def test_AroundBox_CrossedOffsets(self) -> None:
		"""Lines leading around both sides of a box pass each other and a third port at distances of their own."""
		graph = Graph()
		left, middle, right, block, below = (
			Vertex(vertexID=name, graph=graph) for name in ("left", "middle", "right", "block", "below")
		)
		inbound = [vertex.EdgeToVertex(block) for vertex in (left, middle, right)]
		toLeft =  block.EdgeToVertex(left)
		toRight = block.EdgeToVertex(right)
		block.EdgeToVertex(below)
		back =    below.EdgeToVertex(block)
		for direction, side in (
			(LayoutDirection.TopToBottom, PortSide.South),
			(LayoutDirection.BottomToTop, PortSide.North),
			(LayoutDirection.LeftToRight, PortSide.East),
			(LayoutDirection.RightToLeft, PortSide.West)
		):
			ports = {
				"leaving":  {toLeft: Port(side, offset=60), toRight: Port(side, offset=20)},
				"entering": {inbound[0]: Port(side, offset=60), inbound[2]: Port(side, offset=20)},
				"passing":  {toLeft: Port(side, offset=60), back: Port(side, offset=20)}
			}
			for name, edgePorts in ports.items():
				with self.subTest(direction=direction.name, ports=name):
					layout = LayeredLayout(
						direction=direction,
						port=lambda vertex, edge: edgePorts.get(edge, None) if vertex is block else None
					).Compute(graph)

					self.assertEqual([], routesThroughBoxes(layout))
					self.assertEqual([], routeOverlaps(layout))
					self.assertEqual([], crossedArrowheads(layout))

	def test_AroundBox_SharedPort(self) -> None:
		"""A line leading around the box from a named port, at which another edge enters, keeps off its arrowhead."""
		graph =  Graph()
		above, block, below = (Vertex(vertexID=name, graph=graph) for name in ("above", "block", "below"))
		above.EdgeToVertex(block)
		block.EdgeToVertex(below)
		for direction, side in (
			(LayoutDirection.TopToBottom, PortSide.North),
			(LayoutDirection.BottomToTop, PortSide.South),
			(LayoutDirection.LeftToRight, PortSide.West),
			(LayoutDirection.RightToLeft, PortSide.East)
		):
			for merged in (False, True):
				with self.subTest(direction=direction.name, merged=merged):
					pins =   {"io": Port(side)}
					layout = LayeredLayout(
						direction=direction,
						mergeEdges=merged,
						ports=lambda vertex: pins if vertex is block else None,
						edgePort=lambda vertex, edge: "io" if vertex is block else None
					).Compute(graph)

					self.assertEqual([], crossedArrowheads(layout))
					self.assertEqual([], routesThroughBoxes(layout))

	def test_LeftToRight(self) -> None:
		"""A block diagram: inputs on the west side, outputs on the east side."""
		graph, center, others = fan(3)
		layout = LayeredLayout(
			direction=LayoutDirection.LeftToRight,
			port=lambda vertex, edge: Port(PortSide.East if vertex is edge.Source else PortSide.West)
		).Compute(graph)

		for route in layout.Routes:
			self.assertIs(PortSide.East, route.SourceSide)
			self.assertIs(PortSide.West, route.DestinationSide)
			self.assertLess(route.Start.X, route.End.X)

	def test_FixedOrder(self) -> None:
		graph, center, others = fan(4)
		order =  {other: 3 - number for number, other in enumerate(others)}
		layout = LayeredLayout(
			port=lambda vertex, edge: Port(PortSide.South, order=order[edge.Destination]) if vertex is center else None
		).Compute(graph)
		starts = {edge.Destination: layout.GetRoute(edge).Start.X for edge in center.IterateOutboundEdges()}

		self.assertEqual(sorted(others, key=order.__getitem__), sorted(others, key=starts.__getitem__))

	def test_FixedPosition(self) -> None:
		graph, center, others = fan(2)
		offsets = {others[0]: 3, others[1]: 40}
		layout = LayeredLayout(
			port=lambda vertex, edge: Port(PortSide.South, offset=offsets[edge.Destination]) if vertex is center else None
		).Compute(graph)
		box = layout.GetPlacement(center).BoundingBox

		self.assertGreaterEqual(box.Width, 40)
		for other, offset in offsets.items():
			route = layout.GetRoute(next(center.IterateOutboundEdges(lambda edge: edge.Destination is other)))
			self.assertAlmostEqual(box.MinX + offset, route.Start.X)

	def test_FixedPosition_Spread(self) -> None:
		"""Ports, whose position the layout chooses, are spread between the fixed ones of their side."""
		graph, center, others = fan(3)
		offsets = {others[1]: 20}
		layout =  LayeredLayout(
			port=lambda vertex, edge: Port(PortSide.South, offset=offsets.get(edge.Destination, None))
			if vertex is center else None
		).Compute(graph)
		box =    layout.GetPlacement(center).BoundingBox
		starts = sorted(route.Start.X - box.MinX for route in layout.Routes)

		self.assertGreaterEqual(box.Width, 40)
		self.assertIn(20, starts)
		for left, right in zip(starts, starts[1:]):
			self.assertGreaterEqual(right - left, 10 - 1e-6)

	def test_FixedPosition_OppositeSide(self) -> None:
		"""A port keeps its offset, if the ports of the opposite side grow the box, whichever port is named first."""
		graph = Graph()
		block = Vertex(vertexID="block", graph=graph)
		for side, opposite in (
			(PortSide.North, PortSide.South), (PortSide.South, PortSide.North),
			(PortSide.West,  PortSide.East),  (PortSide.East,  PortSide.West)
		):
			isAlongX = side is PortSide.North or side is PortSide.South
			for opposites in (
				{number: Port(opposite) for number in range(8)}, {"far": Port(opposite, offset=70), 0: Port(opposite)}
			):
				pins = {"near": Port(side, offset=6), "free": Port(side), **opposites}
				for direction in LayoutDirection:
					for style in (BoxStyle(), BoxStyle(header=True)):
						with self.subTest(
							side=side.name, opposites=len(opposites), direction=direction.name, header=style.Header
						):
							layout = LayeredLayout(
								direction=direction, ports=lambda vertex: pins, defaultBoxStyle=style
							).Compute(graph)
							placement = layout.GetPlacement(block)
							box =       placement.BoundingBox
							start =     box.MinY + (placement.Header or 0.0)
							for name, port in placement.Ports.items():
								offset = port.Position.X - box.MinX if isAlongX else port.Position.Y - start
								if pins[name].Offset is not None:
									self.assertAlmostEqual(pins[name].Offset, offset)
								elif name == "free":
									self.assertAlmostEqual((6 + (box.Width if isAlongX else box.MaxY - start)) / 2, offset)

	def test_BoxGrows(self) -> None:
		graph, center, others = fan(6, outbound=False)
		layout = LayeredLayout(font=LayeredLayout().Font, portSpacing=12).Compute(graph)
		box =    layout.GetPlacement(center).BoundingBox
		ends =   sorted(route.End.X for route in layout.Routes)

		self.assertGreaterEqual(box.Width, 7 * 12 - 1e-6)
		for left, right in zip(ends, ends[1:]):
			self.assertGreaterEqual(right - left, 12 - 1e-6)

	def test_PortFunction_NoPort(self) -> None:
		graph, center, others = fan(1)

		with self.assertRaises(TypeError) as context:
			LayeredLayout(port=lambda vertex, edge: PortSide.West).Compute(graph)
		self.assertEqual("Port function returned no 'Port'.", str(context.exception))


class NamedPorts(Testcase):
	def test_Sides(self) -> None:
		"""Edges use the named ports of a vertex: each route starts and ends at its named port, on the port's side."""
		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		c =     Vertex(vertexID="C", graph=graph)
		a.EdgeToVertex(b)["signal"] = "x"
		a.EdgeToVertex(c)["signal"] = "y"
		b.EdgeToVertex(c)["signal"] = "z"
		pins = {
			a: {"x": Port(PortSide.East), "y": Port(PortSide.South)},
			b: {"x": Port(PortSide.West), "z": Port(PortSide.East)},
			c: {"y": Port(PortSide.West, order=0), "z": Port(PortSide.West, order=1)}
		}
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction,
					ports=pins.get,
					edgePort=lambda vertex, edge: edge["signal"]
				).Compute(graph)

				for route in layout.Routes:
					edge =        route.Edge
					source =      layout.GetPlacement(edge.Source).Ports[edge["signal"]]
					destination = layout.GetPlacement(edge.Destination).Ports[edge["signal"]]
					self.assertIs(pins[edge.Source][edge["signal"]].Side, source.Side)
					self.assertIs(pins[edge.Destination][edge["signal"]].Side, destination.Side)
					self.assertIs(source.Side, route.SourceSide)
					self.assertIs(destination.Side, route.DestinationSide)
					self.assertEqual((source.Position.X, source.Position.Y), (route.Start.X, route.Start.Y))
					self.assertEqual((destination.Position.X, destination.Position.Y), (route.End.X, route.End.Y))

				box = layout.GetPlacement(c).BoundingBox
				for port in layout.GetPlacement(c).Ports.values():
					self.assertAlmostEqual(box.MinX, port.Position.X)
					self.assertTrue(box.MinY < port.Position.Y < box.MaxY)

	def test_Shared(self) -> None:
		"""Edges naming one port share its point; without merging, each has its own lane and track, and no junctions."""
		graph, center, others = fan(3)
		for side in (PortSide.South, PortSide.East):
			with self.subTest(side=side.name):
				layout = LayeredLayout(
					ports=lambda vertex: {"y": Port(side)} if vertex is center else None,
					edgePort=lambda vertex, edge: "y" if vertex is center else None
				).Compute(graph)
				port =     layout.GetPlacement(center).Ports["y"]
				bottom =   layout.GetPlacement(center).BoundingBox.MaxY
				segments = [
					(start.Y, min(start.X, end.X), max(start.X, end.X))
					for route in layout.Routes for start, end in zip(route.Points, route.Points[1:])
					if start.Y > bottom and abs(start.Y - end.Y) < 1e-6
				]

				self.assertEqual(
					{(port.Position.X, port.Position.Y)},
					{(route.Start.X, route.Start.Y) for route in layout.Routes}
				)
				self.assertGreater(len(segments), 1)
				for number, (track, low, high) in enumerate(segments):
					for otherTrack, otherLow, otherHigh in segments[number + 1:]:
						self.assertFalse(abs(track - otherTrack) < 1e-6 and min(high, otherHigh) - max(low, otherLow) > 1e-6)

				self.assertEqual(0, sum(len(route.Junctions) for route in layout.Routes))
				if side is PortSide.East:
					self.assertEqual(3, len({route.Points[1].X for route in layout.Routes}))

				for other in others:
					self.assertIsNone(layout.GetPlacement(other).Ports)

	def test_Shared_MergeEdges(self) -> None:
		"""Edges naming one port share its point; with ``mergeEdges=True``, they form a bus: one lane, one track."""
		graph, center, others = fan(3)
		for side in (PortSide.South, PortSide.East):
			with self.subTest(side=side.name):
				layout = LayeredLayout(
					mergeEdges=True,
					ports=lambda vertex: {"y": Port(side)} if vertex is center else None,
					edgePort=lambda vertex, edge: "y" if vertex is center else None
				).Compute(graph)
				port =   layout.GetPlacement(center).Ports["y"]
				bottom = layout.GetPlacement(center).BoundingBox.MaxY
				tracks = [
					start.Y for route in layout.Routes for start, end in zip(route.Points, route.Points[1:])
					if start.Y > bottom and abs(start.Y - end.Y) < 1e-6
				]

				self.assertEqual(
					{(port.Position.X, port.Position.Y)},
					{(route.Start.X, route.Start.Y) for route in layout.Routes}
				)
				self.assertGreater(len(tracks), 1)
				self.assertEqual(1, len(set(tracks)))
				self.assertGreater(sum(len(route.Junctions) for route in layout.Routes), 0)
				if side is PortSide.East:
					self.assertEqual(1, len({route.Points[1].X for route in layout.Routes}))

	def test_Shared_MergeEdges_BothDirections(self) -> None:
		"""With ``mergeEdges=True``, the edges of a port used in both directions share lines only per direction."""
		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		c =     Vertex(vertexID="C", graph=graph)
		d =     Vertex(vertexID="D", graph=graph)
		a.EdgeToVertex(b)["pin"] = "io"
		b.EdgeToVertex(c)["pin"] = "io"
		b.EdgeToVertex(d)["pin"] = "io"
		for side in (PortSide.North, PortSide.East, PortSide.South, PortSide.West):
			for direction in (LayoutDirection.TopToBottom, LayoutDirection.LeftToRight):
				with self.subTest(side=side.name, direction=direction.name):
					layout = LayeredLayout(
						direction=direction,
						mergeEdges=True,
						ports=lambda vertex: {"io": Port(side)} if vertex is b else None,
						edgePort=lambda vertex, edge: "io" if vertex is b else None
					).Compute(graph)
					port = layout.GetPlacement(b).Ports["io"]

					for route in layout.Routes:
						for start, end in zip(route.Points, route.Points[1:]):
							self.assertTrue(abs(start.X - end.X) < 1e-6 or abs(start.Y - end.Y) < 1e-6)

						if route.Edge.Source is b:
							self.assertEqual((port.Position.X, port.Position.Y), (route.Start.X, route.Start.Y))
						else:
							self.assertEqual((port.Position.X, port.Position.Y), (route.End.X, route.End.Y))

	def test_RoutePorts(self) -> None:
		"""A route names the named ports it starts and ends at; other ends and self-loops name none."""
		graph =        Graph()
		a =            Vertex(vertexID="A", graph=graph)
		b =            Vertex(vertexID="B", graph=graph)
		c =            Vertex(vertexID="C", graph=graph)
		ab =           a.EdgeToVertex(b)
		ac =           a.EdgeToVertex(c)
		ba =           b.EdgeToVertex(a)
		aa =           a.EdgeToVertex(a)
		ab["signal"] = "x"
		ac["signal"] = "y"
		ba["signal"] = "x"
		aa["signal"] = "x"
		pins = {
			a: {"x": Port(PortSide.East), "y": Port(PortSide.South)},
			b: {"x": Port(PortSide.West)}
		}
		for mergeEdges in (False, True):
			with self.subTest(mergeEdges=mergeEdges):
				layout = LayeredLayout(
					mergeEdges=mergeEdges,
					ports=pins.get,
					edgePort=lambda vertex, edge: edge["signal"] if edge["signal"] in pins.get(vertex, {}) else None
				).Compute(graph)
				portsA = layout.GetPlacement(a).Ports
				portsB = layout.GetPlacement(b).Ports

				self.assertIs(portsA["x"], layout.GetRoute(ab).SourcePort)
				self.assertIs(portsB["x"], layout.GetRoute(ab).DestinationPort)
				self.assertIs(portsA["y"], layout.GetRoute(ac).SourcePort)
				self.assertIsNone(layout.GetRoute(ac).DestinationPort)
				self.assertIs(portsB["x"], layout.GetRoute(ba).SourcePort)
				self.assertIs(portsA["x"], layout.GetRoute(ba).DestinationPort)
				self.assertIsNone(layout.GetRoute(aa).SourcePort)
				self.assertIsNone(layout.GetRoute(aa).DestinationPort)
				for route in (layout.GetRoute(ab), layout.GetRoute(ac), layout.GetRoute(ba)):
					self.assertEqual((route.SourcePort.Position.X, route.SourcePort.Position.Y), (route.Start.X, route.Start.Y))

	def test_Unconnected(self) -> None:
		"""A named port, which no edge uses, has a position, keeps its order or offset, and makes room on its side."""
		graph, center, others = fan(2)
		solo = Vertex(vertexID="solo", graph=graph)
		used = {others[0]: "a", others[1]: "b"}
		for direction, side, border, length in (
			(LayoutDirection.TopToBottom, PortSide.South, "MaxY", "Width"),
			(LayoutDirection.LeftToRight, PortSide.East,  "MaxX", "Height")
		):
			with self.subTest(direction=direction.name):
				pins = {
					center: {"a": Port(side, order=0), "nc": Port(side, order=1), "b": Port(side, order=2)},
					solo:   {"p": Port(PortSide.West, offset=5)}
				}
				layout = LayeredLayout(
					direction=direction,
					portSpacing=12,
					ports=pins.get,
					edgePort=lambda vertex, edge: used[edge.Destination] if vertex is center else None
				).Compute(graph)
				box =    layout.GetPlacement(center).BoundingBox
				ports =  layout.GetPlacement(center).Ports
				places = [port.Position.X if side is PortSide.South else port.Position.Y for port in ports.values()]

				self.assertEqual(["a", "nc", "b"], list(ports))
				for port in ports.values():
					self.assertIs(side, port.Side)
					self.assertAlmostEqual(getattr(box, border), port.Position.X if side is PortSide.East else port.Position.Y)

				self.assertGreaterEqual(places[1] - places[0], 12 - 1e-6)
				self.assertGreaterEqual(places[2] - places[1], 12 - 1e-6)
				self.assertGreaterEqual(getattr(box, length), 4 * 12 - 1e-6)
				self.assertEqual(
					{(ports[name].Position.X, ports[name].Position.Y) for name in ("a", "b")},
					{(layout.GetRoute(edge).Start.X, layout.GetRoute(edge).Start.Y) for edge in center.IterateOutboundEdges()}
				)

				soloBox =  layout.GetPlacement(solo).BoundingBox
				soloPort = layout.GetPlacement(solo).Ports["p"]
				self.assertIs(PortSide.West, soloPort.Side)
				self.assertAlmostEqual(soloBox.MinX, soloPort.Position.X)
				self.assertAlmostEqual(soloBox.MinY + 5, soloPort.Position.Y)

				del pins[center]["nc"]
				narrower = LayeredLayout(
					direction=direction,
					portSpacing=12,
					ports=pins.get,
					edgePort=lambda vertex, edge: used[edge.Destination] if vertex is center else None
				).Compute(graph)
				self.assertLess(getattr(narrower.GetPlacement(center).BoundingBox, length), getattr(box, length))

	def test_Precedence(self) -> None:
		"""A named port wins over a requested port, which wins over the layout's choice."""
		graph, center, others = fan(3)
		layout = LayeredLayout(
			ports=lambda vertex: {"out": Port(PortSide.East)},
			edgePort=lambda vertex, edge: "out" if vertex is center and edge.Destination is others[0] else None,
			port=lambda vertex, edge: Port(PortSide.West) if vertex is center else None
		).Compute(graph)

		for number, other in enumerate(others):
			route = layout.GetRoute(next(center.IterateOutboundEdges(lambda edge: edge.Destination is other)))
			self.assertIs(PortSide.East if number == 0 else PortSide.West, route.SourceSide)
			self.assertIs(PortSide.North, route.DestinationSide)

		port = layout.GetPlacement(center).Ports["out"]
		self.assertEqual((port.Position.X, port.Position.Y), (layout.Routes[0].Start.X, layout.Routes[0].Start.Y))
		for placement in layout.Placements:
			self.assertEqual(["out"], list(placement.Ports))

	def test_UnknownName(self) -> None:
		graph, center, others = fan(1)

		with self.assertRaises(LayoutError) as context:
			LayeredLayout(
				ports=lambda vertex: {"a": Port(PortSide.South), 2: Port(PortSide.East)},
				edgePort=lambda vertex, edge: "b"
			).Compute(graph)
		self.assertEqual("Edge port function returned an unknown port name.", str(context.exception))
		self.assertListEqual([f"Got name 'b' for vertex {center!r}.", "Known names: 'a', 2."], context.exception.__notes__)

	def test_UnknownName_NoNamedPorts(self) -> None:
		graph, center, others = fan(1)

		with self.assertRaises(LayoutError) as context:
			LayeredLayout(edgePort=lambda vertex, edge: "a").Compute(graph)
		self.assertEqual("Edge port function returned an unknown port name.", str(context.exception))
		self.assertListEqual(
			[f"Got name 'a' for vertex {center!r}.", "Vertex has no named ports."],
			context.exception.__notes__
		)

	def test_PortsFunction_NoMapping(self) -> None:
		graph, center, others = fan(1)

		with self.assertRaises(TypeError) as context:
			LayeredLayout(ports=lambda vertex: [Port(PortSide.West)]).Compute(graph)
		self.assertEqual("Ports function returned no 'Mapping'.", str(context.exception))

	def test_PortsFunction_NoName(self) -> None:
		graph, center, others = fan(1)

		with self.assertRaises(ValueError) as context:
			LayeredLayout(ports=lambda vertex: {None: Port(PortSide.West)}).Compute(graph)
		self.assertEqual("Ports function returned a port named None.", str(context.exception))

	def test_PortsFunction_NoPort(self) -> None:
		graph, center, others = fan(1)

		with self.assertRaises(TypeError) as context:
			LayeredLayout(ports=lambda vertex: {"a": PortSide.West}).Compute(graph)
		self.assertEqual("Ports function returned a port, which is no 'Port'.", str(context.exception))

	def test_EdgePortFunction_NotHashable(self) -> None:
		graph, center, others = fan(1)

		with self.assertRaises(TypeError) as context:
			LayeredLayout(ports=lambda vertex: {"a": Port(PortSide.West)}, edgePort=lambda vertex, edge: ["a"]).Compute(graph)
		self.assertEqual("Edge port function returned a name, which isn't hashable.", str(context.exception))


class PortOrders(Testcase):
	"""Ports of a given order keep it on every side of the box in every direction, wherever their edges lead."""

	@staticmethod
	def _Positions(layout: GraphLayout, block: Vertex, side: PortSide) -> list[Hashable]:
		"""
		Return the names of a block's ports on a side, from the side's first corner: the left or the upper one.

		:param layout: The layout.
		:param block:  The block.
		:param side:   The side.
		:returns:      The names, sorted by the ports' positions.
		"""
		alongX = side is PortSide.North or side is PortSide.South
		ports =  [port for port in layout.GetPlacement(block).Ports.values() if port.Side is side]
		ports.sort(key=lambda port: port.Position.X if alongX else port.Position.Y)

		return [port.Name for port in ports]

	def _CheckLines(self, layout: GraphLayout, merged: bool) -> None:
		"""
		Check that no route runs through a box or over another route, and that no line crosses an arrowhead.

		:param layout: The layout.
		:param merged: If ``True``, routes sharing an end point may share lines.
		"""
		self.assertEqual([], routesThroughBoxes(layout))
		self.assertEqual([], endsOffBorders(layout))
		self.assertEqual([], routeOverlaps(layout, merged))
		self.assertEqual([], crossedArrowheads(layout))

	def test_Unconnected(self) -> None:
		"""Ports without edges are in their order."""
		graph = Graph()
		block = Vertex(vertexID="block", graph=graph)
		pins =  {(side, order): Port(side, order=order) for side in PortSide for order in (2, 0, 3, 1)}
		for direction in LayoutDirection:
			for style in (BoxStyle(), BoxStyle(header=True)):
				layout = LayeredLayout(direction=direction, ports=lambda vertex: pins, defaultBoxStyle=style).Compute(graph)
				for side in PortSide:
					with self.subTest(direction=direction.name, header=style.Header, side=side.name):
						self.assertEqual([(side, order) for order in range(4)], self._Positions(layout, block, side))

	def test_Connected(self) -> None:
		"""Inputs, outputs and unconnected ports on one side are in their order."""
		for kinds in ("ioni", "oino", "nioo", "iion", "ooii"):
			for side in PortSide:
				graph =  Graph()
				block =  Vertex(vertexID="block", graph=graph)
				pins =   {order: Port(side, order=order) for order in range(len(kinds))}
				inputs = [Vertex(vertexID=f"in{number}", graph=graph) for number in range(3)]
				for order, kind in enumerate(kinds):
					if kind == "i":
						edge =        inputs[2 - order % 3].EdgeToVertex(block)
						edge["pin"] = order
					elif kind == "o":
						edge =        block.EdgeToVertex(Vertex(vertexID=f"out{3 - order}", graph=graph))
						edge["pin"] = order

				for direction in LayoutDirection:
					for merged in (False, True):
						for style in (BoxStyle(), BoxStyle(header=True)):
							with self.subTest(
								kinds=kinds, side=side.name, direction=direction.name, merged=merged, header=style.Header
							):
								layout = LayeredLayout(
									direction=direction,
									mergeEdges=merged,
									defaultBoxStyle=style,
									ports=lambda vertex: pins if vertex is block else None,
									edgePort=lambda vertex, edge: edge["pin"] if vertex is block else None
								).Compute(graph)

								self.assertEqual(list(range(len(kinds))), self._Positions(layout, block, side))
								self._CheckLines(layout, merged)

	def test_BorderPorts(self) -> None:
		"""A feedback loop, whose edges from and to the outside end at border ports."""
		for swapped in (False, True):
			graph = Graph()
			add =   Vertex(vertexID="add", graph=graph)
			mul =   Vertex(vertexID="mul", graph=graph)
			pins =  {
				vertex: {
					"a": Port(PortSide.West, order=1 if swapped else 0),
					"b": Port(PortSide.West, order=0 if swapped else 1),
					"q": Port(PortSide.East, order=0)
				} for vertex in (add, mul)
			}
			for source, destination, pin in (
				(Vertex(vertexID="x", graph=graph),    add,                                 "a"),
				(add,                                  mul,                                 "a"),
				(Vertex(vertexID="coef", graph=graph), mul,                                 "b"),
				(mul,                                  add,                                 "b"),
				(mul,                                  Vertex(vertexID="y", graph=graph),   None)
			):
				source.EdgeToVertex(destination)["pin"] = pin

			for direction in LayoutDirection:
				for merged in (False, True):
					with self.subTest(swapped=swapped, direction=direction.name, merged=merged):
						layout = LayeredLayout(
							direction=direction,
							mergeEdges=merged,
							borderPorts=True,
							ports=pins.get,
							edgePort=lambda vertex, edge: "q" if vertex is edge.Source else edge["pin"]
						).Compute(graph, (add, mul))

						for block in (add, mul):
							self.assertEqual(
								["b", "a"] if swapped else ["a", "b"], self._Positions(layout, block, PortSide.West)
							)

						self.assertEqual([], routesThroughBoxes(layout))
						self.assertEqual([], endsOffBorders(layout))

	def test_PortFunction(self) -> None:
		"""Ports of the port function: an input and an output on one side, the second one in front of the first one."""
		graph =    Graph()
		block =    Vertex(vertexID="block", graph=graph)
		inbound =  Vertex(vertexID="in", graph=graph).EdgeToVertex(block)
		outbound = block.EdgeToVertex(Vertex(vertexID="out", graph=graph))
		for first, second in ((inbound, outbound), (outbound, inbound)):
			for side in PortSide:
				for direction in LayoutDirection:
					with self.subTest(first=first.Source.ID, side=side.name, direction=direction.name):
						layout = LayeredLayout(
							direction=direction,
							port=lambda vertex, edge: Port(side, order=0 if edge is first else 1) if vertex is block else None
						).Compute(graph)
						points = [
							layout.GetRoute(edge).End if edge is inbound else layout.GetRoute(edge).Start
							for edge in (first, second)
						]

						if side is PortSide.North or side is PortSide.South:
							self.assertLess(points[0].X, points[1].X)
						else:
							self.assertLess(points[0].Y, points[1].Y)

						self._CheckLines(layout, False)

	def test_SomeOrders(self) -> None:
		"""Ports, whose order the layout chooses, stay beside the ports of a given order."""
		graph = Graph()
		block = Vertex(vertexID="block", graph=graph)
		pins =  {
			"out":  Port(PortSide.West, order=0),
			"in":   Port(PortSide.West, order=1),
			"free": Port(PortSide.West)
		}
		Vertex(vertexID="A", graph=graph).EdgeToVertex(block)["pin"] = "in"
		Vertex(vertexID="B", graph=graph).EdgeToVertex(block)["pin"] = "free"
		block.EdgeToVertex(Vertex(vertexID="C", graph=graph))["pin"] = "out"
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction,
					ports=lambda vertex: pins if vertex is block else None,
					edgePort=lambda vertex, edge: edge["pin"] if vertex is block else None
				).Compute(graph)
				names =  self._Positions(layout, block, PortSide.West)

				self.assertEqual(["in", "out", "free"], sorted(names, key=("in", "out", "free").index))
				self.assertLess(names.index("out"), names.index("in"))
				self._CheckLines(layout, False)


class Lanes(Testcase):
	"""The way of the lines around a box, which end at ports of a given order or offset: the fewest crossings."""

	def test_Feedback(self) -> None:
		"""A register's feedback leads around the next state logic on the side without the logic's input."""
		graph =    Graph()
		register = Vertex(vertexID="register", graph=graph)
		logic =    Vertex(vertexID="next", graph=graph)
		decoder =  Vertex(vertexID="decoder", graph=graph)
		pins =     {
			register: {
				"d":   Port(PortSide.West, order=0),
				"clk": Port(PortSide.West, order=1),
				"q":   Port(PortSide.East, order=0)
			},
			logic:    {"a": Port(PortSide.West, order=0), "sum": Port(PortSide.East, order=0)},
			decoder:  {"q": Port(PortSide.West, order=0)}
		}
		for source, output, destination, inputPin in (
			(Vertex(vertexID="clock", graph=graph), None,  register, "clk"),
			(register,                              "q",   logic,    "a"),
			(logic,                                 "sum", register, "d"),
			(register,                              "q",   decoder,  "q")
		):
			source.EdgeToVertex(destination)["pins"] = (output, inputPin)

		for merged in (False, True):
			with self.subTest(merged=merged):
				layout = LayeredLayout(
					direction=LayoutDirection.LeftToRight,
					mergeEdges=merged,
					ports=pins.get,
					edgePort=lambda vertex, edge: edge["pins"][0 if vertex is edge.Source else 1]
				).Compute(graph)

				self.assertEqual(0, crossings(layout))
				self.assertEqual([], routesThroughBoxes(layout))
				self.assertEqual([], routeOverlaps(layout, True))

	def test_FreePorts(self) -> None:
		"""Ports, whose order the layout chooses, lead around the box on the side of their other ends."""
		graph, center, others = fan(5)
		layout = LayeredLayout(port=lambda vertex, edge: Port(PortSide.North) if vertex is center else None).Compute(graph)
		box =    layout.GetPlacement(center).BoundingBox
		for edge, isWest in zip(center.IterateOutboundEdges(), (True, True, False, False, False)):
			with self.subTest(destination=edge.Destination.ID):
				lane = layout.GetRoute(edge).Points[2].X

				self.assertTrue(lane < box.MinX if isWest else lane > box.MaxX)

	def test_Split(self) -> None:
		"""The split has the fewest crossings of all splits of the lines and of the given lanes, and is the shortest one."""
		generator = Random(4711)
		for _ in range(200):
			count =   generator.randint(1, 6)
			targets = []
			costs =   []
			for _ in range(count):
				low = generator.randint(0, 5)
				targets.append((low, low + generator.choice((0, 0, 0, 2))))
				costs.append((generator.randint(-2, 2), generator.randint(-9, 9)))

			isWest =  [generator.random() < 0.5 for _ in range(count)]
			ratings = {}
			for split in (None, *range(count + 1)):
				lanes = isWest if split is None else [number < split for number in range(count)]
				walk =  [number for number in reversed(range(count)) if lanes[number]]
				walk += [number for number in reversed(range(count)) if not lanes[number]]
				ratings[split] = (
					sum(1 for n, first in enumerate(walk) for second in walk[n + 1:] if targets[first][1] > targets[second][0]) +
					sum(1 for n in range(count) for later in range(n + 1, count) if not lanes[n] and lanes[later]) +
					sum(costs[number][0] for number in range(count) if lanes[number]),
					sum(costs[number][1] for number in range(count) if lanes[number])
				)

			split = LayeredLayout._SplitLanes(targets, costs, isWest)
			with self.subTest(targets=targets, costs=costs, isWest=isWest):
				self.assertEqual(min(ratings.values()), ratings[split])
				if ratings[None] == min(ratings.values()):
					self.assertIsNone(split)


class Merging(Testcase):
	def test_MergeEdges(self) -> None:
		self.assertTrue(LayeredLayout(mergeEdges=True).MergeEdges)

	def test_ParallelEdges(self) -> None:
		graph =  Graph()
		a =      Vertex(vertexID="A", graph=graph)
		b =      Vertex(vertexID="B", graph=graph)
		first =  a.EdgeToVertex(b)
		second = a.EdgeToVertex(b)

		layout = LayeredLayout(mergeEdges=True).Compute(graph)

		self.assertEqual(
			[(point.X, point.Y) for point in layout.GetRoute(first).Points],
			[(point.X, point.Y) for point in layout.GetRoute(second).Points]
		)

	def test_Bus(self) -> None:
		graph, center, others = fan(3)
		merged =   LayeredLayout(mergeEdges=True).Compute(graph)
		separate = LayeredLayout().Compute(graph)

		self.assertEqual(1, len({(route.Start.X, route.Start.Y) for route in merged.Routes}))
		self.assertEqual(3, len({(route.Start.X, route.Start.Y) for route in separate.Routes}))
		self.assertGreater(sum(len(route.Junctions) for route in merged.Routes), 0)
		self.assertEqual(0, sum(len(route.Junctions) for route in separate.Routes))
		for route in merged.Routes:
			for junction in route.Junctions:
				self.assertTrue(any(
					min(start.X, end.X) - 1e-6 <= junction.X <= max(start.X, end.X) + 1e-6 and
					min(start.Y, end.Y) - 1e-6 <= junction.Y <= max(start.Y, end.Y) + 1e-6
					for start, end in zip(route.Points, route.Points[1:])
				))

	def test_Junctions_RoundingError(self) -> None:
		"""Two lines at the same place are one place, also if their coordinates differ by a rounding error."""
		layout = LayeredLayout(mergeEdges=True)
		for upper, lower in (
			(209.0,              209.0),
			(209.00000000000003, 209.00000000000006),
			(209.00000000000006, 209.00000000000003)
		):
			with self.subTest(upper=upper, lower=lower):
				_, junctions, _, _ = layout._AssignChannels(
					[[0, 2], [1, 2]], [0.0] * 4, ["a", "c", "b", "c"], [0, 0, 1], [upper, 493.6, lower], 1
				)

				self.assertListEqual([[[209.0]], [[209.0]]], [
					[[round(coordinate, 6) for coordinate in channel] for channel in chain] for chain in junctions
				])

	def test_RequestedPort_Cycle(self) -> None:
		"""
		An edge closing a cycle leads around the box to a port, another edge enters it straight from the previous rank: they
		share the port, but not the line.
		"""
		graph =   Graph()
		a, b, c = (Vertex(vertexID=name, graph=graph) for name in "abc")
		a.EdgeToVertex(b)
		b.EdgeToVertex(a)
		c.EdgeToVertex(a)

		for direction in LayoutDirection:
			with self.subTest(direction=direction):
				sides =  (PortSide.West, PortSide.North) if direction.IsHorizontal else (PortSide.North, PortSide.East)
				layout = LayeredLayout(
					direction=direction, mergeEdges=True,
					port=lambda vertex, edge: Port(sides[0] if vertex is edge.Destination else sides[1])
				).Compute(graph)

				self.assertEqual(1, len({(route.End.X, route.End.Y) for route in layout.Routes if route.Edge.Destination is a}))
				self.assertEqual([], routesThroughBoxes(layout))
				for route in layout.Routes:
					for start, end in zip(route.Points, route.Points[1:]):
						self.assertTrue(abs(start.X - end.X) < 1e-6 or abs(start.Y - end.Y) < 1e-6, f"{start} -> {end}")

	def test_FanIn(self) -> None:
		graph, center, others = fan(4, outbound=False)
		layout = LayeredLayout(mergeEdges=True).Compute(graph)

		self.assertEqual(1, len({(route.End.X, route.End.Y) for route in layout.Routes}))

	def test_Bus_Dogleg(self) -> None:
		"""Buses, whose vertical lines mirror each other in a channel, don't overlap: one changes its track on a dogleg."""
		graph = completeBipartite(3, 3)
		for direction in LayoutDirection:
			for routing in EdgeRouting:
				with self.subTest(direction=direction.name, routing=routing.name):
					layout = LayeredLayout(direction=direction, edgeRouting=routing, mergeEdges=True).Compute(graph)
					again =  LayeredLayout(direction=direction, edgeRouting=routing, mergeEdges=True).Compute(graph)

					self.assertEqual([], routeOverlaps(layout, True))
					self.assertEqual([], junctionsOffRoutes(layout))
					self.assertEqual(
						[[(point.X, point.Y) for point in route.Points] for route in layout.Routes],
						[[(point.X, point.Y) for point in route.Points] for route in again.Routes]
					)
					self.assertEqual(
						[[(point.X, point.Y) for point in route.Junctions] for route in layout.Routes],
						[[(point.X, point.Y) for point in route.Junctions] for route in again.Routes]
					)
					if routing is EdgeRouting.Orthogonal:
						self.assertGreater(sum(len(route.Junctions) for route in layout.Routes), 0)
						self.assertTrue(any(len(route.Points) == 6 for route in layout.Routes))
						for route in layout.Routes:
							points = route.Points
							for start, end in zip(points, points[1:]):
								self.assertTrue(abs(start.X - end.X) < 1e-6 or abs(start.Y - end.Y) < 1e-6, repr(route))



class ChannelHeights(Testcase):
	def _Gap(self, **settings) -> float:
		graph = Graph()
		upper = Vertex(vertexID="upper", graph=graph)
		lower = Vertex(vertexID="lower", graph=graph)
		upper.EdgeToVertex(lower)
		layout = LayeredLayout(direction=LayoutDirection.TopToBottom, rankSpacing=100, **settings).Compute(graph)

		return layout.GetPlacement(lower).BoundingBox.MinY - layout.GetPlacement(upper).BoundingBox.MaxY

	def test_Orthogonal_Shrinks(self) -> None:
		"""An orthogonal channel without tracks is ``2 * channelMargin + arrowLength`` high, whatever the rank spacing."""
		self.assertEqual(2 * 7 + 8, self._Gap())
		self.assertEqual(24, self._Gap(channelMargin=8))

	def test_Orthogonal_ArrowLength(self) -> None:
		"""Only the side of a channel, where an edge enters a box, reserves the room of an arrowhead."""
		self.assertEqual(2 * 7 + 3, self._Gap(arrowLength=3))
		self.assertEqual(8 + 3, self._Gap(channelMargin=4, arrowLength=3))

	def test_Orthogonal_Directions(self) -> None:
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				graph = Graph()
				upper = Vertex(vertexID="upper", graph=graph)
				lower = Vertex(vertexID="lower", graph=graph)
				upper.EdgeToVertex(lower)
				layout = LayeredLayout(direction=direction, channelMargin=8, arrowLength=5).Compute(graph)
				first =  layout.GetPlacement(upper).BoundingBox
				second = layout.GetPlacement(lower).BoundingBox
				if direction.IsHorizontal:
					gap = max(second.MinX - first.MaxX, first.MinX - second.MaxX)
				else:
					gap = max(second.MinY - first.MaxY, first.MinY - second.MaxY)

				self.assertEqual(2 * 8 + 5, gap)

	def test_Orthogonal_Reversed(self) -> None:
		"""A reversed edge enters its box from the channel's upper side, which reserves the room of an arrowhead too."""
		graph = Graph()
		upper = Vertex(vertexID="upper", graph=graph)
		lower = Vertex(vertexID="lower", graph=graph)
		upper.EdgeToVertex(lower)
		back =   lower.EdgeToVertex(upper)
		layout = LayeredLayout(channelMargin=8, arrowLength=5).Compute(graph)
		first =  layout.GetPlacement(upper).BoundingBox
		second = layout.GetPlacement(lower).BoundingBox
		tracks = {round(point.Y, 6) for route in layout.Routes for point in route.Points[1:-1]}

		self.assertTrue(layout.GetRoute(back).IsReversed)
		self.assertEqual(5 + 2 * 8 + max(len(tracks) - 1, 0) * 10 + 5, second.MinY - first.MaxY)

	def test_Polyline_RankSpacing(self) -> None:
		"""Polyline routes have no tracks: the ranks are the rank spacing apart."""
		self.assertEqual(100, self._Gap(edgeRouting=EdgeRouting.Polyline))


class Arrowheads(Testcase):
	def test_NoLineCrossesAnArrowhead(self) -> None:
		"""With a channel margin as small as an arrowhead, no line touches or crosses an arrowhead, in all directions."""
		graph = randomGraph(60, 60, 8)
		for direction in LayoutDirection:
			for mergeEdges in (False, True):
				with self.subTest(direction=direction.name, mergeEdges=mergeEdges):
					layout = LayeredLayout(
						direction=direction, channelMargin=8, arrowLength=8, mergeEdges=mergeEdges
					).Compute(graph)

					self.assertEqual([], crossedArrowheads(layout))

	def test_NoLineCrossesAnArrowhead_Ports(self) -> None:
		"""Edges entering and leaving their boxes on every side, around a box too, touch or cross no arrowhead."""
		graph =  randomGraph(40, 40, 12)
		sides =  (PortSide.North, PortSide.East, PortSide.South, PortSide.West)
		layout = LayeredLayout(
			channelMargin=8,
			arrowLength=8,
			port=lambda vertex, edge: Port(
				sides[(int(vertex.ID[1:]) + int(edge.Source.ID[1:]) + 2 * int(edge.Destination.ID[1:])) % 4]
			)
		).Compute(graph)

		self.assertEqual(set(sides), {route.DestinationSide for route in layout.Routes})
		self.assertTrue(any(route.IsReversed for route in layout.Routes))
		self.assertEqual([], crossedArrowheads(layout))

	def _Lanes(self, arrowLength: float) -> list[float]:
		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		c =     Vertex(vertexID="C", graph=graph)
		a.EdgeToVertex(b)
		a.EdgeToVertex(c)
		b.EdgeToVertex(c)
		layout = LayeredLayout(
			arrowLength=arrowLength,
			port=lambda vertex, edge: Port(PortSide.East) if vertex is c else None
		).Compute(graph)
		box =    layout.GetPlacement(c).BoundingBox

		return sorted(route.Points[-2].X - box.MaxX for route in layout.Routes if route.Edge.Destination is c)

	def test_Lanes(self) -> None:
		"""An arrowhead longer than the edge spacing fits between a box and its innermost lane."""
		self.assertEqual([14, 24], self._Lanes(14))

	def test_Lanes_Default(self) -> None:
		"""An arrowhead shorter than the edge spacing leaves the lanes where the edge spacing puts them."""
		self.assertEqual([10, 20], self._Lanes(8))

	def _SelfLoops(self, arrowLength: float) -> list[float]:
		graph =  Graph()
		vertex = Vertex(vertexID="A", graph=graph)
		vertex.EdgeToVertex(vertex)
		vertex.EdgeToVertex(vertex)
		layout = LayeredLayout(arrowLength=arrowLength).Compute(graph)
		box =    layout.GetPlacement(vertex).BoundingBox

		return sorted(route.BoundingBox.MaxX - box.MaxX for route in layout.Routes)

	def test_SelfLoops(self) -> None:
		"""An arrowhead longer than the edge spacing fits between a box and its innermost self-loop."""
		self.assertEqual([14, 24], self._SelfLoops(14))

	def test_SelfLoops_Default(self) -> None:
		"""An arrowhead shorter than the edge spacing leaves the self-loops where the edge spacing puts them."""
		self.assertEqual([10, 20], self._SelfLoops(8))

	def _PolylineGap(self, arrowLength: float) -> float:
		graph = Graph()
		upper = Vertex(vertexID="upper", graph=graph)
		lower = Vertex(vertexID="lower", graph=graph)
		upper.EdgeToVertex(lower)
		layout = LayeredLayout(edgeRouting=EdgeRouting.Polyline, rankSpacing=5, arrowLength=arrowLength).Compute(graph)

		return layout.GetPlacement(lower).BoundingBox.MinY - layout.GetPlacement(upper).BoundingBox.MaxY

	def test_Polyline(self) -> None:
		"""Polyline ranks are at least an arrowhead apart."""
		self.assertEqual(14, self._PolylineGap(14))

	def test_Polyline_Default(self) -> None:
		"""An arrowhead shorter than the rank spacing leaves the ranks the rank spacing apart."""
		self.assertEqual(5, self._PolylineGap(4))


class SelfLoops(Testcase):
	"""Self-loops at a requested port."""

	@staticmethod
	def _Layout(ports: Iterable[Port], **settings: Any) -> GraphLayout:
		graph =  Graph()
		vertex = Vertex(vertexID="A", graph=graph)
		loops =  {vertex.EdgeToVertex(vertex): port for port in ports}

		return LayeredLayout(port=lambda vertex, edge: loops[edge], **settings).Compute(graph)

	def test_Side(self) -> None:
		"""A self-loop is on the requested side, if the side faces along the rank."""
		for direction in LayoutDirection:
			sides = (PortSide.North, PortSide.South) if direction.IsHorizontal else (PortSide.West, PortSide.East)
			for side in sides:
				with self.subTest(direction=direction.name, side=side.name):
					layout = self._Layout([Port(side)], direction=direction)
					route =  layout.Routes[0]
					box =    layout.Placements[0].BoundingBox

					self.assertIs(side, route.SourceSide)
					self.assertIs(side, route.DestinationSide)
					self.assertEqual([], routesThroughBoxes(layout))
					if side is PortSide.West:
						self.assertEqual([box.MinX, box.MinX], [route.Start.X, route.End.X])
						self.assertEqual(box.MinX - 10, route.BoundingBox.MinX)
					elif side is PortSide.East:
						self.assertEqual([box.MaxX, box.MaxX], [route.Start.X, route.End.X])
						self.assertEqual(box.MaxX + 10, route.BoundingBox.MaxX)
					elif side is PortSide.North:
						self.assertEqual([box.MinY, box.MinY], [route.Start.Y, route.End.Y])
						self.assertEqual(box.MinY - 10, route.BoundingBox.MinY)
					else:
						self.assertEqual([box.MaxY, box.MaxY], [route.Start.Y, route.End.Y])
						self.assertEqual(box.MaxY + 10, route.BoundingBox.MaxY)

	def test_Side_FacingRanks(self) -> None:
		"""A self-loop requested on a side facing another rank stays on the default side."""
		for side in (PortSide.North, PortSide.South):
			with self.subTest(side=side.name):
				self.assertIs(PortSide.East, self._Layout([Port(side, offset=4)]).Routes[0].SourceSide)

	def test_Offset(self) -> None:
		"""A self-loop's ends are around the requested offset, the port spacing apart."""
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				side =   PortSide.South if direction.IsHorizontal else PortSide.East
				size =   Size2D(100, 100)
				layout = self._Layout([Port(side, offset=30)], direction=direction, size=lambda vertex: size, portSpacing=8)
				route =  layout.Routes[0]
				box =    layout.Placements[0].BoundingBox

				if direction.IsHorizontal:
					positions = [route.Start.X - box.MinX, route.End.X - box.MinX]
				else:
					positions = [route.Start.Y - box.MinY, route.End.Y - box.MinY]

				self.assertEqual([26, 34], sorted(positions))

	def test_Offset_Header(self) -> None:
		"""The offset counts from the separator of the header row."""
		layout =    self._Layout([Port(PortSide.West, offset=20)], boxStyle=lambda vertex: BoxStyle(header=True))
		route =     layout.Routes[0]
		placement = layout.Placements[0]

		self.assertAlmostEqual(
			placement.BoundingBox.MinY + placement.Header + 20, (route.Start.Y + route.End.Y) / 2
		)

	def test_Offset_Corner(self) -> None:
		"""At a corner, a self-loop is moved onto the side; beyond the side, the box grows."""
		layout =      self._Layout([Port(PortSide.East, offset=0), Port(PortSide.East, offset=95)])
		first, last = layout.Routes
		box =         layout.Placements[0].BoundingBox

		self.assertEqual([0, 10], [first.Start.Y - box.MinY, first.End.Y - box.MinY])
		self.assertEqual([90, 100], [last.Start.Y - box.MinY, last.End.Y - box.MinY])
		self.assertEqual(100, box.MaxY - box.MinY)

	def test_Offset_Distances(self) -> None:
		"""Self-loops at different heights are equally far from the box; at the same height, they are nested."""
		size =   Size2D(100, 100)
		layout = self._Layout(
			[Port(PortSide.East, offset=offset) for offset in (30, 30, 70)], size=lambda vertex: size
		)
		box =    layout.Placements[0].BoundingBox

		self.assertEqual([10, 20, 10], [route.BoundingBox.MaxX - box.MaxX for route in layout.Routes])
		self.assertEqual([10, 20, 10], [route.End.Y - route.Start.Y for route in layout.Routes])

	def test_Offset_PortSpacing(self) -> None:
		"""Without a port spacing, the ends are the edge spacing apart."""
		route = self._Layout([Port(PortSide.East, offset=9)], portSpacing=0, edgeSpacing=6).Routes[0]

		self.assertEqual(6, route.End.Y - route.Start.Y)

	def test_Labels(self) -> None:
		"""The labels are beside their self-loops on both sides, inside the next self-loop."""
		for side in (PortSide.West, PortSide.East):
			with self.subTest(side=side.name):
				layout = self._Layout([Port(side, offset=30)] * 2, edgeLabel=lambda edge: "two\nlines")
				box =    layout.Placements[0].BoundingBox

				inner, outer = layout.Routes

				label = inner.Labels[0].BoundingBox

				self.assertEqual([], labelOverlaps(layout))
				self.assertLess(outer.Start.Y, label.MinY)
				self.assertGreater(outer.End.Y, label.MaxY)
				if side is PortSide.West:
					self.assertLess(outer.BoundingBox.MinX, label.MinX)
					self.assertLess(label.MaxX, inner.BoundingBox.MinX)
				else:
					self.assertGreater(outer.BoundingBox.MaxX, label.MaxX)
					self.assertGreater(label.MinX, inner.BoundingBox.MaxX)

				self.assertLessEqual(box.MinY, outer.Start.Y)
				self.assertGreaterEqual(box.MaxY, outer.End.Y)

	def test_NamedPort(self) -> None:
		"""A self-loop is around the named port, which the edge port function names."""
		graph =  Graph()
		vertex = Vertex(vertexID="A", graph=graph)
		vertex.EdgeToVertex(vertex)
		pins =   {name: Port(PortSide.West, order=order) for order, name in enumerate(("d", "en", "clk"))}
		layout = LayeredLayout(ports=lambda vertex: pins, edgePort=lambda vertex, edge: "en").Compute(graph)
		route =  layout.Routes[0]

		self.assertIs(PortSide.West, route.SourceSide)
		self.assertIsNone(route.SourcePort)
		self.assertAlmostEqual(
			layout.Placements[0].Ports["en"].Position.Y, (route.Start.Y + route.End.Y) / 2
		)

	def test_Lane(self) -> None:
		"""A lane beside the box leads around the self-loops of its side."""
		graph = Graph()
		upper = Vertex(vertexID="upper", graph=graph)
		lower = Vertex(vertexID="lower", graph=graph)
		edge =  upper.EdgeToVertex(lower)
		loop =  upper.EdgeToVertex(upper)
		size =  Size2D(60, 60)
		ports = {edge: Port(PortSide.West, offset=10), loop: Port(PortSide.West, offset=40)}

		layout = LayeredLayout(
			size=lambda vertex: size, port=lambda vertex, edge: ports[edge] if vertex is upper else None
		).Compute(graph)

		self.assertLess(layout.GetRoute(edge).BoundingBox.MinX, layout.GetRoute(loop).BoundingBox.MinX)
		self.assertEqual([], routesThroughBoxes(layout))


class PortMarkers(Testcase):
	"""The room for the markers outside at the ports."""

	def _AssertRoom(self, layout: GraphLayout, length: float) -> None:
		"""Assert, that no other line passes the first and last part of each route, as long as a marker."""
		outwards = {PortSide.North: (0, -1), PortSide.East: (1, 0), PortSide.South: (0, 1), PortSide.West: (-1, 0)}
		for route in layout.Routes:
			for side, end, neighbour in (
				(route.SourceSide,      route.Points[0],  route.Points[1]),
				(route.DestinationSide, route.Points[-1], route.Points[-2])
			):
				x, y = outwards[side]

				self.assertGreaterEqual((neighbour.X - end.X) * x + (neighbour.Y - end.Y) * y, length - 1e-6)

	def test_Directions(self) -> None:
		"""Each edge leaves and enters a box in the direction of its port for the length of a marker."""
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				graph = randomGraph(20, 20, 4)
				first = next(graph.IterateVertices())
				first.EdgeToVertex(first)
				layout = LayeredLayout(direction=direction, portMarkerLength=12).Compute(graph)

				self._AssertRoom(layout, 12)
				self.assertEqual([], routesThroughBoxes(layout))

	def test_Sides(self) -> None:
		"""Also a line around a box, and in a lane beside it, starts with the room of a marker."""
		for side in PortSide:
			with self.subTest(side=side.name):
				graph =  Graph()
				source = Vertex(vertexID="A", graph=graph)
				source.EdgeToVertex(Vertex(vertexID="B", graph=graph))
				layout = LayeredLayout(
					portMarkerLength=12, port=lambda vertex, edge: Port(side) if vertex is source else None
				).Compute(graph)

				self.assertIs(side, layout.Routes[0].SourceSide)
				self._AssertRoom(layout, 12)
				self.assertEqual([], routesThroughBoxes(layout))

	def test_Channel(self) -> None:
		"""The boxes of two ranks are farther apart by a marker on both sides."""
		gaps = []
		for length in (0, 12):
			graph = Graph()
			Vertex(vertexID="A", graph=graph).EdgeToVertex(Vertex(vertexID="B", graph=graph))
			first, second = [
				placement.BoundingBox for placement in LayeredLayout(portMarkerLength=length).Compute(graph).Placements
			]
			gaps.append(second.MinY - first.MaxY)

		self.assertEqual(24, gaps[1] - gaps[0])


class Tracks(Testcase):
	def test_Disjoint(self) -> None:
		tracks, count, doglegs = LayeredLayout._AssignTracks([(0, 10, (0, ), (10, )), (20, 30, (20, ), (30, ))], 1)

		self.assertEqual([0, 0], tracks)
		self.assertEqual(1, count)
		self.assertEqual([None, None], doglegs)

	def test_Straight(self) -> None:
		tracks, count, doglegs = LayeredLayout._AssignTracks([(5, 5, (5, ), (5, ))], 1)

		self.assertEqual([-1], tracks)
		self.assertEqual(0, count)

	def test_FewerCrossings(self) -> None:
		"""Of two lines both stepping right, the one further right is put above the other: no crossing."""
		tracks, count, doglegs = LayeredLayout._AssignTracks([(0, 10, (0, ), (10, )), (5, 15, (5, ), (15, ))], 1)

		self.assertEqual([1, 0], tracks)
		self.assertEqual(2, count)

	def test_NoOverlappingVerticals(self) -> None:
		"""A line going down where another one comes from above is put below it."""
		tracks, count, doglegs = LayeredLayout._AssignTracks([(0, 10, (0, ), (10, )), (10, 20, (10, ), (20, ))], 1)

		self.assertEqual([1, 0], tracks)

	def test_NoCloseVerticals(self) -> None:
		"""A line going down close beside where another one comes from above is put below it."""
		tracks, count, doglegs = LayeredLayout._AssignTracks([(10, 25, (25, ), (10, )), (11, 40, (11, ), (40, ))], 5)

		self.assertEqual([1, 0], tracks)

	def test_Cycle(self) -> None:
		nets = [(number, number + 25, (number, ), (number + 25, )) for number in range(0, 30, 5)]
		tracks, count, doglegs = LayeredLayout._AssignTracks(nets, 1)

		for first in range(len(nets)):
			for second in range(first + 1, len(nets)):
				if nets[first][0] <= nets[second][1] and nets[second][0] <= nets[first][1]:
					self.assertNotEqual(tracks[first], tracks[second])

	def test_Dogleg(self) -> None:
		"""Two lines, whose vertical lines mirror each other, overlap in either order: one gets a dogleg."""
		tracks, count, doglegs = LayeredLayout._AssignTracks([(0, 40, (0, ), (40, )), (0, 40, (40, ), (0, ))], 5)

		self.assertEqual([0, 1], tracks)
		self.assertEqual(3, count)
		self.assertEqual([(20.0, 2), None], doglegs)

	def test_Dogleg_Bus(self) -> None:
		"""Two buses, whose vertical lines mirror each other: one is split, its part from its port above the other."""
		tracks, count, doglegs = LayeredLayout._AssignTracks([(0, 40, (0, ), (30, 40)), (0, 40, (40, ), (0, 10))], 5)

		self.assertEqual([0, 1], tracks)
		self.assertEqual(3, count)
		self.assertEqual([(20.0, 2), None], doglegs)

	def test_Dogleg_Bus_OneRoute(self) -> None:
		"""Of a bus and a route, whose vertical lines mirror each other, the route gets the dogleg."""
		tracks, count, doglegs = LayeredLayout._AssignTracks([(0, 40, (0, ), (30, 40)), (0, 40, (40, ), (0, ))], 5)

		self.assertEqual([1, 0], tracks)
		self.assertEqual(3, count)
		self.assertEqual([None, (15.0, 2)], doglegs)

	def test_Dogleg_Bus_SideBySide(self) -> None:
		"""A bus is split in the gap, where its two parts run side by side the shortest, not in the widest gap."""
		tracks, count, doglegs = LayeredLayout._AssignTracks([(0, 60, (20, ), (0, 60)), (0, 60, (0, 60), (20, ))], 5)

		self.assertEqual([1, 0], tracks)
		self.assertEqual(3, count)
		self.assertEqual([None, (10.0, 2)], doglegs)

	def test_Dogleg_NoRoom(self) -> None:
		"""Without a gap twice the distance 'near' wide between the vertical lines, no dogleg is added."""
		tracks, count, doglegs = LayeredLayout._AssignTracks([(0, 8, (0, ), (8, )), (0, 8, (8, ), (0, ))], 5)

		self.assertEqual(2, count)
		self.assertEqual([None, None], doglegs)
