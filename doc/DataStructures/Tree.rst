.. _STRUCT/Tree:

Tree
####

The :mod:`pyTooling.Tree` package provides fast and simple tree data structure based on a single
:class:`~pyTooling.Tree.Node` class.

.. hint::

   Building a tree is twice as fast as with :gh:`anytree <c0fec0de/anytree>` and :gh:`itertree <BR1py/itertree>`, and
   more than four times as fast as with :gh:`treelib <caesar0301/treelib>`. See :ref:`STRUCT/Tree/Competitors`.

.. #contents:: Table of Contents
   :local:
   :depth: 3

.. rubric:: Example Tree:
.. pytooling:canvas::
   :caption: Root of the current node is marked in blue.

   from GraphDrawing import drawFamilyTree

   canvas = drawFamilyTree(root=("root", ))

.. rubric:: Comprehensive Example:

The following example code demonstrates a few features in a compact form:

.. code-block:: python

   # Create a new tree by creating a root node (no parent reference)
   root = Node(value="OSVVM Regression Tests")

   # Construct the tree top-down
   lib = Node(value="Utility Library", parent=root)

   # Another standalone node with unique ID (actually an independent tree)
   common = Node(nodeID=5, value="Common")

   # Construct bottom-up
   axi = Node(value="AXI")
   axiCommon = Node(value="AXI4 Common")
   axi.AddChild(axiCommon)

   # Group nodes and handover children at node creation time
   vcList = [common, axi]
   vcs = Node(value="Verification Components", parent=root, children=vcList)

   # Add multiple nodes at once
   axiProtocols = (
     Node(value="AXI4-Stream"),
     Node(value="AXI4-Lite"),
     Node(value="AXI4")
   )
   axi.AddChildren(axiProtocols)

   # Create another standalone node and attach it later to a tree.
   uart = Node(value="UART")
   uart.Parent = vcs

The presented code will generate this tree:

.. tree::

   - OSVVM Regression Tests
     - Utility Library
     - Verification Components
       - Common
       - AXI
         - AXI4 Common
         - AXI4-Stream
         - AXI4-Lite
         - AXI4
       - UART


.. _STRUCT/Tree/Features:

Features
********

* Fast and simple tree data structure based on a single :class:`~pyTooling.Tree.Node` class.
* A tree can be constructed top-down and bottom-up.
* A node can have a unique ID.
* A node knows its level (distance from root).
* A node can have a value.
* A node can store key-value-pairs via dictionary syntax.
* A node has a reference to its parent node.
* A node can add and remove children; a removed child takes its subtree along.
* A tree no longer needed can be deleted, so its memory is freed without waiting for the garbage collector.
* A node has a reference to the root node in a tree (representative node).
* Rendering to simple ASCII art for debugging purposes.


.. _STRUCT/Tree/MissingFeatures:

Missing Features
================

* Insert a node (currently, only add/append is supported).
* Move a node in same hierarchy level.
* Move node to a different level/node in the same tree in a single operation.
* Allow node deletion.


.. _STRUCT/Tree/PlannedFeatures:

Planned Features
================

* Allow filters (predicates) in generators to allow node filtering.
* Tree export to formats like GraphML, ...
* Export the tree data structure to file the YAML format.
* Allow nodes to have tags and group nodes by tags.
* Allow nodes to link to other nodes (implement proxy behavior?)


.. _STRUCT/Tree/RejectedFeatures:

Out of Scope
============

* Preserve or recover the tree data structure before an erroneous operation caused an exception and aborted a tree
  modification, which might leave the tree in a corrupted state.
* Export the tree data structure to various file formats like JSON, TOML, ...
* Import a tree data structure from various file formats like JSON, YAML, TOML, ...
* Tree visualization or rendering to complex formats like :term:`Graphviz`, Mermaid, ...


.. _STRUCT/Tree/ByFeature:

By Feature
**********

.. danger::

   Accessing internal fields of a node is strongly not recommended for users, as it might lead to a corrupted tree data
   structure. If a power-user wants to access these fields, feel free to use them for achieving a higher performance,
   but you got warned 😉.


.. _STRUCT/Tree/ID:

Unique ID
=========

A node can be created with a unique ID when the object is created. Afterwards, the :attr:`~pyTooling.Tree.Node.ID` is
a readonly property. Any hashable object can be used as an ID. The ID must be unique per tree. If trees are merged or
nodes are added to an existing tree, the newly added node's ID(s) are checked and might cause an exception.

.. code-block:: python

   # Create node with unique ID 5
   node = Node(nodeID=5)

   # Read a node's ID
   nodeID = node.ID


.. _STRUCT/Tree/Level:

Level
=====

Each node has a level describing the distance from :term:`root node <root>`. It can be accessed via the read-only
property :attr:`~pyTooling.Tree.Node.Level`.

The root node has a level of ``0``, children of root have a level of ``1``, and so on.

.. code-block:: python

   # Create node
   root = Node(nodeID=0)
   node2 = Node(nodeID=1, parent=root)

   # Read a node's level
   nodeLevel = node2.Level


.. _STRUCT/Tree/Value:

Value
=====

A node's value can be given at node creating time or it can be set ant any later time via property
:attr:`~pyTooling.Tree.Node.Value`. Any data type is accepted. The internally stored value can be retrieved by the
same property. If a node's string representation is requested via :meth:`~pyTooling.Tree.Node.__str__` and a node's
value isn't None, then the value's string representation is returned.

.. code-block:: python

   # Create node with value 5
   node = Node(value=5)

   # Set or change a node's value
   node.Value = 10

   # Access a node's Value
   value = node.Value


.. _STRUCT/Tree/KeyValuePairs:

Key-Value-Pairs
===============

Besides a :ref:`unique ID <STRUCT/Tree/ID>` and a :ref:`value <STRUCT/Tree/Value>`, each node can hold an arbitrary set
of key-value-pairs.

