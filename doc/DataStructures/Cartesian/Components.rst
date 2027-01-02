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
* :ref:`STRUCT/Cartesian2D/Components/Diagram` - :class:`~pyTooling.Cartesian2D.Components.Diagram.DiagramBox`: axes,
  grid lines, titles and a legend around a plot area, like for a Gantt chart.
* :ref:`STRUCT/Cartesian2D/Components/Plot` - :class:`~pyTooling.Cartesian2D.Components.Plot.BarPlot` and
  :class:`~pyTooling.Cartesian2D.Components.Plot.LinePlot`: the data in the plot area of a diagram.
* :ref:`STRUCT/Cartesian2D/Components/Annotation` - :class:`~pyTooling.Cartesian2D.Components.Annotation.MarkerLine` and
  :class:`~pyTooling.Cartesian2D.Components.Annotation.MeasurementLine`: lines, which mark a value or measure a
  distance.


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

A :class:`~pyTooling.Cartesian2D.Components.Diagram.DiagramBox` draws everything around the data of a chart: axes, grid
lines, stripes, titles, and a legend. The data is drawn by :ref:`plots <STRUCT/Cartesian2D/Components/Plot>`, like bars.
For everything else, the caller adds its shapes to the group
:attr:`~pyTooling.Cartesian2D.Components.Diagram.DiagramBox.PlotArea`, and places them by the method ``Position`` of the
axes. These shapes are in front of the plots.

A diagram has up to four axes, one per side. It needs a horizontal and a vertical one. The class of an axis says what
its values are: :ref:`times <STRUCT/Cartesian2D/Components/TimeAxis>`, :ref:`numbers
<STRUCT/Cartesian2D/Components/NumberAxis>`, or :ref:`categories <STRUCT/Cartesian2D/Components/CategoryAxis>`. Its
``side`` says, if it's horizontal or vertical. An axis is given to the initializer of the diagram, or is created with
the diagram as parameter ``parent``.

.. pytooling:canvas::
   :caption: The areas of a diagram. An axis, the title and the legend are optional, but each direction needs an axis.

   from DrawingStyles import AREA, INK, LINE, SMALL_FONT

   NAME =  Font("monospace", 10)
   OUTER = Fill(RGBAColor(128, 128, 128, 0.15))
   PLOT =  Fill(RGBAColor(230, 150, 30, 0.25))

   canvas = Canvas2D(YAxisDirection.Down)

   def area(left, top, width, height, fill, name, description=None):
     Rectangle(
       Point2D(left, top), Point2D(left + width, top), Point2D(left + width, top + height), Point2D(left, top + height),
       stroke=LINE, fill=fill, parent=canvas
     )
     middle = top + height / 2
     lines =  ((name, NAME), ) if description is None else ((name, NAME), (description, SMALL_FONT))
     for index, (text, font) in enumerate(lines):
       Text(
         Point2D(left + width / 2, middle + (index - (len(lines) - 1) / 2) * 14), text, font=font, fill=INK,
         alignment=TextAlignment.Center, anchor=VerticalAnchor.Middle, parent=canvas
       )

   area(0,   0,   560, 24,  OUTER, "Title")
   area(0,   30,  100, 40,  OUTER, "corner", "title of LeftAxis")
   area(100, 30,  360, 40,  AREA,  "TopAxis", "title and unit, labels, ticks")
   area(460, 30,  100, 40,  OUTER, "corner", "title of RightAxis")
   area(0,   70,  100, 130, AREA,  "LeftAxis", "names")
   area(100, 70,  360, 130, PLOT,  "PlotArea", "stripes, grid lines, and the shapes of the caller")
   area(460, 70,  100, 130, AREA,  "RightAxis", "names")
   area(0,   200, 100, 40,  OUTER, "corner", "title of LeftAxis")
   area(100, 200, 360, 40,  AREA,  "BottomAxis", "ticks, labels, title and unit")
   area(460, 200, 100, 40,  OUTER, "corner", "title of RightAxis")
   area(0,   246, 560, 24,  OUTER, "Legend")

   arrow = ArrowMarker(7, 5)
   LineSegment2D(Point2D(100, 70), Point2D(150, 70), stroke=Stroke(2, CurrentColor()), endMarker=arrow, parent=canvas)
   LineSegment2D(Point2D(100, 70), Point2D(100, 120), stroke=Stroke(2, CurrentColor()), endMarker=arrow, parent=canvas)
   for x, y, text in ((106, 80, "0, 0"), (156, 80, "x"), (106, 122, "y")):
     Text(Point2D(x, y), text, font=SMALL_FONT, fill=INK, anchor=VerticalAnchor.Middle, parent=canvas)

