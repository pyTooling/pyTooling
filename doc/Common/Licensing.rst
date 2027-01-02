.. _LICENSING:

Licensing
#########

The :mod:`pyTooling.Licensing` package provides auxiliary classes to represent commonly known licenses and mappings
of their names, because some tools use differing names for the same license.

.. #contents:: Table of Contents
   :local:
   :depth: 1

.. admonition:: Background Information

   There are several names, identifiers and (Python package) classifiers referring to the same license. E.g. package
   classifiers used by setuptools and displayed by PIP/PyPI are different from SPDX identifiers and sometimes they are
   not even identical to the official license names. Also some allegedly similar licenses got different SPDX
   identifiers.

   The package :mod:`pyTooling.Licensing` provides license name and identifiers mappings to unify all these names and
   classifiers to and from `SPDX identifiers <https://spdx.org/licenses/>`__.

   .. rubric:: Examples:

   +------------------+------------------------------+--------------------------+--------------------------------------------------------+
   | SDPX Identifier  | Official License Name        | License (short) Name     | Python package classifier                              |
   +==================+==============================+==========================+========================================================+
   | ``Apache-2.0``   | Apache License, Version 2.0  | ``Apache 2.0``           | ``License :: OSI Approved :: Apache Software License`` |
   +------------------+------------------------------+--------------------------+--------------------------------------------------------+
   | ``BSD-3-Clause`` | The 3-Clause BSD License     | ``BSD``                  | ``License :: OSI Approved :: BSD License``             |
   +------------------+------------------------------+--------------------------+--------------------------------------------------------+

.. _LICENSING/License:

Licenses
********

The :class:`~pyTooling.Licensing.License` class represents of a license like *Apache License, Version 2.0*
(SPDX: ``Apache-2.0``). It offers several information about a license as properties. Licenses can be compared for
equality (``==``, ``!=``) based on there SPDX identifier.

**Condensed definition of class** :class:`~pyTooling.Licensing.License`:

.. class-diagram:: pyTooling.Licensing.License


The licenses supported by this package are available as individual package variables.

Package variables of predefined licenses, grouped by family:

.. list-table::
   :header-rows: 1
   :widths: 30 30 40

   * - Permissive
     - Weak copyleft
     - Strong copyleft
   * - | :data:`~pyTooling.Licensing.Apache_2_0_License`
       | :data:`~pyTooling.Licensing.BSD_2_Clause_License`
       | :data:`~pyTooling.Licensing.BSD_2_Clause_Views`
       | :data:`~pyTooling.Licensing.BSD_3_Clause_License`
       | :data:`~pyTooling.Licensing.BSD_3_Clause_Clear`
       | :data:`~pyTooling.Licensing.BSD_3_Clause_Open_MPI`
       | :data:`~pyTooling.Licensing.BSD_4_3TAHOE_License`
       | :data:`~pyTooling.Licensing.BSD_4_Clause_UC`
       | :data:`~pyTooling.Licensing.BSD_Zero_Clause_License`
       | :data:`~pyTooling.Licensing.BSL_1_0_License`
       | :data:`~pyTooling.Licensing.bzip2_1_0_6_License`
       | :data:`~pyTooling.Licensing.CECILL_B_License`
       | :data:`~pyTooling.Licensing.FTL_License`
       | :data:`~pyTooling.Licensing.HPND_License`
       | :data:`~pyTooling.Licensing.HPND_sell_variant`
       | :data:`~pyTooling.Licensing.IJG_License`
       | :data:`~pyTooling.Licensing.ISC_License`
       | :data:`~pyTooling.Licensing.ISC_Veillard_License`
       | :data:`~pyTooling.Licensing.libpng_2_0_License`
       | :data:`~pyTooling.Licensing.libtiff_License`
       | :data:`~pyTooling.Licensing.MIT_0_License`
       | :data:`~pyTooling.Licensing.MIT_CMU_License`
       | :data:`~pyTooling.Licensing.MIT_License`
       | :data:`~pyTooling.Licensing.MIT_Modern_Variant`
       | :data:`~pyTooling.Licensing.MIT_open_group`
       | :data:`~pyTooling.Licensing.NCSA_License`
       | :data:`~pyTooling.Licensing.PSF_2_0_License`
       | :data:`~pyTooling.Licensing.Python_2_0_1_License`
       | :data:`~pyTooling.Licensing.SMLNJ_License`
       | :data:`~pyTooling.Licensing.TCL_License`
       | :data:`~pyTooling.Licensing.X11_License`
       | :data:`~pyTooling.Licensing.Zlib_License`
       | :data:`~pyTooling.Licensing.ZPL_2_1_License`
     - | :data:`~pyTooling.Licensing.EPL_1_0_License`
       | :data:`~pyTooling.Licensing.EPL_2_0_License`
       | :data:`~pyTooling.Licensing.LGPL_2_0_only`
       | :data:`~pyTooling.Licensing.LGPL_2_0_or_later`
       | :data:`~pyTooling.Licensing.LGPL_2_1_only`
       | :data:`~pyTooling.Licensing.LGPL_2_1_or_later`
       | :data:`~pyTooling.Licensing.LGPL_3_0_only`
       | :data:`~pyTooling.Licensing.LGPL_3_0_or_later`
       | :data:`~pyTooling.Licensing.MPL_2_0_License`
     - | :data:`~pyTooling.Licensing.AGPL_3_0_only`
       | :data:`~pyTooling.Licensing.AGPL_3_0_or_later`
       | :data:`~pyTooling.Licensing.GPL_2_0_only`
       | :data:`~pyTooling.Licensing.GPL_2_0_or_later`
       | :data:`~pyTooling.Licensing.GPL_3_0_only`
       | :data:`~pyTooling.Licensing.GPL_3_0_or_later`