.. code-block:: python

   # Create node
   node = Node()

   # Create or update a key-value-pair
   node["key"] = value

   # Access a value by key
   value = node["key"]

   # Delete a key-value-pair
   del node["key"]

   # Check for a key, count the pairs, iterate the keys
   if "key" in node: ...
   count = len(node)
   for key in node: ...

``in``, :pycode:`len(node)` and iterating a node address the key-value-pairs, not the :ref:`children
<STRUCT/Tree/Children>`.


.. _STRUCT/Tree/Parent:

Parent Reference
================

Each node has a reference to its :term:`parent node <parent>`. In case, the node is the :term:`root node <root>`, the
parent reference is :data:`None`. The parent-child relation can be set at node creation time, or a parent can be assigned to a node at any later time via
property :attr:`~pyTooling.Tree.Node.Parent`. The same property can be used to retrieve the current parent reference.

.. code-block:: python

   # Create node without parent relation ship (root node)
   root = Node(nodeID=0)

   # Create a node add directly attach it to an existing tree
   node = Node(nodeID=1, parent=root)

   # Access a node's parent
   parent = node.Parent

Merging Trees
-------------

In case, two trees were created (a single node is already a minimal tree), trees get merged if one tree's root node is
assigned a parent relationship.

.. code-block:: python

   # Create a tree with a single node
   root = Node(nodeID=0)

   # Create a second minimalistic tree
   otherTree = Node(nodeID=100)

   # Set parent relationship and merge trees
   otherTree.Parent = root

.. seealso::

   See :ref:`STRUCT/Tree/Merging` for more details.

Splitting Trees
---------------

In case, a node within a tree's hierarchy is updated with respect to it's parent relationship to :data:`None`, then
the tree gets split into 2 trees.

.. code-block:: python

   # Create a tree of 4 nodes
   root1 = Node(nodeID=0)
   node1 = Node(nodeID=1, parent=root1)

   root2 = Node(nodeID=2, parent=node1)
   node3 = Node(nodeID=3, parent=root2)

   # Split the tree between node1 and root2
   root2.Parent = None

A parent node can remove its children, too: :meth:`~pyTooling.Tree.Node.RemoveChild` removes one child and
:meth:`~pyTooling.Tree.Node.RemoveChildren` removes several, the counterparts of :meth:`~pyTooling.Tree.Node.AddChild`
and :meth:`~pyTooling.Tree.Node.AddChildren`. Each removed child takes its subtree along and becomes the root node of
its own tree.

.. code-block:: python

   # Split the tree between node1 and root2
   node1.RemoveChild(root2)

   # Remove all children of root1
   root1.RemoveChildren(root1.GetChildren())

.. seealso::

   See :ref:`STRUCT/Tree/Splitting` for more details.

Moving a branch in same tree
----------------------------

.. todo:: TREE::Parent::move-branch in same tree - needs also testcases

Moving a branch to another tree
-------------------------------

.. todo:: TREE::Parent::move-branch into another tree - needs also testcases


.. _STRUCT/Tree/Root:

Root Reference
==============

Each node has a reference to the tree's :term:`root node <root>`. The root node can also be considered the
representative node of a tree and can be accessed via read-only property :attr:`~pyTooling.Tree.Node.Root`.

When a node is assigned a new parent relation and this parent is a node in another tree, the root reference will change.
(A.k.a. moving a branch to another tree.)

The root node of a tree contains tree-wide data structures like the list of unique IDs
(:attr:`~pyTooling.Tree.Node._nodesWithID`, :attr:`~pyTooling.Tree.Node._nodesWithoutID`). By utilizing the root
reference, each node can access these data structures by just one additional reference hop.

.. code-block:: python

   # Create a simple tree
   root = Node()
   nodeA = Node(parent=root)
   nodeB = Node(parent=root)

   # Check if nodeA and nodeB are in same tree
   isSameTree = nodeA is nodeB


.. _STRUCT/Tree/Path:

Path
====

The property :attr:`~pyTooling.Tree.Node.Path` returns a tuple describing the path top-down from root node to the
current node.

.. code-block:: python

   # Create a simple tree representing directories
   root = Node(value="C:")
   dir = Node(value="temp", parent=root)
   file = Node(value="test.log", parent=dir)

   # Convert a path to string
   path = "\".join(file.Path)

While the tuple returned by :attr:`~pyTooling.Tree.Node.Path` can be used in an iteration (e.g. a for-loop), also a
generator is provided by method :meth:`~pyTooling.Tree.Node.GetPath` for iterations.

.. code-block:: python

   # Create a simple tree representing directories
   root = Node(value="C:")
   dir = Node(value="temp", parent=root)
   file = Node(value="test.log", parent=dir)

   # Render path from root to node with indentations to ASCII art
   for level, node in enumerate(file.GetPath()):
     print(f"{'  '*level}'\-'{node}")

   # \-C:
   #   \-temp
   #     \-test.log


.. _STRUCT/Tree/Ancestors:

Ancestors
=========

The method :meth:`~pyTooling.Tree.Node.GetAncestors` returns a generator to traverse bottom-up from current node to
the root node. If the top-down direction is needed, see :ref:`STRUCT/Tree/Path` for more details.