The coordinates of the :attr:`~pyTooling.Cartesian2D.Components.Diagram.DiagramBox.PlotArea` begin at its upper left
corner. The y-axis points down. The sizes of the other areas are computed from their texts.

The title of a vertical category axis is in the corner, like the head of a column. Each other axis draws its title
behind its labels. On a vertical axis, it's read from bottom to top.

.. pytooling:canvas::
   :caption: A schedule of four tasks. The legend is a structure box.
   :show-code:

   from pyTooling.Cartesian2D.Components.Diagram   import Category, CategoryAxis, DiagramBox, TimeAxis
   from pyTooling.Cartesian2D.Components.Structure import Compartment, ElementCell, Row, StructureBox, TextCell
   from pyTooling.Cartesian2D.Components.Style     import StructureStyle

   blue =  Fill(RGBAColor(0, 114, 178))
   green = Fill(RGBAColor(0, 158, 115))

   def bar(left, right, middle, fill, parent=None):
     return Rectangle(
       Point2D(left, middle - 5), Point2D(right, middle - 5), Point2D(right, middle + 5), Point2D(left, middle + 5),
       fill=fill, parent=parent
     )

   style =  StructureStyle(Font("sans-serif", 8, characterWidth=0.55), outline=None, headerFill=None, separator=None)
   legend = StructureBox("Legend", compartments=(Compartment(rows=(
     Row((ElementCell(bar(0, 14, 0, blue)),  TextCell("build"))),
     Row((ElementCell(bar(0, 14, 0, green)), TextCell("test")))
   )), ), style=style)

   timeAxis = TimeAxis(0, 600, 360, title="time since the begin")
   taskAxis = CategoryAxis(18, title="task")
   box =      DiagramBox((timeAxis, taskAxis), title="Pipeline", legend=legend)

   for name, depth, begin, end, fill in (
     ("Build",   0, 0,   290, blue),
     ("Compile", 1, 0,   210, blue),
     ("Link",    1, 210, 290, blue),
     ("Test",    0, 300, 570, green)
   ):
     Category(name, depth=depth, categoryID=name, parent=taskAxis)
     bar(timeAxis.Position(begin), timeAxis.Position(end), taskAxis.Position(name), fill, box.PlotArea)

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())

Grid lines are at the primary ticks of the time axis, and a stripe is in every second category. They are drawn behind
the shapes of the plot area.

The fonts, colors, lines and distances are a :class:`~pyTooling.Cartesian2D.Components.Style.DiagramStyle`. By default,
texts and the lines of the axis are drawn in the :class:`~pyTooling.Cartesian2D.Drawing.CurrentColor`, and grid lines
and stripes are translucent, so a diagram fits a light and a dark page. With ``gridLine=None`` or ``stripeFill=None``,
they aren't drawn.


.. _STRUCT/Cartesian2D/Components/DiagramSides:

Axes on Opposite Sides
======================

An axis can be drawn on both sides, e.g. ``side=AxisSide.Top | AxisSide.Bottom``, so a large diagram can be read from
both sides. Or opposite sides have two different axes. They must have the same length, else
:exc:`~pyTooling.Cartesian2D.Components.Diagram.AxisLengthError` is raised.

Each axis draws its grid lines or stripes. If opposite axes have different ones, parameter ``hasGrid=False`` leaves out
the ones of an axis. In the example, the ticks at the top have grid lines, and the ticks below have none.

.. pytooling:canvas::
   :caption: Four axes: names on the left, durations on the right, the runtime at the top, and in minutes below.
   :show-code:

   from pyTooling.Cartesian2D.Components.Diagram import AxisSide, Category, CategoryAxis, DiagramBox, TimeAxis, TimeUnit

   box =       DiagramBox(title="Unit tests")
   timeAxis =  TimeAxis(0, 750, 360, title="runtime", parent=box)
   TimeAxis(0, 750, 360, title="runtime", unit=TimeUnit.Minutes, side=AxisSide.Bottom, hasGrid=False, parent=box)
   names =     CategoryAxis(18, title="platform", parent=box)
   durations = CategoryAxis(18, title="duration", side=AxisSide.Right, hasGrid=False, parent=box)
   for name, seconds in (("Linux", 282), ("Windows", 726), ("macOS", 431)):
     Category(name, categoryID=name, parent=names)
     Category(f"{seconds // 60}:{seconds % 60:02d}", parent=durations)
     middle = names.Position(name)
     LineSegment2D(
       Point2D(0, middle), Point2D(timeAxis.Position(seconds), middle), stroke=Stroke(9, RGBAColor(0, 114, 178)),
       parent=box.PlotArea
     )

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())


.. _STRUCT/Cartesian2D/Components/DiagramLegend:

Legend
======

