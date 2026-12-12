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


.. _STRUCT/Graph/Layout/Layered:

Layered Layout
**************

:class:`~pyTooling.Graph.Layout.Layered.LayeredLayout` puts the vertices into ranks, so every edge points from a rank
to a later one, in the style of Sugiyama, Tagawa and Toda. It fits graphs, whose edges express an order:
dependencies, a compile order, a design hierarchy, a control flow. A rank is what the literature also calls a layer or
level; the name follows Graphviz (``rank``, ``rankdir``, ``ranksep``) and avoids the layers of a drawing.

1. **Cycle breaking:** edges of cycles are reversed, until no cycle is left (greedy heuristic of Eades, Lin and Smyth);
   a directed acyclic graph keeps all its edges. A reversed edge is still drawn from its source to its destination,
   against the direction of the ranks (:attr:`~pyTooling.Graph.Layout.EdgeRoute.IsReversed`).
2. **Rank assignment:** by default, the ranks, for which the edges span as few ranks as possible in total (network
   simplex of Gansner, Koutsofios, North and Vo); a vertex with as many inbound as outbound edges then goes to a rank
   with fewer vertices. Parameter ``ranking`` chooses :attr:`~pyTooling.Graph.Layout.Layered.Ranking.LongestPath`
   instead: a vertex goes into the rank after its deepest predecessor, then moves between its predecessors and
   successors, while that shortens its edges in total.
3. **Long edges:** an edge spanning several ranks passes each rank between its ends at a point of its own.
4. **Crossing reduction:** the ranks are sorted by the mean position of the neighbours, sweeping down and up, and
   neighbours are swapped, while that reduces the crossings. The order with the fewest crossings wins.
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
   channelMargin`` for one track). A long edge runs vertically through each rank it passes.
   :attr:`~pyTooling.Graph.Layout.Layered.EdgeRouting.Polyline` draws straight lines between the ranks instead.

The settings are given once, as keyword parameters: the :class:`~pyTooling.Graph.Layout.LayoutDirection`
(``TopToBottom``, ``BottomToTop``, ``LeftToRight``, ``RightToLeft``), the
:class:`~pyTooling.Graph.Layout.Layered.Ranking`, :class:`~pyTooling.Graph.Layout.Layered.NodePlacement` and
:class:`~pyTooling.Graph.Layout.Layered.EdgeRouting`, the font and padding sizing the boxes, the spacings between
boxes, ranks, long edges, tracks and ports, the channel margin (distance of the outer tracks from the ranks) and
components, and the number of crossing reduction sweeps.

* A vertex is labelled with its value, its ID or an empty text, unless parameter ``label`` gives a function returning
  the text, e.g. ``label=lambda vertex: vertex.ID``. A label may have several lines.
* A box is as wide as the label's longest line times the font's
  :attr:`~pyTooling.Cartesian2D.Drawing.Font.CharacterWidth` and size, plus the padding on both sides.
* Vertices without a path between them (components) are laid out on their own and placed side by side.
* A self-loop is drawn as a loop beside its vertex, several edges between the same vertices side by side.
* With ``mergeEdges=True``, edges sharing a port form a bus: they share the line from the port to the track and the
  track; the points, where a route branches off, are its :attr:`~pyTooling.Graph.Layout.EdgeRoute.Junctions`. Parallel
  edges are merged into one route.
* The same graph gives the same layout: every decision follows the order of the graph's vertices and edges.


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
its offset from the side's first corner. The ports of a side are spread evenly, sorted by their order or by the position
of their other end, and a box grows, if its ports need more room than ``portSpacing`` between two of them. A port on a
side facing along the rank, or on the side facing away from the edge's other end, is connected through a lane beside
the box.

.. code-block:: python

   from pyTooling.Graph.Layout import Port, PortSide

   # a block diagram: inputs on the left, outputs on the right
   def port(vertex: Vertex, edge: Edge) -> Port:
     if vertex is edge.Source:
       return Port(PortSide.East, order=vertex["outputs"].index(edge["signal"]))

     return Port(PortSide.West, order=vertex["inputs"].index(edge["signal"]))

   layout = LayeredLayout(direction=LayoutDirection.LeftToRight, port=port).Compute(graph)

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


.. _STRUCT/Graph/Layout/Model:

