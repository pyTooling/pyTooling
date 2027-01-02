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

.. hint::

   See :ref:`high-level help <DEPENDENCIES>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Dependency.Python`
      |rarr| The implementation for Python packages on a package index.
   :mod:`pyTooling.Versioning`
      |rarr| The version numbers a requirement is resolved against.
   :mod:`pyTooling.Graph`
      |rarr| The graph a dependency graph converts to (:meth:`~pyTooling.Dependency.PackageDependencyGraph.ToGraph`).
"""
from __future__                      import annotations

from datetime                        import datetime
from pathlib                         import Path
from typing                          import TYPE_CHECKING, Optional as Nullable, Iterable, Self, Iterator

from pyTooling.Decorators            import export, readonly
from pyTooling.MetaClasses           import ExtendedType
from pyTooling.Exceptions            import AlreadyInHierarchyError, CycleError, ToolingException
from pyTooling.Common                import getFullyQualifiedName, firstKey, firstValue
from pyTooling.URI                   import URL
from pyTooling.Graph                 import Graph, Vertex
from pyTooling.Licensing             import LicenseExpression, BaseLicense, UnknownLicense
from pyTooling.Versioning            import SemanticVersion, Version
from pyTooling.Warning               import CriticalWarning, Warning

if TYPE_CHECKING:  # pragma: no cover
	from packaging.requirements        import Requirement
	from pyTooling.Dependency.Resolver import ResolvedRequirement


_LicenseExpression = LicenseExpression
"""
Alias of :class:`~pyTooling.Licensing.LicenseExpression` for annotations in a class with a property named
``LicenseExpression``, which the class body binds.
"""

_URL = URL
"""
Alias of :class:`~pyTooling.URI.URL` for annotations in a class with a property named ``URL``, which the class body
binds.
"""


@export
class DependencyError(ToolingException):
	"""Base-exception of all exceptions raised by :mod:`pyTooling.Dependency`."""


@export
class NoSessionAvailableError(DependencyError):
	"""
	The operation needs a session to the package index, but no session was opened.

	A session is created by the package index and handed to the objects it creates.
	"""

	_projectName: str                        #: Name of the project that was to be requested.
	_version:     Nullable[SemanticVersion]  #: Version of the release that was to be requested.

	def __init__(
		self,
		message: str,
		/, *,
		projectName: str,
		version: Nullable[SemanticVersion] = None
	) -> None:
		"""
		Initializes the exception with the project and, for a release, the version that was to be requested.

		:param message:     The exception's message.
		:param projectName: The name of the project that was to be requested.
		:param version:     Optional, the version of the release that was to be requested; ``None`` for the project itself.
		"""
		super().__init__(message)
		self._projectName = projectName
		self._version =     version

	@readonly
	def ProjectName(self) -> str:
		"""
		Read-only property to access the name of the project that was to be requested (:attr:`_projectName`).

		:returns: The project's name.
		"""
		return self._projectName

	@readonly
	def Version(self) -> Nullable[SemanticVersion]:
		"""
		Read-only property to access the version of the release that was to be requested (:attr:`_version`).

		:returns: The release's version, or ``None`` if it wasn't recorded.
		"""
		return self._version


@export
class RequirementsFileNotFoundError(DependencyError, FileNotFoundError):
	"""
	A requirements file doesn't exist, or a ``-r`` line references one that doesn't.

	It is a :exc:`FileNotFoundError` as well (and so an :exc:`OSError`), because the file doesn't exist; catching
	:exc:`~pyTooling.Dependency.DependencyError` still catches it.
	"""

	_filePath: Path  #: Path of the requirements file that doesn't exist.

	def __init__(self, message: str, /, *, filePath: Path) -> None:
		"""
		Initializes the exception with the path of the requirements file that doesn't exist.

		:param message:  The exception's message.
		:param filePath: The path of the requirements file that doesn't exist.
		"""
		super().__init__(message)
		self._filePath = filePath

	@readonly
	def FilePath(self) -> Path:
		"""
		Read-only property to access the path of the requirements file that doesn't exist (:attr:`_filePath`).

		:returns: The path.
		"""
		return self._filePath


@export
class CircularRequirementsFileError(DependencyError, CycleError):
	"""
	A ``-r`` line references a requirements file that is already being read further up the include chain.

	A cycle isn't read once and ignored: a file including itself is a statement nobody wrote on purpose, and reading
	it silently would hide it. The exception names the chain, so the ``-r`` line to delete is in the message. A file
	two files reference, without one being read inside the other, is no cycle.
	"""

	_filePath:     Path  #: Path of the requirements file that is already being read.
	_referencedIn: Path  #: Path of the file whose ``-r`` line references it again.
	_lineNumber:   int   #: Number of that ``-r`` line.

	def __init__(
		self,
		message: str,
		/, *,
		filePath: Path,
		referencedIn: Path,
		lineNumber: int
	) -> None:
		"""
		Initializes the exception with the file read again and the ``-r`` line referencing it.

		:param message:      The exception's message.
		:param filePath:     The path of the requirements file that is already being read.
		:param referencedIn: The path of the file whose ``-r`` line references it again.
		:param lineNumber:   The number of that ``-r`` line.
		"""
		super().__init__(message)
		self._filePath =     filePath
		self._referencedIn = referencedIn
		self._lineNumber =   lineNumber

	@readonly
	def FilePath(self) -> Path:
		"""
		Read-only property to access the path of the requirements file that is already being read (:attr:`_filePath`).

		:returns: The path.
		"""
		return self._filePath

	@readonly
	def ReferencedIn(self) -> Path:
		"""
		Read-only property to access the path of the file whose ``-r`` line references it again (:attr:`_referencedIn`).

		:returns: The path.
		"""
		return self._referencedIn

	@readonly
	def LineNumber(self) -> int:
		"""
		Read-only property to access the number of that ``-r`` line (:attr:`_lineNumber`).

		:returns: The line number.
		"""
		return self._lineNumber


@export
class AlreadyInRequirementsTreeError(DependencyError, AlreadyInHierarchyError):
	"""A requirements file is given as an entry to another one, but a third file references it already."""


@export
class PyProjectFileNotFoundError(DependencyError, FileNotFoundError):
	"""
	A ``pyproject.toml`` file doesn't exist.

	It is a :exc:`FileNotFoundError` as well (and so an :exc:`OSError`), because the file doesn't exist; catching
	:exc:`~pyTooling.Dependency.DependencyError` still catches it.
	"""

	_filePath: Path  #: Path of the ``pyproject.toml`` file that doesn't exist.

	def __init__(self, message: str, /, *, filePath: Path) -> None:
		"""
		Initializes the exception with the path of the ``pyproject.toml`` file that doesn't exist.

		:param message:  The exception's message.
		:param filePath: The path of the ``pyproject.toml`` file that doesn't exist.
		"""
		super().__init__(message)
		self._filePath = filePath

	@readonly
	def FilePath(self) -> Path:
		"""
		Read-only property to access the path of the ``pyproject.toml`` file that doesn't exist (:attr:`_filePath`).

		:returns: The path.
		"""
		return self._filePath


@export
class PyProjectFileError(DependencyError):
	"""
	A ``pyproject.toml`` file isn't valid TOML, or its ``[build-system]`` table isn't structured as :pep:`518` specifies.

	Invalid TOML is caused by the :exc:`tomllib.TOMLDecodeError`.
	"""

	_filePath: Path  #: Path of the ``pyproject.toml`` file that can't be read.

	def __init__(self, message: str, /, *, filePath: Path) -> None:
		"""
		Initializes the exception with the path of the ``pyproject.toml`` file that can't be read.

		:param message:  The exception's message.
		:param filePath: The path of the ``pyproject.toml`` file that can't be read.
		"""
		super().__init__(message)
		self._filePath = filePath

	@readonly
	def FilePath(self) -> Path:
		"""
		Read-only property to access the path of the ``pyproject.toml`` file that can't be read (:attr:`_filePath`).

		:returns: The path.
		"""
		return self._filePath


@export
class ProjectNotFoundError(DependencyError, LookupError):
	"""
	The package index doesn't know a project of that name.

	It is a :exc:`LookupError` as well, because the project is looked up by name; catching
	:exc:`~pyTooling.Dependency.DependencyError` still catches it.
	"""

	_projectName: str  #: Name of the project the package index doesn't know.

	def __init__(self, message: str, /, *, projectName: str) -> None:
		"""
		Initializes the exception with the name of the project that wasn't found.

		:param message:     The exception's message.
		:param projectName: The name of the project the package index doesn't know.
		"""
		super().__init__(message)
		self._projectName = projectName

	@readonly
	def ProjectName(self) -> str:
		"""
		Read-only property to access the name of the project that wasn't found (:attr:`_projectName`).

		:returns: The project's name.
		"""
		return self._projectName


@export
class ReleaseNotFoundError(DependencyError, LookupError):
	"""
	The project exists in the package index, but not in the requested version.

	It is a :exc:`LookupError` as well, because the release is looked up by version; catching
	:exc:`~pyTooling.Dependency.DependencyError` still catches it.
	"""

	_projectName: str                        #: Name of the project the release was requested of.
	_version:     Nullable[SemanticVersion]  #: Version of the release the package index doesn't know.

	def __init__(
		self,
		message:     str,
		/,
		*,
		projectName: str,
		version:     Nullable[SemanticVersion] = None
	) -> None:
		"""
		Initializes the exception with the project and the version of the release that wasn't found.

		:param message:     The exception's message.
		:param projectName: The name of the project the release was requested of.
		:param version:     Optional, the version of the release the package index doesn't know.
		"""
		super().__init__(message)
		self._projectName = projectName
		self._version =     version

	@readonly
	def ProjectName(self) -> str:
		"""
		Read-only property to access the name of the project the release was requested of (:attr:`_projectName`).

		:returns: The project's name.
		"""
		return self._projectName

	@readonly
	def Version(self) -> Nullable[SemanticVersion]:
		"""
		Read-only property to access the version of the release that wasn't found (:attr:`_version`).

		:returns: The release's version, or ``None`` if it wasn't recorded.
		"""
		return self._version


@export
class PackageIndexError(DependencyError):
	"""The package index responded with an HTTP error status other than ``404 Not Found``."""

	_projectName: str                        #: Name of the project requested from the package index.
	_version:     Nullable[SemanticVersion]  #: Version of the release requested, or ``None`` for the project itself.

	def __init__(
		self,
		message:     str,
		/,
		*,
		projectName: str,
		version:     Nullable[SemanticVersion] = None
	) -> None:
		"""
		Initializes the exception with the project and, for a release, the version requested from the package index.

		:param message:     The exception's message.
		:param projectName: The name of the project requested from the package index.
		:param version:     Optional, the version of the release requested; ``None`` for the project itself.
		"""
		super().__init__(message)
		self._projectName = projectName
		self._version =     version

	@readonly
	def ProjectName(self) -> str:
		"""
		Read-only property to access the name of the project requested from the package index (:attr:`_projectName`).

		:returns: The project's name.
		"""
		return self._projectName

	@readonly
	def Version(self) -> Nullable[SemanticVersion]:
		"""
		Read-only property to access the version of the release requested (:attr:`_version`).

		:returns: The release's version, or ``None`` for a request of the project itself or if it wasn't recorded.
		"""
		return self._version


@export
class ExtraNotFoundError(DependencyError, LookupError):
	"""
	A release doesn't declare the extra whose requirements were asked for.

	It is a :exc:`LookupError` as well, because the extra is looked up by name; catching
	:exc:`~pyTooling.Dependency.DependencyError` still catches it.
	"""

	_projectName: str              #: Name of the project the release belongs to.
	_version:     SemanticVersion  #: Version of the release.
	_extra:       str              #: Name of the extra the release doesn't declare.

	def __init__(
		self,
		message: str,
		/, *,
		projectName: str,
		version: SemanticVersion,
		extra: str
	) -> None:
		"""
		Initializes the exception with the release and the extra it doesn't declare.

		:param message:     The exception's message.
		:param projectName: The name of the project the release belongs to.
		:param version:     The version of the release.
		:param extra:       The name of the extra the release doesn't declare.
		"""
		super().__init__(message)
		self._projectName = projectName
		self._version =     version
		self._extra =       extra

	@readonly
	def ProjectName(self) -> str:
		"""
		Read-only property to access the name of the project the release belongs to (:attr:`_projectName`).

		:returns: The project's name.
		"""
		return self._projectName

	@readonly
	def Version(self) -> SemanticVersion:
		"""
		Read-only property to access the version of the release (:attr:`_version`).

		:returns: The release's version.
		"""
		return self._version

	@readonly
	def Extra(self) -> str:
		"""
		Read-only property to access the name of the extra the release doesn't declare (:attr:`_extra`).

		:returns: The extra's name.
		"""
		return self._extra


@export
class BrokenRequirementWarning(CriticalWarning):
	"""
	Base-class of the warnings about a stated requirement that can't be used as stated.

	A line of a requirements file or a build requirement of a ``pyproject.toml`` file can't be parsed, or a requirement
	names an extra the selected release doesn't declare. The requirement is left out, so a dependency the caller relies
	on is missing. Catch this class to handle both; each derived class carries what it is about.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""


