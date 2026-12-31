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
* **Angles as values** - an :class:`~pyTooling.Cartesian2D.Angle` is created from degrees or radians and read
  in both units; quarter turns stay exact, computed angles compare with a tolerance, and an angle can't be mistaken
  for a number.
* **Curved segments** - a circular :class:`~pyTooling.Cartesian2D.ArcSegment2D` around a center, reporting its
  radius, angles and length, an :class:`~pyTooling.Cartesian2D.EllipticalArcSegment2D` on a tilted ellipse, and
  quadratic and cubic Bezier curves, with exact bounding boxes.
* **Paths** - a :class:`~pyTooling.Cartesian2D.Shapes.Path` chains line segments, arcs and Bezier curves, open or
  closed, like SVG's ``<path>``; a :class:`~pyTooling.Cartesian2D.Shapes.Polyline` is a path of line segments, built
  from points. Paths, polylines and polygons convert into each other, where no approximation is needed.
* **Corner forms** - an :class:`~pyTooling.Cartesian2D.ArcCorner`, a :class:`~pyTooling.Cartesian2D.BezierCorner` or a
  :class:`~pyTooling.Cartesian2D.ChamferCorner` per corner cuts the corners of a polyline or a polygon into a path
  (:meth:`~pyTooling.Cartesian2D.Shapes.Polyline.CutCorners`), and a
  :class:`~pyTooling.Cartesian2D.Shapes.CorneredPolygon` keeps them, like the rounded boxes of a state chart.
* **Shapes placed by their corners**, so a shape is positioned by the points it is built from - a circle by its
  center.
* Shapes validated on construction: a :class:`~pyTooling.Cartesian2D.Shapes.Polygon` with any number of corners, the
  three-cornered :class:`~pyTooling.Cartesian2D.Shapes.Triangle` narrowed down to a right, isosceles or equilateral
  triangle, the four-cornered :class:`~pyTooling.Cartesian2D.Shapes.Trapezium` narrowed down to a
  :class:`~pyTooling.Cartesian2D.Shapes.Parallelogram`, :class:`~pyTooling.Cartesian2D.Shapes.Rhombus` or
  :class:`~pyTooling.Cartesian2D.Shapes.Square`, a :class:`~pyTooling.Cartesian2D.Shapes.Kite`, a
  :class:`~pyTooling.Cartesian2D.Shapes.RegularPolygon` with any number of corners, a
  :class:`~pyTooling.Cartesian2D.Shapes.Circle`, an :class:`~pyTooling.Cartesian2D.Shapes.Ellipse` along any direction,
  a :class:`~pyTooling.Cartesian2D.Shapes.CircularSector` (pie slice) between two angles, a
  :class:`~pyTooling.Cartesian2D.Shapes.CircularSegment` between a chord and its arc, an
  :class:`~pyTooling.Cartesian2D.Shapes.Annulus` (ring) with a hole, an
  :class:`~pyTooling.Cartesian2D.Shapes.AnnularSector`, a ring with an opening, and an
  :class:`~pyTooling.Cartesian2D.Shapes.EllipticalSector` and :class:`~pyTooling.Cartesian2D.Shapes.EllipticalSegment`.
* **Closed shapes measured** - every :class:`~pyTooling.Cartesian2D.Shapes.Geometry2D`, like a polygon or a circle,
  reports the area it encloses and its perimeter, an ellipse an approximate one; a circle its diameter too.
* **Derived elements** - segments, circles and points computed from a shape, like a triangle's altitudes or a polygon's
  centroid, are created on the first access and kept; they move, mirror and rotate with the shape, until they are
  changed on their own.
* **Bounding boxes** - every shape and segment reports the smallest axis-aligned
  :class:`~pyTooling.Cartesian2D.BoundingBox2D` enclosing it, and bounding boxes unite, intersect and contain points.
* **Shapes and segments moved as a whole** - ``Move(offset)`` shifts all their points in place, ``Rotate(angle)`` turns
  them about a point, exactly for multiples of 90 degrees. ``Move``, ``Rotate`` and the ``Mirror`` methods return the
  element, so calls chain: ``square.Copy().MirrorX().Move(offset)``.
* **Ports** - a :class:`~pyTooling.Cartesian2D.Shapes.Port` is a named point of a shape or group, where a line starts
  or ends, with an optional direction and a marker drawn at its position. It moves and mirrors with its shape or group,
  so shapes composed in a group expose their connection points at the group.
* **Labels** - a label attaches a text to a shape or group, inside or outside its bounding box or at its reference
  point (:class:`~pyTooling.Cartesian2D.Shapes.AreaLabel`), or on or beside a shape's outline - at a fraction of the
  whole outline, of one segment, or at a bend (:class:`~pyTooling.Cartesian2D.Shapes.PathLabel`). Labels have an ID,
  like ports; they move with their shape or group, turn with it, and every renderer draws them.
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

.. class-tree:: pyTooling.Cartesian2D.Base2D
   :descendants: 3
   :modules:     pyTooling.Cartesian2D
                 pyTooling.Cartesian2D.Shapes
                 pyTooling.Cartesian2D.Groups
   :roots:       pyTooling.Cartesian2D.BaseVector2D
                 pyTooling.Cartesian2D.Size2D
                 pyTooling.Cartesian2D.BoundingBox2D
                 pyTooling.Cartesian2D.Line2D
                 pyTooling.Cartesian2D.Ray2D
   :mixins:

:class:`~pyTooling.Cartesian2D.Base2D` is the abstract base-class of everything having a parent and coordinates relative
to a frame: points, labels, ports, segments, shapes, groups and the canvas. It holds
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

.. class-tree:: pyTooling.Cartesian2D.Point2D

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

.. pytooling:canvas::
   :caption: A point plus an offset is a point, a point minus a point is an offset.

   from DrawingStyles import DASHED_LINE, INK

   start = Point2D(0, 0)
   moved = start + Offset2D(140, 40)
   LineSegment2D(start, moved, stroke=DASHED_LINE, parent=canvas)

   direction = (moved - start).Normalized()
   side =      Offset2D(-direction.YOffset, direction.XOffset)
   Triangle(moved, moved - direction * 9 + side * 3, moved - direction * 9 - side * 3, fill=INK, parent=canvas)

   for point in (start, moved):
     Circle(point, 2.5, fill=INK, parent=canvas)

   Text(Point2D(-6, -4), "start", alignment=TextAlignment.Right, fill=INK, parent=canvas)
   Text(Point2D(146, 36), "moved", fill=INK, parent=canvas)
   Text(Point2D(68, 26), "offset", alignment=TextAlignment.Center, rotation=15.9, fill=INK, parent=canvas)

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

An origin can't be copied or moved: ``Copy()``, :func:`copy.copy`, :func:`copy.deepcopy`, assigning ``X`` or ``Y``, and
the operators ``+=`` and ``-=`` raise :exc:`~pyTooling.Exceptions.InvalidOperationError` (a :exc:`RuntimeError`). The
operators ``+`` and ``-`` return a new point.

A segment, shape or text owns and moves its points, so it doesn't take an origin: use ``Point2D(0, 0)`` instead.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Point2D`
      |rarr| Its base-class, the 2-dimensional point.
   :ref:`STRUCT/Cartesian3D/Origin3D`
      |rarr| Its counterpart, the origin with a ``z`` coordinate.


.. _STRUCT/Cartesian2D/DerivedPoint2D:

DerivedPoint2D
==============

A :class:`~pyTooling.Cartesian2D.DerivedPoint2D` is a :class:`~pyTooling.Cartesian2D.Point2D` computed and kept by a
shape, like a polygon's :attr:`~pyTooling.Cartesian2D.Shapes.Polygon.Centroid` - a
:ref:`derived element <STRUCT/Cartesian2D/DerivedElements>`. It references the shape as its
:attr:`~pyTooling.Cartesian2D.DerivedPoint2D.DerivedFrom`, and it moves, mirrors and rotates with the shape. Only a
derived point carries this reference, every other point stays as small as before.

Changed on its own, it disconnects from the shape: assigning :attr:`~pyTooling.Cartesian2D.DerivedPoint2D.X` or
:attr:`~pyTooling.Cartesian2D.DerivedPoint2D.Y`, ``+=`` and ``-=``, and becoming owned - a corner of a shape, the
center of a circle or the end point of a segment, given with ``copyPoints=False``. Its source becomes ``None``, it stays
where it is, and the shape creates a new point on the next access. Arithmetic like ``point + offset`` and
:meth:`~pyTooling.Cartesian2D.DerivedPoint2D.Copy` return a plain :class:`~pyTooling.Cartesian2D.Point2D`.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D, Offset2D
   from pyTooling.Cartesian2D.Shapes import Polygon

   plate =    Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2)))
   centroid = plate.Centroid          # DerivedPoint2D(2.0, 1.0)

   plate.Move(Offset2D(1, 0))         # centroid is (3.0, 1.0), plate.Centroid is centroid
   centroid += Offset2D(0, 1)         # centroid.DerivedFrom is None, plate.Centroid is a new point

.. seealso::

   :ref:`STRUCT/Cartesian2D/Point2D`
      |rarr| Its base-class, the 2-dimensional point.
   :ref:`STRUCT/Cartesian2D/DerivedElements`
      |rarr| The segments, circles and points a shape derives.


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


.. _STRUCT/Cartesian2D/Angle:

Angle
=====

An :class:`~pyTooling.Cartesian2D.Angle` is an **immutable angle**, a value like a rotation or the sweep of an arc. It
is created from degrees by :pycode:`Angle(degrees=90)` or :meth:`~pyTooling.Cartesian2D.Angle.FromDegrees`, or from
radians by :pycode:`Angle(radians=pi / 2)` or :meth:`~pyTooling.Cartesian2D.Angle.FromRadians` - exactly one of both
keyword parameters is given -, and read in either unit by :attr:`~pyTooling.Cartesian2D.Angle.Degrees` and
:attr:`~pyTooling.Cartesian2D.Angle.Radians`, so the unit is named wherever an angle is created or read.

An angle is stored in degrees: a multiple of 90 degrees stays exact, also when created from radians like
``pi / 2``, and :attr:`~pyTooling.Cartesian2D.Angle.Sine` and :attr:`~pyTooling.Cartesian2D.Angle.Cosine` of a
quarter turn are exact integers, as :func:`~pyTooling.Cartesian2D.toSineAndCosine` computes them.

An angle isn't a number: :func:`math.sin`, :class:`float` and :class:`int` raise :exc:`TypeError`. Angles add and
subtract, scale by a number and divide by a number; an angle divided by an angle is their ratio as a number. Angles
compare with angles only, exactly by their degrees, so 360 degrees aren't equal to 0 degrees;
:meth:`~pyTooling.Cartesian2D.Angle.Normalized` maps an angle into one turn, from 0 up to 360 degrees. An angle is
hashable, so it can be a dictionary key or a set member. :pycode:`str(angle)` writes the degrees followed directly by
the degree sign (U+00B0).

A computed angle carries rounding errors - :pycode:`Angle(degrees=0.1) * 3` isn't equal to
:pycode:`Angle(degrees=0.3)`. :meth:`~pyTooling.Cartesian2D.Angle.IsClose` compares two angles with a relative and an
absolute tolerance (both ``1e-9`` by default), by :func:`math.isclose` on the degrees. :pycode:`bool(angle)` uses
this tolerance too: an angle within ``1e-9`` degrees of 0 degrees is ``False``, so a rotation followed by its inverse
leaves an angle, which is ``False`` - although ``==`` doesn't find it equal to :pycode:`Angle(degrees=0)`.

.. code-block:: Python

   from math                  import pi
   from pyTooling.Cartesian2D import Angle

   right =  Angle(degrees=90)
   thirty = Angle(degrees=30)

   right.Radians                       # 1.5707963267948966
   right.Sine, right.Cosine            # (1, 0)
   right == Angle(radians=pi / 2)      # True
   thirty * 3 == right                 # True
   right - thirty                      # Angle(degrees=60)
   right / thirty                      # 3.0
   (-right).Normalized()               # Angle(degrees=270)
   str(right) == "90°"                 # True

   rest = Angle(degrees=0.1) * 3 - Angle(degrees=0.3)
   rest == Angle(degrees=0)            # False
   rest.IsClose(Angle(degrees=0))      # True
   bool(rest)                          # False

.. note::

   The existing angle parameters and properties are still numbers: rotations in degrees, the angles of an
   :class:`~pyTooling.Cartesian2D.ArcSegment2D` and :meth:`LineSegment2D.AngleTo()
   <pyTooling.Cartesian2D.LineSegment2D.AngleTo>` in radians. They change to an angle in v11.0.0.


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

.. pytooling:canvas::
   :caption: The bounding boxes of the triangle and the circle of the example, and their union (orange).

   from DrawingStyles import ACCENT, AREA, DASHED_LINE, LINE

   triangle = Triangle(Point2D(0, 0), Point2D(80, 0), Point2D(40, 60), stroke=LINE, fill=AREA, parent=canvas)
   bubble =   Circle(Point2D(100, 20), 20, stroke=LINE, fill=AREA, parent=canvas)

   union = triangle.BoundingBox.Union(bubble.BoundingBox)
   Rectangle(*union.ToRectangle().Points, stroke=Stroke(1, ACCENT, LineStyle.Dashed), parent=canvas)
   for box in (triangle.BoundingBox, bubble.BoundingBox):
     Rectangle(*box.ToRectangle().Points, stroke=DASHED_LINE, parent=canvas)

Like an offset, a bounding box compares with ``==`` and ``!=``, and ``Copy()``, :func:`copy.copy` and
:func:`copy.deepcopy` return an independent one.


.. _STRUCT/Cartesian2D/Line2D:

Line2D
======

.. class-tree:: pyTooling.Cartesian2D.Line2D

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

.. pytooling:canvas::
   :caption: The line of the example in Hesse normal form: the distance ``d`` from the origin along the normal, and the
             signed distance of a point.

   from DrawingStyles import ACCENT_FILL, ACCENT_LINE, DASHED_LINE, INK, LINE

   line =  Line2D.FromPoints(Point2D(40, 20), Point2D(120, -40))
   foot =  line.Project(Point2D(0, 0))
   along = Offset2D(-line.Normal.YOffset, line.Normal.XOffset)
   LineSegment2D(foot - along * 80, foot + along * 110, stroke=LINE, parent=canvas)
   LineSegment2D(Point2D(0, 0), foot, stroke=ACCENT_LINE, parent=canvas)

   point = Point2D(100, 100)
   LineSegment2D(point, line.Project(point), stroke=DASHED_LINE, parent=canvas)

   for dot in (Point2D(0, 0), foot, point, line.Project(point)):
     Circle(dot, 2.5, fill=INK, parent=canvas)

   Text(Point2D(-6, -4), "origin", alignment=TextAlignment.Right, fill=INK, parent=canvas)
   Text(Point2D(4, 18), "d", alignment=TextAlignment.Right, fill=ACCENT_FILL, parent=canvas)
   Text(Point2D(106, 98), "point", fill=INK, parent=canvas)
   Text(Point2D(78, 56), "signed distance", fill=INK, parent=canvas)
   Text(Point2D(-70, 110), "nx * x + ny * y = d", fill=INK, parent=canvas)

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
   egg.MirrorAt(diagonal)             # egg.Center is (2, 1), egg.AxisDirection is (0, 1)

.. pytooling:canvas::
   :caption: A polygon mirrored at the diagonal ``x = y``.

   from DrawingStyles import AREA, DASHED_LINE, LINE

   mirror = Line2D.FromPoints(Point2D(0, 0), Point2D(1, 1))
   LineSegment2D(Point2D(-10, -10), Point2D(130, 130), stroke=DASHED_LINE, parent=canvas)

   flag = Polygon(
     (Point2D(30, 0), Point2D(110, 0), Point2D(110, 40), Point2D(80, 20), Point2D(30, 20)),
     stroke=LINE, fill=AREA, parent=canvas
   )
   image =      flag.Copy().MirrorAt(mirror)
   image.Fill = Fill(RGBAColor(230, 120, 30, 0.3))
   canvas.AddChild(image)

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

