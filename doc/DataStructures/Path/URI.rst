.. _STRUCT/Path/URI:

Uniform Resource Identifier (URI)
#################################

A :term:`URI` names a resource by a *scheme* and a part, whose meaning the scheme defines: ``mailto:user@example.org``,
``tel:+49-761-123456``, ``urn:isbn:0451450523``, ``https://example.org/api``. The class
:class:`~pyTooling.URI.URI` in :mod:`pyTooling.URI` implements the generic syntax of :rfc:`3986`, which every URI
follows. Its method :meth:`URI.Parse <pyTooling.URI.URI.Parse>` reads a URI of any scheme.

.. seealso::

   :ref:`STRUCT/Path/URL`
      |rarr| A URI, which says where a resource is: its host and the path on that host.
   :ref:`STRUCT/Path/URN`
      |rarr| A URI of the scheme ``urn``, which names a resource without saying where it is.
   :ref:`STRUCT/Path/DOI`
      |rarr| The name of a publication, a standard or a dataset, which converts to the URL resolving it.

.. pytooling:canvas::
   :caption: The parts of a URI, named as the properties of :class:`~pyTooling.URI.URI`.

   from PathDrawings import drawParts

   drawParts(canvas, (
     ("mailto", "Scheme"), (":", None), ("user@example.org", "SchemeSpecificPart"), ("?", None),
     ("subject=Hello", "Query"), ("#", None), ("top", "Fragment")
   ))

.. code-block:: python

   from pyTooling.URI import URI

   uri = URI.Parse("mailto:user@example.org?subject=Hello#top")
   print(uri.Scheme)                  # mailto
   print(uri.SchemeSpecificPart)      # user@example.org
   print(uri.Query["subject"].Value)  # Hello
   print(uri.Fragment)                # top


.. _STRUCT/Path/URI/Kinds:

Kinds of Identifiers
********************

:class:`~pyTooling.URI.URL` and :class:`~pyTooling.URI.URN` are derived from :class:`~pyTooling.URI.URI`: they have the
same properties, and split the scheme-specific part further. A :class:`~pyTooling.URI.DOI` and an
:class:`~pyTooling.URI.SCPAddress` have a syntax of their own and are no URIs, but each converts to a URL.

.. pytooling:canvas::
   :caption: The classes of :mod:`pyTooling.URI` and the conversions between them.

   from pyTooling.Cartesian2D          import ArcCorner
   from pyTooling.Graph                import Graph, Vertex
   from pyTooling.Graph.Layout         import LayoutDirection
   from pyTooling.Graph.Layout.Layered import LayeredLayout
   from pyTooling.Graph.Layout.Drawing import CanvasBuilder

   graph =   Graph()
   classes = {name: Vertex(vertexID=name, graph=graph) for name in ("DOI", "SCPAddress", "URL", "URN", "URI")}
   for source, destination, relation in (("DOI", "URL", "URL"), ("SCPAddress", "URL", "ToURL()"),
                                         ("URL", "URI", "is a"), ("URN", "URI", "is a")):
     classes[source].EdgeToVertex(classes[destination], edgeValue=relation)

   layout = LayeredLayout(
     direction=LayoutDirection.LeftToRight,
     label=lambda vertex: vertex.ID,
     edgeLabel=lambda edge: edge.Value
   ).Compute(graph)
   canvas = CanvasBuilder(
     vertexStroke=Stroke(1, CurrentColor()),
     labelFill=Fill(CurrentColor()),
     edgeStroke=Stroke(1, CurrentColor()),
     vertexCorner=ArcCorner(4)
   ).Build(layout)


.. _STRUCT/Path/URI/Parse:

Parsing
*******

.. grid:: 2

   .. grid-item::
      :columns: 6

      :meth:`URI.Parse <pyTooling.URI.URI.Parse>` reads a URI of any scheme and returns an object of the class, which
      fits the URI best:

      * a :class:`~pyTooling.URI.URL`, if the scheme-specific part starts with ``//`` and the scheme is one of
        :class:`~pyTooling.URI.Protocols`. The URI is then read by :meth:`URL.Parse <pyTooling.URI.URL.Parse>`,
      * a :class:`~pyTooling.URI.URN`, if the scheme is ``urn``. The URI is then read by
        :meth:`URN.Parse <pyTooling.URI.URN.Parse>`,
      * a :class:`~pyTooling.URI.URI` otherwise.

      So a URI with a host and a scheme, which is no member of :class:`~pyTooling.URI.Protocols`, is a plain URI, and
      ``//host/path`` is its scheme-specific part.

      Schemes are case-insensitive; the scheme is stored in lower case. All other parts are kept as they are written:
      nothing is percent-decoded.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Any scheme

            .. code-block:: python

               from pyTooling.URI import URI

               uri = URI.Parse("TEL:+49-761-123456")
               print(uri.Scheme)              # tel
               print(uri.SchemeSpecificPart)  # +49-761-123456

               uri = URI.Parse("gopher://example.org/1")
               print(type(uri).__name__)      # URI
               print(uri.SchemeSpecificPart)  # //example.org/1

         .. tab-item:: URL and URN

            .. code-block:: python

               from pyTooling.URI import URI, URL, URN

               url = URI.Parse("https://example.org/api")
               print(isinstance(url, URL))  # True
               print(url.Scheme)            # Protocols.HTTPS
               print(url.Path)              # /api

               urn = URI.Parse("urn:isbn:0451450523")
               print(isinstance(urn, URN))  # True
               print(urn.NamespaceID)       # isbn


