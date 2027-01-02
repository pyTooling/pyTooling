# ==================================================================================================================== #
#             _____           _ _               ____                 _                                                 #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  / ___|_ __ __ _ _ __ | |__                                              #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` || |  _| '__/ _` | '_ \| '_ \                                             #
# | |_) | |_| || | (_) | (_) | | | | | | (_| || |_| | | | (_| | |_) | | | |                                            #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)____|_|  \__,_| .__/|_| |_|                                            #
# |_|    |___/                          |___/                 |_|                                                      #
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
Unit tests for :mod:`pyTooling.Graph.Layout.Drawing`: drawing a graph layout on a canvas.
"""
from math                           import hypot, pi
from typing                         import ClassVar, Hashable, Iterable, Optional as Nullable, Sequence

from pyTooling.Cartesian2D          import Point2D, BoundingBox2D, Vector2D, LineSegment2D, ArcSegment2D, \
                                           CubicBezierSegment2D, Corner, ArcCorner, BezierCorner, ChamferCorner
from pyTooling.Cartesian2D.Shapes   import Shape, Port as CartesianPort, MarkerPlacement, AreaLabel, AreaLabelPlacement
from pyTooling.Cartesian2D.Groups   import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing  import Font, Fill, HatchFill, Stroke, RGBAColor, LineStyle, Marker, ArrowMarker, \
                                           OpenArrowMarker, DiamondMarker, RectangleMarker, Circle, Polygon, \
                                           CorneredPolygon, Path, Polyline, Rectangle, TextAlignment, VerticalAnchor
from pyTooling.Graph                import Graph, Subgraph, Vertex
from pyTooling.Graph.Layout         import LayoutDirection, LayoutError, Port, PortSide, EdgeEnd, VertexPlacement, \
                                           PortPlacement, EdgeRoute, EdgeLabelPlacement, BorderPortPlacement, \
                                           GraphLayout, GroupPlacement
from pyTooling.Graph.Layout.Layered import BoxStyle, LayeredLayout
from pyTooling.Graph.Layout.Drawing import CanvasBuilder
from pyTooling.Testing              import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


RED =   RGBAColor(255, 0, 0)
HATCH = HatchFill(RED)

DIRECTIONS = {
	PortSide.North: Vector2D(0, -1),
	PortSide.East:  Vector2D(1, 0),
	PortSide.South: Vector2D(0, 1),
	PortSide.West:  Vector2D(-1, 0)
}
TIP = hypot(8, 3) / 6
"""Distance of the drawn tip from the triangle's tip of an 8 by 6 arrowhead with an outline of width 1."""


