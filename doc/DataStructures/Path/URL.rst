.. _STRUCT/Path/URL:

Uniform Resource Locator (URL)
##############################

A :term:`URL` says where a resource is: on which host, and at which path on that host. The class
:class:`~pyTooling.URI.URL` in :mod:`pyTooling.URI` implements the syntax of :rfc:`3986` for a URI with an authority
(``//host``) and a hierarchical path. It is derived from :class:`~pyTooling.URI.URI`, as every URL is a URI.

.. seealso::

   :ref:`STRUCT/Path/URI`
      |rarr| The generic syntax of all identifiers, and how the parameters of a query are accessed.
   :ref:`STRUCT/Path/URN`
      |rarr| A URI of the scheme ``urn``, which names a resource without saying where it is.
   :ref:`STRUCT/Path/DOI`
      |rarr| The name of a publication, a standard or a dataset, which converts to the URL resolving it.

.. pytooling:canvas::
   :caption: The parts of a URL, named as the properties of :class:`~pyTooling.URI.URL` and its
             :class:`~pyTooling.URI.Host`.

   from PathDrawings import drawParts

   drawParts(
     canvas,
     (
       ("https", "Scheme"), ("://", None), ("paebbels", "User"), (":", None), ("topsecret", "Password"), ("@", None),
       ("example.org", "Hostname"), (":", None), ("8080", "Port"), ("/api/v1/items", "Path"), ("?", None),
       ("name=Riviera&page=2", "Query"), ("#", None), ("results", "Fragment")
     ),
     ((6, 8, "Host"), )
   )

.. code-block:: python

   from pyTooling.URI import URL

   url = URL.Parse("http://paebbels:xxx@semaphore.plc2.de:5000/api/v1/semaphore?name=Riviera&foo=bar#page2")
   print(url.Scheme)               # Protocols.HTTP
   print(url.User)                 # paebbels
   print(url.Password)             # xxx
   print(url.Host)                 # semaphore.plc2.de:5000
   print(url.Host.Port)            # 5000
   print(url.Path)                 # /api/v1/semaphore
   print(url.Query["name"].Value)  # Riviera
   print(url.Fragment)             # page2


.. _STRUCT/Path/URL/Parse:

Parsing
*******

:meth:`URL.Parse <pyTooling.URI.URL.Parse>` reads a URL as :rfc:`3986` writes an absolute URI with an
authority: a scheme followed by ``://``, a host with an optional user, password and port, then a path starting with a
slash, a :ref:`query <STRUCT/Path/URI/Query>` and a fragment. Only a ``file`` or ``unix`` URL may leave the host empty,
and then names an absolute path, e.g. ``file:///etc/hosts``.

.. code-block:: text

   scheme://[user[:password]@]host[:port][/path/to/file][?query][#fragment]

A string that isn't such a URL raises :exc:`~pyTooling.URI.URLError`: ``github.com`` names no scheme,
``http:///path`` no host. A relative reference like ``things/4711`` is no URL either; it is appended to one with
:meth:`URL.__truediv__ <pyTooling.URI.URL.__truediv__>`.

What is typed into a browser's address bar often has no scheme. ``URL.Parse(text, defaultScheme=Protocols.HTTPS)``
prepends one to a URL without ``scheme://``, as a browser does: ``www.example.org/path`` is read as
``https://www.example.org/path``, ``//example.org/path`` as ``https://example.org/path``. An error found in the
completed URL gets a note naming the prepended scheme. Without ``defaultScheme``, parsing stays strict.

.. code-block:: python

   from pyTooling.URI import Protocols, URL, URLError

   url = URL.Parse("www.example.org/path", defaultScheme=Protocols.HTTPS)
   print(url)  # https://www.example.org/path

   try:
     url = URL.Parse("www.example.org/path")
   except URLError as ex:
     print(ex)               # Missing scheme when parsing URL 'www.example.org/path'.
     print(ex.__notes__[0])  # A URL starts with a scheme followed by '://', e.g. 'https://'.

A port is a number after the host's ``:``. ``http://host:/x`` (no port) and ``ssh://git@github.com:org/repo.git`` (a
path instead of a port) raise :exc:`~pyTooling.URI.URLError`, and its note gives the URL as it was
probably meant: ``http://host/x``, ``ssh://git@github.com/org/repo.git``. Git's and scp's SCP-like address
``git@github.com:org/repo.git`` names no scheme; the notes offer :ref:`SCPAddress <STRUCT/Path/URL/SCP>` and give
its URL ``ssh://git@github.com/~/org/repo.git``. In ``file://C:/Windows``, the drive letter stands where
the host is; the note gives ``file:///C:/Windows``.