Public domain dedications and waivers: :data:`~pyTooling.Licensing.Unlicense` and
:data:`~pyTooling.Licensing.CC0_1_0`.

.. note::

   :attr:`~pyTooling.Licensing.License.OSIApproved` follows SPDX; the ``OSI Approved ::`` part of a classifier is where
   PyPI files the license (:attr:`PythonLicenseName.OSIApproved <pyTooling.Licensing.PythonLicenseName.OSIApproved>`).
   :data:`~pyTooling.Licensing.CC0_1_0` is **not** OSI-approved, and its classifier is
   ``License :: CC0 1.0 Universal (CC0 1.0) Public Domain Dedication`` without the prefix. They differ for
   :data:`~pyTooling.Licensing.PSF_2_0_License` only: PyPI files ``Python Software Foundation License`` under
   ``OSI Approved ::``, while SPDX marks ``PSF-2.0`` not OSI-approved - OSI approved the stack of Python licenses
   (``Python-2.0``, ``Python-2.0.1``), not the PSF agreement alone.

Licenses for documentation and media, the six Creative Commons 4.0 licenses:

.. list-table::
   :header-rows: 1
   :widths: 30 30 40

   * - Free
     - Non-commercial
     - No derivatives
   * - | :data:`~pyTooling.Licensing.CC_BY_4_0`
       | :data:`~pyTooling.Licensing.CC_BY_SA_4_0`
     - | :data:`~pyTooling.Licensing.CC_BY_NC_4_0`
       | :data:`~pyTooling.Licensing.CC_BY_NC_SA_4_0`
     - | :data:`~pyTooling.Licensing.CC_BY_ND_4_0`
       | :data:`~pyTooling.Licensing.CC_BY_NC_ND_4_0`

.. note::

   None of them is OSI-approved, and only the two free ones are FSF-approved. PyPI has no classifier for any of
   them, so :attr:`~pyTooling.Licensing.License.PythonClassifier` and
   :attr:`~pyTooling.Licensing.License.PythonLicenseName` raise a :exc:`ValueError`.

.. hint::

   The ``-only`` and ``-or-later`` pairs are SPDX's replacement for the old ``+`` suffix, and PyPI has a separate
   classifier for each - ``GNU General Public License v3 (GPLv3)`` versus ``... v3 or later (GPLv3+)``. Picking the
   wrong one of a pair states a different license, so they are separate variables rather than one with a flag.

:data:`~pyTooling.Licensing.SPDX_INDEX` maps every SPDX identifier above to its license.

.. code-block:: python

   from pyTooling.Licensing import Apache_2_0_License

   license = Apache_2_0_License
   print(f"Python classifier: {license.PythonClassifier}")
   print(f"SPDX:              {license.SPDXIdentifier}")
   # Python classifier: License :: OSI Approved :: Apache Software License
   # SPDX:              Apache-2.0

