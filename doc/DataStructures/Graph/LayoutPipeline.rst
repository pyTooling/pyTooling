.. _STRUCT/Graph/Layout/Pipeline:

From Graph to Canvas
####################

A :class:`~pyTooling.Graph.Graph` knows its vertices and edges, but not where they go on a page. Three data models lead
from it to a picture, each computed from the one before and each readable on its own:

.. list-table::
   :header-rows: 1
   :widths: 22 30 48

   * - Data model
     - Computed by
     - Holds
   * - :class:`~pyTooling.Graph.Graph`
     - the caller
     - vertices, edges, values and key-value-pairs; no geometry.
   * - :class:`~pyTooling.Graph.Layout.GraphLayout`
     - :meth:`LayeredLayout.Compute() <pyTooling.Graph.Layout.Layered.LayeredLayout.Compute>`
     - a :class:`~pyTooling.Graph.Layout.VertexPlacement` per vertex (label, box, rank, order, named ports as
       :class:`~pyTooling.Graph.Layout.PortPlacement`) and an :class:`~pyTooling.Graph.Layout.EdgeRoute` per edge
       (points, port sides, junctions, labels as :class:`~pyTooling.Graph.Layout.EdgeLabelPlacement`); geometry without
       colors or line widths.
   * - :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`
     - :meth:`CanvasBuilder.Build() <pyTooling.Graph.Layout.Drawing.CanvasBuilder.Build>`
     - a :class:`~pyTooling.Cartesian2D.Drawing.Rectangle` per vertex with its label and ports, and a
       :class:`~pyTooling.Cartesian2D.Groups.Group2D` per edge, holding drawable shapes with stroke, fill and font; the
       edge's line carries its labels.

A renderer of :mod:`pyTooling.Cartesian2D.Render` finally writes the canvas as SVG, TikZ or a :term:`matplotlib` image.

.. graphviz::
   :caption: The pipeline from an in-memory graph to a picture. Boxes are data, ellipses are steps.

   digraph pipeline {
     rankdir=TB;
     node [fontname="sans-serif", fontsize=10];
     edge [fontname="sans-serif", fontsize=9];

     graph_   [shape=box, label="Graph\n(vertices, edges)"];
     settings [shape=box, label="LayeredLayout\n(settings)"];

     subgraph cluster_compute {
       label="LayeredLayout.Compute()"; fontname="sans-serif"; fontsize=10; style=dashed;
       sizes      [label="box sizes\nfrom labels"];
       components [label="components"];
       cycles     [label="cycle breaking"];
       ranking    [label="rank assignment"];
       long       [label="long edges"];
       crossings  [label="crossing reduction"];
       ports      [label="ports"];
       placement  [label="coordinate assignment"];
       routing    [label="channels, tracks,\nroutes, buses"];
       mapping    [label="mapping onto\nthe direction"];
       sizes -> components -> cycles -> ranking -> long -> crossings -> ports -> placement -> routing -> mapping;
     }

     layout   [shape=box, label="GraphLayout\n(VertexPlacement, PortPlacement,\nEdgeRoute, EdgeLabelPlacement)"];
     builder  [label="CanvasBuilder.Build()"];
     canvas   [shape=box, label="Canvas2D\n(Rectangle, AreaLabel, Port, Group2D, Polyline, Polygon, Circle)"];
     svg      [label="SVGRenderer"];
     tikz     [label="TikZRenderer"];
     mpl      [label="MatplotlibRenderer"];

     graph_ -> sizes;
     settings -> sizes;
     mapping -> layout -> builder -> canvas;
     canvas -> svg;
     canvas -> tikz;
     canvas -> mpl;
   }

.. seealso::

   :ref:`STRUCT/Graph/Layout`
      |rarr| The layered layout's settings, ports and data model, with examples.
   :ref:`STRUCT/Cartesian2D/Drawing`
      |rarr| The drawable shapes and texts on a canvas.
   :ref:`RENDER/Cartesian2D`
      |rarr| The renderers writing a canvas.


.. _STRUCT/Graph/Layout/Pipeline/Example:

Example
*******

A design hierarchy of six vertices with one feedback edge (``fsm`` back to ``control``), laid out from top to bottom,
built into a canvas and written as SVG. The four algorithm settings are the defaults; they are given to show where each
phase is chosen.

.. code-block:: python

   from pathlib                          import Path

   from pyTooling.Graph                  import Graph, Vertex
   from pyTooling.Graph.Layout           import LayoutDirection
   from pyTooling.Graph.Layout.Layered   import LayeredLayout, Ranking, NodePlacement, EdgeRouting
   from pyTooling.Graph.Layout.Drawing   import CanvasBuilder
   from pyTooling.Cartesian2D.Render.SVG import SVGRenderer

   # 1. the in-memory graph: a design hierarchy with one feedback edge (fsm -> control)
   graph = Graph()
   top =      Vertex(vertexID="top", graph=graph)
   control =  Vertex(vertexID="control", graph=graph)
   datapath = Vertex(vertexID="datapath", graph=graph)
   fsm =      Vertex(vertexID="fsm", graph=graph)
   alu =      Vertex(vertexID="alu", graph=graph)
   regs =     Vertex(vertexID="registers", graph=graph)
   top.EdgeToVertex(control)
   top.EdgeToVertex(datapath)
   control.EdgeToVertex(fsm)
   datapath.EdgeToVertex(alu)
   datapath.EdgeToVertex(regs)
   fsm.EdgeToVertex(control)
   top.EdgeToVertex(regs)

   # 2. the settings, given once
   layouter = LayeredLayout(
     direction=LayoutDirection.TopToBottom,
     ranking=Ranking.NetworkSimplex,
     nodePlacement=NodePlacement.NetworkSimplex,
     edgeRouting=EdgeRouting.Orthogonal
   )

   # 3. the layout: boxes, ports and routes, in screen coordinates
   layout = layouter.Compute(graph)
   for placement in layout.Placements:
     box = placement.BoundingBox
     print(f"{placement.Label:9}  rank {placement.Rank}  order {placement.Order}  x {box.MinX:5.1f} .. {box.MaxX:5.1f}")

   for route in layout.Routes:
     edge =   f"{route.Edge.Source.ID} -> {route.Edge.Destination.ID}"
     sides =  f"{route.SourceSide.name} -> {route.DestinationSide.name}"
     points = " ".join(f"({point.X:.0f},{point.Y:.0f})" for point in route.Points)
     print(f"{edge:21}  {sides:14}  {'reversed' if route.IsReversed else '':8}  {points}")

   # 4. the canvas of drawable shapes, and 5. a renderer writing it
   canvas = CanvasBuilder(margin=10).Build(layout)
   SVGRenderer(canvas, title="Design hierarchy").Write(Path("hierarchy.svg"))

It prints:

.. code-block:: text

   top        rank 0  order 0  x  86.0 .. 126.0
   control    rank 1  order 0  x   0.0 ..  50.0
   datapath   rank 1  order 1  x  78.0 .. 134.0
   fsm        rank 2  order 0  x   6.7 ..  36.7
   alu        rank 2  order 1  x  56.7 ..  82.7
   registers  rank 2  order 2  x 102.7 .. 164.7
   top -> control         South -> North            (96,18) (96,33) (25,33) (25,48)
   top -> datapath        South -> North            (106,18) (106,48)
   top -> registers       South -> North            (116,18) (116,33) (144,33) (144,96)
   control -> fsm         South -> North            (17,66) (17,96)
   datapath -> alu        South -> North            (97,66) (97,81) (70,81) (70,96)
   datapath -> registers  South -> North            (115,66) (115,81) (123,81) (123,96)
   fsm -> control         North -> South  reversed  (27,96) (27,81) (33,81) (33,66)

and writes this picture:

.. figure:: /_static/GraphLayout/Hierarchy.svg
   :alt: The design hierarchy: top in the first rank, control and datapath in the second, fsm, alu and registers in
         the third; the edge from fsm back to control runs upwards.

   The written :file:`hierarchy.svg`.

The edge ``fsm -> control`` closes a cycle, so it was reversed for the ranks and is drawn upwards, leaving ``fsm`` on
its north side. The edge ``top -> registers`` spans two ranks and passes rank 1 at a point of its own, straight down.
The three edges leaving ``top`` got three ports on its south side, ordered by the positions of their other ends.


.. _STRUCT/Graph/Layout/Pipeline/Steps:

The Steps
*********

:meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout.Compute` runs the steps below in this order, on each component of
the graph. Every step works in abstract coordinates - *along* a rank and *across* the ranks, the first rank on top - and
the last step maps them onto x and y for the :class:`~pyTooling.Graph.Layout.LayoutDirection`. Every decision follows
the order of the graph's vertices and edges, so equal input gives equal output.

