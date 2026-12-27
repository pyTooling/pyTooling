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
Unit tests for :mod:`pyTooling.Graph.Layout`: the layout's data model and the selection of a neighbourhood.
"""
from pyTooling.Cartesian2D         import Point2D, BoundingBox2D
from pyTooling.Cartesian2D.Drawing import Font
from pyTooling.Graph               import Graph, Vertex
from pyTooling.Graph.Layout        import LayoutDirection, LayoutError, DuplicatePlacementError, DuplicateRouteError, \
                                          DuplicatePortPlacementError, DuplicatePortError, DuplicateGroupError, \
                                          DuplicateBorderPortError, NotInSameLayoutError, PortSide, PortConstraint, \
                                          EdgeEnd, Port, Base, BaseWithBoundingBox, VertexPlacement, PortPlacement, \
                                          EdgeRoute, EdgeLabelPlacement, GroupPlacement, BorderPortPlacement, \
                                          GraphLayout, collectNeighbourhood
from pyTooling.MetaClasses         import AbstractClassError
from pyTooling.Testing             import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


FONT = Font("monospace", 10)


class Direction(Testcase):
	def test_IsHorizontal(self) -> None:
		self.assertFalse(LayoutDirection.TopToBottom.IsHorizontal)
		self.assertFalse(LayoutDirection.BottomToTop.IsHorizontal)
		self.assertTrue(LayoutDirection.LeftToRight.IsHorizontal)
		self.assertTrue(LayoutDirection.RightToLeft.IsHorizontal)


class Ports(Testcase):
	def test_Port(self) -> None:
		port = Port(PortSide.West)

		self.assertIs(PortSide.West, port.Side)
		self.assertIsNone(port.Order)
		self.assertIsNone(port.Offset)
		self.assertIs(PortConstraint.FixedSide, port.Constraint)
		self.assertEqual("<Port West>", repr(port))

	def test_Port_Order(self) -> None:
		port = Port(PortSide.East, order=2)

		self.assertEqual(2, port.Order)
		self.assertIsNone(port.Offset)
		self.assertIs(PortConstraint.FixedOrder, port.Constraint)
		self.assertEqual("<Port East order=2>", repr(port))

	def test_Port_Offset(self) -> None:
		port = Port(PortSide.North, offset=12.5)

		self.assertIsNone(port.Order)
		self.assertEqual(12.5, port.Offset)
		self.assertIs(PortConstraint.FixedPosition, port.Constraint)
		self.assertEqual("<Port North offset=12.5>", repr(port))

	def test_Port_Label(self) -> None:
		port = Port(PortSide.West, order=1, label="clk")

		self.assertEqual("clk", port.Label)
		self.assertIs(PortConstraint.FixedOrder, port.Constraint)
		self.assertEqual("<Port West order=1 label='clk'>", repr(port))
		self.assertIsNone(Port(PortSide.West).Label)
		self.assertEqual("<Port East label='q'>", repr(Port(PortSide.East, label="q")))
		self.assertEqual("<Port South offset=4 label='en'>", repr(Port(PortSide.South, offset=4, label="en")))

	def test_Port_Parameters(self) -> None:
		for arguments, keywords, exceptionType, message in (
			((None, ),          {},                        ValueError, "Parameter 'side' is None."),
			(("West", ),        {},                        TypeError,  "Parameter 'side' is not of type 'PortSide'."),
			((PortSide.West, ), {"order": 1.0},            TypeError,  "Parameter 'order' is not of type 'int'."),
			((PortSide.West, ), {"order": -1},             ValueError, "Parameter 'order' is negative."),
			((PortSide.West, ), {"offset": "1"},           TypeError,  "Parameter 'offset' is not of type 'float' or 'int'."),
			((PortSide.West, ), {"offset": -1},            ValueError, "Parameter 'offset' is negative."),
			((PortSide.West, ), {"order": 1, "offset": 2}, ValueError, "Parameters 'order' and 'offset' are both given."),
			((PortSide.West, ), {"label": 1},              TypeError,  "Parameter 'label' is not of type 'str'."),
			((PortSide.West, ), {"label": ""},             ValueError, "Parameter 'label' is empty."),
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					Port(*arguments, **keywords)
				self.assertEqual(message, str(context.exception))


class VertexPlacements(Testcase):
	def test_Placement(self) -> None:
		graph =     Graph()
		vertex =    Vertex(vertexID="A", graph=graph)
		layout =    GraphLayout(graph, LayoutDirection.TopToBottom, FONT, 8)
		placement = VertexPlacement(vertex, "A", BoundingBox2D(10, 20, 30, 60), 2, 1, parent=layout)

		self.assertIs(layout, placement.Parent)
		self.assertIs(vertex, placement.Vertex)
		self.assertEqual("A", placement.Label)
		self.assertEqual(BoundingBox2D(10, 20, 30, 60), placement.BoundingBox)
		self.assertEqual((20, 40), (placement.Center.X, placement.Center.Y))
		self.assertEqual(2, placement.Rank)
		self.assertEqual(1, placement.Order)
		self.assertIsNone(placement.Header)
		self.assertIsNone(placement.Ports)
		self.assertIs(placement, layout.GetPlacement(vertex))
		self.assertTrue(layout.ContainsVertex(vertex))
		self.assertEqual(1, layout.PlacementCount)
		self.assertEqual(3, layout.RankCount)
		self.assertEqual("<VertexPlacement 'A' rank=2 order=1 BoundingBox2D(10, 20, 30, 60)>", repr(placement))

	def test_Placement_Header(self) -> None:
		box = BoundingBox2D(0, 0, 20, 30)

		self.assertEqual(18, VertexPlacement(Vertex(), "A", box, 0, 0, header=18).Header)
		self.assertEqual(30, VertexPlacement(Vertex(), "A", box, 0, 0, header=30).Header)
		for header in (0, -1, 30.5):
			with self.subTest(header=header):
				with self.assertRaises(ValueError) as context:
					VertexPlacement(Vertex(), "A", box, 0, 0, header=header)
				self.assertEqual("Parameter 'header' isn't positive or exceeds the box' height.", str(context.exception))
				self.assertListEqual([f"Got value '{header}'.", "Got height '30' of the box."], context.exception.__notes__)

		with self.assertRaises(TypeError) as context:
			VertexPlacement(Vertex(), "A", box, 0, 0, header="18")
		self.assertEqual("Parameter 'header' is not of type 'float' or 'int'.", str(context.exception))

	def test_Placement_NoParent(self) -> None:
		placement = VertexPlacement(Vertex(), "", BoundingBox2D(0, 0, 1, 1), 0, 0)

		self.assertIsNone(placement.Parent)

	def test_Placement_Duplicate(self) -> None:
		graph =  Graph()
		vertex = Vertex(graph=graph)
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, FONT, 8)
		VertexPlacement(vertex, "", BoundingBox2D(0, 0, 1, 1), 0, 0, parent=layout)

		with self.assertRaises(DuplicatePlacementError) as context:
			VertexPlacement(vertex, "", BoundingBox2D(0, 0, 1, 1), 0, 1, parent=layout)
		self.assertEqual("Vertex is placed in this layout already.", str(context.exception))

	def test_Placement_Parameters(self) -> None:
		vertex = Vertex()
		box =    BoundingBox2D(0, 0, 1, 1)
		for arguments, exceptionType, message in (
			((None,   "",   box,  0,    0),    ValueError, "Parameter 'vertex' is None."),
			(("v",    "",   box,  0,    0),    TypeError,  "Parameter 'vertex' is not of type 'Vertex'."),
			((vertex, None, box,  0,    0),    ValueError, "Parameter 'label' is None."),
			((vertex, 1,    box,  0,    0),    TypeError,  "Parameter 'label' is not of type 'str'."),
			((vertex, "",   None, 0,    0),    ValueError, "Parameter 'boundingBox' is None."),
			((vertex, "",   1,    0,    0),    TypeError,  "Parameter 'boundingBox' is not of type 'BoundingBox2D'."),
			((vertex, "",   box,  None, 0),    ValueError, "Parameter 'rank' is None."),
			((vertex, "",   box,  0.5,  0),    TypeError,  "Parameter 'rank' is not of type 'int'."),
			((vertex, "",   box,  -1,   0),    ValueError, "Parameter 'rank' is negative."),
			((vertex, "",   box,  0,    None), ValueError, "Parameter 'order' is None."),
			((vertex, "",   box,  0,    "0"),  TypeError,  "Parameter 'order' is not of type 'int'."),
			((vertex, "",   box,  0,    -1),   ValueError, "Parameter 'order' is negative."),
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					VertexPlacement(*arguments)
				self.assertEqual(message, str(context.exception))

		with self.assertRaises(TypeError) as context:
			VertexPlacement(vertex, "", box, 0, 0, parent=Graph())
		self.assertEqual("Parameter 'parent' is not of type 'GraphLayout'.", str(context.exception))


class NamedPort(Testcase):
	def test_NamedPort(self) -> None:
		placement = VertexPlacement(Vertex(), "", BoundingBox2D(0, 0, 20, 10), 0, 0)
		position =  Point2D(20, 4)
		port =      PortPlacement("out", PortSide.East, position, parent=placement)

		self.assertIs(placement, port.Parent)
		self.assertEqual("out", port.Name)
		self.assertIs(PortSide.East, port.Side)
		self.assertIs(position, port.Position)
		self.assertEqual({"out": port}, placement.Ports)
		self.assertIsNone(port.Label)
		self.assertIsNone(port.LabelBoundingBox)
		self.assertEqual("<PortPlacement 'out' East Point2D(20, 4)>", repr(port))

	def test_NamedPort_Label(self) -> None:
		placement = VertexPlacement(Vertex(), "", BoundingBox2D(0, 0, 20, 10), 0, 0)
		labelBox =  BoundingBox2D(10, 0, 16, 10)
		position =  Point2D(20, 5)
		port =      PortPlacement("out", PortSide.East, position, label="q", labelBoundingBox=labelBox, parent=placement)

		self.assertEqual("q", port.Label)
		self.assertIs(labelBox, port.LabelBoundingBox)
		self.assertEqual("<PortPlacement 'out' East Point2D(20, 5) label='q'>", repr(port))

	def test_NamedPort_NoParent(self) -> None:
		port = PortPlacement(0, PortSide.North, Point2D(0, 0))

		self.assertIsNone(port.Parent)

	def test_NamedPort_Duplicate(self) -> None:
		placement = VertexPlacement(Vertex(), "", BoundingBox2D(0, 0, 20, 10), 0, 0)
		PortPlacement("out", PortSide.East, Point2D(20, 4), parent=placement)

		with self.assertRaises(DuplicatePortPlacementError) as context:
			PortPlacement("out", PortSide.West, Point2D(0, 4), parent=placement)
		self.assertEqual("Port is placed at this vertex already.", str(context.exception))

	def test_DuplicatePortError(self) -> None:
		"""The former name of the exception is an alias until v11.0.0."""
		self.assertIs(DuplicatePortPlacementError, DuplicatePortError)

	def test_NamedPort_Parameters(self) -> None:
		point = Point2D(0, 0)
		for arguments, exceptionType, message in (
			((None,  PortSide.West, point),  ValueError, "Parameter 'name' is None."),
			((["a"], PortSide.West, point),  TypeError,  "Parameter 'name' is not hashable."),
			(("a",   None,          point),  ValueError, "Parameter 'side' is None."),
			(("a",   "West",        point),  TypeError,  "Parameter 'side' is not of type 'PortSide'."),
			(("a",   PortSide.West, None),   ValueError, "Parameter 'position' is None."),
			(("a",   PortSide.West, (0, 0)), TypeError,  "Parameter 'position' is not of type 'Point2D'."),
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					PortPlacement(*arguments)
				self.assertEqual(message, str(context.exception))

		with self.assertRaises(TypeError) as context:
			PortPlacement("a", PortSide.West, point, parent=Graph())
		self.assertEqual("Parameter 'parent' is not of type 'VertexPlacement'.", str(context.exception))

		box =       BoundingBox2D(0, 0, 6, 10)
		withLabel = "Parameter 'labelBoundingBox' is None, while parameter 'label' is given."
		noBox =     "Parameter 'labelBoundingBox' is not of type 'BoundingBox2D'."
		noLabel =   "Parameter 'labelBoundingBox' is given without parameter 'label'."
		for keywords, exceptionType, message in (
			({"label": 1,   "labelBoundingBox": box},    TypeError,  "Parameter 'label' is not of type 'str'."),
			({"label": "",  "labelBoundingBox": box},    ValueError, "Parameter 'label' is empty."),
			({"label": "a"},                             ValueError, withLabel),
			({"label": "a", "labelBoundingBox": (0, 0)}, TypeError,  noBox),
			({"labelBoundingBox": box},                  ValueError, noLabel),
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					PortPlacement("a", PortSide.West, point, **keywords)
				self.assertEqual(message, str(context.exception))


class Route(Testcase):
	def _Layout(self) -> tuple[GraphLayout, Vertex, Vertex]:
		graph =       Graph()
		source =      Vertex(vertexID="A", graph=graph)
		destination = Vertex(vertexID="B", graph=graph)
		layout =      GraphLayout(graph, LayoutDirection.TopToBottom, FONT, 8)
		VertexPlacement(source, "A", BoundingBox2D(0, 0, 10, 10), 0, 0, parent=layout)
		VertexPlacement(destination, "B", BoundingBox2D(0, 30, 10, 40), 1, 0, parent=layout)

		return layout, source, destination

	def test_Route(self) -> None:
		layout, source, destination = self._Layout()
		edge =  source.EdgeToVertex(destination)
		route = EdgeRoute(edge, (Point2D(5, 10), Point2D(8, 20), Point2D(5, 30)), parent=layout)

		self.assertIs(layout, route.Parent)
		self.assertIs(edge, route.Edge)
		self.assertEqual(3, len(route.Points))
		self.assertEqual((5, 10), (route.Start.X, route.Start.Y))
		self.assertEqual((5, 30), (route.End.X, route.End.Y))
		self.assertFalse(route.IsReversed)
		self.assertFalse(route.IsSelfLoop)
		self.assertIsNone(route.SourcePort)
		self.assertIsNone(route.DestinationPort)
		self.assertEqual([], route.Labels)
		self.assertEqual(BoundingBox2D(5, 10, 8, 30), route.BoundingBox)
		self.assertIs(route, layout.GetRoute(edge))
		self.assertEqual(1, layout.RouteCount)
		self.assertEqual(0, layout.ReversedEdgeCount)
		self.assertEqual(BoundingBox2D(0, 0, 10, 40), layout.BoundingBox)
		self.assertEqual("<EdgeRoute 'A' -> 'B' points=3>", repr(route))

	def test_Route_Reversed(self) -> None:
		layout, source, destination = self._Layout()
		edge =  destination.EdgeToVertex(source)
		route = EdgeRoute(edge, (Point2D(5, 30), Point2D(5, 10)), True, parent=layout)

		self.assertTrue(route.IsReversed)
		self.assertEqual(1, layout.ReversedEdgeCount)
		self.assertEqual("<EdgeRoute 'B' -> 'A' points=2 reversed>", repr(route))

	def test_Route_SelfLoop(self) -> None:
		layout, source, _ = self._Layout()
		edge =  source.EdgeToVertex(source)
		route = EdgeRoute(edge, (Point2D(10, 2), Point2D(15, 2), Point2D(15, 8), Point2D(10, 8)), parent=layout)

		self.assertTrue(route.IsSelfLoop)
		self.assertEqual(BoundingBox2D(0, 0, 15, 40), layout.BoundingBox)

	def test_Route_Label(self) -> None:
		layout, source, destination = self._Layout()
		route = EdgeRoute(source.EdgeToVertex(destination), (Point2D(5, 10), Point2D(5, 30)), parent=layout)
		box =   BoundingBox2D(9, 15, 27, 25)
		label = EdgeLabelPlacement("go", box, parent=route)

		self.assertIs(route, label.Parent)
		self.assertEqual("go", label.Label)
		self.assertIs(box, label.BoundingBox)
		self.assertEqual((18, 20), (label.Center.X, label.Center.Y))
		self.assertEqual([label], route.Labels)
		self.assertEqual(BoundingBox2D(5, 10, 5, 30), route.BoundingBox)
		self.assertEqual(BoundingBox2D(0, 0, 27, 40), layout.BoundingBox)
		self.assertEqual("<EdgeLabelPlacement 'go' BoundingBox2D(9, 15, 27, 25)>", repr(label))

	def test_Route_Label_Several(self) -> None:
		layout, source, destination = self._Layout()
		route =  EdgeRoute(source.EdgeToVertex(destination), (Point2D(5, 10), Point2D(5, 30)), parent=layout)
		first =  EdgeLabelPlacement("head", BoundingBox2D(9, 11, 33, 21), parent=route)
		second = EdgeLabelPlacement("tail", BoundingBox2D(-30, 19, -6, 29), parent=route)

		self.assertEqual([first, second], route.Labels)
		self.assertEqual(BoundingBox2D(-30, 0, 33, 40), layout.BoundingBox)

	def test_Route_Label_NoParent(self) -> None:
		label = EdgeLabelPlacement("go", BoundingBox2D(0, 0, 12, 10))

		self.assertIsNone(label.Parent)

	def test_Route_Label_Parameters(self) -> None:
		box = BoundingBox2D(0, 0, 12, 10)
		for arguments, message in (
			((None, box),  "Parameter 'label' is None."),
			(("",   box),  "Parameter 'label' is empty."),
			(("go", None), "Parameter 'boundingBox' is None."),
		):
			with self.subTest(message=message):
				with self.assertRaises(ValueError) as context:
					EdgeLabelPlacement(*arguments)
				self.assertEqual(message, str(context.exception))

		for arguments, message in (
			((1,    box),          "Parameter 'label' is not of type 'str'."),
			(("go", (0, 0, 1, 1)), "Parameter 'boundingBox' is not of type 'BoundingBox2D'."),
		):
			with self.subTest(message=message):
				with self.assertRaises(TypeError) as context:
					EdgeLabelPlacement(*arguments)
				self.assertEqual(message, str(context.exception))

		with self.assertRaises(TypeError) as context:
			EdgeLabelPlacement("go", box, parent=Graph())
		self.assertEqual("Parameter 'parent' is not of type 'EdgeRoute'.", str(context.exception))

	def test_Route_Duplicate(self) -> None:
		layout, source, destination = self._Layout()
		edge = source.EdgeToVertex(destination)
		EdgeRoute(edge, (Point2D(5, 10), Point2D(5, 30)), parent=layout)

		with self.assertRaises(DuplicateRouteError) as context:
			EdgeRoute(edge, (Point2D(5, 10), Point2D(5, 30)), parent=layout)
		self.assertEqual("Edge is routed in this layout already.", str(context.exception))

	def test_Route_NotPlaced(self) -> None:
		layout, source, _ = self._Layout()
		edge = source.EdgeToVertex(Vertex(graph=layout.Graph))

		with self.assertRaises(LayoutError) as context:
			EdgeRoute(edge, (Point2D(5, 10), Point2D(5, 30)), parent=layout)
		self.assertEqual("Edge connects a vertex, which isn't placed in this layout.", str(context.exception))

	def test_Route_Parameters(self) -> None:
		edge =   Vertex().EdgeToNewVertex()
		points = (Point2D(0, 0), Point2D(1, 1))
		for arguments, exceptionType, message in (
			((None, points),                ValueError, "Parameter 'edge' is None."),
			((1,    points),                TypeError,  "Parameter 'edge' is not of type 'Edge' or 'Link'."),
			((edge, None),                  ValueError, "Parameter 'points' is None."),
			((edge, 1),                     TypeError,  "Parameter 'points' is not iterable."),
			((edge, (Point2D(0, 0), None)), ValueError, "Element of parameter 'points' is None."),
			((edge, (Point2D(0, 0), 1)),    TypeError,  "Element of parameter 'points' is not of type 'Point2D'."),
			((edge, (Point2D(0, 0), )),     ValueError, "Parameter 'points' has fewer than 2 points."),
			((edge, points, None),          ValueError, "Parameter 'isReversed' is None."),
			((edge, points, 1),             TypeError,  "Parameter 'isReversed' is not of type 'bool'."),
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					EdgeRoute(*arguments)
				self.assertEqual(message, str(context.exception))

		for keywords, message in (
			({"sourceSide": "South"},      "Parameter 'sourceSide' is not of type 'PortSide'."),
			({"destinationSide": "North"}, "Parameter 'destinationSide' is not of type 'PortSide'."),
			({"sourcePort": "out"},        "Parameter 'sourcePort' is not of type 'PortPlacement'."),
			({"destinationPort": "in"},    "Parameter 'destinationPort' is not of type 'PortPlacement'."),
			({"junctions": 1},             "Parameter 'junctions' is not iterable."),
			({"junctions": [(1, 2)]},      "Element of parameter 'junctions' is not of type 'Point2D'."),
			({"parent": Graph()},          "Parameter 'parent' is not of type 'GraphLayout'."),
		):
			with self.subTest(message=message):
				with self.assertRaises(TypeError) as context:
					EdgeRoute(edge, points, **keywords)
				self.assertEqual(message, str(context.exception))

	def test_Route_Sides(self) -> None:
		edge = Vertex().EdgeToNewVertex()
		for points, sourceSide, destinationSide in (
			((Point2D(5, 10), Point2D(5, 20), Point2D(9, 20), Point2D(9, 30)), PortSide.South, PortSide.North),
			((Point2D(5, 30), Point2D(5, 20), Point2D(9, 20), Point2D(9, 10)), PortSide.North, PortSide.South),
			((Point2D(10, 5), Point2D(20, 5), Point2D(20, 9), Point2D(30, 9)), PortSide.East,  PortSide.West),
			((Point2D(30, 5), Point2D(20, 5), Point2D(20, 9), Point2D(10, 9)), PortSide.West,  PortSide.East),
			((Point2D(5, 10), Point2D(5, 10), Point2D(5, 20)),                 PortSide.South, PortSide.North),
		):
			with self.subTest(sourceSide=sourceSide.name, destinationSide=destinationSide.name):
				route = EdgeRoute(edge, points)

				self.assertIs(sourceSide, route.SourceSide)
				self.assertIs(destinationSide, route.DestinationSide)
				self.assertEqual((), route.Junctions)

	def test_Route_GivenSides(self) -> None:
		edge =     Vertex().EdgeToNewVertex()
		junction = Point2D(5, 20)
		route = EdgeRoute(
			edge,
			(Point2D(5, 10), Point2D(5, 30)),
			sourceSide=PortSide.East,
			destinationSide=PortSide.West,
			junctions=[junction]
		)

		self.assertIs(PortSide.East, route.SourceSide)
		self.assertIs(PortSide.West, route.DestinationSide)
		self.assertEqual((junction, ), route.Junctions)

	def test_Route_Ports(self) -> None:
		layout, source, destination = self._Layout()
		outputPort = PortPlacement("q", PortSide.South, Point2D(5, 10), parent=layout.GetPlacement(source))
		inputPort =  PortPlacement("d", PortSide.North, Point2D(5, 30), parent=layout.GetPlacement(destination))
		route =      EdgeRoute(
			source.EdgeToVertex(destination),
			(Point2D(5, 10), Point2D(5, 30)),
			sourcePort=outputPort,
			destinationPort=inputPort,
			parent=layout
		)

		self.assertIs(outputPort, route.SourcePort)
		self.assertIs(inputPort, route.DestinationPort)

	def test_Route_Ports_OfOtherVertex(self) -> None:
		layout, source, destination = self._Layout()
		edge =       source.EdgeToVertex(destination)
		points =     (Point2D(5, 10), Point2D(5, 30))
		outputPort = PortPlacement("q", PortSide.South, Point2D(5, 10), parent=layout.GetPlacement(source))
		inputPort =  PortPlacement("d", PortSide.North, Point2D(5, 30), parent=layout.GetPlacement(destination))

		with self.assertRaises(LayoutError) as context:
			EdgeRoute(edge, points, sourcePort=inputPort)
		self.assertEqual("Port isn't a named port of the edge's source.", str(context.exception))
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual(
			"Parameter 'sourcePort' is not a named port of the edge's source.",
			str(context.exception.__cause__)
		)
		self.assertListEqual(
			[f"Got port 'd' of placement {layout.GetPlacement(destination)!r}.", f"Expected a port of vertex {source!r}."],
			context.exception.__notes__
		)

		with self.assertRaises(LayoutError) as context:
			EdgeRoute(edge, points, destinationPort=outputPort)
		self.assertEqual("Port isn't a named port of the edge's destination.", str(context.exception))
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual(
			"Parameter 'destinationPort' is not a named port of the edge's destination.",
			str(context.exception.__cause__)
		)
		self.assertListEqual(
			[f"Got port 'q' of placement {layout.GetPlacement(source)!r}.", f"Expected a port of vertex {destination!r}."],
			context.exception.__notes__
		)

	def test_Route_Ports_NoParent(self) -> None:
		layout, source, destination = self._Layout()

		with self.assertRaises(LayoutError) as context:
			EdgeRoute(
				source.EdgeToVertex(destination),
				(Point2D(5, 10), Point2D(5, 30)),
				sourcePort=PortPlacement("q", PortSide.South, Point2D(5, 10))
			)
		self.assertEqual("Port isn't a named port of the edge's source.", str(context.exception))
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual(
			"Parameter 'sourcePort' is not a named port of the edge's source.",
			str(context.exception.__cause__)
		)
		self.assertListEqual(
			["Got port 'q' of placement None.", f"Expected a port of vertex {source!r}."],
			context.exception.__notes__
		)

	def test_Route_Ports_Sides(self) -> None:
		"""Without a given side, a route end at a named port takes the port's side, not the side its line points to."""
		layout, source, destination = self._Layout()
		outputPort = PortPlacement("q", PortSide.East, Point2D(10, 5), parent=layout.GetPlacement(source))
		inputPort =  PortPlacement("d", PortSide.West, Point2D(0, 35), parent=layout.GetPlacement(destination))
		route =      EdgeRoute(
			source.EdgeToVertex(destination),
			(Point2D(10, 5), Point2D(10, 20), Point2D(-5, 20), Point2D(-5, 35), Point2D(0, 35)),
			sourcePort=outputPort,
			destinationPort=inputPort,
			parent=layout
		)

		self.assertIs(PortSide.East, route.SourceSide)
		self.assertIs(PortSide.West, route.DestinationSide)

	def test_Route_Ports_SideDiffers(self) -> None:
		layout, source, destination = self._Layout()
		edge =       source.EdgeToVertex(destination)
		points =     (Point2D(10, 5), Point2D(10, 20), Point2D(-5, 20), Point2D(-5, 35), Point2D(0, 35))
		outputPort = PortPlacement("q", PortSide.East, Point2D(10, 5), parent=layout.GetPlacement(source))
		inputPort =  PortPlacement("d", PortSide.West, Point2D(0, 35), parent=layout.GetPlacement(destination))

		with self.assertRaises(LayoutError) as context:
			EdgeRoute(edge, points, sourceSide=PortSide.South, sourcePort=outputPort, parent=layout)
		self.assertEqual("Side at the first point of the route differs from the side of its port.", str(context.exception))
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual(
			"Parameter 'sourceSide' differs from the side of parameter 'sourcePort'.",
			str(context.exception.__cause__)
		)
		self.assertListEqual(["Got side 'South'.", "Expected side 'East' of port 'q'."], context.exception.__notes__)

		with self.assertRaises(LayoutError) as context:
			EdgeRoute(edge, points, destinationSide=PortSide.North, destinationPort=inputPort, parent=layout)
		self.assertEqual("Side at the last point of the route differs from the side of its port.", str(context.exception))
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual(
			"Parameter 'destinationSide' differs from the side of parameter 'destinationPort'.",
			str(context.exception.__cause__)
		)
		self.assertListEqual(["Got side 'North'.", "Expected side 'West' of port 'd'."], context.exception.__notes__)

	def test_Route_Ports_NotAtEnd(self) -> None:
		layout, source, destination = self._Layout()
		edge =       source.EdgeToVertex(destination)
		points =     (Point2D(5, 10), Point2D(5, 30))
		outputPort = PortPlacement("q", PortSide.East, Point2D(10, 5), parent=layout.GetPlacement(source))
		inputPort =  PortPlacement("d", PortSide.West, Point2D(0, 35), parent=layout.GetPlacement(destination))

		with self.assertRaises(LayoutError) as context:
			EdgeRoute(edge, points, sourcePort=outputPort, parent=layout)
		self.assertEqual("Port isn't at the first point of the route.", str(context.exception))
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual("Parameter 'sourcePort' is not at the first point of the route.", str(context.exception.__cause__))
		self.assertListEqual(
			["Got port 'q' at (10, 5).", "Expected the first point (5, 10)."],
			context.exception.__notes__
		)

		with self.assertRaises(LayoutError) as context:
			EdgeRoute(edge, points, destinationPort=inputPort, parent=layout)
		self.assertEqual("Port isn't at the last point of the route.", str(context.exception))
		self.assertIsInstance(context.exception.__cause__, ValueError)
		self.assertEqual(
			"Parameter 'destinationPort' is not at the last point of the route.",
			str(context.exception.__cause__)
		)
		self.assertListEqual(
			["Got port 'd' at (0, 35).", "Expected the last point (5, 30)."],
			context.exception.__notes__
		)

	def test_Route_Ports_OtherLayout(self) -> None:
		"""A route names only ports of placements in its own layout; a route without a layout, none in a layout."""
		layout, source, destination = self._Layout()
		edge =       source.EdgeToVertex(destination)
		points =     (Point2D(5, 10), Point2D(5, 30))
		other =      GraphLayout(layout.Graph, LayoutDirection.TopToBottom, FONT, 8)
		placement =  VertexPlacement(source, "A", BoundingBox2D(0, 0, 10, 10), 0, 0, parent=other)
		outputPort = PortPlacement("q", PortSide.South, Point2D(5, 10), parent=placement)
		inputPort =  PortPlacement("d", PortSide.North, Point2D(5, 30), parent=layout.GetPlacement(destination))

		with self.assertRaises(NotInSameLayoutError) as context:
			EdgeRoute(edge, points, sourcePort=outputPort, parent=layout)
		self.assertEqual(
			"Port of parameter 'sourcePort' and the route are not in the same layout.",
			str(context.exception)
		)
		self.assertListEqual(
			[f"Got port 'q' of a placement in layout {other!r}.", f"Expected a port of a placement in layout {layout!r}."],
			context.exception.__notes__
		)

		with self.assertRaises(NotInSameLayoutError) as context:
			EdgeRoute(edge, points, destinationPort=inputPort)
		self.assertEqual(
			"Port of parameter 'destinationPort' and the route are not in the same layout.",
			str(context.exception)
		)
		self.assertListEqual(
			[f"Got port 'd' of a placement in layout {layout!r}.", "Expected a port of a placement in layout None."],
			context.exception.__notes__
		)


