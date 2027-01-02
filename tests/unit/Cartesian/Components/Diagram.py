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
# Copyright 2026-2027 Patrick Lehmann - Boetzingen, Germany                                                            #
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
Unit tests for :mod:`pyTooling.Cartesian2D.Components.Diagram`.
"""
from typing                                     import Any, ClassVar, Optional as Nullable

from pyTooling.Cartesian2D                      import AlreadyOwnedError, Offset2D, Point2D, Size2D
from pyTooling.Cartesian2D.Drawing              import Circle, CurrentColor, Fill, Font, LineSegment2D, Polyline, \
                                                       RGBAColor, Rectangle, Stroke, Text, TextAlignment, \
                                                       VerticalAnchor
from pyTooling.Cartesian2D.Groups               import Canvas2D, Group2D, YAxisDirection
from pyTooling.Cartesian2D.Render.SVG           import SVGRenderer
from pyTooling.Cartesian2D.Components           import Component
from pyTooling.Cartesian2D.Components.Diagram   import Axis, AxisCrossing, AxisLengthError, AxisSide, Category, \
                                                       CategoryAxis, CategoryNotFoundError, DiagramBox, \
                                                       DuplicateAxisError, DuplicateCategoryIDError, EmptyAxisError, \
                                                       LegendOverlapWarning, LegendPosition, MissingAxisError, \
                                                       NumberAxis, Tick, TimeAxis, TimeUnit
from pyTooling.Cartesian2D.Components.Structure import Compartment, Member, StructureBox
from pyTooling.Cartesian2D.Components.Style     import DiagramStyle, TextStyle
from pyTooling.MetaClasses                      import AbstractClassError
from pyTooling.Testing                          import Testcase
from pyTooling.Warning                          import WarningCollector


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


# The font is 10 high and 5 wide, the padding is 6: labels of 4 characters need ticks with a distance of 32.
STYLE = DiagramStyle(
	Font("sans-serif", 10, characterWidth=0.5),
	smallFont=Font("sans-serif", 10, characterWidth=0.5),
	secondaryTickLength=2
)


class Ticks(Testcase):
	def test_Properties(self) -> None:
		tick = Tick(12.5, 60, "1:00")

		self.assertEqual(12.5, tick.Position)
		self.assertEqual(60, tick.Value)
		self.assertEqual("1:00", tick.Label)
		self.assertTrue(tick.IsPrimary)

	def test_Secondary(self) -> None:
		tick = Tick(2.5, 12)

		self.assertIsNone(tick.Label)
		self.assertFalse(tick.IsPrimary)

	def test_None(self) -> None:
		for name in ("position", "value"):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = Tick(**{"position": 1, "value": 1, "label": "1", name: None})

				self.assertEqual(f"Parameter '{name}' is None.", str(context.exception))

	def test_Type(self) -> None:
		for name, value, typeName in (
			("position", "1", "'float' or 'int'"),
			("value",    "1", "'float' or 'int'"),
			("label",    1,   "'str'")
		):
			with self.subTest(name=name):
				with self.assertRaises(TypeError) as context:
					_ = Tick(**{"position": 1, "value": 1, "label": "1", name: value})

				self.assertEqual(f"Parameter '{name}' is not of type {typeName}.", str(context.exception))


class AxisParameters(Testcase):
	def test_Axis(self) -> None:
		with self.assertRaises(AbstractClassError):
			_ = Axis(AxisSide.Top)

	def _CheckStyle(self, method: Any) -> None:
		"""
		Check that a method raises, if its parameter ``style`` isn't a style.

		:param method: The method.
		"""
		with self.assertRaises(ValueError) as context:
			method(None)

		self.assertEqual("Parameter 'style' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			method("bold")

		self.assertEqual("Parameter 'style' is not of type 'DiagramStyle'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)


class TimeUnits(Testcase):
	def test_Members(self) -> None:
		self.assertEqual(
			[("ms", 0.001), ("s", 1), ("min", 60), ("h", 3600), ("d", 86400)],
			[(unit.Symbol, unit.InSeconds) for unit in TimeUnit]
		)
		self.assertEqual([0, 1, 2, 3, 4], [unit.value for unit in TimeUnit])


class TimeAxes(AxisParameters):
	@staticmethod
	def _PrimaryTicks(begin: float, end: float, length: float, unit: Nullable[TimeUnit] = None) -> list[Tick]:
		"""
		Compute the primary ticks of a time axis.

		:param begin:  Time at the left end in seconds.
		:param end:    Time at the right end in seconds.
		:param length: Length of the axis.
		:param unit:   Optional, unit of the labels.
		:returns:      The primary ticks.
		"""
		return [tick for tick in TimeAxis(begin, end, length, unit=unit).ComputeTicks(STYLE) if tick.IsPrimary]

	def _Labels(self, begin: float, end: float, length: float, unit: Nullable[TimeUnit] = None) -> list[str]:
		"""
		Compute the labels of a time axis.

		:param begin:  Time at the left end in seconds.
		:param end:    Time at the right end in seconds.
		:param length: Length of the axis.
		:param unit:   Optional, unit of the labels.
		:returns:      The labels.
		"""
		return [tick.Label for tick in self._PrimaryTicks(begin, end, length, unit)]

	def test_Properties(self) -> None:
		axis = TimeAxis(10, 70.5, 200, title="time", unit=TimeUnit.Seconds, side=AxisSide.Bottom)

		self.assertEqual(10, axis.Begin)
		self.assertEqual(70.5, axis.End)
		self.assertEqual(200, axis.Length)
		self.assertEqual("time", axis.Title)
		self.assertIs(TimeUnit.Seconds, axis.TimeUnit)
		self.assertEqual("s", axis.Unit)
		self.assertIs(AxisSide.Bottom, axis.Side)

	def test_Defaults(self) -> None:
		axis = TimeAxis(0, 60, 200)

		self.assertIsNone(axis.Title)
		self.assertIsNone(axis.TimeUnit)
		self.assertIs(AxisSide.Top, axis.Side)

	def test_BothSides(self) -> None:
		axis = TimeAxis(0, 60, 200, side=AxisSide.Top | AxisSide.Bottom)

		self.assertIn(AxisSide.Top, axis.Side)
		self.assertIn(AxisSide.Bottom, axis.Side)
		self.assertEqual(TimeAxis(0, 60, 200).ComputeThickness(STYLE), axis.ComputeThickness(STYLE))

	def test_Unit(self) -> None:
		"""Without a unit, it follows from the form of the labels."""
		self.assertEqual("m:ss", TimeAxis(0, 3599, 200).Unit)
		self.assertEqual("h:mm:ss", TimeAxis(0, 3600, 200).Unit)
		self.assertEqual("h:mm:ss", TimeAxis(-3600, 0, 200).Unit)
		self.assertEqual("min", TimeAxis(0, 3600, 200, unit=TimeUnit.Minutes).Unit)

	def test_Caption(self) -> None:
		"""The unit is behind the title. Without a title, only a chosen unit is drawn."""
		self.assertEqual("runtime in m:ss", TimeAxis(0, 60, 200, title="runtime")._Caption())
		self.assertEqual("runtime in s", TimeAxis(0, 60, 200, title="runtime", unit=TimeUnit.Seconds)._Caption())
		self.assertEqual("s", TimeAxis(0, 60, 200, unit=TimeUnit.Seconds)._Caption())
		self.assertIsNone(TimeAxis(0, 60, 200)._Caption())

	def test_Position(self) -> None:
		axis = TimeAxis(10, 60, 200)

		self.assertEqual(0, axis.Position(10))
		self.assertEqual(100, axis.Position(35))
		self.assertEqual(200, axis.Position(60))
		self.assertEqual(-40, axis.Position(0))
		self.assertEqual(240, axis.Position(70))

	def test_Position_Vertical(self) -> None:
		"""A vertical axis begins at its lower end, while the coordinates are counted from the upper side."""
		axis = TimeAxis(10, 60, 200, side=AxisSide.Left)

		self.assertFalse(axis.IsHorizontal)
		self.assertTrue(TimeAxis(10, 60, 200).IsHorizontal)
		self.assertEqual(200, axis.Position(10))
		self.assertEqual(100, axis.Position(35))
		self.assertEqual(0, axis.Position(60))
		self.assertEqual(240, axis.Position(0))

	def test_Position_Parameter(self) -> None:
		axis = TimeAxis(0, 60, 200)

		with self.assertRaises(ValueError) as context:
			_ = axis.Position(None)

		self.assertEqual("Parameter 'value' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = axis.Position("1:00")

		self.assertEqual("Parameter 'value' is not of type 'float' or 'int'.", str(context.exception))

	def test_Ticks(self) -> None:
		ticks = self._PrimaryTicks(0, 150, 100)

		self.assertEqual([0, 60, 120], [tick.Value for tick in ticks])
		self.assertEqual([0, 40, 80], [tick.Position for tick in ticks])
		self.assertEqual(["0:00", "1:00", "2:00"], [tick.Label for tick in ticks])

	def test_Ticks_Steps(self) -> None:
		"""
		The distance grows in round steps with the range of the axis. Labels of 4, 5, 7, 8 and 10
		characters need a distance of 32, 37, 47, 52 and 62.
		"""
		for end, length, step in (
			(9,       321, 1),
			(9,       320, 1),
			(9,       287, 2),
			(60,      320, 10),
			(60,      150, 15),
			(60,      75,  30),
			(600,     370, 60),
			(600,     369, 120),
			(3000,    370, 300),
			(3000,    185, 600),
			(3600,    188, 900),
			(3600,    187, 1800),
			(14400,   188, 3600),
			(14400,   187, 7200),
			(86400,   312, 14400),
			(86400,   208, 21600),
			(86400,   104, 43200),
			(4320000, 155, 1728000)
		):
			with self.subTest(end=end, length=length):
				ticks = self._PrimaryTicks(0, end, length)

				self.assertEqual(step, ticks[1].Value - ticks[0].Value)
				self.assertEqual(end // step + 1, len(ticks))

	def test_Ticks_Overlap(self) -> None:
		"""No label comes closer to its neighbor than two paddings, whatever the range and length are."""
		for unit in (None, *TimeUnit):
			for end in (0.004, 0.7, 1, 42, 599, 3599, 3600, 80000, 1000000):
				for length in (50, 333, 1000):
					with self.subTest(unit=unit, end=end, length=length):
						ticks = self._PrimaryTicks(0, end, length, unit)
						for left, right in zip(ticks, ticks[1:]):
							distance = max((len(left.Label) + len(right.Label)) * 2.5 + 12, 30)
							self.assertGreaterEqual(right.Position - left.Position, distance - 1e-6)

	def test_Ticks_Secondary(self) -> None:
		"""Each distance of the primary ticks has its own one of the secondary ticks, and each primary tick is hit."""
		for primary, secondary in (
			(0.1, 0.02), (0.2, 0.05), (0.5, 0.1), (1, 0.2), (2, 0.5), (5, 1), (10, 2), (15, 5), (30, 10), (60, 10), (120, 30),
			(300, 60), (600, 120), (900, 300), (1800, 600), (3600, 600), (7200, 1800), (14400, 3600), (21600, 3600),
			(43200, 7200), (86400, 21600), (172800, 43200), (432000, 86400), (864000, 172800)
		):
			with self.subTest(primary=primary):
				label =  TimeAxis(0, 3 * primary, 1)._FormatLabel(3 * primary, 1 if primary < 1 else 0)
				length = 3 * max(30, len(label) * 5 + 12) + 0.001
				ticks =  TimeAxis(0, 3 * primary, length).ComputeTicks(STYLE)
				count =  round(primary / secondary)

				self.assertEqual(3 * count + 1, len(ticks))
				for index, tick in enumerate(ticks):
					self.assertAlmostEqual(index * secondary, tick.Value)
					self.assertEqual(index % count == 0, tick.IsPrimary)

	def test_Ticks_SecondaryDistance(self) -> None:
		"""Secondary ticks closer than 4 points are left out: 6 of them are between two primary ticks with 30 points."""
		style = DiagramStyle(Font("sans-serif", 2, characterWidth=0.5), secondaryTickLength=2)

		self.assertEqual(19, len(TimeAxis(0, 180, 90).ComputeTicks(style)))

	def test_Ticks_NoSecondary(self) -> None:
		"""By default, a style has no secondary ticks."""
		style = DiagramStyle(STYLE.Font)

		self.assertEqual([True] * 7, [tick.IsPrimary for tick in TimeAxis(0, 60, 250).ComputeTicks(style)])

	def test_Ticks_Unit(self) -> None:
		"""The labels are plain numbers, which are round in the unit, while the values are in seconds."""
		for begin, end, length, unit, labels in (
			(0,   0.003,  120, TimeUnit.Milliseconds, ["0", "1", "2", "3"]),
			(0,   300,    120, TimeUnit.Seconds,      ["0", "100", "200", "300"]),
			(0,   600,    80,  TimeUnit.Minutes,      ["0", "5", "10"]),
			(0,   90,     100, TimeUnit.Minutes,      ["0.0", "0.5", "1.0", "1.5"]),
			(-60, 60,     80,  TimeUnit.Minutes,      ["-1", "0", "1"]),
			(0,   93600,  90,  TimeUnit.Hours,        ["0", "10", "20"]),
			(0,   864000, 100, TimeUnit.Days,         ["0", "5", "10"])
		):
			with self.subTest(unit=unit, end=end):
				ticks = self._PrimaryTicks(begin, end, length, unit)

				self.assertEqual(labels, [tick.Label for tick in ticks])
				for tick in ticks:
					self.assertAlmostEqual(float(tick.Label) * unit.InSeconds, tick.Value)

	def test_Ticks_Subsecond(self) -> None:
		self.assertEqual(["0:00.0", "0:00.1", "0:00.2", "0:00.3"], self._Labels(0, 0.3, 200))
		self.assertEqual(["0:00.00", "0:00.05", "0:00.10"], self._Labels(0, 0.12, 120))
		self.assertEqual(["0:00.0", "0:00.5", "0:01.0", "0:01.5"], self._Labels(0, 1.6, 160))
		self.assertEqual(["0:00.000000", "0:00.000001", "0:00.000002"], self._Labels(0, 2e-6, 150))

	def test_Ticks_Begin(self) -> None:
		"""The ticks are round values, even if the begin of the axis isn't."""
		self.assertEqual(["1:20", "1:30", "1:40"], self._Labels(75, 105, 120))
		self.assertEqual(["-1:00", "-0:30", "0:00", "0:30"], self._Labels(-60, 45, 150))

	def test_Ticks_Hours(self) -> None:
		"""An axis reaching one hour has the hour in each of its labels."""
		self.assertEqual(["0:00", "15:00", "30:00", "45:00"], self._Labels(0, 3599, 180))
		self.assertEqual(["0:00:00", "0:30:00", "1:00:00"], self._Labels(0, 3600, 120))
		self.assertEqual(["0:00:00", "24:00:00", "48:00:00"], self._Labels(0, 172800, 110))

	def test_Ticks_Short(self) -> None:
		"""An axis without room for two labels has at most one."""
		self.assertEqual(["0:00"], self._Labels(0, 7, 3))
		self.assertEqual([], self._Labels(12.2, 12.8, 20))

	def test_Ticks_Vertical(self) -> None:
		"""The height of the font and two paddings, which are 22, decide about the distance of a vertical axis' ticks."""
		for length, step in (
			(132, 10),
			(131, 15),
			(88,  15),
			(87,  30)
		):
			with self.subTest(length=length):
				ticks = TimeAxis(0, 60, length, side=AxisSide.Left).ComputeTicks(DiagramStyle(STYLE.Font, smallFont=STYLE.Font))

				self.assertEqual(list(range(0, 61, step)), [tick.Value for tick in ticks])
				self.assertEqual(length, ticks[0].Position)
				self.assertEqual(0, ticks[-1].Position)

	def test_Ticks_Style(self) -> None:
		self._CheckStyle(TimeAxis(0, 60, 200).ComputeTicks)

	def test_Thickness(self) -> None:
		"""The longer ticks count, and a title or a chosen unit needs a second line."""
		self.assertEqual(16, TimeAxis(0, 60, 200).ComputeThickness(STYLE))
		self.assertEqual(29, TimeAxis(0, 60, 200, title="time").ComputeThickness(STYLE))
		self.assertEqual(29, TimeAxis(0, 60, 200, unit=TimeUnit.Seconds).ComputeThickness(STYLE))

		for primary, secondary in (
			(7, 2),
			(0, 7)
		):
			style = DiagramStyle(STYLE.Font, smallFont=STYLE.Font, primaryTickLength=primary, secondaryTickLength=secondary)
			self.assertEqual(19, TimeAxis(0, 60, 200).ComputeThickness(style))

	def test_Thickness_Vertical(self) -> None:
		"""The longest label of 4 characters needs 20. The title is beside it at the distance of a padding."""
		self.assertEqual(26, TimeAxis(0, 60, 200, side=AxisSide.Left).ComputeThickness(STYLE))
		self.assertEqual(42, TimeAxis(0, 60, 200, title="time", side=AxisSide.Left).ComputeThickness(STYLE))

	def test_Thickness_Style(self) -> None:
		self._CheckStyle(TimeAxis(0, 60, 200).ComputeThickness)

	def test_None(self) -> None:
		for name in ("begin", "end", "length", "side", "hasGrid", "crossing"):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = TimeAxis(**{"begin": 0, "end": 60, "length": 200, name: None})

				self.assertEqual(f"Parameter '{name}' is None.", str(context.exception))

	def test_Type(self) -> None:
		for name, value, typeName in (
			("begin",    "0",    "'float' or 'int'"),
			("end",      "60",   "'float' or 'int'"),
			("length",   "200",  "'float' or 'int'"),
			("title",    1,      "'str'"),
			("unit",     "min",  "'TimeUnit'"),
			("side",     "top",  "'AxisSide'"),
			("hasGrid",  1,      "'bool'"),
			("crossing", "zero", "'AxisCrossing'")
		):
			with self.subTest(name=name):
				with self.assertRaises(TypeError) as context:
					_ = TimeAxis(**{"begin": 0, "end": 60, "length": 200, name: value})

				self.assertEqual(f"Parameter '{name}' is not of type {typeName}.", str(context.exception))

	def test_Value(self) -> None:
		for name, value, message in (
			("begin",  float("-inf"),                "Parameter 'begin' isn't finite."),
			("end",    float("nan"),                 "Parameter 'end' isn't finite."),
			("length", float("inf"),                 "Parameter 'length' isn't finite."),
			("end",    0,                            "Parameter 'end' isn't greater than parameter 'begin'."),
			("length", 0,                            "Parameter 'length' isn't positive."),
			("title",  "",                           "Parameter 'title' is empty."),
			("side",   AxisSide(0),                  "Parameter 'side' is neither horizontal nor vertical."),
			("side",   AxisSide.Left | AxisSide.Top, "Parameter 'side' is neither horizontal nor vertical.")
		):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = TimeAxis(**{"begin": 0, "end": 60, "length": 200, name: value})

				self.assertEqual(message, str(context.exception))


