# ==================================================================================================================== #
#             _____           _ _               ____           _            _             ____  ____                   #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  / ___|__ _ _ __| |_ ___  ___(_) __ _ _ __ |___ \|  _ \                  #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` || |   / _` | '__| __/ _ \/ __| |/ _` | '_ \  __) | | | |                 #
# | |_) | |_| || | (_) | (_) | | | | | | (_| || |__| (_| | |  | ||  __/\__ \ | (_| | | | |/ __/| |_| |                 #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)____\__,_|_|   \__\___||___/_|\__,_|_| |_|_____|____/                  #
# |_|    |___/                          |___/                                                                          #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2025-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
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
"""An implementation of 2D cartesian shapes for Python."""
from __future__            import annotations

from copy                  import deepcopy
from enum                  import Enum
from math                  import atan2, cos, degrees, isclose, pi, radians, sin, sqrt
from typing                import TYPE_CHECKING, Any, ClassVar, Generic, Hashable, Iterable, Mapping, \
                                  Optional as Nullable, Self, Union

from pyTooling.Decorators  import export, readonly, deprecated
from pyTooling.Exceptions  import DataInconsistencyError, InvalidOperationError
from pyTooling.MetaClasses import ExtendedType, abstractclass, abstractmethod
from pyTooling.Common      import getFullyQualifiedName
from pyTooling.Cartesian2D import Coordinate, Base2D, Point2D, DerivedPoint2D, BaseVector2D, Vector2D, Offset2D, \
                                  BoundingBox2D, Element2D, Segment2D, LineSegment2D, ArcSegment2D, \
                                  EllipticalArcSegment2D, BezierSegment2D, CubicBezierSegment2D, SweepDirection, \
                                  AlreadyOwnedError, DuplicatePointError, DuplicatePortError, DuplicateLabelError, \
                                  NotEnoughCornersError, CrossingEdgesError, NotInSameFrameError, Angle, Corner, \
                                  chordPoint, circumcenter, toSineAndCosine

if TYPE_CHECKING:
	from pyTooling.Cartesian2D.Groups  import Group2D, Canvas2D
	from pyTooling.Cartesian2D.Drawing import Marker, Text

	_Text = Text
	"""Alias of :class:`~pyTooling.Cartesian2D.Drawing.Text` for annotations in a class with a property named ``Text``."""


@export
class PortsMixin(metaclass=ExtendedType, mixin=True):
	"""
	Mixin-class for elements having ports: shapes and groups.

	A port's position is relative to the element's :attr:`ReferencePoint`, so it moves and mirrors with the element. The
	class using this mixin implements :attr:`ReferencePoint` and mirrors its ports, when it is mirrored.
	"""

	_ports: Nullable[dict[Hashable, Port]]  #: Ports of the element by ID, or ``None``, if it has no ports.

	def __init__(self, ports: Nullable[Iterable[Port]] = None) -> None:
		"""
		Initializes the element's ports.

		The element takes the ports, which must not belong to another shape or group. All ports are checked before the
		element takes any, so a failing check leaves them free.

		:param ports:               Optional, ports of the element. Default: ``None``, no ports.
		:raises TypeError:          If parameter 'ports' is not iterable.
		:raises ValueError:         If an element of parameter 'ports' is None.
		:raises TypeError:          If an element of parameter 'ports' is not of type :class:`Port`.
		:raises AlreadyOwnedError:  If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError: If two elements of parameter 'ports' have the same ID.
		"""
		self._ports = None
		if ports is None:
			return
		elif isinstance(ports, Element2D):
			ex = TypeError("Parameter 'ports' is a single element, not an iterable of elements.")
			ex.add_note(f"Got type '{getFullyQualifiedName(ports)}'.")
			raise ex
		elif not isinstance(ports, Iterable):
			ex = TypeError("Parameter 'ports' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(ports)}'.")
			raise ex

		portDict = {}
		for port in ports:
			if port is None:
				raise ValueError("An element of parameter 'ports' is None.")
			elif not isinstance(port, Port):
				ex = TypeError("An element of parameter 'ports' is not of type 'Port'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(port)}'.")
				raise ex
			elif port._parent is not None:
				ex = AlreadyOwnedError("Port is owned by another element already.")
				ex.add_note(f"Got {port!r} owned by {port._parent!r}.")
				raise ex from ValueError("An element of parameter 'ports' belongs to another shape or group.")
			elif port._id in portDict:
				ex = DuplicatePortError("Element has a port with this ID already.")
				ex.add_note(f"Got ID '{port._id}'.")
				raise ex from ValueError("Two elements of parameter 'ports' have the same ID.")

			portDict[port._id] = port

		for port in portDict.values():
			port._parent = self

		if len(portDict) > 0:
			self._ports = portDict

	@readonly
	def Ports(self) -> Nullable[dict[Hashable, Port]]:
		"""
		Read-only property to access the element's ports by their ID (:attr:`_ports`).

		A port is added by creating it with the element as parameter ``parent``, or by giving it to the element's
		initializer in parameter ``ports``.

		:returns: Dictionary of ports by their ID, or ``None``, if the element has no ports.
		"""
		return self._ports

	@readonly
	@abstractmethod
	def ReferencePoint(self) -> Point2D:
		"""
		Read-only property to access the point, the positions of the element's ports are relative to.

		It's in the frame of the ports, like a polygon's first corner, a circle's center or a group's origin.

		:returns: The element's reference point.
		"""

	def _CopyPorts(self) -> Nullable[list[Port]]:
		"""
		Copy the element's ports for a copy of the element.

		:returns: List of port copies, or ``None``, if the element has no ports.
		"""
		return None if self._ports is None else [port.Copy() for port in self._ports.values()]

	def _DeepCopyPorts(self, memo: dict[int, Any]) -> Nullable[list[Port]]:
		"""
		Copy the element's ports for a deep copy of the element.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    List of port copies, or ``None``, if the element has no ports.
		"""
		return None if self._ports is None else [deepcopy(port, memo) for port in self._ports.values()]

	def _MirrorPortsX(self) -> None:
		"""
		Mirror the element's ports at a vertical axis through the reference point (inplace).
		"""
		if self._ports is not None:
			for port in self._ports.values():
				port._MirrorX()

	def _MirrorPortsY(self) -> None:
		"""
		Mirror the element's ports at a horizontal axis through the reference point (inplace).
		"""
		if self._ports is not None:
			for port in self._ports.values():
				port._MirrorY()

	def _MirrorPortsAt(self, normal: Vector2D[float]) -> None:
		"""
		Mirror the element's ports at a line through the reference point (inplace).

		:param normal: The normal of the line, of length 1.
		"""
		if self._ports is not None:
			for port in self._ports.values():
				port._MirrorAt(normal)

	def _RotatePorts(self, angle: float) -> None:
		"""
		Rotate the ports about the element's frame's origin, as the element is rotated (inplace).

		:param angle: The angle in degrees, counterclockwise with the y-axis up.
		"""
		if self._ports is not None:
			for port in self._ports.values():
				port._Rotate(angle)

	def _UniteMarkerBoxes(self, box: BoundingBox2D) -> BoundingBox2D:
		"""
		Unite a new bounding box with the decorated bounding boxes of the ports' markers (inplace).

		:param box: A new bounding box, in the frame of the ports.
		:returns:   The bounding box, enlarged by the markers' boxes.
		"""
		if self._ports is not None:
			for port in self._ports.values():
				if port._marker is not None:
					position = port.Position
					offset =   Offset2D(position._x, position._y)
					for shape in port._MarkerShapes():
						box |= shape.DecoratedBoundingBox + offset

		return box

	def _UniteRotatedMarkerBoxes(self, box: BoundingBox2D, sine: float, cosine: float) -> BoundingBox2D:
		"""
		Unite a new bounding box with the boxes of the ports' markers rotated about the frame's origin (inplace).

		A marker is rotated with its port's position.

		:param box:    A new bounding box, in the frame of the ports, of the rotated element.
		:param sine:   Sine of the angle, counterclockwise with the y-axis up.
		:param cosine: Cosine of the angle.
		:returns:      The bounding box, enlarged by the rotated markers' boxes.
		"""
		if self._ports is not None:
			for port in self._ports.values():
				if port._marker is not None:
					position = port.Position._Rotated(sine, cosine)
					offset =   Offset2D(position._x, position._y)
					for shape in port._MarkerShapes():
						box |= shape._RotatedDecoratedBoundingBox(sine, cosine) + offset

		return box


@export
class AreaLabelPlacement(Enum):
	"""
	Placement of an :class:`AreaLabel` relative to the bounding box of its shape or group, or at its reference point.

	Top and bottom are those of the canvas holding the element: with the y-axis pointing down, the top of an element has
	its smallest y-coordinate. A label turned with its element is placed at the element's bounding box in the label's
	turned frame.
	"""

	_horizontal: int  #: Horizontal side, -1 left, 0 center or 1 right.
	_vertical:   int  #: Vertical side, 1 top, 0 middle or -1 bottom.
	_outward:    int  #: Direction of the margin, -1 inside the bounding box, 1 outside or 0 at the reference point.

	def __new__(cls, value: int, horizontal: int, vertical: int, outward: int) -> Self:
		"""
		Create a member from its value, its sides and the direction of its margin.

		:param value:      The member's value.
		:param horizontal: Horizontal side: -1 left, 0 center, 1 right.
		:param vertical:   Vertical side: 1 top, 0 middle, -1 bottom.
		:param outward:    Direction of the margin: -1 inside the bounding box, 1 outside, 0 at the reference point.
		:returns:          The member.
		"""
		member =             object.__new__(cls)
		member._value_ =     value
		member._horizontal = horizontal
		member._vertical =   vertical
		member._outward =    outward

		return member

	TopLeft =            0,  -1,  1, -1  #: Inside the bounding box, in its top left corner.
	Top =                1,   0,  1, -1  #: Inside the bounding box, at the center of its top side.
	TopRight =           2,   1,  1, -1  #: Inside the bounding box, in its top right corner.
	Left =               3,  -1,  0, -1  #: Inside the bounding box, at the middle of its left side.
	Center =             4,   0,  0, -1  #: Inside the bounding box, at its center.
	Right =              5,   1,  0, -1  #: Inside the bounding box, at the middle of its right side.
	BottomLeft =         6,  -1, -1, -1  #: Inside the bounding box, in its bottom left corner.
	Bottom =             7,   0, -1, -1  #: Inside the bounding box, at the center of its bottom side.
	BottomRight =        8,   1, -1, -1  #: Inside the bounding box, in its bottom right corner.
	OutsideTopLeft =     9,  -1,  1,  1  #: Diagonally outside the bounding box' top left corner.
	OutsideTop =         10,  0,  1,  1  #: Above the bounding box, centered.
	OutsideTopRight =    11,  1,  1,  1  #: Diagonally outside the bounding box' top right corner.
	OutsideLeft =        12, -1,  0,  1  #: Left of the bounding box, in the middle.
	OutsideRight =       13,  1,  0,  1  #: Right of the bounding box, in the middle.
	OutsideBottomLeft =  14, -1, -1,  1  #: Diagonally outside the bounding box' bottom left corner.
	OutsideBottom =      15,  0, -1,  1  #: Below the bounding box, centered.
	OutsideBottomRight = 16,  1, -1,  1  #: Diagonally outside the bounding box' bottom right corner.
	Free =               17,  0,  0,  0  #: At the element's reference point; the text's position is the offset from it.

	@readonly
	def Horizontal(self) -> int:
		"""
		Read-only property to access the horizontal side of the placement (:attr:`_horizontal`).

		:returns: ``-1`` for left, ``0`` for the center, ``1`` for right.
		"""
		return self._horizontal

	@readonly
	def Vertical(self) -> int:
		"""
		Read-only property to access the vertical side of the placement (:attr:`_vertical`).

		:returns: ``1`` for the top, ``0`` for the middle, ``-1`` for the bottom.
		"""
		return self._vertical

	@readonly
	def Outward(self) -> int:
		"""
		Read-only property to access the direction of the placement's margin (:attr:`_outward`).

		:returns: ``-1`` inside the bounding box, ``1`` outside, ``0`` for :attr:`Free`.
		"""
		return self._outward


@export
class PathLabelPlacement(Enum):
	"""
	Side of a :class:`PathLabel` at its position on the outline of its shape.

	Left and right are seen in the outline's direction on the canvas holding the shape: on a segment running to the right
	of the canvas, left is above and right is below the outline.
	"""

	_side: int  #: Side of the outline, -1 left, 0 on it or 1 right.

	def __new__(cls, value: int, side: int) -> Self:
		"""
		Create a member from its value and its side.

		:param value: The member's value.
		:param side:  Side of the outline: -1 left, 0 on it, 1 right.
		:returns:     The member.
		"""
		member =         object.__new__(cls)
		member._value_ = value
		member._side =   side

		return member

	Left =  0, -1  #: Left of the outline, the text's estimated box the label's margin away from it.
	On =    1,  0  #: Centered on the outline.
	Right = 2,  1  #: Right of the outline, the text's estimated box the label's margin away from it.

	@readonly
	def Side(self) -> int:
		"""
		Read-only property to access the side of the outline (:attr:`_side`).

		:returns: ``-1`` for left, ``0`` on the outline, ``1`` for right.
		"""
		return self._side


@export
@abstractclass
class PathPosition(metaclass=ExtendedType, slots=True):
	"""
	Abstract base-class of an immutable position on the outline of a shape, where a :class:`PathLabel` is placed.

	A derived class names the position its own way: :class:`PathPositionOfPath` by a fraction of the whole outline's
	length, :class:`PathPositionOfSegment` by a fraction of one segment's length, :class:`PathPositionAtBend` by the joint
	of two segments. :meth:`OfPath`, :meth:`OfSegment` and :meth:`AtBend` create them; :attr:`Start`, :attr:`Center` and
	:attr:`End` are the fractions 0, 0.5 and 1 of the whole outline, the edge label placements ``TAIL``, ``CENTER`` and
	``HEAD`` of the :term:`Eclipse Layout Kernel`. A segment or bend is checked against the outline, when the label's
	position is computed.
	"""

	Start:  ClassVar[PathPositionOfPath]  #: The start point of the outline.
	Center: ClassVar[PathPositionOfPath]  #: The point at half of the outline's length.
	End:    ClassVar[PathPositionOfPath]  #: The end point of the outline.

	@classmethod
	def OfPath(cls, fraction: float) -> PathPositionOfPath:
		"""
		Create a position at a fraction of the whole outline's length.

		:param fraction:    Fraction of the outline's length from 0 (start point) to 1 (end point).
		:returns:           The new position.
		:raises ValueError: If parameter 'fraction' is None.
		:raises TypeError:  If parameter 'fraction' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'fraction' is out of range 0..1.
		"""
		return PathPositionOfPath(fraction)

	@classmethod
	def OfSegment(cls, segment: int, fraction: float) -> PathPositionOfSegment:
		"""
		Create a position at a fraction of one segment's length.

		``OfSegment(k, 0.5)`` is the middle of segment ``k``, whatever its length.

		:param segment:     Index of the segment, from 0.
		:param fraction:    Fraction of the segment's length from 0 (its start point) to 1 (its end point).
		:returns:           The new position.
		:raises ValueError: If parameter 'segment' is None.
		:raises TypeError:  If parameter 'segment' is not of type :class:`int`.
		:raises ValueError: If parameter 'segment' is negative.
		:raises ValueError: If parameter 'fraction' is None.
		:raises TypeError:  If parameter 'fraction' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'fraction' is out of range 0..1.
		"""
		return PathPositionOfSegment(segment, fraction)

	@classmethod
	def AtBend(cls, bend: int) -> PathPositionAtBend:
		"""
		Create a position at a bend: the joint where segment ``bend - 1`` ends and segment ``bend`` starts.

		:param bend:        Index of the bend, from 0.
		:returns:           The new position.
		:raises ValueError: If parameter 'bend' is None.
		:raises TypeError:  If parameter 'bend' is not of type :class:`int`.
		:raises ValueError: If parameter 'bend' is negative.
		"""
		return PathPositionAtBend(bend)

	@abstractmethod
	def _Values(self) -> tuple[float, ...]:
		"""
		Return the values identifying the position within its class, for comparing and hashing.

		:returns: A tuple containing the position's values.
		"""

	def __eq__(self, other: Any) -> bool:
		"""
		Compare two positions for equality.

		:param other:      Operand to compare against.
		:returns:          ``True``, if both positions are of the same class and have the same values.
		:raises TypeError: If the second operand is not of type :class:`PathPosition`.
		"""
		if not isinstance(other, PathPosition):
			ex = TypeError("Second operand is not supported by == operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: PathPosition")
			raise ex

		return self.__class__ is other.__class__ and self._Values() == other._Values()

	def __ne__(self, other: Any) -> bool:
		"""
		Compare two positions for inequality.

		:param other:      Operand to compare against.
		:returns:          ``True``, if the positions differ in class or values.
		:raises TypeError: If the second operand is not of type :class:`PathPosition`.
		"""
		if not isinstance(other, PathPosition):
			ex = TypeError("Second operand is not supported by != operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: PathPosition")
			raise ex

		return self.__class__ is not other.__class__ or self._Values() != other._Values()

	def __hash__(self) -> int:
		"""
		Returns a hash of the position's class and values.

		:returns: The hash value.
		"""
		return hash((self.__class__, self._Values()))


@export
class PathPositionOfPath(PathPosition):
	"""An immutable position at a fraction of the whole outline's length."""

	_fraction: float  #: Fraction of the outline's length.

	def __init__(self, fraction: float) -> None:
		"""
		Initializes a position at a fraction of the whole outline's length.

		:param fraction:    Fraction of the outline's length from 0 (start point) to 1 (end point).
		:raises ValueError: If parameter 'fraction' is None.
		:raises TypeError:  If parameter 'fraction' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'fraction' is out of range 0..1.
		"""
		if fraction is None:
			raise ValueError("Parameter 'fraction' is None.")
		elif not isinstance(fraction, (int, float)):
			ex = TypeError("Parameter 'fraction' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fraction)}'.")
			raise ex
		elif not 0 <= fraction <= 1:
			ex = ValueError("Parameter 'fraction' is out of range 0..1.")
			ex.add_note(f"Got value '{fraction}'.")
			raise ex

		self._fraction = fraction

	@readonly
	def Fraction(self) -> float:
		"""
		Read-only property to access the fraction of the outline's length (:attr:`_fraction`).

		:returns: The fraction from 0 to 1.
		"""
		return self._fraction

	def _Values(self) -> tuple[float, ...]:
		"""
		Return the values identifying the position within its class: the fraction.

		:returns: A 1-tuple consisting of the fraction.
		"""
		return (self._fraction, )

	def __repr__(self) -> str:
		"""
		Returns the position's class and fraction.

		:returns: Raw representation of the position.
		"""
		return f"PathPositionOfPath({self._fraction})"


@export
class PathPositionOfSegment(PathPosition):
	"""An immutable position at a fraction of one segment's length."""

	_segment:  int    #: Index of the segment.
	_fraction: float  #: Fraction of the segment's length.

	def __init__(self, segment: int, fraction: float) -> None:
		"""
		Initializes a position at a fraction of one segment's length.

		:param segment:     Index of the segment, from 0.
		:param fraction:    Fraction of the segment's length from 0 (its start point) to 1 (its end point).
		:raises ValueError: If parameter 'segment' is None.
		:raises TypeError:  If parameter 'segment' is not of type :class:`int`.
		:raises ValueError: If parameter 'segment' is negative.
		:raises ValueError: If parameter 'fraction' is None.
		:raises TypeError:  If parameter 'fraction' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'fraction' is out of range 0..1.
		"""
		if segment is None:
			raise ValueError("Parameter 'segment' is None.")
		elif not isinstance(segment, int) or isinstance(segment, bool):
			ex = TypeError("Parameter 'segment' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(segment)}'.")
			raise ex
		elif segment < 0:
			ex = ValueError("Parameter 'segment' is negative.")
			ex.add_note(f"Got value '{segment}'.")
			raise ex

		if fraction is None:
			raise ValueError("Parameter 'fraction' is None.")
		elif not isinstance(fraction, (int, float)):
			ex = TypeError("Parameter 'fraction' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fraction)}'.")
			raise ex
		elif not 0 <= fraction <= 1:
			ex = ValueError("Parameter 'fraction' is out of range 0..1.")
			ex.add_note(f"Got value '{fraction}'.")
			raise ex

		self._segment =  segment
		self._fraction = fraction

	@readonly
	def Segment(self) -> int:
		"""
		Read-only property to access the index of the segment (:attr:`_segment`).

		:returns: The segment's index, from 0.
		"""
		return self._segment

	@readonly
	def Fraction(self) -> float:
		"""
		Read-only property to access the fraction of the segment's length (:attr:`_fraction`).

		:returns: The fraction from 0 to 1.
		"""
		return self._fraction

	def _Values(self) -> tuple[float, ...]:
		"""
		Return the values identifying the position within its class: the segment and the fraction.

		:returns: A 2-tuple consisting of:

		          * The segment's index.
		          * The fraction.
		"""
		return (self._segment, self._fraction)

	def __repr__(self) -> str:
		"""
		Returns the position's class, segment and fraction.

		:returns: Raw representation of the position.
		"""
		return f"PathPositionOfSegment({self._segment}, {self._fraction})"


@export
class PathPositionAtBend(PathPosition):
	"""
	An immutable position at a bend: the joint where segment ``bend - 1`` ends and segment ``bend`` starts.

	An open outline has the bends 1 to the number of segments minus 1, a closed one also bend 0 at its start point.
	"""

	_bend: int  #: Index of the bend.

	def __init__(self, bend: int) -> None:
		"""
		Initializes a position at a bend.

		:param bend:        Index of the bend, from 0.
		:raises ValueError: If parameter 'bend' is None.
		:raises TypeError:  If parameter 'bend' is not of type :class:`int`.
		:raises ValueError: If parameter 'bend' is negative.
		"""
		if bend is None:
			raise ValueError("Parameter 'bend' is None.")
		elif not isinstance(bend, int) or isinstance(bend, bool):
			ex = TypeError("Parameter 'bend' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(bend)}'.")
			raise ex
		elif bend < 0:
			ex = ValueError("Parameter 'bend' is negative.")
			ex.add_note(f"Got value '{bend}'.")
			raise ex

		self._bend = bend

	@readonly
	def Bend(self) -> int:
		"""
		Read-only property to access the index of the bend (:attr:`_bend`).

		:returns: The bend's index, from 0.
		"""
		return self._bend

	def _Values(self) -> tuple[float, ...]:
		"""
		Return the values identifying the position within its class: the bend.

		:returns: A 1-tuple consisting of the bend's index.
		"""
		return (self._bend, )

	def __repr__(self) -> str:
		"""
		Returns the position's class and bend.

		:returns: Raw representation of the position.
		"""
		return f"PathPositionAtBend({self._bend})"


PathPosition.Start =  PathPositionOfPath(0)
PathPosition.Center = PathPositionOfPath(0.5)
PathPosition.End =    PathPositionOfPath(1)

_PathPosition = PathPosition
"""Alias of :class:`PathPosition` for annotations in a class with a property named ``PathPosition``."""


@export
class LabelsMixin(metaclass=ExtendedType, mixin=True):
	"""
	Mixin-class for elements having labels: shapes and groups.

	A label's position is computed from the element, in the coordinates of the element's ports: a shape's frame, a group's
	children's coordinates. So it moves, mirrors and rotates with the element. The class using this mixin implements
	:meth:`_LabelBoundingBox`, and mirrors and rotates its labels, when it is mirrored or rotated.
	"""

	_labels: Nullable[dict[Hashable, Label]]  #: Labels of the element by ID, or ``None``, if it has no labels.

	def __init__(self, labels: Nullable[Iterable[Label]] = None) -> None:
		"""
		Initializes the element's labels.

		The element takes the labels, which must not belong to another shape or group. All labels are checked before the
		element takes any, so a failing check leaves them free.

		:param labels:               Optional, labels of the element. Default: ``None``, no labels.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type :class:`Label`.
		:raises TypeError:           If an element of parameter 'labels' can't be a label of this element
		                             (:meth:`_AcceptsLabel`), like a :class:`PathLabel` of a group.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		"""
		self._labels = None
		if labels is None:
			return
		elif isinstance(labels, Element2D):
			ex = TypeError("Parameter 'labels' is a single element, not an iterable of elements.")
			ex.add_note(f"Got type '{getFullyQualifiedName(labels)}'.")
			raise ex
		elif not isinstance(labels, Iterable):
			ex = TypeError("Parameter 'labels' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(labels)}'.")
			raise ex

		labelDict = {}
		for label in labels:
			if label is None:
				raise ValueError("An element of parameter 'labels' is None.")
			elif not isinstance(label, Label):
				ex = TypeError("An element of parameter 'labels' is not of type 'Label'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(label)}'.")
				raise ex
			elif not self._AcceptsLabel(label):
				ex = TypeError(f"An element of parameter 'labels' can't be a label of a '{self.__class__.__name__}'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(label)}'.")
				raise ex
			elif label._parent is not None:
				ex = AlreadyOwnedError("Label is owned by another element already.")
				ex.add_note(f"Got {label!r} owned by {label._parent!r}.")
				raise ex from ValueError("An element of parameter 'labels' belongs to another shape or group.")
			elif label._id in labelDict:
				ex = DuplicateLabelError("Element has a label with this ID already.")
				ex.add_note(f"Got ID '{label._id}'.")
				raise ex from ValueError("Two elements of parameter 'labels' have the same ID.")

			labelDict[label._id] = label

		for label in labelDict.values():
			label._parent = self

		if len(labelDict) > 0:
			self._labels = labelDict

	@readonly
	def Labels(self) -> Nullable[dict[Hashable, Label]]:
		"""
		Read-only property to access the element's labels by their ID (:attr:`_labels`).

		A label is added by creating it with the element as parameter ``parent``, or by giving it to the element's
		initializer in parameter ``labels``. A renderer draws them in insertion order.

		:returns: Dictionary of labels by their ID, or ``None``, if the element has no labels.
		"""
		return self._labels

	@abstractmethod
	def _AcceptsLabel(self, label: Label) -> bool:
		"""
		Return whether the element can have a label of the label's class.

		:param label: A label given to the element's initializer.
		:returns:     ``True``, if the element can have the label.
		"""

	@abstractmethod
	def _LabelBoundingBox(self, sine: float, cosine: float) -> BoundingBox2D[float]:
		"""
		Compute the bounding box an area label is placed at: the element rotated about the origin of its labels'
		coordinates.

		:param sine:   Sine of the angle, counterclockwise with the y-axis up.
		:param cosine: Cosine of the angle.
		:returns:      A new bounding box, in the coordinates of the element's labels.
		"""

	def _AddLabel(self, label: Label) -> None:
		"""
		Register a new label, which was created with this element as parent.

		:param label:                The new label.
		:raises DuplicateLabelError: If the element has a label with the same ID.
		"""
		if (labels := self._labels) is None:
			self._labels = labels = {}
		elif label._id in labels:
			ex = DuplicateLabelError("Element has a label with this ID already.")
			ex.add_note(f"Got ID '{label._id}'.")
			raise ex from ValueError("Parameter 'parent' has a label with the same ID.")

		labels[label._id] = label

	def _CopyLabels(self) -> Nullable[list[Label]]:
		"""
		Copy the element's labels for a copy of the element.

		:returns: List of label copies, or ``None``, if the element has no labels.
		"""
		return None if self._labels is None else [label.Copy() for label in self._labels.values()]

	def _DeepCopyLabels(self, memo: dict[int, Any]) -> Nullable[list[Label]]:
		"""
		Copy the element's labels for a deep copy of the element.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    List of label copies, or ``None``, if the element has no labels.
		"""
		return None if self._labels is None else [deepcopy(label, memo) for label in self._labels.values()]

	def _MirrorLabelsX(self) -> None:
		"""
		Mirror the element's labels at a vertical axis (inplace).
		"""
		if self._labels is not None:
			for label in self._labels.values():
				label._MirrorX()

	def _MirrorLabelsY(self) -> None:
		"""
		Mirror the element's labels at a horizontal axis (inplace).
		"""
		if self._labels is not None:
			for label in self._labels.values():
				label._MirrorY()

	def _MirrorLabelsAt(self, normal: Vector2D[float]) -> None:
		"""
		Mirror the element's labels at a line (inplace).

		:param normal: The normal of the line, of length 1.
		"""
		if self._labels is not None:
			for label in self._labels.values():
				label._MirrorAt(normal)

	def _RotateLabels(self, angle: float) -> None:
		"""
		Turn the labels with the element, as it is rotated (inplace).

		:param angle: The angle in degrees, counterclockwise with the y-axis up.
		"""
		if self._labels is not None:
			for label in self._labels.values():
				label._Rotate(angle)

	def _UniteLabelBoxes(self, box: BoundingBox2D) -> BoundingBox2D:
		"""
		Unite a new bounding box with the estimated bounding boxes of the labels (inplace).

		:param box: A new bounding box, in the coordinates of the element's labels.
		:returns:   The bounding box, enlarged by the labels' boxes.
		"""
		if self._labels is not None:
			for label in self._labels.values():
				box |= label.BoundingBox

		return box

	def _UniteRotatedLabelBoxes(self, box: BoundingBox2D, sine: float, cosine: float) -> BoundingBox2D:
		"""
		Unite a new bounding box with the boxes of the labels rotated about the origin of their coordinates (inplace).

		A label's text is rotated with the label's position.

		:param box:    A new bounding box, in the coordinates of the element's labels, of the rotated element.
		:param sine:   Sine of the angle, counterclockwise with the y-axis up.
		:param cosine: Cosine of the angle.
		:returns:      The bounding box, enlarged by the rotated labels' boxes.
		"""
		if self._labels is not None:
			for label in self._labels.values():
				position = label.Position._Rotated(sine, cosine)
				box |= label._text._RotatedBoundingBox(sine, cosine) + Offset2D(position._x, position._y)

		return box


@export
class DerivedElementsMixin(metaclass=ExtendedType, mixin=True):
	"""
	Mixin-class for shapes with derived elements: segments, circles and points computed from the shape, like a
	triangle's altitudes or a polygon's centroid.

	A derived element is created on its first access and kept at its index in :attr:`_derivedElements`, so later accesses
	return the same element. It references the shape as its :attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`, and it
	moves, mirrors and rotates with the shape. Changed on its own, it disconnects: its entry becomes ``None``, and the
	next access creates a new derived element.

	A class numbers its derived elements after those of its base-class, so the indices of a base-class and a derived class
	don't overlap. Elements coinciding in a specialized class share one index, which it sets in its constants: a
	rectangle's diagonal intersection is its centroid, at the polygon's index. The class using this mixin moves, mirrors
	and rotates the derived elements in its ``_Move``, ``_Mirror*`` and ``_Rotate`` methods.
	"""

	_derivedElements: Nullable[list[Nullable[Union[Element2D, DerivedPoint2D]]]]  #: Derived elements, or ``None``.

	def __init__(self) -> None:
		"""
		Initializes the shape without derived elements.
		"""
		self._derivedElements = None

	def _GetDerivedElement(self, index: int) -> Nullable[Union[Element2D, DerivedPoint2D]]:
		"""
		Return the derived element at an index, if it was created and isn't disconnected.

		:param index: Index of the derived element.
		:returns:     The derived element, or ``None``, if the next access creates it.
		"""
		if (derivedElements := self._derivedElements) is None or index >= len(derivedElements):
			return None

		return derivedElements[index]

	def _AddDerivedElement(self, index: int, element: Union[Element2D, DerivedPoint2D]) -> None:
		"""
		Keep a new derived element at its index and link it to this shape.

		The list of derived elements is created on the first call and extended up to the index, where needed.

		:param index:   Index of the derived element.
		:param element: The new derived element.
		"""
		if (derivedElements := self._derivedElements) is None:
			self._derivedElements = derivedElements = [None] * (index + 1)
		elif index >= (count := len(derivedElements)):
			derivedElements.extend([None] * (index + 1 - count))

		derivedElements[index] = element
		element._derivedFrom =   self

	def _DisconnectDerivedElement(self, element: Union[Element2D, DerivedPoint2D]) -> None:
		"""
		Disconnect a derived element, which was changed on its own.

		Its entry becomes ``None``, so the next access creates a new derived element.

		:param element:                 The derived element.
		:raises DataInconsistencyError: If the shape has no derived elements yet.
		:raises DataInconsistencyError: If the shape doesn't keep the element.
		"""
		if (derivedElements := self._derivedElements) is None:
			ex = DataInconsistencyError("Shape has no derived elements yet.")
			ex.add_note(f"Got {element!r} derived from {self!r}.")
			raise ex

		for index, derivedElement in enumerate(derivedElements):
			if derivedElement is element:
				derivedElements[index] = None
				break
		else:
			ex = DataInconsistencyError("Derived element isn't kept by the shape it's derived from.")
			ex.add_note(f"Got {element!r} derived from {self!r}.")
			raise ex

		element._derivedFrom = None

	def _MoveDerivedElements(self, offset: BaseVector2D[Coordinate]) -> None:
		"""
		Move the derived elements by an offset, as the shape is moved (inplace).

		:param offset: The 2D-vector or 2D-offset to move by.
		"""
		if self._derivedElements is not None:
			for element in self._derivedElements:
				if element is not None:
					element._Move(offset)

	def _MirrorDerivedElementsX(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the derived elements at a vertical axis, as the shape is mirrored (inplace).

		:param twiceAxis: Twice the x-coordinate of the axis.
		"""
		if self._derivedElements is not None:
			for element in self._derivedElements:
				if element is not None:
					element._MirrorX(twiceAxis)

	def _MirrorDerivedElementsY(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the derived elements at a horizontal axis, as the shape is mirrored (inplace).

		:param twiceAxis: Twice the y-coordinate of the axis.
		"""
		if self._derivedElements is not None:
			for element in self._derivedElements:
				if element is not None:
					element._MirrorY(twiceAxis)

	def _MirrorDerivedElementsAt(self, normal: Vector2D[float], distance: float) -> None:
		"""
		Mirror the derived elements at the line ``nx * x + ny * y = distance``, as the shape is mirrored (inplace).

		:param normal:   The normal of the line, of length 1.
		:param distance: The signed distance of the line from the frame's origin.
		"""
		if self._derivedElements is not None:
			for element in self._derivedElements:
				if element is not None:
					element._MirrorAt(normal, distance)

	def _RotateDerivedElements(self, angle: float) -> None:
		"""
		Rotate the derived elements about the shape's frame's origin, as the shape is rotated (inplace).

		:param angle: The angle in degrees, counterclockwise with the y-axis up.
		"""
		if self._derivedElements is not None:
			for element in self._derivedElements:
				if element is not None:
					element._Rotate(angle)


@export
@abstractclass
class Shape(Element2D[Coordinate], LabelsMixin, PortsMixin, Generic[Coordinate]):
	"""
	Abstract base-class for all 2D cartesian shapes.

	A derived class declares its fields as slots, so a class derived from a shape can use slots too. It implements
	:attr:`~pyTooling.Cartesian2D.Element2D.BoundingBox`, :meth:`~pyTooling.Cartesian2D.Element2D._Move`,
	:attr:`~PortsMixin.ReferencePoint` and :attr:`Outline`.

	A shape owns its points. A group or canvas can hold it: given as parameter ``parent``, it registers the shape, when
	the shape is fully initialized.

	A shape can have :attr:`~PortsMixin.Ports`: named points, where a line can start or end. A port's position is relative
	to the shape's :attr:`~PortsMixin.ReferencePoint`, so it moves and mirrors with the shape.

	A shape can have :attr:`~LabelsMixin.Labels`: texts placed relative to its bounding box, its :attr:`Outline` or its
	reference point, so they move, mirror and rotate with the shape.
	"""

	def __init__(
		self,
		*,
		labels:        Nullable[Iterable[Label]] = None,
		ports:         Nullable[Iterable[Port]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a shape with its labels and ports.

		:param labels:               Optional, labels of the shape. Default: ``None``, no labels.
		:param ports:                Optional, ports of the shape. Default: ``None``, no ports.
		:param value:                Optional, value of the shape. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the derived class registers the shape in. Default:
		                             ``None``, no parent.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type :class:`Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type :class:`Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(value=value, keyValuePairs=keyValuePairs, parent=parent)
		LabelsMixin.__init__(self, labels)
		PortsMixin.__init__(self, ports)

	@readonly
	@abstractmethod
	def Outline(self) -> Path[Coordinate]:
		"""
		Read-only property to return a path tracing the shape's outline.

		The path is computed on each access, so it follows changes of the shape. It is in the shape's frame. A position
		along the outline is given as a fraction of its length to :meth:`Path.PointAtFraction`, like for
		:meth:`Port.FromOutline`.

		:returns: A new geometric path without parent, ports and values.
		"""

	@readonly
	def DecoratedBoundingBox(self) -> BoundingBox2D[Coordinate]:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing the shape, its stroke, the markers at
		the ends of a line, its port markers and its labels.

		A stroke is drawn centered on the outline, so it adds half its width on each side. The tip of a corner with an acute
		angle can lie outside of the bounding box.

		The bounding box is in the shape's frame. A label's box is the estimate of
		:attr:`Text.BoundingBox <pyTooling.Cartesian2D.Drawing.Text.BoundingBox>`.

		:returns: A new bounding box.
		"""
		box = self._UniteLineMarkerBoxes(self._AddStrokeMargin(self.BoundingBox), 0, 1)
		return self._UniteMarkerBoxes(self._UniteLabelBoxes(box))

	def _RotatedDecoratedBoundingBox(self, sine: float, cosine: float) -> BoundingBox2D[float]:
		"""
		Compute the axis-aligned bounding box of the shape, its stroke, the markers at the ends of a line, its port markers
		and its labels rotated about the shape's frame's origin.

		:param sine:   Sine of the angle, counterclockwise with the y-axis up.
		:param cosine: Cosine of the angle.
		:returns:      A new bounding box, in the shape's frame.
		"""
		box = self._UniteLineMarkerBoxes(self._AddStrokeMargin(self._RotatedBoundingBox(sine, cosine)), sine, cosine)
		box = self._UniteRotatedMarkerBoxes(box, sine, cosine)
		return self._UniteRotatedLabelBoxes(box, sine, cosine)

	def _AcceptsLabel(self, label: Label) -> bool:
		"""
		Return whether the shape can have a label of the label's class: a shape can have every label.

		:param label: A label given to the shape's initializer.
		:returns:     ``True``
		"""
		return True

	def _LabelBoundingBox(self, sine: float, cosine: float) -> BoundingBox2D[float]:
		"""
		Compute the bounding box an area label is placed at: the shape rotated about its frame's origin.

		:param sine:   Sine of the angle, counterclockwise with the y-axis up.
		:param cosine: Cosine of the angle.
		:returns:      A new bounding box, in the shape's frame.
		"""
		return self._RotatedBoundingBox(sine, cosine)


Segment2D._PARENT_TYPE = (Shape, )


@export
@abstractclass
class Decoration(Base2D[Coordinate], Generic[Coordinate]):
	"""
	Abstract base-class of an item attached to a shape or group, like a :class:`Port`.

	A decoration has an :attr:`ID`, unique among its kind within its shape or group, and belongs to the shape or group it
	was created with: its :attr:`~pyTooling.Cartesian2D.Base2D.Parent` is read-only. Its :attr:`Position` is computed from
	its shape or group, so it moves, mirrors and rotates with it. A decoration is the frame of what it draws, like a
	port's marker: :attr:`AbsoluteOffset` and :attr:`AbsoluteRotation` place it relative to the origin. Decorations are
	part of an element's :attr:`~pyTooling.Cartesian2D.Element2D.DecoratedBoundingBox`.

	A derived class names its kind in :attr:`_KIND_NAME`, implements :attr:`Position`, :meth:`Copy`, the mirror methods
	and :meth:`_Rotate`, and registers itself in its shape or group.
	"""

	_KIND_NAME: ClassVar[str]  #: Name of the derived class' kind in messages, like ``port``.

	_id: Hashable  #: ID of the decoration, unique among its kind within its shape or group.

	def __init__(self, decorationID: Hashable, *, parent: Nullable[Base2D[Coordinate]] = None) -> None:
		"""
		Initializes a decoration with its ID; the derived class registers it in its shape or group.

		The messages name the derived class' ID parameter, like ``portID``.

		:param decorationID: ID of the decoration, unique among its kind within its shape or group.
		:param parent:       Optional, the shape or group the decoration is added to. Default: ``None``, no parent.
		:raises ValueError:  If parameter 'decorationID' is None.
		:raises TypeError:   If parameter 'decorationID' is not hashable.
		:raises TypeError:   If parameter 'parent' is not of a type in :attr:`_PARENT_TYPE`.
		"""
		super().__init__(parent=parent)

		if decorationID is None:
			raise ValueError(f"Parameter '{self._KIND_NAME}ID' is None.")
		elif not isinstance(decorationID, Hashable):
			ex = TypeError(f"Parameter '{self._KIND_NAME}ID' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(decorationID)}'.")
			raise ex

		self._id = decorationID

	@Base2D.Parent.setter
	def Parent(self, parent: Nullable[Base2D[Coordinate]]) -> None:
		ex = TypeError(f"The parent of a '{getFullyQualifiedName(self)}' is read-only.")
		ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
		ex.add_note(f"A {self._KIND_NAME} is added to a shape or group, when it's created with it as parent.")
		raise ex

	@readonly
	def ID(self) -> Hashable:
		"""
		Read-only property to access the decoration's ID (:attr:`_id`).

		:returns: ID of the decoration, unique among its kind within its shape or group.
		"""
		return self._id

	@readonly
	@abstractmethod
	def Position(self) -> Point2D[Coordinate]:
		"""
		Read-only property to return the decoration's position in its frame.

		:returns: A new 2D-point without parent.
		"""

	@readonly
	def AbsoluteOffset(self) -> Offset2D[Coordinate]:
		"""
		Read-only property to return the offset of the decoration's position relative to the origin.

		The decoration is the frame of what it draws, so this is the offset those coordinates are moved by, after they are
		rotated by :attr:`AbsoluteRotation`.

		:returns: A new 2D-offset.
		"""
		position = self.Position
		offset =   Offset2D(position._x, position._y)
		if (frame := self.Frame) is None:
			return offset
		elif (rotation := frame.AbsoluteRotation) == 0:
			return offset + frame.AbsoluteOffset

		return offset._Rotated(*toSineAndCosine(rotation)) + frame.AbsoluteOffset

	@readonly
	def AbsoluteRotation(self) -> float:
		"""
		Read-only property to return the rotation of the decoration's frame relative to the origin.

		The decoration is the frame of what it draws, so that is rotated by this angle. It's the sum of the
		:attr:`~pyTooling.Cartesian2D.Groups.Group2D.Rotation` of all groups up the parent chain.

		:returns: The angle in degrees, counterclockwise with the y-axis up.
		"""
		return 0.0 if (frame := self.Frame) is None else frame.AbsoluteRotation

	@readonly
	def _ChildFrame(self) -> Decoration[Coordinate]:
		"""
		Read-only property to access the frame the coordinates of what the decoration draws are relative to: itself.

		:returns: This decoration.
		"""
		return self

	@abstractmethod
	def _MirrorX(self) -> None:
		"""
		Mirror the decoration at a vertical axis, as its shape or group is mirrored (inplace).
		"""

	@abstractmethod
	def _MirrorY(self) -> None:
		"""
		Mirror the decoration at a horizontal axis, as its shape or group is mirrored (inplace).
		"""

	@abstractmethod
	def _MirrorAt(self, normal: Vector2D[float]) -> None:
		"""
		Mirror the decoration at a line, as its shape or group is mirrored (inplace).

		:param normal: The normal of the line, of length 1.
		"""

	@abstractmethod
	def _Rotate(self, angle: float) -> None:
		"""
		Rotate the decoration, as its shape or group is rotated (inplace).

		:param angle: The angle in degrees, counterclockwise with the y-axis up.
		"""

	@abstractmethod
	def Copy(self) -> Self:
		"""
		Create a new decoration as a copy of this decoration, without a parent.

		:returns: Copy of this decoration.
		"""

	def __copy__(self) -> Self:
		"""
		Returns a copy of this decoration for :func:`copy.copy`.

		:returns: Copy of this decoration.
		"""
		return self.Copy()


@export
class MarkerPlacement(Enum):
	"""
	Placement of a :class:`~pyTooling.Cartesian2D.Drawing.Marker` at a :class:`Port`, along the port's direction.
	"""

	Centered = 0  #: The marker's middle is at the port, so half of it is outside the shape.
	Outside =  1  #: The marker is outside the shape and touches the port, like the circle of an inverted output.
	Inside =   2  #: The marker is inside the shape and touches the port, like the triangle of a clock input.


@export
class Port(Decoration[Coordinate], Generic[Coordinate]):
	"""
	A port is a named point of a shape or group, where a line can start or end.

	A port has no size and isn't drawn. Its position is an :attr:`Offset` from the
	:attr:`~PortsMixin.ReferencePoint` of its shape or group, so it moves and mirrors with it. An optional
	:attr:`Direction` points the way a line leaves or enters the shape at the port.

	An optional :attr:`Marker` is a shape or group drawn at the port's position, like a small square or triangle - a group
	combines several shapes, like a circle with a cross. Its coordinates are relative to the port's position.

	The marker can also be a :class:`~pyTooling.Cartesian2D.Drawing.Marker`, like the ones at the ends of a line. It is a
	value shared by any number of ports, and is drawn along the direction of each: at the port's :attr:`MarkerPlacement`,
	and pointing out of the shape or into it (:attr:`MarkerPointsInwards`).
	"""

	_KIND_NAME:   ClassVar[str] = "port"      #: Name of the kind in messages.
	_MARKER_TYPE: ClassVar[tuple[type, ...]]  #: Types a marker can have: a shape, a group of shapes, or a drawable marker.

	_offset:              Offset2D[Coordinate]                                             #: Position of the port, relative to the reference point.
	_direction:           Nullable[Vector2D[float]]                                        #: Direction of a line leaving the shape at the port, or ``None``.
	_marker:              Nullable[Union[Shape[Coordinate], Group2D[Coordinate], Marker]]  #: Drawn at the port's position, or ``None``.
	_markerPlacement:     MarkerPlacement                                                  #: Placement of a drawable marker along the direction.
	_markerPointsInwards: bool                                                             #: ``True``, if a drawable marker points into the shape.

	def __init__(
		self,
		portID:              Hashable,
		offset:              Offset2D[Coordinate],
		*,
		direction:           Nullable[Vector2D[float]] = None,
		marker:              Nullable[Union[Shape[Coordinate], Group2D[Coordinate], Marker]] = None,
		markerPlacement:     MarkerPlacement = MarkerPlacement.Centered,
		markerPointsInwards: bool = False,
		parent:              Nullable[PortsMixin] = None
	) -> None:
		"""
		Initializes a port at an offset from the reference point of a shape or group.

		The port takes a shape or group as its marker, which must not belong to another element. A
		:class:`~pyTooling.Cartesian2D.Drawing.Marker` can be shared; it needs a direction. The placement is only for such a
		marker, as the coordinates of a shape or group place it.

		:param portID:              ID of the port, unique within its shape or group.
		:param offset:              Position of the port, relative to the reference point of its shape or group.
		:param direction:           Optional, direction of a line leaving the shape at the port, like the outward normal
		                            of the edge the port is on. Default: ``None``, no direction.
		:param marker:              Optional, shape, group or drawable marker drawn at the port's position. Default:
		                            ``None``, no marker.
		:param markerPlacement:     Optional, placement of a drawable marker along the direction. Default:
		                            ``MarkerPlacement.Centered``.
		:param markerPointsInwards: Optional, if ``True``, a drawable marker points into the shape, otherwise out of it.
		                            Default: ``False``.
		:param parent:              Optional, the shape or group the port is added to. Default: ``None``, no parent.
		:raises ValueError:         If parameter 'portID' is None.
		:raises TypeError:          If parameter 'portID' is not hashable.
		:raises ValueError:         If parameter 'offset' is None.
		:raises TypeError:          If parameter 'offset' is not of type :class:`~pyTooling.Cartesian2D.Offset2D`.
		:raises TypeError:          If parameter 'direction' is not of type :class:`~pyTooling.Cartesian2D.Vector2D`.
		:raises ValueError:         If parameter 'direction' has no length.
		:raises ValueError:         If parameter 'direction' is None, while 'marker' is a drawable marker.
		:raises TypeError:          If parameter 'marker' is not of type :class:`Shape`,
		                            :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                            :class:`~pyTooling.Cartesian2D.Drawing.Marker`.
		:raises AlreadyOwnedError:  If parameter 'marker' belongs to another element.
		:raises ValueError:         If parameter 'markerPlacement' is None.
		:raises TypeError:          If parameter 'markerPlacement' is not of type :class:`MarkerPlacement`.
		:raises ValueError:         If parameter 'markerPlacement' is given without a drawable marker.
		:raises ValueError:         If parameter 'markerPointsInwards' is None.
		:raises TypeError:          If parameter 'markerPointsInwards' is not of type :class:`bool`.
		:raises ValueError:         If parameter 'markerPointsInwards' is given without a drawable marker.
		:raises TypeError:          If parameter 'parent' is not of type :class:`Shape` or
		                            :class:`~pyTooling.Cartesian2D.Groups.Group2D`.
		:raises DuplicatePortError: If parameter 'parent' has a port with the same ID.
		"""
		super().__init__(portID, parent=parent)

		if offset is None:
			raise ValueError("Parameter 'offset' is None.")
		elif not isinstance(offset, Offset2D):
			ex = TypeError("Parameter 'offset' is not of type 'Offset2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(offset)}'.")
			raise ex

		if direction is not None:
			if not isinstance(direction, Vector2D):
				ex = TypeError("Parameter 'direction' is not of type 'Vector2D'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(direction)}'.")
				raise ex
			elif direction._xOffset == 0 and direction._yOffset == 0:
				ex = ValueError("Parameter 'direction' has no length.")
				ex.add_note(f"Got {direction!r}.")
				raise ex

		if marker is not None:
			if not isinstance(marker, self._MARKER_TYPE):
				*typeNames, lastName = (f"'{markerType.__name__}'" for markerType in self._MARKER_TYPE)

				ex = TypeError(f"Parameter 'marker' is not of type {', '.join(typeNames)} or {lastName}.")
				ex.add_note(f"Got type '{getFullyQualifiedName(marker)}'.")
				raise ex
			elif not isinstance(marker, Base2D):
				if direction is None:
					ex = ValueError("Parameter 'direction' is None, while parameter 'marker' is drawn along it.")
					ex.add_note(f"Got {marker!r}.")
					raise ex
			elif marker._parent is not None:
				ex = AlreadyOwnedError("Element is owned by another element already.")
				ex.add_note(f"Got {marker!r} owned by {marker._parent!r}.")
				raise ex from ValueError("Parameter 'marker' belongs to another element.")

		hasPlacement = marker is not None and not isinstance(marker, Base2D)
		if markerPlacement is None:
			raise ValueError("Parameter 'markerPlacement' is None.")
		elif not isinstance(markerPlacement, MarkerPlacement):
			ex = TypeError("Parameter 'markerPlacement' is not of type 'MarkerPlacement'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(markerPlacement)}'.")
			raise ex
		elif markerPlacement is not MarkerPlacement.Centered and not hasPlacement:
			ex = ValueError("Parameter 'markerPlacement' is given without a drawable marker.")
			ex.add_note("The coordinates of a shape or group place it at the port.")
			raise ex

		if markerPointsInwards is None:
			raise ValueError("Parameter 'markerPointsInwards' is None.")
		elif not isinstance(markerPointsInwards, bool):
			ex = TypeError("Parameter 'markerPointsInwards' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(markerPointsInwards)}'.")
			raise ex
		elif markerPointsInwards and not hasPlacement:
			ex = ValueError("Parameter 'markerPointsInwards' is given without a drawable marker.")
			ex.add_note("The coordinates of a shape or group place it at the port.")
			raise ex

		if parent is not None:
			ports = parent._ports
			if ports is None:
				parent._ports = ports = {}
			elif portID in ports:
				ex = DuplicatePortError("Element has a port with this ID already.")
				ex.add_note(f"Got ID '{portID}'.")
				raise ex from ValueError("Parameter 'parent' has a port with the same ID.")

			ports[portID] = self

		self._offset =              offset.Copy()
		self._direction =           direction
		self._marker =              marker
		self._markerPlacement =     markerPlacement
		self._markerPointsInwards = markerPointsInwards

		if isinstance(marker, Base2D):
			marker._parent = self

	@classmethod
	def FromOutline(
		cls,
		portID:              Hashable,
		shape:               Shape[Coordinate],
		fraction:            Union[int, float],
		*,
		marker:              Nullable[Union[Shape[Coordinate], Group2D[Coordinate], Marker]] = None,
		markerPlacement:     MarkerPlacement = MarkerPlacement.Centered,
		markerPointsInwards: bool = False
	) -> Self:
		"""
		Create a port on the outline of a shape, at a fraction of the outline's length.

		The port is added to the shape. Its offset is the point at the fraction of the shape's :attr:`~Shape.Outline`,
		relative to the shape's :attr:`~PortsMixin.ReferencePoint`. Its direction is :meth:`Path.NormalAtFraction` there:
		the outward normal of a closed outline, the normal on the right of an open one. The port keeps its offset and
		direction, when the shape is changed afterwards.

		Six ports evenly on a circle are at the fractions ``k / 6`` for ``k`` from 0 to 5.

		:param portID:                 ID of the port, unique within the shape.
		:param shape:                  The shape the port is added to.
		:param fraction:               Position on the outline, as a fraction of its length from 0 (start point) to 1 (end
		                               point).
		:param marker:                 Optional, shape, group or drawable marker drawn at the port's position. Default:
		                               ``None``, no marker.
		:param markerPlacement:        Optional, placement of a drawable marker along the direction. Default:
		                               ``MarkerPlacement.Centered``.
		:param markerPointsInwards:    Optional, if ``True``, a drawable marker points into the shape, otherwise out of it.
		                               Default: ``False``.
		:returns:                      The new port of the shape.
		:raises ValueError:            If parameter 'portID' is None.
		:raises TypeError:             If parameter 'portID' is not hashable.
		:raises ValueError:            If parameter 'shape' is None.
		:raises TypeError:             If parameter 'shape' is not of type :class:`Shape`.
		:raises DuplicatePortError:    If parameter 'shape' has a port with the same ID.
		:raises ValueError:            If parameter 'fraction' is None.
		:raises TypeError:             If parameter 'fraction' is not of type :class:`float` or :class:`int`.
		:raises ValueError:            If parameter 'fraction' is out of range 0..1.
		:raises TypeError:             If parameter 'marker' is not of type :class:`Shape`,
		                               :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                               :class:`~pyTooling.Cartesian2D.Drawing.Marker`.
		:raises AlreadyOwnedError:     If parameter 'marker' belongs to another element.
		:raises ValueError:            If parameter 'markerPlacement' is None.
		:raises TypeError:             If parameter 'markerPlacement' is not of type :class:`MarkerPlacement`.
		:raises ValueError:            If parameter 'markerPlacement' is given without a drawable marker.
		:raises ValueError:            If parameter 'markerPointsInwards' is None.
		:raises TypeError:             If parameter 'markerPointsInwards' is not of type :class:`bool`.
		:raises ValueError:            If parameter 'markerPointsInwards' is given without a drawable marker.
		:raises InvalidOperationError: If the shape's outline has no length.
		"""
		if shape is None:
			raise ValueError("Parameter 'shape' is None.")
		elif not isinstance(shape, Shape):
			ex = TypeError("Parameter 'shape' is not of type 'Shape'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(shape)}'.")
			raise ex

		if fraction is None:
			raise ValueError("Parameter 'fraction' is None.")
		elif not isinstance(fraction, (int, float)):
			ex = TypeError("Parameter 'fraction' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fraction)}'.")
			raise ex
		elif not 0 <= fraction <= 1:
			ex = ValueError("Parameter 'fraction' is out of range 0..1.")
			ex.add_note(f"Got value '{fraction}'.")
			raise ex

		outline = shape.Outline
		lengths = outline._SegmentLengths()
		if (length := sum(lengths)) == 0:
			ex = InvalidOperationError("Outline of the shape has no length.")
			ex.add_note(f"Got {shape!r}.")
			raise ex

		point, direction = outline._PointAndDirectionAt(fraction * length, lengths)
		reference =        shape.ReferencePoint
		return cls(
			portID,
			Offset2D(point._x - reference._x, point._y - reference._y),
			direction=outline._NormalOf(direction),
			marker=marker,
			markerPlacement=markerPlacement,
			markerPointsInwards=markerPointsInwards,
			parent=shape
		)

	@readonly
	def Offset(self) -> Offset2D[Coordinate]:
		"""
		Read-only property to access the port's position relative to the reference point (:attr:`_offset`).

		:returns: Offset of the port from the reference point of its shape or group.
		"""
		return self._offset

	@readonly
	def Direction(self) -> Nullable[Vector2D[float]]:
		"""
		Read-only property to access the direction of a line leaving the shape at the port (:attr:`_direction`).

		A line entering the shape at the port runs against this direction.

		:returns: The direction, or ``None``, if the port has no direction.
		"""
		return self._direction

	@readonly
	def Marker(self) -> Nullable[Union[Shape[Coordinate], Group2D[Coordinate], Marker]]:
		"""
		Read-only property to access the shape, group or drawable marker drawn at the port's position (:attr:`_marker`).

		The coordinates of a shape or group are relative to the port's position.

		:returns: The marker, or ``None``, if the port has no marker.
		"""
		return self._marker

	@readonly
	def MarkerPlacement(self) -> MarkerPlacement:
		"""
		Read-only property to access the placement of a drawable marker along the direction (:attr:`_markerPlacement`).

		:returns: The placement, :attr:`MarkerPlacement.Centered` for a shape or group as marker, or without a marker.
		"""
		return self._markerPlacement

	@readonly
	def MarkerPointsInwards(self) -> bool:
		"""
		Read-only property to access, if a drawable marker points into the shape (:attr:`_markerPointsInwards`).

		:returns: ``True``, if the marker points into the shape; ``False``, if it points out of it, or if it is a shape or
		          group.
		"""
		return self._markerPointsInwards

	@readonly
	def Position(self) -> Point2D[Coordinate]:
		"""
		Read-only property to return the port's position in its frame.

		It's the :attr:`~PortsMixin.ReferencePoint` of its shape or group moved by :attr:`Offset`. A port's frame is the
		frame of its shape, or its group itself. A port without a parent is at its offset from the origin.

		:returns: A new 2D-point without parent.
		"""
		offset = self._offset
		if (parent := self._parent) is None:
			return Point2D(offset._xOffset, offset._yOffset)

		reference = parent.ReferencePoint
		return Point2D(reference._x + offset._xOffset, reference._y + offset._yOffset)

	@readonly
	def AbsolutePosition(self) -> Point2D[Coordinate]:
		"""
		Read-only property to return the port's position relative to the origin.

		A line in another group starting or ending at the port takes this position, converted into its own frame. The
		position is rotated and moved like a point's :attr:`~pyTooling.Cartesian2D.Point2D.Absolute` position.

		:returns: A new 2D-point without parent.
		"""
		offset = self.AbsoluteOffset
		return Point2D(offset._xOffset, offset._yOffset)

	@readonly
	def LinePosition(self) -> Point2D[Coordinate]:
		"""
		Read-only property to return the position, where a line outside of the shape starts or ends, in the port's frame.

		It's the port's :attr:`Position`, or the outer end of a drawable marker: a line up to the port would run below a
		marker, which is outside of the shape or centered on the port.

		:returns: A new 2D-point without parent.
		"""
		position = self.Position
		offset =   self._LineOffset(False)
		return Point2D(position._x + offset._xOffset, position._y + offset._yOffset)

	@readonly
	def AbsoluteLinePosition(self) -> Point2D[Coordinate]:
		"""
		Read-only property to return the position, where a line outside of the shape starts or ends, relative to the origin.

		:returns: A new 2D-point without parent.
		"""
		return self._AbsoluteLineEnd(False)

	def _LineOffset(self, isInside: bool) -> Offset2D[Coordinate]:
		"""
		Compute the offset from the port to the end of a line at a drawable marker.

		:param isInside: If ``True``, the line is inside the shape, like an edge in a frame, otherwise outside.
		:returns:        A new 2D-offset along the port's direction; ``(0, 0)``, if the marker isn't on the line's side.
		"""
		marker = self._marker
		if marker is None or isinstance(marker, Base2D):
			return Offset2D(0, 0)
		elif self._markerPlacement is MarkerPlacement.Centered:
			length = marker._length / 2
		elif (self._markerPlacement is MarkerPlacement.Inside) is isInside:
			length = marker._length
		else:
			return Offset2D(0, 0)

		x =     self._direction._xOffset
		y =     self._direction._yOffset
		scale = (-length if isInside else length) / sqrt(x ** 2 + y ** 2)
		return Offset2D(scale * x, scale * y)

	def _AbsoluteLineEnd(self, isInside: bool) -> Point2D[Coordinate]:
		"""
		Compute the position of the end of a line at a drawable marker, relative to the origin.

		:param isInside: If ``True``, the line is inside the shape, like an edge in a frame, otherwise outside.
		:returns:        A new 2D-point without parent.
		"""
		position = self.AbsoluteOffset
		offset =   self._LineOffset(isInside)
		if (rotation := self.AbsoluteRotation) != 0:
			offset = offset._Rotated(*toSineAndCosine(rotation))

		return Point2D(position._xOffset + offset._xOffset, position._yOffset + offset._yOffset)

	@readonly
	def AbsoluteDirection(self) -> Nullable[Vector2D[float]]:
		"""
		Read-only property to return the direction of a line leaving the shape at the port, relative to the origin.

		:attr:`Direction` is rotated by :attr:`AbsoluteRotation`.

		:returns: A new 2D-vector, or ``None``, if the port has no direction.
		"""
		if (direction := self._direction) is None:
			return None
		elif (rotation := self.AbsoluteRotation) == 0:
			return direction

		return direction._Rotated(*toSineAndCosine(rotation))

	def _MirrorX(self) -> None:
		"""
		Mirror the port at a vertical axis through the reference point (inplace).

		The offset, the direction and the marker flip their x-coordinates.
		"""
		self._offset._xOffset = -self._offset._xOffset
		if (direction := self._direction) is not None:
			self._direction = Vector2D(-direction._xOffset, direction._yOffset)

		if isinstance(self._marker, Base2D):
			self._marker._MirrorX(0)
		elif self._marker is not None:
			self._marker = self._marker._Mirrored()

	def _MirrorY(self) -> None:
		"""
		Mirror the port at a horizontal axis through the reference point (inplace).

		The offset, the direction and the marker flip their y-coordinates.
		"""
		self._offset._yOffset = -self._offset._yOffset
		if (direction := self._direction) is not None:
			self._direction = Vector2D(direction._xOffset, -direction._yOffset)

		if isinstance(self._marker, Base2D):
			self._marker._MirrorY(0)
		elif self._marker is not None:
			self._marker = self._marker._Mirrored()

	def _MirrorAt(self, normal: Vector2D[float]) -> None:
		"""
		Mirror the port at a line through the reference point (inplace).

		:param normal: The normal of the line, of length 1.
		"""
		offset = self._offset
		factor = 2 * (normal._xOffset * offset._xOffset + normal._yOffset * offset._yOffset)
		offset._xOffset -= factor * normal._xOffset
		offset._yOffset -= factor * normal._yOffset

		if (direction := self._direction) is not None:
			factor = 2 * (normal._xOffset * direction._xOffset + normal._yOffset * direction._yOffset)
			self._direction = Vector2D(
				direction._xOffset - factor * normal._xOffset,
				direction._yOffset - factor * normal._yOffset
			)

		if isinstance(self._marker, Base2D):
			self._marker._MirrorAt(normal, 0)
		elif self._marker is not None:
			self._marker = self._marker._Mirrored()

	def _Rotate(self, angle: float) -> None:
		"""
		Rotate the port's offset, its direction and its marker, as its shape or group is rotated (inplace).

		:param angle: The angle in degrees, counterclockwise with the y-axis up.
		"""
		sine, cosine = toSineAndCosine(angle)

		offset =          self._offset
		x =               offset._xOffset
		offset._xOffset = cosine * x - sine * offset._yOffset
		offset._yOffset = sine * x + cosine * offset._yOffset
		if (direction := self._direction) is not None:
			self._direction = direction._Rotated(sine, cosine)

		if isinstance(self._marker, Base2D):
			self._marker._Rotate(angle)

	def _MarkerShapes(
		self
	) -> tuple[Union[Shape[Coordinate], Group2D[Coordinate], Segment2D[Coordinate]], ...]:
		"""
		Return what is drawn at the port: its shape or group, or the new shapes of its drawable marker.

		The port is the parent of new shapes, which it doesn't know.

		:returns: A tuple containing the shapes in drawing order. It is empty, if the port has no marker.
		"""
		if self._marker is None:
			return ()
		elif isinstance(self._marker, Base2D):
			return (self._marker, )

		shapes = self._marker._ShapesAt(self)
		for shape in shapes:
			shape._parent = self

		return shapes

	def Copy(self) -> Self:
		"""
		Create a new port as a copy of this port.

		The copy has no parent. It holds a copy of the offset and of a shape or group as marker, the same direction, and the
		same drawable marker with its placement.

		:returns: Copy of this port.
		"""
		return self.__class__(
			self._id,
			self._offset,
			direction=self._direction,
			marker=self._marker.Copy() if isinstance(self._marker, Base2D) else self._marker,
			markerPlacement=self._markerPlacement,
			markerPointsInwards=self._markerPointsInwards
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this port for :func:`copy.deepcopy`.

		The copy has no parent. It holds a copy of the offset, a deep copy of a shape or group as marker, the same
		direction, and the same drawable marker with its placement.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this port.
		"""
		return self.__class__(
			self._id,
			self._offset,
			direction=self._direction,
			marker=deepcopy(self._marker, memo) if isinstance(self._marker, Base2D) else self._marker,
			markerPlacement=self._markerPlacement,
			markerPointsInwards=self._markerPointsInwards
		)

	def __repr__(self) -> str:
		"""
		Returns the port's ID and offset.

		:returns: Raw representation of the port.
		"""
		return f"Port({self._id!r}, {self._offset!r})"

	def __str__(self) -> str:
		"""
		Returns the port's ID and offset.

		:returns: String representation of the port.
		"""
		return f"Port {self._id} at {self._offset}"


Port._PARENT_TYPE =  (Shape, )
Port._MARKER_TYPE = (Shape, )


@export
@abstractclass
class Label(Decoration[Coordinate], Generic[Coordinate]):
	"""
	Abstract base-class of a label: a text attached to a shape or group, placed relative to it.

	A label is a :class:`Decoration`: it has an :attr:`~Decoration.ID`, unique among the labels of its shape or group, and
	a read-only parent. It owns a :class:`~pyTooling.Cartesian2D.Drawing.Text`.
	It's the text's frame: the text's position is the label's :attr:`Offset` from its :attr:`Position`, which a derived
	class computes from the element, in the coordinates of the element's ports. So the label moves and mirrors with the
	element, and turns with it: rotating the element adds the angle to :attr:`Rotation` and to the text's glyph angle. The
	glyphs are never mirrored.
	"""

	_KIND_NAME: ClassVar[str] = "label"  #: Name of the kind in messages.

	_text:     _Text     #: The label's text, its position relative to the label's position.
	_margin:   float     #: Distance of the text from the bounding box or the outline.
	_rotation: float     #: Angle the label is turned by with its element, counterclockwise with the y-axis up.

	def __init__(
		self,
		labelID:  Hashable,
		text:     _Text,
		*,
		margin:   float = 0.0,
		rotation: float = 0.0,
		parent:   Nullable[LabelsMixin] = None
	) -> None:
		"""
		Initializes a label of a text, the derived class registers it in its shape or group.

		The label takes the text, which must not belong to another element.

		:param labelID:            ID of the label, unique within its shape or group.
		:param text:               The label's text. Its position is the label's offset.
		:param margin:             Optional, distance of the text from the bounding box or the outline. Default: ``0.0``.
		:param rotation:           Optional, angle the label is turned by with its element, in degrees, counterclockwise
		                           with the y-axis up. Default: ``0.0``.
		:param parent:             Optional, the shape or group the label is added to. Default: ``None``, no parent.
		:raises ValueError:        If parameter 'labelID' is None.
		:raises TypeError:         If parameter 'labelID' is not hashable.
		:raises ValueError:        If parameter 'text' is None.
		:raises TypeError:         If parameter 'text' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Text`.
		:raises AlreadyOwnedError: If parameter 'text' belongs to another element.
		:raises ValueError:        If parameter 'margin' is None.
		:raises TypeError:         If parameter 'margin' is not of type :class:`float` or :class:`int`.
		:raises ValueError:        If parameter 'margin' is negative.
		:raises ValueError:        If parameter 'rotation' is None.
		:raises TypeError:         If parameter 'rotation' is not of type :class:`float` or :class:`int`.
		:raises TypeError:         If parameter 'parent' is not of a type in :attr:`_PARENT_TYPE`.
		"""
		super().__init__(labelID, parent=parent)

		from pyTooling.Cartesian2D.Drawing import Text

		if text is None:
			raise ValueError("Parameter 'text' is None.")
		elif not isinstance(text, Text):
			ex = TypeError("Parameter 'text' is not of type 'Text'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(text)}'.")
			raise ex
		elif text._parent is not None:
			ex = AlreadyOwnedError("Element is owned by another element already.")
			ex.add_note(f"Got {text!r} owned by {text._parent!r}.")
			raise ex from ValueError("Parameter 'text' belongs to another element.")

		if margin is None:
			raise ValueError("Parameter 'margin' is None.")
		elif not isinstance(margin, (int, float)):
			ex = TypeError("Parameter 'margin' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(margin)}'.")
			raise ex
		elif margin < 0:
			ex = ValueError("Parameter 'margin' is negative.")
			ex.add_note(f"Got value '{margin}'.")
			raise ex

		if rotation is None:
			raise ValueError("Parameter 'rotation' is None.")
		elif not isinstance(rotation, (int, float)):
			ex = TypeError("Parameter 'rotation' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rotation)}'.")
			raise ex

		self._text =     text
		self._margin =   margin
		self._rotation = rotation % 360
		text._parent =   self

	@readonly
	def Text(self) -> _Text:
		"""
		Read-only property to access the label's text (:attr:`_text`).

		The text's position is the label's :attr:`Offset` from its :attr:`Position`.

		:returns: The label's text.
		"""
		return self._text

	@readonly
	def Offset(self) -> Offset2D[Coordinate]:
		"""
		Read-only property to return the offset of the text from the label's position: the text's position.

		The offset moves the text after the placement, like ``Text(Point2D(20, 10), "x")`` by 20 to the right and 10
		along the y-axis. It mirrors and turns with the label.

		:returns: A new 2D-offset.
		"""
		position = self._text._position
		return Offset2D(position._x, position._y)

	@readonly
	def Margin(self) -> float:
		"""
		Read-only property to access the distance of the text from the bounding box or the outline (:attr:`_margin`).

		:returns: The margin, in the unit of the coordinates.
		"""
		return self._margin

	@readonly
	def Rotation(self) -> float:
		"""
		Read-only property to access the angle the label is turned by with its element (:attr:`_rotation`).

		Rotating the element adds the angle, mirroring negates it. The text's glyph angle turns along.

		:returns: The angle in degrees, counterclockwise with the y-axis up, from 0 to less than 360.
		"""
		return self._rotation

	@readonly
	def BoundingBox(self) -> BoundingBox2D[float]:
		"""
		Read-only property to return an estimate of the smallest axis-aligned bounding box enclosing the label's text.

		It's the text's estimated :attr:`~pyTooling.Cartesian2D.Drawing.Text.BoundingBox` moved by :attr:`Position`.

		:returns: A new bounding box.
		"""
		position = self.Position
		return self._text.BoundingBox + Offset2D(position._x, position._y)

	def _Up(self) -> int:
		"""
		Return the direction of the canvas' y-axis holding the label's element: ``1`` up, ``-1`` down.

		:returns: ``1``, if the y-axis points up or there is no canvas, else ``-1``.
		"""
		from pyTooling.Cartesian2D.Groups import Canvas2D, YAxisDirection

		frame = self.Frame
		while frame is not None and not isinstance(frame, Canvas2D):
			frame = frame.Frame

		return 1 if frame is None or frame._direction is YAxisDirection.Up else -1

	@abstractmethod
	def _MirrorPlacementX(self) -> None:
		"""
		Swap left and right of the placement, as the label is mirrored at a vertical axis (inplace).
		"""

	def _MirrorX(self) -> None:
		"""
		Mirror the label at a vertical axis (inplace).

		Left and right of the placement and of the text's alignment are swapped, :attr:`Rotation` is negated. The text's
		position flips its x-coordinate, and its glyph angle is negated; its glyphs aren't mirrored.
		"""
		from pyTooling.Cartesian2D.Drawing import TextAlignment

		self._MirrorPlacementX()
		self._rotation = -self._rotation % 360

		text = self._text
		text._MirrorX(0)
		if text._alignment is TextAlignment.Left:
			text._alignment = TextAlignment.Right
		elif text._alignment is TextAlignment.Right:
			text._alignment = TextAlignment.Left

	def _MirrorY(self) -> None:
		"""
		Mirror the label at a horizontal axis (inplace).

		The placement and the text's anchor stay, like for :meth:`Text.FlipY <pyTooling.Cartesian2D.Drawing.Text.FlipY>`;
		:attr:`Rotation` is negated. The text's position flips its y-coordinate, and its glyph angle is negated.
		"""
		self._rotation = -self._rotation % 360
		self._text._MirrorY(0)

	def _MirrorAt(self, normal: Vector2D[float]) -> None:
		"""
		Mirror the label at a line (inplace).

		A vertical or horizontal line mirrors like :meth:`_MirrorX` or :meth:`_MirrorY`. At an oblique line in the
		direction ``a``, the placement, the text's alignment and its anchor stay; an angle ``r`` becomes ``2a - r`` for
		:attr:`Rotation` and the glyphs, and the text's position is mirrored at the line through the label's position.

		:param normal: The normal of the line, of length 1.
		"""
		if normal._yOffset == 0:
			self._MirrorX()
			return
		elif normal._xOffset == 0:
			self._MirrorY()
			return

		twiceDirection = 2 * degrees(atan2(normal._xOffset, -normal._yOffset))
		text =           self._text
		text._position._MirrorAt(normal, 0)
		text._rotation = (twiceDirection - text._rotation) % 360
		self._rotation = (twiceDirection - self._rotation) % 360

	def _Rotate(self, angle: float) -> None:
		"""
		Turn the label with its shape: add the angle to :attr:`Rotation` and to the glyph angle, turn the offset (inplace).

		:param angle: The angle in degrees, counterclockwise with the y-axis up.
		"""
		self._rotation = (self._rotation + angle) % 360
		self._text._Rotate(angle)

	def __str__(self) -> str:
		"""
		Returns the label's text.

		:returns: String representation of the label.
		"""
		return self._text._content


@export
class AreaLabel(Label[Coordinate], Generic[Coordinate]):
	"""
	A label placed at the bounding box of its shape or group, or at its reference point.

	:attr:`Placement` puts the label's position at a corner, the middle of a side or the center of the element's bounding
	box, inside or outside it, or with :attr:`AreaLabelPlacement.Free` at the element's reference point. For every
	placement except ``Free``, the label sets the text's :attr:`~pyTooling.Cartesian2D.Drawing.Text.Alignment` and
	:attr:`~pyTooling.Cartesian2D.Drawing.Text.Anchor`, so the text extends from the position away from the border, or is
	centered on it - an alignment and anchor given with the text are replaced.
	"""

	_placement: AreaLabelPlacement  #: Placement of the label relative to its shape or group.

	def __init__(
		self,
		labelID:   Hashable,
		text:      _Text,
		placement: AreaLabelPlacement = AreaLabelPlacement.Center,
		*,
		margin:    float = 0.0,
		rotation:  float = 0.0,
		parent:    Nullable[LabelsMixin] = None
	) -> None:
		"""
		Initializes a label of a text at a placement relative to the bounding box of a shape or group.

		The label takes the text, which must not belong to another element.

		:param labelID:              ID of the label, unique within its shape or group.
		:param text:                 The label's text. Its position is the label's offset.
		:param placement:            Optional, placement of the label relative to its shape or group. Default:
		                             ``AreaLabelPlacement.Center``.
		:param margin:               Optional, distance of the text from the bounding box. Default: ``0.0``.
		:param rotation:             Optional, angle the label is turned by with its element, in degrees, counterclockwise
		                             with the y-axis up. Default: ``0.0``.
		:param parent:               Optional, the shape or group the label is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'labelID' is None.
		:raises TypeError:           If parameter 'labelID' is not hashable.
		:raises ValueError:          If parameter 'text' is None.
		:raises TypeError:           If parameter 'text' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Text`.
		:raises AlreadyOwnedError:   If parameter 'text' belongs to another element.
		:raises ValueError:          If parameter 'placement' is None.
		:raises TypeError:           If parameter 'placement' is not of type :class:`AreaLabelPlacement`.
		:raises ValueError:          If parameter 'margin' is None.
		:raises TypeError:           If parameter 'margin' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'margin' is negative.
		:raises ValueError:          If parameter 'rotation' is None.
		:raises TypeError:           If parameter 'rotation' is not of type :class:`float` or :class:`int`.
		:raises TypeError:           If parameter 'parent' is not of type :class:`Shape` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Group2D`.
		:raises DuplicateLabelError: If parameter 'parent' has a label with the same ID.
		"""
		super().__init__(labelID, text, margin=margin, rotation=rotation, parent=parent)

		from pyTooling.Cartesian2D.Drawing import TextAlignment, VerticalAnchor

		if placement is None:
			raise ValueError("Parameter 'placement' is None.")
		elif not isinstance(placement, AreaLabelPlacement):
			ex = TypeError("Parameter 'placement' is not of type 'AreaLabelPlacement'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(placement)}'.")
			raise ex

		self._placement = placement

		if (outward := placement._outward) != 0:
			horizontal = -outward * placement._horizontal
			vertical =   -outward * placement._vertical
			if horizontal < 0:
				text._alignment = TextAlignment.Left
			elif horizontal == 0:
				text._alignment = TextAlignment.Center
			else:
				text._alignment = TextAlignment.Right

			if vertical > 0:
				text._anchor = VerticalAnchor.Top
			elif vertical == 0:
				text._anchor = VerticalAnchor.Middle
			else:
				text._anchor = VerticalAnchor.Bottom

		if parent is not None:
			parent._AddLabel(self)

	@readonly
	def Placement(self) -> AreaLabelPlacement:
		"""
		Read-only property to access the placement of the label relative to its shape or group (:attr:`_placement`).

		Mirroring the element at a vertical axis swaps left and right.

		:returns: The label's placement.
		"""
		return self._placement

	@readonly
	def Position(self) -> Point2D[float]:
		"""
		Read-only property to return the label's position in the coordinates of its shape's or group's ports.

		For an inside or outside placement, it's the corner, the middle of a side or the center of the element's bounding
		box, moved inwards or outwards by :attr:`Margin`. The bounding box is the one of the element turned back by
		:attr:`Rotation`, and the position is turned by it, so a turned label stays at the same side of its element. Top
		and bottom are those of the canvas holding the element. With :attr:`AreaLabelPlacement.Free`, it's the element's
		reference point, like a polygon's first corner or a group's origin. A label without a parent is at the origin.

		:returns:                A new 2D-point without parent.
		:raises EmptyGroupError: If the label's group or a group inside it has no children.
		"""
		if (parent := self._parent) is None:
			return Point2D(0, 0)

		placement = self._placement
		if (outward := placement._outward) == 0:
			reference = parent.ReferencePoint
			return Point2D(reference._x, reference._y)

		sine, cosine = toSineAndCosine(self._rotation)

		box =      parent._LabelBoundingBox(-sine, cosine)
		margin =   outward * self._margin
		vertical = self._Up() * placement._vertical
		x =        (box._minX + box._maxX) / 2 + placement._horizontal * ((box._maxX - box._minX) / 2 + margin)
		y =        (box._minY + box._maxY) / 2 + vertical * ((box._maxY - box._minY) / 2 + margin)
		return Point2D(cosine * x - sine * y, sine * x + cosine * y)

	def _MirrorPlacementX(self) -> None:
		"""
		Swap left and right of the placement, as the label is mirrored at a vertical axis (inplace).
		"""
		placement = self._placement
		for member in AreaLabelPlacement:
			if (
				member._outward == placement._outward and member._horizontal == -placement._horizontal
				and member._vertical == placement._vertical
			):
				self._placement = member
				break

	def Copy(self) -> Self:
		"""
		Create a new area label as a copy of this label.

		The copy has no parent. It holds a copy of the text, and the same ID, placement, margin and rotation.

		:returns: Copy of this label.
		"""
		return self.__class__(
			self._id,
			self._text.Copy(),
			self._placement,
			margin=self._margin,
			rotation=self._rotation
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this area label for :func:`copy.deepcopy`.

		The copy has no parent. It holds a deep copy of the text, and the same ID, placement, margin and rotation.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this label.
		"""
		return self.__class__(
			deepcopy(self._id, memo),
			deepcopy(self._text, memo),
			self._placement,
			margin=self._margin,
			rotation=self._rotation
		)

	def __repr__(self) -> str:
		"""
		Returns the label's ID, text and placement.

		:returns: Raw representation of the label.
		"""
		return f"AreaLabel({self._id!r}, {self._text._content!r}, {self._placement})"


Label._PARENT_TYPE = (Shape, )


@export
class PathLabel(Label[Coordinate], Generic[Coordinate]):
	"""
	A label placed on or beside the outline of its shape, at a :class:`PathPosition`.

	:attr:`PathPosition` names the point on the outline - a fraction of the whole outline, of one segment, or a bend -,
	:attr:`Placement` the side: left or right of the outline, seen in its direction on the canvas, or on it. Beside the
	outline, the label is moved along the outline's normal, so the text's estimated bounding box is :attr:`Margin` away
	from it; at a bend, along the bisector of both segments' normals. The label sets the text's
	:attr:`~pyTooling.Cartesian2D.Drawing.Text.Alignment` and :attr:`~pyTooling.Cartesian2D.Drawing.Text.Anchor` to
	``Center`` and ``Middle``, replacing those given with the text. A group has no outline, so a path label belongs to a
	shape.
	"""

	_placement: PathLabelPlacement  #: Side of the outline the label is placed at.
	_position:  _PathPosition       #: Position of the label on the outline.

	def __init__(
		self,
		labelID:   Hashable,
		text:      _Text,
		placement: PathLabelPlacement = PathLabelPlacement.On,
		*,
		position:  _PathPosition = PathPosition.Center,
		margin:    float = 0.0,
		rotation:  float = 0.0,
		parent:    Nullable[Shape] = None
	) -> None:
		"""
		Initializes a label of a text at a position on the outline of a shape.

		The label takes the text, which must not belong to another element.

		:param labelID:              ID of the label, unique within its shape.
		:param text:                 The label's text. Its position is the label's offset.
		:param placement:            Optional, side of the outline. Default: ``PathLabelPlacement.On``.
		:param position:             Optional, position on the outline. Default: ``PathPosition.Center``.
		:param margin:               Optional, distance of the text from the outline. Default: ``0.0``.
		:param rotation:             Optional, angle the label is turned by with its shape, in degrees, counterclockwise
		                             with the y-axis up. Default: ``0.0``.
		:param parent:               Optional, the shape the label is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'labelID' is None.
		:raises TypeError:           If parameter 'labelID' is not hashable.
		:raises ValueError:          If parameter 'text' is None.
		:raises TypeError:           If parameter 'text' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Text`.
		:raises AlreadyOwnedError:   If parameter 'text' belongs to another element.
		:raises ValueError:          If parameter 'placement' is None.
		:raises TypeError:           If parameter 'placement' is not of type :class:`PathLabelPlacement`.
		:raises ValueError:          If parameter 'position' is None.
		:raises TypeError:           If parameter 'position' is not of type :class:`PathPosition`.
		:raises ValueError:          If parameter 'margin' is None.
		:raises TypeError:           If parameter 'margin' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'margin' is negative.
		:raises ValueError:          If parameter 'rotation' is None.
		:raises TypeError:           If parameter 'rotation' is not of type :class:`float` or :class:`int`.
		:raises TypeError:           If parameter 'parent' is not of type :class:`Shape`, like a group.
		:raises DuplicateLabelError: If parameter 'parent' has a label with the same ID.
		"""
		super().__init__(labelID, text, margin=margin, rotation=rotation, parent=parent)

		from pyTooling.Cartesian2D.Drawing import TextAlignment, VerticalAnchor

		if placement is None:
			raise ValueError("Parameter 'placement' is None.")
		elif not isinstance(placement, PathLabelPlacement):
			ex = TypeError("Parameter 'placement' is not of type 'PathLabelPlacement'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(placement)}'.")
			raise ex

		if position is None:
			raise ValueError("Parameter 'position' is None.")
		elif not isinstance(position, PathPosition):
			ex = TypeError("Parameter 'position' is not of type 'PathPosition'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(position)}'.")
			raise ex

		self._placement = placement
		self._position =  position
		text._alignment = TextAlignment.Center
		text._anchor =    VerticalAnchor.Middle

		if parent is not None:
			parent._AddLabel(self)

	@readonly
	def Placement(self) -> PathLabelPlacement:
		"""
		Read-only property to access the side of the outline the label is placed at (:attr:`_placement`).

		Mirroring the shape at a vertical axis swaps left and right.

		:returns: The label's side.
		"""
		return self._placement

	@readonly
	def PathPosition(self) -> _PathPosition:
		"""
		Read-only property to access the label's position on the outline (:attr:`_position`).

		:returns: The position on the outline.
		"""
		return self._position

	@readonly
	def Position(self) -> Point2D[float]:
		"""
		Read-only property to return the label's position in the frame of its shape.

		It's the point of :attr:`PathPosition` on the shape's :attr:`~Shape.Outline`. Left or right of the outline, it's
		moved along the outline's normal there - at a bend, along the bisector of both segments' normals -, so the text's
		estimated box is :attr:`Margin` away. A label without a parent is at the origin.

		:returns:                      A new 2D-point without parent.
		:raises InvalidOperationError: If the outline has no length.
		:raises InvalidOperationError: If the outline has no segment of a :class:`PathPositionOfSegment`.
		:raises InvalidOperationError: If the outline has no bend of a :class:`PathPositionAtBend`.
		"""
		if (parent := self._parent) is None:
			return Point2D(0, 0)

		outline = parent.Outline
		lengths = outline._SegmentLengths()
		if (length := sum(lengths)) == 0:
			ex = InvalidOperationError("Outline of the shape has no length.")
			ex.add_note(f"Got {parent!r}.")
			raise ex

		position = self._position
		count =    len(lengths)
		if isinstance(position, PathPositionOfPath):
			point, direction = outline._PointAndDirectionAt(position._fraction * length, lengths)
			normals =          (direction, )
		elif isinstance(position, PathPositionOfSegment):
			if (segment := position._segment) >= count:
				ex = InvalidOperationError(f"Outline has no segment {segment}.")
				ex.add_note(f"Got {count} segments of {parent!r}.")
				raise ex

			start =            sum(lengths[:segment])
			point, direction = outline._PointAndDirectionAt(start + position._fraction * lengths[segment], lengths)
			if position._fraction == 1 and segment < count - 1:
				_, direction = outline._PointAndDirectionAt(start + lengths[segment] * (1 - 1e-9), lengths)

			normals = (direction, )
		else:
			if (bend := position._bend) >= count or (bend == 0 and not outline._closed):
				ex = InvalidOperationError(f"Outline has no bend {bend}.")
				ex.add_note(f"Got {count} segments of {parent!r}, {'closed' if outline._closed else 'open'}.")
				raise ex

			start =            sum(lengths[:bend])
			point, direction = outline._PointAndDirectionAt(start, lengths)
			_, incoming =      outline._PointAndDirectionAt((start or length) - lengths[bend - 1] * 1e-9, lengths)
			normals =          (incoming, direction)

		if (side := self._placement._side) == 0:
			return point

		factor =  side * self._Up()
		normalX = sum(factor * normal._yOffset for normal in normals)
		normalY = sum(-factor * normal._xOffset for normal in normals)
		if (norm := sqrt(normalX ** 2 + normalY ** 2)) == 0:
			normalX = factor * direction._yOffset
			normalY = -factor * direction._xOffset
		else:
			normalX /= norm
			normalY /= norm

		box =      self._text.BoundingBox
		distance = self._margin + (abs(normalX) * (box._maxX - box._minX) + abs(normalY) * (box._maxY - box._minY)) / 2
		return Point2D(point._x + distance * normalX, point._y + distance * normalY)

	def _MirrorPlacementX(self) -> None:
		"""
		Swap left and right of the placement, as the label is mirrored at a vertical axis (inplace).
		"""
		if self._placement is PathLabelPlacement.Left:
			self._placement = PathLabelPlacement.Right
		elif self._placement is PathLabelPlacement.Right:
			self._placement = PathLabelPlacement.Left

	def Copy(self) -> Self:
		"""
		Create a new path label as a copy of this label.

		The copy has no parent. It holds a copy of the text, and the same ID, placement, position, margin and rotation.

		:returns: Copy of this label.
		"""
		return self.__class__(
			self._id,
			self._text.Copy(),
			self._placement,
			position=self._position,
			margin=self._margin,
			rotation=self._rotation
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this path label for :func:`copy.deepcopy`.

		The copy has no parent. It holds a deep copy of the text, and the same ID, placement, position, margin and rotation.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this label.
		"""
		return self.__class__(
			deepcopy(self._id, memo),
			deepcopy(self._text, memo),
			self._placement,
			position=self._position,
			margin=self._margin,
			rotation=self._rotation
		)

	def __repr__(self) -> str:
		"""
		Returns the label's ID, text, placement and position.

		:returns: Raw representation of the label.
		"""
		return f"PathLabel({self._id!r}, {self._text._content!r}, {self._placement}, {self._position!r})"


PathLabel._PARENT_TYPE = (Shape, )


@export
@abstractclass
class Geometry2D(Shape[Coordinate], Generic[Coordinate]):
	"""
	Abstract base-class for all 2D cartesian geometries: closed shapes enclosing an area.

	A derived class implements :attr:`Area` and :attr:`Perimeter`, besides the abstract members of :class:`Shape`.
	"""

	@readonly
	@abstractmethod
	def Area(self) -> float:
		"""
		Read-only property to return the area enclosed by the geometry.

		:returns: Area of the geometry.
		"""

	@readonly
	@abstractmethod
	def Perimeter(self) -> float:
		"""
		Read-only property to return the perimeter of the geometry, the length of its outline.

		:returns: Perimeter of the geometry.
		"""


@export
class Polygon(Geometry2D[Coordinate], DerivedElementsMixin, Generic[Coordinate]):
	"""
	A polygon is a closed shape, having three or more corners (vertices) connected by straight edges (sides).

	Its centroid and the midpoints of its edges are derived points (:class:`DerivedElementsMixin`): created on the first
	access and kept, they move, mirror and rotate with the polygon. A derived class numbers its derived elements after
	the polygon's.
	"""
	_CENTROID:      ClassVar[int] = 0  #: Index of the centroid.
	_EDGE_MIDPOINT: ClassVar[int] = 1  #: Index of the first edge's midpoint; the others follow in edge order.

	_points:   tuple[Point2D[Coordinate], ...]        #: A tuple of 2D-points describing the polygon's corners.
	_segments: tuple[LineSegment2D[Coordinate], ...]  #: A tuple of 2D line segments describing the polygon's edges.

	def __init__(
		self,
		points:        Iterable[Point2D[Coordinate]],
		*,
		copyPoints:    bool = True,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a polygon from its corners.

		The corners are connected in the given order, the last one back to the first one.

		The polygon owns its corners. Referenced points (``copyPoints=False``) must not be owned by another element.

		:param points:                 Corners of the polygon.
		:param copyPoints:             Optional, if ``True``, the given points are copied instead of referenced. Default:
		                               ``True``.
		:param labels:                 Optional, labels of the polygon. Default: ``None``, no labels.
		:param ports:                  Optional, ports of the polygon. Default: ``None``, no ports.
		:param value:                  Optional, value of the polygon. Default: ``None``.
		:param keyValuePairs:          Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:                 Optional, the group or canvas the polygon is added to. Default: ``None``, no parent.
		:raises ValueError:            If parameter 'points' is None.
		:raises TypeError:             If parameter 'points' is not iterable.
		:raises ValueError:            If an element of parameter 'points' is None.
		:raises TypeError:             If an element of parameter 'points' is not of type
		                               :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:     If an element of parameter 'points' is owned by another element, while
		                               'copyPoints' is ``False``. |br|
		                               Use ``copyPoints=True`` to copy the point.
		:raises DuplicatePointError:   If an element of parameter 'points' is given twice, while 'copyPoints' is
		                               ``False``. |br|
		                               Use ``copyPoints=True`` to copy the points.
		:raises NotEnoughCornersError: If parameter 'points' has fewer than 3 points.
		:raises CrossingEdgesError:    If two edges have a point in common, which isn't their shared corner.
		:raises ValueError:            If parameter 'copyPoints' is None.
		:raises TypeError:             If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:             If parameter 'labels' is not iterable.
		:raises ValueError:            If an element of parameter 'labels' is None.
		:raises TypeError:             If an element of parameter 'labels' is not of type
		                               :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:     If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError:   If two elements of parameter 'labels' have the same ID.
		:raises TypeError:             If parameter 'ports' is not iterable.
		:raises ValueError:            If an element of parameter 'ports' is None.
		:raises TypeError:             If an element of parameter 'ports' is not of type
		                               :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:     If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:    If two elements of parameter 'ports' have the same ID.
		:raises TypeError:             If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:             If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D`
		                               or :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(labels=labels, ports=ports, value=value, keyValuePairs=keyValuePairs, parent=parent)
		DerivedElementsMixin.__init__(self)

		if points is None:
			raise ValueError("Parameter 'points' is None.")
		elif isinstance(points, Element2D):
			ex = TypeError("Parameter 'points' is a single element, not an iterable of elements.")
			ex.add_note(f"Got type '{getFullyQualifiedName(points)}'.")
			raise ex
		elif not isinstance(points, Iterable):
			ex = TypeError("Parameter 'points' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(points)}'.")
			raise ex

		if copyPoints is None:
			raise ValueError("Parameter 'copyPoints' is None.")
		elif not isinstance(copyPoints, bool):
			ex = TypeError("Parameter 'copyPoints' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(copyPoints)}'.")
			raise ex

		pointList =  []
		seenPoints = set()
		for point in points:
			if point is None:
				raise ValueError("An element of parameter 'points' is None.")
			elif not isinstance(point, Point2D):
				ex = TypeError("An element of parameter 'points' is not of type 'Point2D'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(point)}'.")
				raise ex
			elif copyPoints:
				pointList.append(point.Copy())
			elif point._parent is not None:
				ex = AlreadyOwnedError("Point is owned by another element already.")
				ex.add_note(f"Got point {point} owned by {point._parent!r}.")
				ex.add_note("Use 'copyPoints=True' to copy the point.")
				raise ex from ValueError("An element of parameter 'points' is owned by another element.")
			elif point in seenPoints:
				ex = DuplicatePointError("Point is given twice.")
				ex.add_note(f"Got point {point}.")
				ex.add_note("Use 'copyPoints=True' to copy the points.")
				raise ex from ValueError("An element of parameter 'points' is given twice.")
			else:
				seenPoints.add(point)
				pointList.append(point)

		if len(pointList) < 3:
			ex = NotEnoughCornersError("Polygon has fewer than 3 corners.")
			ex.add_note(f"Got {len(pointList)} points.")
			raise ex from ValueError("Parameter 'points' has fewer than 3 points.")

		def orientation(start: Point2D[Coordinate], end: Point2D[Coordinate], point: Point2D[Coordinate]) -> Coordinate:
			"""
			Nested function computing on which side of the line from the start point to the end point a point is.

			:param start: Start point of the line.
			:param end:   End point of the line.
			:param point: The point to check.
			:returns:     Positive, if the point is on the left, negative, if it is on the right, 0, if it is on the line.
			"""
			return (end._x - start._x) * (point._y - start._y) - (end._y - start._y) * (point._x - start._x)

		count = len(pointList)
		for index in range(count):
			start =   pointList[index]
			end =     pointList[(index + 1) % count]
			nextEnd = pointList[(index + 2) % count]
			if orientation(start, end, nextEnd) == 0 and (
				(end._x - start._x) * (nextEnd._x - end._x) + (end._y - start._y) * (nextEnd._y - end._y) < 0
			):
				ex = CrossingEdgesError("Polygon has overlapping edges.")
				ex.add_note(f"Got edges ({start} → {end}) and ({end} → {nextEnd}).")
				raise ex from ValueError("Parameter 'points' describes edges running back along each other.")

			for otherIndex in range(index + 2, count if index > 0 else count - 1):
				otherStart =     pointList[otherIndex]
				otherEnd =       pointList[(otherIndex + 1) % count]
				startSide =      orientation(start, end, otherStart)
				endSide =        orientation(start, end, otherEnd)
				otherStartSide = orientation(otherStart, otherEnd, start)
				otherEndSide =   orientation(otherStart, otherEnd, end)
				if startSide * endSide < 0 and otherStartSide * otherEndSide < 0:
					ex = CrossingEdgesError("Polygon has crossing edges.")
					ex.add_note(f"Got edges ({start} → {end}) and ({otherStart} → {otherEnd}).")
					raise ex from ValueError("Parameter 'points' describes edges crossing or touching each other.")

				for side, lineStart, lineEnd, point in (
					(startSide,      start,      end,      otherStart),
					(endSide,        start,      end,      otherEnd),
					(otherStartSide, otherStart, otherEnd, start),
					(otherEndSide,   otherStart, otherEnd, end)
				):
					if (
						side == 0 and
						min(lineStart._x, lineEnd._x) <= point._x <= max(lineStart._x, lineEnd._x) and
						min(lineStart._y, lineEnd._y) <= point._y <= max(lineStart._y, lineEnd._y)
					):
						ex = CrossingEdgesError("Polygon has crossing edges.")
						ex.add_note(f"Got edges ({start} → {end}) and ({otherStart} → {otherEnd}).")
						raise ex from ValueError("Parameter 'points' describes edges crossing or touching each other.")

		self._points = corners = tuple(pointList)
		for corner in corners:
			corner._SetOwner(self)

		self._segments = tuple(
			LineSegment2D(start, end, copyPoints=False, parent=self)
			for start, end in zip(corners, (*corners[1:], corners[0]))
		)

		self.Parent = parent

	def ToPolyline(self) -> Polyline[Coordinate]:
		"""
		Create a new closed polyline with the corners of this polygon as its points.

		The polyline holds copies of the corners and of the ports; its first point is the polygon's first corner, so the
		ports keep their positions. It references the same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: A new closed polyline.
		"""
		return Polyline(
			self._points,
			closed=True,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def Copy(self) -> Self:
		"""
		Create a new polygon as a copy of this polygon.

		The copy holds copies of the corners, shared by its edges. It references the same :attr:`Value` and holds a shallow
		copy of the key-value-pairs.

		:returns: Copy of this polygon.
		"""
		return self.__class__(
			self._points,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __copy__(self) -> Self:
		"""
		Returns a copy of this polygon for :func:`copy.copy`.

		:returns: Copy of this polygon.
		"""
		return self.Copy()

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this polygon for :func:`copy.deepcopy`.

		The copy holds copies of the corners, shared by its edges, and deep copies of the :attr:`Value` and the
		key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this polygon.
		"""
		return self.__class__(
			self._points,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)

	@readonly
	def Points(self) -> tuple[Point2D[Coordinate], ...]:
		"""
		Read-only property to access the polygon's corners (:attr:`_points`).

		:returns: A tuple containing the corners, in drawing order.
		"""
		return self._points

	@readonly
	def Segments(self) -> tuple[LineSegment2D[Coordinate], ...]:
		"""
		Read-only property to access the polygon's edges (:attr:`_segments`).

		:returns: A tuple containing the edges, the last one connecting the last corner back to the first one.
		"""
		return self._segments

	@readonly
	def Area(self) -> float:
		"""
		Read-only property to return the area enclosed by the polygon.

		The corners may be given clockwise or counterclockwise.

		:returns: Area of the polygon.
		"""
		corners =   self._points
		twiceArea = 0
		for corner, nextCorner in zip(corners, (*corners[1:], corners[0])):
			twiceArea += corner._x * nextCorner._y - nextCorner._x * corner._y

		return abs(twiceArea) / 2

	@readonly
	def Perimeter(self) -> float:
		"""
		Read-only property to return the perimeter of the polygon, the sum of its edges' lengths.

		:returns: Perimeter of the polygon.
		"""
		corners =   self._points
		perimeter = 0.0
		for corner, nextCorner in zip(corners, (*corners[1:], corners[0])):
			perimeter += sqrt((nextCorner._x - corner._x) ** 2 + (nextCorner._y - corner._y) ** 2)

		return perimeter

	@readonly
	def Centroid(self) -> DerivedPoint2D[float]:
		"""
		Read-only property to return the centroid, the center of mass of the area enclosed by the polygon.

		The centroid of the area isn't the average of the corners, unless the polygon is a triangle. Summed over the edges
		from corner ``i`` to the next corner ``i+1``, with the signed area ``A = sum(x_i * y_(i+1) - x_(i+1) * y_i) / 2``,
		it is ``Cx = sum((x_i + x_(i+1)) * (x_i * y_(i+1) - x_(i+1) * y_i)) / (6 * A)``, and ``Cy`` alike with the
		y-coordinates in the first factor. The corners may be given clockwise or counterclockwise.

		The centroid is a derived point (:class:`~pyTooling.Cartesian2D.DerivedPoint2D`): created on the first access and
		kept, later accesses return the same point, which moves, mirrors and rotates with the polygon. Changed on its own,
		it disconnects, and the next access creates a new one.

		:returns: A point without owner.
		"""
		if (centroid := self._GetDerivedElement(self._CENTROID)) is not None:
			return centroid

		corners =   self._points
		twiceArea = 0
		momentX =   0
		momentY =   0
		for corner, nextCorner in zip(corners, (*corners[1:], corners[0])):
			cross =     corner._x * nextCorner._y - nextCorner._x * corner._y
			twiceArea += cross
			momentX +=   (corner._x + nextCorner._x) * cross
			momentY +=   (corner._y + nextCorner._y) * cross

		centroid = DerivedPoint2D(momentX / (3 * twiceArea), momentY / (3 * twiceArea))
		self._AddDerivedElement(self._CENTROID, centroid)

		return centroid

	def EdgeMidpoint(self, edge: LineSegment2D[Coordinate]) -> DerivedPoint2D[float]:
		"""
		Return the midpoint of an edge.

		The midpoint is a derived point (:class:`~pyTooling.Cartesian2D.DerivedPoint2D`): created on the first call and
		kept, later calls return the same point, which moves, mirrors and rotates with the polygon. Changed on its own, it
		disconnects, and the next call creates a new one.

		:param edge:        One of the polygon's edges (:attr:`Segments`).
		:returns:           A point without owner, halfway between the edge's start and end point.
		:raises ValueError: If parameter 'edge' is None.
		:raises TypeError:  If parameter 'edge' is not of type :class:`~pyTooling.Cartesian2D.LineSegment2D`.
		:raises ValueError: If parameter 'edge' is not one of the polygon's edges.
		"""
		if edge is None:
			raise ValueError("Parameter 'edge' is None.")
		elif not isinstance(edge, LineSegment2D):
			ex = TypeError("Parameter 'edge' is not of type 'LineSegment2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(edge)}'.")
			raise ex

		for index, segment in enumerate(self._segments):
			if segment is edge:
				break
		else:
			ex = ValueError("Parameter 'edge' is not an edge of the polygon.")
			ex.add_note(f"Got line segment {edge}.")
			raise ex

		if (midpoint := self._GetDerivedElement(self._EDGE_MIDPOINT + index)) is not None:
			return midpoint

		start =    edge._start
		end =      edge._end
		midpoint = DerivedPoint2D((start._x + end._x) / 2, (start._y + end._y) / 2)
		self._AddDerivedElement(self._EDGE_MIDPOINT + index, midpoint)

		return midpoint

	@readonly
	def BoundingBox(self) -> BoundingBox2D[Coordinate]:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing the polygon's corners.

		:returns: A new bounding box.
		"""
		return BoundingBox2D.FromPoints(self._points)

	def _RotatedBoundingBox(self, sine: float, cosine: float) -> BoundingBox2D[float]:
		"""
		Compute the smallest axis-aligned bounding box enclosing the polygon's corners rotated about its frame's origin.

		:param sine:   Sine of the angle, counterclockwise with the y-axis up.
		:param cosine: Cosine of the angle.
		:returns:      A new bounding box, in the polygon's frame.
		"""
		return BoundingBox2D.FromPoints(point._Rotated(sine, cosine) for point in self._points)

	@readonly
	def ReferencePoint(self) -> Point2D[Coordinate]:
		"""
		Read-only property to return the polygon's first corner, the positions of its ports are relative to.

		:returns: The polygon's first corner.
		"""
		return self._points[0]

	@readonly
	def Outline(self) -> Polyline[Coordinate]:
		"""
		Read-only property to return a closed polyline through the polygon's corners, tracing its outline.

		The polyline starts at the first corner and runs through the corners in their order, so it runs counterclockwise
		(y-axis up) or clockwise, as the corners are given. It holds copies of the corners.

		:returns: A new closed geometric polyline without parent, ports and values.
		"""
		return Polyline(self._points, closed=True)

	def CutCorners(self, corners: Mapping[Nullable[int], Nullable[Corner]]) -> Path[float]:
		"""
		Create a new closed path tracing the polygon's outline, whose corners are replaced by corner forms.

		A corner form (:class:`~pyTooling.Cartesian2D.Corner`) replaces its corner by an arc, a Bezier curve or a straight
		cut, limited to half the shorter of the corner's edges; a corner without a form stays sharp. The path runs through
		the corners in their order and starts at the end of the first corner's segment, or at the first corner, if it stays
		sharp.

		.. code-block:: Python

		   square =  Polygon((Point2D(0, 0), Point2D(40, 0), Point2D(40, 40), Point2D(0, 40)))
		   outline = square.CutCorners({0: ArcCorner(10), 2: ChamferCorner(10)})  # 5 lines, then the arc

		:param corners:     Corner forms by the index of their corner in :attr:`Points`, ``0`` for the first corner. Key
		                    ``None`` gives the form of every corner not named, value ``None`` keeps a corner sharp.
		:returns:           A new closed geometric path without parent, ports and values.
		:raises ValueError: If parameter 'corners' is None.
		:raises TypeError:  If parameter 'corners' is not a mapping.
		:raises TypeError:  If a key of parameter 'corners' is not of type :class:`int`.
		:raises ValueError: If a key of parameter 'corners' is out of range of the corners' indices.
		:raises TypeError:  If a value of parameter 'corners' is not of type :class:`~pyTooling.Cartesian2D.Corner`.
		"""
		if corners is None:
			raise ValueError("Parameter 'corners' is None.")
		elif not isinstance(corners, Mapping):
			ex = TypeError("Parameter 'corners' is not a mapping.")
			ex.add_note(f"Got type '{getFullyQualifiedName(corners)}'.")
			raise ex

		count = len(self._points)
		for index, corner in corners.items():
			if index is not None:
				if not isinstance(index, int):
					ex = TypeError("A key of parameter 'corners' is not of type 'int'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
					raise ex
				elif not 0 <= index < count:
					ex = ValueError(f"A key of parameter 'corners' is out of range 0..{count - 1}.")
					ex.add_note(f"Got value '{index}'.")
					raise ex

			if corner is not None and not isinstance(corner, Corner):
				ex = TypeError("A value of parameter 'corners' is not of type 'Corner'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(corner)}'.")
				raise ex

		default =  corners.get(None, None)
		resolved = {}
		for index in range(0, count):
			corner = corners.get(index, default)
			if corner is not None:
				resolved[index] = corner

		return Path(Corner._CutCorners(self._points, resolved, True), closed=True)

	def CutAllCorners(self, corner: Corner) -> Path[float]:
		"""
		Create a new path tracing the polygon's outline, whose corners are all replaced by one corner form.

		It is :meth:`CutCorners` with key ``None``: :pycode:`square.CutAllCorners(ArcCorner(5))` is
		:pycode:`square.CutCorners({None: ArcCorner(5)})`.

		:param corner:      The corner form of every corner.
		:returns:           A new geometric path without parent, ports and values.
		:raises ValueError: If parameter 'corner' is None.
		:raises TypeError:  If parameter 'corner' is not of type :class:`~pyTooling.Cartesian2D.Corner`.
		"""
		if corner is None:
			raise ValueError("Parameter 'corner' is None.")
		elif not isinstance(corner, Corner):
			ex = TypeError("Parameter 'corner' is not of type 'Corner'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(corner)}'.")
			raise ex

		return self.CutCorners({None: corner})

	def _Move(self, offset: BaseVector2D[Coordinate]) -> None:
		"""
		Move the polygon by moving all its corners and its derived elements (inplace).

		Its edges share the corners, so they move along.

		:param offset: The 2D-vector or 2D-offset to move by.
		"""
		for point in self._points:
			point += offset

		self._MoveDerivedElements(offset)

	def _MirrorX(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the polygon at a vertical axis by mirroring all its corners, its ports and its derived elements (inplace).

		Its edges share the corners, so they mirror along.

		:param twiceAxis: Twice the x-coordinate of the axis.
		"""
		for point in self._points:
			point._x = twiceAxis - point._x

		self._MirrorLabelsX()
		self._MirrorPortsX()
		self._MirrorDerivedElementsX(twiceAxis)

	def _MirrorY(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the polygon at a horizontal axis by mirroring all its corners, its ports and its derived elements (inplace).

		Its edges share the corners, so they mirror along.

		:param twiceAxis: Twice the y-coordinate of the axis.
		"""
		for point in self._points:
			point._y = twiceAxis - point._y

		self._MirrorLabelsY()
		self._MirrorPortsY()
		self._MirrorDerivedElementsY(twiceAxis)

	def _MirrorAt(self, normal: Vector2D[float], distance: float) -> None:
		"""
		Mirror the polygon at a line by mirroring all its corners, its ports and its derived elements (inplace).

		Its edges share the corners, so they mirror along. A trapezium, rectangle or square stays one.

		:param normal:   The normal of the line, of length 1.
		:param distance: The signed distance of the line from the frame's origin.
		"""
		for point in self._points:
			point._MirrorAt(normal, distance)

		self._MirrorLabelsAt(normal)
		self._MirrorPortsAt(normal)
		self._MirrorDerivedElementsAt(normal, distance)

	def _Rotate(self, angle: float) -> None:
		"""
		Rotate the polygon about its frame's origin by rotating its corners, its ports and its derived elements (inplace).

		Its edges share the corners, so they rotate along.

		:param angle: The angle in degrees, counterclockwise with the y-axis up.
		"""
		sine, cosine = toSineAndCosine(angle)
		for point in self._points:
			point._RotateBy(sine, cosine)

		self._RotateLabels(angle)
		self._RotatePorts(angle)
		self._RotateDerivedElements(angle)

	def __repr__(self) -> str:
		"""
		Returns the polygon's string representation.

		:returns: The string representation of the polygon.
		"""
		return f"{self.__class__.__name__}({', '.join(str(point) for point in self._points)})"

	def __str__(self) -> str:
		"""
		Returns the polygon's string equivalent.

		:returns: The string equivalent of the polygon, its outline from the first corner back to the first corner.
		"""
		return f"({' → '.join(str(point) for point in (*self._points, self._points[0]))})"


@export
class EquilateralMixin(metaclass=ExtendedType, mixin=True, expects=("_segments", "_SHAPE_NAME")):
	"""
	Mixin-class for polygons, whose edges (sides) all have the same length.

	A rhombus or an equilateral triangle is such a polygon. The class using this mixin calls its initializer after the
	polygon's initializer, so the edges are checked, before the polygon is added to its parent. It names the shape in
	``_SHAPE_NAME`` for the message of the check.
	"""

	_SHAPE_NAME: ClassVar[str]  #: Name of the shape with its indefinite article, like ``a rhombus``, for messages.

	def __init__(self) -> None:
		"""
		Initializes an equilateral polygon by checking, that all its edges have the same length.

		The lengths are compared with :func:`math.isclose`.

		:raises ValueError: If the edges have different lengths.
		"""
		edges =  self._segments
		length = edges[0].Length
		for edge in edges[1:]:
			if not isclose(edge.Length, length):
				ex = ValueError(f"Line segments (edges) of {self._SHAPE_NAME} have different lengths.")
				ex.add_note(f"Got lengths {', '.join(str(segment.Length) for segment in edges[:-1])} and {edges[-1].Length}.")
				raise ex

	@readonly
	def SideLength(self) -> float:
		"""
		Read-only property to return the length of the polygon's edges (sides).

		:returns: Length of the first edge, which all edges have.
		"""
		return self._segments[0].Length


@export
class RegularPolygonMixin(
	metaclass=ExtendedType,
	mixin=True,
	expects=("_points", "_CENTROID", "_INCIRCLE", "_CIRCUMCIRCLE", "_GetDerivedElement", "_AddDerivedElement")
):
	"""
	Mixin-class for regular polygons, whose edges (sides) have the same length and whose inner angles are equal.

	A square or an equilateral triangle is a regular polygon. Its center is the average of its corners, its centroid, and
	the center of its incircle and its circumcircle. The center and the circles are derived elements
	(:class:`DerivedElementsMixin`): the center shares the centroid's index, and the class using this mixin sets the
	indices of the circles in ``_INCIRCLE`` and ``_CIRCUMCIRCLE``.
	"""

	def _ComputeCenter(self) -> tuple[float, float]:
		"""
		Compute the center of the regular polygon, the average of its corners.

		:returns: A 2-tuple consisting of:

		          * The x-coordinate of the center.
		          * The y-coordinate of the center.
		"""
		corners = self._points
		count =   len(corners)
		return sum(corner._x for corner in corners) / count, sum(corner._y for corner in corners) / count

	@readonly
	def Center(self) -> DerivedPoint2D[float]:
		"""
		Read-only property to return the regular polygon's center, the average of its corners.

		The center is the polygon's centroid, the same derived point as :attr:`~Polygon.Centroid`: created on the first
		access of either property and kept, it moves, mirrors and rotates with the polygon. Changed on its own, it
		disconnects, and the next access creates a new one.

		:returns: A point without owner.
		"""
		if (center := self._GetDerivedElement(self._CENTROID)) is not None:
			return center

		x, y =   self._ComputeCenter()
		center = DerivedPoint2D(x, y)
		self._AddDerivedElement(self._CENTROID, center)

		return center

	@readonly
	def Circumradius(self) -> float:
		"""
		Read-only property to return the radius of the circumcircle, the distance of the corners from the center.

		:returns: The circumradius.
		"""
		x, y =   self._ComputeCenter()
		corner = self._points[0]
		return sqrt((corner._x - x) ** 2 + (corner._y - y) ** 2)

	@readonly
	def Apothem(self) -> float:
		"""
		Read-only property to return the apothem, the distance of the edges' midpoints from the center.

		It is the radius of the incircle.

		:returns: The apothem.
		"""
		x, y =  self._ComputeCenter()
		start = self._points[0]
		end =   self._points[1]
		return sqrt(((start._x + end._x) / 2 - x) ** 2 + ((start._y + end._y) / 2 - y) ** 2)

	@readonly
	def InnerAngle(self) -> Angle:
		"""
		Read-only property to return the inner angle at each corner.

		The angle is ``180 * (n - 2) / n`` degrees for ``n`` corners, an :class:`int` number of degrees, if ``n`` divides
		it, like 90 degrees for a square.

		:returns: A new angle.
		"""
		count =              len(self._points)
		quotient, remainder = divmod(180 * (count - 2), count)
		if remainder == 0:
			return Angle(degrees=quotient)

		return Angle(degrees=180 * (count - 2) / count)

	@readonly
	def Incircle(self) -> Circle[float]:
		"""
		Read-only property to return the incircle, the largest circle inside the regular polygon, touching all edges.

		Its center is the polygon's center, its radius the :attr:`Apothem`.

		The incircle is a derived element (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first
		access and kept, later accesses return the same circle, which moves, mirrors and rotates with the polygon. Moved,
		mirrored or rotated on its own, or added to a group, it disconnects, and the next access creates a new one.

		:returns: A circle without parent.
		"""
		if (incircle := self._GetDerivedElement(self._INCIRCLE)) is not None:
			return incircle

		x, y =     self._ComputeCenter()
		incircle = Circle(Point2D(x, y), self.Apothem, copyPoints=False)
		self._AddDerivedElement(self._INCIRCLE, incircle)

		return incircle

	@readonly
	def Circumcircle(self) -> Circle[float]:
		"""
		Read-only property to return the circumcircle, the circle through all corners.

		Its center is the polygon's center, its radius the :attr:`Circumradius`.

		The circumcircle is a derived element (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first
		access and kept, later accesses return the same circle, which moves, mirrors and rotates with the polygon. Moved,
		mirrored or rotated on its own, or added to a group, it disconnects, and the next access creates a new one.

		:returns: A circle without parent.
		"""
		if (circumcircle := self._GetDerivedElement(self._CIRCUMCIRCLE)) is not None:
			return circumcircle

		x, y =         self._ComputeCenter()
		circumcircle = Circle(Point2D(x, y), self.Circumradius, copyPoints=False)
		self._AddDerivedElement(self._CIRCUMCIRCLE, circumcircle)

		return circumcircle


@export
class Triangle(Polygon[Coordinate], Generic[Coordinate]):
	"""
	A triangle is a polygon, having three edges (sides) and three corners (vertices).

	Its altitudes, its incircle and its circumcircle are derived elements (:class:`DerivedElementsMixin`), like the
	polygon's centroid and edge midpoints: created on the first access and kept, they move, mirror and rotate with the
	triangle.
	"""

	_ALTITUDE:     ClassVar[int] = 4  #: Index of the first altitude; the others follow in corner order.
	_INCIRCLE:     ClassVar[int] = 7  #: Index of the incircle.
	_CIRCUMCIRCLE: ClassVar[int] = 8  #: Index of the circumcircle.

	def __init__(
		self,
		p0:            Point2D[Coordinate],
		p1:            Point2D[Coordinate],
		p2:            Point2D[Coordinate],
		*,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a triangle with 3 corners.

		The triangle copies the given corners, as a :class:`Polygon` does by default.

		:param p0:                   First corner.
		:param p1:                   Second corner.
		:param p2:                   Third corner.
		:param labels:               Optional, labels of the triangle. Default: ``None``, no labels.
		:param ports:                Optional, ports of the triangle. Default: ``None``, no ports.
		:param value:                Optional, value of the triangle. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the triangle is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'p0' is None.
		:raises TypeError:           If parameter 'p0' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p1' is None.
		:raises TypeError:           If parameter 'p1' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p2' is None.
		:raises TypeError:           If parameter 'p2' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises CrossingEdgesError:  If two edges have a point in common, which isn't their shared corner. |br|
		                             This happens, if the three corners are on one line.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__((p0, p1, p2), labels=labels, ports=ports, value=value, keyValuePairs=keyValuePairs)

		self.Parent = parent

	@readonly
	def InnerAngles(self) -> tuple[float, float, float]:
		"""
		Read-only property to return the inner angles at the corners.

		The angles are in the order of :attr:`Points`; their sum is 180 |degree|.

		:returns: A 3-tuple consisting of:

		          * The inner angle at the first corner in degrees.
		          * The inner angle at the second corner in degrees.
		          * The inner angle at the third corner in degrees.
		"""
		segment0, segment1, segment2 = self._segments
		return (
			180.0 - degrees(segment2.AngleTo(segment0)),
			180.0 - degrees(segment0.AngleTo(segment1)),
			180.0 - degrees(segment1.AngleTo(segment2))
		)

	@readonly
	def IsRightTriangle(self) -> bool:
		"""
		Read-only property to return, if one inner angle is 90 |degree|.

		The angles are compared with :func:`math.isclose`.

		:returns: ``True``, if one inner angle is 90 |degree|.
		"""
		angle0, angle1, angle2 = self.InnerAngles
		return isclose(angle0, 90.0) or isclose(angle1, 90.0) or isclose(angle2, 90.0)

	@readonly
	def IsIsoscelesTriangle(self) -> bool:
		"""
		Read-only property to return, if two edges have the same length.

		The lengths are compared with :func:`math.isclose`. An equilateral triangle is isosceles too.

		:returns: ``True``, if two edges have the same length.
		"""
		length0 = self._segments[0].Length
		length1 = self._segments[1].Length
		length2 = self._segments[2].Length
		return isclose(length0, length1) or isclose(length1, length2) or isclose(length2, length0)

	@readonly
	def IsEquilateralTriangle(self) -> bool:
		"""
		Read-only property to return, if all edges have the same length.

		The lengths are compared with :func:`math.isclose`.

		:returns: ``True``, if all edges have the same length.
		"""
		length0 = self._segments[0].Length
		length1 = self._segments[1].Length
		length2 = self._segments[2].Length
		return isclose(length0, length1) and isclose(length1, length2)

	def AltitudeFoot(self, corner: Point2D[Coordinate]) -> Point2D[float]:
		"""
		Compute the foot of the altitude from a corner.

		The foot is the point, where the line through the opposite edge meets the perpendicular from the corner. For an
		obtuse triangle, the foot of an altitude from an acute corner lies on the extension of the opposite edge.

		:param corner:      One of the triangle's corners (:attr:`Points`).
		:returns:           A new point without parent.
		:raises ValueError: If parameter 'corner' is None.
		:raises TypeError:  If parameter 'corner' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError: If parameter 'corner' is not one of the triangle's corners.
		"""
		if corner is None:
			raise ValueError("Parameter 'corner' is None.")
		elif not isinstance(corner, Point2D):
			ex = TypeError("Parameter 'corner' is not of type 'Point2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(corner)}'.")
			raise ex

		for index, point in enumerate(self._points):
			if point is corner:
				break
		else:
			ex = ValueError("Parameter 'corner' is not a corner of the triangle.")
			ex.add_note(f"Got point {corner}.")
			raise ex

		return self._AltitudeFoot(index)

	def _AltitudeFoot(self, index: int) -> Point2D[float]:
		"""
		Compute the foot of the altitude from the corner at an index, without checks.

		:param index: Index of the corner in :attr:`Points` (0, 1 or 2).
		:returns:     A new point without parent.
		"""
		corner =   self._points[index]
		opposite = self._segments[(index + 1) % 3]
		startX =   opposite._start._x
		startY =   opposite._start._y
		deltaX =   opposite._end._x - startX
		deltaY =   opposite._end._y - startY
		factor =   ((corner._x - startX) * deltaX + (corner._y - startY) * deltaY) / (deltaX * deltaX + deltaY * deltaY)
		return Point2D(startX + factor * deltaX, startY + factor * deltaY)

	def Altitude(self, corner: Point2D[Coordinate]) -> LineSegment2D[float]:
		"""
		Compute the altitude from a corner, the perpendicular from the corner to the line through the opposite edge.

		The altitude is a derived element (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first call
		and kept, later calls return the same line segment, which moves, mirrors and rotates with the triangle. Moved,
		mirrored or rotated on its own, or added to a group, it disconnects, and the next call creates a new one.

		:param corner:      One of the triangle's corners (:attr:`Points`).
		:returns:           A line segment without parent, from a copy of the corner to the foot of the altitude
		                    (:meth:`AltitudeFoot`).
		:raises ValueError: If parameter 'corner' is None.
		:raises TypeError:  If parameter 'corner' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError: If parameter 'corner' is not one of the triangle's corners.
		"""
		if corner is None:
			raise ValueError("Parameter 'corner' is None.")
		elif not isinstance(corner, Point2D):
			ex = TypeError("Parameter 'corner' is not of type 'Point2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(corner)}'.")
			raise ex

		for index, point in enumerate(self._points):
			if point is corner:
				break
		else:
			ex = ValueError("Parameter 'corner' is not a corner of the triangle.")
			ex.add_note(f"Got point {corner}.")
			raise ex

		if (altitude := self._GetDerivedElement(self._ALTITUDE + index)) is not None:
			return altitude

		altitude = LineSegment2D(corner.Copy(), self._AltitudeFoot(index), copyPoints=False)
		self._AddDerivedElement(self._ALTITUDE + index, altitude)

		return altitude

	def AltitudeVector(self, corner: Point2D[Coordinate]) -> Vector2D[float]:
		"""
		Compute the altitude from a corner as a vector, from the corner to the foot of the altitude.

		Its length is the altitude's length.

		:param corner:      One of the triangle's corners (:attr:`Points`).
		:returns:           A new 2D-vector, from the corner to the foot of the altitude (:meth:`AltitudeFoot`).
		:raises ValueError: If parameter 'corner' is None.
		:raises TypeError:  If parameter 'corner' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError: If parameter 'corner' is not one of the triangle's corners.
		"""
		if corner is None:
			raise ValueError("Parameter 'corner' is None.")
		elif not isinstance(corner, Point2D):
			ex = TypeError("Parameter 'corner' is not of type 'Point2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(corner)}'.")
			raise ex

		for index, point in enumerate(self._points):
			if point is corner:
				break
		else:
			ex = ValueError("Parameter 'corner' is not a corner of the triangle.")
			ex.add_note(f"Got point {corner}.")
			raise ex

		foot = self._AltitudeFoot(index)
		return Vector2D(foot._x - corner._x, foot._y - corner._y)

	def AltitudeOffset(self, corner: Point2D[Coordinate]) -> Offset2D[float]:
		"""
		Compute the altitude from a corner as an offset, from the corner to the foot of the altitude.

		Added to the corner, it gives the foot of the altitude.

		:param corner:      One of the triangle's corners (:attr:`Points`).
		:returns:           A new 2D-offset, from the corner to the foot of the altitude (:meth:`AltitudeFoot`).
		:raises ValueError: If parameter 'corner' is None.
		:raises TypeError:  If parameter 'corner' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError: If parameter 'corner' is not one of the triangle's corners.
		"""
		if corner is None:
			raise ValueError("Parameter 'corner' is None.")
		elif not isinstance(corner, Point2D):
			ex = TypeError("Parameter 'corner' is not of type 'Point2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(corner)}'.")
			raise ex

		for index, point in enumerate(self._points):
			if point is corner:
				break
		else:
			ex = ValueError("Parameter 'corner' is not a corner of the triangle.")
			ex.add_note(f"Got point {corner}.")
			raise ex

		foot = self._AltitudeFoot(index)
		return Offset2D(foot._x - corner._x, foot._y - corner._y)

	@readonly
	def Centroid(self) -> DerivedPoint2D[float]:
		"""
		Read-only property to return the centroid, the center of mass of the area enclosed by the triangle.

		In a triangle, it is the average of the corners, the intersection of the medians.

		The centroid is a derived point (:class:`~pyTooling.Cartesian2D.DerivedPoint2D`): created on the first access and
		kept, later accesses return the same point, which moves, mirrors and rotates with the triangle. Changed on its own,
		it disconnects, and the next access creates a new one.

		:returns: A point without owner.
		"""
		if (centroid := self._GetDerivedElement(self._CENTROID)) is not None:
			return centroid

		point0, point1, point2 = self._points
		centroid = DerivedPoint2D((point0._x + point1._x + point2._x) / 3, (point0._y + point1._y + point2._y) / 3)
		self._AddDerivedElement(self._CENTROID, centroid)

		return centroid

	@readonly
	def Inradius(self) -> float:
		"""
		Read-only property to return the radius of the incircle.

		:returns: The inradius: twice the area divided by the perimeter.
		"""
		return 2 * self.Area / self.Perimeter

	@readonly
	def Incircle(self) -> Circle[float]:
		"""
		Read-only property to return the incircle, the largest circle inside the triangle, touching all edges.

		The incircle is a derived element (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first
		access and kept, later accesses return the same circle, which moves, mirrors and rotates with the triangle. Moved,
		mirrored or rotated on its own, or added to a group, it disconnects, and the next access creates a new one.

		:returns: A circle without parent.
		"""
		if (incircle := self._GetDerivedElement(self._INCIRCLE)) is not None:
			return incircle

		point0, point1, point2 = self._points
		length0 =   self._segments[1].Length
		length1 =   self._segments[2].Length
		length2 =   self._segments[0].Length
		perimeter = length0 + length1 + length2
		center =    Point2D(
			(length0 * point0._x + length1 * point1._x + length2 * point2._x) / perimeter,
			(length0 * point0._y + length1 * point1._y + length2 * point2._y) / perimeter
		)
		incircle = Circle(center, 2 * self.Area / perimeter, copyPoints=False)
		self._AddDerivedElement(self._INCIRCLE, incircle)

		return incircle

	@readonly
	def Circumradius(self) -> float:
		"""
		Read-only property to return the radius of the circumcircle.

		:returns: The circumradius: the product of the edges' lengths divided by four times the area.
		"""
		length0 = self._segments[0].Length
		length1 = self._segments[1].Length
		length2 = self._segments[2].Length
		return length0 * length1 * length2 / (4 * self.Area)

	@readonly
	def Circumcircle(self) -> Circle[float]:
		"""
		Read-only property to return the circumcircle, the circle through all corners.

		The circumcircle is a derived element (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first
		access and kept, later accesses return the same circle, which moves, mirrors and rotates with the triangle. Moved,
		mirrored or rotated on its own, or added to a group, it disconnects, and the next access creates a new one.

		:returns: A circle without parent.
		"""
		if (circumcircle := self._GetDerivedElement(self._CIRCUMCIRCLE)) is not None:
			return circumcircle

		point0, point1, point2 = self._points
		square0 =     point0._x * point0._x + point0._y * point0._y
		square1 =     point1._x * point1._x + point1._y * point1._y
		square2 =     point2._x * point2._x + point2._y * point2._y
		deltaX12 =    point1._x - point2._x
		deltaX20 =    point2._x - point0._x
		deltaX01 =    point0._x - point1._x
		deltaY12 =    point1._y - point2._y
		deltaY20 =    point2._y - point0._y
		deltaY01 =    point0._y - point1._y
		denominator = 2 * (point0._x * deltaY12 + point1._x * deltaY20 + point2._x * deltaY01)
		center =      Point2D(
			(square0 * deltaY12 + square1 * deltaY20 + square2 * deltaY01) / denominator,
			-(square0 * deltaX12 + square1 * deltaX20 + square2 * deltaX01) / denominator
		)
		circumcircle = Circle(center, self.Circumradius, copyPoints=False)
		self._AddDerivedElement(self._CIRCUMCIRCLE, circumcircle)

		return circumcircle

	def Copy(self) -> Self:
		"""
		Create a new triangle as a copy of this triangle.

		The copy holds copies of the corners, shared by its edges. A copy of a derived shape, like a
		:class:`RightTriangle`, is of the same class, and its corners are checked again. It references the same
		:attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this triangle.
		"""
		return self.__class__(
			*self._points,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this triangle for :func:`copy.deepcopy`.

		The copy holds copies of the corners, shared by its edges, and deep copies of the :attr:`Value` and the
		key-value-pairs. A copy of a derived shape, like a :class:`RightTriangle`, is of the same class, and its corners
		are checked again.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this triangle.
		"""
		return self.__class__(
			*self._points,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class RightTriangle(Triangle[Coordinate]):
	"""
	A right triangle is a triangle, where one inner angle is 90 |degree| .
	"""
	_rightAngleIndex: int  #: Index of the corner with the right angle in :attr:`Points`.

	def __init__(
		self,
		p0:            Point2D[Coordinate],
		p1:            Point2D[Coordinate],
		p2:            Point2D[Coordinate],
		*,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a right triangle with 3 corners.

		The right angle may be at any of the corners.

		:param p0:                   First corner.
		:param p1:                   Second corner.
		:param p2:                   Third corner.
		:param labels:               Optional, labels of the triangle. Default: ``None``, no labels.
		:param ports:                Optional, ports of the triangle. Default: ``None``, no ports.
		:param value:                Optional, value of the triangle. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the triangle is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'p0' is None.
		:raises TypeError:           If parameter 'p0' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p1' is None.
		:raises TypeError:           If parameter 'p1' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p2' is None.
		:raises TypeError:           If parameter 'p2' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises CrossingEdgesError:  If two edges have a point in common, which isn't their shared corner. |br|
		                             This happens, if the three corners are on one line.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:          If no inner angle is 90 |degree|.
		"""
		super().__init__(p0, p1, p2, labels=labels, ports=ports, value=value, keyValuePairs=keyValuePairs)

		angle0, angle1, angle2 = self.InnerAngles
		if isclose(angle0, 90.0):
			self._rightAngleIndex = 0
		elif isclose(angle1, 90.0):
			self._rightAngleIndex = 1
		elif isclose(angle2, 90.0):
			self._rightAngleIndex = 2
		else:
			ex = ValueError("No inner angle of a right triangle is 90°.")
			ex.add_note(f"Got {angle0:.2f}°, {angle1:.2f}° and {angle2:.2f}°.")
			raise ex

		self.Parent = parent

	@readonly
	def RightAngleCorner(self) -> Point2D[Coordinate]:
		"""
		Read-only property to return the corner with the right angle (:attr:`_rightAngleIndex`).

		:returns: The corner, one of :attr:`Points`, where the inner angle is 90 |degree|.
		"""
		return self._points[self._rightAngleIndex]

	@readonly
	def Hypotenuse(self) -> LineSegment2D[Coordinate]:
		"""
		Read-only property to return the hypotenuse, the edge opposite the right angle.

		:returns: One of the triangle's edges (:attr:`Segments`).
		"""
		return self._segments[(self._rightAngleIndex + 1) % 3]

	@readonly
	def Circumcircle(self) -> Circle[float]:
		"""
		Read-only property to return the circumcircle, the circle through all corners.

		By Thales' theorem, its center is the midpoint of the :attr:`Hypotenuse` and its radius half the hypotenuse's
		length.

		The circumcircle is a derived element (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first
		access and kept, later accesses return the same circle, which moves, mirrors and rotates with the triangle. Moved,
		mirrored or rotated on its own, or added to a group, it disconnects, and the next access creates a new one.

		:returns: A circle without parent.
		"""
		if (circumcircle := self._GetDerivedElement(self._CIRCUMCIRCLE)) is not None:
			return circumcircle

		index =        self._rightAngleIndex
		start =        self._points[(index + 1) % 3]
		end =          self._points[(index + 2) % 3]
		center =       Point2D((start._x + end._x) / 2, (start._y + end._y) / 2)
		circumcircle = Circle(center, self._segments[(index + 1) % 3].Length / 2, copyPoints=False)
		self._AddDerivedElement(self._CIRCUMCIRCLE, circumcircle)

		return circumcircle

	def AdjacentLeg(self, corner: Point2D[Coordinate]) -> LineSegment2D[Coordinate]:
		"""
		Return the leg adjacent to an acute corner, the edge between that corner and the corner with the right angle.

		:param corner:      One of the two corners with an acute angle.
		:returns:           One of the triangle's edges (:attr:`Segments`).
		:raises ValueError: If parameter 'corner' is None.
		:raises TypeError:  If parameter 'corner' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError: If parameter 'corner' is not one of the triangle's corners.
		:raises ValueError: If parameter 'corner' is the corner with the right angle.
		"""
		if corner is None:
			raise ValueError("Parameter 'corner' is None.")
		elif not isinstance(corner, Point2D):
			ex = TypeError("Parameter 'corner' is not of type 'Point2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(corner)}'.")
			raise ex
		elif corner is self._points[self._rightAngleIndex]:
			ex = ValueError("Parameter 'corner' is the corner with the right angle.")
			ex.add_note(f"Got point {corner}.")
			raise ex

		for index, point in enumerate(self._points):
			if point is corner:
				break
		else:
			ex = ValueError("Parameter 'corner' is not a corner of the triangle.")
			ex.add_note(f"Got point {corner}.")
			raise ex

		thirdIndex = 3 - index - self._rightAngleIndex
		return self._segments[(thirdIndex + 1) % 3]

	def OppositeLeg(self, corner: Point2D[Coordinate]) -> LineSegment2D[Coordinate]:
		"""
		Return the leg opposite an acute corner, the edge between the other two corners.

		:param corner:      One of the two corners with an acute angle.
		:returns:           One of the triangle's edges (:attr:`Segments`).
		:raises ValueError: If parameter 'corner' is None.
		:raises TypeError:  If parameter 'corner' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError: If parameter 'corner' is not one of the triangle's corners.
		:raises ValueError: If parameter 'corner' is the corner with the right angle.
		"""
		if corner is None:
			raise ValueError("Parameter 'corner' is None.")
		elif not isinstance(corner, Point2D):
			ex = TypeError("Parameter 'corner' is not of type 'Point2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(corner)}'.")
			raise ex
		elif corner is self._points[self._rightAngleIndex]:
			ex = ValueError("Parameter 'corner' is the corner with the right angle.")
			ex.add_note(f"Got point {corner}.")
			raise ex

		for index, point in enumerate(self._points):
			if point is corner:
				return self._segments[(index + 1) % 3]

		ex = ValueError("Parameter 'corner' is not a corner of the triangle.")
		ex.add_note(f"Got point {corner}.")
		raise ex


@export
class IsoscelesTriangle(Triangle[Coordinate]):
	"""
	An isosceles triangle is a triangle, where two edges have the same length.
	"""

	def __init__(
		self,
		p0:            Point2D[Coordinate],
		p1:            Point2D[Coordinate],
		p2:            Point2D[Coordinate],
		*,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes an isosceles triangle with 3 corners.

		The two equally long edges may be any two of the three edges.

		:param p0:                   First corner.
		:param p1:                   Second corner.
		:param p2:                   Third corner.
		:param labels:               Optional, labels of the triangle. Default: ``None``, no labels.
		:param ports:                Optional, ports of the triangle. Default: ``None``, no ports.
		:param value:                Optional, value of the triangle. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the triangle is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'p0' is None.
		:raises TypeError:           If parameter 'p0' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p1' is None.
		:raises TypeError:           If parameter 'p1' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p2' is None.
		:raises TypeError:           If parameter 'p2' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises CrossingEdgesError:  If two edges have a point in common, which isn't their shared corner. |br|
		                             This happens, if the three corners are on one line.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:          If no two edges have the same length.
		"""
		super().__init__(p0, p1, p2, labels=labels, ports=ports, value=value, keyValuePairs=keyValuePairs)

		if not self.IsIsoscelesTriangle:
			ex = ValueError("No two line segments (edges) of an isosceles triangle have the same length.")
			ex.add_note(f"Got lengths {self._segments[0].Length}, {self._segments[1].Length} and {self._segments[2].Length}.")
			raise ex

		self.Parent = parent


@export
class EquilateralTriangle(IsoscelesTriangle[Coordinate], EquilateralMixin, RegularPolygonMixin):
	"""
	An equilateral triangle is an isosceles triangle, where all edges have the same length and all inner angles are
	60 |degree| .

	It is a regular polygon: its incircle and its circumcircle are those of :class:`RegularPolygonMixin`, around its
	center, the centroid.
	"""

	_SHAPE_NAME: ClassVar[str] = "an equilateral triangle"  #: Name of the shape with its article, for messages.

	Incircle =     RegularPolygonMixin.Incircle      #: The incircle around the center (:class:`RegularPolygonMixin`).
	Circumcircle = RegularPolygonMixin.Circumcircle  #: The circumcircle around the center (:class:`RegularPolygonMixin`).

	def __init__(
		self,
		p0:            Point2D[Coordinate],
		p1:            Point2D[Coordinate],
		p2:            Point2D[Coordinate],
		*,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes an equilateral triangle with 3 corners.

		:param p0:                   First corner.
		:param p1:                   Second corner.
		:param p2:                   Third corner.
		:param labels:               Optional, labels of the triangle. Default: ``None``, no labels.
		:param ports:                Optional, ports of the triangle. Default: ``None``, no ports.
		:param value:                Optional, value of the triangle. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the triangle is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'p0' is None.
		:raises TypeError:           If parameter 'p0' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p1' is None.
		:raises TypeError:           If parameter 'p1' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p2' is None.
		:raises TypeError:           If parameter 'p2' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises CrossingEdgesError:  If two edges have a point in common, which isn't their shared corner. |br|
		                             This happens, if the three corners are on one line.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:          If no two edges have the same length.
		:raises ValueError:          If the edges have different lengths.
		"""
		super().__init__(p0, p1, p2, labels=labels, ports=ports, value=value, keyValuePairs=keyValuePairs)
		EquilateralMixin.__init__(self)

		self.Parent = parent

	@readonly
	def InnerAngles(self) -> tuple[float, float, float]:
		"""
		Read-only property to return the inner angles at the corners: 60 |degree| each.

		:returns: A 3-tuple consisting of:

		          * The inner angle at the first corner in degrees: ``60.0``.
		          * The inner angle at the second corner in degrees: ``60.0``.
		          * The inner angle at the third corner in degrees: ``60.0``.
		"""
		return 60.0, 60.0, 60.0


@export
class Trapezium(Polygon[Coordinate], Generic[Coordinate]):
	"""
	A Trapezium is a four-sided polygon, having four edges (sides) and four corners (vertices).

	Its diagonals and their intersection are derived elements (:class:`DerivedElementsMixin`), like the polygon's
	centroid and edge midpoints: created on the first access and kept, they move, mirror and rotate with the trapezium.
	"""

	_DIAGONAL:                    ClassVar[int] = 5  #: Index of the first diagonal; the second follows.
	_DIAGONAL_INTERSECTION_POINT: ClassVar[int] = 7  #: Index of the diagonals' intersection.

	def __init__(
		self,
		p00:           Point2D[Coordinate],
		p01:           Point2D[Coordinate],
		p11:           Point2D[Coordinate],
		p10:           Point2D[Coordinate],
		*,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a trapezium with 4 corners.

		The trapezium copies the given corners, as a :class:`Polygon` does by default.

		:param p00:                  First corner.
		:param p01:                  Second corner.
		:param p11:                  Third corner.
		:param p10:                  Fourth corner.
		:param labels:               Optional, labels of the trapezium. Default: ``None``, no labels.
		:param ports:                Optional, ports of the trapezium. Default: ``None``, no ports.
		:param value:                Optional, value of the trapezium. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the trapezium is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'p00' is None.
		:raises TypeError:           If parameter 'p00' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p01' is None.
		:raises TypeError:           If parameter 'p01' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p11' is None.
		:raises TypeError:           If parameter 'p11' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p10' is None.
		:raises TypeError:           If parameter 'p10' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises CrossingEdgesError:  If two edges have a point in common, which isn't their shared corner.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			(p00, p01, p11, p10),
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=parent
		)

	@property
	@deprecated(
		"Property 'Trapezium.points' is deprecated since pyTooling v10.2.0, use 'Trapezium.Points'. "
		"It's removed in pyTooling v11."
	)
	def points(self) -> tuple[Point2D[Coordinate], ...]:
		"""
		Property to access the trapezium's corners (:attr:`_points`).

		.. deprecated:: 10.2.0

		   Use :attr:`Points`, which is read-only; removed in v11. Reading or assigning this property emits a
		   :exc:`DeprecationWarning`.

		An assigned iterable is stored as a tuple. Its elements are referenced, not copied, and the edges in
		:attr:`Segments` aren't updated. The trapezium takes ownership of the assigned points and releases its previous
		corners.

		:returns:                    A tuple containing the corners, in drawing order.
		:raises ValueError:          If ``None`` is assigned.
		:raises TypeError:           If an assigned value is not iterable.
		:raises ValueError:          If an element of an assigned iterable is None.
		:raises TypeError:           If an element of an assigned iterable is not of type
		                             :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If an element of an assigned iterable is owned by another element.
		:raises DuplicatePointError: If an element of an assigned iterable is given twice.
		"""
		return self._points

	@points.setter
	@deprecated(
		"Property 'Trapezium.points' is deprecated since pyTooling v10.2.0, use 'Trapezium.Points'. "
		"It's removed in pyTooling v11."
	)
	def points(self, points: Iterable[Point2D[Coordinate]]) -> None:
		if points is None:
			raise ValueError("Parameter 'points' is None.")
		elif not isinstance(points, Iterable):
			ex = TypeError("Parameter 'points' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(points)}'.")
			raise ex

		corners =    tuple(points)
		seenPoints = set()
		for point in corners:
			if point is None:
				raise ValueError("An element of parameter 'points' is None.")
			elif not isinstance(point, Point2D):
				ex = TypeError("An element of parameter 'points' is not of type 'Point2D'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(point)}'.")
				raise ex
			elif point._parent is not None and point._parent is not self:
				ex = AlreadyOwnedError("Point is owned by another element already.")
				ex.add_note(f"Got point {point} owned by {point._parent!r}.")
				raise ex from ValueError("An element of parameter 'points' is owned by another element.")
			elif point in seenPoints:
				ex = DuplicatePointError("Point is given twice.")
				ex.add_note(f"Got point {point}.")
				raise ex from ValueError("An element of parameter 'points' is given twice.")

			seenPoints.add(point)

		for corner in self._points:
			corner._parent = None

		for corner in corners:
			corner._SetOwner(self)

		self._points = corners

	@property
	@deprecated(
		"Property 'Trapezium.segments' is deprecated since pyTooling v10.2.0, use 'Trapezium.Segments'. "
		"It's removed in pyTooling v11."
	)
	def segments(self) -> tuple[LineSegment2D[Coordinate], ...]:
		"""
		Property to access the trapezium's edges (:attr:`_segments`).

		.. deprecated:: 10.2.0

		   Use :attr:`Segments`, which is read-only; removed in v11. Reading or assigning this property emits a
		   :exc:`DeprecationWarning`.

		An assigned iterable is stored as a tuple. Its elements are referenced, not copied, and the corners in
		:attr:`Points` aren't updated.

		:returns:           A tuple containing the edges, the last one connecting the last corner back to the first one.
		:raises ValueError: If ``None`` is assigned.
		:raises TypeError:  If an assigned value is not iterable.
		:raises ValueError: If an element of an assigned iterable is None.
		:raises TypeError:  If an element of an assigned iterable is not of type
		                    :class:`~pyTooling.Cartesian2D.LineSegment2D`.
		"""
		return self._segments

	@segments.setter
	@deprecated(
		"Property 'Trapezium.segments' is deprecated since pyTooling v10.2.0, use 'Trapezium.Segments'. "
		"It's removed in pyTooling v11."
	)
	def segments(self, segments: Iterable[LineSegment2D[Coordinate]]) -> None:
		if segments is None:
			raise ValueError("Parameter 'segments' is None.")
		elif not isinstance(segments, Iterable):
			ex = TypeError("Parameter 'segments' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(segments)}'.")
			raise ex

		edges = tuple(segments)
		for segment in edges:
			if segment is None:
				raise ValueError("An element of parameter 'segments' is None.")
			elif not isinstance(segment, LineSegment2D):
				ex = TypeError("An element of parameter 'segments' is not of type 'LineSegment2D'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(segment)}'.")
				raise ex

		self._segments = edges

	@readonly
	def Diagonals(self) -> tuple[LineSegment2D[Coordinate], LineSegment2D[Coordinate]]:
		"""
		Read-only property to return the diagonals, the line segments between opposite corners.

		The diagonals are derived elements (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first
		access and kept, later accesses return the same line segments, which move, mirror and rotate with the trapezium.
		Moved, mirrored or rotated on its own, or added to a group, a diagonal disconnects, and the next access creates a
		new one.

		:returns: A 2-tuple consisting of:

		          * The line segment from a copy of the first corner to a copy of the third corner, without parent.
		          * The line segment from a copy of the second corner to a copy of the fourth corner, without parent.
		"""
		first =   self._GetDerivedElement(self._DIAGONAL)
		second =  self._GetDerivedElement(self._DIAGONAL + 1)
		corners = self._points
		if first is None:
			first = LineSegment2D(corners[0].Copy(), corners[2].Copy(), copyPoints=False)
			self._AddDerivedElement(self._DIAGONAL, first)

		if second is None:
			second = LineSegment2D(corners[1].Copy(), corners[3].Copy(), copyPoints=False)
			self._AddDerivedElement(self._DIAGONAL + 1, second)

		return first, second

	def Diagonal(self, corner: Point2D[Coordinate]) -> LineSegment2D[Coordinate]:
		"""
		Return the diagonal through a corner, the line segment to the opposite corner.

		The first and the third corner share the first diagonal, the second and the fourth corner the second one
		(:attr:`Diagonals`); it is the same derived line segment.

		:param corner:      One of the trapezium's corners (:attr:`Points`).
		:returns:           The diagonal through the corner.
		:raises ValueError: If parameter 'corner' is None.
		:raises TypeError:  If parameter 'corner' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError: If parameter 'corner' is not one of the trapezium's corners.
		"""
		if corner is None:
			raise ValueError("Parameter 'corner' is None.")
		elif not isinstance(corner, Point2D):
			ex = TypeError("Parameter 'corner' is not of type 'Point2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(corner)}'.")
			raise ex

		for index, point in enumerate(self._points):
			if point is corner:
				break
		else:
			ex = ValueError("Parameter 'corner' is not a corner of the trapezium.")
			ex.add_note(f"Got point {corner}.")
			raise ex

		return self.Diagonals[index % 2]

	@readonly
	def DiagonalIntersectionPoint(self) -> DerivedPoint2D[float]:
		"""
		Read-only property to return the intersection point of the diagonals.

		It is the intersection of the lines through the diagonals. The trapezium's initializer doesn't check for parallel
		edges: for a concave trapezium, the point lies on the extension of the diagonal outside the shape.

		The intersection is a derived point (:class:`~pyTooling.Cartesian2D.DerivedPoint2D`): created on the first access
		and kept, later accesses return the same point, which moves, mirrors and rotates with the trapezium. Changed on its
		own, it disconnects, and the next access creates a new one.

		:returns: A point without owner.
		"""
		if (intersection := self._GetDerivedElement(self._DIAGONAL_INTERSECTION_POINT)) is not None:
			return intersection

		corner0, corner1, corner2, corner3 = self._points
		deltaX01 =     corner1._x - corner0._x
		deltaY01 =     corner1._y - corner0._y
		deltaX02 =     corner2._x - corner0._x
		deltaY02 =     corner2._y - corner0._y
		deltaX13 =     corner3._x - corner1._x
		deltaY13 =     corner3._y - corner1._y
		factor =       (deltaX01 * deltaY13 - deltaY01 * deltaX13) / (deltaX02 * deltaY13 - deltaY02 * deltaX13)
		intersection = DerivedPoint2D(corner0._x + factor * deltaX02, corner0._y + factor * deltaY02)
		self._AddDerivedElement(self._DIAGONAL_INTERSECTION_POINT, intersection)

		return intersection

	def Copy(self) -> Self:
		"""
		Create a new trapezium as a copy of this trapezium.

		The copy holds copies of the corners, shared by its edges. A copy of a derived shape, like a
		:class:`Rectangle`, is of the same class, and its corners are checked again. It references the same :attr:`Value`
		and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this trapezium.
		"""
		return self.__class__(
			*self._points,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this trapezium for :func:`copy.deepcopy`.

		The copy holds copies of the corners, shared by its edges, and deep copies of the :attr:`Value` and the
		key-value-pairs. A copy of a derived shape, like a :class:`Rectangle`, is of the same class, and its corners are
		checked again.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this trapezium.
		"""
		return self.__class__(
			*self._points,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class Parallelogram(Trapezium[Coordinate]):
	"""
	A parallelogram is a trapezium, where opposite edges are parallel to each other and have the same length.

	Its diagonals bisect each other: their intersection is the parallelogram's center and its centroid, one derived point
	(:class:`DerivedElementsMixin`) at the centroid's index.
	"""

	_DIAGONAL_INTERSECTION_POINT: ClassVar[int] = 0  #: Index of the diagonals' intersection, the centroid's.

	def __init__(
		self,
		p00:           Point2D[Coordinate],
		p01:           Point2D[Coordinate],
		p11:           Point2D[Coordinate],
		p10:           Point2D[Coordinate],
		*,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a parallelogram with 4 corners.

		:param p00:                  First corner.
		:param p01:                  Second corner.
		:param p11:                  Third corner.
		:param p10:                  Fourth corner.
		:param labels:               Optional, labels of the parallelogram. Default: ``None``, no labels.
		:param ports:                Optional, ports of the parallelogram. Default: ``None``, no ports.
		:param value:                Optional, value of the parallelogram. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the parallelogram is added to. Default: ``None``, no
		                             parent.
		:raises ValueError:          If parameter 'p00' is None.
		:raises TypeError:           If parameter 'p00' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p01' is None.
		:raises TypeError:           If parameter 'p01' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p11' is None.
		:raises TypeError:           If parameter 'p11' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p10' is None.
		:raises TypeError:           If parameter 'p10' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises CrossingEdgesError:  If two edges have a point in common, which isn't their shared corner.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:          If opposite edges have different lengths.
		"""
		super().__init__(p00, p01, p11, p10, labels=labels, ports=ports, value=value, keyValuePairs=keyValuePairs)

		for index in range(2):
			edge =         self._segments[index]
			oppositeEdge = self._segments[index + 2]
			if not isclose(edge.Length, oppositeEdge.Length):
				ex = ValueError("Opposite line segments (edges) have different lengths.")
				ex.add_note(f"Got lengths {edge.Length} and {oppositeEdge.Length}.")
				raise ex

		self.Parent = parent

	@readonly
	def DiagonalIntersectionPoint(self) -> DerivedPoint2D[float]:
		"""
		Read-only property to return the intersection point of the diagonals, the parallelogram's center.

		The diagonals of a parallelogram bisect each other: the intersection is the midpoint of a diagonal. It is the same
		derived point as :attr:`Center` and :attr:`Centroid`.

		The intersection is a derived point (:class:`~pyTooling.Cartesian2D.DerivedPoint2D`): created on the first access
		and kept, later accesses return the same point, which moves, mirrors and rotates with the parallelogram. Changed on
		its own, it disconnects, and the next access creates a new one.

		:returns: A point without owner.
		"""
		if (center := self._GetDerivedElement(self._DIAGONAL_INTERSECTION_POINT)) is not None:
			return center

		corner0 = self._points[0]
		corner2 = self._points[2]
		center =  DerivedPoint2D((corner0._x + corner2._x) / 2, (corner0._y + corner2._y) / 2)
		self._AddDerivedElement(self._DIAGONAL_INTERSECTION_POINT, center)

		return center

	@readonly
	def Center(self) -> DerivedPoint2D[float]:
		"""
		Read-only property to return the parallelogram's center, the intersection point of its diagonals.

		The center is the same derived point as :attr:`~Trapezium.DiagonalIntersectionPoint`: created on the first access of
		either property and kept, it moves, mirrors and rotates with the parallelogram. Changed on its own, it disconnects,
		and the next access creates a new one.

		:returns: A point without owner.
		"""
		return self.DiagonalIntersectionPoint

	@readonly
	def Centroid(self) -> DerivedPoint2D[float]:
		"""
		Read-only property to return the centroid, which is the parallelogram's center.

		In a parallelogram, the centroid of the area, the intersection of the diagonals and the center coincide, so all
		three properties return the same derived point (:attr:`Center`); no point is created twice.

		:returns: A point without owner.
		"""
		return self.DiagonalIntersectionPoint


@export
class Rectangle(Parallelogram[Coordinate]):
	"""
	A rectangle is a parallelogram, where all inner angles are 90 |degree| .

	Its circumcircle is a derived element (:class:`DerivedElementsMixin`), like the trapezium's diagonals: created on the
	first access and kept, it moves, mirrors and rotates with the rectangle.
	"""

	_CIRCUMCIRCLE: ClassVar[int] = 7  #: Index of the circumcircle.

	def __init__(
		self,
		p00:           Point2D[Coordinate],
		p01:           Point2D[Coordinate],
		p11:           Point2D[Coordinate],
		p10:           Point2D[Coordinate],
		*,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a rectangle with 4 corners.

		:param p00:                  First corner.
		:param p01:                  Second corner.
		:param p11:                  Third corner.
		:param p10:                  Fourth corner.
		:param labels:               Optional, labels of the rectangle. Default: ``None``, no labels.
		:param ports:                Optional, ports of the rectangle. Default: ``None``, no ports.
		:param value:                Optional, value of the rectangle. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the rectangle is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'p00' is None.
		:raises TypeError:           If parameter 'p00' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p01' is None.
		:raises TypeError:           If parameter 'p01' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p11' is None.
		:raises TypeError:           If parameter 'p11' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p10' is None.
		:raises TypeError:           If parameter 'p10' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises CrossingEdgesError:  If two edges have a point in common, which isn't their shared corner.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:          If opposite edges have different lengths.
		:raises ValueError:          If an inner angle isn't 90 |degree|.
		"""
		super().__init__(p00, p01, p11, p10, labels=labels, ports=ports, value=value, keyValuePairs=keyValuePairs)

		for index in range(2):
			edge =     self._segments[index]
			nextEdge = self._segments[index + 1]
			angle =    pi - edge.AngleTo(nextEdge)
			if not isclose(angle, pi / 2):
				ex = ValueError("Inner angle of a rectangle is not 90°.")
				ex.add_note(f"Got {degrees(angle):.2f}° at corner {edge._end}.")
				raise ex

		self.Parent = parent

	@readonly
	def Circumcircle(self) -> Circle[float]:
		"""
		Read-only property to return the circumcircle, the circle through all corners.

		Its center is the rectangle's center, its radius is half a diagonal's length.

		The circumcircle is a derived element (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first
		access and kept, later accesses return the same circle, which moves, mirrors and rotates with the rectangle. Moved,
		mirrored or rotated on its own, or added to a group, it disconnects, and the next access creates a new one.

		:returns: A circle without parent.
		"""
		if (circumcircle := self._GetDerivedElement(self._CIRCUMCIRCLE)) is not None:
			return circumcircle

		corner0 =      self._points[0]
		corner2 =      self._points[2]
		deltaX =       corner2._x - corner0._x
		deltaY =       corner2._y - corner0._y
		center =       Point2D((corner0._x + corner2._x) / 2, (corner0._y + corner2._y) / 2)
		circumcircle = Circle(center, sqrt(deltaX * deltaX + deltaY * deltaY) / 2, copyPoints=False)
		self._AddDerivedElement(self._CIRCUMCIRCLE, circumcircle)

		return circumcircle


@export
class Square(Rectangle[Coordinate], EquilateralMixin, RegularPolygonMixin):
	"""
	A square is a rectangle, where all edges have the same length and all inner angles are 90 |degree| .

	It is a regular polygon: its incircle and its circumcircle are those of :class:`RegularPolygonMixin`, around its
	center. The incircle is a derived element (:class:`DerivedElementsMixin`), like the rectangle's circumcircle: created
	on the first access and kept, it moves, mirrors and rotates with the square.
	"""

	_INCIRCLE:   ClassVar[int] = 8         #: Index of the incircle.
	_SHAPE_NAME: ClassVar[str] = "a square"  #: Name of the shape with its article, for messages.

	Circumcircle = RegularPolygonMixin.Circumcircle  #: The circumcircle around the center (:class:`RegularPolygonMixin`).

	def __init__(
		self,
		p00:           Point2D[Coordinate],
		p01:           Point2D[Coordinate],
		p11:           Point2D[Coordinate],
		p10:           Point2D[Coordinate],
		*,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a square with 4 corners.

		:param p00:                  First corner.
		:param p01:                  Second corner.
		:param p11:                  Third corner.
		:param p10:                  Fourth corner.
		:param labels:               Optional, labels of the square. Default: ``None``, no labels.
		:param ports:                Optional, ports of the square. Default: ``None``, no ports.
		:param value:                Optional, value of the square. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the square is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'p00' is None.
		:raises TypeError:           If parameter 'p00' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p01' is None.
		:raises TypeError:           If parameter 'p01' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p11' is None.
		:raises TypeError:           If parameter 'p11' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p10' is None.
		:raises TypeError:           If parameter 'p10' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises CrossingEdgesError:  If two edges have a point in common, which isn't their shared corner.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:          If opposite edges have different lengths.
		:raises ValueError:          If an inner angle isn't 90 |degree|.
		:raises ValueError:          If the edges have different lengths.
		"""
		super().__init__(p00, p01, p11, p10, labels=labels, ports=ports, value=value, keyValuePairs=keyValuePairs)
		EquilateralMixin.__init__(self)

		self.Parent = parent


@export
class Rhombus(Parallelogram[Coordinate], EquilateralMixin):
	"""
	A rhombus is a parallelogram, where all edges have the same length.

	Its diagonals bisect each other perpendicularly. Its incircle is a derived element (:class:`DerivedElementsMixin`),
	like the trapezium's diagonals: created on the first access and kept, it moves, mirrors and rotates with the rhombus.
	"""

	_INCIRCLE:   ClassVar[int] = 7            #: Index of the incircle.
	_SHAPE_NAME: ClassVar[str] = "a rhombus"  #: Name of the shape with its article, for messages.

	def __init__(
		self,
		p00:           Point2D[Coordinate],
		p01:           Point2D[Coordinate],
		p11:           Point2D[Coordinate],
		p10:           Point2D[Coordinate],
		*,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a rhombus with 4 corners.

		:param p00:                  First corner.
		:param p01:                  Second corner.
		:param p11:                  Third corner.
		:param p10:                  Fourth corner.
		:param labels:               Optional, labels of the rhombus. Default: ``None``, no labels.
		:param ports:                Optional, ports of the rhombus. Default: ``None``, no ports.
		:param value:                Optional, value of the rhombus. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the rhombus is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'p00' is None.
		:raises TypeError:           If parameter 'p00' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p01' is None.
		:raises TypeError:           If parameter 'p01' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p11' is None.
		:raises TypeError:           If parameter 'p11' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p10' is None.
		:raises TypeError:           If parameter 'p10' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises CrossingEdgesError:  If two edges have a point in common, which isn't their shared corner.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:          If opposite edges have different lengths.
		:raises ValueError:          If the edges have different lengths.
		"""
		super().__init__(p00, p01, p11, p10, labels=labels, ports=ports, value=value, keyValuePairs=keyValuePairs)
		EquilateralMixin.__init__(self)

		self.Parent = parent

	@readonly
	def Incircle(self) -> Circle[float]:
		"""
		Read-only property to return the incircle, the largest circle inside the rhombus, touching all edges.

		Its center is the rhombus' center, its radius is half the distance between opposite edges: the area divided by
		twice an edge's length.

		The incircle is a derived element (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first
		access and kept, later accesses return the same circle, which moves, mirrors and rotates with the rhombus. Moved,
		mirrored or rotated on its own, or added to a group, it disconnects, and the next access creates a new one.

		:returns: A circle without parent.
		"""
		if (incircle := self._GetDerivedElement(self._INCIRCLE)) is not None:
			return incircle

		corner0 =  self._points[0]
		corner2 =  self._points[2]
		center =   Point2D((corner0._x + corner2._x) / 2, (corner0._y + corner2._y) / 2)
		incircle = Circle(center, self.Area / (2 * self._segments[0].Length), copyPoints=False)
		self._AddDerivedElement(self._INCIRCLE, incircle)

		return incircle


@export
class Kite(Polygon[Coordinate], Generic[Coordinate]):
	"""
	A kite is a four-sided polygon, where two pairs of adjacent edges (sides) have the same length.

	The diagonal through the two corners, where edges of the same length meet, is its axis of symmetry: the perpendicular
	bisector of the other diagonal. A concave kite (a dart) is a kite too. Its diagonals, their intersection and the
	incircle of a convex kite are derived elements (:class:`DerivedElementsMixin`), like the polygon's centroid and edge
	midpoints: created on the first access and kept, they move, mirror and rotate with the kite.
	"""

	_DIAGONAL:                    ClassVar[int] = 5  #: Index of the first diagonal; the second follows.
	_DIAGONAL_INTERSECTION_POINT: ClassVar[int] = 7  #: Index of the diagonals' intersection.
	_INCIRCLE:                    ClassVar[int] = 8  #: Index of the incircle.

	_axisIndex: int  #: Index of the diagonal in :attr:`Diagonals`, which is the axis of symmetry.

	def __init__(
		self,
		p0:            Point2D[Coordinate],
		p1:            Point2D[Coordinate],
		p2:            Point2D[Coordinate],
		p3:            Point2D[Coordinate],
		*,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a kite with 4 corners.

		The kite copies the given corners, as a :class:`Polygon` does by default. The two pairs of equally long edges may
		meet at the first and third corner, or at the second and fourth corner.

		:param p0:                   First corner.
		:param p1:                   Second corner.
		:param p2:                   Third corner.
		:param p3:                   Fourth corner.
		:param labels:               Optional, labels of the kite. Default: ``None``, no labels.
		:param ports:                Optional, ports of the kite. Default: ``None``, no ports.
		:param value:                Optional, value of the kite. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the kite is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'p0' is None.
		:raises TypeError:           If parameter 'p0' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p1' is None.
		:raises TypeError:           If parameter 'p1' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p2' is None.
		:raises TypeError:           If parameter 'p2' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'p3' is None.
		:raises TypeError:           If parameter 'p3' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises CrossingEdgesError:  If two edges have a point in common, which isn't their shared corner.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:          If no two pairs of adjacent edges have the same length.
		"""
		super().__init__((p0, p1, p2, p3), labels=labels, ports=ports, value=value, keyValuePairs=keyValuePairs)

		length0 = self._segments[0].Length
		length1 = self._segments[1].Length
		length2 = self._segments[2].Length
		length3 = self._segments[3].Length
		if isclose(length3, length0) and isclose(length1, length2):
			self._axisIndex = 0
		elif isclose(length0, length1) and isclose(length2, length3):
			self._axisIndex = 1
		else:
			ex = ValueError("No two pairs of adjacent line segments (edges) of a kite have the same length.")
			ex.add_note(f"Got lengths {length0}, {length1}, {length2} and {length3}.")
			raise ex

		self.Parent = parent

	@readonly
	def Diagonals(self) -> tuple[LineSegment2D[Coordinate], LineSegment2D[Coordinate]]:
		"""
		Read-only property to return the diagonals, the line segments between opposite corners.

		The diagonals are perpendicular to each other. One of them is the :attr:`SymmetryAxis`.

		The diagonals are derived elements (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first
		access and kept, later accesses return the same line segments, which move, mirror and rotate with the kite. Moved,
		mirrored or rotated on its own, or added to a group, a diagonal disconnects, and the next access creates a new one.

		:returns: A 2-tuple consisting of:

		          * The line segment from a copy of the first corner to a copy of the third corner, without parent.
		          * The line segment from a copy of the second corner to a copy of the fourth corner, without parent.
		"""
		first =   self._GetDerivedElement(self._DIAGONAL)
		second =  self._GetDerivedElement(self._DIAGONAL + 1)
		corners = self._points
		if first is None:
			first = LineSegment2D(corners[0].Copy(), corners[2].Copy(), copyPoints=False)
			self._AddDerivedElement(self._DIAGONAL, first)

		if second is None:
			second = LineSegment2D(corners[1].Copy(), corners[3].Copy(), copyPoints=False)
			self._AddDerivedElement(self._DIAGONAL + 1, second)

		return first, second

	def Diagonal(self, corner: Point2D[Coordinate]) -> LineSegment2D[Coordinate]:
		"""
		Return the diagonal through a corner, the line segment to the opposite corner.

		The first and the third corner share the first diagonal, the second and the fourth corner the second one
		(:attr:`Diagonals`); it is the same derived line segment.

		:param corner:      One of the kite's corners (:attr:`Points`).
		:returns:           The diagonal through the corner.
		:raises ValueError: If parameter 'corner' is None.
		:raises TypeError:  If parameter 'corner' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError: If parameter 'corner' is not one of the kite's corners.
		"""
		if corner is None:
			raise ValueError("Parameter 'corner' is None.")
		elif not isinstance(corner, Point2D):
			ex = TypeError("Parameter 'corner' is not of type 'Point2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(corner)}'.")
			raise ex

		for index, point in enumerate(self._points):
			if point is corner:
				break
		else:
			ex = ValueError("Parameter 'corner' is not a corner of the kite.")
			ex.add_note(f"Got point {corner}.")
			raise ex

		return self.Diagonals[index % 2]

	@readonly
	def SymmetryAxis(self) -> LineSegment2D[Coordinate]:
		"""
		Read-only property to return the axis of symmetry, the diagonal through the corners between equally long edges.

		It is the same derived line segment as in :attr:`Diagonals`. If all edges have the same length, both diagonals are
		axes of symmetry; the first one is returned.

		:returns: A line segment without parent.
		"""
		return self.Diagonals[self._axisIndex]

	@readonly
	def DiagonalIntersectionPoint(self) -> DerivedPoint2D[float]:
		"""
		Read-only property to return the intersection point of the diagonals.

		The axis of symmetry bisects the other diagonal: the intersection is that diagonal's midpoint. For a concave kite,
		the point lies on the extension of the axis outside the shape.

		The intersection is a derived point (:class:`~pyTooling.Cartesian2D.DerivedPoint2D`): created on the first access
		and kept, later accesses return the same point, which moves, mirrors and rotates with the kite. Changed on its own,
		it disconnects, and the next access creates a new one.

		:returns: A point without owner.
		"""
		if (intersection := self._GetDerivedElement(self._DIAGONAL_INTERSECTION_POINT)) is not None:
			return intersection

		start =        self._points[self._axisIndex + 1]
		end =          self._points[(self._axisIndex + 3) % 4]
		intersection = DerivedPoint2D((start._x + end._x) / 2, (start._y + end._y) / 2)
		self._AddDerivedElement(self._DIAGONAL_INTERSECTION_POINT, intersection)

		return intersection

	@readonly
	def IsConcave(self) -> bool:
		"""
		Read-only property to return, if the kite is concave, a dart.

		A kite is concave, if the intersection of the lines through its diagonals lies outside the axis of symmetry.

		:returns: ``True``, if the inner angle at a corner on the axis of symmetry is larger than 180 |degree|.
		"""
		corners = self._points
		index =   self._axisIndex
		start =   corners[index]
		end =     corners[index + 2]
		first =   corners[index + 1]
		second =  corners[(index + 3) % 4]
		deltaX =  end._x - start._x
		deltaY =  end._y - start._y
		product = ((first._x + second._x) / 2 - start._x) * deltaX + ((first._y + second._y) / 2 - start._y) * deltaY
		return not 0 <= product <= deltaX * deltaX + deltaY * deltaY

	@readonly
	def Incircle(self) -> Circle[float]:
		"""
		Read-only property to return the incircle, the largest circle inside a convex kite, touching all edges.

		Its center is on the axis of symmetry, its radius is twice the area divided by the perimeter.

		The incircle is a derived element (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first
		access and kept, later accesses return the same circle, which moves, mirrors and rotates with the kite. Moved,
		mirrored or rotated on its own, or added to a group, it disconnects, and the next access creates a new one.

		:returns:                      A circle without parent.
		:raises InvalidOperationError: If the kite is concave, a dart. |br|
		                               No circle inside a dart touches all four edges.
		"""
		if (incircle := self._GetDerivedElement(self._INCIRCLE)) is not None:
			return incircle
		elif self.IsConcave:
			ex = InvalidOperationError("Kite is concave, a dart.")
			ex.add_note("No circle inside a dart touches all four edges.")
			raise ex

		start =    self._points[self._axisIndex]
		end =      self._points[self._axisIndex + 2]
		neighbor = self._points[self._axisIndex + 1]
		radius =   2 * self.Area / self.Perimeter
		cross =    abs((neighbor._x - start._x) * (end._y - start._y) - (neighbor._y - start._y) * (end._x - start._x))
		factor =   radius * sqrt((neighbor._x - start._x) ** 2 + (neighbor._y - start._y) ** 2) / cross
		center =   Point2D(start._x + factor * (end._x - start._x), start._y + factor * (end._y - start._y))
		incircle = Circle(center, radius, copyPoints=False)
		self._AddDerivedElement(self._INCIRCLE, incircle)

		return incircle

	def Copy(self) -> Self:
		"""
		Create a new kite as a copy of this kite.

		The copy holds copies of the corners, shared by its edges, and its corners are checked again. It references the
		same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this kite.
		"""
		return self.__class__(
			*self._points,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this kite for :func:`copy.deepcopy`.

		The copy holds copies of the corners, shared by its edges, and deep copies of the :attr:`Value` and the
		key-value-pairs. Its corners are checked again.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this kite.
		"""
		return self.__class__(
			*self._points,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)


@export
class RegularPolygon(Polygon[Coordinate], EquilateralMixin, RegularPolygonMixin):
	"""
	A regular polygon is a polygon, where all edges (sides) have the same length and all inner angles are equal.

	It is created from its corners, or by :meth:`FromCenter` from its center, the number of corners and the
	circumradius. Its center, incircle and circumcircle are derived elements (:class:`DerivedElementsMixin`): created on
	the first access and kept, they move, mirror and rotate with the polygon. The number of edges varies, so the circles
	take the indices after the centroid, and the edges' midpoints follow them.
	"""

	_INCIRCLE:      ClassVar[int] = 1                    #: Index of the incircle.
	_CIRCUMCIRCLE:  ClassVar[int] = 2                    #: Index of the circumcircle.
	_EDGE_MIDPOINT: ClassVar[int] = 3                    #: Index of the first edge's midpoint; the others follow.
	_SHAPE_NAME:    ClassVar[str] = "a regular polygon"  #: Name of the shape with its article, for messages.

	def __init__(
		self,
		points:        Iterable[Point2D[Coordinate]],
		*,
		copyPoints:    bool = True,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a regular polygon from its corners.

		The corners are connected in the given order, the last one back to the first one. Lengths are compared with
		:func:`math.isclose`, angles with :meth:`Angle.IsClose() <pyTooling.Cartesian2D.Angle.IsClose>`.

		The regular polygon owns its corners. Referenced points (``copyPoints=False``) must not be owned by another
		element.

		:param points:                 Corners of the regular polygon.
		:param copyPoints:             Optional, if ``True``, the given points are copied instead of referenced. Default:
		                               ``True``.
		:param labels:                 Optional, labels of the regular polygon. Default: ``None``, no labels.
		:param ports:                  Optional, ports of the regular polygon. Default: ``None``, no ports.
		:param value:                  Optional, value of the regular polygon. Default: ``None``.
		:param keyValuePairs:          Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:                 Optional, the group or canvas the regular polygon is added to. Default: ``None``, no
		                               parent.
		:raises ValueError:            If parameter 'points' is None.
		:raises TypeError:             If parameter 'points' is not iterable.
		:raises ValueError:            If an element of parameter 'points' is None.
		:raises TypeError:             If an element of parameter 'points' is not of type
		                               :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:     If an element of parameter 'points' is owned by another element, while
		                               'copyPoints' is ``False``. |br|
		                               Use ``copyPoints=True`` to copy the point.
		:raises DuplicatePointError:   If an element of parameter 'points' is given twice, while 'copyPoints' is
		                               ``False``. |br|
		                               Use ``copyPoints=True`` to copy the points.
		:raises NotEnoughCornersError: If parameter 'points' has fewer than 3 points.
		:raises CrossingEdgesError:    If two edges have a point in common, which isn't their shared corner.
		:raises ValueError:            If parameter 'copyPoints' is None.
		:raises TypeError:             If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:             If parameter 'labels' is not iterable.
		:raises ValueError:            If an element of parameter 'labels' is None.
		:raises TypeError:             If an element of parameter 'labels' is not of type
		                               :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:     If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError:   If two elements of parameter 'labels' have the same ID.
		:raises TypeError:             If parameter 'ports' is not iterable.
		:raises ValueError:            If an element of parameter 'ports' is None.
		:raises TypeError:             If an element of parameter 'ports' is not of type
		                               :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:     If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:    If two elements of parameter 'ports' have the same ID.
		:raises TypeError:             If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:             If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D`
		                               or :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:            If the edges have different lengths.
		:raises ValueError:            If an inner angle isn't the inner angle of a regular polygon.
		"""
		super().__init__(
			points,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs
		)
		EquilateralMixin.__init__(self)

		innerAngle = self.InnerAngle
		edges =      self._segments
		for edge, nextEdge in zip(edges, (*edges[1:], edges[0])):
			angle = Angle(radians=pi - edge.AngleTo(nextEdge))
			if not angle.IsClose(innerAngle):
				ex = ValueError(
					f"Inner angle of a regular polygon with {len(edges)} corners is not {innerAngle.Degrees} degrees."
				)
				ex.add_note(f"Got {angle.Degrees:.2f} degrees at corner {edge._end}.")
				raise ex

		self.Parent = parent

	@classmethod
	def FromCenter(
		cls,
		center:        Point2D[Coordinate],
		cornerCount:   int,
		circumradius:  Coordinate,
		rotation:      Nullable[Angle] = None,
		*,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> Self:
		"""
		Create a regular polygon from its center, the number of its corners and its circumradius.

		The first corner is at the circumradius from the center, in the direction of the rotation; the others follow
		counterclockwise (y-axis up). Multiples of 90 |degree| are exact (:attr:`~pyTooling.Cartesian2D.Angle.Sine`,
		:attr:`~pyTooling.Cartesian2D.Angle.Cosine`). Only the center's coordinates are used: the regular polygon owns new
		corners.

		:param center:               Center of the regular polygon.
		:param cornerCount:          Number of corners.
		:param circumradius:         Distance of the corners from the center.
		:param rotation:             Optional, angle of the first corner, counterclockwise from the x-axis (y-axis up).
		                             Default: ``None``, the first corner in the direction of the x-axis.
		:param labels:               Optional, labels of the regular polygon. Default: ``None``, no labels.
		:param ports:                Optional, ports of the regular polygon. Default: ``None``, no ports.
		:param value:                Optional, value of the regular polygon. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the regular polygon is added to. Default: ``None``, no
		                             parent.
		:returns:                    A new regular polygon.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'cornerCount' is None.
		:raises TypeError:           If parameter 'cornerCount' is not of type :class:`int`.
		:raises ValueError:          If parameter 'cornerCount' is less than 3.
		:raises ValueError:          If parameter 'circumradius' is None.
		:raises TypeError:           If parameter 'circumradius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'circumradius' isn't positive.
		:raises TypeError:           If parameter 'rotation' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D`
		                             or :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		if center is None:
			raise ValueError("Parameter 'center' is None.")
		elif not isinstance(center, Point2D):
			ex = TypeError("Parameter 'center' is not of type 'Point2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(center)}'.")
			raise ex

		if cornerCount is None:
			raise ValueError("Parameter 'cornerCount' is None.")
		elif not isinstance(cornerCount, int) or isinstance(cornerCount, bool):
			ex = TypeError("Parameter 'cornerCount' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(cornerCount)}'.")
			raise ex
		elif cornerCount < 3:
			ex = ValueError("Parameter 'cornerCount' is less than 3.")
			ex.add_note(f"Got value '{cornerCount}'.")
			raise ex

		if circumradius is None:
			raise ValueError("Parameter 'circumradius' is None.")
		elif not isinstance(circumradius, (int, float)):
			ex = TypeError("Parameter 'circumradius' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(circumradius)}'.")
			raise ex
		elif circumradius <= 0:
			ex = ValueError("Parameter 'circumradius' isn't positive.")
			ex.add_note(f"Got value '{circumradius}'.")
			raise ex

		if rotation is not None and not isinstance(rotation, Angle):
			ex = TypeError("Parameter 'rotation' is not of type 'Angle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rotation)}'.")
			raise ex

		start =   0 if rotation is None else rotation.Degrees
		corners = []
		for index in range(cornerCount):
			sine, cosine = toSineAndCosine(start + 360 * index / cornerCount)
			corners.append(Point2D(center._x + circumradius * cosine, center._y + circumradius * sine))

		return cls(
			corners,
			copyPoints=False,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=parent
		)


@export
class CorneredPolygon(Polygon[Coordinate], Generic[Coordinate]):
	"""
	A cornered polygon is a polygon, whose corners are replaced by corner forms: arcs, Bezier curves or straight cuts.

	Its corners, edges, centroid and edge midpoints are those of the polygon, so it is placed and checked like a polygon.
	Its outline, area, perimeter and bounding box follow the corner forms (:class:`~pyTooling.Cartesian2D.Corner`), each
	limited to half the shorter of its corner's edges; a corner without a form stays sharp.
	"""

	_corners: dict[int, Corner]  #: Corner forms by the index of their corner in :attr:`Points`.

	def __init__(
		self,
		points:        Iterable[Point2D[Coordinate]],
		corners:       Mapping[Nullable[int], Nullable[Corner]],
		*,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a cornered polygon from its corners and a corner form per corner.

		The cornered polygon copies the given corners, as a :class:`Polygon` does by default. It references the corner
		forms, which are values.

		:param points:                 Corners of the polygon.
		:param corners:                Corner forms by the index of their corner in ``points``, ``0`` for the first
		                               corner. Key ``None`` gives the form of every corner not named, value ``None``
		                               keeps a corner sharp, as does a corner without a form.
		:param labels:                 Optional, labels of the cornered polygon. Default: ``None``, no labels.
		:param ports:                  Optional, ports of the cornered polygon. Default: ``None``, no ports.
		:param value:                  Optional, value of the cornered polygon. Default: ``None``.
		:param keyValuePairs:          Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:                 Optional, the group or canvas the cornered polygon is added to. Default: ``None``,
		                               no parent.
		:raises ValueError:            If parameter 'points' is None.
		:raises TypeError:             If parameter 'points' is not iterable.
		:raises ValueError:            If an element of parameter 'points' is None.
		:raises TypeError:             If an element of parameter 'points' is not of type
		                               :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises NotEnoughCornersError: If parameter 'points' has fewer than 3 points.
		:raises CrossingEdgesError:    If two edges have a point in common, which isn't their shared corner.
		:raises ValueError:            If parameter 'corners' is None.
		:raises TypeError:             If parameter 'corners' is not a mapping.
		:raises TypeError:             If a key of parameter 'corners' is not of type :class:`int`.
		:raises ValueError:            If a key of parameter 'corners' is out of range of the corners' indices.
		:raises TypeError:             If a value of parameter 'corners' is not of type
		                               :class:`~pyTooling.Cartesian2D.Corner`.
		:raises TypeError:             If parameter 'labels' is not iterable.
		:raises ValueError:            If an element of parameter 'labels' is None.
		:raises TypeError:             If an element of parameter 'labels' is not of type
		                               :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:     If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError:   If two elements of parameter 'labels' have the same ID.
		:raises TypeError:             If parameter 'ports' is not iterable.
		:raises ValueError:            If an element of parameter 'ports' is None.
		:raises TypeError:             If an element of parameter 'ports' is not of type
		                               :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:     If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:    If two elements of parameter 'ports' have the same ID.
		:raises TypeError:             If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:             If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D`
		                               or :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(points, labels=labels, ports=ports, value=value, keyValuePairs=keyValuePairs)

		if corners is None:
			raise ValueError("Parameter 'corners' is None.")
		elif not isinstance(corners, Mapping):
			ex = TypeError("Parameter 'corners' is not a mapping.")
			ex.add_note(f"Got type '{getFullyQualifiedName(corners)}'.")
			raise ex

		count = len(self._points)
		for index, corner in corners.items():
			if index is not None:
				if not isinstance(index, int):
					ex = TypeError("A key of parameter 'corners' is not of type 'int'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
					raise ex
				elif not 0 <= index < count:
					ex = ValueError(f"A key of parameter 'corners' is out of range 0..{count - 1}.")
					ex.add_note(f"Got value '{index}'.")
					raise ex

			if corner is not None and not isinstance(corner, Corner):
				ex = TypeError("A value of parameter 'corners' is not of type 'Corner'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(corner)}'.")
				raise ex

		default =  corners.get(None, None)
		resolved = {}
		for index in range(0, count):
			corner = corners.get(index, default)
			if corner is not None:
				resolved[index] = corner

		self._corners = resolved

		self.Parent = parent

	@readonly
	def Corners(self) -> dict[int, Corner]:
		"""
		Read-only property to access the corner forms (:attr:`_corners`).

		:returns: Corner forms by the index of their corner in :attr:`Points`.
		"""
		return self._corners

	@readonly
	def Area(self) -> float:
		"""
		Read-only property to return the area enclosed by the cornered polygon's outline.

		The area of an arc is exact, the area of a Bezier curve is computed by Gauss-Legendre quadrature.

		:returns: Area of the cornered polygon.
		"""
		return abs(self.Outline._SignedArea())

	@readonly
	def Perimeter(self) -> float:
		"""
		Read-only property to return the perimeter of the cornered polygon, the length of its outline.

		The length of an arc is exact, the length of a Bezier curve is computed numerically.

		:returns: Perimeter of the cornered polygon.
		"""
		return self.Outline.Length

	@readonly
	def BoundingBox(self) -> BoundingBox2D[float]:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing the cornered polygon's outline.

		It's smaller than the box of the corners, if a corner on the box' edge is cut.

		:returns: A new bounding box.
		"""
		return self.Outline.BoundingBox

	def _RotatedBoundingBox(self, sine: float, cosine: float) -> BoundingBox2D[float]:
		"""
		Compute the smallest axis-aligned bounding box enclosing the outline rotated about its frame's origin.

		:param sine:   Sine of the angle, counterclockwise with the y-axis up.
		:param cosine: Cosine of the angle.
		:returns:      A new bounding box, in the cornered polygon's frame.
		"""
		return self.Outline._RotatedBoundingBox(sine, cosine)

	@readonly
	def Outline(self) -> Path[float]:
		"""
		Read-only property to return a closed path of line segments and the corners' segments, tracing the outline.

		The path runs through the corners in their order and starts at the end of the first corner's segment, or at the
		first corner, if it stays sharp. An edge, whose corners' segments meet, has no line segment.

		:returns: A new closed geometric path without parent, ports and values.
		"""
		return Path(Corner._CutCorners(self._points, self._corners, True), closed=True)

	def Copy(self) -> Self:
		"""
		Create a new cornered polygon as a copy of this cornered polygon.

		The copy holds copies of the corners, shared by its edges, and the same corner forms. It references the same
		:attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns: Copy of this cornered polygon.
		"""
		return self.__class__(
			self._points,
			self._corners,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this cornered polygon for :func:`copy.deepcopy`.

		The copy holds copies of the corners, shared by its edges, the same corner forms, and deep copies of the
		:attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this cornered polygon.
		"""
		return self.__class__(
			self._points,
			self._corners,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)

	def __repr__(self) -> str:
		"""
		Returns the cornered polygon's string representation.

		:returns: The string representation of the cornered polygon, its corners and its corner forms.
		"""
		return f"{self.__class__.__name__}({', '.join(str(point) for point in self._points)}, {self._corners!r})"


@export
@abstractclass
class EllipticalGeometry2D(Geometry2D[Coordinate], Generic[Coordinate]):
	"""
	Abstract base-class for closed round shapes around a center point, like a circle or an ellipse.

	The shape owns its center. Moving or mirroring the shape moves or mirrors its center.

	A derived class implements :attr:`BoundingBox`, :attr:`Area` and :attr:`Perimeter`. Its initializer checks its own
	parameters, then takes ownership of the center and assigns ``parent`` to :attr:`Parent` as its last statements.
	"""
	_center: Point2D[Coordinate]  #: Center point of the shape.

	def __init__(
		self,
		center:        Point2D[Coordinate],
		*,
		copyPoints:    bool = True,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a round shape by its center and checks the group or canvas it will be registered in.

		A referenced center (``copyPoints=False``) must not be owned by another element.

		:param center:               Center point of the shape.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param labels:               Optional, labels of the shape. Default: ``None``, no labels.
		:param ports:                Optional, ports of the shape. Default: ``None``, no ports.
		:param value:                Optional, value of the shape. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the derived class registers the shape in. Default:
		                             ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(labels=labels, ports=ports, value=value, keyValuePairs=keyValuePairs, parent=parent)

		if center is None:
			raise ValueError("Parameter 'center' is None.")
		elif not isinstance(center, Point2D):
			ex = TypeError("Parameter 'center' is not of type 'Point2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(center)}'.")
			raise ex

		if copyPoints is None:
			raise ValueError("Parameter 'copyPoints' is None.")
		elif not isinstance(copyPoints, bool):
			ex = TypeError("Parameter 'copyPoints' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(copyPoints)}'.")
			raise ex

		if not copyPoints and center._parent is not None:
			ex = AlreadyOwnedError("Point is owned by another element already.")
			ex.add_note(f"Got point {center} owned by {center._parent!r}.")
			ex.add_note("Use 'copyPoints=True' to copy the point.")
			raise ex from ValueError("Parameter 'center' is owned by another element.")

		self._center = center.Copy() if copyPoints else center

	@readonly
	def Center(self) -> Point2D[Coordinate]:
		"""
		Read-only property to access the shape's center point (:attr:`_center`).

		:returns: Center point of the shape.
		"""
		return self._center

	@readonly
	def ReferencePoint(self) -> Point2D[Coordinate]:
		"""
		Read-only property to access the shape's center, the positions of its ports are relative to.

		:returns: The shape's center point.
		"""
		return self._center

	def _Move(self, offset: BaseVector2D[Coordinate]) -> None:
		"""
		Move the shape by moving its center (inplace).

		:param offset: The 2D-vector or 2D-offset to move by.
		"""
		self._center += offset

	def _MirrorX(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the shape at a vertical axis by mirroring its center (inplace).

		:param twiceAxis: Twice the x-coordinate of the axis.
		"""
		self._center._x = twiceAxis - self._center._x

		self._MirrorLabelsX()
		self._MirrorPortsX()

	def _MirrorY(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the shape at a horizontal axis by mirroring its center (inplace).

		:param twiceAxis: Twice the y-coordinate of the axis.
		"""
		self._center._y = twiceAxis - self._center._y

		self._MirrorLabelsY()
		self._MirrorPortsY()

	def _MirrorAt(self, normal: Vector2D[float], distance: float) -> None:
		"""
		Mirror the shape at a line by mirroring its center (inplace).

		:param normal:   The normal of the line, of length 1.
		:param distance: The signed distance of the line from the frame's origin.
		"""
		self._center._MirrorAt(normal, distance)

		self._MirrorLabelsAt(normal)
		self._MirrorPortsAt(normal)

	def _Rotate(self, angle: float) -> None:
		"""
		Rotate the shape about its frame's origin by rotating its center and its ports (inplace).

		:param angle: The angle in degrees, counterclockwise with the y-axis up.
		"""
		self._center._RotateBy(*toSineAndCosine(angle))
		self._RotateLabels(angle)
		self._RotatePorts(angle)


@export
class Circle(EllipticalGeometry2D[Coordinate], Generic[Coordinate]):
	"""
	A circle is a round shape, where every point of its outline has the same distance (radius) to its center.
	"""
	_radius: Coordinate  #: Radius of the circle.

	def __init__(
		self,
		center:        Point2D[Coordinate],
		radius:        Coordinate,
		*,
		copyPoints:    bool = True,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a circle by its center and radius.

		The circle owns its center. A referenced center (``copyPoints=False``) must not be owned by another element.

		:param center:               Center point of the circle.
		:param radius:               Radius of the circle.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param labels:               Optional, labels of the circle. Default: ``None``, no labels.
		:param ports:                Optional, ports of the circle. Default: ``None``, no ports.
		:param value:                Optional, value of the circle. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the circle is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'radius' is None.
		:raises TypeError:           If parameter 'radius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'radius' isn't positive.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			center,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=parent
		)

		if radius is None:
			raise ValueError("Parameter 'radius' is None.")
		elif not isinstance(radius, (int, float)):
			ex = TypeError("Parameter 'radius' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(radius)}'.")
			raise ex
		elif radius <= 0:
			ex = ValueError("Parameter 'radius' isn't positive.")
			ex.add_note(f"Got value '{radius}'.")
			raise ex

		self._radius = radius
		self._center._SetOwner(self)

		self.Parent = parent

	@classmethod
	def FromPoints(
		cls,
		points:        Iterable[Point2D[Coordinate]],
		*,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> Self:
		"""
		Create the circle through three or more points.

		The first three points define the circle; every further point must be on it, its distance to the center compared
		with the radius by :func:`math.isclose`. Only the points' coordinates are used: the circle owns a new center point,
		as for an :class:`~pyTooling.Cartesian2D.ArcSegment2D` given by an arc point.

		:param points:               Points of the circle.
		:param labels:               Optional, labels of the circle. Default: ``None``, no labels.
		:param ports:                Optional, ports of the circle. Default: ``None``, no ports.
		:param value:                Optional, value of the circle. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the circle is added to. Default: ``None``, no parent.
		:returns:                    A new circle through the points.
		:raises ValueError:          If parameter 'points' is None.
		:raises TypeError:           If parameter 'points' is not iterable.
		:raises ValueError:          If an element of parameter 'points' is None.
		:raises TypeError:           If an element of parameter 'points' is not of type
		                             :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'points' has fewer than 3 points.
		:raises ValueError:          If two of the first three points of parameter 'points' are at the same position.
		:raises ValueError:          If the first three points of parameter 'points' are on one line.
		:raises ValueError:          If further points of parameter 'points' aren't on the circle through the first three
		                             points.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		if points is None:
			raise ValueError("Parameter 'points' is None.")
		elif isinstance(points, Element2D):
			ex = TypeError("Parameter 'points' is a single element, not an iterable of elements.")
			ex.add_note(f"Got type '{getFullyQualifiedName(points)}'.")
			raise ex
		elif not isinstance(points, Iterable):
			ex = TypeError("Parameter 'points' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(points)}'.")
			raise ex

		pointList = []
		for point in points:
			if point is None:
				raise ValueError("An element of parameter 'points' is None.")
			elif not isinstance(point, Point2D):
				ex = TypeError("An element of parameter 'points' is not of type 'Point2D'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(point)}'.")
				raise ex

			pointList.append(point)

		if len(pointList) < 3:
			ex = ValueError("Parameter 'points' has fewer than 3 points.")
			ex.add_note(f"Got {len(pointList)} points.")
			raise ex

		for index, otherIndex in (
			(0, 1),
			(0, 2),
			(1, 2)
		):
			point = pointList[index]
			other = pointList[otherIndex]
			if point._x == other._x and point._y == other._y:
				ex = ValueError("Two of the first three points of parameter 'points' are at the same position.")
				ex.add_note(f"Got point {point} at index {index} and {otherIndex}.")
				raise ex

		first =  pointList[0]
		second = pointList[1]
		third =  pointList[2]
		if (second._x - first._x) * (third._y - first._y) - (second._y - first._y) * (third._x - first._x) == 0:
			ex = ValueError("The first three points of parameter 'points' are on one line.")
			ex.add_note(f"Got points {first}, {second} and {third}.")
			raise ex

		center = circumcenter(first, second, third)
		radius = sqrt((first._x - center._x) ** 2 + (first._y - center._y) ** 2)
		notes =  []
		for index, point in enumerate(pointList[3:], start=3):
			distance = sqrt((point._x - center._x) ** 2 + (point._y - center._y) ** 2)
			if not isclose(distance, radius):
				notes.append(
					f"Got point {point} at index {index} with distance {distance} to the center, while the radius is {radius}."
				)

		if len(notes) > 0:
			ex = ValueError("Parameter 'points' has points, which aren't on the circle through the first three points.")
			for note in notes:
				ex.add_note(note)
			raise ex

		return cls(
			center,
			radius,
			copyPoints=False,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=parent
		)

	@classmethod
	def FromChord(
		cls,
		start:         Point2D[Coordinate],
		end:           Point2D[Coordinate],
		height:        Coordinate,
		chordPosition: float = 0.5,
		*,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> Self:
		"""
		Create the circle through the end points of a chord and a point at a height over the chord.

		The height is measured perpendicular to the chord, the line segment from the start point to the end point, at the
		root point at the fraction ``chordPosition`` of the chord from the start point. A positive height is on the left
		of the chord, seen from the start point, a negative height on the right, as for an
		:class:`~pyTooling.Cartesian2D.ArcSegment2D`. At the chord's midpoint, the height is the sagitta of the circle's
		arc on that side. Only the points' coordinates are used: the circle owns a new center point.

		:param start:                Start point of the chord.
		:param end:                  End point of the chord.
		:param height:               Signed distance of a point of the circle from the chord at the root point.
		:param chordPosition:        Optional, the root point's position on the chord, as a fraction from 0 (start point) to
		                             1 (end point). Default: ``0.5``, the chord's midpoint.
		:param labels:               Optional, labels of the circle. Default: ``None``, no labels.
		:param ports:                Optional, ports of the circle. Default: ``None``, no ports.
		:param value:                Optional, value of the circle. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the circle is added to. Default: ``None``, no parent.
		:returns:                    A new circle through both end points of the chord.
		:raises ValueError:          If parameter 'start' is None.
		:raises TypeError:           If parameter 'start' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'end' is None.
		:raises TypeError:           If parameter 'end' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'end' is at the position of parameter 'start'.
		:raises ValueError:          If parameter 'height' is None.
		:raises TypeError:           If parameter 'height' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'height' is 0.
		:raises ValueError:          If parameter 'chordPosition' is None.
		:raises TypeError:           If parameter 'chordPosition' is not of type :class:`float`.
		:raises ValueError:          If parameter 'chordPosition' is out of range 0..1.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		for name, point in (
			("start", start),
			("end",   end)
		):
			if point is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(point, Point2D):
				ex = TypeError(f"Parameter '{name}' is not of type 'Point2D'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(point)}'.")
				raise ex

		if end._x == start._x and end._y == start._y:
			ex = ValueError("Parameter 'end' is at the position of parameter 'start'.")
			ex.add_note(f"Got point {end}.")
			raise ex

		if height is None:
			raise ValueError("Parameter 'height' is None.")
		elif not isinstance(height, (int, float)):
			ex = TypeError("Parameter 'height' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(height)}'.")
			raise ex
		elif height == 0:
			raise ValueError("Parameter 'height' is 0.")

		if chordPosition is None:
			raise ValueError("Parameter 'chordPosition' is None.")
		elif not isinstance(chordPosition, (int, float)):
			ex = TypeError("Parameter 'chordPosition' is not of type 'float'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(chordPosition)}'.")
			raise ex
		elif not 0 <= chordPosition <= 1:
			ex = ValueError("Parameter 'chordPosition' is out of range 0..1.")
			ex.add_note(f"Got value '{chordPosition}'.")
			raise ex

		relativeHeight = height / sqrt((end._x - start._x) ** 2 + (end._y - start._y) ** 2)
		arcPoint =       chordPoint(start, end, chordPosition, relativeHeight)
		center =         circumcenter(start, arcPoint, end)
		return cls(
			center,
			sqrt((start._x - center._x) ** 2 + (start._y - center._y) ** 2),
			copyPoints=False,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=parent
		)

	def Copy(self) -> Self:
		"""
		Create a new circle as a copy of this circle.

		The copy holds a copy of the center point. It references the same :attr:`Value` and holds a shallow copy of the
		key-value-pairs.

		:returns: Copy of this circle.
		"""
		return self.__class__(
			self._center,
			self._radius,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __copy__(self) -> Self:
		"""
		Returns a copy of this circle for :func:`copy.copy`.

		:returns: Copy of this circle.
		"""
		return self.Copy()

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this circle for :func:`copy.deepcopy`.

		The copy holds a copy of the center point, and deep copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this circle.
		"""
		return self.__class__(
			self._center,
			self._radius,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)

	@readonly
	def Radius(self) -> Coordinate:
		"""
		Read-only property to access the circle's radius (:attr:`_radius`).

		:returns: Radius of the circle.
		"""
		return self._radius

	@readonly
	def Diameter(self) -> Coordinate:
		"""
		Read-only property to return the circle's diameter, twice its :attr:`Radius`.

		:returns: Diameter of the circle.
		"""
		return 2 * self._radius

	@readonly
	def Perimeter(self) -> float:
		"""
		Read-only property to return the circle's perimeter (circumference), the length of its outline.

		:returns: Perimeter of the circle.
		"""
		return 2 * pi * self._radius

	@readonly
	def Area(self) -> float:
		"""
		Read-only property to return the circle's area.

		:returns: Area of the circle.
		"""
		return pi * self._radius ** 2

	@readonly
	def BoundingBox(self) -> BoundingBox2D[Coordinate]:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing the circle.

		The box reaches :attr:`Radius` from the :attr:`Center` in each direction.

		:returns: A new bounding box.
		"""
		center = self._center
		radius = self._radius
		return BoundingBox2D(center._x - radius, center._y - radius, center._x + radius, center._y + radius)

	def _RotatedBoundingBox(self, sine: float, cosine: float) -> BoundingBox2D[float]:
		"""
		Compute the smallest axis-aligned bounding box enclosing the circle rotated about its frame's origin.

		The box reaches :attr:`Radius` from the rotated :attr:`Center` in each direction.

		:param sine:   Sine of the angle, counterclockwise with the y-axis up.
		:param cosine: Cosine of the angle.
		:returns:      A new bounding box, in the circle's frame.
		"""
		center = self._center._Rotated(sine, cosine)
		radius = self._radius
		return BoundingBox2D(center._x - radius, center._y - radius, center._x + radius, center._y + radius)

	@readonly
	def Outline(self) -> Path[Coordinate]:
		"""
		Read-only property to return a closed path of two semicircular arcs, tracing the circle's outline.

		The path starts at the point :attr:`Radius` right of the :attr:`Center` (the positive x-direction) and runs
		counterclockwise (y-axis up), the first arc through the topmost point, the second one through the bottommost
		point.

		:returns: A new closed geometric path without parent, ports and values.
		"""
		center = self._center
		radius = self._radius
		right =  Point2D(center._x + radius, center._y)
		left =   Point2D(center._x - radius, center._y)
		return Path(
			(
				ArcSegment2D(right, left, center=center, direction=SweepDirection.Counterclockwise),
				ArcSegment2D(left, right, center=center, direction=SweepDirection.Counterclockwise)
			),
			closed=True
		)

	def __repr__(self) -> str:
		"""
		Returns the circle's string representation.

		:returns: The string representation of the circle.
		"""
		return f"Circle({self._center}, {self._radius})"

	def __str__(self) -> str:
		"""
		Returns the circle's string equivalent.

		:returns: The string equivalent of the circle.
		"""
		return f"({self._center}, r={self._radius})"


@export
class Ellipse(EllipticalGeometry2D[Coordinate], DerivedElementsMixin, Generic[Coordinate]):
	"""
	An ellipse is a round shape, whose outline is stretched along two perpendicular axes by two radii.

	The first axis points in the ellipse's :attr:`AxisDirection`, the second axis is turned by +90 degrees
	(counterclockwise). An ellipse with the default direction ``(1, 0)`` is axis-aligned. An ellipse with equal radii is a
	circle.

	Its foci are derived points (:class:`DerivedElementsMixin`): created on the first access and kept, they move, mirror
	and rotate with the ellipse.
	"""
	_FOCUS: ClassVar[int] = 0  #: Index of the first focus; the second follows.

	_axisDirection: Vector2D[Coordinate]  #: Unit direction of the first axis, first non-zero component positive.
	_firstRadius:   Coordinate            #: Radius of the ellipse along its first axis.
	_secondRadius:  Coordinate            #: Radius of the ellipse along its second axis.

	def __init__(
		self,
		center:        Point2D[Coordinate],
		firstRadius:   Coordinate,
		secondRadius:  Coordinate,
		*,
		direction:     Nullable[BaseVector2D[Coordinate]] = None,
		copyPoints:    bool = True,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes an ellipse by its center, its two radii and the direction of its first axis.

		A direction of another length than 1, compared by :func:`math.isclose`, is normalized. If its first non-zero
		component is negative, the direction is reversed: ``d`` and ``-d`` describe the same ellipse. The ellipse owns its
		center. A referenced center (``copyPoints=False``) must not be owned by another element.

		:param center:               Center point of the ellipse.
		:param firstRadius:          Radius of the ellipse along its first axis.
		:param secondRadius:         Radius of the ellipse along its second axis.
		:param direction:            Optional, direction of the first axis. Default: ``None``, the direction ``(1, 0)``.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param labels:               Optional, labels of the ellipse. Default: ``None``, no labels.
		:param ports:                Optional, ports of the ellipse. Default: ``None``, no ports.
		:param value:                Optional, value of the ellipse. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the ellipse is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'firstRadius' is None.
		:raises TypeError:           If parameter 'firstRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'firstRadius' isn't positive.
		:raises ValueError:          If parameter 'secondRadius' is None.
		:raises TypeError:           If parameter 'secondRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'secondRadius' isn't positive.
		:raises TypeError:           If parameter 'direction' is not of type :class:`~pyTooling.Cartesian2D.BaseVector2D`.
		:raises ValueError:          If parameter 'direction' is a zero vector. |br|
		                             An ellipse needs a direction of its first axis.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			center,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=parent
		)
		DerivedElementsMixin.__init__(self)

		for name, radius in (
			("firstRadius",  firstRadius),
			("secondRadius", secondRadius)
		):
			if radius is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(radius, (int, float)):
				ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(radius)}'.")
				raise ex
			elif radius <= 0:
				ex = ValueError(f"Parameter '{name}' isn't positive.")
				ex.add_note(f"Got value '{radius}'.")
				raise ex

		if direction is None:
			directionX = 1
			directionY = 0
		elif not isinstance(direction, BaseVector2D):
			ex = TypeError("Parameter 'direction' is not of type 'BaseVector2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(direction)}'.")
			raise ex
		elif direction._xOffset == 0 and direction._yOffset == 0:
			ex = ValueError("Parameter 'direction' is a zero vector.")
			ex.add_note(f"Got vector {direction}.")
			ex.add_note("An ellipse needs a direction of its first axis.")
			raise ex
		else:
			directionX = direction._xOffset
			directionY = direction._yOffset

		if not isclose(squaredLength := directionX ** 2 + directionY ** 2, 1):
			length =     sqrt(squaredLength)
			directionX = directionX / length
			directionY = directionY / length

		if directionX < 0 or (directionX == 0 and directionY < 0):
			directionX = -directionX
			directionY = -directionY

		self._axisDirection = Vector2D(directionX + 0, directionY + 0)
		self._firstRadius =   firstRadius
		self._secondRadius =  secondRadius
		self._center._SetOwner(self)

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new ellipse as a copy of this ellipse.

		The copy holds a copy of the center point and of the direction. It references the same :attr:`Value` and holds a
		shallow copy of the key-value-pairs.

		:returns: Copy of this ellipse.
		"""
		return self.__class__(
			self._center,
			self._firstRadius,
			self._secondRadius,
			direction=self._axisDirection,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __copy__(self) -> Self:
		"""
		Returns a copy of this ellipse for :func:`copy.copy`.

		:returns: Copy of this ellipse.
		"""
		return self.Copy()

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this ellipse for :func:`copy.deepcopy`.

		The copy holds a copy of the center point and of the direction, and deep copies of the :attr:`Value` and the
		key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this ellipse.
		"""
		return self.__class__(
			self._center,
			self._firstRadius,
			self._secondRadius,
			direction=self._axisDirection,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)

	@readonly
	def AxisDirection(self) -> Vector2D[Coordinate]:
		"""
		Read-only property to access the direction of the ellipse's first axis (:attr:`_axisDirection`).

		:returns: Direction of the first axis, of length 1, its first non-zero component is positive.
		"""
		return self._axisDirection

	@readonly
	@deprecated(
		"Property 'Ellipse.Direction' is deprecated since pyTooling v10.4.0, use 'Ellipse.AxisDirection'. "
		"It's removed in pyTooling v11."
	)
	def Direction(self) -> Vector2D[Coordinate]:
		"""
		Read-only property to access the direction of the ellipse's first axis (:attr:`_axisDirection`).

		.. deprecated:: 10.4.0

		   Use :attr:`AxisDirection`; removed in v11. Reading this property emits a :exc:`DeprecationWarning`.

		:returns: Direction of the first axis, of length 1, its first non-zero component is positive.
		"""
		return self._axisDirection

	@readonly
	def FirstRadius(self) -> Coordinate:
		"""
		Read-only property to access the ellipse's radius along its first axis (:attr:`_firstRadius`).

		:returns: Radius of the ellipse along its first axis.
		"""
		return self._firstRadius

	@readonly
	def SecondRadius(self) -> Coordinate:
		"""
		Read-only property to access the ellipse's radius along its second axis (:attr:`_secondRadius`).

		:returns: Radius of the ellipse along its second axis.
		"""
		return self._secondRadius

	@readonly
	def FirstAxis(self) -> Vector2D[Coordinate]:
		"""
		Read-only property to return the ellipse's first semi-axis, the :attr:`AxisDirection` scaled by :attr:`FirstRadius`.

		:returns: A new 2D-vector from the center to the end of the first axis.
		"""
		direction = self._axisDirection
		return Vector2D(direction._xOffset * self._firstRadius, direction._yOffset * self._firstRadius)

	@readonly
	def SecondAxis(self) -> Vector2D[Coordinate]:
		"""
		Read-only property to return the ellipse's second semi-axis.

		It is the :attr:`AxisDirection` turned by +90 degrees (counterclockwise) and scaled by :attr:`SecondRadius`.

		:returns: A new 2D-vector from the center to the end of the second axis.
		"""
		direction = self._axisDirection
		return Vector2D(-direction._yOffset * self._secondRadius, direction._xOffset * self._secondRadius)

	@readonly
	def Foci(self) -> tuple[DerivedPoint2D[float], DerivedPoint2D[float]]:
		"""
		Read-only property to return the foci, the two points whose distances to any point of the outline add up to twice
		the larger radius.

		The foci lie on the longer axis, ``sqrt(a ** 2 - b ** 2)`` from the :attr:`Center`, with the larger radius ``a`` and
		the smaller radius ``b``. For equal radii, both foci are at the center.

		The foci are derived points (:class:`~pyTooling.Cartesian2D.DerivedPoint2D`): created on the first access and kept,
		later accesses return the same points, which move, mirror and rotate with the ellipse. Changed on its own, a focus
		disconnects, and the next access creates a new one.

		:returns: A 2-tuple consisting of:

		          * The focus in the direction of the longer axis, a point without owner.
		          * The focus opposite to the first one, a point without owner.
		"""
		first =  self._GetDerivedElement(self._FOCUS)
		second = self._GetDerivedElement(self._FOCUS + 1)
		if first is not None and second is not None:
			return first, second

		center =       self._center
		direction =    self._axisDirection
		firstRadius =  self._firstRadius
		secondRadius = self._secondRadius
		if firstRadius >= secondRadius:
			distance = sqrt(firstRadius * firstRadius - secondRadius * secondRadius)
			offsetX =  distance * direction._xOffset
			offsetY =  distance * direction._yOffset
		else:
			distance = sqrt(secondRadius * secondRadius - firstRadius * firstRadius)
			offsetX =  -distance * direction._yOffset
			offsetY =  distance * direction._xOffset

		if first is None:
			first = DerivedPoint2D(center._x + offsetX, center._y + offsetY)
			self._AddDerivedElement(self._FOCUS, first)

		if second is None:
			second = DerivedPoint2D(center._x - offsetX, center._y - offsetY)
			self._AddDerivedElement(self._FOCUS + 1, second)

		return first, second

	def Focus(self, index: int) -> DerivedPoint2D[float]:
		"""
		Return one of the foci (:attr:`Foci`): the first lies in the direction of the longer axis, the second opposite.

		It is the same derived point :attr:`Foci` returns.

		:param index:       ``0`` for the first focus, ``1`` for the second.
		:returns:           The focus.
		:raises ValueError: If parameter 'index' is None.
		:raises TypeError:  If parameter 'index' is not of type :class:`int`.
		:raises ValueError: If parameter 'index' is not ``0`` or ``1``.
		"""
		if index is None:
			raise ValueError("Parameter 'index' is None.")
		elif not isinstance(index, int) or isinstance(index, bool):
			ex = TypeError("Parameter 'index' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
			raise ex
		elif index not in (0, 1):
			ex = ValueError("Parameter 'index' is out of range 0..1.")
			ex.add_note(f"Got value '{index}'.")
			raise ex

		return self.Foci[index]

	@readonly
	def Perimeter(self) -> float:
		"""
		Read-only property to return the ellipse's approximate perimeter (circumference), the length of its outline.

		It is Ramanujan's second approximation, which is exact for equal radii. Otherwise, it is slightly too small: the
		relative error stays below 0.04 %.

		:returns: Perimeter of the ellipse.
		"""
		firstRadius =  self._firstRadius
		secondRadius = self._secondRadius
		squaredRatio = ((firstRadius - secondRadius) / (firstRadius + secondRadius)) ** 2
		return pi * (firstRadius + secondRadius) * (1 + 3 * squaredRatio / (10 + sqrt(4 - 3 * squaredRatio)))

	@readonly
	def Area(self) -> float:
		"""
		Read-only property to return the ellipse's area.

		:returns: Area of the ellipse.
		"""
		return pi * self._firstRadius * self._secondRadius

	@readonly
	def BoundingBox(self) -> BoundingBox2D[float]:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing the ellipse.

		With the semi-axes :attr:`FirstAxis` ``u`` and :attr:`SecondAxis` ``v``, the box reaches
		``sqrt(ux ** 2 + vx ** 2)`` from the :attr:`Center` in x-direction and ``sqrt(uy ** 2 + vy ** 2)`` in y-direction.

		:returns: A new bounding box.
		"""
		return self._BoundingBoxOf(self._center, self._axisDirection)

	def _RotatedBoundingBox(self, sine: float, cosine: float) -> BoundingBox2D[float]:
		"""
		Compute the smallest axis-aligned bounding box enclosing the ellipse rotated about its frame's origin.

		The rotated ellipse has the rotated :attr:`Center` and :attr:`AxisDirection`, and the same radii.

		:param sine:   Sine of the angle, counterclockwise with the y-axis up.
		:param cosine: Cosine of the angle.
		:returns:      A new bounding box, in the ellipse's frame.
		"""
		return self._BoundingBoxOf(self._center._Rotated(sine, cosine), self._axisDirection._Rotated(sine, cosine))

	def _BoundingBoxOf(self, center: Point2D[Coordinate], direction: Vector2D[float]) -> BoundingBox2D[float]:
		"""
		Compute the smallest axis-aligned bounding box enclosing an ellipse of this ellipse's radii.

		:param center:    Center of the ellipse.
		:param direction: Unit direction of the ellipse's first axis.
		:returns:         A new bounding box.
		"""
		directionX =   direction._xOffset
		directionY =   direction._yOffset
		firstRadius =  self._firstRadius
		secondRadius = self._secondRadius
		halfWidth =    sqrt((directionX * firstRadius) ** 2 + (directionY * secondRadius) ** 2)
		halfHeight =   sqrt((directionY * firstRadius) ** 2 + (directionX * secondRadius) ** 2)
		return BoundingBox2D(center._x - halfWidth, center._y - halfHeight, center._x + halfWidth, center._y + halfHeight)

	@readonly
	def Outline(self) -> Path[Coordinate]:
		"""
		Read-only property to return a closed path of four cubic Bezier curves, approximating the ellipse's outline.

		The path starts at the end of the :attr:`FirstAxis` and runs counterclockwise (y-axis up) through the ends of the
		:attr:`SecondAxis` and of both reversed semi-axes. Each curve approximates a quarter of the ellipse, with its
		control points at ``kappa = 4 * (sqrt(2) - 1) / 3`` (about 0.5523) of the semi-axes from the curve's end points.
		The curves pass the ends of the axes and deviate from the ellipse by at most 0.03 % of the larger radius; the
		path's length differs from the :attr:`Perimeter`, which is an approximation too.

		:returns: A new closed geometric path without parent, ports and values.
		"""
		kappa =      4 * (sqrt(2) - 1) / 3
		center =     self._center
		firstAxis =  self.FirstAxis
		secondAxis = self.SecondAxis
		axes =       (
			(firstAxis._xOffset,   firstAxis._yOffset),
			(secondAxis._xOffset,  secondAxis._yOffset),
			(-firstAxis._xOffset,  -firstAxis._yOffset),
			(-secondAxis._xOffset, -secondAxis._yOffset)
		)
		ends =       tuple(Point2D(center._x + x, center._y + y) for x, y in axes)
		return Path(
			(
				CubicBezierSegment2D(
					start,
					Point2D(start._x + kappa * nextX, start._y + kappa * nextY),
					Point2D(end._x + kappa * x, end._y + kappa * y),
					end
				)
				for (x, y), (nextX, nextY), start, end in zip(axes, (*axes[1:], axes[0]), ends, (*ends[1:], ends[0]))
			),
			closed=True
		)

	def _Move(self, offset: BaseVector2D[Coordinate]) -> None:
		"""
		Move the ellipse by moving its center and its derived elements (inplace).

		:param offset: The 2D-vector or 2D-offset to move by.
		"""
		super()._Move(offset)
		self._MoveDerivedElements(offset)

	def _MirrorX(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the ellipse at a vertical axis by mirroring its center, its direction and its derived elements (inplace).

		A direction with a non-zero x-component negates its y-component, a direction ``(0, 1)`` stays.

		:param twiceAxis: Twice the x-coordinate of the axis.
		"""
		super()._MirrorX(twiceAxis)
		direction = self._axisDirection
		if direction._xOffset != 0:
			self._axisDirection = Vector2D(direction._xOffset, -direction._yOffset + 0)

		self._MirrorDerivedElementsX(twiceAxis)

	def _MirrorY(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the ellipse at a horizontal axis by mirroring its center, its direction and its derived elements (inplace).

		A direction with a non-zero x-component negates its y-component, a direction ``(0, 1)`` stays.

		:param twiceAxis: Twice the y-coordinate of the axis.
		"""
		super()._MirrorY(twiceAxis)
		direction = self._axisDirection
		if direction._xOffset != 0:
			self._axisDirection = Vector2D(direction._xOffset, -direction._yOffset + 0)

		self._MirrorDerivedElementsY(twiceAxis)

	def _MirrorAt(self, normal: Vector2D[float], distance: float) -> None:
		"""
		Mirror the ellipse at a line by mirroring its center and its derived elements as points and its direction as a
		vector (inplace).

		The direction ``d`` becomes ``d - 2 * (nx * dx + ny * dy) * n``, reversed if its first non-zero component is
		negative.

		:param normal:   The normal of the line, of length 1.
		:param distance: The signed distance of the line from the frame's origin.
		"""
		super()._MirrorAt(normal, distance)
		direction =  self._axisDirection
		factor =     2 * normal.ScalarProduct(direction)
		directionX = direction._xOffset - factor * normal._xOffset
		directionY = direction._yOffset - factor * normal._yOffset
		if directionX < 0 or (directionX == 0 and directionY < 0):
			directionX = -directionX
			directionY = -directionY

		self._axisDirection = Vector2D(directionX + 0, directionY + 0)
		self._MirrorDerivedElementsAt(normal, distance)

	def _Rotate(self, angle: float) -> None:
		"""
		Rotate the ellipse about its frame's origin by rotating its center, its direction, its ports and its derived
		elements (inplace).

		The direction is reversed, if its first non-zero component becomes negative, as for mirroring.

		:param angle: The angle in degrees, counterclockwise with the y-axis up.
		"""
		super()._Rotate(angle)
		direction =  self._axisDirection._Rotated(*toSineAndCosine(angle))
		directionX = direction._xOffset
		directionY = direction._yOffset
		if directionX < 0 or (directionX == 0 and directionY < 0):
			directionX = -directionX
			directionY = -directionY

		self._axisDirection = Vector2D(directionX + 0, directionY + 0)
		self._RotateDerivedElements(angle)

	def __repr__(self) -> str:
		"""
		Returns the ellipse's string representation.

		The direction is given, if it isn't the default direction ``(1, 0)``.

		:returns: The string representation of the ellipse.
		"""
		direction = self._axisDirection
		if direction._xOffset == 1 and direction._yOffset == 0:
			return f"Ellipse({self._center}, {self._firstRadius}, {self._secondRadius})"

		return f"Ellipse({self._center}, {self._firstRadius}, {self._secondRadius}, direction={direction})"

	def __str__(self) -> str:
		"""
		Returns the ellipse's string equivalent.

		The direction is given, if it isn't the default direction ``(1, 0)``.

		:returns: The string equivalent of the ellipse.
		"""
		direction = self._axisDirection
		if direction._xOffset == 1 and direction._yOffset == 0:
			return f"({self._center}, r1={self._firstRadius}, r2={self._secondRadius})"

		return f"({self._center}, r1={self._firstRadius}, r2={self._secondRadius}, direction={direction})"


@export
class ArcAnglesMixin(metaclass=ExtendedType, mixin=True):
	"""
	Mixin-class for shapes bounded by an arc between two angles: a start angle and a sweep angle.

	The angles are :class:`~pyTooling.Cartesian2D.Angle` values, counterclockwise with the y-axis up, from a reference
	direction of the class using this mixin: the positive x-direction for a circular arc, the first axis for an
	elliptical arc, where they are parametric angles. The arc runs counterclockwise from the start angle by the sweep
	angle. The mixin keeps both in degrees and returns new angles. The class using this mixin turns the angles, when it
	is mirrored or rotated.
	"""

	_startAngle: float  #: Angle of the arc's start point in degrees, from 0 to 360.
	_sweepAngle: float  #: Angle the arc sweeps counterclockwise in degrees, between 0 and 360.

	def __init__(self, startAngle: Angle, sweepAngle: Angle) -> None:
		"""
		Initializes the angles of the arc.

		The start angle is normalized to the range from 0 up to, but not including, 360 degrees
		(:meth:`Angle.Normalized() <pyTooling.Cartesian2D.Angle.Normalized>`).

		:param startAngle:  Angle of the arc's start point.
		:param sweepAngle:  Angle the arc sweeps counterclockwise.
		:raises ValueError: If parameter 'startAngle' is None.
		:raises TypeError:  If parameter 'startAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError: If parameter 'sweepAngle' is None.
		:raises TypeError:  If parameter 'sweepAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError: If parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.
		"""
		if startAngle is None:
			raise ValueError("Parameter 'startAngle' is None.")
		elif not isinstance(startAngle, Angle):
			ex = TypeError("Parameter 'startAngle' is not of type 'Angle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(startAngle)}'.")
			raise ex

		if sweepAngle is None:
			raise ValueError("Parameter 'sweepAngle' is None.")
		elif not isinstance(sweepAngle, Angle):
			ex = TypeError("Parameter 'sweepAngle' is not of type 'Angle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(sweepAngle)}'.")
			raise ex
		elif not 0 < sweepAngle.Degrees < 360:
			ex = ValueError("Parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.")
			ex.add_note(f"Got angle '{sweepAngle}'.")
			raise ex

		self._startAngle = startAngle.Normalized().Degrees
		self._sweepAngle = sweepAngle.Degrees

	@readonly
	def StartAngle(self) -> Angle:
		"""
		Read-only property to return the angle of the arc's start point (:attr:`_startAngle`).

		:returns: A new angle, counterclockwise with the y-axis up, from 0 to 360 degrees.
		"""
		return Angle(degrees=self._startAngle)

	@readonly
	def SweepAngle(self) -> Angle:
		"""
		Read-only property to return the angle the arc sweeps counterclockwise (:attr:`_sweepAngle`).

		:returns: A new angle, between 0 and 360 degrees.
		"""
		return Angle(degrees=self._sweepAngle)

	@readonly
	def EndAngle(self) -> Angle:
		"""
		Read-only property to return the angle of the arc's end point, the :attr:`StartAngle` plus the :attr:`SweepAngle`.

		:returns: A new angle, counterclockwise with the y-axis up, from 0 to 360 degrees.
		"""
		return Angle(degrees=(self._startAngle + self._sweepAngle) % 360)

	def _MirrorAngles(self, axisAngle: float) -> None:
		"""
		Turn the angles, as the shape is mirrored at a line in the direction of an angle (inplace).

		The mirrored arc runs counterclockwise from the mirrored end angle, which becomes the start angle.

		:param axisAngle: Angle of the line's direction in degrees.
		"""
		self._startAngle = (2 * axisAngle - self._startAngle - self._sweepAngle) % 360

	def _RotateAngles(self, angle: float) -> None:
		"""
		Turn the start angle, as the shape is rotated (inplace).

		:param angle: The angle in degrees, counterclockwise with the y-axis up.
		"""
		self._startAngle = (self._startAngle + angle) % 360


@export
@abstractclass
class CircularArcGeometry2D(
	EllipticalGeometry2D[Coordinate],
	ArcAnglesMixin,
	DerivedElementsMixin,
	Generic[Coordinate]
):
	"""
	Abstract base-class for closed shapes bounded by an arc of a circle, like a circular sector or a circular segment.

	The arc is a piece of the circle around the :attr:`~EllipticalGeometry2D.Center` with the :attr:`Radius`. It runs
	counterclockwise from the :attr:`~ArcAnglesMixin.StartAngle` by the :attr:`~ArcAnglesMixin.SweepAngle`. The shape owns
	its center like a :class:`Circle`, but it isn't a circle: its area, perimeter, bounding box and outline differ.

	Its arc and its chord are derived elements (:class:`DerivedElementsMixin`): created on the first access and kept, they
	move, mirror and rotate with the shape. A derived class numbers its derived elements after these.
	"""
	_ARC:   ClassVar[int] = 0  #: Index of the arc.
	_CHORD: ClassVar[int] = 1  #: Index of the chord.

	_radius: Coordinate  #: Radius of the arc's circle.

	def __init__(
		self,
		center:        Point2D[Coordinate],
		radius:        Coordinate,
		startAngle:    Angle,
		sweepAngle:    Angle,
		*,
		copyPoints:    bool = True,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a shape bounded by an arc by its center, radius and angles, and checks its group or canvas.

		The derived class takes ownership of the center and assigns ``parent`` to :attr:`Parent` as its last statements.

		:param center:               Center point of the arc's circle.
		:param radius:               Radius of the arc's circle.
		:param startAngle:           Angle of the arc's start point, counterclockwise with the y-axis up.
		:param sweepAngle:           Angle the arc sweeps counterclockwise.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param labels:               Optional, labels of the shape. Default: ``None``, no labels.
		:param ports:                Optional, ports of the shape. Default: ``None``, no ports.
		:param value:                Optional, value of the shape. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the derived class registers the shape in. Default:
		                             ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'radius' is None.
		:raises TypeError:           If parameter 'radius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'radius' isn't positive.
		:raises ValueError:          If parameter 'startAngle' is None.
		:raises TypeError:           If parameter 'startAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is None.
		:raises TypeError:           If parameter 'sweepAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			center,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=parent
		)
		DerivedElementsMixin.__init__(self)
		ArcAnglesMixin.__init__(self, startAngle, sweepAngle)

		if radius is None:
			raise ValueError("Parameter 'radius' is None.")
		elif not isinstance(radius, (int, float)):
			ex = TypeError("Parameter 'radius' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(radius)}'.")
			raise ex
		elif radius <= 0:
			ex = ValueError("Parameter 'radius' isn't positive.")
			ex.add_note(f"Got value '{radius}'.")
			raise ex

		self._radius = radius

	def Copy(self) -> Self:
		"""
		Create a new shape as a copy of this shape, of the same class.

		The copy holds a copy of the center point. It references the same :attr:`Value` and holds a shallow copy of the
		key-value-pairs.

		:returns: Copy of this shape.
		"""
		return self.__class__(
			self._center,
			self._radius,
			self.StartAngle,
			self.SweepAngle,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __copy__(self) -> Self:
		"""
		Returns a copy of this shape for :func:`copy.copy`.

		:returns: Copy of this shape.
		"""
		return self.Copy()

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this shape for :func:`copy.deepcopy`.

		The copy holds a copy of the center point, and deep copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this shape.
		"""
		return self.__class__(
			self._center,
			self._radius,
			self.StartAngle,
			self.SweepAngle,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)

	@readonly
	def Radius(self) -> Coordinate:
		"""
		Read-only property to access the radius of the arc's circle (:attr:`_radius`).

		:returns: Radius of the arc.
		"""
		return self._radius

	@readonly
	def ArcLength(self) -> float:
		"""
		Read-only property to return the length of the arc, the radius times the sweep angle in radians.

		:returns: Length of the arc.
		"""
		return self._radius * radians(self._sweepAngle)

	@readonly
	def Arc(self) -> ArcSegment2D[float]:
		"""
		Read-only property to return the arc bounding the shape.

		The arc runs counterclockwise around the :attr:`~EllipticalGeometry2D.Center` from the point at the
		:attr:`~ArcAnglesMixin.StartAngle` to the point at the :attr:`~ArcAnglesMixin.EndAngle`.

		The arc is a derived element (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first access and
		kept, later accesses return the same arc, which moves, mirrors and rotates with the shape; mirrored, it runs
		clockwise from the end point to the start point. Moved, mirrored or rotated on its own, or added to a group, it
		disconnects, and the next access creates a new one.

		:returns: An arc segment without parent.
		"""
		if (arc := self._GetDerivedElement(self._ARC)) is not None:
			return arc

		arc = ArcSegment2D(
			self._ArcPoint(self._startAngle),
			self._ArcPoint(self._startAngle + self._sweepAngle),
			center=self._center,
			direction=SweepDirection.Counterclockwise,
			copyPoints=False
		)
		self._AddDerivedElement(self._ARC, arc)

		return arc

	@readonly
	def Chord(self) -> LineSegment2D[float]:
		"""
		Read-only property to return the chord, the line segment from the arc's start point to its end point.

		The chord is a derived element (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first access
		and kept, later accesses return the same line segment, which moves, mirrors and rotates with the shape; mirrored, it
		runs from the end point to the start point. Moved, mirrored or rotated on its own, or added to a group, it
		disconnects, and the next access creates a new one.

		:returns: A line segment without parent.
		"""
		if (chord := self._GetDerivedElement(self._CHORD)) is not None:
			return chord

		chord = LineSegment2D(
			self._ArcPoint(self._startAngle),
			self._ArcPoint(self._startAngle + self._sweepAngle),
			copyPoints=False
		)
		self._AddDerivedElement(self._CHORD, chord)

		return chord

	def _ArcPoint(self, angle: float) -> Point2D[float]:
		"""
		Compute the point of the arc's circle at an angle.

		:param angle: The angle in degrees, counterclockwise with the y-axis up.
		:returns:     A new 2D-point without owner.
		"""
		sine, cosine = toSineAndCosine(angle)
		center =       self._center
		return Point2D(center._x + self._radius * cosine, center._y + self._radius * sine)

	def _ArcExtremePoints(self, center: Point2D[Coordinate], startAngle: float) -> list[Point2D[float]]:
		"""
		Compute the points, which bound an arc of this shape's radius and sweep angle.

		These are the arc's start and end point, and each point of the circle with the smallest or largest x- or
		y-coordinate, which the arc passes.

		:param center:     Center of the arc.
		:param startAngle: Angle of the arc's start point in degrees.
		:returns:          A list of new 2D-points without owner.
		"""
		radius =     self._radius
		sweepAngle = self._sweepAngle
		points =     []
		for angle in (startAngle, startAngle + sweepAngle):
			sine, cosine = toSineAndCosine(angle)
			points.append(Point2D(center._x + radius * cosine, center._y + radius * sine))

		for angle, x, y in (
			(0,   radius,  0),
			(90,  0,       radius),
			(180, -radius, 0),
			(270, 0,       -radius)
		):
			if (angle - startAngle) % 360 <= sweepAngle:
				points.append(Point2D(center._x + x, center._y + y))

		return points

	def _Move(self, offset: BaseVector2D[Coordinate]) -> None:
		"""
		Move the shape by moving its center and its derived elements (inplace).

		:param offset: The 2D-vector or 2D-offset to move by.
		"""
		super()._Move(offset)
		self._MoveDerivedElements(offset)

	def _MirrorX(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the shape at a vertical axis by mirroring its center, its angles and its derived elements (inplace).

		:param twiceAxis: Twice the x-coordinate of the axis.
		"""
		super()._MirrorX(twiceAxis)
		self._MirrorAngles(90)
		self._MirrorDerivedElementsX(twiceAxis)

	def _MirrorY(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the shape at a horizontal axis by mirroring its center, its angles and its derived elements (inplace).

		:param twiceAxis: Twice the y-coordinate of the axis.
		"""
		super()._MirrorY(twiceAxis)
		self._MirrorAngles(0)
		self._MirrorDerivedElementsY(twiceAxis)

	def _MirrorAt(self, normal: Vector2D[float], distance: float) -> None:
		"""
		Mirror the shape at a line by mirroring its center, its angles and its derived elements (inplace).

		The line's direction is the normal turned by +90 degrees.

		:param normal:   The normal of the line, of length 1.
		:param distance: The signed distance of the line from the frame's origin.
		"""
		super()._MirrorAt(normal, distance)
		self._MirrorAngles(degrees(atan2(normal._yOffset, normal._xOffset)) + 90)
		self._MirrorDerivedElementsAt(normal, distance)

	def _Rotate(self, angle: float) -> None:
		"""
		Rotate the shape about its frame's origin by rotating its center, its angles, its ports and its derived elements
		(inplace).

		:param angle: The angle in degrees, counterclockwise with the y-axis up.
		"""
		super()._Rotate(angle)
		self._RotateAngles(angle)
		self._RotateDerivedElements(angle)

	def __repr__(self) -> str:
		"""
		Returns the shape's string representation.

		:returns: The string representation of the shape.
		"""
		return f"{self.__class__.__name__}({self._center}, {self._radius}, {self.StartAngle!r}, {self.SweepAngle!r})"

	def __str__(self) -> str:
		"""
		Returns the shape's string equivalent.

		:returns: The string equivalent of the shape.
		"""
		return f"({self._center}, r={self._radius}, start={self.StartAngle}, sweep={self.SweepAngle})"


@export
class CircularSector(CircularArcGeometry2D[Coordinate], Generic[Coordinate]):
	"""
	A circular sector (pie slice) is the part of a circle between two radii and the arc connecting their ends.

	Its outline runs from the :attr:`~EllipticalGeometry2D.Center` along the first radius, along the arc counterclockwise
	and back along the second radius. Its centroid is a derived point (:class:`DerivedElementsMixin`), like the arc and
	the chord.
	"""
	_CENTROID: ClassVar[int] = 2  #: Index of the centroid.

	def __init__(
		self,
		center:        Point2D[Coordinate],
		radius:        Coordinate,
		startAngle:    Angle,
		sweepAngle:    Angle,
		*,
		copyPoints:    bool = True,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a circular sector by its center, radius, start angle and sweep angle.

		The sector owns its center. A referenced center (``copyPoints=False``) must not be owned by another element.

		:param center:               Center point of the sector's circle.
		:param radius:               Radius of the sector.
		:param startAngle:           Angle of the first radius, counterclockwise with the y-axis up.
		:param sweepAngle:           Angle from the first to the second radius, counterclockwise.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param labels:               Optional, labels of the sector. Default: ``None``, no labels.
		:param ports:                Optional, ports of the sector. Default: ``None``, no ports.
		:param value:                Optional, value of the sector. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the sector is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'radius' is None.
		:raises TypeError:           If parameter 'radius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'radius' isn't positive.
		:raises ValueError:          If parameter 'startAngle' is None.
		:raises TypeError:           If parameter 'startAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is None.
		:raises TypeError:           If parameter 'sweepAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			center,
			radius,
			startAngle,
			sweepAngle,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=parent
		)

		self._center._SetOwner(self)

		self.Parent = parent

	@classmethod
	def FromPoints(
		cls,
		center:        Point2D[Coordinate],
		start:         Point2D[Coordinate],
		end:           Point2D[Coordinate],
		*,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> Self:
		"""
		Create the circular sector around a center, from the radius to a start point counterclockwise to the radius to an
		end point.

		The start point sets the radius and the start angle. The end point must have the start point's distance to the
		center, compared with :func:`math.isclose`, as for an :class:`~pyTooling.Cartesian2D.ArcSegment2D` given by its
		center. Only the points' coordinates are used: the sector owns a copy of the center.

		:param center:               Center point of the sector's circle.
		:param start:                End point of the first radius, where the arc starts.
		:param end:                  End point of the second radius, where the arc ends.
		:param labels:               Optional, labels of the sector. Default: ``None``, no labels.
		:param ports:                Optional, ports of the sector. Default: ``None``, no ports.
		:param value:                Optional, value of the sector. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the sector is added to. Default: ``None``, no parent.
		:returns:                    A new circular sector.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'start' is None.
		:raises TypeError:           If parameter 'start' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'start' is at the position of parameter 'center'.
		:raises ValueError:          If parameter 'end' is None.
		:raises TypeError:           If parameter 'end' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'end' is at the position of parameter 'start'.
		:raises ValueError:          If parameter 'end' has another distance to parameter 'center' than parameter 'start'.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		for name, point in (
			("center", center),
			("start",  start),
			("end",    end)
		):
			if point is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(point, Point2D):
				ex = TypeError(f"Parameter '{name}' is not of type 'Point2D'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(point)}'.")
				raise ex

		if (radius := sqrt((start._x - center._x) ** 2 + (start._y - center._y) ** 2)) == 0:
			ex = ValueError("Parameter 'start' is at the position of parameter 'center'.")
			ex.add_note(f"Got point {start}.")
			raise ex

		if end._x == start._x and end._y == start._y:
			ex = ValueError("Parameter 'end' is at the position of parameter 'start'.")
			ex.add_note(f"Got point {end}.")
			raise ex
		elif not isclose(distance := sqrt((end._x - center._x) ** 2 + (end._y - center._y) ** 2), radius):
			ex = ValueError("Parameter 'end' has another distance to parameter 'center' than parameter 'start'.")
			ex.add_note(f"Got distance {distance}, while the radius is {radius}.")
			raise ex

		startAngle = Angle(radians=atan2(start._y - center._y, start._x - center._x))
		endAngle =   Angle(radians=atan2(end._y - center._y, end._x - center._x))
		return cls(
			center,
			radius,
			startAngle,
			(endAngle - startAngle).Normalized(),
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=parent
		)

	@readonly
	def Area(self) -> float:
		"""
		Read-only property to return the sector's area, half the squared radius times the sweep angle in radians.

		:returns: Area of the sector.
		"""
		return self._radius ** 2 * radians(self._sweepAngle) / 2

	@readonly
	def Perimeter(self) -> float:
		"""
		Read-only property to return the sector's perimeter, the length of the arc plus both radii.

		:returns: Perimeter of the sector.
		"""
		return self.ArcLength + 2 * self._radius

	@readonly
	def Centroid(self) -> DerivedPoint2D[float]:
		"""
		Read-only property to return the centroid, the center of mass of the area enclosed by the sector.

		It lies on the bisector of the sector, ``4 * r * sin(a / 2) / (3 * a)`` from the center, with the radius ``r`` and
		the sweep angle ``a`` in radians.

		The centroid is a derived point (:class:`~pyTooling.Cartesian2D.DerivedPoint2D`): created on the first access and
		kept, later accesses return the same point, which moves, mirrors and rotates with the sector. Changed on its own,
		it disconnects, and the next access creates a new one.

		:returns: A point without owner.
		"""
		if (centroid := self._GetDerivedElement(self._CENTROID)) is not None:
			return centroid

		halfSine, _ =  toSineAndCosine(self._sweepAngle / 2)
		distance =     4 * self._radius * halfSine / (3 * radians(self._sweepAngle))
		sine, cosine = toSineAndCosine(self._startAngle + self._sweepAngle / 2)
		center =       self._center
		centroid =     DerivedPoint2D(center._x + distance * cosine, center._y + distance * sine)
		self._AddDerivedElement(self._CENTROID, centroid)

		return centroid

	@readonly
	def BoundingBox(self) -> BoundingBox2D[float]:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing the sector.

		The box encloses the center, the arc's end points and each point of the circle with the smallest or largest x- or
		y-coordinate, which the arc passes.

		:returns: A new bounding box.
		"""
		return BoundingBox2D.FromPoints((self._center, *self._ArcExtremePoints(self._center, self._startAngle)))

	def _RotatedBoundingBox(self, sine: float, cosine: float) -> BoundingBox2D[float]:
		"""
		Compute the smallest axis-aligned bounding box enclosing the sector rotated about its frame's origin.

		The rotated sector has the rotated center and start angle, and the same radius and sweep angle.

		:param sine:   Sine of the angle, counterclockwise with the y-axis up.
		:param cosine: Cosine of the angle.
		:returns:      A new bounding box, in the sector's frame.
		"""
		center = self._center._Rotated(sine, cosine)
		return BoundingBox2D.FromPoints(
			(center, *self._ArcExtremePoints(center, self._startAngle + degrees(atan2(sine, cosine))))
		)

	@readonly
	def Outline(self) -> Path[Coordinate]:
		"""
		Read-only property to return a closed path of the first radius, the arc and the second radius, tracing the sector's
		outline.

		The path starts at the :attr:`~EllipticalGeometry2D.Center` and runs counterclockwise (y-axis up): along the first
		radius to the arc's start point, along the arc to its end point, and along the second radius back to the center.

		:returns: A new closed geometric path without parent, ports and values.
		"""
		center = self._center
		start =  self._ArcPoint(self._startAngle)
		end =    self._ArcPoint(self._startAngle + self._sweepAngle)
		return Path(
			(
				LineSegment2D(center, start),
				ArcSegment2D(start, end, center=center, direction=SweepDirection.Counterclockwise),
				LineSegment2D(end, center)
			),
			closed=True
		)


@export
class CircularSegment(CircularArcGeometry2D[Coordinate], Generic[Coordinate]):
	"""
	A circular segment is the part of a circle between a chord and the arc connecting the chord's end points.

	Its outline runs along the arc counterclockwise and back along the chord. The :attr:`~EllipticalGeometry2D.Center` is
	the center of the arc's circle; for a sweep angle above 180 degrees, it is inside the segment. Its centroid is a
	derived point (:class:`DerivedElementsMixin`), like the arc and the chord.
	"""
	_CENTROID: ClassVar[int] = 2  #: Index of the centroid.

	def __init__(
		self,
		center:        Point2D[Coordinate],
		radius:        Coordinate,
		startAngle:    Angle,
		sweepAngle:    Angle,
		*,
		copyPoints:    bool = True,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a circular segment by the center and radius of its circle, the start angle and the sweep angle.

		The segment owns the center of its circle. A referenced center (``copyPoints=False``) must not be owned by another
		element.

		:param center:               Center point of the segment's circle.
		:param radius:               Radius of the segment's circle.
		:param startAngle:           Angle of the arc's start point, counterclockwise with the y-axis up.
		:param sweepAngle:           Angle the arc sweeps counterclockwise.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param labels:               Optional, labels of the segment. Default: ``None``, no labels.
		:param ports:                Optional, ports of the segment. Default: ``None``, no ports.
		:param value:                Optional, value of the segment. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the segment is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'radius' is None.
		:raises TypeError:           If parameter 'radius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'radius' isn't positive.
		:raises ValueError:          If parameter 'startAngle' is None.
		:raises TypeError:           If parameter 'startAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is None.
		:raises TypeError:           If parameter 'sweepAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			center,
			radius,
			startAngle,
			sweepAngle,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=parent
		)

		self._center._SetOwner(self)

		self.Parent = parent

	@classmethod
	def FromCircle(
		cls,
		circle:        Circle[Coordinate],
		chord:         LineSegment2D[Coordinate],
		*,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> Self:
		"""
		Create the circular segment a chord cuts off a circle.

		The chord's end points must be on the circle, their distances to the center compared with the radius by
		:func:`math.isclose`. The segment's arc runs counterclockwise from the chord's start point to its end point, so the
		segment is on the right of the chord, seen from its start point. Only the coordinates are used: the segment owns a
		copy of the circle's center.

		:param circle:               The circle the segment is cut off.
		:param chord:                The line segment cutting the circle, from the arc's start point to its end point.
		:param labels:               Optional, labels of the segment. Default: ``None``, no labels.
		:param ports:                Optional, ports of the segment. Default: ``None``, no ports.
		:param value:                Optional, value of the segment. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the segment is added to. Default: ``None``, no parent.
		:returns:                    A new circular segment.
		:raises ValueError:          If parameter 'circle' is None.
		:raises TypeError:           If parameter 'circle' is not of type :class:`Circle`.
		:raises ValueError:          If parameter 'chord' is None.
		:raises TypeError:           If parameter 'chord' is not of type :class:`~pyTooling.Cartesian2D.LineSegment2D`.
		:raises NotInSameFrameError: If parameter 'chord' is in another frame than parameter 'circle'.
		:raises ValueError:          If parameter 'chord' has length 0.
		:raises ValueError:          If an end point of parameter 'chord' isn't on parameter 'circle'.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		if circle is None:
			raise ValueError("Parameter 'circle' is None.")
		elif not isinstance(circle, Circle):
			ex = TypeError("Parameter 'circle' is not of type 'Circle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(circle)}'.")
			raise ex

		if chord is None:
			raise ValueError("Parameter 'chord' is None.")
		elif not isinstance(chord, LineSegment2D):
			ex = TypeError("Parameter 'chord' is not of type 'LineSegment2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(chord)}'.")
			raise ex
		elif chord.Frame is not circle.Frame:
			ex = NotInSameFrameError("Circle and chord are in different frames.")
			ex.add_note(f"Got circle {circle} and chord {chord}.")
			raise ex from ValueError("Parameter 'chord' is in another frame than parameter 'circle'.")
		elif (start := chord._start)._x == (end := chord._end)._x and start._y == end._y:
			ex = ValueError("Parameter 'chord' has length 0.")
			ex.add_note(f"Got line segment {chord}.")
			raise ex

		center = circle._center
		radius = circle._radius
		for point in (start, end):
			if not isclose(distance := sqrt((point._x - center._x) ** 2 + (point._y - center._y) ** 2), radius):
				ex = ValueError("An end point of parameter 'chord' isn't on parameter 'circle'.")
				ex.add_note(f"Got point {point} with distance {distance} to the center, while the radius is {radius}.")
				raise ex

		startAngle = Angle(radians=atan2(start._y - center._y, start._x - center._x))
		endAngle =   Angle(radians=atan2(end._y - center._y, end._x - center._x))
		return cls(
			center,
			radius,
			startAngle,
			(endAngle - startAngle).Normalized(),
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=parent
		)

	@classmethod
	def FromChord(
		cls,
		start:         Point2D[Coordinate],
		end:           Point2D[Coordinate],
		height:        Coordinate,
		*,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> Self:
		"""
		Create the circular segment of a chord and its height.

		The chord is the line segment from the start point to the end point. The height is the segment's sagitta: the
		distance of its arc from the chord, measured perpendicular to the chord at its midpoint. A positive height is on the
		left of the chord, seen from the start point, a negative height on the right, as for :meth:`Circle.FromChord` and an
		:class:`~pyTooling.Cartesian2D.ArcSegment2D`; the segment is on the side of its height. A height larger than half
		the chord's length gives a segment larger than a half circle. Only the points' coordinates are used: the segment
		owns a new center point.

		:param start:                Start point of the chord.
		:param end:                  End point of the chord.
		:param height:               Signed distance of the arc from the chord's midpoint.
		:param labels:               Optional, labels of the segment. Default: ``None``, no labels.
		:param ports:                Optional, ports of the segment. Default: ``None``, no ports.
		:param value:                Optional, value of the segment. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the segment is added to. Default: ``None``, no parent.
		:returns:                    A new circular segment, whose chord runs between both points.
		:raises ValueError:          If parameter 'start' is None.
		:raises TypeError:           If parameter 'start' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'end' is None.
		:raises TypeError:           If parameter 'end' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:          If parameter 'end' is at the position of parameter 'start'.
		:raises ValueError:          If parameter 'height' is None.
		:raises TypeError:           If parameter 'height' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'height' is 0.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		for name, point in (
			("start", start),
			("end",   end)
		):
			if point is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(point, Point2D):
				ex = TypeError(f"Parameter '{name}' is not of type 'Point2D'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(point)}'.")
				raise ex

		if end._x == start._x and end._y == start._y:
			ex = ValueError("Parameter 'end' is at the position of parameter 'start'.")
			ex.add_note(f"Got point {end}.")
			raise ex

		if height is None:
			raise ValueError("Parameter 'height' is None.")
		elif not isinstance(height, (int, float)):
			ex = TypeError("Parameter 'height' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(height)}'.")
			raise ex
		elif height == 0:
			raise ValueError("Parameter 'height' is 0.")

		relativeHeight = height / sqrt((end._x - start._x) ** 2 + (end._y - start._y) ** 2)
		center =         circumcenter(start, chordPoint(start, end, 0.5, relativeHeight), end)
		startAngle =     Angle(radians=atan2(start._y - center._y, start._x - center._x))
		endAngle =       Angle(radians=atan2(end._y - center._y, end._x - center._x))
		if height < 0:
			firstAngle = startAngle
			sweepAngle = (endAngle - startAngle).Normalized()
		else:
			firstAngle = endAngle
			sweepAngle = (startAngle - endAngle).Normalized()

		return cls(
			center,
			sqrt((start._x - center._x) ** 2 + (start._y - center._y) ** 2),
			firstAngle,
			sweepAngle,
			copyPoints=False,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=parent
		)

	@readonly
	def Area(self) -> float:
		"""
		Read-only property to return the segment's area.

		It is ``r ** 2 * (a - sin(a)) / 2``, with the radius ``r`` and the sweep angle ``a`` in radians: the sector's area
		minus the triangle's of the center and the chord, plus it for a sweep angle above 180 degrees.

		:returns: Area of the segment.
		"""
		sine, _ = toSineAndCosine(self._sweepAngle)
		return self._radius ** 2 * (radians(self._sweepAngle) - sine) / 2

	@readonly
	def Perimeter(self) -> float:
		"""
		Read-only property to return the segment's perimeter, the length of the arc plus the chord's.

		:returns: Perimeter of the segment.
		"""
		halfSine, _ = toSineAndCosine(self._sweepAngle / 2)
		return self.ArcLength + 2 * self._radius * halfSine

	@readonly
	def Centroid(self) -> DerivedPoint2D[float]:
		"""
		Read-only property to return the centroid, the center of mass of the area enclosed by the segment.

		It lies on the bisector of the arc, ``4 * r * sin(a / 2) ** 3 / (3 * (a - sin(a)))`` from the center, with the
		radius ``r`` and the sweep angle ``a`` in radians.

		The centroid is a derived point (:class:`~pyTooling.Cartesian2D.DerivedPoint2D`): created on the first access and
		kept, later accesses return the same point, which moves, mirrors and rotates with the segment. Changed on its own,
		it disconnects, and the next access creates a new one.

		:returns: A point without owner.
		"""
		if (centroid := self._GetDerivedElement(self._CENTROID)) is not None:
			return centroid

		halfSine, _ =  toSineAndCosine(self._sweepAngle / 2)
		fullSine, _ =  toSineAndCosine(self._sweepAngle)
		distance =     4 * self._radius * halfSine ** 3 / (3 * (radians(self._sweepAngle) - fullSine))
		sine, cosine = toSineAndCosine(self._startAngle + self._sweepAngle / 2)
		center =       self._center
		centroid =     DerivedPoint2D(center._x + distance * cosine, center._y + distance * sine)
		self._AddDerivedElement(self._CENTROID, centroid)

		return centroid

	@readonly
	def BoundingBox(self) -> BoundingBox2D[float]:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing the segment.

		The box encloses the arc's end points, which the chord connects, and each point of the circle with the smallest or
		largest x- or y-coordinate, which the arc passes.

		:returns: A new bounding box.
		"""
		return BoundingBox2D.FromPoints(self._ArcExtremePoints(self._center, self._startAngle))

	def _RotatedBoundingBox(self, sine: float, cosine: float) -> BoundingBox2D[float]:
		"""
		Compute the smallest axis-aligned bounding box enclosing the segment rotated about its frame's origin.

		The rotated segment has the rotated center and start angle, and the same radius and sweep angle.

		:param sine:   Sine of the angle, counterclockwise with the y-axis up.
		:param cosine: Cosine of the angle.
		:returns:      A new bounding box, in the segment's frame.
		"""
		return BoundingBox2D.FromPoints(
			self._ArcExtremePoints(self._center._Rotated(sine, cosine), self._startAngle + degrees(atan2(sine, cosine)))
		)

	@readonly
	def Outline(self) -> Path[Coordinate]:
		"""
		Read-only property to return a closed path of the arc and the chord, tracing the segment's outline.

		The path starts at the arc's start point and runs counterclockwise (y-axis up): along the arc to its end point and
		along the chord back to the start point.

		:returns: A new closed geometric path without parent, ports and values.
		"""
		center = self._center
		start =  self._ArcPoint(self._startAngle)
		end =    self._ArcPoint(self._startAngle + self._sweepAngle)
		return Path(
			(
				ArcSegment2D(start, end, center=center, direction=SweepDirection.Counterclockwise),
				LineSegment2D(end, start)
			),
			closed=True
		)


@export
class Annulus(EllipticalGeometry2D[Coordinate], DerivedElementsMixin, Generic[Coordinate]):
	"""
	An annulus (ring) is the region between two concentric circles: an inner and an outer circle around one center.

	The inner circle is a hole: the annulus' area is the outer circle's minus the inner circle's, and its perimeter the
	sum of both circles' perimeters. Its :attr:`Outline` traces the outer circle. Both circles are derived elements
	(:class:`DerivedElementsMixin`): created on the first access and kept, they move, mirror and rotate with the
	annulus.
	"""
	_INNER_CIRCLE: ClassVar[int] = 0  #: Index of the inner circle.
	_OUTER_CIRCLE: ClassVar[int] = 1  #: Index of the outer circle.

	_innerRadius: Coordinate  #: Radius of the inner circle, the hole.
	_outerRadius: Coordinate  #: Radius of the outer circle.

	def __init__(
		self,
		center:        Point2D[Coordinate],
		innerRadius:   Coordinate,
		outerRadius:   Coordinate,
		*,
		copyPoints:    bool = True,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes an annulus by its center, its inner radius and its outer radius.

		The annulus owns its center. A referenced center (``copyPoints=False``) must not be owned by another element.

		:param center:               Center point of both circles.
		:param innerRadius:          Radius of the inner circle, the hole.
		:param outerRadius:          Radius of the outer circle.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param labels:               Optional, labels of the annulus. Default: ``None``, no labels.
		:param ports:                Optional, ports of the annulus. Default: ``None``, no ports.
		:param value:                Optional, value of the annulus. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the annulus is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'innerRadius' is None.
		:raises TypeError:           If parameter 'innerRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'innerRadius' isn't positive.
		:raises ValueError:          If parameter 'outerRadius' is None.
		:raises TypeError:           If parameter 'outerRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'outerRadius' isn't positive.
		:raises ValueError:          If parameter 'outerRadius' isn't larger than parameter 'innerRadius'.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			center,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=parent
		)
		DerivedElementsMixin.__init__(self)

		for name, radius in (
			("innerRadius", innerRadius),
			("outerRadius", outerRadius)
		):
			if radius is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(radius, (int, float)):
				ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(radius)}'.")
				raise ex
			elif radius <= 0:
				ex = ValueError(f"Parameter '{name}' isn't positive.")
				ex.add_note(f"Got value '{radius}'.")
				raise ex

		if outerRadius <= innerRadius:
			ex = ValueError("Parameter 'outerRadius' isn't larger than parameter 'innerRadius'.")
			ex.add_note(f"Got inner radius '{innerRadius}' and outer radius '{outerRadius}'.")
			raise ex

		self._innerRadius = innerRadius
		self._outerRadius = outerRadius
		self._center._SetOwner(self)

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new annulus as a copy of this annulus.

		The copy holds a copy of the center point. It references the same :attr:`Value` and holds a shallow copy of the
		key-value-pairs.

		:returns: Copy of this annulus.
		"""
		return self.__class__(
			self._center,
			self._innerRadius,
			self._outerRadius,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __copy__(self) -> Self:
		"""
		Returns a copy of this annulus for :func:`copy.copy`.

		:returns: Copy of this annulus.
		"""
		return self.Copy()

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this annulus for :func:`copy.deepcopy`.

		The copy holds a copy of the center point, and deep copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this annulus.
		"""
		return self.__class__(
			self._center,
			self._innerRadius,
			self._outerRadius,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)

	@readonly
	def InnerRadius(self) -> Coordinate:
		"""
		Read-only property to access the radius of the inner circle, the hole (:attr:`_innerRadius`).

		:returns: Radius of the inner circle.
		"""
		return self._innerRadius

	@readonly
	def OuterRadius(self) -> Coordinate:
		"""
		Read-only property to access the radius of the outer circle (:attr:`_outerRadius`).

		:returns: Radius of the outer circle.
		"""
		return self._outerRadius

	@readonly
	def Width(self) -> Coordinate:
		"""
		Read-only property to return the width of the ring, the :attr:`OuterRadius` minus the :attr:`InnerRadius`.

		:returns: Width of the annulus.
		"""
		return self._outerRadius - self._innerRadius

	@readonly
	def Area(self) -> float:
		"""
		Read-only property to return the annulus' area, the outer circle's area minus the hole's.

		:returns: Area of the annulus.
		"""
		return pi * (self._outerRadius ** 2 - self._innerRadius ** 2)

	@readonly
	def Perimeter(self) -> float:
		"""
		Read-only property to return the annulus' perimeter, the sum of both circles' perimeters.

		:returns: Perimeter of the annulus.
		"""
		return 2 * pi * (self._outerRadius + self._innerRadius)

	@readonly
	def InnerCircle(self) -> Circle[Coordinate]:
		"""
		Read-only property to return the inner circle, which bounds the hole.

		The inner circle is a derived element (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first
		access and kept, later accesses return the same circle, which moves, mirrors and rotates with the annulus. Moved,
		mirrored or rotated on its own, or added to a group, it disconnects, and the next access creates a new one.

		:returns: A circle without parent.
		"""
		if (circle := self._GetDerivedElement(self._INNER_CIRCLE)) is not None:
			return circle

		circle = Circle(self._center, self._innerRadius)
		self._AddDerivedElement(self._INNER_CIRCLE, circle)

		return circle

	@readonly
	def OuterCircle(self) -> Circle[Coordinate]:
		"""
		Read-only property to return the outer circle.

		The outer circle is a derived element (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first
		access and kept, later accesses return the same circle, which moves, mirrors and rotates with the annulus. Moved,
		mirrored or rotated on its own, or added to a group, it disconnects, and the next access creates a new one.

		:returns: A circle without parent.
		"""
		if (circle := self._GetDerivedElement(self._OUTER_CIRCLE)) is not None:
			return circle

		circle = Circle(self._center, self._outerRadius)
		self._AddDerivedElement(self._OUTER_CIRCLE, circle)

		return circle

	@readonly
	def BoundingBox(self) -> BoundingBox2D[Coordinate]:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing the annulus, the outer circle's.

		:returns: A new bounding box.
		"""
		center = self._center
		radius = self._outerRadius
		return BoundingBox2D(center._x - radius, center._y - radius, center._x + radius, center._y + radius)

	def _RotatedBoundingBox(self, sine: float, cosine: float) -> BoundingBox2D[float]:
		"""
		Compute the smallest axis-aligned bounding box enclosing the annulus rotated about its frame's origin.

		The box reaches :attr:`OuterRadius` from the rotated :attr:`~EllipticalGeometry2D.Center` in each direction.

		:param sine:   Sine of the angle, counterclockwise with the y-axis up.
		:param cosine: Cosine of the angle.
		:returns:      A new bounding box, in the annulus' frame.
		"""
		center = self._center._Rotated(sine, cosine)
		radius = self._outerRadius
		return BoundingBox2D(center._x - radius, center._y - radius, center._x + radius, center._y + radius)

	@readonly
	def Outline(self) -> Path[Coordinate]:
		"""
		Read-only property to return a closed path of two semicircular arcs, tracing the outer circle.

		The path starts at the point :attr:`OuterRadius` right of the :attr:`~EllipticalGeometry2D.Center` and runs
		counterclockwise (y-axis up), like a :class:`Circle`'s outline. The hole is no part of the outline.

		:returns: A new closed geometric path without parent, ports and values.
		"""
		center = self._center
		radius = self._outerRadius
		right =  Point2D(center._x + radius, center._y)
		left =   Point2D(center._x - radius, center._y)
		return Path(
			(
				ArcSegment2D(right, left, center=center, direction=SweepDirection.Counterclockwise),
				ArcSegment2D(left, right, center=center, direction=SweepDirection.Counterclockwise)
			),
			closed=True
		)

	def _Move(self, offset: BaseVector2D[Coordinate]) -> None:
		"""
		Move the annulus by moving its center and its derived elements (inplace).

		:param offset: The 2D-vector or 2D-offset to move by.
		"""
		super()._Move(offset)
		self._MoveDerivedElements(offset)

	def _MirrorX(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the annulus at a vertical axis by mirroring its center and its derived elements (inplace).

		:param twiceAxis: Twice the x-coordinate of the axis.
		"""
		super()._MirrorX(twiceAxis)
		self._MirrorDerivedElementsX(twiceAxis)

	def _MirrorY(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the annulus at a horizontal axis by mirroring its center and its derived elements (inplace).

		:param twiceAxis: Twice the y-coordinate of the axis.
		"""
		super()._MirrorY(twiceAxis)
		self._MirrorDerivedElementsY(twiceAxis)

	def _MirrorAt(self, normal: Vector2D[float], distance: float) -> None:
		"""
		Mirror the annulus at a line by mirroring its center and its derived elements (inplace).

		:param normal:   The normal of the line, of length 1.
		:param distance: The signed distance of the line from the frame's origin.
		"""
		super()._MirrorAt(normal, distance)
		self._MirrorDerivedElementsAt(normal, distance)

	def _Rotate(self, angle: float) -> None:
		"""
		Rotate the annulus about its frame's origin by rotating its center, its ports and its derived elements (inplace).

		:param angle: The angle in degrees, counterclockwise with the y-axis up.
		"""
		super()._Rotate(angle)
		self._RotateDerivedElements(angle)

	def __repr__(self) -> str:
		"""
		Returns the annulus' string representation.

		:returns: The string representation of the annulus.
		"""
		return f"Annulus({self._center}, {self._innerRadius}, {self._outerRadius})"

	def __str__(self) -> str:
		"""
		Returns the annulus' string equivalent.

		:returns: The string equivalent of the annulus.
		"""
		return f"({self._center}, r={self._innerRadius}..{self._outerRadius})"


@export
class AnnularSector(EllipticalGeometry2D[Coordinate], ArcAnglesMixin, DerivedElementsMixin, Generic[Coordinate]):
	"""
	An annular sector is the part of an annulus between two radii: a ring with an opening, a "C shape".

	It is bounded by an outer arc, a radial line, an inner arc and a second radial line. Both arcs run counterclockwise
	around the :attr:`~EllipticalGeometry2D.Center` from the :attr:`~ArcAnglesMixin.StartAngle` by the
	:attr:`~ArcAnglesMixin.SweepAngle` (:class:`ArcAnglesMixin`). Its arcs and its centroid are derived elements
	(:class:`DerivedElementsMixin`): created on the first access and kept, they move, mirror and rotate with the sector.
	"""
	_INNER_ARC: ClassVar[int] = 0  #: Index of the inner arc.
	_OUTER_ARC: ClassVar[int] = 1  #: Index of the outer arc.
	_CENTROID:  ClassVar[int] = 2  #: Index of the centroid.

	_innerRadius: Coordinate  #: Radius of the inner arc.
	_outerRadius: Coordinate  #: Radius of the outer arc.

	def __init__(
		self,
		center:        Point2D[Coordinate],
		innerRadius:   Coordinate,
		outerRadius:   Coordinate,
		startAngle:    Angle,
		sweepAngle:    Angle,
		*,
		copyPoints:    bool = True,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes an annular sector by its center, its inner and outer radius, its start angle and its sweep angle.

		The sector owns its center. A referenced center (``copyPoints=False``) must not be owned by another element.

		:param center:               Center point of both arcs.
		:param innerRadius:          Radius of the inner arc.
		:param outerRadius:          Radius of the outer arc.
		:param startAngle:           Angle of the first radial line, counterclockwise with the y-axis up.
		:param sweepAngle:           Angle from the first to the second radial line, counterclockwise.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param labels:               Optional, labels of the sector. Default: ``None``, no labels.
		:param ports:                Optional, ports of the sector. Default: ``None``, no ports.
		:param value:                Optional, value of the sector. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the sector is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'innerRadius' is None.
		:raises TypeError:           If parameter 'innerRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'innerRadius' isn't positive.
		:raises ValueError:          If parameter 'outerRadius' is None.
		:raises TypeError:           If parameter 'outerRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'outerRadius' isn't positive.
		:raises ValueError:          If parameter 'outerRadius' isn't larger than parameter 'innerRadius'.
		:raises ValueError:          If parameter 'startAngle' is None.
		:raises TypeError:           If parameter 'startAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is None.
		:raises TypeError:           If parameter 'sweepAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			center,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=parent
		)
		DerivedElementsMixin.__init__(self)
		ArcAnglesMixin.__init__(self, startAngle, sweepAngle)

		for name, radius in (
			("innerRadius", innerRadius),
			("outerRadius", outerRadius)
		):
			if radius is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(radius, (int, float)):
				ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(radius)}'.")
				raise ex
			elif radius <= 0:
				ex = ValueError(f"Parameter '{name}' isn't positive.")
				ex.add_note(f"Got value '{radius}'.")
				raise ex

		if outerRadius <= innerRadius:
			ex = ValueError("Parameter 'outerRadius' isn't larger than parameter 'innerRadius'.")
			ex.add_note(f"Got inner radius '{innerRadius}' and outer radius '{outerRadius}'.")
			raise ex

		self._innerRadius = innerRadius
		self._outerRadius = outerRadius
		self._center._SetOwner(self)

		self.Parent = parent

	def Copy(self) -> Self:
		"""
		Create a new annular sector as a copy of this sector.

		The copy holds a copy of the center point. It references the same :attr:`Value` and holds a shallow copy of the
		key-value-pairs.

		:returns: Copy of this sector.
		"""
		return self.__class__(
			self._center,
			self._innerRadius,
			self._outerRadius,
			self.StartAngle,
			self.SweepAngle,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __copy__(self) -> Self:
		"""
		Returns a copy of this annular sector for :func:`copy.copy`.

		:returns: Copy of this sector.
		"""
		return self.Copy()

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this annular sector for :func:`copy.deepcopy`.

		The copy holds a copy of the center point, and deep copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this sector.
		"""
		return self.__class__(
			self._center,
			self._innerRadius,
			self._outerRadius,
			self.StartAngle,
			self.SweepAngle,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)

	@readonly
	def InnerRadius(self) -> Coordinate:
		"""
		Read-only property to access the radius of the inner arc (:attr:`_innerRadius`).

		:returns: Radius of the inner arc.
		"""
		return self._innerRadius

	@readonly
	def OuterRadius(self) -> Coordinate:
		"""
		Read-only property to access the radius of the outer arc (:attr:`_outerRadius`).

		:returns: Radius of the outer arc.
		"""
		return self._outerRadius

	@readonly
	def Width(self) -> Coordinate:
		"""
		Read-only property to return the width of the ring, the :attr:`OuterRadius` minus the :attr:`InnerRadius`.

		It is the length of each radial line.

		:returns: Width of the annular sector.
		"""
		return self._outerRadius - self._innerRadius

	@readonly
	def Area(self) -> float:
		"""
		Read-only property to return the sector's area, the outer circular sector's minus the inner one's.

		:returns: Area of the annular sector.
		"""
		return (self._outerRadius ** 2 - self._innerRadius ** 2) * radians(self._sweepAngle) / 2

	@readonly
	def Perimeter(self) -> float:
		"""
		Read-only property to return the sector's perimeter, the lengths of both arcs and both radial lines.

		:returns: Perimeter of the annular sector.
		"""
		return (self._outerRadius + self._innerRadius) * radians(self._sweepAngle) + 2 * self.Width

	@readonly
	def InnerArc(self) -> ArcSegment2D[float]:
		"""
		Read-only property to return the inner arc, counterclockwise from the :attr:`~ArcAnglesMixin.StartAngle` to the
		:attr:`~ArcAnglesMixin.EndAngle`.

		The arc is a derived element (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first access and
		kept, later accesses return the same arc, which moves, mirrors and rotates with the sector; mirrored, it runs
		clockwise from the end point to the start point. Moved, mirrored or rotated on its own, or added to a group, it
		disconnects, and the next access creates a new one.

		:returns: An arc segment without parent.
		"""
		if (arc := self._GetDerivedElement(self._INNER_ARC)) is not None:
			return arc

		arc = self._Arc(self._innerRadius)
		self._AddDerivedElement(self._INNER_ARC, arc)

		return arc

	@readonly
	def OuterArc(self) -> ArcSegment2D[float]:
		"""
		Read-only property to return the outer arc, counterclockwise from the :attr:`~ArcAnglesMixin.StartAngle` to the
		:attr:`~ArcAnglesMixin.EndAngle`.

		The arc is a derived element (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first access and
		kept, later accesses return the same arc, which moves, mirrors and rotates with the sector; mirrored, it runs
		clockwise from the end point to the start point. Moved, mirrored or rotated on its own, or added to a group, it
		disconnects, and the next access creates a new one.

		:returns: An arc segment without parent.
		"""
		if (arc := self._GetDerivedElement(self._OUTER_ARC)) is not None:
			return arc

		arc = self._Arc(self._outerRadius)
		self._AddDerivedElement(self._OUTER_ARC, arc)

		return arc

	def _Arc(self, radius: Coordinate) -> ArcSegment2D[float]:
		"""
		Create the arc of a radius around the center, counterclockwise from the start angle by the sweep angle.

		:param radius: Radius of the arc.
		:returns:      A new arc segment without parent.
		"""
		return ArcSegment2D(
			self._PointAt(radius, self._startAngle),
			self._PointAt(radius, self._startAngle + self._sweepAngle),
			center=self._center,
			direction=SweepDirection.Counterclockwise,
			copyPoints=False
		)

	def _PointAt(self, radius: Coordinate, angle: float) -> Point2D[float]:
		"""
		Compute the point at a radius and an angle from the center.

		:param radius: Distance from the center.
		:param angle:  The angle in degrees, counterclockwise with the y-axis up.
		:returns:      A new 2D-point without owner.
		"""
		sine, cosine = toSineAndCosine(angle)
		center =       self._center
		return Point2D(center._x + radius * cosine, center._y + radius * sine)

	@readonly
	def Centroid(self) -> DerivedPoint2D[float]:
		"""
		Read-only property to return the centroid, the center of mass of the area enclosed by the annular sector.

		It lies on the bisector, ``4 * sin(a / 2) * (R ** 3 - r ** 3) / (3 * a * (R ** 2 - r ** 2))`` from the center, with
		the outer radius ``R``, the inner radius ``r`` and the sweep angle ``a`` in radians: the outer circular sector's
		centroid and the inner one's, weighted by their areas.

		The centroid is a derived point (:class:`~pyTooling.Cartesian2D.DerivedPoint2D`): created on the first access and
		kept, later accesses return the same point, which moves, mirrors and rotates with the sector. Changed on its own,
		it disconnects, and the next access creates a new one.

		:returns: A point without owner.
		"""
		if (centroid := self._GetDerivedElement(self._CENTROID)) is not None:
			return centroid

		outerRadius =  self._outerRadius
		innerRadius =  self._innerRadius
		halfSine, _ =  toSineAndCosine(self._sweepAngle / 2)
		distance =     (
			4 * halfSine * (outerRadius ** 3 - innerRadius ** 3) /
			(3 * radians(self._sweepAngle) * (outerRadius ** 2 - innerRadius ** 2))
		)
		sine, cosine = toSineAndCosine(self._startAngle + self._sweepAngle / 2)
		center =       self._center
		centroid =     DerivedPoint2D(center._x + distance * cosine, center._y + distance * sine)
		self._AddDerivedElement(self._CENTROID, centroid)

		return centroid

	@readonly
	def BoundingBox(self) -> BoundingBox2D[float]:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing the annular sector.

		The box encloses the end points of both arcs and each point of the outer circle with the smallest or largest x- or
		y-coordinate, which the outer arc passes.

		:returns: A new bounding box.
		"""
		return self._BoundingBoxOf(self._center, self._startAngle)

	def _RotatedBoundingBox(self, sine: float, cosine: float) -> BoundingBox2D[float]:
		"""
		Compute the smallest axis-aligned bounding box enclosing the annular sector rotated about its frame's origin.

		The rotated sector has the rotated center and start angle, and the same radii and sweep angle.

		:param sine:   Sine of the angle, counterclockwise with the y-axis up.
		:param cosine: Cosine of the angle.
		:returns:      A new bounding box, in the sector's frame.
		"""
		return self._BoundingBoxOf(self._center._Rotated(sine, cosine), self._startAngle + degrees(atan2(sine, cosine)))

	def _BoundingBoxOf(self, center: Point2D[Coordinate], startAngle: float) -> BoundingBox2D[float]:
		"""
		Compute the smallest axis-aligned bounding box enclosing an annular sector of this sector's radii and sweep angle.

		:param center:     Center of the sector.
		:param startAngle: Angle of the first radial line in degrees.
		:returns:          A new bounding box.
		"""
		outerRadius = self._outerRadius
		sweepAngle =  self._sweepAngle
		points =      []
		for angle in (startAngle, startAngle + sweepAngle):
			sine, cosine = toSineAndCosine(angle)
			for radius in (self._innerRadius, outerRadius):
				points.append(Point2D(center._x + radius * cosine, center._y + radius * sine))

		for angle, x, y in (
			(0,   outerRadius,  0),
			(90,  0,            outerRadius),
			(180, -outerRadius, 0),
			(270, 0,            -outerRadius)
		):
			if (angle - startAngle) % 360 <= sweepAngle:
				points.append(Point2D(center._x + x, center._y + y))

		return BoundingBox2D.FromPoints(points)

	@readonly
	def Outline(self) -> Path[Coordinate]:
		"""
		Read-only property to return a closed path of the outer arc, a radial line, the inner arc and a radial line,
		tracing the sector's outline.

		The path starts at the outer arc's start point and runs counterclockwise (y-axis up): along the outer arc, inwards
		along the second radial line, back along the inner arc - clockwise - and outwards along the first radial line.

		:returns: A new closed geometric path without parent, ports and values.
		"""
		center =     self._center
		endAngle =   self._startAngle + self._sweepAngle
		outerStart = self._PointAt(self._outerRadius, self._startAngle)
		outerEnd =   self._PointAt(self._outerRadius, endAngle)
		innerStart = self._PointAt(self._innerRadius, self._startAngle)
		innerEnd =   self._PointAt(self._innerRadius, endAngle)
		return Path(
			(
				ArcSegment2D(outerStart, outerEnd, center=center, direction=SweepDirection.Counterclockwise),
				LineSegment2D(outerEnd, innerEnd),
				ArcSegment2D(innerEnd, innerStart, center=center, direction=SweepDirection.Clockwise),
				LineSegment2D(innerStart, outerStart)
			),
			closed=True
		)

	def _Move(self, offset: BaseVector2D[Coordinate]) -> None:
		"""
		Move the annular sector by moving its center and its derived elements (inplace).

		:param offset: The 2D-vector or 2D-offset to move by.
		"""
		super()._Move(offset)
		self._MoveDerivedElements(offset)

	def _MirrorX(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the annular sector at a vertical axis by mirroring its center, its angles and its derived elements
		(inplace).

		:param twiceAxis: Twice the x-coordinate of the axis.
		"""
		super()._MirrorX(twiceAxis)
		self._MirrorAngles(90)
		self._MirrorDerivedElementsX(twiceAxis)

	def _MirrorY(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the annular sector at a horizontal axis by mirroring its center, its angles and its derived elements
		(inplace).

		:param twiceAxis: Twice the y-coordinate of the axis.
		"""
		super()._MirrorY(twiceAxis)
		self._MirrorAngles(0)
		self._MirrorDerivedElementsY(twiceAxis)

	def _MirrorAt(self, normal: Vector2D[float], distance: float) -> None:
		"""
		Mirror the annular sector at a line by mirroring its center, its angles and its derived elements (inplace).

		The line's direction is the normal turned by +90 degrees.

		:param normal:   The normal of the line, of length 1.
		:param distance: The signed distance of the line from the frame's origin.
		"""
		super()._MirrorAt(normal, distance)
		self._MirrorAngles(degrees(atan2(normal._yOffset, normal._xOffset)) + 90)
		self._MirrorDerivedElementsAt(normal, distance)

	def _Rotate(self, angle: float) -> None:
		"""
		Rotate the annular sector about its frame's origin by rotating its center, its angles, its ports and its derived
		elements (inplace).

		:param angle: The angle in degrees, counterclockwise with the y-axis up.
		"""
		super()._Rotate(angle)
		self._RotateAngles(angle)
		self._RotateDerivedElements(angle)

	def __repr__(self) -> str:
		"""
		Returns the annular sector's string representation.

		:returns: The string representation of the sector.
		"""
		return (
			f"AnnularSector({self._center}, {self._innerRadius}, {self._outerRadius}, {self.StartAngle!r}, "
			f"{self.SweepAngle!r})"
		)

	def __str__(self) -> str:
		"""
		Returns the annular sector's string equivalent.

		:returns: The string equivalent of the sector.
		"""
		return (
			f"({self._center}, r={self._innerRadius}..{self._outerRadius}, "
			f"start={self.StartAngle}, sweep={self.SweepAngle})"
		)


@export
@abstractclass
class EllipticalArcGeometry2D(
	EllipticalGeometry2D[Coordinate],
	ArcAnglesMixin,
	DerivedElementsMixin,
	Generic[Coordinate]
):
	"""
	Abstract base-class for closed shapes bounded by an arc of an ellipse, like an elliptical sector.

	The ellipse has an :class:`Ellipse`'s center, radii and :attr:`AxisDirection` of the first axis. The arc runs
	counterclockwise from the :attr:`~ArcAnglesMixin.StartAngle` by the :attr:`~ArcAnglesMixin.SweepAngle`: these are
	parametric angles (eccentric anomalies) ``t`` relative to the first axis, the arc's point at ``t`` is
	``center + cos(t) * FirstAxis + sin(t) * SecondAxis``, as for TikZ's elliptical ``arc``. For equal radii, they are
	the angles of a circular arc relative to the first axis.

	Its arc, an :class:`~pyTooling.Cartesian2D.EllipticalArcSegment2D`, and its chord are derived elements
	(:class:`DerivedElementsMixin`): created on the first access and kept, they move, mirror and rotate with the shape. A
	derived class numbers its derived elements after these.
	"""
	_ARC:   ClassVar[int] = 0  #: Index of the arc.
	_CHORD: ClassVar[int] = 1  #: Index of the chord.

	_axisDirection: Vector2D[Coordinate]  #: Unit direction of the first axis, first non-zero component positive.
	_firstRadius:   Coordinate            #: Radius of the ellipse along its first axis.
	_secondRadius:  Coordinate            #: Radius of the ellipse along its second axis.

	def __init__(
		self,
		center:        Point2D[Coordinate],
		firstRadius:   Coordinate,
		secondRadius:  Coordinate,
		startAngle:    Angle,
		sweepAngle:    Angle,
		*,
		axisDirection: Nullable[BaseVector2D[Coordinate]] = None,
		copyPoints:    bool = True,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a shape bounded by an elliptical arc by its center, radii, angles and the direction of its first axis.

		The direction is normalized like an :class:`Ellipse`'s. A direction reversed by the normalization turns the start
		angle by 180 degrees, so the shape stays where it is. The derived class takes ownership of the center and assigns
		``parent`` to :attr:`Parent` as its last statements.

		:param center:               Center point of the arc's ellipse.
		:param firstRadius:          Radius of the ellipse along its first axis.
		:param secondRadius:         Radius of the ellipse along its second axis.
		:param startAngle:           Parametric angle of the arc's start point, relative to the first axis.
		:param sweepAngle:           Parametric angle the arc sweeps counterclockwise.
		:param axisDirection:        Optional, direction of the first axis. Default: ``None``, the direction ``(1, 0)``.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param labels:               Optional, labels of the shape. Default: ``None``, no labels.
		:param ports:                Optional, ports of the shape. Default: ``None``, no ports.
		:param value:                Optional, value of the shape. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the derived class registers the shape in. Default:
		                             ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'firstRadius' is None.
		:raises TypeError:           If parameter 'firstRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'firstRadius' isn't positive.
		:raises ValueError:          If parameter 'secondRadius' is None.
		:raises TypeError:           If parameter 'secondRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'secondRadius' isn't positive.
		:raises ValueError:          If parameter 'startAngle' is None.
		:raises TypeError:           If parameter 'startAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is None.
		:raises TypeError:           If parameter 'sweepAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.
		:raises TypeError:           If parameter 'axisDirection' is not of type
		                             :class:`~pyTooling.Cartesian2D.BaseVector2D`.
		:raises ValueError:          If parameter 'axisDirection' is a zero vector. |br|
		                             An ellipse needs a direction of its first axis.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			center,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=parent
		)
		DerivedElementsMixin.__init__(self)
		ArcAnglesMixin.__init__(self, startAngle, sweepAngle)

		for name, radius in (
			("firstRadius",  firstRadius),
			("secondRadius", secondRadius)
		):
			if radius is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(radius, (int, float)):
				ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(radius)}'.")
				raise ex
			elif radius <= 0:
				ex = ValueError(f"Parameter '{name}' isn't positive.")
				ex.add_note(f"Got value '{radius}'.")
				raise ex

		if axisDirection is None:
			directionX = 1
			directionY = 0
		elif not isinstance(axisDirection, BaseVector2D):
			ex = TypeError("Parameter 'axisDirection' is not of type 'BaseVector2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(axisDirection)}'.")
			raise ex
		elif axisDirection._xOffset == 0 and axisDirection._yOffset == 0:
			ex = ValueError("Parameter 'axisDirection' is a zero vector.")
			ex.add_note(f"Got vector {axisDirection}.")
			ex.add_note("An ellipse needs a direction of its first axis.")
			raise ex
		else:
			directionX = axisDirection._xOffset
			directionY = axisDirection._yOffset

		if not isclose(squaredLength := directionX ** 2 + directionY ** 2, 1):
			length =     sqrt(squaredLength)
			directionX = directionX / length
			directionY = directionY / length

		self._firstRadius =  firstRadius
		self._secondRadius = secondRadius
		if self._StoreDirection(directionX, directionY):
			self._RotateAngles(180)

	def _StoreDirection(self, directionX: float, directionY: float) -> bool:
		"""
		Store a unit direction of the first axis, reversed if its first non-zero component is negative.

		:param directionX: X-component of the direction.
		:param directionY: Y-component of the direction.
		:returns:          ``True``, if the direction was reversed, so the parametric angles turn by 180 degrees.
		"""
		self._axisDirection, isReversed = EllipticalArcSegment2D._NormalizedAxisDirection(directionX, directionY)
		return isReversed

	def Copy(self) -> Self:
		"""
		Create a new shape as a copy of this shape, of the same class.

		The copy holds a copy of the center point and of the direction. It references the same :attr:`Value` and holds a
		shallow copy of the key-value-pairs.

		:returns: Copy of this shape.
		"""
		return self.__class__(
			self._center,
			self._firstRadius,
			self._secondRadius,
			self.StartAngle,
			self.SweepAngle,
			axisDirection=self._axisDirection,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __copy__(self) -> Self:
		"""
		Returns a copy of this shape for :func:`copy.copy`.

		:returns: Copy of this shape.
		"""
		return self.Copy()

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this shape for :func:`copy.deepcopy`.

		The copy holds a copy of the center point and of the direction, and deep copies of the :attr:`Value` and the
		key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this shape.
		"""
		return self.__class__(
			self._center,
			self._firstRadius,
			self._secondRadius,
			self.StartAngle,
			self.SweepAngle,
			axisDirection=self._axisDirection,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)

	@readonly
	def AxisDirection(self) -> Vector2D[Coordinate]:
		"""
		Read-only property to access the direction of the ellipse's first axis (:attr:`_axisDirection`).

		:returns: Direction of the first axis, of length 1, its first non-zero component is positive.
		"""
		return self._axisDirection

	@readonly
	def FirstRadius(self) -> Coordinate:
		"""
		Read-only property to access the ellipse's radius along its first axis (:attr:`_firstRadius`).

		:returns: Radius of the ellipse along its first axis.
		"""
		return self._firstRadius

	@readonly
	def SecondRadius(self) -> Coordinate:
		"""
		Read-only property to access the ellipse's radius along its second axis (:attr:`_secondRadius`).

		:returns: Radius of the ellipse along its second axis.
		"""
		return self._secondRadius

	@readonly
	def ArcLength(self) -> float:
		"""
		Read-only property to return the length of the arc, computed numerically.

		An elliptical arc's length has no closed form; it is integrated numerically like the
		:attr:`~pyTooling.Cartesian2D.EllipticalArcSegment2D.Length` of an elliptical arc segment. It is exact for equal
		radii; its relative error stays below ``1e-9`` for a ratio of the radii up to 10, and grows for flatter ellipses, to
		about ``3e-4`` at a ratio of 100.

		:returns: Length of the arc.
		"""
		return EllipticalArcSegment2D._ArcLength(self._firstRadius, self._secondRadius, self._startAngle, self._sweepAngle)

	@readonly
	def Arc(self) -> EllipticalArcSegment2D[float]:
		"""
		Read-only property to return the arc bounding the shape.

		The arc runs counterclockwise on the shape's ellipse from the point at the :attr:`~ArcAnglesMixin.StartAngle` to
		the point at the :attr:`~ArcAnglesMixin.EndAngle`.

		The arc is a derived element (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first access and
		kept, later accesses return the same arc, which moves, mirrors and rotates with the shape; mirrored, it runs
		clockwise from the end point to the start point. Moved, mirrored or rotated on its own, or added to a group, it
		disconnects, and the next access creates a new one.

		:returns: An elliptical arc segment without parent.
		"""
		if (arc := self._GetDerivedElement(self._ARC)) is not None:
			return arc

		arc = EllipticalArcSegment2D(
			self._ArcPoint(self._startAngle),
			self._ArcPoint(self._startAngle + self._sweepAngle),
			self._center,
			self._firstRadius,
			self._secondRadius,
			axisDirection=self._axisDirection,
			copyPoints=False
		)
		self._AddDerivedElement(self._ARC, arc)

		return arc

	@readonly
	def Chord(self) -> LineSegment2D[float]:
		"""
		Read-only property to return the chord, the line segment from the arc's start point to its end point.

		The chord is a derived element (:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`): created on the first access
		and kept, later accesses return the same line segment, which moves, mirrors and rotates with the shape; mirrored, it
		runs from the end point to the start point. Moved, mirrored or rotated on its own, or added to a group, it
		disconnects, and the next access creates a new one.

		:returns: A line segment without parent.
		"""
		if (chord := self._GetDerivedElement(self._CHORD)) is not None:
			return chord

		chord = LineSegment2D(
			self._ArcPoint(self._startAngle),
			self._ArcPoint(self._startAngle + self._sweepAngle),
			copyPoints=False
		)
		self._AddDerivedElement(self._CHORD, chord)

		return chord

	def _ArcPoint(self, angle: float) -> Point2D[float]:
		"""
		Compute the point of the arc's ellipse at a parametric angle.

		:param angle: The parametric angle in degrees, relative to the first axis.
		:returns:     A new 2D-point without owner.
		"""
		return EllipticalArcSegment2D._EllipsePoint(
			self._center,
			self._axisDirection,
			self._firstRadius,
			self._secondRadius,
			angle
		)

	def _ArcExtremePoints(
		self,
		center:     Point2D[Coordinate],
		direction:  Vector2D[float],
		startAngle: float
	) -> list[Point2D[float]]:
		"""
		Compute the points, which bound an arc of this shape's radii and sweep angle.

		These are the arc's start and end point, and each point of the ellipse with the smallest or largest x- or
		y-coordinate, which the arc passes, computed like an elliptical arc segment's.

		:param center:     Center of the ellipse.
		:param direction:  Unit direction of the ellipse's first axis.
		:param startAngle: Parametric angle of the arc's start point in degrees.
		:returns:          A list of new 2D-points without owner.
		"""
		firstRadius =  self._firstRadius
		secondRadius = self._secondRadius
		sweepAngle =   self._sweepAngle
		return [
			EllipticalArcSegment2D._EllipsePoint(center, direction, firstRadius, secondRadius, startAngle),
			EllipticalArcSegment2D._EllipsePoint(center, direction, firstRadius, secondRadius, startAngle + sweepAngle),
			*EllipticalArcSegment2D._ExtremePoints(center, direction, firstRadius, secondRadius, startAngle, sweepAngle)
		]

	def _Move(self, offset: BaseVector2D[Coordinate]) -> None:
		"""
		Move the shape by moving its center and its derived elements (inplace).

		:param offset: The 2D-vector or 2D-offset to move by.
		"""
		super()._Move(offset)
		self._MoveDerivedElements(offset)

	def _MirrorX(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the shape at a vertical axis by mirroring its center, its direction, its angles and its derived elements
		(inplace).

		The parametric angles are mirrored at the first axis, or at the second axis, if the mirrored direction is reversed.

		:param twiceAxis: Twice the x-coordinate of the axis.
		"""
		super()._MirrorX(twiceAxis)
		direction = self._axisDirection
		self._MirrorAngles(90 if self._StoreDirection(-direction._xOffset, direction._yOffset) else 0)
		self._MirrorDerivedElementsX(twiceAxis)

	def _MirrorY(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the shape at a horizontal axis by mirroring its center, its direction, its angles and its derived elements
		(inplace).

		The parametric angles are mirrored at the first axis, or at the second axis, if the mirrored direction is reversed.

		:param twiceAxis: Twice the y-coordinate of the axis.
		"""
		super()._MirrorY(twiceAxis)
		direction = self._axisDirection
		self._MirrorAngles(90 if self._StoreDirection(direction._xOffset, -direction._yOffset) else 0)
		self._MirrorDerivedElementsY(twiceAxis)

	def _MirrorAt(self, normal: Vector2D[float], distance: float) -> None:
		"""
		Mirror the shape at a line by mirroring its center, its direction, its angles and its derived elements (inplace).

		The direction ``d`` becomes ``d - 2 * (nx * dx + ny * dy) * n``. The parametric angles are mirrored at the first
		axis, or at the second axis, if the mirrored direction is reversed.

		:param normal:   The normal of the line, of length 1.
		:param distance: The signed distance of the line from the frame's origin.
		"""
		super()._MirrorAt(normal, distance)
		direction =  self._axisDirection
		factor =     2 * normal.ScalarProduct(direction)
		isReversed = self._StoreDirection(
			direction._xOffset - factor * normal._xOffset,
			direction._yOffset - factor * normal._yOffset
		)
		self._MirrorAngles(90 if isReversed else 0)
		self._MirrorDerivedElementsAt(normal, distance)

	def _Rotate(self, angle: float) -> None:
		"""
		Rotate the shape about its frame's origin by rotating its center, its direction, its ports and its derived elements
		(inplace).

		The parametric angles stay, unless the rotated direction is reversed: then they turn by 180 degrees.

		:param angle: The angle in degrees, counterclockwise with the y-axis up.
		"""
		super()._Rotate(angle)
		direction = self._axisDirection._Rotated(*toSineAndCosine(angle))
		if self._StoreDirection(direction._xOffset, direction._yOffset):
			self._RotateAngles(180)

		self._RotateDerivedElements(angle)

	def __repr__(self) -> str:
		"""
		Returns the shape's string representation.

		The axis direction is given, if it isn't the default direction ``(1, 0)``.

		:returns: The string representation of the shape.
		"""
		arguments = (
			f"{self._center}, {self._firstRadius}, {self._secondRadius}, {self.StartAngle!r}, {self.SweepAngle!r}"
		)
		direction = self._axisDirection
		if direction._xOffset == 1 and direction._yOffset == 0:
			return f"{self.__class__.__name__}({arguments})"

		return f"{self.__class__.__name__}({arguments}, axisDirection={direction})"

	def __str__(self) -> str:
		"""
		Returns the shape's string equivalent.

		:returns: The string equivalent of the shape.
		"""
		return (
			f"({self._center}, r1={self._firstRadius}, r2={self._secondRadius}, start={self.StartAngle}, "
			f"sweep={self.SweepAngle}, axisDirection={self._axisDirection})"
		)


@export
class EllipticalSector(EllipticalArcGeometry2D[Coordinate], Generic[Coordinate]):
	"""
	An elliptical sector is the part of an ellipse between two lines from its center and the arc connecting their ends.

	Its outline runs from the :attr:`~EllipticalGeometry2D.Center` along the first line, along the arc counterclockwise
	and back along the second line. Its centroid is a derived point (:class:`DerivedElementsMixin`), like the arc and the
	chord.
	"""
	_CENTROID: ClassVar[int] = 2  #: Index of the centroid.

	def __init__(
		self,
		center:        Point2D[Coordinate],
		firstRadius:   Coordinate,
		secondRadius:  Coordinate,
		startAngle:    Angle,
		sweepAngle:    Angle,
		*,
		axisDirection: Nullable[BaseVector2D[Coordinate]] = None,
		copyPoints:    bool = True,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes an elliptical sector by its center, its radii, its parametric angles and the direction of its first
		axis.

		The sector owns its center. A referenced center (``copyPoints=False``) must not be owned by another element.

		:param center:               Center point of the sector's ellipse.
		:param firstRadius:          Radius of the ellipse along its first axis.
		:param secondRadius:         Radius of the ellipse along its second axis.
		:param startAngle:           Parametric angle of the arc's start point, relative to the first axis.
		:param sweepAngle:           Parametric angle the arc sweeps counterclockwise.
		:param axisDirection:        Optional, direction of the first axis. Default: ``None``, the direction ``(1, 0)``.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param labels:               Optional, labels of the sector. Default: ``None``, no labels.
		:param ports:                Optional, ports of the sector. Default: ``None``, no ports.
		:param value:                Optional, value of the sector. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the sector is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'firstRadius' is None.
		:raises TypeError:           If parameter 'firstRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'firstRadius' isn't positive.
		:raises ValueError:          If parameter 'secondRadius' is None.
		:raises TypeError:           If parameter 'secondRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'secondRadius' isn't positive.
		:raises ValueError:          If parameter 'startAngle' is None.
		:raises TypeError:           If parameter 'startAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is None.
		:raises TypeError:           If parameter 'sweepAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.
		:raises TypeError:           If parameter 'axisDirection' is not of type
		                             :class:`~pyTooling.Cartesian2D.BaseVector2D`.
		:raises ValueError:          If parameter 'axisDirection' is a zero vector. |br|
		                             An ellipse needs a direction of its first axis.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			center,
			firstRadius,
			secondRadius,
			startAngle,
			sweepAngle,
			axisDirection=axisDirection,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=parent
		)

		self._center._SetOwner(self)

		self.Parent = parent

	@readonly
	def Area(self) -> float:
		"""
		Read-only property to return the sector's area, the product of the radii times half the sweep angle in radians.

		:returns: Area of the sector.
		"""
		return self._firstRadius * self._secondRadius * radians(self._sweepAngle) / 2

	@readonly
	def Perimeter(self) -> float:
		"""
		Read-only property to return the sector's perimeter, the length of the arc plus both lines from the center.

		The arc's length is computed numerically (:attr:`~EllipticalArcGeometry2D.ArcLength`).

		:returns: Perimeter of the sector.
		"""
		center = self._center
		start =  self._ArcPoint(self._startAngle)
		end =    self._ArcPoint(self._startAngle + self._sweepAngle)
		return (
			self.ArcLength +
			sqrt((start._x - center._x) ** 2 + (start._y - center._y) ** 2) +
			sqrt((end._x - center._x) ** 2 + (end._y - center._y) ** 2)
		)

	@readonly
	def Centroid(self) -> DerivedPoint2D[float]:
		"""
		Read-only property to return the centroid, the center of mass of the area enclosed by the sector.

		The sector is the image of a circular sector of radius 1 and the same angles under the map onto the ellipse, which
		keeps centroids. So the centroid is the arc's point at the parametric angle of the bisector, scaled by
		``4 * sin(a / 2) / (3 * a)`` towards the center, with the sweep angle ``a`` in radians.

		The centroid is a derived point (:class:`~pyTooling.Cartesian2D.DerivedPoint2D`): created on the first access and
		kept, later accesses return the same point, which moves, mirrors and rotates with the sector. Changed on its own,
		it disconnects, and the next access creates a new one.

		:returns: A point without owner.
		"""
		if (centroid := self._GetDerivedElement(self._CENTROID)) is not None:
			return centroid

		halfSine, _ = toSineAndCosine(self._sweepAngle / 2)
		factor =      4 * halfSine / (3 * radians(self._sweepAngle))
		center =      self._center
		bisector =    self._ArcPoint(self._startAngle + self._sweepAngle / 2)
		centroid =    DerivedPoint2D(
			center._x + factor * (bisector._x - center._x),
			center._y + factor * (bisector._y - center._y)
		)
		self._AddDerivedElement(self._CENTROID, centroid)

		return centroid

	@readonly
	def BoundingBox(self) -> BoundingBox2D[float]:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing the sector.

		The box encloses the center, the arc's end points and each point of the ellipse with the smallest or largest x- or
		y-coordinate, which the arc passes.

		:returns: A new bounding box.
		"""
		center = self._center
		return BoundingBox2D.FromPoints((center, *self._ArcExtremePoints(center, self._axisDirection, self._startAngle)))

	def _RotatedBoundingBox(self, sine: float, cosine: float) -> BoundingBox2D[float]:
		"""
		Compute the smallest axis-aligned bounding box enclosing the sector rotated about its frame's origin.

		The rotated sector has the rotated center and direction, and the same radii and parametric angles.

		:param sine:   Sine of the angle, counterclockwise with the y-axis up.
		:param cosine: Cosine of the angle.
		:returns:      A new bounding box, in the sector's frame.
		"""
		center = self._center._Rotated(sine, cosine)
		return BoundingBox2D.FromPoints(
			(center, *self._ArcExtremePoints(center, self._axisDirection._Rotated(sine, cosine), self._startAngle))
		)

	@readonly
	def Outline(self) -> Path[Coordinate]:
		"""
		Read-only property to return a closed path of the first line, the elliptical arc and the second line, tracing the
		sector's outline.

		The path starts at the :attr:`~EllipticalGeometry2D.Center` and runs counterclockwise (y-axis up): along the first
		line to the arc's start point, along the arc to its end point, and along the second line back to the center.

		:returns: A new closed geometric path without parent, ports and values.
		"""
		center = self._center
		start =  self._ArcPoint(self._startAngle)
		end =    self._ArcPoint(self._startAngle + self._sweepAngle)
		return Path(
			(
				LineSegment2D(center, start),
				EllipticalArcSegment2D(
					start,
					end,
					center,
					self._firstRadius,
					self._secondRadius,
					axisDirection=self._axisDirection
				),
				LineSegment2D(end, center)
			),
			closed=True
		)


@export
class EllipticalSegment(EllipticalArcGeometry2D[Coordinate], Generic[Coordinate]):
	"""
	An elliptical segment is the part of an ellipse between a chord and the arc connecting the chord's end points.

	Its outline runs along the arc counterclockwise and back along the chord. The :attr:`~EllipticalGeometry2D.Center` is
	the center of the arc's ellipse. Its centroid is a derived point (:class:`DerivedElementsMixin`), like the arc and the
	chord.
	"""
	_CENTROID: ClassVar[int] = 2  #: Index of the centroid.

	def __init__(
		self,
		center:        Point2D[Coordinate],
		firstRadius:   Coordinate,
		secondRadius:  Coordinate,
		startAngle:    Angle,
		sweepAngle:    Angle,
		*,
		axisDirection: Nullable[BaseVector2D[Coordinate]] = None,
		copyPoints:    bool = True,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes an elliptical segment by the center and the radii of its ellipse, its parametric angles and the
		direction of its first axis.

		The segment owns the center of its ellipse. A referenced center (``copyPoints=False``) must not be owned by another
		element.

		:param center:               Center point of the segment's ellipse.
		:param firstRadius:          Radius of the ellipse along its first axis.
		:param secondRadius:         Radius of the ellipse along its second axis.
		:param startAngle:           Parametric angle of the arc's start point, relative to the first axis.
		:param sweepAngle:           Parametric angle the arc sweeps counterclockwise.
		:param axisDirection:        Optional, direction of the first axis. Default: ``None``, the direction ``(1, 0)``.
		:param copyPoints:           Optional, if ``True``, the given center is copied instead of referenced. Default:
		                             ``True``.
		:param labels:               Optional, labels of the segment. Default: ``None``, no labels.
		:param ports:                Optional, ports of the segment. Default: ``None``, no ports.
		:param value:                Optional, value of the segment. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the segment is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'center' is None.
		:raises TypeError:           If parameter 'center' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:   If parameter 'center' is owned by another element, while 'copyPoints' is ``False``.
		                             |br|
		                             Use ``copyPoints=True`` to copy the point.
		:raises ValueError:          If parameter 'firstRadius' is None.
		:raises TypeError:           If parameter 'firstRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'firstRadius' isn't positive.
		:raises ValueError:          If parameter 'secondRadius' is None.
		:raises TypeError:           If parameter 'secondRadius' is not of type :class:`float` or :class:`int`.
		:raises ValueError:          If parameter 'secondRadius' isn't positive.
		:raises ValueError:          If parameter 'startAngle' is None.
		:raises TypeError:           If parameter 'startAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is None.
		:raises TypeError:           If parameter 'sweepAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.
		:raises TypeError:           If parameter 'axisDirection' is not of type
		                             :class:`~pyTooling.Cartesian2D.BaseVector2D`.
		:raises ValueError:          If parameter 'axisDirection' is a zero vector. |br|
		                             An ellipse needs a direction of its first axis.
		:raises ValueError:          If parameter 'copyPoints' is None.
		:raises TypeError:           If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(
			center,
			firstRadius,
			secondRadius,
			startAngle,
			sweepAngle,
			axisDirection=axisDirection,
			copyPoints=copyPoints,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=parent
		)

		self._center._SetOwner(self)

		self.Parent = parent

	@classmethod
	def FromEllipse(
		cls,
		ellipse:       Ellipse[Coordinate],
		startAngle:    Angle,
		sweepAngle:    Angle,
		*,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> Self:
		"""
		Create the elliptical segment of an ellipse between the parametric angles of its arc.

		The segment's ellipse has the ellipse's center, radii and direction of the first axis. Only the coordinates are
		used: the segment owns a copy of the ellipse's center.

		:param ellipse:              The ellipse the segment is cut off.
		:param startAngle:           Parametric angle of the arc's start point, relative to the ellipse's first axis.
		:param sweepAngle:           Parametric angle the arc sweeps counterclockwise.
		:param labels:               Optional, labels of the segment. Default: ``None``, no labels.
		:param ports:                Optional, ports of the segment. Default: ``None``, no ports.
		:param value:                Optional, value of the segment. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the segment is added to. Default: ``None``, no parent.
		:returns:                    A new elliptical segment.
		:raises ValueError:          If parameter 'ellipse' is None.
		:raises TypeError:           If parameter 'ellipse' is not of type :class:`Ellipse`.
		:raises ValueError:          If parameter 'startAngle' is None.
		:raises TypeError:           If parameter 'startAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is None.
		:raises TypeError:           If parameter 'sweepAngle' is not of type :class:`~pyTooling.Cartesian2D.Angle`.
		:raises ValueError:          If parameter 'sweepAngle' is out of range 0..360 degrees, both excluded.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		if ellipse is None:
			raise ValueError("Parameter 'ellipse' is None.")
		elif not isinstance(ellipse, Ellipse):
			ex = TypeError("Parameter 'ellipse' is not of type 'Ellipse'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(ellipse)}'.")
			raise ex

		return cls(
			ellipse._center,
			ellipse._firstRadius,
			ellipse._secondRadius,
			startAngle,
			sweepAngle,
			axisDirection=ellipse._axisDirection,
			labels=labels,
			ports=ports,
			value=value,
			keyValuePairs=keyValuePairs,
			parent=parent
		)

	@readonly
	def Area(self) -> float:
		"""
		Read-only property to return the segment's area.

		It is ``a * b * (w - sin(w)) / 2``, with the radii ``a`` and ``b`` and the sweep angle ``w`` in radians: the
		elliptical sector's area minus the triangle's of the center and the chord, plus it above 180 degrees.

		:returns: Area of the segment.
		"""
		sine, _ = toSineAndCosine(self._sweepAngle)
		return self._firstRadius * self._secondRadius * (radians(self._sweepAngle) - sine) / 2

	@readonly
	def Perimeter(self) -> float:
		"""
		Read-only property to return the segment's perimeter, the length of the arc plus the chord's.

		The arc's length is computed numerically (:attr:`~EllipticalArcGeometry2D.ArcLength`).

		:returns: Perimeter of the segment.
		"""
		start = self._ArcPoint(self._startAngle)
		end =   self._ArcPoint(self._startAngle + self._sweepAngle)
		return self.ArcLength + sqrt((end._x - start._x) ** 2 + (end._y - start._y) ** 2)

	@readonly
	def Centroid(self) -> DerivedPoint2D[float]:
		"""
		Read-only property to return the centroid, the center of mass of the area enclosed by the segment.

		The segment is the image of a circular segment of radius 1 and the same angles under the map onto the ellipse,
		which keeps centroids. So the centroid is the arc's point at the parametric angle of the bisector, scaled by
		``4 * sin(a / 2) ** 3 / (3 * (a - sin(a)))`` towards the center, with the sweep angle ``a`` in radians.

		The centroid is a derived point (:class:`~pyTooling.Cartesian2D.DerivedPoint2D`): created on the first access and
		kept, later accesses return the same point, which moves, mirrors and rotates with the segment. Changed on its own,
		it disconnects, and the next access creates a new one.

		:returns: A point without owner.
		"""
		if (centroid := self._GetDerivedElement(self._CENTROID)) is not None:
			return centroid

		halfSine, _ = toSineAndCosine(self._sweepAngle / 2)
		fullSine, _ = toSineAndCosine(self._sweepAngle)
		factor =      4 * halfSine ** 3 / (3 * (radians(self._sweepAngle) - fullSine))
		center =      self._center
		bisector =    self._ArcPoint(self._startAngle + self._sweepAngle / 2)
		centroid =    DerivedPoint2D(
			center._x + factor * (bisector._x - center._x),
			center._y + factor * (bisector._y - center._y)
		)
		self._AddDerivedElement(self._CENTROID, centroid)

		return centroid

	@readonly
	def BoundingBox(self) -> BoundingBox2D[float]:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing the segment.

		The box encloses the arc's end points, which the chord connects, and each point of the ellipse with the smallest or
		largest x- or y-coordinate, which the arc passes.

		:returns: A new bounding box.
		"""
		return BoundingBox2D.FromPoints(self._ArcExtremePoints(self._center, self._axisDirection, self._startAngle))

	def _RotatedBoundingBox(self, sine: float, cosine: float) -> BoundingBox2D[float]:
		"""
		Compute the smallest axis-aligned bounding box enclosing the segment rotated about its frame's origin.

		The rotated segment has the rotated center and direction, and the same radii and parametric angles.

		:param sine:   Sine of the angle, counterclockwise with the y-axis up.
		:param cosine: Cosine of the angle.
		:returns:      A new bounding box, in the segment's frame.
		"""
		return BoundingBox2D.FromPoints(self._ArcExtremePoints(
			self._center._Rotated(sine, cosine),
			self._axisDirection._Rotated(sine, cosine),
			self._startAngle
		))

	@readonly
	def Outline(self) -> Path[Coordinate]:
		"""
		Read-only property to return a closed path of the elliptical arc and the chord, tracing the segment's outline.

		The path starts at the arc's start point and runs counterclockwise (y-axis up): along the arc to its end point and
		back along the chord.

		:returns: A new closed geometric path without parent, ports and values.
		"""
		start = self._ArcPoint(self._startAngle)
		end =   self._ArcPoint(self._startAngle + self._sweepAngle)
		return Path(
			(
				EllipticalArcSegment2D(
					start,
					end,
					self._center,
					self._firstRadius,
					self._secondRadius,
					axisDirection=self._axisDirection
				),
				LineSegment2D(end, start)
			),
			closed=True
		)


@export
class Path(Shape[Coordinate], Generic[Coordinate]):
	"""
	A path is a chain of connected segments: line segments, circular and elliptical arcs and Bezier curves.

	Each segment starts at the end point of the previous segment, and both share that point (joint). A closed path ends at
	the start point of its first segment.
	"""

	_points:   tuple[Point2D[Coordinate], ...]    #: A tuple of 2D-points describing the joints of the path's segments.
	_segments: tuple[Segment2D[Coordinate], ...]  #: A tuple of 2D segments describing the path's edges.
	_closed:   bool                               #: ``True``, if the path ends at the start point of its first segment.

	def __init__(
		self,
		segments:      Iterable[Segment2D[Coordinate]],
		*,
		closed:        bool = False,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a path from its segments.

		The path copies the segments as its edges: consecutive edges share a joint, and the path owns all their points.
		An edge references the segment's value and holds a shallow copy of its key-value-pairs. The given segments stay
		as they are.

		:param segments:             Segments of the path, in drawing order.
		:param closed:               Optional, if ``True``, the last segment ends at the start point of the first segment.
		                             Default: ``False``.
		:param labels:               Optional, labels of the path. Default: ``None``, no labels.
		:param ports:                Optional, ports of the path. Default: ``None``, no ports.
		:param value:                Optional, value of the path. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas the path is added to. Default: ``None``, no parent.
		:raises ValueError:          If parameter 'segments' is None.
		:raises TypeError:           If parameter 'segments' is not iterable.
		:raises ValueError:          If an element of parameter 'segments' is None.
		:raises TypeError:           If an element of parameter 'segments' is not of type
		                             :class:`~pyTooling.Cartesian2D.Segment2D`.
		:raises TypeError:           If an element of parameter 'segments' can't be an edge of a path, like a drawable
		                             segment.
		                             |br|
		                             Build the path from geometric segments and draw it as a
		                             :class:`~pyTooling.Cartesian2D.Drawing.Path`.
		:raises ValueError:          If an element of parameter 'segments' doesn't start at the end point of the previous
		                             element.
		:raises ValueError:          If parameter 'segments' is empty.
		:raises ValueError:          If parameter 'closed' is None.
		:raises TypeError:           If parameter 'closed' is not of type :class:`bool`.
		:raises ValueError:          If parameter 'closed' is ``True``, while the last segment doesn't end at the start
		                             point of the first segment.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D` or
		                             :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		super().__init__(labels=labels, ports=ports, value=value, keyValuePairs=keyValuePairs, parent=parent)

		if segments is None:
			raise ValueError("Parameter 'segments' is None.")
		elif isinstance(segments, Element2D):
			ex = TypeError("Parameter 'segments' is a single element, not an iterable of elements.")
			ex.add_note(f"Got type '{getFullyQualifiedName(segments)}'.")
			raise ex
		elif not isinstance(segments, Iterable):
			ex = TypeError("Parameter 'segments' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(segments)}'.")
			raise ex

		segmentList = []
		for segment in segments:
			if segment is None:
				raise ValueError("An element of parameter 'segments' is None.")
			elif not isinstance(segment, Segment2D):
				ex = TypeError("An element of parameter 'segments' is not of type 'Segment2D'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(segment)}'.")
				raise ex
			elif not issubclass(self.__class__, segment._PARENT_TYPE):
				ex = TypeError("An element of parameter 'segments' can't be an edge of a path.")
				ex.add_note(f"Got type '{getFullyQualifiedName(segment)}'.")
				ex.add_note("Build the path from geometric segments and draw it as a Drawing.Path.")
				raise ex
			elif len(segmentList) > 0 and (
				segment._start._x != (previousEnd := segmentList[-1]._end)._x or segment._start._y != previousEnd._y
			):
				ex = ValueError("An element of parameter 'segments' doesn't start at the end point of the previous element.")
				ex.add_note(f"Got end point {previousEnd} and start point {segment._start}.")
				raise ex

			segmentList.append(segment)

		if len(segmentList) == 0:
			raise ValueError("Parameter 'segments' is empty.")

		if closed is None:
			raise ValueError("Parameter 'closed' is None.")
		elif not isinstance(closed, bool):
			ex = TypeError("Parameter 'closed' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(closed)}'.")
			raise ex
		elif closed and (
			(firstStart := segmentList[0]._start)._x != (lastEnd := segmentList[-1]._end)._x or firstStart._y != lastEnd._y
		):
			ex = ValueError("Parameter 'closed' is True, while the last segment doesn't end at the first segment's start.")
			ex.add_note(f"Got start point {firstStart} and end point {lastEnd}.")
			raise ex

		pointList = [segmentList[0]._start.Copy()]
		for segment in segmentList[:-1]:
			pointList.append(segment._end.Copy())

		if not closed:
			pointList.append(segmentList[-1]._end.Copy())

		self._points = joints = tuple(pointList)
		for joint in joints:
			joint._parent = self

		self._closed =   closed
		self._segments = tuple(
			segment._CopyAsEdge(start, end, self)
			for segment, start, end in zip(segmentList, joints, (*joints[1:], joints[0]))
		)

		self.Parent = parent

	@readonly
	def Points(self) -> tuple[Point2D[Coordinate], ...]:
		"""
		Read-only property to access the joints of the path's segments (:attr:`_points`).

		:returns: A tuple containing the joints, from the start point of the first segment to the end point of the last one.
		          A closed path lists its start point once.
		"""
		return self._points

	@readonly
	def Segments(self) -> tuple[Segment2D[Coordinate], ...]:
		"""
		Read-only property to access the path's edges (:attr:`_segments`).

		:returns: A tuple containing the edges, in drawing order.
		"""
		return self._segments

	@readonly
	def IsClosed(self) -> bool:
		"""
		Read-only property to access, if the path ends at the start point of its first segment (:attr:`_closed`).

		:returns: ``True``, if the path is closed.
		"""
		return self._closed

	@readonly
	def Length(self) -> float:
		"""
		Read-only property to return the length of the path, the sum of its segments' lengths.

		The length of an elliptical arc or a Bezier curve is computed numerically
		(:attr:`~pyTooling.Cartesian2D.EllipticalArcSegment2D.Length`,
		:attr:`~pyTooling.Cartesian2D.BezierSegment2D.Length`).

		:returns: Length of the path.
		"""
		return sum(self._SegmentLengths())

	@readonly
	def SignedArea(self) -> float:
		"""
		Read-only property to return the area enclosed by the closed path, signed by the path's orientation.

		The area is positive, if the path runs counterclockwise with the y-axis pointing up, and negative, if it runs
		clockwise. With the y-axis pointing down, like in :term:`SVG`, the orientation appears mirrored: a positive area
		runs clockwise there. A self-crossing path adds the areas of its loops, each signed by the loop's orientation.

		:returns:                      The signed area.
		:raises InvalidOperationError: If the path is open. |br|
		                               An open path encloses no area.
		"""
		if not self._closed:
			ex = InvalidOperationError(f"{self.__class__.__name__} is open.")
			ex.add_note("An open path encloses no area.")
			raise ex

		return self._SignedArea()

	@readonly
	def BoundingBox(self) -> BoundingBox2D[Coordinate]:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing the path.

		The box is the union of the segments' bounding boxes, so it encloses curves bulging past their end points.

		:returns: A new bounding box.
		"""
		box = self._segments[0].BoundingBox
		for segment in self._segments[1:]:
			box |= segment.BoundingBox

		return box

	def _RotatedBoundingBox(self, sine: float, cosine: float) -> BoundingBox2D[float]:
		"""
		Compute the smallest axis-aligned bounding box enclosing the path rotated about its frame's origin.

		The box is the union of the rotated segments' bounding boxes.

		:param sine:   Sine of the angle, counterclockwise with the y-axis up.
		:param cosine: Cosine of the angle.
		:returns:      A new bounding box, in the path's frame.
		"""
		box = self._segments[0]._RotatedBoundingBox(sine, cosine)
		for segment in self._segments[1:]:
			box |= segment._RotatedBoundingBox(sine, cosine)

		return box

	@readonly
	def Outline(self) -> Path[Coordinate]:
		"""
		Read-only property to return a geometric copy of the path, which traces its outline.

		The copy is open or closed like the path, and starts at its start point. Its edges are geometric copies of the
		path's edges, without their values and key-value-pairs.

		:returns: A new geometric path without parent, ports and values.
		"""
		outline = Path(self._segments, closed=self._closed)
		for edge in outline._segments:
			edge._value = None
			edge._dict.clear()

		return outline

	def PointAtFraction(self, fraction: Union[int, float]) -> Point2D[float]:
		"""
		Compute the point of the path at a fraction of its length.

		The path starts at fraction ``0`` and ends at fraction ``1``. The length of a line segment or a circular arc is
		exact, the length of an elliptical arc or a Bezier curve is computed numerically
		(:attr:`~pyTooling.Cartesian2D.EllipticalArcSegment2D.Length`,
		:attr:`~pyTooling.Cartesian2D.BezierSegment2D.Length`). The parametric angle or the curve parameter at a distance
		along an elliptical arc or a Bezier curve is found by Newton's method: the distance to the point differs from the
		exact one by less than ``1e-9`` of the segment's length.

		:param fraction:               Position on the path, as a fraction of its length from 0 to 1.
		:returns:                      A new 2D-point without owner.
		:raises ValueError:            If parameter 'fraction' is None.
		:raises TypeError:             If parameter 'fraction' is not of type :class:`float` or :class:`int`.
		:raises ValueError:            If parameter 'fraction' is out of range 0..1.
		:raises InvalidOperationError: If the path has no length.
		"""
		if fraction is None:
			raise ValueError("Parameter 'fraction' is None.")
		elif not isinstance(fraction, (int, float)):
			ex = TypeError("Parameter 'fraction' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fraction)}'.")
			raise ex
		elif not 0 <= fraction <= 1:
			ex = ValueError("Parameter 'fraction' is out of range 0..1.")
			ex.add_note(f"Got value '{fraction}'.")
			raise ex

		lengths = self._SegmentLengths()
		if (length := sum(lengths)) == 0:
			ex = InvalidOperationError(f"{self.__class__.__name__} has no length.")
			ex.add_note(f"Got {self!r}.")
			raise ex

		point, _ = self._PointAndDirectionAt(fraction * length, lengths)
		return point

	def DirectionAtFraction(self, fraction: Union[int, float]) -> Vector2D[float]:
		"""
		Compute the direction of the path at a fraction of its length, the unit tangent pointing along the path.

		At a joint, it is the direction of the segment starting there; at fraction ``1``, the direction of the last segment.
		The position on an elliptical arc or a Bezier curve is found as described for :meth:`PointAtFraction`.

		:param fraction:               Position on the path, as a fraction of its length from 0 to 1.
		:returns:                      A new 2D-vector of length 1.
		:raises ValueError:            If parameter 'fraction' is None.
		:raises TypeError:             If parameter 'fraction' is not of type :class:`float` or :class:`int`.
		:raises ValueError:            If parameter 'fraction' is out of range 0..1.
		:raises InvalidOperationError: If the path has no length.
		"""
		if fraction is None:
			raise ValueError("Parameter 'fraction' is None.")
		elif not isinstance(fraction, (int, float)):
			ex = TypeError("Parameter 'fraction' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fraction)}'.")
			raise ex
		elif not 0 <= fraction <= 1:
			ex = ValueError("Parameter 'fraction' is out of range 0..1.")
			ex.add_note(f"Got value '{fraction}'.")
			raise ex

		lengths = self._SegmentLengths()
		if (length := sum(lengths)) == 0:
			ex = InvalidOperationError(f"{self.__class__.__name__} has no length.")
			ex.add_note(f"Got {self!r}.")
			raise ex

		_, direction = self._PointAndDirectionAt(fraction * length, lengths)
		return direction

	def NormalAtFraction(self, fraction: Union[int, float]) -> Vector2D[float]:
		"""
		Compute the normal of the path at a fraction of its length, the unit vector perpendicular to the path's direction.

		On a closed path, the normal points outwards, away from the enclosed area, whichever way the path runs: the sign of
		the :attr:`SignedArea` decides. On a self-crossing path, it points away from the loops with the larger area; on a
		closed path enclosing no area, it is the normal of an open path. On an open path, the normal points to the right
		side, seen in the path's direction: the :meth:`DirectionAtFraction` turned by -90 degrees (clockwise, y-axis up).

		:param fraction:               Position on the path, as a fraction of its length from 0 to 1.
		:returns:                      A new 2D-vector of length 1.
		:raises ValueError:            If parameter 'fraction' is None.
		:raises TypeError:             If parameter 'fraction' is not of type :class:`float` or :class:`int`.
		:raises ValueError:            If parameter 'fraction' is out of range 0..1.
		:raises InvalidOperationError: If the path has no length.
		"""
		if fraction is None:
			raise ValueError("Parameter 'fraction' is None.")
		elif not isinstance(fraction, (int, float)):
			ex = TypeError("Parameter 'fraction' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fraction)}'.")
			raise ex
		elif not 0 <= fraction <= 1:
			ex = ValueError("Parameter 'fraction' is out of range 0..1.")
			ex.add_note(f"Got value '{fraction}'.")
			raise ex

		lengths = self._SegmentLengths()
		if (length := sum(lengths)) == 0:
			ex = InvalidOperationError(f"{self.__class__.__name__} has no length.")
			ex.add_note(f"Got {self!r}.")
			raise ex

		_, direction = self._PointAndDirectionAt(fraction * length, lengths)
		return self._NormalOf(direction)

	def _OpenSegments(self) -> tuple[Segment2D[Coordinate], ...]:
		"""
		Return the segments of the line, whose ends can have a marker.

		:returns: A tuple containing the segments, in drawing order; it is empty for a closed path, which has no ends.
		"""
		return () if self._closed else self._segments

	def _SegmentLengths(self) -> tuple[float, ...]:
		"""
		Compute the lengths of the path's segments, numerically for an elliptical arc or a Bezier curve.

		:returns: A tuple containing the segments' lengths, in drawing order.
		"""
		return tuple(segment.Length for segment in self._segments)

	def _NormalOf(self, direction: Vector2D[float]) -> Vector2D[float]:
		"""
		Compute the normal to a direction of the path: outwards on a closed path, on the right side on an open one.

		:param direction: A unit tangent of the path.
		:returns:         A new 2D-vector of length 1.
		"""
		if self._closed and self._SignedArea() < 0:
			return Vector2D(-direction._yOffset + 0, direction._xOffset + 0)
		else:
			return Vector2D(direction._yOffset + 0, -direction._xOffset + 0)

	def _PointAndDirectionAt(
		self,
		distance: float,
		lengths:  tuple[float, ...]
	) -> tuple[Point2D[float], Vector2D[float]]:
		"""
		Compute the point and the unit tangent of the path at a distance from its start point.

		The segment holding the point is the one the distance ends in; at a joint, the segment starting there. A distance
		at the path's end selects the last segment having a length.

		:param distance: The distance along the path from its start point, from 0 to the path's length.
		:param lengths:  The lengths of the path's segments, as computed by :meth:`_SegmentLengths`.
		:returns:        A 2-tuple consisting of:

		                 * The new point.
		                 * The unit tangent at that point, a new 2D-vector of length 1, pointing along the path.
		"""
		for index, length in enumerate(lengths):
			if distance < length:
				break

			distance -= length
		else:
			index =    max(position for position, segmentLength in enumerate(lengths) if segmentLength > 0)
			length =   lengths[index]
			distance = length

		return self._segments[index]._PointAndDirectionAt(distance, length)

	def _SignedArea(self) -> float:
		"""
		Compute the area enclosed by the closed path, positive if it runs counterclockwise (y-axis up).

		Each segment adds the integral of ``(x * dy - y * dx) / 2`` along it: exact for line segments and circular arcs,
		exact for an elliptical arc as ``(c x (e - s) + a * b * w) / 2`` for its center ``c``, end points ``s`` and ``e``,
		radii ``a`` and ``b`` and sweep angle ``w`` in radians, and exact by Gauss-Legendre quadrature for the polynomials
		of a Bezier curve.

		:returns: The signed area.
		"""
		twiceArea = 0.0
		for segment in self._segments:
			start = segment._start
			end =   segment._end
			if isinstance(segment, BezierSegment2D):
				for node, weight in segment._GAUSS_LEGENDRE:
					point = segment._PointAt((node + 1) / 2)
					x, y =  segment._DerivativeAt((node + 1) / 2)
					twiceArea += weight / 2 * (point._x * y - point._y * x)
			elif isinstance(segment, EllipticalArcSegment2D):
				center =        segment._center
				_, sweepAngle = segment._Angles()
				twiceArea += (
					center._x * (end._y - start._y) - center._y * (end._x - start._x) +
					segment._firstRadius * segment._secondRadius * radians(sweepAngle)
				)
			else:
				twiceArea += start._x * end._y - end._x * start._y
				if isinstance(segment, ArcSegment2D):
					sweepAngle = segment.SweepAngle
					twiceArea += segment.Radius ** 2 * (sweepAngle - sin(sweepAngle))

		return twiceArea / 2

	def AppendSegment(self, segment: Segment2D[Coordinate]) -> None:
		"""
		Append a segment at the end of the path.

		The segment must start at the path's end point. The path copies it as an edge, which starts at the path's last
		joint; the copy's end point becomes the path's new end point. Like the initializer, the edge references the
		segment's value and holds a shallow copy of its key-value-pairs. The given segment stays as it is.

		:param segment:                The segment to append.
		:raises ValueError:            If parameter 'segment' is None.
		:raises TypeError:             If parameter 'segment' is not of type :class:`~pyTooling.Cartesian2D.Segment2D`.
		:raises TypeError:             If parameter 'segment' can't be an edge of a path, like a drawable segment. |br|
		                               Build the path from geometric segments and draw it as a
		                               :class:`~pyTooling.Cartesian2D.Drawing.Path`.
		:raises ValueError:            If parameter 'segment' doesn't start at the end point of the path.
		:raises InvalidOperationError: If the path is closed. |br|
		                               A closed path doesn't get opened by appending a segment.
		"""
		if segment is None:
			raise ValueError("Parameter 'segment' is None.")
		elif not isinstance(segment, Segment2D):
			ex = TypeError("Parameter 'segment' is not of type 'Segment2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(segment)}'.")
			raise ex
		elif not issubclass(self.__class__, segment._PARENT_TYPE):
			ex = TypeError("Parameter 'segment' can't be an edge of a path.")
			ex.add_note(f"Got type '{getFullyQualifiedName(segment)}'.")
			ex.add_note("Build the path from geometric segments and draw it as a Drawing.Path.")
			raise ex
		elif self._closed:
			ex = InvalidOperationError("Path is closed.")
			ex.add_note("A closed path doesn't get opened by appending a segment.")
			raise ex
		elif segment._start._x != (lastJoint := self._points[-1])._x or segment._start._y != lastJoint._y:
			ex = ValueError("Parameter 'segment' doesn't start at the end point of the path.")
			ex.add_note(f"Got start point {segment._start}, expected {lastJoint}.")
			raise ex

		end =         segment._end.Copy()
		end._parent = self
		edge =        segment._CopyAsEdge(lastJoint, end, self)

		self._points +=   (end, )
		self._segments += (edge, )

	def PrependSegment(self, segment: Segment2D[Coordinate]) -> None:
		"""
		Prepend a segment at the start of the path.

		The segment must end at the path's start point. The path copies it as an edge, which ends at the path's first
		joint; the copy's start point becomes the path's new start point. Like the initializer, the edge references the
		segment's value and holds a shallow copy of its key-value-pairs. The given segment stays as it is.

		:param segment:                The segment to prepend.
		:raises ValueError:            If parameter 'segment' is None.
		:raises TypeError:             If parameter 'segment' is not of type :class:`~pyTooling.Cartesian2D.Segment2D`.
		:raises TypeError:             If parameter 'segment' can't be an edge of a path, like a drawable segment. |br|
		                               Build the path from geometric segments and draw it as a
		                               :class:`~pyTooling.Cartesian2D.Drawing.Path`.
		:raises ValueError:            If parameter 'segment' doesn't end at the start point of the path.
		:raises InvalidOperationError: If the path is closed. |br|
		                               A closed path doesn't get opened by prepending a segment.
		"""
		if segment is None:
			raise ValueError("Parameter 'segment' is None.")
		elif not isinstance(segment, Segment2D):
			ex = TypeError("Parameter 'segment' is not of type 'Segment2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(segment)}'.")
			raise ex
		elif not issubclass(self.__class__, segment._PARENT_TYPE):
			ex = TypeError("Parameter 'segment' can't be an edge of a path.")
			ex.add_note(f"Got type '{getFullyQualifiedName(segment)}'.")
			ex.add_note("Build the path from geometric segments and draw it as a Drawing.Path.")
			raise ex
		elif self._closed:
			ex = InvalidOperationError("Path is closed.")
			ex.add_note("A closed path doesn't get opened by prepending a segment.")
			raise ex
		elif segment._end._x != (firstJoint := self._points[0])._x or segment._end._y != firstJoint._y:
			ex = ValueError("Parameter 'segment' doesn't end at the start point of the path.")
			ex.add_note(f"Got end point {segment._end}, expected {firstJoint}.")
			raise ex

		start =         segment._start.Copy()
		start._parent = self
		edge =          segment._CopyAsEdge(start, firstJoint, self)

		self._points =   (start, ) + self._points
		self._segments = (edge, ) + self._segments

	@readonly
	def ReferencePoint(self) -> Point2D[Coordinate]:
		"""
		Read-only property to return the path's start point, the positions of its ports are relative to.

		:returns: The start point of the path's first segment.
		"""
		return self._points[0]

	def _Move(self, offset: BaseVector2D[Coordinate]) -> None:
		"""
		Move the path by moving all its points (inplace).

		Each joint moves once, and each edge moves its other points, like a Bezier curve's control points.

		:param offset: The 2D-vector or 2D-offset to move by.
		"""
		for point in self._points:
			point += offset

		for segment in self._segments:
			segment._MoveInner(offset)

	def _MirrorX(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the path at a vertical axis by mirroring all its points (inplace).

		Each joint is mirrored once, and each edge mirrors its other points; an arc reverses its direction.

		:param twiceAxis: Twice the x-coordinate of the axis.
		"""
		for point in self._points:
			point._x = twiceAxis - point._x

		for segment in self._segments:
			segment._MirrorInnerX(twiceAxis)

		self._MirrorLabelsX()
		self._MirrorPortsX()
		self._MirrorLineMarkers()

	def _MirrorY(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the path at a horizontal axis by mirroring all its points (inplace).

		Each joint is mirrored once, and each edge mirrors its other points; an arc reverses its direction.

		:param twiceAxis: Twice the y-coordinate of the axis.
		"""
		for point in self._points:
			point._y = twiceAxis - point._y

		for segment in self._segments:
			segment._MirrorInnerY(twiceAxis)

		self._MirrorLabelsY()
		self._MirrorPortsY()
		self._MirrorLineMarkers()

	def _MirrorAt(self, normal: Vector2D[float], distance: float) -> None:
		"""
		Mirror the path at a line by mirroring all its points (inplace).

		Each joint is mirrored once, and each edge mirrors its other points; an arc reverses its direction.

		:param normal:   The normal of the line, of length 1.
		:param distance: The signed distance of the line from the frame's origin.
		"""
		for point in self._points:
			point._MirrorAt(normal, distance)

		for segment in self._segments:
			segment._MirrorInnerAt(normal, distance)

		self._MirrorLabelsAt(normal)
		self._MirrorPortsAt(normal)
		self._MirrorLineMarkers()

	def _MirrorLineMarkers(self) -> None:
		"""
		Mirror the markers at the ends of the path, as the path is mirrored (inplace).

		This class has no markers. A drawable path mirrors its markers
		(:class:`~pyTooling.Cartesian2D.Drawing.LineMarkersMixin`).
		"""

	def _Rotate(self, angle: float) -> None:
		"""
		Rotate the path about its frame's origin by rotating its points and its ports (inplace).

		Each joint rotates once, and each edge rotates its other points, like a Bezier curve's control points.

		:param angle: The angle in degrees, counterclockwise with the y-axis up.
		"""
		sine, cosine = toSineAndCosine(angle)
		for point in self._points:
			point._RotateBy(sine, cosine)

		for segment in self._segments:
			segment._RotateInner(sine, cosine)

		self._RotateLabels(angle)
		self._RotatePorts(angle)

	def ToPolyline(self) -> Polyline[Coordinate]:
		"""
		Create a new polyline with the joints of this path as its points.

		An open path becomes an open polyline, a closed path a closed one. The polyline holds copies of the joints and of
		the ports. It references the same :attr:`Value` and holds a shallow copy of the key-value-pairs.

		:returns:                      A new polyline.
		:raises InvalidOperationError: If a segment isn't a line segment. |br|
		                               A curved segment can't be converted without an approximation.
		"""
		for segment in self._segments:
			if not isinstance(segment, LineSegment2D):
				ex = InvalidOperationError(f"{self.__class__.__name__} has a segment, which isn't a line segment.")
				ex.add_note(f"Got {segment!r}.")
				ex.add_note("A curved segment can't be converted without an approximation.")
				raise ex

		return Polyline(
			self._points,
			closed=self._closed,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def ToPolygon(self) -> Polygon[Coordinate]:
		"""
		Create a new polygon with the joints of this closed path as its corners.

		The polygon holds copies of the joints and of the ports. It references the same :attr:`Value` and holds a shallow
		copy of the key-value-pairs.

		:returns:                      A new polygon.
		:raises InvalidOperationError: If the path is open. |br|
		                               Only a closed path encloses an area.
		:raises InvalidOperationError: If a segment isn't a line segment. |br|
		                               A curved segment can't be converted without an approximation.
		:raises CrossingEdgesError:    If two edges have a point in common, which isn't their shared joint.
		"""
		if not self._closed:
			ex = InvalidOperationError(f"{self.__class__.__name__} is open.")
			ex.add_note("Only a closed path encloses an area.")
			raise ex

		for segment in self._segments:
			if not isinstance(segment, LineSegment2D):
				ex = InvalidOperationError(f"{self.__class__.__name__} has a segment, which isn't a line segment.")
				ex.add_note(f"Got {segment!r}.")
				ex.add_note("A curved segment can't be converted without an approximation.")
				raise ex

		return Polygon(
			self._points,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def Copy(self) -> Self:
		"""
		Create a new path as a copy of this path.

		The copy holds copies of all points, and its edges share the copied joints. It references the same :attr:`Value`
		and holds a shallow copy of the key-value-pairs; so do its edges.

		:returns: Copy of this path.
		"""
		return self.__class__(
			self._segments,
			closed=self._closed,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __copy__(self) -> Self:
		"""
		Returns a copy of this path for :func:`copy.copy`.

		:returns: Copy of this path.
		"""
		return self.Copy()

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this path for :func:`copy.deepcopy`.

		The copy holds copies of all points, and deep copies of the :attr:`Value` and the key-value-pairs. Its edges
		are copied as by :meth:`Copy`.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this path.
		"""
		return self.__class__(
			self._segments,
			closed=self._closed,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)

	def __repr__(self) -> str:
		"""
		Returns the path's string representation.

		:returns: The string representation of the path, its segments and whether it is closed.
		"""
		return f"Path({', '.join(repr(segment) for segment in self._segments)}, closed={self._closed})"

	def __str__(self) -> str:
		"""
		Returns the path's string equivalent.

		:returns: The string equivalent of the path, its segments in drawing order.
		"""
		segments = ", ".join(str(segment) for segment in self._segments)
		return f"({segments}, closed)" if self._closed else f"({segments})"


@export
class Polyline(Path[Coordinate], Generic[Coordinate]):
	"""
	A polyline is a path of line segments, connecting two or more points (vertices) by straight edges.

	An open polyline runs from its first point to its last point. A closed polyline connects its last point back to its
	first point; it needs three or more points.
	"""

	def __init__(
		self,
		points:        Iterable[Point2D[Coordinate]],
		*,
		closed:        bool = False,
		copyPoints:    bool = True,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a polyline from its points.

		The points are connected in the given order, from the first one to the last one, and for a closed polyline back to
		the first one. Consecutive edges share their point.

		The polyline owns its points. Referenced points (``copyPoints=False``) must not be owned by another element.

		:param points:                 Points of the polyline.
		:param closed:                 Optional, if ``True``, the last point is connected back to the first point. Default:
		                               ``False``.
		:param copyPoints:             Optional, if ``True``, the given points are copied instead of referenced. Default:
		                               ``True``.
		:param labels:                 Optional, labels of the polyline. Default: ``None``, no labels.
		:param ports:                  Optional, ports of the polyline. Default: ``None``, no ports.
		:param value:                  Optional, value of the polyline. Default: ``None``.
		:param keyValuePairs:          Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:                 Optional, the group or canvas the polyline is added to. Default: ``None``, no
		                               parent.
		:raises ValueError:            If parameter 'points' is None.
		:raises TypeError:             If parameter 'points' is not iterable.
		:raises ValueError:            If an element of parameter 'points' is None.
		:raises TypeError:             If an element of parameter 'points' is not of type
		                               :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises AlreadyOwnedError:     If an element of parameter 'points' is owned by another element, while
		                               'copyPoints' is ``False``. |br|
		                               Use ``copyPoints=True`` to copy the point.
		:raises DuplicatePointError:   If an element of parameter 'points' is given twice, while 'copyPoints' is
		                               ``False``. |br|
		                               Use ``copyPoints=True`` to copy the points.
		:raises NotEnoughCornersError: If parameter 'points' has fewer than 2 points.
		:raises ValueError:            If parameter 'closed' is None.
		:raises TypeError:             If parameter 'closed' is not of type :class:`bool`.
		:raises NotEnoughCornersError: If parameter 'closed' is ``True``, while parameter 'points' has fewer than 3
		                               points.
		:raises ValueError:            If parameter 'copyPoints' is None.
		:raises TypeError:             If parameter 'copyPoints' is not of type :class:`bool`.
		:raises TypeError:             If parameter 'labels' is not iterable.
		:raises ValueError:            If an element of parameter 'labels' is None.
		:raises TypeError:             If an element of parameter 'labels' is not of type
		                               :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises AlreadyOwnedError:     If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError:   If two elements of parameter 'labels' have the same ID.
		:raises TypeError:             If parameter 'ports' is not iterable.
		:raises ValueError:            If an element of parameter 'ports' is None.
		:raises TypeError:             If an element of parameter 'ports' is not of type
		                               :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:     If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:    If two elements of parameter 'ports' have the same ID.
		:raises TypeError:             If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:             If parameter 'parent' is not of type :class:`~pyTooling.Cartesian2D.Groups.Group2D`
		                               or :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		"""
		# Path's initializer takes segments; a polyline is built from its points.
		super(Path, self).__init__(labels=labels, ports=ports, value=value, keyValuePairs=keyValuePairs, parent=parent)

		if points is None:
			raise ValueError("Parameter 'points' is None.")
		elif isinstance(points, Element2D):
			ex = TypeError("Parameter 'points' is a single element, not an iterable of elements.")
			ex.add_note(f"Got type '{getFullyQualifiedName(points)}'.")
			raise ex
		elif not isinstance(points, Iterable):
			ex = TypeError("Parameter 'points' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(points)}'.")
			raise ex

		if closed is None:
			raise ValueError("Parameter 'closed' is None.")
		elif not isinstance(closed, bool):
			ex = TypeError("Parameter 'closed' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(closed)}'.")
			raise ex

		if copyPoints is None:
			raise ValueError("Parameter 'copyPoints' is None.")
		elif not isinstance(copyPoints, bool):
			ex = TypeError("Parameter 'copyPoints' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(copyPoints)}'.")
			raise ex

		pointList =  []
		seenPoints = set()
		for point in points:
			if point is None:
				raise ValueError("An element of parameter 'points' is None.")
			elif not isinstance(point, Point2D):
				ex = TypeError("An element of parameter 'points' is not of type 'Point2D'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(point)}'.")
				raise ex
			elif copyPoints:
				pointList.append(point.Copy())
			elif point._parent is not None:
				ex = AlreadyOwnedError("Point is owned by another element already.")
				ex.add_note(f"Got point {point} owned by {point._parent!r}.")
				ex.add_note("Use 'copyPoints=True' to copy the point.")
				raise ex from ValueError("An element of parameter 'points' is owned by another element.")
			elif point in seenPoints:
				ex = DuplicatePointError("Point is given twice.")
				ex.add_note(f"Got point {point}.")
				ex.add_note("Use 'copyPoints=True' to copy the points.")
				raise ex from ValueError("An element of parameter 'points' is given twice.")
			else:
				seenPoints.add(point)
				pointList.append(point)

		if len(pointList) < 2:
			ex = NotEnoughCornersError("Polyline has fewer than 2 points.")
			ex.add_note(f"Got {len(pointList)} points.")
			raise ex from ValueError("Parameter 'points' has fewer than 2 points.")
		elif closed and len(pointList) < 3:
			ex = NotEnoughCornersError("Closed polyline has fewer than 3 points.")
			ex.add_note(f"Got {len(pointList)} points.")
			raise ex from ValueError("Parameter 'points' has fewer than 3 points, while parameter 'closed' is True.")

		self._points = vertices = tuple(pointList)
		for vertex in vertices:
			vertex._SetOwner(self)

		self._closed =   closed
		self._segments = tuple(
			LineSegment2D(start, end, copyPoints=False, parent=self)
			for start, end in zip(vertices, (*vertices[1:], vertices[0]) if closed else vertices[1:])
		)

		self.Parent = parent

	@readonly
	def Outline(self) -> Polyline[Coordinate]:
		"""
		Read-only property to return a geometric copy of the polyline, which traces its outline.

		The copy is open or closed like the polyline, and starts at its first point. It holds copies of the points.

		:returns: A new geometric polyline without parent, ports and values.
		"""
		return Polyline(self._points, closed=self._closed)

	def CutCorners(self, corners: Mapping[Nullable[int], Nullable[Corner]]) -> Path[float]:
		"""
		Create a new path tracing the polyline, whose corners are replaced by corner forms.

		A corner form (:class:`~pyTooling.Cartesian2D.Corner`) replaces its corner by an arc, a Bezier curve or a straight
		cut, limited to half the shorter of the corner's edges; a corner without a form stays sharp. The corners of an open
		polyline are its inner points; it starts at its first point and ends at its last point. A closed polyline's
		corners are all its points; it starts at the end of the first corner's segment, or at the first point, if it stays
		sharp.

		.. code-block:: Python

		   route =   Polyline((Point2D(0, 0), Point2D(40, 0), Point2D(40, 30), Point2D(80, 30)))
		   rounded = route.CutCorners({1: ArcCorner(10), 2: ArcCorner(10)})  # line, arc, line, arc, line
		   smooth =  route.CutCorners({1: BezierCorner(), 2: BezierCorner()})  # line, curve, curve, line

		:param corners:     Corner forms by the index of their point in :attr:`Points`, ``0`` for the first point. Key
		                    ``None`` gives the form of every corner not named, value ``None`` keeps a corner sharp.
		:returns:           A new geometric path without parent, ports and values, open or closed like the polyline.
		:raises ValueError: If parameter 'corners' is None.
		:raises TypeError:  If parameter 'corners' is not a mapping.
		:raises TypeError:  If a key of parameter 'corners' is not of type :class:`int`.
		:raises ValueError: If a key of parameter 'corners' is out of range of the corners' indices, from ``1`` to the
		                    index of the second to last point for an open polyline, from ``0`` to the index of the last
		                    point for a closed polyline.
		:raises TypeError:  If a value of parameter 'corners' is not of type :class:`~pyTooling.Cartesian2D.Corner`.
		"""
		if corners is None:
			raise ValueError("Parameter 'corners' is None.")
		elif not isinstance(corners, Mapping):
			ex = TypeError("Parameter 'corners' is not a mapping.")
			ex.add_note(f"Got type '{getFullyQualifiedName(corners)}'.")
			raise ex

		closed = self._closed
		first =  0 if closed else 1
		last =   len(self._points) - (1 if closed else 2)
		for index, corner in corners.items():
			if index is not None:
				if not isinstance(index, int):
					ex = TypeError("A key of parameter 'corners' is not of type 'int'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
					raise ex
				elif not first <= index <= last:
					ex = ValueError(f"A key of parameter 'corners' is out of range {first}..{last}.")
					ex.add_note(f"Got value '{index}'.")
					raise ex

			if corner is not None and not isinstance(corner, Corner):
				ex = TypeError("A value of parameter 'corners' is not of type 'Corner'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(corner)}'.")
				raise ex

		default =  corners.get(None, None)
		resolved = {}
		for index in range(first, last + 1):
			corner = corners.get(index, default)
			if corner is not None:
				resolved[index] = corner

		return Path(Corner._CutCorners(self._points, resolved, closed), closed=closed)

	def CutAllCorners(self, corner: Corner) -> Path[float]:
		"""
		Create a new path tracing the polyline, whose corners are all replaced by one corner form.

		It is :meth:`CutCorners` with key ``None``: :pycode:`route.CutAllCorners(ArcCorner(5))` is
		:pycode:`route.CutCorners({None: ArcCorner(5)})`.

		:param corner:      The corner form of every corner.
		:returns:           A new geometric path without parent, ports and values.
		:raises ValueError: If parameter 'corner' is None.
		:raises TypeError:  If parameter 'corner' is not of type :class:`~pyTooling.Cartesian2D.Corner`.
		"""
		if corner is None:
			raise ValueError("Parameter 'corner' is None.")
		elif not isinstance(corner, Corner):
			ex = TypeError("Parameter 'corner' is not of type 'Corner'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(corner)}'.")
			raise ex

		return self.CutCorners({None: corner})

	def Copy(self) -> Self:
		"""
		Create a new polyline as a copy of this polyline.

		The copy holds copies of the points, shared by its edges. It references the same :attr:`Value` and holds a shallow
		copy of the key-value-pairs.

		:returns: Copy of this polyline.
		"""
		return self.__class__(
			self._points,
			closed=self._closed,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			value=self._value,
			keyValuePairs=self._dict
		)

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this polyline for :func:`copy.deepcopy`.

		The copy holds copies of the points, and deep copies of the :attr:`Value` and the key-value-pairs.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this polyline.
		"""
		return self.__class__(
			self._points,
			closed=self._closed,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)

	def __repr__(self) -> str:
		"""
		Returns the polyline's string representation.

		:returns: The string representation of the polyline, its points, and ``closed=True`` for a closed polyline.
		"""
		points = ", ".join(str(point) for point in self._points)
		return f"Polyline({points}, closed=True)" if self._closed else f"Polyline({points})"

	def __str__(self) -> str:
		"""
		Returns the polyline's string equivalent.

		:returns: The string equivalent of the polyline, its points in drawing order, for a closed polyline back to the
		          first point.
		"""
		points = (*self._points, self._points[0]) if self._closed else self._points
		return f"({' → '.join(str(point) for point in points)})"
