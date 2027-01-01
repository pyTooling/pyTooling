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
Unit tests for :mod:`pyTooling.Cartesian2D.Drawing` - colors, strokes, fills, fonts, drawable shapes and texts.
"""
from copy                          import copy, deepcopy
from math                          import isclose

from pyTooling.Cartesian2D         import Angle, Point2D, Vector2D, Offset2D, Size2D, BoundingBox2D, Alignment2D, \
                                          SweepDirection, Line2D, Shapes, AlreadyOwnedError, ArcCorner, ChamferCorner, \
                                          LineSegment2D as GeometricLineSegment2D, \
                                          ArcSegment2D as GeometricArcSegment2D, \
                                          EllipticalArcSegment2D as GeometricEllipticalArcSegment2D, \
                                          QuadraticBezierSegment2D as GeometricQuadraticBezierSegment2D, \
                                          CubicBezierSegment2D as GeometricCubicBezierSegment2D
from pyTooling.Cartesian2D.Groups  import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing import TextAlignment, VerticalAnchor, LineStyle, Color, RGBAColor, CurrentColor, \
                                          Stroke, Fill, FontStyle, Font, StrokeMixin, StyleMixin, LineSegment2D, \
                                          ArcSegment2D, EllipticalArcSegment2D, QuadraticBezierSegment2D, \
                                          CubicBezierSegment2D, Polygon, Triangle, RightTriangle, IsoscelesTriangle, \
                                          EquilateralTriangle, Trapezium, Parallelogram, Rectangle, Square, Rhombus, \
                                          Kite, RegularPolygon, CorneredPolygon, Circle, Ellipse, CircularSector, \
                                          CircularSegment, Annulus, AnnularSector, EllipticalSector, \
                                          EllipticalSegment, Path, Polyline, Text
from pyTooling.Exceptions          import InvalidOperationError
from pyTooling.MetaClasses         import ExtendedType, AbstractClassError
from pyTooling.Testing             import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class GrayColor(Color):
	"""A color of another color system: a gray level from 0 to 255."""

	_level: int  #: Gray level, 0 to 255.

	def __init__(self, level: int) -> None:
		super().__init__()

		self._level = level

	def ToRGBA(self) -> RGBAColor:
		return RGBAColor(self._level, self._level, self._level)


class Colors(Testcase):
	def test_Color(self) -> None:
		with self.assertRaises(AbstractClassError) as context:
			_ = Color()

		self.assertEqual(
			"Class 'Color' is abstract. The following methods: 'ToRGBA' need to be overridden in a derived class.",
			str(context.exception)
		)

	def test_Color_Derived(self) -> None:
		color = GrayColor(128)

		self.assertIsInstance(color, Color)
		self.assertEqual(RGBAColor(128, 128, 128), color.ToRGBA())

	def test_RGBAColor(self) -> None:
		color = RGBAColor(255, 128, 0)

		self.assertEqual(255, color.Red)
		self.assertEqual(128, color.Green)
		self.assertEqual(0, color.Blue)
		self.assertEqual(1.0, color.Alpha)
		self.assertIsInstance(color, Color)

	def test_RGBAColor_ToRGBA(self) -> None:
		color = RGBAColor(255, 128, 0)

		self.assertIs(color, color.ToRGBA())

	def test_RGBAColor_Alpha(self) -> None:
		color = RGBAColor(0, 0, 0, 0.25)

		self.assertEqual(0.25, color.Alpha)

	def test_RGBAColor_Transparent(self) -> None:
		color = RGBAColor(0, 0, 0, 0)

		self.assertEqual(0, color.Alpha)

	def test_RGBAColor_RedNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = RGBAColor(None, 0, 0)

		self.assertEqual("Parameter 'red' is None.", str(context.exception))

	def test_RGBAColor_GreenFloat(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = RGBAColor(0, 0.5, 0)

		self.assertEqual("Parameter 'green' is not of type 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'float'."], context.exception.__notes__)

	def test_RGBAColor_BlueRange(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = RGBAColor(0, 0, 256)

		self.assertEqual("Parameter 'blue' is out of range 0..255.", str(context.exception))
		self.assertListEqual(["Got value '256'."], context.exception.__notes__)

	def test_RGBAColor_RedNegative(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = RGBAColor(-1, 0, 0)

		self.assertEqual("Parameter 'red' is out of range 0..255.", str(context.exception))
		self.assertListEqual(["Got value '-1'."], context.exception.__notes__)

	def test_RGBAColor_AlphaNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = RGBAColor(0, 0, 0, None)

		self.assertEqual("Parameter 'alpha' is None.", str(context.exception))

	def test_RGBAColor_AlphaStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = RGBAColor(0, 0, 0, "0.5")

		self.assertEqual("Parameter 'alpha' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_RGBAColor_AlphaRange(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = RGBAColor(0, 0, 0, 1.5)

		self.assertEqual("Parameter 'alpha' is out of range 0.0..1.0.", str(context.exception))
		self.assertListEqual(["Got value '1.5'."], context.exception.__notes__)

	def test_CurrentColor(self) -> None:
		color = CurrentColor()

		self.assertIsInstance(color, Color)
		self.assertIs(color, CurrentColor())

	def test_CurrentColor_ToRGBA(self) -> None:
		color = CurrentColor().ToRGBA()

		self.assertEqual(RGBAColor(0, 0, 0), color)

	def test_CurrentColor_Str(self) -> None:
		color = CurrentColor()

		self.assertEqual("currentColor", str(color))
		self.assertEqual("CurrentColor()", repr(color))

	def test_CurrentColor_Stroke(self) -> None:
		stroke = Stroke(1, CurrentColor())

		self.assertIs(CurrentColor(), stroke.Color)
		self.assertEqual(Stroke(1, CurrentColor()), stroke)


class ColorParsing(Testcase):
	def test_RGB(self) -> None:
		color = RGBAColor.Parse("#ff8000")

		self.assertEqual(RGBAColor(255, 128, 0), color)

	def test_RGB_UpperCase(self) -> None:
		color = RGBAColor.Parse("#FF8000")

		self.assertEqual(RGBAColor(255, 128, 0), color)

	def test_RGBA(self) -> None:
		color = RGBAColor.Parse("#ff800000")

		self.assertEqual(RGBAColor(255, 128, 0, 0.0), color)

	def test_RGBA_Opaque(self) -> None:
		color = RGBAColor.Parse("#ff8000ff")

		self.assertEqual(1.0, color.Alpha)

	def test_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = RGBAColor.Parse(None)

		self.assertEqual("Parameter 'value' is None.", str(context.exception))

	def test_int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = RGBAColor.Parse(0xff8000)

		self.assertEqual("Parameter 'value' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_NoHash(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = RGBAColor.Parse("ff8000a")

		self.assertEqual("Parameter 'value' is not of the form '#rrggbb' or '#rrggbbaa'.", str(context.exception))
		self.assertListEqual(["Got value 'ff8000a'."], context.exception.__notes__)

	def test_Short(self) -> None:
		"""The 3-digit form of CSS isn't supported."""
		with self.assertRaises(ValueError) as context:
			_ = RGBAColor.Parse("#f80")

		self.assertEqual("Parameter 'value' is not of the form '#rrggbb' or '#rrggbbaa'.", str(context.exception))
		self.assertListEqual(["Got value '#f80'."], context.exception.__notes__)

	def test_NotHexadecimal(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = RGBAColor.Parse("#ff800g")

		self.assertEqual("Parameter 'value' is not of the form '#rrggbb' or '#rrggbbaa'.", str(context.exception))
		self.assertListEqual(["Got value '#ff800g'."], context.exception.__notes__)

	def test_Underscore(self) -> None:
		"""Digit separators, which :func:`int` accepts, aren't hexadecimal digits."""
		with self.assertRaises(ValueError):
			_ = RGBAColor.Parse("#f_8000")

	def test_RoundTrip(self) -> None:
		for value in ("#000000", "#ffffff", "#1a2b3c", "#1a2b3c80", "#1a2b3c00"):
			with self.subTest(value=value):
				self.assertEqual(value, str(RGBAColor.Parse(value)))


class Strokes(Testcase):
	def test_Stroke(self) -> None:
		color =  RGBAColor(0, 0, 0)
		stroke = Stroke(1.5, color)

		self.assertEqual(1.5, stroke.Width)
		self.assertIs(color, stroke.Color)
		self.assertIs(LineStyle.Solid, stroke.LineStyle)

	def test_Stroke_Dashed(self) -> None:
		stroke = Stroke(1, RGBAColor(0, 0, 0), LineStyle.Dashed)

		self.assertIs(LineStyle.Dashed, stroke.LineStyle)

	def test_Stroke_GrayColor(self) -> None:
		color =  GrayColor(64)
		stroke = Stroke(1, color)

		self.assertIs(color, stroke.Color)

	def test_Stroke_WidthNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Stroke(None, RGBAColor(0, 0, 0))

		self.assertEqual("Parameter 'width' is None.", str(context.exception))

	def test_Stroke_WidthStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Stroke("1", RGBAColor(0, 0, 0))

		self.assertEqual("Parameter 'width' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Stroke_WidthZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Stroke(0, RGBAColor(0, 0, 0))

		self.assertEqual("Parameter 'width' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '0'."], context.exception.__notes__)

	def test_Stroke_ColorNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Stroke(1, None)

		self.assertEqual("Parameter 'color' is None.", str(context.exception))

	def test_Stroke_ColorStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Stroke(1, "#000000")

		self.assertEqual("Parameter 'color' is not of type 'Color'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Stroke_LineStyleNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Stroke(1, RGBAColor(0, 0, 0), None)

		self.assertEqual("Parameter 'lineStyle' is None.", str(context.exception))

	def test_Stroke_LineStyleInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Stroke(1, RGBAColor(0, 0, 0), 1)

		self.assertEqual("Parameter 'lineStyle' is not of type 'LineStyle'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Fill(self) -> None:
		color = RGBAColor(0, 0, 255)
		fill =  Fill(color)

		self.assertIs(color, fill.Color)

	def test_Fill_GrayColor(self) -> None:
		color = GrayColor(64)
		fill =  Fill(color)

		self.assertIs(color, fill.Color)

	def test_Fill_ColorNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Fill(None)

		self.assertEqual("Parameter 'color' is None.", str(context.exception))

	def test_Fill_ColorTuple(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Fill((0, 0, 255))

		self.assertEqual("Parameter 'color' is not of type 'Color'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)


class Fonts(Testcase):
	def test_Font(self) -> None:
		font = Font("monospace", 10)

		self.assertEqual("monospace", font.Family)
		self.assertEqual(10, font.Size)
		self.assertFalse(font.Bold)
		self.assertFalse(font.SmallCaps)
		self.assertIs(FontStyle.Upright, font.FontStyle)

	def test_Font_Style(self) -> None:
		font = Font("DejaVu Sans", 8.5, bold=True, smallCaps=True, fontStyle=FontStyle.Italic)

		self.assertEqual(8.5, font.Size)
		self.assertTrue(font.Bold)
		self.assertTrue(font.SmallCaps)
		self.assertIs(FontStyle.Italic, font.FontStyle)

	def test_Font_Slanted(self) -> None:
		font = Font("serif", 10, fontStyle=FontStyle.Slanted)

		self.assertIs(FontStyle.Slanted, font.FontStyle)

	def test_Font_CharacterWidth(self) -> None:
		font = Font("sans-serif", 10, characterWidth=0.5)

		self.assertEqual(0.5, font.CharacterWidth)
		self.assertEqual(0.6, Font("monospace", 10).CharacterWidth)

	def test_Font_Monospaced(self) -> None:
		font = Font("monospace", 10, isMonospaced=True)

		self.assertTrue(font.IsMonospaced)
		self.assertFalse(Font("monospace", 10).IsMonospaced)
		self.assertTrue(font == Font("monospace", 10, isMonospaced=True))
		self.assertTrue(font != Font("monospace", 10))
		self.assertFalse(font == Font("monospace", 10))
		self.assertEqual(hash(font), hash(Font("monospace", 10, isMonospaced=True)))
		self.assertIn("isMonospaced=True", repr(font))

	def test_Font_MonospacedNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Font("monospace", 10, isMonospaced=None)

		self.assertEqual("Parameter 'isMonospaced' is None.", str(context.exception))

	def test_Font_MonospacedInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Font("monospace", 10, isMonospaced=1)

		self.assertEqual("Parameter 'isMonospaced' is not of type 'bool'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Font_CharacterWidthNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Font("serif", 10, characterWidth=None)

		self.assertEqual("Parameter 'characterWidth' is None.", str(context.exception))

	def test_Font_CharacterWidthStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Font("serif", 10, characterWidth="0.5")

		self.assertEqual("Parameter 'characterWidth' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Font_CharacterWidthZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Font("serif", 10, characterWidth=0)

		self.assertEqual("Parameter 'characterWidth' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '0'."], context.exception.__notes__)

	def test_Font_FamilyNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Font(None, 10)

		self.assertEqual("Parameter 'family' is None.", str(context.exception))

	def test_Font_FamilyInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Font(1, 10)

		self.assertEqual("Parameter 'family' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Font_FamilyEmpty(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Font("", 10)

		self.assertEqual("Parameter 'family' is empty.", str(context.exception))

	def test_Font_SizeNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Font("serif", None)

		self.assertEqual("Parameter 'size' is None.", str(context.exception))

	def test_Font_SizeStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Font("serif", "10pt")

		self.assertEqual("Parameter 'size' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Font_SizeNegative(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Font("serif", -1)

		self.assertEqual("Parameter 'size' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '-1'."], context.exception.__notes__)

	def test_Font_BoldNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Font("serif", 10, bold=None)

		self.assertEqual("Parameter 'bold' is None.", str(context.exception))

	def test_Font_SmallCapsNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Font("serif", 10, smallCaps=None)

		self.assertEqual("Parameter 'smallCaps' is None.", str(context.exception))

	def test_Font_SmallCapsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Font("serif", 10, smallCaps=1)

		self.assertEqual("Parameter 'smallCaps' is not of type 'bool'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Font_FontStyleNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Font("serif", 10, fontStyle=None)

		self.assertEqual("Parameter 'fontStyle' is None.", str(context.exception))

	def test_Font_FontStyleBool(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Font("serif", 10, fontStyle=True)

		self.assertEqual("Parameter 'fontStyle' is not of type 'FontStyle'.", str(context.exception))
		self.assertListEqual(["Got type 'bool'."], context.exception.__notes__)


class Comparison(Testcase):
	def test_RGBAColor(self) -> None:
		self.assertTrue(RGBAColor(1, 2, 3) == RGBAColor(1, 2, 3, 1.0))
		self.assertFalse(RGBAColor(1, 2, 3) == RGBAColor(1, 2, 3, 0.5))
		self.assertTrue(RGBAColor(1, 2, 3) != RGBAColor(1, 2, 4))
		self.assertFalse(RGBAColor(1, 2, 3) != RGBAColor(1, 2, 3))

	def test_RGBAColor_Hash(self) -> None:
		self.assertEqual(1, len({RGBAColor(1, 2, 3), RGBAColor(1, 2, 3), RGBAColor.Parse("#010203")}))

	def test_RGBAColor_EqualStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = RGBAColor(0, 0, 0) == "#000000"

		self.assertEqual("Second operand is not supported by == operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'str'.", "Supported types for second operand: Color"],
			context.exception.__notes__
		)

	def test_RGBAColor_UnequalStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = RGBAColor(0, 0, 0) != "#000000"

		self.assertEqual("Second operand is not supported by != operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'str'.", "Supported types for second operand: Color"],
			context.exception.__notes__
		)

	def test_RGBAColor_GrayColor(self) -> None:
		"""Colors of different color systems are different colors."""
		self.assertFalse(RGBAColor(64, 64, 64) == GrayColor(64))
		self.assertTrue(RGBAColor(64, 64, 64) != GrayColor(64))

	def test_RGBAColor_CurrentColor(self) -> None:
		black =   RGBAColor(0, 0, 0)
		current = CurrentColor()

		self.assertFalse(black == current)
		self.assertTrue(black != current)
		self.assertFalse(current == black)
		self.assertTrue(current != black)
		self.assertTrue(current == CurrentColor())

	def test_Stroke(self) -> None:
		self.assertTrue(Stroke(1, RGBAColor(0, 0, 0)) == Stroke(1.0, RGBAColor(0, 0, 0), LineStyle.Solid))
		self.assertFalse(Stroke(1, RGBAColor(0, 0, 0)) == Stroke(1, RGBAColor(0, 0, 0), LineStyle.Dotted))
		self.assertTrue(Stroke(1, RGBAColor(0, 0, 0)) != Stroke(2, RGBAColor(0, 0, 0)))
		self.assertTrue(Stroke(1, RGBAColor(0, 0, 0)) != Stroke(1, RGBAColor(0, 0, 1)))
		self.assertFalse(Stroke(1, RGBAColor(0, 0, 0)) != Stroke(1, RGBAColor(0, 0, 0)))

	def test_Stroke_CurrentColor(self) -> None:
		self.assertFalse(Stroke(1, RGBAColor(0, 0, 0)) == Stroke(1, CurrentColor()))
		self.assertTrue(Stroke(1, RGBAColor(0, 0, 0)) != Stroke(1, CurrentColor()))
		self.assertTrue(Stroke(1, CurrentColor()) == Stroke(1, CurrentColor()))

	def test_Stroke_Hash(self) -> None:
		self.assertEqual(1, len({Stroke(1, RGBAColor(0, 0, 0)), Stroke(1, RGBAColor(0, 0, 0))}))

	def test_Stroke_EqualFill(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Stroke(1, RGBAColor(0, 0, 0)) == Fill(RGBAColor(0, 0, 0))

		self.assertEqual("Second operand is not supported by == operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'pyTooling.Cartesian2D.Drawing.Fill'.", "Supported types for second operand: Stroke"],
			context.exception.__notes__
		)

	def test_Stroke_UnequalNone(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Stroke(1, RGBAColor(0, 0, 0)) != None

		self.assertEqual("Second operand is not supported by != operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'NoneType'.", "Supported types for second operand: Stroke"],
			context.exception.__notes__
		)

	def test_Fill_CurrentColor(self) -> None:
		self.assertFalse(Fill(RGBAColor(0, 0, 0)) == Fill(CurrentColor()))
		self.assertTrue(Fill(RGBAColor(0, 0, 0)) != Fill(CurrentColor()))

	def test_Fill(self) -> None:
		self.assertTrue(Fill(RGBAColor(0, 0, 255)) == Fill(RGBAColor(0, 0, 255)))
		self.assertFalse(Fill(RGBAColor(0, 0, 255)) == Fill(RGBAColor(0, 0, 254)))
		self.assertTrue(Fill(RGBAColor(0, 0, 255)) != Fill(RGBAColor(0, 0, 255, 0.5)))
		self.assertFalse(Fill(RGBAColor(0, 0, 255)) != Fill(RGBAColor(0, 0, 255)))

	def test_Fill_Hash(self) -> None:
		self.assertEqual(1, len({Fill(RGBAColor(0, 0, 255)), Fill(RGBAColor(0, 0, 255))}))

	def test_Fill_EqualRGBAColor(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Fill(RGBAColor(0, 0, 255)) == RGBAColor(0, 0, 255)

		self.assertEqual("Second operand is not supported by == operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'pyTooling.Cartesian2D.Drawing.RGBAColor'.", "Supported types for second operand: Fill"],
			context.exception.__notes__
		)

	def test_Fill_UnequalRGBAColor(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Fill(RGBAColor(0, 0, 255)) != RGBAColor(0, 0, 255)

		self.assertEqual("Second operand is not supported by != operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'pyTooling.Cartesian2D.Drawing.RGBAColor'.", "Supported types for second operand: Fill"],
			context.exception.__notes__
		)

	def test_Font(self) -> None:
		self.assertTrue(Font("serif", 10) == Font("serif", 10.0, bold=False))
		self.assertFalse(Font("serif", 10) == Font("serif", 10, fontStyle=FontStyle.Italic))
		self.assertFalse(Font("serif", 10) == Font("serif", 10, smallCaps=True))
		self.assertTrue(Font("serif", 10, fontStyle=FontStyle.Italic) != Font("serif", 10, fontStyle=FontStyle.Slanted))
		self.assertTrue(Font("serif", 10) != Font("serif", 10, smallCaps=True))
		self.assertTrue(Font("serif", 10) != Font("serif", 10, characterWidth=0.5))
		self.assertFalse(Font("serif", 10) == Font("serif", 10, characterWidth=0.5))
		self.assertTrue(Font("serif", 10) != Font("sans-serif", 10))
		self.assertTrue(Font("serif", 10) != Font("serif", 10, bold=True))
		self.assertFalse(Font("serif", 10) != Font("serif", 10))

	def test_Font_Hash(self) -> None:
		self.assertEqual(1, len({Font("serif", 10), Font("serif", 10)}))

	def test_Font_EqualStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Font("serif", 10) == "serif"

		self.assertEqual("Second operand is not supported by == operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'str'.", "Supported types for second operand: Font"],
			context.exception.__notes__
		)

	def test_Font_UnequalStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Font("serif", 10) != "serif"

		self.assertEqual("Second operand is not supported by != operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'str'.", "Supported types for second operand: Font"],
			context.exception.__notes__
		)


class DecoratedBoundingBoxes(Testcase):
	"""A stroke is drawn centered on the line, so half its width is outside of the geometry."""

	def _Rectangle(self, **kwargs) -> Rectangle:
		return Rectangle(Point2D(0, 0), Point2D(0, 20), Point2D(40, 20), Point2D(40, 0), **kwargs)

	def test_WithoutStroke(self) -> None:
		rectangle = self._Rectangle(fill=Fill(RGBAColor(0, 0, 0)))

		self.assertTupleEqual((0, 0, 40, 20), rectangle.DecoratedBoundingBox.ToTuple())

	def test_Shape(self) -> None:
		rectangle = self._Rectangle(stroke=Stroke(3, RGBAColor(0, 0, 0)))

		self.assertTupleEqual((0, 0, 40, 20), rectangle.BoundingBox.ToTuple())
		self.assertTupleEqual((-1.5, -1.5, 41.5, 21.5), rectangle.DecoratedBoundingBox.ToTuple())

	def test_Segment(self) -> None:
		segment = LineSegment2D(Point2D(0, 0), Point2D(10, 0), stroke=Stroke(2, RGBAColor(0, 0, 0)))

		self.assertTupleEqual((0, 0, 10, 0), segment.BoundingBox.ToTuple())
		self.assertTupleEqual((-1, -1, 11, 1), segment.DecoratedBoundingBox.ToTuple())

	def test_StrokeAssigned(self) -> None:
		rectangle = self._Rectangle()

		rectangle.Stroke = Stroke(4, RGBAColor(0, 0, 0))
		self.assertTupleEqual((-2, -2, 42, 22), rectangle.DecoratedBoundingBox.ToTuple())

		rectangle.Stroke = None
		self.assertTupleEqual((0, 0, 40, 20), rectangle.DecoratedBoundingBox.ToTuple())

	def test_Copy(self) -> None:
		rectangle = self._Rectangle(stroke=Stroke(4, RGBAColor(0, 0, 0)))

		for duplicate in (rectangle.Copy(), copy(rectangle), deepcopy(rectangle)):
			self.assertTupleEqual((-2, -2, 42, 22), duplicate.DecoratedBoundingBox.ToTuple())

	def test_FromPoints(self) -> None:
		circle = Circle.FromPoints((Point2D(-5, 0), Point2D(0, 5), Point2D(5, 0)), stroke=Stroke(2, RGBAColor(0, 0, 0)))

		for expected, value in zip((-6, -6, 6, 6), circle.DecoratedBoundingBox.ToTuple()):
			self.assertAlmostEqual(expected, value)

	def test_LabelInside(self) -> None:
		"""A label inside of the stroke's outer border doesn't enlarge the box."""
		rectangle = self._Rectangle(stroke=Stroke(4, RGBAColor(0, 0, 0)))
		_ =         Shapes.AreaLabel("name", Text(Point2D(0, 0), "ab"), parent=rectangle)

		self.assertTupleEqual((-2, -2, 42, 22), rectangle.DecoratedBoundingBox.ToTuple())

	def test_PortMarker(self) -> None:
		"""A marker is an element of its own: its stroke is included."""
		marker =    Circle(Point2D(0, 0), 2, stroke=Stroke(2, RGBAColor(0, 0, 0)))
		rectangle = self._Rectangle(ports=(Shapes.Port("east", Offset2D(40, 10), marker=marker), ))

		self.assertTupleEqual((0, 0, 43, 20), rectangle.DecoratedBoundingBox.ToTuple())

	def test_Group(self) -> None:
		group = Group2D(Offset2D(100, 50), (self._Rectangle(stroke=Stroke(2, RGBAColor(0, 0, 0))), ))

		self.assertTupleEqual((99, 49, 141, 71), group.DecoratedBoundingBox.ToTuple())
		self.assertTupleEqual((99, 49, 141, 71), group.Children[0].AbsoluteDecoratedBoundingBox.ToTuple())

	def test_Group_Rotated(self) -> None:
		group = Group2D(children=(self._Rectangle(stroke=Stroke(2, RGBAColor(0, 0, 0))), ), rotation=90)

		for expected, value in zip((-21, -1, 1, 41), group.DecoratedBoundingBox.ToTuple()):
			self.assertAlmostEqual(expected, value)


class Immutability(Testcase):
	def test_RGBAColor(self) -> None:
		with self.assertRaises(AttributeError):
			RGBAColor(0, 0, 0).Red = 1

	def test_Stroke(self) -> None:
		with self.assertRaises(AttributeError):
			Stroke(1, RGBAColor(0, 0, 0)).Width = 2

	def test_Fill(self) -> None:
		with self.assertRaises(AttributeError):
			Fill(RGBAColor(0, 0, 0)).Color = RGBAColor(1, 1, 1)

	def test_Font(self) -> None:
		with self.assertRaises(AttributeError):
			Font("serif", 10).Size = 12


class Representation(Testcase):
	def test_RGBAColor_repr(self) -> None:
		self.assertEqual("RGBAColor(255, 128, 0, 1.0)", repr(RGBAColor(255, 128, 0)))

	def test_RGBAColor_str(self) -> None:
		self.assertEqual("#ff8000", str(RGBAColor(255, 128, 0)))

	def test_RGBAColor_str_Alpha(self) -> None:
		self.assertEqual("#ff800080", str(RGBAColor(255, 128, 0, 0.5)))

	def test_RGBAColor_ToHex(self) -> None:
		self.assertEqual("#ff8000", RGBAColor(255, 128, 0).ToHex())

	def test_RGBAColor_ToHex_Alpha(self) -> None:
		self.assertEqual("#ff800080", RGBAColor(255, 128, 0, 0.5).ToHex())

	def test_Stroke_repr(self) -> None:
		stroke = Stroke(2, RGBAColor(0, 0, 0), LineStyle.Dashed)

		self.assertEqual("Stroke(2, RGBAColor(0, 0, 0, 1.0), LineStyle.Dashed)", repr(stroke))

	def test_Fill_repr(self) -> None:
		self.assertEqual("Fill(RGBAColor(0, 0, 255, 0.5))", repr(Fill(RGBAColor(0, 0, 255, 0.5))))

	def test_Font_repr(self) -> None:
		self.assertEqual(
			"Font('monospace', 10, bold=True, smallCaps=False, fontStyle=FontStyle.Upright, characterWidth=0.6, "
			"isMonospaced=False)",
			repr(Font("monospace", 10, bold=True))
		)


STROKE = Stroke(1, RGBAColor(0, 0, 0))
"""A black outline, shared by the tests."""

FILL = Fill(RGBAColor(255, 128, 0))
"""An orange area, shared by the tests."""

TRIANGLE = (
	GeometricLineSegment2D(Point2D(0, 0), Point2D(4, 0)),
	GeometricLineSegment2D(Point2D(4, 0), Point2D(2, 3)),
	GeometricLineSegment2D(Point2D(2, 3), Point2D(0, 0))
)
"""The edges of a triangle, shared by the tests: a path copies its segments."""


def _Box() -> tuple[Point2D, Point2D, Point2D, Point2D]:
	return Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2)


class Drawables(Testcase):
	def test_LineSegment(self) -> None:
		line = LineSegment2D(Point2D(1, 2), Point2D(4, 6), stroke=STROKE)

		self.assertIsInstance(line, GeometricLineSegment2D)
		self.assertIsInstance(line, StrokeMixin)
		self.assertNotIsInstance(line, StyleMixin)
		self.assertIs(STROKE, line.Stroke)
		self.assertEqual(5.0, line.Length)

	def test_LineSegment_Default(self) -> None:
		line = LineSegment2D(Point2D(1, 2), Point2D(4, 6))

		self.assertIsNone(line.Stroke)

	def test_Polygon(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), stroke=STROKE, fill=FILL)

		self.assertIsInstance(polygon, Shapes.Polygon)
		self.assertIsInstance(polygon, StyleMixin)
		self.assertIs(STROKE, polygon.Stroke)
		self.assertIs(FILL, polygon.Fill)
		self.assertEqual(3, len(polygon.Segments))

	def test_Polygon_Default(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		self.assertIsNone(polygon.Stroke)
		self.assertIsNone(polygon.Fill)

	def test_Triangle(self) -> None:
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(2, 3), stroke=STROKE, fill=FILL)

		self.assertIsInstance(triangle, Shapes.Triangle)
		self.assertIsInstance(triangle, StyleMixin)
		self.assertIs(STROKE, triangle.Stroke)
		self.assertIs(FILL, triangle.Fill)

	def test_RightTriangle(self) -> None:
		triangle = RightTriangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3), stroke=STROKE)

		self.assertIsInstance(triangle, Shapes.RightTriangle)
		self.assertIs(STROKE, triangle.Stroke)
		self.assertIsNone(triangle.Fill)

	def test_IsoscelesTriangle(self) -> None:
		triangle = IsoscelesTriangle(Point2D(0, 0), Point2D(4, 0), Point2D(2, 3), fill=FILL)

		self.assertIsInstance(triangle, Shapes.IsoscelesTriangle)
		self.assertIs(FILL, triangle.Fill)

	def test_IsoscelesTriangle_Scalene(self) -> None:
		"""The geometry is checked as for a geometric isosceles triangle."""
		with self.assertRaises(ValueError):
			_ = IsoscelesTriangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3), stroke=STROKE)

	def test_EquilateralTriangle(self) -> None:
		triangle = EquilateralTriangle(Point2D(0.0, 0.0), Point2D(2.0, 0.0), Point2D(1.0, 3 ** 0.5), stroke=STROKE)

		self.assertIsInstance(triangle, Shapes.EquilateralTriangle)
		self.assertNotIsInstance(triangle, IsoscelesTriangle)
		self.assertIs(STROKE, triangle.Stroke)

	def test_Trapezium(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3), stroke=STROKE, fill=FILL)

		self.assertIsInstance(trapezium, Shapes.Trapezium)
		self.assertIs(STROKE, trapezium.Stroke)
		self.assertIs(FILL, trapezium.Fill)

	def test_Rectangle(self) -> None:
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2), stroke=STROKE, fill=FILL)

		self.assertIsInstance(rectangle, Shapes.Rectangle)
		self.assertIs(STROKE, rectangle.Stroke)
		self.assertIs(FILL, rectangle.Fill)

	def test_Rectangle_Parallelogram(self) -> None:
		"""The geometry is checked as for a geometric rectangle."""
		with self.assertRaises(ValueError):
			_ = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(5, 2), Point2D(1, 2), stroke=STROKE)

	def test_Square(self) -> None:
		square = Square(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2), stroke=STROKE, fill=FILL)

		self.assertIsInstance(square, Shapes.Square)
		self.assertNotIsInstance(square, Rectangle)
		self.assertIs(STROKE, square.Stroke)
		self.assertIs(FILL, square.Fill)

	def test_Square_Rectangle(self) -> None:
		with self.assertRaises(ValueError):
			_ = Square(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2))

	def test_Parallelogram(self) -> None:
		parallelogram = Parallelogram(Point2D(0, 0), Point2D(4, 0), Point2D(5, 2), Point2D(1, 2), stroke=STROKE, fill=FILL)

		self.assertIsInstance(parallelogram, Shapes.Parallelogram)
		self.assertNotIsInstance(parallelogram, Trapezium)
		self.assertIs(STROKE, parallelogram.Stroke)
		self.assertIs(FILL, parallelogram.Fill)

	def test_Rhombus(self) -> None:
		rhombus = Rhombus(Point2D(0, 0), Point2D(2, 1), Point2D(3, 3), Point2D(1, 2), stroke=STROKE, fill=FILL)

		self.assertIsInstance(rhombus, Shapes.Rhombus)
		self.assertIs(STROKE, rhombus.Stroke)
		self.assertIs(FILL, rhombus.Fill)

	def test_Rhombus_Parallelogram(self) -> None:
		"""The geometry is checked as for a geometric rhombus."""
		with self.assertRaises(ValueError):
			_ = Rhombus(Point2D(0, 0), Point2D(4, 0), Point2D(5, 2), Point2D(1, 2), stroke=STROKE)

	def test_Kite(self) -> None:
		kite = Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3), stroke=STROKE, fill=FILL)

		self.assertIsInstance(kite, Shapes.Kite)
		self.assertIs(STROKE, kite.Stroke)
		self.assertIs(FILL, kite.Fill)
		self.assertTupleEqual(((0, 0), (0, 5)), kite.SymmetryAxis.ToTuple())

	def test_Kite_Parallelogram(self) -> None:
		"""The geometry is checked as for a geometric kite."""
		with self.assertRaises(ValueError):
			_ = Kite(Point2D(0, 0), Point2D(4, 0), Point2D(5, 2), Point2D(1, 2), stroke=STROKE)

	def test_CorneredPolygon(self) -> None:
		polygon = CorneredPolygon(_Box(), {1: ChamferCorner(1)}, stroke=STROKE, fill=FILL)

		self.assertIsInstance(polygon, Shapes.CorneredPolygon)
		self.assertNotIsInstance(polygon, Polygon)
		self.assertDictEqual({1: ChamferCorner(1)}, polygon.Corners)
		self.assertIs(STROKE, polygon.Stroke)
		self.assertIs(FILL, polygon.Fill)
		self.assertAlmostEqual(7.5, polygon.Area)

	def test_CorneredPolygon_Corners(self) -> None:
		"""The corner forms are checked as for a geometric cornered polygon."""
		with self.assertRaises(ValueError) as context:
			_ = CorneredPolygon(_Box(), {4: ChamferCorner(1)}, stroke=STROKE)

		self.assertEqual("A key of parameter 'corners' is out of range 0..3.", str(context.exception))
		self.assertListEqual(["Got value '4'."], context.exception.__notes__)

	def test_RegularPolygon(self) -> None:
		polygon = RegularPolygon((Point2D(1, 0), Point2D(0, 1), Point2D(-1, 0), Point2D(0, -1)), stroke=STROKE, fill=FILL)

		self.assertIsInstance(polygon, Shapes.RegularPolygon)
		self.assertNotIsInstance(polygon, Polygon)
		self.assertIs(STROKE, polygon.Stroke)
		self.assertIs(FILL, polygon.Fill)

	def test_RegularPolygon_copyPoints(self) -> None:
		points =  (Point2D(1, 0), Point2D(0, 1), Point2D(-1, 0), Point2D(0, -1))
		polygon = RegularPolygon(points, copyPoints=False, fill=FILL)

		for given, corner in zip(points, polygon.Points):
			self.assertIs(given, corner)
			self.assertIs(polygon, given.Parent)

	def test_RegularPolygon_FromCenter(self) -> None:
		"""The classmethod creates a drawable regular polygon without styles by default."""
		polygon = RegularPolygon.FromCenter(Point2D(0, 0), 6, 2)

		self.assertIs(RegularPolygon, type(polygon))
		self.assertIsNone(polygon.Stroke)
		self.assertIsNone(polygon.Fill)

	def test_RegularPolygon_FromCenter_Styles(self) -> None:
		group =    Group2D()
		rotation = Angle(degrees=90)
		polygon =  RegularPolygon.FromCenter(Point2D(0, 0), 4, 1, rotation, stroke=STROKE, fill=FILL, parent=group)

		self.assertIs(RegularPolygon, type(polygon))
		self.assertIs(STROKE, polygon.Stroke)
		self.assertIs(FILL, polygon.Fill)
		self.assertIs(group, polygon.Parent)
		self.assertTupleEqual(((0, 1), (-1, 0), (0, -1), (1, 0)), tuple(point.ToTuple() for point in polygon.Points))

	def test_RegularPolygon_FromCenter_CircumradiusZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = RegularPolygon.FromCenter(Point2D(0, 0), 4, 0, stroke=STROKE)

		self.assertEqual("Parameter 'circumradius' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '0'."], context.exception.__notes__)

	def test_RegularPolygon_Rhombus(self) -> None:
		"""The geometry is checked as for a geometric regular polygon."""
		with self.assertRaises(ValueError):
			_ = RegularPolygon((Point2D(0, 0), Point2D(2, 1), Point2D(3, 3), Point2D(1, 2)), stroke=STROKE)

	def test_Circle(self) -> None:
		circle = Circle(Point2D(1, 2), 3, stroke=STROKE, fill=FILL)

		self.assertIsInstance(circle, Shapes.Circle)
		self.assertIs(STROKE, circle.Stroke)
		self.assertIs(FILL, circle.Fill)
		self.assertEqual(6, circle.Diameter)

	def test_Circle_copyPoints(self) -> None:
		center = Point2D(1, 2)
		circle = Circle(center, 3, copyPoints=False, fill=FILL)

		self.assertIs(center, circle.Center)
		self.assertIs(circle, center.Parent)

	def test_Circle_Move(self) -> None:
		"""A drawable shape moves like its geometry and keeps its styles."""
		circle = Circle(Point2D(1, 2), 3, stroke=STROKE)

		circle.Move(Offset2D(1, 1))

		self.assertTupleEqual((2, 3), circle.Center.ToTuple())
		self.assertIs(STROKE, circle.Stroke)

	def test_Circle_FromPoints(self) -> None:
		"""The classmethod creates a drawable circle without styles by default."""
		circle = Circle.FromPoints((Point2D(0, 0), Point2D(2, 0), Point2D(1, 1)))

		self.assertIs(Circle, type(circle))
		self.assertIsNone(circle.Stroke)
		self.assertIsNone(circle.Fill)

	def test_Circle_FromPoints_Styles(self) -> None:
		group =  Group2D()
		circle = Circle.FromPoints((Point2D(0, 0), Point2D(2, 0), Point2D(1, 1)), stroke=STROKE, fill=FILL, parent=group)

		self.assertIs(Circle, type(circle))
		self.assertIs(STROKE, circle.Stroke)
		self.assertIs(FILL, circle.Fill)
		self.assertIs(group, circle.Parent)
		self.assertTupleEqual((1.0, 0.0), circle.Center.ToTuple())
		self.assertEqual(1.0, circle.Radius)

	def test_Circle_FromPoints_Collinear(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle.FromPoints((Point2D(0, 0), Point2D(1, 1), Point2D(3, 3)), stroke=STROKE)

		self.assertEqual("The first three points of parameter 'points' are on one line.", str(context.exception))
		self.assertListEqual(["Got points (0, 0), (1, 1) and (3, 3)."], context.exception.__notes__)

	def test_Circle_FromChord(self) -> None:
		"""The classmethod creates a drawable circle without styles by default."""
		circle = Circle.FromChord(Point2D(0, 0), Point2D(4, 0), 1)

		self.assertIs(Circle, type(circle))
		self.assertIsNone(circle.Stroke)
		self.assertIsNone(circle.Fill)

	def test_Circle_FromChord_Styles(self) -> None:
		group =  Group2D()
		circle = Circle.FromChord(Point2D(0, 0), Point2D(4, 0), 1, stroke=STROKE, fill=FILL, parent=group)

		self.assertIs(Circle, type(circle))
		self.assertIs(STROKE, circle.Stroke)
		self.assertIs(FILL, circle.Fill)
		self.assertIs(group, circle.Parent)
		self.assertTupleEqual((2.0, -1.5), circle.Center.ToTuple())
		self.assertEqual(2.5, circle.Radius)

	def test_Circle_FromChord_ChordPositionRange(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Circle.FromChord(Point2D(0, 0), Point2D(4, 0), 1, 1.5, stroke=STROKE)

		self.assertEqual("Parameter 'chordPosition' is out of range 0..1.", str(context.exception))
		self.assertListEqual(["Got value '1.5'."], context.exception.__notes__)

	def test_Ellipse(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2, stroke=STROKE, fill=FILL)

		self.assertIsInstance(ellipse, Shapes.Ellipse)
		self.assertIsInstance(ellipse, StyleMixin)
		self.assertIs(STROKE, ellipse.Stroke)
		self.assertIs(FILL, ellipse.Fill)
		self.assertEqual(BoundingBox2D(-2, 0, 4, 4), ellipse.BoundingBox)

	def test_Ellipse_Direction(self) -> None:
		"""A drawable ellipse takes the direction of its first axis."""
		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(0, 2), stroke=STROKE)

		self.assertTupleEqual((0.0, 1.0), ellipse.AxisDirection.ToTuple())
		self.assertIs(STROKE, ellipse.Stroke)
		self.assertEqual(BoundingBox2D(-1, -1, 3, 5), ellipse.BoundingBox)

	def test_Ellipse_DirectionVector(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=Vector2D(0, 2), stroke=STROKE)

		self.assertIs(Vector2D, type(ellipse.AxisDirection))
		self.assertTupleEqual((0.0, 1.0), ellipse.AxisDirection.ToTuple())

	def test_Ellipse_DirectionZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(0, 0), fill=FILL)

		self.assertEqual("Parameter 'direction' is a zero vector.", str(context.exception))
		self.assertListEqual(
			["Got vector (0, 0).", "An ellipse needs a direction of its first axis."],
			context.exception.__notes__
		)

	def test_Ellipse_copyPoints(self) -> None:
		center =  Point2D(1, 2)
		ellipse = Ellipse(center, 3, 2, copyPoints=False, fill=FILL)

		self.assertIs(center, ellipse.Center)
		self.assertIs(ellipse, center.Parent)

	def test_Path(self) -> None:
		path = Path(TRIANGLE, closed=True, stroke=STROKE, fill=FILL)

		self.assertIsInstance(path, Shapes.Path)
		self.assertIsInstance(path, StyleMixin)
		self.assertIs(STROKE, path.Stroke)
		self.assertIs(FILL, path.Fill)
		self.assertEqual(3, len(path.Segments))
		self.assertTrue(path.IsClosed)

	def test_Path_Open(self) -> None:
		path = Path(TRIANGLE[:2], stroke=STROKE)

		self.assertIs(STROKE, path.Stroke)
		self.assertIsNone(path.Fill)
		self.assertFalse(path.IsClosed)

	def test_Polyline(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), closed=True, stroke=STROKE, fill=FILL)

		self.assertIsInstance(polyline, Shapes.Polyline)
		self.assertNotIsInstance(polyline, Path)
		self.assertIsInstance(polyline, StyleMixin)
		self.assertIs(STROKE, polyline.Stroke)
		self.assertIs(FILL, polyline.Fill)
		self.assertEqual(3, len(polyline.Segments))

	def test_Polyline_Open(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0)), stroke=STROKE)

		self.assertIs(STROKE, polyline.Stroke)
		self.assertIsNone(polyline.Fill)
		self.assertEqual(1, len(polyline.Segments))

	def test_Polyline_copyPoints(self) -> None:
		points =   (Point2D(0, 0), Point2D(4, 0))
		polyline = Polyline(points, copyPoints=False, stroke=STROKE)

		self.assertTupleEqual(points, polyline.Points)
		for point in points:
			self.assertIs(polyline, point.Parent)

	def test_ArcSegment(self) -> None:
		arc = ArcSegment2D(
			Point2D(0, 0), Point2D(4, 0),
			center=Point2D(2, 0),
			direction=SweepDirection.Clockwise,
			stroke=STROKE
		)

		self.assertIsInstance(arc, GeometricArcSegment2D)
		self.assertIsInstance(arc, StrokeMixin)
		self.assertNotIsInstance(arc, StyleMixin)
		self.assertIs(STROKE, arc.Stroke)
		self.assertTrue(isclose(2, arc.Radius))

	def test_ArcSegment_Default(self) -> None:
		arc = ArcSegment2D(Point2D(0, 0), Point2D(4, 0), height=1)

		self.assertIsNone(arc.Stroke)
		self.assertTrue(isclose(1, arc.Height))

	def test_EllipticalArcSegment(self) -> None:
		arc = EllipticalArcSegment2D(
			Point2D(0, 4),
			Point2D(2, 0),
			Point2D(0, 0),
			4,
			2,
			axisDirection=Vector2D(0, 1),
			direction=SweepDirection.Clockwise,
			stroke=STROKE
		)

		self.assertIsInstance(arc, GeometricEllipticalArcSegment2D)
		self.assertIsInstance(arc, StrokeMixin)
		self.assertNotIsInstance(arc, StyleMixin)
		self.assertIs(STROKE, arc.Stroke)
		self.assertTupleEqual((0, 1), arc.AxisDirection.ToTuple())
		self.assertEqual(Angle(degrees=-90), arc.SweepAngle)

	def test_EllipticalArcSegment_Default(self) -> None:
		arc = EllipticalArcSegment2D(Point2D(4, 0), Point2D(0, 2), Point2D(0, 0), 4, 2)

		self.assertIsNone(arc.Stroke)
		self.assertEqual(Angle(degrees=90), arc.SweepAngle)

	def test_EllipticalArcSegment_FromAngles(self) -> None:
		"""The drawable classmethod takes the style and the parent."""
		group = Group2D()

		arc = EllipticalArcSegment2D.FromAngles(
			Point2D(1, 2),
			4,
			2,
			Angle(degrees=0),
			Angle(degrees=-90),
			stroke=STROKE,
			value=1,
			parent=group
		)

		self.assertIs(EllipticalArcSegment2D, type(arc))
		self.assertIs(STROKE, arc.Stroke)
		self.assertIs(group, arc.Parent)
		self.assertEqual(1, arc.Value)
		self.assertTupleEqual(((5, 2), (1, 0)), (arc.Start.ToTuple(), arc.End.ToTuple()))

	def test_EllipticalArcSegment_FromAngles_Stroke(self) -> None:
		group = Group2D()

		with self.assertRaises(TypeError) as context:
			_ = EllipticalArcSegment2D.FromAngles(
				Point2D(1, 2),
				4,
				2,
				Angle(degrees=0),
				Angle(degrees=90),
				stroke=FILL,
				parent=group
			)

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertTupleEqual((), group.Children)

	def test_QuadraticBezierSegment(self) -> None:
		curve = QuadraticBezierSegment2D(Point2D(0, 0), Point2D(2, 4), Point2D(4, 0), stroke=STROKE)

		self.assertIsInstance(curve, GeometricQuadraticBezierSegment2D)
		self.assertIsInstance(curve, StrokeMixin)
		self.assertNotIsInstance(curve, StyleMixin)
		self.assertIs(STROKE, curve.Stroke)
		self.assertEqual(BoundingBox2D(0, 0, 4, 2), curve.BoundingBox)

	def test_CubicBezierSegment(self) -> None:
		curve = CubicBezierSegment2D(Point2D(0, 0), Point2D(0, 4), Point2D(4, 4), Point2D(4, 0), stroke=STROKE)

		self.assertIsInstance(curve, GeometricCubicBezierSegment2D)
		self.assertIsInstance(curve, StrokeMixin)
		self.assertNotIsInstance(curve, StyleMixin)
		self.assertIs(STROKE, curve.Stroke)
		self.assertEqual(BoundingBox2D(0, 0, 4, 3), curve.BoundingBox)

	def test_CubicBezierSegment_copyPoints(self) -> None:
		points = (Point2D(0, 0), Point2D(0, 4), Point2D(4, 4), Point2D(4, 0))
		curve =  CubicBezierSegment2D(*points, copyPoints=False)

		for point in points:
			self.assertIs(curve, point.Parent)

	def test_Slots(self) -> None:
		for drawableClass in (
			LineSegment2D, ArcSegment2D, QuadraticBezierSegment2D, CubicBezierSegment2D, Polygon, Trapezium, Parallelogram,
			Rectangle, Square, Rhombus, Kite, RegularPolygon, Circle, Ellipse, Path, Polyline
		):
			self.assertIsInstance(drawableClass, ExtendedType)
			self.assertNotIn("__dict__", dir(drawableClass))

		self.assertTupleEqual(("_stroke", "_startMarker", "_endMarker"), LineSegment2D.__slots__)
		self.assertTupleEqual(("_stroke", "_startMarker", "_endMarker"), ArcSegment2D.__slots__)
		self.assertTupleEqual(("_stroke", "_startMarker", "_endMarker"), EllipticalArcSegment2D.__slots__)
		self.assertTupleEqual(("_stroke", "_startMarker", "_endMarker"), CubicBezierSegment2D.__slots__)
		self.assertTupleEqual(("_stroke", "_fill"), Polygon.__slots__)


