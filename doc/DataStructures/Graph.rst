.. _STRUCT/Graph:

Graph
#####

The :mod:`pyTooling.Graph` package provides a directed graph data structure. Compared to
:ref:`NetworkX <STRUCT/Graph/NetworkX>` and :ref:`igraph <STRUCT/Graph/igraph>`, this implementation provides an
object-oriented API.

.. #contents:: Table of Contents
   :local:
   :depth: 2

.. rubric:: Example Graph:
.. mermaid::
   :caption: A directed graph with backward-edges denoted by dotted vertex relations.

   %%{init: { "flowchart": { "nodeSpacing": 15, "rankSpacing": 30, "curve": "linear", "useMaxWidth": false } } }%%
   graph LR
     A(A); B(B); C(C); D(D); E(E); F(F) ; G(G); H(H); I(I)

     A --> B --> E
     G --> F
     A --> C --> G --> H --> D
     D -.-> A
     D & F -.-> B
     I ---> E --> F --> D

     classDef node fill:#eee,stroke:#777,font-size:smaller;


.. rubric:: Graph Properties:

A **graph** data structure is represented by an instance of :class:`~pyTooling.Graph.Graph` holding references to all
nodes. Nodes are instances of :class:`~pyTooling.Graph.Vertex` classes and directed links between nodes are made of
:class:`~pyTooling.Graph.Edge` instances. A graph can have attached meta information as key-value pairs.

Graph algorithms using all vertexes are provided as methods on the graph instance. Whereas graph algorithms based on a
starting vertex are provided as methods on a vertex.

A **vertex** can have a unique ID, a value and attached meta information as key-value pairs. A vertex has references to
inbound and outbound edges, thus a graph can be traversed in reverse.

An **edge** can have a unique ID, a value, a weight and attached meta information as key-value pairs. All edges are
directed.

.. note::

   The data structure reaches similar performance as :gh:`NetworkX <networkx/networkx>`, while the API follows
   object-oriented-programming principles instead of procedural programming principles.


The following example code demonstrates a few features in a compact form:

.. code-block:: python

   # Create a new graph
   graph = Graph(name="Example Graph")



.. _STRUCT/Graph/Features:

Features
********

* Fast and powerful graph data structure.
* Operations on vertexes following directed edges.
* Operations on whole graph.
* A vertex and an edge can have a unique ID.
* A vertex and an edge can have a value.
* A graph, vertex and an edge can store key-value-pairs via dictionary syntax.
* A vertex knows its inbound and outbound edges.
* An edge can have a weight.
* A directed acyclic graph can be reduced to its transitive reduction.
* A graph, or a part of it, can be :ref:`laid out <STRUCT/Graph/Layout>` in layers and drawn on a canvas.
* A graph no longer needed can be deleted, so its memory is freed without waiting for the garbage collector.


.. _STRUCT/Graph/MissingFeatures:

Missing Features
================

* TBD

.. _STRUCT/Graph/PlannedFeatures:

Planned Features
================

* TBD

.. _STRUCT/Graph/RejectedFeatures:

Out of Scope
============

* Preserve or recover the graph data structure before an erroneous operation caused an exception and aborted a graph
  modification, which might leave the graph in a corrupted state.
* Export the graph data structure to various file formats like JSON, YAML, TOML, ...
* Import a graph data structure from various file formats like JSON, YAML, TOML, ...
* Layouts other than the :ref:`layered layout <STRUCT/Graph/Layout>`, e.g. force-directed or orthogonal layouts: they
  are Graphviz', yEd's or another tool's job, which reads a graph :ref:`exported <STRUCT/Graph/Export>` to GraphML or
  Graphviz' DOT language.


.. _STRUCT/Graph/ByFeature:

By Feature
**********

.. danger::

   Accessing internal fields of a graph, vertex or edge is strongly not recommended for users, as it might lead to a
   corrupted graph data structure. If a power-user wants to access these fields, feel free to use them for achieving a
   higher performance, but you got warned 😉.


