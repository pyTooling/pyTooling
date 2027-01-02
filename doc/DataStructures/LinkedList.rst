.. _STRUCT/LinkedList:

Doubly Linked List
##################

The :mod:`pyTooling.LinkedList` package provides a doubly linked list made of objects: a
:class:`~pyTooling.LinkedList.LinkedList` and its :class:`Nodes <pyTooling.LinkedList.Node>`. A node carries a value and
an optional key, and it knows its previous node, its next node and its list. So whoever holds a node can insert a
neighbour, remove the node or iterate from it, without knowing its position and without moving any other element.

.. code-block:: Python

   from pyTooling.LinkedList import LinkedList, Node

   second =     Node("second")
   linkedList = LinkedList((Node("first"), second, Node("third")))

   second.InsertNodeAfter(Node("new"))
   second.Remove()

   print(linkedList.ToList())  # ['first', 'new', 'third']

.. #contents:: Table of Contents
   :local:
   :depth: 2

.. rubric:: Example Doubly Linked List:
.. pytooling:canvas::
   :caption: A linked list with four nodes: the list points to its first and last node, a node to its neighbours.

   from ExampleDrawings import drawExampleLinkedList

   canvas = drawExampleLinkedList()


.. rubric:: Doubly Linked List Properties:

* The linked list has a reference to its first and to its last node, and counts its nodes.
* Each node has a reference to its previous node and to its next node (doubly linked).
* Each node has a reference to its linked list. A node belongs to one linked list at most.
* Each node has a value and can have a key.


.. _STRUCT/LinkedList/Features:

Features
********

* A linked list is created empty, from an iterable of nodes, or from an iterable of values.
* Nodes are inserted at both ends of the linked list, and before or after any node, in constant time.
* Nodes are removed at both ends of the linked list, and at any node, in constant time.
* A removed node can be inserted again, into the same or another linked list.
* The linked list is iterated forward and backward, from its ends or starting at any node.
* A ``for`` loop over the linked list iterates the values, and the ``in`` operator searches a value.
* A node is searched by a predicate, forward or backward.
* A node or its value is accessed by its position. A negative position counts from the last node.
* The linked list is sorted by the nodes' values or by a key function. Sorting is stable.
* The order of the nodes can be reversed.
* The values are converted to a :class:`list` or a :class:`tuple`, in normal or reversed order.
* Linked list and node are generic in the types of key and value, in this order: ``LinkedList[int, str]`` has integers
  as keys and strings as values.


.. _STRUCT/LinkedList/MissingFeatures:

Missing Features
================

Compared with :class:`list` and :class:`collections.deque`:

* Slices aren't supported.
* There is no method to insert several nodes at once, to concatenate or to copy linked lists, to count values, or to
  rotate a linked list.
* Two linked lists are compared by identity, not by their values.
* The length of a linked list can't be limited.
* A linked list doesn't stay sorted: there is no method to insert a node at its sorted position.


.. _STRUCT/LinkedList/PlannedFeatures:

Planned Features
================

* Move a node within its linked list, and swap nodes.
* Insert the elements of a tuple, list or linked list at once.
* Merge, split and copy linked lists.
* Slice a linked list by position or by predicate.
* Remove, count and iterate nodes by predicate.


.. #_STRUCT/LinkedList/RejectedFeatures:

.. #Out of Scope
   ============

   * TBD


.. _STRUCT/LinkedList/ByProperty:

By Property
***********

.. _STRUCT/LinkedList/ListProperties:

Linked List Properties
======================

All properties of a :class:`~pyTooling.LinkedList.LinkedList` are read-only.

.. list-table::
   :header-rows: 1
   :widths: 20 55 25

   * - Property
     - Meaning
     - Empty linked list
   * - :attr:`~pyTooling.LinkedList.LinkedList.IsEmpty`
     - ``True``, if the linked list has no nodes.
     - ``True``
   * - :attr:`~pyTooling.LinkedList.LinkedList.Count`
     - Number of nodes. The number is stored, so nothing is counted. :pycode:`len(linkedList)` returns the same number.
     - ``0``
   * - :attr:`~pyTooling.LinkedList.LinkedList.FirstNode`
     - The first node.
     - ``None``
   * - :attr:`~pyTooling.LinkedList.LinkedList.LastNode`
     - The last node. It's the first node, if the linked list has a single node.
     - ``None``


