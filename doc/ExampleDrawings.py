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
Drawings in this documentation, which aren't graphs: shapes, a body in three dimensions, data in memory, and a table.

A page draws one by directive ``pytooling:canvas``:

.. code-block:: ReST

   .. pytooling:canvas::

      from ExampleDrawings import drawShapes

      canvas = drawShapes()
"""
from math                          import cos, pi, sin
from typing                        import Mapping

from pyTooling.Cartesian2D         import ArcCorner, ChamferCorner, Offset2D, Point2D
from pyTooling.Cartesian2D.Drawing import ArrowMarker, Circle, CircleMarker, CorneredPolygon, CubicBezierSegment2D, CurrentColor, \
                                          Fill, Font, LineSegment2D, LineStyle, Polygon, Polyline, RGBAColor, \
                                          Rectangle, Stroke, Text, TextAlignment, Triangle, VerticalAnchor
from pyTooling.Cartesian2D.Groups  import Canvas2D, Group2D, YAxisDirection
from pyTooling.Cartesian3D         import LineSegment3D, Point3D
from pyTooling.Table               import Cell, Column, ColumnGroup, GroupKind, HorizontalAlignment, Row, RowGroup, \
                                          Table


__all__ = [
	"drawShapes", "drawCuboid", "drawStructure", "drawExampleLinkedList", "drawTable", "drawExampleTable"
]

LINE = Stroke(1, CurrentColor())
"""Outline of a shape."""

DASHED = Stroke(1, CurrentColor(), LineStyle.Dashed)
"""A derived or hidden line."""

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
	Circle(incircle.Center, incircle.Radius, stroke=DASHED, parent=canvas)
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
		LineSegment2D(hidden, project(corner(*index)), stroke=DASHED, parent=canvas)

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


def drawStructure(
	name:    str,
	members: Mapping[str, str],
	x:       float,
	y:       float,
	width:   float,
	color:   RGBAColor,
	canvas:  Canvas2D
) -> dict[str, float]:
	"""
	Draw an object like a structure in C: a header with the type's name, and a row per member.

	:param name:    Name of the type.
	:param members: Values of the members by their name. The empty string leaves the place for a pointer.
	:param x:       Position of the left edge.
	:param y:       Position of the upper edge.
	:param width:   Width of the box.
	:param color:   Color of the header.
	:param canvas:  The canvas the box is drawn on.
	:returns:       The middle of each member's row, as y-position by the member's name.
	"""
	rowHeight = 16
	border =    Stroke(1, RGBAColor(119, 119, 119))
	black =     Fill(RGBAColor(0, 0, 0))
	rows =      {}

	for index, (label, value) in enumerate(((name, ""), *members.items())):
		top =    y + index * rowHeight
		middle = top + rowHeight / 2
		Rectangle(
			Point2D(x, top),
			Point2D(x + width, top),
			Point2D(x + width, top + rowHeight),
			Point2D(x, top + rowHeight),
			stroke=border,
			fill=Fill(color if index == 0 else RGBAColor(245, 245, 245)),
			parent=canvas
		)
		Text(
			Point2D(x + width / 2 if index == 0 else x + 6, middle),
			label,
			font=Font("monospace", 10, bold=index == 0),
			alignment=TextAlignment.Center if index == 0 else TextAlignment.Left,
			anchor=VerticalAnchor.Middle,
			fill=black,
			parent=canvas
		)
		if value != "":
			Text(
				Point2D(x + width - 6, middle),
				value,
				font=FONT,
				alignment=TextAlignment.Right,
				anchor=VerticalAnchor.Middle,
				fill=black,
				parent=canvas
			)

		rows[label] = middle

	return rows


def drawExampleLinkedList(nodeCount: int = 4) -> Canvas2D:
	"""
	Draw the example linked list of this documentation: the list with pointers to the first and the last node, and the
	nodes with pointers to their neighbours.

	:param nodeCount: Optional, number of the nodes. Default: ``4``.
	:returns:         The canvas holding the drawing.
	"""
	canvas =    Canvas2D(YAxisDirection.Down)
	width =     100
	distance =  width + 34
	nodeTop =   94
	listWidth = 110
	pointer =   {"stroke": LINE, "startMarker": CircleMarker(4), "endMarker": ArrowMarker(7, 5), "parent": canvas}

	last = (nodeCount - 1) * distance
	left = (last + width - listWidth) / 2
	rows = drawStructure(
		"LinkedList",
		{"firstNode": "", "lastNode": "", "count": str(nodeCount)},
		left, 0, listWidth, RGBAColor(140, 175, 255), canvas
	)
	first = Point2D(width / 2, rows["firstNode"])
	Polyline((Point2D(left, first.Y), first, Point2D(first.X, nodeTop)), **pointer)
	end =   Point2D(last + width / 2, rows["lastNode"])
	Polyline((Point2D(left + listWidth, end.Y), end, Point2D(end.X, nodeTop)), **pointer)

	for index in range(nodeCount):
		x =    index * distance
		rows = drawStructure(
			"Node",
			{
				"previous": "None" if index == 0 else "",
				"next":     "None" if index == nodeCount - 1 else "",
				"value":    str(index)
			},
			x, nodeTop, width, RGBAColor(200, 220, 255), canvas
		)
		if index > 0:
			LineSegment2D(Point2D(x, rows["previous"]), Point2D(x - distance + width, rows["previous"]), **pointer)

		if index < nodeCount - 1:
			LineSegment2D(Point2D(x + width, rows["next"]), Point2D(x + distance, rows["next"]), **pointer)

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
