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
Render a software execution trace as a Gantt chart with :term:`matplotlib`.

.. code-block:: python

   from pathlib import Path
   from pyTooling.Tracing.Render import GanttLayout, ciSpanFilter
   from pyTooling.Tracing.Render.Matplotlib import MatplotlibRenderer

   layout = GanttLayout(trace, spanFilter=ciSpanFilter())
   MatplotlibRenderer(layout).Write(Path("report/Pipeline.svg"))

Every bar or line of a timespan in an SVG file is a group with the identifier ``span-<SpanID>``, a waiting bar
``span-<SpanID>-queued``, the end marks of a line ``span-<SpanID>-ends`` and a row's label ``label-<SpanID>``, so a
script can find the elements of a timespan.

.. hint::

   See :ref:`high-level help <TRACING/Render>` for explanations and usage examples.
"""
from io                                import StringIO
from json                              import dumps as json_dumps
from math                              import ceil, floor
from pathlib                           import Path
from typing                            import ClassVar, Iterable, Optional as Nullable, Union

from pyTooling.Decorators              import export, readonly
from pyTooling.Common                  import getFullyQualifiedName, readResourceFile
from pyTooling.Exceptions              import MissingDependencyError
from pyTooling.Resources               import Tracing as TracingResources
from pyTooling.Tracing.CI              import SpanKind
from pyTooling.Tracing.Render          import GanttLayout, GanttRow, LINE_LEGEND_LABEL, QUEUED_LEGEND_LABEL, Renderer

try:
	from matplotlib                      import rc_context
	from matplotlib.artist               import Artist
	from matplotlib.axes                 import Axes
	from matplotlib.backends.backend_agg import RendererAgg
	from matplotlib.figure               import Figure
	from matplotlib.font_manager         import FontProperties, findfont, fontManager
	from matplotlib.ft2font              import FT2Font
	from matplotlib.legend               import Legend
	from matplotlib.lines                import Line2D
	from matplotlib.patches              import Patch
	from matplotlib.text                 import Text
	from matplotlib.ticker               import FuncFormatter, Locator
except ImportError as ex:  # pragma: no cover
	raise MissingDependencyError(dependency="matplotlib", extra="diagram") from ex


__all__ = ["FONT_FAMILIES", "MONOSPACE_FONT_FAMILY", "COLLAPSE_SCRIPT", "COLLAPSE_STYLESHEET"]

FONT_FAMILIES = ("DejaVu Sans", "Noto Emoji", "Symbola")
"""The font families tried in order for a character - a later emoji font supplies the emoji of job names."""

MONOSPACE_FONT_FAMILY = "DejaVu Sans Mono"
"""The font family of the legend, whose statistics are aligned in columns. matplotlib ships it."""

COLLAPSE_SCRIPT = "CollapsibleGantt.js"
"""Name of the script of a collapsible SVG file, in :mod:`pyTooling.Resources.Tracing`. ``/*DATA*/null`` is replaced by
the rows and the distance between two rows."""

COLLAPSE_STYLESHEET = "CollapsibleGantt.css"
"""Name of the stylesheet of a collapsible SVG file, in :mod:`pyTooling.Resources.Tracing`."""

_TICK_STEPS = (
	1, 2, 5, 10, 15, 30,
	60, 120, 300, 600, 900, 1800,
	3600, 7200, 14400, 21600, 43200
)
"""The distances between two ticks of the time axis, from a second to 12 hours, in seconds."""

_DAY = 86400
"""Seconds of a day."""

_MAXIMUM_TICK_INTERVALS = 12
"""The time axis has at most this number of intervals between ticks."""

_OUTSIDE_LEGEND_LOCATIONS = {
	"outside upper left":   "upper",
	"outside upper center": "upper",
	"outside upper right":  "upper",
	"outside lower left":   "lower",
	"outside lower center": "lower",
	"outside lower right":  "lower",
	"outside left upper":   "left",
	"outside center left":  "left",
	"outside left lower":   "left",
	"outside right upper":  "right",
	"outside center right": "right",
	"outside right lower":  "right"
}
"""The locations of a legend outside of the axes, as matplotlib names them, and the legend's side of the axes."""

