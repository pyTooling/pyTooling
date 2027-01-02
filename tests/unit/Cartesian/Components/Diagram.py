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
from typing                                   import Any, Optional as Nullable

from pyTooling.Cartesian2D                    import AlreadyOwnedError
from pyTooling.Cartesian2D.Drawing            import Font, LineSegment2D, Text, VerticalAnchor
from pyTooling.Cartesian2D.Components.Diagram import Axis, AxisSide, Category, CategoryAxis, CategoryNotFoundError, \
                                                     DuplicateCategoryIDError, Tick, TimeAxis, TimeUnit
from pyTooling.Cartesian2D.Components.Style   import DiagramStyle, TextStyle
from pyTooling.MetaClasses                    import AbstractClassError
from pyTooling.Testing                        import Testcase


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

	def test_Position_Parameter(self) -> None:
		axis = TimeAxis(0, 60, 200)

		with self.assertRaises(ValueError) as context:
			_ = axis.Position(None)

		self.assertEqual("Parameter 'seconds' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = axis.Position("1:00")

		self.assertEqual("Parameter 'seconds' is not of type 'float' or 'int'.", str(context.exception))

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
				label =  TimeAxis(0, 3 * primary, 1)._FormatTime(3 * primary, 1 if primary < 1 else 0)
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

	def test_Thickness_Style(self) -> None:
		self._CheckStyle(TimeAxis(0, 60, 200).ComputeThickness)

	def test_None(self) -> None:
		for name in ("begin", "end", "length", "side"):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = TimeAxis(**{"begin": 0, "end": 60, "length": 200, name: None})

				self.assertEqual(f"Parameter '{name}' is None.", str(context.exception))

	def test_Type(self) -> None:
		for name, value, typeName in (
			("begin",  "0",   "'float' or 'int'"),
			("end",    "60",  "'float' or 'int'"),
			("length", "200", "'float' or 'int'"),
			("title",  1,     "'str'"),
			("unit",   "min", "'TimeUnit'"),
			("side",   "top", "'AxisSide'")
		):
			with self.subTest(name=name):
				with self.assertRaises(TypeError) as context:
					_ = TimeAxis(**{"begin": 0, "end": 60, "length": 200, name: value})

				self.assertEqual(f"Parameter '{name}' is not of type {typeName}.", str(context.exception))

	def test_Value(self) -> None:
		for name, value, message in (
			("end",    0,             "Parameter 'end' isn't greater than parameter 'begin'."),
			("length", 0,             "Parameter 'length' isn't positive."),
			("title",  "",            "Parameter 'title' is empty."),
			("side",   AxisSide(0),   "Parameter 'side' isn't a combination of 'AxisSide.Top' and 'AxisSide.Bottom'."),
			("side",   AxisSide.Left, "Parameter 'side' isn't a combination of 'AxisSide.Top' and 'AxisSide.Bottom'.")
		):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = TimeAxis(**{"begin": 0, "end": 60, "length": 200, name: value})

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
		for side in (AxisSide.Right, AxisSide.Left | AxisSide.Right):
			with self.subTest(side=side):
				self.assertEqual(side, CategoryAxis(20, side=side).Side)

		for side in (AxisSide(0), AxisSide.Top, AxisSide.Left | AxisSide.Top):
			with self.subTest(side=side):
				with self.assertRaises(ValueError) as context:
					_ = CategoryAxis(20, side=side)

				self.assertEqual(
					"Parameter 'side' isn't a combination of 'AxisSide.Left' and 'AxisSide.Right'.", str(context.exception)
				)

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
			("side",         "left",     "Parameter 'side' is not of type 'AxisSide'.")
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

	def test_CategoryAxis_Grid(self) -> None:
		"""Every second category has a stripe, beginning with the first one."""
		axis = CategoryAxis(20, (Category("Build"), Category("Link"), Category("Test")))

		self.assertEqual(
			[(30, 70, 230, 90), (30, 110, 230, 130)],
			[stripe.BoundingBox.ToTuple() for stripe in axis._CreateGrid(STYLE, 30, 70, 230, 130)]
		)
		self.assertEqual([], axis._CreateGrid(DiagramStyle(stripeFill=None), 30, 70, 230, 130))
