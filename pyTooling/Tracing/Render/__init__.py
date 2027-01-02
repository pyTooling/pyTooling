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
Backend independent layout of a software execution trace as a Gantt chart.

:class:`GanttLayout` arranges the timespans of a trace in rows, with times in seconds after the trace began, and
summarizes the jobs of a CI pipeline per runner category. A renderer like :mod:`pyTooling.Tracing.Render.Matplotlib`
only draws these rows and statistics, so every renderer shows the same chart.

.. hint::

   See :ref:`high-level help <TRACING/Render>` for explanations and usage examples.
"""
from __future__                  import annotations

from datetime                    import datetime
from enum                        import Enum
from pathlib                     import Path
from re                          import IGNORECASE, compile as re_compile
from typing                      import Callable, ClassVar, Generic, Iterator, Optional as Nullable, TypeVar, Union

from pyTooling.Decorators        import export, readonly
from pyTooling.MetaClasses       import ExtendedType, abstractclass, abstractmethod
from pyTooling.Common            import getFullyQualifiedName
from pyTooling.DataModel         import Predicate
from pyTooling.Diagram.Gantt     import Bar, Diagram, Row
from pyTooling.Stopwatch         import Duration
from pyTooling.Tracing           import Span, Trace, TracingError
from pyTooling.Tracing.CI        import CI, OTLP, Result, SpanKind


__all__ = ["SpanFilter", "SpanCategory", "MSYS2_SETUP_STEP", "LINE_LEGEND_LABEL", "QUEUED_LEGEND_LABEL"]

_FigureType = TypeVar("_FigureType")
"""Type of the drawing a renderer's backend produces, e.g. matplotlib's :class:`~matplotlib.figure.Figure`."""

_Span = Span
"""
Alias of :class:`~pyTooling.Tracing.Span` for annotations in a class with a property named ``Span``, which the class
body binds.
"""

_Trace = Trace
"""
Alias of :class:`~pyTooling.Tracing.Trace` for annotations in a class with a property named ``Trace``, which the class
body binds.
"""

LINE_LEGEND_LABEL = "pipeline, called workflow"
"""The legend's label of the line drawn for the pipeline and every called workflow."""

QUEUED_LEGEND_LABEL = "waiting for a runner"
"""The legend's label of the bars showing the time a job waited for a runner."""

SpanFilter = Predicate[Span]
"""A function deciding whether a timespan - and with it, its sub-spans - is shown."""

SpanCategory = Callable[[Span], str]
"""A function returning the category of a timespan, e.g. the runner it ran on. The empty string means no category."""

MSYS2_SETUP_STEP = re_compile(r"Setup MSYS2 for (\w+)", IGNORECASE)
"""Pattern of the step name setting up MSYS2 in a CI job, capturing the MSYS2 environment, e.g. ``UCRT64``."""


@export
class StepExclusion(Enum):
	"""
	Which steps of CI jobs a filter created by :func:`ciSpanFilter` hides.
	"""
	Nothing = 0  #: Show every step.
	Skipped = 1  #: Hide the steps that were skipped.
	All =     2  #: Hide every step.