class Settings(Testcase):
	def test_Defaults(self) -> None:
		builder = CanvasBuilder()

		self.assertEqual(10, builder.Margin)
		self.assertEqual(Stroke(1, RGBAColor(0, 0, 0)), builder.VertexStroke)
		self.assertIsNone(builder.VertexFill)
		self.assertEqual(Fill(RGBAColor(0, 0, 0)), builder.LabelFill)
		self.assertEqual(Stroke(1, RGBAColor(0, 0, 0)), builder.EdgeStroke)
		self.assertEqual(5, builder.JunctionSize)
		self.assertEqual(Stroke(1, RGBAColor(0, 0, 0), LineStyle.Dashed), builder.GroupStroke)
		self.assertEqual(Stroke(1, RGBAColor(0, 0, 0)), builder.FrameStroke)
		self.assertIsNone(builder.VertexCorner)
		self.assertIsNone(builder.EdgeCorner)

	def test_Corners(self) -> None:
		builder = CanvasBuilder(vertexCorner=ArcCorner(3), edgeCorner=BezierCorner())

		self.assertEqual(ArcCorner(3), builder.VertexCorner)
		self.assertEqual(BezierCorner(), builder.EdgeCorner)

	def test_Markers(self) -> None:
		marker =  DiamondMarker(filled=False)
		builder = CanvasBuilder(edgeStartMarker=marker, edgeEndMarker=None)

		self.assertIs(marker, builder.EdgeStartMarker)
		self.assertIsNone(builder.EdgeEndMarker)

	def test_Markers_Default(self) -> None:
		builder = CanvasBuilder()

		self.assertIsNone(builder.EdgeStartMarker)
		self.assertEqual(ArrowMarker(8, 6), builder.EdgeEndMarker)

	def test_ArrowSize_Deprecated(self) -> None:
		"""The deprecated parameters give the size of the arrowhead, and emit a warning at their use."""
		for keywords, marker in (
			({"arrowLength": 5},                  ArrowMarker(5, 6)),
			({"arrowWidth": 4},                   ArrowMarker(8, 4)),
			({"arrowLength": 5, "arrowWidth": 4}, ArrowMarker(5, 4))
		):
			with self.subTest(keywords=keywords):
				with self.assertWarns(DeprecationWarning) as context:
					builder = CanvasBuilder(**keywords)

				self.assertEqual(marker, builder.EdgeEndMarker)
				self.assertEqual(__file__, context.filename)

	def test_ArrowSize_EndMarker(self) -> None:
		"""The deprecated parameters can't be combined with a marker."""
		for marker in (None, ArrowMarker(12, 8), OpenArrowMarker()):
			with self.subTest(marker=marker):
				with self.assertRaises(ValueError) as context:
					CanvasBuilder(arrowLength=5, edgeEndMarker=marker)

				self.assertEqual(
					"Parameter 'arrowLength' or 'arrowWidth' is given together with parameter 'edgeEndMarker'.",
					str(context.exception)
				)

	def test_ArrowSize_Properties(self) -> None:
		for marker, length, width in (
			(ArrowMarker(5, 4), 5,    4),
			(None,              None, None)
		):
			builder = CanvasBuilder(edgeEndMarker=marker)
			with self.subTest(marker=marker):
				with self.assertWarns(DeprecationWarning):
					self.assertEqual(length, builder.ArrowLength)

				with self.assertWarns(DeprecationWarning):
					self.assertEqual(width, builder.ArrowWidth)

	def test_VertexCorner_Float(self) -> None:
		with self.assertRaises(TypeError) as context:
			CanvasBuilder(vertexCorner=3.0)

		self.assertEqual("Parameter 'vertexCorner' is not of type 'Corner'.", str(context.exception))
		self.assertListEqual(["Got type 'float'."], context.exception.__notes__)

	def test_EdgeCorner_Float(self) -> None:
		with self.assertRaises(TypeError) as context:
			CanvasBuilder(edgeCorner=10.0)

		self.assertEqual("Parameter 'edgeCorner' is not of type 'Corner'.", str(context.exception))
		self.assertListEqual(["Got type 'float'."], context.exception.__notes__)

	def test_Parameters(self) -> None:
		for keywords, exceptionType, message in (
			({"margin": None},       ValueError, "Parameter 'margin' is None."),
			({"margin": "10"},       TypeError,  "Parameter 'margin' is not of type 'float' or 'int'."),
			({"margin": -1},         ValueError, "Parameter 'margin' is negative."),
			({"vertexStroke": None}, ValueError, "Parameter 'vertexStroke' is None."),
			({"vertexStroke": RED},  TypeError,  "Parameter 'vertexStroke' is not of type 'Stroke'."),
			({"vertexFill": RED},    TypeError,  "Parameter 'vertexFill' is not of type 'Fill'."),
			({"labelFill": None},    ValueError, "Parameter 'labelFill' is None."),
			({"labelFill": RED},     TypeError,  "Parameter 'labelFill' is not of type 'Fill'."),
			({"labelFill": HATCH},   TypeError,  "Parameter 'labelFill' is a pattern."),
			({"edgeStroke": None},   ValueError, "Parameter 'edgeStroke' is None."),
			({"edgeStroke": RED},    TypeError,  "Parameter 'edgeStroke' is not of type 'Stroke'."),
			({"arrowLength": "8"},   TypeError,  "Parameter 'arrowLength' is not of type 'float' or 'int'."),
			({"arrowLength": 0},     ValueError, "Parameter 'arrowLength' isn't positive."),
			({"arrowWidth": 0},      ValueError, "Parameter 'arrowWidth' isn't positive."),
			({"junctionSize": None}, ValueError, "Parameter 'junctionSize' is None."),
			({"junctionSize": "5"},  TypeError,  "Parameter 'junctionSize' is not of type 'float' or 'int'."),
			({"junctionSize": 0},    ValueError, "Parameter 'junctionSize' isn't positive."),
			({"groupStroke": None},  ValueError, "Parameter 'groupStroke' is None."),
			({"groupStroke": RED},   TypeError,  "Parameter 'groupStroke' is not of type 'Stroke'."),
			({"frameStroke": None},  ValueError, "Parameter 'frameStroke' is None."),
			({"frameStroke": RED},   TypeError,  "Parameter 'frameStroke' is not of type 'Stroke'."),
			({"edgeStartMarker": 8}, TypeError,  "Parameter 'edgeStartMarker' is not of type 'Marker'."),
			({"edgeEndMarker": 8},   TypeError,  "Parameter 'edgeEndMarker' is not of type 'Marker'."),
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					CanvasBuilder(**keywords)
				self.assertEqual(message, str(context.exception))

	def test_Build_Parameters(self) -> None:
		with self.assertRaises(ValueError) as context:
			CanvasBuilder().Build(None)
		self.assertEqual("Parameter 'layout' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			CanvasBuilder().Build(Graph())
		self.assertEqual("Parameter 'layout' is not of type 'GraphLayout'.", str(context.exception))


class Build(Testcase):
	def _AssertPoints(self, expected: Sequence[tuple[float, float]], points: Sequence[Point2D]) -> None:
		self.assertEqual(len(expected), len(points))
		for (x, y), point in zip(expected, points):
			self.assertAlmostEqual(x, point.X)
			self.assertAlmostEqual(y, point.Y)

	def _Layout(self) -> GraphLayout:
		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		a.EdgeToVertex(b)

		return LayeredLayout(font=Font("monospace", 10)).Compute(graph)

	def test_Canvas(self) -> None:
		layout = self._Layout()
		canvas = CanvasBuilder(margin=5).Build(layout)
		box =    layout.BoundingBox

		self.assertIs(YAxisDirection.Down, canvas.Direction)
		self.assertAlmostEqual(box.Width + 10, canvas.Size.Width)
		self.assertAlmostEqual(box.Height + 10, canvas.Size.Height)
		self.assertEqual(3, len(canvas.Children))

	def test_Order(self) -> None:
		layout =   self._Layout()
		children = CanvasBuilder().Build(layout).Children

		self.assertIs(layout.Routes[0].Edge, children[0].Value)
		self.assertEqual([placement.Vertex for placement in layout.Placements], [child.Value for child in children[1:]])

	def test_Vertex(self) -> None:
		layout =    self._Layout()
		placement = layout.Placements[0]
		canvas =    CanvasBuilder(margin=5, vertexFill=Fill(RED)).Build(layout)
		rectangle = canvas.Children[1]

		self.assertIsInstance(rectangle, Rectangle)
		self.assertIs(canvas, rectangle.Parent)
		self.assertIs(placement.Vertex, rectangle.Value)
		self.assertEqual(Fill(RED), rectangle.Fill)

		box =    placement.BoundingBox
		xShift = 5 - layout.BoundingBox.MinX
		yShift = 5 - layout.BoundingBox.MinY
		self.assertEqual(
			BoundingBox2D(box.MinX + xShift, box.MinY + yShift, box.MaxX + xShift, box.MaxY + yShift),
			rectangle.BoundingBox
		)

		self.assertEqual(["label"], list(rectangle.Labels))
		label = rectangle.Labels["label"]
		self.assertIsInstance(label, AreaLabel)
		self.assertIs(AreaLabelPlacement.Center, label.Placement)
		self.assertEqual("A", label.Text.Content)
		self.assertIs(layout.Font, label.Text.Font)
		self.assertEqual(Fill(RGBAColor(0, 0, 0)), label.Text.Fill)
		self.assertIs(TextAlignment.Center, label.Text.Alignment)
		self.assertIs(VerticalAnchor.Middle, label.Text.Anchor)
		self.assertEqual(0, label.Offset.XOffset)
		self.assertEqual(0, label.Offset.YOffset)
		self.assertAlmostEqual((box.MinX + box.MaxX) / 2 + xShift, label.Position.X)
		self.assertAlmostEqual((box.MinY + box.MaxY) / 2 + yShift, label.Position.Y)

	def test_Edge(self) -> None:
		layout = self._Layout()
		route =  layout.Routes[0]
		group =  CanvasBuilder(margin=5).Build(layout).Children[0]

		line, arrowhead = group.Children
		self.assertIsInstance(line, Polyline)
		self.assertIsInstance(arrowhead, Polygon)
		self.assertEqual(0, group.Offset.XOffset)
		self.assertEqual(0, group.Offset.YOffset)

		box = layout.BoundingBox
		tip = arrowhead.Points[0]
		self.assertAlmostEqual(route.End.X - box.MinX + 5, tip.X)
		self.assertAlmostEqual(route.End.Y - box.MinY + 5 - TIP, tip.Y)
		self.assertAlmostEqual(route.Start.X - box.MinX + 5, line.Points[0].X)
		self.assertAlmostEqual(route.Start.Y - box.MinY + 5, line.Points[0].Y)

		lineEnd = line.Points[-1]
		self.assertAlmostEqual(8, ((tip.X - lineEnd.X) ** 2 + (tip.Y - lineEnd.Y) ** 2) ** 0.5)
		base1 = arrowhead.Points[1]
		base2 = arrowhead.Points[2]
		self.assertAlmostEqual(6, ((base1.X - base2.X) ** 2 + (base1.Y - base2.Y) ** 2) ** 0.5)
		self.assertEqual(Fill(RGBAColor(0, 0, 0)), arrowhead.Fill)

	def test_Edge_ArrowSize(self) -> None:
		"""The arrowhead has the marker's size, whatever room the layout reserved for it."""
		graph = Graph()
		Vertex(vertexID="A", graph=graph).EdgeToVertex(Vertex(vertexID="B", graph=graph))
		for arrowLength in (6, 12):
			layout = LayeredLayout(arrowLength=arrowLength).Compute(graph)
			for marker in (ArrowMarker(), ArrowMarker(12, 8)):
				with self.subTest(arrowLength=arrowLength, marker=marker):
					_, arrowhead = CanvasBuilder(edgeEndMarker=marker).Build(layout).Children[0].Children
					tip, left, right = arrowhead.Points

					self.assertAlmostEqual(marker.Length, tip.Y - left.Y)
					self.assertAlmostEqual(marker.Width, abs(left.X - right.X))

	def test_EdgeLabel(self) -> None:
		graph = Graph()
		Vertex(vertexID="A", graph=graph).EdgeToVertex(Vertex(vertexID="B", graph=graph), edgeValue="go")

		layout = LayeredLayout(edgeLabel=lambda edge: edge.Value).Compute(graph)
		box =    layout.Routes[0].Labels[0].BoundingBox
		group =  CanvasBuilder(margin=5).Build(layout).Children[0]

		line, arrowhead = group.Children
		label =    line.Labels[0]
		position = label.Position

		self.assertEqual([0], list(line.Labels))
		self.assertIsInstance(label, AreaLabel)
		self.assertIs(AreaLabelPlacement.Free, label.Placement)
		self.assertEqual("go", label.Text.Content)
		self.assertIs(layout.Font, label.Text.Font)
		self.assertIs(TextAlignment.Center, label.Text.Alignment)
		self.assertIs(VerticalAnchor.Middle, label.Text.Anchor)
		self.assertEqual((line.Points[0].X, line.Points[0].Y), (position.X, position.Y))
		self.assertAlmostEqual((box.MinX + box.MaxX) / 2 + 5, position.X + label.Offset.XOffset)
		self.assertAlmostEqual((box.MinY + box.MaxY) / 2 + 5, position.Y + label.Offset.YOffset)
		self.assertEqual(Fill(RGBAColor(0, 0, 0)), label.Text.Fill)

	def test_EdgeLabel_Several(self) -> None:
		graph =       Graph()
		source =      Vertex(vertexID="A", graph=graph)
		destination = Vertex(vertexID="B", graph=graph)
		layout =      GraphLayout(graph, LayoutDirection.TopToBottom, Font("monospace", 10), 8)
		VertexPlacement(source, "A", BoundingBox2D(0, 0, 10, 10), 0, 0, parent=layout)
		VertexPlacement(destination, "B", BoundingBox2D(0, 40, 10, 50), 1, 0, parent=layout)
		route =       EdgeRoute(source.EdgeToVertex(destination), (Point2D(5, 10), Point2D(5, 40)), parent=layout)
		EdgeLabelPlacement("head", BoundingBox2D(9, 11, 33, 21), parent=route)
		EdgeLabelPlacement("tail", BoundingBox2D(9, 29, 33, 39), parent=route)

		line =   CanvasBuilder(margin=0).Build(layout).Children[0].Children[0]
		labels = line.Labels

		self.assertEqual([0, 1], list(labels))
		self.assertEqual(["head", "tail"], [label.Text.Content for label in labels.values()])
		self.assertEqual((16, 6), (labels[0].Offset.XOffset, labels[0].Offset.YOffset))
		self.assertEqual((16, 24), (labels[1].Offset.XOffset, labels[1].Offset.YOffset))

	def test_EdgeLabel_None(self) -> None:
		graph = Graph()
		Vertex(vertexID="A", graph=graph).EdgeToVertex(Vertex(vertexID="B", graph=graph))

		layout = LayeredLayout(edgeLabel=lambda edge: edge.Value).Compute(graph)
		group =  CanvasBuilder().Build(layout).Children[0]

		self.assertIsNone(group.Children[0].Labels)

	def _BentLayout(self, *junctions: Point2D[float]) -> GraphLayout:
		"""
		Create a layout of an edge with bends at (5, 25) and (45, 25), and a label.

		:param junctions: The junctions of the edge's route.
		:returns:         The layout.
		"""
		graph =       Graph()
		source =      Vertex(vertexID="A", graph=graph)
		destination = Vertex(vertexID="B", graph=graph)
		layout =      GraphLayout(graph, LayoutDirection.TopToBottom, Font("monospace", 10), 8)
		VertexPlacement(source, "A", BoundingBox2D(0, 0, 10, 10), 0, 0, parent=layout)
		VertexPlacement(destination, "B", BoundingBox2D(40, 40, 50, 50), 1, 0, parent=layout)
		route =       EdgeRoute(
			source.EdgeToVertex(destination),
			(Point2D(5, 10), Point2D(5, 25), Point2D(45, 25), Point2D(45, 40)),
			junctions=junctions,
			parent=layout
		)
		EdgeLabelPlacement("label", BoundingBox2D(15, 15, 35, 23), parent=route)

		return layout

	def test_Edge_Markers(self) -> None:
		"""The line runs from the rear of the start marker to the tip of an open arrowhead."""
		builder = CanvasBuilder(margin=0, edgeStartMarker=DiamondMarker(filled=False), edgeEndMarker=OpenArrowMarker())

		line, diamond, arrow = builder.Build(self._BentLayout()).Children[0].Children

		corner = hypot(6, 3) / 6
		self._AssertPoints(((5, 22 + corner), (5, 25), (45, 25), (45, 40 - TIP)), line.Points)
		self._AssertPoints(((5, 10 + corner), (5, 22 + corner)), diamond.Points[::2])
		self.assertIsNone(diamond.Fill)
		self.assertIsInstance(arrow, Polyline)
		self._AssertPoints(((45, 40 - TIP), ), arrow.Points[1:2])

		label = line.Labels[0]
		self.assertEqual(25, label.Position.X + label.Text.Position.X)
		self.assertEqual(19, label.Position.Y + label.Text.Position.Y)

	def test_Edge_Markers_Corner(self) -> None:
		builder = CanvasBuilder(margin=0, edgeStartMarker=DiamondMarker(filled=False), edgeCorner=ArcCorner(10))
		line =    builder.Build(self._BentLayout()).Children[0].Children[0]

		self.assertIsInstance(line, Path)
		self._AssertPoints(((5, 22 + hypot(6, 3) / 6), (45, 32 - TIP)), (line.Points[0], line.Points[-1]))

	def test_Edge_Markers_None(self) -> None:
		group = CanvasBuilder(margin=0, edgeEndMarker=None).Build(self._BentLayout()).Children[0]
		line, = group.Children

		self.assertTupleEqual(((5, 10), (5, 25), (45, 25), (45, 40)), tuple(point.ToTuple() for point in line.Points))

	def test_Edge_Markers_ArrowSize(self) -> None:
		"""An arrowhead has the marker's size at both ends."""
		marker =  ArrowMarker(5, 4)
		builder = CanvasBuilder(margin=0, edgeStartMarker=marker, edgeEndMarker=marker)

		_, start, end = builder.Build(self._BentLayout()).Children[0].Children

		tip = hypot(5, 2) / 4
		self._AssertPoints(((5, 10 + tip), (7, 15 + tip), (3, 15 + tip)), start.Points)
		self._AssertPoints(((45, 40 - tip), (43, 35 - tip), (47, 35 - tip)), end.Points)

	def test_Edge_Markers_Covered(self) -> None:
		"""A marker as long as the whole edge leaves a line without length, which carries the labels."""
		graph =       Graph()
		source =      Vertex(vertexID="A", graph=graph)
		destination = Vertex(vertexID="B", graph=graph)
		layout =      GraphLayout(graph, LayoutDirection.TopToBottom, Font("monospace", 10), 8)
		VertexPlacement(source, "A", BoundingBox2D(0, 0, 10, 10), 0, 0, parent=layout)
		VertexPlacement(destination, "B", BoundingBox2D(0, 15, 10, 25), 1, 0, parent=layout)
		EdgeRoute(source.EdgeToVertex(destination), (Point2D(5, 10), Point2D(5, 15)), parent=layout)
		line, arrow = CanvasBuilder(margin=0).Build(layout).Children[0].Children

		self.assertEqual(0, line.Length)
		self._AssertPoints(((5, 15 - 5 * TIP / (8 + TIP)), (2, 10), (8, 10)), arrow.Points)

	def test_Edge_Markers_PerEdge(self) -> None:
		class Builder(CanvasBuilder):
			def _EdgeStartMarker(self, route: EdgeRoute) -> Nullable[Marker]:
				return DiamondMarker(filled=False) if route.Edge.Destination.ID == "B" else None

			def _EdgeEndMarker(self, route: EdgeRoute) -> Nullable[Marker]:
				return ArrowMarker(filled=False) if route.Edge.Destination.ID == "C" else super()._EdgeEndMarker(route)

		graph =  Graph()
		source = Vertex(vertexID="A", graph=graph)
		toB =    source.EdgeToVertex(Vertex(vertexID="B", graph=graph))
		toC =    source.EdgeToVertex(Vertex(vertexID="C", graph=graph))
		layout = LayeredLayout().Compute(graph)
		shapes = {child.Value: child.Children for child in Builder().Build(layout).Children if isinstance(child, Group2D)}

		self.assertEqual(3, len(shapes[toB]))
		self.assertEqual(Fill(RGBAColor(0, 0, 0)), shapes[toB][2].Fill)
		self.assertEqual(2, len(shapes[toC]))
		self.assertIsNone(shapes[toC][1].Fill)

	def test_Edge_Dashed(self) -> None:
		"""The line of a dashed edge is dashed, the outline of its arrowhead is solid."""
		stroke =          Stroke(2, RED, LineStyle.Dashed)
		line, arrowhead = CanvasBuilder(edgeStroke=stroke).Build(self._BentLayout()).Children[0].Children

		self.assertEqual(stroke, line.Stroke)
		self.assertEqual(Stroke(2, RED), arrowhead.Stroke)

	def test_Edge_Straight(self) -> None:
		line = CanvasBuilder(margin=0).Build(self._BentLayout()).Children[0].Children[0]

		self.assertIs(Polyline, type(line))
		self._AssertPoints(((5, 10), (5, 25), (45, 25), (45, 32 - TIP)), line.Points)

	def test_Edge_ArcCorner(self) -> None:
		"""A bend's arc is limited to half of the shorter line next to it: 7.5 at the first, 2.8 at the second bend."""
		line = CanvasBuilder(margin=0, edgeCorner=ArcCorner(10)).Build(self._BentLayout()).Children[0].Children[0]

		self.assertIs(Path, type(line))
		self.assertEqual(Stroke(1, RGBAColor(0, 0, 0)), line.Stroke)
		self.assertListEqual(
			[LineSegment2D, ArcSegment2D, LineSegment2D, ArcSegment2D, LineSegment2D],
			[type(segment) for segment in line.Segments]
		)
		radius = (7 - TIP) / 2
		self._AssertPoints(
			((5, 10), (5, 17.5), (12.5, 25), (45 - radius, 25), (45, 25 + radius), (45, 32 - TIP)), line.Points
		)
		self.assertAlmostEqual(7.5, line.Segments[1].Radius)
		self.assertAlmostEqual(radius, line.Segments[3].Radius)
		self.assertEqual(["label"], [label.Text.Content for label in line.Labels.values()])

	def test_Edge_ArcCorner_Small(self) -> None:
		line = CanvasBuilder(margin=0, edgeCorner=ArcCorner(2)).Build(self._BentLayout()).Children[0].Children[0]

		self._AssertPoints(((5, 10), (5, 23), (7, 25), (43, 25), (45, 27), (45, 32 - TIP)), line.Points)

	def test_Edge_BezierCorner(self) -> None:
		"""The smooth curves meet at the middle line's midpoint; the arrowhead stays on the last line."""
		group =           CanvasBuilder(margin=0, edgeCorner=BezierCorner()).Build(self._BentLayout()).Children[0]
		line, arrowhead = group.Children

		self.assertIs(Path, type(line))
		self.assertListEqual(
			[LineSegment2D, CubicBezierSegment2D, CubicBezierSegment2D, LineSegment2D],
			[type(segment) for segment in line.Segments]
		)
		self._AssertPoints(((5, 10), (5, 17.5), (25, 25), (45, 25 + (7 - TIP) / 2), (45, 32 - TIP)), line.Points)
		self._AssertPoints(((45, 40 - TIP), ), arrowhead.Points[:1])

	def test_Edge_ChamferCorner(self) -> None:
		line = CanvasBuilder(margin=0, edgeCorner=ChamferCorner(2)).Build(self._BentLayout()).Children[0].Children[0]

		self.assertListEqual([LineSegment2D] * 5, [type(segment) for segment in line.Segments])
		self._AssertPoints(((5, 10), (5, 23), (7, 25), (43, 25), (45, 27), (45, 32 - TIP)), line.Points)

	def test_Edge_Junction(self) -> None:
		"""A bend at a junction stays sharp, and the corner form of another bend ends before a junction."""
		for name, junctions, points in (
			("at the first bend",   (Point2D(5, 25), ),
				[(5, 10), (5, 25), (43, 25), (45, 27), (45, 32 - TIP)]),
			("at the second bend",  (Point2D(45, 25), ),
				[(5, 10), (5, 23), (7, 25), (45, 25), (45, 32 - TIP)]),
			("rounding error",      (Point2D(5.00000000000001, 25), ),
				[(5, 10), (5, 25), (43, 25), (45, 27), (45, 32 - TIP)]),
			("beside a bend",       (Point2D(7, 25), ),
				[(5, 10), (5, 24), (6, 25), (7, 25), (43, 25), (45, 27), (45, 32 - TIP)]),
			("two on a line",       (Point2D(30, 25), Point2D(20, 25)),
				[(5, 10), (5, 23), (7, 25), (20, 25), (30, 25), (43, 25), (45, 27), (45, 32 - TIP)]),
			("at the arrowhead",    (Point2D(45, 32 - TIP), ),
				[(5, 10), (5, 23), (7, 25), (43, 25), (45, 27), (45, 32 - TIP)]),
			("off the line",        (Point2D(20, 24), ),
				[(5, 10), (5, 23), (7, 25), (43, 25), (45, 27), (45, 32 - TIP)])
		):
			with self.subTest(junction=name):
				canvas =         CanvasBuilder(margin=0, edgeCorner=ArcCorner(2)).Build(self._BentLayout(*junctions))
				line, _, *dots = canvas.Children[0].Children

				self._AssertPoints(points, line.Points)
				self.assertEqual(len(junctions), len(dots))

	def test_Edge_Junction_Layout(self) -> None:
		"""Every junction's dot of a laid out graph is at the end of a segment of its bent edge, not beside an arc."""
		graph =    Graph()
		vertices = [Vertex(vertexID=name, graph=graph) for name in "ABCDEFG"]
		for source, destination in ((0, 5), (1, 5), (2, 5), (2, 6), (3, 6), (4, 6), (0, 6)):
			vertices[source].EdgeToVertex(vertices[destination])

		layout = LayeredLayout(mergeEdges=True).Compute(graph)
		self.assertGreater(sum(len(route.Junctions) for route in layout.Routes), 0)

		for corner in (ArcCorner(5), ArcCorner(50), BezierCorner(), ChamferCorner(6)):
			with self.subTest(corner=corner):
				canvas = CanvasBuilder(edgeCorner=corner).Build(layout)
				for group in canvas.Children[:len(layout.Routes)]:
					line, _, *dots = group.Children
					if isinstance(line, Polyline):
						continue

					points =         {(round(point.X, 6), round(point.Y, 6)) for point in line.Points}
					for dot in dots:
						self.assertIn((round(dot.Center.X, 6), round(dot.Center.Y, 6)), points)

	def test_Edge_SamePosition(self) -> None:
		"""A point at the position of the previous one is left out, so its bend is cut."""
		graph =       Graph()
		source =      Vertex(vertexID="A", graph=graph)
		destination = Vertex(vertexID="B", graph=graph)
		layout =      GraphLayout(graph, LayoutDirection.TopToBottom, Font("monospace", 10), 8)
		VertexPlacement(source, "A", BoundingBox2D(0, 0, 10, 10), 0, 0, parent=layout)
		VertexPlacement(destination, "B", BoundingBox2D(40, 40, 50, 50), 1, 0, parent=layout)
		EdgeRoute(
			source.EdgeToVertex(destination),
			(Point2D(5, 10), Point2D(5, 25), Point2D(5, 25), Point2D(45, 25), Point2D(45, 40)),
			parent=layout
		)
		line = CanvasBuilder(margin=0, edgeCorner=ArcCorner(2)).Build(layout).Children[0].Children[0]

		self.assertListEqual(
			[LineSegment2D, ArcSegment2D, LineSegment2D, ArcSegment2D, LineSegment2D],
			[type(segment) for segment in line.Segments]
		)

	def test_Edge_Unbent(self) -> None:
		"""A route without a bend stays a polyline."""
		graph = Graph()
		Vertex(vertexID="A", graph=graph).EdgeToVertex(Vertex(vertexID="B", graph=graph))
		layout = LayeredLayout().Compute(graph)
		line =   CanvasBuilder(edgeCorner=ArcCorner(5)).Build(layout).Children[0].Children[0]

		self.assertIs(Polyline, type(line))

	def test_Vertex_Corner(self) -> None:
		children = CanvasBuilder(margin=0, vertexCorner=ArcCorner(3)).Build(self._BentLayout()).Children

		for child in children[1:]:
			self.assertIs(CorneredPolygon, type(child))
			self.assertDictEqual(dict.fromkeys(range(4), ArcCorner(3)), child.Corners)
			self.assertEqual("label", next(iter(child.Labels)))

		self.assertTupleEqual(((0, 0), (10, 0), (10, 10), (0, 10)), tuple(point.ToTuple() for point in children[1].Points))

	def test_Vertex_Corner_Limited(self) -> None:
		"""A corner larger than half the box' shorter side is limited to it: the box becomes a circle."""
		children = CanvasBuilder(margin=0, vertexCorner=ArcCorner(20)).Build(self._BentLayout()).Children

		self.assertAlmostEqual(25 * pi, children[1].Area)

	def test_Directions(self) -> None:
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				graph = Graph()
				Vertex(vertexID="A", graph=graph).EdgeToVertex(Vertex(vertexID="B", graph=graph))

				canvas = CanvasBuilder().Build(LayeredLayout(direction=direction).Compute(graph))
				box =    canvas.BoundingBox

				self.assertGreaterEqual(box.MinX, 0)
				self.assertGreaterEqual(box.MinY, 0)
				self.assertLessEqual(box.MaxX, canvas.Size.Width)
				self.assertLessEqual(box.MaxY, canvas.Size.Height)

	def test_Junctions(self) -> None:
		graph =  Graph()
		center = Vertex(vertexID="c", graph=graph)
		for number in range(3):
			center.EdgeToVertex(Vertex(vertexID=number, graph=graph))

		layout =   LayeredLayout(mergeEdges=True).Compute(graph)
		children = CanvasBuilder(margin=0, junctionSize=4).Build(layout).Children
		for route, group in zip(layout.Routes, children):
			dots = group.Children[2:]
			self.assertEqual(len(route.Junctions), len(dots))
			for junction, dot in zip(route.Junctions, dots):
				self.assertIsInstance(dot, Circle)
				self.assertAlmostEqual(2, dot.Radius)
				self.assertAlmostEqual(junction.X - layout.BoundingBox.MinX, dot.Center.X)
				self.assertAlmostEqual(junction.Y - layout.BoundingBox.MinY, dot.Center.Y)

		self.assertGreater(sum(len(group.Children) - 2 for group in children[:3]), 0)

	def test_Groups(self) -> None:
		graph = Graph()
		a =     Vertex(vertexID="lib.a", graph=graph)
		b =     Vertex(vertexID="lib.b", graph=graph)
		a.EdgeToVertex(b)
		b.EdgeToVertex(Vertex(vertexID="other", graph=graph))

		layout =   LayeredLayout(group=lambda vertex: "lib" if vertex.ID.startswith("lib.") else None).Compute(graph)
		children = CanvasBuilder(margin=0).Build(layout).Children
		group =    layout.GetGroup("lib")

		rectangle = children[0]
		self.assertIsInstance(rectangle, Rectangle)
		self.assertEqual("lib", rectangle.Value)
		self.assertIs(LineStyle.Dashed, rectangle.Stroke.LineStyle)
		box =    group.BoundingBox
		xShift = -layout.BoundingBox.MinX
		yShift = -layout.BoundingBox.MinY
		self.assertEqual(
			BoundingBox2D(box.MinX + xShift, box.MinY + yShift, box.MaxX + xShift, box.MaxY + yShift),
			rectangle.BoundingBox
		)
		self.assertIsNone(rectangle.Fill)

		label = rectangle.Labels["label"]
		self.assertIs(AreaLabelPlacement.TopLeft, label.Placement)
		self.assertEqual(layout.Font.Size / 2, label.Margin)
		self.assertEqual("lib", label.Text.Content)
		self.assertIs(TextAlignment.Left, label.Text.Alignment)
		self.assertIs(VerticalAnchor.Top, label.Text.Anchor)
		self.assertEqual(1 + layout.RouteCount + layout.PlacementCount, len(children))

	def test_GroupVertex(self) -> None:
		"""
		A group's vertex is drawn as the group's frame with a separator below its label, before the edges; its edges end at
		the frame.
		"""
		graph =    Graph()
		idle =     Vertex(vertexID="Idle", graph=graph)
		busy =     Vertex(vertexID="Busy", graph=graph)
		a =        Vertex(vertexID="A", graph=graph)
		outside =  idle.EdgeToVertex(busy)
		entering = busy.EdgeToVertex(a)

		layout =   LayeredLayout(
			group=lambda vertex: None if vertex is idle else "region",
			groupVertex=lambda vertex: vertex is busy
		).Compute(graph)
		builder =  CanvasBuilder(margin=0, vertexFill=Fill(RED))
		children = builder.Build(layout).Children
		group =    layout.GetGroup("region")
		box =      group.BoundingBox
		xShift =   -layout.BoundingBox.MinX
		yShift =   -layout.BoundingBox.MinY

		self.assertEqual(layout.RouteCount + layout.PlacementCount, len(children))
		self.assertIsInstance(children[0], Group2D)
		self.assertEqual("region", children[0].Value)
		self.assertEqual(2, len(children[0].Children))

		frame, separator = children[0].Children
		self.assertIsInstance(frame, Rectangle)
		self.assertIs(busy, frame.Value)
		self.assertEqual(builder.GroupStroke, frame.Stroke)
		self.assertIsNone(frame.Fill)
		self.assertEqual(
			BoundingBox2D(box.MinX + xShift, box.MinY + yShift, box.MaxX + xShift, box.MaxY + yShift),
			frame.BoundingBox
		)

		self.assertIsInstance(separator, LineSegment2D)
		self.assertEqual(builder.GroupStroke, separator.Stroke)
		y = box.MinY + group.Header + yShift
		self.assertEqual((box.MinX + xShift, y), (separator.Start.X, separator.Start.Y))
		self.assertEqual((box.MaxX + xShift, y), (separator.End.X, separator.End.Y))
		self.assertEqual(y, frame.Ports[(entering, EdgeEnd.Source)].AbsolutePosition.Y)

		label = frame.Labels["label"]
		self.assertIs(AreaLabelPlacement.TopLeft, label.Placement)
		self.assertEqual(layout.Font.Size / 2, label.Margin)
		self.assertEqual("Busy", label.Text.Content)

		self.assertEqual({(outside, EdgeEnd.Destination), (entering, EdgeEnd.Source)}, set(frame.Ports))
		self.assertEqual(DIRECTIONS[PortSide.North], frame.Ports[(entering, EdgeEnd.Source)].Direction)
		shapes = {child.Value: child for child in children[1:]}
		end =    frame.Ports[(outside, EdgeEnd.Destination)].AbsolutePosition
		start =  frame.Ports[(entering, EdgeEnd.Source)].AbsolutePosition
		self._AssertPoints(((end.X, end.Y - TIP), ), shapes[outside].Children[1].Points[:1])
		self._AssertPoints(((start.X, start.Y), ), shapes[entering].Children[0].Points[:1])

		self.assertEqual([idle, a], [child.Value for child in children[-2:]])

	def test_GroupVertex_Style(self) -> None:
		"""A derived class draws a group's vertex with a box' solid outline and fill, as a UML composite state."""
		class StateBuilder(CanvasBuilder):
			def _GroupVertexStroke(self, group: GroupPlacement, placement: VertexPlacement) -> Stroke:
				return self._VertexStroke(placement)

			def _GroupVertexFill(self, group: GroupPlacement, placement: VertexPlacement) -> Nullable[Fill]:
				return self._VertexFill(placement)

		graph = Graph()
		idle =  Vertex(vertexID="Idle", graph=graph)
		busy =  Vertex(vertexID="Busy", graph=graph)
		a =     Vertex(vertexID="A", graph=graph)
		idle.EdgeToVertex(busy)
		busy.EdgeToVertex(a)

		layout =  LayeredLayout(
			group=lambda vertex: None if vertex is idle else "region",
			groupVertex=lambda vertex: vertex is busy
		).Compute(graph)
		builder = StateBuilder(margin=0, vertexFill=Fill(RED))
		frame =   builder.Build(layout).Children[0].Children[0]

		self.assertIs(busy, frame.Value)
		self.assertEqual(builder.VertexStroke, frame.Stroke)
		self.assertEqual(Fill(RED), frame.Fill)

	def test_GroupVertex_SeparatorStroke(self) -> None:
		"""A derived class draws the separator of a group's vertex with its own line, the frame keeps its stroke."""
		solid = Stroke(2, RED)

		class StateBuilder(CanvasBuilder):
			def _GroupVertexSeparatorStroke(self, group: GroupPlacement, placement: VertexPlacement) -> Stroke:
				return solid

		graph = Graph()
		idle =  Vertex(vertexID="Idle", graph=graph)
		busy =  Vertex(vertexID="Busy", graph=graph)
		a =     Vertex(vertexID="A", graph=graph)
		idle.EdgeToVertex(busy)
		busy.EdgeToVertex(a)

		layout =           LayeredLayout(
			group=lambda vertex: None if vertex is idle else "region",
			groupVertex=lambda vertex: vertex is busy
		).Compute(graph)
		builder =          StateBuilder(margin=0)
		frame, separator = builder.Build(layout).Children[0].Children

		self.assertEqual(builder.GroupStroke, frame.Stroke)
		self.assertIs(solid, separator.Stroke)

	def test_GroupVertex_NoHeader(self) -> None:
		"""A group's vertex without a header has no separator."""
		graph =  Graph()
		busy =   Vertex(vertexID="Busy", graph=graph)
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, Font("monospace", 10), 8)
		box =    BoundingBox2D(0, 0, 50, 30)
		VertexPlacement(busy, "Busy", box, 0, 0, parent=layout)
		GroupPlacement("Busy", box, vertex=busy, parent=layout)

		children = CanvasBuilder(margin=0).Build(layout).Children

		self.assertEqual(1, len(children))
		self.assertEqual("Busy", children[0].Value)
		self.assertEqual([busy], [child.Value for child in children[0].Children])

	def test_GroupVertex_Corner(self) -> None:
		"""A group's vertex takes the corner form of its box, as a UML composite state's rounded rectangle."""
		graph = Graph()
		idle =  Vertex(vertexID="Idle", graph=graph)
		busy =  Vertex(vertexID="Busy", graph=graph)
		a =     Vertex(vertexID="A", graph=graph)
		idle.EdgeToVertex(busy)
		busy.EdgeToVertex(a)

		layout = LayeredLayout(
			group=lambda vertex: None if vertex is idle else "region",
			groupVertex=lambda vertex: vertex is busy
		).Compute(graph)
		frame =  CanvasBuilder(margin=0, vertexCorner=ArcCorner(6)).Build(layout).Children[0].Children[0]

		self.assertIsInstance(frame, CorneredPolygon)
		self.assertIs(busy, frame.Value)
		self.assertDictEqual({0: ArcCorner(6), 1: ArcCorner(6), 2: ArcCorner(6), 3: ArcCorner(6)}, frame.Corners)

	def test_Frame(self) -> None:
		"""The frame is drawn first, with a port and a label per border port, at which the edges start or end."""
		graph =    Graph()
		a =        Vertex(vertexID="A", graph=graph)
		b =        Vertex(vertexID="B", graph=graph)
		inbound =  Vertex(vertexID="in", graph=graph).EdgeToVertex(a)
		outbound = b.EdgeToVertex(Vertex(vertexID="out", graph=graph))
		a.EdgeToVertex(b)

		layout =   LayeredLayout(borderPorts=True).Compute(graph, (a, b))
		children = CanvasBuilder(margin=0).Build(layout).Children
		frame =    children[0]
		box =      layout.Frame

		self.assertEqual(1 + layout.RouteCount + layout.PlacementCount, len(children))
		self.assertIsInstance(frame, Rectangle)
		self.assertIs(graph, frame.Value)
		self.assertEqual(Stroke(1, RGBAColor(0, 0, 0)), frame.Stroke)
		self.assertIsNone(frame.Fill)
		self.assertEqual(box, frame.BoundingBox)
		self.assertEqual([(inbound, EdgeEnd.Source), (outbound, EdgeEnd.Destination)], list(frame.Ports))
		self.assertEqual([(inbound, EdgeEnd.Source), (outbound, EdgeEnd.Destination)], list(frame.Labels))
		for edge, end, side in (
			(inbound,  EdgeEnd.Source,      PortSide.North),
			(outbound, EdgeEnd.Destination, PortSide.South)
		):
			borderPort = layout.GetBorderPort(edge)
			port =       frame.Ports[(edge, end)]
			label =      frame.Labels[(edge, end)]
			labelBox =   borderPort.LabelBoundingBox
			self.assertIs(side, borderPort.Side)
			self.assertEqual(DIRECTIONS[side], port.Direction)
			self.assertIsNone(port.Marker)
			self.assertEqual(
				(borderPort.Position.X, borderPort.Position.Y), (port.AbsolutePosition.X, port.AbsolutePosition.Y)
			)
			self.assertIs(AreaLabelPlacement.Free, label.Placement)
			self.assertEqual(borderPort.Label, label.Text.Content)
			self.assertIs(TextAlignment.Center, label.Text.Alignment)
			self.assertIs(VerticalAnchor.Middle, label.Text.Anchor)
			self.assertAlmostEqual((labelBox.MinX + labelBox.MaxX) / 2 - box.MinX, label.Text.Position.X)
			self.assertAlmostEqual((labelBox.MinY + labelBox.MaxY) / 2 - box.MinY, label.Text.Position.Y)

		shapes =      {child.Value: child for child in children[1:]}
		start =       shapes[inbound].Children[0].Points[0]
		tip =         shapes[outbound].Children[1].Points[0]
		source =      layout.GetBorderPort(inbound).Position
		destination = layout.GetBorderPort(outbound).Position
		self.assertEqual((source.X, source.Y), (start.X, start.Y))
		self.assertEqual(destination.X, tip.X)
		self.assertAlmostEqual(destination.Y - TIP, tip.Y)
		self.assertEqual({(inbound, EdgeEnd.Destination), (a.OutboundEdges[0], EdgeEnd.Source)}, set(shapes[a].Ports))
		self.assertEqual({(outbound, EdgeEnd.Source), (a.OutboundEdges[0], EdgeEnd.Destination)}, set(shapes[b].Ports))

	def test_ZeroLengthRoute(self) -> None:
		graph =  Graph()
		vertex = Vertex(graph=graph)
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, Font("monospace", 10), 8)
		VertexPlacement(vertex, "", BoundingBox2D(0, 0, 10, 10), 0, 0, parent=layout)
		EdgeRoute(vertex.EdgeToVertex(vertex), (Point2D(10, 5), Point2D(10, 5)), parent=layout)

		with self.assertRaises(LayoutError) as context:
			CanvasBuilder().Build(layout)
		self.assertEqual("Route of an edge has no length.", str(context.exception))