.. _STRUCT/LinkedList/NodeProperties:

Node Properties
===============

A :class:`~pyTooling.LinkedList.Node` is unlinked, if it wasn't inserted into a linked list yet, if it was
:ref:`removed <STRUCT/LinkedList/Remove>`, or if its linked list was :ref:`cleared <STRUCT/LinkedList/Clear>`.

.. list-table::
   :header-rows: 1
   :widths: 20 12 43 25

   * - Property
     - Access
     - Meaning
     - Unlinked node
   * - :attr:`~pyTooling.LinkedList.Node.List`
     - read-only
     - The linked list, the node belongs to.
     - ``None``
   * - :attr:`~pyTooling.LinkedList.Node.PreviousNode`
     - read-only
     - The node before this node, or ``None`` for the first node.
     - ``None``
   * - :attr:`~pyTooling.LinkedList.Node.NextNode`
     - read-only
     - The node after this node, or ``None`` for the last node.
     - ``None``
   * - :attr:`~pyTooling.LinkedList.Node.Value`
     - read/write
     - The data stored in the node: any object, also ``None``.
     - The node's value
   * - :attr:`~pyTooling.LinkedList.Node.Key`
     - read/write
     - A second object stored in the node, e.g. a sort key. It's ``None``, if no key was given.
     - The node's key

If a node is created with an unlinked node as ``previousNode`` or ``nextNode``, the new node refers to that node, but
both stay unlinked. Inserting one of them into a linked list inserts this single node only.


.. _STRUCT/LinkedList/ValueAndKey:

Value and Key
=============

.. grid:: 2

   .. grid-item::
      :columns: 6

      A node is created with its value and an optional key. Both can be changed at any time.

      The linked list doesn't interpret the key: keys needn't be unique, there is no access by key, and changing a key
      doesn't move the node. The key is used by functions given by the caller, e.g. the predicate of
      :meth:`LinkedList.Search <pyTooling.LinkedList.LinkedList.Search>` or the key function of
      :meth:`LinkedList.Sort <pyTooling.LinkedList.LinkedList.Sort>`, which otherwise sorts by value.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Value and key

            .. code-block:: Python

               from pyTooling.LinkedList import Node

               node = Node("Alice", key=30)

               print(node.Value)  # Alice
               print(node.Key)    # 30

               node.Value = "Bob"
               node.Key =   25

               print(node.Value)  # Bob
               print(node.Key)    # 25
               print(node.List)   # None


.. _STRUCT/LinkedList/ByOperation:

By Operation
************

.. danger::

   Accessing internal fields of a doubly linked list or node is strongly not recommended for users, as it might lead to
   a corrupted data structure. If a power-user wants to access these fields, feel free to use them for achieving a
   higher performance, but you got warned 😉.

In the time complexities, `n` is the number of nodes in the linked list.


.. _STRUCT/LinkedList/Instantiation:

Instantiation
=============

