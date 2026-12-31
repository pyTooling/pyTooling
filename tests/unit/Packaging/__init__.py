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
Unit tests for :mod:`pyTooling.Packaging`: the helper functions, the version information read from a
package, and the description assembled for setuptools.
"""
from contextlib import redirect_stdout
from io         import StringIO
from pathlib    import Path
from typing     import Any, ClassVar

from pyTooling.Testing import Testcase
from pyTooling.Warning import WarningCollector


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class CollectingTestcase(Testcase):
	"""
	Describes this repository's package, whose :file:`doc/requirements.txt` names pyTooling.Sphinx by a direct reference.

	Each test runs within a :class:`~pyTooling.Warning.WarningCollector`, which collects the critical
	:exc:`~pyTooling.Packaging.DirectReferenceWarning`.
	"""

	def setUp(self) -> None:
		super().setUp()
		self.enterContext(WarningCollector())


class HelperFunctions(Testcase):
	def test_VersionInformation(self) -> None:
		from pyTooling.Packaging import extractVersionInformation

		versionInformation = extractVersionInformation(Path("pyTooling/Common/__init__.py"))
		self.assertIsInstance(versionInformation.Keywords, list)
		self.assertEqual(43, len(versionInformation.Keywords))

	def test_DescriptionFromModuleDocString(self) -> None:
		from pyTooling.Packaging import extractVersionInformation

		versionInformation = extractVersionInformation(Path("pyTooling/Common/__init__.py"))
		self.assertEqual("Common types, helper functions and classes.", versionInformation.Description)

	def test_loadReadmeTXT(self) -> None:
		from pyTooling.Packaging import loadReadmeFile

		readme = loadReadmeFile(Path("tests/pyPackage/README.txt"))
		self.assertIn("1. pyPackage", readme.Content)
		self.assertEqual("text/plain", readme.MimeType)

	def test_loadReadmeMD(self) -> None:
		from pyTooling.Packaging import loadReadmeFile

		readme = loadReadmeFile(Path("tests/pyPackage/README.md"))
		self.assertIn("# pyPackage", readme.Content)
		self.assertEqual("text/markdown", readme.MimeType)

	def test_loadReadmeReST(self) -> None:
		from pyTooling.Packaging import loadReadmeFile

		readme = loadReadmeFile(Path("tests/pyPackage/README.rst"))
		self.assertIn("pyPackage", readme.Content)
		self.assertIn("#########", readme.Content)
		self.assertEqual("text/x-rst", readme.MimeType)

	def test_loadReadmeOther(self) -> None:
		from pyTooling.Packaging import loadReadmeFile

		with self.assertRaises(ValueError):
			_ = loadReadmeFile(Path("tests/pyPackage/README.ascii"))

	def test_loadRequirements(self) -> None:
		from pyTooling.Packaging import loadRequirementsFile

		requirements = loadRequirementsFile(Path("doc/requirements.txt"))
		self.assertEqual(1, sum(1 for requirement in requirements if requirement.startswith("sphinx ")))
		self.assertEqual([], [requirement for requirement in requirements if "#" in requirement])

	def test_loadRequirementsGit(self) -> None:
		from pyTooling.Packaging import loadRequirementsFile

		requirements = loadRequirementsFile(Path("tests/data/Requirements/requirements.Git.txt"))
		self.assertEqual(2, len(requirements))

	def test_loadRequirementsRemoteZIP(self) -> None:
		from pyTooling.Packaging import loadRequirementsFile

		requirements = loadRequirementsFile(Path("tests/data/Requirements/requirements.HTTPS-ZIP.txt"))
		self.assertEqual(1, len(requirements))

	def test_loadRequirementsWithComments(self) -> None:
		"""A trailing comment isn't part of the requirement, while a URL's fragment is."""
		from pyTooling.Packaging import loadRequirementsFile

		requirements = loadRequirementsFile(Path("tests/data/Requirements/requirements.Comments.txt"))
		self.assertEqual([
			"colorama >= 0.4.6",
			"pyGHDL @ https://github.com/ghdl/ghdl/archive/master.zip",
			"pyTooling @ git+https://github.com/pyTooling/pyTooling.git@dev",
		], requirements)

	def test_loadRequirementsRecursive(self) -> None:
		from pyTooling.Packaging import loadRequirementsFile

		requirements = loadRequirementsFile(Path("tests/data/Requirements/requirements.txt"), debug=True)
		self.assertEqual(5, len(requirements))


class VersionInformation(Testcase):
	def test_VersionInformation(self) -> None:
		from pyTooling.Packaging import VersionInformation

		versionInfo = VersionInformation(
			author="Author",
			email="email",
			copyright="copyright",
			license="license",
			version="0.0.1",
			description="description",
			keywords=["keyword1", "keyword2"]
		)

		self.assertEqual("Author", versionInfo.Author)
		self.assertEqual("email", versionInfo.Email)
		self.assertEqual("copyright", versionInfo.Copyright)
		self.assertEqual("license", versionInfo.License)
		self.assertEqual("0.0.1", versionInfo.Version)
		self.assertEqual("description", versionInfo.Description)
		self.assertListEqual(["keyword1", "keyword2"], versionInfo.Keywords)


class Description(Testcase):
	"""The short description is the first paragraph of the package's module doc-string."""

	_DATA_DIRECTORY = Path("tests/data/Packaging")

	def _Description(self, fileName: str) -> str:
		from pyTooling.Packaging import extractVersionInformation

		return extractVersionInformation(self._DATA_DIRECTORY / fileName).Description

	def test_SingleParagraph(self) -> None:
		self.assertEqual("A package whose doc-string is a single line.", self._Description("SingleParagraph.py"))

	def test_WrappedParagraphIsFolded(self) -> None:
		"""A short description is one line, while a doc-string is wrapped to the source file's line length."""
		description = self._Description("WrappedParagraph.py")

		self.assertNotIn("\n", description)
		self.assertTrue(description.startswith("A package whose first paragraph is wrapped over several lines,"))
		self.assertTrue(description.endswith("a sentence describing a package is longer than a line."))

	def test_SecondParagraphIsNotPartOfIt(self) -> None:
		self.assertNotIn("second paragraph", self._Description("WrappedParagraph.py"))

	def test_EmphasisAroundTheWholeParagraphIsRemoved(self) -> None:
		"""Nothing renders ReST markup where a short description is displayed."""
		self.assertEqual("A package whose summary is emphasized as a whole.", self._Description("EmphasizedParagraph.py"))

	def test_EmphasisOfOneWordIsKept(self) -> None:
		"""Only emphasis wrapping the entire paragraph is markup around the description rather than inside it."""
		self.assertEqual("A package emphasizing **one word** of its summary.", self._Description("PartlyEmphasized.py"))

	def test_NoDocString(self) -> None:
		self.assertEqual("", self._Description("NoDocString.py"))