.. _STRUCT/Graph/ID:

Unique ID
=========

A vertex can be created with a unique ID when the object is created. Afterwards, the :attr:`~pyTooling.Graph.Vertex.ID`
is a readonly property. Any hashable object can be used as an ID. The ID must be unique per graph. If graphs are merged
or vertexes are added to an existing graph, the newly added graph's ID(s) are checked and might cause an exception.

Also edges can be created with a unique ID when the object is created. Afterwards, the :attr:`~pyTooling.Graph.Edge.ID`
is a readonly property. Any hashable object can be used as an ID. The ID must be unique per graph. If graphs are merged
or vertexes are added to an existing graph, the newly added graph's ID(s) are checked and might cause an exception.

.. code-block:: python

   # Create vertex with unique ID 5
   graph = Graph()
   vertex = Vertex(vertexID=5, graph=graph)

   # Read a vertex's ID
   vertexID = vertex.ID


.. _STRUCT/Graph/Value:

Value
=====

A vertex's value can be given at vertex creating time or it can be set ant any later time via property
:attr:`~pyTooling.Graph.Vertex.Value`. Any data type is accepted. The internally stored value can be retrieved by
the same property. If a vertex's string representation is requested via :meth:`~pyTooling.Graph.Vertex.__str__` and a
vertex's value isn't None, then the value's string representation is returned.

.. todo:: GRAPH: setting / getting an edge's values

.. code-block:: python

   # Create vertex with unique ID 5
   graph = Graph()
   vertex = Vertex(value=5, graph=graph)

   # Set or change a node's value
   vertex.Value = 10

   # Access a vertex's Value
   value = vertex.Value


.. _STRUCT/Graph/KeyValuePairs:

Key-Value-Pairs
===============

.. todo:: GRAPH: setting / getting a vertex's KVPs

.. todo:: GRAPH: setting / getting an edge's KVPs

.. _STRUCT/Graph/Inbound:

Inbound Edges
=============

.. todo:: GRAPH: inbound edges


.. _STRUCT/Graph/Outbound:

Outbound Edges
==============

.. todo:: GRAPH: outbound edges



.. _STRUCT/Graph/GraphRef:

Graph Reference
===============

.. todo:: GRAPH: reference to the graph


.. _STRUCT/Graph/EntryPoints:

Entry and Exit Points
=====================

An *entry point* is a vertex, where a graph starts, like a state machine's start state or a control flow graph's entry
block; an *exit point* is a vertex, where it ends. Unlike a root (:attr:`~pyTooling.Graph.Vertex.IsRoot`, no inbound
edges) or a leaf (:attr:`~pyTooling.Graph.Vertex.IsLeaf`, no outbound edges), they are named, not derived from the
edges: a start state, which the states return to, has inbound edges. A graph or subgraph names them in
:attr:`~pyTooling.Graph.BaseGraph.EntryPoints` and :attr:`~pyTooling.Graph.BaseGraph.ExitPoints`, assigned as an
iterable of its own vertices, or ``None``, if they aren't known. Each property returns a read-only view in the
assigned order, so an assignment is the only way to change them. :attr:`~pyTooling.Graph.Vertex.IsEntryPoint` and
:attr:`~pyTooling.Graph.Vertex.IsExitPoint` look a vertex up in the entry and exit points of its graph or subgraph.

.. code-block:: python

   graph = Graph()
   idle, read, done = (Vertex(vertexID=name, graph=graph) for name in ("Idle", "Read", "Done"))
   idle.EdgeToVertex(read)
   read.EdgeToVertex(idle)
   read.EdgeToVertex(done)

   graph.EntryPoints = [idle]
   graph.ExitPoints = [done]

   print(idle.IsEntryPoint, idle.IsRoot)   # True False

