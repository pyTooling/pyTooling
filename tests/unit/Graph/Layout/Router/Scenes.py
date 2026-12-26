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
Scenes for the tests of the connector router, the invariants of their routes, and a reference for the routes' costs.

The boxes have integer coordinates, so a mirrored or turned scene has exactly the same distances.
"""
from bisect                                    import bisect_left
from heapq                                     import heappop, heappush
from random                                    import Random
from typing                                    import Iterable, Mapping

from pyTooling.Cartesian2D                     import Point2D, BoundingBox2D
from pyTooling.Graph.Layout                    import PortSide
from pyTooling.Graph.Layout.Router             import ObstacleKind, Obstacle, Terminal, candidateTerminals
from pyTooling.Graph.Layout.Router.Connections import Connector, ConnectorRoute, Net, NetRoute, Route
from pyTooling.Graph.Layout.Router.Orthogonal  import OrthogonalRouter


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


Box = tuple[int, int, int, int]
"""Type alias of a box: smallest x, smallest y, largest x and largest y."""

DIRECTIONS = {PortSide.East: (1, 0), PortSide.South: (0, 1), PortSide.West: (-1, 0), PortSide.North: (0, -1)}
"""The direction, in which a route leaves a side."""

SYMMETRIES = {
	"original":              ((1, 0), (0, 1)),
	"mirrored x":            ((-1, 0), (0, 1)),
	"mirrored y":            ((1, 0), (0, -1)),
	"turned 180":            ((-1, 0), (0, -1)),
	"turned 90":             ((0, 1), (-1, 0)),
	"turned 270":            ((0, -1), (1, 0)),
	"mirrored at x = y":     ((0, 1), (1, 0)),
	"mirrored at x = -y":    ((0, -1), (-1, 0))
}
"""The factors of x and y in the new x- and y-coordinate for all mirrored and turned versions of a scene."""


def randomBoxes(count: int, seed: int, pitchX: int = 130, pitchY: int = 90) -> list[Box]:
	"""
	Return boxes of random sizes, placed on a grid with random displacements.

	:param count:  Number of boxes.
	:param seed:   Seed of the random numbers.
	:param pitchX: Optional, distance of the grid's columns. Default: ``130``.
	:param pitchY: Optional, distance of the grid's rows. Default: ``90``.
	:returns:      The boxes, in a list.
	"""
	random =  Random(seed)
	columns = int(count ** 0.5) + 1
	boxes =   []
	for number in range(count):
		row, column = divmod(number, columns)
		x = column * pitchX + random.randint(0, 30)
		y = row * pitchY + random.randint(0, 25)
		boxes.append((x, y, x + random.randint(50, 80), y + random.randint(26, 44)))

	return boxes


def randomPairs(count: int, boxCount: int, seed: int) -> list[tuple[int, int]]:
	"""
	Return random pairs of boxes, also pairs of a box and itself.

	:param count:    Number of pairs.
	:param boxCount: Number of boxes.
	:param seed:     Seed of the random numbers.
	:returns:        The pairs of box numbers, in a list.
	"""
	random = Random(seed)
	return [(random.randrange(boxCount), random.randrange(boxCount)) for _ in range(count)]


def transform(box: Box, symmetry: tuple[tuple[int, int], tuple[int, int]]) -> Box:
	"""
	Mirror or turn a box.

	:param box:      The box.
	:param symmetry: The factors of x and y in the new coordinates (:data:`SYMMETRIES`).
	:returns:        The new box.
	"""
	(xx, xy), (yx, yy) = symmetry
	xs =                 sorted((box[0] * xx + box[1] * xy, box[2] * xx + box[3] * xy))
	ys =                 sorted((box[0] * yx + box[1] * yy, box[2] * yx + box[3] * yy))
	return xs[0], ys[0], xs[1], ys[1]


def createRouter(
	boxes:      Iterable[Box],
	containers: Iterable[Box] = (),
	**settings:  float
) -> tuple[OrthogonalRouter, list[Obstacle]]:
	"""
	Create a router for a scene.

	:param boxes:      The solid boxes, whose keys are their numbers.
	:param containers: Optional, the containers. Default: ``()``, no container.
	:param settings:   Settings of the router. A buffer of 10 and a stub length of 12, if they aren't given.
	:returns:          A 2-tuple consisting of:

	                   * The router.
	                   * The solid obstacles, in a list.
	"""
	router = OrthogonalRouter(**{"buffer": 10, "stubLength": 12, **settings})
	solids = [router.AddObstacle(number, BoundingBox2D(*box)) for number, box in enumerate(boxes)]
	for number, box in enumerate(containers):
		router.AddObstacle(f"container{number}", BoundingBox2D(*box), ObstacleKind.Container)

	return router, solids


def createConnectors(solids: list[Obstacle], pairs: Iterable[tuple[int, int]]) -> list[Connector]:
	"""
	Create a connector per pair of boxes, whose ends may be anywhere on the boxes.

	:param solids: The boxes.
	:param pairs:  The pairs of box numbers.
	:returns:      The connectors, whose keys are their numbers, in a list.
	"""
	return [
		Connector(number, *candidateTerminals(solids[source], solids[destination]))
		for number, (source, destination) in enumerate(pairs)
	]


def randomNets(solids: list[Obstacle], count: int, seed: int) -> list[Net]:
	"""
	Return nets with 1 to 4 sinks between pins on the east and west sides of boxes; no two terminals are at one place.

	:param solids: The boxes.
	:param count:  Number of nets.
	:param seed:   Seed of the random numbers.
	:returns:      The nets, whose keys are ``net0``, ``net1``, ..., in a list.
	"""
	random = Random(seed)
	pins =   [
		pin(solid, side, offset) for solid in solids for side in (PortSide.East, PortSide.West) for offset in (6, 13, 20)
	]
	random.shuffle(pins)
	return [Net(f"net{number}", pins.pop(), [pins.pop() for _ in range(random.randint(1, 4))]) for number in range(count)]


def pin(obstacle: Obstacle, side: PortSide, offset: float) -> Terminal:
	"""
	Return a terminal at a fixed place of a box.

	:param obstacle: The box.
	:param side:     The side.
	:param offset:   Distance from the side's first corner.
	:returns:        The terminal.
	"""
	box = obstacle.BoundingBox
	if side is PortSide.East or side is PortSide.West:
		point = Point2D(box.MaxX if side is PortSide.East else box.MinX, box.MinY + offset)
	else:
		point = Point2D(box.MinX + offset, box.MaxY if side is PortSide.South else box.MinY)

	return Terminal(point, side, owner=obstacle)


def violations(router: OrthogonalRouter, routes: Mapping[object, Route]) -> list[str]:
	"""
	Check the invariants of all routes.

	Each line is horizontal or vertical, no line passes a solid box, no point is superfluous, and a route starts and ends
	at its terminals, perpendicular to their sides. The branches of a net start on a branch before them, and meet it only
	there.

	:param router: The router.
	:param routes: The routes.
	:returns:      Descriptions of the violations, in a list.
	"""
	found =  []
	solids = [obstacle for obstacle in router.Obstacles if obstacle.Kind is ObstacleKind.Solid]
	for key, route in routes.items():
		for branch in route.Branches:
			for start, end in zip(branch, branch[1:]):
				lowX =  min(start.X, end.X)
				highX = max(start.X, end.X)
				lowY =  min(start.Y, end.Y)
				highY = max(start.Y, end.Y)
				if (highX - lowX > 1e-6) is (highY - lowY > 1e-6):
					found.append(f"{key}: no horizontal or vertical line {start!r} {end!r}")

				for solid in solids:
					box = solid.BoundingBox
					if box.MinX < highX - 1e-6 and box.MaxX > lowX + 1e-6 and box.MinY < highY - 1e-6 and box.MaxY > lowY + 1e-6:
						found.append(f"{key}: passes box {solid.Key}")

			for first, second, third in zip(branch, branch[1:], branch[2:]):
				if first.X == second.X == third.X or first.Y == second.Y == third.Y:
					found.append(f"{key}: doesn't bend at {second!r}")

		if isinstance(route, ConnectorRoute):
			ends = [
				(route.SourceTerminal,      route.Points[0],  route.Points[1]),
				(route.DestinationTerminal, route.Points[-1], route.Points[-2])
			]
		else:
			ends = [(route.Net.Driver, route.Branches[0][0], route.Branches[0][1])]
			ends.extend([(sink, branch[-1], branch[-2]) for sink, branch in zip(route.Sinks, route.Branches)])
			found.extend([f"{key}: {text}" for text in treeViolations(route)])

		for terminal, point, neighbour in ends:
			if terminal.Slide is None:
				isAtTerminal = point.X == terminal.Point.X and point.Y == terminal.Point.Y
			elif terminal.Side is PortSide.East or terminal.Side is PortSide.West:
				isAtTerminal = point.X == terminal.Point.X and terminal.Slide[0] - 1e-3 <= point.Y <= terminal.Slide[1] + 1e-3
			else:
				isAtTerminal = point.Y == terminal.Point.Y and terminal.Slide[0] - 1e-3 <= point.X <= terminal.Slide[1] + 1e-3

			if not isAtTerminal:
				found.append(f"{key}: ends beside {terminal!r}")

			dx, dy = DIRECTIONS[terminal.Side]
			if (neighbour.X - point.X) * dx + (neighbour.Y - point.Y) * dy <= 0:
				found.append(f"{key}: isn't perpendicular at {terminal!r}")

	return found


def treeViolations(route: NetRoute) -> list[str]:
	"""
	Check that the branches of a net's route are one tree.

	:param route: The route.
	:returns:     Descriptions of the violations, in a list.
	"""
	found =     []
	junctions = [(junction.X, junction.Y) for junction in route.Junctions]
	starts =    []
	tree =      []
	for number, branch in enumerate(route.Branches):
		start = branch[0]
		lines = [
			(min(first.X, second.X), min(first.Y, second.Y), max(first.X, second.X), max(first.Y, second.Y))
			for first, second in zip(branch, branch[1:])
		]
		if number > 0:
			starts.append((start.X, start.Y))
			meetings = set()
			for lowX, lowY, highX, highY in lines:
				for treeLowX, treeLowY, treeHighX, treeHighY in tree:
					fromX = max(lowX, treeLowX)
					fromY = max(lowY, treeLowY)
					toX =   min(highX, treeHighX)
					toY =   min(highY, treeHighY)
					if fromX <= toX and fromY <= toY:
						meetings.update({(fromX, fromY), (toX, toY)})

			if any(abs(x - start.X) > 1e-3 or abs(y - start.Y) > 1e-3 for x, y in meetings):
				found.append(f"branch {number} meets the tree behind its start")
			elif len(meetings) == 0:
				found.append(f"branch {number} starts beside the tree")

		tree.extend(lines)

	if sorted(set(starts)) != sorted(junctions):
		found.append("the junctions aren't the starts of the branches")

	return found


def crossingCount(routes: Mapping[object, Route]) -> int:
	"""
	Count the crossings between routes.

	:param routes: The routes.
	:returns:      Number of crossings of a horizontal and a vertical line of different routes.
	"""
	lines =      [
		(key, start, end)
		for key, route in routes.items() for branch in route.Branches for start, end in zip(branch, branch[1:])
	]
	horizontal = [(key, start.Y, *sorted((start.X, end.X))) for key, start, end in lines if start.Y == end.Y]
	vertical =   [(key, start.X, *sorted((start.Y, end.Y))) for key, start, end in lines if start.X == end.X]
	return sum(
		1 for key, y, lowX, highX in horizontal for other, x, lowY, highY in vertical
		if key != other and lowX < x < highX and lowY < y < highY
	)


def overlapCount(routes: Mapping[object, Route]) -> int:
	"""
	Count the pairs of lines of different routes, which are on top of each other.

	:param routes: The routes.
	:returns:      Number of pairs.
	"""
	lines = [
		(key, min(start.X, end.X), min(start.Y, end.Y), max(start.X, end.X), max(start.Y, end.Y))
		for key, route in routes.items() for branch in route.Branches for start, end in zip(branch, branch[1:])
	]
	count = 0
	for number, (key, lowX, lowY, highX, highY) in enumerate(lines):
		for other, otherLowX, otherLowY, otherHighX, otherHighY in lines[number + 1:]:
			width =  min(highX, otherHighX) - max(lowX, otherLowX)
			height = min(highY, otherHighY) - max(lowY, otherLowY)
			if key != other and ((width > 1e-3 and abs(height) < 1e-3) or (height > 1e-3 and abs(width) < 1e-3)):
				count += 1

	return count


def cheapestRoute(boxes: list[Box], connector: Connector, buffer: int, stubLength: int, bendPenalty: int) -> float:
	"""
	Return the lowest cost of a connector's route for length and bends, by a plain Dijkstra search on a dense grid.

	The grid has a line on every coordinate, at which a shortest route may run: at the buffer of each box and at the stub
	of each terminal. It's independent of the router's visibility graph and search.

	:param boxes:       The solid boxes.
	:param connector:   The connector.
	:param buffer:      Distance of the routes to the boxes.
	:param stubLength:  Length of the straight line at each terminal.
	:param bendPenalty: Cost of a bend.
	:returns:           The cost, including the stubs.
	"""
	grown =     [(minX - buffer, minY - buffer, maxX + buffer, maxY + buffer) for minX, minY, maxX, maxY in boxes]
	headings =  list(DIRECTIONS)
	stubs =     {}
	for terminal in (*connector.Sources, *connector.Destinations):
		dx, dy =          DIRECTIONS[terminal.Side]
		stubs[terminal] = (terminal.Point.X + dx * stubLength, terminal.Point.Y + dy * stubLength)

	xs = sorted({x for box in grown for x in (box[0], box[2])} | {x for x, _ in stubs.values()})
	ys = sorted({y for box in grown for y in (box[1], box[3])} | {y for _, y in stubs.values()})

	def isFree(lowX: float, lowY: float, highX: float, highY: float) -> bool:
		"""
		Nested function checking, if a line passes no box.

		:param lowX:  Smallest x-coordinate.
		:param lowY:  Smallest y-coordinate.
		:param highX: Largest x-coordinate.
		:param highY: Largest y-coordinate.
		:returns:     ``True``, if the line is free.
		"""
		return not any(minX < highX and maxX > lowX and minY < highY and maxY > lowY for minX, minY, maxX, maxY in grown)

	goals = {}
	for terminal in connector.Destinations:
		x, y = stubs[terminal]
		if isFree(x, y, x, y):
			goals.setdefault((bisect_left(xs, x), bisect_left(ys, y)), set()).add(headings[headings.index(terminal.Side) ^ 2])

	costs = {}
	heap =  []
	for terminal in connector.Sources:
		x, y = stubs[terminal]
		if isFree(x, y, x, y):
			state =        (bisect_left(xs, x), bisect_left(ys, y), headings.index(terminal.Side))
			costs[state] = 0
			heappush(heap, (0, False, state))

	while len(heap) > 0:
		cost, isGoal, state = heappop(heap)
		if isGoal:
			return cost + 2 * stubLength
		elif cost > costs[state]:
			continue

		column, row, heading = state
		for side in goals.get((column, row), ()):
			turn = (headings.index(side) - heading) % 4
			if turn != 2:
				heappush(heap, (cost + (0 if turn == 0 else bendPenalty), True, state))

		for turn in (0, 1, 3):
			nextHeading = (heading + turn) % 4
			dx, dy =      DIRECTIONS[headings[nextHeading]]
			nextColumn = column + dx
			nextRow =    row + dy
			if not (0 <= nextColumn < len(xs) and 0 <= nextRow < len(ys)):
				continue

			lowX, highX = sorted((xs[column], xs[nextColumn]))
			lowY, highY = sorted((ys[row], ys[nextRow]))
			if not isFree(lowX, lowY, highX, highY):
				continue

			nextState = (nextColumn, nextRow, nextHeading)
			nextCost =  cost + highX - lowX + highY - lowY + (0 if turn == 0 else bendPenalty)
			if nextCost < costs.get(nextState, float("inf")):
				costs[nextState] = nextCost
				heappush(heap, (nextCost, False, nextState))

	return float("inf")
