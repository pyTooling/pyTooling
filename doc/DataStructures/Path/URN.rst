.. _STRUCT/Path/URN:

Uniform Resource Name (URN)
###########################

A :term:`URN` names a resource without locating it: ``urn:isbn:0451450523`` is a book, ``urn:ietf:rfc:3986`` a
specification. The class :class:`~pyTooling.URI.URN` in :mod:`pyTooling.URI` implements the syntax of :rfc:`8141`. It is
derived from :class:`~pyTooling.URI.URI`, as every URN is a URI of the scheme ``urn``.

.. seealso::

   :ref:`STRUCT/Path/URI`
      |rarr| The generic syntax of all identifiers, and how the parameters of a query are accessed.
   :ref:`STRUCT/Path/URL`
      |rarr| A URI, which says where a resource is: its host and the path on that host.
   :ref:`STRUCT/Path/DOI`
      |rarr| The name of a publication, a standard or a dataset, which converts to the URL resolving it.

.. code-block:: python

   from pyTooling.URI import URN

   urn = URN.Parse("urn:ietf:rfc:3986")
   print(urn.NamespaceID)              # ietf
   print(urn.NamespaceSpecificString)  # rfc:3986


.. _STRUCT/Path/URN/Syntax:

Syntax
******

.. code-block:: text

   urn:<namespace-id>:<namespace-specific-string>[?+<r-component>][?=<q-component>][#<f-component>]

.. pytooling:canvas::
   :caption: The parts of a URN, named as the properties of :class:`~pyTooling.URI.URN`.

   from PathDrawings import drawParts

   drawParts(canvas, (
     ("urn", "Scheme"), (":", None), ("example", "NamespaceID"), (":", None), ("weather", "NamespaceSpecificString"),
     ("?+", None), ("lang=de", "Resolution"), ("?=", None), ("time=now", "Query"), ("#", None),
     ("temperature", "Fragment")
   ))

* The *namespace identifier* (``isbn``, ``ietf``, ``uuid``, ...) has 2 to 32 letters, digits or ``-``, and neither
  starts nor ends with ``-``. It decides the structure of the namespace-specific string.
* The *namespace-specific string* names the resource within the namespace. A ``:`` or ``/`` in it separates parts only
  by that namespace's rules, so a URN has no hierarchical path.
* The *r-component* (``Resolution``) carries parameters for the service, which resolves the URN.
* The *q-component* (``Query``) carries parameters for the named resource, as the query of a URL.
* The *f-component* (``Fragment``) names a part of the resource.

The three components are optional and written in this order. A ``?`` followed by neither ``+`` nor ``=`` is no valid
URN.


.. _STRUCT/Path/URN/Parse:

Parsing
*******

.. grid:: 2

   .. grid-item::
      :columns: 6

      :meth:`URN.Parse <pyTooling.URI.URN.Parse>` reads a URN. :meth:`URI.Parse <pyTooling.URI.URI.Parse>` does the same
      for a URI of the scheme ``urn``, so it is the method for a string, which might be another kind of URI.

      ``urn:`` may be written in any case. All parts are kept as they are written: the case of the namespace identifier
      isn't changed, and nothing is percent-decoded.

      The q-component is read as ``key=value`` pairs into :attr:`~pyTooling.URI.URI.Query`, as described for the
      :ref:`query of a URI <STRUCT/Path/URI/Query>`. The r-component is kept as one string.

      The namespace identifier isn't looked up in the registry of namespaces, and the namespace-specific string isn't
      checked by its namespace's rules, e.g. the check digit of an ISBN.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: By URN

            .. code-block:: python

               from pyTooling.URI import URN

               urn = URN.Parse("urn:example:weather?+lang=de?=time=now#temperature")
               print(urn.NamespaceSpecificString)  # weather
               print(urn.Resolution)               # lang=de
               print(urn.Query["time"].Value)      # now
               print(urn.Fragment)                 # temperature

         .. tab-item:: By URI

            .. code-block:: python

               from pyTooling.URI import URI, URN

               urn = URI.Parse("URN:ISBN:0451450523")
               print(isinstance(urn, URN))  # True
               print(urn.NamespaceID)       # ISBN
               print(urn)                   # urn:ISBN:0451450523


.. _STRUCT/Path/URN/Properties:

Properties
**********

All properties are read-only.

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Property
     - Meaning
   * - :attr:`~pyTooling.URI.URI.Scheme`
     - Always ``urn``.
   * - :attr:`~pyTooling.URI.URN.NamespaceID`
     - The namespace identifier.
   * - :attr:`~pyTooling.URI.URN.NamespaceSpecificString`
     - The name within the namespace.
   * - :attr:`~pyTooling.URI.URN.SchemeSpecificPart`
     - Namespace identifier and namespace-specific string, separated by ``:``. The r-component isn't part of it.
   * - :attr:`~pyTooling.URI.URN.Resolution`
     - The r-component without ``?+``, or ``None``.
   * - :attr:`~pyTooling.URI.URI.Query`
     - The parameters of the q-component as a dictionary, or ``None``.
   * - :attr:`~pyTooling.URI.URI.Fragment`
     - The f-component without ``#``, or ``None``.


.. _STRUCT/Path/URN/Create:

Creating a URN by Hand
**********************

.. grid:: 2

   .. grid-item::
      :columns: 6

      A :class:`~pyTooling.URI.URN` is created from the namespace identifier and the namespace-specific string. The
      parameters ``resolution``, ``query`` and ``fragment`` are optional and take the r-, q- and f-component. The query
      is an iterable of query parameters, as for a :ref:`URI <STRUCT/Path/URI/Create>`.

      The namespace identifier is checked. The characters of the other parts aren't checked: the caller percent-encodes
      what a URN can't hold, e.g. by :func:`urllib.parse.quote`.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: URN

            .. code-block:: python

               from pyTooling.URI import URN

               urn = URN("isbn", "0451450523")
               print(urn)  # urn:isbn:0451450523

         .. tab-item:: URN with components

            .. code-block:: python

               from pyTooling.URI import KeyValuePair, URN

               urn = URN(
                 "example",
                 "weather",
                 resolution="lang=de",
                 query=(KeyValuePair("time", "now"), ),
                 fragment="temperature"
               )
               print(urn)  # urn:example:weather?+lang=de?=time=now#temperature


.. _STRUCT/Path/URN/Compare:

Comparing
*********

.. grid:: 2

   .. grid-item::
      :columns: 6

      A URN defines no comparison of its own: ``==`` is ``True`` only for the same object. Comparing the strings finds
      URNs, which are written the same way.

      :rfc:`8141` calls two URNs equivalent, if their namespace identifiers are equal in any case, and their
      namespace-specific strings are equal. The r-, q- and f-component don't count. The example compares two URNs that
      way; it leaves out, that the hexadecimal digits of a percent-encoded character may differ in case, too. A
      namespace may define further rules, e.g. that the hyphens of an ISBN don't count.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Comparing URNs

            .. code-block:: python

               from pyTooling.URI import URN

               urn1 = URN.Parse("urn:isbn:0451450523")
               urn2 = URN.Parse("urn:ISBN:0451450523#cover")

               print(urn1 == urn2)            # False
               print(str(urn1) == str(urn2))  # False
               print(
                 urn1.NamespaceID.lower() == urn2.NamespaceID.lower()
                 and urn1.NamespaceSpecificString == urn2.NamespaceSpecificString
               )                              # True


.. _STRUCT/Path/URN/Convert:

Converting
**********

.. grid:: 2

   .. grid-item::
      :columns: 6

      :class:`str() <str>` writes a URN with all its components.

      A URN doesn't say where its resource is, so there is no method converting it to a URL: that is the task of a
      resolver for the URN's namespace. A URN of the namespace ``doi`` holds a DOI name. It is read by
      :meth:`DOI.Parse <pyTooling.URI.DOI.Parse>`, and the :ref:`DOI name <STRUCT/Path/DOI>` converts to a URL.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: To a DOI

            .. code-block:: python

               from pyTooling.URI import DOI, URN

               urn = URN.Parse("urn:doi:10.1109/IEEESTD.2019.8938196")
               doi = DOI.Parse(str(urn))
               print(doi)      # 10.1109/IEEESTD.2019.8938196
               print(doi.URL)  # https://doi.org/10.1109/IEEESTD.2019.8938196


.. _STRUCT/Path/URN/Exceptions:

Raised Exceptions
*****************

:meth:`URN.Parse <pyTooling.URI.URN.Parse>` raises:

* :exc:`~pyTooling.URI.URLError`, if the string doesn't start with ``urn:``, if the namespace identifier is invalid, if
  the namespace-specific string is missing, or if a part holds a character, which isn't allowed there.
* :exc:`ValueError`, if the string is ``None``.
* :exc:`TypeError`, if the parameter is no string.

``URN(...)`` raises:

* :exc:`ValueError`, if the namespace identifier is ``None`` or invalid, if the namespace-specific string is ``None`` or
  empty, or if a key occurs twice in the query.
* :exc:`TypeError`, if a parameter has the wrong type, or if the query holds something else than query parameters.

.. code-block:: python

   from pyTooling.URI import URLError, URN

   try:
     urn = URN.Parse("urn:x:4711")
   except URLError as ex:
     print(ex)  # Invalid namespace identifier 'x' when parsing URN 'urn:x:4711'.
