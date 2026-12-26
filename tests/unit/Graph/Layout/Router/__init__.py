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
Unit tests for :mod:`pyTooling.Graph.Layout.Router`: the obstacles and terminals of the connector router.
"""
from pyTooling.Cartesian2D         import Point2D, BoundingBox2D
from pyTooling.Graph.Layout        import LayoutError, PortSide
from pyTooling.Graph.Layout.Router import ObstacleKind, Obstacle, Terminal, candidateTerminals
from pyTooling.Testing             import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def places(terminals: tuple[Terminal, ...]) -> list[tuple[float, float, PortSide]]:
	"""
	Return the points and sides of terminals.

	:param terminals: The terminals.
	:returns:         Coordinates and side of each terminal, in a list of 3-tuples.
	"""
	return [(terminal.Point.X, terminal.Point.Y, terminal.Side) for terminal in terminals]


class Obstacles(Testcase):
	def test_Obstacle(self) -> None:
		box =      BoundingBox2D(0, 10, 60, 40)
		obstacle = Obstacle("a", box)

		self.assertEqual("a", obstacle.Key)
		self.assertIs(box, obstacle.BoundingBox)
		self.assertIs(ObstacleKind.Solid, obstacle.Kind)
		self.assertEqual("<Obstacle Solid 'a' (0, 10)-(60, 40)>", repr(obstacle))

	def test_Container(self) -> None:
		self.assertIs(ObstacleKind.Container, Obstacle(1, BoundingBox2D(0, 0, 1, 1), ObstacleKind.Container).Kind)

	def test_Parameters(self) -> None:
		box = BoundingBox2D(0, 0, 1, 1)
		for arguments, exceptionType, message in (
			((None, box),        ValueError, "Parameter 'key' is None."),
			(([], box),          TypeError,  "Parameter 'key' is not hashable."),
			(("a", None),        ValueError, "Parameter 'boundingBox' is None."),
			(("a", (0, 0)),      TypeError,  "Parameter 'boundingBox' is not of type 'BoundingBox2D'."),
			(("a", box, None),   ValueError, "Parameter 'kind' is None."),
			(("a", box, "Any"),  TypeError,  "Parameter 'kind' is not of type 'ObstacleKind'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					Obstacle(*arguments)
				self.assertEqual(message, str(context.exception))


class Terminals(Testcase):
	def test_Terminal(self) -> None:
		point =    Point2D(60, 20)
		terminal = Terminal(point, PortSide.East)

		self.assertIs(point, terminal.Point)
		self.assertIs(PortSide.East, terminal.Side)
		self.assertIsNone(terminal.Owner)
		self.assertIsNone(terminal.Slide)
		self.assertEqual("<Terminal (60, 20) East>", repr(terminal))

	def test_Slide(self) -> None:
		self.assertEqual((5, 35), Terminal(Point2D(60, 20), PortSide.East, slide=(5, 35)).Slide)
		self.assertEqual((55, 65), Terminal(Point2D(60, 20), PortSide.South, slide=(55, 65)).Slide)

	def test_Slide_Parameters(self) -> None:
		noRange = "Parameter 'slide' is not a tuple of two numbers."
		outside = "Parameter 'point' is outside of the range given by parameter 'slide'."
		for side, slide, exceptionType, message in (
			(PortSide.East,  5,          TypeError,  noRange),
			(PortSide.East,  [5, 35],    TypeError,  noRange),
			(PortSide.East,  (5, 6, 35), TypeError,  noRange),
			(PortSide.East,  ("5", 35),  TypeError,  noRange),
			(PortSide.East,  (25, 35),   ValueError, outside),
			(PortSide.North, (5, 35),    ValueError, outside)
		):
			with self.subTest(side=side.name, slide=slide):
				with self.assertRaises(exceptionType) as context:
					Terminal(Point2D(60, 20), side, slide=slide)
				self.assertEqual(message, str(context.exception))

	def test_Owner(self) -> None:
		obstacle = Obstacle("a", BoundingBox2D(0, 0, 60, 40))
		for x, y, side in (
			(60, 40, PortSide.East),
			(60, 40, PortSide.South),
			(0,  5,  PortSide.West),
			(5,  0,  PortSide.North)
		):
			with self.subTest(side=side.name):
				self.assertIs(obstacle, Terminal(Point2D(x, y), side, owner=obstacle).Owner)

	def test_Owner_NotOnSide(self) -> None:
		obstacle = Obstacle("a", BoundingBox2D(0, 0, 60, 40))
		for x, y, side in ((0, 5, PortSide.East), (60, 41, PortSide.East), (5, 0, PortSide.South), (30, 20, PortSide.West)):
			with self.subTest(side=side.name, x=x, y=y):
				with self.assertRaises(LayoutError) as context:
					Terminal(Point2D(x, y), side, owner=obstacle)
				self.assertEqual(f"Terminal isn't on side '{side.name}' of its owner.", str(context.exception))
				self.assertIsInstance(context.exception.__cause__, ValueError)

	def test_Owner_Inwards(self) -> None:
		container = Obstacle("a", BoundingBox2D(0, 0, 60, 40), ObstacleKind.Container)
		for x, y, side in ((0, 5, PortSide.East), (60, 5, PortSide.West), (5, 0, PortSide.South), (5, 40, PortSide.North)):
			with self.subTest(side=side.name):
				self.assertIs(container, Terminal(Point2D(x, y), side, owner=container).Owner)

		with self.assertRaises(LayoutError):
			Terminal(Point2D(30, 20), PortSide.East, owner=container)

	def test_Parameters(self) -> None:
		point = Point2D(0, 0)
		for arguments, keywords, exceptionType, message in (
			((None, PortSide.East),   {},             ValueError, "Parameter 'point' is None."),
			(((0, 0), PortSide.East), {},             TypeError,  "Parameter 'point' is not of type 'Point2D'."),
			((point, None),           {},             ValueError, "Parameter 'side' is None."),
			((point, "East"),         {},             TypeError,  "Parameter 'side' is not of type 'PortSide'."),
			((point, PortSide.East),  {"owner": "a"}, TypeError,  "Parameter 'owner' is not of type 'Obstacle'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					Terminal(*arguments, **keywords)
				self.assertEqual(message, str(context.exception))

	def test_BoxSides(self) -> None:
		obstacle =  Obstacle("a", BoundingBox2D(0, 0, 60, 40))
		terminals = Terminal.BoxSides(obstacle)

		self.assertEqual([
			(60, 20, PortSide.East), (30, 40, PortSide.South), (0, 20, PortSide.West), (30, 0, PortSide.North)
		], places(terminals))
		for terminal in terminals:
			self.assertIs(obstacle, terminal.Owner)
			self.assertEqual((4, 36) if terminal.Side in (PortSide.East, PortSide.West) else (6, 54), terminal.Slide)

	def test_BoxSides_Parameters(self) -> None:
		with self.assertRaises(ValueError) as valueContext:
			Terminal.BoxSides(None)
		self.assertEqual("Parameter 'obstacle' is None.", str(valueContext.exception))

		with self.assertRaises(TypeError) as typeContext:
			Terminal.BoxSides(BoundingBox2D(0, 0, 1, 1))
		self.assertEqual("Parameter 'obstacle' is not of type 'Obstacle'.", str(typeContext.exception))


class CandidateTerminals(Testcase):
	def test_Apart(self) -> None:
		"""Without an overlap, only the middles of the sides are candidates."""
		sources, destinations = candidateTerminals(
			Obstacle("a", BoundingBox2D(0, 0, 60, 40)), Obstacle("b", BoundingBox2D(100, 100, 160, 140))
		)

		self.assertEqual(4, len(sources))
		self.assertEqual(4, len(destinations))

	def test_Facing(self) -> None:
		a =     BoundingBox2D(0, 0, 60, 40)
		right = BoundingBox2D(100, 20, 160, 60)
		below = BoundingBox2D(20, 100, 80, 140)
		for name, first, second, source, destination in (
			("right", a,     right, (60, 30, PortSide.East),  (100, 30, PortSide.West)),
			("left",  right, a,     (100, 30, PortSide.West), (60, 30, PortSide.East)),
			("below", a,     below, (40, 40, PortSide.South), (40, 100, PortSide.North)),
			("above", below, a,     (40, 100, PortSide.North), (40, 40, PortSide.South))
		):
			with self.subTest(destination=name):
				sources, destinations = candidateTerminals(Obstacle("a", first), Obstacle("b", second))

				self.assertEqual(5, len(sources))
				self.assertEqual(5, len(destinations))
				self.assertEqual(source, places(sources)[-1])
				self.assertEqual(destination, places(destinations)[-1])

	def test_Facing_AtCorners(self) -> None:
		"""Boxes overlapping at their corners only get no second candidate: a tenth of each side doesn't count."""
		for top, count in ((36, 4), (30, 5)):
			with self.subTest(top=top):
				sources, destinations = candidateTerminals(
					Obstacle("a", BoundingBox2D(0, 0, 60, 40)), Obstacle("b", BoundingBox2D(100, top, 160, top + 40))
				)

				self.assertEqual(count, len(sources))
				self.assertEqual(count, len(destinations))

	def test_SelfLoop(self) -> None:
		obstacle =              Obstacle("a", BoundingBox2D(0, 0, 60, 40))
		sources, destinations = candidateTerminals(obstacle, obstacle)

		self.assertEqual(places(Terminal.BoxSides(obstacle)), places(sources))
		self.assertEqual(places(Terminal.BoxSides(obstacle)), places(destinations))

	def test_Container(self) -> None:
		"""The container's candidates lead inwards, on one line with the middles of the inner box' sides."""
		container = Obstacle("c", BoundingBox2D(0, 0, 200, 100), ObstacleKind.Container)
		inner =     Obstacle("a", BoundingBox2D(20, 20, 60, 40))
		expected =  [
			(200, 30, PortSide.West), (40, 100, PortSide.North), (0, 30, PortSide.East), (40, 0, PortSide.South)
		]

		sources, destinations = candidateTerminals(container, inner)
		self.assertEqual(expected, places(sources))
		self.assertEqual(places(Terminal.BoxSides(inner)), places(destinations))

		sources, destinations = candidateTerminals(inner, container)
		self.assertEqual(places(Terminal.BoxSides(inner)), places(sources))
		self.assertEqual(expected, places(destinations))

	def test_Parameters(self) -> None:
		obstacle = Obstacle("a", BoundingBox2D(0, 0, 60, 40))
		for arguments, exceptionType, message in (
			((None, obstacle), ValueError, "Parameter 'source' is None."),
			(("a", obstacle),  TypeError,  "Parameter 'source' is not of type 'Obstacle'."),
			((obstacle, None), ValueError, "Parameter 'destination' is None."),
			((obstacle, "b"),  TypeError,  "Parameter 'destination' is not of type 'Obstacle'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					candidateTerminals(*arguments)
				self.assertEqual(message, str(context.exception))
