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
Routing connectors orthogonally around obstacles on any placement of boxes.

The boxes come from a layered layout, from nested states or from a hand-made schematic: the router
(:class:`~pyTooling.Graph.Layout.Router.Orthogonal.OrthogonalRouter`) knows neither a graph nor a layout direction. This
module has its data model:

* An :class:`Obstacle` is a box, which the routes avoid or whose border they cross at a cost (:class:`ObstacleKind`).
* A :class:`Terminal` is a place, where a route may start or end: a point and the side of the box, on which it leaves.
  :func:`candidateTerminals` returns the places, where a connector between two boxes may start and end.

Between the terminals, :class:`Connectors <pyTooling.Graph.Layout.Router.Connections.Connector>` are routed.

The coordinates are screen coordinates: x grows to the right, y grows downwards.

.. seealso::

   :mod:`pyTooling.Graph.Layout.Router.Connections`
      |rarr| The connectors and their routes.
   :mod:`pyTooling.Graph.Layout.Router.Orthogonal`
      |rarr| The router.
   :mod:`pyTooling.Graph.Layout.Routing`
      |rarr| The routes of a layered layout, which run in the channels between its ranks.
"""
from __future__             import annotations

from enum                   import Enum
from typing                 import Hashable, Optional as Nullable

from pyTooling.Common       import getFullyQualifiedName
from pyTooling.Decorators   import export, readonly
from pyTooling.Exceptions   import DuplicateElementError
from pyTooling.MetaClasses  import ExtendedType
from pyTooling.Cartesian2D  import Point2D, BoundingBox2D
from pyTooling.Graph.Layout import LayoutError, PortSide


@export
class DuplicateObstacleError(LayoutError, DuplicateElementError):
	"""The exception raised, if two obstacles of a router have the same key."""


@export
class DuplicateConnectionError(LayoutError, DuplicateElementError):
	"""The exception raised, if two connections routed together have the same key."""


@export
class ObstacleKind(Enum):
	"""How an obstacle constrains the routes."""

	Solid =     0  #: No route passes through the box, e.g. a state, a block or a label.
	Container = 1  #: Routes cross the box' border at a cost, e.g. a composite state or a hierarchical block.


@export
class Obstacle(metaclass=ExtendedType, slots=True):
	"""A box in the way of the routes: they avoid a solid box, and cross the border of a container only if needed."""

	_key:         Hashable              #: The key identifying the obstacle in its router.
	_boundingBox: BoundingBox2D[float]  #: The box.
	_kind:        ObstacleKind          #: How the obstacle constrains the routes.

	def __init__(
		self,
		key:         Hashable,
		boundingBox: BoundingBox2D[float],
		kind:        ObstacleKind = ObstacleKind.Solid
	) -> None:
		"""
		Initializes an obstacle.

		:param key:         The key identifying the obstacle in its router.
		:param boundingBox: The box.
		:param kind:        Optional, how the obstacle constrains the routes. Default: :attr:`ObstacleKind.Solid`.
		:raises ValueError: If parameter 'key' is None.
		:raises TypeError:  If parameter 'key' is not hashable.
		:raises ValueError: If parameter 'boundingBox' is None.
		:raises TypeError:  If parameter 'boundingBox' is not of type :class:`~pyTooling.Cartesian2D.BoundingBox2D`.
		:raises ValueError: If parameter 'kind' is None.
		:raises TypeError:  If parameter 'kind' is not of type :class:`ObstacleKind`.
		"""
		if key is None:
			raise ValueError("Parameter 'key' is None.")
		elif not isinstance(key, Hashable):
			ex = TypeError("Parameter 'key' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(key)}'.")
			raise ex

		if boundingBox is None:
			raise ValueError("Parameter 'boundingBox' is None.")
		elif not isinstance(boundingBox, BoundingBox2D):
			ex = TypeError("Parameter 'boundingBox' is not of type 'BoundingBox2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(boundingBox)}'.")
			raise ex

		if kind is None:
			raise ValueError("Parameter 'kind' is None.")
		elif not isinstance(kind, ObstacleKind):
			ex = TypeError("Parameter 'kind' is not of type 'ObstacleKind'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(kind)}'.")
			raise ex

		self._key =         key
		self._boundingBox = boundingBox
		self._kind =        kind

	@readonly
	def Key(self) -> Hashable:
		"""
		Read-only property to access the key identifying the obstacle in its router (:attr:`_key`).

		:returns: The key.
		"""
		return self._key

	@readonly
	def BoundingBox(self) -> BoundingBox2D[float]:
		"""
		Read-only property to access the box (:attr:`_boundingBox`).

		:returns: The box.
		"""
		return self._boundingBox

	@readonly
	def Kind(self) -> ObstacleKind:
		"""
		Read-only property to access how the obstacle constrains the routes (:attr:`_kind`).

		:returns: The obstacle's kind.
		"""
		return self._kind

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of the obstacle.

		:returns: The kind, the key and the box' corners.
		"""
		box = self._boundingBox
		return f"<Obstacle {self._kind.name} {self._key!r} ({box._minX}, {box._minY})-({box._maxX}, {box._maxY})>"