The legend is any :class:`~pyTooling.Cartesian2D.Components.Component`, like a
:class:`~pyTooling.Cartesian2D.Components.Structure.StructureBox`. Parameter ``legendPosition`` is a
:class:`~pyTooling.Cartesian2D.Components.Diagram.LegendPosition`: by default, the legend is below the diagram. With
``LegendPosition.UpperRight``, ``UpperLeft``, ``LowerLeft`` or ``LowerRight``, it's in a corner of the plot area.

A plot creates a row per series by :meth:`~pyTooling.Cartesian2D.Components.Plot.Plot.CreateLegendRows`: a sample of its
style, and its name. The rows of several plots can be in one legend.

.. pytooling:canvas::
   :caption: A legend in the upper right corner of the plot area. The number axis is longer than needed for the bars.
   :show-code:

   from pyTooling.Cartesian2D.Components.Diagram   import AxisSide, Category, CategoryAxis, DiagramBox, \
                                                          LegendPosition, NumberAxis
   from pyTooling.Cartesian2D.Components.Plot      import BarPlot, BarSeries
   from pyTooling.Cartesian2D.Components.Structure import Compartment, StructureBox
   from pyTooling.Cartesian2D.Components.Style     import StructureStyle

   names =    (Category(name, categoryID=name) for name in ("Linux", "Windows", "macOS"))
   platform = CategoryAxis(90, names, side=AxisSide.Bottom)
   memory =   NumberAxis(0, 2000, 130, title="memory", unit="MiB")

   plot = BarPlot(platform, memory)
   BarSeries("v1.0", {"Linux": 812, "Windows": 1540, "macOS": 977}, Fill(RGBAColor(0, 114, 178)), parent=plot)
   BarSeries("v1.1", {"Linux": 765, "Windows": 1310, "macOS": 980}, Fill(RGBAColor(230, 159, 0)), parent=plot)

   style =  StructureStyle(Font("sans-serif", 8, characterWidth=0.55), headerFill=None, separator=None)
   legend = StructureBox("Release", compartments=(Compartment(rows=plot.CreateLegendRows()), ), style=style)
   box =    DiagramBox((platform, memory), plots=(plot, ), legend=legend, legendPosition=LegendPosition.UpperRight)

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())

In a corner, the legend is in front of the data. The grid lines end at it, so its texts are readable without a filled
background. If it covers shapes, a :class:`~pyTooling.Cartesian2D.Components.Diagram.LegendOverlapWarning` is reported
to a :class:`~pyTooling.Warning.WarningCollector`, and the legend is drawn nevertheless. Another corner, or a longer
axis makes room for it.


.. _STRUCT/Cartesian2D/Components/DiagramCrossing:

Negative Values
===============

If an axis has negative and positive values, the axes cross each other at zero: the line of an axis with its ticks is
drawn at the zero of the crossed axis. The labels stay beside the plot area, so they don't cover the data. The lines are
in front of the data, in a group with the CSS class ``pytooling-diagram-zero``.

Each axis has a parameter ``crossing``, an :class:`~pyTooling.Cartesian2D.Components.Diagram.AxisCrossing`:

* ``AxisCrossing.Zero`` is the default. If zero isn't between the ends of the crossed axis, the line is at the side of
  the plot area.
* ``AxisCrossing.Side`` draws the line always at the side.

A vertical category axis has no line at the side of the plot area, because its names are on stripes. It has one at zero.

.. pytooling:canvas::
   :caption: The line of the category axis is at the zero of the number axis, and its names are below the plot area.
   :show-code:

   from pyTooling.Cartesian2D.Components.Diagram import AxisSide, Category, CategoryAxis, DiagramBox, NumberAxis

   values =   {"Linux": 8, "Windows": -5, "macOS": 12}
   platform = CategoryAxis(60, side=AxisSide.Bottom)
   change =   NumberAxis.FromValues(values.values(), 120, title="change", unit="%")
   box =      DiagramBox((platform, change), title="Runtime compared to the last release")
   zero =     change.Position(0)
   for name, value in values.items():
     Category(name, categoryID=name, parent=platform)
     x = platform.Position(name)
     LineSegment2D(
       Point2D(x, zero), Point2D(x, change.Position(value)), stroke=Stroke(30, RGBAColor(0, 114, 178)),
       parent=box.PlotArea
     )

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())

.. pytooling:canvas::
   :caption: Both axes have negative values.

   from math import sin

   from pyTooling.Cartesian2D.Components.Diagram import AxisSide, DiagramBox, NumberAxis

   angle =  NumberAxis(-4, 4, 360, title="x", side=AxisSide.Bottom)
   sine =   NumberAxis(-1.5, 1.5, 120, title="sin(x)")
   box =    DiagramBox((angle, sine))
   points = (Point2D(angle.Position(x / 10), sine.Position(sin(x / 10))) for x in range(-40, 41))
   Polyline(points, stroke=Stroke(2, RGBAColor(0, 114, 178)), parent=box.PlotArea)

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())


