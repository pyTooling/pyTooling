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
Layout metrics for the layout tests.

The metric functions measure a :class:`~pyTooling.Graph.Layout.GraphLayout`; its width, height and reversed edges are
read from the layout itself (``BoundingBox``, ``ReversedEdgeCount``).
"""
from math                          import hypot

from pyTooling.Cartesian2D         import Point2D, BoundingBox2D
from pyTooling.Cartesian2D.Drawing import Font
from pyTooling.Graph               import Graph, Vertex
from pyTooling.Graph.Layout        import LayoutDirection, PortSide, VertexPlacement, PortPlacement, EdgeRoute, \
                                          GraphLayout
from pyTooling.Testing             import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


EPSILON = 1e-6
"""Distance below which two coordinates are equal."""


def routeSegments(layout: GraphLayout) -> list[tuple[EdgeRoute, float, float, float, float]]:
	"""
	Return the line segments of a layout's routes.

	:param layout: The layout.
	:returns:      Per segment its route, start point and end point: ``(route, x1, y1, x2, y2)``.
	"""
	segments = []
	for route in layout.Routes:
		points = route.Points
		for start, end in zip(points, points[1:]):
			segments.append((route, start.X, start.Y, end.X, end.Y))

	return segments


def crossings(layout: GraphLayout) -> int:
	"""
	Count the crossings of the routes: the pairs of line segments of different routes, which cross properly.

	Segments, which only touch or share a point, don't cross.

	:param layout: The layout.
	:returns:      The number of crossings.
	"""
	def orientation(ax: float, ay: float, bx: float, by: float, cx: float, cy: float) -> float:
		"""
		Nested function returning, on which side of the line from a to b point c lies.

		:param ax: X coordinate of point a.
		:param ay: Y coordinate of point a.
		:param bx: X coordinate of point b.
		:param by: Y coordinate of point b.
		:param cx: X coordinate of point c.
		:param cy: Y coordinate of point c.
		:returns:  Positive left of the line, negative right of it, zero on it.
		"""
		return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)

	segments =      sorted(routeSegments(layout), key=lambda segment: min(segment[1], segment[3]))
	crossingCount = 0
	for number, (route1, x1, y1, x2, y2) in enumerate(segments):
		right =  max(x1, x2)
		bottom = min(y1, y2)
		top =    max(y1, y2)
		for route2, x3, y3, x4, y4 in segments[number + 1:]:
			if min(x3, x4) > right:
				break
			elif route1 is route2 or max(y3, y4) < bottom or min(y3, y4) > top:
				continue

			d1 = orientation(x3, y3, x4, y4, x1, y1)
			d2 = orientation(x3, y3, x4, y4, x2, y2)
			d3 = orientation(x1, y1, x2, y2, x3, y3)
			d4 = orientation(x1, y1, x2, y2, x4, y4)
			if d1 * d2 < -1e-9 and d3 * d4 < -1e-9:
				crossingCount += 1

	return crossingCount


def bends(layout: GraphLayout) -> int:
	"""
	Count the bends of the routes: the points, at which a route changes its direction.

	A point repeated in a route is one point.

	:param layout: The layout.
	:returns:      The number of bends.
	"""
	bendCount = 0
	for route in layout.Routes:
		points = [route.Points[0]]
		for point in route.Points[1:]:
			if abs(point.X - points[-1].X) > EPSILON or abs(point.Y - points[-1].Y) > EPSILON:
				points.append(point)

		for a, b, c in zip(points, points[1:], points[2:]):
			if abs((b.X - a.X) * (c.Y - b.Y) - (b.Y - a.Y) * (c.X - b.X)) > EPSILON:
				bendCount += 1

	return bendCount


def edgeLengths(layout: GraphLayout) -> list[float]:
	"""
	Return the length of each route.

	:param layout: The layout.
	:returns:      The lengths, in the order of the routes.
	"""
	return [
		sum(hypot(end.X - start.X, end.Y - start.Y) for start, end in zip(route.Points, route.Points[1:]))
		for route in layout.Routes
	]


def channelTracks(layout: GraphLayout) -> list[int]:
	"""
	Count the tracks of each channel: the distinct positions of lines running along the ranks between two ranks.

	:param layout: The layout.
	:returns:      The number of tracks per channel, from the first rank's channel to the last one's.
	"""
	horizontal = layout.Direction.IsHorizontal
	bands =      {}
	for placement in layout.Placements:
		box = placement.BoundingBox
		if horizontal:
			low =  box.MinX
			high = box.MaxX
		else:
			low =  box.MinY
			high = box.MaxY

		if placement.Rank in bands:
			bands[placement.Rank] = (min(bands[placement.Rank][0], low), max(bands[placement.Rank][1], high))
		else:
			bands[placement.Rank] = (low, high)

	ordered =  sorted(bands.values())
	channels = [(ordered[number][1], ordered[number + 1][0]) for number in range(len(ordered) - 1)]
	tracks =   [set() for _ in channels]
	for _, x1, y1, x2, y2 in routeSegments(layout):
		if horizontal:
			along =  abs(y1 - y2)
			across = x1 if abs(x1 - x2) < EPSILON else None
		else:
			along =  abs(x1 - x2)
			across = y1 if abs(y1 - y2) < EPSILON else None

		if across is not None and along > EPSILON:
			for number, (low, high) in enumerate(channels):
				if low - EPSILON <= across <= high + EPSILON:
					tracks[number].add(round(across, 3))

	return [len(positions) for positions in tracks]


def boxOverlaps(layout: GraphLayout) -> list[str]:
	"""
	Return the pairs of vertex boxes, which overlap.

	:param layout: The layout.
	:returns:      A description per overlapping pair.
	"""
	placements = sorted(layout.Placements, key=lambda placement: placement.BoundingBox.MinX)
	found =      []
	for number, first in enumerate(placements):
		box = first.BoundingBox
		for second in placements[number + 1:]:
			other = second.BoundingBox
			if other.MinX >= box.MaxX - EPSILON:
				break
			elif (
				min(box.MaxX, other.MaxX) - other.MinX > EPSILON and
				min(box.MaxY, other.MaxY) - max(box.MinY, other.MinY) > EPSILON
			):
				found.append(f"{first!r} overlaps {second!r}")

	return found


def routesThroughBoxes(layout: GraphLayout) -> list[str]:
	"""
	Return the line segments of routes, which pass through the inside of a vertex box.

	:param layout: The layout.
	:returns:      A description per segment and box.
	"""
	found = []
	boxes = [placement.BoundingBox for placement in layout.Placements]
	for route, x1, y1, x2, y2 in routeSegments(layout):
		for box in boxes:
			minX = box.MinX + EPSILON
			maxX = box.MaxX - EPSILON
			minY = box.MinY + EPSILON
			maxY = box.MaxY - EPSILON
			if min(x1, x2) >= maxX or max(x1, x2) <= minX or min(y1, y2) >= maxY or max(y1, y2) <= minY:
				continue

			# Clip the segment's parameter range [0, 1] at the box' four sides; a range left over is inside.
			low =  0.0
			high = 1.0
			for delta, start, minimum, maximum in ((x2 - x1, x1, minX, maxX), (y2 - y1, y1, minY, maxY)):
				if abs(delta) < EPSILON:
					continue

				first =  (minimum - start) / delta
				second = (maximum - start) / delta
				low =    max(low, min(first, second))
				high =   min(high, max(first, second))

			if low < high:
				found.append(f"{route!r} through {box!r}")

	return found


def routeOverlaps(layout: GraphLayout) -> list[str]:
	"""
	Return the pairs of routes, which share a part of a line.

	:param layout: The layout.
	:returns:      A description per pair of overlapping line segments.
	"""
	segments = sorted(routeSegments(layout), key=lambda segment: min(segment[1], segment[3]))
	found =    []
	for number, (route1, x1, y1, x2, y2) in enumerate(segments):
		dx =     x2 - x1
		dy =     y2 - y1
		length = hypot(dx, dy)
		if length < EPSILON:
			continue

		right = max(x1, x2)
		for route2, x3, y3, x4, y4 in segments[number + 1:]:
			if min(x3, x4) > right + EPSILON:
				break
			elif route1 is route2:
				continue
			elif (
				abs(dx * (y3 - y1) - dy * (x3 - x1)) > EPSILON * length or
				abs(dx * (y4 - y1) - dy * (x4 - x1)) > EPSILON * length
			):
				continue

			start = ((x3 - x1) * dx + (y3 - y1) * dy) / length
			end =   ((x4 - x1) * dx + (y4 - y1) * dy) / length
			if min(length, max(start, end)) - max(0.0, min(start, end)) > EPSILON:
				found.append(f"{route1!r} and {route2!r} at ({x1}, {y1})-({x2}, {y2})")

	return found


def endsOffBorders(layout: GraphLayout) -> list[str]:
	"""
	Return the route ends, which aren't on the border of their vertex' box.

	:param layout: The layout.
	:returns:      A description per route end.
	"""
	found = []
	for route in layout.Routes:
		for point, vertex in ((route.Start, route.Edge.Source), (route.End, route.Edge.Destination)):
			box =       layout.GetPlacement(vertex).BoundingBox
			xDistance = min(abs(point.X - box.MinX), abs(point.X - box.MaxX))
			yDistance = min(abs(point.Y - box.MinY), abs(point.Y - box.MaxY))
			if (
				not box.MinX - EPSILON <= point.X <= box.MaxX + EPSILON or
				not box.MinY - EPSILON <= point.Y <= box.MaxY + EPSILON or
				min(xDistance, yDistance) >= EPSILON
			):
				found.append(f"{route!r} ends at ({point.X}, {point.Y}) off {box!r}")

	return found


def portsOffSides(layout: GraphLayout) -> list[str]:
	"""
	Return the named ports, which aren't on their side of their vertex' box.

	:param layout: The layout.
	:returns:      A description per port.
	"""
	found = []
	for placement in layout.Placements:
		if placement.Ports is None:
			continue

		box = placement.BoundingBox
		for port in placement.Ports.values():
			position = port.Position
			if port.Side is PortSide.North or port.Side is PortSide.South:
				border = box.MinY if port.Side is PortSide.North else box.MaxY
				onSide = abs(position.Y - border) < EPSILON and box.MinX - EPSILON <= position.X <= box.MaxX + EPSILON
			else:
				border = box.MinX if port.Side is PortSide.West else box.MaxX
				onSide = abs(position.X - border) < EPSILON and box.MinY - EPSILON <= position.Y <= box.MaxY + EPSILON

			if not onSide:
				found.append(f"{port!r} off its side of {box!r}")

	return found


class Metrics(Testcase):
	def _Layout(self, *routes: tuple[tuple[float, float], ...]) -> GraphLayout:
		"""
		Return a layout of two boxes, ``A`` from (0, 0) to (20, 10) and ``B`` from (0, 40) to (20, 50), and routes from A
		to B.

		:param routes: The points of each route.
		:returns:      The layout.
		"""
		graph =  Graph()
		a =      Vertex(vertexID="A", graph=graph)
		b =      Vertex(vertexID="B", graph=graph)
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, Font("monospace", 10), 8)
		VertexPlacement(a, "A", BoundingBox2D(0, 0, 20, 10), 0, 0, parent=layout)
		VertexPlacement(b, "B", BoundingBox2D(0, 40, 20, 50), 1, 0, parent=layout)
		for points in routes:
			EdgeRoute(a.EdgeToVertex(b), [Point2D(x, y) for x, y in points], parent=layout)

		return layout

	def test_Crossings(self) -> None:
		self.assertEqual(1, crossings(self._Layout(((5, 10), (15, 40)), ((15, 10), (5, 40)))))
		self.assertEqual(0, crossings(self._Layout(((5, 10), (5, 40)), ((15, 10), (15, 40)))))

	def test_Crossings_Touching(self) -> None:
		"""Segments sharing a point or touching don't cross."""
		self.assertEqual(0, crossings(self._Layout(((5, 10), (10, 25), (5, 40)), ((15, 10), (10, 25), (15, 40)))))
		self.assertEqual(0, crossings(self._Layout(((5, 10), (5, 25), (15, 25), (15, 40)), ((10, 10), (10, 25)))))

	def test_Crossings_SameRoute(self) -> None:
		self.assertEqual(0, crossings(self._Layout(((5, 10), (15, 30), (15, 20), (5, 40)))))

	def test_Bends(self) -> None:
		self.assertEqual(0, bends(self._Layout(((5, 10), (5, 25), (5, 40)))))
		self.assertEqual(2, bends(self._Layout(((5, 10), (5, 25), (15, 25), (15, 40)))))

	def test_Bends_RepeatedPoint(self) -> None:
		self.assertEqual(1, bends(self._Layout(((5, 10), (5, 25), (5, 25), (15, 25)))))

	def test_EdgeLengths(self) -> None:
		layout = self._Layout(((5, 10), (5, 40)), ((5, 10), (5, 25), (15, 25), (15, 40)))

		self.assertEqual([30, 40], edgeLengths(layout))

	def test_ChannelTracks(self) -> None:
		layout = self._Layout(((5, 10), (5, 20), (15, 20), (15, 40)), ((5, 10), (5, 30), (10, 30), (10, 40)))

		self.assertEqual([2], channelTracks(layout))
		self.assertEqual([0], channelTracks(self._Layout(((5, 10), (5, 40)))))

	def test_BoxOverlaps(self) -> None:
		graph =  Graph()
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, Font("monospace", 10), 8)
		for name, box in (
			("A", BoundingBox2D(0, 0, 20, 10)),
			("B", BoundingBox2D(20, 0, 40, 10)),
			("C", BoundingBox2D(30, 5, 50, 15))
		):
			VertexPlacement(Vertex(vertexID=name, graph=graph), name, box, 0, 0, parent=layout)

		overlaps = boxOverlaps(layout)

		self.assertEqual(1, len(overlaps))
		self.assertIn("'B'", overlaps[0])
		self.assertIn("'C'", overlaps[0])

	def test_RoutesThroughBoxes(self) -> None:
		self.assertEqual([], routesThroughBoxes(self._Layout(((5, 10), (5, 40)))))
		self.assertEqual(1, len(routesThroughBoxes(self._Layout(((5, 10), (5, 25), (30, 25), (30, 45), (10, 45))))))

	def test_RoutesThroughBoxes_Diagonal(self) -> None:
		"""A diagonal line through a box' corner area, but outside of it, doesn't pass through the box."""
		self.assertEqual([], routesThroughBoxes(self._Layout(((20, 5), (30, 5), (30, 38), (18, 55)))))
		self.assertEqual(1, len(routesThroughBoxes(self._Layout(((20, 5), (30, 5), (30, 38), (5, 48))))))

	def test_RouteOverlaps(self) -> None:
		self.assertEqual([], routeOverlaps(self._Layout(((5, 10), (5, 40)), ((15, 10), (15, 40)))))
		self.assertEqual(1, len(routeOverlaps(self._Layout(((5, 10), (5, 30), (15, 30)), ((5, 20), (5, 40))))))
		self.assertEqual([], routeOverlaps(self._Layout(((5, 10), (5, 25)), ((5, 25), (5, 40)))))

	def test_RouteOverlaps_Diagonal(self) -> None:
		self.assertEqual(1, len(routeOverlaps(self._Layout(((0, 10), (20, 30)), ((10, 20), (30, 40))))))
		self.assertEqual([], routeOverlaps(self._Layout(((0, 10), (20, 30)), ((10, 21), (30, 41)))))

	def test_EndsOffBorders(self) -> None:
		self.assertEqual([], endsOffBorders(self._Layout(((5, 10), (5, 40)), ((20, 5), (25, 5), (25, 45), (20, 45)))))
		self.assertEqual(1, len(endsOffBorders(self._Layout(((5, 5), (5, 40))))))
		self.assertEqual(1, len(endsOffBorders(self._Layout(((5, 10), (5, 30))))))

	def test_PortsOffSides(self) -> None:
		layout = self._Layout()
		upper =  layout.Placements[0]
		PortPlacement("on", PortSide.South, Point2D(5, 10), parent=upper)
		PortPlacement("off", PortSide.East, Point2D(5, 10), parent=upper)

		found = portsOffSides(layout)

		self.assertEqual(1, len(found))
		self.assertIn("'off'", found[0])
