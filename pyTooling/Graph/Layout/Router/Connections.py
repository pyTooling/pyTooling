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
What the connector router routes, and the routes it finds.

* A :class:`Connector` joins two ends, each given as one or more candidate terminals; the router picks the cheapest
  pair.
* A :class:`Net` joins a driver with one or more sinks, like a signal in a block diagram.
* A :class:`Route` is a routed connection: a :class:`ConnectorRoute` for a connector, a :class:`NetRoute` for a net.
* An :exc:`UnroutableConnectionWarning` reports a connection without a route, an :exc:`UnreachedSinksWarning` the sinks,
  which the route of a net doesn't reach.

.. seealso::

   :mod:`pyTooling.Graph.Layout.Router`
      |rarr| The obstacles and the terminals.
   :mod:`pyTooling.Graph.Layout.Router.Orthogonal`
      |rarr| The router.
"""
from __future__                    import annotations

from typing                        import Hashable, Iterable

from pyTooling.Common              import getFullyQualifiedName
from pyTooling.Decorators          import export, readonly
from pyTooling.MetaClasses         import ExtendedType, abstractmethod
from pyTooling.Warning             import CriticalWarning
from pyTooling.Cartesian2D         import Point2D
from pyTooling.Graph.Layout        import LayoutError
from pyTooling.Graph.Layout.Router import Terminal


@export
class Connection(metaclass=ExtendedType, slots=True):
	"""Base-class for everything a router routes, identified by a key."""

	_key: Hashable  #: The key identifying the connection among the connections routed together.

	def __init__(self, key: Hashable) -> None:
		"""
		Initializes a connection.

		:param key:         The key identifying the connection among the connections routed together.
		:raises ValueError: If parameter 'key' is None.
		:raises TypeError:  If parameter 'key' is not hashable.
		"""
		if key is None:
			raise ValueError("Parameter 'key' is None.")
		elif not isinstance(key, Hashable):
			ex = TypeError("Parameter 'key' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(key)}'.")
			raise ex

		self._key = key

	@readonly
	def Key(self) -> Hashable:
		"""
		Read-only property to access the key identifying the connection (:attr:`_key`).

		:returns: The key.
		"""
		return self._key

	@readonly
	@abstractmethod
	def Terminals(self) -> tuple[Terminal, ...]:
		"""
		Read-only property to return all terminals of the connection.

		:returns: A tuple containing the terminals, those at the start of a route first.
		"""


_Connection = Connection
"""
Alias of :class:`Connection` for annotations in a class with a property named ``Connection``, which the class body
binds.
"""


@export
class Connector(Connection):
	"""
	A connection between two ends.

	Each end is given as one or more candidate terminals: a pin has one candidate, a box, which the connector may leave
	anywhere, has the candidates returned by
	:func:`~pyTooling.Graph.Layout.Router.candidateTerminals`.
	"""

	_sources:      tuple[Terminal, ...]  #: The candidate terminals, where the route may start.
	_destinations: tuple[Terminal, ...]  #: The candidate terminals, where the route may end.

	def __init__(self, key: Hashable, sources: Iterable[Terminal], destinations: Iterable[Terminal]) -> None:
		"""
		Initializes a connector.

		:param key:          The key identifying the connector among the connections routed together.
		:param sources:      The candidate terminals, where the route may start.
		:param destinations: The candidate terminals, where the route may end.
		:raises ValueError:  If parameter 'key' is None.
		:raises TypeError:   If parameter 'key' is not hashable.
		:raises ValueError:  If parameter 'sources' is None.
		:raises TypeError:   If parameter 'sources' is not iterable.
		:raises TypeError:   If an element of parameter 'sources' is not of type
		                     :class:`~pyTooling.Graph.Layout.Router.Terminal`.
		:raises ValueError:  If parameter 'sources' is empty.
		:raises ValueError:  If parameter 'destinations' is None.
		:raises TypeError:   If parameter 'destinations' is not iterable.
		:raises TypeError:   If an element of parameter 'destinations' is not of type
		                     :class:`~pyTooling.Graph.Layout.Router.Terminal`.
		:raises ValueError:  If parameter 'destinations' is empty.
		"""
		super().__init__(key)

		ends = []
		for name, terminals in (
			("sources",      sources),
			("destinations", destinations)
		):
			if terminals is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(terminals, Iterable):
				ex = TypeError(f"Parameter '{name}' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(terminals)}'.")
				raise ex

			end = tuple(terminals)
			for terminal in end:
				if not isinstance(terminal, Terminal):
					ex = TypeError(f"Element of parameter '{name}' is not of type 'Terminal'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(terminal)}'.")
					raise ex

			if len(end) == 0:
				raise ValueError(f"Parameter '{name}' is empty.")

			ends.append(end)

		self._sources =      ends[0]
		self._destinations = ends[1]

	@readonly
	def Sources(self) -> tuple[Terminal, ...]:
		"""
		Read-only property to access the candidate terminals, where the route may start (:attr:`_sources`).

		:returns: A tuple containing the terminals, in the given order.
		"""
		return self._sources

	@readonly
	def Destinations(self) -> tuple[Terminal, ...]:
		"""
		Read-only property to access the candidate terminals, where the route may end (:attr:`_destinations`).

		:returns: A tuple containing the terminals, in the given order.
		"""
		return self._destinations

	@readonly
	def Terminals(self) -> tuple[Terminal, ...]:
		"""
		Read-only property to return the candidate terminals of both ends.

		:returns: A tuple containing the sources (:attr:`Sources`), then the destinations (:attr:`Destinations`).
		"""
		return self._sources + self._destinations

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of the connector.

		:returns: The key and the number of candidate terminals per end.
		"""
		return f"<Connector {self._key!r} sources={len(self._sources)} destinations={len(self._destinations)}>"


