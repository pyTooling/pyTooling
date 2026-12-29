.. _STRUCT/Path:

Path
####

The :mod:`pyTooling.GenericPath` package is a common base for **hierarchical paths**: a sequence of named elements,
written as a string with delimiters in between. The path of a URL is such a path, and so is the name of a register in a
device or of a signal in a design hierarchy. The package reads a path from a string, writes it as a string and appends
one path to another. The delimiters and the class of the elements are chosen by a derived class, so every kind of path
has its own types.

.. pytooling:canvas::
   :caption: The parts of the path ``/api/v3/things`` on the host ``example.org``. An arrow leads from an element to its
             parent.

   ink =    Fill(CurrentColor())
   pen =    Stroke(1, CurrentColor())
   dashed = Stroke(1, CurrentColor(), LineStyle.Dashed)
   normal = Font("sans-serif", 10)
   small =  Font("sans-serif", 9)

   def box(left, right, bottom, top, stroke):
     Rectangle(
       Point2D(left, bottom), Point2D(right, bottom), Point2D(right, top), Point2D(left, top),
       stroke=stroke, parent=canvas
     )

   def label(x, y, text, font=normal):
     Text(Point2D(x, y), text, alignment=TextAlignment.Center, font=font, fill=ink, parent=canvas)

   for left, right, name in ((0, 100, "example.org"), (150, 200, "api"), (230, 280, "v3"), (310, 370, "things")):
     box(left, right, 40, 64, pen)
     label((left + right) / 2, 48, name)

   for x in (135, 215, 295):
     label(x, 48, "/")

   box(122, 382, 10, 78, dashed)
   label(50, 84, "root (RootMixin)", small)
   label(330, 84, "path (PathMixin)", small)
   label(175, 68, "element", small)
   label(255, 68, "element", small)
   label(340, 68, "element", small)
   label(135, 112, "ROOT_DELIMITER", small)
   label(255, 112, "ELEMENT_DELIMITER", small)
   LineSegment2D(Point2D(135, 108), Point2D(135, 62), stroke=pen, parent=canvas)
   LineSegment2D(Point2D(245, 108), Point2D(217, 62), stroke=pen, parent=canvas)
   LineSegment2D(Point2D(265, 108), Point2D(293, 62), stroke=pen, parent=canvas)

   for source, target in ((165, 50), (245, 185), (330, 265)):
     Polyline(
       (Point2D(source, 40), Point2D(source, 24), Point2D(target, 24), Point2D(target, 40)),
       stroke=pen, endMarker=ArrowMarker(), parent=canvas
     )

The package consists of mixin-classes, from which the classes of a specific path are derived:

* A **root** (:class:`~pyTooling.GenericPath.RootMixin`) is the object a path starts at, e.g. the host of a URL. It is
  optional. The path's string doesn't contain it, and the path's length doesn't count it.
* An **element** (:class:`~pyTooling.GenericPath.ElementMixin`) is one named step of a path. It refers to its *parent*:
  the element before it. The parent of the first element is the root, or ``None`` for a path without a root.
* A **path** (:class:`~pyTooling.GenericPath.PathMixin`) holds the elements in order and knows if it is *absolute*. An
  absolute path starts with the *root delimiter*. Two elements are separated by the *element delimiter*.

.. seealso::

   :ref:`STRUCT/Path/Derive`
      |rarr| How to derive a new kind of path, with its own delimiters.
   :ref:`STRUCT/Path/URL`
      |rarr| The path of a URL is derived from these classes.
   :mod:`pathlib`
      |rarr| Paths of a file system, from Python's standard library.


.. _STRUCT/Path/Features:

Features
********

* A path is read from a string by :meth:`~pyTooling.GenericPath.PathMixin.Parse` and written by :pycode:`str(path)`. A
  parsed path is written as it was read.
* The delimiter between two elements and the delimiter in front of an absolute path are independent of each other. Each
  can have several characters.
* A path is absolute or relative.
* A path can have a root, reached from its first element.
* :pycode:`len(path)` is the number of elements.
* :pycode:`path / other` appends a string or another path.
* :meth:`~pyTooling.GenericPath.PathMixin.WithoutTrailingDelimiter` removes a delimiter at the end of a path.
* The path and its elements have the types of the derived class, also after parsing and appending.


