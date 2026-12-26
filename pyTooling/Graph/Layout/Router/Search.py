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
The search of the orthogonal connector router: the cheapest way over the corners of the boxes.

A route, which can't be shortened, bends only to get around a box. So the search needs no node per intersection of the
visibility graph's lines: it goes from box corner to box corner, each step a connection with at most one bend, the edges
of the *1-bend visibility graph* (Marriott, Stuckey and Wybrow, 2014 [#Marriott2014]_). The edges depend on the boxes
only, so they are computed once; their costs are read from the visibility graph, when a step is taken.

.. rubric:: References

.. [#Marriott2014] K. Marriott, P. J. Stuckey, M. Wybrow: *Seeing Around Corners: Fast Orthogonal Connector Routing*.
   Diagrams 2014, LNCS 8578, pp. 31-37, :doi:`10.1007/978-3-662-44043-8_4`.
"""
from __future__                               import annotations

from bisect                                   import bisect_left, bisect_right
from heapq                                    import heappop, heappush
from typing                                   import Optional as Nullable

from pyTooling.MetaClasses                    import ExtendedType
from pyTooling.Graph.Layout                   import PortSide
from pyTooling.Graph.Layout.Router.Visibility import _VisibilityGraph


_HEADINGS = {PortSide.East: 0, PortSide.South: 1, PortSide.West: 2, PortSide.North: 3}
"""
The number of the direction, in which a route leaves a side.

The numbers have two properties the search uses: ``heading ^ 2`` is the opposite direction, and ``heading ^ 1`` and
``heading ^ 3`` are the two perpendicular ones. Even headings are horizontal, headings below 2 lead to larger
coordinates.
"""


_ANY = 4
"""The heading of a goal, which a route may leave in any direction."""

_UNREACHED = 1 << 62
"""The cost of a state not reached yet: more than any route costs."""


def _bendTable() -> tuple[tuple[int, ...], ...]:
	"""
	Return the fewest bends between two places without any box in the way.

	A route comes from one place with a given heading, and has to leave the other place with a given heading.

	:returns: A 5-tuple containing a 36-tuple of bend counts per heading at the goal, the last one for any heading there.
	          The index in the inner tuple is ``12 * a + 4 * b + heading``: ``a`` is 0, 1 or 2, if the goal is left of, at
	          or right of the start, ``b`` is 0, 1 or 2, if it's above, at or below the start, and ``heading`` is the
	          heading at the start.
	"""
	stepX =  (1, 0, -1, 0)
	stepY =  (0, 1, 0, -1)
	tables = []
	for goalHeading in (0, 1, 2, 3, None):
		table = []
		for deltaX in (-1, 0, 1):
			for deltaY in (-1, 0, 1):
				for heading in range(4):
					ahead =     deltaX * stepX[heading] + deltaY * stepY[heading]
					sidewards = deltaX * stepY[heading] + deltaY * stepX[heading]
					if goalHeading is None:
						bends = (0 if sidewards == 0 else 1) if ahead >= 0 else 2
					elif heading == goalHeading:
						bends = 4 if ahead < 0 else 2 if sidewards != 0 else 0
					elif heading == goalHeading ^ 2:
						bends = 4 if sidewards == 0 else 2
					else:
						bends = 1 if ahead >= 0 and deltaX * stepX[goalHeading] + deltaY * stepY[goalHeading] >= 0 else 3

					table.append(bends)

		tables.append(tuple(table))

	return tuple(tables)


_BENDS = _bendTable()
"""The fewest bends between two places, see :func:`_bendTable`."""


class _OneBendSearch(metaclass=ExtendedType, slots=True):
	"""
	An A* search over the corners of the boxes on a visibility graph.

	A route touches a corner for one of two reasons: it turns around the box there, or it runs along the box after having
	turned around its corner. So the states of the search are a corner's node, the heading, with which the route arrives,
	and the heading, with which it leaves. In the second case, the route has to come from one direction before its last
	bend.
	"""

	_graph:         _VisibilityGraph                                       #: The visibility graph.
	_bendCost:      int                                                    #: Cost of a bend.
	_states:        list[tuple[int, int, int]]                             #: Node, arriving and leaving heading.
	_columnCorners: dict[int, list[tuple[int, int, int, int, int]]]        #: States arrived at vertically, by x: y, node,
	                                                                       #: arriving heading, heading before, state.
	_rowCorners:    dict[int, list[tuple[int, int, int, int, int]]]        #: States arrived at horizontally, by y.
	_cornerColumns: list[int]                                              #: The keys of :attr:`_columnCorners`, sorted.
	_cornerRows:    list[int]                                              #: The keys of :attr:`_rowCorners`, sorted.
	_edges:         dict[int, tuple[list[tuple[int, ...]], list[tuple[int, ...]]]]  #: The edges computed so far.

	def __init__(self, graph: _VisibilityGraph, bendCost: int) -> None:
		"""
		Initializes the search with the corners of all boxes.

		:param graph:    The visibility graph.
		:param bendCost: Cost of a bend.
		"""
		super().__init__()

		self._graph =         graph
		self._bendCost =      bendCost
		self._states =        states = []
		self._columnCorners = columnCorners = {}
		self._rowCorners =    rowCorners = {}
		self._edges =         {}

		known: set[tuple[int, int, int, int]] = set()
		for minX, minY, maxX, maxY in graph._rectangles:
			# The headings along the two edges of the rectangle, which start at the corner.
			for x, alongX in ((minX, 0), (maxX, 2)):
				for y, alongY in ((minY, 1), (maxY, 3)):
					node = graph.FindNode(x, y)
					if node is None:
						continue

					for arriving, leaving, before in (
						(alongX ^ 2, alongY, -1),         # turn around the box
						(alongY ^ 2, alongX, -1),
						(alongX,     alongX, alongY ^ 2),  # turned around the box, run along it
						(alongY,     alongY, alongX ^ 2)
					):
						corner = (node, arriving, leaving, before)
						if corner in known:
							continue

						known.add(corner)
						if arriving & 1 == 0:
							rowCorners.setdefault(y, []).append((x, node, arriving, before, len(states)))
						else:
							columnCorners.setdefault(x, []).append((y, node, arriving, before, len(states)))

						states.append((node, arriving, leaving))

		self._cornerColumns = sorted(columnCorners)
		self._cornerRows =    sorted(rowCorners)

	def _ComputeEdges(self, node: int, heading: int) -> tuple[list[tuple[int, ...]], list[tuple[int, ...]]]:
		"""
		Return the corners reached from a node by a leg in one direction, and by a second leg after a bend.

		A leg between two places is stored as the two places in the order of the line, so its cost is the cost to the second
		one minus the cost from the first one.

		:param node:    The node, where the route leaves.
		:param heading: The heading, with which it leaves.
		:returns:       A 2-tuple consisting of:

		                * The edges with a bend: the state reached, the second and the first place of the leg before the
		                  bend, the second and the first place of the leg behind the bend.
		                * The edges without a bend: the same, but the second leg is no leg.
		"""
		graph =      self._graph
		runs =       graph._run
		vertical =   graph._vertical
		nowhere =    graph.Nowhere
		horizontal = heading & 1 == 0
		forward =    heading < 2
		if horizontal:
			level =   graph._y[node]
			here =    graph._x[node]
			place =   node
			lines =   self._cornerColumns
			corners = self._columnCorners
			ahead =   self._rowCorners.get(level, ())
		else:
			level =   graph._x[node]
			here =    graph._y[node]
			place =   vertical[node]
			lines =   self._cornerRows
			corners = self._rowCorners
			ahead =   self._columnCorners.get(level, ())

		run =      runs[place]
		straight = []
		for position, corner, arriving, before, state in ahead:
			if arriving == heading and before == -1 and (position > here if forward else position < here):
				cornerPlace = corner if horizontal else vertical[corner]
				if runs[cornerPlace] == run:
					if forward:
						straight.append((state, cornerPlace, place, nowhere, nowhere))
					else:
						straight.append((state, place, cornerPlace, nowhere, nowhere))

		bent = []
		for line in lines[bisect_right(lines, here):] if forward else lines[:bisect_left(lines, here)][::-1]:
			bend = graph.FindNode(line, level) if horizontal else graph.FindNode(level, line)
			if bend is None:
				continue

			bendPlace =  bend if horizontal else vertical[bend]
			bendAcross = vertical[bend] if horizontal else bend
			if runs[bendPlace] != run:
				break

			first =  place if forward else bendPlace
			second = bendPlace if forward else place
			across = runs[bendAcross]
			for position, corner, arriving, before, state in corners[line]:
				if position == level or (position > level) != (arriving < 2) or (before != -1 and before != heading):
					continue

				cornerPlace = vertical[corner] if horizontal else corner
				if runs[cornerPlace] == across:
					if arriving < 2:
						bent.append((state, second, first, cornerPlace, bendAcross))
					else:
						bent.append((state, second, first, bendAcross, cornerPlace))

		return bent, straight

	def Find(
		self,
		starts: list[tuple[int, int, int]],
		goals:  list[tuple[int, int, int]],
		tree:   Nullable[list[_Rectangle]] = None
	) -> Nullable[tuple[int, list[tuple[int, int]], int, int]]:
		"""
		Find the cheapest way from one of several starts to one of several goals, or to the nearest point of a tree.

		:param starts: The starts: node, heading, with which the route arrives there, and the cost up to the node.
		:param goals:  The goals: node, heading, with which the route has to leave there, and the cost from the node on.
		:param tree:   Optional, the lines of a tree, each as the box around it; the route may end anywhere on them.
		               Default: ``None``, no tree.
		:returns:      A 4-tuple consisting of:

		               * The cost.
		               * The points of the route: the start's node, the bends and the goal's node, in a list; it may contain
		                 further points on straight lines.
		               * The index of the start.
		               * The index of the goal, or ``-1`` for a point of the tree.

		               Or ``None``, if no way exists.
		"""
		if len(starts) == 0 or (len(goals) == 0 and tree is None):
			return None

		graph =    self._graph
		nodeX =    graph._x
		nodeY =    graph._y
		nodes =    graph._nodes
		vertical = graph._vertical
		costTo =   graph._costTo
		costFrom = graph._costFrom
		runs =     graph._run
		states =   self._states
		edges =    self._edges
		bendCost = self._bendCost

		# The places of the goals for the search, and for the lower bound of the cost to them.
		goalList = []
		areas =    []
		for index, (node, heading, cost) in enumerate(goals):
			x = nodeX[node]
			y = nodeY[node]
			goalList.append((x, y, node, heading, cost, index))
			areas.append((x, y, x, y, cost, [bends * bendCost for bends in _BENDS[heading]]))

		lines = [] if tree is None else tree
		for lowX, lowY, highX, highY in lines:
			areas.append((lowX, lowY, highX, highY, 0, [bends * bendCost for bends in _BENDS[_ANY]]))
			for x, y in {(lowX, lowY), (highX, highY)}:
				node = graph.FindNode(x, y)
				if node is not None:
					goalList.append((x, y, node, _ANY, 0, -1))

		def estimate(node: int, heading: int) -> int:
			"""
			Nested function returning a lower bound of the cost from a node to the cheapest goal.

			:param node:    The node.
			:param heading: The heading, with which the route arrives at the node.
			:returns:       Length and fewest bends in the empty plane.
			"""
			x =    nodeX[node]
			y =    nodeY[node]
			best = None
			for lowX, lowY, highX, highY, cost, bendCosts in areas:
				if lowX > x:
					bound = cost + lowX - x
					index = heading + 24
				elif highX < x:
					bound = cost + x - highX
					index = heading
				else:
					bound = cost
					index = heading + 12

				if lowY > y:
					bound += lowY - y + bendCosts[index + 8]
				elif highY < y:
					bound += y - highY + bendCosts[index]
				else:
					bound += bendCosts[index + 4]

				if best is None or bound < best:
					best = bound

			return best

		# The states of the starts have negative numbers, which are also valid indices from the end of the list of costs.
		startStates = []
		parents: dict[int, int] = {}
		bounds:  dict[int, int] = {}
		costs = [_UNREACHED] * (len(states) + 3 * len(starts))
		heap =  []
		limit = _UNREACHED
		final = None
		for index, (node, heading, cost) in enumerate(starts):
			bound = estimate(node, heading)
			for leaving in (heading, heading ^ 1, heading ^ 3):
				startStates.append((node, heading, leaving, index))
				number =        -len(startStates)
				costs[number] = cost
				heappush(heap, (cost + bound, -cost, number))

			for _, _, goalNode, goalHeading, goalCost, goalIndex in goalList:
				if goalNode == node and goalHeading != heading ^ 2:
					total = cost + goalCost
					if goalHeading != heading and goalHeading != _ANY:
						total += bendCost

					if total < limit:
						limit = total
						final = (number, node, node, goalIndex)

			x = nodeX[node]
			y = nodeY[node]
			if cost < limit and any(lowX <= x <= highX and lowY <= y <= highY for lowX, lowY, highX, highY in lines):
				limit = cost
				final = (number, node, node, -1)

		while len(heap) > 0:
			total, cost, state = heappop(heap)
			cost = -cost
			if total >= limit:
				break
			elif cost > costs[state]:
				continue

			if state < 0:
				node, arriving, leaving, _ = startStates[~state]
			else:
				node, arriving, leaving = states[state]

			horizontal = leaving & 1 == 0
			place =      node if horizontal else vertical[node]
			if leaving == arriving:
				cost += costFrom[place] - costTo[place]
			else:
				cost += bendCost

			x =       nodeX[node]
			y =       nodeY[node]
			run =     runs[place]
			forward = leaving < 2
			for goalX, goalY, goalNode, goalHeading, goalCost, goalIndex in goalList:
				if ((goalX - x) if horizontal else (goalY - y)) * (1 if forward else -1) <= 0:
					continue

				# The place of the bend, or of the goal, if it's straight ahead.
				bend = nodes.get((goalX, y) if horizontal else (x, goalY))
				if bend is None:
					continue

				bendPlace = bend if horizontal else vertical[bend]
				if runs[bendPlace] != run:
					continue

				total = cost + goalCost
				total += costTo[bendPlace] - costFrom[place] if forward else costTo[place] - costFrom[bendPlace]
				if bend == goalNode:
					heading = leaving
				else:
					leg = graph.LegCost(vertical[bend], vertical[goalNode]) if horizontal else graph.LegCost(bend, goalNode)
					if leg is None:
						continue

					total += leg + bendCost
					if horizontal:
						heading = 1 if goalY > y else 3
					else:
						heading = 0 if goalX > x else 2

				if goalHeading == heading ^ 2:
					continue
				elif goalHeading != heading and goalHeading != _ANY:
					total += bendCost

				if total < limit:
					limit = total
					final = (state, bend, goalNode, goalIndex)

			# The lines of the tree crossing the ray.
			for lowX, lowY, highX, highY in lines:
				if horizontal:
					if lowX != highX or not (lowY <= y <= highY) or (lowX <= x if forward else lowX >= x):
						continue

					bend = nodes.get((lowX, y))
				else:
					if lowY != highY or not (lowX <= x <= highX) or (lowY <= y if forward else lowY >= y):
						continue

					bend = nodes.get((x, lowY))

				if bend is None:
					continue

				bendPlace = bend if horizontal else vertical[bend]
				if runs[bendPlace] == run:
					total = cost + (costTo[bendPlace] - costFrom[place] if forward else costTo[place] - costFrom[bendPlace])
					if total < limit:
						limit = total
						final = (state, bend, bend, -1)

			key = 4 * node + leaving
			if key not in edges:
				edges[key] = self._ComputeEdges(node, leaving)

			bent, straight = edges[key]
			for steps, costBefore in (
				(bent,     cost + bendCost),
				(straight, cost)
			):
				for target, second, first, fourth, third in steps:
					targetCost = costBefore + costTo[second] - costFrom[first] + costTo[fourth] - costFrom[third]
					if targetCost < costs[target]:
						bound = bounds.get(target)
						if bound is None:
							targetNode, targetHeading, _ = states[target]
							bounds[target] = bound = estimate(targetNode, targetHeading)

						if targetCost + bound < limit:
							costs[target] =   targetCost
							parents[target] = state
							heappush(heap, (targetCost + bound, -targetCost, target))

		if final is None:
			return None

		# Trace the way back: each step is a leg, or two legs with a bend at the crossing of their lines.
		state, bend, goalNode, goalIndex = final
		points = [(nodeX[goalNode], nodeY[goalNode]), (nodeX[bend], nodeY[bend])]
		while True:
			node, _, leaving = states[state] if state >= 0 else startStates[~state][:3]
			points.append((nodeX[node], nodeY[node]))
			if state < 0:
				break

			previous = parents[state]
			previousNode, _, previousLeaving = states[previous] if previous >= 0 else startStates[~previous][:3]
			if previousLeaving & 1 == 0:
				points.append((nodeX[node], nodeY[previousNode]))
			else:
				points.append((nodeX[previousNode], nodeY[node]))

			state = previous

		points.reverse()
		return limit, points, startStates[~state][3], goalIndex
