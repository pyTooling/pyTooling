.. _VERSIONING:

Versioning
##########

The :mod:`pyTooling.Versioning` package provides auxiliary classes to implement :ref:`VERSIONING/SemanticVersion`
(following `SemVer <https://semver.org/>`__ rules) and :ref:`VERSIONING/CalendarVersion` (following
`CalVer <https://calver.org/>`__ rules). The latter one has multiple variants due to the meaning of the version's parts
like: year-month version or year-week version.

Versions can be grouped by :ref:`version sets <VERSIONING/VersionSet>` and :ref:`version ranges <VERSIONING/VersionRange>`.


.. _VERSIONING/SemanticVersion:

Semantic Versioning
*******************

The :class:`~pyTooling.Versioning.SemanticVersion` class represents of a version number like ``v3.7.12``. It consists of
a major, minor and micro number. The micro number is also known as patch number. The minor and micro numbers are
optional, but usually used by most semantic version numbering schemes. In addition, optional parts can be added like a
prefix, a postfix or a build number.

.. hint::

   Given a version number ``MAJOR.MINOR.MICRO``, increment the:

   * ``MAJOR`` version when you make incompatible API changes,
   * ``MINOR`` version when you add functionality in a backwards compatible manner, and
   * ``MICRO`` version when you make backwards compatible bug fixes.
   * Additional labels for pre-release and build metadata are available as extensions to the ``MAJOR.MINOR.MICRO``
     format.

   Summary taken from `semver.org <https://semver.org/>`__.

.. grid:: 2

   .. grid-item::
      :columns: 6

      .. rubric:: Direct Instantiation

      A semantic version can be constructed from parts like major, minor and micro numbers.

      .. code-block:: python

         # Construct from numbers
         version = SemanticVersion(1, 5, 2)

      .. rubric:: Construction from String

      Alternatively, a semantic version can be created from a string containing a semantic version number by using the
      class-method :meth:`~pyTooling.Versioning.SemanticVersion.Parse`. The string is parsed and a semantic version gets
      returned.

      .. code-block:: python

         # Construct from string
         version = SemanticVersion.Parse("0.22.8")

      .. rubric:: Usage

      .. code-block:: python

         # Compare versions
         if version2 > version1:

         # Compare versions
         if version2 >= "1.4.8":

      .. rubric:: Features

      Prefix string
        Represents the prefix like: ``v`` (version), ``r`` (revision), ``i`` (internal version/release), ``ver``
        (version), ``rev`` (revision).

        :green:`v`\ 1.2.3

      Major number
        Represents the major version number in semantic version.

        v\ :green:`1`\ .2.3

      Minor number
        Represents the minor version number in semantic version.

        v1.\ :green:`2`\ .3

      Micro number
        Represents the micro or patch version number in semantic version.

        v1.2.\ :green:`3`

      Build number
        Represents the build number.

        v1.2.3.\ :green:`4`

      Release Level / Release number
        Distinguishes if a version is in *alpha*, *beta*, *release candidate* or *final* release level.

        v1.2.3.\ :green:`alpha4` |br|
        v1.2.3.\ :green:`beta4` |br|
        v1.2.3.\ :green:`rc4`

        A ``.`` or ``-`` may separate the release number, as SemVer writes it: ``v2.0.0-rc.1`` is ``v2.0.0.rc1``.

      Post number
        tbd

        v1.2.3.\ :green:`post4`

      Development number
        tbd

        v1.2.3.\ :green:`dev4`

      Postfix string
        v1.2.3+\ :green:`deb11u5` |br|
        v1.2.3+\ :green:`build.5`

        Identifiers separated by ``.`` or ``-``, like SemVer's build metadata. A postfix makes a version newer:
        ``v1.2.3 < v1.2.3+build.5 < v1.2.3+build.6``.
        It follows the version after ``+``, ``-`` or ``.``; after a ``.`` it doesn't start with a digit
        (``1.2.3.foo``), so ``1.2.3foo`` and a fifth number (``1.2.3.4.5``) are syntax errors.

      Comparison operators
        Operators for ``==``, ``!=``, ``<``, ``<=``, ``>``, ``>=``, ``>>``.

      String formatting
        The version number can be formatted as a string with a fixed formatting pattern based on present version parts
        as well as a user-defined formatting via :meth:`~pyTooling.Versioning.SemanticVersion.__format__`

      .. rubric:: Examples

      .. hlist::
         :columns: 3

         * ``v1``
         * ``r1.12``
         * ``i1.2.13+linux_86_64``
         * ``rev1.2.3.14``
         * ``v1.2.3-dev``
         * ``v1.2.3.dev23``
         * ``v1.2.3.alpha1``
         * ``v1.2.3.beta1``
         * ``v1.2.3.rc1+deb25``
         * ``1.2.8.post2``
         * ``1.2.8.post2.dev4``
         * ``v1.2.3.alpha4.post5.dev6+deb11u35``

   .. grid-item::
      :columns: 6

      .. rubric:: Condensed Class Definition

      .. class-diagram:: pyTooling.Versioning.SemanticVersion


