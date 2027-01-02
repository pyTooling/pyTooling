.. _DEPENDENCIES:

Overview
########

The module :mod:`pyTooling.Dependency` models the dependencies between packages: which package depends on which
version of which other package, where those packages are published, and what the resulting graph looks like.

.. seealso::

   This is about *modelling* dependencies. The dependencies of pyTooling itself are listed in :ref:`DEP`.

.. #contents:: Table of Contents
   :depth: 2

.. _DEPENDENCIES/Layers:

Layers
######

Six layers lead from a license to a table of dependencies in a documentation. A layer uses the layers below it, not only
the next one. For example, a release searches the license of a classifier in
:data:`~pyTooling.Licensing.LICENSES_BY_CLASSIFIER`.

.. pytooling:canvas::
   :caption: The layers, from the dependency table (another package) down to the licenses.
   :alt:     Layers of classes from the dependency table of pyTooling.Sphinx down to the licenses.

   from DependencyDrawings import drawLayers

   canvas = drawLayers()

Dependency table
  |rarr| The directive ``dependency-table`` of pyTooling.Sphinx shows a resolution as a table, see
  :external+pyToolSphinx:ref:`DIR/DependencyTable`.
Resolver
  |rarr| It selects a release for each requirement, and follows the release's requirements, see
  :ref:`DEPENDENCIES/Resolver`.
Python packages
  |rarr| The data model for Python: a package index, its projects and their releases, and the files stating
  requirements, see :ref:`DEPENDENCIES/Python`.
Packages
  |rarr| The data model for any kind of package, see :ref:`DEPENDENCIES/DataModel`.
License expressions and licenses
  |rarr| The license of a release, e.g. ``MIT AND Apache-2.0``, and the known licenses, see :ref:`LICENSING`.

.. _DEPENDENCIES/DataModel:

Data Model
##########

The generic data model is storage agnostic - it describes packages and versions without assuming where they come
from:

* :class:`~pyTooling.Dependency.Package` is a package by name, with the versions it has.
* :class:`~pyTooling.Dependency.PackageVersion` is one version of a package, when it was released, and which
  versions of which other packages it depends on.
* :class:`~pyTooling.Dependency.PackageStorage` is a place packages are published - an index, a registry, a
  repository.
* :class:`~pyTooling.Dependency.PackageDependencyGraph` collects the packages known from one or more storages.

.. _DEPENDENCIES/Graph:

Conversion to a Graph
#####################

:meth:`~pyTooling.Dependency.PackageDependencyGraph.ToGraph` converts a dependency graph into a
:class:`pyTooling.Graph.Graph`. The algorithms of :mod:`pyTooling.Graph` then apply -
:meth:`~pyTooling.Graph.BaseGraph.IterateTopologically` yields the versions dependencies first,
:meth:`~pyTooling.Graph.BaseGraph.HasCycle` finds a circular dependency, and :mod:`pyTooling.Graph.GraphViz` or
:mod:`pyTooling.Graph.GraphML` write it for a viewer.

Every package version of every storage becomes a :class:`~pyTooling.Graph.Vertex`:

.. list-table::
   :header-rows: 1
   :widths: 24 76

   * - Vertex member
     - Content
   * - :attr:`~pyTooling.Graph.Vertex.ID`
     - the :class:`~pyTooling.Dependency.PackageVersion`, so
       :meth:`Graph.GetVertexByID <pyTooling.Graph.Graph.GetVertexByID>` finds a version's vertex. Written by a
       graph writer as ``<package> - <version>``.
   * - :attr:`~pyTooling.Graph.Vertex.Value`
     - empty (``None``) - the ID already references the version.
   * - key ``license``
     - the license as :class:`~pyTooling.Licensing.LicenseExpression`, e.g. ``BSD-3-Clause``; an
       :class:`~pyTooling.Licensing.UnknownLicense` (``NOASSERTION``) if it's unknown. Always set.
   * - key ``releasedAt``
     - the release time as :class:`~datetime.datetime`.
   * - keys ``licenseJustification``, ``finding`` and ``repositoryJustification``
     - why the license is stated by hand (:attr:`~pyTooling.Dependency.PackageVersion.LicenseJustification`), a caveat
       on the license (:attr:`~pyTooling.Dependency.PackageVersion.Finding`) and why the repository is stated by hand
       (:attr:`~pyTooling.Dependency.PackageVersion.RepositoryJustification`), each a :class:`str`.
   * - keys ``licenseURL``, ``repositoryURL``, ``documentationURL``, ``issueTrackerURL``, ``projectURL`` and
       ``changelogURL``
     - the URL of the license text, the source repository, the documentation, the issue tracker, the project's
       homepage and the changelog, each a :class:`~pyTooling.URI.URL`.