+-----------------------------------------------------+---------------------------------------------------------------------------------------------------------------------+
| Python Code                                         | Diagram                                                                                                             |
+=====================================================+=====================================================================================================================+
| .. rubric:: Tree Construction:                      | .. pytooling:canvas::                                                                                               |
| .. code-block:: python                              |                                                                                                                     |
|                                                     |    from GraphDrawing import drawFamilyTree                                                                          |
|    # Create an example tree                         |                                                                                                                     |
|    root =        Node(nodeID=0)                     |    canvas = drawFamilyTree(root=("root", ), marked=("dots", "grandParent", "parent"))                               |
|    dots =        Node(nodeID=1, parent=root)        |                                                                                                                     |
|    grandUncle =  Node(nodeID=2, parent=dots)        |                                                                                                                     |
|    grandParent = Node(nodeID=3, parent=dots)        |                                                                                                                     |
|    grandAunt =   Node(nodeID=4, parent=dots)        |                                                                                                                     |
|    uncle =       Node(nodeID=5, parent=grandParent) |                                                                                                                     |
|    parent =      Node(nodeID=6, parent=grandParent) |                                                                                                                     |
|    aunt =        Node(nodeID=7, parent=grandParent) |                                                                                                                     |
|    sibling1 =    Node(nodeID=8, parent=parent)      |                                                                                                                     |
|    me =          Node(nodeID=9, parent=parent)      |                                                                                                                     |
|    sibling2 =    Node(nodeID=10, parent=parent)     |                                                                                                                     |
|    niece1 =      Node(nodeID=11, parent=sibling1)   |                                                                                                                     |
|    nephew1 =     Node(nodeID=12, parent=sibling1)   |                                                                                                                     |
|    child1 =      Node(nodeID=13, parent=me)         |                                                                                                                     |
|    child2 =      Node(nodeID=14, parent=me)         |                                                                                                                     |
|    child3 =      Node(nodeID=15, parent=me)         |                                                                                                                     |
|    niece2 =      Node(nodeID=16, parent=sibling2)   |                                                                                                                     |
|    nephew2 =     Node(nodeID=17, parent=sibling2)   |                                                                                                                     |
|    grandChild1 = Node(nodeID=18, parent=child2)     |                                                                                                                     |
|    grandChild2 = Node(nodeID=19, parent=child2)     |                                                                                                                     |
|                                                     |                                                                                                                     |
| .. rubric:: Usage                                   |                                                                                                                     |
| .. code-block:: python                              |                                                                                                                     |
|                                                     |                                                                                                                     |
|    # Walk bottom-up all the way to root             |                                                                                                                     |
|    for node in me.GetAncestors():                   |                                                                                                                     |
|      print(node.ID)                                 |                                                                                                                     |
|                                                     |                                                                                                                     |
| .. rubric:: Result                                  |                                                                                                                     |
| .. code-block::                                     |                                                                                                                     |
|                                                     |                                                                                                                     |
|    6   # parent                                     |                                                                                                                     |
|    3   # grandparent                                |                                                                                                                     |
|    1   # ...                                        |                                                                                                                     |
|    0   # root                                       |                                                                                                                     |
+-----------------------------------------------------+---------------------------------------------------------------------------------------------------------------------+


.. _STRUCT/Tree/CommonAncestors:

Common Ancestors
----------------

If needed, method :meth:`~pyTooling.Tree.Node.GetCommonAncestors` provides a generator to iterate the common
ancestors of two nodes in a tree. It iterates from root node top-down until the common branch in the tree splits of.

+---------------------------------------------------------+---------------------------------------------------------------------------------------------------------------------+
| Python Code                                             | Diagram                                                                                                             |
+=========================================================+=====================================================================================================================+
| .. rubric:: Tree Construction:                          | .. pytooling:canvas::                                                                                               |
| .. code-block:: python                                  |                                                                                                                     |
|                                                         |    from GraphDrawing import drawFamilyTree                                                                          |
|    # Create an example tree                             |                                                                                                                     |
|    root =        Node(nodeID=0)                         |    canvas = drawFamilyTree(                                                                                         |
|    dots =        Node(nodeID=1, parent=root)            |      root=("root", ),                                                                                               |
|    grandUncle =  Node(nodeID=2, parent=dots)            |      current=("nephew1", "grandChild2"),                                                                            |
|    grandParent = Node(nodeID=3, parent=dots)            |      marked=("dots", "grandParent", "parent")                                                                       |
|    grandAunt =   Node(nodeID=4, parent=dots)            |    )                                                                                                                |
|    uncle =       Node(nodeID=5, parent=grandParent)     |                                                                                                                     |
|    parent =      Node(nodeID=6, parent=grandParent)     |                                                                                                                     |
|    aunt =        Node(nodeID=7, parent=grandParent)     |                                                                                                                     |
|    sibling1 =    Node(nodeID=8, parent=parent)          |                                                                                                                     |
|    me =          Node(nodeID=9, parent=parent)          |                                                                                                                     |
|    sibling2 =    Node(nodeID=10, parent=parent)         |                                                                                                                     |
|    niece1 =      Node(nodeID=11, parent=sibling1)       |                                                                                                                     |
|    nephew1 =     Node(nodeID=12, parent=sibling1)       |                                                                                                                     |
|    child1 =      Node(nodeID=13, parent=me)             |                                                                                                                     |
|    child2 =      Node(nodeID=14, parent=me)             |                                                                                                                     |
|    child3 =      Node(nodeID=15, parent=me)             |                                                                                                                     |
|    niece2 =      Node(nodeID=16, parent=sibling2)       |                                                                                                                     |
|    nephew2 =     Node(nodeID=17, parent=sibling2)       |                                                                                                                     |
|    grandChild1 = Node(nodeID=18, parent=child2)         |                                                                                                                     |
|    grandChild2 = Node(nodeID=19, parent=child2)         |                                                                                                                     |
|                                                         |                                                                                                                     |
| .. rubric:: Usage                                       |                                                                                                                     |
| .. code-block:: python                                  |                                                                                                                     |
|                                                         |                                                                                                                     |
|    # Walk bottom-up all the way to root                 |                                                                                                                     |
|    for node in nephew1.GetCommonAncestors(grandChild2): |                                                                                                                     |
|      print(node.ID)                                     |                                                                                                                     |
|                                                         |                                                                                                                     |
| .. rubric:: Result                                      |                                                                                                                     |
| .. code-block::                                         |                                                                                                                     |
|                                                         |                                                                                                                     |
|    0   # root                                           |                                                                                                                     |
|    1   # ...                                            |                                                                                                                     |
|    3   # grandparent                                    |                                                                                                                     |
|    6   # parent                                         |                                                                                                                     |
+---------------------------------------------------------+---------------------------------------------------------------------------------------------------------------------+


