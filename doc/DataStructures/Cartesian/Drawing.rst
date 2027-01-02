.. _STRUCT/Cartesian2D/Drawing:

Drawing
#######

The styles live in :mod:`pyTooling.Cartesian2D.Drawing`. They are **values**: their properties are read-only, they
compare with ``==`` and ``!=`` by value and are hashable, so any number of elements can share one style object. A
style of another type in a comparison raises :exc:`TypeError`.

.. code-block:: Python

   from pyTooling.Cartesian2D.Drawing import Fill, Font, LineStyle, RGBAColor, Stroke

   black =   RGBAColor(0, 0, 0)
   outline = Stroke(1.5, black, LineStyle.Dashed)
   shade =   Fill(RGBAColor.Parse("#ff800080"))
   label =   Font("monospace", 10, bold=True)

   shade.Color.Alpha                  # 0.50196...
   shade.Color.ToHex()                # '#ff800080'
   outline == Stroke(1.5, black, LineStyle.Dashed)   # True


.. _STRUCT/Cartesian2D/Color:

Color
*****

:class:`~pyTooling.Cartesian2D.Drawing.Color` is the abstract base-class of all colors. A color is given in a color
system, and every color converts to red, green and blue components and an opacity with
:meth:`~pyTooling.Cartesian2D.Drawing.Color.ToRGBA`, so a renderer handles any color. A stroke or fill takes a color of
any color system. A further color system, like HSL or CMYK, is a class derived from
:class:`~pyTooling.Cartesian2D.Drawing.Color` implementing :meth:`~pyTooling.Cartesian2D.Drawing.Color.ToRGBA`.

An :class:`~pyTooling.Cartesian2D.Drawing.RGBAColor` has a :attr:`~pyTooling.Cartesian2D.Drawing.RGBAColor.Red`,
:attr:`~pyTooling.Cartesian2D.Drawing.RGBAColor.Green` and :attr:`~pyTooling.Cartesian2D.Drawing.RGBAColor.Blue`
component, integers from 0 to 255, and an opacity :attr:`~pyTooling.Cartesian2D.Drawing.RGBAColor.Alpha` from ``0.0``
(transparent) to ``1.0`` (opaque, the default). A component out of range raises :exc:`ValueError`. Its
:meth:`~pyTooling.Cartesian2D.Drawing.RGBAColor.ToRGBA` returns the color itself.

:meth:`~pyTooling.Cartesian2D.Drawing.RGBAColor.Parse` reads the hexadecimal form of CSS and SVG, ``#rrggbb`` or
``#rrggbbaa``, and :meth:`~pyTooling.Cartesian2D.Drawing.RGBAColor.ToHex` and :func:`str` return it. The opacity is
stored as given, but written with two hexadecimal digits, so ``ToHex()`` rounds it to a multiple of 1/255.

:class:`~pyTooling.Cartesian2D.Drawing.CurrentColor` is the foreground color of the medium a drawing is rendered to,
like ``currentColor`` in CSS and SVG: an SVG image drawn in it takes the text color of the page it is embedded in, a
TikZ picture the current color of the document. There is only one current color: every instantiation returns the same
object. A medium without a foreground color, like a PNG image, gets its
:meth:`~pyTooling.Cartesian2D.Drawing.CurrentColor.ToRGBA`, opaque black.


.. _STRUCT/Cartesian2D/Stroke:

Stroke and Fill
***************

A :class:`~pyTooling.Cartesian2D.Drawing.Stroke` is the style of a line or an outline: a positive
:attr:`~pyTooling.Cartesian2D.Drawing.Stroke.Width` in the unit of the coordinates, a
:attr:`~pyTooling.Cartesian2D.Drawing.Stroke.Color` and a :class:`~pyTooling.Cartesian2D.Drawing.LineStyle`: ``Solid``
(the default), ``Dashed`` or ``Dotted``. A :class:`~pyTooling.Cartesian2D.Drawing.Fill` is the style of an area, its
:attr:`~pyTooling.Cartesian2D.Drawing.Fill.Color`.

.. pytooling:canvas::
   :caption: The line styles, and two fills with an opacity of 0.5.

   from DrawingStyles import INK, LINE

   for y, style in ((60, LineStyle.Solid), (40, LineStyle.Dashed), (20, LineStyle.Dotted)):
     LineSegment2D(Point2D(0, y), Point2D(100, y), stroke=Stroke(1, CurrentColor(), style), parent=canvas)
     Text(Point2D(110, y - 3), style.name, fill=INK, parent=canvas)

   for x, color in ((190, RGBAColor(70, 130, 180, 0.5)), (220, RGBAColor(230, 120, 30, 0.5))):
     Square(
       Point2D(x, 10), Point2D(x + 50, 10), Point2D(x + 50, 60), Point2D(x, 60),
       stroke=LINE, fill=Fill(color), parent=canvas
     )