class StyleParameters(Testcase):
	def test_LineSegment_StrokeColor(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = LineSegment2D(Point2D(1, 2), Point2D(4, 6), stroke=RGBAColor(0, 0, 0))

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Drawing.RGBAColor'."], context.exception.__notes__)

	def test_LineSegment_Fill(self) -> None:
		"""A line has no area, so it has no parameter 'fill'."""
		with self.assertRaises(TypeError):
			_ = LineSegment2D(Point2D(1, 2), Point2D(4, 6), fill=FILL)

	def test_ArcSegment_StrokeColor(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = ArcSegment2D(Point2D(0, 0), Point2D(4, 0), height=1, stroke=RGBAColor(0, 0, 0))

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Drawing.RGBAColor'."], context.exception.__notes__)

	def test_ArcSegment_Fill(self) -> None:
		"""An arc has no area, so it has no parameter 'fill'."""
		with self.assertRaises(TypeError):
			_ = ArcSegment2D(Point2D(0, 0), Point2D(4, 0), height=1, fill=FILL)

	def test_QuadraticBezierSegment_StrokeInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = QuadraticBezierSegment2D(Point2D(0, 0), Point2D(2, 4), Point2D(4, 0), stroke=1)

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_CubicBezierSegment_StrokeFill(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = CubicBezierSegment2D(Point2D(0, 0), Point2D(0, 4), Point2D(4, 4), Point2D(4, 0), stroke=FILL)

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Drawing.Fill'."], context.exception.__notes__)

	def test_Polygon_StrokeFill(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), stroke=FILL)

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Drawing.Fill'."], context.exception.__notes__)

	def test_Polygon_FillColor(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), fill=RGBAColor(0, 0, 0))

		self.assertEqual("Parameter 'fill' is not of type 'Fill'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Drawing.RGBAColor'."], context.exception.__notes__)

	def test_Trapezium_FillStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3), fill="#ff8000")

		self.assertEqual("Parameter 'fill' is not of type 'Fill'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Rectangle_StrokeInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2), stroke=1)

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Square_FillInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Square(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2), fill=1)

		self.assertEqual("Parameter 'fill' is not of type 'Fill'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Circle_StrokeStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Circle(Point2D(1, 2), 3, stroke="black")

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)


	def test_CorneredPolygon_FillStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = CorneredPolygon(_Box(), {0: ArcCorner(0.5)}, fill="red")

		self.assertEqual("Parameter 'fill' is not of type 'Fill'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_RegularPolygon_StrokeStr(self) -> None:
		"""Referenced corners are released, when a style is rejected."""
		points = (Point2D(1, 0), Point2D(0, 1), Point2D(-1, 0), Point2D(0, -1))
		with self.assertRaises(TypeError) as context:
			_ = RegularPolygon(points, copyPoints=False, stroke="black")

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		for point in points:
			self.assertIsNone(point.Parent)

	def test_Ellipse_StrokeStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Ellipse(Point2D(1, 2), 3, 2, stroke="black")

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Path_FillColor(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Path(TRIANGLE, closed=True, fill=RGBAColor(0, 0, 0))

		self.assertEqual("Parameter 'fill' is not of type 'Fill'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Drawing.RGBAColor'."], context.exception.__notes__)

	def test_Path_FillOpen(self) -> None:
		"""An open path has no area, so it has no fill."""
		with self.assertRaises(ValueError) as context:
			_ = Path(TRIANGLE[:2], stroke=STROKE, fill=FILL)

		self.assertEqual("Parameter 'fill' is given, while 'closed' is False.", str(context.exception))
		self.assertListEqual(["Only a closed path encloses an area."], context.exception.__notes__)

	def test_Polyline_StrokeInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Polyline((Point2D(0, 0), Point2D(4, 0)), stroke=1)

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Polyline_FillOpen(self) -> None:
		"""An open polyline has no area, so it has no fill."""
		with self.assertRaises(ValueError) as context:
			_ = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), fill=FILL)

		self.assertEqual("Parameter 'fill' is given, while 'closed' is False.", str(context.exception))
		self.assertListEqual(["Only a closed polyline encloses an area."], context.exception.__notes__)