The key-value pairs keep the version's typed objects; a graph writer converts them to text. All but ``license`` are set
only if the version knows the value - for a Python package, after its details were loaded; converting a graph doesn't
load them.

Every dependency becomes an :class:`~pyTooling.Graph.Edge` from the version needing to the version it needs, so an
edge reads *needs*. An edge has no ID, value or key-value pairs.

.. code-block:: Python

   from pyTooling.Graph.GraphViz import Graph as DotGraph

   graph = dependencyGraph.ToGraph()
   for vertex in graph.IterateTopologically():
     print(vertex.ID, vertex["license"])

   dot = DotGraph("Example")
   dot.FromGraph(graph)
   print(dot)

For a graph in which ``myApp 1.0.0`` depends on ``colorama 0.4.6``, :term:`Graphviz`' DOT language reads:

.. code-block:: text

   digraph "Example" {
     "myApp - 1.0.0";
     "colorama - 0.4.6";
     "myApp - 1.0.0" -> "colorama - 0.4.6";
   }

:mod:`pyTooling.Graph.GraphML` writes each key-value pair as text in a ``<data>`` element of the node, declared by a
key named ``node<key>``, e.g. ``<data key="nodelicense">BSD-3-Clause</data>``. The key names the values' data type:
``boolean``, ``int``, ``long``, ``double`` or ``string``.

.. _DEPENDENCIES/Python:

Python Packages
###############

:mod:`pyTooling.Dependency.Python` implements that model for Python packages published on
`PyPI <https://pypi.org>`__:

* :class:`~pyTooling.Dependency.Python.Project` and :class:`~pyTooling.Dependency.Python.Release` are the Python
  flavours of a package and a package version.
* :class:`~pyTooling.Dependency.Python.Distribution` describes a single distribution file of a release - a wheel or
  a source distribution.
* :class:`~pyTooling.Dependency.Python.PythonPackageIndex` queries PyPI, and
  :class:`~pyTooling.Dependency.Python.PythonPackageDependencyGraph` is the graph built from it.

Details are fetched on demand rather than up front: a project knows its releases before it knows anything about
them, and :class:`~pyTooling.Dependency.Python.LazyLoadableMixin` loads the rest when it is first asked for. A
dependency graph is otherwise thousands of HTTP requests wide.

.. attention::

   Querying PyPI needs :gh:`aiohttp <aio-libs/aiohttp>`, :gh:`requests <psf/requests>`
   and :gh:`packaging <pypa/packaging>`, reading license overrides from a YAML file
   (:meth:`LicenseOverrides.FromFile() <pyTooling.Dependency.Python.LicenseOverrides.FromFile>`) needs
   :gh:`ruamel.yaml <pycontribs/ruamel-yaml>`. These are optional dependencies. Install them with the
   ``dependencies`` extra:

   .. code-block:: shell

      pip install pyTooling[dependencies]

   Without it, importing :mod:`pyTooling.Dependency.Python` raises an exception naming the extra. The generic data
   model in :mod:`pyTooling.Dependency` has no such requirement.

.. _DEPENDENCIES/License:

License of a Release
####################

The license is found when the details of a release are loaded. The sources are read in this order, and the first one
which is a license expression pyTooling can read wins:

#. The :ref:`license overrides <DEPENDENCIES/LicenseOverrides>` of the package index. If they state a license for the
   release, no other source is read.
#. The field ``license_expression``: an SPDX license expression (:pep:`639`).
#. The field ``license``, if there is no ``license_expression``. It's free text, so it only helps if the text is an
   SPDX license expression, too.
#. The first classifier starting with ``License ::``, if it means exactly one license. ``License :: OSI Approved :: BSD
   License`` means several licenses, so nothing is guessed. ``License :: Other/Proprietary License`` becomes a
   :class:`~pyTooling.Licensing.ProprietaryLicense`, and ``License :: Public Domain`` a
   :class:`~pyTooling.Licensing.PublicDomain`.