.. _STRUCT/Path/URI/Properties:

Properties
**********

These properties exist in every URI, thus also in a :class:`~pyTooling.URI.URL` and a :class:`~pyTooling.URI.URN`. All
of them are read-only.

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Property
     - Meaning
   * - :attr:`~pyTooling.URI.URI.Scheme`
     - The scheme's name in lower case. A URL returns a member of :class:`~pyTooling.URI.Protocols` instead, which also
       tells whether the scheme is encrypted.
   * - :attr:`~pyTooling.URI.URI.SchemeSpecificPart`
     - The part between the scheme's ``:`` and the query. A URL computes it from user, password, host and path, a URN
       from its namespace identifier and namespace-specific string.
   * - :attr:`~pyTooling.URI.URI.Query`
     - The parameters of the :ref:`query <STRUCT/Path/URI/Query>` as a dictionary, or ``None`` for a URI without a
       query.
   * - :attr:`~pyTooling.URI.URI.Fragment`
     - The text after the ``#``, or ``None`` for a URI without a fragment. A URI ending in ``#`` has an empty fragment
       (``""``).


.. _STRUCT/Path/URI/Query:

Query
*****

:rfc:`3986` puts no structure into a query. The common form are ``key=value`` pairs separated by ``&``, and a key may
repeat: a form with a multi-select or a group of checkboxes sends ``tag=a&tag=b``.
:attr:`URI.Query <pyTooling.URI.URI.Query>` holds the parameters by key, each a
:class:`~pyTooling.URI.QueryParameter`:

* A key written once is a :class:`~pyTooling.URI.KeyValuePair`.
* A key written several times is a :class:`~pyTooling.URI.KeySequencePair` holding every value in order.

Both answer :attr:`~pyTooling.URI.QueryParameter.Value` and :attr:`~pyTooling.URI.QueryParameter.Values`, so a reader
needn't know which one it got. :attr:`~pyTooling.URI.QueryParameter.Value` of a repeated key is its **last** value -
what a dictionary of the pairs would keep -, and :attr:`~pyTooling.URI.QueryParameter.Values` holds all of them; for a
key written once, it holds the one value.

.. code-block:: python

   from pyTooling.URI import URI

   uri = URI.Parse("https://example.org/search?tag=python&tag=vhdl&page=2&verbose&name=J%C3%BCrgen")

   print(uri.Query["page"].Value)     # 2
   print(uri.Query["tag"].Value)      # vhdl
   print(uri.Query["tag"].Values)     # ('python', 'vhdl')
   print(uri.Query["verbose"].Value)  # None
   print(uri.Query["name"].Value)     # J%C3%BCrgen
   print("lang" in uri.Query)         # False

