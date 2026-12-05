.. _STRUCT/Cartesian2D:

2D Cartesian
############

The :mod:`pyTooling.Cartesian2D` package implements points, offsets, sizes and line segments in a 2-dimensional
cartesian coordinate system, plus the shapes built from them.

.. seealso::

   :ref:`STRUCT/Cartesian3D`
      |rarr| The same classes with a third axis, and the volumes built from them.

.. #contents:: Table of Contents
   :local:
   :depth: 2

.. rubric:: 2D Cartesian Properties:

* Coordinates as ``int`` or ``float``.
* Every class is generic in its coordinate type, so a grid of integers and a drawing of floats use the same classes.
* A point and an offset are **different types**, which is what makes the arithmetic below unambiguous.
* A vector is an immutable **value** (a direction, a normal), an offset a **mutable displacement**.

.. _STRUCT/Cartesian2D/Features:

Features
********

* An **integer or a floating-point coordinate system**, chosen per instance - every class is generic in its
  coordinate type, so a grid of integers and a drawing of floats use the same classes.
* **Points and offsets as separate types**, with the arithmetic relating them: a point plus an offset is a point, a
  point minus a point is an offset - in both the copying and the in-place form.
* **Offsets as vectors** - an offset reports its length, computes dot and cross products, normalizes to length 1 and
  scales by a number.
* **Distances measured** - a line segment reports its length and its angle.
* **Curved segments** - a circular :class:`~pyTooling.Cartesian2D.ArcSegment2D` around a center, reporting its
  radius, angles and length, and quadratic and cubic Bezier curves, with exact bounding boxes.
* **Paths** - a :class:`~pyTooling.Cartesian2D.Shapes.Path` chains line segments, arcs and Bezier curves, open or
  closed, like SVG's ``<path>``; a :class:`~pyTooling.Cartesian2D.Shapes.Polyline` is a path of line segments, built
  from points. Paths, polylines and polygons convert into each other, where no approximation is needed.
* **Shapes placed by their corners**, so a shape is positioned by the points it is built from - a circle by its
  center.
* Shapes validated on construction: a :class:`~pyTooling.Cartesian2D.Shapes.Polygon` with any number of corners, the
  three-cornered :class:`~pyTooling.Cartesian2D.Shapes.Triangle` narrowed down to a right, isosceles or equilateral
  triangle, the four-cornered :class:`~pyTooling.Cartesian2D.Shapes.Trapezium` narrowed down to a
  :class:`~pyTooling.Cartesian2D.Shapes.Square`, a :class:`~pyTooling.Cartesian2D.Shapes.Circle` and an
  :class:`~pyTooling.Cartesian2D.Shapes.Ellipse` along any direction.
* **Closed shapes measured** - every :class:`~pyTooling.Cartesian2D.Shapes.Geometry2D`, like a polygon or a circle,
  reports the area it encloses and its perimeter, an ellipse an approximate one; a circle its diameter too.
* **Derived elements** - a triangle's altitudes, incircle and circumcircle are created on the first access and kept;
  they move and mirror with the triangle, until they are moved on their own.
* **Bounding boxes** - every shape and segment reports the smallest axis-aligned
  :class:`~pyTooling.Cartesian2D.BoundingBox2D` enclosing it, and bounding boxes unite, intersect and contain points.
* **Shapes and segments moved as a whole** - ``Move(offset)`` shifts all their points in place. ``Move`` and the
  ``Mirror`` methods return the element, so calls chain: ``square.Copy().MirrorX().Move(offset)``.
* **Ports** - a :class:`~pyTooling.Cartesian2D.Shapes.Port` is a named point of a shape or group, where a line starts
  or ends, with an optional direction and a marker drawn at its position. It moves and mirrors with its shape or group,
  so shapes composed in a group expose their connection points at the group.
* **Lines in Hesse normal form** - a :class:`~pyTooling.Cartesian2D.Line2D` from two points, a point and a direction,
  or a point and a normal; it measures the signed distance of a point, projects a point onto it and intersects a ray.
* **Mirroring at a shared line** - a :class:`~pyTooling.Cartesian2D.Line2D`, like a
  :class:`~pyTooling.Cartesian2D.VerticalLine2D` or a :class:`~pyTooling.Cartesian2D.HorizontalLine2D`, is in absolute
  coordinates, so elements of different groups are mirrored at the same line, also at an oblique one.
* **Points owned by one element** - a shape or segment owns its points, so a point can't silently belong to two
  shapes. Coordinates of different frames aren't mixed in a computation.
* **Groups with relative coordinates** - a :class:`~pyTooling.Cartesian2D.Groups.Group2D` holds shapes, segments and
  groups at an offset, rotated by an angle, so moving or rotating a group moves or rotates everything in it. Absolute
  positions, exact bounding boxes, alignment and distribution are computed across groups.
* **Data attached to elements** - every shape, segment and group carries a value and key-value-pairs, so a drawing
  element knows the model object it draws.
* **A canvas knowing its y-axis** - a :class:`~pyTooling.Cartesian2D.Groups.Canvas2D` is the root of a drawing, with
  the y-axis pointing up (mathematics) or down (screen, SVG), and flips a whole drawing to the other direction.
* **Drawing styles** - colors, strokes, fills and fonts as values, which elements can share, and drawable shapes
  carrying an outline and a fill.
* **Rendering** - a canvas, a group or a single drawable element is rendered as an SVG image or a TikZ picture,
  without a third-party package, and with :term:`matplotlib` as a PNG image.
* **Independent copies** - ``Copy()``, :func:`copy.copy` and :func:`copy.deepcopy` return an object sharing no point
  with the original. A shape's copy is of the same class, and its edges share the copied corners. A copy owns its
  points and isn't in a group.
* Conversion to plain tuples through ``ToTuple``, for handing coordinates to a library that expects them.


.. _STRUCT/Cartesian2D/MissingFeatures:

Missing Features
================

* Scaling - an element can be shifted, rotated in a group and mirrored at any line, but not scaled. A single shape is
  rotated by putting it into a rotated group.
* Rotated ellipses and elliptical arcs.
* The length of a Bezier curve.
* Exact containment and intersection tests (*is this point inside that rotated rectangle?*). Only bounding boxes are
  compared.


.. _STRUCT/Cartesian2D/PlannedFeatures:

Planned Features
================

* The 3-dimensional volumes, which currently exist as empty classes - see :ref:`STRUCT/Cartesian3D/Volumes`.


.. _STRUCT/Cartesian2D/RejectedFeatures:

Out of Scope
============

* A general-purpose geometry or linear-algebra library. These classes exist to give coordinates a **name and a
  type** in the packages using them. |br|
  For doing real geometry have a look at `NumPy <https://numpy.org/>`__ or
  `Shapely <https://shapely.readthedocs.io/>`__.
* Coordinate systems other than cartesian - no polar, spherical or geographic coordinates.


.. _STRUCT/Cartesian2D/ByFeature:

By Feature
**********

.. danger::

   Accessing internal fields of a origin, point, offset, ... is strongly not recommended for users, as it might lead to
   a corrupted data structure. If a power-user wants to access these fields, feel free to use them for achieving a
   higher performance, but you got warned 😉.


.. _STRUCT/Cartesian2D/Hierarchy:

Class Hierarchy
***************

The classes of :mod:`pyTooling.Cartesian2D`, :mod:`pyTooling.Cartesian2D.Shapes` and
:mod:`pyTooling.Cartesian2D.Groups` by inheritance. The second column names the mixin-classes a class adds. The
drawable classes of :ref:`STRUCT/Cartesian2D/Drawing` derive from these.

.. tree::

   - :class:`~pyTooling.Cartesian2D.Base2D`             | parent and frame
     - :class:`~pyTooling.Cartesian2D.Point2D`
       - :class:`~pyTooling.Cartesian2D.Origin2D`
     - :class:`~pyTooling.Cartesian2D.Shapes.Port`
     - :class:`~pyTooling.Cartesian2D.Element2D`        | + KeyValuePairsMixin
       - :class:`~pyTooling.Cartesian2D.Segment2D`
         - :class:`~pyTooling.Cartesian2D.LineSegment2D`
         - :class:`~pyTooling.Cartesian2D.ArcSegment2D`
         - :class:`~pyTooling.Cartesian2D.BezierSegment2D`
           - :class:`~pyTooling.Cartesian2D.QuadraticBezierSegment2D`
           - :class:`~pyTooling.Cartesian2D.CubicBezierSegment2D`
       - :class:`~pyTooling.Cartesian2D.Shapes.Shape`   | + PortsMixin
         - :class:`~pyTooling.Cartesian2D.Shapes.Geometry2D`
           - :class:`~pyTooling.Cartesian2D.Shapes.Polygon`
             - :class:`~pyTooling.Cartesian2D.Shapes.Triangle`
               - :class:`~pyTooling.Cartesian2D.Shapes.RightTriangle`
               - :class:`~pyTooling.Cartesian2D.Shapes.IsoscelesTriangle`
                 - :class:`~pyTooling.Cartesian2D.Shapes.EquilateralTriangle`
             - :class:`~pyTooling.Cartesian2D.Shapes.Trapezium`
               - :class:`~pyTooling.Cartesian2D.Shapes.Rectangle`
                 - :class:`~pyTooling.Cartesian2D.Shapes.Square`
           - :class:`~pyTooling.Cartesian2D.Shapes.EllipticalGeometry2D`
             - :class:`~pyTooling.Cartesian2D.Shapes.Circle`
             - :class:`~pyTooling.Cartesian2D.Shapes.Ellipse`
         - :class:`~pyTooling.Cartesian2D.Shapes.Path`
           - :class:`~pyTooling.Cartesian2D.Shapes.Polyline`
       - :class:`~pyTooling.Cartesian2D.Groups.Group2D` | + Container2DMixin, PortsMixin
     - :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`  | + Container2DMixin
   - :class:`~pyTooling.Cartesian2D.BaseVector2D`
     - :class:`~pyTooling.Cartesian2D.Offset2D`
     - :class:`~pyTooling.Cartesian2D.Vector2D`
   - :class:`~pyTooling.Cartesian2D.Size2D`
   - :class:`~pyTooling.Cartesian2D.BoundingBox2D`
   - :class:`~pyTooling.Cartesian2D.Line2D`
     - :class:`~pyTooling.Cartesian2D.VerticalLine2D`
     - :class:`~pyTooling.Cartesian2D.HorizontalLine2D`
   - :class:`~pyTooling.Cartesian2D.Ray2D`


.. _STRUCT/Cartesian2D/Classes:

Basic Classes
*************

All of them are generic in ``Coordinate``, a type variable bound to :class:`int` or :class:`float`, so the coordinate
type is chosen once and then checked throughout.

Their coordinates, offsets, sizes and end points are properties. A constructor parameter and an assignment are
checked alike: ``None`` raises :exc:`ValueError`, a value of another type raises :exc:`TypeError`. The lower-case names
(``x``, ``xOffset``, ``width``, ``start``, ...) are deprecated aliases of these properties; they are removed in v11.0.0.


.. _STRUCT/Cartesian2D/Base2D:

Base2D
======

:class:`~pyTooling.Cartesian2D.Base2D` is the abstract base-class of everything having a parent and coordinates relative
to a frame: points, ports, segments, shapes, groups and the canvas - see :ref:`STRUCT/Cartesian2D/Hierarchy`. It holds
:attr:`~pyTooling.Cartesian2D.Base2D.Parent`, the shape, group or canvas the object belongs to, and returns
:attr:`~pyTooling.Cartesian2D.Base2D.Frame`, the group or canvas its coordinates are relative to. An object without a
frame is relative to the origin. Every frame is a :class:`~pyTooling.Cartesian2D.Base2D` too.

A class names the types its parent may have; a parent of another type raises :exc:`TypeError`.
:class:`~pyTooling.Cartesian2D.Element2D` adds what everything a group or canvas holds has in common - see
:ref:`STRUCT/Cartesian2D/Element2D`.

The value classes - vectors and offsets, sizes, bounding boxes, lines and rays - have neither parent nor frame, so they
don't derive from :class:`~pyTooling.Cartesian2D.Base2D`.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Ownership`
      |rarr| Who owns a point, and how frames nest.


.. _STRUCT/Cartesian2D/Point2D:

Point2D
=======

A :class:`~pyTooling.Cartesian2D.Point2D` is a **position**: properties :attr:`~pyTooling.Cartesian2D.Point2D.X` and
:attr:`~pyTooling.Cartesian2D.Point2D.Y`, and the arithmetic that keeps a position distinct from a displacement.

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Expression
     - Result
   * - ``point + vector``
     - A new :class:`~pyTooling.Cartesian2D.Point2D`, shifted.
   * - ``point - vector``
     - A new :class:`~pyTooling.Cartesian2D.Point2D`, shifted back.
   * - ``point - point``
     - An :class:`~pyTooling.Cartesian2D.Offset2D` - the displacement between them.
   * - ``point += vector``
     - The **same** point, moved in place.

A vector is a :class:`~pyTooling.Cartesian2D.Vector2D` or an :class:`~pyTooling.Cartesian2D.Offset2D`.

.. code-block:: Python

   from pyTooling.Cartesian2D import Point2D, Offset2D

   start = Point2D(3, 4)
   moved = start + Offset2D(1, 1)     # Point2D(4, 5)
   delta = moved - start              # Offset2D(1, 1)

An offset may be written as a plain 2-tuple wherever one is accepted. Anything else raises :exc:`TypeError`, with
the offending type in a note.

:meth:`~pyTooling.Cartesian2D.Point2D.Copy` returns an independent point and
:meth:`~pyTooling.Cartesian2D.Point2D.ToTuple` the ``(x, y)`` pair. :attr:`~pyTooling.Cartesian2D.Point2D.Absolute`
returns a new point relative to the origin, for a point inside a :ref:`group <STRUCT/Cartesian2D/Groups>`.

A point is owned by at most one element, the segment or shape it belongs to: the read-only
:attr:`~pyTooling.Cartesian2D.Base2D.Parent`. A new point and a copy have no owner, unless parameter ``parent`` sets
one. See :ref:`STRUCT/Cartesian2D/Ownership`.

.. seealso::

   :ref:`STRUCT/Cartesian3D/Point3D`
      |rarr| Its counterpart, the point with a ``z`` coordinate.


.. _STRUCT/Cartesian2D/Origin2D:

Origin2D
========

An :class:`~pyTooling.Cartesian2D.Origin2D` is a :class:`~pyTooling.Cartesian2D.Point2D` fixed at ``(0, 0)`` - its
constructor takes no coordinates. It exists so a function needing *the* origin can say so in its signature instead
of checking two numbers.

An origin can't be copied: ``Copy()``, :func:`copy.copy` and :func:`copy.deepcopy` raise
:exc:`~pyTooling.Exceptions.InvalidOperationError` (a :exc:`RuntimeError`).

.. seealso::

   :ref:`STRUCT/Cartesian2D/Point2D`
      |rarr| Its base-class, the 2-dimensional point.
   :ref:`STRUCT/Cartesian3D/Origin3D`
      |rarr| Its counterpart, the origin with a ``z`` coordinate.


.. _STRUCT/Cartesian2D/Offset2D:

Offset2D
========

An :class:`~pyTooling.Cartesian2D.Offset2D` is a **displacement**: properties
:attr:`~pyTooling.Cartesian2D.Offset2D.XOffset` and :attr:`~pyTooling.Cartesian2D.Offset2D.YOffset`. Offsets add and
subtract with each other, and negate:

.. code-block:: Python

   right = Offset2D(1, 0)
   left  = -right                     # Offset2D(-1, 0)
   diag  = right + Offset2D(0, 1)     # Offset2D(1, 1)

Unlike a point, an offset compares with ``==`` and ``!=`` - two displacements are equal when their components are.

An offset is also a **vector**, with the vector operations of its base-class
:class:`~pyTooling.Cartesian2D.BaseVector2D`, shared with the immutable :ref:`Vector2D <STRUCT/Cartesian2D/Vector2D>`:

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Expression
     - Result
   * - ``offset.Length``
     - The Euclidean length, a :class:`float`.
   * - ``offset.ScalarProduct(other)``
     - The dot product ``x1 * x2 + y1 * y2``, zero for perpendicular offsets.
   * - ``offset.VectorProduct(other)``
     - The cross product ``x1 * y2 - y1 * x2``, a number in 2D: zero for parallel offsets, positive if ``other`` points
       counterclockwise from ``offset``.
   * - ``offset.Normalized()``
     - A new offset of length 1 in the same direction, with :class:`float` components.
   * - ``offset * number``, ``number * offset``
     - A new offset, scaled by the number.
   * - ``offset *= number``
     - The **same** offset, scaled in place.

.. code-block:: Python

   from pyTooling.Cartesian2D import Offset2D

   direction = Offset2D(3, 4)

   direction.Length                           # 5.0
   direction.ScalarProduct(Offset2D(-4, 3))   # 0, perpendicular
   direction.VectorProduct(Offset2D(6, 8))    # 0, parallel
   direction.Normalized()                     # Offset2D(0.6, 0.8)
   2 * direction                              # Offset2D(6, 8)

``ScalarProduct()`` (the :term:`dot product <Dot Product>`) and ``VectorProduct()`` (the
:term:`cross product <Cross Product>`) take a :class:`~pyTooling.Cartesian2D.Vector2D` or an
:class:`~pyTooling.Cartesian2D.Offset2D`; ``None`` raises :exc:`ValueError`, another type :exc:`TypeError`. A factor
other than an :class:`int` or :class:`float` raises :exc:`TypeError`, and normalizing a zero vector raises
:exc:`~pyTooling.Exceptions.InvalidOperationError`, as it has no direction.

An offset is mutable: :attr:`~pyTooling.Cartesian2D.Offset2D.XOffset` and
:attr:`~pyTooling.Cartesian2D.Offset2D.YOffset` can be assigned, and ``+=``, ``-=`` and ``*=`` change the offset in
place. Therefore, it isn't hashable. A :ref:`group's <STRUCT/Cartesian2D/Group2D>`
:attr:`~pyTooling.Cartesian2D.Groups.Group2D.Offset` is an offset.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Vector2D`
      |rarr| Its sibling, the immutable vector.
   :ref:`STRUCT/Cartesian3D/Offset3D`
      |rarr| Its counterpart, the offset with a ``ZOffset``.