The result is the release's :attr:`~pyTooling.Dependency.PackageVersion.LicenseExpression`. If nothing was found, it's
an :class:`~pyTooling.Licensing.UnknownLicense`, which keeps the published text
(:attr:`~pyTooling.Dependency.PackageVersion.PublishedLicense`), and an
:class:`~pyTooling.Dependency.UnknownLicenseWarning` is reported. Its notes name what the package index published.

.. _DEPENDENCIES/LicenseOverrides:

License Overrides
#################

A package index isn't a reliable source of license information, so licenses, links to a project's own LICENSE file and
repositories can be stated by hand in a YAML file, which
:meth:`LicenseOverrides.FromFile() <pyTooling.Dependency.Python.LicenseOverrides.FromFile>` reads. Its structure is
described by a JSON schema, see :ref:`SCHEMAS/PackageOverrides`. A ``justification`` says why its entry is stated by
hand - what the index publishes, and what the project's LICENSE says
(:meth:`~pyTooling.Dependency.Python.LicenseOverrides.JustificationOf`,
:meth:`~pyTooling.Dependency.Python.LicenseOverrides.RepositoryJustificationOf`); a warning about a rejected license
adds it as a note. A release whose license or repository an entry states keeps the entry's justification
(:attr:`~pyTooling.Dependency.PackageVersion.LicenseJustification`,
:attr:`~pyTooling.Dependency.PackageVersion.RepositoryJustification`); a documentation build shows it beside the license
or the repository link. A ``finding`` is a caveat a reader of the license should see - the statement is right as far as
it goes, but the project's license text deviates from what it names
(:meth:`~pyTooling.Dependency.Python.LicenseOverrides.FindingOf`); a documentation build shows it beside the license.

.. code-block:: YAML

   "alabaster >=1.0.0, <2":
     license:       BSD-3-Clause
     justification: >-
       Only the classifier 'BSD License', which names BSD-2-Clause, -3-Clause and -4-Clause at once. LICENSE.rst carries
       a third condition, "The names of the contributors may not be used to endorse ...".

The packages nearly every documentation build pulls in - Sphinx, its themes and extensions - are stated once, in a
shared file maintained in :gh:`pyTooling/PackageOverrides <pyTooling/PackageOverrides>`, one issue and one
pull-request per package.
:meth:`LicenseOverrides.FromSharedFile() <pyTooling.Dependency.Python.LicenseOverrides.FromSharedFile>` fetches the file
attached to that repository's latest release (:data:`~pyTooling.Dependency.Python.SHARED_PACKAGE_OVERRIDES_URL`). If the
fetch fails, the copy shipped with pyTooling (:file:`pyTooling/Resources/PackageOverrides.yaml`) is read instead, and a
:class:`~pyTooling.Dependency.PackageOverridesFetchWarning` is reported.

Each ``license`` of the shared file covers exactly the releases that repository's verification tool
(:file:`tools/VerifyPackageOverrides.py`) verified: the releases in use during the five years before ``analysedAt``,
each with the same LICENSE text (copyright lines aside) and the same license declarations in its source files, and the
statement names every license declared; a statement naming one license matches that license's SPDX matching template.
A newer release isn't covered until the file is verified again, so a build warns for it.

.. important::

   License overrides are information compiled with care from the packages' metadata, LICENSE files and source files.
   They are no legal advice: check the licenses of what you distribute yourself.

:meth:`LicenseOverrides.Combine() <pyTooling.Dependency.Python.LicenseOverrides.Combine>` combines several overrides,
in order. A later source wins per package key: its entry replaces an earlier one with the same key as a whole, and
its other keys for a package are matched before the earlier ones. Each statement keeps the overrides it was read from
(:meth:`~pyTooling.Dependency.Python.LicenseOverrides.LicenseSourceOf`), so a warning about a statement names the file
to correct and its analysis date.

.. code-block:: Python

   from pathlib                     import Path

   from pyTooling.Dependency.Python import LicenseOverrides
   from pyTooling.Warning           import WarningCollector

   with WarningCollector() as warnings:
     shared = LicenseOverrides.FromSharedFile(timeout=2.0)

   own =       LicenseOverrides.FromFile(Path("doc/Dependency.PackageOverrides.yaml"))
   overrides = LicenseOverrides.Combine((shared, own))

