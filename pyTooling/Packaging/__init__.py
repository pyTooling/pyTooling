# ==================================================================================================================== #
#             _____           _ _               ____            _               _                                      #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  |  _ \ __ _  ___| | ____ _  __ _(_)_ __   __ _                          #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` | | |_) / _` |/ __| |/ / _` |/ _` | | '_ \ / _` |                         #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |_|  __/ (_| | (__|   < (_| | (_| | | | | | (_| |                         #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)_|   \__,_|\___|_|\_\__,_|\__, |_|_| |_|\__, |                         #
# |_|    |___/                          |___/                             |___/         |___/                          #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2021-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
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
A set of helper functions to describe a Python package for setuptools.

.. hint::

   See :ref:`high-level help <PACKAGING>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Versioning`
      |rarr| The version numbers read from a package's dunder variables.
   :mod:`pyTooling.Licensing`
      |rarr| The license names translated for setuptools.
   :mod:`pyTooling.Testing`
      |rarr| Testing the console scripts a package installs.
"""
from ast                     import parse as ast_parse, get_docstring as ast_get_docstring, iter_child_nodes, Assign, \
                                    Constant, Name, List as ast_List
from os                      import scandir as os_scandir
from pathlib                 import Path
from re                      import compile as re_compile, split as re_split, sub as re_sub
from sys                     import version_info
from typing                  import Any, Iterable, Optional as Nullable, Sequence, Sized, Union

from pyTooling.Decorators    import export, readonly
from pyTooling.Documentation import splitDocString
from pyTooling.Exceptions    import ToolingException, MissingDependencyError
from pyTooling.MetaClasses   import ExtendedType
from pyTooling.Common        import __version__, getFullyQualifiedName, firstElement
from pyTooling.Licensing     import License, Apache_2_0_License
from pyTooling.Warning       import CriticalWarning, WarningCollector


__all__ = [
	"STATUS", "DEFAULT_LICENSE", "DEFAULT_PY_VERSIONS", "DEFAULT_CLASSIFIERS", "DEFAULT_README", "DEFAULT_REQUIREMENTS",
	"DEFAULT_DOCUMENTATION_REQUIREMENTS", "DEFAULT_TEST_REQUIREMENTS", "DEFAULT_PACKAGING_REQUIREMENTS",
	"DEFAULT_VERSION_FILE"
]


@export
class PackagingError(ToolingException):
	"""Base-exception of all exceptions raised by :mod:`pyTooling.Packaging`."""


@export
class DirectReferenceWarning(CriticalWarning):
	"""
	A requirement of an extra names its distribution by a URL, a direct reference (``name @ URL``).

	The Python Package Index rejects a package whose metadata contains a direct reference, therefore
	:func:`DescribePythonPackage` leaves such a requirement out of the extra.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_requirement: str             #: The requirement left out, as stated.
	_extra:       str             #: The extra the requirement was left out of.
	_filePath:    Nullable[Path]  #: The requirements file stating it; ``None`` for parameter 'additionalRequirements'.

	def __init__(
		self,
		message: str,
		/, *,
		requirement: str,
		extra: str,
		filePath: Nullable[Path]
	) -> None:
		"""
		Initializes the warning with the requirement left out, its extra and where it was stated.

		:param message:     The warning's message.
		:param requirement: The requirement left out, as stated.
		:param extra:       The extra the requirement was left out of.
		:param filePath:    The requirements file stating it; ``None`` for parameter 'additionalRequirements'.
		"""
		super().__init__(message)
		self._requirement = requirement
		self._extra =       extra
		self._filePath =    filePath

	@readonly
	def Requirement(self) -> str:
		"""
		Read-only property to access the requirement left out, as stated (:attr:`_requirement`).

		:returns: The requirement.
		"""
		return self._requirement

	@readonly
	def Extra(self) -> str:
		"""
		Read-only property to access the extra the requirement was left out of (:attr:`_extra`).

		:returns: The extra's name.
		"""
		return self._extra

	@readonly
	def FilePath(self) -> Nullable[Path]:
		"""
		Read-only property to access the requirements file stating the requirement (:attr:`_filePath`).

		:returns: The file's path, or ``None`` for a requirement from parameter 'additionalRequirements'.
		"""
		return self._filePath


@export
class Readme:
	"""Encapsulates the READMEs file content and MIME type."""

	_content:  str   #: Content of the README file
	_mimeType: str   #: MIME type of the README content

	def __init__(self, content: str, mimeType: str) -> None:
		"""
		Initializes a README file wrapper.

		:param content:  Raw content of the README file.
		:param mimeType: MIME type of the README file.
		"""
		self._content = content
		self._mimeType = mimeType

	@readonly
	def Content(self) -> str:
		"""
		Read-only property to access the README's content.

		:returns: Raw content of the README file.
		"""
		return self._content

	@readonly
	def MimeType(self) -> str:
		"""
		Read-only property to access the README's MIME type.

		:returns: The MIME type of the README file.
		"""
		return self._mimeType


@export
def loadReadmeFile(readmeFile: Path) -> Readme:
	"""
	Read the README file, so it can be used as long description for the package.

	Supported formats:

	  * Plain text (``*.txt``)
	  * Markdown (``*.md``)
	  * ReStructured Text (``*.rst``)

	:param readmeFile:         Path to the `README` file as an instance of :class:`Path`.
	:returns:                  The README file's content and MIME type, as an instance of :class:`Readme`.
	:raises TypeError:         If parameter 'readmeFile' is not of type :class:`~pathlib.Path`.
	:raises ValueError:        If README file has an unsupported format.
	:raises FileNotFoundError: If README file does not exist.
	"""
	if not isinstance(readmeFile, Path):
		ex = TypeError("Parameter 'readmeFile' is not of type 'Path'.")
		ex.add_note(f"Got type '{getFullyQualifiedName(readmeFile)}'.")
		raise ex

	if readmeFile.suffix == ".txt":
		mimeType = "text/plain"
	elif readmeFile.suffix == ".md":
		mimeType = "text/markdown"
	elif readmeFile.suffix == ".rst":
		mimeType = "text/x-rst"
	else:                                                               # pragma: no cover
		raise ValueError("Unsupported README format.")

	try:
		with readmeFile.open("r", encoding="utf-8") as file:
			return Readme(
				content=file.read(),
				mimeType=mimeType
			)
	except FileNotFoundError as ex:
		raise FileNotFoundError(f"README file '{readmeFile}' not found in '{Path.cwd()}'.") from ex