.. class-tree:: pyTooling.Cartesian2D.Segment2D
   :mixins:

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

A curved segment is a :ref:`segment <STRUCT/Cartesian2D/Segment2D>` too: it has a start and an end point, a group can
hold it, and a shape can use it as an edge. A Bezier curve's control points are owned like the start and end point:
copied by default, referenced with ``copyPoints=False``, and moved and mirrored with the segment. A circular arc keeps
only its end points and describes its curve relative to them; an elliptical arc keeps its ellipse, which moves, mirrors
and rotates with its end points.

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

.. pytooling:canvas::
   :caption: An arc given by its height over the chord at a root point.

   from DrawingStyles import ACCENT_LINE, DASHED_LINE, INK, LINE

   start =    Point2D(0, 0)
   end =      Point2D(200, 0)
   root =     Point2D(70, 0)
   arcPoint = chordPoint(start, end, 0.35, 50 / 200)

   ArcSegment2D(start, end, height=50, chordPosition=0.35, stroke=LINE, parent=canvas)
   LineSegment2D(start, end, stroke=DASHED_LINE, parent=canvas)
   LineSegment2D(root, arcPoint, stroke=ACCENT_LINE, parent=canvas)
   LineSegment2D(Point2D(0, -24), Point2D(70, -24), stroke=DASHED_LINE, parent=canvas)

   for point in (start, end, root, arcPoint):
     Circle(point, 2.5, fill=INK, parent=canvas)

   Text(Point2D(-6, -4), "start", alignment=TextAlignment.Right, fill=INK, parent=canvas)
   Text(Point2D(206, -4), "end", fill=INK, parent=canvas)
   Text(Point2D(70, -14), "root point", alignment=TextAlignment.Center, fill=INK, parent=canvas)
   Text(Point2D(70, 58), "arc point", alignment=TextAlignment.Center, fill=INK, parent=canvas)
   Text(Point2D(76, 22), "height", fill=INK, parent=canvas)
   Text(Point2D(35, -38), "chordPosition * chord length", alignment=TextAlignment.Center, fill=INK, parent=canvas)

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

.. _STRUCT/Cartesian2D/EllipticalArcSegment2D:

EllipticalArcSegment2D
----------------------

An :class:`~pyTooling.Cartesian2D.EllipticalArcSegment2D` is a piece of an ellipse from a start to an end point, like
SVG's elliptical ``A`` command or TikZ' ``arc`` with an ``x radius`` and a ``y radius``. Its ellipse is given like an
:ref:`ellipse <STRUCT/Cartesian2D/Ellipse>`: a center, a
:attr:`~pyTooling.Cartesian2D.EllipticalArcSegment2D.FirstRadius` along the first axis, a
:attr:`~pyTooling.Cartesian2D.EllipticalArcSegment2D.SecondRadius` along the second axis, and the keyword-only
``axisDirection`` of the first axis, normalized to
:attr:`~pyTooling.Cartesian2D.EllipticalArcSegment2D.AxisDirection`. The constructor takes the start and the end point
first, like every segment; both must lie on the ellipse, compared with :func:`math.isclose`. The keyword-only
``direction``, a :class:`~pyTooling.Cartesian2D.SweepDirection` like an :ref:`arc's <STRUCT/Cartesian2D/ArcSegment2D>`,
selects the way from the start to the end point; it is ``Counterclockwise`` by default and read back by
:attr:`~pyTooling.Cartesian2D.EllipticalArcSegment2D.Direction`. Only the center's coordinates are used:
:attr:`~pyTooling.Cartesian2D.EllipticalArcSegment2D.Center` returns a new point on each access.

:meth:`~pyTooling.Cartesian2D.EllipticalArcSegment2D.FromAngles` creates the arc from its ellipse and two
:ref:`angles <STRUCT/Cartesian2D/Angle>`, like an :ref:`elliptical sector <STRUCT/Cartesian2D/EllipticalSector>`: it
computes the start and the end point. A positive sweep angle runs counterclockwise, a negative one clockwise.

The angles are **parametric angles** (eccentric anomalies) ``t`` relative to the first axis: the ellipse's point at
``t`` is ``center + cos(t) * u + sin(t) * v`` for the semi-axes ``u`` and ``v``. The arc computes them from its end
points on each access:

* :attr:`~pyTooling.Cartesian2D.EllipticalArcSegment2D.StartAngle` and
  :attr:`~pyTooling.Cartesian2D.EllipticalArcSegment2D.EndAngle` - the parametric angles of both points, from 0 to 360
  degrees;
* :attr:`~pyTooling.Cartesian2D.EllipticalArcSegment2D.SweepAngle` - the parametric angle from the start to the end
  point, positive counterclockwise and negative clockwise;
* :attr:`~pyTooling.Cartesian2D.EllipticalArcSegment2D.Length` - integrated numerically, like an elliptical sector's
  :attr:`~pyTooling.Cartesian2D.Shapes.EllipticalArcGeometry2D.ArcLength`;
* :attr:`~pyTooling.Cartesian2D.EllipticalArcSegment2D.BoundingBox` - exact: it encloses the points of the ellipse with
  the smallest or largest x- or y-coordinate, which the arc passes.

.. code-block:: Python

   from pyTooling.Cartesian2D import Angle, Point2D, Vector2D, EllipticalArcSegment2D, SweepDirection

   quarter = EllipticalArcSegment2D(Point2D(4, 0), Point2D(0, 2), Point2D(0, 0), 4, 2)
   quarter.SweepAngle                 # Angle(degrees=90.0)
   quarter.Length                     # 4.844...
   quarter.BoundingBox                # BoundingBox2D(0, 0, 4, 2)

   # The lower half of the same ellipse, clockwise from (4, 0) to (-4, 0):
   lower = EllipticalArcSegment2D(
     Point2D(4, 0), Point2D(-4, 0), Point2D(0, 0), 4, 2, direction=SweepDirection.Clockwise
   )
   lower.SweepAngle                   # Angle(degrees=-180.0)
   lower.Direction                    # SweepDirection.Clockwise

   tilted = EllipticalArcSegment2D.FromAngles(
     Point2D(0, 0), 4, 2, Angle(degrees=30), Angle(degrees=120), axisDirection=Vector2D(1, 1)
   )
   tilted.AxisDirection               # (0.7071..., 0.7071...)

.. pytooling:canvas::
   :caption: The arc ``tilted`` of the example (orange) on its ellipse; dotted: the first axis.

   from DrawingStyles import ACCENT_LINE, DASHED_LINE, INK

   ellipse = Ellipse(
     Point2D(0, 0), 80, 40, direction=Vector2D(1, 1),
     stroke=DASHED_LINE, parent=canvas
   )
   arc = EllipticalArcSegment2D.FromAngles(
     Point2D(0, 0), 80, 40, Angle(degrees=30), Angle(degrees=120), axisDirection=Vector2D(1, 1),
     stroke=ACCENT_LINE, parent=canvas
   )
   axis = Point2D(0, 0) + ellipse.FirstAxis
   LineSegment2D(Point2D(0, 0), axis, stroke=Stroke(1, CurrentColor(), LineStyle.Dotted), parent=canvas)

   for point in (Point2D(0, 0), arc.Start, arc.End):
     Circle(point, 2.5, fill=INK, parent=canvas)

   Text(arc.Start + Offset2D(0, 8), "start", alignment=TextAlignment.Center, fill=INK, parent=canvas)
   Text(arc.End + Offset2D(-6, -4), "end", alignment=TextAlignment.Right, fill=INK, parent=canvas)

A point assigned to :attr:`~pyTooling.Cartesian2D.EllipticalArcSegment2D.Start` or
:attr:`~pyTooling.Cartesian2D.EllipticalArcSegment2D.End` must lie on the ellipse too: the arc then starts or ends
there, on the same ellipse and in the same sweep direction. An end point moved in place isn't checked.

Moving, mirroring and rotating the arc moves, mirrors and rotates its end points and its ellipse. Mirroring reverses
the sweep direction, so the mirrored arc runs from the mirrored start point to the mirrored end point. A
:ref:`path <STRUCT/Cartesian2D/Path>` takes an elliptical arc as an edge; an
:ref:`elliptical sector <STRUCT/Cartesian2D/EllipticalSector>` provides its arc as one.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Segment2D`
      |rarr| Its base-class, the 2-dimensional segment.
   :ref:`STRUCT/Cartesian2D/ArcSegment2D`
      |rarr| The circular arc, given by its end points and a center, an arc point or a height.
   :ref:`STRUCT/Cartesian2D/Ellipse`
      |rarr| The full ellipse as a shape.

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

.. pytooling:canvas::
   :caption: A quadratic and a cubic Bezier curve; hollow: the control points.

   from DrawingStyles import DASHED_LINE, INK, LINE

   hill = QuadraticBezierSegment2D(Point2D(0, 0), Point2D(50, 100), Point2D(100, 0), stroke=LINE, parent=canvas)
   bow =  CubicBezierSegment2D(
     Point2D(140, 0), Point2D(240, 0), Point2D(240, 100), Point2D(140, 100), stroke=LINE, parent=canvas
   )

   for curve in (hill, bow):
     Polyline((curve.Start, *curve.ControlPoints, curve.End), stroke=DASHED_LINE, parent=canvas)
     for point in (curve.Start, curve.End):
       Circle(point, 2.5, fill=INK, parent=canvas)
     for point in curve.ControlPoints:
       Circle(point, 2.5, stroke=LINE, parent=canvas)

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
is an object of that shape. A polygon and the round shapes - a circle, an ellipse, a circular sector and segment, an
annulus, an annular sector and an elliptical sector and segment - stand beside that chain. The closed shapes derive from
:ref:`Geometry2D <STRUCT/Cartesian2D/Geometry2D>`, the round ones through
:ref:`EllipticalGeometry2D <STRUCT/Cartesian2D/EllipticalGeometry2D>`, which holds their center; a
:ref:`path <STRUCT/Cartesian2D/Path>` and a :ref:`polyline <STRUCT/Cartesian2D/Polyline>`, a path of line segments, are
shapes, but no geometries.

.. pytooling:canvas::
   :caption: The four-cornered shapes, each narrowing the trapezium.

   from DrawingStyles import AREA, INK, LINE

   shapes = (
     Trapezium(Point2D(0, 0), Point2D(60, 0), Point2D(45, 40), Point2D(10, 40)),
     Parallelogram(Point2D(80, 0), Point2D(130, 0), Point2D(145, 40), Point2D(95, 40)),
     Rhombus(Point2D(165, 0), Point2D(205, 0), Point2D(229, 32), Point2D(189, 32)),
     Rectangle(Point2D(250, 0), Point2D(310, 0), Point2D(310, 40), Point2D(250, 40)),
     Square(Point2D(330, 0), Point2D(370, 0), Point2D(370, 40), Point2D(330, 40))
   )

   for shape in shapes:
     shape.Stroke = LINE
     shape.Fill =   AREA
     canvas.AddChild(shape)
     Text(
       Point2D(shape.BoundingBox.Center.X, -14), type(shape).__name__,
       font=Font("sans-serif", 9), alignment=TextAlignment.Center, fill=INK, parent=canvas
     )


.. _STRUCT/Cartesian2D/Shape:

Shape
=====

.. class-tree:: pyTooling.Cartesian2D.Shapes.Shape
   :descendants: 1
   :mixins:

:class:`~pyTooling.Cartesian2D.Shapes.Shape` is the abstract base-class of every 2D shape. It carries the shape's
:ref:`labels <STRUCT/Cartesian2D/Label>` and :ref:`ports <STRUCT/Cartesian2D/Port>`; it exists so a function can accept
*a shape*. Instantiating it raises :exc:`~pyTooling.MetaClasses.AbstractClassError`.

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

.. class-tree:: pyTooling.Cartesian2D.Shapes.Geometry2D
   :descendants: 1
   :mixins:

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

.. class-tree:: pyTooling.Cartesian2D.Shapes.Polygon
   :mixins:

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

Two kinds of :ref:`derived points <STRUCT/Cartesian2D/DerivedElements>` are kept for any polygon:

* :attr:`~pyTooling.Cartesian2D.Shapes.Polygon.Centroid` - the center of mass of the enclosed area, which isn't the
  average of the corners, unless the polygon is a triangle;
* :meth:`~pyTooling.Cartesian2D.Shapes.Polygon.EdgeMidpoint` - the midpoint of an edge, given as one of
  :attr:`~pyTooling.Cartesian2D.Shapes.Polygon.Segments` itself.

.. code-block:: Python

   ell = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 1), Point2D(1, 1), Point2D(1, 3), Point2D(0, 3)))
   ell.Centroid                       # DerivedPoint2D(1.5, 1.0), the corners' average is (1.67, 1.33)
   ell.EdgeMidpoint(ell.Segments[0])  # DerivedPoint2D(2.0, 0.0)

.. pytooling:canvas::
   :caption: The centroid and an edge midpoint of the L-shaped polygon of the example.

   from DrawingStyles import ACCENT_FILL, AREA, INK, LINE

   ell = Polygon(
     (Point2D(0, 0), Point2D(160, 0), Point2D(160, 40), Point2D(40, 40), Point2D(40, 120), Point2D(0, 120)),
     stroke=LINE, fill=AREA, parent=canvas
   )

   average = Point2D(sum(p.X for p in ell.Points) / 6, sum(p.Y for p in ell.Points) / 6)
   Circle(average, 2.5, fill=INK, parent=canvas)
   Circle(ell.Centroid, 2.5, fill=ACCENT_FILL, parent=canvas)
   Circle(ell.EdgeMidpoint(ell.Segments[0]), 2.5, fill=ACCENT_FILL, parent=canvas)

   Text(Point2D(72, 50), "average of the corners", fill=INK, parent=canvas)
   Text(Point2D(66, 26), "centroid", fill=ACCENT_FILL, parent=canvas)
   Text(Point2D(80, -14), "edge midpoint", alignment=TextAlignment.Center, fill=ACCENT_FILL, parent=canvas)

.. seealso::

   :ref:`STRUCT/Cartesian2D/Geometry2D`
      |rarr| Its base-class, the base-class of the closed 2-dimensional shapes.
   :ref:`STRUCT/Cartesian2D/Polyline`
      |rarr| A path of line segments, built from points like a polygon.
   :ref:`STRUCT/Cartesian2D/Triangle`
      |rarr| The polygon with exactly three corners, given as three parameters.
   :ref:`STRUCT/Cartesian2D/Trapezium`
      |rarr| The polygon with exactly four corners, given as four parameters.
   :ref:`STRUCT/Cartesian2D/Kite`
      |rarr| The four-cornered polygon with two pairs of adjacent equally long edges.
   :ref:`STRUCT/Cartesian2D/RegularPolygons`
      |rarr| The mixin-classes of polygons with equally long edges and equal inner angles.
   :ref:`STRUCT/Cartesian2D/CorneredPolygon`
      |rarr| The polygon, whose corners are rounded, smoothed or chamfered.


.. _STRUCT/Cartesian2D/Triangle:

Triangle
========

.. class-tree:: pyTooling.Cartesian2D.Shapes.Triangle
   :mixins:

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

The altitudes, the incircle and the circumcircle are :ref:`derived elements <STRUCT/Cartesian2D/DerivedElements>`,
like the polygon's centroid and edge midpoints: kept by the triangle, they move, mirror and rotate with it. The foot of
an altitude, its vector and its offset, and the radii are computed on each access.

.. pytooling:canvas::
   :caption: A triangle's altitudes (dashed), incircle and circumcircle (orange).
   :show-code:

   triangle = Triangle(
     Point2D(0, 0), Point2D(160, 0), Point2D(50, 100),
     stroke=Stroke(1, CurrentColor()), fill=Fill(RGBAColor(70, 130, 180, 0.3)), parent=canvas
   )

   for corner in triangle.Points:
     altitude = triangle.Altitude(corner)
     LineSegment2D(altitude.Start, altitude.End, stroke=Stroke(1, CurrentColor(), LineStyle.Dashed), parent=canvas)

   for circle in (triangle.Incircle, triangle.Circumcircle):
     Circle(circle.Center, circle.Radius, stroke=Stroke(1, RGBAColor(230, 120, 30)), parent=canvas)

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
       It is a :ref:`regular polygon <STRUCT/Cartesian2D/RegularPolygons>`: its incircle and circumcircle are around
       its :attr:`~pyTooling.Cartesian2D.Shapes.RegularPolygonMixin.Center`, the centroid.

A right triangle with two equally long legs is isosceles too, but it is created as either one of both classes.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Polygon`
      |rarr| Its base-class, the closed shape with any number of corners.
   :ref:`STRUCT/Cartesian2D/Rectangle`
      |rarr| The four-cornered shape checked the same way, for its right angles and edge lengths.


