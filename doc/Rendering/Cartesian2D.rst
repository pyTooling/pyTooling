.. _RENDER/Cartesian2D:

2D Drawings
###########

A renderer draws a :ref:`canvas <STRUCT/Cartesian2D/Canvas2D>`, a :ref:`group <STRUCT/Cartesian2D/Group2D>` or a
single drawable element in a file format. The renderers live in :mod:`pyTooling.Cartesian2D.Render`:

* :class:`~pyTooling.Cartesian2D.Render.SVG.SVGRenderer` writes an SVG image - see
  :ref:`RENDER/Cartesian2D/SVG`.
* :class:`~pyTooling.Cartesian2D.Render.TikZ.TikZRenderer` writes a TikZ picture for LaTeX - see
  :ref:`RENDER/Cartesian2D/TikZ`.
* :class:`~pyTooling.Cartesian2D.Render.Matplotlib.MatplotlibRenderer` writes a PNG, PDF or SVG image with
  :term:`matplotlib` - see :ref:`RENDER/Cartesian2D/Matplotlib`.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Drawing`
      |rarr| The drawable shapes, segments and texts the renderers draw.
   :ref:`TRACING/Render`
      |rarr| The renderers drawing a software execution trace as a Gantt chart.

A renderer is created for the element it draws. :meth:`~pyTooling.Cartesian2D.Render.Renderer.Render` returns the
drawing, :meth:`~pyTooling.Cartesian2D.Render.Renderer.Write` writes it to a file in the format the file's suffix names,
one of :attr:`~pyTooling.Cartesian2D.Render.Renderer.FORMATS`, a :class:`~pyTooling.Common.StringEnum` of the file
suffixes a renderer writes (e.g. :class:`~pyTooling.Cartesian2D.Render.Matplotlib.MatplotlibFormat`). Missing parent
directories are created, and the drawing is rendered before the file is opened, so a failing rendering leaves an
existing file intact. A directory or file which can't be written raises :exc:`~pyTooling.Cartesian2D.Cartesian2DError`.

.. code-block:: Python

   from pathlib                          import Path
   from pyTooling.Cartesian2D            import Point2D, Size2D
   from pyTooling.Cartesian2D.Drawing    import CurrentColor, Fill, Rectangle, Stroke, Text, TextAlignment
   from pyTooling.Cartesian2D.Groups     import Canvas2D, YAxisDirection
   from pyTooling.Cartesian2D.Render.SVG import SVGRenderer

   canvas = Canvas2D(YAxisDirection.Down, Size2D(60, 30))
   Rectangle(
       Point2D(5, 5), Point2D(55, 5), Point2D(55, 25), Point2D(5, 25),
       stroke=Stroke(1, CurrentColor()),
       parent=canvas
   )
   Text(Point2D(30, 19), "Box", alignment=TextAlignment.Center, fill=Fill(CurrentColor()), parent=canvas)

   renderer = SVGRenderer(canvas, title="A box")
   svg =      renderer.Render()          # '<svg xmlns="http://www.w3.org/2000/svg" version="1.1" ...'
   renderer.Write(Path("Box.svg"))

.. pytooling:canvas::
   :caption: The canvas of the example.

   canvas = Canvas2D(YAxisDirection.Down, Size2D(60, 30))
   Rectangle(
       Point2D(5, 5), Point2D(55, 5), Point2D(55, 25), Point2D(5, 25),
       stroke=Stroke(1, CurrentColor()),
       parent=canvas
   )
   Text(Point2D(30, 19), "Box", alignment=TextAlignment.Center, fill=Fill(CurrentColor()), parent=canvas)

Every renderer draws a drawing alike:

* **Units** - one unit of the coordinates is one point (1/72 inch) of the drawing, like the size of a font and the
  width of a stroke.
* **The drawn area** (:attr:`~pyTooling.Cartesian2D.Render.Renderer.Extent`) is the canvas'
  :attr:`~pyTooling.Cartesian2D.Groups.Canvas2D.Size`, if it has one, else the decorated bounding box of what is drawn,
  which includes strokes, the markers of lines and ports, and labels. The ``margin`` is added on each side. A canvas
  without a size and without children has no area and raises :exc:`~pyTooling.Cartesian2D.Groups.EmptyGroupError`.
* **Up is up** - what is on top of the canvas is on top of the drawing, for both
  :class:`~pyTooling.Cartesian2D.Groups.YAxisDirection` values.
* **A single element** is drawn at its absolute position, in the direction of its canvas' y-axis. An element without
  a canvas is drawn with the y-axis pointing up.
* **Every drawable class** of :mod:`pyTooling.Cartesian2D.Drawing` is rendered, and a class derived from one like its
  base-class. An element of a geometry class, like a :class:`pyTooling.Cartesian2D.Shapes.Circle`, has no style and
  raises :exc:`TypeError`.
* **Texts** are placed line by line with the metrics of the text's
  :attr:`~pyTooling.Cartesian2D.Drawing.Text.BoundingBox`: the first baseline is ``0.8`` font sizes below the text's
  top, and each further line is :attr:`~pyTooling.Cartesian2D.Drawing.Text.LineHeight` font sizes lower. So a layout
  computed from the bounding boxes fits the drawing, as far as the font's real glyphs match the estimate.
* **Dashes and dots** of a :class:`~pyTooling.Cartesian2D.Drawing.Stroke` are
  :attr:`~pyTooling.Cartesian2D.Render.Renderer.DASH_PATTERN` and
  :attr:`~pyTooling.Cartesian2D.Render.Renderer.DOT_PATTERN` long: a dash and a gap, or a dot and a gap, as multiples of
  the stroke's width.
* **Patterns** of a :class:`~pyTooling.Cartesian2D.Drawing.PatternFill` have the same angle, distance and place in all
  renderers: they are fixed to the origin of the drawing (:ref:`STRUCT/Cartesian2D/PatternFill`). The pattern is drawn
  on its background and below the area's outline. A pattern of a class the renderer doesn't know raises
  :exc:`TypeError`.
* **An invisible element** - without a stroke and without a fill - is written anyway, so the drawing's structure
  stays.
* **Markers of ports** are drawn at the port's position, after their shape or inside their group after its children.
  The drawn area of a drawing without a canvas size is the decorated bounding box, so it includes them.
* **Line markers** at the start or end of a line are drawn after the line, which ends where a marker covers it
  (:ref:`STRUCT/Cartesian2D/LineMarkers`).
* **Labels** of a shape are drawn after the shape and the markers of its ports, those of a group inside the group after
  the markers of its ports, in insertion order, at the label's position. The decorated bounding box includes their
  estimated boxes.

Only the :ref:`SVG renderer <RENDER/Cartesian2D/SVG/Groups>` writes a group's
:attr:`~pyTooling.Cartesian2D.Groups.Group2D.Identifier`, :attr:`~pyTooling.Cartesian2D.Groups.Group2D.CSSClasses` and
:attr:`~pyTooling.Cartesian2D.Groups.Group2D.Tooltip`. The other renderers ignore them.

A renderer for another format derives from :class:`~pyTooling.Cartesian2D.Render.Renderer`, names the file formats it
writes as a :class:`~pyTooling.Common.StringEnum` of file suffixes in
:attr:`~pyTooling.Cartesian2D.Render.Renderer.FORMATS`, and implements
:meth:`~pyTooling.Cartesian2D.Render.Renderer.Render`, ``_Encode`` and one method per kind of element, like
``_RenderCircle``, ``_RenderMarker`` for the marker of a port and ``_RenderLabel`` for the text of a label.
``_RenderElement`` chooses the method by the element's class.


.. _RENDER/Cartesian2D/SVG:

SVG
***

:class:`~pyTooling.Cartesian2D.Render.SVG.SVGRenderer` writes an SVG 1.1 image as text, without XML declaration and
external resources; it needs no third-party package. The size is given in points (``width="60pt"``), and a
``viewBox`` in the drawing's units lets the image scale. A ``title`` becomes the image's ``<title>``. The same drawing
gives the same text.

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - Element
     - SVG element
   * - :class:`~pyTooling.Cartesian2D.Drawing.LineSegment2D`
     - ``<line>``
   * - :class:`~pyTooling.Cartesian2D.Drawing.ArcSegment2D`,
       :class:`~pyTooling.Cartesian2D.Drawing.EllipticalArcSegment2D`,
       :class:`~pyTooling.Cartesian2D.Drawing.QuadraticBezierSegment2D`,
       :class:`~pyTooling.Cartesian2D.Drawing.CubicBezierSegment2D`
     - ``<path>`` with one command ``A``, ``Q`` or ``C``; an elliptical ``A`` with both radii and the axis' angle
   * - :class:`~pyTooling.Cartesian2D.Drawing.Polygon`, :class:`~pyTooling.Cartesian2D.Drawing.Triangle`,
       :class:`~pyTooling.Cartesian2D.Drawing.RightTriangle`, :class:`~pyTooling.Cartesian2D.Drawing.IsoscelesTriangle`,
       :class:`~pyTooling.Cartesian2D.Drawing.EquilateralTriangle`, :class:`~pyTooling.Cartesian2D.Drawing.Trapezium`,
       :class:`~pyTooling.Cartesian2D.Drawing.Parallelogram`, :class:`~pyTooling.Cartesian2D.Drawing.Rectangle`,
       :class:`~pyTooling.Cartesian2D.Drawing.Square`, :class:`~pyTooling.Cartesian2D.Drawing.Rhombus`,
       :class:`~pyTooling.Cartesian2D.Drawing.Kite`, :class:`~pyTooling.Cartesian2D.Drawing.RegularPolygon`
     - ``<polygon>``
   * - :class:`~pyTooling.Cartesian2D.Drawing.CorneredPolygon`
     - ``<path>`` of its outline, ``M`` at its start, a command per segment and ``Z``
   * - :class:`~pyTooling.Cartesian2D.Drawing.Circle`
     - ``<circle>``
   * - :class:`~pyTooling.Cartesian2D.Drawing.Ellipse`
     - ``<ellipse>``, rotated in the direction of its first axis
   * - :class:`~pyTooling.Cartesian2D.Drawing.CircularSector`
     - ``<path>``, ``M`` at the center, ``L`` to the arc's start point, ``A`` and ``Z``
   * - :class:`~pyTooling.Cartesian2D.Drawing.CircularSegment`
     - ``<path>``, ``M`` at the arc's start point, ``A`` and ``Z`` along the chord
   * - :class:`~pyTooling.Cartesian2D.Drawing.Annulus`
     - ``<path>`` of both circles with ``fill-rule="evenodd"``, so the hole stays free
   * - :class:`~pyTooling.Cartesian2D.Drawing.AnnularSector`
     - ``<path>``, ``M`` at the outer arc's start point, ``A``, ``L``, ``A`` back and ``Z``
   * - :class:`~pyTooling.Cartesian2D.Drawing.EllipticalSector`
     - ``<path>``, ``M`` at the center, ``L``, an elliptical ``A`` with both radii and the axis' angle, and ``Z``
   * - :class:`~pyTooling.Cartesian2D.Drawing.EllipticalSegment`
     - ``<path>``, ``M`` at the arc's start point, an elliptical ``A`` and ``Z`` along the chord
   * - :class:`~pyTooling.Cartesian2D.Drawing.Path`, :class:`~pyTooling.Cartesian2D.Drawing.Polyline`
     - ``<path>``, a command per segment, ``Z`` for a closed path
   * - :class:`~pyTooling.Cartesian2D.Drawing.Text`
     - ``<text>``, a ``<tspan>`` per line for a text of several lines
   * - :class:`~pyTooling.Cartesian2D.Groups.Group2D`
     - ``<g>``, moved by ``transform="translate(x,y)"``, a rotated group by ``transform="translate(x,y) rotate(a)"``,
       with ``id``, ``class`` and ``<title>``, if the group :ref:`has them <RENDER/Cartesian2D/SVG/Groups>`

The y-axis of SVG points down. On a canvas with the y-axis pointing up, every y-coordinate and the angle of ``rotate``
are negated, so the ``viewBox`` starts at the negated top of the drawn area, and a counterclockwise rotation stays
counterclockwise. A single element inside a group is wrapped in a ``<g>`` moved to its frame's absolute offset and
rotated by its absolute rotation.

A color is written as ``#rrggbb``, a translucent one with ``stroke-opacity`` or ``fill-opacity``.
:class:`~pyTooling.Cartesian2D.Drawing.CurrentColor` is written as ``currentColor``: the image takes the text color of
the page it is embedded in, so it suits light and dark pages. An element without a fill gets ``fill="none"``, as SVG
fills by default. A font's family is written as is, so a generic family like ``monospace`` or a font name both work.
Texts stay text: they can be selected and searched in the image.

The width of a text is estimated from its font's :attr:`~pyTooling.Cartesian2D.Drawing.Font.CharacterWidth`, but a
viewer draws the text with the font it has. For example, a character of Consolas is narrower than one of Courier New. In
a monospaced font (:attr:`~pyTooling.Cartesian2D.Drawing.Font.IsMonospaced`), each line has its computed width as
attribute ``textLength``. Then a viewer adjusts the distances of the characters, so the text ends where the drawing
expects it, and the place of each character is known.

.. code-block:: Python

   font = Font("monospace", 10, isMonospaced=True)

The outline of an acute corner ends in a tip up to 10 times the stroke's width long (``stroke-miterlimit="10"``), as in
TikZ; a longer tip is cut off.


.. _RENDER/Cartesian2D/SVG/Patterns:

Patterns
========

A :ref:`pattern <STRUCT/Cartesian2D/PatternFill>` is written as ``<pattern>`` into the ``<defs>`` of the image, and the
areas refer to it by ``fill="url(#...)"``.

.. code-block:: Python

   Rectangle(
     Point2D(5, 5), Point2D(55, 5), Point2D(55, 25), Point2D(5, 25),
     fill=HatchFill(RGBAColor(0, 0, 255), background=RGBAColor(255, 255, 0)),
     parent=canvas
   )

.. code-block:: XML

   <defs>
     <pattern id="hatch-45-4-1-0000ff-on-ffff00" width="4" height="4" patternUnits="userSpaceOnUse"
              patternTransform="rotate(45)">
       <rect width="4" height="4" fill="#ffff00" />
       <path d="M 0,2 H 4" stroke-width="1" stroke="#0000ff" />
     </pattern>
   </defs>
   <polygon points="5,5 55,5 55,25 5,25" fill="url(#hatch-45-4-1-0000ff-on-ffff00)" />

* Equal patterns are written once. An area in a moved or rotated group needs another ``patternTransform``, so the
  pattern stays at its place in the drawing. Then the same fill is written once per such place.
* The identifier is composed of the kind, angle, distance, width and colors of the pattern. So two patterns with the
  same identifier are equal, also if they are in several images of one HTML page. An ``identifierPrefix`` is put before
  the identifiers of patterns, too.
* A group with the identifier of a pattern raises :exc:`~pyTooling.Cartesian2D.DuplicateIdentifierError`.
* The ``currentColor`` of a pattern is the text color of the image. If a stylesheet sets another color for a group, the
  pattern keeps the color of the image.

.. attention::

   If several images are embedded inline in one HTML page, and their text colors differ, give each image its own
   ``identifierPrefix``. Otherwise a pattern with ``currentColor`` has the text color of the first image in all of them.


.. _RENDER/Cartesian2D/SVG/Groups:

Identifier, CSS Classes and Tooltip
===================================

The :ref:`identifier, CSS classes and tooltip <STRUCT/Cartesian2D/Group2D/SVG>` of a group become the attributes ``id``
and ``class``, and the first child ``<title>``:

.. code-block:: Python

   group = Group2D(
     Offset2D(10, 20),
     (Circle(Point2D(0, 0), 5, fill=Fill(CurrentColor())), ),
     identifier="job-3",
     cssClasses=("job", "failed"),
     tooltip="Unit testing",
     parent=canvas
   )

.. code-block:: XML

   <g id="job-3" class="job failed" transform="translate(10,20)">
     <title>Unit testing</title>
     <circle cx="0" cy="0" r="5" fill="currentColor" />
   </g>

* A stylesheet or a script of the HTML page reaches the groups of an image, which is embedded inline as ``<svg>``. In an
  image embedded by ``<img>``, a browser shows no tooltips.
* A browser shows a tooltip over the painted parts of a group. A shape without a fill shows it over its outline only. If
  groups are nested, the innermost tooltip is shown. Outside of these groups, the ``title`` of the image is shown.
* Two groups with the same identifier in one image raise
  :exc:`~pyTooling.Cartesian2D.DuplicateIdentifierError`, when the drawing is rendered.
* An identifier has to be unique in the whole HTML page, too. When a page embeds several images inline, give each image
  its own ``identifierPrefix``. It's put before the identifier of each group. The CSS classes have no prefix, so one
  stylesheet fits all images.

.. code-block:: Python

   first =  SVGRenderer(canvas, identifierPrefix="chart1-").Render()   # <g id="chart1-job-3" class="job failed" ...>
   second = SVGRenderer(canvas, identifierPrefix="chart2-").Render()   # <g id="chart2-job-3" class="job failed" ...>


.. _RENDER/Cartesian2D/TikZ:

TikZ
****

:class:`~pyTooling.Cartesian2D.Render.TikZ.TikZRenderer` writes a ``tikzpicture`` environment as text; it needs no
third-party package, and a LaTeX document needs only ``\usepackage{tikz}``. The picture's unit is one point
(``x=1pt, y=1pt``), and ``\useasboundingbox`` sets its size to the drawn area. :meth:`Write()
<pyTooling.Cartesian2D.Render.Renderer.Write>` writes a file with the suffix ``.tex`` or ``.tikz``, to be included
with ``\input``.

.. code-block:: LaTeX

   \begin{figure}
     \centering
     \input{Box.tex}
     \caption{A box.}
   \end{figure}

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - Element
     - TikZ
   * - :class:`~pyTooling.Cartesian2D.Drawing.LineSegment2D`
     - ``\path (x,y) -- (x,y);``
   * - :class:`~pyTooling.Cartesian2D.Drawing.ArcSegment2D`
     - ``\path (x,y) arc[start angle=..., delta angle=..., radius=...];``
   * - :class:`~pyTooling.Cartesian2D.Drawing.EllipticalArcSegment2D`
     - ``\path (x,y) arc[start angle=..., delta angle=..., x radius=..., y radius=...];``, for a tilted first axis
       in a scope ``{[rotate=...] arc[...]}`` inside the path
   * - :class:`~pyTooling.Cartesian2D.Drawing.QuadraticBezierSegment2D`,
       :class:`~pyTooling.Cartesian2D.Drawing.CubicBezierSegment2D`
     - ``\path (x,y) .. controls (x,y) and (x,y) .. (x,y);``
   * - :class:`~pyTooling.Cartesian2D.Drawing.Polygon`, :class:`~pyTooling.Cartesian2D.Drawing.Triangle`,
       :class:`~pyTooling.Cartesian2D.Drawing.RightTriangle`, :class:`~pyTooling.Cartesian2D.Drawing.IsoscelesTriangle`,
       :class:`~pyTooling.Cartesian2D.Drawing.EquilateralTriangle`, :class:`~pyTooling.Cartesian2D.Drawing.Trapezium`,
       :class:`~pyTooling.Cartesian2D.Drawing.Parallelogram`, :class:`~pyTooling.Cartesian2D.Drawing.Rectangle`,
       :class:`~pyTooling.Cartesian2D.Drawing.Square`, :class:`~pyTooling.Cartesian2D.Drawing.Rhombus`,
       :class:`~pyTooling.Cartesian2D.Drawing.Kite`, :class:`~pyTooling.Cartesian2D.Drawing.RegularPolygon`
     - ``\path (x,y) -- ... -- cycle;``
   * - :class:`~pyTooling.Cartesian2D.Drawing.CorneredPolygon`
     - ``\path`` of its outline, an operation per segment, ``-- cycle;``
   * - :class:`~pyTooling.Cartesian2D.Drawing.Circle`
     - ``\path (x,y) circle[radius=...];``
   * - :class:`~pyTooling.Cartesian2D.Drawing.Ellipse`
     - ``\path (x,y) ellipse[x radius=..., y radius=..., rotate=...];``
   * - :class:`~pyTooling.Cartesian2D.Drawing.CircularSector`
     - ``\path (x,y) -- (x,y) arc[start angle=..., delta angle=..., radius=...] -- cycle;``
   * - :class:`~pyTooling.Cartesian2D.Drawing.CircularSegment`
     - ``\path (x,y) arc[start angle=..., delta angle=..., radius=...] -- cycle;``
   * - :class:`~pyTooling.Cartesian2D.Drawing.Annulus`
     - ``\path[even odd rule] (x,y) circle[radius=...] (x,y) circle[radius=...];``
   * - :class:`~pyTooling.Cartesian2D.Drawing.AnnularSector`
     - ``\path (x,y) arc[...] -- (x,y) arc[...] -- cycle;``, the inner arc with a negative ``delta angle``
   * - :class:`~pyTooling.Cartesian2D.Drawing.EllipticalSector`
     - ``\path (x,y) -- (x,y) arc[..., x radius=..., y radius=...] -- cycle;``, the ``arc`` of a tilted first axis
       in a scope ``{[rotate=...] arc[...]}``
   * - :class:`~pyTooling.Cartesian2D.Drawing.EllipticalSegment`
     - ``\path (x,y) arc[..., x radius=..., y radius=...] -- cycle;``, the ``arc`` of a tilted first axis in a scope
       ``{[rotate=...] arc[...]}``
   * - :class:`~pyTooling.Cartesian2D.Drawing.Path`, :class:`~pyTooling.Cartesian2D.Drawing.Polyline`
     - ``\path`` with an operation per segment, ``-- cycle`` for a closed path
   * - :class:`~pyTooling.Cartesian2D.Drawing.Text`
     - ``\node`` per line, anchored on the line's baseline
   * - :class:`~pyTooling.Cartesian2D.Groups.Group2D`
     - ``scope``, moved by ``shift={(x,y)}``, a rotated group by ``shift={(x,y)}, rotate=a, transform shape``

The y-axis of TikZ points up. On a canvas with the y-axis pointing down, every y-coordinate and every angle is negated.
``transform shape`` rotates the nodes of a text in a rotated group too.
A quadratic Bezier segment is written as the cubic one with the same curve: TikZ's ``.. controls (c) ..`` uses its
one control point twice, which is another curve.

A stroke is written as the options ``draw``, ``line width`` and ``dash pattern``, a fill as ``fill``. A color is an RGB
color of the LaTeX package ``xcolor``, ``{rgb,255:red,...;green,...;blue,...}``, a translucent one with
``draw opacity``, ``fill opacity`` or ``text opacity``. :class:`~pyTooling.Cartesian2D.Drawing.CurrentColor` is TikZ's
current color: a bare ``draw`` or ``fill``, and no color for a text, so the picture takes the color of the surrounding
text.

A :ref:`pattern <STRUCT/Cartesian2D/PatternFill>` is written as option ``path picture``: its lines are drawn by a
``\foreach`` loop, and TikZ cuts them off at the area's border. A row of dots is a line with a ``dash pattern`` and
round ends. It needs no TikZ library, and the pattern is scaled and rotated together with the picture, e.g. by
``\resizebox``.

.. code-block:: LaTeX

   \path[path picture={
     \path[draw=., draw opacity=1, line width=1pt, solid] \foreach \y in {0,...,2} {(0,{2+4*\y}) -- (8,{2+4*\y})};
   }]
     (0,0) -- (8,0) -- (8,8) -- (0,8) -- cycle;

.. note::

   TikZ has a library for patterns, ``patterns.meta``, e.g. ``pattern={Lines[angle=45,distance=4pt]}``. The code of an
   area is shorter with it. The renderer doesn't use it for two reasons:

   * Each document with such a picture has to load the library by ``\usetikzlibrary{patterns.meta}``.
   * The pattern belongs to the page, not to the picture. If the picture is scaled by ``\resizebox`` or rotated by
     ``\rotatebox``, the area changes, but the distance and the angle of its lines stay. So a picture scaled to the half
     has half as many lines.

A text's font family is mapped to a LaTeX font command by the parameter ``fontFamilies``; by default, the generic
families ``monospace``, ``sans-serif`` and ``serif`` of
:attr:`~pyTooling.Cartesian2D.Render.TikZ.TikZRenderer.FONT_FAMILIES` are mapped to ``\ttfamily``, ``\sffamily`` and
``\rmfamily``. Another family raises :exc:`ValueError`: add it to the mapping. Bold, small caps and the posture add
``\bfseries``, ``\scshape`` and ``\itshape`` or ``\slshape``; the font size and the line height are set with
``\fontsize``. The special characters of LaTeX are escaped. TikZ can't outline the glyphs of a text, so a text with a
stroke raises :exc:`ValueError`.


.. _RENDER/Cartesian2D/TikZ/Characters:

Characters
==========

A text is written as is, also an emoji. Whether a character is typeset depends on the LaTeX engine and the fonts of the
document: LuaLaTeX supports Unicode, and typesets emoji, if the document has a font for them. Without such a font, it
leaves out the character, and writes ``Missing character`` into its log file. pdfLaTeX stops with an error at a
character it doesn't know.

.. code-block:: LaTeX

   \usepackage{fontspec}
   \directlua{luaotfload.add_fallback("emoji", {"NotoColorEmoji:mode=harf;"})}
   \setsansfont{DejaVu Sans}[RawFeature={fallback=emoji}]

Superscript digits, like in ``10⁶``, are written by ``\textsuperscript``, and a narrow space as ``\,``, as the standard
fonts of LaTeX don't have them.

Parameter ``characters`` names LaTeX code for a character, which is written instead. It works for any character, e.g.
for an arrow in a document for pdfLaTeX.

LaTeX accepts no control characters, like the one starting a terminal's escape sequence. The renderer draws an empty box
at its place, and reports an :class:`~pyTooling.Cartesian2D.Render.UnsupportedCharacterWarning` to the
:class:`~pyTooling.Warning.WarningCollector`.

.. code-block:: Python

   with WarningCollector() as collector:
     TikZRenderer(canvas, characters={"→": r"$\rightarrow$"}).Write(Path("Chart.tex"))

   for warning in collector.Warnings:
     print(warning)             # Character '\x1b' can't be typeset by LaTeX.


.. _RENDER/Cartesian2D/Matplotlib:

Matplotlib
**********

:class:`~pyTooling.Cartesian2D.Render.Matplotlib.MatplotlibRenderer` draws with :term:`matplotlib` and writes a PNG,
PDF or SVG image: :meth:`Render() <pyTooling.Cartesian2D.Render.Matplotlib.MatplotlibRenderer.Render>` takes the format,
PNG by default, and returns the image file's content as :class:`bytes`. matplotlib is an optional dependency, installed
by the extra ``pyTooling[diagram]``. It is imported when a drawing is rendered, so the module imports without it;
rendering without it raises :exc:`~pyTooling.Exceptions.MissingDependencyError`. matplotlib's object API is used, so
no global :mod:`~matplotlib.pyplot` state is touched and no display is needed.

.. code-block:: Python

   from pathlib                                 import Path
   from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibFormat, MatplotlibRenderer

   png = MatplotlibRenderer(canvas).Render()
   pdf = MatplotlibRenderer(canvas).Render(MatplotlibFormat.PDF)
   MatplotlibRenderer(canvas, dpi=288, background=None).Write(Path("Box.png"))

The figure is as large as the drawn area, one point per unit, so a PNG image has ``dpi / 72`` pixels per unit:
``dpi=144``, the default, gives two. The ``background`` is white by default; ``None`` makes it transparent. The axes
fill the figure and are hidden; their y-axis is inverted for a canvas with the y-axis pointing down.

A line segment, an arc, an elliptical arc, a Bezier segment, a path and a polyline become a
:class:`~matplotlib.patches.PathPatch`; an arc is approximated by cubic Bezier curves, as matplotlib does for every arc,
an elliptical arc by the image of the curves of the circular arc with its parametric angles. A polygon, a circle and an
ellipse become a :class:`~matplotlib.patches.Polygon`, :class:`~matplotlib.patches.Circle` and
:class:`~matplotlib.patches.Ellipse`, a circular sector a :class:`~matplotlib.patches.Wedge`. A cornered polygon and a
circular segment have no patch of their own: they become a :class:`~matplotlib.patches.PathPatch` of their outline. An
annulus becomes a :class:`~matplotlib.patches.Annulus`, an annular sector a :class:`~matplotlib.patches.Wedge` with a
``width``. An elliptical sector and segment have no filled patch of their own: they become a
:class:`~matplotlib.patches.PathPatch` of their outline.

An area with a :ref:`pattern <STRUCT/Cartesian2D/PatternFill>` becomes up to three patches: the background, the lines or
dots with the area's border as clip path, and the outline.

.. note::

   A patch of matplotlib has a feature for patterns, ``hatch``. The renderer doesn't use it, as it's too limited to give
   the same picture as the other renderers:

   * The lines have one of four directions, selected by a letter: ``-``, ``/``, ``|`` and ``\``. ``+`` and ``x`` are
     crossed lines. Another angle isn't possible.
   * The distance of the lines is no number. Repeating the letter, like ``//`` or ``///``, draws more lines, so the
     distance can be chosen in steps only.
   * The size and the distance of dots are selected the same way, by the letters ``.``, ``o`` and ``O``.

