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
An orthogonal connector router: routes of connectors and nets around obstacles on any placement of boxes.

The routes consist of horizontal and vertical lines, keep a distance to the boxes, and leave and enter each terminal
perpendicular to its side. The router minimizes the cost of each route: its length, plus a penalty per bend, per
crossing with a route found before, per length on top of a route found before, and per container's border it crosses.
All four sides and directions are equal.

.. code-block:: python

   from pyTooling.Cartesian2D                     import BoundingBox2D
   from pyTooling.Graph.Layout.Router             import candidateTerminals
   from pyTooling.Graph.Layout.Router.Connections import Connector
   from pyTooling.Graph.Layout.Router.Orthogonal  import OrthogonalRouter

   router = OrthogonalRouter(buffer=8)
   a = router.AddObstacle("a", BoundingBox2D(0, 0, 60, 30))
   b = router.AddObstacle("b", BoundingBox2D(200, 80, 260, 110))

   routes = router.Route([Connector("a->b", *candidateTerminals(a, b))])
   print(routes["a->b"].Points)

How it works:

1. The *visibility graph* has all lines, on which a shortest route may run: a buffer away from each box, and through
   each terminal's stub, up to the next box (:mod:`pyTooling.Graph.Layout.Router.Visibility`).
2. The connections are routed one after the other: the nets first, then the connectors, the
   shortest distance first, and the self-loops last. A
   straight line between two terminals is taken at once. Otherwise, a search over the boxes' corners finds the cheapest
   pair of terminals and the way between them (:mod:`pyTooling.Graph.Layout.Router.Search`).
3. A net grows as a tree: the driver is joined with the sink, which is the cheapest to reach, then the tree with the
   next one, until all sinks are joined.
