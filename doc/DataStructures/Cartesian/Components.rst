.. _STRUCT/Cartesian2D/Components:

Components
##########

A component is a composed and parameterized drawing, built from the shapes and texts of
:mod:`pyTooling.Cartesian2D.Drawing`, like the visual of a graph's vertex. It is a model of what it shows, derived from
:class:`~pyTooling.Cartesian2D.Components.Component`:

* :attr:`~pyTooling.Cartesian2D.Components.Component.Size` is known before the component is drawn, so a graph layout can
  place it.
* :meth:`~pyTooling.Cartesian2D.Components.Component.Draw` creates a new
  :class:`~pyTooling.Cartesian2D.Groups.Group2D` at an optional offset, so one component can be drawn any number of
  times. The group's coordinates are relative to the upper left corner of the component, with the y-axis pointing down,
  so the canvas needs ``YAxisDirection.Down``. The group's :attr:`~pyTooling.Cartesian2D.Element2D.Value` is the
  component. The optional parameters ``identifier``, ``cssClasses`` and ``tooltip`` are those of the group
  (:ref:`STRUCT/Cartesian2D/Group2D/SVG`).

These components are implemented:

* :ref:`STRUCT/Cartesian2D/Components/Structure` - :class:`~pyTooling.Cartesian2D.Components.Structure.StructureBox`:
  a box for structured data, like a structure in memory, a class, or a type of a schema.


.. _STRUCT/Cartesian2D/Components/Structure:

Structure Box
*************

A :class:`~pyTooling.Cartesian2D.Components.Structure.StructureBox` has a header with a name on the left, a kind on the
right and a description below them. Its :ref:`compartments <STRUCT/Cartesian2D/Components/Content>` hold rows, whose
cells are aligned in columns.

.. pytooling:canvas::
   :caption: A structure in C: the name, the type and the value of each member.
   :show-code:

   from pyTooling.Cartesian2D.Components.Structure import Compartment, Member, StructureBox

   box = StructureBox("node", "struct", "A node of a doubly linked list in memory.", compartments=(
     Compartment(rows=(
       Member("previous", "struct node*", "NULL"),
       Member("next",     "struct node*", "0x7ffe10"),
       Member("value",    "int",          "42")
     )),
   ))

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())

The box computes its size from the texts and the elements in its cells. The width of a text is an estimate, as for the
:attr:`~pyTooling.Cartesian2D.Drawing.Text.BoundingBox` of a :ref:`text <STRUCT/Cartesian2D/Text>`, so a monospace font
fits best. The description is wrapped to the width of the box; its newlines are kept.


.. _STRUCT/Cartesian2D/Components/Content:

Compartments, Rows and Cells
============================

A :class:`~pyTooling.Cartesian2D.Components.Structure.Compartment` has a line above it, an optional headline, and rows.
A :class:`~pyTooling.Cartesian2D.Components.Structure.Row` has a cell per column, or ``None`` for an empty one. The
columns are aligned over all compartments. A column is as wide as its widest cell, and the last one reaches to the right
side of the box.

Compartments, rows and nested rows are given to the initializer of the element holding them, or are created with it as
parameter ``parent``. An element belonging to another one already raises
:exc:`~pyTooling.Cartesian2D.AlreadyOwnedError`.

.. pytooling:canvas::
   :caption: A class in UML with a compartment for the attributes, the operations, and the exceptions.
   :show-code:

   from pyTooling.Cartesian2D.Components.Structure import Compartment, Member, Row, StructureBox, TextCell

   box = StructureBox("LinkedList", "«class»")

   attributes = Compartment("attributes", parent=box)
   Member("- firstNode", "Node", multiplicity="0..1", parent=attributes)
   Member("- lastNode",  "Node", multiplicity="0..1", parent=attributes)
   Member("- count",     "int",  multiplicity="1",    parent=attributes)

   operations = Compartment("operations", parent=box)
   Member("+ InsertAfterLast(node)", "None", parent=operations)
   Member("+ Remove(node)",          "Node", parent=operations)

   Compartment("exceptions", rows=(Row((TextCell("NodeNotFoundError"), )), ), parent=box)

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())

