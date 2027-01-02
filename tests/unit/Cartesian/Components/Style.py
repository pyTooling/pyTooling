# ==================================================================================================================== #
#             _____           _ _               ____           _            _             ____  ____                   #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  / ___|__ _ _ __| |_ ___  ___(_) __ _ _ __ |___ \|  _ \                  #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` || |   / _` | '__| __/ _ \/ __| |/ _` | '_ \  __) | | | |                 #
# | |_) | |_| || | (_) | (_) | | | | | | (_| || |__| (_| | |  | ||  __/\__ \ | (_| | | | |/ __/| |_| |                 #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)____\__,_|_|   \__\___||___/_|\__,_|_| |_|_____|____/                  #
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
Unit tests for :mod:`pyTooling.Cartesian2D.Components.Style`.
"""
from pyTooling.Cartesian2D                  import ChamferCorner
from pyTooling.Cartesian2D.Drawing          import CurrentColor, Fill, Font, FontStyle, HatchFill, RGBAColor, Stroke
from pyTooling.Cartesian2D.Components.Style import DiagramStyle, StructureStyle, TextStyle
from pyTooling.Testing                      import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


RED = Fill(RGBAColor(255, 0, 0))


class TextStyles(Testcase):
	def test_Defaults(self) -> None:
		style = TextStyle()

		self.assertIsNone(style.Font)
		self.assertIsNone(style.Fill)

	def test_Properties(self) -> None:
		font =  Font("serif", 8)
		style = TextStyle(font, RED)

		self.assertIs(font, style.Font)
		self.assertIs(RED, style.Fill)

	def test_Parameters(self) -> None:
		for name, message in (
			("font", "Parameter 'font' is not of type 'Font'."),
			("fill", "Parameter 'fill' is not of type 'Fill'.")
		):
			with self.subTest(name=name):
				with self.assertRaises(TypeError) as context:
					_ = TextStyle(**{name: "red"})

				self.assertEqual(message, str(context.exception))

	def test_Pattern(self) -> None:
		"""A pattern fills areas, but no texts."""
		pattern = HatchFill(RGBAColor(0, 0, 0))
		for name in ("fill", ):
			with self.subTest(name=name):
				with self.assertRaises(TypeError) as context:
					_ = TextStyle(**{name: pattern})

				self.assertEqual(f"Parameter '{name}' is a pattern.", str(context.exception))
				self.assertListEqual(
					["Got type 'pyTooling.Cartesian2D.Drawing.HatchFill'.", "Use 'Fill' for a text."],
					context.exception.__notes__
				)


class StructureStyles(Testcase):
	def test_Defaults(self) -> None:
		style = StructureStyle()

		self.assertEqual(Font("monospace", 10, isMonospaced=True), style.Font)
		self.assertEqual(Font("monospace", 10, bold=True, isMonospaced=True), style.NameFont)
		self.assertEqual(Fill(CurrentColor()), style.TextFill)
		self.assertEqual(Fill(RGBAColor(118, 118, 118)), style.MutedFill)
		self.assertEqual(Fill(RGBAColor(0, 114, 178, 0.25)), style.HeaderFill)
		self.assertIsNone(style.BodyFill)
		self.assertEqual(Stroke(1, CurrentColor()), style.Outline)
		self.assertEqual(Stroke(0.5, RGBAColor(128, 128, 128, 0.7)), style.Separator)
		self.assertEqual(4, style.Corner.Radius)
		self.assertEqual(15, style.RowHeight)
		self.assertEqual(8, style.Padding)
		self.assertEqual(12, style.ColumnGap)
		self.assertEqual(12, style.Indentation)

	def test_Font(self) -> None:
		"""The other fonts and the distances follow from the font."""
		style = StructureStyle(Font("sans-serif", 20, fontStyle=FontStyle.Italic, characterWidth=0.5))

		self.assertEqual(Font("sans-serif", 20, bold=True, characterWidth=0.5), style.NameFont)
		self.assertEqual(30, style.RowHeight)
		self.assertEqual(16, style.Padding)
		self.assertEqual(20, style.ColumnGap)
		self.assertEqual(20, style.Indentation)

	def test_Properties(self) -> None:
		nameFont = Font("serif", 14)
		blue =     Fill(RGBAColor(0, 0, 255))
		stroke =   Stroke(2, RGBAColor(0, 255, 0))
		corner =   ChamferCorner(3)
		style =    StructureStyle(
			nameFont=nameFont, textFill=RED, mutedFill=blue, headerFill=None, bodyFill=RED, outline=None, separator=stroke,
			corner=corner, rowHeight=10, padding=0, columnGap=1, indentation=2.5
		)

		self.assertIs(nameFont, style.NameFont)
		self.assertIs(RED, style.TextFill)
		self.assertIs(blue, style.MutedFill)
		self.assertIsNone(style.HeaderFill)
		self.assertIs(RED, style.BodyFill)
		self.assertIsNone(style.Outline)
		self.assertIs(stroke, style.Separator)
		self.assertIs(corner, style.Corner)
		self.assertEqual(10, style.RowHeight)
		self.assertEqual(0, style.Padding)
		self.assertEqual(1, style.ColumnGap)
		self.assertEqual(2.5, style.Indentation)

	def test_None(self) -> None:
		for name in ("font", "textFill", "mutedFill"):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = StructureStyle(**{name: None})

				self.assertEqual(f"Parameter '{name}' is None.", str(context.exception))

	def test_Type(self) -> None:
		for name, typeName in (
			("font",        "'Font'"),
			("nameFont",    "'Font'"),
			("textFill",    "'Fill'"),
			("mutedFill",   "'Fill'"),
			("headerFill",  "'Fill'"),
			("bodyFill",    "'Fill'"),
			("outline",     "'Stroke'"),
			("separator",   "'Stroke'"),
			("corner",      "'Corner'"),
			("rowHeight",   "'float' or 'int'"),
			("padding",     "'float' or 'int'"),
			("columnGap",   "'float' or 'int'"),
			("indentation", "'float' or 'int'")
		):
			with self.subTest(name=name):
				with self.assertRaises(TypeError) as context:
					_ = StructureStyle(**{name: "text"})

				self.assertEqual(f"Parameter '{name}' is not of type {typeName}.", str(context.exception))

	def test_Value(self) -> None:
		for name, value, message in (
			("rowHeight",   9.5, "Parameter 'rowHeight' is smaller than the font's size."),
			("padding",     -1,  "Parameter 'padding' is negative."),
			("columnGap",   -1,  "Parameter 'columnGap' is negative."),
			("indentation", -1,  "Parameter 'indentation' is negative.")
		):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = StructureStyle(**{name: value})

				self.assertEqual(message, str(context.exception))

	def test_Pattern(self) -> None:
		"""A pattern fills areas, but no texts."""
		pattern = HatchFill(RGBAColor(0, 0, 0))
		for name in ("textFill", "mutedFill"):
			with self.subTest(name=name):
				with self.assertRaises(TypeError) as context:
					_ = StructureStyle(**{name: pattern})

				self.assertEqual(f"Parameter '{name}' is a pattern.", str(context.exception))
				self.assertListEqual(
					["Got type 'pyTooling.Cartesian2D.Drawing.HatchFill'.", "Use 'Fill' for a text."],
					context.exception.__notes__
				)

		style = StructureStyle(headerFill=pattern, bodyFill=pattern)
		self.assertIs(pattern, style.HeaderFill)
		self.assertIs(pattern, style.BodyFill)


class DiagramStyles(Testcase):
	def test_Defaults(self) -> None:
		style = DiagramStyle()

		self.assertEqual(Font("sans-serif", 9, characterWidth=0.55), style.Font)
		self.assertEqual("sans-serif", style.TitleFont.Family)
		self.assertEqual(9, style.TitleFont.Size)
		self.assertTrue(style.TitleFont.Bold)
		self.assertAlmostEqual(0.605, style.TitleFont.CharacterWidth)
		self.assertEqual("sans-serif", style.SmallFont.Family)
		self.assertAlmostEqual(7.65, style.SmallFont.Size)
		self.assertEqual(0.55, style.SmallFont.CharacterWidth)
		self.assertEqual(Fill(CurrentColor()), style.TextFill)
		self.assertEqual(Fill(RGBAColor(118, 118, 118)), style.MutedFill)
		self.assertEqual(Stroke(1, CurrentColor()), style.AxisLine)
		self.assertEqual(Stroke(0.5, RGBAColor(128, 128, 128, 0.35)), style.GridLine)
		self.assertEqual(Fill(RGBAColor(128, 128, 128, 0.08)), style.StripeFill)
		self.assertAlmostEqual(5.4, style.Padding)
		self.assertAlmostEqual(11.7, style.Indentation)
		self.assertEqual(4, style.PrimaryTickLength)
		self.assertEqual(0, style.SecondaryTickLength)

	def test_Properties(self) -> None:
		font =      Font("serif", 14)
		titleFont = Font("serif", 20)
		smallFont = Font("serif", 8)
		blue =      Fill(RGBAColor(0, 0, 255))
		stroke =    Stroke(2, RGBAColor(0, 255, 0))
		style =     DiagramStyle(
			font, titleFont=titleFont, smallFont=smallFont, textFill=RED, mutedFill=blue, axisLine=stroke, gridLine=None,
			stripeFill=None, padding=0, indentation=2.5, primaryTickLength=8, secondaryTickLength=5
		)

		self.assertIs(font, style.Font)
		self.assertIs(titleFont, style.TitleFont)
		self.assertIs(smallFont, style.SmallFont)
		self.assertIs(RED, style.TextFill)
		self.assertIs(blue, style.MutedFill)
		self.assertIs(stroke, style.AxisLine)
		self.assertIsNone(style.GridLine)
		self.assertIsNone(style.StripeFill)
		self.assertEqual(0, style.Padding)
		self.assertEqual(2.5, style.Indentation)
		self.assertEqual(8, style.PrimaryTickLength)
		self.assertEqual(5, style.SecondaryTickLength)

	def test_None(self) -> None:
		for name in ("font", "textFill", "mutedFill", "primaryTickLength", "secondaryTickLength"):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = DiagramStyle(**{name: None})

				self.assertEqual(f"Parameter '{name}' is None.", str(context.exception))

	def test_Type(self) -> None:
		for name, typeName in (
			("font",                "'Font'"),
			("titleFont",           "'Font'"),
			("smallFont",           "'Font'"),
			("textFill",            "'Fill'"),
			("mutedFill",           "'Fill'"),
			("axisLine",            "'Stroke'"),
			("gridLine",            "'Stroke'"),
			("stripeFill",          "'Fill'"),
			("padding",             "'float' or 'int'"),
			("indentation",         "'float' or 'int'"),
			("primaryTickLength",   "'float' or 'int'"),
			("secondaryTickLength", "'float' or 'int'")
		):
			with self.subTest(name=name):
				with self.assertRaises(TypeError) as context:
					_ = DiagramStyle(**{name: "text"})

				self.assertEqual(f"Parameter '{name}' is not of type {typeName}.", str(context.exception))

	def test_Value(self) -> None:
		for name in ("padding", "indentation", "primaryTickLength", "secondaryTickLength"):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = DiagramStyle(**{name: -1})

				self.assertEqual(f"Parameter '{name}' is negative.", str(context.exception))

	def test_Pattern(self) -> None:
		"""A pattern fills areas, but no texts."""
		pattern = HatchFill(RGBAColor(0, 0, 0))
		for name in ("textFill", "mutedFill"):
			with self.subTest(name=name):
				with self.assertRaises(TypeError) as context:
					_ = DiagramStyle(**{name: pattern})

				self.assertEqual(f"Parameter '{name}' is a pattern.", str(context.exception))
				self.assertListEqual(
					["Got type 'pyTooling.Cartesian2D.Drawing.HatchFill'.", "Use 'Fill' for a text."],
					context.exception.__notes__
				)

		self.assertIs(pattern, DiagramStyle(stripeFill=pattern).StripeFill)