.. _VERSIONING/SemVerVariants:

Variants
========

.. tab-set::

   .. tab-item:: Python Version

      .. grid:: 2

         .. grid-item::
            :columns: 6

            .. rubric:: Examples

            * 3.13.0
            * 3.13.0a4
            * 3.13.0b2
            * 3.13.0rc2
            * 10.0.0.dev0

            :meth:`~pyTooling.Versioning.PythonVersion.Parse` also accepts the spellings :pep:`440` normalizes. A
            parsed version keeps its spelling and compares equal to its normalized form, which
            :meth:`~pyTooling.Versioning.PythonVersion.Normalize` returns, as does ``Parse(..., normalize=True)``:

            .. list-table::
               :header-rows: 1
               :widths: 30 30 25 15

               * - Parsed
                 - Written
                 - Normalized
                 - Release level
               * - ``10.0.0-rc1``
                 - ``10.0.0rc1``
                 - ``10.0.0rc1``
                 - rc
               * - ``10.0.0-pre1``
                 - ``10.0.0pre1``
                 - ``10.0.0rc1``
                 - rc
               * - ``10.0.0-preview1``
                 - ``10.0.0preview1``
                 - ``10.0.0rc1``
                 - rc
               * - ``10.0.0c1``
                 - ``10.0.0c1``
                 - ``10.0.0rc1``
                 - gamma |rarr| rc
               * - ``10.0.0-dev``
                 - ``10.0.0-dev``
                 - ``10.0.0.dev0``
                 - dev |rarr| final
               * - ``10.0.0.dev``
                 - ``10.0.0-dev``
                 - ``10.0.0.dev0``
                 - dev |rarr| final
               * - ``v10.0.0-rc1``
                 - ``v10.0.0rc1``
                 - ``10.0.0rc1``
                 - rc
               * - ``10.0.0-RC.1``
                 - ``10.0.0rc1``
                 - ``10.0.0rc1``
                 - rc
               * - ``10.0.0rev1``, ``10.0.0-r1``, ``10.0.0-1``
                 - ``10.0.0.post1``
                 - ``10.0.0.post1``
                 - final
               * - ``10.0.0.post``
                 - ``10.0.0.post0``
                 - ``10.0.0.post0``
                 - final
               * - ``10.0.0rc1_dev-2``
                 - ``10.0.0rc1.dev2``
                 - ``10.0.0rc1.dev2``
                 - rc
               * - ``10.0.0+Ubuntu-1``
                 - ``10.0.0+Ubuntu-1``
                 - ``10.0.0+ubuntu.1``
                 - final

            Every spelling is case-insensitive, and ``.``, ``-`` or ``_`` may separate the parts. A local version keeps
            its spelling, and is compared in its normalized form.

            :class:`~pyTooling.Versioning.SemanticVersion` reads ``pre`` and ``preview`` as a release candidate, too,
            but keeps its own meaning of ``c`` (*gamma*) and ``-dev`` (a release level): there, ``10.0.0c1`` isn't
            ``10.0.0rc1``.

            A release level without a number has the number 0, as :pep:`440` normalizes ``1.0a`` to ``1.0a0`` - so
            ``1.0.0-alpha`` is an alpha release, not a final release with the postfix ``alpha``. A fourth numeric
            component is the build number, and ``1.2.3.4`` is written back as such.

         .. grid-item::
            :columns: 6

            .. rubric:: Condensed Class Definition

            .. code-block:: Python

               @export
               class PythonVersion(SemanticVersion):
                 @classmethod
                 def Parse(
                   cls,
                   versionString: Nullable[str],
                   validator:     Nullable[Callable[[SemanticVersion], bool]] = None,
                   *,
                   normalize:     bool = False
                 ) -> PythonVersion:
                   pass

                 def Normalize(self) -> PythonVersion:
                   pass

                 @classmethod
                 def FromSysVersionInfo(cls) -> PythonVersion:
                   pass


.. _VERSIONING/CalendarVersion:

Calendar Versioning
*******************

The :class:`~pyTooling.Versioning.CalendarVersion` class represents of a version number like ``2021.10``.

