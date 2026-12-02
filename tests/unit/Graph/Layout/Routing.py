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
from pyTooling.Graph.Layout         import LayoutDirection, PortSide, Port, GraphLayout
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
		tracks, count = LayeredLayout._AssignTracks([(0, 10, (0, ), (10, )), (20, 30, (20, ), (30, ))], 1)

		self.assertEqual([0, 0], tracks)
		self.assertEqual(1, count)

	def test_Straight(self) -> None:
		tracks, count = LayeredLayout._AssignTracks([(5, 5, (5, ), (5, ))], 1)

		self.assertEqual([-1], tracks)
		self.assertEqual(0, count)

	def test_FewerCrossings(self) -> None:
		"""Of two lines both stepping right, the one further right is put above the other: no crossing."""
		tracks, count = LayeredLayout._AssignTracks([(0, 10, (0, ), (10, )), (5, 15, (5, ), (15, ))], 1)

		self.assertEqual([1, 0], tracks)
		self.assertEqual(2, count)

	def test_NoOverlappingVerticals(self) -> None:
		"""A line going down where another one comes from above is put below it."""
		tracks, count = LayeredLayout._AssignTracks([(0, 10, (0, ), (10, )), (10, 20, (10, ), (20, ))], 1)

		self.assertEqual([1, 0], tracks)

	def test_NoCloseVerticals(self) -> None:
		"""A line going down close beside where another one comes from above is put below it."""
		tracks, count = LayeredLayout._AssignTracks([(10, 25, (25, ), (10, )), (11, 40, (11, ), (40, ))], 5)

		self.assertEqual([1, 0], tracks)

	def test_Cycle(self) -> None:
		nets = [(number, number + 25, (number, ), (number + 25, )) for number in range(0, 30, 5)]
		tracks, count = LayeredLayout._AssignTracks(nets, 1)

		for first in range(len(nets)):
			for second in range(first + 1, len(nets)):
				if nets[first][0] <= nets[second][1] and nets[second][0] <= nets[first][1]:
					self.assertNotEqual(tracks[first], tracks[second])