.. #
   * :data:`~pyTooling.Licensing.Apache_2_0_License`
   * :data:`~pyTooling.Licensing.Artistic_License`
   * :data:`~pyTooling.Licensing.BSD_3_Clause_License`
   * :data:`~pyTooling.Licensing.BSD_4_Clause_License`
   * :data:`~pyTooling.Licensing.CreativeCommons_CC0_1_0`
   * :data:`~pyTooling.Licensing.CreativeCommons_CCBY_4_0`
   * :data:`~pyTooling.Licensing.CreativeCommons_CCBYSA_4_0`
   * :data:`~pyTooling.Licensing.EclipsePublicLicense_2_0`
   * :data:`~pyTooling.Licensing.GNU_AfferoGeneralPublicLicense_3_0`
   * :data:`~pyTooling.Licensing.GNU_GeneralPublicLicense_2_0_or_later`
   * :data:`~pyTooling.Licensing.GNU_GeneralPublicLicense_3_0_or_later`
   * :data:`~pyTooling.Licensing.GNU_LesserGeneralPublicLicense_3_0_or_later`
   * :data:`~pyTooling.Licensing.MicrosoftPublicLicense`
   * :data:`~pyTooling.Licensing.MIT_License`
   * :data:`~pyTooling.Licensing.MozillaPublicLicense_2_0`

In addition a dictionary (:data:`~pyTooling.Licensing.SPDX_INDEX`) maps from SPDX identified to
:class:`~pyTooling.Licensing.License` instances.

.. code-block:: python

   from pyTooling.License import SPDX_INDEX

   licenseName = "MIT"
   license = SPDX_INDEX[licenseName]
   print(f"Python classifier: {license.PythonClassifier}")
   print(f"SPDX:              {license.SPDXIdentifier}")
   # Python classifier: License :: OSI Approved :: MIT License
   # SPDX:              MIT


.. _LICENSING/Unnamed:

When no license is named
************************

Two situations SPDX's list can't answer, which have different nodes because they are different statements.

**Nothing is named.** SPDX defines two values a license field may hold *instead of* an expression:

.. code-block:: python

   LicenseExpression.Parse("NONE")          # UnknownLicense, Absence == LicenseAbsence.NoLicense
   LicenseExpression.Parse("NOASSERTION")   # UnknownLicense, Absence == LicenseAbsence.NoAssertion

``NONE`` says the work states that no license applies. ``NOASSERTION`` says someone looked and declined to say -
which is not the same claim, so :attr:`~pyTooling.Licensing.UnknownLicense.Absence` keeps them apart.

.. attention::

   Neither may be an **operand**. SPDX's grammar is ``simple-expression | compound-expression``, and these are
   field values rather than terms inside one. ``MIT AND NOASSERTION`` raises
   :exc:`~pyTooling.Licensing.LicenseExpressionError`, and assigning a
   :attr:`~pyTooling.Licensing.LicenseExpression.Parent` to an :class:`~pyTooling.Licensing.UnknownLicense` raises
   :exc:`ValueError`.

**A license that exists but isn't published** - an EULA, or a company's own terms - has no SPDX identifier either,
because the list is a list of published licenses. The only thing SPDX offers is its generic escape hatch:

.. code-block:: python

   str(ProprietaryLicense())   # 'LicenseRef-Proprietary'

So :class:`~pyTooling.Licensing.ProprietaryLicense` **is** a :class:`~pyTooling.Licensing.LicenseReference`, and it
can be an operand like any other license. It is constructed where something already knows -
:mod:`pyTooling.Dependency` builds one from PyPI's ``License :: Other/Proprietary License`` classifier.

.. note::

   Parsing ``LicenseRef-Proprietary`` yields a plain :class:`~pyTooling.Licensing.LicenseReference`, not a
   :class:`~pyTooling.Licensing.ProprietaryLicense`. SPDX defines no convention that makes that identifier *mean*
   proprietary rather than being one project's choice of words, so reading it as such would be a guess.

   A proprietary license that has a name of its own is a reference with that name -
   ``LicenseReference("AcmeEULA-1.0")`` renders as ``LicenseRef-AcmeEULA-1.0``.

**A work in the public domain** is under no license at all, and SPDX has no identifier for that statement either: CC0
and the Unlicense are dedications *to* the public domain and have identifiers of their own, a file saying "this is in
the public domain" has none. :class:`~pyTooling.Licensing.PublicDomain` is the same escape hatch with a fixed name:

.. code-block:: python

   str(PublicDomain())   # 'LicenseRef-Public-Domain'

:mod:`pyTooling.Dependency` builds one from PyPI's ``License :: Public Domain`` classifier. Parsing
``LicenseRef-Public-Domain`` yields a plain :class:`~pyTooling.Licensing.LicenseReference`, for the same reason as
above.

.. _LICENSING/URLs:

Where a license is published
****************************

Every license carries two links to its text, so a report can point at the wording rather than only naming it.

:attr:`~pyTooling.Licensing.License.SPDXURL` is **derived** from the SPDX identifier, because SPDX publishes one page
per identifier at a fixed address. :attr:`~pyTooling.Licensing.License.OSIURL` is **looked up** in
:data:`~pyTooling.Licensing.OSI_LICENSE_URLS`, because OSI's addresses don't follow the identifier.

