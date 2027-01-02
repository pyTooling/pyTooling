.. _STRUCT/Graph:

Graph
#####

The :mod:`pyTooling.Graph` package provides a directed graph data structure with an object-oriented API. Section
:ref:`STRUCT/Graph/Competitors` compares it to :ref:`NetworkX <STRUCT/Graph/Competitors/NetworkX>` and
:ref:`igraph <STRUCT/Graph/Competitors/igraph>`.

.. #contents:: Table of Contents
   :local:
   :depth: 2

.. rubric:: Example Graph:
.. pytooling:canvas::
   :caption: A directed graph with cycles and self-edges.

   from GraphDrawing import drawExampleGraph

   canvas = drawExampleGraph()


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



.. toctree::
   :hidden:

   Layout
   LayoutPipeline
   Router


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
* A graph can be split into its :ref:`strongly connected components <STRUCT/Graph/StronglyConnectedComponents>`: its
  cycles are found, and a graph with cycles is ordered too.
* A graph, or a part of it, can be :ref:`laid out <STRUCT/Graph/Layout>` in ranks (layers) and drawn on a canvas.
* A :ref:`connector router <STRUCT/Graph/Router>` routes connectors and nets around boxes placed anywhere.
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
  are :term:`Graphviz`', :term:`yEd`'s or another tool's job, which reads a graph :ref:`exported <STRUCT/Graph/Export>`
  to GraphML or Graphviz' DOT language.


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


.. _STRUCT/Graph/StronglyConnectedComponents:

Strongly Connected Components (SCC)
===================================

Method :meth:`~pyTooling.Graph.BaseGraph.IterateStronglyConnectedComponents` splits a graph into its
:term:`strongly connected components <Strongly Connected Component>` and yields the vertices of every component as a
tuple.

.. pytooling:canvas::
   :caption: A directed graph with three strongly connected components (frames), but one weakly connected component.

   from GraphDrawing import drawGraph

   canvas = drawGraph(
     {name: name for name in "ABCDEF"},
     (
       ("A", "B"), ("B", "C"), ("C", "A"), ("C", "D"), ("D", "E"), ("E", "F"),
       ("F", "E")
     ),
     entryPoints=("A", ),
     groups={"A": "3.", "B": "3.", "C": "3.", "D": "2.", "E": "1.", "F": "1."}
   )

.. code-block:: python

   graph = Graph()
   a, b, c, d, e, f = (Vertex(vertexID=name, graph=graph) for name in "ABCDEF")
   for source, destination in ((a, b), (b, c), (c, a), (c, d), (d, e), (e, f), (f, e)):
     source.EdgeToVertex(destination)

   for component in graph.IterateStronglyConnectedComponents():
     print([vertex.ID for vertex in component])
   # ['E', 'F']
   # ['D']
   # ['A', 'B', 'C']

A component is yielded after every other component its outbound edges lead to - the numbers in the figure. That's the
direction of :meth:`~pyTooling.Graph.BaseGraph.IterateTopologically`: if an edge points from a vertex to its dependency,
dependencies come first and the roots come last. A graph without cycles yields single vertices in a topological order;
a graph with cycles, for which :meth:`~pyTooling.Graph.BaseGraph.IterateTopologically` raises a
:exc:`~pyTooling.Graph.CycleError`, is ordered except for the vertices within a component. These are in the graph's own
order: vertices without an ID, then vertices with an ID, both in insertion order.

A component with more than one vertex contains at least one cycle. A vertex with an edge to itself is a cycle too, but
its component has a single vertex:

.. code-block:: python

   for component in graph.IterateStronglyConnectedComponents():
     if len(component) > 1 or component[0].HasEdgeToDestination(component[0]):
       print("cycle:", [vertex.ID for vertex in component])
   # cycle: ['E', 'F']
   # cycle: ['A', 'B', 'C']

Two filter functions restrict the graph: ``vertexPredicate`` skips vertices with their edges, ``edgePredicate`` skips
edges, e.g. all edges not stating a dependency. A skipped edge doesn't close a cycle, but its vertices are still
iterated. The vertices of a :class:`~pyTooling.Graph.View` are selected by ``view.Vertices.__contains__``. As for the
transitive reduction, a subgraph has its own components, and links aren't followed.

.. code-block:: python

   components = graph.IterateStronglyConnectedComponents(edgePredicate=lambda edge: edge.Destination is not a)
   print([[vertex.ID for vertex in component] for component in components])   # [['E', 'F'], ['D'], ['C'], ['B'], ['A']]

:meth:`~pyTooling.Graph.BaseGraph.IsStronglyConnected` checks if all vertices of a graph are in one component:

.. code-block:: python

   print(graph.IsStronglyConnected())   # False

