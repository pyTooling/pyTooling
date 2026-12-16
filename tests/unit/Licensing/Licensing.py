# ==================================================================================================================== #
#             _____           _ _               _     _                    _                                           #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  | |   (_) ___ ___ _ __  ___(_)_ __   __ _                               #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` | | |   | |/ __/ _ \ '_ \/ __| | '_ \ / _` |                              #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |_| |___| | (_|  __/ | | \__ \ | | | | (_| |                              #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)_____|_|\___\___|_| |_|___/_|_| |_|\__, |                              #
# |_|    |___/                          |___/                                      |___/                               #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2017-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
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
Unit tests for :mod:`pyTooling.Licensing`: the license data class and the SPDX license mappings.
"""
from unittest            import skipUnless

from pyTooling           import Licensing
from pyTooling.Licensing import Apache_2_0_License, LICENSES, PYTHON_LICENSE_NAMES, SPDX_INDEX, License, CC0_1_0, \
                                GPL_2_0_only, GPL_2_0_or_later, OSI_LICENSE_URLS, PSF_2_0_License, LicenseAbsence, \
                                ProprietaryLicense, PublicDomain, UnknownLicense, BSD_3_Clause_License, GPL_3_0_only, \
                                GPL_3_0_or_later, LICENSE_TEXT_URLS, LICENSE_URLS, AndOperator, BinaryOperator, \
                                LicenseException, LicenseExpression, ISC_License, LicenseExpressionError, \
                                LicenseReference, LicensingError, MIT_License, CC_BY_4_0, CC_BY_NC_4_0, \
                                CC_BY_NC_ND_4_0, CC_BY_NC_SA_4_0, CC_BY_ND_4_0, CC_BY_SA_4_0, LICENSES_BY_CLASSIFIER, \
                                OrLaterOperator, OrOperator, SPDXLicense, BaseLicense, Operator, UnaryOperator, \
                                WithOperator, BSD_2_Clause_License
from pyTooling.MetaClasses import AbstractClassError
from pyTooling.Testing   import Testcase


try:
	from trove_classifiers import classifiers
	HAS_TROVE_CLASSIFIERS = True
except ImportError:  # pragma: no cover
	HAS_TROVE_CLASSIFIERS = False


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class LicenseDataClass(Testcase):
	def test_Properies(self) -> None:
		license = License("spdx", "License Name", False, False)
		self.assertEqual("spdx", license.SPDXIdentifier)
		self.assertEqual("License Name", license.Name)
		self.assertEqual(False, license.OSIApproved)
		self.assertEqual(False, license.FSFApproved)

	def test_ClassifierConversion(self) -> None:
		license = License("Apache-2.0", "License Name", True, False)
		self.assertEqual("License :: OSI Approved :: Apache Software License", license.PythonClassifier)

	def test_ClassifierConversionException(self) -> None:
		license = License("spdx", "License Name", False, False)
		with self.assertRaises(ValueError):
			_ = license.PythonClassifier

	def test_Equalality(self) -> None:
		license1 = License("spdx", "License Name", False, False)
		license2 = License("spdx", "License Name", False, False)
		license3 = License("SPDX", "License Name", False, False)

		self.assertTrue(license1 == license2)
		self.assertTrue(license1 != license3)
		self.assertTrue(license1 == "spdx", "A license equals its SPDX identifier as a string.")
		self.assertTrue(license1 != "other", "A different identifier is a different license.")
		self.assertTrue("spdx" == license1, "The comparison is symmetric - 'str' defers to the reflected operand.")
		with self.assertRaises(TypeError):
			_ = license1 == 42

		with self.assertRaises(TypeError):
			_ = license1 != 42

	def test_Compatibility(self) -> None:
		license1 = License("spdx", "License Name", False, False)
		license2 = License("spdx", "License Name", False, False)
		with self.assertRaises(NotImplementedError):
			_ = license1 <= license2

		with self.assertRaises(NotImplementedError):
			_ = license1 >= license2

	def test_ToString(self) -> None:
		license = License("spdx", "License Name", False, False)

		self.assertEqual("spdx", f"{license!r}")
		self.assertEqual("License Name", f"{license!s}")


class SPDXLicenses(Testcase):
	def test_Apache(self) -> None:
		self.assertIn("Apache-2.0", SPDX_INDEX)
		self.assertIn("Apache-2.0", PYTHON_LICENSE_NAMES)


# class PythonClassifiers(Testcase):
# 	def test_OSIApproved(self) -> None:
# 		for spdxId, item in PYTHON_LICENSE_NAMES.items():
# 			license = SPDX_INDEX[spdxId]
# 			self.assertEqual("OSI Approved" in item.Classifier, license.OSIApproved)


class Hashing(Testcase):
	"""A license is hashable, so it can be a set element or a dictionary key."""

	def test_TheHashIsTheIdentifiersHash(self) -> None:
		""":meth:`~pyTooling.Licensing.License.__eq__` compares the identifier, so the hash has to follow it."""
		self.assertEqual(hash("Apache-2.0"), hash(Apache_2_0_License))

	def test_ALicenseIsFoundAmongItsIdentifiers(self) -> None:
		"""Equal to the string and hashing like it, so a set of identifiers contains the license."""
		self.assertIn(Apache_2_0_License, {"Apache-2.0", "MIT"})

	def test_EqualLicensesHashEqually(self) -> None:
		"""Two objects that compare equal must hash equally - a set and a dict rely on it."""
		other = License("Apache-2.0", "A different name for the same license")

		self.assertEqual(Apache_2_0_License, other)
		self.assertEqual(hash(Apache_2_0_License), hash(other))

	def test_ALicenseIsASetElement(self) -> None:
		self.assertSetEqual({Apache_2_0_License}, {Apache_2_0_License, License("Apache-2.0", "same identifier")})

	def test_ALicenseIsADictionaryKey(self) -> None:
		self.assertEqual("found", {Apache_2_0_License: "found"}[License("Apache-2.0", "same identifier")])

	def test_EveryPredefinedLicenseIsDistinct(self) -> None:
		self.assertEqual(len(LICENSES), len(set(LICENSES)), "Two predefined licenses share an SPDX identifier.")


class SPDXIndex(Testcase):
	"""Every predefined license is consistent with SPDX and with PyPI's classifier list."""

	def test_TheIndexIsBuiltFromTheLicenseTuple(self) -> None:
		"""'LICENSES' is the list; 'SPDX_INDEX' is that list keyed by identifier, so neither can drift."""

		self.assertEqual(len(LICENSES), len(SPDX_INDEX), "A license is listed twice under the same identifier.")
		self.assertSetEqual(set(LICENSES), set(SPDX_INDEX.values()))

	def test_EveryLicenseIsExported(self) -> None:
		"""Every predefined license is a module variable listed in '__all__'."""
		exported = [getattr(Licensing, name) for name in Licensing.__all__]

		for spdxLicense in LICENSES:
			with self.subTest(license=spdxLicense.SPDXIdentifier):
				self.assertTrue(any(variable is spdxLicense for variable in exported))

	def test_DeprecatedAliases(self) -> None:
		"""A renamed license variable keeps its old name as an alias until v11."""
		self.assertIs(Licensing.BSD_Zero_Clause_License, Licensing.Zero_Clause_BSD)
		self.assertEqual("0BSD", Licensing.BSD_Zero_Clause_License.SPDXIdentifier)

	def test_TheIndexIsKeyedByTheSPDXIdentifier(self) -> None:
		for spdxIdentifier, spdxLicense in SPDX_INDEX.items():
			with self.subTest(license=spdxIdentifier):
				self.assertEqual(spdxIdentifier, spdxLicense.SPDXIdentifier)

	@skipUnless(HAS_TROVE_CLASSIFIERS, "Needs 'trove-classifiers', a requirement of the unit tests.")
	def test_EveryClassifierIsARealClassifier(self) -> None:
		"""The strings are checked against PyPI's own list, not against what looked right when they were typed."""

		for spdxIdentifier in PYTHON_LICENSE_NAMES:
			with self.subTest(license=spdxIdentifier):
				self.assertIn(SPDX_INDEX[spdxIdentifier].PythonClassifier, classifiers)

	def test_PyPICategoryBuildsTheClassifier(self) -> None:
		"""The classifier is under 'OSI Approved ::', where PyPI files it - checked against PyPI's list above."""

		for spdxIdentifier, pythonName in PYTHON_LICENSE_NAMES.items():
			with self.subTest(license=spdxIdentifier):
				self.assertEqual(
					pythonName.OSIApproved,
					SPDX_INDEX[spdxIdentifier].PythonClassifier.startswith("License :: OSI Approved :: ")
				)

	def test_PyPICategoryDiffersFromOSIApprovalForPSFOnly(self) -> None:
		"""PyPI files the PSF license under 'OSI Approved ::'; SPDX marks PSF-2.0 not OSI-approved."""
		differing = {
			spdxIdentifier for spdxIdentifier, pythonName in PYTHON_LICENSE_NAMES.items()
			if pythonName.OSIApproved != SPDX_INDEX[spdxIdentifier].OSIApproved
		}

		self.assertEqual({"PSF-2.0"}, differing)
		self.assertEqual("License :: OSI Approved :: Python Software Foundation License", PSF_2_0_License.PythonClassifier)

	def test_CC0IsNotOSIApproved(self) -> None:
		"""One license where the two differ, so the check above cannot pass vacuously."""

		from pyTooling.Licensing import CC0_1_0

		self.assertFalse(CC0_1_0.OSIApproved)
		self.assertTrue(CC0_1_0.FSFApproved)
		self.assertEqual(
			"License :: CC0 1.0 Universal (CC0 1.0) Public Domain Dedication",
			CC0_1_0.PythonClassifier
		)

	def test_EveryLicenseHasAPythonName(self) -> None:
		for spdxIdentifier in PYTHON_LICENSE_NAMES:
			with self.subTest(license=spdxIdentifier):
				self.assertNotEqual("", SPDX_INDEX[spdxIdentifier].PythonLicenseName)

	def test_LicensesWithoutAPythonName(self) -> None:
		"""
		PyPI has no classifier for the Creative Commons licenses, the FreeBSD license, the Python License 2.0.1, the HPND
		sell variant, the BSD variants (Clear, Open MPI, University of California), the Standard ML of New Jersey
		license and the licenses of native libraries like FreeType's, and the Zope and Library GPL ones name no version.

		Any other license without a Python name is an entry that was forgotten.
		"""
		self.assertEqual(set(), set(PYTHON_LICENSE_NAMES) - set(SPDX_INDEX))
		self.assertEqual(
			{
				"CC-BY-4.0", "CC-BY-SA-4.0", "CC-BY-NC-4.0", "CC-BY-ND-4.0", "CC-BY-NC-SA-4.0", "CC-BY-NC-ND-4.0", "ZPL-2.1",
				"BSD-2-Clause-Views", "Python-2.0.1", "HPND-sell-variant", "LGPL-2.0-only", "LGPL-2.0-or-later", "FTL", "IJG",
				"libpng-2.0", "libtiff", "bzip2-1.0.6", "BSD-4.3TAHOE", "MIT-Modern-Variant", "MIT-open-group", "X11", "TCL",
				"ISC-Veillard", "BSD-3-Clause-Clear", "BSD-3-Clause-Open-MPI", "BSD-4-Clause-UC", "SMLNJ"
			},
			set(SPDX_INDEX) - set(PYTHON_LICENSE_NAMES)
		)

	def test_TheOriginalFourAreUnchanged(self) -> None:
		"""The licenses that existed before keep their identifiers, names and short names."""

		from pyTooling.Licensing import BSD_3_Clause_License, GPL_2_0_or_later, MIT_License

		self.assertEqual("Apache 2.0", Apache_2_0_License.PythonLicenseName)
		self.assertEqual("BSD", BSD_3_Clause_License.PythonLicenseName)
		self.assertEqual("MIT", MIT_License.PythonLicenseName)
		self.assertEqual("GPL-2.0-or-later", GPL_2_0_or_later.PythonLicenseName)