.. _STRUCT/Cartesian2D/Vector2D:

Vector2D
========

A :class:`~pyTooling.Cartesian2D.Vector2D` is an **immutable vector**, the sibling of
:class:`~pyTooling.Cartesian2D.Offset2D`. Both derive from the abstract :class:`~pyTooling.Cartesian2D.BaseVector2D`,
which holds the components, the read-only properties :attr:`~pyTooling.Cartesian2D.BaseVector2D.XOffset` and
:attr:`~pyTooling.Cartesian2D.BaseVector2D.YOffset`, the vector operations and the operators creating a new vector.

.. rubric:: Inheritance diagram:

.. inheritance-diagram:: pyTooling.Cartesian2D.Vector2D pyTooling.Cartesian2D.Offset2D
   :parts: 1

.. list-table::
   :header-rows: 1
   :widths: 20 40 40

   * -
     - :class:`~pyTooling.Cartesian2D.Vector2D`
     - :class:`~pyTooling.Cartesian2D.Offset2D`
   * - Use it for
     - A value: a direction, a normal.
     - A displacement that changes: a group's offset, a move.
   * - Components
     - Read-only.
     - Assignable.
   * - ``+=``, ``-=``, ``*=``
     - Bind a new vector to the name.
     - Change the offset in place.
   * - Hashable
     - Yes: a dictionary key or a set member.
     - No.
   * - Copy
     - Not needed; :func:`copy.copy` and :func:`copy.deepcopy` work.
     - ``Copy()``, :func:`copy.copy` and :func:`copy.deepcopy`.

An operator creating a new vector returns a vector of its **left operand's class**; the right operand can be a vector
of either class or a tuple. A vector and an offset compare equal, if their components are equal. Points, bounding boxes
and every ``Move()`` take a vector of either class.

.. code-block:: Python

   from pyTooling.Cartesian2D import Point2D, Vector2D, Offset2D

   up =    Vector2D(0, 1)
   shift = Offset2D(2, 0)

   up + shift                         # Vector2D(2, 1)
   shift + up                         # Offset2D(2, 1)
   up == Offset2D(0, 1)               # True
   Point2D(3, 4) - up                 # Point2D(3, 3)

   names = {up: "up", Vector2D(1, 0): "right"}
   names[Vector2D(0.0, 1.0)]          # 'up'

   shift += up                        # the same offset, now Offset2D(2, 1)

Assigning ``up.XOffset`` raises :exc:`AttributeError`. Assigning a vector to a group's ``Offset`` raises
:exc:`TypeError`; convert it by ``Offset2D(*vector.ToTuple())``.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Offset2D`
      |rarr| Its sibling, the mutable offset.
   :ref:`STRUCT/Cartesian3D/Vector3D`
      |rarr| Its counterpart, the vector with a ``ZOffset``.


.. _STRUCT/Cartesian2D/Size2D:

Size2D
======

A :class:`~pyTooling.Cartesian2D.Size2D` is an **extent**: :attr:`~pyTooling.Cartesian2D.Size2D.Width` and
:attr:`~pyTooling.Cartesian2D.Size2D.Height`. It is deliberately not an offset - adding a size to a point is
meaningless, and keeping the types apart is what prevents it.

.. seealso::

   :ref:`STRUCT/Cartesian3D/Size3D`
      |rarr| Its counterpart, the size with a depth.


.. _STRUCT/Cartesian2D/BoundingBox2D:

BoundingBox2D
=============

A :class:`~pyTooling.Cartesian2D.BoundingBox2D` is the smallest **axis-aligned rectangle** enclosing something: the
read-only properties :attr:`~pyTooling.Cartesian2D.BoundingBox2D.MinX`,
:attr:`~pyTooling.Cartesian2D.BoundingBox2D.MinY`, :attr:`~pyTooling.Cartesian2D.BoundingBox2D.MaxX` and
:attr:`~pyTooling.Cartesian2D.BoundingBox2D.MaxY`, and from them :attr:`~pyTooling.Cartesian2D.BoundingBox2D.Width`,
:attr:`~pyTooling.Cartesian2D.BoundingBox2D.Height` and
:attr:`~pyTooling.Cartesian2D.BoundingBox2D.Center`. A maximum less than its minimum raises :exc:`ValueError`.

It is a computed value, not a shape: the ``BoundingBox`` property of a shape, segment or group returns a new one on
every access, so it always follows moved points. :meth:`~pyTooling.Cartesian2D.BoundingBox2D.FromPoints` encloses any
number of points, :meth:`~pyTooling.Cartesian2D.BoundingBox2D.FromBoxes` any number of bounding boxes, and
``box + offset`` returns a shifted bounding box.

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Expression
     - Result
   * - ``box.Union(other)``, ``box | other``
     - A new :class:`~pyTooling.Cartesian2D.BoundingBox2D` enclosing both.
   * - ``box |= other``
     - Enlarges ``box`` in place to enclose ``other``.
   * - ``BoundingBox2D.FromBoxes(boxes)``
     - One new :class:`~pyTooling.Cartesian2D.BoundingBox2D` enclosing all boxes, without a new box per step.
   * - ``box.HasOverlap(other)``
     - ``True``, if the inner areas overlap - touching borders don't count.
   * - ``box.ContainsPoint(point)``, ``point in box``
     - ``True``, if the point lies inside or on the border.
   * - ``box.ToRectangle()``
     - A new :class:`~pyTooling.Cartesian2D.Shapes.Rectangle` with the box's corners.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D
   from pyTooling.Cartesian2D.Shapes import Circle, Polygon

   triangle = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))
   bubble =   Circle(Point2D(5, 1), 1)

   triangle.BoundingBox                            # BoundingBox2D(0, 0, 4, 3)
   triangle.BoundingBox.Union(bubble.BoundingBox)  # BoundingBox2D(0, 0, 6, 3)

Like an offset, a bounding box compares with ``==`` and ``!=``, and ``Copy()``, :func:`copy.copy` and
:func:`copy.deepcopy` return an independent one.


.. _STRUCT/Cartesian2D/Line2D:

Line2D
======

A :class:`~pyTooling.Cartesian2D.Line2D` is a line in the geometric sense: infinite in both directions, unlike a
:class:`~pyTooling.Cartesian2D.LineSegment2D`, which ends at its start and end point.

A line is stored in **Hesse normal form**: a :attr:`~pyTooling.Cartesian2D.Line2D.Normal` ``(nx, ny)`` of length 1
and the signed :attr:`~pyTooling.Cartesian2D.Line2D.Distance` ``d`` of the line from the origin, so the line is all
points ``(x, y)`` with ``nx * x + ny * y = d``. The common operations are one dot product each. The first non-zero
component of the normal is positive, so every line has exactly one form.

``Line2D(normal, distance)`` takes any non-zero normal: a normal of another length than 1 is normalized, and the
distance is divided by the normal's length, so ``Line2D(Offset2D(3, 4), 10)`` is the line ``3x + 4y = 10``, stored as
normal ``(0.6, 0.8)`` and distance ``2.0``. A normal of length 1, like ``(1, 0)``, keeps its values, so integers stay
integers. A zero normal raises :exc:`ValueError`. The normal can be a :ref:`vector <STRUCT/Cartesian2D/Vector2D>` or an
offset; the line stores it as a :class:`~pyTooling.Cartesian2D.Vector2D`, which is immutable like the line itself.
The classmethods create a line from what is at hand:

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Classmethod
     - Line
   * - :meth:`FromPoints(first, second) <pyTooling.Cartesian2D.Line2D.FromPoints>`
     - Through two points; two points at the same position raise :exc:`ValueError`.
   * - :meth:`FromPointAndDirection(point, direction) <pyTooling.Cartesian2D.Line2D.FromPointAndDirection>`
     - Through a point in a direction; a zero direction raises :exc:`ValueError`.
   * - :meth:`FromPointAndNormal(point, normal) <pyTooling.Cartesian2D.Line2D.FromPointAndNormal>`
     - Through a point, perpendicular to a normal; a zero normal raises :exc:`ValueError`.

The points are taken in **absolute coordinates**, relative to the origin: a point inside a group is converted, like the
start point of a :ref:`ray <STRUCT/Cartesian2D/Ray2D>`.

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Operation
     - Result
   * - :meth:`line.SignedDistance(point) <pyTooling.Cartesian2D.Line2D.SignedDistance>`
     - ``nx * x + ny * y - d``: positive on the side the normal points to, negative on the other side, zero on the
       line.
   * - :meth:`line.Project(point) <pyTooling.Cartesian2D.Line2D.Project>`
     - A new point, the foot of the perpendicular from the point to the line.
   * - :meth:`line.Intersects(ray) <pyTooling.Cartesian2D.Line2D.Intersects>`
     - ``True``, if the ray hits the line.
   * - :meth:`line.Intersection(ray) <pyTooling.Cartesian2D.Line2D.Intersection>`
     - A new point, where the ray hits the line. A ray parallel to the line, or pointing away from it, raises
       :exc:`ValueError`. A ray starting on the line, also one running along it, hits it at its start point.

Points and results are in absolute coordinates.

.. code-block:: Python

   from pyTooling.Cartesian2D import Point2D, Offset2D, Line2D, Ray2D

   line = Line2D.FromPoints(Point2D(2, 1), Point2D(6, -2))

   str(line)                                          # '0.6 * x + 0.8 * y = 2.0'
   line.SignedDistance(Point2D(5, 5))                 # 5.0
   line.Project(Point2D(5, 5))                        # (2.0, 1.0)
   line.Intersection(Ray2D(Point2D(0, 0), Offset2D(0, 1)))   # (0.0, 2.5)

Two axis-parallel lines are derived classes with a fixed normal. They keep their coordinate as given, an integer stays
an integer:

* :class:`~pyTooling.Cartesian2D.VerticalLine2D` - the line ``x = c``, normal ``(1, 0)``; all its points have the same
  :attr:`~pyTooling.Cartesian2D.VerticalLine2D.X`;
* :class:`~pyTooling.Cartesian2D.HorizontalLine2D` - the line ``y = c``, normal ``(0, 1)``; all its points have the
  same :attr:`~pyTooling.Cartesian2D.HorizontalLine2D.Y`.

:meth:`VerticalLine2D.FromElement <pyTooling.Cartesian2D.VerticalLine2D.FromElement>` creates the line through an
edge or the center of an element's absolute bounding box, named by an :class:`~pyTooling.Cartesian2D.Alignment2D`
(``MinX``, ``CenterX`` or ``MaxX``); :meth:`HorizontalLine2D.FromElement
<pyTooling.Cartesian2D.HorizontalLine2D.FromElement>` takes ``MinY``, ``CenterY`` or ``MaxY``.

Called on :class:`~pyTooling.Cartesian2D.VerticalLine2D` or :class:`~pyTooling.Cartesian2D.HorizontalLine2D`, the
classmethods ``FromPoints``, ``FromPointAndDirection`` and ``FromPointAndNormal`` return that class and keep the
coordinate as given. Points with different coordinates, or a direction or normal that doesn't fit the line, raise
:exc:`ValueError`:

.. code-block:: Python

   from pyTooling.Cartesian2D import Point2D, Vector2D, VerticalLine2D, HorizontalLine2D

   VerticalLine2D.FromPoints(Point2D(5, 0), Point2D(5, 3))                # VerticalLine2D(5)
   HorizontalLine2D.FromPointAndDirection(Point2D(1, 7), Vector2D(2, 0))  # HorizontalLine2D(7)
   VerticalLine2D.FromPointAndNormal(Point2D(4, 1), Vector2D(-1, 0))      # VerticalLine2D(4)

``VerticalLine2D.FromPoints(Point2D(5, 0), Point2D(6, 3))`` raises :exc:`ValueError`, as the points have different
x-coordinates; :meth:`Line2D.FromPoints <pyTooling.Cartesian2D.Line2D.FromPoints>` creates the oblique line through
them.

:meth:`~pyTooling.Cartesian2D.Element2D.MirrorAt` mirrors an element at a line in the element's frame, so elements of
different groups are mirrored at the same line:

* A line parallel to an axis, also a :class:`~pyTooling.Cartesian2D.Line2D` with normal ``(1, 0)`` or ``(0, 1)``,
  flips one coordinate, so integer coordinates stay integers.
* At an oblique line ``nx * x + ny * y = d``, every absolute point ``(x, y)`` moves by
  ``-2 * (nx * x + ny * y - d)`` times the normal. Segments mirror their end points and the points defining their
  curve, an arc reverses its direction. Shapes mirror their corners or their center, so a rectangle stays a rectangle.
  An :ref:`ellipse <STRUCT/Cartesian2D/Ellipse>` mirrors the direction of its first axis too, so an oblique line
  rotates it. A group mirrors its offset like a point, and its children at the line through the group's origin with the
  same normal. A text mirrors its position only.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D, Offset2D, Alignment2D, VerticalLine2D, HorizontalLine2D
   from pyTooling.Cartesian2D.Shapes import Circle, Square
   from pyTooling.Cartesian2D.Groups import Group2D

   pad =    Square(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2))
   wheel =  Circle(Point2D(1, 1), 1)
   axle =   Group2D(Offset2D(10, 0), (wheel, ))
   mirror = VerticalLine2D(20)

   str(mirror)                        # 'x = 20'
   pad.MirrorAt(mirror)               # pad.BoundingBox is BoundingBox2D(38, 0, 40, 2)
   wheel.MirrorAt(mirror)             # wheel.Center is (19, 1), relative to axle
   wheel.Center.Absolute              # (29, 1)

   HorizontalLine2D.FromElement(wheel, Alignment2D.MinY)   # HorizontalLine2D(0)

Mirroring at the diagonal ``x = y`` swaps the coordinates, up to rounding:

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D, Offset2D, Line2D
   from pyTooling.Cartesian2D.Shapes import Circle, Ellipse
   from pyTooling.Cartesian2D.Groups import Group2D

   diagonal = Line2D.FromPoints(Point2D(0, 0), Point2D(1, 1))
   wheel =    Circle(Point2D(1, 2), 1)
   axle =     Group2D(Offset2D(10, 20), (wheel, ))

   axle.MirrorAt(diagonal)            # axle.Offset is (20, 10), wheel.Center is (2, 1)

   egg = Ellipse(Point2D(1, 2), 3, 2)
   egg.MirrorAt(diagonal)             # egg.Center is (2, 1), egg.Direction is (0, 1)

Like a :ref:`style <STRUCT/Cartesian2D/Drawing>`, a line is a **value**: its properties are read-only, it compares
with ``==`` and ``!=`` and is hashable. Equality is geometric - two lines are equal, if their normals and distances
are, whatever class or classmethod created them, and equal lines have the same hash:

.. code-block:: Python

   VerticalLine2D(5) == Line2D(Offset2D(1, 0), 5)                        # True
   VerticalLine2D(5) == Line2D.FromPoints(Point2D(5, 0), Point2D(5, 3))  # True
   VerticalLine2D(5) == HorizontalLine2D(5)                              # False

.. seealso::

   :ref:`STRUCT/Cartesian3D/Plane3D`
      |rarr| Its counterpart, the plane in Hesse normal form.


.. _STRUCT/Cartesian2D/Ray2D:

Ray2D
=====

A :class:`~pyTooling.Cartesian2D.Ray2D` is a half-line: it starts at a point and is infinite in one direction. It is
built from a start point and a direction, a :class:`~pyTooling.Cartesian2D.Vector2D` or an
:class:`~pyTooling.Cartesian2D.Offset2D`; it copies both, the direction into a new immutable vector, so it owns no
point of an element. The start point is taken in absolute coordinates: a point inside a group is converted. A zero
direction raises :exc:`ValueError`. :attr:`~pyTooling.Cartesian2D.Ray2D.Start` and
:attr:`~pyTooling.Cartesian2D.Ray2D.Direction` return the stored point and vector.
:meth:`~pyTooling.Cartesian2D.Ray2D.PointAt` returns the point at a distance from the start point, whatever the length
of the direction; a negative distance raises :exc:`ValueError`.

.. code-block:: Python

   from pyTooling.Cartesian2D import Point2D, Offset2D, Ray2D

   ray = Ray2D(Point2D(1, 2), Offset2D(3, 4))

   str(ray)                           # '(1, 2) + t * (3, 4), t >= 0'
   ray.PointAt(5)                     # (4.0, 6.0)

Like a line, a ray is in absolute coordinates and compares by value; as its start point can be changed, it is
unhashable (like an :class:`~pyTooling.Cartesian2D.Offset2D`). Two rays are equal (``==``), if they start at the same
point and their directions point the same way - the cross product of the directions is zero and their dot product is
positive. The lengths of the directions don't matter, and integer coordinates compare exactly:

.. code-block:: Python

   Ray2D(Point2D(1, 2), Offset2D(3, 4)) == Ray2D(Point2D(1, 2), Offset2D(6, 8))     # True
   Ray2D(Point2D(1, 2), Offset2D(3, 4)) == Ray2D(Point2D(1, 2), Offset2D(-3, -4))   # False, opposite direction


.. _STRUCT/Cartesian2D/Segment2D:

Segment2D
=========

A :class:`~pyTooling.Cartesian2D.Segment2D` is a :attr:`~pyTooling.Cartesian2D.Segment2D.Start` and an
:attr:`~pyTooling.Cartesian2D.Segment2D.End` point.

It is abstract: a straight segment is a :class:`~pyTooling.Cartesian2D.LineSegment2D`, curved segments are described
below.

Its constructor **copies both points by default**, so a segment doesn't change when the points it was built from
move later. ``copyPoints=False`` keeps the references instead: the segment takes ownership of both points. A point
assigned to :attr:`~pyTooling.Cartesian2D.Segment2D.Start` or :attr:`~pyTooling.Cartesian2D.Segment2D.End` is
referenced too; the segment owns it and releases the previous one.

A segment with a :attr:`~pyTooling.Cartesian2D.Base2D.Parent` shape is an **edge** of that shape, like the edges of
a :class:`~pyTooling.Cartesian2D.Shapes.Polygon`: it references two of the shape's corners, which stay owned by the
shape. An edge can't replace its points.

:attr:`~pyTooling.Cartesian2D.Segment2D.BoundingBox` encloses both points, and
:meth:`~pyTooling.Cartesian2D.Element2D.Move` shifts both by an :class:`~pyTooling.Cartesian2D.Offset2D`, in place.

.. seealso::

   :ref:`STRUCT/Cartesian3D/Segment3D`
      |rarr| Its counterpart, the segment between two 3D points.


.. _STRUCT/Cartesian2D/LineSegment2D:

LineSegment2D
=============

A :class:`~pyTooling.Cartesian2D.LineSegment2D` is a segment understood as a straight line, which is what gives it
measurements:

* :attr:`~pyTooling.Cartesian2D.LineSegment2D.Length` - the Euclidean distance between its ends, a :class:`float`
  even for integer coordinates;
* :meth:`~pyTooling.Cartesian2D.LineSegment2D.AngleTo` - the angle to another line segment's direction, from 0 to
  :data:`math.pi`; a line segment of length 0 has no direction and raises :exc:`ValueError`;
* :meth:`~pyTooling.Cartesian2D.LineSegment2D.ToOffset` - the segment as the displacement from start to end;
* :meth:`~pyTooling.Cartesian2D.LineSegment2D.ToVector` - the same as an immutable
  :class:`~pyTooling.Cartesian2D.Vector2D`.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Segment2D`
      |rarr| Its base-class, the 2-dimensional segment.
   :ref:`STRUCT/Cartesian3D/LineSegment3D`
      |rarr| Its counterpart, the line segment in 3D.


