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
from typing                         import Hashable, Optional as Nullable

from pyTooling.Cartesian2D          import Point2D, BoundingBox2D, Vector2D
from pyTooling.Cartesian2D.Shapes   import Port as CartesianPort
from pyTooling.Cartesian2D.Groups   import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing  import Font, Fill, Stroke, RGBAColor, Circle, Polygon, Polyline, Rectangle, Text, \
                                           TextAlignment, VerticalAnchor
from pyTooling.Graph                import Graph, Vertex
from pyTooling.Graph.Layout         import LayoutDirection, LayoutError, Port, PortSide, VertexPlacement, EdgeRoute, \
                                           GraphLayout
from pyTooling.Graph.Layout.Layered import LayeredLayout
from pyTooling.Graph.Layout.Drawing import CanvasBuilder
from pyTooling.Testing              import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


RED = RGBAColor(255, 0, 0)

DIRECTIONS = {
	PortSide.North: Vector2D(0, -1),
	PortSide.East:  Vector2D(1, 0),
	PortSide.South: Vector2D(0, 1),
	PortSide.West:  Vector2D(-1, 0)
}


class Settings(Testcase):
	def test_Defaults(self) -> None:
		builder = CanvasBuilder()

		self.assertEqual(10, builder.Margin)
		self.assertEqual(Stroke(1, RGBAColor(0, 0, 0)), builder.VertexStroke)
		self.assertIsNone(builder.VertexFill)
		self.assertEqual(Fill(RGBAColor(0, 0, 0)), builder.LabelFill)
		self.assertEqual(Stroke(1, RGBAColor(0, 0, 0)), builder.EdgeStroke)
		self.assertEqual(8, builder.ArrowLength)
		self.assertEqual(6, builder.ArrowWidth)
		self.assertEqual(5, builder.JunctionSize)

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
			({"arrowLength": None},  ValueError, "Parameter 'arrowLength' is None."),
			({"arrowLength": "8"},   TypeError,  "Parameter 'arrowLength' is not of type 'float' or 'int'."),
			({"arrowLength": 0},     ValueError, "Parameter 'arrowLength' isn't positive."),
			({"arrowWidth": 0},      ValueError, "Parameter 'arrowWidth' isn't positive."),
			({"junctionSize": None}, ValueError, "Parameter 'junctionSize' is None."),
			({"junctionSize": "5"},  TypeError,  "Parameter 'junctionSize' is not of type 'float' or 'int'."),
			({"junctionSize": 0},    ValueError, "Parameter 'junctionSize' isn't positive."),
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
		group =  CanvasBuilder(margin=5, arrowLength=8, arrowWidth=6).Build(layout).Children[0]

		line, arrowhead = group.Children
		self.assertIsInstance(line, Polyline)
		self.assertIsInstance(arrowhead, Polygon)
		self.assertEqual(0, group.Offset.XOffset)
		self.assertEqual(0, group.Offset.YOffset)

		box = layout.BoundingBox
		tip = arrowhead.Points[0]
		self.assertAlmostEqual(route.End.X - box.MinX + 5, tip.X)
		self.assertAlmostEqual(route.End.Y - box.MinY + 5, tip.Y)
		self.assertAlmostEqual(route.Start.X - box.MinX + 5, line.Points[0].X)
		self.assertAlmostEqual(route.Start.Y - box.MinY + 5, line.Points[0].Y)

		lineEnd = line.Points[-1]
		self.assertAlmostEqual(8, ((tip.X - lineEnd.X) ** 2 + (tip.Y - lineEnd.Y) ** 2) ** 0.5)
		base1 = arrowhead.Points[1]
		base2 = arrowhead.Points[2]
		self.assertAlmostEqual(6, ((base1.X - base2.X) ** 2 + (base1.Y - base2.Y) ** 2) ** 0.5)
		self.assertEqual(Fill(RGBAColor(0, 0, 0)), arrowhead.Fill)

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

	def test_ZeroLengthRoute(self) -> None:
		graph =  Graph()
		vertex = Vertex(graph=graph)
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, Font("monospace", 10))
		VertexPlacement(vertex, "", BoundingBox2D(0, 0, 10, 10), 0, 0, parent=layout)
		EdgeRoute(vertex.EdgeToVertex(vertex), (Point2D(10, 5), Point2D(10, 5)), parent=layout)

		with self.assertRaises(LayoutError) as context:
			CanvasBuilder().Build(layout)
		self.assertEqual("Route of an edge has no length.", str(context.exception))


