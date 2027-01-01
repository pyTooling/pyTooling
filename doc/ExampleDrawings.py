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
Drawings in this documentation, which aren't graphs: shapes, a body in three dimensions, data in memory, a table, and a
Gantt chart.

A page draws one by directive ``pytooling:canvas``:

.. code-block:: ReST

   .. pytooling:canvas::

      from ExampleDrawings import drawShapes

      canvas = drawShapes()
"""
from datetime                                   import datetime, timedelta, timezone
from math                                       import cos, pi, sin
from typing                                     import Mapping, Optional as Nullable

from pyTooling.Cartesian2D                      import ArcCorner, ChamferCorner, Offset2D, Point2D
from pyTooling.Cartesian2D.Components.Structure import Compartment, Row as StructureRow, RowSide, StructureBox, TextCell
from pyTooling.Cartesian2D.Components.Style     import StructureStyle
from pyTooling.Cartesian2D.Drawing              import ArrowMarker, Circle, CircleMarker, CorneredPolygon, \
                                                       CubicBezierSegment2D, CurrentColor, Fill, Font, LineSegment2D, \
                                                       LineStyle, Polygon, Polyline, RGBAColor, Rectangle, Stroke, \
                                                       Text, TextAlignment, Triangle, VerticalAnchor
from pyTooling.Cartesian2D.Groups               import Canvas2D, Group2D, YAxisDirection
from pyTooling.Cartesian3D                      import LineSegment3D, Point3D
from pyTooling.Table                            import Cell, Column, ColumnGroup, GroupKind, HorizontalAlignment, Row, \
                                                       RowGroup, Table
from pyTooling.Tracing                          import Span, Trace
from pyTooling.Tracing.CI                       import CI, OTLP, SpanKind
from pyTooling.Tracing.Render                   import GanttLayout
from pyTooling.Tracing.Render.Cartesian2D       import Cartesian2DRenderer

from DrawingStyles                               import DASHED_LINE, LINE


__all__ = ["drawShapes", "drawCuboid", "drawExampleLinkedList", "drawTable", "drawExampleTable"]

FONT = Font("monospace", 10)
"""Font of the texts, as in the graphs."""


def drawShapes() -> Canvas2D:
	"""
	Draw a rotated rectangle with a round and a cut corner, and a triangle with its incircle and an altitude.

	:returns: The canvas holding the drawing.
	"""
	canvas = Canvas2D(YAxisDirection.Up)

	group =   Group2D(Offset2D(24, 0), rotation=20, parent=canvas)
	corners = (Point2D(0, 0), Point2D(90, 0), Point2D(90, 56), Point2D(0, 56))
	CorneredPolygon(
		corners,
		{1: ChamferCorner(18), 3: ArcCorner(18)},
		stroke=LINE,
		fill=Fill(RGBAColor(170, 200, 255)),
		parent=group
	)

	triangle = Triangle(
		Point2D(140, 0),
		Point2D(260, 0),
		Point2D(175, 95),
		stroke=LINE,
		fill=Fill(RGBAColor(153, 238, 153)),
		parent=canvas
	)
	incircle = triangle.Incircle
	altitude = triangle.Altitude(triangle.Points[2])
	Circle(incircle.Center, incircle.Radius, stroke=DASHED_LINE, parent=canvas)
	Circle(incircle.Center, 1.5, fill=Fill(CurrentColor()), parent=canvas)
	LineSegment2D(altitude.Start, altitude.End, stroke=Stroke(1, CurrentColor(), LineStyle.Dotted), parent=canvas)

	CubicBezierSegment2D(
		Point2D(75, 95),
		Point2D(90, 125),
		Point2D(130, 125),
		Point2D(152, 62),
		stroke=LINE,
		endMarker=ArrowMarker(7, 5),
		parent=canvas
	)

	return canvas


def drawCuboid(width: float = 90, depth: float = 60, height: float = 50) -> Canvas2D:
	"""
	Draw a cuboid from points in three dimensions: its corners are projected isometrically, and drawn with 2D shapes.

	:param width:  Optional, size along the x-axis.
	:param depth:  Optional, size along the y-axis.
	:param height: Optional, size along the z-axis.
	:returns:      The canvas holding the drawing.
	"""
	canvas = Canvas2D(YAxisDirection.Up)

	def project(point: Point3D[float]) -> Point2D[float]:
		"""
		Nested function projecting a point: the x-axis points to the lower right, the y-axis to the upper right.

		:param point: Point in three dimensions.
		:returns:     The point on the canvas.
		"""
		return Point2D(
			(point.X + point.Y) * cos(pi / 6),
			(point.Y - point.X) * sin(pi / 6) + point.Z
		)

	def corner(x: int, y: int, z: int) -> Point3D[float]:
		"""
		Nested function creating a corner of the cuboid.

		:param x: ``0`` or ``1``.
		:param y: ``0`` or ``1``.
		:param z: ``0`` or ``1``.
		:returns: The corner.
		"""
		return Point3D(x * width, y * depth, z * height)

	for color, face in (
		(RGBAColor(205, 222, 255), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))),
		(RGBAColor(150, 184, 248), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))),
		(RGBAColor(110, 150, 230), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)))
	):
		Polygon([project(corner(*index)) for index in face], stroke=LINE, fill=Fill(color), parent=canvas)

	hidden = project(corner(0, 1, 0))
	for index in ((0, 0, 0), (1, 1, 0), (0, 1, 1)):
		LineSegment2D(hidden, project(corner(*index)), stroke=DASHED_LINE, parent=canvas)

	diagonal = LineSegment3D(corner(0, 0, 0), corner(1, 1, 1))
	red =      RGBAColor(200, 0, 0)
	LineSegment2D(project(diagonal.Start), project(diagonal.End), stroke=Stroke(1.5, red), parent=canvas)
	end = project(diagonal.End)
	Text(Point2D(end.X + 5, end.Y), f"d = {diagonal.Length:.1f}", font=FONT, fill=Fill(red), parent=canvas)

	for name, start, tip in (
		("x", corner(1, 0, 0), Point3D(width + 28, 0, 0)),
		("y", corner(1, 1, 0), Point3D(width, depth + 28, 0)),
		("z", corner(0, 0, 1), Point3D(0, 0, height + 28))
	):
		end = project(tip)
		LineSegment2D(project(start), end, stroke=LINE, endMarker=ArrowMarker(7, 5), parent=canvas)
		Text(Point2D(end.X + 4, end.Y + 2), name, font=FONT, fill=Fill(CurrentColor()), parent=canvas)

	return canvas


def drawExampleLinkedList(nodeCount: int = 4) -> Canvas2D:
	"""
	Draw the example linked list of this documentation: the list with pointers to the first and the last node, and the
	nodes with pointers to their neighbours.

	:param nodeCount: Optional, number of the nodes. Default: ``4``.
	:returns:         The canvas holding the drawing.
	"""
	canvas =    Canvas2D(YAxisDirection.Down)
	listStyle = StructureStyle(FONT, headerFill=Fill(RGBAColor(0, 114, 178, 0.5)))
	nodeStyle = StructureStyle(FONT)
	pointer =   {"stroke": LINE, "startMarker": CircleMarker(4), "endMarker": ArrowMarker(7, 5), "parent": canvas}

	def createBox(name: str, members: Mapping[str, str], style: StructureStyle) -> StructureBox:
		"""
		Nested function creating the box of an object, with a row per member.

		:param name:    Name of the object's class.
		:param members: Values of the members by their name, which is the row's ID, too.
		:param style:   Style of the box.
		:returns:       The box.
		"""
		return StructureBox(name, compartments=(Compartment(rows=[
			StructureRow((TextCell(member), TextCell(value, alignment=TextAlignment.Right)), rowID=member)
			for member, value in members.items()
		]), ), style=style)

	linkedList = createBox("LinkedList", {"firstNode": "Node", "lastNode": "Node", "count": str(nodeCount)}, listStyle)
	nodes =      [
		createBox("Node", {
			"previous": "None" if index == 0 else "Node",
			"next":     "None" if index == nodeCount - 1 else "Node",
			"value":    str(index)
		}, nodeStyle)
		for index in range(nodeCount)
	]

	width =    nodes[0].Size.Width
	distance = width + 34
	last =     (nodeCount - 1) * distance
	nodeTop =  linkedList.Size.Height + 30
	listDraw = linkedList.Draw(Offset2D((last + width - linkedList.Size.Width) / 2, 0))
	drawings = [node.Draw(Offset2D(index * distance, nodeTop)) for index, node in enumerate(nodes)]
	for drawing in (listDraw, *drawings):
		canvas.AddChild(drawing)

	for rowID, side, x in (
		("firstNode", RowSide.Left,  width / 2),
		("lastNode",  RowSide.Right, last + width / 2)
	):
		start = listDraw.Ports[(rowID, side)].AbsolutePosition
		Polyline((start, Point2D(x, start.Y), Point2D(x, nodeTop)), **pointer)

	for left, right in zip(drawings, drawings[1:]):
		for rowID, source, sourceSide, destination, destinationSide in (
			("next",     left,  RowSide.Right, right, RowSide.Left),
			("previous", right, RowSide.Left,  left,  RowSide.Right)
		):
			LineSegment2D(
				source.Ports[(rowID, sourceSide)].AbsolutePosition,
				destination.Ports[(rowID, destinationSide)].AbsolutePosition,
				**pointer
			)

	return canvas


def drawTable(table: Table) -> Canvas2D:
	"""
	Draw a table: a rectangle and a text per cell. The rows of a header and a footer are shaded.

	:param table: The table.
	:returns:     The canvas holding the drawing.
	"""
	height =     18
	padding =    6
	background = {
		GroupKind.Header: Fill(RGBAColor(170, 200, 255)),
		GroupKind.Body:   Fill(RGBAColor(255, 255, 255)),
		GroupKind.Footer: Fill(RGBAColor(238, 238, 238))
	}
	widths =     [column.MaxLength * FONT.CharacterWidth * FONT.Size + 2 * padding for column in table.Columns]

	canvas = Canvas2D(YAxisDirection.Down)
	y =      0
	for group in table.RowGroups:
		for row in group.Rows:
			x = 0
			for cell, width in zip(row.Cells, widths):
				Rectangle(
					Point2D(x, y),
					Point2D(x + width, y),
					Point2D(x + width, y + height),
					Point2D(x, y + height),
					stroke=Stroke(1, RGBAColor(119, 119, 119)),
					fill=background[group.Kind],
					parent=canvas
				)
				isRight = cell.HorizontalAlignment is HorizontalAlignment.Right
				Text(
					Point2D(x + width - padding if isRight else x + padding, y + height / 2),
					cell.Value,
					font=FONT,
					alignment=TextAlignment.Right if isRight else TextAlignment.Left,
					anchor=VerticalAnchor.Middle,
					parent=canvas
				)
				x += width

			y += height

	return canvas


def drawExampleTable() -> Canvas2D:
	"""
	Draw the example table of this documentation: two columns with a header and a sum.

	:returns: The canvas holding the drawing.
	"""
	return drawTable(Table(
		columnGroups=(ColumnGroup(GroupKind.Body, (
			Column(columnID="part"),
			Column(columnID="count", horizontalAlignment=HorizontalAlignment.Right)
		)), ),
		rowGroups=(
			RowGroup(GroupKind.Header, (Row((Cell("Part"), Cell("Count"))), )),
			RowGroup(GroupKind.Body, (
				Row((Cell("Register"), Cell("12"))),
				Row((Cell("Multiplier"), Cell("3")))
			)),
			RowGroup(GroupKind.Footer, (Row((Cell("Sum"), Cell("15"))), ))
		)
	))


def drawGanttChart() -> Canvas2D:
	"""
	Draw a Gantt chart: the trace of a small pipeline, whose last job is still running.

	:returns: The canvas holding the drawing.
	"""
	begin = datetime(2026, 12, 29, 19, 42, 0, tzinfo=timezone.utc)
	trace = Trace("Pipeline", begin, None)

	trace[CI.Span.Kind] = SpanKind.Pipeline

	def addJob(name: str, queued: int, start: int, end: Nullable[int], runner: str, parent: Span) -> None:
		"""
		Nested function adding a job, and the time it waited for a runner.

		:param name:   Name of the job.
		:param queued: Second, in which the job started to wait.
		:param start:  Second, in which the job started to run.
		:param end:    Second, in which the job ended, or ``None``, if it's still running.
		:param runner: Label of the runner.
		:param parent: The pipeline or called workflow.
		"""
		for spanName, kind, first, last in (
			(f"{name} (queued)", SpanKind.Queued, queued, start),
			(name,               SpanKind.Job,    start,  end)
		):
			stop = None if last is None else begin + timedelta(seconds=last)
			span = Span(spanName, begin + timedelta(seconds=first), stop, parent=parent)

			span[CI.Span.Kind] =                 kind
			span[OTLP.CICD.Pipeline.Task.Name] = name
			span["github.runner.labels"] =       [runner]

	addJob("Prepare", 2, 9, 21, "ubuntu-26.04", trace)

	tests = Span("Unit testing", begin + timedelta(seconds=22), begin + timedelta(seconds=263), parent=trace)

	tests[CI.Span.Kind] = SpanKind.Workflow
	addJob("Linux",   22, 28, 143, "ubuntu-26.04", tests)
	addJob("Windows", 22, 40, 263, "windows-2025", tests)
	addJob("macOS",   22, 95, 201, "macos-26",     tests)

	addJob("Package",       264, 269, 301,  "ubuntu-26.04", trace)
	addJob("Documentation", 264, 270, None, "ubuntu-26.04", trace)

	return Cartesian2DRenderer(GanttLayout(trace, now=begin + timedelta(seconds=400)), width=620).Render()