class SourceFileErrors(Testcase):
	"""What 'extractVersionInformation' does with a file it can't read."""

	def test_APathIsAPath(self) -> None:
		from pyTooling.Packaging import extractVersionInformation

		with self.assertRaises(TypeError) as exceptionCapture:
			extractVersionInformation("pyTooling/Common/__init__.py")

		self.assertEqual("Parameter 'sourceFile' is not of type 'Path'.", str(exceptionCapture.exception))
		self.assertEqual(["Got type 'str'."], exceptionCapture.exception.__notes__)

	def test_AMissingFileIsReportedWithItsCause(self) -> None:
		"""It used to 'raise FileNotFoundError' - the class - which discarded both the path and the cause."""
		from pyTooling.Packaging import extractVersionInformation, PackagingError

		missing = Path("tests/data/Packaging/ThereIsNoSuchFile.py")
		with self.assertRaises(PackagingError) as exceptionCapture:
			extractVersionInformation(missing)

		self.assertEqual(f"Source file '{missing}' couldn't be read.", str(exceptionCapture.exception))
		self.assertIsInstance(exceptionCapture.exception.__cause__, FileNotFoundError)

	def test_ADirectoryIsReportedToo(self) -> None:
		"""The 'except' is 'OSError', not 'FileNotFoundError' - every way a file can't be read means the same."""
		from pyTooling.Packaging import extractVersionInformation, PackagingError

		with self.assertRaises(PackagingError) as exceptionCapture:
			extractVersionInformation(Path("tests/data/Packaging"))

		self.assertIsInstance(exceptionCapture.exception.__cause__, OSError)