class CreativeCommonsLicenses(Testcase):
	"""The six Creative Commons 4.0 licenses: for documentation and media, not for code."""

	_LICENSES = (CC_BY_4_0, CC_BY_SA_4_0, CC_BY_NC_4_0, CC_BY_ND_4_0, CC_BY_NC_SA_4_0, CC_BY_NC_ND_4_0)

	def test_EveryOneIsIndexed(self) -> None:
		for spdxLicense in self._LICENSES:
			with self.subTest(license=spdxLicense.SPDXIdentifier):
				self.assertIs(spdxLicense, SPDX_INDEX[spdxLicense.SPDXIdentifier])

	def test_NoneIsOSIApproved(self) -> None:
		"""OSI approves software licenses, and Creative Commons advises against using these for software."""
		for spdxLicense in self._LICENSES:
			with self.subTest(license=spdxLicense.SPDXIdentifier):
				self.assertFalse(spdxLicense.OSIApproved)
				self.assertIsNone(spdxLicense.OSIURL)

	def test_OnlyTheFreeOnesAreFSFApproved(self) -> None:
		"""A non-commercial or no-derivatives clause restricts a freedom, so SPDX marks only two as FSF libre."""
		self.assertEqual(
			{"CC-BY-4.0", "CC-BY-SA-4.0"},
			{spdxLicense.SPDXIdentifier for spdxLicense in self._LICENSES if spdxLicense.FSFApproved}
		)

	def test_ThereIsNoPythonClassifier(self) -> None:
		"""PyPI's classifier list has none, so asking for one is an error rather than an invented string."""
		for spdxLicense in self._LICENSES:
			with self.subTest(license=spdxLicense.SPDXIdentifier):
				with self.assertRaises(ValueError):
					_ = spdxLicense.PythonClassifier

				with self.assertRaises(ValueError):
					_ = spdxLicense.PythonLicenseName

	def test_TheClassifierIndexSkipsThem(self) -> None:
		indexed = {spdxLicense for licenses in LICENSES_BY_CLASSIFIER.values() for spdxLicense in licenses}

		self.assertEqual(set(), indexed & set(self._LICENSES))

	def test_ThePublisherURLs(self) -> None:
		self.assertEqual("https://creativecommons.org/licenses/by/4.0/", CC_BY_4_0.URL)
		self.assertEqual(
			"https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.txt",
			CC_BY_NC_SA_4_0.TextURLs["txt"]
		)

	def test_AnExpressionNamesThem(self) -> None:
		"""They are SPDX licenses like any other, so an expression may name them."""
		expression = LicenseExpression.Parse("CC-BY-4.0 OR CC-BY-SA-4.0")

		self.assertEqual(
			[CC_BY_4_0, CC_BY_SA_4_0],
			[term.License for term in expression.IterateExpression() if isinstance(term, SPDXLicense)]
		)


class CMULicense(Testcase):
	"""The CMU License, under which Pillow is published."""

	def test_OSIApprovedButNotFSF(self) -> None:
		"""OSI approved it in 2024; the FSF's list doesn't name it."""
		from pyTooling.Licensing import MIT_CMU_License

		self.assertIs(MIT_CMU_License, SPDX_INDEX["MIT-CMU"])
		self.assertTrue(MIT_CMU_License.OSIApproved)
		self.assertFalse(MIT_CMU_License.FSFApproved)
		self.assertEqual("https://opensource.org/license/cmu-license", MIT_CMU_License.OSIURL)

	def test_TheClassifierFindsIt(self) -> None:
		from pyTooling.Licensing import MIT_CMU_License

		self.assertEqual("License :: OSI Approved :: CMU License (MIT-CMU)", MIT_CMU_License.PythonClassifier)
		self.assertEqual((MIT_CMU_License,), LICENSES_BY_CLASSIFIER["License :: OSI Approved :: CMU License (MIT-CMU)"])

	def test_AnExpressionNamesIt(self) -> None:
		from pyTooling.Licensing import MIT_CMU_License

		expression = LicenseExpression.Parse("MIT-CMU")

		self.assertIs(MIT_CMU_License, expression.License)



class FreeBSDLicense(Testcase):
	"""The FreeBSD license (BSD-2-Clause-Views), under which sphinxcontrib-autoprogram is published."""

	def test_NotOSIApproved(self) -> None:
		"""SPDX marks it neither OSI approved nor FSF libre, so it has no OSI page."""
		from pyTooling.Licensing import BSD_2_Clause_Views

		self.assertIs(BSD_2_Clause_Views, SPDX_INDEX["BSD-2-Clause-Views"])
		self.assertFalse(BSD_2_Clause_Views.OSIApproved)
		self.assertFalse(BSD_2_Clause_Views.FSFApproved)
		self.assertIsNone(BSD_2_Clause_Views.OSIURL)
		self.assertEqual("https://www.freebsd.org/copyright/freebsd-license/", BSD_2_Clause_Views.URL)

	def test_NoClassifier(self) -> None:
		from pyTooling.Licensing import BSD_2_Clause_Views

		with self.assertRaises(ValueError):
			_ = BSD_2_Clause_Views.PythonClassifier

	def test_AnExpressionNamesIt(self) -> None:
		from pyTooling.Licensing import BSD_2_Clause_Views

		self.assertIs(BSD_2_Clause_Views, LicenseExpression.Parse("BSD-2-Clause-Views").License)