@export
def ciSpanFilter(
	excludeSteps:       Union[bool, StepExclusion] = StepExclusion.All,
	excludeSkippedJobs: bool = True
) -> SpanFilter:
	"""
	Create a span filter for the trace of a CI pipeline.

	Steps outnumber jobs by far - a pipeline of 74 jobs has more than 1600 steps, of which a third were skipped - and a
	skipped job has neither waited nor run.

	:param excludeSteps:       Optional, which steps to hide; ``True`` stands for :attr:`StepExclusion.All`, ``False`` for
	                           :attr:`StepExclusion.Nothing`. Default: :attr:`StepExclusion.All`.
	:param excludeSkippedJobs: Optional, hide the jobs that were skipped. Default: ``True``.
	:returns:                  The span filter.
	:raises TypeError:         If parameter 'excludeSteps' is neither of type :class:`bool` nor :class:`StepExclusion`.
	"""
	if isinstance(excludeSteps, bool):
		excludeSteps = StepExclusion.All if excludeSteps else StepExclusion.Nothing
	elif not isinstance(excludeSteps, StepExclusion):
		ex = TypeError("Parameter 'excludeSteps' is neither of type 'bool' nor 'StepExclusion'.")
		ex.add_note(f"Got type '{getFullyQualifiedName(excludeSteps)}'.")
		raise ex

	def spanFilter(span: Span) -> bool:
		"""
		Nested function hiding steps and skipped jobs as configured.

		:param span: The timespan.
		:returns:    ``False``, if the timespan is hidden.
		"""
		kind = span.get(CI.Span.Kind)
		if kind == SpanKind.Step:
			if excludeSteps is StepExclusion.All:
				return False
			return excludeSteps is StepExclusion.Nothing or span.get(OTLP.CICD.Pipeline.Task.Run.Result) != Result.Skip
		elif kind == SpanKind.Job and excludeSkippedJobs:
			return span.get(OTLP.CICD.Pipeline.Task.Run.Result) != Result.Skip

		return True

	return spanFilter


@export
def msys2Environment(job: Span) -> Nullable[str]:
	"""
	Return the MSYS2 environment a CI job used.

	The environment is taken from a step of the job, which matches :data:`MSYS2_SETUP_STEP` and succeeded. A job running
	natively on Windows skips that step or sets up the environment ``native``.

	:param job: The job's timespan.
	:returns:   The environment in upper case, e.g. ``UCRT64``, or ``None`` if the job didn't use an MSYS2 environment.
	"""
	for step in job.IterateSubSpans():
		if (match := MSYS2_SETUP_STEP.search(step.Name)) is None:
			continue
		elif step.get(OTLP.CICD.Pipeline.Task.Run.Result) != Result.Success:
			continue
		elif (environment := match.group(1).upper()) != "NATIVE":
			return environment

	return None


@export
def runnerCategory(span: Span) -> str:
	"""
	Span category naming the runner a timespan ran on, and the MSYS2 environment of a job using MSYS2.

	The runner is the first runner label of the timespan or its nearest ancestor. A job using an MSYS2 environment
	(see :func:`msys2Environment`) is a category of its own, e.g. ``windows-2025 + UCRT64``, because it takes
	significantly longer than a native job on the same runner.

	:param span: The timespan.
	:returns:    The category, or the empty string if neither the timespan nor an ancestor has a runner label.
	"""
	label = ""
	job: Nullable[Span] = None
	current: Nullable[Span] = span
	while current is not None:
		if job is None and current.get(CI.Span.Kind) == SpanKind.Job:
			job = current

		# the key pyTooling.GitHub's trace reader stores a job's runner labels under
		if label == "" and "github.runner.labels" in current and len(labels := current["github.runner.labels"]) > 0:
			label = str(labels[0])
		current = current.Parent

	if label != "" and job is not None and (environment := msys2Environment(job)) is not None:
		return f"{label} + {environment}"

	return label


@export
class GanttBar(Bar):
	"""
	A bar of a trace's Gantt chart: the time range one timespan occupies.

	It adds to :class:`~pyTooling.Diagram.Gantt.Bar` what a trace knows about a timespan and a schedule doesn't:
	whether the bar is the time a job waited for a runner, and whether its timespan is still running.
	"""
	_queued:  bool  #: The bar is the time a job waited for a runner.
	_running: bool  #: The bar's timespan is still running, so the bar ends at the layout's current time.

	def __init__(self, begin: datetime, end: datetime, queued: bool, running: bool, *, parent: GanttRow) -> None:
		"""
		Initializes a bar and appends it to its row.

		:param begin:       Begin of the bar.
		:param end:         End of the bar.
		:param queued:      The bar is the time a job waited for a runner.
		:param running:     The bar's timespan is still running.
		:param parent:      The row the bar sits in.
		:raises ValueError: If parameter 'begin' is None.
		:raises TypeError:  If parameter 'begin' is not of type :class:`~datetime.datetime`.
		:raises ValueError: If parameter 'end' is None.
		:raises TypeError:  If parameter 'end' is not of type :class:`~datetime.datetime`.
		:raises ValueError: If parameter 'parent' is None.
		:raises TypeError:  If parameter 'parent' is not of type :class:`~pyTooling.Diagram.Gantt.Row`.
		:raises ValueError: If the end precedes the begin.
		"""
		super().__init__(begin, end, parent=parent)

		self._queued =  queued
		self._running = running

	@readonly
	def IsQueued(self) -> bool:
		"""
		Read-only property to access whether the bar is the time a job waited for a runner (:attr:`_queued`).

		:returns: ``True``, if the bar shows waiting.
		"""
		return self._queued

	@readonly
	def IsRunning(self) -> bool:
		"""
		Read-only property to access whether the bar's timespan is still running (:attr:`_running`).

		:returns: ``True``, if the bar ends at the layout's current time.
		"""
		return self._running