.. _STRUCT/Cartesian2D/Trapezium:

Trapezium
=========

.. class-tree:: pyTooling.Cartesian2D.Shapes.Trapezium
   :mixins:

A :class:`~pyTooling.Cartesian2D.Shapes.Trapezium` is a :ref:`polygon <STRUCT/Cartesian2D/Polygon>` with exactly
four corners, given as four parameters in the order ``p00``, ``p01``, ``p11``, ``p10`` - around the outline, not
across it. It copies them, and inherits everything else from the polygon: the corners in
:attr:`~pyTooling.Cartesian2D.Shapes.Polygon.Points`, the four :class:`~pyTooling.Cartesian2D.LineSegment2D` edges in
:attr:`~pyTooling.Cartesian2D.Shapes.Polygon.Segments` sharing the corners, its area and perimeter, and the check that
its edges don't cross.

Both properties are read-only. Their deprecated aliases ``points`` and ``segments`` are assignable until v11.0.0, but
an assignment replaces only its own tuple: the other one isn't updated, and the shape of a
:class:`~pyTooling.Cartesian2D.Shapes.Parallelogram` or a class derived from it isn't checked again.

A corner that isn't a :class:`~pyTooling.Cartesian2D.Point2D` raises :exc:`TypeError`, crossing edges raise
:exc:`~pyTooling.Cartesian2D.CrossingEdgesError`.

Besides the polygon's, a trapezium keeps two :ref:`derived elements <STRUCT/Cartesian2D/DerivedElements>`:

* :attr:`~pyTooling.Cartesian2D.Shapes.Trapezium.Diagonals` - two :class:`~pyTooling.Cartesian2D.LineSegment2D`, from
  the first to the third corner and from the second to the fourth corner;
  :meth:`~pyTooling.Cartesian2D.Shapes.Trapezium.Diagonal` returns the one through a given corner;
* :attr:`~pyTooling.Cartesian2D.Shapes.Trapezium.DiagonalIntersectionPoint` - the intersection point of the lines
  through the diagonals. The parallel edges aren't checked, so a trapezium can be concave: then the point lies on the
  extension of the diagonal outside the shape.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D
   from pyTooling.Cartesian2D.Shapes import Trapezium

   table = Trapezium(Point2D(0, 0), Point2D(6, 0), Point2D(4, 2), Point2D(2, 2))
   table.Diagonals                    # (LineSegment2D((0, 0), (4, 2)), LineSegment2D((6, 0), (2, 2)))
   table.DiagonalIntersectionPoint    # DerivedPoint2D(3.0, 1.5)

.. pytooling:canvas::
   :caption: The diagonals and their intersection point of the trapezium of the example and of a concave trapezium,
             where the point lies on the extension of a diagonal (dotted).

   from DrawingStyles import ACCENT, ACCENT_FILL, AREA, LINE

   table = Trapezium(Point2D(0, 0), Point2D(180, 0), Point2D(120, 60), Point2D(60, 60), stroke=LINE, fill=AREA)
   dart =  Trapezium(Point2D(220, 0), Point2D(340, 0), Point2D(280, 25), Point2D(240, 80), stroke=LINE, fill=AREA)

   for shape in (table, dart):
     canvas.AddChild(shape)
     for diagonal in shape.Diagonals:
       LineSegment2D(diagonal.Start, diagonal.End, stroke=Stroke(1, ACCENT, LineStyle.Dashed), parent=canvas)
     Circle(shape.DiagonalIntersectionPoint, 2.5, fill=ACCENT_FILL, parent=canvas)

   extension = Stroke(1, ACCENT, LineStyle.Dotted)
   LineSegment2D(dart.Points[2], dart.DiagonalIntersectionPoint, stroke=extension, parent=canvas)

.. seealso::

   :ref:`STRUCT/Cartesian2D/Polygon`
      |rarr| Its base-class, the closed shape with any number of corners.
   :ref:`STRUCT/Cartesian2D/Parallelogram`
      |rarr| The trapezium, whose opposite edges are parallel and equal in length.


.. _STRUCT/Cartesian2D/Parallelogram:

Parallelogram
=============

A :class:`~pyTooling.Cartesian2D.Shapes.Parallelogram` is a trapezium whose opposite edges are parallel and equal in
length. The constructor compares the opposite edges' lengths with :func:`math.isclose` and raises :exc:`ValueError`,
when they differ. Four corners with equally long opposite edges, whose edges don't cross, are a parallelogram.

Its diagonals bisect each other. Besides the trapezium's diagonals, a parallelogram keeps one
:ref:`derived element <STRUCT/Cartesian2D/DerivedElements>` for three properties:

* :attr:`~pyTooling.Cartesian2D.Shapes.Parallelogram.Center` - the intersection point of the diagonals, the same point
  as :attr:`~pyTooling.Cartesian2D.Shapes.Parallelogram.DiagonalIntersectionPoint` and the polygon's
  :attr:`~pyTooling.Cartesian2D.Shapes.Polygon.Centroid`: they coincide in a parallelogram, so all three return one
  derived point, never a duplicate.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D
   from pyTooling.Cartesian2D.Shapes import Parallelogram

   lozenge = Parallelogram(Point2D(0, 0), Point2D(4, 0), Point2D(5, 2), Point2D(1, 2))
   lozenge.Center                     # DerivedPoint2D(2.5, 1.0)

.. seealso::

   :ref:`STRUCT/Cartesian2D/Trapezium`
      |rarr| Its base-class, the four-cornered shape every other one narrows.
   :ref:`STRUCT/Cartesian2D/Rectangle`
      |rarr| The parallelogram with four right angles.
   :ref:`STRUCT/Cartesian2D/Rhombus`
      |rarr| The parallelogram with four equally long edges.


.. _STRUCT/Cartesian2D/Rectangle:

Rectangle
=========

A :class:`~pyTooling.Cartesian2D.Shapes.Rectangle` is a parallelogram with 90 |degree| inner angles. The constructor
compares the opposite edges' lengths and the four inner angles, and raises :exc:`ValueError` when the four corners
describe something else - a parallelogram, for example. Two consecutive corners at the same point make edges touching
each other, which the polygon rejects with :exc:`~pyTooling.Cartesian2D.CrossingEdgesError`. Lengths and angles are
compared with :func:`math.isclose`, so a rectangle rotated by an arbitrary angle, with floating-point corners, is
accepted.

A rectangle keeps the parallelogram's center, the trapezium's diagonals, and one more
:ref:`derived element <STRUCT/Cartesian2D/DerivedElements>`:

* :attr:`~pyTooling.Cartesian2D.Shapes.Rectangle.Circumcircle` - the circle through all corners, around the center,
  with half a diagonal's length as radius.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D
   from pyTooling.Cartesian2D.Shapes import Rectangle

   door = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 3), Point2D(0, 3))
   door.Center                        # DerivedPoint2D(2.0, 1.5)
   door.Circumcircle.Radius           # 2.5

.. pytooling:canvas::
   :caption: The diagonals, the center and the circumcircle of the rectangle of the example.

   from DrawingStyles import ACCENT_FILL, ACCENT_LINE, AREA, DASHED_LINE, LINE

   door = Rectangle(
     Point2D(0, 0), Point2D(120, 0), Point2D(120, 90), Point2D(0, 90),
     stroke=LINE, fill=AREA, parent=canvas
   )
   for diagonal in door.Diagonals:
     LineSegment2D(diagonal.Start, diagonal.End, stroke=DASHED_LINE, parent=canvas)

   Circle(door.Circumcircle.Center, door.Circumcircle.Radius, stroke=ACCENT_LINE, parent=canvas)
   Circle(door.Center, 2.5, fill=ACCENT_FILL, parent=canvas)

.. seealso::

   :ref:`STRUCT/Cartesian2D/Parallelogram`
      |rarr| Its base-class, the trapezium with parallel opposite edges.
   :ref:`STRUCT/Cartesian3D/Cuboid`
      |rarr| Its counterpart, the volume a rectangle corresponds to.


.. _STRUCT/Cartesian2D/Square:

Square
======

A :class:`~pyTooling.Cartesian2D.Shapes.Square` is a rectangle whose edges are all the same length - one more
comparison (:class:`~pyTooling.Cartesian2D.Shapes.EquilateralMixin`), one more :exc:`ValueError`. A rhombus has four
equally long edges, but fails the rectangle's angle check.