class NumberAxes(AxisParameters):
	@staticmethod
	def _Labels(begin: float, end: float, length: float = 200, side: AxisSide = AxisSide.Bottom) -> list[str]:
		"""
		Compute the labels of an axis.

		:param begin:  Number at the left or lower end.
		:param end:    Number at the right or upper end.
		:param length: Optional, length of the axis. Default: ``200``.
		:param side:   Optional, side of the axis. Default: ``AxisSide.Bottom``.
		:returns:      The labels.
		"""
		return [tick.Label for tick in NumberAxis(begin, end, length, side=side).ComputeTicks(STYLE) if tick.IsPrimary]

	def test_Defaults(self) -> None:
		axis = NumberAxis(0, 10, 100)

		self.assertEqual((0, 10, 100), (axis.Begin, axis.End, axis.Length))
		self.assertIs(AxisSide.Left, axis.Side)
		self.assertIsNone(axis.Title)
		self.assertIsNone(axis.Unit)
		self.assertIsNone(axis._Caption())

	def test_Caption(self) -> None:
		self.assertEqual("memory in MiB", NumberAxis(0, 10, 100, title="memory", unit="MiB")._Caption())
		self.assertEqual("MiB", NumberAxis(0, 10, 100, unit="MiB")._Caption())
		self.assertEqual("errors", NumberAxis(0, 10, 100, title="errors")._Caption())

	def test_Position(self) -> None:
		vertical =   NumberAxis(-20, 60, 200)
		horizontal = NumberAxis(-20, 60, 200, side=AxisSide.Top)

		self.assertEqual([200, 150, 0], [vertical.Position(value) for value in (-20, 0, 60)])
		self.assertEqual([0, 50, 200], [horizontal.Position(value) for value in (-20, 0, 60)])

	def test_Labels(self) -> None:
		for begin, end, labels in (
			(0,        5,          ["0", "1", "2", "3", "4", "5"]),
			(0,        1,          ["0.0", "0.2", "0.4", "0.6", "0.8", "1.0"]),
			(-0.3,     0.3,        ["-0.3", "-0.2", "-0.1", "0.0", "0.1", "0.2", "0.3"]),
			(-25,      25,         ["-20", "-10", "0", "10", "20"]),
			(0,        800000,     ["0", "200000", "400000", "600000", "800000"]),
			(0.001,    0.002,      ["0.0010", "0.0015", "0.0020"]),
			(10000000, 10000000.4, ["10000000.0", "10000000.2", "10000000.4"])
		):
			with self.subTest(begin=begin, end=end):
				self.assertEqual(labels, self._Labels(begin, end))
				self.assertEqual(0, NumberAxis(begin, end, 200).Exponent)

	def test_Exponent(self) -> None:
		"""Large and small numbers have a power of ten behind the title, and the labels are written without it."""
		for begin, end, exponent, caption, labels in (
			(0,    1e6,   6,   "size in 10⁶ B",   ["0.0", "0.2", "0.4", "0.6", "0.8", "1.0"]),
			(0,    2.5e7, 6,   "size in 10⁶ B",   ["0", "5", "10", "15", "20", "25"]),
			(-3e9, 0,     9,   "size in 10⁹ B",   ["-3.0", "-2.5", "-2.0", "-1.5", "-1.0", "-0.5", "0.0"]),
			(0,    3e15,  15,  "size in 10¹⁵ B",  ["0.0", "0.5", "1.0", "1.5", "2.0", "2.5", "3.0"]),
			(0,    2e-5,  -6,  "size in 10⁻⁶ B",  ["0", "5", "10", "15", "20"]),
			(0,    3e-9,  -9,  "size in 10⁻⁹ B",  ["0.0", "0.5", "1.0", "1.5", "2.0", "2.5", "3.0"]),
			(0,    3e-15, -15, "size in 10⁻¹⁵ B", ["0.0", "0.5", "1.0", "1.5", "2.0", "2.5", "3.0"])
		):
			with self.subTest(begin=begin, end=end):
				self.assertEqual(exponent, NumberAxis(begin, end, 200).Exponent)
				self.assertEqual(caption, NumberAxis(begin, end, 200, title="size", unit="B")._Caption())
				self.assertEqual(labels, self._Labels(begin, end))

	def test_Exponent_Caption(self) -> None:
		"""The power of ten is drawn also without a title or unit, as the labels are wrong without it."""
		self.assertEqual("size in 10⁶", NumberAxis(0, 2e6, 200, title="size")._Caption())
		self.assertEqual("10⁶ B", NumberAxis(0, 2e6, 200, unit="B")._Caption())
		self.assertEqual("10⁶", NumberAxis(0, 2e6, 200)._Caption())
		self.assertIsNone(NumberAxis(0, 2, 200)._Caption())

	def test_ThousandsSeparator(self) -> None:
		for separator, labels in (
			("",       ["0", "200000", "400000", "600000", "800000"]),
			("\u202F", ["0", "200\u202F000", "400\u202F000", "600\u202F000", "800\u202F000"]),
			(",",      ["0", "200,000", "400,000", "600,000", "800,000"])
		):
			with self.subTest(separator=separator):
				axis = NumberAxis(0, 800000, 250, thousandsSeparator=separator, side=AxisSide.Bottom)

				self.assertEqual(separator, axis.ThousandsSeparator)
				self.assertEqual(labels, [tick.Label for tick in axis.ComputeTicks(STYLE) if tick.IsPrimary])

		axis = NumberAxis.FromValues((-1234.5, ), 200, thousandsSeparator="'", style=STYLE)
		self.assertEqual("'", axis.ThousandsSeparator)
		self.assertIn("-1'000", [tick.Label for tick in axis.ComputeTicks(STYLE)])

	def test_Ticks_Exact(self) -> None:
		"""
		Python reads each label with the power of ten as the value of its tick, so neither of them has a rounding error.
		"""
		for exponent in range(-18, 19):
			scale = float(f"1e{exponent}")
			for begin, end in ((0, 1), (0, 2.7), (-3.3, 4.1), (7, 7.3), (-95, -12)):
				for length in (150, 400, 1000):
					with self.subTest(exponent=exponent, begin=begin, end=end, length=length):
						axis =  NumberAxis(begin * scale, end * scale, length)
						ticks = [tick for tick in axis.ComputeTicks(STYLE) if tick.IsPrimary]

						self.assertGreater(len(ticks), 1)
						for tick in ticks:
							self.assertEqual(tick.Value, float(f"{tick.Label}e{axis.Exponent}"))

	def test_Ticks_Vertical(self) -> None:
		"""A label needs 10 + 2 * 6 = 22 points, independent of its width."""
		self.assertEqual(["0", "100000", "200000"], self._Labels(0, 200000, 44, AxisSide.Left))
		self.assertEqual(["0", "200000"], self._Labels(0, 200000, 43, AxisSide.Left))

	def test_Thickness(self) -> None:
		"""The labels of 4 characters need 20, the ticks 4, and the gap between them 2. A title needs 10 and a padding."""
		self.assertEqual(26, NumberAxis(0, 2000, 100).ComputeThickness(STYLE))
		self.assertEqual(42, NumberAxis(0, 2000, 100, title="memory").ComputeThickness(STYLE))

	def test_FromValues(self) -> None:
		"""The range begins and ends at a tick, and encloses zero by default."""
		for values, hasZero, begin, end in (
			((812, 1540, 977), True,  0,   2000),
			((812, 1540, 977), False, 800, 1600),
			((-3, 12),         True,  -5,  15),
			((-3, -12),        True,  -15, 0),
			((20, 100),        True,  0,   100),
			((0.1, 0.3),       True,  0,   0.3),
			((0, ),            True,  0,   0.6),
			((8, 8),           True,  0,   8),
			((8, 8),           False, 4,   12),
			((-8, ),           False, -12, -4)
		):
			with self.subTest(values=values, hasZero=hasZero):
				axis =  NumberAxis.FromValues(values, 100, hasZero=hasZero, style=STYLE)
				ticks = [tick for tick in axis.ComputeTicks(STYLE) if tick.IsPrimary]

				self.assertEqual((begin, end), (axis.Begin, axis.End))
				self.assertEqual((begin, end), (ticks[0].Value, ticks[-1].Value))

	def test_FromValues_Properties(self) -> None:
		box =  DiagramBox()
		axis = NumberAxis.FromValues(
			iter((1, 2)), 100, title="size", unit="kB", side=AxisSide.Top, hasGrid=False, parent=box
		)

		self.assertEqual(("size", "kB"), (axis.Title, axis.Unit))
		self.assertEqual((AxisSide.Top, False, 100), (axis.Side, axis.HasGrid, axis.Length))
		self.assertIs(box, axis.Parent)
		self.assertIs(axis, box.TopAxis)

	def test_FromValues_Parameters(self) -> None:
		for name, value, error, message in (
			("values",  None,             ValueError, "Parameter 'values' is None."),
			("values",  5,                TypeError,  "Parameter 'values' is not iterable."),
			("values",  (),               ValueError, "Parameter 'values' is empty."),
			("values",  (1, None),        ValueError, "An element of parameter 'values' is None."),
			("values",  ("1", ),          TypeError,  "An element of parameter 'values' is not of type 'float' or 'int'."),
			("values",  (float("nan"), ), ValueError, "An element of parameter 'values' isn't finite."),
			("hasZero", None,             ValueError, "Parameter 'hasZero' is None."),
			("hasZero", 1,                TypeError,  "Parameter 'hasZero' is not of type 'bool'."),
			("style",   "bold",           TypeError,  "Parameter 'style' is not of type 'DiagramStyle'.")
		):
			with self.subTest(name=name, value=value):
				with self.assertRaises(error) as context:
					_ = NumberAxis.FromValues(**{"values": (1, 2), "length": 100, name: value})

				self.assertEqual(message, str(context.exception))

	def test_Parameters(self) -> None:
		signs = "has a digit, a minus sign or a decimal point."
		for name, value, error, message in (
			("begin",              None, ValueError, "Parameter 'begin' is None."),
			("end",                "9",  TypeError,  "Parameter 'end' is not of type 'float' or 'int'."),
			("unit",               5,    TypeError,  "Parameter 'unit' is not of type 'str'."),
			("unit",               "",   ValueError, "Parameter 'unit' is empty."),
			("thousandsSeparator", None, ValueError, "Parameter 'thousandsSeparator' is None."),
			("thousandsSeparator", 5,    TypeError,  "Parameter 'thousandsSeparator' is not of type 'str'."),
			("thousandsSeparator", ".",  ValueError, f"Parameter 'thousandsSeparator' {signs}")
		):
			with self.subTest(name=name, value=value):
				with self.assertRaises(error) as context:
					_ = NumberAxis(**{"begin": 0, "end": 10, "length": 100, name: value})

				self.assertEqual(message, str(context.exception))


