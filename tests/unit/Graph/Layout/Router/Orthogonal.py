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
Unit tests for :mod:`pyTooling.Graph.Layout.Router.Orthogonal`: routes around obstacles.
"""
from pyTooling.Cartesian2D                     import Point2D, BoundingBox2D
from pyTooling.Graph.Layout                    import PortSide
from pyTooling.Graph.Layout.Router             import DuplicateObstacleError, DuplicateConnectionError, ObstacleKind, \
                                                      Terminal, candidateTerminals
from pyTooling.Graph.Layout.Router.Connections import Connector, Net, ConnectorRoute, NetRoute, \
                                                      UnroutableConnectionWarning, UnreachedSinksWarning
from pyTooling.Graph.Layout.Router.Orthogonal  import OrthogonalRouter
from pyTooling.Testing                         import Testcase
from pyTooling.Warning                         import UnhandledCriticalWarningError, WarningCollector

from tests.unit.Graph.Layout.Router.Scenes     import SYMMETRIES, cheapestRoute, createConnectors, createRouter, \
                                                      crossingCount, pin, randomBoxes, randomNets, randomPairs, \
                                                      transform, violations


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def coordinates(route: ConnectorRoute) -> list[tuple[float, float]]:
	"""
	Return the coordinates of a route's points.

	:param route: The route.
	:returns:     The coordinates, in a list.
	"""
	return [(point.X, point.Y) for point in route.Points]


class Obstacles(Testcase):
	def test_AddObstacle(self) -> None:
		router = OrthogonalRouter()
		self.assertEqual(0, router.ObstacleCount)

		box =       BoundingBox2D(0, 0, 60, 30)
		solid =     router.AddObstacle("a", box)
		container = router.AddObstacle("b", box, ObstacleKind.Container)

		self.assertEqual("a", solid.Key)
		self.assertIs(box, solid.BoundingBox)
		self.assertIs(ObstacleKind.Solid, solid.Kind)
		self.assertIs(ObstacleKind.Container, container.Kind)
		self.assertEqual((solid, container), router.Obstacles)
		self.assertEqual(2, router.ObstacleCount)

	def test_AddObstacle_Duplicate(self) -> None:
		router = OrthogonalRouter()
		first =  router.AddObstacle("a", BoundingBox2D(0, 0, 60, 30))

		with self.assertRaises(DuplicateObstacleError) as context:
			router.AddObstacle("a", BoundingBox2D(100, 0, 160, 30))
		self.assertEqual("Obstacle 'a' already exists in the router.", str(context.exception))
		self.assertEqual((first, ), router.Obstacles)


class Parameters(Testcase):
	def test_Router_Distances(self) -> None:
		for name in ("buffer", "stubLength", "nudgeSpacing"):
			for value, exceptionType, message in (
				(None, ValueError, f"Parameter '{name}' is None."),
				("1",  TypeError,  f"Parameter '{name}' is not of type 'float' or 'int'."),
				(0,    ValueError, f"Parameter '{name}' isn't positive.")
			):
				with self.subTest(message=message):
					with self.assertRaises(exceptionType) as context:
						OrthogonalRouter(**{name: value})
					self.assertEqual(message, str(context.exception))

	def test_Router_Penalties(self) -> None:
		for name in ("bendPenalty", "crossingPenalty", "sharePenalty", "containerPenalty"):
			for value, exceptionType, message in (
				(None, ValueError, f"Parameter '{name}' is None."),
				("1",  TypeError,  f"Parameter '{name}' is not of type 'float' or 'int'."),
				(-1,   ValueError, f"Parameter '{name}' is negative.")
			):
				with self.subTest(message=message):
					with self.assertRaises(exceptionType) as context:
						OrthogonalRouter(**{name: value})
					self.assertEqual(message, str(context.exception))

	def test_Router_ShortStub(self) -> None:
		with self.assertRaises(ValueError) as context:
			OrthogonalRouter(buffer=10, stubLength=9)
		self.assertEqual("Parameter 'stubLength' is less than parameter 'buffer'.", str(context.exception))

	def test_Route(self) -> None:
		router = OrthogonalRouter()
		for connections, exceptionType, message in (
			(None,  ValueError, "Parameter 'connections' is None."),
			(5,     TypeError,  "Parameter 'connections' is not iterable."),
			(["a"], TypeError,  "Element of parameter 'connections' is not of type 'Connector' or 'Net'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					router.Route(connections)
				self.assertEqual(message, str(context.exception))

	def test_Route_ReroutingPasses(self) -> None:
		for passes, exceptionType, message in (
			(None, ValueError, "Parameter 'reroutingPasses' is None."),
			(1.0,  TypeError,  "Parameter 'reroutingPasses' is not of type 'int'."),
			(-1,   ValueError, "Parameter 'reroutingPasses' is negative.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					OrthogonalRouter().Route([], reroutingPasses=passes)
				self.assertEqual(message, str(context.exception))

	def test_Route_Nudge(self) -> None:
		for nudge, exceptionType, message in (
			(None, ValueError, "Parameter 'nudge' is None."),
			(1,    TypeError,  "Parameter 'nudge' is not of type 'bool'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					OrthogonalRouter().Route([], nudge=nudge)
				self.assertEqual(message, str(context.exception))

	def test_Route_Duplicate(self) -> None:
		router, (a, b) = createRouter([(0, 0, 60, 30), (200, 80, 260, 110)])
		connector =      Connector("a->b", *candidateTerminals(a, b))

		with self.assertRaises(DuplicateConnectionError) as context:
			router.Route([connector, connector])
		self.assertEqual("Connection 'a->b' is given twice.", str(context.exception))

	def test_Route_Empty(self) -> None:
		self.assertEqual({}, OrthogonalRouter().Route([]))


class SingleRoutes(Testcase):
	def test_NoObstacle(self) -> None:
		source =      Terminal(Point2D(0, 0), PortSide.East)
		destination = Terminal(Point2D(100, 50), PortSide.North)
		route =       OrthogonalRouter().Route([Connector("a", [source], [destination])])["a"]

		self.assertEqual([(0, 0), (100, 0), (100, 50)], coordinates(route))
		self.assertIs(source, route.SourceTerminal)
		self.assertIs(destination, route.DestinationTerminal)

	def test_Straight(self) -> None:
		router, solids = createRouter([(0, 0, 60, 30), (200, 10, 260, 40)])
		route =          router.Route(createConnectors(solids, [(0, 1)]))[0]

		self.assertEqual([(60, 20), (200, 20)], coordinates(route))

	def test_Straight_NarrowGap(self) -> None:
		"""The gap has no room for two stubs."""
		router, solids = createRouter([(0, 0, 60, 30), (70, 10, 130, 40)])
		route =          router.Route(createConnectors(solids, [(0, 1)]))[0]

		self.assertEqual([(60, 20), (70, 20)], coordinates(route))

	def test_Straight_NarrowGap_Crossed(self) -> None:
		"""Without a way around, a straight line crosses a route found before."""
		router, solids =  createRouter([(0, 0, 60, 30), (75, 0, 135, 30)])
		a, b =            solids
		top =    Terminal(Point2D(67, 10), PortSide.South)
		bottom = Terminal(Point2D(67, 20), PortSide.North)
		routes =  router.Route([
			Connector("horizontal", [pin(a, PortSide.East, 15)], [pin(b, PortSide.West, 15)]),
			Connector("vertical", [top], [bottom])
		])

		self.assertEqual([(60, 15), (75, 15)], coordinates(routes["horizontal"]))
		self.assertEqual([(67, 10), (67, 20)], coordinates(routes["vertical"]))

	def test_Straight_CloseBox(self) -> None:
		"""A straight line keeps half a buffer to other boxes."""
		for top, bends in ((25, 0), (24, 4)):
			with self.subTest(top=top):
				router, (a, b, _) = createRouter([(0, 0, 60, 40), (200, 0, 260, 40), (100, top, 150, 60)])
				route =             router.Route([Connector(1, [pin(a, PortSide.East, 20)], [pin(b, PortSide.West, 20)])])[1]

				self.assertEqual(bends, route.BendCount)
				self.assertEqual([], violations(router, {1: route}))

	def test_AroundBox(self) -> None:
		"""The route bends around the box, a buffer away from it."""
		router, (a, b, _) = createRouter([(0, 0, 60, 40), (200, 0, 260, 40), (100, -20, 150, 60)], buffer=8, stubLength=9)
		route =             router.Route([Connector(1, [pin(a, PortSide.East, 20)], [pin(b, PortSide.West, 20)])])[1]

		self.assertEqual(4, route.BendCount)
		self.assertEqual(140 + 2 * 48, route.Length)
		self.assertIn(route.Points[2].Y, (-28, 68))

	def test_OneBend_SharedStubEnd(self) -> None:
		"""The stubs of both terminals end at the same place."""
		router, (a, b) = createRouter([(0, 0, 60, 40), (62, 32, 122, 72)])
		route =          router.Route([Connector(1, [pin(a, PortSide.East, 20)], [pin(b, PortSide.North, 10)])])[1]

		self.assertEqual([(60, 20), (72, 20), (72, 32)], coordinates(route))

	def test_SelfLoop(self) -> None:
		router, solids = createRouter([(0, 0, 60, 40)])
		route =          router.Route(createConnectors(solids, [(0, 0)]))[0]

		self.assertIsNot(route.SourceTerminal.Side, route.DestinationTerminal.Side)
		self.assertEqual(3, route.BendCount)
		self.assertEqual([], violations(router, {0: route}))

	def test_SelfLoop_SameSide(self) -> None:
		"""Two pins on one side of a box are connected by a loop beside it."""
		router, (a, ) = createRouter([(0, 0, 60, 40)])
		route =         router.Route([Connector(1, [pin(a, PortSide.East, 10)], [pin(a, PortSide.East, 30)])])[1]

		self.assertEqual([(60, 10), (72, 10), (72, 30), (60, 30)], coordinates(route))

	def test_FixedSides(self) -> None:
		"""Pins on the sides facing away from each other: around both boxes."""
		router, (a, b) = createRouter([(0, 0, 60, 40), (200, 0, 260, 40)])
		route =          router.Route([Connector(1, [pin(a, PortSide.West, 20)], [pin(b, PortSide.East, 20)])])[1]

		self.assertEqual(4, route.BendCount)
		self.assertEqual([], violations(router, {1: route}))

	def test_CloseCoordinates(self) -> None:
		"""Lines, which differ by a rounding error only, are one line."""
		router, solids = createRouter([(0, 0, 60, 40), (100, 100, 160, 140), (300.0000001, 100.0000001, 360, 140)])
		route =          router.Route(createConnectors(solids, [(0, 2)]))[0]

		self.assertEqual([], violations(router, {0: route}))

	def test_Coordinates_NotRounded(self) -> None:
		"""A route ends exactly at its terminals, and its lines at them are exactly horizontal or vertical."""
		router, (a, b) = createRouter([(0.1, 0.2, 60.3, 40.7), (200.123456789, 100.987654321, 260, 140)])
		source =      pin(a, PortSide.East, 1 / 3)
		destination = pin(b, PortSide.West, 1 / 7)
		points =      router.Route([Connector(1, [source], [destination])])[1].Points

		self.assertEqual((source.Point.X, source.Point.Y), (points[0].X, points[0].Y))
		self.assertEqual((destination.Point.X, destination.Point.Y), (points[-1].X, points[-1].Y))
		self.assertEqual(points[0].Y, points[1].Y)
		self.assertEqual(points[-1].Y, points[-2].Y)

	def test_Cheapest(self) -> None:
		"""For length and bends, no route is cheaper: compared with a plain search on a dense grid."""
		for seed in (1, 2, 3):
			boxes =          randomBoxes(12, seed)
			router, solids = createRouter(boxes)
			for connector in createConnectors(solids, randomPairs(12, 12, seed)):
				source =      connector.Sources[0].Owner
				destination = connector.Destinations[0].Owner
				if source is destination:
					continue

				with self.subTest(seed=seed, source=source.Key, destination=destination.Key):
					route =    router.Route([connector])[connector.Key]
					cost =     route.Length + 40 * route.BendCount
					cheapest = cheapestRoute(boxes, connector, 10, 12, 40)

					if route.BendCount == 0:
						self.assertLessEqual(cost, cheapest)
					else:
						self.assertAlmostEqual(cheapest, cost, places=2)

	def test_AnyDirection(self) -> None:
		"""In a mirrored or turned scene, each connector has a route of the same length and number of bends."""
		boxes = randomBoxes(16, 5)
		pairs = randomPairs(20, 16, 5)
		costs = {}
		for name, symmetry in SYMMETRIES.items():
			router, solids = createRouter([transform(box, symmetry) for box in boxes])
			for connector in createConnectors(solids, pairs):
				with self.subTest(symmetry=name, connector=connector.Key):
					route = router.Route([connector])[connector.Key]
					cost =  route.Length + 40 * route.BendCount
					self.assertEqual(costs.setdefault(connector.Key, cost), cost)


class ManyRoutes(Testcase):
	def test_Order(self) -> None:
		"""The result has the order of the connectors, not of their routing."""
		router, solids = createRouter(randomBoxes(9, 1))
		connectors =     createConnectors(solids, [(0, 8), (0, 1), (3, 5)])
		self.assertEqual([0, 1, 2], list(router.Route(iter(connectors))))

	def test_Repeated(self) -> None:
		"""Routing again gives the same routes: nothing is left of the first run."""
		router, solids = createRouter(randomBoxes(9, 1))
		connectors = createConnectors(solids, randomPairs(12, 9, 1))
		first =      router.Route(connectors)
		second =     router.Route(connectors)

		for key, route in first.items():
			self.assertEqual(coordinates(route), coordinates(second[key]))

	def test_Random(self) -> None:
		for seed in range(1, 6):
			for name in ("original", "turned 90"):
				with self.subTest(seed=seed, symmetry=name):
					router, solids = createRouter([transform(box, SYMMETRIES[name]) for box in randomBoxes(16, seed)])
					routes =         router.Route(createConnectors(solids, randomPairs(30, 16, seed)))

					self.assertEqual(30, len(routes))
					self.assertEqual([], violations(router, routes))

	def test_Crossing_Avoided(self) -> None:
		"""A way around without a crossing is taken, if it's cheaper than the crossing penalty."""
		boxes = [(0, 0, 60, 40), (300, 0, 360, 40), (150, -60, 210, -40), (150, 80, 210, 100)]
		for penalty, crossings in ((0, 1), (2000, 0)):
			with self.subTest(penalty=penalty):
				router, solids = createRouter(boxes, crossingPenalty=penalty)
				routes =         router.Route([
					Connector("vertical",   [pin(solids[2], PortSide.South, 30)], [pin(solids[3], PortSide.North, 30)]),
					Connector("horizontal", [pin(solids[0], PortSide.East, 20)],  [pin(solids[1], PortSide.West, 20)])
				])

				self.assertEqual(crossings, crossingCount(routes))
				self.assertEqual([], violations(router, routes))

	def test_Crossing_Stub(self) -> None:
		"""The stub of a route found before is a part of it: crossing it costs, too."""
		boxes =          [(0, 0, 60, 40), (30, 80, 90, 120), (-100, 60, -40, 100), (120, -30, 180, 10)]
		router, solids = createRouter(boxes, crossingPenalty=1000)
		routes =         router.Route([
			Connector("down",   [pin(solids[0], PortSide.South, 45)], [pin(solids[1], PortSide.North, 15)]),
			Connector("across", [pin(solids[2], PortSide.East, 5)],   [pin(solids[3], PortSide.West, 35)])
		])

		self.assertEqual(0, crossingCount(routes))
		self.assertEqual([], violations(router, routes))

	def test_Crossing_LongStub(self) -> None:
		"""A stub beside a small box is crossed in front of the box' buffer and behind it."""
		boxes =          [(0, 0, 60, 40), (75, 25, 80, 30), (200, -200, 260, -160), (68, -100, 72, -80), (68, 60, 72, 80)]
		router, solids = createRouter(boxes, buffer=6, stubLength=30, crossingPenalty=0)
		routes =         router.Route([
			Connector("down",  [pin(solids[3], PortSide.South, 2)], [pin(solids[4], PortSide.North, 2)]),
			Connector("right", [pin(solids[0], PortSide.East, 20)], [pin(solids[2], PortSide.West, 20)])
		])

		self.assertEqual(2, len(routes))
		self.assertEqual([], violations(router, routes))

	def test_Sharing_Avoided(self) -> None:
		"""Two connectors with the same ends take different lines, if running on top of each other is expensive."""
		boxes = [(0, 0, 60, 40), (300, 100, 360, 140), (150, 45, 200, 95)]
		for penalty in (0, 100):
			with self.subTest(penalty=penalty):
				router, solids = createRouter(boxes, sharePenalty=penalty, crossingPenalty=0)
				routes =         router.Route([
					Connector(number, [pin(solids[0], PortSide.East, offset)], [pin(solids[1], PortSide.West, offset)])
					for number, offset in enumerate((10, 20))
				], nudge=False)
				verticals =      [
					{first.X for first, second in zip(route.Points, route.Points[1:]) if first.X == second.X}
					for route in routes.values()
				]

				self.assertEqual(penalty == 0, len(verticals[0] & verticals[1]) > 0)