@export
class GanttRow(Row):
	"""
	A row of a trace's Gantt chart: one timespan, with the bar a job waited for a runner in front of the job's bar.

	It adds to :class:`~pyTooling.Diagram.Gantt.Row` the timespan the row shows, where that timespan sits in the
	trace's tree, and the category its bars are colored by.
	"""
	_span:     _Span  #: The timespan shown by the row.
	_depth:    int    #: Nesting depth of the timespan, where the trace is at depth 0.
	_category: str    #: Category of the timespan, or the empty string.

	def __init__(self, span: Span, depth: int, category: str, *, parent: GanttLayout) -> None:
		"""
		Initializes a row without bars and appends it to its layout.

		:param span:        The timespan shown by the row.
		:param depth:       Nesting depth of the timespan, where the trace is at depth 0.
		:param category:    Category of the timespan, or the empty string.
		:param parent:      The layout the row belongs to.
		:raises ValueError: If parameter 'parent' is None.
		:raises TypeError:  If parameter 'parent' is not of type :class:`~pyTooling.Diagram.Gantt.Diagram`.
		"""
		super().__init__(span.Name, parent=parent)

		self._span =     span
		self._depth =    depth
		self._category = category

	@readonly
	def Span(self) -> Span:
		"""
		Read-only property to access the timespan shown by the row (:attr:`_span`).

		:returns: The timespan.
		"""
		return self._span

	@readonly
	def SpanID(self) -> str:
		"""
		Read-only property to access the identifier of the row's timespan.

		:returns: The timespan's identifier, as 16 hex digits.
		"""
		return self._span.SpanID

	@readonly
	def ParentSpanID(self) -> Nullable[str]:
		"""
		Read-only property to return the identifier of the row's parent timespan.

		:returns: The parent's identifier, as 16 hex digits, or ``None`` for the trace.
		"""
		return None if self._span.Parent is None else self._span.Parent.SpanID

	@readonly
	def Kind(self) -> Nullable[str]:
		"""
		Read-only property to return the CI span kind of the row's timespan.

		:returns: The value of :data:`~pyTooling.Tracing.CI.CI.Span.Kind`, or ``None`` if the timespan has none.
		"""
		return self._span.get(CI.Span.Kind)

	@readonly
	def Depth(self) -> int:
		"""
		Read-only property to access the nesting depth of the row's timespan (:attr:`_depth`).

		:returns: The depth, where the trace is at depth 0.
		"""
		return self._depth

	@readonly
	def Category(self) -> str:
		"""
		Read-only property to access the category of the row's timespan (:attr:`_category`).

		:returns: The category, or the empty string.
		"""
		return self._category