class Ports(Testcase):
	def _Shapes(self, canvas: Canvas2D, layout: GraphLayout) -> dict[Vertex, Shape]:
		return {shape.Value: shape for shape in canvas.Children[layout.RouteCount:]}

	def assertAtPorts(self, layout: GraphLayout, canvas: Canvas2D) -> None:
		"""Assert, each line starts exactly at its source's port and each arrowhead's drawn tip is at its port."""
		shapes = self._Shapes(canvas, layout)
		for route, group in zip(layout.Routes, canvas.Children):
			edge =          route.Edge
			sourceID =      (edge, EdgeEnd.Source) if route.SourcePort is None else route.SourcePort.Name
			destinationID = (edge, EdgeEnd.Destination) if route.DestinationPort is None else route.DestinationPort.Name
			source =        shapes[edge.Source].Ports[sourceID].AbsolutePosition
			port =          shapes[edge.Destination].Ports[destinationID]
			destination =   port.AbsolutePosition
			start =         group.Children[0].Points[0].Absolute
			tip =           group.Children[1].Points[0].Absolute

			self.assertEqual(source.X, start.X)
			self.assertEqual(source.Y, start.Y)
			if port.Direction.XOffset == 0:
				self.assertEqual(destination.X, tip.X)
				self.assertAlmostEqual(destination.Y + port.Direction.YOffset * TIP, tip.Y)
			else:
				self.assertAlmostEqual(destination.X + port.Direction.XOffset * TIP, tip.X)
				self.assertEqual(destination.Y, tip.Y)

	def assertAxisParallel(self, layout: GraphLayout, canvas: Canvas2D) -> None:
		"""Assert, each segment of a line is exactly horizontal or vertical, where the route's segment is."""
		for route, group in zip(layout.Routes, canvas.Children):
			line = group.Children[0].Points
			tip =  group.Children[1].Points[0]
			for index, (point, drawn) in enumerate(zip(route.Points[1:], (*line[1:-1], tip))):
				previous =      route.Points[index]
				drawnPrevious = line[index]
				if previous.X == point.X:
					self.assertEqual(drawnPrevious.X, drawn.X)

				if previous.Y == point.Y:
					self.assertEqual(drawnPrevious.Y, drawn.Y)

	def assertOnBorder(self, layout: GraphLayout, canvas: Canvas2D) -> None:
		"""Assert, each port is exactly on the border of its rectangle, at the side its direction points out of."""
		for vertex, rectangle in self._Shapes(canvas, layout).items():
			low =  rectangle.Points[0].Absolute
			high = rectangle.Points[2].Absolute
			for port in rectangle.Ports.values():
				position = port.AbsolutePosition
				if port.Direction == DIRECTIONS[PortSide.North]:
					self.assertEqual(low.Y, position.Y)
				elif port.Direction == DIRECTIONS[PortSide.East]:
					self.assertEqual(high.X, position.X)
				elif port.Direction == DIRECTIONS[PortSide.South]:
					self.assertEqual(high.Y, position.Y)
				else:
					self.assertEqual(DIRECTIONS[PortSide.West], port.Direction)
					self.assertEqual(low.X, position.X)

	def test_EdgeEnds(self) -> None:
		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		edge =  a.EdgeToVertex(b)

		layout = LayeredLayout().Compute(graph)
		route =  layout.GetRoute(edge)
		canvas = CanvasBuilder().Build(layout)
		shapes = self._Shapes(canvas, layout)

		self.assertEqual([(edge, EdgeEnd.Source)], list(shapes[a].Ports))
		self.assertEqual([(edge, EdgeEnd.Destination)], list(shapes[b].Ports))

		source =      shapes[a].Ports[(edge, EdgeEnd.Source)]
		destination = shapes[b].Ports[(edge, EdgeEnd.Destination)]
		self.assertIsInstance(source, CartesianPort)
		self.assertIs(shapes[a], source.Parent)
		self.assertIsNone(source.Marker)
		self.assertIsNone(destination.Marker)
		self.assertEqual(DIRECTIONS[PortSide.South], source.Direction)
		self.assertEqual(DIRECTIONS[PortSide.North], destination.Direction)

		sourceBox =      layout.GetPlacement(a).BoundingBox
		destinationBox = layout.GetPlacement(b).BoundingBox
		self.assertAlmostEqual(route.Start.X - sourceBox.MinX, source.Offset.XOffset)
		self.assertAlmostEqual(route.Start.Y - sourceBox.MinY, source.Offset.YOffset)
		self.assertAlmostEqual(route.End.X - destinationBox.MinX, destination.Offset.XOffset)
		self.assertAlmostEqual(route.End.Y - destinationBox.MinY, destination.Offset.YOffset)

		xShift = 10 - layout.BoundingBox.MinX
		yShift = 10 - layout.BoundingBox.MinY
		self.assertEqual(route.Start.X + xShift, source.AbsolutePosition.X)
		self.assertEqual(route.Start.Y + yShift, source.AbsolutePosition.Y)
		self.assertEqual(route.End.X + xShift, destination.AbsolutePosition.X)
		self.assertEqual(route.End.Y + yShift, destination.AbsolutePosition.Y)
		self.assertAtPorts(layout, canvas)

	def test_Directions(self) -> None:
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				graph = Graph()
				a =     Vertex(vertexID="A", graph=graph)
				b =     Vertex(vertexID="B", graph=graph)
				edge =  a.EdgeToVertex(b)

				layout = LayeredLayout(direction=direction).Compute(graph)
				route =  layout.GetRoute(edge)
				canvas = CanvasBuilder().Build(layout)
				shapes = self._Shapes(canvas, layout)

				self.assertEqual(DIRECTIONS[route.SourceSide], shapes[a].Ports[(edge, EdgeEnd.Source)].Direction)
				self.assertEqual(DIRECTIONS[route.DestinationSide], shapes[b].Ports[(edge, EdgeEnd.Destination)].Direction)
				self.assertAtPorts(layout, canvas)
				self.assertOnBorder(layout, canvas)

	def test_NamedPorts(self) -> None:
		graph =  Graph()
		center = Vertex(vertexID="center", graph=graph)
		first =  center.EdgeToVertex(Vertex(vertexID="first", graph=graph))
		second = center.EdgeToVertex(Vertex(vertexID="second", graph=graph))
		third =  center.EdgeToVertex(Vertex(vertexID="third", graph=graph))

		layout = LayeredLayout(
			ports=lambda vertex: {"y": Port(PortSide.South), "nc": Port(PortSide.East)} if vertex is center else None,
			edgePort=lambda vertex, edge: "y" if vertex is center and edge is not third else None
		).Compute(graph)
		canvas = CanvasBuilder().Build(layout)
		ports =  self._Shapes(canvas, layout)[center].Ports
		box =    layout.GetPlacement(center).BoundingBox

		self.assertEqual(["y", "nc", (third, EdgeEnd.Source)], list(ports))
		for name, placed in layout.GetPlacement(center).Ports.items():
			self.assertAlmostEqual(placed.Position.X - box.MinX, ports[name].Offset.XOffset)
			self.assertAlmostEqual(placed.Position.Y - box.MinY, ports[name].Offset.YOffset)
			self.assertEqual(DIRECTIONS[placed.Side], ports[name].Direction)

		self.assertNotIn((first, EdgeEnd.Source), ports)
		self.assertNotIn((second, EdgeEnd.Source), ports)
		self.assertAtPorts(layout, canvas)
		self.assertOnBorder(layout, canvas)

	def test_SelfLoop(self) -> None:
		graph =  Graph()
		vertex = Vertex(vertexID="A", graph=graph)
		loop =   vertex.EdgeToVertex(vertex)

		layout = LayeredLayout().Compute(graph)
		canvas = CanvasBuilder().Build(layout)

		self.assertEqual(
			[(loop, EdgeEnd.Source), (loop, EdgeEnd.Destination)],
			list(self._Shapes(canvas, layout)[vertex].Ports)
		)
		self.assertAtPorts(layout, canvas)
		self.assertOnBorder(layout, canvas)

	def test_Exact(self) -> None:
		"""Lines end exactly at the ports, the ports are exactly on the boxes and segments are exactly axis-parallel."""
		graph =    Graph()
		vertices = [Vertex(vertexID=number, graph=graph) for number in range(30)]
		for number in range(1, 30):
			vertices[(number * 7) % number].EdgeToVertex(vertices[number])
			vertices[(number * 5) % 30].EdgeToVertex(vertices[number])

		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction,
					font=Font("sans-serif", 11.3),
					padding=3.3,
					portSpacing=7.1
				).Compute(graph)
				canvas = CanvasBuilder(margin=7.7).Build(layout)

				self.assertAtPorts(layout, canvas)
				self.assertOnBorder(layout, canvas)
				self.assertAxisParallel(layout, canvas)

	def test_Exact_ArrowLength(self) -> None:
		"""An arrowhead ends exactly at its port, points exactly along its end segment and has its marker's length."""
		graph =    Graph()
		vertices = [Vertex(vertexID=number, graph=graph) for number in range(30)]
		for number in range(1, 30):
			vertices[(number * 7) % number].EdgeToVertex(vertices[number])
			vertices[(number * 5) % 30].EdgeToVertex(vertices[number])

		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction,
					font=Font("sans-serif", 11.3),
					channelMargin=7.3,
					arrowLength=11.7
				).Compute(graph)
				canvas = CanvasBuilder(margin=7.7).Build(layout)

				self.assertAtPorts(layout, canvas)
				self.assertAxisParallel(layout, canvas)
				for route, group in zip(layout.Routes, canvas.Children):
					base = group.Children[0].Points[-1]
					tip =  group.Children[1].Points[0]
					if route.Points[-2].X == route.End.X:
						self.assertEqual(tip.X, base.X)
					else:
						self.assertEqual(tip.Y, base.Y)

					self.assertAlmostEqual(8, abs(tip.X - base.X) + abs(tip.Y - base.Y))

	def test_MergeEdges(self) -> None:
		graph =  Graph()
		center = Vertex(vertexID="center", graph=graph)
		edges =  [center.EdgeToVertex(Vertex(vertexID=number, graph=graph)) for number in range(3)]

		layout = LayeredLayout(mergeEdges=True).Compute(graph)
		canvas = CanvasBuilder().Build(layout)
		ports =  self._Shapes(canvas, layout)[center].Ports

		self.assertEqual([(edge, EdgeEnd.Source) for edge in edges], list(ports))
		self.assertEqual(1, len({(port.Offset.XOffset, port.Offset.YOffset) for port in ports.values()}))
		self.assertAtPorts(layout, canvas)