@export
def loadRequirementsFile(requirementsFile: Path, indent: int = 0, debug: bool = False) -> list[str]:
	"""
	Reads a `requirements.txt` file (recursively) and extracts all specified dependencies into an array.

	Special dependency entries like Git repository references are translates to match the syntax expected by setuptools.

	.. hint::

	   Duplicates should be removed by converting the result to a :class:`set` and back to a :class:`list`.

	   .. code-block:: Python

	      requirements = list(set(loadRequirementsFile(requirementsFile)))

	:param requirementsFile:   Path to the ``requirements.txt`` file as an instance of :class:`Path`.
	:param indent:             Optional, indentation level used for the debug output of nested requirements files.
	:param debug:              Optional, if ``True``, print found dependencies and recursion.
	:returns:                  A list of dependencies.
	:raises TypeError:         If parameter 'requirementsFile' is not of type :class:`~pathlib.Path`.
	:raises FileNotFoundError: If requirements file does not exist.
	"""
	if not isinstance(requirementsFile, Path):
		ex = TypeError(f"Parameter '{requirementsFile}' is not of type 'Path'.")
		ex.add_note(f"Got type '{getFullyQualifiedName(requirementsFile)}'.")
		raise ex

	def _loadRequirementsFile(requirementsFile: Path, indent: int) -> list[str]:
		"""
		Recursive variant of :func:`loadRequirementsFile`.

		:param requirementsFile:   Path to the requirements file to read.
		:param indent:             Indentation level used for the debug output of nested requirements files.
		:returns:                  List of requirements read from that file and every file it includes.
		:raises FileNotFoundError: If the requirements file doesn't exist.
		"""
		requirements = []
		try:
			with requirementsFile.open("r", encoding="utf-8") as file:
				if debug:
					print(f"[pyTooling.Packaging]{'  ' * indent} Extracting requirements from '{requirementsFile}'.")

				for line in file.readlines():
					# a comment starts a line or follows whitespace; a '#' inside a word is a URL's fragment ('URL#NAME')
					line = re_sub(r"(^|\s)#.*$", "", line).strip()
					if line == "":
						continue
					elif line.startswith("-r"):
						# Remove the first word/argument (-r)
						filename = line[2:].lstrip()
						requirements += _loadRequirementsFile(requirementsFile.parent / filename, indent + 1)
					elif line.startswith("https"):
						if debug:
							print(f"[pyTooling.Packaging]{'  ' * indent} Found URL '{line}'.")

						# Convert 'URL#NAME' to 'NAME @ URL'
						splitItems = line.split("#")
						requirements.append(f"{splitItems[1]} @ {splitItems[0]}")
					else:
						if debug:
							print(f"[pyTooling.Packaging]{'  ' * indent} - {line}")

						requirements.append(line)
		except FileNotFoundError as ex:
			raise FileNotFoundError(f"Requirements file '{requirementsFile}' not found in '{Path.cwd()}'.") from ex

		return requirements

	return _loadRequirementsFile(requirementsFile, 0)


@export
class VersionInformation(metaclass=ExtendedType, slots=True):
	"""Encapsulates version information extracted from a Python source file."""

	_author: str          #: Author name(s).
	_copyright: str       #: Copyright information.
	_email: str           #: Author's email address.
	_keywords: list[str]  #: Keywords.
	_license: str         #: License name.
	_description: str     #: Description of the package.
	_version: str         #: Version number.

	def __init__(
		self,
		author: str,
		email: str,
		copyright: str,
		license: str,
		version: str,
		description: str,
		keywords: Iterable[str]
	) -> None:
		"""
		Initializes a Python package (version) information instance.

		:param author:      Author of the Python package.
		:param email:       The author's email address
		:param copyright:   The copyright notice of the Package.
		:param license:     The Python package's license.
		:param version:     The Python package's version.
		:param description: The Python package's short description.
		:param keywords:    The Python package's list of keywords.
		"""
		self._author =      author
		self._email =       email
		self._copyright =   copyright
		self._license =     license
		self._version =     version
		self._description = description
		self._keywords =    list(keywords)

	@readonly
	def Author(self) -> str:
		"""
		Read-only property to access the name(s) of the package author(s) (:attr:`_author`).

		:returns: Name(s) of the package author(s).
		"""
		return self._author

	@readonly
	def Copyright(self) -> str:
		"""
		Read-only property to access the package's copyright information (:attr:`_copyright`).

		:returns: Copyright information.
		"""
		return self._copyright

	@readonly
	def Description(self) -> str:
		"""
		Read-only property to access the package description (:attr:`_description`).

		:returns: Package description text.
		"""
		return self._description

	@readonly
	def Email(self) -> str:
		"""
		Read-only property to access the author's email address (:attr:`_email`).

		:returns: Email address of the author.
		"""
		return self._email

	@readonly
	def Keywords(self) -> list[str]:
		"""
		Read-only property to access the package's keywords (:attr:`_keywords`).

		:returns: List of keywords.
		"""
		return self._keywords

	@readonly
	def License(self) -> str:
		"""
		Read-only property to access the package's license (:attr:`_license`).

		:returns: License name.
		"""
		return self._license

	@readonly
	def Version(self) -> str:
		"""
		Read-only property to access the package's version number (:attr:`_version`).

		:returns: Version number.
		"""
		return self._version

	def __str__(self) -> str:
		"""
		Return a string representation of this version information.

		:returns: The version number.
		"""
		return f"{self._version}"


def _extractDescription(docString: Nullable[str]) -> str:
	"""
	Read a package's short description from the first paragraph of its module doc-string.

	A package's short description **is** the summary of its module doc-string - the first paragraph - so the two are
	one text in two places, and :func:`~pyTooling.Documentation.splitDocString` reads it.

	It is folded into a single line, because a short description is one line of plain text while a doc-string is
	wrapped to the source file's line length. Strong emphasis around the whole paragraph is removed for the same
	reason: ``**An abstract VHDL language model.**`` is markup for the rendered documentation, and nothing renders it
	where a short description is displayed.

	:param docString:           The module's doc-string, or ``None`` if it has none.
	:returns:                   The description as a single line, or an empty string if there is no doc-string.
	:raises DocumentationError: If the first paragraph is too long to be a description.

	.. seealso::

	   :func:`~pyTooling.Documentation.splitDocString`
	      |rarr| Reads the first paragraph, and rejects one that is too long to be a summary.
	"""
	description, _ = splitDocString(docString)
	description = " ".join(description.split())

	if description.startswith("**") and description.endswith("**") and "**" not in description[2:-2]:
		description = description[2:-2]

	return description