.. _STRUCT/Tree/Children:

Children
========

:term:`Children <Child>` are all direct successors of a :term:`node`.

A node object supports returning children either as a tuple via a property or as a generator via a method call.
:attr:`~pyTooling.Tree.Node.ChildCount` returns their number.

+-------------------------------+-----------------------------------------------+--------------------------------------------------+
|                               | Return a Tuple                                | Return a Generator                               |
+===============================+===============================================+==================================================+
| Children                      | :attr:`~pyTooling.Tree.Node.Children`         | :meth:`~pyTooling.Tree.Node.GetChildren`         |
+-------------------------------+-----------------------------------------------+--------------------------------------------------+
| Children and children thereof | — — — —                                       | :meth:`~pyTooling.Tree.Node.GetDescendants`      |
+-------------------------------+-----------------------------------------------+--------------------------------------------------+

+-----------------------------------------------------+---------------------------------------------------------------------------------------------------------------------+
| Python Code                                         | Diagram                                                                                                             |
+=====================================================+=====================================================================================================================+
| .. rubric:: Tree Construction:                      | .. pytooling:canvas::                                                                                               |
| .. code-block:: python                              |                                                                                                                     |
|                                                     |    from GraphDrawing import drawFamilyTree                                                                          |
|    # Create an example tree                         |                                                                                                                     |
|    root =        Node(nodeID=0)                     |    canvas = drawFamilyTree(marked=("child1", "child2", "child3"))                                                   |
|    dots =        Node(nodeID=1, parent=root)        |                                                                                                                     |
|    grandUncle =  Node(nodeID=2, parent=dots)        |                                                                                                                     |
|    grandParent = Node(nodeID=3, parent=dots)        |                                                                                                                     |
|    grandAunt =   Node(nodeID=4, parent=dots)        |                                                                                                                     |
|    uncle =       Node(nodeID=5, parent=grandParent) |                                                                                                                     |
|    parent =      Node(nodeID=6, parent=grandParent) |                                                                                                                     |
|    aunt =        Node(nodeID=7, parent=grandParent) |                                                                                                                     |
|    sibling1 =    Node(nodeID=8, parent=parent)      |                                                                                                                     |
|    me =          Node(nodeID=9, parent=parent)      |                                                                                                                     |
|    sibling2 =    Node(nodeID=10, parent=parent)     |                                                                                                                     |
|    niece1 =      Node(nodeID=11, parent=sibling1)   |                                                                                                                     |
|    nephew1 =     Node(nodeID=12, parent=sibling1)   |                                                                                                                     |
|    child1 =      Node(nodeID=13, parent=me)         |                                                                                                                     |
|    child2 =      Node(nodeID=14, parent=me)         |                                                                                                                     |
|    child3 =      Node(nodeID=15, parent=me)         |                                                                                                                     |
|    niece2 =      Node(nodeID=16, parent=sibling2)   |                                                                                                                     |
|    nephew2 =     Node(nodeID=17, parent=sibling2)   |                                                                                                                     |
|    grandChild1 = Node(nodeID=18, parent=child2)     |                                                                                                                     |
|    grandChild2 = Node(nodeID=19, parent=child2)     |                                                                                                                     |
|                                                     |                                                                                                                     |
| .. rubric:: Usage                                   |                                                                                                                     |
| .. code-block:: python                              |                                                                                                                     |
|                                                     |                                                                                                                     |
|    # Walk bottom-up all the way to root             |                                                                                                                     |
|    for node in me.GetChildren():                    |                                                                                                                     |
|      print(node.ID)                                 |                                                                                                                     |
|                                                     |                                                                                                                     |
| .. rubric:: Result                                  |                                                                                                                     |
| .. code-block::                                     |                                                                                                                     |
|                                                     |                                                                                                                     |
|    13  # child1                                     |                                                                                                                     |
|    14  # child2                                     |                                                                                                                     |
|    15  # child3                                     |                                                                                                                     |
+-----------------------------------------------------+---------------------------------------------------------------------------------------------------------------------+


.. _STRUCT/Tree/Descendants:

Descendants
===========

:term:`Descendants <Descendant>` are all direct and indirect successors of a :term:`node` (:term:`child nodes <child>`
and child nodes thereof a.k.a. :term:`grandchild`, grand-grandchildren, ...).

A node object supports returning descendants as a generator via a method call to :meth:`~pyTooling.Tree.Node.GetDescendants`,
due to the recursive behavior.

.. seealso::

   See :ref:`STRUCT/Tree/Iterating` for various other forms for iterating nodes in a tree.