class Ports(Testcase):
	def _Groups(self, canvas: Canvas2D, layout: GraphLayout) -> dict[Vertex, Group2D]:
		return {group.Value: group for group in canvas.Children[layout.RouteCount:]}

	def assertAtPorts(self, layout: GraphLayout, canvas: Canvas2D) -> None:
		"""Assert, each line starts exactly at its source's port and each arrowhead's tip is at its destination's port."""
		groups = self._Groups(canvas, layout)
		for route, group in zip(layout.Routes, canvas.Children):
			edge =          route.Edge
			sourceID =      (edge, "source") if route.SourcePort is None else route.SourcePort.Name
			destinationID = (edge, "destination") if route.DestinationPort is None else route.DestinationPort.Name
			source =        groups[edge.Source].Ports[sourceID].AbsolutePosition
			destination =   groups[edge.Destination].Ports[destinationID].AbsolutePosition
			start =         group.Children[0].Points[0].Absolute
			tip =           group.Children[1].Points[0].Absolute

			self.assertEqual((source.X, source.Y), (start.X, start.Y))
			self.assertEqual((destination.X, destination.Y), (tip.X, tip.Y))

	def assertOnBorder(self, layout: GraphLayout, canvas: Canvas2D) -> None:
		"""Assert, each port is exactly on the border of its rectangle, at the side its direction points out of."""
		for vertex, group in self._Groups(canvas, layout).items():
			rectangle = group.Children[0]
			low =       rectangle.Points[0].Absolute
			high =      rectangle.Points[2].Absolute
			for port in group.Ports.values():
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
		groups = self._Groups(canvas, layout)

		self.assertEqual([(edge, "source")], list(groups[a].Ports))
		self.assertEqual([(edge, "destination")], list(groups[b].Ports))

		source =      groups[a].Ports[(edge, "source")]
		destination = groups[b].Ports[(edge, "destination")]
		self.assertIsInstance(source, CartesianPort)
		self.assertIs(groups[a], source.Parent)
		self.assertIsNone(source.Marker)
		self.assertIsNone(destination.Marker)
		self.assertEqual(DIRECTIONS[PortSide.South], source.Direction)
		self.assertEqual(DIRECTIONS[PortSide.North], destination.Direction)

		sourceBox =      layout.GetPlacement(a).BoundingBox
		destinationBox = layout.GetPlacement(b).BoundingBox
		self.assertEqual(route.Start.X - sourceBox.MinX, source.Offset.XOffset)
		self.assertEqual(route.Start.Y - sourceBox.MinY, source.Offset.YOffset)
		self.assertEqual(route.End.X - destinationBox.MinX, destination.Offset.XOffset)
		self.assertEqual(route.End.Y - destinationBox.MinY, destination.Offset.YOffset)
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
				groups = self._Groups(canvas, layout)

				self.assertEqual(DIRECTIONS[route.SourceSide], groups[a].Ports[(edge, "source")].Direction)
				self.assertEqual(DIRECTIONS[route.DestinationSide], groups[b].Ports[(edge, "destination")].Direction)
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
		ports =  self._Groups(canvas, layout)[center].Ports
		box =    layout.GetPlacement(center).BoundingBox

		self.assertEqual(["y", "nc", (third, "source")], list(ports))
		for name, placed in layout.GetPlacement(center).Ports.items():
			self.assertEqual(placed.Position.X - box.MinX, ports[name].Offset.XOffset)
			self.assertEqual(placed.Position.Y - box.MinY, ports[name].Offset.YOffset)
			self.assertEqual(DIRECTIONS[placed.Side], ports[name].Direction)

		self.assertNotIn((first, "source"), ports)
		self.assertNotIn((second, "source"), ports)
		self.assertAtPorts(layout, canvas)
		self.assertOnBorder(layout, canvas)

	def test_SelfLoop(self) -> None:
		graph =  Graph()
		vertex = Vertex(vertexID="A", graph=graph)
		loop =   vertex.EdgeToVertex(vertex)

		layout = LayeredLayout().Compute(graph)
		canvas = CanvasBuilder().Build(layout)

		self.assertEqual([(loop, "source"), (loop, "destination")], list(self._Groups(canvas, layout)[vertex].Ports))
		self.assertAtPorts(layout, canvas)
		self.assertOnBorder(layout, canvas)

	def test_Exact(self) -> None:
		"""Lines end exactly at the ports and the ports are exactly on the boxes, also for coordinates with rounding."""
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

	def test_MergeEdges(self) -> None:
		graph =  Graph()
		center = Vertex(vertexID="center", graph=graph)
		edges =  [center.EdgeToVertex(Vertex(vertexID=number, graph=graph)) for number in range(3)]

		layout = LayeredLayout(mergeEdges=True).Compute(graph)
		canvas = CanvasBuilder().Build(layout)
		ports =  self._Groups(canvas, layout)[center].Ports

		self.assertEqual([(edge, "source") for edge in edges], list(ports))
		self.assertEqual(1, len({(port.Offset.XOffset, port.Offset.YOffset) for port in ports.values()}))
		self.assertAtPorts(layout, canvas)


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
		groups = PinBuilder().Build(layout).Children[1:]

		for name in ("out", "nc"):
			port = groups[0].Ports[name]
			self.assertIsInstance(port.Marker, Rectangle)
			self.assertIs(port, port.Marker.Parent)
			self.assertEqual(Fill(RED), port.Marker.Fill)

		self.assertIsNone(groups[1].Ports[(edge, "destination")].Marker)
