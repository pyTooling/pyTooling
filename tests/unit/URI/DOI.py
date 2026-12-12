# ==================================================================================================================== #
#             _____           _ _              _   _ ____  ___                                                         #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _ | | | |  _ \|_ _|                                                        #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` || | | | |_) || |                                                         #
# | |_) | |_| || | (_) | (_) | | | | | | (_| || |_| |  _ < | |                                                         #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)___/|_| \_\___|                                                        #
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
Unit tests for :class:`pyTooling.URI.DOI`: a Digital Object Identifier of the DOI Handbook, read by :meth:`DOI.Parse`.
"""
from pyTooling.URI     import DOI, URL, URLError
from pyTooling.Testing import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Instantiation(Testcase):
	def test_DOI(self) -> None:
		doi = DOI("1109", "IEEESTD.2019.8938196")

		self.assertEqual("10", doi.DirectoryIndicator)
		self.assertEqual("1109", doi.RegistrantCode)
		self.assertEqual("IEEESTD.2019.8938196", doi.Suffix)
		self.assertEqual("10.1109", doi.Prefix)
		self.assertEqual("10.1109/IEEESTD.2019.8938196", str(doi))

	def test_RegistrantCode_Parts(self) -> None:
		"""A registrant code may have further '.'-separated parts."""
		doi = DOI("500.100", "x")

		self.assertEqual("10", doi.DirectoryIndicator)
		self.assertEqual("500.100", doi.RegistrantCode)

	def test_DirectoryIndicator_Other(self) -> None:
		"""Another directory indicator than '10', which the DOI Foundation may use in the future."""
		doi = DOI("1", "x", directoryIndicator="11")

		self.assertEqual("11", doi.DirectoryIndicator)
		self.assertEqual("11.1", doi.Prefix)
		self.assertEqual("11.1/x", str(doi))

	def test_Slots(self) -> None:
		self.assertFalse(hasattr(DOI("1000", "1"), "__dict__"))

	def test_RegistrantCode_Errors(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = DOI(None, "x")
		self.assertEqual("Parameter 'registrantCode' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = DOI(1109, "x")
		self.assertEqual("Parameter 'registrantCode' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

		for registrantCode in ("", "a", "1.", ".1", "1..2", "\u0661"):
			with self.subTest(registrantCode=registrantCode):
				with self.assertRaises(ValueError) as context:
					_ = DOI(registrantCode, "x")
				self.assertEqual("Parameter 'registrantCode' is no registrant code.", str(context.exception))

	def test_DirectoryIndicator_Errors(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = DOI("1000", "x", directoryIndicator=None)
		self.assertEqual("Parameter 'directoryIndicator' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = DOI("1000", "x", directoryIndicator=10)
		self.assertEqual("Parameter 'directoryIndicator' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

		for directoryIndicator in ("", "1.0", "x"):
			with self.subTest(directoryIndicator=directoryIndicator):
				with self.assertRaises(ValueError) as context:
					_ = DOI("1000", "x", directoryIndicator=directoryIndicator)
				self.assertEqual("Parameter 'directoryIndicator' is no directory indicator.", str(context.exception))

	def test_Suffix_Errors(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = DOI("1000", None)
		self.assertEqual("Parameter 'suffix' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = DOI("1000", 1)
		self.assertEqual("Parameter 'suffix' is not of type 'str'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = DOI("1000", "")
		self.assertEqual("Parameter 'suffix' is empty.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = DOI("1000", "a\tb")
		self.assertEqual("Parameter 'suffix' holds a character, which is no graphic character.", str(context.exception))
		self.assertListEqual(["Got character '\\t' (U+0009, category 'Cc')."], context.exception.__notes__)

	def test_Suffix_Graphic(self) -> None:
		"""Spaces, punctuation and non-ASCII letters are graphic characters."""
		doi = DOI("26321", "\u00e1.guti\u00e9rrez zarza/02#2018,%")

		self.assertEqual("\u00e1.guti\u00e9rrez zarza/02#2018,%", doi.Suffix)


class Parsing(Testcase):
	def test_Forms(self) -> None:
		"""The DOI name itself, its URI, URN and HTTP proxy forms, in any case."""
		for text in (
			"10.1109/IEEESTD.2019.8938196",
			"doi:10.1109/IEEESTD.2019.8938196",
			"DOI:10.1109/IEEESTD.2019.8938196",
			"urn:doi:10.1109/IEEESTD.2019.8938196",
			"https://doi.org/10.1109/IEEESTD.2019.8938196",
			"http://doi.org/10.1109/IEEESTD.2019.8938196",
			"https://dx.doi.org/10.1109/IEEESTD.2019.8938196"
		):
			with self.subTest(text=text):
				doi = DOI.Parse(text)

				self.assertEqual("10.1109", doi.Prefix)
				self.assertEqual("IEEESTD.2019.8938196", doi.Suffix)

	def test_PercentDecoding(self) -> None:
		"""The URI, URN and proxy forms are percent-decoded; the DOI name itself keeps a '%'."""
		self.assertEqual("\u00e1.guti\u00e9rrez", DOI.Parse("doi:10.26321/%C3%A1.guti%C3%A9rrez").Suffix)
		self.assertEqual("456#789", DOI.Parse("https://doi.org/10.1000/456%23789").Suffix)
		self.assertEqual("100%23", DOI.Parse("10.1000/100%23").Suffix)

	def test_RegistrantCodeParts(self) -> None:
		"""The prefix splits at its first '.': directory indicator and registrant code."""
		doi = DOI.Parse("10.500.100/x")

		self.assertEqual("10", doi.DirectoryIndicator)
		self.assertEqual("500.100", doi.RegistrantCode)

	def test_SuffixWithSlash(self) -> None:
		"""Only the first '/' separates prefix and suffix."""
		self.assertEqual("a/b/c", DOI.Parse("10.1000/a/b/c").Suffix)

	def test_Errors(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = DOI.Parse(None)
		self.assertEqual("Parameter 'doi' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = DOI.Parse(10.1)
		self.assertEqual("Parameter 'doi' is not of type 'str'.", str(context.exception))

		with self.assertRaises(URLError) as context:
			_ = DOI.Parse("abc")
		self.assertEqual("Missing '/' between prefix and suffix when parsing DOI 'abc'.", str(context.exception))

		for text in ("10/abc", "11/x", "10./x", "a.1/x"):
			with self.subTest(text=text):
				with self.assertRaises(URLError) as context:
					_ = DOI.Parse(text)
				prefix = text.partition("/")[0]
				self.assertEqual(f"Invalid prefix '{prefix}' when parsing DOI '{text}'.", str(context.exception))

		with self.assertRaises(URLError) as context:
			_ = DOI.Parse("10.1000/")
		self.assertEqual("Invalid suffix '' when parsing DOI '10.1000/'.", str(context.exception))
		self.assertIsInstance(context.exception.__cause__, ValueError)


class Equality(Testcase):
	def test_CaseInsensitiveASCII(self) -> None:
		"""The letters A to Z equal their lower-case letters (DOI Handbook)."""
		first =  DOI.Parse("10.5594/SMPTE.ST2067-21.2020")
		second = DOI.Parse("10.5594/sMPTE.sT2067-21.2020")

		self.assertEqual(first, second)
		self.assertFalse(first != second)
		self.assertEqual(hash(first), hash(second))

	def test_CaseSensitiveNonASCII(self) -> None:
		"""Other letters are compared as they are: A with acute isn't a with acute (DOI Handbook)."""
		first =  DOI("26321", "\u00c1.GUTI\u00c9RREZ")
		second = DOI("26321", "\u00e1.guti\u00e9rrez")

		self.assertNotEqual(first, second)

	def test_Prefix(self) -> None:
		self.assertNotEqual(DOI("1000", "x"), DOI("1001", "x"))
		self.assertNotEqual(DOI("1000", "x"), DOI("1000", "x", directoryIndicator="11"))

	def test_UnsupportedOperand(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = DOI("1000", "x") == "10.1000/x"
		self.assertEqual("Second operand is not supported by == operator.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = DOI("1000", "x") != "10.1000/x"
		self.assertEqual("Second operand is not supported by != operator.", str(context.exception))


class ProxyURL(Testcase):
	def test_URL(self) -> None:
		url = DOI("1109", "IEEESTD.2019.8938196").URL

		self.assertIsInstance(url, URL)
		self.assertEqual("https://doi.org/10.1109/IEEESTD.2019.8938196", str(url))

	def test_PercentEncoding(self) -> None:
		"""'#', '/', ',', '%' and non-ASCII characters of the suffix are percent-encoded (DOI Handbook)."""
		self.assertEqual("https://doi.org/10.1000/456%23789", str(DOI("1000", "456#789").URL))
		self.assertEqual("https://doi.org/10.1000/a%2Fb%2Cc%25", str(DOI("1000", "a/b,c%").URL))
		suffix = "\u00e1.guti\u00e9rrez"

		self.assertEqual("https://doi.org/10.26321/%C3%A1.guti%C3%A9rrez", str(DOI("26321", suffix).URL))

	def test_Unreserved(self) -> None:
		"""Letters, digits and -._~!$&'()*+;=:@ stay as they are."""
		suffix = "Az09-._~!$&'()*+;=:@"

		self.assertEqual(f"https://doi.org/10.1000/{suffix}", str(DOI("1000", suffix).URL))

	def test_RoundTrip(self) -> None:
		doi = DOI("26321", "\u00e1.guti\u00e9rrez/02#2018")

		self.assertEqual(doi, DOI.Parse(str(doi.URL)))