.. _STRUCT/Cartesian2D/PatternFill:

Patterns
========

A :class:`~pyTooling.Cartesian2D.Drawing.PatternFill` is a fill with lines or dots. A reader distinguishes areas with
different patterns without colors, e.g. in a black and white print, or if the reader can't distinguish the colors.
Every parameter and property taking a :class:`~pyTooling.Cartesian2D.Drawing.Fill` for an area accepts a pattern.

.. pytooling:canvas::
   :caption: Four bars without colors, and a legend with cells of 14 x 10 points.
   :show-code:

   pen =  Stroke(1, CurrentColor())
   ink =  Fill(CurrentColor())
   font = Font("sans-serif", 9)
   bars = (
     ("passed",  120, None),
     ("failed",  45,  HatchFill(CurrentColor())),
     ("skipped", 70,  DotFill(CurrentColor())),
     ("running", 95,  CrossHatchFill(CurrentColor(), lineWidth=0.5))
   )

   for row, (name, width, fill) in enumerate(bars):
     y = 60 - 18 * row
     Rectangle(
       Point2D(0, y), Point2D(width, y), Point2D(width, y + 11), Point2D(0, y + 11),
       stroke=pen, fill=fill, parent=canvas
     )
     Rectangle(
       Point2D(160, y), Point2D(174, y), Point2D(174, y + 10), Point2D(160, y + 10),
       stroke=pen, fill=fill, parent=canvas
     )
     Text(Point2D(182, y + 2), name, font=font, fill=ink, parent=canvas)

There are three kinds of patterns:

* :class:`~pyTooling.Cartesian2D.Drawing.HatchFill` - parallel lines. An angle of 0 degrees gives horizontal lines, an
  angle of 90 degrees vertical lines.
* :class:`~pyTooling.Cartesian2D.Drawing.CrossHatchFill` - parallel lines crossed by perpendicular lines.
* :class:`~pyTooling.Cartesian2D.Drawing.DotFill` - dots at the corners of squares.

.. list-table::
   :header-rows: 1
   :widths: 20 15 65

   * - Parameter
     - Default
     - Meaning
   * - ``color``
     -
     - Color of the lines or dots.
   * - ``background``
     - ``None``
     - Color between the lines or dots. Without a background, what is behind the area is seen between them.
   * - ``distance``
     - ``4.0``
     - Distance between the centers of two neighboring lines or dots.
   * - ``lineWidth``
     - ``1.0``
     - Width of the lines, smaller than the distance. Not for dots.
   * - ``radius``
     - ``1.0``
     - Radius of the dots, at most half of the distance. Only for dots.
   * - ``angle``
     - ``45.0``
     - Angle of the lines, or of the rows of dots, in degrees, counterclockwise with the y-axis up.

All parameters besides ``color`` are keyword-only. Both colors can be any
:ref:`color <STRUCT/Cartesian2D/Color>`, also a translucent one or :class:`~pyTooling.Cartesian2D.Drawing.CurrentColor`.