.. _STRUCT/Cartesian2D/Components/DiagramParts:

Parts of the Drawing
====================

Each part of the drawing is a group with CSS classes, so a script or a stylesheet finds it in an SVG image
(:ref:`STRUCT/Cartesian2D/Group2D/SVG`):

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Part
     - CSS classes
   * - whole diagram
     - ``pytooling-diagram``
   * - plot area
     - ``pytooling-diagram-plot``
   * - lines of the axes at zero, in the plot area
     - ``pytooling-diagram-zero``
   * - :ref:`bars <STRUCT/Cartesian2D/Components/BarPlot>`, in the plot area
     - ``pytooling-diagram-bars``
   * - :ref:`lines <STRUCT/Cartesian2D/Components/LinePlot>`, in the plot area
     - ``pytooling-diagram-lines``
   * - :ref:`marker line <STRUCT/Cartesian2D/Components/MarkerLine>`, in the plot area
     - ``pytooling-diagram-marker``
   * - :ref:`measurement line <STRUCT/Cartesian2D/Components/MeasurementLine>`, in the plot area
     - ``pytooling-diagram-measurement``
   * - vertical axis
     - ``pytooling-diagram-labels``, and ``pytooling-sticky-left`` or ``pytooling-sticky-right``
   * - horizontal axis
     - ``pytooling-diagram-axis``, and ``pytooling-sticky-top`` or ``pytooling-sticky-bottom``
   * - corner between two axes
     - ``pytooling-diagram-corner``, ``pytooling-sticky-corner``
   * - legend
     - ``pytooling-diagram-legend``

The ``pytooling-sticky-*`` classes mark the parts, which can stay in view, while a large diagram is moved in its box.
The first child of such a group is its background, a group with the class ``pytooling-sticky-background``. It's
transparent; a stylesheet can fill it, if the group is moved above the plot area.

A :class:`~pyTooling.Cartesian2D.Components.Diagram.Category` can have an ``identifier``, which is written as ``id`` of
the group around its name. If the axis is on both sides, the one on the right gets the suffix ``-right``, and the one
below the plot area gets ``-bottom``.


.. _STRUCT/Cartesian2D/Components/TimeAxis:

Time Axis
=========

A :class:`~pyTooling.Cartesian2D.Components.Diagram.TimeAxis` has a range of times in seconds and a length.
:meth:`~pyTooling.Cartesian2D.Components.Diagram.RangeAxis.Position` converts a time into a coordinate. The axis is
drawn above the plot area, below it, or on both sides: ``side=AxisSide.Top | AxisSide.Bottom``.

With ``side=AxisSide.Left``, ``AxisSide.Right`` or both, the axis is vertical. It begins at its lower end, so a longer
time is higher.

:meth:`~pyTooling.Cartesian2D.Components.Diagram.RangeAxis.ComputeTicks` chooses the ticks:

* A **primary** tick has a label and a grid line. The smallest round distance is taken, at which the labels don't
  overlap. On a horizontal axis, it's at least 30 points. The width of a label is an estimate, as for each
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

.. pytooling:canvas::
   :caption: The same axis above and below the plot area, with a unit and secondary ticks.
   :show-code:

   from pyTooling.Cartesian2D.Components.Diagram import AxisSide, Category, CategoryAxis, DiagramBox, TimeAxis, TimeUnit
   from pyTooling.Cartesian2D.Components.Style   import DiagramStyle

   timeAxis = TimeAxis(0, 750, 360, title="runtime", unit=TimeUnit.Minutes, side=AxisSide.Top | AxisSide.Bottom)
   testAxis = CategoryAxis(18, title="platform")
   box =      DiagramBox((timeAxis, testAxis), style=DiagramStyle(secondaryTickLength=2))
   for name, seconds in (("Linux", 282), ("Windows", 726), ("macOS", 431)):
     Category(name, categoryID=name, parent=testAxis)
     middle = testAxis.Position(name)
     LineSegment2D(
       Point2D(0, middle), Point2D(timeAxis.Position(seconds), middle), stroke=Stroke(9, RGBAColor(0, 114, 178)),
       parent=box.PlotArea
     )

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())