.. code-block:: python

   from pyTooling.Licensing import MIT_License, GPL_2_0_only, CC0_1_0

   print(MIT_License.SPDXURL)     # https://spdx.org/licenses/MIT.html
   print(MIT_License.OSIURL)      # https://opensource.org/license/mit
   print(GPL_2_0_only.OSIURL)     # https://opensource.org/license/gpl-2.0
   print(CC0_1_0.OSIURL)          # None - not OSI-approved

.. note::

   Two identifiers can share one OSI page. ``GPL-2.0-only`` and ``GPL-2.0-or-later`` both point at
   ``gpl-2.0``, because *only* versus *or later* is SPDX's distinction and not OSI's, which is why the addresses are a
   table and not a rule.

   :attr:`~pyTooling.Licensing.License.OSIURL` is ``None`` exactly when
   :attr:`~pyTooling.Licensing.License.OSIApproved` is ``False`` - except for ``MIT-Modern-Variant``, which SPDX marks
   OSI approved, while OSI's license list has no page for it.

A license has **four** URLs, and they answer four different questions:

.. list-table::
   :header-rows: 1
   :widths: 22 78

   * - Property
     - What it points at
   * - :attr:`~pyTooling.Licensing.License.URL`
     - The page where the **licensor** publishes it. Looked up in
       :data:`~pyTooling.Licensing.LICENSE_URLS`.
   * - :attr:`~pyTooling.Licensing.License.SPDXURL`
     - SPDX's catalogue entry. Derived from the identifier.
   * - :attr:`~pyTooling.Licensing.License.OSIURL`
     - OSI's catalogue entry, if OSI approved it. Looked up in
       :data:`~pyTooling.Licensing.OSI_LICENSE_URLS`.
   * - :attr:`~pyTooling.Licensing.License.TextURLs`
     - The license **text**, by the format it is published as. Looked up in
       :data:`~pyTooling.Licensing.LICENSE_TEXT_URLS`.

.. code-block:: python

   from pyTooling.Licensing import Apache_2_0_License

   Apache_2_0_License.URL               # https://www.apache.org/licenses/LICENSE-2.0
   Apache_2_0_License.SPDXURL           # https://spdx.org/licenses/Apache-2.0.html
   Apache_2_0_License.OSIURL            # https://opensource.org/license/apache-2.0
   Apache_2_0_License.TextURLs["txt"]   # https://www.apache.org/licenses/LICENSE-2.0.txt

:attr:`~pyTooling.Licensing.License.TextURLs` is keyed by the file extension without its dot - ``txt``, ``md``,
``rst``, ``tex``. **Which formats exist is entirely the licensor's choice**: the GNU licenses publish four, most
publish one, and several publish none beyond an HTML page. It returns a copy, so editing it can't reach the table.

.. note::

   ``MIT``, ``BSD-2-Clause`` and ``BSD-3-Clause`` have **no**
   :attr:`~pyTooling.Licensing.License.URL`. Nobody but OSI publishes them, and that URL is already
   :attr:`~pyTooling.Licensing.License.OSIURL` - repeating it as a second answer would suggest a second source
   that doesn't exist.

.. seealso::

   `SPDX License List <https://spdx.org/licenses/>`__
      |rarr| Every SPDX identifier, with its full name and license text.
   `OSI License List <https://opensource.org/licenses>`__
      |rarr| Every license the Open Source Initiative has approved.

.. _LICENSING/Mappings:

Mappings
********

:data:`~pyTooling.Licensing.PYTHON_LICENSE_NAMES` offers a Python specific mapping from SPDX identifier to license
names used by Python (setuptools). Each dictionary item contains a :class:`~pyTooling.Licensing.PythonLicenseName`
instance which contains the license name and package classifier used by setuptools.

Every predefined license PyPI has a classifier for is listed in that mapping - all of
:data:`~pyTooling.Licensing.LICENSES` except the Creative Commons licenses, the BSD variants (``BSD-2-Clause-Views``,
``BSD-3-Clause-Clear``, ``BSD-3-Clause-Open-MPI``, ``BSD-4-Clause-UC``), ``Python-2.0.1``, ``HPND-sell-variant``,
``SMLNJ`` and the licenses of native libraries like ``FTL`` or ``libtiff``, which have no classifier, ``ZPL-2.1``,
whose classifier
``License :: OSI Approved :: Zope Public License`` names no version and would be a guess, and ``LGPL-2.0-only`` and
``LGPL-2.0-or-later``: ``License :: OSI Approved :: GNU Library or Lesser General Public License (LGPL)`` names no
version either, and ``... GNU Lesser General Public License v2 (LGPLv2)`` names the Lesser GPL, version 2.1.
:data:`~pyTooling.Licensing.LICENSES_BY_CLASSIFIER` is the inverse, from a Python classifier back to the licenses it
can mean; it is one-to-one except for ``License :: OSI Approved :: BSD License``, which names either
:data:`~pyTooling.Licensing.BSD_2_Clause_License` or :data:`~pyTooling.Licensing.BSD_3_Clause_License`.

