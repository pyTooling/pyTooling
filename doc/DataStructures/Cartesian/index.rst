.. _STRUCT/Cartesian:

Cartesian
#########

Points, vectors, segments and shapes in a cartesian coordinate system:

* :ref:`STRUCT/Cartesian2D` - :mod:`pyTooling.Cartesian2D` with :mod:`~pyTooling.Cartesian2D.Shapes` and
  :mod:`~pyTooling.Cartesian2D.Groups`: points, vectors, sizes, bounding boxes, lines, segments, shapes, groups and
  ports in 2 dimensions.
* :ref:`STRUCT/Cartesian2D/Drawing` - :mod:`pyTooling.Cartesian2D.Drawing`: the shapes and segments with stroke and
  fill, markers at the ends of lines, and texts with a font.
* :ref:`STRUCT/Cartesian2D/Components` - :mod:`pyTooling.Cartesian2D.Components`: drawings composed from shapes and
  texts, like a box for structured data.
* :ref:`STRUCT/Cartesian3D` - :mod:`pyTooling.Cartesian3D`: the same with a third axis, plus volumes.

A renderer writes a drawing into a file format - see :ref:`RENDER/Cartesian2D`.

.. toctree::
   :hidden:

   Cartesian2D
   Drawing
   Components
   Cartesian3D
