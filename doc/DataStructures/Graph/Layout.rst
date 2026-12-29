.. _STRUCT/Graph/Layout:

Layout and Drawing
##################

:mod:`pyTooling.Graph.Layout` computes, where the vertices and edges of a directed graph go, without an external tool:
a box per vertex, sized for its label, and a route of horizontal and vertical lines per edge. The result is a data model
of its own, a :class:`~pyTooling.Graph.Layout.GraphLayout`, which :class:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder`
turns into a :class:`~pyTooling.Cartesian2D.Groups.Canvas2D` of drawable shapes. A renderer writes that canvas as a
picture.

.. code-block:: python

   from pyTooling.Graph                import Graph, Vertex
   from pyTooling.Graph.Layout         import LayoutDirection
   from pyTooling.Graph.Layout.Layered import LayeredLayout
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   graph = Graph()
   library = Vertex(vertexID="lib", graph=graph)
   package = Vertex(vertexID="lib.pkg", graph=graph)
   entity =  Vertex(vertexID="lib.top", graph=graph)
   entity.EdgeToVertex(package)
   entity.EdgeToVertex(library)
   package.EdgeToVertex(library)

   layout = LayeredLayout(direction=LayoutDirection.TopToBottom).Compute(graph)
   canvas = CanvasBuilder(margin=10).Build(layout)

.. seealso::

   :ref:`STRUCT/Graph/Layout/Pipeline`
      |rarr| The steps from a graph to a picture, the algorithms of each step and their alternatives, and how a
      layout is measured.
   :ref:`STRUCT/Graph/Router`
      |rarr| Routing connectors around boxes, which aren't placed by a layered layout.


.. _STRUCT/Graph/Layout/Layered:

Layered Layout
**************

:class:`~pyTooling.Graph.Layout.Layered.LayeredLayout` puts the vertices into ranks, so every edge points from a rank
to a later one, in the style of Sugiyama, Tagawa and Toda. It fits graphs, whose edges express an order:
dependencies, a compile order, a design hierarchy, a control flow. A rank is what the literature also calls a layer or
level; the name follows :term:`Graphviz` (``rank``, ``rankdir``, ``ranksep``) and avoids the layers of a drawing.

1. **Cycle breaking:** edges of cycles are reversed, until no cycle is left. By default
   (:attr:`~pyTooling.Graph.Layout.Layered.CycleBreaking.Automatic`), a component with an
   :ref:`entry point <STRUCT/Graph/EntryPoints>` is broken by a depth-first search, which reverses the edges back to a
   vertex on its path (Gansner, Koutsofios, North and Vo), so a cycle is drawn from where the graph starts: the search
   starts at the graph's entry points, then at the vertices without inbound edges, then at the first vertex not reached
   yet. An entry point is only where the search starts: it reverses no edge outside a cycle and goes to the rank the
   rank assignment gives it. Any other component is broken by the greedy heuristic of Eades, Lin and Smyth, which
   reverses fewer edges, but knows no start. Parameter ``cycleBreaking`` chooses one of them for every component:
   :attr:`~pyTooling.Graph.Layout.Layered.CycleBreaking.DepthFirst` or
   :attr:`~pyTooling.Graph.Layout.Layered.CycleBreaking.Greedy`, which ignores the entry points. A directed acyclic
   graph keeps all its edges. A reversed edge is still drawn from its source to its destination, against the direction
   of the ranks (:attr:`~pyTooling.Graph.Layout.EdgeRoute.IsReversed`); with ``feedbackEdges=True``, it runs beside all
   ranks, see :ref:`STRUCT/Graph/Layout/FeedbackEdges`.
2. **Rank assignment:** by default, the ranks, for which the edges span as few ranks as possible in total (network
   simplex of Gansner, Koutsofios, North and Vo); a vertex with as many inbound as outbound edges then goes to a rank
   with fewer vertices. Parameter ``ranking`` chooses :attr:`~pyTooling.Graph.Layout.Layered.Ranking.LongestPath`
   instead: a vertex goes into the rank after its deepest predecessor, then moves between its predecessors and
   successors, while that shortens its edges in total. With parameter ``exitPointRanking`` set to
   :attr:`~pyTooling.Graph.Layout.Layered.ExitPointRanking.Last`, the graph's
   :ref:`exit points <STRUCT/Graph/EntryPoints>` without outbound edges after the cycle breaking go to the last rank,
   like Graphviz' ``rank=sink``; an exit point with outbound edges keeps its rank.
3. **Long edges:** an edge spanning several ranks passes each rank between its ends at a point of its own. An edge with
   a label passes the middle rank, or the rank next to its source, at a point as wide as the label, see
   :ref:`STRUCT/Graph/Layout/EdgeLabels`.
4. **Crossing reduction:** the ranks are sorted by the mean position of the neighbours' ports, sweeping down and up,
   and neighbours are swapped, while that reduces the crossings. The order with the fewest crossings wins. A port's
   position is its vertex' position plus the port's rank among the vertex' ports, in the order, in which their lines
   meet the channel (Schulze, Spoenemann and von Hanxleden); ports, whose order the layout chooses, share a rank. So
   the edges of a block diagram's pins are sorted by the pins' order, and edges at different pins of one vertex can
   cross. With ``modelOrder=True``, the graph's order of the vertices and edges decides between orders with equally many
   crossings, see :ref:`STRUCT/Graph/Layout/ModelOrder`.
5. **Ports:** each end of an edge gets a connection point on a side of its box, see :ref:`STRUCT/Graph/Layout/Ports`.
6. **Coordinate assignment:** by default, the coordinates, for which the edges' horizontal extents, weighted by kind,
   are the smallest in total (network simplex of Gansner et al.); an edge between two points of a long edge weighs
   most, so long edges run straight. Parameter ``nodePlacement`` chooses
   :attr:`~pyTooling.Graph.Layout.Layered.NodePlacement.BrandesKoepf` (vertices aligned with median neighbours into
   straight blocks, compacted and balanced) or
   :attr:`~pyTooling.Graph.Layout.Layered.NodePlacement.BrandesKoepfCompacted` (the same, narrowed to at most 1.5 times
   the widest rank by cutting the blocks on the widest paths) instead. All measure an edge between its ports, so an edge
   between two vertices above each other runs straight.
7. **Edge routes:** by default, orthogonal routes (Sander): between two ranks, an edge runs vertically from its upper
   end into the channel, horizontally on a track, and vertically into its lower end. Horizontal lines, which overlap,
   get different tracks, ordered so that they cross few vertical lines; a channel is as high as its tracks need (``2 *
   channelMargin`` for one track). Where an edge enters a box from a channel, the channel reserves the room of an
   arrowhead (``arrowLength``) in addition, so the nearest track stays clear of the arrowhead; a
   reversed edge enters its box from the channel's other side. Two edges or buses, whose ends mirror each other in a
   channel, overlap in either order: one of them gets a dogleg, a vertical line, on which it changes its track. A long
   edge runs vertically through each rank it passes.
   :attr:`~pyTooling.Graph.Layout.Layered.EdgeRouting.Polyline` draws straight lines between the ranks instead.

The settings are given once, as keyword parameters: the :class:`~pyTooling.Graph.Layout.LayoutDirection`
(``TopToBottom``, ``BottomToTop``, ``LeftToRight``, ``RightToLeft``), the
:class:`~pyTooling.Graph.Layout.Layered.CycleBreaking`, :class:`~pyTooling.Graph.Layout.Layered.Ranking`,
:class:`~pyTooling.Graph.Layout.Layered.NodePlacement` and :class:`~pyTooling.Graph.Layout.Layered.EdgeRouting`, the
font and padding sizing the boxes, the spacings between boxes, ranks, long edges, tracks and ports, the distance of an
edge's label from its route, the channel margin (distance of the outer tracks from the ranks) and components, the room
of an arrowhead, the number of crossing reduction sweeps, whether the graph's order breaks their ties, and whether
feedback edges run beside the ranks.

* A vertex is labelled with its value, its ID or an empty text, unless parameter ``label`` gives a function returning
  the text, e.g. ``label=lambda vertex: vertex.ID``. A label may have several lines.
* A box is as wide as the label's longest line times the font's
  :attr:`~pyTooling.Cartesian2D.Drawing.Font.CharacterWidth` and size, plus the padding on both sides; parameter
  ``size`` gives a minimum size, see :ref:`STRUCT/Graph/Layout/Sizes`, and port labels grow it, see
  :ref:`STRUCT/Graph/Layout/PortLabels`. A :class:`~pyTooling.Graph.Layout.Layered.BoxStyle` with a header row puts
  the label in a header row instead of the box' center, for every box by parameter ``defaultBoxStyle`` or per vertex
  by parameter ``boxStyle``, see :ref:`STRUCT/Graph/Layout/HeaderRows`.
* An edge has a label, if parameter ``edgeLabel`` gives a function returning the text, e.g.
  ``edgeLabel=lambda edge: edge.Value``; parameter ``edgeLabelPosition`` places it in the middle of its edge or at its
  start, next to the source; see :ref:`STRUCT/Graph/Layout/EdgeLabels`.
* Vertices without a path between them (components) are laid out on their own and placed side by side.
* A self-loop is drawn as a loop beside its vertex, by default on the side facing the end of the rank (``TopToBottom``:
  east), or at its requested port, see :ref:`STRUCT/Graph/Layout/Ports`. Several edges between the same vertices are
  drawn side by side.
* With ``mergeEdges=True``, edges sharing a port form a bus: they share the line from the port to the track and the
  track; the points, where a route branches off, are its :attr:`~pyTooling.Graph.Layout.EdgeRoute.Junctions`. A bus
  with a dogleg has its part from the port on one track and its branches on the other; its junctions move to the
  dogleg. Parallel edges are merged into one route.
* The same graph gives the same layout: every decision follows the order of the graph's vertices and edges.


.. _STRUCT/Graph/Layout/Sizes:

Box Sizes
*********

A state machine's initial pseudo-state is a small dot, a block diagram's blocks share one size: parameter ``size`` gives
a function, which returns the minimum size of a vertex' box as a :class:`~pyTooling.Cartesian2D.Size2D`, its width and
height on the screen in every :class:`~pyTooling.Graph.Layout.LayoutDirection`, or ``None`` for a box sized by its
label.

.. code-block:: python

   from pyTooling.Cartesian2D import Size2D

   layout = LayeredLayout(
     label=lambda vertex: "" if vertex is initial else vertex.ID,
     size=lambda vertex: Size2D(18, 18) if vertex is initial else Size2D(80, 30)
   ).Compute(graph)

* The size is a minimum: a longer label, its text size plus the padding on each side, grows the box. An empty label
  keeps one line's height plus the padding, as in a box without a size: a size of 12 by 12 gives a 12 by 18 box with
  the default font and padding, a pseudo-state's dot needs a size of at least 18 by 18.
* Ports, which need more room than ``portSpacing`` between two of them, and port labels grow a box with a size, too.
* A self-loop's label grows a box across the ranks, as without a size.
* A group's vertex (see :ref:`STRUCT/Graph/Layout/GroupVertices`) has the group's box, as large as its content: the
  size doesn't apply to it.
* :meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout.Compute` raises :exc:`TypeError`, if the size function returns
  neither ``None`` nor a :class:`~pyTooling.Cartesian2D.Size2D`, and :exc:`ValueError` for a negative width or height.

.. pytooling:canvas::
   :caption: A UART receiver: the initial pseudo-state is an 18 by 18 box drawn as a dot (``_VertexCorner()``).

   from pyTooling.Cartesian2D          import Size2D, ArcCorner
   from pyTooling.Graph                import Graph, Vertex
   from pyTooling.Graph.Layout.Layered import LayeredLayout
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   class StateBuilder(CanvasBuilder):
     def _VertexFill(self, placement):
       return Fill(CurrentColor()) if placement.Vertex.ID == "initial" else super()._VertexFill(placement)

     def _VertexCorner(self, placement):
       return ArcCorner(9) if placement.Vertex.ID == "initial" else super()._VertexCorner(placement)

   graph =  Graph()
   states = {name: Vertex(vertexID=name, graph=graph) for name in ("initial", "Idle", "Start", "Data", "Stop")}
   for source, destination, event in (("initial", "Idle", None), ("Idle", "Start", "rx = '0'"),
                                      ("Start", "Data", "tick"), ("Data", "Data", "bit < 7"),
                                      ("Data", "Stop", "bit = 7"), ("Stop", "Idle", "rx = '1'")):
     states[source].EdgeToVertex(states[destination], edgeValue=event)

   graph.EntryPoints = [states["initial"]]
   layout = LayeredLayout(
     label=lambda vertex: "" if vertex.ID == "initial" else vertex.ID,
     size=lambda vertex: Size2D(18, 18) if vertex.ID == "initial" else None,
     edgeLabel=lambda edge: edge.Value
   ).Compute(graph)
   canvas = StateBuilder(
     vertexStroke=Stroke(1, CurrentColor()),
     labelFill=Fill(CurrentColor()),
     edgeStroke=Stroke(1, CurrentColor()),
     vertexCorner=ArcCorner(6),
     edgeCorner=ArcCorner(8)
   ).Build(layout)


