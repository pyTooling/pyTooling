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
Render a software execution trace as a Gantt chart with :mod:`pyTooling.Cartesian2D`.

.. code-block:: python

   from pathlib import Path
   from pyTooling.Tracing.Render import GanttLayout, ciSpanFilter
   from pyTooling.Tracing.Render.Cartesian2D import Cartesian2DRenderer

   layout = GanttLayout(trace, spanFilter=ciSpanFilter())
   Cartesian2DRenderer(layout).Write(Path("report/Pipeline.svg"))

The chart is a drawing (:class:`~pyTooling.Cartesian2D.Groups.Canvas2D`), written as SVG image, TikZ picture, PNG or
PDF. SVG and TikZ need no third-party package, PNG and PDF need :term:`matplotlib`.

.. hint::

   See :ref:`high-level help <TRACING/Render/Cartesian2D>` for explanations and usage examples.
"""
from __future__                                 import annotations

from pathlib                                    import Path
from typing                                     import ClassVar, Iterable, Optional as Nullable

from pyTooling.Decorators                       import InheritDocString, export, readonly
from pyTooling.Common                           import getFullyQualifiedName
from pyTooling.Warning                          import WarningCollector
from pyTooling.Cartesian2D                      import Element2D, Point2D
from pyTooling.Cartesian2D.Groups               import Canvas2D, Group2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing              import BarMarker, CurrentColor, Fill, LineSegment2D, LineStyle, \
                                                       RGBAColor, Rectangle, Stroke, Text, TextAlignment, \
                                                       VerticalAnchor
from pyTooling.Cartesian2D.Components.Diagram   import Category, CategoryAxis, DiagramBox, Tick, TimeAxis
from pyTooling.Cartesian2D.Components.Structure import Compartment, ElementCell, Row, StructureBox, TextCell
from pyTooling.Cartesian2D.Components.Style     import DiagramStyle, StructureStyle, TextStyle
from pyTooling.Cartesian2D.Render               import UnsupportedCharacterWarning
from pyTooling.Cartesian2D.Render.SVG           import SVGRenderer
from pyTooling.Cartesian2D.Render.TikZ          import TikZRenderer
from pyTooling.Tracing.CI                       import SpanKind
from pyTooling.Tracing.Render                   import GanttBar, GanttLayout, GanttRow, LINE_LEGEND_LABEL, \
                                                       QUEUED_LEGEND_LABEL, Renderer


__all__ = ["RUNNING_LEGEND_LABEL"]

RUNNING_LEGEND_LABEL = "still running"
"""The legend's label of the bars of timespans, which are still running."""


