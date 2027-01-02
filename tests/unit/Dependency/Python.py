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
Unit tests for :mod:`pyTooling.Dependency.Python`. The ``PyPI`` testcases talk to the real index, so they
need network access.
"""
from datetime                     import datetime, timedelta, timezone
from pathlib                      import Path
from tempfile                     import TemporaryDirectory
from textwrap                     import dedent
from tomllib                      import TOMLDecodeError
from typing                       import Any, Optional as Nullable, Self, get_args, get_type_hints
from unittest.mock                import patch

from packaging.requirements       import Requirement
from pytest                       import mark
from requests                     import ConnectionError as RequestConnectionError, HTTPError, Response, Timeout
from ruamel.yaml.error            import YAMLError

from pyTooling.Dependency.Python  import LazyLoaderState, Project, PythonPackageDependencyGraph, PythonPackageIndex, \
                                         Release, LicenseOverrides, RequirementsFile, RequirementsFileReference, \
                                         PyProjectFile, Distribution, RETRY_ATTEMPTS, RETRY_BACKOFF, \
                                         RETRY_STATUS_CODES, SHARED_PACKAGE_OVERRIDES_URL
from pyTooling.Dependency         import BrokenRequirementWarning, CircularRequirementsFileError, \
                                         UndeclaredExtraMarkerWarning, UndeclaredExtraWarning, \
                                         UnparsableRequirementWarning, DependencyError, RequirementsFileNotFoundError, \
                                         UnknownLicenseWarning, PackageIndexError, ProjectNotFoundError, \
                                         ReleaseNotFoundError, NoSessionAvailableError, ReleaseDetailsWarning, \
                                         UnsupportedVersionWarning, AlreadyInRequirementsTreeError, \
                                         UnparsableURLWarning, PyProjectFileError, PyProjectFileNotFoundError, \
                                         PackageOverridesFetchWarning
from pyTooling.Configuration      import Dictionary
from pyTooling.Exceptions         import ConfigurationError
from pyTooling.Configuration.YAML import Configuration as YAMLConfiguration
from pyTooling.URI                import URL
from pyTooling.Licensing          import LicenseAbsence, LicenseReference, ProprietaryLicense, PublicDomain, \
                                         SPDXLicense, UnknownLicense, WithOperator
from pyTooling.Stopwatch          import Duration
from pyTooling.Versioning         import Parts, PythonVersion, ReleaseLevel, SemanticVersion, YearMonthDayVersion, \
                                         YearReleaseVersion
from pyTooling.Warning            import CriticalWarning, UnhandledCriticalWarningError, WarningCollector
from pyTooling                    import Resources
from pyTooling.Common             import getResourceFile
from pyTooling.Testing            import Testcase

from tests.unit.Dependency.FakeIndex import DocumentSession, ProjectDocument

# 'jsonschema' needs 'rpds-py', a Rust extension without a PyPy wheel for Windows; its source build fails to link there.
try:
	from jsonschema                 import Draft202012Validator, FormatChecker
	HAS_JSONSCHEMA = True
except ImportError:  # pragma: no cover
	HAS_JSONSCHEMA = False


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Instantiation(Testcase):
	def test_Graph(self) -> None:
		graph = PythonPackageDependencyGraph("graph")

	def test_Index(self) -> None:
		graph = PythonPackageDependencyGraph("graph")
		index = PythonPackageIndex("index", "https://index.org/", "https://api.index.org/v4/", graph=graph)

		self.assertEqual("https://index.org/", str(index.URL))
		self.assertEqual("https://api.index.org/v4/", str(index.API))

	@mark.xfail(reason="LazyLoader algorithm conflicts with manually initialized fields.")
	def test_Project(self) -> None:
		graph = PythonPackageDependencyGraph("graph")
		index = PythonPackageIndex("index", "https://index.org/", "https://api.index.org/v4/", graph=graph)
		project = Project("project", "https://index.org/project/", index=index)

		self.assertEqual("https://index.org/project/", str(project.URL))

	def test_Release(self) -> None:
		graph = PythonPackageDependencyGraph("graph")
		index = PythonPackageIndex("index", "https://index.org/", "https://api.index.org/v4/", graph=graph)
		project = Project("project", "https://index.org/project/", index=index)
		release = Release(PythonVersion.Parse("v1.0.0"), (now := datetime.now()), project=project)

		self.assertEqual(now, release.ReleasedAt)

	def test_Release_Requirements(self) -> None:
		"""The requirements by extra are copied as a mapping, not unpacked from its keys."""
		graph = PythonPackageDependencyGraph("graph")
		index = PythonPackageIndex("index", "https://index.org/", "https://api.index.org/v4/", graph=graph)
		project = Project("project", "https://index.org/project/", index=index)
		requirements = {"ab": [], "test": []}
		release = Release(PythonVersion.Parse("v1.0.0"), datetime.now(), requirements=requirements, project=project)

		# 'Requirements' would load the release's details from the index first; the field holds what was passed.
		self.assertEqual({"ab": [], "test": []}, release._requirements)
		self.assertIsNot(requirements, release._requirements)


class NotFoundSession:
	"""HTTP session answering every request with ``404 Not Found``, so no request leaves the process."""

	def get(self, url: str) -> Response:
		"""
		Answer a GET request with ``404 Not Found``.

		:param url: The requested URL.
		:returns:   A response with status code 404.
		"""
		response = Response()
		response.status_code = 404
		response.url =         url

		return response


class NotFound(Testcase):
	"""A project or release the package index doesn't know raises an exception carrying what was requested."""

	def test_ProjectNotFoundError(self) -> None:
		graph = PythonPackageDependencyGraph("graph")
		index = PythonPackageIndex("index", "https://index.org/", "https://api.index.org/v4/", graph=graph)
		index._session = NotFoundSession()
		project = Project("project", "https://index.org/project/", index=index)

		with self.assertRaises(ProjectNotFoundError) as context:
			project.DownloadDetails()

		self.assertEqual("Package 'project' not found.", str(context.exception))
		self.assertEqual("project", context.exception.ProjectName)

	def test_ProjectNotFoundError_MessageOnly(self) -> None:
		with self.assertRaises(TypeError) as context:
			raise ProjectNotFoundError("Project not found.")

		self.assertIn("'projectName'", str(context.exception))

	def test_ProjectNotFoundError_Bases(self) -> None:
		self.assertTrue(issubclass(ProjectNotFoundError, LookupError))
		self.assertTrue(issubclass(ProjectNotFoundError, DependencyError))

	def test_ReleaseNotFoundError(self) -> None:
		graph = PythonPackageDependencyGraph("graph")
		index = PythonPackageIndex("index", "https://index.org/", "https://api.index.org/v4/", graph=graph)
		index._session = NotFoundSession()
		project = Project("project", "https://index.org/project/", index=index)
		release = Release(PythonVersion.Parse("v1.0.0"), datetime.now(), project=project)

		with self.assertRaises(ReleaseNotFoundError) as context:
			release.DownloadDetails()

		self.assertEqual("project", context.exception.ProjectName)
		self.assertIs(release.Version, context.exception.Version)

	def test_ReleaseNotFoundError_MessageOnly(self) -> None:
		with self.assertRaises(TypeError) as context:
			raise ReleaseNotFoundError("Release not found.")

		self.assertIn("'projectName'", str(context.exception))

	def test_ReleaseNotFoundError_Bases(self) -> None:
		self.assertTrue(issubclass(ReleaseNotFoundError, LookupError))
		self.assertTrue(issubclass(ReleaseNotFoundError, DependencyError))