.. _STRUCT/Graph/Layout/Ports:

Ports
*****

An edge leaves or enters a box at a port on one of the box' sides, perpendicular to that side. Each end of an edge gets
its port in one of three ways; the first one giving a port wins:

1. **Named port:** parameter ``ports`` gives a function, which returns the named ports of a vertex - a mapping of names
   to :class:`~pyTooling.Graph.Layout.Port`, like the pins of a symbol - or ``None``. Parameter ``edgePort`` gives a
   function, which returns the name of the port an edge's end uses at a vertex, or ``None``. A name, which isn't a
   named port of the vertex, raises a :exc:`~pyTooling.Graph.Layout.LayoutError`.
2. **Requested port:** parameter ``port`` gives a function, which returns the :class:`~pyTooling.Graph.Layout.Port` of
   an edge's end at a vertex, or ``None``.
3. **Layout's choice:** an edge leaves its source on the side facing the later ranks and enters its destination on the
   side facing the earlier ranks (``TopToBottom``: south and north); a reversed edge leaves on the side facing its
   destination.

A port fixes its :class:`~pyTooling.Graph.Layout.PortSide`, and optionally its order among the ports of the side, or
its offset from the side's first corner (in a box with a header row, from the separator on the west and east side, see
:ref:`STRUCT/Graph/Layout/HeaderRows`). The side's first corner is the left or the upper one on the screen, in every
direction. The ports of a side are spread evenly, sorted by their order or by the position of their other end, its port
included, and a box grows, if its ports need more room than ``portSpacing`` between two of them. Ports with an offset
divide their side into gaps: each other port in turn goes into the gap, in which it keeps the largest distance to its
neighbours. An offset beyond the side grows the box, up to the port's room behind it: ``portSpacing``, or half the
port's label plus the padding, whichever is larger. An offset on the side grows the box only, if half the port's label
plus the padding doesn't fit between the port and the last corner, and only as far as the label needs. A port on a side
facing along the rank, or on the side facing away from the edge's other end, is connected through a lane beside the box.
Ports, whose order the layout chooses, are sorted, so that their lines don't cross beside the box; their lines lead
around the box on the side of their other ends. Ports of a given order or offset keep it, even if their lines cross; the
lines leading around the box from their side take the way with the fewest crossings, then the shortest one. The
innermost lane, like the innermost self-loop, is at least an arrowhead's length (``arrowLength``) away from the box.
Parameter ``portMarkerLength`` reserves room around each box for the markers a drawing places outside at the ports, like
the circle of an inverted output: each edge crosses it in the direction of its port.

.. code-block:: python

   from pyTooling.Graph.Layout import Port, PortSide

   # a block diagram: inputs on the left, outputs on the right
   def port(vertex: Vertex, edge: Edge) -> Port:
     if vertex is edge.Source:
       return Port(PortSide.East, order=vertex["outputs"].index(edge["signal"]))

     return Port(PortSide.West, order=vertex["inputs"].index(edge["signal"]))

   layout = LayeredLayout(direction=LayoutDirection.LeftToRight, port=port).Compute(graph)

**A self-loop has one port for both ends**, as the port function gets the same vertex and edge for them. The loop is
around the port's offset, its ends are ``portSpacing`` apart; without an offset, it's around the middle of the side.
Self-loops at the same port are nested, those at different offsets are equally far from the box, unless they overlap. A
self-loop goes to a side facing along the rank: west or east in a vertical layout, north or south in a horizontal one.
If another side is requested, it's drawn on its default side. The order of a port has no effect on a self-loop.

.. code-block:: python

   from pyTooling.Graph.Layout import Port, PortSide

   # a self-loop at the row of the box, to which it belongs
   def port(vertex: Vertex, edge: Edge) -> Nullable[Port]:
     if edge.Source is edge.Destination:
       return Port(PortSide.East, offset=edge["row"] * ROW_HEIGHT + ROW_HEIGHT / 2)

     return None

   layout = LayeredLayout(port=port).Compute(graph)

A named port is one connection point: edges naming it share it. Without merging, each of them leaves the port on its
own line to its own track, through its own lane, if the port needs one, and without junctions; their lines overlap from
the port up to where they part. With ``mergeEdges=True``, they form a bus: one line, one track and junctions. A named
port, which no edge uses, like an unconnected pin, takes room on its side, too.

.. code-block:: python

   from pyTooling.Graph.Layout import Port, PortSide

   # a register symbol: its pins are named ports, pin 'en' may stay unconnected
   pins = {
     "d":   Port(PortSide.West, order=0),
     "en":  Port(PortSide.West, order=1),
     "clk": Port(PortSide.West, order=2),
     "q":   Port(PortSide.East, order=0)
   }

   layout = LayeredLayout(
     direction=LayoutDirection.LeftToRight,
     ports=lambda vertex: pins if vertex["kind"] == "register" else None,
     edgePort=lambda vertex, edge: edge["sourcePin"] if vertex is edge.Source else edge["destinationPin"]
   ).Compute(graph)

   for name, port in layout.GetPlacement(register).Ports.items():
     print(name, port.Side, port.Position)

Each :class:`~pyTooling.Graph.Layout.EdgeRoute` reports the sides of its ports as
:attr:`~pyTooling.Graph.Layout.EdgeRoute.SourceSide` and :attr:`~pyTooling.Graph.Layout.EdgeRoute.DestinationSide`;
each :class:`~pyTooling.Graph.Layout.VertexPlacement` reports its named ports in
:attr:`~pyTooling.Graph.Layout.VertexPlacement.Ports`, a :class:`~pyTooling.Graph.Layout.PortPlacement` per name with
its side and its position, where the routes using it start or end. A route names the named ports it starts and ends at
as :attr:`~pyTooling.Graph.Layout.EdgeRoute.SourcePort` and :attr:`~pyTooling.Graph.Layout.EdgeRoute.DestinationPort`
(``None`` for an end at no named port, and for both ends of a self-loop). A route built by hand, which names a port,
starts or ends at the port's position, takes the port's side, and belongs to the layout of the port's placement.


.. _STRUCT/Graph/Layout/PortLabels:

Port Labels
***********