.. _STRUCT/Cartesian2D/CurvedSegments:

Curved Segments
===============

A curved segment is a :ref:`segment <STRUCT/Cartesian2D/Segment2D>` too: it has a start and an end point, a group
can hold it, and a shape can use it as an edge. A Bezier curve's control points are owned like the start and end
point: copied by default, referenced with ``copyPoints=False``, and moved and mirrored with the segment. An arc keeps
only its end points and describes its curve relative to them.

.. _STRUCT/Cartesian2D/ArcSegment2D:

ArcSegment2D
------------

An :class:`~pyTooling.Cartesian2D.ArcSegment2D` is a piece of a circle from a start to an end point. It stores its
curve relative to its chord, the line segment from the start to the end point: the
:attr:`~pyTooling.Cartesian2D.ArcSegment2D.ChordPosition` of a root point on the chord, and the arc's
:attr:`~pyTooling.Cartesian2D.ArcSegment2D.Height` over the chord at that point, as a fraction of the chord's length.
The :attr:`~pyTooling.Cartesian2D.ArcSegment2D.Center` (a new point on each access), the
:attr:`~pyTooling.Cartesian2D.ArcSegment2D.Radius` and the :attr:`~pyTooling.Cartesian2D.ArcSegment2D.Direction` from
the start to the end point, a :class:`~pyTooling.Cartesian2D.SweepDirection` - ``Counterclockwise`` or ``Clockwise``,
seen with the y-axis pointing up - are computed from them. Besides the start and end point, the constructor takes
exactly one group of keyword parameters describing the circle; none or more than one group raises :exc:`ValueError`:

``center`` and ``direction``
   The center of the circle and the direction. The end point must have the start point's distance to the center,
   compared with :func:`math.isclose`. Only the center's coordinates are used.

``arcPoint``
   A third point of the arc: the arc runs from the start point through this point to the end point, so the order of
   the three points gives the direction. Only its coordinates are used. Three points on a line raise
   :exc:`ValueError`.

``height`` and optionally ``chordPosition``
   The arc's distance from its chord, the line segment from the start to the end point, measured perpendicular at a
   root point. ``chordPosition`` places the root point on the chord, as a fraction from ``0.0`` at the start point to
   ``1.0`` at the end point; the default ``0.5`` is the chord's midpoint, where the height is the arc's *sagitta*. A
   positive height lies on the left of the chord, seen from the start point, so the arc runs clockwise; a negative
   height lies on the right. The height is given as a distance and stored relative to the chord's length.

.. code-block:: text

                    arc point
                .-------x-------.
             .'         |         '.
           /            | height     \
    start x-------------+-------------x end
                    root point
          |<----------->|
          chordPosition * chord length

.. code-block:: Python

   from pyTooling.Cartesian2D import Point2D, Offset2D, ArcSegment2D, SweepDirection

   start = Point2D(0, 0)
   end =   Point2D(2, 0)

   # Three times the upper half of the circle around (1, 0) with radius 1, clockwise:
   byCenter =   ArcSegment2D(start, end, center=Point2D(1, 0), direction=SweepDirection.Clockwise)
   byArcPoint = ArcSegment2D(start, end, arcPoint=Point2D(1, 1))
   byHeight =   ArcSegment2D(start, end, height=1)

   flat = ArcSegment2D(Point2D(0, 0), Point2D(4, 0), height=-1)
   flat.Center                        # (2.0, 1.5)
   flat.Radius                        # 2.5
   flat.Direction                     # SweepDirection.Counterclockwise

The geometry behind arcs and circles is public: :func:`~pyTooling.Cartesian2D.chordPoint` computes the point at a
height over a chord, :func:`~pyTooling.Cartesian2D.circumcenter` the center of the circle through three points.

A ``center`` or an ``arcPoint`` is converted to the sagitta, the height at the chord's midpoint, and
:attr:`~pyTooling.Cartesian2D.ArcSegment2D.Center` computes the center back from it, so a given center can come back
with different last digits (``0.9999999999999432`` for ``1``); compare it with :func:`math.isclose`. An arc isn't a
circle: a start and an end point at the same position have no chord and raise :exc:`ValueError`, whatever the group -
also when assigned to :attr:`~pyTooling.Cartesian2D.ArcSegment2D.Start` or
:attr:`~pyTooling.Cartesian2D.ArcSegment2D.End`. An end point moved in place onto the other one isn't checked: the arc
has no center then.

Moving an end point, or assigning another point to :attr:`~pyTooling.Cartesian2D.ArcSegment2D.Start` or
:attr:`~pyTooling.Cartesian2D.ArcSegment2D.End`, keeps the arc's shape: its height scales with the chord, and its
center, radius and direction follow. So an arc stays valid when a joint of a
:ref:`path <STRUCT/Cartesian2D/Path>` moves.

.. code-block:: Python

   arc = ArcSegment2D(Point2D(0, 0), Point2D(2, 0), height=1)
   end = arc.End
   end += Offset2D(2, 0)              # the chord is twice as long
   arc.Height                         # 2.0
   arc.Center                         # (2.0, 0.0)

* :attr:`~pyTooling.Cartesian2D.ArcSegment2D.StartAngle` and :attr:`~pyTooling.Cartesian2D.ArcSegment2D.EndAngle` -
  the angles of both points seen from the center, in radians, from -:data:`math.pi` to :data:`math.pi`;
* :attr:`~pyTooling.Cartesian2D.ArcSegment2D.SweepAngle` - the angle from the start to the end point, positive
  counterclockwise and negative clockwise;
* :attr:`~pyTooling.Cartesian2D.ArcSegment2D.Length` - the radius times the absolute sweep angle;
* :attr:`~pyTooling.Cartesian2D.ArcSegment2D.BoundingBox` - exact: where the arc passes the leftmost, rightmost,
  lowest or highest point of its circle, it bulges past its start and end point;
* :meth:`~pyTooling.Cartesian2D.ArcSegment2D.ToChord` - a new :class:`~pyTooling.Cartesian2D.LineSegment2D` from the
  start to the end point.

.. code-block:: Python

   arc = ArcSegment2D(Point2D(2, 0), Point2D(-2, 0), center=Point2D(0, 0), direction=SweepDirection.Counterclockwise)
   arc.SweepAngle                     # 3.14159... (math.pi)
   arc.Length                         # 6.28318...
   arc.BoundingBox                    # BoundingBox2D(-2, 0, 2, 2.0)
   arc.ToChord().Length               # 4.0
   arc.MirrorY()                      # arc.Direction is SweepDirection.Clockwise

Mirroring an arc reverses its direction, so the mirrored arc bulges to the other side.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Segment2D`
      |rarr| Its base-class, the 2-dimensional segment.
   :ref:`STRUCT/Cartesian2D/Circle`
      |rarr| The full circle as a shape.

.. _STRUCT/Cartesian2D/BezierSegment2D:

BezierSegment2D
---------------

A Bezier curve runs from its start point to its end point and is pulled towards its
:attr:`~pyTooling.Cartesian2D.BezierSegment2D.ControlPoints`, like SVG's ``Q`` and ``C`` commands or TikZ'
``.. controls ..``. Its points are given in curve order:

* a :class:`~pyTooling.Cartesian2D.QuadraticBezierSegment2D` has one
  :attr:`~pyTooling.Cartesian2D.QuadraticBezierSegment2D.ControlPoint` - ``(start, controlPoint, end)``;
* a :class:`~pyTooling.Cartesian2D.CubicBezierSegment2D` has two,
  :attr:`~pyTooling.Cartesian2D.CubicBezierSegment2D.ControlPoint1` next to the start point and
  :attr:`~pyTooling.Cartesian2D.CubicBezierSegment2D.ControlPoint2` next to the end point -
  ``(start, controlPoint1, controlPoint2, end)``.

:meth:`~pyTooling.Cartesian2D.BezierSegment2D.PointAt` returns the point of the curve at a curve parameter ``t``, from
0 (the start point) to 1 (the end point). The :attr:`~pyTooling.Cartesian2D.QuadraticBezierSegment2D.BoundingBox` is
exact: it adds the points where the curve turns in x- or y-direction. The box of the control points is larger, as the
curve passes them only in special cases. :meth:`~pyTooling.Cartesian2D.BezierSegment2D.ToTuple` returns the points as
tuples, in curve order.

.. code-block:: Python

   from pyTooling.Cartesian2D import Point2D, QuadraticBezierSegment2D, CubicBezierSegment2D

   hill = QuadraticBezierSegment2D(Point2D(0, 0), Point2D(2, 4), Point2D(4, 0))
   hill.PointAt(0.5)                  # (2.0, 2.0)
   hill.BoundingBox                   # BoundingBox2D(0, 0, 4, 2.0)
   hill.Length                        # 5.91577143017839

   bow = CubicBezierSegment2D(Point2D(0, 0), Point2D(6, 0), Point2D(6, 6), Point2D(0, 6))
   bow.BoundingBox                    # BoundingBox2D(0, 0, 4.5, 6)

A Bezier curve's :attr:`~pyTooling.Cartesian2D.BezierSegment2D.Length` has no closed form: it is integrated by adaptive
Gauss-Legendre quadrature, with a relative error below 1e-9.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Segment2D`
      |rarr| Its base-class, the 2-dimensional segment.


.. _STRUCT/Cartesian2D/Ownership:

Ownership and Frames
====================

Every point is owned by at most one element: a standalone segment owns its two points, a shape owns its corners or
its center. An element given a point with ``copyPoints=False`` takes ownership of it; a point owned by another element
raises :exc:`~pyTooling.Cartesian2D.AlreadyOwnedError`, so two shapes never move each other's corners by accident.
The same point object given twice raises :exc:`~pyTooling.Cartesian2D.DuplicatePointError`. Copying is always possible -
the copy has no owner.

``Point2D(x, y, parent=shape)`` sets the owner, but doesn't register the point: the shape's points don't change. Such a
point is in the shape's frame, so it can be combined with the shape's points, and it can replace the start or end point
of its parent segment.

The edges of a shape, like those of a polygon or a polyline, are views: they reference the shape's corners, but don't
own them. Moving an edge moves the corners it references; replacing an edge's point raises
:exc:`~pyTooling.Cartesian2D.NotOwnedError`.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D
   from pyTooling.Cartesian2D.Shapes import Circle, Polygon

   center =   Point2D(1, 1)
   bubble =   Circle(center, 1, copyPoints=False)   # center.Parent is bubble
   triangle = Polygon((center, Point2D(4, 0), Point2D(2, 3)), copyPoints=False)
   # AlreadyOwnedError: Point is owned by another element already.

The coordinates of a point are relative to a **frame**: :attr:`~pyTooling.Cartesian2D.Base2D.Frame` is the frame of its
owner, and an element without a frame has ``None``. Points, segments and shapes derive from the abstract
:class:`~pyTooling.Cartesian2D.Base2D`, which holds the parent and returns the frame; segments and shapes also from
:class:`~pyTooling.Cartesian2D.Element2D`. Subtracting points or measuring the angle between line
segments of different frames raises :exc:`~pyTooling.Cartesian2D.NotInSameFrameError` instead of mixing unrelated
coordinates.


.. _STRUCT/Cartesian2D/Shapes:

Shapes
******

The shapes live in :mod:`pyTooling.Cartesian2D.Shapes`. The four-cornered shapes form a chain in which **each class
is the one above it with one more constraint**. The constraint is checked in the constructor, so an object that exists
is an object of that shape. A polygon, a circle and an ellipse stand beside that chain. The closed shapes derive from
:ref:`Geometry2D <STRUCT/Cartesian2D/Geometry2D>`, a circle and an ellipse through
:ref:`EllipticalGeometry2D <STRUCT/Cartesian2D/EllipticalGeometry2D>`, which holds their center; a
:ref:`path <STRUCT/Cartesian2D/Path>` and a :ref:`polyline <STRUCT/Cartesian2D/Polyline>`, a path of line segments, are
shapes, but no geometries.


.. _STRUCT/Cartesian2D/Shape:

Shape
=====

:class:`~pyTooling.Cartesian2D.Shapes.Shape` is the abstract base-class of every 2D shape. It carries the shape's
:ref:`ports <STRUCT/Cartesian2D/Port>`; it exists so a function can accept *a shape*. Instantiating it raises
:exc:`~pyTooling.MetaClasses.AbstractClassError`.

A shape is an :ref:`element <STRUCT/Cartesian2D/Element2D>`, so a group can hold it. Every shape implements the
element's two abstract members and two of its own:

* :attr:`~pyTooling.Cartesian2D.Element2D.BoundingBox` - the smallest axis-aligned
  :ref:`bounding box <STRUCT/Cartesian2D/BoundingBox2D>` enclosing the shape, computed on every access;
* :meth:`~pyTooling.Cartesian2D.Element2D.Move` - shifts all points of the shape by an
  :class:`~pyTooling.Cartesian2D.Offset2D`, in place. Edges share the corners, so they move along;
* :attr:`~pyTooling.Cartesian2D.Shapes.Shape.ReferencePoint` - the point the shape's coordinates start with, which the
  positions of its ports are relative to;
* :attr:`~pyTooling.Cartesian2D.Shapes.Shape.Outline` - a new :ref:`path <STRUCT/Cartesian2D/Path>` tracing the
  shape's :ref:`outline <STRUCT/Cartesian2D/Outline>`, computed on every access.

Every shape is created by :class:`~pyTooling.MetaClasses.ExtendedType` and stores its fields in slots, so a class
derived from a shape can declare ``slots=True`` too and gets no instance dictionary.

.. seealso::

   :ref:`STRUCT/Cartesian3D/Volume`
      |rarr| Its counterpart, the base-class of the 3-dimensional volumes.


.. _STRUCT/Cartesian2D/Geometry2D:

Geometry2D
==========

:class:`~pyTooling.Cartesian2D.Shapes.Geometry2D` is the abstract base-class of the closed shapes, the ones enclosing
an area. Besides the members of a :ref:`shape <STRUCT/Cartesian2D/Shape>`, it declares two abstract read-only
properties:

* :attr:`~pyTooling.Cartesian2D.Shapes.Geometry2D.Area` - the area it encloses, a :class:`float`;
* :attr:`~pyTooling.Cartesian2D.Shapes.Geometry2D.Perimeter` - the length of its outline, a :class:`float`.

A polygon and a trapezium compute both from their corners, which may be given clockwise or counterclockwise; a
rectangle and a square inherit them. A circle and an ellipse compute them from their radii; they share their center
through :ref:`EllipticalGeometry2D <STRUCT/Cartesian2D/EllipticalGeometry2D>`. A :ref:`path <STRUCT/Cartesian2D/Path>`
is a shape, but no geometry, even when it is closed.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D
   from pyTooling.Cartesian2D.Shapes import Polygon

   corner = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 1), Point2D(1, 1), Point2D(1, 3), Point2D(0, 3)))
   corner.Area                        # 6.0
   corner.Perimeter                   # 14.0

.. seealso::

   :ref:`STRUCT/Cartesian2D/Shape`
      |rarr| Its base-class, the base-class of the 2-dimensional shapes.


.. _STRUCT/Cartesian2D/Polygon:

Polygon
=======

A :class:`~pyTooling.Cartesian2D.Shapes.Polygon` is a closed shape with three or more corners, given as one iterable
of :class:`~pyTooling.Cartesian2D.Point2D` in drawing order. The edges connect the corners in that order, the last
corner back to the first one.

It keeps both views: :attr:`~pyTooling.Cartesian2D.Shapes.Polygon.Points`, the corners as a tuple, and
:attr:`~pyTooling.Cartesian2D.Shapes.Polygon.Segments`, one :class:`~pyTooling.Cartesian2D.LineSegment2D` edge per
corner, with consecutive edges sharing a corner object. The corners are copied by default; ``copyPoints=False`` keeps
the given points instead, as for a :ref:`segment <STRUCT/Cartesian2D/Segment2D>`. The polygon owns its corners, and
its edges have the polygon as parent.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D
   from pyTooling.Cartesian2D.Shapes import Polygon

   triangle = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))
   str(triangle)                      # ((0, 0) → (4, 0) → (2, 3) → (0, 0))