.. _DEPENDENCIES/Resolver:

Resolving Requirements
######################

:class:`~pyTooling.Dependency.Resolver.Resolver` turns requirements into releases. For each requirement it selects
the newest release matching the specifier, downloads that release's details and follows its requirements. A
requirement naming extras (``pyTooling[yaml]``) brings in those extras' requirements as well, and their requirements
in turn - an extra can pull in a whole subtree, with licenses of its own. It takes its requirements from

* a list of :class:`~packaging.requirements.Requirement` objects
  (:meth:`~pyTooling.Dependency.Resolver.Resolver.ResolveRequirements`),
* a requirements file read by :meth:`RequirementsFile.Parse <pyTooling.Dependency.Python.RequirementsFile.Parse>`
  (:meth:`~pyTooling.Dependency.Resolver.Resolver.ResolveRequirementsFile`),
* the build requirements of a ``pyproject.toml`` file read by
  :meth:`PyProjectFile.Parse <pyTooling.Dependency.Python.PyProjectFile.Parse>`
  (:meth:`~pyTooling.Dependency.Resolver.Resolver.ResolvePyProjectFile`), or
* the newest releases of packages the pre-release policy admits, optionally one of their extras
  (:meth:`~pyTooling.Dependency.Resolver.Resolver.ResolvePackages`).

The result is a :class:`~pyTooling.Dependency.Resolver.Resolution`, a tree of
:class:`~pyTooling.Dependency.Resolver.ResolvedRequirement` objects. Each one carries the selected release, or the
reason there is none as its :class:`~pyTooling.Dependency.Resolver.ResolutionStatus`: the index doesn't know the
project, no release matches, the index can't describe the selected release, the index failed to answer, the
environment marker doesn't apply, the project closes a cycle, or the requirement is below the limit. The selected
releases are connected in the index's
dependency graph, too, so :meth:`~pyTooling.Dependency.PackageDependencyGraph.ToGraph` shows them.

The resolver is configured by four parameters:

``strategy``
   :attr:`~pyTooling.Dependency.Resolver.ResolutionStrategy.Lazy` (the default) resolves a release's requirements
   when its :attr:`~pyTooling.Dependency.Resolver.ResolvedRequirement.Dependencies` are first asked for;
   :attr:`~pyTooling.Dependency.Resolver.ResolutionStrategy.Eager` resolves everything up front, one level at a
   time. Either way, the downloads of one level run in parallel.
``limit``
   The number of levels resolved below the given requirements; ``0`` resolves only the given requirements, ``None``
   (the default) everything.
``preReleases``
   :attr:`~pyTooling.Dependency.Resolver.PreReleasePolicy.Exclude` (the default) selects a pre-release only if the
   requirement names one (``pyTooling >= 10.0.0rc3``) or if no final release matches - what an installer would pick
   (:pep:`440`); :attr:`~pyTooling.Dependency.Resolver.PreReleasePolicy.Include` selects pre-releases like final
   releases.
``environment``
   The environment markers are evaluated against. ``None`` (the default) evaluates no marker, so every requirement is
   resolved. :class:`~pyTooling.Dependency.Resolver.CurrentEnvironmentResolver` uses the running interpreter's
   environment.

A project or release the index fails to answer for - a server error (``5xx``) or a failed connection - gets the status
:attr:`~pyTooling.Dependency.Resolver.ResolutionStatus.IndexFailure` and is reported as a critical
:class:`~pyTooling.Dependency.PackageIndexFailureWarning`: the resolution continues, but a
:class:`~pyTooling.Warning.WarningCollector` has to collect the warning, otherwise it raises.

.. code-block:: Python

   from packaging.requirements import Requirement

   from pyTooling.Dependency.Python   import PythonPackageDependencyGraph, PythonPackageIndex
   from pyTooling.Dependency.Resolver import CurrentEnvironmentResolver, ResolutionStatus
   from pyTooling.Warning             import WarningCollector

   graph = PythonPackageDependencyGraph("documentation")
   index = PythonPackageIndex("PyPI", "https://pypi.org/", "https://pypi.org/pypi/", graph)

   with WarningCollector() as warnings:
     resolution = CurrentEnvironmentResolver(index, limit=2).ResolveRequirements([Requirement("pyTooling[yaml]")])

   for requirement in resolution.Requirements:
     if requirement.Status is ResolutionStatus.Resolved:
       print(f"{requirement.Requirement} -> {requirement.Release.Version}")