@export
class Net(Connection):
	"""
	A connection from a driver to one or more sinks.

	Each end is one terminal, and all of them are joined by one route, which branches at junctions.
	"""

	_driver: Terminal              #: The terminal, where the route starts.
	_sinks:  tuple[Terminal, ...]  #: The terminals, where the branches of the route end.

	def __init__(self, key: Hashable, driver: Terminal, sinks: Iterable[Terminal]) -> None:
		"""
		Initializes a net.

		:param key:         The key identifying the net among the connections routed together.
		:param driver:      The terminal, where the route starts.
		:param sinks:       The terminals, where the branches of the route end.
		:raises ValueError: If parameter 'key' is None.
		:raises TypeError:  If parameter 'key' is not hashable.
		:raises ValueError: If parameter 'driver' is None.
		:raises TypeError:  If parameter 'driver' is not of type :class:`~pyTooling.Graph.Layout.Router.Terminal`.
		:raises ValueError: If parameter 'sinks' is None.
		:raises TypeError:  If parameter 'sinks' is not iterable.
		:raises TypeError:  If an element of parameter 'sinks' is not of type
		                    :class:`~pyTooling.Graph.Layout.Router.Terminal`.
		:raises ValueError: If parameter 'sinks' is empty.
		"""
		super().__init__(key)

		if driver is None:
			raise ValueError("Parameter 'driver' is None.")
		elif not isinstance(driver, Terminal):
			ex = TypeError("Parameter 'driver' is not of type 'Terminal'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(driver)}'.")
			raise ex

		if sinks is None:
			raise ValueError("Parameter 'sinks' is None.")
		elif not isinstance(sinks, Iterable):
			ex = TypeError("Parameter 'sinks' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(sinks)}'.")
			raise ex

		sinkTuple = tuple(sinks)
		for sink in sinkTuple:
			if not isinstance(sink, Terminal):
				ex = TypeError("Element of parameter 'sinks' is not of type 'Terminal'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(sink)}'.")
				raise ex

		if len(sinkTuple) == 0:
			raise ValueError("Parameter 'sinks' is empty.")

		self._driver = driver
		self._sinks =  sinkTuple

	@readonly
	def Driver(self) -> Terminal:
		"""
		Read-only property to access the terminal, where the route starts (:attr:`_driver`).

		:returns: The driver.
		"""
		return self._driver

	@readonly
	def Sinks(self) -> tuple[Terminal, ...]:
		"""
		Read-only property to access the terminals, where the branches of the route end (:attr:`_sinks`).

		:returns: A tuple containing the sinks, in the given order.
		"""
		return self._sinks

	@readonly
	def Terminals(self) -> tuple[Terminal, ...]:
		"""
		Read-only property to return all terminals of the net.

		:returns: A tuple containing the driver (:attr:`Driver`), then the sinks (:attr:`Sinks`).
		"""
		return (self._driver, *self._sinks)

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of the net.

		:returns: The key and the number of sinks.
		"""
		return f"<Net {self._key!r} sinks={len(self._sinks)}>"


_Connector = Connector
"""
Alias of :class:`Connector` for annotations in a class with a property named ``Connector``, which the class body binds.
"""

_Net = Net
"""Alias of :class:`Net` for annotations in a class with a property named ``Net``, which the class body binds."""


@export
class Route(metaclass=ExtendedType, slots=True):
	"""Base-class for the route of a connection: one or more orthogonal polylines."""

	@readonly
	@abstractmethod
	def Branches(self) -> tuple[tuple[Point2D[float], ...], ...]:
		"""
		Read-only property to return the polylines of the route.

		:returns: A tuple containing the points of each polyline, in a tuple.
		"""

	@readonly
	def BendCount(self) -> int:
		"""
		Read-only property to return the number of bends in all polylines of the route.

		:returns: The number of bends.
		"""
		return sum(len(branch) - 2 for branch in self.Branches)

	@readonly
	def Length(self) -> float:
		"""
		Read-only property to return the length of all polylines of the route.

		:returns: The length.
		"""
		return sum(
			abs(start._x - end._x) + abs(start._y - end._y)
			for branch in self.Branches for start, end in zip(branch, branch[1:])
		)


@export
class ConnectorRoute(Route):
	"""The route of a :class:`Connector`: a polyline from one of its sources to one of its destinations."""

	_connector:           _Connector                  #: The routed connector.
	_points:              tuple[Point2D[float], ...]  #: The points of the route, from source to destination.
	_sourceTerminal:      Terminal                    #: The candidate terminal, where the route starts.
	_destinationTerminal: Terminal                    #: The candidate terminal, where the route ends.

	def __init__(
		self,
		connector:           _Connector,
		points:              Iterable[Point2D[float]],
		sourceTerminal:      Terminal,
		destinationTerminal: Terminal
	) -> None:
		"""
		Initializes the route of a connector.

		:param connector:           The routed connector.
		:param points:              The points of the route, from source to destination.
		:param sourceTerminal:      The candidate terminal, where the route starts.
		:param destinationTerminal: The candidate terminal, where the route ends.
		:raises ValueError:         If parameter 'connector' is None.
		:raises TypeError:          If parameter 'connector' is not of type :class:`Connector`.
		:raises ValueError:         If parameter 'points' is None.
		:raises TypeError:          If parameter 'points' is not iterable.
		:raises TypeError:          If an element of parameter 'points' is not of type
		                            :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:         If parameter 'points' has fewer than 2 points.
		:raises ValueError:         If parameter 'sourceTerminal' is None.
		:raises LayoutError:        If parameter 'sourceTerminal' is not a source of the connector.
		:raises ValueError:         If parameter 'destinationTerminal' is None.
		:raises LayoutError:        If parameter 'destinationTerminal' is not a destination of the connector.
		"""
		super().__init__()

		if connector is None:
			raise ValueError("Parameter 'connector' is None.")
		elif not isinstance(connector, Connector):
			ex = TypeError("Parameter 'connector' is not of type 'Connector'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(connector)}'.")
			raise ex

		if points is None:
			raise ValueError("Parameter 'points' is None.")
		elif not isinstance(points, Iterable):
			ex = TypeError("Parameter 'points' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(points)}'.")
			raise ex

		pointTuple = tuple(points)
		for point in pointTuple:
			if not isinstance(point, Point2D):
				ex = TypeError("Element of parameter 'points' is not of type 'Point2D'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(point)}'.")
				raise ex

		if len(pointTuple) < 2:
			ex = ValueError("Parameter 'points' has fewer than 2 points.")
			ex.add_note(f"Got {len(pointTuple)} points.")
			raise ex

		for name, terminal, end, candidates in (
			("sourceTerminal",      sourceTerminal,      "source",      connector._sources),
			("destinationTerminal", destinationTerminal, "destination", connector._destinations)
		):
			if terminal is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not any(terminal is candidate for candidate in candidates):
				ex = LayoutError(f"Terminal is not a {end} of the connector.")
				ex.add_note(f"Got {terminal!r}.")
				ex.add_note(f"Expected one of: {', '.join(repr(candidate) for candidate in candidates)}")
				raise ex from ValueError(f"Parameter '{name}' is not a {end} of parameter 'connector'.")

		self._connector =           connector
		self._points =              pointTuple
		self._sourceTerminal =      sourceTerminal
		self._destinationTerminal = destinationTerminal

	@readonly
	def Connector(self) -> _Connector:
		"""
		Read-only property to access the routed connector (:attr:`_connector`).

		:returns: The connector.
		"""
		return self._connector

	@readonly
	def Points(self) -> tuple[Point2D[float], ...]:
		"""
		Read-only property to access the points of the route (:attr:`_points`).

		:returns: A tuple containing the points, from source to destination.
		"""
		return self._points

	@readonly
	def Branches(self) -> tuple[tuple[Point2D[float], ...], ...]:
		"""
		Read-only property to return the only polyline of the route.

		:returns: A tuple containing one tuple of points (:attr:`Points`).
		"""
		return (self._points, )

	@readonly
	def SourceTerminal(self) -> Terminal:
		"""
		Read-only property to access the candidate terminal, where the route starts (:attr:`_sourceTerminal`).

		:returns: The terminal, one of the connector's sources.
		"""
		return self._sourceTerminal

	@readonly
	def DestinationTerminal(self) -> Terminal:
		"""
		Read-only property to access the candidate terminal, where the route ends (:attr:`_destinationTerminal`).

		:returns: The terminal, one of the connector's destinations.
		"""
		return self._destinationTerminal

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of the route.

		:returns: The connector's key and the points.
		"""
		points = ", ".join(f"({point._x}, {point._y})" for point in self._points)
		return f"<ConnectorRoute {self._connector._key!r} [{points}]>"