+-----------------------------------------------------+---------------------------------------------------------------------------------------------------------------------+
| Python Code                                         | Diagram                                                                                                             |
+=====================================================+=====================================================================================================================+
| .. rubric:: Tree Construction:                      | .. pytooling:canvas::                                                                                               |
| .. code-block:: python                              |                                                                                                                     |
|                                                     |    from GraphDrawing import drawFamilyTree                                                                          |
|    # Create an example tree                         |                                                                                                                     |
|    root =        Node(nodeID=0)                     |    canvas = drawFamilyTree(marked=("child1", "child2", "child3", "grandChild1", "grandChild2"))                     |
|    dots =        Node(nodeID=1, parent=root)        |                                                                                                                     |
|    grandUncle =  Node(nodeID=2, parent=dots)        |                                                                                                                     |
|    grandParent = Node(nodeID=3, parent=dots)        |                                                                                                                     |
|    grandAunt =   Node(nodeID=4, parent=dots)        |                                                                                                                     |
|    uncle =       Node(nodeID=5, parent=grandParent) |                                                                                                                     |
|    parent =      Node(nodeID=6, parent=grandParent) |                                                                                                                     |
|    aunt =        Node(nodeID=7, parent=grandParent) |                                                                                                                     |
|    sibling1 =    Node(nodeID=8, parent=parent)      |                                                                                                                     |
|    me =          Node(nodeID=9, parent=parent)      |                                                                                                                     |
|    sibling2 =    Node(nodeID=10, parent=parent)     |                                                                                                                     |
|    niece1 =      Node(nodeID=11, parent=sibling1)   |                                                                                                                     |
|    nephew1 =     Node(nodeID=12, parent=sibling1)   |                                                                                                                     |
|    child1 =      Node(nodeID=13, parent=me)         |                                                                                                                     |
|    child2 =      Node(nodeID=14, parent=me)         |                                                                                                                     |
|    child3 =      Node(nodeID=15, parent=me)         |                                                                                                                     |
|    niece2 =      Node(nodeID=16, parent=sibling2)   |                                                                                                                     |
|    nephew2 =     Node(nodeID=17, parent=sibling2)   |                                                                                                                     |
|    grandChild1 = Node(nodeID=18, parent=child2)     |                                                                                                                     |
|    grandChild2 = Node(nodeID=19, parent=child2)     |                                                                                                                     |
|                                                     |                                                                                                                     |
| .. rubric:: Usage                                   |                                                                                                                     |
| .. code-block:: python                              |                                                                                                                     |
|                                                     |                                                                                                                     |
|    # Walk bottom-up all the way to root             |                                                                                                                     |
|    for node in me.GetDescendants():                 |                                                                                                                     |
|      print(node.ID)                                 |                                                                                                                     |
|                                                     |                                                                                                                     |
| .. rubric:: Result                                  |                                                                                                                     |
| .. code-block::                                     |                                                                                                                     |
|                                                     |                                                                                                                     |
|    13  # child1                                     |                                                                                                                     |
|    14  # child2                                     |                                                                                                                     |
|    18  # grandChild1                                |                                                                                                                     |
|    19  # grandChild2                                |                                                                                                                     |
|    15  # child3                                     |                                                                                                                     |
+-----------------------------------------------------+---------------------------------------------------------------------------------------------------------------------+


.. _STRUCT/Tree/Siblings:

Siblings
========

:term:`Siblings <Sibling>` are all direct :term:`child nodes <child>` of a node's :term:`parent` node except itself.

A node object supports returning siblings either as tuples via a property or as a generator via a method call. Either
all siblings are returned or just siblings left from the current node (left siblings) or right from the current node
(right siblings). Left and right is based on the order of child references in the current node's parent.

+-------------------+-----------------------------------------------+--------------------------------------------------+
| Sibling Selection | Return a Tuple                                | Return a Generator                               |
+===================+===============================================+==================================================+
| Left Siblings     | :attr:`~pyTooling.Tree.Node.LeftSiblings`     | :meth:`~pyTooling.Tree.Node.GetLeftSiblings`     |
+-------------------+-----------------------------------------------+--------------------------------------------------+
| All Siblings      | :attr:`~pyTooling.Tree.Node.Siblings`         | :meth:`~pyTooling.Tree.Node.GetSiblings`         |
+-------------------+-----------------------------------------------+--------------------------------------------------+
| Right Siblings    | :attr:`~pyTooling.Tree.Node.RightSiblings`    | :meth:`~pyTooling.Tree.Node.GetRightSiblings`    |
+-------------------+-----------------------------------------------+--------------------------------------------------+

.. attention::

   In case a node has no parent, an exception is raised, because siblings cannot exist.

+-----------------------------------------------------+---------------------------------------------------------------------------------------------------------------------+
| Python Code                                         | Diagram                                                                                                             |
+=====================================================+=====================================================================================================================+
| .. rubric:: Tree Construction:                      | .. pytooling:canvas::                                                                                               |
| .. code-block:: python                              |                                                                                                                     |
|                                                     |    from GraphDrawing import drawFamilyTree                                                                          |
|    # Create an example tree                         |                                                                                                                     |
|    root =        Node(nodeID=0)                     |    canvas = drawFamilyTree(marked=("sibling1", "sibling2"))                                                         |
|    dots =        Node(nodeID=1, parent=root)        |                                                                                                                     |
|    grandUncle =  Node(nodeID=2, parent=dots)        |                                                                                                                     |
|    grandParent = Node(nodeID=3, parent=dots)        |                                                                                                                     |
|    grandAunt =   Node(nodeID=4, parent=dots)        |                                                                                                                     |
|    uncle =       Node(nodeID=5, parent=grandParent) |                                                                                                                     |
|    parent =      Node(nodeID=6, parent=grandParent) |                                                                                                                     |
|    aunt =        Node(nodeID=7, parent=grandParent) |                                                                                                                     |
|    sibling1 =    Node(nodeID=8, parent=parent)      |                                                                                                                     |
|    me =          Node(nodeID=9, parent=parent)      |                                                                                                                     |
|    sibling2 =    Node(nodeID=10, parent=parent)     |                                                                                                                     |
|    niece1 =      Node(nodeID=11, parent=sibling1)   |                                                                                                                     |
|    nephew1 =     Node(nodeID=12, parent=sibling1)   |                                                                                                                     |
|    child1 =      Node(nodeID=13, parent=me)         |                                                                                                                     |
|    child2 =      Node(nodeID=14, parent=me)         |                                                                                                                     |
|    child3 =      Node(nodeID=15, parent=me)         |                                                                                                                     |
|    niece2 =      Node(nodeID=16, parent=sibling2)   |                                                                                                                     |
|    nephew2 =     Node(nodeID=17, parent=sibling2)   |                                                                                                                     |
|    grandChild1 = Node(nodeID=18, parent=child2)     |                                                                                                                     |
|    grandChild2 = Node(nodeID=19, parent=child2)     |                                                                                                                     |
|                                                     |                                                                                                                     |
| .. rubric:: Usage                                   |                                                                                                                     |
| .. code-block:: python                              |                                                                                                                     |
|                                                     |                                                                                                                     |
|    # Walk bottom-up all the way to root             |                                                                                                                     |
|    for node in me.GetLeftSiblings():                |                                                                                                                     |
|      print(node.ID)                                 |                                                                                                                     |
|    for node in me.GetRightSiblings():               |                                                                                                                     |
|      print(node.ID)                                 |                                                                                                                     |
|                                                     |                                                                                                                     |
| .. rubric:: Result                                  |                                                                                                                     |
| .. code-block::                                     |                                                                                                                     |
|                                                     |                                                                                                                     |
|    8   # sibling1                                   |                                                                                                                     |
|    10  # sibling2                                   |                                                                                                                     |
+-----------------------------------------------------+---------------------------------------------------------------------------------------------------------------------+