.. attention::

   It is no installer's solver: every requirement is resolved on its own, and two requirements of one project with
   conflicting specifiers select two releases. Nothing is backtracked.

A resolution can be limited in time with a :class:`~pyTooling.Timeout.Timeout` around it (see :ref:`COMMON/Timeout`).
Each level checks the timeout before it starts, and the downloads of a level get the time left as their timeout.
Requirements not resolved when it expires get the status
:attr:`~pyTooling.Dependency.Resolver.ResolutionStatus.TimeoutExpired` and are reported, once per level, as a critical
:class:`~pyTooling.Dependency.ResolutionTimeoutWarning`. The resolution returned is partial, not lost: what was
resolved before stays resolved. Checks needing no download - marker, cycle, limit - still apply. With the strategy
:attr:`~pyTooling.Dependency.Resolver.ResolutionStrategy.Lazy`, a level resolved later uses the timeout current then.

.. code-block:: Python

   from pyTooling.Dependency.Resolver import ResolutionStrategy
   from pyTooling.Timeout             import Timeout

   with WarningCollector() as warnings, Timeout(20.0):
     resolver =   CurrentEnvironmentResolver(index, strategy=ResolutionStrategy.Eager)
     resolution = resolver.ResolveRequirements([Requirement("pyTooling[yaml]")])

:meth:`Release.PostProcess <pyTooling.Dependency.Python.Release.PostProcess>` (behind
:attr:`~pyTooling.Dependency.PackageVersion.DependsOn`) stays what it was: it attaches *every* release matching a
requirement, not the one a resolver selects.

.. _DEPENDENCIES/Resolver/Steps:

Steps
=====

A tree is resolved level by level. A requirement which can't pass a step leaves the steps with a
:class:`~pyTooling.Dependency.Resolver.ResolutionStatus` and has no dependencies.

.. pytooling:canvas::
   :caption: The steps (blue), what they read (orange), and the status a requirement can get (green).
   :alt:     Steps of resolving the requirements of one level, and the loop to the next level.

   from DependencyDrawings import drawResolution

   canvas = drawResolution()

#. **Take the requirements.** If a list requires a project twice, the later requirement replaces the earlier one. In
   requirements files, the statement of the including file wins over the one of the included file, and gets the extras
   of both (:attr:`~pyTooling.Dependency.Python.RequirementsFile.AllRequirements`).
#. **Check the requirement.** The marker is checked only if the resolver has an environment. A cycle is found by the
   project's name: it's required further up the path already. The requirement then refers to the release selected there.
#. **Look up the project.** The package index is asked for the project and the list of its releases.
#. **Select a release.** The newest release matching the specifier is selected, as far as the policy for pre-releases
   admits it. Nothing else is regarded: neither if a release was yanked, nor which versions of Python it supports
   (``requires_python``).
#. **Describe the release.** The package index is asked for the details of the selected release: its requirements, its
   :ref:`license <DEPENDENCIES/License>` and its URLs.
#. **Connect the releases.** The selected release becomes a dependency of the requiring release in the dependency graph.
#. **Collect its requirements.** They are the requirements of the next level. With the strategy
   :attr:`~pyTooling.Dependency.Resolver.ResolutionStrategy.Eager`, it follows immediately. With
   :attr:`~pyTooling.Dependency.Resolver.ResolutionStrategy.Lazy`, it's resolved when the dependencies are asked for.

.. _DEPENDENCIES/Resolver/Requests:

Requests to the Package Index
=============================

There are two requests, each relative to the URL of the index's JSON API:

``<project>/json``
  |rarr| once per project: the releases with their files.
``<project>/<version>/json``
  |rarr| once per **selected** release: its requirements, license and URLs. The details of all other releases aren't
  downloaded.

A level needs two rounds: first all projects, then all selected releases. The requests of a round run in parallel.

The :class:`~pyTooling.Dependency.Python.PythonPackageIndex` keeps the projects, the details of their releases, and the
names of unknown projects. So resolvers sharing an index ask for nothing twice. A failure of the index is remembered by
the resolver only: another resolver asks again.

