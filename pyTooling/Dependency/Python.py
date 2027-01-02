# ==================================================================================================================== #
#             _____           _ _               ____                            _                                      #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  |  _ \  ___ _ __   ___ _ __   __| | ___ _ __   ___ _   _                #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` | | | | |/ _ \ '_ \ / _ \ '_ \ / _` |/ _ \ '_ \ / __| | | |               #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |_| |_| |  __/ |_) |  __/ | | | (_| |  __/ | | | (__| |_| |               #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)____/ \___| .__/ \___|_| |_|\__,_|\___|_| |_|\___|\__, |               #
# |_|    |___/                          |___/             |_|                                     |___/                #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2025-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
#                                                                                                                      #
# Licensed under the Apache License, Version 2.0 (the "License");                                                      #
# you may not use this file except in compliance with the License.                                                     #
# You may obtain a copy of the License at                                                                              #
#                                                                                                                      #
#   http://www.apache.org/licenses/LICENSE-2.0                                                                         #
#                                                                                                                      #
# Unless required by applicable law or agreed to in writing, software                                                  #
# distributed under the License is distributed on an "AS IS" BASIS,                                                    #
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.                                             #
# See the License for the specific language governing permissions and                                                  #
# limitations under the License.                                                                                       #
#                                                                                                                      #
# SPDX-License-Identifier: Apache-2.0                                                                                  #
# ==================================================================================================================== #
#
"""
Implementation of package dependencies.

Importing this module needs the ``dependencies`` extra, because it reads a package index over HTTP and parses PEP 440
requirements:

* :mod:`aiohttp`,
* :mod:`packaging` and
* :mod:`requests`

are imported at module level and each is guarded, so a missing one names itself rather than failing as a bare
:exc:`ImportError`.

:raises MissingDependencyError: If the 'dependencies' extra isn't installed.

.. hint::

   See :ref:`high-level help <DEPENDENCIES>` for explanations and usage examples.
"""
from __future__               import annotations

from asyncio                  import run as asyncio_run, gather as asyncio_gather
from collections              import deque
from datetime                 import datetime, timedelta
from enum                     import IntEnum
from functools                import wraps, update_wrapper
from pathlib                  import Path
from re                       import compile as re_compile, Pattern
from tempfile                 import TemporaryDirectory
from threading                import RLock
from tomllib                  import TOMLDecodeError, load as toml_load
from typing                   import Any, Callable, ClassVar, Deque, Optional as Nullable, Union, Iterable, Iterator, \
                                     Mapping, Self

from pyTooling                import Resources
from pyTooling.Configuration  import Dictionary, UnsupportedValueTypeError
from pyTooling.Exceptions     import ConfigurationError, MissingDependencyError

try:
	from aiohttp                import ClientSession
except ImportError as ex:  # pragma: no cover
	raise MissingDependencyError(dependency="aiohttp", extra="dependencies") from ex

try:
	from packaging.requirements import InvalidRequirement, Requirement
	from packaging.utils        import canonicalize_name
except ImportError as ex:  # pragma: no cover
	raise MissingDependencyError(dependency="packaging", extra="dependencies") from ex

try:
	from requests               import Session, HTTPError, RequestException
	from requests.adapters      import HTTPAdapter
	from urllib3.util.retry     import Retry
except ImportError as ex:  # pragma: no cover
	raise MissingDependencyError(dependency="requests", extra="dependencies") from ex

from pyTooling.Decorators     import export, readonly
from pyTooling.MetaClasses    import ExtendedType, abstractmethod
from pyTooling.Common         import getFullyQualifiedName, getResourceFile, firstValue
from pyTooling.Dependency     import Package, PackageStorage, PackageVersion, PackageDependencyGraph, \
                                     ReleaseDetailsWarning, UndeclaredExtraMarkerWarning, UnknownLicenseWarning, \
                                     UnparsableRequirementWarning, UnsupportedVersionWarning, ProjectNotFoundError, \
                                     DependencyError, NoSessionAvailableError, ReleaseNotFoundError, \
                                     CircularRequirementsFileError, RequirementsFileNotFoundError, PackageIndexError, \
                                     AlreadyInRequirementsTreeError, UnparsableURLWarning, PyProjectFileError, \
                                     PyProjectFileNotFoundError, PackageOverridesFetchWarning
from pyTooling.Licensing      import LicenseExpression, LicenseExpressionError, LICENSES_BY_CLASSIFIER, \
                                     LicenseAbsence, ProprietaryLicense, PublicDomain, UnknownLicense
from pyTooling.Stopwatch      import Duration, Stopwatch
from pyTooling.Warning        import WarningCollector
from pyTooling.URI            import URL, URLError, _hidePassword
from pyTooling.Versioning     import Parts, PartsValidator, PythonVersion, PythonVersionExpression, SemanticVersion, \
                                     Version, YearMonthDayVersion, YearReleaseVersion


__all__ = ["SHARED_PACKAGE_OVERRIDES_URL"]

_Path = Path
"""
Alias of :class:`~pathlib.Path` for annotations in a class with a property named ``Path``, which the class body binds.
"""

_URL = URL
"""
Alias of :class:`~pyTooling.URI.URL` for annotations in a class with a property named ``URL``, which the class body
binds.
"""

_LICENSE_NOTE_LENGTH = 64
"""Longest prefix of a free-text ``license`` field quoted in a warning note, so a full license text doesn't flood it."""

_PROPRIETARY_CLASSIFIER =    "License :: Other/Proprietary License"
"""
PyPI's classifier for a license that isn't open source. SPDX can't name one, so it becomes a
:class:`~pyTooling.Licensing.ProprietaryLicense` rather than an expression to parse.
"""

_PUBLIC_DOMAIN_CLASSIFIER =  "License :: Public Domain"
"""
PyPI's classifier for a work in the public domain. SPDX can't name it, so it becomes a
:class:`~pyTooling.Licensing.PublicDomain` rather than an expression to parse.
"""

_REPOSITORY_URL_ALIASES =    ("source code", "source", "code", "repository", "github", "gitlab")
"""Aliases matched against the free-text keys of ``project_urls``, lower-cased, most specific first."""

_DOCUMENTATION_URL_ALIASES = ("documentation", "docs", "read the docs")
_ISSUE_TRACKER_URL_ALIASES = ("bug tracker", "issue tracker", "issues", "bug reports", "tracker")
_PROJECT_URL_ALIASES =       ("homepage", "home page", "home")
_CHANGELOG_URL_ALIASES =     ("changelog", "changes", "release notes", "whatsnew", "what's new")

_EXTRA_MARKER = re_compile(r'''extra\s*==\s*["']([^"']+)["']''')
"""Pattern of an ``extra == "<name>"`` comparison in a requirement's marker."""

RETRY_ATTEMPTS = 4
"""How often a request to a package index is retried before it is reported as an error."""

RETRY_BACKOFF = 0.5
"""Seconds the delay between two retries grows by, doubling per attempt: 0.5 s, 1 s, 2 s, 4 s."""

RETRY_STATUS_CODES = (429, 500, 502, 503, 504)
"""Status codes worth retrying: a rate-limit and the transient server-side failures."""

SHARED_PACKAGE_OVERRIDES_URL = URL.Parse(
	"https://github.com/pyTooling/PackageOverrides/releases/latest/download/PackageOverrides.yaml"
)
"""
URL of the package overrides shared by every repository, which :meth:`LicenseOverrides.FromSharedFile` fetches.

It is the file attached to the latest release of
`pyTooling/PackageOverrides <https://github.com/pyTooling/PackageOverrides>`__, so a statement is shared once that
repository releases it, without a pyTooling release.
"""

RequirementsFileEntryT = Union[Requirement, "RequirementsFile", "RequirementsFileReference"]
"""What a requirements file states: a requirement, a referenced file, or a reference to a file read before."""


