# ==================================================================================================================== #
#             _____           _ _           __     __            _             _                                       #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ \ \   / /__ _ __ ___(_) ___  _ __ (_)_ __   __ _                           #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` \ \ / / _ \ '__/ __| |/ _ \| '_ \| | '_ \ / _` |                          #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |\ V /  __/ |  \__ \ | (_) | | | | | | | | (_| |                          #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)_/ \___|_|  |___/_|\___/|_| |_|_|_| |_|\__, |                          #
# |_|    |___/                          |___/                                          |___/                           #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2026-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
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
Unit tests for the version validators and :exc:`~pyTooling.Versioning.VersionValidatorError`, which
carries the rejected version.
"""
from pyTooling.Exceptions import ToolingException
from pyTooling.Versioning import CalendarVersion, Parts, PartsValidator, SemanticVersion, VersionValidatorError, \
                                 YearMonthDayVersion, YearMonthVersion
from pyTooling.Testing    import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Validators(Testcase):
	"""A validator rejecting a parsed version raises VersionValidatorError, not a generic ValueError."""

	def test_AnAcceptedSemanticVersionIsReturned(self) -> None:
		version = SemanticVersion.Parse("1.2.3", validator=lambda v: v.Major == 1)

		self.assertEqual(1, version.Major)

	def test_ARejectedSemanticVersionRaises(self) -> None:
		with self.assertRaises(VersionValidatorError) as context:
			SemanticVersion.Parse("2.0.0", validator=lambda v: v.Major == 1)

		self.assertIn("2.0.0", str(context.exception))

	def test_TheVersionIsKeywordOnly(self) -> None:
		"""The message is positional, the attached object is not - as AttributeError and NameError do it."""
		exception = VersionValidatorError("rejected", version=SemanticVersion.Parse("1.2.3"))

		self.assertEqual("rejected", str(exception))
		self.assertEqual(3, exception.Version.Patch)

	def test_VersionValidatorError_MessageOnly(self) -> None:
		"""The version is required: raising the exception with a message only is a 'TypeError'."""
		with self.assertRaises(TypeError) as context:
			raise VersionValidatorError("rejected")

		self.assertIn("'version'", str(context.exception))

	def test_TheRejectedVersionIsCarried(self) -> None:
		"""The caller gets the version object, not only the string it came from."""
		with self.assertRaises(VersionValidatorError) as context:
			SemanticVersion.Parse("2.0.0", validator=lambda v: False)

		self.assertEqual(2, context.exception.Version.Major)

	def test_ARejectedCalendarVersionRaises(self) -> None:
		with self.assertRaises(VersionValidatorError) as context:
			CalendarVersion.Parse("2026.08", validator=lambda v: False)

		self.assertIsInstance(context.exception.Version, CalendarVersion)

	def test_ItIsAToolingException(self) -> None:
		"""So a caller can catch every pyTooling error in one place."""
		with self.assertRaises(ToolingException):
			SemanticVersion.Parse("2.0.0", validator=lambda v: False)


class PartsValidation(Testcase):
	"""PartsValidator checks which parts a version carries and the range of its minor and micro number."""

	#: A date ``YYYY.MM.DD``; a function as class attribute would become a method.
	_DATE = staticmethod(PartsValidator(
		Parts.Year | Parts.Month | Parts.Day, Parts.Build, minorRange=range(1, 13), microRange=range(1, 32)
	))

	def test_ADate(self) -> None:
		self.assertEqual(YearMonthDayVersion(2026, 12, 6), YearMonthDayVersion.Parse("2026.12.06", validator=self._DATE))

	def test_ADate_ReleaseLevel(self) -> None:
		"""A release level or a postfix may follow the numbers."""
		version = YearMonthDayVersion.Parse("v2026.12.06rc1", validator=self._DATE)

		self.assertEqual(6, version.Day)

	def test_ADate_WithoutValidator(self) -> None:
		"""Without a validator, a missing day is 0."""
		self.assertEqual(0, YearMonthDayVersion.Parse("2026.12").Day)

	def test_RequiredPart(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = YearMonthDayVersion.Parse("2026.12", validator=self._DATE)

		self.assertEqual("Field 'Version.Micro' is missing.", str(context.exception))

	def test_ForbiddenPart(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = YearMonthDayVersion.Parse("2026.12.06.1", validator=self._DATE)

		self.assertEqual("Field 'Version.Build' isn't allowed.", str(context.exception))

	def test_MinorRange(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = YearMonthDayVersion.Parse("2026.13.01", validator=self._DATE)

		self.assertEqual("Field 'Version.Minor' is out of range 1..12.", str(context.exception))

	def test_MicroRange(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = YearMonthDayVersion.Parse("2026.12.00", validator=self._DATE)

		self.assertEqual("Field 'Version.Micro' is out of range 1..31.", str(context.exception))

	def test_TwoPartClass(self) -> None:
		"""Of a two-part class, a third number is the build number."""
		validator = PartsValidator(Parts.Year | Parts.Month, Parts.Build, minorRange=range(1, 13))

		self.assertEqual(YearMonthVersion(2024, 10), YearMonthVersion.Parse("2024.10", validator=validator))
		with self.assertRaises(ValueError):
			_ = YearMonthVersion.Parse("2024.10.3", validator=validator)

	def test_SemanticVersion(self) -> None:
		"""Not only for calendar versions: a semantic version without a patch number is rejected."""
		validator = PartsValidator(Parts.Major | Parts.Minor | Parts.Micro)

		self.assertEqual(3, SemanticVersion.Parse("1.2.3", validator=validator).Patch)
		with self.assertRaises(ValueError):
			_ = SemanticVersion.Parse("1.2", validator=validator)

	def test_Required_WrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = PartsValidator(7)

		self.assertEqual("Parameter 'required' is not of type 'Parts'.", str(context.exception))

	def test_Forbidden_WrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = PartsValidator(Parts.Major, "Build")

		self.assertEqual("Parameter 'forbidden' is not of type 'Parts'.", str(context.exception))

	def test_MinorRange_WrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = PartsValidator(minorRange=(1, 12))

		self.assertEqual("Parameter 'minorRange' is not of type 'range'.", str(context.exception))

	def test_MicroRange_WrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = PartsValidator(microRange=[1, 31])

		self.assertEqual("Parameter 'microRange' is not of type 'range'.", str(context.exception))