Each line of a text is a :class:`~matplotlib.text.Text`, aligned on its baseline; a text's stroke outlines the glyphs
with a path effect. The artists are placed at their absolute positions, so a group isn't kept as a unit: an
:class:`~matplotlib.transforms.Affine2D` transform rotates and moves the coordinates of each element's frame, an
ellipse's and a wedge's angles add the frame's rotation, and a text's lines are rotated about their anchors.

:class:`~pyTooling.Cartesian2D.Drawing.CurrentColor` is drawn in its
:meth:`~pyTooling.Cartesian2D.Drawing.CurrentColor.ToRGBA` color, black. A font's family is handed to matplotlib, which
resolves a generic family and an installed font name.

.. attention::

   In a PNG image of matplotlib, the tip of an acute corner's outline is cut off, if it's longer than 4 times the
   stroke's width; in a PDF image, if it's longer than 10 times, as by the other renderers.

   matplotlib doesn't draw small caps: a text with a font with
   :attr:`~pyTooling.Cartesian2D.Drawing.Font.SmallCaps` is drawn in the font's normal letters. In an SVG image of
   matplotlib, texts stay text, but the image is matplotlib's: use the
   :ref:`SVG renderer <RENDER/Cartesian2D/SVG>` for an SVG image with groups and ``currentColor``.