A corner that isn't a :class:`~pyTooling.Cartesian2D.Point2D` raises :exc:`TypeError`, fewer than three corners
raise :exc:`~pyTooling.Cartesian2D.NotEnoughCornersError`. Edges must not cross: two edges may have only their shared
corner in common, else :exc:`~pyTooling.Cartesian2D.CrossingEdgesError` is raised - for crossing edges, a corner on
another edge, or an edge running back along the previous one. The coordinates are compared exactly. Corners moved in
place later aren't checked again.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Geometry2D`
      |rarr| Its base-class, the base-class of the closed 2-dimensional shapes.
   :ref:`STRUCT/Cartesian2D/Polyline`
      |rarr| A path of line segments, built from points like a polygon.
   :ref:`STRUCT/Cartesian2D/Triangle`
      |rarr| The polygon with exactly three corners, given as three parameters.
   :ref:`STRUCT/Cartesian2D/Trapezium`
      |rarr| The polygon with exactly four corners, given as four parameters.


.. _STRUCT/Cartesian2D/Triangle:

Triangle
========

A :class:`~pyTooling.Cartesian2D.Shapes.Triangle` is a :ref:`polygon <STRUCT/Cartesian2D/Polygon>` with exactly
three corners, given as three parameters ``p0``, ``p1``, ``p2``. It copies them, and inherits everything else from the
polygon: the corners, the three edges sharing them, its area, perimeter and bounding box, moving and mirroring.
:attr:`~pyTooling.Cartesian2D.Shapes.Triangle.InnerAngles` returns the inner angles at the corners, in degrees.
:attr:`~pyTooling.Cartesian2D.Shapes.Triangle.IsRightTriangle`,
:attr:`~pyTooling.Cartesian2D.Shapes.Triangle.IsIsoscelesTriangle` and
:attr:`~pyTooling.Cartesian2D.Shapes.Triangle.IsEquilateralTriangle` tell, which special triangle the corners describe.

Computed for any triangle, as elements without parent:

* :meth:`~pyTooling.Cartesian2D.Shapes.Triangle.Altitude` - the altitude from a corner, a
  :class:`~pyTooling.Cartesian2D.LineSegment2D` perpendicular to the line through the opposite edge, and
  :meth:`~pyTooling.Cartesian2D.Shapes.Triangle.AltitudeFoot`, its end point, the foot of the altitude. For an obtuse
  triangle, the foot from an acute corner lies on the extension of the opposite edge.
* :meth:`~pyTooling.Cartesian2D.Shapes.Triangle.AltitudeVector` and
  :meth:`~pyTooling.Cartesian2D.Shapes.Triangle.AltitudeOffset` - the altitude from a corner as
  :class:`~pyTooling.Cartesian2D.Vector2D` or :class:`~pyTooling.Cartesian2D.Offset2D`, from the corner to the foot.
* :attr:`~pyTooling.Cartesian2D.Shapes.Triangle.Incircle` and :attr:`~pyTooling.Cartesian2D.Shapes.Triangle.Inradius` -
  the largest circle inside the triangle.
* :attr:`~pyTooling.Cartesian2D.Shapes.Triangle.Circumcircle` and
  :attr:`~pyTooling.Cartesian2D.Shapes.Triangle.Circumradius` - the circle through all corners.

A corner parameter must be one of :attr:`~pyTooling.Cartesian2D.Shapes.Polygon.Points` itself, not an equal point.

The altitudes, the incircle and the circumcircle are *derived elements*
(:class:`~pyTooling.Cartesian2D.Shapes.DerivedElementsMixin`): the triangle creates each on its first access and keeps
it, so later accesses return the same element. It references the triangle as its
:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`, and it moves and mirrors with the triangle - also when a group
mirrors the triangle. Moved or mirrored on its own, or added to a group, a derived element disconnects: its source
becomes ``None``, it stays where it is, and the next access creates a new one. A copy of the triangle has its own
derived elements. The foot of an altitude, its vector and its offset, and the radii are computed on each access.

.. code-block:: Python

   triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
   incircle = triangle.Incircle

   triangle.Move(Offset2D(10, 0))   # incircle.Center is (11.0, 1.0), triangle.Incircle is incircle
   incircle.MirrorX()               # incircle.DerivedFrom is None, triangle.Incircle is a new circle

Three corners on one line make edges running back along each other, which the polygon rejects with
:exc:`~pyTooling.Cartesian2D.CrossingEdgesError`.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D
   from pyTooling.Cartesian2D.Shapes import Triangle

   roof = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(2, 3))
   roof.Area                          # 6.0

The derived classes check one more property each, with :func:`math.isclose`, so a triangle rotated by an arbitrary
angle, with floating-point corners, is accepted. They raise :exc:`ValueError`, before the triangle is added to its
parent:

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Class
     - Checked property
   * - :class:`~pyTooling.Cartesian2D.Shapes.RightTriangle`
     - One inner angle is 90 |degree|, at any corner;
       :attr:`~pyTooling.Cartesian2D.Shapes.RightTriangle.RightAngleCorner` returns that corner,
       :attr:`~pyTooling.Cartesian2D.Shapes.RightTriangle.Hypotenuse` the edge opposite it, and
       :meth:`~pyTooling.Cartesian2D.Shapes.RightTriangle.AdjacentLeg` and
       :meth:`~pyTooling.Cartesian2D.Shapes.RightTriangle.OppositeLeg` the legs relative to an acute corner.
   * - :class:`~pyTooling.Cartesian2D.Shapes.IsoscelesTriangle`
     - Two edges have the same length, any two of the three.
   * - :class:`~pyTooling.Cartesian2D.Shapes.EquilateralTriangle`
     - All three edges have the same length. It is an isosceles triangle, and its inner angles are 60 |degree| each.

A right triangle with two equally long legs is isosceles too, but it is created as either one of both classes.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Polygon`
      |rarr| Its base-class, the closed shape with any number of corners.
   :ref:`STRUCT/Cartesian2D/Rectangle`
      |rarr| The four-cornered shape checked the same way, for its right angles and edge lengths.


.. _STRUCT/Cartesian2D/Trapezium:

Trapezium
=========

A :class:`~pyTooling.Cartesian2D.Shapes.Trapezium` is a :ref:`polygon <STRUCT/Cartesian2D/Polygon>` with exactly
four corners, given as four parameters in the order ``p00``, ``p01``, ``p11``, ``p10`` - around the outline, not
across it. It copies them, and inherits everything else from the polygon: the corners in
:attr:`~pyTooling.Cartesian2D.Shapes.Polygon.Points`, the four :class:`~pyTooling.Cartesian2D.LineSegment2D` edges in
:attr:`~pyTooling.Cartesian2D.Shapes.Polygon.Segments` sharing the corners, its area and perimeter, and the check that
its edges don't cross.

Both properties are read-only. Their deprecated aliases ``points`` and ``segments`` are assignable until v11.0.0, but
an assignment replaces only its own tuple: the other one isn't updated, and the shape of a
:class:`~pyTooling.Cartesian2D.Shapes.Rectangle` or :class:`~pyTooling.Cartesian2D.Shapes.Square` isn't checked again.

A corner that isn't a :class:`~pyTooling.Cartesian2D.Point2D` raises :exc:`TypeError`, crossing edges raise
:exc:`~pyTooling.Cartesian2D.CrossingEdgesError`.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Polygon`
      |rarr| Its base-class, the closed shape with any number of corners.


.. _STRUCT/Cartesian2D/Rectangle:

Rectangle
=========

A :class:`~pyTooling.Cartesian2D.Shapes.Rectangle` is a trapezium whose opposite edges are parallel and equal in
length, with 90 |degree| inner angles. The constructor compares the opposite edges' lengths and the four inner angles,
and raises :exc:`ValueError` when the four corners describe something else - a parallelogram, for example. Two
consecutive corners at the same point make edges touching each other, which the polygon rejects with
:exc:`~pyTooling.Cartesian2D.CrossingEdgesError`. Lengths and angles are compared with :func:`math.isclose`, so a
rectangle rotated by an arbitrary angle, with floating-point corners, is accepted.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Trapezium`
      |rarr| Its base-class, the four-cornered shape every other one narrows.
   :ref:`STRUCT/Cartesian3D/Cuboid`
      |rarr| Its counterpart, the volume a rectangle corresponds to.


.. _STRUCT/Cartesian2D/Square:

Square
======

A :class:`~pyTooling.Cartesian2D.Shapes.Square` is a rectangle whose edges are all the same length - one more
comparison, one more :exc:`ValueError`. A rhombus has four equally long edges, but fails the rectangle's angle check.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Rectangle`
      |rarr| Its base-class, the trapezium with four right angles.
   :ref:`STRUCT/Cartesian3D/Cube`
      |rarr| Its counterpart, the volume a square corresponds to.


.. _STRUCT/Cartesian2D/EllipticalGeometry2D:

EllipticalGeometry2D
====================

:class:`~pyTooling.Cartesian2D.Shapes.EllipticalGeometry2D` is the abstract base-class of the round
:ref:`geometries <STRUCT/Cartesian2D/Geometry2D>`, the closed shapes around a center they own: a
:ref:`circle <STRUCT/Cartesian2D/Circle>` and an :ref:`ellipse <STRUCT/Cartesian2D/Ellipse>` derive from it. It holds
the :attr:`~pyTooling.Cartesian2D.Shapes.EllipticalGeometry2D.Center`, a :class:`~pyTooling.Cartesian2D.Point2D`. The
center is copied by default; with ``copyPoints=False``, the given point is kept, and a point owned by another element
raises :exc:`~pyTooling.Cartesian2D.AlreadyOwnedError`. Moving or mirroring the shape moves or mirrors its center; an
ellipse mirrors its direction too.

The radii are fields of the derived classes, and so are the bounding box, the area and the perimeter computed from
them: a circle has one radius, an ellipse two and a direction, and neither class derives from the other. Instantiating
:class:`~pyTooling.Cartesian2D.Shapes.EllipticalGeometry2D` raises :exc:`~pyTooling.MetaClasses.AbstractClassError`.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D, Offset2D
   from pyTooling.Cartesian2D.Shapes import Circle, Ellipse

   bubble = Circle(Point2D(0, 0), 2)
   egg =    Ellipse(Point2D(5, 0), 3, 2)
   for shape in (bubble, egg):
     shape.Move(Offset2D(1, 1))

   bubble.Center                      # (1, 1)
   egg.Center                         # (6, 1)

.. seealso::

   :ref:`STRUCT/Cartesian2D/Geometry2D`
      |rarr| Its base-class, the base-class of the closed 2-dimensional shapes.
   :ref:`STRUCT/Cartesian2D/Circle`
      |rarr| The round shape with one radius.
   :ref:`STRUCT/Cartesian2D/Ellipse`
      |rarr| The round shape with two radii.


.. _STRUCT/Cartesian2D/Circle:

Circle
======

A :class:`~pyTooling.Cartesian2D.Shapes.Circle` is placed by its :attr:`~pyTooling.Cartesian2D.Shapes.Circle.Center`, a
:class:`~pyTooling.Cartesian2D.Point2D`, and sized by its :attr:`~pyTooling.Cartesian2D.Shapes.Circle.Radius`, a
positive :class:`int` or :class:`float`. The center is copied by default; ``copyPoints=False`` keeps the given
point instead. The circle owns its center.

Three read-only properties measure it:

* :attr:`~pyTooling.Cartesian2D.Shapes.Circle.Diameter` - twice the radius, in the radius' type;
* :attr:`~pyTooling.Cartesian2D.Shapes.Circle.Perimeter` - the length of its outline (circumference), a :class:`float`;
* :attr:`~pyTooling.Cartesian2D.Shapes.Circle.Area` - the area it encloses, a :class:`float`.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D
   from pyTooling.Cartesian2D.Shapes import Circle

   bubble = Circle(Point2D(10, 5), 2)
   bubble.Diameter                    # 4
   bubble.Area                        # 12.566...

A center that isn't a :class:`~pyTooling.Cartesian2D.Point2D` or a radius that isn't a number raises
:exc:`TypeError`; a radius of 0 or below raises :exc:`ValueError`.

Two class methods create a circle from the parameter groups of an :ref:`arc <STRUCT/Cartesian2D/ArcSegment2D>`; the
circle owns a new center, the given points are only read:

* :meth:`~pyTooling.Cartesian2D.Shapes.Circle.FromPoints` - the circle through three or more points: the first three
  must be distinct and not on one line, and every further point must be on their circle;
* :meth:`~pyTooling.Cartesian2D.Shapes.Circle.FromChord` - the circle through the end points of a chord and a point
  at a signed ``height`` over the chord, measured at ``chordPosition`` (default ``0.5``, the midpoint). A positive
  height is on the left of the chord, seen from its start point.

.. code-block:: Python

   ring = Circle.FromPoints((Point2D(0, 0), Point2D(4, 0), Point2D(0, 3), Point2D(4, 3)))
   ring.Center                        # (2.0, 1.5)
   ring.Radius                        # 2.5

   dome = Circle.FromChord(Point2D(0, 0), Point2D(4, 0), 1)
   dome.Center                        # (2.0, -1.5)

.. seealso::

   :ref:`STRUCT/Cartesian2D/EllipticalGeometry2D`
      |rarr| Its base-class, the base-class of the round 2-dimensional shapes around a center.
   :ref:`STRUCT/Cartesian2D/Ellipse`
      |rarr| The round shape with two radii.
   :ref:`STRUCT/Cartesian2D/ArcSegment2D`
      |rarr| A piece of a circle, given by the same parameter groups.


.. _STRUCT/Cartesian2D/Ellipse:

Ellipse
=======

An :class:`~pyTooling.Cartesian2D.Shapes.Ellipse` is placed by its
:attr:`~pyTooling.Cartesian2D.Shapes.Ellipse.Center`, a :class:`~pyTooling.Cartesian2D.Point2D`, and sized by two
radii along two perpendicular axes: :attr:`~pyTooling.Cartesian2D.Shapes.Ellipse.FirstRadius` and
:attr:`~pyTooling.Cartesian2D.Shapes.Ellipse.SecondRadius`, each a positive :class:`int` or :class:`float`. The
keyword-only parameter ``direction``, a :class:`~pyTooling.Cartesian2D.Vector2D` or an
:class:`~pyTooling.Cartesian2D.Offset2D` of any length but 0, points along the first axis; the second axis is turned
by +90 degrees (counterclockwise). Without a direction, the first axis points in x-direction, ``(1, 0)``, and the
ellipse is axis-aligned, like SVG's ``<ellipse>`` with ``rx`` and ``ry``. The center is copied by default;
``copyPoints=False`` keeps the given point instead. The ellipse owns its center.

Three read-only properties describe its axes:

* :attr:`~pyTooling.Cartesian2D.Shapes.Ellipse.Direction` - the direction of the first axis, an immutable
  :class:`~pyTooling.Cartesian2D.Vector2D` of length 1, its first non-zero component positive. A given direction is
  normalized, unless its length is 1 already: ``(0, 1)`` stays an integer vector. As ``d`` and ``-d`` describe the same
  ellipse, ``(-3, 4)`` is stored as ``(0.6, -0.8)``;
* :attr:`~pyTooling.Cartesian2D.Shapes.Ellipse.FirstAxis` - a new vector from the center to the end of the first axis,
  the direction scaled by the first radius;
* :attr:`~pyTooling.Cartesian2D.Shapes.Ellipse.SecondAxis` - a new vector from the center to the end of the second
  axis, the direction turned by +90 degrees and scaled by the second radius.

An ellipse is a closed shape, an :ref:`EllipticalGeometry2D <STRUCT/Cartesian2D/EllipticalGeometry2D>` like a
circle, measured by two read-only properties:

* :attr:`~pyTooling.Cartesian2D.Shapes.Ellipse.Area` - the area it encloses, a :class:`float`;
* :attr:`~pyTooling.Cartesian2D.Shapes.Ellipse.Perimeter` - the length of its outline (circumference), a
  :class:`float`. It is Ramanujan's second approximation: exact for equal radii, otherwise less than 0.04 % too small.

Its :attr:`~pyTooling.Cartesian2D.Shapes.Ellipse.BoundingBox` is the smallest axis-aligned box around the rotated
ellipse: with the semi-axes ``u`` and ``v``, it reaches ``sqrt(ux ** 2 + vx ** 2)`` from the center in x-direction and
``sqrt(uy ** 2 + vy ** 2)`` in y-direction. Its coordinates are floats, also for an axis-aligned ellipse.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D, Offset2D
   from pyTooling.Cartesian2D.Shapes import Ellipse

   egg = Ellipse(Point2D(10, 5), 3, 2)
   egg.BoundingBox                    # BoundingBox2D(7.0, 3.0, 13.0, 7.0)
   egg.Area                           # 18.849...
   egg.Perimeter                      # 15.865...

   tilted = Ellipse(Point2D(0, 0), 3, 2, direction=Offset2D(3, 4))
   tilted.Direction                   # (0.6, 0.8)
   tilted.FirstAxis                   # (1.8, 2.4), up to rounding
   tilted.SecondAxis                  # (-1.6, 1.2)
   tilted.BoundingBox                 # BoundingBox2D(-2.408..., -2.683..., 2.408..., 2.683...)

Moving an ellipse moves its center. Mirroring mirrors its center as a point and its direction as a vector, the radii
stay: :meth:`~pyTooling.Cartesian2D.Element2D.MirrorX` and :meth:`~pyTooling.Cartesian2D.Element2D.MirrorY` both
negate the direction's y-component (a direction ``(0, 1)`` stays), and an oblique
:ref:`line <STRUCT/Cartesian2D/Line2D>` rotates the ellipse. The ellipse gets a new direction vector; a direction read
before stays as it was.

.. code-block:: Python

   tilted.MirrorX()
   tilted.Direction                   # (0.6, -0.8)

