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
The visibility graph of the orthogonal connector router, and the costs of running along its lines.

The graph's lines are the places, where a shortest route may run: they start at the corners of the boxes, a buffer away
from them, and at the terminals, and end, where the buffer of the next solid box blocks them. The nodes are the
intersections of a horizontal and a vertical line (Wybrow, Marriott and Stuckey, 2010 [#Wybrow2010]_).

A route already found makes its lines more expensive for the next ones: they pay for crossing it, and for running on top
of it. The costs are kept as prefix sums per line, so the cost of a straight leg over any number of nodes is one
subtraction.

.. rubric:: References

.. [#Wybrow2010] M. Wybrow, K. Marriott, P. J. Stuckey: *Orthogonal Connector Routing*. GD 2009, LNCS 5849, 2010,
   pp. 219-231, :doi:`10.1007/978-3-642-11805-0_22`.
"""
from __future__            import annotations

from bisect                import bisect_left, bisect_right
from typing                import ClassVar, Optional as Nullable

from pyTooling.Decorators  import readonly
from pyTooling.MetaClasses import ExtendedType


_Rectangle = tuple[int, int, int, int]
"""
A box in integer coordinates: a 4-tuple consisting of:

* The smallest x-coordinate.
* The smallest y-coordinate.
* The largest x-coordinate.
* The largest y-coordinate.
"""


class _VisibilityGraph(metaclass=ExtendedType, slots=True):
	"""
	The lines, along which connectors are routed, their intersections, and the cost of each straight leg between them.

	Coordinates and costs are integers in units of ``1 / RESOLUTION``: places closer than that are on one line, and sums
	of costs are exact.

	A node is on one horizontal and one vertical line. Its *place* is its index on a line: the horizontal places are
	``0`` to ``count - 1``, equal to the nodes' numbers, the vertical places ``count`` to ``2 * count - 1``. The places of
	a line are consecutive. A *run* is a part of a line, which no box interrupts. The last place is on no line
	(:attr:`Nowhere`): a leg from it to itself costs nothing.
	"""

	RESOLUTION: ClassVar[int] = 1 << 10  #: Units per unit of length.

	_solids:        list[_Rectangle]                  #: The solid boxes.
	_rectangles:    list[_Rectangle]                  #: The rectangles a buffer away from the boxes' borders.
	_x:             list[int]                         #: The x-coordinate, by node.
	_y:             list[int]                         #: The y-coordinate, by node.
	_vertical:      list[int]                         #: The place on the vertical line, by node.
	_nodes:         dict[tuple[int, int], int]        #: The nodes, by x- and y-coordinate.
	_rows:          dict[int, tuple[list[int], int]]  #: x-coordinates of a row's nodes and its first place, by y.
	_columns:       dict[int, tuple[list[int], int]]  #: y-coordinates of a column's nodes and its first place, by x.
	_run:           list[int]                         #: The number of the run, by place.
	_runEnd:        list[int]                         #: The place behind the last one of the run, by place.
	_costTo:        list[int]                         #: Cost from the run's start to the place, by place.
	_costFrom:      list[int]                         #: The same plus the cost of crossing the place's node straight.
	_crossed:       dict[int, int]                    #: Number of routes crossing the line, by place.
	_shared:        dict[int, int]                    #: Number of routes running on the line behind a place, by place.
	_crossingCost:  int                               #: Cost of crossing a route found before.
	_sharePenalty:  float                             #: Cost per length of running on top of a route found before.

	def __init__(
		self,
		solids:        list[_Rectangle],
		containers:    list[_Rectangle],
		stubs:         list[tuple[int, int, int, int]],
		buffer:        int,
		containerCost: int,
		crossingCost:  int,
		sharePenalty:  float
	) -> None:
		"""
		Initializes the graph for a set of boxes and terminals.

		:param solids:        The solid boxes: no line passes them, nor their surroundings closer than the buffer.
		:param containers:    The containers: crossing their border costs, and no line runs on it.
		:param stubs:         The terminals' stubs: x- and y-coordinate of the terminal, x- and y-coordinate of the stub's
		                      end. A line runs along each stub, and another one across its end.
		:param buffer:        Distance of the lines to the boxes.
		:param containerCost: Cost of crossing a container's border.
		:param crossingCost:  Cost of crossing a route found before.
		:param sharePenalty:  Cost per length of running on top of a route found before.
		"""
		super().__init__()

		grown =      [(minX - buffer, minY - buffer, maxX + buffer, maxY + buffer) for minX, minY, maxX, maxY in solids]
		rectangles = list(grown)
		for minX, minY, maxX, maxY in containers:
			rectangles.append((minX - buffer, minY - buffer, maxX + buffer, maxY + buffer))
			if min(maxX - minX, maxY - minY) > 2 * buffer:
				rectangles.append((minX + buffer, minY + buffer, maxX - buffer, maxY - buffer))

		rowSeeds:    dict[int, list[tuple[int, int]]] = {}
		columnSeeds: dict[int, list[tuple[int, int]]] = {}
		for minX, minY, maxX, maxY in rectangles:
			for y in (minY, maxY):
				rowSeeds.setdefault(y, []).append((minX, maxX))

			for x in (minX, maxX):
				columnSeeds.setdefault(x, []).append((minY, maxY))

		for terminalX, terminalY, x, y in stubs:
			rowSeeds.setdefault(y, []).append((min(terminalX, x), max(terminalX, x)))
			columnSeeds.setdefault(x, []).append((min(terminalY, y), max(terminalY, y)))

		rowBlocks =    [(minY, maxY, minX, maxX) for minX, minY, maxX, maxY in grown]
		columnBlocks = [(minX, maxX, minY, maxY) for minX, minY, maxX, maxY in grown]
		rowWalls =     [(y, minX, maxX) for minX, minY, maxX, maxY in containers for y in (minY, maxY)]
		columnWalls =  [(x, minY, maxY) for minX, minY, maxX, maxY in containers for x in (minX, maxX)]
		rows =         self._VisibleIntervals(rowSeeds, rowBlocks, rowWalls)
		columns =      self._VisibleIntervals(columnSeeds, columnBlocks, columnWalls)

		self._solids =       solids
		self._rectangles =   rectangles
		self._x =            nodeX = []
		self._y =            nodeY = []
		self._nodes =        nodes = {}
		self._run =          run = []
		self._runEnd =       runEnd = []
		self._costTo =       costTo = []
		self._rows =         rowPlaces = {}
		self._columns =      columnPlaces = {}
		self._crossed =      {}
		self._shared =       {}
		self._crossingCost = crossingCost
		self._sharePenalty = sharePenalty

		# The horizontal places are the nodes' numbers.
		xs =          sorted(columns)
		columnNodes = {x: [[] for _ in columns[x]] for x in xs}
		runCount =    0
		for y in sorted(rows):
			walls =     sorted(x for x, low, high in columnWalls if low < y < high)
			firstNode = len(nodeX)
			for low, high in rows[y]:
				positions = []
				for x in xs[bisect_left(xs, low):bisect_right(xs, high)]:
					for part, (columnLow, columnHigh) in enumerate(columns[x]):
						if columnLow <= y <= columnHigh:
							columnNodes[x][part].append(len(nodeX))
							nodes[(x, y)] = len(nodeX)
							nodeX.append(x)
							nodeY.append(y)
							positions.append(x)
							break

				self._AppendRun(positions, walls, containerCost, runCount)
				runCount += 1

			rowPlaces[y] = (nodeX[firstNode:], firstNode)

		self._vertical = vertical = [0] * len(nodeX)
		for x in xs:
			walls =      sorted(y for y, low, high in rowWalls if low < x < high)
			firstPlace = len(run)
			ys =         []
			for part in columnNodes[x]:
				for place, node in enumerate(part, start=len(run)):
					vertical[node] = place

				positions = [nodeY[node] for node in part]
				ys.extend(positions)
				self._AppendRun(positions, walls, containerCost, runCount)
				runCount += 1

			columnPlaces[x] = (ys, firstPlace)

		costTo.append(0)
		self._costFrom = list(costTo)

	@readonly
	def Nowhere(self) -> int:
		"""
		Read-only property to return the place, which is on no line.

		:returns: The place.
		"""
		return 2 * len(self._x)

	@staticmethod
	def _VisibleIntervals(
		seeds:  dict[int, list[tuple[int, int]]],
		blocks: list[tuple[int, int, int, int]],
		walls:  list[tuple[int, int, int]]
	) -> dict[int, list[tuple[int, int]]]:
		"""
		Return the parts of each line seen from the places it starts at.

		:param seeds:  The places, where a line starts, as first and last coordinate along the line, by the line's
		               coordinate.
		:param blocks: The solid boxes: first and last coordinate across the lines, first and last coordinate along them.
		:param walls:  The containers' borders parallel to the lines: coordinate, first and last coordinate along the lines.
		:returns:      The visible intervals as first and last coordinate along the line, by the line's coordinate.
		"""
		low =  min((first for places in seeds.values() for first, _ in places), default=0)
		high = max((last for places in seeds.values() for _, last in places), default=0)
		low =  min((low,  *(first for _, _, first, _ in blocks)))
		high = max((high, *(last for _, _, _, last in blocks)))
		blocks.sort(key=lambda block: block[2])

		visible = {}
		for coordinate, places in seeds.items():
			spans =   [(first, last) for lower, upper, first, last in blocks if lower < coordinate < upper]
			onWalls = [(first, last) for wall, first, last in walls if wall == coordinate]
			if len(onWalls) > 0:
				spans = sorted(spans + onWalls)

			intervals = []
			start =     low
			for first, last in spans:
				if last > start:
					if first >= start:
						intervals.append((start, first))
					start = last

			if start <= high:
				intervals.append((start, high))

			visible[coordinate] = [
				(start, end) for start, end in intervals if any(first <= end and start <= last for first, last in places)
			]

		return visible

	def _AppendRun(self, positions: list[int], walls: list[int], containerCost: int, number: int) -> None:
		"""
		Append the places of a run and their costs.

		:param positions:     The coordinates of the run's nodes along the line, in ascending order.
		:param walls:         The coordinates of the containers' borders crossing the line, in ascending order.
		:param containerCost: Cost of crossing a container's border.
		:param number:        The run's number.
		"""
		count = len(positions)
		if count == 0:
			return

		start = positions[0]
		if len(walls) == 0:
			self._costTo.extend([position - start for position in positions])
		else:
			crossedBefore = bisect_left(walls, start)
			self._costTo.extend([
				position - start + (bisect_left(walls, position) - crossedBefore) * containerCost for position in positions
			])

		self._run.extend([number] * count)
		self._runEnd.extend([len(self._run)] * count)

	def FindNode(self, x: int, y: int) -> Nullable[int]:
		"""
		Return the node at a place.

		:param x: The x-coordinate.
		:param y: The y-coordinate.
		:returns: The node's number, or ``None``, if no lines cross there.
		"""
		return self._nodes.get((x, y))

	def FindSolids(self, area: _Rectangle) -> list[_Rectangle]:
		"""
		Return the solid boxes in an area, or in the way of a line.

		:param area: The area, or the box around the line; a box touching it from outside isn't in it.
		:returns:    The boxes, in a list.
		"""
		lowX, lowY, highX, highY = area
		return [
			(minX, minY, maxX, maxY) for minX, minY, maxX, maxY in self._solids
			if minX < highX and maxX > lowX and minY < highY and maxY > lowY
		]

	def LegCost(self, first: int, second: int) -> Nullable[int]:
		"""
		Return the cost of a straight leg between two places of a line: its length, and all it crosses or runs on between
		them.

		Crossing the nodes at both ends isn't part of it, as the route may bend there.

		:param first:  The place, where the leg starts.
		:param second: The place, where the leg ends; may be the same place.
		:returns:      The cost, or ``None``, if a box blocks the line between the places.
		"""
		if self._run[first] != self._run[second]:
			return None
		elif first < second:
			return self._costTo[second] - self._costFrom[first]
		elif first > second:
			return self._costTo[first] - self._costFrom[second]

		return 0

	def StubCost(self, node: int, heading: int, terminal: int) -> int:
		"""
		Return the cost of a terminal's stub: its length, and all it crosses or runs on.

		:param node:     The node at the end of the stub.
		:param heading:  The heading from the terminal to the node.
		:param terminal: The terminal's coordinate along the stub.
		:returns:        The cost.
		"""
		if heading & 1 == 0:
			positions, firstPlace = self._rows[self._y[node]]
			end =   self._x[node]
			place = node
		else:
			positions, firstPlace = self._columns[self._x[node]]
			end =   self._y[node]
			place = self._vertical[node]

		# The outermost node of the stub: the next one to the terminal in the same run.
		if heading < 2:
			first = firstPlace + bisect_left(positions, terminal)
			while self._run[first] != self._run[place]:
				first += 1
		else:
			first = firstPlace + bisect_right(positions, terminal) - 1
			while self._run[first] != self._run[place]:
				first -= 1

		if first == place:
			return abs(end - terminal)

		outermost = positions[first - firstPlace]
		return abs(outermost - terminal) + self._costFrom[first] - self._costTo[first] + self.LegCost(first, place)

	def Occupy(self, points: list[tuple[int, int]]) -> None:
		"""
		Enter a route: from now on, crossing it and running on top of it costs.

		A crossing and a shared piece cost once, no matter how many routes are on top of each other there.

		:param points: The points of the route, including the terminals.
		"""
		self._Charge(points, 1)

	def Release(self, points: list[tuple[int, int]]) -> None:
		"""
		Remove a route entered by :meth:`Occupy`.

		:param points: The points of the route, including the terminals.
		"""
		self._Charge(points, -1)

	def _Charge(self, points: list[tuple[int, int]], change: int) -> None:
		"""
		Change the number of routes on all places of a route, and the costs, where it's the first or was the last one.

		:param points: The points of the route, including the terminals.
		:param change: ``1`` to enter the route, ``-1`` to remove it.
		"""
		vertical = self._vertical
		for (startX, startY), (endX, endY) in zip(points, points[1:]):
			if startY == endY:
				line = self._rows.get(startY)
				low =  min(startX, endX)
				high = max(startX, endX)
			else:
				line = self._columns.get(startX)
				low =  min(startY, endY)
				high = max(startY, endY)

			if line is None:
				continue

			positions, firstPlace = line
			firstIndex = bisect_left(positions, low)
			lastIndex =  bisect_right(positions, high)
			if startY == endY:
				crossedPlaces = [vertical[node] for node in range(firstPlace + firstIndex, firstPlace + lastIndex)]
			else:
				nodes =         self._nodes
				crossedPlaces = [nodes[(startX, y)] for y in positions[firstIndex:lastIndex]]

			for place in crossedPlaces:
				before =               self._crossed.get(place, 0)
				self._crossed[place] = before + change
				if before == 0 or before + change == 0:
					self._AddCost(place, place + 1, change * self._crossingCost)

			for index in range(firstIndex, lastIndex - 1):
				place = firstPlace + index
				if self._run[place] != self._run[place + 1]:
					continue

				before =              self._shared.get(place, 0)
				self._shared[place] = before + change
				if before == 0 or before + change == 0:
					cost = round(self._sharePenalty * (positions[index + 1] - positions[index]))
					self._AddCost(place + 1, place + 1, change * cost)

	def _AddCost(self, fromPlace: int, toPlace: int, cost: int) -> None:
		"""
		Change the costs of a run behind a place.

		:param fromPlace: The first place, behind whose node the cost is due (:attr:`_costFrom`).
		:param toPlace:   The first place, up to which the cost is due (:attr:`_costTo`).
		:param cost:      The cost to add.
		"""
		end = self._runEnd[fromPlace]

		self._costTo[toPlace:end] =     [value + cost for value in self._costTo[toPlace:end]]
		self._costFrom[fromPlace:end] = [value + cost for value in self._costFrom[fromPlace:end]]