A block's pins are named inside the block, next to the pin: a named port carries a label
(:attr:`Port.Label <pyTooling.Graph.Layout.Port.Label>`), which the layout reserves room for, returns as
:attr:`PortPlacement.Label <pyTooling.Graph.Layout.PortPlacement.Label>` with its box
(:attr:`~pyTooling.Graph.Layout.PortPlacement.LabelBoundingBox`), and
:class:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder` writes into that box.

.. code-block:: python

   from pyTooling.Graph.Layout import Port, PortSide

   pins = {
     "a": Port(PortSide.West, order=0, label="a"),
     "b": Port(PortSide.West, order=1, label="b"),
     "s": Port(PortSide.East, order=0, label="sum")
   }

   layout = LayeredLayout(
     direction=LayoutDirection.LeftToRight,
     ports=lambda vertex: pins if vertex["kind"] == "adder" else None,
     edgePort=lambda vertex, edge: edge["sourcePin"] if vertex is edge.Source else edge["destinationPin"]
   ).Compute(graph)

   for name, port in layout.GetPlacement(adder).Ports.items():
     print(name, port.Label, port.LabelBoundingBox)

* A label is inside the box, ``padding`` away from the border: on the west and east side beside the port, on the north
  and south side below or above it. At an offset close to the side's last corner, the box grows as far as the label
  needs, so it stays beside the port (see :ref:`STRUCT/Graph/Layout/Ports`). At an offset close to the first corner,
  the label moves away from the port and keeps inside its side.
* The vertex' label stays centered (``BoxStyle()``, the default): the box grows by twice the longer label of the west
  and east side (and of the north and south side) plus the padding, so the vertex' label is between the labels
  of opposite sides. A box is at least as tall as a label on its west or east side, and as wide as a label on its north
  or south side, plus the padding. A label in a header row needs less room, see :ref:`STRUCT/Graph/Layout/HeaderRows`.
* Several labels on a side are one line high each; a side holds them without overlap, if ``portSpacing`` isn't smaller
  than the font's size.
* A group's vertex (see :ref:`STRUCT/Graph/Layout/GroupVertices`) writes its ports' labels inside the frame; the group's
  content keeps ``groupPadding`` from them. Its header holds the vertex' label: a label of a north port raises a
  :exc:`~pyTooling.Graph.Layout.LayoutError`; place such a port on another side, or return it without a label.
* Only a named port has a label: a port with a label, which the port function returns, raises a
  :exc:`~pyTooling.Graph.Layout.LayoutError`. A border port is labelled like the vertex left out (see
  :ref:`STRUCT/Graph/Layout/BorderPorts`).

.. pytooling:canvas::
   :caption: An accumulator: blocks with pin labels; ``x``, ``coef`` and ``y`` are left out and drawn as border ports.

   from pyTooling.Cartesian2D          import ArcCorner
   from pyTooling.Graph                import Graph, Vertex
   from pyTooling.Graph.Layout         import LayoutDirection, Port, PortSide
   from pyTooling.Graph.Layout.Layered import LayeredLayout
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   graph =  Graph()
   blocks = {}
   pins =   {}
   for name, inputs, outputs in (("add", ("a", "b"), ("s", )), ("reg", ("d", "clk"), ("q", )),
                                 ("clkgen", (), ("clk", )), ("mul", ("a", "b"), ("p", )),
                                 ("saturate", ("v", ), ("y", ))):
     blocks[name] = Vertex(vertexID=name, graph=graph)
     ports =        {pin: Port(PortSide.West, order=order, label=pin) for order, pin in enumerate(inputs)}
     ports.update({pin: Port(PortSide.East, order=order, label=pin) for order, pin in enumerate(outputs)})
     pins[blocks[name]] = ports

   vertices = blocks | {name: Vertex(vertexID=name, graph=graph) for name in ("x", "coef", "y")}
   for source, sourcePin, destination, destinationPin in (
     ("x", None, "add", "a"), ("add", "s", "reg", "d"), ("clkgen", "clk", "reg", "clk"), ("reg", "q", "saturate", "v"),
     ("reg", "q", "mul", "a"), ("coef", None, "mul", "b"), ("mul", "p", "add", "b"), ("saturate", "y", "y", None)
   ):
     vertices[source].EdgeToVertex(vertices[destination], keyValuePairs={"pins": (sourcePin, destinationPin)})

   layout = LayeredLayout(
     direction=LayoutDirection.LeftToRight,
     label=lambda vertex: vertex.ID,
     ports=lambda vertex: pins.get(vertex),
     edgePort=lambda vertex, edge: edge["pins"][0] if vertex is edge.Source else edge["pins"][1],
     mergeEdges=True,
     borderPorts=True
   ).Compute(graph, blocks.values())
   canvas = CanvasBuilder(
     vertexStroke=Stroke(1, CurrentColor()),
     labelFill=Fill(CurrentColor()),
     edgeStroke=Stroke(1, CurrentColor()),
     frameStroke=Stroke(1, CurrentColor()),
     vertexCorner=ArcCorner(4)
   ).Build(layout)


.. _STRUCT/Graph/Layout/HeaderRows:

Header Rows
***********

A block diagram names a block above its pins: in a box with a header row
(:class:`BoxStyle(header=True) <pyTooling.Graph.Layout.Layered.BoxStyle>`), the vertex' label is in a header row at the
box' top, a separator closes it, and the ports of the box' west and east side are below the separator, so the labels of
the west and east side share the room below it. Parameter ``defaultBoxStyle`` gives the style of every box (default:
``BoxStyle()``, the label centered); parameter ``boxStyle`` gives a function returning a vertex' style, or ``None`` for
the default style, e.g. blocks with header rows beside terminals with centered labels.

.. code-block:: python

   from pyTooling.Graph.Layout.Layered import BoxStyle, LayeredLayout

   layout = LayeredLayout(
     direction=LayoutDirection.LeftToRight,
     boxStyle=lambda vertex: BoxStyle(header=True) if vertex in pins else None,
     ports=lambda vertex: pins.get(vertex),
     edgePort=lambda vertex, edge: edge["pins"][0] if vertex is edge.Source else edge["pins"][1]
   ).Compute(graph)

   print(layout.GetPlacement(adder).Header)       # 18.0: the separator's distance below the box' top
   print(layout.GetPlacement(terminal).Header)    # None: the label is centered

* The header row is as high as the label plus the padding above and below it:
  :attr:`VertexPlacement.Header <pyTooling.Graph.Layout.VertexPlacement.Header>` is the separator's distance below the
  box' top, on the screen in every :class:`~pyTooling.Graph.Layout.LayoutDirection`.
* A box is as wide as its label plus the padding on both sides, or as the longest label of the west side plus the
  longest label of the east side plus the padding beside and between them, whichever is wider, and at least as wide as
  a label on its north or south side plus the padding.
* Below the separator, a box is one line plus the padding high, or as high as a label on its west or east side plus the
  padding, plus the room of the labels on its north and south side; ports, which need more room than ``portSpacing``
  between two of them, grow the box, the header row keeps its height.
* The layout spreads the ports of the box' west and east side below the separator. The offset of a port on the west or
  east side (:attr:`Port.Offset <pyTooling.Graph.Layout.Port.Offset>`) counts from the separator, so a block's pin
  offsets don't depend on the font's size; an offset beyond the side grows the box, up to the port's room behind it (see
  :ref:`STRUCT/Graph/Layout/Ports`). :attr:`PortPlacement.Position
  <pyTooling.Graph.Layout.PortPlacement.Position>` is the position on the box. The ports of the north side are on the
  box' top border, their offsets count from the left corner, their labels are below the separator.
* A size (see :ref:`STRUCT/Graph/Layout/Sizes`) grows the box below the header row.
* A group's vertex keeps its label in the group's header (see :ref:`STRUCT/Graph/Layout/GroupVertices`), and its
  placement has no header row.

.. code-block:: python

   pins =   {
     "d":   Port(PortSide.West, offset=10, label="d"),
     "en":  Port(PortSide.West, offset=30, label="en"),
     "clk": Port(PortSide.West, offset=50, label="clk"),
     "q":   Port(PortSide.East, offset=10, label="q")
   }
   layout = LayeredLayout(ports=lambda vertex: pins, defaultBoxStyle=BoxStyle(header=True)).Compute(graph)

   placement = layout.GetPlacement(register)
   separator = placement.BoundingBox.MinY + placement.Header
   for name, port in placement.Ports.items():
     print(name, port.Position.Y - separator)     # d 10.0, en 30.0, clk 50.0, q 10.0 - with any font size

.. pytooling:canvas::
   :caption: The accumulator: its blocks with header rows, ``x``, ``coef`` and ``y`` centered (``boxStyle`` function).

   from pyTooling.Cartesian2D          import ArcCorner
   from pyTooling.Graph                import Graph, Vertex
   from pyTooling.Graph.Layout         import LayoutDirection, Port, PortSide
   from pyTooling.Graph.Layout.Layered import BoxStyle, LayeredLayout
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   graph =  Graph()
   blocks = {}
   pins =   {}
   for name, inputs, outputs in (("add", ("a", "b"), ("s", )), ("reg", ("d", "clk"), ("q", )),
                                 ("clkgen", (), ("clk", )), ("mul", ("a", "b"), ("p", )),
                                 ("saturate", ("v", ), ("y", ))):
     blocks[name] = Vertex(vertexID=name, graph=graph)
     ports =        {pin: Port(PortSide.West, order=order, label=pin) for order, pin in enumerate(inputs)}
     ports.update({pin: Port(PortSide.East, order=order, label=pin) for order, pin in enumerate(outputs)})
     pins[blocks[name]] = ports

   vertices = blocks | {name: Vertex(vertexID=name, graph=graph) for name in ("x", "coef", "y")}
   for source, sourcePin, destination, destinationPin in (
     ("x", None, "add", "a"), ("add", "s", "reg", "d"), ("clkgen", "clk", "reg", "clk"), ("reg", "q", "saturate", "v"),
     ("reg", "q", "mul", "a"), ("coef", None, "mul", "b"), ("mul", "p", "add", "b"), ("saturate", "y", "y", None)
   ):
     vertices[source].EdgeToVertex(vertices[destination], keyValuePairs={"pins": (sourcePin, destinationPin)})

   layout = LayeredLayout(
     direction=LayoutDirection.LeftToRight,
     boxStyle=lambda vertex: BoxStyle(header=True) if vertex in pins else None,
     label=lambda vertex: vertex.ID,
     ports=lambda vertex: pins.get(vertex),
     edgePort=lambda vertex, edge: edge["pins"][0] if vertex is edge.Source else edge["pins"][1],
     mergeEdges=True
   ).Compute(graph)
   canvas = CanvasBuilder(
     vertexStroke=Stroke(1, CurrentColor()),
     labelFill=Fill(CurrentColor()),
     edgeStroke=Stroke(1, CurrentColor()),
     frameStroke=Stroke(1, CurrentColor()),
     vertexCorner=ArcCorner(4)
   ).Build(layout)


.. _STRUCT/Graph/Layout/Symbols:

Symbols
*******

A schematic symbol has a size of its own, pins at fixed positions and an outline, which is no box. The layout needs its
size and its ports only: a vertex' value - here a ``Symbol`` - offers both, and the functions of parameters ``size``,
``ports`` and ``edgePort`` hand them to the layout. The layout calls these functions only, so the class and its methods
``LayoutSize()`` and ``LayoutPorts()`` are the application's own.

.. code-block:: python

   from pyTooling.Cartesian2D  import Size2D
   from pyTooling.Graph.Layout import Port, PortSide

   class Symbol:
     def __init__(self, width, height, pins):
       self.Width =  width
       self.Height = height
       self.Pins =   pins                        # name -> (side, offset)

     def LayoutSize(self) -> Size2D:
       return Size2D(self.Width, self.Height)

     def LayoutPorts(self) -> dict[str, Port]:
       return {name: Port(side, offset=offset) for name, (side, offset) in self.Pins.items()}

   def size(vertex):
     return vertex.Value.LayoutSize() if isinstance(vertex.Value, Symbol) else None

   def ports(vertex):
     return vertex.Value.LayoutPorts() if isinstance(vertex.Value, Symbol) else None

   def edgePort(vertex, edge):
     return edge.get("sourcePort" if vertex is edge.Source else "destinationPort")

   layout = LayeredLayout(label=lambda vertex: vertex.ID, size=size, ports=ports, edgePort=edgePort).Compute(graph)

* ``None`` from the size, ports or edge port function keeps the layout's default, so symbols and labelled boxes share a
  graph. The label function always returns a text: an empty one for a symbol writing its own texts. Without a label
  function, a vertex is labelled with its value's text, here the symbol's.
* Ports with offsets are at their offsets in every :class:`~pyTooling.Graph.Layout.LayoutDirection`, also closer to each
  other than ``portSpacing``. A symbol isn't turned with the direction.
* The box is exactly as large as the symbol, if each offset is on its side, the vertex' label plus the padding fits into
  the size (8 by 18 for an empty label with the default font and padding), and no port has a label. A label at a
  self-loop can grow the box, see :ref:`STRUCT/Graph/Layout/Sizes`.
* A pin at a slanted or curved outline has its port on the box; the symbol's drawing connects them by a line.
* A derived :class:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder` draws the outline in ``_DrawVertex()``, see
  :ref:`STRUCT/Graph/Layout/Drawing`.

.. pytooling:canvas::
   :caption: An accumulator: the adder and the register are symbols, ``x`` and ``y`` are boxes sized by their label.

   from pyTooling.Cartesian2D          import Point2D, Size2D
   from pyTooling.Cartesian2D.Drawing  import Polygon
   from pyTooling.Graph                import Graph, Vertex
   from pyTooling.Graph.Layout         import LayoutDirection, Port, PortSide
   from pyTooling.Graph.Layout.Layered import LayeredLayout
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   class Symbol:
     def __init__(self, width, height, pins, outline):
       self.Width =   width
       self.Height =  height
       self.Pins =    pins
       self.Outline = outline

     def LayoutSize(self):
       return Size2D(self.Width, self.Height)

     def LayoutPorts(self):
       return {name: Port(side, offset=offset) for name, (side, offset) in self.Pins.items()}

   class SymbolBuilder(CanvasBuilder):
     def _DrawVertex(self, placement, edgeEnds, layout, xOffset, yOffset):
       rectangle = super()._DrawVertex(placement, edgeEnds, layout, xOffset, yOffset)
       symbol =    placement.Vertex.Value
       if not isinstance(symbol, Symbol):
         return rectangle

       box = rectangle.BoundingBox
       return Polygon(
         [Point2D(box.MinX + x, box.MinY + y) for x, y in symbol.Outline],
         stroke=rectangle.Stroke,
         fill=rectangle.Fill,
         labels=rectangle._CopyLabels(),
         ports=rectangle._CopyPorts(),
         value=rectangle.Value
       )

   adder =    Symbol(
     30, 60,
     {"a": (PortSide.West, 12), "b": (PortSide.West, 48), "s": (PortSide.East, 30)},
     ((0, 0), (30, 15), (30, 45), (0, 60), (0, 36), (6, 30), (0, 24))
   )
   register = Symbol(
     40, 60,
     {"d": (PortSide.West, 15), "clk": (PortSide.West, 45), "q": (PortSide.East, 15)},
     ((0, 0), (40, 0), (40, 60), (0, 60), (0, 50), (8, 45), (0, 40))
   )

   graph =    Graph()
   vertices = {name: Vertex(vertexID=name, value=symbol, graph=graph)
               for name, symbol in (("x", None), ("+", adder), ("reg", register), ("y", None))}
   for source, sourcePort, destination, destinationPort in (
     ("x", None, "+", "a"), ("+", "s", "reg", "d"), ("reg", "q", "+", "b"), ("reg", "q", "y", None)
   ):
     vertices[source].EdgeToVertex(
       vertices[destination], keyValuePairs={"sourcePort": sourcePort, "destinationPort": destinationPort}
     )

   layout = LayeredLayout(
     direction=LayoutDirection.LeftToRight,
     label=lambda vertex: vertex.ID,
     size=lambda vertex: vertex.Value.LayoutSize() if isinstance(vertex.Value, Symbol) else None,
     ports=lambda vertex: vertex.Value.LayoutPorts() if isinstance(vertex.Value, Symbol) else None,
     edgePort=lambda vertex, edge: edge["sourcePort" if vertex is edge.Source else "destinationPort"],
     mergeEdges=True
   ).Compute(graph)
   canvas = SymbolBuilder(
     vertexStroke=Stroke(1, CurrentColor()),
     labelFill=Fill(CurrentColor()),
     edgeStroke=Stroke(1, CurrentColor())
   ).Build(layout)


.. _STRUCT/Graph/Layout/ModelOrder:

Model Order
***********