A center that isn't a :class:`~pyTooling.Cartesian2D.Point2D`, a radius that isn't a number or a direction that isn't
a vector raises :exc:`TypeError`; a radius of 0 or below or a direction ``(0, 0)``
raises :exc:`ValueError`. Equal radii are accepted: such an ellipse is a
circle, but not a :class:`~pyTooling.Cartesian2D.Shapes.Circle` object.

.. seealso::

   :ref:`STRUCT/Cartesian2D/EllipticalGeometry2D`
      |rarr| Its base-class, the base-class of the round 2-dimensional shapes around a center.
   :ref:`STRUCT/Cartesian2D/Circle`
      |rarr| The round shape with one radius.


.. _STRUCT/Cartesian2D/Path:

Path
====

A :class:`~pyTooling.Cartesian2D.Shapes.Path` is a chain of connected segments, like SVG's ``<path>``: line segments,
:ref:`arcs and Bezier curves <STRUCT/Cartesian2D/CurvedSegments>`, in any mix. It is built from a sequence of
segments, each starting at the end point of the previous one - the coordinates must be equal, else the constructor
raises :exc:`ValueError`. With ``closed=True``, the last segment must end at the start point of the first one; no
closing line is added.

The path copies the given segments as its **edges**, the way a :ref:`polygon <STRUCT/Cartesian2D/Polygon>` builds its
edges from its corners: consecutive edges share their joint, and the path owns every point - the joints in
:attr:`~pyTooling.Cartesian2D.Shapes.Path.Points` and the points defining the curves, like a Bezier curve's control
points.
:attr:`~pyTooling.Cartesian2D.Shapes.Path.Segments` holds the edges, :attr:`~pyTooling.Cartesian2D.Shapes.Path.IsClosed`
tells whether the path is closed. The given segments stay as they are; an edge references its segment's
:attr:`~pyTooling.Cartesian2D.Element2D.Value` and holds a shallow copy of its key-value-pairs.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D, LineSegment2D, ArcSegment2D, QuadraticBezierSegment2D, \
                                            SweepDirection
   from pyTooling.Cartesian2D.Shapes import Path

   drop = Path((
     LineSegment2D(Point2D(0, 0), Point2D(4, 0)),
     ArcSegment2D(Point2D(4, 0), Point2D(4, 4), center=Point2D(4, 2), direction=SweepDirection.Counterclockwise),
     QuadraticBezierSegment2D(Point2D(4, 4), Point2D(2, 6), Point2D(0, 4)),
     LineSegment2D(Point2D(0, 4), Point2D(0, 0))
   ), closed=True)

   line, arc, curve, back = drop.Segments
   len(drop.Points)                   # 4 joints
   line.End is arc.Start              # True
   drop.BoundingBox                   # BoundingBox2D(0, 0, 6.0, 5.0)

The :attr:`~pyTooling.Cartesian2D.Shapes.Path.BoundingBox` is the union of the edges' exact bounding boxes.
:attr:`~pyTooling.Cartesian2D.Shapes.Path.Length` sums the edges' lengths, a Bezier curve's computed numerically. A
closed path's :attr:`~pyTooling.Cartesian2D.Shapes.Path.SignedArea` is the enclosed area, positive if the path runs
counterclockwise (y-axis up), negative if clockwise. Moving or mirroring a path moves or mirrors each joint once
and the edges' other points; a mirrored arc reverses its direction. A copy shares its copied joints between its edges,
like the original. The point, the direction and the normal at a fraction of the path's length are described with the
:ref:`outlines <STRUCT/Cartesian2D/Outline>`.

An open path grows at both ends: :meth:`~pyTooling.Cartesian2D.Shapes.Path.AppendSegment` takes a segment starting at
the path's end point, :meth:`~pyTooling.Cartesian2D.Shapes.Path.PrependSegment` one ending at its start point. The path
copies the segment as a new edge sharing that joint, like the initializer does. A closed path doesn't get opened: both
raise :exc:`~pyTooling.Exceptions.InvalidOperationError`.

.. code-block:: Python

   wire = Path((LineSegment2D(Point2D(0, 0), Point2D(4, 0)), ))
   wire.AppendSegment(ArcSegment2D(Point2D(4, 0), Point2D(4, 4), height=-2))
   wire.PrependSegment(LineSegment2D(Point2D(-2, 0), Point2D(0, 0)))

   len(wire.Segments)                 # 3
   wire.Points[-1]                    # (4, 4)
   wire.BoundingBox                   # BoundingBox2D(-2, 0, 6.0, 4)

.. seealso::

   :ref:`STRUCT/Cartesian2D/Shape`
      |rarr| Its base-class, the base-class of the 2-dimensional shapes.
   :ref:`STRUCT/Cartesian2D/Polygon`
      |rarr| The closed shape of straight edges, built from its corners.


.. _STRUCT/Cartesian2D/Polyline:

Polyline
========

A :class:`~pyTooling.Cartesian2D.Shapes.Polyline` is a :ref:`path <STRUCT/Cartesian2D/Path>` of line segments, like
SVG's ``<polyline>``. It is built from two or more points instead of segments, given as one iterable of
:class:`~pyTooling.Cartesian2D.Point2D` in drawing order: every edge is a :class:`~pyTooling.Cartesian2D.LineSegment2D`
between two consecutive points, and consecutive edges share their point. With ``closed=True``, an edge connects the
last point back to the first one; a closed polyline needs three or more points.

It inherits the path's members: :attr:`~pyTooling.Cartesian2D.Shapes.Path.Points`,
:attr:`~pyTooling.Cartesian2D.Shapes.Path.Segments`, :attr:`~pyTooling.Cartesian2D.Shapes.Path.IsClosed`,
:attr:`~pyTooling.Cartesian2D.Shapes.Path.Length`, the bounding box, moving and mirroring. The points are copied by
default; ``copyPoints=False`` keeps the given points instead, as for a polygon.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D
   from pyTooling.Cartesian2D.Shapes import Polyline

   zigzag = Polyline((Point2D(0, 0), Point2D(3, 4), Point2D(6, 0)))
   str(zigzag)                        # ((0, 0) → (3, 4) → (6, 0))
   zigzag.Length                      # 10.0

   wedge = Polyline((Point2D(0, 0), Point2D(3, 4), Point2D(6, 0)), closed=True)
   len(wedge.Segments)                # 3
   wedge.Length                       # 16.0

A point that isn't a :class:`~pyTooling.Cartesian2D.Point2D` raises :exc:`TypeError`, fewer than two points - three
for a closed polyline - raise :exc:`~pyTooling.Cartesian2D.NotEnoughCornersError`. Unlike a polygon's, a polyline's
edges may cross each other.

Paths, polylines and polygons convert into each other, where no approximation is needed. Each conversion copies the
points, references the same value and copies the key-value-pairs shallowly:

* :meth:`~pyTooling.Cartesian2D.Shapes.Path.ToPolyline` - a path of line segments becomes a polyline, open or closed
  like the path; a polyline inherits it, a copy;
* :meth:`~pyTooling.Cartesian2D.Shapes.Path.ToPolygon` - a closed path of line segments, a closed polyline too,
  becomes a polygon, which checks its edges for crossings;
* :meth:`~pyTooling.Cartesian2D.Shapes.Polygon.ToPolyline` - a polygon, and so a trapezium, rectangle or square,
  becomes a closed polyline.

An open path or polyline encloses no area: :meth:`~pyTooling.Cartesian2D.Shapes.Path.ToPolygon` raises
:exc:`~pyTooling.Exceptions.InvalidOperationError`. So do both path conversions for a path with an arc or a Bezier
curve, as a curve can't be converted without an approximation.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Path`
      |rarr| Its base-class, the chain of segments of any kind.
   :ref:`STRUCT/Cartesian2D/Polygon`
      |rarr| The closed shape of straight edges, which encloses an area.


.. _STRUCT/Cartesian2D/Outline:

Outline
=======

Every shape traces its outline as a :ref:`path <STRUCT/Cartesian2D/Path>`:
:attr:`~pyTooling.Cartesian2D.Shapes.Shape.Outline` returns a new geometric path in the shape's frame, without parent,
ports and values. It is computed on every access, so it follows a shape, which was moved or mirrored. Its start point
and orientation depend on the shape; *counterclockwise* means with the y-axis pointing up:

* polygon, trapezium, rectangle, square - a closed :ref:`polyline <STRUCT/Cartesian2D/Polyline>` through the corners.
  It starts at the first corner and runs in the order the corners are given, counterclockwise or clockwise;
* circle - a closed path of two semicircular :class:`~pyTooling.Cartesian2D.ArcSegment2D`. It starts at the point
  right of the center, in the positive x-direction, and runs counterclockwise;
* ellipse - a closed path of four :class:`~pyTooling.Cartesian2D.CubicBezierSegment2D`, one per quarter. It starts at
  the end of the :attr:`~pyTooling.Cartesian2D.Shapes.Ellipse.FirstAxis` and runs counterclockwise. The curves are an
  approximation: their control points are at ``kappa = 4 * (sqrt(2) - 1) / 3`` (about 0.5523) of the semi-axes from
  the curves' end points. They pass the ends of the axes and deviate from the ellipse by at most 0.03 % of the larger
  radius;
* path, polyline - a geometric copy, open or closed like the shape, starting at its start point. Its edges have no
  values and key-value-pairs.

A position along a path is a fraction of its length, from 0 at the start point to 1 at the end point:

* :meth:`~pyTooling.Cartesian2D.Shapes.Path.PointAtFraction` - the point at that position;
* :meth:`~pyTooling.Cartesian2D.Shapes.Path.DirectionAtFraction` - the unit tangent, pointing along the path;
* :meth:`~pyTooling.Cartesian2D.Shapes.Path.NormalAtFraction` - the unit normal. On a closed path, it points outwards,
  whichever way the path runs (the sign of :attr:`~pyTooling.Cartesian2D.Shapes.Path.SignedArea` decides). On an open
  path, it points to the right, seen in the path's direction: the tangent turned by -90 degrees (clockwise, y-axis up).

Unlike :meth:`BezierSegment2D.PointAt() <pyTooling.Cartesian2D.BezierSegment2D.PointAt>`, which takes the curve
parameter, the fraction is measured along the path's length. At a joint, the direction is the one of the segment
starting there; at fraction 1, the one of the last segment. Segments without length are skipped. The lengths of line
segments and arcs are exact; a Bezier curve's length is integrated by adaptive Gauss-Legendre quadrature, and the
position on the curve is found by Newton's method: a point's distance along the curve differs from the exact one by
less than 1e-9 of the curve's length. A fraction out of range 0..1 raises :exc:`ValueError`, a path without length
:exc:`~pyTooling.Exceptions.InvalidOperationError`.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D
   from pyTooling.Cartesian2D.Shapes import Circle, Polyline

   wire = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(4, 3)))
   wire.PointAtFraction(2 / 7)        # Point2D(2.0, 0.0)
   wire.DirectionAtFraction(4 / 7)    # Vector2D(0.0, 1.0), the joint's next segment
   wire.NormalAtFraction(2 / 7)       # Vector2D(0.0, -1.0), right of the open path

   outline = Circle(Point2D(0, 0), 2).Outline
   len(outline.Segments)              # 2 arcs
   outline.Length                     # 12.566370614359172
   outline.PointAtFraction(0.25)      # Point2D(1.2246467991473532e-16, 2.0)
   outline.NormalAtFraction(0.25)     # Vector2D(6.123233995736766e-17, 1.0), outwards

:meth:`Port.FromOutline() <pyTooling.Cartesian2D.Shapes.Port.FromOutline>` places a
:ref:`port <STRUCT/Cartesian2D/Port>` at a position along a shape's outline.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Path`
      |rarr| The chain of segments an outline is.
   :ref:`STRUCT/Cartesian2D/Port`
      |rarr| The named points of a shape, placed on its outline by a fraction of its length.


.. _STRUCT/Cartesian2D/Groups:

Groups
******

The groups live in :mod:`pyTooling.Cartesian2D.Groups`. A group places shapes, segments and other groups at an
offset, so a drawing is built from parts that are positioned as a whole.


.. _STRUCT/Cartesian2D/Element2D:

Element2D
=========

:class:`~pyTooling.Cartesian2D.Element2D` is the abstract base-class of everything a group or canvas can hold: shapes,
segments and groups. An element belongs to at most one group or canvas, its
:attr:`~pyTooling.Cartesian2D.Element2D.Parent`, and offers:

* :attr:`~pyTooling.Cartesian2D.Element2D.BoundingBox` in its frame and
  :attr:`~pyTooling.Cartesian2D.Element2D.AbsoluteBoundingBox` relative to the origin;
* :meth:`~pyTooling.Cartesian2D.Element2D.Move`, shifting it in its frame;
* :meth:`~pyTooling.Cartesian2D.Element2D.MirrorX` and :meth:`~pyTooling.Cartesian2D.Element2D.MirrorY`, mirroring
  it vertically at a vertical axis (the x-coordinates flip) or horizontally at a horizontal axis (the y-coordinates
  flip), through an edge or the center of its bounding box, named by an :class:`~pyTooling.Cartesian2D.Alignment2D` and
  optionally shifted by an offset;
* :meth:`~pyTooling.Cartesian2D.Element2D.MirrorAt`, mirroring it at a :ref:`line <STRUCT/Cartesian2D/Line2D>` in
  absolute coordinates, which several elements can share;
* :meth:`~pyTooling.Cartesian2D.Element2D.MoveTo`, moving it into another group - by default keeping its absolute
  position, so its local coordinates change;
* :meth:`~pyTooling.Cartesian2D.Element2D.AlignTo`, moving it so an edge or the center of its bounding box aligns
  with another element's - see :class:`~pyTooling.Cartesian2D.Alignment2D`. Both elements may be in different groups.

Assigning :attr:`~pyTooling.Cartesian2D.Element2D.Parent` moves an element into a group too, but keeps its local
coordinates. A group can't become its own descendant: that raises :exc:`~pyTooling.Cartesian2D.GroupCycleError`. An
edge of a shape belongs to its shape and can't be moved into a group.

A *derived element*, like a triangle's altitude, is created and kept by its source shape,
:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`. ``Move``, the ``Mirror`` methods and assigning a parent disconnect
it from its source - see :ref:`STRUCT/Cartesian2D/Triangle`.

Every shape, segment and group takes a keyword-only parameter ``parent``: a group or canvas given there registers the
new element, as :meth:`~pyTooling.Cartesian2D.Groups.Group2D.AddChild` does. The element registers when it is fully
initialized, so a failing check leaves nothing in the group or canvas. A segment with a shape as ``parent`` is an edge
of that shape instead. A :class:`~pyTooling.Cartesian2D.Point2D` with a ``parent`` is different, it isn't registered:
see :ref:`STRUCT/Cartesian2D/Ownership`.

An element carries an optional :attr:`~pyTooling.Cartesian2D.Element2D.Value` and arbitrary key-value-pairs
(:class:`~pyTooling.DataModel.KeyValuePairsMixin`), given by the keyword-only parameters ``value`` and
``keyValuePairs``. The value is any object, for example the model object a shape draws. The key-value-pairs are read
and written with the dictionary syntax; ``in``, :pycode:`len(element)` and iterating an element address the
key-value-pairs, not its points or children. ``Copy()`` and :func:`copy.copy` keep the value (the same object) and copy
the key-value-pairs shallowly; :func:`copy.deepcopy` copies both deeply. Points carry neither, to stay small. A copy
isn't in the group or canvas of the original.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D
   from pyTooling.Cartesian2D.Shapes import Circle

   pin = Circle(Point2D(10, 5), 2, value="clock", keyValuePairs={"layer": 1})

   pin["inverted"] = True

   pin.Value                          # 'clock'
   len(pin)                           # 2
   pin.Copy()["layer"]                # 1


.. _STRUCT/Cartesian2D/Group2D:

Group2D
=======

A :class:`~pyTooling.Cartesian2D.Groups.Group2D` has an :attr:`~pyTooling.Cartesian2D.Groups.Group2D.Offset`, a
:attr:`~pyTooling.Cartesian2D.Groups.Group2D.Rotation` and :attr:`~pyTooling.Cartesian2D.Groups.Group2D.Children`. The
coordinates of all children are **relative to the group**, and a group without a parent is relative to the origin. So
moving a group changes its offset only - the coordinates of its children stay as they are.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D, Offset2D
   from pyTooling.Cartesian2D.Shapes import Circle
   from pyTooling.Cartesian2D.Groups import Group2D

   wheel = Circle(Point2D(1, 1), 1)
   axle =  Group2D(Offset2D(10, 0), (wheel, ))
   car =   Group2D(Offset2D(0, 5), (axle, ))

   wheel.Center                       # (1, 1), relative to axle
   wheel.Center.Absolute              # (11, 6)
   car.BoundingBox                    # BoundingBox2D(10, 5, 12, 7)
   car.Move(Offset2D(100, 0))         # wheel.Center is still (1, 1)

Children are given to the constructor or added by :meth:`~pyTooling.Cartesian2D.Groups.Group2D.AddChild`, and removed
by :meth:`~pyTooling.Cartesian2D.Groups.Group2D.RemoveChild`. A child of another element raises
:exc:`~pyTooling.Cartesian2D.AlreadyOwnedError` - use :meth:`~pyTooling.Cartesian2D.Element2D.MoveTo` to move it.

A group's :attr:`~pyTooling.Cartesian2D.Groups.Group2D.BoundingBox` is the union of its children's bounding boxes,
shifted by its offset, so it is in the group's own frame. A group without children has no bounding box and raises
:exc:`~pyTooling.Cartesian2D.Groups.EmptyGroupError`. :meth:`~pyTooling.Cartesian2D.Groups.Group2D.DistributeX` and
:meth:`~pyTooling.Cartesian2D.Groups.Group2D.DistributeY` move the children along that axis, so the gaps between them
are equal: either at a given distance after the first child, or evenly between the first and the last child.

The frame of a point, segment or shape inside a group is that group. Subtracting points of different groups raises
:exc:`~pyTooling.Cartesian2D.NotInSameFrameError`; subtract their absolute positions instead.

``Copy()`` and :func:`copy.copy` copy a group or a canvas with a copy of each child, made by the child's ``Copy()``;
:func:`copy.deepcopy` uses deep copies of the children. The copy of a group has no parent and the same rotation.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Ownership`
      |rarr| How points belong to shapes and segments.