Deleting a vertex removes it from both lists. :meth:`~pyTooling.Graph.Graph.CopyVertices` carries them to the copies,
and :mod:`~pyTooling.Graph.GraphML` writes them as boolean data items ``entryPoint`` and ``exitPoint``.


.. _STRUCT/Graph/TransitiveReduction:

Transitive Reduction
====================

An edge from ``A`` to ``C`` is *implied*, if ``C`` is reachable from ``A`` through another vertex as well - e.g. by the
edges ``A → B`` and ``B → C``. :meth:`~pyTooling.Graph.BaseGraph.IterateTransitiveEdges` yields every implied edge,
and :meth:`~pyTooling.Graph.BaseGraph.RemoveTransitiveEdges` removes them. What remains is the graph's *transitive
reduction*: every vertex stays reachable from every vertex it was reachable from before, by the fewest edges. A graph
with a cycle has no unique reduction and raises :exc:`~pyTooling.Graph.CycleError`.

Only the edges of the graph it is called on are considered. A subgraph's edges are registered on the subgraph, so a
subgraph is reduced by calling the method on it.

.. code-block:: python

   graph = Graph()
   a, b, c = (Vertex(vertexID=name, graph=graph) for name in "ABC")
   a.EdgeToVertex(b)
   b.EdgeToVertex(c)
   a.EdgeToVertex(c)                    # implied by A -> B -> C

   graph.RemoveTransitiveEdges()

   for subgraph in graph.Subgraphs:
     subgraph.RemoveTransitiveEdges()

:meth:`~pyTooling.Graph.BaseGraph.IterateTransitiveEdges` yields an edge as soon as it is found, so it can be removed
while iterating. :meth:`~pyTooling.Graph.BaseGraph.IterateTransitiveEdgesWithPath` yields each edge with the path
implying it, a tuple of vertices along direct edges.

Instead of removing them, :meth:`~pyTooling.Graph.BaseGraph.AnnotateTransitiveEdges` marks the edges: every edge's
:attr:`~pyTooling.Graph.BaseEdge.Kind` becomes :attr:`EdgeKind.Direct <pyTooling.Graph.EdgeKind.Direct>` or
:attr:`EdgeKind.Transitive <pyTooling.Graph.EdgeKind.Transitive>`. The graph keeps every edge, and a consumer - e.g. a
renderer drawing implied edges dashed - tells them apart. With ``keyName``, a transitive edge also gets the path
implying it as a key-value-pair: the vertices from its source to its destination, along direct edges. The key
``"transitive.path"`` is a good choice; without ``keyName``, no path is computed.

.. code-block:: python

   graph.AnnotateTransitiveEdges(keyName="transitive.path")

   for edge in graph.IterateEdges():
     if edge.Kind is EdgeKind.Transitive:
       path = [vertex.ID for vertex in edge["transitive.path"]]
       print(edge.Source.ID, edge.Destination.ID, path)   # A C ['A', 'B', 'C']

An edge's kind is given when it is created - :attr:`EdgeKind.Default <pyTooling.Graph.EdgeKind.Default>`, unless
``edgeKind`` states another one - and a link's likewise with ``linkKind`` and
:class:`~pyTooling.Graph.LinkKind`. A kind may be a member of an enumeration of the user's own, e.g.
``a.EdgeToVertex(c, edgeKind=Dependency.Implied)`` or ``graph.AnnotateTransitiveEdges(directKind=Dependency.Needed,
transitiveKind=Dependency.Implied)``.


.. _STRUCT/Graph/Delete:

Deleting a Graph
================

The elements of a graph reference each other: a vertex its graph and its edges, an edge its vertices, a component its
vertices and each vertex its component. These are *reference cycles*, so when the last reference to a graph is
dropped, Python's reference counting can't free it. The memory is freed only by the cyclic garbage collector
(:mod:`gc`), which runs from time to time, or when a program calls :func:`gc.collect`. A full collection visits every
object of the program, not only the graph.