@export
def extractVersionInformation(sourceFile: Path) -> VersionInformation:
	"""
	Extract double underscored variables from a Python source file, so these can be used for single-sourcing information.

	Supported variables:

	* ``__author__``
	* ``__copyright__``
	* ``__email__``
	* ``__keywords__``
	* ``__license__``
	* ``__version__``

	The package's short description is not a dunder variable - it is the first paragraph of the source file's module
	doc-string, which is where a package already describes itself.

	:param sourceFile:        Path to a Python source file as an instance of :class:`Path`.
	:returns:                 An instance of :class:`VersionInformation` with gathered variable contents.
	:raises TypeError:        If parameter 'sourceFile' is not of type :class:`~pathlib.Path`.
	:raises PackagingError:   If the given file doesn't exist.
	:raises PackagingError:   If the given file can't be parsed as Python source code.
	:raises PackagingError:   If a dunder variable has an unexpected format.
	:raises AssertionError:   If a dunder variable is missing in the given file.
	"""
	if not isinstance(sourceFile, Path):
		ex = TypeError("Parameter 'sourceFile' is not of type 'Path'.")
		ex.add_note(f"Got type '{getFullyQualifiedName(sourceFile)}'.")
		raise ex

	author =      None
	copyright =   None
	email =       None
	keywords =    []
	license =     None
	version =     None

	try:
		with sourceFile.open("r", encoding="utf-8") as file:
			content = file.read()
	except OSError as ex:
		raise PackagingError(f"Source file '{sourceFile}' couldn't be read.") from ex

	try:
		ast = ast_parse(content)
	except Exception as ex:                                                          # pragma: no cover
		raise PackagingError(f"Source file '{sourceFile}' couldn't be parsed as Python source code.") from ex

	description = _extractDescription(ast_get_docstring(ast))

	for item in iter_child_nodes(ast):
		if isinstance(item, Assign) and len(item.targets) == 1:
			target = item.targets[0]
			value = item.value
			if isinstance(target, Name) and target.id == "__author__":
				if isinstance(value, Constant) and isinstance(value.value, str):
					author = value.value

			if isinstance(target, Name) and target.id == "__copyright__":
				if isinstance(value, Constant) and isinstance(value.value, str):
					copyright = value.value

			if isinstance(target, Name) and target.id == "__email__":
				if isinstance(value, Constant) and isinstance(value.value, str):
					email = value.value

			if isinstance(target, Name) and target.id == "__keywords__":
				if isinstance(value, Constant) and isinstance(value.value, str):
					cause = TypeError("Variable '__keywords__' should be a list of strings.")
					raise PackagingError(f"Couldn't extract '__keywords__' from '{sourceFile}'.") from cause
				elif isinstance(value, ast_List):
					for const in value.elts:
						if isinstance(const, Constant) and isinstance(const.value, str):
							keywords.append(const.value)
						else:
							cause = TypeError("List elements in '__keywords__' should be strings.")
							raise PackagingError(f"Couldn't extract '__keywords__' from '{sourceFile}'.") from cause
				else:
					cause = TypeError(f"Used unsupported type '{getFullyQualifiedName(value)}' for variable '__keywords__'.")
					raise PackagingError(f"Couldn't extract '__keywords__' from '{sourceFile}'.") from cause

			if isinstance(target, Name) and target.id == "__license__":
				if isinstance(value, Constant) and isinstance(value.value, str):
					license = value.value

			if isinstance(target, Name) and target.id == "__version__":
				if isinstance(value, Constant) and isinstance(value.value, str):
					version = value.value

	if author is None:
		raise AssertionError(f"Could not extract '__author__' from '{sourceFile}'.")     # pragma: no cover

	if copyright is None:
		raise AssertionError(f"Could not extract '__copyright__' from '{sourceFile}'.")  # pragma: no cover

	if email is None:
		raise AssertionError(f"Could not extract '__email__' from '{sourceFile}'.")      # pragma: no cover

	if license is None:
		raise AssertionError(f"Could not extract '__license__' from '{sourceFile}'.")    # pragma: no cover

	if version is None:
		raise AssertionError(f"Could not extract '__version__' from '{sourceFile}'.")    # pragma: no cover

	return VersionInformation(author, email, copyright, license, version, description, keywords)


STATUS: dict[str, str] = {
	"planning":  "1 - Planning",
	"pre-alpha": "2 - Pre-Alpha",
	"alpha":     "3 - Alpha",
	"beta":      "4 - Beta",
	"stable":    "5 - Production/Stable",
	"mature":    "6 - Mature",
	"inactive":  "7 - Inactive"
}
"""
A dictionary of supported development status values.

The mapping's value will be appended to ``Development Status :: `` to form a package classifier.

1. Planning
2. Pre-Alpha
3. Alpha
4. Beta
5. Production/Stable
6. Mature
7. Inactive

.. seealso::

   `Python package classifiers <https://pypi.org/classifiers/>`__
"""

DEFAULT_LICENSE = Apache_2_0_License
"""
Default license (Apache License, 2.0) used by :func:`DescribePythonPackage` and :func:`DescribePythonPackageHostedOnGitHub`
if parameter ``license`` is not assigned.
"""

DEFAULT_PY_VERSIONS = ("3.11", "3.12", "3.13", "3.14", "3.15")
"""
A tuple of supported CPython versions used by :func:`DescribePythonPackage` and :func:`DescribePythonPackageHostedOnGitHub`
if parameter ``pythonVersions`` is not assigned.

.. seealso::

   `Status of Python versions <https://devguide.python.org/versions/>`__
"""

DEFAULT_CLASSIFIERS = (
		"Operating System :: OS Independent",
		"Intended Audience :: Developers",
		"Topic :: Utilities"
	)
"""
A list of Python package classifiers used by :func:`DescribePythonPackage` and :func:`DescribePythonPackageHostedOnGitHub`
if parameter ``classifiers`` is not assigned.

.. seealso::

   `Python package classifiers <https://pypi.org/classifiers/>`__
"""

DEFAULT_README = Path("README.md")
"""
Path to the README file used by :func:`DescribePythonPackage` and :func:`DescribePythonPackageHostedOnGitHub`
if parameter ``readmeFile`` is not assigned.
"""

DEFAULT_REQUIREMENTS = Path("requirements.txt")
"""
Path to the requirements file used by :func:`DescribePythonPackage` and :func:`DescribePythonPackageHostedOnGitHub`
if parameter ``requirementsFile`` is not assigned.
"""

DEFAULT_DOCUMENTATION_REQUIREMENTS = Path("doc/requirements.txt")
"""
Path to the README requirements file used by :func:`DescribePythonPackage` and :func:`DescribePythonPackageHostedOnGitHub`
if parameter ``documentationRequirementsFile`` is not assigned.
"""

DEFAULT_TEST_REQUIREMENTS = Path("tests/requirements.txt")
"""
Path to the README requirements file used by :func:`DescribePythonPackage` and :func:`DescribePythonPackageHostedOnGitHub`
if parameter ``unittestRequirementsFile`` is not assigned.
"""