.. grid:: 2

   .. grid-item::
      :columns: 6

      .. rubric:: Direct Instantiation

      Alternatively, a calendar version can be constructed from parts like major, minor and micro numbers. The
      unified naming of parts can be used to map years to major numbers, months to minor numbers, etc.

      .. code-block:: python

         # Construct from numbers
         version = CalendarVersion(2024, 5)

      .. rubric:: Construction from String

      A calendar version can be created from a string containing a calendar version number by using the class-method
      :meth:`~pyTooling.Versioning.CalendarVersion.Parse`. The string is parsed and a calendar version gets returned.

      .. code-block:: python

         # Construct from string
         version = CalendarVersion.Parse("2024.05")

      .. rubric:: Usage

      .. code-block:: python

         # Compare versions
         if version2 > version1:

         # Compare versions
         if version2 >= "2023.02":

      .. rubric:: Features

      Major number
        Represents the major version number in semantic version.

      Minor number
        Represents the minor version number in semantic version.

      Micro number
        Represents the micro or patch version number in semantic version.

      Build number
        Represents the build number: the numeric part following the parts a class describes, e.g. ``3`` in
        ``2024.10.15.3`` or, for a :class:`~pyTooling.Versioning.YearMonthVersion`, in ``2024.10.3``.

      Release level
        A pre-release like ``2024.01a1``, ``2024.01-rc1`` or ``2024.01-dev``, as for a semantic version.

      Post-release and development release
        ``2024.01.post2`` and ``2024.01.dev3``.

      Prefix string
        Represents the prefix like: ``v`` (version), ``r`` (revision), ``i`` (internal version/release), ``ver``
        (version), ``rev`` (revision).

      Postfix string
        Anything following the version, e.g. ``deadbeef`` in ``2024.10.15+deadbeef`` or ``a`` in OSVVM's
        ``2025.06a``.

      Comparison operators
        Operators for ``==``, ``!=``, ``<``, ``<=``, ``>``, ``>=``, ``>>``.

      .. rubric:: Spellings

      A ``.`` or ``-`` may separate a release level from the numbers and from its own number. A release level spelled
      out may omit its number, which is 0 then; a letter without a number is a postfix. A version is written in one
      spelling, which parses back into an equal version:

      .. list-table::
         :header-rows: 1
         :widths: 40 30 30

         * - Parsed
           - Written
           - Meaning
         * - ``2024.01a1``, ``2024.01.a1``, ``2024.01-a.1``
           - ``2024.1.alpha1``
           - alpha 1
         * - ``2024.01-rc``
           - ``2024.1.rc0``
           - release candidate 0
         * - ``2024.01-dev``
           - ``2024.1-dev``
           - development release
         * - ``2024.01.post2.dev3``
           - ``2024.1.post2.dev3``
           - development release of a post-release
         * - ``2025.06a``
           - ``2025.6a``
           - postfix ``a``
         * - ``2025.06-a``
           - ``2025.6-a``
           - postfix ``a``
         * - ``2024.10.15+deadbeef``
           - ``2024.10.15+deadbeef``
           - postfix ``deadbeef``

      Pre-releases are older than their release; a postfix and a build number make a version newer:
      ``2025.06rc1 < 2025.06 < 2025.06a < 2025.06b < 2025.06.1``. Two postfixes compare as strings.

      A version keeps the separator written in front of its postfix - ``+``, ``.``, ``-`` or none
      (:attr:`~pyTooling.Versioning.CalendarVersion.PostfixSeparator`) - and writes it back; equality and hash ignore
      it. A constructed version writes ``+``, unless its ``postfixSeparator`` says otherwise.

   .. grid-item::
      :columns: 6

      .. rubric:: Condensed Class Definition

      .. class-diagram:: pyTooling.Versioning.CalendarVersion


.. _VERSIONING/CalVerVariants:

Variants
========

.. hint::

   Calendar versions have multiple format variants:

   * ``YY.MINOR.MICRO``
   * ``YYYY.MINOR.MICRO``
   * ``YY.MM``
   * ``YYYY.0M``
   * ``YYYY.MM.DD``
   * ``YYYY.MM.DD_MICRO``
   * ``YYYY-MM-DD``

   Formats taken from `calver.org <https://calver.org/>`__.