.. pytooling:canvas::
   :caption: Two time axes: the vertical one shows how long the n-th run took.
   :show-code:

   from pyTooling.Cartesian2D.Components.Diagram import AxisSide, DiagramBox, TimeAxis, TimeUnit

   begins =    TimeAxis(0, 14400, 360, title="begin of the run", unit=TimeUnit.Hours, side=AxisSide.Bottom)
   durations = TimeAxis(0, 750, 120, title="runtime", side=AxisSide.Left)
   box =       DiagramBox((begins, durations), title="Runs of a pipeline")
   points =    (Point2D(begins.Position(begin), durations.Position(duration)) for begin, duration in (
     (600, 282), (3900, 726), (7200, 431), (11400, 390), (13800, 610)
   ))
   Polyline(points, stroke=Stroke(2, RGBAColor(0, 114, 178)), parent=box.PlotArea)

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())


.. _STRUCT/Cartesian2D/Components/NumberAxis:

Number Axis
===========

A :class:`~pyTooling.Cartesian2D.Components.Diagram.NumberAxis` has a range of numbers and a length. By default, it's on
the left of the plot area. It begins at its lower end, so a larger number is higher. With ``side=AxisSide.Top`` or
``AxisSide.Bottom``, it's horizontal and begins at its left end.

The distances of its primary ticks are 1, 2, 5, 10, 20, 50 and so on, or 0.5, 0.2, 0.1 and so on. Secondary ticks are
every 0.2, 0.5, 1, 2, 5, 10 and so on. They follow the same rules as those of a
:ref:`time axis <STRUCT/Cartesian2D/Components/TimeAxis>`.

All labels of an axis have the same number of decimals. Very large and very small numbers have a power of ten, which is
drawn once behind the title. Without a title and a unit, the power is drawn alone:

.. list-table::
   :header-rows: 1
   :widths: 30 45 25

   * - Range
     - Labels
     - Title and unit
   * - 0 to 5
     - ``0``, ``1``, ``2``, ``3``, ``4``, ``5``
     - *size in B*
   * - 0 to 1
     - ``0.0``, ``0.2``, ``0.4``, ``0.6``, ``0.8``, ``1.0``
     - *size in B*
   * - 0 to 800,000
     - ``0``, ``200000``, ``400000``, ``600000``, ``800000``
     - *size in B*
   * - reaching 1,000,000
     - ``0.0``, ``0.5``, ``1.0``, ``1.5``, ``2.0``
     - *size in 10⁶ B*
   * - within 0.001
     - ``0``, ``5``, ``10``, ``15``, ``20``
     - *size in 10⁻⁶ B*

Parameter ``thousandsSeparator`` is a text between the groups of three digits. With a narrow space,
``thousandsSeparator="\u202F"``, a label is written as ``200 000``.

The caller chooses the range. :meth:`~pyTooling.Cartesian2D.Components.Diagram.NumberAxis.FromValues` chooses it from
the numbers of the data: it encloses them, and begins and ends at a primary tick. The range encloses zero, unless it's
called with ``hasZero=False``.

.. pytooling:canvas::
   :caption: Columns: a category axis below the plot area, and a number axis, whose range fits the values.
   :show-code:

   from pyTooling.Cartesian2D.Components.Diagram import AxisSide, Category, CategoryAxis, DiagramBox, NumberAxis

   values =   {"Linux": 812, "Windows": 1540, "macOS": 977}
   platform = CategoryAxis(60, title="platform", side=AxisSide.Bottom)
   memory =   NumberAxis.FromValues(values.values(), 120, title="memory", unit="MiB")
   box =      DiagramBox((platform, memory), title="Memory of a job")
   zero =     memory.Position(0)
   for name, value in values.items():
     Category(name, categoryID=name, parent=platform)
     x = platform.Position(name)
     LineSegment2D(
       Point2D(x, zero), Point2D(x, memory.Position(value)), stroke=Stroke(30, RGBAColor(0, 114, 178)),
       parent=box.PlotArea
     )

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())


.. _STRUCT/Cartesian2D/Components/CategoryAxis:

Category Axis
=============

A :class:`~pyTooling.Cartesian2D.Components.Diagram.CategoryAxis` has categories from top to bottom, like the rows of a
chart. All categories have the same height. The axis is drawn on the left of the plot area, on the right, or on both
sides: ``side=AxisSide.Left | AxisSide.Right``.

With ``side=AxisSide.Bottom``, ``AxisSide.Top`` or both, the categories are columns from left to right, and have the
same width. The names are centered. If one name is wider than its column, all names are turned, and read from bottom to
top. For long names, a vertical axis is easier to read.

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


.. _STRUCT/Cartesian2D/Components/Plot:

Plots
*****

A plot draws data into the plot area of a :ref:`diagram <STRUCT/Cartesian2D/Components/Diagram>`. It's derived from
:class:`~pyTooling.Cartesian2D.Components.Plot.Plot`, and has two axes of the diagram: the *key axis* and the *value
axis*. Its data are series. A :class:`~pyTooling.Cartesian2D.Components.Plot.Series` has a name, a value per key, and a
style.