class Rerouting(Testcase):
	def test_CrossingRemoved(self) -> None:
		"""
		The first connector passes the box in the middle below, which is a bit shorter, and the second one has to cross it.
		Routed again, the first one passes above.
		"""
		boxes =          [(0, 0, 60, 40), (300, 0, 360, 40), (150, -20, 210, 50), (150, 400, 210, 440)]
		router, solids = createRouter(boxes)
		connections =    [
			Connector("first",  [pin(solids[0], PortSide.East, 20)], [pin(solids[1], PortSide.West, 20)]),
			Connector("second", [pin(solids[2], PortSide.South, 30)], [pin(solids[3], PortSide.North, 30)])
		]
		counts =         []
		for passes in (0, 1):
			routes = router.Route(connections, reroutingPasses=passes)
			counts.append(crossingCount(routes))
			self.assertEqual([], violations(router, routes))

		self.assertEqual([1, 0], counts)

	def test_Random(self) -> None:
		"""Rerouting removes crossings in total, and leaves all invariants."""
		crossings = {0: 0, 1: 0, 3: 0}
		for seed in range(1, 9):
			router, solids = createRouter(randomBoxes(16, seed))
			connections =    [*createConnectors(solids, randomPairs(20, 16, seed)), *randomNets(solids, 5, seed)]
			for passes in crossings:
				with self.subTest(seed=seed, passes=passes):
					routes =             router.Route(connections, reroutingPasses=passes)
					crossings[passes] += crossingCount(routes)

					self.assertEqual(25, len(routes))
					self.assertEqual([], violations(router, routes))

		self.assertLess(crossings[1], crossings[0])

	def test_CostsRestored(self) -> None:
		"""Releasing all routes leaves the costs of an empty graph."""
		router, solids = createRouter(randomBoxes(9, 2))
		connectors =     createConnectors(solids, randomPairs(12, 9, 2))
		graph, _ =       router._CreateGraph([terminal for connector in connectors for terminal in connector.Terminals])
		costTo =   list(graph._costTo)
		costFrom = list(graph._costFrom)
		polylines =      [
			[(round(point.X * 1024), round(point.Y * 1024)) for point in route.Points]
			for route in router.Route(connectors, nudge=False).values()
		]
		for polyline in polylines:
			graph.Occupy(polyline)
		self.assertNotEqual(costTo, graph._costTo)

		for polyline in polylines:
			graph.Release(polyline)
		self.assertEqual(costTo, graph._costTo)
		self.assertEqual(costFrom, graph._costFrom)