Layout Data Model
*****************

A :class:`~pyTooling.Graph.Layout.GraphLayout` holds a :class:`~pyTooling.Graph.Layout.VertexPlacement` per vertex - its
label, bounding box, rank, order in the rank and named ports - and an :class:`~pyTooling.Graph.Layout.EdgeRoute` per
edge - the points of a line from the border of the source's box to the border of the destination's box, the sides of its
ports, its named ports, and its junctions. The coordinates are screen coordinates: x grows to the right, y downwards,
starting at ``(0, 0)``. Any drawer can read the layout; nothing in it is a color or a line width.

.. code-block:: python

   for placement in layout.Placements:
     print(placement.Label, placement.Rank, placement.BoundingBox)

   for route in layout.Routes:
     print(route.Edge.Source.ID, "->", route.Edge.Destination.ID, [(point.X, point.Y) for point in route.Points])

A :class:`~pyTooling.Graph.Layout.Port` requests a connection point for an end of an edge: a
:class:`~pyTooling.Graph.Layout.PortSide` of the vertex' box, where the edge leaves or enters it perpendicular to the
side, and optionally the port's order among the ports of the side or its offset from the side's first corner. Its
:class:`~pyTooling.Graph.Layout.PortConstraint` tells, how much a layout may change it.

.. code-block:: python

   from pyTooling.Graph.Layout import Port, PortSide

   input =  Port(PortSide.West, order=0)     # the first port on the left side
   output = Port(PortSide.East, offset=12)   # 12 points below the upper right corner


.. _STRUCT/Graph/Layout/Portion:

Laying Out a Part
*****************

Parameter ``vertices`` of :meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout.Compute` lays out only the given
vertices of a graph, with the edges between them; an edge to a vertex left out is listed in
:attr:`~pyTooling.Graph.Layout.GraphLayout.OmittedEdges`. The vertices may come from a filter, a
:class:`~pyTooling.Graph.View`, or :func:`~pyTooling.Graph.Layout.collectNeighbourhood`, which collects a vertex and
the vertices up to a number of edges away:

.. code-block:: python

   from pyTooling.Graph.Layout import collectNeighbourhood

   # the entity and everything it uses directly
   vertices = collectNeighbourhood(entity, 1, inbound=False)
   layout = LayeredLayout().Compute(graph, vertices)

   # only packages
   layout = LayeredLayout().Compute(graph, graph.IterateVertices(lambda vertex: vertex["kind"] == "package"))

A graph with subgraphs is laid out by subgraph, or by passing the graph's own vertices: the vertices of its subgraphs
aren't part of the graph's vertices, so :meth:`~pyTooling.Graph.Layout.Layered.LayeredLayout.Compute` raises a
:exc:`~pyTooling.Graph.Layout.LayoutError` instead of leaving them out unnoticed.


.. _STRUCT/Graph/Layout/Drawing:

Drawing on a Canvas
*******************

:meth:`CanvasBuilder.Build() <pyTooling.Graph.Layout.Drawing.CanvasBuilder.Build>` returns a canvas, whose y-axis
points down, as large as the layout plus a margin. Each edge becomes a group of a
:class:`~pyTooling.Cartesian2D.Drawing.Polyline`, an arrowhead :class:`~pyTooling.Cartesian2D.Drawing.Polygon` and a
dot (:class:`~pyTooling.Cartesian2D.Drawing.Circle`) per junction of its bus, each
vertex a group of a :class:`~pyTooling.Cartesian2D.Drawing.Rectangle` and a centered
:class:`~pyTooling.Cartesian2D.Drawing.Text`. The edges come first, so the boxes are drawn on top of them; each group's
value is its edge or vertex.

The styles are keyword parameters of the builder (strokes, fills, arrowhead and junction size). A derived class styles
each element by overriding ``_VertexStroke()``, ``_VertexFill()``, ``_LabelFill()`` or ``_EdgeStroke()``:

.. code-block:: python

   from pyTooling.Cartesian2D.Drawing import Fill, RGBAColor

   class KindBuilder(CanvasBuilder):
     def _VertexFill(self, placement: VertexPlacement) -> Fill:
       if placement.Vertex["kind"] == "package":
         return Fill(RGBAColor(210, 230, 255))

       return Fill(RGBAColor(220, 255, 220))