class PortLabels(Testcase):
	"""A named port's label is an area label of the vertex' shape, written in the port's label box."""

	_PINS: ClassVar[dict[str, Port]] = {
		"a":  Port(PortSide.West, label="a"),
		"s":  Port(PortSide.East, label="sum"),
		"en": Port(PortSide.North, label="en"),
		"o":  Port(PortSide.South, label="out"),
		"nc": Port(PortSide.East)
	}  #: Named ports on each side of a box; ``nc`` has no label.

	def test_PortLabel(self) -> None:
		graph = Graph()
		Vertex(vertexID="add", graph=graph)

		layout =    LayeredLayout(ports=lambda vertex: self._PINS).Compute(graph)
		placement = layout.Placements[0]
		box =       placement.BoundingBox
		shape =     CanvasBuilder(margin=5).Build(layout).Children[0]

		self.assertEqual(["label", ("a", "label"), ("s", "label"), ("en", "label"), ("o", "label")], list(shape.Labels))
		for name, alignment, x in (
			("a",  TextAlignment.Left,   placement.Ports["a"].LabelBoundingBox.MinX),
			("s",  TextAlignment.Right,  placement.Ports["s"].LabelBoundingBox.MaxX),
			("en", TextAlignment.Center, placement.Ports["en"].LabelBoundingBox.Center.X),
			("o",  TextAlignment.Center, placement.Ports["o"].LabelBoundingBox.Center.X)
		):
			with self.subTest(name=name):
				label = shape.Labels[(name, "label")]
				port =  placement.Ports[name]

				self.assertIsInstance(label, AreaLabel)
				self.assertIs(AreaLabelPlacement.Free, label.Placement)
				self.assertEqual(port.Label, label.Text.Content)
				self.assertIs(layout.Font, label.Text.Font)
				self.assertIs(alignment, label.Text.Alignment)
				self.assertIs(VerticalAnchor.Middle, label.Text.Anchor)
				self.assertEqual(Fill(RGBAColor(0, 0, 0)), label.Text.Fill)
				self.assertAlmostEqual(box.MinX + 5, label.Position.X)
				self.assertAlmostEqual(box.MinY + 5, label.Position.Y)
				self.assertAlmostEqual(x - box.MinX, label.Offset.XOffset)
				self.assertAlmostEqual(port.LabelBoundingBox.Center.Y - box.MinY, label.Offset.YOffset)

	def test_PortLabel_Corner(self) -> None:
		"""A box with a corner form keeps the port labels."""
		graph = Graph()
		Vertex(vertexID="add", graph=graph)

		layout = LayeredLayout(ports=lambda vertex: self._PINS).Compute(graph)
		shape =  CanvasBuilder(vertexCorner=ArcCorner(4)).Build(layout).Children[0]

		self.assertIsInstance(shape, CorneredPolygon)
		self.assertEqual(["label", ("a", "label"), ("s", "label"), ("en", "label"), ("o", "label")], list(shape.Labels))

	def test_PortLabel_GroupVertex(self) -> None:
		"""A group vertex' shape writes its ports' labels inside the frame."""
		graph = Graph()
		busy =  Vertex(vertexID="Busy", graph=graph)
		busy.EdgeToVertex(Vertex(vertexID="A", graph=graph))

		layout = LayeredLayout(
			group=lambda vertex: "Busy",
			groupVertex=lambda vertex: vertex is busy,
			ports=lambda vertex: {"in": Port(PortSide.West, label="start")} if vertex is busy else None
		).Compute(graph)
		frame = layout.GetGroup("Busy").BoundingBox
		shape = CanvasBuilder(margin=0).Build(layout).Children[0].Children[0]
		label = shape.Labels[("in", "label")]

		self.assertEqual(["label", ("in", "label")], list(shape.Labels))
		self.assertEqual("start", label.Text.Content)
		self.assertIs(TextAlignment.Left, label.Text.Alignment)
		self.assertAlmostEqual(
			layout.GetPlacement(busy).Ports["in"].LabelBoundingBox.MinX - frame.MinX, label.Offset.XOffset
		)