.. grid:: 2

   .. grid-item::
      :columns: 6

      A :class:`~pyTooling.LinkedList.LinkedList` is created as an empty linked list, if no parameter is given.

      Alternatively, it's created from an iterable of nodes, like a :class:`tuple`, a :class:`list` or a generator. The
      order of the iterable is preserved.

      :meth:`LinkedList.FromValues <pyTooling.LinkedList.LinkedList.FromValues>` creates a linked list from plain values
      by wrapping each value in a new node. The nodes have no keys; for keys, create the nodes by a generator
      expression.

      The time complexity is `O(n)`.

      .. rubric:: Exceptions

      * :exc:`TypeError`, if the parameter isn't an iterable, or if an element isn't a
        :class:`~pyTooling.LinkedList.Node`.
      * :exc:`~pyTooling.LinkedList.NotInSameListError`, if a node already belongs to a linked list, or if the iterable
        contains a node twice.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Empty

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList

               linkedList = LinkedList()

               print(linkedList.IsEmpty)    # True
               print(linkedList.Count)      # 0
               print(linkedList.FirstNode)  # None

         .. tab-item:: From nodes

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               nodes =      (Node(1), Node(2), Node(3))
               linkedList = LinkedList(nodes)

               print(linkedList.IsEmpty)          # False
               print(linkedList.Count)            # 3
               print(linkedList.FirstNode.Value)  # 1
               print(linkedList.LastNode.Value)   # 3

         .. tab-item:: From values

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList.FromValues(("a", "b", "c"))

               print(linkedList.ToList())  # ['a', 'b', 'c']

               # Values with keys
               pairs =      {1: "a", 2: "b"}
               linkedList = LinkedList(Node(value, key) for key, value in pairs.items())

               print(linkedList.FirstNode.Key)  # 1


.. _STRUCT/LinkedList/Clear:

Clear
=====

.. grid:: 2

   .. grid-item::
      :columns: 6

      :meth:`LinkedList.Clear <pyTooling.LinkedList.LinkedList.Clear>` removes all nodes. Afterwards, the linked list is
      empty and can be filled again.

      Every node is unlinked: it has no linked list, no previous and no next node. It keeps its value and its key, and
      can be inserted into a linked list again.

      The time complexity is `O(n)`, because every node is visited.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Clear a linked list

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               node =       Node(1)
               linkedList = LinkedList((node, Node(2), Node(3)))

               linkedList.Clear()

               print(linkedList.IsEmpty)  # True
               print(linkedList.Count)    # 0
               print(node.Value)          # 1
               print(node.List)           # None
               print(node.NextNode)       # None


.. _STRUCT/LinkedList/Insert:

Insert
======

.. grid:: 2

   .. grid-item::
      :columns: 6

      A linked list inserts a node at its ends:
      :meth:`LinkedList.InsertBeforeFirst <pyTooling.LinkedList.LinkedList.InsertBeforeFirst>` inserts before the first
      node and :meth:`LinkedList.InsertAfterLast <pyTooling.LinkedList.LinkedList.InsertAfterLast>` after the last node.
      Both work for an empty linked list, too.

      A node of the linked list inserts another node next to itself:
      :meth:`Node.InsertNodeBefore <pyTooling.LinkedList.Node.InsertNodeBefore>` and
      :meth:`Node.InsertNodeAfter <pyTooling.LinkedList.Node.InsertNodeAfter>`.

      A new node is inserted while it's created, if parameter ``previousNode`` or ``nextNode`` is a node of a linked
      list.

      The time complexity is `O(1)`.

      .. rubric:: Exceptions

      * :exc:`ValueError`, if the inserted node is ``None``, or if ``previousNode`` and ``nextNode`` of a new node
        belong to different linked lists.
      * :exc:`TypeError`, if the inserted object isn't a :class:`~pyTooling.LinkedList.Node`.
      * :exc:`~pyTooling.LinkedList.NotInSameListError`, if the inserted node already belongs to a linked list, even if
        it's the same linked list. Remove the node first.
      * :exc:`~pyTooling.LinkedList.NotInAListError`, if ``InsertNodeBefore`` or ``InsertNodeAfter`` is called on an
        unlinked node.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Before first

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList((Node(1), Node(2), Node(3)))

               linkedList.InsertBeforeFirst(Node(0))

               print(linkedList.ToList())  # [0, 1, 2, 3]

         .. tab-item:: After last

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList((Node(1), Node(2), Node(3)))

               linkedList.InsertAfterLast(Node(4))

               print(linkedList.ToList())  # [1, 2, 3, 4]

         .. tab-item:: Before a node

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               node =       Node(2)
               linkedList = LinkedList((Node(1), node, Node(3)))

               node.InsertNodeBefore(Node(1.5))

               print(linkedList.ToList())  # [1, 1.5, 2, 3]

         .. tab-item:: After a node

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               node =       Node(2)
               linkedList = LinkedList((Node(1), node, Node(3)))

               node.InsertNodeAfter(Node(2.5))

               print(linkedList.ToList())  # [1, 2, 2.5, 3]

         .. tab-item:: New node

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               node =       Node(2)
               linkedList = LinkedList((Node(1), node, Node(3)))

               Node(1.5, nextNode=node)
               Node(2.5, previousNode=node)

               print(linkedList.ToList())  # [1, 1.5, 2, 2.5, 3]