.. _STRUCT/Path/Generic:

GenericPath
***********

All classes of the package are mixin-classes, created by the metaclass :class:`~pyTooling.MetaClasses.ExtendedType`.
They are not used themselves, but by deriving a class from them. Their fields are internal; the classes have no
properties. A derived class adds the properties its users need, as shown in :ref:`STRUCT/Path/Derive`.

The examples of this section use the classes of a URL's path from :mod:`pyTooling.URI`.


.. _STRUCT/Path/Generic/Base:

Base
====

:class:`~pyTooling.GenericPath.Base` is the common base-class of a root and of an element. It stores the reference to
the parent, given as optional parameter ``parent``.

.. list-table::
   :header-rows: 1
   :widths: 20 25 55

   * - Name
     - Kind
     - Meaning
   * - ``_parent``
     - field
     - The parent object, or ``None``.
   * - ``DELIMITER``
     - class variable
     - A delimiter sign, ``"/"``. A path doesn't use it: its delimiters are the class variables of
       :ref:`PathMixin <STRUCT/Path/Generic/PathMixin>`.


.. _STRUCT/Path/Generic/RootMixin:

RootMixin
=========

.. grid:: 2

   .. grid-item::
      :columns: 6

      :class:`~pyTooling.GenericPath.RootMixin` is the base of the object a path starts at. It has no parent: its
      ``_parent`` is ``None``, and its initializer has no parameters. What a root is, e.g. a name and a port number, is
      added by the derived class.

      A root is given to :meth:`~pyTooling.GenericPath.PathMixin.Parse` as parameter ``root`` and becomes the parent of
      the first element. The path itself has no reference to it, and the path's string doesn't contain it.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Path with a root

            .. code-block:: Python

               from pyTooling.URI import Host, Path

               host = Host("example.org", 8080)
               path = Path.Parse("/api/v3", host)

               print(host)       # example.org:8080
               print(path)       # /api/v3
               print(len(path))  # 2


.. _STRUCT/Path/Generic/ElementMixin:

ElementMixin
============

.. grid:: 2

   .. grid-item::
      :columns: 6

      :class:`~pyTooling.GenericPath.ElementMixin` is the base of a path's elements. It is created from its parent and
      its name. Both parameters are required; the parent of a first element without a root is ``None``.

      :pycode:`str(element)` is the element's name.

      .. list-table::
         :header-rows: 1
         :widths: 35 65

         * - Field
           - Meaning
         * - ``_parent``
           - The previous element, the root or ``None``.
         * - ``_elementName``
           - The name of the element. It can be empty.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Elements created by hand

            .. code-block:: Python

               from pyTooling.URI import Element, Path

               api =  Element(None, "api")
               v3 =   Element(api, "v3")
               path = Path([api, v3], True)

               print(v3)    # v3
               print(path)  # /api/v3


.. _STRUCT/Path/Generic/SystemMixin:

SystemMixin
===========

:class:`~pyTooling.GenericPath.SystemMixin` marks a class describing a *path system*, to which the roots, elements and
paths of one kind belong. It has no fields and no methods, and the other classes of the package don't refer to
it. A path can be derived without it, as the path of a URL is.


.. _STRUCT/Path/Generic/PathMixin:

PathMixin
=========

:class:`~pyTooling.GenericPath.PathMixin` is the base of a path. It is created from a list of elements and a boolean,
which is ``True`` for an absolute path. The list is stored as given and not copied.

A derived class describes how its paths are written by three class variables:

.. list-table::
   :header-rows: 1
   :widths: 25 20 55

   * - Class variable
     - Default
     - Meaning
   * - ``ELEMENT_DELIMITER``
     - ``"/"``
     - The delimiter between two elements.
   * - ``ROOT_DELIMITER``
     - ``"/"``
     - The delimiter in front of an absolute path. It must not be empty, otherwise every parsed path is absolute.
   * - ``ELEMENT_TYPE``
     - *none*
     - The class of the elements, derived from :class:`~pyTooling.GenericPath.ElementMixin`.