class ZopePublicLicense(Testcase):
	"""The Zope Public License 2.1, under which docutils 0.21 published ``docutils/utils/roman.py``."""

	def test_OSIAndFSFApproved(self) -> None:
		from pyTooling.Licensing import ZPL_2_1_License

		self.assertIs(ZPL_2_1_License, SPDX_INDEX["ZPL-2.1"])
		self.assertTrue(ZPL_2_1_License.OSIApproved)
		self.assertTrue(ZPL_2_1_License.FSFApproved)
		self.assertEqual("https://opensource.org/license/zpl-2-1", ZPL_2_1_License.OSIURL)

	def test_NoClassifier(self) -> None:
		"""The classifier 'Zope Public License' names no version, so no package is resolved to it by guessing."""
		from pyTooling.Licensing import ZPL_2_1_License

		with self.assertRaises(ValueError):
			_ = ZPL_2_1_License.PythonClassifier

		indexed = {spdxLicense for licenses in LICENSES_BY_CLASSIFIER.values() for spdxLicense in licenses}

		self.assertNotIn(ZPL_2_1_License, indexed)

	def test_AnExpressionNamesIt(self) -> None:
		from pyTooling.Licensing import ZPL_2_1_License

		expression = LicenseExpression.Parse("BSD-2-Clause AND BSD-3-Clause AND ZPL-2.1")

		self.assertIn(
			ZPL_2_1_License,
			[term.License for term in expression.IterateExpression() if isinstance(term, SPDXLicense)]
		)

class PythonLicense(Testcase):
	"""The Python License 2.0.1: CPython's LICENSE, the stack of the PSF, BeOpen, CNRI (Python 1.6.1) and CWI licenses."""

	def test_OSIApproved(self) -> None:
		from pyTooling.Licensing import Python_2_0_1_License

		self.assertIs(Python_2_0_1_License, SPDX_INDEX["Python-2.0.1"])
		self.assertTrue(Python_2_0_1_License.OSIApproved)
		self.assertFalse(Python_2_0_1_License.FSFApproved)
		self.assertEqual("https://opensource.org/license/Python-2.0.1", Python_2_0_1_License.OSIURL)

	def test_NoClassifier(self) -> None:
		"""PyPI's 'Python License (CNRI Python License)' is the CNRI license alone, not this stack."""
		from pyTooling.Licensing import Python_2_0_1_License

		with self.assertRaises(ValueError):
			_ = Python_2_0_1_License.PythonClassifier

	def test_AnExpressionNamesIt(self) -> None:
		from pyTooling.Licensing import Python_2_0_1_License

		expression = LicenseExpression.Parse("Python-2.0.1 AND 0BSD")

		self.assertIn(
			Python_2_0_1_License,
			[term.License for term in expression.IterateExpression() if isinstance(term, SPDXLicense)]
		)


class HPNDLicense(Testcase):
	"""The Historical Permission Notice and Disclaimer, published by Pillow up to 10.4.0 for its CMU License."""

	def test_OSIAndFSFApproved(self) -> None:
		from pyTooling.Licensing import HPND_License

		self.assertIs(HPND_License, SPDX_INDEX["HPND"])
		self.assertTrue(HPND_License.OSIApproved)
		self.assertTrue(HPND_License.FSFApproved)
		self.assertEqual("https://opensource.org/license/hpnd", HPND_License.OSIURL)
		self.assertIsNone(HPND_License.URL)

	def test_TheClassifierFindsIt(self) -> None:
		from pyTooling.Licensing import HPND_License

		classifier = "License :: OSI Approved :: Historical Permission Notice and Disclaimer (HPND)"

		self.assertEqual(classifier, HPND_License.PythonClassifier)
		self.assertEqual((HPND_License,), LICENSES_BY_CLASSIFIER[classifier])

	def test_AnExpressionNamesIt(self) -> None:
		from pyTooling.Licensing import HPND_License

		self.assertIs(HPND_License, LicenseExpression.Parse("HPND").License)


class HPNDSellVariant(Testcase):
	"""The HPND sell variant, which kiwisolver's vendored Loki header comes closest to."""

	def test_NotOSIApproved(self) -> None:
		"""SPDX marks it neither OSI approved nor FSF libre, so it has no OSI page."""
		from pyTooling.Licensing import HPND_sell_variant

		self.assertIs(HPND_sell_variant, SPDX_INDEX["HPND-sell-variant"])
		self.assertFalse(HPND_sell_variant.OSIApproved)
		self.assertFalse(HPND_sell_variant.FSFApproved)
		self.assertIsNone(HPND_sell_variant.OSIURL)

	def test_NoClassifier(self) -> None:
		"""PyPI's HPND classifier names the plain HPND, not this variant."""
		from pyTooling.Licensing import HPND_License, HPND_sell_variant

		with self.assertRaises(ValueError):
			_ = HPND_sell_variant.PythonClassifier

		self.assertNotIn(HPND_sell_variant, LICENSES_BY_CLASSIFIER[HPND_License.PythonClassifier])

	def test_AnExpressionNamesIt(self) -> None:
		from pyTooling.Licensing import HPND_sell_variant

		expression = LicenseExpression.Parse("BSD-3-Clause AND HPND-sell-variant")

		self.assertEqual(
			[BSD_3_Clause_License, HPND_sell_variant],
			[term.License for term in expression.IterateExpression() if isinstance(term, SPDXLicense)]
		)


class LibraryGPL(Testcase):
	"""The GNU Library General Public License v2, under which GNU libiconv up to 1.16 is published."""

	def test_OSIApprovedButNotFSF(self) -> None:
		"""SPDX marks both identifiers OSI approved; the FSF flag isn't set for either."""
		from pyTooling.Licensing import LGPL_2_0_only, LGPL_2_0_or_later

		for spdxLicense in (LGPL_2_0_only, LGPL_2_0_or_later):
			with self.subTest(license=spdxLicense.SPDXIdentifier):
				self.assertIs(spdxLicense, SPDX_INDEX[spdxLicense.SPDXIdentifier])
				self.assertTrue(spdxLicense.OSIApproved)
				self.assertFalse(spdxLicense.FSFApproved)
				self.assertEqual("https://opensource.org/license/lgpl-2-0", spdxLicense.OSIURL)
				self.assertEqual("https://www.gnu.org/licenses/old-licenses/lgpl-2.0-standalone.html", spdxLicense.URL)
				self.assertEqual({"txt": "https://www.gnu.org/licenses/old-licenses/lgpl-2.0.txt"}, spdxLicense.TextURLs)

	def test_NoClassifier(self) -> None:
		"""
		PyPI's 'GNU Library or Lesser General Public License (LGPL)' names no version, and 'GNU Lesser General Public
		License v2 (LGPLv2)' names the Lesser GPL, which is version 2.1.
		"""
		from pyTooling.Licensing import LGPL_2_0_only, LGPL_2_0_or_later, LGPL_2_1_only

		for spdxLicense in (LGPL_2_0_only, LGPL_2_0_or_later):
			with self.subTest(license=spdxLicense.SPDXIdentifier):
				with self.assertRaises(ValueError):
					_ = spdxLicense.PythonClassifier

		self.assertEqual(
			(LGPL_2_1_only,),
			LICENSES_BY_CLASSIFIER["License :: OSI Approved :: GNU Lesser General Public License v2 (LGPLv2)"]
		)

	def test_AnExpressionNamesIt(self) -> None:
		from pyTooling.Licensing import LGPL_2_0_or_later

		expression = LicenseExpression.Parse("MIT AND Zlib AND LGPL-2.0-or-later")

		self.assertIn(
			LGPL_2_0_or_later,
			[term.License for term in expression.IterateExpression() if isinstance(term, SPDXLicense)]
		)