A square is a :ref:`regular polygon <STRUCT/Cartesian2D/RegularPolygons>`. It keeps an
:attr:`~pyTooling.Cartesian2D.Shapes.Square.Incircle` too, a :ref:`derived element <STRUCT/Cartesian2D/DerivedElements>`
touching all four edges, around the center, with half an edge's length as radius. A rectangle has none: its largest
inner circle touches only the two longer edges.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Rectangle`
      |rarr| Its base-class, the parallelogram with four right angles.
   :ref:`STRUCT/Cartesian2D/RegularPolygons`
      |rarr| Its mixin-classes, for equally long edges and equal inner angles.
   :ref:`STRUCT/Cartesian3D/Cube`
      |rarr| Its counterpart, the volume a square corresponds to.


.. _STRUCT/Cartesian2D/Rhombus:

Rhombus
=======

A :class:`~pyTooling.Cartesian2D.Shapes.Rhombus` is a parallelogram whose edges are all the same length
(:class:`~pyTooling.Cartesian2D.Shapes.EquilateralMixin`). The constructor compares the lengths with
:func:`math.isclose` and raises :exc:`ValueError`, when they differ. Its diagonals bisect each other perpendicularly.

A rhombus keeps the parallelogram's center, the trapezium's diagonals, and one more
:ref:`derived element <STRUCT/Cartesian2D/DerivedElements>`:

* :attr:`~pyTooling.Cartesian2D.Shapes.Rhombus.Incircle` - the circle touching all four edges, around the center, with
  half the distance between opposite edges as radius.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D
   from pyTooling.Cartesian2D.Shapes import Rhombus

   diamond = Rhombus(Point2D(0, 0), Point2D(2, 1), Point2D(3, 3), Point2D(1, 2))
   diamond.SideLength                 # 2.23606797749979
   diamond.Incircle.Radius            # 0.6708203932499369

.. pytooling:canvas::
   :caption: The diagonals, the center and the incircle of the rhombus of the example.

   from DrawingStyles import ACCENT_FILL, ACCENT_LINE, AREA, DASHED_LINE, LINE

   diamond = Rhombus(
     Point2D(0, 0), Point2D(80, 40), Point2D(120, 120), Point2D(40, 80),
     stroke=LINE, fill=AREA, parent=canvas
   )
   for diagonal in diamond.Diagonals:
     LineSegment2D(diagonal.Start, diagonal.End, stroke=DASHED_LINE, parent=canvas)

   Circle(diamond.Incircle.Center, diamond.Incircle.Radius, stroke=ACCENT_LINE, parent=canvas)
   Circle(diamond.Center, 2.5, fill=ACCENT_FILL, parent=canvas)

.. seealso::

   :ref:`STRUCT/Cartesian2D/Parallelogram`
      |rarr| Its base-class, the trapezium with parallel opposite edges.
   :ref:`STRUCT/Cartesian2D/Kite`
      |rarr| The four-cornered shape with two pairs of adjacent equally long edges, which a rhombus' corners describe
      too.


.. _STRUCT/Cartesian2D/Kite:

Kite
====

.. class-tree:: pyTooling.Cartesian2D.Shapes.Kite
   :mixins:

A :class:`~pyTooling.Cartesian2D.Shapes.Kite` is a :ref:`polygon <STRUCT/Cartesian2D/Polygon>` with exactly four
corners, given as four parameters ``p0``, ``p1``, ``p2``, ``p3``, where two pairs of adjacent edges have the same
length. The equally long edges meet at the first and the third corner, or at the second and the fourth corner. The
constructor compares the lengths with :func:`math.isclose` and raises :exc:`ValueError`, if neither is the case. A
concave kite, a dart, is accepted too.

Besides the polygon's, a kite keeps the :ref:`derived elements <STRUCT/Cartesian2D/DerivedElements>` of a trapezium:

* :attr:`~pyTooling.Cartesian2D.Shapes.Kite.Diagonals` - two perpendicular
  :class:`~pyTooling.Cartesian2D.LineSegment2D`, from the first to the third corner and from the second to the fourth
  corner;
  :meth:`~pyTooling.Cartesian2D.Shapes.Kite.Diagonal` returns the one through a given corner, and
  :attr:`~pyTooling.Cartesian2D.Shapes.Kite.SymmetryAxis` the one through the corners between equally long edges;
* :attr:`~pyTooling.Cartesian2D.Shapes.Kite.DiagonalIntersectionPoint` - the midpoint of the diagonal, which isn't the
  axis. For a dart, it lies on the extension of the axis outside the shape;
* :attr:`~pyTooling.Cartesian2D.Shapes.Kite.Incircle` - the circle touching all four edges of a convex kite, centered
  on the axis. A dart (:attr:`~pyTooling.Cartesian2D.Shapes.Kite.IsConcave`) has none and raises
  :exc:`~pyTooling.Exceptions.InvalidOperationError`.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D
   from pyTooling.Cartesian2D.Shapes import Kite

   kite = Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3))
   kite.SymmetryAxis                  # LineSegment2D((0, 0), (0, 5))
   kite.DiagonalIntersectionPoint     # DerivedPoint2D(0.0, 3.0)
   kite.Area                          # 10.0
   kite.Incircle.Radius               # 1.5542483014355983

.. pytooling:canvas::
   :caption: The kite of the example and a dart: the symmetry axis (orange), the other diagonal, the intersection point
             of the diagonals, and the kite's incircle.

   from DrawingStyles import ACCENT, ACCENT_FILL, ACCENT_LINE, AREA, LINE

   kite = Kite(Point2D(0, 0), Point2D(60, 90), Point2D(0, 150), Point2D(-60, 90), stroke=LINE, fill=AREA)
   dart = Kite(Point2D(150, 0), Point2D(210, 120), Point2D(150, 60), Point2D(90, 120), stroke=LINE, fill=AREA)

   for shape in (kite, dart):
     canvas.AddChild(shape)
     for diagonal in shape.Diagonals:
       color = ACCENT if diagonal is shape.SymmetryAxis else CurrentColor()
       LineSegment2D(diagonal.Start, diagonal.End, stroke=Stroke(1, color, LineStyle.Dashed), parent=canvas)
     Circle(shape.DiagonalIntersectionPoint, 2.5, fill=ACCENT_FILL, parent=canvas)

   extension = Stroke(1, ACCENT, LineStyle.Dotted)
   LineSegment2D(dart.Points[2], dart.DiagonalIntersectionPoint, stroke=extension, parent=canvas)
   Circle(kite.Incircle.Center, kite.Incircle.Radius, stroke=ACCENT_LINE, parent=canvas)

.. seealso::

   :ref:`STRUCT/Cartesian2D/Polygon`
      |rarr| Its base-class, the closed shape with any number of corners.
   :ref:`STRUCT/Cartesian2D/Rhombus`
      |rarr| The parallelogram with four equally long edges, a kite with two axes of symmetry.


.. _STRUCT/Cartesian2D/RegularPolygons:

Equilateral and Regular Polygons
================================

Two mixin-classes add the members of polygons, whose edges have the same length:

.. list-table::
   :header-rows: 1
   :widths: 30 30 40

   * - Mixin-class
     - Used by
     - Members
   * - :class:`~pyTooling.Cartesian2D.Shapes.EquilateralMixin`
     - :class:`~pyTooling.Cartesian2D.Shapes.Rhombus`, :class:`~pyTooling.Cartesian2D.Shapes.Square`,
       :class:`~pyTooling.Cartesian2D.Shapes.EquilateralTriangle`,
       :class:`~pyTooling.Cartesian2D.Shapes.RegularPolygon`
     - Checks in its initializer, that all edges have the same length, naming the shape by the class' ``_SHAPE_NAME``
       in the message; :attr:`~pyTooling.Cartesian2D.Shapes.EquilateralMixin.SideLength`.
   * - :class:`~pyTooling.Cartesian2D.Shapes.RegularPolygonMixin`
     - :class:`~pyTooling.Cartesian2D.Shapes.Square`, :class:`~pyTooling.Cartesian2D.Shapes.EquilateralTriangle`,
       :class:`~pyTooling.Cartesian2D.Shapes.RegularPolygon`
     - :attr:`~pyTooling.Cartesian2D.Shapes.RegularPolygonMixin.Center`,
       :attr:`~pyTooling.Cartesian2D.Shapes.RegularPolygonMixin.Apothem`,
       :attr:`~pyTooling.Cartesian2D.Shapes.RegularPolygonMixin.Circumradius`,
       :attr:`~pyTooling.Cartesian2D.Shapes.RegularPolygonMixin.InnerAngle`,
       :attr:`~pyTooling.Cartesian2D.Shapes.RegularPolygonMixin.Incircle`,
       :attr:`~pyTooling.Cartesian2D.Shapes.RegularPolygonMixin.Circumcircle`.

A regular polygon's edges have the same length and its inner angles are equal. Its center is the average of its
corners, the centroid, and the center of its incircle and its circumcircle. The center and the circles are
:ref:`derived elements <STRUCT/Cartesian2D/DerivedElements>`: the center is the same derived point as the centroid,
and the class using the mixin names the indices of the circles (``_INCIRCLE``, ``_CIRCUMCIRCLE``), which the mixin
expects (``expects`` class keyword of :class:`~pyTooling.MetaClasses.ExtendedType`). The radii are measured from the
corners, so an axis-aligned square has an exact apothem.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D
   from pyTooling.Cartesian2D.Shapes import Square

   tile = Square(Point2D(0, 0), Point2D(4, 0), Point2D(4, 4), Point2D(0, 4))
   tile.InnerAngle                    # Angle(degrees=90)
   tile.Apothem                       # 2.0
   tile.Circumcircle.Radius           # 2.8284271247461903

.. seealso::

   :ref:`STRUCT/Cartesian2D/Square`
      |rarr| The regular polygon with four corners.
   :ref:`STRUCT/Cartesian2D/Triangle`
      |rarr| The equilateral triangle, the regular polygon with three corners.
   :ref:`STRUCT/Cartesian2D/RegularPolygon`
      |rarr| The regular polygon with any number of corners.


.. _STRUCT/Cartesian2D/RegularPolygon:

RegularPolygon
==============

.. class-tree:: pyTooling.Cartesian2D.Shapes.RegularPolygon
   :mixins:

A :class:`~pyTooling.Cartesian2D.Shapes.RegularPolygon` is a :ref:`polygon <STRUCT/Cartesian2D/Polygon>` with three
or more corners, whose edges have the same length and whose inner angles are equal. It is created from its corners,
given as one iterable like for a polygon, which it copies or, with ``copyPoints=False``, references and owns. The
constructor compares the edges' lengths and the inner angles with :func:`math.isclose` and raises :exc:`ValueError`,
when they differ - an equilateral rhombus, for example.

:meth:`~pyTooling.Cartesian2D.Shapes.RegularPolygon.FromCenter` computes the corners from the center, the number of
corners and the circumradius. The first corner is at the circumradius from the center, in the direction of the optional
rotation, an :class:`~pyTooling.Cartesian2D.Angle` counterclockwise from the x-axis; the others follow counterclockwise
(y-axis up). The inner angle (:attr:`~pyTooling.Cartesian2D.Shapes.RegularPolygonMixin.InnerAngle`) is an
:class:`~pyTooling.Cartesian2D.Angle` too. The drawable regular polygon's
:meth:`~pyTooling.Cartesian2D.Drawing.RegularPolygon.FromCenter` takes the ``stroke`` and the ``fill`` too.

It keeps the regular polygon's center, incircle and circumcircle, and the polygon's edge midpoints as
:ref:`derived elements <STRUCT/Cartesian2D/DerivedElements>`. The number of edges varies, so the circles take the
indices after the centroid, and the edge midpoints follow them.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D, Angle
   from pyTooling.Cartesian2D.Shapes import RegularPolygon

   hexagon = RegularPolygon.FromCenter(Point2D(0, 0), 6, 2)
   hexagon.InnerAngle                 # Angle(degrees=120)
   hexagon.Apothem                    # 1.7320508075688772
   hexagon.Incircle.Radius            # 1.7320508075688772

   diamond = RegularPolygon.FromCenter(Point2D(0, 0), 4, 1, Angle.FromDegrees(90))
   diamond.Points                     # (Point2D(0, 1), Point2D(-1, 0), Point2D(0, -1), Point2D(1, 0))

.. pytooling:canvas::
   :caption: A hexagon and a pentagon rotated by 90 degrees, created from their centers: the first corner, the center,
             the incircle and the circumcircle.

   from DrawingStyles import ACCENT_FILL, ACCENT_LINE, AREA, INK, LINE

   hexagon =  RegularPolygon.FromCenter(Point2D(0, 0), 6, 60, stroke=LINE, fill=AREA)
   pentagon = RegularPolygon.FromCenter(Point2D(160, 0), 5, 60, Angle(degrees=90), stroke=LINE, fill=AREA)

   for polygon in (hexagon, pentagon):
     canvas.AddChild(polygon)
     for circle in (polygon.Incircle, polygon.Circumcircle):
       Circle(circle.Center, circle.Radius, stroke=ACCENT_LINE, parent=canvas)
     Circle(polygon.Center, 2.5, fill=ACCENT_FILL, parent=canvas)
     Circle(polygon.Points[0], 2.5, fill=INK, parent=canvas)

.. seealso::

   :ref:`STRUCT/Cartesian2D/Polygon`
      |rarr| Its base-class, the closed shape with any number of corners.
   :ref:`STRUCT/Cartesian2D/RegularPolygons`
      |rarr| Its mixin-classes, for equally long edges and equal inner angles.


.. _STRUCT/Cartesian2D/CorneredPolygon:

CorneredPolygon
===============

.. class-tree:: pyTooling.Cartesian2D.Shapes.CorneredPolygon
   :mixins:

A :class:`~pyTooling.Cartesian2D.Shapes.CorneredPolygon` is a :ref:`polygon <STRUCT/Cartesian2D/Polygon>`, whose
corners are replaced by :ref:`corner forms <STRUCT/Cartesian2D/CornerCutting>`, like the rounded boxes of a state
chart, a block diagram's chamfered blocks or a mix of both. It takes the corners like a polygon, which it copies, and
a mapping of corner forms by the index of their corner in
:attr:`~pyTooling.Cartesian2D.Shapes.Polygon.Points`, ``0`` for the first corner; a corner without a form stays
sharp. Key ``None`` gives the form of every corner not named, value ``None`` keeps a corner sharp:
``{None: ArcCorner(5), 2: None}`` rounds all corners but the third. An index out of range raises :exc:`ValueError`.
The forms are values, so one form can be shared by all corners.

Corners, edges, centroid and edge midpoints are the polygon's, so the cornered polygon is placed and checked like a
polygon. The measures follow the corner forms, each limited to half the shorter of its corner's edges:

* :attr:`~pyTooling.Cartesian2D.Shapes.CorneredPolygon.Outline` - a closed :ref:`path <STRUCT/Cartesian2D/Path>` of
  line segments and the corners' arcs, curves or chamfers, which starts at the end of the first corner's segment.
* :attr:`~pyTooling.Cartesian2D.Shapes.CorneredPolygon.Area` and
  :attr:`~pyTooling.Cartesian2D.Shapes.CorneredPolygon.Perimeter` - those of the outline: exact for arcs and
  chamfers, numerical for Bezier curves.
* :attr:`~pyTooling.Cartesian2D.Shapes.CorneredPolygon.BoundingBox` - the box of the outline, which is smaller than
  the corners' box, where a corner on the box' edge is cut.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D, ArcCorner, ChamferCorner
   from pyTooling.Cartesian2D.Shapes import CorneredPolygon

   box =   (Point2D(0, 0), Point2D(40, 0), Point2D(40, 20), Point2D(0, 20))
   state = CorneredPolygon(box, {None: ArcCorner(5)})
   print(state.Area)                  # 778.5398163397449
   print(state.Perimeter)             # 111.41592653589792

   block = CorneredPolygon(box, {1: ChamferCorner(6), 3: ChamferCorner(6)})
   print(block.Area)                  # 764.0

.. pytooling:canvas::
   :caption: A rectangle with arc corners, one with Bezier corners of the same radius, a smooth one, a chamfered one,
             and a triangle with a corner of each form.

   from DrawingStyles import AREA, LINE

   box = (Point2D(0, 0), Point2D(80, 0), Point2D(80, 50), Point2D(0, 50))
   for column, corner in enumerate((ArcCorner(15), BezierCorner(15), BezierCorner(), ChamferCorner(15))):
     group = Group2D(Offset2D(column * 100, 0), parent=canvas)
     CorneredPolygon(box, {None: corner}, stroke=LINE, fill=AREA, parent=group)

   CorneredPolygon(
     (Point2D(400, 0), Point2D(500, 0), Point2D(450, 70)),
     {0: ArcCorner(12), 1: ChamferCorner(12), 2: BezierCorner()},
     stroke=LINE, fill=AREA, parent=canvas
   )

The renderers draw it by its outline: SVG as ``<path>``, TikZ as a path of its segments, :term:`matplotlib` as a
:class:`~matplotlib.patches.PathPatch`.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Polygon`
      |rarr| Its base-class, the closed shape with sharp corners.
   :ref:`STRUCT/Cartesian2D/CornerCutting`
      |rarr| The corner forms, and corner cutting of a polyline or polygon.


.. _STRUCT/Cartesian2D/EllipticalGeometry2D:

EllipticalGeometry2D
====================

.. class-tree:: pyTooling.Cartesian2D.Shapes.EllipticalGeometry2D
   :mixins:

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
   :ref:`STRUCT/Cartesian2D/CircularArcGeometry2D`
      |rarr| The base-class of the shapes bounded by an arc of a circle.
   :ref:`STRUCT/Cartesian2D/Annulus`
      |rarr| The ring between two concentric circles.
   :ref:`STRUCT/Cartesian2D/AnnularSector`
      |rarr| The ring with an opening, between two radial lines.
   :ref:`STRUCT/Cartesian2D/EllipticalArcGeometry2D`
      |rarr| The base-class of the shapes bounded by an arc of an ellipse.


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

.. pytooling:canvas::
   :caption: The circles of the example: through four points, and through a chord's end points and a point at a height
             over the chord.

   from DrawingStyles import ACCENT_LINE, DASHED_LINE, INK, LINE

   corners = (Point2D(0, 0), Point2D(120, 0), Point2D(0, 90), Point2D(120, 90))
   ring =    Shapes.Circle.FromPoints(corners)
   Circle(ring.Center, ring.Radius, stroke=LINE, parent=canvas)
   for point in corners:
     Circle(point, 2.5, fill=INK, parent=canvas)

   start, end = Point2D(200, 0), Point2D(320, 0)
   dome =       Shapes.Circle.FromChord(start, end, 30)
   Circle(dome.Center, dome.Radius, stroke=LINE, parent=canvas)
   LineSegment2D(start, end, stroke=DASHED_LINE, parent=canvas)
   LineSegment2D(Point2D(260, 0), Point2D(260, 30), stroke=ACCENT_LINE, parent=canvas)
   for point in (start, end, Point2D(260, 30)):
     Circle(point, 2.5, fill=INK, parent=canvas)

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

* :attr:`~pyTooling.Cartesian2D.Shapes.Ellipse.AxisDirection` - the direction of the first axis, an immutable
  :class:`~pyTooling.Cartesian2D.Vector2D` of length 1, its first non-zero component positive. A given direction is
  normalized, unless its length is 1 already: ``(0, 1)`` stays an integer vector. As ``d`` and ``-d`` describe the same
  ellipse, ``(-3, 4)`` is stored as ``(0.6, -0.8)``. :attr:`~pyTooling.Cartesian2D.Shapes.Ellipse.Direction` is its
  deprecated former name, removed in v11: reading it emits a :exc:`DeprecationWarning`
  (:ref:`@deprecated <DECO/deprecated>`);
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
   tilted.AxisDirection               # (0.6, 0.8)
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
   tilted.AxisDirection               # (0.6, -0.8)

A center that isn't a :class:`~pyTooling.Cartesian2D.Point2D`, a radius that isn't a number or a direction that isn't
a vector raises :exc:`TypeError`; a radius of 0 or below or a direction ``(0, 0)``
raises :exc:`ValueError`. Equal radii are accepted: such an ellipse is a
circle, but not a :class:`~pyTooling.Cartesian2D.Shapes.Circle` object.

:attr:`~pyTooling.Cartesian2D.Shapes.Ellipse.Foci` returns the two foci, the points whose distances to any point of
the outline add up to twice the larger radius. They are :ref:`derived points <STRUCT/Cartesian2D/DerivedElements>` on
the longer axis, ``sqrt(a ** 2 - b ** 2)`` from the center for the radii ``a`` and ``b``, the first one in the axis'
direction. For equal radii, both are at the center. :meth:`~pyTooling.Cartesian2D.Shapes.Ellipse.Focus` returns one
of them by its index, ``0`` or ``1``.

.. code-block:: Python

   egg.Foci                           # (DerivedPoint2D(12.236..., 5.0), DerivedPoint2D(7.763..., 5.0))
   egg.Focus(1)                       # DerivedPoint2D(7.763..., 5.0)

.. pytooling:canvas::
   :caption: The ellipse ``tilted`` of the example: its axes (orange), its foci and its bounding box.

   from DrawingStyles import ACCENT_FILL, ACCENT_LINE, AREA, DASHED_LINE, LINE

   egg = Ellipse(
     Point2D(0, 0), 90, 60, direction=Offset2D(3, 4),
     stroke=LINE, fill=AREA, parent=canvas
   )
   Rectangle(*egg.BoundingBox.ToRectangle().Points, stroke=DASHED_LINE, parent=canvas)

   for axis in (egg.FirstAxis, egg.SecondAxis):
     LineSegment2D(egg.Center, egg.Center + axis, stroke=ACCENT_LINE, parent=canvas)
   for focus in egg.Foci:
     Circle(focus, 2.5, fill=ACCENT_FILL, parent=canvas)