class StyleProperties(Testcase):
	def test_Stroke(self) -> None:
		line =   LineSegment2D(Point2D(1, 2), Point2D(4, 6))
		dashed = Stroke(2, RGBAColor(0, 0, 255), LineStyle.Dashed)

		line.Stroke = dashed

		self.assertIs(dashed, line.Stroke)

	def test_Stroke_None(self) -> None:
		circle = Circle(Point2D(1, 2), 3, stroke=STROKE)

		circle.Stroke = None

		self.assertIsNone(circle.Stroke)

	def test_Stroke_RGBAColor(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		with self.assertRaises(TypeError) as context:
			circle.Stroke = RGBAColor(0, 0, 0)

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Drawing.RGBAColor'."], context.exception.__notes__)
		self.assertIsNone(circle.Stroke)

	def test_Fill(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))

		polygon.Fill = FILL

		self.assertIs(FILL, polygon.Fill)

	def test_Fill_None(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), fill=FILL)

		polygon.Fill = None

		self.assertIsNone(polygon.Fill)

	def test_Fill_Stroke(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), fill=FILL)

		with self.assertRaises(TypeError) as context:
			polygon.Fill = STROKE

		self.assertEqual("Parameter 'fill' is not of type 'Fill'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Drawing.Stroke'."], context.exception.__notes__)
		self.assertIs(FILL, polygon.Fill)

	def test_Shared(self) -> None:
		"""Styles are values, so elements share them."""
		circle1 = Circle(Point2D(1, 2), 3, stroke=STROKE, fill=FILL)
		circle2 = Circle(Point2D(9, 2), 3, stroke=STROKE, fill=FILL)

		self.assertIs(circle1.Stroke, circle2.Stroke)
		self.assertIs(circle1.Fill, circle2.Fill)


	def test_Fill_Path(self) -> None:
		path = Path(TRIANGLE, closed=True)

		path.Fill = FILL

		self.assertIs(FILL, path.Fill)

	def test_Fill_PathOpen(self) -> None:
		path = Path(TRIANGLE[:2], stroke=STROKE)

		with self.assertRaises(ValueError) as context:
			path.Fill = FILL

		self.assertEqual("Parameter 'fill' is given, while the path is open.", str(context.exception))
		self.assertListEqual(["Only a closed path encloses an area."], context.exception.__notes__)
		self.assertIsNone(path.Fill)

	def test_Fill_PathOpenNone(self) -> None:
		path = Path(TRIANGLE[:2], stroke=STROKE)

		path.Fill = None

		self.assertIsNone(path.Fill)

	def test_Fill_PathOpenStroke(self) -> None:
		"""The type is checked before the path's closing."""
		path = Path(TRIANGLE[:2])

		with self.assertRaises(TypeError) as context:
			path.Fill = STROKE

		self.assertEqual("Parameter 'fill' is not of type 'Fill'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Drawing.Stroke'."], context.exception.__notes__)

	def test_Fill_Polyline(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), closed=True, fill=FILL)

		polyline.Fill = None

		self.assertIsNone(polyline.Fill)

	def test_Fill_PolylineOpen(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0)))

		with self.assertRaises(ValueError) as context:
			polyline.Fill = FILL

		self.assertEqual("Parameter 'fill' is given, while the polyline is open.", str(context.exception))
		self.assertListEqual(["Only a closed polyline encloses an area."], context.exception.__notes__)
		self.assertIsNone(polyline.Fill)

	def test_Fill_PolylineOpenInt(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0)))

		with self.assertRaises(TypeError) as context:
			polyline.Fill = 1

		self.assertEqual("Parameter 'fill' is not of type 'Fill'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

class Parents(Testcase):
	def test_LineSegment(self) -> None:
		group = Group2D()
		line =  LineSegment2D(Point2D(1, 2), Point2D(4, 6), stroke=STROKE, parent=group)

		self.assertIs(group, line.Parent)
		self.assertTupleEqual((line, ), group.Children)

	def test_LineSegment_Int(self) -> None:
		"""A wrong parent leaves the given points free."""
		start = Point2D(1, 2)
		end =   Point2D(4, 6)

		with self.assertRaises(TypeError) as context:
			_ = LineSegment2D(start, end, copyPoints=False, parent=1)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertIsNone(start.Parent)
		self.assertIsNone(end.Parent)

	def test_LineSegment_Shape(self) -> None:
		"""A drawable line segment is no edge of a shape."""
		triangle = Shapes.Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)))
		start =    Point2D(1, 2)
		end =      Point2D(4, 6)

		with self.assertRaises(TypeError) as context:
			_ = LineSegment2D(start, end, copyPoints=False, parent=triangle)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Shapes.Polygon'."], context.exception.__notes__)
		self.assertIsNone(start.Parent)
		self.assertIsNone(end.Parent)

	def test_ArcSegment(self) -> None:
		group = Group2D()
		arc =   ArcSegment2D(Point2D(0, 0), Point2D(4, 0), height=1, stroke=STROKE, parent=group)

		self.assertIs(group, arc.Parent)
		self.assertTupleEqual((arc, ), group.Children)

	def test_EllipticalArcSegment(self) -> None:
		group = Group2D()
		arc =   EllipticalArcSegment2D(Point2D(4, 0), Point2D(0, 2), Point2D(0, 0), 4, 2, stroke=STROKE, parent=group)

		self.assertIs(group, arc.Parent)
		self.assertTupleEqual((arc, ), group.Children)

	def test_EllipticalArcSegment_Int(self) -> None:
		"""A wrong parent leaves the given points free."""
		start = Point2D(4, 0)
		end =   Point2D(0, 2)

		with self.assertRaises(TypeError) as context:
			_ = EllipticalArcSegment2D(start, end, Point2D(0, 0), 4, 2, copyPoints=False, parent=1)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertIsNone(start.Parent)
		self.assertIsNone(end.Parent)

	def test_ArcSegment_Int(self) -> None:
		"""A wrong parent leaves the given points free."""
		start = Point2D(0, 0)
		end =   Point2D(4, 0)

		with self.assertRaises(TypeError) as context:
			_ = ArcSegment2D(start, end, height=1, copyPoints=False, parent=1)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertIsNone(start.Parent)
		self.assertIsNone(end.Parent)

	def test_ArcSegment_Shape(self) -> None:
		"""A drawable arc is no edge of a shape."""
		path = Shapes.Path((GeometricLineSegment2D(Point2D(0, 0), Point2D(4, 0)), ))

		with self.assertRaises(TypeError) as context:
			_ = ArcSegment2D(path.Points[0], path.Points[1], height=1, copyPoints=False, parent=path)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Shapes.Path'."], context.exception.__notes__)
		self.assertIs(path, path.Points[0].Parent)

	def test_QuadraticBezierSegment(self) -> None:
		canvas = Canvas2D()
		curve =  QuadraticBezierSegment2D(Point2D(0, 0), Point2D(2, 4), Point2D(4, 0), parent=canvas)

		self.assertTupleEqual((curve, ), canvas.Children)

	def test_QuadraticBezierSegment_Int(self) -> None:
		points = (Point2D(0, 0), Point2D(2, 4), Point2D(4, 0))

		with self.assertRaises(TypeError) as context:
			_ = QuadraticBezierSegment2D(*points, copyPoints=False, parent=1)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		for point in points:
			self.assertIsNone(point.Parent)

	def test_CubicBezierSegment(self) -> None:
		group = Group2D()
		curve = CubicBezierSegment2D(Point2D(0, 0), Point2D(0, 4), Point2D(4, 4), Point2D(4, 0), parent=group)

		self.assertTupleEqual((curve, ), group.Children)

	def test_CubicBezierSegment_Int(self) -> None:
		points = (Point2D(0, 0), Point2D(0, 4), Point2D(4, 4), Point2D(4, 0))

		with self.assertRaises(TypeError) as context:
			_ = CubicBezierSegment2D(*points, copyPoints=False, parent=1)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		for point in points:
			self.assertIsNone(point.Parent)

	def test_Polygon(self) -> None:
		canvas =  Canvas2D()
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), fill=FILL, parent=canvas)

		self.assertIs(canvas, polygon.Parent)
		self.assertTupleEqual((polygon, ), canvas.Children)

	def test_Polygon_Int(self) -> None:
		"""A wrong parent leaves the given corners free."""
		points = (Point2D(0, 0), Point2D(4, 0), Point2D(2, 3))

		with self.assertRaises(TypeError) as context:
			_ = Polygon(points, copyPoints=False, parent=1)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		for point in points:
			self.assertIsNone(point.Parent)

	def test_Trapezium(self) -> None:
		group =     Group2D()
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3), parent=group)

		self.assertTupleEqual((trapezium, ), group.Children)

	def test_Trapezium_Int(self) -> None:
		corner = Point2D(1, 1)

		with self.assertRaises(TypeError) as context:
			_ = Trapezium(corner, Point2D(3, 1), Point2D(4, 3), Point2D(0, 3), parent=1)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertIsNone(corner.Parent)

	def test_Rectangle(self) -> None:
		group =     Group2D()
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2), parent=group)

		self.assertTupleEqual((rectangle, ), group.Children)

	def test_Rectangle_Int(self) -> None:
		corner = Point2D(0, 0)

		with self.assertRaises(TypeError) as context:
			_ = Rectangle(corner, Point2D(4, 0), Point2D(4, 2), Point2D(0, 2), parent=1)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertIsNone(corner.Parent)

	def test_Square(self) -> None:
		group =  Group2D()
		square = Square(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2), parent=group)

		self.assertTupleEqual((square, ), group.Children)

	def test_Square_Int(self) -> None:
		corner = Point2D(0, 0)

		with self.assertRaises(TypeError) as context:
			_ = Square(corner, Point2D(2, 0), Point2D(2, 2), Point2D(0, 2), parent=1)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertIsNone(corner.Parent)

	def test_Kite(self) -> None:
		group = Group2D()
		kite =  Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3), parent=group)

		self.assertTupleEqual((kite, ), group.Children)

	def test_Kite_Int(self) -> None:
		corner = Point2D(0, 0)

		with self.assertRaises(TypeError) as context:
			_ = Kite(corner, Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3), parent=1)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertIsNone(corner.Parent)

	def test_CorneredPolygon(self) -> None:
		group =   Group2D()
		polygon = CorneredPolygon(_Box(), {0: ArcCorner(0.5)}, parent=group)

		self.assertTupleEqual((polygon, ), group.Children)

	def test_RegularPolygon(self) -> None:
		group =   Group2D()
		polygon = RegularPolygon((Point2D(1, 0), Point2D(0, 1), Point2D(-1, 0), Point2D(0, -1)), parent=group)

		self.assertTupleEqual((polygon, ), group.Children)

	def test_Circle(self) -> None:
		group =  Group2D()
		circle = Circle(Point2D(1, 2), 3, parent=group)

		self.assertTupleEqual((circle, ), group.Children)

	def test_Circle_Int(self) -> None:
		"""A wrong parent leaves the given center free."""
		center = Point2D(1, 2)

		with self.assertRaises(TypeError) as context:
			_ = Circle(center, 3, copyPoints=False, parent=1)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertIsNone(center.Parent)

	def test_Circle_IntRadius(self) -> None:
		"""The parent is checked before the geometry."""
		with self.assertRaises(TypeError) as context:
			_ = Circle(Point2D(1, 2), -3, parent=1)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_FailingStyle(self) -> None:
		"""A failing style check leaves nothing registered and the given center free."""
		group =  Group2D()
		center = Point2D(1, 2)

		with self.assertRaises(TypeError) as context:
			_ = Circle(center, 3, copyPoints=False, fill=1, parent=group)

		self.assertEqual("Parameter 'fill' is not of type 'Fill'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertTupleEqual((), group.Children)
		self.assertIsNone(center.Parent)

	def test_FailingStyle_LineSegment(self) -> None:
		group = Group2D()
		start = Point2D(1, 2)
		end =   Point2D(4, 6)

		with self.assertRaises(TypeError) as context:
			_ = LineSegment2D(start, end, copyPoints=False, stroke=FILL, parent=group)

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Drawing.Fill'."], context.exception.__notes__)
		self.assertTupleEqual((), group.Children)
		self.assertIsNone(start.Parent)
		self.assertIsNone(end.Parent)

	def test_FailingStyle_ArcSegment(self) -> None:
		group = Group2D()
		start = Point2D(0, 0)
		end =   Point2D(4, 0)

		with self.assertRaises(TypeError) as context:
			_ = ArcSegment2D(start, end, height=1, copyPoints=False, stroke=1, parent=group)

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertTupleEqual((), group.Children)
		self.assertIsNone(start.Parent)
		self.assertIsNone(end.Parent)

	def test_FailingStyle_EllipticalArcSegment(self) -> None:
		group = Group2D()
		start = Point2D(4, 0)
		end =   Point2D(0, 2)

		with self.assertRaises(TypeError) as context:
			_ = EllipticalArcSegment2D(start, end, Point2D(0, 0), 4, 2, copyPoints=False, stroke=1, parent=group)

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertTupleEqual((), group.Children)
		self.assertIsNone(start.Parent)
		self.assertIsNone(end.Parent)

	def test_FailingStyle_QuadraticBezierSegment(self) -> None:
		"""A failing style check leaves the control point free too."""
		group =  Group2D()
		points = (Point2D(0, 0), Point2D(2, 4), Point2D(4, 0))

		with self.assertRaises(TypeError) as context:
			_ = QuadraticBezierSegment2D(*points, copyPoints=False, stroke=FILL, parent=group)

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Drawing.Fill'."], context.exception.__notes__)
		self.assertTupleEqual((), group.Children)
		for point in points:
			self.assertIsNone(point.Parent)

	def test_FailingStyle_CubicBezierSegment(self) -> None:
		group =  Group2D()
		points = (Point2D(0, 0), Point2D(0, 4), Point2D(4, 4), Point2D(4, 0))

		with self.assertRaises(TypeError) as context:
			_ = CubicBezierSegment2D(*points, copyPoints=False, stroke="black", parent=group)

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual((), group.Children)
		for point in points:
			self.assertIsNone(point.Parent)

	def test_FailingStyle_Polygon(self) -> None:
		group =  Group2D()
		points = (Point2D(0, 0), Point2D(4, 0), Point2D(2, 3))

		with self.assertRaises(TypeError) as context:
			_ = Polygon(points, copyPoints=False, stroke=STROKE, fill=STROKE, parent=group)

		self.assertEqual("Parameter 'fill' is not of type 'Fill'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Drawing.Stroke'."], context.exception.__notes__)
		self.assertTupleEqual((), group.Children)
		for point in points:
			self.assertIsNone(point.Parent)

	def test_FailingStyle_Text(self) -> None:
		group =    Group2D()
		position = Point2D(0, 0)

		with self.assertRaises(TypeError) as context:
			_ = Text(position, "Hello", copyPoints=False, stroke=1, parent=group)

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertTupleEqual((), group.Children)
		self.assertIsNone(position.Parent)

	def test_FailingGeometry(self) -> None:
		group = Group2D()
		point = Point2D(0, 0)
		_ =     Shapes.Circle(point, 1, copyPoints=False)

		with self.assertRaises(AlreadyOwnedError):
			_ = Polygon((point, Point2D(4, 0), Point2D(2, 3)), copyPoints=False, stroke=STROKE, parent=group)

		self.assertTupleEqual((), group.Children)


	def test_Ellipse(self) -> None:
		group =   Group2D()
		ellipse = Ellipse(Point2D(1, 2), 3, 2, parent=group)

		self.assertTupleEqual((ellipse, ), group.Children)

	def test_Ellipse_Int(self) -> None:
		"""A wrong parent leaves the given center free."""
		center = Point2D(1, 2)

		with self.assertRaises(TypeError) as context:
			_ = Ellipse(center, 3, 2, copyPoints=False, parent=1)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertIsNone(center.Parent)

	def test_Path(self) -> None:
		canvas = Canvas2D()
		path =   Path(TRIANGLE, closed=True, fill=FILL, parent=canvas)

		self.assertIs(canvas, path.Parent)
		self.assertTupleEqual((path, ), canvas.Children)

	def test_Path_Int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Path(TRIANGLE, parent=1)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Polyline(self) -> None:
		group =    Group2D()
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0)), stroke=STROKE, parent=group)

		self.assertIs(group, polyline.Parent)
		self.assertTupleEqual((polyline, ), group.Children)

	def test_Polyline_Int(self) -> None:
		"""A wrong parent leaves the given points free."""
		points = (Point2D(0, 0), Point2D(4, 0))

		with self.assertRaises(TypeError) as context:
			_ = Polyline(points, copyPoints=False, parent=1)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		for point in points:
			self.assertIsNone(point.Parent)

	def test_FailingStyle_Ellipse(self) -> None:
		group =  Group2D()
		center = Point2D(1, 2)

		with self.assertRaises(TypeError) as context:
			_ = Ellipse(center, 3, 2, copyPoints=False, stroke=FILL, parent=group)

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Drawing.Fill'."], context.exception.__notes__)
		self.assertTupleEqual((), group.Children)
		self.assertIsNone(center.Parent)

	def test_FailingStyle_Path(self) -> None:
		group = Group2D()

		with self.assertRaises(ValueError):
			_ = Path(TRIANGLE[:2], fill=FILL, parent=group)

		self.assertTupleEqual((), group.Children)

	def test_FailingStyle_Polyline(self) -> None:
		"""A fill of an open polyline leaves nothing registered and the given points free."""
		group =  Group2D()
		points = (Point2D(0, 0), Point2D(4, 0))

		with self.assertRaises(ValueError) as context:
			_ = Polyline(points, copyPoints=False, fill=FILL, parent=group)

		self.assertEqual("Parameter 'fill' is given, while 'closed' is False.", str(context.exception))
		self.assertTupleEqual((), group.Children)
		for point in points:
			self.assertIsNone(point.Parent)

	def test_FailingStyle_PolylineStroke(self) -> None:
		group =  Group2D()
		points = (Point2D(0, 0), Point2D(4, 0))

		with self.assertRaises(TypeError) as context:
			_ = Polyline(points, copyPoints=False, stroke=1, parent=group)

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertTupleEqual((), group.Children)
		for point in points:
			self.assertIsNone(point.Parent)

