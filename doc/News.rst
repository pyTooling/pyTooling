.. _NEWS:

News
####

See :gh:`pyTooling Release Pages <pyTooling/pyTooling/releases>` for detail release notes on every
release.


Version 10.x (2026)
*******************

.. topic:: :gh:`v10.14.0 - unreleased <pyTooling/pyTooling/releases/v10.14.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Cartesian2D`

     * A :class:`~pyTooling.Cartesian2D.Groups.Group2D` can have an identifier, CSS classes and a tooltip. The
       :class:`~pyTooling.Cartesian2D.Render.SVG.SVGRenderer` writes them as ``id``, ``class`` and ``<title>``, so a
       script or a stylesheet finds the group in the SVG image, and a browser shows the tooltip
       (:ref:`STRUCT/Cartesian2D/Group2D/SVG`). :meth:`Component.Draw()
       <pyTooling.Cartesian2D.Components.Component.Draw>` takes them, too.
     * Parameter ``identifierPrefix`` of the :class:`~pyTooling.Cartesian2D.Render.SVG.SVGRenderer` keeps identifiers
       unique, when an HTML page embeds several images.
     * Parameter ``isMonospaced`` of :class:`~pyTooling.Cartesian2D.Drawing.Font`: in an SVG image, a text in a
       monospaced font is as wide as computed, whatever font the viewer has.
     * :class:`~pyTooling.Cartesian2D.Components.Diagram.TimeAxis` converts times into coordinates of a diagram, and
       chooses primary and secondary ticks, which are round in hours, minutes, seconds, or in a given unit. A
       :class:`~pyTooling.Cartesian2D.Components.Style.DiagramStyle` has the fonts, colors, lines and distances of a
       diagram (:ref:`STRUCT/Cartesian2D/Components/Diagram`). The axis is horizontal or vertical.
     * :class:`~pyTooling.Cartesian2D.Components.Diagram.NumberAxis` is an axis of numbers, vertical or horizontal.
       :meth:`NumberAxis.FromValues() <pyTooling.Cartesian2D.Components.Diagram.NumberAxis.FromValues>` chooses a range,
       which encloses the values, and begins and ends at a tick. Large and small numbers have a power of ten behind the
       title (:ref:`STRUCT/Cartesian2D/Components/NumberAxis`).
     * :class:`~pyTooling.Cartesian2D.Components.Diagram.CategoryAxis` has a name per category, like the rows or columns
       of a chart, and converts the ID of a category into a coordinate.
     * :class:`~pyTooling.Cartesian2D.Components.Diagram.DiagramBox` draws up to four axes, grid lines, stripes, titles
       and a legend around a plot area. The data is drawn by plots, or by shapes of the caller. Its parts have CSS
       classes in an SVG image. If there are negative values, the axes cross each other at zero
       (:ref:`STRUCT/Cartesian2D/Components/DiagramCrossing`). The legend is below the diagram, or in a corner of the
       plot area (:ref:`STRUCT/Cartesian2D/Components/DiagramLegend`).
     * :class:`~pyTooling.Cartesian2D.Components.Plot.BarPlot` draws the values of several series as vertical or
       horizontal bars, beside each other or stacked. A single bar can have a color of its own, and
       the values can be written at the bars (:ref:`STRUCT/Cartesian2D/Components/BarPlot`).
     * :class:`~pyTooling.Cartesian2D.Components.Plot.LinePlot` connects the values of a series by a line, with optional
       dots and values at its points (:ref:`STRUCT/Cartesian2D/Components/LinePlot`).
     * In the plot area of a diagram, a :class:`~pyTooling.Cartesian2D.Components.Annotation.MarkerLine` marks a value,
       and a :class:`~pyTooling.Cartesian2D.Components.Annotation.MeasurementLine` shows the distance of two values
       (:ref:`STRUCT/Cartesian2D/Components/Annotation`).
     * Parameter ``characters`` of :class:`~pyTooling.Cartesian2D.Render.TikZ.TikZRenderer` names LaTeX code for a
       character. A control character, which LaTeX doesn't accept, is drawn as an empty box, and reported by an
       :class:`~pyTooling.Cartesian2D.Render.UnsupportedCharacterWarning` (:ref:`RENDER/Cartesian2D/TikZ/Characters`).
     * :class:`~pyTooling.Cartesian2D.Drawing.HatchFill`, :class:`~pyTooling.Cartesian2D.Drawing.CrossHatchFill` and
       :class:`~pyTooling.Cartesian2D.Drawing.DotFill` are fills with a pattern of lines or dots, so a reader
       distinguishes areas without colors. All renderers draw them (:ref:`STRUCT/Cartesian2D/PatternFill`).

   * :mod:`pyTooling.Tracing`

     * :class:`~pyTooling.Tracing.Render.Cartesian2D.Cartesian2DRenderer` draws the Gantt chart of a trace as SVG image,
       TikZ picture, PNG or PDF. The bar of a running job is hatched. An SVG image has tooltips, and fits a light and a
       dark page (:ref:`TRACING/Render/Cartesian2D`).

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Dependency`

     * A requirement, whose marker names several extras (``extra == "xml" or extra == "all"``), was a requirement of
       the first one only.
     * If a requirements file states a package, which an included file states with extras, the extras were lost. Like
       pip, :attr:`RequirementsFile.AllRequirements <pyTooling.Dependency.Python.RequirementsFile.AllRequirements>`
       combines the extras of all statements.
     * A :class:`~pyTooling.Dependency.Resolver.Resolver` didn't report a requirement, which no release matches. It's an
       :class:`~pyTooling.Dependency.UnresolvedRequirementWarning` now.

   .. rubric:: Documentation

   * The page about package dependencies shows the layers from a license to a dependency table
     (:ref:`DEPENDENCIES/Layers`), and explains how requirements are resolved
     (:ref:`DEPENDENCIES/Resolver/Steps`) and how the license of a release is found (:ref:`DEPENDENCIES/License`).

   .. rubric:: Changes

   * :mod:`pyTooling.Tracing.Render`

     * The legend of a Gantt chart is above the rows, and the chart is higher by the legend's height. It was within the
       rows and covered bars. ``MatplotlibRenderer(layout, legendLocation="upper right")`` places it there again.
     * An unknown ``legendLocation`` raises a :exc:`ValueError`, when the
       :class:`~pyTooling.Tracing.Render.Matplotlib.MatplotlibRenderer` is created.

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Tracing.Render`

     * The rows of a Gantt chart are indented by their depth. The labels were aligned to the right, so the indentation
       wasn't visible.
     * :class:`~pyTooling.Tracing.Render.Matplotlib.MatplotlibRenderer`: the ticks of the time axis are round in
       seconds, minutes or hours. They were e.g. at 1:40, 3:20 and 5:00.
     * :class:`~pyTooling.Tracing.Render.Matplotlib.MatplotlibRenderer`: a ``legendLocation`` beside the rows, like
       ``"outside right upper"``, is supported. It raised a :exc:`ValueError`.

.. topic:: :gh:`v10.13.0 - 31.12.2026 <pyTooling/pyTooling/releases/v10.13.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Filesystem`

     * :class:`~pyTooling.Filesystem.UnsupportedElementWarning` reports a device, pipe or socket found while scanning.
     * :attr:`File.Device <pyTooling.Filesystem.File.Device>` is the number of the device containing the file.

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Filesystem`

     * A scanned directory converted to a tree (:meth:`~pyTooling.Filesystem.Directory.ToTree`) can be rendered. It
       raised a :exc:`TypeError`, as the nodes of files had no size, and a symbolic link has none.
     * Two files of different filesystems aren't taken for one hard-linked file any more, if they have the same ID.
     * A device, pipe or socket is skipped. It stopped the scan with a :exc:`~pyTooling.Filesystem.FilesystemError`.

   .. rubric:: Documentation

   * The documentation is built with pyTooling.Sphinx 1.6: classes are shown as diagrams with their fields, properties
     and methods, and code blocks have a copy button.
   * The page :ref:`Filesystem <FILESYS>` compares :mod:`pyTooling.Filesystem` with the standard library, scandir-rs,
     folderstats, dutree and Directory Tree. It explains, that :attr:`~pyTooling.Filesystem.Base.Size` counts a
     hard-linked file once.

.. topic:: :gh:`v10.12.0 - 31.12.2026 <pyTooling/pyTooling/releases/v10.12.0>`

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.GenericPath`

     * Appending to the root path gives an absolute path: ``Path.Parse("/") / "things"`` equals ``/things``. It was a
       relative path with an additional empty element. The new path keeps the root of the left path, also if the right
       path is absolute.

   * :mod:`pyTooling.URI`

     * The messages and notes of a :exc:`~pyTooling.URI.URLError` show ``***`` instead of the password in the quoted
       URL. ``URL.Parse(url, hideUsername=True)`` hides the user name, too.
     * An ``@`` in a user name or password, which isn't percent-encoded, is named as such. The message said, that the
       port isn't a number.
     * A password may contain a ``:``, as :rfc:`3986` allows it.

   .. rubric:: Documentation

   * Each :ref:`schema <SCHEMAS>` pyTooling ships has a diagram of its types, drawn from the schema by pyTooling.Sphinx
     1.5 and zoomable in the page.
   * The page :ref:`GenericPath <STRUCT/Path>` compares a POSIX path, a VHDL path name and a jq path in a drawing. The
     parts of a :ref:`URI <STRUCT/Path/URI>`, a :ref:`URL <STRUCT/Path/URL>`, a :ref:`URN <STRUCT/Path/URN>` and a
     :ref:`DOI <STRUCT/Path/DOI>` are drawn alike.
   * The :ref:`example graph <STRUCT/Graph>` is more compact and has four more edges.

.. topic:: :gh:`v10.11.0 - 29.12.2026 <pyTooling/pyTooling/releases/v10.11.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Cartesian2D.Drawing`

     * The start and the end of a line segment, an arc, a Bezier curve, an open path or an open polyline can have a
       marker: parameters ``startMarker`` and ``endMarker``, properties
       :attr:`~pyTooling.Cartesian2D.Drawing.LineMarkersMixin.StartMarker` and
       :attr:`~pyTooling.Cartesian2D.Drawing.LineMarkersMixin.EndMarker`. A
       :class:`~pyTooling.Cartesian2D.Drawing.Marker` is a filled, hollow or open arrowhead, a diamond, a rectangle, a
       circle, a bar, a cross, or any shape or group, e.g. ``ArrowMarker(filled=False)``
       (:ref:`STRUCT/Cartesian2D/LineMarkers`).
     * A :class:`~pyTooling.Cartesian2D.Shapes.Port` draws the same markers, e.g. the pins of a symbol: in the port's
       direction, and centered on the port, outside or inside the shape
       (:class:`~pyTooling.Cartesian2D.Shapes.MarkerPlacement`, :ref:`STRUCT/Cartesian2D/PortMarkers`).

   * :mod:`pyTooling.Cartesian2D.Components`

     * A :class:`~pyTooling.Cartesian2D.Components.Structure.StructureBox` draws structured data, like a structure in
       memory, a class, or a type of a schema: a header, compartments, and rows of texts or drawable elements, which can
       be nested. Its size and the positions of its rows are known before it is drawn, so a graph layout can place and
       connect it (:ref:`STRUCT/Cartesian2D/Components/Structure`).

   * :mod:`pyTooling.Graph.Layout`

     * ``CanvasBuilder(edgeStartMarker=..., edgeEndMarker=...)`` selects the line markers at the start and end of the
       edges, like a hollow arrowhead. A derived class selects them per edge by overriding
       :meth:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder._EdgeStartMarker` and
       :meth:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder._EdgeEndMarker`.
     * :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout` draws a self-loop at the side and offset of its requested
       port, if the side faces along the rank, e.g. on the left of a box, or at a row (see
       :ref:`STRUCT/Graph/Layout/Ports`). The functions ``port`` and ``edgePort`` are called for self-loops, too.
     * Lines end at the outer end of a port's marker, like at the circle of an inverted output
       (:attr:`Port.LinePosition <pyTooling.Cartesian2D.Shapes.Port.LinePosition>`).
       ``LayeredLayout(portMarkerLength=...)`` reserves the room for the markers.

   * :mod:`pyTooling.LinkedList`

     * :meth:`~pyTooling.LinkedList.LinkedList.FromValues` creates a linked list from values, a new node for each value.
     * :meth:`~pyTooling.LinkedList.LinkedList.RemoveByIndex` removes the node at a position, and returns it.
     * A negative index counts from the last node, as in a :class:`list`: ``linkedList[-1]``. It raised an
       :exc:`~pyTooling.LinkedList.InternalError`.
     * A ``for`` loop over a linked list iterates its values, and ``value in linkedList`` searches a value. Both ended
       with a :exc:`ValueError` after the last node.

   * :mod:`pyTooling.TerminalUI`

     * Constants for two common exit codes:

       * :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.ERROR_EXIT_CODE` (1): a known error ended the application.
       * :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.COMMAND_LINE_ERROR_EXIT_CODE` (2): the command line is
         wrong.

   .. rubric:: Changes

   * :mod:`pyTooling.Graph.Layout`

     * The arrowheads drawn by :class:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder` end at the border of the box, also
       with wide lines; before, their outline reached into the box.
     * The default arrowhead is 8 long and 6 wide, whatever the layout's ``arrowLength``:
       ``edgeEndMarker=ArrowMarker(12, 8)`` draws a larger one. The parameters ``arrowLength`` and ``arrowWidth`` of
       :class:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder` and their properties are deprecated; they are removed in
       v11.0.0.

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Common`

     * :func:`~pyTooling.Common.readResourceFile` read a file in the platform's encoding. On Windows, a non-ASCII
       character was garbled or raised a :exc:`UnicodeDecodeError`. Resource files are read as UTF-8 now.

   * :mod:`pyTooling.LinkedList`

     * :meth:`~pyTooling.LinkedList.LinkedList.Reverse` didn't change the references to the previous nodes. After
       reversing a list, iterating backwards, a second call or removing the last node gave wrong results or lost nodes.

   * :mod:`pyTooling.Cartesian2D.Render.SVG`

     * :class:`~pyTooling.Cartesian2D.Render.SVG.SVGRenderer` cut off the tip of an acute corner's outline, if it was
       longer than 4 times the stroke's width, e.g. of a long arrowhead. The limit is 10 times now, as in TikZ.

   * :mod:`pyTooling.TerminalUI`

     * :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintException` reported a mistyped command or option as a
       bug of the program, with a traceback and exit code 241. The message and the command's usage are printed now, and
       the exit code is 2 (:meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintArgumentError`).

   * :mod:`pyTooling.Graph.Layout`

     * :class:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder` drew the outline of an arrowhead dashed, if the edge is
       dashed. It is solid now.
     * :class:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder` with an ``edgeCorner`` drew the dot of a junction beside
       the line, if the line was bent at the junction or close to it. The bend stays sharp there.
     * With ``mergeEdges=True`` and ports requested without a name, an edge closing a cycle and an edge from the
       previous rank were put onto one line, if they share a port: a route ran diagonally or through a box.
     * A junction was missing in a layout with ``mergeEdges=True``, if the coordinates of its lines differed by a
       rounding error.

   .. rubric:: Documentation

   * :ref:`URI <STRUCT/Path/URI>`, :ref:`URL <STRUCT/Path/URL>`, :ref:`URN <STRUCT/Path/URN>` and
     :ref:`DOI <STRUCT/Path/DOI>` have a page each. The protocols, the host, the path and the operations of a URL are
     documented.
   * The dependency tables read only the license overrides shared by every repository (:gh:`pyTooling/PackageOverrides
     <pyTooling/PackageOverrides>`): they state ``igraph`` and ``networkx`` too, so
     :file:`doc/Dependency.PackageOverrides.yaml` is removed. It replaced the shared license of ``igraph``, which names
     the licenses of the bundled C code, by an older statement.
   * The diagrams of trees, graphs and statemachines are drawn by :mod:`pyTooling.Graph.Layout`, in one style and at the
     size of the text, instead of by Mermaid. The class hierarchies of the :ref:`arguments <CLIABS/Arguments:Overview>`
     are class trees, read from the classes.
   * The :ref:`generic path <STRUCT/Path>` is documented, with an example deriving a path with other delimiters.
   * The :ref:`overview of the data structures <STRUCT>` shows a drawing and an example of each data structure.
   * The page of the :ref:`doubly linked list <STRUCT/LinkedList>` describes all properties, operations and exceptions;
     its examples are corrected.

.. topic:: :gh:`v10.10.0 - 27.12.2026 <pyTooling/pyTooling/releases/v10.10.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Graph.GraphML`

     * :meth:`GraphMLDocument.FromGraph() <pyTooling.Graph.GraphML.GraphMLDocument.FromGraph>` writes the weights of
       vertices, edges and links, the kinds of edges and links, and the key-value-pairs of the graph and its subgraphs.
     * :meth:`AttributeTypes.FromValue() <pyTooling.Graph.GraphML.AttributeTypes.FromValue>` returns the attribute type
       of a value, :meth:`AttributeTypes.Union() <pyTooling.Graph.GraphML.AttributeTypes.Union>` the type fitting two
       types.

   * :mod:`pyTooling.Graph.Layout`

     * ``LayeredLayout(modelOrder=True)`` keeps the order, in which the graph's vertices and edges were created, where
       the crossing reduction finds equally good orders. It adds no crossings between neighbouring ranks
       (:attr:`~pyTooling.Graph.Layout.Layered.LayeredLayout.ModelOrder`).
     * Compound vertices: the box of a vertex holds the layouts of subgraphs, e.g. the regions of a composite state or
       the content of a hierarchical block. The function given by ``LayeredLayout(children=...)`` returns the subgraphs
       of a vertex. The box' regions and their layouts are in
       :attr:`VertexPlacement.Regions <pyTooling.Graph.Layout.VertexPlacement.Regions>`. Every region can have groups,
       and a compound vertex can be a member of a group.
     * ``LayeredLayout(edgeLabelPosition=EdgeLabelPosition.Source)`` places the edges' labels at the start of their
       lines, e.g. the condition of a state machine's transition next to the state it leaves. No box grows for them
       (:class:`~pyTooling.Graph.Layout.Layered.EdgeLabelPosition`).
     * ``LayeredLayout(feedbackEdges=True)`` draws the edges closing a cycle on their own side of the layout, beside all
       ranks (:attr:`~pyTooling.Graph.Layout.Layered.LayeredLayout.FeedbackEdges`).
     * The ports of a compound vertex are hierarchical ports: links connect the edges outside with the content of its
       regions (:attr:`PortPlacement.IsHierarchical <pyTooling.Graph.Layout.PortPlacement.IsHierarchical>`).
     * Links between vertices of different subgraphs are routed across the borders of the compound vertices.
     * :class:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder` draws compound vertices with their regions, e.g. composite
       states and hierarchical blocks (:ref:`STRUCT/Graph/Layout/Compound`).

   * :mod:`pyTooling.Graph.Layout.Router`

     * A connector router: :class:`~pyTooling.Graph.Layout.Router.Orthogonal.OrthogonalRouter` routes connectors around
       boxes placed anywhere, with horizontal and vertical lines, few bends and few crossings. Boxes are solid or
       containers (:class:`~pyTooling.Graph.Layout.Router.ObstacleKind`), and each end of a connector has one or more
       candidate terminals (:func:`~pyTooling.Graph.Layout.Router.candidateTerminals`). A connector without a route is
       reported as an :exc:`~pyTooling.Graph.Layout.Router.Connections.UnroutableConnectionWarning`.
     * Nets: a :class:`~pyTooling.Graph.Layout.Router.Connections.Net` joins a driver with several sinks by a tree with
       junctions (:class:`~pyTooling.Graph.Layout.Router.Connections.NetRoute`). Sinks, which can't be reached, are
       reported as an :exc:`~pyTooling.Graph.Layout.Router.Connections.UnreachedSinksWarning`.
     * Lines of different routes on top of each other are spread into parallel tracks, without new crossings (parameters
       ``nudgeSpacing`` and ``nudge``). Free terminals slide along their side
       (:attr:`Terminal.Slide <pyTooling.Graph.Layout.Router.Terminal.Slide>`).
     * Each connection is routed a second time, knowing all others, which removes crossings (parameter
       ``reroutingPasses``).
     * New documentation page :ref:`STRUCT/Graph/Router`.

   * :mod:`pyTooling.Packaging`

     * ``DescribePythonPackage(implicitClassifiers=False)`` adds no classifiers for the Python versions, the development
       status and pytest plugins, so a package can have the default classifiers or its own classifiers only.

   .. rubric:: Changes

   * :mod:`pyTooling.Graph.Layout`

     * The lines leading around a box from a side with ports of a given order or offset take the way with the fewest
       crossings, then the shortest one, instead of always the one on the side of their other ends. This also applies to
       the frames of groups laid out recursively, so these layouts change.
     * The exception raised, if a named port is placed twice at a vertex, is named
       :exc:`~pyTooling.Graph.Layout.DuplicateNamedPortError`. :mod:`pyTooling.Cartesian2D` has an exception
       ``DuplicatePortError``, too. The former name is a deprecated alias, which is removed in v11.0.0.

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Cartesian2D`

     * :attr:`~pyTooling.Cartesian2D.Element2D.DecoratedBoundingBox` includes the stroke of a drawable element.
       Renderers cut off half the width of strokes at the edge of a drawing. A drawing without a canvas size gets larger
       by the strokes at its edges.
     * Comparing an :class:`~pyTooling.Cartesian2D.Drawing.RGBAColor` with a color of another class, like
       :class:`~pyTooling.Cartesian2D.Drawing.CurrentColor`, raised :exc:`TypeError`, and so did comparing strokes and
       fills with these colors. They are different colors now.

   * :mod:`pyTooling.Cartesian2D`, :mod:`pyTooling.Cartesian3D`

     * ``origin += offset`` moved the origin. Now, an origin is immutable: ``+=``, ``-=`` and assigning a coordinate
       raise :exc:`~pyTooling.Exceptions.InvalidOperationError`. A segment or shape doesn't take an origin as one of its
       points, also not with ``copyPoints=False``.
     * A single element given instead of a list of elements, e.g. ``Group2D(children=circle)``, was ignored silently, as
       an element iterates its key-value-pairs. It raises :exc:`TypeError` now.

   * :mod:`pyTooling.Graph`

     * :meth:`Vertex.Delete() <pyTooling.Graph.Vertex.Delete>` removes the vertex from its component and its views,
       where it was still listed. A component without vertices is removed from the graph.

   * :mod:`pyTooling.Graph`, :mod:`pyTooling.Tree`

     * A single vertex or node given instead of a list, e.g. ``graph.EntryPoints = vertex`` or ``Node(children=node)``,
       raises :exc:`TypeError`, too.

   * :mod:`pyTooling.Graph.GraphML`

     * Numbers and booleans are declared as ``int``, ``long``, ``double`` or ``boolean``. All values were declared as
       ``string``, so a viewer couldn't sort or scale by them.
     * A key-value-pair named ``Value`` got lost in the attribute ``value``.

   * :mod:`pyTooling.Graph.Layout`

     * A line leading around a box from a named port ran across the arrowhead of another edge entering at the same port.
     * The edges between a group's vertex and the group's members ended inside the box, if the vertex' ports made the
       box larger than its content.

   .. rubric:: Documentation

   * The example of the doubly linked list on the start page imports from :mod:`pyTooling.LinkedList`. Wrong and missing
     links are corrected, also to matplotlib and packaging. Descriptions of properties and constants with a colon are
     displayed completely.

   * :mod:`pyTooling.Packaging`

     * The page :ref:`PACKAGING/Descriptions/Python` explains, how parameter ``classifiers`` replaces or extends the
       default classifiers.

.. topic:: :gh:`v10.9.0 - 26.12.2026 <pyTooling/pyTooling/releases/v10.9.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Graph`

     * Strongly connected components:
       :meth:`~pyTooling.Graph.BaseGraph.IterateStronglyConnectedComponents` yields the groups of vertices reaching each
       other along the edges' direction, e.g. the vertices of a cycle, each as a tuple of vertices. A component follows
       the components its edges lead to, the direction of
       :meth:`~pyTooling.Graph.BaseGraph.IterateTopologically`, so a graph with cycles is ordered too. The parameters
       ``vertexPredicate`` and ``edgePredicate`` restrict it to a part of the graph.
       :meth:`~pyTooling.Graph.BaseGraph.IsStronglyConnected` checks if all vertices are in one component.
     * The :exc:`~pyTooling.Graph.CycleError` raised by :meth:`~pyTooling.Graph.BaseGraph.IterateTopologically` names a
       cycle: in its :attr:`~pyTooling.Graph.CycleError.Path` and in a note.

   * :mod:`pyTooling.Graph.Layout`

     * Box sizes and port labels: parameter ``size`` of :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout` gives the
       minimum size of a vertex' box (a :class:`~pyTooling.Cartesian2D.Size2D`), e.g. a pseudo-state's dot or blocks of
       one size; a longer label grows the box, an empty label keeps one line's height, and a group's vertex keeps the
       group's box. A named port has a label (:attr:`Port.Label <pyTooling.Graph.Layout.Port.Label>`), like a pin's
       name: the layout writes it inside the box next to the port, the vertex' label centered between the labels of
       opposite sides (:attr:`PortPlacement.Label <pyTooling.Graph.Layout.PortPlacement.Label>`,
       :attr:`~pyTooling.Graph.Layout.PortPlacement.LabelBoundingBox`), and
       :class:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder` draws it as an
       :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` of the box (style hook ``_PortLabelFill()``). In a box with
       :class:`BoxStyle(header=True) <pyTooling.Graph.Layout.Layered.BoxStyle>` (parameters ``defaultBoxStyle`` and
       ``boxStyle``, a function returning a vertex' style), the vertex' label is in a header row above the ports of the
       west and east side instead, whose offsets count from the separator (:attr:`VertexPlacement.Header
       <pyTooling.Graph.Layout.VertexPlacement.Header>`); ``CanvasBuilder`` draws the separator (style hook
       ``_VertexSeparatorStroke()``).

   .. rubric:: Changes

   * :mod:`pyTooling.Graph`

     * :meth:`~pyTooling.Graph.Vertex.ShortestPathToByHops` is 1.5 to 20 times faster: it doesn't create a class per
       call.

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.CLIAbstraction`

     * ``program[Flag] = False`` leaves the flag out. The value was ignored, so the flag was passed to the program.

   * :mod:`pyTooling.Graph`

     * :meth:`~pyTooling.Graph.BaseGraph.IterateTopologically` yields nothing for an empty graph, instead of raising a
       :exc:`~pyTooling.Graph.CycleError`.
     * :meth:`~pyTooling.Graph.Vertex.LinkToVertex` and :meth:`~pyTooling.Graph.Vertex.LinkFromVertex` raised an
       :exc:`AttributeError` for a vertex of a subgraph and a vertex of the graph itself. Such a link is registered on
       the graph, and can be deleted in both directions.
     * A duplicate link ID between two subgraphs raises a :exc:`~pyTooling.Graph.DuplicateLinkError`. It replaced the
       first link. For a duplicate ID of a graph's links, the new exception replaces
       :exc:`~pyTooling.Graph.DuplicateEdgeError`. A link refused for its ID isn't attached to the vertices.
     * :mod:`pyTooling.Graph.GraphViz`: links between the graph and a subgraph are converted, too.
     * :meth:`~pyTooling.Graph.BaseGraph.RemoveEdges` and :meth:`~pyTooling.Graph.BaseGraph.RemoveLinks` with a filter
       function remove all selected elements. They skipped elements without ID.
     * :meth:`~pyTooling.Graph.BaseGraph.RemoveLinks` and :meth:`~pyTooling.Graph.BaseGraph.ReverseLinks` of a subgraph
       also update the subgraph and the vertices at the links' other ends.
     * An edge refused for a duplicate ID isn't attached to its vertices. In a subgraph,
       :meth:`~pyTooling.Graph.Vertex.EdgeFromVertex` replaced the first edge of that ID, and refused an ID used in the
       graph itself.
     * :meth:`~pyTooling.Graph.Vertex.EdgeToNewVertex` and :meth:`~pyTooling.Graph.Vertex.EdgeFromNewVertex` raised a
       :exc:`~pyTooling.Graph.NotInSameGraph` for a vertex in a subgraph. The new vertex is created in that subgraph.
     * :meth:`~pyTooling.Graph.Vertex.ShortestPathToByWeight` finds the shortest path. It stopped at the first path
       discovered, e.g. a direct edge of weight 10, although a detour of weight 2 exists. If the vertex itself is the
       destination, it yields a tuple of vertex and weight like for every other destination.

   * :mod:`pyTooling.MetaClasses`

     * ``method.GetAttributes()`` without an attribute class returns all attributes of a method, as documented. It
       raised a :exc:`TypeError`.

   * :mod:`pyTooling.Graph.Layout`

     * Lines leading around a box in opposite directions ran over each other, or across the arrowhead of another edge,
       if the offsets of their ports made them pass each other or another port. This also happened at the frames of
       groups laid out recursively. Now such lines have distances of their own from the box.
     * :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout` ignored the ``order`` of a
       :class:`~pyTooling.Graph.Layout.Port` between ports, whose edges lead to different sides of the box: on the west
       and east side, inputs, outputs and unconnected ports were in separate groups, on the north and south side, ports
       with a lane beside the box were outside of the others. Now the ports of a given order keep it on every side in
       every direction.
     * A :class:`~pyTooling.Graph.Layout.Port` with an ``offset`` was off its place, if the ports of the opposite side
       grew the box: the offset counted from the corner of the smaller box, unless the opposite side's ports were laid
       out first.
     * An ``offset`` of a :class:`~pyTooling.Graph.Layout.Port` beyond its side grew the box only up to the port, so it
       was on the box' corner, and its label was pushed over the label next to it. Now the box also has the port's room
       behind it: ``portSpacing``, or half the label plus the padding, whichever is larger. For an ``offset`` on its
       side, close to the last corner, the box grows only as far as the port's label needs.

   * :mod:`pyTooling.TerminalUI`

     * The exception printers, e.g. :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintException`, raised a
       :exc:`KeyError` or :exc:`ValueError`, if the exception's message or a note contained braces, so the exception
       itself wasn't printed.
     * ``TerminalBaseApplication`` has no attribute ``Foreground`` anymore: it was ``colorama``'s class, left over from
       the import in the class body. The colors are in
       :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.FOREGROUND`.

   * :mod:`pyTooling.Versioning`

     * :meth:`PythonVersionExpression.Parse() <pyTooling.Versioning.PythonVersionExpression.Parse>` accepts whitespace
       before ``!=``, e.g. ``>=1.0, !=1.2``.

.. topic:: :gh:`v10.8.1 - 26.12.2026 <pyTooling/pyTooling/releases/v10.8.1>`

   .. rubric:: CI Pipeline

   * A test job, which GitHub cancels because no runner was acquired (e.g. on macOS), no longer skips packaging,
     test and coverage reports, documentation, GitHub Pages, tagging, release page and PyPI upload. Failed tests of a
     non-blocking test job (``pyTooling/Actions@r9`` from v9.6.0: macOS) don't fail the test report.

.. topic:: :gh:`v10.8.0 - 25.12.2026 <pyTooling/pyTooling/releases/v10.8.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.StateMachine`

     * Statemachine data model: a :class:`~pyTooling.StateMachine.StateMachine` contains
       :class:`~pyTooling.StateMachine.State` objects with an ID, an optional name and an optional value, and the
       :class:`~pyTooling.StateMachine.Transition` objects between them with an optional condition, an optional value
       and an implicit flag. Values and conditions are of any type. It has an initial state (settable, or a state
       created with ``initial=True``; reading a missing one raises, ``HasInitialState`` tests it),
       :meth:`~pyTooling.StateMachine.StateMachine.Validate`, looks up states by ID and iterates states and
       transitions; every state and transition knows its statemachine (a transition the one of its source state), every
       element carries key-value-pairs, and every exception carries the data it reports. A
       :class:`~pyTooling.StateMachine.State` has an ID, and the initial state is passed by keyword ``initialState`` and
       must be one of the statemachine's states.
     * Actions and checks: a state carries Moore actions, a transition Mealy actions
       (:class:`~pyTooling.StateMachine.AssignmentAction`, :class:`~pyTooling.StateMachine.ResetAction`).
       :meth:`~pyTooling.StateMachine.StateMachine.Analyze` computes
       :attr:`~pyTooling.StateMachine.StateMachine.UnreachableStates`, the states no path from the initial state
       reaches, :attr:`~pyTooling.StateMachine.StateMachine.DeadStates`, the states without a transition to another
       state, and :attr:`~pyTooling.StateMachine.StateMachine.UnassignedOutputs`, the declared outputs no assignment
       action assigns; a change of the statemachine resets them. A statemachine declares its inputs and outputs
       (:attr:`~pyTooling.StateMachine.StateMachine.Inputs`, :attr:`~pyTooling.StateMachine.StateMachine.Outputs`).
     * Composite states and entry/exit actions, as in UML: a state can contain a nested statemachine
       (:attr:`~pyTooling.StateMachine.State.NestedStateMachine`), whose parent is the state and whose
       :attr:`~pyTooling.StateMachine.StateMachine.Root` is the topmost statemachine; nested statemachines are validated
       and analyzed too. Only the root statemachine declares inputs and outputs, its
       :attr:`~pyTooling.StateMachine.StateMachine.UnassignedOutputs` cover the actions of all nested statemachines. A
       state carries entry and exit actions (:attr:`~pyTooling.StateMachine.EntryExitActionsMixin.OnEntryActions`,
       :attr:`~pyTooling.StateMachine.EntryExitActionsMixin.OnExitActions`) beside its Moore actions. The documentation
       compares the model with UML state machines.
     * Conversion into a graph: :meth:`~pyTooling.StateMachine.StateMachine.ToGraph` returns a
       :class:`~pyTooling.Graph.Graph` with a vertex per state (ID: the path of state IDs) and an edge per transition;
       the initial states are its entry points, the states of a nested statemachine form a group for
       :mod:`pyTooling.Graph.Layout`. The documentation draws each example statemachine beside its code.

   * :mod:`pyTooling.Cartesian2D`

     * Corner forms: an :class:`~pyTooling.Cartesian2D.ArcCorner` (exact arc), a
       :class:`~pyTooling.Cartesian2D.BezierCorner` (cubic Bezier curve, smooth through the edges' midpoints by default)
       or a :class:`~pyTooling.Cartesian2D.ChamferCorner` (straight cut) per corner, limited to half the shorter edge.
       :meth:`Polyline.CutCorners <pyTooling.Cartesian2D.Shapes.Polyline.CutCorners>` and
       :meth:`Polygon.CutCorners <pyTooling.Cartesian2D.Shapes.Polygon.CutCorners>` return a path with cut corners; a
       :class:`~pyTooling.Cartesian2D.Shapes.CorneredPolygon` keeps a form per corner, with area, perimeter, bounding
       box and outline following them, drawn by all renderers by its outline.
       :class:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder` cuts the routes' bends (``edgeCorner``) and the boxes'
       corners (``vertexCorner``, per vertex by overriding ``_VertexCorner``).

   * :mod:`pyTooling.Graph.Layout`

     * Group vertices: parameter ``groupVertex`` of :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout` marks the
       vertex of a group, which is drawn as the group's frame, like a UML composite state around its region
       (:attr:`GroupPlacement.Vertex <pyTooling.Graph.Layout.GroupPlacement.Vertex>`): edges from outside end at the
       frame's outside, edges to the group's members start at its inside, on the top side at the separator below the
       header with the vertex' label (:attr:`GroupPlacement.Header <pyTooling.Graph.Layout.GroupPlacement.Header>`, a
       UML name compartment); :class:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder` draws the frame styled like a box,
       with the vertex' label, its ports and the separator. Ports chosen by the layout are spread between the ports with
       an offset on their side.