class HeaderRows(Testcase):
	"""A box with a header row writes its label in the header row, with a separator below it."""

	def test_Header(self) -> None:
		graph = Graph()
		add =   Vertex(vertexID="add", graph=graph)
		edge =  Vertex(vertexID="x", graph=graph).EdgeToVertex(add)
		pins =  {"a": Port(PortSide.West, label="a"), "s": Port(PortSide.East, label="sum")}

		layout =    LayeredLayout(
			direction=LayoutDirection.LeftToRight,
			ports=lambda vertex: pins if vertex is add else None,
			edgePort=lambda vertex, edge: "a" if vertex is add else None,
			defaultBoxStyle=BoxStyle(header=True)
		).Compute(graph)
		placement = layout.GetPlacement(add)
		box =       placement.BoundingBox
		builder =   CanvasBuilder(margin=0)
		children =  builder.Build(layout).Children
		xShift =    -layout.BoundingBox.MinX
		yShift =    -layout.BoundingBox.MinY

		self.assertEqual(layout.RouteCount + layout.PlacementCount, len(children))
		for group in children[layout.RouteCount:]:
			self.assertIsInstance(group, Group2D)
			self.assertIsNone(group.Value)

		group = next(child for child in children[layout.RouteCount:] if child.Children[0].Value is add)

		shape, separator = group.Children
		self.assertIsInstance(shape, Rectangle)
		self.assertIs(add, shape.Value)
		self.assertIsInstance(separator, LineSegment2D)
		self.assertEqual(builder.VertexStroke, separator.Stroke)
		y = box.MinY + placement.Header + yShift
		self.assertEqual((box.MinX + xShift, y), (separator.Start.X, separator.Start.Y))
		self.assertEqual((box.MaxX + xShift, y), (separator.End.X, separator.End.Y))

		label = shape.Labels["label"]
		self.assertIs(AreaLabelPlacement.Free, label.Placement)
		self.assertEqual("add", label.Text.Content)
		self.assertIs(TextAlignment.Center, label.Text.Alignment)
		self.assertIs(VerticalAnchor.Middle, label.Text.Anchor)
		self.assertAlmostEqual(box.Width / 2, label.Offset.XOffset)
		self.assertAlmostEqual(placement.Header / 2, label.Offset.YOffset)
		self.assertEqual(["label", ("a", "label"), ("s", "label")], list(shape.Labels))

		tip =  children[0].Children[1].Points[0]
		port = shape.Ports["a"].AbsolutePosition
		self.assertAlmostEqual(port.X - TIP, tip.X)
		self.assertEqual(port.Y, tip.Y)
		self.assertTrue(port.Y > y)

	def test_Header_Center(self) -> None:
		"""A box with a centered label is no group."""
		graph = Graph()
		Vertex(vertexID="add", graph=graph)

		shape = CanvasBuilder().Build(LayeredLayout().Compute(graph)).Children[0]

		self.assertIsInstance(shape, Rectangle)
		self.assertIs(AreaLabelPlacement.Center, shape.Labels["label"].Placement)

	def test_Header_Mixed(self) -> None:
		"""A box style function: the block with a header row is a group, the terminal beside it a plain box."""
		graph = Graph()
		x =     Vertex(vertexID="x", graph=graph)
		add =   Vertex(vertexID="add", graph=graph)
		x.EdgeToVertex(add)

		layout = LayeredLayout(boxStyle=lambda vertex: BoxStyle(header=True) if vertex is add else None).Compute(graph)
		shapes = {}
		for child in CanvasBuilder().Build(layout).Children[layout.RouteCount:]:
			shape =               child.Children[0] if isinstance(child, Group2D) else child
			shapes[shape.Value] = child

		self.assertIsInstance(shapes[x], Rectangle)
		self.assertIs(AreaLabelPlacement.Center, shapes[x].Labels["label"].Placement)
		self.assertIsInstance(shapes[add], Group2D)
		self.assertIsInstance(shapes[add].Children[1], LineSegment2D)
		self.assertIs(AreaLabelPlacement.Free, shapes[add].Children[0].Labels["label"].Placement)