A cell shows a text or an element, and has an alignment in its column:

* :class:`~pyTooling.Cartesian2D.Components.Structure.TextCell` - a text of one or more lines, with an optional style.
* :class:`~pyTooling.Cartesian2D.Components.Structure.ElementCell` - any drawable shape, segment, text or group, like an
  icon. The cell holds a copy of the element, and places it by its
  :attr:`~pyTooling.Cartesian2D.Element2D.DecoratedBoundingBox`, whatever its coordinates are. A row grows with its
  highest cell.

A :class:`~pyTooling.Cartesian2D.Components.Structure.Member` is a row made from texts: a name, a type, a value, and a
multiplicity aligned to the right. A column, which no row uses, takes no room.

A cell can't be changed after its creation, so any number of rows can share it, like the icons in this example:

.. pytooling:canvas::
   :caption: Icons in cells: a filled circle for a passed testcase, and a cross for a failed one.
   :show-code:

   from pyTooling.Cartesian2D.Components.Structure import Compartment, ElementCell, Row, StructureBox, TextCell

   red =    Stroke(2, RGBAColor(213, 94, 0))
   passed = ElementCell(Circle(Point2D(0, 0), 4, fill=Fill(RGBAColor(0, 158, 115))))
   failed = ElementCell(Group2D(None, (
     LineSegment2D(Point2D(0, 0), Point2D(7, 7), stroke=red),
     LineSegment2D(Point2D(0, 7), Point2D(7, 0), stroke=red)
   )))

   box =   StructureBox("Registers", "testsuite")
   tests = Compartment(parent=box)
   for icon, name, duration in (
     (passed, "Reset",       "0.2 s"),
     (failed, "WriteEnable", "12.7 s"),
     (passed, "ReadBack",    "1.4 s")
   ):
     Row((icon, TextCell(name), TextCell(duration, alignment=TextAlignment.Right)), parent=tests)

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())

A row can hold nested rows. They are indented, and a line on their left connects them with the row holding them. With
``isSection=True``, a line above a row separates it from the rows above.

.. pytooling:canvas::
   :caption: A type of a schema: two attributes, and a sequence of elements holding a choice.
   :show-code:

   from pyTooling.Cartesian2D.Components.Structure import Compartment, Member, StructureBox
   from pyTooling.Cartesian2D.Components.Style     import TextStyle

   muted = TextStyle(Font("monospace", 10, fontStyle=FontStyle.Italic), Fill(RGBAColor(118, 118, 118)))

   box = StructureBox("testcase", "«complexType»", compartments=(
     Compartment(rows=(
       Member("@name",     "xsd:string", multiplicity="required"),
       Member("@duration", "xsd:float",  multiplicity="optional"),
       Member("sequence", isSection=True, style=muted, rows=(
         Member("Title", "xsd:string", multiplicity="0..1"),
         Member("choice", style=muted, rows=(
           Member("Failure", "message"),
           Member("Error",   "message")
         ))
       )),
       Member("Output", "xsd:string", multiplicity="0..*")
     )),
   ))

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())


.. _STRUCT/Cartesian2D/Components/Style:

Styles
======

A :class:`~pyTooling.Cartesian2D.Components.Style.StructureStyle` has the fonts, colors, lines and distances of a box.
It can't be changed after its creation, so any number of boxes can share it. The bold font of the name, the small font
of the kind, description and headlines, and the distances follow from the font, if they aren't given.

By default, texts and lines are drawn in the :class:`~pyTooling.Cartesian2D.Drawing.CurrentColor`, and the header's area
is translucent, so a box fits a light and a dark page.

A :class:`~pyTooling.Cartesian2D.Components.Style.TextStyle` gives the texts of a row or of a cell another font or
color. The style of a cell replaces the style of its row; a font or color, which isn't given, is the one of the box.

