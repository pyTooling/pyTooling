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
Unit tests for :mod:`pyTooling.Cartesian2D.Components.Plot`.
"""
from typing                                   import Any, Iterable

from pyTooling.Cartesian2D                    import AlreadyOwnedError
from pyTooling.Cartesian2D.Drawing            import Fill, RGBAColor, Rectangle
from pyTooling.Cartesian2D.Groups             import Group2D
from pyTooling.Cartesian2D.Render.SVG         import SVGRenderer
from pyTooling.Cartesian2D.Components.Diagram import AxisSide, Category, CategoryAxis, CategoryNotFoundError, \
                                                     DiagramBox, NumberAxis
from pyTooling.Cartesian2D.Components.Plot    import BarArrangement, BarPlot, BarSeries, OutOfRangeWarning, Plot, \
                                                     PlotComponent, Series
from pyTooling.MetaClasses                    import AbstractClassError
from pyTooling.Testing                        import Testcase
from pyTooling.Warning                        import WarningCollector


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


BLUE =  Fill(RGBAColor(0, 0, 255))
GREEN = Fill(RGBAColor(0, 255, 0))


class PlotTestcase(Testcase):
	"""The plot area has two categories with the IDs ``a`` and ``b``, each of the size 40, and a length of 100."""

	@staticmethod
	def _Axes(begin: float = 0, end: float = 10, isHorizontal: bool = False) -> tuple[CategoryAxis, NumberAxis]:
		"""
		Create the axes of a plot.

		:param begin:        Optional, begin of the value axis. Default: ``0``.
		:param end:          Optional, end of the value axis. Default: ``10``.
		:param isHorizontal: Optional, if ``True``, the value axis is horizontal. Default: ``False``.
		:returns:            A 2-tuple consisting of:

		                     * The category axis.
		                     * The value axis.
		"""
		categories = (Category("A", categoryID="a"), Category("B", categoryID="b"))
		if isHorizontal:
			return CategoryAxis(40, categories), NumberAxis(begin, end, 100, side=AxisSide.Bottom)

		return CategoryAxis(40, categories, side=AxisSide.Bottom), NumberAxis(begin, end, 100)

	@staticmethod
	def _Boxes(groups: Iterable[Group2D]) -> list[tuple[float, float, float, float]]:
		"""
		Collect the bounding boxes of the bars.

		:param groups: The groups of the bars.
		:returns:      The bounding boxes, rounded to one decimal.
		"""
		return [
			tuple(round(number, 1) for number in shape.BoundingBox.ToTuple())
			for group in groups for shape in group.Children if isinstance(shape, Rectangle)
		]


class AbstractClasses(Testcase):
	def test_Abstract(self) -> None:
		for cls in (PlotComponent, Plot, Series):
			with self.subTest(cls=cls):
				with self.assertRaises(AbstractClassError):
					_ = cls("a", "b")


class BarSeriesProperties(PlotTestcase):
	def test_Properties(self) -> None:
		plot =   BarPlot(*self._Axes())
		values = {"a": 1, "b": None}
		series = BarSeries("v1", values, BLUE, parent=plot)

		self.assertEqual("v1", series.Name)
		self.assertEqual(values, series.Values)
		self.assertIs(BLUE, series.Fill)
		self.assertIs(plot, series.Parent)

	def test_Copy(self) -> None:
		"""The series has a dictionary of its own."""
		values =      {"a": 1}
		series =      BarSeries("v1", values, BLUE)
		values["b"] = 2

		self.assertEqual({"a": 1}, series.Values)
		self.assertIsNone(series.Parent)

	def test_Parameters(self) -> None:
		for name, value, error, message in (
			("name",   None,                ValueError, "Parameter 'name' is None."),
			("name",   1,                   TypeError,  "Parameter 'name' is not of type 'str'."),
			("name",   "",                  ValueError, "Parameter 'name' is empty."),
			("values", None,                ValueError, "Parameter 'values' is None."),
			("values", [1, 2],              TypeError,  "Parameter 'values' is not a mapping."),
			("values", {"a": "1"},          TypeError,  "A value of parameter 'values' is not of type 'float' or 'int'."),
			("values", {"a": float("nan")}, ValueError, "A value of parameter 'values' isn't finite."),
			("fill",   None,                ValueError, "Parameter 'fill' is None."),
			("fill",   "blue",              TypeError,  "Parameter 'fill' is not of type 'Fill'."),
			("parent", "plot",              TypeError,  "Parameter 'parent' is not of type 'BarPlot'.")
		):
			with self.subTest(name=name, value=value):
				with self.assertRaises(error) as context:
					_ = BarSeries(**{"name": "v1", "values": {"a": 1}, "fill": BLUE, name: value})

				self.assertEqual(message, str(context.exception))

	def test_NotFinite_Note(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = BarSeries("v1", {"a": float("inf")}, BLUE)

		self.assertEqual(["Got value 'inf' for key 'a'. Use 'None' for a missing value."], context.exception.__notes__)


class BarPlots(PlotTestcase):
	def test_Members(self) -> None:
		self.assertEqual([("SideBySide", 0), ("Stacked", 1)], [(member.name, member.value) for member in BarArrangement])

	def test_Properties(self) -> None:
		keyAxis, valueAxis = self._Axes()
		first =  BarSeries("v1", {"a": 1}, BLUE)
		plot =   BarPlot(keyAxis, valueAxis, (first, ), arrangement=BarArrangement.Stacked, barWidth=0.5)
		second = BarSeries("v2", {"a": 2}, GREEN, parent=plot)

		self.assertIs(keyAxis, plot.KeyAxis)
		self.assertIs(valueAxis, plot.ValueAxis)
		self.assertEqual((first, second), plot.Series)
		self.assertIs(plot, first.Parent)
		self.assertIs(BarArrangement.Stacked, plot.Arrangement)
		self.assertEqual(0.5, plot.BarWidth)

	def test_Defaults(self) -> None:
		plot = BarPlot(*self._Axes())

		self.assertEqual((), plot.Series)
		self.assertIs(BarArrangement.SideBySide, plot.Arrangement)
		self.assertEqual(0.7, plot.BarWidth)

	def test_Size(self) -> None:
		"""It's the size of the plot area, also after a category was added."""
		keyAxis, valueAxis = self._Axes()
		plot = BarPlot(keyAxis, valueAxis)

		self.assertEqual((80, 100), (plot.Size.Width, plot.Size.Height))

		Category("C", parent=keyAxis)
		self.assertEqual((120, 100), (plot.Size.Width, plot.Size.Height))

		size = BarPlot(*self._Axes(isHorizontal=True)).Size
		self.assertEqual((100, 80), (size.Width, size.Height))

	def test_Parameters(self) -> None:
		keyAxis, valueAxis = self._Axes()
		series = "An element of parameter 'series' is"
		for name, value, error, message in (
			("keyAxis",     None,       ValueError, "Parameter 'keyAxis' is None."),
			("keyAxis",     valueAxis,  TypeError,  "Parameter 'keyAxis' is not of type 'CategoryAxis'."),
			("valueAxis",   None,       ValueError, "Parameter 'valueAxis' is None."),
			("valueAxis",   keyAxis,    TypeError,  "Parameter 'valueAxis' is not of type 'RangeAxis'."),
			("series",      5,          TypeError,  "Parameter 'series' is not iterable."),
			("series",      (None, ),   ValueError, f"{series} None."),
			("series",      ("v1", ),   TypeError,  f"{series} not of type 'BarSeries'."),
			("arrangement", None,       ValueError, "Parameter 'arrangement' is None."),
			("arrangement", "stacked",  TypeError,  "Parameter 'arrangement' is not of type 'BarArrangement'."),
			("barWidth",    None,       ValueError, "Parameter 'barWidth' is None."),
			("barWidth",    "1",        TypeError,  "Parameter 'barWidth' is not of type 'float' or 'int'."),
			("barWidth",    0,          ValueError, "Parameter 'barWidth' isn't greater than 0 and at most 1."),
			("barWidth",    1.1,        ValueError, "Parameter 'barWidth' isn't greater than 0 and at most 1.")
		):
			with self.subTest(name=name, value=value):
				with self.assertRaises(error) as context:
					_ = BarPlot(**{"keyAxis": keyAxis, "valueAxis": valueAxis, name: value})

				self.assertEqual(message, str(context.exception))

	def test_SameDirection(self) -> None:
		keyAxis, _ = self._Axes()

		with self.assertRaises(ValueError) as context:
			_ = BarPlot(keyAxis, NumberAxis(0, 10, 100, side=AxisSide.Top))

		self.assertEqual("Parameter 'valueAxis' has the same direction as parameter 'keyAxis'.", str(context.exception))

	def test_AlreadyOwned(self) -> None:
		series = BarSeries("v1", {"a": 1}, BLUE, parent=BarPlot(*self._Axes()))

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = BarPlot(*self._Axes(), (series, ))

		self.assertEqual("Series is owned by a plot already.", str(context.exception))