.. topic:: :gh:`v10.7.0 - 17.12.2026 <pyTooling/pyTooling/releases/v10.7.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Graph.Layout`

     * Groups laid out integrated: parameter ``groupLayout`` of :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout`
       chooses :attr:`GroupLayout.Integrated <pyTooling.Graph.Layout.Layered.GroupLayout.Integrated>` instead of the
       recursive layout (default). All vertices are ranked, ordered and placed at once, each group's members together in
       every rank and its frame kept free of other vertices, and each edge is routed once (Sander, 1996).
     * Border ports: with parameter ``borderPorts`` of :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout`, a layout
       of a part of a graph has a frame (:attr:`GraphLayout.Frame <pyTooling.Graph.Layout.GraphLayout.Frame>`), and an
       edge to a vertex left out is routed to a port on it, labelled like that vertex
       (:class:`~pyTooling.Graph.Layout.BorderPortPlacement`): inbound edges on the first rank's side, outbound edges on
       the last rank's side, like off-page connectors or a top-level design's inputs and outputs;
       :class:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder` draws the frame with a port and a label per border port.

   * :mod:`pyTooling.Versioning`

     * Letter form of a year-release version: with ``letter``, :class:`~pyTooling.Versioning.YearReleaseVersion` writes
       the release as a letter, its ordinal in the alphabet, like the IANA time zone database's and pytz' ``2004b`` and
       ``2004b.2`` (build 2): ``YearReleaseVersion(2004, 2, letter=True)``, read by
       :pycode:`YearReleaseVersion.Parse("2004b", letter=True)`. The form is recorded as the new
       :attr:`Parts.Letter <pyTooling.Versioning.Parts.Letter>`. It's a spelling: ``2004b`` equals ``2004.2``, versions
       sort ``2004a < 2004b < 2004b.2 < 2004d``, and :attr:`~pyTooling.Versioning.YearReleaseVersion.Letter` returns the
       letter. Without ``letter``, :meth:`~pyTooling.Versioning.YearReleaseVersion.Parse` reads ``2004b`` as before.
     * A year-release version compares with a :class:`~pyTooling.Versioning.PythonVersion` by year, release and build
       number: ``2013d < 2013.6``. The two are never equal; on equal numbers, the year-release version is the older
       one. Other calendar versions stay unrelated to a :class:`~pyTooling.Versioning.PythonVersion`.

   .. rubric:: Changes

   * :mod:`pyTooling.Dependency`

     * :class:`~pyTooling.Dependency.PackageVersion` takes any :class:`~pyTooling.Versioning.Version`, e.g. a
       :class:`~pyTooling.Versioning.YearReleaseVersion`; it required a :class:`~pyTooling.Versioning.SemanticVersion`.

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Dependency`

     * :meth:`Project.UpdateDetailsFromPyPIJSON <pyTooling.Dependency.Python.Project.UpdateDetailsFromPyPIJSON>` read a
       release named by a year and a letter as a :pep:`440` version: pytz' ``2004a`` was an alpha release, ``2004b.2``
       beta 2, ``2005r`` a post-release, and ``2013d`` was skipped with a critical
       :exc:`~pyTooling.Dependency.UnsupportedVersionWarning` - for pytz, 17 releases misread and 45 warnings. Such a
       release is a :class:`~pyTooling.Versioning.YearReleaseVersion` in letter form now, so all 126 releases of pytz
       are read.