@export
class UnparsableRequirementWarning(BrokenRequirementWarning):
	"""
	A line of a requirements file can't be parsed as a requirement, so it's left out of the file.

	The same holds for an element of a ``pyproject.toml`` file's ``[build-system]`` ``requires`` key, which has no line
	number.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_line:       str            #: The line's text.
	_filePath:   Path           #: Path of the requirements file.
	_lineNumber: Nullable[int]  #: Number of the line in the requirements file; ``None`` for a ``pyproject.toml`` file.

	def __init__(
		self,
		message: str,
		/, *,
		line: str,
		filePath: Path,
		lineNumber: Nullable[int]
	) -> None:
		"""
		Initializes the warning with the line that can't be parsed and where it is.

		:param message:    The warning's message.
		:param line:       The line's text, or the element of a ``pyproject.toml`` file's ``requires`` key.
		:param filePath:   The path of the requirements file or the ``pyproject.toml`` file.
		:param lineNumber: The number of the line in the requirements file, or ``None`` for a ``pyproject.toml`` file.
		"""
		super().__init__(message)
		self._line =       line
		self._filePath =   filePath
		self._lineNumber = lineNumber

	@readonly
	def Line(self) -> str:
		"""
		Read-only property to access the line's text (:attr:`_line`).

		:returns: The line.
		"""
		return self._line

	@readonly
	def FilePath(self) -> Path:
		"""
		Read-only property to access the path of the requirements file (:attr:`_filePath`).

		:returns: The file's path.
		"""
		return self._filePath

	@readonly
	def LineNumber(self) -> Nullable[int]:
		"""
		Read-only property to access the number of the line in the requirements file (:attr:`_lineNumber`).

		:returns: The line number, or ``None`` for a ``pyproject.toml`` file.
		"""
		return self._lineNumber


@export
class UndeclaredExtraWarning(BrokenRequirementWarning):
	"""
	A requirement names an extra (``pyTooling[terminal]``) the selected release doesn't declare.

	The extra isn't followed; the release's other requirements are.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_requirement: ResolvedRequirement  #: The requirement naming the extra.
	_extra:       str                  #: The extra's name, as the requirement states it.
	_release:     PackageVersion       #: The release selected for the requirement.

	def __init__(
		self,
		message: str,
		/, *,
		requirement: ResolvedRequirement,
		extra: str,
		release: PackageVersion
	) -> None:
		"""
		Initializes the warning with the requirement, the extra it names and the release not declaring it.

		:param message:     The warning's message.
		:param requirement: The requirement naming the extra.
		:param extra:       The extra's name, as the requirement states it.
		:param release:     The release selected for the requirement.
		"""
		super().__init__(message)
		self._requirement = requirement
		self._extra =       extra
		self._release =     release

	@readonly
	def Requirement(self) -> ResolvedRequirement:
		"""
		Read-only property to access the requirement naming the extra (:attr:`_requirement`).

		:returns: The resolved requirement.
		"""
		return self._requirement

	@readonly
	def Extra(self) -> str:
		"""
		Read-only property to access the extra's name, as the requirement states it (:attr:`_extra`).

		:returns: The extra's name.
		"""
		return self._extra

	@readonly
	def Release(self) -> PackageVersion:
		"""
		Read-only property to access the release selected for the requirement (:attr:`_release`).

		:returns: The release.
		"""
		return self._release