.. _STRUCT/LinkedList/InsertAtPosition:

Random Access Insert
====================

.. grid:: 2

   .. grid-item::
      :columns: 6

      There is no method to insert at a position. Get the node at this position by
      :meth:`LinkedList.GetNodeByIndex <pyTooling.LinkedList.LinkedList.GetNodeByIndex>`, then insert the new node
      before or after it. Positions start at ``0``.

      This is slower than inserting at an end of the linked list or next to a known node, because the linked list is
      walked to find the node. The walk starts at the nearer end, so at most half of the nodes are visited.

      The time complexity is `O(n)`: `O(n)` for finding the node, `O(1)` for the insertion.

      .. rubric:: Exceptions

      * :exc:`ValueError`, if the position is out of range. This includes any position in an empty linked list.
      * The exceptions listed in :ref:`STRUCT/LinkedList/Insert`.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Before the n-th node

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList(Node(i) for i in range(5))

               node = linkedList.GetNodeByIndex(2)
               node.InsertNodeBefore(Node(1.5))

               print(linkedList.ToList())  # [0, 1, 1.5, 2, 3, 4]

         .. tab-item:: After the n-th node

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList(Node(i) for i in range(5))

               node = linkedList.GetNodeByIndex(2)
               node.InsertNodeAfter(Node(2.5))

               print(linkedList.ToList())  # [0, 1, 2, 2.5, 3, 4]


.. _STRUCT/LinkedList/Remove:

Remove
======

.. grid:: 2

   .. grid-item::
      :columns: 6

      A linked list removes a node at its ends or at a position:
      :meth:`LinkedList.RemoveFirst <pyTooling.LinkedList.LinkedList.RemoveFirst>`,
      :meth:`LinkedList.RemoveLast <pyTooling.LinkedList.LinkedList.RemoveLast>` and
      :meth:`LinkedList.RemoveByIndex <pyTooling.LinkedList.LinkedList.RemoveByIndex>` return the removed **node**.

      A node removes itself: :meth:`Node.Remove <pyTooling.LinkedList.Node.Remove>` returns the **value** of the node.
      Removing an unlinked node just returns its value.

      The statement :pycode:`del linkedList[index]` removes the node at a position, as for a :class:`list`. A statement
      has no result, so use ``RemoveByIndex``, if the removed node is needed.

      A node matching a condition is found by
      :meth:`LinkedList.Search <pyTooling.LinkedList.LinkedList.Search>` and then removed; to remove all matching nodes,
      iterate the linked list.

      A removed node is unlinked: it has no linked list, no previous and no next node. It keeps its value and its key,
      and can be inserted into a linked list again.

      The time complexity is `O(1)` for the first, the last and a known node, and `O(n)` by position or predicate.

      .. rubric:: Exceptions

      * :exc:`~pyTooling.LinkedList.EmptyListError`, if ``RemoveFirst``, ``RemoveLast`` or ``Search`` is called on an
        empty linked list.
      * :exc:`ValueError`, if the position is out of range.
      * :exc:`~pyTooling.LinkedList.NodeNotFoundError`, if no node matches the predicate of ``Search``.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: First node

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList((Node(1), Node(2), Node(3)))

               node = linkedList.RemoveFirst()

               print(node.Value)           # 1
               print(node.List)            # None
               print(linkedList.ToList())  # [2, 3]

         .. tab-item:: Last node

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList((Node(1), Node(2), Node(3)))

               node = linkedList.RemoveLast()

               print(node.Value)           # 3
               print(node.List)            # None
               print(linkedList.ToList())  # [1, 2]

         .. tab-item:: Known node

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               node =       Node(2)
               linkedList = LinkedList((Node(1), node, Node(3)))

               print(node.Remove())        # 2
               print(node.NextNode)        # None
               print(linkedList.ToList())  # [1, 3]

               # Insert the node again
               linkedList.InsertAfterLast(node)
               print(linkedList.ToList())  # [1, 3, 2]

         .. tab-item:: At position

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList((Node(1), Node(2), Node(3)))

               node = linkedList.RemoveByIndex(1)

               print(node.Value)           # 2
               print(linkedList.ToList())  # [1, 3]

         .. tab-item:: Statement del

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList

               linkedList = LinkedList.FromValues((1, 2, 3, 4))

               del linkedList[1]
               print(linkedList.ToList())  # [1, 3, 4]

               # The last node
               del linkedList[-1]
               print(linkedList.ToList())  # [1, 3]

         .. tab-item:: By predicate

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList(Node(i) for i in range(1, 7))

               # Remove the first matching node
               linkedList.Search(lambda node: node.Value > 4).Remove()
               print(linkedList.ToList())  # [1, 2, 3, 4, 6]

               # Remove all matching nodes
               for node in linkedList.IterateFromFirst():
                 if node.Value % 2 == 0:
                   node.Remove()

               print(linkedList.ToList())  # [1, 3]