:meth:`~pyTooling.Graph.Graph.Delete` deletes all subgraphs, views, components, vertices, edges and links of a graph
and disconnects them from each other. Afterwards, nothing but the program's own references keeps them alive, so
reference counting frees them as soon as these are dropped. The graph itself is empty and can be filled again.

.. code-block:: python

   graph = Graph()
   a, b, c = (Vertex(vertexID=name, graph=graph) for name in "ABC")
   a.EdgeToVertex(b)
   b.EdgeToVertex(c)

   ...                    # use the graph

   graph.Delete()
   del graph, a, b, c     # freed now, not at the next garbage collection

Deleting pays off where a program replaces a large graph while it keeps running, e.g. when it analyzes its input
again. A vertex's value isn't deleted: if it references its vertex, the program clears that reference itself.


.. _STRUCT/Graph/Export:

Export
******

A graph is written for other tools by two modules with the same structure: a data model of the format's elements,
filled with ``FromGraph()`` from a :class:`~pyTooling.Graph.Graph` or with ``FromTree()`` from a tree of
:class:`~pyTooling.Tree.Node`, and written as text.

* :mod:`pyTooling.Graph.GraphML` writes a GraphML document, read by tools like yEd or Gephi. GraphML requires a node
  ID, so a vertex or tree node without an ID gets a generated one, like in DOT.
* :mod:`pyTooling.Graph.GraphViz` writes Graphviz' DOT language, drawn by :program:`dot` or by
  :mod:`sphinx.ext.graphviz` in a documentation.


.. _STRUCT/Graph/Export/GraphViz:

Graphviz (DOT)
==============

:class:`~pyTooling.Graph.GraphViz.Graph` is the document Graphviz reads.
:meth:`~pyTooling.Graph.GraphViz.Graph.FromGraph` turns every subgraph into a cluster of its vertices, every vertex into
a node labelled with its value, every edge into an edge, and a link between two subgraphs into a dashed edge. A vertex
without an ID gets a generated identifier.

.. code-block:: python

   from pyTooling.Graph          import Graph, Vertex
   from pyTooling.Graph.GraphViz import Graph as DotGraph

   graph = Graph(name="Example")
   a, b = Vertex(vertexID="A", value="first", graph=graph), Vertex(vertexID="B", graph=graph)
   a.EdgeToVertex(b)

   dot = DotGraph(attributes={"rankdir": "LR"})
   dot.NodeDefaults["shape"] = "box"
   dot.FromGraph(graph)
   print(dot)

.. code-block:: text

   digraph "Example" {
     rankdir="LR";
     node [shape="box"];
     "A" [label="first"];
     "B";
     "A" -> "B";
   }

Every element takes its attributes as a mapping in parameter ``attributes`` and gives access to them with dictionary
syntax - ``node["color"] = "red"`` - and a value is written by its type: a text quoted, a number as it is, a boolean as
``true``/``false``. Labels with structure are :class:`~pyTooling.Graph.GraphViz.RecordLabel` (the fields of a
``record`` node, e.g. a type and its members) and :class:`~pyTooling.Graph.GraphViz.HTMLLabel` (HTML-like markup); each
escapes what it is given.

What an element becomes is decided by ``_ConvertVertex()``, ``_ConvertEdge()``, ``_ConvertLink()``,
``_ConvertSubgraph()`` and ``_ConvertTreeNode()``. A derived class overrides them to add its own labels and attributes:

.. code-block:: python

   class TypeGraph(DotGraph):
     def _ConvertVertex(self, vertex: Vertex, identifier: str) -> Node:
       return Node(identifier, RecordLabel([vertex.ID, vertex["members"]], flipped=True), {"shape": "record"})


.. _STRUCT/Graph/Layout:

Layout and Drawing
******************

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


.. _STRUCT/Graph/Layout/Layered:

Layered Layout
==============