.. _STRUCT/Tree/Relatives:

Relatives
=========

:term:`Relatives <Relative>` are :term:`siblings <sibling>` and their :term:`descendants <descendant>`.

A node object supports returning relatives as a generator via a method call, due to the recursive behavior. Either
all relatives are returned or just relatives left from the current node (left relatives) or right from the current node
(right relatives). Left and right is based on the order of child references in the current node's parent.

+--------------------+---------------------------------------------------+
| Relative Selection | Return a Generator                                |
+====================+===================================================+
| Left Siblings      | :meth:`~pyTooling.Tree.Node.GetLeftRelatives`     |
+--------------------+---------------------------------------------------+
| All Siblings       | :meth:`~pyTooling.Tree.Node.GetRelatives`         |
+--------------------+---------------------------------------------------+
| Right Siblings     | :meth:`~pyTooling.Tree.Node.GetRightRelatives`    |
+--------------------+---------------------------------------------------+

.. attention::

   In case a node has no parent, an exception is raised, because siblings and therefore relatives cannot exist.

+-----------------------------------------------------+---------------------------------------------------------------------------------------------------------------------+
| Python Code                                         | Diagram                                                                                                             |
+=====================================================+=====================================================================================================================+
| .. rubric:: Tree Construction:                      | .. pytooling:canvas::                                                                                               |
| .. code-block:: python                              |                                                                                                                     |
|                                                     |    from GraphDrawing import drawFamilyTree                                                                          |
|    # Create an example tree                         |                                                                                                                     |
|    root =        Node(nodeID=0)                     |    canvas = drawFamilyTree(marked=("sibling1", "sibling2", "niece1", "nephew1", "niece2", "nephew2"))               |
|    dots =        Node(nodeID=1, parent=root)        |                                                                                                                     |
|    grandUncle =  Node(nodeID=2, parent=dots)        |                                                                                                                     |
|    grandParent = Node(nodeID=3, parent=dots)        |                                                                                                                     |
|    grandAunt =   Node(nodeID=4, parent=dots)        |                                                                                                                     |
|    uncle =       Node(nodeID=5, parent=grandParent) |                                                                                                                     |
|    parent =      Node(nodeID=6, parent=grandParent) |                                                                                                                     |
|    aunt =        Node(nodeID=7, parent=grandParent) |                                                                                                                     |
|    sibling1 =    Node(nodeID=8, parent=parent)      |                                                                                                                     |
|    me =          Node(nodeID=9, parent=parent)      |                                                                                                                     |
|    sibling2 =    Node(nodeID=10, parent=parent)     |                                                                                                                     |
|    niece1 =      Node(nodeID=11, parent=sibling1)   |                                                                                                                     |
|    nephew1 =     Node(nodeID=12, parent=sibling1)   |                                                                                                                     |
|    child1 =      Node(nodeID=13, parent=me)         |                                                                                                                     |
|    child2 =      Node(nodeID=14, parent=me)         |                                                                                                                     |
|    child3 =      Node(nodeID=15, parent=me)         |                                                                                                                     |
|    niece2 =      Node(nodeID=16, parent=sibling2)   |                                                                                                                     |
|    nephew2 =     Node(nodeID=17, parent=sibling2)   |                                                                                                                     |
|    grandChild1 = Node(nodeID=18, parent=child2)     |                                                                                                                     |
|    grandChild2 = Node(nodeID=19, parent=child2)     |                                                                                                                     |
|                                                     |                                                                                                                     |
| .. rubric:: Usage                                   |                                                                                                                     |
| .. code-block:: python                              |                                                                                                                     |
|                                                     |                                                                                                                     |
|    # Walk bottom-up all the way to root             |                                                                                                                     |
|    for node in me.GetLeftRelatives():               |                                                                                                                     |
|      print(node.ID)                                 |                                                                                                                     |
|    for node in me.GetRightRelatives():              |                                                                                                                     |
|      print(node.ID)                                 |                                                                                                                     |
|                                                     |                                                                                                                     |
| .. rubric:: Result                                  |                                                                                                                     |
| .. code-block::                                     |                                                                                                                     |
|                                                     |                                                                                                                     |
|    8   # sibling1                                   |                                                                                                                     |
|    11  # niece1                                     |                                                                                                                     |
|    12  # nephew1                                    |                                                                                                                     |
|                                                     |                                                                                                                     |
|    10  # sibling2                                   |                                                                                                                     |
|    16  # niece2                                     |                                                                                                                     |
|    17  # nephew2                                    |                                                                                                                     |
+-----------------------------------------------------+---------------------------------------------------------------------------------------------------------------------+


.. _STRUCT/Tree/Iterating:

Iterating a Tree
================

