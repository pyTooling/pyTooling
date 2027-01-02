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
Unit tests for :mod:`pyTooling.Cartesian2D.Components.Annotation`.
"""
from typing                                      import Any, Iterable

from pyTooling.Cartesian2D.Drawing               import ArrowMarker, CircleMarker, CurrentColor, Font, LineSegment2D, \
                                                        LineStyle, RGBAColor, Stroke, Text, TextAlignment, \
                                                        VerticalAnchor
from pyTooling.Cartesian2D.Groups                import Canvas2D, Group2D, YAxisDirection
from pyTooling.Cartesian2D.Render.SVG            import SVGRenderer
from pyTooling.Cartesian2D.Components.Annotation import Annotation, MarkerLine, MeasurementLine
from pyTooling.Cartesian2D.Components.Diagram    import AxisSide, Category, CategoryAxis, DiagramBox, NumberAxis, \
                                                        OutOfRangeError, RangeAxis, TimeAxis
from pyTooling.Cartesian2D.Components.Style      import DiagramStyle
from pyTooling.MetaClasses                       import AbstractClassError
from pyTooling.Testing                           import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


# The texts are 10 high, and a character is 5 wide.
STYLE = DiagramStyle(Font("sans-serif", 10, characterWidth=0.5), smallFont=Font("sans-serif", 10, characterWidth=0.5))
LINE =  Stroke(1, RGBAColor(255, 0, 0))


class AnnotationTestcase(Testcase):
	"""The plot area is 200 wide and 100 high. Both axes reach from 0 to 10."""

	def setUp(self) -> None:
		"""Create the axes."""
		self._horizontal = NumberAxis(0, 10, 200, side=AxisSide.Bottom)
		self._vertical =   NumberAxis(0, 10, 100)

	@staticmethod
	def _Split(annotation: Annotation) -> tuple[list[tuple[tuple[float, float], tuple[float, float]]], list[Text]]:
		"""
		Draw an annotation, and split it into its lines and its texts.

		:param annotation: The annotation.
		:returns:          A 2-tuple consisting of:

		                   * The start and the end of each line.
		                   * The texts.
		"""
		# the canvas says, that the y-axis points down
		canvas = Canvas2D(YAxisDirection.Down, children=(Group2D(children=annotation._CreateElements(STYLE)), ))
		shapes = canvas.Children[0].Children
		return (
			[(line.Start.ToTuple(), line.End.ToTuple()) for line in shapes if isinstance(line, LineSegment2D)],
			[text for text in shapes if isinstance(text, Text)]
		)

	def _CheckText(
		self,
		texts:     Iterable[Text],
		x:         float,
		y:         float,
		alignment: TextAlignment,
		anchor:    VerticalAnchor,
		rotation:  float = 0
	) -> None:
		"""
		Check the position of the only text.

		:param texts:     The texts.
		:param x:         Expected horizontal position.
		:param y:         Expected vertical position.
		:param alignment: Expected horizontal alignment.
		:param anchor:    Expected vertical alignment.
		:param rotation:  Optional, expected angle. Default: ``0``.
		"""
		text, = texts

		self.assertEqual((x, y), text.Position.ToTuple())
		self.assertEqual((alignment, anchor, rotation), (text.Alignment, text.Anchor, text.Rotation))
		self.assertIs(STYLE.SmallFont, text.Font)


class MarkerLines(AnnotationTestcase):
	def test_Abstract(self) -> None:
		with self.assertRaises(AbstractClassError):
			_ = Annotation(self._horizontal, self._vertical, "text", LINE)

	def test_Properties(self) -> None:
		box =  DiagramBox((self._horizontal, self._vertical))
		line = MarkerLine(self._horizontal, self._vertical, 5, "limit", stroke=LINE, parent=box)

		self.assertIs(self._horizontal, line.Axis)
		self.assertIs(self._vertical, line.CrossedAxis)
		self.assertEqual(5, line.Value)
		self.assertEqual("limit", line.Text)
		self.assertIs(LINE, line.Stroke)
		self.assertIs(box, line.Parent)
		self.assertEqual((line, ), box.Plots)

	def test_Defaults(self) -> None:
		line = MarkerLine(self._horizontal, self._vertical, 5)

		self.assertIsNone(line.Text)
		self.assertEqual(Stroke(1, CurrentColor(), LineStyle.Dashed), line.Stroke)

	def test_Vertical(self) -> None:
		"""The text is on the right of the line, or on its left at the right side of the plot area."""
		for value, x, textX, alignment in (
			(5,   100, 102, TextAlignment.Left),
			(8.5, 170, 172, TextAlignment.Left),
			(9,   180, 178, TextAlignment.Right)
		):
			with self.subTest(value=value):
				lines, texts = self._Split(MarkerLine(self._horizontal, self._vertical, value, "limit"))

				self.assertEqual([((x, 0), (x, 100))], lines)
				self._CheckText(texts, textX, 2, alignment, VerticalAnchor.Top)

	def test_Horizontal(self) -> None:
		"""The text is above the line, or below it at the upper side of the plot area."""
		for value, y, textY, anchor in (
			(5, 50, 48, VerticalAnchor.Bottom),
			(9, 10, 12, VerticalAnchor.Top)
		):
			with self.subTest(value=value):
				lines, texts = self._Split(MarkerLine(self._vertical, self._horizontal, value, "limit"))

				self.assertEqual([((0, y), (200, y))], lines)
				self._CheckText(texts, 198, textY, TextAlignment.Right, anchor)

	def test_NoText(self) -> None:
		_, texts = self._Split(MarkerLine(self._horizontal, self._vertical, 5))

		self.assertEqual([], texts)

	def test_Category(self) -> None:
		"""The line is in the middle of a category."""
		axis = CategoryAxis(20, (Category("A"), Category("B", categoryID="b")))
		lines, _ = self._Split(MarkerLine(axis, self._horizontal, "b"))

		self.assertEqual([((0, 30), (200, 30))], lines)

	def test_OutOfRange(self) -> None:
		with self.assertRaises(OutOfRangeError) as context:
			_ = self._Split(MarkerLine(self._horizontal, self._vertical, 15, "limit"))

		self.assertEqual("Value 15 is outside of the axis from 0 to 10.", str(context.exception))
		self.assertEqual(["Got marker line with text 'limit'."], context.exception.__notes__)

	def test_Parameters(self) -> None:
		for name, value, error, message in (
			("axis",        None,             ValueError, "Parameter 'axis' is None."),
			("axis",        "x",              TypeError,  "Parameter 'axis' is not of type 'Axis'."),
			("crossedAxis", None,             ValueError, "Parameter 'crossedAxis' is None."),
			("crossedAxis", "y",              TypeError,  "Parameter 'crossedAxis' is not of type 'Axis'."),
			("crossedAxis", self._horizontal, ValueError,
			 "Parameter 'crossedAxis' has the same direction as parameter 'axis'."),
			("value",       None,             ValueError, "Parameter 'value' is None."),
			("text",        5,                TypeError,  "Parameter 'text' is not of type 'str'."),
			("text",        "",               ValueError, "Parameter 'text' is empty."),
			("stroke",      None,             ValueError, "Parameter 'stroke' is None."),
			("stroke",      "red",            TypeError,  "Parameter 'stroke' is not of type 'Stroke'."),
			("parent",      "box",            TypeError,  "Parameter 'parent' is not of type 'DiagramBox'.")
		):
			with self.subTest(name=name, value=value):
				with self.assertRaises(error) as context:
					_ = MarkerLine(**{"axis": self._horizontal, "crossedAxis": self._vertical, "value": 5, name: value})

				self.assertEqual(message, str(context.exception))


class MeasurementLines(AnnotationTestcase):
	def _Measure(
		self, axis: RangeAxis, begin: float, end: float, position: float, text: str, **arguments: Any
	) -> MeasurementLine:
		"""
		Create a measurement line.

		:param axis:      Axis of the values.
		:param begin:     First value.
		:param end:       Second value.
		:param position:  Value on the other axis.
		:param text:      Text of the line.
		:param arguments: Further arguments of the line.
		:returns:         The measurement line.
		"""
		crossed = self._vertical if axis is self._horizontal else self._horizontal
		return MeasurementLine(axis, crossed, begin, end, position, text, **arguments)

	def test_Properties(self) -> None:
		marker = CircleMarker(4)
		line =   MeasurementLine(self._horizontal, self._vertical, 2, 7, 3, "5", marker=marker, stroke=LINE)

		self.assertEqual((2, 7, 3, "5"), (line.Begin, line.End, line.Position, line.Text))
		self.assertIs(marker, line.Marker)
		self.assertIs(LINE, line.Stroke)

		line = MeasurementLine(self._horizontal, self._vertical, 2, 7, 3, "5")
		self.assertEqual(Stroke(0.75, CurrentColor()), line.Stroke)
		self.assertIsInstance(line.Marker, ArrowMarker)

	def test_Horizontal(self) -> None:
		"""Two crossbars, and a line with a marker at both ends. The order of the values doesn't matter."""
		for begin, end in ((2, 7), (7, 2)):
			with self.subTest(begin=begin):
				measurement =  self._Measure(self._horizontal, begin, end, 3, "3:12")
				lines, texts = self._Split(measurement)
				line =         measurement._CreateElements(STYLE)[2]

				self.assertEqual([((40, 66), (40, 74)), ((140, 66), (140, 74)), ((40, 70), (140, 70))], lines)
				self.assertIsInstance(line.StartMarker, ArrowMarker)
				self.assertIs(line.StartMarker, line.EndMarker)
				self._CheckText(texts, 90, 68, TextAlignment.Center, VerticalAnchor.Bottom)

	def test_Vertical(self) -> None:
		"""The text is on the left of the line, and read from bottom to top."""
		lines, texts = self._Split(self._Measure(self._vertical, 2, 7, 3, "+5"))

		self.assertEqual([((56, 30), (64, 30)), ((56, 80), (64, 80)), ((60, 30), (60, 80))], lines)
		self._CheckText(texts, 58, 55, TextAlignment.Center, VerticalAnchor.Bottom, 270)

	def test_Short(self) -> None:
		"""If the line is shorter than three markers, they are outside and point to its ends."""
		measurement =       self._Measure(self._horizontal, 2, 2.5, 3, "1")
		lines, texts =      self._Split(measurement)
		line, left, right = measurement._CreateElements(STYLE)[2:5]

		self.assertEqual([((40, 70), (50, 70)), ((28, 70), (40, 70)), ((62, 70), (50, 70))], lines[2:])
		self.assertIsNone(line.StartMarker)
		self.assertIsNone(line.EndMarker)
		self.assertIsNone(left.StartMarker)
		self.assertIsInstance(left.EndMarker, ArrowMarker)
		self.assertIsInstance(right.EndMarker, ArrowMarker)
		self._CheckText(texts, 45, 68, TextAlignment.Center, VerticalAnchor.Bottom)

	def test_LongText(self) -> None:
		"""A text, which is longer than the line, is beside it: on the right, or on the left at the right side."""
		for axis, begin, end, position, x, y, alignment in (
			(self._horizontal, 2, 3,   3,   62,  70, TextAlignment.Left),
			(self._horizontal, 2, 2.5, 3,   64,  70, TextAlignment.Left),
			(self._horizontal, 8, 9,   3,   158, 70, TextAlignment.Right),
			(self._vertical,   2, 4,   3,   66,  70, TextAlignment.Left),
			(self._vertical,   2, 4,   9.5, 184, 70, TextAlignment.Right)
		):
			with self.subTest(begin=begin, end=end, position=position):
				_, texts = self._Split(self._Measure(axis, begin, end, position, "long text"))

				self._CheckText(texts, x, y, alignment, VerticalAnchor.Middle)

	def test_Categories(self) -> None:
		"""A time between two events is measured in the row of a category."""
		runtime = TimeAxis(0, 200, 200, side=AxisSide.Bottom)
		rows =    CategoryAxis(20, (Category("Build"), Category("Wait", categoryID="wait")))
		lines, _ = self._Split(MeasurementLine(runtime, rows, 50, 150, "wait", "1:40"))

		self.assertEqual(((50, 30), (150, 30)), lines[2])

	def test_OutOfRange(self) -> None:
		"""Both ends and the position have to be on their axis."""
		for begin, end, position, value in (
			(-1, 5,  5,  -1),
			(5,  11, 5,  11),
			(2,  5,  12, 12)
		):
			with self.subTest(value=value):
				with self.assertRaises(OutOfRangeError) as context:
					_ = self._Split(self._Measure(self._horizontal, begin, end, position, "3"))

				self.assertEqual(f"Value {value} is outside of the axis from 0 to 10.", str(context.exception))
				self.assertEqual(["Got measurement line with text '3'."], context.exception.__notes__)

	def test_Parameters(self) -> None:
		for name, value, error, message in (
			("begin",    None,    ValueError, "Parameter 'begin' is None."),
			("end",      None,    ValueError, "Parameter 'end' is None."),
			("end",      2,       ValueError, "Parameter 'end' equals parameter 'begin'."),
			("position", None,    ValueError, "Parameter 'position' is None."),
			("text",     None,    ValueError, "Parameter 'text' is None."),
			("text",     5,       TypeError,  "Parameter 'text' is not of type 'str'."),
			("marker",   None,    ValueError, "Parameter 'marker' is None."),
			("marker",   "arrow", TypeError,  "Parameter 'marker' is not of type 'Marker'.")
		):
			with self.subTest(name=name, value=value):
				arguments = {"begin": 2, "end": 7, "position": 3, "text": "5", name: value}
				with self.assertRaises(error) as context:
					_ = MeasurementLine(self._horizontal, self._vertical, **arguments)

				self.assertEqual(message, str(context.exception))

	def test_Diagram(self) -> None:
		box = DiagramBox((self._horizontal, self._vertical))
		MeasurementLine(self._horizontal, self._vertical, 2, 7, 3, "3:12", parent=box)
		MarkerLine(self._horizontal, self._vertical, 7, "release", parent=box)
		image = SVGRenderer(box.Draw()).Render()

		self.assertIn('class="pytooling-diagram-measurement"', image)
		self.assertIn('class="pytooling-diagram-marker"', image)
		self.assertIn(">3:12</text>", image)
		self.assertIn(">release</text>", image)