class MalformedKeywords(Testcase):
	"""A '__keywords__' that isn't a list of strings names the file, and keeps the reason as the cause."""

	_DATA_DIRECTORY = Path("tests/data/Packaging")

	def _Extract(self, fileName: str) -> None:
		from pyTooling.Packaging import extractVersionInformation

		extractVersionInformation(self._DATA_DIRECTORY / fileName)

	def test_AStringInsteadOfAList(self) -> None:
		from pyTooling.Packaging import PackagingError

		with self.assertRaises(PackagingError) as exceptionCapture:
			self._Extract("KeywordsAsString.py")

		self.assertIn("KeywordsAsString.py", str(exceptionCapture.exception))
		self.assertEqual(
			"Variable '__keywords__' should be a list of strings.",
			str(exceptionCapture.exception.__cause__)
		)

	def test_AListWithANonStringElement(self) -> None:
		from pyTooling.Packaging import PackagingError

		with self.assertRaises(PackagingError) as exceptionCapture:
			self._Extract("KeywordsWithNonString.py")

		self.assertEqual(
			"List elements in '__keywords__' should be strings.",
			str(exceptionCapture.exception.__cause__)
		)

	def test_AnythingElseNamesTheTypeItFound(self) -> None:
		from pyTooling.Packaging import PackagingError

		with self.assertRaises(PackagingError) as exceptionCapture:
			self._Extract("KeywordsAsDict.py")

		self.assertEqual(
			"Used unsupported type 'ast.Dict' for variable '__keywords__'.",
			str(exceptionCapture.exception.__cause__)
		)


class DescribePackage(CollectingTestcase):
	def test_PythonPackage(self) -> None:
		print()

		from pyTooling.Packaging import DescribePythonPackage

		packageName = "pyPackage.Tool"
		packagePath = Path("tests") / Path(packageName)

		packageInformation = DescribePythonPackage(
			packageName=packageName,
			description="Swiss army knife.",
			projectURL="https://",
			sourceCodeURL="https://",
			documentationURL="https://",
			issueTrackerCodeURL="https://",
			sourceFileWithVersion=packagePath / "__init__.py",
			keywords=("Swiss", "Knife")
		)

		self.assertEqual(16, len(packageInformation))
		self.assertEqual(packageName, packageInformation["name"])
		# TODO: more checks

	def test_PythonPackageWithoutDescription(self) -> None:
		"""Without the parameter, the package describes itself in its module doc-string."""
		print()

		from pyTooling.Packaging import DescribePythonPackage

		packageName = "pyPackage.Tool"
		packagePath = Path("tests") / Path(packageName)

		packageInformation = DescribePythonPackage(
			packageName=packageName,
			projectURL="https://",
			sourceCodeURL="https://",
			documentationURL="https://",
			issueTrackerCodeURL="https://",
			sourceFileWithVersion=packagePath / "__init__.py"
		)

		self.assertEqual(
			"An example package with a console script, used to test the packaging helpers for an installed tool.",
			packageInformation["description"]
		)

	def test_PythonPackageWithoutDescriptionAndWithoutDocString(self) -> None:
		"""Neither source of a description is a reason to publish a package without one."""
		print()

		from pyTooling.Exceptions import ToolingException
		from pyTooling.Packaging  import DescribePythonPackage

		with self.assertRaises(ToolingException) as context:
			_ = DescribePythonPackage(
				packageName="pyPackage.Tool",
				projectURL="https://",
				sourceCodeURL="https://",
				documentationURL="https://",
				issueTrackerCodeURL="https://",
				sourceFileWithVersion=Path("tests/data/Packaging/NoDocString.py")
			)

		self.assertIn("has no description", str(context.exception))

	def test_PythonPackageFromGitHub(self) -> None:
		print()

		from pyTooling.Packaging import DescribePythonPackageHostedOnGitHub

		packageName = "pyPackage"
		packagePath = Path("tests") / Path(packageName)

		packageInformation = DescribePythonPackageHostedOnGitHub(
			packageName=packageName,
			description="Swiss army knife.",
			gitHubNamespace=packageName,
			gitHubRepository=packageName,
			sourceFileWithVersion=packagePath / "__init__.py",
			requirementsFile=packagePath / "requirements.txt",
			documentationRequirementsFile=packagePath / "requirements.Doc.txt",
			unittestRequirementsFile=packagePath / "requirements.Test.txt",
			packagingRequirementsFile=packagePath / "requirements.Build.txt",
			additionalRequirements={
				"dist": ["Wheel"],
			}
		)

		self.assertEqual(16, len(packageInformation))
		self.assertEqual(packageName, packageInformation["name"])
		# TODO: more checks