.. _STRUCT/LinkedList/Iterate:

Iterate
=======

.. grid:: 2

   .. grid-item::
      :columns: 6

      A ``for`` loop over the linked list itself iterates the **values**, as for a :class:`list`. So the linked list can
      be given to each function expecting an iterable, like :func:`sum` or :func:`max`.

      All iteration methods return a generator of **nodes**.

      A linked list is iterated from end to end:
      :meth:`LinkedList.IterateFromFirst <pyTooling.LinkedList.LinkedList.IterateFromFirst>` runs forward and
      :meth:`LinkedList.IterateFromLast <pyTooling.LinkedList.LinkedList.IterateFromLast>` runs backward. For an empty
      linked list, no node is generated.

      Starting at a node, :meth:`Node.IterateToLast <pyTooling.LinkedList.Node.IterateToLast>` runs forward and
      :meth:`Node.IterateToFirst <pyTooling.LinkedList.Node.IterateToFirst>` runs backward. The node itself is left out,
      unless ``includeSelf=True`` is given.

      The time complexity is `O(1)` per generated node.

      .. rubric:: Modifying the linked list while iterating

      A generator looks up the following node before it hands out a node. So the loop body can remove the current node.
      A node inserted directly after the current node (in the direction of the iteration) isn't generated. The loop body
      must not remove the following node: it's generated nevertheless, and the iteration ends there.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Values

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList

               linkedList = LinkedList.FromValues((1, 2, 3))

               for value in linkedList:
                 print(value)      # 1, 2, 3

               print(sum(linkedList))  # 6

         .. tab-item:: Forward

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList(Node(i) for i in range(1, 6))

               values = []
               for node in linkedList.IterateFromFirst():
                 values.append(node.Value)

               print(values)  # [1, 2, 3, 4, 5]

         .. tab-item:: Backward

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList(Node(i) for i in range(1, 6))

               values = []
               for node in linkedList.IterateFromLast():
                 values.append(node.Value)

               print(values)  # [5, 4, 3, 2, 1]

         .. tab-item:: Forward from a node

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList(Node(i) for i in range(1, 6))
               node =       linkedList.GetNodeByIndex(2)

               following = [n.Value for n in node.IterateToLast()]
               print(following)  # [4, 5]

               following = [n.Value for n in node.IterateToLast(includeSelf=True)]
               print(following)  # [3, 4, 5]

         .. tab-item:: Backward from a node

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList(Node(i) for i in range(1, 6))
               node =       linkedList.GetNodeByIndex(2)

               previous = [n.Value for n in node.IterateToFirst()]
               print(previous)  # [2, 1]

               previous = [n.Value for n in node.IterateToFirst(includeSelf=True)]
               print(previous)  # [3, 2, 1]