class NativeLibraryLicenses(Testcase):
	"""The licenses of native libraries Pillow's and lxml's binary wheels bundle, e.g. FreeType's and libxml2's."""

	_FSF_LIBRE =  ("FTL", "IJG", "X11")
	_UNAPPROVED = ("libpng-2.0", "libtiff", "bzip2-1.0.6", "BSD-4.3TAHOE", "MIT-open-group", "TCL", "ISC-Veillard")

	def test_EveryOneIsIndexed(self) -> None:
		for spdxIdentifier in self._FSF_LIBRE + self._UNAPPROVED + ("MIT-Modern-Variant",):
			with self.subTest(license=spdxIdentifier):
				self.assertEqual(spdxIdentifier, SPDX_INDEX[spdxIdentifier].SPDXIdentifier)

	def test_FSFLibreButNotOSIApproved(self) -> None:
		"""SPDX marks the FreeType, IJG and X11 licenses FSF libre; OSI didn't approve them."""
		for spdxIdentifier in self._FSF_LIBRE:
			with self.subTest(license=spdxIdentifier):
				self.assertFalse(SPDX_INDEX[spdxIdentifier].OSIApproved)
				self.assertTrue(SPDX_INDEX[spdxIdentifier].FSFApproved)
				self.assertIsNone(SPDX_INDEX[spdxIdentifier].OSIURL)

	def test_NeitherApproved(self) -> None:
		"""SPDX marks these neither OSI approved nor FSF libre."""
		for spdxIdentifier in self._UNAPPROVED:
			with self.subTest(license=spdxIdentifier):
				self.assertFalse(SPDX_INDEX[spdxIdentifier].OSIApproved)
				self.assertFalse(SPDX_INDEX[spdxIdentifier].FSFApproved)
				self.assertIsNone(SPDX_INDEX[spdxIdentifier].OSIURL)

	def test_OSIApprovedWithoutAnOSIPage(self) -> None:
		"""HarfBuzz' license: SPDX marks it OSI approved, but OSI's license list has no page for it."""
		from pyTooling.Licensing import MIT_Modern_Variant

		self.assertTrue(MIT_Modern_Variant.OSIApproved)
		self.assertFalse(MIT_Modern_Variant.FSFApproved)
		self.assertIsNone(MIT_Modern_Variant.OSIURL)

	def test_TheLicensorsPages(self) -> None:
		from pyTooling.Licensing import FTL_License, TCL_License, libtiff_License

		self.assertEqual("https://freetype.org/license.html", FTL_License.URL)
		self.assertEqual("https://libtiff.gitlab.io/libtiff/project/license.html", libtiff_License.URL)
		self.assertEqual("https://www.tcl-lang.org/software/tcltk/license.html", TCL_License.URL)

	def test_TheLicensorsTexts(self) -> None:
		from pyTooling.Licensing import FTL_License, bzip2_1_0_6_License, libpng_2_0_License

		self.assertEqual(
			{"txt": "https://gitlab.freedesktop.org/freetype/freetype/-/raw/master/docs/FTL.TXT"},
			FTL_License.TextURLs
		)
		self.assertEqual({"txt": "https://www.libpng.org/pub/png/src/libpng-LICENSE.txt"}, libpng_2_0_License.TextURLs)
		self.assertEqual(
			{"txt": "https://sourceware.org/git/?p=bzip2.git;a=blob_plain;f=LICENSE;hb=bzip2-1.0.6"},
			bzip2_1_0_6_License.TextURLs
		)

	def test_NoLicensorPage(self) -> None:
		"""No licensor publishes these on a page of its own; the identifiers stay without URL."""
		for spdxIdentifier in ("IJG", "BSD-4.3TAHOE", "MIT-Modern-Variant", "MIT-open-group", "X11", "ISC-Veillard"):
			with self.subTest(license=spdxIdentifier):
				self.assertIsNone(SPDX_INDEX[spdxIdentifier].URL)

	def test_NoClassifier(self) -> None:
		for spdxIdentifier in self._FSF_LIBRE + self._UNAPPROVED + ("MIT-Modern-Variant",):
			with self.subTest(license=spdxIdentifier):
				with self.assertRaises(ValueError):
					_ = SPDX_INDEX[spdxIdentifier].PythonClassifier

	def test_AnExpressionNamesThem(self) -> None:
		"""A choice between two licenses, as FreeType offers, is an ``OR`` in parentheses."""
		from pyTooling.Licensing import FTL_License, IJG_License, MIT_CMU_License, MIT_Modern_Variant, libtiff_License

		expression = LicenseExpression.Parse(
			"MIT-CMU AND (FTL OR GPL-2.0-or-later) AND MIT-Modern-Variant AND IJG AND libtiff"
		)

		self.assertEqual(
			[MIT_CMU_License, FTL_License, GPL_2_0_or_later, MIT_Modern_Variant, IJG_License, libtiff_License],
			[term.License for term in expression.IterateExpression() if isinstance(term, SPDXLicense)]
		)


class NetworkxAndIgraphLicenses(Testcase):
	"""The licenses networkx and igraph name besides their own: the Clear BSD License, their C libraries' licenses."""

	_FSF_LIBRE = ("BSD-3-Clause-Clear", "CECILL-B", "SMLNJ")

	def test_EveryOneIsIndexed(self) -> None:
		for spdxIdentifier in self._FSF_LIBRE + ("BSD-3-Clause-Open-MPI", "BSD-4-Clause-UC", "NCSA"):
			with self.subTest(license=spdxIdentifier):
				self.assertEqual(spdxIdentifier, SPDX_INDEX[spdxIdentifier].SPDXIdentifier)

	def test_FSFLibreButNotOSIApproved(self) -> None:
		"""SPDX marks the Clear BSD, CeCILL-B and Standard ML of New Jersey licenses FSF libre; OSI didn't approve them."""
		for spdxIdentifier in self._FSF_LIBRE:
			with self.subTest(license=spdxIdentifier):
				self.assertFalse(SPDX_INDEX[spdxIdentifier].OSIApproved)
				self.assertTrue(SPDX_INDEX[spdxIdentifier].FSFApproved)
				self.assertIsNone(SPDX_INDEX[spdxIdentifier].OSIURL)

	def test_OSIApprovedButNotFSFLibre(self) -> None:
		from pyTooling.Licensing import BSD_3_Clause_Open_MPI

		self.assertTrue(BSD_3_Clause_Open_MPI.OSIApproved)
		self.assertFalse(BSD_3_Clause_Open_MPI.FSFApproved)
		self.assertEqual("https://opensource.org/license/bsd-3-clause-open-mpi", BSD_3_Clause_Open_MPI.OSIURL)

	def test_BothApproved(self) -> None:
		"""The University of Illinois/NCSA license's own page is gone; OSI's page is its only home."""
		from pyTooling.Licensing import NCSA_License

		self.assertTrue(NCSA_License.OSIApproved)
		self.assertTrue(NCSA_License.FSFApproved)
		self.assertEqual("https://opensource.org/license/ncsa", NCSA_License.OSIURL)
		self.assertIsNone(NCSA_License.URL)

	def test_NeitherApproved(self) -> None:
		from pyTooling.Licensing import BSD_4_Clause_UC

		self.assertFalse(BSD_4_Clause_UC.OSIApproved)
		self.assertFalse(BSD_4_Clause_UC.FSFApproved)
		self.assertIsNone(BSD_4_Clause_UC.OSIURL)

	def test_TheLicensorsPages(self) -> None:
		from pyTooling.Licensing import BSD_3_Clause_Clear, BSD_3_Clause_Open_MPI, BSD_4_Clause_UC, CECILL_B_License, \
		                                SMLNJ_License

		self.assertIsNone(BSD_3_Clause_Clear.URL)
		self.assertEqual("https://www.open-mpi.org/community/license.php", BSD_3_Clause_Open_MPI.URL)
		self.assertEqual("https://www.freebsd.org/copyright/license/", BSD_4_Clause_UC.URL)
		self.assertEqual("http://www.cecill.info/licences/Licence_CeCILL-B_V1-en.html", CECILL_B_License.URL)
		self.assertEqual("https://www.smlnj.org/license.html", SMLNJ_License.URL)

	def test_TheClassifiers(self) -> None:
		"""PyPI has classifiers for CeCILL-B (not under 'OSI Approved') and NCSA, so packages resolve to them."""
		from pyTooling.Licensing import CECILL_B_License, NCSA_License

		self.assertEqual(
			"License :: CeCILL-B Free Software License Agreement (CECILL-B)",
			CECILL_B_License.PythonClassifier
		)
		self.assertEqual(
			"License :: OSI Approved :: University of Illinois/NCSA Open Source License",
			NCSA_License.PythonClassifier
		)
		self.assertEqual((CECILL_B_License, ), LICENSES_BY_CLASSIFIER[CECILL_B_License.PythonClassifier])
		self.assertEqual((NCSA_License, ), LICENSES_BY_CLASSIFIER[NCSA_License.PythonClassifier])

	def test_NoClassifier(self) -> None:
		"""The BSD variants and SMLNJ have no classifier: the ambiguous 'BSD License' classifier doesn't grow."""
		for spdxIdentifier in ("BSD-3-Clause-Clear", "BSD-3-Clause-Open-MPI", "BSD-4-Clause-UC", "SMLNJ"):
			with self.subTest(license=spdxIdentifier):
				with self.assertRaises(ValueError):
					_ = SPDX_INDEX[spdxIdentifier].PythonClassifier

		self.assertEqual(
			(BSD_2_Clause_License, BSD_3_Clause_License),
			LICENSES_BY_CLASSIFIER["License :: OSI Approved :: BSD License"]
		)

	def test_AnExpressionNamesThem(self) -> None:
		from pyTooling.Licensing import BSD_3_Clause_Clear, NCSA_License, SMLNJ_License

		expression = LicenseExpression.Parse("BSD-3-Clause AND BSD-3-Clause-Clear AND NCSA AND SMLNJ")

		self.assertEqual(
			[BSD_3_Clause_License, BSD_3_Clause_Clear, NCSA_License, SMLNJ_License],
			[term.License for term in expression.IterateExpression() if isinstance(term, SPDXLicense)]
		)