:class:`~pyTooling.Graph.Layout.Layered.LayeredLayout` puts the vertices into ranks, so every edge points from a rank
to a later one, in the style of Sugiyama, Tagawa and Toda. It fits graphs, whose edges express an order:
dependencies, a compile order, a design hierarchy, a control flow. A rank is what the literature also calls a layer or
level; the name follows Graphviz (``rank``, ``rankdir``, ``ranksep``) and avoids the layers of a drawing.

1. **Cycle breaking:** edges of cycles are reversed, until no cycle is left. By default, a depth-first search reverses
   the edges back to a vertex on its path (Gansner, Koutsofios, North and Vo), so a cycle is drawn from where the graph
   starts: the search starts at the graph's :ref:`entry points <STRUCT/Graph/EntryPoints>`, then at the vertices
   without inbound edges, then at the first vertex not reached yet. An entry point is only where the search starts: it
   reverses no edge outside a cycle and goes to the rank the rank assignment gives it. Parameter ``cycleBreaking``
   chooses :attr:`~pyTooling.Graph.Layout.Layered.CycleBreaking.Greedy` instead (greedy heuristic of Eades, Lin and
   Smyth): it reverses fewer edges, but knows no start and ignores the entry points. A directed acyclic graph keeps all
   its edges. A reversed edge is still drawn from its source to its destination, against the direction of the ranks
   (:attr:`~pyTooling.Graph.Layout.EdgeRoute.IsReversed`).
2. **Rank assignment:** by default, the ranks, for which the edges span as few ranks as possible in total (network
   simplex of Gansner, Koutsofios, North and Vo); a vertex with as many inbound as outbound edges then goes to a rank
   with fewer vertices. Parameter ``ranking`` chooses :attr:`~pyTooling.Graph.Layout.Layered.Ranking.LongestPath`
   instead: a vertex goes into the rank after its deepest predecessor, then moves between its predecessors and
   successors, while that shortens its edges in total. With parameter ``exitPointRanking`` set to
   :attr:`~pyTooling.Graph.Layout.Layered.ExitPointRanking.Last`, the graph's
   :ref:`exit points <STRUCT/Graph/EntryPoints>` without outbound edges after the cycle breaking go to the last rank,
   like Graphviz' ``rank=sink``; an exit point with outbound edges keeps its rank.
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
:class:`~pyTooling.Graph.Layout.Layered.CycleBreaking`, :class:`~pyTooling.Graph.Layout.Layered.Ranking`,
:class:`~pyTooling.Graph.Layout.Layered.NodePlacement` and :class:`~pyTooling.Graph.Layout.Layered.EdgeRouting`, the
font and padding sizing the boxes, the spacings between boxes, ranks, long edges, tracks and ports, the channel margin
(distance of the outer tracks from the ranks) and components, and the number of crossing reduction sweeps.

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
=====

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
=================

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
=================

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
===================

:meth:`CanvasBuilder.Build() <pyTooling.Graph.Layout.Drawing.CanvasBuilder.Build>` returns a canvas, whose y-axis
points down, as large as the layout plus a margin. Each edge becomes a group of a
:class:`~pyTooling.Cartesian2D.Drawing.Polyline`, an arrowhead :class:`~pyTooling.Cartesian2D.Drawing.Polygon` and a
dot (:class:`~pyTooling.Cartesian2D.Drawing.Circle`) per junction of its bus, each vertex a
:class:`~pyTooling.Cartesian2D.Drawing.Rectangle` with its :ref:`label <STRUCT/Cartesian2D/Label>` and its ports. The
edges come first, so the boxes are drawn on top of them; each group's or rectangle's value is its edge or vertex. All of
them are in the canvas' coordinates: a coordinate of the layout plus the margin's shift.