@export
class UndeclaredExtraMarkerWarning(Warning):
	"""
	Requirements of a release have a marker naming an extra the release doesn't declare.

	Such a requirement can't be assigned to an extra, so it's not reachable through
	:attr:`Release.Requirements <pyTooling.Dependency.Python.Release.Requirements>`. It's a defect of the release's
	metadata, not a dependency missing from the result: pip doesn't install such a requirement either, as it installs
	the requirements of the extras a release declares only.

	.. attention::

	   It's a non-critical warning: without a :class:`~pyTooling.Warning.WarningCollector` up the call-hierarchy, it's
	   dropped silently.
	"""

	_release:      PackageVersion           #: The release stating the requirements.
	_requirements: tuple[Requirement, ...]  #: The requirements whose marker names an undeclared extra.

	def __init__(
		self,
		message: str,
		/, *,
		release: PackageVersion,
		requirements: Iterable[Requirement]
	) -> None:
		"""
		Initializes the warning with the release and the requirements it can't assign to an extra.

		:param message:      The warning's message.
		:param release:      The release stating the requirements.
		:param requirements: The requirements whose marker names an undeclared extra.
		"""
		super().__init__(message)
		self._release =      release
		self._requirements = tuple(requirements)

	@readonly
	def Release(self) -> PackageVersion:
		"""
		Read-only property to access the release stating the requirements (:attr:`_release`).

		:returns: The release.
		"""
		return self._release

	@readonly
	def Requirements(self) -> tuple[Requirement, ...]:
		"""
		Read-only property to access the requirements whose marker names an undeclared extra (:attr:`_requirements`).

		:returns: A tuple containing the requirements whose marker names an undeclared extra.
		"""
		return self._requirements


@export
class UnknownLicenseWarning(Warning):
	"""
	A package version's license couldn't be resolved from what its package index publishes.

	The published expression is kept in :attr:`~PackageVersion.LicenseExpression` either way, so the warning names
	what would have to be stated by hand.

	.. attention::

	   It's a non-critical warning: without a :class:`~pyTooling.Warning.WarningCollector` up the call-hierarchy, it's
	   dropped silently.
	"""

	_projectName: str              #: Name of the release's project.
	_version:     SemanticVersion  #: Version of the release.

	def __init__(
		self,
		message: str,
		/, *,
		projectName: str,
		version: SemanticVersion
	) -> None:
		"""
		Initializes the warning with the release whose license couldn't be resolved.

		:param message:     The warning's message.
		:param projectName: The name of the release's project.
		:param version:     The version of the release.
		"""
		super().__init__(message)
		self._projectName = projectName
		self._version =     version

	@readonly
	def ProjectName(self) -> str:
		"""
		Read-only property to access the name of the release's project (:attr:`_projectName`).

		:returns: The project's name.
		"""
		return self._projectName

	@readonly
	def Version(self) -> SemanticVersion:
		"""
		Read-only property to access the version of the release (:attr:`_version`).

		:returns: The release's version.
		"""
		return self._version


@export
class UnparsableURLWarning(Warning):
	"""
	A URL a package version's package index publishes isn't a URL, therefore the package version lacks that URL.

	.. attention::

	   It's a non-critical warning: without a :class:`~pyTooling.Warning.WarningCollector` up the call-hierarchy, it's
	   dropped silently.
	"""

	_projectName: str              #: Name of the release's project.
	_version:     SemanticVersion  #: Version of the release.

	def __init__(
		self,
		message: str,
		/, *,
		projectName: str,
		version: SemanticVersion
	) -> None:
		"""
		Initializes the warning with the release whose URL isn't a URL.

		:param message:     The warning's message.
		:param projectName: The name of the release's project.
		:param version:     The version of the release.
		"""
		super().__init__(message)
		self._projectName = projectName
		self._version =     version

	@readonly
	def ProjectName(self) -> str:
		"""
		Read-only property to access the name of the release's project (:attr:`_projectName`).

		:returns: The project's name.
		"""
		return self._projectName

	@readonly
	def Version(self) -> SemanticVersion:
		"""
		Read-only property to access the version of the release (:attr:`_version`).

		:returns: The release's version.
		"""
		return self._version


@export
class PackageOverridesFetchWarning(Warning):
	"""
	Fetching the shared package overrides failed, therefore the copy shipped with pyTooling was read instead.

	The shipped copy states the shared overrides as of the installed pyTooling release, so the overrides are complete
	for that release. A package the copy doesn't answer for is reported where its license is resolved, as an
	:class:`UnknownLicenseWarning`. The exception raised by fetching or reading the shared file is the warning's cause.

	.. attention::

	   It's a non-critical warning: without a :class:`~pyTooling.Warning.WarningCollector` up the call-hierarchy, it's
	   dropped silently.
	"""

	_url: _URL  #: URL the shared overrides were fetched from.

	def __init__(
		self,
		message: str,
		/, *,
		url: URL
	) -> None:
		"""
		Initializes the warning with the URL the shared overrides were fetched from.

		:param message: The warning's message.
		:param url:     The URL the shared overrides were fetched from.
		"""
		super().__init__(message)
		self._url = url

	@readonly
	def URL(self) -> URL:
		"""
		Read-only property to access the URL the shared overrides were fetched from (:attr:`_url`).

		:returns: The shared overrides' URL.
		"""
		return self._url