.. tab-set::

   .. tab-item:: Year-Month Version

      .. grid:: 2

         .. grid-item::
            :columns: 6

            .. rubric:: Direct Instantiation

            A year-month version can be constructed from year and month numbers.

            .. code-block:: python

               # Construct from numbers
               version = YearMonthVersion(2024, 5)

            .. rubric:: Construction from String

            A semantic version can also be created from a string containing a year-month version number by using the
            class-method :meth:`~pyTooling.Versioning.YearMonthVersion.Parse`. The string is parsed and a year-month
            version gets returned.

            .. code-block:: python

               # Construct from string
               version = YearMonthVersion.Parse("2024.05")

            .. rubric:: Examples

            * OSVVM: 2024.07, 2025.06a
            * Ubuntu: 2024.10

         .. grid-item::
            :columns: 6

            .. rubric:: Condensed Class Definition

            .. code-block:: Python

               @export
               class YearMonthVersion(CalendarVersion):
                 @classmethod
                 def Parse(cls, versionString: Nullable[str], validator: Nullable[Callable[[YearMonthVersion], bool]] = None) -> YearMonthVersion:
                   pass

                 @readonly
                 def Year(self) -> int:
                   pass

                 @readonly
                 def Month(self) -> int:
                   pass


   .. tab-item:: Year-Week Version

      .. grid:: 2

         .. grid-item::
            :columns: 6

            .. rubric:: Direct Instantiation

            A year-week version can be constructed from year and month numbers.

            .. code-block:: python

               # Construct from numbers
               version = YearWeekVersion(2024, 5)

            .. rubric:: Construction from String

            A semantic version can also be created from a string containing a year-week version number by using the
            class-method :meth:`~pyTooling.Versioning.YearWeekVersion.Parse`. The string is parsed and a year-week
            version gets returned.

            .. code-block:: python

               # Construct from string
               version = YearWeekVersion.Parse("2024.05")

            .. rubric:: Examples

            * Production date codes

         .. grid-item::
            :columns: 6

            .. rubric:: Condensed Class Definition

            .. code-block:: Python

               @export
               class YearWeekVersion(CalendarVersion):
                 @classmethod
                 def Parse(cls, versionString: Nullable[str], validator: Nullable[Callable[[YearWeekVersion], bool]] = None) -> YearWeekVersion:
                   pass

                 @readonly
                 def Year(self) -> int:
                   pass

                 @readonly
                 def Week(self) -> int:
                   pass


   .. tab-item:: Year-Release Version

      .. grid:: 2

         .. grid-item::
            :columns: 6

            .. rubric:: Direct Instantiation

            A year-release version can be constructed from year and release numbers.

            .. code-block:: python

               # Construct from numbers
               version = YearReleaseVersion(2024, 2)

            .. rubric:: Construction from String

            A year-release version can also be created from a string containing a year-release version number by using
            the class-method :meth:`~pyTooling.Versioning.YearReleaseVersion.Parse`. The string is parsed and a
            year-release version gets returned.

            .. code-block:: python

               # Construct from string
               version = YearReleaseVersion.Parse("2024.2")

            .. rubric:: Letter Form

            The release may be written as a letter, its ordinal in the alphabet: ``2004b`` is release 2 of 2004, and
            ``2004b.2`` is build 2 of it. Parameter ``letter`` asks for this form, which is recorded as
            :attr:`Parts.Letter <pyTooling.Versioning.Parts.Letter>` in the version's parts;
            :meth:`~pyTooling.Versioning.YearReleaseVersion.__str__` writes it, and
            :attr:`~pyTooling.Versioning.YearReleaseVersion.Letter` returns the letter.

            .. code-block:: python

               # Construct from numbers
               version = YearReleaseVersion(2004, 2, 2, letter=True)    # 2004b.2

               # Construct from string
               version = YearReleaseVersion.Parse("2004b.2", letter=True)

            The letter form is a spelling: ``2004b`` equals ``2004.2`` and has the same hash, although their parts
            differ, and versions sort by year, release and build number: ``2004a < 2004b < 2004b.2 < 2004d``.

            .. attention::

               Without ``letter``, :meth:`~pyTooling.Versioning.YearReleaseVersion.Parse` reads a letter without a
               number as a postfix, as of every calendar version: ``2004b`` is ``2004`` with postfix ``b``. A
               :pep:`440` parser reads some of these version numbers as something else: ``2004a`` as an alpha
               release, ``2004b.2`` as beta 2 and ``2005r`` as a post-release, while ``2013d`` is invalid.

            .. rubric:: Comparison with Python Versions

            A year-release version compares with a :class:`~pyTooling.Versioning.PythonVersion` by year, release and
            build number: ``2013d < 2013.6``. The two are never equal; on equal numbers, the year-release version is the
            older one.

            .. rubric:: Examples

            * Vivado: 2024.1
            * IANA time zone database: 2024a
            * pytz until 2013: 2004b.2, 2013d

         .. grid-item::
            :columns: 6

            .. rubric:: Condensed Class Definition

            .. class-diagram:: pyTooling.Versioning.YearReleaseVersion


   .. tab-item:: Year-Month-Day Version

      .. grid:: 2

         .. grid-item::
            :columns: 6

            .. rubric:: Direct Instantiation

            A year-month-day version can be constructed from year, month and day numbers.

            .. code-block:: python

               # Construct from numbers
               version = YearMonthDayVersion(2024, 10, 5)

            .. rubric:: Construction from String

            A year-month-day version can also be created from a string containing a year-month-day version number by
            using the class-method :meth:`~pyTooling.Versioning.YearMonthDayVersion.Parse`. The string is parsed and a
            year-month-day version gets returned. ``2024.10`` is accepted with day 0; a validator rejects it (see
            :ref:`VERSIONING/Validators`).

            .. code-block:: python

               # Construct from string
               version = YearMonthDayVersion.Parse("2024.10.05")

            .. rubric:: Examples

            * Furo: 2024.04.27

         .. grid-item::
            :columns: 6

            .. rubric:: Condensed Class Definition

            .. code-block:: Python

               @export
               class YearMonthDayVersion(CalendarVersion):
                 @classmethod
                 def Parse(cls, versionString: Nullable[str], validator: Nullable[Callable[[YearMonthDayVersion], bool]] = None) -> YearMonthDayVersion:
                   pass

                 @readonly
                 def Year(self) -> int:
                   pass

                 @readonly
                 def Month(self) -> int:
                   pass

                 @readonly
                 def Day(self) -> int:
                   pass