class Nets(Testcase):
	def test_OneSink(self) -> None:
		router, (a, b) = createRouter([(0, 0, 60, 40), (200, 80, 260, 120)])
		net =   Net("n", pin(a, PortSide.East, 20), [pin(b, PortSide.West, 20)])
		route = router.Route([net])["n"]

		self.assertIsInstance(route, NetRoute)
		self.assertIs(net, route.Net)
		self.assertEqual(1, len(route.Branches))
		self.assertEqual(net.Sinks, route.Sinks)
		self.assertEqual((), route.Junctions)
		self.assertEqual([], violations(router, {"n": route}))

	def test_Branch(self) -> None:
		"""The second sink is joined with the line to the first one."""
		router, (a, b, c) = createRouter([(0, 0, 60, 40), (200, 0, 260, 40), (100, 100, 160, 140)])
		net =   Net("n", pin(a, PortSide.East, 20), [pin(b, PortSide.West, 20), pin(c, PortSide.North, 30)])
		route = router.Route([net])["n"]

		self.assertEqual([(60, 20), (200, 20)], [(point.X, point.Y) for point in route.Branches[0]])
		self.assertEqual([(130, 20), (130, 100)], [(point.X, point.Y) for point in route.Branches[1]])
		self.assertEqual([(130, 20)], [(junction.X, junction.Y) for junction in route.Junctions])
		self.assertEqual(net.Sinks, route.Sinks)

	def test_NearestSinkFirst(self) -> None:
		"""The branches are in the order of routing, and a sink belongs to each one."""
		router, (a, b, c) = createRouter([(0, 0, 60, 40), (400, 100, 460, 140), (150, 0, 210, 40)])
		far =   pin(b, PortSide.West, 20)
		near =  pin(c, PortSide.West, 20)
		route = router.Route([Net("n", pin(a, PortSide.East, 20), [far, near])])["n"]

		self.assertEqual((near, far), route.Sinks)
		self.assertEqual([], violations(router, {"n": route}))

	def test_OwnLinesAreFree(self) -> None:
		"""The branches of a net don't avoid each other: with the highest penalties, the tree is the same."""
		trees = []
		for penalty in (0, 10000):
			router, solids = createRouter(randomBoxes(9, 3), crossingPenalty=penalty, sharePenalty=penalty)
			route =          router.Route(randomNets(solids, 1, 5))["net0"]
			trees.append([[(point.X, point.Y) for point in branch] for branch in route.Branches])

		self.assertGreater(len(trees[0]), 1)
		self.assertEqual(trees[0], trees[1])

	def test_SameSide(self) -> None:
		"""The driver and the nearest sink are on the same side of one box."""
		router, (a, b) = createRouter([(0, 0, 60, 40), (300, 0, 360, 40)])
		net =   Net("n", pin(a, PortSide.East, 10), [pin(a, PortSide.East, 30), pin(b, PortSide.West, 30)])
		route = router.Route([net])["n"]

		self.assertEqual(2, len(route.Branches))
		self.assertEqual([], violations(router, {"n": route}))

	def test_ShortFirstBranch(self) -> None:
		"""The first branch has no room for its stubs: the second one starts on it nevertheless."""
		router, (a, b, c) = createRouter([(0, 0, 60, 40), (81, 0, 141, 40), (40, 100, 100, 140)])
		net =   Net("n", pin(a, PortSide.East, 20), [pin(b, PortSide.West, 20), pin(c, PortSide.North, 31)])
		route = router.Route([net])["n"]

		self.assertEqual(21, abs(route.Branches[0][0].X - route.Branches[0][-1].X))
		self.assertEqual(2, len(route.Branches))
		self.assertEqual([], violations(router, {"n": route}))

	def test_BeforeConnectors(self) -> None:
		"""Nets are routed first: a connector goes around the net."""
		boxes =          [(0, 0, 60, 40), (300, 0, 360, 40), (150, -60, 210, -40), (150, 80, 210, 100)]
		router, solids = createRouter(boxes, crossingPenalty=2000)
		routes =         router.Route([
			Connector("vertical", [pin(solids[2], PortSide.South, 30)], [pin(solids[3], PortSide.North, 30)]),
			Net("net", pin(solids[0], PortSide.East, 20), [pin(solids[1], PortSide.West, 20)])
		])

		self.assertEqual(["vertical", "net"], list(routes))
		self.assertEqual(0, routes["net"].BendCount)
		self.assertGreater(routes["vertical"].BendCount, 0)

	def test_Random(self) -> None:
		"""Every net reaches all sinks, with containers and connectors around."""
		for seed in range(1, 21):
			for name in ("original", "mirrored at x = y"):
				with self.subTest(seed=seed, symmetry=name):
					symmetry =   SYMMETRIES[name]
					boxes =      randomBoxes(16, seed, 170, 130)
					containers = [(-15, -15, 290, 210)]
					router, solids = createRouter(
						[transform(box, symmetry) for box in boxes], [transform(box, symmetry) for box in containers]
					)
					nets =   randomNets(solids, 8, seed)
					routes = router.Route([*createConnectors(solids, randomPairs(10, 16, seed)), *nets])

					self.assertEqual(18, len(routes))
					self.assertEqual([], violations(router, routes))
					for net in nets:
						self.assertEqual(set(net.Sinks), set(routes[net.Key].Sinks))

	def test_UnreachedSink(self) -> None:
		"""The other sinks are joined, and the warning names the one, which isn't."""
		router, (a, b, _) = createRouter([(0, 0, 60, 40), (300, 0, 360, 40), (280, 60, 380, 100)])
		blocked = pin(b, PortSide.South, 30)
		free =    pin(b, PortSide.West, 20)
		net =     Net("n", pin(a, PortSide.East, 20), [blocked, free])
		with WarningCollector() as warnings:
			routes = router.Route([net])

		self.assertEqual((free, ), routes["n"].Sinks)
		self.assertEqual(1, len(warnings.Warnings))
		warning = warnings.Warnings[0]
		self.assertIsInstance(warning, UnreachedSinksWarning)
		self.assertIs(net, warning.Net)
		self.assertEqual((blocked, ), warning.Sinks)
		self.assertEqual("Net 'n' doesn't reach 1 of 2 sinks.", str(warning))
		self.assertEqual(["No room for a stub of length 12 at <Terminal (330, 40) South>."], warning.__notes__)

	def test_Unroutable(self) -> None:
		router, (a, b, _) = createRouter([(0, 0, 60, 40), (300, 0, 360, 40), (280, 60, 380, 100)])
		net =               Net("n", pin(a, PortSide.East, 20), [pin(b, PortSide.South, 30)])
		with WarningCollector() as warnings:
			routes = router.Route([net])

		self.assertEqual({}, routes)
		self.assertEqual(1, len(warnings.Warnings))
		self.assertIsInstance(warnings.Warnings[0], UnroutableConnectionWarning)
		self.assertIs(net, warnings.Warnings[0].Connection)