class Styling(Testcase):
	def test_Override(self) -> None:
		class KindBuilder(CanvasBuilder):
			def _VertexFill(self, placement: VertexPlacement) -> Fill:
				return Fill(RED) if placement.Vertex["kind"] == "red" else Fill(RGBAColor(0, 0, 255))

			def _VertexStroke(self, placement: VertexPlacement) -> Stroke:
				return Stroke(2, RED)

			def _LabelFill(self, placement: VertexPlacement) -> Fill:
				return Fill(RED)

			def _EdgeStroke(self, route: EdgeRoute) -> Stroke:
				return Stroke(3, RED)

			def _EdgeLabelFill(self, label: EdgeLabelPlacement) -> Fill:
				return Fill(RGBAColor(0, 255, 0))

		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph, keyValuePairs={"kind": "red"})
		b =     Vertex(vertexID="B", graph=graph, keyValuePairs={"kind": "blue"})
		a.EdgeToVertex(b, edgeValue="go")

		children = KindBuilder().Build(LayeredLayout(edgeLabel=lambda edge: edge.Value).Compute(graph)).Children

		line, arrowhead = children[0].Children
		self.assertEqual(Stroke(3, RED), line.Stroke)
		self.assertEqual(Fill(RED), arrowhead.Fill)
		self.assertEqual(Fill(RGBAColor(0, 255, 0)), line.Labels[0].Text.Fill)
		self.assertEqual(Fill(RED), children[1].Fill)
		self.assertEqual(Fill(RGBAColor(0, 0, 255)), children[2].Fill)
		self.assertEqual(Stroke(2, RED), children[1].Stroke)
		self.assertEqual(Fill(RED), children[1].Labels["label"].Text.Fill)

	def test_VertexCorner(self) -> None:
		"""A derived class shapes each box: rounded states beside sharp pseudo-states."""
		class StateBuilder(CanvasBuilder):
			def _VertexCorner(self, placement: VertexPlacement) -> Nullable[Corner]:
				return None if placement.Vertex["kind"] == "initial" else ArcCorner(4)

		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph, keyValuePairs={"kind": "initial"})
		b =     Vertex(vertexID="B", graph=graph, keyValuePairs={"kind": "state"})
		a.EdgeToVertex(b)

		children = StateBuilder().Build(LayeredLayout().Compute(graph)).Children

		self.assertIs(Rectangle, type(children[1]))
		self.assertIs(CorneredPolygon, type(children[2]))

	def test_PortLabelFill(self) -> None:
		class PinBuilder(CanvasBuilder):
			def _PortLabelFill(self, port: PortPlacement) -> Fill:
				return Fill(RED) if port.Name == "clk" else super()._PortLabelFill(port)

		graph = Graph()
		Vertex(vertexID="reg", graph=graph)

		pins =   {"d": Port(PortSide.West, label="d"), "clk": Port(PortSide.West, label="clk")}
		layout = LayeredLayout(ports=lambda vertex: pins).Compute(graph)
		shape =  PinBuilder().Build(layout).Children[0]

		self.assertEqual(Fill(RED), shape.Labels[("clk", "label")].Text.Fill)
		self.assertEqual(Fill(RGBAColor(0, 0, 0)), shape.Labels[("d", "label")].Text.Fill)

	def test_VertexSeparatorStroke(self) -> None:
		"""A derived class draws the separator below a header row with its own line, the box keeps its stroke."""
		thin = Stroke(0.5, RED)

		class BlockBuilder(CanvasBuilder):
			def _VertexSeparatorStroke(self, placement: VertexPlacement) -> Stroke:
				return thin

		graph = Graph()
		Vertex(vertexID="reg", graph=graph)

		layout =  LayeredLayout(defaultBoxStyle=BoxStyle(header=True)).Compute(graph)
		builder = BlockBuilder()
		shape, separator = builder.Build(layout).Children[0].Children

		self.assertEqual(builder.VertexStroke, shape.Stroke)
		self.assertIs(thin, separator.Stroke)

	def test_PortMarker(self) -> None:
		class PinBuilder(CanvasBuilder):
			def _PortMarker(self, placement: VertexPlacement, portID: Hashable, side: PortSide) -> Nullable[Rectangle]:
				if placement.Ports is None or portID not in placement.Ports:
					return None

				return Rectangle(Point2D(-2, -2), Point2D(2, -2), Point2D(2, 2), Point2D(-2, 2), fill=Fill(RED))

		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		edge =  a.EdgeToVertex(b)

		layout = LayeredLayout(
			ports=lambda vertex: {"out": Port(PortSide.South), "nc": Port(PortSide.East)} if vertex is a else None,
			edgePort=lambda vertex, edge: "out" if vertex is a else None
		).Compute(graph)
		shapes = PinBuilder().Build(layout).Children[1:]

		for name in ("out", "nc"):
			port = shapes[0].Ports[name]
			self.assertIsInstance(port.Marker, Rectangle)
			self.assertIs(port, port.Marker.Parent)
			self.assertEqual(Fill(RED), port.Marker.Fill)

		self.assertIsNone(shapes[1].Ports[(edge, EdgeEnd.Destination)].Marker)

	def test_PortMarker_Shared(self) -> None:
		"""All ports share a marker, which is placed by the builder's methods."""
		class PinBuilder(CanvasBuilder):
			_PIN: ClassVar[RectangleMarker] = RectangleMarker()

			def _PortMarker(self, placement: VertexPlacement, portID: Hashable, side: PortSide) -> Nullable[Marker]:
				return self._PIN

			def _PortMarkerPlacement(self, placement: VertexPlacement, portID: Hashable, side: PortSide) -> MarkerPlacement:
				if side is PortSide.South:
					return MarkerPlacement.Outside

				return super()._PortMarkerPlacement(placement, portID, side)

			def _PortMarkerPointsInwards(self, placement: VertexPlacement, portID: Hashable, side: PortSide) -> bool:
				return side is PortSide.North or super()._PortMarkerPointsInwards(placement, portID, side)

		graph =  Graph()
		a =      Vertex(vertexID="A", graph=graph)
		edge =   a.EdgeToVertex(Vertex(vertexID="B", graph=graph))
		shapes = PinBuilder().Build(LayeredLayout().Compute(graph)).Children[1:]
		source = shapes[0].Ports[(edge, EdgeEnd.Source)]
		target = shapes[1].Ports[(edge, EdgeEnd.Destination)]

		self.assertIs(PinBuilder._PIN, source.Marker)
		self.assertIs(PinBuilder._PIN, target.Marker)
		self.assertIs(MarkerPlacement.Outside, source.MarkerPlacement)
		self.assertIs(MarkerPlacement.Centered, target.MarkerPlacement)
		self.assertFalse(source.MarkerPointsInwards)
		self.assertTrue(target.MarkerPointsInwards)

	def test_PortMarker_Lines(self) -> None:
		"""A line starts at the outer end of the source's marker, and an arrowhead ends at the destination's one."""
		class PinBuilder(CanvasBuilder):
			_PIN: ClassVar[RectangleMarker] = RectangleMarker(12, 6)

			def _PortMarker(self, placement: VertexPlacement, portID: Hashable, side: PortSide) -> Nullable[Marker]:
				return self._PIN

			def _PortMarkerPlacement(self, placement: VertexPlacement, portID: Hashable, side: PortSide) -> MarkerPlacement:
				return MarkerPlacement.Outside

		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				graph = Graph()
				Vertex(vertexID="A", graph=graph).EdgeToVertex(Vertex(vertexID="B", graph=graph))
				layout = LayeredLayout(direction=direction, portMarkerLength=12).Compute(graph)
				route =  layout.Routes[0]
				box =    layout.BoundingBox

				line, arrow = PinBuilder(margin=0).Build(layout).Children[0].Children
				for end, side, point, length in (
					(route.Start, route.SourceSide,      line.Points[0],  12),
					(route.End,   route.DestinationSide, arrow.Points[0], 12 + TIP)
				):
					outwards = DIRECTIONS[side]

					self.assertAlmostEqual(end.X - box.MinX + length * outwards.XOffset, point.X)
					self.assertAlmostEqual(end.Y - box.MinY + length * outwards.YOffset, point.Y)

	def test_BorderPortMarker_Lines(self) -> None:
		"""A line in a frame ends at the inner end of a border port's marker."""
		class ConnectorBuilder(CanvasBuilder):
			_CONNECTOR: ClassVar[RectangleMarker] = RectangleMarker(10, 6)

			def _BorderPortMarker(self, borderPort: BorderPortPlacement) -> Nullable[Marker]:
				return self._CONNECTOR

			def _BorderPortMarkerPlacement(self, borderPort: BorderPortPlacement) -> MarkerPlacement:
				return MarkerPlacement.Inside

		graph =  Graph()
		a =      Vertex(vertexID="A", graph=graph)
		edge =   Vertex(vertexID="in", graph=graph).EdgeToVertex(a)
		layout = LayeredLayout(borderPorts=True).Compute(graph, (a, ))
		canvas = ConnectorBuilder(margin=0).Build(layout)
		port =   canvas.Children[0].Ports[(edge, EdgeEnd.Source)]
		start =  canvas.Children[1].Children[0].Points[0]

		self.assertEqual(port.AbsolutePosition.X, start.X)
		self.assertAlmostEqual(port.AbsolutePosition.Y + 10, start.Y)

	def test_BorderPortMarker_Shared(self) -> None:
		class ConnectorBuilder(CanvasBuilder):
			_CONNECTOR: ClassVar[ArrowMarker] = ArrowMarker()

			def _BorderPortMarker(self, borderPort: BorderPortPlacement) -> Nullable[Marker]:
				return self._CONNECTOR

		class OutsideBuilder(ConnectorBuilder):
			def _BorderPortMarkerPlacement(self, borderPort: BorderPortPlacement) -> MarkerPlacement:
				return MarkerPlacement.Outside

			def _BorderPortMarkerPointsInwards(self, borderPort: BorderPortPlacement) -> bool:
				return True

		graph =  Graph()
		a =      Vertex(vertexID="A", graph=graph)
		edge =   a.EdgeToVertex(Vertex(vertexID="B", graph=graph))
		layout = LayeredLayout(borderPorts=True).Compute(graph, (a, ))
		for builder, placement, pointsInwards in (
			(ConnectorBuilder(), MarkerPlacement.Centered, False),
			(OutsideBuilder(),   MarkerPlacement.Outside,  True)
		):
			with self.subTest(builder=builder.__class__.__name__):
				port = builder.Build(layout).Children[0].Ports[(edge, EdgeEnd.Destination)]

				self.assertIs(ConnectorBuilder._CONNECTOR, port.Marker)
				self.assertIs(placement, port.MarkerPlacement)
				self.assertIs(pointsInwards, port.MarkerPointsInwards)

	def test_BorderPortMarker(self) -> None:
		class ConnectorBuilder(CanvasBuilder):
			def _FrameStroke(self, layout: GraphLayout) -> Stroke:
				return Stroke(2, RED)

			def _BorderPortMarker(self, borderPort: BorderPortPlacement) -> Nullable[Rectangle]:
				return Rectangle(Point2D(-2, -2), Point2D(2, -2), Point2D(2, 2), Point2D(-2, 2), fill=Fill(RED))

		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		edge =  a.EdgeToVertex(Vertex(vertexID="B", graph=graph))

		frame = ConnectorBuilder().Build(LayeredLayout(borderPorts=True).Compute(graph, (a, ))).Children[0]
		port =  frame.Ports[(edge, EdgeEnd.Destination)]

		self.assertEqual(Stroke(2, RED), frame.Stroke)
		self.assertIsInstance(port.Marker, Rectangle)
		self.assertIs(port, port.Marker.Parent)
		self.assertEqual(Fill(RED), port.Marker.Fill)

	def test_Shape(self) -> None:
		"""A derived builder replaces the rectangle by another shape, which takes copies of its labels and ports."""
		class PolygonBuilder(CanvasBuilder):
			def _DrawVertex(
				self,
				placement: VertexPlacement,
				edgeEnds:  Iterable[tuple[Hashable, PortSide, Point2D[float]]],
				layout:    GraphLayout,
				xOffset:   float,
				yOffset:   float
			) -> Polygon:
				shape = super()._DrawVertex(placement, edgeEnds, layout, xOffset, yOffset)
				return Polygon(
					shape.Points,
					fill=Fill(RED),
					labels=shape._CopyLabels(),
					ports=shape._CopyPorts(),
					value=shape.Value
				)

		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph)
		b =     Vertex(vertexID="B", graph=graph)
		edge =  a.EdgeToVertex(b)

		layout =   LayeredLayout().Compute(graph)
		children = PolygonBuilder().Build(layout).Children

		for shape, vertex in zip(children[1:], (a, b)):
			self.assertIsInstance(shape, Polygon)
			self.assertIs(vertex, shape.Value)
			self.assertEqual(vertex.ID, str(shape.Labels["label"]))

		start = children[1].Ports[(edge, EdgeEnd.Source)].AbsolutePosition
		end =   children[2].Ports[(edge, EdgeEnd.Destination)].AbsolutePosition
		line =  children[0].Children[0].Points
		tip =   children[0].Children[1].Points[0]
		self.assertEqual(start.X, line[0].X)
		self.assertEqual(start.Y, line[0].Y)
		self.assertEqual(end.X, tip.X)
		self.assertAlmostEqual(end.Y - TIP, tip.Y)