.. note::

   The parallel requests aren't repeated after a failure. A single request is repeated up to four times. It's sent by
   :meth:`~pyTooling.Dependency.Python.PythonPackageIndex.DownloadProject`, and by reading a property like
   :attr:`Release.Requirements <pyTooling.Dependency.Python.Release.Requirements>`, if the release's details aren't
   loaded yet.

.. _DEPENDENCIES/Resolver/Extras:

Extras and Markers
==================

A package index publishes the requirements of a release as one list. A marker says when a requirement applies:

.. code-block:: text

   click >= 8.0
   colorama >= 0.4; sys_platform == "win32"
   ruamel.yaml ~= 0.19; extra == "yaml"

:attr:`Release.Requirements <pyTooling.Dependency.Python.Release.Requirements>` groups them by extra:

* ``None`` is the group of the requirements without an extra. A requirement for a platform or for some versions of
  Python belongs to it, too, like ``colorama`` above.
* Each extra is a group. ``code_style`` and ``code-style`` are the same extra. A requirement naming several extras
  (``extra == "xml" or extra == "all"``) belongs to each of these groups.

The resolver follows the group ``None``, and the group of each extra the requirement names: ``pyTooling[yaml]`` follows
two groups. :attr:`ResolvedRequirement.Extra <pyTooling.Dependency.Resolver.ResolvedRequirement.Extra>` tells which
extra a dependency belongs to.

Without an environment, the other markers aren't evaluated. So the tree has the dependencies of all platforms and all
versions of Python.

.. _DEPENDENCIES/Resolver/Warnings:

Warnings per Step
=================

A :ref:`critical warning <WARNING>` needs a :class:`~pyTooling.Warning.WarningCollector`, otherwise resolving stops.

.. list-table::
   :header-rows: 1
   :widths: 46 38 16

   * - Warning
     - Reported by
     - Critical
   * - :class:`~pyTooling.Dependency.UnparsableRequirementWarning`
     - reading a file
     - yes
   * - :class:`~pyTooling.Dependency.UnresolvedRequirementWarning`
     - *Look up*, *Select*, *Describe*
     - no
   * - :class:`~pyTooling.Dependency.PackageIndexFailureWarning`
     - *Look up*, *Describe*
     - yes
   * - :class:`~pyTooling.Dependency.ResolutionTimeoutWarning`
     - *Look up*, *Describe*
     - yes
   * - :class:`~pyTooling.Dependency.UnsupportedVersionWarning`
     - *Look up*
     - yes
   * - :class:`~pyTooling.Dependency.UnknownLicenseWarning`
     - *Describe*
     - no
   * - :class:`~pyTooling.Dependency.UnparsableURLWarning`
     - *Describe*
     - no
   * - :class:`~pyTooling.Dependency.UndeclaredExtraMarkerWarning`
     - *Describe*
     - no
   * - :class:`~pyTooling.Dependency.UndeclaredExtraWarning`
     - *Collect*
     - yes

There is no warning if a marker doesn't apply, a cycle is closed, or the limit is reached. Only the requirement's status
tells it. All warnings are explained in :ref:`DEPENDENCIES/Exceptions`.


.. _DEPENDENCIES/Exceptions:

Exceptions and Warnings
#######################

:exc:`~pyTooling.Dependency.DependencyError` is the base of the module's exceptions:
:exc:`~pyTooling.Dependency.NoSessionAvailableError` when a query is attempted without an open session,
:exc:`~pyTooling.Dependency.ProjectNotFoundError` and
:exc:`~pyTooling.Dependency.ReleaseNotFoundError` when the index does not know what was asked for, and
:exc:`~pyTooling.Dependency.PackageIndexError` when the index responds with another HTTP error status. The latter is
caused by the :exc:`~requests.HTTPError`. :exc:`~pyTooling.Dependency.ExtraNotFoundError` is raised when the
requirements of an extra are asked for, which a release doesn't declare. Reading a ``pyproject.toml`` file raises a
:exc:`~pyTooling.Dependency.PyProjectFileNotFoundError` if the file doesn't exist, and a
:exc:`~pyTooling.Dependency.PyProjectFileError` if it isn't valid TOML or its ``[build-system]`` table isn't structured
as :pep:`518` specifies.