@export
class ReleaseDetailsWarning(CriticalWarning):
	"""
	Downloading the details of a release failed, therefore the release was dropped from the project.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_projectName: str              #: Name of the release's project.
	_version:     SemanticVersion  #: Version of the release.

	def __init__(
		self,
		message: str,
		/, *,
		projectName: str,
		version: SemanticVersion
	) -> None:
		"""
		Initializes the warning with the release that was dropped.

		:param message:     The warning's message.
		:param projectName: The name of the release's project.
		:param version:     The version of the release.
		"""
		super().__init__(message)
		self._projectName = projectName
		self._version =     version

	@readonly
	def ProjectName(self) -> str:
		"""
		Read-only property to access the name of the release's project (:attr:`_projectName`).

		:returns: The project's name.
		"""
		return self._projectName

	@readonly
	def Version(self) -> SemanticVersion:
		"""
		Read-only property to access the version of the release (:attr:`_version`).

		:returns: The release's version.
		"""
		return self._version


@export
class UnresolvedRequirementWarning(Warning):
	"""
	A requirement couldn't be resolved: the package index doesn't know its project, no release matches it, or the index
	can't describe the release selected for it.

	The requirement stays in the resolution, with the reason as its status.

	.. attention::

	   It's a non-critical warning: without a :class:`~pyTooling.Warning.WarningCollector` up the call-hierarchy, it's
	   dropped silently.
	"""

	_projectName: str                        #: Name of the required project.
	_version:     Nullable[SemanticVersion]  #: Version of the selected release, or ``None`` if none was selected.

	def __init__(
		self,
		message: str,
		/, *,
		projectName: str,
		version: Nullable[SemanticVersion] = None
	) -> None:
		"""
		Initializes the warning with the required project and, if one was selected, the release.

		:param message:     The warning's message.
		:param projectName: The name of the required project.
		:param version:     Optional, the version of the selected release; ``None`` if none was selected.
		"""
		super().__init__(message)
		self._projectName = projectName
		self._version =     version

	@readonly
	def ProjectName(self) -> str:
		"""
		Read-only property to access the name of the required project (:attr:`_projectName`).

		:returns: The project's name.
		"""
		return self._projectName

	@readonly
	def Version(self) -> Nullable[SemanticVersion]:
		"""
		Read-only property to access the version of the release selected for the requirement (:attr:`_version`).

		:returns: The release's version, or ``None`` if none was selected or if it wasn't recorded.
		"""
		return self._version


@export
class PackageIndexFailureWarning(CriticalWarning):
	"""
	The package index failed to answer for a project or a release: it responded with a server error (``5xx``), or the
	request failed on the network.

	The requirement stays in the resolution, with the status
	:attr:`~pyTooling.Dependency.Resolver.ResolutionStatus.IndexFailure`. The exception raised by the request is the
	warning's cause.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_projectName: str                        #: Name of the project requested.
	_version:     Nullable[SemanticVersion]  #: Version of the release requested, or ``None`` for the project itself.
	_statusCode:  Nullable[int]              #: HTTP status code of the response, or ``None`` for a network failure.

	def __init__(
		self,
		message: str,
		/, *,
		projectName: str,
		version: Nullable[SemanticVersion] = None,
		statusCode: Nullable[int]
	) -> None:
		"""
		Initializes the warning with the project and, for a release, the version requested, and the response's status.

		:param message:     The warning's message.
		:param projectName: The name of the project requested.
		:param version:     Optional, the version of the release requested; ``None`` for the project itself.
		:param statusCode:  The HTTP status code of the response; ``None`` for a network failure.
		"""
		super().__init__(message)
		self._projectName = projectName
		self._version =     version
		self._statusCode =  statusCode

	@readonly
	def ProjectName(self) -> str:
		"""
		Read-only property to access the name of the project requested (:attr:`_projectName`).

		:returns: The project's name.
		"""
		return self._projectName

	@readonly
	def Version(self) -> Nullable[SemanticVersion]:
		"""
		Read-only property to access the version of the release requested (:attr:`_version`).

		:returns: The release's version, or ``None`` for a request of the project itself or if it wasn't recorded.
		"""
		return self._version

	@readonly
	def StatusCode(self) -> Nullable[int]:
		"""
		Read-only property to access the HTTP status code of the response (:attr:`_statusCode`).

		:returns: The status code, or ``None`` for a network failure.
		"""
		return self._statusCode


@export
class ResolutionTimeoutWarning(CriticalWarning):
	"""
	The current :class:`~pyTooling.Timeout.Timeout` expired while a resolver resolved requirements.

	The requirements it didn't get to stay in the resolution, with the status
	:attr:`~pyTooling.Dependency.Resolver.ResolutionStatus.TimeoutExpired`; the resolution returned is partial.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_seconds:      float            #: The configured timeout in seconds.
	_projectNames: tuple[str, ...]  #: Names of the projects whose requirements weren't resolved.

	def __init__(
		self,
		message: str,
		/, *,
		seconds: float,
		projectNames: Iterable[str]
	) -> None:
		"""
		Initializes the warning with the configured timeout and the projects whose requirements weren't resolved.

		:param message:      The warning's message.
		:param seconds:      The configured timeout in seconds.
		:param projectNames: The names of the projects whose requirements weren't resolved.
		"""
		super().__init__(message)
		self._seconds =      seconds
		self._projectNames = tuple(projectNames)

	@readonly
	def Seconds(self) -> float:
		"""
		Read-only property to access the configured timeout in seconds (:attr:`_seconds`).

		:returns: The timeout in seconds.
		"""
		return self._seconds

	@readonly
	def ProjectNames(self) -> tuple[str, ...]:
		"""
		Read-only property to access the names of the projects whose requirements weren't resolved (:attr:`_projectNames`).

		:returns: A tuple containing the project names.
		"""
		return self._projectNames


@export
class UnsupportedVersionWarning(CriticalWarning):
	"""
	A release's version number has a format the version parser doesn't support, therefore the release was skipped.

	A package index lists every release a project ever published, also those numbered before :pep:`440`, e.g.
	``2.0b1pre``. A skipped release is missing from the project, so the warning names it. A release named by a year
	and a letter, like pytz' ``2004d``, isn't skipped: it's a :class:`~pyTooling.Versioning.YearReleaseVersion` in
	letter form.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_projectName: str  #: Name of the project the skipped release belongs to.
	_version:     str  #: Version number of the skipped release, as published by the package index.

	def __init__(self, message: str, /, *, projectName: str, version: str) -> None:
		"""
		Initializes the warning with the project and the version number that can't be parsed.

		:param message:     The warning's message.
		:param projectName: Name of the project the skipped release belongs to.
		:param version:     Version number of the skipped release, as published by the package index.
		"""
		super().__init__(message)
		self._projectName = projectName
		self._version =     version

	@readonly
	def ProjectName(self) -> str:
		"""
		Read-only property to access the name of the project the skipped release belongs to (:attr:`_projectName`).

		:returns: The project's name.
		"""
		return self._projectName

	@readonly
	def Version(self) -> str:
		"""
		Read-only property to access the version number of the skipped release (:attr:`_version`).

		:returns: The version number as published by the package index.
		"""
		return self._version