class Categories(Testcase):
	def test_Defaults(self) -> None:
		category = Category("Build")

		self.assertEqual("Build", category.Name)
		self.assertEqual(0, category.Depth)
		self.assertIsNone(category.ID)
		self.assertIsNone(category.Identifier)
		self.assertIsNone(category.Style)
		self.assertIsNone(category.Parent)

	def test_Properties(self) -> None:
		axis =     CategoryAxis(20)
		style =    TextStyle(Font("serif", 8))
		category = Category("Build", depth=2, categoryID=("job", 5), identifier="job-5", style=style, parent=axis)

		self.assertEqual(2, category.Depth)
		self.assertEqual(("job", 5), category.ID)
		self.assertEqual("job-5", category.Identifier)
		self.assertIs(style, category.Style)
		self.assertIs(axis, category.Parent)

	def test_None(self) -> None:
		for name in ("name", "depth"):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = Category(**{"name": "Build", name: None})

				self.assertEqual(f"Parameter '{name}' is None.", str(context.exception))

	def test_Type(self) -> None:
		for name, value, message in (
			("name",       1,       "Parameter 'name' is not of type 'str'."),
			("depth",      "1",     "Parameter 'depth' is not of type 'int'."),
			("categoryID", ["job"], "Parameter 'categoryID' is not hashable."),
			("identifier", 5,       "Parameter 'identifier' is not of type 'str'."),
			("style",      "bold",  "Parameter 'style' is not of type 'TextStyle'."),
			("parent",     "axis",  "Parameter 'parent' is not of type 'CategoryAxis'.")
		):
			with self.subTest(name=name):
				with self.assertRaises(TypeError) as context:
					_ = Category(**{"name": "Build", name: value})

				self.assertEqual(message, str(context.exception))

	def test_Value(self) -> None:
		for name, value, message in (
			("name",  "", "Parameter 'name' is empty."),
			("depth", -1, "Parameter 'depth' is negative.")
		):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = Category(**{"name": "Build", name: value})

				self.assertEqual(message, str(context.exception))