class ParsingExpressions(Testcase):
	"""Parsing SPDX license expressions into a tree."""

	def test_SingleLicense(self) -> None:
		expression = LicenseExpression.Parse("MIT")

		self.assertIsInstance(expression, SPDXLicense)
		self.assertIs(MIT_License, expression.License)
		self.assertIsNone(expression.Parent)

	def test_And(self) -> None:
		expression = LicenseExpression.Parse("Apache-2.0 AND MIT")

		self.assertIsInstance(expression, AndOperator)
		self.assertIs(Apache_2_0_License, expression.Left.License)
		self.assertIs(MIT_License, expression.Right.License)

	def test_Or(self) -> None:
		expression = LicenseExpression.Parse("Apache-2.0 OR BSD-2-Clause")

		self.assertIsInstance(expression, OrOperator)

	def test_With(self) -> None:
		expression = LicenseExpression.Parse("Apache-2.0 WITH LLVM-exception")

		self.assertIsInstance(expression, WithOperator)
		self.assertIsInstance(expression.Right, LicenseException)
		self.assertEqual("LLVM-exception", expression.Right.Identifier)

	def test_OrLater(self) -> None:
		"""``GPL-2.0-only+`` is the deprecated spelling SPDX still accepts."""
		expression = LicenseExpression.Parse("GPL-2.0-only+")

		self.assertIsInstance(expression, OrLaterOperator)
		self.assertIsInstance(expression.Operand, SPDXLicense)

	def test_Precedence(self) -> None:
		"""The spec's own example: AND is applied before OR."""
		expression = LicenseExpression.Parse("LGPL-2.1-only OR BSD-3-Clause AND MIT")

		self.assertIsInstance(expression, OrOperator)
		self.assertIsInstance(expression.Right, AndOperator)

	def test_Parentheses(self) -> None:
		expression = LicenseExpression.Parse("(LGPL-2.1-only OR BSD-3-Clause) AND MIT")

		self.assertIsInstance(expression, AndOperator)
		self.assertIsInstance(expression.Left, OrOperator)

	def test_KeywordsAreCaseInsensitive(self) -> None:
		"""Published metadata writes ``and`` as often as ``AND``."""
		expression = LicenseExpression.Parse("MIT and Apache-2.0")

		self.assertIsInstance(expression, AndOperator)

	def test_LicenseReference(self) -> None:
		expression = LicenseExpression.Parse("LicenseRef-Proprietary")

		self.assertIsInstance(expression, LicenseReference)
		self.assertEqual("Proprietary", expression.LicenseIdentifier)
		self.assertIsNone(expression.DocumentIdentifier)

	def test_DocumentReference(self) -> None:
		expression = LicenseExpression.Parse("DocumentRef-spdx-tool:LicenseRef-MyLicense")

		self.assertIsInstance(expression, LicenseReference)
		self.assertEqual("MyLicense", expression.LicenseIdentifier)
		self.assertEqual("spdx-tool", expression.DocumentIdentifier)


class ExpressionTree(Testcase):
	"""What a parsed expression knows about itself."""

	def test_ParentAndRoot(self) -> None:
		expression = LicenseExpression.Parse("LGPL-2.1-only OR BSD-3-Clause AND MIT")
		leaf = expression.Right.Right

		self.assertIs(expression.Right, leaf.Parent)
		self.assertIs(expression, leaf.Root)
		self.assertIsNone(expression.Parent)

	def test_ASharedLicenseGetsItsOwnLeaf(self) -> None:
		"""
		The predefined licenses are shared objects, so they can't carry a parent.

		:class:`SPDXLicense` is the wrapper that gives one a place in a tree, and two expressions naming the same
		license get two leaves around one license.
		"""
		first = LicenseExpression.Parse("MIT AND Apache-2.0")
		second = LicenseExpression.Parse("MIT OR ISC")

		self.assertIs(first.Left.License, second.Left.License)
		self.assertIsNot(first.Left, second.Left)
		self.assertIs(first, first.Left.Parent)
		self.assertIs(second, second.Left.Parent)


class IteratingExpressions(Testcase):
	"""The depth-first walk an expression offers over its own nodes."""

	@staticmethod
	def _label(node) -> str:
		if isinstance(node, (SPDXLicense, LicenseException)):
			return node.Identifier
		elif isinstance(node, OrLaterOperator):
			return "+"

		return node.KEYWORD

	def test_ALeafIsItsOwnExpression(self) -> None:
		leaf = SPDXLicense(MIT_License)

		self.assertEqual([leaf], list(leaf.IterateExpression()))

	def test_InfixOrder(self) -> None:
		"""A binary operator is yielded between its two operands, so the walk reads like the expression."""
		expression = LicenseExpression.Parse("MIT AND Apache-2.0")

		self.assertEqual(["MIT", "AND", "Apache-2.0"], [self._label(node) for node in expression.IterateExpression()])

	def test_TheSuffixOperatorComesAfterItsOperand(self) -> None:
		"""``+`` is written after the license it applies to, so it is yielded after it."""
		expression = LicenseExpression.Parse("MIT+")

		self.assertEqual(["MIT", "+"], [self._label(node) for node in expression.IterateExpression()])

	def test_ANestedExpressionReadsInWritingOrder(self) -> None:
		expression = LicenseExpression.Parse("(MIT OR ISC) AND Apache-2.0 WITH LLVM-exception")

		self.assertEqual(
			["MIT", "OR", "ISC", "AND", "Apache-2.0", "WITH", "LLVM-exception"],
			[self._label(node) for node in expression.IterateExpression()]
		)

	def test_EveryNodeIsYieldedOnce(self) -> None:
		"""The walk covers the operators too, not only the leaves - they carry a root as well."""
		expression = LicenseExpression.Parse("LGPL-2.1-only OR BSD-3-Clause AND MIT")
		nodes = list(expression.IterateExpression())

		self.assertEqual(5, len(nodes))
		self.assertEqual(5, len({id(node) for node in nodes}))
		self.assertIn(expression, nodes)
		self.assertTrue(all(node.Root is expression for node in nodes))

	def test_AnIncompleteOperatorYieldsWhatItHas(self) -> None:
		operator = AndOperator(SPDXLicense(MIT_License))

		self.assertEqual(["MIT", "AND"], [self._label(node) for node in operator.IterateExpression()])


class FormattingExpressions(Testcase):
	"""Rendering an expression back to SPDX syntax."""

	def test_RoundTrip(self) -> None:
		for expression in (
			"MIT",
			"Apache-2.0 AND MIT",
			"Apache-2.0 OR BSD-2-Clause",
			"LGPL-2.1-only OR BSD-3-Clause AND MIT",
			"(LGPL-2.1-only OR BSD-3-Clause) AND MIT",
			"Apache-2.0 WITH LLVM-exception",
			"GPL-2.0-only+",
			"LicenseRef-Proprietary",
			"DocumentRef-spdx-tool:LicenseRef-MyLicense",
		):
			self.assertEqual(expression, str(LicenseExpression.Parse(expression)))

	def test_RedundantParenthesesAreDropped(self) -> None:
		"""Only the parentheses the default precedence needs are written back."""
		self.assertEqual("Apache-2.0 AND MIT", str(LicenseExpression.Parse("(Apache-2.0 AND MIT)")))
		self.assertEqual("LGPL-2.1-only OR BSD-3-Clause AND MIT",
		                 str(LicenseExpression.Parse("LGPL-2.1-only OR (BSD-3-Clause AND MIT)")))

	def test_KeywordsAreNormalized(self) -> None:
		self.assertEqual("MIT AND Apache-2.0", str(LicenseExpression.Parse("MIT and Apache-2.0")))


