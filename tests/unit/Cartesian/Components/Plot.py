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
from typing                                     import Any, Iterable, Optional as Nullable

from pyTooling.Cartesian2D                      import AlreadyOwnedError, Point2D
from pyTooling.Cartesian2D.Drawing              import Circle, CircleMarker, CurrentColor, Fill, Font, HatchFill, \
                                                       Polyline, RGBAColor, Rectangle, Stroke, Text, TextAlignment, \
                                                       VerticalAnchor
from pyTooling.Cartesian2D.Groups               import Canvas2D, Group2D, YAxisDirection
from pyTooling.Cartesian2D.Render.SVG           import SVGRenderer
from pyTooling.Cartesian2D.Components.Diagram   import AxisSide, Category, CategoryAxis, CategoryNotFoundError, \
                                                       DiagramBox, LegendPosition, NotInSameDiagramError, NumberAxis, \
                                                       OutOfRangeError, PlotElement
from pyTooling.Cartesian2D.Components.Plot      import Bar, BarArrangement, BarPlot, BarSeries, DuplicateBarError, \
                                                       LinePlot, LineSeries, Plot, Series, TruncatedBarsWarning, \
                                                       ValueOmittedWarning
from pyTooling.Cartesian2D.Components.Structure import Compartment, StructureBox
from pyTooling.Cartesian2D.Components.Style     import DiagramStyle
from pyTooling.MetaClasses                      import AbstractClassError
from pyTooling.Testing                          import Testcase
from pyTooling.Warning                          import WarningCollector


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


BLUE =  Fill(RGBAColor(0, 0, 255))
GREEN = Fill(RGBAColor(0, 255, 0))
LINE =  Stroke(2, RGBAColor(0, 0, 255))
BLACK = Fill(RGBAColor(0, 0, 0))
WHITE = Fill(RGBAColor(255, 255, 255))

# The values are 10 high, and a character is 5 wide.
STYLE = DiagramStyle(Font("sans-serif", 10, characterWidth=0.5), smallFont=Font("sans-serif", 10, characterWidth=0.5))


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
		for cls in (PlotElement, Plot, Series):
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