class CategoryAxes(AxisParameters):
	def test_Defaults(self) -> None:
		axis = CategoryAxis(20)

		self.assertEqual(20, axis.CategorySize)
		self.assertEqual((), axis.Categories)
		self.assertEqual(0, axis.Length)
		self.assertIsNone(axis.Title)
		self.assertIs(AxisSide.Left, axis.Side)
		self.assertIsNone(axis.Unit)

	def test_Side(self) -> None:
		for side in (AxisSide.Right, AxisSide.Left | AxisSide.Right, AxisSide.Top, AxisSide.Top | AxisSide.Bottom):
			with self.subTest(side=side):
				self.assertEqual(side, CategoryAxis(20, side=side).Side)

		for side in (AxisSide(0), AxisSide.Left | AxisSide.Top):
			with self.subTest(side=side):
				with self.assertRaises(ValueError) as context:
					_ = CategoryAxis(20, side=side)

				self.assertEqual("Parameter 'side' is neither horizontal nor vertical.", str(context.exception))

	def test_Categories(self) -> None:
		"""Categories are given to the initializer, or are created with the axis as parent."""
		first =  Category("Build", categoryID="build")
		second = Category("Test")
		axis =   CategoryAxis(20, (first, second), title="job")
		third =  Category("Release", categoryID="release", parent=axis)

		self.assertEqual((first, second, third), axis.Categories)
		self.assertIs(axis, first.Parent)
		self.assertIs(axis, second.Parent)
		self.assertEqual(60, axis.Length)
		self.assertEqual("job", axis.Title)
		self.assertEqual(10, axis.Position("build"))
		self.assertEqual(50, axis.Position("release"))

	def test_Position_Parameter(self) -> None:
		axis = CategoryAxis(20, (Category("Build", categoryID="build"), ))

		with self.assertRaises(ValueError) as context:
			_ = axis.Position(None)

		self.assertEqual("Parameter 'categoryID' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = axis.Position(["build"])

		self.assertEqual("Parameter 'categoryID' is not hashable.", str(context.exception))

		with self.assertRaises(CategoryNotFoundError) as context:
			_ = axis.Position("Build")

		self.assertEqual("Axis has no category with this ID.", str(context.exception))
		self.assertEqual(["Got ID 'Build'."], context.exception.__notes__)

	def test_DuplicateID(self) -> None:
		axis = CategoryAxis(20, (Category("Build", categoryID=1), ))

		with self.assertRaises(DuplicateCategoryIDError) as context:
			_ = Category("Test", categoryID=1, parent=axis)

		self.assertEqual("Axis has a category with this ID already.", str(context.exception))
		self.assertEqual(["Got ID '1'."], context.exception.__notes__)
		self.assertEqual(1, len(axis.Categories))

	def test_AlreadyOwned(self) -> None:
		category = Category("Build")
		axis =     CategoryAxis(20, (category, ))

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = CategoryAxis(20, (category, ))

		self.assertEqual("Category is owned by an axis already.", str(context.exception))
		self.assertEqual(["Got category 'Build'."], context.exception.__notes__)
		self.assertIs(axis, category.Parent)

	def test_Thickness(self) -> None:
		"""The longest name, its indentation, the title, or a wider font decide. A character is 5 wide, a padding is 6."""
		wide = TextStyle(Font("sans-serif", 20, characterWidth=0.5))

		self.assertEqual(12, CategoryAxis(20).ComputeThickness(STYLE))
		self.assertEqual(37, CategoryAxis(20, (Category("Test"), Category("Build"))).ComputeThickness(STYLE))
		self.assertEqual(58, CategoryAxis(20, (Category("Test", depth=2), Category("Build"))).ComputeThickness(STYLE))
		self.assertEqual(52, CategoryAxis(20, (Category("Test", style=wide), Category("Build"))).ComputeThickness(STYLE))
		self.assertEqual(37, CategoryAxis(20, (Category("Build", style=TextStyle()), )).ComputeThickness(STYLE))
		self.assertEqual(62, CategoryAxis(20, (Category("Build"), ), title="job or run").ComputeThickness(STYLE))

	def test_Thickness_Horizontal(self) -> None:
		"""The font is 10 high. A name of 5 characters is turned, if the category isn't 25 + 6 wide. A title needs 13."""
		for size, title, thickness in (
			(31, None,  22),
			(31, "job", 35),
			(30, None,  37),
			(30, "job", 50)
		):
			with self.subTest(size=size, title=title):
				axis = CategoryAxis(size, (Category("Test"), Category("Build")), title=title, side=AxisSide.Bottom)

				self.assertEqual(thickness, axis.ComputeThickness(STYLE))

	def test_Thickness_Lines(self) -> None:
		"""A name of two lines is 22 high, if a line is 1.2 times the font."""
		axis = CategoryAxis(31, (Category("macOS\nIntel"), ), side=AxisSide.Bottom)

		self.assertEqual(34, axis.ComputeThickness(STYLE))

	def test_Thickness_Style(self) -> None:
		self._CheckStyle(CategoryAxis(20).ComputeThickness)

	def test_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = CategoryAxis(None)

		self.assertEqual("Parameter 'categorySize' is None.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = CategoryAxis(20, (Category("Build"), None))

		self.assertEqual("An element of parameter 'categories' is None.", str(context.exception))

	def test_Type(self) -> None:
		for name, value, message in (
			("categorySize", "20",       "Parameter 'categorySize' is not of type 'float' or 'int'."),
			("categories",   5,          "Parameter 'categories' is not iterable."),
			("categories",   ("Test", ), "An element of parameter 'categories' is not of type 'Category'."),
			("title",        5,          "Parameter 'title' is not of type 'str'."),
			("side",         "left",     "Parameter 'side' is not of type 'AxisSide'."),
			("hasGrid",      1,          "Parameter 'hasGrid' is not of type 'bool'.")
		):
			with self.subTest(name=name, value=value):
				with self.assertRaises(TypeError) as context:
					_ = CategoryAxis(**{"categorySize": 20, name: value})

				self.assertEqual(message, str(context.exception))

	def test_Value(self) -> None:
		for name, value, message in (
			("categorySize", 0,  "Parameter 'categorySize' isn't positive."),
			("title",        "", "Parameter 'title' is empty.")
		):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = CategoryAxis(**{"categorySize": 20, name: value})

				self.assertEqual(message, str(context.exception))


class AxisDrawings(Testcase):
	"""The room of an axis is at the coordinates 30 and 70."""

	def test_TimeAxis_Labels(self) -> None:
		"""At the top, the line is at the lower side of the room, and the labels are above it."""
		axis = TimeAxis(0, 60, 200, title="time", unit=TimeUnit.Seconds)
		for side, line, tickEnd, labelY, titleY, anchor in (
			(AxisSide.Top,    99, 95, 93, 80, VerticalAnchor.Bottom),
			(AxisSide.Bottom, 70, 74, 76, 89, VerticalAnchor.Top)
		):
			with self.subTest(side=side):
				shapes = axis._CreateLabels(STYLE, side, 30, 70, axis.ComputeThickness(STYLE))
				lines =  [shape for shape in shapes if isinstance(shape, LineSegment2D)]
				texts =  [shape for shape in shapes if isinstance(shape, Text)]

				self.assertEqual(((30, line), (230, line)), (lines[0].Start.ToTuple(), lines[0].End.ToTuple()))
				self.assertEqual(((30, line), (30, tickEnd)), (lines[1].Start.ToTuple(), lines[1].End.ToTuple()))
				self.assertEqual(["0", "10", "20", "30", "40", "50", "60", "time in s"], [text.Content for text in texts])
				self.assertEqual((30, labelY), texts[0].Position.ToTuple())
				self.assertEqual((130, titleY), texts[-1].Position.ToTuple())
				self.assertEqual({anchor}, {text.Anchor for text in texts})

	def test_TimeAxis_Grid(self) -> None:
		"""Only primary ticks have a grid line."""
		axis =  TimeAxis(0, 60, 200, unit=TimeUnit.Seconds)
		lines = axis._CreateGrid(STYLE, 30, 70, 230, 130)

		self.assertEqual(7, len(lines))
		self.assertEqual(((30, 70), (30, 130)), (lines[0].Start.ToTuple(), lines[0].End.ToTuple()))
		self.assertEqual([], axis._CreateGrid(DiagramStyle(gridLine=None), 30, 70, 230, 130))

	def test_TimeAxis_Labels_Vertical(self) -> None:
		"""On the left, the line is at the right side of the room, and the labels are on its left."""
		for side, line, tickEnd, labelX, titleX, alignment, anchor in (
			(AxisSide.Left,  72, 68, 66, 40, TextAlignment.Right, VerticalAnchor.Bottom),
			(AxisSide.Right, 30, 34, 36, 62, TextAlignment.Left,  VerticalAnchor.Top)
		):
			with self.subTest(side=side):
				axis =   TimeAxis(0, 60, 120, title="time", side=side)
				shapes = axis._CreateLabels(STYLE, side, 30, 70, axis.ComputeThickness(STYLE))
				lines =  [shape for shape in shapes if isinstance(shape, LineSegment2D)]
				texts =  [shape for shape in shapes if isinstance(shape, Text)]

				self.assertEqual(((line, 70), (line, 190)), (lines[0].Start.ToTuple(), lines[0].End.ToTuple()))
				self.assertEqual(((line, 190), (tickEnd, 190)), (lines[1].Start.ToTuple(), lines[1].End.ToTuple()))
				self.assertEqual(["0:00", "0:15", "0:30", "0:45", "1:00", "time in m:ss"], [text.Content for text in texts])
				self.assertEqual([190, 160, 130, 100, 70], [text.Position.Y for text in texts[:-1]])
				self.assertEqual({(labelX, alignment)}, {(text.Position.X, text.Alignment) for text in texts[:-1]})
				self.assertEqual((titleX, 130), texts[-1].Position.ToTuple())
				self.assertEqual((270, anchor), (texts[-1].Rotation, texts[-1].Anchor))

	def test_TimeAxis_Grid_Vertical(self) -> None:
		lines = TimeAxis(0, 60, 60, side=AxisSide.Left)._CreateGrid(STYLE, 30, 70, 230, 130)

		self.assertEqual(
			[((30, 130), (230, 130)), ((30, 100), (230, 100)), ((30, 70), (230, 70))],
			[(line.Start.ToTuple(), line.End.ToTuple()) for line in lines]
		)

	def test_TimeAxis_Overhang_Vertical(self) -> None:
		"""The half of a label reaches beyond the end, or the half of a longer title."""
		self.assertEqual((5, 5), TimeAxis(0, 60, 60, side=AxisSide.Left)._Overhang(STYLE))
		self.assertEqual((50, 50), TimeAxis(0, 60, 40, title="time since the begin", side=AxisSide.Left)._Overhang(STYLE))

	def test_TimeAxis_Overhang(self) -> None:
		self.assertEqual((2.5, 5), TimeAxis(0, 60, 200, unit=TimeUnit.Seconds)._Overhang(STYLE))
		self.assertEqual((50, 50), TimeAxis(0, 60, 40, title="time since the begin")._Overhang(STYLE))

	def test_CategoryAxis_Labels(self) -> None:
		"""The names are on the stripes. A name with an identifier is in a group."""
		axis =   CategoryAxis(20, (Category("Build", identifier="row"), Category("Link", depth=1)))
		stripe, build, link = axis._CreateLabels(STYLE, AxisSide.Left, 30, 70, 45)

		self.assertEqual((30, 70, 75, 90), stripe.BoundingBox.ToTuple())
		self.assertEqual("row", build.Identifier)
		self.assertEqual((36, 80), build.Children[0].Position.ToTuple())
		self.assertEqual((49, 100), link.Position.ToTuple())

	def test_CategoryAxis_Labels_Horizontal(self) -> None:
		"""A line, and the names centered below or above it. A nested name is 13 farther away."""
		for side, line, stripe, buildY, linkY, titleY, anchor in (
			(AxisSide.Top,    118, (83, 118), 112, 99, 80,  VerticalAnchor.Bottom),
			(AxisSide.Bottom, 70,  (70, 105), 76,  89, 108, VerticalAnchor.Top)
		):
			with self.subTest(side=side):
				axis = CategoryAxis(40, (Category("Build"), Category("Link", depth=1)), title="job", side=side)
				area, axisLine, build, link, title = axis._CreateLabels(STYLE, side, 30, 70, axis.ComputeThickness(STYLE))

				self.assertEqual(48, axis.ComputeThickness(STYLE))
				self.assertEqual(stripe, (area.BoundingBox.MinY, area.BoundingBox.MaxY))
				self.assertEqual(((30, line), (110, line)), (axisLine.Start.ToTuple(), axisLine.End.ToTuple()))
				self.assertEqual(((50, buildY), (90, linkY)), (build.Position.ToTuple(), link.Position.ToTuple()))
				self.assertEqual((70, titleY), title.Position.ToTuple())
				for text in (build, link, title):
					self.assertEqual((TextAlignment.Center, anchor, 0), (text.Alignment, text.Anchor, text.Rotation))

	def test_CategoryAxis_Labels_Turned(self) -> None:
		"""If one name doesn't fit, all are read from bottom to top, and end or begin at the plot area."""
		for side, y, alignment in (
			(AxisSide.Top,    101, TextAlignment.Left),
			(AxisSide.Bottom, 76,  TextAlignment.Right)
		):
			with self.subTest(side=side):
				axis = CategoryAxis(20, (Category("Build"), Category("CI")), side=side)
				_, _, build, short = axis._CreateLabels(STYLE, side, 30, 70, axis.ComputeThickness(STYLE))

				self.assertEqual(((40, y), (60, y)), (build.Position.ToTuple(), short.Position.ToTuple()))
				self.assertEqual({(270, alignment)}, {(text.Rotation, text.Alignment) for text in (build, short)})

	def test_CategoryAxis_Identifiers(self) -> None:
		"""The names of an axis on both sides have different identifiers."""
		for side, second in (
			(AxisSide.Left | AxisSide.Right, "row-right"),
			(AxisSide.Top | AxisSide.Bottom, "row-bottom")
		):
			with self.subTest(side=side):
				axis = CategoryAxis(40, (Category("Build", identifier="row"), ), side=side)

				self.assertEqual(
					["row", second], [axis._CreateLabels(STYLE, single, 0, 0, 40)[-1].Identifier for single in side]
				)

	def test_CategoryAxis_Grid_Horizontal(self) -> None:
		axis = CategoryAxis(20, (Category("Build"), Category("Link"), Category("Test")), side=AxisSide.Bottom)

		self.assertEqual(
			[(30, 70, 50, 130), (70, 70, 90, 130)],
			[stripe.BoundingBox.ToTuple() for stripe in axis._CreateGrid(STYLE, 30, 70, 90, 130)]
		)

	def test_CategoryAxis_Grid(self) -> None:
		"""Every second category has a stripe, beginning with the first one."""
		axis = CategoryAxis(20, (Category("Build"), Category("Link"), Category("Test")))

		self.assertEqual(
			[(30, 70, 230, 90), (30, 110, 230, 130)],
			[stripe.BoundingBox.ToTuple() for stripe in axis._CreateGrid(STYLE, 30, 70, 230, 130)]
		)
		self.assertEqual([], axis._CreateGrid(DiagramStyle(stripeFill=None), 30, 70, 230, 130))


class Crossings(Testcase):
	"""The plot area is 160 wide and 100 high. Its upper left corner is at 21 and 5, and zero is at 75."""

	def _Lines(self, axis: Axis, crossing: Axis) -> tuple[list[LineSegment2D], Nullable[Group2D]]:
		"""
		Draw a diagram of two axes.

		:param axis:     The axis, whose lines are returned.
		:param crossing: The other axis.
		:returns:        A 2-tuple consisting of:

		                 * The lines of the axis beside the plot area.
		                 * The group of the lines, which cross the plot area, or ``None``.
		"""
		drawing = DiagramBox((axis, crossing), style=STYLE).Draw()
		group =   drawing.Children[2 if axis.IsHorizontal else 1]
		plot =    drawing.Children[0].Children
		zero =    plot[-1] if isinstance(plot[-1], Group2D) else None
		return [shape for shape in group.Children if isinstance(shape, LineSegment2D)], zero

	def test_Members(self) -> None:
		self.assertEqual([("Side", 0), ("Zero", 1)], [(member.name, member.value) for member in AxisCrossing])

	def test_Default(self) -> None:
		self.assertIs(AxisCrossing.Zero, TimeAxis(0, 60, 200).Crossing)
		self.assertIs(AxisCrossing.Zero, NumberAxis(0, 60, 200).Crossing)
		self.assertIs(AxisCrossing.Zero, CategoryAxis(20).Crossing)
		self.assertIs(AxisCrossing.Side, NumberAxis(0, 60, 200, crossing=AxisCrossing.Side).Crossing)
		self.assertIs(AxisCrossing.Side, NumberAxis.FromValues((1, 2), 200, crossing=AxisCrossing.Side).Crossing)

	def test_Column(self) -> None:
		"""The line of the category axis is at zero, and the name of the category is beside the plot area."""
		for side in (AxisSide.Bottom, AxisSide.Top):
			with self.subTest(side=side):
				axis = CategoryAxis(160, (Category("Build"), ), side=side)
				lines, zero = self._Lines(axis, NumberAxis(-10, 30, 100))
				left = 21
				top =  5 if side is AxisSide.Bottom else 22

				self.assertEqual([], lines)
				self.assertEqual(1, len(zero.Children))
				self.assertEqual((left, top + 75), zero.Children[0].Start.ToTuple())
				self.assertEqual((left + 160, top + 75), zero.Children[0].End.ToTuple())

	def test_Row(self) -> None:
		"""A vertical category axis has a line only, if it's at zero."""
		for begin, crossing, hasLine in (
			(-10, AxisCrossing.Zero, True),
			(-10, AxisCrossing.Side, False),
			(0,   AxisCrossing.Zero, False)
		):
			with self.subTest(begin=begin, crossing=crossing):
				axis = CategoryAxis(20, (Category("Build"), ), crossing=crossing)
				lines, zero = self._Lines(axis, NumberAxis(begin, 30, 160, side=AxisSide.Bottom))

				self.assertEqual([], lines)
				self.assertEqual(hasLine, zero is not None)
				if hasLine:
					self.assertEqual(((77, 0), (77, 20)), (zero.Children[0].Start.ToTuple(), zero.Children[0].End.ToTuple()))

	def test_Ticks(self) -> None:
		"""The ticks are at the line, and the labels are at the side of the plot area."""
		axis = NumberAxis(0, 1, 160, side=AxisSide.Bottom)
		lines, zero = self._Lines(axis, NumberAxis(-10, 30, 100))
		labels = [shape for shape in axis.Parent.Draw().Children[2].Children if isinstance(shape, Text)]

		self.assertEqual([], lines)
		self.assertEqual(((21, 80), (181, 80)), (zero.Children[0].Start.ToTuple(), zero.Children[0].End.ToTuple()))
		self.assertEqual(((21, 80), (21, 84)), (zero.Children[1].Start.ToTuple(), zero.Children[1].End.ToTuple()))
		self.assertEqual({5 + 100 + 6}, {label.Position.Y for label in labels})

	def test_Side(self) -> None:
		"""The line is at the side, if zero is at an end of the crossed axis or outside of it, or if it's chosen."""
		for begin, end, crossing in (
			(0,   30, AxisCrossing.Zero),
			(-30, 0,  AxisCrossing.Zero),
			(10,  30, AxisCrossing.Zero),
			(-10, 30, AxisCrossing.Side)
		):
			with self.subTest(begin=begin, end=end, crossing=crossing):
				axis = CategoryAxis(160, (Category("Build"), ), side=AxisSide.Bottom, crossing=crossing)
				lines, zero = self._Lines(axis, NumberAxis(begin, end, 100))

				self.assertIsNone(zero)
				self.assertEqual([105], [line.Start.Y for line in lines])

	def test_BothAxes(self) -> None:
		"""Two axes with negative values cross each other at the point 0, 0."""
		_, zero = self._Lines(NumberAxis(-4, 4, 160, side=AxisSide.Bottom), NumberAxis(-10, 30, 100))
		vertical =   next(line for line in zero.Children if line.End.Y - line.Start.Y > 50)
		horizontal = next(line for line in zero.Children if line.End.X - line.Start.X > 50)

		self.assertEqual((5, 105), (vertical.Start.Y, vertical.End.Y))
		self.assertAlmostEqual(5 + 75, horizontal.Start.Y)
		self.assertAlmostEqual(horizontal.Start.X + 80, vertical.Start.X)

	def test_BothSides(self) -> None:
		"""The line of an axis on both sides is drawn once. If different axes are crossed, the left one is taken first."""
		axis =  CategoryAxis(160, (Category("Build"), ), side=AxisSide.Top | AxisSide.Bottom)
		left =  NumberAxis(-10, 30, 100)
		right = NumberAxis(-50, 50, 100, side=AxisSide.Right)
		zero =  DiagramBox((axis, right, left), style=STYLE).Draw().Children[0].Children[-1]

		self.assertEqual([22 + 75], [line.Start.Y for line in zero.Children])

	def test_NoLine(self) -> None:
		style = DiagramStyle(axisLine=None)
		axes =  (NumberAxis(-4, 4, 160, side=AxisSide.Bottom), NumberAxis(-10, 30, 100))
		box =   DiagramBox(axes, style=style)

		self.assertNotIn("pytooling-diagram-zero", SVGRenderer(box.Draw()).Render())

	def test_Data(self) -> None:
		"""The lines are in front of the data."""
		axes = (NumberAxis(-4, 4, 160, side=AxisSide.Bottom), NumberAxis(-10, 30, 100))
		box =  DiagramBox(axes, style=STYLE)
		LineSegment2D(Point2D(0, 0), Point2D(160, 100), stroke=Stroke(1, CurrentColor()), parent=box.PlotArea)
		*_, data, zero = box.Draw().Children[0].Children

		self.assertEqual((), data.CSSClasses)
		self.assertEqual(("pytooling-diagram-zero", ), zero.CSSClasses)


class DiagramBoxes(Testcase):
	"""
	The plot area is 200 wide and 60 high, below a title of 19 and an axis of 29 with its title.

	The longest name needs 4 * 5 = 20, its indentation 13, and two paddings 12.
	"""

	def _Box(self, side: AxisSide = AxisSide.Top, **arguments: Any) -> DiagramBox:
		"""
		Create a diagram with three categories, a time axis of a minute, and a title.

		:param side:      Side of the time axis.
		:param arguments: Further arguments of the diagram.
		:returns:         The diagram.
		"""
		timeAxis = TimeAxis(0, 60, 200, title="time", side=side)
		rowAxis =  CategoryAxis(20, (Category("Build"), Category("Link", depth=1, categoryID="link"), Category("Test")))
		return DiagramBox((timeAxis, rowAxis), **{"title": "Jobs", "style": STYLE, **arguments})

	def test_Properties(self) -> None:
		legend = StructureBox("Legend")
		box =    DiagramBox(title="Jobs", legend=legend, style=STYLE)

		self.assertEqual("Jobs", box.Title)
		self.assertIs(legend, box.Legend)
		self.assertIs(STYLE, box.Style)
		self.assertEqual((), box.PlotArea.Children)

	def test_Defaults(self) -> None:
		box = DiagramBox()

		self.assertIsNone(box.Title)
		self.assertIsNone(box.Legend)
		self.assertEqual(Font("sans-serif", 9, characterWidth=0.55), box.Style.Font)

	def test_Size(self) -> None:
		"""The label of the last tick reaches 10 out of the plot area, as it's 20 wide."""
		size = self._Box().Size

		self.assertEqual(45 + 200 + 10, size.Width)
		self.assertEqual(19 + 29 + 60, size.Height)

	def test_Size_NoTitle(self) -> None:
		self.assertEqual(29 + 60, self._Box(title=None).Size.Height)

	def test_Size_LongTitle(self) -> None:
		self.assertAlmostEqual(6 + 80 * 5.5, self._Box(title="A" * 80).Size.Width)

	def test_Size_LongAxisTitle(self) -> None:
		"""A title of the axis, which is longer than the axis, widens the diagram at both sides."""
		timeAxis = TimeAxis(0, 60, 40, title="time since the begin")
		rowAxis =  CategoryAxis(20, (Category("Build"), ))
		box =      DiagramBox((timeAxis, rowAxis), style=STYLE)

		self.assertEqual((28 * 5 - 40) / 2 + 12, box.Draw().Children[0].Children[0].BoundingBox.MinX)
		self.assertEqual(28 * 5 + 12, box.Size.Width)

	def test_Size_BothSides(self) -> None:
		self.assertEqual(19 + 2 * 29 + 60, self._Box(AxisSide.Top | AxisSide.Bottom).Size.Height)

	def test_Size_VerticalRange(self) -> None:
		"""
		The labels of a vertical time axis need 26, and reach 5 above and below the plot area. The corners are beside them.
		"""
		for side in (AxisSide.Top, AxisSide.Bottom):
			with self.subTest(side=side):
				box =    DiagramBox((TimeAxis(0, 60, 200, side=side), TimeAxis(0, 60, 60, side=AxisSide.Left)), style=STYLE)
				canvas = Canvas2D(YAxisDirection.Down)
				canvas.AddChild(box.Draw())
				_, vertical, _, corner = canvas.Children[0].Children

				self.assertEqual((26 + 200 + 10, 16 + 60 + 5), (box.Size.Width, box.Size.Height))
				self.assertEqual((0, 236, 81), (canvas.BoundingBox.MinX, canvas.BoundingBox.MaxX, canvas.BoundingBox.MaxY))
				self.assertEqual(70, vertical.Children[0].BoundingBox.Height)
				self.assertEqual(11, corner.Children[0].BoundingBox.Height)

	def test_Draw_LongVerticalTitle(self) -> None:
		"""A title, which reaches beyond the labels of the horizontal axis, leaves no room for a corner."""
		axes = (TimeAxis(0, 60, 200), TimeAxis(0, 60, 40, title="time since the begin", side=AxisSide.Left))
		box =  DiagramBox(axes, style=STYLE)

		self.assertEqual(28 * 5, box.Size.Height)
		self.assertEqual(3, len(box.Draw().Children))

	def test_Size_Legend(self) -> None:
		legend = StructureBox("Legend")

		self.assertEqual(108 + 12 + legend.Size.Height, self._Box(legend=legend).Size.Height)

	def test_Size_Changes(self) -> None:
		"""A category or a row of the legend, which is added later, is in the next size and drawing."""
		legend = StructureBox("Legend")
		box =    self._Box(legend=legend)
		height = box.Size.Height

		Category("Release", parent=box.LeftAxis)
		self.assertEqual(height + 20, box.Size.Height)

		before = legend.Size.Height
		Compartment(rows=(Member("blue"), ), parent=legend)
		self.assertGreater(legend.Size.Height, before)
		self.assertEqual(height + 20 + legend.Size.Height - before, box.Size.Height)

	def test_Size_Draw(self) -> None:
		"""The drawing is as large as the size, except for the half of the axis' line."""
		for side in (AxisSide.Top, AxisSide.Bottom, AxisSide.Top | AxisSide.Bottom):
			with self.subTest(side=side):
				box =    self._Box(side, legend=StructureBox("Legend"))
				canvas = Canvas2D(YAxisDirection.Down)
				canvas.AddChild(box.Draw())

				self.assertAlmostEqual(0, canvas.BoundingBox.MinX)
				self.assertAlmostEqual(0, canvas.BoundingBox.MinY)
				self.assertAlmostEqual(box.Size.Width, canvas.BoundingBox.MaxX)
				self.assertAlmostEqual(box.Size.Height, canvas.BoundingBox.MaxY)

	def test_Draw_Classes(self) -> None:
		"""The parts are groups from back to front, and the axis is marked by its side."""
		for side, mark in (
			(AxisSide.Top,    "pytooling-sticky-top"),
			(AxisSide.Bottom, "pytooling-sticky-bottom")
		):
			with self.subTest(side=side):
				box =     self._Box(side, legend=StructureBox("Legend"))
				drawing = box.Draw()
				plot, labels, axis, corner, title, legend = drawing.Children

				self.assertIs(box, drawing.Value)
				self.assertEqual(("pytooling-diagram", ), drawing.CSSClasses)
				self.assertEqual(("pytooling-diagram-plot", ), plot.CSSClasses)
				self.assertEqual(("pytooling-diagram-labels", "pytooling-sticky-left"), labels.CSSClasses)
				self.assertEqual(("pytooling-diagram-axis", mark), axis.CSSClasses)
				self.assertEqual(("pytooling-diagram-corner", "pytooling-sticky-corner"), corner.CSSClasses)
				self.assertEqual("Jobs", title.Content)
				self.assertEqual(("pytooling-diagram-legend", ), legend.CSSClasses)

	def test_Draw_BothSides(self) -> None:
		"""The axis and the corner are drawn twice, at the top and at the bottom of the plot area."""
		_, _, top, bottom, topCorner, bottomCorner, _ = self._Box(AxisSide.Top | AxisSide.Bottom).Draw().Children

		self.assertEqual(("pytooling-diagram-axis", "pytooling-sticky-top"), top.CSSClasses)
		self.assertEqual(("pytooling-diagram-axis", "pytooling-sticky-bottom"), bottom.CSSClasses)
		for group, minY, maxY in (
			(top,          19,  48),
			(topCorner,    19,  48),
			(bottom,       108, 137),
			(bottomCorner, 108, 137)
		):
			box = group.Children[0].BoundingBox
			self.assertEqual((minY, maxY), (box.MinY, box.MaxY))

		for axis in (top, bottom):
			self.assertEqual("time in m:ss", axis.Children[-1].Content)

	def test_Draw_Background(self) -> None:
		"""The first child of a sticky group is its transparent background. They cover the room around the plot area."""
		for side, axisTop, plotTop in (
			(AxisSide.Top,    19, 48),
			(AxisSide.Bottom, 79, 19)
		):
			with self.subTest(side=side):
				_, labels, axis, corner, _ = self._Box(side).Draw().Children
				for group, minX, minY, maxX, maxY in (
					(labels, 0,  plotTop, 45,  plotTop + 60),
					(axis,   35, axisTop, 255, axisTop + 29),
					(corner, 0,  axisTop, 35,  axisTop + 29)
				):
					background = group.Children[0]
					area =       background.Children[0]
					box =        area.BoundingBox

					self.assertEqual(("pytooling-sticky-background", ), background.CSSClasses)
					self.assertIsNone(area.Fill)
					self.assertIsNone(area.Stroke)
					self.assertEqual((minX, minY, maxX, maxY), (box.MinX, box.MinY, box.MaxX, box.MaxY))

	def test_Draw_Arguments(self) -> None:
		drawing = self._Box().Draw(Offset2D(5, 7), identifier="jobs", cssClasses=("wide", ), tooltip="All jobs")

		self.assertEqual(Offset2D(5, 7), drawing.Offset)
		self.assertEqual("jobs", drawing.Identifier)
		self.assertEqual(("pytooling-diagram", "wide"), drawing.CSSClasses)
		self.assertEqual("All jobs", drawing.Tooltip)

		with self.assertRaises(TypeError) as context:
			_ = self._Box().Draw(cssClasses="wide")

		self.assertEqual("Parameter 'cssClasses' is a single string, not an iterable of strings.", str(context.exception))

	def test_Draw_PlotArea(self) -> None:
		"""The caller's shapes are copied into each drawing, in front of the stripes and grid lines."""
		box =   self._Box()
		shape = Rectangle(Point2D(0, 25), Point2D(50, 25), Point2D(50, 35), Point2D(0, 35), parent=box.PlotArea)
		for _ in range(2):
			plot = box.Draw().Children[0]
			area = plot.Children[-1]

			self.assertEqual(Offset2D(45, 48), area.Offset)
			self.assertEqual(1, len(area.Children))
			self.assertIsNot(shape, area.Children[0])
			self.assertEqual((0, 25), area.Children[0].Points[0].ToTuple())

		self.assertEqual(Offset2D(0, 0), box.PlotArea.Offset)

	def test_Draw_Grid(self) -> None:
		"""Grid lines are at the ticks, stripes in the first and third category, beside and behind the names."""
		plot, labels, *_ = self._Box().Draw().Children
		lines =   [child for child in plot.Children if isinstance(child, LineSegment2D)]
		stripes = [child for child in plot.Children if isinstance(child, Rectangle) and child.Fill is not None]
		names =   [child for child in labels.Children if isinstance(child, Rectangle)]

		self.assertEqual([45, 245], [lines[0].Start.X, lines[-1].Start.X])
		self.assertEqual({(48, 108)}, {(line.Start.Y, line.End.Y) for line in lines})
		self.assertEqual([(45, 48, 245, 68), (45, 88, 245, 108)], [
			(stripe.BoundingBox.MinX, stripe.BoundingBox.MinY, stripe.BoundingBox.MaxX, stripe.BoundingBox.MaxY)
			for stripe in stripes
		])
		self.assertEqual([(0, 45), (0, 45)], [(name.BoundingBox.MinX, name.BoundingBox.MaxX) for name in names])

	def test_Draw_NoLines(self) -> None:
		"""Without lines and stripes, only the transparent area is in the plot area, and the ticks have no lines."""
		style =         DiagramStyle(axisLine=None, gridLine=None, stripeFill=None)
		plot, _, axis, *_ = self._Box(style=style).Draw().Children

		self.assertEqual(1, len(plot.Children))
		self.assertIsNone(plot.Children[0].Fill)
		self.assertEqual([], [child for child in axis.Children if isinstance(child, LineSegment2D)])

	def test_Draw_Labels(self) -> None:
		"""Names are indented by their depth, and centered in their category."""
		red =  Fill(RGBAColor(255, 0, 0))
		bold = Font("sans-serif", 10, bold=True)
		rowAxis = CategoryAxis(20, (
			Category("Build", style=TextStyle(bold)), Category("Link", depth=1, style=TextStyle(fill=red)), Category("Test")
		))
		_, labels, *_ = DiagramBox((TimeAxis(0, 60, 200), rowAxis), style=STYLE).Draw().Children
		names =         [child for child in labels.Children if isinstance(child, Text)]

		self.assertEqual(["Build", "Link", "Test"], [name.Content for name in names])
		self.assertEqual([6, 19, 6], [name.Position.X for name in names])
		self.assertEqual([26, 46, 66], [name.Position.Y for name in names])
		self.assertEqual([bold, STYLE.Font, STYLE.Font], [name.Font for name in names])
		self.assertEqual([Fill(CurrentColor()), red, Fill(CurrentColor())], [name.Fill for name in names])

	def test_Draw_Identifier(self) -> None:
		"""A name with an identifier is in a group of its own."""
		rowAxis = CategoryAxis(20, (Category("Build", identifier="row-1"), ))
		_, labels, *_ = DiagramBox((TimeAxis(0, 60, 200), rowAxis)).Draw().Children
		group = labels.Children[-1]

		self.assertIsInstance(group, Group2D)
		self.assertEqual("row-1", group.Identifier)
		self.assertEqual("Build", group.Children[0].Content)

	def test_Draw_Axis(self) -> None:
		"""Labels and titles are above an axis at the top, and below an axis at the bottom."""
		for side, line, labelY, titleY, anchor in (
			(AxisSide.Top,    48, 42, 29, VerticalAnchor.Bottom),
			(AxisSide.Bottom, 79, 85, 98, VerticalAnchor.Top)
		):
			with self.subTest(side=side):
				_, _, axis, *_ = self._Box(side).Draw().Children
				texts = [child for child in axis.Children if isinstance(child, Text)]
				lines = [child for child in axis.Children if isinstance(child, LineSegment2D)]

				self.assertEqual("time in m:ss", texts[-1].Content)
				self.assertEqual((145, titleY), texts[-1].Position.ToTuple())
				self.assertEqual("0:00", texts[0].Content)
				self.assertEqual((45, labelY), texts[0].Position.ToTuple())
				self.assertEqual({anchor}, {text.Anchor for text in texts})
				self.assertEqual({TextAlignment.Center}, {text.Alignment for text in texts})
				self.assertEqual((45, line), lines[0].Start.ToTuple())
				self.assertEqual((245, line), lines[0].End.ToTuple())

	def test_Draw_Ticks(self) -> None:
		"""A secondary tick is shorter, and has no label and no grid line."""
		for primary, secondary, lengths in (
			(4, 2, {4, 2}),
			(6, 0, {6}),
			(0, 2, {2})
		):
			with self.subTest(primary=primary, secondary=secondary):
				style =    DiagramStyle(STYLE.Font, primaryTickLength=primary, secondaryTickLength=secondary)
				timeAxis = TimeAxis(0, 60, 200, unit=TimeUnit.Seconds)
				rowAxis =  CategoryAxis(20, (Category("Build"), ))
				plot, _, axis, _ = DiagramBox((timeAxis, rowAxis), style=style).Draw().Children
				ticks =  [child for child in axis.Children if isinstance(child, LineSegment2D)][1:]
				labels = [child.Content for child in axis.Children if isinstance(child, Text)]
				lines =  [child for child in plot.Children if isinstance(child, LineSegment2D)]

				self.assertEqual(lengths, {round(tick.Start.Y - tick.End.Y, 6) for tick in ticks})
				self.assertEqual(["0", "10", "20", "30", "40", "50", "60", "s"], labels)
				self.assertEqual(7, len(lines))

	def test_Draw_Corner(self) -> None:
		"""The title of the category axis is in the corner, which grows with it."""
		for side, y in (
			(AxisSide.Top,    10),
			(AxisSide.Bottom, 26)
		):
			with self.subTest(side=side):
				rowAxis =         CategoryAxis(20, (Category("Build"), ), title="a long title")
				_, _, _, corner = DiagramBox((TimeAxis(0, 60, 200, side=side), rowAxis), style=STYLE).Draw().Children

				self.assertEqual("a long title", corner.Children[1].Content)
				self.assertEqual((6, y), corner.Children[1].Position.ToTuple())
				self.assertEqual(72, corner.Children[0].BoundingBox.MaxX)

	def test_SVG(self) -> None:
		canvas = Canvas2D(YAxisDirection.Down)
		canvas.AddChild(self._Box().Draw())
		svg = SVGRenderer(canvas).Render()

		self.assertIn('<g class="pytooling-diagram-axis pytooling-sticky-top">', svg)
		self.assertIn('\t<g class="pytooling-sticky-background">\n', svg)
		self.assertIn('<polygon points="0,48 45,48 45,108 0,108" fill="none" />', svg)

	def test_NoCategories(self) -> None:
		box = DiagramBox((TimeAxis(0, 60, 200), CategoryAxis(20)))
		for method in (box.Draw, lambda: box.Size):
			with self.assertRaises(EmptyAxisError) as context:
				_ = method()

			self.assertEqual("Category axis has no categories.", str(context.exception))

	def test_Axes(self) -> None:
		"""Axes are given to the initializer, or are created with the diagram as parent."""
		timeAxis = TimeAxis(0, 60, 200)
		box =      DiagramBox((timeAxis, ))

		self.assertIs(timeAxis, box.TopAxis)
		self.assertIsNone(box.BottomAxis)
		self.assertIsNone(box.LeftAxis)
		self.assertIsNone(box.RightAxis)
		self.assertIs(box, timeAxis.Parent)

		clockAxis = TimeAxis(3600, 3660, 200, side=AxisSide.Bottom, parent=box)
		rowAxis =   CategoryAxis(20, side=AxisSide.Left | AxisSide.Right, parent=box)

		self.assertIs(timeAxis, box.TopAxis)
		self.assertIs(clockAxis, box.BottomAxis)
		self.assertIs(rowAxis, box.LeftAxis)
		self.assertIs(rowAxis, box.RightAxis)
		self.assertIs(box, clockAxis.Parent)
		self.assertIs(box, rowAxis.Parent)

	def test_Axes_AlreadyOwned(self) -> None:
		timeAxis = TimeAxis(0, 60, 200, title="time")
		box =      DiagramBox((timeAxis, ))

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = DiagramBox((timeAxis, ))

		self.assertEqual("Axis is owned by a diagram already.", str(context.exception))
		self.assertEqual(["Got axis with title 'time' and side 'AxisSide.Top'."], context.exception.__notes__)
		self.assertIs(box, timeAxis.Parent)

	def test_Axes_Duplicate(self) -> None:
		"""A side has one axis. An axis, which is refused, has no parent."""
		box =  DiagramBox((TimeAxis(0, 60, 200), ))
		axis = TimeAxis(0, 60, 200, side=AxisSide.Top | AxisSide.Bottom)

		with self.assertRaises(DuplicateAxisError) as context:
			box._AddAxis(axis)

		self.assertEqual("Diagram has an axis at this side already.", str(context.exception))
		self.assertEqual(["Got side 'AxisSide.Top'."], context.exception.__notes__)
		self.assertIsNone(axis.Parent)
		self.assertIsNone(box.BottomAxis)

		with self.assertRaises(DuplicateAxisError):
			_ = TimeAxis(0, 60, 200, parent=box)

	def test_Axes_Missing(self) -> None:
		for axes, message, note in (
			((CategoryAxis(20, (Category("Build"), )), ), "Diagram has no horizontal axis.",
				"Add an axis at side 'AxisSide.Top' or 'AxisSide.Bottom'."),
			((TimeAxis(0, 60, 200), ), "Diagram has no vertical axis.",
				"Add an axis at side 'AxisSide.Left' or 'AxisSide.Right'.")
		):
			box = DiagramBox(axes)
			for method in (box.Draw, lambda: box.Size):
				with self.subTest(message=message):
					with self.assertRaises(MissingAxisError) as context:
						_ = method()

					self.assertEqual(message, str(context.exception))
					self.assertEqual([note], context.exception.__notes__)

	def test_Axes_Length(self) -> None:
		rowAxis = CategoryAxis(20, (Category("Build"), ))
		box =     DiagramBox((TimeAxis(0, 60, 200), TimeAxis(0, 60, 150, side=AxisSide.Bottom), rowAxis))

		with self.assertRaises(AxisLengthError) as context:
			_ = box.Draw()

		self.assertEqual("Axes on opposite sides have different lengths: 200 and 150.", str(context.exception))
		self.assertEqual(
			["Got the horizontal axes at side 'AxisSide.Top' and 'AxisSide.Bottom'."], context.exception.__notes__
		)

		durations = CategoryAxis(20, (Category("3:00"), Category("4:00")), side=AxisSide.Right)
		box =       DiagramBox((TimeAxis(0, 60, 200), durations))
		_ =         CategoryAxis(20, (Category("Build"), ), parent=box)
		with self.assertRaises(AxisLengthError) as context:
			_ = box.Size

		self.assertEqual("Axes on opposite sides have different lengths: 20 and 40.", str(context.exception))

	def _FourSides(self, grids: AxisSide = AxisSide.Top | AxisSide.Left) -> DiagramBox:
		"""
		Create a diagram with four different axes.

		:param grids: Optional, sides whose axes have grid lines or stripes. Default: the top and the left side.
		:returns:     The diagram.
		"""
		durations = [Category(f"{index}:00") for index in range(4)]

		return DiagramBox((
			TimeAxis(0, 60, 200, title="time", hasGrid=AxisSide.Top in grids),
			TimeAxis(3600, 3720, 200, title="clock", side=AxisSide.Bottom, hasGrid=AxisSide.Bottom in grids),
			CategoryAxis(20, (Category("Build"), Category("Test")), title="job", hasGrid=AxisSide.Left in grids),
			CategoryAxis(10, durations, title="duration", side=AxisSide.Right, hasGrid=AxisSide.Right in grids)
		), style=STYLE)

	def test_FourSides(self) -> None:
		"""
		Each side has its own axis. A corner between two axes holds the title of the vertical one.

		The left column is 17.5 (half of ``1:00:00``) + 15 + 12 wide, the right one 17.5 + 40 + 12.
		"""
		box =                                              self._FourSides()
		_, right, left, top, bottom, *corners = box.Draw().Children

		self.assertEqual(("pytooling-diagram-labels", "pytooling-sticky-left"), left.CSSClasses)
		self.assertEqual(("pytooling-diagram-labels", "pytooling-sticky-right"), right.CSSClasses)
		self.assertEqual(["Build", "Test"], [child.Content for child in left.Children if isinstance(child, Text)])
		names = [child for child in right.Children if isinstance(child, Text)]
		self.assertEqual(["0:00", "1:00", "2:00", "3:00"], [name.Content for name in names])
		self.assertEqual({44.5 + 200 + 6}, {name.Position.X for name in names})

		self.assertEqual(314, box.Size.Width)
		self.assertEqual(29 + 40 + 29, box.Size.Height)

		for group, area in (
			(left,       (0,     29, 44.5, 69)),
			(right,      (244.5, 29, 314,  69)),
			(top,        (27,    0,  262,  29)),
			(bottom,     (27,    69, 262,  98)),
			(corners[0], (262,   0,  314,  29)),
			(corners[1], (0,     0,  27,   29)),
			(corners[2], (262,   69, 314,  98)),
			(corners[3], (0,     69, 27,   98))
		):
			self.assertEqual(("pytooling-sticky-background", ), group.Children[0].CSSClasses)
			self.assertEqual(area, group.Children[0].BoundingBox.ToTuple())

		self.assertEqual(4, len(corners))
		for corner, caption, x in (
			(corners[0], "duration", 268),
			(corners[1], "job",      6),
			(corners[2], "duration", 268),
			(corners[3], "job",      6)
		):
			self.assertEqual(("pytooling-diagram-corner", "pytooling-sticky-corner"), corner.CSSClasses)
			self.assertEqual(caption, corner.Children[1].Content)
			self.assertEqual(x, corner.Children[1].Position.X)

		self.assertEqual("time in m:ss", top.Children[-1].Content)
		self.assertEqual("clock in h:mm:ss", bottom.Children[-1].Content)

	def test_FourSides_Grid(self) -> None:
		"""Each axis having a grid draws its grid lines at the primary ticks, or its stripes, which are behind the lines."""
		for grids, bottomLines, heights in (
			(AxisSide.Top | AxisSide.Left,     False, [20]),
			(AxisSide.Bottom | AxisSide.Right, True,  [10, 10]),
			(AxisSide.Left | AxisSide.Right,   None,  [20, 10, 10]),
			(AxisSide.Top,                     False, []),
			(AxisSide(0),                      None,  [])
		):
			with self.subTest(grids=grids):
				box =     self._FourSides(grids)
				shapes =  box.Draw().Children[0].Children[1:]
				stripes = [shape for shape in shapes if isinstance(shape, Rectangle)]
				lines =   [shape for shape in shapes if isinstance(shape, LineSegment2D)]

				self.assertEqual([*stripes, *lines], list(shapes))
				self.assertEqual(heights, [stripe.BoundingBox.Height for stripe in stripes])

				expected = []
				if bottomLines is not None:
					axis =     box.BottomAxis if bottomLines else box.TopAxis
					expected = [tick.Position + 44.5 for tick in axis.ComputeTicks(STYLE) if tick.IsPrimary]

				self.assertEqual(expected, [line.Start.X for line in lines])

	def test_HasGrid(self) -> None:
		"""By default, an axis has a grid. Without it, the names have no stripes, unless the opposite axis has some."""
		self.assertTrue(TimeAxis(0, 60, 200).HasGrid)
		self.assertTrue(CategoryAxis(20).HasGrid)
		self.assertFalse(TimeAxis(0, 60, 200, hasGrid=False).HasGrid)

		for leftGrid, rightGrid, count in (
			(True,  True,  1),
			(True,  False, 1),
			(False, True,  1),
			(False, False, 0)
		):
			with self.subTest(left=leftGrid, right=rightGrid):
				box = DiagramBox((
					TimeAxis(0, 60, 200),
					CategoryAxis(20, (Category("Build"), ), hasGrid=leftGrid),
					CategoryAxis(20, (Category("1:00"), ), side=AxisSide.Right, hasGrid=rightGrid)
				), style=STYLE)
				_, right, left, *_ = box.Draw().Children

				for group in (left, right):
					self.assertEqual(count, len([child for child in group.Children if isinstance(child, Rectangle)]))

	def test_RightOnly(self) -> None:
		"""Without labels on the left, there is no corner, and only the first tick label needs room there."""
		rowAxis = CategoryAxis(20, (Category("Build"), ), title="job", side=AxisSide.Right)
		box =     DiagramBox((TimeAxis(0, 60, 200), rowAxis), style=STYLE)

		plot, _, axis, *corners = box.Draw().Children

		self.assertEqual(1, len(corners))
		self.assertEqual(10, plot.Children[0].BoundingBox.MinX)
		self.assertEqual(0, axis.Children[0].BoundingBox.MinX)
		self.assertEqual(220, corners[0].Children[0].BoundingBox.MinX)
		self.assertEqual("job", corners[0].Children[1].Content)

	def test_BothVerticalSides(self) -> None:
		"""The same axis on both sides has the same names twice, and the second identifier has a suffix."""
		rowAxis = CategoryAxis(20, (Category("Build", identifier="row"), ), side=AxisSide.Left | AxisSide.Right)
		box =     DiagramBox((TimeAxis(0, 60, 200), rowAxis))
		_, right, left, *_ = box.Draw().Children

		self.assertEqual("row", left.Children[-1].Identifier)
		self.assertEqual("row-right", right.Children[-1].Identifier)

		rowAxis =     CategoryAxis(20, (Category("Build", identifier="row"), ), side=AxisSide.Right)
		_, right, *_ = DiagramBox((TimeAxis(0, 60, 200), rowAxis)).Draw().Children
		self.assertEqual("row", right.Children[-1].Identifier)

	def test_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = DiagramBox((TimeAxis(0, 60, 200), None))

		self.assertEqual("An element of parameter 'axes' is None.", str(context.exception))

	def test_Type(self) -> None:
		for name, value, message in (
			("axes",   5,           "Parameter 'axes' is not iterable."),
			("axes",   ("time", ),  "An element of parameter 'axes' is not of type 'Axis'."),
			("title",  5,           "Parameter 'title' is not of type 'str'."),
			("legend", "blue",      "Parameter 'legend' is not of type 'Component'."),
			("style",  "bold",      "Parameter 'style' is not of type 'DiagramStyle'.")
		):
			with self.subTest(name=name, value=value):
				with self.assertRaises(TypeError) as context:
					_ = DiagramBox(**{name: value})

				self.assertEqual(message, str(context.exception))

		for method in (lambda: TimeAxis(0, 60, 200, parent="box"), lambda: CategoryAxis(20, parent="box")):
			with self.assertRaises(TypeError) as context:
				_ = method()

			self.assertEqual("Parameter 'parent' is not of type 'DiagramBox'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = DiagramBox(title="")

		self.assertEqual("Parameter 'title' is empty.", str(context.exception))


class Legends(Testcase):
	"""The plot area is 200 wide and 100 high. The legend is 40 wide and 20 high, and 6 away from both sides."""

	_LINE: ClassVar[Stroke] = Stroke(1, CurrentColor())  #: Style of a line.

	class Legend(Component):
		"""A legend of a fixed size."""

		def _Arrange(self) -> None:
			"""Set the size."""
			self._size = Size2D(40, 20)

		def _CreateElements(self) -> list[Rectangle]:
			"""
			Create the area of the legend.

			:returns: A rectangle.
			"""
			return [Axis._CreateArea(0, 0, 40, 20)]

	def _Box(self, position: LegendPosition, width: float = 200, style: DiagramStyle = STYLE) -> DiagramBox:
		"""
		Create a diagram with a legend.

		:param position: Position of the legend.
		:param width:    Optional, width of the plot area. Default: ``200``.
		:param style:    Optional, style of the diagram. Default: ``STYLE``.
		:returns:        The diagram.
		"""
		axes = (NumberAxis(0, 4, width, side=AxisSide.Bottom), NumberAxis(0, 4, 100))
		return DiagramBox(axes, legend=self.Legend(), legendPosition=position, style=style)

	def test_Members(self) -> None:
		self.assertEqual(
			[("Below", 0), ("UpperRight", 1), ("UpperLeft", 2), ("LowerLeft", 3), ("LowerRight", 4)],
			[(member.name, member.value) for member in LegendPosition]
		)

	def test_Property(self) -> None:
		self.assertIs(LegendPosition.Below, DiagramBox().LegendPosition)
		self.assertIs(LegendPosition.LowerLeft, self._Box(LegendPosition.LowerLeft).LegendPosition)

	def test_Parameter(self) -> None:
		for value, error, message in (
			(None,    ValueError, "Parameter 'legendPosition' is None."),
			("right", TypeError,  "Parameter 'legendPosition' is not of type 'LegendPosition'.")
		):
			with self.subTest(value=value):
				with self.assertRaises(error) as context:
					_ = DiagramBox(legendPosition=value)

				self.assertEqual(message, str(context.exception))

	def test_Corners(self) -> None:
		"""The plot area begins at 14.5, 5. A legend in a corner needs no room of its own."""
		without = DiagramBox(
			(NumberAxis(0, 4, 200, side=AxisSide.Bottom), NumberAxis(0, 4, 100)), style=STYLE
		).Size
		for position, left, top in (
			(LegendPosition.UpperRight, 154, 6),
			(LegendPosition.UpperLeft,  6,   6),
			(LegendPosition.LowerLeft,  6,   74),
			(LegendPosition.LowerRight, 154, 74)
		):
			with self.subTest(position=position):
				box =    self._Box(position)
				legend = box.Draw().Children[-1]

				self.assertEqual(("pytooling-diagram-legend", ), legend.CSSClasses)
				self.assertEqual((14.5 + left, 5 + top), legend.Offset.ToTuple())
				self.assertEqual((without.Width, without.Height), (box.Size.Width, box.Size.Height))

		below = self._Box(LegendPosition.Below).Size
		self.assertEqual(without.Height + 12 + 20, below.Height)

	def test_GridLines(self) -> None:
		"""The grid lines end at the legend, which is at 168.5 to 208.5 and 11 to 31."""
		box =        self._Box(LegendPosition.UpperRight)
		lines =      [s for s in box.Draw().Children[0].Children if isinstance(s, LineSegment2D)]
		horizontal = {(line.Start.ToTuple(), line.End.ToTuple()) for line in lines if line.Start.Y == line.End.Y}
		vertical =   {(line.Start.ToTuple(), line.End.ToTuple()) for line in lines if line.Start.X == line.End.X}

		self.assertEqual(
			{
				((14.5, 5), (214.5, 5)),
				((14.5, 30), (168.5, 30)), ((208.5, 30), (214.5, 30)),
				((14.5, 55), (214.5, 55)),
				((14.5, 80), (214.5, 80)),
				((14.5, 105), (214.5, 105))
			},
			horizontal
		)
		self.assertEqual({((x, 5), (x, 105)) for x in (14.5, 64.5, 114.5, 164.5, 214.5)}, vertical)

		below = self._Box(LegendPosition.Below).Draw().Children[0].Children
		self.assertEqual(len(lines) - 1, len([shape for shape in below if isinstance(shape, LineSegment2D)]))

	def test_Covered(self) -> None:
		"""Each covered shape and part of a polyline is counted, also in groups. The legend is at 154 to 194, 6 to 26."""
		covered = Polyline((Point2D(0, 10), Point2D(160, 10), Point2D(180, 90), Point2D(200, 90)), stroke=self._LINE)
		around =  Polyline((Point2D(150, 0), Point2D(150, 50), Point2D(200, 50)), stroke=self._LINE)
		for name, shape, count in (
			("rectangle",  Axis._CreateArea(100, 0, 160, 20), 1),
			("beside",     Axis._CreateArea(100, 0, 154, 100), 0),
			("line",       LineSegment2D(Point2D(140, 40), Point2D(200, 0), stroke=self._LINE), 1),
			("line below", LineSegment2D(Point2D(100, 20), Point2D(200, 60), stroke=self._LINE), 0),
			("polyline",   covered, 2),
			("around",     around, 0),
			("group",      Group2D(Offset2D(150, 0), (Group2D(Offset2D(0, 10), (Circle(Point2D(10, 5), 2), )), )), 1),
			("empty",      Group2D(Offset2D(150, 0)), 0),
			("rotated",    Group2D(Offset2D(170, 20), (Axis._CreateArea(0, 0, 50, 5), ), rotation=90), 1)
		):
			with self.subTest(name=name):
				box = self._Box(LegendPosition.UpperRight)
				box.PlotArea.AddChild(shape)
				with WarningCollector() as warnings:
					_ = box.Draw()

				self.assertEqual(1 if count > 0 else 0, len(warnings))
				if count > 0:
					self.assertIsInstance(warnings[0], LegendOverlapWarning)
					self.assertEqual(f"Legend covers {count} shapes in the plot area.", str(warnings[0]))
					self.assertEqual(count, warnings[0].ShapeCount)

	def test_Below_NoWarning(self) -> None:
		box = self._Box(LegendPosition.Below)
		box.PlotArea.AddChild(Axis._CreateArea(0, 0, 200, 100))
		with WarningCollector() as warnings:
			_ = box.Draw()

		self.assertEqual(0, len(warnings))

	def test_TooLarge(self) -> None:
		with WarningCollector() as warnings:
			_ = self._Box(LegendPosition.UpperRight, width=45).Draw()

		self.assertEqual(["Legend is larger than the plot area."], [str(warning) for warning in warnings])
		self.assertEqual(0, warnings[0].ShapeCount)