Every derived class must set ``ELEMENT_TYPE``: without it, parsing and appending raise an :exc:`AttributeError`.

The path has two fields:

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Field
     - Meaning
   * - ``_elements``
     - The list of elements, from the first to the last.
   * - ``_isAbsolute``
     - ``True``, if the path is absolute.

Two paths are compared by identity, so :pycode:`Path.Parse("/api") == Path.Parse("/api")` is ``False``. Compare their
strings instead. A path isn't iterable. Names like ``.`` and ``..`` have no special meaning.


.. _STRUCT/Path/Generic/PathMixin/Parse:

Parsing and Formatting
----------------------

.. grid:: 2

   .. grid-item::
      :columns: 6

      The classmethod :meth:`~pyTooling.GenericPath.PathMixin.Parse` reads a path from a string. A string starting with
      ``ROOT_DELIMITER`` is an absolute path. The rest is split at each ``ELEMENT_DELIMITER``. The path is an instance
      of the class ``Parse`` is called on, and its elements are instances of ``ELEMENT_TYPE``.

      :pycode:`str(path)` joins the elements by ``ELEMENT_DELIMITER`` and prepends ``ROOT_DELIMITER`` to an absolute
      path.

      Every string is a path, so ``Parse`` rejects none. Two delimiters in a row enclose an element with an empty name,
      and a delimiter at the end is followed by one. The empty string is a relative path of one empty element, and
      ``/`` is an absolute path of one empty element. A derived class needing stricter rules checks the string itself.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Absolute and relative

            .. code-block:: Python

               from pyTooling.URI import Path

               absolute = Path.Parse("/api/v3")
               relative = Path.Parse("v3/things")

               print(absolute)       # /api/v3
               print(relative)       # v3/things
               print(len(absolute))  # 2

         .. tab-item:: Empty elements

            .. code-block:: Python

               from pyTooling.URI import Path

               print(len(Path.Parse("/api")))    # 1
               print(len(Path.Parse("/api/")))   # 2
               print(len(Path.Parse("a//b")))    # 3
               print(len(Path.Parse("/")))       # 1
               print(len(Path.Parse("")))        # 1


.. _STRUCT/Path/Generic/PathMixin/Append:

Appending
---------

.. grid:: 2

   .. grid-item::
      :columns: 6

      The operator ``/`` (:meth:`~pyTooling.GenericPath.PathMixin.__truediv__`) returns a new path: this path with the
      right operand below it. The right operand is a string, which is split like in ``Parse``, or a path. A path can be
      of another class with other delimiters: the names of its elements are used. The new path has the class of the left
      operand.

      * A single trailing delimiter of the left operand is dropped, so ``/api/`` and ``/api`` give the same result.
      * An absolute right operand replaces the left one, as in :mod:`pathlib` and as :rfc:`3986` resolves a reference.
        The root of the left operand isn't taken over: the first element of the new path has no parent.

      Any other right operand raises a :exc:`TypeError`.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Append

            .. code-block:: Python

               from pyTooling.URI import Path

               api = Path.Parse("/api/")

               print(api / "things")                # /api/things
               print(api / "things/4711")           # /api/things/4711
               print(api / Path.Parse("v3") / "x")  # /api/v3/x
               print(api / "/status")               # /status
               print(api)                           # /api/

         .. tab-item:: Unsupported operand

            .. code-block:: Python

               from pyTooling.URI import Path

               try:
                 Path.Parse("/api") / 4711
               except TypeError as ex:
                 print(ex)               # Second operand is not supported by / operator.
                 print(ex.__notes__[0])  # Got type 'int'.

.. attention::

   A path of one empty element - ``/`` or the empty string - keeps this element, when a relative path is appended. The
   result is a relative path starting with an empty element. For equal delimiters, its string looks like an absolute
   path: ``/`` and ``things`` give ``/things``. If the two delimiters differ, the string starts with the element
   delimiter instead of the root delimiter. Parse the complete string in this case.


.. _STRUCT/Path/Generic/PathMixin/Trailing:

Trailing Delimiters
-------------------