.. pytooling:canvas::
   :caption: Two boxes sharing a style with sharp corners, colored areas, and higher rows.
   :show-code:

   from pyTooling.Cartesian2D.Components.Structure import Compartment, Member, StructureBox
   from pyTooling.Cartesian2D.Components.Style     import StructureStyle, TextStyle

   style = StructureStyle(
     Font("monospace", 9),
     textFill=Fill(RGBAColor(0, 0, 0)),
     headerFill=Fill(RGBAColor(230, 159, 0)),
     bodyFill=Fill(RGBAColor(255, 248, 230)),
     outline=Stroke(1, RGBAColor(119, 119, 119)),
     corner=None,
     rowHeight=18
   )
   key = TextStyle(Font("monospace", 9, bold=True))

   canvas = Canvas2D(YAxisDirection.Down)
   for x, name, reference in ((0, "Order", "customerID"), (150, "Customer", "addressID")):
     box = StructureBox(name, compartments=(
       Compartment(rows=(Member("id", "int", style=key), Member(reference, "int"))),
     ), style=style)
     canvas.AddChild(box.Draw(Offset2D(x, 0)))


.. _STRUCT/Cartesian2D/Components/Rows:

Lines between Rows
==================

A row with an ID can be found in the drawing, so a line can start or end at it. The ID is any hashable object, unique in
its box; a second row with the same ID raises
:exc:`~pyTooling.Cartesian2D.Components.Structure.DuplicateRowIDError`.

* The drawn group has a :ref:`port <STRUCT/Cartesian2D/Port>` on both sides of the row, or only on one side, e.g. with
  parameter ``portSides=RowSide.Right``. The port's ID is the tuple ``(rowID, RowSide.Left)`` or
  ``(rowID, RowSide.Right)``, with a member of :class:`~pyTooling.Cartesian2D.Components.Structure.RowSide`. The header
  has ports on both sides, with ``None`` as row ID.
* :meth:`~pyTooling.Cartesian2D.Components.Structure.StructureBox.RowPosition` returns the vertical middle of the row
  relative to the upper side of the box, without drawing it.

.. pytooling:canvas::
   :caption: A pointer from a row to the header of another box.
   :show-code:

   from pyTooling.Cartesian2D.Components.Structure import Compartment, Member, RowSide, StructureBox

   linkedList = StructureBox("list", compartments=(
     Compartment(rows=(Member("first", rowID="first"), Member("count"))),
   ))
   node = StructureBox("node", compartments=(
     Compartment(rows=(Member("next"), Member("value"))),
   ))

   canvas = Canvas2D(YAxisDirection.Down)
   source = linkedList.Draw()
   target = node.Draw(Offset2D(100, 0))
   canvas.AddChild(source)
   canvas.AddChild(target)

   LineSegment2D(
     source.Ports["first", RowSide.Right].AbsolutePosition,
     target.Ports[None, RowSide.Left].AbsolutePosition,
     stroke=Stroke(1, CurrentColor()), endMarker=ArrowMarker(), parent=canvas
   )

As a row has ports on both sides, one row can link to a target on its left and to another on its right:

.. pytooling:canvas::
   :caption: A node of a tree: the row ``children`` links to the left and to the right child.
   :show-code:

   from pyTooling.Cartesian2D.Components.Structure import Compartment, Member, RowSide, StructureBox

   def createNode():
     return StructureBox("Node", "struct", compartments=(
       Compartment(rows=(Member("value", "int"), Member("children", "Node*[2]", rowID="children"))),
     ))

   canvas = Canvas2D(YAxisDirection.Down)
   parent = createNode().Draw(Offset2D(125, 0))
   canvas.AddChild(parent)

   for side, x in ((RowSide.Left, 0), (RowSide.Right, 250)):
     child = createNode()
     canvas.AddChild(child.Draw(Offset2D(x, 80)))

     start =  parent.Ports["children", side].AbsolutePosition
     middle = x + child.Size.Width / 2
     Polyline(
       (start, Point2D(middle, start.Y), Point2D(middle, 80)),
       stroke=Stroke(1, CurrentColor()), endMarker=ArrowMarker(), parent=canvas
     )