.. topic:: :gh:`v10.6.0 - 16.12.2026 <pyTooling/pyTooling/releases/v10.6.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Graph.Layout`

     * Edge labels: parameter ``edgeLabel`` of :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout` gives an edge's
       label, e.g. a transition's event. The layout reserves the label's room beside the edge's route in the middle rank
       between its ends - an edge with a label spans at least two ranks - on the side away from the labelled lines next
       to it, or beside a self-loop, ``edgeLabelSpacing`` away from the line, and returns it as an
       :class:`~pyTooling.Graph.Layout.EdgeLabelPlacement` in
       :attr:`EdgeRoute.Labels <pyTooling.Graph.Layout.EdgeRoute.Labels>`;
       :class:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder` draws it as an
       :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` of the edge's line.
     * Groups: parameter ``group`` of :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout` gives a vertex' group
       path, e.g. its library. Groups are laid out recursively and drawn as nested frames
       (:class:`~pyTooling.Graph.Layout.GroupPlacement`, with a
       :attr:`~pyTooling.Graph.Layout.BaseWithBoundingBox.Center` like a vertex' placement); edges cross a group's
       border straight.
     * Orthogonal routes of the layered layout don't overlap, where the ends of two edges or buses mirror each other in
       a channel: one of them changes its track on a dogleg. A bus keeps its part from the shared port on one track and
       its branches on the other; its junctions move to the dogleg.

   * :mod:`pyTooling.Licensing`

     * Six more SPDX licenses: :data:`~pyTooling.Licensing.BSD_3_Clause_Clear`,
       :data:`~pyTooling.Licensing.BSD_3_Clause_Open_MPI`, :data:`~pyTooling.Licensing.BSD_4_Clause_UC`,
       :data:`~pyTooling.Licensing.CECILL_B_License`, :data:`~pyTooling.Licensing.NCSA_License` and
       :data:`~pyTooling.Licensing.SMLNJ_License`, which networkx and igraph name; ``CECILL-B`` and ``NCSA`` resolve
       from their Python classifiers.

   * :mod:`pyTooling.Table`

     * A table is read from and written as a CSV file: :meth:`Table.FromCSV() <pyTooling.Table.Table.FromCSV>` and
       :meth:`~pyTooling.Table.Table.ToCSV`, shortcuts for a :class:`~pyTooling.Table.CSV.CSVReader` and a
       :class:`~pyTooling.Table.CSV.CSVWriter`, which also read and write CSV texts. The first line becomes the header
       row, its texts the column IDs; a converter per column converts its texts. A
       :class:`~pyTooling.Table.CSV.Dialect` states delimiter, quoting and line terminator; Excel's, Excel's
       tab-separated and Unix's dialects are classmethods, :meth:`~pyTooling.Table.CSV.Dialect.With` derives others.
     * A table is written as and read from a JSON file: :meth:`~pyTooling.Table.Table.ToJSON` and
       :meth:`Table.FromJSON() <pyTooling.Table.Table.FromJSON>`, shortcuts for a
       :class:`~pyTooling.Table.JSON.JSONWriter` and a :class:`~pyTooling.Table.JSON.JSONReader`, which also write and
       read JSON texts. A document holds the whole table - title, IDs, groups, spans, alignment, values and
       key-value-pairs - and states its format version; the reader validates it against the JSON Schema :ref:`Table v1.0
       <SCHEMAS/Table-v1.0>`, which needs the new extra ``pyTooling[table]``. As other dialects
       (:class:`~pyTooling.Table.JSON.JSONDialect`), both write and read records - an object per body row, keyed by
       column ID - and grouped records - the column IDs and the records of the header, body and footer rows. A value
       JSON can't encode raises a :exc:`~pyTooling.Table.JSON.JSONTableError` naming its cell.

   .. rubric:: Changes

   * :mod:`pyTooling.Graph.Layout`

     * The placements derive from the base-classes :class:`~pyTooling.Graph.Layout.Base` (the parent relation, generic
       in the parent's type) and :class:`~pyTooling.Graph.Layout.BaseWithBoundingBox` (the box).

   .. rubric:: Documentation

   * The references of :ref:`STRUCT/Graph/Layout/Pipeline` and of the :mod:`pyTooling.Graph.Layout` modules link their
     Digital Object Identifiers with pyTooling.Sphinx' role ``:doi:`` instead of a hand-written ``https://doi.org/``
     link.
   * :ref:`STRUCT/Cartesian2D`, :ref:`STRUCT/Cartesian2D/Drawing` and :ref:`RENDER/Cartesian2D` show 28 drawings of the
     explained shapes, derived elements, ports, labels and groups, drawn by pyTooling.Sphinx' directive
     ``pytooling:canvas`` from :mod:`pyTooling.Cartesian2D` code. A drawing replaces the text sketch of an arc's height.
   * The class hierarchies of :ref:`STRUCT/Cartesian2D`, :ref:`STRUCT/Cartesian3D` and :ref:`TRACING/Model` are read
     from the classes by pyTooling.Sphinx' directive ``class-tree``. The hand-written trees missed
     :class:`~pyTooling.Cartesian2D.DerivedPoint2D`, the axis-parallel lines and planes, the cuboid and cube, and
     :class:`~pyTooling.Tracing.Fragment`.
   * The :ref:`GLOSSARY` explains the graph tools the pages compare with or write for: :term:`ELK`, :term:`Gephi`,
     :term:`Graphviz`, :term:`OGDF` and :term:`yEd`; the pages link their first mention, and ELK and OGDF are spelled
     out.
   * :file:`doc/Dependency.PackageOverrides.yaml` keeps only what the license overrides shared by every repository
     (:gh:`pyTooling/PackageOverrides <pyTooling/PackageOverrides>`) don't state (57 |rarr| 3 entries).

   .. rubric:: Unit Tests

   * :mod:`pyTooling.Graph.Layout`

     * An example graph corpus for the layered layout: corner cases, a block diagram with named ports, a state machine,
       a control flow graph, the StopWatch design's graphs as JSON files, and random graphs of 5 to 3000 vertices. Each
       graph is laid out with every node placement and edge routing, checking that no boxes overlap, no route passes
       through a box or ends off its box, and that a layout is deterministic. The metrics (crossings, bends, edge
       lengths, tracks, overlaps) have one definition each; ``tools/LayoutMetrics.py`` prints them for the corpus as a
       Markdown table.

.. topic:: :gh:`v10.5.0 - 14.12.2026 <pyTooling/pyTooling/releases/v10.5.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Dependency`

     * A release whose license or source repository is stated by a license override keeps the override's
       justification: :attr:`~pyTooling.Dependency.PackageVersion.LicenseJustification` and
       :attr:`~pyTooling.Dependency.PackageVersion.RepositoryJustification`, mirrored for the latest version by
       :attr:`Package.RepositoryJustification <pyTooling.Dependency.Package.RepositoryJustification>`.
       :meth:`~pyTooling.Dependency.PackageDependencyGraph.ToGraph` exports them as key-value pairs
       ``licenseJustification`` and ``repositoryJustification``.

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Dependency`

     * A license override's ``licenseURL`` and ``repository`` stated for a range of versions didn't reach a release: a
       release looked them up without its version, so only a key naming no version applied.

.. topic:: :gh:`v10.4.0 - 14.12.2026 <pyTooling/pyTooling/releases/v10.4.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Attributes.ArgParse`

     * :meth:`~pyTooling.Attributes.ArgParse.ArgParseHelperMixin.Run` parses a given argument list (new first parameter
       ``argv``) or :data:`sys.argv`; ``enableAutoComplete`` is passed by name, a positional :class:`bool` is still
       accepted. ``allowUnknownArguments=False`` makes arguments no parser knows an error
       (:exc:`~argparse.ArgumentError`); by default they are passed to the handler method as ``args.unknown``.
     * :class:`~pyTooling.Attributes.ArgParse.ComposeArguments` declares a set of command line arguments once, to
       decorate several handler methods with it. It takes factories creating the argument attributes, so each method
       gets its own instances, and it may contain other compositions.

   * :mod:`pyTooling.Attributes.ArgParse.ValuedFlagList`

     * A valued option, which may be given several times, like ``--label=bug --label=uart``.
       :class:`~pyTooling.Attributes.ArgParse.ValuedFlagList.ValuedFlagList`,
       :class:`~pyTooling.Attributes.ArgParse.ValuedFlagList.ShortValuedFlagList` and
       :class:`~pyTooling.Attributes.ArgParse.ValuedFlagList.LongValuedFlagList` pass the values as a list in command
       line order to the handler method, an empty list if the option isn't given.

   * :mod:`pyTooling.Cartesian2D`

     * :meth:`Element2D.Rotate(angle, center) <pyTooling.Cartesian2D.Element2D.Rotate>` turns an element in place about
       a point - by default the center of its bounding box - and returns it; a group turns its offset and its rotation.
       Multiples of 90 degrees are exact, also when ``MoveTo()`` converts between rotated frames.
     * Derived elements - a triangle's altitudes, incircle and circumcircle are created on the first access and kept
       (:class:`~pyTooling.Cartesian2D.Shapes.DerivedElementsMixin`); they move and mirror with the triangle, reference
       it as :attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`, and disconnect, when moved or mirrored on their own
       or added to a group.
     * :attr:`~pyTooling.Cartesian2D.Element2D.DecoratedBoundingBox` encloses an element and its decorations, like port
       markers (SVG 2's decorated bounding box); the renderers draw its area.
     * An :class:`~pyTooling.Cartesian2D.Angle` is an immutable angle, created by :pycode:`Angle(degrees=90)`,
       :pycode:`Angle(radians=pi / 2)`, :meth:`~pyTooling.Cartesian2D.Angle.FromDegrees` or
       :meth:`~pyTooling.Cartesian2D.Angle.FromRadians` and read as :attr:`~pyTooling.Cartesian2D.Angle.Degrees` or
       :attr:`~pyTooling.Cartesian2D.Angle.Radians`. Stored in degrees, multiples of 90 degrees stay exact, also their
       :attr:`~pyTooling.Cartesian2D.Angle.Sine` and :attr:`~pyTooling.Cartesian2D.Angle.Cosine`. Angles add, subtract,
       scale, divide and compare with angles only - ``==`` exactly, :meth:`~pyTooling.Cartesian2D.Angle.IsClose` with a
       tolerance, which :pycode:`bool(angle)` uses too; an angle isn't a number, so :func:`math.sin` raises
       :exc:`TypeError`. :pycode:`str(angle)` writes the degree sign.
     * An :class:`~pyTooling.Cartesian2D.EllipticalArcSegment2D` from a start to an end point on an ellipse of a center,
       radii and the direction of its first axis (``axisDirection``), counterclockwise or clockwise (``direction``, a
       :class:`~pyTooling.Cartesian2D.SweepDirection`), or created by
       :meth:`~pyTooling.Cartesian2D.EllipticalArcSegment2D.FromAngles` from parametric angles; with its parametric
       angles, numerical length and exact bounding box, as an edge of a :class:`~pyTooling.Cartesian2D.Shapes.Path`.
       Drawable in :mod:`pyTooling.Cartesian2D.Drawing`; rendered as an SVG elliptical ``A``, a TikZ elliptical ``arc``
       and a matplotlib path patch.

   * :mod:`pyTooling.Cartesian2D`, :mod:`pyTooling.Cartesian3D`

     * :meth:`BoundingBox2D.FromBoxes() <pyTooling.Cartesian2D.BoundingBox2D.FromBoxes>` encloses any number of bounding
       boxes with one new box; ``|`` unites two bounding boxes like ``Union()``, ``|=`` in place. The bounding box of a
       group, canvas or path unites its parts in place: 32 children 38 -> 22 us (Python 3.15), one child as before.

   * :mod:`pyTooling.Cartesian2D.Drawing`

     * :attr:`Text.Rotation <pyTooling.Cartesian2D.Drawing.Text.Rotation>` turns the glyphs about the position
       (parameter ``rotation``); ``Rotate()`` adds to it, ``MoveTo()`` keeps the glyphs' absolute direction. A text, or
       a group holding one, can't be mirrored any more (``InvalidOperationError``): ``FlipX()`` and ``FlipY()`` mirror a
       text's position, negate the rotation and keep the glyphs readable. The bounding box encloses the turned estimate,
       and the SVG, TikZ and matplotlib renderers draw the turned text.
     * :class:`~pyTooling.Cartesian2D.Drawing.CurrentColor` is the foreground color of the medium a drawing is rendered
       to, like ``currentColor`` in CSS and SVG.
     * The classmethods of the drawable shapes
       :meth:`Circle.FromPoints() <pyTooling.Cartesian2D.Drawing.Circle.FromPoints>`,
       :meth:`Circle.FromChord() <pyTooling.Cartesian2D.Drawing.Circle.FromChord>`,
       :meth:`CircularSector.FromPoints() <pyTooling.Cartesian2D.Drawing.CircularSector.FromPoints>`,
       :meth:`CircularSegment.FromCircle() <pyTooling.Cartesian2D.Drawing.CircularSegment.FromCircle>` and
       :meth:`CircularSegment.FromChord() <pyTooling.Cartesian2D.Drawing.CircularSegment.FromChord>` take the stroke and
       the fill, like :meth:`~pyTooling.Cartesian2D.Drawing.RegularPolygon.FromCenter`.

   * :mod:`pyTooling.Cartesian2D.Groups`

     * A :class:`~pyTooling.Cartesian2D.Groups.Group2D` rotates its children by
       :attr:`~pyTooling.Cartesian2D.Groups.Group2D.Rotation` about its origin (``rotation`` in degrees,
       counterclockwise with the y-axis up, stored from 0 to less than 360; multiples of 90 are exact). Absolute
       positions, bounding boxes (the exact box of the rotated geometry), mirroring (negates the rotation),
       :meth:`~pyTooling.Cartesian2D.Element2D.MoveTo`, copies and the SVG, TikZ and matplotlib renderers follow it;
       :attr:`~pyTooling.Cartesian2D.Shapes.Port.AbsoluteDirection` rotates a port's direction. A
       :class:`~pyTooling.Cartesian2D.Groups.Canvas2D` rotates the whole drawing by its
       :attr:`~pyTooling.Cartesian2D.Groups.Canvas2D.Rotation`. :func:`~pyTooling.Cartesian2D.toSineAndCosine` returns
       sine and cosine of an angle in degrees, exact for multiples of 90.

   * :mod:`pyTooling.Cartesian2D.Render`

     * Renderers draw a canvas, a group or a single drawable element, with the canvas' top on top, at one point per
       unit, in the area of the canvas' size or the drawing's bounding box plus a margin.
       :class:`~pyTooling.Cartesian2D.Render.SVG.SVGRenderer` writes an SVG 1.1 image without a third-party package, a
       group as ``<g>`` and texts as text.
     * :class:`~pyTooling.Cartesian2D.Render.TikZ.TikZRenderer` writes a TikZ picture for LaTeX without a third-party
       package, a group as ``scope``, with the font families mapped to LaTeX font commands.
     * :class:`~pyTooling.Cartesian2D.Render.Matplotlib.MatplotlibRenderer` writes a PNG, PDF or SVG image
       (:class:`~pyTooling.Cartesian2D.Render.Matplotlib.MatplotlibFormat`) with matplotlib (extra
       ``pyTooling[diagram]``, imported when a drawing is rendered), with a resolution and a background color or a
       transparent background. The file formats of every renderer are a :class:`~pyTooling.Common.StringEnum`.

   * :mod:`pyTooling.Cartesian2D.Shapes`

     * :class:`~pyTooling.Cartesian2D.Shapes.Triangle` with its inner angles, its classification (``IsRightTriangle``,
       ``IsIsoscelesTriangle``, ``IsEquilateralTriangle``), altitudes (also as vector and offset) and their feet,
       incircle and circumcircle, and the checked :class:`~pyTooling.Cartesian2D.Shapes.RightTriangle` (right angle
       corner, hypotenuse, adjacent and opposite leg), :class:`~pyTooling.Cartesian2D.Shapes.IsoscelesTriangle` and
       :class:`~pyTooling.Cartesian2D.Shapes.EquilateralTriangle`; drawable in :mod:`pyTooling.Cartesian2D.Drawing`.
     * More derived elements - a polygon's centroid and edge midpoints, a trapezium's diagonals (also per corner) and
       their intersection, a rectangle's center and circumcircle, a square's incircle and an ellipse's foci (also per
       index); they move, mirror and rotate with their shape. Points that coincide in a specialized shape are one
       object: a rectangle's centroid, diagonal intersection and center. A derived point is a
       :class:`~pyTooling.Cartesian2D.DerivedPoint2D`, which disconnects, when a coordinate is assigned, by ``+=`` and
       ``-=``, or when it becomes owned by another element.
     * A :class:`~pyTooling.Cartesian2D.Shapes.Port` is a named point of a shape or group, where a line starts or ends,
       at an offset from the :attr:`~pyTooling.Cartesian2D.Shapes.PortsMixin.ReferencePoint`, with an optional direction
       and a marker - a shape or a group of shapes - the renderers draw.
       :attr:`~pyTooling.Cartesian2D.Shapes.PortsMixin.Ports` is a dictionary by ID, filled by a port's ``parent`` or
       the ``ports`` parameter of every shape and group; ports move, mirror and copy with their shape or group.
     * :class:`~pyTooling.Cartesian2D.Shapes.Decoration` is the abstract base-class of an item attached to a shape or
       group, like a port or a label: its ID (checked, unique among its kind), its read-only parent, its computed
       position, the frame of what it draws (:attr:`~pyTooling.Cartesian2D.Shapes.Decoration.AbsoluteOffset`,
       :attr:`~pyTooling.Cartesian2D.Shapes.Decoration.AbsoluteRotation`) and the copy protocol.
     * Labels attach a :class:`~pyTooling.Cartesian2D.Drawing.Text` to a shape or group: an
       :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` is placed by an
       :class:`~pyTooling.Cartesian2D.Shapes.AreaLabelPlacement` inside or outside the bounding box (corners, sides,
       center), or free at the reference point; a :class:`~pyTooling.Cartesian2D.Shapes.PathLabel` on or left / right of
       a shape's outline at a :class:`~pyTooling.Cartesian2D.Shapes.PathPosition` - a fraction of the whole outline
       (:class:`~pyTooling.Cartesian2D.Shapes.PathPositionOfPath`), of one segment
       (:class:`~pyTooling.Cartesian2D.Shapes.PathPositionOfSegment`), or a bend
       (:class:`~pyTooling.Cartesian2D.Shapes.PathPositionAtBend`). The text's position is a label's offset. Labels have
       an ID: :attr:`~pyTooling.Cartesian2D.Shapes.LabelsMixin.Labels` is a dictionary by ID, filled by a label's
       ``parent`` or the ``labels`` parameter of every shape and group
       (:exc:`~pyTooling.Cartesian2D.DuplicateLabelError`). Labels move, mirror, turn and copy with their element,
       keeping their glyphs readable; a group's are in its children's coordinates. They count for the decorated bounding
       box and are drawn by every renderer after their shape, or inside their group.
     * :attr:`~pyTooling.Cartesian2D.Shapes.Shape.Outline` traces a shape's outline as a new path: a closed polyline
       through a polygon's corners, two arcs for a circle, four cubic Bezier curves approximating an ellipse, a copy of
       a path. :meth:`~pyTooling.Cartesian2D.Shapes.Path.PointAtFraction`,
       :meth:`~pyTooling.Cartesian2D.Shapes.Path.DirectionAtFraction` and
       :meth:`~pyTooling.Cartesian2D.Shapes.Path.NormalAtFraction` return the point, the unit tangent and the unit
       normal (outwards on a closed path) at a fraction of a path's length, numerically along Bezier curves.
       :attr:`BezierSegment2D.Length <pyTooling.Cartesian2D.BezierSegment2D.Length>` is computed numerically, so
       :attr:`Path.Length <pyTooling.Cartesian2D.Shapes.Path.Length>` works for Bezier curves too;
       :attr:`Path.SignedArea <pyTooling.Cartesian2D.Shapes.Path.SignedArea>` returns a closed path's oriented area.
       :meth:`Port.FromOutline() <pyTooling.Cartesian2D.Shapes.Port.FromOutline>` places a port at a fraction of a
       shape's outline, directed along the outward normal, like six ports evenly on a circle.
     * A :class:`~pyTooling.Cartesian2D.Shapes.Parallelogram` (center, centroid and diagonal intersection as one derived
       point), a :class:`~pyTooling.Cartesian2D.Shapes.Rhombus` (incircle) and a
       :class:`~pyTooling.Cartesian2D.Shapes.Kite` (diagonals, axis of symmetry, diagonal intersection, incircle), also
       concave; :class:`~pyTooling.Cartesian2D.Shapes.EquilateralMixin` checks equally long edges (``SideLength``),
       :class:`~pyTooling.Cartesian2D.Shapes.RegularPolygonMixin` adds center, apothem, circumradius, inner angle (an
       :class:`~pyTooling.Cartesian2D.Angle`), incircle and circumcircle of a regular polygon; drawable in
       :mod:`pyTooling.Cartesian2D.Drawing`.
     * A :class:`~pyTooling.Cartesian2D.Shapes.RegularPolygon` with any number of corners, checked for equally long
       edges and equal inner angles, or computed by :meth:`~pyTooling.Cartesian2D.Shapes.RegularPolygon.FromCenter` from
       center, number of corners, circumradius and rotation (an :class:`~pyTooling.Cartesian2D.Angle`); drawable in
       :mod:`pyTooling.Cartesian2D.Drawing`, there :meth:`~pyTooling.Cartesian2D.Drawing.RegularPolygon.FromCenter`
       takes the stroke and the fill too.
     * A :class:`~pyTooling.Cartesian2D.Shapes.CircularSector` (pie slice) of a center, a radius, a start angle and a
       sweep angle (:class:`~pyTooling.Cartesian2D.Angle`), also from its center and the end points of its radii
       (:meth:`~pyTooling.Cartesian2D.Shapes.CircularSector.FromPoints`), with its area, perimeter, arc length, exact
       bounding box and outline, and its arc, chord and centroid as derived elements. The angles and the arc are shared
       by the abstract :class:`~pyTooling.Cartesian2D.Shapes.CircularArcGeometry2D` and the
       :class:`~pyTooling.Cartesian2D.Shapes.ArcAnglesMixin`. Drawable in :mod:`pyTooling.Cartesian2D.Drawing`; rendered
       as an SVG path, a TikZ ``arc`` and a matplotlib wedge.
     * A :class:`~pyTooling.Cartesian2D.Shapes.CircularSegment`, the part of a circle between a chord and its arc, of
       the circle's center and radius, a start angle and a sweep angle (:class:`~pyTooling.Cartesian2D.Angle`), also cut
       off a circle by a chord (:meth:`~pyTooling.Cartesian2D.Shapes.CircularSegment.FromCircle`) or of a chord and its
       height (:meth:`~pyTooling.Cartesian2D.Shapes.CircularSegment.FromChord`), with its area, perimeter, exact
       bounding box, outline, arc, chord and centroid. Drawable in :mod:`pyTooling.Cartesian2D.Drawing`; rendered as an
       SVG path, a TikZ ``arc`` and a matplotlib path patch.
     * An :class:`~pyTooling.Cartesian2D.Shapes.Annulus` (ring) of a center, an inner and an outer radius: its area and
       perimeter count the hole, its outline is the outer circle; both circles are derived elements. Drawable in
       :mod:`pyTooling.Cartesian2D.Drawing`; rendered with the even-odd rule in SVG and TikZ, and as a matplotlib
       annulus.
     * An :class:`~pyTooling.Cartesian2D.Shapes.AnnularSector`, a ring with an opening, of a center, an inner and an
       outer radius, a start angle and a sweep angle (:class:`~pyTooling.Cartesian2D.Angle`), with its area, perimeter,
       exact bounding box and outline (outer arc, radial line, inner arc, radial line), and its arcs and centroid as
       derived elements. Drawable in :mod:`pyTooling.Cartesian2D.Drawing`; rendered as an SVG path, a TikZ path of two
       arcs and a matplotlib wedge with a width.
     * An :class:`~pyTooling.Cartesian2D.Shapes.EllipticalSector` of an ellipse's center, radii and axis direction and
       parametric start and sweep angles (:class:`~pyTooling.Cartesian2D.Angle`), with its exact area, numerical arc
       length and perimeter, exact bounding box, and its arc, chord and centroid as derived elements; its outline is a
       line, the :class:`~pyTooling.Cartesian2D.EllipticalArcSegment2D` and a line. The abstract
       :class:`~pyTooling.Cartesian2D.Shapes.EllipticalArcGeometry2D` holds the ellipse and the angles. Drawable in
       :mod:`pyTooling.Cartesian2D.Drawing`; rendered as an SVG path with an elliptical arc, a TikZ elliptical ``arc``
       and a matplotlib path patch.
     * An :class:`~pyTooling.Cartesian2D.Shapes.EllipticalSegment`, the part of an ellipse between a chord and its arc,
       given like an elliptical sector (angles as :class:`~pyTooling.Cartesian2D.Angle`), with its exact area, numerical
       perimeter, exact bounding box, and its arc, chord and centroid as derived elements; its outline is the
       :class:`~pyTooling.Cartesian2D.EllipticalArcSegment2D` and the chord.
       :meth:`~pyTooling.Cartesian2D.Shapes.EllipticalSegment.FromEllipse` creates it from an ellipse and two angles.
       Drawable in :mod:`pyTooling.Cartesian2D.Drawing`; rendered as an SVG path with an elliptical arc, a TikZ
       elliptical ``arc`` and a matplotlib path patch.

   * :mod:`pyTooling.ControlFlow`

     * :meth:`~pyTooling.ControlFlow.ControlFlowGraph.ToGraph` sets the graph's entry and exit points: the entry block's
       vertex is its entry point, the exit block's and, if there is one, the unwind block's vertex are its exit points.
       :attr:`ExitPointRanking.Last <pyTooling.Graph.Layout.Layered.ExitPointRanking.Last>` puts the exit points of a
       converted graph on the last rank, without assigning them.

   * :mod:`pyTooling.Decorators`

     * :deco:`~pyTooling.Decorators.deprecated` marks a class, function, method or property as deprecated: using it
       emits a :exc:`DeprecationWarning` attributed to the caller, and type checkers report it, as :pep:`702` specifies.
       It behaves like :deco:`warnings.deprecated` of Python 3.13 on every supported Python version.

   * :mod:`pyTooling.Dependency.Python`

     * Shared license overrides for the packages nearly every documentation build pulls in, maintained in
       :gh:`pyTooling/PackageOverrides <pyTooling/PackageOverrides>`.
       :meth:`LicenseOverrides.FromSharedFile() <pyTooling.Dependency.Python.LicenseOverrides.FromSharedFile>` fetches
       the file of its latest release (:data:`~pyTooling.Dependency.Python.SHARED_PACKAGE_OVERRIDES_URL`), or reads the
       copy shipped as :file:`PackageOverrides.yaml` in :mod:`pyTooling.Resources` and reports a
       :class:`~pyTooling.Dependency.PackageOverridesFetchWarning`, if the fetch fails.
       :meth:`LicenseOverrides.Combine() <pyTooling.Dependency.Python.LicenseOverrides.Combine>` combines overrides in
       order, a later source winning per package key; each statement keeps its source
       (:meth:`~pyTooling.Dependency.Python.LicenseOverrides.LicenseSourceOf`), so an unknown-license warning names the
       file the statement was read from. A ``justification`` says why its entry is stated by hand
       (:meth:`~pyTooling.Dependency.Python.LicenseOverrides.JustificationOf`,
       :meth:`~pyTooling.Dependency.Python.LicenseOverrides.RepositoryJustificationOf`); a ``finding`` is a caveat on a
       statement (:meth:`~pyTooling.Dependency.Python.LicenseOverrides.FindingOf`), kept by the release whose license
       the statement resolves (:attr:`~pyTooling.Dependency.PackageVersion.Finding`). Structure 0.2 of the override file
       (:ref:`schema <SCHEMAS/PackageOverrides-v0.2>`) renames ``version`` to ``format`` and adds ``release``, the
       release date of the statements as calendar version ``YYYY.MM.DD``
       (:attr:`~pyTooling.Dependency.Python.LicenseOverrides.Release`); structure 0.1 is still read.
     * PyPI's ``License :: Public Domain`` classifier resolves to a :class:`~pyTooling.Licensing.PublicDomain`, as
       ``License :: Other/Proprietary License`` does to a :class:`~pyTooling.Licensing.ProprietaryLicense`.

   * :mod:`pyTooling.Exceptions`

     * :exc:`~pyTooling.Exceptions.InternalError` for a state a program's design rules out, instead of an ``assert``
       statement, and :exc:`~pyTooling.Exceptions.DataInconsistencyError` for data violating an invariant the program
       maintains. The internal errors of :mod:`pyTooling.Tree`, :mod:`pyTooling.Graph` and :mod:`pyTooling.LinkedList`
       derive from it.

   * :mod:`pyTooling.Graph`

     * A graph or subgraph names the vertices, where it starts and ends: :attr:`~pyTooling.Graph.BaseGraph.EntryPoints`
       and :attr:`~pyTooling.Graph.BaseGraph.ExitPoints` (read-only views of its vertices in the assigned order,
       ``None`` if not known); :attr:`~pyTooling.Graph.Vertex.IsEntryPoint` and
       :attr:`~pyTooling.Graph.Vertex.IsExitPoint` look a vertex up. Unlike a root or a leaf, an entry or exit point may
       have inbound or outbound edges. :mod:`pyTooling.Graph.GraphML` writes them as boolean data items.

   * :mod:`pyTooling.Graph.Layout`

     * A layered layout of a directed graph, or of a part of it, without an external tool:
       :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout` breaks cycles and assigns ranks (network simplex or
       longest path), in four directions, and returns a :class:`~pyTooling.Graph.Layout.GraphLayout` of vertex
       placements, sized for their labels. :class:`~pyTooling.Graph.Layout.Port` requests a connection point on a side
       of a vertex' box.
     * The layered layout routes the edges (:class:`~pyTooling.Graph.Layout.EdgeRoute`) orthogonally on tracks between
       the ranks, or as polylines, reversed edges, self-loops and parallel edges included, reduces their crossings, and
       connects them to ports on the boxes' sides, which a caller may fix or name per vertex
       (:class:`~pyTooling.Graph.Layout.PortPlacement`); edges sharing a port can be merged into a bus.
       :func:`~pyTooling.Graph.Layout.collectNeighbourhood` selects the vertices up to a number of edges around a
       vertex.
     * The layered layout assigns the coordinates (network simplex or Brandes-Koepf), so long edges and edges between
       aligned ports run straight; :class:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder` draws a layout on a
       :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`, junctions of buses as dots.
     * :attr:`NodePlacement.BrandesKoepfCompacted <pyTooling.Graph.Layout.Layered.NodePlacement.BrandesKoepfCompacted>`
       narrows the Brandes-Koepf coordinates to at most 1.5 times the widest rank: blocks of straight edges move as a
       whole, blocks on the widest paths are cut.
     * The layered layout breaks the cycles of a component with an entry point by a depth-first search from the graph's
       entry points, so a state machine is drawn from its start state and a loop of a control flow graph from its head;
       any other component by the greedy heuristic of Eades, Lin and Smyth, which reverses fewer edges
       (:attr:`CycleBreaking.Automatic <pyTooling.Graph.Layout.Layered.CycleBreaking.Automatic>`).
       :attr:`CycleBreaking.DepthFirst <pyTooling.Graph.Layout.Layered.CycleBreaking.DepthFirst>` and
       :attr:`CycleBreaking.Greedy <pyTooling.Graph.Layout.Layered.CycleBreaking.Greedy>` choose one of them for every
       component. With :attr:`ExitPointRanking.Last <pyTooling.Graph.Layout.Layered.ExitPointRanking.Last>`, the
       graph's exit points go to the last rank.
     * :class:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder` draws a vertex as one
       :class:`~pyTooling.Cartesian2D.Drawing.Rectangle`: its label is an
       :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel`, and it has a :class:`~pyTooling.Cartesian2D.Shapes.Port` per
       port the layout placed on its box - a named port by its name, an edge's end at no named port by ``(edge,
       EdgeEnd.Source)`` or ``(edge, EdgeEnd.Destination)`` - pointing out of its side. An edge's line starts and its
       arrowhead ends exactly at the ports' positions; a derived builder draws pins by overriding ``_PortMarker()``.
     * The crossing reduction of the layered layout sorts the vertices by the positions of their neighbours' ports
       (Schulze, Spoenemann and von Hanxleden), so the edges of a block diagram's pins follow the pins' order; ports,
       whose order the layout chooses, are sorted by their other end's port, so their lines don't cross beside a box.
     * The layered layout reserves the room of an arrowhead (``arrowLength``) in a channel, where an edge enters a box,
       so the nearest track keeps ``channelMargin`` from the arrowhead's base, and beside a box for its innermost
       self-loop and lane; :class:`~pyTooling.Graph.Layout.Drawing.CanvasBuilder` draws the arrowheads as long as the
       layout reserved (:attr:`~pyTooling.Graph.Layout.GraphLayout.ArrowLength`), or shorter.

   * :mod:`pyTooling.Licensing`

     * The Zope Public License 2.1 (:data:`~pyTooling.Licensing.ZPL_2_1_License`), under which docutils 0.21 publishes a
       module, and the FreeBSD license (:data:`~pyTooling.Licensing.BSD_2_Clause_Views`, ``BSD-2-Clause-Views``), and
       the Python License 2.0.1 (:data:`~pyTooling.Licensing.Python_2_0_1_License`) - CPython's LICENSE, under which
       typing-extensions is published. None has a Python classifier naming it.
     * The Historical Permission Notice and Disclaimer (:data:`~pyTooling.Licensing.HPND_License`, ``HPND``), which
       Pillow published up to 10.4.0, its sell variant (:data:`~pyTooling.Licensing.HPND_sell_variant`,
       ``HPND-sell-variant``) for a header kiwisolver compiles in, and the GNU Library General Public License v2
       (:data:`~pyTooling.Licensing.LGPL_2_0_only`, :data:`~pyTooling.Licensing.LGPL_2_0_or_later`) of GNU libiconv up
       to 1.16, which lxml's binary wheels link. Only ``HPND`` has a Python classifier naming it.
     * The licenses of the native libraries Pillow's binary wheels bundle - the FreeType Project License
       (:data:`~pyTooling.Licensing.FTL_License`, ``FTL``), the Independent JPEG Group License
       (:data:`~pyTooling.Licensing.IJG_License`), the PNG Reference Library License version 2
       (:data:`~pyTooling.Licensing.libpng_2_0_License`), the libtiff License
       (:data:`~pyTooling.Licensing.libtiff_License`), the bzip2 License
       (:data:`~pyTooling.Licensing.bzip2_1_0_6_License`), the BSD 4.3 TAHOE License
       (:data:`~pyTooling.Licensing.BSD_4_3TAHOE_License`) of libtiff's LZW code, HarfBuzz' MIT License Modern Variant
       (:data:`~pyTooling.Licensing.MIT_Modern_Variant`), the X libraries' MIT Open Group variant
       (:data:`~pyTooling.Licensing.MIT_open_group`) and X11 License (:data:`~pyTooling.Licensing.X11_License`), and the
       Tcl/Tk License (:data:`~pyTooling.Licensing.TCL_License`). None has a Python classifier naming it.
     * :class:`~pyTooling.Licensing.PublicDomain` states a work in the public domain, which SPDX has no identifier for,
       as ``LicenseRef-Public-Domain`` - like :class:`~pyTooling.Licensing.ProprietaryLicense`, a
       :class:`~pyTooling.Licensing.LicenseReference` with a fixed identifier.
     * The ISC License's Veillard variant (:data:`~pyTooling.Licensing.ISC_Veillard_License`, ``ISC-Veillard``) of
       libxml2's ``dict.c``, ``list.c`` and ``hash.c``, which lxml's binary wheels link.

   * :mod:`pyTooling.Locking`

     * A :class:`~pyTooling.Locking.FileLock` holds an exclusive lock on a lock file while its ``with`` block runs,
       waiting at most a timeout for another process before it raises :exc:`~pyTooling.Locking.FileLockError`. Locking a
       lock file held by the same process again raises :exc:`~pyTooling.Locking.FileLockUsageError` at once, or is
       counted as nested, if the outermost file lock is ``reentrant``. It uses :func:`fcntl.flock` on Linux and macOS
       and :func:`msvcrt.locking` on Windows.

   * :mod:`pyTooling.Table`

     * A table data structure: a :class:`~pyTooling.Table.Row` and a :class:`~pyTooling.Table.Column` share their cells
       (:class:`~pyTooling.Table.Cell`), which hold values of any type. Rows and columns are grouped into headers,
       bodies and footers (:class:`~pyTooling.Table.RowGroup`, :class:`~pyTooling.Table.ColumnGroup`). A
       :class:`~pyTooling.Table.Table` holds its groups in order and looks rows and columns up by their ID. Rows and
       columns are added at the end, at an index, or before or after another one, each with its cells. Rows, columns and
       groups are removed - keeping their cells - or deleted. A cell spans several columns and rows; the covered
       positions hold a :class:`~pyTooling.Table.SpannedCell`. A :class:`~pyTooling.Table.Visitor` walks a table;
       :mod:`pyTooling.Table.Markdown` renders it as a GitHub pipe table, :mod:`pyTooling.Table.ReST` as a
       reStructuredText grid table. :meth:`~pyTooling.Table.Table.MoveFirstRowToHeader` makes the first row the header
       row a pipe table needs, :meth:`~pyTooling.Table.Table.MoveLastRowToFooter` the last row a footer row.
     * Cells, rows, columns and tables have a horizontal and a vertical alignment
       (:class:`~pyTooling.Table.HorizontalAlignment`, :class:`~pyTooling.Table.VerticalAlignment`). A cell without one
       takes its row's, else its column's, else its table's. The Markdown renderer writes the column alignments into the
       delimiter row and pads the cells by their alignment; the reStructuredText renderer pads the cells and places the
       text of a cell spanning several rows by its vertical alignment.

   * :mod:`pyTooling.Table.Markdown`

     * The renderer writes a pipe table of GitHub Flavored Markdown or a grid table of Pandoc's Markdown - with header
       and footer rows, spans and a caption -, chosen by a :class:`~pyTooling.Table.Markdown.MarkdownTableStyle`.

   * :mod:`pyTooling.Table.ReST`

     * The renderer writes a grid table, a simple table or a ``list-table`` directive, chosen by a
       :class:`~pyTooling.Table.ReST.ReSTTableStyle`, or ``Auto``: a simple table, if the table fits, else a grid table.
       A table the style can't express, e.g. a cell spanning several rows as a simple table, raises a
       :exc:`~pyTooling.Table.ReST.ReSTTableError`.

   * :mod:`pyTooling.Table.Text`

     * A :class:`~pyTooling.Table.Text.TextRenderer` writes a table as plain text for command line output: aligned
       columns joined by a separator, no escape sequences, no trailing blanks, a rule below the header rows.
       :meth:`TerminalApplication.WriteTable() <pyTooling.TerminalUI.TerminalApplication.WriteTable>` writes a table
       with it.

   * :mod:`pyTooling.TerminalUI`

     * :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.ExitOnBrokenPipe` ends an application quietly with
       :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.BROKEN_PIPE_EXIT_CODE` (141), when the reader of ``STDOUT``
       closed the pipe, e.g. ``| head``.

   * :mod:`pyTooling.URI`

     * A :class:`~pyTooling.URI.DOI` (Digital Object Identifier) of prefix and suffix, read from the DOI name and its
       ``doi:``, ``urn:doi:`` and ``https://doi.org/`` forms; equal regardless of the case of ``A`` to ``Z``, as the DOI
       Handbook specifies; :attr:`~pyTooling.URI.DOI.URL` is the percent-encoded URL resolving it.

   * :mod:`pyTooling.Versioning`

     * :func:`~pyTooling.Versioning.PartsValidator`, a validator factory requiring or forbidding parts of a version
       number and bounding its minor and micro number by a range - e.g. a complete date ``YYYY.MM.DD`` for a
       :class:`~pyTooling.Versioning.YearMonthDayVersion`, which accepts ``2026.12`` with day 0 otherwise.
       :class:`~pyTooling.Dependency.Python.LicenseOverrides` checks a file's ``release`` with it.

   .. rubric:: Changes

   * :mod:`pyTooling.Cartesian2D`

     * :meth:`Element2D.Move() <pyTooling.Cartesian2D.Element2D.Move>` checks the offset and calls the abstract
       ``_Move()``, like the ``Mirror`` methods call ``_MirrorX()`` and the like. A class derived from
       :class:`~pyTooling.Cartesian2D.Element2D` implements ``_Move()`` instead of ``Move()``.

   * :mod:`pyTooling.Cartesian2D`, :mod:`pyTooling.Cartesian3D`

     * ``Move`` and the ``Mirror`` methods (``MirrorX``, ``MirrorY``, ``MirrorZ``, ``MirrorAt``,
       :meth:`Canvas2D.Mirror() <pyTooling.Cartesian2D.Groups.Canvas2D.Mirror>`) return the element instead of ``None``,
       so calls can be chained.
     * The deprecated lower-case aliases of properties, like ``Point2D.x`` or ``Trapezium.points``, emit a
       :exc:`DeprecationWarning`, when read or assigned; they are removed in v11.

   * :mod:`pyTooling.Cartesian2D.Shapes`

     * :class:`~pyTooling.Cartesian2D.Shapes.Rectangle` derives from
       :class:`~pyTooling.Cartesian2D.Shapes.Parallelogram`, which checks the opposite edges and keeps the center. A
       :class:`~pyTooling.Cartesian2D.Shapes.Square` and an :class:`~pyTooling.Cartesian2D.Shapes.EquilateralTriangle`
       are regular polygons (:class:`~pyTooling.Cartesian2D.Shapes.RegularPolygonMixin`): their edges are checked by
       :class:`~pyTooling.Cartesian2D.Shapes.EquilateralMixin`, which reports all edges' lengths, and their incircle and
       circumcircle are the regular polygon's.
     * :attr:`Ellipse.AxisDirection <pyTooling.Cartesian2D.Shapes.Ellipse.AxisDirection>` returns the direction of the
       ellipse's first axis, named like the elliptical shapes' and the elliptical arc segment's.
       :attr:`Ellipse.Direction <pyTooling.Cartesian2D.Shapes.Ellipse.Direction>` is deprecated, reading it emits a
       :exc:`DeprecationWarning`; it is removed in v11.

   * :mod:`pyTooling.Licensing`

     * ``Zero_Clause_BSD`` is renamed :data:`~pyTooling.Licensing.BSD_Zero_Clause_License`, like the other BSD licenses.
       The old name stays as an alias until v11.

   * :mod:`pyTooling.TerminalUI`

     * :meth:`~pyTooling.TerminalUI.TerminalApplication.WriteLine` is about twice as fast: the colors of a stream are
       filled into the message formats once, when the routing is set up, instead of into every line.

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Attributes.ArgParse`

     * The parsers of the commands ended the program on an error in a command's own arguments - a missing required
       option, an option without its value -, although the main parser is created with ``exit_on_error=False`` and
       raises :exc:`~argparse.ArgumentError`. They get the main parser's ``exit_on_error`` now, unless a command sets
       its own.
     * :meth:`~pyTooling.Attributes.ArgParse.ArgParseHelperMixin._PrintHelp` printed with argparse's ``print_help()``,
       which writes to :data:`sys.stdout` and ignores every :exc:`OSError`: a pipe closed by its reader ended an
       unbuffered program with exit code 0, and the help page bypassed the application's ``STDOUT`` stream. argparse
       formats the help page now, and :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.WriteToStdOut` writes it
       (#805).

   * :mod:`pyTooling.Cartesian2D`

     * :attr:`CubicBezierSegment2D.BoundingBox <pyTooling.Cartesian2D.CubicBezierSegment2D.BoundingBox>` could miss an
       extreme of the curve: the textbook root formula loses a root by cancellation, when the derivative's quadratic
       coefficient is tiny relative to the others, e.g. rounding noise of a computed control point. A numerically stable
       root formula is used now.

   * :mod:`pyTooling.Licensing`

     * :data:`~pyTooling.Licensing.PSF_2_0_License` was marked OSI- and FSF-approved, with OSI's ``Python-2.0`` page as
       its OSI URL. SPDX marks ``PSF-2.0`` neither, and OSI has no page for it; OSI approved the stack of Python
       licenses. Its classifier stays ``License :: OSI Approved :: Python Software Foundation License``, where PyPI
       files it: :attr:`PythonLicenseName.OSIApproved <pyTooling.Licensing.PythonLicenseName.OSIApproved>` holds PyPI's
       category; the classifier was built from the OSI flag before.
     * :data:`~pyTooling.Licensing.BSD_Zero_Clause_License`, :data:`~pyTooling.Licensing.MIT_0_License` and
       :data:`~pyTooling.Licensing.MIT_CMU_License` were missing from ``__all__``, so
       ``from pyTooling.Licensing import *`` didn't provide them.

   * :mod:`pyTooling.MetaClasses`

     * An override of a method marked with :deco:`~pyTooling.MetaClasses.expects` couldn't call the overridden method
       with ``super()``: the call raised :exc:`~pyTooling.MetaClasses.UnfulfilledExpectationError`, although the class
       provides the expected members. The replacement checks the instance's class now and calls the original method
       (#806).

   * :mod:`pyTooling.TerminalUI`

     * A :class:`~pyTooling.TerminalUI.TerminalApplication` wrote ANSI escape sequences into pipes and files. Messages
       and exception reports are colored per stream, only if the stream is a terminal; ``NO_COLOR`` switches colors off,
       ``FORCE_COLOR`` on. The palettes are :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.StdOutColors` and
       :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.StdErrColors`.
     * A pipe closed by its reader, e.g. ``program | head``, was reported as an unhandled :exc:`BrokenPipeError` with a
       traceback and exit code 241, or as an ignored exception at the end of the interpreter.
       :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintException` and
       :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.Exit` exit quietly with exit code 141 now.
     * A :class:`~pyTooling.TerminalUI.TerminalApplication` writing into a pipe or a file on Windows failed with
       :exc:`UnicodeEncodeError` on characters outside the code page (e.g. cp1252), as Python writes such streams in the
       locale's encoding. ``STDOUT`` and ``STDERR`` write UTF-8, if they aren't a terminal.
     * The exception reports of :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintException` and
       :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintExceptionBase` lacked the cause's traceback and
       location: for a :exc:`~pyTooling.Warning.SupervisedThreadError`, the traceback ended in
       ``ThreadSupervisor.ReRaise()`` instead of showing where the supervised thread failed.
       :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintExceptionBase` didn't report notes and ended lines with
       tabs. Both share one report now.

   .. rubric:: Documentation

   * :ref:`ATTR/Grouping`: the example registered only the member attributes, so the decorated class wasn't found
     through the group. It calls :pycode:`super().__call__(entity)` now, as does the hint of
     :meth:`~pyTooling.Attributes.Attribute._AppendAttribute` (#867).

   * :mod:`pyTooling.Graph.Layout`

     * The graph documentation is a directory of pages: :ref:`STRUCT/Graph`, :ref:`STRUCT/Graph/Layout` and
       :ref:`STRUCT/Graph/Layout/Pipeline` - the steps from a graph to a picture, the algorithms of each step and
       their alternatives, and how a layout is measured. The Data Structures overview links them.
     * :meth:`LayeredLayout._CountCrossings() <pyTooling.Graph.Layout.Layered.LayeredLayout._CountCrossings>` cites the
       bilayer cross counting of Barth, Mutzel and Jünger and Fenwick's binary indexed tree.


.. topic:: :gh:`v10.3.0 - 15.11.2026 <pyTooling/pyTooling/releases/v10.3.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Exceptions`

     * :exc:`~pyTooling.Exceptions.MissingDependencyError` names the package providing the extra with the keyword-only
       parameter ``package`` (default ``pyTooling``), so a package building on pyTooling offers its own extra, e.g.
       ``VHDLDomain[diagram]``, in the note and in :attr:`~pyTooling.Exceptions.MissingDependencyError.InstallCommands`.


.. topic:: :gh:`v10.2.0 - 09.11.2026 <pyTooling/pyTooling/releases/v10.2.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Cartesian2D`

     * A :class:`~pyTooling.Cartesian2D.BoundingBox2D` value (union, intersection, point containment). Every shape and
       segment returns its ``BoundingBox`` and moves in place with ``Move(offset)``.
     * Shapes and segments own their points (:attr:`Base2D.Parent <pyTooling.Cartesian2D.Base2D.Parent>`). A point owned
       by another element raises :exc:`~pyTooling.Cartesian2D.AlreadyOwnedError` instead of being shared; points and
       line segments of different frames raise :exc:`~pyTooling.Cartesian2D.NotInSameFrameError` when combined.
     * Every shape, segment and group carries a :attr:`~pyTooling.Cartesian2D.Element2D.Value` and key-value-pairs
       (:class:`~pyTooling.DataModel.KeyValuePairsMixin`), given by the keyword-only parameters ``value`` and
       ``keyValuePairs``. ``Copy()`` keeps the value and copies the pairs.
     * A circular :class:`~pyTooling.Cartesian2D.ArcSegment2D` from a start to an end point, given by its center and
       :class:`~pyTooling.Cartesian2D.SweepDirection`, a third point of the arc, or its height over the chord. It stores
       its height relative to the chord, so it keeps its shape when an end point moves, and reports its center, radius,
       angles, length, exact bounding box and its chord.
     * A :class:`~pyTooling.Cartesian2D.QuadraticBezierSegment2D` with one and a
       :class:`~pyTooling.Cartesian2D.CubicBezierSegment2D` with two control points, a point at a curve parameter with
       :meth:`~pyTooling.Cartesian2D.BezierSegment2D.PointAt`, and an exact bounding box.
     * :func:`~pyTooling.Cartesian2D.chordPoint` computes the point at a height over a chord,
       :func:`~pyTooling.Cartesian2D.circumcenter` the center of the circle through three points.
     * Lines (:class:`~pyTooling.Cartesian2D.Line2D`) as values in absolute coordinates,
       :class:`~pyTooling.Cartesian2D.VerticalLine2D` ``x = c`` and :class:`~pyTooling.Cartesian2D.HorizontalLine2D`
       ``y = c``. Every element mirrors at a line with :meth:`~pyTooling.Cartesian2D.Element2D.MirrorAt`, so elements of
       different groups mirror at the same line. A :class:`~pyTooling.Cartesian2D.Ray2D` is a half-line from a start
       point in a direction, an immutable :class:`~pyTooling.Cartesian2D.Vector2D`.
     * A general :class:`~pyTooling.Cartesian2D.Line2D` in Hesse normal form (unit normal and signed distance from the
       origin), created from a normal and a distance or by :meth:`~pyTooling.Cartesian2D.Line2D.FromPoints`,
       :meth:`~pyTooling.Cartesian2D.Line2D.FromPointAndDirection` and
       :meth:`~pyTooling.Cartesian2D.Line2D.FromPointAndNormal`. It computes the signed distance of a point, projects a
       point onto the line and intersects a :class:`~pyTooling.Cartesian2D.Ray2D`. Lines compare geometrically:
       ``VerticalLine2D(5) == Line2D(Offset2D(1, 0), 5)``. The normal is an immutable
       :class:`~pyTooling.Cartesian2D.Vector2D`. Called on :class:`~pyTooling.Cartesian2D.VerticalLine2D` or
       :class:`~pyTooling.Cartesian2D.HorizontalLine2D`, the classmethods return that class with the coordinate as
       given.

   * :mod:`pyTooling.Cartesian2D`, :mod:`pyTooling.Cartesian3D`

     * Points, offsets, sizes, segments and shapes support :func:`copy.copy` and :func:`copy.deepcopy`, and segments and
       shapes have a ``Copy()`` method. A copy shares no point with the original.
     * An immutable, hashable :class:`~pyTooling.Cartesian2D.Vector2D` (a value: direction, normal) beside the mutable
       :class:`~pyTooling.Cartesian2D.Offset2D` (a displacement), both derived from the abstract
       :class:`~pyTooling.Cartesian2D.BaseVector2D`; :class:`~pyTooling.Cartesian3D.Vector3D` and
       :class:`~pyTooling.Cartesian3D.Offset3D` in 3D. Vector operations:
       :attr:`~pyTooling.Cartesian2D.BaseVector2D.Length`, :meth:`~pyTooling.Cartesian2D.BaseVector2D.ScalarProduct`
       (dot product), :meth:`~pyTooling.Cartesian2D.BaseVector2D.VectorProduct` (cross product; a number in 2D, a new
       vector in 3D), :meth:`~pyTooling.Cartesian2D.BaseVector2D.Normalized` and multiplication by a number
       (``vector * 2``, ``2 * vector``, ``offset *= 2``). An operator returns a vector of its left operand's class; a
       vector and an offset with equal components are equal. Points, bounding boxes and ``Move()`` take either;
       ``point - vector`` is a new point. :meth:`~pyTooling.Cartesian2D.LineSegment2D.ToVector` beside
       :meth:`~pyTooling.Cartesian2D.LineSegment2D.ToOffset`.
     * Every element mirrors at an oblique line or plane with :meth:`~pyTooling.Cartesian2D.Element2D.MirrorAt`
       (reflection in Hesse normal form; a group mirrors its offset and its children). An
       :class:`~pyTooling.Cartesian2D.Shapes.Ellipse` mirrors its center and its direction, so an oblique line rotates
       it.

   * :mod:`pyTooling.Cartesian2D.Drawing`

     * Drawing styles as values - colors derived from the abstract :class:`~pyTooling.Cartesian2D.Drawing.Color`,
       converting to RGBA by ``ToRGBA()``, as :class:`~pyTooling.Cartesian2D.Drawing.RGBAColor` (RGB and opacity, parsed
       from ``#rrggbb``/``#rrggbbaa``), :class:`~pyTooling.Cartesian2D.Drawing.Stroke`,
       :class:`~pyTooling.Cartesian2D.Drawing.Fill` and :class:`~pyTooling.Cartesian2D.Drawing.Font` (bold, small caps
       and a :class:`~pyTooling.Cartesian2D.Drawing.FontStyle`: upright, italic or slanted).
     * Drawable shapes with the names of their geometry classes (``Polygon``, ``Trapezium``, ``Rectangle``, ``Square``,
       ``Circle``, ``LineSegment2D``), drawn with a ``Stroke`` and a ``Fill``.
     * A drawable :class:`~pyTooling.Cartesian2D.Drawing.Ellipse`, :class:`~pyTooling.Cartesian2D.Drawing.Path` and
       :class:`~pyTooling.Cartesian2D.Drawing.Polyline`; an open path or polyline has a stroke only, a closed one a fill
       too.
     * Drawable segments :class:`~pyTooling.Cartesian2D.Drawing.ArcSegment2D`,
       :class:`~pyTooling.Cartesian2D.Drawing.QuadraticBezierSegment2D` and
       :class:`~pyTooling.Cartesian2D.Drawing.CubicBezierSegment2D`, drawn with a ``Stroke``.
     * A :class:`~pyTooling.Cartesian2D.Drawing.Text` of one or more lines, aligned horizontally and anchored vertically
       at its position, with an estimated bounding box. Its content, font, alignment, anchor and line height are
       assignable; its glyphs are black by default.

   * :mod:`pyTooling.Cartesian2D.Groups`

     * A :class:`~pyTooling.Cartesian2D.Groups.Group2D` holds shapes, segments and groups at an offset, with coordinates
       relative to the group. Elements report absolute positions and bounding boxes, move between groups keeping their
       position, align to each other and are distributed along an axis.
     * A :class:`~pyTooling.Cartesian2D.Groups.Canvas2D` is the root of a drawing, with the y-axis pointing up or down
       and an optional size. :meth:`~pyTooling.Cartesian2D.Groups.Canvas2D.Mirror` flips a drawing to the other
       direction. Every element mirrors at an axis through an edge or the center of its bounding box with
       ``MirrorX(axis, offset)`` and ``MirrorY(axis, offset)``.

   * :mod:`pyTooling.Cartesian2D.Shapes`

     * A :class:`~pyTooling.Cartesian2D.Shapes.Polygon` with three or more corners, whose edges don't cross
       (:exc:`~pyTooling.Cartesian2D.CrossingEdgesError`), and a :class:`~pyTooling.Cartesian2D.Shapes.Circle` by center
       and radius, measuring its diameter, perimeter and area.
     * Closed shapes derive from the abstract :class:`~pyTooling.Cartesian2D.Shapes.Geometry2D` and report their
       ``Area`` and ``Perimeter``; a polygon and a trapezium compute both from their corners.
     * A :class:`~pyTooling.Cartesian2D.Shapes.Polyline` is a path of line segments, built from two or more points, open
       or closed.
     * An :class:`~pyTooling.Cartesian2D.Shapes.Ellipse` by center, two radii and the direction of its first axis (an
       immutable :class:`~pyTooling.Cartesian2D.Vector2D`; default ``(1, 0)``, axis-aligned), a
       :class:`~pyTooling.Cartesian2D.Shapes.Geometry2D` with its area, its perimeter (Ramanujan's approximation) and
       the bounding box of the rotated ellipse.
     * A circle and an ellipse derive from the abstract :class:`~pyTooling.Cartesian2D.Shapes.EllipticalGeometry2D`,
       which owns, moves and mirrors their center; neither derives from the other.
     * Conversions without approximation: :meth:`Path.ToPolyline() <pyTooling.Cartesian2D.Shapes.Path.ToPolyline>` and
       :meth:`Path.ToPolygon() <pyTooling.Cartesian2D.Shapes.Path.ToPolygon>` for a path of line segments (a polyline
       too), :meth:`Polygon.ToPolyline() <pyTooling.Cartesian2D.Shapes.Polygon.ToPolyline>` for a polygon and its
       derived shapes.
     * :meth:`Circle.FromPoints() <pyTooling.Cartesian2D.Shapes.Circle.FromPoints>` creates the circle through three or
       more points, :meth:`Circle.FromChord() <pyTooling.Cartesian2D.Shapes.Circle.FromChord>` the circle through a
       chord's end points and a point at a height over the chord.
     * A :class:`~pyTooling.Cartesian2D.Shapes.Path` chains line segments, arcs and Bezier curves, open or closed;
       consecutive edges share their joint. An open path grows at both ends with
       :meth:`~pyTooling.Cartesian2D.Shapes.Path.AppendSegment` and
       :meth:`~pyTooling.Cartesian2D.Shapes.Path.PrependSegment`.

   * :mod:`pyTooling.Cartesian3D`

     * A :class:`~pyTooling.Cartesian3D.BoundingBox3D` value (union, overlap, point containment). Every segment returns
       its ``BoundingBox`` and moves in place with ``Move(offset)``.
     * Segments own their points (:attr:`Base3D.Parent <pyTooling.Cartesian3D.Base3D.Parent>`). A point owned by another
       segment raises :exc:`~pyTooling.Cartesian2D.AlreadyOwnedError` instead of being shared; points and line segments
       of different frames raise :exc:`~pyTooling.Cartesian2D.NotInSameFrameError` when combined.
     * Every element mirrors at a plane through an edge or the center of its bounding box with
       ``MirrorX(plane, offset)``, ``MirrorY(plane, offset)`` and ``MirrorZ(plane, offset)``, named by the coordinate
       they flip.
     * Every segment and group carries a :attr:`~pyTooling.Cartesian3D.Element3D.Value` and key-value-pairs
       (:class:`~pyTooling.DataModel.KeyValuePairsMixin`), given by the keyword-only parameters ``value`` and
       ``keyValuePairs``. ``Copy()`` keeps the value and copies the pairs.
     * Planes (:class:`~pyTooling.Cartesian3D.Plane3D`) as values in absolute coordinates,
       :class:`~pyTooling.Cartesian3D.YZPlane3D` ``x = c``, :class:`~pyTooling.Cartesian3D.XZPlane3D` ``y = c`` and
       :class:`~pyTooling.Cartesian3D.XYPlane3D` ``z = c``. Every element mirrors at a plane with
       :meth:`~pyTooling.Cartesian3D.Element3D.MirrorAt`. A :class:`~pyTooling.Cartesian3D.Ray3D` is a half-line.
     * A general :class:`~pyTooling.Cartesian3D.Plane3D` in Hesse normal form, created from a normal and a distance or
       by :meth:`~pyTooling.Cartesian3D.Plane3D.FromPoints`,
       :meth:`~pyTooling.Cartesian3D.Plane3D.FromPointAndSpanningVectors` and
       :meth:`~pyTooling.Cartesian3D.Plane3D.FromPointAndNormal`, with the operations of a line and intersections with a
       :class:`~pyTooling.Cartesian3D.Ray3D`. The normal is an immutable :class:`~pyTooling.Cartesian3D.Vector3D`.
       Called on :class:`~pyTooling.Cartesian3D.YZPlane3D`, :class:`~pyTooling.Cartesian3D.XZPlane3D` or
       :class:`~pyTooling.Cartesian3D.XYPlane3D`, the classmethods return that class with the coordinate as given.

   * :mod:`pyTooling.Cartesian3D.Groups`

     * A :class:`~pyTooling.Cartesian3D.Groups.Group3D` holds segments and groups at an offset, with coordinates
       relative to the group. Elements report absolute positions and bounding boxes, move between groups keeping their
       position, align to each other at an :class:`~pyTooling.Cartesian3D.Alignment3D` and are distributed along an
       axis.

   * :mod:`pyTooling.Exceptions`

     * Common base :exc:`~pyTooling.Exceptions.EmptyError`: an operation needs at least one element, but a data
       structure has none.
     * Common bases :exc:`~pyTooling.Exceptions.UnknownKindError` (an element is of a kind, which isn't expected at its
       place) and :exc:`~pyTooling.Exceptions.AmbiguousError` (several elements match, where exactly one is expected).
     * Common base :exc:`~pyTooling.Exceptions.InvalidOperationError`, a :exc:`RuntimeError`: an operation isn't valid
       for an object. Copying an origin (:class:`~pyTooling.Cartesian2D.Origin2D`,
       :class:`~pyTooling.Cartesian3D.Origin3D`) raises it (was a plain :exc:`RuntimeError`).

   .. rubric:: Changes

   * :mod:`pyTooling.Cartesian2D`, :mod:`pyTooling.Cartesian3D`

     * An operator (``+``, ``-``, ``+=``, ``-=``, ``==``, ``!=``) of a point, vector, offset or bounding box with an
       unsupported operand raises ``TypeError("Second operand is not supported by + operator.")`` with the supported
       types in a note, like ``*`` and the comparisons of bounding boxes (was
       ``"Parameter 'other' is not of type ..."``).
     * Coordinates, offsets, sizes and segment end points are CamelCase properties
       (:attr:`~pyTooling.Cartesian2D.Point2D.X`, :attr:`~pyTooling.Cartesian2D.Offset2D.XOffset`,
       :attr:`~pyTooling.Cartesian2D.Size2D.Width`, :attr:`~pyTooling.Cartesian2D.Segment2D.Start`, ...). Constructors
       and setters check their values: ``None`` raises :exc:`ValueError`, a wrong type :exc:`TypeError`. A trapezium's
       :attr:`Points <pyTooling.Cartesian2D.Shapes.Polygon.Points>` and
       :attr:`Segments <pyTooling.Cartesian2D.Shapes.Polygon.Segments>` are read-only. The lower-case names (``x``,
       ``points``, ...) stay as deprecated aliases until v11.0.0.
     * ⚠️ Parameter ``copyPoints`` of :class:`~pyTooling.Cartesian2D.Segment2D` and
       :class:`~pyTooling.Cartesian3D.Segment3D` is keyword-only.
     * :class:`~pyTooling.Cartesian2D.Segment2D` and :class:`~pyTooling.Cartesian3D.Segment3D` are abstract; a straight
       segment is a :class:`~pyTooling.Cartesian2D.LineSegment2D` / :class:`~pyTooling.Cartesian3D.LineSegment3D`.

   * :mod:`pyTooling.Cartesian2D.Shapes`

     * Shapes are created by :class:`~pyTooling.MetaClasses.ExtendedType` and use slots, so a derived class can use
       slots too. :class:`~pyTooling.Cartesian2D.Shapes.Shape` is abstract.
     * A :class:`~pyTooling.Cartesian2D.Shapes.Trapezium` is a :class:`~pyTooling.Cartesian2D.Shapes.Polygon` with four
       corners, and so are a rectangle and a square: they inherit the polygon's members. A corner that is ``None`` or
       not a point raises the polygon's error, naming parameter ``points`` (was ``p00`` ... ``p10``).

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Cartesian2D`, :mod:`pyTooling.Cartesian3D`

     * Adding an offset or a tuple to an origin (``Origin2D() + Offset2D(1, 1)``) raised :exc:`TypeError`, as the new
       point was created as an origin. It creates a
       :class:`~pyTooling.Cartesian2D.Point2D`/:class:`~pyTooling.Cartesian3D.Point3D` now, like ``origin - offset``.

   * :mod:`pyTooling.Cartesian2D.Shapes`

     * A trapezium with crossing edges, or with two consecutive corners at the same point, was accepted. It raises
       :exc:`~pyTooling.Cartesian2D.CrossingEdgesError` now, also for a rectangle or square, which raised a
       :exc:`ValueError` for these corners before.

   * :mod:`pyTooling.Tracing`

     * An OTLP timestamp in the hour repeated at the end of daylight saving time was read back one hour early.


.. topic:: :gh:`v10.1.1 - 29.10.2026 <pyTooling/pyTooling/releases/v10.1.1>`

   .. rubric:: Bug Fixes

   * The extra ``dependencies`` didn't include ruamel.yaml, which
     :meth:`LicenseOverrides.FromFile() <pyTooling.Dependency.Python.LicenseOverrides.FromFile>` needs to read license
     overrides from a YAML file. With ``pyTooling[dependencies]`` alone, reading such a file - e.g. a documentation
     build with pyTooling.Sphinx and a ``Dependency.PackageOverrides.yaml`` - failed with a
     :exc:`~pyTooling.Exceptions.MissingDependencyError`. The extra requires ``ruamel.yaml ~= 0.19`` now.

   .. rubric:: Documentation

   * Report pages for the unit tests (a page per testsuite and testcase), the code coverage (a page per module and
     file) and the documentation coverage, rendered by pyTooling.Sphinx. Coverage.py's HTML report isn't published
     anymore.
   * :ref:`DEPENDENCIES` names ruamel.yaml as an optional dependency of :mod:`pyTooling.Dependency.Python`.


.. topic:: :gh:`v10.1.0 - 28.10.2026 <pyTooling/pyTooling/releases/v10.1.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Stopwatch`

     * :class:`~pyTooling.Stopwatch.Duration` is a :class:`~datetime.timedelta` resolving nanoseconds. Its constructor
       takes the parameters of :class:`~datetime.timedelta` plus ``nanoseconds``, and adds them all up. Like
       :class:`~datetime.timedelta`, a duration is normalized into components: ``days`` (the only one with a sign),
       ``seconds`` and :attr:`~pyTooling.Stopwatch.Duration.nanoseconds`; the inherited ``microseconds`` is
       ``nanoseconds // 1000``. :meth:`~pyTooling.Stopwatch.Duration.total_nanoseconds` returns the whole duration in
       nanoseconds, :meth:`~pyTooling.Stopwatch.Duration.FromTimedelta` converts a :class:`~datetime.timedelta`.
     * Arithmetic involving a duration calculates in nanoseconds and returns a duration, also with a
       :class:`~datetime.timedelta` on either side; ``*`` and ``/`` by a number round half to even, like
       :class:`~datetime.timedelta`. Comparisons and the hash work in nanoseconds; comparing with something else than
       a :class:`~datetime.timedelta` raises a :exc:`TypeError`.
     * A duration accepts the format specification of the stopwatch: ``f"{duration:%H:%M:%S.%N}"``.

   * :mod:`pyTooling.Dependency.Python`

     * :class:`~pyTooling.Dependency.Python.PyProjectFile` reads the build requirements a ``pyproject.toml`` file
       states in its ``[build-system]`` table (:pep:`518`), and
       :meth:`Resolver.ResolvePyProjectFile <pyTooling.Dependency.Resolver.Resolver.ResolvePyProjectFile>` resolves
       them. A missing file raises :exc:`~pyTooling.Dependency.PyProjectFileNotFoundError`, a malformed one
       :exc:`~pyTooling.Dependency.PyProjectFileError`.

   .. rubric:: Changes

   * Durations are returned as :class:`~pyTooling.Stopwatch.Duration` instead of :class:`~datetime.timedelta`: by
     :class:`~pyTooling.Stopwatch.Stopwatch` (``Duration``, ``Activity``, ``Inactivity``),
     :mod:`pyTooling.Filesystem`, :mod:`pyTooling.Dependency.Python`, :mod:`pyTooling.CI`, :mod:`pyTooling.Tracing`
     and :mod:`pyTooling.Diagram.Gantt`. A :class:`~pyTooling.Stopwatch.Duration` is a :class:`~datetime.timedelta`;
     ``str()`` shows 9 fractional digits when a duration has nanoseconds below a microsecond.
   * :class:`~pyTooling.Dependency.UnparsableRequirementWarning`'s line number is ``None`` for an entry of a
     ``pyproject.toml`` file, which :mod:`tomllib` reads without line numbers.

   .. rubric:: Bug Fixes

   * A stopwatch's format specification replaced the placeholders before unescaping ``%%``: ``100%%M`` raised a
     :exc:`ValueError` instead of rendering ``100%M``, and an unknown specifier after ``%%`` passed unnoticed.

   .. rubric:: Documentation

   * :ref:`COMMON/Stopwatch/Duration` describes the components, arithmetic and comparisons of a duration.
   * :ref:`DEPENDENCIES` lists ``pyproject.toml`` files as an input of the resolver.
   * ``:raises:`` fields follow the parameter order of the signature in 24 functions and methods.


.. topic:: :gh:`v10.0.0 - 26.10.2026 <pyTooling/pyTooling/releases/v10.0.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Timeout` is a new package: a :class:`~pyTooling.Timeout.Timeout` is the current timeout of the
     calling thread while its ``with`` block runs, as a :class:`~pyTooling.Warning.WarningCollector` is the current
     collector. Code below in the call hierarchy asks :meth:`~pyTooling.Timeout.Timeout.Remaining` for the seconds
     left - to hand them to a blocking call - and a loop calls :meth:`~pyTooling.Timeout.Timeout.RaiseIfExpired` to
     abort itself with a :exc:`~pyTooling.Timeout.TimeoutExpiredError`, which carries the timeout and by how much its
     deadline was overrun; :meth:`~pyTooling.Timeout.Timeout.Current` returns the timeout itself. A nested timeout
     can only shorten the time left. The timeout is cooperative: nothing interrupts a thread from outside.
   * :mod:`pyTooling.REST` is a new package: a small client for JSON REST APIs, built on the standard library, so
     nothing building on it drags an HTTP stack into every consumer.

     * A resource is addressed by its path below :attr:`~pyTooling.REST.RESTClient.APIURL`, which is a
       :class:`~pyTooling.URI.URL`, so the API is stated once instead of in every call.
     * :meth:`~pyTooling.REST.RESTClient.GetJSONObject` reads a resource and says where its next page is;
       :meth:`~pyTooling.REST.RESTClient.PostJSONObject`, :meth:`~pyTooling.REST.RESTClient.PutJSONObject`,
       :meth:`~pyTooling.REST.RESTClient.PatchJSONObject` and :meth:`~pyTooling.REST.RESTClient.DeleteResource`
       write one.
     * The answer's media type is checked before it is read as a JSON object.
       :meth:`MediaType.Matches <pyTooling.REST.MediaType.Matches>` asks whether a ``Content-Type`` header names a
       media type: the header's parameters are ignored, the name is compared case-insensitively, and the :rfc:`6839`
       structured syntax suffix counts, so ``application/vnd.github+json`` is ``application/json``.
     * The next page is read from the :rfc:`8288` ``Link`` header. One pointing outside the client's own API is
       rejected rather than followed, because the token is only sent to that API.
     * A transiently failing request - :data:`~pyTooling.REST.TRANSIENT_HTTP_STATUS`, a timeout, or an unreachable
       API - is tried again after an exponentially growing pause, or one as long as a ``Retry-After`` header
       demands, capped at :data:`~pyTooling.REST.MAXIMUM_RETRY_AFTER`. A request that isn't idempotent - ``POST``
       and ``PATCH`` - is sent once, because repeating it can create or change a resource twice.
     * :meth:`~pyTooling.REST.RESTClient._Authorization` and :meth:`~pyTooling.REST.RESTClient._AddErrorNotes` are
       what a client of one API overrides: the bearer scheme of :rfc:`6750` is the default, and a status means what
       that API says it means.
     * :data:`~pyTooling.REST.JSONObject` is the type of a JSON object, as :func:`json.loads` returns it. It is
       imported from here: :mod:`pyTooling.CI` doesn't re-export it, so a pipeline model loads no HTTP stack.

   * :mod:`pyTooling.DataModel` is a new package for the foundations of data models.
     :class:`~pyTooling.DataModel.KeyValuePairsMixin` attaches arbitrary key-value-pairs to an element, accessed like
     a dictionary, and :meth:`~pyTooling.DataModel.KeyValuePairsMixin.get` reads a key that may be missing. The
     elements of :mod:`pyTooling.CI`, :mod:`pyTooling.ControlFlow`, :mod:`pyTooling.Graph` and
     :mod:`pyTooling.Tracing`, and a :class:`~pyTooling.Tree.Node`, derive from it, and reject key-value-pairs given as
     anything but a mapping.
     :data:`~pyTooling.DataModel.Predicate` is the type of a function selecting elements, ``Predicate[Vertex]`` -
     the methods filtering what they iterate, reverse or remove use it.

   * :mod:`pyTooling.CI` models a CI pipeline independently of the service running it: a
     :class:`~pyTooling.CI.PipelineGroup` of :class:`~pyTooling.CI.Pipeline`\ s holding called
     :class:`~pyTooling.CI.Workflow`\ s, :class:`~pyTooling.CI.Matrix`\ es,
     :class:`~pyTooling.CI.Job`\ s and :class:`~pyTooling.CI.Step`\ s, with the times and an
     :class:`~pyTooling.CI.Outcome` on every element, and rules on those a definition can give them. Its
     exceptions derive from :exc:`~pyTooling.CI.CIError`. An element's ``Duration`` is a
     :class:`~datetime.timedelta`, ``DurationInSeconds`` the same as a :class:`float`.

     * Workflows, matrices, jobs and steps carry an **ordered list of rules** (:class:`~pyTooling.CI.RulesMixin`):
       a :class:`~pyTooling.CI.Rule` holds a condition as written, a :class:`~pyTooling.CI.RuleOutcome` deciding what
       happens to the element if it matches, and key-value-pairs for what only a service's rule has. The first
       matching rule decides. A GitHub ``if:`` is one rule, GitLab's ``rules:`` and ``workflow:rules`` are the list,
       see :ref:`CI/Pipeline/Rules`.

     * The elements of a workflow **need** each other: :meth:`~pyTooling.CI.DependencyMixin.AddNeed` links
       two siblings, records the reverse link in :attr:`~pyTooling.CI.DependencyMixin.Dependents`, and
       rejects a need outside the group with :exc:`~pyTooling.CI.NeedDependencyError`; needs and dependents
       can also be given when an element is created. :meth:`~pyTooling.CI.JobGroup.Validate` checks a
       completed pipeline for cycles and names one with :exc:`~pyTooling.CI.NeedDependencyCycleError`.
     * :meth:`~pyTooling.CI.Workflow.ToGraph` converts a pipeline into a :class:`~pyTooling.Graph.Graph`:
       an element is a vertex whose ID and value are the element, a dependency an edge, a called workflow or a
       matrix a subgraph linked from the group's vertex. By default the graph and its subgraphs are reduced to their
       transitive reduction; ``reduce=False`` keeps an edge per dependency.
     * A group keeps its elements of every kind in one sequence, in the order they were added, so a definition
       iterates in file order. A matrix produces jobs or - :class:`~pyTooling.CI.MatrixWorkflow` - called
       workflows.
     * GitHub Actions and GitLab CI - stages, ``needs:``, child and multi-project pipelines, ``parallel`` - map onto
       it, see :ref:`CI/Pipeline/Services`.
     * Every element carries **arbitrary key-value-pairs**, like the elements of :mod:`pyTooling.Graph`: given as
       ``keyValuePairs`` when it is created, and accessed with the element's dictionary operators -
       :pycode:`job["runner.os"]`, ``in``, ``del``, :func:`len` and iteration over the keys. What an element contains
       is counted, checked, looked up and iterated by named methods: ``ElementCount``, ``ContainsElement``,
       ``GetElement`` and ``IterateElements`` for a group, ``StepCount``, ``ContainsStep`` and ``IterateSteps`` for a
       job, ``PipelineCount``, ``ContainsPipeline`` and ``IteratePipelines`` for a pipeline group.
     * A matrix calling a reusable workflow - jobs named ``Tests (3.14) / Unit`` - is modelled as a
       :class:`~pyTooling.CI.Matrix` of :class:`~pyTooling.CI.MatrixWorkflow` instances instead of
       one called workflow per combination, so a trace groups them below a ``matrix`` timespan.
     * A matrix instance's :attr:`~pyTooling.CI.MatrixInstanceMixin.Dimensions` maps each dimension's name
       to its value, in the matrix' order; :func:`str` prints the values only - ``Test (ubuntu-26.04, 3.14)``.
     * A group iterates what it holds **in the order it was queued**, jobs and nested groups alike, rather than
       jobs first and called workflows last. The sort is stable, so elements reporting no time keep the order
       they were listed in.
     * A group's times span what it holds - its jobs, and for a :class:`~pyTooling.CI.Workflow` the matrices
       and called workflows below it as well.
     * :meth:`~pyTooling.CI.JobGroup.IterateElements` of a :class:`~pyTooling.CI.Workflow` yields its jobs,
       its matrices **and** the workflows it calls, so the containers one level below it are reachable without
       asking for each kind separately. :meth:`~pyTooling.CI.JobGroup.IterateJobs` remains the way to reach every
       job below it. Because an element is placed in its group under its own name, it is asked for by that name:
       :pycode:`pipeline.ContainsElement("UnitTesting")`.
     * :class:`~pyTooling.CI.QualifiedNameMixin` reports an element's qualified name as GitHub Actions names it -
       ``Caller / Build (ubuntu-26.04)``. The mixin ``expects`` the field it walks, so mixing it into a class without
       ``_parent`` is reported instead of failing with an :exc:`AttributeError` later.

   * :mod:`pyTooling.ControlFlow` is a new package describing the control flow graph of a function: a
     :class:`~pyTooling.ControlFlow.ControlFlowGraph` of :class:`~pyTooling.ControlFlow.BasicBlock`\ s and
     :class:`~pyTooling.ControlFlow.Edge`\ s. Its exceptions derive from :exc:`~pyTooling.ControlFlow.ControlFlowError`.

     * A graph has an entry and an exit block, and optionally an unwind block, through which an exception leaves the
       function. A block is looked up by its ID: :pycode:`graph.GetBlock(3)`, :pycode:`graph.ContainsBlock(3)`.
     * An edge's :class:`~pyTooling.ControlFlow.EdgeKind` says why control continues with its destination: a
       fall-through, a jump, an exception - to a handler or to the unwind block - or an abnormal exit like
       ``exit()``. A ``switch`` is a block with an edge per target. A block creates edges with
       :meth:`~pyTooling.ControlFlow.BasicBlock.EdgeTo` and :meth:`~pyTooling.ControlFlow.BasicBlock.EdgeFrom`.
     * Blocks and edges carry an optional execution count, e.g. from a code coverage report, and an optional value.
       Graphs, blocks and edges carry key-value pairs, served by their dunder methods as in :mod:`pyTooling.Graph`.
     * :meth:`~pyTooling.ControlFlow.ControlFlowGraph.ToGraph` converts it into a :class:`~pyTooling.Graph.Graph`,
       with a copy of the key-value pairs and ``kind`` and ``count`` as key-value pairs on vertices and edges, which
       :mod:`pyTooling.Graph.GraphML` writes as data elements.

   * :mod:`pyTooling.CallGraph` is a new package describing the call graph of a program: a
     :class:`~pyTooling.CallGraph.CallGraph` of :class:`~pyTooling.CallGraph.Function`\ s and
     :class:`~pyTooling.CallGraph.Call`\ s. Its exceptions derive from :exc:`~pyTooling.CallGraph.CallGraphError`.

     * A function is looked up by its ID: :pycode:`graph.GetFunction("main")`,
       :pycode:`graph.ContainsFunction("main")`. Its :class:`~pyTooling.CallGraph.FunctionKind` says if it's defined in
       the described code, defined elsewhere like a library function, or a placeholder for unknown functions, e.g. the
       targets of an indirect call.
     * A call leads from the caller to the callee, so a recursion is a cycle. Its
       :class:`~pyTooling.CallGraph.CallKind` says if the callee is named (direct) or determined at run time
       (indirect). Two functions can be connected by several calls, e.g. one per call site. A function creates calls
       with :meth:`~pyTooling.CallGraph.Function.CallTo` and :meth:`~pyTooling.CallGraph.Function.CallFrom`.
     * Functions and calls carry an optional execution count, e.g. from a profiler, and an optional value. A function
       can refer to its :class:`~pyTooling.ControlFlow.ControlFlowGraph`, and a call to its call site, a block of that
       graph. Call graphs, functions and calls carry key-value pairs, served by their dunder methods.
     * :meth:`~pyTooling.CallGraph.CallGraph.ToGraph` converts it into a :class:`~pyTooling.Graph.Graph`, with
       a copy of the key-value pairs and ``kind``, ``count`` and ``callsite`` as key-value pairs.

   * :class:`~pyTooling.MetaClasses.ThisClass` is a sentinel for a class variable whose value is the class declaring
     it.

     * A class variable naming the class it is declared in couldn't be written, because the class doesn't exist while
       its body runs - it had to be assigned after the class statement. ``ClassVar[...] = ThisClass`` says it in the
       body, and :class:`~pyTooling.MetaClasses.ExtendedType` rebinds it once the class exists.
     * Only a variable the class **declared** is rebound; an inherited one keeps the value its own class resolved.
       The value is read back from the class, so an ``__init_subclass__`` that replaced it wins.
     * The sentinel is an empty class rather than a bare object, so a variable annotated as a :class:`type` still
       type-checks.

   * :meth:`~pyTooling.GenericPath.PathMixin.WithoutTrailingDelimiter` returns a path that doesn't end in
     ``ELEMENT_DELIMITER``, and :meth:`~pyTooling.URI.URL.WithoutTrailingSlash` a URL whose path doesn't -
     a URL's element delimiter is the slash. A trailing delimiter is an empty last element, so ``/api/v3/`` and
     ``/api/v3`` are different paths although they usually name the same thing - and a path something is appended to
     wants the latter. A path with none answers with itself.
   * ``URL / resource`` and ``path / resource`` compose - :meth:`~pyTooling.URI.URL.__truediv__` and
     :meth:`~pyTooling.GenericPath.PathMixin.__truediv__`, each taking a string or a path on the right, the way
     :class:`pathlib.PurePath` does. The right side is a **relative reference**: its path goes
     below the left side's, and a string brings its own query and fragment, which the left side's are not carried
     into, the way :rfc:`3986` resolves one. A path that starts with the delimiter names its own root and replaces
     the left side, as :mod:`pathlib` joins a path. A trailing delimiter on the left is dropped first, so composing
     ``/api/`` with ``things`` names ``/api/things`` and not an empty element between them. A string on a URL's right
     side is checked to be a relative reference: it names no authority (no leading ``//``) and no scheme (no ``:`` in
     the first path element, :rfc:`3986`'s ``path-noscheme``), and holds none of the characters the RFC forbids -
     ``URL.Parse("https://example.org/api") / "https://elsewhere.org/things"`` raises instead of appending a URL to a
     path.
   * ⚠️ A path flavour names the type of its elements - ``ELEMENT_TYPE``, beside ``ELEMENT_DELIMITER`` and
     ``ROOT_DELIMITER``. :meth:`~pyTooling.GenericPath.PathMixin.Parse` reads that instead of being handed the path and
     element classes as parameters, so its signature is ``Parse(path, root=None)`` and a flavour needs no ``Parse`` of
     its own - :class:`~pyTooling.URI.Path` lost the one it had. **A flavour outside pyTooling passing
     ``pathCls`` and ``elementCls`` has to drop them and declare ``ELEMENT_TYPE``.**
   * :meth:`~pyTooling.GenericPath.PathMixin.Parse` strips ``ROOT_DELIMITER`` from an absolute path, not as many
     characters as ``ELEMENT_DELIMITER`` is long. The two are the same in a URL, so nothing parses differently today,
     but a path flavour marking its root differently - a drive letter, a host separated by a colon - would have lost
     the wrong number of characters.

   * ⚠️ :mod:`pyTooling.URI` is a new package: the URL module ``pyTooling.GenericPath.URL`` moved there, with all its
     classes (:class:`~pyTooling.URI.URL`, :class:`~pyTooling.URI.Host`, :class:`~pyTooling.URI.Protocols`,
     :exc:`~pyTooling.URI.URLError`, ...). **Import them from** ``pyTooling.URI``; there is no alias.
     :mod:`pyTooling.GenericPath` stays the base of hierarchical paths, which a URL's path is.
   * :class:`~pyTooling.URI.URI` is the generic URI of :rfc:`3986` - scheme, scheme-specific part, query, fragment -
     for every scheme (``mailto:``, ``tel:``, ``urn:``). :class:`~pyTooling.URI.URL` derives from it.
     :meth:`URI.Parse <pyTooling.URI.URI.Parse>` returns a :class:`~pyTooling.URI.URL` for a URI with an authority
     and a scheme of :class:`~pyTooling.URI.Protocols`, else a :class:`~pyTooling.URI.URI`.
     ``URL.Parse(text, defaultScheme=Protocols.HTTPS)`` prepends a scheme to a URL without one, as a browser does.
     ⚠️ A :class:`~pyTooling.URI.URL` requires a scheme: ``None`` raises :exc:`ValueError`.
   * :class:`~pyTooling.URI.URN` is a URN of :rfc:`8141`: namespace identifier, namespace-specific string, and the r-,
     q- and f-components (:attr:`~pyTooling.URI.URN.Resolution`, :attr:`~pyTooling.URI.URI.Query`,
     :attr:`~pyTooling.URI.URI.Fragment`). :meth:`URN.Parse <pyTooling.URI.URN.Parse>` reads one, and
     :meth:`URI.Parse <pyTooling.URI.URI.Parse>` returns a :class:`~pyTooling.URI.URN` for the scheme ``urn``.
   * :mod:`pyTooling.URI` reports what it rejects, and raises
     :exc:`~pyTooling.URI.URLError` for it.

     * :exc:`~pyTooling.URI.URLError` replaces the bare
       :exc:`~pyTooling.Exceptions.ToolingException` the module raised, so a consumer can catch a URL problem
       without catching everything pyTooling raises. It still derives from it.
     * ⚠️ :class:`~pyTooling.URI.Host` rejects a host name that is ``None`` or empty with a
       :exc:`ValueError`, as its doc-string always said; ``None`` was a :exc:`TypeError`.
     * A rejected URL holding a character :rfc:`3986` forbids - a space, a control character, ``<``, ``|``,
       ... - gets a note naming it and its percent-encoding, e.g. *"Character ' ' is not allowed in a URL.
       Write it percent-encoded as '%20'."*
     * :class:`~pyTooling.URI.Protocols` gains ``ws``, ``wss``, ``ssh``, ``sftp``, ``git``,
       ``ldap`` and ``ldaps``. A scheme missing from the enumeration makes a URL unparseable, so the list
       grows as schemes are needed. ``sftp`` is carried by :attr:`~Protocols.SSH` rather than being
       :attr:`~Protocols.FTP` plus :attr:`~Protocols.TLS` - that combination is :attr:`~Protocols.FTPS`.
     * :attr:`~pyTooling.URI.Protocols.IsEncrypted` answers whether a scheme is secured, by TLS or
       by SSH. Testing :attr:`~pyTooling.URI.Protocols.TLS` alone answers *"is this TLS"* and
       misses ``ssh`` and ``sftp``, which are encrypted and carry no TLS flag.
     * ``tcp``, ``udp`` and ``unix`` name an endpoint whose higher protocol is unspecified -
       ``tcp://0.0.0.0:2375`` as the Docker daemon writes it, ``unix:///var/run/docker.sock`` for a local
       socket. They do not combine with the other schemes: ``http://`` runs over TCP without saying so.
     * ``mqtt``/``mqtts``, ``amqp``/``amqps``, ``redis``/``rediss``, ``mongodb`` and
       ``postgres``/``postgresql`` are listed too.
     * A **bracketed IPv6 literal is parsed as the host**: ``https://[2001:db8::1]:8080/path`` gave a host of
       ``None`` and a path of ``[2001:db8::1]:8080/path``, while reassembling into the original string - so a
       round-trip looked correct while the model was wrong.

     * :meth:`~pyTooling.URI.URL.Parse` checks its parameter: ``None`` raises a :exc:`ValueError` and a
       value of another type a :exc:`TypeError` naming it, instead of the :mod:`re` module reporting *"expected
       string or bytes-like object"* about neither the parameter nor the value.
     * An unknown scheme raises a :exc:`~pyTooling.Exceptions.ToolingException` listing the known ones, where
       ``ftpx://host`` used to raise ``KeyError: 'FTPX'``.
     * ⚠️ :attr:`~pyTooling.URI.URL.Query` holds a
       :class:`~pyTooling.URI.QueryParameter` per key instead of a string: a
       :class:`~pyTooling.URI.KeyValuePair` for a key written once, a
       :class:`~pyTooling.URI.KeySequencePair` for a key written several times - ``?tag=a&tag=b`` kept only
       ``b`` and wrote back ``?tag=b``. :attr:`~pyTooling.URI.QueryParameter.Value` answers the (last)
       value, :attr:`~pyTooling.URI.QueryParameter.Values` all of them. **Read ``url.Query[key].Value``
       where ``url.Query[key]`` was read, and pass the constructor's ``query`` as an iterable of parameters instead of
       a dictionary.**
     * A query parameter without ``=`` parses with the value ``None`` - ``?flag`` as a
       :class:`~pyTooling.URI.KeyValuePair` with the value ``None``, written back as ``?flag`` - where it
       used to raise *"not enough values to unpack"*. A ``=`` inside a **value** is legal and no longer an error -
       ``?key=a=b`` parses with the value ``"a=b"``, where it used to raise *"too many values to unpack"*. An empty
       query (``https://example.org/?``) and an empty fragment (``#``) parse and round-trip, as
       :rfc:`3986` allows them.
     * ⚠️ :meth:`~pyTooling.URI.URL.Parse` **rejects a string that isn't a URL** with a
       :exc:`~pyTooling.URI.URLError`. Every part of :data:`~pyTooling.URI.URL_PATTERN` was
       optional, so ``""``, ``"nonsense"`` and ``"https://a b/c"`` parsed - the last one as host ``a`` and path
       ``" b/c"``. A URL starts with a scheme followed by ``://`` and a host, as :rfc:`3986` writes an absolute URI with
       an authority; only a ``file`` or ``unix`` URL may leave the host empty, and then names an absolute path
       (``file:///etc/hosts``). After the host and port, the path starts with a slash. A character the RFC forbids is
       rejected anywhere in the URL, a port must be in range 0..65535, and a user or password may carry the RFC's
       user-information characters - ``first.last@`` and ``p%40ss`` were read as a host and a path.
       A rejected URL says what is wrong and, in a note, gives the URL as it was probably meant: a ``:`` after the host
       without a port, a path in place of the port, a drive letter as host (``file://C:/Windows``).
     * :class:`~pyTooling.URI.SCPAddress` reads the **SCP-like address** ``[user@]host:[path]`` scp, rsync
       and Git write - ``git@github.com:org/repo.git`` -, which is no URL: no scheme, no port, and a relative path
       starts in the user's home directory. :meth:`~pyTooling.URI.SCPAddress.ToURL` converts it to the
       ``ssh://`` URL, writing the home directory as Git does: ``ssh://git@github.com/~/org/repo.git``.
     * :meth:`~pyTooling.URI.URL.Parse` **reads an IRI** (:rfc:`3987`) with ``iri=True``: a Unicode host is
       converted to its A-labels by IDNA 2008 (:rfc:`5891`) after the mapping of UTS #46, as browsers do, and every
       other non-ASCII character is percent-encoded as UTF-8, so the result is an :rfc:`3986` URL -
       ``https://www.müller.de/`` is read as ``https://www.xn--mller-kva.de/``.
       :attr:`~pyTooling.URI.Host.UnicodeHostname` decodes the A-labels for display. IDNA 2008 needs the
       ``idna`` package, installed by the new extra ``pyTooling[idna]``.
     * :mod:`pyTooling.Dependency` reports a project URL a package index publishes that isn't a URL as a non-critical
       :exc:`~pyTooling.Dependency.UnparsableURLWarning`, and the release has no such URL. ``UNKNOWN``, which distutils
       wrote for a field not given, counts as not published.

   * :mod:`pyTooling.MetaClasses`

     * A class or a mixin-class can name the members it expects from wherever it ends up, with the new ``expects`` class
       keyword argument. The contract is checked at class construction and reported on instantiation, like an abstract
       class. An override expects only what its own marker names, a class fulfilling an expectation its base-class
       missed can be instantiated with parameters, and the search for marked methods skips :class:`object`.
     * A slotted class can be referenced weakly, with the new ``weakref`` class keyword argument (:ghissue:`49`):
       ``weakref=True`` adds ``__weakref__`` to the class' slots like any other field; a derived class inherits it, and
       a mixin-class passes it on to the class it is mixed into.

   * :mod:`pyTooling.Documentation` is a new module holding the helpers that work on doc-strings.

     * :func:`~pyTooling.Documentation.splitDocString` splits a doc-string into its **summary** - the first
       paragraph - and its **body**. Three unrelated features read a doc-string that way: the doc-string merge
       strategies, a package's short description, and a testcase's names.
     * A summary is a single sentence, so its length is bounded by
       :data:`~pyTooling.Documentation.MAXIMUM_SUMMARY_LENGTH`. A longer first paragraph raises a
       :exc:`~pyTooling.Documentation.DocumentationError`, because it is a body that lost its summary.

   * :mod:`pyTooling.Testing`

     * :class:`~pyTooling.Testing.Testcase` provides the six further assertions Python 3.14 added on 3.11 to 3.13:
       :meth:`~pyTooling.Testing.Testcase.assertIsSubclass`, :meth:`~pyTooling.Testing.Testcase.assertNotIsSubclass`,
       :meth:`~pyTooling.Testing.Testcase.assertStartsWith`, :meth:`~pyTooling.Testing.Testcase.assertNotStartsWith`,
       :meth:`~pyTooling.Testing.Testcase.assertEndsWith` and :meth:`~pyTooling.Testing.Testcase.assertNotEndsWith`,
       with Python 3.14's messages; ``assertHasAttr`` writes them too.
     * :class:`~pyTooling.Testing.ApplicationTestcase` no longer requires ``_RUNNABLE_MODULE``: a program without a
       ``__main__`` module is tested through its entry point, and only
       :meth:`~pyTooling.Testing.ApplicationTestcase.RunModule` asks for the module.
     * :meth:`~pyTooling.Testing.ApplicationTestcase.RunEntrypoint` and
       :meth:`~pyTooling.Testing.ApplicationTestcase.RunModule` wait 60 seconds by default instead of 10. The timeout
       guards against a hanging program; a cold Windows runner or PyPy on macOS needed longer than 10 seconds.
     * :deco:`~pyTooling.Testing.testsuite` and :deco:`~pyTooling.Testing.testcase` mark what a test runner
       collects, so a testcase's name stops carrying two unrelated jobs at once.
     * Both markers take a title, and both fall back to the doc-string: its summary becomes the summary, its body
       becomes the description. A test item has four names - an ID, a title, a summary and a description.
     * :mod:`pyTooling.Testing.PyTest` is a new pytest plugin collecting what the markers mark. Node IDs are left
       untouched, so test selection, ``pytest-xdist``, ``--last-failed`` and IDE integration are unaffected. A marked
       method of a :class:`unittest.TestCase` class keeps its own name as its ID, though :mod:`unittest` collects
       only methods named ``test*``. The markers themselves aren't collected as testcases, and a summary longer than
       200 characters is left out of the report with a :class:`~pytest.PytestCollectionWarning` naming the item.
     * :mod:`pyTooling.Testing.ReportWriter` is a second plugin writing a **test report format of our own**,
       opt-in through ``--pytooling-xml=PATH`` and additional - it runs in the same session as ``--junit-xml``, so
       a pipeline keeps the format its dashboard understands while the richer file appears beside it. Test suites
       **nest** instead of being flattened into a dotted ``classname``, every level can carry a title and a
       description, and a description's line breaks survive.
     * The format has a versioned schema, :file:`TestReport-v0.1.xsd`, shipped as a package resource and published
       in the documentation.
     * The names of every test suite level reach the **JUnit** report too, as test suite properties keyed by the
       level's dotted path. The innermost key is the testcase's ``classname`` and every outer one is a prefix of
       it, which is what lets a reader join the two.

   * :mod:`pyTooling.Licensing`

     * **28 more SPDX licenses**, taking ``SPDX_INDEX`` from 4 to 32 - permissive, weak and strong copyleft, and public
       domain, among them ``MIT-CMU``, Pillow's license. The ``-only``/``-or-later`` pairs are separate licenses, as
       SPDX defines them, because PyPI has a distinct classifier for each.
     * The six **Creative Commons 4.0** licenses (``CC-BY-4.0``, ``CC-BY-SA-4.0``, ``CC-BY-NC-4.0``,
       ``CC-BY-ND-4.0``, ``CC-BY-NC-SA-4.0``, ``CC-BY-NC-ND-4.0``) are among them, for documentation and media. PyPI
       has no classifier for them, so asking one for its classifier raises a :exc:`ValueError`.
     * ``SPDX_INDEX`` is built from the licenses rather than repeating each identifier, so the two can no longer
       disagree.
     * A :class:`~pyTooling.Licensing.License` is hashable and compares equal to its SPDX identifier as a string,
       so it can be a dictionary key and be looked up by what a user writes.
     * An **SPDX license expression** is a tree: :class:`~pyTooling.Licensing.LicenseExpression` is the base of
       :class:`~pyTooling.Licensing.SPDXLicense`, :class:`~pyTooling.Licensing.AndOperator`,
       :class:`~pyTooling.Licensing.OrOperator`, :class:`~pyTooling.Licensing.WithOperator` and
       :class:`~pyTooling.Licensing.OrLaterOperator`, so ``Apache-2.0 OR MIT`` or ``GPL-2.0-only WITH
       Classpath-exception-2.0`` can be stated. A malformed expression raises
       :exc:`~pyTooling.Licensing.LicenseExpressionError`.
     * ``LICENSE_TEXT_URLS`` and ``LICENSE_URLS`` name the GNU licenses' texts in every format gnu.org publishes.

   * :mod:`pyTooling.Attributes`

     * An attribute class states its scope as class keyword argument:
       :pycode:`class Hook(Attribute, scope=AttributeScope.Method)` (:ghissue:`383`). A derived class inherits it;
       overriding ``_SCOPE`` in the class body still works.

   * :mod:`pyTooling.Attributes.ArgParse`

     * :func:`~pyTooling.Attributes.ArgParse.splitFormat` splits an option's value of the form
       ``[<format>:]<file>`` into the format and the file, for any program declaring an option of that shape. A
       format is more than one character long and holds no path separator, so a Windows drive and a colon deeper
       down a path stay part of the path. The formats are a :class:`~pyTooling.Common.StringEnum`, and a value
       naming none gets its ``DEFAULT`` - or raises a :exc:`ValueError`, if the enumeration declares none.
     * ``NamedAndValuedArgument`` and ``NamedTupledArgument`` are exported from
       :mod:`pyTooling.Attributes.ArgParse.Argument`.

   * :mod:`pyTooling.TerminalUI`

     * :meth:`~pyTooling.TerminalUI.TerminalApplication.WriteErrorNote` writes the note belonging to an error - the
       advice for fixing it - as :attr:`Severity.Error <pyTooling.TerminalUI.Severity>` was the only severity of
       its group without one.

   * :mod:`pyTooling.Diagram`

     * A new namespace for **data models of diagrams**, which describe a picture without drawing it.
       :mod:`pyTooling.Diagram.Gantt` describes a **Gantt chart** - a :class:`~pyTooling.Diagram.Gantt.Diagram` of
       :class:`~pyTooling.Diagram.Gantt.Row`\ s of :class:`~pyTooling.Diagram.Gantt.Bar`\ s on a time scale. An
       element is created with its parent and knows the diagram it belongs to, and a bar reports where it is three
       ways: as times, as the distance from the diagram's origin, and as the distance from its row.

   * :mod:`pyTooling.Tracing`

     * :class:`~pyTooling.Tracing.Span` and :class:`~pyTooling.Tracing.Event` are
       :class:`~pyTooling.Tracing.TraceElement`\ s - a **name**, the timespan **enclosing** them, and their
       **attributes**, which each of them declared and validated itself before.
     * A trace's elements take their attributes from :class:`~pyTooling.DataModel.KeyValuePairsMixin` and answer
       its :meth:`~pyTooling.DataModel.KeyValuePairsMixin.get`, which reads an attribute that may not be there and
       returns a default value instead of raising.
     * ⚠️ Iterating a trace's element yields the attribute keys;
       :meth:`~pyTooling.Tracing.TraceElement.IterateAttributes` yields the :pycode:`(key, value)` pairs that the
       iteration yielded before.

     * A software execution trace exports itself as **OTLP/JSON** - :meth:`~pyTooling.Tracing.Trace.ToOTLPJSON`,
       :meth:`~pyTooling.Tracing.Trace.ToOTLPJSONString` and :meth:`~pyTooling.Tracing.Trace.WriteOTLPJSONFile`. One
       format reaches both usual destinations: an OpenTelemetry collector accepts OTLP natively, and Jaeger has
       accepted it since v1.35.
     * Writing a file creates its missing directory after raising a :exc:`~pyTooling.Warning.DirectoryCreatedWarning`
       to the current :class:`~pyTooling.Warning.WarningCollector`. The warning is new in :mod:`pyTooling.Warning`, so
       every writer creating a directory can raise it.
     * The document is typed rather than a mapping of :class:`~typing.Any`: twelve :class:`~typing.TypedDict`
       classes name the OTLP messages they encode, from :class:`~pyTooling.Tracing.OTLPDocument` down to
       :class:`~pyTooling.Tracing.OTLPAnyValue`.
     * A trace and each of its timespans draw their identifiers when they are **constructed**, so exporting one
       trace twice reports the same ``traceId``, and :attr:`~pyTooling.Tracing.Trace.TraceID` can be handed to
       another process. A timestamp is exact to the microsecond a :class:`~datetime.datetime` holds.
     * An attribute's value is a :data:`~pyTooling.Tracing.AttributeValue` - the types OTLP's ``AnyValue`` carries,
       nested as deeply as needed. A value of any other type is rejected rather than stringified.
     * A trace and its timespans can be constructed with **recorded times** - ``beginTime`` and ``endTime`` - for
       timespans measured elsewhere, e.g. by a CI service. Without them, a timespan is timed by its
       ``with``-statement as before.
     * Every kind of timespan is a class: :class:`~pyTooling.Tracing.CI.PipelineTrace`,
       :class:`~pyTooling.Tracing.CI.WorkflowSpan`, :class:`~pyTooling.Tracing.CI.MatrixSpan`,
       :class:`~pyTooling.Tracing.CI.QueuedSpan`, :class:`~pyTooling.Tracing.CI.JobSpan` and
       :class:`~pyTooling.Tracing.CI.StepSpan`. Each names its kind in ``KIND`` and takes the conventions'
       attributes as parameters, so a reader states values and never a key, and an unknown value sets no attribute.
       The classes are service-independent; a service's reader derives flavours that build themselves from its
       model. Everything below the trace derives from the abstract :class:`~pyTooling.Tracing.CI.TaskSpan`, because
       it is a *task* in the conventions' sense.
     * The attribute keys are namespaces nested the way the keys themselves are, instead of a flat block of module
       constants: :class:`~pyTooling.Tracing.CI.OTLP` for OpenTelemetry's conventions and
       :class:`~pyTooling.Tracing.CI.CI` for what pyTooling adds, so :attr:`OTLP.CICD.Pipeline.Task.Run.ID
       <pyTooling.Tracing.CI.OTLP>` spells ``cicd.pipeline.task.run.id``. The closed value sets are enumerations -
       :class:`~pyTooling.Tracing.CI.SpanKind` and :class:`~pyTooling.Tracing.CI.Result`.
     * A trace **renders as a Gantt chart**: :class:`~pyTooling.Tracing.Render.GanttLayout` arranges the timespans
       in rows independently of a drawing library, and a :class:`~pyTooling.Tracing.Render.Renderer` draws what it
       arranged. :class:`~pyTooling.Tracing.Render.Matplotlib.MatplotlibRenderer` writes the chart as SVG, PNG or
       PDF, and :class:`~pyTooling.Tracing.Render.Plotly.PlotlyRenderer` as an interactive HTML page; matplotlib and
       plotly are installed by the new extra ``pyTooling[diagram]``. Everything no drawing library decides -
       the categories' colors and the legend's texts - is on the base-class, so a second backend repeats none of it. The
       layout's ``Duration`` - the end of the last bar - is a :class:`~datetime.timedelta`, ``DurationInSeconds`` the
       same as a :class:`float`.
     * A Gantt chart written as SVG can be **collapsible**: a click on a called workflow or a job hides or shows the
       rows below it.
     * A timespan left by an exception records it - :attr:`~pyTooling.Tracing.Span.Exception` - and the exception
       propagates as before. The OTLP/JSON export reports such a span with ``STATUS_CODE_ERROR``
       (:class:`~pyTooling.Tracing.OTLPStatus`); a failed span looked like a successful one.
     * A trace **reads itself back** from an OTLP/JSON document - :meth:`~pyTooling.Tracing.Trace.FromOTLPJSON`,
       :meth:`~pyTooling.Tracing.Trace.FromOTLPJSONString` and :meth:`~pyTooling.Tracing.Trace.ReadOTLPJSONFile`.
       OTLP carries no nesting, so the tree is reassembled from the flat list of spans and their ``parentSpanId``
       references, and a document holding several traces is read one trace at a time.
     * The document is validated against the new JSON schema ``OTLP-Traces-v1.0.schema.json``
       (:attr:`TraceCollection.SCHEMA_FILES <pyTooling.Tracing.TraceCollection.SCHEMA_FILES>`) before it is read, which
       needs the new extra ``pyTooling[tracing]``: every violation is a note of the
       :exc:`~pyTooling.Tracing.TracingError`, naming its position in the document. A duplicate span or attribute key,
       a set of spans that isn't a tree, and timestamps that don't fit raise a :exc:`~pyTooling.Tracing.TracingError`
       naming the field.
     * A :class:`~pyTooling.Tracing.TraceCollection` reads documents that aren't one complete trace: several traces at
       once, or only part of one. It keeps the complete traces and the **fragments** - timespans whose parent hasn't
       arrived yet - indexed by identifier, links them as further documents are added in any order, and writes itself
       back as OTLP/JSON. A fragment's root is a :class:`~pyTooling.Tracing.Fragment`, which keeps the identifiers of
       its trace and of the parent it is waiting for.
     * A missing, duplicate or cyclic trace or timespan raises a specific error:
       :exc:`~pyTooling.Tracing.TraceNotFoundError`, :exc:`~pyTooling.Tracing.SpanNotFoundError`,
       :exc:`~pyTooling.Tracing.DuplicateTraceError`, :exc:`~pyTooling.Tracing.DuplicateSpanError` and
       :exc:`~pyTooling.Tracing.SpanCycleError`. Each derives from :exc:`~pyTooling.Tracing.TracingError` and from a
       generic error of :mod:`pyTooling.Exceptions`: the new :exc:`~pyTooling.Exceptions.ElementNotFoundError` (a
       :exc:`LookupError`), :exc:`~pyTooling.Exceptions.DuplicateElementError`, or the new
       :exc:`~pyTooling.Exceptions.CycleError`. :exc:`Graph.CycleError <pyTooling.Graph.CycleError>`,
       :exc:`~pyTooling.CI.NeedDependencyCycleError` and :exc:`~pyTooling.Dependency.CircularRequirementsFileError`
       derive from :exc:`~pyTooling.Exceptions.CycleError` too.

   * :mod:`pyTooling.Packaging`

     * :func:`~pyTooling.Packaging.DescribePythonPackage` declares ``consoleScripts``, ``guiScripts`` and
       ``pytestPlugins``, each knowing the entry point group it belongs to. Previously only ``console_scripts`` was
       reachable.
     * ⚠️ A package's **short description is the first paragraph of its module doc-string**, so a package is described
       in one place instead of two. The paragraph is folded into a single line and emphasis around the whole of it is
       removed, because nothing renders ReST where a short description is displayed. Without ``description`` and without
       a module doc-string, :func:`~pyTooling.Packaging.DescribePythonPackage` raises a
       :exc:`~pyTooling.Packaging.PackagingError`; ``description`` moved behind the required parameters.
     * The module raises its own :exc:`~pyTooling.Packaging.PackagingError`, so a caller can catch what this module
       reports without catching everything derived from :exc:`~pyTooling.Exceptions.ToolingException`.
     * ⚠️ :func:`~pyTooling.Packaging.DescribePythonPackage` leaves requirements with a direct reference (``name @
       URL``) out of every extra and reports each as a critical :exc:`~pyTooling.Packaging.DirectReferenceWarning` to a
       :class:`~pyTooling.Warning.WarningCollector`: the Python Package Index rejects a package whose metadata contains
       one. Base requirements are kept. A :file:`setup.py` with such an extra must collect the warnings, otherwise
       :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` stops the build; pyTooling's own collects and prints
       them.

   * :mod:`pyTooling.Common`

     * :func:`~pyTooling.Common.getTypeName` returns the name of an object's type without its module, the counterpart
       of :func:`~pyTooling.Common.getFullyQualifiedName` for exception messages.
     * :func:`~pyTooling.Common.parseISO8601Timestamp` parses an ISO 8601 timestamp. Whether a timestamp carrying no
       UTC offset stays naive is the caller's decision, given as ``defaultTimeZone``.
     * :class:`~pyTooling.Common.StringEnum` is a :class:`~enum.StrEnum` that converts a string to the member of
       that value: :meth:`~pyTooling.Common.StringEnum.Parse` rejects a non-string with a :exc:`TypeError` and an
       unknown value with a :exc:`ValueError` listing the values it accepts, and answers a missing value with the
       member the enumeration declares as ``DEFAULT`` - an alias, so it isn't iterated - or with ``None`` where
       there is none. :class:`~pyTooling.REST.MediaType`, :class:`~pyTooling.Tracing.CI.SpanKind` and
       :class:`~pyTooling.Tracing.CI.Result` derive from it.

   * :mod:`pyTooling.LinkedList` and :mod:`pyTooling.Graph`

     * Neither module raises its own base exception any more. ``LinkedList`` gained five specific errors and
       ``Graph`` three, so 20 raise sites name what went wrong.
     * :meth:`Graph.IterateTransitiveEdges <pyTooling.Graph.BaseGraph.IterateTransitiveEdges>` names the edges a
       longer path already implies, and :meth:`~pyTooling.Graph.BaseGraph.RemoveTransitiveEdges` removes them, which
       leaves the graph's **transitive reduction**. A graph and each of its subgraphs are reduced separately.
       :meth:`~pyTooling.Graph.BaseGraph.IterateTransitiveEdgesWithPath` yields each implied edge with the path implying
       it.
       :meth:`~pyTooling.Graph.BaseGraph.AnnotateTransitiveEdges` marks them instead: an edge's
       :attr:`~pyTooling.Graph.BaseEdge.Kind` becomes :class:`~pyTooling.Graph.EdgeKind` ``Direct`` or
       ``Transitive``, and with ``keyName`` a transitive edge gets the path implying it as a key-value-pair.
     * Edges and links have a kind: :class:`~pyTooling.Graph.EdgeKind` / :class:`~pyTooling.Graph.LinkKind`,
       ``Default`` unless ``edgeKind`` / ``linkKind`` is given when they are created. A kind may be a member of an
       enumeration of the user's own.
     * The kind is a type parameter: :data:`~pyTooling.Graph.EdgeKindType` / :data:`~pyTooling.Graph.LinkKindType`, so
       ``Edge[..., MyKind, ...]`` - after ID, value and weight - types :attr:`~pyTooling.Graph.BaseEdge.Kind` as
       ``MyKind``. The field annotations name the type parameters of ``Edge``, ``Link``, ``BaseGraph``, ``Subgraph``
       and ``Graph`` in their declared order; value and weight were swapped, and some were missing.
     * :mod:`pyTooling.Graph.GraphViz` writes a graph in Graphviz' DOT language, the counterpart of
       :mod:`pyTooling.Graph.GraphML`: a :class:`~pyTooling.Graph.GraphViz.Graph` with subgraphs, nodes and edges,
       attributes with dictionary syntax, record and HTML-like labels escaped where they are written, and
       :meth:`~pyTooling.Graph.GraphViz.Graph.FromGraph` / :meth:`~pyTooling.Graph.GraphViz.Graph.FromTree` with
       conversion methods a derived class overrides.
     * :meth:`Graph.Delete <pyTooling.Graph.Graph.Delete>` deletes all subgraphs, views, components, vertices, edges
       and links of a graph and disconnects them from each other, so reference counting frees them instead of the
       cyclic garbage collector.

   * :mod:`pyTooling.Tree`

     * :meth:`Node.RemoveChild <pyTooling.Tree.Node.RemoveChild>` and
       :meth:`~pyTooling.Tree.Node.RemoveChildren` remove children from a node, the counterparts of
       :meth:`~pyTooling.Tree.Node.AddChild` and :meth:`~pyTooling.Tree.Node.AddChildren`. A removed child takes its
       subtree along and becomes the root node of its own tree, like assigning ``None`` to its
       :attr:`~pyTooling.Tree.Node.Parent`. A node, which isn't a direct child, raises the new
       :exc:`~pyTooling.Tree.NotAChildError`, which carries it in :attr:`~pyTooling.Tree.NotAChildError.Child`.
     * :meth:`Node.Delete <pyTooling.Tree.Node.Delete>` deletes a node and its subtree and disconnects the nodes from
       each other, so reference counting frees them instead of the cyclic garbage collector.

   * :mod:`pyTooling.CLIAbstraction`

     * :meth:`Program._CopyParameters <pyTooling.CLIAbstraction.Program._CopyParameters>` copies every argument set on
       a program to another instance, for a method deriving a configured variant.
     * ``formatCommandLine`` in :mod:`pyTooling.CLIAbstraction.Argument` joins arguments to one command line, escaped
       for the current platform: :func:`shlex.join` for a POSIX shell, on Windows ``subprocess.list2cmdline()`` as
       :class:`subprocess.Popen` passes them.

   * :mod:`pyTooling.Filesystem`

     * :meth:`Root.Delete <pyTooling.Filesystem.Root.Delete>` deletes a scanned directory tree: all directories,
       filenames, symbolic links and file objects, also those a collapse removed, are disconnected from each other, so
       reference counting frees them instead of the cyclic garbage collector.

   * :mod:`pyTooling.Dependency`

     * :meth:`~pyTooling.Dependency.PackageDependencyGraph.ToGraph` converts a package dependency graph into a
       :class:`pyTooling.Graph.Graph`: a vertex per package version, with its license, release time and URLs as
       key-value pairs, and an edge per dependency.
     * :class:`~pyTooling.Dependency.Python.RequirementsFile` reads a requirements file as a tree: a ``-r`` line is
       followed, every file knows its ``Parent``, its ``Root`` and its ``Hierarchy``, and ``AllRequirements`` yields the
       requirements in the order the files state them, the nearer statement winning. A cycle raises instead of being
       read once and hidden. A file two files reference is read once; the second ``-r`` line is a
       :class:`~pyTooling.Dependency.Python.RequirementsFileReference` to it. Each file read by
       :meth:`RequirementsFile.Parse <pyTooling.Dependency.Python.RequirementsFile.Parse>` measures its duration with a
       :class:`~pyTooling.Stopwatch.Stopwatch`, the files it references included:
       :attr:`~pyTooling.Dependency.Python.RequirementsFile.AnalysisDuration`.
     * :exc:`~pyTooling.Dependency.PackageIndexError` reports an HTTP error status of the package index other than ``404
       Not Found``, caused by the :exc:`~requests.HTTPError`.
     * :class:`~pyTooling.Dependency.Resolver.Resolver` resolves requirements - given directly, from a requirements file
       or from packages and their extras - into the newest matching releases of a package index, following their
       requirements and the requirements of the extras they name. It takes a
       :class:`~pyTooling.Dependency.Resolver.ResolutionStrategy` (lazy or eager), a limit (``None`` is unlimited), a
       :class:`~pyTooling.Dependency.Resolver.PreReleasePolicy` (a requirement naming a pre-release selects it also with
       pre-releases excluded) and an environment to evaluate markers against (``None`` evaluates none);
       :class:`~pyTooling.Dependency.Resolver.CurrentEnvironmentResolver` uses the running interpreter's. The result
       is a tree of :class:`~pyTooling.Dependency.Resolver.ResolvedRequirement` objects, each with the selected release
       or the reason there is none, and the selected releases are connected in the dependency graph. The downloads of
       one level run in parallel. New: :exc:`~pyTooling.Dependency.ExtraNotFoundError`,
       :class:`~pyTooling.Dependency.UnresolvedRequirementWarning`, and the critical
       :class:`~pyTooling.Dependency.PackageIndexFailureWarning` for a server error or a failed connection of the
       index. A resolution honours the current :class:`~pyTooling.Timeout.Timeout`: requirements left unresolved when
       it expires get the status :attr:`~pyTooling.Dependency.Resolver.ResolutionStatus.TimeoutExpired` and are
       reported as the critical :class:`~pyTooling.Dependency.ResolutionTimeoutWarning`.
     * The package-override file :class:`~pyTooling.Dependency.Python.LicenseOverrides` reads has a JSON schema,
       :file:`PackageOverrides-v0.1.schema.json`, shipped as a package resource and named by
       :attr:`~pyTooling.Dependency.Python.LicenseOverrides.SCHEMA_FILES`. The documentation serves it - and
       :file:`TestReport-v0.1.xsd` - under ``https://pyTooling.GitHub.io/pyTooling/Schemas/``, the schema's ``$id``,
       so an editor validates the file as it is typed.

   * :mod:`pyTooling.Configuration`

     * A configuration node answers the mapping and sequence protocols: a dictionary node's ``keys()``, ``values()``,
       ``items()`` and ``get()``, a sequence node's :func:`len` and indexing.
     * A :class:`~pyTooling.Configuration.Dictionary` is iterated by keys and by items too -
       :meth:`~pyTooling.Configuration.Dictionary.IterateKeys`, ``IterateValues()`` and ``IterateItems()``. Iterating a
       node still yields its values.

   * :mod:`pyTooling.Exceptions`

     * Common bases for the errors every data structure raises: :exc:`~pyTooling.Exceptions.DuplicateElementError`,
       :exc:`~pyTooling.Exceptions.AlreadyInHierarchyError` and :exc:`~pyTooling.Exceptions.NotInSameHierarchyError`. A
       package's own exception derives from its base exception and a common base, so one ``except`` clause catches e.g.
       all duplicates of all packages - as do the errors of :mod:`pyTooling.Graph`, :mod:`pyTooling.ControlFlow`,
       :mod:`pyTooling.CallGraph`, :mod:`pyTooling.Tree` and :mod:`pyTooling.LinkedList`.
     * Common base :exc:`~pyTooling.Exceptions.NotAChildError`: an element isn't a direct child of the element it's
       removed from. :exc:`pyTooling.Tree.NotAChildError` derives from it.
     * Common base :exc:`~pyTooling.Exceptions.InUseError`: an element is removed from a data structure, but other
       elements still use it.

   * :mod:`pyTooling.Versioning`

     * ⚠️ :class:`~pyTooling.Versioning.PythonVersion` understands the spellings :pep:`440` normalizes, and keeps them:
       ``10.0.0-pre1``, ``-preview1`` and ``c1`` are release candidates, ``10.0.0-dev``, ``.dev`` and ``dev`` are
       ``.dev0``. A parsed version is written as parsed and compares and hashes like its normal form, which
       :meth:`~pyTooling.Versioning.PythonVersion.Normalize` returns and ``Parse(..., normalize=True)`` returns
       directly. :class:`~pyTooling.Versioning.SemanticVersion` keeps the release level's spelling too. Before, ``pre``
       and ``preview`` became a local version (``10.0.0+pre1``).
     * :class:`~pyTooling.Versioning.VersionExpression` parses and matches what a requirement file writes, in four
       dialects: the neutral base, :class:`~pyTooling.Versioning.PythonVersionExpression`,
       :class:`~pyTooling.Versioning.NPMVersionExpression` and :class:`~pyTooling.Versioning.DebianVersionExpression`. A
       :class:`~pyTooling.Versioning.VersionConstraint` is one comparison and a container of the versions satisfying it,
       so membership is asked with ``in``; :pep:`440`'s ``~=`` and npm's ``^`` and ``~`` derive an upper bound. An empty
       expression matches every version. A constraint and an expression convert with ``ToVersionRange()`` where they
       describe a single interval.
     * ⚠️ A version number can carry an **epoch** - ``SemanticVersion.Parse("2:1.0.0")``,
       ``PythonVersion.Parse("2!1.0.0")`` - which orders before every other part. The separator is the class variable
       ``_EPOCH_SEPARATOR``, :attr:`~pyTooling.Versioning.Version.Epoch` reads the epoch, and ``Parts.Epoch`` says it is
       present.
     * A :class:`~pyTooling.Versioning.VersionRange` can be open at either end: a bound of ``None`` is unbounded, so
       ``>=1.0`` is expressible.
     * :class:`~pyTooling.Versioning.CalendarVersion` and its year-based classes carry a release level, a post-release,
       a development release, a build number and a postfix, as a semantic version does: ``2024.01a1``,
       ``2024.01-rc1``, ``2024.01-dev``, ``2024.01.post2.dev3``, ``2024.10.15.3``, ``2024.10.15+deadbeef`` and OSVVM's
       ``2025.06a``. A ``.`` or ``-`` may separate the release level; a letter without a number is a postfix, and the
       separator in front of a postfix is kept, so ``2025.06a`` is written ``2025.6a``. Their initializers take
       ``level``, ``number``, ``post``, ``dev``, ``hash`` and ``postfixSeparator`` as keyword parameters; :func:`str`,
       :func:`repr` and :func:`format` write the new parts.

   * Exceptions carry the object they are about, so a caller can react without parsing the message. The new
     parameters are keyword-only. Every raise knows them, so they are required; only a value that can really be
     missing defaults to ``None``.

     * :exc:`~pyTooling.Configuration.KeyNotFoundError` carries the missing key or index in
       :attr:`~pyTooling.Configuration.KeyNotFoundError.Key`.
     * :exc:`~pyTooling.Configuration.UnsupportedValueTypeError` carries the value the parser returned in
       :attr:`~pyTooling.Configuration.UnsupportedValueTypeError.Value`, its type in
       :attr:`~pyTooling.Configuration.UnsupportedValueTypeError.ValueType`. It is a :exc:`TypeError` too, as
       :exc:`~pyTooling.Configuration.KeyNotFoundError` is a :exc:`KeyError`.
     * :exc:`~pyTooling.Configuration.PathExpressionError` carries the path expression in
       :attr:`~pyTooling.Configuration.PathExpressionError.PathExpression`.
     * :exc:`~pyTooling.Dependency.ProjectNotFoundError` carries the project's name in
       :attr:`~pyTooling.Dependency.ProjectNotFoundError.ProjectName`.
     * :exc:`~pyTooling.Dependency.ReleaseNotFoundError` carries the project's name and the release's version in
       :attr:`~pyTooling.Dependency.ReleaseNotFoundError.ProjectName` and
       :attr:`~pyTooling.Dependency.ReleaseNotFoundError.Version`.
     * :exc:`~pyTooling.Dependency.PackageIndexError` carries the project's name and, for a release, its version in
       :attr:`~pyTooling.Dependency.PackageIndexError.ProjectName` and
       :attr:`~pyTooling.Dependency.PackageIndexError.Version`.
     * The warnings :exc:`~pyTooling.Dependency.UnknownLicenseWarning` and
       :exc:`~pyTooling.Dependency.ReleaseDetailsWarning` carry the release's project name and version in
       ``ProjectName`` and ``Version``, as :exc:`~pyTooling.Dependency.UnresolvedRequirementWarning` does.
     * :exc:`~pyTooling.Dependency.BrokenRequirementWarning` is the base of two warnings, each carrying what it is
       about: :exc:`~pyTooling.Dependency.UnparsableRequirementWarning` the line of a requirements file (``Line``,
       ``FilePath``, ``LineNumber``), :exc:`~pyTooling.Dependency.UndeclaredExtraWarning` the resolved requirement
       naming an extra the selected release doesn't declare (``Requirement``, ``Extra``, ``Release``). The new
       :exc:`~pyTooling.Dependency.UndeclaredExtraMarkerWarning` reports a release's requirements whose marker names
       an extra the release doesn't declare (``Release``, ``Requirements``); it was a
       :exc:`~pyTooling.Dependency.BrokenRequirementWarning`.
     * :exc:`~pyTooling.Packaging.DirectReferenceWarning` carries the requirement left out, its extra and the
       requirements file (``Requirement``, ``Extra``, ``FilePath``);
       :exc:`~pyTooling.MetaClasses.UnannotatedFieldWarning` the class' name and the fields without a type annotation
       (``ClassName``, ``FieldNames``).
     * ⚠️ :exc:`~pyTooling.Filesystem.PermissionWarning` takes a message and carries the directory that couldn't be
       read in :attr:`~pyTooling.Filesystem.PermissionWarning.Directory`, instead of taking the path as first
       parameter and returning it as ``Path``; it had no message.
     * :exc:`~pyTooling.MetaClasses.DuplicateFieldInSlotsError` carries the slot's name and the name of the class
       under construction in :attr:`~pyTooling.MetaClasses.DuplicateFieldInSlotsError.FieldName` and
       :attr:`~pyTooling.MetaClasses.DuplicateFieldInSlotsError.ClassName`.
     * :mod:`pyTooling.MetaClasses`: the new common base :exc:`~pyTooling.MetaClasses.InvalidBaseClassError` of
       :exc:`~pyTooling.MetaClasses.BaseClassWithoutSlotsError`,
       :exc:`~pyTooling.MetaClasses.BaseClassWithNonEmptySlotsError` and
       :exc:`~pyTooling.MetaClasses.BaseClassIsNotAMixinError` carries the base-class and the name of the class under
       construction (``BaseClass``, ``ClassName``); :exc:`~pyTooling.MetaClasses.UnfulfilledExpectationError`
       the class and the missing members (``IncompleteClass``, ``MissingMembers``);
       :exc:`~pyTooling.MetaClasses.IncompatibleMetaClassError` the decorated class and its meta-class
       (``DecoratedClass``, ``MetaClass``); :exc:`~pyTooling.MetaClasses.AbstractClassError` the class and the methods
       to override (``AbstractClass``, ``AbstractMethods``).
     * :mod:`pyTooling.Graph`: :exc:`~pyTooling.Graph.EdgeNotFoundError` and :exc:`~pyTooling.Graph.LinkNotFoundError`
       carry both vertices (``Source``, ``Destination``), :exc:`~pyTooling.Graph.SameGraphError` the graph
       (``Graph``), :exc:`~pyTooling.Graph.CycleError` the path closing the loop (``Path``).
     * :mod:`pyTooling.CI`: :exc:`~pyTooling.CI.NeedDependencyError` carries both elements (``Element``, ``Need``),
       :exc:`~pyTooling.CI.NeedDependencyCycleError` also the cycle (``Cycle``),
       :exc:`~pyTooling.CI.AlreadyInPipelineError` the rule (``Element``).
     * The values stay optional only where they can really be missing: a release's version of
       :exc:`~pyTooling.Dependency.NoSessionAvailableError`, :exc:`~pyTooling.Dependency.PackageIndexError` and
       :exc:`~pyTooling.Dependency.PackageIndexFailureWarning` (a request of the project itself has none), of
       :exc:`~pyTooling.Dependency.ReleaseNotFoundError` (a project without any release) and of
       :exc:`~pyTooling.Dependency.UnresolvedRequirementWarning` (an unknown project); the kind of
       :exc:`~pyTooling.ControlFlow.DuplicateBlockError` (a duplicate ID); the identifier of
       :exc:`~pyTooling.Licensing.LicenseExpressionError` (a malformed expression); the path of
       :exc:`~pyTooling.Graph.CycleError`; the element and need of :exc:`~pyTooling.CI.NeedDependencyCycleError` (a
       cycle of several needs). ``NeedDependencyError`` takes ``None`` for the elements of such a cycle,
       ``PackageIndexFailureWarning`` for the status code of a network failure, and
       :exc:`~pyTooling.Packaging.DirectReferenceWarning` for the file of a requirement from parameter
       ``additionalRequirements``.
     * :exc:`~pyTooling.CallGraph.DuplicateFunctionError` carries the function's ID (``FunctionID``),
       :exc:`~pyTooling.ControlFlow.DuplicateBlockError` the block's ID and kind (``BlockID``, ``Kind``),
       :exc:`~pyTooling.ControlFlow.DuplicateEdgeError` the edge connecting the blocks already (``ExistingEdge``).
     * :exc:`~pyTooling.LinkedList.NotInAListError` carries the node (``UnlinkedNode``);
       :exc:`~pyTooling.Tree.AlreadyInTreeError` and :exc:`~pyTooling.Tree.NotInSameTreeError` the other node
       (``OtherNode``).
     * :exc:`~pyTooling.Configuration.InterpolationError` carries the value and the position of the malformed ``$``
       (``Value``, ``Position``); :exc:`~pyTooling.Licensing.LicenseExpressionError` the expression and, for an unknown
       license, its identifier (``Expression``, ``Identifier``); :exc:`~pyTooling.Dependency.NoSessionAvailableError`
       the project's name and, for a release, its version (``ProjectName``, ``Version``);
       :exc:`~pyTooling.Dependency.RequirementsFileNotFoundError` the missing file (``FilePath``);
       :exc:`~pyTooling.Dependency.CircularRequirementsFileError` the file read again and the ``-r`` line referencing it
       (``FilePath``, ``ReferencedIn``, ``LineNumber``); :exc:`~pyTooling.Platform.UnknownPlatformError` the value
       the system reported (``UnknownValue``);
       :exc:`~pyTooling.Attributes.AttributeScopeError` the attribute and the entity (``AppliedAttribute``,
       ``Entity``).
     * A lookup that finds nothing raises an exception that is a :exc:`LookupError` too, as
       :exc:`~pyTooling.Configuration.KeyNotFoundError` is a :exc:`KeyError`:
       :exc:`~pyTooling.Dependency.ProjectNotFoundError`, :exc:`~pyTooling.Dependency.ReleaseNotFoundError`,
       :exc:`~pyTooling.Graph.EdgeNotFoundError` and :exc:`~pyTooling.Graph.LinkNotFoundError`.
       :exc:`~pyTooling.Dependency.RequirementsFileNotFoundError` is a :exc:`FileNotFoundError` too.

   .. rubric:: Breaking Changes

   * ⚠️ **The four mixin-classes of** :mod:`pyTooling.GenericPath` **are renamed to the** ``***Mixin`` **spelling**
     the rest of the package uses: ``PathMixIn`` |rarr| :class:`~pyTooling.GenericPath.PathMixin`, ``ElementMixIn``
     |rarr| :class:`~pyTooling.GenericPath.ElementMixin`, ``RootMixIn`` |rarr|
     :class:`~pyTooling.GenericPath.RootMixin` and ``SystemMixIn`` |rarr|
     :class:`~pyTooling.GenericPath.SystemMixin`. They were the last four spelled ``MixIn``, and the old names are
     gone rather than kept as aliases - the same rule the renamed exceptions follow.
   * ⚠️ :attr:`Stopwatch.Duration <pyTooling.Stopwatch.Stopwatch.Duration>`,
     :attr:`~pyTooling.Stopwatch.Stopwatch.Activity` and :attr:`~pyTooling.Stopwatch.Stopwatch.Inactivity` return a
     :class:`~datetime.timedelta` instead of a :class:`float` of seconds. Arithmetic with a number or a float format
     spec (``f"{sw.Duration:.3f}"``) raises a :exc:`TypeError`; use
     :attr:`~pyTooling.Stopwatch.Stopwatch.DurationInSeconds`, :attr:`~pyTooling.Stopwatch.Stopwatch.ActivityInSeconds`
     or :attr:`~pyTooling.Stopwatch.Stopwatch.InactivityInSeconds` for the number.
   * ⚠️ :exc:`~pyTooling.Filesystem.PermissionWarning` **takes a message and carries the directory**:
     ``PermissionWarning(path)`` becomes ``PermissionWarning(message, directory=...)``, and ``warning.Path`` becomes
     ``warning.Directory.Path``.
   * ⚠️ :attr:`Directory.ScanDuration <pyTooling.Filesystem.Directory.ScanDuration>`,
     :attr:`~pyTooling.Filesystem.Directory.AggregateDuration` and
     :attr:`LayerCake.SlicingDuration <pyTooling.Filesystem.Docker.LayerCake.SlicingDuration>` return a
     :class:`~datetime.timedelta` instead of a :class:`float` of seconds; ``.total_seconds()`` gives the number.
   * ⚠️ :attr:`Span.Duration <pyTooling.Tracing.Span.Duration>` returns a :class:`~datetime.timedelta` instead of a
     :class:`float` of seconds; use :attr:`~pyTooling.Tracing.Span.DurationInSeconds` for the number.

   * ⚠️ :meth:`~pyTooling.GenericPath.PathMixin.Parse` **reads the flavour's** ``ELEMENT_TYPE``, so its signature is
     ``Parse(path, root=None)``. A flavour outside pyTooling passing ``pathCls`` and ``elementCls`` drops them and
     declares ``ELEMENT_TYPE``.

   * ⚠️ :class:`~pyTooling.URI.Host` **rejects a host name that is** ``None`` **or empty** with a
     :exc:`ValueError`. An empty name was accepted, and ``None`` raised a :exc:`TypeError`.
     :meth:`~pyTooling.URI.URL.Parse` is unchanged.

   * ⚠️ :meth:`~pyTooling.URI.URL.Parse` **requires a scheme and a host**, and raises a
     :exc:`~pyTooling.URI.URLError` for a string that isn't a URL. A host without scheme - ``github.com``,
     ``localhost:8080`` - was parsed as a URL without scheme; write the scheme (``https://github.com``). A relative
     reference is appended to a URL with ``/``. :data:`~pyTooling.URI.URL_PATTERN` requires the scheme
     too.

   * ⚠️ **A membership test is named** ``Contains***``: ``Has***`` asks for a property of the object itself, like
     :meth:`~pyTooling.Graph.BaseGraph.HasCycle`. ``Graph.HasVertexByID`` |rarr|
     :meth:`~pyTooling.Graph.Graph.ContainsVertexByID`, ``Graph.HasVertexByValue`` |rarr|
     :meth:`~pyTooling.Graph.Graph.ContainsVertexByValue` and ``GraphMLDocument.HasKey`` |rarr|
     :meth:`~pyTooling.Graph.GraphML.GraphMLDocument.ContainsKey`, without aliases.
     :meth:`~pyTooling.Graph.GraphViz.BaseGraph.ContainsNode` is new in this release.

   * ⚠️ **An attribute's scope is enforced**: applying an attribute to a class, method or function its
     :attr:`~pyTooling.Attributes.Attribute.Scope` doesn't allow raises
     :exc:`~pyTooling.Attributes.AttributeScopeError`. Apply an attribute only where its scope allows it; pyTooling's
     own attributes keep the scope ``Any``.

   * ⚠️ **In a class not built by** :class:`~pyTooling.MetaClasses.ExtendedType`,
     :meth:`~pyTooling.Attributes.Attribute.GetFunctions` **no longer returns marked methods**;
     :meth:`~pyTooling.Attributes.Attribute.GetMethods` does.

   * ⚠️ :meth:`~pyTooling.Testing.ApplicationTestcase.RunEntrypoint` and
     :meth:`~pyTooling.Testing.ApplicationTestcase.RunModule` **merge** ``environment`` into this process's
     environment instead of replacing it; a value of ``None`` removes a variable. A program given only the variables a
     test named lost the rest - on Windows ``SystemRoot``, without which it can't open a network connection.

   * ⚠️ **32 exception classes are renamed to the** ``***Error`` **suffix**, as :pep:`8` asks for. Only
     :exc:`~pyTooling.Exceptions.ToolingException`, the package's own base exception, keeps ``Exception``. There are no
     aliases of the old names, so an ``import`` or an ``except`` clause naming one has to be updated.

   * ⚠️ **The descriptive values of** :exc:`~pyTooling.Graph.DuplicateVertexError`,
     :exc:`~pyTooling.Graph.DuplicateEdgeError`, :exc:`~pyTooling.Warning.SupervisedThreadError` **and**
     :exc:`~pyTooling.Versioning.VersionValidatorError` **are required**: ``vertexID``, ``edgeID``, ``threadName`` and
     ``version`` have no default anymore. Code raising one of them passes the value by keyword; raising one with a
     message only is a :exc:`TypeError`.

   * ⚠️ **Exceptions and warnings, which v9 defined without an initializer of their own, require their descriptive
     values** (some had an ``***Exception`` name): a message only is a :exc:`TypeError`.
     :mod:`pyTooling.Configuration`: :exc:`~pyTooling.Configuration.KeyNotFoundError` (``key``),
     :exc:`~pyTooling.Configuration.UnsupportedValueTypeError` (``value``),
     :exc:`~pyTooling.Configuration.InterpolationError` (``value``, ``position``),
     :exc:`~pyTooling.Configuration.PathExpressionError` (``pathExpression``). :mod:`pyTooling.Dependency`:
     :exc:`~pyTooling.Dependency.NoSessionAvailableError`, :exc:`~pyTooling.Dependency.ProjectNotFoundError` and
     :exc:`~pyTooling.Dependency.ReleaseNotFoundError` (``projectName``),
     :exc:`~pyTooling.Dependency.ReleaseDetailsWarning` (``projectName``, ``version``). :mod:`pyTooling.MetaClasses`:
     :exc:`~pyTooling.MetaClasses.BaseClassWithoutSlotsError`,
     :exc:`~pyTooling.MetaClasses.BaseClassWithNonEmptySlotsError` and
     :exc:`~pyTooling.MetaClasses.BaseClassIsNotAMixinError` (``baseClass``, ``className``),
     :exc:`~pyTooling.MetaClasses.DuplicateFieldInSlotsError` (``fieldName``, ``className``),
     :exc:`~pyTooling.MetaClasses.UnannotatedFieldWarning` (``className``, ``fieldNames``),
     :exc:`~pyTooling.MetaClasses.IncompatibleMetaClassError` (``decoratedClass``, ``metaClass``),
     :exc:`~pyTooling.MetaClasses.AbstractClassError` and :exc:`~pyTooling.MetaClasses.MustOverrideClassError`
     (``abstractClass``, ``abstractMethods``). :mod:`pyTooling.Platform`:
     :exc:`~pyTooling.Platform.UnknownPlatformError` and :exc:`~pyTooling.Platform.UnknownOperatingSystemError`
     (``unknownValue``). :mod:`pyTooling.Tree`:
     :exc:`~pyTooling.Tree.AlreadyInTreeError` and :exc:`~pyTooling.Tree.NotInSameTreeError` (``otherNode``).

   * ⚠️ **Class variables with constant meaning are spelled in upper case**, as ``INDENT`` and the exit codes already
     are: ``TerminalApplication.HeadLine`` |rarr| ``HEADLINE``, ``TerminalBaseApplication.Foreground`` |rarr|
     ``FOREGROUND``, ``Program._executableNames`` |rarr| ``_EXECUTABLE_NAMES``, and
     ``ApplicationTestcase._consoleScript`` and ``_runnableModule`` |rarr| ``_CONSOLE_SCRIPT`` and
     ``_RUNNABLE_MODULE``. There are no aliases: a subclass still setting an old name is no longer read, so rename it
     in the class body.

   * ⚠️ ``TerminalApplication._PrintHelp`` moved to :class:`~pyTooling.Attributes.ArgParse.ArgParseHelperMixin`, which
     owns the parsers it prints. An application calling it derives from both classes.

   * ⚠️ ``TerminalBaseApplication.PrintMissingDependencyException()`` **is renamed to**
     :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintMissingDependencyError`, after the exception it prints.
     Rename the call; there is no alias.

   * ⚠️ ``TerminalBaseApplication.ISSUE_TRACKER_URL`` **is removed**: the exception printers read the issue tracker URL
     from ``__issue_tracker_url__`` of the module set as class constant
     :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.DUNDER_MODULE`. Replace the class variable with
     :pycode:`DUNDER_MODULE = myPackage`, the package declaring the dunder variables (see :ref:`TERM/IssueTracker`).

   * ⚠️ :meth:`TerminalApplication._PrintVersion() <pyTooling.TerminalUI.TerminalApplication._PrintVersion>`
     **no longer takes a module**: it reads the dunder variables of
     :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.DUNDER_MODULE`. Set the constant and drop the module
     argument: :pycode:`self._PrintVersion(DunderModule, "myPackage")` becomes
     :pycode:`self._PrintVersion("myPackage")`. An override existing only to hand over the module can go. A module
     still passed raises a :exc:`TypeError`.

   * ⚠️ :func:`~pyTooling.Packaging.DescribePythonPackage` **raises when it can find no description**, instead of
     publishing a package without one. Either pass ``description``, or give the file named by ``sourceFileWithVersion``
     a module doc-string. The ``description`` parameter of both ``Describe***`` functions moved behind the required
     parameters, so a caller passing it positionally has to name it.

   * ⚠️ **A direct reference in an extra raises** :exc:`~pyTooling.Warning.UnhandledCriticalWarningError`, unless a
     :class:`~pyTooling.Warning.WarningCollector` collects the :exc:`~pyTooling.Packaging.DirectReferenceWarning`: a
     :file:`setup.py` whose extras contain or might contain one wraps ``setup(...)`` in ``with WarningCollector() as
     warnings:``.

   * ⚠️ **A package described with** :func:`~pyTooling.Packaging.DescribePythonPackage` **carries no** ``License ::``
     **classifier**; its license is the SPDX expression in ``license`` only. A consumer reading the license from the
     classifiers reads ``license`` instead.

   * ⚠️ :deco:`~pyTooling.Decorators.InheritDocString` **loses** ``merge``, ``summaryOnly`` **and** ``order``; it takes
     one :class:`~pyTooling.Decorators.DocStringMergeStrategy`. ``merge=True`` is ``DocStringMergeStrategy.BaseFirst``.
     The default changes with it: ``@InheritDocString(Base)`` on an entity that has a doc-string replaced it and now
     appends the base's underneath.

   * ⚠️ :class:`pyTooling.Configuration.Configuration` **takes only** ``configFile``, no ``root`` and ``parent``. A
     format implementation drops both arguments.

   * ⚠️ **A slotted secondary base-class has to be a mixin-class**, also without fields:
     :class:`~pyTooling.MetaClasses.ExtendedType` raises :exc:`~pyTooling.MetaClasses.BaseClassIsNotAMixinError`.
     Declare it with ``mixin=True`` or apply :deco:`~pyTooling.MetaClasses.mixin`.

   * ⚠️ ``slots=True`` **on a primary base-class without slots raises**
     :exc:`~pyTooling.MetaClasses.BaseClassWithoutSlotsError`: ``class B(A, slots=True)`` with ``A`` declared without
     ``slots=True``. Declare the base-class with ``slots=True``, or remove ``slots=True`` from the derived class - its
     instances keep a ``__dict__`` as before.

   * ⚠️ **A mixin-class' slot that exists already raises** :exc:`~pyTooling.MetaClasses.DuplicateFieldInSlotsError`: a
     field of the class itself, a slot of the primary inheritance line, or a slot of a second mixin-class. Rename the
     field, or drop one of the slots.

   * ⚠️ **A** ``ClassVar`` **naming a mixin-class' slot raises**
     :exc:`~pyTooling.MetaClasses.DuplicateFieldInSlotsError` at class creation. Annotating it as ``ClassVar`` is not
     the fix; rename the class variable, or drop the slot.

   * ⚠️ **Annotating** ``__weakref__`` **or** ``__dict__`` **raises an**
     :exc:`~pyTooling.MetaClasses.ExtendedTypeError`. Pass ``weakref=True`` instead of annotating ``__weakref__``; a
     class whose instances need a ``__dict__`` uses ``slots=False``.

   * ⚠️ ``len()`` **and iteration of a** :class:`~pyTooling.Tree.Node` **address its key-value-pairs**, like ``[]``
     and ``in``: :pycode:`len(node)` counts the pairs and iterating a node yields the keys. Both addressed the children
     before. Use :attr:`~pyTooling.Tree.Node.ChildCount`, :attr:`~pyTooling.Tree.Node.Children` or
     :meth:`~pyTooling.Tree.Node.GetChildren` instead.

   * ⚠️ :class:`~pyTooling.Tree.Node` **takes two type parameters instead of four**: ``Node[IDType, ValueType]``.
     Its key-value-pairs come from :class:`~pyTooling.DataModel.KeyValuePairsMixin`, keys are
     :class:`~typing.Hashable` and values :data:`~typing.Any`. ``Node[a, b, c, d]`` raises a :exc:`TypeError`; drop the
     last two arguments. Key-value-pairs given as anything but a mapping raise a :exc:`TypeError`.

   * ⚠️ **The elements of** :mod:`pyTooling.Graph` **take their key-value-pairs from**
     :class:`~pyTooling.DataModel.KeyValuePairsMixin`: keys are :class:`~typing.Hashable`, values :data:`~typing.Any`.
     The type parameters for keys and values are removed and the kinds of edges and links are type parameters:
     :class:`~pyTooling.Graph.Graph` takes 11 instead of 23, :class:`~pyTooling.Graph.Vertex` and
     :class:`~pyTooling.Graph.Subgraph` 11 instead of 17, :class:`~pyTooling.Graph.View` and
     :class:`~pyTooling.Graph.Component` 11 instead of 19, :class:`~pyTooling.Graph.Edge` and
     :class:`~pyTooling.Graph.Link` 4 instead of 5; adapt every subscript. The 16 ``***DictKeyType`` and
     ``***DictValueType`` type variables are removed. Key-value-pairs given as anything but a mapping raise a
     :exc:`TypeError`.

   * ⚠️ **Iterating a** :class:`~pyTooling.Graph.Graph` **yields its keys**, like ``len()`` already counted its
     key-value-pairs. It yielded the vertices without an ID, followed by the IDs - not the vertices - of the others.
     Use :meth:`~pyTooling.Graph.BaseGraph.IterateVertices`.

   * ⚠️ **The kind of an edge or link precedes** ``keyValuePairs`` in :meth:`~pyTooling.Graph.Vertex.EdgeToVertex`,
     ``EdgeFromVertex``, ``LinkToVertex``, ``LinkFromVertex`` and the constructors of :class:`~pyTooling.Graph.Edge` and
     :class:`~pyTooling.Graph.Link`: a key-value mapping passed positionally lands in the kind. Pass ``keyValuePairs``
     by keyword.

   * ⚠️ **Iterating a** :class:`~pyTooling.Tracing.Trace`, :class:`~pyTooling.Tracing.Span` **or**
     :class:`~pyTooling.Tracing.Event` **yields the attribute keys**;
     :meth:`~pyTooling.Tracing.TraceElement.IterateAttributes` yields the :pycode:`(key, value)` pairs the iteration
     yielded before.

   * ⚠️ :meth:`Project.UpdateDetailsFromPyPIJSON <pyTooling.Dependency.Python.Project.UpdateDetailsFromPyPIJSON>`
     **reports a release whose version it can't parse as an** :exc:`~pyTooling.Dependency.UnsupportedVersionWarning`,
     a critical warning naming the project and the version number, e.g. pytz' ``2004d``. It printed a line to the
     console instead. The release is still skipped, but without a :class:`~pyTooling.Warning.WarningCollector`, reading
     such a project raises :exc:`~pyTooling.Warning.UnhandledCriticalWarningError`.

   * ⚠️ :exc:`~pyTooling.Dependency.BrokenRequirementWarning` **(with its derived warnings) and**
     :exc:`~pyTooling.Dependency.ReleaseDetailsWarning` **are critical warnings.** Without a
     :class:`~pyTooling.Warning.WarningCollector`, :meth:`RequirementsFile.Parse
     <pyTooling.Dependency.Python.RequirementsFile.Parse>`, reading a release's details, downloading a project's
     release details and the :class:`~pyTooling.Dependency.Resolver.Resolver` raise
     :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` (the warning is its ``__cause__``) instead of dropping the
     warning silently. Wrap such a call in a collector and handle the warnings it returns.

   * ⚠️ :exc:`~pyTooling.Exceptions.ExceptionBase` **has no** ``message`` **field anymore**. Read the message with
     ``str(ex)`` or the new read-only property :attr:`~pyTooling.Exceptions.ExceptionBase.Message`.
   * ⚠️ :class:`~pyTooling.Dependency.Python.RequirementsFile` **is read by**
     :meth:`RequirementsFile.Parse <pyTooling.Dependency.Python.RequirementsFile.Parse>`: ``RequirementsFile(path)``
     |rarr| ``RequirementsFile.Parse(path)``. The initializer reads no file anymore; it takes the path, the
     requirements and referenced files as ``entries``, and a keyword-only ``parent``, so a tree can be built by hand.
     A requirements file given in ``entries`` joins the tree; one referenced by another file already raises
     :exc:`~pyTooling.Dependency.AlreadyInRequirementsTreeError`.

   * ⚠️ **The extra** ``pypi`` **is renamed to** ``dependencies``: ``pip install pyTooling[pypi]`` |rarr|
     ``pip install pyTooling[dependencies]``, also in requirements files. There is no alias; pip installs a package
     without an extra it doesn't declare, warning only, so :mod:`pyTooling.Dependency.Python` then raises
     :exc:`~pyTooling.Exceptions.MissingDependencyError` on import.

   * ⚠️ **A program found in** ``PATH`` **is the full path** in :attr:`~pyTooling.CLIAbstraction.Program.Path` and as
     the first item of :meth:`~pyTooling.CLIAbstraction.Program.ToArgumentList`, e.g. ``/usr/bin/git`` instead of
     ``git``.

   * ⚠️ ``str()`` **of a** :class:`~pyTooling.CLIAbstraction.Program` **or an argument is a command line escaped for the
     platform**, instead of every argument in double quotes. Code parsing or comparing that text adapts to it;
     :meth:`~pyTooling.CLIAbstraction.Program.ToArgumentList` returns the arguments as a list.

   * ⚠️ ``SemanticVersion.Parse("1.0a1")`` **is written** ``1.0.a1``, as parsed, not ``1.0.alpha1``. A version
     constructed without a spelling is written as before.

   * ⚠️ **A dev or post part counts when it's present**: ``1.0.dev0 == 1.0`` and ``1.0.post0 == 1.0`` are ``False``, as
     :pep:`440` orders them.

   * ⚠️ **A release level without a number is a pre-release**: ``SemanticVersion.Parse("1.0.0-alpha")`` was a final
     release with the postfix ``alpha``; it is ``1.0.0.alpha0``.

   * ⚠️ **Every member of** ``pyTooling.Versioning.Parts`` **has a new value**: ``Epoch = 1`` takes the lowest bit, so
     each of the other members doubled. Code using the members by name is unaffected; a persisted ``Parts`` value, or a
     comparison against a literal, has to be re-read.

   * ⚠️ :meth:`VersionRange.__and__ <pyTooling.Versioning.VersionRange.__and__>` **no longer includes bounds the
     operands exclude** - see *Bug Fixes*.

   * ⚠️ **The third numeric part of a** :class:`~pyTooling.Versioning.YearMonthVersion`,
     :class:`~pyTooling.Versioning.YearWeekVersion` **or** :class:`~pyTooling.Versioning.YearReleaseVersion` **is its
     build number**: ``YearMonthVersion.Parse("2024.10.15")`` raised a :exc:`ValueError`; it is build 15 of
     ``2024.10``. Parse a date with :class:`~pyTooling.Versioning.YearMonthDayVersion`.

   * ⚠️ **A calendar version compares and hashes every part**, see *Bug Fixes*: ``2025.06a == 2025.06`` is
     ``False``. Code comparing only the numbers compares :attr:`~pyTooling.Versioning.CalendarVersion.Year` and
     :attr:`~pyTooling.Versioning.YearMonthVersion.Month`.

   * ⚠️ **A postfix makes a version newer**, see *Bug Fixes*: ``1.2.3 < 1.2.3+build.5``. Code expecting both to sort
     alike drops the postfix before comparing.

   * ⚠️ **An** :class:`~pyTooling.Attributes.ArgParse.OptionalValuedFlag.OptionalValuedFlag` **passes a string or**
     ``None`` **instead of a boolean** - see *Bug Fixes*. The option given without a value passes ``defaultValue``, an
     empty string by default, which is false: test ``args.color is not None`` to ask whether the option was given.
   * ⚠️ ``SemanticVersion.Parse("v2.0.0-rc.1")`` **is release candidate 1**, not release candidate 0 with the postfix
     ``1`` - see *Bug Fixes*.
   * ⚠️ ``SemanticVersion.Parse("1.2.3foo")`` **raises** :exc:`ValueError` instead of returning ``1.2`` with the postfix
     ``3foo``; so do ``1.2.3_x`` and a fifth number (``1.2.3.4.5``) - see *Bug Fixes*. Separate a postfix by ``.``,
     ``-`` or ``+``: ``1.2.3.foo``, ``1.2.3-1``, ``1.2.3+5``.

   .. rubric:: Changes

   * :mod:`pyTooling.TerminalUI` imports without colorama: the color palette
     :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.FOREGROUND` holds empty strings then, so a terminal
     application writes uncolored text. Importing the module raised :exc:`~pyTooling.Exceptions.MissingDependencyError`
     without the ``terminal`` extra.
   * ⚠️ Class variables with constant meaning, set in the class body or once per class from a class keyword argument,
     are spelled in upper case. Besides the public ones listed under *Breaking Changes*: the patterns and names of
     :mod:`pyTooling.CLIAbstraction`'s argument classes (``_PATTERN``, ``_NAME``, ``_VALUE_PATTERN``,
     ``_FALSE_PATTERN``, ``_PATTERN_WITH_VALUE``), ``Attribute._SCOPE``, ``GraphMLDocument._XML_NS`` and ``_XSI``, and
     ``ProcessInformation._PROCESS_STATUS_FILE`` and ``_PAGE_SIZE``.
   * ⚠️ :exc:`~pyTooling.Exceptions.ExceptionBase` hands its message to :exc:`Exception`, so ``args`` is
     ``(message, )`` and :func:`repr` shows it, as for any Python exception. ``args`` was empty. The ``message`` field
     and the :meth:`~object.__str__` override returning it are removed: the read-only property
     :attr:`~pyTooling.Exceptions.ExceptionBase.Message` returns ``args[0]``, and ``str(ex)`` is Python's own.
   * :exc:`~pyTooling.Exceptions.MissingDependencyError` is a :exc:`~pyTooling.Exceptions.ToolingException` too, not
     only an :exc:`ImportError`: ``except ToolingException`` catches a missing optional dependency now as well, and
     :attr:`~python:ImportError.name` is the missing package. ``except ImportError`` catches it as before.
   * ⚠️ An attribute's scope is checked when the decorator runs (:ghissue:`384`); a function defined in a class body is
     recognized as a method by its qualified name, for any class. It was accepted silently and registered in a list the
     scope said it could never hold. :attr:`~pyTooling.Attributes.Attribute.Scope` is an instance property, and
     :meth:`~pyTooling.Attributes.Attribute.GetAttributes` honours ``includeSubClasses=False``.
   * ⚠️ An attribute applied to a method files it under *methods* when the decorator runs, recognized by its qualified
     name, instead of under *functions* until :class:`~pyTooling.MetaClasses.ExtendedType` moved it - a search through
     every function the attribute marks, per method. In a class not built by ``ExtendedType``,
     :meth:`~pyTooling.Attributes.Attribute.GetMethods` finds the method now, and
     :meth:`~pyTooling.Attributes.Attribute.GetFunctions` no longer does.
   * ⚠️ **A package's license is stated as an SPDX expression only; no** ``License ::`` **classifier is added.**
     setuptools deprecated them, and the expression was already there - ``license`` has always been filled from
     :attr:`~pyTooling.Licensing.License.SPDXIdentifier`. A classifier passed by the caller is kept, because it is their
     statement, and reported on the console.
   * 339 f-strings that interpolate nothing lost their ``f`` prefix, across 33 modules.
   * An edge joining two components of a :class:`~pyTooling.Graph.Graph` moves the smaller component's vertices into the
     larger one. It moved the destination's vertices into the source's component whatever their sizes, so an edge from
     a new vertex into a big component moved the whole component: building a graph of 10000 vertices from an edge
     list took 633 ms, now 55 ms; 10000 calls of :meth:`~pyTooling.Graph.Vertex.EdgeFromNewVertex` 1830 ms, now 39 ms.
     So the component kept is the larger one, not always the source's; of two of equal size, still the source's. The
     other one is dropped with its name and key-value pairs, as before.
   * ⚠️ ``str()`` of a :class:`~pyTooling.CLIAbstraction.Program` or an argument is a command line escaped for the
     current platform. It put each argument in double quotes without escaping the quotes inside: the two arguments
     ``-m`` and ``a "b" c`` came out as ``"-m" "a "b" c"``. Now they are ``-m 'a "b" c'`` for a POSIX shell and ``-m "a
     \"b\" c"`` on Windows. ``repr()`` is a Python literal with strings in double quotes.
   * :mod:`pyTooling.MetaClasses` imports :data:`~pyTooling.Attributes.TAttr` and
     :data:`~pyTooling.Attributes.TAttributeFilter` from :mod:`pyTooling.Attributes`. It declared its own copies, and
     its filter was a union of attribute *instances*, while the predicate of ``GetMethodsWithAttributes`` takes
     attribute classes.
   * ⚠️ A secondary base-class built by :class:`~pyTooling.MetaClasses.ExtendedType` with ``slots=True``, but without
     ``mixin=True``, raises :exc:`~pyTooling.MetaClasses.BaseClassIsNotAMixinError`, which was declared but never
     raised. One with fields raised :exc:`~pyTooling.MetaClasses.BaseClassWithNonEmptySlotsError`, one without fields
     was accepted. A plain class with non-empty ``__slots__`` still raises
     :exc:`~pyTooling.MetaClasses.BaseClassWithNonEmptySlotsError`.
   * The four methods writing a :mod:`pyTooling.Graph.GraphML` element are abstract in its base-class
     :class:`~pyTooling.Graph.GraphML.Base`. They raised a bare :exc:`NotImplementedError` when called, so a derived
     class missing one could be instantiated. An element that is never written as a single tag, or never with an
     opening and a closing tag, says so in the :exc:`NotImplementedError` of the other methods, as
     :class:`~pyTooling.Graph.GraphML.Subgraph` already did.
   * :class:`~pyTooling.MetaClasses.ExtendedType` checks that every base-class of a slotted class or mixin-class uses
     ``__slots__`` without walking the whole hierarchy, when each direct base-class is a slotted class or mixin-class
     built by ``ExtendedType`` (or :class:`~typing.Generic`): those passed the same check when they were created. A
     class below a hierarchy of depth 6 computes its slots in 7.6 µs instead of 10.7 µs on Python 3.14.
   * :class:`~pyTooling.MetaClasses.ExtendedType` finds out whether a class' ``__new__`` is the replacement an abstract
     base-class put in place without raising and catching an :exc:`AttributeError`. It ran for every class; creating
     one takes 0.4 µs less on Python 3.14, 0.3 µs on 3.13.

   * :mod:`pyTooling.Decorators`

     * Reading a :deco:`~pyTooling.Decorators.readonly` property runs :class:`property`'s own ``__get__``. The
       ``__get__`` overloads telling a type checker the getter's return type are declared under
       :data:`~typing.TYPE_CHECKING` only; at runtime, they put a Python-level method call into every read. A read
       takes 41 ns instead of 189 ns on Python 3.14, 27 ns instead of 123 ns on 3.13; a :class:`property` 14 ns.

   * :class:`~pyTooling.MetaClasses.ExtendedType` scans the members of the base-classes for an implementation of an
     inherited abstract method only if a base-class has abstract methods, and looks at a member's marker only if its
     name is one of them. It scanned every member of every base-class for every new class. Over pyVHDLModel's 412
     classes, the abstract-method check took 2.2 ms, now 0.95 ms.

   * :class:`~pyTooling.MetaClasses.ExtendedType` compiles a textual annotation once per distinct text. It compiled
     every string annotation of every class anew - under ``from __future__ import annotations`` that is every
     annotation - although the same text recurs throughout a model (``Nullable[str]``). The code object is cached and
     evaluated in the namespaces of each class being created, as before. Resolving a text seen before takes 1.0 µs
     instead of 11.4 µs (Python 3.14), and creating a class with postponed annotations takes 26 to 59 % less time.

   * :mod:`pyTooling.Filesystem`

     * ⚠️ :attr:`Directory.ScanDuration <pyTooling.Filesystem.Directory.ScanDuration>`,
       :attr:`~pyTooling.Filesystem.Directory.AggregateDuration` and
       :attr:`LayerCake.SlicingDuration <pyTooling.Filesystem.Docker.LayerCake.SlicingDuration>` store the stopwatch's
       :class:`~datetime.timedelta`, which prints as hours, minutes and seconds. They returned seconds as a
       :class:`float`.
     * :attr:`Element.Path <pyTooling.Filesystem.Element.Path>` is an abstract property, so
       :class:`~pyTooling.Filesystem.Element` and a derived class without its own ``Path`` raise an
       :exc:`~pyTooling.MetaClasses.AbstractClassError` when instantiated. The property raised a
       :exc:`NotImplementedError` only when read.
     * :meth:`File.ToTree <pyTooling.Filesystem.File.ToTree>` converts a file storage object to a tree node, like
       the other filesystem elements: the node references the file object and carries its kind and size. With it,
       :meth:`Base.ToTree <pyTooling.Filesystem.Base.ToTree>` is an abstract method; a derived class without its own
       ``ToTree`` raises an :exc:`~pyTooling.MetaClasses.AbstractClassError` when instantiated, instead of a
       :exc:`NotImplementedError` when called.

   * :mod:`pyTooling.Attributes.ArgParse`

     * ⚠️ ``_PrintHelp`` is a method of :class:`~pyTooling.Attributes.ArgParse.ArgParseHelperMixin`, the mixin-class
       owning the parsers it prints, instead of :class:`~pyTooling.TerminalUI.TerminalApplication`; it writes through
       ``TerminalApplication``'s ``Write***`` methods.

   * :mod:`pyTooling.Common`

     * :func:`~pyTooling.Common.getResourceFile` and :func:`~pyTooling.Common.readResourceFile` import
       :mod:`importlib.resources` when called, not when :mod:`pyTooling.Common` is imported. Every pyTooling package
       imports :mod:`pyTooling.Common`: importing :mod:`pyTooling.Common` takes 8.3 ms less (Python 3.15), importing
       :mod:`pyTooling.Graph`, :mod:`pyTooling.Tree` or :mod:`pyTooling.Versioning` 6.4 to 7.4 ms less.
     * :func:`~pyTooling.Common.getResourceFile` and :func:`~pyTooling.Common.readResourceFile` take the file name as
       a :class:`~pathlib.Path` too, as the ``SCHEMA_FILES`` mappings state it.

   * :mod:`pyTooling.Configuration`

     * ⚠️ :class:`pyTooling.Configuration.Configuration` takes only ``configFile``. A configuration is the root node, so
       it initializes :class:`~pyTooling.Configuration.Node` as one itself: its root is itself, and it has no parent.
     * A configuration node's length is its raw node's length, not a copy taken at construction.

   * :mod:`pyTooling.Decorators`

     * ⚠️ :deco:`~pyTooling.Decorators.InheritDocString` takes one ``strategy`` argument of the new
       :class:`~pyTooling.Decorators.DocStringMergeStrategy`, replacing the ``merge``, ``summaryOnly`` and ``order``
       parameters. A new strategy inherits just the base-class' summary. The default, ``BaseLast``, appends the
       base-class' doc-string below the entity's own.
     * :deco:`~pyTooling.Decorators.InheritDocString` imports :func:`inspect.cleandoc` when it decorates, so importing
       :mod:`pyTooling.Decorators` doesn't load :mod:`inspect`. Importing :mod:`pyTooling.Common` takes another 4.7 ms
       less (Python 3.15), importing :mod:`pyTooling.Graph`, :mod:`pyTooling.Tree` or :mod:`pyTooling.Versioning` 2.8
       to 3.3 ms less.

   * :mod:`pyTooling.Dependency`

     * ⚠️ The extra installing what :mod:`pyTooling.Dependency.Python` and :mod:`pyTooling.Dependency.Resolver` import
       (aiohttp, packaging, requests) is named ``dependencies``, after the feature it serves, like ``diagram``,
       ``terminal`` and ``yaml``. It was named ``pypi``, after the index it reads.
     * ⚠️ A release version the parser can't read is reported as a critical
       :exc:`~pyTooling.Dependency.UnsupportedVersionWarning`, carrying ``ProjectName`` and ``Version``, instead of a
       line written by :func:`print`. The release is still skipped.
     * ⚠️ :exc:`~pyTooling.Dependency.BrokenRequirementWarning` (and so
       :exc:`~pyTooling.Dependency.UnparsableRequirementWarning` and
       :exc:`~pyTooling.Dependency.UndeclaredExtraWarning`) and :exc:`~pyTooling.Dependency.ReleaseDetailsWarning`
       derive from :class:`~pyTooling.Warning.CriticalWarning`: a requirement left out of a requirements file or a
       resolution, and a release dropped from a project, went unnoticed without a collector.
       :exc:`~pyTooling.Dependency.UnknownLicenseWarning` stays non-critical, and so does
       :exc:`~pyTooling.Dependency.UndeclaredExtraMarkerWarning`: a requirement under an extra its release doesn't
       declare is a defect of third-party metadata, which pip doesn't install either.
       :meth:`Project.DownloadReleaseDetails <pyTooling.Dependency.Python.Project.DownloadReleaseDetails>` without a
       collector raises for the first release it can't read once every download finished, and drops no release then.
     * :meth:`PythonPackageIndex.DownloadProject <pyTooling.Dependency.Python.PythonPackageIndex.DownloadProject>`
       downloads a project once and returns the same project for every later lookup, also for another spelling of its
       name; a project the index doesn't know is remembered
       (:attr:`~pyTooling.Dependency.Python.PythonPackageIndex.UnknownProjects`) and raises
       :exc:`~pyTooling.Dependency.ProjectNotFoundError` again without a request. It created a new project and
       downloaded it again on every call.

   * :mod:`pyTooling.GenericPath`

     * ⚠️ ``PathMixin``, ``ElementMixin``, ``RootMixin`` and ``SystemMixin`` were spelled ``***MixIn``.

   * :mod:`pyTooling.Graph`

     * ⚠️ The elements take their key-value-pairs from :class:`~pyTooling.DataModel.KeyValuePairsMixin` instead of each
       defining the same dictionary methods, so the key and value type parameters are gone.
     * ⚠️ Iterating a :class:`~pyTooling.Graph.Graph` yields its keys, like every element with key-value-pairs.
     * ⚠️ An edge or link takes its kind as a parameter before ``keyValuePairs``: ``edgeKind`` / ``linkKind`` in
       ``EdgeToVertex``, ``EdgeFromVertex``, ``LinkToVertex`` and ``LinkFromVertex``, ``kind`` in the constructors of
       :class:`~pyTooling.Graph.Edge` and :class:`~pyTooling.Graph.Link`.

   * :mod:`pyTooling.Graph.GraphML`

     * An attribute value is escaped with :meth:`str.translate` instead of :func:`xml.sax.saxutils.escape`, with the
       same result. Importing :mod:`xml.sax.saxutils` loaded :mod:`urllib.request` and with it :mod:`ssl`,
       :mod:`http.client` and :mod:`email`: importing :mod:`pyTooling.Graph.GraphML` takes 27 ms less (Python 3.15),
       24 instead of 52 ms.

   * :mod:`pyTooling.MetaClasses`

     * ⚠️ Annotating ``__weakref__`` or ``__dict__`` raises an :exc:`~pyTooling.MetaClasses.ExtendedTypeError`. Both
       became slots silently: a ``__dict__`` slot accepted any attribute on an instance again, and a ``__weakref__``
       slot is requested with ``weakref=True`` now.
     * :class:`~pyTooling.MetaClasses.ExtendedType` binds an annotated class variable before
       :meth:`~object.__init_subclass__` runs. A derived class overriding a class variable with an annotation was
       invisible to that hook, which read the inherited value.

   * :mod:`pyTooling.Packaging`

     * :const:`~pyTooling.Packaging.DEFAULT_PY_VERSIONS` is 3.11 to 3.15, the maintained CPython versions - 3.10 reaches
       its end of life in October 2026, 3.15 was released in October 2026. A package not stating ``pythonVersions`` gets
       ``python_requires >=3.11`` and a classifier for each of them.

   * :mod:`pyTooling.Platform`

     * FreeBSD is a supported platform: ``IsNativeFreeBSD`` no longer implies x86-64, AArch64 is recognized, and
       ``GetMemoryUsage`` reports the resident size through :func:`resource.getrusage`.
     * :exc:`~pyTooling.Platform.UnknownPlatformError` is the base-class of three specific errors:
       :exc:`~pyTooling.Platform.UnknownOperatingSystemError` (:data:`os.name`),
       :exc:`~pyTooling.Platform.UnknownEnvironmentError` (the platform on Windows, :data:`sys.platform` on POSIX) and
       :exc:`~pyTooling.Platform.UnknownArchitectureError` (the processor architecture).
       :class:`~pyTooling.Platform.Platform` raises them instead of the base-class. ⚠️
       :exc:`~pyTooling.Platform.UnknownOperatingSystemError`, so far a :exc:`~pyTooling.Platform.PlatformError`
       without data, takes ``unknownValue`` and adds the debugging notes.

   * :mod:`pyTooling.Stopwatch`

     * ⚠️ :attr:`Stopwatch.Duration <pyTooling.Stopwatch.Stopwatch.Duration>`,
       :attr:`~pyTooling.Stopwatch.Stopwatch.Activity` and :attr:`~pyTooling.Stopwatch.Stopwatch.Inactivity` return a
       :class:`~datetime.timedelta`, which prints and formats as hours, minutes and seconds - the type a data model
       stores a measured duration as. The new :attr:`~pyTooling.Stopwatch.Stopwatch.DurationInSeconds`,
       :attr:`~pyTooling.Stopwatch.Stopwatch.ActivityInSeconds` and
       :attr:`~pyTooling.Stopwatch.Stopwatch.InactivityInSeconds` return the :class:`float` of seconds the three
       returned before. A stopped stopwatch computes its :class:`~datetime.timedelta` once.

   * :mod:`pyTooling.TerminalUI`

     * ⚠️ :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintMissingDependencyError` is named after the exception
       it prints, :exc:`~pyTooling.Exceptions.MissingDependencyError`; it was ``PrintMissingDependencyException()``.
     * ⚠️ An application names the module declaring its dunder variables once, as class constant
       :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.DUNDER_MODULE` (``None`` by default). The exception
       printers read ``__issue_tracker_url__`` from it - the constant or the variable being ``None``, no invitation to
       report a bug is printed - and the class variable ``ISSUE_TRACKER_URL`` is removed, so the version information
       and a bug report can't name different URLs.
     * ⚠️ :meth:`~pyTooling.TerminalUI.TerminalApplication._PrintVersion` reads the same constant instead of a module
       parameter; its output is unchanged. Without a module, copyright, license, author and version are reported as
       not set, as for a module lacking them.

   * :mod:`pyTooling.Testing`

     * ⚠️ :class:`~pyTooling.Testing.ApplicationTestcase` handed a test's ``environment`` to the program as its whole
       environment, so every caller wrote ``{**environ, ...}``. The variables it names are set, ``None`` removes one,
       the rest is inherited.

   * :mod:`pyTooling.Tracing`

     * ⚠️ :attr:`Span.Duration <pyTooling.Tracing.Span.Duration>` returns a :class:`~datetime.timedelta`, as
       :attr:`Stopwatch.Duration <pyTooling.Stopwatch.Stopwatch.Duration>` does; the new
       :attr:`~pyTooling.Tracing.Span.DurationInSeconds` returns the :class:`float` of seconds it returned before,
       with the nanoseconds a performance counter measured.
     * :meth:`Span.Format() <pyTooling.Tracing.Span.Format>` and :meth:`Trace.Format() <pyTooling.Tracing.Trace.Format>`
       show ``--`` for a timespan that never started. They raised a :exc:`TypeError`, so one span that was never entered
       made the whole trace unprintable. :attr:`~pyTooling.Tracing.Span.Duration` still raises.

   * :mod:`pyTooling.Tree`

     * ⚠️ ``len()`` and iteration of a :class:`~pyTooling.Tree.Node` address its key-value-pairs; the new
       :attr:`~pyTooling.Tree.Node.ChildCount` and :attr:`~pyTooling.Tree.Node.Children` address the children.
     * ⚠️ A :class:`~pyTooling.Tree.Node` takes its key-value-pairs from
       :class:`~pyTooling.DataModel.KeyValuePairsMixin`, so its key and value type parameters are gone.

   * :mod:`pyTooling.Versioning`

     * ⚠️ A two-part calendar version - :class:`~pyTooling.Versioning.YearMonthVersion`,
       :class:`~pyTooling.Versioning.YearWeekVersion`, :class:`~pyTooling.Versioning.YearReleaseVersion` - reads a
       third numeric part as its build number, as a fourth one is the build number of a three-part version:
       ``2024.10.15`` is build 15 of ``2024.10``. It was rejected; a fourth numeric part still is.

   * General

     * ⚠️ Membership tests are named ``Contains***``; ``Has***`` checks a property or feature of an object.
     * ⚠️ 32 exception classes carry the ``***Error`` suffix; ``***Exception`` is reserved for a package's own base
       exception, :exc:`~pyTooling.Exceptions.ToolingException`.
     * ⚠️ :exc:`~pyTooling.Graph.DuplicateVertexError`, :exc:`~pyTooling.Graph.DuplicateEdgeError`,
       :exc:`~pyTooling.Warning.SupervisedThreadError` and :exc:`~pyTooling.Versioning.VersionValidatorError` require
       their descriptive value, as every raise in pyTooling passes it; it defaulted to ``None``.
     * ⚠️ 19 exceptions and warnings, which v9 defined without an initializer of their own, require their
       descriptive values; a message only is a :exc:`TypeError`.

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Attributes.ArgParse.KeyValueFlag`

     * :class:`~pyTooling.Attributes.ArgParse.KeyValueFlag.NamedKeyValuePairsArgument`,
       :class:`~pyTooling.Attributes.ArgParse.KeyValueFlag.ShortKeyValueFlag` and
       :class:`~pyTooling.Attributes.ArgParse.KeyValueFlag.LongKeyValueFlag` parsed no key-value pair: they passed the
       parameterization of a boolean flag to :mod:`argparse`, so ``-Dkey=value`` left ``-key=value`` unprocessed and the
       handler received ``True``. The new action
       :class:`~pyTooling.Attributes.ArgParse.KeyValueFlag.KeyValuePairsAction` adds every ``key=value`` to a
       dictionary, which the handler receives (``None`` without the option); a key without ``=`` has the value ``None``.
       A new parameter ``metaName`` names the value in the help page (default ``KEY=VALUE``).

   * :mod:`pyTooling.Attributes.ArgParse.OptionalValuedFlag`

     * ⚠️ :class:`~pyTooling.Attributes.ArgParse.OptionalValuedFlag.OptionalValuedFlag`,
       :class:`~pyTooling.Attributes.ArgParse.OptionalValuedFlag.ShortOptionalValuedFlag` and
       :class:`~pyTooling.Attributes.ArgParse.OptionalValuedFlag.LongOptionalValuedFlag` parsed no value: they passed
       the parameterization of a boolean flag to :mod:`argparse`, so ``--color`` passed ``True`` and ``--color=red``
       was an error. The handler receives the value (``--color=red`` or ``--color red``), the new parameter
       ``defaultValue`` for the option without a value (default ``""``), or ``None`` without the option. A new
       parameter ``metaName`` names the value in the help page (default ``VALUE``).

   * :mod:`pyTooling.Cartesian2D`, :mod:`pyTooling.Cartesian3D`

     * :meth:`LineSegment2D.AngleTo <pyTooling.Cartesian2D.LineSegment2D.AngleTo>` and
       :meth:`LineSegment3D.AngleTo <pyTooling.Cartesian3D.LineSegment3D.AngleTo>` raised :exc:`ZeroDivisionError` for
       a line segment of length 0. They raise :exc:`ValueError` now.
     * ``AngleTo`` of two parallel line segments raised :exc:`ValueError` (``math domain error``), when the cosine of
       the angle rounded to a value above 1 or below -1 - ``(0, 0, 0) → (1, 1, 1)`` and ``(0, 0, 0) → (2, 2, 2)``, for
       example - or returned up to ``2.1e-08`` instead of 0. The angle is computed with :func:`math.atan2` now.

   * :mod:`pyTooling.Cartesian2D.Shapes`

     * A :class:`~pyTooling.Cartesian2D.Shapes.Rectangle` accepted a parallelogram, and a
       :class:`~pyTooling.Cartesian2D.Shapes.Square` a rhombus: the constructor raised only if all four angles between
       consecutive edges were 0. It requires four inner angles of 90 |degree| now.
     * A rectangle or square with floating-point corners - rotated by 3 |degree|, for example - was rejected: the edge
       lengths were compared exactly and differed in the last digit. Lengths and angles are compared with
       :func:`math.isclose` now.
     * Two consecutive corners at the same point raised :exc:`ZeroDivisionError` instead of :exc:`ValueError`.

   * :mod:`pyTooling.CLIAbstraction`

     * A program in dry-run mode raised an :exc:`AttributeError` instead of skipping a missing executable or a
       process start: ``LogDryRun`` was called, but defined nowhere.
       :meth:`~pyTooling.CLIAbstraction.Program.LogDryRun` records the skipped action in
       :attr:`~pyTooling.CLIAbstraction.Program.DryRunMessages`; a derived class may override it to write the message.
     * ⚠️ A program searched in ``PATH`` kept the bare executable name, not the path it was found at. A variant built
       with ``executablePath=program.Path`` raised :exc:`~pyTooling.CLIAbstraction.CLIAbstractionError`, unless the
       working directory had a file of that name. :attr:`~pyTooling.CLIAbstraction.Program.Path` and the first item of
       :meth:`~pyTooling.CLIAbstraction.Program.ToArgumentList` are the full path now.

   * :mod:`pyTooling.Configuration`

     * A key stated without a value - ``key:`` in YAML, ``null`` in JSON - raised
       :exc:`~pyTooling.Configuration.UnsupportedValueTypeError`. It reads as ``None`` now, and a variable referencing
       it raises :exc:`~pyTooling.Configuration.PathExpressionError` instead of being replaced by ``"None"``.
     * An empty YAML file crashed instead of reading as an empty configuration: the ``None`` the YAML reader returns for
       it was read as a mapping.
     * ``..`` above a configuration's root crashed with an :exc:`AttributeError`, from ``QueryPath("..:key")`` as well
       as from a ``${..:key}`` reference in a top-level value. It raises a
       :exc:`~pyTooling.Configuration.PathExpressionError` now. The root node referred to no root, and a nested node to
       its parent as its root; every node refers to the configuration now.

   * :mod:`pyTooling.Decorators`

     * A type checker rejected every function decorated with :deco:`~pyTooling.Decorators.export`: the type variable
       ``T`` was bound to :class:`type` or :class:`~types.FunctionType`, but a type checker sees a ``def`` as a
       :class:`~collections.abc.Callable`. It is bound to :class:`type` or :class:`~collections.abc.Callable` now, and
       the decorated function or class keeps its signature.

   * :mod:`pyTooling.Dependency`

     * :meth:`Project.DownloadDetails <pyTooling.Dependency.Python.Project.DownloadDetails>` and
       :meth:`Release.DownloadDetails <pyTooling.Dependency.Python.Release.DownloadDetails>` swallowed every HTTP error
       but ``404 Not Found`` and parsed the error page as JSON document. Both raise a
       :exc:`~pyTooling.Dependency.PackageIndexError` now, caused by the :exc:`~requests.HTTPError`.
     * Every release of a project was described by the latest release's metadata:
       :meth:`~pyTooling.Dependency.Python.Project.DownloadReleaseDetails` fetched the project's document for every
       release. On ``requests``, release 2.20.0 reported 2.32.0's dependencies.
     * An environment marker was read as a broken extra, and releases predating core-metadata 2.1 lost every ``extra ==
       "…"`` requirement. Extras are recovered from the markers naming them; a declared ``provides_extra`` stays
       authoritative.
     * ``Release.__init__`` couldn't copy its ``requirements``: it iterated the mapping's keys and unpacked each into
       two, so ``{"test": [...]}`` raised a :exc:`ValueError`.
     * :meth:`Release.DownloadDetails <pyTooling.Dependency.Python.Release.DownloadDetails>` registered an unloaded
       project for each requirement and replaced a project the index had loaded already, and a project whose download
       failed with ``404 Not Found`` stayed registered in the index. A lazily loaded project or release asked for a
       higher loading state downloaded what it had loaded already again.

   * :mod:`pyTooling.Filesystem`

     * :meth:`Directory.ToTree <pyTooling.Filesystem.Directory.ToTree>` marked a directory's node as
       :attr:`NodeKind.File <pyTooling.Filesystem.NodeKind.File>` and added only its subdirectories as children. The
       node is of kind :attr:`~pyTooling.Filesystem.NodeKind.Directory`, and its files and symbolic links are children
       too.
       :meth:`Filename.ToTree <pyTooling.Filesystem.Filename.ToTree>` and
       :meth:`SymbolicLink.ToTree <pyTooling.Filesystem.SymbolicLink.ToTree>` take the optional ``format`` as well, so
       a user defined format renders the whole tree.
     * :meth:`Directory.ResolveSymbolicLinks <pyTooling.Filesystem.Directory.ResolveSymbolicLinks>` raised an
       :exc:`AttributeError` for a relative link target passing through another symbolic link or a regular file, e.g.
       ``a -> dirlink/f.txt`` with ``dirlink -> dir``. A link in the middle of the target's path is followed, as the
       operating system does; a regular file there, and a cycle of links, make the link broken, and a link with an
       absolute target there makes it unconnected.

   * :mod:`pyTooling.Graph`

     * :func:`typing.get_type_hints` raised ``TypeError: 'readonly' object is not subscriptable`` for
       :class:`~pyTooling.Graph.Subgraph`'s base-class ``BaseWithVertices``, :class:`~pyTooling.Graph.View` and
       :class:`~pyTooling.Graph.Component`, when given the module's namespace: the annotation ``Graph[...]`` of the
       field ``_graph`` named the class' own property :attr:`~pyTooling.Graph.Subgraph.Graph`. The same shadowing
       resolved ``Subgraph._graph`` and ``Vertex._component`` to a property instead of a class. They are annotated
       with module-level aliases of :class:`~pyTooling.Graph.Graph` and :class:`~pyTooling.Graph.Component` now.

   * :mod:`pyTooling.CI`, :mod:`pyTooling.CLIAbstraction`, :mod:`pyTooling.Dependency`, :mod:`pyTooling.Diagram`,
     :mod:`pyTooling.Filesystem`, :mod:`pyTooling.Graph`, :mod:`pyTooling.Platform`, :mod:`pyTooling.TerminalUI`,
     :mod:`pyTooling.Tracing`, :mod:`pyTooling.Versioning` and their sub-modules

     * The same shadowing resolved 39 fields of 27 classes to a property instead of a class, when evaluated in the
       class' namespace by :func:`inspect.get_annotations` with ``eval_str=True`` or by :func:`typing.get_type_hints`
       given the module's namespace: e.g. ``_path: Path`` of :class:`~pyTooling.Dependency.Python.RequirementsFile`
       named its property :attr:`~pyTooling.Dependency.Python.RequirementsFile.Path`. In :mod:`pyTooling.Platform`,
       whose annotations Python 3.14 evaluates lazily (:pep:`649`), :func:`typing.get_type_hints` returned the
       properties :attr:`~pyTooling.Platform.Platform.PythonImplementation` and
       :attr:`~pyTooling.Platform.Platform.PythonVersion` for the fields of :class:`~pyTooling.Platform.Platform` even
       without a namespace. They are annotated with module-level aliases now, e.g. ``_Path = Path``.

   * :mod:`pyTooling.Graph.GraphML`

     * :meth:`~pyTooling.Graph.GraphML.GraphMLDocument.FromGraph` and
       :meth:`~pyTooling.Graph.GraphML.GraphMLDocument.FromTree` wrote ``<data key="nodeValue">None</data>`` for a
       vertex, edge or node without a value, and an edge without an ID got ``id="None"``. A missing value adds no data
       item now, and an edge without an ID no ``id`` attribute - it is optional in GraphML.
     * Of several edges without an ID, only the last one added was written: a graph stored its edges by ID, and all of
       them had the ID ``None``. They are kept apart now, in
       :attr:`BaseGraph.EdgesWithoutID <pyTooling.Graph.GraphML.BaseGraph.EdgesWithoutID>`.
     * A vertex or tree node without an ID became ``<node id="None">``, although GraphML requires a node ID, and every
       such node had the same one; an edge to it was connected by that ID. It gets a generated ID ``vertex<number>``
       now, which no vertex' ID is, as :meth:`~pyTooling.Graph.GraphViz.Graph.FromGraph` does, and an edge is
       connected to the node of its vertex. Subgraphs are translated ordered by name, so the generated IDs are the same
       in every run. A graph without a name or a root without an ID keeps the document's graph ID ``G``.
     * A link between two subgraphs was lost: :meth:`~pyTooling.Graph.GraphML.GraphMLDocument.FromGraph` read links
       only from the graph, but such a link is stored in both subgraphs. Links are collected from the graph and all
       subgraphs, and each is written once, as an edge of the root graph.
     * In a subgraph, a vertex or edge without a value got a data item ``None``, and a key-value pair's key was looked
       up under another ID than it was declared with, so it was declared again for every vertex or edge.
     * IDs and key names weren't escaped, so an ID with ``&``, ``<`` or ``"`` made the document invalid XML.

   * :mod:`pyTooling.LinkedList`

     * A :class:`~pyTooling.LinkedList.Node` stored its value as its key, ignoring the parameter ``key``.
     * The annotation of ``Node._linkedList`` and :attr:`Node.List <pyTooling.LinkedList.Node.List>` named one type
       parameter of :class:`~pyTooling.LinkedList.LinkedList`, which has two, so :func:`typing.get_type_hints` raised a
       :exc:`TypeError` for :class:`~pyTooling.LinkedList.Node`.
     * :meth:`LinkedList.Clear <pyTooling.LinkedList.LinkedList.Clear>` emptied the list, but its nodes still referred
       to it and to each other: inserting one into a linked list raised
       :exc:`~pyTooling.LinkedList.NotInSameListError`, and the nodes formed a reference cycle only the garbage
       collector freed.

   * :mod:`pyTooling.MetaClasses`

     * ``singleton=True`` was ignored on a class derived from a class created by
       :class:`~pyTooling.MetaClasses.ExtendedType`, which isn't a singleton: the inherited ``__isSingleton__`` took
       precedence over the class keyword argument.
     * :deco:`~pyTooling.MetaClasses.singleton`, :deco:`~pyTooling.MetaClasses.mixin` and
       :deco:`~pyTooling.MetaClasses.slotted` on a class created by :class:`~pyTooling.MetaClasses.ExtendedType` dropped
       the class' own options: ``@singleton`` on a class with ``slots=True`` returned a class marked neither slotted
       nor singleton, and on a mixin-class a class that wasn't a mixin. The recreated class keeps ``slots``,
       ``mixin``, ``weakref`` and ``singleton`` and adds the decorator's option.
     * A class or static method marked with :deco:`~pyTooling.MetaClasses.abstractmethod` or
       :deco:`~pyTooling.MetaClasses.mustoverride` didn't make its class abstract: the class could be instantiated.
       :class:`~pyTooling.MetaClasses.ExtendedType` looked for the marker on the :class:`classmethod` or
       :class:`staticmethod` object instead of the function it wraps.
     * The same for a property: :deco:`~pyTooling.MetaClasses.abstractmethod` below :class:`property` or
       :deco:`~pyTooling.Decorators.readonly` was ignored silently. And a property overriding an abstract method didn't
       count as its implementation, so the derived class stayed abstract. :class:`~pyTooling.Licensing.BaseLicense`
       is abstract now, as its abstract properties ``Identifier`` and ``Name`` say.
     * The initial value of a slotted field (``_name: str = "root"`` in a class with ``slots=True`` or ``mixin=True``)
       was dropped: reading the field before ``__init__`` assigned it raised an :exc:`AttributeError`.
       :class:`~pyTooling.MetaClasses.ExtendedType` collected the values, but never used them. An intermediate
       ``__init__`` assigns them now - those of every base-class and mixin-class too - before it calls the class' own
       ``__init__``, also if a derived class' ``__init__`` doesn't call ``super().__init__()``. A class keeps the
       initial values of its hierarchy in ``__allSlotDefaults__``, so a hierarchy without any costs no wrapper.
     * ⚠️ A mixin-class' field was added to the slots of the class it is mixed into, even if that name was a slot
       already: of the primary inheritance line, of the class itself, or of a second mixin-class. The class got two
       slots of one name, or for ``__weakref__`` Python's ``TypeError: __weakref__ slot disallowed``. These raise a
       :exc:`~pyTooling.MetaClasses.DuplicateFieldInSlotsError` now. Two mixin-classes deriving from one mixin-class
       passed its field on twice; it is one slot now.
     * A slotted class or mixin-class naming :class:`object` as its base-class (``class C(object,
       metaclass=ExtendedType, slots=True)``) raised an :exc:`IndexError`: an inheritance path ending in
       :class:`object` was collected for every base-class, except for :class:`object` itself. An explicit
       :class:`object` base-class behaves like none.
     * ⚠️ ``slots=True`` was ignored silently on a class whose primary base-class was built by
       :class:`~pyTooling.MetaClasses.ExtendedType` without slots: the class was created without ``__slots__``, its
       instances had a ``__dict__``, and ``__slotted__`` was ``False``. It raises
       :exc:`~pyTooling.MetaClasses.BaseClassWithoutSlotsError` now, as for any other base-class without slots.
     * ⚠️ A ``ClassVar`` naming a mixin-class' slot produced a broken class: the name was in ``__slots__`` *and* a class
       attribute, so the field was read-only on every instance. It raises
       :exc:`~pyTooling.MetaClasses.DuplicateFieldInSlotsError` now.
     * On Python 3.14 and newer, a class in a module without ``from __future__ import annotations`` raised a
       :exc:`NotImplementedError`, if a field's annotation named something undefined at class creation - also the
       class itself (``_parent: Node``). :class:`~pyTooling.MetaClasses.ExtendedType` asked the compiler-generated
       ``__annotate__`` function for the annotations' source text, which only
       :func:`annotationlib.call_annotate_function` provides. Such a field is a slot now, and a ``ClassVar`` of an
       undefined name is a class variable.

   * :mod:`pyTooling.Packaging`

     * :func:`~pyTooling.Packaging.loadRequirementsFile` kept a comment behind a requirement, so an extra's metadata
       carried e.g. ``colorama ~= 0.4.6    # 'terminal'``. A comment starts a line or follows whitespace; a ``#``
       inside a word stays, as the package name of ``URL#name``.

   * :mod:`pyTooling.Stopwatch`

     * :meth:`Stopwatch.Exclude <pyTooling.Stopwatch.Stopwatch.Exclude>` raised an :exc:`UnboundLocalError` on its
       second use, so a stopwatch could exclude exactly one timespan.

   * :mod:`pyTooling.TerminalUI`

     * A message's indentation was recorded and never printed. ``BaseIndent`` and the ``indent`` parameter of every
       ``Write*`` method reached :attr:`~pyTooling.TerminalUI.Line.Indent` and got lost on the way to the terminal.

   * :mod:`pyTooling.Testing`

     * pytest tried to collect :exc:`~pyTooling.Testing.TestingError`, as its name starts with ``Test``.

   * :mod:`pyTooling.Tree`

     * Splitting a tree by assigning ``None`` to :attr:`Node.Parent <pyTooling.Tree.Node.Parent>` left the IDs of the
       split-off nodes registered in the old tree, and the new tree's ID registry stayed empty:
       :attr:`~pyTooling.Tree.Node.Size` and :meth:`~pyTooling.Tree.Node.GetNodeByID` still found them in the old
       tree, not in the new one.

   * :mod:`pyTooling.Versioning`

     * ⚠️ A release level without a number wasn't one: ``PythonVersion.Parse("1.0a")`` didn't parse, and
       :class:`~pyTooling.Versioning.SemanticVersion` read ``-alpha`` as a postfix. :pep:`440` normalizes ``1.0a`` to
       ``1.0a0``, and SemVer reads ``-alpha`` as a pre-release. :class:`~pyTooling.Versioning.PythonVersion` also wrote
       a fourth numeric component (``1.2.3.4``) as ``1.2.3``.
     * ⚠️ :class:`~pyTooling.Versioning.Version` compared a dev or post part's number, but not whether it was present,
       so ``1.0.dev0 == 1.0``. :pep:`440` orders ``1.0.dev0 < 1.0 < 1.0.post0``.
     * ⚠️ :meth:`VersionRange.__and__ <pyTooling.Versioning.VersionRange.__and__>` discarded both operands' bound
       handling, so intersecting two ranges that exclude their bounds returned a range including them. Each bound keeps
       the handling of the range it came from; where both contribute the same value, the stricter one wins.
     * ⚠️ A calendar version ignored everything but its numbers: ``YearMonthVersion(2025, 6, postfix="a")`` was equal
       to ``YearMonthVersion(2025, 6)`` and written ``2025.6``; a build number didn't count either.
       :meth:`CalendarVersion.Parse <pyTooling.Versioning.CalendarVersion.Parse>` rejected every release level,
       post-release, development release and postfix (``2024.01a``, ``2024.01-dev``, ``2024.10.15+deadbeef``) with a
       :exc:`ValueError`.
     * ⚠️ A postfix didn't order a version: ``1.2.3`` and ``1.2.3+build.5`` were unequal, but neither was less than the
       other, and both ``<=`` and ``>=`` were true, so sorting them depended on their input order. A version without a
       postfix is less than one with a postfix now, and two postfixes compare as strings.
     * ⚠️ :meth:`SemanticVersion.Parse <pyTooling.Versioning.SemanticVersion.Parse>` read SemVer's ``v2.0.0-rc.1`` as
       release candidate 0 with the postfix ``1`` (written ``v2.0.0.rc0+1``) and rejected a postfix with a ``.`` or
       ``-``, like ``v1.2.3+build.5``.
     * :class:`~pyTooling.Versioning.Version` hashed the prefix and the flags, which it doesn't compare:
       ``SemanticVersion(1, 2, 3) == SemanticVersion.Parse("v1.2.3")``, but a set holding one didn't find the other.
     * ``str(ReleaseLevel.Gamma)`` raised a :exc:`~pyTooling.Exceptions.ToolingException`, so a version's ``%R``
       format failed for a gamma release.
     * Comparing a :class:`~pyTooling.Versioning.YearMonthVersion`, :class:`~pyTooling.Versioning.YearWeekVersion`,
       :class:`~pyTooling.Versioning.YearReleaseVersion` or :class:`~pyTooling.Versioning.YearMonthDayVersion` with an
       :class:`int` raised :exc:`TypeError`: the integer was passed as ``major``, which they don't take. It is the year
       now.
     * :class:`~pyTooling.Versioning.SemanticVersion` read a release level after a build number as a postfix:
       ``1.2.3.4-rc1`` had build 4 and postfix ``rc1``. It reads build 4 and release candidate 1 now.
     * ⚠️ :class:`~pyTooling.Versioning.SemanticVersion` lost a number followed by letters: ``1.2.3foo`` was ``1.2``
       with the postfix ``3foo``, ``1.2.3.4.5`` build 4 with the postfix ``5``. A postfix after a ``.`` doesn't start
       with a digit now, so these raise a syntax error.
     * A :class:`~pyTooling.Versioning.SemanticVersion` constructed with the release level ``Development`` and a number
       dropped the number: it was written ``-dev``. Such a number raises :exc:`ValueError` now, as with ``Final``; a
       development release's number is ``dev``.
     * ``repr()`` of a :class:`~pyTooling.Versioning.SemanticVersion` ended after the micro number, dropping the build
       number, release level, post-release, development release and postfix; it writes every part now. ``repr()`` of a
       :class:`~pyTooling.Versioning.PythonVersion` is its :pep:`440` normalized form.
     * ``%%`` in a format specification was meant as a literal percent sign, but ``%%M`` became ``%`` followed by the
       major number, and :func:`format` raised for the unknown specifier ``%1``.
     * :func:`format` of a version checked the specification unevenly: a calendar version passed an unknown specifier
       through (``%M.%X`` gave ``2024.%X``), a :class:`~pyTooling.Versioning.SemanticVersion` raised
       :exc:`IndexError` for a trailing ``%`` and took a ``%`` in a part's value - e.g. the postfix - for an unknown
       specifier. Every version class checks the specification itself now and raises :exc:`ValueError` for an
       unknown specifier or a trailing ``%``.
     * :class:`~pyTooling.Versioning.VersionSet` given an iterator was empty: the type check consumed it.

   * :mod:`pyTooling.Warning`

     * A :class:`~pyTooling.Warning.SupervisedWarningCollector` with a supervisor raised a :exc:`TypeError` when its
       block was left after collecting a warning: it called :meth:`~pyTooling.Warning.ThreadSupervisor.AddWarnings`
       without the thread's name. It passes the name now, also with an exception, which
       :meth:`~pyTooling.Warning.ThreadSupervisor.ReRaise` named no thread for.
     * An :exc:`AttributeError` raised by a collector's handler was taken for a missing collector:
       :meth:`~pyTooling.Warning.WarningCollector.Raise` swallowed it for a warning, and turned it into
       :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` or :exc:`~pyTooling.Warning.UnhandledExceptionError` for
       a critical warning or an exception. It propagates now.

   * :mod:`pyTooling.Versioning`

     * :meth:`PythonVersion.Parse <pyTooling.Versioning.PythonVersion.Parse>` missed most spellings :pep:`440`
       normalizes, and read some of them wrongly: ``1.0rev1`` became major 1 with the local version ``0rev1`` - the
       minor number was lost -, ``1.0-1`` a local version instead of ``1.0.post1``, ``1.0.0-rc.1`` was ``rc0`` with
       the local version ``1``, and ``1.0.0.RC1`` wasn't a release candidate.
       :class:`~pyTooling.Versioning.PythonVersion` has a pattern of its own now: case-insensitive, ``.``, ``-`` or
       ``_`` around every part, ``rev`` and ``r`` for ``post``, implicit numbers, and a local version with ``.``,
       ``-`` or ``_`` inside. ⚠️ ``10.0.0-PRE1`` is a release candidate now, not the local version ``PRE1``; a local
       version can't follow a ``.`` any more (``1.0.0.foo``), and ``final`` and ``pl`` aren't release levels of a
       Python version.

   * :file:`doc/conf.py` imported :mod:`pyTooling.Packaging` before inserting the repository into ``sys.path``, so
     nine modules were documented from the *installed* package and the rest from the checkout.
   * 22 parameters were annotated non-optional and defaulted to ``None``, in :mod:`~pyTooling.Packaging`,
     :mod:`~pyTooling.Configuration`, :mod:`~pyTooling.Graph`, :mod:`~pyTooling.Stopwatch` and :mod:`~pyTooling.Tree`.
     :pep:`484` prohibits implicit ``Optional``; they are ``Nullable[...]`` now.

   .. rubric:: Documentation

   * The eighteen constructors in :mod:`pyTooling.Attributes` document their parameters. Each carried the same
     sentence describing ``*args``/``**kwargs``, which none of them takes.
   * The four documentation-coverage findings that were real are fixed: :meth:`pyTooling.Tree.Node.__delitem__`,
     both comparison operators of :class:`~pyTooling.Licensing.License`, and ``abstract_new()``.
   * :ref:`SCHEMAS` is a new section in *References and Reports*, after the class reference: a page per schema
     showing its full source with a copy button, and offering the file itself for download. The page includes the
     schema from the package, so there is no second copy to drift.
   * A schema is also **drawn**, by the directive ``xmlschema-graph`` of
     :doc:`pyTooling.Sphinx <pyToolSphinx:index>` - complex types as records, containment as labelled edges carrying
     the cardinality, and a node for an enumeration.
   * This release history was written, covering every release back to v0.5.0.
   * :class:`~pyTooling.Stopwatch.Stopwatch`'s ``__enter__`` and ``__exit__`` document each condition they raise a
     :exc:`~pyTooling.Stopwatch.StopwatchError` for - ``__exit__`` named one of three. ``__getitem__`` documented a
     :exc:`KeyError`, but raises an :exc:`IndexError`.
   * Two doc-strings didn't parse as ReST: :class:`~pyTooling.Dependency.Python.lazy`'s usage list was folded into its
     summary, and the Windows ``GetMemoryUsage`` of :mod:`pyTooling.Process` had an unexpectedly indented line.
   * A parameter's description opens with *Optional,* exactly when the parameter has a default value: 25 parameters
     with a default gained it - the ``__exit__`` parameters of the context managers, ``dest`` of the ArgParse flags,
     ``kind`` of :class:`~pyTooling.Graph.BaseEdge` - and 56 parameters without one lost it, among them parameters
     accepting ``None``. :meth:`pyTooling.Common.StringEnum.Parse` named a default its ``value`` doesn't have.
   * :ref:`WARNING` explains the kinds of warnings, raising, collecting, escalation, threads, and how warnings are
     documented and designed. Its example raised Python's built-in :exc:`Warning` - an exception, not pyTooling's
     :class:`~pyTooling.Warning.Warning` - and didn't parse.
   * The doc-strings of :mod:`pyTooling.Warning` describe what happens:
     :meth:`~pyTooling.Warning.WarningCollector.Raise` hands a warning to the current collector of the calling thread
     instead of walking the call-stack, a :class:`~pyTooling.Warning.CriticalWarning` must be collected, and an
     escalated warning is collected before :exc:`~pyTooling.Warning.EscalatedWarningError` is raised.
   * A function reporting a warning names it in its doc-string and says it's dropped without a collector - in
     :mod:`pyTooling.Filesystem`, :mod:`pyTooling.Dependency` and :class:`~pyTooling.MetaClasses.ExtendedType`. Each
     warning class states whether it's critical.
   * Most ``tbd`` pages are written: the Attributes, Configuration, ArgParse, Cartesian, Program, Stopwatch and
     filesystem pages, the Meta-Classes background page and :class:`~pyTooling.MetaClasses.ExtendedType`'s reference,
     and tutorials on attributes, the CLI abstraction and exception hierarchies.
   * The glossary has 122 terms instead of 47, and none of them is a placeholder.
   * Pages compare pyTooling with competing solutions: the pipeline model, tracing, warnings, the terminal UI,
     ``ExtendedType``, attributes, REST, licensing, configuration, dependencies, versioning, test annotations, the
     stopwatch, the linked list and the CLI abstraction.
   * The *Dependency* page renders every extra's table from the package index, with pyTooling.Sphinx'
     ``dependency-table`` directive.

   .. rubric:: Unit Tests

   * Five FigLet banners named a module the file has nothing to do with, copied along with the file they were
     copied from.
   * The :class:`~pyTooling.Stopwatch.Stopwatch` tests allow a sleep to take 4 times as long on GitHub Actions, where a
     shared runner overshot a 0.5 s sleep by up to 3x and failed them at random. A local run keeps the narrow limit.
   * The last 14 f-strings in the tests that interpolate nothing lost their ``f`` prefix.
   * 2641 testcases instead of 1326. The suite runs in parallel with pytest-xdist, also in CI, and Coverage.py follows
     the workers.

   .. rubric:: CI Pipeline

   * The pipelines use ``pyTooling/Actions@r9`` instead of ``@r7``. MSYS2 runs on UCRT64 and Clang64 only.
   * CPython 3.11 to 3.15 and PyPy 3.11 and 3.12 are tested.
   * A package PyPI would reject is neither tagged nor uploaded, a pre-release's release page is published as a
     pre-release, and only the wheel is published on PyPI.


Version 9.x (2026)
******************

.. topic:: :gh:`v9.0.0 - 20.08.2026 <pyTooling/pyTooling/releases/v9.0.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Testing` is a new module: enhanced classes for writing unit tests with Python's
     :mod:`unittest` framework, which pytest runs as well.

     * :class:`~pyTooling.Testing.ApplicationTestcase` starts the installed program the way a user does, so a test
       covers the ``console_scripts`` entry point, the argument parsing and the exit code.
     * :class:`~pyTooling.Testing.Testcase` adds the assertions newer Python versions gained, so a test suite can
       use them whichever interpreter runs it.

   * :mod:`pyTooling.MetaClasses`

     * :deco:`~pyTooling.MetaClasses.abstractclass` marks a class abstract although it has no abstract method.
     * :class:`~pyTooling.MetaClasses.ExtendedType` forwards any further class keyword argument to
       :meth:`~object.__init_subclass__`.

   .. rubric:: Breaking Changes

   * ``TerminalBaseApplication.CheckPythonVersion()`` and its exit code are removed - a package's
     ``python_requires`` metadata makes the check unnecessary.
   * ``pyTooling.Warning.UnhandledWarningException`` is removed, as v9.0.0 was announced to do.
   * 34 base-classes in :mod:`pyTooling.CLIAbstraction` raise :exc:`~pyTooling.MetaClasses.AbstractClassError`
     instead of :exc:`TypeError` when instantiated directly.
   * A configuration is read-only: :meth:`pyTooling.Configuration.Node.__setitem__` says so once instead of four
     stubs, and the four methods every backend implements are ``@abstractmethod``.
   * :class:`~pyTooling.Versioning.CalendarVersion` renders only the parts it was given.
     ``YearMonthVersion(2024, 10)`` was ``'2024.10.0'``.
   * :class:`pyTooling.URI.Protocols` is a :class:`~enum.Flag` whose secured schemes are named
     composites, so ``Protocols.TLS in url.Scheme`` answers whether a scheme is encrypted. The numeric values
     change.
   * ``SupervisedThreadException`` takes its message positionally and the attached objects by keyword.
   * Annotations in 26 modules are no longer evaluated at definition time. On Python 3.11-3.13
     ``__annotations__`` yields strings; use :func:`typing.get_type_hints`.

   .. rubric:: Changes

   * A :deco:`~pyTooling.Decorators.readonly` property hands out the getter's type instead of :class:`~typing.Any`.

   .. rubric:: Documentation

   * Doc-strings for 10 modules, 47 classes, 127 class fields, 109 dunder methods and the methods that had none;
     134 ``:param:``, 89 ``:returns:`` and 27 ``:raises:`` fields filled in.
   * 41 cross-references pointed nowhere and were corrected; neighbouring modules cross-reference each other.
   * New pages: :file:`doc/Testing.rst` and :file:`doc/Dependency.rst`.

   .. rubric:: Unit Tests

   * The whole suite derives from :class:`pyTooling.Testing.Testcase` instead of :class:`unittest.TestCase`.

Version 8.x (2025/2026)
***********************

.. topic:: :gh:`v8.19.0 - 31.07.2026 <pyTooling/pyTooling/releases/v8.19.0>`

   .. rubric:: Changes

   * :mod:`pyTooling.Versioning`, :mod:`pyTooling.Attributes`, :mod:`pyTooling.Warning`

     * Ten properties without a setter are marked :deco:`~pyTooling.Decorators.readonly`.

   * :mod:`pyTooling.MetaClasses`

     * :exc:`~pyTooling.MetaClasses.DuplicateFieldInSlotsError` distinguishes its two causes in the notes: a slot
       inherited from a base-class, and a slot contributed by a mixin-class.

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Filesystem`

     * ``Element.Path`` raised ``NotImplemented(...)``, which is a singleton rather than an exception class, so it
       raised :exc:`TypeError` instead of :exc:`NotImplementedError`.

   .. rubric:: Documentation

   * All 337 properties in the package carry a doc-string with a ``:returns:`` field. 80 had none and 25 more had
     no ``:returns:``.
   * A property that computes its result reads *"Read-only property to return ..."*, a plain field access keeps
     *"to access"*.
   * Documentation coverage rose from 76.28 % to 80.97 %.

.. topic:: :gh:`v8.18.0 - 30.07.2026 <pyTooling/pyTooling/releases/v8.18.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Configuration`

     * Added ``KeyNotFoundException``, ``UnsupportedValueTypeException``, ``InterpolationException`` and
       ``PathExpressionException``. All four were renamed to the ``***Error`` suffix in v10.0.0.

   * :mod:`pyTooling.Dependency`

     * Added ``DependencyException`` as the module's base-exception, three specific exceptions and two warnings.

   * :mod:`pyTooling.MetaClasses`

     * :class:`~pyTooling.MetaClasses.ExtendedType` reports every field assigned in a class body without a type
       annotation, and rejects a slot shadowed by a class member.

   * :mod:`pyTooling.Versioning`

     * :class:`~pyTooling.Versioning.CalendarVersion` accepts the same prefixes as
       :class:`~pyTooling.Versioning.SemanticVersion` and carries a third numeric part.

   .. rubric:: Changes

   * :mod:`pyTooling.Decorators`

     * :deco:`~pyTooling.Decorators.readonly` is a class deriving from :class:`property`, and rejects ``.setter``
       and ``.deleter``. A property declared read-only could be made writable further down the class body.

   * :mod:`pyTooling.MetaClasses`

     * A :class:`~typing.ClassVar` without an initial value no longer becomes a slot.

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Configuration`

     * A missing key raised :exc:`ValueError` from an unguarded ``int(key)`` conversion; a missing numeric key and
       a ``null`` value raised an exception with an empty message.

   * :mod:`pyTooling.MetaClasses`

     * The non-slots branch of ``_computeSlots`` had no :pep:`649` fallback, so it saw no annotations on
       Python 3.14.

   * :mod:`pyTooling.Versioning`

     * ``YearMonthDayVersion`` dropped the day from ``__str__`` and ``__repr__``.

.. topic:: :gh:`v8.17.0 - 20.07.2026 <pyTooling/pyTooling/releases/v8.17.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Streaming`

     * Added ``BlockingPut``, ``QueueReader`` and ``Delay``.

   * :mod:`pyTooling.Warning`

     * Added ``SupervisedWarningCollector``, ``ThreadSupervisor`` and their exceptions (beta).

.. topic:: :gh:`v8.16.1 - 08.07.2026 <pyTooling/pyTooling/releases/v8.16.1>`

   .. rubric:: Bug Fixes

   * Reverted a wrong dependency upgrade. Same day as v8.16.0, which carries the features below.

.. topic:: :gh:`v8.16.0 - 08.07.2026 <pyTooling/pyTooling/releases/v8.16.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.TerminalUI`

     * Added ``TerminalApplication._PrintHelp``.
     * Reworked ``_PrintVersion``: show project, documentation and issue URLs if defined as dunder-variables.
     * Added ``_GetLatestVersion``, showing whether a newer version is available.

.. topic:: :gh:`v8.15.0 - 21.06.2026 <pyTooling/pyTooling/releases/v8.15.0>`

   .. rubric:: New Features

   * Notes can be attached to warnings raised through ``WarningCollector.Raise``.
   * Added read-only properties ``HasNotes`` and ``Notes`` to all exceptions, and the helper function
     ``addNoteWithItemList``.
   * Added ``ProcessInformation`` and ``MemoryInfo`` to report the memory used by the current process.
   * :mod:`pyTooling.TerminalUI`

     * Added the severity levels ``Exception``, ``ExceptionCause``, ``ExceptionNote``, ``CriticalNote``,
       ``WarningNote`` and ``Silent``, and printing of exception and warning notes.

.. topic:: :gh:`v8.14.0 - 21.03.2026 <pyTooling/pyTooling/releases/v8.14.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Filesystem`

     * Added method ``IterateDirectories``.

   * ``pyTooling.Filesystem.Docker``

     * Added ``EmptyDirectories``, ``EmptyDirectoryCount`` and ``WriteEmptyDirectoryFile``.

   .. rubric:: Changes

   * ``pyTooling.Filesystem.Docker``

     * ``WriteLayerFiles`` accepts an optional ``fileNamePattern``.

.. topic:: :gh:`v8.13.0 - 19.03.2026 <pyTooling/pyTooling/releases/v8.13.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Filesystem`

     * Scanning reports a :exc:`PermissionError` as a warning and registers broken and unresolvable symbolic links
       at ``Root``.
     * Added ``Directory.IterateFiles``, the ``SymbolicLink`` properties ``IsConnected``, ``IsBroken`` and
       ``IsOutOfRange``, and the ``Root`` lists of broken and unconnected symbolic links.

   * ``pyTooling.Filesystem.Docker`` is a new module computing file lists for Docker image layers, with ``Layer``
     and ``LayerCake``.

   .. rubric:: Changes

   * :mod:`pyTooling.Warning`

     * ``WarningCollector.Raise`` accepts an optional ``cause`` parameter.

.. topic:: :gh:`v8.12.0 - 07.02.2026 <pyTooling/pyTooling/releases/v8.12.0>`

   .. rubric:: Changes

   * Removed bootstrap code (contributed by :gh:`@gtsiam <gtsiam>`).

   .. rubric:: Bug Fixes

   * Fixed a buffer overflow exception caused by ``__GetTerminalSizeOnLinux``.

.. topic:: :gh:`v8.11.0 - 18.01.2026 <pyTooling/pyTooling/releases/v8.11.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Platform`

     * Detect whether the program runs in a CI environment (AppVeyor, GitHub Actions, GitLab CI, Travis CI), with
       the new properties ``IsCI``, ``IsAppVeyor``, ``IsGitHub``, ``IsGitLab`` and ``IsTravisCI``.

.. topic:: :gh:`v8.10.0 - 08.01.2026 <pyTooling/pyTooling/releases/v8.10.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.CLIAbstraction`

     * Added ``Executable.Wait()``.

   .. rubric:: Changes

   * :mod:`pyTooling.CLIAbstraction`

     * Reworked ``Executable.Terminate()`` and ``Executable.ExitCode``.

.. topic:: :gh:`v8.9.1 - 08.01.2026 <pyTooling/pyTooling/releases/v8.9.1>`

   .. rubric:: Changes

   * Bumped copyright information.

.. topic:: :gh:`v8.9.0 - 08.01.2026 <pyTooling/pyTooling/releases/v8.9.0>`

   .. rubric:: New Features

   * Added pickle support for all classes using the :class:`~pyTooling.MetaClasses.ExtendedType` metaclass with
     slots enabled.
   * :mod:`pyTooling.Tracing` is a new module for software execution tracing: a ``Trace`` is made of ``Span``\ s,
     each with optional ``Event``\ s.
   * :mod:`pyTooling.Dependency` is a new module with a package dependency graph and a resolution algorithm, plus
     a Python specific variant handling PyPI in ``pyTooling.Dependency.Python``.

   .. rubric:: Bug Fixes

   * Fixed the uninitialized field ``_nodesWithoutID`` in :class:`pyTooling.Tree.Node`.

.. topic:: :gh:`v8.8.0 - 10.11.2025 <pyTooling/pyTooling/releases/v8.8.0>`

   .. rubric:: New Features

   * Added support for critical warnings: a warning that is raised and not handled causes an exception.

     * New ``Warning`` and ``CriticalWarning`` classes, and the ``UnhandledCriticalWarningException`` and
       ``UnhandledExceptionException`` exceptions.
     * ``WarningCollector`` supports iteration, length and item indexing.

   .. rubric:: Changes

   * Removed code specific to Python versions before 3.11.

   .. rubric:: Bug Fixes

   * Removed a wrong ``with_traceback`` overload from ``ExceptionBase``, which caused faults in pytest.

.. topic:: :gh:`v8.7.6 - 28.10.2025 <pyTooling/pyTooling/releases/v8.7.6>`

   .. rubric:: New Features

   * Implemented ``__str__`` for :class:`~pyTooling.Packaging.VersionInformation`.

.. topic:: :gh:`v8.7.5 - 27.10.2025 <pyTooling/pyTooling/releases/v8.7.5>`

   .. rubric:: Changes

   * Bumped dependencies.
   * Fixed a missing ``needs`` rule in the pipeline.

.. topic:: :gh:`v8.7.4 - 19.10.2025 <pyTooling/pyTooling/releases/v8.7.4>`

   .. rubric:: Changes

   * Added Python 3.14 support to the wheel package, and dropped Python 3.9 and 3.10.

.. topic:: :gh:`v8.7.3 - 21.09.2025 <pyTooling/pyTooling/releases/v8.7.3>`

   .. rubric:: New Features

   * Supports Python 3.14 (tested with 3.14rc2).

   .. rubric:: Changes

   * ``WarningCollector`` uses thread local data, which improves performance and allows nested contexts.

   .. rubric:: Bug Fixes

   * Reworked accessing annotations in the metaclasses due to :pep:`649`.
   * Worked around a packaging problem with :file:`py.typed`.

.. topic:: :gh:`v8.7.2 - 04.09.2025 <pyTooling/pyTooling/releases/v8.7.2>`

   .. rubric:: Bug Fixes

   * Accept :exc:`Exception` instances as warnings (from the failed v8.7.1 release).

   .. rubric:: CI Pipeline

   * Disabled Ubuntu ARM images due to instability at GitHub.

.. topic:: :gh:`v8.7.0 - 23.08.2025 <pyTooling/pyTooling/releases/v8.7.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Versioning`

     * ``VersionRange.LowerBound``, ``.UpperBound`` and ``.BoundHandling`` can be set via property.

   * :mod:`pyTooling.Platform`

     * Added support for Linux AArch64 and Windows AArch64.

   .. rubric:: Changes

   * Removed the experimental ``classproperty`` decorator - support was explicitly revoked by Python.

.. topic:: :gh:`v8.6.0 - 12.08.2025 <pyTooling/pyTooling/releases/v8.6.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Versioning`

     * Added the classes :class:`~pyTooling.Versioning.VersionRange` and :class:`~pyTooling.Versioning.VersionSet`.

.. topic:: :gh:`v8.5.1 - 14.06.2025 <pyTooling/pyTooling/releases/v8.5.1>`

   .. rubric:: Bug Fixes

   * Fixed the instantiation of ``YearReleaseVersion`` from ``CalendarVersion.Parse``.

.. topic:: :gh:`v8.5.0 - 31.05.2025 <pyTooling/pyTooling/releases/v8.5.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Common`

     * New context manager :class:`~pyTooling.Common.ChangeDirectory`.

   * :mod:`pyTooling.TerminalUI`

     * New ``_PrintHeadline`` and ``_PrintVersion`` methods.

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Packaging`

     * Fixed the directory (package) excludes: the exclude list is computed with :func:`os.scandir`, and any
       :file:`__init__.py` from a parent namespace is excluded, because such a file breaks namespace packages
       without notice.

.. topic:: :gh:`v8.4.0 - 17.04.2025 <pyTooling/pyTooling/releases/v8.4.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.LinkedList` is a new module: construct from an iterable, insert at either end or around a
     node, sort, reverse, iterate in both directions, and convert to a tuple or list.
   * :mod:`pyTooling.Cartesian2D` and :mod:`pyTooling.Cartesian3D` are new modules with the basic classes
     (``Origin``, ``Point``, ``Offset``, ``Size``, ``Segment``, ``LineSegment``) and shapes (``Trapezium``,
     ``Rectangle``, ``Square``; ``Cuboid``, ``Cube``).
   * :mod:`pyTooling.Filesystem` is a new module collecting file system statistics: subdirectories, files and
     symbolic links, multiple filenames per file object (hardlinks), aggregated subdirectory sizes, a user defined
     collapse function, and conversion to a :mod:`pyTooling.Tree`.

.. topic:: :gh:`v8.3.0 - 16.03.2025 <pyTooling/pyTooling/releases/v8.3.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Common`

     * New :func:`~pyTooling.Common.count` function counting the elements of an iterator or generator.

   * :mod:`pyTooling.CLIAbstraction`

     * Added ``__setitem__`` and ``__delitem__`` on ``Environment``.

   .. rubric:: Changes

   * :mod:`pyTooling.CLIAbstraction`

     * The initializer of ``Environment`` allows setting additional variables and deleting existing ones.

   .. rubric:: Documentation

   * Added the :mod:`pyTooling.Warning` documentation.

.. topic:: :gh:`v8.2.0 - 23.02.2025 <pyTooling/pyTooling/releases/v8.2.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Warning`

     * Added ``WarningCollector`` to handle warnings like exceptions and send them along the call stack.

.. topic:: :gh:`v8.1.0 - 25.01.2025 <pyTooling/pyTooling/releases/v8.1.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Graph`

     * Added the methods ``HasVertexByID``, ``HasVertexByValue`` and ``GetVertexByValue``.

   * :mod:`pyTooling.Versioning`

     * Version classes are hashable.
     * Added the ``gamma`` release level.

   * ``pyTooling.Stopwatch``

     * Added the ``Exclude`` context manager.

.. topic:: :gh:`v8.0.3 - 17.11.2024 <pyTooling/pyTooling/releases/v8.0.3>`

   .. rubric:: Changes

   * :func:`~pyTooling.Common.getResourceFile` and :func:`~pyTooling.Common.readResourceFile` are unconditional in
     the package for Python 3.9+.

   .. rubric:: Bug Fixes

   * README files, requirement files, GraphML files and JSON/YAML configurations are opened with UTF-8 encoding.

.. topic:: :gh:`v8.0.2 - 12.11.2024 <pyTooling/pyTooling/releases/v8.0.2>`

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Versioning`

     * Fixed the usage of a variable ``max`` that was unassigned and fell back to the builtin function.

.. topic:: :gh:`v8.0.1 - 10.11.2024 <pyTooling/pyTooling/releases/v8.0.1>`

   .. rubric:: Bug Fixes

   * Fixed the platform name for MSYS2/MinGW32 with Python 3.12.

.. topic:: :gh:`v8.0.0 - 09.11.2024 <pyTooling/pyTooling/releases/v8.0.0>`

   .. rubric:: New Features

   * Reworked the semantic and calendar version classes:

     * Moved the common implementations to the ``Version`` base-type - the major, minor, micro, build, post, dev,
       release level, release number, hash, prefix and postfix parts, and the comparison operators.
     * Implemented the minimum comparison operator using ``__rshift__`` (``>>``) for PIP's ``~=`` operator.
     * Reworked :class:`~pyTooling.Versioning.SemanticVersion`: comparisons with strings and integers,
       and a ``Parse()`` class-method that uses a regular expression and raises on invalid input.
     * Implemented :class:`~pyTooling.Versioning.CalendarVersion`, previously a dummy, including its comparison
       operators and its ``Parse()`` class-method.
     * Added the validator classes ``WordSizeValidator`` and ``MaxValueValidator``.
     * ``__str__()`` returns only the used version parts, and ``__format__()`` accepts a user defined format
       specification.

   .. rubric:: Breaking Changes

   * Renamed ``SemanticVersion.Patch`` to :attr:`~pyTooling.Versioning.SemanticVersion.Micro`. ``Patch`` remains as
     an alias.
   * Moved ``pyTooling.Platform.PythonVersion`` to :class:`pyTooling.Versioning.PythonVersion`.
   * An instance of the internally used ``PythonVersion`` is created with the class-method
     ``PythonVersion.FromSysVersionInfo()``, because its constructor was buggy.

   .. rubric:: Bug Fixes

   * Added support for Python 3.12 on MSYS2 environments (MinGW64, UCRT64, Clang64).

   .. rubric:: Documentation

   * Added doc-strings to all version classes, and improved the versioning and stopwatch pages.

Version 7.x (2024)
******************

.. topic:: :gh:`v7.0.0 - 27.10.2024 <pyTooling/pyTooling/releases/v7.0.0>`

   .. rubric:: New Features

   * Added support for Python 3.13 and dropped 3.8, which changes ``DEFAULT_PY_VERSIONS`` in
     :mod:`pyTooling.Packaging` to 3.9...3.13.
   * :deco:`~pyTooling.Decorators.InheritDocString` can be applied to classes too.

   .. rubric:: Breaking Changes

   * The faulty ``Timer`` class was reworked and renamed: ``pyTooling.Timer.Timer`` is
     ``pyTooling.Stopwatch.Stopwatch``. It supports start, pause, resume, split and stop, collects active and
     inactive split times, accepts a name, takes the absolute time via :meth:`~datetime.datetime.now`, and can be
     used in a ``with``-statement.

Version 6.x (2024)
******************

.. topic:: :gh:`v6.7.0 - 29.09.2024 <pyTooling/pyTooling/releases/v6.7.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.TerminalUI`

     * Added ``TerminalApplication.WriteCritical()`` and ``TerminalApplication.ExitOnPreviousCriticalWarnings()``.

   .. rubric:: Changes

   * :mod:`pyTooling.Attributes`

     * A ``ValuedFlag`` may be optional.

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Platform`

     * Distinguish macOS for Intel (x86-64) from macOS for ARM (aarch64).

.. topic:: :gh:`v6.6.2 - 22.09.2024 <pyTooling/pyTooling/releases/v6.6.2>`

   .. rubric:: Bug Fixes

   * Fixed some coding style issues.

.. topic:: :gh:`v6.6.1 - 22.09.2024 <pyTooling/pyTooling/releases/v6.6.1>`

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.TerminalUI`

     * ``TerminalBaseApplication.GetTerminalSize``: added the missing check for FreeBSD (provided by
       :gh:`@yurivict <yurivict>`).

   .. rubric:: CI Pipeline

   * Split the pipeline into a main pipeline, a benchmark pipeline and a performance pipeline.

.. topic:: :gh:`v6.6.0 - 18.09.2024 <pyTooling/pyTooling/releases/v6.6.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Graph`

     * Key-value-pairs can be set when creating a graph, a vertex, an edge or a link.

   * :mod:`pyTooling.Packaging`

     * :func:`~pyTooling.Packaging.loadReadmeFile` supports plain text and ReStructured Text.

   * :mod:`pyTooling.Platform`

     * Added :attr:`~pyTooling.Platform.Platform.StaticLibraryExtension`.

   .. rubric:: Breaking Changes

   * :mod:`pyTooling.Platform`

     * Renamed ``Platform.SharedLibraryExtension`` to
       :attr:`~pyTooling.Platform.Platform.DynamicLibraryExtension`.

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Packaging`

     * :func:`~pyTooling.Packaging.DescribePythonPackageHostedOnGitHub` created false URLs when a package name
       contained ``.*`` for the root namespace package.

   * :mod:`pyTooling.Platform`

     * Fixed the extension returned by ``SharedLibraryExtension`` for macOS.

.. topic:: :gh:`v6.5.1 - 15.07.2024 <pyTooling/pyTooling/releases/v6.5.1>`

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.GenericPath`

     * Fixed the formatting in ``URL.__str__()`` when the URL has no query part.

.. topic:: :gh:`v6.5.0 - 15.07.2024 <pyTooling/pyTooling/releases/v6.5.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.GenericPath`

     * :class:`pyTooling.URI.URL` supports basic authentication credentials (username and password),
       with a ``WithoutCredentials()`` method.

   .. rubric:: Changes

   * :mod:`pyTooling.GenericPath`

     * Added parameter checks and doc-strings, improved the regular expression validating and parsing a URL, and
       ``URL.Parse()`` raises a :exc:`~pyTooling.Exceptions.ToolingException` when it doesn't match.

   * :mod:`pyTooling.Packaging`

     * Improved the error message of :func:`~pyTooling.Packaging.loadRequirementsFile` when the file isn't found.

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.GenericPath`

     * Fixed the regular expression parsing a URL.

.. topic:: :gh:`v6.4.0 - 04.07.2024 <pyTooling/pyTooling/releases/v6.4.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Platform`

     * Added the read-only property :attr:`~pyTooling.Platform.Platform.IsNativeFreeBSD`.

   .. rubric:: Breaking Changes

   * :mod:`pyTooling.Platform`

     * Renamed ``Platforms.OS_BSD`` to ``Platforms.OS_FreeBSD``.

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Platform`

     * Fixed ``ExecutableExtension``, ``SharedLibraryExtension`` and ``__str__`` for FreeBSD.

.. topic:: :gh:`v6.3.0 - 02.06.2024 <pyTooling/pyTooling/releases/v6.3.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Tree`

     * Accept a custom formatting function per node, returning a one-liner representation for tree rendering.
     * Accept a key-value-pair mapping for a node in the initializer.

   * :mod:`pyTooling.Graph`

     * Accept a key-value-pair mapping in the initializer of every data structure - graph, edge, link, vertex,
       view.

   .. rubric:: Changes

   * :mod:`pyTooling.Tree`

     * The default ASCII characters for tree rendering are more compact.

.. topic:: :gh:`v6.2.0 - 30.05.2024 <pyTooling/pyTooling/releases/v6.2.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Common`

     * New helper function :func:`~pyTooling.Common.getFullyQualifiedName`.
     * New helper functions :func:`~pyTooling.Common.getResourceFile` and
       :func:`~pyTooling.Common.readResourceFile` (Python 3.8+).
     * A :exc:`TypeError` carries a note describing the parameter or member type (Python 3.11+).

   .. rubric:: Breaking Changes

   * ``CurrentPlatform`` moved from :mod:`pyTooling.Common` to :mod:`pyTooling.Platform`, because of import
     cycles.

   .. rubric:: Bug Fixes

   * Some functions raised a :exc:`TypeError` when ``None`` was passed; they raise a :exc:`ValueError` now.

.. topic:: :gh:`v6.1.0 - 09.04.2024 <pyTooling/pyTooling/releases/v6.1.0>`

   .. rubric:: Breaking Changes

   * :mod:`pyTooling.Versioning`

     * Removed the method overloads, whose semantics were unclear. The
       :class:`~pyTooling.Versioning.SemanticVersion` constructor is split into ``__init__(major, minor, patch=0,
       build=0, flags=Flags.Clean)`` and the ``Parse(versionString)`` class-method.

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Attributes`

     * Fixed the search for methods with attributes in multiple inheritance scenarios.

.. topic:: :gh:`v6.0.1 - 16.01.2024 <pyTooling/pyTooling/releases/v6.0.1>`

   .. rubric:: Bug Fixes

   * Implemented the bootstrap feature in all modules.

.. topic:: :gh:`v6.0.0 - 14.01.2024 <pyTooling/pyTooling/releases/v6.0.0>`

   .. rubric:: New Features

   * Integrated the package ``pyAttributes`` v2.5.9 as :mod:`pyTooling.Attributes`.

     * The ``AttributeHelperMixin`` mixin-class is replaced by the meta-class features of
       :class:`~pyTooling.MetaClasses.ExtendedType`.
     * :mod:`pyTooling.Attributes.ArgParse` was completely reworked.

   * Integrated the namespace package :mod:`pyTooling.CLIAbstraction` v0.4.1, to minimize maintenance efforts.
   * :mod:`pyTooling.Common`

     * Implemented :func:`~pyTooling.Common.firstElement` and :func:`~pyTooling.Common.lastElement`, and
       :func:`~pyTooling.Common.firstItem` and :func:`~pyTooling.Common.lastItem`.
     * Added ``bind`` to bind a normal function as a method.

   * :mod:`pyTooling.Platform`

     * Added *Cygwin*.

   * :mod:`pyTooling.TerminalUI`

     * Added support for an issue tracker URL.

   .. rubric:: Breaking Changes

   * Renamed ``SemVersion`` to :class:`~pyTooling.Versioning.SemanticVersion` and ``CalVersion`` to
     :class:`~pyTooling.Versioning.CalendarVersion`.
   * Renamed ``firstItem`` to :func:`~pyTooling.Common.firstPair`.
   * Removed the Python 3.7 code and its workarounds.

   .. rubric:: Changes

   * A read-only property uses the :deco:`~pyTooling.Decorators.readonly` decorator instead of
     :class:`property`.
   * Improved exception printing, exception messages and type hints.

   .. rubric:: Documentation

   * Switched from the BuildTheDocs theme to the ReadTheDocs theme, and added tabs and grids via
     ``sphinx-design`` - a description beside its example code, and tabs to switch between Linux and Windows or
     JSON, YAML and XML.
   * Integrated the documentation of ``pyAttributes`` and of :mod:`pyTooling.CLIAbstraction`.
   * Added the *News* chapter.

Version 5.x (2023)
******************

.. topic:: :gh:`v5.0.0 - 02.07.2023 <pyTooling/pyTooling/releases/v5.0.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.MetaClasses`

     * :class:`~pyTooling.MetaClasses.ExtendedType` supports mixin-classes and the delayed creation of slots, and
       generates initializers for annotated fields and annotated class fields, which previously raised because of
       slots (contributed by :gh:`@skoehler <skoehler>`).
     * New exceptions: ``ExtendedTypeError``, ``BaseClassWithoutSlotsError``, ``BaseClassWithNonEmptySlotsError``,
       ``BaseClassIsNotAMixinError`` and :exc:`~pyTooling.MetaClasses.DuplicateFieldInSlotsError`.

   * :mod:`pyTooling.Decorators`

     * Added the decorators :deco:`~pyTooling.MetaClasses.slotted`, :deco:`~pyTooling.MetaClasses.mixin`,
       :deco:`~pyTooling.MetaClasses.singleton`, :deco:`~pyTooling.Decorators.readonly` and
       :deco:`~pyTooling.Decorators.notimplemented`.

   * :mod:`pyTooling.Configuration`

     * Added JSON support.

   * :mod:`pyTooling.Platform`

     * Added ``PythonVersion`` and ``PythonImplementation`` to distinguish Python versions, and CPython from PyPy.

   * :mod:`pyTooling.Graph`

     * Added ``GetVertexByID`` and ``GetVertexByValue``, the vertex operations
       ``IterateAllOutboundPathsAsVertexList``, ``Delete``, ``DeleteEdgeTo``, ``DeleteEdgeFrom``, ``DeleteLinkTo``
       and ``DeleteLinkFrom``, and ``Delete`` on an edge and on a link.

   * ``pyTooling.StateMachine`` is a new package (alpha).

   .. rubric:: Breaking Changes

   * :class:`~pyTooling.MetaClasses.ExtendedType`: renamed ``useSlots`` to ``slots``.
   * Renamed ``ObjectWithSlots`` to ``SlottedObject``, ``SemVersion`` to
     :class:`~pyTooling.Versioning.SemanticVersion` and ``CalVersion`` to
     :class:`~pyTooling.Versioning.CalendarVersion`.
   * Moved ``AbstractClassError`` and ``MustOverrideClassError`` from :mod:`pyTooling.Exceptions` to
     :mod:`pyTooling.MetaClasses`, and the module ``pyTooling.Common.Platform`` to :mod:`pyTooling.Platform`.

   .. rubric:: Changes

   * :class:`~pyTooling.MetaClasses.ExtendedType` supports multiple inheritance and mixins with deferred slots
     (contributed by :gh:`@skoehler <skoehler>`).
   * Improved the performance of :func:`~pyTooling.Common.mergedicts` by 10x, and the error handling in
     :func:`~pyTooling.Common.mergedicts` and :func:`~pyTooling.Common.zipdicts`.

   .. rubric:: Bug Fixes

   * Reworked :class:`~pyTooling.MetaClasses.ExtendedType` for slots in multiple inheritance scenarios, and the
     internal inheritance graphs, which fixes :mod:`pyTooling.Configuration`, ``pyTooling.GraphML`` and
     :mod:`pyTooling.TerminalUI` (contributed by :gh:`@skoehler <skoehler>`).

Version 4.x (2023)
******************

.. topic:: :gh:`v4.0.1 - 26.03.2023 <pyTooling/pyTooling/releases/v4.0.1>`

   .. rubric:: Changes

   * Republished the package to PyPI. Same day as v4.0.0, which carries the changes below.

.. topic:: :gh:`v4.0.0 - 26.03.2023 <pyTooling/pyTooling/releases/v4.0.0>`

   .. rubric:: New Features

   * :mod:`pyTooling.Graph`

     * Graphs support subgraphs, and export them to GraphML: the new classes ``SubGraph``, ``Link`` and ``View``.
     * Added ``Vertex.Link***Vertex`` to link vertices from disjunctive subgraphs, ``Vertex.HasLink***Vertex`` to
       check whether two such vertices are connected, and ``Vertex.Iterate***boundLinks``.
     * Added ``Graph.IterateLinks``, ``Graph.ReverseLinks`` and ``Graph.RemoveLinks``.
     * Added the ``in`` operator for key-value-pairs.

   .. rubric:: Breaking Changes

   * :mod:`pyTooling.Graph`

     * Renamed the ``Link***Vertex`` methods to ``Edge***Vertex`` and the ``HasLink***Vertex`` methods to
       ``HasEdge***Vertex``.
     * Added more generic type variables to the graph classes.
     * Commented out the unimplemented methods, among them ``PathExistsTo``, ``IterateBFS``, ``IterateDFS``,
       ``IterateTopologically`` and ``MinimumSpanningTree``.

   .. rubric:: Bug Fixes

   * :mod:`pyTooling.Graph`

     * Fixed the ``Component`` class and the references to components.

Version 3.x (2023)
******************

.. topic:: :gh:`v3.0.0 - 10.03.2023 <pyTooling/pyTooling/releases/v3.0.0>`

   .. rubric:: New Features

   * A data model for GraphML - graph, node, edge, key, data and subgraph - and a conversion to GraphML XML files
     from pyTooling's graph and tree data structures.
   * Support for FreeBSD in ``Platform``.

   .. rubric:: Breaking Changes

   * Integrated :mod:`pyTooling.TerminalUI` into pyTooling. This is a breaking change, because the two packages
     overlap in one directory.

Jan. 2023 - Graph enhancements
******************************

* Improved exceptions.
* Added ``ConvertToTree`` method to ``Vertex``.
* Added ``Render`` method to ``Node``.

Nov. 2023 - Graph implementation
********************************

* Added an object-oriented graph implementation.

Archive
*******

Attributes
==========

.. only:: html

   Jan. 2024 - Direct integration into pyTooling
   ---------------------------------------------

.. only:: latex

   .. rubric:: Jan. 2024 - Direct integration into pyTooling

* The standalone package ``pyAttributes`` v2.5.1 has been integrated as :mod:`pyTooling.Attributes` into pyTooling
  v6.0.0.


.. only:: html

   Nov. 2021 - Moved to pyTooling
   ------------------------------

.. only:: latex

   .. rubric:: Nov. 2021 - Moved to pyTooling

* Changed repository location from ``Paebbels/pyAttributes`` to ``pyTooling/pyAttributes``.


.. only:: html

   Jan. 2020 - Enhancements
   ------------------------

.. only:: latex

   .. rubric:: Jan. 2020 - Enhancements

* ``GetMethods`` and ``GetAttributes`` adhere to method resolution order (MRO) to find attributes annotated to methods
  from base-classes.
* An ``AttributeHelperMixinclass`` to ease the usage of attributes on a class' methods.


.. only:: html

   Dec. 2019 - Merge from IPCMI
   ----------------------------

.. only:: latex

   .. rubric:: Dec. 2019 - Merge from IPCMI

* Merged latest implementation updates from pyIPCMI.


.. only:: html

   Oct. 2019 - Initial Release
   ---------------------------

.. only:: latex

   .. rubric:: Oct. 2019 - Initial Release

* Basic attribute class.
* Attribute helper classes.
* Package for handling Python's argparse as declarative code.


CallByRef
=========

.. only:: html

   xxx. 20XX - Direct integration into pyTooling
   ---------------------------------------------

.. only:: latex

   .. rubric:: xxx. 20XX - Direct integration into pyTooling

* The namespace package ``pyTooling.CallByRef`` v1.2.1 has been integrated as :mod:`pyTooling.CallByRef` into pyTooling
  vX.X.X.


.. only:: html

   Sep. 2020 - Bug Fixes
   ---------------------

.. only:: latex

   .. rubric:: Sep. 2020 - IBug Fixes

* Some bugfixes.


.. only:: html

   Dec. 2019 - Initial Release
   ---------------------------

.. only:: latex

   .. rubric:: Dec. 2019 - Initial Release

* Call-by-reference implementation for Python.


CLIAbstraction
==============

.. only:: html

   Jan. 2024 - Direct integration into pyTooling
   ---------------------------------------------

.. only:: latex

   .. rubric:: Jan. 2024 - Direct integration into pyTooling

* The namespace package ``pyTooling.CLIAbstraction`` v0.4.1 has been integrated as :mod:`pyTooling.CLIAbstraction` into
  pyTooling v6.0.0.


.. only:: html

   Feb. 2022 - Major Update
   ------------------------

.. only:: latex

   .. rubric:: Major Update

* Reworked names of Argument classes.
* Added missing argument formats like PathArgument.
* Added more unit tests and improved code-coverage.
* Added doc-strings and extended documentation pages.


.. only:: html

   Dec. 2021 - Extracted CLIAbstraction from pyIPCMI
   -------------------------------------------------

.. only:: latex

   .. rubric:: Extracted CLIAbstraction from pyIPCMI

* The CLI abstraction has been extracted from :gh:`pyIPCMI <Paebbels/pyIPCMI>`.


CommonClasses
=============

.. only:: html

   xxx. 20XX - Direct integration into pyTooling
   ---------------------------------------------

.. only:: latex

   .. rubric:: xxx. 20XX - Direct integration into pyTooling

* The namespace package ``pyTooling.CommonClasses`` v0.2.3 has been integrated into pyTooling vX.X.X.


.. only:: html

   Feb. 2021 - Initial Release
   ---------------------------

.. only:: latex

   .. rubric:: Feb. 2021 - Initial Release

* Added ``Version`` class.


Exceptions
==========

.. only:: html

   xxx. 20XX - Direct integration into pyTooling
   ---------------------------------------------

.. only:: latex

   .. rubric:: xxx. 20XX - Direct integration into pyTooling

* The namespace package ``pyTooling.Exceptions`` v1.1.1 has been integrated as :mod:`pyTooling.Exceptions` into
  pyTooling vX.X.X.


.. only:: html

   Sep. 2020 - Unit tests
   ----------------------

.. only:: latex

   .. rubric:: Sep. 2020 - Unit tests

* Added unit tests.


.. only:: html

   Oct. 2019 - Initial Release
   ---------------------------

.. only:: latex

   .. rubric:: Oct. 2019 - Initial Release

* An initial set of exceptions has been extracted from :gh:`pyIPCMI <Paebbels/pyIPCMI>`.


GenericPath
===========

.. only:: html

   xxx. 20XX - Direct integration into pyTooling
   ---------------------------------------------

.. only:: latex

   .. rubric:: xxx. 20XX - Direct integration into pyTooling

* The namespace package ``pyTooling.GenericPath`` v0.2.5 has been integrated as :mod:`pyTooling.GenericPath` into
  pyTooling vX.X.X.

.. only:: html

   Dec. 2021 - Namespace package
   -----------------------------

.. only:: latex

   .. rubric:: Dec. 2021 - Namespace package

* Renamed ``pyGenericPath`` to :mod:`pyTooling.GenericPath`.


.. only:: html

   Oct. 2019 - Initial Release
   ---------------------------

.. only:: latex

   .. rubric:: Oct. 2019 - Initial Release

* An initial set of exceptions has been extracted from :gh:`pyIPCMI <Paebbels/pyIPCMI>`.


MetaClasses
===========

.. only:: html

   xxx. 20XX - Direct integration into pyTooling
   ---------------------------------------------

.. only:: latex

   .. rubric:: xxx. 20XX - Direct integration into pyTooling

* The namespace package ``pyTooling.MetaClasses`` v1.3.1 has been integrated as :mod:`pyTooling.MetaClasses` into
  pyTooling vX.X.X.


.. only:: html

   Aug. 2020 - Overloading
   -----------------------

.. only:: latex

   .. rubric:: Aug. 2020 - Overloading

* First implementation of method overloading via a meta-class.


.. only:: html

   Dec. 2019 - Initial Release
   ---------------------------

.. only:: latex

   .. rubric:: Dec. 2019 - Initial Release

* First singleton metaclass to implement the singleton pattern in Python.


Packaging
=========

.. only:: html

   Dec. 2021 - Direct integration into pyTooling
   ---------------------------------------------

.. only:: latex

   .. rubric:: Dec. 2021 - Direct integration into pyTooling

* The namespace package ``pyTooling.Packaging`` v0.5.0 has been integrated as :mod:`pyTooling.Packaging` into
  pyTooling vX.X.X.


.. only:: html

   Nov. 2021 - Major enhancements
   ------------------------------

.. only:: latex

   .. rubric:: Nov. 2021 - Major enhancements

* Reading package information from Python source code via Python's AST.
* Support more licenses.


.. only:: html

   Nov. 2021 - Initial Release
   ---------------------------

.. only:: latex

   .. rubric:: Nov. 2021 - Initial Release

* Abstract setuptools.setup to ease handling of Python package descriptions.
* Read long description from README.md
* Read package dependencies from requirements.txt
* Construct classifiers
* Construct URLs for packages hosted on GitHub.


TerminalUI
==========

.. only:: html

   xxx. 20XX - Direct integration into pyTooling
   ---------------------------------------------

.. only:: latex

   .. rubric:: xxx. 20XX - Direct integration into pyTooling

* The namespace package ``pyTooling.TerminalUI`` v1.5.9 has been integrated as :mod:`pyTooling.TerminalUI` into pyTooling
  vX.X.X.


.. only:: html

   Nov. 2021 - Namespace package
   -----------------------------

.. only:: latex

   .. rubric:: Nov. 2021 - Namespace package

* Renamed ``pyTerminalUI`` to :mod:`pyTooling.TerminalUI`.


.. only:: html

   Aug. 2020 - Enhancements
   ------------------------

.. only:: latex

   .. rubric:: Aug. 2020 - Enhancements

* New ``ExitOnPrevious***`` methods.


.. only:: html

   Dec. 2019 - Initial Release
   ---------------------------

.. only:: latex

   .. rubric:: Dec. 2019 - Initial Release

* TerminalUI has been extracted from :gh:`pyIPCMI <Paebbels/pyIPCMI>`.
* Basic functionality to use a text based application in a terminal window.