.. grid:: 2

   .. grid-item::
      :columns: 6

      A path ending in a delimiter has an empty last element, so ``/api/v3/`` and ``/api/v3`` are different paths.
      :meth:`~pyTooling.GenericPath.PathMixin.WithoutTrailingDelimiter` returns a new path without this element. A path
      not ending in a delimiter is returned itself.

      Only one delimiter is removed. The path ``/`` becomes the empty, relative path.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Remove a trailing delimiter

            .. code-block:: Python

               from pyTooling.URI import Path

               path = Path.Parse("/api/v3")

               print(Path.Parse("/api/v3/").WithoutTrailingDelimiter())   # /api/v3
               print(Path.Parse("/api/v3//").WithoutTrailingDelimiter())  # /api/v3/
               print(path.WithoutTrailingDelimiter() is path)             # True


.. _STRUCT/Path/Derive:

Deriving a Path
***************

A path of one's own needs two classes, and a third one if the path has a root. The example names a register of a device:
``@timer.control`` is an absolute path, ``control.enable`` is a relative one.

1. **Root:** ``Device`` derives from :class:`~pyTooling.GenericPath.RootMixin` and adds the name of the device.
2. **Element:** ``Block`` derives from :class:`~pyTooling.GenericPath.ElementMixin` and makes name and parent available
   as properties.
3. **Path:** ``RegisterPath`` derives from :class:`~pyTooling.GenericPath.PathMixin`, sets both delimiters and names
   ``Block`` as the type of its elements. Its properties return the elements and if the path is absolute.

The derived classes name no metaclass: they inherit :class:`~pyTooling.MetaClasses.ExtendedType` from the mixin-classes.
A field with a type annotation becomes a slot.

.. code-block:: Python

   from __future__            import annotations

   from typing                import ClassVar, Optional as Nullable

   from pyTooling.Decorators  import export, readonly
   from pyTooling.GenericPath import Base, ElementMixin, PathMixin, RootMixin


   @export
   class Device(RootMixin):
     """A device having registers."""

     _name: str  #: Name of the device.

     def __init__(self, name: str) -> None:
       super().__init__()

       self._name = name

     def __str__(self) -> str:
       return self._name


   @export
   class Block(ElementMixin):
     """A block, register or field in a device."""

     @readonly
     def Name(self) -> str:
       return self._elementName

     @readonly
     def Parent(self) -> Nullable[Base]:
       return self._parent


   @export
   class RegisterPath(PathMixin):
     """The path of a block, register or field, e.g. ``@timer.control``."""

     ELEMENT_DELIMITER: ClassVar[str] =         "."
     ROOT_DELIMITER:    ClassVar[str] =         "@"
     ELEMENT_TYPE:      ClassVar[type[Block]] = Block

     @readonly
     def IsAbsolute(self) -> bool:
       return self._isAbsolute

     @readonly
     def Elements(self) -> tuple[Block, ...]:
       return tuple(self._elements)


   device =   Device("STM32")
   register = RegisterPath.Parse("@timer.control", device)

   print(register)             # @timer.control
   print(register.IsAbsolute)  # True

   field = register / "enable"

   print(field)                      # @timer.control.enable
   print(len(field))                 # 3
   print(field.Elements[-1].Name)    # enable
   print(field.Elements[-1].Parent)  # control
   print(field.Elements[0].Parent)   # STM32

   relative = RegisterPath.Parse("control.enable")

   print(relative.IsAbsolute)  # False

A derived class can have an initializer with more parameters, as ``Device`` has. For an element and a path, the
additional parameters must be optional: :meth:`~pyTooling.GenericPath.PathMixin.Parse` and the operator ``/`` create an
element by :pycode:`ELEMENT_TYPE(parent, name)` and a path by :pycode:`cls(elements, isAbsolute)`.


.. _STRUCT/Path/Implementations:

Specific Implementations
************************

pyTooling derives the path of a URL in :mod:`pyTooling.URI`:

* :class:`~pyTooling.URI.Host` is the root: a hostname or IP address with an optional port number.
* :class:`~pyTooling.URI.Element` is an element of the path and adds nothing to
  :class:`~pyTooling.GenericPath.ElementMixin`.
* :class:`~pyTooling.URI.Path` is the path. Both delimiters are ``/``.

They are described together with the other parts of a URL:

.. toctree::

   URL