.. seealso::

   :ref:`STRUCT/Cartesian2D/EllipticalGeometry2D`
      |rarr| Its base-class, the base-class of the round 2-dimensional shapes around a center.
   :ref:`STRUCT/Cartesian2D/Circle`
      |rarr| The round shape with one radius.


.. _STRUCT/Cartesian2D/CircularArcGeometry2D:

CircularArcGeometry2D
=====================

.. class-tree:: pyTooling.Cartesian2D.Shapes.CircularArcGeometry2D
   :ancestors: pyTooling.Cartesian2D.Shapes.EllipticalGeometry2D
   :mixins:

:class:`~pyTooling.Cartesian2D.Shapes.CircularArcGeometry2D` is the abstract base-class of the closed shapes bounded by
an arc of a circle: a :ref:`circular sector <STRUCT/Cartesian2D/CircularSector>` and a
:ref:`circular segment <STRUCT/Cartesian2D/CircularSegment>`. Neither derives from the other. It shares the center
and the radius with a :ref:`circle <STRUCT/Cartesian2D/Circle>`, but it isn't one: its area, perimeter, bounding box and
outline differ, so it derives from :ref:`EllipticalGeometry2D <STRUCT/Cartesian2D/EllipticalGeometry2D>`, beside the
circle.
It owns its center like a circle; ``copyPoints=False`` keeps the given point.

The arc runs **counterclockwise** around the center, from the
:attr:`~pyTooling.Cartesian2D.Shapes.ArcAnglesMixin.StartAngle` by the
:attr:`~pyTooling.Cartesian2D.Shapes.ArcAnglesMixin.SweepAngle`
(:class:`~pyTooling.Cartesian2D.Shapes.ArcAnglesMixin`). Both are :ref:`angles <STRUCT/Cartesian2D/Angle>`,
measured from the positive x-direction towards the positive y-direction. The start angle is
:meth:`normalized <pyTooling.Cartesian2D.Angle.Normalized>` to the range from 0 up to 360 degrees; the sweep angle must
be between 0 and 360 degrees, both excluded. :attr:`~pyTooling.Cartesian2D.Shapes.ArcAnglesMixin.EndAngle` is their
sum, normalized too. Each access returns a new angle.

* :attr:`~pyTooling.Cartesian2D.Shapes.CircularArcGeometry2D.Radius` - the radius of the arc's circle;
* :attr:`~pyTooling.Cartesian2D.Shapes.CircularArcGeometry2D.ArcLength` - the length of the arc, a :class:`float`;
* :attr:`~pyTooling.Cartesian2D.Shapes.CircularArcGeometry2D.Arc` - the arc, a
  :ref:`derived <STRUCT/Cartesian2D/DerivedElements>` :class:`~pyTooling.Cartesian2D.ArcSegment2D`;
* :attr:`~pyTooling.Cartesian2D.Shapes.CircularArcGeometry2D.Chord` - the line segment from the arc's start point to
  its end point, a derived :class:`~pyTooling.Cartesian2D.LineSegment2D`.

Moving the shape moves its center. Mirroring mirrors the center and the angles: the mirrored arc runs
counterclockwise from the mirrored end point, so the start angle changes and the sweep angle stays. Rotating adds the
angle to the start angle. The derived arc and chord move, mirror and rotate with the shape; mirrored, they run from the
mirrored end point to the mirrored start point. Instantiating
:class:`~pyTooling.Cartesian2D.Shapes.CircularArcGeometry2D` raises :exc:`~pyTooling.MetaClasses.AbstractClassError`.

.. pytooling:canvas::
   :caption: A circular sector and a circular segment from 20 to 130 degrees, with their centroids (orange).

   from DrawingStyles import ACCENT_FILL, AREA, DASHED_LINE, INK, LINE

   start, sweep = Angle(degrees=20), Angle(degrees=110)
   sector =       CircularSector(Point2D(0, 0), 80, start, sweep, stroke=LINE, fill=AREA, parent=canvas)
   segment =      CircularSegment(Point2D(190, 0), 80, start, sweep, stroke=LINE, fill=AREA, parent=canvas)

   for shape in (sector, segment):
     Circle(shape.Center, shape.Radius, stroke=DASHED_LINE, parent=canvas)
     Circle(shape.Center, 2.5, fill=INK, parent=canvas)
     Circle(shape.Centroid, 2.5, fill=ACCENT_FILL, parent=canvas)

.. seealso::

   :ref:`STRUCT/Cartesian2D/EllipticalGeometry2D`
      |rarr| Its base-class, the base-class of the round 2-dimensional shapes around a center.
   :ref:`STRUCT/Cartesian2D/CircularSector`
      |rarr| The pie slice between two radii.
   :ref:`STRUCT/Cartesian2D/CircularSegment`
      |rarr| The part of a circle between a chord and its arc.


.. _STRUCT/Cartesian2D/CircularSector:

CircularSector
==============

A :class:`~pyTooling.Cartesian2D.Shapes.CircularSector` (pie slice) is the part of a circle between two radii and the
arc connecting their ends. It is given by its center, its radius, the angle of its first radius and the sweep angle
to its second radius, counterclockwise.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Angle, Point2D
   from pyTooling.Cartesian2D.Shapes import CircularSector

   pie = CircularSector(Point2D(0, 0), 4, Angle.FromDegrees(0), Angle.FromDegrees(90))
   pie.EndAngle                       # Angle(degrees=90)
   pie.Area                           # 12.566...
   pie.Perimeter                      # 14.283..., the arc and both radii
   pie.BoundingBox                    # BoundingBox2D(0, 0, 4, 4)
   pie.Centroid                       # DerivedPoint2D(1.697..., 1.697...)

Its :attr:`~pyTooling.Cartesian2D.Shapes.CircularSector.Centroid` is a
:ref:`derived point <STRUCT/Cartesian2D/DerivedElements>` on the bisector, ``4 * r * sin(a / 2) / (3 * a)`` from the
center for the radius ``r`` and the sweep angle ``a`` in radians. The
:attr:`~pyTooling.Cartesian2D.Shapes.CircularSector.BoundingBox` is exact: it encloses the center, the arc's end points
and each point of the circle with the smallest or largest x- or y-coordinate, which the arc passes.

:meth:`~pyTooling.Cartesian2D.Shapes.CircularSector.FromPoints` creates a sector from its center and the end points of
its radii: the start point sets the radius and the start angle, the end point must have the same distance to the
center, compared with :func:`math.isclose`. The sector owns a copy of the center.

.. code-block:: Python

   pie = CircularSector.FromPoints(Point2D(0, 0), Point2D(0, 4), Point2D(4, 0))
   pie.StartAngle                     # Angle(degrees=90.0)
   pie.SweepAngle                     # Angle(degrees=270.0), counterclockwise from the start to the end point

A radius that isn't a number or an angle that isn't an :class:`~pyTooling.Cartesian2D.Angle` raises :exc:`TypeError`;
a radius of 0 or below and a sweep angle out of range 0..360 degrees raise :exc:`ValueError`.

.. seealso::

   :ref:`STRUCT/Cartesian2D/CircularArcGeometry2D`
      |rarr| Its base-class, holding the radius, the angles, the arc and the chord.
   :ref:`STRUCT/Cartesian2D/CircularSegment`
      |rarr| The part of a circle between a chord and its arc.


.. _STRUCT/Cartesian2D/CircularSegment:

CircularSegment
===============