.. _STRUCT/Cartesian2D/Group2D/Rotation:

Rotation
--------

A group's :attr:`~pyTooling.Cartesian2D.Groups.Group2D.Rotation` is an angle in degrees, given by the keyword-only
parameter ``rotation`` or assigned later. ``0`` keeps the axes of the parent; a positive angle turns the x-axis towards
the y-axis: counterclockwise with the y-axis pointing up, clockwise on a canvas with the y-axis pointing down (like
``rotate()`` in SVG). The angle is stored from 0 to less than 360 (``-90`` becomes ``270``); a multiple of 90 rotates
exactly, so integer coordinates stay integers. The children's axes are rotated by this angle about the group's origin,
then moved by the offset: a child's point ``p`` is at ``R(rotation) * p + offset`` in the group's frame. Rotating a
group changes its rotation only - the coordinates of its children stay as they are, like when it is moved. A nested
group adds its rotation to its parent's, so :attr:`~pyTooling.Cartesian2D.Groups.Group2D.AbsoluteRotation` is the sum
up the parent chain.

:func:`~pyTooling.Cartesian2D.toSineAndCosine` returns the sine and the cosine of an angle in degrees, exact for
multiples of 90: ``toSineAndCosine(90)`` is ``(1, 0)``, not ``(1.0, 6.123233995736766e-17)``. The rotations use it.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D, Offset2D
   from pyTooling.Cartesian2D.Shapes import Circle
   from pyTooling.Cartesian2D.Groups import Group2D

   wheel = Circle(Point2D(1, 0), 1)
   axle =  Group2D(Offset2D(10, 0), (wheel, ), rotation=90)

   wheel.Center                       # (1, 0), relative to axle
   wheel.Center.Absolute              # (10, 1)
   axle.BoundingBox                   # BoundingBox2D(9, 0, 11, 2)
   axle.Rotation = -90                # stored as 270; wheel.Center.Absolute is (10, -1)

Everything computed across groups takes the rotations into account:

* :attr:`~pyTooling.Cartesian2D.Point2D.Absolute`, :attr:`~pyTooling.Cartesian2D.Groups.Group2D.AbsoluteOffset` and a
  port's :attr:`~pyTooling.Cartesian2D.Shapes.Port.AbsolutePosition` rotate and move a position through every group up
  the parent chain. :attr:`~pyTooling.Cartesian2D.Shapes.Port.AbsoluteDirection` rotates a port's direction.
* A rotated group's :attr:`~pyTooling.Cartesian2D.Groups.Group2D.BoundingBox`, and an element's
  :attr:`~pyTooling.Cartesian2D.Element2D.AbsoluteBoundingBox` in a rotated group, is the axis-aligned box of the
  rotated geometry, not the rotated box: a rotated circle keeps its circle's box around its rotated center, a rotated
  rectangle encloses its rotated corners, an arc, a Bezier curve and an ellipse their rotated curves. The decorated
  bounding boxes rotate the markers of ports along.
* Mirroring a rotated group mirrors its offset and its children like an unrotated group, and **negates its
  rotation**, so the mirrored drawing is the mirror image of the rotated one. :meth:`Canvas2D.Mirror()
  <pyTooling.Cartesian2D.Groups.Canvas2D.Mirror>` keeps a drawing's appearance with rotated groups too.
* :meth:`~pyTooling.Cartesian2D.Element2D.MirrorAt` converts its absolute line into a rotated frame, so an element in a
  rotated group is mirrored at the same absolute line.
* :meth:`~pyTooling.Cartesian2D.Element2D.MoveTo` keeps the absolute position across frames of different rotations: a
  shape or segment is rotated by the difference of both rotations, a group changes its rotation. A text moves to its
  new position, but keeps its glyphs upright.
* :meth:`~pyTooling.Cartesian2D.Element2D.AlignTo` moves an element in a rotated group along the absolute axes.
* :meth:`~pyTooling.Cartesian2D.Groups.Group2D.DistributeX` and
  :meth:`~pyTooling.Cartesian2D.Groups.Group2D.DistributeY` distribute along the axes of the group or canvas
  holding the children.

A :class:`~pyTooling.Cartesian2D.Groups.Canvas2D` has a :attr:`~pyTooling.Cartesian2D.Groups.Canvas2D.Rotation` too
(keyword-only parameter ``rotation``): it rotates the whole drawing about the origin, see
:ref:`STRUCT/Cartesian2D/Canvas2D`.


.. _STRUCT/Cartesian2D/Canvas2D:

Canvas2D
========

A :class:`~pyTooling.Cartesian2D.Groups.Canvas2D` is the root of a drawing. It holds shapes, segments and groups like a
group does, but has no offset and no parent: its children are relative to the origin. It knows the
:attr:`~pyTooling.Cartesian2D.Groups.Canvas2D.Direction` of its y-axis, a
:class:`~pyTooling.Cartesian2D.Groups.YAxisDirection`:

* ``Up`` - y-coordinates grow upwards, as in mathematics (the default);
* ``Down`` - y-coordinates grow downwards, as on a screen or in SVG.

A canvas has an optional :attr:`~pyTooling.Cartesian2D.Groups.Canvas2D.Size`, a
:class:`~pyTooling.Cartesian2D.Size2D` starting at the origin. Without one, it is open in every direction.

A canvas' :attr:`~pyTooling.Cartesian2D.Groups.Canvas2D.Rotation` rotates its children's axes about the origin, like the
rotation of a group (:ref:`STRUCT/Cartesian2D/Group2D/Rotation`): absolute positions, the canvas' bounding boxes and the
renderers include it. The size isn't rotated: it stays the drawn area, starting at the origin.

:meth:`~pyTooling.Cartesian2D.Groups.Canvas2D.Mirror` flips the canvas to the other direction, so the drawing looks the
same afterwards. Every level of the drawing negates its y-coordinates - a group's offset relative to its parent, every
point relative to its group. On a canvas with a size, the top level uses ``height - y`` instead, so the drawing stays
on the canvas. A rotated canvas negates its rotation and moves its children, so a point at ``y`` is at ``height - y``
of the drawn area afterwards.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D, Offset2D, Size2D
   from pyTooling.Cartesian2D.Shapes import Circle
   from pyTooling.Cartesian2D.Groups import Canvas2D, Group2D, YAxisDirection

   wheel =  Circle(Point2D(1, 2), 1)
   axle =   Group2D(Offset2D(10, 20), (wheel, ))
   canvas = Canvas2D(YAxisDirection.Down, Size2D(400, 300), (axle, ))

   canvas.Top(wheel)                  # 21
   canvas.Mirror()                    # canvas.Direction is YAxisDirection.Up
   axle.Offset                        # (10, 280)
   wheel.Center                       # (1, -2)
   canvas.Top(wheel)                  # 279

A bounding box keeps its minimum and maximum, whatever the direction. Which of them is the top edge depends on the
canvas: :meth:`~pyTooling.Cartesian2D.Groups.Canvas2D.Top` and :meth:`~pyTooling.Cartesian2D.Groups.Canvas2D.Bottom`
return the absolute y-coordinate of an element's top and bottom edge, and
:attr:`~pyTooling.Cartesian2D.Groups.Canvas2D.TopAlignment` and
:attr:`~pyTooling.Cartesian2D.Groups.Canvas2D.BottomAlignment` the :class:`~pyTooling.Cartesian2D.Alignment2D` to pass
to :meth:`~pyTooling.Cartesian2D.Element2D.AlignTo`. An element of another canvas raises
:exc:`~pyTooling.Cartesian2D.NotInSameFrameError`.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Group2D`
      |rarr| The nested container, placed at an offset.


.. _STRUCT/Cartesian2D/Port:

Ports
*****

A :class:`~pyTooling.Cartesian2D.Shapes.Port` is a named point of a :ref:`shape <STRUCT/Cartesian2D/Shape>` or a
:ref:`group <STRUCT/Cartesian2D/Group2D>`, where a line starts or ends, like a pin of a symbol or a connection point of
a box in a diagram. A port has no size and isn't drawn itself. Shapes and groups share the ports through
:class:`~pyTooling.Cartesian2D.Shapes.PortsMixin`: :attr:`~pyTooling.Cartesian2D.Shapes.PortsMixin.Ports` is a
dictionary of the ports by their :attr:`~pyTooling.Cartesian2D.Shapes.Port.ID`, or ``None``, if there are no ports. An
ID is any hashable value, like ``"east"`` or the name of a model object's port.

A port is added in two ways:

* created with the shape or group as parameter ``parent``, or
* given to the initializer of the shape or group in parameter ``ports``, which every shape class and
  :class:`~pyTooling.Cartesian2D.Groups.Group2D` take.

A port belongs to one shape or group: a port of another one raises :exc:`~pyTooling.Cartesian2D.AlreadyOwnedError`, a
second port with the same ID :exc:`~pyTooling.Cartesian2D.DuplicatePortError`. A port's
:attr:`~pyTooling.Cartesian2D.Shapes.Port.Parent` is read-only.

A port's :attr:`~pyTooling.Cartesian2D.Shapes.Port.Offset` is its position relative to the
:attr:`~pyTooling.Cartesian2D.Shapes.PortsMixin.ReferencePoint`, the point the coordinates of the shape or group start
with:

+---------------------------------------------+------------------------------------------+
| Shape                                       | Reference point                          |
+=============================================+==========================================+
| Polygon, trapezium, rectangle, square       | the first corner                         |
+---------------------------------------------+------------------------------------------+
| Circle, ellipse                             | the center                               |
+---------------------------------------------+------------------------------------------+
| Path, polyline                              | the start point                          |
+---------------------------------------------+------------------------------------------+
| Group                                       | its origin (children's coordinates)      |
+---------------------------------------------+------------------------------------------+

So a port moves and mirrors with its shape or group: moving a shape moves its reference point, moving a group its
offset, and mirroring mirrors the reference point and the port's offset.
:attr:`~pyTooling.Cartesian2D.Shapes.Port.Position` is the port's position in its frame - the frame of a shape, the
group itself for a group - :attr:`~pyTooling.Cartesian2D.Shapes.Port.AbsolutePosition` its position relative to the
origin.

A group's ports compose a complex shape: a symbol built from a box, a name and pin markers exposes its pins at the
group, and a layout connects lines to the group's ports without looking into it. A
line starting or ending at a port takes a copy of that position; it doesn't follow the port, when the shape is moved
afterwards.

The optional :attr:`~pyTooling.Cartesian2D.Shapes.Port.Direction` is a :class:`~pyTooling.Cartesian2D.Vector2D`, the
direction a line leaves the shape at the port, like the outward normal of the edge the port is on. A line entering the
shape at the port runs against it.

The optional :attr:`~pyTooling.Cartesian2D.Shapes.Port.Marker` is a shape drawn at the port's position, like a small
square or triangle, or a :class:`~pyTooling.Cartesian2D.Groups.Group2D` combining several shapes, like a circle with a
cross. The port owns it, and the marker's coordinates are relative to the port's position. A
:ref:`renderer <STRUCT/Cartesian2D/Render>` draws the markers of a shape's ports after the shape, and those of a group's
ports inside the group, after its children.

.. code-block:: Python

   from pyTooling.Cartesian2D         import Point2D, Offset2D, Vector2D
   from pyTooling.Cartesian2D.Shapes  import Port
   from pyTooling.Cartesian2D.Groups  import Group2D
   from pyTooling.Cartesian2D.Drawing import Rectangle, Square

   group = Group2D(Offset2D(100, 50))
   box =   Rectangle(Point2D(0, 0), Point2D(0, 20), Point2D(40, 20), Point2D(40, 0), parent=group)
   pin =   Square(Point2D(-2, -2), Point2D(-2, 2), Point2D(2, 2), Point2D(2, -2))
   east =  Port("east", Offset2D(40, 10), direction=Vector2D(1, 0), marker=pin, parent=box)

   box.Ports                          # {'east': Port('east', Offset2D(40, 10))}
   east.Position                      # Point2D(40, 10)
   east.AbsolutePosition              # Point2D(140, 60)

   box.MirrorX()
   east.Position                      # Point2D(0, 10)
   east.Direction                     # Vector2D(-1, 0)

A port on a shape's :ref:`outline <STRUCT/Cartesian2D/Outline>` is created by
:meth:`~pyTooling.Cartesian2D.Shapes.Port.FromOutline` from a fraction of the outline's length, like ports evenly
spread on a circle at ``k / 6``. The port is added to the shape; its offset is the point on the outline relative to the
reference point, its direction the outline's outward normal there - also for a polygon with clockwise corners. On an
open path, the direction is the normal on the right of the path. The port keeps its offset and direction, when the
shape is changed afterwards. A group has no outline, so its ports are placed by their offset.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D
   from pyTooling.Cartesian2D.Shapes import Port, Circle, Rectangle

   circle = Circle(Point2D(0, 0), 10)
   for index in range(6):
     Port.FromOutline(index, circle, index / 6)

   circle.Ports[1]                    # Port(1, Offset2D(5.000000000000001, 8.660254037844386))
   circle.Ports[1].Direction          # Vector2D(0.5000000000000001, 0.8660254037844386)

   box =  Rectangle(Point2D(0, 0), Point2D(0, 20), Point2D(40, 20), Point2D(40, 0))
   east = Port.FromOutline("east", box, 70 / 120)
   east                               # Port('east', Offset2D(40.0, 10.0))
   east.Direction                     # Vector2D(1.0, 0.0)

A marker isn't part of the geometry: :attr:`~pyTooling.Cartesian2D.Element2D.BoundingBox` - the *object bounding box*
of :term:`SVG` 2 - doesn't include it, so a marker doesn't move an alignment or a mirror axis.
:attr:`~pyTooling.Cartesian2D.Element2D.DecoratedBoundingBox` - SVG's *decorated bounding box* - does: a shape's or
group's box is united with its markers' boxes, a group's and canvas' with its children's decorated boxes.

A copy of a shape or group, also by :func:`copy.copy` and :func:`copy.deepcopy`, holds copies of its ports, and so does
a shape converted into another one, like a polygon into a polyline. :meth:`~pyTooling.Cartesian2D.Shapes.Port.Copy`
copies a single port, without a parent and with a copy of its marker.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Shape`
      |rarr| The base-class of the shapes, which have ports.
   :ref:`STRUCT/Cartesian2D/Group2D`
      |rarr| The group of elements, which has ports too.


.. _STRUCT/Cartesian2D/Drawing:

Drawing
*******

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
=====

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
===============

A :class:`~pyTooling.Cartesian2D.Drawing.Stroke` is the style of a line or an outline: a positive
:attr:`~pyTooling.Cartesian2D.Drawing.Stroke.Width` in the unit of the coordinates, a
:attr:`~pyTooling.Cartesian2D.Drawing.Stroke.Color` and a :class:`~pyTooling.Cartesian2D.Drawing.LineStyle`: ``Solid``
(the default), ``Dashed`` or ``Dotted``. A :class:`~pyTooling.Cartesian2D.Drawing.Fill` is the style of an area, its
:attr:`~pyTooling.Cartesian2D.Drawing.Fill.Color`.


.. _STRUCT/Cartesian2D/Font:

Font
====

A :class:`~pyTooling.Cartesian2D.Drawing.Font` has a :attr:`~pyTooling.Cartesian2D.Drawing.Font.Family` and a
:attr:`~pyTooling.Cartesian2D.Drawing.Font.Size` in points. The family is a font name or a generic family, as in CSS -
``"DejaVu Sans Mono"`` or ``"monospace"``; a renderer maps it to its format.

Its style has three independent parts, as in CSS: the font is :attr:`~pyTooling.Cartesian2D.Drawing.Font.Bold` or not,
has :attr:`~pyTooling.Cartesian2D.Drawing.Font.SmallCaps` or not, and its letters have a posture, the
:attr:`~pyTooling.Cartesian2D.Drawing.Font.FontStyle`: a :class:`~pyTooling.Cartesian2D.Drawing.FontStyle` of
``Upright`` (the default), ``Italic`` or ``Slanted``.


.. _STRUCT/Cartesian2D/Drawables:

Drawable Shapes
===============

A drawable shape is a geometry class with a style, and has **the same name**:
:class:`pyTooling.Cartesian2D.Drawing.Rectangle` is a :class:`pyTooling.Cartesian2D.Shapes.Rectangle`, so it is
checked, measured, moved, mirrored and grouped like one. :mod:`~pyTooling.Cartesian2D.Drawing` has a drawable
:class:`~pyTooling.Cartesian2D.Drawing.Polygon`, :class:`~pyTooling.Cartesian2D.Drawing.Triangle`,
:class:`~pyTooling.Cartesian2D.Drawing.RightTriangle`, :class:`~pyTooling.Cartesian2D.Drawing.IsoscelesTriangle`,
:class:`~pyTooling.Cartesian2D.Drawing.EquilateralTriangle`, :class:`~pyTooling.Cartesian2D.Drawing.Trapezium`,
:class:`~pyTooling.Cartesian2D.Drawing.Rectangle`, :class:`~pyTooling.Cartesian2D.Drawing.Square`,
:class:`~pyTooling.Cartesian2D.Drawing.Circle`, :class:`~pyTooling.Cartesian2D.Drawing.Ellipse`,
:class:`~pyTooling.Cartesian2D.Drawing.Path` and :class:`~pyTooling.Cartesian2D.Drawing.Polyline`, and the drawable
segments :class:`~pyTooling.Cartesian2D.Drawing.LineSegment2D`, :class:`~pyTooling.Cartesian2D.Drawing.ArcSegment2D`,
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


.. _STRUCT/Cartesian2D/Text:

Text
====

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