1. Create the axes, and give them to the diagram.
2. Create the plot with both axes, and the diagram as parameter ``parent``.
3. Create the series with the plot as parameter ``parent``.

The diagram draws its plots, when it's drawn. Alternatively, plots are created first, and given to the diagram:
``DiagramBox(axes, plots=(plot, ))``. If an axis of the plot isn't an axis of the diagram, a
:exc:`~pyTooling.Cartesian2D.Components.Diagram.NotInSameDiagramError` is raised. Several plots can share a plot area;
the first one is behind the others.

If a value is outside of its axis, drawing the diagram raises an
:exc:`~pyTooling.Cartesian2D.Components.Diagram.OutOfRangeError`. An axis created by
:meth:`~pyTooling.Cartesian2D.Components.Diagram.NumberAxis.FromValues` encloses all values.

In an SVG image, each shape of a value has a tooltip with the name of the series, the key and the value.

Parameter ``valueFormat`` is a function, which formats a value as text. With it, the values are written at their shapes:
``valueFormat=str`` writes them as they are. If the function returns an empty text, this value isn't written. The font
is the one of the tick labels.


.. _STRUCT/Cartesian2D/Components/BarPlot:

Bars
====

A :class:`~pyTooling.Cartesian2D.Components.Plot.BarPlot` has a
:ref:`category axis <STRUCT/Cartesian2D/Components/CategoryAxis>` as key axis, and a
:ref:`number axis <STRUCT/Cartesian2D/Components/NumberAxis>` or a
:ref:`time axis <STRUCT/Cartesian2D/Components/TimeAxis>` as value axis. The bars are vertical, if the categories are at
the top or bottom, and horizontal, if they are on the left or right.

.. pytooling:canvas::
   :caption: Two series of bars beside each other.
   :show-code:

   from pyTooling.Cartesian2D.Components.Diagram import AxisSide, Category, CategoryAxis, DiagramBox, NumberAxis
   from pyTooling.Cartesian2D.Components.Plot    import BarPlot, BarSeries

   names =    (Category(name, categoryID=name) for name in ("Linux", "Windows", "macOS"))
   platform = CategoryAxis(80, names, side=AxisSide.Bottom)
   memory =   NumberAxis(0, 2000, 120, title="memory", unit="MiB")
   box =      DiagramBox((platform, memory), title="Memory of a job")

   plot = BarPlot(platform, memory, parent=box)
   BarSeries("v1.0", {"Linux": 812, "Windows": 1540, "macOS": 977}, Fill(RGBAColor(0, 114, 178)), parent=plot)
   BarSeries("v1.1", {"Linux": 765, "Windows": 1310, "macOS": 980}, Fill(RGBAColor(230, 159, 0)), parent=plot)

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())

The values of a :class:`~pyTooling.Cartesian2D.Components.Plot.BarSeries` are a dictionary by the ID of the category. A
category without a value, or with the value ``None``, has no bar.

A single bar can have a color of its own. It's added to the series as a
:class:`~pyTooling.Cartesian2D.Components.Plot.Bar` with the series as parameter ``parent``. Both forms can be combined:

.. pytooling:canvas::
   :caption: One bar has a color of its own.
   :show-code:

   from pyTooling.Cartesian2D.Components.Diagram import AxisSide, Category, CategoryAxis, DiagramBox, NumberAxis
   from pyTooling.Cartesian2D.Components.Plot    import Bar, BarPlot, BarSeries

   names =    (Category(name, categoryID=name) for name in ("Linux", "Windows", "macOS"))
   platform = CategoryAxis(60, names, side=AxisSide.Bottom)
   change =   NumberAxis(-10, 15, 120, title="change", unit="%")
   box =      DiagramBox((platform, change), title="Runtime compared to the last release")

   plot =   BarPlot(platform, change, parent=box)
   series = BarSeries("v1.1", {"Linux": -4, "macOS": -6}, Fill(RGBAColor(0, 114, 178)), parent=plot)
   Bar("Windows", 12, fill=Fill(RGBAColor(213, 94, 0)), parent=series)

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())

A bar begins at zero, and grows to the side of its value. If zero isn't on the value axis, the bars begin at the end of
the axis, and a :class:`~pyTooling.Cartesian2D.Components.Plot.TruncatedBarsWarning` is reported to a
:class:`~pyTooling.Warning.WarningCollector`.

A value is written at the outer end of its bar: above a positive value, and below a negative one. At the end of the plot
area, it's written within the bar, in black or white. If the bar is too short, it's written on the other side of zero.
If one value is wider than its vertical bar, all values are turned, and read from bottom to top.