.. _VERSIONING/VersionRange:

VersionRange
************

.. grid:: 2

   .. grid-item::
      :columns: 6

      A :class:`~pyTooling.Versioning.VersionRange` defines a range of versions reaching from a lower to an upper bound.
      It equivalently supports :ref:`semantic <VERSIONING/SemanticVersion>` and :ref:`calendar <VERSIONING/CalendarVersion>`
      versions or derived subclasses thereof. When initializing a version range, an optional
      :class:`~pyTooling.Versioning.RangeBoundHandling` flag specifies if the bounds are inclusive (default) or
      exclusive.

      .. rubric:: Features

      Access bounds and bound handling behavior
        The lower bound of the version range can be read or updated by accessing the
        :attr:`~pyTooling.Versioning.VersionRange.LowerBound` property. Similarly, the upper bound of the version range
        can be read or updated by accessing the :attr:`~pyTooling.Versioning.VersionRange.UpperBound` property.

        The behavior how lower and upper bound are handled can be read or modified by accessing the
        :attr:`~pyTooling.Versioning.VersionRange.BoundHandling` property.

      Comparison of two version ranges
        A version range can be compare to another version range using comparison operators: ``<``, ``<=``, ``>``, ``>=``.

      Comparison of a version range and a version
        A version can be compared with a version range and vise versa using comparison operators: ``<``, ``<=``, ``>``,
        ``>=``.

        The behavior is influenced by the bound handling behavior.

      Contains checks
        A version can be checked if it's contained in a version range using *contains* operators: ``in``, ``not in``.

        The behavior is influenced by the bound handling behavior.

      Intersection
        Two version ranges can be intersected using the ``&`` operator creating a new version range.

        In case of an empty intersection result, an exception is raised.

   .. grid-item::
      :columns: 6

      .. rubric:: Condensed Class Definition

      .. code-block:: python

         @export
         class VersionRange(Generic[V], metaclass=ExtendedType, slots=True):
            def __init__(self, lowerBound: V, upperBound: V, boundHandling: RangeBoundHandling = RangeBoundHandling.BothBoundsInclusive) -> None:

            @property
            def LowerBound(self) -> V:
              pass

            @property
            def UpperBound(self) -> V:
              pass

            @property
            def BoundHandling(self) -> RangeBoundHandling:
              pass

            def __and__(self, other: Any) -> VersionRange[T]:
              pass

            def __lt__(self, other: Any) -> bool:
              pass

            def __le__(self, other: Any) -> bool:
              pass

            def __gt__(self, other: Any) -> bool:
              pass

            def __ge__(self, other: Any) -> bool:
              pass

            def __contains__(self, version: Version) -> bool:
              pass

      .. tab-set::

         .. tab-item:: Instantiation (Inclusive Bounds)

            .. code-block:: python

               from pyTooling.Versioning import SemanticVersion, VersionRange

               versionRange = VersionRange(
                 lowerBound=SemanticVersion(1, 0, 0),
                 upperBound=SemanticVersion(1, 9, 0)
               )

               testVersion = SemanticVersion(1, 4, 3)
               if testVersion in versionRange:
                 pass

         .. tab-item:: Instantiation (Exclusive Upper Bound)

            .. code-block:: python

               from pyTooling.Versioning import SemanticVersion, VersionRange

               versionRange = VersionRange(
                 lowerBound=YearWeekVersion(2023, 34),
                 upperBound=YearWeekVersion(2023, 51),
                 boundHandling=RangeBoundHandling.UpperBoundExclusive)
               )

               testVersion = YearWeekVersion(2023, 51)
               if testVersion not in versionRange:
                 pass


.. _VERSIONING/VersionSet:

VersionSet
**********