@export
class Cartesian2DRenderer(Renderer[Canvas2D]):
	"""
	Draws a :class:`~pyTooling.Tracing.Render.GanttLayout` with :mod:`pyTooling.Cartesian2D`.

	The names of the timespans are indented by their depth, and the time axis is above the bars. The pipeline and a called
	workflow are a line from their begin to their end; a job is a bar in the color of its row's category, a step is a
	thinner bar, a waiting bar is gray, and a running bar is translucent with a dashed outline. The duration is written
	beside the bar, if there is room.

	Texts, axis and lines have the :class:`~pyTooling.Cartesian2D.Drawing.CurrentColor`, so an SVG image embedded in an
	HTML page fits a light and a dark page, and a TikZ picture has the color of the surrounding text.

	In an SVG image, a bar or line with its duration is a group with the identifier ``span-<SpanID>`` and a tooltip, a
	waiting bar ``span-<SpanID>-queued`` and a row's name ``label-<SpanID>``. The parts of the chart have the CSS classes
	of a :class:`~pyTooling.Cartesian2D.Components.Diagram.DiagramBox`.

	A control character in a name, like a terminal's escape sequence, isn't allowed in an SVG image. It's replaced by the
	character ``U+FFFD``, and an :class:`~pyTooling.Cartesian2D.Render.UnsupportedCharacterWarning` reports it.
	"""

	FORMATS: ClassVar[tuple[str, ...]] = ("svg", "tex", "tikz", "png", "pdf")  #: The file formats this renderer writes.

	_MARGIN:      ClassVar[float] =  4.0                                    #: Space around the chart in a file.
	_BAR_HEIGHT:  ClassVar[float] =  0.6                                    #: Height of a bar, relative to its row.
	_STEP_HEIGHT: ClassVar[float] =  0.36                                   #: Height of a step's bar, likewise.
	_TEXT_GAP:    ClassVar[float] =  3.0                                    #: Distance of a duration from bars and lines.
	_LINE:        ClassVar[Stroke] = Stroke(1.25, CurrentColor())           #: Line of a pipeline or called workflow.
	_WAITING:     ClassVar[Fill] =   Fill(RGBAColor(128, 128, 128, 0.4))    #: Color of a waiting bar.
	_REPLACEMENT: ClassVar[str] =    "\uFFFD"                               #: Character drawn for a control character.

	_width:     float         #: Width of the chart in points.
	_rowHeight: float         #: Height of a row in points.
	_hasLegend: bool          #: If ``True``, the legend is drawn below the chart.
	_style:     DiagramStyle  #: Fonts, colors, lines and distances of the chart.

	def __init__(
		self,
		layout:    GanttLayout,
		*,
		title:     Nullable[str] = None,
		width:     float = 720.0,
		rowHeight: float = 18.0,
		hasLegend: bool = True,
		style:     Nullable[DiagramStyle] = None
	) -> None:
		"""
		Initializes a renderer for a layout.

		:param layout:      The layout to draw.
		:param title:       Optional, the chart's title. Default: the trace's name and wall time.
		:param width:       Optional, width of the chart in points. The chart is wider, if the names of the timespans need
		                    more than half of it, or if the title or the legend is wider. Default: ``720.0``.
		:param rowHeight:   Optional, height of a row in points. Default: ``18.0``.
		:param hasLegend:   Optional, if ``True``, the legend is drawn below the chart. Default: ``True``.
		:param style:       Optional, fonts, colors, lines and distances of the chart. Default: ``None``, the default style.
		:raises TypeError:  If parameter 'layout' is not of type :class:`~pyTooling.Tracing.Render.GanttLayout`.
		:raises TypeError:  If parameter 'title' is not of type :class:`str`.
		:raises ValueError: If parameter 'width' is None.
		:raises TypeError:  If parameter 'width' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'width' isn't positive.
		:raises ValueError: If parameter 'rowHeight' is None.
		:raises TypeError:  If parameter 'rowHeight' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'rowHeight' isn't positive.
		:raises ValueError: If parameter 'hasLegend' is None.
		:raises TypeError:  If parameter 'hasLegend' is not of type :class:`bool`.
		:raises TypeError:  If parameter 'style' is not of type
		                    :class:`~pyTooling.Cartesian2D.Components.Style.DiagramStyle`.
		"""
		super().__init__(layout, title=title)

		for name, size in (
			("width",     width),
			("rowHeight", rowHeight)
		):
			if size is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(size, (float, int)):
				ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(size)}'.")
				raise ex
			elif size <= 0:
				ex = ValueError(f"Parameter '{name}' isn't positive.")
				ex.add_note(f"Got value '{size}'.")
				raise ex

		if hasLegend is None:
			raise ValueError("Parameter 'hasLegend' is None.")
		elif not isinstance(hasLegend, bool):
			ex = TypeError("Parameter 'hasLegend' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(hasLegend)}'.")
			raise ex

		if style is not None and not isinstance(style, DiagramStyle):
			ex = TypeError("Parameter 'style' is not of type 'DiagramStyle'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(style)}'.")
			raise ex

		self._width =     width
		self._rowHeight = rowHeight
		self._hasLegend = hasLegend
		self._style =     DiagramStyle() if style is None else style

	@readonly
	def Width(self) -> float:
		"""
		Read-only property to access the width of the chart (:attr:`_width`).

		:returns: Width in points.
		"""
		return self._width

	@readonly
	def RowHeight(self) -> float:
		"""
		Read-only property to access the height of a row (:attr:`_rowHeight`).

		:returns: Height in points.
		"""
		return self._rowHeight

	@readonly
	def HasLegend(self) -> bool:
		"""
		Read-only property to access, if the legend is drawn below the chart (:attr:`_hasLegend`).

		:returns: ``True``, if the chart has a legend.
		"""
		return self._hasLegend

	@readonly
	def Style(self) -> DiagramStyle:
		"""
		Read-only property to access the fonts, colors, lines and distances of the chart (:attr:`_style`).

		:returns: The style.
		"""
		return self._style

	def Render(self) -> Canvas2D:
		"""
		Draw the layout as a Gantt chart.

		:returns: A canvas holding the chart, with the y-axis pointing down.
		"""
		layout =    self._layout
		style =     self._style
		boldStyle = TextStyle(style._titleFont)
		rowAxis =   CategoryAxis(self._rowHeight)
		names =     {}
		for row in layout.IterateRows():
			names[row] = name = self._Printable(row.Name)
			Category(
				name, depth=row.Depth, categoryID=row.SpanID, identifier=f"label-{row.SpanID}",
				style=boldStyle if self._IsGroup(row) else None, parent=rowAxis
			)

		duration = layout.DurationInSeconds if layout.DurationInSeconds > 0 else 1.0
		overhang = Text(Point2D(0, 0), self.FormatSeconds(duration), font=style._smallFont).BoundingBox.Width / 2
		length =   max(self._width - rowAxis.ComputeThickness(style) - overhang, self._width / 2)
		timeAxis = TimeAxis(0, duration, length, title="time since the trace began")

		box = DiagramBox(
			(timeAxis, rowAxis), title=self._Printable(self._title) if self._title != "" else None,
			legend=self._CreateLegend() if self._hasLegend else None, style=style
		)
		ticks = tuple(tick for tick in timeAxis.ComputeTicks(style) if tick.IsPrimary)
		for row, name in names.items():
			self._DrawRow(row, name, rowAxis.Position(row.SpanID), timeAxis, ticks, box._plotArea)

		canvas = Canvas2D(YAxisDirection.Down)
		canvas.AddChild(box.Draw())
		return canvas

	@staticmethod
	def _IsGroup(row: GanttRow) -> bool:
		"""
		Check if a row shows the pipeline or a called workflow, which is drawn as a line.

		:param row: The row.
		:returns:   ``True``, if the row is drawn as a line.
		"""
		kind = row.Kind
		return kind == SpanKind.Pipeline or kind == SpanKind.Workflow

	def _Printable(self, text: str) -> str:
		"""
		Replace the control characters of a text, which aren't allowed in an SVG image, and report them.

		A line break is replaced by a space, as a row has one line.

		:param text: The text.
		:returns:    The text in one line.
		"""
		line = " ".join(text.splitlines()) if "\n" in text or "\r" in text else text
		if (match := Group2D._FORBIDDEN_CHARACTERS.search(line)) is None:
			return line

		WarningCollector.Raise(UnsupportedCharacterWarning(
			f"Character {match[0]!a} isn't allowed in an SVG image.", character=match[0], text=text
		), notes=(f"Got text {text!r}.", "The character U+FFFD is drawn at the place of each control character."))
		return Group2D._FORBIDDEN_CHARACTERS.sub(self._REPLACEMENT, line)

	def _FormatDuration(self, seconds: float) -> str:
		"""
		Format the duration of a bar: as :meth:`~pyTooling.Tracing.Render.Renderer.FormatSeconds`, or in milliseconds, if
		it's shorter than a second.

		:param seconds: The duration in seconds.
		:returns:       The duration.
		"""
		if seconds >= 1 or seconds == 0:
			return self.FormatSeconds(seconds)

		milliseconds = seconds * 1000
		return f"{milliseconds:.0f} ms" if milliseconds >= 10 else f"{milliseconds:.2g} ms"

	def _DrawRow(
		self,
		row:      GanttRow,
		name:     str,
		middle:   float,
		timeAxis: TimeAxis,
		ticks:    tuple[Tick, ...],
		plotArea: Group2D[float]
	) -> None:
		"""
		Draw the bars or the line of a row, and the duration of the row's timespan.

		:param row:      The row.
		:param name:     The row's printable name.
		:param middle:   Vertical middle of the row.
		:param timeAxis: The time axis.
		:param ticks:    The primary ticks of the time axis, whose grid lines are avoided by the duration.
		:param plotArea: The plot area of the diagram.
		"""
		rowLeft = None
		for bar in row.Bars:
			left =  timeAxis.Position(bar.BeginSinceOriginInSeconds)
			right = max(timeAxis.Position(bar.EndSinceOriginInSeconds), left + 1)
			if rowLeft is None:
				rowLeft = left

			group = Group2D(
				identifier=f"span-{row.SpanID}-queued" if bar.IsQueued else f"span-{row.SpanID}",
				tooltip=self._Tooltip(row, name, bar),
				parent=plotArea
			)
			if self._IsGroup(row):
				marker = BarMarker(self._rowHeight * 0.45)
				LineSegment2D(
					Point2D(left, middle), Point2D(right, middle),
					stroke=Stroke(self._LINE._width, self._LINE._color, LineStyle.Dashed) if bar.IsRunning else self._LINE,
					startMarker=marker, endMarker=None if bar.IsRunning else marker, parent=group
				)
			else:
				height = self._rowHeight * (self._STEP_HEIGHT if row.Kind == SpanKind.Step else self._BAR_HEIGHT)
				self._CreateBar(left, middle - height / 2, right, middle + height / 2, row, bar, group)

			if not bar.IsQueued:
				self._DrawDuration(self._FormatDuration(bar.DurationInSeconds), rowLeft, right, middle, timeAxis, ticks, group)

	def _CreateBar(
		self,
		left:   float,
		top:    float,
		right:  float,
		bottom: float,
		row:    GanttRow,
		bar:    GanttBar,
		parent: Group2D[float]
	) -> None:
		"""
		Draw a bar as a rectangle: gray for waiting, translucent with a dashed outline for running, else in the color of its
		row's category.

		:param left:   Left side.
		:param top:    Upper side.
		:param right:  Right side.
		:param bottom: Lower side.
		:param row:    The row.
		:param bar:    The bar.
		:param parent: The group the rectangle is added to.
		"""
		color =  RGBAColor.Parse(self.Color(row.Category))
		stroke = None
		if bar.IsQueued:
			fill = self._WAITING
		elif bar.IsRunning:
			fill =   Fill(RGBAColor(color.Red, color.Green, color.Blue, 0.35))
			stroke = Stroke(1, color, LineStyle.Dashed)
		else:
			fill = Fill(color)

		Rectangle(
			Point2D(left, top), Point2D(right, top), Point2D(right, bottom), Point2D(left, bottom),
			stroke=stroke, fill=fill, parent=parent
		)

	def _DrawDuration(
		self,
		content:  str,
		left:     float,
		right:    float,
		middle:   float,
		timeAxis: TimeAxis,
		ticks:    tuple[Tick, ...],
		parent:   Group2D[float]
	) -> None:
		"""
		Write a duration on the right of the bars, or on their left at the end of the axis, beside the grid lines.

		It isn't written, if there is no room on both sides. The tooltip of the bar shows it, too.

		:param content:  The duration.
		:param left:     Left side of the row's first bar.
		:param right:    Right side of the row's last bar.
		:param middle:   Vertical middle of the row.
		:param timeAxis: The time axis.
		:param ticks:    The primary ticks of the time axis, at which the grid lines are.
		:param parent:   The group the text is added to.
		"""
		gap =   self._TEXT_GAP
		style = self._style
		text =  Text(
			Point2D(0, middle), content, font=style._smallFont, fill=style._mutedFill, anchor=VerticalAnchor.Middle
		)
		width = text.BoundingBox.Width

		x = right + gap
		for tick in ticks:
			if x - gap < tick._position < x + width + gap:
				x = tick._position + gap

		if x + width > timeAxis._length:
			x = left - gap - width
			for tick in reversed(ticks):
				if x - gap < tick._position < x + width + gap:
					x = tick._position - gap - width

			if x < 0:
				return

		text._position._x = x
		parent.AddChild(text)

	def _Tooltip(self, row: GanttRow, name: str, bar: GanttBar) -> str:
		"""
		Compose the tooltip of a bar or line: the name, the category, the begin and end since the trace began, and the
		duration.

		:param row:  The row.
		:param name: The row's printable name.
		:param bar:  The bar.
		:returns:    The tooltip's lines.
		"""
		lines = [name]
		if bar.IsQueued:
			lines.append(QUEUED_LEGEND_LABEL)
		elif row.Category != "" and not self._IsGroup(row):
			lines.append(self._Printable(row.Category))

		end = RUNNING_LEGEND_LABEL if bar.IsRunning else self.FormatSeconds(bar.EndSinceOriginInSeconds)
		lines.append(f"{self.FormatSeconds(bar.BeginSinceOriginInSeconds)} - {end}")
		lines.append(f"duration {self._FormatDuration(bar.DurationInSeconds)}")

		return "\n".join(lines)

	def _CreateLegend(self) -> StructureBox:
		"""
		Create the legend: the times and totals of the trace, and a sample per category with the statistics of its jobs.

		:returns: The legend.
		"""
		layout = self._layout
		gray =   RGBAColor(128, 128, 128)
		totals = f"wall time {self.FormatSeconds(layout.WallTime)}"
		if layout.JobCount > 0:
			totals += f", runner time {self.FormatSeconds(layout.RunnerTime)}, {layout.JobCount} jobs"

		legend = StructureBox(
			"Legend",
			description=(
				f"started {self.FormatTime(layout.Origin)}\n"
				f"{'running at' if layout.IsRunning else 'finished'} {self.FormatTime(layout.EndTime)}\n{totals}"
			),
			style=StructureStyle(
				self._style._smallFont, outline=None, headerFill=None, separator=None, padding=self._style._padding
			)
		)
		samples = Compartment(parent=legend)

		def addRow(
			sample: Nullable[Element2D[float]],
			label:  str,
			values: Nullable[Iterable[str]] = None
		) -> None:
			"""
			Nested function adding a row to the legend.

			:param sample: Sample of a bar or line, or ``None``.
			:param label:  Label of the sample, or an empty string.
			:param values: Optional, further cells, aligned to the right. Default: ``None``, no cells.
			"""
			cells = [None if sample is None else ElementCell(sample), None if label == "" else TextCell(label)]
			if values is not None:
				for value in values:
					cells.append(TextCell(value, alignment=TextAlignment.Right))

			Row(cells, parent=samples)

		def createSample(fill: Fill, stroke: Nullable[Stroke] = None) -> Rectangle[float]:
			"""
			Nested function creating the sample of a bar.

			:param fill:   Color of the bar.
			:param stroke: Optional, outline of the bar. Default: ``None``, no outline.
			:returns:      The sample.
			"""
			return Rectangle(Point2D(0, 0), Point2D(14, 0), Point2D(14, 7), Point2D(0, 7), stroke=stroke, fill=fill)

		if layout.JobCount > 0:
			addRow(None, "", ("jobs", "waiting: min", "avg", "max", "running: min", "avg", "max"))

		statistics = {entry.Category: entry for entry in layout.IterateStatistics()}
		for category in layout.Categories:
			values = []
			if category in statistics:
				entry = statistics[category]
				values.append(str(entry.JobCount))
				for time in (
					entry.MinimumWaitTime, entry.AverageWaitTime, entry.MaximumWaitTime,
					entry.MinimumRunTime, entry.AverageRunTime, entry.MaximumRunTime
				):
					values.append(self.FormatSeconds(time))

			addRow(createSample(Fill(RGBAColor.Parse(self.Color(category)))), self._Printable(category), values)

		hasQueued =  False
		hasRunning = False
		hasLines =   False
		for row in layout.IterateRows():
			isGroup = self._IsGroup(row)
			for bar in row.Bars:
				hasLines |= isGroup
				hasQueued |= bar.IsQueued
				hasRunning |= bar.IsRunning and not isGroup

		if hasQueued:
			addRow(createSample(self._WAITING), QUEUED_LEGEND_LABEL)

		if hasRunning:
			stroke = Stroke(1, gray, LineStyle.Dashed)
			addRow(createSample(Fill(RGBAColor(gray.Red, gray.Green, gray.Blue, 0.15)), stroke), RUNNING_LEGEND_LABEL)

		if hasLines:
			marker = BarMarker(7)
			addRow(LineSegment2D(
				Point2D(0, 0), Point2D(14, 0), stroke=self._LINE, startMarker=marker, endMarker=marker
			), LINE_LEGEND_LABEL)

		return legend

	@InheritDocString(Renderer)
	def _Write(self, figure: Canvas2D, file: Path, fileFormat: str) -> None:
		if fileFormat == "svg":
			renderer = SVGRenderer(figure, margin=self._MARGIN, title=self._Printable(self._title))
		elif fileFormat == "tex" or fileFormat == "tikz":
			renderer = TikZRenderer(figure, margin=self._MARGIN)
		else:
			from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer

			renderer = MatplotlibRenderer(figure, margin=self._MARGIN)

		content = renderer._Encode(renderer.FORMATS(fileFormat))
		with file.open("wb") as stream:
			stream.write(content)