@export
class Terminal(metaclass=ExtendedType, slots=True):
	"""
	A place, where a route may start or end: a point, and the side, on which the route leaves the box there.

	The route leaves and enters the point perpendicular to the side: on the south side, it starts with a line downwards.
	On the border of a container, a terminal may also lead inwards: on the container's west side, a terminal of side
	:attr:`~pyTooling.Graph.Layout.PortSide.East` starts a route to a box inside of the container.

	A terminal with a slide range isn't bound to its point: the router may move it along its side to separate it from
	other routes. A pin has no slide range.
	"""

	_point: Point2D[float]                   #: The point, where the route starts or ends.
	_side:  PortSide                         #: The side of the box, on which the route leaves the point.
	_owner: Nullable[Obstacle]               #: The obstacle, on whose border the point is, or ``None``.
	_slide: Nullable[tuple[float, float]]    #: Range of the coordinate along the side, or ``None`` for a pin.

	def __init__(
		self,
		point: Point2D[float],
		side:  PortSide,
		*,
		owner: Nullable[Obstacle] = None,
		slide: Nullable[tuple[float, float]] = None
	) -> None:
		"""
		Initializes a terminal.

		:param point:        The point, where the route starts or ends.
		:param side:         The side of the box, on which the route leaves the point.
		:param owner:        Optional, the obstacle, on whose border the point is. Default: ``None``, no obstacle.
		:param slide:        Optional, the range, in which the router may move the terminal along its side: the smallest and
		                     the largest y-coordinate on the east and west side, x-coordinate on the north and south side.
		                     Default: ``None``, the terminal stays at its point.
		:raises ValueError:  If parameter 'point' is None.
		:raises TypeError:   If parameter 'point' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:  If parameter 'side' is None.
		:raises TypeError:   If parameter 'side' is not of type :class:`~pyTooling.Graph.Layout.PortSide`.
		:raises TypeError:   If parameter 'owner' is not of type :class:`Obstacle`.
		:raises LayoutError: If the box of parameter 'owner' has parameter 'point' not on the side given by parameter
		                     'side'; for a container, also not on the opposite side.
		:raises TypeError:   If parameter 'slide' is not a tuple of two numbers.
		:raises ValueError:  If parameter 'slide' is a range, which parameter 'point' is outside of.
		"""
		if point is None:
			raise ValueError("Parameter 'point' is None.")
		elif not isinstance(point, Point2D):
			ex = TypeError("Parameter 'point' is not of type 'Point2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(point)}'.")
			raise ex

		if side is None:
			raise ValueError("Parameter 'side' is None.")
		elif not isinstance(side, PortSide):
			ex = TypeError("Parameter 'side' is not of type 'PortSide'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(side)}'.")
			raise ex

		if owner is not None:
			if not isinstance(owner, Obstacle):
				ex = TypeError("Parameter 'owner' is not of type 'Obstacle'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(owner)}'.")
				raise ex

			box = owner._boundingBox
			if side is PortSide.East or side is PortSide.West:
				borders = (box._maxX, box._minX) if side is PortSide.East else (box._minX, box._maxX)
				across =  point._x
				inside =  box._minY - 1e-6 <= point._y <= box._maxY + 1e-6
			else:
				borders = (box._maxY, box._minY) if side is PortSide.South else (box._minY, box._maxY)
				across =  point._y
				inside =  box._minX - 1e-6 <= point._x <= box._maxX + 1e-6

			if owner._kind is ObstacleKind.Solid:
				borders = borders[:1]

			if not inside or all(abs(across - border) > 1e-6 for border in borders):
				ex = LayoutError(f"Terminal isn't on side '{side.name}' of its owner.")
				ex.add_note(f"Got point ({point._x}, {point._y}).")
				ex.add_note(f"Expected a point on the border of {owner!r}.")
				raise ex from ValueError("Parameter 'point' is not on the side given by parameter 'side' of parameter 'owner'.")

		if slide is not None:
			isRange = isinstance(slide, tuple) and len(slide) == 2 and all(isinstance(end, (float, int)) for end in slide)
			if not isRange:
				ex = TypeError("Parameter 'slide' is not a tuple of two numbers.")
				ex.add_note(f"Got type '{getFullyQualifiedName(slide)}'.")
				raise ex

			coordinate = point._y if side is PortSide.East or side is PortSide.West else point._x
			if not slide[0] - 1e-6 <= coordinate <= slide[1] + 1e-6:
				ex = ValueError("Parameter 'point' is outside of the range given by parameter 'slide'.")
				ex.add_note(f"Got coordinate {coordinate} and range {slide[0]}..{slide[1]}.")
				raise ex

		self._point = point
		self._side =  side
		self._owner = owner
		self._slide = slide

	@classmethod
	def BoxSides(cls, obstacle: Obstacle) -> tuple[Terminal, ...]:
		"""
		Return a terminal in the middle of each side of an obstacle's box, which may slide along the side.

		A sliding terminal keeps a tenth of the side's length away from the corners.

		:param obstacle:    The obstacle.
		:returns:           A 4-tuple consisting of:

		                    * The terminal on the east side.
		                    * The terminal on the south side.
		                    * The terminal on the west side.
		                    * The terminal on the north side.
		:raises ValueError: If parameter 'obstacle' is None.
		:raises TypeError:  If parameter 'obstacle' is not of type :class:`Obstacle`.
		"""
		if obstacle is None:
			raise ValueError("Parameter 'obstacle' is None.")
		elif not isinstance(obstacle, Obstacle):
			ex = TypeError("Parameter 'obstacle' is not of type 'Obstacle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(obstacle)}'.")
			raise ex

		center = obstacle._boundingBox.Center
		return (
			cls._OnBorder(obstacle, PortSide.East,  center._y),
			cls._OnBorder(obstacle, PortSide.South, center._x),
			cls._OnBorder(obstacle, PortSide.West,  center._y),
			cls._OnBorder(obstacle, PortSide.North, center._x)
		)

	@classmethod
	def _OnBorder(cls, obstacle: Obstacle, border: PortSide, coordinate: float, inwards: bool = False) -> Terminal:
		"""
		Return a terminal on a side of an obstacle's box, which may slide along the side.

		:param obstacle:   The obstacle.
		:param border:     The side of the box.
		:param coordinate: The coordinate along the side.
		:param inwards:    Optional, if ``True``, the route leaves to the inside of the box. Default: ``False``.
		:returns:          The terminal.
		"""
		box = obstacle._boundingBox
		if border is PortSide.East or border is PortSide.West:
			point =  Point2D(box._maxX if border is PortSide.East else box._minX, coordinate)
			low =    box._minY
			high =   box._maxY
			inside = PortSide.West if border is PortSide.East else PortSide.East
		else:
			point =  Point2D(coordinate, box._maxY if border is PortSide.South else box._minY)
			low =    box._minX
			high =   box._maxX
			inside = PortSide.North if border is PortSide.South else PortSide.South

		margin = (high - low) / 10
		slide =  (min(low + margin, coordinate), max(high - margin, coordinate))
		return cls(point, inside if inwards else border, owner=obstacle, slide=slide)

	@readonly
	def Point(self) -> Point2D[float]:
		"""
		Read-only property to access the point, where the route starts or ends (:attr:`_point`).

		:returns: The point.
		"""
		return self._point

	@readonly
	def Side(self) -> PortSide:
		"""
		Read-only property to access the side of the box, on which the route leaves the point (:attr:`_side`).

		:returns: The side.
		"""
		return self._side

	@readonly
	def Owner(self) -> Nullable[Obstacle]:
		"""
		Read-only property to access the obstacle, on whose border the point is (:attr:`_owner`).

		:returns: The obstacle, or ``None``, if the terminal belongs to no obstacle.
		"""
		return self._owner

	@readonly
	def Slide(self) -> Nullable[tuple[float, float]]:
		"""
		Read-only property to access the range, in which the terminal may move along its side (:attr:`_slide`).

		:returns: A 2-tuple consisting of the smallest and the largest coordinate, or ``None``, if the terminal is a pin.
		"""
		return self._slide

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of the terminal.

		:returns: The point and the side.
		"""
		return f"<Terminal ({self._point._x}, {self._point._y}) {self._side.name}>"


@export
def candidateTerminals(source: Obstacle, destination: Obstacle) -> tuple[tuple[Terminal, ...], tuple[Terminal, ...]]:
	"""
	Return the candidate terminals of a connector between two boxes, whose ends may be anywhere on them.

	The candidates are the middles of all sides. Where the boxes overlap in x- or y-direction, the two sides facing each
	other get a second candidate in the middle of the overlap, so a straight route is possible; the first and the last
	tenth of each side don't count, so the route keeps away from the corners. If one box is a container
	around the other one, its candidates lead inwards, each facing the middle of a side of the inner box.

	:param source:      The obstacle, where the connector starts.
	:param destination: The obstacle, where the connector ends; the same obstacle for a self-loop.
	:returns:           A 2-tuple consisting of:

	                    * The candidate terminals of the source, in a tuple.
	                    * The candidate terminals of the destination, in a tuple.
	:raises ValueError: If parameter 'source' is None.
	:raises TypeError:  If parameter 'source' is not of type :class:`Obstacle`.
	:raises ValueError: If parameter 'destination' is None.
	:raises TypeError:  If parameter 'destination' is not of type :class:`Obstacle`.
	"""
	for name, obstacle in (
		("source",      source),
		("destination", destination)
	):
		if obstacle is None:
			raise ValueError(f"Parameter '{name}' is None.")
		elif not isinstance(obstacle, Obstacle):
			ex = TypeError(f"Parameter '{name}' is not of type 'Obstacle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(obstacle)}'.")
			raise ex

	sourceBox =      source._boundingBox
	destinationBox = destination._boundingBox
	for outer, inner in (
		(source,      destination),
		(destination, source)
	):
		if outer is inner or outer._kind is not ObstacleKind.Container:
			continue

		box =      outer._boundingBox
		innerBox = inner._boundingBox
		isInside = box._minX <= innerBox._minX and innerBox._maxX <= box._maxX
		if isInside and box._minY <= innerBox._minY and innerBox._maxY <= box._maxY:
			center =    innerBox.Center
			terminals = (
				Terminal._OnBorder(outer, PortSide.East,  center._y, inwards=True),
				Terminal._OnBorder(outer, PortSide.South, center._x, inwards=True),
				Terminal._OnBorder(outer, PortSide.West,  center._y, inwards=True),
				Terminal._OnBorder(outer, PortSide.North, center._x, inwards=True)
			)
			sides = Terminal.BoxSides(inner)
			return (terminals, sides) if outer is source else (sides, terminals)

	sources =      list(Terminal.BoxSides(source))
	destinations = list(Terminal.BoxSides(destination))

	def findOverlap(
		sourceLow:       float,
		sourceHigh:      float,
		destinationLow:  float,
		destinationHigh: float
	) -> Nullable[float]:
		"""
		Nested function returning the middle of the overlap of two sides without their ends.

		:param sourceLow:       The coordinate of the first corner of the source's side.
		:param sourceHigh:      The coordinate of the second corner of the source's side.
		:param destinationLow:  The coordinate of the first corner of the destination's side.
		:param destinationHigh: The coordinate of the second corner of the destination's side.
		:returns:               The coordinate, or ``None``, if the sides don't overlap.
		"""
		sourceMargin =      (sourceHigh - sourceLow) / 10
		destinationMargin = (destinationHigh - destinationLow) / 10
		low =               max(sourceLow + sourceMargin, destinationLow + destinationMargin)
		high =              min(sourceHigh - sourceMargin, destinationHigh - destinationMargin)
		return (low + high) / 2 if low < high else None

	y = findOverlap(sourceBox._minY, sourceBox._maxY, destinationBox._minY, destinationBox._maxY)
	if y is not None:
		if sourceBox._maxX < destinationBox._minX:
			sources.append(Terminal._OnBorder(source, PortSide.East, y))
			destinations.append(Terminal._OnBorder(destination, PortSide.West, y))
		elif destinationBox._maxX < sourceBox._minX:
			sources.append(Terminal._OnBorder(source, PortSide.West, y))
			destinations.append(Terminal._OnBorder(destination, PortSide.East, y))

	x = findOverlap(sourceBox._minX, sourceBox._maxX, destinationBox._minX, destinationBox._maxX)
	if x is not None:
		if sourceBox._maxY < destinationBox._minY:
			sources.append(Terminal._OnBorder(source, PortSide.South, x))
			destinations.append(Terminal._OnBorder(destination, PortSide.North, x))
		elif destinationBox._maxY < sourceBox._minY:
			sources.append(Terminal._OnBorder(source, PortSide.North, x))
			destinations.append(Terminal._OnBorder(destination, PortSide.South, x))

	return tuple(sources), tuple(destinations)