@export
class CategoryStatistics(metaclass=ExtendedType, slots=True):
	"""
	The waiting and running times of the jobs of one category.

	A category is e.g. a runner image.
	"""
	_category:  str          #: The category.
	_waitTimes: list[float]  #: Seconds each job waited for a runner.
	_runTimes:  list[float]  #: Seconds each job ran.

	def __init__(self, category: str) -> None:
		"""
		Initializes the statistics of a category without jobs.

		:param category: The category.
		"""
		self._category =  category
		self._waitTimes = []
		self._runTimes =  []

	def _AddJob(self, waitTime: float, runTime: float) -> None:
		"""
		Add a job's times to the statistics.

		:param waitTime: Seconds the job waited for a runner.
		:param runTime:  Seconds the job ran.
		"""
		self._waitTimes.append(waitTime)
		self._runTimes.append(runTime)

	@readonly
	def Category(self) -> str:
		"""
		Read-only property to access the category (:attr:`_category`).

		:returns: The category.
		"""
		return self._category

	@readonly
	def JobCount(self) -> int:
		"""
		Read-only property to return the number of jobs.

		:returns: Number of jobs.
		"""
		return len(self._runTimes)

	@readonly
	def WaitTimes(self) -> tuple[float, ...]:
		"""
		Read-only property to return the waiting times of all jobs (:attr:`_waitTimes`).

		:returns: A tuple containing the seconds each job waited for a runner.
		"""
		return tuple(self._waitTimes)

	@readonly
	def RunTimes(self) -> tuple[float, ...]:
		"""
		Read-only property to return the running times of all jobs (:attr:`_runTimes`).

		:returns: A tuple containing the seconds each job ran.
		"""
		return tuple(self._runTimes)

	@readonly
	def MinimumWaitTime(self) -> float:
		"""
		Read-only property to return the shortest time a job waited for a runner.

		:returns: Seconds.
		"""
		return min(self._waitTimes)

	@readonly
	def AverageWaitTime(self) -> float:
		"""
		Read-only property to return the average time a job waited for a runner.

		:returns: Seconds.
		"""
		from statistics import fmean

		return fmean(self._waitTimes)

	@readonly
	def MaximumWaitTime(self) -> float:
		"""
		Read-only property to return the longest time a job waited for a runner.

		:returns: Seconds.
		"""
		return max(self._waitTimes)

	@readonly
	def MinimumRunTime(self) -> float:
		"""
		Read-only property to return the shortest time a job ran.

		:returns: Seconds.
		"""
		return min(self._runTimes)

	@readonly
	def AverageRunTime(self) -> float:
		"""
		Read-only property to return the average time a job ran.

		:returns: Seconds.
		"""
		from statistics import fmean

		return fmean(self._runTimes)

	@readonly
	def MaximumRunTime(self) -> float:
		"""
		Read-only property to return the longest time a job ran.

		:returns: Seconds.
		"""
		return max(self._runTimes)

	@readonly
	def TotalRunTime(self) -> float:
		"""
		Read-only property to return the time all jobs ran, added up.

		:returns: Seconds.
		"""
		return sum(self._runTimes)