.. note::

   A :class:`~pyTooling.Graph.Component` in :attr:`Graph.Components <pyTooling.Graph.Graph.Components>` is a
   :term:`weakly connected component <Weakly Connected Component>`. The graph maintains them while vertices, edges and
   links are added. The graph above has one weakly connected component, but three strongly connected components.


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

* :mod:`pyTooling.Graph.GraphML` writes a GraphML document, read by tools like yEd or :term:`Gephi`. GraphML requires a
  node ID, so a vertex or tree node without an ID gets a generated one, like in DOT.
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


.. _STRUCT/Graph/Competitors:

Competing Solutions
*******************

This implementation provides an object-oriented API: a vertex and an edge are objects of their own, which the program
keeps, and algorithms are methods of the graph or of a vertex. The packages below come from network analysis: they offer
far more algorithms, and address a vertex by a key or a number.


.. _STRUCT/Graph/Competitors/NetworkX:

NetworkX
========

Source: :gh:`NetworkX <networkx/networkx>`, on PyPI as :pypi:`networkx`. Version 3.7, compared in January 2027.

.. rubric:: Disadvantages

* Many operations are executed on the graph, but not on vertex/node objects or edge objects.
* Algorithms are provided as functions instead of methods.
* Vertices are created implicitly. So a misspelled name in ``add_edge()`` creates a further vertex.
* A graph has no nested subgraphs, which are connected by links.

.. rubric:: Standoff

* Arbitrary data can be attached to the graph, to vertices and to edges.
* Any hashable object can identify a vertex.
* A graph is written as GraphML or, by a further package, in Graphviz' DOT language.
* It's written in Python, and needs no other package for its basic functions.

.. rubric:: Advantages

* A huge variety of algorithms is provided, e.g. flows, centralities, communities and isomorphisms.
* It supports undirected graphs, too.
* It reads graphs from files, e.g. GraphML, GEXF, GML or JSON, and has generators for well-known graphs.
* A graph can be created from and converted to arrays and tables of NumPy, SciPy and pandas.
* An algorithm can be executed by another package (backend), e.g. on a graphics card, without changing the program.

.. rubric:: Example

The shortest path from ``A`` to ``D`` in NetworkX:

.. code-block:: python

   import networkx as nx
   G = nx.Graph()
   G.add_edge("A", "B", weight=4)
   G.add_edge("B", "D", weight=2)
   G.add_edge("A", "C", weight=3)
   G.add_edge("C", "D", weight=4)
   nx.shortest_path(G, "A", "D", weight="weight")

The same with pyTooling, as a directed graph:

.. code-block:: python

   from pyTooling.Graph import Graph, Vertex

   graph = Graph(name="Example")
   a = Vertex(vertexID="A", graph=graph)
   b = a.EdgeToNewVertex(vertexID="B", edgeWeight=4).Destination
   c = a.EdgeToNewVertex(vertexID="C", edgeWeight=3).Destination
   d = b.EdgeToNewVertex(vertexID="D", edgeWeight=2).Destination
   c.EdgeToVertex(d, edgeWeight=4)

   for vertex, distance in a.ShortestPathToByWeight(d):
     print(vertex.ID, distance)


.. _STRUCT/Graph/Competitors/igraph:

igraph
======

Source: :gh:`igraph <igraph/python-igraph>`, on PyPI as :pypi:`igraph`. Version 1.0.0, compared in January 2027.

.. rubric:: Disadvantages

* A vertex and an edge are numbers. The objects ``Vertex`` and ``Edge`` refer to such a number. If a vertex is deleted,
  the following vertices get new numbers, so an object kept by the program refers to another vertex.
* It's a compiled extension written in C, so it needs a wheel for the platform or a C compiler.
* The license is GPL, while this package has the Apache License 2.0.

.. rubric:: Standoff

* Arbitrary data can be attached to the graph, to vertices and to edges.
* A vertex offers operations as methods, e.g. ``successors()``, ``predecessors()`` and ``get_shortest_paths()``.
* A graph is written as GraphML or in Graphviz' DOT language.

.. rubric:: Advantages

* A huge variety of algorithms is provided, e.g. flows, centralities, communities and isomorphisms. They are written in
  C.
* Vertices and edges are selected by their attributes, e.g. ``graph.vs.select(age_gt=30)``.
* It supports undirected graphs, too.
* It reads graphs from files, e.g. GraphML, GML or Pajek.
* It has many layouts, and plots a graph with Cairo, matplotlib or plotly.

.. rubric:: Example

.. code-block:: python

   from igraph import Graph
   graph = Graph(directed=True)
   graph.add_vertices(["A", "B", "C", "D"])
   graph.add_edges([("A", "B"), ("B", "D"), ("A", "C"), ("C", "D")], attributes={"weight": [4, 2, 3, 4]})
   graph.vs.find(name="A").get_shortest_paths(to="D", weights="weight")   # the numbers of the vertices on the path