.. _STRUCT/LinkedList/Sort:

Sort
====

.. grid:: 2

   .. grid-item::
      :columns: 6

      :meth:`LinkedList.Sort <pyTooling.LinkedList.LinkedList.Sort>` sorts the nodes by their values in ascending order,
      or in descending order, if ``reverse=True`` is given. The nodes themselves are kept, only their order changes.

      Parameter ``key`` is a function, which gets a **node** and returns the object to sort by. The nodes' keys aren't
      used, unless this function returns them.

      The sort operation is stable: nodes comparing equal keep their order, in descending order, too.

      The time complexity is `O(n log n)`. The nodes are collected in a :class:`list`, sorted by :meth:`list.sort` and
      linked again, so additional memory for `n` references is needed.

      .. rubric:: Exceptions

      * :exc:`TypeError`, if the values or the objects returned by ``key`` can't be compared by ``<``. The order of the
        nodes is unchanged then.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Ascending

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList(Node(i) for i in (3, 1, 2))

               linkedList.Sort()

               print(linkedList.ToList())  # [1, 2, 3]

         .. tab-item:: Descending

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList(Node(i) for i in (3, 1, 2))

               linkedList.Sort(reverse=True)

               print(linkedList.ToList())  # [3, 2, 1]

         .. tab-item:: By key

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList((
                 Node("Alice", key=30),
                 Node("Bob",   key=25),
                 Node("Carol", key=28)
               ))

               linkedList.Sort(key=lambda node: node.Key)

               print(linkedList.ToList())  # ['Bob', 'Carol', 'Alice']


.. _STRUCT/LinkedList/Reverse:

Reverse
=======

.. grid:: 2

   .. grid-item::
      :columns: 6

      :meth:`LinkedList.Reverse <pyTooling.LinkedList.LinkedList.Reverse>` reverses the order of the nodes in place: no
      node is created, and the first node becomes the last node.

      The time complexity is `O(n)`.

      If only the values are needed in reversed order, use :ref:`ToList or ToTuple <STRUCT/LinkedList/Convert>` with
      ``reverse=True``.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Reverse

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList((Node(1), Node(2), Node(3)))

               linkedList.Reverse()

               print(linkedList.ToList())         # [3, 2, 1]
               print(linkedList.FirstNode.Value)  # 3
               print(linkedList.LastNode.Value)   # 1


.. _STRUCT/LinkedList/Search:

Search
======

.. grid:: 2

   .. grid-item::
      :columns: 6

      :meth:`LinkedList.Search <pyTooling.LinkedList.LinkedList.Search>` returns the first **node** matching a
      predicate: a function, which gets a node and returns ``True`` for a match. With ``reverse=True``, the search
      starts at the last node, so the last matching node is returned.

      To check only, if a node has a certain value, use the ``in`` operator: :pycode:`value in linkedList`.

      The time complexity is `O(n)`. The search stops at the first match.

      .. rubric:: Exceptions

      * :exc:`~pyTooling.LinkedList.EmptyListError`, if the linked list is empty.
      * :exc:`~pyTooling.LinkedList.NodeNotFoundError`, if no node matches the predicate.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Forward

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList(Node(i) for i in range(1, 6))

               node = linkedList.Search(lambda n: n.Value % 2 == 0)

               print(node.Value)  # 2

         .. tab-item:: Backward

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList(Node(i) for i in range(1, 6))

               node = linkedList.Search(lambda n: n.Value % 2 == 0, reverse=True)

               print(node.Value)  # 4

         .. tab-item:: No match

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node, NodeNotFoundError

               linkedList = LinkedList(Node(i) for i in range(1, 6))

               try:
                 linkedList.Search(lambda n: n.Value > 10)
               except NodeNotFoundError as ex:
                 print(ex)  # Node not found.


.. _STRUCT/LinkedList/Convert:

Convert
=======