.. grid:: 2

   .. grid-item::
      :columns: 6

      A :class:`~pyTooling.Versioning.VersionSet` defines an ordered set (actually a list) of versions. It equivalently
      supports :ref:`semantic <VERSIONING/SemanticVersion>` and :ref:`calendar <VERSIONING/CalendarVersion>` versions or
      derived subclasses thereof.

      .. rubric:: Features

      Accessing versions in the set
        The versions within a version set can be accessed via index operation (``__getitem__``) or iterating
        (``__iter__``) the version set.

        The number of elements is accessible via length operation (``__len__``).

      Comparison of two version sets
        A version set can be compare to another version set using comparison operators: ``<``, ``<=``, ``>``, ``>=``.

      Comparison of a version set and a version
        A version can be compared with a version set and vise versa using comparison operators: ``<``, ``<=``, ``>``,
        ``>=``.

      Contains checks
        A version can be checked if it's contained in a version set using *contains* operators: ``in``, ``not in``.

      Intersection
        Two version set can be intersected using the ``&`` operator creating a new version set.

        In case of an empty intersection result, an exception is raised.

      Union
        Two version sets can be united using the ``|`` operator creating a new version set.


   .. grid-item::
      :columns: 6

      .. rubric:: Condensed Class Definition

      .. code-block:: python

         @export
         class VersionSet(Generic[V], metaclass=ExtendedType, slots=True):
            def __init__(self, versions: Union[Version, Iterable[V]]):
              pass

            def __and__(self, other: VersionSet[V]) -> VersionSet[T]:
              pass

            def __or__(self, other: VersionSet[V]) -> VersionSet[T]:
              pass

            def __lt__(self, other: Any) -> bool:
              pass

            def __le__(self, other: Any) -> bool:
              pass

            def __gt__(self, other: Any) -> bool:
              pass

            def __ge__(self, other: Any) -> bool:
              pass

            def __contains__(self, version: V) -> bool:
              pass

            def __len__(self) -> int:
              pass

            def __iter__(self) -> Iterator[V]:
              pass

            def __getitem__(self, index: int) -> V:
              pass

      .. tab-set::

         .. tab-item:: Instantiation

            .. code-block:: python

               from pyTooling.Versioning import SemanticVersion, VersionSet

               versionSet = VersionSet((
                 YearMonthVersion(2024, 4),
                 YearMonthVersion(2025, 1),
                 YearMonthVersion(2019, 3)
               ))

               testVersion = YearMonthVersion(2019, 3)
               if testVersion in versionSet:
                 pass

         .. tab-item:: Iterating Elements

            .. code-block:: python

               from pyTooling.Versioning import SemanticVersion, VersionSet

               versionSet = VersionSet((
                 YearMonthVersion(2024, 4),
                 YearMonthVersion(2025, 1),
                 YearMonthVersion(2019, 3)
               ))

               for version in versionSet:
                 pass


.. _VERSIONING/Constraints:

Version Constraints and Expressions
***********************************

A :class:`~pyTooling.Versioning.VersionRange` says which versions are acceptable; a **version expression** is how a
packaging ecosystem *writes* that down - ``>=1.2.0,<2.0.0`` in a requirements file, ``^1.2.3`` in a
:file:`package.json`, ``(>= 1.2.0)`` in a :file:`debian/control`.

.. _VERSIONING/Constraints/Expression:

VersionExpression
=================

A :class:`~pyTooling.Versioning.VersionExpression` is a **conjunction** of constraints: every one of them has to be
satisfied, which is what separating them means in every ecosystem that has the notion.

.. code-block:: Python

   from pyTooling.Versioning import VersionExpression, SemanticVersion

   expression = VersionExpression.Parse(">=1.2.0,<2.0.0")

   SemanticVersion.Parse("1.5.0") in expression   # True
   SemanticVersion.Parse("2.0.0") in expression   # False

An expression with **no** constraints matches every version, and
:attr:`~pyTooling.Versioning.VersionExpression.MatchesAnyVersion` reports it - so *no version restriction* is a value
its callers can carry rather than a case they have to special-case.

:attr:`~pyTooling.Versioning.VersionExpression.Constraints` gives the individual
:class:`~pyTooling.Versioning.VersionConstraint` objects, and
:meth:`~pyTooling.Versioning.VersionExpression.ToVersionRange` collapses the whole expression into the single
:ref:`VersionRange <VERSIONING/VersionRange>` it describes - which is the bridge between how a dependency is written
and how it is reasoned about.

.. _VERSIONING/Constraints/Constraint:

VersionConstraint
=================

One :class:`~pyTooling.Versioning.VersionConstraint` is one comparison: a
:class:`~pyTooling.Versioning.VersionComparison` and the version it compares against.

.. list-table::
   :header-rows: 1
   :widths: 25 30 45

   * - Written
     - ``VersionComparison``
     - Meaning
   * - ``==`` ``!=``
     - ``Equal`` ``Unequal``
     - Exactly this version, or anything but it.
   * - ``<`` ``<=`` ``>`` ``>=``
     - ``LessThan`` … ``GreaterThanOrEqual``
     - The four ordering comparisons.
   * - ``~=``
     - ``CompatibleRelease``
     - :pep:`440`'s *compatible release*.
   * - ``^``
     - ``Caret``
     - npm's *may not change the leftmost non-zero part*.
   * - ``~``
     - ``Tilde``
     - npm's *may not change the minor part*.

The last three are **shorthands for a range**, and they are what
:class:`~pyTooling.Versioning.RangeVersionConstraint` implements: *at least the version written, and below a bound
derived from it*. The derived bound is readable as
:attr:`~pyTooling.Versioning.RangeVersionConstraint.UpperBound`, and each subclass derives it differently:

.. list-table::
   :header-rows: 1
   :widths: 32 20 48

   * - Class
     - Example
     - Upper bound
   * - :class:`~pyTooling.Versioning.CompatibleVersionConstraint`
     - ``~=1.2.3``
     - ``1.3.0`` - drop the last part written, increment what becomes the last.
   * - :class:`~pyTooling.Versioning.CaretVersionConstraint`
     - ``^1.2.3``
     - ``2.0.0`` - increment the leftmost non-zero part that was written.
   * - :class:`~pyTooling.Versioning.TildeVersionConstraint`
     - ``~1.2.3``
     - ``1.3.0`` - increment the minor part, or the major one when no minor part was written.

.. attention::

   ``~=`` and ``~`` are **not** the same operator: :pep:`440`'s ``~=`` depends on how many parts were written, while
   npm's ``~`` always works on the minor part. They agree for ``1.2.3`` and disagree for ``1.2``.

.. _VERSIONING/Constraints/Dialects:

Dialects
========

The operators above are not spelled the same everywhere, so an expression is parsed by the class belonging to the
ecosystem it was written in.

.. list-table::
   :header-rows: 1
   :widths: 30 20 50

   * - Class
     - Separator
     - Differences
   * - :class:`~pyTooling.Versioning.PythonVersionExpression`
     - ``,``
     - :pep:`440`: the six ordering comparisons plus ``~=``. Versions parse as
       :class:`~pyTooling.Versioning.PythonVersion`.
   * - :class:`~pyTooling.Versioning.NPMVersionExpression`
     - whitespace
     - Equality is ``=``, never ``==``; there is no ``!=``; adds ``^`` and ``~``. A comma is a syntax error.
   * - :class:`~pyTooling.Versioning.DebianVersionExpression`
     - ``,``
     - Strict comparisons are ``<<`` and ``>>``, equality is ``=``, and there is no ``!=``.

.. attention::

   :class:`~pyTooling.Versioning.DebianVersionExpression` deliberately **rejects** the obsolete ``<`` and ``>``.
   :program:`dpkg` still accepts them with a warning, because they historically meant ``<=`` and ``>=`` - reading
   them as the strict operators would silently invert their meaning.


.. _VERSIONING/Epoch:

Epoch
*****

An **epoch** outranks every other part of a version number, and exists for the case a project's versioning scheme
changed so that the new numbers sort below the old ones. It is readable as
:attr:`~pyTooling.Versioning.Version.Epoch`, and it is present only when the parsed string stated one.

The separator differs by scheme: :class:`~pyTooling.Versioning.SemanticVersion` writes ``1:1.2.3``, while
:class:`~pyTooling.Versioning.PythonVersion` writes ``1!1.2.3`` as :pep:`440` prescribes.


.. _VERSIONING/Validators:

Validators
**********

A version parsed from an untrusted string can carry any number, which is a problem when it has to fit a fixed-width
field later. A **validator** is a callable given to the parser, and it rejects a version instead of letting it
through.

Three factories build one:

* :func:`~pyTooling.Versioning.WordSizeValidator` - bounds each part by a number of **bits**, for a version that has
  to fit a hardware register or a packed struct;
* :func:`~pyTooling.Versioning.MaxValueValidator` - bounds each part by an explicit **maximum**;
* :func:`~pyTooling.Versioning.PartsValidator` - requires or forbids **parts** and bounds the minor and micro number
  by a **range**, e.g. a complete date.

The first two take one limit for every part (``bits`` / ``max``) or a limit per part (``majorBits``, ``minorBits``,
``microBits``, …), so the common case is one argument. :func:`~pyTooling.Versioning.PartsValidator` names the parts
by :class:`~pyTooling.Versioning.Parts`, whose aliases ``Year``, ``Month``, ``Week`` and ``Day`` fit calendar
versions:

.. code-block:: Python

   # A date YYYY.MM.DD: three parts, no build number, month 1 to 12, day 1 to 31
   date = PartsValidator(
     Parts.Year | Parts.Month | Parts.Day, Parts.Build, minorRange=range(1, 13), microRange=range(1, 32)
   )

   version = YearMonthDayVersion.Parse("2026.12.06", validator=date)   # 2026.12.6
   version = YearMonthDayVersion.Parse("2026.12", validator=date)      # ValueError: Field 'Version.Micro' is missing.

A rejected version raises :exc:`~pyTooling.Versioning.VersionValidatorError`, whose ``Version`` property is the
version that was rejected.



.. _VERSIONING/Competitors:

Competing Solutions
*******************

:mod:`pyTooling.Versioning` puts several version schemes - semantic versions, :pep:`440` versions and four calendar
schemes - and three dialects of version expressions - :pep:`440`, npm and Debian - behind one API of
:class:`~pyTooling.Versioning.Version`, :class:`~pyTooling.Versioning.VersionRange` and
:class:`~pyTooling.Versioning.VersionSet`. Each package below covers one scheme more completely, except for univers,
which covers many schemes by building on scheme-specific packages. For calendar versions, the packages on PyPI -
:pypi:`calver`, :pypi:`bumpver` - write or bump a version number in a project's files; none of them parses and compares
one.