class CompoundVertices(Testcase):
	def _Layout(self, direction: LayoutDirection) -> tuple[Graph, dict[str, Vertex], GraphLayout]:
		"""
		Lay out a compound vertex ``block`` with two regions beside a vertex ``source``.

		:param direction: The direction of the ranks.
		:returns:         A 3-tuple consisting of:

		                  * The graph.
		                  * The vertices by name.
		                  * The layout.
		"""
		graph =    Graph()
		first =    Subgraph(graph, name="first")
		second =   Subgraph(graph, name="second")
		vertices = {name: Vertex(vertexID=name, graph=graph) for name in ("source", "block")}
		vertices.update({name: Vertex(vertexID=name, subgraph=first) for name in ("a", "b")})
		vertices["c"] = Vertex(vertexID="c", subgraph=second)
		vertices["source"].EdgeToVertex(vertices["block"])
		vertices["a"].EdgeToVertex(vertices["b"])
		vertices["source"].LinkToVertex(vertices["c"])
		vertices["block"].LinkToVertex(vertices["a"])
		layout = LayeredLayout(
			direction=direction, children=lambda vertex: (first, second) if vertex is vertices["block"] else None
		).Compute(graph)
		return graph, vertices, layout

	def test_Order(self) -> None:
		"""The compound vertex is drawn first, then the edges and links of every layout, then the other vertices."""
		_, vertices, layout = self._Layout(LayoutDirection.TopToBottom)
		canvas = CanvasBuilder().Build(layout)
		block =  vertices["block"]
		inner =  layout.GetPlacement(block).Regions[0].Layout
		edges =  [route.Edge for route in layout.Routes] + [route.Edge for route in inner.Routes]

		self.assertIs(block, canvas.Children[0].Children[0].Value)
		self.assertEqual(edges, [child.Value for child in canvas.Children[1:5]])
		self.assertEqual(
			[vertices[name] for name in ("source", "a", "b", "c")], [child.Value for child in canvas.Children[5:]]
		)

	def test_Groups(self) -> None:
		"""A group in a region is drawn after the compound vertex, whose group is drawn before it."""
		graph, vertices, _ = self._Layout(LayoutDirection.TopToBottom)
		block =   vertices["block"]
		regions = graph.Subgraphs
		groups =  {block: "outer", vertices["a"]: "inner", vertices["b"]: "inner/vertex", vertices["c"]: "inner"}
		layout =  LayeredLayout(
			group=lambda vertex: groups.get(vertex, None),
			groupVertex=lambda vertex: vertex is vertices["b"],
			children=lambda vertex: sorted(regions, key=lambda region: region.Name) if vertex is block else None
		).Compute(graph)
		first, second = layout.GetPlacement(block).Regions
		canvas =        CanvasBuilder().Build(layout)
		children =      canvas.Children

		self.assertEqual("outer", children[0].Value)
		self.assertIs(block, children[1].Children[0].Value)
		self.assertEqual(["inner", "inner/vertex", "inner"], [child.Value for child in children[2:5]])
		self.assertIs(vertices["b"], children[3].Children[0].Value)
		for child, group in zip((children[2], children[4]), (first.Layout.Groups[0], second.Layout.Groups[0])):
			self.assertAlmostEqual(group.BoundingBox.MinX + 10, child.BoundingBox.MinX)
			self.assertAlmostEqual(group.BoundingBox.MaxY + 10, child.BoundingBox.MaxY)

		routes = [*layout.Routes, *first.Layout.Routes]
		self.assertEqual([route.Edge for route in routes], [child.Value for child in children[5:9]])
		self.assertEqual(
			[vertices[name] for name in ("source", "a", "c")], [child.Value for child in children[9:]]
		)

	def test_Separators(self) -> None:
		"""A solid separator closes the header, a dashed one is between the regions."""
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				_, vertices, layout = self._Layout(direction)
				placement = layout.GetPlacement(vertices["block"])
				box =       placement.BoundingBox
				region =    placement.Regions[0].BoundingBox
				shape, header, line = CanvasBuilder(vertexStroke=Stroke(2, RED)).Build(layout).Children[0].Children

				self.assertIsInstance(shape, Rectangle)
				self.assertEqual(Stroke(2, RED), header.Stroke)
				self.assertAlmostEqual(box.MinY + placement.Header + 10, header.Start.Y)
				self.assertEqual(Stroke(2, RED, LineStyle.Dashed), line.Stroke)
				self.assertAlmostEqual(region.MaxX + 10, line.End.X)
				self.assertAlmostEqual(region.MaxY + 10, line.End.Y)
				if direction.IsHorizontal:
					self.assertAlmostEqual(box.MinX + 10, line.Start.X)
					self.assertAlmostEqual(line.End.Y, line.Start.Y)
				else:
					self.assertAlmostEqual(line.End.X, line.Start.X)
					self.assertAlmostEqual(region.MinY + 10, line.Start.Y)

	def test_Label(self) -> None:
		"""The label starts at the left of the header row, like the label of a group's vertex."""
		_, vertices, layout = self._Layout(LayoutDirection.TopToBottom)
		label = CanvasBuilder().Build(layout).Children[0].Children[0].Labels["label"]

		self.assertEqual("block", label.Text.Content)
		self.assertEqual(5, label.Text.Position.X)
		self.assertEqual(9, label.Text.Position.Y)
		self.assertIs(TextAlignment.Left, label.Text.Alignment)

	def test_WithoutLabel(self) -> None:
		"""Without label, there is no header row, and no separator below it."""
		graph =    Graph()
		subgraph = Subgraph(graph)
		block =    Vertex(graph=graph)
		Vertex(vertexID="a", subgraph=subgraph)
		layout = LayeredLayout(children=lambda vertex: (subgraph, ) if vertex is block else None).Compute(graph)
		canvas = CanvasBuilder().Build(layout)

		self.assertEqual(1, len(canvas.Children[0].Children))
		self.assertEqual(2, len(canvas.Children))