@export
class PackageVersion(metaclass=ExtendedType, slots=True):
	"""
	The package's version of a :class:`Package`.

	A :class:`Package` has multiple available versions. A version can have multiple dependencies to
	versions of other packages.
	"""

	_package:                 _Package                                               #: Reference to the corresponding package
	_version:                 SemanticVersion                                        #: :class:`SemanticVersion` of this version.
	_releasedAt:              Nullable[datetime]                                     #: Time this package version was released.
	_licenseExpression:       _LicenseExpression                                     #: What was published about the license.
	_licenseURL:              Nullable[URL]                                          #: URL of the license's text, if known.
	_licenseJustification:    Nullable[str]                                          #: Why the license is stated by hand.
	_finding:                 Nullable[str]                                          #: Caveat on the license, if stated.
	_repositoryURL:           Nullable[URL]                                          #: URL of the source repository, if known.
	_repositoryJustification: Nullable[str]                                          #: Why the repository is stated by hand.
	_documentationURL:        Nullable[URL]                                          #: URL of the documentation, if known.
	_issueTrackerURL:         Nullable[URL]                                          #: URL of the issue tracker, if known.
	_projectURL:              Nullable[URL]                                          #: URL of the project's homepage.
	_changelogURL:            Nullable[URL]                                          #: URL of the changelog, if known.
	_dependsOn:               dict[_Package, dict[SemanticVersion, PackageVersion]]  #: Versioned dependencies to other packages.

	def __init__(self, version: SemanticVersion, package: Package, releasedAt: Nullable[datetime] = None) -> None:
		"""
		Initializes a package version.

		:param version:           Version of this package, e.g. a :class:`~pyTooling.Versioning.SemanticVersion`.
		:param package:           Package this version is associated to.
		:param releasedAt:        Optional, release date and time.
		:raises TypeError:        When parameter 'version' is not of type :class:`~pyTooling.Versioning.Version`.
		:raises TypeError:        When parameter 'package' is not of type :class:`Package`.
		:raises TypeError:        When parameter 'releasedAt' is not of type :class:`~datetime.datetime`.
		:raises ToolingException: When version already exists for the associated package.
		"""
		if not isinstance(version, Version):
			ex = TypeError("Parameter 'version' is not of type 'Version'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(version)}'.")
			raise ex
		elif version in package._versions:
			raise ToolingException(f"Version '{version}' is already registered in package '{package._name}'.")

		self._version = version
		package._versions[version] = self

		if not isinstance(package, Package):
			ex = TypeError("Parameter 'package' is not of type 'Package'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(package)}'.")
			raise ex

		self._package = package

		if releasedAt is not None and not isinstance(releasedAt, datetime):
			ex = TypeError("Parameter 'releasedAt' is not of type 'datetime'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(releasedAt)}'.")
			raise ex

		self._releasedAt =              releasedAt
		self._licenseExpression =       UnknownLicense()
		self._licenseURL =              None
		self._licenseJustification =    None
		self._finding =                 None
		self._repositoryURL =           None
		self._repositoryJustification = None
		self._documentationURL =        None
		self._issueTrackerURL =         None
		self._projectURL =              None
		self._changelogURL =            None
		self._dependsOn =               {}

	@readonly
	def Package(self) -> Package:
		"""
		Read-only property to access the associated package.

		:returns: Associated package.
		"""
		return self._package

	@readonly
	def Version(self) -> SemanticVersion:
		"""
		Read-only property to access the semantic version of a package.

		:returns: Semantic version of a package.
		"""
		return self._version

	@readonly
	def ReleasedAt(self) -> Nullable[datetime]:
		"""
		Read-only property to access the release date and time.

		:returns: Optional release date and time.
		"""
		return self._releasedAt

	@readonly
	def Licenses(self) -> tuple[BaseLicense, ...]:
		"""
		Read-only property to return the licenses named by :attr:`LicenseExpression`.

		**Every** license the version is published under, whether or not SPDX knows it: an
		:class:`~pyTooling.Licensing.SPDXLicense` for one on the SPDX License List, a
		:class:`~pyTooling.Licensing.LicenseReference` for a ``LicenseRef-<id>`` that isn't. Both are a
		:class:`~pyTooling.Licensing.BaseLicense` and both answer
		:attr:`~pyTooling.Licensing.BaseLicense.Identifier`, so a report doesn't have to branch:

		.. code-block:: python

		   [term.Identifier for term in version.Licenses]   # ['MIT', 'LicenseRef-Proprietary']

		A :class:`~pyTooling.Licensing.License` object exists only for the first kind, and
		:attr:`~pyTooling.Licensing.SPDXLicense.License` is where it is reached.

		``NOASSERTION`` and ``NONE`` are reported here too, as an
		:class:`~pyTooling.Licensing.UnknownLicense` - the index *stated* something, and dropping it would leave this
		indistinguishable from a version whose license didn't resolve at all. Test for that class where the
		difference matters; it's also returned, if nothing resolved. :attr:`LicenseExpression` is never ``None``.

		This flattens the expression: ``Apache-2.0 AND MIT`` and ``Apache-2.0 OR BSD-2-Clause`` both give two
		licenses, although one requires both and the other offers a choice. Ask :attr:`LicenseExpression` when that
		difference matters. A license exception is not a license and is not returned.

		:returns: A tuple containing the licenses this version is published under; an
		          :class:`~pyTooling.Licensing.UnknownLicense`, if nothing resolved.
		"""
		return tuple(
			node
			for node in self._licenseExpression.IterateExpression()
			if isinstance(node, BaseLicense)
		)

	@readonly
	def LicenseExpression(self) -> LicenseExpression:
		"""
		Read-only property to access the license expression (:attr:`_licenseExpression`).

		The expression keeps what :attr:`Licenses` flattens away - which licenses are required together and which are
		a choice.

		**It is never** ``None``. A version whose license didn't resolve carries an
		:class:`~pyTooling.Licensing.UnknownLicense`, which is SPDX's own way of saying so, and that node keeps what
		was published. Test for that class rather than for ``None``.

		:returns: The license expression.
		"""
		return self._licenseExpression

	@readonly
	def PublishedLicense(self) -> str:
		"""
		Read-only property to access the license as it was published.

		This is the expression's :attr:`~pyTooling.Licensing.LicenseExpression.OriginalText`, which is the **only**
		place the published text is kept - a parsed expression records what
		:meth:`~pyTooling.Licensing.LicenseExpression.Parse` read, and a node built because nothing parsed records
		what was stated anyway. :meth:`~pyTooling.Licensing.LicenseExpression.__str__` is not a substitute - it
		re-renders canonically, so ``Apache-2.0 or MIT`` comes back as ``Apache-2.0 OR MIT``.

		:returns: The license as published, or an empty string if nothing was published.
		"""
		return self._licenseExpression.OriginalText

	@readonly
	def LicenseURL(self) -> Nullable[URL]:
		"""
		Read-only property to access the URL of this version's license text (:attr:`_licenseURL`).

		A package index has no field for it, so this is only known where it was stated by hand.

		:returns: URL of the license's text, or ``None`` if unknown.
		"""
		return self._licenseURL

	@readonly
	def LicenseJustification(self) -> Nullable[str]:
		"""
		Read-only property to access why this version's license is stated by hand (:attr:`_licenseJustification`).

		A justification is stated beside a license statement by hand: what the package index publishes, and what the
		project's license text says. A package index has no field for it.

		:returns: The justification, or ``None`` if the license isn't stated by hand, or no justification was stated.
		"""
		return self._licenseJustification

	@readonly
	def Finding(self) -> Nullable[str]:
		"""
		Read-only property to access the caveat on this version's license (:attr:`_finding`).

		A finding is stated beside a license statement by hand, when the statement is right as far as it goes, but the
		project's license text deviates from what it names. A package index has no field for it.

		:returns: The finding, or ``None`` if none was stated.
		"""
		return self._finding

	@readonly
	def RepositoryURL(self) -> Nullable[URL]:
		"""
		Read-only property to access the URL of the source repository (:attr:`_repositoryURL`).

		This is where the sources live, which is not where the package is *published* - a package index has its own
		page per package.

		A package index publishes these per release, and they move - a project migrating to another forge has one
		URL before the migration and another after it.

		:returns: URL of the source repository, or ``None`` if this release didn't name one.
		"""
		return self._repositoryURL

	@readonly
	def RepositoryJustification(self) -> Nullable[str]:
		"""
		Read-only property to access why the source repository is stated by hand (:attr:`_repositoryJustification`).

		A justification is stated beside a repository statement by hand: what the package index publishes, and where
		the sources really are. A package index has no field for it.

		:returns: The justification, or ``None`` if the repository isn't stated by hand, or no justification was stated.
		"""
		return self._repositoryJustification

	@readonly
	def DocumentationURL(self) -> Nullable[URL]:
		"""
		Read-only property to access the URL of the documentation (:attr:`_documentationURL`).

		A package index publishes these per release, and they move - a project migrating to another forge has one
		URL before the migration and another after it.

		:returns: URL of the documentation, or ``None`` if this release didn't name one.
		"""
		return self._documentationURL

	@readonly
	def IssueTrackerURL(self) -> Nullable[URL]:
		"""
		Read-only property to access the URL of the issue tracker (:attr:`_issueTrackerURL`).

		A package index publishes these per release, and they move - a project migrating to another forge has one
		URL before the migration and another after it.

		:returns: URL of the issue tracker, or ``None`` if this release didn't name one.
		"""
		return self._issueTrackerURL

	@readonly
	def ProjectURL(self) -> Nullable[URL]:
		"""
		Read-only property to access the URL of the project's homepage (:attr:`_projectURL`).

		A package index publishes these per release, and they move - a project migrating to another forge has one
		URL before the migration and another after it.

		:returns: URL of the project's homepage, or ``None`` if this release didn't name one.
		"""
		return self._projectURL

	@readonly
	def ChangelogURL(self) -> Nullable[URL]:
		"""
		Read-only property to access the URL of the changelog (:attr:`_changelogURL`).

		A package index publishes these per release, and they move - a project migrating to another forge has one
		URL before the migration and another after it.

		:returns: URL of the changelog, or ``None`` if this release didn't name one.
		"""
		return self._changelogURL

	@readonly
	def DependsOn(self) -> dict[Package, dict[SemanticVersion, PackageVersion]]:
		"""
		Read-only property to access the dictionary of dictionaries referencing dependencies.

		The outer dictionary key groups dependencies by :class:`Package`. |br|
		The inner dictionary key accesses dependencies by :class:`~pyTooling.Versioning.SemanticVersion`.

		:returns: Dictionary of dependencies.
		"""
		return self._dependsOn

	def AddDependencyToPackageVersion(self, packageVersion: PackageVersion) -> None:
		"""
		Add a dependency from current package version to another package version.

		:param packageVersion: Dependency to be added.
		"""
		if (package := packageVersion._package) in self._dependsOn:
			pack = self._dependsOn[package]
			if (version := packageVersion._version) in pack:
				pass
			else:
				pack[version] = packageVersion
		else:
			self._dependsOn[package] = {packageVersion._version: packageVersion}

	def AddDependencyToPackageVersions(self, packageVersions: Iterable[PackageVersion]) -> None:
		"""
		Add multiple dependencies from current package version to a list of other package versions.

		:param packageVersions: Dependencies to be added.
		"""
		# TODO: check for iterable

		for packageVersion in packageVersions:
			if (package := packageVersion._package) in self._dependsOn:
				pack = self._dependsOn[package]
				if (version := packageVersion._version) in pack:
					pass
				else:
					pack[version] = packageVersion
			else:
				self._dependsOn[package] = {packageVersion._version: packageVersion}

	def AddDependencyTo(
		self,
		package: str | Package,
		version: str | SemanticVersion | Iterable[str | SemanticVersion]
	) -> None:
		"""
		Add a dependency from current package version to another package version.

		:param package:    :class:`Package` object or name of the package.
		:param version:    :class:`~pyTooling.Versioning.SemanticVersion` object or version string or an iterable thereof.
		:raises TypeError: If parameter 'package' is not of type :class:`Package`.
		"""
		if isinstance(package, str):
			package = self._package._storage._packages[package]
		elif not isinstance(package, Package):
			ex = TypeError("Parameter 'package' is not of type 'str' nor 'Package'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(package)}'.")
			raise ex

		if isinstance(version, str):
			version = SemanticVersion.Parse(version)
		elif isinstance(version, Iterable):
			for v in version:
				if isinstance(v, str):
					v = SemanticVersion.Parse(v)
				elif not isinstance(v, SemanticVersion):
					ex = TypeError("Parameter 'version' contains an element, which is not of type 'str' nor 'SemanticVersion'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(v)}'.")
					raise ex#

				packageVersion = package._versions[v]
				self.AddDependencyToPackageVersion(packageVersion)

			return
		elif not isinstance(version, SemanticVersion):
			ex = TypeError("Parameter 'version' is not of type 'str' nor 'SemanticVersion'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(version)}'.")
			raise ex

		packageVersion = package._versions[version]
		self.AddDependencyToPackageVersion(packageVersion)

	def SortDependencies(self) -> Self:
		"""
		Sort versions of a package and dependencies by version, thus dependency resolution can work on pre-sorted lists and
		dictionaries.

		:returns: The instance itself (for method-chaining).
		"""
		for package, versions in self._dependsOn.items():
			self._dependsOn[package] = {version: versions[version] for version in sorted(versions.keys(), reverse=True)}
		return self

	def SolveLatest(self) -> Iterable[PackageVersion]:
		"""
		Solve the dependency problem, while using preferably latest versions.

		.. todo::

			 Describe algorithm.

		:returns:                 A list of package versions fulfilling the constraints of the dependency problem.
		:raises ToolingException: When there is no valid solution to the problem.
		"""
		solution: dict[Package, PackageVersion] = {self._package: self}

		def _recursion(currentSolution: dict[Package, PackageVersion]) -> bool:
			"""
			Nested function for recursion.

			It adds the latest matching version of every package the current solution requires, and recurses until no
			package is missing.

			:param currentSolution: The packages selected so far, by package.
			:returns:               ``True``, if the solution is complete and consistent.
			"""
			# 1. Identify all required packages based on current selection
			requiredPackages: set[Package] = set()
			for packageVersion in currentSolution.values():
				requiredPackages.update(packageVersion.DependsOn.keys())

			# 2. Identify which required packages are missing from the solution
			missingPackages = requiredPackages - currentSolution.keys()

			# Base Case: If no packages are missing, the graph is complete and valid
			if len(missingPackages) == 0:
				return True

			# 3. Pick the next package to resolve
			# (Heuristic: we just pick the first one, but could be optimized)
			targetPackage = next(iter(missingPackages))

			# 4. Determine valid candidates
			# The candidate version must satisfy the constraints of all parents currently in the solution
			allowedVersions: Nullable[set[SemanticVersion]] = None

			for parentPackageVersion in currentSolution.values():
				if targetPackage in parentPackageVersion.DependsOn:
					# Get the set of versions allowed by this specific parent
					# (Keys of the inner dict are SemanticVersion objects)
					parentConstraints = set(parentPackageVersion.DependsOn[targetPackage].keys())

					if allowedVersions is None:
						allowedVersions = parentConstraints
					else:
						# Intersect with existing constraints (must satisfy everyone)
						allowedVersions &= parentConstraints

			# If the intersection is empty, no version satisfies all parents -> backtrack
			if not allowedVersions:
				return False

			# 5. Try candidates (sorted descending to prioritize latest)
			# We convert the set to a list and sort it reverse
			for version_key in sorted(list(allowedVersions), reverse=True):
				candidate = targetPackage.Versions[version_key]

				# 6. Check compatibility (reverse dependencies)
				# Does the candidate depend on anything we have already selected?
				# If so, does the candidate accept the version we already picked?
				isCompatible = True
				for existingPackage, existingPackageVersion in currentSolution.items():
					if existingPackage in candidate.DependsOn:
						# If candidate relies on 'existingPackage', check if 'existingPackageVersion' is in the allowed list
						if existingPackageVersion._version not in candidate.DependsOn[existingPackage]:
							isCompatible = False
							break

				if isCompatible:
					# Tentatively add to solution
					currentSolution[targetPackage] = candidate

					# Recurse
					if _recursion(currentSolution):
						return True

					# If recursion failed, remove (backtrack) and try next version
					del currentSolution[targetPackage]

			# If we run out of versions for this package, this path is dead
			return False

		# Run the solver
		if _recursion(solution):
			return list(solution.values())
		else:
			raise ToolingException(f"Could not resolve dependencies for '{self}'.")

	def __len__(self) -> int:
		"""
		Returns the number of dependencies.

		:returns: Number of dependencies.
		"""
		return len(self._dependsOn)

	def __str__(self) -> str:
		"""
		Return a string representation of this package version.

		:returns: The package's name and version.
		"""
		return f"{self._package._name} - {self._version}"