class MalformedExpressions(Testcase):
	"""Expressions that can't be parsed."""

	def test_Empty(self) -> None:
		"""An empty string is a bad argument, like every other empty identifier in this module."""
		with self.assertRaises(ValueError):
			LicenseExpression.Parse("")

	def test_WhitespaceOnly(self) -> None:
		"""A non-empty string that tokenizes to nothing is a bad expression, not a bad argument."""
		with self.assertRaises(LicenseExpressionError):
			LicenseExpression.Parse("   ")

	def test_UnknownLicense(self) -> None:
		with self.assertRaises(LicenseExpressionError) as context:
			LicenseExpression.Parse("Definitely-Not-A-License")

		self.assertEqual("Definitely-Not-A-License", context.exception.Expression)
		self.assertEqual("Definitely-Not-A-License", context.exception.Identifier)

	def test_UnbalancedParentheses(self) -> None:
		for expression in ("(MIT AND Apache-2.0", "MIT AND Apache-2.0)", ")MIT("):
			with self.assertRaises(LicenseExpressionError) as context:
				LicenseExpression.Parse(expression)

			self.assertEqual(expression, context.exception.Expression)

	def test_DanglingOperator(self) -> None:
		for expression in ("MIT AND", "MIT OR", "Apache-2.0 WITH"):
			with self.assertRaises(LicenseExpressionError) as context:
				LicenseExpression.Parse(expression)

			self.assertEqual(expression, context.exception.Expression)

	def test_TrailingInput(self) -> None:
		with self.assertRaises(LicenseExpressionError) as context:
			LicenseExpression.Parse("MIT Apache-2.0")

		self.assertEqual("MIT Apache-2.0", context.exception.Expression)
		self.assertIsNone(context.exception.Identifier)

	def test_LicenseExpressionError_MessageOnly(self) -> None:
		"""The expression is required: raising the exception with a message only is a 'TypeError'."""
		with self.assertRaises(TypeError) as context:
			raise LicenseExpressionError("Malformed expression.")

		self.assertIn("'expression'", str(context.exception))

	def test_AMalformedExpressionIsALicensingError(self) -> None:
		"""The dedicated exception stays catchable through the module's base exception."""
		with self.assertRaises(LicensingError):
			LicenseExpression.Parse("MIT AND")


class ConstructingExpressions(Testcase):
	"""Building an expression tree by hand, top-down as well as bottom-up."""

	def test_BottomUp(self) -> None:
		expression = AndOperator(SPDXLicense(Apache_2_0_License), SPDXLicense(MIT_License))

		self.assertEqual("Apache-2.0 AND MIT", str(expression))
		self.assertIs(expression, expression.Left.Parent)
		self.assertIs(expression, expression.Right.Root)

	def test_TopDown(self) -> None:
		"""An empty operator is filled by assigning its operand slots, which links each operand back."""
		expression = AndOperator()
		expression.Left =  SPDXLicense(Apache_2_0_License)
		expression.Right = SPDXLicense(MIT_License)

		self.assertIs(expression, expression.Left.Parent)
		self.assertIs(expression, expression.Right.Parent)
		self.assertEqual("Apache-2.0 AND MIT", str(expression))

	def test_ParentRecordsWithoutFillingASlot(self) -> None:
		"""``parent=`` can't know which slot an operand belongs in, so it records the parent and nothing else."""
		expression = AndOperator()
		operand = SPDXLicense(Apache_2_0_License, parent=expression)

		self.assertIs(expression, operand.Parent)
		self.assertIsNone(expression.Left)
		self.assertIsNone(expression.Right)

	def test_OperandsAreAssignable(self) -> None:
		expression = AndOperator()
		expression.Left = SPDXLicense(Apache_2_0_License)
		expression.Right = SPDXLicense(MIT_License)

		self.assertEqual("Apache-2.0 AND MIT", str(expression))
		self.assertIs(expression, expression.Right.Parent)

	def test_UnaryOperandIsAssignable(self) -> None:
		expression = OrLaterOperator()
		expression.Operand = SPDXLicense(MIT_License)

		self.assertEqual("MIT+", str(expression))
		self.assertIs(expression, expression.Operand.Parent)

	def test_AnOperandCannotBeStolenFromItsOperator(self) -> None:
		"""An expression is an operand of one operator; moving it would leave the first one half-linked."""
		source = AndOperator(SPDXLicense(Apache_2_0_License), SPDXLicense(MIT_License))
		target = OrOperator()

		with self.assertRaises(LicensingError):
			target.Left = source.Right

	def test_AFilledSlotIsNotOverwritten(self) -> None:
		"""An operand slot is filled once; replacing it would silently orphan what it held."""
		expression = AndOperator(SPDXLicense(Apache_2_0_License), SPDXLicense(MIT_License))

		with self.assertRaises(LicensingError):
			expression.Left = SPDXLicense(ISC_License)

		with self.assertRaises(LicensingError):
			OrLaterOperator(SPDXLicense(MIT_License)).Operand = SPDXLicense(ISC_License)

	def test_DetachingIsNotSupported(self) -> None:
		"""``Parent`` records a parent; it can't be unset, because the operator would keep pointing at the node."""
		expression = AndOperator(SPDXLicense(Apache_2_0_License), SPDXLicense(MIT_License))

		with self.assertRaises(ValueError):
			expression.Left.Parent = None

	def test_TheRootOfASubtreeFollowsItsNewParent(self) -> None:
		subtree = AndOperator(SPDXLicense(Apache_2_0_License), SPDXLicense(MIT_License))
		leaf = subtree.Left
		expression = OrOperator(subtree, SPDXLicense(MIT_License))

		self.assertIs(expression, leaf.Root)
		self.assertIs(subtree, leaf.Parent)


class AbstractExpressions(Testcase):
	"""The base-classes exist to be derived from."""

	def test_TheBaseClassesCannotBeInstantiated(self) -> None:
		for cls in (LicenseExpression, Operator, UnaryOperator, BinaryOperator):
			with self.subTest(cls=cls.__name__):
				with self.assertRaises(AbstractClassError):
					cls()


class MalformedTrees(Testcase):
	"""What a node rejects when it is built by hand."""

	def test_ALeafCannotBeAParent(self) -> None:
		"""Only an :class:`Operator` is applied to operands, so only an operator can be a parent."""
		with self.assertRaises(TypeError) as context:
			SPDXLicense(MIT_License, parent=SPDXLicense(Apache_2_0_License))

		self.assertIn("is not an Operator", str(context.exception))

	def test_AnIncompleteOperatorCannotBeRendered(self) -> None:
		for expression, message in (
			(OrOperator(), "has no left operand yet"),
			(OrOperator(SPDXLicense(MIT_License)), "has no right operand yet"),
			(OrLaterOperator(), "has no operand yet"),
		):
			with self.subTest(expression=expression.__class__.__name__, message=message):
				with self.assertRaises(LicensingError) as context:
					str(expression)

				self.assertIn(message, str(context.exception))

	def test_OnlyAnExpressionCanBeAnOperand(self) -> None:
		for call in (
			lambda: AndOperator("MIT", SPDXLicense(MIT_License)),
			lambda: AndOperator(SPDXLicense(MIT_License), "MIT"),
			lambda: OrLaterOperator("MIT"),
			lambda: SPDXLicense(MIT_License, parent="MIT"),
		):
			with self.assertRaises(TypeError):
				call()

	def test_OnlyALicenseCanBeALeaf(self) -> None:
		with self.assertRaises(TypeError) as context:
			SPDXLicense("MIT")

		self.assertIn("is not a License", str(context.exception))

	def test_AnIdentifierIsANonEmptyString(self) -> None:
		for call, exception in (
			(lambda: LicenseReference(""), ValueError),
			(lambda: LicenseReference(42), TypeError),
			(lambda: LicenseReference("MyLicense", ""), ValueError),
			(lambda: LicenseReference("MyLicense", 42), TypeError),
			(lambda: LicenseException(""), ValueError),
			(lambda: LicenseException(42), TypeError),
			(lambda: LicenseExpression.Parse(42), TypeError),
		):
			with self.assertRaises(exception):
				call()


