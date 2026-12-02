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
from pyTooling.Cartesian2D          import Point2D, BoundingBox2D
from pyTooling.Cartesian2D.Groups   import Group2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing  import Font, Fill, Stroke, RGBAColor, LineStyle, Circle, Polygon, Polyline, \
                                           Rectangle, Text, TextAlignment, VerticalAnchor
from pyTooling.Graph                import Graph, Vertex
from pyTooling.Graph.Layout         import LayoutDirection, LayoutError, VertexPlacement, EdgeRoute, GraphLayout
from pyTooling.Graph.Layout.Layered import LayeredLayout
from pyTooling.Graph.Layout.Drawing import CanvasBuilder
from pyTooling.Testing              import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


RED = RGBAColor(255, 0, 0)


class Settings(Testcase):
	def test_Defaults(self) -> None:
		builder = CanvasBuilder()

		self.assertEqual(10, builder.Margin)
		self.assertEqual(Stroke(1, RGBAColor(0, 0, 0)), builder.VertexStroke)
		self.assertIsNone(builder.VertexFill)
		self.assertEqual(Fill(RGBAColor(0, 0, 0)), builder.LabelFill)
		self.assertEqual(Stroke(1, RGBAColor(0, 0, 0)), builder.EdgeStroke)
		self.assertEqual(6, builder.ArrowWidth)
		self.assertEqual(5, builder.JunctionSize)
		self.assertEqual(Stroke(1, RGBAColor(0, 0, 0), LineStyle.Dashed), builder.GroupStroke)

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
			({"edgeStroke": None},   ValueError, "Parameter 'edgeStroke' is None."),
			({"edgeStroke": RED},    TypeError,  "Parameter 'edgeStroke' is not of type 'Stroke'."),
			({"arrowWidth": 0},      ValueError, "Parameter 'arrowWidth' isn't positive."),
			({"junctionSize": None}, ValueError, "Parameter 'junctionSize' is None."),
			({"junctionSize": "5"},  TypeError,  "Parameter 'junctionSize' is not of type 'float' or 'int'."),
			({"junctionSize": 0},    ValueError, "Parameter 'junctionSize' isn't positive."),
			({"groupStroke": None},  ValueError, "Parameter 'groupStroke' is None."),
			({"groupStroke": RED},   TypeError,  "Parameter 'groupStroke' is not of type 'Stroke'."),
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
		group =     CanvasBuilder(margin=5, vertexFill=Fill(RED)).Build(layout).Children[1]

		self.assertIsInstance(group, Group2D)
		self.assertAlmostEqual(placement.BoundingBox.MinX + 5, group.Offset.XOffset)
		self.assertAlmostEqual(placement.BoundingBox.MinY + 5, group.Offset.YOffset)

		rectangle, text = group.Children
		self.assertIsInstance(rectangle, Rectangle)
		box = placement.BoundingBox
		self.assertEqual(BoundingBox2D(0, 0, box.Width, box.Height), rectangle.BoundingBox)
		self.assertEqual(Fill(RED), rectangle.Fill)
		self.assertIsInstance(text, Text)
		self.assertEqual("A", text.Content)
		self.assertIs(layout.Font, text.Font)
		self.assertIs(TextAlignment.Center, text.Alignment)
		self.assertIs(VerticalAnchor.Middle, text.Anchor)
		self.assertAlmostEqual(placement.BoundingBox.Width / 2, text.Position.X)
		self.assertAlmostEqual(placement.BoundingBox.Height / 2, text.Position.Y)

	def test_Edge(self) -> None:
		layout = self._Layout()
		route =  layout.Routes[0]
		group =  CanvasBuilder(margin=5, arrowWidth=6).Build(layout).Children[0]

		line, arrowhead = group.Children
		self.assertIsInstance(line, Polyline)
		self.assertIsInstance(arrowhead, Polygon)
		self.assertAlmostEqual(5, group.Offset.XOffset)
		self.assertAlmostEqual(5, group.Offset.YOffset)

		tip = arrowhead.Points[0]
		self.assertAlmostEqual(route.End.X, tip.X)
		self.assertAlmostEqual(route.End.Y, tip.Y)
		self.assertAlmostEqual(route.Start.X, line.Points[0].X)
		self.assertAlmostEqual(route.Start.Y, line.Points[0].Y)

		lineEnd = line.Points[-1]
		self.assertAlmostEqual(8, ((tip.X - lineEnd.X) ** 2 + (tip.Y - lineEnd.Y) ** 2) ** 0.5)
		base1 = arrowhead.Points[1]
		base2 = arrowhead.Points[2]
		self.assertAlmostEqual(6, ((base1.X - base2.X) ** 2 + (base1.Y - base2.Y) ** 2) ** 0.5)
		self.assertEqual(Fill(RGBAColor(0, 0, 0)), arrowhead.Fill)

	def test_Edge_ArrowLength(self) -> None:
		"""The arrowhead is as long as the room the layout reserved for it."""
		graph = Graph()
		Vertex(vertexID="A", graph=graph).EdgeToVertex(Vertex(vertexID="B", graph=graph))
		layout = LayeredLayout(arrowLength=12).Compute(graph)
		group =  CanvasBuilder().Build(layout).Children[0]

		line, arrowhead = group.Children
		tip =     arrowhead.Points[0]
		lineEnd = line.Points[-1]
		self.assertEqual(12, layout.ArrowLength)
		self.assertAlmostEqual(12, ((tip.X - lineEnd.X) ** 2 + (tip.Y - lineEnd.Y) ** 2) ** 0.5)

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

		self.assertEqual("lib", children[0].Value)
		self.assertAlmostEqual(group.BoundingBox.MinX - layout.BoundingBox.MinX, children[0].Offset.XOffset)
		rectangle, text = children[0].Children
		self.assertIsInstance(rectangle, Rectangle)
		self.assertIs(LineStyle.Dashed, rectangle.Stroke.LineStyle)
		self.assertEqual("lib", text.Content)
		self.assertIs(TextAlignment.Left, text.Alignment)
		self.assertIs(VerticalAnchor.Top, text.Anchor)
		self.assertEqual(1 + layout.RouteCount + layout.PlacementCount, len(children))

	def test_ZeroLengthRoute(self) -> None:
		graph =  Graph()
		vertex = Vertex(graph=graph)
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, Font("monospace", 10), 8)
		VertexPlacement(vertex, "", BoundingBox2D(0, 0, 10, 10), 0, 0, parent=layout)
		EdgeRoute(vertex.EdgeToVertex(vertex), (Point2D(10, 5), Point2D(10, 5)), parent=layout)

		with self.assertRaises(LayoutError) as context:
			CanvasBuilder().Build(layout)
		self.assertEqual("Route of an edge has no length.", str(context.exception))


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

		graph = Graph()
		a =     Vertex(vertexID="A", graph=graph, keyValuePairs={"kind": "red"})
		b =     Vertex(vertexID="B", graph=graph, keyValuePairs={"kind": "blue"})
		a.EdgeToVertex(b)

		children = KindBuilder().Build(LayeredLayout().Compute(graph)).Children

		line, arrowhead = children[0].Children
		self.assertEqual(Stroke(3, RED), line.Stroke)
		self.assertEqual(Fill(RED), arrowhead.Fill)
		self.assertEqual(Fill(RED), children[1].Children[0].Fill)
		self.assertEqual(Fill(RGBAColor(0, 0, 255)), children[2].Children[0].Fill)
		self.assertEqual(Stroke(2, RED), children[1].Children[0].Stroke)
		self.assertEqual(Fill(RED), children[1].Children[1].Fill)