@export
class Package(metaclass=ExtendedType, slots=True):
	"""
	The package, which exists in multiple versions (:class:`PackageVersion`).
	"""
	_storage:       PackageStorage                         #: Reference to the package's storage.
	_name:          str                                    #: Name of the package.
	_versions:      dict[SemanticVersion, PackageVersion]  #: A dictionary of available versions for this package.

	def __init__(self, name: str, *, storage: PackageStorage) -> None:
		"""
		Initializes a package.

		:param name:       Name of the package.
		:param storage:    The package's storage.
		:raises TypeError: If a parameter is not of the expected type.
		"""
		if not isinstance(name, str):
			ex = TypeError("Parameter 'name' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
			raise ex

		self._name = name

		if not isinstance(storage, PackageStorage):
			ex = TypeError("Parameter 'storage' is not of type 'PackageStorage'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(storage)}'.")
			raise ex

		self._storage =           storage
		storage._packages[name] = self

		self._versions =          {}

	@readonly
	def Storage(self) -> PackageStorage:
		"""
		Read-only property to access the package's storage.

		:returns: Package storage.
		"""
		return self._storage

	@readonly
	def Name(self) -> str:
		"""
		Read-only property to access the package name.

		:returns: Name of the package.
		"""
		return self._name

	@readonly
	def LatestVersion(self) -> Nullable[PackageVersion]:
		"""
		Read-only property to return the most recent version of this package.

		Versions are held newest-first once :meth:`SortVersions` has run, so this is the first of them.

		:returns: The latest version, or ``None`` if the package has no version yet.
		"""
		if len(self._versions) == 0:
			return None

		return firstValue(self._versions)

	@readonly
	def RepositoryURL(self) -> Nullable[URL]:
		"""
		Read-only property to return the URL of the source repository, as the latest version states it.

		The URL belongs to a :class:`PackageVersion` because it moves over a project's life; this mirror answers what
		is true *now*, which is what a reader of the package usually wants.

		:returns: URL of the source repository of :attr:`LatestVersion`, or ``None`` if unknown or if
		          the package has no version.
		"""
		if (latest := self.LatestVersion) is None:
			return None

		return latest.RepositoryURL

	@readonly
	def RepositoryJustification(self) -> Nullable[str]:
		"""
		Read-only property to return why the source repository is stated by hand, as the latest version states it.

		The justification belongs to the :attr:`RepositoryURL` this mirror answers with, the latest version's.

		:returns: The justification of :attr:`LatestVersion`'s repository, or ``None`` if the repository isn't stated by
		          hand, no justification was stated, or the package has no version.
		"""
		if (latest := self.LatestVersion) is None:
			return None

		return latest.RepositoryJustification

	@readonly
	def DocumentationURL(self) -> Nullable[URL]:
		"""
		Read-only property to return the URL of the documentation, as the latest version states it.

		The URL belongs to a :class:`PackageVersion` because it moves over a project's life; this mirror answers what
		is true *now*, which is what a reader of the package usually wants.

		:returns: URL of the documentation of :attr:`LatestVersion`, or ``None`` if unknown or the package has no version.
		"""
		if (latest := self.LatestVersion) is None:
			return None

		return latest.DocumentationURL

	@readonly
	def IssueTrackerURL(self) -> Nullable[URL]:
		"""
		Read-only property to return the URL of the issue tracker, as the latest version states it.

		The URL belongs to a :class:`PackageVersion` because it moves over a project's life; this mirror answers what
		is true *now*, which is what a reader of the package usually wants.

		:returns: URL of the issue tracker of :attr:`LatestVersion`, or ``None`` if unknown or the package has no version.
		"""
		if (latest := self.LatestVersion) is None:
			return None

		return latest.IssueTrackerURL

	@readonly
	def ProjectURL(self) -> Nullable[URL]:
		"""
		Read-only property to return the URL of the project's homepage, as the latest version states it.

		The URL belongs to a :class:`PackageVersion` because it moves over a project's life; this mirror answers what
		is true *now*, which is what a reader of the package usually wants.

		:returns: URL of the project's homepage of :attr:`LatestVersion`, or ``None`` if unknown or if
		          the package has no version.
		"""
		if (latest := self.LatestVersion) is None:
			return None

		return latest.ProjectURL

	@readonly
	def ChangelogURL(self) -> Nullable[URL]:
		"""
		Read-only property to return the URL of the changelog, as the latest version states it.

		The URL belongs to a :class:`PackageVersion` because it moves over a project's life; this mirror answers what
		is true *now*, which is what a reader of the package usually wants.

		:returns: URL of the changelog of :attr:`LatestVersion`, or ``None`` if unknown or the package has no version.
		"""
		if (latest := self.LatestVersion) is None:
			return None

		return latest.ChangelogURL

	@readonly
	def Versions(self) -> dict[SemanticVersion, PackageVersion]:
		"""
		Read-only property to access the dictionary of available versions.

		:returns: Available version dictionary.
		"""
		return self._versions

	@readonly
	def VersionCount(self) -> int:
		"""
		Read-only property to return the number of versions this package has.

		:returns: Number of versions.
		"""
		return len(self._versions)

	def SortVersions(self) -> None:
		"""
		Sort versions within this package in reverse order (latest first).
		"""
		self._versions = {k: self._versions[k].SortDependencies() for k in sorted(self._versions.keys(), reverse=True)}

	def __len__(self) -> int:
		"""
		Returns the number of available versions.

		:returns: Number of versions.
		"""
		return len(self._versions)

	def __iter__(self) -> Iterator[PackageVersion]:
		"""
		Iterate the versions of this package.

		:returns: An iterator over all versions of this package.
		"""
		return iter(self._versions.values())

	def __getitem__(self, version: str | SemanticVersion) -> PackageVersion:
		"""
		Access a package version in the package by version string or semantic version.

		:param version:    Version as string or instance.
		:returns:          The package version.
		:raises KeyError:  If version is not available for the package.
		:raises TypeError: If the given key is not of the expected type.
		"""
		if isinstance(version, str):
			version = SemanticVersion.Parse(version)
		elif not isinstance(version, SemanticVersion):
			ex = TypeError("Parameter 'version' is neither a 'str' nor of type 'SemanticVersion'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(version)}'.")
			raise ex

		return self._versions[version]

	def __str__(self) -> str:
		"""
		Return a string representation of this package.

		:returns: The package's name and latest version.
		"""
		if len(self._versions) == 0:
			return f"{self._name} (empty)"
		else:
			return f"{self._name} (latest: {firstKey(self._versions)})"


_Package = Package
"""
Alias of :class:`Package` for annotations in a class with a property named ``Package``, which the class body binds.
"""


@export
class PackageStorage(metaclass=ExtendedType, slots=True):
	"""
	A storage for packages.
	"""
	_graph:    PackageDependencyGraph  #: Reference to the overall dependency graph data structure.
	_name:     str                     #: Package dependency graph name
	_packages: dict[str, Package]      #: Dictionary of known packages.

	def __init__(self, name: str, graph: PackageDependencyGraph) -> None:
		"""
		Initializes the package storage.

		:param name:       Name of the package storage.
		:param graph:      PackageDependencyGraph instance (parent).
		:raises TypeError: If a parameter is not of the expected type.
		"""
		if not isinstance(name, str):
			ex = TypeError("Parameter 'name' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
			raise ex

		self._name = name

		if not isinstance(graph, PackageDependencyGraph):
			ex = TypeError("Parameter 'graph' is not of type 'PackageDependencyGraph'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(graph)}'.")
			raise ex

		self._graph = graph
		graph._storages[name] = self

		self._packages = {}

	@readonly
	def Graph(self) -> PackageDependencyGraph:
		"""
		Read-only property to access the package dependency graph.

		:returns: Package dependency graph.
		"""
		return self._graph

	@readonly
	def Name(self) -> str:
		"""
		Read-only property to access the package dependency graph's name.

		:returns: Name of the package dependency graph.
		"""
		return self._name

	@readonly
	def Packages(self) -> dict[str, Package]:
		"""
		Read-only property to access the dictionary of known packages.

		:returns: Known packages dictionary.
		"""
		return self._packages

	@readonly
	def PackageCount(self) -> int:
		"""
		Read-only property to return the number of packages in this storage.

		:returns: Number of packages.
		"""
		return len(self._packages)

	def CreatePackage(self, packageName: str) -> Package:
		"""
		Create a new package in the package dependency graph.

		:param packageName: Name of the new package.
		:returns:           New package's instance.
		"""
		return Package(packageName, storage=self)

	def CreatePackages(self, packageNames: Iterable[str]) -> Iterable[Package]:
		"""
		Create multiple new packages in the package dependency graph.

		:param packageNames: List of package names.
		:returns:            List of new package instances.
		"""
		return [Package(packageName, storage=self) for packageName in packageNames]

	def CreatePackageVersion(self, packageName: str, version: str) -> PackageVersion:
		"""
		Create a new package and a package version in the package dependency graph.

		:param packageName: Name of the new package.
		:param version:     Version string.
		:returns:           New package version instance.
		"""
		package = Package(packageName, storage=self)
		return PackageVersion(SemanticVersion.Parse(version), package)

	def CreatePackageVersions(self, packageName: str, versions: Iterable[str]) -> Iterable[PackageVersion]:
		"""
		Create a new package and multiple package versions in the package dependency graph.

		:param packageName: Name of the new package.
		:param versions:    List of version string.s
		:returns:           List of new package version instances.
		"""
		package = Package(packageName, storage=self)
		return [PackageVersion(SemanticVersion.Parse(version), package) for version in versions]

	def SortPackageVersions(self) -> None:
		"""
		Sort versions within all known packages in reverse order (latest first).
		"""
		for package in self._packages.values():
			package.SortVersions()

	def __len__(self) -> int:
		"""
		Returns the number of known packages.

		:returns: Number of packages.
		"""
		return len(self._packages)

	def __iter__(self) -> Iterator[Package]:
		"""
		Iterate the packages in this storage.

		:returns: An iterator over all packages in this storage.
		"""
		return iter(self._packages.values())

	def __getitem__(self, name: str) -> Package:
		"""
		Access a known package in the package dependency graph by package name.

		:param name:      Name of the package.
		:returns:         The package.
		:raises KeyError: If package is not known within the package dependency graph.
		"""
		return self._packages[name]

	def __str__(self) -> str:
		"""
		Return a string representation of this graph.

		:returns: The graph's name and number of known packages.
		"""
		if len(self._packages) == 0:
			return f"{self._name} (empty)"
		else:
			return f"{self._name} ({len(self._packages)})"


@export
class PackageDependencyGraph(metaclass=ExtendedType, slots=True):
	"""
	A package dependency graph collecting all known packages.
	"""
	_name:     str                        #: Package dependency graph name
	_storages: dict[str, PackageStorage]  #: Dictionary of known package storages.

	def __init__(self, name: str) -> None:
		"""
		Initializes the package dependency graph.

		:param name:       Name of the dependency graph.
		:raises TypeError: If a parameter is not of the expected type.
		"""
		if not isinstance(name, str):
			ex = TypeError("Parameter 'name' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
			raise ex

		self._name = name

		self._storages = {}

	@readonly
	def Name(self) -> str:
		"""
		Read-only property to access the package dependency graph's name.

		:returns: Name of the package dependency graph.
		"""
		return self._name

	@readonly
	def Storages(self) -> dict[str, PackageStorage]:
		"""
		Read-only property to access the dictionary of known package storages.

		:returns: Known package storage dictionary.
		"""
		return self._storages

	# def CreatePackage(self, packageName: str) -> Package:
	# 	"""
	# 	Create a new package in the package dependency graph.
	#
	# 	:param packageName: Name of the new package.
	# 	:returns:           New package's instance.
	# 	"""
	# 	return Package(packageName, storage=self)
	#
	# def CreatePackages(self, packageNames: Iterable[str]) -> Iterable[Package]:
	# 	"""
	# 	Create multiple new packages in the package dependency graph.
	#
	# 	:param packageNames: List of package names.
	# 	:returns:            List of new package instances.
	# 	"""
	# 	return [Package(packageName, storage=self) for packageName in packageNames]
	#
	# def CreatePackageVersion(self, packageName: str, version: str) -> PackageVersion:
	# 	"""
	# 	Create a new package and a package version in the package dependency graph.
	#
	# 	:param packageName: Name of the new package.
	# 	:param version:     Version string.
	# 	:returns:           New package version instance.
	# 	"""
	# 	package = Package(packageName, storage=self)
	# 	return PackageVersion(SemanticVersion.Parse(version), package)
	#
	# def CreatePackageVersions(self, packageName: str, versions: Iterable[str]) -> Iterable[PackageVersion]:
	# 	"""
	# 	Create a new package and multiple package versions in the package dependency graph.
	#
	# 	:param packageName: Name of the new package.
	# 	:param versions:    List of version string.s
	# 	:returns:           List of new package version instances.
	# 	"""
	# 	package = Package(packageName, storage=self)
	# 	return [PackageVersion(SemanticVersion.Parse(version), package) for version in versions]

	def SortPackageVersions(self) -> None:
		"""
		Sort versions within all known packages in reverse order (latest first).
		"""
		for storage in self._storages.values():
			storage.SortPackageVersions()

	def ToGraph(self) -> Graph:
		"""
		Convert the package dependency graph into a graph of package versions and their dependencies.

		Every package version of every storage becomes a :class:`~pyTooling.Graph.Vertex` of the graph, with the
		:class:`PackageVersion` as its :attr:`~pyTooling.Graph.Vertex.ID`, so
		:meth:`Graph.GetVertexByID <pyTooling.Graph.Graph.GetVertexByID>` finds a version's vertex. Its key-value pairs
		keep the version's typed objects:

		* ``license`` - the :class:`~pyTooling.Licensing.LicenseExpression`, an
		  :class:`~pyTooling.Licensing.UnknownLicense` if it's unknown;
		* ``releasedAt`` - the release time as :class:`~datetime.datetime`;
		* ``licenseJustification``, ``finding`` and ``repositoryJustification`` - why the license is stated by hand, a
		  caveat on the license, and why the repository is stated by hand, each a :class:`str`;
		* ``licenseURL``, ``repositoryURL``, ``documentationURL``, ``issueTrackerURL``, ``projectURL`` and
		  ``changelogURL`` - each a :class:`~pyTooling.URI.URL`.

		All but ``license`` are set only if the version knows them; for a Python package, after its details were loaded. The
		format is described in :ref:`DEPENDENCIES/Graph`.

		Every dependency becomes an :class:`~pyTooling.Graph.Edge` from the package version needing to the package
		version it needs, so an edge reads *needs*, and
		:meth:`Graph.IterateTopologically <pyTooling.Graph.BaseGraph.IterateTopologically>` yields the package versions
		dependencies first.

		:returns: The graph, named like the package dependency graph.
		"""
		graph = Graph(name=self._name)

		vertices: dict[PackageVersion, Vertex] = {}
		for storage in self._storages.values():
			for package in storage._packages.values():
				for packageVersion in package._versions.values():
					keyValuePairs = {
						"license": packageVersion._licenseExpression
					}
					if packageVersion._releasedAt is not None:
						keyValuePairs["releasedAt"] = packageVersion._releasedAt

					for key, text in (
						("licenseJustification",    packageVersion._licenseJustification),
						("finding",                 packageVersion._finding),
						("repositoryJustification", packageVersion._repositoryJustification)
					):
						if text is not None:
							keyValuePairs[key] = text

					for key, url in (
						("licenseURL",       packageVersion._licenseURL),
						("repositoryURL",    packageVersion._repositoryURL),
						("documentationURL", packageVersion._documentationURL),
						("issueTrackerURL",  packageVersion._issueTrackerURL),
						("projectURL",       packageVersion._projectURL),
						("changelogURL",     packageVersion._changelogURL)
					):
						if url is not None:
							keyValuePairs[key] = url

					vertices[packageVersion] = Vertex(vertexID=packageVersion, keyValuePairs=keyValuePairs, graph=graph)

		for packageVersion, vertex in vertices.items():
			for dependencies in packageVersion._dependsOn.values():
				for dependency in dependencies.values():
					vertex.EdgeToVertex(vertices[dependency])

		return graph

	def __len__(self) -> int:
		"""
		Returns the number of known packages.

		:returns: Number of packages.
		"""
		return len(self._storages)

	def __iter__(self) -> Iterator[PackageStorage]:
		"""
		Iterate the storages in this dependency graph.

		:returns: An iterator over all storages in this dependency graph.
		"""
		return iter(self._storages.values())

	def __getitem__(self, name: str) -> PackageStorage:
		"""
		Access a known package storage in the package dependency graph by storage name.

		:param name:      Name of the package storage.
		:returns:         The package storage.
		:raises KeyError: If package storage is not known within the package dependency graph.
		"""
		return self._storages[name]

	def __str__(self) -> str:
		"""
		Return a string representation of this graph.

		:returns: The graph's name and number of known packages.
		"""
		count = sum(len(storage) for storage in self._storages.values())
		if count == 0:
			return f"{self._name} (empty)"
		else:
			return f"{self._name} ({count})"