.. pytooling:canvas::
   :caption: The kinds of patterns with other angles, distances, widths and colors.

   from DrawingStyles import INK, LINE, SMALL_FONT

   blue =   RGBAColor(70, 130, 180)
   orange = RGBAColor(230, 120, 30)
   light =  RGBAColor(230, 120, 30, 0.2)
   for index, (caption, fill) in enumerate((
     ("HatchFill(blue)",         HatchFill(blue)),
     ("angle=0",                 HatchFill(blue, angle=0)),
     ("angle=90",                HatchFill(blue, angle=90)),
     ("angle=-30, distance=8",   HatchFill(blue, angle=-30, distance=8)),
     ("CrossHatchFill(orange)",  CrossHatchFill(orange)),
     ("angle=0, distance=6",     CrossHatchFill(orange, angle=0, distance=6)),
     ("lineWidth=0.5",           CrossHatchFill(orange, lineWidth=0.5)),
     ("background=light",        CrossHatchFill(orange, background=light)),
     ("DotFill(CurrentColor())", DotFill(CurrentColor())),
     ("angle=0",                 DotFill(CurrentColor(), angle=0)),
     ("radius=0.5, distance=3",  DotFill(CurrentColor(), radius=0.5, distance=3)),
     ("background=light",        DotFill(CurrentColor(), background=light))
   )):
     x = 120 * (index % 4)
     y = -55 * (index // 4)
     Rectangle(
       Point2D(x, y), Point2D(x + 100, y), Point2D(x + 100, y + 30), Point2D(x, y + 30),
       stroke=LINE, fill=fill, parent=canvas
     )
     Text(
       Point2D(x + 50, y - 11), caption,
       alignment=TextAlignment.Center, font=SMALL_FONT, fill=INK, parent=canvas
     )

A pattern is fixed to the origin of the drawing, not to the area. So the lines of areas side by side continue, also if
the areas are in different groups. An area, which is moved or rotated, moves its border over the pattern.

.. pytooling:canvas::
   :caption: Four areas with the same pattern: two side by side, and two overlapping ones in a rotated group.
   :show-code:

   pen =   Stroke(1, CurrentColor())
   hatch = HatchFill(CurrentColor(), distance=6)

   Rectangle(Point2D(0, 0), Point2D(40, 0), Point2D(40, 30), Point2D(0, 30), stroke=pen, fill=hatch, parent=canvas)
   Rectangle(Point2D(40, 0), Point2D(80, 0), Point2D(80, 50), Point2D(40, 50), stroke=pen, fill=hatch, parent=canvas)

   group = Group2D(Offset2D(130, 25), rotation=30, parent=canvas)
   Square(Point2D(-15, -15), Point2D(15, -15), Point2D(15, 15), Point2D(-15, 15), stroke=pen, fill=hatch, parent=group)
   Circle(Point2D(20, 0), 15, stroke=pen, fill=hatch, parent=group)

The angle is an angle in the coordinates of the drawing, like the rotation of a text: on a
:ref:`canvas <STRUCT/Cartesian2D/Canvas2D>` with the y-axis pointing down, lines of 45 degrees fall to the right.

A text has no pattern, because its glyphs would be unreadable: a pattern as fill of a
:class:`~pyTooling.Cartesian2D.Drawing.Text` raises :exc:`TypeError`. So do the parameters for texts of styles, like
``textFill`` of :class:`~pyTooling.Cartesian2D.Components.Style.DiagramStyle`.

A :class:`~pyTooling.Cartesian2D.Drawing.Fill` and a pattern aren't equal, also if they have the same color.
:ref:`RENDER/Cartesian2D` describes how each renderer draws a pattern.


.. _STRUCT/Cartesian2D/Font:

Font
****

A :class:`~pyTooling.Cartesian2D.Drawing.Font` has a :attr:`~pyTooling.Cartesian2D.Drawing.Font.Family` and a
:attr:`~pyTooling.Cartesian2D.Drawing.Font.Size` in points. The family is a font name or a generic family, as in CSS -
``"DejaVu Sans Mono"`` or ``"monospace"``; a renderer maps it to its format.

Its style has three independent parts, as in CSS: the font is :attr:`~pyTooling.Cartesian2D.Drawing.Font.Bold` or not,
has :attr:`~pyTooling.Cartesian2D.Drawing.Font.SmallCaps` or not, and its letters have a posture, the
:attr:`~pyTooling.Cartesian2D.Drawing.Font.FontStyle`: a :class:`~pyTooling.Cartesian2D.Drawing.FontStyle` of
``Upright`` (the default), ``Italic`` or ``Slanted``.

If each character has the same width, the font is :attr:`~pyTooling.Cartesian2D.Drawing.Font.IsMonospaced`. It isn't
derived from the family, so it's stated by parameter ``isMonospaced``. Then an SVG image fixes the width of each text,
see :ref:`RENDER/Cartesian2D/SVG`.


.. _STRUCT/Cartesian2D/Drawables:

Drawable Shapes
***************

A drawable shape is a geometry class with a style, and has **the same name**:
:class:`pyTooling.Cartesian2D.Drawing.Rectangle` is a :class:`pyTooling.Cartesian2D.Shapes.Rectangle`, so it is
checked, measured, moved, mirrored and grouped like one. :mod:`~pyTooling.Cartesian2D.Drawing` has a drawable
:class:`~pyTooling.Cartesian2D.Drawing.Polygon`, :class:`~pyTooling.Cartesian2D.Drawing.Triangle`,
:class:`~pyTooling.Cartesian2D.Drawing.RightTriangle`, :class:`~pyTooling.Cartesian2D.Drawing.IsoscelesTriangle`,
:class:`~pyTooling.Cartesian2D.Drawing.EquilateralTriangle`, :class:`~pyTooling.Cartesian2D.Drawing.Trapezium`,
:class:`~pyTooling.Cartesian2D.Drawing.Parallelogram`, :class:`~pyTooling.Cartesian2D.Drawing.Rectangle`,
:class:`~pyTooling.Cartesian2D.Drawing.Square`, :class:`~pyTooling.Cartesian2D.Drawing.Rhombus`,
:class:`~pyTooling.Cartesian2D.Drawing.Kite`, :class:`~pyTooling.Cartesian2D.Drawing.RegularPolygon`,
:class:`~pyTooling.Cartesian2D.Drawing.CorneredPolygon`,
:class:`~pyTooling.Cartesian2D.Drawing.Circle`, :class:`~pyTooling.Cartesian2D.Drawing.Ellipse`,
:class:`~pyTooling.Cartesian2D.Drawing.CircularSector`, :class:`~pyTooling.Cartesian2D.Drawing.CircularSegment`,
:class:`~pyTooling.Cartesian2D.Drawing.Annulus`, :class:`~pyTooling.Cartesian2D.Drawing.AnnularSector`,
:class:`~pyTooling.Cartesian2D.Drawing.EllipticalSector`, :class:`~pyTooling.Cartesian2D.Drawing.EllipticalSegment`,
:class:`~pyTooling.Cartesian2D.Drawing.Path` and
:class:`~pyTooling.Cartesian2D.Drawing.Polyline`, and the drawable
segments :class:`~pyTooling.Cartesian2D.Drawing.LineSegment2D`, :class:`~pyTooling.Cartesian2D.Drawing.ArcSegment2D`,
:class:`~pyTooling.Cartesian2D.Drawing.EllipticalArcSegment2D`,
:class:`~pyTooling.Cartesian2D.Drawing.QuadraticBezierSegment2D` and
:class:`~pyTooling.Cartesian2D.Drawing.CubicBezierSegment2D`.

The constructors take the geometry's parameters, the keyword-only parameters ``value`` and ``keyValuePairs`` of every
:ref:`element <STRUCT/Cartesian2D/Element2D>`, and the keyword-only parameters ``stroke`` and ``fill``:

* :attr:`~pyTooling.Cartesian2D.Drawing.StrokeMixin.Stroke` - the outline, or ``None`` for no outline;
* :attr:`~pyTooling.Cartesian2D.Drawing.StyleMixin.Fill` - the area, or ``None`` for a transparent area.

Both are properties with a setter; a value of another type raises :exc:`TypeError`. A segment has no area, so it has a
stroke only (:class:`~pyTooling.Cartesian2D.Drawing.StrokeMixin`); the shapes have both
(:class:`~pyTooling.Cartesian2D.Drawing.StyleMixin`). A path or polyline encloses an area only when it is closed: a
fill for an open one raises :exc:`ValueError`, given to the constructor or assigned. ``Copy()`` and :func:`copy.copy`
return a drawable shape of the same class with copied points, the same style objects and value, and a shallow copy of
the key-value-pairs. :func:`copy.deepcopy` keeps the same style objects too, and copies the value and the
key-value-pairs deeply.

The classmethods creating a drawable shape take ``stroke`` and ``fill`` too:
:meth:`RegularPolygon.FromCenter() <pyTooling.Cartesian2D.Drawing.RegularPolygon.FromCenter>`,
:meth:`Circle.FromPoints() <pyTooling.Cartesian2D.Drawing.Circle.FromPoints>`,
:meth:`Circle.FromChord() <pyTooling.Cartesian2D.Drawing.Circle.FromChord>`,
:meth:`CircularSector.FromPoints() <pyTooling.Cartesian2D.Drawing.CircularSector.FromPoints>`,
:meth:`CircularSegment.FromCircle() <pyTooling.Cartesian2D.Drawing.CircularSegment.FromCircle>`,
:meth:`CircularSegment.FromChord() <pyTooling.Cartesian2D.Drawing.CircularSegment.FromChord>` and
:meth:`EllipticalSegment.FromEllipse() <pyTooling.Cartesian2D.Drawing.EllipticalSegment.FromEllipse>`. A segment's
classmethod,
:meth:`EllipticalArcSegment2D.FromAngles() <pyTooling.Cartesian2D.Drawing.EllipticalArcSegment2D.FromAngles>`, takes
``stroke``.

.. code-block:: Python

   from pyTooling.Cartesian2D         import Point2D
   from pyTooling.Cartesian2D.Drawing import Circle, Fill, Polyline, Rectangle, RGBAColor, Stroke
   from pyTooling.Cartesian2D.Groups  import Canvas2D, YAxisDirection

   outline = Stroke(1, RGBAColor(0, 0, 0))
   canvas =  Canvas2D(YAxisDirection.Down)
   box =     Rectangle(Point2D(0, 0), Point2D(40, 0), Point2D(40, 20), Point2D(0, 20), stroke=outline, parent=canvas)
   dot =     Circle(Point2D(40, 10), 3, stroke=outline, fill=Fill(RGBAColor(255, 255, 255)), parent=canvas)
   wire =    Polyline((Point2D(40, 10), Point2D(60, 10), Point2D(60, 30)), stroke=outline, parent=canvas)

   box.Fill = Fill(RGBAColor.Parse("#ffffe0"))
   dot.BoundingBox                    # BoundingBox2D(37, 7, 43, 13)
   len(canvas.Children)               # 3
   wire.IsClosed                      # False

A drawable shape checks its ``parent`` first and registers in it when its geometry and styles are checked, so a failing
check leaves nothing in the group or canvas, and points given with ``copyPoints=False`` stay free. A drawable segment
is no edge of a shape: its ``parent`` is a group or canvas. So a path can't be built from drawable segments, a
:class:`~pyTooling.Cartesian2D.Shapes.Path` raises :exc:`TypeError` for one: build the path from geometric segments
and draw it as a :class:`~pyTooling.Cartesian2D.Drawing.Path`.


.. _STRUCT/Cartesian2D/LineMarkers:

Line Markers
************

The start and the end of a drawable line can have a marker, like an arrowhead: of a segment, and of an open
:class:`~pyTooling.Cartesian2D.Drawing.Path` or :class:`~pyTooling.Cartesian2D.Drawing.Polyline`. It is given by the
keyword-only parameters ``startMarker`` and ``endMarker``, or assigned to the properties
:attr:`~pyTooling.Cartesian2D.Drawing.LineMarkersMixin.StartMarker` and
:attr:`~pyTooling.Cartesian2D.Drawing.LineMarkersMixin.EndMarker`; ``None`` is no marker. A closed line has no ends: a
marker raises :exc:`ValueError`.

A :class:`~pyTooling.Cartesian2D.Drawing.Marker` is a **value** like a stroke: it can't be changed, compares by its
class, size and style, and any number of lines can share one. Each kind of marker is a class, whose size is given to
its constructor:

* :class:`~pyTooling.Cartesian2D.Drawing.ArrowMarker` - a closed arrowhead, filled or hollow like UML's generalization.
* :class:`~pyTooling.Cartesian2D.Drawing.OpenArrowMarker` - an open arrowhead of two strokes, like UML's dependency.
* :class:`~pyTooling.Cartesian2D.Drawing.DiamondMarker` - a diamond, filled like UML's composition or hollow like UML's
  aggregation.
* :class:`~pyTooling.Cartesian2D.Drawing.RectangleMarker` - a rectangle, by default a square, filled or hollow.
* :class:`~pyTooling.Cartesian2D.Drawing.CircleMarker` - a circle touching the line's end, filled or hollow.
* :class:`~pyTooling.Cartesian2D.Drawing.BarMarker` - a bar across the line's end, like at a dimension line.
* :class:`~pyTooling.Cartesian2D.Drawing.CrossMarker` - a cross on the line's end.
* :class:`~pyTooling.Cartesian2D.Drawing.ShapeMarker` - any shape or group.

.. pytooling:canvas::
   :caption: The markers of the default size, at the start and end of a line, at the end of a dashed line and of an arc.

   from DrawingStyles import DASHED_LINE, INK, LINE

   for row, (name, marker) in enumerate((
     ("ArrowMarker()",                 ArrowMarker()),
     ("ArrowMarker(filled=False)",     ArrowMarker(filled=False)),
     ("OpenArrowMarker()",             OpenArrowMarker()),
     ("DiamondMarker()",               DiamondMarker()),
     ("DiamondMarker(filled=False)",   DiamondMarker(filled=False)),
     ("RectangleMarker()",             RectangleMarker()),
     ("RectangleMarker(filled=False)", RectangleMarker(filled=False)),
     ("CircleMarker()",                CircleMarker()),
     ("CircleMarker(filled=False)",    CircleMarker(filled=False)),
     ("BarMarker()",                   BarMarker()),
     ("CrossMarker()",                 CrossMarker())
   )):
     y = -25 * row
     Text(Point2D(0, y - 3), name, fill=INK, parent=canvas)
     LineSegment2D(Point2D(180, y), Point2D(240, y), stroke=LINE, startMarker=marker, endMarker=marker, parent=canvas)
     LineSegment2D(Point2D(260, y), Point2D(320, y), stroke=DASHED_LINE, endMarker=marker, parent=canvas)
     ArcSegment2D(Point2D(340, y - 7), Point2D(400, y - 7), height=14, stroke=LINE, endMarker=marker, parent=canvas)

.. pytooling:canvas::
   :caption: Arrowheads at a line segment, at both ends of a dashed polyline and of an arc, and a larger one.
   :show-code:

   pen =    Stroke(1, CurrentColor())
   dashed = Stroke(1, CurrentColor(), LineStyle.Dashed)
   filled = ArrowMarker()
   hollow = ArrowMarker(filled=False)

   LineSegment2D(Point2D(0, 0), Point2D(50, 40), stroke=pen, endMarker=filled, parent=canvas)
   Polyline(
     (Point2D(70, 0), Point2D(95, 0), Point2D(95, 40), Point2D(120, 40)),
     stroke=dashed, startMarker=hollow, endMarker=filled, parent=canvas
   )
   ArcSegment2D(
     Point2D(140, 0), Point2D(200, 0),
     height=30, stroke=pen, startMarker=filled, endMarker=filled, parent=canvas
   )
   LineSegment2D(
     Point2D(220, 20), Point2D(280, 20), stroke=pen, endMarker=ArrowMarker(16, 14, filled=False), parent=canvas
   )

By default, a marker takes the width and the color of the line's stroke, for its outline and, if it is filled, for its
area. Its outline is solid, also at a dashed line. Its parameters ``stroke`` and ``fill`` replace either of them, e.g.
``ArrowMarker(fill=Fill(RGBAColor(255, 255, 255)))`` is an arrowhead with a white area, which covers what is behind it,
while the area of a hollow marker (``filled=False``) is transparent.

A marker points out of the line, and its drawn front is at the line's end point: an arrowhead at a box touches the box
with its tip, whatever the width of the line. So the marker's shape is moved back by the part of its outline, which
reaches beyond it. The line is drawn up to the rear of an arrowhead, diamond, rectangle or circle only, so it isn't seen
in a hollow marker, and a wide line doesn't stick out of a tip. On a curve, the marker is turned so its rear is on the
curve too, where the drawn line ends.

A marker is at most as long as the segment it's on, so an arrowhead right behind a bend is shorter; two markers on a
segment shorter than both together share its length.

A :class:`~pyTooling.Cartesian2D.Drawing.ShapeMarker` holds a copy of a shape or of a group combining several shapes.
The shape's coordinates are relative to the line's end point, and the x-axis points out of the line: an arrowhead is on
the negative side of the x-axis, with its tip at the origin. The second parameter is the length of the line's end the
shape covers: the line is drawn up to this distance from its end point, by default up to the end point. The shape keeps
its size and its own stroke and fill. If the line is mirrored, the shape is mirrored too.

.. pytooling:canvas::
   :caption: Lines ending in a barbed arrowhead, and in a circle with a cross.
   :show-code:

   pen =     Stroke(1, CurrentColor())
   ink =     Fill(CurrentColor())
   barbed =  ShapeMarker(Polygon((Point2D(0, 0), Point2D(-12, 5), Point2D(-8, 0), Point2D(-12, -5)), fill=ink), 8)
   crossed = ShapeMarker(Group2D(None, (
     Circle(Point2D(-6, 0), 6, stroke=pen),
     LineSegment2D(Point2D(-12, 0), Point2D(0, 0), stroke=pen),
     LineSegment2D(Point2D(-6, -6), Point2D(-6, 6), stroke=pen)
   )), 12)

   LineSegment2D(Point2D(0, 0), Point2D(60, 20), stroke=pen, endMarker=barbed, parent=canvas)
   LineSegment2D(Point2D(80, 0), Point2D(140, 20), stroke=pen, endMarker=crossed, parent=canvas)

A further kind of marker is a class derived from :class:`~pyTooling.Cartesian2D.Drawing.Marker` implementing
``_CreateShapes``.

A marker isn't part of the geometry: the line's points, length and
:attr:`~pyTooling.Cartesian2D.Element2D.BoundingBox` don't change. The
:attr:`~pyTooling.Cartesian2D.Element2D.DecoratedBoundingBox` encloses it. A marker follows the line, when it is moved,
rotated or mirrored, and a copy of the line has the same markers. Without a stroke, neither the line nor its markers are
drawn.


.. _STRUCT/Cartesian2D/PortMarkers:

Port Markers
============

The same markers are drawn at :ref:`ports <STRUCT/Cartesian2D/Port>`, like the pins of a symbol: a marker is given to
the port's parameter ``marker``. It is drawn along the port's direction, so the port needs one, and any number of ports
can share it. Parameter ``markerPlacement`` places it :attr:`~pyTooling.Cartesian2D.Shapes.MarkerPlacement.Centered` on
the port, :attr:`~pyTooling.Cartesian2D.Shapes.MarkerPlacement.Outside` or
:attr:`~pyTooling.Cartesian2D.Shapes.MarkerPlacement.Inside` the shape. It points out of the shape, or with
``markerPointsInwards=True`` into it.

.. pytooling:canvas::
   :caption: A register: pins as squares, a triangle at the clock input, and circles at the inverted reset and output.
   :show-code:

   pen =      Stroke(1, CurrentColor())
   pin =      {"marker": RectangleMarker(4, 4), "markerPlacement": Shapes.MarkerPlacement.Outside}
   inverted = {"marker": CircleMarker(filled=False), "markerPlacement": Shapes.MarkerPlacement.Outside}
   west =     Vector2D(-1, 0)
   east =     Vector2D(1, 0)

   register = Rectangle(Point2D(0, 0), Point2D(0, 60), Point2D(50, 60), Point2D(50, 0), stroke=pen, parent=canvas)
   Shapes.Port("D",   Offset2D(0, 48),  direction=west,            parent=register, **pin)
   Shapes.Port("EN",  Offset2D(0, 32),  direction=west,            parent=register, **pin)
   Shapes.Port("RST", Offset2D(25, 0),  direction=Vector2D(0, -1), parent=register, **inverted)
   Shapes.Port("Q",   Offset2D(50, 48), direction=east,            parent=register, **pin)
   Shapes.Port("QN",  Offset2D(50, 14), direction=east,            parent=register, **inverted)
   Shapes.Port(
     "CLK", Offset2D(0, 14), direction=west, marker=ArrowMarker(8, 8, filled=False),
     markerPlacement=Shapes.MarkerPlacement.Inside, markerPointsInwards=True, parent=register
   )

A line starting or ending at a port takes the port's
:attr:`~pyTooling.Cartesian2D.Shapes.Port.AbsoluteLinePosition`: the outer end of its marker, so the line doesn't run
below it. Without a marker, it's the port's position.

A marker without a stroke or fill of its own takes the width and the color of the stroke of the port's shape. A group
has no stroke, so a marker at its port needs one.


.. _STRUCT/Cartesian2D/Text:

Text
****

A :class:`~pyTooling.Cartesian2D.Drawing.Text` is an element of one or more lines at a
:attr:`~pyTooling.Cartesian2D.Drawing.Text.Position`, so it groups, moves and aligns like a shape. Newlines in its
:attr:`~pyTooling.Cartesian2D.Drawing.Text.Content` separate the lines, which
:attr:`~pyTooling.Cartesian2D.Drawing.Text.Lines` returns; a text without a newline has one line. The glyphs are drawn
with the text's fill, black (``Fill(RGBAColor(0, 0, 0))``) by default; ``fill=None`` makes them transparent. An outline
around them is drawn with its stroke, none by default. The text owns its position point, like a circle owns its center.
Like every element, it takes a ``value`` and ``keyValuePairs``.

* :attr:`~pyTooling.Cartesian2D.Drawing.Text.Alignment` - a :class:`~pyTooling.Cartesian2D.Drawing.TextAlignment`:
  every line starts (``Left``, the default), is centered (``Center``) or ends (``Right``) at the position's
  x-coordinate.
* :attr:`~pyTooling.Cartesian2D.Drawing.Text.Anchor` - a :class:`~pyTooling.Cartesian2D.Drawing.VerticalAnchor`: the
  point of the text at the position's y-coordinate - the ``Top`` of the text, its ``Middle``, the ``Baseline`` of its
  first line (the default, as in SVG) or its ``Bottom``.
* :attr:`~pyTooling.Cartesian2D.Drawing.Text.LineHeight` - the distance of two baselines as a factor of the font size,
  ``1.2`` by default.

.. pytooling:canvas::
   :caption: The alignments at a vertical line, and the anchors at a horizontal line; the dots are the texts' positions.

   from DrawingStyles import ACCENT_FILL, DASHED_LINE, INK

   LineSegment2D(Point2D(60, -10), Point2D(60, 70), stroke=DASHED_LINE, parent=canvas)
   for y, alignment in ((50, TextAlignment.Left), (30, TextAlignment.Center), (10, TextAlignment.Right)):
     Text(Point2D(60, y), alignment.name, alignment=alignment, fill=INK, parent=canvas)
     Circle(Point2D(60, y), 2, fill=ACCENT_FILL, parent=canvas)

   LineSegment2D(Point2D(130, 30), Point2D(400, 30), stroke=DASHED_LINE, parent=canvas)
   for x, anchor in zip((140, 200, 270, 350), VerticalAnchor):
     Text(Point2D(x, 30), anchor.name, anchor=anchor, fill=INK, parent=canvas)
     Circle(Point2D(x, 30), 2, fill=ACCENT_FILL, parent=canvas)

:attr:`~pyTooling.Cartesian2D.Drawing.Text.Content`, :attr:`~pyTooling.Cartesian2D.Drawing.Text.Font`,
:attr:`~pyTooling.Cartesian2D.Drawing.Text.Alignment`, :attr:`~pyTooling.Cartesian2D.Drawing.Text.Anchor` and
:attr:`~pyTooling.Cartesian2D.Drawing.Text.LineHeight` are properties with a setter, like ``Stroke`` and ``Fill``. An
assigned value is checked like the constructor's parameter: ``None`` raises :exc:`ValueError`, a value of another type
:exc:`TypeError`, a line height that isn't positive :exc:`ValueError`. The lines, the line count and the bounding box
follow every assignment.

Top and bottom are those of the :ref:`canvas <STRUCT/Cartesian2D/Canvas2D>` holding the text: with the y-axis pointing
down, the top of a text has its smallest y-coordinate. Without a canvas, the y-axis points up.
:meth:`~pyTooling.Cartesian2D.Groups.Canvas2D.Mirror` therefore keeps a text where it is drawn. A text can't be mirrored
- a true reflection would write its glyphs mirror-inverted: ``MirrorX``, ``MirrorY`` and ``MirrorAt`` raise
:exc:`~pyTooling.Exceptions.InvalidOperationError`, also for a group holding a text.
:meth:`~pyTooling.Cartesian2D.Drawing.Text.FlipX` and :meth:`~pyTooling.Cartesian2D.Drawing.Text.FlipY` mirror the
position at an axis through the bounding box and negate the rotation, keeping the glyphs readable; ``FlipX`` also swaps
the alignment ``Left`` and ``Right``, so the text covers the mirror image of its area.

:attr:`~pyTooling.Cartesian2D.Drawing.Text.Rotation` turns the glyphs about the position, in degrees counterclockwise
with the y-axis up (parameter ``rotation``, stored from 0 to less than 360). The bounding box encloses the turned
estimate. :meth:`~pyTooling.Cartesian2D.Element2D.Rotate` adds its angle, and
:meth:`~pyTooling.Cartesian2D.Element2D.MoveTo` into a frame of another rotation changes it, so the glyphs keep their
absolute direction. The SVG, TikZ and matplotlib renderers draw the turned text.

.. code-block:: Python

   from pyTooling.Cartesian2D         import Point2D
   from pyTooling.Cartesian2D.Drawing import Font, Text, TextAlignment, VerticalAnchor
   from pyTooling.Cartesian2D.Groups  import Canvas2D, YAxisDirection

   canvas = Canvas2D(YAxisDirection.Down)
   label =  Text(
       Point2D(20, 10), "clock\nreset",
       font=Font("monospace", 10),
       alignment=TextAlignment.Center,
       anchor=VerticalAnchor.Top,
       parent=canvas
   )

   label.Lines                        # ('clock', 'reset')
   label.BoundingBox                  # BoundingBox2D(5.0, 10, 35.0, 32.0)
   label.Fill                         # Fill(RGBAColor(0, 0, 0, 1.0))

   label.Content = "clock\nreset\nenable"
   label.Anchor =  VerticalAnchor.Bottom
   label.LineCount                    # 3
   label.BoundingBox                  # BoundingBox2D(2.0, -24.0, 38.0, 10.0)

.. attention::

   The :attr:`~pyTooling.Cartesian2D.Drawing.Text.BoundingBox` of a text is an **estimate**: the longest line times the
   font's :attr:`~pyTooling.Cartesian2D.Drawing.Font.CharacterWidth` (``0.6`` of the size by default, the advance width
   of common monospace fonts) is its width; a line is one font size high, ``0.8`` of it above the baseline, and each
   further line adds the line height. A renderer measuring the glyphs gets other values, for a proportional font
   especially.
