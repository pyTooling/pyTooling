.. _STRUCT/Path/DOI:

Digital Object Identifier (DOI)
###############################

A *Digital Object Identifier* names a publication, a standard or a dataset persistently:
``10.1109/IEEESTD.2019.8938196`` is the VHDL standard, wherever its publisher stores it. The class
:class:`~pyTooling.URI.DOI` in :mod:`pyTooling.URI` implements the syntax of the
`DOI Handbook <https://www.doi.org/doi_handbook/>`__. A DOI name itself is no URI, but it is written as part of one, and
it converts to the URL resolving it.

.. seealso::

   :ref:`STRUCT/Path/URI`
      |rarr| The generic syntax of all identifiers starting with a scheme, e.g. ``doi:``.
   :ref:`STRUCT/Path/URL`
      |rarr| A URI, which says where a resource is, as the URL resolving a DOI name.
   :ref:`STRUCT/Path/URN`
      |rarr| Another kind of persistent name, whose namespaces cover e.g. books and specifications.

.. code-block:: python

   from pyTooling.URI import DOI

   doi = DOI.Parse("https://doi.org/10.1109/IEEESTD.2019.8938196")
   print(doi)         # 10.1109/IEEESTD.2019.8938196
   print(doi.Prefix)  # 10.1109
   print(doi.Suffix)  # IEEESTD.2019.8938196
   print(doi.URL)     # https://doi.org/10.1109/IEEESTD.2019.8938196


.. _STRUCT/Path/DOI/Syntax:

Syntax
******

.. code-block:: text

   <directory-indicator>.<registrant-code>/<suffix>

.. pytooling:canvas::
   :caption: The parts of a DOI name. ``Prefix`` and ``Suffix`` are properties of :class:`~pyTooling.URI.DOI`.

   from PathDrawings import drawParts

   drawParts(
     canvas,
     (
       ("10", "directory indicator"), (".", None), ("1109", "registrant code"), ("/", None),
       ("IEEESTD.2019.8938196", "Suffix")
     ),
     ((0, 2, "Prefix"), )
   )

* The *directory indicator* is a number, ``10`` for every DOI name today.
* The *registrant code* stands for the organization, which registered the DOI name. It is a number, or several numbers
  separated by ``.``, e.g. ``500.100``.
* The *suffix* is chosen by the registrant. It is any sequence of Unicode graphic characters, including ``/``, ``#``,
  ``%`` and the space. Control and format characters and line or paragraph separators are no graphic characters.


.. _STRUCT/Path/DOI/Parse:

Parsing
*******

:meth:`DOI.Parse <pyTooling.URI.DOI.Parse>` reads the DOI name itself and the forms, in which a DOI name is part of a
URI:

.. list-table::
   :header-rows: 1
   :widths: 15 55 30

   * - Form
     - Example
     - Percent-encoding
   * - DOI name
     - ``10.1000/456#789``
     - None: a ``%`` is a character of the DOI name.
   * - URI
     - ``doi:10.1000/456%23789``
     - Decoded
   * - URN
     - ``urn:doi:10.1000/456%23789``
     - Decoded
   * - HTTP proxy
     - ``https://doi.org/10.1000/456%23789``, also with ``http://`` or the deprecated host ``dx.doi.org``
     - Decoded

The text before the DOI name is read in any case. The URL of another host, e.g. of the publisher, is no DOI name and
raises an exception. No request is sent, so parsing doesn't check whether the DOI name is registered.

.. code-block:: python

   from pyTooling.URI import DOI

   print(DOI.Parse("10.1000/456#789"))                      # 10.1000/456#789
   print(DOI.Parse("doi:10.1000/456%23789"))                # 10.1000/456#789
   print(DOI.Parse("urn:doi:10.1000/456%23789"))            # 10.1000/456#789
   print(DOI.Parse("https://doi.org/10.1000/456%23789"))    # 10.1000/456#789
   print(DOI.Parse("http://dx.doi.org/10.1000/456%23789"))  # 10.1000/456#789


.. _STRUCT/Path/DOI/Properties:

Properties
**********

All properties are read-only.