DEFAULT_PACKAGING_REQUIREMENTS = Path("build/requirements.txt")
"""
Path to the package requirements file used by :func:`DescribePythonPackage` and :func:`DescribePythonPackageHostedOnGitHub`
if parameter ``packagingRequirementsFile`` is not assigned.
"""

DEFAULT_VERSION_FILE = Path("__init__.py")

_DIRECT_REFERENCE_PATTERN = re_compile(r"^\s*[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?\s*(?:\[[^\]]*\])?\s*@")


def _removeDirectReferences(requirements: Iterable[str], extra: str, filePath: Nullable[Path]) -> list[str]:
	"""
	Remove direct references (``name @ URL``) from the requirements of an extra.

	The Python Package Index rejects a package whose metadata contains a direct reference. Each removed requirement is
	reported as a :exc:`DirectReferenceWarning` to a :class:`~pyTooling.Warning.WarningCollector`.

	:param requirements:                   Requirements of the extra.
	:param extra:                          Name of the extra.
	:param filePath:                       The requirements file the requirements were read from, or ``None`` for
	                                       parameter 'additionalRequirements'.
	:returns:                              The requirements, which aren't direct references.
	:raises UnhandledCriticalWarningError: If a requirement is a direct reference and no
	                                       :class:`~pyTooling.Warning.WarningCollector` collects the warning.
	"""
	source = "parameter 'additionalRequirements'" if filePath is None else f"'{filePath}'"

	result = []
	for requirement in requirements:
		if _DIRECT_REFERENCE_PATTERN.match(requirement) is None:
			result.append(requirement)
			continue

		WarningCollector.Raise(DirectReferenceWarning(
			f"Requirement '{requirement}' (extra '{extra}', from {source}) is a direct reference, which PyPI rejects; "
			f"it's left out of the extra.",
			requirement=requirement,
			extra=extra,
			filePath=filePath
		))

	return result


def _collectEntryPoints(
	consoleScripts: Nullable[dict[str, str]],
	guiScripts: Nullable[dict[str, str]],
	pytestPlugins: Nullable[dict[str, str]]
) -> Nullable[dict[str, list[str]]]:
	"""
	Collect what a package advertises into setuptools' entry point groups.

	Each parameter names one kind of thing a package can offer, so a caller says *what* it provides and this
	function knows *how* it is declared - which group it belongs to, and setuptools' ``"name = entry.point"``
	spelling.

	:param consoleScripts: Command line programs, declared as ``console_scripts``.
	:param guiScripts:     Windowed programs, declared as ``gui_scripts``.
	:param pytestPlugins:  Pytest plugins, declared as ``pytest11``.
	:returns:              A dictionary mapping a group to its entry point lines, or ``None`` if a package
	                       advertises nothing.
	"""
	groups = {
		"console_scripts": consoleScripts,
		"gui_scripts":     guiScripts,
		"pytest11":        pytestPlugins,
	}

	entryPoints = {
		groupName: [f"{name} = {entryPoint}" for name, entryPoint in group.items()]
		for groupName, group in groups.items()
		if group is not None and len(group) > 0
	}

	return entryPoints if len(entryPoints) > 0 else None