class Bars(PlotTestcase):
	def test_Properties(self) -> None:
		series = BarSeries("v1", {"a": 1}, BLUE)
		first =  Bar("b", 2.5, fill=GREEN, parent=series)
		second = Bar("c", 3, parent=series)

		self.assertEqual(("b", 2.5, GREEN), (first.CategoryID, first.Value, first.Fill))
		self.assertIs(series, first.Parent)
		self.assertIsNone(second.Fill)
		self.assertEqual((first, second), series.Bars)
		self.assertEqual({"a": 1, "b": 2.5, "c": 3}, series.Values)
		self.assertIsNone(Bar("a", 1).Parent)

	def test_Duplicate(self) -> None:
		"""A category has one value, also if it's a missing one."""
		series = BarSeries("v1", {"a": 1, "b": None}, BLUE)
		for categoryID in ("a", "b"):
			with self.subTest(categoryID=categoryID):
				with self.assertRaises(DuplicateBarError) as context:
					_ = Bar(categoryID, 2, parent=series)

				self.assertEqual("Series has a value for this category already.", str(context.exception))
				self.assertEqual((), series.Bars)

	def test_Parameters(self) -> None:
		for name, value, error, message in (
			("categoryID", None,         ValueError, "Parameter 'categoryID' is None."),
			("categoryID", [],           TypeError,  "Parameter 'categoryID' is not hashable."),
			("value",      None,         ValueError, "Parameter 'value' is None."),
			("value",      "1",          TypeError,  "Parameter 'value' is not of type 'float' or 'int'."),
			("value",      float("nan"), ValueError, "Parameter 'value' isn't finite."),
			("fill",       "blue",       TypeError,  "Parameter 'fill' is not of type 'Fill'."),
			("parent",     "v1",         TypeError,  "Parameter 'parent' is not of type 'BarSeries'.")
		):
			with self.subTest(name=name, value=value):
				with self.assertRaises(error) as context:
					_ = Bar(**{"categoryID": "a", "value": 1, name: value})

				self.assertEqual(message, str(context.exception))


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
			("barWidth",    1.1,        ValueError, "Parameter 'barWidth' isn't greater than 0 and at most 1."),
			("valueFormat", "%d",       TypeError,  "Parameter 'valueFormat' is not callable."),
			("parent",      "box",      TypeError,  "Parameter 'parent' is not of type 'DiagramBox'.")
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
		plot =   BarPlot(*self._Axes(*range, isHorizontal), series, **{"barWidth": 0.5, **arguments})
		return Group2D(children=plot._CreateElements(STYLE))

	def test_Empty(self) -> None:
		self.assertEqual([], BarPlot(*self._Axes())._CreateElements(STYLE))

	def test_Vertical(self) -> None:
		"""A bar is in the middle of its category. Negative values grow downwards from zero."""
		drawing = self._Draw({"a": 4, "b": -2}, range=(-10, 10))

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

				self.assertEqual(0.3, max(abs(axis.Begin), abs(axis.End)))
				self.assertEqual(2, len(plot._CreateElements(STYLE)))

	def test_OutOfRange(self) -> None:
		"""The exception names the value, or the sum of stacked values."""
		for values, arguments, value, series in (
			(({"a": 12}, ),          {},                                      "12",   "v1"),
			(({"b": 2, "a": -1}, ),  {},                                      "-1",   "v1"),
			(({"a": 8}, {"a": 4.5}), {"arrangement": BarArrangement.Stacked}, "12.5", "v2")
		):
			with self.subTest(values=values):
				with self.assertRaises(OutOfRangeError) as context:
					_ = self._Draw(*values, **arguments)

				self.assertEqual(f"Value {value} is outside of the axis from 0 to 10.", str(context.exception))
				self.assertEqual([f"Got series '{series}' and category with ID 'a'."], context.exception.__notes__)

	def test_NoZero(self) -> None:
		"""If the axis has no zero, the bars begin at the end of the axis, which is nearer to zero."""
		for range, value, box in (
			((5, 15),    10,  (10, 50, 30, 100)),
			((-15, -5), -10,  (10, 0, 30, 50))
		):
			with self.subTest(range=range):
				with WarningCollector() as warnings:
					drawing = self._Draw({"a": value}, range=range)

				self.assertIsInstance(warnings[0], TruncatedBarsWarning)
				self.assertEqual(["Bars don't begin at zero, which is outside of the axis."], [str(w) for w in warnings])
				self.assertEqual([box], self._Boxes(drawing.Children))

	def test_UnknownCategory(self) -> None:
		with self.assertRaises(CategoryNotFoundError):
			_ = self._Draw({"c": 1})

	def test_Bar_Fill(self) -> None:
		"""A bar with a color of its own is drawn in it, the others in the color of the series."""
		series = BarSeries("v1", {"a": 4}, BLUE)
		Bar("b", 6, fill=GREEN, parent=series)
		bars = BarPlot(*self._Axes(), (series, ), barWidth=0.5)._CreateElements(STYLE)

		self.assertEqual([(10, 60, 30, 100), (50, 40, 70, 100)], self._Boxes(bars))
		self.assertEqual([BLUE, GREEN], [group.Children[0].Fill for group in bars])