.. list-table::
   :header-rows: 1
   :widths: 16 20 20 22 22

   * - Step
     - Input
     - Output
     - Settings
     - Optimizes
   * - :ref:`Box sizes <STRUCT/Graph/Layout/Pipeline/Sizes>`
     - vertices
     - a label and a box size per vertex, a label size per edge label
     - ``font``, ``padding``, ``label``, ``edgeLabel``
     - \-
   * - :ref:`Groups <STRUCT/Graph/Layout/Groups>`
     - vertices, group paths
     - recursive: per group, from the innermost outwards, the steps below on its vertices and subgroup boxes;
       integrated: the steps below on all vertices, keeping each group together; a box per group
     - ``group``, ``groupPadding``, ``groupLayout``
     - \-
   * - :ref:`Border ports <STRUCT/Graph/Layout/BorderPorts>`
     - edges to vertices left out
     - an end point per edge in the outermost level's first or last rank, as wide as its label; after the steps below,
       the frame, a port on it per edge, and the label's box beyond it
     - ``borderPorts``, ``groupPadding``, ``edgeLabelSpacing``
     - \-
   * - :ref:`Components <STRUCT/Graph/Layout/Pipeline/Components>`
     - vertices, edges
     - the vertices and edges of each component
     - ``componentSpacing``
     - \-
   * - :ref:`Cycle breaking <STRUCT/Graph/Layout/Pipeline/Cycles>`
     - edges of a component
     - an order of the vertices; edges pointing back in it are reversed
     - ``cycleBreaking``
     - few reversed edges
   * - :ref:`Rank assignment <STRUCT/Graph/Layout/Pipeline/Ranks>`
     - the acyclic edges
     - a rank per vertex; an edge, whose label needs a rank, spans at least two ranks
     - ``ranking``, ``exitPointRanking``, ``edgeLabel``
     - total span of the edges (network simplex)
   * - :ref:`Long edges <STRUCT/Graph/Layout/Pipeline/LongEdges>`
     - ranks, edges
     - a chain of nodes per edge, one point per rank it passes; the middle one carries the edge's label, unless the
       label is at the start of the line
     - ``mergeEdges``, ``edgeLabelPosition``, ``feedbackEdges``
     - \-
   * - :ref:`Crossing reduction <STRUCT/Graph/Layout/Pipeline/Crossings>`
     - ranks of nodes
     - an order of the nodes in each rank
     - ``sweeps``, ``modelOrder``
     - crossings between neighbouring ranks
   * - :ref:`Ports <STRUCT/Graph/Layout/Pipeline/Ports>`
     - chains, orders, box sizes
     - a side and a position per edge end; grown boxes; named ports
     - ``port``, ``ports``, ``edgePort``, ``portSpacing``, ``mergeEdges``
     - crossings at a box (ports sorted by their other end)
   * - :ref:`Coordinate assignment <STRUCT/Graph/Layout/Pipeline/Coordinates>`
     - orders, box sizes, port offsets
     - a coordinate along its rank per node
     - ``nodePlacement``, ``vertexSpacing``, ``edgeSpacing``, ``edgeLabelSpacing``
     - weighted horizontal extents of the edges, or straight blocks and width
   * - :ref:`Routes <STRUCT/Graph/Layout/Pipeline/Routes>`
     - coordinates, ports
     - tracks per channel, the points and junctions of each route, self-loops, the labels' boxes
     - ``edgeRouting``, ``channelMargin``, ``arrowLength``, ``edgeSpacing``, ``rankSpacing``, ``mergeEdges``
     - crossings of horizontal with vertical lines in a channel; channel height
   * - :ref:`Direction <STRUCT/Graph/Layout/Pipeline/Direction>`
     - abstract coordinates
     - the :class:`~pyTooling.Graph.Layout.GraphLayout`
     - ``direction``
     - \-
   * - :ref:`Drawing <STRUCT/Graph/Layout/Pipeline/Drawing>`
     - the layout
     - a :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`
     - :class:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder` styles
     - \-
   * - :ref:`Rendering <STRUCT/Graph/Layout/Pipeline/Rendering>`
     - the canvas
     - SVG, TikZ, PNG, PDF
     - the renderer's ``margin``, ``title``
     - \-