class Containers(Testcase):
	def test_NotCrossed(self) -> None:
		"""A connector between two boxes in a container stays inside, one between two boxes outside stays outside."""
		boxes =     [(40, 40, 100, 80), (300, 140, 360, 180), (-100, 40, -40, 80), (440, 40, 500, 80)]
		container = (10, 10, 390, 210)
		router, solids = createRouter(boxes, [container])
		routes =         router.Route(createConnectors(solids, [(0, 1), (2, 3)]))

		self.assertEqual([], violations(router, routes))
		self.assertTrue(all(10 < point.X < 390 and 10 < point.Y < 210 for point in routes[0].Points))
		self.assertTrue(all(not (10 <= point.X <= 390 and 10 <= point.Y <= 210) for point in routes[1].Points))

	def test_CrossedOnce(self) -> None:
		"""A connector into a container crosses its border once, and never runs on it."""
		boxes =     [(100, 100, 160, 140), (400, 300, 460, 340)]
		container = (60, 60, 200, 180)
		for name, symmetry in SYMMETRIES.items():
			with self.subTest(symmetry=name):
				border =         transform(container, symmetry)
				router, solids = createRouter([transform(box, symmetry) for box in boxes], [border])
				route =          router.Route(createConnectors(solids, [(0, 1)]))[0]

				minX, minY, maxX, maxY = border
				inside =                 [minX < point.X < maxX and minY < point.Y < maxY for point in route.Points]
				self.assertEqual(1, sum(first is not second for first, second in zip(inside, inside[1:])))
				for start, end in zip(route.Points, route.Points[1:]):
					if start.X == end.X and start.X in (minX, maxX):
						self.assertFalse(min(start.Y, end.Y) < maxY and max(start.Y, end.Y) > minY)
					elif start.Y == end.Y and start.Y in (minY, maxY):
						self.assertFalse(min(start.X, end.X) < maxX and max(start.X, end.X) > minX)

	def test_LineOnBorder(self) -> None:
		"""A box outside, whose buffer is on one line with the container's border, opens no way along the border."""
		boxes =     [(100, 100, 160, 140), (210, 300, 270, 340)]
		container = (60, 60, 200, 180)
		router, (a, b) = createRouter(boxes, [container], containerPenalty=5)
		route =          router.Route([Connector(1, [pin(a, PortSide.North, 30)], [pin(b, PortSide.East, 20)])])[1]

		for start, end in zip(route.Points, route.Points[1:]):
			self.assertFalse(start.X == end.X == 200 and min(start.Y, end.Y) < 180)

	def test_FromContainer(self) -> None:
		"""A route from a container to a box inside of it doesn't cross the border."""
		router, (inner, ) = createRouter([(100, 100, 160, 140)], [(0, 0, 300, 200)])
		container = router.Obstacles[1]
		route =     router.Route([Connector(1, *candidateTerminals(container, inner))])[1]

		self.assertEqual([(130, 200), (130, 140)], coordinates(route))