class Diagrams(PlotTestcase):
	@staticmethod
	def _Groups(box: DiagramBox) -> list[Group2D]:
		"""
		Draw a diagram, and collect the groups in its plot area.

		:param box: The diagram.
		:returns:   The groups, from back to front.
		"""
		plot = [group for group in box.Draw().Children if "pytooling-diagram-plot" in group.CSSClasses][0]
		return [child for child in plot.Children if isinstance(child, Group2D)]

	def test_Parent(self) -> None:
		"""A plot is added by parameter 'parent', or given to the diagram."""
		axes =   self._Axes()
		box =    DiagramBox(axes)
		first =  BarPlot(*axes, parent=box)
		second = BarPlot(*axes, parent=box)

		self.assertEqual((first, second), box.Plots)
		self.assertIs(box, first.Parent)

		axes = self._Axes()
		plot = BarPlot(*axes)
		self.assertIsNone(plot.Parent)

		box = DiagramBox(axes, plots=(plot, ))
		self.assertEqual((plot, ), box.Plots)
		self.assertIs(box, plot.Parent)

	def test_Draw(self) -> None:
		"""The bars are placed in the plot area, behind the shapes of the caller. A plot without bars isn't drawn."""
		axes = self._Axes()
		box =  DiagramBox(axes)
		plot = BarPlot(*axes, barWidth=0.5, parent=box)
		BarSeries("v1", {"a": 4}, BLUE, parent=plot)
		BarPlot(*axes, parent=box)
		box.PlotArea.AddChild(Rectangle(Point2D(0, 0), Point2D(5, 0), Point2D(5, 5), Point2D(0, 5), fill=GREEN))

		bars, shapes = self._Groups(box)
		x, y, _, _ =   shapes.BoundingBox.ToTuple()

		self.assertEqual(("pytooling-diagram-bars", ), bars.CSSClasses)
		self.assertEqual((x + 10, y + 60, x + 30, y + 100), bars.BoundingBox.ToTuple())

	def test_Draw_Twice(self) -> None:
		"""A series, which was added after the diagram was drawn, is in the next drawing."""
		axes = self._Axes()
		box =  DiagramBox(axes)
		plot = BarPlot(*axes, parent=box)
		self.assertEqual([], self._Groups(box))

		BarSeries("v1", {"a": 4}, BLUE, parent=plot)
		first =  SVGRenderer(box.Draw()).Render()
		second = SVGRenderer(box.Draw()).Render()

		self.assertIn('class="pytooling-diagram-bars"', first)
		self.assertIn("A: 4</title>", first)
		self.assertEqual(first, second)

	def test_Draw_OutOfRange(self) -> None:
		axes = self._Axes()
		box =  DiagramBox(axes, plots=(BarPlot(*axes, (BarSeries("v1", {"a": 11}, BLUE), )), ))

		with self.assertRaises(OutOfRangeError):
			_ = box.Draw()

	def test_NotInSameDiagram(self) -> None:
		"""Both axes of a plot have to be axes of the diagram."""
		keyAxis, valueAxis = self._Axes()
		box = DiagramBox((keyAxis, valueAxis))
		for plotAxes, name in (
			((self._Axes()[0], valueAxis), "keyAxis"),
			((keyAxis, self._Axes()[1]),   "valueAxis")
		):
			with self.subTest(name=name):
				with self.assertRaises(NotInSameDiagramError) as context:
					_ = BarPlot(*plotAxes, parent=box)

				self.assertEqual(f"Axis '{name}' of the plot isn't an axis of this diagram.", str(context.exception))
				self.assertEqual((), box.Plots)

	def test_AlreadyOwned(self) -> None:
		axes = self._Axes()
		plot = BarPlot(*axes, parent=DiagramBox(axes))

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = DiagramBox(self._Axes(), plots=(plot, ))

		self.assertEqual("Plot is owned by a diagram already.", str(context.exception))

	def test_Parameters(self) -> None:
		for value, error, message in (
			(5,         TypeError,  "Parameter 'plots' is not iterable."),
			((None, ),  ValueError, "An element of parameter 'plots' is None."),
			(("bar", ), TypeError,  "An element of parameter 'plots' is not of type 'PlotElement'.")
		):
			with self.subTest(value=value):
				with self.assertRaises(error) as context:
					_ = DiagramBox(self._Axes(), plots=value)

				self.assertEqual(message, str(context.exception))