A parameter written without ``=`` has the value ``None``, one with an empty value (``?verbose=``) the value ``""``. A
URI with an empty query (``https://example.org/?``) has an empty dictionary, a URI without a query ``None``. Keys and
values are kept as written; :func:`urllib.parse.unquote` decodes a percent-encoded one.

:class:`str() <str>` writes every value back. The values of a key are written together, at the position of the key's
first occurrence: ``?tag=a&page=2&tag=b`` is written ``?tag=a&tag=b&page=2``.


.. _STRUCT/Path/URI/Create:

Creating a URI by Hand
**********************

.. grid:: 2

   .. grid-item::
      :columns: 6

      A :class:`~pyTooling.URI.URI` is created from its scheme, its scheme-specific part, and optionally the query's
      parameters and a fragment. The parameters are an iterable of :class:`~pyTooling.URI.KeyValuePair` and
      :class:`~pyTooling.URI.KeySequencePair` objects, in which every key occurs once. An empty iterable creates an
      empty query.

      The scheme's name is checked and converted to lower case. The characters of the other parts aren't checked: the
      caller percent-encodes them, e.g. by :func:`urllib.parse.quote`.

      The constructor always creates a plain :class:`~pyTooling.URI.URI`, whatever scheme it is given. A
      :ref:`URL <STRUCT/Path/URL/Create>` and a :ref:`URN <STRUCT/Path/URN/Create>` have constructors of their own.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: URI

            .. code-block:: python

               from pyTooling.URI import URI

               uri = URI("tel", "+49-761-123456")
               print(uri)  # tel:+49-761-123456

         .. tab-item:: URI with a query

            .. code-block:: python

               from urllib.parse import quote

               from pyTooling.URI import KeySequencePair, KeyValuePair, URI

               uri = URI(
                 "mailto",
                 "user@example.org",
                 query=(
                   KeyValuePair("subject", quote("Good news")),
                   KeySequencePair("cc", ("a@example.org", "b@example.org"))
                 )
               )
               print(uri.Query["subject"])  # subject=Good%20news
               print(uri.Query["cc"])       # cc=a@example.org&cc=b@example.org


.. _STRUCT/Path/URI/Compare:

Comparing
*********

.. grid:: 2

   .. grid-item::
      :columns: 6

      URIs, URLs and URNs define no comparison of their own: ``==`` is ``True`` only for the same object, and two URIs
      parsed from the same string are different objects. Compare the strings instead, and use the string as key of a
      dictionary or as element of a set.

      The strings of two URIs are equal, if the URIs differ only in the case of the scheme or in the position of a
      repeated query key. No further normalization is applied: ``%7E`` and ``~`` are different, and so are
      ``EXAMPLE.org`` and ``example.org``.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Comparing URIs

            .. code-block:: python

               from pyTooling.URI import URI

               uri1 = URI.Parse("mailto:user@example.org")
               uri2 = URI.Parse("MAILTO:user@example.org")

               print(uri1 == uri2)            # False
               print(str(uri1) == str(uri2))  # True


.. _STRUCT/Path/URI/Convert:

Converting
**********

.. grid:: 2

   .. grid-item::
      :columns: 6

      :class:`str() <str>` writes a URI as ``scheme:scheme-specific-part[?query][#fragment]``.

      A URI is converted to another kind through its string. :meth:`URI.Parse <pyTooling.URI.URI.Parse>` already returns
      a URL or a URN where possible, so this is only needed for a URI created by hand, and for a DOI name written as
      ``doi:`` URI, which :meth:`DOI.Parse <pyTooling.URI.DOI.Parse>` reads.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: To a URL

            .. code-block:: python

               from pyTooling.URI import URI, URL

               uri = URI("https", "//example.org/api")
               url = URL.Parse(str(uri))
               print(url.Host)  # example.org

         .. tab-item:: To a DOI

            .. code-block:: python

               from pyTooling.URI import DOI, URI

               uri = URI.Parse("doi:10.1109/IEEESTD.2019.8938196")
               doi = DOI.Parse(str(uri))
               print(doi.URL)  # https://doi.org/10.1109/IEEESTD.2019.8938196


.. _STRUCT/Path/URI/Exceptions:

Raised Exceptions
*****************

A string, which can't be parsed, raises a :exc:`~pyTooling.URI.URLError` - also if it is read as a URL, a URN, a DOI
name or an SCP-like address. Most of these exceptions carry a note, which tells how to correct the string.

:meth:`URI.Parse <pyTooling.URI.URI.Parse>` raises:

* :exc:`~pyTooling.URI.URLError`, if the string has no scheme (``github.com``), holds a character :rfc:`3986` forbids
  (e.g. a space), or holds a non-ASCII character. Every error :meth:`URL.Parse <pyTooling.URI.URL.Parse>` or
  :meth:`URN.Parse <pyTooling.URI.URN.Parse>` finds is raised, too.
* :exc:`ValueError`, if the string is ``None``.
* :exc:`TypeError`, if the parameter is no string.

``URI(...)`` raises:

* :exc:`ValueError`, if the scheme is ``None`` or no scheme name, or if a key occurs twice in the query.
* :exc:`TypeError`, if a parameter has the wrong type, or if the query holds something else than query parameters.

.. code-block:: python

   from pyTooling.URI import URI, URLError

   try:
     uri = URI.Parse("mailto:Jane Doe@example.org")
   except URLError as ex:
     print(ex)               # Forbidden character when parsing URI 'mailto:Jane Doe@example.org'.
     print(ex.__notes__[0])  # Character ' ' is not allowed in a URI. Write it percent-encoded as '%20'.

.. note::

   :class:`urllib.error.URLError` of the standard library has the same name, but reports a failed request. A module
   using both imports one of them under another name.