.. pytooling:canvas::
   :caption: Values at the bars. The function adds the sign and the unit.
   :show-code:

   from pyTooling.Cartesian2D.Components.Diagram import AxisSide, Category, CategoryAxis, DiagramBox, NumberAxis
   from pyTooling.Cartesian2D.Components.Plot    import BarPlot, BarSeries

   names =    (Category(name, categoryID=name) for name in ("Linux", "Windows", "macOS", "FreeBSD"))
   platform = CategoryAxis(60, names, side=AxisSide.Bottom)
   change =   NumberAxis(-10, 15, 120, title="change", unit="%")
   box =      DiagramBox((platform, change), title="Runtime compared to the last release")

   plot =   BarPlot(platform, change, valueFormat=lambda value: f"{value:+} %", parent=box)
   values = {"Linux": 8, "Windows": -6.5, "macOS": 15, "FreeBSD": -0.5}
   BarSeries("v1.1", values, Fill(RGBAColor(0, 114, 178)), parent=plot)

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())

The value of a stacked bar is written in its middle. If a bar has no room for its value, the value isn't written, and a
:class:`~pyTooling.Cartesian2D.Components.Plot.ValueOmittedWarning` is reported. The tooltip still has the value.

Parameter ``arrangement`` is a :class:`~pyTooling.Cartesian2D.Components.Plot.BarArrangement`. With
``BarArrangement.Stacked``, a bar begins at the end of the one before. Positive and negative values are stacked on both
sides of zero. The value axis has to enclose the sums. Parameter ``barWidth`` is the part of a category, which its bars
fill.

.. pytooling:canvas::
   :caption: Stacked bars in rows, with a time axis.
   :show-code:

   from pyTooling.Cartesian2D.Components.Diagram import AxisSide, Category, CategoryAxis, DiagramBox, TimeAxis
   from pyTooling.Cartesian2D.Components.Plot    import BarArrangement, BarPlot, BarSeries

   platform = CategoryAxis(20, (Category(name, categoryID=name) for name in ("Linux", "Windows", "macOS")))
   runtime =  TimeAxis(0, 750, 360, title="runtime", side=AxisSide.Bottom)
   box =      DiagramBox((platform, runtime))

   plot = BarPlot(platform, runtime, arrangement=BarArrangement.Stacked, parent=box)
   BarSeries("build", {"Linux": 80,  "Windows": 210, "macOS": 130}, Fill(RGBAColor(0, 114, 178)), parent=plot)
   BarSeries("test",  {"Linux": 202, "Windows": 516, "macOS": 301}, Fill(RGBAColor(0, 158, 115)), parent=plot)

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())


.. _STRUCT/Cartesian2D/Components/LinePlot:

Lines
=====

A :class:`~pyTooling.Cartesian2D.Components.Plot.LinePlot` connects the values of a series by a line. The key axis is a
number axis, a time axis, or a category axis. So the keys are numbers, or the IDs of categories.

The points are connected in the order of the dictionary. A value of ``None`` is a gap in the line. A value between two
gaps is drawn as a dot.

A :class:`~pyTooling.Cartesian2D.Components.Plot.LineSeries` has a :class:`~pyTooling.Cartesian2D.Drawing.Stroke`, and
an optional marker, which is drawn as a dot at each value. It's one of the
:ref:`markers <STRUCT/Cartesian2D/LineMarkers>` of a line's ends, like a
:class:`~pyTooling.Cartesian2D.Drawing.CircleMarker` or a :class:`~pyTooling.Cartesian2D.Drawing.DiamondMarker`.

.. pytooling:canvas::
   :caption: Two lines with dots. One has values, and a gap, because the sixth run failed.
   :show-code:

   from pyTooling.Cartesian2D.Components.Diagram import AxisSide, DiagramBox, NumberAxis
   from pyTooling.Cartesian2D.Components.Plot    import LinePlot, LineSeries

   run =    NumberAxis(1, 10, 360, title="run", side=AxisSide.Bottom)
   memory = NumberAxis(0, 2000, 140, title="memory", unit="MiB")
   box =    DiagramBox((run, memory), title="Memory of a job")

   linux =   {1: 812, 2: 830, 3: 790, 4: 1105, 5: 1120, 6: 1110, 7: 870, 8: 845, 9: 850, 10: 861}
   windows = {1: 1540, 2: 1525, 3: 1610, 4: 1820, 5: 1795, 6: None, 7: 1480, 8: 1390, 9: 1420, 10: 1405}

   lines = LinePlot(run, memory, parent=box)
   LineSeries("Linux", linux, Stroke(1.5, RGBAColor(0, 158, 115)), DiamondMarker(6, 6), parent=lines)

   lines = LinePlot(run, memory, valueFormat=str, parent=box)
   LineSeries("Windows", windows, Stroke(1.5, RGBAColor(0, 114, 178)), CircleMarker(5), parent=lines)

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())