class ReleaseWarnings(Testcase):
	"""A warning about one release carries the release's project name and version."""

	def test_UnknownLicenseWarning(self) -> None:
		version = PythonVersion.Parse("1.2.3")
		warning = UnknownLicenseWarning(
			"License of 'project' 1.2.3 couldn't be resolved.",
			projectName="project",
			version=version
		)

		self.assertEqual("License of 'project' 1.2.3 couldn't be resolved.", str(warning))
		self.assertEqual("project", warning.ProjectName)
		self.assertIs(version, warning.Version)

	def test_UnknownLicenseWarning_MessageOnly(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = UnknownLicenseWarning("License couldn't be resolved.")

		self.assertIn("'projectName'", str(context.exception))
		self.assertIn("'version'", str(context.exception))

	def test_ReleaseDetailsWarning(self) -> None:
		version = PythonVersion.Parse("1.2.3")
		warning = ReleaseDetailsWarning(
			"Dropping release '1.2.3' of package 'project'.",
			projectName="project",
			version=version
		)

		self.assertEqual("Dropping release '1.2.3' of package 'project'.", str(warning))
		self.assertEqual("project", warning.ProjectName)
		self.assertIs(version, warning.Version)

	def test_ReleaseDetailsWarning_MessageOnly(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = ReleaseDetailsWarning("Dropping a release.")

		self.assertIn("'projectName'", str(context.exception))
		self.assertIn("'version'", str(context.exception))


class BrokenRequirementWarnings(Testcase):
	"""The warnings about a broken requirement share a base class and carry what they are about."""

	def test_Bases(self) -> None:
		for warningClass in (UnparsableRequirementWarning, UndeclaredExtraWarning):
			self.assertTrue(issubclass(warningClass, BrokenRequirementWarning))
			self.assertTrue(issubclass(warningClass, CriticalWarning))

	def test_UndeclaredExtraMarkerWarning_Base(self) -> None:
		"""A requirement under an undeclared extra is a defect of third-party metadata, not a missing dependency."""
		self.assertFalse(issubclass(UndeclaredExtraMarkerWarning, BrokenRequirementWarning))
		self.assertFalse(issubclass(UndeclaredExtraMarkerWarning, CriticalWarning))

	def test_UnparsableRequirementWarning_MessageOnly(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = UnparsableRequirementWarning("Requirement can't be parsed.")

		self.assertIn("'line'", str(context.exception))
		self.assertIn("'filePath'", str(context.exception))
		self.assertIn("'lineNumber'", str(context.exception))

	def test_UndeclaredExtraMarkerWarning_MessageOnly(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = UndeclaredExtraMarkerWarning("Requirements name an undeclared extra.")

		self.assertIn("'release'", str(context.exception))
		self.assertIn("'requirements'", str(context.exception))

	def test_UndeclaredExtraWarning_MessageOnly(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = UndeclaredExtraWarning("Requirement names an undeclared extra.")

		self.assertIn("'requirement'", str(context.exception))
		self.assertIn("'extra'", str(context.exception))
		self.assertIn("'release'", str(context.exception))


class ProjectCache(Testcase):
	"""The index downloads a project once and remembers a project it doesn't know."""

	API = "https://api.index.org/v4/"

	def _Index(self, documents: dict[str, dict]) -> PythonPackageIndex:
		graph = PythonPackageDependencyGraph("graph")
		index = PythonPackageIndex("index", "https://index.org/", self.API, graph=graph)
		index._session = DocumentSession(self.API, documents)
		return index

	def test_SameProject(self) -> None:
		index = self._Index({"demo/json": ProjectDocument("demo", "1.0", "2.0")})

		first =  index.DownloadProject("demo")
		second = index.DownloadProject("demo")

		self.assertIs(first, second)
		self.assertListEqual(["demo/json"], index._session.Requests)
		self.assertEqual(1, index.ProjectCount)

	def test_OtherSpelling(self) -> None:
		"""Names are compared in their canonical form (PEP 503)."""
		index = self._Index({"demo_package/json": ProjectDocument("demo_package", "1.0")})

		first =  index.DownloadProject("demo_package")
		second = index.DownloadProject("Demo-Package")

		self.assertIs(first, second)
		self.assertEqual(1, len(index._session.Requests))

	def test_LoadedFurther(self) -> None:
		"""A project looked up without loading is loaded when a later lookup asks for its details."""
		index = self._Index({"demo/json": ProjectDocument("demo", "1.0")})

		project = index.DownloadProject("demo", LazyLoaderState.Initialized)
		self.assertListEqual([], index._session.Requests)

		self.assertIs(project, index.DownloadProject("demo", LazyLoaderState.PartiallyLoaded))
		self.assertListEqual(["demo/json"], index._session.Requests)
		self.assertEqual(1, len(project.Releases))

	def test_NotDownloadedTwice(self) -> None:
		"""A loaded project asked for its details again isn't downloaded again."""
		index = self._Index({"demo/json": ProjectDocument("demo", "1.0")})

		project = index.DownloadProject("demo", LazyLoaderState.PartiallyLoaded)
		project.__lazy_loader__(LazyLoaderState.FullyLoaded)

		self.assertListEqual(["demo/json"], index._session.Requests)

	def test_UnknownProject(self) -> None:
		index = self._Index({})

		with self.assertRaises(ProjectNotFoundError):
			index.DownloadProject("unknown")

		with self.assertRaises(ProjectNotFoundError) as context:
			index.DownloadProject("Unknown")

		self.assertEqual("Unknown", context.exception.ProjectName)
		self.assertIn(
			"The package index answered '404 Not Found' for it before; it isn't asked again.",
			context.exception.__notes__
		)
		self.assertListEqual(["unknown/json"], index._session.Requests)
		self.assertTupleEqual(("unknown", ), index.UnknownProjects)
		self.assertEqual(0, index.ProjectCount)

	def test_UnknownProject_LoadedFurther(self) -> None:
		"""A project looked up without loading, which turns out to be unknown, is removed from the index."""
		index = self._Index({})

		index.DownloadProject("unknown", LazyLoaderState.Initialized)
		self.assertEqual(1, index.ProjectCount)

		with self.assertRaises(ProjectNotFoundError):
			index.DownloadProject("unknown", LazyLoaderState.PartiallyLoaded)

		self.assertEqual(0, index.ProjectCount)
		self.assertTupleEqual(("unknown", ), index.UnknownProjects)

	def test_ReleaseKeepsRequiredProject(self) -> None:
		"""Downloading a release's details doesn't replace a project it requires, which was looked up before."""
		release = {"info": {"provides_extra": None, "requires_dist": ["dep >= 1.0", "unknown"]}}
		index =   self._Index({
			"demo/json":     ProjectDocument("demo", "1.0"),
			"demo/1.0/json": release,
			"dep/json":      ProjectDocument("dep", "1.0")
		})
		dep = index.DownloadProject("dep")
		with self.assertRaises(ProjectNotFoundError):
			index.DownloadProject("unknown")

		demo = index.DownloadProject("demo")
		demo.LatestRelease.DownloadDetails()

		self.assertIs(dep, index.DownloadProject("dep"))
		self.assertIs(dep, index.Projects["dep"])
		self.assertNotIn("unknown", index.Projects)


class PyPI(Testcase):
	def test_pyTooling(self) -> None:
		print()

		graph = PythonPackageDependencyGraph("pyTooling")
		pypi = PythonPackageIndex("PyPI", "https://pypi.org", "https://pypi.org/pypi/", graph=graph)

		project = pypi.DownloadProject("pyTooling", LazyLoaderState.PartiallyLoaded)

		self.assertEqual("pyTooling", project.Name)
		self.assertEqual("https://pypi.org/project/pyTooling/", str(project.URL))
		self.assertGreaterEqual(len(project), 84)

		for release in project:
			self.assertEqual(project, release.Package)
			self.assertEqual(0, len(release))

	def test_pyVersioning(self) -> None:
		print()

		graph = PythonPackageDependencyGraph("pyVersioning")
		pypi = PythonPackageIndex("PyPI", "https://pypi.org", "https://pypi.org/pypi/", graph=graph)

		project = pypi.DownloadProject("pyVersioning", LazyLoaderState.PartiallyLoaded)

		self.assertEqual("pyVersioning", project.Name)
		self.assertEqual("https://pypi.org/project/pyVersioning/", str(project.URL))
		self.assertGreaterEqual(len(project), 39)

		for release in project:
			self.assertEqual(project, release.Package)
			self.assertEqual(0, len(release))

	def test_SphinxReports(self) -> None:
		print()

		graph = PythonPackageDependencyGraph("sphinx-reports")
		pypi = PythonPackageIndex("PyPI", "https://pypi.org", "https://pypi.org/pypi/", graph=graph)

		project = pypi.DownloadProject("sphinx-reports", LazyLoaderState.PartiallyLoaded)

		self.assertEqual("sphinx-reports", project.Name)
		self.assertEqual("https://pypi.org/project/sphinx-reports/", str(project.URL))
		self.assertGreaterEqual(len(project), 23)

		for release in project:
			print(f"{release!r}")
			self.assertEqual(project, release.Package)
			self.assertEqual(0, len(release))


class Requirements(Testcase):
	"""How UpdateDetailsFromPyPIJSON sorts requirements into the extras they belong to."""

	@staticmethod
	def _release() -> Release:
		graph = PythonPackageDependencyGraph("graph")
		index = PythonPackageIndex("index", "https://index.org/", "https://api.index.org/v4/", graph=graph)
		project = Project("project", "https://index.org/project/", index=index)

		return Release(PythonVersion.Parse("v1.0.0"), datetime.now(), project=project)

	@staticmethod
	def _json(extras, requirements, **info) -> dict:
		return {"info": {"provides_extra": extras, "requires_dist": requirements, **info}}

	def test_Requirement(self) -> None:
		"""A requirement without a marker is unconditional, so it lands under ``None``."""
		release = self._release()

		release.UpdateDetailsFromPyPIJSON(self._json(["terminal"], ["pyTooling >= 8.0"]))

		self.assertEqual(["pyTooling"], [req.name for req in release.Requirements[None]])
		self.assertEqual([], release.Requirements["terminal"])

	def test_Requirement_Extra(self) -> None:
		"""A requirement carrying an ``extra`` marker lands under that extra."""
		release = self._release()

		release.UpdateDetailsFromPyPIJSON(self._json(["terminal"], ['colorama >= 0.4; extra == "terminal"']))

		self.assertEqual(["colorama"], [req.name for req in release.Requirements["terminal"]])
		self.assertEqual([], release.Requirements[None])

	def test_Requirement_EnvironmentMarker(self) -> None:
		"""A marker naming no extra conditions the requirement on the environment, so it lands under ``None``."""
		release = self._release()

		release.UpdateDetailsFromPyPIJSON(
			self._json(["terminal"], ['importlib-resources ~= 3.0; python_version < "3.7"'])
		)

		self.assertEqual(["importlib-resources"], [req.name for req in release.Requirements[None]])
		self.assertEqual([], release.Requirements["terminal"])

	def test_Requirement_ExtraAndEnvironmentMarker(self) -> None:
		"""A marker naming an extra *and* an environment lands under that extra."""
		release = self._release()

		release.UpdateDetailsFromPyPIJSON(
			self._json(["terminal"], ['colorama >= 0.4; extra == "terminal" and sys_platform == "win32"'])
		)

		self.assertEqual(["colorama"], [req.name for req in release.Requirements["terminal"]])
		self.assertEqual([], release.Requirements[None])

	def test_Requirement_SeveralExtras(self) -> None:
		"""A marker naming several extras puts the requirement under each of them, but under each only once."""
		release = self._release()

		with WarningCollector() as collector:
			release.UpdateDetailsFromPyPIJSON(self._json(["xml", "all", "yaml"], [
				'lxml >= 6.1; extra == "xml" or extra == "all"',
				'colorama; (extra == "all" and sys_platform == "win32") or (extra == "all" and sys_platform == "cygwin")',
				'ruamel.yaml; extra == "yaml" or extra == "undeclared"'
			]))

		self.assertEqual(["lxml"], [req.name for req in release.Requirements["xml"]])
		self.assertEqual(["lxml", "colorama"], [req.name for req in release.Requirements["all"]])
		self.assertEqual(["ruamel.yaml"], [req.name for req in release.Requirements["yaml"]])
		self.assertEqual([], release.Requirements[None])
		self.assertNotIn(UndeclaredExtraMarkerWarning, [type(warning) for warning in collector.Warnings])

	def test_Requirement_NormalizedExtra(self) -> None:
		"""``code_style`` and ``code-style`` are the same extra, so the declared spelling stays the key."""
		release = self._release()

		release.UpdateDetailsFromPyPIJSON(self._json(["code_style"], ['pre-commit ~= 2.12; extra == "code_style"']))

		self.assertEqual(["pre-commit"], [req.name for req in release.Requirements["code_style"]])

	def test_Requirement_UndeclaredExtras(self) -> None:
		"""
		Metadata without ``provides_extra`` gets its extras from the markers.

		Older releases have no ``provides_extra`` field at all - dropping every requirement that names an extra would
		empty exactly the releases a version-aware graph exists to look at. There is no declared spelling to keep in
		that case, so the key is the canonical one: ``theme_furo`` is recovered as ``theme-furo``.
		"""
		release = self._release()

		release.UpdateDetailsFromPyPIJSON(self._json(None, [
			"sphinx <5, >=3",
			'importlib-resources ~= 3.0; python_version < "3.7"',
			'pytest ~= 5.4; extra == "testing"',
			'furo == 2021.7.5; extra == "theme_furo"',
		]))

		self.assertEqual({None, "testing", "theme-furo"}, set(release.Requirements))
		self.assertEqual(["sphinx", "importlib-resources"], [req.name for req in release.Requirements[None]])
		self.assertEqual(["pytest"], [req.name for req in release.Requirements["testing"]])
		self.assertEqual(["furo"], [req.name for req in release.Requirements["theme-furo"]])

	def test_Requirement_UnknownExtra(self) -> None:
		"""A requirement naming an extra the release doesn't provide is reported as a warning."""
		release = self._release()
		json = self._json(["terminal"], ['lxml >= 6.1; extra == "xml"'])

		with WarningCollector(handler=lambda warning: False) as collector:
			release.UpdateDetailsFromPyPIJSON(json)

		broken = [warning for warning in collector.Warnings if isinstance(warning, UndeclaredExtraMarkerWarning)]

		self.assertEqual(1, len(broken))
		self.assertIs(release, broken[0].Release)
		self.assertEqual(["lxml>=6.1; extra == \"xml\""], [str(requirement) for requirement in broken[0].Requirements])
		self.assertEqual(["Broken requirement: lxml>=6.1; extra == \"xml\""], broken[0].__notes__)

	def test_Requirement_UnknownExtra_Uncollected(self) -> None:
		"""Without a collector, the non-critical warning is dropped and the requirement is left out."""
		release = self._release()
		json = self._json(["terminal"], ['lxml >= 6.1; extra == "xml"'])

		release.UpdateDetailsFromPyPIJSON(json)

		self.assertSetEqual({None, "terminal"}, set(release.Requirements))
		self.assertEqual(0, sum(len(requirements) for requirements in release.Requirements.values()))


class ReleaseDetails(Testcase):
	"""Downloading the details of every release of a project."""

	def test_EachReleaseGetsItsOwnRequirements(self) -> None:
		"""
		Every release is filled from its own endpoint, not from the project's.

		The project's endpoint describes the *latest* release, so filling every release from it gave them all the
		newest release's requirements. ``sphinx_design`` shows the difference: 0.0.1 needs ``importlib-resources``
		and the current release doesn't.
		"""
		print()

		graph = PythonPackageDependencyGraph("sphinx_design")
		pypi = PythonPackageIndex("PyPI", "https://pypi.org", "https://pypi.org/pypi/", graph=graph)

		project = pypi.DownloadProject("sphinx_design", LazyLoaderState.PartiallyLoaded)
		project.DownloadReleaseDetails()

		oldest = project.Releases[min(project.Releases)]
		latest = project.LatestRelease

		oldestRequirements = {requirement.name for requirement in oldest.Requirements[None]}
		latestRequirements = {requirement.name for requirement in latest.Requirements[None]}

		print(f"{oldest.Version}: {sorted(oldestRequirements)}")
		print(f"{latest.Version}: {sorted(latestRequirements)}")

		self.assertIn("importlib-resources", oldestRequirements)
		self.assertNotIn("importlib-resources", latestRequirements)
		self.assertNotEqual(oldestRequirements, latestRequirements)


class _Response:
	"""Response of :class:`_Session`: a JSON document, or ``None`` for a failed request."""

	_json: Nullable[dict[str, Any]]

	def __init__(self, json: Nullable[dict[str, Any]]) -> None:
		self._json = json

	async def __aenter__(self) -> Self:
		return self

	async def __aexit__(self, *_: Any) -> bool:
		return False

	async def json(self) -> Nullable[dict[str, Any]]:
		return self._json

	def raise_for_status(self) -> None:
		if self._json is None:
			raise ConnectionError("Request failed.")


class _Session:
	"""Replaces :class:`aiohttp.ClientSession` and answers each endpoint from a dictionary."""

	_responses: dict[str, Nullable[dict[str, Any]]]

	def __init__(self, responses: dict[str, Nullable[dict[str, Any]]]) -> None:
		self._responses = responses

	async def __aenter__(self) -> Self:
		return self

	async def __aexit__(self, *_: Any) -> bool:
		return False

	def get(self, endpoint: str) -> _Response:
		return _Response(self._responses[endpoint])


class ReleaseDetailsWarnings(Testcase):
	"""How :meth:`~pyTooling.Dependency.Python.Project.DownloadReleaseDetails` reports a release it can't read."""

	_project: Project

	def setUp(self) -> None:
		super().setUp()

		graph = PythonPackageDependencyGraph("graph")
		index = PythonPackageIndex("index", "https://index.org/", "https://api.index.org/v4/", graph=graph)
		self._project = Project("project", "https://index.org/project/", index=index)

		file = {
			"filename":             "project.whl",
			"url":                  "https://index.org/project.whl",
			"upload_time_iso_8601": "2026-01-01T00:00:00"
		}
		self._project.UpdateDetailsFromPyPIJSON({
			"info":     {"project_url": "https://index.org/project/"},
			"releases": {"1.0.0": [file], "2.0.0": [file]}
		})

	def _download(self, broken: Nullable[dict[str, Any]]) -> None:
		"""Download the details of both releases; release 1.0.0 answers with ``broken``."""
		valid = {"info": {"provides_extra": None, "requires_dist": None}}
		responses = {"project/1.0.0/json": broken, "project/2.0.0/json": valid}

		with patch("pyTooling.Dependency.Python.ClientSession", lambda **_: _Session(responses)):
			self._project.DownloadReleaseDetails()

	def test_BrokenRequirement_Collected(self) -> None:
		"""The warning is collected and the release is kept."""
		with WarningCollector() as warnings:
			self._download({"info": {"provides_extra": [], "requires_dist": ['lxml >= 6.1; extra == "xml"']}})

		self.assertEqual(1, len([warning for warning in warnings if isinstance(warning, UndeclaredExtraMarkerWarning)]))
		self.assertEqual(0, len([warning for warning in warnings if isinstance(warning, ReleaseDetailsWarning)]))
		self.assertSetEqual({"1.0.0", "2.0.0"}, {str(version) for version in self._project.Releases})

	def test_BrokenRequirement_Uncollected(self) -> None:
		"""Without a collector, the non-critical warning is dropped and both releases are kept."""
		self._download({"info": {"provides_extra": [], "requires_dist": ['lxml >= 6.1; extra == "xml"']}})

		self.assertSetEqual({"1.0.0", "2.0.0"}, {str(version) for version in self._project.Releases})

	def test_DownloadFailed_Collected(self) -> None:
		"""The warning is collected and the release is dropped."""
		with WarningCollector() as warnings:
			self._download(None)

		dropped = [warning for warning in warnings if isinstance(warning, ReleaseDetailsWarning)]
		self.assertEqual(1, len(dropped))
		self.assertIsInstance(dropped[0].__cause__, ConnectionError)
		self.assertEqual(["2.0.0"], [str(version) for version in self._project.Releases])

	def test_DownloadFailed_Uncollected(self) -> None:
		"""Without a collector, the warning raises an :exc:`~pyTooling.Warning.UnhandledCriticalWarningError`."""
		with self.assertRaises(UnhandledCriticalWarningError) as context:
			self._download(None)

		warning = context.exception.__cause__
		self.assertIsInstance(warning, ReleaseDetailsWarning)
		self.assertIsInstance(warning.__cause__, ConnectionError)


class ProjectReleases(Testcase):
	"""How UpdateDetailsFromPyPIJSON fills a project with its releases."""

	@staticmethod
	def _project() -> Project:
		graph = PythonPackageDependencyGraph("graph")
		index = PythonPackageIndex("index", "https://index.org/", "https://api.index.org/v4/", graph=graph)

		return Project("project", "https://index.org/project/", index=index)

	@staticmethod
	def _json(*versions: str) -> dict:
		releases = {}
		for version in versions:
			releases[version] = [{
				"filename":             f"project-{version}.tar.gz",
				"url":                  f"https://files.index.org/project-{version}.tar.gz",
				"upload_time_iso_8601": "2026-01-01T00:00:00.000000Z"
			}]

		return {"info": {"project_url": "https://index.org/project/"}, "releases": releases}

	def test_UnsupportedVersion(self) -> None:
		"""A release whose version can't be parsed is skipped and reported as a critical warning."""
		project = self._project()

		with WarningCollector() as collector:
			project.UpdateDetailsFromPyPIJSON(self._json("1.0.0", "2.0b1pre"))

		self.assertEqual(1, len(collector))

		warning = collector[0]
		self.assertIsInstance(warning, UnsupportedVersionWarning)
		self.assertEqual("Skipping release '2.0b1pre' of package 'project': version format isn't supported.", str(warning))
		self.assertEqual("project", warning.ProjectName)
		self.assertEqual("2.0b1pre", warning.Version)
		self.assertIsInstance(warning.__cause__, ValueError)
		self.assertEqual([PythonVersion.Parse("1.0.0")], list(project.Releases))

	def test_UnsupportedVersion_Uncollected(self) -> None:
		"""Without a collector, the critical warning stops filling the project."""
		project = self._project()

		with self.assertRaises(UnhandledCriticalWarningError) as context:
			project.UpdateDetailsFromPyPIJSON(self._json("1.0.0", "2.0b1pre"))

		self.assertEqual(
			"Unhandled Critical Warning: Skipping release '2.0b1pre' of package 'project': version format isn't "
			"supported.",
			str(context.exception)
		)
		self.assertIsInstance(context.exception.__cause__, UnsupportedVersionWarning)

	def test_YearLetter(self) -> None:
		"""Releases named by a year and a letter, like pytz' until 2013, are year-release versions, sorted with the rest."""
		project = self._project()

		with WarningCollector() as collector:
			project.UpdateDetailsFromPyPIJSON(
				self._json("2023.3", "2004a", "2013.6", "2004b.2", "2005r", "2013d", "2023.3.post1")
			)

		self.assertEqual(0, len(collector))
		self.assertEqual(
			["2023.3.post1", "2023.3", "2013.6", "2013d", "2005r", "2004b.2", "2004a"],
			[str(version) for version in project.Releases]
		)

	def test_YearLetter_NoPEP440(self) -> None:
		"""Letters a PEP 440 parser reads as a release level or a post-release are a release's ordinal within the year."""
		project = self._project()
		project.UpdateDetailsFromPyPIJSON(self._json("2004a", "2004b.2", "2011c", "2005r", "2013d"))

		for version in project.Releases:
			with self.subTest(version=str(version)):
				self.assertIsInstance(version, YearReleaseVersion)
				self.assertNotEqual("", version.Letter)
				self.assertIs(ReleaseLevel.Final, version.ReleaseLevel)
				self.assertNotIn(Parts.Post, version.Parts)

		self.assertEqual(
			[(2013, 4, 0), (2011, 3, 0), (2005, 18, 0), (2004, 2, 2), (2004, 1, 0)],
			[(version.Year, version.Release, version.Build) for version in project.Releases]
		)

	def test_YearLetter_Uncollected(self) -> None:
		"""A year-letter release isn't skipped, so it raises no warning, also without a collector."""
		project = self._project()
		project.UpdateDetailsFromPyPIJSON(self._json("2013d", "2013.6"))

		self.assertEqual(["2013.6", "2013d"], [str(version) for version in project.Releases])

	def test_YearLetter_Endpoint(self) -> None:
		"""A year-letter release asks the index for its details in its published spelling."""
		project = self._project()
		project.UpdateDetailsFromPyPIJSON(self._json("2004b.2"))

		self.assertEqual("project/2004b.2/json", project.Releases[YearReleaseVersion(2004, 2, 2)]._GetPyPIEndpoint())

	def test_UnsupportedVersionWarning_MessageOnly(self) -> None:
		"""The project's name and the version are required: creating the warning with a message only is a 'TypeError'."""
		with self.assertRaises(TypeError) as context:
			_ = UnsupportedVersionWarning("Skipping release '2004d' of package 'pytz'.")

		self.assertIn("'projectName'", str(context.exception))
		self.assertIn("'version'", str(context.exception))


class ProjectURLs(Testcase):
	"""How a release's project URLs are resolved from the free-text ``project_urls`` mapping."""

	@staticmethod
	def _project(overrides: Nullable[LicenseOverrides] = None) -> Project:
		graph = PythonPackageDependencyGraph("graph")
		index = PythonPackageIndex("index", "https://index.org/", "https://api.index.org/v4/", graph=graph,
		                           licenseOverrides=overrides)

		return Project("project", "https://index.org/project/", index=index)

	def _release(self, project: Nullable[Project] = None, version: str = "v1.0.0") -> Release:
		# 'Package.__len__' is its version count, so a project without versions is falsy - test 'is None' instead.
		return Release(PythonVersion.Parse(version), datetime.now(),
		               project=project if project is not None else self._project())

	@staticmethod
	def _resolve(release: Release, **info) -> None:
		with WarningCollector(handler=lambda warning: False):
			release.UpdateDetailsFromPyPIJSON(
				{"info": {"provides_extra": None, "requires_dist": None, **info}}
			)

	def test_EveryURLIsResolved(self) -> None:
		release = self._release()
		self._resolve(release, project_urls={
			"Source Code":   "https://github.com/org/project",
			"Documentation": "https://project.readthedocs.io",
			"Bug Tracker":   "https://github.com/org/project/issues",
			"Changelog":     "https://github.com/org/project/blob/main/CHANGELOG.md",
			"Homepage":      "https://project.org",
		})

		self.assertEqual("https://github.com/org/project", str(release.RepositoryURL))
		self.assertEqual("https://project.readthedocs.io", str(release.DocumentationURL))
		self.assertEqual("https://github.com/org/project/issues", str(release.IssueTrackerURL))
		self.assertEqual("https://github.com/org/project/blob/main/CHANGELOG.md", str(release.ChangelogURL))
		self.assertEqual("https://project.org", str(release.ProjectURL))

	def test_KeysAreMatchedCaseInsensitively(self) -> None:
		"""``project_urls`` keys are free text, so the spelling of the key can't be relied on."""
		release = self._release()
		self._resolve(release, project_urls={"  SOURCE  ": "https://github.com/org/project"})

		self.assertEqual("https://github.com/org/project", str(release.RepositoryURL))

	def test_TheMostSpecificAliasWins(self) -> None:
		"""A project naming both, ``Source Code`` is the more specific statement."""
		release = self._release()
		self._resolve(release, project_urls={
			"GitHub":      "https://github.com/org/mirror",
			"Source Code": "https://github.com/org/project",
		})

		self.assertEqual("https://github.com/org/project", str(release.RepositoryURL))

	def test_HomePageIsTheFallbackForTheHomepage(self) -> None:
		"""The legacy ``home_page`` field answers when ``project_urls`` names no homepage."""
		release = self._release()
		self._resolve(release, home_page="https://project.org")

		self.assertEqual("https://project.org", str(release.ProjectURL))

	def test_TheHomepageIsTheLastResortForTheRepository(self) -> None:
		"""A package index has no repository field, so an unnamed repository falls back to the homepage."""
		release = self._release()
		self._resolve(release, home_page="https://project.org")

		self.assertEqual("https://project.org", str(release.RepositoryURL))

	def test_NothingPublishedLeavesThemUnknown(self) -> None:
		release = self._release()
		self._resolve(release)

		self.assertIsNone(release.RepositoryURL)
		self.assertIsNone(release.DocumentationURL)
		self.assertIsNone(release.IssueTrackerURL)
		self.assertIsNone(release.ChangelogURL)
		self.assertIsNone(release.ProjectURL)

	def test_AnOverriddenRepositoryWins(self) -> None:
		overrides = LicenseOverrides.FromDictionary({"project": {"repository": "https://forge.org/org/project"}})
		release = self._release(self._project(overrides))
		self._resolve(release, project_urls={"Source": "https://github.com/org/project"})

		self.assertEqual("https://forge.org/org/project", str(release.RepositoryURL))

	def test_AnOverriddenRepositoryWins_PerVersion(self) -> None:
		"""A repository stated for a range of versions reaches the releases in that range, with its justification."""
		overrides = LicenseOverrides.FromDictionary({
			"project <2.0":  {"repository": "https://old.forge/project", "justification": "Before the move."},
			"project >=2.0": {"repository": "https://new.forge/project", "justification": "After the move."}
		})
		project = self._project(overrides)
		old =     self._release(project, "v1.5.0")
		new =     self._release(project, "v2.1.0")

		self._resolve(old)
		self._resolve(new)

		self.assertEqual("https://old.forge/project", str(old.RepositoryURL))
		self.assertEqual("https://new.forge/project", str(new.RepositoryURL))
		self.assertEqual("Before the move.", old.RepositoryJustification)
		self.assertEqual("After the move.", new.RepositoryJustification)

	def test_Override_RepositoryJustification(self) -> None:
		"""A justification stated beside the repository is kept by the release the repository is stated for."""
		overrides = LicenseOverrides.FromDictionary({
			"project": {"repository": "https://forge.org/org/project", "justification": "Publishes no source URL."}
		})
		release = self._release(self._project(overrides))
		self._resolve(release, project_urls={"Source": "https://github.com/org/project"})

		self.assertEqual("Publishes no source URL.", release.RepositoryJustification)

	def test_Override_RepositoryJustification_None(self) -> None:
		"""A published repository, or a stated one without a justification, has none."""
		overrides =  LicenseOverrides.FromDictionary({"project": {"repository": "https://forge.org/org/project"}})
		overridden = self._release(self._project(overrides))
		published =  self._release()

		self._resolve(overridden)
		self._resolve(published, project_urls={"Source": "https://github.com/org/project"})

		self.assertIsNone(overridden.RepositoryJustification)
		self.assertIsNone(published.RepositoryJustification)

	def test_Override_RepositoryJustification_LicenseOnly(self) -> None:
		"""An entry stating only a license justifies the license, not the repository the index published."""
		overrides = LicenseOverrides.FromDictionary({
			"project": {"license": "MIT", "justification": "Only the classifier 'MIT License'."}
		})
		release = self._release(self._project(overrides))
		self._resolve(release, project_urls={"Source": "https://github.com/org/project"})

		self.assertIsNone(release.RepositoryJustification)

	def test_Override_RepositoryJustification_Mirror(self) -> None:
		"""The package answers with its latest version's justification, beside its latest version's repository."""
		overrides = LicenseOverrides.FromDictionary({
			"project": {"repository": "https://forge.org/org/project", "justification": "Publishes no source URL."}
		})
		project = self._project(overrides)
		self._resolve(self._release(project))

		self.assertEqual("https://forge.org/org/project", str(project.RepositoryURL))
		self.assertEqual("Publishes no source URL.", project.RepositoryJustification)

	def test_Override_RepositoryJustification_NoVersion(self) -> None:
		"""A package without versions has no repository, so it has no justification either."""
		project = self._project()

		self.assertIsNone(project.RepositoryJustification)

	def test_AURLCanMoveBetweenReleases(self) -> None:
		"""The reason these live on the release: a project that migrates forge has two different answers."""
		project = self._project()
		old = self._release(project, "v1.0.0")
		new = self._release(project, "v2.0.0")

		self._resolve(old, project_urls={"Source": "https://sourceforge.net/p/project"})
		self._resolve(new, project_urls={"Source": "https://github.com/org/project"})

		self.assertEqual("https://sourceforge.net/p/project", str(old.RepositoryURL))
		self.assertEqual("https://github.com/org/project", str(new.RepositoryURL))

	def test_ThePackageMirrorsItsLatestVersion(self) -> None:
		"""A package answers for the current state of the project, which is what its newest release says."""
		project = self._project()
		# Versions are held newest-first; 'SortVersions' would establish that, but on a Project it walks the lazy
		# loader and downloads, so the order is set up by inserting the newest release first.
		new = self._release(project, "v2.0.0")
		old = self._release(project, "v1.0.0")

		self._resolve(old, project_urls={"Source": "https://sourceforge.net/p/project"})
		self._resolve(new, project_urls={
			"Source":        "https://github.com/org/project",
			"Documentation": "https://project.readthedocs.io",
		})

		self.assertIs(new, project.LatestVersion)
		self.assertEqual("https://github.com/org/project", str(project.RepositoryURL))
		self.assertEqual("https://project.readthedocs.io", str(project.DocumentationURL))

	def test_APackageWithoutVersionsHasNoURLs(self) -> None:
		project = self._project()

		self.assertIsNone(project.LatestVersion)
		self.assertIsNone(project.RepositoryURL)
		self.assertIsNone(project.DocumentationURL)

	def test_UnknownIsNotPublished(self) -> None:
		"""distutils wrote ``UNKNOWN`` for a field not given, e.g. ``ordereddict`` 1.1 on PyPI."""
		release = self._release()
		with WarningCollector(handler=lambda warning: False) as collector:
			release.UpdateDetailsFromPyPIJSON({"info": {
				"provides_extra": None,
				"requires_dist":  None,
				"home_page":      "UNKNOWN",
				"project_urls":   {"Download": "UNKNOWN", "Homepage": "UNKNOWN", "Documentation": ""}
			}})

		self.assertIsNone(release.ProjectURL)
		self.assertIsNone(release.RepositoryURL)
		self.assertIsNone(release.DocumentationURL)
		self.assertEqual([], [warning for warning in collector.Warnings if isinstance(warning, UnparsableURLWarning)])

	def test_SomethingThatIsNotAURL(self) -> None:
		"""A value that isn't a URL is reported, and the release has no such URL."""
		release = self._release()
		with WarningCollector(handler=lambda warning: False) as collector:
			release.UpdateDetailsFromPyPIJSON({"info": {
				"provides_extra": None,
				"requires_dist":  None,
				"project_urls":   {"Documentation": "project.readthedocs.io"}
			}})

		self.assertIsNone(release.DocumentationURL)

		warnings = [warning for warning in collector.Warnings if isinstance(warning, UnparsableURLWarning)]
		self.assertEqual(1, len(warnings))
		self.assertEqual("URL 'documentation' of 'project' v1.0.0 isn't a URL.", str(warnings[0]))
		self.assertEqual("project", warnings[0].ProjectName)
		self.assertEqual(release.Version, warnings[0].Version)
		self.assertIn("Got value 'project.readthedocs.io'.", warnings[0].__notes__)

	def test_Password(self) -> None:
		"""The warning's note shows ``***`` instead of a password in the value."""
		release = self._release()
		with WarningCollector(handler=lambda warning: False) as collector:
			release.UpdateDetailsFromPyPIJSON({"info": {
				"provides_extra": None,
				"requires_dist":  None,
				"project_urls":   {"Documentation": "https://user:secret@example.org:x/"}
			}})

		warnings = [warning for warning in collector.Warnings if isinstance(warning, UnparsableURLWarning)]
		self.assertEqual(1, len(warnings))
		self.assertIn("Got value 'https://user:***@example.org:x/'.", warnings[0].__notes__)

	def test_TheNextAliasAnswers(self) -> None:
		"""A homepage that isn't a URL leaves the homepage to ``home_page``."""
		release = self._release()
		self._resolve(release, project_urls={"Homepage": "UNKNOWN"}, home_page="https://project.org")

		self.assertEqual("https://project.org", str(release.ProjectURL))

	def test_UnparsableURLWarningIsNotCritical(self) -> None:
		"""Without a collector, the release is resolved and the warning is dropped."""
		release = self._release()
		release.UpdateDetailsFromPyPIJSON({"info": {"provides_extra": None, "requires_dist": None, "home_page": "x"}})

		self.assertIsNone(release.ProjectURL)
		self.assertFalse(issubclass(UnparsableURLWarning, CriticalWarning))


class Licenses(Testcase):
	"""How a release's license is resolved from what a package index publishes."""

	@staticmethod
	def _release(overrides: Nullable[LicenseOverrides] = None, version: str = "v1.0.0") -> Release:
		graph = PythonPackageDependencyGraph("graph")
		index = PythonPackageIndex("index", "https://index.org/", "https://api.index.org/v4/", graph=graph,
		                           licenseOverrides=overrides)
		project = Project("project", "https://index.org/project/", index=index)

		return Release(PythonVersion.Parse(version), datetime.now(), project=project)

	@staticmethod
	def _json(**info) -> dict:
		return {"info": {"provides_extra": None, "requires_dist": None, **info}}

	def _resolve(self, release: Release, json: dict) -> list:
		with WarningCollector(handler=lambda warning: False) as collector:
			release.UpdateDetailsFromPyPIJSON(json)

		return [warning for warning in collector.Warnings if isinstance(warning, UnknownLicenseWarning)]

	def test_LicenseExpression(self) -> None:
		"""``license_expression`` is an SPDX expression by definition, so it is trusted first."""
		release = self._release()

		self.assertEqual([], self._resolve(release, self._json(license_expression="BSD-2-Clause")))
		self.assertEqual(["BSD-2-Clause"], [lic.Identifier for lic in release.Licenses])
		self.assertEqual("BSD-2-Clause", release.PublishedLicense)
		self.assertIsInstance(release.LicenseExpression, SPDXLicense)
		self.assertEqual("BSD-2-Clause", str(release.LicenseExpression))

	def test_LicenseExpression_Choice(self) -> None:
		"""``A OR B`` offers a choice, and both licenses are reported - the metadata doesn't say which applies."""
		release = self._release()

		self.assertEqual([], self._resolve(release, self._json(license_expression="Apache-2.0 OR BSD-2-Clause")))
		self.assertEqual(["Apache-2.0", "BSD-2-Clause"], [lic.Identifier for lic in release.Licenses])

	def test_LicenseExpression_Conjunction(self) -> None:
		"""``A AND B`` requires both licenses."""
		release = self._release()

		self.assertEqual([], self._resolve(release, self._json(license_expression="Apache-2.0 AND MIT")))
		self.assertEqual(["Apache-2.0", "MIT"], [lic.Identifier for lic in release.Licenses])

	def test_LicenseExpression_WithException(self) -> None:
		"""``WITH`` names a license exception, which the expression keeps and :attr:`Licenses` does not report."""
		release = self._release()

		self.assertEqual([], self._resolve(release, self._json(license_expression="Apache-2.0 WITH LLVM-exception")))
		self.assertEqual(["Apache-2.0"], [lic.Identifier for lic in release.Licenses])
		self.assertIsInstance(release.LicenseExpression, WithOperator)
		self.assertEqual("Apache-2.0 WITH LLVM-exception", str(release.LicenseExpression))

	def test_LicenseExpression_Unknown(self) -> None:
		"""An expression naming a license SPDX doesn't define stays unresolved, but is still reported verbatim."""
		release = self._release()
		warnings = self._resolve(release, self._json(license_expression="Definitely-Not-A-License"))

		self.assertEqual(1, len(warnings))
		self.assertEqual("project", warnings[0].ProjectName)
		self.assertIs(release.Version, warnings[0].Version)
		self.assertEqual(["NOASSERTION"], [lic.Identifier for lic in release.Licenses])
		self.assertIsInstance(release.LicenseExpression, UnknownLicense)
		self.assertEqual("Definitely-Not-A-License", release.PublishedLicense)

	def test_ThePublishedTextIsStoredOnce(self) -> None:
		"""There is one home for it: the expression's ``OriginalText``. ``PackageVersion`` keeps no copy."""
		release = self._release()

		self.assertEqual([], self._resolve(release, self._json(license_expression="Apache-2.0 OR MIT")))
		self.assertFalse(hasattr(release, "_publishedLicense"))
		self.assertEqual("Apache-2.0 OR MIT", release.LicenseExpression.OriginalText)
		self.assertEqual("Apache-2.0 OR MIT", release.PublishedLicense)

	def test_ThePublishedTextIsNotTheRenderedOne(self) -> None:
		"""``str()`` renders canonically, so the tree can't stand in for what was published."""
		release = self._release()

		self.assertEqual([], self._resolve(release, self._json(license_expression="Apache-2.0 or MIT")))
		self.assertEqual("Apache-2.0 or MIT", release.PublishedLicense)
		self.assertEqual("Apache-2.0 OR MIT", str(release.LicenseExpression))

	def test_AnUnparsedPublicationIsHeldOnTheExpression(self) -> None:
		"""Nothing parsed, so an 'UnknownLicense' is built - and it carries the text that didn't parse."""
		release = self._release()

		self._resolve(release, self._json(license="MIT License"))

		self.assertIsInstance(release.LicenseExpression, UnknownLicense)
		self.assertIs(LicenseAbsence.NoAssertion, release.LicenseExpression.Absence)
		self.assertEqual("MIT License", release.LicenseExpression.OriginalText)
		self.assertEqual("MIT License", release.PublishedLicense)

	def test_ALicenseReferenceIsReportedWithTheRest(self) -> None:
		"""``LicenseRef-`` names a license SPDX doesn't know; it is still a license the version is published under."""
		release = self._release()

		self.assertEqual([], self._resolve(release, self._json(license_expression="MIT AND LicenseRef-Proprietary")))
		self.assertEqual(["MIT", "LicenseRef-Proprietary"], [lic.Identifier for lic in release.Licenses])

	def test_ALicenseReferenceCarriesNoLicenseObject(self) -> None:
		"""Which is why both kinds are a 'BaseLicense' - only the SPDX one reaches a 'License'."""
		release = self._release()

		self._resolve(release, self._json(license_expression="MIT AND LicenseRef-Proprietary"))
		spdxLicense, reference = release.Licenses

		self.assertIsInstance(spdxLicense, SPDXLicense)
		self.assertIsInstance(reference, LicenseReference)
		self.assertEqual("MIT", spdxLicense.License.SPDXIdentifier)
		self.assertEqual("Proprietary", reference.LicenseIdentifier)
		self.assertFalse(hasattr(reference, "License"))

	def test_ALicenseExceptionIsNotALicense(self) -> None:
		"""The right operand of ``WITH`` is not a 'BaseLicense', so it is not reported as one."""
		release = self._release()

		self._resolve(release, self._json(license_expression="Apache-2.0 WITH LLVM-exception"))

		self.assertEqual(["Apache-2.0"], [lic.Identifier for lic in release.Licenses])

	def test_ProprietaryClassifier(self) -> None:
		"""SPDX can't name a license that isn't published, so the classifier builds a node instead of parsing one."""
		release = self._release()
		warnings = self._resolve(release, self._json(classifiers=["License :: Other/Proprietary License"]))

		self.assertEqual([], warnings)
		self.assertIsInstance(release.LicenseExpression, ProprietaryLicense)
		self.assertEqual(["LicenseRef-Proprietary"], [lic.Identifier for lic in release.Licenses])

	def test_ProprietaryClassifierIsWhatIsReportedAsPublished(self) -> None:
		"""Nothing was parsed, so the expression holds no source text and the classifier is what was published."""
		release = self._release()

		self._resolve(release, self._json(classifiers=["License :: Other/Proprietary License"]))

		self.assertEqual("License :: Other/Proprietary License", release.LicenseExpression.OriginalText)
		self.assertEqual("License :: Other/Proprietary License", release.PublishedLicense)

	def test_PublicDomainClassifier(self) -> None:
		"""SPDX has no identifier for the public domain, so the classifier builds a node instead of parsing one."""
		release =  self._release()
		warnings = self._resolve(release, self._json(classifiers=["License :: Public Domain"]))

		self.assertEqual([], warnings)
		self.assertIsInstance(release.LicenseExpression, PublicDomain)
		self.assertEqual(["LicenseRef-Public-Domain"], [lic.Identifier for lic in release.Licenses])
		self.assertEqual("License :: Public Domain", release.PublishedLicense)

	def test_NoAssertionResolvesButStillWarns(self) -> None:
		"""The *statement* resolved; the license is still unknown, which is what the warning lists."""
		release = self._release()
		warnings = self._resolve(release, self._json(license_expression="NOASSERTION"))

		self.assertEqual(1, len(warnings))
		self.assertIsInstance(release.LicenseExpression, UnknownLicense)
		self.assertIs(LicenseAbsence.NoAssertion, release.LicenseExpression.Absence)
		self.assertEqual("NOASSERTION", release.PublishedLicense)

	def test_AnAbsentLicenseIsReportedAsOne(self) -> None:
		"""It is a 'BaseLicense', so 'Licenses' carries it. Both routes give the same node; the text tells them apart."""
		stated, unresolved = self._release(), self._release()

		self._resolve(stated, self._json(license_expression="NOASSERTION"))
		self._resolve(unresolved, self._json(license="MIT License"))

		self.assertEqual(["NOASSERTION"], [lic.Identifier for lic in stated.Licenses])
		self.assertEqual(["NOASSERTION"], [lic.Identifier for lic in unresolved.Licenses])
		self.assertEqual("NOASSERTION", stated.PublishedLicense)
		self.assertEqual("MIT License", unresolved.PublishedLicense)

	def test_NoneResolvesButStillWarns(self) -> None:
		release = self._release()
		warnings = self._resolve(release, self._json(license_expression="NONE"))

		self.assertEqual(1, len(warnings))
		self.assertIs(LicenseAbsence.NoLicense, release.LicenseExpression.Absence)

	def test_LicenseField_Identifier(self) -> None:
		"""The legacy ``license`` field resolves when it holds an identifier."""
		release = self._release()

		self.assertEqual([], self._resolve(release, self._json(license="MIT")))
		self.assertEqual(["MIT"], [lic.Identifier for lic in release.Licenses])

	def test_LicenseField_Name(self) -> None:
		"""``'MIT License'`` is a name, not an identifier, so it doesn't resolve and has to be stated by hand."""
		release = self._release()
		warnings = self._resolve(release, self._json(license="MIT License"))

		self.assertEqual(1, len(warnings))
		self.assertEqual(["NOASSERTION"], [lic.Identifier for lic in release.Licenses])
		self.assertIsInstance(release.LicenseExpression, UnknownLicense)
		self.assertEqual("MIT License", release.PublishedLicense)

	def test_LicenseField_FullText(self) -> None:
		"""A ``license`` field holding the license's full text is not an identifier and isn't treated as one."""
		release = self._release()
		fullText = "Permission is hereby granted, free of charge, to any person obtaining a copy of this software"
		warnings = self._resolve(
			release, self._json(license=fullText, classifiers=["License :: OSI Approved :: MIT License"])
		)

		self.assertEqual([], warnings)
		self.assertEqual(["MIT"], [lic.Identifier for lic in release.Licenses])

	def test_Classifier(self) -> None:
		"""A classifier meaning exactly one license resolves."""
		release = self._release()
		warnings = self._resolve(release, self._json(classifiers=["Programming Language :: Python",
		                                                          "License :: OSI Approved :: Apache Software License"]))

		self.assertEqual([], warnings)
		self.assertEqual(["Apache-2.0"], [lic.Identifier for lic in release.Licenses])

	def test_Classifier_Ambiguous(self) -> None:
		"""``License :: OSI Approved :: BSD License`` means either BSD-2-Clause or BSD-3-Clause, so it is not guessed."""
		release = self._release()
		warnings = self._resolve(release, self._json(classifiers=["License :: OSI Approved :: BSD License"]))

		self.assertEqual(1, len(warnings))
		self.assertEqual(["NOASSERTION"], [lic.Identifier for lic in release.Licenses])
		self.assertIn("classifier: License :: OSI Approved :: BSD License", warnings[0].__notes__)

	def test_NoLicenseInformation(self) -> None:
		"""A release publishing nothing at all is reported, so the override file gets written."""
		release = self._release()
		warnings = self._resolve(release, self._json())

		self.assertEqual(1, len(warnings))
		self.assertIsInstance(release.LicenseExpression, UnknownLicense)
		self.assertEqual("", release.PublishedLicense)
		self.assertEqual(["The package index published no license information."], warnings[0].__notes__)

	def test_Override_WinsOverEverything(self) -> None:
		"""An explicit statement beats the published metadata, however well-formed that is."""
		overrides = LicenseOverrides.FromDictionary({"project": {"license": "BSD-3-Clause"}})
		release = self._release(overrides)

		self.assertEqual([], self._resolve(release, self._json(license_expression="BSD-2-Clause")))
		self.assertEqual(["BSD-3-Clause"], [lic.Identifier for lic in release.Licenses])

	def test_Override_PerVersion(self) -> None:
		"""A package that relicensed has one license before the switch and another after it."""
		overrides = LicenseOverrides.FromDictionary({
			"project >=2.0": {"license": "Apache-2.0"},
			"project <2.0":  {"license": "MIT"},
		})

		old = self._release(overrides, "v1.5.0")
		new = self._release(overrides, "v2.1.0")

		self.assertEqual([], self._resolve(old, self._json()))
		self.assertEqual([], self._resolve(new, self._json()))
		self.assertEqual(["MIT"], [lic.Identifier for lic in old.Licenses])
		self.assertEqual(["Apache-2.0"], [lic.Identifier for lic in new.Licenses])

	def test_Override_LicenseURL(self) -> None:
		"""A package index has no field for the license's text, so its URL only comes from an override."""
		overrides = LicenseOverrides.FromDictionary({
			"project": {"license": "MIT", "licenseURL": "https://example.org/LICENSE.txt"}
		})
		release = self._release(overrides)

		self._resolve(release, self._json())

		self.assertEqual("https://example.org/LICENSE.txt", str(release.LicenseURL))

	def test_Override_LicenseURL_PerVersion(self) -> None:
		"""A license URL stated for a range of versions reaches the releases in that range."""
		overrides = LicenseOverrides.FromDictionary({
			"project <2.0":  {"license": "MIT",        "licenseURL": "https://example.org/1.x/LICENSE.txt"},
			"project >=2.0": {"license": "Apache-2.0", "licenseURL": "https://example.org/2.x/LICENSE.txt"}
		})
		old = self._release(overrides, "v1.5.0")
		new = self._release(overrides, "v2.1.0")

		self._resolve(old, self._json())
		self._resolve(new, self._json())

		self.assertEqual("https://example.org/1.x/LICENSE.txt", str(old.LicenseURL))
		self.assertEqual("https://example.org/2.x/LICENSE.txt", str(new.LicenseURL))

	def test_Override_LicenseJustification(self) -> None:
		"""A justification stated beside the override is kept by the release the override resolves."""
		overrides = LicenseOverrides.FromDictionary({
			"project": {"license": "BSD-3-Clause", "justification": "Only the classifier 'BSD License'."}
		})
		release = self._release(overrides)

		self._resolve(release, self._json())

		self.assertEqual("Only the classifier 'BSD License'.", release.LicenseJustification)

	def test_Override_LicenseJustification_PerVersion(self) -> None:
		"""The justification belongs to the key the release's license is read from."""
		overrides = LicenseOverrides.FromDictionary({
			"project >=2.0": {"license": "Apache-2.0", "justification": "Relicensed in 2.0."},
			"project <2.0":  {"license": "MIT",        "justification": "Only the classifier 'MIT License'."},
		})
		old = self._release(overrides, "v1.5.0")
		new = self._release(overrides, "v2.1.0")

		self._resolve(old, self._json())
		self._resolve(new, self._json())

		self.assertEqual("Only the classifier 'MIT License'.", old.LicenseJustification)
		self.assertEqual("Relicensed in 2.0.", new.LicenseJustification)

	def test_Override_LicenseJustification_None(self) -> None:
		"""Without an override, or without a justification beside it, a release has none."""
		overrides =  LicenseOverrides.FromDictionary({"project": {"license": "MIT"}})
		overridden = self._release(overrides)
		published =  self._release()

		self._resolve(overridden, self._json())
		self._resolve(published, self._json(license_expression="MIT"))

		self.assertIsNone(overridden.LicenseJustification)
		self.assertIsNone(published.LicenseJustification)

	def test_Override_LicenseJustification_Rejected(self) -> None:
		"""A rejected override leaves the license unknown, so its justification justifies nothing shown."""
		overrides = LicenseOverrides.FromDictionary({
			"project": {"license": "BSD-2-Clause-Patent", "justification": "Only the classifier 'BSD License'."}
		})
		release = self._release(overrides)

		self._resolve(release, self._json())

		self.assertIsNone(release.LicenseJustification)

	def test_Override_LicenseJustification_RepositoryOnly(self) -> None:
		"""An entry stating only a repository justifies the repository, not the license the index published."""
		overrides = LicenseOverrides.FromDictionary({
			"project": {"repository": "https://forge.org/org/project", "justification": "Docs only."}
		})
		release = self._release(overrides)

		self._resolve(release, self._json(license_expression="MIT"))

		self.assertIsNone(release.LicenseJustification)
		self.assertEqual("Docs only.", release.RepositoryJustification)

	def test_Override_Finding(self) -> None:
		"""A finding stated beside the override is kept by the release the override resolves."""
		overrides = LicenseOverrides.FromDictionary({
			"project": {"license": "BSD-3-Clause", "finding": "LICENSE.txt rewords the third clause."}
		})
		release = self._release(overrides)

		self._resolve(release, self._json())

		self.assertEqual("LICENSE.txt rewords the third clause.", release.Finding)

	def test_Override_Finding_None(self) -> None:
		"""Without an override, or without a finding beside it, a release has none."""
		overrides =  LicenseOverrides.FromDictionary({"project": {"license": "MIT"}})
		overridden = self._release(overrides)
		published =  self._release()

		self._resolve(overridden, self._json())
		self._resolve(published, self._json(license_expression="MIT"))

		self.assertIsNone(overridden.Finding)
		self.assertIsNone(published.Finding)

	def test_Override_Finding_Rejected(self) -> None:
		"""A rejected override leaves the license unknown, so its finding is no caveat on anything shown."""
		overrides = LicenseOverrides.FromDictionary({
			"project": {"license": "BSD-2-Clause-Patent", "finding": "A caveat on a statement nobody reads."}
		})
		release = self._release(overrides)

		self._resolve(release, self._json())

		self.assertIsNone(release.Finding)

	def test_Override_Rejected(self) -> None:
		"""An override that doesn't parse is reported with its statement, not as unpublished metadata."""
		overrides = LicenseOverrides.FromDictionary({"project": {"license": "BSD-2-Clause-Patent"}})
		release =   self._release(overrides)
		warnings =  self._resolve(release, self._json(license_expression="BSD-2-Clause"))

		self.assertEqual(1, len(warnings))
		self.assertIsInstance(release.LicenseExpression, UnknownLicense)
		self.assertEqual("BSD-2-Clause-Patent", release.PublishedLicense)
		self.assertEqual(
			[
				"'BSD-2-Clause-Patent', stated by the license overrides, "
				"isn't a license expression 'pyTooling.Licensing' knows."
			],
			warnings[0].__notes__
		)

	def test_Override_RejectedNamesItsFile(self) -> None:
		"""Read from a file, the warning names the file to correct."""
		with TemporaryDirectory() as directory:
			path = Path(directory) / "overrides.yml"
			path.write_text(
				'version: "0.1"\nanalysedAt: 2026-09-04\npackages:\n  project:\n    license: BSD-2-Clause-Patent\n',
				encoding="utf-8"
			)
			overrides = LicenseOverrides.FromFile(path)

		release = self._release(overrides)
		warnings = self._resolve(release, self._json())

		self.assertEqual(path, overrides.Path)
		self.assertEqual(1, len(warnings))
		self.assertEqual(
			[
				f"'BSD-2-Clause-Patent', stated by the license override file '{path}', "
				"isn't a license expression 'pyTooling.Licensing' knows."
			],
			warnings[0].__notes__
		)

	def test_Override_Rejected_Combined(self) -> None:
		"""Combined, the warning names the file the statement was read from, not the last file combined."""
		with TemporaryDirectory() as directory:
			sharedPath = Path(directory) / "shared.yml"
			ownPath =    Path(directory) / "own.yml"
			sharedPath.write_text(
				'version: "0.1"\nanalysedAt: 2026-09-04\npackages:\n  project:\n    license: BSD-2-Clause-Patent\n',
				encoding="utf-8"
			)
			ownPath.write_text(
				'version: "0.1"\nanalysedAt: 2026-10-04\npackages:\n  other:\n    license: MIT\n',
				encoding="utf-8"
			)
			shared = LicenseOverrides.FromFile(sharedPath)
			own =    LicenseOverrides.FromFile(ownPath)

		release =  self._release(LicenseOverrides.Combine((shared, own)))
		warnings = self._resolve(release, self._json())

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			[
				f"'BSD-2-Clause-Patent', stated by the license override file '{sharedPath}', "
				"isn't a license expression 'pyTooling.Licensing' knows."
			],
			warnings[0].__notes__
		)

	def test_Override_Rejected_URL(self) -> None:
		"""Fetched, the warning names the URL to correct."""
		url =       URL.Parse("https://example.org/overrides.yaml")
		overrides = LicenseOverrides.FromDictionary({"project": {"license": "BSD-2-Clause-Patent"}}, url=url)
		release =   self._release(overrides)
		warnings =  self._resolve(release, self._json())

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			[
				"'BSD-2-Clause-Patent', stated by the license override file 'https://example.org/overrides.yaml', "
				"isn't a license expression 'pyTooling.Licensing' knows."
			],
			warnings[0].__notes__
		)

	def test_Override_Rejected_Justification(self) -> None:
		"""The justification of a rejected override is added as a note: it says what the statement was meant to answer."""
		overrides = LicenseOverrides.FromDictionary({
			"project": {"license": "BSD-2-Clause-Patent", "justification": "Only the classifier 'BSD License'."}
		})
		release =  self._release(overrides)
		warnings = self._resolve(release, self._json())

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			[
				"'BSD-2-Clause-Patent', stated by the license overrides, "
				"isn't a license expression 'pyTooling.Licensing' knows.",
				"Justification: Only the classifier 'BSD License'."
			],
			warnings[0].__notes__
		)

	def test_Override_NameIsNormalized(self) -> None:
		"""``ruamel.yaml`` and ``ruamel-yaml`` are the same package."""
		overrides = LicenseOverrides.FromDictionary({"Ruamel_YAML": {"license": "MIT"}})

		self.assertEqual("MIT", overrides.LicenseOf("ruamel.yaml"))
		self.assertEqual("MIT", overrides.LicenseOf("ruamel-yaml"))


class ReadingLicenseOverrides(Testcase):
	"""Reading the override file, which goes through :mod:`pyTooling.Configuration.YAML`."""

	_DIRECTORY = Path("tests/data/Dependency")

	def test_ItReadsWhatTheFileStates(self) -> None:
		overrides = LicenseOverrides.FromFile(self._DIRECTORY / "licenses.yml")

		self.assertEqual("BSD-3-Clause", overrides.LicenseOf("colorama"))
		self.assertEqual("MIT", overrides.LicenseOf("ruamel-yaml"))
		self.assertEqual("https://github.com/igraph/igraph/blob/master/COPYING", overrides.LicenseURLOf("igraph"))
		self.assertEqual("https://github.com/igraph/igraph", overrides.RepositoryOf("igraph"))

	def test_AKeyNamingNoVersionAnswersWithoutOne(self) -> None:
		"""``igraph`` states the URLs for every version; the licenses are stated by the two narrower keys."""
		overrides = LicenseOverrides.FromFile(self._DIRECTORY / "licenses.yml")

		self.assertIsNotNone(overrides.LicenseURLOf("igraph"))
		self.assertIsNone(overrides.LicenseOf("igraph"))

	def test_AKeyCarriesItsVersionExpression(self) -> None:
		"""The shape a requirement line has - a name, then optionally an expression."""
		overrides = LicenseOverrides.FromFile(self._DIRECTORY / "licenses.yml")

		self.assertEqual("GPL-2.0-only", overrides.LicenseOf("igraph", SemanticVersion.Parse("0.9.0")))
		self.assertEqual("GPL-2.0-or-later", overrides.LicenseOf("igraph", SemanticVersion.Parse("0.10.5")))

	def test_ABareVersionIsAnEquality(self) -> None:
		overrides = LicenseOverrides.FromDictionary({"igraph 0.9.10": {"license": "GPL-2.0-only"}})

		self.assertEqual("GPL-2.0-only", overrides.LicenseOf("igraph", SemanticVersion.Parse("0.9.10")))
		self.assertIsNone(overrides.LicenseOf("igraph", SemanticVersion.Parse("0.9.11")))

	def test_AKeyWithoutASpaceSplitsTheSameWay(self) -> None:
		"""``igraph>=0.10`` is how a requirement line writes it, so it reads the same."""
		overrides = LicenseOverrides.FromDictionary({"igraph>=0.10": {"license": "GPL-2.0-or-later"}})

		self.assertEqual("GPL-2.0-or-later", overrides.LicenseOf("igraph", SemanticVersion.Parse("0.10.5")))

	def test_Justification(self) -> None:
		"""A justification says why the license beside it is stated by hand."""
		overrides = LicenseOverrides.FromDictionary({
			"colorama": {"license": "BSD-3-Clause", "justification": "Only the classifier 'BSD License'."}
		})

		self.assertEqual("BSD-3-Clause", overrides.LicenseOf("colorama"))
		self.assertEqual("Only the classifier 'BSD License'.", overrides.JustificationOf("colorama"))

	def test_Justification_None(self) -> None:
		overrides = LicenseOverrides.FromDictionary({"colorama": {"license": "BSD-3-Clause"}})

		self.assertIsNone(overrides.JustificationOf("colorama"))
		self.assertIsNone(overrides.JustificationOf("igraph"))

	def test_Justification_BelongsToItsKey(self) -> None:
		"""Another key's justification never answers for the key the license is read from."""
		overrides = LicenseOverrides.FromDictionary({
			"igraph >=0.10": {"license": "GPL-2.0-or-later"},
			"igraph":        {"license": "GPL-2.0-only", "justification": "The bare name's statement."}
		})

		self.assertIsNone(overrides.JustificationOf("igraph", SemanticVersion.Parse("0.10.5")))
		self.assertEqual("The bare name's statement.", overrides.JustificationOf("igraph", SemanticVersion.Parse("0.9.0")))
		self.assertEqual("The bare name's statement.", overrides.JustificationOf("igraph"))

	def test_Finding(self) -> None:
		"""A finding is a caveat on the license beside it."""
		overrides = LicenseOverrides.FromDictionary({
			"colorama": {"license": "BSD-3-Clause", "finding": "LICENSE.txt rewords the third clause."}
		})

		self.assertEqual("LICENSE.txt rewords the third clause.", overrides.FindingOf("colorama"))
		self.assertIsNone(overrides.JustificationOf("colorama"))

	def test_Finding_None(self) -> None:
		overrides = LicenseOverrides.FromDictionary({"colorama": {"license": "BSD-3-Clause"}})

		self.assertIsNone(overrides.FindingOf("colorama"))
		self.assertIsNone(overrides.FindingOf("igraph"))

	def test_Finding_BelongsToItsKey(self) -> None:
		"""Another key's finding never answers for the key the license is read from."""
		overrides = LicenseOverrides.FromDictionary({
			"colorama >=0.4.4, <=0.4.6": {"license": "BSD-3-Clause", "finding": "Reworded third clause."},
			"colorama":                  {"licenseURL": "https://GitHub.com/tartley/colorama/blob/master/LICENSE.txt"}
		})

		self.assertEqual("Reworded third clause.", overrides.FindingOf("colorama", SemanticVersion.Parse("0.4.6")))
		self.assertIsNone(overrides.FindingOf("colorama", SemanticVersion.Parse("0.5.0")))

	def test_RepositoryJustification(self) -> None:
		"""A justification explains its whole entry, a repository too."""
		overrides = LicenseOverrides.FromDictionary({
			"autoapi": {"repository": "https://GitHub.com/carlos-jenkins/autoapi", "justification": "Docs only."}
		})

		self.assertEqual("Docs only.", overrides.RepositoryJustificationOf("autoapi"))
		self.assertIsNone(overrides.JustificationOf("autoapi"))
		self.assertIsNone(overrides.RepositoryJustificationOf("igraph"))

	def test_RepositoryJustification_BelongsToItsKey(self) -> None:
		"""The justification of the key the repository is read from answers, not another key's."""
		overrides = LicenseOverrides.FromDictionary({
			"igraph >=0.10": {"repository": "https://GitHub.com/igraph/python-igraph"},
			"igraph":        {"repository": "https://GitHub.com/igraph/igraph", "justification": "The bare name's."}
		})

		self.assertIsNone(overrides.RepositoryJustificationOf("igraph", SemanticVersion.Parse("0.10.5")))
		self.assertEqual("The bare name's.", overrides.RepositoryJustificationOf("igraph", SemanticVersion.Parse("0.9.0")))

	def test_EveryFieldCanBeStatedPerVersion(self) -> None:
		"""A project that moved forge between releases has two ``repository`` statements and no special case."""
		overrides = LicenseOverrides.FromDictionary({
			"project <2.0":  {"repository": "https://old.forge/project"},
			"project >=2.0": {"repository": "https://new.forge/project"},
		})

		self.assertEqual("https://old.forge/project", overrides.RepositoryOf("project", SemanticVersion.Parse("1.9")))
		self.assertEqual("https://new.forge/project", overrides.RepositoryOf("project", SemanticVersion.Parse("2.0")))

	def test_TheNodeIsHandedOverUnconverted(self) -> None:
		""":meth:`FromDictionary` takes the configuration node itself - there is no flattening step."""
		node = YAMLConfiguration(self._DIRECTORY / "licenses.yml")["packages"]
		overrides = LicenseOverrides.FromDictionary(node)

		self.assertIsInstance(node, Dictionary)
		self.assertEqual("BSD-3-Clause", overrides.LicenseOf("colorama"))

	def test_TheAnalysisDateIsRead(self) -> None:
		"""What a package index says is as old as the request; what a human wrote is as old as the human."""
		overrides = LicenseOverrides.FromFile(self._DIRECTORY / "licenses.yml")

		self.assertEqual(datetime(2026, 9, 2), overrides.AnalysedAt)

	def test_TheDateReadsEitherWayRound(self) -> None:
		"""Unquoted it is YAML's own date type, quoted it is a string. A configuration spells both ISO-8601."""
		unquoted = LicenseOverrides.FromFile(self._DIRECTORY / "licenses.yml")
		quoted =   LicenseOverrides.FromFile(self._DIRECTORY / "licenses-quoted-date.yml")

		self.assertEqual(unquoted.AnalysedAt, quoted.AnalysedAt)

	def test_AFullTimestampIsRead(self) -> None:
		"""A bare date says which day; a timestamp says which build of that day, which is what a re-check needs."""
		with TemporaryDirectory() as directory:
			path = Path(directory) / "overrides.yml"
			path.write_text(
				'version: "0.1"\nanalysedAt: 2026-09-04T21:45:00+00:00\npackages:\n  igraph:\n    license: MIT\n',
				encoding="utf-8"
			)

			overrides = LicenseOverrides.FromFile(path)

		self.assertEqual(datetime(2026, 9, 4, 21, 45, tzinfo=timezone.utc), overrides.AnalysedAt)

	def test_TheSchemaVersionIsChecked(self) -> None:
		"""It says which structure the file is written for, so a later one can be told apart rather than misread."""
		self.assertEqual(SemanticVersion(0, 2), LicenseOverrides.SCHEMA_VERSION_LATEST)

		overrides = LicenseOverrides.FromFile(self._DIRECTORY / "licenses.yml")
		self.assertEqual("BSD-3-Clause", overrides.LicenseOf("colorama"))

	def test_AFileWithoutAVersionRaises(self) -> None:
		with self.assertRaises(DependencyError) as context:
			LicenseOverrides.FromFile(self._DIRECTORY / "licenses-no-version.yml")

		self.assertIn("states no 'format'", str(context.exception))

	def _Read(self, text: str) -> LicenseOverrides:
		"""Read overrides from a file holding 'text'."""
		with TemporaryDirectory() as directory:
			path = Path(directory) / "overrides.yml"
			path.write_text(text, encoding="utf-8")

			return LicenseOverrides.FromFile(path)

	def test_Structure02(self) -> None:
		"""Structure 0.2 states itself as 'format', and the release of the statements as 'release'."""
		overrides = self._Read(
			'format: "0.2"\nrelease: "2026.12.06"\nanalysedAt: 2026-12-06\n'
			'packages:\n  colorama:\n    license: BSD-3-Clause\n'
		)

		self.assertEqual(YearMonthDayVersion(2026, 12, 6), overrides.Release)
		self.assertEqual("BSD-3-Clause", overrides.LicenseOf("colorama"))

	def test_Structure01HasNoRelease(self) -> None:
		"""Structure 0.1 states itself as 'version'; it is still read."""
		overrides = LicenseOverrides.FromFile(self._DIRECTORY / "licenses.yml")

		self.assertIsNone(overrides.Release)

	def test_FormatAndVersionRaise(self) -> None:
		with self.assertRaises(DependencyError) as context:
			self._Read('format: "0.2"\nversion: "0.1"\nanalysedAt: 2026-12-06\n')

		self.assertIn("states both 'format' and 'version'", str(context.exception))

	def test_Structure02AsVersionRaises(self) -> None:
		"""Structure 0.2 renamed the field, so a file stating it as 'version' was written for neither."""
		with self.assertRaises(DependencyError) as context:
			self._Read('version: "0.2"\nanalysedAt: 2026-12-06\n')

		self.assertIn("states structure '0.2' as 'version'", str(context.exception))
		self.assertEqual(["Structure '0.2' states it as 'format'."], context.exception.__notes__)

	def test_Structure01AsFormatRaises(self) -> None:
		with self.assertRaises(DependencyError) as context:
			self._Read('format: "0.1"\nanalysedAt: 2026-12-06\n')

		self.assertIn("states structure '0.1' as 'format'", str(context.exception))

	def test_AReleaseThatIsNoCalendarVersionRaises(self) -> None:
		with self.assertRaises(DependencyError) as context:
			self._Read('format: "0.2"\nrelease: "next"\nanalysedAt: 2026-12-06\n')

		self.assertIn("states a 'release' that isn't a date YYYY.MM.DD", str(context.exception))

	def test_AReleaseWithoutADayRaises(self) -> None:
		"""The release is a date: parsed strictly, '2026.12' isn't one."""
		with self.assertRaises(DependencyError) as context:
			self._Read('format: "0.2"\nrelease: "2026.12"\nanalysedAt: 2026-12-06\n')

		self.assertIn("states a 'release' that isn't a date YYYY.MM.DD", str(context.exception))

	def test_AFileWrittenForAnotherStructureRaises(self) -> None:
		"""Reading it anyway on the chance that it still fits is the failure mode a version field exists to stop."""
		with self.assertRaises(DependencyError) as context:
			LicenseOverrides.FromFile(self._DIRECTORY / "licenses-wrong-version.yml")

		self.assertIn("written for structure '9.9'", str(context.exception))

	def test_AFileWithoutAnAnalysisDateRaises(self) -> None:
		"""It is required, because nothing else records how old a hand-written statement is."""
		with self.assertRaises(DependencyError) as context:
			LicenseOverrides.FromFile(self._DIRECTORY / "licenses-no-date.yml")

		self.assertIn("no 'analysedAt'", str(context.exception))

	def test_AnAnalysisDateThatIsNotADateRaises(self) -> None:
		with self.assertRaises(DependencyError) as context:
			LicenseOverrides.FromFile(self._DIRECTORY / "licenses-bad-date.yml")

		self.assertIn("isn't an ISO-8601 timestamp", str(context.exception))

	def test_AnEmptyFileRaises(self) -> None:
		"""It states no analysis date either. Before #376 it crashed in the YAML backend instead."""
		with self.assertRaises(DependencyError):
			LicenseOverrides.FromFile(self._DIRECTORY / "licenses-empty.yml")

	def test_AFileWithoutPackagesStatesNothing(self) -> None:
		"""A date and no packages is a complete statement: *checked, nothing to override*."""
		overrides = LicenseOverrides.FromFile(self._DIRECTORY / "licenses-no-packages.yml")

		self.assertEqual(datetime(2026, 9, 2), overrides.AnalysedAt)
		self.assertIsNone(overrides.LicenseOf("igraph"))

	def test_OverridesBuiltInCodeNeedNoDate(self) -> None:
		"""They are as old as the code, so the date is optional there and ``None`` when nobody passed one."""
		self.assertIsNone(LicenseOverrides.FromDictionary({"igraph": {"license": "MIT"}}).AnalysedAt)
		self.assertEqual(
			datetime(2026, 9, 2),
			LicenseOverrides.FromDictionary({"igraph": {"license": "MIT"}}, datetime(2026, 9, 2)).AnalysedAt
		)

	def test_AMissingFileRaises(self) -> None:
		with self.assertRaises(FileNotFoundError):
			LicenseOverrides.FromFile(self._DIRECTORY / "licenses-does-not-exist.yml")

	def test_AFileThatIsNotAMappingRaises(self) -> None:
		"""#376 made this a 'ConfigurationError' naming the document; it used to be an 'AttributeError' from a node."""
		with self.assertRaises(ConfigurationError) as context:
			LicenseOverrides.FromFile(self._DIRECTORY / "licenses-not-a-document.yml")

		self.assertIn("doesn't describe a mapping", str(context.exception))

	def test_APackagesNodeThatIsNotAMappingRaises(self) -> None:
		"""It used to reach ``.items()`` on a string and die there."""
		with self.assertRaises(DependencyError) as context:
			LicenseOverrides.FromFile(self._DIRECTORY / "licenses-malformed.yml")

		self.assertIn("isn't a mapping", str(context.exception))

	def test_AnUnparsableSpecifierRaises(self) -> None:
		with self.assertRaises(DependencyError) as context:
			LicenseOverrides.FromFile(self._DIRECTORY / "licenses-bad-specifier.yml")

		self.assertIn("not a specifier", str(context.exception))


class LicenseOverridesParameters(Testcase):
	"""The parameters of :class:`~pyTooling.Dependency.Python.LicenseOverrides` are checked."""

	def test_AnalysedAt(self) -> None:
		with self.assertRaises(TypeError) as context:
			LicenseOverrides(analysedAt="2026-09-04")

		self.assertEqual("Parameter 'analysedAt' is not of type 'datetime'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Path(self) -> None:
		with self.assertRaises(TypeError) as context:
			LicenseOverrides(path="overrides.yaml")

		self.assertEqual("Parameter 'path' is not of type 'Path'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)

	def test_URL(self) -> None:
		with self.assertRaises(TypeError) as context:
			LicenseOverrides(url="https://example.org/overrides.yaml")

		self.assertEqual("Parameter 'url' is not of type 'URL'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Release(self) -> None:
		with self.assertRaises(TypeError) as context:
			LicenseOverrides(release="2026.12.6")

		self.assertEqual("Parameter 'release' is not of type 'YearMonthDayVersion'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)

	def test_URL_Property(self) -> None:
		url = URL.Parse("https://example.org/overrides.yaml")

		self.assertIs(url, LicenseOverrides(url=url).URL)
		self.assertIsNone(LicenseOverrides().URL)


class CombiningLicenseOverrides(Testcase):
	"""Combining overrides from several sources, a later source winning per package key."""

	def test_Combine(self) -> None:
		"""A package only one source states is answered by that source."""
		shared = LicenseOverrides.FromDictionary({"colorama": {"license": "BSD-3-Clause"}})
		own =    LicenseOverrides.FromDictionary({"lxml": {"licenseURL": "https://example.org/lxml/LICENSE.txt"}})

		combination = LicenseOverrides.Combine((shared, own))

		self.assertEqual(2, len(combination))
		self.assertEqual("BSD-3-Clause", combination.LicenseOf("colorama"))
		self.assertEqual("https://example.org/lxml/LICENSE.txt", combination.LicenseURLOf("lxml"))

	def test_Combine_Empty(self) -> None:
		combination = LicenseOverrides.Combine(())

		self.assertEqual(0, len(combination))
		self.assertIsNone(combination.LicenseOf("colorama"))

	def test_Combine_SameKey(self) -> None:
		"""The later entry replaces the whole earlier entry: a field it leaves out isn't taken from the earlier one."""
		shared = LicenseOverrides.FromDictionary({
			"autoapi": {
				"repository": "https://GitHub.com/carlos-jenkins/autoapi",
				"licenseURL": "https://GitHub.com/carlos-jenkins/autoapi/blob/master/LICENSE"
			}
		})
		own = LicenseOverrides.FromDictionary({"autoapi": {"license": "MIT"}})

		combination = LicenseOverrides.Combine((shared, own))

		self.assertEqual("MIT", combination.LicenseOf("autoapi"))
		self.assertIsNone(combination.LicenseURLOf("autoapi"))
		self.assertIsNone(combination.RepositoryOf("autoapi"))

	def test_Combine_SameKey_Spelling(self) -> None:
		"""A key is compared parsed: the canonical package name, and the version expression as it is spelled parsed."""
		shared = LicenseOverrides.FromDictionary({"Ruamel_YAML 0.18.0": {"license": "BSD-2-Clause"}})
		own =    LicenseOverrides.FromDictionary({"ruamel.yaml ==0.18.0": {"licenseURL": "https://example.org/LICENSE"}})

		combination = LicenseOverrides.Combine((shared, own))

		version = SemanticVersion.Parse("0.18.0")

		self.assertIsNone(combination.LicenseOf("ruamel-yaml", version))
		self.assertEqual("https://example.org/LICENSE", combination.LicenseURLOf("ruamel-yaml", version))

	def test_Combine_Justification(self) -> None:
		"""A combination answers with the justification of the source the license statement was read from."""
		shared = LicenseOverrides.FromDictionary({
			"colorama": {"license": "BSD-3-Clause", "justification": "Only the classifier 'BSD License'."}
		})
		own = LicenseOverrides.FromDictionary({"autoapi": {"license": "MIT"}})

		combination = LicenseOverrides.Combine((shared, own))

		self.assertEqual("Only the classifier 'BSD License'.", combination.JustificationOf("colorama"))
		self.assertIsNone(combination.JustificationOf("autoapi"))

	def test_Combine_Justification_SameKey(self) -> None:
		"""The later entry replaces the whole earlier entry, its justification included."""
		shared = LicenseOverrides.FromDictionary({
			"colorama": {"license": "BSD-3-Clause", "justification": "Only the classifier 'BSD License'."}
		})
		own = LicenseOverrides.FromDictionary({"colorama": {"license": "BSD-2-Clause"}})

		combination = LicenseOverrides.Combine((shared, own))

		self.assertEqual("BSD-2-Clause", combination.LicenseOf("colorama"))
		self.assertIsNone(combination.JustificationOf("colorama"))

	def test_Combine_Finding(self) -> None:
		"""A combination answers with the finding of the source the license statement was read from."""
		shared = LicenseOverrides.FromDictionary({
			"colorama": {"license": "BSD-3-Clause", "finding": "Reworded third clause."}
		})
		own = LicenseOverrides.FromDictionary({"autoapi": {"license": "MIT"}})

		combination = LicenseOverrides.Combine((shared, own))

		self.assertEqual("Reworded third clause.", combination.FindingOf("colorama"))
		self.assertIsNone(combination.FindingOf("autoapi"))

	def test_Combine_OtherKeys(self) -> None:
		"""The later source's other keys for a package are matched before the earlier source's keys."""
		shared = LicenseOverrides.FromDictionary({"igraph <0.10": {"license": "GPL-2.0-only"}})
		own =    LicenseOverrides.FromDictionary({"igraph": {"license": "GPL-2.0-or-later"}})

		combination = LicenseOverrides.Combine((shared, own))

		self.assertEqual("GPL-2.0-or-later", combination.LicenseOf("igraph", SemanticVersion.Parse("0.9.0")))
		self.assertEqual("GPL-2.0-or-later", combination.LicenseOf("igraph", SemanticVersion.Parse("0.11.0")))
		self.assertEqual("GPL-2.0-or-later", combination.LicenseOf("igraph"))

	def test_Combine_OtherKeys_Narrower(self) -> None:
		"""A narrower key of the later source answers for its versions; the earlier key answers for the rest."""
		shared = LicenseOverrides.FromDictionary({"igraph": {"license": "GPL-2.0-or-later"}})
		own =    LicenseOverrides.FromDictionary({"igraph <0.10": {"license": "GPL-2.0-only"}})

		combination = LicenseOverrides.Combine((shared, own))

		self.assertEqual("GPL-2.0-only", combination.LicenseOf("igraph", SemanticVersion.Parse("0.9.0")))
		self.assertEqual("GPL-2.0-or-later", combination.LicenseOf("igraph", SemanticVersion.Parse("0.11.0")))
		self.assertEqual("GPL-2.0-or-later", combination.LicenseOf("igraph"))

	def test_Combine_Order(self) -> None:
		"""Reversing the sources reverses which one wins."""
		first =  LicenseOverrides.FromDictionary({"colorama": {"license": "BSD-2-Clause"}})
		second = LicenseOverrides.FromDictionary({"colorama": {"license": "BSD-3-Clause"}})

		self.assertEqual("BSD-3-Clause", LicenseOverrides.Combine((first, second)).LicenseOf("colorama"))
		self.assertEqual("BSD-2-Clause", LicenseOverrides.Combine((second, first)).LicenseOf("colorama"))

	def test_Combine_SourcesUnchanged(self) -> None:
		"""Combining builds new overrides; the sources still answer as before."""
		shared = LicenseOverrides.FromDictionary({"colorama": {"license": "BSD-2-Clause", "licenseURL": "https://a.org/"}})
		own =    LicenseOverrides.FromDictionary({"colorama": {"license": "BSD-3-Clause"}})

		LicenseOverrides.Combine((shared, own))

		self.assertEqual("BSD-2-Clause", shared.LicenseOf("colorama"))
		self.assertEqual("https://a.org/", shared.LicenseURLOf("colorama"))
		self.assertEqual("BSD-3-Clause", own.LicenseOf("colorama"))

	def test_Combine_NoOwnSource(self) -> None:
		"""The combination was read from no single file, so it has no date, path or URL of its own."""
		shared = LicenseOverrides.FromDictionary({"colorama": {"license": "BSD-3-Clause"}}, datetime(2026, 9, 6))

		combination = LicenseOverrides.Combine((shared, ))

		self.assertIsNone(combination.AnalysedAt)
		self.assertIsNone(combination.Path)
		self.assertIsNone(combination.URL)

	def test_LicenseSourceOf(self) -> None:
		"""Overrides read from one source answer with themselves."""
		overrides = LicenseOverrides.FromDictionary({"colorama": {"license": "BSD-3-Clause"}})

		self.assertIs(overrides, overrides.LicenseSourceOf("colorama"))
		self.assertIsNone(overrides.LicenseSourceOf("lxml"))

	def test_LicenseSourceOf_Combined(self) -> None:
		"""Each statement keeps the source it was read from, with that source's analysis date and path."""
		with TemporaryDirectory() as directory:
			sharedPath = Path(directory) / "shared.yml"
			ownPath =    Path(directory) / "own.yml"
			sharedPath.write_text(
				'version: "0.1"\nanalysedAt: 2026-09-06\npackages:\n  colorama:\n    license: BSD-3-Clause\n',
				encoding="utf-8"
			)
			ownPath.write_text(
				'version: "0.1"\nanalysedAt: 2026-10-04\npackages:\n  lxml:\n    license: BSD-3-Clause\n',
				encoding="utf-8"
			)
			shared = LicenseOverrides.FromFile(sharedPath)
			own =    LicenseOverrides.FromFile(ownPath)

		combination = LicenseOverrides.Combine((shared, own))

		self.assertIs(shared, combination.LicenseSourceOf("colorama"))
		self.assertIs(own, combination.LicenseSourceOf("lxml"))
		self.assertEqual(datetime(2026, 9, 6), combination.LicenseSourceOf("colorama").AnalysedAt)
		self.assertEqual(ownPath, combination.LicenseSourceOf("lxml").Path)

	def test_LicenseSourceOf_Nested(self) -> None:
		"""A combination combined again keeps the original sources."""
		first =  LicenseOverrides.FromDictionary({"colorama": {"license": "BSD-3-Clause"}})
		second = LicenseOverrides.FromDictionary({"lxml": {"license": "BSD-3-Clause"}})
		third =  LicenseOverrides.FromDictionary({"pytest": {"license": "MIT"}})

		combination = LicenseOverrides.Combine((LicenseOverrides.Combine((first, second)), third))

		self.assertIs(first, combination.LicenseSourceOf("colorama"))
		self.assertIs(second, combination.LicenseSourceOf("lxml"))
		self.assertIs(third, combination.LicenseSourceOf("pytest"))

	def test_Combine_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			LicenseOverrides.Combine(None)

		self.assertEqual("Parameter 'overrides' is None.", str(context.exception))

	def test_Combine_NotIterable(self) -> None:
		with self.assertRaises(TypeError) as context:
			LicenseOverrides.Combine(42)

		self.assertEqual("Parameter 'overrides' is not iterable.", str(context.exception))
		self.assertEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Combine_Item(self) -> None:
		with self.assertRaises(TypeError) as context:
			LicenseOverrides.Combine((LicenseOverrides(), {"colorama": {"license": "BSD-3-Clause"}}))

		self.assertEqual(
			"Parameter 'overrides' contains an item that is not of type 'LicenseOverrides'.",
			str(context.exception)
		)
		self.assertEqual(["Got type 'dict'."], context.exception.__notes__)


class SharedLicenseOverrides(Testcase):
	"""The overrides shared by every repository: fetched by URL, or read from the copy shipped with pyTooling."""

	_DOCUMENT = 'version: "0.1"\nanalysedAt: 2026-09-06T21:30:00+00:00\npackages:\n  colorama:\n    license: MIT\n'

	@staticmethod
	def _Response(statusCode: int, text: str) -> Response:
		response =             Response()
		response.status_code = statusCode
		response.reason =      "OK" if statusCode == 200 else "Not Found"
		response.url =         str(SHARED_PACKAGE_OVERRIDES_URL)
		response.encoding =    "utf-8"
		response._content =    text.encode("utf-8")

		return response

	@staticmethod
	def _Fetch(answer: Response | Exception, **kwargs: Any) -> tuple[LicenseOverrides, list, Any]:
		"""Fetch the shared file from a replaced HTTP session, which answers with a response or raises."""
		with patch("pyTooling.Dependency.Python.Session") as session:
			get = session.return_value.__enter__.return_value.get
			if isinstance(answer, Exception):
				get.side_effect = answer
			else:
				get.return_value = answer

			with WarningCollector() as collector:
				overrides = LicenseOverrides.FromSharedFile(**kwargs)

		return overrides, collector.Warnings, get

	def _AssertFallback(self, overrides: LicenseOverrides, warnings: list, causeType: type) -> None:
		copy = getResourceFile(Resources, "PackageOverrides.yaml")

		self.assertEqual(copy, overrides.Path)
		self.assertIsNone(overrides.URL)
		self.assertEqual(1, len(warnings))
		self.assertIsInstance(warnings[0], PackageOverridesFetchWarning)
		self.assertIs(SHARED_PACKAGE_OVERRIDES_URL, warnings[0].URL)
		self.assertEqual(
			f"Shared package overrides couldn't be read from '{SHARED_PACKAGE_OVERRIDES_URL}'.",
			str(warnings[0])
		)
		self.assertEqual([f"Read the copy shipped with pyTooling instead: '{copy}'."], warnings[0].__notes__)
		self.assertIsInstance(warnings[0].__cause__, causeType)

	def test_FromSharedFile(self) -> None:
		overrides, warnings, get = self._Fetch(self._Response(200, self._DOCUMENT))

		self.assertEqual([], warnings)
		self.assertEqual("MIT", overrides.LicenseOf("colorama"))
		self.assertIs(SHARED_PACKAGE_OVERRIDES_URL, overrides.URL)
		self.assertIsNone(overrides.Path)
		self.assertEqual(datetime(2026, 9, 6, 21, 30, tzinfo=timezone.utc), overrides.AnalysedAt)
		get.assert_called_once_with(str(SHARED_PACKAGE_OVERRIDES_URL), timeout=2.0)

	def test_FromSharedFile_Parameters(self) -> None:
		"""Another URL and timeout are handed to the request."""
		url = URL.Parse("https://example.org/overrides.yaml")

		overrides, warnings, get = self._Fetch(self._Response(200, self._DOCUMENT), url=url, timeout=0.5)

		self.assertEqual([], warnings)
		self.assertIs(url, overrides.URL)
		get.assert_called_once_with("https://example.org/overrides.yaml", timeout=0.5)

	def test_FromSharedFile_NoNetwork(self) -> None:
		overrides, warnings, _ = self._Fetch(RequestConnectionError("Name or service not known."))

		self._AssertFallback(overrides, warnings, RequestConnectionError)

	def test_FromSharedFile_Timeout(self) -> None:
		overrides, warnings, _ = self._Fetch(Timeout("Read timed out."))

		self._AssertFallback(overrides, warnings, Timeout)

	def test_FromSharedFile_HTTPError(self) -> None:
		"""Branch 'main' responds 404 until a release contains the file."""
		overrides, warnings, _ = self._Fetch(self._Response(404, "404: Not Found"))

		self._AssertFallback(overrides, warnings, HTTPError)

	def test_FromSharedFile_NotYAML(self) -> None:
		overrides, warnings, _ = self._Fetch(self._Response(200, "packages: [unclosed\n"))

		self._AssertFallback(overrides, warnings, YAMLError)

	def test_FromSharedFile_NotAMapping(self) -> None:
		overrides, warnings, _ = self._Fetch(self._Response(200, "<html><body>Moved</body></html>\n"))

		self._AssertFallback(overrides, warnings, ConfigurationError)

	def test_FromSharedFile_NotAnOverrideFile(self) -> None:
		overrides, warnings, _ = self._Fetch(self._Response(200, 'version: "9.9"\n'))

		self._AssertFallback(overrides, warnings, DependencyError)
		self.assertEqual(
			f"License override file '{SHARED_PACKAGE_OVERRIDES_URL}' is written for structure '9.9'.",
			str(warnings[0].__cause__)
		)

	def test_FromSharedFile_NoCollector(self) -> None:
		"""The shipped copy is a complete set of overrides, so the warning is non-critical and dropped."""
		with patch("pyTooling.Dependency.Python.Session") as session:
			session.return_value.__enter__.return_value.get.side_effect = Timeout("Read timed out.")

			overrides = LicenseOverrides.FromSharedFile()

		self.assertEqual(getResourceFile(Resources, "PackageOverrides.yaml"), overrides.Path)

	def test_FromSharedFile_URL_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			LicenseOverrides.FromSharedFile(url=None)

		self.assertEqual("Parameter 'url' is None.", str(context.exception))

	def test_FromSharedFile_URL_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			LicenseOverrides.FromSharedFile(url="https://example.org/overrides.yaml")

		self.assertEqual("Parameter 'url' is not of type 'URL'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)

	def test_FromSharedFile_Timeout_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			LicenseOverrides.FromSharedFile(timeout=None)

		self.assertEqual("Parameter 'timeout' is None.", str(context.exception))

	def test_FromSharedFile_Timeout_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			LicenseOverrides.FromSharedFile(timeout="5")

		self.assertEqual("Parameter 'timeout' is not of type 'float' or 'int'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)

	def test_FromSharedFile_Timeout_Value(self) -> None:
		with self.assertRaises(ValueError) as context:
			LicenseOverrides.FromSharedFile(timeout=0)

		self.assertEqual("Parameter 'timeout' isn't positive.", str(context.exception))
		self.assertEqual(["Got value '0'."], context.exception.__notes__)

	def test_SharedFile(self) -> None:
		"""The shipped copy is read with the parser it is written for, in the key form pyTooling's own file uses."""
		overrides = LicenseOverrides.FromFile(getResourceFile(Resources, "PackageOverrides.yaml"))

		self.assertIsNotNone(overrides.AnalysedAt)
		self.assertEqual("BSD-3-Clause", overrides.LicenseOf("alabaster", SemanticVersion.Parse("1.0.0")))
		self.assertIsNone(overrides.LicenseOf("alabaster", SemanticVersion.Parse("2.0.0")))
		self.assertEqual(
			"https://GitHub.com/sphinx-doc/alabaster/blob/master/LICENSE.rst",
			overrides.LicenseURLOf("alabaster")
		)
		self.assertEqual("https://GitHub.com/carlos-jenkins/autoapi", overrides.RepositoryOf("autoapi"))

	def test_SharedFile_EveryStatementIsJustified(self) -> None:
		"""Every license and every repository the shared file states says why it is stated by hand."""
		overrides = LicenseOverrides.FromFile(getResourceFile(Resources, "PackageOverrides.yaml"))

		for name, statements in overrides._licenses.items():
			for statement in statements:
				with self.subTest(package=name, key=str(statement[0]), field="license"):
					self.assertIn((name, str(statement[0])), overrides._justifications)

		for name, statements in overrides._repositories.items():
			for statement in statements:
				with self.subTest(package=name, key=str(statement[0]), field="repository"):
					self.assertIn((name, str(statement[0])), overrides._justifications)

	def test_SharedFile_EveryLicenseKeyIsBounded(self) -> None:
		"""A statement covers the releases that were verified, never a release published after the check."""
		overrides = LicenseOverrides.FromFile(getResourceFile(Resources, "PackageOverrides.yaml"))

		for name, statements in overrides._licenses.items():
			for statement in statements:
				with self.subTest(package=name, key=str(statement[0])):
					self.assertRegex(str(statement[0]), r"<=|==")

class RequirementsFiles(Testcase):
	"""Reading a requirements file and the files it includes."""

	@staticmethod
	def _write(directory: Path, name: str, content: str) -> Path:
		path = directory / name
		path.parent.mkdir(parents=True, exist_ok=True)
		path.write_text(dedent(content).lstrip(), encoding="utf-8")

		return path

	def test_Requirements(self) -> None:
		"""Comments, blank lines and installer options are not requirements."""
		with TemporaryDirectory() as directory:
			path = self._write(Path(directory), "requirements.txt", """
				# a comment
				pyTooling >= 8.0

				colorama ~= 0.4.6   # trailing comment
				--index-url https://example.org/simple
			""")

			requirementsFile = RequirementsFile.Parse(path)

		self.assertEqual(["pyTooling", "colorama"], [req.name for req in requirementsFile.Requirements])
		self.assertEqual([], list(requirementsFile.ReferencedFiles))
		self.assertEqual(2, len(requirementsFile))

	def test_AnalysisDuration(self) -> None:
		"""Each file read measures its duration, the files it references included."""
		with TemporaryDirectory() as directory:
			root = Path(directory)
			self._write(root, "base.txt", "pyTooling >= 8.0\n")
			path = self._write(root, "requirements.txt", """
				-r base.txt
				pytest ~= 9.1
			""")

			requirementsFile = RequirementsFile.Parse(path)

		base = tuple(requirementsFile.ReferencedFiles)[0]

		self.assertIs(Duration, type(requirementsFile.AnalysisDuration))
		self.assertIs(Duration, type(base.AnalysisDuration))
		self.assertGreater(base.AnalysisDuration, timedelta(0))
		self.assertGreaterEqual(requirementsFile.AnalysisDuration, base.AnalysisDuration)

	def test_Includes_KeepTheTree(self) -> None:
		"""``-r`` references another file, and which file a requirement came from is not flattened away."""
		with TemporaryDirectory() as directory:
			root = Path(directory)
			self._write(root, "base.txt", "pyTooling >= 8.0\n")
			self._write(root, "sub/leaf.txt", "colorama ~= 0.4.6\n")
			path = self._write(root, "requirements.txt", """
				-r base.txt
				-r sub/leaf.txt
				pytest ~= 9.1
			""")

			requirementsFile = RequirementsFile.Parse(path)
			referenced = tuple(requirementsFile.ReferencedFiles)

			self.assertEqual(["pytest"], [req.name for req in requirementsFile.Requirements])
			self.assertEqual(2, len(referenced))
			self.assertEqual(["pyTooling"], [req.name for req in referenced[0]])
			self.assertEqual(["colorama"], [req.name for req in referenced[1]])
			self.assertEqual(
				["pyTooling", "colorama", "pytest"],
				[req.name for req in requirementsFile.AllRequirements]
			)

	def test_EntriesKeepTheFileOrder(self) -> None:
		"""Requirements and references are interleaved in a file, so one list keeps them in the order written."""
		with TemporaryDirectory() as directory:
			root = Path(directory)
			self._write(root, "base.txt", "pyTooling >= 8.0\n")
			path = self._write(root, "requirements.txt", """
				pytest ~= 9.1
				-r base.txt
				colorama ~= 0.4.6
			""")

			entries = RequirementsFile.Parse(path).Entries

		self.assertEqual(
			["pytest", "base.txt", "colorama"],
			[entry.Path.name if isinstance(entry, RequirementsFile) else entry.name for entry in entries]
		)

	def test_EveryFileKnowsItsParentAndRoot(self) -> None:
		"""A file knows what referenced it and what the tree was read from, so a requirement can name its entrypoint."""
		with TemporaryDirectory() as directory:
			root = Path(directory)
			self._write(root, "leaf.txt", "colorama ~= 0.4.6\n")
			self._write(root, "base.txt", "-r leaf.txt\n")
			path = self._write(root, "requirements.txt", "-r base.txt\n")

			requirementsFile = RequirementsFile.Parse(path)
			base = next(iter(requirementsFile.ReferencedFiles))
			leaf = next(iter(base.ReferencedFiles))

		self.assertIsNone(requirementsFile.Parent)
		self.assertIs(requirementsFile, requirementsFile.Root)
		self.assertIs(base, leaf.Parent)
		self.assertIs(requirementsFile, leaf.Root)

	def test_Hierarchy(self) -> None:
		"""The chain from the root down to a file, at every depth of a three-level tree."""
		with TemporaryDirectory() as directory:
			root = Path(directory)
			self._write(root, "leaf.txt", "colorama ~= 0.4.6\n")
			self._write(root, "base.txt", "-r leaf.txt\n")
			path = self._write(root, "requirements.txt", "-r base.txt\n")

			requirementsFile = RequirementsFile.Parse(path)
			base = next(iter(requirementsFile.ReferencedFiles))
			leaf = next(iter(base.ReferencedFiles))

		self.assertEqual((requirementsFile,),             requirementsFile.Hierarchy)
		self.assertEqual((requirementsFile, base),        base.Hierarchy)
		self.assertEqual((requirementsFile, base, leaf),  leaf.Hierarchy)

	def test_TheRootKnowsEveryFileOfItsTree(self) -> None:
		"""What a documentation build registers for rebuild-on-change, and what detects a cycle while reading."""
		with TemporaryDirectory() as directory:
			# deliberately not resolved: this is the spelling macOS and Windows hand a build, and the mapping has to
			# key it the same way it keys a '-r' reference
			root = Path(directory)
			self._write(root, "base.txt", "pyTooling >= 8.0\n")
			self._write(root, "sub/leaf.txt", "colorama ~= 0.4.6\n")
			path = self._write(root, "requirements.txt", """
				-r base.txt
				-r sub/leaf.txt
			""")

			requirementsFile = RequirementsFile.Parse(path)

		self.assertEqual(
			{path.resolve(), (root / "base.txt").resolve(), (root / "sub/leaf.txt").resolve()},
			set(requirementsFile.AnalyzedRequirementFiles)
		)
		self.assertEqual(3, len(list(requirementsFile.IterateTree())))

	def test_Includes_NearerStatementWins(self) -> None:
		"""A requirement stated by the entrypoint overrides the same package required by a file it includes."""
		with TemporaryDirectory() as directory:
			root = Path(directory)
			self._write(root, "base.txt", "pytest ~= 8.0\n")
			path = self._write(root, "requirements.txt", """
				-r base.txt
				pytest ~= 9.1
			""")

			requirements = {req.name: req for req in RequirementsFile.Parse(path).AllRequirements}

		self.assertEqual("~=9.1", str(requirements["pytest"].specifier))

	def test_AllRequirements_KeepTheFileOrder(self) -> None:
		"""A ``-r`` line contributes where it stands, so a reference in the middle doesn't reorder the file."""
		with TemporaryDirectory() as directory:
			root = Path(directory)
			self._write(root, "base.txt", "pyTooling >= 8.0\nsphinx ~= 9.1\n")
			path = self._write(root, "requirements.txt", """
				pytest ~= 9.1
				-r base.txt
				colorama ~= 0.4.6
			""")

			allRequirements = [req.name for req in RequirementsFile.Parse(path).AllRequirements]

		self.assertEqual(["pytest", "pyTooling", "sphinx", "colorama"], allRequirements)

	def test_AllRequirements_TheOverridingStatementKeepsThePosition(self) -> None:
		"""A nearer statement wins on version, but the package stays where the reference first placed it."""
		with TemporaryDirectory() as directory:
			root = Path(directory)
			self._write(root, "base.txt", "pytest ~= 8.0\nsphinx ~= 9.1\n")
			path = self._write(root, "requirements.txt", """
				-r base.txt
				colorama ~= 0.4.6
				pytest ~= 9.1
			""")

			allRequirements = list(RequirementsFile.Parse(path).AllRequirements)

		self.assertEqual(["pytest", "sphinx", "colorama"], [req.name for req in allRequirements])
		self.assertEqual("~=9.1", str(allRequirements[0].specifier))

	def test_AllRequirements_Extras(self) -> None:
		"""A requirement gets the extras of all its statements, the stated requirements aren't changed."""
		with TemporaryDirectory() as directory:
			root = Path(directory)
			self._write(root, "common.txt", "pyTooling[terminal] >= 8.0\nsphinx ~= 9.1\n")
			self._write(root, "base.txt", "-r common.txt\npyTooling[yaml] >= 9.0; python_version > '3.10'\n")
			path = self._write(root, "requirements.txt", "PyTooling >= 10.0\n-r base.txt\n")

			requirementsFile = RequirementsFile.Parse(path)
			allRequirements =  list(requirementsFile.AllRequirements)

		self.assertEqual(["PyTooling", "sphinx"], [req.name for req in allRequirements])
		self.assertEqual({"terminal", "yaml"}, allRequirements[0].extras)
		self.assertEqual(">=10.0", str(allRequirements[0].specifier))
		self.assertIsNone(allRequirements[0].marker)
		self.assertEqual(set(), allRequirements[1].extras)
		self.assertEqual([set()], [req.extras for req in requirementsFile.Requirements])

	def test_Includes_Cycle(self) -> None:
		"""A cycle of ``-r`` lines is raised, not read once and hidden - nobody writes one on purpose."""
		with TemporaryDirectory() as directory:
			root = Path(directory)
			self._write(root, "other.txt", "-r requirements.txt\ncolorama ~= 0.4.6\n")
			path = self._write(root, "requirements.txt", """
				-r other.txt
				pytest ~= 9.1
			""")

			with self.assertRaises(CircularRequirementsFileError) as exceptionCapture:
				RequirementsFile.Parse(path)

		self.assertIn("other.txt", str(exceptionCapture.exception))

	def test_Includes_SelfReference(self) -> None:
		"""The shortest cycle there is."""
		with TemporaryDirectory() as directory:
			path = self._write(Path(directory), "requirements.txt", "-r requirements.txt\n")

			with self.assertRaises(CircularRequirementsFileError) as context:
				RequirementsFile.Parse(path)

		self.assertEqual(
			f"Requirements file '{path.resolve()}' referenced in '{path}' line 1 is already being read.",
			str(context.exception)
		)
		self.assertEqual([f"Chain: {path} → {path.resolve()}"], context.exception.__notes__)
		self.assertEqual(path.resolve(), context.exception.FilePath)
		self.assertEqual(path, context.exception.ReferencedIn)
		self.assertEqual(1, context.exception.LineNumber)

	def test_Includes_Diamond(self) -> None:
		"""Two files referencing the same third one is no cycle: it's read once, the second ``-r`` is a reference."""
		with TemporaryDirectory() as directory:
			root = Path(directory)
			common = self._write(root, "requirements.txt", "packaging >= 25.0\n")
			self._write(root, "tests/unit/requirements.txt", "-r ../../requirements.txt\npytest ~= 9.0\n")
			self._write(root, "tests/typing/requirements.txt", "-r ../../requirements.txt\nmypy ~= 2.3\n")
			path = self._write(root, "tests/requirements.txt", """
				-r unit/requirements.txt
				-r typing/requirements.txt
			""")

			requirementsFile = RequirementsFile.Parse(path)

			unit, typing = requirementsFile.ReferencedFiles
			shared, = unit.ReferencedFiles
			reference, = typing.FileReferences

			self.assertEqual(["packaging", "pytest", "mypy"], [req.name for req in requirementsFile.AllRequirements])
			self.assertEqual(4, len(requirementsFile.AnalyzedRequirementFiles))
			self.assertIs(shared, requirementsFile.AnalyzedRequirementFiles[common.resolve()])
			self.assertIs(unit, shared.Parent)
			self.assertEqual([], list(typing.ReferencedFiles))
			self.assertIs(shared, reference.Target)
			self.assertIs(typing, reference.Parent)
			self.assertEqual(common.resolve(), reference.Path)
			self.assertEqual(["packaging", "mypy"], [req.name for req in typing.AllRequirements])
			self.assertEqual([requirementsFile, unit, shared, typing], list(requirementsFile.IterateTree()))

	def test_Includes_ThreeTimes(self) -> None:
		"""Every inclusion after the first one is a reference to the same file, also one in the root itself."""
		with TemporaryDirectory() as directory:
			root = Path(directory)
			self._write(root, "base.txt", "pyTooling >= 10.0\n")
			self._write(root, "a.txt", "-r base.txt\n")
			self._write(root, "b.txt", "-r base.txt\n")
			path = self._write(root, "requirements.txt", """
				-r a.txt
				-r b.txt
				-r base.txt
				pyTooling >= 10.0.0rc4
			""")

			requirementsFile = RequirementsFile.Parse(path)

			a, b = requirementsFile.ReferencedFiles
			base, = a.ReferencedFiles
			bReference, = b.FileReferences
			rootReference, = requirementsFile.FileReferences

			self.assertIs(base, bReference.Target)
			self.assertIs(base, rootReference.Target)
			self.assertEqual(4, len(requirementsFile.AnalyzedRequirementFiles))
			requirement, = requirementsFile.AllRequirements
			self.assertEqual(">=10.0.0rc4", str(requirement.specifier))

	def test_Includes_CycleThroughDiamond(self) -> None:
		"""A file referenced while it's still being read is a cycle, also next to a diamond."""
		with TemporaryDirectory() as directory:
			root = Path(directory)
			self._write(root, "base.txt", "-r requirements.txt\n")
			self._write(root, "a.txt", "-r base.txt\n")
			path = self._write(root, "requirements.txt", "-r a.txt\n")

			with self.assertRaises(CircularRequirementsFileError) as context:
				RequirementsFile.Parse(path)

		self.assertEqual(path.resolve(), context.exception.FilePath)

	def test_BrokenRequirement(self) -> None:
		"""A line that isn't a requirement is reported, and the rest of the file is still read."""
		with TemporaryDirectory() as directory:
			path = self._write(Path(directory), "requirements.txt", """
				pytest ~= 9.1
				this is not a requirement
				colorama ~= 0.4.6
			""")

			with WarningCollector(handler=lambda warning: False) as collector:
				requirementsFile = RequirementsFile.Parse(path)

		self.assertEqual(["pytest", "colorama"], [req.name for req in requirementsFile.Requirements])
		self.assertEqual(1, len(collector.Warnings))
		warning = collector.Warnings[0]
		self.assertIsInstance(warning, UnparsableRequirementWarning)
		self.assertIsInstance(warning, BrokenRequirementWarning)
		self.assertEqual("this is not a requirement", warning.Line)
		self.assertEqual(path, warning.FilePath)
		self.assertEqual(2, warning.LineNumber)

	def test_BrokenRequirement_Uncollected(self) -> None:
		"""Without a collector, the critical warning raises an :exc:`~pyTooling.Warning.UnhandledCriticalWarningError`."""
		with TemporaryDirectory() as directory:
			path = self._write(Path(directory), "requirements.txt", """
				pytest ~= 9.1
				this is not a requirement
			""")

			with self.assertRaises(UnhandledCriticalWarningError) as context:
				RequirementsFile.Parse(path)

		self.assertIsInstance(context.exception.__cause__, UnparsableRequirementWarning)

	def test_MissingFile(self) -> None:
		"""A requirements file that doesn't exist is an error, not an empty list."""
		with TemporaryDirectory() as directory:
			with self.assertRaises(RequirementsFileNotFoundError) as exceptionCapture:
				RequirementsFile.Parse(Path(directory) / "nothing.txt")

		self.assertIsInstance(exceptionCapture.exception.__cause__, FileNotFoundError)

	def test_RequirementsFileNotFoundError_Bases(self) -> None:
		self.assertTrue(issubclass(RequirementsFileNotFoundError, FileNotFoundError))
		self.assertTrue(issubclass(RequirementsFileNotFoundError, DependencyError))

	def test_MissingReferencedFile(self) -> None:
		"""A ``-r`` line referencing a file that doesn't exist is an error, too."""
		with TemporaryDirectory() as directory:
			path = self._write(Path(directory), "requirements.txt", "-r nothing.txt\n")

			with self.assertRaises(RequirementsFileNotFoundError) as context:
				RequirementsFile.Parse(path)

		self.assertEqual(
			f"Requirements file '{(path.parent / 'nothing.txt').resolve()}' does not exist.",
			str(context.exception)
		)
		self.assertEqual((path.parent / 'nothing.txt').resolve(), context.exception.FilePath)

	def test_RequirementsFileErrors_MessageOnly(self) -> None:
		"""The paths and the line number are required: raising an exception with a message only is a 'TypeError'."""
		with self.assertRaises(TypeError) as notFoundCapture:
			raise RequirementsFileNotFoundError("Missing file.")

		self.assertIn("'filePath'", str(notFoundCapture.exception))

		with self.assertRaises(TypeError) as circularCapture:
			raise CircularRequirementsFileError("Cycle.")

		self.assertIn("'filePath'", str(circularCapture.exception))
		self.assertIn("'referencedIn'", str(circularCapture.exception))
		self.assertIn("'lineNumber'", str(circularCapture.exception))

	def test_Parse_PathIsNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			RequirementsFile.Parse(None)

		self.assertEqual("Parameter 'path' is None.", str(context.exception))

	def test_Parse_PathWrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			RequirementsFile.Parse("requirements.txt")

		self.assertEqual("Parameter 'path' is not of type 'Path'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)


class RequirementsFileInstantiation(Testcase):
	"""Building a requirements file by hand, without reading one."""

	def test_Empty(self) -> None:
		path =             Path("requirements.txt")
		requirementsFile = RequirementsFile(path)

		self.assertIs(path, requirementsFile.Path)
		self.assertIsNone(requirementsFile.Parent)
		self.assertIs(requirementsFile, requirementsFile.Root)
		self.assertEqual([], requirementsFile.Entries)
		self.assertEqual({path.resolve(): requirementsFile}, requirementsFile.AnalyzedRequirementFiles)
		self.assertIsNone(requirementsFile.AnalysisDuration)
		self.assertEqual(0, len(requirementsFile))

	def test_AnalysisDuration(self) -> None:
		duration =         timedelta(milliseconds=5)
		requirementsFile = RequirementsFile(Path("requirements.txt"), analysisDuration=duration)

		self.assertEqual(duration, requirementsFile.AnalysisDuration)
		self.assertIs(Duration, type(requirementsFile.AnalysisDuration))

	def test_AnalysisDurationWrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = RequirementsFile(Path("requirements.txt"), analysisDuration=0.005)

		self.assertEqual("Parameter 'analysisDuration' is not of type 'timedelta'.", str(context.exception))
		self.assertListEqual(["Got type 'float'."], context.exception.__notes__)

	def test_Entries(self) -> None:
		pytest =           Requirement("pytest ~= 9.1")
		colorama =         Requirement("colorama ~= 0.4.6")
		requirementsFile = RequirementsFile(Path("requirements.txt"), [pytest, colorama])

		self.assertEqual([pytest, colorama], requirementsFile.Entries)
		self.assertEqual([pytest, colorama], list(requirementsFile.Requirements))
		self.assertEqual(2, len(requirementsFile))

	def test_Entries_ReferencedFile(self) -> None:
		"""A file given as an entry is referenced: it and the files it references join the tree."""
		leaf =             RequirementsFile(Path("leaf.txt"), [Requirement("colorama ~= 0.4.6")])
		base =             RequirementsFile(Path("base.txt"), [leaf])
		pytest =           Requirement("pytest ~= 9.1")
		requirementsFile = RequirementsFile(Path("requirements.txt"), [pytest, base])

		self.assertEqual([pytest, base], requirementsFile.Entries)
		self.assertIs(requirementsFile, base.Parent)
		self.assertIs(base, leaf.Parent)
		self.assertIs(requirementsFile, base.Root)
		self.assertIs(requirementsFile, leaf.Root)
		self.assertIsNone(base.AnalyzedRequirementFiles)
		self.assertIsNone(leaf.AnalyzedRequirementFiles)
		self.assertEqual(
			{
				Path("requirements.txt").resolve(): requirementsFile,
				Path("base.txt").resolve():         base,
				Path("leaf.txt").resolve():         leaf
			},
			requirementsFile.AnalyzedRequirementFiles
		)
		self.assertEqual((requirementsFile, base, leaf), leaf.Hierarchy)

	def test_Parent(self) -> None:
		"""A file naming its parent is referenced by it."""
		requirementsFile = RequirementsFile(Path("requirements.txt"))
		base =             RequirementsFile(Path("base.txt"), parent=requirementsFile)

		self.assertIs(requirementsFile, base.Parent)
		self.assertIs(requirementsFile, base.Root)
		self.assertEqual([base], requirementsFile.Entries)
		self.assertIsNone(base.AnalyzedRequirementFiles)
		self.assertIs(base, requirementsFile.AnalyzedRequirementFiles[Path("base.txt").resolve()])

	def test_PathIsNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			RequirementsFile(None)

		self.assertEqual("Parameter 'path' is None.", str(context.exception))

	def test_PathWrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			RequirementsFile("requirements.txt")

		self.assertEqual("Parameter 'path' is not of type 'Path'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)

	def test_EntriesNotIterable(self) -> None:
		with self.assertRaises(TypeError) as context:
			RequirementsFile(Path("requirements.txt"), 42)

		self.assertEqual("Parameter 'entries' is not iterable.", str(context.exception))
		self.assertEqual(["Got type 'int'."], context.exception.__notes__)

	def test_EntriesElementIsNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			RequirementsFile(Path("requirements.txt"), [None])

		self.assertEqual("An element of parameter 'entries' is None.", str(context.exception))

	def test_EntriesElementWrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			RequirementsFile(Path("requirements.txt"), ["pytest ~= 9.1"])

		self.assertEqual(
			"An element of parameter 'entries' is not of type 'Requirement', 'RequirementsFile' or "
			"'RequirementsFileReference'.",
			str(context.exception)
		)
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)

	def test_EntriesElementAlreadyReferenced(self) -> None:
		"""A file belongs to one tree; giving a referenced file to a second one is an error."""
		base = RequirementsFile(Path("base.txt"))
		RequirementsFile(Path("requirements.txt"), [base])

		with self.assertRaises(AlreadyInRequirementsTreeError) as context:
			RequirementsFile(Path("other.txt"), [base])

		self.assertEqual(
			"Requirements file 'base.txt' is referenced by 'requirements.txt' already.",
			str(context.exception)
		)

	def test_ParentWrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			RequirementsFile(Path("requirements.txt"), parent="requirements.txt")

		self.assertEqual("Parameter 'parent' is not of type 'RequirementsFile'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Entries_Reference(self) -> None:
		"""A reference given in ``entries`` is stated by that file; ``AllRequirements`` yields its target once."""
		base =      RequirementsFile(Path("base.txt"), [Requirement("pyTooling >= 10.0")])
		unit =      RequirementsFile(Path("unit.txt"), [base])
		reference = RequirementsFileReference(Path("base.txt"), base)
		typing =    RequirementsFile(Path("typing.txt"), [reference, Requirement("mypy ~= 2.3")])
		root =      RequirementsFile(Path("requirements.txt"), [unit, typing])

		self.assertIs(typing, reference.Parent)
		self.assertIs(base, reference.Target)
		self.assertEqual([reference], list(typing.FileReferences))
		self.assertEqual(["pyTooling", "mypy"], [req.name for req in root.AllRequirements])
		self.assertEqual("base.txt (referenced before)", str(reference))
		self.assertEqual("typing.txt: 1 requirement(s), 1 referenced file(s)", str(typing))

	def test_Reference_Parent(self) -> None:
		base =      RequirementsFile(Path("base.txt"))
		parent =    RequirementsFile(Path("requirements.txt"))
		reference = RequirementsFileReference(Path("base.txt"), base, parent=parent)

		self.assertIs(parent, reference.Parent)
		self.assertEqual([reference], parent.Entries)

	def test_Reference_Unstated(self) -> None:
		reference = RequirementsFileReference(Path("base.txt"), RequirementsFile(Path("base.txt")))

		self.assertIsNone(reference.Parent)

	def test_Reference_PathIsNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			RequirementsFileReference(None, RequirementsFile(Path("base.txt")))

		self.assertEqual("Parameter 'path' is None.", str(context.exception))

	def test_Reference_PathWrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			RequirementsFileReference("base.txt", RequirementsFile(Path("base.txt")))

		self.assertEqual("Parameter 'path' is not of type 'Path'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Reference_TargetIsNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			RequirementsFileReference(Path("base.txt"), None)

		self.assertEqual("Parameter 'target' is None.", str(context.exception))

	def test_Reference_TargetWrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			RequirementsFileReference(Path("base.txt"), "base.txt")

		self.assertEqual("Parameter 'target' is not of type 'RequirementsFile'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Reference_ParentWrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			RequirementsFileReference(Path("base.txt"), RequirementsFile(Path("base.txt")), parent="requirements.txt")

		self.assertEqual("Parameter 'parent' is not of type 'RequirementsFile'.", str(context.exception))

	def test_EntriesElementAlreadyStated(self) -> None:
		"""A reference belongs to one file; giving it to a second one is an error."""
		reference = RequirementsFileReference(Path("base.txt"), RequirementsFile(Path("base.txt")))
		RequirementsFile(Path("unit.txt"), [reference])

		with self.assertRaises(AlreadyInRequirementsTreeError) as context:
			RequirementsFile(Path("typing.txt"), [reference])

		self.assertEqual(
			"Reference to requirements file 'base.txt' is stated by 'unit.txt' already.",
			str(context.exception)
		)


class PyProjectFiles(Testcase):
	"""Reading the build requirements of a ``pyproject.toml`` file."""

	@staticmethod
	def _write(directory: Path, content: str) -> Path:
		path = directory / "pyproject.toml"
		path.write_text(dedent(content).lstrip(), encoding="utf-8")

		return path

	def test_BuildRequirements(self) -> None:
		"""Version specifiers, extras and environment markers are kept, in the order the file states them."""
		with TemporaryDirectory() as directory:
			path = self._write(Path(directory), """
				[build-system]
				requires = [
					"setuptools >= 80.0",
					"pyTooling[packaging] ~= 10.0",
					"tomli >= 2.0; python_version < '3.11'"
				]
				build-backend = "setuptools.build_meta"

				[project]
				name = "example"
			""")

			pyProjectFile = PyProjectFile.Parse(path)

		self.assertIs(path, pyProjectFile.Path)
		self.assertEqual(3, len(pyProjectFile.BuildRequirements))

		setuptools, pyTooling, tomli = pyProjectFile.BuildRequirements
		self.assertEqual("setuptools", setuptools.name)
		self.assertEqual(">=80.0", str(setuptools.specifier))
		self.assertEqual("pyTooling", pyTooling.name)
		self.assertEqual({"packaging"}, pyTooling.extras)
		self.assertEqual("~=10.0", str(pyTooling.specifier))
		self.assertEqual("tomli", tomli.name)
		self.assertEqual('python_version < "3.11"', str(tomli.marker))
		self.assertEqual(f"{path}: 3 build requirement(s)", str(pyProjectFile))

	def test_AnalysisDuration(self) -> None:
		with TemporaryDirectory() as directory:
			path = self._write(Path(directory), """
				[build-system]
				requires = ["setuptools >= 80.0"]
			""")

			pyProjectFile = PyProjectFile.Parse(path)

		self.assertIs(Duration, type(pyProjectFile.AnalysisDuration))
		self.assertGreater(pyProjectFile.AnalysisDuration, timedelta(0))

	def test_NoBuildSystem(self) -> None:
		"""A file without a ``[build-system]`` table states no build requirements; no defaults are filled in."""
		with TemporaryDirectory() as directory:
			path = self._write(Path(directory), """
				[project]
				name = "example"
			""")

			pyProjectFile = PyProjectFile.Parse(path)

		self.assertEqual([], pyProjectFile.BuildRequirements)

	def test_NoRequires(self) -> None:
		"""A ``[build-system]`` table must have the key ``requires`` (PEP 518)."""
		with TemporaryDirectory() as directory:
			path = self._write(Path(directory), """
				[build-system]
				build-backend = "setuptools.build_meta"
			""")

			with self.assertRaises(PyProjectFileError) as context:
				PyProjectFile.Parse(path)

		self.assertEqual(f"Key 'build-system' in '{path}' has no key 'requires'.", str(context.exception))
		self.assertIs(path, context.exception.FilePath)

	def test_BuildSystemNotATable(self) -> None:
		with TemporaryDirectory() as directory:
			path = self._write(Path(directory), """
				build-system = "setuptools"
			""")

			with self.assertRaises(PyProjectFileError) as context:
				PyProjectFile.Parse(path)

		self.assertEqual(f"Key 'build-system' in '{path}' is not a table.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertIs(path, context.exception.FilePath)

	def test_RequiresNotAList(self) -> None:
		with TemporaryDirectory() as directory:
			path = self._write(Path(directory), """
				[build-system]
				requires = "setuptools >= 80.0"
			""")

			with self.assertRaises(PyProjectFileError) as context:
				PyProjectFile.Parse(path)

		self.assertEqual(f"Key 'build-system.requires' in '{path}' is not a list.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertIs(path, context.exception.FilePath)

	def test_RequiresElementNotAString(self) -> None:
		with TemporaryDirectory() as directory:
			path = self._write(Path(directory), """
				[build-system]
				requires = ["setuptools >= 80.0", 42]
			""")

			with self.assertRaises(PyProjectFileError) as context:
				PyProjectFile.Parse(path)

		self.assertEqual(
			f"An element of key 'build-system.requires' in '{path}' is not of type 'str'.",
			str(context.exception)
		)
		self.assertEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertIs(path, context.exception.FilePath)

	def test_InvalidTOML(self) -> None:
		with TemporaryDirectory() as directory:
			path = self._write(Path(directory), """
				[build-system
				requires = ["setuptools >= 80.0"]
			""")

			with self.assertRaises(PyProjectFileError) as context:
				PyProjectFile.Parse(path)

		self.assertEqual(f"Project file '{path}' is not valid TOML.", str(context.exception))
		self.assertIsInstance(context.exception.__cause__, TOMLDecodeError)
		self.assertIs(path, context.exception.FilePath)

	def test_BrokenRequirement(self) -> None:
		"""A string that isn't a requirement is reported, and the other strings are still read."""
		with TemporaryDirectory() as directory:
			path = self._write(Path(directory), """
				[build-system]
				requires = ["setuptools >= 80.0", "this is not a requirement", "wheel"]
			""")

			with WarningCollector(handler=lambda warning: False) as collector:
				pyProjectFile = PyProjectFile.Parse(path)

		self.assertEqual(["setuptools", "wheel"], [req.name for req in pyProjectFile.BuildRequirements])
		self.assertEqual(1, len(collector.Warnings))
		warning = collector.Warnings[0]
		self.assertIsInstance(warning, UnparsableRequirementWarning)
		self.assertEqual(f"Build requirement 'this is not a requirement' in '{path}' can't be parsed.", str(warning))
		self.assertEqual("this is not a requirement", warning.Line)
		self.assertEqual(path, warning.FilePath)
		self.assertIsNone(warning.LineNumber)

	def test_BrokenRequirement_Uncollected(self) -> None:
		"""Without a collector, the critical warning raises an :exc:`~pyTooling.Warning.UnhandledCriticalWarningError`."""
		with TemporaryDirectory() as directory:
			path = self._write(Path(directory), """
				[build-system]
				requires = ["this is not a requirement"]
			""")

			with self.assertRaises(UnhandledCriticalWarningError) as context:
				PyProjectFile.Parse(path)

		self.assertIsInstance(context.exception.__cause__, UnparsableRequirementWarning)

	def test_MissingFile(self) -> None:
		with TemporaryDirectory() as directory:
			path = Path(directory) / "pyproject.toml"

			with self.assertRaises(PyProjectFileNotFoundError) as context:
				PyProjectFile.Parse(path)

		self.assertEqual(f"Project file '{path}' does not exist.", str(context.exception))
		self.assertIsInstance(context.exception.__cause__, FileNotFoundError)
		self.assertIs(path, context.exception.FilePath)

	def test_PyProjectFileErrors_Bases(self) -> None:
		self.assertTrue(issubclass(PyProjectFileNotFoundError, FileNotFoundError))
		self.assertTrue(issubclass(PyProjectFileNotFoundError, DependencyError))
		self.assertTrue(issubclass(PyProjectFileError, DependencyError))

	def test_PyProjectFileErrors_MessageOnly(self) -> None:
		"""The path is required: raising an exception with a message only is a 'TypeError'."""
		with self.assertRaises(TypeError) as notFoundCapture:
			raise PyProjectFileNotFoundError("Missing file.")

		self.assertIn("'filePath'", str(notFoundCapture.exception))

		with self.assertRaises(TypeError) as errorCapture:
			raise PyProjectFileError("Invalid file.")

		self.assertIn("'filePath'", str(errorCapture.exception))

	def test_Parse_PathIsNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			PyProjectFile.Parse(None)

		self.assertEqual("Parameter 'path' is None.", str(context.exception))

	def test_Parse_PathWrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			PyProjectFile.Parse("pyproject.toml")

		self.assertEqual("Parameter 'path' is not of type 'Path'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)


class PyProjectFileInstantiation(Testcase):
	"""Describing a ``pyproject.toml`` file by hand, without reading one."""

	def test_Empty(self) -> None:
		path =          Path("pyproject.toml")
		pyProjectFile = PyProjectFile(path)

		self.assertIs(path, pyProjectFile.Path)
		self.assertEqual([], pyProjectFile.BuildRequirements)
		self.assertIsNone(pyProjectFile.AnalysisDuration)
		self.assertEqual("pyproject.toml: 0 build requirement(s)", str(pyProjectFile))

	def test_BuildRequirements(self) -> None:
		setuptools =    Requirement("setuptools >= 80.0")
		wheel =         Requirement("wheel")
		pyProjectFile = PyProjectFile(Path("pyproject.toml"), (setuptools, wheel))

		self.assertEqual([setuptools, wheel], pyProjectFile.BuildRequirements)

	def test_AnalysisDuration(self) -> None:
		duration =      timedelta(milliseconds=5)
		pyProjectFile = PyProjectFile(Path("pyproject.toml"), analysisDuration=duration)

		self.assertEqual(duration, pyProjectFile.AnalysisDuration)
		self.assertIs(Duration, type(pyProjectFile.AnalysisDuration))

	def test_PathIsNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			PyProjectFile(None)

		self.assertEqual("Parameter 'path' is None.", str(context.exception))

	def test_PathWrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			PyProjectFile("pyproject.toml")

		self.assertEqual("Parameter 'path' is not of type 'Path'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)

	def test_BuildRequirementsNotIterable(self) -> None:
		with self.assertRaises(TypeError) as context:
			PyProjectFile(Path("pyproject.toml"), 42)

		self.assertEqual("Parameter 'buildRequirements' is not iterable.", str(context.exception))
		self.assertEqual(["Got type 'int'."], context.exception.__notes__)

	def test_BuildRequirementsElementIsNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			PyProjectFile(Path("pyproject.toml"), [None])

		self.assertEqual("An element of parameter 'buildRequirements' is None.", str(context.exception))

	def test_BuildRequirementsElementWrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			PyProjectFile(Path("pyproject.toml"), ["setuptools >= 80.0"])

		self.assertEqual(
			"An element of parameter 'buildRequirements' is not of type 'Requirement'.",
			str(context.exception)
		)
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)

	def test_AnalysisDurationWrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			PyProjectFile(Path("pyproject.toml"), analysisDuration=0.005)

		self.assertEqual("Parameter 'analysisDuration' is not of type 'timedelta'.", str(context.exception))
		self.assertEqual(["Got type 'float'."], context.exception.__notes__)


@mark.skipif(not HAS_JSONSCHEMA, reason="Needs 'jsonschema', which can't be installed on PyPy for Windows.")
class PackageOverridesSchema(Testcase):
	"""The package-override file's structure is stated as a JSON schema, so an editor and CI check the same thing."""

	@staticmethod
	def _Validator(structure: SemanticVersion = LicenseOverrides.SCHEMA_VERSION_LATEST):
		"""A shipped schema (the latest by default) as a validator that reports every violation, not only the first."""
		from json                        import loads

		from pyTooling                   import Resources
		from pyTooling.Common            import readResourceFile

		schemaFile = LicenseOverrides.SCHEMA_FILES[structure]

		return Draft202012Validator(loads(readResourceFile(Resources, schemaFile)), format_checker=FormatChecker())

	def _Violations(self, document, structure: SemanticVersion = LicenseOverrides.SCHEMA_VERSION_LATEST) -> list:
		"""Return every violation the schema of 'structure' reports for 'document', each as 'path: message'."""
		return [f"{'/'.join(str(part) for part in error.path)}: {error.message}"
		        for error in self._Validator(structure).iter_errors(document)]

	@staticmethod
	def _Document(**overrides):
		document = {
			"format":     "0.2",
			"analysedAt": "2026-09-06T21:30:00+00:00",
			"packages":   {"colorama": {"license": "BSD-3-Clause"}},
		}
		document.update(overrides)

		return document

	def test_TheSchemaIsItselfValid(self) -> None:
		"""Compiling it is the check: an unusable schema can't be compiled."""
		Draft202012Validator.check_schema(self._Validator().schema)

	def test_EverySchemaVersionHasAFile(self) -> None:
		"""A structure version the parser accepts must have a schema to check a file of that version against."""
		from pyTooling                   import Resources
		from pyTooling.Common            import getResourceFile
		from pyTooling.Dependency.Python import LicenseOverrides

		self.assertIn(LicenseOverrides.SCHEMA_VERSION_LATEST, LicenseOverrides.SCHEMA_FILES)
		for schemaFile in LicenseOverrides.SCHEMA_FILES.values():
			self.assertTrue(getResourceFile(Resources, schemaFile).exists())

	def test_AMinimalDocumentIsAccepted(self) -> None:
		self.assertEqual([], self._Violations(self._Document()))

	def test_AnAnalysedAtIsRequired(self) -> None:
		"""'FromFile' rejects a file without one, so the schema has to as well."""
		self.assertNotEqual([], self._Violations({"format": "0.2", "packages": {}}))

	def test_NoPackagesIsAccepted(self) -> None:
		"""A file may state no packages: absent, empty, or every entry commented out (a null node)."""
		base = {"format": "0.2", "analysedAt": "2026-09-06T21:30:00+00:00"}

		self.assertEqual([], self._Violations(base))
		self.assertEqual([], self._Violations({**base, "packages": {}}))
		self.assertEqual([], self._Violations({**base, "packages": None}))

	def test_AVersionExpressionKeyIsAccepted(self) -> None:
		"""'chardet <7.0.0' is a package name followed by a version expression, which is a legal key."""
		document = self._Document(packages={"chardet <7.0.0": {"license": "LGPL-2.1-or-later"}})

		self.assertEqual([], self._Violations(document))

	def test_AnAnalysedAtDateIsRejected(self) -> None:
		"""'analysedAt' is a date-time; a bare date loads as a 'date' and the reader expects a 'datetime'."""
		self.assertNotEqual([], self._Violations(self._Document(analysedAt="2026-09-06")))
		self.assertEqual([], self._Violations(self._Document(analysedAt="2026-09-06T21:30:00+00:00")))

	def test_AnUnquotedFormatIsRejected(self) -> None:
		"""Unquoted, YAML reads '0.2' as a float, and a float loses a trailing zero."""
		self.assertNotEqual([], self._Violations(self._Document(format=0.2)))

	def test_VersionIsRejectedFromStructure02(self) -> None:
		"""Structure 0.2 renamed 'version' to 'format'."""
		self.assertNotEqual([], self._Violations(self._Document(version="0.2")))

	def test_AReleaseIsACalendarVersion(self) -> None:
		self.assertEqual([], self._Violations(self._Document(release="2026.12.6")))
		self.assertNotEqual([], self._Violations(self._Document(release="2026.12")))
		self.assertNotEqual([], self._Violations(self._Document(release="1.0.0")))

	def test_AMisspelledFieldIsRejected(self) -> None:
		"""'licenseUrl' instead of 'licenseURL' would otherwise be read as no statement at all."""
		document = self._Document(packages={"colorama": {"licenseUrl": "https://example.org/LICENSE"}})

		self.assertNotEqual([], self._Violations(document))

	def test_AnEmptyEntryIsRejected(self) -> None:
		self.assertNotEqual([], self._Violations(self._Document(packages={"colorama": {}})))

	def test_AJustificationIsAccepted(self) -> None:
		document = self._Document(packages={"colorama": {"license": "BSD-3-Clause", "justification": "Only a classifier."}})

		self.assertEqual([], self._Violations(document))

	def test_AJustificationAloneIsRejected(self) -> None:
		"""A justification explains a statement of its entry, so it can't stand alone."""
		document = self._Document(packages={"colorama": {"justification": "Only 'BSD License'."}})

		self.assertNotEqual([], self._Violations(document))

	def test_AFindingIsAccepted(self) -> None:
		document = self._Document(packages={"colorama": {"license": "BSD-3-Clause", "finding": "Reworded third clause."}})

		self.assertEqual([], self._Violations(document))

	def test_AFindingAloneIsRejected(self) -> None:
		"""A finding is a caveat on a statement of its entry, so it can't stand alone."""
		document = self._Document(packages={"colorama": {"finding": "Reworded third clause."}})

		self.assertNotEqual([], self._Violations(document))

	def test_AJustificationBesideARepositoryIsAccepted(self) -> None:
		document = self._Document(packages={"autoapi": {"repository": "https://example.org/r", "justification": "Docs."}})

		self.assertEqual([], self._Violations(document))

	def test_ARelativeLicenseURLIsRejected(self) -> None:
		"""A licenseURL is linked from a rendered table, so it has to be absolute."""
		document = self._Document(packages={"colorama": {"licenseURL": "LICENSE.txt"}})

		self.assertNotEqual([], self._Violations(document))

	def test_Structure01(self) -> None:
		"""Structure 0.1, which pyTooling still reads, has a schema of its own."""
		document = {
			"version":    "0.1",
			"analysedAt": "2026-09-06T21:30:00+00:00",
			"packages":   {
				"igraph >=0.11.9, <2": {"license": "GPL-2.0-or-later"},
				"igraph":              {"licenseURL": "https://GitHub.com/igraph/python-igraph/blob/main/LICENSE"}
			}
		}

		self.assertEqual([], self._Violations(document, SemanticVersion(0, 1)))

	def test_SharedOverrideFile(self) -> None:
		"""The shared file pyTooling ships is fetched by every repository, so it has to fit the schema too."""
		from ruamel.yaml import YAML

		document =               YAML(typ="safe").load(getResourceFile(Resources, "PackageOverrides.yaml"))
		document["analysedAt"] = document["analysedAt"].isoformat()

		self.assertEqual([], self._Violations(document))


class EmptyLicenseOverrideFiles(Testcase):
	"""A file may legitimately state no packages, including by having every entry commented out."""

	@staticmethod
	def _Write(directory: str, text: str) -> Path:
		path = Path(directory) / "overrides.yaml"
		path.write_text(dedent(text).lstrip(), encoding="utf-8")

		return path

	def test_EveryEntryCommentedOut(self) -> None:
		"""'packages:' with nothing under it is a null node, which a configuration has no type for."""
		with TemporaryDirectory() as directory:
			path = self._Write(directory, """
				version: "0.1"
				analysedAt: 2026-09-06T21:30:00+00:00
				packages:
				  # colorama:
				  #   license: BSD-3-Clause
			""")
			overrides = LicenseOverrides.FromFile(path)

		self.assertEqual(0, len(overrides))

	def test_AnEmptyMapping(self) -> None:
		with TemporaryDirectory() as directory:
			path = self._Write(directory, """
				version: "0.1"
				analysedAt: 2026-09-06T21:30:00+00:00
				packages: {}
			""")
			overrides = LicenseOverrides.FromFile(path)

		self.assertEqual(0, len(overrides))

	def test_APackagesScalarIsStillRejected(self) -> None:
		"""Tolerating a null node must not tolerate a 'packages' that is a scalar."""
		with TemporaryDirectory() as directory:
			path = self._Write(directory, """
				version: "0.1"
				analysedAt: 2026-09-06T21:30:00+00:00
				packages: 42
			""")
			with self.assertRaises(DependencyError) as exceptionCapture:
				LicenseOverrides.FromFile(path)

		self.assertIn("isn't a mapping", str(exceptionCapture.exception))


class IndexSessionRetries(Testcase):
	"""A package index is a third party over the network, so a transient failure is retried rather than reported."""

	@staticmethod
	def _Index() -> PythonPackageIndex:
		graph = PythonPackageDependencyGraph("retries")

		return PythonPackageIndex("index", "https://pypi.org", "https://pypi.org/pypi/", graph, LicenseOverrides())

	def test_TheSessionRetries(self) -> None:
		retries = self._Index()._session.get_adapter("https://pypi.org/pypi/colorama/json").max_retries

		self.assertEqual(RETRY_ATTEMPTS, retries.total)
		self.assertEqual(RETRY_BACKOFF, retries.backoff_factor)
		self.assertEqual(RETRY_STATUS_CODES, tuple(retries.status_forcelist))

	def test_TheAPIMayBeOnAnotherHost(self) -> None:
		"""Mounted per scheme, not per host, so an index serving its API elsewhere retries too."""
		session = self._Index()._session

		for url in ("https://pypi.org/pypi/x/json", "https://files.pythonhosted.org/x", "http://localhost/simple"):
			with self.subTest(url=url):
				self.assertEqual(RETRY_ATTEMPTS, session.get_adapter(url).max_retries.total)

	def test_OnlyIdempotentMethodsAreRetried(self) -> None:
		"""Retrying is safe because every request this index makes is a GET."""
		retries = self._Index()._session.get_adapter("https://pypi.org/").max_retries

		self.assertIn("GET", retries.allowed_methods)
		self.assertNotIn("POST", retries.allowed_methods)


class _ServerErrorSession:
	"""HTTP session answering every request with ``500 Internal Server Error``, so no request leaves the process."""

	def get(self, url: str) -> Response:
		"""
		Answer a GET request with ``500 Internal Server Error``.

		:param url: The requested URL.
		:returns:   A response with status code 500.
		"""
		response = Response()
		response.status_code = 500
		response.reason =      "Internal Server Error"
		response.url =         url

		return response


class NoSession(Testcase):
	"""Downloading details without a session raises, naming the project and, for a release, its version."""

	def _Project(self) -> Project:
		graph =   PythonPackageDependencyGraph("graph")
		index =   PythonPackageIndex("index", "https://index.org/", "https://api.index.org/v4/", graph=graph)
		project = Project("demo", "https://index.org/demo/", index=index)
		project._session = None
		return project

	def test_Project(self) -> None:
		with self.assertRaises(NoSessionAvailableError) as context:
			self._Project().DownloadDetails()

		self.assertEqual("demo", context.exception.ProjectName)
		self.assertIsNone(context.exception.Version)

	def test_Release(self) -> None:
		release = Release(PythonVersion.Parse("1.0"), datetime.now(), project=self._Project())
		release._session = None

		with self.assertRaises(NoSessionAvailableError) as context:
			release.DownloadDetails()

		self.assertEqual("demo", context.exception.ProjectName)
		self.assertEqual(PythonVersion.Parse("1.0"), context.exception.Version)

	def test_MessageOnly(self) -> None:
		with self.assertRaises(TypeError) as context:
			raise NoSessionAvailableError("No session.")

		self.assertIn("'projectName'", str(context.exception))


class HTTPErrors(Testcase):
	"""An HTTP error other than ``404 Not Found`` raises a ``PackageIndexError``, instead of being parsed as JSON."""

	def test_Project_ServerError(self) -> None:
		graph = PythonPackageDependencyGraph("graph")
		index = PythonPackageIndex("index", "https://index.org/", "https://api.index.org/v4/", graph=graph)
		index._session = _ServerErrorSession()
		project = Project("project", "https://index.org/project/", index=index)

		with self.assertRaises(PackageIndexError) as context:
			project.DownloadDetails()

		self.assertEqual("Package index responded 500 Internal Server Error for package 'project'.", str(context.exception))
		self.assertIsInstance(context.exception.__cause__, HTTPError)
		self.assertEqual("project", context.exception.ProjectName)
		self.assertIsNone(context.exception.Version)

	def test_Release_ServerError(self) -> None:
		graph = PythonPackageDependencyGraph("graph")
		index = PythonPackageIndex("index", "https://index.org/", "https://api.index.org/v4/", graph=graph)
		index._session = _ServerErrorSession()
		project = Project("project", "https://index.org/project/", index=index)
		release = Release(PythonVersion.Parse("v1.0.0"), datetime.now(), project=project)

		with self.assertRaises(PackageIndexError) as context:
			release.DownloadDetails()

		self.assertEqual(
			"Package index responded 500 Internal Server Error for release 'v1.0.0' of package 'project'.",
			str(context.exception)
		)
		self.assertIsInstance(context.exception.__cause__, HTTPError)
		self.assertEqual("project", context.exception.ProjectName)
		self.assertEqual(PythonVersion.Parse("v1.0.0"), context.exception.Version)

	def test_PackageIndexError_MessageOnly(self) -> None:
		"""The project's name is required: raising the exception with a message only is a 'TypeError'."""
		with self.assertRaises(TypeError) as context:
			raise PackageIndexError("Package index responded 500 Internal Server Error for package 'project'.")

		self.assertIn("'projectName'", str(context.exception))


class TypeHints(Testcase):
	def test_PropertyNamedLikeAClass(self) -> None:
		"""A field's annotation names the class, although the class body has a property of that name."""
		import pyTooling.Dependency.Python

		namespace = vars(pyTooling.Dependency.Python)
		hints =     get_type_hints(RequirementsFile, namespace)
		self.assertIs(Path, hints["_path"])
		self.assertIs(Path, get_args(get_args(hints["_analyzedRequirementFiles"])[0])[0])
		self.assertIs(Path, get_type_hints(RequirementsFileReference, namespace)["_path"])
		self.assertIs(Path, get_type_hints(PyProjectFile, namespace)["_path"])
		self.assertIs(Path, get_args(get_args(get_type_hints(LicenseOverrides, namespace)["SCHEMA_FILES"])[0])[1])
		self.assertIs(Path, get_args(get_type_hints(LicenseOverrides, namespace)["_path"])[0])
		self.assertIs(URL, get_type_hints(Distribution, namespace)["_url"])
		self.assertIs(URL, get_args(get_type_hints(Project, namespace)["_url"])[0])
		self.assertIs(URL, get_args(get_type_hints(Project, namespace)["_api"])[0])
		self.assertIs(URL, get_type_hints(PythonPackageIndex, namespace)["_url"])
		self.assertIs(URL, get_type_hints(PythonPackageIndex, namespace)["_api"])
		self.assertIs(LicenseOverrides, get_type_hints(PythonPackageIndex, namespace)["_licenseOverrides"])