class Group(Testcase):
	def test_Group(self) -> None:
		graph =  Graph()
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, FONT, 8)
		group =  GroupPlacement("lib/pkg", BoundingBox2D(0, 0, 50, 30), parent=layout)
		VertexPlacement(Vertex(graph=graph), "", BoundingBox2D(10, 10, 20, 20), 0, 0, parent=layout)

		self.assertIs(layout, group.Parent)
		self.assertEqual("lib/pkg", group.Path)
		self.assertEqual("pkg", group.Label)
		self.assertEqual(1, group.Depth)
		self.assertEqual(BoundingBox2D(0, 0, 50, 30), group.BoundingBox)
		self.assertEqual((group, ), layout.Groups)
		self.assertEqual(1, layout.GroupCount)
		self.assertIs(group, layout.GetGroup("lib/pkg"))
		self.assertEqual(BoundingBox2D(0, 0, 50, 30), layout.BoundingBox)
		self.assertEqual("<GroupPlacement 'lib/pkg' BoundingBox2D(0, 0, 50, 30)>", repr(group))

	def test_Group_NoParent(self) -> None:
		self.assertIsNone(GroupPlacement("lib", BoundingBox2D(0, 0, 1, 1)).Parent)

	def test_Group_Vertex(self) -> None:
		graph =  Graph()
		vertex = Vertex(graph=graph)
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, FONT, 8)
		box =    BoundingBox2D(0, 0, 50, 30)
		VertexPlacement(vertex, "Busy", box, 0, 0, parent=layout)
		group =  GroupPlacement("Busy", box, vertex=vertex, header=20, parent=layout)

		self.assertIs(vertex, group.Vertex)
		self.assertEqual(20, group.Header)
		self.assertIsNone(GroupPlacement("lib", box).Vertex)
		self.assertIsNone(GroupPlacement("lib", box).Header)
		self.assertIsNone(GroupPlacement("Busy", box, vertex=vertex).Header)

	def test_Group_Header(self) -> None:
		vertex = Vertex(graph=Graph())
		box =    BoundingBox2D(0, 10, 50, 40)

		with self.assertRaises(ValueError) as context:
			GroupPlacement("lib", box, header=20)
		self.assertEqual("Parameter 'header' is given without parameter 'vertex'.", str(context.exception))
		self.assertListEqual(["Only a group's vertex has a header with a separator."], context.exception.__notes__)

		for header in (0, -1, 30.5):
			with self.subTest(header=header):
				with self.assertRaises(ValueError) as context:
					GroupPlacement("Busy", box, vertex=vertex, header=header)
				self.assertEqual("Parameter 'header' isn't positive or exceeds the box' height.", str(context.exception))
				self.assertListEqual([f"Got value '{header}'.", "Got height '30' of the box."], context.exception.__notes__)

		self.assertEqual(30, GroupPlacement("Busy", box, vertex=vertex, header=30).Header)

	def test_Group_Vertex_NotPlaced(self) -> None:
		graph =  Graph()
		vertex = Vertex(graph=graph)
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, FONT, 8)

		with self.assertRaises(NotInSameLayoutError) as context:
			GroupPlacement("Busy", BoundingBox2D(0, 0, 50, 30), vertex=vertex, parent=layout)
		self.assertEqual(
			"Vertex of parameter 'vertex' isn't placed in the layout of parameter 'parent'.", str(context.exception)
		)
		self.assertListEqual(
			[f"Got vertex {vertex!r}.", "Create the vertex' placement first."], context.exception.__notes__
		)
		self.assertEqual(0, layout.GroupCount)

	def test_Group_Duplicate(self) -> None:
		layout = GraphLayout(Graph(), LayoutDirection.TopToBottom, FONT, 8)
		GroupPlacement("lib", BoundingBox2D(0, 0, 1, 1), parent=layout)

		with self.assertRaises(DuplicateGroupError) as context:
			GroupPlacement("lib", BoundingBox2D(0, 0, 1, 1), parent=layout)
		self.assertEqual("Group is placed in this layout already.", str(context.exception))

	def test_Group_Lookup(self) -> None:
		layout = GraphLayout(Graph(), LayoutDirection.TopToBottom, FONT, 8)

		with self.assertRaises(LayoutError) as context:
			layout.GetGroup("lib")
		self.assertEqual("Group isn't placed in this layout.", str(context.exception))

	def test_Group_Parameters(self) -> None:
		box = BoundingBox2D(0, 0, 1, 1)
		for arguments, keywords, exceptionType, message in (
			((None,  box),  {},                  ValueError, "Parameter 'path' is None."),
			((1,     box),  {},                  TypeError,  "Parameter 'path' is not of type 'str'."),
			(("",    box),  {},                  ValueError, "Parameter 'path' is empty."),
			(("lib", None), {},                  ValueError, "Parameter 'boundingBox' is None."),
			(("lib", 1),    {},                  TypeError,  "Parameter 'boundingBox' is not of type 'BoundingBox2D'."),
			(("lib", box),  {"vertex": 1},       TypeError,  "Parameter 'vertex' is not of type 'Vertex'."),
			(("lib", box),  {"header": "1"},     TypeError,  "Parameter 'header' is not of type 'float' or 'int'."),
			(("lib", box),  {"parent": Graph()}, TypeError,  "Parameter 'parent' is not of type 'GraphLayout'."),
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					GroupPlacement(*arguments, **keywords)
				self.assertEqual(message, str(context.exception))


class PlacementBase(Testcase):
	def test_Hierarchy(self) -> None:
		self.assertTrue(issubclass(BaseWithBoundingBox, Base))
		self.assertTrue(issubclass(VertexPlacement, BaseWithBoundingBox))
		self.assertTrue(issubclass(EdgeLabelPlacement, BaseWithBoundingBox))
		self.assertTrue(issubclass(GroupPlacement, BaseWithBoundingBox))
		self.assertTrue(issubclass(PortPlacement, Base))
		self.assertFalse(issubclass(PortPlacement, BaseWithBoundingBox))
		self.assertTrue(issubclass(EdgeRoute, Base))
		self.assertFalse(issubclass(EdgeRoute, BaseWithBoundingBox))
		self.assertTrue(issubclass(BorderPortPlacement, Base))
		self.assertFalse(issubclass(BorderPortPlacement, BaseWithBoundingBox))

	def test_ParentType(self) -> None:
		self.assertEqual((GraphLayout, ), VertexPlacement._PARENT_TYPE)
		self.assertEqual((VertexPlacement, ), PortPlacement._PARENT_TYPE)
		self.assertEqual((GraphLayout, ), EdgeRoute._PARENT_TYPE)
		self.assertEqual((EdgeRoute, ), EdgeLabelPlacement._PARENT_TYPE)
		self.assertEqual((GraphLayout, ), GroupPlacement._PARENT_TYPE)
		self.assertEqual((GraphLayout, ), BorderPortPlacement._PARENT_TYPE)

	def test_Abstract(self) -> None:
		with self.assertRaises(AbstractClassError) as context:
			Base()
		self.assertEqual("Class 'Base' is abstract and needs to be derived.", str(context.exception))

		with self.assertRaises(AbstractClassError) as context:
			BaseWithBoundingBox(BoundingBox2D(0, 0, 1, 1))
		self.assertEqual("Class 'BaseWithBoundingBox' is abstract and needs to be derived.", str(context.exception))

	def test_BoundingBox(self) -> None:
		box =       BoundingBox2D(10, 20, 30, 60)
		placement = VertexPlacement(Vertex(), "", box, 0, 0)
		label =     EdgeLabelPlacement("go", box)
		group =     GroupPlacement("lib", box)

		self.assertIs(box, placement.BoundingBox)
		self.assertEqual((20, 40), (placement.Center.X, placement.Center.Y))
		self.assertIs(box, label.BoundingBox)
		self.assertEqual((20, 40), (label.Center.X, label.Center.Y))
		self.assertIs(box, group.BoundingBox)
		self.assertEqual((20, 40), (group.Center.X, group.Center.Y))

	def test_Parent_Type(self) -> None:
		layout = GraphLayout(Graph(), LayoutDirection.TopToBottom, FONT, 8)
		box =    BoundingBox2D(0, 0, 1, 1)

		with self.assertRaises(TypeError) as context:
			PortPlacement("a", PortSide.West, Point2D(0, 0), parent=layout)
		self.assertEqual("Parameter 'parent' is not of type 'VertexPlacement'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			EdgeLabelPlacement("go", box, parent=layout)
		self.assertEqual("Parameter 'parent' is not of type 'EdgeRoute'.", str(context.exception))

		placement = VertexPlacement(Vertex(), "", box, 0, 0)
		with self.assertRaises(TypeError) as context:
			GroupPlacement("lib", box, parent=placement)
		self.assertEqual("Parameter 'parent' is not of type 'GraphLayout'.", str(context.exception))


class BorderPort(Testcase):
	def _Layout(self) -> tuple[GraphLayout, Vertex, Vertex]:
		"""
		Return a framed layout placing vertex ``A`` from (10, 20) to (30, 30); vertex ``B`` is left out.

		:returns: The layout, ``A`` and ``B``.
		"""
		graph =  Graph()
		a =      Vertex(vertexID="A", graph=graph)
		b =      Vertex(vertexID="B", graph=graph)
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, FONT, 8, frame=BoundingBox2D(0, 14, 40, 50))
		VertexPlacement(a, "A", BoundingBox2D(10, 20, 30, 30), 0, 0, parent=layout)

		return layout, a, b

	def test_BorderPort(self) -> None:
		layout, a, b = self._Layout()
		edge =       b.EdgeToVertex(a)
		label =      BoundingBox2D(15, 0, 25, 10)
		borderPort = BorderPortPlacement(edge, EdgeEnd.Source, "B", PortSide.North, Point2D(20, 14), label, parent=layout)
		route =      EdgeRoute(edge, (Point2D(20, 14), Point2D(20, 20)), parent=layout)

		self.assertIs(layout, borderPort.Parent)
		self.assertIs(edge, borderPort.Edge)
		self.assertIs(EdgeEnd.Source, borderPort.End)
		self.assertIs(b, borderPort.Vertex)
		self.assertEqual("B", borderPort.Label)
		self.assertIs(PortSide.North, borderPort.Side)
		self.assertEqual((20, 14), (borderPort.Position.X, borderPort.Position.Y))
		self.assertEqual(label, borderPort.LabelBoundingBox)
		self.assertEqual((borderPort, ), layout.BorderPorts)
		self.assertEqual(1, layout.BorderPortCount)
		self.assertIs(borderPort, layout.GetBorderPort(edge))
		self.assertIs(route, layout.GetRoute(edge))
		self.assertEqual(BoundingBox2D(0, 14, 40, 50), layout.Frame)
		self.assertEqual(BoundingBox2D(0, 0, 40, 50), layout.BoundingBox)
		self.assertEqual("<BorderPortPlacement 'B' North Point2D(20, 14)>", repr(borderPort))

	def test_BorderPort_Destination(self) -> None:
		layout, a, b = self._Layout()
		edge =       a.EdgeToVertex(b)
		borderPort = BorderPortPlacement(
			edge, EdgeEnd.Destination, "B", PortSide.South, Point2D(20, 50), BoundingBox2D(15, 54, 25, 64), parent=layout
		)

		self.assertIs(b, borderPort.Vertex)
		self.assertEqual(BoundingBox2D(0, 14, 40, 64), layout.BoundingBox)

	def test_BorderPort_NoParent(self) -> None:
		edge =       Vertex(graph=Graph()).EdgeToNewVertex()
		borderPort = BorderPortPlacement(
			edge, EdgeEnd.Destination, "", PortSide.South, Point2D(0, 0), BoundingBox2D(0, 0, 0, 0)
		)

		self.assertIsNone(borderPort.Parent)

	def test_BorderPort_Registration(self) -> None:
		layout, a, b = self._Layout()
		edge =  a.EdgeToVertex(b)
		label = BoundingBox2D(15, 54, 25, 64)
		BorderPortPlacement(edge, EdgeEnd.Destination, "B", PortSide.South, Point2D(20, 50), label, parent=layout)

		with self.assertRaises(DuplicateBorderPortError) as context:
			BorderPortPlacement(edge, EdgeEnd.Destination, "B", PortSide.South, Point2D(20, 50), label, parent=layout)
		self.assertEqual("Edge has a border port in this layout already.", str(context.exception))

		with self.assertRaises(LayoutError) as context:
			BorderPortPlacement(a.EdgeToVertex(b), EdgeEnd.Source, "A", PortSide.North, Point2D(20, 14), label, parent=layout)
		self.assertEqual("Vertex of a border port is placed in this layout.", str(context.exception))

		with self.assertRaises(LayoutError) as context:
			BorderPortPlacement(
				b.EdgeToNewVertex(), EdgeEnd.Destination, "C", PortSide.South, Point2D(20, 50), label, parent=layout
			)
		self.assertEqual(
			"Edge of a border port connects a vertex, which isn't placed in this layout.", str(context.exception)
		)

		unframed = GraphLayout(layout.Graph, LayoutDirection.TopToBottom, FONT, 8)
		with self.assertRaises(LayoutError) as context:
			BorderPortPlacement(edge, EdgeEnd.Destination, "B", PortSide.South, Point2D(20, 50), label, parent=unframed)
		self.assertEqual("Layout has no frame for border ports.", str(context.exception))

	def test_BorderPort_Route(self) -> None:
		"""A route needs a border port at the end at a vertex, which isn't placed."""
		layout, a, b = self._Layout()

		with self.assertRaises(LayoutError) as context:
			EdgeRoute(a.EdgeToVertex(b), (Point2D(20, 30), Point2D(20, 50)), parent=layout)
		self.assertEqual("Edge connects a vertex, which isn't placed in this layout.", str(context.exception))

	def test_BorderPort_Lookup(self) -> None:
		layout, a, b = self._Layout()
		first =    b.EdgeToVertex(a)
		second =   a.EdgeToVertex(b)
		label =    BoundingBox2D(15, 0, 25, 10)
		entering = BorderPortPlacement(first, EdgeEnd.Source, "B", PortSide.North, Point2D(20, 14), label, parent=layout)
		leaving =  BorderPortPlacement(
			second, EdgeEnd.Destination, "B", PortSide.South, Point2D(20, 50), label, parent=layout
		)

		self.assertEqual([entering, leaving], list(layout.IterateBorderPorts()))
		self.assertEqual(
			[leaving], list(layout.IterateBorderPorts(lambda borderPort: borderPort.End is EdgeEnd.Destination))
		)
		with self.assertRaises(LayoutError) as context:
			layout.GetBorderPort(a.EdgeToNewVertex())
		self.assertEqual("Edge has no border port in this layout.", str(context.exception))

	def test_BorderPort_Parameters(self) -> None:
		valid = {
			"edge":             Vertex(graph=Graph()).EdgeToNewVertex(),
			"end":              EdgeEnd.Destination,
			"label":            "B",
			"side":             PortSide.South,
			"position":         Point2D(0, 0),
			"labelBoundingBox": BoundingBox2D(0, 0, 1, 1)
		}
		for keywords, exceptionType, message in (
			({"edge": None},             ValueError, "Parameter 'edge' is None."),
			({"edge": 1},                TypeError,  "Parameter 'edge' is not of type 'Edge'."),
			({"end": None},              ValueError, "Parameter 'end' is None."),
			({"end": 1},                 TypeError,  "Parameter 'end' is not of type 'EdgeEnd'."),
			({"label": None},            ValueError, "Parameter 'label' is None."),
			({"label": 1},               TypeError,  "Parameter 'label' is not of type 'str'."),
			({"side": None},             ValueError, "Parameter 'side' is None."),
			({"side": 1},                TypeError,  "Parameter 'side' is not of type 'PortSide'."),
			({"position": None},         ValueError, "Parameter 'position' is None."),
			({"position": 1},            TypeError,  "Parameter 'position' is not of type 'Point2D'."),
			({"labelBoundingBox": None}, ValueError, "Parameter 'labelBoundingBox' is None."),
			({"labelBoundingBox": 1},    TypeError,  "Parameter 'labelBoundingBox' is not of type 'BoundingBox2D'."),
			({"parent": Graph()},        TypeError,  "Parameter 'parent' is not of type 'GraphLayout'."),
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					BorderPortPlacement(**{**valid, **keywords})
				self.assertEqual(message, str(context.exception))


class Layout(Testcase):
	def test_Empty(self) -> None:
		graph =  Graph()
		layout = GraphLayout(graph, LayoutDirection.LeftToRight, FONT, 8)

		self.assertIs(graph, layout.Graph)
		self.assertIs(LayoutDirection.LeftToRight, layout.Direction)
		self.assertIs(FONT, layout.Font)
		self.assertEqual(8, layout.ArrowLength)
		self.assertEqual((), layout.Placements)
		self.assertEqual((), layout.Routes)
		self.assertEqual((), layout.OmittedEdges)
		self.assertIsNone(layout.Frame)
		self.assertEqual((), layout.BorderPorts)
		self.assertEqual(0, layout.BorderPortCount)
		self.assertEqual(0, layout.RankCount)
		self.assertEqual(BoundingBox2D(0, 0, 0, 0), layout.BoundingBox)
		self.assertEqual("<GraphLayout LeftToRight placements=0 routes=0 ranks=0>", repr(layout))

	def test_OmittedEdges(self) -> None:
		graph =  Graph()
		edge =   Vertex(graph=graph).EdgeToNewVertex()
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, FONT, 8, [edge])

		self.assertEqual((edge, ), layout.OmittedEdges)

	def test_Lookup(self) -> None:
		graph =  Graph()
		vertex = Vertex(graph=graph)
		edge =   vertex.EdgeToNewVertex()
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, FONT, 8)

		self.assertFalse(layout.ContainsVertex(vertex))
		with self.assertRaises(LayoutError) as context:
			layout.GetPlacement(vertex)
		self.assertEqual("Vertex isn't placed in this layout.", str(context.exception))

		with self.assertRaises(LayoutError) as context:
			layout.GetRoute(edge)
		self.assertEqual("Edge isn't routed in this layout.", str(context.exception))

	def test_Iterate(self) -> None:
		graph =    Graph()
		vertices = [Vertex(vertexID=name, graph=graph) for name in "ABC"]
		layout =   GraphLayout(graph, LayoutDirection.TopToBottom, FONT, 8)
		placements = [
			VertexPlacement(vertex, vertex.ID, BoundingBox2D(0, 20 * rank, 10, 20 * rank + 10), rank, 0, parent=layout)
			for rank, vertex in enumerate(vertices)
		]
		first =  EdgeRoute(vertices[0].EdgeToVertex(vertices[1]), (Point2D(5, 10), Point2D(5, 20)), parent=layout)
		second = EdgeRoute(vertices[1].EdgeToVertex(vertices[2]), (Point2D(5, 30), Point2D(5, 40)), parent=layout)

		self.assertEqual(placements, list(layout.IteratePlacements()))
		self.assertEqual([placements[2]], list(layout.IteratePlacements(lambda placement: placement.Rank == 2)))
		self.assertEqual([first, second], list(layout.IterateRoutes()))
		self.assertEqual([second], list(layout.IterateRoutes(lambda route: route.Start.Y == 30)))

	def test_Parameters(self) -> None:
		graph = Graph()
		down =  LayoutDirection.TopToBottom
		for arguments, exceptionType, message in (
			((None,  down, FONT,   8),         ValueError, "Parameter 'graph' is None."),
			((1,     down, FONT,   8),         TypeError,  "Parameter 'graph' is not of type 'BaseGraph'."),
			((graph, None, FONT,   8),         ValueError, "Parameter 'direction' is None."),
			((graph, 1,    FONT,   8),         TypeError,  "Parameter 'direction' is not of type 'LayoutDirection'."),
			((graph, down, None,   8),         ValueError, "Parameter 'font' is None."),
			((graph, down, "mono", 8),         TypeError,  "Parameter 'font' is not of type 'Font'."),
			((graph, down, FONT,   None),      ValueError, "Parameter 'arrowLength' is None."),
			((graph, down, FONT,   "8"),       TypeError,  "Parameter 'arrowLength' is not of type 'float' or 'int'."),
			((graph, down, FONT,   0),         ValueError, "Parameter 'arrowLength' isn't positive."),
			((graph, down, FONT,   8,    1),   TypeError,  "Parameter 'omittedEdges' is not iterable."),
			(
				(graph, down, FONT,  8,    [1]),
				TypeError,
				"Element of parameter 'omittedEdges' is not of type 'Edge' or 'Link'."
			),
			((graph, down, FONT,   8,    [],  1), TypeError, "Parameter 'frame' is not of type 'BoundingBox2D'."),
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					GraphLayout(*arguments)
				self.assertEqual(message, str(context.exception))


class Neighbourhood(Testcase):
	def _Chain(self) -> list[Vertex]:
		graph =    Graph()
		vertices = [Vertex(vertexID=name, graph=graph) for name in "ABCDE"]
		for source, destination in zip(vertices, vertices[1:]):
			source.EdgeToVertex(destination)

		return vertices

	def test_Depth(self) -> None:
		a, b, c, d, e = self._Chain()

		self.assertEqual({c}, collectNeighbourhood(c, 0))
		self.assertEqual({b, c, d}, collectNeighbourhood(c, 1))
		self.assertEqual({a, b, c, d, e}, collectNeighbourhood(c, 2))
		self.assertEqual({a, b, c, d, e}, collectNeighbourhood(c, 10))

	def test_Outbound(self) -> None:
		a, b, c, d, e = self._Chain()

		self.assertEqual({c, d, e}, collectNeighbourhood(c, 2, inbound=False))

	def test_Inbound(self) -> None:
		a, b, c, d, e = self._Chain()

		self.assertEqual({a, b, c}, collectNeighbourhood(c, 2, outbound=False))

	def test_Parameters(self) -> None:
		vertex = Vertex()
		for arguments, keywords, exceptionType, message in (
			((None,   1),    {},                ValueError, "Parameter 'vertex' is None."),
			(("v",    1),    {},                TypeError,  "Parameter 'vertex' is not of type 'Vertex'."),
			((vertex, None), {},                ValueError, "Parameter 'depth' is None."),
			((vertex, 1.0),  {},                TypeError,  "Parameter 'depth' is not of type 'int'."),
			((vertex, -1),   {},                ValueError, "Parameter 'depth' is negative."),
			((vertex, 1),    {"outbound": None}, ValueError, "Parameter 'outbound' is None."),
			((vertex, 1),    {"outbound": 1},    TypeError,  "Parameter 'outbound' is not of type 'bool'."),
			((vertex, 1),    {"inbound": None},  ValueError, "Parameter 'inbound' is None."),
			((vertex, 1),    {"inbound": 1},     TypeError,  "Parameter 'inbound' is not of type 'bool'."),
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					collectNeighbourhood(*arguments, **keywords)
				self.assertEqual(message, str(context.exception))