.. grid:: 2

   .. grid-item::
      :columns: 6

      :meth:`LinkedList.ToList <pyTooling.LinkedList.LinkedList.ToList>` and
      :meth:`LinkedList.ToTuple <pyTooling.LinkedList.LinkedList.ToTuple>` return the **values** of all nodes from the
      first to the last node, or in reversed order, if ``reverse=True`` is given. An empty linked list gives an empty
      :class:`list` or :class:`tuple`. The linked list isn't changed.

      The nodes or their keys are collected by :ref:`iterating <STRUCT/LinkedList/Iterate>` the linked list.

      The time complexity is `O(n)`.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: To list

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList((Node(1), Node(2), Node(3)))

               print(linkedList.ToList())              # [1, 2, 3]
               print(linkedList.ToList(reverse=True))  # [3, 2, 1]

         .. tab-item:: To tuple

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList((Node(1), Node(2), Node(3)))

               print(linkedList.ToTuple())              # (1, 2, 3)
               print(linkedList.ToTuple(reverse=True))  # (3, 2, 1)

         .. tab-item:: To dictionary

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList((Node("Alice", 30), Node("Bob", 25)))

               ages = {n.Value: n.Key for n in linkedList.IterateFromFirst()}

               print(ages)  # {'Alice': 30, 'Bob': 25}


.. _STRUCT/LinkedList/ItemAccess:

Item Access
===========

.. grid:: 2

   .. grid-item::
      :columns: 6

      The index operator addresses a node by its position, starting at ``0``: it reads or writes the **value** of the
      node, and ``del`` removes the node. The node itself is returned by
      :meth:`LinkedList.GetNodeByIndex <pyTooling.LinkedList.LinkedList.GetNodeByIndex>`.

      A negative position counts from the end, as for a :class:`list`: ``-1`` is the last node. That's the same for all
      methods with a position.

      Assigning a value replaces the value in the existing node. It never creates a node, so the position has to exist.

      The time complexity is `O(1)` for the first and the last position, otherwise `O(n)`: the linked list is walked
      from the nearer end, so at most half of the nodes are visited. To visit all nodes,
      :ref:`iterate <STRUCT/LinkedList/Iterate>` the linked list instead of counting an index.

      .. rubric:: Exceptions

      * :exc:`ValueError` (not :exc:`IndexError`), if the linked list has no node at this position.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Get value

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList((Node("a"), Node("b"), Node("c")))

               print(linkedList[1])   # b
               print(linkedList[-1])  # c

         .. tab-item:: Set value

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList((Node("a"), Node("b"), Node("c")))

               linkedList[1] = "B"

               print(linkedList.ToList())  # ['a', 'B', 'c']

         .. tab-item:: Delete node

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList((Node("a"), Node("b"), Node("c")))

               del linkedList[1]

               print(linkedList.ToList())  # ['a', 'c']

         .. tab-item:: Get node

            .. code-block:: Python

               from pyTooling.LinkedList import LinkedList, Node

               linkedList = LinkedList((Node("a"), Node("b"), Node("c")))

               node = linkedList.GetNodeByIndex(1)

               print(node.Value)               # b
               print(node.PreviousNode.Value)  # a
               print(node.NextNode.Value)      # c


.. _STRUCT/LinkedList/Exceptions:

Exceptions
**********

All exceptions of the package derive from :exc:`~pyTooling.LinkedList.LinkedListError`, so one ``except`` clause catches
them all. Wrong parameters raise Python's :exc:`TypeError` or :exc:`ValueError`, e.g. a position out of range.

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Exception
     - Raised when
   * - :exc:`~pyTooling.LinkedList.EmptyListError`
     - the first or last node is removed from an empty linked list, or an empty linked list is searched.
   * - :exc:`~pyTooling.LinkedList.NodeNotFoundError`
     - no node matches the predicate of a search.
   * - :exc:`~pyTooling.LinkedList.NotInSameListError`
     - an inserted node already belongs to a linked list. It's a
       :exc:`~pyTooling.Exceptions.NotInSameHierarchyError`, too.
   * - :exc:`~pyTooling.LinkedList.NotInAListError`
     - a node is inserted before or after an unlinked node. Property
       :attr:`~pyTooling.LinkedList.NotInAListError.UnlinkedNode` returns this unlinked node.
   * - :exc:`~pyTooling.LinkedList.InternalError`
     - the references between the nodes are inconsistent. It's a :exc:`pyTooling.Exceptions.InternalError`, too.