.. _STRUCT/Path/URL/IRI:

Internationalized Resource Identifiers (IRI)
********************************************

A URL of :rfc:`3986` holds ASCII characters only. An *Internationalized Resource Identifier* (IRI, :rfc:`3987`) is
the same syntax with Unicode characters allowed, and an internationalized domain name (IDN) in its host is carried as
*A-labels*, the ASCII form IDNA 2008 defines: ``xn--`` followed by the Punycode of the label.
:meth:`URL.Parse(url, iri=True) <pyTooling.URI.URL.Parse>` reads an IRI and maps it to a URL, as
:rfc:`RFC 3987, section 3.1 <3987#section-3.1>` describes:

* A Unicode host is converted to its A-labels by IDNA 2008 (:rfc:`5890`, :rfc:`5891`), after the mapping of
  `UTS #46 <https://www.unicode.org/reports/tr46/>`__.
* Every other non-ASCII character - in the user information, the path, the query and the fragment - is percent-encoded
  as UTF-8.

So the parsed :class:`~pyTooling.URI.URL` is an :rfc:`3986` URL either way, and :class:`str() <str>` renders it in
ASCII. :attr:`Host.UnicodeHostname <pyTooling.URI.Host.UnicodeHostname>` decodes the A-labels again, for a
user to read.

.. code-block:: python

   from pyTooling.URI import URL, URLError

   url = URL.Parse("https://www.müller.de/", iri=True)
   print(url)                       # https://www.xn--mller-kva.de/
   print(url.Host.Hostname)         # www.xn--mller-kva.de
   print(url.Host.UnicodeHostname)  # www.müller.de

   url = URL.Parse("https://de.wikipedia.org/wiki/Straße", iri=True)
   print(url)  # https://de.wikipedia.org/wiki/Stra%C3%9Fe

   try:
     url = URL.Parse("https://www.müller.de/")
   except URLError as ex:
     print(ex)  # Syntax error when parsing URL 'https://www.müller.de/'.

The host is mapped the way browsers map it. The `WHATWG URL Standard <https://url.spec.whatwg.org/#host-parsing>`__
converts a host with *domain to ASCII*, which is UTS #46 processing: case folding (``MÜLLER.de`` |rarr|
``xn--mller-kva.de``), width mapping of full-width letters and the ideographic full stop (``。``) as a dot, then IDNA
2008. It processes *non-transitionally*, as IDNA 2008 does: ``ß`` stays ``ß``, so ``straße.de`` is
``xn--strae-oqa.de`` - the domain DENIC registers -, where IDNA 2003 and Python's built-in ``idna`` codec map it to
``strasse.de``, a different domain. A character IDNA 2008 disallows, e.g. a symbol as in ``☃.net`` which IDNA 2003
accepted, raises :exc:`~pyTooling.URI.URLError` with IDNA's reason as note.

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Specification
     - What it decides here
   * - :rfc:`3986`
     - The syntax of a URL (URI), in ASCII. :meth:`~pyTooling.URI.URL.Parse` reads it by default.
   * - :rfc:`3987`
     - The IRI and its mapping to a URI: percent-encode UTF-8, convert the host with IDNA.
   * - :rfc:`5890`, :rfc:`5891`
     - IDNA 2008: A-labels and U-labels, and which characters a label may hold.
   * - `UTS #46 <https://www.unicode.org/reports/tr46/>`__
     - The mapping before IDNA 2008: case folding, width mapping, label separators; non-transitional.
   * - `WHATWG URL Standard <https://url.spec.whatwg.org/>`__
     - What browsers do: *domain to ASCII* with UTS #46, which :meth:`~pyTooling.URI.URL.Parse` follows.

The conversion needs the `idna <https://pypi.org/project/idna/>`__ package, installed by the extra ``idna``
(``pip install pyTooling[idna]``). Without it, converting a Unicode host or decoding an A-label raises
:exc:`~pyTooling.Exceptions.MissingDependencyError`; an IRI whose host is ASCII, and an ASCII host without A-labels,
need no package.