@export
class RequirementsFile(metaclass=ExtendedType, slots=True):
	"""
	A ``requirements.txt`` file, together with the files it references.

	A ``-r other.txt`` line references another file, and the tree of those references is kept rather than flattened:
	``tests/requirements.txt`` is nothing but four ``-r`` lines, so a flattened list would say nothing about which of
	them a package came from - which is exactly what a table per entrypoint has to show.

	It is a **tree**, so every file knows where it sits in one: :attr:`Parent` is the file that referenced it and
	:attr:`Root` the entrypoint the whole tree was read from. The root alone keeps
	:attr:`AnalyzedRequirementFiles`, every file of the tree by its resolved path, which is the answer to *where did
	this package come from*.

	:meth:`Parse` reads a file and the files it references and measures how long reading took
	(:attr:`AnalysisDuration`); the initializer takes what a file states, so a tree can be built by hand, too.
	**A cycle raises.** A file referencing itself, directly or through a chain, is a statement
	nobody wrote on purpose; reading it once and continuing would hide it.

	**A file referenced twice is read once.** Two files may reference the same third one, as pip accepts it -
	``unit/requirements.txt`` and ``typing/requirements.txt`` both referencing ``../../requirements.txt``. The first
	``-r`` line reads the file into the tree; every later one is a :class:`RequirementsFileReference` to it. So a file
	is one object with one parent, and :attr:`AnalyzedRequirementFiles` keeps one per path. Only a file referenced
	while it's still being read - one on the chain from the root down to the referencing file - is a cycle.
	"""

	_root:                     RequirementsFile                            #: Entrypoint this tree was read from.
	_parent:                   Nullable[RequirementsFile]                  #: Referencing file; ``None`` for a root.
	_path:                     _Path                                       #: Path of this requirements file.
	_entries:                  list[RequirementsFileEntryT]                #: What this file states, in file order.
	_analyzedRequirementFiles: Nullable[dict[_Path, RequirementsFile]]     #: Every file of the tree, by resolved path.
	_analysisDuration:         Nullable[Duration]                          #: Time :meth:`Parse` took to read the file.

	def __init__(
		self,
		path:             Path,
		entries:          Nullable[Iterable[RequirementsFileEntryT]] = None,
		*,
		parent:           Nullable[RequirementsFile] = None,
		analysisDuration: Nullable[timedelta] = None
	) -> None:
		"""
		Initializes a requirements file from its path and what it states.

		A requirements file given in ``entries`` is referenced by this file: it and the files it references join this
		file's tree. A :class:`RequirementsFileReference` given in ``entries`` is stated by this file; its target isn't
		checked to be in the same tree, because :meth:`Parse` initializes a file before the root joining both exists.

		:param path:                            Path of the requirements file.
		:param entries:                         Optional, requirements, referenced files and references to files read
		                                        before, in the order the file states them. Default: ``None``.
		:param parent:                          Optional, the file referencing this one, which appends this file to its
		                                        entries. Default: ``None``, a root.
		:param analysisDuration:                Optional, the time reading the file took, including the files it
		                                        references. Default: ``None``, not measured.
		:raises ValueError:                     If parameter 'path' is ``None``.
		:raises TypeError:                      If parameter 'path' is not of type :class:`~pathlib.Path`.
		:raises TypeError:                      If parameter 'entries' is not iterable.
		:raises ValueError:                     If an element of parameter 'entries' is ``None``.
		:raises TypeError:                      If an element of parameter 'entries' is not of type
		                                        :class:`~packaging.requirements.Requirement`, :class:`RequirementsFile`
		                                        or :class:`RequirementsFileReference`.
		:raises TypeError:                      If parameter 'parent' is not of type :class:`RequirementsFile`.
		:raises TypeError:                      If parameter 'analysisDuration' is not of type :class:`~datetime.timedelta`.
		:raises AlreadyInRequirementsTreeError: If an element of parameter 'entries' is referenced by another file
		                                        already.
		:raises AlreadyInRequirementsTreeError: If an element of parameter 'entries' is a reference another file states
		                                        already.
		"""
		if path is None:
			raise ValueError("Parameter 'path' is None.")
		elif not isinstance(path, Path):
			ex = TypeError("Parameter 'path' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(path)}'.")
			raise ex

		if entries is not None and not isinstance(entries, Iterable):
			ex = TypeError("Parameter 'entries' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(entries)}'.")
			raise ex

		if parent is not None and not isinstance(parent, RequirementsFile):
			ex = TypeError("Parameter 'parent' is not of type 'RequirementsFile'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
			raise ex

		if analysisDuration is not None and not isinstance(analysisDuration, timedelta):
			ex = TypeError("Parameter 'analysisDuration' is not of type 'timedelta'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(analysisDuration)}'.")
			raise ex

		self._path =             path
		self._parent =           parent
		self._root =             self if parent is None else parent._root
		self._entries =          []
		self._analysisDuration = None if analysisDuration is None else Duration.FromTimedelta(analysisDuration)

		# resolved as the mapping's key only, not as '_path': a file reachable under two spellings is one key
		if parent is None:
			self._analyzedRequirementFiles = {
				path.resolve(): self
			}
		else:
			self._analyzedRequirementFiles = None
			self._root._analyzedRequirementFiles[path.resolve()] = self

		if entries is not None:
			for entry in entries:
				if entry is None:
					raise ValueError("An element of parameter 'entries' is None.")
				elif isinstance(entry, RequirementsFile):
					if entry._parent is not None:
						raise AlreadyInRequirementsTreeError(
							f"Requirements file '{entry._path}' is referenced by '{entry._parent._path}' already."
						)

					entry._parent = self
					for resolvedPath, requirementsFile in entry._analyzedRequirementFiles.items():
						requirementsFile._root = self._root
						self._root._analyzedRequirementFiles[resolvedPath] = requirementsFile

					entry._analyzedRequirementFiles = None
				elif isinstance(entry, RequirementsFileReference):
					if entry._parent is not None:
						raise AlreadyInRequirementsTreeError(
							f"Reference to requirements file '{entry._path}' is stated by '{entry._parent._path}' already."
						)

					entry._parent = self
				elif not isinstance(entry, Requirement):
					ex = TypeError(
						"An element of parameter 'entries' is not of type 'Requirement', 'RequirementsFile' or "
						"'RequirementsFileReference'."
					)
					ex.add_note(f"Got type '{getFullyQualifiedName(entry)}'.")
					raise ex

				self._entries.append(entry)

		if parent is not None:
			parent._entries.append(self)

	@classmethod
	def Parse(cls, path: Path) -> Self:
		"""
		Read a requirements file and the files it references.

		Every ``-r`` line is read into a referenced file first, so a file is initialized after the files it references,
		and the root is initialized last. A ``-r`` line referencing a file read before becomes a
		:class:`RequirementsFileReference` to it; the file isn't read again. A line that can't be parsed as a requirement
		is left out and reported as a critical :exc:`~pyTooling.Dependency.UnparsableRequirementWarning` to a
		:class:`~pyTooling.Warning.WarningCollector`; without a collector,
		:exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.

		Each file measures how long reading it took with a :class:`~pyTooling.Stopwatch.Stopwatch`, the files it
		references included (:attr:`AnalysisDuration`).

		:param path:                           Path of the requirements file to read.
		:returns:                              The requirements file, root of the tree of the files it references.
		:raises ValueError:                    If parameter 'path' is ``None``.
		:raises TypeError:                     If parameter 'path' is not of type :class:`~pathlib.Path`.
		:raises RequirementsFileNotFoundError: If the requirements file doesn't exist.
		:raises RequirementsFileNotFoundError: If a ``-r`` line references a file that doesn't exist.
		:raises CircularRequirementsFileError: If a ``-r`` line references a file still being read, on the chain from the
		                                       root down to the referencing file.
		:raises UnhandledCriticalWarningError: If a line can't be parsed as a requirement and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyTooling.Dependency.UnparsableRequirementWarning`.
		"""
		if path is None:
			raise ValueError("Parameter 'path' is None.")
		elif not isinstance(path, Path):
			ex = TypeError("Parameter 'path' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(path)}'.")
			raise ex

		readFiles:    dict[Path, RequirementsFile] = {}  # by resolved path
		readingFiles: set[Path] =                    set()
		chain:        list[Path] =                   []

		def parseFile(file: Path) -> Self:
			"""
			Nested function for recursion.

			:param file:                           Path of the requirements file to read.
			:returns:                              The requirements file, initialized after the files it references.
			:raises RequirementsFileNotFoundError: If the requirements file doesn't exist.
			:raises CircularRequirementsFileError: If a ``-r`` line references a file still being read.
			"""
			if not file.exists():
				raise RequirementsFileNotFoundError(
					f"Requirements file '{file}' does not exist.",
					filePath=file
				) from FileNotFoundError(file)

			with Stopwatch() as sw:
				readingFiles.add(file.resolve())
				chain.append(file)
				entries: list[RequirementsFileEntryT] = []

				lines = file.read_text(encoding="utf-8").splitlines()
				for lineNumber, line in enumerate(lines, start=1):
					if (line := line.split("#")[0].strip()) == "":
						continue

					if line.startswith("-r"):
						referenced = (file.parent / line[2:].strip()).resolve()

						if referenced in readingFiles:
							ex = CircularRequirementsFileError(
								f"Requirements file '{referenced}' referenced in '{file}' line {lineNumber} is already being read.",
								filePath=referenced,
								referencedIn=file,
								lineNumber=lineNumber
							)
							ex.add_note(f"Chain: {' → '.join(str(chainedFile) for chainedFile in chain)} → {referenced}")
							raise ex
						elif (target := readFiles.get(referenced, None)) is not None:
							entries.append(RequirementsFileReference(referenced, target))
						else:
							entries.append(parseFile(referenced))

						continue

					# '--index-url', '-e' and a bare URL are instructions to the installer, not requirements
					if line.startswith("-") or line.startswith("http"):
						continue

					try:
						entries.append(Requirement(line))
					except InvalidRequirement as ex:
						WarningCollector.Raise(
							UnparsableRequirementWarning(
								f"Requirement '{line}' in '{file}' line {lineNumber} can't be parsed.",
								line=line,
								filePath=file,
								lineNumber=lineNumber
							),
							ex
						)

				chain.pop()
				readingFiles.discard(file.resolve())

			requirementsFile = cls(file, entries, analysisDuration=sw.Duration)
			readFiles[file.resolve()] = requirementsFile

			return requirementsFile

		return parseFile(path)

	@readonly
	def Path(self) -> Path:
		"""
		Read-only property to access this requirement file's path (:attr:`_path`).

		:returns: Path of the requirements file, spelled the way it was handed in.
		"""
		return self._path

	@readonly
	def Root(self) -> RequirementsFile:
		"""
		Read-only property to access the entrypoint this tree was read from (:attr:`_root`).

		:returns: The tree's root, which is this file itself when it is one.
		"""
		return self._root

	@readonly
	def Parent(self) -> Nullable[RequirementsFile]:
		"""
		Read-only property to access the file whose ``-r`` line referenced this one (:attr:`_parent`).

		:returns: The referencing file, or ``None`` for a root.
		"""
		return self._parent

	@readonly
	def Hierarchy(self) -> tuple[RequirementsFile, ...]:
		"""
		Read-only property to return the path from the root down to this file as a tuple.

		:returns: A tuple containing the requirements files, from the root down to this file.
		"""
		hierarchy: Deque[RequirementsFile] = deque([self])
		parentRequirementsFile: Nullable[RequirementsFile] = self
		while (parentRequirementsFile := parentRequirementsFile._parent) is not None:
			hierarchy.appendleft(parentRequirementsFile)

		return tuple(hierarchy)

	@readonly
	def AnalyzedRequirementFiles(self) -> Nullable[dict[Path, RequirementsFile]]:
		"""
		Read-only property to access every file of this tree, by its resolved path.

		**Only the root's is filled**; ask :attr:`Root` for it. It answers which files a tree was read from - the list
		a documentation build registers so a change to any of them rebuilds the page.

		:returns: Every file of the tree by resolved path, or ``None`` for a referenced file.
		"""
		return self._analyzedRequirementFiles

	@readonly
	def AnalysisDuration(self) -> Nullable[Duration]:
		"""
		Read-only property to access the time :meth:`Parse` took to read this file (:attr:`_analysisDuration`).

		It includes reading the files this file references, so the root's duration is the whole :meth:`Parse` call.

		:returns: Duration of reading this file and the files it references, or ``None`` if the file wasn't read by
		          :meth:`Parse`.
		"""
		return self._analysisDuration

	@readonly
	def Entries(self) -> list[RequirementsFileEntryT]:
		"""
		Read-only property to access what this file states, in the order it states it (:attr:`_entries`).

		Requirements, referenced files and references to files read before are kept in one list, because a file states
		them interleaved. :attr:`Requirements`, :attr:`ReferencedFiles` and :attr:`FileReferences` are the filtered
		views of it.

		:returns: This file's requirements, referenced files and references.
		"""
		return self._entries

	@readonly
	def Requirements(self) -> Iterator[Requirement]:
		"""
		Read-only property to iterate the requirements stated in this file.

		This is what *this* file states; what the files it references state is reachable through
		:attr:`ReferencedFiles`.

		:returns: An iterator of this file's requirements, in the order they are written.
		"""
		return (entry for entry in self._entries if isinstance(entry, Requirement))

	@readonly
	def ReferencedFiles(self) -> Iterator[RequirementsFile]:
		"""
		Read-only property to iterate the files referenced with ``-r`` and read here.

		These are the children of this file in the tree. A file read before, where another file referenced it first, is in
		:attr:`FileReferences` instead.

		:returns: An iterator of the referenced files, in the order they are referenced.
		"""
		return (entry for entry in self._entries if isinstance(entry, RequirementsFile))

	@readonly
	def FileReferences(self) -> Iterator[RequirementsFileReference]:
		"""
		Read-only property to iterate the ``-r`` lines referencing a file read before.

		The file itself is a child of the file referencing it first (:attr:`ReferencedFiles`); here it's a
		:class:`RequirementsFileReference`, whose :attr:`~RequirementsFileReference.Target` is that file.

		:returns: An iterator of the references, in the order they are written.
		"""
		return (entry for entry in self._entries if isinstance(entry, RequirementsFileReference))

	def IterateTree(self) -> Iterator[RequirementsFile]:
		"""
		Iterate this file and every file it references, depth first.

		:returns: A generator of requirements files, this one first.
		"""
		yield self
		for referenced in self.ReferencedFiles:
			yield from referenced.IterateTree()

	@readonly
	def AllRequirements(self) -> Iterator[Requirement]:
		"""
		Read-only property to iterate the requirements of this file and of every file it references.

		**The file's order is kept**, and **the nearer statement wins**: a requirement stated in this file overrides
		the same package required by a referenced file, wherever the two stand, because that is the constraint the
		entrypoint was written for. Overriding keeps the position, so every package is yielded exactly once. Like pip, it
		gets **the extras of all its statements**: ``pyTooling >= 10.0`` overriding ``pyTooling[yaml]`` is yielded as
		``pyTooling[yaml] >= 10.0``. Such a requirement is a copy, the stated ones aren't changed.

		.. code-block:: text

		   # base.txt          # requirements.txt        AllRequirements
		   pytest ~= 8.0       pytest ~= 9.1             pytest ~= 9.1
		   sphinx ~= 9.1       -r base.txt               sphinx ~= 9.1
		                       colorama ~= 0.4.6         colorama ~= 0.4.6

		A :class:`RequirementsFileReference` contributes its target's requirements, unless the target was collected
		already in this call: a file referenced twice is collected where it's referenced first. So the tree's root yields
		a shared file once, and a referencing file asked on its own still yields what it references.

		:returns: A generator of requirements, deduplicated by canonical package name, in the order stated.
		"""
		collected: set[RequirementsFile] = set()
		extras:    dict[str, set[str]] =   {}

		def collect(requirementsFile: RequirementsFile) -> dict[str, Requirement]:
			"""
			Nested function for recursion.

			The extras of every statement are collected in ``extras``.

			:param requirementsFile: The file to collect the requirements of.
			:returns:                The file's requirements and the ones it references, by canonical package name.
			"""
			collected.add(requirementsFile)
			requirements: dict[str, Requirement] = {}
			stated:       dict[str, Requirement] = {}

			for entry in requirementsFile._entries:
				if isinstance(entry, Requirement):
					name = canonicalize_name(entry.name)
					requirements[name] = stated[name] = entry
					extras.setdefault(name, set()).update(entry.extras)
				else:
					referenced = entry if isinstance(entry, RequirementsFile) else entry._target
					if referenced not in collected:
						requirements.update(collect(referenced))

			# a key keeps the position of its first insertion, so this overrides the value without moving the package
			requirements.update(stated)

			return requirements

		for name, requirement in collect(self).items():
			if extras[name] != requirement.extras:
				extended =        Requirement(str(requirement))
				extended.extras = extras[name]
				yield extended
			else:
				yield requirement

	def __len__(self) -> int:
		"""
		Return the number of requirements this file states, not counting the files it references.

		:returns: Number of requirements stated in this file.
		"""
		return sum(1 for _ in self.Requirements)

	def __iter__(self) -> Iterator[Requirement]:
		"""
		Iterate the requirements this file states, not the ones it references.

		:returns: An iterator of this file's requirements.
		"""
		return self.Requirements

	def __str__(self) -> str:
		"""
		Return this file's path and how much it states.

		:returns: A string representation of this requirements file.
		"""
		referenced = sum(1 for entry in self._entries if not isinstance(entry, Requirement))

		return f"{self._path}: {len(self)} requirement(s), {referenced} referenced file(s)"


@export
class RequirementsFileReference(metaclass=ExtendedType, slots=True):
	"""
	A ``-r`` line referencing a requirements file read before, where another file referenced it first.

	Two files may reference the same third one - ``unit/requirements.txt`` and ``typing/requirements.txt`` both
	referencing ``../../requirements.txt``. The file is read once: the first ``-r`` line makes it a
	:class:`RequirementsFile` in the tree, every later one is this reference to it. A reference is no node of the tree:
	it has a :attr:`Parent`, the file stating the line, and its :attr:`Target` is the file read before.
	"""

	_parent: Nullable[RequirementsFile]  #: File stating the ``-r`` line; ``None`` until a file states it.
	_path:   _Path                       #: Path of the referenced file.
	_target: RequirementsFile            #: The referenced file, read where it was referenced first.

	def __init__(self, path: Path, target: RequirementsFile, *, parent: Nullable[RequirementsFile] = None) -> None:
		"""
		Initializes a reference to a requirements file read before.

		:param path:        Path of the referenced file.
		:param target:      The referenced file, read where it was referenced first.
		:param parent:      Optional, the file stating the ``-r`` line, which appends this reference to its entries.
		                    Default: ``None``.
		:raises ValueError: If parameter 'path' is ``None``.
		:raises TypeError:  If parameter 'path' is not of type :class:`~pathlib.Path`.
		:raises ValueError: If parameter 'target' is ``None``.
		:raises TypeError:  If parameter 'target' is not of type :class:`RequirementsFile`.
		:raises TypeError:  If parameter 'parent' is not of type :class:`RequirementsFile`.
		"""
		if path is None:
			raise ValueError("Parameter 'path' is None.")
		elif not isinstance(path, Path):
			ex = TypeError("Parameter 'path' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(path)}'.")
			raise ex

		if target is None:
			raise ValueError("Parameter 'target' is None.")
		elif not isinstance(target, RequirementsFile):
			ex = TypeError("Parameter 'target' is not of type 'RequirementsFile'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(target)}'.")
			raise ex

		if parent is not None and not isinstance(parent, RequirementsFile):
			ex = TypeError("Parameter 'parent' is not of type 'RequirementsFile'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
			raise ex

		self._path =   path
		self._target = target
		self._parent = parent

		if parent is not None:
			parent._entries.append(self)

	@readonly
	def Path(self) -> Path:
		"""
		Read-only property to access the referenced file's path (:attr:`_path`).

		:returns: Path of the referenced file, spelled the way it was handed in.
		"""
		return self._path

	@readonly
	def Parent(self) -> Nullable[RequirementsFile]:
		"""
		Read-only property to access the file stating the ``-r`` line (:attr:`_parent`).

		:returns: The referencing file, or ``None`` if no file states the reference yet.
		"""
		return self._parent

	@readonly
	def Target(self) -> RequirementsFile:
		"""
		Read-only property to access the referenced file, read where it was referenced first (:attr:`_target`).

		:returns: The referenced requirements file.
		"""
		return self._target

	def __str__(self) -> str:
		"""
		Return the referenced file's path, marked as a reference.

		:returns: A string representation of this reference.
		"""
		return f"{self._path} (referenced before)"


@export
class PyProjectFile(metaclass=ExtendedType, slots=True):
	"""
	A ``pyproject.toml`` file, with the build requirements it states.

	:pep:`518` specifies the ``[build-system]`` table: its ``requires`` key lists the :pep:`508` requirements a build
	frontend installs before it builds the package.

	:meth:`Parse` reads a file and measures how long reading took (:attr:`AnalysisDuration`); the initializer takes the
	build requirements, so a file can be described by hand, too.
	"""

	_path:              _Path                #: Path of the ``pyproject.toml`` file.
	_buildRequirements: list[Requirement]    #: Requirements of the ``[build-system]`` table, in file order.
	_analysisDuration:  Nullable[Duration]   #: Time :meth:`Parse` took to read the file.

	def __init__(
		self,
		path:              Path,
		buildRequirements: Nullable[Iterable[Requirement]] = None,
		*,
		analysisDuration:  Nullable[timedelta] = None
	) -> None:
		"""
		Initializes a ``pyproject.toml`` file from its path and the build requirements it states.

		:param path:              Path of the ``pyproject.toml`` file.
		:param buildRequirements: Optional, requirements of the ``[build-system]`` table, in the order the file states
		                          them. Default: ``None``.
		:param analysisDuration:  Optional, the time reading the file took, converted to a
		                          :class:`~pyTooling.Stopwatch.Duration`. Default: ``None``, not measured.
		:raises ValueError:       If parameter 'path' is ``None``.
		:raises TypeError:        If parameter 'path' is not of type :class:`~pathlib.Path`.
		:raises TypeError:        If parameter 'buildRequirements' is not iterable.
		:raises ValueError:       If an element of parameter 'buildRequirements' is ``None``.
		:raises TypeError:        If an element of parameter 'buildRequirements' is not of type
		                          :class:`~packaging.requirements.Requirement`.
		:raises TypeError:        If parameter 'analysisDuration' is not of type :class:`~datetime.timedelta`.
		"""
		if path is None:
			raise ValueError("Parameter 'path' is None.")
		elif not isinstance(path, Path):
			ex = TypeError("Parameter 'path' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(path)}'.")
			raise ex

		if buildRequirements is not None and not isinstance(buildRequirements, Iterable):
			ex = TypeError("Parameter 'buildRequirements' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(buildRequirements)}'.")
			raise ex

		if analysisDuration is not None and not isinstance(analysisDuration, timedelta):
			ex = TypeError("Parameter 'analysisDuration' is not of type 'timedelta'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(analysisDuration)}'.")
			raise ex

		self._path =             path
		self._analysisDuration = None if analysisDuration is None else Duration.FromTimedelta(analysisDuration)

		self._buildRequirements = buildRequirementList = []
		if buildRequirements is not None:
			for requirement in buildRequirements:
				if requirement is None:
					raise ValueError("An element of parameter 'buildRequirements' is None.")
				elif not isinstance(requirement, Requirement):
					ex = TypeError("An element of parameter 'buildRequirements' is not of type 'Requirement'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(requirement)}'.")
					raise ex

				buildRequirementList.append(requirement)

	@classmethod
	def Parse(cls, path: Path) -> Self:
		"""
		Read the build requirements of a ``pyproject.toml`` file.

		The file is read by :mod:`tomllib`, and every string of the ``[build-system]`` table's ``requires`` key is parsed
		as a requirement. A string that can't be parsed as a requirement is left out and reported as a critical
		:exc:`~pyTooling.Dependency.UnparsableRequirementWarning` to a :class:`~pyTooling.Warning.WarningCollector`;
		without a collector, :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.

		A file without a ``[build-system]`` table has no build requirements: the list is empty, the setuptools defaults
		:pep:`518` lets a build frontend assume aren't filled in. A ``[build-system]`` table must have the key
		``requires`` (:pep:`518`), as pip rejects such a file too.

		Reading is measured with a :class:`~pyTooling.Stopwatch.Stopwatch` (:attr:`AnalysisDuration`).

		:param path:                           Path of the ``pyproject.toml`` file to read.
		:returns:                              The ``pyproject.toml`` file with its build requirements.
		:raises ValueError:                    If parameter 'path' is ``None``.
		:raises TypeError:                     If parameter 'path' is not of type :class:`~pathlib.Path`.
		:raises PyProjectFileNotFoundError:    If the ``pyproject.toml`` file doesn't exist.
		:raises PyProjectFileError:            If the file isn't valid TOML.
		:raises PyProjectFileError:            If key ``build-system`` is not a table.
		:raises PyProjectFileError:            If key ``build-system`` has no key ``requires``.
		:raises PyProjectFileError:            If key ``build-system.requires`` is not a list.
		:raises PyProjectFileError:            If an element of key ``build-system.requires`` is not a string.
		:raises UnhandledCriticalWarningError: If an element of key ``build-system.requires`` can't be parsed as a
		                                       requirement and no :class:`~pyTooling.Warning.WarningCollector` collects
		                                       the :exc:`~pyTooling.Dependency.UnparsableRequirementWarning`.
		"""
		if path is None:
			raise ValueError("Parameter 'path' is None.")
		elif not isinstance(path, Path):
			ex = TypeError("Parameter 'path' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(path)}'.")
			raise ex

		if not path.exists():
			raise PyProjectFileNotFoundError(
				f"Project file '{path}' does not exist.",
				filePath=path
			) from FileNotFoundError(path)

		with Stopwatch() as sw:
			with path.open("rb") as file:
				try:
					document = toml_load(file)
				except TOMLDecodeError as cause:
					raise PyProjectFileError(f"Project file '{path}' is not valid TOML.", filePath=path) from cause

			buildRequirements: list[Requirement] = []
			if (buildSystem := document.get("build-system", None)) is not None:
				if not isinstance(buildSystem, dict):
					ex = PyProjectFileError(f"Key 'build-system' in '{path}' is not a table.", filePath=path)
					ex.add_note(f"Got type '{getFullyQualifiedName(buildSystem)}'.")
					raise ex
				elif (requires := buildSystem.get("requires", None)) is None:
					raise PyProjectFileError(f"Key 'build-system' in '{path}' has no key 'requires'.", filePath=path)
				elif not isinstance(requires, list):
					ex = PyProjectFileError(f"Key 'build-system.requires' in '{path}' is not a list.", filePath=path)
					ex.add_note(f"Got type '{getFullyQualifiedName(requires)}'.")
					raise ex

				for requirement in requires:
					if not isinstance(requirement, str):
						ex = PyProjectFileError(
							f"An element of key 'build-system.requires' in '{path}' is not of type 'str'.",
							filePath=path
						)
						ex.add_note(f"Got type '{getFullyQualifiedName(requirement)}'.")
						raise ex

					try:
						buildRequirements.append(Requirement(requirement))
					except InvalidRequirement as ex:
						WarningCollector.Raise(
							UnparsableRequirementWarning(
								f"Build requirement '{requirement}' in '{path}' can't be parsed.",
								line=requirement,
								filePath=path,
								lineNumber=None
							),
							ex
						)

		return cls(path, buildRequirements, analysisDuration=sw.Duration)

	@readonly
	def Path(self) -> Path:
		"""
		Read-only property to access this ``pyproject.toml`` file's path (:attr:`_path`).

		:returns: Path of the ``pyproject.toml`` file, spelled the way it was handed in.
		"""
		return self._path

	@readonly
	def BuildRequirements(self) -> list[Requirement]:
		"""
		Read-only property to access the requirements of the ``[build-system]`` table (:attr:`_buildRequirements`).

		:returns: The build requirements, in the order the file states them; empty if the file states none.
		"""
		return self._buildRequirements

	@readonly
	def AnalysisDuration(self) -> Nullable[Duration]:
		"""
		Read-only property to access the time :meth:`Parse` took to read this file (:attr:`_analysisDuration`).

		:returns: Duration of reading this file, or ``None`` if the file wasn't read by :meth:`Parse`.
		"""
		return self._analysisDuration

	def __str__(self) -> str:
		"""
		Return this file's path and how many build requirements it states.

		:returns: A string representation of this ``pyproject.toml`` file.
		"""
		return f"{self._path}: {len(self._buildRequirements)} build requirement(s)"


@export
class LicenseOverrides(metaclass=ExtendedType, slots=True):
	"""
	Licenses stated by hand, for the packages a package index can't answer for.

	A package index is not a reliable source of license information: roughly half of a typical dependency set
	publishes a PEP 639 ``license_expression``, some state a license *name* where an identifier is expected, and the
	classifier ``License :: OSI Approved :: BSD License`` means either ``BSD-2-Clause`` or ``BSD-3-Clause`` with no
	way to tell which. Those packages are answered here instead of guessed at.

	The file is YAML, and a license may be stated for the package as a whole or per version - a package that
	relicensed has one license before the switch and another after it:

	.. code-block:: yaml

	   format:     "0.2"
	   release:    "2026.12.6"
	   analysedAt: 2026-09-02

	   packages:
	     colorama:
	       license:       BSD-3-Clause
	       justification: Only the classifier 'BSD License', which names BSD-2-Clause too. LICENSE.txt is BSD-3-Clause.
	       licenseURL:    https://GitHub.com/tartley/colorama/blob/master/LICENSE.txt
	       repository:    https://GitHub.com/tartley/colorama
	     "igraph >=0.10":
	       license: GPL-2.0-or-later
	     "igraph <0.10":
	       license: GPL-2.0-only
	     "igraph 0.9.10":
	       license: GPL-2.0-only

	``format`` states the structure this file is written for, one of :attr:`SCHEMA_FILES` (structure 0.1 named it
	``version``); ``release`` is the release of the statements, a calendar version - see :attr:`Release`;
	``analysedAt`` is the day a human last checked the statements - see :attr:`AnalysedAt`.
	A ``justification`` says why its entry is stated by hand - what the index publishes, and what the project's LICENSE
	says - see :meth:`JustificationOf` and :meth:`RepositoryJustificationOf`. A ``finding`` is a caveat a reader of the
	license should see - see :meth:`FindingOf`.

	**A key is a package name, optionally followed by a version expression** - the shape a requirement line has.
	The expression is read by :class:`~pyTooling.Versioning.PythonVersionExpression`, so it is the same language a
	requirement file writes, and two of its rules are what make one key form enough:

	* **a bare version is an equality**, so ``igraph 0.9.10`` and ``igraph ==0.9.10`` state the same thing, and
	* **an expression with no constraints matches every version**, so ``igraph`` on its own is the statement for
	  every version rather than a special case.

	Keys are matched in the order the file writes them and the first one a version satisfies wins, so a narrower
	statement goes above the bare name it refines. Asking without a version answers from the bare-name key only.

	A key states a whole entry, so ``licenseURL`` and ``repository`` can differ per version too - a project that
	moved forge between releases has two ``repository`` statements and no special case for it.

	**Several sources combine** with :meth:`Combine`, typically the overrides shared by every repository
	(:meth:`FromSharedFile`) followed by a repository's own file. A later source wins per key: its entry replaces an
	earlier one with the same key, and its other keys for a package are matched before the earlier ones.
	"""

	#: Latest structure this parser reads. A file states the one it was written for as its ``format`` field (structure
	#: 0.1: ``version``), and a file stating one not in :attr:`SCHEMA_FILES` is rejected rather than read on the chance
	#: that it still fits.
	SCHEMA_VERSION_LATEST: ClassVar[SemanticVersion] = SemanticVersion(0, 2)

	#: JSON schema file per structure version, in :mod:`pyTooling.Resources`. A later version is added beside the one
	#: in use, not instead of it, so a file written for an older structure keeps a schema to be checked against.
	SCHEMA_FILES: ClassVar[dict[SemanticVersion, _Path]] = {
		SemanticVersion(0, 1): Path("PackageOverrides-v0.1.schema.json"),
		SemanticVersion(0, 2): Path("PackageOverrides-v0.2.schema.json"),
	}

	#: Field stating the structure version, per structure version. Structure 0.2 renamed ``version`` to ``format``, so
	#: ``version`` can't be mistaken for the release of the statements (``release``).
	_FORMAT_FIELDS: ClassVar[dict[SemanticVersion, str]] = {
		SemanticVersion(0, 1): "version",
		SemanticVersion(0, 2): "format",
	}

	#: Checks a parsed ``release``: a date ``YYYY.MM.DD`` - three parts, no build number, month 1 to 12, day 1 to 31.
	_RELEASE_VALIDATOR: ClassVar[Callable[[Version], bool]] = PartsValidator(
		Parts.Year | Parts.Month | Parts.Day, Parts.Build, minorRange=range(1, 13), microRange=range(1, 32)
	)

	#: Splits a key into the package name and whatever follows it. A name stops at the first character an operator
	#: can start with, so ``igraph>=0.10`` splits the same way ``igraph >=0.10`` does.
	_PACKAGE_KEY:  ClassVar[Pattern[str]] = re_compile(r"^\s*(?P<name>[^\s<>=!~]+)\s*(?P<expression>.*?)\s*$")

	_analysedAt:     Nullable[datetime]                         #: When the statements were last checked by a human.
	_path:           Nullable[_Path]                            #: Path of the file the statements were read from.
	_url:            Nullable[_URL]                             #: URL the statements were fetched from.
	_release:        Nullable[YearMonthDayVersion]              #: Release of the statements, as the file states it.
	#: License expression per package, by the version expression its key states, in the file's order, with the
	#: overrides the key was read from.
	_licenses:       dict[str, list[tuple[PythonVersionExpression[SemanticVersion], str, LicenseOverrides]]]
	#: URL of the license's text per package, by the version expression its key states, in the file's order, with the
	#: overrides the key was read from.
	_licenseURLs:    dict[str, list[tuple[PythonVersionExpression[SemanticVersion], str, LicenseOverrides]]]
	#: URL of the source repository per package, by the version expression its key states, in the file's order, with
	#: the overrides the key was read from.
	_repositories:   dict[str, list[tuple[PythonVersionExpression[SemanticVersion], str, LicenseOverrides]]]
	_justifications: dict[tuple[str, str], str]                 #: Why a license is stated by hand, per package and key.
	_findings:       dict[tuple[str, str], str]                 #: Caveats on a statement, per package and key.

	def __init__(
		self,
		analysedAt: Nullable[datetime] = None,
		path:       Nullable[Path] = None,
		url:        Nullable[URL] = None,
		release:    Nullable[YearMonthDayVersion] = None
	) -> None:
		"""
		Initialize an empty set of overrides.

		:param analysedAt: Optional, the day these statements were last checked by a human.
		:param path:       Optional, path of the file the statements were read from.
		:param url:        Optional, URL the statements were fetched from.
		:param release:    Optional, release of the statements, as the file states it.
		:raises TypeError: If parameter 'analysedAt' is not of type :class:`~datetime.datetime`.
		:raises TypeError: If parameter 'path' is not of type :class:`~pathlib.Path`.
		:raises TypeError: If parameter 'url' is not of type :class:`~pyTooling.URI.URL`.
		:raises TypeError: If parameter 'release' is not of type :class:`~pyTooling.Versioning.YearMonthDayVersion`.
		"""
		if analysedAt is not None and not isinstance(analysedAt, datetime):
			ex = TypeError("Parameter 'analysedAt' is not of type 'datetime'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(analysedAt)}'.")
			raise ex

		if path is not None and not isinstance(path, Path):
			ex = TypeError("Parameter 'path' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(path)}'.")
			raise ex

		if url is not None and not isinstance(url, URL):
			ex = TypeError("Parameter 'url' is not of type 'URL'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(url)}'.")
			raise ex

		if release is not None and not isinstance(release, YearMonthDayVersion):
			ex = TypeError("Parameter 'release' is not of type 'YearMonthDayVersion'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(release)}'.")
			raise ex

		self._analysedAt =     analysedAt
		self._path =           path
		self._url =            url
		self._release =        release
		self._licenses =       {}
		self._licenseURLs =    {}
		self._repositories =   {}
		self._justifications = {}
		self._findings =       {}

	@readonly
	def AnalysedAt(self) -> Nullable[datetime]:
		"""
		Read-only property to access when these statements were last checked (:attr:`_analysedAt`).

		A package index answers for itself every time it is asked, so what it says is as old as the request. These
		statements are written by hand and are as old as whoever last looked, which nothing else records - so a
		report can mark an entry *overridden*, and *stale* once this date is far enough back.

		:meth:`FromFile` requires it; :meth:`FromDictionary` doesn't, because overrides assembled in code are as old
		as the code. A combination of several sources (:meth:`Combine`) has none of its own: each statement keeps the
		overrides it was read from, see :meth:`LicenseSourceOf`.

		:returns: The day of the last analysis, or ``None`` if the overrides were built without one.
		"""
		return self._analysedAt

	@readonly
	def Path(self) -> Nullable[Path]:
		"""
		Read-only property to access the path of the file the statements were read from (:attr:`_path`).

		A warning about a statement names the file to correct.

		:returns: The path :meth:`FromFile` read, or ``None`` if the overrides were built without a file.
		"""
		return self._path

	@readonly
	def Release(self) -> Nullable[YearMonthDayVersion]:
		"""
		Read-only property to access the release of these statements (:attr:`_release`).

		The file states it as ``release`` (structure 0.2): the statements are a collection, released as a whole, and a
		release is named by its date as a calendar version ``YYYY.MM.DD``, such as ``2026.12.06``. A combination
		(:meth:`Combine`) has none of its own.

		:returns: The release the file states, or ``None`` if it states none.
		"""
		return self._release

	@readonly
	def URL(self) -> Nullable[URL]:
		"""
		Read-only property to access the URL the statements were fetched from (:attr:`_url`).

		A warning about a statement names it, if the statements weren't read from a file.

		:returns: The URL :meth:`FromSharedFile` fetched, or ``None`` if the overrides weren't fetched.
		"""
		return self._url

	@classmethod
	def FromFile(cls, path: Path) -> Self:
		"""
		Read overrides from a YAML file.

		The file is read through :class:`pyTooling.Configuration.YAML.Configuration`, and the ``packages`` node is
		handed to :meth:`FromDictionary` **as it is** - a configuration node answers ``items()`` and ``get()``, so
		there is nothing to convert and no second constructor for the node tree.

		``format`` is **required** and is the first thing checked: it states which structure the file was written for,
		one of :attr:`SCHEMA_FILES`. Structure 0.1 names it ``version``; a file stating both is rejected. **Quote it** -
		unquoted, YAML reads ``0.2`` as a float, and a float loses a trailing zero, so ``1.10`` would arrive as ``1.1``.

		``release`` is optional: the release of the statements, named by its date as a calendar version ``"YYYY.MM.DD"``,
		such as ``"2026.12.06"`` (:attr:`Release`).

		``analysedAt`` is **required** too, and is the day a human last checked these statements. It is an ISO-8601
		date, written either way round - ``analysedAt: 2026-09-02`` reads as YAML's own date type, and
		``analysedAt: "2026-09-02"`` as a string. A configuration hands both over in the same ISO-8601 spelling.

		:param path:                    Path of the YAML file to read.
		:returns:                       The overrides the file states.
		:raises MissingDependencyError: If ``ruamel.yaml`` isn't installed.
		:raises FileNotFoundError:      If the file doesn't exist.
		:raises ConfigurationError:     If the file isn't a YAML document describing a mapping. |br|
		                                An empty file is one, and states no overrides - but it states no
		                                ``format`` either, so it is rejected by the next check.
		:raises DependencyError:        If ``format`` and ``version`` are both stated, or neither is.
		:raises DependencyError:        If ``format`` (``version``) isn't a version, or no structure in
		                                :attr:`SCHEMA_FILES`, or the structure states it in the other field.
		:raises DependencyError:        If ``release`` isn't a date ``YYYY.MM.DD``.
		:raises DependencyError:        If ``analysedAt`` is missing or isn't an ISO-8601 date.
		:raises DependencyError:        If ``packages`` isn't a mapping. |br|
		                                A file stating no packages is fine and gives no overrides - whether the key
		                                is absent, an empty mapping, or present with every entry commented out.
		:raises DependencyError:        If a version expression in the file can't be parsed.
		"""
		# Imported here rather than at module level, so a missing 'ruamel.yaml' is reported when the overrides are
		# read instead of when 'pyTooling.Dependency.Python' is imported.
		from pyTooling.Configuration.YAML import Configuration

		# 'Configuration' reports a missing file too, as a 'ConfigurationError' naming the *format*. This says which
		# file of ours is missing, and is what the signature promises, so it stays.
		if not path.exists():
			raise FileNotFoundError(f"License override file '{path}' not found.")

		configuration = Configuration(path)

		formatVersion = configuration.get("format", None)
		legacyVersion = configuration.get("version", None)
		if formatVersion is not None and legacyVersion is not None:
			ex = DependencyError(f"License override file '{path}' states both 'format' and 'version'.")
			ex.add_note("Structure 0.2 renamed 'version' to 'format'; state only 'format'.")
			raise ex
		elif formatVersion is None and legacyVersion is None:
			ex = DependencyError(f"License override file '{path}' states no 'format'.")
			ex.add_note("It says which structure the file is written for, so a later one can be told apart.")
			ex.add_note(f'Add it as the first field: format: "{cls.SCHEMA_VERSION_LATEST}"')
			raise ex

		formatField =   "format" if formatVersion is not None else "version"
		schemaVersion = formatVersion if formatVersion is not None else legacyVersion
		try:
			fileVersion = SemanticVersion.Parse(str(schemaVersion))
		except ValueError as cause:
			ex = DependencyError(
				f"License override file '{path}' states a '{formatField}' that isn't a version number."
			)
			ex.add_note(f"Got '{schemaVersion}'.")
			raise ex from cause

		if fileVersion not in cls._FORMAT_FIELDS:
			known = ", ".join(f"'{version}'" for version in cls._FORMAT_FIELDS)
			ex =    DependencyError(f"License override file '{path}' is written for structure '{fileVersion}'.")
			ex.add_note(f"This reads {known}.")
			raise ex
		elif cls._FORMAT_FIELDS[fileVersion] != formatField:
			ex = DependencyError(
				f"License override file '{path}' states structure '{fileVersion}' as '{formatField}'."
			)
			ex.add_note(f"Structure '{fileVersion}' states it as '{cls._FORMAT_FIELDS[fileVersion]}'.")
			raise ex

		release = None
		if (releaseValue := configuration.get("release", None)) is not None:
			try:
				release = YearMonthDayVersion.Parse(str(releaseValue), validator=cls._RELEASE_VALIDATOR)
			except ValueError as cause:
				ex = DependencyError(f"License override file '{path}' states a 'release' that isn't a date YYYY.MM.DD.")
				ex.add_note(f"Got '{releaseValue}'.")
				ex.add_note('Write the release date quoted, YYYY.MM.DD, for example: release: "2026.12.06"')
				raise ex from cause

		if (analysedMoment := configuration.get("analysedAt", None)) is None:
			ex = DependencyError(f"License override file '{path}' states no 'analysedAt' timestamp.")
			ex.add_note("These statements are written by hand, so nothing else records how old they are.")
			ex.add_note("Add an ISO-8601 timestamp, for example: analysedAt: 2026-09-04T21:45:00+00:00")
			raise ex

		try:
			analysedAt = datetime.fromisoformat(str(analysedMoment))
		except ValueError as cause:
			ex = DependencyError(
				f"License override file '{path}' states an 'analysedAt' that isn't an ISO-8601 timestamp."
			)
			ex.add_note(f"Got '{analysedMoment}'.")
			ex.add_note("Write it as an ISO-8601 timestamp: analysedAt: 2026-09-04T21:45:00+00:00")
			raise ex from cause

		try:
			packages = configuration.get("packages", None)
		except UnsupportedValueTypeError:
			packages = None

		if packages is None:
			return cls(analysedAt, path, release=release)
		elif not isinstance(packages, Dictionary):
			ex = DependencyError(f"License override file '{path}' states a 'packages' node that isn't a mapping.")
			ex.add_note(f"Got '{packages}'.")
			raise ex

		return cls.FromDictionary(packages, analysedAt, path, release=release)

	@classmethod
	def FromSharedFile(cls, url: URL = SHARED_PACKAGE_OVERRIDES_URL, timeout: float = 2.0) -> Self:
		"""
		Fetch the overrides shared by every repository, or read the copy shipped with pyTooling.

		The shared file states the packages nearly every documentation build pulls in - Sphinx, its themes and
		extensions. It is fetched from ``url`` at every call, so a correction reaches every repository once it is
		released, without a new pyTooling release.

		If the fetch fails - no network, no response within ``timeout``, an HTTP error status, or content that isn't
		an override file - the copy shipped with pyTooling is read instead (:file:`PackageOverrides.yaml` in
		:mod:`pyTooling.Resources`). That is reported as a :exc:`~pyTooling.Dependency.PackageOverridesFetchWarning` to
		a :class:`~pyTooling.Warning.WarningCollector`, with the failure as its cause; without a collector, it's
		dropped.

		:param url:                     Optional, URL of the shared file. Default: :data:`SHARED_PACKAGE_OVERRIDES_URL`.
		:param timeout:                 Optional, timeout in seconds for the request. Default: ``2.0``.
		:returns:                       The shared overrides, fetched or read from the shipped copy.
		:raises ValueError:             If parameter 'url' is None.
		:raises TypeError:              If parameter 'url' is not of type :class:`~pyTooling.URI.URL`.
		:raises ValueError:             If parameter 'timeout' is None.
		:raises TypeError:              If parameter 'timeout' is not of type :class:`float` or :class:`int`.
		:raises ValueError:             If parameter 'timeout' isn't positive.
		:raises MissingDependencyError: If ``ruamel.yaml`` isn't installed.
		"""
		from pyTooling.Configuration.YAML import Configuration
		from ruamel.yaml.error            import YAMLError

		if url is None:
			raise ValueError("Parameter 'url' is None.")
		elif not isinstance(url, URL):
			ex = TypeError("Parameter 'url' is not of type 'URL'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(url)}'.")
			raise ex

		if timeout is None:
			raise ValueError("Parameter 'timeout' is None.")
		elif not isinstance(timeout, (float, int)):
			ex = TypeError("Parameter 'timeout' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(timeout)}'.")
			raise ex
		elif timeout <= 0:
			ex = ValueError("Parameter 'timeout' isn't positive.")
			ex.add_note(f"Got value '{timeout}'.")
			raise ex

		try:
			with Session() as session:
				response = session.get(str(url), timeout=timeout)
				response.raise_for_status()

			# A configuration is read from a file, and it holds the whole document once it is constructed.
			with TemporaryDirectory() as directory:
				path = Path(directory) / "PackageOverrides.yaml"
				with path.open("w", encoding="utf-8") as file:
					file.write(response.text)

				configuration = Configuration(path)

			formatVersion = configuration.get("format", None)
			legacyVersion = configuration.get("version", None)
			if formatVersion is not None and legacyVersion is not None:
				ex = DependencyError(f"License override file '{url}' states both 'format' and 'version'.")
				ex.add_note("Structure 0.2 renamed 'version' to 'format'; state only 'format'.")
				raise ex
			elif formatVersion is None and legacyVersion is None:
				ex = DependencyError(f"License override file '{url}' states no 'format'.")
				ex.add_note("It says which structure the file is written for, so a later one can be told apart.")
				ex.add_note(f'Add it as the first field: format: "{cls.SCHEMA_VERSION_LATEST}"')
				raise ex

			formatField =   "format" if formatVersion is not None else "version"
			schemaVersion = formatVersion if formatVersion is not None else legacyVersion
			try:
				fileVersion = SemanticVersion.Parse(str(schemaVersion))
			except ValueError as cause:
				ex = DependencyError(
					f"License override file '{url}' states a '{formatField}' that isn't a version number."
				)
				ex.add_note(f"Got '{schemaVersion}'.")
				raise ex from cause

			if fileVersion not in cls._FORMAT_FIELDS:
				known = ", ".join(f"'{version}'" for version in cls._FORMAT_FIELDS)
				ex =    DependencyError(f"License override file '{url}' is written for structure '{fileVersion}'.")
				ex.add_note(f"This reads {known}.")
				raise ex
			elif cls._FORMAT_FIELDS[fileVersion] != formatField:
				ex = DependencyError(
					f"License override file '{url}' states structure '{fileVersion}' as '{formatField}'."
				)
				ex.add_note(f"Structure '{fileVersion}' states it as '{cls._FORMAT_FIELDS[fileVersion]}'.")
				raise ex

			release = None
			if (releaseValue := configuration.get("release", None)) is not None:
				try:
					release = YearMonthDayVersion.Parse(str(releaseValue), validator=cls._RELEASE_VALIDATOR)
				except ValueError as cause:
					ex = DependencyError(f"License override file '{url}' states a 'release' that isn't a date YYYY.MM.DD.")
					ex.add_note(f"Got '{releaseValue}'.")
					ex.add_note('Write the release date quoted, YYYY.MM.DD, for example: release: "2026.12.06"')
					raise ex from cause

			if (analysedMoment := configuration.get("analysedAt", None)) is None:
				ex = DependencyError(f"License override file '{url}' states no 'analysedAt' timestamp.")
				ex.add_note("These statements are written by hand, so nothing else records how old they are.")
				ex.add_note("Add an ISO-8601 timestamp, for example: analysedAt: 2026-09-04T21:45:00+00:00")
				raise ex

			try:
				analysedAt = datetime.fromisoformat(str(analysedMoment))
			except ValueError as cause:
				ex = DependencyError(
					f"License override file '{url}' states an 'analysedAt' that isn't an ISO-8601 timestamp."
				)
				ex.add_note(f"Got '{analysedMoment}'.")
				ex.add_note("Write it as an ISO-8601 timestamp: analysedAt: 2026-09-04T21:45:00+00:00")
				raise ex from cause

			try:
				packages = configuration.get("packages", None)
			except UnsupportedValueTypeError:
				packages = None

			if packages is None:
				overrides = cls(analysedAt, url=url, release=release)
			elif not isinstance(packages, Dictionary):
				ex = DependencyError(f"License override file '{url}' states a 'packages' node that isn't a mapping.")
				ex.add_note(f"Got '{packages}'.")
				raise ex
			else:
				overrides = cls.FromDictionary(packages, analysedAt, url=url, release=release)
		except (RequestException, OSError, YAMLError, ConfigurationError, DependencyError) as cause:
			copy = getResourceFile(Resources, "PackageOverrides.yaml")
			WarningCollector.Raise(
				PackageOverridesFetchWarning(f"Shared package overrides couldn't be read from '{url}'.", url=url),
				cause,
				notes=f"Read the copy shipped with pyTooling instead: '{copy}'."
			)

			return cls.FromFile(copy)

		return overrides

	@classmethod
	def FromDictionary(
		cls,
		packages:   Union[Mapping[str, Any], Dictionary],
		analysedAt: Nullable[datetime] = None,
		path:       Nullable[Path] = None,
		url:        Nullable[URL] = None,
		release:    Nullable[YearMonthDayVersion] = None
	) -> Self:
		"""
		Build overrides from an already parsed mapping.

		Keeping this apart from :meth:`FromFile` is what lets the overrides be assembled in code, and tested, without
		a file and without YAML.

		A :class:`~pyTooling.Configuration.Dictionary` is accepted beside a plain :class:`dict`, which is what lets
		:meth:`FromFile` hand over a configuration node without flattening it first. Only ``items()`` and ``get()``
		are read, so a configuration node of either backend fits - it is **not** a :class:`~typing.Mapping`, because
		its bare iteration yields values rather than keys.

		:param packages:         Mapping of a package's name to what is stated for it.
		:param analysedAt:       Optional, the day these statements were last checked. :meth:`FromFile` requires one;
		                         overrides assembled in code are as old as the code and need none.
		:param path:             Optional, path of the file the mapping was read from.
		:param url:              Optional, URL the mapping was fetched from.
		:param release:          Optional, release of the statements, as the file states it.
		:returns:                The overrides the mapping states.
		:raises TypeError:       If parameter 'analysedAt' is not of type :class:`~datetime.datetime`.
		:raises TypeError:       If parameter 'path' is not of type :class:`~pathlib.Path`.
		:raises TypeError:       If parameter 'url' is not of type :class:`~pyTooling.URI.URL`.
		:raises TypeError:       If parameter 'release' is not of type :class:`~pyTooling.Versioning.YearMonthDayVersion`.
		:raises DependencyError: If a version specifier can't be parsed.
		"""
		overrides = cls(analysedAt, path, url, release)

		# A configuration node types its values as the whole 'ValueT' union, which every '.get' below would then
		# have to be narrowed against. What is read here is a document either way, so it is read as one.
		statement: Any
		for packageKey, statement in packages.items():
			name, versionExpression = cls._SplitKey(str(packageKey))

			for field, table in (
				("license",    overrides._licenses),
				("licenseURL", overrides._licenseURLs),
				("repository", overrides._repositories),
			):
				if (value := statement.get(field, None)) is not None:
					table.setdefault(name, []).append((versionExpression, str(value), overrides))

			if (justification := statement.get("justification", None)) is not None:
				overrides._justifications[(name, str(versionExpression))] = str(justification)

			if (finding := statement.get("finding", None)) is not None:
				overrides._findings[(name, str(versionExpression))] = str(finding)

		return overrides

	@classmethod
	def Combine(cls, overrides: Iterable[LicenseOverrides]) -> Self:
		"""
		Combine several overrides into one, a later source winning per package key.

		The typical order is the overrides shared by every repository (:meth:`FromSharedFile`), then the repository's
		own file (:meth:`FromFile`). For each package a source states, the combination answers with

		1. the source's keys for that package, in its order - a key equal to an earlier source's key replaces that key's
		   **whole entry**, so a field the later entry leaves out isn't taken from the earlier one,
		2. then the earlier sources' keys for that package which the source doesn't state.

		Two keys are equal, if they name the same package and their version expressions are spelled the same once
		parsed - ``igraph 0.9.10`` and ``igraph ==0.9.10`` are the same key, ``colorama >=0.4, <0.5`` and
		``colorama <0.5, >=0.4`` are not.

		The combination has no :attr:`AnalysedAt`, :attr:`Path` or :attr:`URL` of its own. Each statement keeps the
		overrides it was read from, so a warning about it names the right file and the right analysis date - see
		:meth:`LicenseSourceOf`.

		:param overrides:   The overrides to combine, in order. A later one wins.
		:returns:           The combined overrides.
		:raises ValueError: If parameter 'overrides' is None.
		:raises TypeError:  If parameter 'overrides' is not iterable.
		:raises TypeError:  If parameter 'overrides' contains an item that is not of type :class:`LicenseOverrides`.
		"""
		if overrides is None:
			raise ValueError("Parameter 'overrides' is None.")
		elif not isinstance(overrides, Iterable):
			ex = TypeError("Parameter 'overrides' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(overrides)}'.")
			raise ex

		combination = cls()
		for source in overrides:
			if not isinstance(source, LicenseOverrides):
				ex = TypeError("Parameter 'overrides' contains an item that is not of type 'LicenseOverrides'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(source)}'.")
				raise ex

			# A key states a whole entry, which the tables spread over three fields: collect the keys from all of them.
			statedKeys: dict[str, set[str]] = {}
			for table in (source._licenses, source._licenseURLs, source._repositories):
				for name, statements in table.items():
					statedKeys.setdefault(name, set()).update(str(statement[0]) for statement in statements)

			for combined, stated in (
				(combination._licenses,     source._licenses),
				(combination._licenseURLs,  source._licenseURLs),
				(combination._repositories, source._repositories),
			):
				for name, keys in statedKeys.items():
					earlier = [statement for statement in combined.get(name, []) if str(statement[0]) not in keys]
					if len(statements := stated.get(name, []) + earlier) > 0:
						combined[name] = statements
					else:
						combined.pop(name, None)

		return combination

	@classmethod
	def _SplitKey(cls, packageKey: str) -> tuple[str, PythonVersionExpression[SemanticVersion]]:
		"""
		Split a key into the package it names and the version expression it restricts that package to.

		A key is the shape a requirement line has - a name, then optionally a version expression, with or without a
		space between them. A key naming only a package gives an expression with no constraints, which matches every
		version.

		:param packageKey:       The key as the file writes it.
		:returns:                A 2-tuple consisting of:

		                         * The canonical package name.
		                         * The version expression; without constraints, if the key names only a package.
		:raises DependencyError: If what follows the name isn't a version expression.
		"""
		match = cls._PACKAGE_KEY.match(packageKey)
		if match is None:                                              # pragma: no cover
			ex = DependencyError(f"Key '{packageKey}' doesn't name a package.")
			raise ex

		try:
			versionExpression: PythonVersionExpression[SemanticVersion] = PythonVersionExpression.Parse(match["expression"])
		except (LicenseExpressionError, ValueError) as cause:
			ex = DependencyError(f"Key '{packageKey}' states a version expression that can't be parsed.")
			ex.add_note(f"Got '{match['expression']}'.")
			ex.add_note("A bare version is an equality, so 'igraph 0.10' and 'igraph ==0.10' state the same thing.")
			raise ex from cause

		return canonicalize_name(match["name"]), versionExpression

	def LicenseOf(self, packageName: str, version: Nullable[SemanticVersion] = None) -> Nullable[str]:
		"""
		Return the license expression stated for a package, or for one of its versions.

		Keys are tried in the order the file writes them and the first one this version satisfies wins, so a
		narrower statement answers before the bare name it refines.

		:param packageName: Name of the package.
		:param version:     Optional, the version to answer for. Without one, only a key naming no version answers.
		:returns:           The license expression stated, or ``None`` if the package isn't overridden.
		"""
		if (statement := self._Lookup(self._licenses, packageName, version)) is None:
			return None

		return statement[1]

	def LicenseSourceOf(self, packageName: str, version: Nullable[SemanticVersion] = None) -> Nullable[LicenseOverrides]:
		"""
		Return the overrides the license statement for a package, or for one of its versions, was read from.

		Overrides read from one source answer with themselves. A combination (:meth:`Combine`) answers with the source
		whose key :meth:`LicenseOf` answers from, so a warning about the statement names that source's :attr:`Path` or
		:attr:`URL`, and its :attr:`AnalysedAt`.

		:param packageName: Name of the package.
		:param version:     Optional, the version to answer for. Without one, only a key naming no version answers.
		:returns:           The overrides stating the license, or ``None`` if the package isn't overridden.
		"""
		if (statement := self._Lookup(self._licenses, packageName, version)) is None:
			return None

		return statement[2]

	def JustificationOf(self, packageName: str, version: Nullable[SemanticVersion] = None) -> Nullable[str]:
		"""
		Return why the license of a package, or of one of its versions, is stated by hand.

		The justification belongs to the key :meth:`LicenseOf` answers from - a ``justification`` beside its
		``license`` - and is read from the overrides that key was read from, also in a combination (:meth:`Combine`).
		Another key's justification never answers for it.

		:param packageName: Name of the package.
		:param version:     Optional, the version to answer for. Without one, only a key naming no version answers.
		:returns:           The justification stated beside the license, or ``None`` if the package isn't overridden or
		                    its key states none.
		"""
		if (statement := self._Lookup(self._licenses, packageName, version)) is None:
			return None

		return statement[2]._justifications.get((canonicalize_name(packageName), str(statement[0])), None)

	def FindingOf(self, packageName: str, version: Nullable[SemanticVersion] = None) -> Nullable[str]:
		"""
		Return a caveat on the license of a package, or of one of its versions.

		A finding is stated when the statement is right as far as it goes, but the project's license text deviates from
		what it names - colorama's LICENSE.txt rewords BSD-3-Clause's third clause, for instance. A documentation build
		shows it beside the license, as a warning. Like a justification (:meth:`JustificationOf`), it belongs to the key
		:meth:`LicenseOf` answers from, also in a combination (:meth:`Combine`).

		:param packageName: Name of the package.
		:param version:     Optional, the version to answer for. Without one, only a key naming no version answers.
		:returns:           The finding stated beside the license, or ``None`` if the package isn't overridden or its key
		                    states none.
		"""
		if (statement := self._Lookup(self._licenses, packageName, version)) is None:
			return None

		return statement[2]._findings.get((canonicalize_name(packageName), str(statement[0])), None)

	def RepositoryJustificationOf(self, packageName: str, version: Nullable[SemanticVersion] = None) -> Nullable[str]:
		"""
		Return why the repository of a package, or of one of its versions, is stated by hand.

		The justification belongs to the key :meth:`RepositoryOf` answers from, and is read from the overrides that key
		was read from, also in a combination (:meth:`Combine`). Another key's justification never answers for it.

		:param packageName: Name of the package.
		:param version:     Optional, the version to answer for. Without one, only a key naming no version answers.
		:returns:           The justification stated beside the repository, or ``None`` if no repository is stated or
		                    its key states no justification.
		"""
		if (statement := self._Lookup(self._repositories, packageName, version)) is None:
			return None

		return statement[2]._justifications.get((canonicalize_name(packageName), str(statement[0])), None)

	def LicenseURLOf(self, packageName: str, version: Nullable[SemanticVersion] = None) -> Nullable[str]:
		"""
		Return the URL of a package's license text, where one was stated.

		:param packageName: Name of the package.
		:param version:     Optional, the version to answer for. Without one, only a key naming no version answers.
		:returns:           The URL stated, or ``None``.
		"""
		if (statement := self._Lookup(self._licenseURLs, packageName, version)) is None:
			return None

		return statement[1]

	@staticmethod
	def _Lookup(
		table:       dict[str, list[tuple[PythonVersionExpression[SemanticVersion], str, LicenseOverrides]]],
		packageName: str,
		version:     Nullable[SemanticVersion]
	) -> Nullable[tuple[PythonVersionExpression[SemanticVersion], str, LicenseOverrides]]:
		"""
		Return the first statement in one table whose key applies to a version.

		:param table:       One of the per-package tables.
		:param packageName: Name of the package.
		:param version:     The version to answer for. Without one, only an unrestricted key answers.
		:returns:           A 3-tuple consisting of:

		                    * The version expression of the statement's key.
		                    * What the key states.
		                    * The overrides the statement was read from.

		                    Or ``None``, if no statement applies.
		"""
		if (entries := table.get(canonicalize_name(packageName), None)) is None:
			return None

		for statement in entries:
			# Without a version, only a key that restricts nothing can be said to apply.
			if version in statement[0] if version is not None else len(statement[0]) == 0:
				return statement

		return None

	def RepositoryOf(self, packageName: str, version: Nullable[SemanticVersion] = None) -> Nullable[str]:
		"""
		Return the URL of a package's source repository, where one was stated.

		:param packageName: Name of the package.
		:param version:     Optional, the version to answer for. Without one, only a key naming no version answers.
		:returns:           The URL stated, or ``None``.
		"""
		if (statement := self._Lookup(self._repositories, packageName, version)) is None:
			return None

		return statement[1]

	def __len__(self) -> int:
		"""
		Return the number of packages that are overridden.

		:returns: Number of overridden packages.
		"""
		return len(set(self._licenses) | set(self._licenseURLs) | set(self._repositories))

	def __str__(self) -> str:
		"""
		Return a string representation of these overrides.

		:returns: The number of packages that are overridden.
		"""
		return f"LicenseOverrides({len(self)} packages)"


_LicenseOverrides = LicenseOverrides
"""
Alias of :class:`LicenseOverrides` for annotations in a class with a property named ``LicenseOverrides``, which the
class body binds.
"""


@export
class LazyLoaderState(IntEnum):
	"""
	Loading states of a lazy-loadable object, in the order they are reached.

	The states are ordered, so a loader can be asked for *at least* a given state and does nothing when the object is
	already loaded that far.
	"""
	Uninitialized =   0  #: No data or minimal data like ID or name.
	Initialized =     1  #: Initialized by some __init__ parameters.
	PartiallyLoaded = 2  #: Some additional data was loaded.
	FullyLoaded =     3  #: All data is loaded.
	PostProcessed =   4  #: Loaded data triggered further processing.


@export
class lazy:
	"""
	Decorator loading an object far enough, before a method or property of it is used.

	The object is a :class:`LazyLoadableMixin`; the decorator passes the state given to it to the object's
	``__lazy_loader__``, unless the object reached that state already. It is applied to a method, or on top of a property:

	.. code-block:: Python

	   @lazy(LazyLoaderState.PartiallyLoaded)
	   def Method(self) -> None:
	     ...

	   @lazy(LazyLoaderState.PartiallyLoaded)
	   @readonly
	   def Property(self) -> int:
	     ...
	"""

	def __init__(self, _requiredState: LazyLoaderState = LazyLoaderState.PartiallyLoaded):
		"""
		Initialize the decorator with the loading state its member needs.

		:param _requiredState: Optional, state the object has to be loaded to before the decorated member is used.
		"""
		self._requiredState = _requiredState
		self._wrapped = None

	def __call__(self, wrapped):
		"""
		Apply the decorator to a method or property.

		:param wrapped: The method or property to load lazily.
		:returns:       The decorator itself, which acts as the descriptor of the decorated member.
		"""
		self._wrapped = wrapped
		# If it's a function, we update metadata.
		# If it's a property, it doesn't support update_wrapper directly.
		if hasattr(wrapped, "__name__"):
			update_wrapper(self, wrapped)

		return self

	def __get__(self, obj, objtype=None):
		"""
		Load the object far enough, then hand out the decorated property's value or a bound method.

		:param obj:     The object the decorated member is accessed on, or ``None`` for a class access.
		:param objtype: Optional, the class the decorated member is accessed on.
		:returns:       The property's value, a bound wrapper around the method, or the decorator itself.
		"""
		if obj is None:
			return self

		# 1. Thread-safe state check
		with obj.__lazy_lock__:
			if obj.__lazy_state__ < self._requiredState:
				obj.__lazy_loader__(self._requiredState)

		# 2. Determine if we are wrapping a property or a method
		if isinstance(self._wrapped, property):
			# If it's a property, call its __get__ to return the value
			return self._wrapped.__get__(obj, objtype)

		# 3. Otherwise, treat as a method and return a bound wrapper
		@wraps(self._wrapped)
		def wrapper(*args, **kwargs):
			"""
			Nested function binding the decorated method to the object it was accessed on.

			:param args:   Positional parameters passed to the decorated method.
			:param kwargs: Named parameters passed to the decorated method.
			:returns:      Whatever the decorated method returns.
			"""
			return self._wrapped(obj, *args, **kwargs)

		return wrapper


@export
class LazyLoadableMixin(metaclass=ExtendedType, mixin=True):
	"""
	Mixin-class for objects whose details are fetched on first use.

	The object is created from what its creator knows - often little more than a name - and everything else is loaded
	when it is needed. The mixin records how far the object is loaded (:attr:`__lazy_state__`) and serializes
	concurrent loading (:attr:`__lazy_lock__`); the deriving class implements a ``__lazy_loader__`` method and decides what
	loading means.
	"""
	__lazy_state__: LazyLoaderState  #: State of the lazy loading process for this object.
	__lazy_lock__:  RLock            #: Lock serializing concurrent lazy loading of this object.

	def __init__(self, targetLevel: LazyLoaderState = LazyLoaderState.Initialized) -> None:
		"""
		Initialize the lazy-loading state of an object.

		:param targetLevel: Optional, state the object should be loaded to immediately; by default nothing is loaded.
		"""
		self.__lazy_state__ = LazyLoaderState.Initialized
		self.__lazy_lock__ = RLock()

		if targetLevel > self.__lazy_state__:
			with self.__lazy_lock__:
				self.__lazy_loader__(targetLevel)

	@abstractmethod
	def __lazy_loader__(self, targetLevel: LazyLoaderState) -> None:
		"""
		Load the object's details up to the given state.

		:param targetLevel: State the object needs to be loaded to.
		"""
		pass


@export
class Distribution(metaclass=ExtendedType, slots=True):
	"""
	A single downloadable file of a release - a wheel or a source archive.
	"""
	_filename:   str       #: Filename of the distribution's file.
	_url:        _URL      #: URL to download the distribution's file from.
	_uploadTime: datetime  #: Time when the distribution was uploaded to the package index.

	def __init__(self, filename: str, url: Union[str, URL], uploadTime: datetime) -> None:
		"""
		Initialize a distribution with the data the package index reports for it.

		:param filename:   Filename of the distribution's file.
		:param url:        URL to download the file from, as a string or a parsed URL.
		:param uploadTime: Time the distribution was uploaded to the package index.
		:raises TypeError: If a parameter is not of the expected type.
		"""
		if not isinstance(filename, str):
			ex = TypeError("Parameter 'filename' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(filename)}'.")
			raise ex

		self._filename = filename

		if isinstance(url, str):
			url = URL.Parse(url)
		elif not isinstance(url, URL):
			ex = TypeError("Parameter 'url' is not of type 'URL'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(url)}'.")
			raise ex

		self._url = url

		if not isinstance(uploadTime, datetime):
			ex = TypeError("Parameter 'uploadTime' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(uploadTime)}'.")
			raise ex

		self._uploadTime = uploadTime

	@readonly
	def Filename(self) -> str:
		"""
		Read-only property to access the distribution's filename (:attr:`_filename`).

		:returns: Filename of the distribution.
		"""
		return self._filename

	@readonly
	def URL(self) -> URL:
		"""
		Read-only property to access the URL this distribution can be downloaded from (:attr:`_url`).

		:returns: Download URL of the distribution.
		"""
		return self._url

	@readonly
	def UploadTime(self) -> datetime:
		"""
		Read-only property to access the time this distribution was uploaded (:attr:`_uploadTime`).

		:returns: Upload time of the distribution.
		"""
		return self._uploadTime

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of this distribution.

		:returns: The distribution's filename, prefixed by its kind.
		"""
		return f"Distribution: {self._filename}"

	def __str__(self) -> str:
		"""
		Return a string representation of this distribution.

		:returns: The distribution's filename.
		"""
		return f"{self._filename}"


@export
class Release(PackageVersion, LazyLoadableMixin):
	"""
	One released version of a project on a Python package index.

	A release knows its distributions (the files that can be downloaded) and its requirements, sorted into the extras
	they belong to. Both are fetched from the index on first use, which reports the warnings of
	:meth:`UpdateDetailsFromPyPIJSON`.
	"""
	_files:        list[Distribution]                      #: Distributions (wheels, source archives) of this release.
	_requirements: dict[Nullable[str], list[Requirement]]  #: Requirements per extra; ``None`` collects the unconditional ones.

	_api:          Nullable[URL]                           #: URL of the package index's API, used to load the release's details.
	_session:      Nullable[Session]                       #: HTTP session reused for the API requests.

	def __init__(
		self,
		version:      Union[PythonVersion, YearReleaseVersion],
		timestamp:    datetime,
		files:        Nullable[Iterable[Distribution]] = None,
		requirements: Nullable[Mapping[str, list[Requirement]]] = None,
		project:      Nullable[Project] = None,
		lazy:         LazyLoaderState = LazyLoaderState.Initialized
	) -> None:
		"""
		Initialize a release of a project.

		The API endpoint and the HTTP session are taken from the project's package index, so a release created from a
		project can fetch its own details. If ``lazy`` asks for them, they're fetched right away, which reports the
		warnings of :meth:`UpdateDetailsFromPyPIJSON`.

		:param version:      Version number of this release.
		:param timestamp:    Time this version was released.
		:param files:        Optional, distributions of this release.
		:param requirements: Optional, requirements of this release, by extra.
		:param project:      Optional, project this release belongs to.
		:param lazy:         Optional, state the release should be loaded to immediately.
		"""
		if project is not None and (storage := project._storage) is not None:
			self._api =     storage._api
			self._session = storage._session
		else:
			self._api =     None
			self._session = None

		super().__init__(version, project, timestamp)
		LazyLoadableMixin.__init__(self, lazy)

		self._files = list(files) if files is not None else []
		self._requirements = dict(requirements) if requirements is not None else {None: []}

	def __lazy_loader__(self, targetLevel: LazyLoaderState) -> None:
		"""
		Download the release's details and post-process them, as far as the target state demands.

		A step reached already isn't repeated: a release with its details asked to be post-processed doesn't download
		them again.

		:param targetLevel: State the release needs to be loaded to.
		"""
		if targetLevel >= LazyLoaderState.PartiallyLoaded and self.__lazy_state__ < LazyLoaderState.PartiallyLoaded:
			self.DownloadDetails()

		if targetLevel >= LazyLoaderState.PostProcessed:
			self.PostProcess()

	@lazy(LazyLoaderState.PostProcessed)
	@PackageVersion.DependsOn.getter
	def DependsOn(self) -> dict[Package, dict[SemanticVersion, PackageVersion]]:
		"""
		Read-only property to access the packages this release depends on.

		:returns: Dictionary of packages and their versions this release depends on.
		"""
		return super().DependsOn

	@readonly
	def Project(self) -> Project:
		"""
		Read-only property to access the project this release belongs to (:attr:`_package`).

		:returns: The project this release belongs to.
		"""
		return self._package

	@lazy(LazyLoaderState.PartiallyLoaded)
	@readonly
	def Files(self) -> list[Distribution]:
		"""
		Read-only property to access the distributions published for this release (:attr:`_files`).

		:returns: List of distributions.
		"""
		return self._files

	@lazy(LazyLoaderState.PartiallyLoaded)
	@readonly
	def Requirements(self) -> dict[str, list[Requirement]]:
		"""
		Read-only property to access the release's requirements, grouped by extra (:attr:`_requirements`).

		:returns: Dictionary of extras and their requirements. Requirements without an extra are stored under ``None``.
		"""
		return self._requirements

	def _GetPyPIEndpoint(self) -> str:
		"""
		Return the API endpoint describing this release.

		:returns: The endpoint's path, relative to the index's API URL.
		"""
		return f"{self._package._name.lower()}/{self._version}/json"

	def DownloadDetails(self) -> None:
		"""
		Download this release's details from the package index and load the projects it requires.

		Reading the details reports an :exc:`~pyTooling.Dependency.UndeclaredExtraMarkerWarning` or an
		:exc:`~pyTooling.Dependency.UnknownLicenseWarning` to a :class:`~pyTooling.Warning.WarningCollector`, see
		:meth:`UpdateDetailsFromPyPIJSON`; without a collector, they're dropped.

		:raises NoSessionAvailableError: If the release wasn't created by a package index, so it has no session. |br|
		                                 A session is opened by the package index and handed to the objects it
		                                 creates.
		:raises ReleaseNotFoundError:    If the index doesn't know this release.
		:raises PackageIndexError:       If the index responds with another HTTP error status.
		"""
		if self._session is None:
			ex = NoSessionAvailableError(
				f"No session available to download release '{self._version}' of package '{self._package._name}'.",
				projectName=self._package._name,
				version=self._version
			)
			ex.add_note("A session is opened by the package index and handed to the objects it creates.")
			raise ex

		response = self._session.get(url=f"{self._api}{self._GetPyPIEndpoint()}")
		try:
			response.raise_for_status()
		except HTTPError as cause:
			if cause.response is not None and cause.response.status_code == 404:
				raise ReleaseNotFoundError(
					f"Release '{self._version}' of package '{self._package._name}' not found.",
					projectName=self._package._name,
					version=self._version
				) from cause

			raise PackageIndexError(
				f"Package index responded {response.status_code} {response.reason} for release '{self._version}' of "
				f"package '{self._package._name}'.",
				projectName=self._package._name,
				version=self._version
			) from cause

		self.UpdateDetailsFromPyPIJSON(response.json())

		index: PythonPackageIndex = self._package._storage
		for requirement in self._requirements[None]:
			# a project the index reported as unknown before stays a requirement of this release; it isn't registered
			if canonicalize_name(requirement.name) not in index._unknownProjects:
				index.DownloadProject(requirement.name, LazyLoaderState.Initialized)

	def UpdateDetailsFromPyPIJSON(self, json) -> None:
		"""
		Fill this release from the JSON document the package index returned.

		The requirements are sorted into the extras they belong to. A requirement lands under ``None`` when it has no
		marker at all, and also when its marker conditions it on the *environment* rather than on an extra -
		``importlib-resources; python_version < "3.7"`` is required unconditionally, just not everywhere. A requirement
		naming several extras - ``lxml; extra == "xml" or extra == "all"`` - lands under each of them. A
		requirement naming an extra the release does not declare is reported as an
		:exc:`~pyTooling.Dependency.UndeclaredExtraMarkerWarning`, and a license that can't be resolved as an
		:exc:`~pyTooling.Dependency.UnknownLicenseWarning` (see :meth:`_ResolveLicense`), each to a
		:class:`~pyTooling.Warning.WarningCollector`; without a collector, they're dropped. pip doesn't install such a
		requirement either: it installs the requirements of the extras a release declares only.

		Metadata older than core-metadata 2.1 has no ``provides_extra`` field. Its extras are recovered from the
		markers naming them, because dropping every conditional requirement of an old release would empty exactly the
		releases a version-aware dependency graph is built to look at. A declared extra keeps the spelling it was
		declared with; a recovered one has no such spelling, so it keeps the canonical one - ``theme_furo`` written in
		a marker is recovered as ``theme-furo``.

		:param json: The parsed JSON document describing this release.
		"""
		infoNode = json["info"]
		self._ResolveLicense(infoNode)
		self._ResolveURLs(infoNode)

		requirements = [Requirement(requirement) for requirement in (infoNode["requires_dist"] or ())]

		# The declared spelling is kept as the key, while the canonical one - 'code_style' and 'code-style' are the
		# same extra - is what a marker is matched against.
		if (declaredExtras := infoNode["provides_extra"]) is not None:
			extras = {canonicalize_name(extra): extra for extra in declaredExtras}
		else:
			extras = {}
			for requirement in requirements:
				if requirement.marker is not None:
					for name in _EXTRA_MARKER.findall(str(requirement.marker)):
						extras.setdefault(canonicalize_name(name), name)

		self._requirements = {extra: [] for extra in extras.values()}
		self._requirements[None] = []

		if len(requirements) > 0:
			brokenRequirements = []
			for req in requirements:
				# A marker naming no extra conditions the requirement on the interpreter or the platform, so the
				# requirement is unconditional as far as the extras are concerned.
				if req.marker is None or len(namedExtras := _EXTRA_MARKER.findall(str(req.marker))) == 0:
					self._requirements[None].append(req)
					continue

				# a marker can name an extra twice, e.g. for two platforms
				declared = [extras[name] for name in dict.fromkeys(map(canonicalize_name, namedExtras)) if name in extras]
				for extra in declared:
					self._requirements[extra].append(req)

				if len(declared) == 0:
					brokenRequirements.append(req)

			if len(brokenRequirements) > 0:
				WarningCollector.Raise(
					UndeclaredExtraMarkerWarning(
						f"Package '{self._package._name}' has {len(brokenRequirements)} requirement(s) whose marker matches no "
						"declared extra.",
						release=self,
						requirements=brokenRequirements
					),
					notes=[f"Broken requirement: {req}" for req in brokenRequirements]
				)
				# Preserving the broken requirements under the special index 0 makes 'Requirements' a dictionary of mixed
				# key types (str, None and int), which no consumer expects.
				# self._requirements[0] = brokenRequirements

		self.__lazy_state__ = LazyLoaderState.FullyLoaded

	def _ResolveLicense(self, infoNode: Mapping[str, Any]) -> None:
		"""
		Resolve this release's license from what was published, and from what was stated by hand.

		The sources are consulted in order of how much they can be trusted, and the first one that answers wins:

		1. the :class:`LicenseOverrides` of the package index - an explicit statement always wins,
		2. ``license_expression``, the PEP 639 field, which is an SPDX expression by definition,
		3. ``license``, the legacy free-text field - it is handed to the parser like any other candidate, and a field
		   holding the license's full text simply doesn't parse,
		4. a license classifier, but only when it means exactly one license - ``License :: OSI Approved :: BSD
		   License`` means either ``BSD-2-Clause`` or ``BSD-3-Clause`` and is never guessed at.

		An override that resolves brings its justification and its finding along (:meth:`LicenseOverrides.JustificationOf`,
		:meth:`LicenseOverrides.FindingOf`), kept in :attr:`~pyTooling.Dependency.PackageVersion.LicenseJustification`
		and :attr:`~pyTooling.Dependency.PackageVersion.Finding`.

		``License :: Other/Proprietary License`` and ``License :: Public Domain`` are the classifiers that resolve
		without parsing anything: SPDX has no identifier for a license that isn't published, nor for the public domain,
		so they become a :class:`~pyTooling.Licensing.ProprietaryLicense` or a :class:`~pyTooling.Licensing.PublicDomain`,
		and the classifier itself is what :attr:`~pyTooling.Dependency.PackageVersion.PublishedLicense` reports.

		Whatever was found is parsed into a :class:`~pyTooling.Licensing.LicenseExpression` and kept verbatim in
		:attr:`~pyTooling.Dependency.PackageVersion.PublishedLicense`, even when it doesn't parse. A release whose
		license stays unresolved is reported as an
		:class:`~pyTooling.Dependency.UnknownLicenseWarning` naming what was published, because that is the list of
		packages the override file has to answer for; without a :class:`~pyTooling.Warning.WarningCollector`, it's
		dropped. A release publishing ``NOASSERTION`` or ``NONE`` is on that list too - the *statement* resolved, the
		license is still unknown. An override that doesn't parse is reported the same way, naming the override file and
		its statement, because that is the file to correct; the published metadata isn't read in its place.

		:param infoNode: The ``info`` node of the JSON document describing this release.
		"""
		index: PythonPackageIndex = self._package._storage
		overrides =              index._licenseOverrides
		published =              []
		candidates =             []
		proprietaryClassifier =  None
		publicDomainClassifier = None

		overrideRejected = False
		if (override := overrides.LicenseOf(self._package._name, self._version)) is not None:
			candidates.append(override)
		else:
			if (licenseExpression := infoNode.get("license_expression", None)) is not None:
				published.append(f"license_expression: {licenseExpression}")
				candidates.append(licenseExpression)
			elif (licenseText := (infoNode.get("license", None) or "").strip()) != "":
				published.append(f"license: {licenseText[:_LICENSE_NOTE_LENGTH]}")
				candidates.append(licenseText)

			for classifier in infoNode.get("classifiers", None) or ():
				if not classifier.startswith("License ::"):
					continue

				published.append(f"classifier: {classifier}")
				if classifier == _PROPRIETARY_CLASSIFIER:
					proprietaryClassifier = classifier
				elif classifier == _PUBLIC_DOMAIN_CLASSIFIER:
					publicDomainClassifier = classifier
				elif len(matches := LICENSES_BY_CLASSIFIER.get(classifier, ())) == 1:
					candidates.append(matches[0].SPDXIdentifier)

				break

		for candidate in candidates:
			try:
				self._licenseExpression = LicenseExpression.Parse(candidate)
			except (LicenseExpressionError, ValueError):
				continue

			# The expression keeps the candidate as its 'OriginalText', which is the only place it is held.
			break
		else:
			# An override is the only candidate, so nothing resolving means the override was rejected.
			overrideRejected = override is not None
			if proprietaryClassifier is not None:
				# SPDX has no identifier for a proprietary license, so there is nothing to parse - the node is built,
				# and it carries the classifier it was built from.
				self._licenseExpression = ProprietaryLicense(originalText=proprietaryClassifier)
			elif publicDomainClassifier is not None:
				# Neither has the public domain an identifier: the node is built and carries its classifier.
				self._licenseExpression = PublicDomain(originalText=publicDomainClassifier)
			else:
				# Nothing resolved. 'NOASSERTION' is what SPDX says for that, and the node keeps what was published.
				self._licenseExpression = UnknownLicense(
					LicenseAbsence.NoAssertion,
					candidates[0] if len(candidates) > 0 else ""
				)

		if override is not None and not overrideRejected:
			self._licenseJustification = overrides.JustificationOf(self._package._name, self._version)
			self._finding =              overrides.FindingOf(self._package._name, self._version)

		if (licenseURL := overrides.LicenseURLOf(self._package._name, self._version)) is not None:
			self._licenseURL = URL.Parse(licenseURL)

		# 'UnknownLicense' covers both: the index said 'NOASSERTION' itself, and nothing resolved at all. Either way
		# the license is unknown, which is what this list is for.
		if isinstance(self._licenseExpression, UnknownLicense):
			if overrideRejected:
				# Combined overrides answer with the source the statement was read from, which is the file to correct.
				statedBy = overrides.LicenseSourceOf(self._package._name, self._version)
				if statedBy._path is not None:
					source = f"license override file '{statedBy._path}'"
				elif statedBy._url is not None:
					source = f"license override file '{statedBy._url}'"
				else:
					source = "license overrides"

				notes = [f"'{override}', stated by the {source}, isn't a license expression 'pyTooling.Licensing' knows."]
				if (justification := overrides.JustificationOf(self._package._name, self._version)) is not None:
					notes.append(f"Justification: {justification}")
			elif len(published) > 0:
				notes = published
			else:
				notes = ["The package index published no license information."]

			WarningCollector.Raise(
				UnknownLicenseWarning(
					f"License of '{self._package._name}' {self._version} couldn't be resolved.",
					projectName=self._package._name,
					version=self._version
				),
				notes=notes
			)

	def _ResolveURLs(self, infoNode: Mapping[str, Any]) -> None:
		"""
		Resolve this release's project URLs from what the package index published.

		``project_urls`` is a free-text mapping - one project writes ``Source``, another ``Source Code``,
		``Repository`` or ``GitHub`` for the same thing - so its keys are matched case-insensitively against a list of
		aliases per URL and the first alias present wins. ``home_page`` is the fallback for the homepage, and the
		homepage is the last resort for the repository, which is what the project-level resolver used to do. A repository
		stated by hand wins over all of them and brings its justification along
		(:meth:`LicenseOverrides.RepositoryJustificationOf`), kept in
		:attr:`~pyTooling.Dependency.PackageVersion.RepositoryJustification`.

		These are resolved per release rather than per package because they move: a project migrating from Google
		Code or SourceForge to GitHub has one repository URL before the migration and another after it.
		:attr:`~pyTooling.Dependency.Package.RepositoryURL` and its siblings mirror the latest release, so the
		package still answers for the current state.

		A published value that is empty or ``UNKNOWN`` - what distutils wrote for a field not given - counts as not
		published. A value that isn't a URL counts as not published either, and is reported to a
		:class:`~pyTooling.Warning.WarningCollector` as :exc:`~pyTooling.Dependency.UnparsableURLWarning`.

		:param infoNode: The ``info`` node of the JSON document describing this release.
		"""
		projectURLs = {
			str(key).strip().lower(): value
			for key, value in (infoNode.get("project_urls", None) or {}).items()
			if value is not None
		}

		def parse(field: str, text: str) -> Nullable[URL]:
			"""
			Nested function parsing a URL the package index published.

			:param field: Name of the field the URL was published in, for the warning.
			:param text:  The published URL.
			:returns:     The URL, or ``None`` if the text is empty, ``UNKNOWN`` or no URL.
			"""
			if text == "" or text == "UNKNOWN":
				return None

			try:
				return URL.Parse(text)
			except URLError as cause:
				WarningCollector.Raise(
					UnparsableURLWarning(
						f"URL '{field}' of '{self._package._name}' {self._version} isn't a URL.",
						projectName=self._package._name,
						version=self._version
					),
					cause,
					notes=f"Got value '{_hidePassword(text)}'."
				)

			return None

		def urlFor(aliases: tuple[str, ...]) -> Nullable[URL]:
			"""
			Return the first of the given aliases the package index published a URL for.

			:param aliases: The keys to look for, most specific first.
			:returns:       The URL of the first alias that is present and parses, or ``None`` if none of them is.
			"""
			for alias in aliases:
				if (text := projectURLs.get(alias, None)) is not None and (url := parse(alias, text)) is not None:
					return url

			return None

		self._documentationURL = urlFor(_DOCUMENTATION_URL_ALIASES)
		self._issueTrackerURL  = urlFor(_ISSUE_TRACKER_URL_ALIASES)
		self._changelogURL     = urlFor(_CHANGELOG_URL_ALIASES)
		self._projectURL      = urlFor(_PROJECT_URL_ALIASES)

		if self._projectURL is None and (homePage := infoNode.get("home_page", None)) is not None:
			self._projectURL = parse("home_page", homePage)

		index:     PythonPackageIndex = self._package._storage
		overrides: LicenseOverrides   = index._licenseOverrides
		if (repository := overrides.RepositoryOf(self._package._name, self._version)) is not None:
			self._repositoryURL =           URL.Parse(repository)
			self._repositoryJustification = overrides.RepositoryJustificationOf(self._package._name, self._version)
		elif (repositoryURL := urlFor(_REPOSITORY_URL_ALIASES)) is not None:
			self._repositoryURL = repositoryURL
		else:
			self._repositoryURL = self._projectURL

	def PostProcess(self) -> None:
		"""
		Resolve this release's requirements into dependencies on concrete releases.

		Every required project is downloaded and the releases matching the requirement's specifier are attached as
		dependencies of this release.
		"""
		index: PythonPackageIndex = self._package._storage
		for requirement in self._requirements[None]:
			package = index.DownloadProject(requirement.name)

			for release in package:
				if str(release._version) in requirement.specifier:
					self.AddDependencyToPackageVersion(release)

		self.SortDependencies()
		self.__lazy_state__ = LazyLoaderState.PostProcessed

	@lazy(LazyLoaderState.PartiallyLoaded)
	def __repr__(self) -> str:
		"""
		Return a detailed string representation of this release, loading its details if needed.

		:returns: Package name, version and the number of distributions.
		"""
		return f"Release: {self._package._name}:{self._version} Files: {len(self._files)}"

	def __str__(self) -> str:
		"""
		Return a string representation of this release.

		:returns: The release's version number.
		"""
		return f"{self._version}"


@export
class Project(Package, LazyLoadableMixin):
	"""
	A project (package) on a Python package index, with its releases.

	The list of releases and the project's details are fetched from the index on first use.
	"""
	_YEAR_LETTER_RELEASE: ClassVar[Pattern] = re_compile(r"\d{4}[a-z](?:\.\d+)?")  #: A year-letter release: ``2004b``.

	_url:         Nullable[_URL]     #: URL of the project's page on the package index.

	_api:         Nullable[_URL]     #: URL of the package index's API, used to load the project's details.
	_session:     Nullable[Session]  #: HTTP session reused for the API requests.

	def __init__(
		self,
		name:     str,
		url:      Union[str, URL],
		releases: Nullable[Iterable[Release]] = None,
		index:    Nullable[PythonPackageIndex] = None,
		lazy:     LazyLoaderState = LazyLoaderState.Initialized
	) -> None:
		"""
		Initialize a project on a package index.

		The API endpoint and the HTTP session are taken from the index, so the project can fetch its own details. If
		``lazy`` asks for :attr:`~pyTooling.Dependency.Python.LazyLoaderState.PostProcessed`, the details of every
		release are fetched right away, which reports the warnings of :meth:`DownloadReleaseDetails`.

		:param name:                           Name of the project on the package index.
		:param url:                            URL of the project's page, as a string or a parsed URL.
		:param releases:                       Optional, releases of this project.
		:param index:                          Optional, package index this project is hosted on.
		:param lazy:                           Optional, state the project should be loaded to immediately.
		:raises UnhandledCriticalWarningError: If ``lazy`` asks for
		                                       :attr:`~pyTooling.Dependency.Python.LazyLoaderState.PostProcessed`, a
		                                       release's details can't be downloaded or read, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyTooling.Dependency.ReleaseDetailsWarning`.
		"""
		if index is not None:
			self._api =     index._api
			self._session = index._session
		else:
			self._api =     None
			self._session = None

		super().__init__(name, storage=index)
		LazyLoadableMixin.__init__(self, lazy)

		# if isinstance(url, str):
		# 	url = URL.Parse(url)
		# elif not isinstance(url, URL):
		# 	ex = TypeError("Parameter 'url' is not of type 'URL'.")
		# 	ex.add_note(f"Got type '{getFullyQualifiedName(url)}'.")
		# 	raise ex
		#
		# self._url = url
		# self._releases = {release.Version: release for release in sorted(releases, key=lambda r: r.Version)} if releases is not None else {}

	def __lazy_loader__(self, targetLevel: LazyLoaderState) -> None:
		"""
		Download the project's details and its releases' details, as far as the target state demands.

		A step reached already isn't repeated: a project with its list of releases asked for its releases' details
		doesn't download the list again.

		:param targetLevel:                    State the project needs to be loaded to.
		:raises UnhandledCriticalWarningError: If the target state is
		                                       :attr:`~pyTooling.Dependency.Python.LazyLoaderState.PostProcessed`, a
		                                       release's details can't be downloaded or read, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyTooling.Dependency.ReleaseDetailsWarning`.
		"""
		if targetLevel >= LazyLoaderState.PartiallyLoaded and self.__lazy_state__ < LazyLoaderState.PartiallyLoaded:
			self.DownloadDetails()

		if targetLevel >= LazyLoaderState.PostProcessed:
			self.DownloadReleaseDetails()

	@readonly
	def PackageIndex(self) -> PythonPackageIndex:
		"""
		Read-only property to access the package index this project was read from (:attr:`_storage`).

		:returns: The package index this project belongs to.
		"""
		return self._storage

	@lazy(LazyLoaderState.PartiallyLoaded)
	@readonly
	def URL(self) -> URL:
		"""
		Read-only property to access the project's URL in the package index (:attr:`_url`).

		:returns: URL of the project.
		"""
		return self._url

	@lazy(LazyLoaderState.PartiallyLoaded)
	@readonly
	def Releases(self) -> dict[Union[PythonVersion, YearReleaseVersion], Release]:
		"""
		Read-only property to access all known releases of this project (:attr:`_versions`).

		:returns: Dictionary of versions and their releases.
		"""
		return self._versions

	@lazy(LazyLoaderState.PartiallyLoaded)
	@readonly
	def ReleaseCount(self) -> int:
		"""
		Read-only property to return the number of known releases.

		:returns: Number of releases.
		"""
		return len(self._versions)

	@lazy(LazyLoaderState.PartiallyLoaded)
	@readonly
	def LatestRelease(self) -> Release:
		"""
		Read-only property to return the most recent release of this project.

		:returns: The latest release.
		"""
		return firstValue(self._versions)

	def _GetPyPIEndpoint(self) -> str:
		"""
		Return the API endpoint describing this project.

		:returns: The endpoint's path, relative to the index's API URL.
		"""
		return f"{self._name.lower()}/json"

	def DownloadDetails(self) -> None:
		"""
		Download this project's details and its list of releases from the package index.

		A release whose version the parser doesn't support is skipped and reported as a
		:exc:`~pyTooling.Dependency.UnsupportedVersionWarning`, see :meth:`UpdateDetailsFromPyPIJSON`. If this project is
		loaded already, the releases fetch their details right away, which reports the warnings of
		:meth:`Release.UpdateDetailsFromPyPIJSON`.

		:raises NoSessionAvailableError:       If the project wasn't created by a package index, so it has no session. |br|
		                                       A session is opened by the package index and handed to the objects it
		                                       creates.
		:raises ProjectNotFoundError:          If the index doesn't know this project.
		:raises PackageIndexError:             If the index responds with another HTTP error status.
		:raises UnhandledCriticalWarningError: If a release's version isn't supported and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the warning.
		"""
		if self._session is None:
			ex = NoSessionAvailableError(
				f"No session available to download details of package '{self._name}'.",
				projectName=self._name
			)
			ex.add_note("A session is opened by the package index and handed to the objects it creates.")
			raise ex

		response = self._session.get(url=f"{self._api}{self._GetPyPIEndpoint()}")
		try:
			response.raise_for_status()
		except HTTPError as cause:
			if cause.response is not None and cause.response.status_code == 404:
				raise ProjectNotFoundError(f"Package '{self._name}' not found.", projectName=self._name) from cause

			raise PackageIndexError(
				f"Package index responded {response.status_code} {response.reason} for package '{self._name}'.",
				projectName=self._name
			) from cause

		self.UpdateDetailsFromPyPIJSON(response.json())

	def UpdateDetailsFromPyPIJSON(self, json) -> None:
		"""
		Fill this project from the JSON document the package index returned.

		Releases without a distribution are skipped. A release named by a year and a letter, like pytz' ``2004b`` or
		``2004b.2``, is a :class:`~pyTooling.Versioning.YearReleaseVersion` in letter form; every other release is a
		:class:`~pyTooling.Versioning.PythonVersion`. A release whose version the parser doesn't support is skipped,
		rather than failing the whole project, and reported as a :exc:`~pyTooling.Dependency.UnsupportedVersionWarning`
		to a :class:`~pyTooling.Warning.WarningCollector`. It's a critical warning: without a collector,
		:exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised. If this project is loaded already, the releases
		fetch their details right away, which reports the warnings of :meth:`Release.UpdateDetailsFromPyPIJSON`.

		:param json:                           The parsed JSON document describing this project.
		:raises UnhandledCriticalWarningError: If a release's version isn't supported and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the warning.
		"""
		infoNode = json["info"]
		releasesNode = json["releases"]

		# Update project/package URL
		self._url = URL.Parse(infoNode["project_url"])

		# Convert key to Version number, skip empty releases
		convertedReleasesNode = {}
		for k, v in releasesNode.items():
			if len(v) == 0:
				continue

			try:
				if self._YEAR_LETTER_RELEASE.fullmatch(k) is not None:
					version = YearReleaseVersion.Parse(k, letter=True)
				else:
					version = PythonVersion.Parse(k)

				convertedReleasesNode[version] = v
			except ValueError as ex:
				WarningCollector.Raise(
					UnsupportedVersionWarning(
						f"Skipping release '{k}' of package '{self._name}': version format isn't supported.",
						projectName=self._name,
						version=k
					),
					ex
				)

		for version, releaseNode in sorted(convertedReleasesNode.items(), key=lambda t: t[0]):
			if Parts.Postfix in version._parts:
				pass

			files = [Distribution(file["filename"], file["url"], datetime.fromisoformat(file["upload_time_iso_8601"]), ) for
							 file in releaseNode]
			lazy = LazyLoaderState.PartiallyLoaded if LazyLoaderState.PartiallyLoaded <= self.__lazy_state__ <= LazyLoaderState.FullyLoaded else LazyLoaderState.Initialized
			Release(
				version,
				files[0]._uploadTime,
				files,
				project=self,
				lazy=lazy
			)

		self.SortVersions()
		self.__lazy_state__ = LazyLoaderState.FullyLoaded

	def DownloadReleaseDetails(self) -> None:
		"""
		Download the details of every release of this project, in parallel.

		The requests run in one :mod:`asyncio` event loop over a shared session, because a project can easily have
		hundreds of releases.

		The event loop runs in the calling thread, so the warnings of :meth:`Release.UpdateDetailsFromPyPIJSON` reach the
		caller's :class:`~pyTooling.Warning.WarningCollector`. A release whose details can't be downloaded or read is
		dropped and reported as a critical :exc:`~pyTooling.Dependency.ReleaseDetailsWarning`. An exception raised while
		reading a release's details doesn't propagate: the release is dropped and the exception becomes the cause of its
		:exc:`~pyTooling.Dependency.ReleaseDetailsWarning`. That's also the case for an
		:exc:`~pyTooling.Warning.EscalatedWarningError` from a collector's handler.

		Without a collector, the first :exc:`~pyTooling.Dependency.ReleaseDetailsWarning` raises
		:exc:`~pyTooling.Warning.UnhandledCriticalWarningError`, after every download finished. No release is dropped
		then.

		:raises UnhandledCriticalWarningError: If a release's details can't be downloaded or read, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyTooling.Dependency.ReleaseDetailsWarning`.
		"""
		async def ParallelDownloadReleaseDetails():
			"""
			Nested coroutine downloading the details of every release over one shared session.
			"""
			async def routine(session, release: Release):
				"""
				Nested coroutine downloading the details of a single release.

				:param session:                        The HTTP session shared by all requests of this download.
				:param release:                        The release to download the details for.
				"""
				if Parts.Postfix in release._version._parts:
					pass

				async with session.get(release._GetPyPIEndpoint()) as response:
					json = await response.json()
					response.raise_for_status()

					release.UpdateDetailsFromPyPIJSON(json)

			async with ClientSession(base_url=str(self._api), headers={"accept": "application/json"}) as session:
				tasks = []
				for release in self._versions.values():  # type: Release
					tasks.append(routine(session, release))

				results = await asyncio_gather(*tasks, return_exceptions=True)
				delList = []
				for release, result in zip(self.Releases.values(), results):
					if isinstance(result, Exception):
						delList.append((release, result))

				for release, ex in delList:
					WarningCollector.Raise(
						ReleaseDetailsWarning(
							f"Dropping release '{release.Version}' of package '{release.Project._name}': details couldn't be "
							"downloaded.",
							projectName=release.Project._name,
							version=release.Version
						),
						ex
					)
					del self.Releases[release.Version]

		asyncio_run(ParallelDownloadReleaseDetails())
		self.__lazy_state__ = LazyLoaderState.PostProcessed

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of this project.

		:returns: The project's name and its latest release's version.
		"""
		return f"Project: {self._name} latest: {self.LatestRelease._version}"

	def __str__(self) -> str:
		"""
		Return a string representation of this project.

		:returns: The project's name.
		"""
		return f"{self._name}"


@export
class PythonPackageIndex(PackageStorage):
	"""
	A Python package index like PyPI, addressed through its JSON API.

	It is the entry point of the dependency graph: projects are looked up here, and every request to the index reuses
	the same HTTP session.
	"""
	_url:              _URL                #: URL of the package index's website.
	_api:              _URL                #: URL of the package index's API.
	_session:          Session             #: HTTP session reused for every request to this index.
	_licenseOverrides: _LicenseOverrides   #: Licenses stated by hand, for what this index can't answer for.
	_projectCache:     dict[str, Project]  #: Projects looked up on this index, by canonical name.
	_unknownProjects:  set[str]            #: Canonical names of the projects this index doesn't know.

	def __init__(
		self,
		name: str,
		url: Union[str, URL],
		api: Union[str, URL],
		graph: PackageDependencyGraph,
		licenseOverrides: Nullable[LicenseOverrides] = None
	) -> None:
		"""
		Initialize a package index and open the HTTP session used for every request to it.

		:param name:             Name of the package index.
		:param url:              URL of the index's website, as a string or a parsed URL.
		:param api:              URL of the index's JSON API, as a string or a parsed URL.
		:param graph:            Dependency graph this index belongs to.
		:param licenseOverrides: Optional, licenses stated by hand; an empty set of overrides if not given.
		:raises TypeError:       If parameter 'url' is neither a string nor a :class:`~pyTooling.URI.URL`.
		:raises TypeError:       If parameter 'api' is neither a string nor a :class:`~pyTooling.URI.URL`.
		"""
		super().__init__(name, graph)

		self._licenseOverrides = licenseOverrides if licenseOverrides is not None else LicenseOverrides()
		self._projectCache =     {}
		self._unknownProjects =  set()

		if isinstance(url, str):
			url = URL.Parse(url)
		elif not isinstance(url, URL):
			ex = TypeError("Parameter 'url' is not of type 'URL'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(url)}'.")
			raise ex

		self._url = url

		if isinstance(api, str):
			api = URL.Parse(api)
		elif not isinstance(api, URL):
			ex = TypeError("Parameter 'api' is not of type 'URL'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(api)}'.")
			raise ex

		self._api = api

		self._session = Session()
		self._session.headers["accept"] = "application/json"

		# A package index is a third party reached over the Internet, and a documentation build that resolves a
		# hundred packages will meet a reset connection or a rate-limit eventually.
		adapter = HTTPAdapter(max_retries=Retry(
			total=RETRY_ATTEMPTS,
			backoff_factor=RETRY_BACKOFF,
			status_forcelist=RETRY_STATUS_CODES,
		))
		self._session.mount("https://", adapter)
		self._session.mount("http://", adapter)

	@readonly
	def URL(self) -> URL:
		"""
		Read-only property to access the package index' base URL (:attr:`_url`).

		:returns: Base URL of the package index.
		"""
		return self._url

	@readonly
	def LicenseOverrides(self) -> LicenseOverrides:
		"""
		Read-only property to access the licenses stated by hand for this index (:attr:`_licenseOverrides`).

		:returns: The index's license overrides.
		"""
		return self._licenseOverrides

	@readonly
	def API(self) -> URL:
		"""
		Read-only property to access the package index' API URL (:attr:`_api`).

		:returns: API URL of the package index.
		"""
		return self._api

	@readonly
	def Projects(self) -> dict[str, Project]:
		"""
		Read-only property to access all projects known to this package index (:attr:`_packages`).

		:returns: Dictionary of project names and projects.
		"""
		return self._packages

	@readonly
	def ProjectCount(self) -> int:
		"""
		Read-only property to return the number of known projects.

		:returns: Number of projects.
		"""
		return len(self._packages)

	@readonly
	def UnknownProjects(self) -> tuple[str, ...]:
		"""
		Read-only property to return the canonical names of the projects this index answered ``404 Not Found`` for.

		:meth:`DownloadProject` doesn't ask the index for them again.

		:returns: A tuple containing the canonical project names, in no particular order.
		"""
		return tuple(self._unknownProjects)

	def _GetPyPIEndpoint(self, projectName: str) -> str:
		"""
		Return the API endpoint describing a project.

		:param projectName: Name of the project on the package index.
		:returns:           The endpoint's URL.
		"""
		return f"{self._api}{projectName.lower()}/json"

	def DownloadProject(self, projectName: str, lazy: LazyLoaderState = LazyLoaderState.PartiallyLoaded) -> Project:
		"""
		Look up a project on this package index.

		The index downloads a project once: a later call, also with another spelling of the name (``Sphinx_RTD_Theme``
		and ``sphinx-rtd-theme``), returns the same project, loaded further if ``lazy`` asks for more than it has. A
		project the index answers ``404 Not Found`` for is remembered (:attr:`UnknownProjects`) and raises again
		without a request.

		Loading the project's details skips a release whose version the parser doesn't support and reports it as a
		:exc:`~pyTooling.Dependency.UnsupportedVersionWarning`, see :meth:`Project.UpdateDetailsFromPyPIJSON`. If
		``lazy`` asks for :attr:`~pyTooling.Dependency.Python.LazyLoaderState.PostProcessed`, the details of every
		release are fetched right away, which reports the warnings of :meth:`Project.DownloadReleaseDetails`.

		:param projectName:                    Name of the project on the package index.
		:param lazy:                           Optional, state the project should be loaded to immediately.
		:returns:                              The project, loaded as far as ``lazy`` demands.
		:raises UnhandledCriticalWarningError: If ``lazy`` asks for the project's details, a release's version isn't
		                                       supported and no :class:`~pyTooling.Warning.WarningCollector` collects
		                                       the warning.
		:raises ProjectNotFoundError:          If the index doesn't know the project - also when it answered so before,
		                                       without asking it again.
		:raises UnhandledCriticalWarningError: If ``lazy`` asks for
		                                       :attr:`~pyTooling.Dependency.Python.LazyLoaderState.PostProcessed`, a
		                                       release's details can't be downloaded or read, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyTooling.Dependency.ReleaseDetailsWarning`.
		"""
		key = canonicalize_name(projectName)
		if key in self._unknownProjects:
			ex = ProjectNotFoundError(f"Package '{projectName}' not found.", projectName=projectName)
			ex.add_note("The package index answered '404 Not Found' for it before; it isn't asked again.")
			raise ex

		if (project := self._projectCache.get(key, None)) is None:
			try:
				project = Project(projectName, "", index=self, lazy=lazy)
			except ProjectNotFoundError:
				# the project registered itself in the index before its download failed
				self._packages.pop(projectName, None)
				self._unknownProjects.add(key)
				raise

			self._projectCache[key] = project
		else:
			try:
				with project.__lazy_lock__:
					if project.__lazy_state__ < lazy:
						project.__lazy_loader__(lazy)
			except ProjectNotFoundError:
				self._ForgetProject(project)
				raise

		return project

	def _ForgetProject(self, project: Project) -> None:
		"""
		Remove a project the index answered ``404 Not Found`` for, and remember its name as unknown.

		:param project: The project, which registered itself in this index before its download failed.
		"""
		key = canonicalize_name(project._name)
		self._packages.pop(project._name, None)
		self._projectCache.pop(key, None)
		self._unknownProjects.add(key)

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of this package index.

		:returns: The index's name.
		"""
		return f"{self._name}"

	def __str__(self) -> str:
		"""
		Return a string representation of this package index.

		:returns: The index's name.
		"""
		return f"{self._name}"


@export
class PythonPackageDependencyGraph(PackageDependencyGraph):
	"""
	A dependency graph of Python packages, whose vertices are projects and whose edges are requirements.
	"""

	def __init__(self, name: str) -> None:
		"""
		Initialize an empty dependency graph of Python packages.

		:param name: Name of the dependency graph.
		"""
		super().__init__(name)