:attr:`~pyTooling.Cartesian2D.Drawing.Text.Content`, :attr:`~pyTooling.Cartesian2D.Drawing.Text.Font`,
:attr:`~pyTooling.Cartesian2D.Drawing.Text.Alignment`, :attr:`~pyTooling.Cartesian2D.Drawing.Text.Anchor` and
:attr:`~pyTooling.Cartesian2D.Drawing.Text.LineHeight` are properties with a setter, like ``Stroke`` and ``Fill``. An
assigned value is checked like the constructor's parameter: ``None`` raises :exc:`ValueError`, a value of another type
:exc:`TypeError`, a line height that isn't positive :exc:`ValueError`. The lines, the line count and the bounding box
follow every assignment.

Top and bottom are those of the :ref:`canvas <STRUCT/Cartesian2D/Canvas2D>` holding the text: with the y-axis pointing
down, the top of a text has its smallest y-coordinate. Without a canvas, the y-axis points up.
:meth:`~pyTooling.Cartesian2D.Groups.Canvas2D.Mirror` therefore keeps a text where it is drawn. Mirroring a text with
``MirrorX``, ``MirrorY`` or ``MirrorAt`` moves its position only: the glyphs aren't mirrored, and its alignment and
anchor stay.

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


.. _STRUCT/Cartesian2D/Render:

Rendering
*********

A renderer draws a :ref:`canvas <STRUCT/Cartesian2D/Canvas2D>`, a :ref:`group <STRUCT/Cartesian2D/Group2D>` or a
single drawable element in a file format. The renderers live in :mod:`pyTooling.Cartesian2D.Render`:

* :class:`~pyTooling.Cartesian2D.Render.SVG.SVGRenderer` writes an SVG image - see
  :ref:`STRUCT/Cartesian2D/Render/SVG`.
* :class:`~pyTooling.Cartesian2D.Render.TikZ.TikZRenderer` writes a TikZ picture for LaTeX - see
  :ref:`STRUCT/Cartesian2D/Render/TikZ`.
* :class:`~pyTooling.Cartesian2D.Render.Matplotlib.MatplotlibRenderer` writes a PNG, PDF or SVG image with
  :term:`matplotlib` - see :ref:`STRUCT/Cartesian2D/Render/Matplotlib`.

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

Every renderer draws a drawing alike:

* **Units** - one unit of the coordinates is one point (1/72 inch) of the drawing, like the size of a font and the
  width of a stroke.
* **The drawn area** (:attr:`~pyTooling.Cartesian2D.Render.Renderer.Extent`) is the canvas'
  :attr:`~pyTooling.Cartesian2D.Groups.Canvas2D.Size`, if it has one, else the decorated bounding box of what is drawn,
  which includes the markers of ports. The ``margin`` is added on each side. A canvas without a size and without
  children has no area and raises :exc:`~pyTooling.Cartesian2D.Groups.EmptyGroupError`.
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
* **An invisible element** - without a stroke and without a fill - is written anyway, so the drawing's structure
  stays.
* **Markers of ports** are drawn at the port's position, after their shape or inside their group after its children.
  The drawn area of a drawing without a canvas size is the decorated bounding box, so it includes them.

A renderer for another format derives from :class:`~pyTooling.Cartesian2D.Render.Renderer`, names the file formats it
writes as a :class:`~pyTooling.Common.StringEnum` of file suffixes in
:attr:`~pyTooling.Cartesian2D.Render.Renderer.FORMATS`, and implements
:meth:`~pyTooling.Cartesian2D.Render.Renderer.Render`, ``_Encode`` and one method per kind of element, like
``_RenderCircle``, and ``_RenderMarker`` for the marker of a port. ``_RenderElement`` chooses the method by the
element's class.


.. _STRUCT/Cartesian2D/Render/SVG:

SVG
===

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
       :class:`~pyTooling.Cartesian2D.Drawing.QuadraticBezierSegment2D`,
       :class:`~pyTooling.Cartesian2D.Drawing.CubicBezierSegment2D`
     - ``<path>`` with one command ``A``, ``Q`` or ``C``
   * - :class:`~pyTooling.Cartesian2D.Drawing.Polygon`, :class:`~pyTooling.Cartesian2D.Drawing.Triangle`,
       :class:`~pyTooling.Cartesian2D.Drawing.RightTriangle`, :class:`~pyTooling.Cartesian2D.Drawing.IsoscelesTriangle`,
       :class:`~pyTooling.Cartesian2D.Drawing.EquilateralTriangle`, :class:`~pyTooling.Cartesian2D.Drawing.Trapezium`,
       :class:`~pyTooling.Cartesian2D.Drawing.Rectangle`, :class:`~pyTooling.Cartesian2D.Drawing.Square`
     - ``<polygon>``
   * - :class:`~pyTooling.Cartesian2D.Drawing.Circle`
     - ``<circle>``
   * - :class:`~pyTooling.Cartesian2D.Drawing.Ellipse`
     - ``<ellipse>``, rotated in the direction of its first axis
   * - :class:`~pyTooling.Cartesian2D.Drawing.Path`, :class:`~pyTooling.Cartesian2D.Drawing.Polyline`
     - ``<path>``, a command per segment, ``Z`` for a closed path
   * - :class:`~pyTooling.Cartesian2D.Drawing.Text`
     - ``<text>``, a ``<tspan>`` per line for a text of several lines
   * - :class:`~pyTooling.Cartesian2D.Groups.Group2D`
     - ``<g>``, moved by ``transform="translate(x,y)"``, a rotated group by ``transform="translate(x,y) rotate(a)"``

The y-axis of SVG points down. On a canvas with the y-axis pointing up, every y-coordinate and the angle of ``rotate``
are negated, so the ``viewBox`` starts at the negated top of the drawn area, and a counterclockwise rotation stays
counterclockwise. A single element inside a group is wrapped in a ``<g>`` moved to its frame's absolute offset and
rotated by its absolute rotation.

A color is written as ``#rrggbb``, a translucent one with ``stroke-opacity`` or ``fill-opacity``.
:class:`~pyTooling.Cartesian2D.Drawing.CurrentColor` is written as ``currentColor``: the image takes the text color of
the page it is embedded in, so it suits light and dark pages. An element without a fill gets ``fill="none"``, as SVG
fills by default. A font's family is written as is, so a generic family like ``monospace`` or a font name both work.
Texts stay text: they can be selected and searched in the image.


.. _STRUCT/Cartesian2D/Render/TikZ:

TikZ
====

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
   * - :class:`~pyTooling.Cartesian2D.Drawing.QuadraticBezierSegment2D`,
       :class:`~pyTooling.Cartesian2D.Drawing.CubicBezierSegment2D`
     - ``\path (x,y) .. controls (x,y) and (x,y) .. (x,y);``
   * - :class:`~pyTooling.Cartesian2D.Drawing.Polygon`, :class:`~pyTooling.Cartesian2D.Drawing.Triangle`,
       :class:`~pyTooling.Cartesian2D.Drawing.RightTriangle`, :class:`~pyTooling.Cartesian2D.Drawing.IsoscelesTriangle`,
       :class:`~pyTooling.Cartesian2D.Drawing.EquilateralTriangle`, :class:`~pyTooling.Cartesian2D.Drawing.Trapezium`,
       :class:`~pyTooling.Cartesian2D.Drawing.Rectangle`, :class:`~pyTooling.Cartesian2D.Drawing.Square`
     - ``\path (x,y) -- ... -- cycle;``
   * - :class:`~pyTooling.Cartesian2D.Drawing.Circle`
     - ``\path (x,y) circle[radius=...];``
   * - :class:`~pyTooling.Cartesian2D.Drawing.Ellipse`
     - ``\path (x,y) ellipse[x radius=..., y radius=..., rotate=...];``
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

A text's font family is mapped to a LaTeX font command by the parameter ``fontFamilies``; by default, the generic
families ``monospace``, ``sans-serif`` and ``serif`` of
:attr:`~pyTooling.Cartesian2D.Render.TikZ.TikZRenderer.FONT_FAMILIES` are mapped to ``\ttfamily``, ``\sffamily`` and
``\rmfamily``. Another family raises :exc:`ValueError`: add it to the mapping. Bold, small caps and the posture add
``\bfseries``, ``\scshape`` and ``\itshape`` or ``\slshape``; the font size and the line height are set with
``\fontsize``. The special characters of LaTeX are escaped. TikZ can't outline the glyphs of a text, so a text with a
stroke raises :exc:`ValueError`.


.. _STRUCT/Cartesian2D/Render/Matplotlib:

Matplotlib
==========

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

A line segment, an arc, a Bezier segment, a path and a polyline become a :class:`~matplotlib.patches.PathPatch`; an
arc is approximated by cubic Bezier curves, as matplotlib does for every arc. A polygon, a circle and an ellipse become
a :class:`~matplotlib.patches.Polygon`, :class:`~matplotlib.patches.Circle` and :class:`~matplotlib.patches.Ellipse`.
Each line of a text is a :class:`~matplotlib.text.Text`, aligned on its baseline; a text's stroke outlines the glyphs
with a path effect. The artists are placed at their absolute positions, so a group isn't kept as a unit: an
:class:`~matplotlib.transforms.Affine2D` transform rotates and moves the coordinates of each element's frame, an
ellipse's angle adds the frame's rotation, and a text's lines are rotated about their anchors.

:class:`~pyTooling.Cartesian2D.Drawing.CurrentColor` is drawn in its
:meth:`~pyTooling.Cartesian2D.Drawing.CurrentColor.ToRGBA` color, black. A font's family is handed to matplotlib, which
resolves a generic family and an installed font name.

.. attention::

   matplotlib doesn't draw small caps: a text with a font with
   :attr:`~pyTooling.Cartesian2D.Drawing.Font.SmallCaps` is drawn in the font's normal letters. In an SVG image of
   matplotlib, texts stay text, but the image is matplotlib's: use the
   :ref:`SVG renderer <STRUCT/Cartesian2D/Render/SVG>` for an SVG image with groups and ``currentColor``.


.. _STRUCT/Cartesian3D:

3D Cartesian
############

The :mod:`pyTooling.Cartesian3D` package is :mod:`pyTooling.Cartesian2D` with a third axis: the same classes, the
same arithmetic, and a ``z`` coordinate throughout. Everything above applies, so this section names only what
differs.

.. seealso::

   :ref:`STRUCT/Cartesian2D`
      |rarr| The 2-dimensional classes this package extends, where the arithmetic is written out.


.. _STRUCT/Cartesian3D/Hierarchy:

Class Hierarchy
***************

The classes of :mod:`pyTooling.Cartesian3D`, :mod:`pyTooling.Cartesian3D.Volumes` and
:mod:`pyTooling.Cartesian3D.Groups` by inheritance. The second column names the mixin-classes a class adds.

.. tree::

   - :class:`~pyTooling.Cartesian3D.Base3D`             | parent and frame
     - :class:`~pyTooling.Cartesian3D.Point3D`
       - :class:`~pyTooling.Cartesian3D.Origin3D`
     - :class:`~pyTooling.Cartesian3D.Element3D`        | + KeyValuePairsMixin
       - :class:`~pyTooling.Cartesian3D.Segment3D`
         - :class:`~pyTooling.Cartesian3D.LineSegment3D`
       - :class:`~pyTooling.Cartesian3D.Groups.Group3D` | + Container3DMixin
   - :class:`~pyTooling.Cartesian3D.BaseVector3D`
     - :class:`~pyTooling.Cartesian3D.Offset3D`
     - :class:`~pyTooling.Cartesian3D.Vector3D`
   - :class:`~pyTooling.Cartesian3D.Size3D`
   - :class:`~pyTooling.Cartesian3D.BoundingBox3D`
   - :class:`~pyTooling.Cartesian3D.Plane3D`
     - :class:`~pyTooling.Cartesian3D.XYPlane3D`
     - :class:`~pyTooling.Cartesian3D.XZPlane3D`
     - :class:`~pyTooling.Cartesian3D.YZPlane3D`
   - :class:`~pyTooling.Cartesian3D.Ray3D`
   - :class:`~pyTooling.Cartesian3D.Volumes.Volume`
     - :class:`~pyTooling.Cartesian3D.Volumes.Cuboid`
       - :class:`~pyTooling.Cartesian3D.Volumes.Cube`


.. _STRUCT/Cartesian3D/Classes:

Basic Classes
*************


.. _STRUCT/Cartesian3D/Base3D:

Base3D
======

:class:`~pyTooling.Cartesian3D.Base3D` is the abstract base-class of everything having a parent and coordinates relative
to a frame: points, segments and groups - see :ref:`STRUCT/Cartesian3D/Hierarchy`. It holds
:attr:`~pyTooling.Cartesian3D.Base3D.Parent` and returns :attr:`~pyTooling.Cartesian3D.Base3D.Frame`, like
:class:`~pyTooling.Cartesian2D.Base2D`.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Base2D`
      |rarr| Its counterpart, the 2-dimensional base-class.


.. _STRUCT/Cartesian3D/Point3D:

Point3D
=======

A :class:`~pyTooling.Cartesian3D.Point3D` has :attr:`~pyTooling.Cartesian3D.Point3D.X`,
:attr:`~pyTooling.Cartesian3D.Point3D.Y` and :attr:`~pyTooling.Cartesian3D.Point3D.Z`, and the same arithmetic against
a :class:`~pyTooling.Cartesian3D.Vector3D` or an :class:`~pyTooling.Cartesian3D.Offset3D`. A plain 3-tuple is accepted
wherever an offset is.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Point2D`
      |rarr| Its counterpart, the 2-dimensional point.


.. _STRUCT/Cartesian3D/Origin3D:

Origin3D
========

:class:`~pyTooling.Cartesian3D.Origin3D` is a :class:`~pyTooling.Cartesian3D.Point3D` fixed at ``(0, 0, 0)``.

.. seealso::

   :ref:`STRUCT/Cartesian3D/Point3D`
      |rarr| Its base-class, the point with a ``z`` coordinate.
   :ref:`STRUCT/Cartesian2D/Origin2D`
      |rarr| Its counterpart, the 2-dimensional origin.


.. _STRUCT/Cartesian3D/Offset3D:

Offset3D
========

:class:`~pyTooling.Cartesian3D.Offset3D` holds :attr:`~pyTooling.Cartesian3D.Offset3D.XOffset`,
:attr:`~pyTooling.Cartesian3D.Offset3D.YOffset` and :attr:`~pyTooling.Cartesian3D.Offset3D.ZOffset`, and negates, adds,
subtracts and compares as its 2D counterpart does.

The vector operations of :class:`~pyTooling.Cartesian3D.BaseVector3D` are the same too, except for the
:term:`cross product <Cross Product>`: :meth:`~pyTooling.Cartesian3D.BaseVector3D.VectorProduct` returns a new vector
of the left operand's class, perpendicular to both vectors. The vectors and their cross product form a right-handed
system, and the cross product of parallel vectors is a zero vector.

.. code-block:: Python

   from pyTooling.Cartesian3D import Offset3D

   xAxis = Offset3D(1, 0, 0)
   yAxis = Offset3D(0, 1, 0)

   xAxis.VectorProduct(yAxis)                 # Offset3D(0, 0, 1)
   yAxis.VectorProduct(xAxis)                 # Offset3D(0, 0, -1)
   Offset3D(2, 3, 6).Length                   # 7.0
   Offset3D(2, 3, 6).ScalarProduct(xAxis)     # 2

.. seealso::

   :ref:`STRUCT/Cartesian3D/Vector3D`
      |rarr| Its sibling, the immutable vector.
   :ref:`STRUCT/Cartesian2D/Offset2D`
      |rarr| Its counterpart, the 2-dimensional offset.


.. _STRUCT/Cartesian3D/Vector3D:

Vector3D
========

A :class:`~pyTooling.Cartesian3D.Vector3D` is the immutable, hashable sibling of
:class:`~pyTooling.Cartesian3D.Offset3D`, as :ref:`Vector2D <STRUCT/Cartesian2D/Vector2D>` is in 2D. Both derive from
the abstract :class:`~pyTooling.Cartesian3D.BaseVector3D`, and an operator returns a vector of its left operand's
class.

.. rubric:: Inheritance diagram:

.. inheritance-diagram:: pyTooling.Cartesian3D.Vector3D pyTooling.Cartesian3D.Offset3D
   :parts: 1

.. code-block:: Python

   from pyTooling.Cartesian3D import Vector3D, Offset3D

   xAxis = Vector3D(1, 0, 0)

   xAxis.VectorProduct(Offset3D(0, 1, 0))     # Vector3D(0, 0, 1)
   Offset3D(0, 1, 0).VectorProduct(xAxis)     # Offset3D(0, 0, -1)
   {xAxis: "east"}[Vector3D(1.0, 0.0, 0.0)]   # 'east'

.. seealso::

   :ref:`STRUCT/Cartesian3D/Offset3D`
      |rarr| Its sibling, the mutable offset.
   :ref:`STRUCT/Cartesian2D/Vector2D`
      |rarr| Its counterpart, the 2-dimensional vector.


.. _STRUCT/Cartesian3D/Size3D:

Size3D
======