A vertex' rectangle has an :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` with the ID ``"label"``, which writes the
vertex' label in the layout's font, centered in the box (:attr:`AreaLabelPlacement.Center
<pyTooling.Cartesian2D.Shapes.AreaLabelPlacement.Center>`). It has a :ref:`port <STRUCT/Cartesian2D/Port>`
(:class:`~pyTooling.Cartesian2D.Shapes.Port`) per port the layout placed on its box, at the position relative to the
box' top left corner (the rectangle's :attr:`~pyTooling.Cartesian2D.Shapes.PortsMixin.ReferencePoint`) and with the
outward normal of its side as :attr:`~pyTooling.Cartesian2D.Shapes.Port.Direction`:

* a named port by its name, also if no edge uses it, and
* an end of an edge at no named port by the tuple ``(edge, EdgeEnd.Source)`` or ``(edge, EdgeEnd.Destination)``
  (:class:`~pyTooling.Graph.Layout.EdgeEnd`).

An edge's line starts at its source's port and its arrowhead's tip is at its destination's port: both points are copies
of the ports' :attr:`~pyTooling.Cartesian2D.Shapes.Port.AbsolutePosition`. A segment of the line is horizontal or
vertical, where the route's segment is. A drawer adding its own lines finds the connection points of a vertex at its
rectangle:

.. code-block:: python

   shapes = {shape.Value: shape for shape in canvas.Children if isinstance(shape.Value, Vertex)}

   for route in layout.Routes:
     if route.SourcePort is None:
       port = shapes[route.Edge.Source].Ports[(route.Edge, EdgeEnd.Source)]
     else:
       port = shapes[route.Edge.Source].Ports[route.SourcePort.Name]

     print(port.AbsolutePosition, port.Direction)

The styles are keyword parameters of the builder (strokes, fills, arrowhead and junction size). A derived class styles
each element by overriding ``_VertexStroke()``, ``_VertexFill()``, ``_LabelFill()`` or ``_EdgeStroke()``, and draws a
marker at a port, like a pin, by overriding ``_PortMarker()``, which returns a new shape per port, or ``None`` (the
default) for no marker:

.. code-block:: python

   from pyTooling.Cartesian2D         import Point2D
   from pyTooling.Cartesian2D.Drawing import Fill, RGBAColor, Square

   class KindBuilder(CanvasBuilder):
     def _VertexFill(self, placement: VertexPlacement) -> Fill:
       if placement.Vertex["kind"] == "package":
         return Fill(RGBAColor(210, 230, 255))

       return Fill(RGBAColor(220, 255, 220))

     def _PortMarker(self, placement: VertexPlacement, portID: Hashable, side: PortSide) -> Nullable[Square]:
       if placement.Ports is None or portID not in placement.Ports:
         return None

       return Square(Point2D(-2, -2), Point2D(2, -2), Point2D(2, 2), Point2D(-2, 2), fill=Fill(RGBAColor(0, 0, 0)))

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


.. _STRUCT/Graph/Competitors:

Competing Solutions
*******************

Compared to :gh:`NetworkX <networkx/networkx>` and :gh:`igraph <igraph/python-igraph>`, this implementation provides an
object-oriented API.

.. _STRUCT/Graph/NetworkX:

NetworkX
========

.. rubric:: Disadvantages

* Many operations are executed on the graph, but not on vertex/node objects or edge objects.
* Algorithms are provided as functions instead of methods.
* Vertices are created implicitly.
* ...

.. rubric:: Standoff

* Arbitrary data can be attached to edges.
* ...

.. rubric:: Advantages

* A huge variety of algorithms is provided.
* ...

.. code-block:: python

   import networkx as nx
   G = nx.Graph()
   G.add_edge("A", "B", weight=4)
   G.add_edge("B", "D", weight=2)
   G.add_edge("A", "C", weight=3)
   G.add_edge("C", "D", weight=4)
   nx.shortest_path(G, "A", "D", weight="weight")


.. _STRUCT/Graph/igraph:

igraph
======

.. todo:: GRAPH::igraph write example and demonstrate missing OOP API.

.. rubric:: Disadvantages

* ...

.. rubric:: Standoff

* ...

.. rubric:: Advantages

* ...

.. code-block:: python

   # add code here
