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
# Copyright 2027-2027 Patrick Lehmann - Boetzingen, Germany                                                            #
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
Unit tests for the patterns of :mod:`pyTooling.Cartesian2D.Drawing`: hatched, crosshatched and dotted fills.
"""
from pyTooling.Cartesian2D         import Point2D
from pyTooling.Cartesian2D.Drawing import ArrowMarker, Circle, CrossHatchFill, CurrentColor, DotFill, Fill, HatchFill, \
                                          PatternFill, RGBAColor, Text
from pyTooling.MetaClasses         import AbstractClassError
from pyTooling.Testing             import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


BLACK =  RGBAColor(0, 0, 0)
YELLOW = RGBAColor(255, 255, 0)


class Construction(Testcase):
	def test_PatternFill(self) -> None:
		with self.assertRaises(AbstractClassError):
			_ = PatternFill(BLACK)

	def test_HatchFill(self) -> None:
		fill = HatchFill(BLACK)

		self.assertIsInstance(fill, Fill)
		self.assertIs(BLACK, fill.Color)
		self.assertIsNone(fill.Background)
		self.assertEqual(4, fill.Distance)
		self.assertEqual(1, fill.LineWidth)
		self.assertEqual(45, fill.Angle)

	def test_HatchFill_Parameters(self) -> None:
		fill = HatchFill(CurrentColor(), background=YELLOW, distance=6, lineWidth=1.5, angle=90)

		self.assertIs(CurrentColor(), fill.Color)
		self.assertIs(YELLOW, fill.Background)
		self.assertEqual(6, fill.Distance)
		self.assertEqual(1.5, fill.LineWidth)
		self.assertEqual(90, fill.Angle)

	def test_CrossHatchFill(self) -> None:
		fill = CrossHatchFill(BLACK)

		self.assertIs(BLACK, fill.Color)
		self.assertIsNone(fill.Background)
		self.assertEqual(4, fill.Distance)
		self.assertEqual(1, fill.LineWidth)
		self.assertEqual(45, fill.Angle)

	def test_DotFill(self) -> None:
		fill = DotFill(BLACK)

		self.assertIs(BLACK, fill.Color)
		self.assertIsNone(fill.Background)
		self.assertEqual(4, fill.Distance)
		self.assertEqual(1, fill.Radius)
		self.assertEqual(45, fill.Angle)

	def test_DotFill_Parameters(self) -> None:
		"""Dots can touch each other."""
		fill = DotFill(BLACK, background=CurrentColor(), distance=6, radius=3, angle=0)

		self.assertIs(CurrentColor(), fill.Background)
		self.assertEqual(6, fill.Distance)
		self.assertEqual(3, fill.Radius)
		self.assertEqual(0, fill.Angle)

	def test_Angle(self) -> None:
		"""An angle is reduced to the smallest one giving the same pattern."""
		for angle, hatch, other in (
			(0,    0,   0),
			(90,   90,  0),
			(-30,  150, 60),
			(200,  20,  20),
			(-180, 0,   0)
		):
			with self.subTest(angle=angle):
				self.assertEqual(hatch, HatchFill(BLACK, angle=angle).Angle)
				self.assertEqual(other, CrossHatchFill(BLACK, angle=angle).Angle)
				self.assertEqual(other, DotFill(BLACK, angle=angle).Angle)

	def test_Readonly(self) -> None:
		with self.assertRaises(AttributeError):
			HatchFill(BLACK).Distance = 5


class Parameters(Testcase):
	def _Check(self, cls: type[PatternFill], name: str, value: object, exceptionType: type, *messages: str) -> None:
		with self.subTest(cls=cls.__name__, name=name, value=value):
			with self.assertRaises(exceptionType) as context:
				_ = cls(**{"color": BLACK, name: value})

			self.assertListEqual(list(messages), [str(context.exception), *getattr(context.exception, "__notes__", ())])

	def test_None(self) -> None:
		for cls, names in (
			(HatchFill,      ("color", "distance", "lineWidth", "angle")),
			(CrossHatchFill, ("color", "distance", "lineWidth", "angle")),
			(DotFill,        ("color", "distance", "radius", "angle"))
		):
			for name in names:
				self._Check(cls, name, None, ValueError, f"Parameter '{name}' is None.")

	def test_Colors(self) -> None:
		for name in ("color", "background"):
			self._Check(
				HatchFill, name, "red", TypeError, f"Parameter '{name}' is not of type 'Color'.", "Got type 'str'."
			)

	def test_Numbers(self) -> None:
		for cls, names in (
			(HatchFill, ("distance", "lineWidth", "angle")),
			(DotFill,   ("distance", "radius", "angle"))
		):
			for name in names:
				self._Check(
					cls, name, "1", TypeError, f"Parameter '{name}' is not of type 'float' or 'int'.", "Got type 'str'."
				)

	def test_NotPositive(self) -> None:
		for cls, names in (
			(HatchFill, ("distance", "lineWidth")),
			(DotFill,   ("distance", "radius"))
		):
			for name in names:
				self._Check(cls, name, 0, ValueError, f"Parameter '{name}' isn't positive.", "Got value '0'.")

	def test_NotFinite(self) -> None:
		for name in ("distance", "angle"):
			self._Check(
				HatchFill, name, float("inf"), ValueError, f"Parameter '{name}' isn't finite.", "Got value 'inf'."
			)
			self._Check(
				HatchFill, name, float("nan"), ValueError, f"Parameter '{name}' isn't finite.", "Got value 'nan'."
			)

	def test_LineWidth_Distance(self) -> None:
		for cls in (HatchFill, CrossHatchFill):
			self._Check(
				cls, "lineWidth", 4, ValueError,
				"Parameter 'lineWidth' isn't smaller than parameter 'distance'.",
				"Got line width '4' and distance '4.0'.",
				"Use 'Fill' for an area without gaps."
			)

	def test_Radius_Distance(self) -> None:
		self._Check(
			DotFill, "radius", 2.5, ValueError,
			"Parameter 'radius' is larger than half of parameter 'distance'.",
			"Got radius '2.5' and distance '4.0'.",
			"Use a larger distance, so the dots don't overlap."
		)


class Equality(Testcase):
	def test_Equal(self) -> None:
		for cls in (HatchFill, CrossHatchFill, DotFill):
			for background in (None, YELLOW, CurrentColor()):
				with self.subTest(cls=cls.__name__, background=background):
					first =  cls(BLACK, background=background, distance=5)
					second = cls(RGBAColor(0, 0, 0), background=background, distance=5.0)

					self.assertTrue(first == second)
					self.assertFalse(first != second)
					self.assertEqual(hash(first), hash(second))

	def test_Unequal(self) -> None:
		for cls, parameters in (
			(HatchFill, ({"background": YELLOW}, {"distance": 5}, {"lineWidth": 2}, {"angle": 0}, {"color": YELLOW})),
			(DotFill,   ({"background": YELLOW}, {"distance": 5}, {"radius": 2},    {"angle": 0}, {"color": YELLOW}))
		):
			for parameter in parameters:
				with self.subTest(cls=cls.__name__, parameter=parameter):
					first =  cls(BLACK)
					second = cls(**({"color": BLACK} | parameter))

					self.assertFalse(first == second)
					self.assertTrue(first != second)
					self.assertFalse(second == first)

	def test_OtherClass(self) -> None:
		"""Fills of different classes differ, also if all their values are equal."""
		fills = (Fill(BLACK), HatchFill(BLACK), CrossHatchFill(BLACK), DotFill(BLACK))
		for first in fills:
			for second in fills:
				with self.subTest(first=first, second=second):
					self.assertEqual(first is second, first == second)
					self.assertEqual(first is not second, first != second)

		self.assertEqual(4, len(set(fills)))

	def test_OtherType(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = HatchFill(BLACK) == BLACK

		self.assertEqual("Second operand is not supported by == operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'pyTooling.Cartesian2D.Drawing.RGBAColor'.", "Supported types for second operand: Fill"],
			context.exception.__notes__
		)


class Representation(Testcase):
	def test_HatchFill(self) -> None:
		self.assertEqual(
			"HatchFill(RGBAColor(0, 0, 0, 1.0), distance=4.0, lineWidth=1.0, angle=45.0)", repr(HatchFill(BLACK))
		)

	def test_CrossHatchFill(self) -> None:
		self.assertEqual(
			"CrossHatchFill(CurrentColor(), background=RGBAColor(255, 255, 0, 1.0), distance=4.0, lineWidth=1.0, angle=45.0)",
			repr(CrossHatchFill(CurrentColor(), background=YELLOW))
		)

	def test_DotFill(self) -> None:
		self.assertEqual(
			"DotFill(CurrentColor(), background=RGBAColor(255, 255, 0, 1.0), distance=4.0, radius=1.0, angle=45.0)",
			repr(DotFill(CurrentColor(), background=YELLOW))
		)


class Consumers(Testcase):
	def test_Shape(self) -> None:
		fill =   HatchFill(BLACK)
		circle = Circle(Point2D(0, 0), 5, fill=fill)

		self.assertIs(fill, circle.Fill)
		self.assertIs(fill, circle.Copy().Fill)

	def test_Marker(self) -> None:
		fill = HatchFill(BLACK)

		self.assertIs(fill, ArrowMarker(fill=fill).Fill)

	def test_Text(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Text(Point2D(0, 0), "text", fill=HatchFill(BLACK))

		self.assertEqual("Parameter 'fill' is a pattern.", str(context.exception))
		self.assertListEqual(
			["Got type 'pyTooling.Cartesian2D.Drawing.HatchFill'.", "Use 'Fill' for a text."], context.exception.__notes__
		)

	def test_Text_Setter(self) -> None:
		text = Text(Point2D(0, 0), "text", fill=None)
		with self.assertRaises(TypeError) as context:
			text.Fill = DotFill(BLACK)

		self.assertEqual("Parameter 'fill' is a pattern.", str(context.exception))
		self.assertListEqual(
			["Got type 'pyTooling.Cartesian2D.Drawing.DotFill'.", "Use 'Fill' for a text."], context.exception.__notes__
		)
		self.assertIsNone(text.Fill)

	def test_Text_SetterType(self) -> None:
		text = Text(Point2D(0, 0), "text")
		with self.assertRaises(TypeError) as context:
			text.Fill = BLACK

		self.assertEqual("Parameter 'fill' is not of type 'Fill'.", str(context.exception))

		text.Fill = None
		self.assertIsNone(text.Fill)