class DirectReferences(Testcase):
	"""PyPI rejects direct references (``name @ URL``); extras leave them out, base requirements keep them."""

	_DIRECTORY = Path("tests/data/Packaging/DirectReferences")

	def _describe(self) -> tuple[dict, WarningCollector]:
		from pyTooling.Packaging import DescribePythonPackage

		with redirect_stdout(StringIO()):
			with WarningCollector() as warnings:
				packageInformation = DescribePythonPackage(
					packageName="pyPackage.Tool",
					description="Swiss army knife.",
					projectURL="https://",
					sourceCodeURL="https://",
					documentationURL="https://",
					issueTrackerCodeURL="https://",
					sourceFileWithVersion=Path("tests/pyPackage.Tool/__init__.py"),
					requirementsFile=self._DIRECTORY / "requirements.txt",
					documentationRequirementsFile=self._DIRECTORY / "requirements.Doc.txt",
					unittestRequirementsFile=self._DIRECTORY / "requirements.Test.txt",
					packagingRequirementsFile=None,
					additionalRequirements={
						"dist": ["wheel", "pyEDAA.Reports @ git+https://github.com/edaa-org/pyEDAA.Reports.git@dev"],
					}
				)

		return packageInformation, warnings

	def test_UncollectedWarning(self) -> None:
		"""Without a collector, a direct reference in an extra stops the description."""
		from pyTooling.Packaging import DescribePythonPackage, DirectReferenceWarning
		from pyTooling.Warning   import UnhandledCriticalWarningError

		with redirect_stdout(StringIO()):
			with self.assertRaises(UnhandledCriticalWarningError) as context:
				_ = DescribePythonPackage(
					packageName="pyPackage.Tool",
					description="Swiss army knife.",
					projectURL="https://",
					sourceCodeURL="https://",
					documentationURL="https://",
					issueTrackerCodeURL="https://",
					sourceFileWithVersion=Path("tests/pyPackage.Tool/__init__.py"),
					requirementsFile=self._DIRECTORY / "requirements.txt",
					documentationRequirementsFile=self._DIRECTORY / "requirements.Doc.txt",
					unittestRequirementsFile=None,
					packagingRequirementsFile=None
				)

		self.assertIsInstance(context.exception.__cause__, DirectReferenceWarning)

	def test_ExtrasWithoutDirectReferences(self) -> None:
		"""Every extra, also the ``all`` extra, keeps only requirements without a URL."""
		packageInformation, _ = self._describe()

		extras = packageInformation["extras_require"]
		self.assertListEqual(["sphinx ~= 9.1"], extras["doc"])
		self.assertListEqual(["pytest ~= 9.1"], extras["test"])
		self.assertListEqual(["wheel"], extras["dist"])
		self.assertSetEqual({"sphinx ~= 9.1", "pytest ~= 9.1", "wheel"}, set(extras["all"]))

	def test_BaseRequirementsUnchanged(self) -> None:
		"""A base requirement isn't removed: the package wouldn't work without it."""
		packageInformation, _ = self._describe()

		self.assertSetEqual(
			{"colorama >= 0.4.6", "pyTooling @ git+https://github.com/pyTooling/pyTooling.git@dev"},
			set(packageInformation["install_requires"])
		)

	def test_OneWarningPerRemovedRequirement(self) -> None:
		"""Each removed requirement is reported once, naming its extra and source; ``all`` adds no second warning."""
		from pyTooling.Packaging import DirectReferenceWarning

		_, warnings = self._describe()

		self.assertEqual(3, len(warnings))
		self.assertTrue(all(isinstance(warning, DirectReferenceWarning) for warning in warnings))

		messages = sorted(str(warning) for warning in warnings)
		self.assertIn(
			"'pyTooling.Sphinx[reports] @ git+https://github.com/pyTooling/pyTooling.Sphinx.git@dev'", messages[2]
		)
		self.assertIn(f"extra 'doc', from '{self._DIRECTORY / 'requirements.Doc.txt'}'", messages[2])
		self.assertIn("'pyGHDL @ https://github.com/ghdl/ghdl/archive/master.zip'", messages[1])
		self.assertIn(f"extra 'test', from '{self._DIRECTORY / 'requirements.Test.txt'}'", messages[1])
		self.assertIn("extra 'dist', from parameter 'additionalRequirements'", messages[0])

	def test_WarningFields(self) -> None:
		"""Each warning carries the requirement left out, its extra and the requirements file stating it."""
		_, warnings = self._describe()

		fields = sorted((warning.Extra, warning.Requirement, warning.FilePath) for warning in warnings)

		self.assertEqual(
			[
				("dist", "pyEDAA.Reports @ git+https://github.com/edaa-org/pyEDAA.Reports.git@dev", None),
				("doc", "pyTooling.Sphinx[reports] @ git+https://github.com/pyTooling/pyTooling.Sphinx.git@dev",
				 self._DIRECTORY / "requirements.Doc.txt"),
				("test", "pyGHDL @ https://github.com/ghdl/ghdl/archive/master.zip", self._DIRECTORY / "requirements.Test.txt"),
			],
			fields
		)

	def test_DirectReferenceWarning_MessageOnly(self) -> None:
		from pyTooling.Packaging import DirectReferenceWarning

		with self.assertRaises(TypeError) as context:
			_ = DirectReferenceWarning("Requirement is a direct reference.")

		self.assertIn("'requirement'", str(context.exception))
		self.assertIn("'extra'", str(context.exception))
		self.assertIn("'filePath'", str(context.exception))


