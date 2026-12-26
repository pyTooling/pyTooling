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
Unit tests for :mod:`pyTooling.Graph.Layout.Router.Nudging`: parallel tracks for lines on top of each other.
"""
from pyTooling.Graph.Layout                    import PortSide
from pyTooling.Graph.Layout.Router.Connections import Connector, Net
from pyTooling.Testing                         import Testcase

from tests.unit.Graph.Layout.Router.Scenes     import SYMMETRIES, createConnectors, createRouter, crossingCount, \
                                                      overlapCount, pin, randomBoxes, randomNets, randomPairs, \
                                                      transform, violations


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Tracks(Testcase):
	def test_Order(self) -> None:
		"""Three lines beside each other: the order of the tracks adds no crossing, whatever side the routes come from."""
		boxes = [(0, 0, 60, 60), (300, 200, 360, 260), (150, 70, 200, 190)]
		for name, symmetry in SYMMETRIES.items():
			with self.subTest(symmetry=name):
				router, solids = createRouter([transform(box, symmetry) for box in boxes], sharePenalty=0)
				connectors = createConnectors(solids, [(0, 1), (0, 1), (0, 1)])
				raw =        router.Route(connectors, nudge=False)
				nudged =     router.Route(connectors)

				self.assertGreater(overlapCount(raw), 0)
				self.assertEqual(0, overlapCount(nudged))
				self.assertEqual(0, crossingCount(nudged))
				self.assertEqual([], violations(router, nudged))

	def test_Spacing(self) -> None:
		"""The lines behind the pins get the distance of the tracks, the lines at the pins stay."""
		for spacing in (4, 6, 9):
			with self.subTest(spacing=spacing):
				router, (a, b, c, d) = createRouter(
					[(0, 0, 60, 40), (0, 100, 60, 140), (300, 200, 360, 240), (300, 300, 360, 340)], sharePenalty=0,
					crossingPenalty=0, nudgeSpacing=spacing
				)
				routes =               router.Route([
					Connector("a", [pin(a, PortSide.East, 20)], [pin(c, PortSide.West, 20)]),
					Connector("b", [pin(b, PortSide.East, 20)], [pin(d, PortSide.West, 20)])
				])
				verticals =            sorted(route.Points[1].X for route in routes.values())

				self.assertEqual([], violations(router, routes))
				self.assertEqual(0, overlapCount(routes))
				self.assertGreaterEqual(verticals[1] - verticals[0], spacing - 1e-3)

	def test_NarrowGap(self) -> None:
		"""Between two boxes, the tracks are closer to each other than their usual distance."""
		router, solids = createRouter(
			[(0, 0, 200, 40), (0, 62, 200, 102), (-100, 0, -40, 102), (240, 0, 300, 102)], sharePenalty=0, crossingPenalty=0
		)
		routes =         router.Route([
			Connector(number, [pin(solids[2], PortSide.East, offset)], [pin(solids[3], PortSide.West, offset)])
			for number, offset in enumerate((45, 48, 51, 54))
		])

		self.assertEqual(0, overlapCount(routes))
		self.assertEqual([], violations(router, routes))

	def test_Slide(self) -> None:
		"""Two connectors between the same boxes: free terminals slide apart, pins at one place stay."""
		router, solids = createRouter([(0, 0, 60, 40), (200, 0, 260, 40)])
		for name, source, destination in (
			("free", None, None),
			("pin",  pin(solids[0], PortSide.East, 20), pin(solids[1], PortSide.West, 20))
		):
			with self.subTest(terminals=name):
				if source is None:
					connectors = createConnectors(solids, [(0, 1), (0, 1)])
				else:
					connectors = [Connector(number, [source], [destination]) for number in range(2)]

				routes =  router.Route(connectors)
				heights = {route.Points[0].Y for route in routes.values()}

				self.assertEqual([], violations(router, routes))
				self.assertEqual({20} if name == "pin" else heights, heights)
				self.assertEqual(0 if name == "free" else 1, overlapCount(routes))

	def test_Container(self) -> None:
		"""No line is moved over a container's border."""
		boxes =     [(40, 40, 100, 80), (300, 40, 360, 80), (40, 130, 100, 170), (300, 130, 360, 170)]
		container = (14, 14, 386, 196)
		router, solids = createRouter(boxes, [container], sharePenalty=0, crossingPenalty=0)
		routes =         router.Route(createConnectors(solids, [(0, 3), (0, 3), (0, 3), (1, 2), (1, 2), (1, 2), (0, 2)]))

		self.assertEqual([], violations(router, routes))
		for route in routes.values():
			self.assertTrue(all(14 < point.X < 386 and 14 < point.Y < 196 for point in route.Points))

	def test_Random(self) -> None:
		for seed in range(1, 11):
			with self.subTest(seed=seed):
				router, solids = createRouter(randomBoxes(16, seed))
				connectors = createConnectors(solids, randomPairs(30, 16, seed))
				raw =        router.Route(connectors, nudge=False)
				nudged =     router.Route(connectors)

				self.assertEqual(list(raw), list(nudged))
				self.assertEqual([], violations(router, raw))
				self.assertEqual([], violations(router, nudged))
				self.assertLessEqual(overlapCount(nudged), overlapCount(raw) // 5)

	def test_UShape(self) -> None:
		"""Both sides of a short U-turn are close to each other: moved to one track, the route would lose its stub."""
		boxes =          [(400, 25, 409, 60), (0, 123, 55, 150), (200, 27, 380, 60)]
		router, solids = createRouter(boxes, buffer=2, stubLength=2)
		routes =         router.Route(createConnectors(solids, [(0, 1), (1, 0), (0, 2), (0, 1)]))

		self.assertEqual([], violations(router, routes))


class Nets(Testcase):
	def test_Random(self) -> None:
		"""Nudging keeps each net one tree, and its pins at their places."""
		for seed in range(1, 21):
			with self.subTest(seed=seed):
				router, solids = createRouter(randomBoxes(16, seed, 130, 90))
				nets =        randomNets(solids, 10, seed)
				connections = [*createConnectors(solids, randomPairs(10, 16, seed)), *nets]
				raw =         router.Route(connections, nudge=False)
				nudged =      router.Route(connections)

				self.assertEqual([], violations(router, raw))
				self.assertEqual([], violations(router, nudged))
				self.assertLess(overlapCount(nudged), overlapCount(raw))
				for net in nets:
					self.assertEqual(raw[net.Key].Sinks, nudged[net.Key].Sinks)

	def test_Junction(self) -> None:
		"""A junction moves with the line it's on."""
		boxes =                [(0, 0, 60, 40), (300, 200, 360, 240), (300, 100, 360, 140), (0, 60, 60, 100)]
		router, (a, b, c, d) = createRouter(boxes, sharePenalty=0, crossingPenalty=0)
		connections =          [
			Net("net", pin(a, PortSide.East, 20), [pin(b, PortSide.West, 20), pin(c, PortSide.West, 20)]),
			Connector("connector", [pin(d, PortSide.East, 20)], [pin(b, PortSide.West, 30)])
		]
		raw =    router.Route(connections, nudge=False)
		nudged = router.Route(connections)

		self.assertGreater(overlapCount(raw), 0)
		self.assertEqual(0, overlapCount(nudged))
		self.assertEqual(1, len(nudged["net"].Junctions))
		self.assertEqual([], violations(router, nudged))
