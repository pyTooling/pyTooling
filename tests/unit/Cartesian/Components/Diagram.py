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
Unit tests for :mod:`pyTooling.Cartesian2D.Components.Diagram`.
"""
from typing                                   import Any

from pyTooling.Cartesian2D.Drawing            import Font
from pyTooling.Cartesian2D.Components.Diagram import Axis, AxisSide, Tick, TimeAxis
from pyTooling.Cartesian2D.Components.Style   import DiagramStyle
from pyTooling.MetaClasses                    import AbstractClassError
from pyTooling.Testing                        import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


# The font is 10 high and 5 wide, the padding is 6: labels of 4 characters need ticks with a distance of 32.
STYLE = DiagramStyle(Font("sans-serif", 10, characterWidth=0.5), smallFont=Font("sans-serif", 10, characterWidth=0.5))


class Ticks(Testcase):
	def test_Properties(self) -> None:
		tick = Tick(60, 12.5, "1:00")

		self.assertEqual(60, tick.Value)
		self.assertEqual(12.5, tick.Position)
		self.assertEqual("1:00", tick.Label)

	def test_None(self) -> None:
		for name in ("value", "position", "label"):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = Tick(**{"value": 1, "position": 1, "label": "1", name: None})

				self.assertEqual(f"Parameter '{name}' is None.", str(context.exception))

	def test_Type(self) -> None:
		for name, value, typeName in (
			("value",    "1", "'float' or 'int'"),
			("position", "1", "'float' or 'int'"),
			("label",    1,   "'str'")
		):
			with self.subTest(name=name):
				with self.assertRaises(TypeError) as context:
					_ = Tick(**{"value": 1, "position": 1, "label": "1", name: value})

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


class TimeAxes(AxisParameters):
	def _Labels(self, begin: float, end: float, length: float) -> list[str]:
		"""
		Compute the labels of a time axis.

		:param begin:  Time at the left end in seconds.
		:param end:    Time at the right end in seconds.
		:param length: Length of the axis.
		:returns:      The labels.
		"""
		return [tick.Label for tick in TimeAxis(begin, end, length).ComputeTicks(STYLE)]

	def test_Properties(self) -> None:
		axis = TimeAxis(10, 70.5, 200, title="time", side=AxisSide.Bottom)

		self.assertEqual(10, axis.Begin)
		self.assertEqual(70.5, axis.End)
		self.assertEqual(200, axis.Length)
		self.assertEqual("time", axis.Title)
		self.assertIs(AxisSide.Bottom, axis.Side)

	def test_Defaults(self) -> None:
		axis = TimeAxis(0, 60, 200)

		self.assertIsNone(axis.Title)
		self.assertIs(AxisSide.Top, axis.Side)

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
		ticks = TimeAxis(0, 150, 100).ComputeTicks(STYLE)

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
				ticks = TimeAxis(0, end, length).ComputeTicks(STYLE)

				self.assertEqual(step, ticks[1].Value - ticks[0].Value)
				self.assertEqual(end // step + 1, len(ticks))

	def test_Ticks_Overlap(self) -> None:
		"""No label comes closer to its neighbor than two paddings, whatever the range and length are."""
		for end in (0.004, 0.7, 1, 42, 599, 3599, 3600, 80000, 1000000):
			for length in (50, 333, 1000):
				with self.subTest(end=end, length=length):
					ticks = TimeAxis(0, end, length).ComputeTicks(STYLE)
					for left, right in zip(ticks, ticks[1:]):
						distance = (len(left.Label) + len(right.Label)) * 2.5 + 12
						self.assertGreaterEqual(right.Position - left.Position, distance - 1e-6)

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
		self.assertEqual(16, TimeAxis(0, 60, 200).ComputeThickness(STYLE))
		self.assertEqual(29, TimeAxis(0, 60, 200, title="time").ComputeThickness(STYLE))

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
			("side",   "top", "'AxisSide'")
		):
			with self.subTest(name=name):
				with self.assertRaises(TypeError) as context:
					_ = TimeAxis(**{"begin": 0, "end": 60, "length": 200, name: value})

				self.assertEqual(f"Parameter '{name}' is not of type {typeName}.", str(context.exception))

	def test_Value(self) -> None:
		for name, value, message in (
			("end",    0,  "Parameter 'end' isn't greater than parameter 'begin'."),
			("length", 0,  "Parameter 'length' isn't positive."),
			("title",  "", "Parameter 'title' is empty.")
		):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = TimeAxis(**{"begin": 0, "end": 60, "length": 200, name: value})

				self.assertEqual(message, str(context.exception))
