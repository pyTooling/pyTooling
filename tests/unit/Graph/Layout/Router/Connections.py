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
Unit tests for :mod:`pyTooling.Graph.Layout.Router.Connections`: connectors and their routes.
"""
from pyTooling.Cartesian2D                     import Point2D
from pyTooling.Graph.Layout                    import LayoutError, PortSide
from pyTooling.Graph.Layout.Router             import Terminal
from pyTooling.Graph.Layout.Router.Connections import Connection, Connector, Route, ConnectorRoute, \
                                                      UnroutableConnectionWarning
from pyTooling.MetaClasses                     import AbstractClassError
from pyTooling.Testing                         import Testcase
from pyTooling.Warning                         import CriticalWarning


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Connectors(Testcase):
	def test_Connector(self) -> None:
		source =      Terminal(Point2D(0, 0), PortSide.East)
		destination = Terminal(Point2D(50, 0), PortSide.West)
		connector =   Connector("a->b", [source], iter([destination]))

		self.assertIsInstance(connector, Connection)
		self.assertEqual("a->b", connector.Key)
		self.assertEqual((source, ), connector.Sources)
		self.assertEqual((destination, ), connector.Destinations)
		self.assertEqual("<Connector 'a->b' sources=1 destinations=1>", repr(connector))

	def test_Connector_Parameters(self) -> None:
		ends = [Terminal(Point2D(0, 0), PortSide.East)]
		for arguments, exceptionType, message in (
			((None, ends, ends), ValueError, "Parameter 'key' is None."),
			(([], ends, ends),   TypeError,  "Parameter 'key' is not hashable."),
			((1, None, ends),    ValueError, "Parameter 'sources' is None."),
			((1, 5, ends),       TypeError,  "Parameter 'sources' is not iterable."),
			((1, ["a"], ends),   TypeError,  "Element of parameter 'sources' is not of type 'Terminal'."),
			((1, [], ends),      ValueError, "Parameter 'sources' is empty."),
			((1, ends, None),    ValueError, "Parameter 'destinations' is None."),
			((1, ends, 5),       TypeError,  "Parameter 'destinations' is not iterable."),
			((1, ends, [None]),  TypeError,  "Element of parameter 'destinations' is not of type 'Terminal'."),
			((1, ends, []),      ValueError, "Parameter 'destinations' is empty.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					Connector(*arguments)
				self.assertEqual(message, str(context.exception))


class Routes(Testcase):
	def test_ConnectorRoute(self) -> None:
		source =      Terminal(Point2D(0, 0), PortSide.East)
		destination = Terminal(Point2D(50, 30), PortSide.West)
		connector =   Connector("a->b", [source], [destination])
		points =      (Point2D(0, 0), Point2D(20, 0), Point2D(20, 30), Point2D(50, 30))
		route =       ConnectorRoute(connector, points, source, destination)

		self.assertIs(connector, route.Connector)
		self.assertEqual(points, route.Points)
		self.assertEqual((points, ), route.Branches)
		self.assertIs(source, route.SourceTerminal)
		self.assertIs(destination, route.DestinationTerminal)
		self.assertEqual(2, route.BendCount)
		self.assertEqual(80, route.Length)
		self.assertEqual("<ConnectorRoute 'a->b' [(0, 0), (20, 0), (20, 30), (50, 30)]>", repr(route))

	def test_Route_Abstract(self) -> None:
		with self.assertRaises(AbstractClassError):
			Route()

	def test_ConnectorRoute_Parameters(self) -> None:
		source =      Terminal(Point2D(0, 0), PortSide.East)
		destination = Terminal(Point2D(50, 0), PortSide.West)
		connector =   Connector("a->b", [source], [destination])
		points =      [Point2D(0, 0), Point2D(50, 0)]
		noPoint =     "Element of parameter 'points' is not of type 'Point2D'."
		for arguments, exceptionType, message in (
			((None, points, source, destination),          ValueError, "Parameter 'connector' is None."),
			(("a", points, source, destination),           TypeError,  "Parameter 'connector' is not of type 'Connector'."),
			((connector, None, source, destination),       ValueError, "Parameter 'points' is None."),
			((connector, 5, source, destination),          TypeError,  "Parameter 'points' is not iterable."),
			((connector, [(0, 0)], source, destination),   TypeError,  noPoint),
			((connector, points[:1], source, destination), ValueError, "Parameter 'points' has fewer than 2 points."),
			((connector, points, None, destination),       ValueError, "Parameter 'sourceTerminal' is None."),
			((connector, points, source, None),            ValueError, "Parameter 'destinationTerminal' is None.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					ConnectorRoute(*arguments)
				self.assertEqual(message, str(context.exception))

	def test_ConnectorRoute_OtherTerminal(self) -> None:
		source =      Terminal(Point2D(0, 0), PortSide.East)
		destination = Terminal(Point2D(50, 0), PortSide.West)
		connector =   Connector("a->b", [source], [destination])
		points =      [Point2D(0, 0), Point2D(50, 0)]

		with self.assertRaises(LayoutError) as sourceContext:
			ConnectorRoute(connector, points, destination, destination)
		self.assertEqual("Terminal is not a source of the connector.", str(sourceContext.exception))

		with self.assertRaises(LayoutError) as destinationContext:
			ConnectorRoute(connector, points, source, source)
		self.assertEqual("Terminal is not a destination of the connector.", str(destinationContext.exception))

	def test_UnroutableConnectionWarning(self) -> None:
		terminals = [Terminal(Point2D(0, 0), PortSide.East)]
		connector = Connector("a->b", terminals, terminals)
		warning =   UnroutableConnectionWarning("No route.", connection=connector)

		self.assertIsInstance(warning, CriticalWarning)
		self.assertIs(connector, warning.Connection)