A malformed requirement or unreadable release metadata does not abort the traversal - it is reported as a
:class:`~pyTooling.Dependency.BrokenRequirementWarning` or
:class:`~pyTooling.Dependency.ReleaseDetailsWarning`, because one bad package should not hide the rest of the
graph. :class:`~pyTooling.Dependency.BrokenRequirementWarning` is the base of two warnings, each carrying what it is
about: :class:`~pyTooling.Dependency.UnparsableRequirementWarning` (a line of a requirements file, or a build
requirement of a ``pyproject.toml`` file) and
:class:`~pyTooling.Dependency.UndeclaredExtraWarning` (a requirement naming an extra the selected release doesn't
declare). Requirements of a release whose marker names an extra the release doesn't declare are reported as an
:class:`~pyTooling.Dependency.UndeclaredExtraMarkerWarning`. A license that can't be resolved is reported as an
:class:`~pyTooling.Dependency.UnknownLicenseWarning`, a project URL that isn't a URL as an
:class:`~pyTooling.Dependency.UnparsableURLWarning`. A requirement a :class:`~pyTooling.Dependency.Resolver.Resolver`
can't resolve, because the index doesn't know its project, no release matches it, or the index can't describe the
selected release, is reported as an :class:`~pyTooling.Dependency.UnresolvedRequirementWarning`; it stays in the
resolution, with the reason as its status.
Shared license overrides read from the copy shipped with pyTooling, because fetching them failed, are reported as a
:class:`~pyTooling.Dependency.PackageOverridesFetchWarning`.

:class:`~pyTooling.Dependency.BrokenRequirementWarning` (with its derived warnings) and
:class:`~pyTooling.Dependency.ReleaseDetailsWarning` are critical: something was left out, so a caller who doesn't
see the warning gets a wrong result. Without a :class:`~pyTooling.Warning.WarningCollector` up the call-hierarchy,
:exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised. :class:`~pyTooling.Dependency.UnknownLicenseWarning`,
:class:`~pyTooling.Dependency.UnparsableURLWarning`, :class:`~pyTooling.Dependency.UndeclaredExtraMarkerWarning`,
:class:`~pyTooling.Dependency.UnresolvedRequirementWarning` and
:class:`~pyTooling.Dependency.PackageOverridesFetchWarning` are non-critical: without a collector, they are dropped
silently. A caller collects the warnings to learn what was left out, see :ref:`WARNING`:

.. code-block:: Python

   from pathlib                     import Path

   from pyTooling.Dependency.Python import RequirementsFile
   from pyTooling.Warning           import WarningCollector

   with WarningCollector() as warnings:
     requirements = RequirementsFile.Parse(Path("requirements.txt"))

   for warning in warnings:
     print(f"WARNING: {warning}")