_TITLE_PADDING = 0.05
"""Space above and below the title in inches."""

_VECTOR_DPI = 1200
"""A resolution in dots per inch, at which a text has the same size as in an SVG or PDF file."""


class _TimeLocator(Locator):
	"""
	Places the ticks of a time axis at multiples of a step, which is round in seconds, minutes, hours or days.

	The steps are 1, 2, 5, 10, 15 and 30 seconds or minutes, and 1, 2, 4, 6 and 12 hours. Days are counted by 1, 2, 5,
	10, 20 and so on. The step is the smallest one, which neither exceeds :data:`_MAXIMUM_TICK_INTERVALS` nor lets the
	labels of the ticks overlap.
	"""

	def __call__(self) -> list[float]:
		"""
		Return the positions of the ticks in the axis' current range.

		:returns: The positions in seconds.
		"""
		return self.tick_values(*self.axis.get_view_interval())

	def tick_values(self, vmin: float, vmax: float) -> list[float]:
		"""
		Return the positions of the ticks in a range.

		:param vmin: Begin of the range in seconds.
		:param vmax: End of the range in seconds.
		:returns:    The positions in seconds.
		"""
		begin = min(vmin, vmax)
		end =   max(vmin, vmax)

		# a unit of the tick space is 3 times the font size, a label as 'h:mm:ss' and its gap need two units
		maximum =  min(max(self.axis.get_tick_space() // 2, 1), _MAXIMUM_TICK_INTERVALS)
		shortest = (end - begin) / maximum
		for step in _TICK_STEPS:
			if step >= shortest:
				break
		else:
			days =  ceil(shortest / _DAY)
			scale = 10 ** (len(str(days)) - 1)
			step =  next(factor * scale for factor in (1, 2, 5, 10) if factor * scale >= days) * _DAY

		return [index * step for index in range(ceil(begin / step), floor(end / step) + 1)]


@export
class MatplotlibRenderer(Renderer[Figure]):
	"""
	Draws a :class:`~pyTooling.Tracing.Render.GanttLayout` with :term:`matplotlib`.

	Every row shows its timespan's name, indented by its depth. The pipeline and a called workflow are a line from
	their begin to their end; a job is a bar, colored by its row's category, a waiting bar light gray and a running
	bar hatched. A bar too short to see is widened to a visible minimum.

	The ticks of the time axis are round in seconds, minutes or hours. The legend is above the rows, and the figure is
	higher by the legend's height.

	matplotlib's object API is used throughout, so no global :mod:`~matplotlib.pyplot` state is touched and no
	display is needed.

	A **collapsible** SVG file carries a script: a click on the label, bar or line of a row with sub-rows hides the
	rows below it and moves the following rows up, and a second click shows them again. A marker in front of the label
	shows the state. The script runs when the file is opened in a browser, or embedded with ``<object>`` or inline -
	not when it is shown as an image, e.g. by ``<img>`` or in Markdown.
	"""
	FORMATS: ClassVar[tuple[str, ...]] = ("svg", "png", "pdf")  #: The file formats this renderer writes.

	_width:          float          #: Width of the figure in inches.
	_rowHeight:      float          #: Height of a row in inches.
	_fontSize:       float          #: Font size of labels in points.
	_legendLocation: str            #: The legend's location, as matplotlib's ``loc`` names it.
	_collapsible:    bool           #: Whether an SVG file carries the script collapsing and expanding rows.
	_collapsedKinds: frozenset[str] #: The CI span kinds of rows, which start collapsed in a collapsible SVG file.
	_dpi:            int            #: Resolution of a PNG file in dots per inch.
	_families:       list[str]      #: The installed font families of ``fontFamilies``, in their order.
	_fonts:          list[FT2Font]  #: The fonts of those families, to ask whether they can draw a character.

	def __init__(
		self,
		layout:         GanttLayout,
		*,
		title:          Nullable[str] = None,
		width:          float = 16.0,
		rowHeight:      float = 0.22,
		fontSize:       float = 7.0,
		fontFamilies:   Iterable[str] = FONT_FAMILIES,
		legendLocation: str = "outside upper right",
		collapsible:    bool = False,
		collapsedKinds: Iterable[str] = (SpanKind.Job,),
		dpi:            int = 150
	) -> None:
		"""
		Initializes a matplotlib renderer for a layout.

		:param layout:         The layout to draw.
		:param title:          Optional, the chart's title. Default: the trace's name and wall time.
		:param width:          Optional, width of the figure in inches. Default: ``16.0``.
		:param rowHeight:      Optional, height of a row in inches. Default: ``0.22``.
		:param fontSize:       Optional, font size of labels in points. Default: ``7.0``.
		:param fontFamilies:   Optional, font families tried in order for every character. Families that aren't
		                       installed are skipped. Default: :data:`FONT_FAMILIES`.
		:param legendLocation: Optional, the legend's location, as matplotlib's ``loc`` names it. A location starting with
		                       ``outside`` is beside the rows. Any other location is within the rows, so the legend can
		                       cover bars. Default: ``'outside upper right'``, which is above the rows.
		:param collapsible:    Optional, add the script collapsing and expanding rows to an SVG file. Default: ``False``.
		:param collapsedKinds: Optional, the CI span kinds of rows, which start collapsed in a collapsible SVG file.
		                       Default: jobs, so their steps are hidden until a job is expanded.
		:param dpi:            Optional, resolution of a PNG file in dots per inch. Default: ``150``.
		:raises TypeError:     If parameter 'layout' is not of type :class:`~pyTooling.Tracing.Render.GanttLayout`.
		:raises TypeError:     If parameter 'title' is not of type :class:`str`.
		:raises ValueError:    If parameter 'width' is None.
		:raises TypeError:     If parameter 'width' is not of type :class:`float` or :class:`int`.
		:raises ValueError:    If parameter 'width' isn't positive.
		:raises ValueError:    If parameter 'rowHeight' is None.
		:raises TypeError:     If parameter 'rowHeight' is not of type :class:`float` or :class:`int`.
		:raises ValueError:    If parameter 'rowHeight' isn't positive.
		:raises ValueError:    If parameter 'fontSize' is None.
		:raises TypeError:     If parameter 'fontSize' is not of type :class:`float` or :class:`int`.
		:raises ValueError:    If parameter 'fontSize' isn't positive.
		:raises ValueError:    If parameter 'fontFamilies' is None.
		:raises TypeError:     If parameter 'fontFamilies' is not an iterable of :class:`str`.
		:raises ValueError:    If parameter 'legendLocation' is None.
		:raises TypeError:     If parameter 'legendLocation' is not of type :class:`str`.
		:raises ValueError:    If parameter 'legendLocation' is not a location matplotlib knows.
		:raises ValueError:    If parameter 'collapsible' is None.
		:raises TypeError:     If parameter 'collapsible' is not of type :class:`bool`.
		:raises ValueError:    If parameter 'collapsedKinds' is None.
		:raises TypeError:     If parameter 'collapsedKinds' is not an iterable of :class:`str`.
		:raises ValueError:    If parameter 'dpi' is None.
		:raises TypeError:     If parameter 'dpi' is not of type :class:`int`.
		:raises ValueError:    If parameter 'dpi' isn't positive.
		"""
		super().__init__(layout, title=title)

		for name, size in (
			("width",     width),
			("rowHeight", rowHeight),
			("fontSize",  fontSize)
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

		if fontFamilies is None:
			raise ValueError("Parameter 'fontFamilies' is None.")
		elif isinstance(fontFamilies, str) or not isinstance(fontFamilies, Iterable):
			ex = TypeError("Parameter 'fontFamilies' is not an iterable of 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fontFamilies)}'.")
			raise ex

		families = tuple(fontFamilies)
		for family in families:
			if not isinstance(family, str):
				ex = TypeError("Parameter 'fontFamilies' is not an iterable of 'str'.")
				ex.add_note(f"Got an element of type '{getFullyQualifiedName(family)}'.")
				raise ex

		if legendLocation is None:
			raise ValueError("Parameter 'legendLocation' is None.")
		elif not isinstance(legendLocation, str):
			ex = TypeError("Parameter 'legendLocation' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(legendLocation)}'.")
			raise ex
		elif legendLocation not in Legend.codes and legendLocation not in _OUTSIDE_LEGEND_LOCATIONS:
			ex = ValueError("Parameter 'legendLocation' is not a location of a legend.")
			ex.add_note(f"Got value '{legendLocation}'.")
			ex.add_note(f"Locations within the rows: {', '.join(Legend.codes)}")
			ex.add_note(f"Locations beside the rows: {', '.join(_OUTSIDE_LEGEND_LOCATIONS)}")
			raise ex

		if collapsible is None:
			raise ValueError("Parameter 'collapsible' is None.")
		elif not isinstance(collapsible, bool):
			ex = TypeError("Parameter 'collapsible' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(collapsible)}'.")
			raise ex

		if collapsedKinds is None:
			raise ValueError("Parameter 'collapsedKinds' is None.")
		elif isinstance(collapsedKinds, str) or not isinstance(collapsedKinds, Iterable):
			ex = TypeError("Parameter 'collapsedKinds' is not an iterable of 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(collapsedKinds)}'.")
			raise ex

		kinds = frozenset(collapsedKinds)
		for kind in kinds:
			if not isinstance(kind, str):
				ex = TypeError("Parameter 'collapsedKinds' is not an iterable of 'str'.")
				ex.add_note(f"Got an element of type '{getFullyQualifiedName(kind)}'.")
				raise ex

		if dpi is None:
			raise ValueError("Parameter 'dpi' is None.")
		elif not isinstance(dpi, int):
			ex = TypeError("Parameter 'dpi' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(dpi)}'.")
			raise ex
		elif dpi <= 0:
			ex = ValueError("Parameter 'dpi' isn't positive.")
			ex.add_note(f"Got value '{dpi}'.")
			raise ex

		self._width =          width
		self._rowHeight =      rowHeight
		self._fontSize =       fontSize
		self._legendLocation = legendLocation
		self._collapsible =    collapsible
		self._collapsedKinds = kinds
		self._dpi =            dpi
		self._families, self._fonts = self._LoadFonts(families)

	@readonly
	def Width(self) -> float:
		"""
		Read-only property to access the width of the figure (:attr:`_width`).

		:returns: Width in inches.
		"""
		return self._width

	@readonly
	def RowHeight(self) -> float:
		"""
		Read-only property to access the height of a row (:attr:`_rowHeight`).

		:returns: Height in inches.
		"""
		return self._rowHeight

	@readonly
	def FontSize(self) -> float:
		"""
		Read-only property to access the font size of labels (:attr:`_fontSize`).

		:returns: Font size in points.
		"""
		return self._fontSize

	@readonly
	def Collapsible(self) -> bool:
		"""
		Read-only property to access whether an SVG file is collapsible (:attr:`_collapsible`).

		:returns: ``True``, if an SVG file carries the script collapsing and expanding rows.
		"""
		return self._collapsible

	@readonly
	def CollapsedKinds(self) -> frozenset[str]:
		"""
		Read-only property to access the CI span kinds of rows, which start collapsed (:attr:`_collapsedKinds`).

		:returns: The span kinds.
		"""
		return self._collapsedKinds

	@readonly
	def FontFamilies(self) -> tuple[str, ...]:
		"""
		Read-only property to return the font families that are installed (:attr:`_families`).

		:returns: A tuple containing the font families the chart is drawn with, in the order they are tried.
		"""
		return tuple(self._families)

	@staticmethod
	def _LoadFonts(fontFamilies: Iterable[str]) -> tuple[list[str], list[FT2Font]]:
		"""
		Load the fonts of the font families, which are installed.

		Installation is checked against matplotlib's font list first, because looking up a missing family logs a
		warning.

		:param fontFamilies: The font families.
		:returns:            A 2-tuple consisting of:

		                     * The names of the installed families, in the given order.
		                     * The font of each of these families.
		"""
		installed = {font.name for font in fontManager.ttflist}
		families: list[str] = []
		fonts: list[FT2Font] = []
		for family in fontFamilies:
			if family not in installed:
				continue

			try:
				fonts.append(FT2Font(findfont(FontProperties(family=family), fallback_to_default=False)))
				families.append(family)
			except (ValueError, OSError):
				pass

		return families, fonts

	def _Renderable(self, text: str) -> str:
		"""
		Remove the characters none of the loaded fonts has a glyph for, like emoji without an emoji font.

		matplotlib would draw an empty box for each of them and warn about every one.

		:param text: The text.
		:returns:    The text without characters that can't be drawn, and without the whitespace left behind.
		"""
		if len(self._fonts) == 0:
			return text

		characters = (
			character for character in text
			if character.isspace() or any(font.get_char_index(ord(character)) != 0 for font in self._fonts)
		)
		return " ".join("".join(characters).split())

	def Render(self) -> Figure:
		"""
		Draw the layout as a Gantt chart.

		The legend's title shows when the trace began and ended, its wall time, the runner time - the time all jobs
		ran, added up - and the number of jobs. Every category shows the number of its jobs, and their minimum,
		average and maximum waiting and running times.

		:returns: The chart as a matplotlib figure, which isn't registered with :mod:`matplotlib.pyplot`.
		"""
		layout = self._layout
		rows = list(layout.IterateRows())
		duration = max(layout.DurationInSeconds, 1.0)
		minimumWidth = duration / 1000
		rcParameters = {"font.size": self._fontSize}
		if len(self._families) > 0:
			rcParameters["font.family"] = self._families

		with rc_context(rcParameters):
			height = 1.6 + self._rowHeight * max(len(rows), 12)
			figure = Figure(figsize=(self._width, height), layout="constrained")
			axes =   figure.add_subplot()

			hasQueued = False
			hasLines = False
			for position, row in enumerate(rows):
				if (kind := row.Kind) == SpanKind.Pipeline or kind == SpanKind.Workflow:
					for bar in row.Bars:
						hasLines = True
						style = "dashed" if bar.IsRunning else "solid"
						begin = bar.BeginSinceOriginInSeconds
						end =   bar.EndSinceOriginInSeconds
						line = axes.hlines(position, begin, end, colors=self.LINE, linewidth=1.0, linestyles=style)
						ends = axes.vlines([begin, end], position - 0.3, position + 0.3, colors=self.LINE, linewidth=1.0)
						line.set_gid(f"span-{row.SpanID}")
						ends.set_gid(f"span-{row.SpanID}-ends")
					continue

				color = self.Color(row.Category)
				for bar in row.Bars:
					hasQueued |= bar.IsQueued
					collection = axes.broken_barh(
						[(bar.BeginSinceOriginInSeconds, max(bar.DurationInSeconds, minimumWidth))],
						(position - 0.4, 0.8),
						facecolors=self.QUEUED if bar.IsQueued else color,
						hatch="///" if bar.IsRunning else None,
						linewidth=0
					)
					collection.set_gid(f"span-{row.SpanID}-queued" if bar.IsQueued else f"span-{row.SpanID}")

			# the marker of a collapsible row is in front of the label, so it needs the space of one more depth
			outermost = 1 if self._collapsible else 0
			labels =    [f"{self._INDENTATION * (outermost + row.Depth)}{self._Renderable(row.Name)}" for row in rows]
			axes.set_yticks(range(len(rows)), labels=labels)
			if self._collapsible:
				axes.tick_params(axis="y", length=0)
			self._AlignRowLabels(axes, rows)
			axes.set_ylim(len(rows) - 0.5, -0.5)
			axes.set_xlim(0, duration)
			axes.xaxis.set_major_locator(_TimeLocator())
			axes.xaxis.set_major_formatter(FuncFormatter(lambda value, position: self.FormatSeconds(value)))
			axes.set_xlabel("time since the trace began")
			axes.grid(axis="x", linewidth=0.3, alpha=0.5)

			handles: list[Union[Patch, Line2D]] = [
				Patch(facecolor=self.Color(category), label=self.LegendLabel(category))
				for category in layout.Categories
			]
			if hasQueued:
				handles.append(Patch(facecolor=self.QUEUED, label=QUEUED_LEGEND_LABEL))

			if hasLines:
				handles.append(Line2D(
					[], [], color=self.LINE, linewidth=1.0, marker="|", markersize=6, label=LINE_LEGEND_LABEL
				))

			monospace = {"family": MONOSPACE_FONT_FAMILY, "size": self._fontSize}
			outside =   self._legendLocation in _OUTSIDE_LEGEND_LOCATIONS
			legend = (figure if outside else axes).legend(
				handles=handles,
				title=self.LegendTitle(),
				loc=self._legendLocation,
				prop=monospace,
				title_fontproperties=monospace,
				alignment="left",
				framealpha=0.95
			)
			title = figure.suptitle(self._Renderable(self._title), fontsize=self._fontSize + 2)
			if outside:
				self._PlaceLegendOutside(figure, legend, title)

		return figure

	def _Measure(self, figure: Figure, artists: Iterable[Artist]) -> tuple[float, float]:
		"""
		Measure the parts of a figure.

		A text has another size in a PNG file than in an SVG or PDF file, so the larger one is returned.

		:param figure:  The figure.
		:param artists: The parts of the figure to measure.
		:returns:       A 2-tuple consisting of:

		                * The width of the widest part in inches.
		                * The height of the highest part in inches.
		"""
		width =     0.0
		height =    0.0
		figureDPI = figure.dpi
		for dpi in (self._dpi, _VECTOR_DPI):
			figure.dpi = dpi
			renderer =   RendererAgg(1, 1, dpi)
			for artist in artists:
				box =    artist.get_window_extent(renderer)
				width =  max(width, box.width / dpi)
				height = max(height, box.height / dpi)
		figure.dpi = figureDPI

		return width, height

	def _AlignRowLabels(self, axes: Axes, rows: list[GanttRow]) -> None:
		"""
		Align the labels of the rows to the left, so their indentation is visible, and set their identifiers.

		matplotlib places a left-aligned label by the distance of its begin to the axis, so the distance is the width of the
		widest label.

		:param axes: The axes containing the rows.
		:param rows: The rows, in the order of the labels.
		"""
		labels =   axes.get_yticklabels()
		width, _ = self._Measure(axes.figure, labels)

		axes.tick_params(axis="y", pad=width * 72 + self._fontSize / 2)
		for label, row in zip(labels, rows):
			label.set_horizontalalignment("left")
			label.set_gid(f"label-{row.SpanID}")

	def _PlaceLegendOutside(self, figure: Figure, legend: Legend, title: Text) -> None:
		"""
		Place a legend beside the axes and below the title.

		For a legend above or below the axes, the figure gets higher, so the rows keep their height. matplotlib places a
		legend outside of the axes, too, but it lets the legend cover the title.

		:param figure: The figure.
		:param legend: The legend of the figure.
		:param title:  The title of the figure.
		"""
		width, height =             figure.get_size_inches()
		legendWidth, legendHeight = self._Measure(figure, (legend, ))
		_, titleHeight =            self._Measure(figure, (title, ))

		# matplotlib places a legend half a font size away from the edge, the same space is used on the axes' side
		legendWidth +=  self._fontSize / 72
		legendHeight += self._fontSize / 72
		titleHeight +=  2 * _TITLE_PADDING

		if (side := _OUTSIDE_LEGEND_LOCATIONS[self._legendLocation]) == "upper" or side == "lower":
			height += legendHeight
		else:
			height = max(height, titleHeight + legendHeight)

		figure.set_size_inches(width, height)
		legend.set_bbox_to_anchor((0, 0, 1, 1 - titleHeight / height), figure.transFigure)

		# the layout engine reserves the space for the title within this rectangle
		if side == "upper":
			box = (0, 0, 1, 1 - legendHeight / height)
		elif side == "lower":
			box = (0, legendHeight / height, 1, 1 - legendHeight / height)
		elif side == "left":
			box = (legendWidth / width, 0, 1 - legendWidth / width, 1)
		else:
			box = (0, 0, 1 - legendWidth / width, 1)

		figure.get_layout_engine().set(rect=box)

	def Write(self, file: Path) -> None:
		"""
		Draw the layout as a Gantt chart, and write the chart to a file.

		The file format is chosen by the file's suffix, one of :attr:`FORMATS`. Missing parent directories are created.

		:param file:          Path of the file to write.
		:raises TypeError:    If parameter 'file' is not of type :class:`~pathlib.Path`.
		:raises ValueError:   If the file's suffix isn't one of :attr:`FORMATS`.
		:raises ValueError:   If the renderer is collapsible, but the file isn't an SVG file.
		:raises TracingError: If the parent directories couldn't be created.
		:raises TracingError: If the file couldn't be written.
		"""
		if self._collapsible and isinstance(file, Path) and file.suffix.lower() in (".png", ".pdf"):
			ex = ValueError(f"File '{file}' can't be collapsible.")
			ex.add_note("Only an SVG file can carry the script collapsing rows.")
			raise ex

		super().Write(file)

	def _CollapsibleSVG(self, svg: str, figure: Figure) -> str:
		"""
		Add the script collapsing and expanding rows to the content of an SVG file.

		The script knows every row's identifier, its parent among the shown rows, and whether it starts collapsed. The
		distance between two rows is converted from matplotlib's display coordinates into the SVG file's coordinates,
		which have 72 units per inch.

		:param svg:    The content of the SVG file, as written by matplotlib.
		:param figure: The drawn chart, after it was written.
		:returns:      The content of the SVG file, with the style and script.
		"""
		axes = figure.get_axes()[0]
		pitch = abs(axes.transData.transform((0, 1))[1] - axes.transData.transform((0, 0))[1]) * 72 / figure.dpi

		rows = list(self._layout.IterateRows())
		shown = {row.SpanID for row in rows}
		data = {
			"pitch": round(pitch, 6),
			"rows": [
				{
					"id":        row.SpanID,
					"parent":    row.ParentSpanID if row.ParentSpanID in shown else None,
					"collapsed": row.Kind in self._collapsedKinds
				} for row in rows
			]
		}

		script = readResourceFile(TracingResources, COLLAPSE_SCRIPT).replace("/*DATA*/null", json_dumps(data))
		style = readResourceFile(TracingResources, COLLAPSE_STYLESHEET)
		addition = (
			f'<style type="text/css">{style}</style>\n'
			f'<script type="text/ecmascript"><![CDATA[{script}]]></script>\n'
		)
		position = svg.rindex("</svg>")
		return svg[:position] + addition + svg[position:]

	def _Write(self, figure: Figure, file: Path, fileFormat: str) -> None:
		"""
		Write a drawn chart to a file.

		:param figure:     The chart, as :meth:`Render` returned it.
		:param file:       Path of the file to write, whose parent directories exist.
		:param fileFormat: The file format, one of :attr:`FORMATS`.
		:raises OSError:   If the file couldn't be written.
		"""
		with rc_context({} if len(self._families) == 0 else {"font.family": self._families}):
			if not self._collapsible:
				figure.savefig(file, format=fileFormat, dpi=self._dpi)
			else:
				buffer = StringIO()
				figure.savefig(buffer, format="svg")
				file.write_text(self._CollapsibleSVG(buffer.getvalue(), figure), encoding="utf-8")