.. _STRUCT/Graph/Layout/Pipeline/Input:

Graph and Settings
==================

:meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout.Compute` takes a :class:`~pyTooling.Graph.Graph` or a
:class:`~pyTooling.Graph.Subgraph`, and optionally the vertices to lay out - e.g. from a filter, a
:class:`~pyTooling.Graph.View` or :func:`~pyTooling.Graph.Layout.collectNeighbourhood`. Edges to a vertex left out are
listed in :attr:`~pyTooling.Graph.Layout.GraphLayout.OmittedEdges`. A graph with subgraphs raises
:exc:`~pyTooling.Graph.Layout.LayoutError` without a selection, so no subgraph is left out unnoticed.

The settings are keyword parameters of :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout`, given once; one instance
lays out any number of graphs. Three settings choose an algorithm - :class:`~pyTooling.Graph.Layout.Layered.Ranking`,
:class:`~pyTooling.Graph.Layout.Layered.NodePlacement` and :class:`~pyTooling.Graph.Layout.Layered.EdgeRouting` - the
others are distances, the font, the number of sweeps, and functions asking the caller for a vertex' label and ports.


.. _STRUCT/Graph/Layout/Pipeline/Sizes:

Box Sizes from Labels
=====================

Each vertex becomes a box around its label. The label is the result of parameter ``label``, else the vertex' value, its
ID or an empty text. The box is as wide as the longest line times the font's
:attr:`~pyTooling.Cartesian2D.Drawing.Font.CharacterWidth` and size, and as high as its lines at a line height of 1.2
font sizes, plus ``padding`` on each side. The width is an estimate for a monospace font, not a measured text. An edge's
label, the result of parameter ``edgeLabel``, gets the size of its text the same way, without padding.

The size is fixed here; only the ports may grow a box later.


.. _STRUCT/Graph/Layout/Pipeline/Components:

Components
==========

Vertices without a path between them are laid out on their own: a union-find over the edges finds the components,
numbered in the order of their first vertex. Each component runs through the following steps, then the components are
put side by side along the ranks, ``componentSpacing`` apart.


.. _STRUCT/Graph/Layout/Pipeline/Cycles:

Cycle Breaking
==============

Ranks need edges pointing in one direction, so a cycle has to be broken. Parameter ``cycleBreaking`` chooses how:

* :attr:`CycleBreaking.Automatic <pyTooling.Graph.Layout.Layered.CycleBreaking.Automatic>` (default): the depth-first
  search for a component with an entry point, the greedy heuristic for any other component.
* :attr:`CycleBreaking.DepthFirst <pyTooling.Graph.Layout.Layered.CycleBreaking.DepthFirst>`:
  :meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout._BreakCyclesDepthFirst` reverses the edges back to a vertex on
  the path of a depth-first search (Gansner et al. [#Gansner1993]_), so a cycle is drawn from where the graph starts.
  The search starts at the graph's :ref:`entry points <STRUCT/Graph/EntryPoints>`, then at the vertices without inbound
  edges, then at the first vertex not reached yet. An entry point is only where the search starts: it reverses no edge
  outside a cycle.
* :attr:`CycleBreaking.Greedy <pyTooling.Graph.Layout.Layered.CycleBreaking.Greedy>`:
  :meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout._BreakCycles` orders the vertices by the greedy heuristic of
  Eades, Lin and Smyth [#Eades1993]_: sinks go to the end, sources to the front, otherwise the vertex with the largest
  surplus of outbound over inbound edges goes to the front. An edge pointing backwards in this order is reversed. It
  reverses fewer edges, but knows no start and ignores the entry points.

A directed acyclic graph keeps every edge. Self-loops are set aside and drawn last.

A reversed edge is still routed from its source to its destination, against the direction of the ranks, and is marked
by :attr:`~pyTooling.Graph.Layout.EdgeRoute.IsReversed`; :attr:`~pyTooling.Graph.Layout.GraphLayout.ReversedEdgeCount`
counts them.


.. _STRUCT/Graph/Layout/Pipeline/Ranks:

Rank Assignment
===============

Each vertex gets a rank, so that every edge points from a rank to a later one.

* :attr:`Ranking.NetworkSimplex <pyTooling.Graph.Layout.Layered.Ranking.NetworkSimplex>` (default): the ranks, for
  which the edges span as few ranks as possible in total, by the network simplex of Gansner, Koutsofios, North and Vo
  [#Gansner1993]_ (:meth:`~pyTooling.Graph.Layout.Ranking.RankingMixin._AssignRanksNetworkSimplex`). Parallel edges
  count as one edge weighted by their number. A vertex with as many inbound as outbound edges then moves to the possible
  rank with the fewest vertices.
* :attr:`Ranking.LongestPath <pyTooling.Graph.Layout.Layered.Ranking.LongestPath>`: each vertex in the rank after its
  deepest predecessor, then moved between its predecessors and successors, while that shortens its edges
  (:meth:`~pyTooling.Graph.Layout.Ranking.RankingMixin._AssignRanksLongestPath`).

A shorter total span means fewer points of long edges, so fewer tracks and bends later. The network simplex itself is
general - weights and minimal lengths of any value - and the coordinate assignment uses it, too
(:meth:`~pyTooling.Graph.Layout.Ranking.RankingMixin._NetworkSimplex`).


.. _STRUCT/Graph/Layout/Pipeline/LongEdges:

Long Edges
==========

An edge spanning several ranks is cut into a chain: an invisible node in each rank between its ends, connected by edges
of one rank each. From here on, the steps see only edges between neighbouring ranks; a long edge's nodes take part in
the crossing reduction and the coordinate assignment like vertices without a box. With ``mergeEdges=True``, parallel
edges with the same ports share one chain, unless one of them has a label.

An edge's label is the extent of its chain's middle node beside the line, so the coordinate assignment keeps the room
free, and its rank is as thick as the label. For this, the rank assignment lets an edge with a label span at least two
ranks (see :ref:`STRUCT/Graph/Layout/EdgeLabels`). A label's side is selected after the crossing reduction, from the
order of its rank: labels next to each other turn away from each other's lines.

With ``edgeLabelPosition`` set to
:attr:`EdgeLabelPosition.Source <pyTooling.Graph.Layout.Layered.EdgeLabelPosition.Source>`, a label is part of the
extent of its source's box, and the channel starts behind it. Whether a label has a place there, is known after the
ports are assigned, but a rank for it is needed before. So the component is first laid out without ranks for labels up
to the ports. Then :meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout._PlaceStartLabels` finds the labels, which have
no place at the start of their lines: all labels of such a side of a box get a rank, and the component is laid out
again. In the test corpus, the ports were assigned twice for most graphs, and four times at most.

With ``feedbackEdges=True``, the reversed edges closing a cycle
(:meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout._FindFeedbackEdges`) get a column each beside the ranks: the
crossing reduction keeps their chains' nodes behind all other nodes of a rank, the coordinate assignment leaves them
out, and :meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout._PlaceColumns` places them afterwards, the shortest edge
nearest to the ranks. An end at the last box of its rank leads straight to its column
(:meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout._StraightEnds`), any other end through the channel. See
:ref:`STRUCT/Graph/Layout/FeedbackEdges`.


