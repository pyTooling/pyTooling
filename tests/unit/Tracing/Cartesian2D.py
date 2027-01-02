# ==================================================================================================================== #
#             _____           _ _             _____               _                                                    #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _|_   _| __ __ _  ___(_)_ __   __ _                                        #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` | | || '__/ _` |/ __| | '_ \ / _` |                                       #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |_| || | | (_| | (__| | | | | (_| |                                       #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)_||_|  \__,_|\___|_|_| |_|\__, |                                       #
# |_|    |___/                          |___/                             |___/                                        #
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
Unit tests for :mod:`pyTooling.Tracing.Render.Cartesian2D`.
"""
from datetime                                   import datetime, timedelta, timezone
from pathlib                                    import Path
from tempfile                                   import TemporaryDirectory
from typing                                     import Any, Optional as Nullable
from unittest                                   import skipUnless
from xml.etree                                  import ElementTree

from pyTooling.Cartesian2D                      import Element2D
from pyTooling.Cartesian2D.Components.Structure import StructureBox
from pyTooling.Cartesian2D.Components.Style     import DiagramStyle
from pyTooling.Cartesian2D.Drawing              import CurrentColor, Fill, Font, HatchFill, LineSegment2D, \
                                                       LineStyle, RGBAColor, Rectangle, Text
from pyTooling.Cartesian2D.Groups               import Canvas2D, Group2D, YAxisDirection
from pyTooling.Cartesian2D.Render               import UnsupportedCharacterWarning
from pyTooling.Tracing                          import Span, Trace, TracingError
from pyTooling.Tracing.CI                       import CI, OTLP
from pyTooling.Tracing.Render                   import GanttLayout
from pyTooling.Tracing.Render.Cartesian2D       import Cartesian2DRenderer
from pyTooling.Warning                          import WarningCollector
from pyTooling.Testing                          import Testcase

try:
	import matplotlib
	HAS_MATPLOTLIB = True
except ImportError:  # pragma: no cover
	HAS_MATPLOTLIB = False


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


_BEGIN = datetime(2026, 9, 15, 6, 35, 0, tzinfo=timezone.utc)
"""The time the example pipeline began."""


def _span(
	name:   str,
	begin:  float,
	end:    Nullable[float],
	parent: Nullable[Span],
	kind:   str,
	task:   str = "",
	runner: str = ""
) -> Span:
	"""
	Create a recorded timespan with CI attributes.

	:param name:   The timespan's name.
	:param begin:  Seconds after the pipeline began, when the timespan began.
	:param end:    Seconds after the pipeline began, when the timespan ended, or ``None`` while running.
	:param parent: The parent timespan, or ``None`` to create a trace.
	:param kind:   The CI span kind.
	:param task:   Optional, the task name.
	:param runner: Optional, the runner label.
	:returns:      The timespan.
	"""
	times = (_BEGIN + timedelta(seconds=begin), None if end is None else _BEGIN + timedelta(seconds=end))
	span =  Trace(name, *times) if parent is None else Span(name, *times, parent=parent)
	span[CI.Span.Kind] = kind
	if task != "":
		span[OTLP.CICD.Pipeline.Task.Name] = task

	if runner != "":
		span["github.runner.labels"] = [runner]

	return span


class Chart(Testcase):
	"""
	A pipeline of 100 seconds: a job with a step, and a called workflow with a waiting job, which is still running.
	"""

	_trace: Span            #: The pipeline.
	_spans: dict[str, str]  #: Span ID by the timespan's name.

	def setUp(self) -> None:
		self._trace = _span("Pipeline", 0, None, None, "pipeline")
		_span("Build (queued)", 5, 10, self._trace, "queued", "build", "ubuntu")
		build = _span("Build", 10, 40, self._trace, "job", "build", "ubuntu")
		step =  _span("Compile", 12, 36, build, "step")
		tests = _span("Tests", 41, 90, self._trace, "workflow")
		job =   _span("Test", 60, None, tests, "job", "test", "windows")

		self._spans = {span.Name: span.SpanID for span in (self._trace, build, step, tests, job)}

	def _Layout(self) -> GanttLayout:
		"""
		Lay out the pipeline at 100 seconds.

		:returns: The layout.
		"""
		return GanttLayout(self._trace, now=_BEGIN + timedelta(seconds=100))

	@staticmethod
	def _Parts(canvas: Canvas2D) -> dict[str, Element2D]:
		"""
		Collect the parts of a chart.

		:param canvas: The canvas holding the chart.
		:returns:      The groups by their first CSS class.
		"""
		return {part.CSSClasses[0]: part for part in canvas.Children[0].Children if isinstance(part, Group2D)}

	def _Bars(self, canvas: Canvas2D) -> dict[str, Group2D]:
		"""
		Collect the groups of the bars and lines.

		:param canvas: The canvas holding the chart.
		:returns:      The groups by their identifier.
		"""
		return {group.Identifier: group for group in self._Parts(canvas)["pytooling-diagram-plot"].Children[-1].Children}


class Parameters(Chart):
	def test_Defaults(self) -> None:
		renderer = Cartesian2DRenderer(self._Layout())

		self.assertEqual("Pipeline (1:40)", renderer.Title)
		self.assertEqual(720, renderer.Width)
		self.assertEqual(18, renderer.RowHeight)
		self.assertTrue(renderer.HasLegend)
		self.assertEqual(9, renderer.Style.Font.Size)

	def test_Properties(self) -> None:
		style =    DiagramStyle(Font("serif", 12))
		renderer = Cartesian2DRenderer(
			self._Layout(), title="Nightly", width=500, rowHeight=24, hasLegend=False, style=style
		)

		self.assertEqual("Nightly", renderer.Title)
		self.assertEqual(500, renderer.Width)
		self.assertEqual(24, renderer.RowHeight)
		self.assertFalse(renderer.HasLegend)
		self.assertIs(style, renderer.Style)

	def test_None(self) -> None:
		for name in ("width", "rowHeight", "hasLegend"):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = Cartesian2DRenderer(self._Layout(), **{name: None})

				self.assertEqual(f"Parameter '{name}' is None.", str(context.exception))

	def test_Type(self) -> None:
		for name, value, typeName in (
			("title",     5,      "'str'"),
			("width",     "wide", "'float' or 'int'"),
			("rowHeight", "18",   "'float' or 'int'"),
			("hasLegend", 1,      "'bool'"),
			("style",     "bold", "'DiagramStyle'")
		):
			with self.subTest(name=name):
				with self.assertRaises(TypeError) as context:
					_ = Cartesian2DRenderer(self._Layout(), **{name: value})

				self.assertEqual(f"Parameter '{name}' is not of type {typeName}.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = Cartesian2DRenderer(self._trace)

		self.assertEqual("Parameter 'layout' is not of type 'GanttLayout'.", str(context.exception))

	def test_Value(self) -> None:
		for name in ("width", "rowHeight"):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = Cartesian2DRenderer(self._Layout(), **{name: 0})

				self.assertEqual(f"Parameter '{name}' isn't positive.", str(context.exception))


class Drawing(Chart):
	def _Render(self, **arguments: Any) -> Canvas2D:
		"""
		Draw the pipeline.

		:param arguments: Arguments of the renderer.
		:returns:         The canvas.
		"""
		return Cartesian2DRenderer(self._Layout(), **arguments).Render()

	def test_Canvas(self) -> None:
		canvas = self._Render()

		self.assertIs(YAxisDirection.Down, canvas.Direction)
		self.assertEqual({
			"pytooling-diagram-plot", "pytooling-diagram-labels", "pytooling-diagram-axis", "pytooling-diagram-corner",
			"pytooling-diagram-legend"
		}, set(self._Parts(canvas)))

	def test_Width(self) -> None:
		for width in (300, 720, 2000):
			with self.subTest(width=width):
				box = self._Render(width=width, hasLegend=False).BoundingBox

				self.assertGreater(box.Width, width - 15)
				self.assertLessEqual(box.Width, width + 1e-6)

	def test_Width_LongNames(self) -> None:
		"""The time axis keeps half of the width, if a name is long."""
		_span("A" * 200, 95, 99, self._trace, "job")
		plot = self._Parts(self._Render(width=300))["pytooling-diagram-plot"]

		self.assertAlmostEqual(150, plot.Children[0].BoundingBox.Width)

	def test_Names(self) -> None:
		"""The names are indented by their depth, and the names of the pipeline and a called workflow are bold."""
		labels = self._Parts(self._Render())["pytooling-diagram-labels"]
		groups = [child for child in labels.Children if isinstance(child, Group2D)][1:]
		names =  [group.Children[0] for group in groups]

		self.assertEqual(["Pipeline", "Build", "Compile", "Tests", "Test"], [name.Content for name in names])
		self.assertEqual([f"label-{self._spans[name.Content]}" for name in names], [group.Identifier for group in groups])
		self.assertEqual([True, False, False, True, False], [name.Font.Bold for name in names])

		left = names[0].Position.X
		for name, depth in zip(names, (0, 1, 2, 1, 2)):
			self.assertAlmostEqual(left + depth * 11.7, name.Position.X)

	def test_Identifiers(self) -> None:
		bars = self._Bars(self._Render())

		self.assertEqual({
			f"span-{self._spans['Pipeline']}", f"span-{self._spans['Build']}-queued", f"span-{self._spans['Build']}",
			f"span-{self._spans['Compile']}", f"span-{self._spans['Tests']}", f"span-{self._spans['Test']}"
		}, set(bars))

	def test_Bars(self) -> None:
		"""A bar has the length of its timespan, in the middle of its row."""
		canvas = self._Render()
		length = self._Parts(canvas)["pytooling-diagram-plot"].Children[0].BoundingBox.Width
		bars =   self._Bars(canvas)
		for name, begin, end, top, bottom in (
			(f"span-{self._spans['Build']}-queued", 5,  10,  21.6,  32.4),
			(f"span-{self._spans['Build']}",        10, 40,  21.6,  32.4),
			(f"span-{self._spans['Compile']}",      12, 36,  41.76, 48.24),
			(f"span-{self._spans['Test']}",         60, 100, 75.6,  86.4)
		):
			with self.subTest(name=name):
				bar = bars[name].Children[0]

				self.assertIsInstance(bar, Rectangle)
				self.assertAlmostEqual(begin / 100 * length, bar.BoundingBox.MinX)
				self.assertAlmostEqual(end / 100 * length, bar.BoundingBox.MaxX)
				self.assertAlmostEqual(top, bar.BoundingBox.MinY)
				self.assertAlmostEqual(bottom, bar.BoundingBox.MaxY)

	def test_Styles(self) -> None:
		"""A bar has the color of its category, a waiting bar is gray, a running bar is hatched."""
		bars =    self._Bars(self._Render())
		queued =  bars[f"span-{self._spans['Build']}-queued"].Children[0]
		build =   bars[f"span-{self._spans['Build']}"].Children[0]
		running = bars[f"span-{self._spans['Test']}"].Children[0]

		self.assertEqual(Fill(RGBAColor(128, 128, 128, 0.4)), queued.Fill)
		self.assertEqual(Fill(RGBAColor.Parse("#1f77b4")), build.Fill)
		self.assertIsNone(build.Stroke)
		self.assertEqual(HatchFill(running.Stroke.Color, angle=-45), running.Fill)
		self.assertIs(LineStyle.Solid, running.Stroke.LineStyle)

	def test_Lines(self) -> None:
		"""The pipeline and a called workflow are lines, a running one is dashed and has no mark at its end."""
		bars =     self._Bars(self._Render())
		pipeline = bars[f"span-{self._spans['Pipeline']}"].Children[0]
		tests =    bars[f"span-{self._spans['Tests']}"].Children[0]

		for line in (pipeline, tests):
			self.assertIsInstance(line, LineSegment2D)
			self.assertIsInstance(line.Stroke.Color, CurrentColor)
			self.assertIsNotNone(line.StartMarker)

		self.assertIs(LineStyle.Dashed, pipeline.Stroke.LineStyle)
		self.assertIsNone(pipeline.EndMarker)
		self.assertIs(LineStyle.Solid, tests.Stroke.LineStyle)
		self.assertIsNotNone(tests.EndMarker)

	def test_ShortBar(self) -> None:
		"""A bar of a timespan without a duration is one point wide."""
		step = _span("Skip", 95, 95, self._trace, "step")
		bar =  self._Bars(self._Render())[f"span-{step.SpanID}"].Children[0]

		self.assertAlmostEqual(1, bar.BoundingBox.Width)

	def test_Durations(self) -> None:
		"""A duration is on the right of a bar, or on its left at the end of the axis. The pipeline has no room for it."""
		bars = self._Bars(self._Render())
		for name, content, isRight in (
			("Build",   "0:30", True),
			("Compile", "0:24", True),
			("Tests",   "0:49", True),
			("Test",    "0:40", False)
		):
			with self.subTest(name=name):
				bar, text = bars[f"span-{self._spans[name]}"].Children

				self.assertEqual(content, text.Content)
				if isRight:
					self.assertGreaterEqual(text.BoundingBox.MinX, bar.BoundingBox.MaxX + 3)
				else:
					self.assertLessEqual(text.BoundingBox.MaxX, bar.BoundingBox.MinX - 3 + 1e-6)

		self.assertEqual(1, len(bars[f"span-{self._spans['Pipeline']}"].Children))
		self.assertEqual(1, len(bars[f"span-{self._spans['Build']}-queued"].Children))

	def test_Durations_GridLines(self) -> None:
		"""No grid line crosses a duration, whatever the width of the chart is."""
		for width in range(200, 900, 23):
			canvas = self._Render(width=width)
			plot =   self._Parts(canvas)["pytooling-diagram-plot"]
			left =   plot.Children[0].BoundingBox.MinX
			lines =  [child.Start.X - left for child in plot.Children if isinstance(child, LineSegment2D)]
			for group in self._Bars(canvas).values():
				for text in group.Children:
					if isinstance(text, Text):
						for line in lines:
							self.assertFalse(text.BoundingBox.MinX < line < text.BoundingBox.MaxX, f"width={width}")

	def test_Milliseconds(self) -> None:
		"""The axis and the durations of a short trace have parts of a second."""
		trace = _span("Program", 0, 0.6, None, "")
		_span("Load", 0.1, 0.35, trace, "")
		_span("Exit", 0.4, 0.4025, trace, "")
		canvas = Cartesian2DRenderer(GanttLayout(trace)).Render()
		axis =   self._Parts(canvas)["pytooling-diagram-axis"]
		texts =  [
			text.Content for group in self._Bars(canvas).values() for text in group.Children if isinstance(text, Text)
		]

		self.assertIn("0:00.10", [text.Content for text in axis.Children if isinstance(text, Text)])
		self.assertEqual(["250 ms", "2.5 ms"], texts)

	def test_NoDuration(self) -> None:
		"""A trace without a duration has an axis of one second."""
		canvas = Cartesian2DRenderer(GanttLayout(_span("Program", 0, 0, None, ""))).Render()

		self.assertEqual(1, len(self._Bars(canvas)))

	def test_Tooltips(self) -> None:
		bars = self._Bars(self._Render())

		self.assertEqual("Pipeline\n0:00 - still running\nduration 1:40", bars[f"span-{self._spans['Pipeline']}"].Tooltip)
		self.assertEqual(
			"Build\nwaiting for a runner\n0:05 - 0:10\nduration 0:05", bars[f"span-{self._spans['Build']}-queued"].Tooltip
		)
		self.assertEqual("Build\nubuntu\n0:10 - 0:40\nduration 0:30", bars[f"span-{self._spans['Build']}"].Tooltip)

	def test_ControlCharacters(self) -> None:
		"""Each control character is replaced, and each text having one is reported. A line break becomes a space."""
		span = _span("\x1B[31mred\x1B[0m\nor blue", 95, 99, self._trace, "job")
		with WarningCollector() as collector:
			canvas = self._Render()

		tooltip = self._Bars(canvas)[f"span-{span.SpanID}"].Tooltip
		self.assertEqual("\uFFFD[31mred\uFFFD[0m or blue\n1:35 - 1:39\nduration 0:04", tooltip)
		self.assertEqual(1, len(collector.Warnings))
		self.assertIsInstance(collector.Warnings[0], UnsupportedCharacterWarning)
		self.assertEqual("Character '\\x1b' isn't allowed in an SVG image.", str(collector.Warnings[0]))
		self.assertEqual("\x1B", collector.Warnings[0].Character)
		self.assertEqual("\x1B[31mred\x1B[0m\nor blue", collector.Warnings[0].Text)

	def test_Legend(self) -> None:
		legend = self._Parts(self._Render())["pytooling-diagram-legend"].Value

		self.assertIsInstance(legend, StructureBox)
		self.assertEqual(
			"started 2026-09-15 06:35:00 UTC\nrunning at 2026-09-15 06:36:40 UTC\nwall time 1:40, runner time 1:10, 2 jobs",
			legend.Description
		)
		self.assertEqual([
			["jobs", "waiting: min", "avg", "max", "running: min", "avg", "max"],
			["ubuntu", "1", "0:05", "0:05", "0:05", "0:30", "0:30", "0:30"],
			["windows", "1", "0:00", "0:00", "0:00", "0:40", "0:40", "0:40"],
			["waiting for a runner"],
			["still running"],
			["pipeline, called workflow"]
		], [[cell.Text for cell in row.Cells if hasattr(cell, "Text")] for row in legend.IterateRows()])

		sample = [row for row in legend.IterateRows() if row.Cells[-1].Text == "still running"][0].Cells[0].Element
		self.assertEqual(HatchFill(RGBAColor(128, 128, 128), angle=-45), sample.Fill)

	def test_Legend_Without(self) -> None:
		self.assertNotIn("pytooling-diagram-legend", self._Parts(self._Render(hasLegend=False)))

	def test_Legend_NoJobs(self) -> None:
		"""A trace without CI attributes has only its times in the legend."""
		trace =  _span("Program", 0, 10, None, "")
		legend = self._Parts(Cartesian2DRenderer(GanttLayout(trace)).Render())["pytooling-diagram-legend"].Value

		self.assertEqual(
			"started 2026-09-15 06:35:00 UTC\nfinished 2026-09-15 06:35:10 UTC\nwall time 0:10", legend.Description
		)
		self.assertEqual([], list(legend.IterateRows()))

	def test_NoTitle(self) -> None:
		drawing = self._Render(title="").Children[0]

		self.assertEqual([], [child for child in drawing.Children if isinstance(child, Text)])


class Files(Chart):
	def _Write(self, suffix: str) -> bytes:
		"""
		Write the chart to a file in a new directory.

		:param suffix: The file's suffix.
		:returns:      The file's content.
		"""
		with TemporaryDirectory() as directory:
			file = Path(directory) / "report" / f"Pipeline.{suffix}"
			Cartesian2DRenderer(self._Layout()).Write(file)
			return file.read_bytes()

	def test_SVG(self) -> None:
		root =  ElementTree.fromstring(self._Write("svg"))
		names = [text.text for text in root.iter("{http://www.w3.org/2000/svg}text")]

		self.assertEqual("Pipeline (1:40)", root.find("{http://www.w3.org/2000/svg}title").text)
		for name in ("Pipeline", "Build", "Compile", "Tests", "Test", "time since the trace began in m:ss", "Legend"):
			self.assertIn(name, names)

	def test_SVG_ControlCharacters(self) -> None:
		"""The SVG image is well-formed, even if a name has control characters."""
		_span("\x1B[31mred", 95, 99, self._trace, "job", runner="\x07bell")

		self.assertIn("\uFFFD[31mred", [text.text for text in ElementTree.fromstring(self._Write("svg")).iter()])

	def test_TikZ(self) -> None:
		for suffix in ("tex", "tikz"):
			with self.subTest(suffix=suffix):
				content = self._Write(suffix).decode("utf-8")

				self.assertStartsWith(content, "\\begin{tikzpicture}[x=1pt, y=1pt]\n")
				self.assertIn("{Compile};", content)

	def test_TikZ_Emoji(self) -> None:
		"""An emoji is written as is, and isn't reported."""
		_span("🐍 Python", 95, 99, self._trace, "job")
		with WarningCollector() as collector:
			content = self._Write("tex").decode("utf-8")

		self.assertIn("{🐍 Python};", content)
		self.assertEqual([], collector.Warnings)

	@skipUnless(HAS_MATPLOTLIB, "Test requires matplotlib.")
	def test_Matplotlib(self) -> None:
		self.assertEqual(b"\x89PNG", self._Write("png")[:4])
		self.assertEqual(b"%PDF", self._Write("pdf")[:4])

	def test_Suffix(self) -> None:
		with self.assertRaises(ValueError) as context:
			self._Write("html")

		self.assertEqual(["Supported file suffixes: .svg, .tex, .tikz, .png, .pdf"], context.exception.__notes__)

	def test_NotWritable(self) -> None:
		with TemporaryDirectory() as directory:
			file = Path(directory) / "Pipeline.svg"
			file.mkdir()
			with self.assertRaises(TracingError) as context:
				Cartesian2DRenderer(self._Layout()).Write(file)

		self.assertEqual(f"File '{file}' couldn't be written.", str(context.exception))