@export
class GanttLayout(Diagram):
	"""
	The layout of a trace as a Gantt chart: one row per shown timespan, in the trace's tree order, and the statistics of
	the trace's jobs per category.

	It is a :class:`~pyTooling.Diagram.Gantt.Diagram` whose origin is the time the trace began, so everything a chart
	is drawn from - rows, bars and the offsets between them - is answered by the diagram, and this class adds what
	only a trace has: the filter deciding which timespans are shown, and the statistics of its jobs.

	A timespan of kind ``queued`` is drawn on the row of the job directly following it, if that job has the same task
	name - otherwise the job is still waiting, and the waiting timespan gets a row of its own.

	The statistics count every job of the trace, which wasn't skipped and has a category - independently of the filter
	deciding which rows are shown.
	"""
	_trace:      _Trace                         #: The trace laid out.
	_now:        datetime                       #: The time a running timespan's bar ends at.
	_spanFilter: Nullable[SpanFilter]           #: The function deciding which timespans are shown, or ``None`` for all.
	_categorize: SpanCategory                   #: The function returning a timespan's category.
	_categories: dict[str, None]                #: The categories of rows and statistics, as an ordered set.
	_statistics: dict[str, CategoryStatistics]  #: The statistics of the jobs per category.
	_duration:   float                          #: The end of the last bar in seconds after the trace began.

	def __init__(
		self,
		trace:      Trace,
		*,
		spanFilter: Nullable[SpanFilter] = None,
		categorize: SpanCategory = runnerCategory,
		now:        Nullable[datetime] = None
	) -> None:
		"""
		Initializes the layout of a trace.

		:param trace:         The trace to lay out.
		:param spanFilter:    Optional, function deciding which timespans are shown. A hidden timespan hides its
		                      sub-spans. Default: all timespans are shown.
		:param categorize:    Optional, function returning a timespan's category. Default: :func:`runnerCategory`.
		:param now:           Optional, the time a running timespan's bar ends at. Default: the current system time.
		:raises TypeError:    If parameter 'trace' is not of type :class:`~pyTooling.Tracing.Trace`.
		:raises TypeError:    If parameter 'now' is not of type :class:`~datetime.datetime`.
		:raises TracingError: If the trace has no begin time.
		"""
		if not isinstance(trace, Trace):
			ex = TypeError("Parameter 'trace' is not of type 'Trace'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(trace)}'.")
			raise ex
		elif (begin := trace.StartTime) is None:
			ex = TracingError(f"Trace '{trace.Name}' has no begin time, so it can't be laid out.")
			ex.add_note("Lay out a trace after it was entered, or construct it with recorded times.")
			raise ex

		if now is None:
			now = datetime.now(begin.tzinfo)
		elif not isinstance(now, datetime):
			ex = TypeError("Parameter 'now' is not of type 'datetime'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(now)}'.")
			raise ex

		super().__init__(trace.Name, begin)

		self._trace =      trace
		self._now =        now
		self._spanFilter = spanFilter
		self._categorize = categorize
		self._categories = {}
		self._statistics = {}
		self._duration =   0.0

		self._AddRow(trace, 0, None)
		self._AddSubSpans(trace, 1)
		self._CollectStatistics(trace)

	def _Offset(self, time: datetime) -> float:
		"""
		Convert a time into seconds after the trace began.

		:param time: The time.
		:returns:    Seconds after the trace began.
		"""
		return (time - self._trace.StartTime).total_seconds()

	def _AddBar(self, span: Span, queued: bool, row: GanttRow) -> None:
		"""
		Append the bar of a timespan to a row, unless the timespan has no begin time.

		:param span:   The timespan.
		:param queued: The timespan is the time a job waited for a runner.
		:param row:    The row the bar is appended to.
		"""
		if (begin := span.StartTime) is None:
			return

		running = span.StopTime is None
		end = self._now if running else span.StopTime

		bar = GanttBar(begin, max(end, begin), queued, running, parent=row)
		self._duration = max(self._duration, bar.EndSinceOriginInSeconds)

	def _AddRow(self, span: Span, depth: int, queued: Nullable[Span]) -> None:
		"""
		Add a row for a timespan, with the bar of its waiting timespan in front, if given.

		:param span:   The timespan.
		:param depth:  Nesting depth of the timespan.
		:param queued: The timespan the job waited for a runner in, or ``None``.
		"""
		category = self._categorize(span)
		if category != "":
			self._categories[category] = None

		row = GanttRow(span, depth, category, parent=self)
		for barSpan, isQueued in ((queued, True), (span, span.get(CI.Span.Kind) == SpanKind.Queued)):
			if barSpan is not None:
				self._AddBar(barSpan, isQueued, row)

	def _AddSubSpans(self, parent: Span, depth: int) -> None:
		"""
		Add rows for the shown sub-spans of a timespan, and recursively for theirs.

		:param parent: The timespan.
		:param depth:  Nesting depth of the sub-spans.
		"""
		pending: Nullable[Span] = None
		for span in parent.IterateSubSpans():
			if self._spanFilter is not None and not self._spanFilter(span):
				continue

			kind = span.get(CI.Span.Kind)
			if kind == SpanKind.Queued:
				if pending is not None:
					self._AddRow(pending, depth, None)
				pending = span
				continue

			queued = None
			if pending is not None:
				taskName = span.get(OTLP.CICD.Pipeline.Task.Name)
				if kind == SpanKind.Job and taskName is not None and taskName == pending.get(OTLP.CICD.Pipeline.Task.Name):
					queued = pending
				else:
					self._AddRow(pending, depth, None)
				pending = None

			self._AddRow(span, depth, queued)
			self._AddSubSpans(span, depth + 1)

		if pending is not None:
			self._AddRow(pending, depth, None)

	def _CollectStatistics(self, parent: Span) -> None:
		"""
		Add the waiting and running times of the jobs below a timespan to the statistics of their categories.

		:param parent: The timespan.
		"""
		queued: dict[str, Span] = {}
		for span in parent.IterateSubSpans():
			kind =   span.get(CI.Span.Kind)
			result = span.get(OTLP.CICD.Pipeline.Task.Run.Result)
			if kind == SpanKind.Queued and (taskName := span.get(OTLP.CICD.Pipeline.Task.Name)) is not None:
				queued[taskName] = span
			elif kind == SpanKind.Job and result != Result.Skip and span.StartTime is not None:
				if (category := self._categorize(span)) != "":
					waiting = queued.get(span.get(OTLP.CICD.Pipeline.Task.Name), None)
					waitTime = 0.0
					if waiting is not None and waiting.StartTime is not None:
						waitTime = self._Offset(span.StartTime) - self._Offset(waiting.StartTime)
					runTime = self._Offset(self._now if span.StopTime is None else span.StopTime) - self._Offset(span.StartTime)

					if category not in self._statistics:
						self._statistics[category] = CategoryStatistics(category)
						self._categories[category] = None
					self._statistics[category]._AddJob(max(waitTime, 0.0), max(runTime, 0.0))

			self._CollectStatistics(span)

	@readonly
	def Trace(self) -> Trace:
		"""
		Read-only property to access the trace laid out (:attr:`_trace`).

		:returns: The trace.
		"""
		return self._trace

	@readonly
	def Now(self) -> datetime:
		"""
		Read-only property to access the time a running timespan's bar ends at (:attr:`_now`).

		:returns: The current time of the layout.
		"""
		return self._now

	@readonly
	def EndTime(self) -> datetime:
		"""
		Read-only property to return the time the trace ended, or the layout's current time while it is running.

		:returns: The end time, with the trace's time zone.
		"""
		return self._now if self._trace.StopTime is None else self._trace.StopTime

	@readonly
	def IsRunning(self) -> bool:
		"""
		Read-only property to return whether the trace is still running.

		:returns: ``True``, if the trace has no end time.
		"""
		return self._trace.StopTime is None

	@readonly
	def WallTime(self) -> float:
		"""
		Read-only property to return the time from the trace's begin to its end.

		:returns: Seconds.
		"""
		return self._Offset(self.EndTime)

	@readonly
	def RunnerTime(self) -> float:
		"""
		Read-only property to return the time all counted jobs ran, added up - the time runners were occupied.

		:returns: Seconds.
		"""
		return sum(statistics.TotalRunTime for statistics in self._statistics.values())

	@readonly
	def JobCount(self) -> int:
		"""
		Read-only property to return the number of counted jobs.

		:returns: Number of jobs, which weren't skipped and have a category.
		"""
		return sum(statistics.JobCount for statistics in self._statistics.values())

	@readonly
	def Duration(self) -> Duration:
		"""
		Read-only property to return the end of the last bar (:attr:`_duration`) as a time after the trace began.

		:returns: The end after the trace began.
		"""
		return Duration(seconds=self._duration)

	@readonly
	def DurationInSeconds(self) -> float:
		"""
		Read-only property to access the end of the last bar (:attr:`_duration`).

		:returns: The end in seconds after the trace began.
		"""
		return self._duration

	def IterateStatistics(self) -> Iterator[CategoryStatistics]:
		"""
		Returns an iterator to iterate the statistics of all categories with counted jobs, in the order of
		:attr:`Categories`.

		:returns: Iterator to iterate the statistics.
		"""
		return (self._statistics[category] for category in self._categories if category in self._statistics)

	@readonly
	def Categories(self) -> tuple[str, ...]:
		"""
		Read-only property to return the categories of all rows and statistics (:attr:`_categories`).

		:returns: A tuple containing the categories in the order they first appear, without the empty string.
		"""
		return tuple(self._categories)