class BarValues(PlotTestcase):
	"""A bar is 20 wide, which is enough for 4 characters. A value is at the distance 2 from its bar."""

	def _Draw(
		self,
		values:       dict[str, float],
		range:        tuple[float, float] = (0, 10),
		fill:         Fill = BLUE,
		isHorizontal: bool = False,
		others:       Nullable[dict[str, float]] = None,
		**arguments:  Any
	) -> list[Text]:
		"""
		Draw a plot of bars, and collect the written values.

		:param values:       Values of the first series.
		:param range:        Optional, begin and end of the value axis. Default: ``(0, 10)``.
		:param fill:         Optional, color of the bars. Default: blue.
		:param isHorizontal: Optional, if ``True``, the value axis is horizontal. Default: ``False``.
		:param others:       Optional, values of a second series. Default: ``None``, one series.
		:param arguments:    Further arguments of the plot.
		:returns:            The texts.
		"""
		series = [BarSeries("v1", values, fill)]
		if others is not None:
			series.append(BarSeries("v2", others, fill))

		arguments = {"barWidth": 0.5, "valueFormat": str, **arguments}
		plot =      BarPlot(*self._Axes(*range, isHorizontal), series, **arguments)
		drawing =   Group2D(children=plot._CreateElements(STYLE))
		# the canvas says, that the y-axis points down
		self._canvas = Canvas2D(YAxisDirection.Down, children=(drawing, ))
		return [shape for group in drawing.Children for shape in group.Children if isinstance(shape, Text)]

	def _CheckText(
		self, text: Text, x: float, y: float, alignment: TextAlignment, anchor: VerticalAnchor, fill: Fill
	) -> None:
		"""
		Check the position and the color of a value.

		:param text:      The text.
		:param x:         Expected horizontal position.
		:param y:         Expected vertical position.
		:param alignment: Expected horizontal alignment.
		:param anchor:    Expected vertical alignment.
		:param fill:      Expected color.
		"""
		self.assertAlmostEqual(x, text.Position.X)
		self.assertAlmostEqual(y, text.Position.Y)
		self.assertEqual((alignment, anchor, fill), (text.Alignment, text.Anchor, text.Fill))

	def test_Vertical(self) -> None:
		"""The value is at the outer end of the bar: above a positive one, and below a negative one."""
		positive, negative = self._Draw({"a": 4, "b": -2}, (-10, 10))

		self.assertEqual(("4", "-2"), (positive.Content, negative.Content))
		self.assertIs(STYLE.SmallFont, positive.Font)
		self._CheckText(positive, 20, 28, TextAlignment.Center, VerticalAnchor.Bottom, STYLE.TextFill)
		self._CheckText(negative, 60, 62, TextAlignment.Center, VerticalAnchor.Top, STYLE.TextFill)

	def test_Horizontal(self) -> None:
		positive, negative = self._Draw({"a": 4, "b": -2}, (-10, 10), isHorizontal=True)

		self._CheckText(positive, 72, 20, TextAlignment.Left, VerticalAnchor.Middle, STYLE.TextFill)
		self._CheckText(negative, 38, 60, TextAlignment.Right, VerticalAnchor.Middle, STYLE.TextFill)

	def test_Zero(self) -> None:
		text, = self._Draw({"a": 0})

		self._CheckText(text, 20, 98, TextAlignment.Center, VerticalAnchor.Bottom, STYLE.TextFill)

	def test_Within(self) -> None:
		"""At the end of the axis, the value is within its bar, in black or white."""
		for fill, color in (
			(BLUE,                                WHITE),
			(GREEN,                               BLACK),
			(Fill(RGBAColor(0, 0, 255, 0.3)),     STYLE.TextFill),
			(Fill(CurrentColor()),                STYLE.TextFill),
			(HatchFill(BLUE.Color),               STYLE.TextFill),
			(HatchFill(BLUE.Color, background=GREEN.Color), BLACK)
		):
			with self.subTest(fill=fill):
				high, low = self._Draw({"a": 10, "b": -10}, (-10, 10), fill)

				self._CheckText(high, 20, 2, TextAlignment.Center, VerticalAnchor.Top, color)
				self._CheckText(low, 60, 98, TextAlignment.Center, VerticalAnchor.Bottom, color)

	def test_Within_Horizontal(self) -> None:
		high, low = self._Draw({"a": 10, "b": -10}, (-10, 10), isHorizontal=True)

		self._CheckText(high, 98, 20, TextAlignment.Right, VerticalAnchor.Middle, WHITE)
		self._CheckText(low, 2, 60, TextAlignment.Left, VerticalAnchor.Middle, WHITE)

	def test_OtherSide(self) -> None:
		"""A short bar at the end of the axis has its value on the other side of zero."""
		text, = self._Draw({"a": -1}, (-1, 9))

		self._CheckText(text, 20, 88, TextAlignment.Center, VerticalAnchor.Bottom, STYLE.TextFill)

	def test_Turned(self) -> None:
		"""If one value is wider than its bar, all are turned. They begin or end at the bar."""
		positive, negative = self._Draw({"a": 4.125, "b": -2}, (-10, 10))

		self.assertEqual((270, 270), (positive.Rotation, negative.Rotation))
		self._CheckText(positive, 20, 50 - 4.125 * 5 - 2, TextAlignment.Left, VerticalAnchor.Middle, STYLE.TextFill)
		self._CheckText(negative, 60, 62, TextAlignment.Right, VerticalAnchor.Middle, STYLE.TextFill)

	def test_Turned_Within(self) -> None:
		high, _ = self._Draw({"a": 10, "b": 4.125})

		self._CheckText(high, 20, 2, TextAlignment.Right, VerticalAnchor.Middle, WHITE)

	def test_Stacked(self) -> None:
		"""The values are in the middle of the bars."""
		first, second = self._Draw({"a": 4}, others={"a": 2}, arrangement=BarArrangement.Stacked)

		self._CheckText(first, 20, 75, TextAlignment.Center, VerticalAnchor.Top, WHITE)
		self._CheckText(second, 20, 45, TextAlignment.Center, VerticalAnchor.Top, WHITE)

	def test_InPlotArea(self) -> None:
		"""No value leaves the plot area, whatever its bar is."""
		for isHorizontal in (False, True):
			for range in ((0, 10), (-10, 0), (-1, 9), (-5, 5)):
				for step in (0, 0.1, 1, 2, 5, 8, 9.9, 10):
					value = range[0] + step
					with self.subTest(isHorizontal=isHorizontal, range=range, value=value):
						text, = self._Draw({"a": value}, range, isHorizontal=isHorizontal, valueFormat=lambda v: f"{v:.0f}")
						box =   text.BoundingBox

						self.assertGreaterEqual(box.MinX if isHorizontal else box.MinY, 0)
						self.assertLessEqual(box.MaxX if isHorizontal else box.MaxY, 100)

	def test_Omitted(self) -> None:
		"""A value without room isn't written. A warning names it, and the tooltip has it."""
		for name, arguments in (
			("bar is too narrow",        {"barWidth": 0.1}),
			("stacked bar is too short", {"arrangement": BarArrangement.Stacked})
		):
			with self.subTest(name=name):
				with WarningCollector() as warnings:
					texts = self._Draw({"a": 1}, **arguments)

				self.assertEqual([], texts)
				self.assertEqual(1, len(warnings))
				self.assertIsInstance(warnings[0], ValueOmittedWarning)
				self.assertEqual("No room for the value '1' of series 'v1'.", str(warnings[0]))
				self.assertEqual(["Got category with ID 'a'."], warnings[0].__notes__)
				self.assertEqual(("v1", "1"), (warnings[0].Series.Name, warnings[0].Text))

	def test_Diagram(self) -> None:
		"""A diagram draws the values in its own style."""
		axes = self._Axes()
		box =  DiagramBox(axes, style=STYLE)
		BarPlot(*axes, (BarSeries("v1", {"a": 4}, BLUE), ), valueFormat="{} MiB".format, parent=box)

		image = SVGRenderer(box.Draw()).Render()
		self.assertIn(">4 MiB</text>", image)

	def test_EmptyText(self) -> None:
		"""The caller can leave out values."""
		with WarningCollector() as warnings:
			texts = self._Draw({"a": 1, "b": 5}, valueFormat=lambda value: "" if value < 2 else str(value))

		self.assertEqual(["5"], [text.Content for text in texts])
		self.assertEqual(0, len(warnings))

	def test_Tooltip(self) -> None:
		"""The tooltip has the formatted value."""
		plot = BarPlot(*self._Axes(), (BarSeries("v1", {"a": 4}, BLUE), ), valueFormat=lambda value: f"{value} MiB")

		self.assertEqual("v1\nA: 4 MiB", plot._CreateElements(STYLE)[0].Tooltip)