class EntryPoints(CollectingTestcase):
	"""A package advertises what it offers; the describe-functions know which group it is declared in."""

	def test_APackageMayAdvertiseNothing(self) -> None:
		from pyTooling.Packaging import _collectEntryPoints

		self.assertIsNone(_collectEntryPoints(None, None, None))
		self.assertIsNone(_collectEntryPoints({}, {}, {}), "An empty mapping declares nothing.")

	def test_ConsoleScripts(self) -> None:
		from pyTooling.Packaging import _collectEntryPoints

		self.assertEqual(
			{"console_scripts": ["prog = myPackage.CLI:main"]},
			_collectEntryPoints({"prog": "myPackage.CLI:main"}, None, None)
		)

	def test_GuiScripts(self) -> None:
		from pyTooling.Packaging import _collectEntryPoints

		self.assertEqual(
			{"gui_scripts": ["prog = myPackage.GUI:main"]},
			_collectEntryPoints(None, {"prog": "myPackage.GUI:main"}, None)
		)

	def test_PytestPlugins(self) -> None:
		from pyTooling.Packaging import _collectEntryPoints

		self.assertEqual(
			{"pytest11": ["myPlugin = myPackage.PyTest"]},
			_collectEntryPoints(None, None, {"myPlugin": "myPackage.PyTest"})
		)

	def test_AllThreeAtOnce(self) -> None:
		from pyTooling.Packaging import _collectEntryPoints

		self.assertEqual(
			{
				"console_scripts": ["prog = myPackage.CLI:main"],
				"gui_scripts":     ["prog-gui = myPackage.GUI:main"],
				"pytest11":        ["myPlugin = myPackage.PyTest"],
			},
			_collectEntryPoints(
				{"prog": "myPackage.CLI:main"},
				{"prog-gui": "myPackage.GUI:main"},
				{"myPlugin": "myPackage.PyTest"}
			)
		)

	def test_APytestPluginIsClassified(self) -> None:
		"""Declaring a pytest plugin says so on PyPI too, without the caller repeating it."""

		from pyTooling.Packaging import DescribePythonPackage

		packageName = "pyPackage.Tool"
		packagePath = Path("tests") / Path(packageName)

		packageInformation = DescribePythonPackage(
			packageName=packageName,
			description="Swiss army knife.",
			projectURL="https://",
			sourceCodeURL="https://",
			documentationURL="https://",
			issueTrackerCodeURL="https://",
			sourceFileWithVersion=packagePath / "__init__.py",
			keywords=("Swiss", "Knife"),
			pytestPlugins={"myPlugin": "myPackage.PyTest"}
		)

		self.assertEqual({"pytest11": ["myPlugin = myPackage.PyTest"]}, packageInformation["entry_points"])
		self.assertIn("Framework :: Pytest", packageInformation["classifiers"])

	def test_WithoutAPluginThereIsNoClassifier(self) -> None:
		from pyTooling.Packaging import DescribePythonPackage

		packageName = "pyPackage.Tool"
		packagePath = Path("tests") / Path(packageName)

		packageInformation = DescribePythonPackage(
			packageName=packageName,
			description="Swiss army knife.",
			projectURL="https://",
			sourceCodeURL="https://",
			documentationURL="https://",
			issueTrackerCodeURL="https://",
			sourceFileWithVersion=packagePath / "__init__.py",
			keywords=("Swiss", "Knife")
		)

		self.assertNotIn("Framework :: Pytest", packageInformation["classifiers"])
		self.assertNotIn("entry_points", packageInformation)