.. _LICENSING/Usage:

Usage with Setuptools
*********************

The following examples demonstrates the usage with setuptools in a ``setup.py``.

.. admonition:: Usage Example

   .. code-block:: python

      from setuptools import setup
      from pyTooling.Licensing import Apache_2_0_License

      classifiers = [
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3 :: Only"
      ]

      license = Apache_2_0_License
      classifiers.append(license.PythonClassifier)

      # Assemble other parameters
      # ...

      # Handover to setuptools
      setup(
        # ...
        license=license.SPDXIdentifier,
        # ...
        classifiers=classifiers,
        # ...
      )


.. _LICENSING/Competitors:

Competing Solutions
*******************

:mod:`pyTooling.Licensing` knows a selection of licenses - :data:`~pyTooling.Licensing.SPDX_INDEX` holds 56 - with
their names, URLs, approvals and Python classifiers, and parses SPDX license expressions into a tree. It doesn't
simplify or compare expressions, and checking whether licenses are compatible is not implemented: the comparison
operators of :class:`~pyTooling.Licensing.License` raise :exc:`NotImplementedError`.


.. _LICENSING/Competitors/license-expression:

license-expression
==================

Source: :gh:`license-expression <aboutcode-org/license-expression>`, on PyPI as :pypi:`license-expression`.
Version 30.4.4, compared in January 2027.

.. rubric:: Disadvantages

* It knows a license by its key and the key's aliases only: there is no Python classifier, no OSI or FSF approval and no
  URL of a license's text.
* It depends on :pypi:`boolean.py`.

.. rubric:: Standoff

* Both parse an SPDX license expression into a tree of operators and licenses. pyTooling rejects an unknown license
  always, license-expression when asked to validate.

.. rubric:: Advantages

* It bundles the whole SPDX license list and the ScanCode license database, so every published license is known.
* It simplifies and normalizes an expression, and tests two expressions for equality, containment and equivalence.
* It understands old and alternative identifiers in any case, e.g. it reads ``gpl-2.0`` as ``GPL-2.0-only``. pyTooling
  rejects them.
* A program can use own licenses and aliases instead of the bundled ones.


.. _LICENSING/Competitors/spdx-tools:

spdx-tools
==========

Source: :gh:`tools-python <spdx/tools-python>`, on PyPI as :pypi:`spdx-tools`. Version 0.8.5, compared in January 2027.

.. rubric:: Disadvantages

* It has nine direct dependencies, among them :pypi:`rdflib` and :pypi:`license-expression`.

.. rubric:: Standoff

* A different purpose: it reads, writes, converts and validates SPDX **documents** - a software bill of materials
  in Tag/Value, RDF, JSON, YAML or XML - and handles their license expressions with ``license-expression``.

.. rubric:: Advantages

* A license is part of a model describing packages, files and their relationships, so it can be exchanged with other
  tools as an SPDX document.
* A document describes licenses that aren't published by SPDX with their text.
* It has a command line interface, which validates and converts a document.


.. _LICENSING/Competitors/Reports:

pip-licenses and licensecheck
=============================

Source: :gh:`pip-licenses <poetry-in-the-code/pip-licenses>`, :gh:`licensecheck <FHPythonUtils/LicenseCheck>`, on PyPI
as :pypi:`pip-licenses` and :pypi:`licensecheck`. Versions 6.0.2 and 2026.0.8, compared in January 2027.

.. rubric:: Disadvantages

* pip-licenses is a command line tool; it lists the licenses of the *installed* packages, taken from their
  classifiers or metadata.
* licensecheck has eleven direct dependencies, among them :pypi:`pydantic`, :pypi:`rich` and :pypi:`requests`.

.. rubric:: Standoff

* Both report the licenses of a project's dependencies, as :mod:`pyTooling.Dependency` reads a package version's
  license into a :class:`~pyTooling.Licensing.LicenseExpression` from PyPI.

.. rubric:: Advantages

* pip-licenses writes its list in many formats and fails a build on a forbidden license (``--fail-on``,
  ``--allow-only``).
* pip-licenses can add the text of the license and notice files of each package.
* licensecheck checks whether the dependencies' licenses are compatible with the project's license.
