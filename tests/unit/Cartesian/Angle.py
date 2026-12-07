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
Unit tests for :class:`pyTooling.Cartesian2D.Angle`: creation from degrees and radians, exact quarter turns, comparisons
and arithmetic.
"""
from copy                  import copy, deepcopy
from math                  import cos, degrees, inf, nan, pi, radians, sin, tan
from operator              import index

from pyTooling.Cartesian2D import Angle
from pyTooling.Testing     import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Instantiation(Testcase):
	def test_FromDegrees_int(self) -> None:
		angle = Angle.FromDegrees(90)

		self.assertIs(Angle, type(angle))
		self.assertIs(int, type(angle.Degrees))
		self.assertEqual(90, angle.Degrees)
		self.assertEqual("90\u00b0", str(angle))
		self.assertEqual("Angle(degrees=90)", repr(angle))

	def test_FromDegrees_float(self) -> None:
		angle = Angle.FromDegrees(22.5)

		self.assertIs(float, type(angle.Degrees))
		self.assertEqual(22.5, angle.Degrees)
		self.assertEqual("22.5\u00b0", str(angle))
		self.assertEqual("Angle(degrees=22.5)", repr(angle))

	def test_FromRadians(self) -> None:
		angle = Angle.FromRadians(pi / 2)

		self.assertIs(Angle, type(angle))
		self.assertIs(float, type(angle.Degrees))
		self.assertEqual(90, angle.Degrees)
		self.assertEqual(pi / 2, angle.Radians)

	def test_FromRadians_int(self) -> None:
		angle = Angle.FromRadians(1)

		self.assertEqual(degrees(1), angle.Degrees)

	def test_Init_Degrees(self) -> None:
		angle = Angle(degrees=45)

		self.assertIs(int, type(angle.Degrees))
		self.assertEqual(45, angle.Degrees)

	def test_Init_Radians(self) -> None:
		angle = Angle(radians=pi)

		self.assertIs(float, type(angle.Degrees))
		self.assertEqual(180, angle.Degrees)
		self.assertEqual(Angle.FromRadians(pi), angle)

	def test_Init_Neither(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Angle()

		self.assertEqual("Neither parameter 'degrees' nor 'radians' is given.", str(context.exception))

	def test_Init_BothNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Angle(degrees=None, radians=None)

		self.assertEqual("Neither parameter 'degrees' nor 'radians' is given.", str(context.exception))

	def test_Init_Both(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Angle(degrees=90, radians=pi / 2)

		self.assertEqual("Parameters 'degrees' and 'radians' are both given.", str(context.exception))
		self.assertListEqual([f"Got degrees '90' and radians '{pi / 2}'."], context.exception.__notes__)

	def test_Init_Degrees_str(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Angle(degrees="90")

		self.assertEqual("Parameter 'degrees' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Init_Radians_NaN(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Angle(radians=nan)

		self.assertEqual("Parameter 'radians' is not finite.", str(context.exception))
		self.assertListEqual(["Got value 'nan'."], context.exception.__notes__)

	def test_Init_Positional(self) -> None:
		with self.assertRaises(TypeError):
			_ = Angle(45)

	def test_FromDegrees_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Angle.FromDegrees(None)

		self.assertEqual("Neither parameter 'degrees' nor 'radians' is given.", str(context.exception))

	def test_FromDegrees_str(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Angle.FromDegrees("90")

		self.assertEqual("Parameter 'degrees' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_FromDegrees_NaN(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Angle.FromDegrees(nan)

		self.assertEqual("Parameter 'degrees' is not finite.", str(context.exception))
		self.assertListEqual(["Got value 'nan'."], context.exception.__notes__)

	def test_FromDegrees_Infinity(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Angle.FromDegrees(-inf)

		self.assertEqual("Parameter 'degrees' is not finite.", str(context.exception))
		self.assertListEqual(["Got value '-inf'."], context.exception.__notes__)

	def test_FromRadians_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Angle.FromRadians(None)

		self.assertEqual("Neither parameter 'degrees' nor 'radians' is given.", str(context.exception))

	def test_FromRadians_str(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Angle.FromRadians("pi")

		self.assertEqual("Parameter 'radians' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_FromRadians_NaN(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Angle.FromRadians(nan)

		self.assertEqual("Parameter 'radians' is not finite.", str(context.exception))
		self.assertListEqual(["Got value 'nan'."], context.exception.__notes__)

	def test_FromRadians_Infinity(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Angle.FromRadians(inf)

		self.assertEqual("Parameter 'radians' is not finite.", str(context.exception))
		self.assertListEqual(["Got value 'inf'."], context.exception.__notes__)

	def test_Copy(self) -> None:
		angle = Angle.FromDegrees(30)

		for duplicate in (copy(angle), deepcopy(angle)):
			self.assertIs(Angle, type(duplicate))
			self.assertEqual(angle, duplicate)


class Properties(Testcase):
	def test_Degrees_ReadOnly(self) -> None:
		angle = Angle.FromDegrees(30)

		with self.assertRaises(AttributeError):
			angle.Degrees = 60

		self.assertEqual(30, angle.Degrees)

	def test_Radians(self) -> None:
		self.assertEqual(pi, Angle.FromDegrees(180).Radians)
		self.assertEqual(radians(30), Angle.FromDegrees(30).Radians)

	def test_Radians_ReadOnly(self) -> None:
		angle = Angle.FromDegrees(30)

		with self.assertRaises(AttributeError):
			angle.Radians = 1.0

	def test_SineAndCosine(self) -> None:
		angle = Angle.FromDegrees(30)

		self.assertEqual(sin(radians(30)), angle.Sine)
		self.assertEqual(cos(radians(30)), angle.Cosine)

	def test_QuarterTurns_FromDegrees(self) -> None:
		sines =   (0, 1, 0, -1)
		cosines = (1, 0, -1, 0)
		for quarters in range(-8, 9):
			with self.subTest(quarters=quarters):
				angle = Angle.FromDegrees(quarters * 90)

				self.assertIs(int, type(angle.Degrees))
				self.assertEqual(quarters * 90, angle.Degrees)
				self.assertIs(int, type(angle.Sine))
				self.assertIs(int, type(angle.Cosine))
				self.assertEqual(sines[quarters % 4], angle.Sine)
				self.assertEqual(cosines[quarters % 4], angle.Cosine)

	def test_QuarterTurns_FromRadians(self) -> None:
		sines =   (0, 1, 0, -1)
		cosines = (1, 0, -1, 0)
		for quarters in range(-8, 9):
			with self.subTest(quarters=quarters):
				angle = Angle.FromRadians(quarters * pi / 2)

				self.assertEqual(quarters * 90, angle.Degrees)
				self.assertIs(int, type(angle.Sine))
				self.assertIs(int, type(angle.Cosine))
				self.assertEqual(sines[quarters % 4], angle.Sine)
				self.assertEqual(cosines[quarters % 4], angle.Cosine)

	def test_QuarterTurns_Sum(self) -> None:
		total = Angle.FromDegrees(30) + Angle.FromDegrees(60)

		self.assertEqual(90, total.Degrees)
		self.assertIs(int, type(total.Sine))
		self.assertEqual(1, total.Sine)
		self.assertEqual(0, total.Cosine)


class Normalization(Testcase):
	def test_Normalized_int(self) -> None:
		for value, expected in (
			(0,    0),
			(359,  359),
			(360,  0),
			(450,  90),
			(720,  0),
			(-90,  270),
			(-360, 0),
			(-450, 270)
		):
			with self.subTest(degrees=value):
				normalized = Angle.FromDegrees(value).Normalized()

				self.assertIs(Angle, type(normalized))
				self.assertIs(int, type(normalized.Degrees))
				self.assertEqual(expected, normalized.Degrees)

	def test_Normalized_float(self) -> None:
		for value, expected in (
			(-90.5,  269.5),
			(360.0,  0.0),
			(-0.0,   0.0),
			(-1e-20, 0.0)
		):
			with self.subTest(degrees=value):
				normalized = Angle.FromDegrees(value).Normalized()

				self.assertIs(float, type(normalized.Degrees))
				self.assertEqual(expected, normalized.Degrees)

	def test_Normalized_NewObject(self) -> None:
		angle = Angle.FromDegrees(-90)

		normalized = angle.Normalized()

		self.assertIsNot(angle, normalized)
		self.assertEqual(-90, angle.Degrees)


class Comparison(Testcase):
	def test_Equal(self) -> None:
		self.assertTrue(Angle.FromDegrees(90) == Angle.FromDegrees(90))
		self.assertTrue(Angle.FromDegrees(90) == Angle.FromDegrees(90.0))
		self.assertTrue(Angle.FromDegrees(90) == Angle.FromRadians(pi / 2))
		self.assertFalse(Angle.FromDegrees(90) == Angle.FromDegrees(91))

	def test_Equal_FullTurn(self) -> None:
		self.assertFalse(Angle.FromDegrees(360) == Angle.FromDegrees(0))
		self.assertTrue(Angle.FromDegrees(360).Normalized() == Angle.FromDegrees(0))

	def test_Equal_int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Angle.FromDegrees(90) == 90

		self.assertEqual("Second operand is not supported by == operator.", str(context.exception))
		self.assertListEqual(["Got type 'int'.", "Supported types for second operand: Angle"], context.exception.__notes__)

	def test_NotEqual(self) -> None:
		self.assertTrue(Angle.FromDegrees(90) != Angle.FromDegrees(91))
		self.assertFalse(Angle.FromDegrees(90) != Angle.FromDegrees(90.0))

	def test_NotEqual_float(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Angle.FromDegrees(90) != 90.0

		self.assertEqual("Second operand is not supported by != operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'float'.", "Supported types for second operand: Angle"],
			context.exception.__notes__
		)

	def test_LessThan(self) -> None:
		self.assertTrue(Angle.FromDegrees(-90) < Angle.FromDegrees(0))
		self.assertFalse(Angle.FromDegrees(0) < Angle.FromDegrees(0))

	def test_LessThan_int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Angle.FromDegrees(90) < 90

		self.assertEqual("Second operand is not supported by < operator.", str(context.exception))
		self.assertListEqual(["Got type 'int'.", "Supported types for second operand: Angle"], context.exception.__notes__)

	def test_LessEqual(self) -> None:
		self.assertTrue(Angle.FromDegrees(0) <= Angle.FromDegrees(0.0))
		self.assertFalse(Angle.FromDegrees(1) <= Angle.FromDegrees(0))

	def test_LessEqual_int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Angle.FromDegrees(90) <= 90

		self.assertEqual("Second operand is not supported by <= operator.", str(context.exception))
		self.assertListEqual(["Got type 'int'.", "Supported types for second operand: Angle"], context.exception.__notes__)

	def test_GreaterThan(self) -> None:
		self.assertTrue(Angle.FromDegrees(360) > Angle.FromDegrees(0))
		self.assertFalse(Angle.FromDegrees(0) > Angle.FromDegrees(0))

	def test_GreaterThan_int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Angle.FromDegrees(90) > 90

		self.assertEqual("Second operand is not supported by > operator.", str(context.exception))
		self.assertListEqual(["Got type 'int'.", "Supported types for second operand: Angle"], context.exception.__notes__)

	def test_GreaterEqual(self) -> None:
		self.assertTrue(Angle.FromDegrees(0.0) >= Angle.FromDegrees(0))
		self.assertFalse(Angle.FromDegrees(-1) >= Angle.FromDegrees(0))

	def test_GreaterEqual_int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Angle.FromDegrees(90) >= 90

		self.assertEqual("Second operand is not supported by >= operator.", str(context.exception))
		self.assertListEqual(["Got type 'int'.", "Supported types for second operand: Angle"], context.exception.__notes__)

	def test_Sorted(self) -> None:
		angles = sorted((Angle.FromDegrees(90), Angle.FromDegrees(-45), Angle.FromDegrees(0)))

		self.assertListEqual([-45, 0, 90], [angle.Degrees for angle in angles])

	def test_Hash(self) -> None:
		self.assertEqual(hash(Angle.FromDegrees(90)), hash(Angle.FromDegrees(90)))
		self.assertEqual(hash(Angle.FromDegrees(90)), hash(Angle.FromDegrees(90.0)))
		self.assertEqual(hash(Angle.FromDegrees(90)), hash(Angle.FromRadians(pi / 2)))

	def test_Hash_DictionaryKey(self) -> None:
		names = {Angle.FromDegrees(0): "east", Angle.FromDegrees(90): "north"}

		self.assertEqual("north", names[Angle.FromRadians(pi / 2)])
		self.assertEqual("east", names[Angle.FromDegrees(0.0)])
		self.assertNotIn(Angle.FromDegrees(360), names)

	def test_Hash_Set(self) -> None:
		angles = {Angle.FromDegrees(90), Angle.FromDegrees(90.0), Angle.FromDegrees(180)}

		self.assertEqual(2, len(angles))

	def test_Bool(self) -> None:
		self.assertFalse(Angle.FromDegrees(0))
		self.assertFalse(Angle.FromDegrees(-0.0))
		self.assertTrue(Angle.FromDegrees(1))
		self.assertTrue(Angle.FromDegrees(-0.5))

	def test_Bool_Tolerance(self) -> None:
		self.assertFalse(Angle.FromDegrees(1e-9))
		self.assertFalse(Angle.FromDegrees(-1e-9))
		self.assertTrue(Angle.FromDegrees(2e-9))
		self.assertTrue(Angle.FromDegrees(-2e-9))

	def test_Bool_RotationAndInverse(self) -> None:
		rest = Angle.FromDegrees(0.1) * 3 - Angle.FromDegrees(0.3)

		self.assertNotEqual(0, rest.Degrees)
		self.assertFalse(rest)
		self.assertFalse(rest == Angle.FromDegrees(0))
		self.assertTrue(rest.IsClose(Angle.FromDegrees(0)))


class Closeness(Testcase):
	def test_IsClose(self) -> None:
		computed = Angle.FromDegrees(0.1) * 3

		self.assertFalse(computed == Angle.FromDegrees(0.3))
		self.assertTrue(computed.IsClose(Angle.FromDegrees(0.3)))
		self.assertFalse(computed.IsClose(Angle.FromDegrees(0.30001)))

	def test_IsClose_FullTurn(self) -> None:
		self.assertFalse(Angle.FromDegrees(360).IsClose(Angle.FromDegrees(0)))

	def test_IsClose_Tolerances(self) -> None:
		angle = Angle.FromDegrees(100)

		self.assertTrue(angle.IsClose(Angle.FromDegrees(101), relTol=0.01))
		self.assertFalse(angle.IsClose(Angle.FromDegrees(102), relTol=0.01))
		self.assertTrue(angle.IsClose(Angle.FromDegrees(101), relTol=0, absTol=1))
		self.assertFalse(angle.IsClose(Angle.FromDegrees(100.5), relTol=0, absTol=0))

	def test_IsClose_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Angle.FromDegrees(90).IsClose(None)

		self.assertEqual("Parameter 'other' is None.", str(context.exception))

	def test_IsClose_float(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Angle.FromDegrees(90).IsClose(90.0)

		self.assertEqual("Parameter 'other' is not of type 'Angle'.", str(context.exception))
		self.assertListEqual(["Got type 'float'."], context.exception.__notes__)

	def test_IsClose_RelTolNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Angle.FromDegrees(90).IsClose(Angle.FromDegrees(90), relTol=None)

		self.assertEqual("Parameter 'relTol' is None.", str(context.exception))

	def test_IsClose_RelTolStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Angle.FromDegrees(90).IsClose(Angle.FromDegrees(90), relTol="0.1")

		self.assertEqual("Parameter 'relTol' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_IsClose_RelTolNegative(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Angle.FromDegrees(90).IsClose(Angle.FromDegrees(90), relTol=-0.1)

		self.assertEqual("Parameter 'relTol' is negative.", str(context.exception))
		self.assertListEqual(["Got value '-0.1'."], context.exception.__notes__)

	def test_IsClose_AbsTolNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Angle.FromDegrees(90).IsClose(Angle.FromDegrees(90), absTol=None)

		self.assertEqual("Parameter 'absTol' is None.", str(context.exception))

	def test_IsClose_AbsTolStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Angle.FromDegrees(90).IsClose(Angle.FromDegrees(90), absTol="1")

		self.assertEqual("Parameter 'absTol' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_IsClose_AbsTolNegative(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Angle.FromDegrees(90).IsClose(Angle.FromDegrees(90), absTol=-1)

		self.assertEqual("Parameter 'absTol' is negative.", str(context.exception))
		self.assertListEqual(["Got value '-1'."], context.exception.__notes__)


class Arithmetic(Testcase):
	def test_Negate(self) -> None:
		negated = -Angle.FromDegrees(30)

		self.assertIs(Angle, type(negated))
		self.assertEqual(-30, negated.Degrees)

	def test_Positive(self) -> None:
		angle = Angle.FromDegrees(30)

		self.assertIs(angle, +angle)

	def test_Absolute(self) -> None:
		absolute = abs(Angle.FromDegrees(-30))

		self.assertIs(Angle, type(absolute))
		self.assertEqual(30, absolute.Degrees)

	def test_Plus(self) -> None:
		result = Angle.FromDegrees(30) + Angle.FromDegrees(45)

		self.assertIs(Angle, type(result))
		self.assertEqual(75, result.Degrees)

	def test_Plus_int(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Angle.FromDegrees(30) + 45

		self.assertEqual("Second operand is not supported by + operator.", str(context.exception))
		self.assertListEqual(["Got type 'int'.", "Supported types for second operand: Angle"], context.exception.__notes__)

	def test_Minus(self) -> None:
		result = Angle.FromDegrees(30) - Angle.FromDegrees(45)

		self.assertIs(Angle, type(result))
		self.assertEqual(-15, result.Degrees)

	def test_Minus_float(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Angle.FromDegrees(30) - 45.0

		self.assertEqual("Second operand is not supported by - operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'float'.", "Supported types for second operand: Angle"],
			context.exception.__notes__
		)

	def test_InplacePlus(self) -> None:
		angle =    Angle.FromDegrees(30)
		original = angle

		angle += Angle.FromDegrees(60)

		self.assertIsNot(original, angle)
		self.assertEqual(30, original.Degrees)
		self.assertEqual(90, angle.Degrees)

	def test_Multiply(self) -> None:
		angle = Angle.FromDegrees(30)

		for product in (angle * 3, 3 * angle):
			self.assertIs(Angle, type(product))
			self.assertEqual(90, product.Degrees)

	def test_Multiply_float(self) -> None:
		angle = Angle.FromDegrees(30)

		for product in (angle * 0.5, 0.5 * angle):
			self.assertEqual(15.0, product.Degrees)

	def test_Multiply_str(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Angle.FromDegrees(30) * "3"

		self.assertEqual("Second operand is not supported by * operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'str'.", "Supported types for second operand: float, int"],
			context.exception.__notes__
		)

	def test_Multiply_Angle(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Angle.FromDegrees(30) * Angle.FromDegrees(2)

		self.assertEqual("Second operand is not supported by * operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'pyTooling.Cartesian2D.Angle'.", "Supported types for second operand: float, int"],
			context.exception.__notes__
		)

	def test_RightMultiply_str(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = "3" * Angle.FromDegrees(30)

		self.assertEqual("First operand is not supported by * operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'str'.", "Supported types for first operand: float, int"],
			context.exception.__notes__
		)

	def test_Multiply_Infinity(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Angle.FromDegrees(30) * inf

		self.assertEqual("Parameter 'degrees' is not finite.", str(context.exception))
		self.assertListEqual(["Got value 'inf'."], context.exception.__notes__)

	def test_Divide_Number(self) -> None:
		quotient = Angle.FromDegrees(90) / 4

		self.assertIs(Angle, type(quotient))
		self.assertEqual(22.5, quotient.Degrees)

	def test_Divide_Angle(self) -> None:
		ratio = Angle.FromDegrees(270) / Angle.FromDegrees(90)

		self.assertIs(float, type(ratio))
		self.assertEqual(3.0, ratio)

	def test_Divide_str(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Angle.FromDegrees(90) / "2"

		self.assertEqual("Second operand is not supported by / operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'str'.", "Supported types for second operand: Angle, float, int"],
			context.exception.__notes__
		)

	def test_Divide_Zero(self) -> None:
		with self.assertRaises(ZeroDivisionError):
			_ = Angle.FromDegrees(90) / 0

		with self.assertRaises(ZeroDivisionError):
			_ = Angle.FromDegrees(90) / Angle.FromDegrees(0)


class NotANumber(Testcase):
	def test_MathFunctions(self) -> None:
		angle = Angle.FromDegrees(90)

		for function in (sin, cos, tan, radians, degrees):
			with self.subTest(function=function.__name__):
				with self.assertRaises(TypeError):
					_ = function(angle)

	def test_Conversions(self) -> None:
		angle = Angle.FromDegrees(90)

		for conversion in (float, int, index, round):
			with self.subTest(conversion=conversion.__name__):
				with self.assertRaises(TypeError):
					_ = conversion(angle)

	def test_NumberOperands(self) -> None:
		angle = Angle.FromDegrees(90)

		with self.assertRaises(TypeError):
			_ = 1 + angle

		with self.assertRaises(TypeError):
			_ = 1 / angle