With parameter ``valueFormat``, the values are written at their points: above, or below a local minimum. If there is a
line or another value, a value is moved to the other side, or beside the point. Values of one plot don't overlap each
other. A value without room isn't written, and is reported like the one of a bar. Different plots don't know each other.


.. _STRUCT/Cartesian2D/Components/Annotation:

Annotations
***********

An annotation explains the data in the plot area of a :ref:`diagram <STRUCT/Cartesian2D/Components/Diagram>` by a line
and a text. Like a :ref:`plot <STRUCT/Cartesian2D/Components/Plot>`, it has two axes of the diagram, is added by
parameter ``parent``, and is drawn by the diagram. The first parameter is the axis of its values, and the second one is
the axis crossing it. So it can have either direction. A value is a number on its axis, or the ID of a category.


.. _STRUCT/Cartesian2D/Components/MarkerLine:

Marker Line
===========

A :class:`~pyTooling.Cartesian2D.Components.Annotation.MarkerLine` crosses the whole plot area at a value, like a limit
or a date. A value on a horizontal axis is marked by a vertical line. Its optional text is beside the upper end. A value
on a vertical axis is marked by a horizontal line, whose text is above its right end. If there is no room, the text is
on the other side of the line. By default, the line is dashed.


.. _STRUCT/Cartesian2D/Components/MeasurementLine:

Measurement Line
================

A :class:`~pyTooling.Cartesian2D.Components.Annotation.MeasurementLine` shows the distance of two values of an axis,
like a dimension line in a technical drawing. Parameter ``position`` is the value on the crossed axis, at which the line
is drawn. The caller gives the text.

Each end has a short crossbar and a :ref:`marker <STRUCT/Cartesian2D/LineMarkers>`, which is an arrow by default. If the
line is shorter than three markers, they are outside and point to its ends. The text is in the middle of the line: above
a horizontal one, and on the left of a vertical one, read from bottom to top. A text longer than the line is written
beside it.

.. pytooling:canvas::
   :caption: A marker line and two measurement lines in a schedule.
   :show-code:

   from pyTooling.Cartesian2D.Components.Annotation import MarkerLine, MeasurementLine
   from pyTooling.Cartesian2D.Components.Diagram    import Category, CategoryAxis, DiagramBox, TimeAxis

   time =  TimeAxis(0, 600, 360, title="time since the begin")
   tasks = CategoryAxis(20, (Category(name, categoryID=name) for name in ("Build", "Waiting", "Test", "Upload")))
   box =   DiagramBox((time, tasks))
   for name, begin, end in (("Build", 0, 200), ("Test", 392, 480), ("Upload", 500, 560)):
     middle = tasks.Position(name)
     LineSegment2D(
       Point2D(time.Position(begin), middle), Point2D(time.Position(end), middle),
       stroke=Stroke(11, RGBAColor(0, 114, 178)), parent=box.PlotArea
     )

   red = Stroke(1, RGBAColor(213, 94, 0), LineStyle.Dashed)
   MarkerLine(time, tasks, 575, "deadline", stroke=red, parent=box)
   MeasurementLine(time, tasks, 200, 392, "Waiting", "3:12", parent=box)
   MeasurementLine(time, tasks, 480, 500, "Waiting", "0:20", parent=box)

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())

.. pytooling:canvas::
   :caption: The same lines in the other direction: a limit, and the difference of two bars.
   :show-code:

   from pyTooling.Cartesian2D.Components.Annotation import MarkerLine, MeasurementLine
   from pyTooling.Cartesian2D.Components.Diagram    import AxisSide, Category, CategoryAxis, DiagramBox, NumberAxis
   from pyTooling.Cartesian2D.Components.Plot       import BarPlot, BarSeries

   names =    (Category(name, categoryID=name) for name in ("Linux", "Windows", "macOS"))
   platform = CategoryAxis(70, names, side=AxisSide.Bottom)
   memory =   NumberAxis(0, 2000, 140, title="memory", unit="MiB")
   box =      DiagramBox((platform, memory))

   plot = BarPlot(platform, memory, parent=box)
   BarSeries("v1.0", {"Linux": 812, "Windows": 1540, "macOS": 977}, Fill(RGBAColor(0, 114, 178)), parent=plot)
   red = Stroke(1, RGBAColor(213, 94, 0), LineStyle.Dashed)
   MarkerLine(memory, platform, 1750, "limit of the runner", stroke=red, parent=box)
   MeasurementLine(memory, platform, 812, 1540, "Linux", "728 MiB", parent=box)

   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())
