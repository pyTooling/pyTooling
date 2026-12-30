# ==================================================================================================================== #
#             _____           _ _                                                                                      #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _                                                                          #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` |                                                                         #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |                                                                         #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, |                                                                         #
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
Drawings of paths and identifiers for this documentation: a string cut into its parts, and paths with a parent relation.

A drawing imports a function:

.. code-block:: ReST

   .. pytooling:canvas::

      from PathDrawings import drawParts

      drawParts(canvas, (("mailto", "Scheme"), (":", None), ("user@example.org", "SchemeSpecificPart")))
"""
from typing                        import Iterable, Optional as Nullable

from pyTooling.Cartesian2D         import Point2D
from pyTooling.Cartesian2D.Drawing import ArrowMarker, Fill, Font, LineSegment2D, Polyline, Rectangle, RGBAColor, \
                                          Text, TextAlignment
from pyTooling.Cartesian2D.Groups  import Canvas2D

from DrawingStyles                 import ACCENT_FILL, AREA, INK, LINE, SMALL_FONT, TEXT_FONT


__all__ = ["CODE_FONT", "CODE_BOLD_FONT", "DELIMITER_FILL"]

CODE_FONT = Font("monospace", 10)
"""Font of the parts of a string."""

CODE_BOLD_FONT = Font("monospace", 11, bold=True)
"""Font of the delimiters."""

DELIMITER_FILL = Fill(RGBAColor(0, 114, 178))
"""Blue, for the delimiter between two elements."""


def drawBox(
	canvas: Canvas2D,
	left:   float,
	right:  float,
	bottom: float,
	top:    float,
	fill:   Nullable[Fill] = None
) -> None:
	"""
	Draw a box.

	:param canvas: The canvas.
	:param left:   Left edge.
	:param right:  Right edge.
	:param bottom: Lower edge.
	:param top:    Upper edge.
	:param fill:   Optional, color of the box' area. Default: ``None``, no area.
	"""
	Rectangle(
		Point2D(left, bottom), Point2D(right, bottom), Point2D(right, top), Point2D(left, top),
		stroke=LINE, fill=fill, parent=canvas
	)


def drawText(canvas: Canvas2D, x: float, y: float, text: str, font: Font = SMALL_FONT, fill: Fill = INK) -> None:
	"""
	Draw a centered text.

	:param canvas: The canvas.
	:param x:      Center of the text.
	:param y:      Baseline of the text.
	:param text:   The text.
	:param font:   Optional, font of the text. Default: the font of annotations.
	:param fill:   Optional, color of the text. Default: the text color of the page.
	"""
	Text(Point2D(x, y), text, alignment=TextAlignment.Center, font=font, fill=fill, parent=canvas)


def drawParts(
	canvas: Canvas2D,
	parts:  Iterable[tuple[str, Nullable[str]]],
	groups: Iterable[tuple[int, int, str]] = ()
) -> None:
	"""
	Draw a string cut into its parts: a box for each part with its name below, and the delimiters between them.

	:param canvas: The canvas.
	:param parts:  The parts in their order, each a 2-tuple of the text and its name; ``None`` instead of a name for a
	               delimiter.
	:param groups: Optional, brackets above several parts, each a 3-tuple of the index of the first and of the last part,
	               and the name. Default: no brackets.
	"""
	edges = []
	left =  0.0
	named = False
	for text, name in parts:
		if named and name is not None:
			left += 3

		width = 6 * len(text)
		if name is None:
			drawText(canvas, left + width / 2 + 2, 5, text, CODE_BOLD_FONT, ACCENT_FILL)
			width += 4
		else:
			width = max(width + 10, 5.4 * len(name) + 4)
			drawBox(canvas, left, left + width, -1, 17, AREA)
			drawText(canvas, left + width / 2, 5, text, CODE_FONT)
			drawText(canvas, left + width / 2, -13, name)

		edges.append((left, left + width))
		left += width
		named = name is not None

	for first, last, name in groups:
		start = edges[first][0]
		end =   edges[last][1]
		Polyline((Point2D(start, 21), Point2D(start, 26), Point2D(end, 26), Point2D(end, 21)), stroke=LINE, parent=canvas)
		drawText(canvas, (start + end) / 2, 30, name)


def drawPaths(canvas: Canvas2D, paths: Iterable[tuple[str, str, str, str, tuple[str, ...]]]) -> None:
	"""
	Draw one path per row, and an arrow from each element to its parent.

	The same parts of all paths are in the same column.

	:param canvas: The canvas.
	:param paths:  The paths from top to bottom, each a 5-tuple of its kind, its root, its root delimiter, its element
	               delimiter, and the names of its elements.
	"""
	paths =    tuple(paths)
	count =    max(len(names) for *_, names in paths)
	rootLeft = 112
	first =    rootLeft + 110
	column =   82
	for index, (kind, root, rootDelimiter, elementDelimiter, names) in enumerate(paths):
		y = -46 * index
		Text(Point2D(0, y + 5), kind, font=TEXT_FONT, fill=INK, parent=canvas)
		drawBox(canvas, rootLeft, rootLeft + 88, y - 2, y + 18)
		drawText(canvas, rootLeft + 44, y + 5, root, TEXT_FONT)
		drawText(canvas, first - 11, y + 4, rootDelimiter, CODE_BOLD_FONT, ACCENT_FILL)

		parent = rootLeft + 44
		for position, name in enumerate(names):
			left = first + position * column
			if position > 0:
				drawText(canvas, left - 11, y + 4, elementDelimiter, CODE_BOLD_FONT, DELIMITER_FILL)

			drawBox(canvas, left, left + 60, y - 2, y + 18, AREA)
			drawText(canvas, left + 30, y + 5, name, CODE_FONT)
			Polyline(
				(Point2D(left + 24, y - 2), Point2D(left + 24, y - 13), Point2D(parent, y - 13), Point2D(parent, y - 2)),
				stroke=LINE, endMarker=ArrowMarker(5, 5), parent=canvas
			)
			parent = left + 36

	drawText(canvas, rootLeft + 44, 26, "root")
	for position in range(count):
		drawText(canvas, first + position * column + 30, 26, "element")

	drawText(canvas, first - 11, 48, "ROOT_DELIMITER", fill=ACCENT_FILL)
	LineSegment2D(Point2D(first - 11, 44), Point2D(first - 11, 18), stroke=LINE, parent=canvas)
	if count > 1:
		middle = first + column * count / 2 - 11
		drawText(canvas, middle, 48, "ELEMENT_DELIMITER", fill=DELIMITER_FILL)
		for position in range(1, count):
			x = first + position * column - 11
			LineSegment2D(Point2D(middle, 44), Point2D(x, 18), stroke=LINE, parent=canvas)