class Classifiers(CollectingTestcase):
	"""The default, the implicit and the caller's own classifiers can be combined in every way."""

	_OWN:      ClassVar[tuple[str, ...]] = ("Topic :: Software Development :: Libraries", )
	_IMPLICIT: ClassVar[tuple[str, ...]] = (
		"Programming Language :: Python :: 3 :: Only",
		"Programming Language :: Python :: 3.13",
		"Programming Language :: Python :: 3.14",
		"Development Status :: 4 - Beta"
	)

	def _Describe(self, **kwargs: Any) -> list[str]:
		from pyTooling.Packaging import DescribePythonPackage

		return DescribePythonPackage(
			packageName="pyPackage.Tool",
			description="Swiss army knife.",
			projectURL="https://",
			sourceCodeURL="https://",
			documentationURL="https://",
			issueTrackerCodeURL="https://",
			sourceFileWithVersion=Path("tests/pyPackage.Tool/__init__.py"),
			developmentStatus="beta",
			pythonVersions=("3.13", "3.14"),
			**kwargs
		)["classifiers"]

	def test_Implicit(self) -> None:
		from pyTooling.Packaging import DEFAULT_CLASSIFIERS

		self.assertEqual([*DEFAULT_CLASSIFIERS, *self._IMPLICIT], self._Describe())
		self.assertEqual(
			[*DEFAULT_CLASSIFIERS, *self._OWN, *self._IMPLICIT],
			self._Describe(classifiers=(*DEFAULT_CLASSIFIERS, *self._OWN))
		)
		self.assertEqual([*self._OWN, *self._IMPLICIT], self._Describe(classifiers=self._OWN))
		self.assertEqual([*self._IMPLICIT], self._Describe(classifiers=()))

	def test_NotImplicit(self) -> None:
		from pyTooling.Packaging import DEFAULT_CLASSIFIERS

		self.assertEqual([*DEFAULT_CLASSIFIERS], self._Describe(implicitClassifiers=False))
		self.assertEqual(
			[*DEFAULT_CLASSIFIERS, *self._OWN],
			self._Describe(classifiers=(*DEFAULT_CLASSIFIERS, *self._OWN), implicitClassifiers=False)
		)
		self.assertEqual([*self._OWN], self._Describe(classifiers=self._OWN, implicitClassifiers=False))
		self.assertEqual([], self._Describe(classifiers=(), implicitClassifiers=False))

	def test_NotImplicit_PytestPlugins(self) -> None:
		plugins = {"myPlugin": "myPackage.PyTest"}

		self.assertEqual(["Framework :: Pytest", *self._IMPLICIT], self._Describe(classifiers=(), pytestPlugins=plugins))
		self.assertEqual([], self._Describe(classifiers=(), pytestPlugins=plugins, implicitClassifiers=False))

	def test_NotImplicit_DevelopmentStatus(self) -> None:
		"""The development status is checked, also if it isn't translated to a classifier."""
		from pyTooling.Packaging import DescribePythonPackage

		with self.assertRaises(ValueError) as context:
			DescribePythonPackage(
				packageName="pyPackage.Tool",
				description="Swiss army knife.",
				projectURL="https://",
				sourceCodeURL="https://",
				documentationURL="https://",
				issueTrackerCodeURL="https://",
				sourceFileWithVersion=Path("tests/pyPackage.Tool/__init__.py"),
				developmentStatus="finished",
				implicitClassifiers=False
			)

		self.assertEqual("Unsupported development status 'finished'.", str(context.exception))

	def test_NotImplicit_GitHub(self) -> None:
		from pyTooling.Packaging import DescribePythonPackageHostedOnGitHub

		packageInformation = DescribePythonPackageHostedOnGitHub(
			packageName="pyPackage.Tool",
			description="Swiss army knife.",
			gitHubNamespace="pyTooling",
			sourceFileWithVersion=Path("tests/pyPackage.Tool/__init__.py"),
			classifiers=self._OWN,
			implicitClassifiers=False
		)

		self.assertEqual([*self._OWN], packageInformation["classifiers"])

	def test_ImplicitClassifiers_Exceptions(self) -> None:
		with self.assertRaises(ValueError) as context:
			self._Describe(implicitClassifiers=None)

		self.assertEqual("Parameter 'implicitClassifiers' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			self._Describe(implicitClassifiers="no")

		self.assertEqual("Parameter 'implicitClassifiers' is not of type 'bool'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)


class LicenseExpression(CollectingTestcase):
	"""A package states its license as an SPDX expression, not as a deprecated classifier."""

	@staticmethod
	def _Describe(**kwargs):
		"""
		Describe a minimal package, so a testcase can look at one field of the result.

		:param kwargs: Additional parameters forwarded to :func:`DescribePythonPackage`.
		:returns:      The package description.
		"""
		from pyTooling.Packaging import DescribePythonPackage

		packageName = "pyPackage.Tool"
		packagePath = Path("tests") / Path(packageName)

		return DescribePythonPackage(
			packageName=packageName,
			description="Swiss army knife.",
			projectURL="https://",
			sourceCodeURL="https://",
			documentationURL="https://",
			issueTrackerCodeURL="https://",
			sourceFileWithVersion=packagePath / "__init__.py",
			keywords=("Swiss", "Knife"),
			**kwargs
		)

	def test_TheLicenseIsAnSPDXExpression(self) -> None:
		self.assertEqual("Apache-2.0", self._Describe()["license"])

	def test_NoLicenseClassifierIsAdded(self) -> None:
		classifiers = self._Describe()["classifiers"]

		self.assertEqual([], [classifier for classifier in classifiers if classifier.startswith("License ::")])

	def test_ACallersLicenseClassifierIsReported(self) -> None:
		"""It goes to the setup.py output, where the rest of this function's messages go."""

		output = StringIO()
		with redirect_stdout(output):
			self._Describe(classifiers=("License :: OSI Approved :: MIT License", ))

		printed = output.getvalue()

		self.assertIn("License classifiers are deprecated", printed)
		self.assertIn("License :: OSI Approved :: MIT License", printed)
		self.assertIn("[pyTooling.Packaging]", printed, "It carries the prefix every other message here carries.")

	def test_WithoutOneNothingIsReported(self) -> None:
		output = StringIO()
		with redirect_stdout(output):
			self._Describe()

		self.assertNotIn("deprecated", output.getvalue())

	def test_TheLicenseMustBeALicense(self) -> None:
		"""The note names the parameter that was wrong - it used to report the README file instead."""

		with self.assertRaises(TypeError) as context:
			self._Describe(license="Apache-2.0")

		self.assertEqual("Parameter 'license' is not of type 'License'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)

	def test_TheLicenseStillOffersItsClassifier(self) -> None:
		"""'License.PythonClassifier' stays - it is public API, and a caller may still need it elsewhere."""

		from pyTooling.Licensing import Apache_2_0_License

		self.assertEqual("License :: OSI Approved :: Apache Software License", Apache_2_0_License.PythonClassifier)