A tree (starting at the :term:`root node <root>`) or a subtree (starting at any node in the tree) can be iterated in
various orders:

* :meth:`~pyTooling.Tree.Node.IterateLeafs` - iterates only over leafs from left to right
* :meth:`~pyTooling.Tree.Node.IterateLevelOrder` - iterates all sub nodes level by level
* :meth:`~pyTooling.Tree.Node.IteratePreOrder` - iterates left to right and returns itself before its descendants
* :meth:`~pyTooling.Tree.Node.IteratePostOrder` - iterates left to right and returns its descendants before itself


.. _STRUCT/Tree/Merging:

Merging Trees
=============

A tree **B** is merged into an existing tree **A**, when a tree **B**'s parent relation is set to a non-:data:`None`
value. Therefore use the :attr:`B.Parent <pyTooling.Tree.Node.Parent>` property and set it to **A**:
:pycode:`B.Parent = A`.

The following operations are executed on the tree **B**:

1. register all nodes of **B** with and without ID in **A**, then
2. delete the list and dictionary objects for nodes with and without IDs from **B**.

The following operations are executed on all nodes in tree **B**:

* set root reference to **A**.
* recompute the level within **A**.

.. attention::

   In case a node's ID already exists in **A**, an exception is raised, because IDs are unique.


.. _STRUCT/Tree/Splitting:

Splitting Trees
===============

A subtree **B** is split from its tree **A**, when **B**'s parent relation is set to :data:`None`. Therefore use the
:attr:`B.Parent <pyTooling.Tree.Node.Parent>` property and set it to :data:`None`: :pycode:`B.Parent = None`, or remove
**B** from its parent node **P**: :pycode:`P.RemoveChild(B)`.

The following operations are executed on the subtree **B**:

1. create the list and dictionary objects for nodes with and without IDs in **B**, then
2. move all nodes of **B** with and without ID from **A** to **B**, then
3. remove **B** from the children of **P**.

The following operations are executed on all nodes in subtree **B**:

* set root reference to **B**.
* recompute the level within **B**.

Afterwards, :attr:`~pyTooling.Tree.Node.Size` and :meth:`~pyTooling.Tree.Node.GetNodeByID` of **A** no longer see the
nodes of **B**, and :attr:`~pyTooling.Tree.Node.ChildCount` of **P** no longer counts **B**.


.. _STRUCT/Tree/Delete:

Deleting a Tree
===============

The nodes of a tree reference each other: a node its parent and its children, every node the root, and the root all
nodes of the tree and itself. These are *reference cycles*, so when the last reference to a tree is dropped, Python's
reference counting can't free it. The memory is freed only by the cyclic garbage collector (:mod:`gc`), which runs
from time to time, or when a program calls :func:`gc.collect`. A full collection visits every object of the program,
not only the tree.

:meth:`~pyTooling.Tree.Node.Delete` deletes a node and its subtree: a node with a parent is removed from it first,
like :meth:`~pyTooling.Tree.Node.RemoveChild` does, then every node of the subtree loses its root, its parent, its
children and its key-value-pairs. Afterwards, nothing but the program's own references keeps the nodes alive, so
reference counting frees them as soon as these are dropped. A deleted node belongs to no tree and can't be used any
more; its value is kept.

.. code-block:: python

   root = Node(nodeID=0)
   node = Node(nodeID=1, parent=root)
   Node(nodeID=2, parent=node)

   ...                    # use the tree

   root.Delete()
   del root, node         # freed now, not at the next garbage collection

Deleting pays off where a program replaces a large tree while it keeps running. A value referencing its node is the
program's own cycle: the program clears that reference itself.


.. _STRUCT/Tree/Rendering:

Tree Rendering
==============

The tree data structure can be rendered as text art. The :meth:`~pyTooling.Tree.Node.Render` method renders the tree
into a multi line string: the node it is called on first, then every node below it, one line per node, with markers
drawing the branches. A node is written by its format function (parameter ``format`` of :class:`~pyTooling.Tree.Node`),
or else by :pycode:`str(node)`, which is the node's ID.

.. code-block:: python

   root =  Node(nodeID=0)
   node1 = Node(nodeID=1, parent=root)
   Node(nodeID=2, parent=root)
   node3 = Node(nodeID=3, parent=root)
   Node(nodeID=4, parent=node1)
   Node(nodeID=5, parent=node1)
   Node(nodeID=6, parent=node3)
   Node(nodeID=7, parent=node3)

   print(root.Render())

.. code-block:: text

   0
   ├─1
   │ ├─4
   │ └─5
   ├─2
   └─3
     ├─6
     └─7

The parameters choose the markers and what surrounds each line:

.. list-table::
   :header-rows: 1
   :widths: 25 20 55

   * - Parameter
     - Default
     - Printed
   * - ``prefix``
     - ``""``
     - in front of every line, e.g. for indentation
   * - ``lineend``
     - ``"\n"``
     - at the end of every line
   * - ``nodeMarker``
     - ``"├─"``
     - in front of a node that has a following sibling
   * - ``lastNodeMarker``
     - ``"└─"``
     - in front of a node that is the last child of its parent
   * - ``bypassMarker``
     - ``"│ "``
     - for a level whose node has a following sibling; below a last child, as many spaces

E.g. plain ASCII markers, indented by two spaces:

.. code-block:: python

   print(root.Render(prefix="  ", nodeMarker="o-- ", lastNodeMarker="o-- ", bypassMarker="|   "))

.. code-block:: text

     0
     o-- 1
     |   o-- 4
     |   o-- 5
     o-- 2
     o-- 3
         o-- 6
         o-- 7


.. _STRUCT/Tree/Competitors:

Competing Solutions
*******************

The table compares the time per node for trees of 1000 nodes. Building a tree with pyTooling is the fastest. Iterating
a tree is faster with itertree.