class Copies(Testcase):
	def test_LineSegment(self) -> None:
		line = LineSegment2D(Point2D(1, 2), Point2D(4, 6), stroke=STROKE)

		newLine = line.Copy()

		self.assertIs(LineSegment2D, type(newLine))
		self.assertIsNot(line.Start, newLine.Start)
		self.assertIs(STROKE, newLine.Stroke)

	def test_LineSegment_copy(self) -> None:
		line = LineSegment2D(Point2D(1, 2), Point2D(4, 6), stroke=STROKE)

		newLine = copy(line)

		self.assertIs(LineSegment2D, type(newLine))
		self.assertIs(STROKE, newLine.Stroke)

	def test_ArcSegment(self) -> None:
		arc = ArcSegment2D(Point2D(0, 0), Point2D(4, 0), height=1, chordPosition=0.25, stroke=STROKE)

		newArc = arc.Copy()

		self.assertIs(ArcSegment2D, type(newArc))
		self.assertIsNot(arc.Start, newArc.Start)
		self.assertEqual(0.25, newArc.ChordPosition)
		self.assertTrue(isclose(1, newArc.Height))
		self.assertIs(STROKE, newArc.Stroke)

	def test_ArcSegment_copy(self) -> None:
		arc = ArcSegment2D(Point2D(0, 0), Point2D(4, 0), height=1, stroke=STROKE)

		newArc = copy(arc)

		self.assertIs(ArcSegment2D, type(newArc))
		self.assertIs(STROKE, newArc.Stroke)

	def test_ArcSegment_deepcopy(self) -> None:
		value = [1, 2]
		arc =   ArcSegment2D(Point2D(0, 0), Point2D(4, 0), height=1, stroke=STROKE, value=value)

		newArc = deepcopy(arc)

		self.assertIs(ArcSegment2D, type(newArc))
		self.assertIsNot(arc.Start, newArc.Start)
		self.assertIsNot(value, newArc.Value)
		self.assertListEqual(value, newArc.Value)
		self.assertIs(STROKE, newArc.Stroke)

	def test_EllipticalArcSegment(self) -> None:
		arc = EllipticalArcSegment2D(
			Point2D(0, 4),
			Point2D(2, 0),
			Point2D(0, 0),
			4,
			2,
			axisDirection=Vector2D(0, 1),
			direction=SweepDirection.Clockwise,
			stroke=STROKE
		)

		for newArc in (arc.Copy(), copy(arc)):
			self.assertIs(EllipticalArcSegment2D, type(newArc))
			self.assertIsNot(arc.Start, newArc.Start)
			self.assertTupleEqual((0, 1), newArc.AxisDirection.ToTuple())
			self.assertEqual(Angle(degrees=-90), newArc.SweepAngle)
			self.assertIs(STROKE, newArc.Stroke)

	def test_EllipticalArcSegment_deepcopy(self) -> None:
		value = [1, 2]
		arc =   EllipticalArcSegment2D(Point2D(4, 0), Point2D(0, 2), Point2D(0, 0), 4, 2, stroke=STROKE, value=value)

		newArc = deepcopy(arc)

		self.assertIs(EllipticalArcSegment2D, type(newArc))
		self.assertIsNot(arc.Start, newArc.Start)
		self.assertIsNot(value, newArc.Value)
		self.assertListEqual(value, newArc.Value)
		self.assertIs(STROKE, newArc.Stroke)

	def test_QuadraticBezierSegment(self) -> None:
		curve = QuadraticBezierSegment2D(Point2D(0, 0), Point2D(2, 4), Point2D(4, 0), stroke=STROKE)

		newCurve = curve.Copy()

		self.assertIs(QuadraticBezierSegment2D, type(newCurve))
		self.assertIsNot(curve.ControlPoint, newCurve.ControlPoint)
		self.assertTupleEqual((2, 4), newCurve.ControlPoint.ToTuple())
		self.assertIs(STROKE, newCurve.Stroke)

	def test_QuadraticBezierSegment_deepcopy(self) -> None:
		value = [1, 2]
		curve = QuadraticBezierSegment2D(Point2D(0, 0), Point2D(2, 4), Point2D(4, 0), stroke=STROKE, value=value)

		newCurve = deepcopy(curve)

		self.assertIs(QuadraticBezierSegment2D, type(newCurve))
		self.assertIsNot(value, newCurve.Value)
		self.assertIs(STROKE, newCurve.Stroke)

	def test_CubicBezierSegment(self) -> None:
		curve = CubicBezierSegment2D(Point2D(0, 0), Point2D(0, 4), Point2D(4, 4), Point2D(4, 0), stroke=STROKE)

		newCurve = copy(curve)

		self.assertIs(CubicBezierSegment2D, type(newCurve))
		self.assertIsNot(curve.ControlPoint2, newCurve.ControlPoint2)
		self.assertTupleEqual((4, 4), newCurve.ControlPoint2.ToTuple())
		self.assertIs(STROKE, newCurve.Stroke)

	def test_CubicBezierSegment_deepcopy(self) -> None:
		value = [1, 2]
		curve = CubicBezierSegment2D(
			Point2D(0, 0), Point2D(0, 4), Point2D(4, 4), Point2D(4, 0),
			stroke=STROKE,
			value=value
		)

		newCurve = deepcopy(curve)

		self.assertIs(CubicBezierSegment2D, type(newCurve))
		self.assertIsNot(value, newCurve.Value)
		self.assertIs(STROKE, newCurve.Stroke)

	def test_Polygon(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), stroke=STROKE, fill=FILL)

		newPolygon = polygon.Copy()

		self.assertIs(Polygon, type(newPolygon))
		self.assertIsNot(polygon.Points[0], newPolygon.Points[0])
		self.assertIs(STROKE, newPolygon.Stroke)
		self.assertIs(FILL, newPolygon.Fill)

	def test_Polygon_copy(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), fill=FILL)

		newPolygon = copy(polygon)

		self.assertIs(Polygon, type(newPolygon))
		self.assertIsNone(newPolygon.Stroke)
		self.assertIs(FILL, newPolygon.Fill)

	def test_Trapezium(self) -> None:
		trapezium = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3), stroke=STROKE, fill=FILL)

		newTrapezium = trapezium.Copy()

		self.assertIs(Trapezium, type(newTrapezium))
		self.assertIs(STROKE, newTrapezium.Stroke)
		self.assertIs(FILL, newTrapezium.Fill)

	def test_Rectangle(self) -> None:
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2), stroke=STROKE, fill=FILL)

		newRectangle = copy(rectangle)

		self.assertIs(Rectangle, type(newRectangle))
		self.assertIs(STROKE, newRectangle.Stroke)
		self.assertIs(FILL, newRectangle.Fill)

	def test_Square(self) -> None:
		square = Square(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2), stroke=STROKE, fill=FILL)

		newSquare = square.Copy()

		self.assertIs(Square, type(newSquare))
		self.assertIs(STROKE, newSquare.Stroke)
		self.assertIs(FILL, newSquare.Fill)

	def test_Parallelogram(self) -> None:
		parallelogram = Parallelogram(Point2D(0, 0), Point2D(4, 0), Point2D(5, 2), Point2D(1, 2), stroke=STROKE, fill=FILL)

		newParallelogram = deepcopy(parallelogram)

		self.assertIs(Parallelogram, type(newParallelogram))
		self.assertIs(STROKE, newParallelogram.Stroke)
		self.assertIs(FILL, newParallelogram.Fill)

	def test_Rhombus(self) -> None:
		rhombus = Rhombus(Point2D(0, 0), Point2D(2, 1), Point2D(3, 3), Point2D(1, 2), stroke=STROKE, fill=FILL)

		newRhombus = rhombus.Copy()

		self.assertIs(Rhombus, type(newRhombus))
		self.assertIs(STROKE, newRhombus.Stroke)
		self.assertIs(FILL, newRhombus.Fill)

	def test_Kite(self) -> None:
		kite = Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3), stroke=STROKE, fill=FILL)

		newKite = kite.Copy()

		self.assertIs(Kite, type(newKite))
		self.assertIsNot(kite.Points[0], newKite.Points[0])
		self.assertIs(STROKE, newKite.Stroke)
		self.assertIs(FILL, newKite.Fill)

	def test_Kite_deepcopy(self) -> None:
		kite = Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3), stroke=STROKE, fill=FILL, value=[1])

		newKite = deepcopy(kite)

		self.assertIs(Kite, type(newKite))
		self.assertIs(STROKE, newKite.Stroke)
		self.assertIsNot(kite.Value, newKite.Value)
		self.assertListEqual([1], newKite.Value)

	def test_CorneredPolygon(self) -> None:
		polygon = CorneredPolygon(_Box(), {0: ArcCorner(0.5), 2: ChamferCorner(1)}, stroke=STROKE, fill=FILL, value=[1])

		for newPolygon in (polygon.Copy(), copy(polygon), deepcopy(polygon)):
			self.assertIs(CorneredPolygon, type(newPolygon))
			self.assertIsNot(polygon.Points[0], newPolygon.Points[0])
			self.assertDictEqual({0: ArcCorner(0.5), 2: ChamferCorner(1)}, newPolygon.Corners)
			self.assertIs(STROKE, newPolygon.Stroke)
			self.assertIs(FILL, newPolygon.Fill)
			self.assertListEqual([1], newPolygon.Value)

	def test_RegularPolygon(self) -> None:
		polygon = RegularPolygon((Point2D(1, 0), Point2D(0, 1), Point2D(-1, 0), Point2D(0, -1)), stroke=STROKE, fill=FILL)

		newPolygon = polygon.Copy()

		self.assertIs(RegularPolygon, type(newPolygon))
		self.assertIsNot(polygon.Points[0], newPolygon.Points[0])
		self.assertIs(STROKE, newPolygon.Stroke)
		self.assertIs(FILL, newPolygon.Fill)

	def test_RegularPolygon_deepcopy(self) -> None:
		polygon = RegularPolygon((Point2D(1, 0), Point2D(0, 1), Point2D(-1, 0), Point2D(0, -1)), fill=FILL, value=[1])

		newPolygon = deepcopy(polygon)

		self.assertIs(RegularPolygon, type(newPolygon))
		self.assertIs(FILL, newPolygon.Fill)
		self.assertListEqual([1], newPolygon.Value)

	def test_Circle(self) -> None:
		circle = Circle(Point2D(1, 2), 3, stroke=STROKE, fill=FILL)

		newCircle = circle.Copy()

		self.assertIs(Circle, type(newCircle))
		self.assertIsNot(circle.Center, newCircle.Center)
		self.assertIs(STROKE, newCircle.Stroke)
		self.assertIs(FILL, newCircle.Fill)

	def test_LineSegment_deepcopy(self) -> None:
		group = Group2D()
		line =  LineSegment2D(Point2D(1, 2), Point2D(4, 6), stroke=STROKE, value=[1, 2], parent=group)

		newLine = deepcopy(line)

		self.assertIs(LineSegment2D, type(newLine))
		self.assertIsNone(newLine.Parent)
		self.assertIs(newLine, newLine.Start.Parent)
		self.assertIs(STROKE, newLine.Stroke)
		self.assertIsNot(line.Value, newLine.Value)
		self.assertListEqual([1, 2], newLine.Value)
		self.assertTupleEqual((line, ), group.Children)

	def test_RightTriangle_Copy(self) -> None:
		group =    Group2D()
		triangle = RightTriangle(Point2D(0, 0), Point2D(4, 0), Point2D(0, 3), stroke=STROKE, fill=FILL, parent=group)

		newTriangle = triangle.Copy()

		self.assertIs(RightTriangle, type(newTriangle))
		self.assertIsNone(newTriangle.Parent)
		self.assertIs(STROKE, newTriangle.Stroke)
		self.assertIs(FILL, newTriangle.Fill)
		self.assertTupleEqual((triangle, ), group.Children)

	def test_Triangle_deepcopy(self) -> None:
		triangle = Triangle(Point2D(0, 0), Point2D(4, 0), Point2D(2, 3), stroke=STROKE, value=[1, 2])

		newTriangle = deepcopy(triangle)

		self.assertIs(Triangle, type(newTriangle))
		self.assertIs(STROKE, newTriangle.Stroke)
		self.assertIsNot(triangle.Value, newTriangle.Value)
		self.assertListEqual([1, 2], newTriangle.Value)

	def test_Polygon_deepcopy(self) -> None:
		group =   Group2D()
		polygon = Polygon(
			(Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)),
			stroke=STROKE,
			fill=FILL,
			value=[1, 2],
			parent=group
		)

		newPolygon = deepcopy(polygon)

		self.assertIs(Polygon, type(newPolygon))
		self.assertIsNone(newPolygon.Parent)
		self.assertIs(newPolygon, newPolygon.Points[0].Parent)
		self.assertIs(STROKE, newPolygon.Stroke)
		self.assertIs(FILL, newPolygon.Fill)
		self.assertIsNot(polygon.Value, newPolygon.Value)
		self.assertListEqual([1, 2], newPolygon.Value)
		self.assertTupleEqual((polygon, ), group.Children)

	def test_Trapezium_deepcopy(self) -> None:
		group =     Group2D()
		trapezium = Trapezium(
			Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3),
			stroke=STROKE,
			fill=FILL,
			value=[1, 2],
			parent=group
		)

		newTrapezium = deepcopy(trapezium)

		self.assertIs(Trapezium, type(newTrapezium))
		self.assertIsNone(newTrapezium.Parent)
		self.assertIs(newTrapezium, newTrapezium.Points[0].Parent)
		self.assertIs(STROKE, newTrapezium.Stroke)
		self.assertIs(FILL, newTrapezium.Fill)
		self.assertIsNot(trapezium.Value, newTrapezium.Value)
		self.assertListEqual([1, 2], newTrapezium.Value)
		self.assertTupleEqual((trapezium, ), group.Children)

	def test_Rectangle_deepcopy(self) -> None:
		group =     Group2D()
		rectangle = Rectangle(
			Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2),
			stroke=STROKE,
			fill=FILL,
			value=[1, 2],
			parent=group
		)

		newRectangle = deepcopy(rectangle)

		self.assertIs(Rectangle, type(newRectangle))
		self.assertIsNone(newRectangle.Parent)
		self.assertIs(newRectangle, newRectangle.Points[0].Parent)
		self.assertIs(STROKE, newRectangle.Stroke)
		self.assertIs(FILL, newRectangle.Fill)
		self.assertIsNot(rectangle.Value, newRectangle.Value)
		self.assertListEqual([1, 2], newRectangle.Value)
		self.assertTupleEqual((rectangle, ), group.Children)

	def test_Square_deepcopy(self) -> None:
		group =  Group2D()
		square = Square(
			Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2),
			stroke=STROKE,
			fill=FILL,
			value=[1, 2],
			parent=group
		)

		newSquare = deepcopy(square)

		self.assertIs(Square, type(newSquare))
		self.assertIsNone(newSquare.Parent)
		self.assertIs(newSquare, newSquare.Points[0].Parent)
		self.assertIs(STROKE, newSquare.Stroke)
		self.assertIs(FILL, newSquare.Fill)
		self.assertIsNot(square.Value, newSquare.Value)
		self.assertListEqual([1, 2], newSquare.Value)
		self.assertTupleEqual((square, ), group.Children)

	def test_Circle_deepcopy(self) -> None:
		group =  Group2D()
		circle = Circle(Point2D(1, 2), 3, stroke=STROKE, fill=FILL, value=[1, 2], parent=group)

		newCircle = deepcopy(circle)

		self.assertIs(Circle, type(newCircle))
		self.assertIsNone(newCircle.Parent)
		self.assertIs(newCircle, newCircle.Center.Parent)
		self.assertIs(STROKE, newCircle.Stroke)
		self.assertIs(FILL, newCircle.Fill)
		self.assertIsNot(circle.Value, newCircle.Value)
		self.assertListEqual([1, 2], newCircle.Value)
		self.assertTupleEqual((circle, ), group.Children)

	def test_Text_deepcopy(self) -> None:
		group = Group2D()
		text =  Text(Point2D(0, 0), "clock", font=Font("monospace", 10), fill=FILL, value=[1, 2], parent=group)

		newText = deepcopy(text)

		self.assertIs(Text, type(newText))
		self.assertIsNone(newText.Parent)
		self.assertIs(newText, newText.Position.Parent)
		self.assertIs(FILL, newText.Fill)
		self.assertIs(text.Font, newText.Font)
		self.assertIsNot(text.Value, newText.Value)
		self.assertListEqual([1, 2], newText.Value)
		self.assertTupleEqual((text, ), group.Children)

	def test_Ellipse(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2, stroke=STROKE, fill=FILL)

		newEllipse = ellipse.Copy()

		self.assertIs(Ellipse, type(newEllipse))
		self.assertIsNot(ellipse.Center, newEllipse.Center)
		self.assertEqual(3, newEllipse.FirstRadius)
		self.assertEqual(2, newEllipse.SecondRadius)
		self.assertIs(STROKE, newEllipse.Stroke)
		self.assertIs(FILL, newEllipse.Fill)

	def test_Ellipse_Direction(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2, direction=Offset2D(1, 1), stroke=STROKE)

		newEllipse = ellipse.Copy()

		self.assertIsNot(ellipse.AxisDirection, newEllipse.AxisDirection)
		self.assertEqual(ellipse.AxisDirection, newEllipse.AxisDirection)
		self.assertIs(STROKE, newEllipse.Stroke)

	def test_Ellipse_copy(self) -> None:
		ellipse = Ellipse(Point2D(1, 2), 3, 2, fill=FILL)

		newEllipse = copy(ellipse)

		self.assertIs(Ellipse, type(newEllipse))
		self.assertIs(FILL, newEllipse.Fill)

	def test_Ellipse_deepcopy(self) -> None:
		group =   Group2D()
		ellipse = Ellipse(
			Point2D(1, 2),
			3,
			2,
			direction=Offset2D(3, 4),
			stroke=STROKE,
			fill=FILL,
			value=[1, 2],
			parent=group
		)

		newEllipse = deepcopy(ellipse)

		self.assertIs(Ellipse, type(newEllipse))
		self.assertIsNone(newEllipse.Parent)
		self.assertIs(newEllipse, newEllipse.Center.Parent)
		self.assertEqual(3, newEllipse.FirstRadius)
		self.assertEqual(2, newEllipse.SecondRadius)
		self.assertIsNot(ellipse.AxisDirection, newEllipse.AxisDirection)
		self.assertTupleEqual((0.6, 0.8), newEllipse.AxisDirection.ToTuple())
		self.assertIs(STROKE, newEllipse.Stroke)
		self.assertIs(FILL, newEllipse.Fill)
		self.assertIsNot(ellipse.Value, newEllipse.Value)
		self.assertListEqual([1, 2], newEllipse.Value)
		self.assertTupleEqual((ellipse, ), group.Children)

	def test_Path(self) -> None:
		path = Path(TRIANGLE, closed=True, stroke=STROKE, fill=FILL)

		newPath = path.Copy()

		self.assertIs(Path, type(newPath))
		self.assertIsNot(path.Points[0], newPath.Points[0])
		self.assertTrue(newPath.IsClosed)
		self.assertIs(STROKE, newPath.Stroke)
		self.assertIs(FILL, newPath.Fill)

	def test_Path_copy(self) -> None:
		path = Path(TRIANGLE[:2], stroke=STROKE)

		newPath = copy(path)

		self.assertIs(Path, type(newPath))
		self.assertIs(STROKE, newPath.Stroke)
		self.assertIsNone(newPath.Fill)

	def test_Path_deepcopy(self) -> None:
		value = [1, 2]
		path =  Path(TRIANGLE, closed=True, stroke=STROKE, fill=FILL, value=value)

		newPath = deepcopy(path)

		self.assertIs(Path, type(newPath))
		self.assertIsNot(path.Points[0], newPath.Points[0])
		self.assertIsNot(value, newPath.Value)
		self.assertListEqual(value, newPath.Value)
		self.assertIs(STROKE, newPath.Stroke)
		self.assertIs(FILL, newPath.Fill)

	def test_Polyline(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), closed=True, stroke=STROKE, fill=FILL)

		newPolyline = polyline.Copy()

		self.assertIs(Polyline, type(newPolyline))
		self.assertIsNot(polyline.Points[0], newPolyline.Points[0])
		self.assertTrue(newPolyline.IsClosed)
		self.assertIs(STROKE, newPolyline.Stroke)
		self.assertIs(FILL, newPolyline.Fill)

	def test_Polyline_copy(self) -> None:
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0)), stroke=STROKE)

		newPolyline = copy(polyline)

		self.assertIs(Polyline, type(newPolyline))
		self.assertIs(STROKE, newPolyline.Stroke)

	def test_Polyline_deepcopy(self) -> None:
		value =    [1, 2]
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0)), stroke=STROKE, value=value)

		newPolyline = deepcopy(polyline)

		self.assertIs(Polyline, type(newPolyline))
		self.assertIsNot(polyline.Points[0], newPolyline.Points[0])
		self.assertIsNot(value, newPolyline.Value)
		self.assertListEqual(value, newPolyline.Value)
		self.assertIs(STROKE, newPolyline.Stroke)


