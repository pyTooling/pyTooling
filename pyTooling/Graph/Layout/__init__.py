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
The result of a graph layout: where each vertex' box is placed and along which points each edge runs.

A layout algorithm like :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout` computes a :class:`GraphLayout` from a
:class:`~pyTooling.Graph.Graph` or a part of it. The layout holds a :class:`VertexPlacement` per vertex and an
:class:`EdgeRoute` per edge, and knows nothing about colors or line widths: a drawer turns it into a drawing, e.g.
:class:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder` into a :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`. A layout
of a part of a graph may have a frame, on which each edge to a vertex left out ends at a :class:`BorderPortPlacement`.
A compound vertex holds subgraphs, each laid out in a :class:`RegionPlacement` inside the vertex' box.

The coordinates are screen coordinates: x grows to the right, y grows downwards, and the layout's bounding box starts at
``(0, 0)``.

.. seealso::

   :mod:`pyTooling.Graph.Layout.Layered`
      |rarr| A layered (Sugiyama-style) layout of a directed graph.
   :mod:`pyTooling.Graph.Layout.Drawing`
      |rarr| Drawing a layout on a canvas.
   :mod:`pyTooling.Graph.GraphViz`
      |rarr| Writing a graph for :term:`Graphviz`, which lays it out itself.
"""
from __future__                    import annotations

from enum                          import Enum
from typing                        import ClassVar, Generator, Generic, Hashable, Iterable, Optional as Nullable, \
                                          TypeVar, Union

from pyTooling.Common              import getFullyQualifiedName
from pyTooling.Decorators          import export, readonly
from pyTooling.Exceptions          import DuplicateElementError, NotInSameHierarchyError
from pyTooling.MetaClasses         import ExtendedType, abstractclass
from pyTooling.DataModel           import Predicate
from pyTooling.Graph               import GraphError, BaseGraph, Subgraph, Vertex, Edge, Link
from pyTooling.Cartesian2D         import Point2D, BoundingBox2D
from pyTooling.Cartesian2D.Drawing import Font


_Vertex = Vertex
"""
Alias of :class:`~pyTooling.Graph.Vertex` for annotations in a class with a property named ``Vertex``, which the class
body binds.
"""

_Edge = Edge
"""
Alias of :class:`~pyTooling.Graph.Edge` for annotations in a class with a property named ``Edge``, which the class body
binds.
"""

_Font = Font
"""
Alias of :class:`~pyTooling.Cartesian2D.Drawing.Font` for annotations in a class with a property named ``Font``, which
the class body binds.
"""

__all__ = ["ParentType"]

ParentType = TypeVar("ParentType", bound="GraphLayout | VertexPlacement | EdgeRoute | RegionPlacement")
"""
Type variable for the parent of a placement or layout, bound to :class:`GraphLayout`, :class:`VertexPlacement`,
:class:`EdgeRoute` or :class:`RegionPlacement`.
"""


@export
class LayoutError(GraphError):
	"""The exception raised by :mod:`pyTooling.Graph.Layout`, if a graph can't be laid out."""


@export
class DuplicatePlacementError(LayoutError, DuplicateElementError):
	"""The exception raised, if a vertex is placed twice in a layout."""


@export
class DuplicateRouteError(LayoutError, DuplicateElementError):
	"""The exception raised, if an edge is routed twice in a layout."""


@export
class DuplicatePortPlacementError(LayoutError, DuplicateElementError):
	"""The exception raised, if a named port is placed twice at a vertex."""


DuplicatePortError = DuplicatePortPlacementError
"""Deprecated alias of :exc:`DuplicatePortPlacementError`; it's removed in pyTooling v11.0.0."""


@export
class DuplicateGroupError(LayoutError, DuplicateElementError):
	"""The exception raised, if a group is placed twice in a layout."""


@export
class DuplicateRegionError(LayoutError, DuplicateElementError):
	"""The exception raised, if a subgraph is placed twice in a layout, or if a region gets a second layout."""


@export
class DuplicateBorderPortError(LayoutError, DuplicateElementError):
	"""The exception raised, if an edge gets a second border port in a layout."""


@export
class NotInSameLayoutError(LayoutError, NotInSameHierarchyError):
	"""The exception raised, if a route names a port of a placement in another layout."""


@export
def collectNeighbourhood(vertex: Vertex, depth: int, *, outbound: bool = True, inbound: bool = True) -> set[Vertex]:
	"""
	Collect a vertex and the vertices reached from it by following up to a number of edges.

	The result is a selection for :meth:`LayeredLayout.Compute() <pyTooling.Graph.Layout.Layered.LayeredLayout.Compute>`,
	which lays out only these vertices, e.g. a design unit with its direct dependencies (``depth=1, inbound=False``).

	:param vertex:      The vertex in the center of the neighbourhood.
	:param depth:       Number of edges to follow; ``0`` collects the vertex only.
	:param outbound:    Optional, if ``True``, outbound edges are followed to their destinations. Default: ``True``.
	:param inbound:     Optional, if ``True``, inbound edges are followed back to their sources. Default: ``True``.
	:returns:           The vertex and its neighbours.
	:raises ValueError: If parameter 'vertex' is None.
	:raises TypeError:  If parameter 'vertex' is not of type :class:`~pyTooling.Graph.Vertex`.
	:raises ValueError: If parameter 'depth' is None.
	:raises TypeError:  If parameter 'depth' is not of type :class:`int`.
	:raises ValueError: If parameter 'depth' is negative.
	:raises ValueError: If parameter 'outbound' is None.
	:raises TypeError:  If parameter 'outbound' is not of type :class:`bool`.
	:raises ValueError: If parameter 'inbound' is None.
	:raises TypeError:  If parameter 'inbound' is not of type :class:`bool`.
	"""
	if vertex is None:
		raise ValueError("Parameter 'vertex' is None.")
	elif not isinstance(vertex, Vertex):
		ex = TypeError("Parameter 'vertex' is not of type 'Vertex'.")
		ex.add_note(f"Got type '{getFullyQualifiedName(vertex)}'.")
		raise ex

	if depth is None:
		raise ValueError("Parameter 'depth' is None.")
	elif not isinstance(depth, int):
		ex = TypeError("Parameter 'depth' is not of type 'int'.")
		ex.add_note(f"Got type '{getFullyQualifiedName(depth)}'.")
		raise ex
	elif depth < 0:
		ex = ValueError("Parameter 'depth' is negative.")
		ex.add_note(f"Got value '{depth}'.")
		raise ex

	for name, flag in (
		("outbound", outbound),
		("inbound",  inbound)
	):
		if flag is None:
			raise ValueError(f"Parameter '{name}' is None.")
		elif not isinstance(flag, bool):
			ex = TypeError(f"Parameter '{name}' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(flag)}'.")
			raise ex

	collected = {vertex}
	frontier = [vertex]
	for _ in range(depth):
		reached = []
		for current in frontier:
			if outbound:
				for edge in current._outboundEdges:
					if edge._destination not in collected:
						collected.add(edge._destination)
						reached.append(edge._destination)

			if inbound:
				for edge in current._inboundEdges:
					if edge._source not in collected:
						collected.add(edge._source)
						reached.append(edge._source)

		frontier = reached

	return collected


@export
class LayoutDirection(Enum):
	"""Direction, in which the edges of a layered layout point from rank to rank."""

	TopToBottom = 0  #: The first rank is at the top, edges point downwards.
	BottomToTop = 1  #: The first rank is at the bottom, edges point upwards.
	LeftToRight = 2  #: The first rank is at the left, edges point to the right.
	RightToLeft = 3  #: The first rank is at the right, edges point to the left.

	@readonly
	def IsHorizontal(self) -> bool:
		"""
		Read-only property to return, if the ranks are columns side by side.

		:returns: ``True`` for :attr:`LeftToRight` and :attr:`RightToLeft`.
		"""
		return self is LayoutDirection.LeftToRight or self is LayoutDirection.RightToLeft


@export
class PortSide(Enum):
	"""
	Side of a vertex' box, on which an edge connects to it.

	An edge leaves or enters the box perpendicular to the side: an edge at the south side starts with a line downwards.
	"""

	North = 0  #: The upper side.
	East =  1  #: The right side.
	South = 2  #: The lower side.
	West =  3  #: The left side.


@export
class PortConstraint(Enum):
	"""How much a layout may change a port: its side, its order among the ports of its side, and its position."""

	Free =          0  #: Side, order and position are chosen by the layout.
	FixedSide =     1  #: The side is given; order and position are chosen by the layout.
	FixedOrder =    2  #: The side and the order among the side's ports are given; the position is chosen by the layout.
	FixedPosition = 3  #: The side and the position on it are given.


@export
class EdgeEnd(Enum):
	"""
	End of an edge: its source or its destination.

	A drawn vertex names the port of an edge's end at no named port by the tuple ``(edge, EdgeEnd.Source)`` or
	``(edge, EdgeEnd.Destination)``.
	"""

	Source =      0  #: The end at the edge's source vertex.
	Destination = 1  #: The end at the edge's destination vertex.


@export
class Port(metaclass=ExtendedType, slots=True):
	"""
	A connection point on a vertex' box, which a caller requests for an end of an edge.

	A port names the side of the box, at which the edge leaves or enters it (:attr:`PortConstraint.FixedSide`).
	Additionally, it gives the rank of the port among the ports of its side (:attr:`PortConstraint.FixedOrder`), or its
	distance from the side's first corner (:attr:`PortConstraint.FixedPosition`): the left corner of the north and south
	side, the upper corner of the east and west side. In a box with a header row (:attr:`VertexPlacement.Header`), the
	offset of a port on the east and west side counts from the separator, so it doesn't depend on the font's size. An
	offset beyond the side grows the box. Ports of equal side, order and offset are one connection point.

	A named port may have a :attr:`Label`, like a pin's name, which is written inside the box next to the port. An offset
	close to the side's last corner grows the box, if the label needs more room there.
	"""

	_side:   PortSide         #: The side of the box.
	_order:  Nullable[int]    #: Rank among the ports of the side, counted from the side's first corner.
	_offset: Nullable[float]  #: Distance of the port from the side's first corner.
	_label:  Nullable[str]    #: The text written inside the box next to the port, or ``None``.

	def __init__(
		self,
		side:   PortSide,
		*,
		order:  Nullable[int] = None,
		offset: Nullable[float] = None,
		label:  Nullable[str] = None
	) -> None:
		"""
		Initializes a port on a side of a vertex' box.

		:param side:        The side of the box.
		:param order:       Optional, rank among the ports of the side, counted from the side's first corner. Default:
		                    ``None``, the layout orders the ports.
		:param offset:      Optional, distance of the port from the side's first corner; on the east and west side of a
		                    box with a header row, from the separator. Default: ``None``, the layout positions the port.
		:param label:       Optional, text written inside the box next to the port, lines separated by newlines; only a
		                    named port has a label. Default: ``None``, no label.
		:raises ValueError: If parameter 'side' is None.
		:raises TypeError:  If parameter 'side' is not of type :class:`PortSide`.
		:raises TypeError:  If parameter 'order' is not of type :class:`int`.
		:raises ValueError: If parameter 'order' is negative.
		:raises TypeError:  If parameter 'offset' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'offset' is negative.
		:raises ValueError: If parameters 'order' and 'offset' are both given. |br|
		                    A port at a given position has no order.
		:raises TypeError:  If parameter 'label' is not of type :class:`str`.
		:raises ValueError: If parameter 'label' is empty.
		"""
		if side is None:
			raise ValueError("Parameter 'side' is None.")
		elif not isinstance(side, PortSide):
			ex = TypeError("Parameter 'side' is not of type 'PortSide'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(side)}'.")
			raise ex

		if order is not None:
			if not isinstance(order, int):
				ex = TypeError("Parameter 'order' is not of type 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(order)}'.")
				raise ex
			elif order < 0:
				ex = ValueError("Parameter 'order' is negative.")
				ex.add_note(f"Got value '{order}'.")
				raise ex

		if offset is not None:
			if not isinstance(offset, (float, int)):
				ex = TypeError("Parameter 'offset' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(offset)}'.")
				raise ex
			elif offset < 0:
				ex = ValueError("Parameter 'offset' is negative.")
				ex.add_note(f"Got value '{offset}'.")
				raise ex
			elif order is not None:
				ex = ValueError("Parameters 'order' and 'offset' are both given.")
				ex.add_note("A port at a given position has no order.")
				raise ex

		if label is not None:
			if not isinstance(label, str):
				ex = TypeError("Parameter 'label' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(label)}'.")
				raise ex
			elif label == "":
				raise ValueError("Parameter 'label' is empty.")

		self._side =   side
		self._order =  order
		self._offset = offset
		self._label =  label

	@readonly
	def Side(self) -> PortSide:
		"""
		Read-only property to access the side of the box (:attr:`_side`).

		:returns: The side.
		"""
		return self._side

	@readonly
	def Order(self) -> Nullable[int]:
		"""
		Read-only property to access the rank among the ports of the side (:attr:`_order`).

		:returns: The rank, counted from the side's first corner, or ``None``, if the layout orders the ports.
		"""
		return self._order

	@readonly
	def Offset(self) -> Nullable[float]:
		"""
		Read-only property to access the distance of the port from the side's first corner (:attr:`_offset`).

		:returns: The distance, or ``None``, if the layout positions the port.
		"""
		return self._offset

	@readonly
	def Label(self) -> Nullable[str]:
		"""
		Read-only property to access the text written inside the box next to the port (:attr:`_label`).

		:returns: The label, lines separated by newlines, or ``None``, if the port has no label.
		"""
		return self._label

	@readonly
	def Constraint(self) -> PortConstraint:
		"""
		Read-only property to return, how much a layout may change the port.

		:returns: The constraint following from the given order or offset.
		"""
		if self._offset is not None:
			return PortConstraint.FixedPosition
		elif self._order is not None:
			return PortConstraint.FixedOrder

		return PortConstraint.FixedSide

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of the port.

		:returns: The side, the order or the offset, and the label.
		"""
		label = "" if self._label is None else f" label={self._label!r}"
		if self._offset is not None:
			return f"<Port {self._side.name} offset={self._offset}{label}>"
		elif self._order is not None:
			return f"<Port {self._side.name} order={self._order}{label}>"

		return f"<Port {self._side.name}{label}>"


@export
@abstractclass
class Base(Generic[ParentType], metaclass=ExtendedType, slots=True):
	"""
	Abstract base-class of the placements in a layout: the parent relation.

	A placement belongs to the element holding it, its parent, e.g. a vertex' placement to a :class:`GraphLayout` and a
	named port to the :class:`VertexPlacement` of its vertex. The layout of a compound vertex' region belongs to its
	:class:`RegionPlacement`. Each derived class names the parent's type in :attr:`_PARENT_TYPE` and registers at the
	parent.
	"""

	_PARENT_TYPE: ClassVar[tuple[type, ...]]  #: Types a parent of this class can have; assigned by each derived class.

	_parent: Nullable[ParentType]  #: The element holding the placement.

	def __init__(self, *, parent: Nullable[ParentType] = None) -> None:
		"""
		Initializes the parent relation of a placement.

		:param parent:     Optional, the element holding the placement. Default: ``None``, no parent.
		:raises TypeError: If parameter 'parent' is not of a type in :attr:`_PARENT_TYPE`.
		"""
		if parent is not None and not isinstance(parent, self._PARENT_TYPE):
			typeNames = " or ".join(f"'{parentType.__name__}'" for parentType in self._PARENT_TYPE)
			ex =        TypeError(f"Parameter 'parent' is not of type {typeNames}.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
			raise ex

		self._parent = parent

	@readonly
	def Parent(self) -> Nullable[ParentType]:
		"""
		Read-only property to access the element holding the placement (:attr:`_parent`).

		:returns: The parent, of a type in :attr:`_PARENT_TYPE`, or ``None``, if the placement has no parent.
		"""
		return self._parent


@export
@abstractclass
class BaseWithBoundingBox(Base[ParentType]):
	"""
	Abstract base-class of the placements in a layout having a box: the parent relation and the bounding box.
	"""

	_boundingBox: BoundingBox2D[float]  #: The box of the placement.

	def __init__(
		self,
		boundingBox: BoundingBox2D[float],
		*,
		parent:      Nullable[ParentType] = None
	) -> None:
		"""
		Initializes the parent relation and the box of a placement.

		:param boundingBox: The box of the placement.
		:param parent:      Optional, the element holding the placement. Default: ``None``, no parent.
		:raises ValueError: If parameter 'boundingBox' is None.
		:raises TypeError:  If parameter 'boundingBox' is not of type :class:`~pyTooling.Cartesian2D.BoundingBox2D`.
		:raises TypeError:  If parameter 'parent' is not of a type in :attr:`_PARENT_TYPE`.
		"""
		super().__init__(parent=parent)

		if boundingBox is None:
			raise ValueError("Parameter 'boundingBox' is None.")
		elif not isinstance(boundingBox, BoundingBox2D):
			ex = TypeError("Parameter 'boundingBox' is not of type 'BoundingBox2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(boundingBox)}'.")
			raise ex

		self._boundingBox = boundingBox

	@readonly
	def BoundingBox(self) -> BoundingBox2D[float]:
		"""
		Read-only property to access the box of the placement (:attr:`_boundingBox`).

		:returns: The bounding box.
		"""
		return self._boundingBox

	@readonly
	def Center(self) -> Point2D[float]:
		"""
		Read-only property to return the center of the placement's box.

		:returns: A new point.
		"""
		box = self._boundingBox
		return Point2D((box._minX + box._maxX) / 2, (box._minY + box._maxY) / 2)


@export
class VertexPlacement(BaseWithBoundingBox["GraphLayout"]):
	"""
	The box of a vertex in a layout: its label, its bounding box, its rank, its order in the rank and its named ports.

	A box may have a header row at its top, which holds the label, like a block's name above its pins: a separator across
	the box closes it, :attr:`Header` below the box' top, and the ports of the box' west and east side are below it.

	A compound vertex (:attr:`IsCompound`), like a composite state or a hierarchical block, holds subgraphs: each is laid
	out in a region inside the box, below the header row (:attr:`Regions`).
	"""

	_vertex:  _Vertex                                  #: The placed vertex.
	_label:   str                                      #: The text shown in the box, lines separated by newlines.
	_rank:    int                                      #: Index of the rank holding the vertex.
	_order:   int                                      #: Index of the vertex in its rank, counted along the rank.
	_header:  Nullable[float]                          #: Height of the header row with the label, or ``None``.
	_ports:   Nullable[dict[Hashable, PortPlacement]]  #: The named ports by name, or ``None``, if it has none.
	_regions: Nullable[list[RegionPlacement]]          #: The regions of a compound vertex, or ``None``.

	def __init__(
		self,
		vertex:      _Vertex,
		label:       str,
		boundingBox: BoundingBox2D[float],
		rank:        int,
		order:       int,
		*,
		header:      Nullable[float] = None,
		parent:      Nullable[GraphLayout] = None
	) -> None:
		"""
		Initializes the placement of a vertex and registers it at its layout.

		:param vertex:                   The placed vertex.
		:param label:                    The text shown in the box, lines separated by newlines.
		:param boundingBox:              The box of the vertex.
		:param rank:                     Index of the rank holding the vertex.
		:param order:                    Index of the vertex in its rank.
		:param header:                   Optional, height of the header row with the label: the distance of the
		                                 separator below the box' top. Default: ``None``, the label is centered in the box.
		:param parent:                   Optional, the layout holding the placement. Default: ``None``, no layout.
		:raises ValueError:              If parameter 'vertex' is None.
		:raises TypeError:               If parameter 'vertex' is not of type :class:`~pyTooling.Graph.Vertex`.
		:raises ValueError:              If parameter 'label' is None.
		:raises TypeError:               If parameter 'label' is not of type :class:`str`.
		:raises ValueError:              If parameter 'boundingBox' is None.
		:raises TypeError:               If parameter 'boundingBox' is not of type
		                                 :class:`~pyTooling.Cartesian2D.BoundingBox2D`.
		:raises ValueError:              If parameter 'rank' is None.
		:raises TypeError:               If parameter 'rank' is not of type :class:`int`.
		:raises ValueError:              If parameter 'rank' is negative.
		:raises ValueError:              If parameter 'order' is None.
		:raises TypeError:               If parameter 'order' is not of type :class:`int`.
		:raises ValueError:              If parameter 'order' is negative.
		:raises TypeError:               If parameter 'header' is not of type :class:`float` or :class:`int`.
		:raises ValueError:              If parameter 'header' isn't positive or exceeds the box' height.
		:raises TypeError:               If parameter 'parent' is not of type :class:`GraphLayout`.
		:raises DuplicatePlacementError: If the layout given by parameter 'parent' places the vertex already.
		"""
		super().__init__(boundingBox, parent=parent)

		if vertex is None:
			raise ValueError("Parameter 'vertex' is None.")
		elif not isinstance(vertex, Vertex):
			ex = TypeError("Parameter 'vertex' is not of type 'Vertex'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(vertex)}'.")
			raise ex

		if label is None:
			raise ValueError("Parameter 'label' is None.")
		elif not isinstance(label, str):
			ex = TypeError("Parameter 'label' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(label)}'.")
			raise ex

		for name, index in (
			("rank", rank),
			("order", order)
		):
			if index is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(index, int):
				ex = TypeError(f"Parameter '{name}' is not of type 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
				raise ex
			elif index < 0:
				ex = ValueError(f"Parameter '{name}' is negative.")
				ex.add_note(f"Got value '{index}'.")
				raise ex

		if header is not None:
			if not isinstance(header, (float, int)):
				ex = TypeError("Parameter 'header' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(header)}'.")
				raise ex
			elif not 0 < header <= boundingBox._maxY - boundingBox._minY:
				ex = ValueError("Parameter 'header' isn't positive or exceeds the box' height.")
				ex.add_note(f"Got value '{header}'.")
				ex.add_note(f"Got height '{boundingBox._maxY - boundingBox._minY}' of the box.")
				raise ex

		self._vertex =  vertex
		self._label =   label
		self._rank =    rank
		self._order =   order
		self._header =  header
		self._ports =   None
		self._regions = None

		if parent is not None:
			parent._AddPlacement(self)

	@readonly
	def Vertex(self) -> _Vertex:
		"""
		Read-only property to access the placed vertex (:attr:`_vertex`).

		:returns: The vertex.
		"""
		return self._vertex

	@readonly
	def Label(self) -> str:
		"""
		Read-only property to access the text shown in the box (:attr:`_label`).

		:returns: The label, lines separated by newlines.
		"""
		return self._label

	@readonly
	def Rank(self) -> int:
		"""
		Read-only property to access the index of the rank holding the vertex (:attr:`_rank`).

		Rank ``0`` is the first rank in the layout's :class:`LayoutDirection`.

		:returns: The rank index.
		"""
		return self._rank

	@readonly
	def Order(self) -> int:
		"""
		Read-only property to access the index of the vertex in its rank (:attr:`_order`).

		The index counts the points, where long edges pass the rank, too.

		:returns: The index in the rank.
		"""
		return self._order

	@readonly
	def Header(self) -> Nullable[float]:
		"""
		Read-only property to access the height of the header row with the label (:attr:`_header`).

		The header row is at the box' top: a separator across the box closes it, this distance below the box' top. The
		ports of the box' west and east side, and the labels of the ports, are below the separator.

		:returns: The height, or ``None``, if the label is centered in the box.
		"""
		return self._header

	@readonly
	def Ports(self) -> Nullable[dict[Hashable, PortPlacement]]:
		"""
		Read-only property to access the vertex' named ports by their name (:attr:`_ports`).

		A port is added by creating it with the placement as parameter ``parent``.

		:returns: The named ports, or ``None``, if the vertex has no named ports.
		"""
		return self._ports

	@readonly
	def IsCompound(self) -> bool:
		"""
		Read-only property to return, if the vertex is a compound vertex, whose box holds regions.

		:returns: ``True``, if the vertex has a region.
		"""
		return self._regions is not None

	@readonly
	def Regions(self) -> tuple[RegionPlacement, ...]:
		"""
		Read-only property to return the regions of a compound vertex (:attr:`_regions`).

		A region is added by creating it with the placement as parameter ``parent``.

		:returns: A tuple containing the regions, in the order they were added; empty, if the vertex isn't a compound
		          vertex.
		"""
		return () if self._regions is None else tuple(self._regions)

	def _AddRegion(self, region: RegionPlacement) -> None:
		"""
		Register a region, which names this placement as its parent, also at every layout enclosing it.

		:param region:                The region.
		:raises DuplicateRegionError: If the vertex has a region with the same subgraph already.
		:raises DuplicateRegionError: If a layout enclosing the vertex has a region with the same subgraph already.
		"""
		if self._regions is not None:
			for other in self._regions:
				if other._graph is region._graph:
					ex = DuplicateRegionError("Subgraph is placed at this vertex already.")
					ex.add_note(f"Got subgraph '{region._graph}'.")
					raise ex

		layouts = [] if self._parent is None else list(self._parent._IterateEnclosing())
		for layout in layouts:
			if region._graph in layout._regions:
				ex = DuplicateRegionError("Subgraph is placed in this layout already.")
				ex.add_note(f"Got subgraph '{region._graph}'.")
				raise ex

		for layout in layouts:
			layout._regions[region._graph] = region

		if self._regions is None:
			self._regions = [region]
		else:
			self._regions.append(region)

	def _AddPort(self, port: PortPlacement) -> None:
		"""
		Register a named port, which names this placement as its parent.

		:param port:                         The named port.
		:raises DuplicatePortPlacementError: If the vertex has a named port with the same name already.
		"""
		ports = self._ports
		if ports is None:
			self._ports = ports = {}
		elif port._name in ports:
			ex = DuplicatePortPlacementError("Port is placed at this vertex already.")
			ex.add_note(f"Got name {port._name!r}.")
			raise ex

		ports[port._name] = port

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of the placement.

		:returns: The label, the rank, the order and the bounding box.
		"""
		return f"<VertexPlacement {self._label!r} rank={self._rank} order={self._order} {self._boundingBox!r}>"


@export
class PortPlacement(Base[VertexPlacement]):
	"""
	A named port of a vertex in a layout: the side of the vertex' box, the port's position on it, and its label.

	A route of an edge using the port starts or ends at :attr:`Position`; a named port, which no edge uses, has a
	position, too. A port's :attr:`Label` is written into :attr:`LabelBoundingBox`, which is inside the vertex' box, next
	to the port.

	A port of a compound vertex is a hierarchical port (:attr:`IsHierarchical`): a link between the compound vertex and a
	vertex in one of its regions continues from the port into the box, where it leaves the port at :attr:`InnerSide`.
	"""

	_PARENT_TYPE:    ClassVar[tuple[type, ...]] = (VertexPlacement, )  #: A named port is held by its vertex' placement.
	_OPPOSITE_SIDES: ClassVar[dict[PortSide, PortSide]] = {
		PortSide.North: PortSide.South,
		PortSide.East:  PortSide.West,
		PortSide.South: PortSide.North,
		PortSide.West:  PortSide.East
	}  #: The opposite side of each side of a box.

	_name:             Hashable                        #: The name of the port, unique within its vertex.
	_side:             PortSide                        #: The side of the box.
	_position:         Point2D[float]                  #: The position of the port on the border of the box.
	_label:            Nullable[str]                   #: The text written next to the port, or ``None``.
	_labelBoundingBox: Nullable[BoundingBox2D[float]]  #: The box of the label, or ``None`` without label.

	def __init__(
		self,
		name:             Hashable,
		side:             PortSide,
		position:         Point2D[float],
		*,
		label:            Nullable[str] = None,
		labelBoundingBox: Nullable[BoundingBox2D[float]] = None,
		parent:           Nullable[VertexPlacement] = None
	) -> None:
		"""
		Initializes the placement of a named port and registers it at its vertex' placement.

		:param name:                         The name of the port, unique within its vertex.
		:param side:                         The side of the box.
		:param position:                     The position of the port on the border of the box.
		:param label:                        Optional, text written next to the port, lines separated by newlines. Default:
		                                     ``None``, no label.
		:param labelBoundingBox:             Optional, box of the label; required with parameter 'label'. Default: ``None``,
		                                     no label.
		:param parent:                       Optional, the placement of the vertex having the port. Default: ``None``, no
		                                     vertex.
		:raises ValueError:                  If parameter 'name' is None.
		:raises TypeError:                   If parameter 'name' is not hashable.
		:raises ValueError:                  If parameter 'side' is None.
		:raises TypeError:                   If parameter 'side' is not of type :class:`PortSide`.
		:raises ValueError:                  If parameter 'position' is None.
		:raises TypeError:                   If parameter 'position' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises TypeError:                   If parameter 'label' is not of type :class:`str`.
		:raises ValueError:                  If parameter 'label' is empty.
		:raises ValueError:                  If parameter 'labelBoundingBox' is None, while parameter 'label' is given.
		:raises TypeError:                   If parameter 'labelBoundingBox' is not of type
		                                     :class:`~pyTooling.Cartesian2D.BoundingBox2D`.
		:raises ValueError:                  If parameter 'labelBoundingBox' is given without parameter 'label'.
		:raises TypeError:                   If parameter 'parent' is not of type :class:`VertexPlacement`.
		:raises DuplicatePortPlacementError: If parameter 'parent' has a named port with the same name already.
		"""
		super().__init__(parent=parent)

		if name is None:
			raise ValueError("Parameter 'name' is None.")
		elif not isinstance(name, Hashable):
			ex = TypeError("Parameter 'name' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
			raise ex

		if side is None:
			raise ValueError("Parameter 'side' is None.")
		elif not isinstance(side, PortSide):
			ex = TypeError("Parameter 'side' is not of type 'PortSide'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(side)}'.")
			raise ex

		if position is None:
			raise ValueError("Parameter 'position' is None.")
		elif not isinstance(position, Point2D):
			ex = TypeError("Parameter 'position' is not of type 'Point2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(position)}'.")
			raise ex

		if label is not None:
			if not isinstance(label, str):
				ex = TypeError("Parameter 'label' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(label)}'.")
				raise ex
			elif label == "":
				raise ValueError("Parameter 'label' is empty.")

			if labelBoundingBox is None:
				raise ValueError("Parameter 'labelBoundingBox' is None, while parameter 'label' is given.")
			elif not isinstance(labelBoundingBox, BoundingBox2D):
				ex = TypeError("Parameter 'labelBoundingBox' is not of type 'BoundingBox2D'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(labelBoundingBox)}'.")
				raise ex
		elif labelBoundingBox is not None:
			raise ValueError("Parameter 'labelBoundingBox' is given without parameter 'label'.")

		self._name =             name
		self._side =             side
		self._position =         position
		self._label =            label
		self._labelBoundingBox = labelBoundingBox

		if parent is not None:
			parent._AddPort(self)

	@readonly
	def Name(self) -> Hashable:
		"""
		Read-only property to access the name of the port (:attr:`_name`).

		:returns: The name, unique within its vertex.
		"""
		return self._name

	@readonly
	def Side(self) -> PortSide:
		"""
		Read-only property to access the side of the box (:attr:`_side`).

		A route using the port leaves or enters the box perpendicular to this side.

		:returns: The side.
		"""
		return self._side

	@readonly
	def Position(self) -> Point2D[float]:
		"""
		Read-only property to access the position of the port on the border of the box (:attr:`_position`).

		:returns: The position.
		"""
		return self._position

	@readonly
	def Label(self) -> Nullable[str]:
		"""
		Read-only property to access the text written next to the port (:attr:`_label`).

		:returns: The label, lines separated by newlines, or ``None``, if the port has no label.
		"""
		return self._label

	@readonly
	def LabelBoundingBox(self) -> Nullable[BoundingBox2D[float]]:
		"""
		Read-only property to access the box of the label (:attr:`_labelBoundingBox`).

		:returns: The bounding box inside the vertex' box, or ``None``, if the port has no label.
		"""
		return self._labelBoundingBox

	@readonly
	def IsHierarchical(self) -> bool:
		"""
		Read-only property to return, if the port belongs to a compound vertex.

		:returns: ``True``, if the vertex has regions, into which a route may continue from the port.
		"""
		return self._parent is not None and self._parent.IsCompound

	@readonly
	def InnerSide(self) -> Nullable[PortSide]:
		"""
		Read-only property to return the side of a hierarchical port, where a route inside the compound vertex leaves it.

		:returns: The side opposite to :attr:`Side`, or ``None``, if the port isn't a hierarchical port.
		"""
		if self._parent is None or not self._parent.IsCompound:
			return None

		return self._OPPOSITE_SIDES[self._side]

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of the named port.

		:returns: The name, the side, the position and the label.
		"""
		label = "" if self._label is None else f" label={self._label!r}"
		return f"<PortPlacement {self._name!r} {self._side.name} {self._position!r}{label}>"


@export
class RegionPlacement(BaseWithBoundingBox[VertexPlacement]):
	"""
	A region of a compound vertex in a layout: a part of the vertex' box, which holds the layout of a subgraph.

	The regions of a compound vertex fill its box below the header row and follow each other along the ranks: below each
	other, if the ranks are columns side by side (:attr:`LayoutDirection.IsHorizontal`), else side by side. So the first
	and the last rank of each region face the border of the vertex' box.

	The region's :attr:`Layout` holds the placements and routes of the subgraph in the coordinates of the outermost
	layout.
	"""

	_PARENT_TYPE: ClassVar[tuple[type, ...]] = (VertexPlacement, )  #: A region is held by its vertex' placement.

	_graph:  Subgraph               #: The subgraph laid out in the region.
	_layout: Nullable[GraphLayout]  #: The layout of the subgraph, or ``None``, until it is registered.

	def __init__(
		self,
		graph:       Subgraph,
		boundingBox: BoundingBox2D[float],
		*,
		parent:      Nullable[VertexPlacement] = None
	) -> None:
		"""
		Initializes a region and registers it at the placement of its compound vertex.

		The region's layout is added by creating it with the region as parameter ``parent``.

		:param graph:                 The subgraph laid out in the region.
		:param boundingBox:           The box of the region.
		:param parent:                Optional, the placement of the compound vertex. Default: ``None``, no vertex.
		:raises ValueError:           If parameter 'graph' is None.
		:raises TypeError:            If parameter 'graph' is not of type :class:`~pyTooling.Graph.Subgraph`.
		:raises ValueError:           If parameter 'boundingBox' is None.
		:raises TypeError:            If parameter 'boundingBox' is not of type
		                              :class:`~pyTooling.Cartesian2D.BoundingBox2D`.
		:raises TypeError:            If parameter 'parent' is not of type :class:`VertexPlacement`.
		:raises DuplicateRegionError: If the placement given by parameter 'parent' has a region with the same subgraph.
		:raises DuplicateRegionError: If a layout enclosing the placement given by parameter 'parent' has a region with the
		                              same subgraph.
		"""
		super().__init__(boundingBox, parent=parent)

		if graph is None:
			raise ValueError("Parameter 'graph' is None.")
		elif not isinstance(graph, Subgraph):
			ex = TypeError("Parameter 'graph' is not of type 'Subgraph'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(graph)}'.")
			raise ex

		self._graph =  graph
		self._layout = None

		if parent is not None:
			parent._AddRegion(self)

	@readonly
	def Graph(self) -> Subgraph:
		"""
		Read-only property to access the subgraph laid out in the region (:attr:`_graph`).

		:returns: The subgraph.
		"""
		return self._graph

	@readonly
	def Layout(self) -> Nullable[GraphLayout]:
		"""
		Read-only property to access the layout of the region's subgraph (:attr:`_layout`).

		The layout is in the coordinates of the outermost layout, not relative to the region's box.

		:returns: The layout, or ``None``, if no layout was added.
		"""
		return self._layout

	def _SetLayout(self, layout: GraphLayout) -> None:
		"""
		Register the layout, which names this region as its parent.

		:param layout:                The layout.
		:raises DuplicateRegionError: If the region has a layout already.
		:raises LayoutError:          If the layout isn't a layout of the region's subgraph.
		"""
		if self._layout is not None:
			ex = DuplicateRegionError("Region has a layout already.")
			ex.add_note(f"Got region {self!r}.")
			raise ex
		elif layout._graph is not self._graph:
			ex = LayoutError("Layout isn't a layout of the region's subgraph.")
			ex.add_note(f"Got a layout of graph '{layout._graph}'.")
			ex.add_note(f"Expected a layout of subgraph '{self._graph}'.")
			raise ex

		self._layout = layout

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of the region.

		:returns: The subgraph's name and the bounding box.
		"""
		return f"<RegionPlacement '{self._graph}' {self._boundingBox!r}>"


@export
class EdgeRoute(Base["GraphLayout"]):
	"""
	The route of an edge in a layout: the points of a polyline from the source's box to the destination's box.

	The first point is on the border of the source's box, the last point on the border of the destination's box, so a
	drawer puts the arrowhead at the last point; an end at a vertex left out of the layout is at the edge's
	:class:`BorderPortPlacement` on the layout's frame. An end at a group's vertex, which meets the group's top side from
	the inside, is on the separator below the group's header (:attr:`GroupPlacement.Header`), inside the vertex' box.
	These points are the route's ports: the route leaves the source's box at side :attr:`SourceSide` and enters the
	destination's box at side :attr:`DestinationSide`; an end at a named port names it (:attr:`SourcePort`,
	:attr:`DestinationPort`). An edge reversed to break a cycle (:attr:`IsReversed`) is still routed from its source to
	its destination.

	With compound vertices, a link is routed, too: :attr:`Edge` is the link, and the route is in the innermost layout
	placing both ends, directly or in regions. It crosses the box of each compound vertex holding one end. An end at the
	compound vertex holding the other end is at the box from the inside, at a named port, or, on the box' top side without
	a named port, on the separator below the header row.

	Edges merged into a bus share a part of their routes; the points, where a route branches off another one of its bus,
	are the route's :attr:`Junctions`, which a drawer marks with a dot.

	An edge's labels are :class:`EdgeLabelPlacement` objects (:attr:`Labels`), each a text and its box beside the route.
	"""

	_edge:             Union[_Edge, Link]              #: The routed edge or link.
	_points:           tuple[Point2D[float], ...]      #: The points of the route, from source to destination.
	_reversed:         bool                            #: If ``True``, the edge was reversed to break a cycle.
	_sourceSide:       PortSide                        #: The side of the source's box, where the route leaves it.
	_destinationSide:  PortSide                        #: The side of the destination's box, where the route enters it.
	_sourcePort:       Nullable[PortPlacement]         #: Named port of the source, where it starts, or ``None``.
	_destinationPort:  Nullable[PortPlacement]         #: Named port of the destination, where it ends, or ``None``.
	_junctions:        tuple[Point2D[float], ...]      #: Points, where the route branches off another route of its bus.
	_labels:           list[EdgeLabelPlacement]        #: The labels of the edge, in the order they were added.

	def __init__(
		self,
		edge:             Union[_Edge, Link],
		points:           Iterable[Point2D[float]],
		isReversed:       bool = False,
		*,
		sourceSide:       Nullable[PortSide] = None,
		destinationSide:  Nullable[PortSide] = None,
		sourcePort:       Nullable[PortPlacement] = None,
		destinationPort:  Nullable[PortPlacement] = None,
		junctions:        Nullable[Iterable[Point2D[float]]] = None,
		parent:           Nullable[GraphLayout] = None
	) -> None:
		"""
		Initializes the route of an edge and registers it at its layout.

		:param edge:                  The routed edge or link.
		:param points:                The points of the route, from source to destination.
		:param isReversed:            Optional, if ``True``, the edge points against the ranks' direction, because it
		                              was reversed to break a cycle. Default: ``False``.
		:param sourceSide:            Optional, the side of the source's box, where the route leaves it. Default:
		                              ``None``, the side of parameter 'sourcePort', else the side the first line of the
		                              route points to.
		:param destinationSide:       Optional, the side of the destination's box, where the route enters it. Default:
		                              ``None``, the side of parameter 'destinationPort', else the side the last line of
		                              the route comes from.
		:param sourcePort:            Optional, the named port of the source, where the route starts, at its first point.
		                              Default: ``None``, the route starts at no named port.
		:param destinationPort:       Optional, the named port of the destination, where the route ends, at its last
		                              point. Default: ``None``, the route ends at no named port.
		:param junctions:             Optional, points, where the route branches off another route of its bus. Default:
		                              ``None``, no junction.
		:param parent:                Optional, the layout holding the route. Default: ``None``, no layout.
		:raises ValueError:           If parameter 'edge' is None.
		:raises TypeError:            If parameter 'edge' is not of type :class:`~pyTooling.Graph.Edge` or
		                              :class:`~pyTooling.Graph.Link`.
		:raises ValueError:           If parameter 'points' is None.
		:raises TypeError:            If parameter 'points' is not iterable.
		:raises ValueError:           If an element of parameter 'points' is None.
		:raises TypeError:            If an element of parameter 'points' is not of type
		                              :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:           If parameter 'points' has fewer than 2 points.
		:raises ValueError:           If parameter 'isReversed' is None.
		:raises TypeError:            If parameter 'isReversed' is not of type :class:`bool`.
		:raises TypeError:            If parameter 'sourceSide' is not of type :class:`PortSide`.
		:raises LayoutError:          If parameter 'sourceSide' differs from the side of parameter 'sourcePort'.
		:raises TypeError:            If parameter 'destinationSide' is not of type :class:`PortSide`.
		:raises LayoutError:          If parameter 'destinationSide' differs from the side of parameter
		                              'destinationPort'.
		:raises TypeError:            If parameter 'sourcePort' is not of type :class:`PortPlacement`.
		:raises LayoutError:          If parameter 'sourcePort' is not a named port of the edge's source's placement.
		:raises LayoutError:          If parameter 'sourcePort' is not at the first point of the route.
		:raises NotInSameLayoutError: If parameter 'sourcePort' is a port of a placement neither in the layout given
		                              by parameter 'parent', nor in one of its regions.
		:raises TypeError:            If parameter 'destinationPort' is not of type :class:`PortPlacement`.
		:raises LayoutError:          If parameter 'destinationPort' is not a named port of the edge's destination's
		                              placement.
		:raises LayoutError:          If parameter 'destinationPort' is not at the last point of the route.
		:raises NotInSameLayoutError: If parameter 'destinationPort' is a port of a placement neither in the layout given
		                              by parameter 'parent', nor in one of its regions.
		:raises TypeError:            If parameter 'junctions' is not iterable.
		:raises TypeError:            If an element of parameter 'junctions' is not of type
		                              :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises TypeError:            If parameter 'parent' is not of type :class:`GraphLayout`.
		:raises DuplicateRouteError:  If the layout given by parameter 'parent' routes the edge already.
		:raises LayoutError:          If the layout given by parameter 'parent' neither places a vertex of the edge, also
		                              not in one of its regions, nor has a border port for the edge's end at it.
		"""
		super().__init__(parent=parent)

		if edge is None:
			raise ValueError("Parameter 'edge' is None.")
		elif not isinstance(edge, (Edge, Link)):
			ex = TypeError("Parameter 'edge' is not of type 'Edge' or 'Link'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(edge)}'.")
			raise ex

		if points is None:
			raise ValueError("Parameter 'points' is None.")
		elif not isinstance(points, Iterable):
			ex = TypeError("Parameter 'points' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(points)}'.")
			raise ex

		pointList = []
		for point in points:
			if point is None:
				raise ValueError("Element of parameter 'points' is None.")
			elif not isinstance(point, Point2D):
				ex = TypeError("Element of parameter 'points' is not of type 'Point2D'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(point)}'.")
				raise ex

			pointList.append(point)

		if len(pointList) < 2:
			ex = ValueError("Parameter 'points' has fewer than 2 points.")
			ex.add_note(f"Got {len(pointList)} points.")
			raise ex

		if isReversed is None:
			raise ValueError("Parameter 'isReversed' is None.")
		elif not isinstance(isReversed, bool):
			ex = TypeError("Parameter 'isReversed' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(isReversed)}'.")
			raise ex

		for name, side in (
			("sourceSide",      sourceSide),
			("destinationSide", destinationSide)
		):
			if side is not None and not isinstance(side, PortSide):
				ex = TypeError(f"Parameter '{name}' is not of type 'PortSide'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(side)}'.")
				raise ex

		for name, port, end, vertex in (
			("sourcePort",      sourcePort,      "source",      edge._source),
			("destinationPort", destinationPort, "destination", edge._destination)
		):
			if port is not None:
				if not isinstance(port, PortPlacement):
					ex = TypeError(f"Parameter '{name}' is not of type 'PortPlacement'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(port)}'.")
					raise ex
				elif port._parent is None or port._parent._vertex is not vertex:
					ex = LayoutError(f"Port isn't a named port of the edge's {end}.")
					ex.add_note(f"Got port {port._name!r} of placement {port._parent!r}.")
					ex.add_note(f"Expected a port of vertex {vertex!r}.")
					raise ex from ValueError(f"Parameter '{name}' is not a named port of the edge's {end}.")

		for name, port, sideName, side, point, place in (
			("sourcePort",      sourcePort,      "sourceSide",      sourceSide,      pointList[0],  "first"),
			("destinationPort", destinationPort, "destinationSide", destinationSide, pointList[-1], "last")
		):
			if port is not None:
				if side is not None and side is not port._side:
					ex = LayoutError(f"Side at the {place} point of the route differs from the side of its port.")
					ex.add_note(f"Got side '{side.name}'.")
					ex.add_note(f"Expected side '{port._side.name}' of port {port._name!r}.")
					raise ex from ValueError(f"Parameter '{sideName}' differs from the side of parameter '{name}'.")
				elif point._x != port._position._x or point._y != port._position._y:
					ex = LayoutError(f"Port isn't at the {place} point of the route.")
					ex.add_note(f"Got port {port._name!r} at ({port._position._x}, {port._position._y}).")
					ex.add_note(f"Expected the {place} point ({point._x}, {point._y}).")
					raise ex from ValueError(f"Parameter '{name}' is not at the {place} point of the route.")

		junctionList = []
		if junctions is not None:
			if not isinstance(junctions, Iterable):
				ex = TypeError("Parameter 'junctions' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(junctions)}'.")
				raise ex

			for junction in junctions:
				if not isinstance(junction, Point2D):
					ex = TypeError("Element of parameter 'junctions' is not of type 'Point2D'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(junction)}'.")
					raise ex

				junctionList.append(junction)

		for name, port in (
			("sourcePort",      sourcePort),
			("destinationPort", destinationPort)
		):
			if port is None:
				continue

			layout = port._parent._parent
			if layout is not parent and (layout is None or parent not in layout._IterateEnclosing()):
				ex = NotInSameLayoutError(f"Port of parameter '{name}' and the route are not in the same layout.")
				ex.add_note(f"Got port {port._name!r} of a placement in layout {port._parent._parent!r}.")
				ex.add_note(f"Expected a port of a placement in layout {parent!r}.")
				raise ex

		if sourceSide is None:
			sourceSide = self._Heading(pointList) if sourcePort is None else sourcePort._side

		if destinationSide is None:
			destinationSide = self._Heading(pointList[::-1]) if destinationPort is None else destinationPort._side

		self._edge =            edge
		self._points =          tuple(pointList)
		self._reversed =        isReversed
		self._sourceSide =      sourceSide
		self._destinationSide = destinationSide
		self._sourcePort =      sourcePort
		self._destinationPort = destinationPort
		self._junctions =       tuple(junctionList)
		self._labels =          []

		if parent is not None:
			parent._AddRoute(self)

	@readonly
	def Edge(self) -> Union[_Edge, Link]:
		"""
		Read-only property to access the routed edge (:attr:`_edge`).

		:returns: The edge, or the link between vertices of different levels.
		"""
		return self._edge

	@readonly
	def Points(self) -> tuple[Point2D[float], ...]:
		"""
		Read-only property to access the points of the route (:attr:`_points`).

		:returns: A tuple containing the points, from the source's box to the destination's box.
		"""
		return self._points

	@readonly
	def Start(self) -> Point2D[float]:
		"""
		Read-only property to return the first point of the route, on the border of the source's box.

		:returns: The start point.
		"""
		return self._points[0]

	@readonly
	def End(self) -> Point2D[float]:
		"""
		Read-only property to return the last point of the route, on the border of the destination's box.

		:returns: The end point.
		"""
		return self._points[-1]

	@readonly
	def IsReversed(self) -> bool:
		"""
		Read-only property to access, if the edge was reversed to break a cycle (:attr:`_reversed`).

		A reversed edge points against the direction of the ranks, but is still routed from its source to its destination.

		:returns: ``True``, if the edge was reversed.
		"""
		return self._reversed

	@readonly
	def SourceSide(self) -> PortSide:
		"""
		Read-only property to access the side of the source's box, where the route leaves it (:attr:`_sourceSide`).

		The route's first line leaves the box perpendicular to this side, at :attr:`Start`.

		:returns: The side.
		"""
		return self._sourceSide

	@readonly
	def DestinationSide(self) -> PortSide:
		"""
		Read-only property to access the side of the destination's box, where the route enters it
		(:attr:`_destinationSide`).

		The route's last line enters the box perpendicular to this side, at :attr:`End`.

		:returns: The side.
		"""
		return self._destinationSide

	@readonly
	def SourcePort(self) -> Nullable[PortPlacement]:
		"""
		Read-only property to access the named port of the source, where the route starts (:attr:`_sourcePort`).

		:returns: The named port, or ``None``, if the route starts at no named port.
		"""
		return self._sourcePort

	@readonly
	def DestinationPort(self) -> Nullable[PortPlacement]:
		"""
		Read-only property to access the named port of the destination, where the route ends (:attr:`_destinationPort`).

		:returns: The named port, or ``None``, if the route ends at no named port.
		"""
		return self._destinationPort

	@readonly
	def Junctions(self) -> tuple[Point2D[float], ...]:
		"""
		Read-only property to access the points, where the route branches off another route of its bus
		(:attr:`_junctions`).

		:returns: A tuple containing the junctions; empty, if the route isn't part of a bus or branches off nowhere.
		"""
		return self._junctions

	@readonly
	def Labels(self) -> list[EdgeLabelPlacement]:
		"""
		Read-only property to access the labels of the edge (:attr:`_labels`).

		A label is added by creating it with the route as parameter ``parent``.

		:returns: The labels, in the order they were added; empty, if the edge has no label.
		"""
		return self._labels

	@readonly
	def IsSelfLoop(self) -> bool:
		"""
		Read-only property to return, if the edge starts and ends at the same vertex.

		:returns: ``True``, if the edge is a self-loop.
		"""
		return self._edge._source is self._edge._destination

	@readonly
	def BoundingBox(self) -> BoundingBox2D[float]:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing the route's points.

		:returns: A new bounding box.
		"""
		return BoundingBox2D.FromPoints(self._points)

	def _AddLabel(self, label: EdgeLabelPlacement) -> None:
		"""
		Register a label, which names this route as its parent.

		:param label: The label.
		"""
		self._labels.append(label)

	@staticmethod
	def _Heading(points: list[Point2D[float]]) -> PortSide:
		"""
		Return the side of a box at the first point, which the line to the next distinct point leaves.

		The longer of the line's horizontal and vertical extent decides; a route without length leaves the north side.

		:param points: The points of a route, starting at the box' border.
		:returns:      The side.
		"""
		start = points[0]
		dx =    0.0
		dy =    0.0
		for point in points[1:]:
			dx = point._x - start._x
			dy = point._y - start._y
			if dx != 0 or dy != 0:
				break

		if abs(dx) > abs(dy):
			return PortSide.East if dx > 0 else PortSide.West

		return PortSide.South if dy > 0 else PortSide.North

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of the route.

		:returns: The source's and destination's IDs and the number of points.
		"""
		return (
			f"<EdgeRoute {self._edge._source._id!r} -> {self._edge._destination._id!r} points={len(self._points)}"
			f"{' reversed' if self._reversed else ''}>"
		)


@export
class EdgeLabelPlacement(BaseWithBoundingBox[EdgeRoute]):
	"""
	A label of an edge in a layout: its text and the box beside the edge's route, which a drawer writes the text into.

	The box is as large as the text in the layout's font.
	"""

	_PARENT_TYPE: ClassVar[tuple[type, ...]] = (EdgeRoute, )  #: An edge's label is held by the edge's route.

	_label: str  #: The text of the label, lines separated by newlines.

	def __init__(self, label: str, boundingBox: BoundingBox2D[float], *, parent: Nullable[EdgeRoute] = None) -> None:
		"""
		Initializes the placement of an edge's label and registers it at the edge's route.

		:param label:       The text of the label, lines separated by newlines.
		:param boundingBox: The box of the label.
		:param parent:      Optional, the route of the edge having the label. Default: ``None``, no route.
		:raises ValueError: If parameter 'label' is None.
		:raises TypeError:  If parameter 'label' is not of type :class:`str`.
		:raises ValueError: If parameter 'label' is empty.
		:raises ValueError: If parameter 'boundingBox' is None.
		:raises TypeError:  If parameter 'boundingBox' is not of type :class:`~pyTooling.Cartesian2D.BoundingBox2D`.
		:raises TypeError:  If parameter 'parent' is not of type :class:`EdgeRoute`.
		"""
		super().__init__(boundingBox, parent=parent)

		if label is None:
			raise ValueError("Parameter 'label' is None.")
		elif not isinstance(label, str):
			ex = TypeError("Parameter 'label' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(label)}'.")
			raise ex
		elif label == "":
			raise ValueError("Parameter 'label' is empty.")

		self._label = label

		if parent is not None:
			parent._AddLabel(self)

	@readonly
	def Label(self) -> str:
		"""
		Read-only property to access the text of the label (:attr:`_label`).

		:returns: The text, lines separated by newlines.
		"""
		return self._label

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of the edge's label.

		:returns: The text and the bounding box.
		"""
		return f"<EdgeLabelPlacement {self._label!r} {self._boundingBox!r}>"


@export
class GroupPlacement(BaseWithBoundingBox["GraphLayout"]):
	"""
	The box of a group of vertices in a layout: a frame around the group's vertices and subgroups, with a label.

	A group is named by its path, e.g. ``lib_utilities/utilities_pkg``: the path of its enclosing group, a slash and its
	own name, which is its label. The label is written in the box' upper left corner.

	A group may have a vertex, which is drawn as the group's frame, like a composite state around its nested state
	machine: the vertex' placement has the group's box, and its label is written in the box' upper left corner instead.
	The frame's header, a UML composite state's name compartment, holds the label; a separator across the frame closes
	it, :attr:`Header` below the box' top.
	"""

	_path:   str                #: The group's path.
	_vertex: Nullable[_Vertex]  #: The vertex drawn as the group's frame, or ``None``.
	_header: Nullable[float]    #: Height of the header with the vertex' label, above the separator, or ``None``.

	def __init__(
		self,
		path:        str,
		boundingBox: BoundingBox2D[float],
		*,
		vertex:      Nullable[_Vertex] = None,
		header:      Nullable[float] = None,
		parent:      Nullable[GraphLayout] = None
	) -> None:
		"""
		Initializes the placement of a group and registers it at its layout.

		:param path:                  The group's path, its names separated by slashes.
		:param boundingBox:           The box of the group.
		:param vertex:                Optional, the vertex drawn as the group's frame. Default: ``None``, no vertex.
		:param header:                Optional, height of the header with the vertex' label: the distance of the
		                              separator below the box' top. Default: ``None``, no separator.
		:param parent:                Optional, the layout holding the placement. Default: ``None``, no layout.
		:raises ValueError:           If parameter 'path' is None.
		:raises TypeError:            If parameter 'path' is not of type :class:`str`.
		:raises ValueError:           If parameter 'path' is empty.
		:raises ValueError:           If parameter 'boundingBox' is None.
		:raises TypeError:            If parameter 'boundingBox' is not of type
		                              :class:`~pyTooling.Cartesian2D.BoundingBox2D`.
		:raises TypeError:            If parameter 'vertex' is not of type :class:`~pyTooling.Graph.Vertex`.
		:raises TypeError:            If parameter 'header' is not of type :class:`float` or :class:`int`.
		:raises ValueError:           If parameter 'header' is given without parameter 'vertex'. |br|
		                              Only a group's vertex has a header with a separator.
		:raises ValueError:           If parameter 'header' isn't positive or exceeds the box' height.
		:raises TypeError:            If parameter 'parent' is not of type :class:`GraphLayout`.
		:raises NotInSameLayoutError: If the vertex of parameter 'vertex' isn't placed in the layout given by parameter
		                              'parent'. |br|
		                              Create the vertex' placement first.
		:raises DuplicateGroupError:  If the layout given by parameter 'parent' places the group already.
		"""
		super().__init__(boundingBox, parent=parent)

		if path is None:
			raise ValueError("Parameter 'path' is None.")
		elif not isinstance(path, str):
			ex = TypeError("Parameter 'path' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(path)}'.")
			raise ex
		elif path == "":
			raise ValueError("Parameter 'path' is empty.")

		if vertex is not None:
			if not isinstance(vertex, Vertex):
				ex = TypeError("Parameter 'vertex' is not of type 'Vertex'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(vertex)}'.")
				raise ex
			elif parent is not None and vertex not in parent._placements:
				ex = NotInSameLayoutError("Vertex of parameter 'vertex' isn't placed in the layout of parameter 'parent'.")
				ex.add_note(f"Got vertex {vertex!r}.")
				ex.add_note("Create the vertex' placement first.")
				raise ex

		if header is not None:
			if not isinstance(header, (float, int)):
				ex = TypeError("Parameter 'header' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(header)}'.")
				raise ex
			elif vertex is None:
				ex = ValueError("Parameter 'header' is given without parameter 'vertex'.")
				ex.add_note("Only a group's vertex has a header with a separator.")
				raise ex
			elif not 0 < header <= boundingBox._maxY - boundingBox._minY:
				ex = ValueError("Parameter 'header' isn't positive or exceeds the box' height.")
				ex.add_note(f"Got value '{header}'.")
				ex.add_note(f"Got height '{boundingBox._maxY - boundingBox._minY}' of the box.")
				raise ex

		self._path =   path
		self._vertex = vertex
		self._header = header

		if parent is not None:
			parent._AddGroup(self)

	@readonly
	def Path(self) -> str:
		"""
		Read-only property to access the group's path (:attr:`_path`).

		:returns: The path, its names separated by slashes.
		"""
		return self._path

	@readonly
	def Label(self) -> str:
		"""
		Read-only property to return the group's label: the last name of its path.

		:returns: The label.
		"""
		return self._path.rsplit("/", 1)[-1]

	@readonly
	def Vertex(self) -> Nullable[_Vertex]:
		"""
		Read-only property to access the vertex drawn as the group's frame (:attr:`_vertex`).

		The vertex' placement has the group's box; edges to and from the vertex end at the group's border, or at the
		separator below the header (:attr:`Header`).

		:returns: The vertex, or ``None``, if the group has no vertex.
		"""
		return self._vertex

	@readonly
	def Header(self) -> Nullable[float]:
		"""
		Read-only property to access the height of the header with the vertex' label (:attr:`_header`).

		The header is a UML composite state's name compartment: a separator across the frame closes it, this distance below
		the box' top. An edge between the group's vertex and a member of the group, which ends at the frame's top side from
		the inside, ends at the separator.

		:returns: The height, or ``None``, if the group has no separator.
		"""
		return self._header

	@readonly
	def Depth(self) -> int:
		"""
		Read-only property to return the number of groups enclosing the group.

		:returns: ``0`` for a group on the top level.
		"""
		return self._path.count("/")

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of the placement.

		:returns: The path and the bounding box.
		"""
		return f"<GroupPlacement {self._path!r} {self._boundingBox!r}>"


@export
class BorderPortPlacement(Base["GraphLayout"]):
	"""
	A port on the frame of a layout, where an edge to a vertex left out of the layout ends, like an off-page connector.

	The port is named after the vertex left out: its :attr:`Label` is written into :attr:`LabelBoundingBox`, which is
	outside the frame, beyond the port. The edge's route starts (the source is left out) or ends (the destination is left
	out) at :attr:`Position`.
	"""

	_edge:             _Edge                  #: The edge ending at the port.
	_end:              EdgeEnd                #: The edge's end at the vertex left out.
	_label:            str                    #: The label of the vertex left out, lines separated by newlines.
	_side:             PortSide               #: The side of the frame.
	_position:         Point2D[float]         #: The position of the port on the frame.
	_labelBoundingBox: BoundingBox2D[float]   #: The box of the label.

	def __init__(
		self,
		edge:             _Edge,
		end:              EdgeEnd,
		label:            str,
		side:             PortSide,
		position:         Point2D[float],
		labelBoundingBox: BoundingBox2D[float],
		*,
		parent:           Nullable[GraphLayout] = None
	) -> None:
		"""
		Initializes the placement of a border port and registers it at its layout.

		:param edge:                      The edge ending at the port.
		:param end:                       The edge's end at the vertex left out.
		:param label:                     The label of the vertex left out, lines separated by newlines.
		:param side:                      The side of the frame.
		:param position:                  The position of the port on the frame.
		:param labelBoundingBox:          The box of the label.
		:param parent:                    Optional, the layout holding the port. Default: ``None``, no layout.
		:raises ValueError:               If parameter 'edge' is None.
		:raises TypeError:                If parameter 'edge' is not of type :class:`~pyTooling.Graph.Edge`.
		:raises ValueError:               If parameter 'end' is None.
		:raises TypeError:                If parameter 'end' is not of type :class:`EdgeEnd`.
		:raises ValueError:               If parameter 'label' is None.
		:raises TypeError:                If parameter 'label' is not of type :class:`str`.
		:raises ValueError:               If parameter 'side' is None.
		:raises TypeError:                If parameter 'side' is not of type :class:`PortSide`.
		:raises ValueError:               If parameter 'position' is None.
		:raises TypeError:                If parameter 'position' is not of type :class:`~pyTooling.Cartesian2D.Point2D`.
		:raises ValueError:               If parameter 'labelBoundingBox' is None.
		:raises TypeError:                If parameter 'labelBoundingBox' is not of type
		                                  :class:`~pyTooling.Cartesian2D.BoundingBox2D`.
		:raises TypeError:                If parameter 'parent' is not of type :class:`GraphLayout`.
		:raises LayoutError:              If the layout given by parameter 'parent' has no frame.
		:raises DuplicateBorderPortError: If the layout given by parameter 'parent' has a border port for the edge
		                                  already.
		:raises LayoutError:              If the layout given by parameter 'parent' places the vertex at the edge's end
		                                  given by parameter 'end'.
		:raises LayoutError:              If the layout given by parameter 'parent' doesn't place the vertex at the edge's
		                                  other end.
		"""
		super().__init__(parent=parent)

		if edge is None:
			raise ValueError("Parameter 'edge' is None.")
		elif not isinstance(edge, Edge):
			ex = TypeError("Parameter 'edge' is not of type 'Edge'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(edge)}'.")
			raise ex

		if end is None:
			raise ValueError("Parameter 'end' is None.")
		elif not isinstance(end, EdgeEnd):
			ex = TypeError("Parameter 'end' is not of type 'EdgeEnd'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(end)}'.")
			raise ex

		if label is None:
			raise ValueError("Parameter 'label' is None.")
		elif not isinstance(label, str):
			ex = TypeError("Parameter 'label' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(label)}'.")
			raise ex

		if side is None:
			raise ValueError("Parameter 'side' is None.")
		elif not isinstance(side, PortSide):
			ex = TypeError("Parameter 'side' is not of type 'PortSide'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(side)}'.")
			raise ex

		if position is None:
			raise ValueError("Parameter 'position' is None.")
		elif not isinstance(position, Point2D):
			ex = TypeError("Parameter 'position' is not of type 'Point2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(position)}'.")
			raise ex

		if labelBoundingBox is None:
			raise ValueError("Parameter 'labelBoundingBox' is None.")
		elif not isinstance(labelBoundingBox, BoundingBox2D):
			ex = TypeError("Parameter 'labelBoundingBox' is not of type 'BoundingBox2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(labelBoundingBox)}'.")
			raise ex

		self._edge =             edge
		self._end =              end
		self._label =            label
		self._side =             side
		self._position =         position
		self._labelBoundingBox = labelBoundingBox

		if parent is not None:
			parent._AddBorderPort(self)

	@readonly
	def Edge(self) -> _Edge:
		"""
		Read-only property to access the edge ending at the port (:attr:`_edge`).

		:returns: The edge.
		"""
		return self._edge

	@readonly
	def End(self) -> EdgeEnd:
		"""
		Read-only property to access the edge's end at the vertex left out (:attr:`_end`).

		:returns: :attr:`EdgeEnd.Source <EdgeEnd.Source>` for an edge from the vertex left out, else
		          :attr:`EdgeEnd.Destination <EdgeEnd.Destination>`.
		"""
		return self._end

	@readonly
	def Vertex(self) -> _Vertex:
		"""
		Read-only property to return the vertex left out of the layout, after which the port is named.

		:returns: The edge's source or destination, as :attr:`End` says.
		"""
		return self._edge._source if self._end is EdgeEnd.Source else self._edge._destination

	@readonly
	def Label(self) -> str:
		"""
		Read-only property to access the label of the vertex left out (:attr:`_label`).

		:returns: The text, lines separated by newlines.
		"""
		return self._label

	@readonly
	def Side(self) -> PortSide:
		"""
		Read-only property to access the side of the frame (:attr:`_side`).

		The route leaves or enters the frame perpendicular to this side.

		:returns: The side.
		"""
		return self._side

	@readonly
	def Position(self) -> Point2D[float]:
		"""
		Read-only property to access the position of the port on the frame (:attr:`_position`).

		:returns: The position.
		"""
		return self._position

	@readonly
	def LabelBoundingBox(self) -> BoundingBox2D[float]:
		"""
		Read-only property to access the box of the label (:attr:`_labelBoundingBox`).

		:returns: The bounding box, outside the frame.
		"""
		return self._labelBoundingBox

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of the border port.

		:returns: The label, the side and the position.
		"""
		return f"<BorderPortPlacement {self._label!r} {self._side.name} {self._position!r}>"


@export
class GraphLayout(Base[RegionPlacement]):
	"""
	The layout of a graph or of a part of it: a placement per vertex and a route per edge.

	A layout lists its placements and routes in the order they were added; a layout algorithm adds them in the order of
	the graph's vertices and edges, so the same graph gives the same layout. Edges, which a part of a graph cuts, are
	listed in :attr:`OmittedEdges`; they are routed only, if the layout has a :attr:`Frame`: each to a
	:class:`BorderPortPlacement` on it.

	A compound vertex' placement holds the layouts of its subgraphs in its :attr:`VertexPlacement.Regions`; the
	:attr:`Parent` of such a layout is its :class:`RegionPlacement`.
	"""

	_PARENT_TYPE: ClassVar[tuple[type, ...]] = (RegionPlacement, )  #: The layout of a subgraph is held by its region.

	_graph:        BaseGraph                           #: The graph or subgraph, which was laid out.
	_direction:    LayoutDirection                     #: The direction of the ranks.
	_font:         _Font                               #: The font, the boxes were sized for.
	_arrowLength:  float                               #: The room of an arrowhead, which the layout reserved.
	_placements:   dict[Vertex, VertexPlacement]       #: The placements, by vertex, in insertion order.
	_routes:       dict[Union[Edge, Link], EdgeRoute]  #: The routes, by edge, in insertion order.
	_groups:       dict[str, GroupPlacement]           #: The groups, by path, in insertion order.
	_omittedEdges: tuple[Union[Edge, Link], ...]       #: Edges to a vertex left out, and links, which aren't routed.
	_frame:        Nullable[BoundingBox2D[float]]      #: The frame around the layout, or ``None``.
	_borderPorts:  dict[Edge, BorderPortPlacement]     #: The border ports, by edge, in insertion order.
	_regions:      dict[Subgraph, RegionPlacement]     #: The regions in this layout, also nested ones, by subgraph.

	def __init__(
		self,
		graph:        BaseGraph,
		direction:    LayoutDirection,
		font:         _Font,
		arrowLength:  float,
		omittedEdges: Nullable[Iterable[Union[Edge, Link]]] = None,
		frame:        Nullable[BoundingBox2D[float]] = None,
		*,
		parent:       Nullable[RegionPlacement] = None
	) -> None:
		"""
		Initializes an empty layout of a graph, and registers the layout of a subgraph at its region.

		:param graph:                 The graph or subgraph, which is laid out.
		:param direction:             The direction of the ranks.
		:param font:                  The font, the boxes are sized for.
		:param arrowLength:           The room of an arrowhead along its edge, which the layout reserves.
		:param omittedEdges:          Optional, edges between a laid out vertex and a vertex, which was left out, and links,
		                              which aren't routed. Default: ``None``, no edge was left out.
		:param frame:                 Optional, the frame around the layout, which holds the border ports. Default:
		                              ``None``, no frame.
		:param parent:                Optional, the region of a compound vertex, which holds the layout. Default:
		                              ``None``, no region.
		:raises ValueError:           If parameter 'graph' is None.
		:raises TypeError:            If parameter 'graph' is not of type :class:`~pyTooling.Graph.BaseGraph`.
		:raises ValueError:           If parameter 'direction' is None.
		:raises TypeError:            If parameter 'direction' is not of type :class:`LayoutDirection`.
		:raises ValueError:           If parameter 'font' is None.
		:raises TypeError:            If parameter 'font' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Font`.
		:raises ValueError:           If parameter 'arrowLength' is None.
		:raises TypeError:            If parameter 'arrowLength' is not of type :class:`float` or :class:`int`.
		:raises ValueError:           If parameter 'arrowLength' isn't positive.
		:raises TypeError:            If parameter 'omittedEdges' is not iterable.
		:raises TypeError:            If an element of parameter 'omittedEdges' is not of type
		                              :class:`~pyTooling.Graph.Edge` or :class:`~pyTooling.Graph.Link`.
		:raises TypeError:            If parameter 'frame' is not of type :class:`~pyTooling.Cartesian2D.BoundingBox2D`.
		:raises TypeError:            If parameter 'parent' is not of type :class:`RegionPlacement`.
		:raises DuplicateRegionError: If the region given by parameter 'parent' has a layout already.
		:raises LayoutError:          If the region given by parameter 'parent' holds another subgraph.
		"""
		super().__init__(parent=parent)

		if graph is None:
			raise ValueError("Parameter 'graph' is None.")
		elif not isinstance(graph, BaseGraph):
			ex = TypeError("Parameter 'graph' is not of type 'BaseGraph'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(graph)}'.")
			raise ex

		if direction is None:
			raise ValueError("Parameter 'direction' is None.")
		elif not isinstance(direction, LayoutDirection):
			ex = TypeError("Parameter 'direction' is not of type 'LayoutDirection'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(direction)}'.")
			raise ex

		if font is None:
			raise ValueError("Parameter 'font' is None.")
		elif not isinstance(font, Font):
			ex = TypeError("Parameter 'font' is not of type 'Font'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(font)}'.")
			raise ex

		if arrowLength is None:
			raise ValueError("Parameter 'arrowLength' is None.")
		elif not isinstance(arrowLength, (float, int)):
			ex = TypeError("Parameter 'arrowLength' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(arrowLength)}'.")
			raise ex
		elif arrowLength <= 0:
			ex = ValueError("Parameter 'arrowLength' isn't positive.")
			ex.add_note(f"Got value '{arrowLength}'.")
			raise ex

		edgeList = []
		if omittedEdges is not None:
			if not isinstance(omittedEdges, Iterable):
				ex = TypeError("Parameter 'omittedEdges' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(omittedEdges)}'.")
				raise ex

			for edge in omittedEdges:
				if not isinstance(edge, (Edge, Link)):
					ex = TypeError("Element of parameter 'omittedEdges' is not of type 'Edge' or 'Link'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(edge)}'.")
					raise ex

				edgeList.append(edge)

		if frame is not None and not isinstance(frame, BoundingBox2D):
			ex = TypeError("Parameter 'frame' is not of type 'BoundingBox2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(frame)}'.")
			raise ex

		self._graph =        graph
		self._direction =    direction
		self._font =         font
		self._arrowLength =  arrowLength
		self._placements =   {}
		self._routes =       {}
		self._groups =       {}
		self._omittedEdges = tuple(edgeList)
		self._frame =        frame
		self._borderPorts =  {}
		self._regions =      {}

		if parent is not None:
			parent._SetLayout(self)

	@readonly
	def Graph(self) -> BaseGraph:
		"""
		Read-only property to access the graph or subgraph, which was laid out (:attr:`_graph`).

		:returns: The graph.
		"""
		return self._graph

	@readonly
	def Direction(self) -> LayoutDirection:
		"""
		Read-only property to access the direction of the ranks (:attr:`_direction`).

		:returns: The layout direction.
		"""
		return self._direction

	@readonly
	def Font(self) -> _Font:
		"""
		Read-only property to access the font, the boxes were sized for (:attr:`_font`).

		A drawer writes the labels in this font, so they fit into their boxes.

		:returns: The font.
		"""
		return self._font

	@readonly
	def ArrowLength(self) -> float:
		"""
		Read-only property to access the room of an arrowhead, which the layout reserved (:attr:`_arrowLength`).

		A drawer draws the arrowheads at most this long, so they fit into the room between a box and the nearest
		horizontal line.

		:returns: The length of an arrowhead along its edge.
		"""
		return self._arrowLength

	@readonly
	def Placements(self) -> tuple[VertexPlacement, ...]:
		"""
		Read-only property to return the placements of the vertices (:attr:`_placements`).

		:returns: A tuple containing the placements, in the order they were added.
		"""
		return tuple(self._placements.values())

	@readonly
	def PlacementCount(self) -> int:
		"""
		Read-only property to return the number of placed vertices.

		:returns: The number of placements.
		"""
		return len(self._placements)

	@readonly
	def Routes(self) -> tuple[EdgeRoute, ...]:
		"""
		Read-only property to return the routes of the edges (:attr:`_routes`).

		:returns: A tuple containing the routes, in the order they were added.
		"""
		return tuple(self._routes.values())

	@readonly
	def RouteCount(self) -> int:
		"""
		Read-only property to return the number of routed edges.

		:returns: The number of routes.
		"""
		return len(self._routes)

	@readonly
	def OmittedEdges(self) -> tuple[Union[Edge, Link], ...]:
		"""
		Read-only property to access the edges between a laid out vertex and a vertex left out (:attr:`_omittedEdges`).

		An omitted edge is routed to a border port, if the layout has a :attr:`Frame`. In a layout with compound vertices,
		the links to a vertex left out, and those between two regions of one compound vertex, are listed in the outermost
		layout after the edges; they have no border port.

		:returns: A tuple containing the omitted edges and links.
		"""
		return self._omittedEdges

	@readonly
	def Frame(self) -> Nullable[BoundingBox2D[float]]:
		"""
		Read-only property to access the frame around the layout (:attr:`_frame`).

		The frame encloses every box, group, route and edge label; the border ports are on its sides, their labels outside.

		:returns: The frame, or ``None``, if the layout has none.
		"""
		return self._frame

	@readonly
	def RankCount(self) -> int:
		"""
		Read-only property to return the number of ranks holding a vertex.

		:returns: One more than the highest rank index, or ``0`` for an empty layout.
		"""
		return 1 + max((placement._rank for placement in self._placements.values()), default=-1)

	@readonly
	def ReversedEdgeCount(self) -> int:
		"""
		Read-only property to return the number of edges, which were reversed to break cycles.

		:returns: The number of reversed edges.
		"""
		return sum(1 for route in self._routes.values() if route._reversed)

	@readonly
	def BoundingBox(self) -> BoundingBox2D[float]:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing every box, group, route and edge
		label, the frame and the border ports' labels.

		:returns: A new bounding box; ``(0, 0, 0, 0)`` for an empty layout.
		"""
		if len(self._placements) == 0:
			return BoundingBox2D(0, 0, 0, 0)

		box = BoundingBox2D.FromBoxes(placement._boundingBox for placement in self._placements.values())
		if self._frame is not None:
			box |= self._frame

		for group in self._groups.values():
			box |= group._boundingBox

		for borderPort in self._borderPorts.values():
			box |= borderPort._labelBoundingBox

		for route in self._routes.values():
			box |= BoundingBox2D.FromPoints(route._points)
			for label in route._labels:
				box |= label._boundingBox

		return box

	def ContainsVertex(self, vertex: Vertex) -> bool:
		"""
		Check, if a vertex is placed in this layout.

		:param vertex: The vertex.
		:returns:      ``True``, if the layout places the vertex.
		"""
		return vertex in self._placements

	def GetPlacement(self, vertex: Vertex) -> VertexPlacement:
		"""
		Return the placement of a vertex.

		:param vertex:       The vertex.
		:returns:            The vertex' placement.
		:raises LayoutError: If the layout doesn't place the vertex.
		"""
		try:
			return self._placements[vertex]
		except KeyError as cause:
			ex = LayoutError("Vertex isn't placed in this layout.")
			ex.add_note(f"Got vertex {vertex!r}.")
			raise ex from cause

	def GetRoute(self, edge: Union[Edge, Link]) -> EdgeRoute:
		"""
		Return the route of an edge.

		:param edge:         The edge, or the link, whose ends are in different regions of the layout.
		:returns:            The edge's route.
		:raises LayoutError: If the layout doesn't route the edge.
		"""
		try:
			return self._routes[edge]
		except KeyError as cause:
			ex = LayoutError("Edge isn't routed in this layout.")
			ex.add_note(f"Got edge from {edge._source!r} to {edge._destination!r}.")
			raise ex from cause

	def IteratePlacements(
		self,
		predicate: Nullable[Predicate[VertexPlacement]] = None
	) -> Generator[VertexPlacement, None, None]:
		"""
		Iterate all or selected placements.

		:param predicate: Optional, filter function accepting a placement and returning a boolean. Default: ``None``,
		                  every placement.
		:returns:         A generator to iterate the placements, in the order they were added.
		"""
		if predicate is None:
			yield from self._placements.values()
		else:
			for placement in self._placements.values():
				if predicate(placement):
					yield placement

	def IterateRoutes(self, predicate: Nullable[Predicate[EdgeRoute]] = None) -> Generator[EdgeRoute, None, None]:
		"""
		Iterate all or selected routes.

		:param predicate: Optional, filter function accepting a route and returning a boolean. Default: ``None``, every
		                  route.
		:returns:         A generator to iterate the routes, in the order they were added.
		"""
		if predicate is None:
			yield from self._routes.values()
		else:
			for route in self._routes.values():
				if predicate(route):
					yield route

	def _AddPlacement(self, placement: VertexPlacement) -> None:
		"""
		Register a placement, which names this layout as its parent.

		:param placement:                The placement.
		:raises DuplicatePlacementError: If the vertex is placed already.
		"""
		if placement._vertex in self._placements:
			ex = DuplicatePlacementError("Vertex is placed in this layout already.")
			ex.add_note(f"Got vertex {placement._vertex!r}.")
			raise ex

		self._placements[placement._vertex] = placement

	@readonly
	def Groups(self) -> tuple[GroupPlacement, ...]:
		"""
		Read-only property to return the placements of the groups (:attr:`_groups`).

		:returns: A tuple containing the groups, in the order they were added; a group before the groups it encloses.
		"""
		return tuple(self._groups.values())

	@readonly
	def GroupCount(self) -> int:
		"""
		Read-only property to return the number of placed groups.

		:returns: The number of groups.
		"""
		return len(self._groups)

	def GetGroup(self, path: str) -> GroupPlacement:
		"""
		Return the placement of a group.

		:param path:         The group's path.
		:returns:            The group's placement.
		:raises LayoutError: If the layout doesn't place the group.
		"""
		try:
			return self._groups[path]
		except KeyError as cause:
			ex = LayoutError("Group isn't placed in this layout.")
			ex.add_note(f"Got path '{path}'.")
			raise ex from cause

	def _AddGroup(self, group: GroupPlacement) -> None:
		"""
		Register a group, which names this layout as its parent.

		:param group:                The group.
		:raises DuplicateGroupError: If the group is placed already.
		"""
		if group._path in self._groups:
			ex = DuplicateGroupError("Group is placed in this layout already.")
			ex.add_note(f"Got path '{group._path}'.")
			raise ex

		self._groups[group._path] = group

	@readonly
	def BorderPorts(self) -> tuple[BorderPortPlacement, ...]:
		"""
		Read-only property to return the ports on the frame (:attr:`_borderPorts`).

		:returns: A tuple containing the border ports, in the order they were added.
		"""
		return tuple(self._borderPorts.values())

	@readonly
	def BorderPortCount(self) -> int:
		"""
		Read-only property to return the number of ports on the frame.

		:returns: The number of border ports.
		"""
		return len(self._borderPorts)

	def GetBorderPort(self, edge: Edge) -> BorderPortPlacement:
		"""
		Return the border port of an edge to a vertex left out.

		:param edge:         The edge.
		:returns:            The edge's border port.
		:raises LayoutError: If the layout has no border port for the edge.
		"""
		try:
			return self._borderPorts[edge]
		except KeyError as cause:
			ex = LayoutError("Edge has no border port in this layout.")
			ex.add_note(f"Got edge from {edge._source!r} to {edge._destination!r}.")
			raise ex from cause

	def IterateBorderPorts(
		self,
		predicate: Nullable[Predicate[BorderPortPlacement]] = None
	) -> Generator[BorderPortPlacement, None, None]:
		"""
		Iterate all or selected border ports.

		:param predicate: Optional, filter function accepting a border port and returning a boolean. Default: ``None``,
		                  every border port.
		:returns:         A generator to iterate the border ports, in the order they were added.
		"""
		if predicate is None:
			yield from self._borderPorts.values()
		else:
			for borderPort in self._borderPorts.values():
				if predicate(borderPort):
					yield borderPort

	def _AddBorderPort(self, borderPort: BorderPortPlacement) -> None:
		"""
		Register a border port, which names this layout as its parent.

		:param borderPort:                The border port.
		:raises LayoutError:              If the layout has no frame.
		:raises DuplicateBorderPortError: If the edge has a border port already.
		:raises LayoutError:              If the vertex left out is placed.
		:raises LayoutError:              If the vertex at the edge's other end isn't placed.
		"""
		edge =  borderPort._edge
		other = edge._destination if borderPort._end is EdgeEnd.Source else edge._source
		if self._frame is None:
			ex = LayoutError("Layout has no frame for border ports.")
			ex.add_note(f"Got border port {borderPort!r}.")
			raise ex
		elif edge in self._borderPorts:
			ex = DuplicateBorderPortError("Edge has a border port in this layout already.")
			ex.add_note(f"Got edge from {edge._source!r} to {edge._destination!r}.")
			raise ex
		elif borderPort.Vertex in self._placements:
			ex = LayoutError("Vertex of a border port is placed in this layout.")
			ex.add_note(f"Got vertex {borderPort.Vertex!r}.")
			raise ex
		elif other not in self._placements:
			ex = LayoutError("Edge of a border port connects a vertex, which isn't placed in this layout.")
			ex.add_note(f"Got edge from {edge._source!r} to {edge._destination!r}.")
			raise ex

		self._borderPorts[edge] = borderPort

	def _IterateEnclosing(self) -> Generator[GraphLayout, None, None]:
		"""
		Iterate this layout and the layouts enclosing it: from a region's layout to the one placing its compound vertex.

		:returns: A generator to iterate the layouts, from this layout outwards.
		"""
		layout = self
		while layout is not None:
			yield layout
			placement = None if layout._parent is None else layout._parent._parent
			layout =    None if placement is None else placement._parent

	def _FindPlacement(self, vertex: Vertex) -> Nullable[VertexPlacement]:
		"""
		Return the placement of a vertex in this layout or in one of its regions.

		:param vertex: The vertex.
		:returns:      The placement, or ``None``, if the vertex isn't placed.
		"""
		if vertex in self._placements:
			return self._placements[vertex]

		region = self._regions.get(vertex._subgraph, None)
		if region is None or region._layout is None:
			return None

		return region._layout._placements.get(vertex, None)

	def _AddRoute(self, route: EdgeRoute) -> None:
		"""
		Register a route, which names this layout as its parent.

		:param route:                The route.
		:raises DuplicateRouteError: If the edge is routed already.
		:raises LayoutError:         If the source or the destination of the edge is neither placed, nor at a border port.
		"""
		edge = route._edge
		if edge in self._routes:
			ex = DuplicateRouteError("Edge is routed in this layout already.")
			ex.add_note(f"Got edge from {edge._source!r} to {edge._destination!r}.")
			raise ex
		elif edge not in self._borderPorts and (
			self._FindPlacement(edge._source) is None or self._FindPlacement(edge._destination) is None
		):
			ex = LayoutError("Edge connects a vertex, which isn't placed in this layout.")
			ex.add_note(f"Got edge from {edge._source!r} to {edge._destination!r}.")
			raise ex

		self._routes[edge] = route

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of the layout.

		:returns: The direction and the numbers of placements, routes and ranks.
		"""
		return (
			f"<GraphLayout {self._direction.name} placements={len(self._placements)} routes={len(self._routes)} "
			f"ranks={self.RankCount}>"
		)


VertexPlacement._PARENT_TYPE =     (GraphLayout, )
EdgeRoute._PARENT_TYPE =           (GraphLayout, )
GroupPlacement._PARENT_TYPE =      (GraphLayout, )
BorderPortPlacement._PARENT_TYPE = (GraphLayout, )
