.. _STRUCT/Cartesian3D:

3D Cartesian
############

The :mod:`pyTooling.Cartesian3D` package is :mod:`pyTooling.Cartesian2D` with a third axis: the same classes, the
same arithmetic, and a ``z`` coordinate throughout. Everything above applies, so this section names only what
differs.

.. seealso::

   :ref:`STRUCT/Cartesian2D`
      |rarr| The 2-dimensional classes this package extends, where the arithmetic is written out.


.. _STRUCT/Cartesian3D/Classes:

Basic Classes
*************


.. _STRUCT/Cartesian3D/Base3D:

Base3D
======

.. tree::

   - :class:`~pyTooling.Cartesian3D.Base3D`             | parent and frame
     - :class:`~pyTooling.Cartesian3D.Point3D`
       - :class:`~pyTooling.Cartesian3D.Origin3D`
     - :class:`~pyTooling.Cartesian3D.Element3D`        | + KeyValuePairsMixin
       - :class:`~pyTooling.Cartesian3D.Segment3D`
       - :class:`~pyTooling.Cartesian3D.Groups.Group3D` | + Container3DMixin
   - :class:`~pyTooling.Cartesian3D.BaseVector3D`
     - :class:`~pyTooling.Cartesian3D.Offset3D`
     - :class:`~pyTooling.Cartesian3D.Vector3D`
   - :class:`~pyTooling.Cartesian3D.Size3D`
   - :class:`~pyTooling.Cartesian3D.BoundingBox3D`
   - :class:`~pyTooling.Cartesian3D.Plane3D`
   - :class:`~pyTooling.Cartesian3D.Ray3D`
   - :class:`~pyTooling.Cartesian3D.Volumes.Volume`

:class:`~pyTooling.Cartesian3D.Base3D` is the abstract base-class of everything having a parent and coordinates relative
to a frame: points, segments and groups. It holds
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

.. tree::

   - :class:`~pyTooling.Cartesian3D.Plane3D`
     - :class:`~pyTooling.Cartesian3D.XYPlane3D`
     - :class:`~pyTooling.Cartesian3D.XZPlane3D`
     - :class:`~pyTooling.Cartesian3D.YZPlane3D`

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

.. tree::

   - :class:`~pyTooling.Cartesian3D.Base3D`      | parent and frame
     - :class:`~pyTooling.Cartesian3D.Element3D` | + KeyValuePairsMixin
       - :class:`~pyTooling.Cartesian3D.Segment3D`
         - :class:`~pyTooling.Cartesian3D.LineSegment3D`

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

.. tree::

   - :class:`~pyTooling.Cartesian3D.Volumes.Volume`
     - :class:`~pyTooling.Cartesian3D.Volumes.Cuboid`
       - :class:`~pyTooling.Cartesian3D.Volumes.Cube`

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

.. tree::

   - :class:`~pyTooling.Cartesian3D.Base3D`             | parent and frame
     - :class:`~pyTooling.Cartesian3D.Element3D`        | + KeyValuePairsMixin
       - :class:`~pyTooling.Cartesian3D.Segment3D`
       - :class:`~pyTooling.Cartesian3D.Groups.Group3D` | + Container3DMixin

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
