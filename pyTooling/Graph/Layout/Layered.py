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
A layered layout of a directed graph, in the style of Sugiyama, Tagawa and Toda [#Sugiyama1981]_.

The vertices are put into ranks, so that an edge points from a rank to a later one; every edge is then drawn in the
same direction, e.g. from top to bottom. This fits graphs, whose edges express an order: dependencies, a compile order,
a design hierarchy, a control flow. The layout runs in seven phases:

1. **Cycle breaking:** a cycle can't point in one direction, so edges are reversed until no cycle is left. A
   depth-first search reverses the edges back to a vertex on its path (Gansner et al. [#Gansner1993]_), so a cycle is
   drawn from where the graph starts: the search starts at the graph's entry points
   (:attr:`BaseGraph.EntryPoints <pyTooling.Graph.BaseGraph.EntryPoints>`), like a state machine's start state, then at
   the vertices without inbound edges, then at the first vertex not reached yet. The greedy heuristic of Eades, Lin and
   Smyth [#Eades1993]_ reverses fewer edges, but knows no start. By default, a component with an entry point is broken
   by the depth-first search, any other component by the greedy heuristic, see :class:`CycleBreaking`. No edge of a
   directed acyclic graph is reversed. A reversed edge is still drawn from its source to its destination, optionally
   beside all ranks, if it closes a cycle (*feedback edge*).
2. **Rank assignment:** the ranks, for which the edges span as few ranks as possible in total (network simplex of
   Gansner et al. [#Gansner1993]_), or each vertex in the rank after its deepest predecessor (longest path), see
   :class:`Ranking`. Optionally, the graph's exit points without outbound edges go to the last rank, see
   :class:`ExitPointRanking`.
3. **Long edges:** an edge spanning several ranks gets an invisible point in each rank between its ends. An edge's
   label is a box beside the point in the middle rank, as in the :term:`Eclipse Layout Kernel` [#ELK]_, so the
   following phases reserve its room; for this, an edge with a label spans at least two ranks, as in Gansner et al.
   After the crossing reduction, a label goes to the side of its line, which faces away from the labelled lines next to
   it in its rank, like ELK's side selection ``SMART_DOWN``. Optionally, a label is at the start of its line instead,
   see :class:`EdgeLabelPosition`: then the edge needs no rank for it. Only if the ports show, that a label has no place
   there, the labels of this side of the box get a rank, and the phases up to the ports are repeated.
4. **Crossing reduction:** the vertices of each rank are sorted by the mean position of the ports, at which their edges
   end in the neighbouring rank, sweeping down and up, and neighbours in a rank are swapped, while it reduces the
   crossings. A port's position is its vertex' position plus its rank among the vertex' ports, in the order, in which
   their lines meet the channel (Schulze, Spoenemann and von Hanxleden [#Schulze2014]_). The order with the fewest
   crossings wins. Optionally, the graph's order of the vertices and edges (model order) decides between equally good
   orders (Domroes and von Hanxleden [#Domroes2022]_).
5. **Ports:** each end of an edge gets a connection point on a side of its box, chosen by the layout or requested by
   the caller. Ports, whose order isn't given, are sorted by the position of the edge's other end.
6. **Coordinate assignment:** the coordinates, for which the edges' weighted horizontal extents are the smallest in
   total (network simplex of Gansner et al.), or the vertices align with median neighbours into straight blocks, which
   are compacted and balanced (Brandes and Koepf [#Brandes2001]_), optionally narrowed by cutting the blocks on the
   widest paths, see :class:`NodePlacement`.
7. **Edge routes:** orthogonal routes on tracks in the channels between the ranks, or polylines, see
   :class:`EdgeRouting`.

A compound vertex holds subgraphs, which are laid out inside its box, see :mod:`pyTooling.Graph.Layout.Compound`.
Vertices without a connection between them (components) are laid out on their own and placed side by side. Equal input
gives equal output: every decision is made in the order of the graph's vertices and edges.

.. code-block:: python

   from pyTooling.Graph.Layout.Layered import LayeredLayout

   layout = LayeredLayout(label=lambda vertex: vertex.ID).Compute(graph)
   for placement in layout.Placements:
     print(placement.Label, placement.BoundingBox)

.. seealso::

   :mod:`pyTooling.Graph.Layout`
      |rarr| The layout's data model.
   :mod:`pyTooling.Graph.Layout.Ranking`
      |rarr| The rank assignments.
   :mod:`pyTooling.Graph.Layout.Placement`
      |rarr| The coordinate assignments.
   :mod:`pyTooling.Graph.Layout.Routing`
      |rarr| The ports and edge routes.
   :mod:`pyTooling.Graph.Layout.Grouping`
      |rarr| Groups of vertices in nested frames.
   :mod:`pyTooling.Graph.Layout.Compound`
      |rarr| Compound vertices holding subgraphs.
   :mod:`pyTooling.Graph.Layout.Drawing`
      |rarr| Drawing a layout on a canvas.

.. rubric:: References

.. [#Sugiyama1981] K. Sugiyama, S. Tagawa, M. Toda: *Methods for Visual Understanding of Hierarchical System
   Structures*. IEEE Transactions on Systems, Man, and Cybernetics 11 (2), 1981, pp. 109-125,
   :doi:`10.1109/TSMC.1981.4308636`.
.. [#Eades1993] P. Eades, X. Lin, W. F. Smyth: *A fast and effective heuristic for the feedback arc set problem*.
   Information Processing Letters 47 (6), 1993, pp. 319-323, :doi:`10.1016/0020-0190(93)90079-O`.
.. [#Gansner1993] E. R. Gansner, E. Koutsofios, S. C. North, K.-P. Vo: *A technique for drawing directed graphs*. IEEE
   Transactions on Software Engineering 19 (3), 1993, pp. 214-230, :doi:`10.1109/32.221135`.
.. [#Brandes2001] U. Brandes, B. Koepf: *Fast and Simple Horizontal Coordinate Assignment*. Graph Drawing (GD 2001),
   Lecture Notes in Computer Science 2265, Springer, 2002, pp. 31-44, :doi:`10.1007/3-540-45848-4_3`.
.. [#Schulze2014] C. D. Schulze, M. Spoenemann, R. von Hanxleden: *Drawing layered graphs with port constraints*.
   Journal of Visual Languages and Computing 25 (2), 2014, pp. 89-106, :doi:`10.1016/j.jvlc.2013.11.005`.
.. [#Domroes2022] S. Domroes, R. von Hanxleden: *Preserving Order during Crossing Minimization in Sugiyama Layouts*.
   International Conference on Information Visualization Theory and Applications (IVAPP), 2022, pp. 156-163,
   :doi:`10.5220/0010833800003124`.
.. [#ELK] Eclipse Layout Kernel: *ELK Layered*, options *Edge Center Label Placement Strategy*
   (``org.eclipse.elk.layered.edgeLabels.centerLabelPlacementStrategy``, default ``MEDIAN_LAYER``) and *Edge Label Side
   Selection* (``org.eclipse.elk.layered.edgeLabels.sideSelection``, default ``SMART_DOWN``),
   `eclipse.dev/elk <https://eclipse.dev/elk/reference/algorithms/org-eclipse-elk-layered.html>`__.
"""
from __future__                       import annotations

from bisect                           import bisect_right
from collections                      import deque
from enum                             import Enum
from typing                           import Any, Callable, ClassVar, Hashable, Iterable, Mapping, \
                                             Optional as Nullable, Sequence, Union

from pyTooling.Common                 import getFullyQualifiedName
from pyTooling.Decorators             import export, readonly
from pyTooling.MetaClasses            import ExtendedType
from pyTooling.Graph                  import BaseGraph, Graph, Subgraph, Vertex, Edge, Link, NotInSameGraph
from pyTooling.Cartesian2D            import Point2D, Size2D, BoundingBox2D
from pyTooling.Cartesian2D.Drawing    import Font
from pyTooling.Graph.Layout           import LayoutDirection, LayoutError, PortSide, Port, EdgeEnd, VertexPlacement, \
                                             PortPlacement, EdgeRoute, EdgeLabelPlacement, GroupPlacement, \
                                             BorderPortPlacement, RegionPlacement, GraphLayout
from pyTooling.Graph.Layout.Ranking   import RankingMixin
from pyTooling.Graph.Layout.Routing   import RoutingMixin
from pyTooling.Graph.Layout.Placement import PlacementMixin
from pyTooling.Graph.Layout.Grouping  import GroupingMixin
from pyTooling.Graph.Layout.Compound  import LinkPart, Level, CompoundMixin


_Font = Font
"""
Alias of :class:`~pyTooling.Cartesian2D.Drawing.Font` for annotations in a class with a property named ``Font``, which
the class body binds.
"""


@export
class CycleBreaking(Enum):
	"""
	Algorithm reversing edges of a layered layout, until no cycle is left.

	The depth-first search reverses the edges back to a vertex on its path from the graph's entry points, so a cycle is
	drawn from where the graph starts, like a state machine from its start state. The greedy heuristic reverses fewer
	edges, but knows no start: it ignores the entry points, and a cycle is drawn from its vertex with the largest surplus
	of outbound over inbound edges. Both keep every edge of a directed acyclic graph. The automatic choice breaks the
	cycles of a component with an entry point by the depth-first search, those of any other component by the greedy
	heuristic. :mod:`pyTooling.Graph.Layout.Layered` cites their papers.
	"""

	Automatic =  0  #: The depth-first search in a component with an entry point, else the greedy heuristic.
	DepthFirst = 1  #: The edges back to a vertex on the path of a depth-first search from the entry points.
	Greedy =     2  #: The edges pointing backwards in an order, which puts vertices with more outbound edges first.


_CycleBreaking = CycleBreaking
"""
Alias of :class:`CycleBreaking` for annotations in a class with a property named ``CycleBreaking``, which the class body
binds.
"""


@export
class Ranking(Enum):
	"""
	Algorithm assigning the vertices of a layered layout to ranks.

	:mod:`pyTooling.Graph.Layout.Ranking` explains the algorithms and cites their papers.
	"""

	LongestPath =    0  #: The rank after the deepest predecessor; then vertices move, while that shortens their edges.
	NetworkSimplex = 1  #: The ranks, for which the edges span as few ranks as possible in total.


_Ranking = Ranking
"""
Alias of :class:`Ranking` for annotations in a class with a property named ``Ranking``, which the class body binds.
"""


@export
class ExitPointRanking(Enum):
	"""
	Rank of the graph's exit points in a layered layout.

	An exit point with outbound edges after the cycle breaking isn't where the graph ends, e.g. a final state returning to
	the start state: it keeps the rank the rank assignment gives it with every member.
	"""

	Free = 0  #: The rank assignment chooses an exit point's rank, like any other vertex'.
	Last = 1  #: An exit point without outbound edges goes to the last rank of its component (Graphviz: ``rank=sink``).


_ExitPointRanking = ExitPointRanking
"""
Alias of :class:`ExitPointRanking` for annotations in a class with a property named ``ExitPointRanking``, which the
class body binds.
"""


@export
class EdgeRouting(Enum):
	"""Kind of the routes of the edges of a layered layout."""

	Polyline =   0  #: Straight lines between the ranks, vertical lines through the ranks.
	Orthogonal = 1  #: Only horizontal and vertical lines; the horizontal ones on tracks in the channels between ranks.


_EdgeRouting = EdgeRouting
"""
Alias of :class:`EdgeRouting` for annotations in a class with a property named ``EdgeRouting``, which the class body
binds.
"""


@export
class EdgeLabelPosition(Enum):
	"""
	Position of the edges' labels along their routes in a layered layout.

	With :attr:`Center`, a label is beside its edge's route in the middle rank between the edge's ends. With
	:attr:`Source`, it's beside the first piece of the route, next to the source's box, like the guard of a state
	machine's transition. The first and the last line at this side of the box have their label outside of the lines; the
	label of a line between two others is there, too, if the distance of the lines has room for it. The room is reserved
	around the box, so the box and its ports stay as without labels. A label without a place there is at the start of the
	rank next to the source.

	A self-loop's label is beside the loop with every member.
	"""

	Center = 0  #: In the middle of the middle rank between the edge's ends.
	Source = 1  #: At the start of the route, next to the source's box.


_EdgeLabelPosition = EdgeLabelPosition
"""
Alias of :class:`EdgeLabelPosition` for annotations in a class with a property named ``EdgeLabelPosition``, which the
class body binds.
"""


_AbstractLabel = tuple[str, float, float, float, float]
"""
An edge label in abstract coordinates ('along' a rank, 'across' the ranks): a 5-tuple consisting of:

* The text.
* The smallest coordinate of its box along the rank.
* The smallest coordinate of its box across the ranks.
* The largest coordinate of its box along the rank.
* The largest coordinate of its box across the ranks.
"""

_AbstractRoute = tuple[
	list[tuple[float, float]], bool, PortSide, PortSide, Hashable, Hashable, list[tuple[float, float]],
	Nullable[_AbstractLabel]
]
"""
The route of an edge in abstract coordinates ('along' a rank, 'across' the ranks): an 8-tuple consisting of:

* The points, from the source's to the destination's box, in a list.
* ``True``, if the edge was reversed to break a cycle.
* The side of the port at the source.
* The side of the port at the destination.
* The name of the named port at the source, or ``None``.
* The name of the named port at the destination, or ``None``.
* The junctions, in a list.
* The label, as described at :data:`_AbstractLabel`, or ``None`` for an edge without label.
"""

_AbstractPort = tuple[PortSide, tuple[float, float]]
"""
A named port in abstract coordinates ('along' a rank, 'across' the ranks): a 2-tuple consisting of:

* The side of the box.
* The point, a 2-tuple consisting of:

  * The coordinate along the rank.
  * The coordinate across the ranks.
"""

_LoopGroup = tuple[
	PortSide, Nullable[float], Hashable, float, Nullable[list[float]], list[float], list[Edge]
]
"""
The self-loops of a vertex at the same port in abstract coordinates: a 7-tuple consisting of:

* The side of the box: west or east.
* The distance of their middle from the side's first corner, or ``None``, if no offset is requested.
* The name of the named port in their middle, or ``None``, if the port isn't a named port, or has an offset.
* Half of the length of the side, which the self-loops and their labels cover.
* Half of the height of each self-loop, the innermost first, or ``None``, if they share the side evenly.
* The distance of each self-loop from the box.
* The self-loops, the innermost first.
"""


@export
class NodePlacement(Enum):
	"""
	Algorithm assigning the vertices of a layered layout their coordinates along their rank.

	The order of the vertices in each rank is fixed before, so both algorithms lead to nearly the same crossings. The
	network simplex draws a graph about two times narrower; Brandes-Koepf keeps more long edges straight (fewer bends)
	and is much faster, as it runs in linear time, while the network simplex grows faster than the graph. So the network
	simplex suits graphs people read, Brandes-Koepf large graphs. :mod:`pyTooling.Graph.Layout.Placement` explains the
	algorithms and cites their papers.
	"""

	BrandesKoepf =          0  #: Vertices align with median neighbours into straight blocks, compacted and balanced.
	NetworkSimplex =        1  #: Coordinates with the smallest total of the edges' weighted horizontal extents.
	BrandesKoepfCompacted = 2  #: Brandes-Koepf, then narrowed by cutting the blocks on the widest path.


_NodePlacement = NodePlacement
"""
Alias of :class:`NodePlacement` for annotations in a class with a property named ``NodePlacement``, which the class body
binds.
"""


@export
class GroupLayout(Enum):
	"""
	Method laying out the groups of a layered layout.

	The recursive layout keeps each group compact, but a group's content doesn't know, where its edges go outside of it.
	The integrated layout ranks, orders and places all vertices at once, so edges between groups are shorter, but a group
	spans the ranks of its vertices and gets as wide as its content in all of them. :mod:`pyTooling.Graph.Layout.Grouping`
	explains both methods and cites their papers.
	"""

	Recursive =  0  #: Each group's content laid out on its own, then the group is one box in its enclosing group.
	Integrated = 1  #: All vertices laid out at once; each group's members kept together in every rank, framed.


_GroupLayout = GroupLayout
"""
Alias of :class:`GroupLayout` for annotations in a class with a property named ``GroupLayout``, which the class body
binds.
"""


@export
class BoxStyle(metaclass=ExtendedType, slots=True):
	"""
	Style of a vertex' box in a layered layout: whether its label is centered or in a header row.

	A centered label sits between the labels of the ports on opposite sides, so the box grows by twice the longer port
	label of the west and east side. A label in a header row, like a block's name above its pins, is above the ports of
	the box' west and east side: a separator closes the header, the offsets of these ports count from it, and the ports'
	labels share the room below it, so the box is as wide as the label or as the longest pair of port labels on the west
	and east side. A group's vertex keeps its label in the group's header. The style leaves room for further parts of a
	box, like compartments below the header row.
	"""

	_header: bool  #: If ``True``, the label is in a header row at the box' top.

	def __init__(self, header: bool = False) -> None:
		"""
		Initializes a box style.

		:param header:      Optional, if ``True``, the label is in a header row at the box' top, and the ports of the box'
		                    west and east side are below its separator. Default: ``False``, the label is centered.
		:raises ValueError: If parameter 'header' is None.
		:raises TypeError:  If parameter 'header' is not of type :class:`bool`.
		"""
		if header is None:
			raise ValueError("Parameter 'header' is None.")
		elif not isinstance(header, bool):
			ex = TypeError("Parameter 'header' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(header)}'.")
			raise ex

		self._header = header

	@readonly
	def Header(self) -> bool:
		"""
		Read-only property to access, if the label is in a header row at the box' top (:attr:`_header`).

		:returns: ``True``, if the box has a header row.
		"""
		return self._header

	def __eq__(self, other: Any) -> bool:
		"""
		Compare two box styles for equality.

		:param other:      Operand to compare against.
		:returns:          ``True``, if both styles are the same.
		:raises TypeError: If the second operand is not of type :class:`BoxStyle`.
		"""
		if not isinstance(other, BoxStyle):
			ex = TypeError("Second operand is not supported by == operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: BoxStyle")
			raise ex

		return self._header is other._header

	def __ne__(self, other: Any) -> bool:
		"""
		Compare two box styles for inequality.

		:param other:      Operand to compare against.
		:returns:          ``True``, if the styles differ.
		:raises TypeError: If the second operand is not of type :class:`BoxStyle`.
		"""
		if not isinstance(other, BoxStyle):
			ex = TypeError("Second operand is not supported by != operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: BoxStyle")
			raise ex

		return self._header is not other._header

	def __hash__(self) -> int:
		"""
		Returns a hash of the box style, so equal styles have the same hash.

		:returns: The hash value.
		"""
		return hash(self._header)

	def __repr__(self) -> str:
		"""
		Returns the box style's string representation.

		:returns: The string representation of the box style.
		"""
		return f"BoxStyle(header={self._header})"


_Route = tuple[
	list[Point2D[float]], bool, PortSide, PortSide, Hashable, Hashable, list[Point2D[float]],
	Nullable[tuple[str, BoundingBox2D[float]]]
]
"""
The route of an edge, as the layout computes it: an 8-tuple consisting of:

* The points, from the source's to the destination's box, in a list.
* ``True``, if the edge was reversed to break a cycle.
* The side of the port at the source.
* The side of the port at the destination.
* The name of the named port at the source, or ``None``.
* The name of the named port at the destination, or ``None``.
* The junctions, in a list.
* The label, or ``None`` for an edge without label: a 2-tuple consisting of:

  * The text.
  * The box.
"""

_PortRequest = Callable[[Vertex, Edge, Nullable[dict[Hashable, Port]]], tuple[Nullable[Port], Hashable]]
"""
A function returning the port requested for an edge's end at a vertex. It's called with the vertex, the edge and the
vertex' named ports, and returns a 2-tuple consisting of:

* The requested port, or ``None`` to let the layout choose it.
* The name of the named port, or ``None``, if the port isn't a named port.
"""


@export
class LayeredLayout(
	RankingMixin,
	RoutingMixin,
	PlacementMixin,
	GroupingMixin,
	CompoundMixin,
	metaclass=ExtendedType,
	slots=True
):
	"""
	Computes a layered layout of a directed graph.

	The settings are given once; :meth:`Compute` lays out any number of graphs with them. A vertex' box is as large as its
	label in :attr:`Font`, plus :attr:`Padding` on each side, and at least as large as a size function returns. The label
	is the vertex' value, its ID, or an empty text, unless a function computing it is given. An edge has a label, if a
	function computing it is given; the label's box is as large as its text and :attr:`EdgeLabelSpacing` away from the
	edge's route.
	"""

	_LINE_HEIGHT:      ClassVar[float] = 1.2  #: Distance of two baselines of a label, as a factor of the font size.
	_TRANSPOSE_PASSES: ClassVar[int] =   4    #: Maximum number of passes swapping neighbours in a rank.

	_direction:         LayoutDirection                    #: Direction, in which the edges point.
	_cycleBreaking:     _CycleBreaking                     #: Algorithm reversing edges, until no cycle is left.
	_ranking:           _Ranking                           #: Algorithm assigning the vertices to ranks.
	_exitPointRanking:  _ExitPointRanking                  #: Rank of the graph's exit points.
	_nodePlacement:     _NodePlacement                     #: Algorithm assigning the vertices' coordinates.
	_edgeRouting:       _EdgeRouting                       #: Kind of the edges' routes.
	_edgeLabelPosition: _EdgeLabelPosition                 #: Position of the edges' labels along their routes.
	_font:              _Font                              #: Font of the labels.
	_padding:           float                              #: Distance between a label and its box.
	_defaultBoxStyle:   BoxStyle                           #: Style of a box without a style from the function.
	_vertexSpacing:     float                              #: Smallest gap between two boxes in a rank.
	_componentSpacing:  float                              #: Gap between two components.
	_rankSpacing:       float                              #: Gap between two ranks.
	_edgeSpacing:       float                              #: Smallest gap between a long edge and its neighbours.
	_edgeLabelSpacing:  float                              #: Distance between an edge's label and its route.
	_channelMargin:     float                              #: Distance between a rank and the nearest track.
	_arrowLength:       float                              #: Room of an arrowhead at the box, which its edge enters.
	_portMarkerLength:  float                              #: Room around each box for the markers outside at its ports.
	_portSpacing:       float                              #: Smallest distance of two ports on a side of a box.
	_sweeps:            int                                #: Number of sweeps of the crossing reduction.
	_modelOrder:        bool                               #: If ``True``, the graph's order decides between equal orders.
	_feedbackEdges:     bool                               #: If ``True``, edges closing a cycle run beside the ranks.
	_mergeEdges:        bool                               #: If ``True``, edges sharing their ports are merged.
	_groupPadding:      float                              #: Gap between a group's border and its content.
	_groupLayout:       _GroupLayout                       #: Method laying out the groups.
	_regionPadding:     float                              #: Gap between a region's border and its content.
	_borderPorts:       bool                               #: If ``True``, edges to vertices left out end on the frame.
	_label:             Nullable[Callable[[Vertex], str]]                               #: Function computing a vertex' label.
	_size:              Nullable[Callable[[Vertex], Nullable[Size2D[float]]]]           #: Function giving a minimum size.
	_boxStyle:          Nullable[Callable[[Vertex], Nullable[BoxStyle]]]                #: Function giving a box' style.
	_edgeLabel:         Nullable[Callable[[Edge], Nullable[str]]]                       #: Function computing an edge's label.
	_port:              Nullable[Callable[[Vertex, Edge], Nullable[Port]]]              #: Function requesting an edge's port.
	_ports:             Nullable[Callable[[Vertex], Nullable[Mapping[Hashable, Port]]]] #: Function giving named ports.
	_edgePort:          Nullable[Callable[[Vertex, Edge], Nullable[Hashable]]]          #: Function naming an edge's port.
	_group:             Nullable[Callable[[Vertex], Nullable[str]]]                     #: Function returning a vertex' group path.
	_groupVertex:       Nullable[Callable[[Vertex], bool]] #: Function marking the vertex drawn as its group's frame.
	_children:          Nullable[Callable[[Vertex], Nullable[Sequence[Subgraph]]]]      #: Function returning the regions.

	def __init__(
		self,
		*,
		direction:         LayoutDirection = LayoutDirection.TopToBottom,
		cycleBreaking:     _CycleBreaking = CycleBreaking.Automatic,
		ranking:           _Ranking = Ranking.NetworkSimplex,
		exitPointRanking:  _ExitPointRanking = ExitPointRanking.Free,
		nodePlacement:     _NodePlacement = NodePlacement.NetworkSimplex,
		edgeRouting:       _EdgeRouting = EdgeRouting.Orthogonal,
		edgeLabelPosition: _EdgeLabelPosition = EdgeLabelPosition.Center,
		font:              _Font = Font("monospace", 10, isMonospaced=True),
		padding:           float = 4,
		defaultBoxStyle:   BoxStyle = BoxStyle(),
		vertexSpacing:     float = 20,
		componentSpacing:  float = 30,
		rankSpacing:       float = 30,
		edgeSpacing:       float = 10,
		edgeLabelSpacing:  float = 4,
		channelMargin:     float = 7,
		arrowLength:       float = 8,
		portMarkerLength:  float = 0,
		portSpacing:       float = 10,
		sweeps:            int = 12,
		modelOrder:        bool = False,
		feedbackEdges:     bool = False,
		mergeEdges:        bool = False,
		groupPadding:      float = 10,
		groupLayout:       _GroupLayout = GroupLayout.Recursive,
		regionPadding:     float = 16,
		borderPorts:       bool = False,
		label:             Nullable[Callable[[Vertex], str]] = None,
		size:              Nullable[Callable[[Vertex], Nullable[Size2D[float]]]] = None,
		boxStyle:          Nullable[Callable[[Vertex], Nullable[BoxStyle]]] = None,
		edgeLabel:         Nullable[Callable[[Edge], Nullable[str]]] = None,
		port:              Nullable[Callable[[Vertex, Edge], Nullable[Port]]] = None,
		ports:             Nullable[Callable[[Vertex], Nullable[Mapping[Hashable, Port]]]] = None,
		edgePort:          Nullable[Callable[[Vertex, Edge], Nullable[Hashable]]] = None,
		group:             Nullable[Callable[[Vertex], Nullable[str]]] = None,
		groupVertex:       Nullable[Callable[[Vertex], bool]] = None,
		children:          Nullable[Callable[[Vertex], Nullable[Sequence[Subgraph]]]] = None
	) -> None:
		"""
		Initializes a layered layout with its settings.

		:param direction:         Optional, direction, in which the edges point from rank to rank. Default:
		                          ``LayoutDirection.TopToBottom``.
		:param cycleBreaking:     Optional, algorithm reversing edges, until no cycle is left. Default:
		                          ``CycleBreaking.Automatic``.
		:param ranking:           Optional, algorithm assigning the vertices to ranks. Default:
		                          ``Ranking.NetworkSimplex``.
		:param exitPointRanking:  Optional, rank of the graph's exit points; an exit point with outbound edges after the
		                          cycle breaking keeps its rank. Default: ``ExitPointRanking.Free``.
		:param nodePlacement:     Optional, algorithm assigning the vertices their coordinates along their rank. Default:
		                          ``NodePlacement.NetworkSimplex``.
		:param edgeRouting:       Optional, kind of the edges' routes. Default: ``EdgeRouting.Orthogonal``.
		:param edgeLabelPosition: Optional, position of the edges' labels along their routes. Default:
		                          ``EdgeLabelPosition.Center``.
		:param font:              Optional, font of the labels, which sizes the boxes. Default:
		                          ``Font("monospace", 10, isMonospaced=True)``.
		:param padding:           Optional, distance between a label and the border of its box. Default: ``4``.
		:param defaultBoxStyle:   Optional, style of a vertex' box, for which the box style function returns ``None``:
		                          its label centered, or in a header row above the ports of the west and east side.
		                          Default: ``BoxStyle()``, the label is centered.
		:param vertexSpacing:     Optional, smallest gap between two boxes of a rank. Default: ``20``.
		:param componentSpacing:  Optional, gap between two components placed side by side. Default: ``30``.
		:param rankSpacing:       Optional, gap between two ranks of polyline routes; an orthogonal channel is as high as
		                          its tracks need. Default: ``30``.
		:param edgeSpacing:       Optional, smallest gap between a long edge passing a rank and its neighbours, between
		                          nested self-loops and lanes beside a box, and the distance of two tracks of a channel.
		                          Default: ``10``.
		:param edgeLabelSpacing:  Optional, distance between an edge's label and its route, and between a self-loop's
		                          label and the loops around it. Default: ``4``.
		:param channelMargin:     Optional, distance between a rank and the nearest track of a channel; between an
		                          arrowhead's base and the nearest track, where an edge enters a box. Default: ``7``.
		:param arrowLength:       Optional, room of an arrowhead along its edge, which a channel reserves at a box, where
		                          an edge enters it; the innermost self-loop and lane are at least this far from their
		                          box, and polyline ranks at least this far apart. The drawing's arrowheads are at most
		                          this long. Default: ``8``.
		:param portMarkerLength:  Optional, room around each box for the markers drawn outside at its ports, like the circle
		                          of an inverted output. An edge gets there in the direction of its port. Default: ``0``.
		:param portSpacing:       Optional, smallest distance of two ports on a side of a box; a box grows, if its ports
		                          need more room. With ``EdgeLabelPosition.Source``, all labels are at the start of their
		                          lines, if it has room for a label between two lines: a line's height (from top to
		                          bottom: the longest label) plus ``edgeLabelSpacing``, beside an arrowhead plus half the
		                          ``arrowLength``. Default: ``10``.
		:param sweeps:            Optional, number of down and up sweeps of the crossing reduction; ``0`` keeps the
		                          initial order, which sorts each rank once by the vertices' predecessors. Default:
		                          ``12``.
		:param modelOrder:        Optional, if ``True``, the order of the graph's vertices and of the edges at a vertex
		                          decides, where the crossing reduction finds two orders with equally many crossings; for
		                          this, it runs up to twice the sweeps. Default: ``False``.
		:param feedbackEdges:     Optional, if ``True``, the reversed edges closing a cycle run beside all ranks, on the
		                          east side of a vertical layout and on the south side of a horizontal one, instead of
		                          between the boxes. Default: ``False``.
		:param mergeEdges:        Optional, if ``True``, edges sharing a port are merged into a bus, and parallel edges
		                          into one route. Default: ``False``.
		:param groupPadding:      Optional, gap between a group's border and its content, and between the frame and the
		                          content with border ports. Default: ``10``.
		:param groupLayout:       Optional, method laying out the groups. Default: ``GroupLayout.Recursive``.
		:param regionPadding:     Optional, gap between the border of a compound vertex' region and the region's content.
		                          Default: ``16``.
		:param borderPorts:       Optional, if ``True``, the layout has a frame, and an edge to a vertex left out is routed
		                          to a port on the frame, labelled like the vertex left out. Default: ``False``, such an
		                          edge isn't routed.
		:param label:             Optional, function returning the label of a vertex. Default: ``None``, which labels a
		                          vertex with its value, its ID, or an empty text.
		:param size:              Optional, function returning the minimum size of a vertex' box, or ``None`` for a box
		                          sized by its label; a longer label and the ports grow the box. A group's vertex has
		                          the group's box, to which no size applies. Default: ``None``, every box is sized by its
		                          label.
		:param boxStyle:          Optional, function returning the style of a vertex' box, or ``None`` for the style of
		                          parameter ``defaultBoxStyle``. Default: ``None``, every box has the style of parameter
		                          ``defaultBoxStyle``.
		:param edgeLabel:         Optional, function returning the label of an edge, or ``None`` or an empty text for an
		                          edge without label. Default: ``None``, no edge has a label.
		:param port:              Optional, function returning the port of an edge's end at a vertex, called with the
		                          vertex and the edge, or ``None`` to let the layout choose it. Default: ``None``, the
		                          layout chooses every port.
		:param ports:             Optional, function returning the named ports of a vertex, a mapping of names to ports,
		                          or ``None``, if the vertex has no named ports. Default: ``None``, no named ports.
		:param edgePort:          Optional, function returning the name of the named port of an edge's end at a vertex,
		                          called with the vertex and the edge, or ``None`` to fall back to parameter ``port``.
		                          Default: ``None``, no edge uses a named port.
		:param group:             Optional, function returning the path of a vertex' group, its names separated by slashes,
		                          or ``None`` for a vertex outside of groups. Default: ``None``, no groups.
		:param groupVertex:       Optional, function returning ``True`` for the vertex of its group, which is drawn as the
		                          group's frame, and ``False`` for any other vertex. Default: ``None``, no group has a
		                          vertex.
		:param children:          Optional, function returning the subgraphs of a compound vertex, which are laid out as
		                          regions inside its box, in their order, or ``None`` for any other vertex. Default:
		                          ``None``, no compound vertices.
		:raises ValueError:       If parameter 'direction' is None.
		:raises TypeError:        If parameter 'direction' is not of type :class:`~pyTooling.Graph.Layout.LayoutDirection`.
		:raises ValueError:       If parameter 'cycleBreaking' is None.
		:raises TypeError:        If parameter 'cycleBreaking' is not of type :class:`CycleBreaking`.
		:raises ValueError:       If parameter 'ranking' is None.
		:raises TypeError:        If parameter 'ranking' is not of type :class:`Ranking`.
		:raises ValueError:       If parameter 'exitPointRanking' is None.
		:raises TypeError:        If parameter 'exitPointRanking' is not of type :class:`ExitPointRanking`.
		:raises ValueError:       If parameter 'nodePlacement' is None.
		:raises TypeError:        If parameter 'nodePlacement' is not of type :class:`NodePlacement`.
		:raises ValueError:       If parameter 'edgeRouting' is None.
		:raises TypeError:        If parameter 'edgeRouting' is not of type :class:`EdgeRouting`.
		:raises ValueError:       If parameter 'edgeLabelPosition' is None.
		:raises TypeError:        If parameter 'edgeLabelPosition' is not of type :class:`EdgeLabelPosition`.
		:raises ValueError:       If parameter 'font' is None.
		:raises TypeError:        If parameter 'font' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Font`.
		:raises ValueError:       If parameter 'padding' is None.
		:raises TypeError:        If parameter 'padding' is not of type :class:`float` or :class:`int`.
		:raises ValueError:       If parameter 'padding' is negative.
		:raises ValueError:       If parameter 'defaultBoxStyle' is None.
		:raises TypeError:        If parameter 'defaultBoxStyle' is not of type :class:`BoxStyle`.
		:raises ValueError:       If parameter 'vertexSpacing' is None.
		:raises TypeError:        If parameter 'vertexSpacing' is not of type :class:`float` or :class:`int`.
		:raises ValueError:       If parameter 'vertexSpacing' is negative.
		:raises ValueError:       If parameter 'componentSpacing' is None.
		:raises TypeError:        If parameter 'componentSpacing' is not of type :class:`float` or :class:`int`.
		:raises ValueError:       If parameter 'componentSpacing' is negative.
		:raises ValueError:       If parameter 'rankSpacing' is None.
		:raises TypeError:        If parameter 'rankSpacing' is not of type :class:`float` or :class:`int`.
		:raises ValueError:       If parameter 'rankSpacing' isn't positive.
		:raises ValueError:       If parameter 'edgeSpacing' is None.
		:raises TypeError:        If parameter 'edgeSpacing' is not of type :class:`float` or :class:`int`.
		:raises ValueError:       If parameter 'edgeSpacing' isn't positive.
		:raises ValueError:       If parameter 'edgeLabelSpacing' is None.
		:raises TypeError:        If parameter 'edgeLabelSpacing' is not of type :class:`float` or :class:`int`.
		:raises ValueError:       If parameter 'edgeLabelSpacing' is negative.
		:raises ValueError:       If parameter 'channelMargin' is None.
		:raises TypeError:        If parameter 'channelMargin' is not of type :class:`float` or :class:`int`.
		:raises ValueError:       If parameter 'channelMargin' is negative.
		:raises ValueError:       If parameter 'arrowLength' is None.
		:raises TypeError:        If parameter 'arrowLength' is not of type :class:`float` or :class:`int`.
		:raises ValueError:       If parameter 'arrowLength' isn't positive.
		:raises ValueError:       If parameter 'portMarkerLength' is None.
		:raises TypeError:        If parameter 'portMarkerLength' is not of type :class:`float` or :class:`int`.
		:raises ValueError:       If parameter 'portMarkerLength' is negative.
		:raises ValueError:       If parameter 'portSpacing' is None.
		:raises TypeError:        If parameter 'portSpacing' is not of type :class:`float` or :class:`int`.
		:raises ValueError:       If parameter 'portSpacing' is negative.
		:raises ValueError:       If parameter 'sweeps' is None.
		:raises TypeError:        If parameter 'sweeps' is not of type :class:`int`.
		:raises ValueError:       If parameter 'sweeps' is negative.
		:raises ValueError:       If parameter 'modelOrder' is None.
		:raises TypeError:        If parameter 'modelOrder' is not of type :class:`bool`.
		:raises ValueError:       If parameter 'feedbackEdges' is None.
		:raises TypeError:        If parameter 'feedbackEdges' is not of type :class:`bool`.
		:raises ValueError:       If parameter 'mergeEdges' is None.
		:raises TypeError:        If parameter 'mergeEdges' is not of type :class:`bool`.
		:raises ValueError:       If parameter 'groupPadding' is None.
		:raises TypeError:        If parameter 'groupPadding' is not of type :class:`float` or :class:`int`.
		:raises ValueError:       If parameter 'groupPadding' is negative.
		:raises ValueError:       If parameter 'groupLayout' is None.
		:raises TypeError:        If parameter 'groupLayout' is not of type :class:`GroupLayout`.
		:raises ValueError:       If parameter 'regionPadding' is None.
		:raises TypeError:        If parameter 'regionPadding' is not of type :class:`float` or :class:`int`.
		:raises ValueError:       If parameter 'regionPadding' is negative.
		:raises ValueError:       If parameter 'borderPorts' is None.
		:raises TypeError:        If parameter 'borderPorts' is not of type :class:`bool`.
		:raises ValueError:       If parameter 'borderPorts' is ``True`` with groups laid out integrated (parameter
		                          'group' given and 'groupLayout' is ``GroupLayout.Integrated``). |br|
		                          Use ``groupLayout=GroupLayout.Recursive`` for border ports with groups.
		:raises TypeError:        If parameter 'label' is not callable.
		:raises TypeError:        If parameter 'size' is not callable.
		:raises TypeError:        If parameter 'boxStyle' is not callable.
		:raises TypeError:        If parameter 'edgeLabel' is not callable.
		:raises TypeError:        If parameter 'port' is not callable.
		:raises TypeError:        If parameter 'ports' is not callable.
		:raises TypeError:        If parameter 'edgePort' is not callable.
		:raises TypeError:        If parameter 'group' is not callable.
		:raises TypeError:        If parameter 'groupVertex' is not callable.
		:raises ValueError:       If parameter 'groupVertex' is given without parameter 'group'. |br|
		                          Return the group paths from a group function.
		:raises ValueError:       If parameter 'groupVertex' is given with groups laid out integrated (parameter
		                          'groupLayout' is ``GroupLayout.Integrated``). |br|
		                          Use ``groupLayout=GroupLayout.Recursive`` for groups with vertices.
		:raises TypeError:        If parameter 'children' is not callable.
		"""
		if direction is None:
			raise ValueError("Parameter 'direction' is None.")
		elif not isinstance(direction, LayoutDirection):
			ex = TypeError("Parameter 'direction' is not of type 'LayoutDirection'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(direction)}'.")
			raise ex

		if cycleBreaking is None:
			raise ValueError("Parameter 'cycleBreaking' is None.")
		elif not isinstance(cycleBreaking, CycleBreaking):
			ex = TypeError("Parameter 'cycleBreaking' is not of type 'CycleBreaking'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(cycleBreaking)}'.")
			raise ex

		if ranking is None:
			raise ValueError("Parameter 'ranking' is None.")
		elif not isinstance(ranking, Ranking):
			ex = TypeError("Parameter 'ranking' is not of type 'Ranking'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(ranking)}'.")
			raise ex

		if exitPointRanking is None:
			raise ValueError("Parameter 'exitPointRanking' is None.")
		elif not isinstance(exitPointRanking, ExitPointRanking):
			ex = TypeError("Parameter 'exitPointRanking' is not of type 'ExitPointRanking'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(exitPointRanking)}'.")
			raise ex

		if nodePlacement is None:
			raise ValueError("Parameter 'nodePlacement' is None.")
		elif not isinstance(nodePlacement, NodePlacement):
			ex = TypeError("Parameter 'nodePlacement' is not of type 'NodePlacement'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(nodePlacement)}'.")
			raise ex

		if edgeRouting is None:
			raise ValueError("Parameter 'edgeRouting' is None.")
		elif not isinstance(edgeRouting, EdgeRouting):
			ex = TypeError("Parameter 'edgeRouting' is not of type 'EdgeRouting'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(edgeRouting)}'.")
			raise ex

		if edgeLabelPosition is None:
			raise ValueError("Parameter 'edgeLabelPosition' is None.")
		elif not isinstance(edgeLabelPosition, EdgeLabelPosition):
			ex = TypeError("Parameter 'edgeLabelPosition' is not of type 'EdgeLabelPosition'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(edgeLabelPosition)}'.")
			raise ex

		if font is None:
			raise ValueError("Parameter 'font' is None.")
		elif not isinstance(font, Font):
			ex = TypeError("Parameter 'font' is not of type 'Font'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(font)}'.")
			raise ex

		if defaultBoxStyle is None:
			raise ValueError("Parameter 'defaultBoxStyle' is None.")
		elif not isinstance(defaultBoxStyle, BoxStyle):
			ex = TypeError("Parameter 'defaultBoxStyle' is not of type 'BoxStyle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(defaultBoxStyle)}'.")
			raise ex

		for name, distance in (
			("padding",          padding),
			("vertexSpacing",    vertexSpacing),
			("componentSpacing", componentSpacing),
			("edgeLabelSpacing", edgeLabelSpacing),
			("channelMargin",    channelMargin),
			("portSpacing",      portSpacing),
			("portMarkerLength", portMarkerLength),
			("groupPadding",     groupPadding),
			("regionPadding",    regionPadding)
		):
			if distance is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(distance, (float, int)):
				ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(distance)}'.")
				raise ex
			elif distance < 0:
				ex = ValueError(f"Parameter '{name}' is negative.")
				ex.add_note(f"Got value '{distance}'.")
				raise ex

		for name, distance in (
			("rankSpacing", rankSpacing),
			("edgeSpacing", edgeSpacing),
			("arrowLength", arrowLength)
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

		if sweeps is None:
			raise ValueError("Parameter 'sweeps' is None.")
		elif not isinstance(sweeps, int):
			ex = TypeError("Parameter 'sweeps' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(sweeps)}'.")
			raise ex
		elif sweeps < 0:
			ex = ValueError("Parameter 'sweeps' is negative.")
			ex.add_note(f"Got value '{sweeps}'.")
			raise ex

		for name, flag in (
			("modelOrder",    modelOrder),
			("feedbackEdges", feedbackEdges),
			("mergeEdges",    mergeEdges),
			("borderPorts",   borderPorts)
		):
			if flag is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(flag, bool):
				ex = TypeError(f"Parameter '{name}' is not of type 'bool'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(flag)}'.")
				raise ex

		if groupLayout is None:
			raise ValueError("Parameter 'groupLayout' is None.")
		elif not isinstance(groupLayout, GroupLayout):
			ex = TypeError("Parameter 'groupLayout' is not of type 'GroupLayout'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(groupLayout)}'.")
			raise ex

		for name, function in (
			("label",       label),
			("size",        size),
			("boxStyle",    boxStyle),
			("edgeLabel",   edgeLabel),
			("port",        port),
			("ports",       ports),
			("edgePort",    edgePort),
			("group",       group),
			("groupVertex", groupVertex),
			("children",    children)
		):
			if function is not None and not callable(function):
				ex = TypeError(f"Parameter '{name}' is not callable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(function)}'.")
				raise ex

		if borderPorts and group is not None and groupLayout is GroupLayout.Integrated:
			ex = ValueError("Parameter 'borderPorts' isn't supported with groups laid out integrated.")
			ex.add_note("Use 'groupLayout=GroupLayout.Recursive' for border ports with groups.")
			raise ex

		if groupVertex is not None:
			if group is None:
				ex = ValueError("Parameter 'groupVertex' is given without parameter 'group'.")
				ex.add_note("Return the group paths from a group function.")
				raise ex
			elif groupLayout is GroupLayout.Integrated:
				ex = ValueError("Parameter 'groupVertex' isn't supported with groups laid out integrated.")
				ex.add_note("Use 'groupLayout=GroupLayout.Recursive' for groups with vertices.")
				raise ex

		self._direction =         direction
		self._cycleBreaking =     cycleBreaking
		self._ranking =           ranking
		self._exitPointRanking =  exitPointRanking
		self._nodePlacement =     nodePlacement
		self._edgeRouting =       edgeRouting
		self._edgeLabelPosition = edgeLabelPosition
		self._font =              font
		self._padding =           padding
		self._defaultBoxStyle =   defaultBoxStyle
		self._vertexSpacing =     vertexSpacing
		self._componentSpacing =  componentSpacing
		self._rankSpacing =       rankSpacing
		self._edgeSpacing =       edgeSpacing
		self._edgeLabelSpacing =  edgeLabelSpacing
		self._channelMargin =     channelMargin
		self._arrowLength =       arrowLength
		self._portMarkerLength =  portMarkerLength
		self._portSpacing =       portSpacing
		self._sweeps =            sweeps
		self._modelOrder =        modelOrder
		self._feedbackEdges =     feedbackEdges
		self._mergeEdges =        mergeEdges
		self._groupPadding =      groupPadding
		self._groupLayout =       groupLayout
		self._regionPadding =     regionPadding
		self._borderPorts =       borderPorts
		self._label =             label
		self._size =              size
		self._boxStyle =          boxStyle
		self._edgeLabel =         edgeLabel
		self._port =              port
		self._ports =             ports
		self._edgePort =          edgePort
		self._group =             group
		self._groupVertex =       groupVertex
		self._children =          children

	@readonly
	def Direction(self) -> LayoutDirection:
		"""
		Read-only property to access the direction, in which the edges point (:attr:`_direction`).

		:returns: The layout direction.
		"""
		return self._direction

	@readonly
	def CycleBreaking(self) -> _CycleBreaking:
		"""
		Read-only property to access the algorithm reversing edges, until no cycle is left (:attr:`_cycleBreaking`).

		:returns: The cycle breaking.
		"""
		return self._cycleBreaking

	@readonly
	def Ranking(self) -> _Ranking:
		"""
		Read-only property to access the algorithm assigning the vertices to ranks (:attr:`_ranking`).

		:returns: The rank assignment.
		"""
		return self._ranking

	@readonly
	def ExitPointRanking(self) -> _ExitPointRanking:
		"""
		Read-only property to access the rank of the graph's exit points (:attr:`_exitPointRanking`).

		:returns: The exit point ranking.
		"""
		return self._exitPointRanking

	@readonly
	def NodePlacement(self) -> _NodePlacement:
		"""
		Read-only property to access the algorithm assigning the vertices their coordinates (:attr:`_nodePlacement`).

		:returns: The node placement.
		"""
		return self._nodePlacement

	@readonly
	def EdgeRouting(self) -> _EdgeRouting:
		"""
		Read-only property to access the kind of the edges' routes (:attr:`_edgeRouting`).

		:returns: The edge routing.
		"""
		return self._edgeRouting

	@readonly
	def EdgeLabelPosition(self) -> _EdgeLabelPosition:
		"""
		Read-only property to access the position of the edges' labels along their routes (:attr:`_edgeLabelPosition`).

		:returns: The edge label position.
		"""
		return self._edgeLabelPosition

	@readonly
	def Font(self) -> _Font:
		"""
		Read-only property to access the font of the labels (:attr:`_font`).

		:returns: The font.
		"""
		return self._font

	@readonly
	def Padding(self) -> float:
		"""
		Read-only property to access the distance between a label and the border of its box (:attr:`_padding`).

		:returns: The padding.
		"""
		return self._padding

	@readonly
	def DefaultBoxStyle(self) -> BoxStyle:
		"""
		Read-only property to access the style of a vertex' box, for which no box style function returns one
		(:attr:`_defaultBoxStyle`).

		:returns: The box' style.
		"""
		return self._defaultBoxStyle

	@readonly
	def VertexSpacing(self) -> float:
		"""
		Read-only property to access the smallest gap between two boxes of a rank (:attr:`_vertexSpacing`).

		:returns: The vertex spacing.
		"""
		return self._vertexSpacing

	@readonly
	def ComponentSpacing(self) -> float:
		"""
		Read-only property to access the gap between two components placed side by side (:attr:`_componentSpacing`).

		:returns: The component spacing.
		"""
		return self._componentSpacing

	@readonly
	def RankSpacing(self) -> float:
		"""
		Read-only property to access the gap between two ranks of polyline routes (:attr:`_rankSpacing`).

		An orthogonal channel is as high as its tracks need.

		:returns: The rank spacing.
		"""
		return self._rankSpacing

	@readonly
	def EdgeSpacing(self) -> float:
		"""
		Read-only property to access the smallest gap between a long edge and its neighbours (:attr:`_edgeSpacing`).

		:returns: The edge spacing.
		"""
		return self._edgeSpacing

	@readonly
	def EdgeLabelSpacing(self) -> float:
		"""
		Read-only property to access the distance between an edge's label and its route (:attr:`_edgeLabelSpacing`).

		A self-loop's label keeps this distance from the loops around it, too.

		:returns: The edge label spacing.
		"""
		return self._edgeLabelSpacing

	@readonly
	def ChannelMargin(self) -> float:
		"""
		Read-only property to access the distance between a rank and its nearest track (:attr:`_channelMargin`).

		:returns: The channel margin.
		"""
		return self._channelMargin

	@readonly
	def ArrowLength(self) -> float:
		"""
		Read-only property to access the room of an arrowhead at the box, which its edge enters (:attr:`_arrowLength`).

		:returns: The arrow length.
		"""
		return self._arrowLength

	@readonly
	def PortMarkerLength(self) -> float:
		"""
		Read-only property to access the room around each box for the markers outside at its ports
		(:attr:`_portMarkerLength`).

		:returns: The room, ``0`` for no markers outside.
		"""
		return self._portMarkerLength

	@readonly
	def PortSpacing(self) -> float:
		"""
		Read-only property to access the smallest distance of two ports on a side of a box (:attr:`_portSpacing`).

		:returns: The port spacing.
		"""
		return self._portSpacing

	@readonly
	def Sweeps(self) -> int:
		"""
		Read-only property to access the number of sweeps of the crossing reduction (:attr:`_sweeps`).

		:returns: The number of sweeps.
		"""
		return self._sweeps

	@readonly
	def ModelOrder(self) -> bool:
		"""
		Read-only property to access, if the graph's order decides between orders with equally many crossings
		(:attr:`_modelOrder`).

		:returns: ``True``, if the crossing reduction prefers the order of the graph's vertices and edges.
		"""
		return self._modelOrder

	@readonly
	def FeedbackEdges(self) -> bool:
		"""
		Read-only property to access, if the edges closing a cycle run beside all ranks (:attr:`_feedbackEdges`).

		:returns: ``True``, if feedback edges have their own side of the layout.
		"""
		return self._feedbackEdges

	@readonly
	def MergeEdges(self) -> bool:
		"""
		Read-only property to access, if edges sharing a port are merged (:attr:`_mergeEdges`).

		:returns: ``True``, if edges sharing a port are merged into a bus, and parallel edges into one route.
		"""
		return self._mergeEdges

	@readonly
	def GroupPadding(self) -> float:
		"""
		Read-only property to access the gap between a group's border and its content (:attr:`_groupPadding`).

		:returns: The group padding.
		"""
		return self._groupPadding

	@readonly
	def GroupLayout(self) -> _GroupLayout:
		"""
		Read-only property to access the method laying out the groups (:attr:`_groupLayout`).

		:returns: The group layout.
		"""
		return self._groupLayout

	@readonly
	def RegionPadding(self) -> float:
		"""
		Read-only property to access the gap between the border of a compound vertex' region and the region's content
		(:attr:`_regionPadding`).

		:returns: The region padding.
		"""
		return self._regionPadding

	@readonly
	def BorderPorts(self) -> bool:
		"""
		Read-only property to access, if edges to vertices left out end at ports on the layout's frame
		(:attr:`_borderPorts`).

		:returns: ``True``, if the layout has a frame with border ports.
		"""
		return self._borderPorts

	def Compute(self, graph: BaseGraph, vertices: Nullable[Iterable[Vertex]] = None) -> GraphLayout:
		"""
		Compute the layout of a graph, or of some of its vertices.

		Without parameter ``vertices``, every vertex of the graph or subgraph is laid out. Otherwise, only the given
		vertices are laid out, with the edges between them; an edge to a vertex left out is listed in
		:attr:`GraphLayout.OmittedEdges <pyTooling.Graph.Layout.GraphLayout.OmittedEdges>`. With :attr:`BorderPorts`, such
		an edge is routed to a :class:`~pyTooling.Graph.Layout.BorderPortPlacement` on the layout's frame: an inbound edge
		to the side of the first rank, an outbound edge to the side of the last rank. The layout follows the order of
		the graph's vertices, not the order of parameter ``vertices``. The cycle breaking uses only those entry points of
		the graph or subgraph, which are laid out; the depth-first search starts at them in their order.

		A self-loop is drawn as a loop beside its vertex, around its requested port, if the port is on a side facing along
		the rank; several edges between the same two vertices are drawn side by side. An edge's label is placed beside the
		edge's route in the middle rank between its ends, so an edge with a label spans at least two ranks, or at the start
		of the route (:attr:`EdgeLabelPosition`); a self-loop's label is placed beside the loop.

		A vertex' box is as large as its label plus :attr:`Padding` on each side, and at least as large as the size
		function returns for it; an empty label keeps one line's height. A named port's label is written inside the box
		next to the port, :attr:`Padding` away from the border: the vertex' label is centered between the labels of
		opposite sides, so the box grows by twice the longer of the two labels plus :attr:`Padding` across their sides. In a
		box with a header row (:attr:`BoxStyle.Header`, from the box style function or :attr:`DefaultBoxStyle`), the
		vertex' label is in a header row at the box' top instead, as high as the label plus :attr:`Padding` above and below
		it; the ports of the box' west and east side are spread below it, their offsets count from the separator, and the
		box is as wide as the label or as the longest labels of the west and east side side by side, plus :attr:`Padding`
		beside and between them.

		A group's vertex has the group's box, as large as its content, to which the size function doesn't apply; its ports'
		labels are inside the frame, and its content keeps :attr:`GroupPadding` from them. Its header holds its label, so a
		north port of a group's vertex has no label.

		A vertex, for which the children function returns subgraphs, is a compound vertex: every vertex of these subgraphs
		is laid out, too, in the :attr:`~pyTooling.Graph.Layout.VertexPlacement.Regions` of the vertex' placement. Its box
		has a header row with its label, whatever its box style is, and is as large as its regions, or as the size function
		returns. An edge between two vertices of a subgraph is routed in the layout of its region.

		With compound vertices, links are routed, too; the functions for the labels and ports of edges are called with them.
		The route of a link is in the innermost layout placing both ends, directly or in regions. It leaves a region from
		its last rank and enters a region at its first rank, straight across the border of the compound vertex. A link
		between a compound vertex and a vertex inside ends at the box from the inside. A named port of the compound vertex,
		at which such a link ends, is a hierarchical port: the layout of the region decides its position, an order or
		offset given by the ports function doesn't apply. A link between two regions of one compound vertex, or to a vertex
		left out, isn't routed, but listed in
		:attr:`GraphLayout.OmittedEdges <pyTooling.Graph.Layout.GraphLayout.OmittedEdges>`.

		With groups, the group functions are called for the vertices of every region, too. A path names a group of its own
		region, so two regions may use the same path. A compound vertex is a member of a group like any other vertex, but
		not a group's vertex.

		:param graph:           The graph or subgraph to lay out.
		:param vertices:        Optional, the vertices to lay out. Default: ``None``, every vertex.
		:returns:               The layout.
		:raises ValueError:     If parameter 'graph' is None.
		:raises TypeError:      If parameter 'graph' is not of type :class:`~pyTooling.Graph.BaseGraph`.
		:raises LayoutError:    If parameter 'graph' is a graph with subgraphs, which no compound vertex holds, while
		                        parameter 'vertices' is None. |br|
		                        Return them from the children function, pass the graph's own vertices in parameter
		                        'vertices', or lay out each subgraph.
		:raises TypeError:      If parameter 'vertices' is not iterable.
		:raises TypeError:      If an element of parameter 'vertices' is not of type :class:`~pyTooling.Graph.Vertex`.
		:raises NotInSameGraph: If an element of parameter 'vertices' isn't a vertex of parameter 'graph'.
		:raises TypeError:      If the label function returns no :class:`str`.
		:raises TypeError:      If the size function returns neither ``None`` nor a :class:`~pyTooling.Cartesian2D.Size2D`.
		:raises ValueError:     If the size function returns a size with a negative width or height.
		:raises TypeError:      If the box style function returns neither ``None`` nor a :class:`BoxStyle`.
		:raises TypeError:      If the edge label function returns neither ``None`` nor a :class:`str`.
		:raises TypeError:      If the ports function returns no :class:`~typing.Mapping`.
		:raises ValueError:     If the ports function returns a port named ``None``.
		:raises TypeError:      If the ports function returns a port, which is no :class:`~pyTooling.Graph.Layout.Port`.
		:raises TypeError:      If the edge port function returns a name, which isn't hashable.
		:raises LayoutError:    If the edge port function returns a name, which isn't a named port of the vertex.
		:raises TypeError:      If the port function returns no :class:`~pyTooling.Graph.Layout.Port`.
		:raises LayoutError:    If the port function returns a port with a label. |br|
		                        Return a port with a label from the ports function as a named port.
		:raises TypeError:      If the group function returns neither a :class:`str` nor ``None``.
		:raises TypeError:      If the group vertex function returns no :class:`bool`.
		:raises LayoutError:    If the group vertex function returns ``True`` for a vertex outside of groups. |br|
		                        Return a group path for the vertex from the group function, or ``False`` from the group
		                        vertex function.
		:raises LayoutError:    If the group vertex function returns ``True`` for two vertices of one group.
		:raises LayoutError:    If the group vertex function returns ``True`` for a compound vertex. |br|
		                        Return ``False`` from the group vertex function, or ``None`` from the children function.
		:raises LayoutError:    If the ports function returns a north port with a label for a group's vertex. |br|
		                        Return the port without a label, or place it on another side.
		:raises TypeError:      If the children function returns neither ``None`` nor a :class:`~typing.Sequence`.
		:raises TypeError:      If the children function returns an element, which is no :class:`~pyTooling.Graph.Subgraph`.
		:raises NotInSameGraph: If the children function returns a subgraph of another graph.
		:raises LayoutError:    If the children function returns a subgraph twice, or one enclosing the vertex.
		:raises LayoutError:    If a link into a region ends at a port on a side of the compound vertex, which no rank
		                        faces. |br|
		                        Place the port on a side facing the first or last rank.
		:raises LayoutError:    If the links into two regions of a compound vertex end at the same named port.
		"""
		if graph is None:
			raise ValueError("Parameter 'graph' is None.")
		elif not isinstance(graph, BaseGraph):
			ex = TypeError("Parameter 'graph' is not of type 'BaseGraph'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(graph)}'.")
			raise ex

		if vertices is None:
			if self._children is None and isinstance(graph, Graph) and len(graph._subgraphs) > 0:
				ex = LayoutError("Graph has subgraphs, whose vertices aren't laid out with it.")
				ex.add_note(f"Got {len(graph._subgraphs)} subgraphs.")
				ex.add_note("Pass the graph's own vertices in parameter 'vertices', or lay out each subgraph.")
				raise ex

			vertexList = list(graph.IterateVertices())
		elif isinstance(vertices, Vertex):
			ex = TypeError("Parameter 'vertices' is a single element, not an iterable of elements.")
			ex.add_note(f"Got type '{getFullyQualifiedName(vertices)}'.")
			raise ex
		elif not isinstance(vertices, Iterable):
			ex = TypeError("Parameter 'vertices' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(vertices)}'.")
			raise ex
		else:
			subgraph =  graph if isinstance(graph, Subgraph) else None
			selection = set()
			for vertex in vertices:
				if not isinstance(vertex, Vertex):
					ex = TypeError("Element of parameter 'vertices' is not of type 'Vertex'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(vertex)}'.")
					raise ex
				elif vertex._subgraph is not subgraph or (subgraph is None and vertex._graph is not graph):
					ex = NotInSameGraph("Element of parameter 'vertices' isn't a vertex of parameter 'graph'.")
					ex.add_note(f"Got vertex {vertex!r}.")
					raise ex

				selection.add(vertex)

			vertexList = [vertex for vertex in graph.IterateVertices() if vertex in selection]

		level = self._CollectLevels(graph, vertexList, vertices is not None)
		self._ArrangeLevel(level)
		return self._CreateLayout(level)

	def _ArrangeLevel(self, level: Level) -> None:
		"""
		Lay out the vertices of a level and the edges between them, starting at ``(0, 0)``, and record the result in it.

		The regions of its compound vertices are laid out first.

		:param level:       The level.
		:raises TypeError:  If the label function returns no :class:`str`.
		:raises TypeError:  If the size function returns neither ``None`` nor a :class:`~pyTooling.Cartesian2D.Size2D`.
		:raises ValueError: If the size function returns a size with a negative width or height.
		:raises TypeError:  If the box style function returns neither ``None`` nor a :class:`BoxStyle`.
		:raises TypeError:  If the edge label function returns neither ``None`` nor a :class:`str`.
		"""
		vertexList = level._vertices
		index =      level._index
		edges:        list[Edge] = []
		omittedEdges: list[Edge] = []
		for vertex in vertexList:
			for edge in vertex._outboundEdges:
				if edge._destination in index:
					edges.append(edge)
				else:
					omittedEdges.append(edge)

			for edge in vertex._inboundEdges:
				if edge._source not in index:
					omittedEdges.append(edge)

		hasBorderPorts = self._borderPorts and level._owner is None
		borderEdges =    omittedEdges if hasBorderPorts else []
		leftOut =        [edge._destination if edge._source in index else edge._source for edge in borderEdges]
		labels =         {}
		alongSizes =     []
		acrossSizes =    []
		namedPorts =     []
		horizontal =     self._direction.IsHorizontal
		for vertex in dict.fromkeys(vertexList + leftOut):
			if self._label is not None:
				label = self._label(vertex)
			elif vertex._value is not None:
				label = str(vertex._value)
			elif vertex._id is not None:
				label = str(vertex._id)
			else:
				label = ""

			if not isinstance(label, str):
				ex = TypeError("Label function returned no 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(label)}' for vertex {vertex!r}.")
				raise ex

			labels[vertex] = label

		# A box holds its label and its ports' labels: the vertex' label is centered between the labels of opposite sides,
		# or in a header row above the ports of the west and east side, which share the room below it.
		padding = self._padding
		noRooms = {PortSide.North: 0.0, PortSide.East: 0.0, PortSide.South: 0.0, PortSide.West: 0.0}
		portRooms: list[dict[PortSide, float]] = []
		headers:   list[float]                 = []
		for vertex in vertexList:
			minimumSize = None if self._size is None else self._size(vertex)
			if minimumSize is not None:
				if not isinstance(minimumSize, Size2D):
					ex = TypeError("Size function returned neither None nor a 'Size2D'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(minimumSize)}' for vertex {vertex!r}.")
					raise ex
				elif minimumSize._width < 0 or minimumSize._height < 0:
					ex = ValueError("Size function returned a size with a negative width or height.")
					ex.add_note(f"Got {minimumSize!r} for vertex {vertex!r}.")
					raise ex

			style = None if self._boxStyle is None else self._boxStyle(vertex)
			if style is None:
				style = self._defaultBoxStyle
			elif not isinstance(style, BoxStyle):
				ex = TypeError("Box style function returned neither None nor a 'BoxStyle'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(style)}' for vertex {vertex!r}.")
				raise ex

			width, height = self._TextSize(labels[vertex])
			width += 2 * padding
			height += 2 * padding
			rowHeight = 0.0

			vertexPorts = self._NamedPorts(vertex)
			rooms =       noRooms
			if vertexPorts is not None:
				for port in vertexPorts.values():
					if port._label is None:
						continue
					elif rooms is noRooms:
						rooms = dict(noRooms)

					labelWidth, labelHeight = self._TextSize(port._label)
					if port._side is PortSide.West or port._side is PortSide.East:
						rooms[port._side] = max(rooms[port._side], labelWidth + padding)
						rowHeight =         max(rowHeight, labelHeight + 2 * padding)
					else:
						rooms[port._side] = max(rooms[port._side], labelHeight + padding)
						width =             max(width, labelWidth + 2 * padding)

			if vertex in level._regions:
				regionWidth, regionHeight, header, vertexPorts = self._ArrangeRegions(
					level._regions[vertex], labels[vertex], vertexPorts
				)
				width =  max(width, regionWidth, rooms[PortSide.West] + rooms[PortSide.East] + padding)
				height = max(regionHeight, header + rowHeight + rooms[PortSide.North] + rooms[PortSide.South])
				headers.append(header)
			elif style._header:
				headers.append(height)
				width =  max(width, rooms[PortSide.West] + rooms[PortSide.East] + padding)
				height += max(self._font._size + 2 * padding, rowHeight) + rooms[PortSide.North] + rooms[PortSide.South]
			else:
				headers.append(0.0)
				width += 2 * max(rooms[PortSide.West], rooms[PortSide.East])
				height = max(height, rowHeight) + 2 * max(rooms[PortSide.North], rooms[PortSide.South])

			if minimumSize is not None:
				width =  max(width, minimumSize._width)
				height = max(height, minimumSize._height)

			alongSizes.append(height if horizontal else width)
			acrossSizes.append(width if horizontal else height)
			namedPorts.append(vertexPorts)
			portRooms.append(rooms)

		borderLabels: dict[Edge, tuple[str, float, float]] = {}
		for edge, vertex in zip(borderEdges, leftOut):
			width, height =     self._TextSize(labels[vertex])
			borderLabels[edge] = (labels[vertex], height if horizontal else width, width if horizontal else height)

		edgeLabels: dict[Union[Edge, LinkPart], tuple[str, float, float]] = {}
		if self._edgeLabel is not None:
			for edge in edges + borderEdges + [part for part in level._linkParts.values() if part._isLabelled]:
				text = self._edgeLabel(edge._link if isinstance(edge, LinkPart) else edge)
				if text is None:
					continue
				elif not isinstance(text, str):
					ex = TypeError("Edge label function returned neither None nor a 'str'.")
					ex.add_note(
						f"Got type '{getFullyQualifiedName(text)}' for edge from {edge._source!r} to {edge._destination!r}."
					)
					raise ex
				elif text == "":
					continue

				width, height = self._TextSize(text)
				edgeLabels[edge] = (text, height if horizontal else width, width if horizontal else height)

		level._edges =        edges
		level._omittedEdges = omittedEdges
		level._borderEdges =  borderEdges
		level._leftOut =      leftOut
		level._labels =       labels
		level._headers =      headers
		level._namedPorts =   namedPorts
		if len(vertexList) == 0:
			return

		graph =                    level._graph
		entryPoints: list[int] = []
		if graph._entryPoints is not None:
			entryPoints = [index[vertex] for vertex in graph._entryPoints if vertex in index]

		exitPoints: list[int] = []
		if self._exitPointRanking is ExitPointRanking.Last and graph._exitPoints is not None:
			exitPoints = [index[vertex] for vertex in graph._exitPoints if vertex in index]

		# The end points of links follow the vertices, the parts of links follow the edges.
		count =     len(vertexList)
		endPoints = list(level._endPoints.values())
		items =     vertexList + endPoints
		parts =     edges + list(level._linkParts.values())
		headers =   headers + [0.0] * len(endPoints)
		itemPorts = namedPorts + self._EndPointPorts(endPoints)
		pinned =    {number: endPoint._isFirst for number, endPoint in enumerate(endPoints, start=count)}
		request =   self._RequestPort if len(level._linkParts) == 0 else self._RequestLevelPort
		alongSizes.extend(endPoint._along for endPoint in endPoints)
		acrossSizes.extend(endPoint._across for endPoint in endPoints)
		if self._group is None and not hasBorderPorts:
			boxes, ranks, orders, ports, routes, _ = self._Arrange(
				items, parts, alongSizes, acrossSizes, headers, itemPorts, edgeLabels, entryPoints, exitPoints, pinned, request,
				None
			)
		elif self._groupLayout is GroupLayout.Recursive or self._group is None:
			(
				boxes, ranks, orders, ports, routes, level._groups, level._groupVertices, level._borderPorts, frame
			) = self._ArrangeGroups(
				items, parts, alongSizes, acrossSizes, headers, itemPorts, edgeLabels, entryPoints, exitPoints, pinned, request,
				borderLabels, labels, portRooms, level._regions, hasBorderPorts
			)
			if hasBorderPorts:
				level._frame = frame
		else:
			boxes, ranks, orders, ports, routes, level._groups = self._ArrangeIntegrated(
				items, parts, alongSizes, acrossSizes, headers, itemPorts, edgeLabels, entryPoints, exitPoints, pinned, request
			)

		for endPoint, box, endPointPorts in zip(endPoints, boxes[count:], ports[count:]):
			endPoint._box =      box
			endPoint._position = endPointPorts[endPoint][1]

		level._boxes =  boxes[:count]
		level._ranks =  ranks[:count]
		level._orders = orders[:count]
		level._ports =  ports[:count]
		level._routes = routes

	def _CreateLayout(self, level: Level, region: Nullable[RegionPlacement] = None) -> GraphLayout:
		"""
		Create the layout of a level, with the layouts of its compound vertices' regions.

		:param level:  The level, whose layout is computed.
		:param region: Optional, the region holding the layout. Default: ``None``, the outermost layout.
		:returns:      The layout.
		"""
		vertexList =    level._vertices
		labels =        level._labels
		headers =       level._headers
		namedPorts =    level._namedPorts
		boxes =         level._boxes
		ranks =         level._ranks
		orders =        level._orders
		ports =         level._ports
		routes =        level._routes
		groupVertices = level._groupVertices
		borderEdges =   level._borderEdges
		borderPorts =   level._borderPorts
		padding =       self._padding
		layout =        GraphLayout(
			level._graph,
			self._direction,
			self._font,
			self._arrowLength,
			level._omittedEdges + level._omittedLinks,
			level._frame,
			parent=region
		)

		# A port's label is inside the box next to the port, the padding away from the border, and stays on its side; below
		# a header's separator. A group's vertex keeps its label in the group's header.
		framed = {vertex for vertex, _ in groupVertices.values()}

		for node, vertex in enumerate(vertexList):
			box =       boxes[node]
			top =       0.0 if vertex in framed else headers[node]
			placement = VertexPlacement(
				vertex, labels[vertex], box, ranks[node], orders[node], header=top if top > 0 else None, parent=layout
			)
			for name, (side, position) in ports[node].items():
				if isinstance(name, Link):
					continue

				label = namedPorts[node][name]._label
				if label is None:
					PortPlacement(name, side, position, parent=placement)
					continue

				labelWidth, labelHeight = self._TextSize(label)
				if vertex in level._regions:
					# Beside the route, which continues from the port into the box.
					x, y = self._HierarchicalLabelPosition(side, position, labelWidth, labelHeight, box, top)
				elif side is PortSide.West or side is PortSide.East:
					x = box._minX + padding if side is PortSide.West else box._maxX - padding - labelWidth
					y = min(max(position._y - labelHeight / 2, box._minY + top + padding), box._maxY - padding - labelHeight)
				else:
					x = min(max(position._x - labelWidth / 2, box._minX + padding), box._maxX - padding - labelWidth)
					y = box._minY + top + padding if side is PortSide.North else box._maxY - padding - labelHeight

				labelBox = BoundingBox2D(x, y, x + labelWidth, y + labelHeight)
				PortPlacement(name, side, position, label=label, labelBoundingBox=labelBox, parent=placement)

			for inner in level._regions.get(vertex, ()):
				innerBox = self._PlaceRegion(inner, level._regions[vertex][-1] is inner, box)
				self._CreateLayout(inner, RegionPlacement(inner._graph, innerBox, parent=placement))

		for path, box in level._groups.items():
			vertex, header = groupVertices.get(path, (None, None))
			GroupPlacement(path, box, vertex=vertex, header=header, parent=layout)

		for edge, vertex in zip(borderEdges, level._leftOut):
			side, position, labelBox = borderPorts[edge]
			end =                      EdgeEnd.Destination if vertex is edge._destination else EdgeEnd.Source
			BorderPortPlacement(edge, end, labels[vertex], side, position, labelBox, parent=layout)

		placements = layout._placements
		for edge in level._edges + borderEdges:
			self._CreateRoute(
				edge, routes[edge], placements.get(edge._source, None), placements.get(edge._destination, None), layout
			)

		for link, crossed in level._links.items():
			route =       self._JoinLink(level, link, crossed)
			source =      layout._FindPlacement(link._source)
			destination = layout._FindPlacement(link._destination)
			self._CreateRoute(link, route, source, destination, layout)

		return layout

	@staticmethod
	def _CreateRoute(
		edge:        Union[Edge, Link],
		route:       _Route,
		source:      Nullable[VertexPlacement],
		destination: Nullable[VertexPlacement],
		layout:      GraphLayout
	) -> None:
		"""
		Create the route of an edge or link, with its label.

		:param edge:        The edge or link.
		:param route:       The route, as the layout computes it.
		:param source:      The placement of the edge's source, or ``None``, if it is left out.
		:param destination: The placement of the edge's destination, or ``None``, if it is left out.
		:param layout:      The layout holding the route.
		"""
		points, isReversed, sourceSide, destinationSide, sourceName, destinationName, junctions, label = route
		edgeRoute = EdgeRoute(
			edge,
			points,
			isReversed,
			sourceSide=sourceSide,
			destinationSide=destinationSide,
			sourcePort=None if sourceName is None else source._ports[sourceName],
			destinationPort=None if destinationName is None else destination._ports[destinationName],
			junctions=junctions,
			parent=layout
		)

		if label is not None:
			EdgeLabelPlacement(label[0], label[1], parent=edgeRoute)

	def _Arrange(
		self,
		vertexList:  list[Vertex],
		edges:       list[Edge],
		alongSizes:  list[float],
		acrossSizes: list[float],
		headers:     list[float],
		namedPorts:  list[Nullable[dict[Hashable, Port]]],
		edgeLabels:  dict[Edge, tuple[str, float, float]],
		entryPoints: list[int],
		exitPoints:  list[int],
		pinned:      dict[int, bool],
		request:     _PortRequest,
		groupPaths:  Nullable[list[tuple[int, ...]]]
	) -> tuple[
		list[BoundingBox2D[float]], list[int], list[int], list[dict[Hashable, tuple[PortSide, Point2D[float]]]],
		dict[Edge, _Route], dict[int, BoundingBox2D[float]]
	]:
		"""
		Lay out vertices and the edges between them, starting at ``(0, 0)``.

		With groups laid out integrated, the vertices of a group are laid out in one component, so its frame encloses
		them only.

		:param vertexList:  The vertices, in the graph's order.
		:param edges:       The edges between them, in the graph's order.
		:param alongSizes:  Size of each box along a rank; grown, if its ports need more room.
		:param acrossSizes: Size of each box across the ranks; grown, if its ports need more room.
		:param headers:     Height of each box' header row on the screen, above the ports of its west and east side, or
		                    ``0.0``.
		:param namedPorts:  Named ports of each vertex by name, or ``None``.
		:param edgeLabels:  Text, size along a rank and size across the ranks of each edge's label, by edge.
		:param entryPoints: Indices of the entry points, in their order.
		:param exitPoints:  Indices of the exit points, which go to the last rank.
		:param pinned:      Vertices (by index) put into the first (``True``) or last rank (``False``) of their component.
		:param request:     Function returning the port requested for an edge's end at a vertex, and its name.
		:param groupPaths:  The numbers of each vertex' groups, enclosing groups first, for groups laid out integrated;
		                    else ``None``.
		:returns:           A 6-tuple consisting of:

		                    * The box of each vertex.
		                    * The rank of each vertex.
		                    * The order of each vertex.
		                    * The side and position of each vertex' named ports by name.
		                    * The route of each edge: its points, if it was reversed, the sides of its ports, the names of
		                      its named ports, its junctions, and its label's text and box.
		                    * The frame of each group by number.
		"""
		index =      {vertex: number for number, vertex in enumerate(vertexList)}
		horizontal = self._direction.IsHorizontal
		# Components: union-find over the edges, numbered in the order of their first vertex.
		root = list(range(len(vertexList)))

		def find(node: int) -> int:
			"""
			Nested function returning the representative of a vertex' component, shortening the path to it.

			:param node: Index of a vertex.
			:returns:    Index of the representative.
			"""
			while root[node] != node:
				root[node] = root[root[node]]
				node =       root[node]

			return node

		for edge in edges:
			first =  find(index[edge._source])
			second = find(index[edge._destination])
			if first != second:
				root[max(first, second)] = min(first, second)

		if groupPaths is not None:
			outermost: dict[int, int] = {}
			for node, path in enumerate(groupPaths):
				if len(path) > 0:
					first =  find(outermost.setdefault(path[0], node))
					second = find(node)
					if first != second:
						root[max(first, second)] = min(first, second)

		components: dict[int, list[int]] = {}
		for node in range(len(vertexList)):
			components.setdefault(find(node), []).append(node)

		componentEdges: dict[int, list[Edge]] = {representative: [] for representative in components}
		for edge in edges:
			componentEdges[find(index[edge._source])].append(edge)

		# Lay out each component in abstract coordinates: 'along' a rank and 'across' the ranks.
		alongs:     list[float]                                  = [0.0] * len(vertexList)
		acrosses:   list[float]                                  = [0.0] * len(vertexList)
		rankOf:     list[int]                                    = [0] * len(vertexList)
		orderOf:    list[int]                                    = [0] * len(vertexList)
		routes:     dict[Edge, _AbstractRoute]                   = {}
		portPoints: dict[int, dict[Hashable, _AbstractPort]]     = {}
		frames:     dict[int, tuple[float, float, float, float]] = {}
		labelRanks =  set() if self._edgeLabelPosition is EdgeLabelPosition.Source else set(edgeLabels)
		offset =      0.0
		totalAcross = 0.0
		for representative, nodes in components.items():
			alongMin, alongMax, acrossMax = self._LayoutComponent(
				nodes, componentEdges[representative], index, alongSizes, acrossSizes, headers, namedPorts, edgeLabels,
				labelRanks, entryPoints, exitPoints, pinned, request, groupPaths, offset, alongs, acrosses, rankOf, orderOf,
				routes, portPoints, frames
			)
			offset += alongMax - alongMin + self._componentSpacing
			totalAcross = max(totalAcross, acrossMax)

		# Map the abstract coordinates onto the direction's x and y.
		flipped = self._direction is LayoutDirection.BottomToTop or self._direction is LayoutDirection.RightToLeft

		def transform(along: float, across: float) -> tuple[float, float]:
			"""
			Nested function mapping a point's abstract coordinates onto x and y.

			:param along:  Coordinate along a rank.
			:param across: Coordinate across the ranks.
			:returns:      A 2-tuple consisting of:

			               * The x-coordinate.
			               * The y-coordinate.
			"""
			if flipped:
				across = totalAcross - across

			if horizontal:
				return across, along

			return along, across

		toSide = {abstract: side for side, abstract in self._ABSTRACT_SIDES[self._direction].items()}
		boxes =  []
		ports =  []
		for node in range(len(vertexList)):
			x1, y1 = transform(alongs[node] - alongSizes[node] / 2, acrosses[node] - acrossSizes[node] / 2)
			x2, y2 = transform(alongs[node] + alongSizes[node] / 2, acrosses[node] + acrossSizes[node] / 2)
			boxes.append(BoundingBox2D(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)))
			ports.append({
				name: (toSide[side], Point2D(*transform(*point))) for name, (side, point) in portPoints[node].items()
			})

		result: dict[Edge, _Route] = {}
		for edge in edges:
			points, isReversed, sourceSide, destinationSide, sourceName, destinationName, junctions, label = routes[edge]
			if label is None:
				labelBox = None
			else:
				x1, y1 =   transform(label[1], label[2])
				x2, y2 =   transform(label[3], label[4])
				labelBox = (label[0], BoundingBox2D(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)))

			result[edge] = (
				[Point2D(*transform(along, across)) for along, across in points],
				isReversed,
				toSide[sourceSide],
				toSide[destinationSide],
				sourceName,
				destinationName,
				[Point2D(*transform(along, across)) for along, across in junctions],
				labelBox
			)

		groupBoxes: dict[int, BoundingBox2D[float]] = {}
		for group, (alongMin, alongMax, acrossMin, acrossMax) in frames.items():
			x1, y1 =            transform(alongMin, acrossMin)
			x2, y2 =            transform(alongMax, acrossMax)
			groupBoxes[group] = BoundingBox2D(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))

		return boxes, rankOf, orderOf, ports, result, groupBoxes

	def _TextSize(self, text: str) -> tuple[float, float]:
		"""
		Return the size of a text in the layout's font.

		:param text: The text, lines separated by newlines.
		:returns:    A 2-tuple consisting of:

		             * The width of the longest line.
		             * The height of all lines.
		"""
		font =  self._font
		lines = text.split("\n")
		return (
			max(len(line) for line in lines) * font._characterWidth * font._size,
			font._size * (1 + (len(lines) - 1) * self._LINE_HEIGHT)
		)

	def _LayoutComponent(
		self,
		nodes:       list[int],
		edges:       list[Edge],
		index:       dict[Vertex, int],
		alongSizes:  list[float],
		acrossSizes: list[float],
		headers:     list[float],
		namedPorts:  list[Nullable[dict[Hashable, Port]]],
		edgeLabels:  dict[Edge, tuple[str, float, float]],
		labelRanks:  set[Edge],
		entryPoints: list[int],
		exitPoints:  list[int],
		pinned:      dict[int, bool],
		request:     _PortRequest,
		groupPaths:  Nullable[list[tuple[int, ...]]],
		offset:      float,
		alongs:      list[float],
		acrosses:    list[float],
		rankOf:      list[int],
		orderOf:     list[int],
		routes:      dict[Edge, _AbstractRoute],
		portPoints:  dict[int, dict[Hashable, _AbstractPort]],
		frames:      dict[int, tuple[float, float, float, float]]
	) -> tuple[float, float, float]:
		"""
		Lay out one component in abstract coordinates and record the result in the given lists.

		With :attr:`EdgeLabelPosition.Source`, the component is first laid out without ranks for the labels. If a label has
		no place at the start of its line, the labels of this side of the box get a rank, and the component is laid out
		again.

		:param nodes:       Indices of the component's vertices, in the graph's order.
		:param edges:       Edges of the component, in the graph's order.
		:param index:       Index of every laid out vertex.
		:param alongSizes:  Size of each box along a rank.
		:param acrossSizes: Size of each box across the ranks.
		:param headers:     Height of each box' header row on the screen, above the ports of its west and east side, or
		                    ``0.0``.
		:param namedPorts:  Named ports of each vertex by name, or ``None``.
		:param edgeLabels:  Text, size along a rank and size across the ranks of each edge's label, by edge.
		:param labelRanks:  The edges with a label, which pass a rank for it.
		:param entryPoints: Indices of the entry points, in their order.
		:param exitPoints:  Indices of the exit points, which go to the last rank.
		:param pinned:      Vertices (by index) put into the first (``True``) or last rank (``False``).
		:param request:     Function returning the port requested for an edge's end at a vertex, and its name.
		:param groupPaths:  The numbers of each vertex' groups, enclosing groups first, for groups laid out integrated;
		                    else ``None``.
		:param offset:      Coordinate along the ranks, where the component starts.
		:param alongs:      Receives the coordinate of each box' center along its rank.
		:param acrosses:    Receives the coordinate of each box' center across the ranks.
		:param rankOf:      Receives the rank of each vertex.
		:param orderOf:     Receives the index of each vertex in its rank.
		:param routes:      Receives the route points, the reversal, the abstract sides of the source's and the
		                    destination's port, the names of their named ports, the junctions and the label of each
		                    edge.
		:param portPoints:  Receives the abstract side and the point of each vertex' named ports.
		:param frames:      Receives the smallest and largest coordinate along and across the ranks of each group's frame,
		                    for groups laid out integrated.
		:returns:           A 3-tuple consisting of:

		                    * The smallest coordinate along the ranks.
		                    * The largest coordinate along the ranks.
		                    * The largest coordinate across the ranks.
		"""
		count = len(nodes)
		local = {node: number for number, node in enumerate(nodes)}

		# Edges as pairs of local indices; self-loops are drawn beside their vertex.
		pairs:     list[tuple[int, int]] = []
		pairEdges: list[Edge]            = []
		selfLoops: list[list[Edge]]      = [[] for _ in range(count)]
		for edge in edges:
			source =      local[index[edge._source]]
			destination = local[index[edge._destination]]
			if source == destination:
				selfLoops[source].append(edge)
			else:
				pairs.append((source, destination))
				pairEdges.append(edge)

		starts = [local[node] for node in entryPoints if node in local]
		if (
			self._cycleBreaking is CycleBreaking.DepthFirst or
			(self._cycleBreaking is CycleBreaking.Automatic and len(starts) > 0)
		):
			sequence = self._BreakCyclesDepthFirst(count, pairs, starts)
		else:
			sequence = self._BreakCycles(count, pairs, [1] * len(pairs))

		position = [0] * count
		for number, node in enumerate(sequence):
			position[node] = number

		oriented =      []
		reversedPairs = []
		for source, destination in pairs:
			if position[source] < position[destination]:
				oriented.append((source, destination))
				reversedPairs.append(False)
			else:
				oriented.append((destination, source))
				reversedPairs.append(True)

		# Ranks: an edge, whose label needs a rank, passes a node of its own, so it spans at least two ranks, and its label
		# has a rank between the edge's ends.
		nodeCount = count
		if len(labelRanks) == 0:
			rankSequence = sequence
			rankPairs =    oriented
		else:
			rankSequence = []
			rankPairs =    []

			passes: dict[int, list[int]] = {}
			for number, (top, bottom) in enumerate(oriented):
				if pairEdges[number] in labelRanks:
					rankPairs.append((top, nodeCount))
					rankPairs.append((nodeCount, bottom))
					passes.setdefault(top, []).append(nodeCount)
					nodeCount += 1
				else:
					rankPairs.append((top, bottom))

			for node in sequence:
				rankSequence.append(node)
				rankSequence.extend(passes.get(node, ()))

		# Parts of a component, which only groups join: a root before the first node of each part joins them for the
		# network simplex.
		heads: list[int] = []
		if groupPaths is not None and self._ranking is Ranking.NetworkSimplex:
			neighbours: list[list[int]] = [[] for _ in range(nodeCount)]
			for top, bottom in rankPairs:
				neighbours[top].append(bottom)
				neighbours[bottom].append(top)

			reached = [False] * nodeCount
			for node in rankSequence:
				if not reached[node]:
					heads.append(node)
					reached[node] = True
					stack =         [node]
					while len(stack) > 0:
						for other in neighbours[stack.pop()]:
							if not reached[other]:
								reached[other] = True
								stack.append(other)

		if len(heads) > 1:
			rank = self._AssignRanksNetworkSimplex(
				nodeCount + 1, [nodeCount] + rankSequence, rankPairs + [(nodeCount, head) for head in heads]
			)[:nodeCount]
			used =    sorted(set(rank))
			compact = {value: number for number, value in enumerate(used)}
			rank =    [compact[value] for value in rank]
		elif self._ranking is Ranking.NetworkSimplex:
			rank = self._AssignRanksNetworkSimplex(nodeCount, rankSequence, rankPairs)
		else:
			rank = self._AssignRanksLongestPath(nodeCount, rankSequence, rankPairs)

		# Exit points without outbound edges go to the last rank.
		lastNodes = [local[node] for node in exitPoints if node in local]
		if len(lastNodes) > 0:
			hasSuccessor = [False] * count
			for top, _ in oriented:
				hasSuccessor[top] = True

			lastRank = max(rank)
			for node in lastNodes:
				if not hasSuccessor[node]:
					rank[node] = lastRank

			used =    sorted(set(rank))
			compact = {value: number for number, value in enumerate(used)}
			rank =    [compact[value] for value in rank]

		# Pinned vertices: the ends of edges leaving a group or the frame go into the first or last rank; the last rank is
		# below every other vertex and every edge label's node.
		first = [number for number, node in enumerate(nodes) if pinned.get(node, False)]
		last =  [number for number, node in enumerate(nodes) if pinned.get(node, True) is False]
		if len(first) > 0 or len(last) > 0:
			deepest = 1 + max(rank[number] for number in range(len(rank)) if number >= count or nodes[number] not in pinned)
			for number in first:
				rank[number] = -1

			for number in last:
				rank[number] = deepest

			used =    sorted(set(rank))
			compact = {value: rank for rank, value in enumerate(used)}
			rank =    [compact[value] for value in rank]

		rank = rank[:count]

		# Feedback edges: the reversed edges closing a cycle, which run in a column of their own beside the ranks.
		if self._feedbackEdges:
			feedback = self._FindFeedbackEdges(count, pairs, reversedPairs)
		else:
			feedback = set()

		# Long edges: a chain of dummy nodes, one per rank between the ends. Merged parallel edges share a chain; an edge
		# with a label has a chain of its own, whose dummy node in the middle or next to the source carries the label.
		chains:        list[list[int]]      = []
		chainEdges:    list[list[Edge]]     = []
		chainReversed: list[bool]           = []
		requests:      list[Nullable[Port]] = []
		names:         list[Hashable]       = []
		sources:       list[bool]           = []
		columns:       list[int]            = []
		merged:        dict[tuple, int]     = {}
		labelNodes:    dict[int, int]       = {}
		atSource = self._edgeLabelPosition is EdgeLabelPosition.Source
		for number, (top, bottom) in enumerate(oriented):
			edge =         pairEdges[number]
			isReversed =   reversedPairs[number]
			topVertex =    edge._destination if isReversed else edge._source
			bottomVertex = edge._source if isReversed else edge._destination

			topRequest, topName =       request(topVertex, edge, namedPorts[index[topVertex]])
			bottomRequest, bottomName = request(bottomVertex, edge, namedPorts[index[bottomVertex]])
			if self._mergeEdges and edge not in edgeLabels:
				key = (
					top, bottom, isReversed,
					None if topRequest is None else (topRequest._side, topRequest._order, topRequest._offset),
					None if bottomRequest is None else (bottomRequest._side, bottomRequest._order, bottomRequest._offset),
					topName, bottomName
				)
				if key in merged:
					chainEdges[merged[key]].append(edge)
					continue

				merged[key] = len(chains)

			chain = [top]
			if number in feedback:
				columns.append(len(chains))
			else:
				for dummyRank in range(rank[top] + 1, rank[bottom]):
					dummy = len(rank)
					rank.append(dummyRank)
					chain.append(dummy)

			chain.append(bottom)
			if edge in labelRanks and number not in feedback:
				if not atSource:
					labelNodes[len(chains)] = chain[(len(chain) - 1) // 2]
				else:
					labelNodes[len(chains)] = chain[-2] if isReversed else chain[1]

			chains.append(chain)
			chainEdges.append([edge])
			chainReversed.append(isReversed)
			requests.append(topRequest)
			requests.append(bottomRequest)
			names.append(topName)
			names.append(bottomName)
			sources.append(not isReversed)
			sources.append(isReversed)

		# Groups laid out integrated: each node's groups; a group's empty ranks get a placeholder node.
		if groupPaths is None:
			nodePaths = None
		else:
			nodePaths, spans = self._FrameNodes([groupPaths[node] for node in nodes], rank, chains)

		# The columns of the feedback edges, the shortest one innermost: their dummy nodes follow all other nodes.
		innerCount = len(rank)
		columns.sort(key=lambda number: rank[chains[number][-1]] - rank[chains[number][0]])
		for number in columns:
			chain =       chains[number]
			chain[1:-1] = range(len(rank), len(rank) + rank[chain[-1]] - rank[chain[0]] - 1)
			rank.extend(range(rank[chain[0]] + 1, rank[chain[-1]]))
			if chainEdges[number][0] in labelRanks:
				labelNodes[number] = chain[-2] if atSource else chain[(len(chain) - 1) // 2]

		if nodePaths is not None:
			nodePaths.extend([()] * (len(rank) - innerCount))

		rankCount = 1 + max(rank)
		ranks: list[list[int]] = [[] for _ in range(rankCount)]
		for node, nodeRank in enumerate(rank):
			ranks[nodeRank].append(node)

		sizes =  [alongSizes[node] for node in nodes]
		depths = [acrossSizes[node] for node in nodes]
		loops, westLoopRoom, eastLoopRoom = self._PlaceSelfLoops(
			selfLoops, index, namedPorts, edgeLabels, depths, [headers[node] for node in nodes], request
		)

		# A feedback edge leaves and enters a box on the side of the columns, if it has no self-loops there.
		toAbstract = self._ABSTRACT_SIDES[self._direction]
		columnPort = Port(next(side for side in PortSide if toAbstract[side] is PortSide.East))
		columnEnds = []
		for number in columns:
			for end, node in ((2 * number, chains[number][0]), (2 * number + 1, chains[number][-1])):
				if requests[end] is None and eastLoopRoom[node] == 0:
					requests[end] = columnPort
					columnEnds.append(end)

		# Ports: each end of a chain gets a connection point; its rank among the ends of its node guides the crossing
		# reduction. The chains' edges between two ranks are numbered: edge n has the ends 2 * n (upper) and 2 * n + 1.
		vertexPorts = [namedPorts[node] for node in nodes]
		connections = self._ConnectPorts(chains, requests, names, sources, vertexPorts)
		reserves =    [headers[node] for node in nodes]
		westRanks, eastRanks = self._RankPorts(chains, connections, sizes, depths, reserves)

		upperEnds: list[list[int]]                          = [[] for _ in rank]
		lowerEnds: list[list[int]]                          = [[] for _ in rank]
		portRanks: list[float]                              = []
		around:    list[tuple[int, int, int, float, float]] = []
		for number, chain in enumerate(chains):
			last = len(chain) - 1
			for step in range(last):
				first =  chain[step]
				second = chain[step + 1]
				lowerEnds[first].append(len(portRanks) + 1)
				upperEnds[second].append(len(portRanks))
				for end, atVertex, node, otherNode in (
					(2 * number,     step == 0,        first,  second),
					(2 * number + 1, step + 1 == last, second, first)
				):
					if not atVertex:
						portRanks.append(0.0)
						continue

					if westRanks[end] != eastRanks[end]:
						around.append((len(portRanks), node, otherNode, westRanks[end], eastRanks[end]))

					portRanks.append(westRanks[end])

		ranks =    self._OrderRanks(
			ranks, upperEnds, lowerEnds, portRanks, around, self._sweeps, nodePaths, count if self._modelOrder else 0,
			innerCount
		)
		position = [0] * len(rank)
		for nodeRank in ranks:
			for order, node in enumerate(nodeRank):
				position[node] = order

		# A feedback edge leads straight from its box to its column, if no other box or label is between them; otherwise it
		# leaves its box towards the next rank.
		innerRanks =   [[node for node in nodeRank if node < innerCount] for nodeRank in ranks]
		straightEnds = self._StraightEnds(
			chains, columns, columnEnds, connections[1], connections[4], labelNodes, innerRanks, rank
		)
		if len(straightEnds) < len(columnEnds):
			for end in columnEnds:
				if end not in straightEnds:
					requests[end] = None

			connections = self._ConnectPorts(chains, requests, names, sources, vertexPorts)
			westRanks, eastRanks = self._RankPorts(chains, connections, sizes, depths, reserves)

		for end in straightEnds:
			node = chains[end // 2][0 if end % 2 == 0 else -1]
			connections[5][(node, PortSide.East)].remove(connections[1][end])

		# Connection points on the sides of the boxes; boxes grow, if their ports need more room.
		endSide, endPosition, endEntry, endAround, endKey, lowRoom, highRoom, namedPositions = self._AssignPorts(
			connections, sources, westRanks, eastRanks, ranks, rank, position, sizes, depths, westLoopRoom, eastLoopRoom,
			reserves
		)

		# Labels at the start of their lines. The labels without a place there need a rank, like the other labels of the
		# same side of the box, so the boxes at the lines' other ends stay in one rank: lay out the component again.
		startLabels: dict[int, tuple[int, int, float]] = {}
		if atSource and len(edgeLabels) > 0:
			startLabels, rankLabels = self._PlaceStartLabels(
				chains, chainEdges, sources, edgeLabels, endSide, endPosition, sizes, westLoopRoom, eastLoopRoom, lowRoom,
				highRoom
			)
			if not rankLabels <= labelRanks:
				return self._LayoutComponent(
					nodes, edges, index, alongSizes, acrossSizes, headers, namedPorts, edgeLabels, labelRanks | rankLabels,
					entryPoints, exitPoints, pinned, request, groupPaths, offset, alongs, acrosses, rankOf, orderOf, routes,
					portPoints, frames
				)

			labelNodes = {number: node for number, node in labelNodes.items() if number not in startLabels}

		labelsBefore = self._SelectLabelSides(innerRanks, [node for node in labelNodes.values() if node < innerCount])
		for number, node in enumerate(nodes):
			alongSizes[node] =  sizes[number]
			acrossSizes[node] = depths[number]

		# Sizes of the nodes along a rank; a vertex reserves room for its self-loops and lanes beside it, a dummy node for
		# the label beside it.
		leftRoom =    [max(loops + lanes, self._portMarkerLength) for loops, lanes in zip(westLoopRoom, lowRoom)]
		rightRoom =   [max(loops + lanes, self._portMarkerLength) for loops, lanes in zip(eastLoopRoom, highRoom)]
		leftExtent =  [size / 2 + room for size, room in zip(sizes, leftRoom)] + [0.0] * (len(rank) - count)
		rightExtent = [size / 2 + room for size, room in zip(sizes, rightRoom)] + [0.0] * (len(rank) - count)
		for number, node in labelNodes.items():
			if node in labelsBefore:
				leftExtent[node] = self._edgeLabelSpacing + edgeLabels[chainEdges[number][0]][1]
			else:
				rightExtent[node] = self._edgeLabelSpacing + edgeLabels[chainEdges[number][0]][1]

		for number, (_, node, low) in startLabels.items():
			leftExtent[node] =  max(leftExtent[node], -low)
			rightExtent[node] = max(rightExtent[node], low + edgeLabels[chainEdges[number][0]][1])

		segments = []
		for number, chain in enumerate(chains):
			if chain[1] >= innerCount or 2 * number in straightEnds:
				continue

			last = len(chain) - 1
			for step in range(last):
				segments.append((
					chain[step],
					chain[step + 1],
					endEntry[2 * number] if step == 0 else 0.0,
					endEntry[2 * number + 1] if step + 1 == last else 0.0
				))

		# The coordinates of all nodes but the points of the feedback edges' columns.
		innerLeft =  leftExtent[:innerCount]
		innerRight = rightExtent[:innerCount]

		# Groups laid out integrated: the nodes of a rank keep the frames' padding, and nodes outside of a frame keep
		# off it in every rank it spans.
		separations = None if nodePaths is None else self._FrameSeparations(
			innerRanks, nodePaths, count, innerLeft, innerRight
		)
		if self._nodePlacement is NodePlacement.BrandesKoepf:
			along = self._AssignCoordinatesBrandesKoepf(innerRanks, segments, count, innerLeft, innerRight)
		elif self._nodePlacement is NodePlacement.BrandesKoepfCompacted:
			along = self._CompactCoordinates(
				self._AssignCoordinatesBrandesKoepf(innerRanks, segments, count, innerLeft, innerRight),
				innerRanks, segments, count, innerLeft, innerRight
			)
		else:
			along = self._AssignCoordinatesNetworkSimplex(innerRanks, segments, count, innerLeft, innerRight, separations)

		if separations is not None and self._nodePlacement is not NodePlacement.NetworkSimplex:
			along = self._SeparateCoordinates(along, separations)[:innerCount]

		alongMin = min(along[node] - leftExtent[node] for node in range(innerCount))
		alongMax = max(along[node] + rightExtent[node] for node in range(innerCount))
		if nodePaths is not None:
			frameAlongs = self._FrameExtents(along, leftExtent, rightExtent, nodePaths)
			alongMin =    min([alongMin] + [low for low, _ in frameAlongs.values()])
			alongMax =    max([alongMax] + [high for _, high in frameAlongs.values()])

		# The columns of the feedback edges, beside the boxes, labels and frames of the ranks they pass.
		if len(columns) > 0:
			borders = [max(along[node] + rightExtent[node] for node in nodeRank) for nodeRank in innerRanks]
			if nodePaths is not None:
				for group, (_, high) in frameAlongs.items():
					first, last, _ = spans[group]
					for groupRank in range(first, last + 1):
						borders[groupRank] = max(borders[groupRank], high)

			along.extend([0.0] * (len(rank) - innerCount))
			self._PlaceColumns(chains, columns, straightEnds, rank, borders, along, rightExtent, endEntry)
			alongMax = max([alongMax] + borders)

		shift = offset - alongMin
		along = [coordinate + shift for coordinate in along]

		# Ranks across: as thick as their thickest box or label; orthogonal channels as high as their tracks need.
		thickness = [0.0] * rankCount
		for number in range(count):
			thickness[rank[number]] = max(thickness[rank[number]], depths[number] + 2 * self._portMarkerLength)

		for number, node in labelNodes.items():
			thickness[rank[node]] = max(thickness[rank[node]], edgeLabels[chainEdges[number][0]][2])

		# Room above and below the ranks for the labels at the start of the lines.
		labelsAbove = [0.0] * rankCount
		labelsBelow = [0.0] * rankCount
		for number, (_, node, _) in startLabels.items():
			nodeRank = rank[node]
			room =     (
				depths[node] / 2 + self._portMarkerLength + self._edgeLabelSpacing + edgeLabels[chainEdges[number][0]][2] -
				thickness[nodeRank] / 2
			)
			if chainReversed[number]:
				labelsAbove[nodeRank] = max(labelsAbove[nodeRank], room)
			else:
				labelsBelow[nodeRank] = max(labelsBelow[nodeRank], room)

		orthogonal = self._edgeRouting is EdgeRouting.Orthogonal
		gaps =       [max(self._rankSpacing, self._arrowLength)] * (rankCount - 1)
		if orthogonal:
			# Arrowheads: a channel reserves their room at its upper or lower side, where an edge enters a box.
			upperArrows = [0.0] * (rankCount - 1)
			lowerArrows = [0.0] * (rankCount - 1)
			for end, side in enumerate(endSide):
				if not sources[end]:
					endRank = rank[chains[end // 2][0 if end % 2 == 0 else -1]]
					if side is PortSide.North and endRank > 0:
						lowerArrows[endRank - 1] = max(self._arrowLength - labelsAbove[endRank], 0.0)
					elif side is PortSide.South and endRank < rankCount - 1:
						upperArrows[endRank] = max(self._arrowLength - labelsBelow[endRank], 0.0)

			tracks, junctions, trackCounts, doglegs = self._AssignChannels(
				chains, endEntry, endKey, rank, along, rankCount - 1
			)
			for channel, trackCount in enumerate(trackCounts):
				gaps[channel] = (
					upperArrows[channel] + 2 * self._channelMargin + max(trackCount - 1, 0) * self._edgeSpacing +
					lowerArrows[channel]
				)

		# Groups laid out integrated: room for the frames' padding below their last rank, and for their padding and label
		# above their first rank.
		if nodePaths is not None:
			opening, closing, frameStarts, frameEnds = self._FrameRooms(spans, rankCount)
		else:
			opening = [0.0] * rankCount
			closing = [0.0] * rankCount

		for number in range(rankCount):
			opening[number] += labelsAbove[number]
			closing[number] += labelsBelow[number]

		for channel in range(rankCount - 1):
			gaps[channel] += closing[channel] + opening[channel + 1]

		# A route leading around a box of the first or last rank needs room before or after the ranks.
		leading =  0.0
		trailing = 0.0
		for number, chain in enumerate(chains):
			if endSide[2 * number] is PortSide.North and rank[chain[0]] == 0:
				leading = max(leading, endAround[2 * number] - self._portMarkerLength)

			if endSide[2 * number + 1] is PortSide.South and rank[chain[-1]] == rankCount - 1:
				trailing = max(trailing, endAround[2 * number + 1] - self._portMarkerLength)

		leading += opening[0]
		trailing += closing[-1]

		bandStart =    [0.0] * rankCount
		bandStart[0] = leading
		for number in range(1, rankCount):
			bandStart[number] = bandStart[number - 1] + thickness[number - 1] + gaps[number - 1]

		middles = [bandStart[rank[number]] + thickness[rank[number]] / 2 for number in range(count)]
		for number, node in enumerate(nodes):
			alongs[node] =     along[number]
			acrosses[node] =   middles[number]
			rankOf[node] =     rank[number]
			portPoints[node] = {
				name: (side, self._PortPoint(side, value, along[number], middles[number], sizes[number], depths[number]))
				for name, (side, value) in namedPositions[number].items()
			}

		for nodeRank in ranks:
			for order, node in enumerate(nodeRank):
				if node < count:
					orderOf[nodes[node]] = order

		# Frames: as wide as their nodes, plus padding; from their first rank, plus padding and label, to their last rank.
		if nodePaths is not None:
			header = self._font._size * self._LINE_HEIGHT
			for group, (low, high) in frameAlongs.items():
				first, last, _ = spans[group]
				frames[group] = (
					low + shift,
					high + shift,
					bandStart[first] - labelsAbove[first] - frameStarts[group] * (self._groupPadding + header),
					bandStart[last] + thickness[last] + labelsBelow[last] + frameEnds[group] * self._groupPadding
				)

		# Labels: beside their dummy node, on its selected side; centered in its rank, or at the rank's border, where the
		# route from the edge's source enters it.
		chainLabels: dict[int, _AbstractLabel] = {}
		for number, node in labelNodes.items():
			text, labelAlong, labelAcross = edgeLabels[chainEdges[number][0]]
			middle =                        bandStart[rank[node]] + thickness[rank[node]] / 2
			if atSource:
				margin = (thickness[rank[node]] - labelAcross) / 2
				middle += margin if chainReversed[number] else -margin

			if node in labelsBefore:
				start = along[node] - self._edgeLabelSpacing - labelAlong
			else:
				start = along[node] + self._edgeLabelSpacing

			chainLabels[number] = (text, start, middle - labelAcross / 2, start + labelAlong, middle + labelAcross / 2)

		# Labels at the start of their lines: beside the line's first piece.
		for number, (_, node, low) in startLabels.items():
			text, labelAlong, labelAcross = edgeLabels[chainEdges[number][0]]
			start =                         along[node] + low
			if chainReversed[number]:
				top = middles[node] - depths[node] / 2 - self._portMarkerLength - self._edgeLabelSpacing - labelAcross
			else:
				top = middles[node] + depths[node] / 2 + self._portMarkerLength + self._edgeLabelSpacing

			chainLabels[number] = (text, start, top, start + labelAlong, top + labelAcross)

		# Polylines: the boxes and labels of each rank, which a line from a port to the next rank must not cross. A line
		# with a label at its start is vertical up to the end of the label's room.
		obstacles: list[list[tuple[int, float, float, float, float]]] = [[] for _ in range(rankCount)]
		if not orthogonal:
			for number in range(count):
				obstacles[rank[number]].append((
					number,
					along[number] - sizes[number] / 2 - westLoopRoom[number],
					along[number] + sizes[number] / 2 + eastLoopRoom[number],
					middles[number] - depths[number] / 2,
					middles[number] + depths[number] / 2
				))

			for number, label in chainLabels.items():
				if number in startLabels:
					node =  startLabels[number][1]
					owner = -1
				else:
					node = owner = labelNodes[number]

				obstacles[rank[node]].append((owner, label[1], label[3], label[2], label[4]))

			lineStart =  [start - room for start, room in zip(bandStart, labelsAbove)]
			lineLength = [size + above + below for size, above, below in zip(thickness, labelsAbove, labelsBelow)]
			stubs =      {end for end, _, _ in startLabels.values()}

		# Routes: from the first to the last node of each chain; a reversed edge's route is turned around.
		for number, chain in enumerate(chains):
			if orthogonal:
				trackLines =  []
				doglegLines = []
				for step, track in enumerate(tracks[number]):
					channel = rank[chain[step]]
					first =   (
						bandStart[channel] + thickness[channel] + closing[channel] + upperArrows[channel] + self._channelMargin
					)
					trackLines.append(first + track * self._edgeSpacing)
					if doglegs[number][step] is None:
						doglegLines.append(None)
					else:
						turn, second, after = doglegs[number][step]
						doglegLines.append((turn, first + second * self._edgeSpacing, after))

				points, dots = self._RouteChain(
					chain, number, endSide, endPosition, endEntry, endAround, along, middles, sizes, depths, rank, bandStart,
					thickness, trackLines, doglegLines, junctions[number], None, None
				)
			else:
				points, dots = self._RouteChain(
					chain, number, endSide, endPosition, endEntry, endAround, along, middles, sizes, depths, rank, lineStart,
					lineLength, None, None, None, obstacles, stubs
				)

			if chainReversed[number]:
				points.reverse()
				sourceSide =      endSide[2 * number + 1]
				destinationSide = endSide[2 * number]
				sourceName =      names[2 * number + 1]
				destinationName = names[2 * number]
			else:
				sourceSide =      endSide[2 * number]
				destinationSide = endSide[2 * number + 1]
				sourceName =      names[2 * number]
				destinationName = names[2 * number + 1]

			label = chainLabels.get(number, None)
			for edge in chainEdges[number]:
				routes[edge] = (
					points, chainReversed[number], sourceSide, destinationSide, sourceName, destinationName, dots, label
				)

		self._RouteSelfLoops(loops, along, middles, sizes, depths, edgeLabels, namedPositions, routes)

		return alongMin + shift, alongMax + shift, bandStart[-1] + thickness[-1] + trailing

	@staticmethod
	def _BreakCycles(count: int, pairs: list[tuple[int, int]], weights: list[int]) -> list[int]:
		"""
		Order the nodes, so that few edges point backwards in the order (greedy heuristic of Eades, Lin and Smyth).

		Sinks go to the end of the order, sources to its front; if neither is left, the node with the largest surplus of
		outbound over inbound edge weight goes to the front, so heavy edges point forwards rather than light ones. A
		directed acyclic graph gets a topological order.

		:param count:   Number of nodes.
		:param pairs:   Edges as pairs of source and destination; no self-loops.
		:param weights: Weight of each edge, how much pointing backwards costs.
		:returns:       The nodes in order.
		"""
		successors:   list[list[tuple[int, int]]] = [[] for _ in range(count)]
		predecessors: list[list[tuple[int, int]]] = [[] for _ in range(count)]
		outWeight = [0] * count
		inWeight =  [0] * count
		for (source, destination), weight in zip(pairs, weights):
			successors[source].append((destination, weight))
			predecessors[destination].append((source, weight))
			outWeight[source] +=     weight
			inWeight[destination] += weight

		outDegree = [len(nodes) for nodes in successors]
		inDegree =  [len(nodes) for nodes in predecessors]
		removed =   [False] * count
		front: list[int] = []
		back:  list[int] = []
		sinks =   deque(node for node in range(count) if outDegree[node] == 0)
		sources = deque(node for node in range(count) if inDegree[node] == 0 and outDegree[node] > 0)

		def remove(node: int) -> None:
			"""
			Nested function removing a node, and queuing its neighbours, which become sinks or sources.

			:param node: The removed node.
			"""
			removed[node] = True
			for successor, weight in successors[node]:
				if not removed[successor]:
					inDegree[successor] -= 1
					inWeight[successor] -= weight
					if inDegree[successor] == 0:
						sources.append(successor)

			for predecessor, weight in predecessors[node]:
				if not removed[predecessor]:
					outDegree[predecessor] -= 1
					outWeight[predecessor] -= weight
					if outDegree[predecessor] == 0:
						sinks.append(predecessor)

		remaining = count
		while remaining > 0:
			if len(sinks) > 0:
				node = sinks.popleft()
				if not removed[node]:
					back.append(node)
					remove(node)
					remaining -= 1
			elif len(sources) > 0:
				node = sources.popleft()
				if not removed[node]:
					front.append(node)
					remove(node)
					remaining -= 1
			else:
				node = max(
					(node for node in range(count) if not removed[node]),
					key=lambda node: (outWeight[node] - inWeight[node], -node)
				)
				front.append(node)
				remove(node)
				remaining -= 1

		back.reverse()
		return front + back

	@classmethod
	def _BreakCyclesDepthFirst(cls, count: int, pairs: list[tuple[int, int]], entryPoints: list[int]) -> list[int]:
		"""
		Order the nodes, so that the edges back to a node on the path of a depth-first search point backwards.

		The search starts at the entry points, then at the nodes without inbound edges, then at the first node not reached
		yet, and follows the edges in their order. An edge back to a node on the search's path is turned around; the order
		is the one :meth:`_BreakCycles` gives the turned edges. A directed acyclic graph gets the same order as from
		:meth:`_BreakCycles`.

		:param count:       Number of nodes.
		:param pairs:       Edges as pairs of source and destination; no self-loops.
		:param entryPoints: Nodes, where the search starts first, in order.
		:returns:           The nodes in order.
		"""
		successors: list[list[int]] = [[] for _ in range(count)]
		inDegree:   list[int]       = [0] * count
		for source, destination in pairs:
			successors[source].append(destination)
			inDegree[destination] += 1

		starts = list(entryPoints)
		starts.extend(node for node in range(count) if inDegree[node] == 0)
		starts.extend(range(count))

		visited:   list[bool] = [False] * count
		postorder: list[int]  = []
		for start in starts:
			if visited[start]:
				continue

			visited[start] = True
			stack =          [(start, iter(successors[start]))]
			while len(stack) > 0:
				node, nodeSuccessors = stack[-1]
				for successor in nodeSuccessors:
					if not visited[successor]:
						visited[successor] = True
						stack.append((successor, iter(successors[successor])))
						break
				else:
					postorder.append(node)
					stack.pop()

		position = [0] * count
		for number, node in enumerate(reversed(postorder)):
			position[node] = number

		oriented = []
		for source, destination in pairs:
			if position[source] < position[destination]:
				oriented.append((source, destination))
			else:
				oriented.append((destination, source))

		return cls._BreakCycles(count, oriented, [1] * len(oriented))

	@staticmethod
	def _FindFeedbackEdges(count: int, pairs: list[tuple[int, int]], reversedPairs: list[bool]) -> set[int]:
		"""
		Return the reversed edges, which close a cycle: the edges not reversed lead from their destination to their source.

		The greedy heuristic can reverse an edge outside of a cycle, which closes none.

		:param count:         Number of nodes.
		:param pairs:         Edges as pairs of source and destination; no self-loops.
		:param reversedPairs: For each edge, if it is reversed.
		:returns:             The numbers of the feedback edges.
		"""
		successors: list[list[int]] = [[] for _ in range(count)]
		for (source, destination), isReversed in zip(pairs, reversedPairs):
			if not isReversed:
				successors[source].append(destination)

		reachable: dict[int, set[int]] = {}
		feedback:  set[int]            = set()
		for number, (source, destination) in enumerate(pairs):
			if not reversedPairs[number]:
				continue

			if destination not in reachable:
				reached =                {destination}
				stack =                  [destination]
				reachable[destination] = reached
				while len(stack) > 0:
					for successor in successors[stack.pop()]:
						if successor not in reached:
							reached.add(successor)
							stack.append(successor)

			if source in reachable[destination]:
				feedback.add(number)

		return feedback

	@staticmethod
	def _StraightEnds(
		chains:     list[list[int]],
		columns:    list[int],
		columnEnds: list[int],
		endKey:     list[Hashable],
		slots:      dict[Hashable, list[int]],
		labelNodes: dict[int, int],
		innerRanks: list[list[int]],
		rank:       list[int]
	) -> set[int]:
		"""
		Return the ends of the feedback edges, from which a straight line leads along the rank to the edge's column.

		The box is the last one of its rank, no label of a column nearer to the ranks is in this rank, and no other edge
		shares the port. A feedback edge between neighbouring ranks has no other point in its column than its ends, so both
		or none of them are straight.

		:param chains:     The nodes of each chain, from its first to its last rank.
		:param columns:    The chains of the feedback edges, the innermost column first.
		:param columnEnds: The ends, whose port is on the side of the columns.
		:param endKey:     For each end, the key of its line leaving the box.
		:param slots:      The ends of each line.
		:param labelNodes: The node carrying the label of each chain with a label.
		:param innerRanks: The nodes of each rank, in order, without the points of the columns.
		:param rank:       The rank of each node.
		:returns:          The straight ends.
		"""
		candidates = set(columnEnds)
		labelRanks: set[int] = set()
		straight:   set[int] = set()
		for number in columns:
			chain = chains[number]
			ends =  [
				end for end, node in ((2 * number, chain[0]), (2 * number + 1, chain[-1]))
				if end in candidates and len(slots[endKey[end]]) == 1 and innerRanks[rank[node]][-1] == node and
				rank[node] not in labelRanks
			]
			if len(chain) > 2 or len(ends) == 2:
				straight.update(ends)

			if number in labelNodes:
				labelRanks.add(rank[labelNodes[number]])

		return straight

	def _PlaceColumns(
		self,
		chains:       list[list[int]],
		columns:      list[int],
		straightEnds: set[int],
		rank:         list[int],
		borders:      list[float],
		along:        list[float],
		rightExtent:  list[float],
		endEntry:     list[float]
	) -> None:
		"""
		Place the columns of the feedback edges side by side beside the ranks they pass, the innermost first.

		A column is a vertical line beside the ranks between its edge's ends, and beside the rank of a straight end. It is
		as near to these ranks as the boxes, the labels and the columns placed before allow.

		:param chains:       The nodes of each chain, from its first to its last rank.
		:param columns:      The chains of the feedback edges, the innermost column first.
		:param straightEnds: The ends, from which a straight line leads along the rank to the column.
		:param rank:         The rank of each node.
		:param borders:      The largest coordinate of each rank's boxes, labels and columns; changed in place.
		:param along:        The coordinate of each node's center along its rank; receives those of the columns' points.
		:param rightExtent:  Size of each node from its center to its right.
		:param endEntry:     For each end, the offset along the rank, at which its route meets the channel; receives those
		                     of the straight ends.
		"""
		innermost = max(self._edgeSpacing, self._arrowLength)
		for number in columns:
			chain =  chains[number]
			points = [(rank[node], self._edgeSpacing, rightExtent[node]) for node in chain[1:-1]]
			ends =   [
				(end, node) for end, node in ((2 * number, chain[0]), (2 * number + 1, chain[-1])) if end in straightEnds
			]
			points.extend((rank[node], innermost, 0.0) for _, node in ends)
			if len(points) == 0:
				continue

			column = max(borders[nodeRank] + spacing for nodeRank, spacing, _ in points)
			for nodeRank, _, extent in points:
				borders[nodeRank] = column + extent

			for node in chain[1:-1]:
				along[node] = column

			for end, node in ends:
				endEntry[end] = column - along[node]

	@classmethod
	def _OrderRanks(
		cls,
		ranks:       list[list[int]],
		upperEnds:   list[list[int]],
		lowerEnds:   list[list[int]],
		portRanks:   list[float],
		around:      list[tuple[int, int, int, float, float]],
		sweeps:      int,
		nodePaths:   Nullable[list[tuple[int, ...]]],
		vertexCount: int,
		innerCount:  int
	) -> list[list[int]]:
		"""
		Order the nodes of each rank, so that few edges cross.

		Each sweep sorts the ranks by the mean position of the ports, at which the nodes' edges end in the previous rank -
		downwards in even sweeps, upwards in odd sweeps - and then swaps neighbours in a rank, while that reduces
		crossings. A port's position is its node's position plus the port's rank among the node's ends (Schulze,
		Spoenemann and von Hanxleden). The order with the fewest crossings, as :meth:`_CountCrossings` counts them, is
		returned; edges at different ports of a node can cross.

		The edges between neighbouring ranks are numbered: edge ``n`` has the ends ``2 * n`` (upper) and ``2 * n + 1``
		(lower). A line leading around a box takes the lane on the side of the edge's other end, so the rank of its end
		follows the positions of both nodes.

		With groups laid out integrated, the nodes of a group stay together in each rank, a subgroup as a block in its
		group, and sibling groups keep one order in every rank, so their frames don't overlap (Sander, 1996). A
		group's block takes the mean of its nodes' positions; the order of sibling groups follows the mean of their
		blocks' positions in the previous sweep. Only neighbours of the same group are swapped.

		With the graph's order as a tie-breaker (Domroes and von Hanxleden, 2022), as many sweeps again start from the best
		order: vertices at the same mean position are sorted in the graph's order, neighbours are swapped, too, if that adds
		no crossing and more vertices and edges are in the graph's order, and of the orders with the fewest crossings, the
		one with the fewest inversions, as :meth:`_CountInversions` counts them, is returned. The points of long edges have
		no place in the graph's order.

		The points of the feedback edges' columns stay behind the other nodes of their rank, in their initial order.

		:param ranks:       The nodes of each rank, in their initial order.
		:param upperEnds:   For each node, the number of each edge's end at its neighbour in the rank above.
		:param lowerEnds:   For each node, the number of each edge's end at its neighbour in the rank below.
		:param portRanks:   The rank of each end among the ends of its node, between ``-0.5`` and ``0.5``; changed in place
		                    for the ends of lines leading around a box.
		:param around:      Per end of a line leading around a box: its number, its node, the node at the edge's other end,
		                    and its rank, if the line leads around the box on the west, and on the east.
		:param sweeps:      Number of sweeps.
		:param nodePaths:   The numbers of each node's groups, enclosing groups first, for groups laid out integrated; else
		                    ``None``.
		:param vertexCount: Number of vertices, the first nodes, whose order breaks ties; ``0``, if the graph's order is no
		                    tie-breaker.
		:param innerCount:  Number of nodes, the first nodes, which are no points of the feedback edges' columns.
		:returns:           The nodes of each rank, in the best order found.
		"""
		position = [0] * len(upperEnds)
		size =     [0] * len(upperEnds)
		endAt =    list(portRanks)
		for rank in ranks:
			for node in rank:
				size[node] = len(rank)

		def number(rank: list[int]) -> None:
			"""
			Nested function storing the position of each node of a rank, and of its edges' ends.

			:param rank: The nodes of the rank, in order.
			"""
			for order, node in enumerate(rank):
				position[node] = order
				for end in upperEnds[node]:
					endAt[end + 1] = order + portRanks[end + 1]

				for end in lowerEnds[node]:
					endAt[end - 1] = order + portRanks[end - 1]

		def follow() -> None:
			"""
			Nested function choosing the lane of each line leading around a box, as the ports do, and so its end's rank.
			"""
			for end, node, otherNode, westRank, eastRank in around:
				otherAt =        position[otherNode] / (size[otherNode] - 1) if size[otherNode] > 1 else 0.5
				nodeAt =         position[node] / (size[node] - 1) if size[node] > 1 else 0.5
				portRanks[end] = westRank if otherAt < nodeAt else eastRank
				endAt[end] =     position[node] + portRanks[end]

		groupOrder: dict[int, int]         = {}
		groupKeys:  dict[int, list[float]] = {}
		if nodePaths is not None:
			for path in nodePaths:
				for group in path:
					groupOrder[group] = group

		def arrange(nodes: list[int], depth: int, keys: dict[int, float], record: bool) -> list[int]:
			"""
			Nested function for recursion: order the nodes of a group in a rank by their keys, each subgroup as a block at
			the mean key of its nodes, the subgroups in their order.

			:param nodes:  The group's nodes of the rank.
			:param depth:  The group's depth; ``0`` for the rank's nodes outside of groups.
			:param keys:   The key of each node.
			:param record: If ``True``, the subgroups' keys are recorded for their next order.
			:returns:      The nodes in order.
			"""
			items:   list[tuple[float, int]] = []
			members: dict[int, list[int]]    = {}
			for node in nodes:
				path = nodePaths[node]
				if len(path) == depth:
					items.append((keys[node], node))
				else:
					members.setdefault(path[depth], []).append(node)

			for group, groupNodes in members.items():
				key = sum(keys[node] for node in groupNodes) / len(groupNodes)
				items.append((key, -1 - group))
				if record:
					groupKeys.setdefault(group, []).append(key)

			items.sort(key=lambda item: item[0])
			subgroups = iter(sorted(members, key=groupOrder.__getitem__))
			result =    []
			for _, item in items:
				if item >= 0:
					result.append(item)
				else:
					result.extend(arrange(members[next(subgroups)], depth + 1, keys, record))

			return result

		def settle(rank: list[int], keys: dict[int, float]) -> None:
			"""
			Nested function putting the vertices of a sorted rank, which have the same key and the same group, into the
			graph's order, each run on the places its vertices occupy.

			:param rank: The nodes of the rank, sorted by their keys; changed in place.
			:param keys: The key of each node.
			"""
			start = 0
			while start < len(rank):
				first = rank[start]
				end =   start + 1
				while end < len(rank) and keys[rank[end]] == keys[first]:
					if nodePaths is not None and nodePaths[rank[end]] != nodePaths[first]:
						break

					end += 1

				if end - start > 1:
					places = [place for place in range(start, end) if rank[place] < vertexCount]
					for place, node in zip(places, sorted(rank[place] for place in places)):
						rank[place] = node

				start = end

		def sort(rank: list[int], ends: list[list[int]], breakTies: bool) -> None:
			"""
			Nested function sorting a rank by the mean position of the ends of its nodes' edges in the reference rank; a
			node without edges to it keeps its position.

			:param rank:      The nodes of the rank, sorted in place.
			:param ends:      For each node, the number of each edge's end in the reference rank.
			:param breakTies: If ``True``, vertices at the same mean position are sorted in the graph's order.
			"""
			keys = {}
			for node in rank:
				nodeEnds = ends[node]
				if len(nodeEnds) > 0:
					keys[node] = sum(endAt[end] for end in nodeEnds) / len(nodeEnds)
				else:
					keys[node] = position[node]

			if innerCount < len(position):
				for node in rank:
					if node >= innerCount:
						keys[node] = float("inf")

			if nodePaths is None:
				rank.sort(key=keys.__getitem__)
			else:
				rank[:] = arrange(rank, 0, keys, True)

			if breakTies:
				settle(rank, keys)

			number(rank)

		def regroup() -> None:
			"""
			Nested function ordering the groups by their recorded keys, and each rank's groups in this order.
			"""
			if len(groupKeys) > 0:
				ordered = sorted(groupOrder, key=groupOrder.__getitem__)
				slots =   [slot for slot, group in enumerate(ordered) if group in groupKeys]
				moved =   sorted(
					(ordered[slot] for slot in slots), key=lambda group: sum(groupKeys[group]) / len(groupKeys[group])
				)
				for slot, group in zip(slots, moved):
					ordered[slot] = group

				for slot, group in enumerate(ordered):
					groupOrder[group] = slot

				groupKeys.clear()

			for rank in ranks:
				rank[:] = arrange(rank, 0, {node: order for order, node in enumerate(rank)}, False)
				number(rank)

		def sweepRanks(sweep: int, breakTies: bool) -> None:
			"""
			Nested function sorting the ranks one after another, downwards in an even sweep, upwards in an odd one.

			:param sweep:     The sweep's number.
			:param breakTies: If ``True``, vertices at the same mean position are sorted in the graph's order.
			"""
			if nodePaths is not None:
				regroup()

			if sweep % 2 == 0:
				for rank in ranks[1:]:
					sort(rank, upperEnds, breakTies)
			else:
				for rank in reversed(ranks[:-1]):
					sort(rank, lowerEnds, breakTies)

		for rank in ranks:
			number(rank)

		if nodePaths is not None:
			regroup()

		# Initial order: one downward sweep from the graph's order.
		follow()
		for rank in ranks[1:]:
			sort(rank, upperEnds, False)

		follow()
		best =          [list(rank) for rank in ranks]
		bestCrossings = cls._CountCrossings(ranks, lowerEnds, endAt)
		for sweep in range(sweeps):
			if bestCrossings == 0:
				break

			sweepRanks(sweep, False)
			cls._Transpose(ranks, upperEnds, lowerEnds, position, endAt, portRanks, nodePaths, 0, [], innerCount)
			follow()
			crossings = cls._CountCrossings(ranks, lowerEnds, endAt)
			if crossings < bestCrossings:
				best =          [list(rank) for rank in ranks]
				bestCrossings = crossings

		if vertexCount == 0 or sweeps == 0:
			return best

		# The graph's order as a tie-breaker: from the best order, first only swaps, then further sweeps.
		upperNodes = [0] * (len(portRanks) // 2)
		for node, ends in enumerate(lowerEnds):
			for end in ends:
				upperNodes[end // 2] = node

		for rank, nodes in zip(ranks, best):
			rank[:] = nodes
			number(rank)

		follow()
		bestRating = (bestCrossings, cls._CountInversions(ranks, lowerEnds, endAt, vertexCount))
		for sweep in range(sweeps + 1):
			if bestRating == (0, 0):
				break

			if sweep > 0:
				sweepRanks(sweep, True)

			cls._Transpose(
				ranks, upperEnds, lowerEnds, position, endAt, portRanks, nodePaths, vertexCount, upperNodes, innerCount
			)
			follow()
			rating = (
				cls._CountCrossings(ranks, lowerEnds, endAt), cls._CountInversions(ranks, lowerEnds, endAt, vertexCount)
			)
			if rating < bestRating:
				best =       [list(rank) for rank in ranks]
				bestRating = rating

		return best

	def _PlaceSelfLoops(
		self,
		selfLoops:  list[list[Edge]],
		index:      dict[Vertex, int],
		namedPorts: list[Nullable[dict[Hashable, Port]]],
		edgeLabels: dict[Edge, tuple[str, float, float]],
		depths:     list[float],
		reserves:   list[float],
		request:    _PortRequest
	) -> tuple[list[list[_LoopGroup]], list[float], list[float]]:
		"""
		Place the self-loops of each vertex on the west and east side of its box.

		The self-loops without a requested port, or with a requested port on another side, are nested around the middle of
		the east side. The self-loops at the same requested port are nested around it: the ends of the innermost one are
		:attr:`PortSpacing` apart, and each further one is larger by it.

		The innermost self-loop is ``portMarkerLength + max(edgeSpacing, arrowLength)`` from the box, the others are
		``edgeSpacing`` apart, with the labels between them. Self-loops at different heights are side by side, if they
		overlap. A box grows, so all ends are on its side, and each label fits into the loops around it.

		:param selfLoops:  The self-loops of each vertex, in the graph's order.
		:param index:      Index of every laid out vertex.
		:param namedPorts: Named ports of each vertex by name, or ``None``.
		:param edgeLabels: Text, size along a rank and size across the ranks of each edge's label, by edge.
		:param depths:     The size of each vertex' box across the ranks, grown in place.
		:param reserves:   The height of each vertex' header row, above the ports of its west and east side on the screen,
		                   or ``0.0``.
		:param request:    Function returning the port requested for an edge's end at a vertex, and its name.
		:returns:          A 3-tuple consisting of:

		                   * The self-loops of each vertex, grouped by their port.
		                   * For each vertex, the room of its self-loops and their labels on the west side.
		                   * For each vertex, the room of its self-loops and their labels on the east side.
		"""
		toAbstract = self._ABSTRACT_SIDES[self._direction]
		innermost =  self._portMarkerLength + max(self._edgeSpacing, self._arrowLength)
		growth =     (self._portSpacing if self._portSpacing > 0 else self._edgeSpacing) / 2

		loops:        list[list[_LoopGroup]] = []
		westLoopRoom: list[float]            = []
		eastLoopRoom: list[float]            = []
		for number, edgeLoops in enumerate(selfLoops):
			groups: dict[tuple[PortSide, Nullable[float], Hashable], list[Edge]] = {}
			for edge in edgeLoops:
				vertex =     edge._source
				port, name = request(vertex, edge, namedPorts[index[vertex]])
				if port is None or (side := toAbstract[port._side]) not in (PortSide.West, PortSide.East):
					key = (PortSide.East, None, None)
				elif port._offset is not None:
					key = (side, max(port._offset, growth), None)
				else:
					key = (side, None, name)

				groups.setdefault(key, []).append(edge)

			reserve = 0.0 if self._direction.IsHorizontal else reserves[number]
			rooms =   {PortSide.West: 0.0, PortSide.East: 0.0}
			spans:      list[tuple[PortSide, float, float, float]] = []
			loopGroups: list[_LoopGroup]                           = []
			for (side, offset, name), groupEdges in sorted(
				groups.items(), key=lambda item: (item[0][1] is None, item[0][2] is None, item[0][1] or 0.0)
			):
				heights: list[float] = []
				height =      0.0
				labelHeight = 0.0
				for loop, edge in enumerate(groupEdges, start=1):
					height += growth
					if labelHeight > 0:
						height = max(height, labelHeight / 2 + self._edgeLabelSpacing)

					heights.append(height)
					if edge in edgeLabels:
						labelAcross = edgeLabels[edge][2]
						labelHeight = max(labelHeight, labelAcross)
						if offset is None and name is None:
							depths[number] = max(depths[number], labelAcross)
							if loop < len(groupEdges):
								depths[number] = max(
									depths[number], (labelAcross + 2 * self._edgeLabelSpacing) * (len(groupEdges) + 1) / (loop + 1)
								)

				# The part of the side the loops and labels cover; unknown, if the layout chooses their position.
				extent = max(height, labelHeight / 2)
				center = None
				low =    float("-inf")
				high =   float("inf")
				if offset is not None:
					center =         reserve + max(offset, extent)
					low =            center - extent
					high =           center + extent
					depths[number] = max(depths[number], high)
				elif name is not None:
					depths[number] = max(depths[number], reserve + 2 * extent)

				room = max(
					(room for other, start, stop, room in spans if other is side and start <= high and stop >= low), default=0.0
				)
				distance =  innermost if room == 0 else room + self._edgeSpacing
				distances = []
				for edge in groupEdges:
					distances.append(distance)
					room = distance
					if edge in edgeLabels:
						room += self._edgeLabelSpacing + edgeLabels[edge][1]

					distance = room + self._edgeSpacing

				spans.append((side, low, high, room))
				rooms[side] = max(rooms[side], room)
				loopGroups.append((
					side, center, name, extent, None if offset is None and name is None else heights, distances, groupEdges
				))

			loops.append(loopGroups)
			westLoopRoom.append(rooms[PortSide.West])
			eastLoopRoom.append(rooms[PortSide.East])

		return loops, westLoopRoom, eastLoopRoom

	def _RouteSelfLoops(
		self,
		loops:          list[list[_LoopGroup]],
		along:          list[float],
		middles:        list[float],
		sizes:          list[float],
		depths:         list[float],
		edgeLabels:     dict[Edge, tuple[str, float, float]],
		namedPositions: list[dict[Hashable, tuple[PortSide, float]]],
		routes:         dict[Edge, _AbstractRoute]
	) -> None:
		"""
		Route the self-loops beside the boxes, and place their labels beside them.

		:param loops:          The self-loops of each vertex, grouped by their port.
		:param along:          The coordinate of each box' center along its rank.
		:param middles:        The coordinate of each box' center across the ranks.
		:param sizes:          The size of each vertex' box along its rank.
		:param depths:         The size of each vertex' box across the ranks.
		:param edgeLabels:     Text, size along a rank and size across the ranks of each edge's label, by edge.
		:param namedPositions: For each vertex, the abstract side and position of each named port by name.
		:param routes:         Receives the route of each self-loop.
		"""
		flipped = self._direction is LayoutDirection.BottomToTop or self._direction is LayoutDirection.RightToLeft
		for number, loopGroups in enumerate(loops):
			for side, center, name, extent, heights, distances, groupEdges in loopGroups:
				depth =  depths[number]
				middle = middles[number]
				if name is not None:
					limit =   depth / 2 - extent
					middle += max(-limit, min(limit, namedPositions[number][name][1]))
				elif center is not None:
					middle += depth / 2 - center if flipped else center - depth / 2

				if heights is None:
					heights = [depth / 2 * loop / (len(groupEdges) + 1) for loop in range(1, len(groupEdges) + 1)]

				direction = 1 if side is PortSide.East else -1
				border =    along[number] + direction * sizes[number] / 2
				for edge, height, distance in zip(groupEdges, heights, distances):
					reach = border + direction * distance
					if edge in edgeLabels:
						text, labelAlong, labelAcross = edgeLabels[edge]
						start = reach + direction * self._edgeLabelSpacing
						if side is PortSide.West:
							start -= labelAlong

						label = (text, start, middle - labelAcross / 2, start + labelAlong, middle + labelAcross / 2)
					else:
						label = None

					routes[edge] = ([
						(border, middle - height),
						(reach,  middle - height),
						(reach,  middle + height),
						(border, middle + height)
					], False, side, side, None, None, [], label)

	def _PlaceStartLabels(
		self,
		chains:        list[list[int]],
		chainEdges:    list[list[Edge]],
		sources:       list[bool],
		edgeLabels:    dict[Edge, tuple[str, float, float]],
		endSide:       list[PortSide],
		endPosition:   list[float],
		sizes:         list[float],
		westLoopRoom:  list[float],
		eastLoopRoom:  list[float],
		lowRoom:       list[float],
		highRoom:      list[float]
	) -> tuple[dict[int, tuple[int, int, float]], set[Edge]]:
		"""
		Select the edges, whose label is placed at the start of their line, and the place of the label.

		The label is beside the line's first piece. The first and the last line of a box' side have their label outside, on
		the side facing away from the other lines. A line between two others has its label between it and one of them, if
		their distance has room for the label and :attr:`EdgeLabelSpacing`, plus half an arrow's length, if the other line
		enters the box. The label of an inner or a single line goes before the line, if the ranks follow each other
		horizontally (above the line), otherwise after it (right of the line), or to the other side, if there is no room.

		There is no place for a label:

		* at a line between two others, which are too near,
		* at a connection point shared by several lines,
		* on a side of the box, from which a line leads around the box, or
		* outside of the lines, if the label is wider than the box and would cover a line leading beside the box.

		:param chains:       The nodes of each chain, from its first to its last rank.
		:param chainEdges:   The edges of each chain.
		:param sources:      For each end, if it is at the source of its edge (else at its destination).
		:param edgeLabels:   Text, size along a rank and size across the ranks of each edge's label, by edge.
		:param endSide:      For each end, its abstract side.
		:param endPosition:  For each end, its position relative to the box' center.
		:param sizes:        The size of each vertex' box along its rank.
		:param westLoopRoom: For each vertex, the room of its self-loops and their labels on its west side.
		:param eastLoopRoom: For each vertex, the room of its self-loops and their labels on its east side.
		:param lowRoom:      For each vertex, the room its lanes need on its west side.
		:param highRoom:     For each vertex, the room its lanes need on its east side.
		:returns:            A 2-tuple consisting of:

		                     * A dictionary of the labels at the start of their line:

		                       * Key: the number of the chain.
		                       * Value: a 3-tuple consisting of:

		                         * The number of the end at the source of the edge.
		                         * The number of the source's node.
		                         * The smallest coordinate of the label along the rank, relative to the box' center.

		                     * The edges, whose labels need a rank: all labelled edges leaving a side, on which a label has
		                       no place.
		"""
		sides: dict[tuple[int, PortSide], list[int]] = {}
		for end, side in enumerate(endSide):
			sides.setdefault((chains[end // 2][-(end % 2)], side), []).append(end)

		horizontal = self._direction.IsHorizontal
		spacing =    self._edgeLabelSpacing
		startLabels: dict[int, tuple[int, int, float]] = {}
		rankLabels:  set[Edge]                         = set()
		for (node, side), ends in sides.items():
			labelled = {end for end in ends if sources[end] and chainEdges[end // 2][0] in edgeLabels}
			if len(labelled) == 0:
				continue

			if any(side is not (PortSide.South if end % 2 == 0 else PortSide.North) for end in ends):
				rankLabels.update(chainEdges[end // 2][0] for end in labelled)
				continue

			# The lines of the side in their order; ends sharing a connection point are one line.
			ends.sort(key=lambda end: endPosition[end])
			lines: list[list[int]] = []
			for end in ends:
				if len(lines) > 0 and endPosition[end] - endPosition[lines[-1][0]] < 1e-6:
					lines[-1].append(end)
				else:
					lines.append([end])

			# Gap n is before line n. The labels are placed in the order, in which an inner label's preferred gap isn't the
			# last possible one of the next label.
			last =  len(lines) - 1
			taken = set()
			for number in range(last + 1) if horizontal else range(last, -1, -1):
				if labelled.isdisjoint(lines[number]):
					continue
				elif len(lines[number]) > 1:
					rankLabels.update(chainEdges[end // 2][0] for end in labelled)
					continue

				end =      lines[number][0]
				edge =     chainEdges[end // 2][0]
				position = endPosition[end]
				size =     edgeLabels[edge][1]
				isBefore = number == 0 if last > 0 and number in (0, last) else horizontal
				for gap in (number, number + 1) if isBefore else (number + 1, number):
					if gap in taken:
						continue
					elif gap == 0:
						hasRoom =  lowRoom[node] == 0 or spacing + size - position <= sizes[node] / 2 + westLoopRoom[node]
						distance = spacing
					elif gap > last:
						hasRoom =  highRoom[node] == 0 or spacing + size + position <= sizes[node] / 2 + eastLoopRoom[node]
						distance = spacing
					else:
						other = lines[gap - 1 if gap == number else gap]
						room =  abs(position - endPosition[other[0]]) - size
						if not all(sources[otherEnd] for otherEnd in other):
							room -= self._arrowLength / 2

						hasRoom =  room >= spacing - 1e-6
						distance = min(spacing, room / 2)

					if hasRoom:
						taken.add(gap)
						startLabels[end // 2] = (end, node, position - distance - size if gap == number else position + distance)
						break
				else:
					rankLabels.update(chainEdges[other // 2][0] for other in labelled)

		return startLabels, rankLabels

	@staticmethod
	def _SelectLabelSides(ranks: list[list[int]], labelNodes: Iterable[int]) -> set[int]:
		"""
		Select the side of the line, on which each edge's label is placed, like the side selection ``SMART_DOWN`` of ELK.

		The label nodes next to each other in a rank form a run. The labels of a run's first half go before their lines
		(the smaller coordinate along the rank), those of its second half after them, so no label is between two lines of
		the run. The middle label of an odd run goes after its line, unless the run starts its rank and another node
		follows it; so a single label goes after its line, unless it is the first of several nodes in its rank.

		:param ranks:      The nodes of each rank, in their order along the rank.
		:param labelNodes: The nodes carrying a label.
		:returns:          The label nodes, whose labels go before their line.
		"""
		isLabel = set(labelNodes)
		before =  set()
		for nodeRank in ranks:
			count = len(nodeRank)
			start = 0
			while start < count:
				if nodeRank[start] not in isLabel:
					start += 1
					continue

				end = start + 1
				while end < count and nodeRank[end] in isLabel:
					end += 1

				half = (end - start) // 2
				if (end - start) % 2 == 1 and start == 0 and end < count:
					half += 1

				for node in nodeRank[start:start + half]:
					before.add(node)

				start = end

		return before

	@staticmethod
	def _CountCrossings(ranks: list[list[int]], lowerEnds: list[list[int]], endAt: list[float]) -> int:
		"""
		Count the crossings of the edges between all neighbouring ranks.

		The edges between two ranks, sorted by their upper and then by their lower end, cross as often as their lower ends
		are out of order (bilayer cross counting of Barth, Mutzel and Juenger [#Barth2004]_); these inversions are counted
		with a binary indexed tree (Fenwick [#Fenwick1994]_).

		Counted are the crossings of the edges between neighbouring ranks, each edge as a straight line between the
		positions of its ends. Edges ending at the same position don't cross: at the same port, or at ports, whose order
		the layout chooses, as these share a rank. Not counted are crossings within a rank (in-layer crossings of Schulze,
		Spoenemann and von Hanxleden): a line leading around a box crosses the lanes of the other direction on that side
		of the box.

		.. rubric:: References

		.. [#Barth2004] W. Barth, P. Mutzel, M. Juenger: *Simple and Efficient Bilayer Cross Counting*. Journal of Graph
		   Algorithms and Applications 8 (2), 2004, pp. 179-194, :doi:`10.7155/jgaa.00088`.
		.. [#Fenwick1994] P. M. Fenwick: *A new data structure for cumulative frequency tables*. Software: Practice and
		   Experience 24 (3), 1994, pp. 327-336, :doi:`10.1002/spe.4380240306`.

		:param ranks:     The nodes of each rank, in order.
		:param lowerEnds: For each node, the number of each edge's end at its neighbour in the rank below; the edge's end
		                  at the node has the number before.
		:param endAt:     The position of each end: its node's position in its rank, plus the end's rank among the node's
		                  ends.
		:returns:         The number of crossings.
		"""
		crossings = 0
		for upperRank in ranks[:-1]:
			ends =  sorted((endAt[end - 1], endAt[end]) for node in upperRank for end in lowerEnds[node])
			slots = {value: slot for slot, value in enumerate(sorted({end for _, end in ends}), start=1)}
			size =  len(slots)
			tree =  [0] * (size + 1)
			for seen, (_, end) in enumerate(ends):
				counted = 0
				slot =    slots[end]
				while slot > 0:
					counted += tree[slot]
					slot -= slot & -slot

				crossings += seen - counted
				slot = slots[end]
				while slot <= size:
					tree[slot] += 1
					slot += slot & -slot

		return crossings

	@staticmethod
	def _CountInversions(
		ranks:       list[list[int]],
		lowerEnds:   list[list[int]],
		endAt:       list[float],
		vertexCount: int
	) -> int:
		"""
		Count the pairs, which aren't in the graph's order: the vertices of a rank, and the edges, which leave a vertex
		towards the next rank.

		:param ranks:       The nodes of each rank, in order.
		:param lowerEnds:   For each node, the number of each edge's end at its neighbour in the rank below, in the graph's
		                    order.
		:param endAt:       The position of each end: its node's position in its rank, plus the end's rank among the node's
		                    ends.
		:param vertexCount: Number of vertices, the first nodes; the other nodes are points of long edges.
		:returns:           The number of inversions.
		"""
		sequences: list[list[float]] = [[node for node in rank if node < vertexCount] for rank in ranks]
		sequences.extend([endAt[end] for end in lowerEnds[node]] for node in range(vertexCount))
		inversions = 0
		for sequence in sequences:
			seen: list[float] = []
			for value in sequence:
				place = bisect_right(seen, value)
				inversions += len(seen) - place
				seen.insert(place, value)

		return inversions

	@classmethod
	def _Transpose(
		cls,
		ranks:       list[list[int]],
		upperEnds:   list[list[int]],
		lowerEnds:   list[list[int]],
		position:    list[int],
		endAt:       list[float],
		portRanks:   list[float],
		nodePaths:   Nullable[list[tuple[int, ...]]],
		vertexCount: int,
		upperNodes:  list[int],
		innerCount:  int
	) -> None:
		"""
		Swap neighbouring nodes of a rank, while that reduces the crossings of their edges; with groups laid out
		integrated, only neighbours of the same group.

		With the graph's order as a tie-breaker, neighbours are swapped, too, if that adds no crossing and removes more
		inversions, as :meth:`_CountInversions` counts them, than it adds.

		:param ranks:       The nodes of each rank, changed in place.
		:param upperEnds:   For each node, the number of each edge's end at its neighbour in the rank above.
		:param lowerEnds:   For each node, the number of each edge's end at its neighbour in the rank below.
		:param position:    Position of each node in its rank, changed in place.
		:param endAt:       The position of each end: its node's position in its rank, plus the end's rank among the node's
		                    ends; changed in place.
		:param portRanks:   The rank of each end among the ends of its node, between ``-0.5`` and ``0.5``.
		:param nodePaths:   The numbers of each node's groups, enclosing groups first, for groups laid out integrated; else
		                    ``None``.
		:param vertexCount: Number of vertices, the first nodes, whose order breaks ties; ``0``, if the graph's order is no
		                    tie-breaker.
		:param upperNodes:  For each edge, its node in the rank above; empty, if the graph's order is no tie-breaker.
		:param innerCount:  Number of nodes, the first nodes, which are swapped; the other nodes stay behind them.
		"""
		def crossings(left: int, right: int) -> tuple[int, int]:
			"""
			Nested function counting the crossings of the edges of two neighbouring nodes, in their order and swapped.

			:param left:  The left node.
			:param right: The right node.
			:returns:     A 2-tuple consisting of:

			              * The number of crossings in the current order.
			              * The number of crossings after a swap.
			"""
			current = 0
			swapped = 0
			for ends in (upperEnds, lowerEnds):
				rightEnds = [endAt[end] for end in ends[right]]
				for end in ends[left]:
					leftEnd = endAt[end]
					for rightEnd in rightEnds:
						if leftEnd > rightEnd:
							current += 1
						elif leftEnd < rightEnd:
							swapped += 1

			return current, swapped

		def isInverted(left: int, right: int) -> bool:
			"""
			Nested function checking, if a swap of two neighbouring nodes removes more inversions than it adds: of the two
			vertices, and of the edges entering both nodes from the same vertex.

			:param left:  The left node.
			:param right: The right node.
			:returns:     ``True``, if fewer inversions are left after a swap.
			"""
			surplus = 0
			if left < vertexCount and right < vertexCount:
				surplus += 1 if left > right else -1

			for leftEnd in upperEnds[left]:
				upperNode = upperNodes[leftEnd // 2]
				if upperNode < vertexCount:
					for rightEnd in upperEnds[right]:
						if upperNodes[rightEnd // 2] == upperNode:
							surplus += 1 if leftEnd > rightEnd else -1

			return surplus > 0

		for _ in range(cls._TRANSPOSE_PASSES):
			improved = False
			for rank in ranks:
				for order in range(len(rank) - 1):
					left =  rank[order]
					right = rank[order + 1]
					if right >= innerCount:
						break
					elif nodePaths is not None and nodePaths[left] != nodePaths[right]:
						continue

					current, swapped = crossings(left, right)
					if swapped < current or (vertexCount > 0 and swapped == current and isInverted(left, right)):
						rank[order] =     right
						rank[order + 1] = left
						improved =        True
						for node, nodeOrder in ((right, order), (left, order + 1)):
							position[node] = nodeOrder
							for end in upperEnds[node]:
								endAt[end + 1] = nodeOrder + portRanks[end + 1]

							for end in lowerEnds[node]:
								endAt[end - 1] = nodeOrder + portRanks[end - 1]

			if not improved:
				break