class LineSeriesProperties(Testcase):
	def test_Properties(self) -> None:
		axes =   (NumberAxis(0, 4, 200, side=AxisSide.Bottom), NumberAxis(0, 10, 100))
		plot =   LinePlot(*axes)
		marker = CircleMarker(6)
		series = LineSeries("v1", {0: 1, 1: None}, LINE, marker, parent=plot)

		self.assertEqual({0: 1, 1: None}, series.Values)
		self.assertIs(LINE, series.Stroke)
		self.assertIs(marker, series.Marker)
		self.assertIs(plot, series.Parent)
		self.assertEqual((series, ), plot.Series)
		self.assertIsNone(LineSeries("v1", {}, LINE).Marker)

	def test_Parameters(self) -> None:
		for name, value, error, message in (
			("values", {0: "1"}, TypeError,  "A value of parameter 'values' is not of type 'float' or 'int'."),
			("stroke", None,     ValueError, "Parameter 'stroke' is None."),
			("stroke", "blue",   TypeError,  "Parameter 'stroke' is not of type 'Stroke'."),
			("marker", "dot",    TypeError,  "Parameter 'marker' is not of type 'Marker'."),
			("parent", "plot",   TypeError,  "Parameter 'parent' is not of type 'LinePlot'.")
		):
			with self.subTest(name=name, value=value):
				with self.assertRaises(error) as context:
					_ = LineSeries(**{"name": "v1", "values": {0: 1}, "stroke": LINE, name: value})

				self.assertEqual(message, str(context.exception))


