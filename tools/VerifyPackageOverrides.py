# ==================================================================================================================== #
#             _____           _ _                                                                                      #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _                                                                          #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` |                                                                         #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |                                                                         #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, |                                                                         #
# |_|    |___/                          |___/                                                                          #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany                                                            #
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
Verify the license statements of a package override file, release by release.

For every package with a ``license:`` statement, each final release in use during the window - uploaded in it, or the
last one before it - is read from PyPI:

* what the package index publishes, resolved in the order :class:`~pyTooling.Dependency.Python.LicenseOverrides`'
  consumer uses (``license_expression``, ``license``, a classifier meaning exactly one license),
* the LICENSE file of the release's sdist (else its wheel), normalized: copyright lines dropped, whitespace collapsed,
* the license declarations in the source files of the wheel (else the sdist), e.g. an ``SPDX-License-Identifier``
  or a license named in a module header - a file under another license than the LICENSE file names.

A statement is verified, if every release its key covers has the same normalized LICENSE text and the same
declarations as the newest release it covers, and the statement names every license declared in the source files.
Archives are read in memory; nothing is extracted.

Exit code 0: every statement is verified. Exit code 1: a statement covers a release that differs or can't be read.

Usage::

   python tools/VerifyPackageOverrides.py pyTooling/Resources/PackageOverrides.yaml
   python tools/VerifyPackageOverrides.py --years 5 --cache .cache/overrides pyTooling/Resources/PackageOverrides.yaml