.. _STRUCT/Path/URL/SCP:

SCP-like Addresses
******************

scp, rsync and Git also write a remote file or repository as ``[user@]host:[path]``, e.g.
``git@github.com:org/repo.git`` (`scp(1) <https://man.openbsd.org/scp.1>`__, Git's *scp-like syntax*). That is no URL:
it names no scheme, no port, no query and no fragment, and a **relative** path starts in the user's home directory,
where a URL's path starts at the root.

.. pytooling:canvas::
   :caption: The parts of an SCP-like address, named as the properties of :class:`~pyTooling.URI.SCPAddress`.

   from PathDrawings import drawParts

   drawParts(
     canvas, (("git", "User"), ("@", None), ("github.com", "Host"), (":", None), ("org/repo.git", "Path"))
   )

:meth:`SCPAddress.Parse <pyTooling.URI.SCPAddress.Parse>` reads it into an
:class:`~pyTooling.URI.SCPAddress` - :attr:`~pyTooling.URI.SCPAddress.User`,
:attr:`~pyTooling.URI.SCPAddress.Host` and :attr:`~pyTooling.URI.SCPAddress.Path` -, and
:meth:`~pyTooling.URI.SCPAddress.ToURL` converts it to the ``ssh://`` URL naming the same location.

.. code-block:: python

   from pyTooling.URI import SCPAddress

   address = SCPAddress.Parse("git@github.com:org/repo.git")
   print(address.User)     # git
   print(address.Host)     # github.com
   print(address.Path)     # org/repo.git
   print(address.ToURL())  # ssh://git@github.com/~/org/repo.git

   address = SCPAddress.Parse("deploy@server:/srv/www")
   print(address.ToURL())  # ssh://deploy@server/srv/www

A URL can't express a path in the home directory; :meth:`~pyTooling.URI.SCPAddress.ToURL` writes it the way
Git does, as ``/~/``, and a path starting with ``~user`` keeps it. Not every SSH server expands ``~``; Git does.

As in Git, the first ``:`` separates the host, so the part before it holds no ``/``: ``./a:b`` is no SCP-like address.
A single letter before the ``:`` is a Windows drive letter (``C:/Windows``) and raises
:exc:`~pyTooling.URI.URLError`, as does an address with a scheme - a URL is read by
:meth:`URL.Parse <pyTooling.URI.URL.Parse>`.


.. _STRUCT/Path/URL/Protocols:

Protocols
*********

:class:`~pyTooling.URI.Protocols` lists the schemes a URL may have, and :attr:`URL.Scheme <pyTooling.URI.URL.Scheme>`
is one of its members. The scheme's name is the member's name in lower case. :meth:`URL.Parse
<pyTooling.URI.URL.Parse>` rejects any other scheme.

The enumeration is a :class:`~enum.Flag`: a secured scheme is the combination of the transport securing it and the plain
scheme.

.. list-table::
   :header-rows: 1
   :widths: 15 35 50

   * - Scheme
     - Combination
     - Protocol
   * - ``https``
     - ``TLS | HTTP``
     - HTTP secured by TLS
   * - ``ftps``
     - ``TLS | FTP``
     - FTP secured by TLS
   * - ``wss``
     - ``TLS | WS``
     - WebSocket secured by TLS
   * - ``ldaps``
     - ``TLS | LDAP``
     - LDAP secured by TLS
   * - ``mqtts``
     - ``TLS | MQTT``
     - MQTT secured by TLS
   * - ``amqps``
     - ``TLS | AMQP``
     - AMQP secured by TLS
   * - ``rediss``
     - ``TLS | REDIS``
     - Redis secured by TLS
   * - ``sftp``
     - ``SSH`` and a flag of its own
     - SSH File Transfer Protocol. It isn't FTP, so it doesn't contain ``FTP``.

.. grid:: 2

   .. grid-item::
      :columns: 6

      The operator ``in`` asks for one flag: whether a scheme is secured by TLS, or whether it is HTTP, secured or not.
      :attr:`~pyTooling.URI.Protocols.IsEncrypted` asks for both transports, TLS and SSH.

      The operator ``|`` adds a transport. Only a combination with a name is a scheme: there is no ``TLS | GIT``.

      ``postgres`` and ``postgresql`` name the same member. A URL parsed with ``postgresql://`` is written with
      ``postgres://``.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Asking for a flag

            .. code-block:: python

               from pyTooling.URI import Protocols, URL

               url = URL.Parse("https://example.org/")
               print(url.Scheme is Protocols.HTTPS)  # True
               print(Protocols.HTTP in url.Scheme)   # True
               print(Protocols.TLS in url.Scheme)    # True

               print(Protocols.TLS in Protocols.SFTP)  # False
               print(Protocols.SFTP.IsEncrypted)       # True
               print(Protocols.HTTP.IsEncrypted)       # False

         .. tab-item:: Combining

            .. code-block:: python

               from pyTooling.URI import Protocols

               print(Protocols.HTTP | Protocols.TLS)    # Protocols.HTTPS
               print(Protocols.HTTPS & ~Protocols.TLS)  # Protocols.HTTP
               print(Protocols["WSS"])                  # Protocols.WSS


.. _STRUCT/Path/URL/Host:

Host
****

.. grid:: 2

   .. grid-item::
      :columns: 6

      A :class:`~pyTooling.URI.Host` is the name or IP address of a host with an optional port. It has these read-only
      properties:

      * :attr:`~pyTooling.URI.Host.Hostname` is the host's name as it is written.
      * :attr:`~pyTooling.URI.Host.UnicodeHostname` is the name with its
        :ref:`A-labels <STRUCT/Path/URL/IRI>` decoded, for a user to read.
      * :attr:`~pyTooling.URI.Host.Port` is the port as an integer, or ``None``. The default port of a scheme isn't
        filled in.

      :class:`str() <str>` writes ``hostname`` or ``hostname:port``. :meth:`~pyTooling.URI.Host.Copy` returns a new
      object with the same values.

      An IPv6 address is written in brackets, which belong to :attr:`~pyTooling.URI.Host.Hostname`. The numbers of an IP
      address aren't checked; :mod:`ipaddress` does that.

      ``Host(hostname, port)`` creates a host by hand. A hostname of ``None`` or ``""``, and a port outside of 0 to
      65535 raise a :exc:`ValueError`, a value of a wrong type raises a :exc:`TypeError`. The characters of the hostname
      aren't checked.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Host of a URL

            .. code-block:: python

               from pyTooling.URI import URL

               host = URL.Parse("http://localhost:8080/").Host
               print(host)           # localhost:8080
               print(host.Hostname)  # localhost
               print(host.Port)      # 8080

               host = URL.Parse("https://example.org/").Host
               print(host.Port)  # None

         .. tab-item:: IP address

            .. code-block:: python

               from pyTooling.URI import URL

               host = URL.Parse("http://192.168.1.10:80/").Host
               print(host.Hostname)  # 192.168.1.10

               host = URL.Parse("http://[2001:db8::1]:80/").Host
               print(host.Hostname)  # [2001:db8::1]
               print(host.Port)      # 80

         .. tab-item:: By hand

            .. code-block:: python

               from pyTooling.URI import Host

               print(Host("example.org"))      # example.org
               print(Host("localhost", 8080))  # localhost:8080
               print(Host("[::1]", 8080))      # [::1]:8080


.. _STRUCT/Path/URL/Element:

Element
*******

An :class:`~pyTooling.URI.Element` is one name in a :ref:`path <STRUCT/Path/URL/Path>`, and :class:`str() <str>` returns
that name. It refers to the element before it as its parent; the parent of a parsed URL's first element is the URL's
:class:`~pyTooling.URI.Host`.

:meth:`Path.Parse <pyTooling.GenericPath.PathMixin.Parse>` and the ``/`` operator create the elements, so a program
rarely does. The class specializes :class:`~pyTooling.GenericPath.ElementMixin` for the path of a URL and adds nothing
to it.


.. _STRUCT/Path/URL/Path:

Path
****

.. grid:: 2

   .. grid-item::
      :columns: 6

      A :class:`~pyTooling.URI.Path` is a sequence of elements separated by ``/``. A path starting with ``/`` is
      *absolute*, every other path is *relative*. The path of a parsed URL is absolute or empty; the path of an
      :ref:`SCP-like address <STRUCT/Path/URL/SCP>` may be relative.

      * :meth:`Path.Parse <pyTooling.GenericPath.PathMixin.Parse>` reads a path from a string. It accepts every string:
        characters, which a URL can't hold, aren't rejected.
      * :class:`str() <str>` writes the path. Splitting this string gives the names of the elements, as a path has no
        method iterating them.
      * :func:`len` counts the elements. A slash at the end is followed by one more element, whose name is empty. ``/``
        and the empty path consist of this one element.
      * The operator ``/`` returns a new path with another path below this one. The right side is a string or a path. A
        slash at the end of the left side isn't doubled, and an absolute path on the right side replaces the left one.
        Another type raises a :exc:`TypeError`.
      * :meth:`~pyTooling.GenericPath.PathMixin.WithoutTrailingDelimiter` returns the path without a slash at the end.

      ``.`` and ``..`` are kept as elements; they aren't resolved.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Parsing

            .. code-block:: python

               from pyTooling.URI import Path

               path = Path.Parse("/api/v1/items")
               print(path)                  # /api/v1/items
               print(len(path))             # 3
               print(str(path).split("/"))  # ['', 'api', 'v1', 'items']

               print(len(Path.Parse("/api/v1/")))  # 3
               print(len(Path.Parse("/")))         # 1

         .. tab-item:: Appending

            .. code-block:: python

               from pyTooling.URI import Path

               path = Path.Parse("/api")
               print(path / "items/4711")              # /api/items/4711
               print(path / Path.Parse("items/4711"))  # /api/items/4711
               print(Path.Parse("/api/") / "items")    # /api/items
               print(path / "/login")                  # /login
               print(path / "../login")                # /api/../login

         .. tab-item:: Slash at the end

            .. code-block:: python

               from pyTooling.URI import Path

               path = Path.Parse("/api/")
               print(path.WithoutTrailingDelimiter())  # /api


.. _STRUCT/Path/URL/URL:

URL
***

A :class:`~pyTooling.URI.URL` combines a scheme, a host, a path and the optional parts. No method changes a URL: the
operations below return a new one.


.. _STRUCT/Path/URL/Properties:

Properties
==========

All properties are read-only.

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Property
     - Meaning
   * - :attr:`~pyTooling.URI.URL.Scheme`
     - The scheme as a member of :ref:`Protocols <STRUCT/Path/URL/Protocols>`.
   * - :attr:`~pyTooling.URI.URL.User`, :attr:`~pyTooling.URI.URL.Password`
     - The :ref:`credentials <STRUCT/Path/URL/Credentials>`, each a string or ``None``.
   * - :attr:`~pyTooling.URI.URL.Host`
     - The :ref:`host <STRUCT/Path/URL/Host>` with its port, or ``None`` for a ``file`` or ``unix`` URL without a host.
   * - :attr:`~pyTooling.URI.URL.Path`
     - The :ref:`path <STRUCT/Path/URL/Path>`. It is empty for a URL without a path.
   * - :attr:`~pyTooling.URI.URI.Query`
     - The parameters of the :ref:`query <STRUCT/Path/URI/Query>` as a dictionary, or ``None``.
   * - :attr:`~pyTooling.URI.URI.Fragment`
     - The text after the ``#``, or ``None``.
   * - :attr:`~pyTooling.URI.URL.SchemeSpecificPart`
     - ``//``, the credentials, the host and the path as one string.


.. _STRUCT/Path/URL/Create:

Creating a URL by Hand
======================

.. grid:: 2

   .. grid-item::
      :columns: 6

      A :class:`~pyTooling.URI.URL` is created from its scheme and its path. The parameters ``host``, ``user``,
      ``password``, ``query`` and ``fragment`` are optional. The query is an iterable of query parameters, as for a
      :ref:`URI <STRUCT/Path/URI/Create>`.

      The path is absolute, or the empty path ``Path.Parse("")``. The constructor checks the types of the parameters,
      but not whether the parts form a valid URL: :meth:`URL.Parse <pyTooling.URI.URL.Parse>` does that.

      A changed copy of a URL is created from the parts of the original one.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: URL

            .. code-block:: python

               from pyTooling.URI import Host, KeySequencePair, KeyValuePair, \
                                         Path, Protocols, URL

               url = URL(
                 Protocols.HTTPS,
                 Path.Parse("/search"),
                 Host("example.org"),
                 query=(
                   KeySequencePair("tag", ("python", "vhdl")),
                   KeyValuePair("page", "2")
                 )
               )
               print(url)  # https://example.org/search?tag=python&tag=vhdl&page=2

         .. tab-item:: Changed copy

            .. code-block:: python

               from pyTooling.URI import Protocols, URL

               url = URL.Parse("http://example.org/search?page=2")
               secured = URL(
                 url.Scheme | Protocols.TLS,
                 url.Path,
                 url.Host,
                 query=url.Query.values()
               )
               print(secured)  # https://example.org/search?page=2


.. _STRUCT/Path/URL/Append:

Appending a Resource
====================

.. grid:: 2

   .. grid-item::
      :columns: 6

      The operator ``/`` returns the URL of a resource below this one. The right side is a string or a
      :ref:`path <STRUCT/Path/URL/Path>`. A string may bring a query and a fragment; the ones of the left side are
      dropped. Scheme, credentials and host are kept.

      The path is appended as for two paths, so a string starting with ``/`` replaces the whole path. That differs from
      a link in a web page: there, ``items`` replaces the last element of ``/api/v1``, here it is appended.

      A string with a scheme or an authority (``//host``) and a string with a forbidden character raise a
      :exc:`~pyTooling.URI.URLError`, any other type raises a :exc:`TypeError`. A ``:`` in the first element is taken
      for a scheme; write it as ``%3A``. Non-ASCII characters aren't checked; :func:`urllib.parse.quote` encodes them.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Appending

            .. code-block:: python

               from pyTooling.URI import URL

               api = URL.Parse("https://example.org/api?lang=de")
               print(api / "items/4711")    # https://example.org/api/items/4711
               print(api / "items?page=2")  # https://example.org/api/items?page=2
               print(api / "/login")        # https://example.org/login

         .. tab-item:: Not a resource

            .. code-block:: python

               from pyTooling.URI import URL, URLError

               api = URL.Parse("https://example.org/api/v1")
               try:
                 url = api / "https://example.com/items"
               except URLError as ex:
                 print(ex)  # Relative reference 'https://example.com/items' names a scheme.


.. _STRUCT/Path/URL/TrailingSlash:

Removing a Trailing Slash
=========================

.. grid:: 2

   .. grid-item::
      :columns: 6

      ``https://example.org/api/`` and ``https://example.org/api`` are different URLs, although they usually name the
      same resource. :meth:`URL.WithoutTrailingSlash <pyTooling.URI.URL.WithoutTrailingSlash>` removes one slash at the
      end of the path and keeps all other parts. A URL without such a slash returns itself.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Trailing slash

            .. code-block:: python

               from pyTooling.URI import URL

               url = URL.Parse("https://example.org/api/?page=2")
               print(url.WithoutTrailingSlash())  # https://example.org/api?page=2


.. _STRUCT/Path/URL/Credentials:

Credentials
===========

.. grid:: 2

   .. grid-item::
      :columns: 6

      :attr:`~pyTooling.URI.URL.User` and :attr:`~pyTooling.URI.URL.Password` return the credentials as they are
      written: a percent-encoded character isn't decoded. In a user name or password, characters like ``@``, ``:`` and
      ``/`` have to be percent-encoded.

      A URL without credentials returns ``None`` for both, a URL with a user only returns ``None`` for the password. A
      password without a user isn't written by :class:`str() <str>`.

      .. attention::

         The password isn't hidden: :class:`str() <str>`, :func:`print` and
         :attr:`~pyTooling.URI.URL.SchemeSpecificPart` show it.

         The message and the notes of a :exc:`~pyTooling.URI.URLError` quote the string, which couldn't be parsed. In
         there, the password is replaced by ``***``. In a malformed URL, the end of the password can be ambiguous; then
         also the text up to the last ``@`` is replaced.

         The user name is shown. If it's an access token, ``URL.Parse(url, hideUsername=True)`` hides it, too.

      An ``@`` in a user name or password is written as ``%40``, else it's a :exc:`~pyTooling.URI.URLError`. A ``/``,
      ``?`` or ``#`` has to be percent-encoded, too: it ends the host. :rfc:`3986` allows an ``@`` in the path, so
      ``https://jane:p@x/y@example.org`` is a valid URL with the password ``p`` and the host ``x``.

      :meth:`URL.WithoutCredentials <pyTooling.URI.URL.WithoutCredentials>` returns the URL without user and password,
      e.g. to write it to a log file.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Reading

            .. code-block:: python

               from urllib.parse import unquote

               from pyTooling.URI import URL

               url = URL.Parse("https://jane:p%40ss@example.org/api")
               print(url.User)               # jane
               print(url.Password)           # p%40ss
               print(unquote(url.Password))  # p@ss

         .. tab-item:: Removing

            .. code-block:: python

               from pyTooling.URI import URL

               url = URL.Parse("https://jane:p%40ss@example.org/api")
               print(url)                       # https://jane:p%40ss@example.org/api
               print(url.WithoutCredentials())  # https://example.org/api

         .. tab-item:: Error message

            .. code-block:: python

               from pyTooling.URI import URL, URLError

               try:
                 url = URL.Parse("https://jane:secret@example.org:x/api")
               except URLError as ex:
                 print(ex)  # Port 'x' is not a number when parsing URL 'https://jane:***@example.org:x/api'.

               try:
                 url = URL.Parse("https://token@example.org:x/api", hideUsername=True)
               except URLError as ex:
                 print(ex)  # Port 'x' is not a number when parsing URL 'https://***@example.org:x/api'.


.. _STRUCT/Path/URL/Compare:

Comparing
=========

.. grid:: 2

   .. grid-item::
      :columns: 6

      A URL, a host and a path define no comparison of their own: ``==`` is ``True`` only for the same object. Compare
      the strings instead, and use the string as key of a dictionary.

      Apart from the scheme's case, URLs are kept as they are written. So two URLs naming the same resource have
      different strings, if e.g. the case of the host differs or only one of them names the default port.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: Comparing URLs

            .. code-block:: python

               from pyTooling.URI import URL

               url1 = URL.Parse("https://example.org/api")
               url2 = URL.Parse("HTTPS://example.org/api")
               url3 = URL.Parse("https://example.org:443/api")

               print(url1 == url2)            # False
               print(str(url1) == str(url2))  # True
               print(str(url1) == str(url3))  # False


.. _STRUCT/Path/URL/Convert:

Converting
==========

.. grid:: 2

   .. grid-item::
      :columns: 6

      :class:`str() <str>` writes the URL with all its parts, as other libraries expect it. As a URL is derived from
      :class:`~pyTooling.URI.URI`, it needs no conversion to a URI.

      The URL of a DOI resolver, ``https://doi.org/...``, is read by :meth:`DOI.Parse <pyTooling.URI.DOI.Parse>`; the
      :ref:`DOI name <STRUCT/Path/DOI>` converts back to it. An SCP-like address is
      :ref:`converted to a URL <STRUCT/Path/URL/SCP>`, but not the other way round.

   .. grid-item::
      :columns: 6

      .. tab-set::

         .. tab-item:: To a DOI

            .. code-block:: python

               from pyTooling.URI import DOI, URL

               url = URL.Parse("https://doi.org/10.1109/IEEESTD.2019.8938196")
               doi = DOI.Parse(str(url))
               print(doi)  # 10.1109/IEEESTD.2019.8938196


.. _STRUCT/Path/URL/Exceptions:

Raised Exceptions
*****************

:meth:`URL.Parse <pyTooling.URI.URL.Parse>` raises:

* :exc:`~pyTooling.URI.URLError`, if the string has no scheme or an unknown one, no host (except for ``file`` and
  ``unix``), an invalid port, an ``@`` in the user name or password, or a character, which isn't allowed. The
  same exception reports an IRI, whose host IDNA 2008 rejects.
* :exc:`~pyTooling.Exceptions.MissingDependencyError`, if an IRI has a Unicode host, and the package ``idna`` isn't
  installed.
* :exc:`ValueError`, if parameter ``url``, ``iri`` or ``hideUsername`` is ``None``.
* :exc:`TypeError`, if a parameter has the wrong type.

``URL(...)`` raises:

* :exc:`ValueError`, if the scheme is ``None``, or if a key occurs twice in the query.
* :exc:`TypeError`, if a parameter has the wrong type, or if the query holds something else than query parameters.

Most errors of :meth:`URL.Parse <pyTooling.URI.URL.Parse>` carry a note, which tells how to correct the URL:

.. code-block:: python

   from pyTooling.URI import URL, URLError

   try:
     url = URL.Parse("ssh://git@github.com:org/repo.git")
   except URLError as ex:
     print(ex)               # Port 'org' is not a number when parsing URL 'ssh://git@github.com:org/repo.git'.
     print(ex.__notes__[0])  # With a path after '/' instead, the URL is 'ssh://git@github.com/org/repo.git'.