class LineDrawings(Testcase):
	"""The plot area is 200 wide and 100 high. A key is 50 wide, and a value is 10 high."""

	def _Draw(self, *series: LineSeries, **arguments: Any) -> Group2D:
		"""
		Draw a plot of lines.

		:param series:    The series.
		:param arguments: Further arguments of the plot.
		:returns:         The group of all shapes.
		"""
		axes =    (NumberAxis(0, 4, 200, side=AxisSide.Bottom), NumberAxis(0, 10, 100))
		drawing = Group2D(children=LinePlot(*axes, series, **arguments)._CreateElements(STYLE))
		# the canvas says, that the y-axis points down
		self._canvas = Canvas2D(YAxisDirection.Down, children=(drawing, ))
		return drawing

	def _Values(self, *series: LineSeries) -> dict[str, tuple[float, float]]:
		"""
		Draw a plot of lines with values.

		:param series: The series.
		:returns:      The center of each written value, by its text.
		"""
		texts = [shape for shape in self._Draw(*series, valueFormat=str).Children if isinstance(shape, Text)]
		return {text.Content: (text.Position.X, text.Position.Y + 5) for text in texts}

	def test_Line(self) -> None:
		drawing = self._Draw(LineSeries("v1", {0: 1, 2: 5, 4: 3}, LINE))
		group,  = drawing.Children
		line,   = group.Children

		self.assertIsInstance(line, Polyline)
		self.assertIs(LINE, line.Stroke)
		self.assertEqual([(0, 90), (100, 50), (200, 70)], [point.ToTuple() for point in line.Points])
		self.assertEqual("v1", group.Tooltip)

	def test_Order(self) -> None:
		"""The points are connected in the order of the dictionary."""
		line = self._Draw(LineSeries("v1", {2: 5, 0: 1}, LINE)).Children[0].Children[0]

		self.assertEqual([(100, 50), (0, 90)], [point.ToTuple() for point in line.Points])

	def test_Gaps(self) -> None:
		"""A missing value splits the line. A value between two gaps is a dot of the line's color."""
		group, = self._Draw(LineSeries("v1", {0: 1, 1: 2, 1.5: None, 2: 5, 2.5: None, 3: 3, 4: 4}, LINE)).Children
		first, dot, last = group.Children

		self.assertEqual([(0, 90), (50, 80)], [point.ToTuple() for point in first.Points])
		self.assertEqual([(150, 70), (200, 60)], [point.ToTuple() for point in last.Points])
		self.assertIsInstance(dot, Circle)
		self.assertEqual(((100, 50), 2), (dot.Center.ToTuple(), dot.Radius))
		self.assertEqual(LINE.Color, dot.Fill.Color)

	def test_Dots(self) -> None:
		"""Each value has a dot with a tooltip, in front of the line. A value between two gaps has only this one."""
		line, *dots = self._Draw(LineSeries("v1", {0: 1, 1: 2, 2: None, 3: 5}, LINE, CircleMarker(6))).Children

		self.assertEqual(1, len(line.Children))
		self.assertEqual(["v1\n0: 1", "v1\n1: 2", "v1\n3: 5"], [dot.Tooltip for dot in dots])
		for dot, center in zip(dots, ((0, 90), (50, 80), (150, 50))):
			circle, = dot.Children
			self.assertIsInstance(circle, Circle)
			self.assertEqual(center, circle.Center.ToTuple())
			self.assertEqual(LINE.Color, circle.Fill.Color)

	def test_NoValues(self) -> None:
		self.assertEqual((), self._Draw(LineSeries("v1", {}, LINE)).Children)
		self.assertEqual((), self._Draw(LineSeries("v1", {0: None}, LINE, CircleMarker(6)), valueFormat=str).Children)

	def test_Categories(self) -> None:
		"""A key can be the ID of a category, on a horizontal or a vertical axis."""
		for side, other, points in (
			(AxisSide.Bottom, AxisSide.Left,   [(20, 90), (60, 50)]),
			(AxisSide.Left,   AxisSide.Bottom, [(10, 20), (50, 60)])
		):
			with self.subTest(side=side):
				axis = CategoryAxis(40, (Category("A", categoryID="a"), Category("B", categoryID="b")), side=side)
				plot = LinePlot(axis, NumberAxis(0, 10, 100, side=other), (LineSeries("v1", {"a": 1, "b": 5}, LINE), ))
				line = plot._CreateElements(STYLE)[0].Children[0]

				self.assertEqual(points, [point.ToTuple() for point in line.Points])

	def test_OutOfRange(self) -> None:
		"""The exception names the value, or the key."""
		for values, message, note in (
			({0: 1, 1: 12}, "Value 12 is outside of the axis from 0 to 10.", "Got series 'v1' and key '1'."),
			({0: 1, 5: 2},  "Key 5 is outside of the axis from 0 to 4.",     "Got series 'v1'.")
		):
			with self.subTest(values=values):
				with self.assertRaises(OutOfRangeError) as context:
					_ = self._Draw(LineSeries("v1", values, LINE))

				self.assertEqual(message, str(context.exception))
				self.assertEqual([note], context.exception.__notes__)

	def test_Diagram(self) -> None:
		"""A diagram draws its plots in the order they were added."""
		axes =  (NumberAxis(0, 4, 200, side=AxisSide.Bottom), NumberAxis(0, 10, 100))
		box =   DiagramBox(axes)
		first = LinePlot(*axes, (LineSeries("v1", {0: 1, 1: 2}, LINE), ), parent=box)
		last =  LinePlot(*axes, (LineSeries("v2", {0: 2, 1: 3}, LINE), ), parent=box)
		image = SVGRenderer(box.Draw()).Render()

		self.assertEqual((first, last), box.Plots)
		self.assertEqual(2, image.count('class="pytooling-diagram-lines"'))
		self.assertLess(image.index("<title>v1</title>"), image.index("<title>v2</title>"))

	def test_Values(self) -> None:
		"""
		A value is above its point, and below a local minimum. The distance of its middle is the half of the line, a gap of
		2, and the half of its height.
		"""
		self.assertEqual({"5": (100, 50 - 8)}, self._Values(LineSeries("v1", {2: 5}, LINE)))
		self.assertEqual((100, 50 + 8), self._Values(LineSeries("v1", {1: 9, 2: 5, 3: 9}, LINE))["5"])

	def test_Values_Dot(self) -> None:
		"""The radius of the dot counts instead of the line."""
		self.assertEqual({"5": (100, 50 - 10)}, self._Values(LineSeries("v1", {2: 5}, LINE, CircleMarker(6))))

	def test_Values_Side(self) -> None:
		"""At the left and right side of the plot area, a value is moved inwards. At the top, it's below its point."""
		values = self._Values(LineSeries("v1", {0: 5.25, 2: None, 4: 6.25}, LINE))

		self.assertEqual({"5.25": (12, 39.5), "6.25": (188, 29.5)}, values)
		self.assertEqual({"10": (100, 8)}, self._Values(LineSeries("v1", {2: 10}, LINE)))

	def test_Values_Line(self) -> None:
		"""If a line is above and below the point, the value is beside it."""
		x, y = self._Values(LineSeries("v1", {2: 2, 2.01: 5, 2.02: 9}, LINE))["5"]

		self.assertAlmostEqual(100.5 - 2.5 - 3, x)
		self.assertAlmostEqual(50 - 8, y)

	def test_Values_Omitted(self) -> None:
		"""Values don't overlap each other. Those without room are reported."""
		with WarningCollector() as warnings:
			drawing = self._Draw(LineSeries("v1", {2 + i / 100: 5 + i / 1000 for i in range(20)}, LINE), valueFormat=str)

		texts = [shape.BoundingBox for shape in drawing.Children if isinstance(shape, Text)]
		self.assertEqual(20, len(texts) + len(warnings))
		self.assertGreater(len(texts), 2)
		self.assertGreater(len(warnings), 2)
		self.assertIsInstance(warnings[0], ValueOmittedWarning)
		for index, box in enumerate(texts):
			for other in texts[:index]:
				self.assertFalse(box.HasOverlap(other))

	def test_Values_EmptyText(self) -> None:
		drawing = self._Draw(LineSeries("v1", {0: 1, 2: 5}, LINE), valueFormat=lambda value: "")

		self.assertEqual(1, len(drawing.Children))


