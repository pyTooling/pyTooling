.. _STRUCT:

Overview
########

The following data structures are implemented. Click on a title for its documentation, and on *Example* for its code.

.. grid:: 1 2 2 3
   :gutter: 3

   .. grid-item-card:: :ref:`Graph <STRUCT/Graph>`

      .. pytooling:canvas::

         from GraphDrawing import drawExampleGraph

         canvas = drawExampleGraph()

      Vertices and directed edges, also with cycles and self-edges.

      .. dropdown:: Example

         .. code-block:: python

            from pyTooling.Graph import Graph, Vertex

            graph =   Graph(name="Example Graph")
            vertexA = Vertex(value="A", graph=graph)
            vertexD = Vertex(value="D", graph=graph)

            # Add the vertices B and C with edges from A
            vertexB = vertexA.EdgeToNewVertex(vertexValue="B").Destination
            vertexC = vertexA.EdgeToNewVertex(vertexValue="C").Destination

            vertexB.EdgeToVertex(vertexD)
            vertexD.EdgeToVertex(vertexA)
            vertexC.EdgeToVertex(vertexC)

            print(graph.VertexCount, graph.EdgeCount)  # 4 5
            print(graph.HasCycle())                    # True

   .. grid-item-card:: :ref:`Tree <STRUCT/Tree>`

      .. pytooling:canvas::

         from GraphDrawing import drawFamilyTree

         canvas = drawFamilyTree(root=("root", ))

      Nodes with one parent and any number of children.

      .. dropdown:: Example

         .. code-block:: python

            from pyTooling.Tree import Node

            root =  Node(nodeID="Root")
            dir1 =  Node(nodeID="Dir1", parent=root)
            dir2 =  Node(nodeID="Dir2", parent=root)
            file1 = Node(nodeID="File1", parent=dir1)
            file2 = Node(nodeID="File2", parent=dir1)
            file3 = Node(nodeID="File3", parent=dir2)

            print(root.Size)                              # 6
            print([node.ID for node in file1.Path])       # ['Root', 'Dir1', 'File1']

   .. grid-item-card:: :ref:`StateMachine <STRUCT/StateMachine>`

      .. pytooling:canvas::

         from GraphDrawing import drawExampleStateMachine

         canvas = drawExampleStateMachine()

      States and transitions with conditions and actions.

      .. dropdown:: Example

         .. code-block:: python

            from pyTooling.StateMachine import State, StateMachine, Transition

            fsm =    StateMachine("Example FSM")
            stateA = State("A", parent=fsm)
            stateB = State("B", parent=fsm)
            stateC = State("C", parent=fsm)
            fsm.InitialState = stateA

            Transition(stateA, stateB, "start", parent=fsm)
            Transition(stateB, stateC, parent=fsm)
            Transition(stateC, stateA, "done", parent=fsm)

   .. grid-item-card:: :ref:`Call Graph <STRUCT/CallGraph>`

      .. pytooling:canvas::

         from GraphDrawing import drawExampleCallGraph

         canvas = drawExampleCallGraph()

      The functions of a program and the calls between them.

      .. dropdown:: Example

         .. code-block:: python

            from pyTooling.CallGraph import Call, CallGraph, Function, FunctionKind

            graph =  CallGraph("prog")
            main =   Function(graph, "main", count=1)
            fib =    Function(graph, "Fib", count=15)
            printf = Function(graph, "printf", kind=FunctionKind.External)

            Call(main, fib, count=1)
            Call(fib, fib, count=14)
            Call(main, printf, count=3)

            print(graph.FunctionCount)  # 3

   .. grid-item-card:: :ref:`Control Flow Graph <STRUCT/ControlFlow>`

      .. pytooling:canvas::

         from GraphDrawing import drawExampleControlFlowGraph

         canvas = drawExampleControlFlowGraph()

      The basic blocks of a function and the edges control takes.

      .. dropdown:: Example

         .. code-block:: python

            from pyTooling.ControlFlow import BasicBlock, ControlFlowGraph, Edge, EdgeKind

            graph = ControlFlowGraph("Sum")
            init =  BasicBlock(graph, 2, value="s = 0; i = 0")
            check = BasicBlock(graph, 3, value="i < n")
            body =  BasicBlock(graph, 5, value="s += i; i++")

            Edge(graph.Entry, init, EdgeKind.FallThrough)
            Edge(init, check, EdgeKind.FallThrough)
            Edge(check, body, EdgeKind.FallThrough)
            Edge(body, check, EdgeKind.Jump)
            Edge(check, graph.Exit, EdgeKind.Jump)

   .. grid-item-card:: :ref:`Doubly Linked List <STRUCT/LinkedList>`

      .. pytooling:canvas::

         from ExampleDrawings import drawExampleLinkedList

         canvas = drawExampleLinkedList(3)

      Nodes with a reference to the previous and the next node.

      .. dropdown:: Example

         .. code-block:: python

            from pyTooling.LinkedList import LinkedList, Node

            node1 =      Node(1)
            linkedList = LinkedList((Node(0), node1, Node(2)))

            linkedList.InsertAfterLast(Node(3))
            node1.Remove()

            print(linkedList.Count)  # 3

   .. grid-item-card:: :ref:`2D Cartesian <STRUCT/Cartesian2D>`

      .. pytooling:canvas::

         from ExampleDrawings import drawShapes

         canvas = drawShapes()

      Points, lines, shapes and groups, which are drawn on a canvas.

      .. dropdown:: Example

         .. code-block:: python

            from pyTooling.Cartesian2D         import Point2D
            from pyTooling.Cartesian2D.Drawing import Circle, CurrentColor, LineStyle, Stroke, Triangle
            from pyTooling.Cartesian2D.Groups  import Canvas2D, YAxisDirection

            canvas =   Canvas2D(YAxisDirection.Up)
            line =     Stroke(1, CurrentColor())
            dashed =   Stroke(1, CurrentColor(), LineStyle.Dashed)

            corners =  (Point2D(0, 0), Point2D(120, 0), Point2D(35, 95))
            triangle = Triangle(*corners, stroke=line, parent=canvas)

            incircle = triangle.Incircle
            Circle(incircle.Center, incircle.Radius, stroke=dashed, parent=canvas)

   .. grid-item-card:: :ref:`3D Cartesian <STRUCT/Cartesian3D>`

      .. pytooling:canvas::

         from ExampleDrawings import drawCuboid

         canvas = drawCuboid()

      Points, lines and planes in space. Here, its corners are projected to 2D shapes.

      .. dropdown:: Example

         .. code-block:: python

            from pyTooling.Cartesian3D import LineSegment3D, Point3D

            origin =   Point3D(0, 0, 0)
            corner =   Point3D(90, 60, 50)
            diagonal = LineSegment3D(origin, corner)

            print(f"{diagonal.Length:.1f}")  # 119.2

   .. grid-item-card:: :ref:`Table <STRUCT/Table>`

      .. pytooling:canvas::

         from ExampleDrawings import drawExampleTable

         canvas = drawExampleTable()

      Rows and columns, in groups for the header, the body and the footer.

      .. dropdown:: Example

         .. code-block:: python

            from pyTooling.Table import Cell, Column, ColumnGroup, GroupKind, \
                                        HorizontalAlignment, Row, RowGroup, Table

            table = Table(
              columnGroups=(ColumnGroup(GroupKind.Body, (
                Column(columnID="part"),
                Column(columnID="count", horizontalAlignment=HorizontalAlignment.Right)
              )), ),
              rowGroups=(
                RowGroup(GroupKind.Header, (Row((Cell("Part"), Cell("Count"))), )),
                RowGroup(GroupKind.Body, (
                  Row((Cell("Register"), Cell("12"))),
                  Row((Cell("Multiplier"), Cell("3")))
                )),
                RowGroup(GroupKind.Footer, (Row((Cell("Sum"), Cell("15"))), ))
              )
            )

Further data structures and algorithms:

* :ref:`STRUCT/Cartesian2D/Drawing`: the styles, markers and texts of drawings.
* :ref:`STRUCT/Cartesian2D/Components`: drawings composed from shapes and texts, like a box for structured data.
* :ref:`STRUCT/DataModel`: base-classes for data models of one's own.
* :ref:`Graph layout and drawing <STRUCT/Graph/Layout>`

  * :ref:`STRUCT/Graph/Layout/Pipeline`

* :ref:`STRUCT/Path/Generic`

  * :ref:`STRUCT/Path/URI`
  * :ref:`STRUCT/Path/URL`
  * :ref:`STRUCT/Path/URN`
  * :ref:`STRUCT/Path/DOI`
