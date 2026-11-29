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
from pyTooling.Cartesian2D         import BoundingBox2D
from pyTooling.Cartesian2D.Drawing import Font
from pyTooling.Graph               import Graph, Vertex
from pyTooling.Graph.Layout        import LayoutDirection, LayoutError, DuplicatePlacementError, PortSide, \
                                          PortConstraint, Port, VertexPlacement, GraphLayout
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

	def test_Port_Parameters(self) -> None:
		for arguments, keywords, exceptionType, message in (
			((None, ),          {},                        ValueError, "Parameter 'side' is None."),
			(("West", ),        {},                        TypeError,  "Parameter 'side' is not of type 'PortSide'."),
			((PortSide.West, ), {"order": 1.0},            TypeError,  "Parameter 'order' is not of type 'int'."),
			((PortSide.West, ), {"order": -1},             ValueError, "Parameter 'order' is negative."),
			((PortSide.West, ), {"offset": "1"},           TypeError,  "Parameter 'offset' is not of type 'float' or 'int'."),
			((PortSide.West, ), {"offset": -1},            ValueError, "Parameter 'offset' is negative."),
			((PortSide.West, ), {"order": 1, "offset": 2}, ValueError, "Parameters 'order' and 'offset' are both given."),
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					Port(*arguments, **keywords)
				self.assertEqual(message, str(context.exception))


class Placement(Testcase):
	def test_Placement(self) -> None:
		graph =     Graph()
		vertex =    Vertex(vertexID="A", graph=graph)
		layout =    GraphLayout(graph, LayoutDirection.TopToBottom, FONT)
		placement = VertexPlacement(vertex, "A", BoundingBox2D(10, 20, 30, 60), 2, 1, parent=layout)

		self.assertIs(layout, placement.Parent)
		self.assertIs(vertex, placement.Vertex)
		self.assertEqual("A", placement.Label)
		self.assertEqual(BoundingBox2D(10, 20, 30, 60), placement.BoundingBox)
		self.assertEqual((20, 40), (placement.Center.X, placement.Center.Y))
		self.assertEqual(2, placement.Layer)
		self.assertEqual(1, placement.Order)
		self.assertIs(placement, layout.GetPlacement(vertex))
		self.assertTrue(layout.ContainsVertex(vertex))
		self.assertEqual(1, layout.PlacementCount)
		self.assertEqual(3, layout.LayerCount)
		self.assertEqual("<VertexPlacement 'A' layer=2 order=1 BoundingBox2D(10, 20, 30, 60)>", repr(placement))

	def test_Placement_NoParent(self) -> None:
		placement = VertexPlacement(Vertex(), "", BoundingBox2D(0, 0, 1, 1), 0, 0)

		self.assertIsNone(placement.Parent)

	def test_Placement_Duplicate(self) -> None:
		graph =  Graph()
		vertex = Vertex(graph=graph)
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, FONT)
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
			((vertex, "",   box,  None, 0),    ValueError, "Parameter 'layer' is None."),
			((vertex, "",   box,  0.5,  0),    TypeError,  "Parameter 'layer' is not of type 'int'."),
			((vertex, "",   box,  -1,   0),    ValueError, "Parameter 'layer' is negative."),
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


class Layout(Testcase):
	def test_Empty(self) -> None:
		graph =  Graph()
		layout = GraphLayout(graph, LayoutDirection.LeftToRight, FONT)

		self.assertIs(graph, layout.Graph)
		self.assertIs(LayoutDirection.LeftToRight, layout.Direction)
		self.assertIs(FONT, layout.Font)
		self.assertEqual((), layout.Placements)
		self.assertEqual((), layout.OmittedEdges)
		self.assertEqual(0, layout.LayerCount)
		self.assertEqual(BoundingBox2D(0, 0, 0, 0), layout.BoundingBox)
		self.assertEqual("<GraphLayout LeftToRight placements=0 layers=0>", repr(layout))

	def test_OmittedEdges(self) -> None:
		graph =  Graph()
		edge =   Vertex(graph=graph).EdgeToNewVertex()
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, FONT, [edge])

		self.assertEqual((edge, ), layout.OmittedEdges)

	def test_Lookup(self) -> None:
		graph =  Graph()
		vertex = Vertex(graph=graph)
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, FONT)

		self.assertFalse(layout.ContainsVertex(vertex))
		with self.assertRaises(LayoutError) as context:
			layout.GetPlacement(vertex)
		self.assertEqual("Vertex isn't placed in this layout.", str(context.exception))

	def test_Iterate(self) -> None:
		graph =    Graph()
		vertices = [Vertex(vertexID=name, graph=graph) for name in "ABC"]
		layout =   GraphLayout(graph, LayoutDirection.TopToBottom, FONT)
		placements = [
			VertexPlacement(vertex, vertex.ID, BoundingBox2D(0, 20 * layer, 10, 20 * layer + 10), layer, 0, parent=layout)
			for layer, vertex in enumerate(vertices)
		]

		self.assertEqual(placements, list(layout.IteratePlacements()))
		self.assertEqual([placements[2]], list(layout.IteratePlacements(lambda placement: placement.Layer == 2)))

	def test_Parameters(self) -> None:
		graph = Graph()
		down =  LayoutDirection.TopToBottom
		for arguments, exceptionType, message in (
			((None,  down, FONT),      ValueError, "Parameter 'graph' is None."),
			((1,     down, FONT),      TypeError,  "Parameter 'graph' is not of type 'BaseGraph'."),
			((graph, None, FONT),      ValueError, "Parameter 'direction' is None."),
			((graph, 1,    FONT),      TypeError,  "Parameter 'direction' is not of type 'LayoutDirection'."),
			((graph, down, None),      ValueError, "Parameter 'font' is None."),
			((graph, down, "mono"),    TypeError,  "Parameter 'font' is not of type 'Font'."),
			((graph, down, FONT, 1),   TypeError,  "Parameter 'omittedEdges' is not iterable."),
			((graph, down, FONT, [1]), TypeError,  "Element of parameter 'omittedEdges' is not of type 'Edge'."),
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					GraphLayout(*arguments)
				self.assertEqual(message, str(context.exception))