.. _STRUCT/Graph/Layout/Pipeline/Crossings:

Crossing Reduction
==================

The order of the nodes in each rank decides the crossings.
:meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout._OrderRanks` starts with one downward sweep, sorting each rank by
the mean position of the nodes' predecessors (barycenter, Sugiyama et al. [#Sugiyama1981]_). Then ``sweeps`` sweeps
(default ``12``) alternate downwards and upwards, each followed by
:meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout._Transpose`, which swaps neighbouring nodes, while that removes
crossings (Gansner et al. [#Gansner1993]_). :meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout._CountCrossings` counts
the crossings between two ranks as inversions of the edges' lower ends, with a binary indexed tree; the order with the
fewest crossings wins, and a crossing-free order ends the sweeps early.

With ``modelOrder=True``, as many sweeps again start from the best order and decide ties by the order of the graph's
vertices and edges (Domrös and von Hanxleden [#Domroes2022]_): vertices at the same mean position are sorted in the
graph's order, and neighbours are swapped, too, if that adds no crossing and puts more pairs of vertices and edges in
order. Of the orders with the fewest crossings, the one with the fewest pairs out of order wins
(:meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout._CountInversions`). See :ref:`STRUCT/Graph/Layout/ModelOrder`.

The positions are those of the edges' ends, not of the nodes (Schulze et al. [#Schulze2014]_): before the sweeps,
:meth:`~pyTooling.Graph.Layout.Routing.RoutingMixin._ConnectPorts` gives each end its side and line, and
:meth:`~pyTooling.Graph.Layout.Routing.RoutingMixin._RankPorts` ranks the ends of a node in the order, in which their
lines meet the channel. An end's position is its node's position plus that rank, so the edges of a block diagram's pins
are sorted by the pins' order. Ports, whose order the layout chooses, share a rank: a graph without requested or named
ports is ordered by the positions of the nodes alone.


.. _STRUCT/Graph/Layout/Pipeline/Ports:

Ports of a Vertex
=================

Each end of an edge gets a port: a side of its box (:class:`~pyTooling.Graph.Layout.PortSide`) and a position on it,
where the route leaves or enters the box perpendicular to the side.
:meth:`~pyTooling.Graph.Layout.Routing.RoutingMixin._ConnectPorts` takes, in this order of precedence:

1. a **named port**: parameter ``ports`` returns a vertex' ports by name (like the pins of a symbol, connected or
   not), parameter ``edgePort`` the name an edge's end uses
   (:meth:`~pyTooling.Graph.Layout.Routing.RoutingMixin._NamedPorts`);
2. a **requested port**: parameter ``port`` returns a :class:`~pyTooling.Graph.Layout.Port` per edge end, fixing its
   side, and optionally its order on the side or its offset (:class:`~pyTooling.Graph.Layout.PortConstraint`);
3. the **layout's choice**: an edge leaves on the side facing the later ranks and enters on the side facing the earlier
   ranks; a reversed edge leaves on the side facing its destination.

After the crossing reduction, :meth:`~pyTooling.Graph.Layout.Routing.RoutingMixin._AssignPorts` spreads the ports of
a side evenly and sorts them by the position of their other end, its port included, unless their order or offset is
given. A box grows, if its ports need more than ``portSpacing`` each. A port on a side facing along the rank, or on the
side facing away from the other end, is connected through a lane beside the box, for which the box reserves room; the
innermost lane is ``max(edgeSpacing, arrowLength)`` from the box, the further ones ``edgeSpacing`` apart.

A line from the side facing away from the other end leads around the box on the side of its other end. If a port on that
side has a given order or offset, which includes the points, at which edges cross the frame of a group laid out
recursively, :meth:`~pyTooling.Graph.Layout.Routing.RoutingMixin._ChooseLanes` chooses the ways of the side's lines: in
the order of their ports, the first lines lead around the box on one side, the others on the other side. The split with
the fewest crossings with the other lines of the box is taken, then the shortest one; its crossings are counted from one
split to the next in ``O(n log n)``.

The result per named port is a :class:`~pyTooling.Graph.Layout.PortPlacement` in
:attr:`~pyTooling.Graph.Layout.VertexPlacement.Ports`; each route reports its
:attr:`~pyTooling.Graph.Layout.EdgeRoute.SourceSide`, :attr:`~pyTooling.Graph.Layout.EdgeRoute.DestinationSide`, and
its :attr:`~pyTooling.Graph.Layout.EdgeRoute.SourcePort` and :attr:`~pyTooling.Graph.Layout.EdgeRoute.DestinationPort`.

The ports are a request to the layout. The canvas built later has no :class:`~pyTooling.Cartesian2D.Shapes.Port`
objects on its boxes yet.


.. _STRUCT/Graph/Layout/Pipeline/Coordinates:

Coordinate Assignment
=====================

With the order fixed, each node gets its coordinate along its rank, keeping ``vertexSpacing`` between two boxes and
``edgeSpacing`` next to a point of a long edge. All three algorithms measure an edge between its ports, not between
the boxes' centers, so an edge between two ports above each other runs straight.

* :attr:`NodePlacement.NetworkSimplex <pyTooling.Graph.Layout.Layered.NodePlacement.NetworkSimplex>` (default): the
  coordinates with the smallest total of the edges' horizontal extents, weighted ``1`` between two vertices, ``2`` or
  ``3`` between a vertex and a long edge's point, and ``8`` between two points of a long edge, so long edges run
  straight (Gansner et al. [#Gansner1993]_;
  :meth:`~pyTooling.Graph.Layout.Placement.PlacementMixin._AssignCoordinatesNetworkSimplex`). It starts from the
  Brandes-Koepf coordinates.
* :attr:`NodePlacement.BrandesKoepf <pyTooling.Graph.Layout.Layered.NodePlacement.BrandesKoepf>`: each node aligns
  with a median neighbour into vertical blocks, the blocks are compacted to one side, and four such layouts are
  balanced (Brandes and Koepf [#Brandes2001]_;
  :meth:`~pyTooling.Graph.Layout.Placement.PlacementMixin._AssignCoordinatesBrandesKoepf`). Linear time, few bends,
  but long edges can chain the ranks into a wide staircase.
* :attr:`NodePlacement.BrandesKoepfCompacted <pyTooling.Graph.Layout.Layered.NodePlacement.BrandesKoepfCompacted>`:
  Brandes-Koepf, then the blocks on the widest paths are cut, until the width is at most 1.5 times the widest rank
  (:meth:`~pyTooling.Graph.Layout.Placement.PlacementMixin._CompactCoordinates`).

The network simplex draws narrower drawings with more bends and grows faster than the graph; Brandes-Koepf is fast with
fewer bends and wider drawings; the compaction lies between them. The rank thickness follows from the boxes: a rank is
as thick as its thickest box.


.. _STRUCT/Graph/Layout/Pipeline/Routes:

Channels, Tracks and Routes
===========================

The space between two ranks is a channel.
:meth:`~pyTooling.Graph.Layout.Routing.RoutingMixin._RouteChain` turns each chain into the points of a route:

* :attr:`EdgeRouting.Orthogonal <pyTooling.Graph.Layout.Layered.EdgeRouting.Orthogonal>` (default, after Sander
  [#Sander2004]_): a route leaves its port vertically into the channel, runs horizontally on a track, and enters the
  next port vertically. :meth:`~pyTooling.Graph.Layout.Routing.RoutingMixin._AssignTracks` gives overlapping horizontal
  lines different tracks: for each overlapping pair, the order crossing fewer vertical lines wins, an order in which two
  vertical lines would overlap or run close is avoided, cycles of this relation are broken as in
  :ref:`STRUCT/Graph/Layout/Pipeline/Cycles`, and the tracks are numbered by the longest path. Two horizontal lines,
  whose vertical lines mirror each other (one from x1 to x2, the other from x2 to x1), overlap in either order: one of
  them gets a dogleg - it is split in a gap between the channel's vertical lines into two tracks, one above and one
  below the other line, joined by a vertical line. Of a route and a bus, the route is split. A channel is
  ``2 * channelMargin`` plus ``edgeSpacing`` per further track high, plus ``arrowLength`` at each side, where an edge
  enters a box: the nearest track keeps ``channelMargin`` from the arrowhead's base. A route leading around a box to
  enter it from the far side starts behind the arrowhead too. A long edge passes each rank vertically at its own point.
* :attr:`EdgeRouting.Polyline <pyTooling.Graph.Layout.Layered.EdgeRouting.Polyline>`: a straight line from port to
  port across a channel ``rankSpacing`` high (at least ``arrowLength``), and a vertical line through each rank a long
  edge passes.

**Buses:** with ``mergeEdges=True``, edges sharing a port share the line from the port to the track and the track
itself (:meth:`~pyTooling.Graph.Layout.Routing.RoutingMixin._AssignChannels`); where a route branches off its bus is one
of its :attr:`~pyTooling.Graph.Layout.EdgeRoute.Junctions`. A bus with a dogleg has its part from the shared port on
one track and its branches on the other; the dogleg is placed, where the two parts run side by side the shortest, and
the junctions of the branches move to it. Without merging, each edge keeps its own line and track.

**Self-loops** are nested rectangular loops on the east side of their box, the innermost one
``max(edgeSpacing, arrowLength)`` from the box, the further ones ``edgeSpacing`` apart; the box reserves the room.
**Parallel edges** run side by side, or share one route with ``mergeEdges=True``.

**Markers at ports** drawn outside of the boxes need room: every box has ``portMarkerLength`` on each side, by which its
lanes and self-loops are farther away, and the ranks and boxes farther apart.


.. _STRUCT/Graph/Layout/Pipeline/Direction:

Mapping onto the Direction
==========================

The abstract coordinates are mapped onto x and y for the :class:`~pyTooling.Graph.Layout.LayoutDirection`: along a rank
is x for ``TopToBottom`` and ``BottomToTop`` and y for ``LeftToRight`` and ``RightToLeft``; the bottom-to-top and
right-to-left directions mirror the ranks. The port sides are mapped alike, so a north port of ``TopToBottom`` is a west
port of ``LeftToRight``. The result is the :class:`~pyTooling.Graph.Layout.GraphLayout` in screen coordinates: x grows
to the right, y downwards, starting at ``(0, 0)``.


.. _STRUCT/Graph/Layout/Pipeline/Drawing:

Drawing on a Canvas
===================

:meth:`CanvasBuilder.Build() <pyTooling.Graph.Layout.Drawing.CanvasBuilder.Build>` turns the layout into a
:class:`~pyTooling.Cartesian2D.Groups.Canvas2D`, whose y-axis points down, as large as the layout plus ``margin``:

* the layout's **frame** becomes a :class:`~pyTooling.Cartesian2D.Drawing.Rectangle` in the canvas' coordinates (its
  value is the laid out graph, its outline ``frameStroke``) with a :class:`~pyTooling.Cartesian2D.Shapes.Port` and an
  :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` per border port, both named ``(edge, EdgeEnd.Source)`` or
  ``(edge, EdgeEnd.Destination)`` by the edge's end at the vertex left out; it comes first;
* each **group** becomes a dashed :class:`~pyTooling.Cartesian2D.Drawing.Rectangle` in the canvas' coordinates (its
  value is the group's path) with an :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` in its top left corner; groups
  come first, enclosing ones before the groups they hold;
* each **route** becomes a :class:`~pyTooling.Cartesian2D.Groups.Group2D` (its value is the edge) holding a
  :class:`~pyTooling.Cartesian2D.Drawing.Polyline` that stops at the arrowhead's base, the shapes of the
  markers at its ends (``edgeStartMarker``, ``edgeEndMarker``), by default a filled arrowhead
  :class:`~pyTooling.Cartesian2D.Drawing.Polygon` at the destination, and a filled
  :class:`~pyTooling.Cartesian2D.Drawing.Circle` per junction (``junctionSize``); the line has an
  :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` per label of the edge, centered in the label's box;
* each **placement** becomes a :class:`~pyTooling.Cartesian2D.Drawing.Rectangle` in the canvas' coordinates (its value
  is the vertex) with a centered :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` in the layout's font and a
  :class:`~pyTooling.Cartesian2D.Shapes.Port` per port the layout placed on its box: a named port by its name, an edge's
  end at no named port by ``(edge, EdgeEnd.Source)`` or ``(edge, EdgeEnd.Destination)``
  (:class:`~pyTooling.Graph.Layout.EdgeEnd`).

A line starts and its arrowhead ends exactly at the ports, and an end segment the layout made horizontal or vertical
stays so. The frame and the groups come first, then the edges, so a renderer drawing in order puts the boxes on top of
them. A derived class styles each element by overriding
:meth:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder._VertexStroke`,
:meth:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder._VertexFill`,
:meth:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder._LabelFill`,
:meth:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder._EdgeStroke`,
:meth:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder._EdgeStartMarker`,
:meth:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder._EdgeEndMarker`,
:meth:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder._EdgeLabelFill` or
:meth:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder._FrameStroke`, and draws a marker at a port, like a pin, by
overriding :meth:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder._PortMarker`, and at a border port, like an off-page
connector, by overriding :meth:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder._BorderPortMarker`.


.. _STRUCT/Graph/Layout/Pipeline/Rendering:

Rendering
=========

A renderer writes the canvas in a file format: :class:`~pyTooling.Cartesian2D.Render.SVG.SVGRenderer` (SVG, no
third-party package), :class:`~pyTooling.Cartesian2D.Render.TikZ.TikZRenderer` (a TikZ picture for LaTeX) and
:class:`~pyTooling.Cartesian2D.Render.Matplotlib.MatplotlibRenderer` (PNG, PDF or SVG).
:meth:`~pyTooling.Cartesian2D.Render.Renderer.Write` writes the format the file's suffix names. One unit of the layout
is one point of the drawing, the unit the font size is given in, so the label estimate of the first step fits the
drawing.


.. _STRUCT/Graph/Layout/Pipeline/Algorithms:

Algorithms and Alternatives
***************************

The layered layout follows the framework of Sugiyama, Tagawa and Toda [#Sugiyama1981]_: cycle breaking, ranks,
crossing reduction, coordinates, routes. Each step is a problem of its own, and most of them are NP-hard in their exact
form, so each step has several heuristics. Healy and Nikolov survey them [#Healy2013]_. The *Alternatives* column also
names the choices of the :term:`Eclipse Layout Kernel` (ELK) and of the :term:`Open Graph Drawing Framework` (OGDF).

.. list-table::
   :header-rows: 1
   :widths: 16 30 54

   * - Step
     - Implemented
     - Alternatives
   * - Cycle breaking
     - depth-first search from the entry points, reversing the back edges (Gansner et al. [#Gansner1993]_); greedy
       heuristic of Eades, Lin and Smyth [#Eades1993]_; by default, the depth-first search for a component with an
       entry point, else the greedy heuristic
     - an exact minimum feedback arc set by integer programming. ELK: ``GREEDY`` (default), ``DEPTH_FIRST``, model order
       strategies.
   * - Rank assignment
     - network simplex (default) [#Gansner1993]_, longest path
     - Coffman-Graham with a width bound [#Coffman1972]_; minimum width layering, promotion of vertices [#Healy2002]_.
       ELK: ``NETWORK_SIMPLEX`` (default), ``LONGEST_PATH``, ``COFFMAN_GRAHAM``, ``MIN_WIDTH``; OGDF:
       ``LongestPathRanking`` (default).
   * - Crossing reduction
     - barycenter sweeps [#Sugiyama1981]_, transpose [#Gansner1993]_, both with port positions [#Schulze2014]_;
       optionally, the graph's order as a tie-breaker [#Domroes2022]_
     - median heuristic [#Eades1994]_; sifting [#Matuszewski1999]_; exact two-layer crossing minimization by integer
       programming [#Juenger1997]_; random restarts (OGDF ``runs``). ELK: the graph's order weighed against
       crossings, or enforced (``considerModelOrder``, ``forceNodeModelOrder``).
   * - Ports
     - free, fixed side, fixed order, fixed position; named ports
     - ELK's port constraints, which also take part in the crossing reduction [#Schulze2014]_; ports on a shape's
       outline.
   * - Coordinate assignment
     - network simplex (default) [#Gansner1993]_, Brandes-Koepf [#Brandes2001]_ [#Brandes2020]_, Brandes-Koepf with
       compaction
     - priority method [#Sugiyama1981]_; linear segments; quadratic or linear programs; size- and port-aware
       Brandes-Koepf [#Rueegg2015]_. ELK: ``BRANDES_KOEPF`` (default), ``NETWORK_SIMPLEX``, ``LINEAR_SEGMENTS``,
       ``SIMPLE``.
   * - Edge routes
     - orthogonal on tracks [#Sander2004]_, polylines
     - splines through boxes of free space (:term:`Graphviz` ``dot``) [#Dobkin1997]_; orthogonal connector routing
       around obstacles, as libavoid does [#Wybrow2010]_; maze routing on a grid [#Lee1961]_.
   * - Groups
     - recursive layout of nested frames; one integrated layout of compound graphs [#Sander1996]_
     - compound graphs with frame borders as nodes of the ranks [#Sugiyama1991]_ [#Sander1996]_. ELK:
       ``hierarchyHandling`` ``SEPARATE_CHILDREN`` (default, recursive), ``INCLUDE_CHILDREN`` (one run).

Other kinds of layouts fit other graphs. They are out of scope of :mod:`pyTooling.Graph.Layout` (see
:ref:`STRUCT/Graph/RejectedFeatures`):

* **Trees** - an instantiation hierarchy without shared units: Reingold-Tilford [#Reingold1981]_, Walker in linear time
  [#Buchheim2002]_. A layered layout draws a tree without crossings, too, but less compact.
* **Force-directed** - undirected graphs without a reading direction: Fruchterman-Reingold [#Fruchterman1991]_,
  Kamada-Kawai [#Kamada1989]_, stress majorization [#Gansner2005]_ (Graphviz ``neato``, ``fdp``, ``sfdp``).
* **Orthogonal** - block diagrams without a main direction: topology-shape-metrics with bend minimization
  [#Tamassia1987]_.
* **Circular and radial** - rings and networks: Six and Tollis [#Six1999]_ (Graphviz ``circo``), Graphviz ``twopi``.

Statecharts - nested states with transitions in both directions [#Castello2001]_ - are drawn by the layered layout: a
composite state is the vertex of a group, drawn as the frame around its region
(:ref:`STRUCT/Graph/Layout/GroupVertices`).


.. _STRUCT/Graph/Layout/Pipeline/Measuring:

Measuring a Layout
******************

A layout is judged by numbers measured on the result. In Purchase's experiments, crossings had by far the largest
effect on understanding; bends and symmetry had a smaller one [#Purchase1997]_. Ware et al. found path continuity -
keeping a path through several edges straight - second after crossings for finding paths [#Ware2002]_; larger crossing
angles help, too [#Huang2008]_. Purchase defines these metrics formally [#Purchase2002]_.

.. list-table::
   :header-rows: 1
   :widths: 24 46 30

   * - Metric
     - Measures
     - Measured in pyTooling's tests
   * - Crossings
     - pairs of route segments crossing each other
     - ``segmentCrossings()`` in :file:`tests/unit/Graph/Layout/Layered.py`
   * - Bends
     - direction changes along the routes
     - straight chains and long edges in :file:`tests/unit/Graph/Layout/Placement.py`
   * - Width, height, area, aspect ratio
     - the bounding box of the layout
     - ``width()`` in :file:`tests/unit/Graph/Layout/Placement.py`
   * - Total and longest edge length
     - the length of the routes; the total span in ranks
     - ``span()`` in :file:`tests/unit/Graph/Layout/Ranking.py`
   * - Reversed edges
     - edges drawn against the direction of the ranks
     - :attr:`~pyTooling.Graph.Layout.GraphLayout.ReversedEdgeCount`
   * - Overlaps
     - boxes overlapping boxes, lines through boxes, lines on top of lines
     - ``overlapping()``, ``throughBoxes()``, ``overlaps()`` in :file:`tests/unit/Graph/Layout/`
   * - Port violations
     - ends not on their requested side or position
     - the port tests in :file:`tests/unit/Graph/Layout/Routing.py`
   * - Crossing angle, angular resolution, symmetry, edge length uniformity
     - angles at crossings and at vertices; mirrored parts; spread of the edge lengths
     - \-
   * - Run time
     - seconds per layout
     - ``Performance.test_300Vertices`` in :file:`tests/unit/Graph/Layout/Layered.py`

In an orthogonal layout, every crossing is a right angle, so the crossing angle matters only for polylines.


.. _STRUCT/Graph/Layout/Pipeline/References:

References
**********

.. [#Sugiyama1981] K. Sugiyama, S. Tagawa, M. Toda: *Methods for Visual Understanding of Hierarchical System
   Structures*. IEEE Transactions on Systems, Man, and Cybernetics 11 (2), 1981, pp. 109-125,
   :doi:`10.1109/TSMC.1981.4308636`.
.. [#Eades1993] P. Eades, X. Lin, W. F. Smyth: *A fast and effective heuristic for the feedback arc set problem*.
   Information Processing Letters 47 (6), 1993, pp. 319-323, :doi:`10.1016/0020-0190(93)90079-O`.
.. [#Gansner1993] E. R. Gansner, E. Koutsofios, S. C. North, K.-P. Vo: *A technique for drawing directed graphs*. IEEE
   Transactions on Software Engineering 19 (3), 1993, pp. 214-230, :doi:`10.1109/32.221135`.
.. [#Brandes2001] U. Brandes, B. Koepf: *Fast and Simple Horizontal Coordinate Assignment*. Graph Drawing (GD 2001),
   Lecture Notes in Computer Science 2265, Springer, 2002, pp. 31-44, :doi:`10.1007/3-540-45848-4_3`.
.. [#Brandes2020] U. Brandes, J. Walter, J. Zink: *Erratum: Fast and Simple Horizontal Coordinate Assignment*. arXiv
   preprint 2008.01252, 2020, :doi:`10.48550/arXiv.2008.01252`.
.. [#Sander2004] G. Sander: *Layout of Directed Hypergraphs with Orthogonal Hyperedges*. Graph Drawing (GD 2003),
   Lecture Notes in Computer Science 2912, Springer, 2004, pp. 381-386, :doi:`10.1007/978-3-540-24595-7_35`.
.. [#Healy2013] P. Healy, N. S. Nikolov: *Hierarchical Drawing Algorithms*. In: R. Tamassia (ed.): Handbook of Graph
   Drawing and Visualization, CRC Press, 2013, pp. 424-469, :doi:`10.1201/b15385-16`.
.. [#Coffman1972] E. G. Coffman, R. L. Graham: *Optimal scheduling for two-processor systems*. Acta Informatica 1 (3),
   1972, pp. 200-213, :doi:`10.1007/BF00288685`.
.. [#Healy2002] P. Healy, N. S. Nikolov: *How to Layer a Directed Acyclic Graph*. Graph Drawing (GD 2001), Lecture
   Notes in Computer Science 2265, Springer, 2002, pp. 16-30, :doi:`10.1007/3-540-45848-4_2`.
.. [#Eades1994] P. Eades, N. C. Wormald: *Edge crossings in drawings of bipartite graphs*. Algorithmica 11 (4), 1994,
   pp. 379-403, :doi:`10.1007/BF01187020`.
.. [#Matuszewski1999] C. Matuszewski, R. Schönfeld, P. Molitor: *Using Sifting for k-Layer Straightline Crossing
   Minimization*. Graph Drawing (GD 1999), Lecture Notes in Computer Science 1731, Springer, 1999, pp. 217-224,
   :doi:`10.1007/3-540-46648-7_22`.
.. [#Juenger1997] M. Jünger, P. Mutzel: *2-Layer Straightline Crossing Minimization: Performance of Exact and Heuristic
   Algorithms*. Journal of Graph Algorithms and Applications 1 (1), 1997, pp. 1-25, :doi:`10.7155/jgaa.00001`.
.. [#Schulze2014] C. D. Schulze, M. Spönemann, R. von Hanxleden: *Drawing layered graphs with port constraints*.
   Journal of Visual Languages and Computing 25 (2), 2014, pp. 89-106, :doi:`10.1016/j.jvlc.2013.11.005`.
.. [#Domroes2022] S. Domrös, R. von Hanxleden: *Preserving Order during Crossing Minimization in Sugiyama Layouts*.
   International Conference on Information Visualization Theory and Applications (IVAPP), 2022, pp. 156-163,
   :doi:`10.5220/0010833800003124`.
.. [#Rueegg2015] U. Rüegg, C. D. Schulze, J. J. Carstens, R. von Hanxleden: *Size- and Port-Aware Horizontal Node
   Coordinate Assignment*. Graph Drawing and Network Visualization (GD 2015), Lecture Notes in Computer Science 9411,
   Springer, 2015, pp. 139-150, :doi:`10.1007/978-3-319-27261-0_12`.
.. [#Dobkin1997] D. P. Dobkin, E. R. Gansner, E. Koutsofios, S. C. North: *Implementing a general-purpose edge router*.
   Graph Drawing (GD 1997), Lecture Notes in Computer Science 1353, Springer, 1997, pp. 262-271,
   :doi:`10.1007/3-540-63938-1_68`.
.. [#Wybrow2010] M. Wybrow, K. Marriott, P. J. Stuckey: *Orthogonal Connector Routing*. Graph Drawing (GD 2009), Lecture
   Notes in Computer Science 5849, Springer, 2010, pp. 219-231, :doi:`10.1007/978-3-642-11805-0_22`.
.. [#Lee1961] C. Y. Lee: *An Algorithm for Path Connections and Its Applications*. IRE Transactions on Electronic
   Computers EC-10 (3), 1961, pp. 346-365, :doi:`10.1109/TEC.1961.5219222`.
.. [#Sander1996] G. Sander: *Layout of compound directed graphs*. Technical Report A/03/96, Universität des Saarlandes,
   1996, :doi:`10.22028/D291-25806`.
.. [#Sugiyama1991] K. Sugiyama, K. Misue: *Visualization of structural information: automatic drawing of compound
   digraphs*. IEEE Transactions on Systems, Man, and Cybernetics 21 (4), 1991, pp. 876-892, :doi:`10.1109/21.108304`.
.. [#Reingold1981] E. M. Reingold, J. S. Tilford: *Tidier Drawings of Trees*. IEEE Transactions on Software Engineering
   SE-7 (2), 1981, pp. 223-228, :doi:`10.1109/TSE.1981.234519`.
.. [#Buchheim2002] C. Buchheim, M. Jünger, S. Leipert: *Improving Walker's Algorithm to Run in Linear Time*. Graph
   Drawing (GD 2002), Lecture Notes in Computer Science 2528, Springer, 2002, pp. 344-353,
   :doi:`10.1007/3-540-36151-0_32`.
.. [#Fruchterman1991] T. M. J. Fruchterman, E. M. Reingold: *Graph drawing by force-directed placement*. Software:
   Practice and Experience 21 (11), 1991, pp. 1129-1164, :doi:`10.1002/spe.4380211102`.
.. [#Kamada1989] T. Kamada, S. Kawai: *An algorithm for drawing general undirected graphs*. Information Processing
   Letters 31 (1), 1989, pp. 7-15, :doi:`10.1016/0020-0190(89)90102-6`.
.. [#Gansner2005] E. R. Gansner, Y. Koren, S. North: *Graph Drawing by Stress Majorization*. Graph Drawing (GD 2004),
   Lecture Notes in Computer Science 3383, Springer, 2005, pp. 239-250, :doi:`10.1007/978-3-540-31843-9_25`.
.. [#Tamassia1987] R. Tamassia: *On Embedding a Graph in the Grid with the Minimum Number of Bends*. SIAM Journal on
   Computing 16 (3), 1987, pp. 421-444, :doi:`10.1137/0216030`.
.. [#Six1999] J. M. Six, I. G. Tollis: *A Framework for Circular Drawings of Networks*. Graph Drawing (GD 1999),
   Lecture Notes in Computer Science 1731, Springer, 1999, pp. 107-116, :doi:`10.1007/3-540-46648-7_11`.
.. [#Castello2001] R. Castelló, R. Mili, I. G. Tollis: *An Algorithmic Framework for Visualizing Statecharts*. Graph
   Drawing (GD 2000), Lecture Notes in Computer Science 1984, Springer, 2001, pp. 139-149,
   :doi:`10.1007/3-540-44541-2_13`.
.. [#Purchase1997] H. Purchase: *Which aesthetic has the greatest effect on human understanding?* Graph Drawing (GD
   1997), Lecture Notes in Computer Science 1353, Springer, 1997, pp. 248-261, :doi:`10.1007/3-540-63938-1_67`.
.. [#Ware2002] C. Ware, H. Purchase, L. Colpoys, M. McGill: *Cognitive Measurements of Graph Aesthetics*. Information
   Visualization 1 (2), 2002, pp. 103-110, :doi:`10.1057/palgrave.ivs.9500013`.
.. [#Huang2008] W. Huang, S.-H. Hong, P. Eades: *Effects of Crossing Angles*. IEEE Pacific Visualization Symposium
   (PacificVis 2008), 2008, pp. 41-46, :doi:`10.1109/PACIFICVIS.2008.4475457`.
.. [#Purchase2002] H. C. Purchase: *Metrics for Graph Drawing Aesthetics*. Journal of Visual Languages and Computing
   13 (5), 2002, pp. 501-516, :doi:`10.1006/jvlc.2002.0232`.