class LegendRows(PlotTestcase):
	"""A sample is 14 wide and as high as the font, which is 10."""

	def test_Bars(self) -> None:
		plot = BarPlot(*self._Axes())
		BarSeries("v1", {}, BLUE, parent=plot)
		BarSeries("v2", {}, GREEN, parent=plot)
		first, second = plot.CreateLegendRows(style=STYLE)

		self.assertEqual(("v1", "v2"), (first.Cells[1].Text, second.Cells[1].Text))
		for row, fill in ((first, BLUE), (second, GREEN)):
			sample = row.Cells[0].Element
			self.assertIsInstance(sample, Rectangle)
			self.assertEqual((0, 0, 14, 10), sample.BoundingBox.ToTuple())
			self.assertIs(fill, sample.Fill)

	def test_Lines(self) -> None:
		"""A sample of a line has the dot in its middle."""
		axes =    (NumberAxis(0, 4, 200, side=AxisSide.Bottom), NumberAxis(0, 10, 100))
		plot =    LinePlot(*axes, (LineSeries("v1", {}, LINE), LineSeries("v2", {}, LINE, CircleMarker(6))))
		samples = [row.Cells[0].Element.Children for row in plot.CreateLegendRows(style=STYLE)]

		self.assertEqual([1, 2], [len(sample) for sample in samples])
		for sample in samples:
			self.assertEqual(((0, 5), (14, 5)), (sample[0].Start.ToTuple(), sample[0].End.ToTuple()))
			self.assertIs(LINE, sample[0].Stroke)

		self.assertEqual((7, 5), samples[1][1].Center.ToTuple())

	def test_Legend(self) -> None:
		"""The rows of several plots are in one legend."""
		keyAxis, valueAxis = self._Axes()
		bars =   BarPlot(keyAxis, valueAxis, (BarSeries("bars", {}, BLUE), ))
		lines =  LinePlot(keyAxis, valueAxis, (LineSeries("line", {}, LINE), ))
		rows =   (*bars.CreateLegendRows(), *lines.CreateLegendRows())
		legend = StructureBox("Legend", compartments=(Compartment(rows=rows), ))
		image =  SVGRenderer(DiagramBox((keyAxis, valueAxis), legend=legend).Draw()).Render()

		self.assertIn(">bars</text>", image)
		self.assertIn(">line</text>", image)

	def test_Style(self) -> None:
		"""By default, it's the style of the diagram, or the default style."""
		axes = self._Axes()
		plot = BarPlot(*axes, (BarSeries("v1", {}, BLUE), ))
		row, = plot.CreateLegendRows()
		self.assertEqual(DiagramStyle().SmallFont.Size, row.Cells[0].Element.BoundingBox.MaxY)

		_ =    DiagramBox(axes, plots=(plot, ), style=STYLE)
		row, = plot.CreateLegendRows()
		self.assertEqual(10, row.Cells[0].Element.BoundingBox.MaxY)

		with self.assertRaises(TypeError) as context:
			_ = plot.CreateLegendRows(style="bold")

		self.assertEqual("Parameter 'style' is not of type 'DiagramStyle'.", str(context.exception))

	def test_Covered(self) -> None:
		"""A legend in a corner reports the bars it covers."""
		for value, messages in (
			(1,  []),
			(10, ["Legend covers 1 shapes in the plot area."])
		):
			with self.subTest(value=value):
				axes =   self._Axes()
				plot =   BarPlot(*axes, (BarSeries("v1", {"b": value}, BLUE), ))
				legend = StructureBox("Legend", compartments=(Compartment(rows=plot.CreateLegendRows()), ))
				box =    DiagramBox(axes, plots=(plot, ), legend=legend, legendPosition=LegendPosition.UpperRight)
				with WarningCollector() as warnings:
					_ = box.Draw()

				self.assertEqual(messages, [str(warning) for warning in warnings])