A :class:`~pyTooling.Cartesian2D.Shapes.CircularSegment` is the part of a circle between a chord and the arc
connecting the chord's end points. Like a :ref:`circular sector <STRUCT/Cartesian2D/CircularSector>`, it is given by
the center and the radius of its circle, the start angle and the sweep angle of its arc, counterclockwise. The center
is outside the segment for a sweep angle below 180 degrees, on the chord at 180 degrees and inside above.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Angle, Point2D, LineSegment2D
   from pyTooling.Cartesian2D.Shapes import Circle, CircularSegment

   cap = CircularSegment(Point2D(0, 0), 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
   cap.Area                           # 1.141..., the quarter circle minus the triangle
   cap.Perimeter                      # 5.970..., the arc and the chord
   cap.BoundingBox                    # BoundingBox2D(0, 0, 2, 2)
   cap.Chord.Length                   # 2.828...

Its :attr:`~pyTooling.Cartesian2D.Shapes.CircularSegment.Area` is ``r ** 2 * (a - sin(a)) / 2`` for the radius ``r``
and the sweep angle ``a`` in radians. Its :attr:`~pyTooling.Cartesian2D.Shapes.CircularSegment.Centroid` is a
:ref:`derived point <STRUCT/Cartesian2D/DerivedElements>` on the bisector of the arc,
``4 * r * sin(a / 2) ** 3 / (3 * (a - sin(a)))`` from the center. The
:attr:`~pyTooling.Cartesian2D.Shapes.CircularSegment.BoundingBox` is exact: it encloses the arc, which ends at both end
points of the chord.

:meth:`~pyTooling.Cartesian2D.Shapes.CircularSegment.FromCircle` creates the segment a chord cuts off a
:ref:`circle <STRUCT/Cartesian2D/Circle>`. The chord's end points must be on the circle, compared with
:func:`math.isclose`. The arc runs counterclockwise from the chord's start point to its end point, so the segment is on
the right of the chord, seen from its start point; the reversed chord cuts off the other segment. A chord in another
frame than the circle raises :exc:`~pyTooling.Cartesian2D.NotInSameFrameError`.

.. code-block:: Python

   coin = Circle(Point2D(0, 0), 2)
   cap =  CircularSegment.FromCircle(coin, LineSegment2D(Point2D(2, 0), Point2D(0, 2)))
   cap.SweepAngle                     # Angle(degrees=90.0)
   rest = CircularSegment.FromCircle(coin, LineSegment2D(Point2D(0, 2), Point2D(2, 0)))
   rest.SweepAngle                    # Angle(degrees=270.0)

:meth:`~pyTooling.Cartesian2D.Shapes.CircularSegment.FromChord` creates the segment of a chord and its height, the
sagitta, like :meth:`Circle.FromChord <pyTooling.Cartesian2D.Shapes.Circle.FromChord>`: a positive height is on the left
of the chord, seen from its start point, a negative height on the right. The segment is on the side of its height, so
its arc runs counterclockwise from the chord's end point for a positive height. A height larger than half the chord's
length gives a segment larger than a half circle.

.. code-block:: Python

   upper = CircularSegment.FromChord(Point2D(-2, 0), Point2D(2, 0), 2)
   upper.StartAngle                   # Angle(degrees=0.0)
   upper.SweepAngle                   # Angle(degrees=180.0)
   lower = CircularSegment.FromChord(Point2D(-2, 0), Point2D(2, 0), -2)
   lower.StartAngle                   # Angle(degrees=180.0)

.. seealso::

   :ref:`STRUCT/Cartesian2D/CircularArcGeometry2D`
      |rarr| Its base-class, holding the radius, the angles, the arc and the chord.
   :ref:`STRUCT/Cartesian2D/CircularSector`
      |rarr| The pie slice between two radii.


.. _STRUCT/Cartesian2D/Annulus:

Annulus
=======

An :class:`~pyTooling.Cartesian2D.Shapes.Annulus` (ring) is the region between two concentric circles. It is given by
its center, its :attr:`~pyTooling.Cartesian2D.Shapes.Annulus.InnerRadius` and its
:attr:`~pyTooling.Cartesian2D.Shapes.Annulus.OuterRadius`, each a positive :class:`int` or :class:`float`; the outer
radius must be larger. It owns its center like a :ref:`circle <STRUCT/Cartesian2D/Circle>`, but it isn't one, so it
derives from :ref:`EllipticalGeometry2D <STRUCT/Cartesian2D/EllipticalGeometry2D>`, beside the circle.

The inner circle is a **hole**:

* :attr:`~pyTooling.Cartesian2D.Shapes.Annulus.Area` - the outer circle's area minus the hole's;
* :attr:`~pyTooling.Cartesian2D.Shapes.Annulus.Perimeter` - the length of both circles;
* :attr:`~pyTooling.Cartesian2D.Shapes.Annulus.Outline` - the outer circle, two semicircular arcs counterclockwise
  from the point right of the center, like a circle's outline. A path is one chain of segments, so it can't hold the
  hole: the outline's length is the outer circle's perimeter, its signed area the outer circle's area;
* :attr:`~pyTooling.Cartesian2D.Shapes.Annulus.BoundingBox` - the outer circle's box;
* the centroid is the center, as for a circle.

:attr:`~pyTooling.Cartesian2D.Shapes.Annulus.InnerCircle` and
:attr:`~pyTooling.Cartesian2D.Shapes.Annulus.OuterCircle` are :ref:`derived <STRUCT/Cartesian2D/DerivedElements>`
circles, :attr:`~pyTooling.Cartesian2D.Shapes.Annulus.Width` is the difference of the radii.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D
   from pyTooling.Cartesian2D.Shapes import Annulus

   ring = Annulus(Point2D(0, 0), 2, 3)
   ring.Width                         # 1
   ring.Area                          # 15.707..., 9 pi - 4 pi
   ring.Perimeter                     # 31.415..., 6 pi + 4 pi
   ring.BoundingBox                   # BoundingBox2D(-3, -3, 3, 3)
   ring.Outline.Length                # 18.849..., 6 pi: the outer circle

.. pytooling:canvas::
   :caption: An annulus and an annular sector with its centroid (orange).

   from DrawingStyles import ACCENT_FILL, AREA, INK, LINE

   ring =   Annulus(Point2D(0, 0), 40, 70, stroke=LINE, fill=AREA, parent=canvas)
   opened = AnnularSector(Point2D(170, 0), 40, 70, Angle(degrees=45), Angle(degrees=270), stroke=LINE, fill=AREA)
   canvas.AddChild(opened)

   for shape in (ring, opened):
     Circle(shape.Center, 2.5, fill=INK, parent=canvas)
   Circle(opened.Centroid, 2.5, fill=ACCENT_FILL, parent=canvas)

The renderers leave the hole free: SVG fills the path of both circles by the even-odd rule, TikZ by its
``even odd rule``, and matplotlib draws its own :class:`~matplotlib.patches.Annulus`.

.. seealso::

   :ref:`STRUCT/Cartesian2D/EllipticalGeometry2D`
      |rarr| Its base-class, the base-class of the round 2-dimensional shapes around a center.
   :ref:`STRUCT/Cartesian2D/AnnularSector`
      |rarr| The ring with an opening, between two radial lines.


.. _STRUCT/Cartesian2D/AnnularSector:

AnnularSector
=============

An :class:`~pyTooling.Cartesian2D.Shapes.AnnularSector` is the part of an :ref:`annulus <STRUCT/Cartesian2D/Annulus>`
between two radial lines: a ring with an opening, a "C shape". It is given by its center, its inner and outer radius,
and the start angle and the sweep angle of its arcs, like a :ref:`circular sector <STRUCT/Cartesian2D/CircularSector>`
(:class:`~pyTooling.Cartesian2D.Shapes.ArcAnglesMixin`). It derives from neither: an annular sector has two radii and
no hole, so it is a third shape beside them under
:ref:`EllipticalGeometry2D <STRUCT/Cartesian2D/EllipticalGeometry2D>`.

Its outline is one closed path: the outer arc counterclockwise, a radial line inwards, the inner arc back - clockwise -
and a radial line outwards. Its :attr:`~pyTooling.Cartesian2D.Shapes.AnnularSector.Area` is the outer circular
sector's minus the inner one's, its :attr:`~pyTooling.Cartesian2D.Shapes.AnnularSector.Perimeter` the length of both
arcs and both radial lines. :attr:`~pyTooling.Cartesian2D.Shapes.AnnularSector.InnerArc`,
:attr:`~pyTooling.Cartesian2D.Shapes.AnnularSector.OuterArc` and
:attr:`~pyTooling.Cartesian2D.Shapes.AnnularSector.Centroid` are
:ref:`derived elements <STRUCT/Cartesian2D/DerivedElements>`; the centroid lies on the bisector,
``4 * sin(a / 2) * (R ** 3 - r ** 3) / (3 * a * (R ** 2 - r ** 2))`` from the center, the centroids of both circular
sectors weighted by their areas.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Angle, Point2D
   from pyTooling.Cartesian2D.Shapes import AnnularSector

   c = AnnularSector(Point2D(0, 0), 2, 3, Angle(degrees=45), Angle(degrees=270))
   c.Width                            # 1
   c.Area                             # 11.780..., (9 - 4) * 3 pi / 2 / 2
   c.BoundingBox                      # BoundingBox2D(-3, -3, 2.121..., 3), the opening points right
   c.Centroid                         # DerivedPoint2D(-0.760..., 0.0)

.. seealso::

   :ref:`STRUCT/Cartesian2D/Annulus`
      |rarr| The ring without an opening.
   :ref:`STRUCT/Cartesian2D/CircularSector`
      |rarr| The pie slice between two radii.


.. _STRUCT/Cartesian2D/EllipticalArcGeometry2D:

EllipticalArcGeometry2D
=======================

.. class-tree:: pyTooling.Cartesian2D.Shapes.EllipticalArcGeometry2D
   :ancestors: pyTooling.Cartesian2D.Shapes.EllipticalGeometry2D
   :mixins:

:class:`~pyTooling.Cartesian2D.Shapes.EllipticalArcGeometry2D` is the abstract base-class of the closed shapes bounded
by an arc of an ellipse: an :ref:`elliptical sector <STRUCT/Cartesian2D/EllipticalSector>` and an
:ref:`elliptical segment <STRUCT/Cartesian2D/EllipticalSegment>`. Its ellipse is given
like an :ref:`ellipse <STRUCT/Cartesian2D/Ellipse>`: a center, a
:attr:`~pyTooling.Cartesian2D.Shapes.EllipticalArcGeometry2D.FirstRadius`, a
:attr:`~pyTooling.Cartesian2D.Shapes.EllipticalArcGeometry2D.SecondRadius` and the keyword-only ``axisDirection`` of
the first axis, normalized to :attr:`~pyTooling.Cartesian2D.Shapes.EllipticalArcGeometry2D.AxisDirection`. It isn't an
ellipse, so it derives from :ref:`EllipticalGeometry2D <STRUCT/Cartesian2D/EllipticalGeometry2D>`, beside it.

The angles (:class:`~pyTooling.Cartesian2D.Shapes.ArcAnglesMixin`) are plain :ref:`angles <STRUCT/Cartesian2D/Angle>`,
read as **parametric angles** (eccentric anomalies) ``t`` relative to the first axis: the arc's point at ``t`` is
``center + cos(t) * u + sin(t) * v`` for the semi-axes ``u`` and ``v``, as for TikZ's elliptical ``arc``. For equal
radii, they are the angles of a circular arc relative to the first axis. A
direction reversed by the normalization, by mirroring or by rotating turns the start angle by 180 degrees, so the shape
stays where it is.

Its :attr:`~pyTooling.Cartesian2D.Shapes.EllipticalArcGeometry2D.Arc` is a derived
:ref:`elliptical arc segment <STRUCT/Cartesian2D/EllipticalArcSegment2D>` with the shape's ellipse, running
counterclockwise from the start to the end angle, and
:attr:`~pyTooling.Cartesian2D.Shapes.EllipticalArcGeometry2D.Chord` is a derived line segment. The
:ref:`outline <STRUCT/Cartesian2D/Outline>` traces the arc as an elliptical arc segment too. Its
:attr:`~pyTooling.Cartesian2D.Shapes.EllipticalArcGeometry2D.ArcLength` is integrated numerically. The bounding box is
exact: it encloses the points of the ellipse with the smallest or largest x- or y-coordinate, which the arc passes.

.. pytooling:canvas::
   :caption: An elliptical sector and an elliptical segment from the parametric angles 20 to 130 degrees, with their
             centroids (orange).

   from DrawingStyles import ACCENT_FILL, AREA, DASHED_LINE, INK, LINE

   start, sweep = Angle(degrees=20), Angle(degrees=110)
   sector =       EllipticalSector(Point2D(0, 0), 90, 50, start, sweep, stroke=LINE, fill=AREA, parent=canvas)
   segment =      EllipticalSegment(Point2D(200, 0), 90, 50, start, sweep, stroke=LINE, fill=AREA, parent=canvas)

   for shape in (sector, segment):
     Ellipse(shape.Center, 90, 50, stroke=DASHED_LINE, parent=canvas)
     Circle(shape.Center, 2.5, fill=INK, parent=canvas)
     Circle(shape.Centroid, 2.5, fill=ACCENT_FILL, parent=canvas)

.. seealso::

   :ref:`STRUCT/Cartesian2D/Ellipse`
      |rarr| The round shape with two radii, given the same way.
   :ref:`STRUCT/Cartesian2D/CircularArcGeometry2D`
      |rarr| The base-class of the shapes bounded by an arc of a circle.


.. _STRUCT/Cartesian2D/EllipticalSector:

EllipticalSector
================

An :class:`~pyTooling.Cartesian2D.Shapes.EllipticalSector` is the part of an ellipse between two lines from its center
and the arc connecting their ends: an elliptical pie slice. It is the image of a circular sector of radius 1 with the
same angles under the map onto the ellipse, which multiplies areas by the product of the radii and keeps centroids:

* :attr:`~pyTooling.Cartesian2D.Shapes.EllipticalSector.Area` - ``a * b * w / 2`` for the radii ``a`` and ``b`` and the
  sweep angle ``w`` in radians, exact;
* :attr:`~pyTooling.Cartesian2D.Shapes.EllipticalSector.Centroid` - a derived point, the image of the circular
  sector's centroid;
* :attr:`~pyTooling.Cartesian2D.Shapes.EllipticalSector.Perimeter` - the numerical arc length plus both lines from
  the center.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Angle, Point2D, Vector2D
   from pyTooling.Cartesian2D.Shapes import EllipticalSector

   quarter = Angle(degrees=90)
   pie =     EllipticalSector(Point2D(0, 0), 4, 2, Angle(degrees=0), quarter)
   pie.Area                           # 6.283..., 4 * 2 * pi / 2 / 2
   pie.ArcLength                      # 4.844...
   pie.BoundingBox                    # BoundingBox2D(0, 0, 4, 2)
   pie.Centroid                       # DerivedPoint2D(1.697..., 0.848...)
   pie.Arc                            # EllipticalArcSegment2D((4, 0), (0, 2), (0, 0), 4, 2)

   back = EllipticalSector(Point2D(0, 0), 4, 2, Angle(degrees=0), quarter, axisDirection=Vector2D(-1, 0))
   back.AxisDirection                 # (1, 0), normalized
   back.StartAngle                    # Angle(degrees=180), so the arc still starts at (-4, 0)

.. seealso::

   :ref:`STRUCT/Cartesian2D/EllipticalArcGeometry2D`
      |rarr| Its base-class, holding the ellipse, the angles, the arc and the chord.
   :ref:`STRUCT/Cartesian2D/CircularSector`
      |rarr| The pie slice of a circle.


.. _STRUCT/Cartesian2D/EllipticalSegment:

EllipticalSegment
=================

An :class:`~pyTooling.Cartesian2D.Shapes.EllipticalSegment` is the part of an ellipse between a chord and the arc
connecting the chord's end points. It is given like an :ref:`elliptical sector <STRUCT/Cartesian2D/EllipticalSector>`,
and it is the image of a circular segment of radius 1 under the map onto the ellipse:

* :attr:`~pyTooling.Cartesian2D.Shapes.EllipticalSegment.Area` - ``a * b * (w - sin(w)) / 2``, exact;
* :attr:`~pyTooling.Cartesian2D.Shapes.EllipticalSegment.Centroid` - a derived point, the image of the circular
  segment's centroid;
* :attr:`~pyTooling.Cartesian2D.Shapes.EllipticalSegment.Perimeter` - the numerical arc length plus the chord.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Angle, Point2D
   from pyTooling.Cartesian2D.Shapes import Ellipse, EllipticalSegment

   cap = EllipticalSegment(Point2D(0, 0), 4, 2, Angle(degrees=0), Angle(degrees=90))
   cap.Area                           # 2.283..., 2 pi - 4
   cap.BoundingBox                    # BoundingBox2D(0, 0, 4, 2)
   cap.Centroid                       # DerivedPoint2D(2.336..., 1.168...)
   cap.Arc                            # EllipticalArcSegment2D((4, 0), (0, 2), (0, 0), 4, 2)

:meth:`~pyTooling.Cartesian2D.Shapes.EllipticalSegment.FromEllipse` creates the segment of an
:ref:`ellipse <STRUCT/Cartesian2D/Ellipse>` between two parametric angles: the segment takes the ellipse's center, radii
and direction of the first axis, and owns a copy of the center.

.. code-block:: Python

   egg = Ellipse(Point2D(0, 0), 4, 2)
   cap = EllipticalSegment.FromEllipse(egg, Angle(degrees=0), Angle(degrees=90))
   cap.Area                           # 2.283..., 2 pi - 4

Its outline is the :attr:`~pyTooling.Cartesian2D.Shapes.EllipticalArcGeometry2D.Arc`, an
:ref:`elliptical arc segment <STRUCT/Cartesian2D/EllipticalArcSegment2D>`, and the chord back, from the arc's start
point.

.. seealso::

   :ref:`STRUCT/Cartesian2D/EllipticalArcGeometry2D`
      |rarr| Its base-class, holding the ellipse, the angles, the arc and the chord.
   :ref:`STRUCT/Cartesian2D/CircularSegment`
      |rarr| The segment of a circle.


.. _STRUCT/Cartesian2D/Path:

Path
====

.. class-tree:: pyTooling.Cartesian2D.Shapes.Path
   :mixins:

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
:attr:`~pyTooling.Cartesian2D.Shapes.Path.Length` sums the edges' lengths, an elliptical arc's and a Bezier curve's
computed numerically. A closed path's :attr:`~pyTooling.Cartesian2D.Shapes.Path.SignedArea` is the enclosed area,
positive if the path runs counterclockwise (y-axis up), negative if clockwise. Moving or mirroring a path moves or
mirrors each joint once and the edges' other points; a mirrored arc reverses its direction. A copy shares its copied
joints between its edges, like the original. The point, the direction and the normal at a fraction of the path's length
are described with the :ref:`outlines <STRUCT/Cartesian2D/Outline>`.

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

.. pytooling:canvas::
   :caption: The open path ``wire`` of the example and its joints.

   from DrawingStyles import INK, LINE

   wire = Path(
     (Shapes.LineSegment2D(Point2D(0, 0), Point2D(120, 0)), ),
     stroke=LINE, parent=canvas
   )
   wire.AppendSegment(Shapes.ArcSegment2D(Point2D(120, 0), Point2D(120, 120), height=-60))
   wire.PrependSegment(Shapes.LineSegment2D(Point2D(-60, 0), Point2D(0, 0)))

   for point in wire.Points:
     Circle(point, 2.5, fill=INK, parent=canvas)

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
   :ref:`STRUCT/Cartesian2D/CornerCutting`
      |rarr| A polyline's corners rounded, smoothed or chamfered.


.. _STRUCT/Cartesian2D/CornerCutting:

Corner Cutting
==============

A corner form (:class:`~pyTooling.Cartesian2D.Corner`) replaces a corner of a polyline or a polygon by a segment,
which starts on the edge leading into the corner and ends on the edge leading out of it; the rest of each edge stays a
line segment. A corner form is a value: it can't be changed after creation, compares by its class and size, and can be
shared by any number of corners.

* :class:`~pyTooling.Cartesian2D.ArcCorner` - rounds the corner by an exact :class:`~pyTooling.Cartesian2D.ArcSegment2D`
  of a radius, which touches both edges ``radius * tan(angle / 2)`` away from the corner, at a right angle the radius
  itself, where ``angle`` is the angle the edges turn by.
* :class:`~pyTooling.Cartesian2D.BezierCorner` - cuts the corner by a
  :class:`~pyTooling.Cartesian2D.CubicBezierSegment2D`, whose control points are on the edges, so it joins both edges
  in their directions. A finite radius approximates the arc of an :class:`~pyTooling.Cartesian2D.ArcCorner`; the
  default radius ``math.inf`` cuts from the midpoint of the incoming edge to the midpoint of the outgoing edge, so a
  polyline becomes a smooth curve through the midpoints of its edges.
* :class:`~pyTooling.Cartesian2D.ChamferCorner` - cuts the corner by a straight line (a chamfer), a distance before
  and after the corner.

A corner form is limited to half the shorter of its corner's two edges: an arc gets a smaller radius, a chamfer a
shorter distance, so the forms of two neighboring corners never overlap. A corner on a straight line through its
neighbors, a corner where the edges turn back, and a corner next to an edge without length stay sharp. The size is
checked like other lengths: ``None`` raises :exc:`ValueError`, a type other than :class:`int` or :class:`float`
:exc:`TypeError`, a size that isn't positive :exc:`ValueError`, and an infinite radius or distance :exc:`ValueError`,
except for the smooth :class:`~pyTooling.Cartesian2D.BezierCorner`.

:meth:`Polyline.CutCorners <pyTooling.Cartesian2D.Shapes.Polyline.CutCorners>` and
:meth:`Polygon.CutCorners <pyTooling.Cartesian2D.Shapes.Polygon.CutCorners>` take a mapping of corner forms by the
index of their point in :attr:`~pyTooling.Cartesian2D.Shapes.Path.Points` and return a new geometric
:ref:`path <STRUCT/Cartesian2D/Path>`. The corners of an open polyline are its inner points, ``1`` up to the second to
last point; those of a closed polyline and of a polygon are all its points, from ``0``. Key ``None`` gives the form of
every corner not named, value ``None`` keeps a corner sharp: ``{None: ArcCorner(5)}`` rounds every corner, as
:meth:`CutAllCorners(ArcCorner(5)) <pyTooling.Cartesian2D.Shapes.Polygon.CutAllCorners>` does. An index out of range
raises :exc:`ValueError`. A polygon's path is closed and starts at the end of the first corner's segment.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D, ArcCorner, BezierCorner, ChamferCorner
   from pyTooling.Cartesian2D.Shapes import Polyline

   route =   Polyline((Point2D(0, 0), Point2D(40, 0), Point2D(40, 30), Point2D(80, 30)))
   rounded = route.CutCorners({1: ArcCorner(10), 2: ArcCorner(10)})       # line, arc, line, arc, line
   smooth =  route.CutCorners({1: BezierCorner(), 2: BezierCorner()})     # line, curve, curve, line
   mixed =   route.CutCorners({1: ChamferCorner(10)})                     # line, line, line, line

.. pytooling:canvas::
   :caption: A polyline (dashed), its corners cut by an arc corner of radius 15, a smooth Bezier corner, a chamfer
             corner of 15, and the three forms mixed.

   from DrawingStyles import ACCENT, DASHED_LINE

   route = Polyline((Point2D(0, 0), Point2D(60, 0), Point2D(60, 50), Point2D(120, 50), Point2D(120, 0)))
   for column, corners in enumerate((
     {1: ArcCorner(15), 2: ArcCorner(15), 3: ArcCorner(15)},
     {1: BezierCorner(), 2: BezierCorner(), 3: BezierCorner()},
     {1: ChamferCorner(15), 2: ChamferCorner(15), 3: ChamferCorner(15)},
     {1: ArcCorner(15), 2: BezierCorner(), 3: ChamferCorner(15)}
   )):
     group = Group2D(Offset2D(column * 150, 0), parent=canvas)
     Polyline(route.Points, stroke=DASHED_LINE, parent=group)
     Path(route.CutCorners(corners).Segments, stroke=Stroke(2, ACCENT), parent=group)

.. seealso::

   :ref:`STRUCT/Cartesian2D/Polyline`
      |rarr| The path of line segments, whose corners are cut.
   :ref:`STRUCT/Cartesian2D/CorneredPolygon`
      |rarr| The polygon keeping a corner form per corner.
   :ref:`STRUCT/Cartesian2D/BezierSegment2D`
      |rarr| The cubic Bezier curves of a Bezier corner.


.. _STRUCT/Cartesian2D/Outline:

Outline
=======

Every shape traces its outline as a :ref:`path <STRUCT/Cartesian2D/Path>`:
:attr:`~pyTooling.Cartesian2D.Shapes.Shape.Outline` returns a new geometric path in the shape's frame, without parent,
ports and values. It is computed on every access, so it follows a shape, which was moved or mirrored. Its start point
and orientation depend on the shape; *counterclockwise* means with the y-axis pointing up:

* polygon, trapezium, rectangle, square - a closed :ref:`polyline <STRUCT/Cartesian2D/Polyline>` through the corners.
  It starts at the first corner and runs in the order the corners are given, counterclockwise or clockwise;
* cornered polygon - a closed path of line segments and the corners' segments. It starts at the end of the first
  corner's segment, or at the first corner, if it stays sharp, and runs in the order the corners are given;
* circle - a closed path of two semicircular :class:`~pyTooling.Cartesian2D.ArcSegment2D`. It starts at the point
  right of the center, in the positive x-direction, and runs counterclockwise;
* ellipse - a closed path of four :class:`~pyTooling.Cartesian2D.CubicBezierSegment2D`, one per quarter. It starts at
  the end of the :attr:`~pyTooling.Cartesian2D.Shapes.Ellipse.FirstAxis` and runs counterclockwise. The curves are an
  approximation: their control points are at ``kappa = 4 * (sqrt(2) - 1) / 3`` (about 0.5523) of the semi-axes from
  the curves' end points. They pass the ends of the axes and deviate from the ellipse by at most 0.03 % of the larger
  radius;
* circular sector - a closed path of a :class:`~pyTooling.Cartesian2D.LineSegment2D`, an
  :class:`~pyTooling.Cartesian2D.ArcSegment2D` and a :class:`~pyTooling.Cartesian2D.LineSegment2D`. It starts at the
  center and runs counterclockwise: along the first radius, the arc and the second radius;
* annular sector - a closed path of the outer :class:`~pyTooling.Cartesian2D.ArcSegment2D`, a
  :class:`~pyTooling.Cartesian2D.LineSegment2D` inwards, the inner arc and a line segment outwards. It starts at the
  outer arc's start point and runs counterclockwise, the inner arc clockwise;
* elliptical sector - a closed path of a :class:`~pyTooling.Cartesian2D.LineSegment2D`, an
  :class:`~pyTooling.Cartesian2D.EllipticalArcSegment2D` and a :class:`~pyTooling.Cartesian2D.LineSegment2D`. It
  starts at the center and runs counterclockwise: along the first line, the arc and the second line;
* elliptical segment - a closed path of an :class:`~pyTooling.Cartesian2D.EllipticalArcSegment2D` and a
  :class:`~pyTooling.Cartesian2D.LineSegment2D`. It starts at the arc's start point and runs counterclockwise: along
  the arc and back along the chord;
* annulus - the outer circle, like a circle's outline; the hole is no part of it;
* circular segment - a closed path of an :class:`~pyTooling.Cartesian2D.ArcSegment2D` and a
  :class:`~pyTooling.Cartesian2D.LineSegment2D`. It starts at the arc's start point and runs counterclockwise: along
  the arc and back along the chord;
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
segments and circular arcs are exact; an elliptical arc's length is integrated by Gauss-Legendre quadrature, a Bezier
curve's by adaptive Gauss-Legendre quadrature, and the position on the curve is found by Newton's method: a point's
distance along the curve differs from the exact one by less than 1e-9 of the curve's length. A fraction out of range
0..1 raises :exc:`ValueError`, a path without length :exc:`~pyTooling.Exceptions.InvalidOperationError`.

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

.. pytooling:canvas::
   :caption: Points and normals along an open polyline and along a circle's outline.
   :show-code:

   pen =    Stroke(1, CurrentColor())
   ink =    Fill(CurrentColor())
   normal = Stroke(1, RGBAColor(230, 120, 30))

   wire =   Polyline((Point2D(0, 0), Point2D(120, 0), Point2D(120, 90)), stroke=pen, parent=canvas)
   circle = Circle(Point2D(220, 45), 45, stroke=pen, parent=canvas)

   for path, count in ((wire, 5), (circle.Outline, 8)):
     for index in range(count):
       fraction = (index + 0.5) / count if path is wire else index / count
       point =    path.PointAtFraction(fraction)
       LineSegment2D(point, point + path.NormalAtFraction(fraction) * 20, stroke=normal, parent=canvas)
       Circle(point, 2.5, fill=ink, parent=canvas)

   Circle(wire.Points[0], 2.5, fill=ink, parent=canvas)
   Text(Point2D(-6, -4), "start", alignment=TextAlignment.Right, fill=ink, parent=canvas)

:meth:`Port.FromOutline() <pyTooling.Cartesian2D.Shapes.Port.FromOutline>` places a
:ref:`port <STRUCT/Cartesian2D/Port>` at a position along a shape's outline.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Path`
      |rarr| The chain of segments an outline is.
   :ref:`STRUCT/Cartesian2D/Port`
      |rarr| The named points of a shape, placed on its outline by a fraction of its length.


.. _STRUCT/Cartesian2D/DerivedElements:

Derived Elements
================

A *derived element* is a segment, a circle or a point computed from a shape, like a triangle's
:meth:`~pyTooling.Cartesian2D.Shapes.Triangle.Altitude`, a square's
:attr:`~pyTooling.Cartesian2D.Shapes.Square.Incircle` or a polygon's
:attr:`~pyTooling.Cartesian2D.Shapes.Polygon.Centroid`. A point is a
:ref:`DerivedPoint2D <STRUCT/Cartesian2D/DerivedPoint2D>`. The shape creates each on its first access and keeps it,
so later accesses return the same element (:class:`~pyTooling.Cartesian2D.Shapes.DerivedElementsMixin`). It has no
parent and references the shape as its :attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`.

It moves, mirrors and rotates with the shape - also when a group mirrors the shape. Changed on its own, a derived
element disconnects: its source becomes ``None``, it stays where it is, and the next access creates a new one. A
segment or circle disconnects, when it is moved, mirrored or rotated, or added to a group; a point, when a coordinate is
assigned, by ``+=`` and ``-=``, or when it becomes owned by another element. A copy of the shape has its own derived
elements, a copy of a derived element has no source.

.. code-block:: Python

   from pyTooling.Cartesian2D        import Point2D, Offset2D
   from pyTooling.Cartesian2D.Shapes import Triangle

   triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3))
   incircle = triangle.Incircle

   triangle.Move(Offset2D(10, 0))   # incircle.Center is (11.0, 1.0), triangle.Incircle is incircle
   incircle.MirrorX()               # incircle.DerivedFrom is None, triangle.Incircle is a new circle

A derived class keeps its base-class' derived elements: a rectangle has the polygon's centroid and edge midpoints, the
trapezium's diagonals and their intersection, and its own circumcircle.

.. seealso::

   :ref:`STRUCT/Cartesian2D/DerivedPoint2D`
      |rarr| The point a shape derives.
   :ref:`STRUCT/Cartesian2D/Triangle`
      |rarr| The altitudes, the incircle and the circumcircle.


.. _STRUCT/Cartesian2D/Groups:

Groups
******

The groups live in :mod:`pyTooling.Cartesian2D.Groups`. A group places shapes, segments and other groups at an
offset, so a drawing is built from parts that are positioned as a whole.


.. _STRUCT/Cartesian2D/Element2D:

Element2D
=========

.. class-tree:: pyTooling.Cartesian2D.Element2D
   :descendants: 1
   :modules:     pyTooling.Cartesian2D
                 pyTooling.Cartesian2D.Shapes
                 pyTooling.Cartesian2D.Groups
   :mixins:

:class:`~pyTooling.Cartesian2D.Element2D` is the abstract base-class of everything a group or canvas can hold: shapes,
segments and groups. An element belongs to at most one group or canvas, its
:attr:`~pyTooling.Cartesian2D.Element2D.Parent`, and offers:

* :attr:`~pyTooling.Cartesian2D.Element2D.BoundingBox` in its frame and
  :attr:`~pyTooling.Cartesian2D.Element2D.AbsoluteBoundingBox` relative to the origin;
* :meth:`~pyTooling.Cartesian2D.Element2D.Move`, shifting it in its frame;
* :meth:`~pyTooling.Cartesian2D.Element2D.Rotate`, turning it about a point in its frame;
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
:attr:`~pyTooling.Cartesian2D.Element2D.DerivedFrom`. ``Move``, ``Rotate``, the ``Mirror`` methods and assigning a
parent disconnect it from its source - see :ref:`STRUCT/Cartesian2D/DerivedElements`.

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
:func:`copy.deepcopy` uses deep copies of the children. The copy of a group has no parent and the same rotation,
identifier, CSS classes and tooltip.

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

.. pytooling:canvas::
   :caption: A group at an offset, rotated by 30 degrees (dashed: not rotated), and its x-axis (orange).
   :show-code:

   pen =  Stroke(1, CurrentColor())
   aux =  Stroke(1, CurrentColor(), LineStyle.Dashed)
   axis = Stroke(1, RGBAColor(230, 120, 30))

   for rotation, stroke, fill in ((0, aux, None), (30, pen, Fill(RGBAColor(70, 130, 180, 0.3)))):
     group = Group2D(Offset2D(60, 20), rotation=rotation, parent=canvas)
     Rectangle(Point2D(0, 0), Point2D(80, 0), Point2D(80, 30), Point2D(0, 30), stroke=stroke, fill=fill, parent=group)
     LineSegment2D(Point2D(0, 0), Point2D(110, 0), stroke=axis, parent=group)

   LineSegment2D(Point2D(0, 0), Point2D(60, 20), stroke=aux, parent=canvas)
   for point in (Point2D(0, 0), Point2D(60, 20)):
     Circle(point, 2.5, fill=Fill(CurrentColor()), parent=canvas)

:meth:`~pyTooling.Cartesian2D.Element2D.Rotate` turns a single element in place, about a ``center`` in the element's
frame - by default the center of its bounding box - and returns the element. A shape or segment rewrites its
coordinates: its points, a curve's control points, an ellipse's direction, and its ports' offsets, directions and
markers turn; a shape's derived elements turn along. A group turns its offset and adds the angle to its rotation, its
children keep their coordinates. A text turns its position and its glyphs
(:attr:`~pyTooling.Cartesian2D.Drawing.Text.Rotation`). A multiple of 90 is exact here too.

.. code-block:: Python

   from pyTooling.Cartesian2D import Point2D, LineSegment2D

   segment = LineSegment2D(Point2D(1, 2), Point2D(3, 2))
   segment.Rotate(90, Point2D(0, 0))  # (-2, 1) -> (-2, 3)
   segment.Rotate(90)                 # about its center (-2, 2): (-1.0, 2.0) -> (-3.0, 2.0)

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
  shape or segment is rotated by the difference of both rotations - exactly for multiples of 90 -, a group changes its
  rotation. A text is rotated too: its glyphs keep their absolute direction.
* :meth:`~pyTooling.Cartesian2D.Element2D.AlignTo` moves an element in a rotated group along the absolute axes.
* :meth:`~pyTooling.Cartesian2D.Groups.Group2D.DistributeX` and
  :meth:`~pyTooling.Cartesian2D.Groups.Group2D.DistributeY` distribute along the axes of the group or canvas
  holding the children.

A :class:`~pyTooling.Cartesian2D.Groups.Canvas2D` has a :attr:`~pyTooling.Cartesian2D.Groups.Canvas2D.Rotation` too
(keyword-only parameter ``rotation``): it rotates the whole drawing about the origin, see
:ref:`STRUCT/Cartesian2D/Canvas2D`.


.. _STRUCT/Cartesian2D/Group2D/SVG:

Identifier, CSS Classes and Tooltip
-----------------------------------

A group can have an identifier, CSS classes and a tooltip, given by keyword-only parameters. They are for an SVG image:
a script or a stylesheet finds the group in the image, and a browser shows the tooltip, when the mouse is over a shape
of the group. Only the :ref:`SVG renderer <RENDER/Cartesian2D/SVG/Groups>` writes them, the other renderers ignore them.

.. list-table::
   :header-rows: 1
   :widths: 20 20 60

   * - Parameter
     - Property
     - Value
   * - ``identifier``
     - :attr:`~pyTooling.Cartesian2D.Groups.Group2D.Identifier`
     - A name, which no other group of the drawing has.
   * - ``cssClasses``
     - :attr:`~pyTooling.Cartesian2D.Groups.Group2D.CSSClasses`
     - One or more names. Many groups can have the same class.
   * - ``tooltip``
     - :attr:`~pyTooling.Cartesian2D.Groups.Group2D.Tooltip`
     - A text of one or more lines.

An identifier or a class name starts with a letter (``A`` to ``Z``, ``a`` to ``z``) or an underscore, followed by
letters, digits, underscores and hyphens. Another name raises :exc:`ValueError`, like an empty tooltip or a tooltip
with control characters.

A shape has none of them: put it into a group. So a bar with a tooltip is a group with one shape:

.. pytooling:canvas::
   :caption: Move the mouse over a bar to see its tooltip.
   :show-code:

   canvas = Canvas2D(YAxisDirection.Down)
   for number, (name, begin, end, color) in enumerate((
     ("Unit testing",  0,  120, RGBAColor(153, 238, 153)),
     ("Documentation", 40, 220, RGBAColor(170, 200, 255)),
     ("Release",       220, 260, RGBAColor(255, 205, 140))
   )):
     top = number * 24
     bar = Rectangle(
       Point2D(begin, top), Point2D(end, top), Point2D(end, top + 16), Point2D(begin, top + 16),
       stroke=Stroke(1, CurrentColor()),
       fill=Fill(color)
     )
     canvas.AddChild(Group2D(
       children=(bar, ),
       identifier=f"example-bar-{number}",
       cssClasses=("example-bar", ),
       tooltip=f"{name}\nBegin: {begin} s\nEnd: {end} s"
     ))

A copied group has the same identifier, CSS classes and tooltip. To draw a group several times, create it without an
identifier, and put each copy into a group with its own identifier.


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

A port is a :class:`~pyTooling.Cartesian2D.Shapes.Decoration`, like a :ref:`label <STRUCT/Cartesian2D/Label>`: the
abstract base-class of an item attached to a shape or group. A decoration has an
:attr:`~pyTooling.Cartesian2D.Shapes.Decoration.ID`, a read-only parent, a computed
:attr:`~pyTooling.Cartesian2D.Shapes.Decoration.Position`, and is the frame of what it draws, placed by
:attr:`~pyTooling.Cartesian2D.Shapes.Decoration.AbsoluteOffset` and
:attr:`~pyTooling.Cartesian2D.Shapes.Decoration.AbsoluteRotation`; it moves, mirrors and rotates with its shape or
group, and a copy has no parent.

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
| Circle, ellipse, sectors, segment, annulus  | the center                               |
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
cross. The port owns it, and the marker's coordinates are relative to the port's position. It can also be a
:class:`~pyTooling.Cartesian2D.Drawing.Marker`, like an arrowhead at the end of a line: any number of ports can share
it, and it is drawn in the direction of each, see :ref:`STRUCT/Cartesian2D/PortMarkers`. A
:ref:`renderer <RENDER/Cartesian2D>` draws the markers of a shape's ports after the shape, and those of a group's ports
inside the group, after its children.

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

.. pytooling:canvas::
   :caption: Ports with square markers and their directions (orange): at an offset on a rectangle, and spread on a
             circle's outline.
   :show-code:

   pen =    Stroke(1, CurrentColor())
   area =   Fill(RGBAColor(70, 130, 180, 0.3))
   accent = Stroke(1, RGBAColor(230, 120, 30))

   def marker():
     corners = (Point2D(-3, -3), Point2D(3, -3), Point2D(3, 3), Point2D(-3, 3))
     return Square(*corners, stroke=pen, fill=Fill(CurrentColor()))

   box = Rectangle(Point2D(0, 0), Point2D(0, 40), Point2D(80, 40), Point2D(80, 0), stroke=pen, fill=area, parent=canvas)
   Shapes.Port("west", Offset2D(0, 20), direction=Vector2D(-1, 0), marker=marker(), parent=box)
   Shapes.Port("east", Offset2D(80, 20), direction=Vector2D(1, 0), marker=marker(), parent=box)

   circle = Circle(Point2D(170, 20), 30, stroke=pen, fill=area, parent=canvas)
   for index in range(6):
     Shapes.Port.FromOutline(index, circle, index / 6, marker=marker())

   for shape in (box, circle):
     for port in shape.Ports.values():
       position = port.AbsolutePosition
       LineSegment2D(position + port.Direction * 3, position + port.Direction * 20, stroke=accent, parent=canvas)

A marker isn't part of the geometry: :attr:`~pyTooling.Cartesian2D.Element2D.BoundingBox` - the *object bounding box*
of :term:`SVG` 2 - doesn't include it, so a marker doesn't move an alignment or a mirror axis.
:attr:`~pyTooling.Cartesian2D.Element2D.DecoratedBoundingBox` - SVG's *decorated bounding box* - does: a shape's or
group's box is united with its markers' boxes, a group's and canvas' with its children's decorated boxes.

The stroke of a drawable element belongs to the decorated bounding box, too: it's drawn centered on the line or outline,
so it adds half its width on each side. A renderer draws this area by default, so thick outlines aren't cut off. The tip
of a corner with an acute angle can lie outside of it; the renderer's parameter ``margin`` adds space for it.

A copy of a shape or group, also by :func:`copy.copy` and :func:`copy.deepcopy`, holds copies of its ports, and so does
a shape converted into another one, like a polygon into a polyline. :meth:`~pyTooling.Cartesian2D.Shapes.Port.Copy`
copies a single port, without a parent and with a copy of its marker.

.. seealso::

   :ref:`STRUCT/Cartesian2D/Shape`
      |rarr| The base-class of the shapes, which have ports.
   :ref:`STRUCT/Cartesian2D/Group2D`
      |rarr| The group of elements, which has ports too.


.. _STRUCT/Cartesian2D/Label:

Labels
******

A label is a text attached to a :ref:`shape <STRUCT/Cartesian2D/Shape>` or a :ref:`group <STRUCT/Cartesian2D/Group2D>`,
like the name of a box in a diagram. Shapes and groups share the labels through
:class:`~pyTooling.Cartesian2D.Shapes.LabelsMixin`: :attr:`~pyTooling.Cartesian2D.Shapes.LabelsMixin.Labels` is a
dictionary of the labels by their :attr:`~pyTooling.Cartesian2D.Shapes.Label.ID`, or ``None``, if there are no labels,
like :attr:`~pyTooling.Cartesian2D.Shapes.PortsMixin.Ports`. An ID is any hashable value, like ``"name"``.

A label is added like a :ref:`port <STRUCT/Cartesian2D/Port>`:

* created with the shape or group as parameter ``parent``, or
* given to the initializer of the shape or group in parameter ``labels``, which every shape class and
  :class:`~pyTooling.Cartesian2D.Groups.Group2D` take.

A label belongs to one shape or group: a label of another one raises :exc:`~pyTooling.Cartesian2D.AlreadyOwnedError`,
a second label with the same ID :exc:`~pyTooling.Cartesian2D.DuplicateLabelError`. A label's
:attr:`~pyTooling.Cartesian2D.Shapes.Label.Parent` is read-only.

:class:`~pyTooling.Cartesian2D.Shapes.Label` is the abstract base-class of the labels, a
:class:`~pyTooling.Cartesian2D.Shapes.Decoration` like a port. A label owns a
:class:`~pyTooling.Cartesian2D.Drawing.Text` (:attr:`~pyTooling.Cartesian2D.Shapes.Label.Text`) and is its frame: the
font, the fill and the lines are those of the text, and the text's position is the label's
:attr:`~pyTooling.Cartesian2D.Shapes.Label.Offset` from its :attr:`~pyTooling.Cartesian2D.Shapes.Label.Position`. So
``Text(Point2D(20, 10), "x")`` shifts the text by ``(20, 10)`` after the placement; the offset turns with the label.

An :class:`~pyTooling.Cartesian2D.Shapes.AreaLabel` is placed by an
:class:`~pyTooling.Cartesian2D.Shapes.AreaLabelPlacement` (default ``Center``) at the bounding box of its shape or
group:

+--------------------------------------------------+-----------------------------------------------------------------+
| Placements                                       | Position                                                        |
+==================================================+=================================================================+
| ``TopLeft``, ``Top``, ``TopRight``, ``Left``,    | a corner, the middle of a side or the center of the bounding    |
| ``Center``, ``Right``, ``BottomLeft``,           | box, moved inwards by ``margin``                                |
| ``Bottom``, ``BottomRight``                      |                                                                 |
+--------------------------------------------------+-----------------------------------------------------------------+
| ``OutsideTopLeft``, ``OutsideTop``,              | a corner or the middle of a side, moved outwards by ``margin``; |
| ``OutsideTopRight``, ``OutsideLeft``,            | at a corner, the text is diagonally outside                     |
| ``OutsideRight``, ``OutsideBottomLeft``,         |                                                                 |
| ``OutsideBottom``, ``OutsideBottomRight``        |                                                                 |
+--------------------------------------------------+-----------------------------------------------------------------+
| ``Free``                                         | the element's reference point, like a polygon's first corner or |
|                                                  | a group's origin; the text's position is the offset from it     |
+--------------------------------------------------+-----------------------------------------------------------------+

For every placement but ``Free``, the label sets the text's :attr:`~pyTooling.Cartesian2D.Drawing.Text.Alignment` and
:attr:`~pyTooling.Cartesian2D.Drawing.Text.Anchor` - replacing those given with the text -, so the text extends from
the position away from the border, or is centered on it, exactly at the side the font's real glyph widths can't move.
A ``Free`` label keeps the text's own alignment and anchor; it's meant for a layout computing the label's box itself.
Top and bottom are those of the canvas holding the element, like for a text: with the y-axis pointing down, the top of
a box has its smallest y-coordinate.

A label's position is in the coordinates of the element's ports: a shape's frame, a group's children's coordinates. So
a group's labels are placed at its children's bounding box and turn with a rotated group, like its ports. A label turns
with its element: :attr:`~pyTooling.Cartesian2D.Shapes.Label.Rotation` is the angle its placement is turned by - the
label is placed at the bounding box of the element turned back by it - and the text's glyph angle turns along. The
position is computed on each access, so a label follows its shape or group:

* moving the element moves its bounding box or reference point;
* mirroring at a vertical axis swaps left and right of the placement and of the text's alignment; mirroring at a
  horizontal axis keeps the placement and the anchor, like
  :meth:`Text.FlipY() <pyTooling.Cartesian2D.Drawing.Text.FlipY>` - so :meth:`Canvas2D.Mirror()
  <pyTooling.Cartesian2D.Groups.Canvas2D.Mirror>` keeps a label on top of its box. Mirroring negates the label's
  rotation and the glyph angle, at an oblique line in the direction ``a`` an angle ``r`` becomes ``2a - r``. The glyphs
  are never mirrored, and a label doesn't block mirroring its shape or group;
* rotating a shape adds the angle to the label's rotation and to the glyph angle, and turns the offset; a group keeps
  its labels' coordinates, they turn with its children.

A label isn't part of the geometry: :attr:`~pyTooling.Cartesian2D.Element2D.BoundingBox` doesn't include it, so a label
doesn't move an alignment or a mirror axis. :attr:`~pyTooling.Cartesian2D.Element2D.DecoratedBoundingBox` does, with
the estimate of :attr:`Text.BoundingBox <pyTooling.Cartesian2D.Drawing.Text.BoundingBox>`;
:attr:`Label.BoundingBox <pyTooling.Cartesian2D.Shapes.Label.BoundingBox>` returns a single label's box. A
:ref:`renderer <RENDER/Cartesian2D>` draws the labels of a shape after it and the markers of its ports, those of a group
inside the group after the markers of its ports, in insertion order.

.. code-block:: Python

   from pyTooling.Cartesian2D         import Point2D
   from pyTooling.Cartesian2D.Shapes  import AreaLabel, AreaLabelPlacement
   from pyTooling.Cartesian2D.Groups  import Canvas2D, YAxisDirection
   from pyTooling.Cartesian2D.Drawing import Rectangle, Text

   canvas = Canvas2D(YAxisDirection.Down)
   box =    Rectangle(Point2D(0, 0), Point2D(0, 20), Point2D(40, 20), Point2D(40, 0), parent=canvas)
   name =   AreaLabel("name", Text(Point2D(0, 0), "uart"), parent=box)
   title =  AreaLabel("title", Text(Point2D(0, 0), "U1"), AreaLabelPlacement.OutsideTopLeft, margin=2, parent=box)

   box.Labels["title"]                # AreaLabel('title', 'U1', AreaLabelPlacement.OutsideTopLeft)
   name.Position                      # Point2D(20.0, 10.0)
   title.Position                     # Point2D(-2.0, -2.0)
   title.Text.Alignment               # TextAlignment.Right
   box.DecoratedBoundingBox           # BoundingBox2D(-14.0, -12.0, 40, 20)

   box.MirrorX()
   title.Placement                    # AreaLabelPlacement.OutsideTopRight
   title.Position                     # Point2D(42.0, -2.0)

   note = AreaLabel("note", Text(Point2D(20, 10), "x"), AreaLabelPlacement.TopLeft, margin=14, parent=box)
   note.Offset                        # Offset2D(20, 10)

A copy of a shape or group, also by :func:`copy.copy` and :func:`copy.deepcopy`, holds copies of its labels, and so
does a shape converted into another one, like a polygon into a polyline.
:meth:`~pyTooling.Cartesian2D.Shapes.Label.Copy` copies a single label, without a parent and with a copy of its text.

A :class:`~pyTooling.Cartesian2D.Shapes.PathLabel` is placed on the :ref:`outline <STRUCT/Cartesian2D/Outline>` of
its shape - a group has no outline, so a path label of a group raises :exc:`TypeError`. Its ``position``, a
:class:`~pyTooling.Cartesian2D.Shapes.PathPosition` (default :attr:`PathPosition.Center
<pyTooling.Cartesian2D.Shapes.PathPosition.Center>`), names the point on the outline. Each way to name it is a class of
its own, holding only its own values:

* :class:`~pyTooling.Cartesian2D.Shapes.PathPositionOfPath` - a fraction of the whole outline's length, also created by
  :meth:`PathPosition.OfPath(f) <pyTooling.Cartesian2D.Shapes.PathPosition.OfPath>`;
  :attr:`~pyTooling.Cartesian2D.Shapes.PathPosition.Start`,
  :attr:`~pyTooling.Cartesian2D.Shapes.PathPosition.Center` and :attr:`~pyTooling.Cartesian2D.Shapes.PathPosition.End`
  are 0, 0.5 and 1, the edge label placements ``TAIL``, ``CENTER`` and ``HEAD`` of the :term:`Eclipse Layout Kernel`;
* :class:`~pyTooling.Cartesian2D.Shapes.PathPositionOfSegment` - a fraction of segment ``k``'s length, also created by
  :meth:`PathPosition.OfSegment(k, t) <pyTooling.Cartesian2D.Shapes.PathPosition.OfSegment>`: ``t = 0.5`` is the middle
  of that segment, whatever its length;
* :class:`~pyTooling.Cartesian2D.Shapes.PathPositionAtBend` - the joint where segment ``k - 1`` ends and segment ``k``
  starts, also created by :meth:`PathPosition.AtBend(k) <pyTooling.Cartesian2D.Shapes.PathPosition.AtBend>`; a closed
  outline also has bend 0 at its start point.

Its placement, a :class:`~pyTooling.Cartesian2D.Shapes.PathLabelPlacement` (default ``On``), names the side: ``Left``,
``On`` or ``Right`` of the outline, seen in its direction on the canvas - on a segment running to the right, above, on
and below it. Beside the outline, the label is moved along the outline's normal, so the text's estimated box is
``margin`` away; at a bend, along the bisector of both segments' normals. The text is centered at the position. The
segment or bend index is checked, when the position is computed: an outline without that segment or bend raises
:exc:`~pyTooling.Exceptions.InvalidOperationError`.

.. code-block:: Python

   from pyTooling.Cartesian2D         import Point2D
   from pyTooling.Cartesian2D.Shapes  import PathLabel, PathLabelPlacement, PathPosition
   from pyTooling.Cartesian2D.Groups  import Canvas2D, YAxisDirection
   from pyTooling.Cartesian2D.Drawing import Polyline, Text

   canvas = Canvas2D(YAxisDirection.Down)
   line =   Polyline((Point2D(0, 0), Point2D(100, 0), Point2D(100, 40), Point2D(160, 40)), parent=canvas)
   rate =   PathLabel("rate", Text(Point2D(0, 0), "115200"), PathLabelPlacement.Left,
                      position=PathPosition.OfPath(0.25), margin=1, parent=line)
   tx =     PathLabel("tx", Text(Point2D(0, 0), "TX"), PathLabelPlacement.Right,
                      position=PathPosition.OfSegment(2, 0.5), margin=1, parent=line)

   rate.Position                      # Point2D(50.0, -6.0)
   tx.Position                        # Point2D(130.0, 46.0)

.. pytooling:canvas::
   :caption: Area labels of a rectangle and path labels of a polyline.
   :show-code:

   pen = Stroke(1, CurrentColor())
   ink = Fill(CurrentColor())

   box = Rectangle(
     Point2D(0, 0), Point2D(0, 40), Point2D(80, 40), Point2D(80, 0),
     stroke=pen, fill=Fill(RGBAColor(70, 130, 180, 0.3)), parent=canvas
   )
   Shapes.AreaLabel("name", Text(Point2D(0, 0), "uart", fill=ink), parent=box)
   Shapes.AreaLabel(
     "title", Text(Point2D(0, 0), "U1", fill=ink), Shapes.AreaLabelPlacement.OutsideTopLeft, margin=2, parent=box
   )

   line = Polyline((Point2D(80, 20), Point2D(160, 20), Point2D(160, -20), Point2D(220, -20)), stroke=pen, parent=canvas)
   Shapes.PathLabel(
     "rate", Text(Point2D(0, 0), "115200", fill=ink), Shapes.PathLabelPlacement.Left,
     position=Shapes.PathPosition.OfSegment(0, 0.5), margin=1, parent=line
   )
   Shapes.PathLabel(
     "tx", Text(Point2D(0, 0), "TX", fill=ink), Shapes.PathLabelPlacement.Right,
     position=Shapes.PathPosition.OfSegment(2, 0.5), margin=1, parent=line
   )

.. seealso::

   :ref:`STRUCT/Cartesian2D/Port`
      |rarr| Named points of shapes and groups, attached the same way.
   :ref:`STRUCT/Cartesian2D/Outline`
      |rarr| The path a path label is placed on.