:class:`~pyTooling.Cartesian3D.Size3D` is :attr:`~pyTooling.Cartesian3D.Size3D.Width`,
:attr:`~pyTooling.Cartesian3D.Size3D.Height` and :attr:`~pyTooling.Cartesian3D.Size3D.Depth`.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Size2D`
      |rarr| Its counterpart, the 2-dimensional size.


.. _STRUCT/Cartesian3D/BoundingBox3D:

BoundingBox3D
=============

A :class:`~pyTooling.Cartesian3D.BoundingBox3D` is the smallest **axis-aligned cuboid** enclosing something: the
read-only properties :attr:`~pyTooling.Cartesian3D.BoundingBox3D.MinX` to
:attr:`~pyTooling.Cartesian3D.BoundingBox3D.MaxZ`, and from them :attr:`~pyTooling.Cartesian3D.BoundingBox3D.Width`,
:attr:`~pyTooling.Cartesian3D.BoundingBox3D.Height`, :attr:`~pyTooling.Cartesian3D.BoundingBox3D.Depth` and
:attr:`~pyTooling.Cartesian3D.BoundingBox3D.Center`. Its constructor takes the smallest coordinates first, then the
largest: ``BoundingBox3D(minX, minY, minZ, maxX, maxY, maxZ)``.

It unites (also with ``|``, ``|=`` and :meth:`~pyTooling.Cartesian3D.BoundingBox3D.FromBoxes`), overlaps, contains
points, shifts by an :class:`~pyTooling.Cartesian3D.Offset3D`, compares and copies as its 2D counterpart does.
:meth:`~pyTooling.Cartesian3D.BoundingBox3D.HasOverlap` compares the inner volumes, so boxes touching at a face, an edge
or a corner don't overlap. There is no conversion to a volume yet.

.. code-block:: Python

   from pyTooling.Cartesian3D import Point3D, LineSegment3D

   line = LineSegment3D(Point3D(4, 1, -2), Point3D(-1, 3, 5))

   line.BoundingBox                      # BoundingBox3D(-1, 1, -2, 4, 3, 5)
   Point3D(0, 2, 0) in line.BoundingBox  # True

.. seealso::

   :ref:`STRUCT/Cartesian2D/BoundingBox2D`
      |rarr| Its counterpart, the 2-dimensional bounding box.


.. _STRUCT/Cartesian3D/Plane3D:

Plane3D
=======

A :class:`~pyTooling.Cartesian3D.Plane3D` is a plane, infinite in all directions within it. Like a
:ref:`2D line <STRUCT/Cartesian2D/Line2D>`, it is stored in **Hesse normal form**: a
:attr:`~pyTooling.Cartesian3D.Plane3D.Normal` ``(nx, ny, nz)`` of length 1, whose first non-zero component is
positive, and the signed :attr:`~pyTooling.Cartesian3D.Plane3D.Distance` ``d`` from the origin; the plane is all points
``(x, y, z)`` with ``nx * x + ny * y + nz * z = d``. ``Plane3D(normal, distance)`` normalizes the normal and scales the
distance the same way as ``Line2D(normal, distance)``, and stores the normal as a
:class:`~pyTooling.Cartesian3D.Vector3D`.

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Classmethod
     - Plane
   * - :meth:`FromPoints(first, second, third) <pyTooling.Cartesian3D.Plane3D.FromPoints>`
     - Through three points; the normal is the cross product of the offsets from the first point to the others. Three
       points on one line raise :exc:`ValueError`.
   * - :meth:`FromPointAndSpanningVectors(point, firstSpanningVector, secondSpanningVector)
       <pyTooling.Cartesian3D.Plane3D.FromPointAndSpanningVectors>`
     - Through a point, spanned by two vectors: the plane
       ``point + s * firstSpanningVector + t * secondSpanningVector``. Parallel spanning vectors raise
       :exc:`ValueError`.
   * - :meth:`FromPointAndNormal(point, normal) <pyTooling.Cartesian3D.Plane3D.FromPointAndNormal>`
     - Through a point, perpendicular to a normal; a zero normal raises :exc:`ValueError`.

:meth:`~pyTooling.Cartesian3D.Plane3D.SignedDistance`, :meth:`~pyTooling.Cartesian3D.Plane3D.Project`,
:meth:`~pyTooling.Cartesian3D.Plane3D.Intersects` and :meth:`~pyTooling.Cartesian3D.Plane3D.Intersection` (with a
:ref:`Ray3D <STRUCT/Cartesian3D/Ray3D>`) work as for a line, in absolute coordinates.

.. code-block:: Python

   from pyTooling.Cartesian3D import Point3D, Offset3D, Plane3D, Ray3D

   plane = Plane3D.FromPointAndSpanningVectors(Point3D(0, 0, 2), Offset3D(1, 0, 0), Offset3D(0, 3, -4))

   str(plane)                                         # '0.0 * x + 0.8 * y + 0.6 * z = 1.2'
   plane.SignedDistance(Point3D(0, 0, 0))             # -1.2
   plane.Project(Point3D(0, 0, 0))                    # (0.0, 0.96, 0.72)
   plane.Intersection(Ray3D(Point3D(0, 0, 0), Offset3D(0, 0, 1)))   # (0.0, 0.0, 2.0)

Three planes are derived classes with a fixed normal, each named after the coordinate plane it is parallel to; they
keep their coordinate as given:

* :class:`~pyTooling.Cartesian3D.YZPlane3D` - the plane ``x = c``, normal ``(1, 0, 0)``; all its points have the same
  :attr:`~pyTooling.Cartesian3D.YZPlane3D.X`;
* :class:`~pyTooling.Cartesian3D.XZPlane3D` - the plane ``y = c``, normal ``(0, 1, 0)``, with
  :attr:`~pyTooling.Cartesian3D.XZPlane3D.Y`;
* :class:`~pyTooling.Cartesian3D.XYPlane3D` - the plane ``z = c``, normal ``(0, 0, 1)``, with
  :attr:`~pyTooling.Cartesian3D.XYPlane3D.Z`.

Called on one of them, the classmethods ``FromPoints``, ``FromPointAndSpanningVectors`` and ``FromPointAndNormal``
return that class and keep the coordinate as given; input that doesn't fit the plane raises :exc:`ValueError`:
``YZPlane3D.FromPointAndNormal(Point3D(5, 1, 2), Vector3D(-1, 0, 0))`` is ``YZPlane3D(5)``.

Like the 2D line, a plane is a value in absolute coordinates, compared geometrically and hashable:
:meth:`~pyTooling.Cartesian3D.Element3D.MirrorAt` mirrors an element of any group at any plane - a plane parallel to a
coordinate plane flips one coordinate exactly, an oblique plane ``nx * x + ny * y + nz * z = d`` moves every absolute
point by ``-2 * (nx * x + ny * y + nz * z - d)`` times the normal. ``FromElement`` creates the plane through a face or
the center of an element's absolute bounding box, named by an :class:`~pyTooling.Cartesian3D.Alignment3D` of the
plane's axis.

.. code-block:: Python

   from pyTooling.Cartesian3D        import Point3D, Offset3D, Alignment3D, XYPlane3D, LineSegment3D
   from pyTooling.Cartesian3D.Groups import Group3D

   rod =   LineSegment3D(Point3D(0, 0, 0), Point3D(0, 0, 2))
   part =  Group3D(Offset3D(10, 0, 1), (rod, ))
   floor = XYPlane3D(0)

   str(floor)                         # 'z = 0'
   rod.MirrorAt(floor)                # rod.End is (0, 0, -4), relative to part
   rod.End.Absolute                   # (10, 0, -3)

   XYPlane3D.FromElement(rod, Alignment3D.MinZ)   # XYPlane3D(-3)

.. seealso::

   :ref:`STRUCT/Cartesian2D/Line2D`
      |rarr| Its counterpart, the line in Hesse normal form.


.. _STRUCT/Cartesian3D/Ray3D:

Ray3D
=====

A :class:`~pyTooling.Cartesian3D.Ray3D` is the 3D counterpart of a :ref:`Ray2D <STRUCT/Cartesian2D/Ray2D>`: a
half-line from a start point (:attr:`~pyTooling.Cartesian3D.Ray3D.Start`) in a direction
(:attr:`~pyTooling.Cartesian3D.Ray3D.Direction`, a :class:`~pyTooling.Cartesian3D.Vector3D`), a value in absolute
coordinates. :meth:`~pyTooling.Cartesian3D.Ray3D.PointAt` returns the point at a distance from the start point. Two
rays are equal, if they start at the same point and their directions point the same way: all three components of the
cross product are zero and the dot product is positive.

.. code-block:: Python

   from pyTooling.Cartesian3D import Point3D, Offset3D, Ray3D

   ray = Ray3D(Point3D(1, 2, 3), Offset3D(0, 3, 4))

   str(ray)                           # '(1, 2, 3) + t * (0, 3, 4), t >= 0'
   ray.PointAt(5)                     # (1.0, 5.0, 7.0)


.. _STRUCT/Cartesian3D/Segment3D:

Segment3D
=========

:class:`~pyTooling.Cartesian3D.Segment3D` is a :attr:`~pyTooling.Cartesian3D.Segment3D.Start` and an
:attr:`~pyTooling.Cartesian3D.Segment3D.End` point, copied on construction unless ``copyPoints=False``. Either way,
the segment owns its points; an assigned start or end point is referenced and owned too.
It is abstract: a straight segment is a :class:`~pyTooling.Cartesian3D.LineSegment3D`.

:attr:`~pyTooling.Cartesian3D.Segment3D.BoundingBox` encloses both points, and
:meth:`~pyTooling.Cartesian3D.Segment3D.Move` shifts both by an :class:`~pyTooling.Cartesian3D.Offset3D`, in place.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Segment2D`
      |rarr| Its counterpart, the 2-dimensional segment.


.. _STRUCT/Cartesian3D/LineSegment3D:

LineSegment3D
=============

:class:`~pyTooling.Cartesian3D.LineSegment3D` adds the measurements - length in three dimensions, the angle to
another line segment, and conversion to an offset or a vector.

.. seealso::

   :ref:`STRUCT/Cartesian3D/Segment3D`
      |rarr| Its base-class, the segment between two 3D points.
   :ref:`STRUCT/Cartesian2D/LineSegment2D`
      |rarr| Its counterpart, the 2-dimensional line segment.


.. _STRUCT/Cartesian3D/Ownership:

Ownership and Frames
====================

Points belong to segments as in 2D: a segment owns its two points, a point owned by another segment raises
:exc:`~pyTooling.Cartesian2D.AlreadyOwnedError`, and the same point object given twice raises
:exc:`~pyTooling.Cartesian2D.DuplicatePointError`. ``Point3D(x, y, z, parent=segment)`` sets the owner without
registering the point.

Points, segments and groups derive from the abstract :class:`~pyTooling.Cartesian3D.Base3D`, which holds the parent
and returns the :attr:`~pyTooling.Cartesian3D.Base3D.Frame`; segments and groups also from
:class:`~pyTooling.Cartesian3D.Element3D`.
Subtracting points or measuring the angle between line segments of different frames raises
:exc:`~pyTooling.Cartesian2D.NotInSameFrameError`. The errors are the classes of :mod:`pyTooling.Cartesian2D`.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Ownership`
      |rarr| Its counterpart, where ownership and frames are explained.


.. _STRUCT/Cartesian3D/Volumes:

Volumes
*******

.. attention::

   The volumes in :mod:`pyTooling.Cartesian3D.Volumes` are **declared but not implemented**. All three classes are
   empty: no corners, no constructor, no validation. They are not the 3D counterpart of the 2D shapes yet, and are
   listed here because they exist and can be subclassed, not because they can be used.


.. _STRUCT/Cartesian3D/Volume:

Volume
======

:class:`~pyTooling.Cartesian3D.Volumes.Volume` is the empty base-class of every 3D volume, matching
:class:`~pyTooling.Cartesian2D.Shapes.Shape`.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Shape`
      |rarr| Its counterpart, the base-class of the 2-dimensional shapes.


.. _STRUCT/Cartesian3D/Cuboid:

Cuboid
======

:class:`~pyTooling.Cartesian3D.Volumes.Cuboid` is intended as a volume bounded by six rectangles - the counterpart
of :class:`~pyTooling.Cartesian2D.Shapes.Rectangle`.

.. seealso::

   :ref:`STRUCT/Cartesian3D/Volume`
      |rarr| Its base-class, the base-class of the 3-dimensional volumes.
   :ref:`STRUCT/Cartesian2D/Rectangle`
      |rarr| Its counterpart, the trapezium with four right angles.


.. _STRUCT/Cartesian3D/Cube:

Cube
====

:class:`~pyTooling.Cartesian3D.Volumes.Cube` is intended as a cuboid of six equally sized squares - the counterpart
of :class:`~pyTooling.Cartesian2D.Shapes.Square`.

.. seealso::

   :ref:`STRUCT/Cartesian3D/Cuboid`
      |rarr| Its base-class, the volume a rectangle corresponds to.
   :ref:`STRUCT/Cartesian2D/Square`
      |rarr| Its counterpart, the rectangle with four equal sides.


.. _STRUCT/Cartesian3D/Groups:

Groups
******

The groups live in :mod:`pyTooling.Cartesian3D.Groups` and work as in 2D: a group places segments and other groups at
an offset, and the coordinates of its children are relative to the group. There is no 3D canvas yet, so a group
without a parent is the root of a drawing, relative to the origin.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Groups`
      |rarr| Its counterpart, the 2D groups and the canvas.


.. _STRUCT/Cartesian3D/Element3D:

Element3D
=========

:class:`~pyTooling.Cartesian3D.Element3D` is the abstract base-class of everything a group can hold: segments and
groups. An element belongs to at most one group, its :attr:`~pyTooling.Cartesian3D.Element3D.Parent`, and offers:

* :attr:`~pyTooling.Cartesian3D.Element3D.BoundingBox` in its frame and
  :attr:`~pyTooling.Cartesian3D.Element3D.AbsoluteBoundingBox` relative to the origin;
* :meth:`~pyTooling.Cartesian3D.Element3D.Move`, shifting it in its frame;
* :meth:`~pyTooling.Cartesian3D.Element3D.MirrorX`, :meth:`~pyTooling.Cartesian3D.Element3D.MirrorY` and
  :meth:`~pyTooling.Cartesian3D.Element3D.MirrorZ`, mirroring it at a plane parallel to the yz-, xz- or xy-plane (the
  x-, y- or z-coordinates flip), through an edge or the center of its bounding box, named by an
  :class:`~pyTooling.Cartesian3D.Alignment3D` and optionally shifted by an offset;
* :meth:`~pyTooling.Cartesian3D.Element3D.MirrorAt`, mirroring it at an
  :ref:`plane <STRUCT/Cartesian3D/Plane3D>` in absolute coordinates, which several elements can share;
* :meth:`~pyTooling.Cartesian3D.Element3D.MoveTo`, moving it into another group - by default keeping its absolute
  position, so its local coordinates change;
* :meth:`~pyTooling.Cartesian3D.Element3D.AlignTo`, moving it so an edge or the center of its bounding box aligns
  with another element's - see :class:`~pyTooling.Cartesian3D.Alignment3D`. Both elements may be in different groups.

Assigning :attr:`~pyTooling.Cartesian3D.Element3D.Parent` moves an element into a group too, but keeps its local
coordinates. A group can't become its own descendant: that raises :exc:`~pyTooling.Cartesian2D.GroupCycleError`.
Every segment and group takes a keyword-only parameter ``parent``: a group given there registers the new element, as
:meth:`~pyTooling.Cartesian3D.Groups.Group3D.AddChild` does.

An element carries an optional :attr:`~pyTooling.Cartesian3D.Element3D.Value` and arbitrary key-value-pairs
(:class:`~pyTooling.DataModel.KeyValuePairsMixin`), given by the keyword-only parameters ``value`` and
``keyValuePairs``, as in 2D. ``Copy()`` and :func:`copy.copy` keep the value (the same object) and copy the
key-value-pairs shallowly; :func:`copy.deepcopy` copies both deeply. Points carry neither. A copy isn't in the group of
the original.

.. code-block:: Python

   from pyTooling.Cartesian3D import Point3D, LineSegment3D

   wire = LineSegment3D(Point3D(0, 0, 0), Point3D(4, 0, 2), value="clock", keyValuePairs={"layer": 1})

   wire["shielded"] = True

   wire.Value                         # 'clock'
   len(wire)                          # 2
   wire.Copy()["layer"]               # 1

.. seealso::

   :ref:`STRUCT/Cartesian2D/Element2D`
      |rarr| Its counterpart, the 2-dimensional element.


.. _STRUCT/Cartesian3D/Group3D:

Group3D
=======

A :class:`~pyTooling.Cartesian3D.Groups.Group3D` has an :attr:`~pyTooling.Cartesian3D.Groups.Group3D.Offset` and
:attr:`~pyTooling.Cartesian3D.Groups.Group3D.Children`. Moving a group changes its offset only - the coordinates of its
children stay as they are.

.. code-block:: Python

   from pyTooling.Cartesian3D        import Point3D, Offset3D, LineSegment3D
   from pyTooling.Cartesian3D.Groups import Group3D

   rod =      LineSegment3D(Point3D(0, 0, 0), Point3D(0, 0, 2))
   part =     Group3D(Offset3D(10, 0, 0), (rod, ))
   assembly = Group3D(Offset3D(0, 5, 1), (part, ))

   rod.End                            # (0, 0, 2), relative to part
   rod.End.Absolute                   # (10, 5, 3)
   assembly.BoundingBox               # BoundingBox3D(10, 5, 1, 10, 5, 3)
   assembly.Move(Offset3D(100, 0, 0)) # rod.End is still (0, 0, 2)

Children are given to the constructor or added by :meth:`~pyTooling.Cartesian3D.Groups.Group3D.AddChild`, and removed
by :meth:`~pyTooling.Cartesian3D.Groups.Group3D.RemoveChild`; a child of another group raises
:exc:`~pyTooling.Cartesian2D.AlreadyOwnedError` - use :meth:`~pyTooling.Cartesian3D.Element3D.MoveTo` to move it -,
removing an element of another group :exc:`~pyTooling.Cartesian2D.NotOwnedError`. A group without children has no
bounding box and raises :exc:`~pyTooling.Cartesian2D.Groups.EmptyGroupError`.
:meth:`~pyTooling.Cartesian3D.Groups.Group3D.DistributeX`, :meth:`~pyTooling.Cartesian3D.Groups.Group3D.DistributeY`
and :meth:`~pyTooling.Cartesian3D.Groups.Group3D.DistributeZ` move the children along that axis, so the gaps between
them are equal. Subtracting points of different groups raises
:exc:`~pyTooling.Cartesian2D.NotInSameFrameError`; subtract their absolute positions instead. ``Copy()`` and
:func:`copy.copy` copy a group with a copy of each child, :func:`copy.deepcopy` with deep copies of its children; the
copy has no parent.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Group2D`
      |rarr| Its counterpart, the 2-dimensional group.