@export
@abstractclass
class Renderer(Generic[_FigureType], metaclass=ExtendedType, slots=True):
	"""
	Abstract base-class of a renderer drawing a :class:`GanttLayout`.

	It holds what no drawing library decides: which layout is drawn, the chart's title, the color of every category,
	and the texts of the legend. A derived class draws what these describe and names the file formats it writes in
	:attr:`FORMATS` - :class:`~pyTooling.Tracing.Render.Matplotlib.MatplotlibRenderer` does so with matplotlib - so a
	second backend renders the same chart without repeating any of it.
	"""
	FORMATS: ClassVar[tuple[str, ...]]  #: The file formats this renderer writes, by file suffix.

	PALETTE: ClassVar[tuple[str, ...]] = (
		"#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#bcbd22", "#17becf"
	)                                     #: Colors of the categories, in the order the categories appear.
	NEUTRAL: ClassVar[str] = "#7f7f7f"    #: Color of a bar without a category.
	LINE:    ClassVar[str] = "#404040"    #: Color of the line spanning the pipeline or a called workflow.
	QUEUED:  ClassVar[str] = "#d3d3d3"    #: Color of a bar showing the time a job waited for a runner.

	_INDENTATION: ClassVar[str] = "\u00a0" * 4  #: Text in front of a row's label for each level of its depth.

	_layout: GanttLayout     #: The layout drawn by this renderer.
	_title:  str             #: The chart's title.
	_colors: dict[str, str]  #: The color of every category of the layout.

	def __init__(self, layout: GanttLayout, *, title: Nullable[str] = None) -> None:
		"""
		Initializes a renderer for a layout.

		:param layout:     The layout to draw.
		:param title:      Optional, the chart's title. Default: the trace's name and wall time.
		:raises TypeError: If parameter 'layout' is not of type :class:`GanttLayout`.
		:raises TypeError: If parameter 'title' is not of type :class:`str`.
		"""
		if not isinstance(layout, GanttLayout):
			ex = TypeError("Parameter 'layout' is not of type 'GanttLayout'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(layout)}'.")
			raise ex

		if title is None:
			title = f"{layout.Title} ({self.FormatSeconds(layout.WallTime)})"
		elif not isinstance(title, str):
			ex = TypeError("Parameter 'title' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(title)}'.")
			raise ex

		self._layout = layout
		self._title =  title
		self._colors = {
			category: self.PALETTE[position % len(self.PALETTE)]
			for position, category in enumerate(layout.Categories)
		}

	@readonly
	def Layout(self) -> GanttLayout:
		"""
		Read-only property to access the layout drawn by this renderer (:attr:`_layout`).

		:returns: The layout.
		"""
		return self._layout

	@readonly
	def Title(self) -> str:
		"""
		Read-only property to access the chart's title (:attr:`_title`).

		:returns: The title.
		"""
		return self._title

	@readonly
	def CategoryWidth(self) -> int:
		"""
		Read-only property to return the width of the legend's category column.

		:returns: Width in characters, at least as wide as the legend's own entries.
		"""
		return max([len(category) for category in self._layout.Categories] + [len(LINE_LEGEND_LABEL)])

	def Color(self, category: str) -> str:
		"""
		Return the color a category's bars are drawn in.

		:param category: The category, or the empty string for a timespan without one.
		:returns:        The color as a hex triplet, :attr:`NEUTRAL` for a category the layout doesn't know.
		"""
		return self._colors.get(category, self.NEUTRAL)

	@staticmethod
	def FormatSeconds(seconds: float) -> str:
		"""
		Format seconds as minutes and seconds, or as hours, minutes and seconds from one hour on.

		:param seconds: The seconds.
		:returns:       The time as ``m:ss`` or ``h:mm:ss``.
		"""
		minutes, rest = divmod(int(round(seconds)), 60)
		if minutes < 60:
			return f"{minutes}:{rest:02d}"

		hours, minutes = divmod(minutes, 60)
		return f"{hours}:{minutes:02d}:{rest:02d}"

	@staticmethod
	def FormatTime(time: datetime) -> str:
		"""
		Format an absolute time with its time zone.

		:param time: The time.
		:returns:    The time as ``YYYY-MM-DD hh:mm:ss <zone>``.
		"""
		return f"{time:%Y-%m-%d %H:%M:%S} {time.tzname() or 'local time'}"

	def LegendTitle(self) -> str:
		"""
		Compose the legend's title: the trace's times and totals, and the header of the statistics' columns.

		:returns: The title's lines.
		"""
		layout = self._layout
		lines = [
			f"started     {self.FormatTime(layout.Origin)}",
			f"{'running at' if layout.IsRunning else 'finished':<11} {self.FormatTime(layout.EndTime)}",
			f"wall time   {self.FormatSeconds(layout.WallTime)}   runner time {self.FormatSeconds(layout.RunnerTime)}"
			f"   {layout.JobCount} jobs",
		]
		if layout.JobCount > 0:
			lines.append("")
			lines.append(f"{'':<{self.CategoryWidth}}  jobs    wait min /  avg /  max       run min /  avg /  max")

		return "\n".join(lines)

	def LegendLabel(self, category: str) -> str:
		"""
		Compose the legend's label of a category: the category and the statistics of its jobs.

		:param category: The category.
		:returns:        The label.
		"""
		categoryWidth = self.CategoryWidth
		label = f"{category:<{categoryWidth}}"
		for entry in self._layout.IterateStatistics():
			if entry.Category != category:
				continue

			label += (
				f"  {entry.JobCount:>4}   "
				f"{self.FormatSeconds(entry.MinimumWaitTime):>9} /{self.FormatSeconds(entry.AverageWaitTime):>5} /"
				f"{self.FormatSeconds(entry.MaximumWaitTime):>5}   "
				f"{self.FormatSeconds(entry.MinimumRunTime):>11} /{self.FormatSeconds(entry.AverageRunTime):>5} /"
				f"{self.FormatSeconds(entry.MaximumRunTime):>5}"
			)

		return label

	@abstractmethod
	def Render(self) -> _FigureType:
		"""
		Draw the layout as a Gantt chart.

		:returns: The chart, as the backend represents a drawing.
		"""

	def Write(self, file: Path) -> None:
		"""
		Draw the layout as a Gantt chart, and write the chart to a file.

		The file format is chosen by the file's suffix, one of :attr:`FORMATS`. Missing parent directories are created.

		:param file:          Path of the file to write.
		:raises TypeError:    If parameter 'file' is not of type :class:`~pathlib.Path`.
		:raises ValueError:   If the file's suffix isn't one of :attr:`FORMATS`.
		:raises TracingError: If the parent directories couldn't be created.
		:raises TracingError: If the file couldn't be written.
		"""
		if not isinstance(file, Path):
			ex = TypeError("Parameter 'file' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(file)}'.")
			raise ex
		elif (fileFormat := file.suffix.lower().lstrip(".")) not in self.FORMATS:
			ex = ValueError(f"File '{file}' has an unsupported format.")
			ex.add_note(f"Supported file suffixes: {', '.join(f'.{suffix}' for suffix in self.FORMATS)}")
			raise ex

		figure = self.Render()

		try:
			file.parent.mkdir(parents=True, exist_ok=True)
		except OSError as ex:
			raise TracingError(f"Directory '{file.parent}' couldn't be created.") from ex

		try:
			self._Write(figure, file, fileFormat)
		except OSError as ex:
			raise TracingError(f"File '{file}' couldn't be written.") from ex

	@abstractmethod
	def _Write(self, figure: _FigureType, file: Path, fileFormat: str) -> None:
		"""
		Write a drawn chart to a file.

		:param figure:     The chart, as :meth:`Render` returned it.
		:param file:       Path of the file to write, whose parent directories exist.
		:param fileFormat: The file format, one of :attr:`FORMATS`.
		:raises OSError:   If the file couldn't be written.
		"""