4. The lines a route uses or crosses get more expensive for the next connections.
5. The first routes didn't know the later ones. So each connection is routed again, knowing all others.
6. Lines on top of each other are spread into parallel tracks (:mod:`pyTooling.Graph.Layout.Router.Nudging`).
"""
from __future__                                import annotations

from typing                                    import Hashable, Iterable, Optional as Nullable

from pyTooling.Common                          import getFullyQualifiedName
from pyTooling.Decorators                      import export, readonly
from pyTooling.MetaClasses                     import ExtendedType
from pyTooling.Warning                         import WarningCollector
from pyTooling.Cartesian2D                     import Point2D, BoundingBox2D
from pyTooling.Graph.Layout.Router             import DuplicateObstacleError, DuplicateConnectionError, ObstacleKind, \
                                                      Obstacle, Terminal
from pyTooling.Graph.Layout.Router.Connections import Connection, Connector, Net, Route, ConnectorRoute, \
                                                      NetRoute, UnroutableConnectionWarning, UnreachedSinksWarning
from pyTooling.Graph.Layout.Router.Visibility  import _Rectangle, _VisibilityGraph
from pyTooling.Graph.Layout.Router.Search      import _HEADINGS, _OneBendSearch
from pyTooling.Graph.Layout.Router.Nudging     import _Nudger, _Polyline


_Route = Route
"""
Alias of :class:`~pyTooling.Graph.Layout.Router.Connections.Route` for annotations in a class with a method named
``Route``, which the class body binds.
"""


@export
class OrthogonalRouter(metaclass=ExtendedType, slots=True):
	"""
	A router for connectors and nets around obstacles.

	The obstacles are added first (:meth:`AddObstacle`), then all connections are routed together (:meth:`Route`): each
	one sees the routes found before it. Routing doesn't change the obstacles, so the router can be used again.
	"""

	_buffer:           float                     #: Distance of the routes to the boxes.
	_stubLength:       float                     #: Length of the straight line at each terminal.
	_bendPenalty:      float                     #: Cost of a bend, in units of length.
	_crossingPenalty:  float                     #: Cost of crossing a route found before.
	_sharePenalty:     float                     #: Cost per length on top of a route found before.
	_containerPenalty: float                     #: Cost of crossing a container's border.
	_nudgeSpacing:     float                     #: Distance of parallel lines, which were on top of each other.
	_obstacles:        dict[Hashable, Obstacle]  #: The obstacles, by key, in the order they were added.

	def __init__(
		self,
		*,
		buffer:           float = 8.0,
		stubLength:       float = 10.0,
		bendPenalty:      float = 40.0,
		crossingPenalty:  float = 60.0,
		sharePenalty:     float = 0.6,
		containerPenalty: float = 500.0,
		nudgeSpacing:     float = 6.0
	) -> None:
		"""
		Initializes a router without obstacles.

		:param buffer:           Optional, distance of the routes to the boxes. Default: ``8``.
		:param stubLength:       Optional, length of the straight line at each terminal, which has room for an arrowhead. If
		                         it's longer than the buffer, a route around a box doesn't run on top of the routes ending
		                         there. Default: ``10``.
		:param bendPenalty:      Optional, cost of a bend, in units of length. Default: ``40``.
		:param crossingPenalty:  Optional, cost of crossing a route found before, in units of length. Default: ``60``.
		:param sharePenalty:     Optional, additional cost per length on top of a route found before. Default: ``0.6``.
		:param containerPenalty: Optional, cost of crossing a container's border, in units of length. Default: ``500``.
		:param nudgeSpacing:     Optional, distance of parallel lines, which were on top of each other; where the space is
		                         narrow, down to 0.45 times this distance. Default: ``6``.
		:raises ValueError:      If parameter 'buffer' is None.
		:raises TypeError:       If parameter 'buffer' is not of type :class:`float` or :class:`int`.
		:raises ValueError:      If parameter 'buffer' isn't positive.
		:raises ValueError:      If parameter 'stubLength' is None.
		:raises TypeError:       If parameter 'stubLength' is not of type :class:`float` or :class:`int`.
		:raises ValueError:      If parameter 'stubLength' isn't positive.
		:raises ValueError:      If parameter 'stubLength' is less than parameter 'buffer'.
		:raises ValueError:      If parameter 'bendPenalty' is None.
		:raises TypeError:       If parameter 'bendPenalty' is not of type :class:`float` or :class:`int`.
		:raises ValueError:      If parameter 'bendPenalty' is negative.
		:raises ValueError:      If parameter 'crossingPenalty' is None.
		:raises TypeError:       If parameter 'crossingPenalty' is not of type :class:`float` or :class:`int`.
		:raises ValueError:      If parameter 'crossingPenalty' is negative.
		:raises ValueError:      If parameter 'sharePenalty' is None.
		:raises TypeError:       If parameter 'sharePenalty' is not of type :class:`float` or :class:`int`.
		:raises ValueError:      If parameter 'sharePenalty' is negative.
		:raises ValueError:      If parameter 'containerPenalty' is None.
		:raises TypeError:       If parameter 'containerPenalty' is not of type :class:`float` or :class:`int`.
		:raises ValueError:      If parameter 'containerPenalty' is negative.
		:raises ValueError:      If parameter 'nudgeSpacing' is None.
		:raises TypeError:       If parameter 'nudgeSpacing' is not of type :class:`float` or :class:`int`.
		:raises ValueError:      If parameter 'nudgeSpacing' isn't positive.
		"""
		super().__init__()

		for name, distance in (
			("buffer",       buffer),
			("stubLength",   stubLength),
			("nudgeSpacing", nudgeSpacing)
		):
			if distance is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(distance, (float, int)):
				ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(distance)}'.")
				raise ex
			elif distance <= 0:
				ex = ValueError(f"Parameter '{name}' isn't positive.")
				ex.add_note(f"Got value '{distance}'.")
				raise ex

		if stubLength < buffer:
			ex = ValueError("Parameter 'stubLength' is less than parameter 'buffer'.")
			ex.add_note(f"Got stubLength={stubLength} and buffer={buffer}.")
			raise ex

		for name, penalty in (
			("bendPenalty",      bendPenalty),
			("crossingPenalty",  crossingPenalty),
			("sharePenalty",     sharePenalty),
			("containerPenalty", containerPenalty)
		):
			if penalty is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(penalty, (float, int)):
				ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(penalty)}'.")
				raise ex
			elif penalty < 0:
				ex = ValueError(f"Parameter '{name}' is negative.")
				ex.add_note(f"Got value '{penalty}'.")
				raise ex

		self._buffer =           buffer
		self._stubLength =       stubLength
		self._bendPenalty =      bendPenalty
		self._crossingPenalty =  crossingPenalty
		self._sharePenalty =     sharePenalty
		self._containerPenalty = containerPenalty
		self._nudgeSpacing =     nudgeSpacing
		self._obstacles =        {}

	@readonly
	def Obstacles(self) -> tuple[Obstacle, ...]:
		"""
		Read-only property to return the obstacles.

		:returns: A tuple containing the obstacles, in the order they were added.
		"""
		return tuple(self._obstacles.values())

	@readonly
	def ObstacleCount(self) -> int:
		"""
		Read-only property to return the number of obstacles.

		:returns: The number of obstacles.
		"""
		return len(self._obstacles)

	def AddObstacle(
		self,
		key:         Hashable,
		boundingBox: BoundingBox2D[float],
		kind:        ObstacleKind = ObstacleKind.Solid
	) -> Obstacle:
		"""
		Add an obstacle.

		:param key:                     The key identifying the obstacle.
		:param boundingBox:             The box.
		:param kind:                    Optional, how the obstacle constrains the routes. Default:
		                                :attr:`~pyTooling.Graph.Layout.Router.ObstacleKind.Solid`.
		:returns:                       The added obstacle.
		:raises ValueError:             If parameter 'key' is None.
		:raises TypeError:              If parameter 'key' is not hashable.
		:raises ValueError:             If parameter 'boundingBox' is None.
		:raises TypeError:              If parameter 'boundingBox' is not of type
		                                :class:`~pyTooling.Cartesian2D.BoundingBox2D`.
		:raises ValueError:             If parameter 'kind' is None.
		:raises TypeError:              If parameter 'kind' is not of type
		                                :class:`~pyTooling.Graph.Layout.Router.ObstacleKind`.
		:raises DuplicateObstacleError: If the router has an obstacle of that key already.
		"""
		obstacle = Obstacle(key, boundingBox, kind)
		if key in self._obstacles:
			raise DuplicateObstacleError(f"Obstacle {key!r} already exists in the router.")

		self._obstacles[key] = obstacle
		return obstacle

	def Route(
		self,
		connections:     Iterable[Connection],
		reroutingPasses: int = 1,
		nudge:           bool = True
	) -> dict[Hashable, _Route]:
		"""
		Route connectors and nets around the obstacles.

		A connection without a route is reported to the :class:`~pyTooling.Warning.WarningCollector` by an
		:exc:`~pyTooling.Graph.Layout.Router.Connections.UnroutableConnectionWarning`, and the result has no route for it.
		For a net, whose route doesn't reach all sinks, it's an
		:exc:`~pyTooling.Graph.Layout.Router.Connections.UnreachedSinksWarning`.

		:param connections:                    The connectors and nets.
		:param reroutingPasses:                Optional, how often each connection is routed again, after all of them are
		                                       routed: each pass takes about as long as the first routing and lowers the
		                                       number of crossings. Default: ``1``.
		:param nudge:                          Optional, if ``True``, lines on top of each other are spread into parallel
		                                       tracks. Default: ``True``.
		:returns:                              The routes by the connections' keys, in the order of the connections: a
		                                       :class:`~pyTooling.Graph.Layout.Router.Connections.ConnectorRoute` for a
		                                       connector, a :class:`~pyTooling.Graph.Layout.Router.Connections.NetRoute` for
		                                       a net.
		:raises ValueError:                    If parameter 'connections' is None.
		:raises TypeError:                     If parameter 'connections' is not iterable.
		:raises TypeError:                     If an element of parameter 'connections' is not of type
		                                       :class:`~pyTooling.Graph.Layout.Router.Connections.Connector` or
		                                       :class:`~pyTooling.Graph.Layout.Router.Connections.Net`.
		:raises ValueError:                    If parameter 'reroutingPasses' is None.
		:raises TypeError:                     If parameter 'reroutingPasses' is not of type :class:`int`.
		:raises ValueError:                    If parameter 'reroutingPasses' is negative.
		:raises ValueError:                    If parameter 'nudge' is None.
		:raises TypeError:                     If parameter 'nudge' is not of type :class:`bool`.
		:raises DuplicateConnectionError:      If two connections have the same key.
		:raises UnhandledCriticalWarningError: If a connection has no route or an incomplete one, and no warning collector
		                                       was found along the call-hierarchy.
		"""
		if connections is None:
			raise ValueError("Parameter 'connections' is None.")
		elif not isinstance(connections, Iterable):
			ex = TypeError("Parameter 'connections' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(connections)}'.")
			raise ex

		if reroutingPasses is None:
			raise ValueError("Parameter 'reroutingPasses' is None.")
		elif not isinstance(reroutingPasses, int):
			ex = TypeError("Parameter 'reroutingPasses' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(reroutingPasses)}'.")
			raise ex
		elif reroutingPasses < 0:
			ex = ValueError("Parameter 'reroutingPasses' is negative.")
			ex.add_note(f"Got value '{reroutingPasses}'.")
			raise ex

		if nudge is None:
			raise ValueError("Parameter 'nudge' is None.")
		elif not isinstance(nudge, bool):
			ex = TypeError("Parameter 'nudge' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(nudge)}'.")
			raise ex

		given: dict[Hashable, Connection] = {}
		for connection in connections:
			if not isinstance(connection, (Connector, Net)):
				ex = TypeError("Element of parameter 'connections' is not of type 'Connector' or 'Net'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(connection)}'.")
				raise ex
			elif connection._key in given:
				raise DuplicateConnectionError(f"Connection {connection._key!r} is given twice.")

			given[connection._key] = connection

		if len(given) == 0:
			return {}

		graph, search = self._CreateGraph([terminal for connection in given.values() for terminal in connection.Terminals])

		found: dict[Hashable, tuple[list[list[tuple[int, int]]], tuple[Terminal, ...]]] = {}
		order = sorted(given.values(), key=self._Priority)
		for pass_ in range(reroutingPasses + 1):
			for connection in order:
				if pass_ > 0:
					branches, terminals = found.get(connection._key, ([], ()))
					if all(len(branch) == 2 for branch in branches):
						# No route was found, or it can't get better.
						continue

					del found[connection._key]
					for branch in branches:
						graph.Release(branch)

				polylines = [branch for otherBranches, _ in found.values() for branch in otherBranches]
				if isinstance(connection, Connector):
					result = self._RouteConnector(connection, graph, search, polylines)
				else:
					result = self._RouteNet(connection, graph, search, polylines)

				if result is not None:
					found[connection._key] = result
					for branch in result[0]:
						graph.Occupy(branch)

		self._ReportMissing(given.values(), found, graph)
		if nudge:
			found = self._Nudge(found)

		return {key: self._CreateRoute(connection, *found[key]) for key, connection in given.items() if key in found}

	def _ReportMissing(
		self,
		connections: Iterable[Connection],
		found:       dict[Hashable, tuple[list[list[tuple[int, int]]], tuple[Terminal, ...]]],
		graph:       _VisibilityGraph
	) -> None:
		"""
		Report the connections without a route, and the sinks, which the route of a net doesn't reach.

		:param connections: The connectors and nets.
		:param found:       The points of the branches, and the terminals of each route, by the connection's key.
		:param graph:       The visibility graph.
		"""
		for connection in connections:
			if connection._key not in found:
				missing = connection.Terminals
				warning = UnroutableConnectionWarning(f"Connection {connection._key!r} has no route.", connection=connection)
			elif isinstance(connection, Net) and len(found[connection._key][0]) < len(connection._sinks):
				_, terminals = found[connection._key]
				missing =      [sink for sink in connection._sinks if not any(sink is terminal for terminal in terminals)]
				warning =      UnreachedSinksWarning(
					f"Net {connection._key!r} doesn't reach {len(missing)} of {len(connection._sinks)} sinks.",
					net=connection, sinks=missing
				)
			else:
				continue

			for terminal in missing:
				if len(self._FindStubs((terminal, ), graph)) == 0:
					warning.add_note(f"No room for a stub of length {self._stubLength} at {terminal!r}.")

			WarningCollector.Raise(warning)

	@staticmethod
	def _ConvertBox(box: BoundingBox2D[float], distance: float = 0.0) -> _Rectangle:
		"""
		Convert a box to the integer coordinates of the visibility graph.

		:param box:      The box.
		:param distance: Optional, distance by which the box is grown at each side. Default: ``0``.
		:returns:        A 4-tuple consisting of:

		                 * The smallest x-coordinate.
		                 * The smallest y-coordinate.
		                 * The largest x-coordinate.
		                 * The largest y-coordinate.
		"""
		resolution = _VisibilityGraph.RESOLUTION
		return (
			round((box._minX - distance) * resolution),
			round((box._minY - distance) * resolution),
			round((box._maxX + distance) * resolution),
			round((box._maxY + distance) * resolution)
		)

	@staticmethod
	def _ConvertPoint(terminal: Terminal) -> tuple[int, int]:
		"""
		Convert the point of a terminal to the integer coordinates of the visibility graph.

		:param terminal: The terminal.
		:returns:        A 2-tuple consisting of:

		                 * The x-coordinate.
		                 * The y-coordinate.
		"""
		resolution = _VisibilityGraph.RESOLUTION
		return round(terminal._point._x * resolution), round(terminal._point._y * resolution)

	def _StubEnd(self, terminal: Terminal) -> tuple[int, int]:
		"""
		Return the end of a terminal's stub in the integer coordinates of the visibility graph.

		:param terminal: The terminal.
		:returns:        A 2-tuple consisting of:

		                 * The x-coordinate.
		                 * The y-coordinate.
		"""
		x, y =    self._ConvertPoint(terminal)
		length =  round(self._stubLength * _VisibilityGraph.RESOLUTION)
		heading = _HEADINGS[terminal._side]
		if heading & 1 == 0:
			return (x + length if heading == 0 else x - length), y

		return x, (y + length if heading == 1 else y - length)

	def _ConvertObstacles(self) -> tuple[list[_Rectangle], list[_Rectangle]]:
		"""
		Convert the boxes of all obstacles to the integer coordinates of the visibility graph.

		:returns: A 2-tuple consisting of:

		          * The solid boxes, in a list.
		          * The containers, in a list.
		"""
		solids =     []
		containers = []
		for obstacle in self._obstacles.values():
			boxes = solids if obstacle._kind is ObstacleKind.Solid else containers
			boxes.append(self._ConvertBox(obstacle._boundingBox))

		return solids, containers

	def _CreateGraph(self, terminals: list[Terminal]) -> tuple[_VisibilityGraph, _OneBendSearch]:
		"""
		Create the visibility graph of the obstacles and terminals, and the search on it.

		:param terminals: All terminals, at which a route may start or end.
		:returns:         A 2-tuple consisting of:

		                  * The visibility graph.
		                  * The search.
		"""
		solids, containers = self._ConvertObstacles()
		stubs =      [(*self._ConvertPoint(terminal), *self._StubEnd(terminal)) for terminal in terminals]
		resolution = _VisibilityGraph.RESOLUTION
		graph =      _VisibilityGraph(
			solids, containers, stubs, round(self._buffer * resolution), round(self._containerPenalty * resolution),
			round(self._crossingPenalty * resolution), self._sharePenalty
		)
		return graph, _OneBendSearch(graph, round(self._bendPenalty * resolution))

	@staticmethod
	def _Priority(connection: Connection) -> tuple[int, float]:
		"""
		Return the place of a connection in the order of routing.

		:param connection: The connector or net.
		:returns:          A 2-tuple consisting of:

		                   * ``0`` for a net, ``1`` for a connector, ``2`` for a self-loop, which has the most ways to go.
		                   * For a connector the smallest distance of a source to a destination, for a net the largest
		                     distance of a sink to the driver.
		"""
		if isinstance(connection, Net):
			point = connection._driver._point
			return 0, max(abs(sink._point._x - point._x) + abs(sink._point._y - point._y) for sink in connection._sinks)

		distance = min(
			abs(source._point._x - destination._point._x) + abs(source._point._y - destination._point._y)
			for source in connection._sources for destination in connection._destinations
		)
		owners =   {terminal._owner for terminal in connection.Terminals}
		return 2 if len(owners) == 1 and None not in owners else 1, distance

	def _RouteConnector(
		self,
		connector: Connector,
		graph:     _VisibilityGraph,
		search:    _OneBendSearch,
		polylines: list[list[tuple[int, int]]]
	) -> Nullable[tuple[list[list[tuple[int, int]]], tuple[Terminal, ...]]]:
		"""
		Route a connector.

		:param connector: The connector.
		:param graph:     The visibility graph.
		:param search:    The search on the visibility graph.
		:param polylines: The routes found before.
		:returns:         A 2-tuple consisting of:

		                  * The points of the route, in a list with one list.
		                  * The terminals, where it starts and ends, in a 2-tuple.

		                  Or ``None``, if there is no route.
		"""
		result = self._FindRoute(connector._sources, connector._destinations, graph, search, polylines)
		if result is None:
			return None

		polyline, source, destination = result
		return [polyline], (source, destination)

	def _RouteNet(
		self,
		net:       Net,
		graph:     _VisibilityGraph,
		search:    _OneBendSearch,
		polylines: list[list[tuple[int, int]]]
	) -> Nullable[tuple[list[list[tuple[int, int]]], tuple[Terminal, ...]]]:
		"""
		Route a net as a tree.

		:param net:       The net.
		:param graph:     The visibility graph.
		:param search:    The search on the visibility graph.
		:param polylines: The routes found before.
		:returns:         A 2-tuple consisting of:

		                  * The points of the branches, in a list of lists: the first one starts at the driver, the others
		                    on one before them.
		                  * The driver and the sink at the end of each branch, in a tuple; a sink, which can't be reached,
		                    is missing.

		                  Or ``None``, if no sink is reached.
		"""
		result = self._FindRoute((net._driver, ), net._sinks, graph, search, polylines)
		if result is None:
			return None

		polyline, driver, first = result
		branches =  [polyline]
		terminals = [driver, first]
		tree =      self._TreeLines(polyline, (True, True))
		covered =   [self._Enclose(start, end) for start, end in zip(polyline, polyline[1:])]
		remaining = self._FindStubs([sink for sink in net._sinks if sink is not first], graph)
		while len(remaining) > 0:
			found = search.Find([(node, heading, cost) for _, node, heading, cost in remaining], [], tree)
			if found is None:
				break

			_, points, index, _ = found
			sink, _, _, _ =       remaining.pop(index)
			polyline =            self._CutAtTree(self._Simplify([self._ConvertPoint(sink), *points]), covered)
			polyline.reverse()
			branches.append(polyline)
			terminals.append(sink)
			tree.extend(self._TreeLines(polyline, (False, True)))
			covered.extend([self._Enclose(start, end) for start, end in zip(polyline, polyline[1:])])

		return branches, tuple(terminals)

	def _Nudge(
		self,
		found: dict[Hashable, tuple[list[list[tuple[int, int]]], tuple[Terminal, ...]]]
	) -> dict[Hashable, tuple[list[list[tuple[int, int]]], tuple[Terminal, ...]]]:
		"""
		Spread the lines of different routes, which are on top of each other, into parallel tracks.

		:param found: The points of the branches, and the terminals of each route, by the connection's key.
		:returns:     The same with the points after nudging.
		"""
		def slideRange(terminal: Terminal) -> tuple[int, int]:
			"""
			Nested function returning the range, in which a terminal may slide.

			:param terminal: The terminal.
			:returns:        A 2-tuple consisting of:

			                 * The smallest coordinate along the side.
			                 * The largest coordinate along the side.
			"""
			if terminal._slide is None:
				coordinate = self._ConvertPoint(terminal)[1 - (_HEADINGS[terminal._side] & 1)]
				return coordinate, coordinate

			return round(terminal._slide[0] * resolution), round(terminal._slide[1] * resolution)

		resolution = _VisibilityGraph.RESOLUTION
		polylines =  {}
		for number, (key, (branches, terminals)) in enumerate(found.items()):
			polylines[key] = [
				_Polyline(
					number, key, branch, slideRange(terminals[0]) if index == 0 else None, slideRange(terminals[index + 1])
				) for index, branch in enumerate(branches)
			]

		_Nudger(
			*self._ConvertObstacles(), [polyline for branches in polylines.values() for polyline in branches],
			spacing=round(self._nudgeSpacing * resolution),
			distance=round(self._buffer / 3 * resolution),
			minimum=round(self._buffer / 5 * resolution),
			stubLength=round(self._stubLength * 0.6 * resolution)
		).Nudge()

		return {
			key: ([self._Simplify([(x, y) for x, y in polyline.points]) for polyline in polylines[key]], terminals)
			for key, (_, terminals) in found.items()
		}

	def _TreeLines(self, polyline: list[tuple[int, int]], hasStub: tuple[bool, bool]) -> list[_Rectangle]:
		"""
		Return the lines of a branch, on which another branch may start: all but the stubs.

		If a branch is too short for its stubs, another branch may start anywhere on it.

		:param polyline: The points of the branch.
		:param hasStub:  A 2-tuple consisting of:

		                 * If ``True``, the branch starts at a terminal.
		                 * If ``True``, the branch ends at a terminal.
		:returns:        The box around each line, in a list.
		"""
		length =  round(self._stubLength * _VisibilityGraph.RESOLUTION)
		points =  list(polyline)
		minimum = length * sum(hasStub)
		if len(points) == 2 and abs(points[0][0] - points[1][0]) + abs(points[0][1] - points[1][1]) < minimum:
			return [self._Enclose(*points)]

		for index, neighbour, isTerminal in (
			(0,  1,  hasStub[0]),
			(-1, -2, hasStub[1])
		):
			if isTerminal:
				x, y =          points[index]
				nextX, nextY =  points[neighbour]
				points[index] = (
					x + length * ((nextX > x) - (nextX < x)),
					y + length * ((nextY > y) - (nextY < y))
				)

		return [self._Enclose(start, end) for start, end in zip(points, points[1:])]

	@classmethod
	def _CutAtTree(cls, polyline: list[tuple[int, int]], tree: list[_Rectangle]) -> list[tuple[int, int]]:
		"""
		Cut a branch, where it meets the tree for the first time, which may be at a stub.

		:param polyline: The points of the branch, from the sink to the tree.
		:param tree:     The lines of the tree, each as the box around it.
		:returns:        The points up to the first one on the tree.
		"""
		for index, (start, end) in enumerate(zip(polyline, polyline[1:])):
			lowX, lowY, highX, highY = cls._Enclose(start, end)
			meetings =                 []
			for treeLowX, treeLowY, treeHighX, treeHighY in tree:
				if treeLowX <= highX and treeHighX >= lowX and treeLowY <= highY and treeHighY >= lowY:
					# The point of the common part, which is the nearest to the start.
					meetings.append((
						min(max(start[0], treeLowX, lowX), treeHighX, highX),
						min(max(start[1], treeLowY, lowY), treeHighY, highY)
					))

			if len(meetings) > 0:
				nearest = min(meetings, key=lambda point: abs(point[0] - start[0]) + abs(point[1] - start[1]))
				return cls._Simplify([*polyline[:index + 1], nearest])

		return polyline

	def _FindRoute(
		self,
		sources:      Iterable[Terminal],
		destinations: Iterable[Terminal],
		graph:        _VisibilityGraph,
		search:       _OneBendSearch,
		polylines:    list[list[tuple[int, int]]]
	) -> Nullable[tuple[list[tuple[int, int]], Terminal, Terminal]]:
		"""
		Find the cheapest route from one of several terminals to one of several others.

		:param sources:      The terminals, where the route may start.
		:param destinations: The terminals, where the route may end.
		:param graph:        The visibility graph.
		:param search:       The search on the visibility graph.
		:param polylines:    The routes found before.
		:returns:            A 3-tuple consisting of:

		                     * The points of the route, in a list.
		                     * The terminal, where it starts.
		                     * The terminal, where it ends.

		                     Or ``None``, if there is no route.
		"""
		straight, isFree = self._FindStraight(sources, destinations, polylines)
		if isFree:
			return straight

		starts = self._FindStubs(sources, graph)
		goals =  self._FindStubs(destinations, graph)

		# A terminal in both ends is no way: each source is searched on its own, without the destinations at its place.
		searches = []
		places =   {(node, heading) for _, node, heading, _ in goals}
		if any((node, heading) in places for _, node, heading, _ in starts):
			for start in starts:
				searches.append(([start], [goal for goal in goals if goal[1:3] != start[1:3]]))
		else:
			searches.append((starts, goals))

		best = None
		for startStubs, goalStubs in searches:
			result = search.Find(
				[(node, heading, cost) for _, node, heading, cost in startStubs],
				[(node, heading ^ 2, cost) for _, node, heading, cost in goalStubs]
			)
			if result is not None and (best is None or result[0] < best[0]):
				cost, points, startIndex, goalIndex = result
				best = (cost, points, startStubs[startIndex][0], goalStubs[goalIndex][0])

		if best is None:
			return straight

		_, points, source, destination = best
		return self._Simplify([self._ConvertPoint(source), *points, self._ConvertPoint(destination)]), source, destination

	def _FindStubs(self, terminals: Iterable[Terminal], graph: _VisibilityGraph) -> list[tuple[Terminal, int, int, int]]:
		"""
		Return the terminals, which have room for their stub.

		:param terminals: The candidate terminals of an end.
		:param graph:     The visibility graph.
		:returns:         Terminal, node at the end of its stub, heading and cost of the stub, in a list of 4-tuples.
		"""
		stubs = []
		for terminal in terminals:
			end =  self._StubEnd(terminal)
			node = graph.FindNode(*end)
			if node is not None and len(graph.FindSolids(self._Enclose(self._ConvertPoint(terminal), end))) == 0:
				heading =  _HEADINGS[terminal._side]
				position = self._ConvertPoint(terminal)[heading & 1]
				stubs.append((terminal, node, heading, graph.StubCost(node, heading, position)))

		return stubs

	def _FindStraight(
		self,
		sources:      Iterable[Terminal],
		destinations: Iterable[Terminal],
		polylines:    list[list[tuple[int, int]]]
	) -> tuple[Nullable[tuple[list[tuple[int, int]], Terminal, Terminal]], bool]:
		"""
		Find the shortest straight line between two terminals facing each other, also in a gap too narrow for two stubs.

		The line keeps half a buffer away from all solid boxes but the terminals' own ones, and crosses no container's
		border.

		:param sources:      The terminals, where the line may start.
		:param destinations: The terminals, where the line may end.
		:param polylines:    The routes found before.
		:returns:            A 2-tuple consisting of:

		                     * The points, the source and the destination in a 3-tuple, or ``None``, if there is no such
		                       line.
		                     * If ``True``, there is a line, and it crosses no route found before nor runs close to one.
		"""
		result = None
		isFree = False
		best =   None
		for source in sources:
			startX, startY = self._ConvertPoint(source)
			heading =        _HEADINGS[source._side]
			for destination in destinations:
				if _HEADINGS[destination._side] != heading ^ 2:
					continue

				endX, endY = self._ConvertPoint(destination)
				if heading & 1 == 0:
					aligned = startY == endY
					length =  endX - startX if heading == 0 else startX - endX
				else:
					aligned = startX == endX
					length =  endY - startY if heading == 1 else startY - endY

				if not aligned or length <= 0 or self._IsBlocked(source, destination):
					continue

				points = [(startX, startY), (endX, endY)]
				free =   not self._IsOccupied(points, polylines)
				if result is None or (free and not isFree) or (free is isFree and length < best):
					result = (points, source, destination)
					isFree = free
					best =   length

		return result, isFree

	def _IsBlocked(self, source: Terminal, destination: Terminal) -> bool:
		"""
		Check, if an obstacle is in the way of the straight line between two terminals.

		:param source:      The terminal, where the line starts.
		:param destination: The terminal, where the line ends.
		:returns:           ``True``, if the line passes a solid box or crosses a container's border.
		"""
		line =                     self._Enclose(self._ConvertPoint(source), self._ConvertPoint(destination))
		lowX, lowY, highX, highY = line
		for obstacle in self._obstacles.values():
			if obstacle._kind is ObstacleKind.Solid:
				isOwner = obstacle is source._owner or obstacle is destination._owner
				if self._Overlaps(line, self._ConvertBox(obstacle._boundingBox, 0 if isOwner else self._buffer / 2)):
					return True
			else:
				minX, minY, maxX, maxY = self._ConvertBox(obstacle._boundingBox)
				if lowY == highY and minY < lowY < maxY and (lowX < minX < highX or lowX < maxX < highX):
					return True
				elif lowX == highX and minX < lowX < maxX and (lowY < minY < highY or lowY < maxY < highY):
					return True

		return False

	def _IsOccupied(self, points: list[tuple[int, int]], polylines: list[list[tuple[int, int]]]) -> bool:
		"""
		Check, if a route found before is in the way of a straight line.

		:param points:    The two points of the line.
		:param polylines: The routes found before.
		:returns:         ``True``, if a route crosses the line, or runs beside it closer than half a buffer.
		"""
		distance =               round(self._buffer / 2 * _VisibilityGraph.RESOLUTION)
		minX, minY, maxX, maxY = self._Enclose(*points)
		isHorizontal =           minY == maxY
		for polyline in polylines:
			for start, end in zip(polyline, polyline[1:]):
				lowX, lowY, highX, highY = self._Enclose(start, end)
				if (lowY == highY) is not isHorizontal:
					if lowX <= maxX and highX >= minX and lowY <= maxY and highY >= minY:
						return True
				elif isHorizontal:
					if abs(lowY - minY) < distance and lowX <= maxX and highX >= minX:
						return True
				elif abs(lowX - minX) < distance and lowY <= maxY and highY >= minY:
					return True

		return False

	@staticmethod
	def _Enclose(start: tuple[int, int], end: tuple[int, int]) -> _Rectangle:
		"""
		Return the box around a line.

		:param start: The point, where the line starts.
		:param end:   The point, where the line ends.
		:returns:     A 4-tuple consisting of:

		              * The smallest x-coordinate.
		              * The smallest y-coordinate.
		              * The largest x-coordinate.
		              * The largest y-coordinate.
		"""
		return min(start[0], end[0]), min(start[1], end[1]), max(start[0], end[0]), max(start[1], end[1])

	@staticmethod
	def _Overlaps(line: _Rectangle, box: _Rectangle) -> bool:
		"""
		Check, if a line passes the inside of a box; the box' border doesn't belong to its inside.

		:param line: The box around the line.
		:param box:  The box.
		:returns:    ``True``, if the line passes the box.
		"""
		return line[0] < box[2] and line[2] > box[0] and line[1] < box[3] and line[3] > box[1]

	@staticmethod
	def _Simplify(points: list[tuple[int, int]]) -> list[tuple[int, int]]:
		"""
		Remove the points of a polyline, where it doesn't bend.

		:param points: The points.
		:returns:      The first point, the bends and the last point.
		"""
		result = []
		for point in points:
			if len(result) > 0 and result[-1] == point:
				continue
			elif len(result) > 1 and any(result[-2][axis] == result[-1][axis] == point[axis] for axis in (0, 1)):
				result[-1] = point
			else:
				result.append(point)

		return result

	@classmethod
	def _CreateRoute(
		cls,
		connection: Connection,
		branches:   list[list[tuple[int, int]]],
		terminals:  tuple[Terminal, ...]
	) -> _Route:
		"""
		Create the route of a connection from points in the integer coordinates of the visibility graph.

		The lines through a terminal get the terminal's coordinate, which isn't rounded.

		:param connection: The connector or net.
		:param branches:   The points of the branches; a connector has one.
		:param terminals:  The terminal, where the first branch starts, and the one at the end of each branch.
		:returns:          The route.
		"""
		resolution = _VisibilityGraph.RESOLUTION
		xs =         {}
		ys =         {}
		for terminal in terminals:
			x, y =  cls._ConvertPoint(terminal)
			xs[x] = terminal._point._x
			ys[y] = terminal._point._y

		def convert(point: tuple[int, int]) -> Point2D[float]:
			"""
			Nested function converting a point.

			:param point: The integer coordinates.
			:returns:     The point.
			"""
			x, y = point
			return Point2D(xs.get(x, x / resolution), ys.get(y, y / resolution))

		points = [[convert(point) for point in branch] for branch in branches]

		# An end, which wasn't moved, is exactly at its terminal.
		for pointList, branch, index, terminal in (
			(points[0], branches[0], 0, terminals[0]),
			*((pointList, branch, -1, terminal) for pointList, branch, terminal in zip(points, branches, terminals[1:]))
		):
			if branch[index] == cls._ConvertPoint(terminal):
				pointList[index] = Point2D(terminal._point._x, terminal._point._y)

		if isinstance(connection, Connector):
			return ConnectorRoute(connection, points[0], *terminals)

		junctions = [convert(point) for point in dict.fromkeys(branch[0] for branch in branches[1:])]
		return NetRoute(connection, points, terminals[1:], junctions)