.. admonition:: Why these warnings are critical
   :class: note

   Data must never disappear without a report. A requirement left out of a requirements file, a requirement naming an
   extra the release doesn't declare, or a release whose details can't be read makes a dependency vanish from the result
   - and a suddenly missing dependency is a serious issue: the package described, the dependency table rendered or the
   environment resolved is incomplete, and nobody notices. Therefore pyTooling doesn't drop such a finding silently. As
   long as nothing is wrong, no warning is raised and nothing has to be done. Where a warning can be raised, the caller
   encloses the call in a :class:`~pyTooling.Warning.WarningCollector` and decides what the finding means for its
   result; a call left without a collector stops with an :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` instead
   of returning an incomplete result.

A release whose version number the parser doesn't support, like ``2.0b1pre`` from before :pep:`440`, is skipped
and reported as an :class:`~pyTooling.Dependency.UnsupportedVersionWarning`. It is a critical warning: without a
collector up the call-hierarchy, :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised. A release named by
a year and a letter, like pytz' ``2004a``, ``2004b.2`` or ``2013d`` until 2013, is a
:class:`~pyTooling.Versioning.YearReleaseVersion` in letter form, never read by the :pep:`440` parser, which reads
``2004a`` as an alpha release. It sorts with the project's other releases (``2013d`` before ``2013.6``), and a
requirement like ``pytz >= 2023.3`` is matched as before.

A resolver whose :class:`~pyTooling.Timeout.Timeout` expired reports the requirements it left unresolved as a critical
:class:`~pyTooling.Dependency.ResolutionTimeoutWarning`, with the configured seconds and the projects' names.


.. _DEPENDENCIES/Competitors:

Competing Solutions
###################

:mod:`pyTooling.Dependency` is a library: a data model of packages, their versions and dependencies, read from PyPI's
JSON API without installing anything, with the license of every release and hand-written
:class:`~pyTooling.Dependency.Python.LicenseOverrides` for packages whose metadata states none. The tools below are
command-line tools first, or parse a requirements file only.


.. _DEPENDENCIES/Competitors/pipdeptree:

pipdeptree
==========

Source: :gh:`pipdeptree <tox-dev/pipdeptree>`, on PyPI as :pypi:`pipdeptree`. Version 4.2.23, compared in January 2027.

.. rubric:: Disadvantages

* It's a command-line tool: a program receives its tree as text, JSON, Mermaid or Graphviz, not as objects. Its Python
  function ``render()`` returns the same texts, for the installed packages only.

.. rubric:: Standoff

* Both read the dependencies of a package or a requirements file from an index without installing it: pipdeptree by
  ``from-index``.
* Both write the dependencies as Graphviz file.

.. rubric:: Advantages

* It shows the installed environment, and reports conflicting requirements and cycles.
* ``from-lock`` reads a resolved :pep:`751` lock file.
* ``--summary`` reports package counts, depth, conflicts, cycles, licenses and size.
* It shows, which packages need a package (``--reverse``).
* It writes a software bill of materials (CycloneDX).


.. _DEPENDENCIES/Competitors/pipgrip:

pipgrip
=======

Source: :gh:`pipgrip <ddelange/pipgrip>`, on PyPI as :pypi:`pipgrip`. Version 0.13.0, compared in January 2027.

.. rubric:: Disadvantages

* It's a command-line tool: its result is a list of pins or a tree, as text or JSON.
* It calls ``pip`` for each package, and builds a wheel, if the index has no metadata for it.

.. rubric:: Standoff

* Both select the latest versions satisfying every constraint: pipgrip with the PubGrub algorithm, which poetry
  uses too, :meth:`PackageVersion.SolveLatest <pyTooling.Dependency.PackageVersion.SolveLatest>` by backtracking over
  the versions in the graph.

.. rubric:: Advantages

* It installs the resolved tree, and combines the trees of several packages into one set of pins.
* If there is no solution, it explains which requirements are in conflict.
* It writes the pins as a lock file.


.. _DEPENDENCIES/Competitors/johnnydep:

johnnydep
=========

Source: :gh:`johnnydep <wimglenn/johnnydep>`, on PyPI as :pypi:`johnnydep`. Version 2.1.1, compared in January 2027.

.. rubric:: Disadvantages

* Its class ``JohnnyDist`` describes one requirement and the release selected for it. The other releases are version
  numbers only, without their dependencies.
* A license is a text, as the package states it. It isn't parsed into an SPDX license expression.
* It needs the program ``uv``, which is installed as a dependency.

.. rubric:: Standoff

* Both read a package's dependencies from the index, not from the installed environment.
* Both offer the dependencies as a tree of objects to a program.

.. rubric:: Advantages

* It resolves a package's tree into pinned versions (``--output-format pinned``).
* Its command-line tool prints the tree as a table with selected fields, or writes JSON, YAML, TOML or Graphviz.


.. _DEPENDENCIES/Competitors/requirements-parser:

requirements-parser
===================

Source: :gh:`requirements-parser <madpah/requirements-parser>`, on PyPI as :pypi:`requirements-parser`.
Version 0.13.1, compared in January 2027.

.. rubric:: Disadvantages

* It returns the requirements of all files as one sequence, and detects no cycle of files.
  :meth:`RequirementsFile.Parse <pyTooling.Dependency.Python.RequirementsFile.Parse>` reads the referenced files as
  a tree, keeps which file a requirement was stated in, and raises a
  :exc:`~pyTooling.Dependency.CircularRequirementsFileError` for a cycle. A file two files reference is read once; the
  second ``-r`` line is a :class:`~pyTooling.Dependency.Python.RequirementsFileReference` to it.
* It doesn't read the releases of a requirement from an index.

.. rubric:: Standoff

* Both follow a ``-r`` reference to another file.
* Both skip a constraints file (``-c``) and the options for an index.

.. rubric:: Advantages

* It parses editables, version control URIs and URLs, which
  :meth:`RequirementsFile.Parse <pyTooling.Dependency.Python.RequirementsFile.Parse>` skips as instructions to the
  installer.
* It reports each skipped option as a warning of Python.