.. list-table::
   :header-rows: 1
   :widths: 40 15 15 15 15

   * - Operation
     - pyTooling
     - anytree
     - itertree
     - treelib
   * - Build a flat tree: all nodes are children of the root
     - 0.75 µs
     - 1.5 µs (2.0x)
     - 1.4 µs (1.9x)
     - 3.4 µs (4.6x)
   * - Build a chain: each node has one child
     - 0.75 µs
     - 41 µs (55x)
     - 2.3 µs (3.1x)
     - 3.7 µs (4.9x)
   * - Iterate all nodes in pre-order, in a tree of ten branches
     - 0.10 µs
     - 0.43 µs (4.3x)
     - 0.07 µs (0.7x)
     - 0.45 µs (4.6x)

Measured in January 2027 with pyTooling 10.14, anytree 2.13.0, itertree 1.2.0 and treelib 1.8.0, by CPython 3.15 on
Linux. It's the best of nine runs. With anytree, the time to add a node grows with the node's depth. With treelib, the
time to iterate a node grows with the number of its siblings. The performance tests are in directory
:file:`tests/performance/Tree`.

The examples below create the same tree. With pyTooling, it's written like this:

.. code-block:: python

   from pyTooling.Tree import Node

   udo =  Node(value="Udo")
   marc = Node(value="Marc", parent=udo)
   lian = Node(value="Lian", parent=marc)
   dan =  Node(value="Dan", parent=udo)

   print(udo.Render())


.. _STRUCT/Tree/Competitors/anytree:

anytree
=======

Source: :gh:`anytree <c0fec0de/anytree>`, on PyPI as :pypi:`anytree`. Version 2.13.0, compared in January 2027.

.. rubric:: Disadvantages

* A node doesn't know its root: :pycode:`root` walks up to the root, each time it's read.
* There is no unique ID. A node is found by searching the tree for an attribute's value.
* A node needs a name, unless class ``AnyNode`` is used.
* Building and iterating a tree is slower, see the table above.

.. rubric:: Standoff

* A node is an object, which knows its parent and its children, and a tree is built top-down or bottom-up.
* A node can store arbitrary data.
* The tree is iterated in pre-order, post-order and level-order, and a path between two nodes is found.
* The tree is rendered as text, and written in Graphviz' DOT language.

.. rubric:: Advantages

* Any class becomes a node by deriving it from ``NodeMixin``, and can react, when it's attached to a parent or detached.
* A node is moved within its tree by assigning another parent, and the order of children is changed by assigning them
  again.
* A node is addressed by a path of names with wildcards, like a file (``Resolver``).
* A tree is written to and read from dictionaries and JSON, and written as Mermaid diagram.
* A node can refer to another node like a symbolic link (``SymlinkNode``).

.. rubric:: Example

.. code-block:: python

   from anytree import Node, RenderTree

   udo =  Node("Udo")
   marc = Node("Marc", parent=udo)
   lian = Node("Lian", parent=marc)
   dan =  Node("Dan", parent=udo)

   print(RenderTree(udo).by_attr("name"))


.. _STRUCT/Tree/Competitors/itertree:

itertree
========

Source: :gh:`itertree <BR1py/itertree>`, on PyPI as :pypi:`itertree`. Version 1.2.0, compared in January 2027.

.. rubric:: Disadvantages

* There is no unique ID. A node is addressed by its tag or position below its parent, and the same tag can occur several
  times.
* There is no method to get the path between two nodes, or their common ancestors.
* Building a tree is slower, see the table above.

.. rubric:: Standoff

* A node is an object, which knows its parent, its root and its children, and has a value of any type.
* A tree is built top-down or bottom-up.
* The tree is iterated in pre-order and post-order, and rendered as text.
* It's written in Python, and has no dependencies.

.. rubric:: Advantages

* A node behaves like a list and a dictionary: children are inserted, moved, sorted, sliced, and read by tag or
  position.
* Many methods accept a filter, which selects the nodes.
* Iterating a tree is faster, see the table above.
* A tree is written to a file and read again.
* A node can link to a part of the same tree, or to a tree in another file, and change parts of it locally.
* A tree or a value can be set read-only.

.. rubric:: Example

.. code-block:: python

   from itertree import iTree

   udo =  iTree("Udo")
   marc = iTree("Marc")
   udo.append(marc)
   marc.append(iTree("Lian"))
   udo.append(iTree("Dan"))

   udo.render()


.. _STRUCT/Tree/Competitors/treelib:

treelib
=======

Source: :gh:`treelib <caesar0301/treelib>`, on PyPI as :pypi:`treelib`. Version 1.8.0, compared in January 2027.

.. rubric:: Disadvantages

* The operations are methods of class ``Tree``, and nodes are passed by their identifiers. A node knows the identifiers
  of its parent and children, but not their objects.
* A tree is built top-down only: the parent has to be in the tree, before a child is added.
* It depends on :pypi:`six`.
* Building and iterating a tree is slower, see the table above.

.. rubric:: Standoff

* A node has a unique ID, by which it's found directly, and can have data of any type.
* The tree is iterated in depth-first and breadth-first order, and rendered as text.
* A tree is written in Graphviz' DOT language.

.. rubric:: Advantages

* A node is moved, renamed or removed by its identifier. A removed node can hand its children over to its parent.
* A subtree can be copied or cut off as a new tree, and trees are merged.
* A node can be part of several trees.
* A tree is converted to a dictionary and to JSON, and created from a dictionary of children and their parents.
* The children are sorted, and nodes are filtered, when a tree is rendered or iterated.

.. rubric:: Example

.. code-block:: python

   from treelib import Tree

   tree = Tree()
   tree.create_node("Udo", "udo")
   tree.create_node("Marc", "marc", parent="udo")
   tree.create_node("Lian", "lian", parent="marc")
   tree.create_node("Dan", "dan", parent="udo")

   print(tree.show(stdout=False))
