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
# Copyright 2026-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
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
Unit tests for :mod:`pyTooling.Tracing.Render` and :mod:`pyTooling.Tracing.Render.Matplotlib`.
"""
from datetime                    import datetime, timedelta, timezone
from inspect                     import get_annotations
from io                          import BytesIO
from json                        import loads as json_loads
from math                        import ceil
from pathlib                     import Path
from re                          import search
from tempfile                    import TemporaryDirectory
from typing                      import Optional as Nullable
from unittest                    import skipUnless
from warnings                    import catch_warnings, simplefilter
from xml.etree                   import ElementTree

from pyTooling.Tracing           import Span, Trace, TracingError
from pyTooling.Tracing.CI        import CI, OTLP
from pyTooling.MetaClasses       import AbstractClassError
from pyTooling.Tracing.Render    import GanttLayout, GanttRow, Renderer, StepExclusion, ciSpanFilter, \
                                       msys2Environment, runnerCategory
from pyTooling.Testing           import Testcase

try:
	from matplotlib.figure                   import Figure

	from pyTooling.Tracing.Render.Matplotlib import MatplotlibRenderer
	HAS_MATPLOTLIB = True
except ImportError:  # pragma: no cover
	HAS_MATPLOTLIB = False

try:
	from pyTooling.Tracing.Render.Plotly import PlotlyJavaScript, PlotlyRenderer, TIME_AXIS_ORIGIN
	HAS_PLOTLY = True
except ImportError:  # pragma: no cover
	HAS_PLOTLY = False


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


_BEGIN = datetime(2026, 9, 15, 6, 35, 0, tzinfo=timezone.utc)
"""The time the example pipeline began."""


def _at(seconds: float) -> datetime:
	"""
	Return the time the given number of seconds after the example pipeline began.

	:param seconds: Seconds after the pipeline began.
	:returns:       The time.
	"""
	return _BEGIN + timedelta(seconds=seconds)


def _span(
	name:   str,
	begin:  int,
	end:    Nullable[int],
	parent: Span,
	kind:   str,
	task:   str = "",
	runner: str = "",
	result: str = ""
) -> Span:
	"""
	Create a recorded timespan with CI attributes.

	:param name:   The timespan's name.
	:param begin:  Seconds after the pipeline began, when the timespan began.
	:param end:    Seconds after the pipeline began, when the timespan ended, or ``None`` while running.
	:param parent: The parent timespan.
	:param kind:   The CI span kind.
	:param task:   Optional, the task name.
	:param runner: Optional, the runner label.
	:param result: Optional, the CI result.
	:returns:      The timespan.
	"""
	span = Span(name, _at(begin), None if end is None else _at(end), parent=parent)
	span[CI.Span.Kind] = kind
	if task != "":
		span[OTLP.CICD.Pipeline.Task.Name] = task

	if runner != "":
		span["github.runner.labels"] = [runner]

	if result != "":
		span[OTLP.CICD.Pipeline.Task.Run.Result] = result
	return span


def _pipeline() -> dict[str, Span]:
	"""
	Build an example pipeline.

	* A finished job with a step and a skipped step.
	* A running called workflow with a running job using MSYS2, a waiting job, and a skipped job.

	:returns: Dictionary of a name to its timespan, including the trace as ``Pipeline``.
	"""
	trace = Trace("Pipeline", _at(0), _at(100))
	trace[CI.Span.Kind] = "pipeline"

	s: dict[str, Span] = {"Pipeline": trace}
	s["Build (queued)"] =   _span("Build (queued)", 1, 4, trace, "queued", "Build", "ubuntu-26.04")
	s["Build"] =            _span("Build", 4, 30, trace, "job", "Build", "ubuntu-26.04", "success")
	s["Compile"] =          _span("Compile", 5, 20, s["Build"], "step", "Compile", result="success")
	s["Upload"] =           _span("Upload", 20, 20, s["Build"], "step", "Upload", result="skip")
	s["Tests"] =            _span("Tests", 10, None, trace, "workflow", "Tests")
	s["Windows (queued)"] = _span("Windows (queued)", 10, 15, s["Tests"], "queued", "Tests / Windows", "windows-2025")
	s["Windows"] =          _span("Windows", 15, None, s["Tests"], "job", "Tests / Windows", "windows-2025")
	s["Setup MSYS2"] =      _span("🟦 Setup MSYS2 for ucrt64", 16, 20, s["Windows"], "step", result="success")
	s["macOS (queued)"] =   _span("macOS (queued)", 12, None, s["Tests"], "queued", "Tests / macOS", "macos-15")
	s["Release"] =          _span("Release", 12, 12, s["Tests"], "job", "Tests / Release", "", "skip")
	return s


class Filter(Testcase):
	def _Names(self, spanFilter) -> list[str]:
		"""
		Lay out the example pipeline with a filter.

		:param spanFilter: The span filter.
		:returns:          The names of the rows.
		"""
		layout = GanttLayout(_pipeline()["Pipeline"], spanFilter=spanFilter, now=_at(50))
		return [row.Name for row in layout.IterateRows()]

	def test_Default(self) -> None:
		self.assertListEqual(["Pipeline", "Build", "Tests", "Windows", "macOS (queued)"], self._Names(ciSpanFilter()))

	def test_ExcludeNothing(self) -> None:
		names = self._Names(ciSpanFilter(excludeSteps=StepExclusion.Nothing, excludeSkippedJobs=False))

		self.assertListEqual(
			[
				"Pipeline", "Build", "Compile", "Upload", "Tests", "Windows", "🟦 Setup MSYS2 for ucrt64", "macOS (queued)",
				"Release"
			],
			names
		)
		self.assertListEqual(names, self._Names(ciSpanFilter(excludeSteps=False, excludeSkippedJobs=False)))

	def test_ExcludeSkippedSteps(self) -> None:
		names = self._Names(ciSpanFilter(excludeSteps=StepExclusion.Skipped))

		self.assertIn("Compile", names)
		self.assertNotIn("Upload", names)
		self.assertNotIn("Release", names)

	def test_ExcludeAllSteps(self) -> None:
		self.assertListEqual(self._Names(ciSpanFilter()), self._Names(ciSpanFilter(excludeSteps=True)))

	def test_HiddenParentHidesSubSpans(self) -> None:
		self.assertListEqual(["Pipeline", "Build", "Compile", "Upload"], self._Names(lambda span: span.Name != "Tests"))

	def test_ExcludeStepsType(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = ciSpanFilter(excludeSteps="all")

		self.assertEqual(
			"Parameter 'excludeSteps' is neither of type 'bool' nor 'StepExclusion'.", str(context.exception)
		)


class Categories(Testcase):
	def test_Runner(self) -> None:
		spans = _pipeline()

		self.assertEqual("ubuntu-26.04", runnerCategory(spans["Build"]))
		self.assertEqual("ubuntu-26.04", runnerCategory(spans["Compile"]), "A step takes its job's runner.")
		self.assertEqual("", runnerCategory(spans["Tests"]))
		self.assertEqual("", runnerCategory(spans["Pipeline"]))

	def test_MSYS2(self) -> None:
		spans = _pipeline()

		self.assertEqual("UCRT64", msys2Environment(spans["Windows"]))
		self.assertEqual("windows-2025 + UCRT64", runnerCategory(spans["Windows"]))
		self.assertEqual("windows-2025", runnerCategory(spans["Windows (queued)"]), "A waiting timespan has no steps.")

	def test_MSYS2_Native(self) -> None:
		"""A native Windows job skips the MSYS2 setup, or sets up the environment 'native'."""
		trace = Trace("Pipeline", _at(0), _at(10))
		skipped = _span("Windows", 1, 5, trace, "job", "Windows", "windows-2025")
		_span("🟦 Setup MSYS2 for UCRT64", 1, 1, skipped, "step", result="skip")
		native = _span("Windows native", 1, 5, trace, "job", "Windows native", "windows-2025")
		_span("🟦 Setup MSYS2 for native", 1, 2, native, "step", result="success")

		self.assertIsNone(msys2Environment(skipped))
		self.assertIsNone(msys2Environment(native))
		self.assertEqual("windows-2025", runnerCategory(native))


class Layout(Testcase):
	def _Layout(self) -> GanttLayout:
		"""
		Lay out the example pipeline without steps and skipped jobs.

		:returns: The layout.
		"""
		return GanttLayout(_pipeline()["Pipeline"], spanFilter=ciSpanFilter(), now=_at(50))

	def test_Rows(self) -> None:
		layout = self._Layout()

		self.assertListEqual(
			[
				("Pipeline", 0, "pipeline"), ("Build", 1, "job"), ("Tests", 1, "workflow"), ("Windows", 2, "job"),
				("macOS (queued)", 2, "queued")
			],
			[(row.Name, row.Depth, row.Kind) for row in layout.IterateRows()]
		)
		self.assertEqual(5, layout.RowCount)

	def test_ParentSpanID(self) -> None:
		rows = {row.Name: row for row in self._Layout().IterateRows()}

		self.assertIsNone(rows["Pipeline"].ParentSpanID)
		self.assertEqual(rows["Tests"].SpanID, rows["Windows"].ParentSpanID)

	def test_QueuedBarOnJobRow(self) -> None:
		bars = {row.Name: row for row in self._Layout().IterateRows()}["Build"].Bars

		self.assertListEqual(
			[(1.0, 4.0, True), (4.0, 30.0, False)],
			[(bar.BeginSinceOriginInSeconds, bar.EndSinceOriginInSeconds, bar.IsQueued) for bar in bars]
		)
		self.assertEqual(26.0, bars[1].DurationInSeconds)
		self.assertFalse(bars[1].IsRunning)

	def test_WaitingJob(self) -> None:
		"""A job that didn't start yet only has its waiting timespan, which gets a row of its own."""
		bars = {row.Name: row for row in self._Layout().IterateRows()}["macOS (queued)"].Bars

		self.assertEqual(1, len(bars))
		self.assertTrue(bars[0].IsQueued)
		self.assertTrue(bars[0].IsRunning)
		self.assertEqual(50.0, bars[0].EndSinceOriginInSeconds)

	def test_Running(self) -> None:
		rows = {row.Name: row for row in self._Layout().IterateRows()}
		bar = rows["Windows"].Bars[1]

		self.assertEqual(
			(15.0, 50.0, True), (bar.BeginSinceOriginInSeconds, bar.EndSinceOriginInSeconds, bar.IsRunning)
		)
		self.assertTrue(rows["Tests"].Bars[0].IsRunning)

	def test_BarTimes(self) -> None:
		"""A bar keeps the times it was built from, and converts them to offsets when they are asked for."""
		row = {row.Name: row for row in self._Layout().IterateRows()}["Build"]
		bar = row.Bars[1]

		self.assertEqual((_at(4), _at(30)), (bar.Begin, bar.End))
		self.assertEqual((4.0, 30.0), (bar.BeginSinceOriginInSeconds, bar.EndSinceOriginInSeconds))
		self.assertEqual(timedelta(seconds=26), bar.Duration)
		self.assertEqual(26.0, bar.DurationInSeconds)
		self.assertEqual(timedelta(seconds=3), bar.BeginSinceParent, "The waiting bar in front begins the row.")
		self.assertEqual((_at(1), _at(30)), (row.Begin, row.End))

	def test_Duration(self) -> None:
		self.assertEqual(timedelta(seconds=100), self._Layout().Duration)
		self.assertEqual(100.0, self._Layout().DurationInSeconds)
		self.assertEqual(120.0, GanttLayout(_pipeline()["Pipeline"], now=_at(120)).DurationInSeconds)

	def test_Times(self) -> None:
		layout = self._Layout()

		self.assertEqual(_at(0), layout.Origin)
		self.assertEqual(_at(100), layout.EndTime)
		self.assertFalse(layout.IsRunning)
		self.assertEqual(100.0, layout.WallTime)

	def test_UnmatchedQueued(self) -> None:
		"""A waiting timespan followed by another job stays on a row of its own."""
		trace = Trace("Pipeline", _at(0), _at(10))
		_span("A (queued)", 1, None, trace, "queued", "A")
		_span("B", 2, 5, trace, "job", "B")

		names = [row.Name for row in GanttLayout(trace, now=_at(6)).IterateRows()]
		self.assertListEqual(["Pipeline", "A (queued)", "B"], names)

	def test_SpanWithoutTimes(self) -> None:
		trace = Trace("Pipeline", _at(0), _at(10))
		Span("Skipped", parent=trace)

		self.assertEqual(0, len(list(GanttLayout(trace).IterateRows())[1].Bars))

	def test_NoBeginTime(self) -> None:
		with self.assertRaises(TracingError) as context:
			_ = GanttLayout(Trace("Pipeline"))

		self.assertEqual("Trace 'Pipeline' has no begin time, so it can't be laid out.", str(context.exception))

	def test_TraceType(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = GanttLayout(Span("span", _at(0), _at(1)))

		self.assertEqual("Parameter 'trace' is not of type 'Trace'.", str(context.exception))


class Statistics(Testcase):
	def test_PerCategory(self) -> None:
		layout = GanttLayout(_pipeline()["Pipeline"], spanFilter=ciSpanFilter(), now=_at(50))
		statistics = {entry.Category: entry for entry in layout.IterateStatistics()}
		ubuntu = statistics["ubuntu-26.04"]
		msys2 = statistics["windows-2025 + UCRT64"]

		self.assertEqual(("ubuntu-26.04", "windows-2025 + UCRT64", "macos-15"), layout.Categories)
		self.assertEqual(
			{"ubuntu-26.04", "windows-2025 + UCRT64"}, set(statistics), "A waiting or skipped job isn't counted."
		)
		self.assertEqual((1, (3.0,), (26.0,)), (ubuntu.JobCount, ubuntu.WaitTimes, ubuntu.RunTimes))
		self.assertEqual((5.0, 35.0), (msys2.MaximumWaitTime, msys2.MaximumRunTime))

	def test_Totals(self) -> None:
		layout = GanttLayout(_pipeline()["Pipeline"], now=_at(50))

		self.assertEqual(2, layout.JobCount)
		self.assertEqual(61.0, layout.RunnerTime)

	def test_IndependentOfFilter(self) -> None:
		layout = GanttLayout(_pipeline()["Pipeline"], spanFilter=lambda span: span.Name != "Tests", now=_at(50))

		self.assertEqual(2, layout.JobCount)

	def test_MinimumAverageMaximum(self) -> None:
		trace = Trace("Pipeline", _at(0), _at(100))
		for position, (started, completed) in enumerate(((2, 12), (6, 36), (10, 30))):
			_span(f"Job {position} (queued)", 0, started, trace, "queued", f"Job {position}", "ubuntu-26.04")
			_span(f"Job {position}", started, completed, trace, "job", f"Job {position}", "ubuntu-26.04", "success")

		entry = next(GanttLayout(trace).IterateStatistics())

		self.assertEqual((2.0, 6.0, 10.0), (entry.MinimumWaitTime, entry.AverageWaitTime, entry.MaximumWaitTime))
		self.assertEqual((10.0, 20.0, 30.0), (entry.MinimumRunTime, entry.AverageRunTime, entry.MaximumRunTime))
		self.assertEqual(60.0, entry.TotalRunTime)


@skipUnless(HAS_MATPLOTLIB, "Needs matplotlib, installed by the extra 'pyTooling[diagram]'.")
class Matplotlib(Testcase):
	def test_Figure(self) -> None:
		layout = GanttLayout(_pipeline()["Pipeline"], spanFilter=ciSpanFilter(), now=_at(50))
		figure = MatplotlibRenderer(layout).Render()
		axes =   figure.get_axes()[0]
		legend = figure.legends[0]
		title =  legend.get_title().get_text()
		texts =  [text.get_text() for text in legend.get_texts()]

		self.assertEqual(1, len(figure.get_axes()))
		self.assertEqual(5, len(axes.get_yticklabels()))
		self.assertEqual("Pipeline (1:40)", figure.get_suptitle())

		self.assertIn("started     2026-09-15 06:35:00 UTC", title)
		self.assertIn("finished    2026-09-15 06:36:40 UTC", title)
		self.assertIn("2 jobs", title)

		self.assertTrue(texts[0].startswith("ubuntu-26.04"))
		self.assertIn("0:03 / 0:03 / 0:03", texts[0])
		self.assertIn("waiting for a runner", texts)
		self.assertIn("pipeline, called workflow", texts)

	def test_SVG(self) -> None:
		spans = _pipeline()
		with TemporaryDirectory() as directory:
			file = Path(directory) / "report" / "Pipeline.svg"
			layout = GanttLayout(spans["Pipeline"], spanFilter=ciSpanFilter(), now=_at(50))
			MatplotlibRenderer(layout).Write(file)
			content = file.read_text(encoding="utf-8")

		self.assertIn(f'id="span-{spans["Build"].SpanID}"', content)
		self.assertIn(f'id="span-{spans["Build"].SpanID}-queued"', content)
		self.assertIn(f'id="span-{spans["Tests"].SpanID}"', content, "A called workflow is a line.")
		self.assertIn(f'id="span-{spans["Tests"].SpanID}-ends"', content)
		self.assertNotIn(f'id="span-{spans["Compile"].SpanID}"', content, "The step was filtered.")

	def test_PNG(self) -> None:
		with TemporaryDirectory() as directory:
			file = Path(directory) / "Pipeline.png"
			MatplotlibRenderer(GanttLayout(_pipeline()["Pipeline"], now=_at(50)), dpi=50).Write(file)

			self.assertEqual(b"\x89PNG", file.read_bytes()[:4])

	def test_PDF(self) -> None:
		with TemporaryDirectory() as directory:
			file = Path(directory) / "Pipeline.pdf"
			MatplotlibRenderer(GanttLayout(_pipeline()["Pipeline"], now=_at(50))).Write(file)
			content = file.read_bytes()

			self.assertEqual(b"%PDF", content[:4])
			self.assertTrue(content.rstrip().endswith(b"%%EOF"), "The document is complete.")

	def test_EveryFormatIsWritable(self) -> None:
		"""Every suffix the renderer names in 'FORMATS' is one it really writes."""
		layout = GanttLayout(_pipeline()["Pipeline"], now=_at(50))
		renderer = MatplotlibRenderer(layout, dpi=50)

		with TemporaryDirectory() as directory:
			for suffix in MatplotlibRenderer.FORMATS:
				with self.subTest(format=suffix):
					file = Path(directory) / f"Pipeline.{suffix}"
					renderer.Write(file)

					self.assertGreater(file.stat().st_size, 0)

	def test_Emoji(self) -> None:
		"""A character no installed font can draw is left out of the label, instead of an empty box and a warning."""
		trace = Trace("🔁 Pipeline", _at(0), _at(10))
		Span("🐧 Unit Tests - Python 3.14", _at(1), _at(5), parent=trace)

		with catch_warnings(record=True) as warnings:
			simplefilter("always")
			figure = MatplotlibRenderer(GanttLayout(trace), fontFamilies=("DejaVu Sans",)).Render()
			figure.canvas.draw()

		self.assertEqual("Unit Tests - Python 3.14", figure.get_axes()[0].get_yticklabels()[1].get_text().strip())
		self.assertEqual("Pipeline (0:10)", figure.get_suptitle())
		self.assertListEqual([], [str(warning.message) for warning in warnings if "Glyph" in str(warning.message)])

	def test_UnsupportedFormat(self) -> None:
		renderer = MatplotlibRenderer(GanttLayout(_pipeline()["Pipeline"]))

		with self.assertRaises(ValueError) as context:
			renderer.Write(Path("Pipeline.gif"))

		self.assertEqual("File 'Pipeline.gif' has an unsupported format.", str(context.exception))

	def test_FileType(self) -> None:
		renderer = MatplotlibRenderer(GanttLayout(_pipeline()["Pipeline"]))

		with self.assertRaises(TypeError):
			renderer.Write("Pipeline.svg")

	def test_Width(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = MatplotlibRenderer(GanttLayout(_pipeline()["Pipeline"], now=_at(50)), width=0)

		self.assertEqual("Parameter 'width' isn't positive.", str(context.exception))

	def test_ParameterChecks(self) -> None:
		layout = GanttLayout(_pipeline()["Pipeline"], now=_at(50))

		with self.assertRaises(TypeError) as context:
			_ = MatplotlibRenderer(layout, width="16")

		self.assertEqual("Parameter 'width' is not of type 'float' or 'int'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = MatplotlibRenderer(layout, rowHeight=None)

		self.assertEqual("Parameter 'rowHeight' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = MatplotlibRenderer(layout, fontSize="7")

		self.assertEqual("Parameter 'fontSize' is not of type 'float' or 'int'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = MatplotlibRenderer(layout, fontFamilies="Arial")

		self.assertEqual("Parameter 'fontFamilies' is not an iterable of 'str'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = MatplotlibRenderer(layout, fontFamilies=(1, 2))

		self.assertEqual("Parameter 'fontFamilies' is not an iterable of 'str'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = MatplotlibRenderer(layout, legendLocation=1)

		self.assertEqual("Parameter 'legendLocation' is not of type 'str'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = MatplotlibRenderer(layout, legendLocation="outside center")

		self.assertEqual("Parameter 'legendLocation' is not a location of a legend.", str(context.exception))
		self.assertEqual("Got value 'outside center'.", context.exception.__notes__[0])
		self.assertIn("upper right", context.exception.__notes__[1])
		self.assertIn("outside right upper", context.exception.__notes__[2])

		with self.assertRaises(TypeError) as context:
			_ = MatplotlibRenderer(layout, collapsible=1)

		self.assertEqual("Parameter 'collapsible' is not of type 'bool'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = MatplotlibRenderer(layout, collapsedKinds="job")

		self.assertEqual("Parameter 'collapsedKinds' is not an iterable of 'str'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = MatplotlibRenderer(layout, dpi=150.0)

		self.assertEqual("Parameter 'dpi' is not of type 'int'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = MatplotlibRenderer(layout, dpi=0)

		self.assertEqual("Parameter 'dpi' isn't positive.", str(context.exception))

	def test_Title(self) -> None:
		layout = GanttLayout(_pipeline()["Pipeline"], now=_at(50))

		self.assertEqual("Pipeline (1:40)", MatplotlibRenderer(layout).Title)
		self.assertEqual("Last night's run", MatplotlibRenderer(layout, title="Last night's run").Title)

	def test_LabelIdentifiers(self) -> None:
		spans = _pipeline()
		with TemporaryDirectory() as directory:
			file = Path(directory) / "Pipeline.svg"
			MatplotlibRenderer(GanttLayout(spans["Pipeline"], spanFilter=ciSpanFilter(), now=_at(50))).Write(file)
			content = file.read_text(encoding="utf-8")

		for name in ("Pipeline", "Build", "Tests", "Windows"):
			with self.subTest(row=name):
				self.assertIn(f'id="label-{spans[name].SpanID}"', content)
		self.assertNotIn("<script", content, "Only a collapsible file carries the script.")

	def test_CollapsibleSVG(self) -> None:
		spans = _pipeline()
		with TemporaryDirectory() as directory:
			file = Path(directory) / "Pipeline.svg"
			layout = GanttLayout(spans["Pipeline"], spanFilter=ciSpanFilter(excludeSteps=StepExclusion.Nothing), now=_at(50))
			MatplotlibRenderer(layout, collapsible=True).Write(file)
			content = file.read_text(encoding="utf-8")

		ElementTree.fromstring(content)
		data = json_loads(content.split("const data = ", 1)[1].split(";\n", 1)[0])
		rows = {row["id"]: row for row in data["rows"]}
		build = spans["Build"].SpanID
		compileStep = spans["Compile"].SpanID

		self.assertIn('<script type="text/ecmascript">', content)
		self.assertNotIn("/*DATA*/", content, "The script's placeholder is replaced by the rows.")
		self.assertIn(".gantt-marker", content, "The stylesheet is embedded.")
		self.assertTrue(rows[build]["collapsed"], "A job starts collapsed.")
		self.assertFalse(rows[spans["Tests"].SpanID]["collapsed"], "A called workflow starts expanded.")
		self.assertEqual(build, rows[compileStep]["parent"])
		self.assertIsNone(rows[spans["Pipeline"].SpanID]["parent"])

		def barTop(spanID: str) -> float:
			"""
			Nested function reading the top edge of a timespan's bar from the SVG file.

			:param spanID: The timespan's identifier.
			:returns:      The top edge in SVG coordinates.
			"""
			return float(search(rf'<g id="span-{spanID}">\s*<path d="M [\d.]+ ([\d.]+)', content).group(1))

		self.assertAlmostEqual(barTop(compileStep) - barTop(build), data["pitch"], places=3)

	def test_CollapsedKinds(self) -> None:
		renderer = MatplotlibRenderer(GanttLayout(_pipeline()["Pipeline"]), collapsible=True, collapsedKinds=("workflow",))

		self.assertTrue(renderer.Collapsible)
		self.assertEqual(frozenset({"workflow"}), renderer.CollapsedKinds)

	def test_CollapsibleNeedsSVG(self) -> None:
		renderer = MatplotlibRenderer(GanttLayout(_pipeline()["Pipeline"]), collapsible=True)

		with self.assertRaises(ValueError) as context:
			renderer.Write(Path("Pipeline.png"))

		self.assertEqual("File 'Pipeline.png' can't be collapsible.", str(context.exception))

	def _Draw(self, renderer: MatplotlibRenderer) -> Figure:
		"""
		Draw a chart completely, so the positions of its parts are known.

		:param renderer: The renderer.
		:returns:        The drawn chart.
		"""
		figure = renderer.Render()
		figure.savefig(BytesIO(), format="svg")
		return figure

	def test_Indentation(self) -> None:
		"""The labels begin at a common left edge, are indented by their depth, and end in front of the axis."""
		spanFilter = ciSpanFilter(excludeSteps=StepExclusion.Skipped)
		layout =     GanttLayout(_pipeline()["Pipeline"], spanFilter=spanFilter, now=_at(50))
		for dpi in (100, 150):
			with self.subTest(dpi=dpi):
				figure =     MatplotlibRenderer(layout, dpi=dpi).Render()
				figure.dpi = dpi
				figure.savefig(BytesIO(), format="png")
				axes =   figure.get_axes()[0]
				labels = axes.get_yticklabels()
				boxes =  [label.get_window_extent() for label in labels]

				self.assertEqual(
					["Pipeline", "    Build", "        Compile", "    Tests", "        Windows"],
					[label.get_text().replace("\u00a0", " ") for label in labels[:5]]
				)
				for box in boxes:
					self.assertAlmostEqual(boxes[0].x0, box.x0, places=3)
					self.assertGreaterEqual(box.x0, 0)
					self.assertLess(box.x1, axes.get_window_extent().x0)

	def test_Indentation_Collapsible(self) -> None:
		"""The marker in front of the outermost label has the space of one depth."""
		layout = GanttLayout(_pipeline()["Pipeline"], spanFilter=ciSpanFilter(), now=_at(50))
		labels = MatplotlibRenderer(layout, collapsible=True).Render().get_axes()[0].get_yticklabels()

		self.assertEqual(
			["    Pipeline", "        Build"], [label.get_text().replace("\u00a0", " ") for label in labels[:2]]
		)

	def test_LegendLocation_Outside(self) -> None:
		"""A legend beside the rows covers neither the rows, nor the labels, nor the title."""
		layout = GanttLayout(_pipeline()["Pipeline"], spanFilter=ciSpanFilter(), now=_at(50))
		inside = self._Draw(MatplotlibRenderer(layout, legendLocation="upper right"))
		locations = {
			"upper": ("outside upper left", "outside upper center", "outside upper right"),
			"lower": ("outside lower left", "outside lower center", "outside lower right"),
			"left":  ("outside left upper", "outside center left", "outside left lower"),
			"right": ("outside right upper", "outside center right", "outside right lower")
		}
		for side, names in locations.items():
			for name in names:
				with self.subTest(location=name):
					figure = self._Draw(MatplotlibRenderer(layout, legendLocation=name, width=12))
					axes =   figure.get_axes()[0]
					legend = figure.legends[0].get_window_extent()
					rows =   axes.get_tightbbox()

					self.assertIsNone(axes.get_legend())
					self.assertGreaterEqual(legend.x0, 0)
					self.assertGreaterEqual(legend.y0, 0)
					self.assertLessEqual(legend.x1, figure.bbox.x1)
					self.assertLessEqual(legend.y1, figure._suptitle.get_window_extent().y0)
					if side == "upper":
						self.assertGreater(legend.y0, rows.y1)
					elif side == "lower":
						self.assertLess(legend.y1, rows.y0)
					elif side == "left":
						self.assertLess(legend.x1, rows.x0)
					else:
						self.assertGreater(legend.x0, rows.x1)

					if side in ("upper", "lower"):
						self.assertGreater(figure.get_figheight(), inside.get_figheight())
						self.assertAlmostEqual(
							inside.get_axes()[0].get_window_extent().height, axes.get_window_extent().height, delta=10,
							msg="The rows keep their height."
						)

	def test_LegendLocation_Inside(self) -> None:
		layout = GanttLayout(_pipeline()["Pipeline"], spanFilter=ciSpanFilter(), now=_at(50))
		figure = MatplotlibRenderer(layout, legendLocation="lower left").Render()

		self.assertEqual(0, len(figure.legends))
		self.assertIsNotNone(figure.get_axes()[0].get_legend())

	def test_Ticks(self) -> None:
		"""The distance of two ticks is round in seconds, minutes, hours or days."""
		for duration, width, expected in (
			(0.3,     16, ["0:00", "0:01"]),
			(7,       16, ["0:00", "0:01", "0:02", "0:03", "0:04", "0:05", "0:06", "0:07"]),
			(61,      16, ["0:00", "0:10", "0:20", "0:30", "0:40", "0:50", "1:00"]),
			(600,     16, [f"{minute}:00" for minute in range(11)]),
			(600,     6,  ["0:00", "2:00", "4:00", "6:00", "8:00", "10:00"]),
			(5400,    6,  ["0:00", "15:00", "30:00", "45:00", "1:00:00", "1:15:00", "1:30:00"]),
			(1500,    16, ["0:00", "5:00", "10:00", "15:00", "20:00", "25:00"]),
			(30000,   16, ["0:00"] + [f"{hour}:00:00" for hour in range(1, 9)]),
			(100000,  16, ["0:00"] + [f"{hour}:00:00" for hour in range(4, 25, 4)]),
			(3000000, 16, ["0:00"] + [f"{day * 24}:00:00" for day in range(5, 35, 5)])
		):
			with self.subTest(duration=duration, width=width):
				figure = self._Draw(MatplotlibRenderer(GanttLayout(Trace("Pipeline", _at(0), _at(duration))), width=width))

				self.assertEqual(expected, [label.get_text() for label in figure.get_axes()[0].get_xticklabels()])

	def test_TheRendererIsAbstract(self) -> None:
		with self.assertRaises(AbstractClassError):
			_ = Renderer(GanttLayout(_pipeline()["Pipeline"]))


class _Renderer(Renderer[None]):
	"""A renderer drawing nothing, to test what the base-class composes independently of a drawing library."""
	FORMATS = ("txt", )  #: The file formats this renderer writes.

	def Render(self) -> None:
		"""
		Draw nothing.

		:returns: ``None``.
		"""

	def _Write(self, figure: None, file: Path, fileFormat: str) -> None:
		"""
		Write nothing.

		:param figure:     Unused.
		:param file:       Unused.
		:param fileFormat: Unused.
		"""


class Legend(Testcase):
	def test_Seconds(self) -> None:
		self.assertEqual("0:00", Renderer.FormatSeconds(0.4))
		self.assertEqual("1:00", Renderer.FormatSeconds(59.6))
		self.assertEqual("1:02:05", Renderer.FormatSeconds(3725))

	def test_Time(self) -> None:
		self.assertEqual("2026-09-15 06:35:00 UTC", Renderer.FormatTime(_BEGIN))

	def test_TitleAndLabel(self) -> None:
		renderer = _Renderer(GanttLayout(_pipeline()["Pipeline"], spanFilter=ciSpanFilter(), now=_at(50)))
		title = renderer.LegendTitle()
		label = renderer.LegendLabel("ubuntu-26.04")

		self.assertIn("started     2026-09-15 06:35:00 UTC\n", title)
		self.assertIn("2 jobs", title)
		self.assertTrue(label.startswith("ubuntu-26.04 "))
		self.assertIn("0:03 / 0:03 / 0:03", label)
		self.assertEqual(title.split("\n")[-1].index("jobs") + 4, label.index(" 1   ") + 2, "Columns align.")


def _plain(text: str) -> str:
	"""
	Undo the non-breaking spaces and line breaks of plotly's markup.

	:param text: The text in plotly's markup.
	:returns:    The text with spaces and ``\\n``.
	"""
	return text.replace("\u00a0", " ").replace("<br>", "\n")


@skipUnless(HAS_PLOTLY, "Needs plotly, installed by the extra 'pyTooling[diagram]'.")
class Plotly(Testcase):
	def test_Figure(self) -> None:
		figure = PlotlyRenderer(GanttLayout(_pipeline()["Pipeline"], spanFilter=ciSpanFilter(), now=_at(50))).Render()
		names = [_plain(trace.name) for trace in figure.data]

		self.assertEqual("Pipeline (1:40)", figure.layout.title.text)
		self.assertEqual(5, len(figure.layout.yaxis.ticktext))
		self.assertEqual("date", figure.layout.xaxis.type)
		self.assertIn("started     2026-09-15 06:35:00 UTC\n", _plain(figure.layout.legend.title.text))
		self.assertTrue(names[0].startswith("ubuntu-26.04"))
		self.assertIn("0:03 / 0:03 / 0:03", names[0])
		self.assertIn("waiting for a runner", names)
		self.assertIn("pipeline, called workflow", names)

	def test_Bars(self) -> None:
		figure = PlotlyRenderer(GanttLayout(_pipeline()["Pipeline"], spanFilter=ciSpanFilter(), now=_at(50))).Render()
		bars = {_plain(trace.name).split("  ")[0]: trace for trace in figure.data if trace.type == "bar"}
		build = bars["ubuntu-26.04"]
		queued = bars["waiting for a runner"]
		windows = bars["windows-2025 + UCRT64"]

		self.assertEqual(TIME_AXIS_ORIGIN + timedelta(seconds=4), build.base[0])
		self.assertEqual(26_000, build.x[0], "A bar's length is its duration in milliseconds.")
		self.assertEqual(
			["Build", "2026-09-15 06:35:04 UTC", "2026-09-15 06:35:30 UTC", "0:26", "ubuntu-26.04"],
			list(build.customdata[0])
		)
		self.assertEqual((1, 3_000), (queued.y[0], queued.x[0]), "The waiting bar is on the job's row.")
		self.assertEqual("/", windows.marker.pattern.shape[0], "A running bar is hatched.")
		self.assertEqual("windows-2025 + UCRT64, running", windows.customdata[0][4])

	def test_Lines(self) -> None:
		figure = PlotlyRenderer(GanttLayout(_pipeline()["Pipeline"], spanFilter=ciSpanFilter(), now=_at(50))).Render()
		lines = [trace for trace in figure.data if trace.type == "scatter"]

		self.assertEqual(["solid", "dash"], [line.line.dash for line in lines], "The running called workflow is dashed.")
		self.assertEqual([True, False], [line.showlegend for line in lines])

	def test_Labels(self) -> None:
		"""The labels are aligned to the left and indented by their depth, and the left margin has their width."""
		layout = GanttLayout(_pipeline()["Pipeline"], spanFilter=ciSpanFilter(), now=_at(50))
		figure = PlotlyRenderer(layout).Render()
		axis =   figure.layout.yaxis

		self.assertEqual(
			["Pipeline", "    Build", "    Tests", "        Windows", "        macOS (queued)"],
			[_plain(text) for text in axis.ticktext]
		)
		self.assertEqual("inside", axis.ticklabelposition, "plotly aligns only these labels to the left.")
		self.assertEqual("allow", axis.ticklabeloverflow)
		self.assertEqual(-figure.layout.margin.l, axis.ticklabelstandoff)
		self.assertEqual(ceil((9 * 0.35 + 13 * 0.65) * 11) + 10, figure.layout.margin.l)

	def test_Labels_Emoji(self) -> None:
		"""An emoji is wider than a letter."""
		widths = []
		for name in ("ab", "\U0001F427b"):
			figure = PlotlyRenderer(GanttLayout(Trace(name, _at(0), _at(10)))).Render()
			widths.append(figure.layout.margin.l)

		self.assertLess(widths[0], widths[1])

	def test_LegendLocation(self) -> None:
		"""The legend is between the title and the rows, and the chart is higher by the legend."""
		layout = GanttLayout(_pipeline()["Pipeline"], spanFilter=ciSpanFilter(), now=_at(50))
		figure = PlotlyRenderer(layout).Render()
		legend = figure.layout.legend
		margin = figure.layout.margin

		self.assertEqual("bottom", legend.yanchor)
		self.assertGreater(legend.y, 1)
		self.assertAlmostEqual(12 * 20, figure.layout.height - margin.t - margin.b, msg="The rows keep their height.")
		self.assertGreater(margin.t, 11 * 1.3 * 5 + 19 * 5, "Five lines of the title and five entries.")

	def test_Escaping(self) -> None:
		trace = Trace("<b>Pipeline</b>", _at(0), _at(10))
		Span("Tests & <i>Checks</i>", _at(1), _at(5), parent=trace)
		figure = PlotlyRenderer(GanttLayout(trace)).Render()

		self.assertEqual("&lt;b&gt;Pipeline&lt;/b&gt; (0:10)", figure.layout.title.text)
		self.assertEqual("\u00a0\u00a0\u00a0\u00a0Tests &amp; &lt;i&gt;Checks&lt;/i&gt;", figure.layout.yaxis.ticktext[1])

	def test_HTML(self) -> None:
		with TemporaryDirectory() as directory:
			embedded = Path(directory) / "report" / "Pipeline.html"
			cdn = Path(directory) / "Pipeline-CDN.html"
			PlotlyRenderer(GanttLayout(_pipeline()["Pipeline"], now=_at(50))).Write(embedded)
			PlotlyRenderer(GanttLayout(_pipeline()["Pipeline"], now=_at(50)), includePlotlyJS=PlotlyJavaScript.CDN).Write(cdn)
			embeddedContent = embedded.read_text(encoding="utf-8")
			cdnContent = cdn.read_text(encoding="utf-8")

		self.assertIn("<html>", embeddedContent)
		self.assertGreater(len(embeddedContent), 1_000_000, "plotly's library is embedded.")
		self.assertIn("Plotly.newPlot", cdnContent)
		self.assertIn("cdn.plot.ly", cdnContent)

	def test_JSON(self) -> None:
		with TemporaryDirectory() as directory:
			file = Path(directory) / "Pipeline.json"
			PlotlyRenderer(GanttLayout(_pipeline()["Pipeline"], spanFilter=ciSpanFilter(), now=_at(50))).Write(file)
			content = json_loads(file.read_text(encoding="utf-8"))

		self.assertEqual("Pipeline (1:40)", content["layout"]["title"]["text"])
		self.assertEqual(5, len(content["layout"]["yaxis"]["ticktext"]))

	def test_UnsupportedFormat(self) -> None:
		with self.assertRaises(ValueError) as context:
			PlotlyRenderer(GanttLayout(_pipeline()["Pipeline"])).Write(Path("Pipeline.svg"))

		self.assertEqual("File 'Pipeline.svg' has an unsupported format.", str(context.exception))

	def test_FileType(self) -> None:
		with self.assertRaises(TypeError):
			PlotlyRenderer(GanttLayout(_pipeline()["Pipeline"])).Write("Pipeline.html")

	def test_LayoutType(self) -> None:
		with self.assertRaises(TypeError):
			_ = PlotlyRenderer(_pipeline()["Pipeline"])

	def test_Width(self) -> None:
		layout = GanttLayout(_pipeline()["Pipeline"], now=_at(50))

		with self.assertRaises(TypeError) as context:
			_ = PlotlyRenderer(layout, width=800.0)

		self.assertEqual("Parameter 'width' is not of type 'int'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = PlotlyRenderer(layout, width=0)

		self.assertEqual("Parameter 'width' isn't positive.", str(context.exception))

	def test_RowHeight(self) -> None:
		layout = GanttLayout(_pipeline()["Pipeline"], now=_at(50))

		with self.assertRaises(ValueError) as context:
			_ = PlotlyRenderer(layout, rowHeight=None)

		self.assertEqual("Parameter 'rowHeight' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = PlotlyRenderer(layout, rowHeight="20")

		self.assertEqual("Parameter 'rowHeight' is not of type 'int'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = PlotlyRenderer(layout, rowHeight=0)

		self.assertEqual("Parameter 'rowHeight' isn't positive.", str(context.exception))

	def test_FontSize(self) -> None:
		layout = GanttLayout(_pipeline()["Pipeline"], now=_at(50))

		self.assertEqual(12, PlotlyRenderer(layout, fontSize=12).FontSize)

		with self.assertRaises(ValueError) as context:
			_ = PlotlyRenderer(layout, fontSize=None)

		self.assertEqual("Parameter 'fontSize' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = PlotlyRenderer(layout, fontSize="11")

		self.assertEqual("Parameter 'fontSize' is not of type 'float' or 'int'.", str(context.exception))

		with self.assertRaises(ValueError) as context:
			_ = PlotlyRenderer(layout, fontSize=-1.0)

		self.assertEqual("Parameter 'fontSize' isn't positive.", str(context.exception))

	def test_IncludePlotlyJS(self) -> None:
		layout = GanttLayout(_pipeline()["Pipeline"], now=_at(50))

		self.assertIs(PlotlyJavaScript.Embedded, PlotlyRenderer(layout).IncludePlotlyJS)

		with self.assertRaises(ValueError) as context:
			_ = PlotlyRenderer(layout, includePlotlyJS=None)

		self.assertEqual("Parameter 'includePlotlyJS' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = PlotlyRenderer(layout, includePlotlyJS=True)

		self.assertEqual("Parameter 'includePlotlyJS' is not of type 'PlotlyJavaScript'.", str(context.exception))


class TypeHints(Testcase):
	def test_PropertyNamedLikeAClass(self) -> None:
		"""A field's annotation names the class, although the class body has a property of that name."""
		self.assertIs(Span, get_annotations(GanttRow, eval_str=True)["_span"])
		self.assertIs(Trace, get_annotations(GanttLayout, eval_str=True)["_trace"])