A :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout` places the boxes of a graph and routes the lines between them
(:ref:`STRUCT/Graph/Layout`). Its function ``size`` returns the size of a vertex' box, and its function ``port`` the
position of the row, at which an edge starts. The canvas builder draws the edges and the outlines, so the style of the
boxes has no outline.

.. pytooling:canvas::
   :caption: Two boxes placed by a layered layout, connected from a row to the header.
   :show-code:

   from pyTooling.Graph                            import Graph, Vertex
   from pyTooling.Graph.Layout                     import LayoutDirection, Port, PortSide
   from pyTooling.Graph.Layout.Drawing             import CanvasBuilder
   from pyTooling.Graph.Layout.Layered             import LayeredLayout
   from pyTooling.Cartesian2D.Components.Structure import Compartment, Member, StructureBox
   from pyTooling.Cartesian2D.Components.Style     import StructureStyle

   style =    StructureStyle(outline=None)
   order =    StructureBox("Order", "table", compartments=(Compartment(rows=(
     Member("id",         "int"),
     Member("customerID", "int", rowID="customerID"),
     Member("date",       "date")
   )), ), style=style)
   customer = StructureBox("Customer", "table", compartments=(Compartment(rows=(
     Member("id",   "int"),
     Member("name", "str")
   )), ), style=style)

   graph =  Graph()
   source = Vertex(value=order, graph=graph)
   target = Vertex(value=customer, graph=graph)
   source.EdgeToVertex(target, edgeValue="customerID")

   def port(vertex, edge):
     isSource = vertex is edge.Source
     return Port(
       PortSide.East if isSource else PortSide.West,
       offset=vertex.Value.RowPosition(edge.Value if isSource else None)
     )

   layout = LayeredLayout(
     direction=LayoutDirection.LeftToRight,
     label=lambda vertex: "",
     size=lambda vertex: vertex.Value.Size,
     port=port
   ).Compute(graph)

   margin =  2
   line =    Stroke(1, CurrentColor())
   builder = CanvasBuilder(margin=margin, vertexStroke=line, edgeStroke=line, vertexCorner=ArcCorner(4))
   canvas =  builder.Build(layout)
   corner =  layout.BoundingBox
   for placement in layout.Placements:
     area = placement.BoundingBox
     canvas.AddChild(placement.Vertex.Value.Draw(
       Offset2D(area.MinX - corner.MinX + margin, area.MinY - corner.MinY + margin)
     ))


.. _STRUCT/Cartesian2D/Components/Diagram:

Diagram
*******

The module :mod:`pyTooling.Cartesian2D.Components.Diagram` has the parts of a diagram, which are the same for many
charts. The fonts, colors, lines and distances of a diagram are a
:class:`~pyTooling.Cartesian2D.Components.Style.DiagramStyle`.


.. _STRUCT/Cartesian2D/Components/TimeAxis:

Time Axis
=========

A :class:`~pyTooling.Cartesian2D.Components.Diagram.TimeAxis` has a range of times in seconds and a length.
:meth:`~pyTooling.Cartesian2D.Components.Diagram.TimeAxis.Position` converts a time into a coordinate. The axis is drawn
above the plot area, below it, or on both sides: ``side=AxisSide.Top | AxisSide.Bottom``.

:meth:`~pyTooling.Cartesian2D.Components.Diagram.TimeAxis.ComputeTicks` chooses the ticks:

* A **primary** tick has a label and a grid line. The smallest round distance is taken, at which the labels don't
  overlap, but at least 30 points. The width of a label is an estimate, as for each
  :ref:`text <STRUCT/Cartesian2D/Text>`.
* A **secondary** tick between two primary ones is shorter, and has no label and no grid line. There are secondary ticks
  only, if the style gives them a length, like ``DiagramStyle(secondaryTickLength=2)``. They are left out, if they are
  closer than 4 points.

The lengths of both kinds belong to the :class:`~pyTooling.Cartesian2D.Components.Style.DiagramStyle`.

.. list-table::
   :header-rows: 1
   :widths: 30 35 35

   * - Unit
     - Distances of primary ticks
     - Distances of secondary ticks
   * - parts of a second
     - 0.5, 0.2, 0.1 seconds, and so on
     - 0.1, 0.05, 0.02 seconds, and so on
   * - seconds
     - 1, 2, 5, 10, 15, 30 seconds
     - 0.2, 0.5, 1, 2, 5, 10 seconds
   * - minutes
     - 1, 2, 5, 10, 15, 30 minutes
     - 10, 30 seconds, 1, 2, 5, 10 minutes
   * - hours
     - 1, 2, 4, 6, 12 hours
     - 10, 30 minutes, 1, 1, 2 hours
   * - days
     - 1, 2, 5, 10, 20, 50 days, and so on
     - 6, 12 hours, 1, 2, 5, 10 days, and so on

A label is written as ``m:ss``, with decimals for parts of a second. If the axis reaches one hour, each label is written
as ``h:mm:ss``. The unit is drawn behind the title, like *runtime in m:ss*.

With a :class:`~pyTooling.Cartesian2D.Components.Diagram.TimeUnit`, the labels are plain numbers in this unit. The
distances are round in it: 1, 2, 5, 10, 20 and so on, with secondary ticks every 0.2, 0.5, 1, 2, 5 and so on. The title
is drawn as *runtime in min*. The values of the ticks are still in seconds.

.. code-block:: Python

   from pyTooling.Cartesian2D.Components.Diagram import TimeAxis, TimeUnit
   from pyTooling.Cartesian2D.Components.Style   import DiagramStyle

   style = DiagramStyle(secondaryTickLength=2)

   axis = TimeAxis(0, 420, 150, title="runtime")
   print(axis.Position(105))                                            # 37.5
   print(axis.Unit)                                                     # m:ss
   print([t.Label for t in axis.ComputeTicks(style) if t.IsPrimary])    # ['0:00', '2:00', '4:00', '6:00']

   axis = TimeAxis(0, 420, 150, title="runtime", unit=TimeUnit.Seconds)
   print(axis.Unit)                                                     # s
   print([t.Label for t in axis.ComputeTicks(style) if t.IsPrimary])    # ['0', '100', '200', '300', '400']
   print([t.Value for t in axis.ComputeTicks(style)][:4])               # [0.0, 20.0, 40.0, 60.0]


.. _STRUCT/Cartesian2D/Components/CategoryAxis:

Category Axis
=============

A :class:`~pyTooling.Cartesian2D.Components.Diagram.CategoryAxis` has categories from top to bottom, like the rows of a
chart. All categories have the same height. The axis is drawn on the left of the plot area, on the right, or on both
sides: ``side=AxisSide.Left | AxisSide.Right``.

The items on the axis are its categories. A :class:`~pyTooling.Cartesian2D.Components.Diagram.Category` has a name,
which is indented by its depth, and an optional :class:`~pyTooling.Cartesian2D.Components.Style.TextStyle`. It's given
to the initializer of the axis, or is created with the axis as parameter ``parent``.

A category with an ID is found by :meth:`~pyTooling.Cartesian2D.Components.Diagram.CategoryAxis.Position`, which returns
the middle of the category. The ID is any hashable object, unique on its axis. A second category with the same ID raises
:exc:`~pyTooling.Cartesian2D.Components.Diagram.DuplicateCategoryIDError`.

.. code-block:: Python

   from pyTooling.Cartesian2D.Components.Diagram import Category, CategoryAxis

   axis = CategoryAxis(18)
   Category("Build",         categoryID="build", parent=axis)
   Category("Test on Linux", categoryID="test", depth=1, parent=axis)

   print(axis.Length)            # 36
   print(axis.Position("test"))  # 27.0

The method ``ComputeThickness`` of both axes returns the room, which the labels and the title need beside the plot area.
So the width of the names is known, before the length of the time axis is chosen.