class Unroutable(Testcase):
	def test_NoRoomForStub(self) -> None:
		"""The source faces a box, which is too close, and isn't its destination."""
		router, (a, _, c) = createRouter([(0, 0, 60, 40), (70, 0, 130, 40), (300, 0, 360, 40)])
		blocked = Connector("blocked", [pin(a, PortSide.East, 20)], [pin(c, PortSide.West, 20)])
		other =   Connector("other",   [pin(a, PortSide.South, 20)], [pin(c, PortSide.West, 20)])
		with WarningCollector() as warnings:
			routes = router.Route([blocked, other])

		self.assertEqual(["other"], list(routes))
		self.assertEqual(1, len(warnings.Warnings))
		warning = warnings.Warnings[0]
		self.assertIsInstance(warning, UnroutableConnectionWarning)
		self.assertIs(blocked, warning.Connection)
		self.assertEqual("Connection 'blocked' has no route.", str(warning))
		self.assertEqual(["No room for a stub of length 12 at <Terminal (60, 20) East>."], warning.__notes__)

	def test_ThinBox(self) -> None:
		"""A stub doesn't pass a box, which is thinner than the stub."""
		router, (a, _, c) = createRouter([(0, 0, 60, 40), (61, 0, 62, 40), (300, 0, 360, 40)], buffer=3)
		with WarningCollector() as warnings:
			routes = router.Route([Connector(1, [pin(a, PortSide.East, 20)], [pin(c, PortSide.West, 20)])])

		self.assertEqual({}, routes)
		self.assertEqual(1, len(warnings.Warnings))

	def test_Enclosed(self) -> None:
		"""The box is surrounded by others, whose buffers leave no gap."""
		walls =             [(-60, -80, 120, -40), (-60, 80, 120, 120), (-100, -80, -60, 120), (120, -80, 160, 120)]
		router, solids =    createRouter([(0, 0, 60, 40), (300, 0, 360, 40), *walls])
		with WarningCollector() as warnings:
			routes = router.Route(createConnectors(solids, [(0, 1)]))

		self.assertEqual({}, routes)
		self.assertEqual(1, len(warnings.Warnings))
		self.assertFalse(hasattr(warnings.Warnings[0], "__notes__"))

	def test_NoCollector(self) -> None:
		router, (a, _, c) = createRouter([(0, 0, 60, 40), (70, 0, 130, 40), (300, 0, 360, 40)])
		with self.assertRaises(UnhandledCriticalWarningError):
			router.Route([Connector(1, [pin(a, PortSide.East, 20)], [pin(c, PortSide.West, 20)])])