.. list-table::
   :header-rows: 1
   :widths: 25 45 30

   * - Property
     - Meaning
     - ``10.500.100/A.1``
   * - :attr:`~pyTooling.URI.DOI.DirectoryIndicator`
     - The part of the prefix before the first ``.``.
     - ``10``
   * - :attr:`~pyTooling.URI.DOI.RegistrantCode`
     - The part of the prefix after the first ``.``.
     - ``500.100``
   * - :attr:`~pyTooling.URI.DOI.Prefix`
     - Directory indicator and registrant code, separated by ``.``.
     - ``10.500.100``
   * - :attr:`~pyTooling.URI.DOI.Suffix`
     - The part after the first ``/``.
     - ``A.1``
   * - :attr:`~pyTooling.URI.DOI.URL`
     - The URL resolving the DOI name.
     - ``https://doi.org/10.500.100/A.1``

The numbers are strings, as a registrant code may have several parts.


.. _STRUCT/Path/DOI/Create:

Creating a DOI by Hand
**********************

.. grid:: 2

   .. grid-item::
      :columns: 6

      A :class:`~pyTooling.URI.DOI` is created from the registrant code and the suffix. The suffix is the plain text,
      not its percent-encoded form.

      The directory indicator is ``10``, unless another one is given by the keyword parameter ``directoryIndicator``.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: DOI

            .. code-block:: python

               from pyTooling.URI import DOI

               doi = DOI("1109", "IEEESTD.2019.8938196")
               print(doi)  # 10.1109/IEEESTD.2019.8938196


.. _STRUCT/Path/DOI/Compare:

Comparing
*********

.. grid:: 2

   .. grid-item::
      :columns: 6

      Two DOI names are equal, if they differ only in the case of the letters ``A`` to ``Z``. Other letters are compared
      as they are: ``Á`` and ``á`` are different.

      :func:`hash` follows the same rule, so DOI names can be elements of a set or keys of a dictionary.

      Comparing a DOI name with an object of another type, e.g. with a string, raises a :exc:`TypeError`.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Comparing DOIs

            .. code-block:: python

               from pyTooling.URI import DOI

               doi1 = DOI.Parse("10.5594/SMPTE.ST2067-21.2020")
               doi2 = DOI.Parse("doi:10.5594/smpte.st2067-21.2020")

               print(doi1 == doi2)       # True
               print(len({doi1, doi2}))  # 1


.. _STRUCT/Path/DOI/Convert:

Converting
**********

.. grid:: 2

   .. grid-item::
      :columns: 6

      :class:`str() <str>` writes the DOI name itself, in the case it was read or created in.

      :attr:`DOI.URL <pyTooling.URI.DOI.URL>` is the URL resolving the DOI name, a :class:`~pyTooling.URI.URL`. Prefix
      and suffix are percent-encoded and appended to :data:`~pyTooling.URI.DOI_RESOLVER`. Characters, which have a
      meaning in a URL, are encoded too, e.g. ``/`` and ``#`` in the suffix.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: To a URL

            .. code-block:: python

               from pyTooling.URI import DOI

               doi = DOI("1000", "456#789")
               print(doi)           # 10.1000/456#789
               print(doi.URL)       # https://doi.org/10.1000/456%23789
               print(doi.URL.Host)  # doi.org


.. _STRUCT/Path/DOI/Exceptions:

Raised Exceptions
*****************

:meth:`DOI.Parse <pyTooling.URI.DOI.Parse>` raises:

* :exc:`~pyTooling.URI.URLError`, if there is no ``/`` between prefix and suffix, if the prefix isn't made of numbers
  separated by ``.``, or if the suffix is empty or holds a character, which is no graphic character.
* :exc:`ValueError`, if the string is ``None``.
* :exc:`TypeError`, if the parameter is no string.

``DOI(...)`` raises:

* :exc:`ValueError`, if a parameter is ``None``, if the registrant code or the directory indicator isn't made of digits,
  or if the suffix is empty or holds a character, which is no graphic character.
* :exc:`TypeError`, if a parameter is no string.

.. code-block:: python

   from pyTooling.URI import DOI, URLError

   try:
     doi = DOI.Parse("doi:IEEESTD.2019.8938196")
   except URLError as ex:
     print(ex)  # Missing '/' between prefix and suffix when parsing DOI 'doi:IEEESTD.2019.8938196'.