class BarDrawings(PlotTestcase):
	"""A category is 40 wide, so its bars are 20 wide with half of this width."""

	def _Draw(
		self,
		*values:      dict[str, float],
		range:        tuple[float, float] = (0, 10),
		isHorizontal: bool = False,
		**arguments:  Any
	) -> Group2D:
		"""
		Draw a plot of bars.

		:param values:       Values of a series.
		:param range:        Optional, begin and end of the value axis. Default: ``(0, 10)``.
		:param isHorizontal: Optional, if ``True``, the value axis is horizontal. Default: ``False``.
		:param arguments:    Further arguments of the plot.
		:returns:            The group of all bars.
		"""
		series = [BarSeries(f"v{index}", value, BLUE) for index, value in enumerate(values, start=1)]
		return BarPlot(*self._Axes(*range, isHorizontal), series, **{"barWidth": 0.5, **arguments}).Draw()

	def test_Empty(self) -> None:
		self.assertEqual((), BarPlot(*self._Axes()).Draw().Children)

	def test_Vertical(self) -> None:
		"""A bar is in the middle of its category. Negative values grow downwards from zero."""
		drawing = self._Draw({"a": 4, "b": -2}, range=(-10, 10))

		self.assertEqual(("pytooling-diagram-bars", ), drawing.CSSClasses)
		self.assertEqual([(10, 30, 30, 50), (50, 50, 70, 60)], self._Boxes(drawing.Children))

	def test_Horizontal(self) -> None:
		drawing = self._Draw({"a": 4, "b": -2}, range=(-10, 10), isHorizontal=True)

		self.assertEqual([(50, 10, 70, 30), (40, 50, 50, 70)], self._Boxes(drawing.Children))

	def test_SideBySide(self) -> None:
		"""Two series share the width of 20, with a distance of 1. A missing value leaves its room empty."""
		drawing = self._Draw({"a": 4, "b": None}, {"a": 6, "b": 2})

		self.assertEqual(
			[(10.5, 60, 19.5, 100), (20.5, 40, 29.5, 100), (60.5, 80, 69.5, 100)], self._Boxes(drawing.Children)
		)

	def test_Stacked(self) -> None:
		"""Positive and negative values are stacked on both sides of zero."""
		drawing = self._Draw(
			{"a": 4, "b": -2}, {"a": -1, "b": -3}, {"a": 3, "b": 1}, range=(-10, 10), arrangement=BarArrangement.Stacked
		)

		self.assertEqual(
			[
				(10, 30, 30, 50), (50, 50, 70, 60),
				(10, 50, 30, 55), (50, 60, 70, 75),
				(10, 15, 30, 30), (50, 45, 70, 50)
			],
			self._Boxes(drawing.Children)
		)

	def test_Zero(self) -> None:
		"""A value of zero has no area, but a group with its tooltip."""
		drawing = self._Draw({"a": 0, "b": 5})

		self.assertEqual(2, len(drawing.Children))
		self.assertEqual([(50, 50, 70, 100)], self._Boxes(drawing.Children))
		self.assertEqual("v1\nA: 0", drawing.Children[0].Tooltip)

	def test_Tooltip(self) -> None:
		drawing = self._Draw({"a": 4.5, "b": 2}, {"b": 3})

		self.assertEqual(["v1\nA: 4.5", "v1\nB: 2", "v2\nB: 3"], [group.Tooltip for group in drawing.Children])

	def test_OutOfRange_RoundingError(self) -> None:
		"""The sum of 0.1 and 0.2 is a bit more than 0.3, where the axis ends."""
		for values in ((0.1, 0.2), (-0.1, -0.2)):
			with self.subTest(values=values):
				names = CategoryAxis(60, (Category("Linux", categoryID="lin"), ), side=AxisSide.Bottom)
				axis =  NumberAxis.FromValues((sum(values), ), 100)
				plot =  BarPlot(names, axis, arrangement=BarArrangement.Stacked)
				for value in values:
					BarSeries(f"size {value}", {"lin": value}, Fill(RGBAColor(0, 114, 178)), parent=plot)

				with WarningCollector() as collector:
					plot.Draw()

				self.assertEqual(0.3, max(abs(axis.Begin), abs(axis.End)))
				self.assertEqual([], collector.Warnings)

	def test_OutOfRange(self) -> None:
		"""The bar reaches beyond the plot area, and a warning says so."""
		for values, arguments, message, box in (
			(({"a": 12}, ),          {},                                      "Value 12", (10, -20, 30, 100)),
			(({"a": 8}, {"a": 4.5}), {"arrangement": BarArrangement.Stacked}, "Value 12.5", (10, -25, 30, 20))
		):
			with self.subTest(values=values):
				with WarningCollector() as warnings:
					drawing = self._Draw(*values, **arguments)

				self.assertEqual(1, len(warnings))
				self.assertIsInstance(warnings[0], OutOfRangeWarning)
				self.assertEqual(f"{message} is outside of the axis from 0 to 10.", str(warnings[0]))
				self.assertEqual(float(message.split()[1]), warnings[0].Value)
				self.assertEqual(box, self._Boxes(drawing.Children)[-1])

	def test_NoZero(self) -> None:
		"""If the axis has no zero, the bars begin at the end of the axis, which is nearer to zero."""
		for range, value, box in (
			((5, 15),    10,  (10, 50, 30, 100)),
			((-15, -5), -10,  (10, 0, 30, 50))
		):
			with self.subTest(range=range):
				with WarningCollector() as warnings:
					drawing = self._Draw({"a": value}, range=range)

				self.assertEqual(["Bars don't begin at zero, which is outside of the axis."], [str(w) for w in warnings])
				self.assertEqual([box], self._Boxes(drawing.Children))

	def test_UnknownCategory(self) -> None:
		with self.assertRaises(CategoryNotFoundError):
			_ = self._Draw({"c": 1})

	def test_Draw_Parameters(self) -> None:
		"""The group has the identifier, the further classes, and the tooltip of the caller."""
		drawing = BarPlot(*self._Axes()).Draw(identifier="memory", cssClasses=("wide", ), tooltip="Memory")

		self.assertEqual("memory", drawing.Identifier)
		self.assertEqual(("pytooling-diagram-bars", "wide"), drawing.CSSClasses)
		self.assertEqual("Memory", drawing.Tooltip)

	def test_Diagram(self) -> None:
		"""The drawing is added to the plot area of a diagram without an offset."""
		keyAxis, valueAxis = self._Axes()
		box =  DiagramBox((keyAxis, valueAxis))
		plot = BarPlot(keyAxis, valueAxis, (BarSeries("v1", {"a": 4}, BLUE), ))
		box.PlotArea.AddChild(plot.Draw())
		image = SVGRenderer(box.Draw()).Render()

		self.assertIn('class="pytooling-diagram-bars"', image)
		self.assertIn("A: 4</title>", image)