@export
class NetRoute(Route):
	"""
	The route of a :class:`Net`: a tree of polylines, one branch per sink.

	The first branch starts at the driver, each further one at a junction on a branch before it. Every branch ends at a
	sink, so a drawer puts an arrowhead at the last point of each branch and a dot on each junction.
	"""

	_net:       _Net                                    #: The routed net.
	_branches:  tuple[tuple[Point2D[float], ...], ...]  #: The points of each branch.
	_sinks:     tuple[Terminal, ...]                    #: The sinks, where the branches end.
	_junctions: tuple[Point2D[float], ...]              #: The points, where a branch starts at another branch.

	def __init__(
		self,
		net:       _Net,
		branches:  Iterable[Iterable[Point2D[float]]],
		sinks:     Iterable[Terminal],
		junctions: Iterable[Point2D[float]]
	) -> None:
		"""
		Initializes the route of a net.

		:param net:          The routed net.
		:param branches:     The points of each branch: first the branch from the driver, then the ones starting at a
		                     junction.
		:param sinks:        The sinks, where the branches end, in the order of the branches.
		:param junctions:    The points, where a branch starts at another branch.
		:raises ValueError:  If parameter 'net' is None.
		:raises TypeError:   If parameter 'net' is not of type :class:`Net`.
		:raises ValueError:  If parameter 'branches' is None.
		:raises TypeError:   If parameter 'branches' is not iterable.
		:raises TypeError:   If an element of parameter 'branches' is not iterable.
		:raises TypeError:   If a point in parameter 'branches' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:  If an element of parameter 'branches' has fewer than 2 points.
		:raises ValueError:  If parameter 'sinks' is None.
		:raises TypeError:   If parameter 'sinks' is not iterable.
		:raises LayoutError: If an element of parameter 'sinks' is not a sink of the net.
		:raises ValueError:  If parameter 'sinks' doesn't have one element per branch.
		:raises ValueError:  If parameter 'junctions' is None.
		:raises TypeError:   If parameter 'junctions' is not iterable.
		:raises TypeError:   If an element of parameter 'junctions' is not of type
		                     :class:`~pyTooling.Cartesian2D.Point2D`.
		"""
		super().__init__()

		if net is None:
			raise ValueError("Parameter 'net' is None.")
		elif not isinstance(net, Net):
			ex = TypeError("Parameter 'net' is not of type 'Net'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(net)}'.")
			raise ex

		if branches is None:
			raise ValueError("Parameter 'branches' is None.")
		elif not isinstance(branches, Iterable):
			ex = TypeError("Parameter 'branches' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(branches)}'.")
			raise ex

		branchList = []
		for branch in branches:
			if not isinstance(branch, Iterable):
				ex = TypeError("Element of parameter 'branches' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(branch)}'.")
				raise ex

			points = tuple(branch)
			for point in points:
				if not isinstance(point, Point2D):
					ex = TypeError("Point in parameter 'branches' is not of type 'Point2D'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(point)}'.")
					raise ex

			if len(points) < 2:
				ex = ValueError("Element of parameter 'branches' has fewer than 2 points.")
				ex.add_note(f"Got {len(points)} points.")
				raise ex

			branchList.append(points)

		if sinks is None:
			raise ValueError("Parameter 'sinks' is None.")
		elif not isinstance(sinks, Iterable):
			ex = TypeError("Parameter 'sinks' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(sinks)}'.")
			raise ex

		sinkTuple = tuple(sinks)
		for sink in sinkTuple:
			if not any(sink is candidate for candidate in net._sinks):
				ex = LayoutError("Terminal is not a sink of the net.")
				ex.add_note(f"Got {sink!r}.")
				raise ex from ValueError("Element of parameter 'sinks' is not a sink of parameter 'net'.")

		if len(sinkTuple) != len(branchList):
			ex = ValueError("Parameter 'sinks' doesn't have one element per branch.")
			ex.add_note(f"Got {len(sinkTuple)} sinks and {len(branchList)} branches.")
			raise ex

		if junctions is None:
			raise ValueError("Parameter 'junctions' is None.")
		elif not isinstance(junctions, Iterable):
			ex = TypeError("Parameter 'junctions' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(junctions)}'.")
			raise ex

		junctionTuple = tuple(junctions)
		for junction in junctionTuple:
			if not isinstance(junction, Point2D):
				ex = TypeError("Element of parameter 'junctions' is not of type 'Point2D'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(junction)}'.")
				raise ex

		self._net =       net
		self._branches =  tuple(branchList)
		self._sinks =     sinkTuple
		self._junctions = junctionTuple

	@readonly
	def Net(self) -> _Net:
		"""
		Read-only property to access the routed net (:attr:`_net`).

		:returns: The net.
		"""
		return self._net

	@readonly
	def Branches(self) -> tuple[tuple[Point2D[float], ...], ...]:
		"""
		Read-only property to access the branches of the route (:attr:`_branches`).

		:returns: A tuple containing the points of each branch, in a tuple: the first branch starts at the driver, the
		          others at a junction; each one ends at the sink of the same index in :attr:`Sinks`.
		"""
		return self._branches

	@readonly
	def Sinks(self) -> tuple[Terminal, ...]:
		"""
		Read-only property to access the sinks, where the branches end (:attr:`_sinks`).

		:returns: A tuple containing the sinks, in the order of the branches; a sink, which can't be reached, is missing.
		"""
		return self._sinks

	@readonly
	def Junctions(self) -> tuple[Point2D[float], ...]:
		"""
		Read-only property to access the points, where a branch starts at another branch (:attr:`_junctions`).

		:returns: A tuple containing the junctions; more than one branch may start at a junction.
		"""
		return self._junctions

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of the route.

		:returns: The net's key and the number of branches and junctions.
		"""
		return f"<NetRoute {self._net._key!r} branches={len(self._branches)} junctions={len(self._junctions)}>"


@export
class UnroutableConnectionWarning(CriticalWarning):
	"""
	A connection has no route: its terminals are enclosed by obstacles, or have no room for a stub.

	The router leaves the connection out of its result.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_connection: _Connection  #: The connection without a route.

	def __init__(self, message: str, /, *, connection: _Connection) -> None:
		"""
		Initializes the warning with the connection without a route.

		:param message:    The warning's message.
		:param connection: The connection without a route.
		"""
		super().__init__(message)
		self._connection = connection

	@readonly
	def Connection(self) -> _Connection:
		"""
		Read-only property to access the connection without a route (:attr:`_connection`).

		:returns: The connection.
		"""
		return self._connection


@export
class UnreachedSinksWarning(CriticalWarning):
	"""
	The route of a net doesn't reach all sinks: they are enclosed by obstacles, or have no room for a stub.

	The net's route has a branch for the other sinks only.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_net:   _Net                  #: The net, whose route is incomplete.
	_sinks: tuple[Terminal, ...]  #: The sinks, which the route doesn't reach.

	def __init__(self, message: str, /, *, net: _Net, sinks: Iterable[Terminal]) -> None:
		"""
		Initializes the warning with the net and the sinks, which its route doesn't reach.

		:param message: The warning's message.
		:param net:     The net, whose route is incomplete.
		:param sinks:   The sinks, which the route doesn't reach.
		"""
		super().__init__(message)
		self._net =   net
		self._sinks = tuple(sinks)

	@readonly
	def Net(self) -> _Net:
		"""
		Read-only property to access the net, whose route is incomplete (:attr:`_net`).

		:returns: The net.
		"""
		return self._net

	@readonly
	def Sinks(self) -> tuple[Terminal, ...]:
		"""
		Read-only property to access the sinks, which the route doesn't reach (:attr:`_sinks`).

		:returns: A tuple containing the sinks, in the order of the net's sinks.
		"""
		return self._sinks
