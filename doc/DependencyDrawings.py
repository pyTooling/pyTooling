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
Drawings of the page about package dependencies: the layers of classes, and the steps resolving requirements.

A page draws one by directive ``pytooling:canvas``:

.. code-block:: ReST

   .. pytooling:canvas::

      from DependencyDrawings import drawLayers

      canvas = drawLayers()
"""
from typing                        import Optional as Nullable, Sequence

from pyTooling.Cartesian2D         import Point2D
from pyTooling.Cartesian2D.Drawing import ArrowMarker, Fill, Font, LineSegment2D, Polyline, RGBAColor, Rectangle, \
                                          Stroke, Text, TextAlignment, VerticalAnchor
from pyTooling.Cartesian2D.Groups  import Canvas2D, YAxisDirection

from DrawingStyles                 import DASHED_LINE, INK, LINE, TEXT_FONT


__all__ = ["drawLayers", "drawResolution"]

TITLE_FONT = Font("sans-serif", 11, bold=True)
"""Font of titles."""

NAME_FONT = Font("monospace", 10)
"""Font of names in the code."""

ARROW = ArrowMarker(7, 5)
"""Arrowhead at the end of a line."""

ORANGE = Fill(RGBAColor(230, 150, 30, 0.25))
"""Area of an input, or of a layer in another package."""

BLUE = Fill(RGBAColor(70, 130, 180, 0.35))
"""Area of a step, or of a layer."""

GREEN = Fill(RGBAColor(60, 160, 90, 0.25))
"""Area of a result."""

LINE_HEIGHT = 12
"""Distance of two lines of text."""

WIDTH = 740
"""Width of the drawings, which fits the width of a page."""


def drawBox(
	canvas: Canvas2D,
	left:   float,
	top:    float,
	width:  float,
	height: float,
	*,
	fill:   Nullable[Fill] = None,
	stroke: Stroke = LINE
) -> None:
	"""
	Draw a rectangle.

	:param canvas: Canvas to draw on.
	:param left:   Left side.
	:param top:    Upper side.
	:param width:  Width.
	:param height: Height.
	:param fill:   Optional, area. Default: ``None``, transparent.
	:param stroke: Optional, outline. Default: a solid line.
	"""
	Rectangle(
		Point2D(left, top), Point2D(left + width, top), Point2D(left + width, top + height), Point2D(left, top + height),
		stroke=stroke, fill=fill, parent=canvas
	)


def drawLines(
	canvas:    Canvas2D,
	x:         float,
	middle:    float,
	lines:     Sequence[tuple[str, Font]],
	alignment: TextAlignment
) -> None:
	"""
	Draw lines of text, whose block is centered vertically.

	:param canvas:    Canvas to draw on.
	:param x:         X-coordinate, at which the lines are aligned.
	:param middle:    Vertical middle of the block.
	:param lines:     Text and font of each line.
	:param alignment: Alignment of the lines.
	"""
	for index, (text, font) in enumerate(lines):
		Text(
			Point2D(x, middle + (index - (len(lines) - 1) / 2) * (LINE_HEIGHT + 2)),
			text,
			font=font, fill=INK, alignment=alignment, anchor=VerticalAnchor.Middle, parent=canvas
		)


def drawLayers() -> Canvas2D:
	"""
	Draw the layers from the dependency table down to the licenses: a box per layer with its module, its main classes and
	the other modules it uses.

	:returns: The canvas holding the drawing.
	"""
	layers = (
		(
			ORANGE, "Dependency table", "pyTooling.Sphinx",
			("DependencyTable, DependencyCollector, Entrypoint", ),
			("Stopwatch, Warning", ),
			"resolves requirements by"
		),
		(
			BLUE, "Resolver", "pyTooling.Dependency.Resolver",
			("Resolver, Resolution, ResolvedRequirement", ),
			("Timeout, Warning", ),
			"selects a release of"
		),
		(
			BLUE, "Python packages", "pyTooling.Dependency.Python",
			("PythonPackageIndex, Project, Release,", "RequirementsFile, PyProjectFile,", "LicenseOverrides"),
			("Configuration, Stopwatch,", "URI, Versioning, Warning"),
			"are derived from"
		),
		(
			BLUE, "Packages", "pyTooling.Dependency",
			("PackageDependencyGraph, PackageStorage,", "Package, PackageVersion"),
			("Graph, URI, Versioning,", "Warning"),
			"state their license by"
		),
		(
			BLUE, "License expressions", "pyTooling.Licensing",
			("LicenseExpression, AndOperator, OrOperator,", "SPDXLicense, LicenseReference, UnknownLicense"),
			(),
			"refer to"
		),
		(
			BLUE, "Licenses", "pyTooling.Licensing",
			("License, SPDX_INDEX,", "LICENSES_BY_CLASSIFIER"),
			(),
			None
		)
	)
	columns = (12, 218, 570)
	height =  54
	gap =     30

	canvas = Canvas2D(YAxisDirection.Down)
	for x, title in zip(columns, ("Layer and module", "Main classes and data", "Further modules used")):
		Text(Point2D(x, 10), title, font=TITLE_FONT, fill=INK, parent=canvas)

	y = 20
	for fill, title, module, classes, modules, relation in layers:
		middle = y + height / 2
		drawBox(canvas, 0, y, WIDTH, height, fill=fill)
		for x, lines in zip(columns, (
			((title, TITLE_FONT), (module, NAME_FONT)),
			[(text, NAME_FONT) for text in classes],
			[(text, NAME_FONT) for text in modules]
		)):
			drawLines(canvas, x, middle, lines, TextAlignment.Left)

		y += height
		if relation is not None:
			LineSegment2D(Point2D(100, y), Point2D(100, y + gap), stroke=LINE, endMarker=ARROW, parent=canvas)
			drawLines(canvas, 110, y + gap / 2, ((relation, TEXT_FONT), ), TextAlignment.Left)
			y += gap

	return canvas


def drawResolution() -> Canvas2D:
	"""
	Draw the steps of a resolver: what a step reads on its left, and the statuses a requirement can get on its right.

	:returns: The canvas holding the drawing.
	"""
	steps = (
		(
			("RequirementsFile", "PyProjectFile", "Requirement, ..."),
			"Take the requirements", "one per project", ()
		),
		(
			(),
			"Check the requirement", "marker, then cycle, then limit", ("MarkerNotApplying", "Cycle", "LimitReached")
		),
		(
			("GET <project>/json", ),
			"Look up the project", "its releases", ("UnknownProject", "IndexFailure", "TimeoutExpired")
		),
		(
			(),
			"Select a release", "the newest one matching", ("NoMatchingRelease", )
		),
		(
			("GET <project>/<version>/json", ),
			"Describe the release", "requirements, license, URLs", ("UndescribedRelease", "IndexFailure", "TimeoutExpired")
		),
		(
			(),
			"Connect the releases", "requiring and required one", ("Resolved", )
		),
		(
			(),
			"Collect its requirements", "and those of the named extras", ()
		)
	)
	inputLeft =   12
	inputWidth =  190
	stepLeft =    238
	stepWidth =   220
	resultLeft =  494
	resultWidth = 190
	loopX =       712
	stepHeight =  42
	padding =     7
	gap =         18
	center =      stepLeft + stepWidth / 2

	canvas =   Canvas2D(YAxisDirection.Down)
	previous = None
	frameTop = 0
	y =        0
	for index, (inputs, title, description, statuses) in enumerate(steps):
		if index == 1:
			frameTop = y
			Text(Point2D(inputLeft, y + 16), "Each level of the tree", font=TITLE_FONT, fill=INK, parent=canvas)
			y += 44

		height = max(stepHeight, max(len(inputs), len(statuses)) * (LINE_HEIGHT + 2) + 2 * padding)
		middle = y + height / 2
		top =    middle - stepHeight / 2

		drawBox(canvas, stepLeft, top, stepWidth, stepHeight, fill=BLUE)
		drawLines(canvas, center, middle, ((title, TITLE_FONT), (description, TEXT_FONT)), TextAlignment.Center)

		for left, width, texts, fill, start, end in (
			(inputLeft,  inputWidth,  inputs,   ORANGE, inputLeft + inputWidth, stepLeft),
			(resultLeft, resultWidth, statuses, GREEN,  stepLeft + stepWidth,   resultLeft)
		):
			if len(texts) > 0:
				boxHeight = len(texts) * (LINE_HEIGHT + 2) + 2 * padding
				drawBox(canvas, left, middle - boxHeight / 2, width, boxHeight, fill=fill)
				drawLines(canvas, left + width / 2, middle, [(text, NAME_FONT) for text in texts], TextAlignment.Center)
				LineSegment2D(Point2D(start, middle), Point2D(end, middle), stroke=LINE, endMarker=ARROW, parent=canvas)

		if previous is not None:
			LineSegment2D(Point2D(center, previous), Point2D(center, top), stroke=LINE, endMarker=ARROW, parent=canvas)

		if index == 1:
			firstTop = top

		previous = top + stepHeight
		y +=       height + gap

	entryX = center + 60
	turnY =  firstTop - 22
	Polyline(
		(
			Point2D(stepLeft + stepWidth, middle), Point2D(loopX, middle), Point2D(loopX, turnY), Point2D(entryX, turnY),
			Point2D(entryX, firstTop)
		),
		stroke=LINE, endMarker=ARROW, parent=canvas
	)
	Text(Point2D(entryX + 8, turnY - 5), "next level", font=TEXT_FONT, fill=INK, parent=canvas)
	drawBox(canvas, 0, frameTop, WIDTH, y - frameTop, stroke=DASHED_LINE)

	return canvas