.. code-block:: Python

   from pyTooling.LinkedList import LinkedList, LinkedListError, Node, NotInAListError, NotInSameListError

   node =       Node(1)
   linkedList = LinkedList((node, Node(2)))

   try:
     linkedList.InsertAfterLast(node)
   except NotInSameListError as ex:
     print(ex)  # Parameter 'node' belongs to another linked list.

   node.Remove()
   try:
     node.InsertNodeAfter(Node(3))
   except NotInAListError as ex:
     print(ex)                       # Node is not part of a linked list.
     print(ex.UnlinkedNode is node)  # True

   linkedList.Clear()
   try:
     linkedList.RemoveFirst()
   except LinkedListError as ex:
     print(ex)  # Linked list is empty.


.. _STRUCT/LinkedList/Competitors:

Competing Solutions
*******************

:mod:`pyTooling.LinkedList` is written in Python and isn't faster than a list implemented in C. Its elements are node
objects: a :class:`~pyTooling.LinkedList.Node` knows its list, its neighbours, its value and a key, and an element is
inserted or removed next to a node by a method of that node, e.g. :meth:`~pyTooling.LinkedList.Node.InsertNodeAfter`
or :meth:`~pyTooling.LinkedList.Node.Remove`. A list is searched by a predicate
(:meth:`~pyTooling.LinkedList.LinkedList.Search`), sorted stably (:meth:`~pyTooling.LinkedList.LinkedList.Sort`) and
reversed in place (:meth:`~pyTooling.LinkedList.LinkedList.Reverse`).


.. _STRUCT/LinkedList/Competitors/deque:

deque and list
==============

Source: :class:`collections.deque` and :class:`list` of the standard library. Python 3.15, compared in January 2027.

.. rubric:: Disadvantages

* There are no node objects. An element is addressed by its index or found by its value, so inserting or removing
  next to a known element first searches for it.

.. rubric:: Standoff

* Both are generic in type annotations (``deque[int]``), as :class:`~pyTooling.LinkedList.LinkedList` is.
* An element is inserted and removed at the end in constant time, and the order can be reversed in place.

.. rubric:: Advantages

* They are implemented in C and part of Python, so nothing has to be installed.
* :class:`~collections.deque` appends and pops at both ends in constant time, can be bounded (``maxlen``) and rotated;
  a :class:`list` accesses any index in constant time.
* They are compared by their values, copied and concatenated, and a :class:`list` is sliced.
* They need less memory, as there is no object per element beside the value.


.. _STRUCT/LinkedList/Competitors/llist:

llist
=====

Source: :gh:`llist <ajakubek/python-llist>`, on PyPI as :pypi:`llist`. Its pure Python variant is :gh:`pypy-llist
<rgsoda/pypy-llist>`, on PyPI as :pypi:`pyllist`. Versions 0.7.1 and 0.3, compared in January 2027.

.. rubric:: Disadvantages

* There is no release since 2021, and PyPI holds a source distribution only, so installing it compiles a C extension.
* A node has no key, and a list has no methods for searching by a predicate, sorting and reversing.

.. rubric:: Standoff

* Node objects, as here: a ``dllistnode`` has ``prev``, ``next``, ``value`` and its list as ``owner``, and
  ``insertbefore``/``insertafter`` insert next to a node.

.. rubric:: Advantages

* It's a C extension, which according to its documentation is faster than :class:`~collections.deque` and :class:`list`
  when elements are inserted and removed in the middle of a sequence.
* It has a singly linked list (``sllist``) as well.
* A list can be rotated, and several values are appended at once (``extend``).