class ArcShapes(Testcase):
	"""Drawable shapes bounded by arcs: checked, measured and copied like their geometry, with their styles."""

	def test_CircularSector(self) -> None:
		sector = CircularSector(Point2D(1, 2), 3, Angle.FromDegrees(30), Angle.FromDegrees(90), stroke=STROKE, fill=FILL)

		self.assertIsInstance(sector, Shapes.CircularSector)
		self.assertIsInstance(sector, StyleMixin)
		self.assertIs(STROKE, sector.Stroke)
		self.assertIs(FILL, sector.Fill)
		self.assertEqual(Angle.FromDegrees(120), sector.EndAngle)

	def test_CircularSector_Copy(self) -> None:
		sector = CircularSector(Point2D(1, 2), 3, Angle.FromDegrees(30), Angle.FromDegrees(90), stroke=STROKE, fill=FILL)

		for sectorCopy in (sector.Copy(), copy(sector), deepcopy(sector)):
			self.assertIsInstance(sectorCopy, CircularSector)
			self.assertIs(STROKE, sectorCopy.Stroke)
			self.assertIs(FILL, sectorCopy.Fill)
			self.assertEqual(Angle.FromDegrees(90), sectorCopy.SweepAngle)
			self.assertIsNot(sector.Center, sectorCopy.Center)

	def test_CircularSector_Parent(self) -> None:
		group =  Group2D()
		sector = CircularSector(Point2D(1, 2), 3, Angle.FromDegrees(30), Angle.FromDegrees(90), parent=group)

		self.assertTupleEqual((sector, ), group.Children)

	def test_CircularSector_FailingStyle(self) -> None:
		"""A failing style check leaves nothing registered and the given center free."""
		group =  Group2D()
		center = Point2D(1, 2)

		with self.assertRaises(TypeError) as context:
			_ = CircularSector(
				center,
				3,
				Angle.FromDegrees(30),
				Angle.FromDegrees(90),
				copyPoints=False,
				stroke="black",
				parent=group
			)

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertTupleEqual((), group.Children)
		self.assertIsNone(center.Parent)

	def test_CircularSector_FromPoints(self) -> None:
		"""The classmethod creates a drawable circular sector without styles by default."""
		sector = CircularSector.FromPoints(Point2D(1, 2), Point2D(1, 4), Point2D(3, 2))

		self.assertIs(CircularSector, type(sector))
		self.assertIsNone(sector.Stroke)
		self.assertIsNone(sector.Fill)

	def test_CircularSector_FromPoints_Styles(self) -> None:
		group =  Group2D()
		center = Point2D(1, 2)
		sector = CircularSector.FromPoints(center, Point2D(1, 4), Point2D(3, 2), stroke=STROKE, fill=FILL, parent=group)

		self.assertIs(CircularSector, type(sector))
		self.assertIs(STROKE, sector.Stroke)
		self.assertIs(FILL, sector.Fill)
		self.assertIs(group, sector.Parent)
		self.assertIsNot(center, sector.Center)
		self.assertTupleEqual((1, 2), sector.Center.ToTuple())
		self.assertEqual(2.0, sector.Radius)
		self.assertEqual(Angle.FromDegrees(90.0), sector.StartAngle)
		self.assertEqual(Angle.FromDegrees(270.0), sector.SweepAngle)

	def test_CircularSector_FromPoints_StartAtCenter(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CircularSector.FromPoints(Point2D(1, 2), Point2D(1, 2), Point2D(3, 2), fill=FILL)

		self.assertEqual("Parameter 'start' is at the position of parameter 'center'.", str(context.exception))
		self.assertListEqual(["Got point (1, 2)."], context.exception.__notes__)

	def test_CircularSegment(self) -> None:
		segment = CircularSegment(Point2D(1, 2), 3, Angle.FromDegrees(30), Angle.FromDegrees(90), stroke=STROKE, fill=FILL)

		self.assertIsInstance(segment, Shapes.CircularSegment)
		self.assertIsInstance(segment, StyleMixin)
		self.assertIs(STROKE, segment.Stroke)
		self.assertIs(FILL, segment.Fill)

	def test_CircularSegment_Copy(self) -> None:
		segment = CircularSegment(Point2D(1, 2), 3, Angle.FromDegrees(30), Angle.FromDegrees(90), stroke=STROKE, fill=FILL)

		for segmentCopy in (segment.Copy(), copy(segment), deepcopy(segment)):
			self.assertIsInstance(segmentCopy, CircularSegment)
			self.assertIs(STROKE, segmentCopy.Stroke)
			self.assertIs(FILL, segmentCopy.Fill)
			self.assertEqual(Angle.FromDegrees(30), segmentCopy.StartAngle)

	def test_CircularSegment_FailingStyle(self) -> None:
		group =  Group2D()
		center = Point2D(1, 2)

		with self.assertRaises(TypeError) as context:
			_ = CircularSegment(
				center,
				3,
				Angle.FromDegrees(30),
				Angle.FromDegrees(90),
				copyPoints=False,
				fill=1,
				parent=group
			)

		self.assertEqual("Parameter 'fill' is not of type 'Fill'.", str(context.exception))
		self.assertTupleEqual((), group.Children)
		self.assertIsNone(center.Parent)

	def test_CircularSegment_FromCircle(self) -> None:
		"""The classmethod creates a drawable circular segment without styles by default, also from a drawable circle."""
		circle =  Circle(Point2D(1, 2), 2, stroke=STROKE)
		segment = CircularSegment.FromCircle(circle, GeometricLineSegment2D(Point2D(3, 2), Point2D(1, 4)))

		self.assertIs(CircularSegment, type(segment))
		self.assertIsNone(segment.Stroke)
		self.assertIsNone(segment.Fill)

	def test_CircularSegment_FromCircle_Styles(self) -> None:
		group =   Group2D()
		circle =  Shapes.Circle(Point2D(1, 2), 2)
		chord =   GeometricLineSegment2D(Point2D(3, 2), Point2D(1, 4))
		segment = CircularSegment.FromCircle(circle, chord, stroke=STROKE, fill=FILL, parent=group)

		self.assertIs(CircularSegment, type(segment))
		self.assertIs(STROKE, segment.Stroke)
		self.assertIs(FILL, segment.Fill)
		self.assertIs(group, segment.Parent)
		self.assertIsNot(circle.Center, segment.Center)
		self.assertTupleEqual((1, 2), segment.Center.ToTuple())
		self.assertEqual(2, segment.Radius)
		self.assertEqual(Angle.FromDegrees(0.0), segment.StartAngle)
		self.assertEqual(Angle.FromDegrees(90.0), segment.SweepAngle)

	def test_CircularSegment_FromCircle_CircleEllipse(self) -> None:
		chord = GeometricLineSegment2D(Point2D(3, 2), Point2D(1, 4))

		with self.assertRaises(TypeError) as context:
			_ = CircularSegment.FromCircle(Shapes.Ellipse(Point2D(1, 2), 2, 2), chord, stroke=STROKE)

		self.assertEqual("Parameter 'circle' is not of type 'Circle'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Shapes.Ellipse'."], context.exception.__notes__)

	def test_CircularSegment_FromChord(self) -> None:
		"""The classmethod creates a drawable circular segment without styles by default."""
		segment = CircularSegment.FromChord(Point2D(-2, 0), Point2D(2, 0), 2)

		self.assertIs(CircularSegment, type(segment))
		self.assertIsNone(segment.Stroke)
		self.assertIsNone(segment.Fill)

	def test_CircularSegment_FromChord_Styles(self) -> None:
		"""A positive height is on the left of the chord: the upper half circle."""
		group =   Group2D()
		segment = CircularSegment.FromChord(Point2D(-2, 0), Point2D(2, 0), 2, stroke=STROKE, fill=FILL, parent=group)

		self.assertIs(CircularSegment, type(segment))
		self.assertIs(STROKE, segment.Stroke)
		self.assertIs(FILL, segment.Fill)
		self.assertIs(group, segment.Parent)
		self.assertTupleEqual((0.0, 0.0), segment.Center.ToTuple())
		self.assertEqual(2.0, segment.Radius)
		self.assertEqual(Angle(degrees=0), segment.StartAngle)
		self.assertEqual(Angle(degrees=180), segment.SweepAngle)

	def test_CircularSegment_FromChord_EndAtStart(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CircularSegment.FromChord(Point2D(2, 0), Point2D(2, 0), 2, fill=FILL)

		self.assertEqual("Parameter 'end' is at the position of parameter 'start'.", str(context.exception))
		self.assertListEqual(["Got point (2, 0)."], context.exception.__notes__)

	def test_Annulus(self) -> None:
		annulus = Annulus(Point2D(1, 2), 1, 3, stroke=STROKE, fill=FILL)

		self.assertIsInstance(annulus, Shapes.Annulus)
		self.assertIsInstance(annulus, StyleMixin)
		self.assertIs(STROKE, annulus.Stroke)
		self.assertIs(FILL, annulus.Fill)

	def test_Annulus_Copy(self) -> None:
		annulus = Annulus(Point2D(1, 2), 1, 3, stroke=STROKE, fill=FILL)

		for annulusCopy in (annulus.Copy(), copy(annulus), deepcopy(annulus)):
			self.assertIsInstance(annulusCopy, Annulus)
			self.assertIs(STROKE, annulusCopy.Stroke)
			self.assertIs(FILL, annulusCopy.Fill)
			self.assertEqual(3, annulusCopy.OuterRadius)

	def test_Annulus_FailingStyle(self) -> None:
		group =  Group2D()
		center = Point2D(1, 2)

		with self.assertRaises(TypeError) as context:
			_ = Annulus(center, 1, 3, copyPoints=False, stroke=1, parent=group)

		self.assertEqual("Parameter 'stroke' is not of type 'Stroke'.", str(context.exception))
		self.assertTupleEqual((), group.Children)
		self.assertIsNone(center.Parent)

	def test_AnnularSector(self) -> None:
		sector = AnnularSector(Point2D(1, 2), 1, 3, Angle.FromDegrees(30), Angle.FromDegrees(90), stroke=STROKE, fill=FILL)

		self.assertIsInstance(sector, Shapes.AnnularSector)
		self.assertIsInstance(sector, StyleMixin)
		self.assertIs(STROKE, sector.Stroke)
		self.assertIs(FILL, sector.Fill)

	def test_AnnularSector_Copy(self) -> None:
		sector = AnnularSector(Point2D(1, 2), 1, 3, Angle.FromDegrees(30), Angle.FromDegrees(90), stroke=STROKE, fill=FILL)

		for sectorCopy in (sector.Copy(), copy(sector), deepcopy(sector)):
			self.assertIsInstance(sectorCopy, AnnularSector)
			self.assertIs(STROKE, sectorCopy.Stroke)
			self.assertIs(FILL, sectorCopy.Fill)
			self.assertTupleEqual((1, 3), (sectorCopy.InnerRadius, sectorCopy.OuterRadius))
			self.assertEqual(Angle.FromDegrees(30), sectorCopy.StartAngle)
			self.assertEqual(Angle.FromDegrees(90), sectorCopy.SweepAngle)

	def test_AnnularSector_Parent(self) -> None:
		group =  Group2D()
		sector = AnnularSector(Point2D(1, 2), 1, 3, Angle.FromDegrees(30), Angle.FromDegrees(90), parent=group)

		self.assertTupleEqual((sector, ), group.Children)

	def test_EllipticalSector(self) -> None:
		sector = EllipticalSector(
			Point2D(1, 2),
			4,
			2,
			Angle.FromDegrees(30),
			Angle.FromDegrees(90),
			axisDirection=Vector2D(0, 1),
			stroke=STROKE,
			fill=FILL
		)

		self.assertIsInstance(sector, Shapes.EllipticalSector)
		self.assertIsInstance(sector, StyleMixin)
		self.assertIs(STROKE, sector.Stroke)
		self.assertIs(FILL, sector.Fill)
		self.assertTupleEqual((0, 1), sector.AxisDirection.ToTuple())

	def test_EllipticalSector_Copy(self) -> None:
		sector = EllipticalSector(
			Point2D(1, 2),
			4,
			2,
			Angle.FromDegrees(30),
			Angle.FromDegrees(90),
			axisDirection=Vector2D(0, 1),
			stroke=STROKE,
			fill=FILL
		)

		for sectorCopy in (sector.Copy(), copy(sector), deepcopy(sector)):
			self.assertIsInstance(sectorCopy, EllipticalSector)
			self.assertIs(STROKE, sectorCopy.Stroke)
			self.assertIs(FILL, sectorCopy.Fill)
			self.assertTupleEqual((0, 1), sectorCopy.AxisDirection.ToTuple())
			self.assertEqual(Angle.FromDegrees(30), sectorCopy.StartAngle)

	def test_EllipticalSector_FailingStyle(self) -> None:
		group =  Group2D()
		center = Point2D(1, 2)

		with self.assertRaises(TypeError) as context:
			_ = EllipticalSector(
				center,
				4,
				2,
				Angle.FromDegrees(30),
				Angle.FromDegrees(90),
				copyPoints=False,
				fill="red",
				parent=group
			)

		self.assertEqual("Parameter 'fill' is not of type 'Fill'.", str(context.exception))
		self.assertTupleEqual((), group.Children)
		self.assertIsNone(center.Parent)

	def test_EllipticalSegment(self) -> None:
		segment = EllipticalSegment(
			Point2D(1, 2),
			4,
			2,
			Angle.FromDegrees(30),
			Angle.FromDegrees(90),
			axisDirection=Vector2D(0, 1),
			stroke=STROKE,
			fill=FILL
		)

		self.assertIsInstance(segment, Shapes.EllipticalSegment)
		self.assertIsInstance(segment, StyleMixin)
		self.assertIs(STROKE, segment.Stroke)
		self.assertIs(FILL, segment.Fill)

	def test_EllipticalSegment_FromEllipse(self) -> None:
		"""The classmethod creates a drawable elliptical segment without styles by default, also from a drawable ellipse."""
		ellipse = Ellipse(Point2D(1, 2), 4, 2, stroke=STROKE)
		segment = EllipticalSegment.FromEllipse(ellipse, Angle(degrees=30), Angle(degrees=90))

		self.assertIs(EllipticalSegment, type(segment))
		self.assertIsNone(segment.Stroke)
		self.assertIsNone(segment.Fill)

	def test_EllipticalSegment_FromEllipse_Styles(self) -> None:
		group =   Group2D()
		ellipse = Shapes.Ellipse(Point2D(1, 2), 4, 2, direction=Vector2D(0, 1))
		segment = EllipticalSegment.FromEllipse(
			ellipse,
			Angle(degrees=30),
			Angle(degrees=90),
			stroke=STROKE,
			fill=FILL,
			parent=group
		)

		self.assertIs(EllipticalSegment, type(segment))
		self.assertIs(STROKE, segment.Stroke)
		self.assertIs(FILL, segment.Fill)
		self.assertIs(group, segment.Parent)
		self.assertIsNot(ellipse.Center, segment.Center)
		self.assertTupleEqual((0, 1), segment.AxisDirection.ToTuple())
		self.assertEqual(Angle(degrees=30), segment.StartAngle)
		self.assertEqual(Angle(degrees=90), segment.SweepAngle)

	def test_EllipticalSegment_FromEllipse_EllipseCircle(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = EllipticalSegment.FromEllipse(Shapes.Circle(Point2D(1, 2), 2), Angle(degrees=30), Angle(degrees=90))

		self.assertEqual("Parameter 'ellipse' is not of type 'Ellipse'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Shapes.Circle'."], context.exception.__notes__)

	def test_EllipticalSegment_Copy(self) -> None:
		segment = EllipticalSegment(
			Point2D(1, 2),
			4,
			2,
			Angle.FromDegrees(30),
			Angle.FromDegrees(90),
			axisDirection=Vector2D(0, 1),
			stroke=STROKE,
			fill=FILL
		)

		for segmentCopy in (segment.Copy(), copy(segment), deepcopy(segment)):
			self.assertIsInstance(segmentCopy, EllipticalSegment)
			self.assertIs(STROKE, segmentCopy.Stroke)
			self.assertIs(FILL, segmentCopy.Fill)
			self.assertTupleEqual((0, 1), segmentCopy.AxisDirection.ToTuple())


class PathEdges(Testcase):
	def test_Path_DrawableSegment(self) -> None:
		"""A drawable segment can't be an edge of a path; the error names it before the path copies anything."""
		line = LineSegment2D(Point2D(0, 0), Point2D(4, 0), stroke=STROKE)

		with self.assertRaises(TypeError) as context:
			Shapes.Path((line, ))

		self.assertEqual("An element of parameter 'segments' can't be an edge of a path.", str(context.exception))
		self.assertListEqual(
			[
				"Got type 'pyTooling.Cartesian2D.Drawing.LineSegment2D'.",
				"Build the path from geometric segments and draw it as a Drawing.Path."
			],
			context.exception.__notes__
		)
		self.assertIs(line, line.Start.Parent)
		self.assertIsNone(line.Parent)

	def test_DrawingPath_DrawableArc(self) -> None:
		arc = ArcSegment2D(Point2D(4, 0), Point2D(4, 4), height=1, stroke=STROKE)

		with self.assertRaises(TypeError) as context:
			Path((GeometricLineSegment2D(Point2D(0, 0), Point2D(4, 0)), arc), stroke=STROKE)

		self.assertEqual("An element of parameter 'segments' can't be an edge of a path.", str(context.exception))
		self.assertListEqual(
			[
				"Got type 'pyTooling.Cartesian2D.Drawing.ArcSegment2D'.",
				"Build the path from geometric segments and draw it as a Drawing.Path."
			],
			context.exception.__notes__
		)

	def test_DrawingPath_DrawableEllipticalArc(self) -> None:
		arc = EllipticalArcSegment2D(Point2D(4, 0), Point2D(0, 2), Point2D(0, 0), 4, 2, stroke=STROKE)

		with self.assertRaises(TypeError) as context:
			Path((arc, ), stroke=STROKE)

		self.assertEqual("An element of parameter 'segments' can't be an edge of a path.", str(context.exception))
		self.assertListEqual(
			[
				"Got type 'pyTooling.Cartesian2D.Drawing.EllipticalArcSegment2D'.",
				"Build the path from geometric segments and draw it as a Drawing.Path."
			],
			context.exception.__notes__
		)

	def test_AppendSegment_Drawable(self) -> None:
		path = Shapes.Path((GeometricLineSegment2D(Point2D(0, 0), Point2D(4, 0)), ))

		with self.assertRaises(TypeError) as context:
			path.AppendSegment(QuadraticBezierSegment2D(Point2D(4, 0), Point2D(6, 2), Point2D(4, 4)))

		self.assertEqual("Parameter 'segment' can't be an edge of a path.", str(context.exception))
		self.assertListEqual(
			[
				"Got type 'pyTooling.Cartesian2D.Drawing.QuadraticBezierSegment2D'.",
				"Build the path from geometric segments and draw it as a Drawing.Path."
			],
			context.exception.__notes__
		)
		self.assertEqual(1, len(path.Segments))

	def test_PrependSegment_Drawable(self) -> None:
		path = Shapes.Path((GeometricLineSegment2D(Point2D(0, 0), Point2D(4, 0)), ))

		with self.assertRaises(TypeError) as context:
			path.PrependSegment(CubicBezierSegment2D(Point2D(-4, 0), Point2D(-3, 2), Point2D(-1, 2), Point2D(0, 0)))

		self.assertEqual("Parameter 'segment' can't be an edge of a path.", str(context.exception))
		self.assertListEqual(
			[
				"Got type 'pyTooling.Cartesian2D.Drawing.CubicBezierSegment2D'.",
				"Build the path from geometric segments and draw it as a Drawing.Path."
			],
			context.exception.__notes__
		)
		self.assertEqual(1, len(path.Segments))

	def test_DrawingPath_GeometricSegments(self) -> None:
		path = Path(
			(
				GeometricLineSegment2D(Point2D(0, 0), Point2D(4, 0)),
				GeometricArcSegment2D(Point2D(4, 0), Point2D(4, 4), height=1)
			),
			stroke=STROKE
		)

		self.assertIs(STROKE, path.Stroke)
		self.assertIs(GeometricArcSegment2D, type(path.Segments[1]))


class ElementData(Testcase):
	def test_LineSegment(self) -> None:
		value = object()
		pairs = {"layer": 1}
		line =  LineSegment2D(Point2D(1, 2), Point2D(4, 6), stroke=STROKE, value=value, keyValuePairs=pairs)

		self.assertIs(value, line.Value)
		self.assertEqual(1, line["layer"])
		self.assertIsNot(pairs, line._dict)

	def test_LineSegment_keyValuePairsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = LineSegment2D(Point2D(1, 2), Point2D(4, 6), keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_LineSegment_Copy(self) -> None:
		value = [1, 2]
		line =  LineSegment2D(Point2D(1, 2), Point2D(4, 6), stroke=STROKE, value=value, keyValuePairs={"layer": 1})

		newLineSegment =          line.Copy()
		newLineSegment["layer"] = 2

		self.assertIs(LineSegment2D, type(newLineSegment))
		self.assertIs(value, newLineSegment.Value)
		self.assertEqual(1, line["layer"])
		self.assertEqual(2, newLineSegment["layer"])

	def test_ArcSegment_Copy(self) -> None:
		value = [1, 2]
		arc =   ArcSegment2D(Point2D(0, 0), Point2D(4, 0), height=1, value=value, keyValuePairs={"layer": 1})

		newArc =          arc.Copy()
		newArc["layer"] = 2

		self.assertIs(value, newArc.Value)
		self.assertEqual(1, arc["layer"])
		self.assertEqual(2, newArc["layer"])

	def test_CubicBezierSegment_Copy(self) -> None:
		value = [1, 2]
		curve = CubicBezierSegment2D(
			Point2D(0, 0), Point2D(0, 4), Point2D(4, 4), Point2D(4, 0),
			value=value,
			keyValuePairs={"layer": 1}
		)

		newCurve =          curve.Copy()
		newCurve["layer"] = 2

		self.assertIs(value, newCurve.Value)
		self.assertEqual(1, curve["layer"])
		self.assertEqual(2, newCurve["layer"])

	def test_Polygon(self) -> None:
		value =   object()
		pairs =   {"layer": 1}
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), fill=FILL, value=value, keyValuePairs=pairs)

		self.assertIs(value, polygon.Value)
		self.assertEqual(1, polygon["layer"])
		self.assertIsNot(pairs, polygon._dict)

	def test_Polygon_keyValuePairsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Polygon_Copy(self) -> None:
		value =   [1, 2]
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(2, 3)), fill=FILL, value=value, keyValuePairs={"layer": 1})

		newPolygon =          polygon.Copy()
		newPolygon["layer"] = 2

		self.assertIs(Polygon, type(newPolygon))
		self.assertIs(value, newPolygon.Value)
		self.assertEqual(1, polygon["layer"])
		self.assertEqual(2, newPolygon["layer"])

	def test_Trapezium(self) -> None:
		value = object()
		pairs = {"layer": 1}
		trapezium = Trapezium(
			Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3),
			fill=FILL,
			value=value,
			keyValuePairs=pairs
		)

		self.assertIs(value, trapezium.Value)
		self.assertEqual(1, trapezium["layer"])
		self.assertIsNot(pairs, trapezium._dict)

	def test_Trapezium_keyValuePairsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Trapezium(Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3), keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Trapezium_Copy(self) -> None:
		value =     [1, 2]
		trapezium = Trapezium(
			Point2D(1, 1), Point2D(3, 1), Point2D(4, 3), Point2D(0, 3),
			fill=FILL,
			value=value,
			keyValuePairs={"layer": 1}
		)

		newTrapezium =          trapezium.Copy()
		newTrapezium["layer"] = 2

		self.assertIs(Trapezium, type(newTrapezium))
		self.assertIs(value, newTrapezium.Value)
		self.assertEqual(1, trapezium["layer"])
		self.assertEqual(2, newTrapezium["layer"])

	def test_Rectangle(self) -> None:
		value = object()
		pairs = {"layer": 1}
		rectangle = Rectangle(
			Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2),
			fill=FILL,
			value=value,
			keyValuePairs=pairs
		)

		self.assertIs(value, rectangle.Value)
		self.assertEqual(1, rectangle["layer"])
		self.assertIsNot(pairs, rectangle._dict)

	def test_Rectangle_keyValuePairsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2), keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Rectangle_Copy(self) -> None:
		value =     [1, 2]
		rectangle = Rectangle(
			Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2),
			fill=FILL,
			value=value,
			keyValuePairs={"layer": 1}
		)

		newRectangle =          rectangle.Copy()
		newRectangle["layer"] = 2

		self.assertIs(Rectangle, type(newRectangle))
		self.assertIs(value, newRectangle.Value)
		self.assertEqual(1, rectangle["layer"])
		self.assertEqual(2, newRectangle["layer"])

	def test_Square(self) -> None:
		value = object()
		pairs = {"layer": 1}
		square = Square(
			Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2),
			fill=FILL,
			value=value,
			keyValuePairs=pairs
		)

		self.assertIs(value, square.Value)
		self.assertEqual(1, square["layer"])
		self.assertIsNot(pairs, square._dict)

	def test_Square_keyValuePairsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Square(Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2), keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Square_Copy(self) -> None:
		value =  [1, 2]
		square = Square(
			Point2D(0, 0), Point2D(2, 0), Point2D(2, 2), Point2D(0, 2),
			fill=FILL,
			value=value,
			keyValuePairs={"layer": 1}
		)

		newSquare =          square.Copy()
		newSquare["layer"] = 2

		self.assertIs(Square, type(newSquare))
		self.assertIs(value, newSquare.Value)
		self.assertEqual(1, square["layer"])
		self.assertEqual(2, newSquare["layer"])

	def test_Circle(self) -> None:
		value =  object()
		pairs =  {"layer": 1}
		circle = Circle(Point2D(1, 2), 3, fill=FILL, value=value, keyValuePairs=pairs)

		self.assertIs(value, circle.Value)
		self.assertEqual(1, circle["layer"])
		self.assertIsNot(pairs, circle._dict)

	def test_Circle_keyValuePairsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Circle(Point2D(1, 2), 3, keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Circle_Copy(self) -> None:
		value =  [1, 2]
		circle = Circle(Point2D(1, 2), 3, fill=FILL, value=value, keyValuePairs={"layer": 1})

		newCircle =          circle.Copy()
		newCircle["layer"] = 2

		self.assertIs(Circle, type(newCircle))
		self.assertIs(value, newCircle.Value)
		self.assertEqual(1, circle["layer"])
		self.assertEqual(2, newCircle["layer"])

	def test_Text(self) -> None:
		value = object()
		pairs = {"pin": "clock"}
		text =  Text(Point2D(0, 0), "clock", fill=FILL, value=value, keyValuePairs=pairs)

		self.assertIs(value, text.Value)
		self.assertEqual("clock", text["pin"])
		self.assertIsNot(pairs, text._dict)

	def test_Text_keyValuePairsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Text(Point2D(0, 0), "clock", keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Text_Copy(self) -> None:
		value = [1, 2]
		text =  Text(Point2D(0, 0), "clock", fill=FILL, value=value, keyValuePairs={"layer": 1})

		newText =          text.Copy()
		newText["layer"] = 2

		self.assertIs(Text, type(newText))
		self.assertIs(value, newText.Value)
		self.assertEqual(1, text["layer"])
		self.assertEqual(2, newText["layer"])


	def test_Ellipse_Copy(self) -> None:
		value =   [1, 2]
		ellipse = Ellipse(Point2D(1, 2), 3, 2, fill=FILL, value=value, keyValuePairs={"layer": 1})

		newEllipse =          ellipse.Copy()
		newEllipse["layer"] = 2

		self.assertIs(value, newEllipse.Value)
		self.assertEqual(1, ellipse["layer"])
		self.assertEqual(2, newEllipse["layer"])

	def test_Path_Copy(self) -> None:
		value = [1, 2]
		path =  Path(TRIANGLE, closed=True, fill=FILL, value=value, keyValuePairs={"layer": 1})

		newPath =          path.Copy()
		newPath["layer"] = 2

		self.assertIs(value, newPath.Value)
		self.assertEqual(1, path["layer"])
		self.assertEqual(2, newPath["layer"])

	def test_Polyline_Copy(self) -> None:
		value =    [1, 2]
		polyline = Polyline((Point2D(0, 0), Point2D(4, 0)), stroke=STROKE, value=value, keyValuePairs={"layer": 1})

		newPolyline =          polyline.Copy()
		newPolyline["layer"] = 2

		self.assertIs(value, newPolyline.Value)
		self.assertEqual(1, polyline["layer"])
		self.assertEqual(2, newPolyline["layer"])

MONOSPACE = Font("monospace", 10)
"""A 10 point monospace font: a character is 6 points wide, a line 10 points high, the next baseline 12 points below."""


class Texts(Testcase):
	def test_Text(self) -> None:
		position = Point2D(10, 20)
		text =     Text(position, "Hello", font=MONOSPACE, fill=FILL)

		self.assertIsNot(position, text.Position)
		self.assertIs(text, text.Position.Parent)
		self.assertTupleEqual((10, 20), text.Position.ToTuple())
		self.assertEqual("Hello", text.Content)
		self.assertTupleEqual(("Hello", ), text.Lines)
		self.assertEqual(1, text.LineCount)
		self.assertIs(MONOSPACE, text.Font)
		self.assertIs(FILL, text.Fill)
		self.assertIsNone(text.Stroke)

	def test_Text_Default(self) -> None:
		text = Text(Point2D(0, 0), "Hello")

		self.assertEqual(Font("sans-serif", 10), text.Font)
		self.assertIs(TextAlignment.Left, text.Alignment)
		self.assertIs(VerticalAnchor.Baseline, text.Anchor)
		self.assertEqual(1.2, text.LineHeight)
		self.assertEqual(Fill(RGBAColor(0, 0, 0)), text.Fill)
		self.assertIsNone(text.Stroke)

	def test_Text_FillNone(self) -> None:
		"""An explicit ``None`` makes the glyphs transparent."""
		text = Text(Point2D(0, 0), "Hello", fill=None)

		self.assertIsNone(text.Fill)

	def test_Text_MultiLine(self) -> None:
		text = Text(Point2D(0, 0), "clock\nreset\n")

		self.assertTupleEqual(("clock", "reset", ""), text.Lines)
		self.assertEqual(3, text.LineCount)

	def test_Text_copyPoints(self) -> None:
		position = Point2D(10, 20)
		text =     Text(position, "Hello", copyPoints=False)

		self.assertIs(position, text.Position)
		self.assertIs(text, position.Parent)

	def test_Text_PositionOwned(self) -> None:
		position = Point2D(10, 20)
		_ =        Text(position, "Hello", copyPoints=False)

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = Text(position, "World", copyPoints=False)

		self.assertEqual("Point is owned by another element already.", str(context.exception))
		self.assertListEqual(
			["Got point (10, 20) owned by Text((10, 20), 'Hello').", "Use 'copyPoints=True' to copy the point."],
			context.exception.__notes__
		)
		self.assertEqual("Parameter 'position' is owned by another element.", str(context.exception.__cause__))

	def test_Text_PositionNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Text(None, "Hello")

		self.assertEqual("Parameter 'position' is None.", str(context.exception))

	def test_Text_PositionTuple(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Text((1, 2), "Hello")

		self.assertEqual("Parameter 'position' is not of type 'Point2D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_Text_ContentNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Text(Point2D(0, 0), None)

		self.assertEqual("Parameter 'content' is None.", str(context.exception))

	def test_Text_ContentInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Text(Point2D(0, 0), 42)

		self.assertEqual("Parameter 'content' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Text_copyPointsNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Text(Point2D(0, 0), "Hello", copyPoints=None)

		self.assertEqual("Parameter 'copyPoints' is None.", str(context.exception))

	def test_Text_copyPointsInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Text(Point2D(0, 0), "Hello", copyPoints=1)

		self.assertEqual("Parameter 'copyPoints' is not of type 'bool'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Text_FontNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Text(Point2D(0, 0), "Hello", font=None)

		self.assertEqual("Parameter 'font' is None.", str(context.exception))

	def test_Text_FontStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Text(Point2D(0, 0), "Hello", font="monospace")

		self.assertEqual("Parameter 'font' is not of type 'Font'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Text_AlignmentNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Text(Point2D(0, 0), "Hello", alignment=None)

		self.assertEqual("Parameter 'alignment' is None.", str(context.exception))

	def test_Text_AlignmentAlignment2D(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Text(Point2D(0, 0), "Hello", alignment=Alignment2D.MinX)

		self.assertEqual("Parameter 'alignment' is not of type 'TextAlignment'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Alignment2D'."], context.exception.__notes__)

	def test_Text_AnchorNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Text(Point2D(0, 0), "Hello", anchor=None)

		self.assertEqual("Parameter 'anchor' is None.", str(context.exception))

	def test_Text_AnchorAlignment(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Text(Point2D(0, 0), "Hello", anchor=TextAlignment.Center)

		self.assertEqual("Parameter 'anchor' is not of type 'VerticalAnchor'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Drawing.TextAlignment'."], context.exception.__notes__)

	def test_Text_LineHeightNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Text(Point2D(0, 0), "Hello", lineHeight=None)

		self.assertEqual("Parameter 'lineHeight' is None.", str(context.exception))

	def test_Text_LineHeightStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Text(Point2D(0, 0), "Hello", lineHeight="1.2")

		self.assertEqual("Parameter 'lineHeight' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Text_LineHeightZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Text(Point2D(0, 0), "Hello", lineHeight=0)

		self.assertEqual("Parameter 'lineHeight' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '0'."], context.exception.__notes__)

	def test_Text_FillColor(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Text(Point2D(0, 0), "Hello", fill=RGBAColor(0, 0, 0))

		self.assertEqual("Parameter 'fill' is not of type 'Fill'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Drawing.RGBAColor'."], context.exception.__notes__)

	def test_Text_Parent(self) -> None:
		group = Group2D()
		text =  Text(Point2D(0, 0), "Hello", parent=group)

		self.assertIs(group, text.Parent)
		self.assertTupleEqual((text, ), group.Children)

	def test_Text_ParentInt(self) -> None:
		"""A wrong parent leaves the given position free."""
		position = Point2D(0, 0)

		with self.assertRaises(TypeError) as context:
			_ = Text(position, "Hello", copyPoints=False, parent=1)

		self.assertEqual("Parameter 'parent' is not of type 'Group2D' or 'Canvas2D'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertIsNone(position.Parent)

	def test_Text_FailingCheck(self) -> None:
		"""A failing check leaves nothing registered."""
		group = Group2D()

		with self.assertRaises(ValueError):
			_ = Text(Point2D(0, 0), "Hello", lineHeight=-1, parent=group)

		self.assertTupleEqual((), group.Children)


class TextProperties(Testcase):
	def test_Content(self) -> None:
		text = Text(Point2D(0, 0), "Hello", font=MONOSPACE, anchor=VerticalAnchor.Top)

		text.Content = "clock\nreset\nenable"

		self.assertEqual("clock\nreset\nenable", text.Content)
		self.assertTupleEqual(("clock", "reset", "enable"), text.Lines)
		self.assertEqual(3, text.LineCount)
		self.assertTrue(isclose(36, text.BoundingBox.Width))
		self.assertTrue(isclose(34, text.BoundingBox.Height))

	def test_Content_Empty(self) -> None:
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE)

		text.Content = ""

		self.assertTupleEqual(("", ), text.Lines)
		self.assertEqual(1, text.LineCount)
		self.assertEqual(BoundingBox2D(10, 18, 10, 28), text.BoundingBox)

	def test_Content_None(self) -> None:
		text = Text(Point2D(0, 0), "Hello")

		with self.assertRaises(ValueError) as context:
			text.Content = None

		self.assertEqual("Parameter 'content' is None.", str(context.exception))
		self.assertEqual("Hello", text.Content)

	def test_Content_Int(self) -> None:
		text = Text(Point2D(0, 0), "Hello")

		with self.assertRaises(TypeError) as context:
			text.Content = 42

		self.assertEqual("Parameter 'content' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
		self.assertEqual("Hello", text.Content)

	def test_Font(self) -> None:
		text = Text(Point2D(10, 20), "Hello")
		font = Font("monospace", 20)

		text.Font = font

		self.assertIs(font, text.Font)
		self.assertEqual(BoundingBox2D(10, 16, 70, 36), text.BoundingBox)

	def test_Font_None(self) -> None:
		text = Text(Point2D(0, 0), "Hello", font=MONOSPACE)

		with self.assertRaises(ValueError) as context:
			text.Font = None

		self.assertEqual("Parameter 'font' is None.", str(context.exception))
		self.assertIs(MONOSPACE, text.Font)

	def test_Font_Str(self) -> None:
		text = Text(Point2D(0, 0), "Hello", font=MONOSPACE)

		with self.assertRaises(TypeError) as context:
			text.Font = "monospace"

		self.assertEqual("Parameter 'font' is not of type 'Font'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertIs(MONOSPACE, text.Font)

	def test_Alignment(self) -> None:
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE)

		text.Alignment = TextAlignment.Right

		self.assertIs(TextAlignment.Right, text.Alignment)
		self.assertEqual(BoundingBox2D(-20, 18, 10, 28), text.BoundingBox)

	def test_Alignment_None(self) -> None:
		text = Text(Point2D(0, 0), "Hello")

		with self.assertRaises(ValueError) as context:
			text.Alignment = None

		self.assertEqual("Parameter 'alignment' is None.", str(context.exception))
		self.assertIs(TextAlignment.Left, text.Alignment)

	def test_Alignment_Alignment2D(self) -> None:
		text = Text(Point2D(0, 0), "Hello")

		with self.assertRaises(TypeError) as context:
			text.Alignment = Alignment2D.MinX

		self.assertEqual("Parameter 'alignment' is not of type 'TextAlignment'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Alignment2D'."], context.exception.__notes__)
		self.assertIs(TextAlignment.Left, text.Alignment)

	def test_Anchor(self) -> None:
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE)

		text.Anchor = VerticalAnchor.Bottom

		self.assertIs(VerticalAnchor.Bottom, text.Anchor)
		self.assertEqual(BoundingBox2D(10, 20, 40, 30), text.BoundingBox)

	def test_Anchor_None(self) -> None:
		text = Text(Point2D(0, 0), "Hello")

		with self.assertRaises(ValueError) as context:
			text.Anchor = None

		self.assertEqual("Parameter 'anchor' is None.", str(context.exception))
		self.assertIs(VerticalAnchor.Baseline, text.Anchor)

	def test_Anchor_Alignment(self) -> None:
		text = Text(Point2D(0, 0), "Hello")

		with self.assertRaises(TypeError) as context:
			text.Anchor = TextAlignment.Center

		self.assertEqual("Parameter 'anchor' is not of type 'VerticalAnchor'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Drawing.TextAlignment'."], context.exception.__notes__)
		self.assertIs(VerticalAnchor.Baseline, text.Anchor)

	def test_LineHeight(self) -> None:
		text = Text(Point2D(0, 0), "ab\nab", font=MONOSPACE, anchor=VerticalAnchor.Top)

		text.LineHeight = 2

		self.assertEqual(2, text.LineHeight)
		self.assertTrue(isclose(30, text.BoundingBox.Height))

	def test_LineHeight_None(self) -> None:
		text = Text(Point2D(0, 0), "Hello")

		with self.assertRaises(ValueError) as context:
			text.LineHeight = None

		self.assertEqual("Parameter 'lineHeight' is None.", str(context.exception))
		self.assertEqual(1.2, text.LineHeight)

	def test_LineHeight_Str(self) -> None:
		text = Text(Point2D(0, 0), "Hello")

		with self.assertRaises(TypeError) as context:
			text.LineHeight = "1.2"

		self.assertEqual("Parameter 'lineHeight' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)
		self.assertEqual(1.2, text.LineHeight)

	def test_LineHeight_Zero(self) -> None:
		text = Text(Point2D(0, 0), "Hello")

		with self.assertRaises(ValueError) as context:
			text.LineHeight = 0

		self.assertEqual("Parameter 'lineHeight' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '0'."], context.exception.__notes__)
		self.assertEqual(1.2, text.LineHeight)

	def test_Fill(self) -> None:
		text = Text(Point2D(0, 0), "Hello")

		text.Fill = FILL

		self.assertIs(FILL, text.Fill)

	def test_Fill_None(self) -> None:
		text = Text(Point2D(0, 0), "Hello")

		text.Fill = None

		self.assertIsNone(text.Fill)

	def test_Copy(self) -> None:
		"""A copy keeps the assigned values."""
		text = Text(Point2D(10, 20), "Hello")

		text.Content =    "a\nb"
		text.Font =       MONOSPACE
		text.Alignment =  TextAlignment.Center
		text.Anchor =     VerticalAnchor.Middle
		text.LineHeight = 1.5
		text.Fill =       None

		for newText in (text.Copy(), copy(text), deepcopy(text)):
			self.assertEqual("a\nb", newText.Content)
			self.assertIs(MONOSPACE, newText.Font)
			self.assertIs(TextAlignment.Center, newText.Alignment)
			self.assertIs(VerticalAnchor.Middle, newText.Anchor)
			self.assertEqual(1.5, newText.LineHeight)
			self.assertIsNone(newText.Fill)
			self.assertEqual(text.BoundingBox, newText.BoundingBox)


class TextBounds(Testcase):
	def test_Baseline(self) -> None:
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE)

		self.assertEqual(BoundingBox2D(10, 18, 40, 28), text.BoundingBox)

	def test_Top(self) -> None:
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE, anchor=VerticalAnchor.Top)

		self.assertEqual(BoundingBox2D(10, 10, 40, 20), text.BoundingBox)

	def test_Middle(self) -> None:
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE, anchor=VerticalAnchor.Middle)

		self.assertEqual(BoundingBox2D(10, 15, 40, 25), text.BoundingBox)

	def test_Bottom(self) -> None:
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE, anchor=VerticalAnchor.Bottom)

		self.assertEqual(BoundingBox2D(10, 20, 40, 30), text.BoundingBox)

	def test_Center(self) -> None:
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE, alignment=TextAlignment.Center)

		self.assertEqual(BoundingBox2D(-5, 18, 25, 28), text.BoundingBox)

	def test_Right(self) -> None:
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE, alignment=TextAlignment.Right)

		self.assertEqual(BoundingBox2D(-20, 18, 10, 28), text.BoundingBox)

	def test_MultiLine(self) -> None:
		"""The longest line sets the width; each further line adds the line height."""
		text = Text(Point2D(0, 0), "a\nabcd\nab", font=MONOSPACE, anchor=VerticalAnchor.Top)

		box = text.BoundingBox

		self.assertTrue(isclose(24, box.Width))
		self.assertTrue(isclose(34, box.Height))
		self.assertEqual(0, box.MaxY)

	def test_MultiLine_Baseline(self) -> None:
		"""The baseline of the first line is at the position."""
		text = Text(Point2D(0, 0), "ab\nab", font=MONOSPACE)

		box = text.BoundingBox

		self.assertTrue(isclose(8, box.MaxY))
		self.assertTrue(isclose(-14, box.MinY))

	def test_LineHeight(self) -> None:
		text = Text(Point2D(0, 0), "ab\nab", font=MONOSPACE, anchor=VerticalAnchor.Top, lineHeight=2)

		self.assertTrue(isclose(30, text.BoundingBox.Height))

	def test_CharacterWidth(self) -> None:
		text = Text(Point2D(0, 0), "Hello", font=Font("sans-serif", 10, characterWidth=0.5))

		self.assertTrue(isclose(25, text.BoundingBox.Width))

	def test_Empty(self) -> None:
		text = Text(Point2D(10, 20), "", font=MONOSPACE)

		self.assertEqual(BoundingBox2D(10, 18, 10, 28), text.BoundingBox)

	def test_CanvasDown(self) -> None:
		"""On a canvas with the y-axis pointing down, the top of a text has its smallest y-coordinate."""
		canvas = Canvas2D(YAxisDirection.Down)
		text =   Text(Point2D(10, 20), "Hello", font=MONOSPACE, parent=canvas)

		self.assertEqual(BoundingBox2D(10, 12, 40, 22), text.BoundingBox)

	def test_CanvasDown_Top(self) -> None:
		canvas = Canvas2D(YAxisDirection.Down)
		group =  Group2D(parent=canvas)
		text =   Text(Point2D(10, 20), "a\nb", font=MONOSPACE, anchor=VerticalAnchor.Top, parent=group)

		self.assertEqual(BoundingBox2D(10, 20, 16, 42), text.BoundingBox)

	def test_CanvasUp(self) -> None:
		canvas = Canvas2D(YAxisDirection.Up)
		text =   Text(Point2D(10, 20), "Hello", font=MONOSPACE, anchor=VerticalAnchor.Top, parent=canvas)

		self.assertEqual(BoundingBox2D(10, 10, 40, 20), text.BoundingBox)

	def test_CanvasMirror(self) -> None:
		"""Flipping the canvas keeps the text where it is drawn."""
		canvas = Canvas2D(YAxisDirection.Down, Size2D(100, 100))
		text =   Text(Point2D(10, 20), "Hello", font=MONOSPACE, anchor=VerticalAnchor.Top, parent=canvas)

		canvas.Mirror()

		self.assertEqual(BoundingBox2D(10, 70, 40, 80), text.BoundingBox)
		self.assertEqual(80, canvas.Top(text))

	def test_Group(self) -> None:
		group = Group2D(Offset2D(100, 0))
		text =  Text(Point2D(10, 20), "Hello", font=MONOSPACE, parent=group)

		self.assertEqual(BoundingBox2D(10, 18, 40, 28), text.BoundingBox)
		self.assertEqual(BoundingBox2D(110, 18, 140, 28), text.AbsoluteBoundingBox)
		self.assertEqual(BoundingBox2D(110, 18, 140, 28), group.BoundingBox)


