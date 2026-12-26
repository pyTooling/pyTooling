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
* A :class:`Route` is a routed connection: a :class:`ConnectorRoute` for a connector.
* An :exc:`UnroutableConnectionWarning` reports a connection without a route.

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

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of the connector.

		:returns: The key and the number of candidate terminals per end.
		"""
		return f"<Connector {self._key!r} sources={len(self._sources)} destinations={len(self._destinations)}>"


_Connector = Connector
"""
Alias of :class:`Connector` for annotations in a class with a property named ``Connector``, which the class body binds.
"""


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