@export
def DescribePythonPackage(
	packageName: str,
	projectURL: str,
	sourceCodeURL: str,
	documentationURL: str,
	issueTrackerCodeURL: str,
	description: Nullable[str] = None,
	keywords: Nullable[Iterable[str]] = None,
	license: License = DEFAULT_LICENSE,
	readmeFile: Path = DEFAULT_README,
	requirementsFile: Path = DEFAULT_REQUIREMENTS,
	documentationRequirementsFile: Path = DEFAULT_DOCUMENTATION_REQUIREMENTS,
	unittestRequirementsFile: Path = DEFAULT_TEST_REQUIREMENTS,
	packagingRequirementsFile: Path = DEFAULT_PACKAGING_REQUIREMENTS,
	additionalRequirements: Nullable[dict[str, list[str]]] = None,
	sourceFileWithVersion: Nullable[Path] = DEFAULT_VERSION_FILE,
	classifiers: Iterable[str] = DEFAULT_CLASSIFIERS,
	implicitClassifiers: bool = True,
	developmentStatus: str = "stable",
	pythonVersions: Sequence[str] = DEFAULT_PY_VERSIONS,
	consoleScripts: Nullable[dict[str, str]] = None,
	guiScripts: Nullable[dict[str, str]] = None,
	pytestPlugins: Nullable[dict[str, str]] = None,
	dataFiles: Nullable[dict[str, list[str]]] = None,
	debug: bool = False
) -> dict[str, Any]:
	"""
	Helper function to describe a Python package.

	.. hint::

	   Some information will be gathered automatically from well-known files.

	   Examples: ``README.md``, ``requirements.txt``, ``__init__.py``

	.. topic:: Handling of namespace packages

	   If parameter ``packageName`` contains a dot, a namespace package is assumed. Then
	   :func:`setuptools.find_namespace_packages` is used to discover package files. |br|
	   Otherwise, the package is considered a normal package and :func:`setuptools.find_packages` is used.

	   In both cases, the following packages (directories) are excluded from search:

	   * ``build``, ``build.*``
	   * ``dist``, ``dist.*``
	   * ``doc``, ``doc.*``
	   * ``tests``, ``tests.*``

	.. topic:: Handling of minimal Python version

	   The minimal required Python version is selected from parameter ``pythonVersions``.

	.. topic:: Handling of dunder variables

	   A Python source file specified by parameter ``sourceFileWithVersion`` will be analyzed with Pythons parser and the
	   resulting AST will be searched for the following dunder variables:

	   * ``__author__``: :class:`str`
	   * ``__copyright__``: :class:`str`
	   * ``__email__``: :class:`str`
	   * ``__keywords__``: :class:`typing.Iterable`[:class:`str`]
	   * ``__license__``: :class:`str`
	   * ``__version__``: :class:`str`

	The gathered information be used to add further mappings in the result dictionary.

	.. topic:: Handling of package classifiers

	   If parameter ``classifiers`` is omitted, the package gets the classifiers in :data:`DEFAULT_CLASSIFIERS`. A given
	   list replaces them; to keep the default classifiers and add others, unpack them into the list:
	   ``(*DEFAULT_CLASSIFIERS, "Topic :: Software Development :: Libraries")``.

	   The following classifiers are added implicitly, so there is no need to specify them in parameter ``classifiers``.
	   With ``implicitClassifiers=False``, none of them is added.

	   Python versions
	     Always add ``Programming Language :: Python :: 3 :: Only``. |br|
	     For each value in ``pythonVersions``, one ``Programming Language :: Python :: Major.Minor`` is added.

	   Development status
	     The development status specified by parameter ``developmentStatus`` is translated to a classifier and added.

	   Pytest plugins
	     If parameter ``pytestPlugins`` is given, ``Framework :: Pytest`` is added.

	   The license specified by parameter ``license`` isn't a classifier, but an SPDX expression in the package's
	   metadata.

	.. topic:: Handling of extra requirements

	   If additional requirement files are provided, e.g. requirements to build the documentation, then *extra*
	   requirements are defined. These can be installed via ``pip install packageName[extraName]``. If so, an extra called
	   ``all`` is added, so developers can install all dependencies needed for package development.

	   ``doc``
	     If parameter ``documentationRequirementsFile`` is present, an extra requirements called ``doc`` will be defined.
	   ``test``
	     If parameter ``unittestRequirementsFile`` is present, an extra requirements called ``test`` will be defined.
	   ``build``
	     If parameter ``packagingRequirementsFile`` is present, an extra requirements called ``build`` will be defined.
	   User-defined
	     If parameter ``additionalRequirements`` is present, an extra requirements for every mapping entry in the
	     dictionary will be added.
	   ``all``
	     If any of the above was added, an additional extra requirement called ``all`` will be added, summarizing all
	     extra requirements.

	   A requirement with a direct reference (``name @ URL``, e.g. ``pyTooling.Sphinx @ git+https://...@dev``) is left out
	   of every extra, because the Python Package Index rejects a package whose metadata contains one. Each one is
	   reported as a critical :exc:`DirectReferenceWarning` to a :class:`~pyTooling.Warning.WarningCollector`; without
	   a collector up the call-hierarchy, :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised. So a project
	   can name a dependency, which isn't on PyPI yet, by its repository in e.g. ``doc/requirements.txt`` - the
	   documentation build installs it - and still be released, if its :file:`setup.py` collects the warnings. The base
	   requirements (``requirementsFile``) are kept as they are: without one of them, the package wouldn't work.

	.. topic:: Handling of keywords

	   If parameter ``keywords`` is not specified, the dunder variable ``__keywords__`` from ``sourceFileWithVersion``
	   will be used. Otherwise, the content of the parameter, if not None or empty.

	.. topic:: Handling of the description

	   If parameter ``description`` is not specified, the first paragraph of the module doc-string in
	   ``sourceFileWithVersion`` is used, so a package describes itself in one place. An explicitly passed description
	   always wins - including an empty one.

	:param packageName:                    Name of the Python package.
	:param projectURL:                     URL to the Python project.
	:param sourceCodeURL:                  URL to the Python source code.
	:param documentationURL:               URL to the package's documentation.
	:param issueTrackerCodeURL:            URL to the projects issue tracker (ticket system).
	:param description:                    Optional, short description of the package. (Default: the first paragraph
	                                       of the module doc-string in ``sourceFileWithVersion``.) The long description
	                                       is read from the README file.
	:param keywords:                       Optional, a list of keywords.
	:param license:                        Optional, the package's license. (Default: ``Apache License, 2.0``, see
	                                       :const:`DEFAULT_LICENSE`)
	:param readmeFile:                     Optional, the path to the README file. (Default: ``README.md``, see
	                                       :const:`DEFAULT_README`)
	:param requirementsFile:               Optional, the path to the project's requirements file. (Default:
	                                       ``requirements.txt``, see :const:`DEFAULT_REQUIREMENTS`)
	:param documentationRequirementsFile:  Optional, the path to the project's requirements file for documentation.
	                                       (Default: ``doc/requirements.txt``, see
	                                       :const:`DEFAULT_DOCUMENTATION_REQUIREMENTS`)
	:param unittestRequirementsFile:       Optional, the path to the project's requirements file for unit tests. (Default:
	                                       ``tests/requirements.txt``, see :const:`DEFAULT_TEST_REQUIREMENTS`)
	:param packagingRequirementsFile:      Optional, the path to the project's requirements file for packaging. (Default:
	                                       ``build/requirements.txt``, see :const:`DEFAULT_PACKAGING_REQUIREMENTS`)
	:param additionalRequirements:         Optional, a dictionary of a lists with additional requirements. (default: None)
	:param sourceFileWithVersion:          Optional, the path to the project's source file containing dunder variables
	                                       like ``__version__``. (Default: ``__init__.py``, see
	                                       :const:`DEFAULT_VERSION_FILE`)
	:param classifiers:                    Optional, a list of package classifiers. (Default: 3 classifiers, see
	                                       :const:`DEFAULT_CLASSIFIERS`)
	:param implicitClassifiers:            Optional, if ``True``, the classifiers for the Python versions, the development
	                                       status and pytest plugins are added to parameter ``classifiers``. (Default:
	                                       ``True``)
	:param developmentStatus:              Optional, development status of the package. (Default: stable, see
	                                       :const:`STATUS` for supported status values)
	:param pythonVersions:                 Optional, a list of supported Python 3 version. (Default: all currently
	                                       maintained CPython versions, see :const:`DEFAULT_PY_VERSIONS`)
	:param consoleScripts:                 Optional, a dictionary mapping command line names to entry points, declared
	                                       as ``console_scripts``. (Default: None)
	:param guiScripts:                     Optional, like ``consoleScripts``, but declared as ``gui_scripts`` - on
	                                       Windows such a program starts without a console window. (Default: None)
	:param pytestPlugins:                  Optional, a dictionary mapping plugin names to entry points, declared as
	                                       ``pytest11``. The classifier ``Framework :: Pytest`` is added with it.
	                                       (Default: None)
	:param dataFiles:                      Optional, a dictionary mapping package names to lists of additional data files.
	:param debug:                          Optional, if ``True``, enable extended outputs for debugging.
	:returns:                              A dictionary suitable for :func:`setuptools.setup`.
	:raises TypeError:                     If parameter 'license' is not of type :class:`~pyTooling.Licensing.License`.
	:raises TypeError:                     If parameter 'readmeFile' is not of type :class:`~pathlib.Path`.
	:raises TypeError:                     If parameter 'requirementsFile' is not of type :class:`~pathlib.Path`.
	:raises TypeError:                     If parameter 'documentationRequirementsFile' is not of type
	                                       :class:`~pathlib.Path`.
	:raises TypeError:                     If parameter 'unittestRequirementsFile' is not of type :class:`~pathlib.Path`.
	:raises TypeError:                     If parameter 'packagingRequirementsFile' is not of type :class:`~pathlib.Path`.
	:raises TypeError:                     If parameter 'sourceFileWithVersion' is not of type :class:`~pathlib.Path`.
	:raises ValueError:                    If parameter 'implicitClassifiers' is None.
	:raises TypeError:                     If parameter 'implicitClassifiers' is not of type :class:`bool`.
	:raises MissingDependencyError:        If package 'setuptools' is not available.
	:raises FileNotFoundError:             If README file doesn't exist.
	:raises FileNotFoundError:             If requirements file doesn't exist.
	:raises FileNotFoundError:             If package file with dunder variables doesn't exist.
	:raises ValueError:                    If developmentStatus uses an unsupported value. (See :const:`STATUS`)
	:raises ValueError:                    If the content type of the README file is not supported. (See
	                                       :func:`loadReadmeFile`)
	:raises FileNotFoundError:             If the README file doesn't exist. (See :func:`loadReadmeFile`)
	:raises FileNotFoundError:             If the requirements file doesn't exist. (See :func:`loadRequirementsFile`)
	:raises Exception:                     If the package's directory doesn't exist, or if a requirements file is
	                                       malformed.
	:raises PackagingError:                If no description was given and the package file has no module doc-string.
	:raises UnhandledCriticalWarningError: If an extra's requirement is a direct reference and no
	                                       :class:`~pyTooling.Warning.WarningCollector` collects the
	                                       :exc:`DirectReferenceWarning`.
	"""
	try:
		from setuptools import find_packages, find_namespace_packages
	except ImportError as ex:
		raise MissingDependencyError(dependency="setuptools", extra="packaging") from ex

	print(f"[pyTooling.Packaging] Python: {version_info.major}.{version_info.minor}.{version_info.micro}, pyTooling: {__version__}")

	# Read README for upload to PyPI
	if not isinstance(readmeFile, Path):
		ex = TypeError("Parameter 'readmeFile' is not of type 'Path'.")
		ex.add_note(f"Got type '{getFullyQualifiedName(readmeFile)}'.")
		raise ex
	elif not readmeFile.exists():
		raise FileNotFoundError(f"README file '{readmeFile}' not found in '{Path.cwd()}'.")
	else:
		readme = loadReadmeFile(readmeFile)

	# Read requirements file and add them to package dependency list (remove duplicates)
	if not isinstance(requirementsFile, Path):
		ex = TypeError("Parameter 'requirementsFile' is not of type 'Path'.")
		ex.add_note(f"Got type '{getFullyQualifiedName(requirementsFile)}'.")
		raise ex
	elif not requirementsFile.exists():
		raise FileNotFoundError(f"Requirements file '{requirementsFile}' not found in '{Path.cwd()}'.")
	else:
		requirements = list(set(loadRequirementsFile(requirementsFile, debug=debug)))

	extraRequirements: dict[str, list[str]] = {}
	if documentationRequirementsFile is not None:
		if not isinstance(documentationRequirementsFile, Path):
			ex = TypeError("Parameter 'documentationRequirementsFile' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(documentationRequirementsFile)}'.")
			raise ex
		elif not documentationRequirementsFile.exists():
			if debug:
				print(f"[pyTooling.Packaging] Documentation requirements file '{documentationRequirementsFile}' not found in '{Path.cwd()}'.")
				print( "[pyTooling.Packaging]   No section added to 'extraRequirements'.")
		# raise FileNotFoundError(f"Documentation requirements file '{documentationRequirementsFile}' not found in '{Path.cwd()}'.")
		else:
			extraRequirements["doc"] = _removeDirectReferences(
				list(set(loadRequirementsFile(documentationRequirementsFile, debug=debug))),
				"doc",
				documentationRequirementsFile
			)

	if unittestRequirementsFile is not None:
		if not isinstance(unittestRequirementsFile, Path):
			ex = TypeError("Parameter 'unittestRequirementsFile' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(unittestRequirementsFile)}'.")
			raise ex
		elif not unittestRequirementsFile.exists():
			if debug:
				print(f"[pyTooling.Packaging] Unit testing requirements file '{unittestRequirementsFile}' not found in '{Path.cwd()}'.")
				print( "[pyTooling.Packaging]   No section added to 'extraRequirements'.")
		# raise FileNotFoundError(f"Unit testing requirements file '{unittestRequirementsFile}' not found in '{Path.cwd()}'.")
		else:
			extraRequirements["test"] = _removeDirectReferences(
				list(set(loadRequirementsFile(unittestRequirementsFile, debug=debug))),
				"test",
				unittestRequirementsFile
			)

	if packagingRequirementsFile is not None:
		if not isinstance(packagingRequirementsFile, Path):
			ex = TypeError("Parameter 'packagingRequirementsFile' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(packagingRequirementsFile)}'.")
			raise ex
		elif not packagingRequirementsFile.exists():
			if debug:
				print(f"[pyTooling.Packaging] Packaging requirements file '{packagingRequirementsFile}' not found in '{Path.cwd()}'.")
				print( "[pyTooling.Packaging]   No section added to 'extraRequirements'.")
		# raise FileNotFoundError(f"Packaging requirements file '{packagingRequirementsFile}' not found in '{Path.cwd()}'.")
		else:
			extraRequirements["build"] = _removeDirectReferences(
				list(set(loadRequirementsFile(packagingRequirementsFile, debug=debug))),
				"build",
				packagingRequirementsFile
			)

	if additionalRequirements is not None:
		for key, value in additionalRequirements.items():
			extraRequirements[key] = _removeDirectReferences(value, key, None)

	if len(extraRequirements) > 0:
		extraRequirements["all"] = list(set([dep for deps in extraRequirements.values() for dep in deps]))

	# Read __author__, __email__, __version__ from source file
	if not isinstance(sourceFileWithVersion, Path):
		ex = TypeError("Parameter 'sourceFileWithVersion' is not of type 'Path'.")
		ex.add_note(f"Got type '{getFullyQualifiedName(sourceFileWithVersion)}'.")
		raise ex
	elif not sourceFileWithVersion.exists():
		raise FileNotFoundError(f"Package file '{sourceFileWithVersion}' with dunder variables not found in '{Path.cwd()}'.")
	else:
		versionInformation = extractVersionInformation(sourceFileWithVersion)

	# Scan for packages and source files
	if debug:
		print("[pyTooling.Packaging] Exclude list for find_(namespace_)packages:")
	exclude = []
	rootNamespace = firstElement(packageName.split("."))
	for dirName in (dirItem.name for dirItem in os_scandir(Path.cwd()) if dirItem.is_dir() and "." not in dirItem.name and dirItem.name != rootNamespace):
		exclude.append(f"{dirName}")
		exclude.append(f"{dirName}.*")
		if debug:
			print(f"[pyTooling.Packaging] - {dirName}, {dirName}.*")

	if "." in packageName:
		exclude.append(rootNamespace)
		packages = find_namespace_packages(exclude=exclude)
		if packageName.endswith(".*"):
			packageName = packageName[:-2]
	else:
		packages = find_packages(exclude=exclude)

	if debug:
		print(f"[pyTooling.Packaging] Found packages: ({getFullyQualifiedName(packages)})")
		for package in packages:
			print(f"[pyTooling.Packaging] - {package}")

	if keywords is None or isinstance(keywords, Sized) and len(keywords) == 0:
		keywords = versionInformation.Keywords

	if description is None:
		description = versionInformation.Description

		if len(description) == 0:
			ex = PackagingError(f"Package '{packageName}' has no description.")
			ex.add_note(f"Neither was parameter 'description' given, nor has '{sourceFileWithVersion}' a module doc-string.")
			ex.add_note("Describe the package in the first paragraph of that doc-string, or pass parameter 'description'.")
			raise ex

	# Assemble classifiers
	if implicitClassifiers is None:
		raise ValueError("Parameter 'implicitClassifiers' is None.")
	elif not isinstance(implicitClassifiers, bool):
		ex = TypeError("Parameter 'implicitClassifiers' is not of type 'bool'.")
		ex.add_note(f"Got type '{getFullyQualifiedName(implicitClassifiers)}'.")
		raise ex

	classifiers = list(classifiers)

	# Check the license; it reaches setuptools as an SPDX expression, not as a classifier
	if not isinstance(license, License):
		ex = TypeError("Parameter 'license' is not of type 'License'.")
		ex.add_note(f"Got type '{getFullyQualifiedName(license)}'.")
		raise ex

	if implicitClassifiers and pytestPlugins is not None and "Framework :: Pytest" not in classifiers:
		classifiers.append("Framework :: Pytest")

	if (deprecated := [classifier for classifier in classifiers if classifier.startswith("License ::")]) != []:
		names = "', '".join(deprecated)
		print(f"[pyTooling.Packaging] License classifiers are deprecated: '{names}'.")
		print( "[pyTooling.Packaging]   Remove them; the 'license' parameter becomes the SPDX expression setuptools wants.")

	def _naturalSorting(array: Iterable[str]) -> list[str]:
		"""
		A simple natural sorting implementation.

		:param array: The strings to sort.
		:returns:     The strings, sorted with embedded numbers compared numerically.
		"""
		# See http://nedbatchelder.com/blog/200712/human_sorting.html
		def _toInt(text: str) -> Union[str, int]:
			"""
			Try to convert a :class:`str` to :class:`int` if possible, otherwise preserve the string.

			:param text: The text to convert.
			:returns:    The converted integer, or the unchanged string.
			"""
			return int(text) if text.isdigit() else text

		def _createKey(text: str) -> tuple[Union[str, int], ...]:
			"""
			Split the text into a tuple of multiple :class:`str` and :class:`int` fields, so embedded numbers can be sorted by
			their value.

			:param text: The text to split.
			:returns:    A tuple containing the string and integer fields, usable as a sort key.
			"""
			return tuple(_toInt(part) for part in re_split(r"(\d+)", text))

		sortedArray = list(array)
		sortedArray.sort(key=_createKey)
		return sortedArray

	pythonVersions = _naturalSorting(pythonVersions)

	# Translate Python versions and status to classifiers
	try:
		status = STATUS[developmentStatus.lower()]
	except KeyError:
		raise ValueError(f"Unsupported development status '{developmentStatus}'.")

	if implicitClassifiers:
		classifiers.append("Programming Language :: Python :: 3 :: Only")
		for v in pythonVersions:
			classifiers.append(f"Programming Language :: Python :: {v}")

		classifiers.append(f"Development Status :: {status}")

	# Assemble all package information
	parameters = {
		"name": packageName,
		"version": versionInformation.Version,
		"author": versionInformation.Author,
		"author_email": versionInformation.Email,
		"license": license.SPDXIdentifier,
		"description": description,
		"long_description": readme.Content,
		"long_description_content_type": readme.MimeType,
		"url": projectURL,
		"project_urls": {
			'Documentation': documentationURL,
			'Source Code':   sourceCodeURL,
			'Issue Tracker': issueTrackerCodeURL
		},
		"packages": packages,
		"classifiers": classifiers,
		"keywords": keywords,
		"python_requires": f">={pythonVersions[0]}",
		"install_requires": requirements,
	}

	if len(extraRequirements) > 0:
		parameters["extras_require"] = extraRequirements

	if (groups := _collectEntryPoints(consoleScripts, guiScripts, pytestPlugins)) is not None:
		parameters["entry_points"] = groups

	if dataFiles:
		parameters["package_data"] = dataFiles

	return parameters