class TextTransformations(Testcase):
	def test_Move(self) -> None:
		text = Text(Point2D(10, 20), "Hello")

		text.Move(Offset2D(1, 2))

		self.assertTupleEqual((11, 22), text.Position.ToTuple())

	def test_Move_Chaining(self) -> None:
		"""Move and the Flip methods return the text, so calls can be chained."""
		text = Text(Point2D(10, 20), "Hello")

		self.assertIs(text, text.Move(Offset2D(1, 2)).FlipX().FlipY())

	def test_Move_None(self) -> None:
		text = Text(Point2D(10, 20), "Hello")

		with self.assertRaises(ValueError) as context:
			text.Move(None)

		self.assertEqual("Parameter 'offset' is None.", str(context.exception))

	def test_Move_Tuple(self) -> None:
		text = Text(Point2D(10, 20), "Hello")

		with self.assertRaises(TypeError) as context:
			text.Move((1, 2))

		self.assertEqual("Parameter 'offset' is not of type 'BaseVector2D'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_MirrorX(self) -> None:
		"""A text can't be mirrored: its glyphs would be mirror-written."""
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE)

		with self.assertRaises(InvalidOperationError) as context:
			_ = text.MirrorX(Alignment2D.MaxX)

		self.assertEqual("A text can't be mirrored, its glyphs would be mirror-written.", str(context.exception))
		self.assertListEqual(["Use 'FlipX()' to flip the text at a vertical axis."], context.exception.__notes__)
		self.assertTupleEqual((10, 20), text.Position.ToTuple())

	def test_MirrorY(self) -> None:
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE)

		with self.assertRaises(InvalidOperationError) as context:
			_ = text.MirrorY(Alignment2D.MaxY)

		self.assertEqual("A text can't be mirrored, its glyphs would be mirror-written.", str(context.exception))
		self.assertListEqual(["Use 'FlipY()' to flip the text at a horizontal axis."], context.exception.__notes__)
		self.assertTupleEqual((10, 20), text.Position.ToTuple())

	def test_FlipX(self) -> None:
		"""Flipping mirrors the position and swaps the alignment, so the box is the mirror image."""
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE)

		text.FlipX(Alignment2D.MaxX)

		self.assertTupleEqual((70, 20), text.Position.ToTuple())
		self.assertIs(TextAlignment.Right, text.Alignment)
		self.assertEqual(BoundingBox2D(40, 18, 70, 28), text.BoundingBox)
		self.assertTupleEqual(("Hello", ), text.Lines)

	def test_FlipX_Twice(self) -> None:
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE)

		text.FlipX(Alignment2D.MaxX).FlipX(Alignment2D.MinX)

		self.assertTupleEqual((10, 20), text.Position.ToTuple())
		self.assertIs(TextAlignment.Left, text.Alignment)

	def test_FlipX_Center(self) -> None:
		"""A centered text stays centered."""
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE, alignment=TextAlignment.Center)

		text.FlipX(offset=5)

		self.assertTupleEqual((20, 20), text.Position.ToTuple())
		self.assertIs(TextAlignment.Center, text.Alignment)

	def test_FlipX_AxisNone(self) -> None:
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE)

		with self.assertRaises(ValueError) as context:
			_ = text.FlipX(None)

		self.assertEqual("Parameter 'axis' is None.", str(context.exception))

	def test_FlipX_WrongAxis(self) -> None:
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE)

		with self.assertRaises(ValueError) as context:
			_ = text.FlipX(Alignment2D.MaxY)

		self.assertEqual(
			"Parameter 'axis' is not Alignment2D.MinX, Alignment2D.CenterX or Alignment2D.MaxX.",
			str(context.exception)
		)

	def test_FlipY(self) -> None:
		"""Flipping mirrors the position; the alignment and the anchor stay."""
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE)

		text.FlipY(Alignment2D.MaxY)

		self.assertTupleEqual((10, 36), text.Position.ToTuple())
		self.assertIs(TextAlignment.Left, text.Alignment)
		self.assertIs(VerticalAnchor.Baseline, text.Anchor)

	def test_FlipY_OffsetWrongType(self) -> None:
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE)

		with self.assertRaises(TypeError) as context:
			_ = text.FlipY(offset="1")

		self.assertEqual("Parameter 'offset' is not of type 'float' or 'int'.", str(context.exception))

	def test_Group_MirrorX(self) -> None:
		"""A group holding a text can't be mirrored; it is left unchanged."""
		group = Group2D(Offset2D(5, 0))
		text =  Text(Point2D(10, 20), "Hello", font=MONOSPACE, parent=group)

		with self.assertRaises(InvalidOperationError) as context:
			_ = group.MirrorX()

		self.assertEqual("Group2D holds a text, which can't be mirrored.", str(context.exception))
		self.assertTupleEqual((5, 0), group.Offset.ToTuple())
		self.assertTupleEqual((10, 20), text.Position.ToTuple())

	def test_Group_MirrorAt_Nested(self) -> None:
		outer = Group2D(Offset2D(5, 0))
		inner = Group2D(Offset2D(1, 1), parent=outer)
		_ =     Text(Point2D(10, 20), "Hello", font=MONOSPACE, parent=inner)

		with self.assertRaises(InvalidOperationError):
			_ = outer.MirrorAt(Line2D.FromPoints(Point2D(0, 0), Point2D(1, 1)))

		self.assertTupleEqual((5, 0), outer.Offset.ToTuple())

	def test_MirrorAt_Oblique(self) -> None:
		text = Text(Point2D(10, 20), "Hello", font=MONOSPACE)

		with self.assertRaises(InvalidOperationError) as context:
			_ = text.MirrorAt(Line2D.FromPoints(Point2D(0, 0), Point2D(1, 1)))

		self.assertListEqual(
			["Use 'FlipX()' or 'FlipY()' to flip the text at a vertical or horizontal axis."],
			context.exception.__notes__
		)
		self.assertTupleEqual((10, 20), text.Position.ToTuple())

	def test_AlignTo(self) -> None:
		box =  Rectangle(Point2D(0, 0), Point2D(40, 0), Point2D(40, 20), Point2D(0, 20))
		text = Text(Point2D(100, 100), "Hi", font=MONOSPACE, anchor=VerticalAnchor.Top)

		text.AlignTo(box, Alignment2D.MaxX)

		self.assertTupleEqual((28, 100), text.Position.ToTuple())

	def test_Copy(self) -> None:
		text = Text(
			Point2D(10, 20), "a\nb",
			font=MONOSPACE,
			alignment=TextAlignment.Right,
			anchor=VerticalAnchor.Top,
			lineHeight=1.5,
			stroke=STROKE,
			fill=FILL
		)

		newText = text.Copy()

		self.assertIs(Text, type(newText))
		self.assertIsNot(text.Position, newText.Position)
		self.assertIs(newText, newText.Position.Parent)
		self.assertTupleEqual((10, 20), newText.Position.ToTuple())
		self.assertEqual("a\nb", newText.Content)
		self.assertIs(MONOSPACE, newText.Font)
		self.assertIs(TextAlignment.Right, newText.Alignment)
		self.assertIs(VerticalAnchor.Top, newText.Anchor)
		self.assertEqual(1.5, newText.LineHeight)
		self.assertIs(STROKE, newText.Stroke)
		self.assertIs(FILL, newText.Fill)

	def test_Copy_copy(self) -> None:
		text = Text(Point2D(10, 20), "Hello", fill=FILL)

		newText = copy(text)

		self.assertIs(Text, type(newText))
		self.assertIsNot(text.Position, newText.Position)
		self.assertIs(FILL, newText.Fill)

	def test_repr(self) -> None:
		self.assertEqual("Text((10, 20), 'a\\nb')", repr(Text(Point2D(10, 20), "a\nb")))

	def test_str(self) -> None:
		self.assertEqual("a\nb", str(Text(Point2D(10, 20), "a\nb")))