.. _VERSIONING/Competitors/packaging:

packaging
=========

Source: :gh:`packaging <pypa/packaging>`, on PyPI as :pypi:`packaging`. Version 26.4, compared in January 2027.

.. rubric:: Disadvantages

* It knows :pep:`440` only: no semantic versions, calendar versions, or npm and Debian expressions.

.. rubric:: Standoff

* Versions are compared, and an expression answers whether a version matches.
* Ranges of versions are intersected and united.

.. rubric:: Advantages

* It's the reference implementation of :pep:`440`, which pip uses. Where :class:`~pyTooling.Versioning.PythonVersion`
  and packaging disagree, packaging is right.
* It parses release segments of any length, which :class:`~pyTooling.Versioning.PythonVersion` limits to four numbers,
  the operator ``===`` and the wildcard of ``==1.2.*``.
* A ``SpecifierSet`` handles pre-releases as pip does, and filters an iterable of versions.
* A range can be complemented, and two ranges can be subtracted or tested for being a subset.


.. _VERSIONING/Competitors/semver:

semver
======

Source: :gh:`python-semver <python-semver/python-semver>`, on PyPI as :pypi:`semver`.
Version 3.2.2, compared in January 2027.

.. rubric:: Disadvantages

* It knows semantic versions only. ``match()`` checks one comparison, as ``>=1.0.0``, not an expression of several.

.. rubric:: Standoff

* A version is parsed into its parts, which are read as properties, and versions are compared.

.. rubric:: Advantages

* It supports the whole grammar and order of SemVer 2.0.0, including pre-releases as ``1.0.0-alpha.beta`` and
  ``1.0.0-x.7.z.92``. :class:`~pyTooling.Versioning.SemanticVersion` knows a release level with one number, as
  ``1.0.0-alpha.1``, and doesn't order other pre-releases as SemVer does.
* It has methods to bump a version's parts.


.. _VERSIONING/Competitors/npm:

semantic-version and node-semver
================================

Source: :gh:`python-semanticversion <rbarrois/python-semanticversion>`, on PyPI as :pypi:`semantic-version`, and
:gh:`python-node-semver <podhmo/python-node-semver>`, a port of npm's ``node-semver``, on PyPI as :pypi:`node-semver`.
Versions 2.10.0 and 0.9.2, compared in January 2027.

.. rubric:: Disadvantages

* They know semantic versions and npm's range notation only.
* The latest release of semantic-version is from 2022.

.. rubric:: Standoff

* They read npm's operators ``^`` and ``~``, and several comparisons separated by whitespace.

.. rubric:: Advantages

* They support npm's whole range notation: the alternative ``||``, x-ranges as ``2.x``, and hyphen ranges as
  ``1.2 - 2.0``. :class:`~pyTooling.Versioning.NPMVersionExpression` supports none of them.
* They select the newest matching version of a list: semantic-version by ``select()``, node-semver by
  ``max_satisfying()``.
* node-semver answers ``satisfies`` as npm does, and has a loose mode for malformed versions.


.. _VERSIONING/Competitors/python-debian:

python-debian
=============

Source: `python-debian <https://salsa.debian.org/python-debian-team/python-debian>`__, on PyPI as :pypi:`python-debian`.
Version 1.2.0, compared in January 2027.

.. rubric:: Disadvantages

* It knows Debian versions only.
* The license is GPL v2 or later, while this package has the Apache License 2.0.

.. rubric:: Standoff

* It reads the operators of a Debian relation, too: ``<<``, ``<=``, ``=``, ``>=`` and ``>>``.

.. rubric:: Advantages

* It orders Debian versions as dpkg does: epoch, upstream version and revision, with ``~`` sorting before everything.
  pyTooling has no Debian version class; :class:`~pyTooling.Versioning.DebianVersionExpression` parses its versions
  as :class:`~pyTooling.Versioning.SemanticVersion`.
* It reads a whole relation field of a Debian package, with package names, alternatives and architectures.


.. _VERSIONING/Competitors/univers:

univers
=======

Source: :gh:`univers <aboutcode-org/univers>`, on PyPI as :pypi:`univers`. Version 32.0.1, compared in January 2027.

.. rubric:: Disadvantages

* It depends on :pypi:`attrs`, :pypi:`packaging`, :pypi:`semantic-version` and :pypi:`semver`.
* It has no scheme for calendar versions.

.. rubric:: Standoff

* Like this package, it has one model for the versions and ranges of several ecosystems.

.. rubric:: Advantages

* It knows many more schemes, among them npm, PyPI, RubyGems, Debian, Maven, RPM, Go and Composer.
* It converts a range in an ecosystem's own notation into the common ``vers`` notation, as
  ``vers:npm/>=1.0.2|<2.0.0`` for ``^1.0.2``, and reads this notation.