class OriginalText(Testcase):
	"""An expression keeps the text it was parsed from, because rendering it back is not the same string."""

	def test_TheRootKeepsWhatWasParsed(self) -> None:
		self.assertEqual("Apache-2.0 OR MIT", LicenseExpression.Parse("Apache-2.0 OR MIT").OriginalText)

	def test_RenderingIsNotTheSameAsWhatWasWritten(self) -> None:
		"""``or`` parses; ``__str__`` renders the canonical ``OR``. This is why the text has to be kept."""
		expression = LicenseExpression.Parse("Apache-2.0 or MIT")

		self.assertEqual("Apache-2.0 OR MIT", str(expression))
		self.assertEqual("Apache-2.0 or MIT", expression.OriginalText)

	def test_EveryNodeAnswersWithTheRoots(self) -> None:
		"""A tree comes from one string, so a leaf reports the whole expression rather than its own fragment."""
		expression = LicenseExpression.Parse("Apache-2.0 OR MIT")

		for node in expression.IterateExpression():
			with self.subTest(node=str(node)):
				self.assertEqual("Apache-2.0 OR MIT", node.OriginalText)

	def test_ATreeBuiltInCodeWasOriginalTextNothing(self) -> None:
		self.assertEqual("", SPDXLicense(Apache_2_0_License).OriginalText)


class BaseLicenses(Testcase):
	"""The intermediate base-class collecting the nodes that name a license."""

	def test_BothLeafKindsAreOne(self) -> None:
		self.assertTrue(issubclass(SPDXLicense, BaseLicense))
		self.assertTrue(issubclass(LicenseReference, BaseLicense))

	def test_AnExceptionIsNotOne(self) -> None:
		"""The right operand of ``WITH`` is granted *from* a license; it isn't one."""
		self.assertFalse(issubclass(LicenseException, BaseLicense))

	def test_AnOperatorIsNotOne(self) -> None:
		for operatorType in (AndOperator, OrOperator, WithOperator, OrLaterOperator):
			with self.subTest(operator=operatorType.__name__):
				self.assertFalse(issubclass(operatorType, BaseLicense))

	def test_ItIsAbstract(self) -> None:
		with self.assertRaises(AbstractClassError):
			BaseLicense()

	def test_BothAnswerIdentifier(self) -> None:
		"""Which is the point: a report collects them without branching on which kind it got."""
		expression = LicenseExpression.Parse("MIT AND LicenseRef-Proprietary")

		self.assertEqual(
			["MIT", "LicenseRef-Proprietary"],
			[term.Identifier for term in expression.IterateExpression() if isinstance(term, BaseLicense)]
		)

	def test_AReferenceIdentifierCarriesItsDocument(self) -> None:
		"""``Identifier`` is the whole reference; ``LicenseIdentifier`` is the part after ``LicenseRef-``."""
		reference = LicenseExpression.Parse("DocumentRef-spdx:LicenseRef-Custom")

		self.assertEqual("DocumentRef-spdx:LicenseRef-Custom", reference.Identifier)
		self.assertEqual("Custom", reference.LicenseIdentifier)
		self.assertEqual("spdx", reference.DocumentIdentifier)

	def test_AnExceptionIsNotCollected(self) -> None:
		expression = LicenseExpression.Parse("Apache-2.0 WITH LLVM-exception")

		self.assertEqual(
			["Apache-2.0"],
			[term.Identifier for term in expression.IterateExpression() if isinstance(term, BaseLicense)]
		)


class LicenseHomepages(Testcase):
	"""Where the licensor itself publishes the license, and its text by format."""

	def test_TheLicensorsOwnPage(self) -> None:
		self.assertEqual("https://www.apache.org/licenses/LICENSE-2.0", Apache_2_0_License.URL)
		self.assertEqual("https://creativecommons.org/publicdomain/zero/1.0/", CC0_1_0.URL)

	def test_ALicenseWithNoHomeOfItsOwn(self) -> None:
		"""``MIT`` and the BSD licenses are published by OSI and nobody else, and that URL is :attr:`OSIURL`."""
		for spdxLicense in (MIT_License, BSD_3_Clause_License):
			with self.subTest(license=spdxLicense.SPDXIdentifier):
				self.assertIsNone(spdxLicense.URL)
				self.assertIsNotNone(spdxLicense.OSIURL)

	def test_TheTextByFormat(self) -> None:
		self.assertEqual(
			"https://www.apache.org/licenses/LICENSE-2.0.txt",
			Apache_2_0_License.TextURLs["txt"]
		)
		self.assertEqual(
			"https://creativecommons.org/publicdomain/zero/1.0/legalcode.txt",
			CC0_1_0.TextURLs["txt"]
		)

	def test_ALicenseThatPublishesNoText(self) -> None:
		self.assertEqual({}, MIT_License.TextURLs)

	def test_TheReturnedMappingIsACopy(self) -> None:
		"""Editing it must not reach :data:`LICENSE_TEXT_URLS`."""
		urls = Apache_2_0_License.TextURLs
		urls["txt"] = "https://example.org/not-the-license"

		self.assertEqual("https://www.apache.org/licenses/LICENSE-2.0.txt", Apache_2_0_License.TextURLs["txt"])

	def test_BothTablesNameOnlyPredefinedLicenses(self) -> None:
		identifiers = {spdxLicense.SPDXIdentifier for spdxLicense in LICENSES}

		self.assertEqual(set(), set(LICENSE_URLS) - identifiers)
		self.assertEqual(set(), set(LICENSE_TEXT_URLS) - identifiers)

	def test_EveryFormatIsAnExtension(self) -> None:
		"""The key is a file extension without its dot, so a caller can build a filename from it."""
		for spdxIdentifier, urls in LICENSE_TEXT_URLS.items():
			for extension, url in urls.items():
				with self.subTest(license=spdxIdentifier, format=extension):
					self.assertIn(extension, ("txt", "md", "rst", "tex"))
					self.assertTrue(url.startswith("https://"))

	def test_ATextURLEndsInItsFormat(self) -> None:
		"""Except where the licensor doesn't name the file after it - which is worth seeing rather than assuming."""
		exceptions = {
			"https://unlicense.org/UNLICENSE",
			"https://www.mozilla.org/media/MPL/2.0/index.txt",
			"https://gitlab.freedesktop.org/freetype/freetype/-/raw/master/docs/FTL.TXT",
			"https://sourceware.org/git/?p=bzip2.git;a=blob_plain;f=LICENSE;hb=bzip2-1.0.6"
		}

		for spdxIdentifier, urls in LICENSE_TEXT_URLS.items():
			for extension, url in urls.items():
				with self.subTest(license=spdxIdentifier, format=extension):
					self.assertTrue(url.endswith(f".{extension}") or url in exceptions)

	def test_ALicensePublishedInSeveralFormats(self) -> None:
		"""The GNU licenses are the reason this is a mapping rather than one more URL property."""
		self.assertEqual(
			{"txt", "md", "rst", "tex"},
			set(GPL_3_0_only.TextURLs)
		)
		self.assertEqual("https://www.gnu.org/licenses/gpl-3.0.rst", GPL_3_0_only.TextURLs["rst"])

	def test_APairSharesItsPublisherURLs(self) -> None:
		"""``-only`` and ``-or-later`` are one document at GNU, as they are at OSI."""
		self.assertEqual(GPL_3_0_only.URL, GPL_3_0_or_later.URL)
		self.assertEqual(GPL_3_0_only.TextURLs, GPL_3_0_or_later.TextURLs)

	def test_TheFourURLsAreDifferentQuestions(self) -> None:
		"""Catalogue entry, OSI's entry, the licensor's page, the text - four properties, four answers."""
		self.assertEqual("https://spdx.org/licenses/Apache-2.0.html", Apache_2_0_License.SPDXURL)
		self.assertEqual("https://opensource.org/license/apache-2.0", Apache_2_0_License.OSIURL)
		self.assertEqual("https://www.apache.org/licenses/LICENSE-2.0", Apache_2_0_License.URL)
		self.assertEqual("https://www.apache.org/licenses/LICENSE-2.0.txt", Apache_2_0_License.TextURLs["txt"])