@export
def DescribePythonPackageHostedOnGitHub(
	packageName: str,
	gitHubNamespace: str,
	gitHubRepository: Nullable[str] = None,
	projectURL: Nullable[str] = None,
	description: Nullable[str] = None,
	keywords: Nullable[Iterable[str]] = None,
	license: License = DEFAULT_LICENSE,
	readmeFile: Path = DEFAULT_README,
	requirementsFile: Path = DEFAULT_REQUIREMENTS,
	documentationRequirementsFile: Path = DEFAULT_DOCUMENTATION_REQUIREMENTS,
	unittestRequirementsFile: Path = DEFAULT_TEST_REQUIREMENTS,
	packagingRequirementsFile: Path = DEFAULT_PACKAGING_REQUIREMENTS,
	additionalRequirements: Nullable[dict[str, list[str]]] = None,
	sourceFileWithVersion: Path = DEFAULT_VERSION_FILE,
	classifiers: Iterable[str] = DEFAULT_CLASSIFIERS,
	implicitClassifiers: bool = True,
	developmentStatus: str = "stable",
	pythonVersions: Sequence[str] = DEFAULT_PY_VERSIONS,
	consoleScripts: Nullable[dict[str, str]] = None,
	guiScripts: Nullable[dict[str, str]] = None,
	pytestPlugins: Nullable[dict[str, str]] = None,
	dataFiles: Nullable[dict[str, list[str]]] = None,
	debug: bool = False
) -> dict[str, Any]:
	"""
	Helper function to describe a Python package when the source code is hosted on GitHub.

	This is a wrapper for :func:`DescribePythonPackage`, because some parameters can be simplified by knowing the GitHub
	namespace and repository name: issue tracker URL, source code URL, ...

	:param packageName:                    Name of the Python package.
	:param gitHubNamespace:                Name of the GitHub namespace (organization or user).
	:param gitHubRepository:               Optional, name of the GitHub repository.
	:param projectURL:                     Optional, URL to the Python project.
	:param description:                    Optional, short description of the package. (Default: the first paragraph
	                                       of the module doc-string in ``sourceFileWithVersion``.) The long description
	                                       is read from the README file.
	:param keywords:                       Optional, a list of keywords.
	:param license:                        Optional, the package's license. (Default: ``Apache License, 2.0``, see
	                                       :const:`DEFAULT_LICENSE`)
	:param readmeFile:                     Optional, the path to the README file. (Default: ``README.md``, see
	                                       :const:`DEFAULT_README`)
	:param requirementsFile:               Optional, the path to the project's requirements file. (Default:
	                                       ``requirements.txt``, see :const:`DEFAULT_REQUIREMENTS`)
	:param documentationRequirementsFile:  Optional, the path to the project's requirements file for documentation.
	                                       (Default: ``doc/requirements.txt``, see
	                                       :const:`DEFAULT_DOCUMENTATION_REQUIREMENTS`)
	:param unittestRequirementsFile:       Optional, the path to the project's requirements file for unit tests. (Default:
	                                       ``tests/requirements.txt``, see :const:`DEFAULT_TEST_REQUIREMENTS`)
	:param packagingRequirementsFile:      Optional, the path to the project's requirements file for packaging. (Default:
	                                       ``build/requirements.txt``, see :const:`DEFAULT_PACKAGING_REQUIREMENTS`)
	:param additionalRequirements:         Optional, a dictionary of a lists with additional requirements. (default: None)
	:param sourceFileWithVersion:          Optional, the path to the project's source file containing dunder variables
	                                       like ``__version__``. (Default: ``__init__.py``, see
	                                       :const:`DEFAULT_VERSION_FILE`)
	:param classifiers:                    Optional, a list of package classifiers. (Default: 3 classifiers, see
	                                       :const:`DEFAULT_CLASSIFIERS`)
	:param implicitClassifiers:            Optional, if ``True``, the classifiers for the Python versions, the development
	                                       status and pytest plugins are added to parameter ``classifiers``. (Default:
	                                       ``True``)
	:param developmentStatus:              Optional, development status of the package. (Default: stable, see
	                                       :const:`STATUS` for supported status values)
	:param pythonVersions:                 Optional, a list of supported Python 3 version. (Default: all currently
	                                       maintained CPython versions, see :const:`DEFAULT_PY_VERSIONS`)
	:param consoleScripts:                 Optional, a dictionary mapping command line names to entry points, declared
	                                       as ``console_scripts``. (Default: None)
	:param guiScripts:                     Optional, like ``consoleScripts``, but declared as ``gui_scripts`` - on
	                                       Windows such a program starts without a console window. (Default: None)
	:param pytestPlugins:                  Optional, a dictionary mapping plugin names to entry points, declared as
	                                       ``pytest11``. The classifier ``Framework :: Pytest`` is added with it.
	                                       (Default: None)
	:param dataFiles:                      Optional, a dictionary mapping package names to lists of additional data files.
	:param debug:                          Optional, if ``True``, enable extended outputs for debugging.
	:returns:                              A dictionary suitable for :func:`setuptools.setup`.
	:raises TypeError:                     If parameter 'license' is not of type :class:`~pyTooling.Licensing.License`.
	:raises TypeError:                     If parameter 'readmeFile' is not of type :class:`~pathlib.Path`.
	:raises TypeError:                     If parameter 'requirementsFile' is not of type :class:`~pathlib.Path`.
	:raises TypeError:                     If parameter 'documentationRequirementsFile' is not of type
	                                       :class:`~pathlib.Path`.
	:raises TypeError:                     If parameter 'unittestRequirementsFile' is not of type :class:`~pathlib.Path`.
	:raises TypeError:                     If parameter 'packagingRequirementsFile' is not of type :class:`~pathlib.Path`.
	:raises TypeError:                     If parameter 'sourceFileWithVersion' is not of type :class:`~pathlib.Path`.
	:raises ValueError:                    If parameter 'implicitClassifiers' is None.
	:raises TypeError:                     If parameter 'implicitClassifiers' is not of type :class:`bool`.
	:raises MissingDependencyError:        If package 'setuptools' is not available.
	:raises FileNotFoundError:             If README file doesn't exist.
	:raises FileNotFoundError:             If requirements file doesn't exist.
	:raises FileNotFoundError:             If package file with dunder variables doesn't exist.
	:raises ValueError:                    If developmentStatus uses an unsupported value. (See :const:`STATUS`)
	:raises ValueError:                    If the content type of the README file is not supported. (See
	                                       :func:`loadReadmeFile`)
	:raises FileNotFoundError:             If the README file doesn't exist. (See :func:`loadReadmeFile`)
	:raises FileNotFoundError:             If the requirements file doesn't exist. (See :func:`loadRequirementsFile`)
	:raises PackagingError:                If no description was given and the package file has no module doc-string.
	:raises UnhandledCriticalWarningError: If an extra's requirement is a direct reference and no
	                                       :class:`~pyTooling.Warning.WarningCollector` collects the
	                                       :exc:`DirectReferenceWarning`.
	"""
	if gitHubRepository is None:
		# Assign GitHub repository name without '.*', if derived from Python package name.
		if packageName.endswith(".*"):
			gitHubRepository = packageName[:-2]
		else:
			gitHubRepository = packageName

	# Derive URLs
	sourceCodeURL = f"https://GitHub.com/{gitHubNamespace}/{gitHubRepository}"
	documentationURL = f"https://{gitHubNamespace}.GitHub.io/{gitHubRepository}"
	issueTrackerCodeURL = f"{sourceCodeURL}/issues"

	projectURL = projectURL if projectURL is not None else sourceCodeURL

	return DescribePythonPackage(
		packageName=packageName,
		description=description,
		keywords=keywords,
		projectURL=projectURL,
		sourceCodeURL=sourceCodeURL,
		documentationURL=documentationURL,
		issueTrackerCodeURL=issueTrackerCodeURL,
		license=license,
		readmeFile=readmeFile,
		requirementsFile=requirementsFile,
		documentationRequirementsFile=documentationRequirementsFile,
		unittestRequirementsFile=unittestRequirementsFile,
		packagingRequirementsFile=packagingRequirementsFile,
		additionalRequirements=additionalRequirements,
		sourceFileWithVersion=sourceFileWithVersion,
		classifiers=classifiers,
		implicitClassifiers=implicitClassifiers,
		developmentStatus=developmentStatus,
		pythonVersions=pythonVersions,
		consoleScripts=consoleScripts,
		guiScripts=guiScripts,
		pytestPlugins=pytestPlugins,
		dataFiles=dataFiles,
		debug=debug,
	)