"""
from argparse                    import ArgumentParser
from dataclasses                 import dataclass, field
from datetime                    import datetime, timedelta, timezone
from hashlib                     import sha256
from io                          import BytesIO
from pathlib                     import Path, PurePosixPath
from re                          import compile as re_compile, IGNORECASE
from sys                         import exit as sys_exit, path as sys_path
from tarfile                     import open as tarfile_open
from tempfile                    import gettempdir
from typing                      import Any, Iterable, Optional as Nullable
from zipfile                     import ZipFile

from packaging.version           import InvalidVersion, Version
from requests                    import Session
from ruamel.yaml                 import YAML

sys_path.insert(0, str(Path(__file__).parent.parent))

from pyTooling.Dependency.Python import LicenseOverrides
from pyTooling.Licensing         import LicenseExpression, LicenseExpressionError, LICENSES_BY_CLASSIFIER
from pyTooling.Versioning        import SemanticVersion


LICENSE_FILE = re_compile(r"^(LICEN[CS]E|COPYING)(\.\w+)?$", IGNORECASE)
"""Name of a license file at an archive's top level or in a wheel's ``.dist-info``."""

DECLARATIONS = {
	"SPDX":     re_compile(r"SPDX-License-Identifier:\s*([^\s*#]+)"),
	"0BSD":     re_compile(r"\b0BSD\b|Zero[- ]Clause BSD|BSD Zero[- ]Clause", IGNORECASE),
	"Apache":   re_compile(r"Apache License,? Version", IGNORECASE),
	"GPL":      re_compile(r"GNU General Public License", IGNORECASE),
	"LGPL":     re_compile(r"GNU (Lesser|Library) General Public License", IGNORECASE),
	"MPL":      re_compile(r"Mozilla Public License", IGNORECASE),
	"PSF":      re_compile(r"Python Software Foundation License|PSF License", IGNORECASE),
	"ZPL":      re_compile(r"Zope Public License", IGNORECASE),
}
"""License declarations searched for in source files. A hit is reported by its key (``SPDX`` with the identifier)."""

STATED_AS = {
	"0BSD":     ("0BSD",),
	"Apache":   ("Apache-",),
	"GPL":      ("GPL-",),
	"LGPL":     ("LGPL-",),
	"MPL":      ("MPL-",),
	"PSF":      ("PSF-", "Python-"),
	"ZPL":      ("ZPL-",),
}
"""SPDX identifier prefixes a statement must name for a declaration found in the source files."""

SOURCE_SUFFIXES = (".py", ".pyi", ".js", ".css", ".sty", ".tex", ".c", ".h", ".cpp", ".pyx")
"""Files searched for license declarations."""


@dataclass
class ReleaseReport:
	"""What was read for one release."""

	Version:      Version                                                  #: The release.
	Uploaded:     datetime                                                 #: Upload time of its first file.
	Published:    Nullable[str] = None                                     #: License the index resolves to, unaided.
	LicenseFile:  Nullable[str] = None                                     #: Archive member read as LICENSE file.
	TextHash:     Nullable[str] = None                                     #: Hash of the normalized LICENSE text.
	Declarations: frozenset[str] = field(default_factory=frozenset)        #: License declarations in source files.
	Statement:    Nullable[str] = None                                     #: License the override file states for it.

	@property
	def Fingerprint(self) -> tuple[Nullable[str], frozenset[str]]:
		"""
		Read-only property to return what two releases must share to be covered by one statement.

		:returns: The normalized LICENSE text's hash and the source declarations.
		"""
		return self.TextHash, self.Declarations


def NormalizeLicenseText(text: str) -> str:
	"""
	Normalize a license text for comparison: copyright lines dropped, whitespace collapsed.

	A changed year or holder doesn't change the license's terms; every other change does.

	:param text: The license text.
	:returns:    The normalized text.
	"""
	lines = [line for line in text.splitlines() if "copyright" not in line.lower() and "(c)" not in line.lower()]
	return " ".join(" ".join(lines).split())


def ResolvePublishedLicense(info: dict[str, Any]) -> Nullable[str]:
	"""
	Resolve what a release's metadata publishes, in the order the dependency resolver uses without an override.

	:param info: The ``info`` node of the release's PyPI JSON document.
	:returns:    The license expression, or ``None`` if nothing published resolves.
	"""
	candidates = []
	if (licenseExpression := info.get("license_expression", None)) is not None:
		candidates.append(licenseExpression)
	elif (licenseText := (info.get("license", None) or "").strip()) != "":
		candidates.append(licenseText)

	for classifier in info.get("classifiers", None) or ():
		if classifier.startswith("License ::"):
			if len(matches := LICENSES_BY_CLASSIFIER.get(classifier, ())) == 1:
				candidates.append(matches[0].SPDXIdentifier)

			break

	for candidate in candidates:
		try:
			return str(LicenseExpression.Parse(candidate))
		except (LicenseExpressionError, ValueError):
			continue

	return None


def ReadArchive(content: bytes, fileName: str) -> dict[str, bytes]:
	"""
	Read an sdist or a wheel in memory.

	:param content:  The archive.
	:param fileName: Its file name, which tells the format.
	:returns:        Content per member path.
	"""
	members = {}
	if fileName.endswith((".tar.gz", ".tgz")):
		with tarfile_open(fileobj=BytesIO(content), mode="r:gz") as archive:
			for member in archive.getmembers():
				if member.isfile() and (file := archive.extractfile(member)) is not None:
					members[member.name] = file.read()
	elif fileName.endswith((".whl", ".zip")):
		with ZipFile(BytesIO(content)) as archive:
			for name in archive.namelist():
				if not name.endswith("/"):
					members[name] = archive.read(name)

	return members


def LicenseFiles(members: dict[str, bytes]) -> dict[str, str]:
	"""
	Return the license files of an archive: at the top level of an sdist, or in a wheel's ``.dist-info``.

	:param members: The archive's members.
	:returns:       Text per member path.
	"""
	files = {}
	for name, content in members.items():
		path = PurePosixPath(name)
		inDistInfo = any(part.endswith(".dist-info") for part in path.parts)
		if LICENSE_FILE.match(path.name) and (len(path.parts) == 2 or inDistInfo):
			files[name] = content.decode("utf-8", "replace")

	return files


def SourceDeclarations(members: dict[str, bytes]) -> frozenset[str]:
	"""
	Return the license declarations found in an archive's source files.

	:param members: The archive's members.
	:returns:       One entry per declaration kind found, ``SPDX:<identifier>`` for an SPDX identifier.
	"""
	found = set()
	for name, content in members.items():
		if not name.endswith(SOURCE_SUFFIXES) or ".dist-info/" in name:
			continue

		text = content.decode("utf-8", "replace")
		for kind, pattern in DECLARATIONS.items():
			for match in pattern.finditer(text):
				found.add(f"SPDX:{match.group(1)}" if kind == "SPDX" else kind)

	return frozenset(found)


class Verifier:
	"""Reads releases from PyPI, caching the downloaded archives."""

	_session: Session  #: HTTP session for PyPI.
	_cache:   Path     #: Directory of downloaded archives.

	def __init__(self, cache: Path) -> None:
		"""
		Initializes a verifier.

		:param cache: Directory of downloaded archives; created if missing.
		"""
		self._session = Session()
		self._cache =   cache
		cache.mkdir(parents=True, exist_ok=True)

	def _JSON(self, url: str) -> Any:
		"""
		Request a JSON document.

		:param url: URL of the document.
		:returns:   The parsed document.
		"""
		response = self._session.get(url, timeout=60)
		response.raise_for_status()
		return response.json()

	def _Archive(self, packageName: str, distribution: dict[str, Any]) -> dict[str, bytes]:
		"""
		Read a distribution file, downloading it into the cache once.

		:param packageName:  Name of the package, the cache's sub-directory.
		:param distribution: The file's node in the release's PyPI JSON document.
		:returns:            Content per member path.
		"""
		path = self._cache / packageName / distribution["filename"]
		if not path.exists():
			response = self._session.get(distribution["url"], timeout=120)
			response.raise_for_status()
			path.parent.mkdir(parents=True, exist_ok=True)
			with path.open("wb") as file:
				file.write(response.content)

		return ReadArchive(path.read_bytes(), distribution["filename"])

	def Releases(self, packageName: str, windowStart: datetime) -> list[tuple[Version, datetime]]:
		"""
		Return the final releases in use during the window: uploaded in it, or the last one before it.

		:param packageName: Name of the package.
		:param windowStart: Start of the window.
		:returns:           Version and upload time of each release, oldest first.
		"""
		document = self._JSON(f"https://pypi.org/pypi/{packageName}/json")
		releases = []
		for versionString, files in document["releases"].items():
			try:
				version = Version(versionString)
			except InvalidVersion:
				continue

			if version.is_prerelease or len(files) == 0 or all(file.get("yanked", False) for file in files):
				continue

			uploaded = min(datetime.fromisoformat(file["upload_time_iso_8601"].replace("Z", "+00:00")) for file in files)
			releases.append((version, uploaded))

		releases.sort()
		before = [release for release in releases if release[1] < windowStart]
		return before[-1:] + [release for release in releases if release[1] >= windowStart]

	def Read(self, packageName: str, version: Version, uploaded: datetime, licenseFileName: str) -> ReleaseReport:
		"""
		Read one release: its published license, its LICENSE file, and the declarations in its source files.

		:param packageName:     Name of the package.
		:param version:         The release.
		:param uploaded:        Its upload time.
		:param licenseFileName: Preferred LICENSE file name (from the statement's ``licenseURL``), or ``""``.
		:returns:               What was read.
		"""
		document = self._JSON(f"https://pypi.org/pypi/{packageName}/{version}/json")
		report = ReleaseReport(version, uploaded, ResolvePublishedLicense(document["info"]))

		sdists = [file for file in document["urls"] if file["packagetype"] == "sdist"]
		wheels = [file for file in document["urls"] if file["filename"].endswith(".whl")]

		for distribution in sdists[:1] + wheels[:1]:
			if len(licenseFiles := LicenseFiles(self._Archive(packageName, distribution))) > 0:
				preferred = [name for name in licenseFiles if PurePosixPath(name).name == licenseFileName]
				report.LicenseFile = (preferred or sorted(licenseFiles))[0]
				report.TextHash = sha256(NormalizeLicenseText(licenseFiles[report.LicenseFile]).encode()).hexdigest()[:16]
				break

		for distribution in wheels[:1] or sdists[:1]:
			report.Declarations = SourceDeclarations(self._Archive(packageName, distribution))

		return report


def Verify(overrideFile: Path, windowStart: datetime, cache: Path) -> bool:
	"""
	Verify every license statement of an override file and print a report per package.

	:param overrideFile: The override file.
	:param windowStart:  Start of the window of releases in use.
	:param cache:        Directory of downloaded archives.
	:returns:            ``True``, if every statement is verified.
	"""
	overrides = LicenseOverrides.FromFile(overrideFile)
	packages =  YAML(typ="safe").load(overrideFile)["packages"]
	verifier =  Verifier(cache)

	# Packages with a 'license' statement, by the name the override file's own key parser reads.
	names = dict.fromkeys(LicenseOverrides._SplitKey(key)[0] for key, entry in packages.items() if "license" in entry)

	verified = True
	for name in names:
		licenseFileName = PurePosixPath(overrides.LicenseURLOf(name) or "").name
		reports = []
		for version, uploaded in verifier.Releases(name, windowStart):
			report = verifier.Read(name, version, uploaded, licenseFileName)
			report.Statement = overrides.LicenseOf(name, SemanticVersion.Parse(str(version)))
			reports.append(report)

		verified &= PrintPackage(name, reports)

	return verified


def UnstatedDeclarations(statement: str, declarations: Iterable[str]) -> list[str]:
	"""
	Return the declarations found in the source files that a statement doesn't name.

	:param statement:    The license expression stated.
	:param declarations: The declarations found.
	:returns:            The declarations the statement misses, sorted.
	"""
	unstated = []
	for declaration in declarations:
		if declaration.startswith("SPDX:"):
			if declaration[5:] not in statement:
				unstated.append(declaration)
		elif not any(prefix in statement for prefix in STATED_AS[declaration]):
			unstated.append(declaration)

	return sorted(unstated)


def PrintPackage(name: str, reports: Iterable[ReleaseReport]) -> bool:
	"""
	Print one package's releases and check its statements.

	A statement's reference is the newest release it covers; every release it covers must share its fingerprint.

	:param name:    Name of the package.
	:param reports: Its releases, oldest first.
	:returns:       ``True``, if every statement of the package is verified.
	"""
	reports = list(reports)
	references = {}
	for report in reports:
		if report.Statement is not None:
			references[report.Statement] = report.Fingerprint

	print(f"== {name}")
	verified = True
	for report in reports:
		if report.Statement is None:
			verdict = "-"
		elif report.TextHash is None:
			verdict =  "NO LICENSE FILE"
			verified = False
		elif report.Fingerprint != references[report.Statement]:
			verdict =  "DIFFERS"
			verified = False
		elif len(unstated := UnstatedDeclarations(report.Statement, report.Declarations)) > 0:
			verdict =  f"UNSTATED {', '.join(unstated)}"
			verified = False
		else:
			verdict = "verified"

		declarations = ", ".join(sorted(report.Declarations)) or "-"
		print(
			f"   {str(report.Version):14} {report.Uploaded:%Y-%m-%d}  statement={str(report.Statement):40} "
			f"published={str(report.Published):24} {verdict:16} text={report.TextHash} declarations={declarations}"
		)

	return verified


def Main() -> None:
	"""Parse the command line and verify the override file."""
	parser = ArgumentParser(description="Verify the license statements of a package override file against PyPI.")
	parser.add_argument("overrideFile", type=Path, help="The package override file (YAML).")
	parser.add_argument("--years", type=int, default=5, help="Window of releases in use, in years. Default: 5.")
	parser.add_argument(
		"--cache",
		type=Path,
		default=Path(gettempdir()) / "pyTooling-VerifyPackageOverrides",
		help="Directory of downloaded archives."
	)
	arguments = parser.parse_args()

	windowStart = datetime.now(timezone.utc) - timedelta(days=365 * arguments.years)
	sys_exit(0 if Verify(arguments.overrideFile, windowStart, arguments.cache) else 1)


if __name__ == "__main__":
	Main()