class LicenseURLs(Testcase):
	"""Where a license's text is published: derived at SPDX, looked up at OSI."""

	def test_TheSPDXURLIsDerived(self) -> None:
		self.assertEqual("https://spdx.org/licenses/MIT.html", MIT_License.SPDXURL)
		self.assertEqual("https://spdx.org/licenses/GPL-2.0-or-later.html", GPL_2_0_or_later.SPDXURL)

	def test_EveryPredefinedLicenseHasOne(self) -> None:
		for spdxLicense in LICENSES:
			with self.subTest(license=spdxLicense.SPDXIdentifier):
				self.assertEqual(f"https://spdx.org/licenses/{spdxLicense.SPDXIdentifier}.html", spdxLicense.SPDXURL)

	def test_TheOSIURLIsLookedUp(self) -> None:
		"""OSI's addresses don't follow the SPDX identifier, which is why they are a table."""
		self.assertEqual("https://opensource.org/license/mit", MIT_License.OSIURL)
		self.assertEqual("https://opensource.org/license/isc", ISC_License.OSIURL)

	def test_TwoIdentifiersCanShareOneOSIPage(self) -> None:
		"""*only* versus *or later* is SPDX's distinction, not OSI's."""
		self.assertEqual(GPL_2_0_only.OSIURL, GPL_2_0_or_later.OSIURL)
		self.assertEqual("https://opensource.org/license/gpl-2.0", GPL_2_0_only.OSIURL)

	def test_ALicenseOSIDidNotApproveHasNone(self) -> None:
		self.assertFalse(CC0_1_0.OSIApproved)
		self.assertIsNone(CC0_1_0.OSIURL)

	def test_PSFLicenseIsNotApproved(self) -> None:
		"""SPDX marks PSF-2.0 neither OSI- nor FSF-approved; OSI's 'Python-2.0' page is the stack of Python licenses."""
		self.assertFalse(PSF_2_0_License.OSIApproved)
		self.assertFalse(PSF_2_0_License.FSFApproved)
		self.assertIsNone(PSF_2_0_License.OSIURL)

	def test_AnOSIURLExistsExactlyWhenOSIApproved(self) -> None:
		"""Except ``MIT-Modern-Variant``: SPDX marks it OSI approved, but OSI's license list has no page for it."""
		from pyTooling.Licensing import MIT_Modern_Variant

		for spdxLicense in LICENSES:
			if spdxLicense is MIT_Modern_Variant:
				continue

			with self.subTest(license=spdxLicense.SPDXIdentifier):
				self.assertEqual(spdxLicense.OSIApproved, spdxLicense.OSIURL is not None)

		self.assertTrue(MIT_Modern_Variant.OSIApproved)
		self.assertIsNone(MIT_Modern_Variant.OSIURL)

	def test_TheTableNamesOnlyPredefinedLicenses(self) -> None:
		"""An entry for an identifier no license carries would never be reached."""
		identifiers = {spdxLicense.SPDXIdentifier for spdxLicense in LICENSES}

		self.assertEqual(set(), set(OSI_LICENSE_URLS) - identifiers)

	def test_AnUnlistedLicenseHasNoOSIURL(self) -> None:
		self.assertIsNone(License("Not-A-Real-Identifier", "Not a real license").OSIURL)


class AbsentLicenses(Testcase):
	"""SPDX's ``NONE`` and ``NOASSERTION``, which are values a field holds instead of an expression."""

	def test_BothParse(self) -> None:
		for text, absence in (("NONE", LicenseAbsence.NoLicense), ("NOASSERTION", LicenseAbsence.NoAssertion)):
			with self.subTest(expression=text):
				expression = LicenseExpression.Parse(text)

				self.assertIsInstance(expression, UnknownLicense)
				self.assertIs(absence, expression.Absence)
				self.assertEqual(text, str(expression))
				self.assertEqual(text, expression.Identifier)

	def test_TheyAreTwoDifferentStatements(self) -> None:
		"""``NONE`` says no license applies; ``NOASSERTION`` says nobody claimed either way."""
		self.assertNotEqual(
			LicenseExpression.Parse("NONE").Absence,
			LicenseExpression.Parse("NOASSERTION").Absence
		)

	def test_NeitherCanBeAnOperand(self) -> None:
		"""SPDX's grammar is ``simple-expression | compound-expression``; neither value is a term inside one."""
		for text in ("MIT AND NOASSERTION", "NONE OR MIT", "NOASSERTION WITH LLVM-exception", "MIT AND (NONE)"):
			with self.subTest(expression=text):
				with self.assertRaises(LicenseExpressionError):
					LicenseExpression.Parse(text)

	def test_ItsParentIsReadOnly(self) -> None:
		"""Every other node's ``Parent`` is assignable; this one's can't be, so it is a read-only property."""
		with self.assertRaises(AttributeError):
			UnknownLicense().Parent = AndOperator(SPDXLicense(MIT_License), SPDXLicense(ISC_License))

	def test_ItRefusesToBecomeAnOperand(self) -> None:
		"""Built in code rather than parsed, the same rule has to hold - an operator assigns its operands' parent."""
		with self.assertRaises(AttributeError):
			AndOperator(SPDXLicense(MIT_License), UnknownLicense())

	def test_TheDefaultIsNoAssertion(self) -> None:
		"""Saying nothing about a license is a stronger claim than saying there is none, so it isn't the default."""
		self.assertIs(LicenseAbsence.NoAssertion, UnknownLicense().Absence)

	def test_ItIsALicenseNode(self) -> None:
		self.assertIsInstance(UnknownLicense(), BaseLicense)

	def test_TheAbsenceMustBeOne(self) -> None:
		with self.assertRaises(TypeError):
			UnknownLicense("NOASSERTION")


class ProprietaryLicenses(Testcase):
	"""A license that isn't published, which SPDX has no way to name."""

	def test_ItRendersAsALicenseRef(self) -> None:
		self.assertEqual("LicenseRef-Proprietary", str(ProprietaryLicense()))
		self.assertEqual("LicenseRef-Proprietary", ProprietaryLicense().Identifier)

	def test_ItIsALicenseReference(self) -> None:
		"""Which is what it writes, so it is what it is."""
		proprietary = ProprietaryLicense()

		self.assertIsInstance(proprietary, LicenseReference)
		self.assertIsInstance(proprietary, BaseLicense)
		self.assertEqual("Proprietary", proprietary.LicenseIdentifier)
		self.assertIsNone(proprietary.DocumentIdentifier)

	def test_ParsingItBackGivesAPlainReference(self) -> None:
		"""Deliberate: SPDX defines no convention making that identifier mean *proprietary*."""
		parsed = LicenseExpression.Parse("LicenseRef-Proprietary")

		self.assertIsInstance(parsed, LicenseReference)
		self.assertNotIsInstance(parsed, ProprietaryLicense)

	def test_ItCanBeAnOperand(self) -> None:
		"""Unlike an absent license - a proprietary license exists, it just isn't published."""
		expression = AndOperator(SPDXLicense(MIT_License), ProprietaryLicense())

		self.assertEqual("MIT AND LicenseRef-Proprietary", str(expression))


class PublicDomainStatements(Testcase):
	"""A work in the public domain, which SPDX has no identifier for."""

	def test_ItRendersAsALicenseRef(self) -> None:
		self.assertEqual("LicenseRef-Public-Domain", str(PublicDomain()))
		self.assertEqual("LicenseRef-Public-Domain", PublicDomain().Identifier)
		self.assertEqual("Public Domain", PublicDomain().Name)

	def test_ItIsALicenseReference(self) -> None:
		"""Which is what it writes, so it is what it is."""
		publicDomain = PublicDomain()

		self.assertIsInstance(publicDomain, LicenseReference)
		self.assertIsInstance(publicDomain, BaseLicense)
		self.assertEqual("Public-Domain", publicDomain.LicenseIdentifier)
		self.assertIsNone(publicDomain.DocumentIdentifier)

	def test_ParsingItBackGivesAPlainReference(self) -> None:
		"""Deliberate: SPDX defines no convention making that identifier mean *public domain*."""
		parsed = LicenseExpression.Parse("LicenseRef-Public-Domain")

		self.assertIsInstance(parsed, LicenseReference)
		self.assertNotIsInstance(parsed, PublicDomain)

	def test_ItCanBeAnOperand(self) -> None:
		"""Some files of a work are in the public domain, the rest under a license."""
		expression = AndOperator(SPDXLicense(MIT_License), PublicDomain())

		self.assertEqual("MIT AND LicenseRef-Public-Domain", str(expression))
