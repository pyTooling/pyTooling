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

from pyTooling.Graph                import Graph, Vertex
from pyTooling.Graph.Layout         import LayoutDirection, LayoutError, PortSide, Port, GraphLayout
from pyTooling.Graph.Layout.Layered import EdgeRouting, LayeredLayout
from pyTooling.Testing              import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def randomGraph(count: int, extraEdges: int, backEdges: int, seed: int = 4711) -> Graph:
	"""
	Return a connected random graph: a random tree, plus forward edges and edges closing cycles.

	:param count:      Number of vertices.
	:param extraEdges: Number of tries to add a forward edge.
	:param backEdges:  Number of tries to add an edge closing a cycle.
	:param seed:       Seed of the random numbers.
	:returns:          The graph.
	"""
	random =   Random(seed)
	graph =    Graph()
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


def throughBoxes(layout: GraphLayout) -> list[str]:
	"""
	Return the routes, which have a line through the inside of a box.

	:param layout: The layout.
	:returns:      Descriptions of the offending routes.
	"""
	found = []
	boxes = [placement.BoundingBox for placement in layout.Placements]
	for route in layout.Routes:
		points = route.Points
		for start, end in zip(points, points[1:]):
			for box in boxes:
				if (
					min(start.X, end.X) < box.MaxX - 1e-6 and max(start.X, end.X) > box.MinX + 1e-6 and
					min(start.Y, end.Y) < box.MaxY - 1e-6 and max(start.Y, end.Y) > box.MinY + 1e-6
				):
					found.append(f"{route!r} through {box!r}")

	return found


def overlaps(layout: GraphLayout) -> list[str]:
	"""
	Return the pairs of routes, which share a part of a line.

	:param layout: The layout.
	:returns:      Descriptions of the overlapping pairs.
	"""
	lines = []
	for route in layout.Routes:
		points = route.Points
		for start, end in zip(points, points[1:]):
			lines.append((route, start.X, start.Y, end.X, end.Y))

	found = []
	for number, (route, x1, y1, x2, y2) in enumerate(lines):
		for other, x3, y3, x4, y4 in lines[number + 1:]:
			if other is route:
				continue

			if abs(y1 - y2) < 1e-6 and abs(y3 - y4) < 1e-6 and abs(y1 - y3) < 1e-6:
				if min(max(x1, x2), max(x3, x4)) - max(min(x1, x2), min(x3, x4)) > 1e-6:
					found.append(f"{route!r} and {other!r} at y={y1}")
			elif abs(x1 - x2) < 1e-6 and abs(x3 - x4) < 1e-6 and abs(x1 - x3) < 1e-6:
				if min(max(y1, y2), max(y3, y4)) - max(min(y1, y2), min(y3, y4)) > 1e-6:
					found.append(f"{route!r} and {other!r} at x={x1}")

	return found


def fan(count: int, outbound: bool = True) -> tuple[Graph, Vertex, list[Vertex]]:
	"""
	Return a vertex with edges to (or from) a number of other vertices.

	:param count:    Number of other vertices.
	:param outbound: If ``True``, the edges leave the vertex, else they enter it.
	:returns:        The graph, the vertex and the other vertices.
	"""
	graph =  Graph()
	center = Vertex(vertexID="c", graph=graph)
	others = [Vertex(vertexID=f"v{number}", graph=graph) for number in range(count)]
	for other in others:
		if outbound:
			center.EdgeToVertex(other)
		else:
			other.EdgeToVertex(center)

	return graph, center, others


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
				self.assertEqual([], throughBoxes(LayeredLayout(direction=direction).Compute(graph)))

	def test_NoOverlap(self) -> None:
		graph = randomGraph(60, 60, 8)
		self.assertEqual([], overlaps(LayeredLayout().Compute(graph)))

	def test_ChannelGrows(self) -> None:
		graph, center, others = fan(12)
		layout = LayeredLayout(rankSpacing=5, channelMargin=10, edgeSpacing=4).Compute(graph)
		upper =  layout.GetPlacement(center).BoundingBox
		lower =  layout.GetPlacement(others[0]).BoundingBox
		tracks = {round(point.Y, 6) for route in layout.Routes for point in route.Points[1:-1]}

		self.assertGreater(len(tracks), 1)
		self.assertAlmostEqual(2 * 10 + (len(tracks) - 1) * 4, lower.MinY - upper.MaxY)

	def test_LongEdge(self) -> None:
		graph =    Graph()
		vertices = [Vertex(vertexID=number, graph=graph) for number in range(5)]
		for source, destination in zip(vertices, vertices[1:]):
			source.EdgeToVertex(destination)
		long = vertices[0].EdgeToVertex(vertices[4])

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

				self.assertEqual([], overlaps(layout))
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

				self.assertEqual([], throughBoxes(layout))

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

		self.assertEqual([], throughBoxes(layout))
		self.assertEqual([], overlaps(layout))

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

	def test_FanIn(self) -> None:
		graph, center, others = fan(4, outbound=False)
		layout = LayeredLayout(mergeEdges=True).Compute(graph)

		self.assertEqual(1, len({(route.End.X, route.End.Y) for route in layout.Routes}))



class ChannelHeights(Testcase):
	def _Gap(self, **settings) -> float:
		graph = Graph()
		upper = Vertex(vertexID="upper", graph=graph)
		lower = Vertex(vertexID="lower", graph=graph)
		upper.EdgeToVertex(lower)
		layout = LayeredLayout(direction=LayoutDirection.TopToBottom, rankSpacing=100, **settings).Compute(graph)

		return layout.GetPlacement(lower).BoundingBox.MinY - layout.GetPlacement(upper).BoundingBox.MaxY

	def test_Orthogonal_Shrinks(self) -> None:
		"""An orthogonal channel without tracks is ``2 * channelMargin`` high, even with a larger rank spacing."""
		self.assertEqual(30, self._Gap())
		self.assertEqual(16, self._Gap(channelMargin=8))

	def test_Polyline_RankSpacing(self) -> None:
		"""Polyline routes have no tracks: the ranks are the rank spacing apart."""
		self.assertEqual(100, self._Gap(edgeRouting=EdgeRouting.Polyline))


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

	def test_Dogleg_NoRoom(self) -> None:
		"""Without a gap twice the distance 'near' wide between the vertical lines, no dogleg is added."""
		tracks, count, doglegs = LayeredLayout._AssignTracks([(0, 8, (0, ), (8, )), (0, 8, (8, ), (0, ))], 5)

		self.assertEqual(2, count)
		self.assertEqual([None, None], doglegs)