The states of a state machine, the transitions leaving a state, and the blocks of a netlist are declared in an order,
which often means something: the main path first, the error state last, the transitions by priority. This *model order*
is the order of the graph's vertices, and of the edges at a vertex. The crossing reduction starts from it, but it only
counts crossings: among orders with equally many crossings, it keeps the one it finds first. With ``modelOrder=True``,
the model order decides between them [#Domroes2022]_:

.. code-block:: python

   layout = LayeredLayout(modelOrder=True).Compute(graph)

.. pytooling:canvas::
   :caption: Default: ``Decode``'s second edge, the one to ``Execute``, is drawn last.

   from pyTooling.Graph                import Graph, Vertex
   from pyTooling.Graph.Layout.Layered import LayeredLayout
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   graph =  Graph()
   states = {name: Vertex(vertexID=name, graph=graph) for name in ("Decode", "Operand", "Execute", "Branch", "Halt")}
   for source, destination in (("Decode", "Operand"), ("Decode", "Execute"), ("Decode", "Branch"), ("Decode", "Halt"),
                               ("Operand", "Execute")):
     states[source].EdgeToVertex(states[destination])

   layout = LayeredLayout().Compute(graph)
   canvas = CanvasBuilder(
     vertexStroke=Stroke(1, CurrentColor()),
     labelFill=Fill(CurrentColor()),
     edgeStroke=Stroke(1, CurrentColor())
   ).Build(layout)

.. pytooling:canvas::
   :caption: ``modelOrder=True``: the edges leave ``Decode`` in their order, with as many crossings.

   from pyTooling.Graph                import Graph, Vertex
   from pyTooling.Graph.Layout.Layered import LayeredLayout
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   graph =  Graph()
   states = {name: Vertex(vertexID=name, graph=graph) for name in ("Decode", "Operand", "Execute", "Branch", "Halt")}
   for source, destination in (("Decode", "Operand"), ("Decode", "Execute"), ("Decode", "Branch"), ("Decode", "Halt"),
                               ("Operand", "Execute")):
     states[source].EdgeToVertex(states[destination])

   layout = LayeredLayout(modelOrder=True).Compute(graph)
   canvas = CanvasBuilder(
     vertexStroke=Stroke(1, CurrentColor()),
     labelFill=Fill(CurrentColor()),
     edgeStroke=Stroke(1, CurrentColor())
   ).Build(layout)

* The model order is only a tie-breaker: the crossing reduction never accepts a crossing for it, so vertices or edges
  stay out of order, where their order costs a crossing between neighbouring ranks.
* Two vertices in one rank are in order, if the first one is before the other one in the graph; two edges leaving a
  vertex towards the next rank, if they reach it in the order of the graph's edges. Among the orders with the fewest
  crossings, the one with the fewest pairs out of order wins. The ranks don't change: a vertex goes to the rank the rank
  assignment gives it.
* The points of long edges have no place in the model order, except for the order of the edges at their vertex.
* The crossing reduction first runs as without the model order, then as many ``sweeps`` again from the best order found,
  so it takes up to twice the time. With ``sweeps=0``, there is no tie to decide.
* With groups laid out integrated (see :ref:`STRUCT/Graph/Layout/Groups`), the model order applies to the vertices
  of a group.

.. rubric:: References

.. [#Domroes2022] S. Domrös, R. von Hanxleden: *Preserving Order during Crossing Minimization in Sugiyama Layouts*.
   International Conference on Information Visualization Theory and Applications (IVAPP), 2022, pp. 156-163,
   :doi:`10.5220/0010833800003124`.


.. _STRUCT/Graph/Layout/FeedbackEdges:

Feedback Edges
**************

A state machine returns: from its last state to the first one, from a check back to a retry. Such an edge closes a
cycle, so it points against the direction of the ranks, and by default, it finds its way between the boxes and among the
other edges, whose ports it shares a side with. With ``feedbackEdges=True``, the edges closing a cycle have a side of
their own: each one leaves its box there, runs beside all ranks and enters its destination from there - on the east side
of a vertical layout, on the south side of a horizontal one, where self-loops are drawn, too.

.. code-block:: python

   layout = LayeredLayout(direction=LayoutDirection.LeftToRight, feedbackEdges=True).Compute(graph)

.. pytooling:canvas::
   :caption: An SPI master, default: the edges back enter their states beside the edges leaving these states.

   from pyTooling.Cartesian2D          import ArcCorner
   from pyTooling.Graph                import Graph, Vertex
   from pyTooling.Graph.Layout         import LayoutDirection
   from pyTooling.Graph.Layout.Layered import LayeredLayout
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   graph =  Graph()
   states = {name: Vertex(vertexID=name, graph=graph) for name in ("Idle", "Select", "Shift", "Sample", "Hold", "Done")}
   for source, destination, event in (("Idle", "Select", "start"), ("Select", "Shift", "setup"),
                                      ("Shift", "Sample", "sck"), ("Sample", "Shift", "bit > 0"),
                                      ("Sample", "Hold", "bit = 0"), ("Hold", "Select", "more"),
                                      ("Hold", "Done", "last"), ("Done", "Idle", "ack")):
     states[source].EdgeToVertex(states[destination], edgeValue=event)

   graph.EntryPoints = [states["Idle"]]
   layout = LayeredLayout(direction=LayoutDirection.LeftToRight, edgeLabel=lambda edge: edge.Value).Compute(graph)
   canvas = CanvasBuilder(
     vertexStroke=Stroke(1, CurrentColor()),
     labelFill=Fill(CurrentColor()),
     edgeStroke=Stroke(1, CurrentColor()),
     vertexCorner=ArcCorner(6)
   ).Build(layout)

.. pytooling:canvas::
   :caption: ``feedbackEdges=True``: the edges forwards run straight, the edges back run below the states.

   from pyTooling.Cartesian2D          import ArcCorner
   from pyTooling.Graph                import Graph, Vertex
   from pyTooling.Graph.Layout         import LayoutDirection
   from pyTooling.Graph.Layout.Layered import LayeredLayout
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   graph =  Graph()
   states = {name: Vertex(vertexID=name, graph=graph) for name in ("Idle", "Select", "Shift", "Sample", "Hold", "Done")}
   for source, destination, event in (("Idle", "Select", "start"), ("Select", "Shift", "setup"),
                                      ("Shift", "Sample", "sck"), ("Sample", "Shift", "bit > 0"),
                                      ("Sample", "Hold", "bit = 0"), ("Hold", "Select", "more"),
                                      ("Hold", "Done", "last"), ("Done", "Idle", "ack")):
     states[source].EdgeToVertex(states[destination], edgeValue=event)

   graph.EntryPoints = [states["Idle"]]
   layout = LayeredLayout(
     direction=LayoutDirection.LeftToRight,
     feedbackEdges=True,
     edgeLabel=lambda edge: edge.Value
   ).Compute(graph)
   canvas = CanvasBuilder(
     vertexStroke=Stroke(1, CurrentColor()),
     labelFill=Fill(CurrentColor()),
     edgeStroke=Stroke(1, CurrentColor()),
     vertexCorner=ArcCorner(6)
   ).Build(layout)

* A feedback edge is a reversed edge (:attr:`~pyTooling.Graph.Layout.EdgeRoute.IsReversed`), whose destination leads
  back to its source over edges, which aren't reversed. A directed acyclic graph has none, so its layout doesn't change.
* The shortest feedback edge, counted in ranks, runs nearest to the ranks, the longer ones around it.
* A box in the middle of its rank has other boxes or long edges between it and the feedback edges' side: the edge leaves
  or enters it on the side facing the next rank like by default, and runs to the feedback edges' side in the channel
  between the ranks. So do an edge at a box with self-loops on this side and, with ``mergeEdges=True``, the edges of
  a bus.
* A port, which the port function or a named port requests, wins (see :ref:`STRUCT/Graph/Layout/Ports`).
* The feedback edges' labels are beside their lines, away from the ranks, in the rank in the middle or, with
  :attr:`EdgeLabelPosition.Source <pyTooling.Graph.Layout.Layered.EdgeLabelPosition.Source>`, in the rank next to the
  source (see :ref:`STRUCT/Graph/Layout/EdgeLabels`). A feedback edge leaving its box on the side facing the next rank
  has its label there like any other edge.
* With groups laid out recursively (see :ref:`STRUCT/Graph/Layout/Groups`), each group has its feedback edges inside its
  frame; laid out integrated, all feedback edges run beside the frames of the ranks they pass.

Feedback edges suit a graph with a main direction and a few edges back, like the state machine of a protocol: these
edges stand out, and the edges forwards run straighter. An edge from a box in the middle of its rank crosses what is
between it and the feedback edges' side, so a graph with many edges back gets more crossings than by default.


.. _STRUCT/Graph/Layout/EdgeLabels:

Edge Labels
***********

A transition of a state machine names its event, a call graph's edge its number of calls: parameter ``edgeLabel`` gives
a function, which returns the label of an edge, or ``None`` or an empty text for an edge without label. A label may have
several lines; its box is as large as its text in the layout's font.

.. code-block:: python

   graph = Graph()
   idle =  Vertex(vertexID="Idle", graph=graph)
   check = Vertex(vertexID="Check", graph=graph)
   retry = Vertex(vertexID="Retry", graph=graph)
   idle.EdgeToVertex(check, edgeValue="start")
   check.EdgeToVertex(retry, edgeValue="busy")
   retry.EdgeToVertex(check, edgeValue="again")
   check.EdgeToVertex(check, edgeValue="wait")

   layout = LayeredLayout(edgeLabel=lambda edge: edge.Value).Compute(graph)
   for route in layout.Routes:
     for label in route.Labels:
       print(label.Label, label.BoundingBox)

The layout reserves the label's room like Graphviz' dot: an edge with a label passes the rank in the middle between its
ends at a point, which is as wide as the label, and the label's box is beside the edge's line there,
``edgeLabelSpacing`` away from it. Crossing reduction, coordinate assignment and routing treat this point like the
other points of long edges, so the label overlaps no box, no line and no other label.

An edge with a label spans at least two ranks: an edge between neighbouring ranks pushes its destination one rank
further, like the :term:`Eclipse Layout Kernel`'s label node before the rank assignment. An edge without label may still
span a single rank, so the parts of a graph without labels keep their size, and the ranks keep ``rankSpacing``.

* A label's side is selected after the crossing reduction, like the side selection ``SMART_DOWN`` of the Eclipse Layout
  Kernel: the labels next to each other in a rank form a run, the first half of a run is placed before its lines (left
  in a top-to-bottom layout, above in a left-to-right one), the second half after them, so no label is between two of
  their lines. The middle label of an odd run, and a single label, goes after its line, unless its run starts the rank
  and another node follows.
* A self-loop's label is beside its loop, inside the next loop of the vertex; the box grows across the ranks, so the
  labels fit between the loops.
* A reversed edge's label is beside its route like any other; a feedback edge's label (see
  :ref:`STRUCT/Graph/Layout/FeedbackEdges`) is on the side facing away from the ranks.
* With ``mergeEdges=True``, an edge with a label isn't merged with its parallel edges: it keeps its route and its label.
  It still shares a bus at a shared port.
* A polyline leaves or enters a box vertically up to the rank's border, where its straight line would cross a thicker
  box or a label beside it.

.. rubric:: Labels next to the source

A transition's guard and actions belong to the state it leaves. In the middle of a transition over many ranks, like the
one back to the start state, the label is far away from that state. With ``edgeLabelPosition`` set to
:attr:`EdgeLabelPosition.Source <pyTooling.Graph.Layout.Layered.EdgeLabelPosition.Source>`, the label is at the start of
its line, beside the first piece, instead of the middle rank
(:attr:`EdgeLabelPosition.Center <pyTooling.Graph.Layout.Layered.EdgeLabelPosition.Center>`, the default).

.. code-block:: python

   from pyTooling.Graph.Layout.Layered import EdgeLabelPosition, LayeredLayout

   layout = LayeredLayout(
     edgeLabelPosition=EdgeLabelPosition.Source,
     edgeLabel=lambda edge: edge.Value
   ).Compute(graph)

* The label is ``edgeLabelSpacing`` away from the box and from the line. The first line at a side of the box has its
  label before it (above it in a left-to-right layout, left of it in a top-to-bottom one), the last line after it, so
  both are outside of the lines. A single line has its label above it or right of it.
* A line between two others has its label between the lines, above it or right of it, if their distance has room for the
  label plus ``edgeLabelSpacing``, and beside an arrowhead plus half the ``arrowLength``. With the default
  ``portSpacing`` of ``10``, labels don't fit there. A larger one brings all labels to the start of their lines: from
  left to right, ``portSpacing=14`` for labels of one line in the default font, or ``18``, if edges also end at this
  side. From top to bottom, ports would have to be as far apart as the labels are long. The label itself moves no port.
* The boxes and their ports are the same as without labels. The room is reserved around the box: the next box or line of
  the rank keeps off the label, and the lines bend behind it. An edge needs no additional rank.
* Some labels have no place at the start of their line: at a line too near to its two neighbours, at a port shared by
  several lines (also with ``mergeEdges=True``), at a side of the box, from which a line leads around it, or if they
  would cover a line beside the box. Such a label is at the start of the rank next to the source, only the channel is
  between it and the box, and all labelled edges at this side of the box pass such a rank.
* A reversed edge's label is at the start of its line like any other. A self-loop's label is the same as for labels in
  the middle.
* With groups laid out recursively (see :ref:`STRUCT/Graph/Layout/Groups`), the label of an edge leaving a group is
  outside of the frame, next to the group's box; laid out integrated, it is inside the frame, next to the source.

.. pytooling:canvas::
   :caption: A UART receiver, ``EdgeLabelPosition.Center``: the labels of the two long edges are far from ``Stop`` and
             ``Error``.

   from pyTooling.Cartesian2D          import ArcCorner
   from pyTooling.Graph                import Graph, Vertex
   from pyTooling.Graph.Layout         import LayoutDirection
   from pyTooling.Graph.Layout.Layered import LayeredLayout
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   graph =  Graph()
   states = {name: Vertex(vertexID=name, graph=graph) for name in ("Idle", "Start", "Data", "Parity", "Stop", "Error")}
   for source, destination, event in (("Idle", "Start", "rx=0"), ("Start", "Data", "mid"),
                                      ("Start", "Idle", "rx=1 @mid"),
                                      ("Data", "Data", "bit<7"), ("Data", "Parity", "bit=7"), ("Parity", "Stop", "ok"),
                                      ("Parity", "Error", "fail"), ("Stop", "Idle", "rx=1"), ("Stop", "Error", "rx=0"),
                                      ("Error", "Idle", "rx=1")):
     states[source].EdgeToVertex(states[destination], edgeValue=event)

   graph.EntryPoints = [states["Idle"]]
   layout = LayeredLayout(direction=LayoutDirection.LeftToRight, edgeLabel=lambda edge: edge.Value).Compute(graph)
   canvas = CanvasBuilder(
     vertexStroke=Stroke(1, CurrentColor()),
     labelFill=Fill(CurrentColor()),
     edgeStroke=Stroke(1, CurrentColor()),
     vertexCorner=ArcCorner(6)
   ).Build(layout)

.. pytooling:canvas::
   :caption: The same with ``EdgeLabelPosition.Source``: each label is at the start of its transition's line.

   from pyTooling.Cartesian2D          import ArcCorner
   from pyTooling.Graph                import Graph, Vertex
   from pyTooling.Graph.Layout         import LayoutDirection
   from pyTooling.Graph.Layout.Layered import EdgeLabelPosition, LayeredLayout
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   graph =  Graph()
   states = {name: Vertex(vertexID=name, graph=graph) for name in ("Idle", "Start", "Data", "Parity", "Stop", "Error")}
   for source, destination, event in (("Idle", "Start", "rx=0"), ("Start", "Data", "mid"),
                                      ("Start", "Idle", "rx=1 @mid"),
                                      ("Data", "Data", "bit<7"), ("Data", "Parity", "bit=7"), ("Parity", "Stop", "ok"),
                                      ("Parity", "Error", "fail"), ("Stop", "Idle", "rx=1"), ("Stop", "Error", "rx=0"),
                                      ("Error", "Idle", "rx=1")):
     states[source].EdgeToVertex(states[destination], edgeValue=event)

   graph.EntryPoints = [states["Idle"]]
   layout = LayeredLayout(
     direction=LayoutDirection.LeftToRight,
     edgeLabelPosition=EdgeLabelPosition.Source,
     edgeLabel=lambda edge: edge.Value
   ).Compute(graph)
   canvas = CanvasBuilder(
     vertexStroke=Stroke(1, CurrentColor()),
     labelFill=Fill(CurrentColor()),
     edgeStroke=Stroke(1, CurrentColor()),
     vertexCorner=ArcCorner(6)
   ).Build(layout)


.. _STRUCT/Graph/Layout/Groups:

Groups
******

Parameter ``group`` gives a function, which returns the path of a vertex' group, e.g. its library, or ``None`` for a
vertex outside of groups. Names separated by slashes nest groups: ``lib_utilities/utilities_pkg`` is a group inside the
group ``lib_utilities``. Each group is drawn as a dashed frame with its name in the top left corner.

.. code-block:: python

   layout = LayeredLayout(group=lambda vertex: vertex.ID.split(".")[0]).Compute(graph)

   for group in layout.Groups:
     print(group.Path, group.Label, group.BoundingBox)

Parameter ``groupLayout`` chooses one of two methods (:class:`~pyTooling.Graph.Layout.Layered.GroupLayout`); both
return the same data model and draw the same frames.

.. rubric:: Recursive (default)

The groups are laid out recursively, from the innermost ones outwards: a group's own vertices and subgroups are laid
out on their own, then the group is one box in the layout of its enclosing group, ``groupPadding`` larger than its
content on each side, plus a line for its label, and at least as wide as its label plus ``groupPadding`` on both sides.
An edge leaving a group leaves its content's last rank (an entering
edge: enters its first rank) and crosses the group's border straight: on the enclosing level, its port on the group's
box is fixed at that position. The route is joined from the parts of each level; its
:attr:`~pyTooling.Graph.Layout.EdgeRoute.SourcePort` and :attr:`~pyTooling.Graph.Layout.EdgeRoute.DestinationPort` name
the named ports of the edge's source and destination, if any, never a port on a group's box. A layout of a group doesn't
know, where its edges go outside, so an edge between two groups may be longer than in a layout without groups.

* An edge's label is placed on the level of the innermost group holding both ends of the edge: inside that group's
  frame, or outside of every frame for an edge without such a group, beside the edge's route like without groups.
* On each level, a vertex or subgroup holding one of the graph's entry points is an entry point of the level's cycle
  breaking; with ``exitPointRanking=ExitPointRanking.Last``, one holding an exit point and without outbound edges goes
  to the level's last rank.

.. rubric:: Integrated

With ``groupLayout=GroupLayout.Integrated``, all vertices are laid out at once, like Sander's layout of compound
graphs [#Sander1996]_; the :term:`Eclipse Layout Kernel` lays out compound graphs in one run with
``org.eclipse.elk.hierarchyHandling`` set to ``INCLUDE_CHILDREN`` [#ELKHierarchy]_:

* The ranks are those of the layout without groups; a group spans the ranks from its first to its last vertex. A point
  of a long edge belongs to the innermost group holding both ends of the edge.
* The crossing reduction keeps the vertices of each group together in each rank, a subgroup as a block inside its group,
  and gives sibling groups one order in every rank, so their frames can't intertwine [#Sander1996]_. A block sorts by
  the mean position of its vertices; the order of sibling groups follows their blocks' mean positions of the previous
  sweep. Only neighbours of the same group are swapped.
* The coordinate assignment gets each frame's left and right border as two coordinates, the same in every rank the group
  spans: a vertex is ``groupPadding`` away from the borders of its frames, a vertex or frame outside of a frame keeps
  the usual spacing from its border. The network simplex places the borders together with the vertices; Brandes-Koepf's
  coordinates are moved apart afterwards, where they violate a border.
* A frame starts ``groupPadding`` plus a line for its label above its first rank and ends ``groupPadding`` below its
  last rank; the channels next to these ranks grow by this room.
* Each edge is routed once, from its source to its destination, like without groups; it crosses a frame's border where
  its route meets it, also inside a channel between two ranks of a group.
* Edge labels, entry and exit points, named ports and buses work as without groups.

.. rubric:: Which method?

.. list-table::
   :header-rows: 1
   :widths: 20 40 40

   * - Property
     - Recursive
     - Integrated
   * - Frames
     - compact: as large as the group's content
     - a rectangle over all ranks the group spans, as wide as its widest rank
   * - Edges between groups
     - leave and enter a group through its last and first rank; longer, more crossings
     - routed like edges without groups; shorter, fewer crossings and bends
   * - Edges crossing a frame
     - only at its upper and lower border, straight
     - at any border, also between two ranks of the group
   * - Run time
     - one layout per group
     - one layout; the group's frames add coordinates
   * - :ref:`Group vertices <STRUCT/Graph/Layout/GroupVertices>`
     - supported
     - not supported

Recursive suits groups with few edges between them, whose content is read on its own, e.g. libraries of a dependency
graph. Integrated suits groups, which many edges cross, e.g. a classification across the graph's structure, or nested
groups of single units.


.. rubric:: References

.. [#Sander1996] G. Sander: *Layout of compound directed graphs*. Technical Report A/03/96, Universität des Saarlandes,
   1996, :doi:`10.22028/D291-25806`.
.. [#ELKHierarchy] Eclipse Layout Kernel: option *Hierarchy Handling* (``org.eclipse.elk.hierarchyHandling``),
   `eclipse.dev/elk <https://eclipse.dev/elk/reference/options/org-eclipse-elk-hierarchyHandling.html>`__.


.. _STRUCT/Graph/Layout/GroupVertices:

Group Vertices
**************

A composite state of a UML state machine is a state and the frame around its region at once: its transitions end at the
frame's border. Parameter ``groupVertex`` gives a function, which returns ``True`` for the vertex of a group, which is
drawn as the group's frame, and ``False`` for any other vertex; the group function returns that group for the vertex,
too. The vertex gets no box of its own: its :class:`~pyTooling.Graph.Layout.VertexPlacement` has the group's box,
:attr:`GroupPlacement.Vertex <pyTooling.Graph.Layout.GroupPlacement.Vertex>` names the vertex, and the frame's label is
the vertex' label.

.. code-block:: python

   graph =   Graph()
   idle =    Vertex(vertexID="Idle", graph=graph)
   busy =    Vertex(vertexID="Busy", graph=graph)
   address = Vertex(vertexID="Busy/Address", graph=graph)
   data =    Vertex(vertexID="Busy/Data", graph=graph)
   idle.EdgeToVertex(busy, edgeValue="start = '1'")
   busy.EdgeToVertex(idle, edgeValue="done = '1'")
   address.EdgeToVertex(data)
   data.EdgeToVertex(address)

   layout = LayeredLayout(
     label=lambda vertex: vertex.ID.rsplit("/", 1)[-1],
     edgeLabel=lambda edge: edge.Value,
     group=lambda vertex: None if vertex is idle else "Busy",
     groupVertex=lambda vertex: vertex is busy
   ).Compute(graph)

   print(layout.GetGroup("Busy").Vertex is busy)                                         # True
   print(layout.GetPlacement(busy).BoundingBox == layout.GetGroup("Busy").BoundingBox)  # True

* An edge between the group's vertex and a vertex outside of the group ends at the frame from the outside, at the port
  requested for the vertex, a named port included, or chosen by the layout.
* An edge between the group's vertex and a member of the group, like a UML local transition from the composite state
  to one of its substates, ends at the frame from the inside: it starts at a point in the group's first rank and runs
  straight to the frame's side facing the first rank (an edge to the group's vertex: from the last rank to the side
  facing the last rank), like an edge crossing a group's border. On the frame's top side, it ends at the separator below
  the header instead, so it doesn't cross the vertex' label; this end of the
  :class:`~pyTooling.Graph.Layout.EdgeRoute` is inside the vertex' box. The port functions aren't called for this end.
  Its label is inside the frame. On the side, the ports chosen by the layout for the edges from outside are spread
  between these ends.
* A self-loop of the group's vertex is a loop beside the frame.
* The frame's header, a UML composite state's name compartment, holds the vertex' label, half a font size away from the
  top border and from the separator below it: :attr:`GroupPlacement.Header
  <pyTooling.Graph.Layout.GroupPlacement.Header>` is the separator's distance below the box' top. The content starts
  ``groupPadding`` below the separator. The frame is at least as wide as the label plus ``groupPadding`` on both sides,
  as any group; the size function doesn't apply to the vertex (see :ref:`STRUCT/Graph/Layout/Sizes`). A group without
  other members is a frame of the header's height plus the padding.
* The labels of the vertex' named ports are inside the frame; the content keeps ``groupPadding`` from them (see
  :ref:`STRUCT/Graph/Layout/PortLabels`). A north port has no label: the header holds the vertex' label.
* On the enclosing level, the group is an entry or exit point, if its vertex is one.
* Group vertices use the recursive group layout: ``groupVertex`` with :attr:`GroupLayout.Integrated
  <pyTooling.Graph.Layout.Layered.GroupLayout.Integrated>`, or without ``group``, raises :exc:`ValueError`.
* :meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout.Compute` raises :exc:`TypeError`, if the group vertex function
  returns no :class:`bool`, and :exc:`~pyTooling.Graph.Layout.LayoutError`, if it returns ``True`` for a vertex outside
  of groups or for two vertices of one group.


.. _STRUCT/Graph/Layout/Compound:

Compound Vertices
*****************

A compound vertex holds subgraphs, which are laid out inside its box: a composite state its regions, a hierarchical
block its inner blocks. Parameter ``children`` gives a function, which returns the :class:`~pyTooling.Graph.Subgraph`
objects of a compound vertex in their order, or ``None`` for any other vertex. A vertex in a subgraph may be a compound
vertex, too. Edges connect the vertices of one subgraph, :class:`links <pyTooling.Graph.Link>` the vertices of different
ones.

.. code-block:: python

   graph =       Graph()
   control =     Subgraph(graph, name="control")
   link =        Subgraph(graph, name="link")
   powerOff =    Vertex(vertexID="PowerOff", graph=graph)
   operational = Vertex(vertexID="Operational", graph=graph)
   error =       Vertex(vertexID="Error", graph=graph)
   idle =        Vertex(vertexID="Idle", subgraph=control)
   transfer =    Vertex(vertexID="Transfer", subgraph=control)
   linkDown =    Vertex(vertexID="LinkDown", subgraph=link)
   linkUp =      Vertex(vertexID="LinkUp", subgraph=link)
   powerOff.EdgeToVertex(operational, edgeValue="power on")
   operational.EdgeToVertex(powerOff, edgeValue="reset")
   idle.EdgeToVertex(transfer, edgeValue="start")
   transfer.EdgeToVertex(idle, edgeValue="done")
   linkDown.EdgeToVertex(linkUp, edgeValue="trained")
   fatal = error.LinkFromVertex(transfer, linkValue="fatal")

   layout = LayeredLayout(
     edgeLabel=lambda edge: edge.Value,
     children=lambda vertex: (control, link) if vertex is operational else None
   ).Compute(graph)

   placement = layout.GetPlacement(operational)
   print(placement.IsCompound)                              # True
   for region in placement.Regions:
     print(region.Graph.Name, region.BoundingBox)
     for inner in region.Layout.Placements:
       print("  ", inner.Label, inner.BoundingBox)

   print(layout.GetRoute(fatal).Points)

.. pytooling:canvas::
   :caption: A DMA controller: the composite state ``Operational`` with two regions. ``fatal`` leaves it from inside.

   from pyTooling.Graph                import Graph, Subgraph, Vertex
   from pyTooling.Graph.Layout         import LayoutDirection
   from pyTooling.Graph.Layout.Layered import LayeredLayout
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   graph =   Graph()
   control = Subgraph(graph, name="control")
   link =    Subgraph(graph, name="link")
   states =  {name: Vertex(vertexID=name, graph=graph) for name in ("PowerOff", "Operational", "Error")}
   states.update({name: Vertex(vertexID=name, subgraph=control) for name in ("Idle", "Fetch", "Transfer")})
   states.update({name: Vertex(vertexID=name, subgraph=link) for name in ("LinkDown", "LinkUp")})
   for source, destination, event in (
     ("PowerOff", "Operational", "power on"), ("Operational", "PowerOff", "reset"), ("Error", "PowerOff", "clear"),
     ("Idle", "Fetch", "start"), ("Fetch", "Transfer", "valid"), ("Transfer", "Idle", "done"),
     ("Transfer", "Transfer", "burst"), ("LinkDown", "LinkUp", "trained"), ("LinkUp", "LinkDown", "loss")
   ):
     states[source].EdgeToVertex(states[destination], edgeValue=event)

   states["Error"].LinkFromVertex(states["Transfer"], linkValue="fatal")
   graph.EntryPoints =   (states["PowerOff"], )
   control.EntryPoints = (states["Idle"], )
   link.EntryPoints =    (states["LinkDown"], )

   layout = LayeredLayout(
     direction=LayoutDirection.LeftToRight,
     edgeLabel=lambda edge: edge.Value,
     children=lambda vertex: (control, link) if vertex is states["Operational"] else None
   ).Compute(graph)
   canvas = CanvasBuilder(
     vertexStroke=Stroke(1, CurrentColor()),
     labelFill=Fill(CurrentColor()),
     edgeStroke=Stroke(1, CurrentColor()),
     vertexCorner=ArcCorner(6),
     edgeCorner=ArcCorner(5)
   ).Build(layout)

* The layout runs bottom-up: each region is laid out on its own, then the compound vertex is one box in the layout of
  its graph, like any other vertex. Edges end at it, it has named ports, a self-loop, and a size (see
  :ref:`STRUCT/Graph/Layout/Sizes`), if the size function returns a larger one.
* The box has a header row with the vertex' label at the left, whatever its box style is; without label, there is no
  header row. The regions fill the box below it. Each region's content keeps ``regionPadding`` (default: ``16``) from
  the region's border, and the padding from the labels of the vertex' ports.
* The regions follow each other along the ranks: below each other for
  :attr:`~pyTooling.Graph.Layout.LayoutDirection.LeftToRight` and
  :attr:`~pyTooling.Graph.Layout.LayoutDirection.RightToLeft`, side by side for
  :attr:`~pyTooling.Graph.Layout.LayoutDirection.TopToBottom` and
  :attr:`~pyTooling.Graph.Layout.LayoutDirection.BottomToTop`. So the first and the last rank of each region face the
  border of the box.
* :attr:`VertexPlacement.Regions <pyTooling.Graph.Layout.VertexPlacement.Regions>` holds a
  :class:`~pyTooling.Graph.Layout.RegionPlacement` per subgraph with its box and its
  :attr:`~pyTooling.Graph.Layout.RegionPlacement.Layout`: a :class:`~pyTooling.Graph.Layout.GraphLayout` with the
  placements and routes of the subgraph, in the coordinates of the outermost layout. The outermost layout lists the
  vertices of its own graph only.
* The entry and exit points of a subgraph are those of its region.

Links
=====

The route of a link is in the innermost layout, which places both of its ends, directly or in regions, e.g. in the
outermost layout for ``fatal``. The functions for edge labels and ports are called with links, too.

* A link leaves a region from its last rank and enters a region at its first rank. It crosses the border of the compound
  vertex straight, like an edge crossing the border of a group (see :ref:`STRUCT/Graph/Layout/Groups`), and continues in
  the enclosing layout from there. A region doesn't know, where its links go outside, so a link against the direction of
  the ranks leads around the compound vertex.
* A link between a compound vertex and a vertex inside ends at the box from the inside: a link from the compound vertex
  starts at the side facing the first rank, a link to it ends at the side facing the last rank. On the box' top side, it
  ends at the separator below the header row, if it ends at no named port.
* A link's label is placed in the layout, which holds its route; the label of a link between a compound vertex and a
  vertex inside is in the region.
* A link between two regions of one compound vertex, and a link to a vertex left out (see
  :ref:`STRUCT/Graph/Layout/Portion`), isn't routed, but listed in the outermost layout's
  :attr:`~pyTooling.Graph.Layout.GraphLayout.OmittedEdges`.

Hierarchical Ports
==================

A named port of a compound vertex is a hierarchical port (:attr:`PortPlacement.IsHierarchical
<pyTooling.Graph.Layout.PortPlacement.IsHierarchical>`): a link between the compound vertex and a vertex in a region,
for which the edge port function returns the port, continues from it into the box. So the pin of a hierarchical block is
connected to the edges outside and to the inner blocks.

.. code-block:: python

   counter =      Vertex(vertexID="counter", graph=graph)
   architecture = Subgraph(graph, name="rtl")
   register =     Vertex(vertexID="register", subgraph=architecture)
   clockGenerator.EdgeToVertex(counter, keyValuePairs={"pins": ("clk", "clk")})
   link = counter.LinkToVertex(register, keyValuePairs={"pins": ("clk", "clk")})

   layout = LayeredLayout(
     direction=LayoutDirection.LeftToRight,
     children=lambda vertex: (architecture, ) if vertex is counter else None,
     ports=lambda vertex: {"clk": Port(PortSide.East if vertex is clockGenerator else PortSide.West, label="clk")},
     edgePort=lambda vertex, edge: edge["pins"][0 if vertex is edge.Source else 1]
   ).Compute(graph)

   port = layout.GetPlacement(counter).Ports["clk"]
   print(port.IsHierarchical, port.Side, port.InnerSide)    # True PortSide.West PortSide.East
   print(layout.GetRoute(link).SourcePort is port)          # True

.. pytooling:canvas::
   :caption: A UART receiver: ``receiver`` is a hierarchical block, whose pins are connected to its inner blocks.

   from pyTooling.Graph                import Graph, Subgraph, Vertex
   from pyTooling.Graph.Layout         import LayoutDirection, Port, PortSide
   from pyTooling.Graph.Layout.Layered import BoxStyle, LayeredLayout
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   graph =  Graph()
   rtl =    Subgraph(graph, name="rtl")
   blocks = {name: Vertex(vertexID=name, graph=graph) for name in ("rx", "clk", "rst", "sync", "receiver", "fifo")}
   blocks.update({name: Vertex(vertexID=name, subgraph=rtl) for name in ("baud_gen", "rx_fsm", "shift_reg")})
   pins =   {}
   for name, inputs, outputs in (
     ("sync", ("d", "clk"), ("q", )), ("receiver", ("rx", "clk", "rst"), ("data", "valid")),
     ("fifo", ("din", "wr", "clk"), ()), ("baud_gen", ("clk", "rst"), ("tick", )),
     ("rx_fsm", ("rx", "tick", "clk"), ("shift", "done")), ("shift_reg", ("d", "en", "clk"), ("q", ))
   ):
     ports =        {pin: Port(PortSide.West, order=order, label=pin) for order, pin in enumerate(inputs)}
     ports.update({pin: Port(PortSide.East, order=order, label=pin) for order, pin in enumerate(outputs)})
     pins[blocks[name]] = ports

   for source, sourcePin, destination, destinationPin in (
     ("rx", None, "sync", "d"), ("clk", None, "sync", "clk"), ("clk", None, "receiver", "clk"),
     ("clk", None, "fifo", "clk"), ("rst", None, "receiver", "rst"), ("sync", "q", "receiver", "rx"),
     ("receiver", "data", "fifo", "din"), ("receiver", "valid", "fifo", "wr"),
     ("baud_gen", "tick", "rx_fsm", "tick"), ("rx_fsm", "shift", "shift_reg", "en")
   ):
     blocks[source].EdgeToVertex(blocks[destination], keyValuePairs={"pins": (sourcePin, destinationPin)})

   receiver = blocks["receiver"]
   for pin, inner, innerPin in (
     ("rx", "rx_fsm", "rx"), ("rx", "shift_reg", "d"), ("clk", "baud_gen", "clk"), ("clk", "rx_fsm", "clk"),
     ("clk", "shift_reg", "clk"), ("rst", "baud_gen", "rst")
   ):
     receiver.LinkToVertex(blocks[inner], keyValuePairs={"pins": (pin, innerPin)})

   for inner, innerPin, pin in (("shift_reg", "q", "data"), ("rx_fsm", "done", "valid")):
     receiver.LinkFromVertex(blocks[inner], keyValuePairs={"pins": (innerPin, pin)})

   layout = LayeredLayout(
     direction=LayoutDirection.LeftToRight,
     mergeEdges=True,
     boxStyle=lambda vertex: BoxStyle(header=vertex in pins),
     children=lambda vertex: (rtl, ) if vertex is receiver else None,
     ports=lambda vertex: pins.get(vertex),
     edgePort=lambda vertex, edge: edge["pins"][0 if vertex is edge.Source else 1]
   ).Compute(graph)
   canvas = CanvasBuilder(
     vertexStroke=Stroke(1, CurrentColor()),
     labelFill=Fill(CurrentColor()),
     edgeStroke=Stroke(1, CurrentColor()),
     vertexCorner=ArcCorner(4)
   ).Build(layout)

* In the region, the port is a small node in the first or last rank, whichever its side faces, so the vertices inside
  decide the order and the positions of the ports. An order or offset given by the ports function doesn't apply. All
  links at the port share the node, and with ``mergeEdges=True`` their route up to a junction.
* A route inside leaves the port at :attr:`~pyTooling.Graph.Layout.PortPlacement.InnerSide`, the side opposite to
  :attr:`~pyTooling.Graph.Layout.PortPlacement.Side`.
* The label of a port is inside the box, beside the route: above it on the west and east side, right of it on the north
  and south side.
* A port, at which no link into a region ends, is placed like the port of any other vertex.
* :meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout.Compute` raises :exc:`~pyTooling.Graph.Layout.LayoutError`, if a
  link into a region ends at a port on a side, which neither the first nor the last rank faces, e.g. on the north side
  in a left-to-right layout, or if links into two regions end at the same port.

Groups and Compound Vertices
============================

A group is a frame around vertices of one graph, optionally with a vertex (see
:ref:`STRUCT/Graph/Layout/GroupVertices`). A compound vertex suits a vertex with a graph of its own: with several
regions, or with pins connected to its inside. A layout can have both, with either
:class:`~pyTooling.Graph.Layout.Layered.GroupLayout`: a compound vertex is a member of a group like any other vertex,
and every region has its own groups.

.. pytooling:canvas::
   :caption: The composite state ``Operational`` is in group ``powered``, its region has a group ``transfer``.

   from pyTooling.Graph                import Graph, Subgraph, Vertex
   from pyTooling.Graph.Layout         import LayoutDirection
   from pyTooling.Graph.Layout.Layered import LayeredLayout
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   graph =   Graph()
   control = Subgraph(graph, name="control")
   states =  {name: Vertex(vertexID=name, graph=graph) for name in ("PowerOff", "Operational", "Error")}
   states.update({name: Vertex(vertexID=name, subgraph=control) for name in ("Idle", "Fetch", "Burst")})
   for source, destination, event in (
     ("PowerOff", "Operational", "power on"), ("Error", "PowerOff", "reset"), ("Idle", "Fetch", "start"),
     ("Fetch", "Burst", "valid"), ("Burst", "Idle", "done")
   ):
     states[source].EdgeToVertex(states[destination], edgeValue=event)

   states["Error"].LinkFromVertex(states["Burst"], linkValue="fatal")
   graph.EntryPoints =   (states["PowerOff"], )
   control.EntryPoints = (states["Idle"], )
   groups =              {"Operational": "powered", "Error": "powered", "Fetch": "transfer", "Burst": "transfer"}

   layout = LayeredLayout(
     direction=LayoutDirection.LeftToRight,
     edgeLabel=lambda edge: edge.Value,
     group=lambda vertex: groups.get(vertex.ID),
     children=lambda vertex: (control, ) if vertex is states["Operational"] else None
   ).Compute(graph)
   canvas = CanvasBuilder(
     vertexStroke=Stroke(1, CurrentColor()),
     labelFill=Fill(CurrentColor()),
     edgeStroke=Stroke(1, CurrentColor()),
     vertexCorner=ArcCorner(6),
     edgeCorner=ArcCorner(5)
   ).Build(layout)

* The group function is called for the vertices of every region, too. A path names a group of its own region, so the
  groups of two regions may have the same path. :attr:`GraphLayout.Groups <pyTooling.Graph.Layout.GraphLayout.Groups>`
  of a region's layout holds the groups of the region.
* A link enters and leaves a region outside of the region's groups, and crosses the frame of the group holding its end
  like an edge.
* A compound vertex can't be the vertex of its group, because a group's vertex has no box of its own:
  :meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout.Compute` raises :exc:`~pyTooling.Graph.Layout.LayoutError`, if
  the group vertex function returns ``True`` for it.


.. _STRUCT/Graph/Layout/BorderPorts:

Border Ports
************

A layout of a part of a graph (see :ref:`STRUCT/Graph/Layout/Portion`) cuts the edges to the vertices left out. With
``borderPorts=True``, the layout has a frame, and each such edge is routed to a port on it, named after the vertex left
out, like an off-page connector of a schematic: an inbound edge comes from the side of the first rank, an outbound edge
leaves to the side of the last rank. External wires of a block diagram, a top-level design's inputs and outputs, are
drawn the same way: lay out the design's blocks, and leave out the vertices of its inputs and outputs.

.. code-block:: python

   layout = LayeredLayout(borderPorts=True).Compute(graph, blocks)

   print(layout.Frame)
   for borderPort in layout.BorderPorts:
     print(borderPort.Label, borderPort.Side, borderPort.Position, borderPort.LabelBoundingBox)

.. list-table:: Sides of the border ports
   :header-rows: 1

   * - Direction
     - Inbound edges
     - Outbound edges
   * - :attr:`~pyTooling.Graph.Layout.LayoutDirection.TopToBottom`
     - :attr:`~pyTooling.Graph.Layout.PortSide.North`
     - :attr:`~pyTooling.Graph.Layout.PortSide.South`
   * - :attr:`~pyTooling.Graph.Layout.LayoutDirection.BottomToTop`
     - :attr:`~pyTooling.Graph.Layout.PortSide.South`
     - :attr:`~pyTooling.Graph.Layout.PortSide.North`
   * - :attr:`~pyTooling.Graph.Layout.LayoutDirection.LeftToRight`
     - :attr:`~pyTooling.Graph.Layout.PortSide.West`
     - :attr:`~pyTooling.Graph.Layout.PortSide.East`
   * - :attr:`~pyTooling.Graph.Layout.LayoutDirection.RightToLeft`
     - :attr:`~pyTooling.Graph.Layout.PortSide.East`
     - :attr:`~pyTooling.Graph.Layout.PortSide.West`

The frame is the layout's outermost level, laid out like a group (see :ref:`STRUCT/Graph/Layout/Groups`): an edge to a
vertex left out ends at a point in the last rank (an inbound edge: starts in the first rank) and continues straight
across ``groupPadding`` to its port on the frame. That point is as wide along the rank as the port's label, so the
labels of neighbouring ports don't overlap. A label is outside the frame, beyond its port and ``edgeLabelSpacing`` away
from the frame; the frame is as far from the layout's border as the labels need.

* Each omitted edge gets a border port of its own, also several edges to the same vertex left out. The edges stay listed
  in :attr:`~pyTooling.Graph.Layout.GraphLayout.OmittedEdges`.
* A port's label is the label of the vertex left out, as the label function returns it.
* An edge from a grouped vertex crosses its groups' borders first, then the frame's.
* Border ports use the recursive group layout: with groups, ``borderPorts=True`` needs
  ``groupLayout=GroupLayout.Recursive`` (the default); :attr:`GroupLayout.Integrated
  <pyTooling.Graph.Layout.Layered.GroupLayout.Integrated>` raises :exc:`ValueError`.
* An edge to a vertex left out keeps its label; it is placed on the outermost level, inside the frame.
* The route's end at the frame is no named port: :attr:`~pyTooling.Graph.Layout.EdgeRoute.SourcePort` (an inbound edge)
  or :attr:`~pyTooling.Graph.Layout.EdgeRoute.DestinationPort` (an outbound edge) is ``None``; its other end uses the
  named port requested for it.
* Without vertices left out, the layout still has a frame, ``groupPadding`` away from its content.


.. _STRUCT/Graph/Layout/Model:

Layout Data Model
*****************

.. class-tree:: pyTooling.Graph.Layout.Base
   :descendants: 2

A :class:`~pyTooling.Graph.Layout.GraphLayout` holds a :class:`~pyTooling.Graph.Layout.VertexPlacement` per vertex - its
label, bounding box, rank, order in the rank, header row and named ports, each a
:class:`~pyTooling.Graph.Layout.PortPlacement` with its side, position, label and label box - and an
:class:`~pyTooling.Graph.Layout.EdgeRoute` per edge - the points of a line from the border of the source's box to the
border of the destination's box, the sides of its ports, its named ports, its junctions, and its
:attr:`~pyTooling.Graph.Layout.EdgeRoute.Labels` - an :class:`~pyTooling.Graph.Layout.EdgeLabelPlacement` per label, the
text and its box beside the route - and a :class:`~pyTooling.Graph.Layout.GroupPlacement` per group. The placement of a
compound vertex holds a :class:`~pyTooling.Graph.Layout.RegionPlacement` per subgraph, whose layout is a
:class:`~pyTooling.Graph.Layout.GraphLayout` again (see :ref:`STRUCT/Graph/Layout/Compound`). A layout with border
ports has a :attr:`~pyTooling.Graph.Layout.GraphLayout.Frame` and a
:class:`~pyTooling.Graph.Layout.BorderPortPlacement` per omitted edge - the edge, its end at the vertex left out, the
label, the side of the frame, the position and the label's box -, at which the edge's route starts or ends. The
coordinates are screen coordinates: x grows to the right, y downwards, starting at ``(0, 0)``. Any drawer can read the
layout; nothing in it is a color or a line width.

Each placement has a parent, the element holding it, e.g. the layout for a vertex' placement and the route for an edge's
label; the parent of a region's layout is the region. :class:`~pyTooling.Graph.Layout.Base` holds this relation
(:attr:`~pyTooling.Graph.Layout.Base.Parent`), and :class:`~pyTooling.Graph.Layout.BaseWithBoundingBox` adds the box of
a placement (:attr:`~pyTooling.Graph.Layout.BaseWithBoundingBox.BoundingBox`,
:attr:`~pyTooling.Graph.Layout.BaseWithBoundingBox.Center`). A route has no box of its own: its
:attr:`~pyTooling.Graph.Layout.EdgeRoute.BoundingBox` encloses its points.

.. code-block:: python

   for placement in layout.Placements:
     print(placement.Label, placement.Rank, placement.BoundingBox)

   for route in layout.Routes:
     print(route.Edge.Source.ID, "->", route.Edge.Destination.ID, [(point.X, point.Y) for point in route.Points])

A :class:`~pyTooling.Graph.Layout.Port` requests a connection point for an end of an edge: a
:class:`~pyTooling.Graph.Layout.PortSide` of the vertex' box, where the edge leaves or enters it perpendicular to the
side, and optionally the port's order among the ports of the side or its offset from the side's first corner, and for
a named port its label. Its :class:`~pyTooling.Graph.Layout.PortConstraint` tells, how much a layout may change it.

.. code-block:: python

   from pyTooling.Graph.Layout import Port, PortSide

   input =  Port(PortSide.West, order=0)               # the first port on the left side
   output = Port(PortSide.East, offset=12)             # 12 points below the upper right corner
   clock =  Port(PortSide.West, order=1, label="clk")  # the second port on the left side, named "clk" in the box


.. _STRUCT/Graph/Layout/Portion:

Laying Out a Part
*****************

Parameter ``vertices`` of :meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout.Compute` lays out only the given
vertices of a graph, with the edges between them; an edge to a vertex left out is listed in
:attr:`~pyTooling.Graph.Layout.GraphLayout.OmittedEdges`, and routed to a port on the layout's frame with
``borderPorts=True`` (see :ref:`STRUCT/Graph/Layout/BorderPorts`). The vertices may come from a filter, a
:class:`~pyTooling.Graph.View`, or :func:`~pyTooling.Graph.Layout.collectNeighbourhood`, which collects a vertex and
the vertices up to a number of edges away:

.. code-block:: python

   from pyTooling.Graph.Layout import collectNeighbourhood

   # the entity and everything it uses directly
   vertices = collectNeighbourhood(entity, 1, inbound=False)
   layout = LayeredLayout().Compute(graph, vertices)

   # only packages
   layout = LayeredLayout().Compute(graph, graph.IterateVertices(lambda vertex: vertex["kind"] == "package"))

A graph with subgraphs is laid out with compound vertices holding them (see :ref:`STRUCT/Graph/Layout/Compound`), by
subgraph, or by passing the graph's own vertices: the vertices of its subgraphs aren't part of the graph's vertices, so
:meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout.Compute` raises a :exc:`~pyTooling.Graph.Layout.LayoutError` for a
subgraph, which no compound vertex holds, instead of leaving it out unnoticed.


.. _STRUCT/Graph/Layout/Drawing:

Drawing on a Canvas
*******************

:meth:`CanvasBuilder.Build() <pyTooling.Graph.Layout.Drawing.CanvasBuilder.Build>` returns a canvas, whose y-axis points
down, as large as the layout plus a margin. Each edge becomes a group of a
:class:`~pyTooling.Cartesian2D.Drawing.Polyline` with the edge's labels, the shapes of the markers at its ends - by
default an arrowhead :class:`~pyTooling.Cartesian2D.Drawing.Polygon` at the destination - and a dot
(:class:`~pyTooling.Cartesian2D.Drawing.Circle`) per junction of its bus, each vertex a
:class:`~pyTooling.Cartesian2D.Drawing.Rectangle` with its :ref:`label <STRUCT/Cartesian2D/Label>` and its ports. The
edges come first, so the boxes are drawn on top of them; each group's or rectangle's value is its edge or vertex. All of
them are in the canvas' coordinates: a coordinate of the layout plus the margin's shift.

The builder's corner forms (:ref:`corner cutting <STRUCT/Cartesian2D/CornerCutting>`) change the drawing only, not the
layout. With ``edgeCorner``, a route is drawn as a :class:`~pyTooling.Cartesian2D.Drawing.Path`, whose bends are cut by
the corner form: rounded by an :class:`~pyTooling.Cartesian2D.ArcCorner`, smoothed into a curve through the midpoints
of the route's lines by a :class:`~pyTooling.Cartesian2D.BezierCorner`, or chamfered by a
:class:`~pyTooling.Cartesian2D.ChamferCorner`; each limited to half the shorter line at its bend. A bend at a junction
stays sharp, and no corner form reaches beyond a junction, so the junction's dot is on the line. The line keeps its
start and its end at the arrowhead's base, so the arrowhead stays on the route's last line. With ``vertexCorner``, a
vertex' box is a :class:`~pyTooling.Cartesian2D.Drawing.CorneredPolygon` with that form at each corner. A derived class
shapes each box by overriding :meth:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder._VertexCorner`, like rounded states
beside sharp pseudo-states; ``None`` keeps the box a :class:`~pyTooling.Cartesian2D.Drawing.Rectangle`.

.. code-block:: python

   from pyTooling.Cartesian2D          import ArcCorner, BezierCorner
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   canvas = CanvasBuilder(vertexCorner=ArcCorner(6), edgeCorner=ArcCorner(8)).Build(layout)
   canvas = CanvasBuilder(edgeCorner=BezierCorner()).Build(layout)

.. pytooling:canvas::
   :caption: A small state machine drawn with rounded routes and rounded boxes.

   from pyTooling.Graph                import Graph, Vertex
   from pyTooling.Graph.Layout.Layered import LayeredLayout
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   graph =  Graph()
   states = {name: Vertex(vertexID=name, value=name, graph=graph) for name in ("Idle", "Start", "Data", "Stop")}
   for source, destination in (("Idle", "Start"), ("Start", "Data"), ("Data", "Data"), ("Data", "Stop"),
                               ("Start", "Stop"), ("Stop", "Idle")):
     states[source].EdgeToVertex(states[destination])

   layout = LayeredLayout(label=lambda vertex: vertex.Value).Compute(graph)
   canvas = CanvasBuilder(
     vertexStroke=Stroke(1, CurrentColor()),
     vertexFill=Fill(RGBAColor(70, 130, 180, 0.3)),
     labelFill=Fill(CurrentColor()),
     edgeStroke=Stroke(1, CurrentColor()),
     vertexCorner=ArcCorner(6),
     edgeCorner=ArcCorner(8)
   ).Build(layout)

The ends of all edges are selected by the parameters ``edgeStartMarker`` and ``edgeEndMarker``: any :ref:`line marker
<STRUCT/Cartesian2D/LineMarkers>`, or ``None`` for no marker. By default, an edge has no marker at its start and a
filled arrowhead at its end, 8 long and 6 wide. A marker is drawn with a solid outline, also at a dashed edge. The
layout reserves the room of an arrowhead at an edge's end by its parameter ``arrowLength``: a longer marker needs a
layout with a larger one, so it doesn't reach into the lines of the channel.

.. code-block:: python

   from pyTooling.Cartesian2D.Drawing import ArrowMarker, OpenArrowMarker

   canvas = CanvasBuilder(edgeEndMarker=OpenArrowMarker()).Build(layout)
   canvas = CanvasBuilder(edgeStartMarker=ArrowMarker()).Build(layout)  # arrowheads at both ends
   canvas = CanvasBuilder(edgeEndMarker=None).Build(layout)             # lines without arrowheads

   # larger arrowheads, and the room for them
   layout = LayeredLayout(arrowLength=12).Compute(graph)
   canvas = CanvasBuilder(edgeEndMarker=ArrowMarker(12, 8)).Build(layout)

A derived class selects the markers per edge by overriding ``_EdgeStartMarker()`` and ``_EdgeEndMarker()``, like for
the relations of a UML class diagram:

.. pytooling:canvas::
   :caption: A class diagram, whose edges have markers by their kind.
   :show-code:

   from pyTooling.Graph                import Graph, Vertex
   from pyTooling.Graph.Layout.Layered import LayeredLayout
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   class ClassDiagramBuilder(CanvasBuilder):
     _START_MARKERS = {"composition": DiamondMarker(), "aggregation": DiamondMarker(filled=False)}
     _END_MARKERS =   {"generalization": ArrowMarker(filled=False), "dependency": OpenArrowMarker()}

     def _EdgeStartMarker(self, route):
       return self._START_MARKERS.get(route.Edge["kind"], None)

     def _EdgeEndMarker(self, route):
       return self._END_MARKERS.get(route.Edge["kind"], None)

     def _EdgeStroke(self, route):
       isDashed = route.Edge["kind"] == "dependency"
       return Stroke(1, CurrentColor(), LineStyle.Dashed if isDashed else LineStyle.Solid)

   graph =   Graph()
   names =   ("Driver", "Car", "Vehicle", "Engine", "Wheel")
   classes = {name: Vertex(vertexID=name, value=name, graph=graph) for name in names}
   for source, destination, kind in (
     ("Driver", "Car",     "dependency"),
     ("Car",    "Vehicle", "generalization"),
     ("Car",    "Engine",  "composition"),
     ("Car",    "Wheel",   "aggregation")
   ):
     classes[source].EdgeToVertex(classes[destination])["kind"] = kind

   layout = LayeredLayout(label=lambda vertex: vertex.Value, channelMargin=14, vertexSpacing=30).Compute(graph)
   canvas = ClassDiagramBuilder(
     vertexStroke=Stroke(1, CurrentColor()), labelFill=Fill(CurrentColor())
   ).Build(layout)

.. hint::

   The layout reserves room for an arrowhead at an edge's destination, but none for a marker at its source. A marker is
   at most as long as the first or last line of the route, so a diamond is drawn shorter, if the first bend is closer to
   the box than the diamond is long. A ``channelMargin`` of the layout, which is larger than the marker, keeps its size.

An edge's line has an :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` per label of the route, whose ID is the label's
index in :attr:`~pyTooling.Graph.Layout.EdgeRoute.Labels`. Its placement is :attr:`AreaLabelPlacement.Free
<pyTooling.Cartesian2D.Shapes.AreaLabelPlacement.Free>`: the text's position is the offset of the label box' center from
the line's start, so the text in the layout's font is centered in the box the layout reserved, and it moves, mirrors and
turns with the line.

A vertex' rectangle has an :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` with the ID ``"label"``, which writes the
vertex' label in the layout's font, centered in the box (:attr:`AreaLabelPlacement.Center
<pyTooling.Cartesian2D.Shapes.AreaLabelPlacement.Center>`). It has a :ref:`port <STRUCT/Cartesian2D/Port>`
(:class:`~pyTooling.Cartesian2D.Shapes.Port`) per port the layout placed on its box, at the position relative to the
box' top left corner (the rectangle's :attr:`~pyTooling.Cartesian2D.Shapes.PortsMixin.ReferencePoint`) and with the
outward normal of its side as :attr:`~pyTooling.Cartesian2D.Shapes.Port.Direction`:

* a named port by its name, also if no edge uses it, and
* an end of an edge at no named port by the tuple ``(edge, EdgeEnd.Source)`` or ``(edge, EdgeEnd.Destination)``
  (:class:`~pyTooling.Graph.Layout.EdgeEnd`).

A named port with a label adds an :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` ``(name, "label")`` to the
rectangle, returned by ``_DrawPortLabel()``, which writes the port's label in the layout's font in the port's label box
(:attr:`AreaLabelPlacement.Free <pyTooling.Cartesian2D.Shapes.AreaLabelPlacement.Free>`, offset from the rectangle's top
left corner): on the west side starting at the box' left side, on the east side ending at its right side, on the north
and south side centered. A group's vertex has these labels, too.

A box with a header row (:attr:`VertexPlacement.Header <pyTooling.Graph.Layout.VertexPlacement.Header>`, see
:ref:`STRUCT/Graph/Layout/HeaderRows`) writes its label centered in the header row
(:attr:`AreaLabelPlacement.Free <pyTooling.Cartesian2D.Shapes.AreaLabelPlacement.Free>`) and becomes a
:class:`~pyTooling.Cartesian2D.Groups.Group2D` holding the rectangle and the separator, returned by
``_DrawVertexSeparator()``: a :class:`~pyTooling.Cartesian2D.Drawing.LineSegment2D` across the box, styled like the box'
outline (``_VertexSeparatorStroke()``).

An edge's line starts at its source's port and its arrowhead's tip is at its destination's port; with a marker at the
start, the marker's front is at the source's port. Both points are copies of the ports'
:attr:`~pyTooling.Cartesian2D.Shapes.Port.AbsolutePosition`. A segment of the line is horizontal or vertical, where the
route's segment is. A drawer adding its own lines finds the connection points of a vertex at its rectangle:

.. code-block:: python

   shapes = {}
   for child in canvas.Children:
     # a box with a header row, a compound vertex, a group's vertex
     shape = child.Children[0] if isinstance(child, Group2D) else child
     if isinstance(shape.Value, Vertex):
       shapes[shape.Value] = shape

   for route in layout.Routes:
     if route.SourcePort is None:
       port = shapes[route.Edge.Source].Ports[(route.Edge, EdgeEnd.Source)]
     else:
       port = shapes[route.Edge.Source].Ports[route.SourcePort.Name]

     print(port.AbsolutePosition, port.Direction)

Each group becomes a dashed :class:`~pyTooling.Cartesian2D.Drawing.Rectangle`, whose value is the group's path, with
an :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` ``"label"`` in its top left corner, drawn before the edges. A group
with a vertex (see :ref:`STRUCT/Graph/Layout/GroupVertices`) becomes a :class:`~pyTooling.Cartesian2D.Groups.Group2D`
instead, whose value is the group's path. It holds the vertex' shape, returned by ``_DrawGroupVertex()``: a
:class:`~pyTooling.Cartesian2D.Drawing.Rectangle` of the group's box, styled like a group's frame
(``_GroupVertexStroke()``, ``_GroupVertexFill()``: dashed, without fill), with the corners of a vertex' box
(``_VertexCorner()``: a :class:`~pyTooling.Cartesian2D.Drawing.CorneredPolygon` with a corner form), whose value is the
vertex, with the vertex' label in its top left corner and the vertex' ports, at which its edges start or end. With a
header, the group holds the separator, too, returned by ``_DrawGroupVertexSeparator()``: a
:class:`~pyTooling.Cartesian2D.Drawing.LineSegment2D` across the frame, styled like the frame
(``_GroupVertexSeparatorStroke()``). For a UML composite state's solid outline, a derived class returns
``_VertexStroke()`` from ``_GroupVertexStroke()``.

A compound vertex (see :ref:`STRUCT/Graph/Layout/Compound`) becomes a :class:`~pyTooling.Cartesian2D.Groups.Group2D`,
drawn before the edges, so the content of its regions is on top of it. The group holds the vertex' shape, returned by
``_DrawVertex()``, the separator below the header row, and a dashed separator between two regions
(``_RegionSeparatorStroke()``). The label starts at the left of the header row. The edges, links and vertices of the
regions are children of the canvas like those of the outermost layout.

A layout's frame becomes a :class:`~pyTooling.Cartesian2D.Drawing.Rectangle`, whose value is the laid out graph, drawn
first. It has a port and an :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` per border port, both named by the tuple
``(edge, EdgeEnd.Source)`` or ``(edge, EdgeEnd.Destination)`` of the edge's end at the vertex left out: the port points
out of its side of the frame, and the label writes the port's label in the layout's font, centered in the label's box
(:attr:`AreaLabelPlacement.Free <pyTooling.Cartesian2D.Shapes.AreaLabelPlacement.Free>`, offset from the frame's top
left corner). An edge to a vertex left out starts or ends at the frame's port.

The styles are keyword parameters of the builder (strokes, fills, line markers, junction size). A derived
class styles each element by overriding ``_VertexStroke()``, ``_VertexFill()``, ``_VertexSeparatorStroke()``,
``_RegionSeparatorStroke()``, ``_LabelFill()``, ``_PortLabelFill()``, ``_EdgeStroke()``, ``_EdgeStartMarker()``,
``_EdgeEndMarker()``, ``_EdgeLabelFill()``, ``_GroupStroke()``, ``_GroupVertexStroke()``, ``_GroupVertexFill()``,
``_GroupVertexSeparatorStroke()`` or ``_FrameStroke()``, and draws a marker at a port, like a pin, by overriding
``_PortMarker()``, or at a border port, like an off-page connector, by overriding ``_BorderPortMarker()``. Both return a
:ref:`marker <STRUCT/Cartesian2D/PortMarkers>`, which all ports can share, a new shape or group per port, or ``None``
(the default) for no marker. ``_PortMarkerPlacement()`` and ``_PortMarkerPointsInwards()`` place a shared marker, for
border ports ``_BorderPortMarkerPlacement()`` and ``_BorderPortMarkerPointsInwards()``. A line starts and ends at the
outer end of such a marker (:attr:`Port.LinePosition <pyTooling.Cartesian2D.Shapes.Port.LinePosition>`), in a frame at
its inner end. The layout reserves the room for markers outside of the boxes by its parameter ``portMarkerLength``, e.g.
``LayeredLayout(portMarkerLength=4)`` for the pins of this builder:

.. code-block:: python

   from pyTooling.Cartesian2D.Shapes  import MarkerPlacement
   from pyTooling.Cartesian2D.Drawing import Fill, RectangleMarker, RGBAColor

   class KindBuilder(CanvasBuilder):
     _PIN = RectangleMarker(4, 4)

     def _VertexFill(self, placement: VertexPlacement) -> Fill:
       if placement.Vertex["kind"] == "package":
         return Fill(RGBAColor(210, 230, 255))

       return Fill(RGBAColor(220, 255, 220))

     def _PortMarker(self, placement: VertexPlacement, portID: Hashable, side: PortSide) -> Nullable[RectangleMarker]:
       if placement.Ports is None or portID not in placement.Ports:
         return None

       return self._PIN

     def _PortMarkerPlacement(self, placement: VertexPlacement, portID: Hashable, side: PortSide) -> MarkerPlacement:
       return MarkerPlacement.Outside

A derived class draws a vertex as another shape by overriding ``_DrawVertex()``, which returns the shape. The new shape
takes copies of the rectangle's label and ports, so :meth:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder.Build` finds
the line ends at its ports. Their positions are relative to the shape's reference point, which for a polygon is its
first corner, like the rectangle's. A shape with another reference point, like a path starting next to a rounded corner,
takes ports with their offsets moved by the distance between the two reference points. A box with a cut corner, whose
first corner is the box' top left corner:

.. code-block:: python

   from pyTooling.Cartesian2D         import Point2D
   from pyTooling.Cartesian2D.Drawing import Polygon

   class TagBuilder(CanvasBuilder):
     def _DrawVertex(self, placement, edgeEnds, layout, xOffset, yOffset) -> Polygon:
       rectangle = super()._DrawVertex(placement, edgeEnds, layout, xOffset, yOffset)
       box =       rectangle.BoundingBox
       corners =   (
         Point2D(box.MinX, box.MinY),
         Point2D(box.MaxX - 6, box.MinY),
         Point2D(box.MaxX, box.MinY + 6),
         Point2D(box.MaxX, box.MaxY),
         Point2D(box.MinX, box.MaxY)
       )

       return Polygon(
         corners,
         stroke=rectangle.Stroke,
         fill=rectangle.Fill,
         labels=rectangle._CopyLabels(),
         ports=rectangle._CopyPorts(),
         value=rectangle.Value
       )
