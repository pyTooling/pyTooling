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
# Copyright 2017-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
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
Unit tests for :mod:`pyTooling.Graph`: construction, subgraphs, the element attributes (name, ID, value,
weight, key-value-pairs), the iteration methods, and the conversion of a graph into a tree.
"""
from enum     import Enum
from gc       import disable as gc_disable, enable as gc_enable, isenabled as gc_isenabled
from random   import Random
from typing   import Any, Iterable, KeysView, Optional as Nullable, List, Tuple, get_type_hints
from weakref  import ref

from pytest   import mark

from pyTooling.Decorators import readonly
from pyTooling.Graph      import Graph, BaseGraph, Subgraph, View, Vertex, BaseEdge, Edge, Link, BaseWithVertices, \
                                 Component, EdgeKind, EdgeKindType, LinkKind, LinkKindType, CycleError, \
                                 DuplicateVertexError, DuplicateEdgeError, DuplicateLinkError, GraphError, \
                                 NotInSameGraph, DestinationNotReachable, NotInDifferentSubgraphs, \
                                 EdgeNotFoundError, LinkNotFoundError, SameGraphError
from pyTooling.Platform   import CurrentPlatform
from pyTooling.Testing    import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Construction(Testcase):
	def test_Graph(self) -> None:
		graph = Graph()

		self.assertIsNone(graph.Name)
		self.assertEqual(0, graph.VertexCount)
		self.assertEqual(0, graph.EdgeCount)
		self.assertEqual(0, graph.ComponentCount)
		self.assertEqual(0, graph.SubgraphCount)
		self.assertEqual(0, graph.ViewCount)
		self.assertEqual(0, len(graph))
		self.assertEqual("<graph: unnamed graph, vertices: 0, edges: 0>", repr(graph))
		self.assertEqual("Graph: unnamed graph", str(graph))

	def test_GraphWithName(self) -> None:
		graph = Graph("myGraph")

		self.assertEqual("myGraph", graph.Name)
		self.assertEqual("<graph: 'myGraph', vertices: 0, edges: 0>", repr(graph))
		self.assertEqual("Graph: 'myGraph'", str(graph))

	def test_StandaloneVertex(self) -> None:
		root: Vertex[Nullable[Any], int, str, Any] = Vertex()

		self.assertIsNone(root.ID)
		self.assertIsNone(root.Value)
		self.assertEqual(1, root.Graph.VertexCount)
		self.assertEqual(1, root.Graph.ComponentCount)
		self.assertEqual("<vertex>", repr(root))
		self.assertEqual("<vertex>", str(root))

	def test_StandaloneEdge(self) -> None:
		vertex1 = Vertex()
		vertex2 = Vertex()

		with self.assertRaises(TypeError):
			Edge(1, vertex1)

		with self.assertRaises(TypeError):
			Edge(vertex1, 2)

		with self.assertRaises(TypeError):
			Edge(vertex1, vertex2, edgeID=[])

		with self.assertRaises(TypeError):
			Edge(vertex1, vertex2, weight="2")

		with self.assertRaises(NotInSameGraph):
			Edge(vertex1, vertex2)

	def test_StandaloneLink(self) -> None:
		vertex1 = Vertex()
		vertex2 = Vertex()

		with self.assertRaises(TypeError):
			Link(1, vertex1)

		with self.assertRaises(TypeError):
			Link(vertex1, 2)

		with self.assertRaises(TypeError):
			Link(vertex1, vertex2, linkID=[])

		with self.assertRaises(TypeError):
			Link(vertex1, vertex2, weight="2")

		with self.assertRaises(NotInSameGraph):
			Link(vertex1, vertex2)

	def test_SingleVertexForExistingGraph(self) -> None:
		graph = Graph()

		root: Vertex[Nullable[Any], int, str, Any] = Vertex(graph=graph)

		self.assertIsNone(root.ID)
		self.assertIsNone(root.Value)
		self.assertEqual(1, graph.VertexCount)
		self.assertEqual(1, graph.ComponentCount)

	def test_EdgeToVertex(self) -> None:
		graph = Graph()

		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)

		self.assertEqual(2, graph.ComponentCount)

		edge12 = vertex1.EdgeToVertex(vertex2)

		self.assertEqual(1, graph.ComponentCount)
		self.assertEqual(1, graph.EdgeCount)
		self.assertEqual(1, vertex1.EdgeCount)
		self.assertEqual(1, vertex1.OutboundEdgeCount)
		self.assertEqual(0, vertex1.InboundEdgeCount)
		self.assertEqual(1, vertex2.EdgeCount)
		self.assertEqual(0, vertex2.OutboundEdgeCount)
		self.assertEqual(1, vertex2.InboundEdgeCount)
		self.assertTupleEqual(tuple(), vertex1.InboundEdges)
		self.assertTupleEqual((edge12,), vertex1.OutboundEdges)
		self.assertTupleEqual((edge12,), vertex2.InboundEdges)
		self.assertTupleEqual(tuple(), vertex2.OutboundEdges)
		self.assertTupleEqual(tuple(), vertex1.Predecessors)
		self.assertTupleEqual((vertex2,), vertex1.Successors)
		self.assertTupleEqual((vertex1,), vertex2.Predecessors)
		self.assertTupleEqual(tuple(), vertex2.Successors)
		self.assertTrue(vertex1.HasEdgeToDestination(vertex2))
		self.assertFalse(vertex1.HasEdgeFromSource(vertex2))
		self.assertFalse(vertex2.HasEdgeToDestination(vertex1))
		self.assertTrue(vertex2.HasEdgeFromSource(vertex1))
		self.assertTrue(vertex1.IsRoot)
		self.assertFalse(vertex1.IsLeaf)
		self.assertFalse(vertex2.IsRoot)
		self.assertTrue(vertex2.IsLeaf)
		self.assertIs(vertex1, edge12.Source)
		self.assertIs(vertex2, edge12.Destination)
		self.assertIsNone(edge12.ID)
		self.assertIsNone(edge12.Value)
		# self.assertEqual("", repr(edge12))
		# self.assertEqual("", str(edge12))

	def test_EdgeFromVertex(self) -> None:
		graph = Graph()

		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)

		self.assertEqual(2, graph.ComponentCount)

		edge21 = vertex1.EdgeFromVertex(vertex2)

		self.assertEqual(1, graph.ComponentCount)
		self.assertEqual(1, graph.EdgeCount)
		self.assertEqual(1, vertex1.EdgeCount)
		self.assertEqual(0, vertex1.OutboundEdgeCount)
		self.assertEqual(1, vertex1.InboundEdgeCount)
		self.assertEqual(1, vertex2.EdgeCount)
		self.assertEqual(1, vertex2.OutboundEdgeCount)
		self.assertEqual(0, vertex2.InboundEdgeCount)
		self.assertTupleEqual((edge21,), vertex1.InboundEdges)
		self.assertTupleEqual(tuple(), vertex1.OutboundEdges)
		self.assertTupleEqual(tuple(), vertex2.InboundEdges)
		self.assertTupleEqual((edge21,), vertex2.OutboundEdges)
		self.assertTupleEqual((vertex2,), vertex1.Predecessors)
		self.assertTupleEqual(tuple(), vertex1.Successors)
		self.assertTupleEqual(tuple(), vertex2.Predecessors)
		self.assertTupleEqual((vertex1,), vertex2.Successors)
		self.assertFalse(vertex1.HasEdgeToDestination(vertex2))
		self.assertTrue(vertex1.HasEdgeFromSource(vertex2))
		self.assertTrue(vertex2.HasEdgeToDestination(vertex1))
		self.assertFalse(vertex2.HasEdgeFromSource(vertex1))
		self.assertFalse(vertex1.IsRoot)
		self.assertTrue(vertex1.IsLeaf)
		self.assertTrue(vertex2.IsRoot)
		self.assertFalse(vertex2.IsLeaf)
		self.assertIs(vertex1, edge21.Destination)
		self.assertIs(vertex2, edge21.Source)
		self.assertIsNone(edge21.ID)
		self.assertIsNone(edge21.Value)
		# self.assertEqual("", repr(edge12))
		# self.assertEqual("", str(edge12))

	def test_EdgeToNewVertex(self) -> None:
		graph = Graph()

		vertex1 = Vertex(graph=graph)

		self.assertEqual(1, graph.ComponentCount)

		edge1x = vertex1.EdgeToNewVertex()
		vertex2 = edge1x.Destination

		self.assertEqual(1, graph.ComponentCount)
		self.assertEqual(1, graph.EdgeCount)
		self.assertEqual(1, vertex1.EdgeCount)
		self.assertEqual(1, vertex1.OutboundEdgeCount)
		self.assertEqual(0, vertex1.InboundEdgeCount)
		self.assertEqual(1, vertex2.EdgeCount)
		self.assertEqual(0, vertex2.OutboundEdgeCount)
		self.assertEqual(1, vertex2.InboundEdgeCount)
		self.assertTupleEqual(tuple(), vertex1.InboundEdges)
		self.assertTupleEqual((edge1x,), vertex1.OutboundEdges)
		self.assertTupleEqual((edge1x,), vertex2.InboundEdges)
		self.assertTupleEqual(tuple(), vertex2.OutboundEdges)
		self.assertTupleEqual(tuple(), vertex1.Predecessors)
		self.assertTupleEqual((vertex2,), vertex1.Successors)
		self.assertTupleEqual((vertex1,), vertex2.Predecessors)
		self.assertTupleEqual(tuple(), vertex2.Successors)
		self.assertTrue(vertex1.HasEdgeToDestination(vertex2))
		self.assertFalse(vertex1.HasEdgeFromSource(vertex2))
		self.assertFalse(vertex2.HasEdgeToDestination(vertex1))
		self.assertTrue(vertex2.HasEdgeFromSource(vertex1))
		self.assertTrue(vertex1.IsRoot)
		self.assertFalse(vertex1.IsLeaf)
		self.assertFalse(vertex2.IsRoot)
		self.assertTrue(vertex2.IsLeaf)
		self.assertIs(vertex1, edge1x.Source)
		# self.assertIs(vertex2, edge1x.Destination)
		self.assertIsNone(edge1x.ID)
		self.assertIsNone(edge1x.Value)
		# self.assertEqual("", repr(edge12))
		# self.assertEqual("", str(edge12))

	def test_EdgeFromNewVertex(self) -> None:
		graph = Graph()

		vertex1 = Vertex(graph=graph)

		self.assertEqual(1, graph.ComponentCount)

		edgex1 = vertex1.EdgeFromNewVertex()
		vertex2 = edgex1.Source

		self.assertEqual(1, graph.ComponentCount)
		self.assertEqual(1, graph.EdgeCount)
		self.assertEqual(1, vertex1.EdgeCount)
		self.assertEqual(0, vertex1.OutboundEdgeCount)
		self.assertEqual(1, vertex1.InboundEdgeCount)
		self.assertEqual(1, vertex2.EdgeCount)
		self.assertEqual(1, vertex2.OutboundEdgeCount)
		self.assertEqual(0, vertex2.InboundEdgeCount)
		self.assertTupleEqual((edgex1,), vertex1.InboundEdges)
		self.assertTupleEqual(tuple(), vertex1.OutboundEdges)
		self.assertTupleEqual(tuple(), vertex2.InboundEdges)
		self.assertTupleEqual((edgex1,), vertex2.OutboundEdges)
		self.assertTupleEqual((vertex2,), vertex1.Predecessors)
		self.assertTupleEqual(tuple(), vertex1.Successors)
		self.assertTupleEqual(tuple(), vertex2.Predecessors)
		self.assertTupleEqual((vertex1,), vertex2.Successors)
		self.assertFalse(vertex1.HasEdgeToDestination(vertex2))
		self.assertTrue(vertex1.HasEdgeFromSource(vertex2))
		self.assertTrue(vertex2.HasEdgeToDestination(vertex1))
		self.assertFalse(vertex2.HasEdgeFromSource(vertex1))
		self.assertFalse(vertex1.IsRoot)
		self.assertTrue(vertex1.IsLeaf)
		self.assertTrue(vertex2.IsRoot)
		self.assertFalse(vertex2.IsLeaf)
		self.assertIs(vertex1, edgex1.Destination)
		# self.assertIs(vertex2, edgex1.Source)
		self.assertIsNone(edgex1.ID)
		self.assertIsNone(edgex1.Value)
		# self.assertEqual("", repr(edge12))
		# self.assertEqual("", str(edge12))

	def test_LinkToVertex(self) -> None:
		graph = Graph()
		subgraph1 = Subgraph(graph=graph)
		subgraph2 = Subgraph(graph=graph)

		vertex1 = Vertex(subgraph=subgraph1)
		vertex2 = Vertex(subgraph=subgraph2)

		self.assertEqual(2, graph.ComponentCount)

		link12 = vertex1.LinkToVertex(vertex2)

		self.assertEqual(1, graph.ComponentCount)
		self.assertEqual(0, graph.LinkCount)
		self.assertEqual(1, subgraph1.LinkCount)
		self.assertEqual(1, subgraph2.LinkCount)
		self.assertEqual(1, vertex1.LinkCount)
		self.assertEqual(1, vertex1.OutboundLinkCount)
		self.assertEqual(0, vertex1.InboundLinkCount)
		self.assertEqual(1, vertex2.LinkCount)
		self.assertEqual(0, vertex2.OutboundLinkCount)
		self.assertEqual(1, vertex2.InboundLinkCount)
		self.assertTupleEqual(tuple(), vertex1.InboundLinks)
		self.assertTupleEqual((link12,), vertex1.OutboundLinks)
		self.assertTupleEqual((link12,), vertex2.InboundLinks)
		self.assertTupleEqual(tuple(), vertex2.OutboundLinks)
		# self.assertTupleEqual(tuple(), vertex1.Predecessors)
		# self.assertTupleEqual((vertex2,), vertex1.Successors)
		# self.assertTupleEqual((vertex1,), vertex2.Predecessors)
		# self.assertTupleEqual(tuple(), vertex2.Successors)
		self.assertTrue(vertex1.HasLinkToDestination(vertex2))
		self.assertFalse(vertex1.HasLinkFromSource(vertex2))
		self.assertFalse(vertex2.HasLinkToDestination(vertex1))
		self.assertTrue(vertex2.HasLinkFromSource(vertex1))
		# self.assertTrue(vertex1.IsRoot)
		# self.assertFalse(vertex1.IsLeaf)
		# self.assertFalse(vertex2.IsRoot)
		# self.assertTrue(vertex2.IsLeaf)
		self.assertIs(vertex1, link12.Source)
		self.assertIs(vertex2, link12.Destination)
		self.assertIsNone(link12.ID)
		self.assertIsNone(link12.Value)
		# self.assertEqual("", repr(link12))
		# self.assertEqual("", str(link12))

	def test_LinkToVertex_GraphAndSubgraph(self) -> None:
		"""A link from or to a vertex of the graph itself is registered on the graph, whichever vertex creates it."""
		for linkID in (None, "l1"):
			for methodName in ("LinkToVertex", "LinkFromVertex"):
				for inGraphFirst in (True, False):
					with self.subTest(linkID=linkID, method=methodName, inGraphFirst=inGraphFirst):
						graph =    Graph()
						subgraph = Subgraph(graph, name="sub")
						vertices = [Vertex(vertexID="v1", graph=graph), Vertex(vertexID="v2", subgraph=subgraph)]
						if not inGraphFirst:
							vertices.reverse()

						link = getattr(vertices[0], methodName)(vertices[1], linkID=linkID)

						source, destination = vertices if methodName == "LinkToVertex" else reversed(vertices)
						self.assertIs(source, link.Source)
						self.assertIs(destination, link.Destination)
						self.assertTupleEqual((link, ), source.OutboundLinks)
						self.assertTupleEqual((link, ), destination.InboundLinks)
						self.assertListEqual([link], list(graph.IterateLinks()))
						self.assertEqual(0, subgraph.LinkCount)

						link.Delete()

						self.assertEqual(0, graph.LinkCount)
						self.assertEqual(0, source.LinkCount)
						self.assertEqual(0, destination.LinkCount)

	def test_Link_DuplicateID(self) -> None:
		"""A duplicate link ID is reported, and nothing is linked."""
		for methodName in ("LinkToVertex", "LinkFromVertex"):
			with self.subTest(method=methodName):
				graph =     Graph()
				subgraphs = [Subgraph(graph, name=name) for name in ("sub1", "sub2", "sub3")]
				first, second, third = (Vertex(vertexID=subgraph.Name, subgraph=subgraph) for subgraph in subgraphs)
				vertex = Vertex(vertexID="v", graph=graph)
				link =   first.LinkToVertex(second, linkID="l1")

				with self.assertRaises(DuplicateLinkError) as context:
					getattr(third, methodName)(second, linkID="l1")

				self.assertEqual("Link ID 'l1' already exists in one of the subgraphs.", str(context.exception))
				self.assertEqual("l1", context.exception.LinkID)
				self.assertEqual(0, third.LinkCount)
				self.assertListEqual([link], list(subgraphs[1].IterateLinks()))

				vertex.LinkToVertex(first, linkID="l1")
				with self.assertRaises(DuplicateLinkError) as context:
					getattr(third, methodName)(vertex, linkID="l1")

				self.assertEqual("Link ID 'l1' already exists in this graph.", str(context.exception))
				self.assertEqual(0, third.LinkCount)
				self.assertEqual(1, graph.LinkCount)

	def test_LinkFromVertex(self) -> None:
		graph = Graph()
		subgraph1 = Subgraph(graph=graph)
		subgraph2 = Subgraph(graph=graph)

		vertex1 = Vertex(subgraph=subgraph1)
		vertex2 = Vertex(subgraph=subgraph2)

		self.assertEqual(2, graph.ComponentCount)

		link21 = vertex1.LinkFromVertex(vertex2)

		self.assertEqual(1, graph.ComponentCount)
		self.assertEqual(0, graph.LinkCount)
		self.assertEqual(1, subgraph1.LinkCount)
		self.assertEqual(1, subgraph2.LinkCount)
		self.assertEqual(1, vertex1.LinkCount)
		self.assertEqual(0, vertex1.OutboundLinkCount)
		self.assertEqual(1, vertex1.InboundLinkCount)
		self.assertEqual(1, vertex2.LinkCount)
		self.assertEqual(1, vertex2.OutboundLinkCount)
		self.assertEqual(0, vertex2.InboundLinkCount)
		self.assertTupleEqual((link21,), vertex1.InboundLinks)
		self.assertTupleEqual(tuple(), vertex1.OutboundLinks)
		self.assertTupleEqual(tuple(), vertex2.InboundLinks)
		self.assertTupleEqual((link21,), vertex2.OutboundLinks)
		# self.assertTupleEqual((vertex2,), vertex1.Predecessors)
		# self.assertTupleEqual(tuple(), vertex1.Successors)
		# self.assertTupleEqual(tuple(), vertex2.Predecessors)
		# self.assertTupleEqual((vertex1,), vertex2.Successors)
		self.assertFalse(vertex1.HasLinkToDestination(vertex2))
		self.assertTrue(vertex1.HasLinkFromSource(vertex2))
		self.assertTrue(vertex2.HasLinkToDestination(vertex1))
		self.assertFalse(vertex2.HasLinkFromSource(vertex1))
		# self.assertFalse(vertex1.IsRoot)
		# self.assertTrue(vertex1.IsLeaf)
		# self.assertTrue(vertex2.IsRoot)
		# self.assertFalse(vertex2.IsLeaf)
		self.assertIs(vertex1, link21.Destination)
		self.assertIs(vertex2, link21.Source)
		self.assertIsNone(link21.ID)
		self.assertIsNone(link21.Value)
		# self.assertEqual("", repr(link12))
		# self.assertEqual("", str(link12))

	def test_Subgraph(self) -> None:
		graph = Graph()
		subgraph = Subgraph(graph=graph)

		self.assertEqual(1, graph.SubgraphCount)
		self.assertIs(graph, subgraph.Graph)
		self.assertIsNone(subgraph.Name)
		self.assertEqual(0, subgraph.VertexCount)

	def test_SubgraphWithName(self) -> None:
		graph = Graph()
		subgraph = Subgraph(name="subgraph1", graph=graph)

		self.assertEqual(1, graph.SubgraphCount)
		self.assertIs(graph, subgraph.Graph)
		self.assertEqual("subgraph1", subgraph.Name)
		self.assertEqual(0, subgraph.VertexCount)

	def test_View(self) -> None:
		graph = Graph()
		view = View(graph=graph)

		self.assertEqual(1, graph.ViewCount)
		self.assertIs(graph, view.Graph)
		self.assertIsNone(view.Name)
		self.assertEqual(0, view.VertexCount)

	def test_ViewWithName(self) -> None:
		graph = Graph()
		view = View(name="view1", graph=graph)

		self.assertEqual(1, graph.ViewCount)
		self.assertIs(graph, view.Graph)
		self.assertEqual("view1", view.Name)
		self.assertEqual(0, view.VertexCount)

	def test_SimpleTree(self) -> None:
		v1 = Vertex()
		v11 = v1.EdgeToNewVertex().Destination
		v111 = v11.EdgeToNewVertex().Destination
		v112 = v11.EdgeToNewVertex().Destination
		v12 = v1.EdgeToNewVertex().Destination
		v121 = v12.EdgeToNewVertex().Destination
		v1211 = v121.EdgeToNewVertex().Destination

		self.assertEqual(2, v1.OutboundEdgeCount)
		self.assertEqual(2, v11.OutboundEdgeCount)
		self.assertEqual(0, v111.OutboundEdgeCount)
		self.assertEqual(0, v112.OutboundEdgeCount)
		self.assertEqual(1, v12.OutboundEdgeCount)
		self.assertEqual(1, v121.OutboundEdgeCount)
		self.assertEqual(0, v1211.OutboundEdgeCount)

		self.assertEqual(7, v1.Graph.VertexCount)
		self.assertEqual(6, v1.Graph.EdgeCount)
		self.assertEqual(1, v1.Graph.ComponentCount)
		self.assertEqual(7, next(iter(v1.Graph.Components)).VertexCount)


class Components(Testcase):
	def test_Merge_SmallIntoLarge(self) -> None:
		"""An edge from a single vertex to a bigger component keeps the bigger component."""
		graph = Graph()
		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		vertex1.EdgeToVertex(vertex2)
		component = vertex1.Component

		vertex3 = Vertex(graph=graph)
		vertex3.EdgeToVertex(vertex1)

		self.assertEqual(1, graph.ComponentCount)
		self.assertIs(component, vertex3.Component)
		self.assertSetEqual({vertex1, vertex2, vertex3}, component.Vertices)

	def test_Merge_LargeIntoSmall(self) -> None:
		"""An edge from a bigger component to a single vertex keeps the bigger component."""
		graph = Graph()
		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		vertex1.EdgeToVertex(vertex2)
		component = vertex1.Component

		vertex3 = Vertex(graph=graph)
		vertex1.EdgeToVertex(vertex3)

		self.assertEqual(1, graph.ComponentCount)
		self.assertIs(component, vertex3.Component)
		self.assertSetEqual({vertex1, vertex2, vertex3}, component.Vertices)

	def test_Merge_EqualSize(self) -> None:
		"""Of two components of equal size, the source's component is kept."""
		graph = Graph()
		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		component = vertex1.Component

		vertex1.EdgeToVertex(vertex2)

		self.assertEqual(1, graph.ComponentCount)
		self.assertIs(component, vertex2.Component)
		self.assertSetEqual({vertex1, vertex2}, component.Vertices)


class Subgraphs(Testcase):
	def test_OuterVertices(self) -> None:
		graph = Graph()
		subgraph1 = Subgraph(name="subgraph1", graph=graph)

		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)

		self.assertEqual(1, graph.SubgraphCount)
		self.assertEqual(2, graph.VertexCount)
		self.assertEqual(0, subgraph1.VertexCount)

	def test_InnerVertices(self) -> None:
		graph = Graph()
		subgraph1 = Subgraph(name="subgraph1", graph=graph)

		vertex3 = Vertex(subgraph=subgraph1)
		vertex4 = Vertex(subgraph=subgraph1)

		self.assertEqual(1, graph.SubgraphCount)
		self.assertEqual(0, graph.VertexCount)
		self.assertEqual(2, subgraph1.VertexCount)

	def test_OuterAndInnerVertices(self) -> None:
		graph = Graph()
		subgraph1 = Subgraph(name="subgraph1", graph=graph)
		subgraph2 = Subgraph(name="subgraph2", graph=graph)

		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		vertex3 = Vertex(subgraph=subgraph1)
		vertex4 = Vertex(subgraph=subgraph1)
		vertex5 = Vertex(subgraph=subgraph2)
		vertex6 = Vertex(subgraph=subgraph2)

		self.assertEqual(2, graph.SubgraphCount)
		self.assertEqual(2, graph.VertexCount)
		self.assertEqual(2, subgraph1.VertexCount)
		self.assertEqual(2, subgraph2.VertexCount)

	def test_OuterEdges(self) -> None:
		graph = Graph()
		subgraph1 = Subgraph(name="subgraph1", graph=graph)

		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		vertex3 = Vertex(graph=graph)
		edge12 = vertex1.EdgeToVertex(vertex2)
		edge23 = vertex2.EdgeToVertex(vertex3)
		edge31 = vertex3.EdgeToVertex(vertex1)

		self.assertEqual(1, graph.SubgraphCount)
		self.assertEqual(3, graph.VertexCount)
		self.assertEqual(3, graph.EdgeCount)
		self.assertEqual(0, subgraph1.VertexCount)
		self.assertEqual(0, subgraph1.EdgeCount)

	def test_InnerEdges(self) -> None:
		graph = Graph()
		subgraph1 = Subgraph(name="subgraph1", graph=graph)

		vertex1 = Vertex(subgraph=subgraph1)
		vertex2 = Vertex(subgraph=subgraph1)
		vertex3 = Vertex(subgraph=subgraph1)
		edge12 = vertex1.EdgeToVertex(vertex2)
		edge23 = vertex2.EdgeToVertex(vertex3)
		edge31 = vertex3.EdgeToVertex(vertex1)

		self.assertEqual(1, graph.SubgraphCount)
		self.assertEqual(0, graph.VertexCount)
		self.assertEqual(0, graph.EdgeCount)
		self.assertEqual(3, subgraph1.VertexCount)
		self.assertEqual(3, subgraph1.EdgeCount)

	def test_OuterToInnerEdges(self) -> None:
		graph = Graph()
		subgraph1 = Subgraph(name="subgraph1", graph=graph)

		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(subgraph=subgraph1)
		with self.assertRaises(GraphError):
			edge12 = vertex1.EdgeToVertex(vertex2)

		link12 = vertex1.LinkToVertex(vertex2)

		self.assertEqual(1, graph.SubgraphCount)
		self.assertEqual(1, graph.VertexCount)
		self.assertEqual(0, graph.EdgeCount)
		self.assertEqual(1, subgraph1.VertexCount)
		self.assertEqual(1, vertex1.LinkCount)
		self.assertEqual(1, vertex1.OutboundLinkCount)
		self.assertEqual(0, vertex1.InboundLinkCount)
		self.assertEqual(1, vertex2.LinkCount)
		self.assertEqual(0, vertex2.OutboundLinkCount)
		self.assertEqual(1, vertex2.InboundLinkCount)
		self.assertTupleEqual((link12,), vertex1.OutboundLinks)
		self.assertTupleEqual(tuple(), vertex1.InboundLinks)
		self.assertTupleEqual(tuple(), vertex2.OutboundLinks)
		self.assertTupleEqual((link12,), vertex2.InboundLinks)


class Names(Testcase):
	def test_Graph_NoName(self) -> None:
		graph = Graph()

		self.assertIsNone(graph.Name)

		graph.Name = "myGraph"

		self.assertEqual("myGraph", graph.Name)

	def test_Graph_WrongName(self) -> None:
		with self.assertRaises(TypeError):
			graph = Graph(name=25)

	def test_Graph_WithName(self) -> None:
		graph = Graph(name="myGraph")

		self.assertEqual("myGraph", graph.Name)

		with self.assertRaises(TypeError):
			graph.Name = None

		with self.assertRaises(TypeError):
			graph.Name = 25


class IDs(Testcase):
	def test_VertexNoneID(self) -> None:
		graph = Graph()
		vertex = Vertex(graph=graph)

		self.assertIsNone(vertex.ID)
		with self.assertRaises(AttributeError):
			vertex.ID = 5
		self.assertIsNone(vertex.ID)

		self.assertIs(vertex, graph.GetVertexByID(None))

	def test_VertexID(self) -> None:
		graph = Graph()
		vertex = Vertex(vertexID=1, graph=graph)

		self.assertEqual(1, vertex.ID)
		self.assertIs(vertex, graph.GetVertexByID(1))

	def test_HasVertexByNoneID(self) -> None:
		graph = Graph()

		self.assertFalse(graph.ContainsVertexByID(None))

		_ = Vertex(graph=graph)
		self.assertTrue(graph.ContainsVertexByID(None))

	def test_HasVertexByID(self) -> None:
		graph = Graph()

		self.assertFalse(graph.ContainsVertexByID(1))

		_ = Vertex(vertexID=1, graph=graph)
		self.assertFalse(graph.ContainsVertexByID(None))
		self.assertFalse(graph.ContainsVertexByID(0))
		self.assertTrue(graph.ContainsVertexByID(1))

	def test_GetVertexByNoneID(self) -> None:
		graph = Graph()

		with self.assertRaises(KeyError):
			_ = graph.GetVertexByID(None)

		vertex = Vertex(graph=graph)
		self.assertIs(vertex, graph.GetVertexByID(None))

		vertex = Vertex(graph=graph)
		with self.assertRaises(KeyError):
			_ = graph.GetVertexByID(None)

	def test_GetVertexByID(self) -> None:
		graph = Graph()

		with self.assertRaises(KeyError):
			_ = graph.GetVertexByID(1)

		vertex = Vertex(vertexID=1, graph=graph)
		self.assertIs(vertex, graph.GetVertexByID(1))

		with self.assertRaises(DuplicateVertexError):
			_ = Vertex(vertexID=1, graph=graph)


class Values(Testcase):
	def test_VertexNoneValue(self) -> None:
		graph = Graph()
		vertex = Vertex(graph=graph)

		self.assertIsNone(vertex.Value)

		vertex.Value = 5

		self.assertEqual(5, vertex.Value)
		self.assertIs(vertex, graph.GetVertexByValue(5))

	def test_VertexValue(self) -> None:
		graph = Graph()
		vertex = Vertex(value=1, graph=graph)

		self.assertEqual(1, vertex.Value)

		vertex.Value = None

		self.assertIsNone(vertex.Value)
		self.assertIs(vertex, graph.GetVertexByValue(None))

	def test_HasVertexByNoneValue(self) -> None:
		graph = Graph()

		self.assertFalse(graph.ContainsVertexByValue(None))

		_ = Vertex(graph=graph)
		self.assertTrue(graph.ContainsVertexByValue(None))

	def test_HasVertexByValue(self) -> None:
		graph = Graph()

		self.assertFalse(graph.ContainsVertexByValue(1))

		vertex = Vertex(value=1, graph=graph)
		self.assertFalse(graph.ContainsVertexByValue(None))
		self.assertFalse(graph.ContainsVertexByValue(0))
		self.assertTrue(graph.ContainsVertexByValue(1))

		vertex.Value = None
		self.assertTrue(graph.ContainsVertexByValue(None))
		self.assertFalse(graph.ContainsVertexByValue(1))

	def test_GetVertexByNoneValue(self) -> None:
		graph = Graph()

		with self.assertRaises(KeyError):
			_ = graph.GetVertexByValue(None)

		vertex = Vertex(graph=graph)
		self.assertIs(vertex, graph.GetVertexByValue(None))

		vertex = Vertex(graph=graph)
		with self.assertRaises(KeyError):
			_ = graph.GetVertexByValue(None)

	def test_GetVertexByValue(self) -> None:
		graph = Graph()

		with self.assertRaises(KeyError):
			_ = graph.GetVertexByValue(1)

		vertex = Vertex(value=1, graph=graph)
		self.assertIs(vertex, graph.GetVertexByValue(1))

		vertex = Vertex(value=1, graph=graph)
		with self.assertRaises(KeyError):
			_ = graph.GetVertexByValue(1)

	def test_EdgeNoneValue(self) -> None:
		graph = Graph()
		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		edge12 = vertex1.EdgeToVertex(vertex2)

		self.assertIsNone(edge12.Value)

		edge12.Value = 5

		self.assertEqual(5, edge12.Value)

	def test_EdgeValue(self) -> None:
		graph = Graph()
		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		edge12 = vertex1.EdgeToVertex(vertex2, edgeValue=3)

		self.assertEqual(3, edge12.Value)

		edge12.Value = None

		self.assertIsNone(edge12.Value)


class Weights(Testcase):
	def test_VertexNoneWeight(self) -> None:
		graph = Graph()
		vertex = Vertex(graph=graph)

		self.assertIsNone(vertex.Weight)

		vertex.Weight = 5

		self.assertEqual(5, vertex.Weight)

	def test_VertexWeight(self) -> None:
		graph = Graph()
		vertex = Vertex(weight=1, graph=graph)

		self.assertEqual(1, vertex.Weight)

		vertex.Weight = None

		self.assertIsNone(vertex.Weight)

	def test_EdgeNoneWeight(self) -> None:
		graph = Graph()
		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		edge12 = vertex1.EdgeToVertex(vertex2)

		self.assertIsNone(edge12.Weight)

		edge12.Weight = 5

		self.assertEqual(5, edge12.Weight)

	def test_EdgeWeight(self) -> None:
		graph = Graph()
		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		edge12 = vertex1.EdgeToVertex(vertex2, edgeWeight=3)

		self.assertEqual(3, edge12.Weight)

		edge12.Weight = None

		self.assertIsNone(edge12.Weight)


class Dicts(Testcase):
	def test_GraphDict(self) -> None:
		graph = Graph()

		self.assertEqual(0, len(graph))

		graph["key"] = 2

		self.assertEqual(2, graph["key"])
		self.assertEqual(1, len(graph))
		self.assertIn("key", graph)

		del graph["key"]

		self.assertNotIn("key", graph)
		self.assertEqual(0, len(graph))
		with self.assertRaises(KeyError):
			_ = graph["key"]

	def test_SubgraphDict(self) -> None:
		graph = Graph()
		subgraph = Subgraph(graph=graph)

		self.assertEqual(0, len(subgraph))

		subgraph["key"] = 2

		self.assertEqual(2, subgraph["key"])
		self.assertEqual(1, len(subgraph))
		self.assertIn("key", subgraph)

		del subgraph["key"]

		self.assertNotIn("key", subgraph)
		self.assertEqual(0, len(subgraph))
		with self.assertRaises(KeyError):
			_ = subgraph["key"]

	def test_ViewDict(self) -> None:
		graph = Graph()
		view = View(graph=graph)

		self.assertEqual(0, len(view))

		view["key"] = 2

		self.assertEqual(2, view["key"])
		self.assertEqual(1, len(view))
		self.assertIn("key", view)

		del view["key"]

		self.assertNotIn("key", view)
		self.assertEqual(0, len(view))
		with self.assertRaises(KeyError):
			_ = view["key"]

	def test_ComponentDict(self) -> None:
		graph = Graph()
		component = Vertex(graph=graph).Component

		self.assertEqual(0, len(component))

		component["key"] = 2

		self.assertEqual(2, component["key"])
		self.assertEqual(1, len(component))
		self.assertIn("key", component)

		del component["key"]

		self.assertNotIn("key", component)
		self.assertEqual(0, len(component))
		with self.assertRaises(KeyError):
			_ = component["key"]

	def test_VertexDict(self) -> None:
		graph = Graph()
		vertex = Vertex(graph=graph)

		self.assertEqual(0, len(vertex))

		vertex["key"] = 2

		self.assertEqual(2, vertex["key"])
		self.assertEqual(1, len(vertex))
		self.assertIn("key", vertex)

		del vertex["key"]

		self.assertNotIn("key", vertex)
		self.assertEqual(0, len(vertex))
		with self.assertRaises(KeyError):
			_ = vertex["key"]

	def test_EdgeDict(self) -> None:
		graph = Graph()
		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		edge12 = vertex1.EdgeToVertex(vertex2)

		self.assertEqual(0, len(edge12))

		edge12["key"] = 2

		self.assertEqual(2, edge12["key"])
		self.assertEqual(1, len(edge12))
		self.assertIn("key", edge12)

		del edge12["key"]

		self.assertNotIn("key", edge12)
		self.assertEqual(0, len(edge12))
		with self.assertRaises(KeyError):
			_ = edge12["key"]


class EdgesAndLinks(Testcase):
	def test_EdgeToVertex(self) -> None:
		graph = Graph()
		subgraph = Subgraph(graph=graph)
		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		vertex3 = Vertex(subgraph=subgraph)
		vertex4 = Vertex(subgraph=subgraph)

		edge12 = vertex1.EdgeToVertex(vertex2)
		edge34 = vertex3.EdgeToVertex(vertex4)
		self.assertEqual(vertex1, edge12.Source)
		self.assertEqual(vertex2, edge12.Destination)
		self.assertEqual(vertex3, edge34.Source)
		self.assertEqual(vertex4, edge34.Destination)

	def test_EdgeToVertexWithID(self) -> None:
		graph = Graph()
		subgraph = Subgraph(graph=graph)
		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		vertex3 = Vertex(subgraph=subgraph)
		vertex4 = Vertex(subgraph=subgraph)

		edge12 = vertex1.EdgeToVertex(vertex2, edgeID=1)
		edge34 = vertex3.EdgeToVertex(vertex4, edgeID=2)
		self.assertEqual(vertex1, edge12.Source)
		self.assertEqual(vertex2, edge12.Destination)
		self.assertEqual(1, edge12.ID)
		self.assertEqual(vertex3, edge34.Source)
		self.assertEqual(vertex4, edge34.Destination)
		self.assertEqual(2, edge34.ID)

	def test_DuplicateEdgeID(self) -> None:
		graph = Graph()
		subgraph = Subgraph(graph=graph)
		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		vertex3 = Vertex(subgraph=subgraph)
		vertex4 = Vertex(subgraph=subgraph)

		vertex1.EdgeToVertex(vertex2, edgeID=1)
		vertex3.EdgeToVertex(vertex4, edgeID=1)

		with self.assertRaises(DuplicateEdgeError):
			vertex2.EdgeToVertex(vertex1, edgeID=1)

		with self.assertRaises(DuplicateEdgeError):
			vertex4.EdgeToVertex(vertex3, edgeID=1)

		with self.assertRaises(DuplicateEdgeError):
			vertex1.EdgeFromVertex(vertex2, edgeID=1)

		with self.assertRaises(DuplicateEdgeError):
			vertex3.EdgeFromVertex(vertex4, edgeID=1)

	def test_EdgeToVertexWithValue(self) -> None:
		graph = Graph()
		subgraph = Subgraph(graph=graph)
		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		vertex3 = Vertex(subgraph=subgraph)
		vertex4 = Vertex(subgraph=subgraph)

		edge12 = vertex1.EdgeToVertex(vertex2, edgeValue=1)
		edge34 = vertex3.EdgeToVertex(vertex4, edgeValue=2)
		self.assertEqual(vertex1, edge12.Source)
		self.assertEqual(vertex2, edge12.Destination)
		self.assertEqual(1, edge12.Value)
		self.assertEqual(vertex3, edge34.Source)
		self.assertEqual(vertex4, edge34.Destination)
		self.assertEqual(2, edge34.Value)

	def test_EdgeToVertexWithWeight(self) -> None:
		graph = Graph()
		subgraph = Subgraph(graph=graph)
		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		vertex3 = Vertex(subgraph=subgraph)
		vertex4 = Vertex(subgraph=subgraph)

		edge12 = vertex1.EdgeToVertex(vertex2, edgeWeight=1)
		edge34 = vertex3.EdgeToVertex(vertex4, edgeWeight=2)
		self.assertEqual(vertex1, edge12.Source)
		self.assertEqual(vertex2, edge12.Destination)
		self.assertEqual(1, edge12.Weight)
		self.assertEqual(vertex3, edge34.Source)
		self.assertEqual(vertex4, edge34.Destination)
		self.assertEqual(2, edge34.Weight)

	def test_EdgeFromVertex(self) -> None:
		graph = Graph()
		subgraph = Subgraph(graph=graph)
		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		vertex3 = Vertex(subgraph=subgraph)
		vertex4 = Vertex(subgraph=subgraph)

		edge12 = vertex2.EdgeFromVertex(vertex1)
		edge34 = vertex4.EdgeFromVertex(vertex3)
		self.assertEqual(vertex1, edge12.Source)
		self.assertEqual(vertex2, edge12.Destination)
		self.assertEqual(vertex3, edge34.Source)
		self.assertEqual(vertex4, edge34.Destination)

	def test_EdgeFromVertexWithID(self) -> None:
		graph = Graph()
		subgraph = Subgraph(graph=graph)
		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		vertex3 = Vertex(subgraph=subgraph)
		vertex4 = Vertex(subgraph=subgraph)

		edge12 = vertex2.EdgeFromVertex(vertex1, edgeID=1)
		edge34 = vertex4.EdgeFromVertex(vertex3, edgeID=2)
		self.assertEqual(vertex1, edge12.Source)
		self.assertEqual(vertex2, edge12.Destination)
		self.assertEqual(1, edge12.ID)
		self.assertEqual(vertex3, edge34.Source)
		self.assertEqual(vertex4, edge34.Destination)
		self.assertEqual(2, edge34.ID)

	def test_EdgeFromVertexWithValue(self) -> None:
		graph = Graph()
		subgraph = Subgraph(graph=graph)
		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		vertex3 = Vertex(subgraph=subgraph)
		vertex4 = Vertex(subgraph=subgraph)

		edge12 = vertex2.EdgeFromVertex(vertex1, edgeValue=1)
		edge34 = vertex4.EdgeFromVertex(vertex3, edgeValue=2)
		self.assertEqual(vertex1, edge12.Source)
		self.assertEqual(vertex2, edge12.Destination)
		self.assertEqual(1, edge12.Value)
		self.assertEqual(vertex3, edge34.Source)
		self.assertEqual(vertex4, edge34.Destination)
		self.assertEqual(2, edge34.Value)

	def test_EdgeFromVertexWithWeight(self) -> None:
		graph = Graph()
		subgraph = Subgraph(graph=graph)
		vertex1 = Vertex(graph=graph)
		vertex2 = Vertex(graph=graph)
		vertex3 = Vertex(subgraph=subgraph)
		vertex4 = Vertex(subgraph=subgraph)

		edge12 = vertex2.EdgeFromVertex(vertex1, edgeWeight=1)
		edge34 = vertex4.EdgeFromVertex(vertex3, edgeWeight=2)
		self.assertEqual(vertex1, edge12.Source)
		self.assertEqual(vertex2, edge12.Destination)
		self.assertEqual(1, edge12.Weight)
		self.assertEqual(vertex3, edge34.Source)
		self.assertEqual(vertex4, edge34.Destination)
		self.assertEqual(2, edge34.Weight)

	def test_EdgeAcrossSubgraphBoundary(self) -> None:
		"""An edge can only connect vertices within the same graph or subgraph."""
		graph = Graph()
		subgraph = Subgraph(graph=graph)
		vertex1 = Vertex(vertexID=1, graph=graph)
		vertex2 = Vertex(vertexID=2, subgraph=subgraph)

		for methodName in ("EdgeToVertex", "EdgeFromVertex"):
			with self.subTest(method=methodName):
				with self.assertRaises(NotInSameGraph) as context:
					_ = getattr(vertex1, methodName)(vertex2)

				self.assertIn("are not in the same graph or subgraph", str(context.exception))

	def test_LinkWithinSameSubgraph(self) -> None:
		"""A link can only connect vertices across subgraph boundaries."""
		graph = Graph()
		subgraph = Subgraph(graph=graph)
		vertex1 = Vertex(vertexID=1, subgraph=subgraph)
		vertex2 = Vertex(vertexID=2, subgraph=subgraph)

		for methodName in ("LinkToVertex", "LinkFromVertex"):
			with self.subTest(method=methodName):
				with self.assertRaises(NotInDifferentSubgraphs) as context:
					_ = getattr(vertex1, methodName)(vertex2)

				self.assertIn("are in the same subgraph", str(context.exception))


class Iterate(Testcase):
	class TestGraph:
		_vertexCount: int
		_edgeCount:   int
		_edges:       List[Tuple[int, int, int]]

		def __init__(self, edges: List[Tuple[int, int, int]]) -> None:
			self._vertexCount = max([max(e[0], e[1]) for e in edges]) + 1
			self._edgeCount = len(edges)
			self._edges = edges

		@readonly
		def VertexCount(self) -> int:
			return self._vertexCount

		@readonly
		def EdgeCount(self) -> int:
			return self._edgeCount

		@readonly
		def Edges(self) -> List[Tuple[int, int, int]]:
			return self._edges

	_GRAPH0 = TestGraph([
		(0, 3, 1),
		(1, 3, 2),
		(2, 0, 3), (2, 1, 4),             # root
		(3, 6, 5), (3, 7, 6),
		(4, 0, 7), (4, 3, 8), (4, 5, 9),  # root
		(5, 9, 10), (5, 10, 11),
		(6, 8, 12),
		(7, 8, 13), (7, 9, 14),
		(8, 11, 15),
		(9, 11, 16), (9, 12, 17),
		(10, 9, 18),
		# 11                                leaf
		# 12                                leaf
		(13, 14, 19),                      # root
		# 14                                leaf
	])

	_GRAPH1 = TestGraph([
		(0, 1, 0), (0, 9, 0),
		(1, 8, 0),
		(2, 8, 0),
		(3, 2, 0), (3, 4, 0), (3, 5, 0),
		(6, 5, 0),
		(7, 3, 0), (7, 6, 0), (7, 10, 0), (7, 11, 0),
		(8, 7, 0),
		(9, 1, 0), (9, 8, 0),
		(10, 9, 0), (10, 11, 0),
		(11, 7, 0),
		(12, 2, 0), (12, 8, 0),
		(13, 14, 0),
	])

	_GRAPH2 = TestGraph([
		(0, 1, 1), (0, 2, 2), (0, 3, 3),
		(1, 2, 3), (1, 10, 3),
		(2, 7, 20), (2, 8, 6),
		(3, 2, 1), (3, 4, 1),
		(4, 5, 1), (4, 7, 1),
		(5, 6, 1), (5, 7, 1),
		(6, 0, 4), (6, 3, 2), (6, 7, 5), (6, 13, 8),
		(7, 11, 6), (7, 12, 1),
		(8, 1, 5), (8, 10, 1), (8, 11, 16),
		(9, 3, 4), (9, 6, 1),
		(11, 4, 4), (11, 10, 4), (11, 14, 1),
		(13, 14, 3),
		(14, 10, 9),
	])

	_TREE0 = TestGraph([
		(0, 1, 1), (0, 2, 2), (0, 3, 3),  # root
		(1, 4, 4), (1, 5, 5),             # leaf, leaf
		# 2
		(3, 6, 6), (3, 7, 7), (3, 8, 8),  # node, leaf, leaf
		# 4
		# 5
		# 6
		# 7
		(8, 9, 9),
		(9, 10, 10),
		(10, 11, 11), (10, 12, 12), (10, 13, 13),  # leaf, leaf, leaf
	])


class IterateOnGraph(Iterate):
	def test_Roots(self) -> None:
		g = Graph()
		vList = [Vertex(value=i, graph=g) for i in range(0, self._GRAPH0.VertexCount)]

		for u, v, w in self._GRAPH0.Edges:
			vList[u].EdgeToVertex(vList[v], edgeWeight=w)

		self.assertSetEqual({2, 4, 13}, set(v.Value for v in g.IterateRoots()))
		self.assertSetEqual({2, 4},     set(v.Value for v in g.IterateRoots(predicate=lambda v: v.Value % 2 == 0)))

	def test_Leafs(self) -> None:
		g = Graph()
		vList = [Vertex(value=i, graph=g) if i % 2 == 0 else Vertex(vertexID=i, value=i, graph=g) for i in range(0, self._GRAPH0.VertexCount)]

		for u, v, w in self._GRAPH0.Edges:
			vList[u].EdgeToVertex(vList[v], edgeWeight=w)

		self.assertSetEqual({11, 12, 14}, set(v.Value for v in g.IterateLeafs()))
		self.assertSetEqual({12, 14},     set(v.Value for v in g.IterateLeafs(predicate=lambda v: v.Value % 2 == 0)))

	def test_Vertices(self) -> None:
		gID =    Graph()
		gValue = Graph()
		gMixed = Graph()
		vListID =    [Vertex(vertexID=i, value=i, graph=gID)                                                     for i in range(0, self._GRAPH0.VertexCount)]
		vListValue = [Vertex(value=i, graph=gValue)                                                              for i in range(0, self._GRAPH0.VertexCount)]
		vListMixed = [Vertex(value=i, graph=gMixed) if i % 2 == 0 else Vertex(vertexID=i, value=i, graph=gMixed) for i in range(0, self._GRAPH0.VertexCount)]

		for u, v, w in self._GRAPH0.Edges:
			vListID[u].EdgeToVertex(vListID[v], edgeWeight=w)
			vListValue[u].EdgeToVertex(vListValue[v], edgeWeight=w)
			vListMixed[u].EdgeToVertex(vListMixed[v], edgeWeight=w)

		self.assertListEqual(list(range(0, 15, 1)), [v.Value for v in gID.IterateVertices()])
		self.assertListEqual(list(range(0, 15, 2)), [v.Value for v in gID.IterateVertices(predicate=lambda v: v.Value % 2 == 0)])

		self.assertListEqual(list(range(0, 15, 1)), [v.Value for v in gValue.IterateVertices()])
		self.assertListEqual(list(range(0, 15, 2)), [v.Value for v in gValue.IterateVertices(predicate=lambda v: v.Value % 2 == 0)])

		self.assertListEqual(list(range(0, 15, 2)) + list(range(1, 15, 2)), [v.Value for v in gMixed.IterateVertices()])
		self.assertListEqual(list(range(0, 15, 2)),                         [v.Value for v in gMixed.IterateVertices(predicate=lambda v: v.Value % 2 == 0)])

	def test_Topologically(self) -> None:
		g = Graph()
		vList = [Vertex(value=i, graph=g) if i % 2 == 0 else Vertex(vertexID=i, value=i, graph=g) for i in range(0, self._GRAPH0.VertexCount)]

		for u, v, w in self._GRAPH0.Edges:
			vList[u].EdgeToVertex(vList[v], edgeWeight=w)

		self.assertListEqual([12, 14, 11, 13, 8, 9, 6, 7, 10, 3, 5, 0, 1, 4, 2], [v.Value for v in g.IterateTopologically()])
		self.assertListEqual([12, 14, 8, 6, 10, 0, 4, 2],                        [v.Value for v in g.IterateTopologically(predicate=lambda v: v.Value % 2 == 0)])
		self.assertListEqual([11, 13, 9, 7, 3, 5, 1],                            [v.Value for v in g.IterateTopologically(predicate=lambda v: v.Value % 2 == 1)])

	def test_Topologically_EmptyGraph(self) -> None:
		self.assertListEqual([], list(Graph().IterateTopologically()))

	def test_Topologically_NoLeafs(self) -> None:
		"""The error names a cycle, without the vertices leading to it."""
		g = Graph()
		a, b, c = (Vertex(vertexID=name, graph=g) for name in "ABC")
		a.EdgeToVertex(b)
		b.EdgeToVertex(c)
		c.EdgeToVertex(b)

		with self.assertRaises(CycleError) as context:
			list(g.IterateTopologically())

		self.assertEqual("Graph has no leafs. Thus, no topological sorting exists.", str(context.exception))
		self.assertTupleEqual((b, c, b), context.exception.Path)
		self.assertListEqual(
			["Cycle: <vertex: vertexID='B'> -> <vertex: vertexID='C'> -> <vertex: vertexID='B'>"],
			context.exception.__notes__
		)

	def test_Topologically_RemainingVertices(self) -> None:
		g = Graph()
		a, b, c, d = (Vertex(vertexID=name, graph=g) for name in "ABCD")
		a.EdgeToVertex(d)
		a.EdgeToVertex(b)
		b.EdgeToVertex(c)
		c.EdgeToVertex(d)
		c.EdgeToVertex(a)

		with self.assertRaises(CycleError) as context:
			list(g.IterateTopologically())

		self.assertEqual(
			"Graph has remaining vertices. Thus, the graph has at least one cycle.",
			str(context.exception)
		)
		self.assertTupleEqual((a, b, c, a), context.exception.Path)

	def test_Topologically_LongCycle(self) -> None:
		"""The note names at most 10 vertices of a cycle, the path all of them."""
		for vertexCount, end in (
			(10, "<vertex: vertexID='9'> -> <vertex: vertexID='0'>"),
			(11, "<vertex: vertexID='9'> -> ... (11 vertices)")
		):
			with self.subTest(vertexCount=vertexCount):
				g =        Graph()
				vertices = [Vertex(vertexID=i, graph=g) for i in range(vertexCount)]
				for source, destination in zip(vertices, (*vertices[1:], vertices[0])):
					source.EdgeToVertex(destination)

				with self.assertRaises(CycleError) as context:
					list(g.IterateTopologically())

				self.assertTupleEqual((*vertices, vertices[0]), context.exception.Path)
				self.assertEqual(
					"Cycle: " + "".join(f"<vertex: vertexID='{i}'> -> " for i in range(9)) + end,
					context.exception.__notes__[0]
				)

	def test_Topologically_SelfLoop(self) -> None:
		g = Graph()
		a, b = (Vertex(vertexID=name, graph=g) for name in "AB")
		a.EdgeToVertex(b)
		a.EdgeToVertex(a)

		with self.assertRaises(CycleError) as context:
			list(g.IterateTopologically())

		self.assertTupleEqual((a, a), context.exception.Path)

	def test_Edges(self) -> None:
		g = Graph()
		vList = [Vertex(value=i, graph=g) for i in range(0, self._GRAPH0.VertexCount)]

		for u, v, w in self._GRAPH0.Edges:
			vList[u].EdgeToVertex(vList[v], edgeWeight=w)
			vList[v].EdgeToVertex(vList[u], edgeWeight=self._GRAPH0.EdgeCount + w, edgeID=v * 20 + u)

		for i, edge in enumerate(g.IterateEdges()):
			if i < self._GRAPH0.EdgeCount:
				u, v, w = self._GRAPH0.Edges[i % self._GRAPH0.EdgeCount]
			else:
				v, u, w = self._GRAPH0.Edges[i % self._GRAPH0.EdgeCount]
				w += self._GRAPH0.EdgeCount

			self.assertEqual(vList[u], edge.Source)
			self.assertEqual(vList[v], edge.Destination)
			self.assertEqual(w, edge.Weight)

		for i, edge in enumerate(g.IterateEdges(predicate=lambda v: v.Weight % 2 == 0), start=1):
			self.assertEqual(i * 2, edge.Weight)


class GraphOperations(Iterate):
	def test_ReverseEdges(self) -> None:
		g = Graph()
		vList = [Vertex(value=i, graph=g) if i % 2 == 0 else Vertex(vertexID=i, value=i, graph=g) for i in range(0, self._GRAPH0.VertexCount)]

		for u, v, w in self._GRAPH0.Edges:
			if w < (self._GRAPH0.EdgeCount // 2):
				vList[u].EdgeToVertex(vList[v], edgeWeight=w)
			else:
				vList[u].EdgeToVertex(vList[v], edgeWeight=w, edgeID=w)

		g.ReverseEdges()

		for i, edge in enumerate(g.IterateEdges()):
			u, v, w = self._GRAPH0.Edges[i]

			self.assertEqual((vList[v], vList[u], w), (edge.Source, edge.Destination, edge.Weight))

		g.ReverseEdges(predicate=lambda e: e.Weight % 2 == 1)

		for i, edge in enumerate(g.IterateEdges()):
			u, v, w = self._GRAPH0.Edges[i]

			if w % 2 == 0:
				v, u = u, v

			self.assertEqual((vList[u], vList[v], w), (edge.Source, edge.Destination, edge.Weight))

	def test_RemoveEdges(self) -> None:
		g = Graph()
		vList = [Vertex(value=i, graph=g) if i % 2 == 0 else Vertex(vertexID=i, value=i, graph=g) for i in range(0, self._GRAPH0.VertexCount)]

		for u, v, w in self._GRAPH0.Edges:
			if w < (self._GRAPH0.EdgeCount // 2):
				vList[u].EdgeToVertex(vList[v], edgeWeight=w)
			else:
				vList[u].EdgeToVertex(vList[v], edgeWeight=w, edgeID=w)

		g.RemoveEdges(predicate=lambda e: e.Weight % 2 == 0)

		for i, edge in enumerate(g.IterateEdges()):
			u, v, w = self._GRAPH0.Edges[i*2]

			self.assertEqual(w, edge.Weight)
			self.assertTrue(edge.Weight % 2 == 1)

		g.RemoveEdges()

		self.assertEqual(0, g.EdgeCount)

	def test_CopyVertices(self) -> None:
		g0 = Graph()
		vList = [Vertex(value=i, graph=g0) if i % 2 == 0 else Vertex(vertexID=i, value=i, graph=g0) for i in range(0, self._GRAPH0.VertexCount)]

		for u, v, w in self._GRAPH0.Edges:
			if w < (self._GRAPH0.EdgeCount // 2):
				vList[u].EdgeToVertex(vList[v], edgeWeight=w)
			else:
				vList[u].EdgeToVertex(vList[v], edgeWeight=w, edgeID=w)

		g1 = g0.CopyVertices()
		self.assertEqual(len(g0), len(g1))
		for v0, v1 in zip(g0.IterateVertices(), g1.IterateVertices()):
			self.assertTupleEqual((v0.ID, v0.Value, len(v0)), (v1.ID, v1.Value, len(v1)))

		g2 = g0.CopyVertices(copyGraphDict=False, copyVertexDict=False)
		self.assertEqual(0, len(g2))
		for v0, v2 in zip(g0.IterateVertices(), g2.IterateVertices()):
			self.assertTupleEqual((v0.ID, v0.Value, 0), (v2.ID, v2.Value, len(v2)))

		g3 = g0.CopyVertices(predicate=lambda e: e.Value % 2 == 0)
		self.assertEqual(len(g0), len(g3))
		for v3 in g3.IterateVertices():
			self.assertTrue(v3.Value % 2 == 0)
			# self.assertEqual(len(v0), len(v3))

		g4 = g0.CopyVertices(predicate=lambda e: e.Value % 2 == 1, copyGraphDict=False, copyVertexDict=False)
		self.assertEqual(0, len(g4))
		for v4 in g4.IterateVertices():
			self.assertTrue(v4.Value % 2 == 1)
			self.assertEqual(0, len(v4))

	def test_TransitiveEdges(self) -> None:
		g = Graph()
		vList = [Vertex(vertexID=i, value=i, graph=g) for i in range(0, self._GRAPH0.VertexCount)]

		for u, v, w in self._GRAPH0.Edges:
			vList[u].EdgeToVertex(vList[v], edgeWeight=w)

		self.assertSetEqual({(4, 3), (5, 9)}, {(e.Source.Value, e.Destination.Value) for e in g.IterateTransitiveEdges()})
		self.assertEqual(self._GRAPH0.EdgeCount, g.EdgeCount)

		g.RemoveTransitiveEdges()

		self.assertEqual(self._GRAPH0.EdgeCount - 2, g.EdgeCount)
		self.assertEqual(0, len(list(g.IterateTransitiveEdges())))
		self.assertFalse(vList[4].HasEdgeToDestination(vList[3]))
		self.assertFalse(vList[5].HasEdgeToDestination(vList[9]))
		self.assertTrue(vList[4].HasEdgeToDestination(vList[0]))

	def test_TransitiveEdges_Chain(self) -> None:
		"""Every edge skipping a vertex of a chain is implied."""
		g = Graph()
		a, b, c, d = (Vertex(vertexID=name, graph=g) for name in "ABCD")
		a.EdgeToVertex(b)
		b.EdgeToVertex(c)
		c.EdgeToVertex(d)
		a.EdgeToVertex(c)
		a.EdgeToVertex(d)
		b.EdgeToVertex(d)

		g.RemoveTransitiveEdges()

		edges = {(edge.Source.ID, edge.Destination.ID) for edge in g.IterateEdges()}
		self.assertSetEqual({("A", "B"), ("B", "C"), ("C", "D")}, edges)

	def test_TransitiveEdges_Parallel(self) -> None:
		"""A second edge between the same vertices is implied by the first."""
		g = Graph()
		a = Vertex(vertexID="A", graph=g)
		b = Vertex(vertexID="B", graph=g)
		first = a.EdgeToVertex(b, edgeID=1)
		second = a.EdgeToVertex(b, edgeID=2)

		self.assertListEqual([second], list(g.IterateTransitiveEdges()))

		g.RemoveTransitiveEdges()

		self.assertListEqual([first], list(g.IterateEdges()))

	def test_TransitiveEdges_Empty(self) -> None:
		g = Graph()

		self.assertListEqual([], list(g.IterateTransitiveEdges()))

	def test_TransitiveEdges_Cycle(self) -> None:
		g = Graph()
		vList = [Vertex(vertexID=i, graph=g) for i in range(0, self._GRAPH1.VertexCount)]

		for u, v, w in self._GRAPH1.Edges:
			vList[u].EdgeToVertex(vList[v], edgeWeight=w)

		with self.assertRaises(CycleError):
			list(g.IterateTransitiveEdges())

		with self.assertRaises(CycleError):
			g.RemoveTransitiveEdges()

		self.assertEqual(self._GRAPH1.EdgeCount, g.EdgeCount)

	def test_TransitiveEdges_Lazy(self) -> None:
		"""An edge is yielded as soon as it is found, and can be removed while iterating."""
		g = Graph()
		a, b, c, d = (Vertex(vertexID=name, graph=g) for name in "ABCD")
		for u, v in ((a, b), (b, c), (c, d), (a, c), (a, d), (b, d)):
			u.EdgeToVertex(v)

		iterator = g.IterateTransitiveEdges()
		first = next(iterator)
		self.assertIn((first.Source.ID, first.Destination.ID), {("A", "C"), ("A", "D"), ("B", "D")})

		first.Delete()
		for edge in iterator:
			edge.Delete()

		edges = {(edge.Source.ID, edge.Destination.ID) for edge in g.IterateEdges()}
		self.assertSetEqual({("A", "B"), ("B", "C"), ("C", "D")}, edges)

	def test_TransitiveEdges_CycleBesideAcyclicPart(self) -> None:
		"""A cycle beside an acyclic part: edges may be yielded before the error, but nothing is removed."""
		g = Graph()
		a, b, c, d, e = (Vertex(vertexID=name, graph=g) for name in "ABCDE")
		for u, v in ((a, b), (b, c), (a, c), (d, e), (e, d), (e, a)):
			u.EdgeToVertex(v)

		with self.assertRaises(CycleError):
			list(g.IterateTransitiveEdges())

		with self.assertRaises(CycleError):
			g.RemoveTransitiveEdges()

		self.assertEqual(6, g.EdgeCount)

	def test_TransitiveEdgesWithPath(self) -> None:
		"""Every implied edge comes with the path of direct edges implying it."""
		g = Graph()
		a, b, c, d = (Vertex(vertexID=name, graph=g) for name in "ABCD")
		for u, v in ((a, b), (b, c), (c, d), (a, c), (a, d), (b, d)):
			u.EdgeToVertex(v)

		paths = {
			(edge.Source.ID, edge.Destination.ID): tuple(vertex.ID for vertex in path)
			for edge, path in g.IterateTransitiveEdgesWithPath()
		}

		self.assertDictEqual(
			{("A", "C"): ("A", "B", "C"), ("A", "D"): ("A", "B", "C", "D"), ("B", "D"): ("B", "C", "D")},
			paths
		)
		self.assertSetEqual(set(paths), {(edge.Source.ID, edge.Destination.ID) for edge in g.IterateTransitiveEdges()})

	def test_AnnotateTransitiveEdges(self) -> None:
		"""Every edge becomes direct or transitive; without a key name, no path is recorded."""
		g = Graph()
		a, b, c, d = (Vertex(vertexID=name, graph=g) for name in "ABCD")
		ab = a.EdgeToVertex(b)
		bc = b.EdgeToVertex(c)
		cd = c.EdgeToVertex(d)
		ac = a.EdgeToVertex(c)
		ad = a.EdgeToVertex(d)

		self.assertIs(EdgeKind.Default, ad.Kind)

		g.AnnotateTransitiveEdges()

		self.assertEqual(5, g.EdgeCount)
		for edge in (ab, bc, cd):
			with self.subTest(edge=(edge.Source.ID, edge.Destination.ID)):
				self.assertIs(EdgeKind.Direct, edge.Kind)

		for edge in (ac, ad):
			with self.subTest(edge=(edge.Source.ID, edge.Destination.ID)):
				self.assertIs(EdgeKind.Transitive, edge.Kind)
				self.assertNotIn("transitive.path", edge)

	def test_AnnotateTransitiveEdges_Path(self) -> None:
		"""With a key name, a transitive edge gets the path of direct edges implying it."""
		g = Graph()
		a, b, c, d = (Vertex(vertexID=name, graph=g) for name in "ABCD")
		ab = a.EdgeToVertex(b)
		b.EdgeToVertex(c)
		c.EdgeToVertex(d)
		ac = a.EdgeToVertex(c)
		ad = a.EdgeToVertex(d)

		g.AnnotateTransitiveEdges(keyName="transitive.path")

		self.assertNotIn("transitive.path", ab)
		self.assertTupleEqual((a, b, c), ac["transitive.path"])
		self.assertTupleEqual((a, b, c, d), ad["transitive.path"])

	def test_AnnotateTransitiveEdges_Parallel(self) -> None:
		"""A second edge between the same vertices is implied by the first, which is its path."""
		g = Graph()
		a = Vertex(vertexID="A", graph=g)
		b = Vertex(vertexID="B", graph=g)
		first = a.EdgeToVertex(b, edgeID=1)
		second = a.EdgeToVertex(b, edgeID=2)

		g.AnnotateTransitiveEdges(keyName="transitive.path")

		self.assertIs(EdgeKind.Direct, first.Kind)
		self.assertIs(EdgeKind.Transitive, second.Kind)
		self.assertTupleEqual((a, b), second["transitive.path"])

	def test_AnnotateTransitiveEdges_Again(self) -> None:
		"""Annotating again reflects the graph's current edges, and removes a path that no longer applies."""
		g = Graph()
		a, b, c = (Vertex(vertexID=name, graph=g) for name in "ABC")
		ab = a.EdgeToVertex(b)
		bc = b.EdgeToVertex(c)
		ac = a.EdgeToVertex(c)

		g.AnnotateTransitiveEdges(keyName="transitive.path")
		self.assertIs(EdgeKind.Transitive, ac.Kind)

		bc.Delete()
		g.AnnotateTransitiveEdges(keyName="transitive.path")

		self.assertIs(EdgeKind.Direct, ab.Kind)
		self.assertIs(EdgeKind.Direct, ac.Kind)
		self.assertNotIn("transitive.path", ac)

	def test_AnnotateTransitiveEdges_Subgraph(self) -> None:
		"""A subgraph is annotated on its own."""
		g = Graph()
		subgraph = Subgraph(g, name="sub")
		a, b, c = (Vertex(vertexID=name, subgraph=subgraph) for name in "ABC")
		a.EdgeToVertex(b)
		b.EdgeToVertex(c)
		ac = a.EdgeToVertex(c)

		g.AnnotateTransitiveEdges()
		self.assertIs(EdgeKind.Default, ac.Kind)

		subgraph.AnnotateTransitiveEdges(keyName="transitive.path")
		self.assertIs(EdgeKind.Transitive, ac.Kind)
		self.assertTupleEqual((a, b, c), ac["transitive.path"])

	def test_AnnotateTransitiveEdges_OwnKinds(self) -> None:
		"""A user's own enumeration marks the edges."""
		class Dependency(Enum):
			Needed =  "needed"
			Implied = "implied"

		g = Graph()
		a, b, c = (Vertex(vertexID=name, graph=g) for name in "ABC")
		ab = a.EdgeToVertex(b)
		b.EdgeToVertex(c)
		ac = a.EdgeToVertex(c)

		g.AnnotateTransitiveEdges(directKind=Dependency.Needed, transitiveKind=Dependency.Implied)

		self.assertIs(Dependency.Needed, ab.Kind)
		self.assertIs(Dependency.Implied, ac.Kind)

		with self.assertRaises(ValueError):
			g.AnnotateTransitiveEdges(directKind=None)

		with self.assertRaises(TypeError):
			g.AnnotateTransitiveEdges(transitiveKind="implied")

		with self.assertRaises(TypeError):
			g.AnnotateTransitiveEdges(keyName=1)

	def test_AnnotateTransitiveEdges_Cycle(self) -> None:
		"""A graph with a cycle is left unchanged."""
		g = Graph()
		a, b, c, d, e = (Vertex(vertexID=name, graph=g) for name in "ABCDE")
		for u, v in ((a, b), (b, c), (d, e), (e, d), (e, a)):
			u.EdgeToVertex(v)
		ac = a.EdgeToVertex(c)

		with self.assertRaises(CycleError):
			g.AnnotateTransitiveEdges(keyName="transitive.path")

		self.assertIs(EdgeKind.Default, ac.Kind)
		self.assertNotIn("transitive.path", ac)

	def test_EdgeKind(self) -> None:
		"""An edge's kind is given when it is created."""
		class Dependency(Enum):
			Needed = "needed"

		g = Graph()
		a, b, c = (Vertex(vertexID=name, graph=g) for name in "ABC")
		ab = a.EdgeToVertex(b)
		bc = c.EdgeFromVertex(b, edgeKind=Dependency.Needed)
		ac = a.EdgeToVertex(c, edgeKind=EdgeKind.Transitive)
		ad = a.EdgeToNewVertex(vertexID="D", edgeKind=EdgeKind.Direct)
		ed = ad.Destination.EdgeFromNewVertex(vertexID="E", edgeKind=Dependency.Needed)

		self.assertIs(EdgeKind.Default, ab.Kind)
		self.assertIs(Dependency.Needed, bc.Kind)
		self.assertIs(EdgeKind.Transitive, ac.Kind)
		self.assertIs(EdgeKind.Direct, ad.Kind)
		self.assertIs(Dependency.Needed, ed.Kind)
		self.assertIs(EdgeKind.Direct, Edge(a, b, kind=EdgeKind.Direct).Kind)

		positional = a.EdgeToVertex(b, "AB", 5, "value", EdgeKind.Direct)
		self.assertTupleEqual((5, "value", EdgeKind.Direct), (positional.Weight, positional.Value, positional.Kind))

		with self.assertRaises(ValueError):
			Edge(a, b, kind=None)

		with self.assertRaises(TypeError):
			Edge(a, b, kind="direct")

		with self.assertRaises(ValueError):
			a.EdgeToVertex(b, edgeKind=None)

	def test_LinkKind(self) -> None:
		"""A link's kind is given when it is created."""
		class Relation(Enum):
			Calls = "calls"

		g = Graph()
		subgraph1 = Subgraph(g, name="sub1")
		subgraph2 = Subgraph(g, name="sub2")
		a = Vertex(vertexID="A", subgraph=subgraph1)
		b = Vertex(vertexID="B", subgraph=subgraph2)
		c = Vertex(vertexID="C", subgraph=subgraph2)

		ab = a.LinkToVertex(b)
		ca = a.LinkFromVertex(c, linkKind=Relation.Calls)

		self.assertIs(LinkKind.Default, ab.Kind)
		self.assertIs(Relation.Calls, ca.Kind)
		self.assertIs(Relation.Calls, Link(a, c, kind=Relation.Calls).Kind)

		positional = b.LinkToVertex(a, "BA", 3, "value", Relation.Calls)
		self.assertTupleEqual((3, "value", Relation.Calls), (positional.Weight, positional.Value, positional.Kind))

		with self.assertRaises(ValueError):
			Link(a, b, kind=None)

		with self.assertRaises(TypeError):
			Link(a, b, kind="calls")

	def test_TransitiveEdges_Subgraph(self) -> None:
		"""A subgraph is reduced on its own; the graph's reduction doesn't touch it."""
		g = Graph()
		subgraph = Subgraph(g, name="sub")
		a, b, c = (Vertex(vertexID=name, subgraph=subgraph) for name in "ABC")
		x, y, z = (Vertex(vertexID=name, graph=g) for name in "XYZ")
		for u, v in ((a, b), (b, c), (a, c), (x, y), (y, z), (x, z)):
			u.EdgeToVertex(v)

		g.RemoveTransitiveEdges()

		self.assertEqual(2, g.EdgeCount)
		self.assertEqual(3, subgraph.EdgeCount)

		subgraph.RemoveTransitiveEdges()

		self.assertEqual(2, subgraph.EdgeCount)
		self.assertFalse(a.HasEdgeToDestination(c))


class VertexOperations(Iterate):
	def test_CopyIntoSameGraph(self) -> None:
		graph1 = Graph()
		vertex1 = Vertex(graph=graph1)

		with self.assertRaises(SameGraphError) as context:
			vertex1.Copy(graph1)

		self.assertIs(graph1, context.exception.Graph)

	def test_Copy(self) -> None:
		graph1 = Graph()
		graph2 = Graph()

		vertex1 = Vertex(graph=graph1)
		vertex1["key"] = "value"

		vertex2 = vertex1.Copy(graph2)

		self.assertEqual(1, graph2.VertexCount)
		self.assertEqual(0, len(vertex2))

	def test_CopyWithDict(self) -> None:
		graph1 = Graph()
		graph2 = Graph()

		vertex1 = Vertex(graph=graph1)
		vertex1["key"] = "value"

		vertex2 = vertex1.Copy(graph2, copyDict=True)

		self.assertEqual(1, len(vertex2))
		self.assertIn("key", vertex2)
		self.assertEqual("value", vertex2["key"])

	def test_CopyAddForwardLink(self) -> None:
		graph1 = Graph()
		graph2 = Graph()

		vertex1 = Vertex(graph=graph1)
		vertex1["key"] = "value"

		vertex2 = vertex1.Copy(graph2, linkingKeyFromOriginalVertex="forward")

		self.assertEqual(2, len(vertex1))
		self.assertEqual(0, len(vertex2))
		self.assertIn("forward", vertex1)
		self.assertNotIn("forward", vertex2)
		self.assertEqual(vertex2, vertex1["forward"])

	def test_CopyAddBackwardLink(self) -> None:
		graph1 = Graph()
		graph2 = Graph()

		vertex1 = Vertex(graph=graph1)
		vertex1["key"] = "value"

		vertex2 = vertex1.Copy(graph2, linkingKeyToOriginalVertex="backward")

		self.assertEqual(1, len(vertex1))
		self.assertEqual(1, len(vertex2))
		self.assertNotIn("backward", vertex1)
		self.assertIn("backward", vertex2)
		self.assertEqual(vertex1, vertex2["backward"])


class GraphProperties(Iterate):
	def test_HasCycle(self) -> None:
		g0 = Graph()
		vList0 = [Vertex(value=i, graph=g0) if i % 2 == 0 else Vertex(vertexID=i, value=i, graph=g0) for i in range(0, self._GRAPH0.VertexCount)]

		for u, v, w in self._GRAPH0.Edges:
			vList0[u].EdgeToVertex(vList0[v], edgeWeight=w)

		self.assertFalse(g0.HasCycle())

		g1 = Graph()
		vList1 = [Vertex(vertexID=i, graph=g1) for i in range(0, self._GRAPH1.VertexCount)]

		for u, v, w in self._GRAPH1.Edges:
			vList1[u].EdgeToVertex(vList1[v], edgeWeight=w)

		self.assertTrue(g1.HasCycle())


class StronglyConnectedComponents(Iterate):
	"""Strongly connected components of graphs and subgraphs, checked against the definition by reachability."""

	@staticmethod
	def _IDs(components: Iterable[Tuple[Vertex, ...]]) -> List[Tuple[Any, ...]]:
		"""
		Replace the vertices of components by their IDs.

		:param components: The components.
		:returns:          List of components, each a tuple of vertex IDs.
		"""
		return [tuple(vertex.ID for vertex in component) for component in components]

	@staticmethod
	def _CreateGraph(vertexIDs: Iterable[Any], edges: Iterable[Tuple[Any, Any]]) -> Graph:
		"""
		Create a graph of vertices with IDs.

		:param vertexIDs: IDs of the vertices, in insertion order.
		:param edges:     Edges as tuples of source and destination vertex ID.
		:returns:         The graph.
		"""
		graph =    Graph()
		vertices = {vertexID: Vertex(vertexID=vertexID, graph=graph) for vertexID in vertexIDs}
		for source, destination in edges:
			vertices[source].EdgeToVertex(vertices[destination])

		return graph

	def test_EmptyGraph(self) -> None:
		graph = Graph()

		self.assertListEqual([], list(graph.IterateStronglyConnectedComponents()))
		self.assertFalse(graph.IsStronglyConnected())

	def test_SingleVertex(self) -> None:
		graph = self._CreateGraph("A", ())

		self.assertListEqual([("A", )], self._IDs(graph.IterateStronglyConnectedComponents()))
		self.assertTrue(graph.IsStronglyConnected())

	def test_UnconnectedVertices(self) -> None:
		graph = self._CreateGraph("CAB", ())

		self.assertListEqual([("C", ), ("A", ), ("B", )], self._IDs(graph.IterateStronglyConnectedComponents()))
		self.assertFalse(graph.IsStronglyConnected())

	def test_SelfLoop(self) -> None:
		"""A vertex with an edge to itself is a component of its own, like a vertex without."""
		graph = self._CreateGraph("AB", ("AA", "AB"))

		self.assertListEqual([("B", ), ("A", )], self._IDs(graph.IterateStronglyConnectedComponents()))

	def test_Chain(self) -> None:
		"""Without a cycle, the components are single vertices in the direction of the topological order."""
		graph = self._CreateGraph("ABC", ("AB", "BC"))

		self.assertListEqual([("C", ), ("B", ), ("A", )], self._IDs(graph.IterateStronglyConnectedComponents()))
		self.assertListEqual(["C", "B", "A"], [vertex.ID for vertex in graph.IterateTopologically()])
		self.assertFalse(graph.IsStronglyConnected())

	def test_TwoVertices(self) -> None:
		graph = self._CreateGraph("AB", ("AB", "BA"))

		self.assertListEqual([("A", "B")], self._IDs(graph.IterateStronglyConnectedComponents()))
		self.assertTrue(graph.IsStronglyConnected())

	def test_ThreeVertices(self) -> None:
		"""The vertices of a component are in the order of the graph, not in the order of the cycle."""
		graph = self._CreateGraph("BCA", ("AC", "CB", "BA"))

		self.assertListEqual([("B", "C", "A")], self._IDs(graph.IterateStronglyConnectedComponents()))
		self.assertTrue(graph.IsStronglyConnected())

	def test_ParallelEdges(self) -> None:
		graph = self._CreateGraph("AB", ("AB", "AB", "BA"))

		self.assertListEqual([("A", "B")], self._IDs(graph.IterateStronglyConnectedComponents()))

	def test_SeveralComponents(self) -> None:
		"""A component is yielded after the components its edges lead to."""
		graph = self._CreateGraph("ABCDEFGH", ("AB", "BA", "BC", "CD", "DE", "ED", "FE", "FG", "GF"))

		self.assertListEqual(
			[("D", "E"), ("C", ), ("A", "B"), ("F", "G"), ("H", )],
			self._IDs(graph.IterateStronglyConnectedComponents())
		)
		self.assertFalse(graph.IsStronglyConnected())

	def test_NestedCycles(self) -> None:
		"""Cycles sharing a vertex are one component."""
		graph = self._CreateGraph("ABCDEF", ("AB", "BC", "CA", "CD", "DC", "DE", "EB", "EF"))

		self.assertListEqual([("F", ), ("A", "B", "C", "D", "E")], self._IDs(graph.IterateStronglyConnectedComponents()))

	def test_WithAndWithoutID(self) -> None:
		"""In a component, vertices without an ID come first, like in the iteration of vertices."""
		graph =   Graph()
		vertex1 = Vertex(vertexID=1, graph=graph)
		vertex2 = Vertex(value="2", graph=graph)
		vertex3 = Vertex(vertexID=3, graph=graph)
		vertex4 = Vertex(value="4", graph=graph)
		vertex1.EdgeToVertex(vertex2)
		vertex2.EdgeToVertex(vertex3)
		vertex3.EdgeToVertex(vertex4)
		vertex4.EdgeToVertex(vertex1)

		self.assertListEqual([(vertex2, vertex4, vertex1, vertex3)], list(graph.IterateStronglyConnectedComponents()))

	def test_VertexPredicate(self) -> None:
		"""A skipped vertex takes its edges with it."""
		graph = self._CreateGraph("ABCD", ("AB", "BC", "CA", "CD", "DC"))

		components = graph.IterateStronglyConnectedComponents(vertexPredicate=lambda vertex: vertex.ID != "B")

		self.assertListEqual([("A", ), ("C", "D")], self._IDs(components))

	def test_VertexPredicate_None(self) -> None:
		graph = self._CreateGraph("AB", ("AB", "BA"))

		self.assertListEqual([], list(graph.IterateStronglyConnectedComponents(vertexPredicate=lambda vertex: False)))

	def test_EdgePredicate(self) -> None:
		"""The vertices of a skipped edge are still iterated."""
		graph = self._CreateGraph("ABC", ("AB", "BC"))
		graph.GetVertexByID("C").EdgeToVertex(graph.GetVertexByID("A"), edgeKind=EdgeKind.Transitive)

		components = graph.IterateStronglyConnectedComponents(edgePredicate=lambda edge: edge.Kind is EdgeKind.Default)

		self.assertTrue(graph.IsStronglyConnected())
		self.assertListEqual([("C", ), ("B", ), ("A", )], self._IDs(components))

	def test_VertexAndEdgePredicate(self) -> None:
		graph = self._CreateGraph("ABCD", ("AB", "BA", "BC", "CB", "CD", "DC"))

		components = graph.IterateStronglyConnectedComponents(
			vertexPredicate=lambda vertex: vertex.ID != "D",
			edgePredicate=lambda edge: edge.Source.ID != "A"
		)

		self.assertListEqual([("A", ), ("B", "C")], self._IDs(components))

	def test_View(self) -> None:
		"""The components of a view: its vertices are selected by a predicate."""
		graph = self._CreateGraph("ABCD", ("AB", "BA", "BC", "CB"))
		view =  View(graph, vertices=(graph.GetVertexByID(vertexID) for vertexID in "BCD"))

		components = graph.IterateStronglyConnectedComponents(vertexPredicate=view.Vertices.__contains__)

		self.assertListEqual([("B", "C"), ("D", )], self._IDs(components))

	def test_Subgraph(self) -> None:
		"""A subgraph's components are its own; links aren't followed."""
		graph =    Graph()
		subgraph = Subgraph(graph, name="sub")
		a, b, c =  (Vertex(vertexID=name, graph=graph) for name in "ABC")
		x, y, z =  (Vertex(vertexID=name, subgraph=subgraph) for name in "XYZ")
		for source, destination in ((a, b), (b, a), (b, c), (x, y), (y, z), (z, y)):
			source.EdgeToVertex(destination)

		c.LinkToVertex(x)

		self.assertListEqual([("C", ), ("A", "B")], self._IDs(graph.IterateStronglyConnectedComponents()))
		self.assertListEqual([("Y", "Z"), ("X", )], self._IDs(subgraph.IterateStronglyConnectedComponents()))
		self.assertFalse(subgraph.IsStronglyConnected())

	def test_Lazy(self) -> None:
		"""The graph can be modified while iterating: vertices and edges are read before the first component is yielded."""
		graph = self._CreateGraph("ABCD", ("AB", "BC", "CB", "CD"))

		componentIDs = []
		for component in graph.IterateStronglyConnectedComponents():
			componentIDs.append(tuple(vertex.ID for vertex in component))
			for vertex in component:
				vertex.Delete()

		self.assertListEqual([("D", ), ("B", "C"), ("A", )], componentIDs)
		self.assertEqual(0, graph.VertexCount)

	def test_DeepGraph(self) -> None:
		"""The depth of a graph isn't limited by Python's recursion limit."""
		vertexCount = 100_000
		graph =       self._CreateGraph(range(vertexCount), ((i, i + 1) for i in range(vertexCount - 1)))

		components = self._IDs(graph.IterateStronglyConnectedComponents())
		self.assertListEqual([(i, ) for i in reversed(range(vertexCount))], components)

		graph.GetVertexByID(vertexCount - 1).EdgeToVertex(graph.GetVertexByID(0))

		self.assertListEqual([tuple(range(vertexCount))], self._IDs(graph.IterateStronglyConnectedComponents()))
		self.assertTrue(graph.IsStronglyConnected())

	def test_ExampleGraphs(self) -> None:
		"""Components, their order and the order of their vertices fit to the definition by reachability."""
		for testGraph in (self._GRAPH0, self._GRAPH1, self._GRAPH2, self._TREE0):
			with self.subTest(edgeCount=testGraph.EdgeCount):
				vertexIDs =  range(testGraph.VertexCount)
				edges =      [(u, v) for u, v, _ in testGraph.Edges]
				graph =      self._CreateGraph(vertexIDs, edges)
				reachable =  {vertex.ID: {v.ID for v in vertex.IterateVerticesDFS()} for vertex in graph.IterateVertices()}
				expected =   {tuple(v for v in vertexIDs if v in reachable[u] and u in reachable[v]) for u in vertexIDs}
				components = self._IDs(graph.IterateStronglyConnectedComponents())

				self.assertEqual(len(expected), len(components))
				self.assertSetEqual(expected, set(components))
				self.assertEqual(graph.HasCycle(), any(len(component) > 1 for component in components))

				positions = {vertexID: i for i, component in enumerate(components) for vertexID in component}
				for source, destination in edges:
					self.assertGreaterEqual(positions[source], positions[destination])

				self.assertListEqual(components, self._IDs(graph.IterateStronglyConnectedComponents()))
				self.assertListEqual(
					components,
					self._IDs(self._CreateGraph(vertexIDs, edges).IterateStronglyConnectedComponents())
				)


class IterateStartingFromVertex(Iterate):
	def test_DFS(self) -> None:
		g = Graph()
		vList = [Vertex(vertexID=i, graph=g) for i in range(0, self._GRAPH1.VertexCount)]
		v0 = vList[0]

		for u, v, w in self._GRAPH1.Edges:
			vList[u].EdgeToVertex(vList[v], edgeWeight=w)

		self.assertListEqual([0, 1, 8, 7, 3, 2, 4, 5, 6, 10, 9, 11], [v.ID for v in v0.IterateVerticesDFS()])

	def test_BFS(self) -> None:
		g = Graph()
		vList = [Vertex(vertexID=i, graph=g) for i in range(0, self._GRAPH1.VertexCount)]
		v0 = vList[0]

		for u, v, w in self._GRAPH1.Edges:
			vList[u].EdgeToVertex(vList[v], edgeWeight=w)

		self.assertListEqual([0, 1, 9, 8, 7, 3, 6, 10, 11, 2, 4, 5], [v.ID for v in v0.IterateVerticesBFS()])

	def test_IterateAllOutboundPathsAsVertexList(self) -> None:
		g = Graph()
		vList = [Vertex(vertexID=i, graph=g) for i in range(0, self._GRAPH2.VertexCount)]
		v0 = vList[0]

		for u, v, w in self._GRAPH2.Edges:
			vList[u].EdgeToVertex(vList[v], edgeWeight=w)

		source = vList[10]
		paths = list(source.IterateAllOutboundPathsAsVertexList())
		self.assertEqual(1, len(paths))
		self.assertTupleEqual((source,), paths[0])

		source = vList[7]
		with self.assertRaises(CycleError) as context:
			for path in source.IterateAllOutboundPathsAsVertexList():
				pass

		self.assertIs(source, context.exception.Path[0])
		self.assertIn(context.exception.Path[-1], context.exception.Path[:-1])

		# Removing a reverse edge to avoid cycles.
		vList[11].DeleteEdgeTo(vList[4])

		source = vList[7]
		expectedPaths = (
			(source, vList[11], vList[10]),
			(source, vList[11], vList[14], vList[10]),
			(source, vList[12]),
		)
		for i, path in enumerate(source.IterateAllOutboundPathsAsVertexList()):
			print(f"{i}: {path}")
			self.assertTupleEqual(expectedPaths[i], path)

	def test_ShortestPathByHops(self) -> None:
		g = Graph()
		vList = [Vertex(vertexID=i, graph=g) for i in range(0, self._GRAPH2.VertexCount)]
		v0 = vList[0]

		for u, v, w in self._GRAPH2.Edges:
			vList[u].EdgeToVertex(vList[v], edgeWeight=w)

		self.assertListEqual([0, 2, 7, 11, 14], [v.ID for v in v0.ShortestPathToByHops(vList[14])])
		with self.assertRaises(DestinationNotReachable):
			print([v.ID for v in v0.ShortestPathToByHops(vList[9])])

	def test_ShortestPathByHops(self) -> None:
		"""The first discovered path of the fewest hops: the edges' order decides between equal ones."""
		graph = Graph()
		a, b, c, d, e = (Vertex(vertexID=name, graph=graph) for name in "ABCDE")
		for source, destination in ((a, a), (a, b), (b, a), (b, c), (a, c), (c, d), (b, d)):
			source.EdgeToVertex(destination)

		self.assertListEqual([a],       list(a.ShortestPathToByHops(a)))
		self.assertListEqual([a, b],    list(a.ShortestPathToByHops(b)))
		self.assertListEqual([a, c],    list(a.ShortestPathToByHops(c)))
		self.assertListEqual([a, b, d], list(a.ShortestPathToByHops(d)))
		with self.assertRaises(DestinationNotReachable):
			list(a.ShortestPathToByHops(e))

		with self.assertRaises(DestinationNotReachable):
			list(d.ShortestPathToByHops(a))

	def test_ShortestPathByFixedWeight(self) -> None:
		g = Graph()
		vList = [Vertex(vertexID=i, graph=g) for i in range(0, self._GRAPH2.VertexCount)]
		v0 = vList[0]

		for u, v, _ in self._GRAPH2.Edges:
			vList[u].EdgeToVertex(vList[v], edgeWeight=1)

		self.assertListEqual([0, 2, 7, 11, 14], [v.ID for v, w in v0.ShortestPathToByWeight(vList[14])])
		with self.assertRaises(DestinationNotReachable):
			print([v.ID for v in v0.ShortestPathToByHops(vList[9])])

	def test_ShortestPathByWeight(self) -> None:
		g = Graph()
		vList = [Vertex(vertexID=i, graph=g) for i in range(0, self._GRAPH2.VertexCount)]
		v0 = vList[0]

		for u, v, w in self._GRAPH2.Edges:
			vList[u].EdgeToVertex(vList[v], edgeWeight=w)

		self.assertListEqual(
			[(0, 0), (3, 3), (4, 4), (7, 5), (11, 11), (14, 12)],
			[(v.ID, w) for v, w in v0.ShortestPathToByWeight(vList[14])]
		)
		with self.assertRaises(DestinationNotReachable):
			print([v.ID for v in v0.ShortestPathToByHops(vList[9])])

	def test_ShortestPathByWeight_Detour(self) -> None:
		"""A path of more edges is shorter than the direct edge, at the start and further inside the graph."""
		graph = Graph()
		a, b, c, d = (Vertex(vertexID=name, graph=graph) for name in "ABCD")
		a.EdgeToVertex(b, edgeWeight=10)
		a.EdgeToVertex(c, edgeWeight=1)
		c.EdgeToVertex(d, edgeWeight=9)
		c.EdgeToVertex(b, edgeWeight=1)
		b.EdgeToVertex(d, edgeWeight=1)

		self.assertListEqual([(a, 0), (c, 1), (b, 2)],         list(a.ShortestPathToByWeight(b)))
		self.assertListEqual([(a, 0), (c, 1), (b, 2), (d, 3)], list(a.ShortestPathToByWeight(d)))

	def test_ShortestPathByWeight_StartIsDestination(self) -> None:
		graph =  Graph()
		vertex = Vertex(vertexID="A", graph=graph)
		vertex.EdgeToVertex(vertex, edgeWeight=1)

		self.assertListEqual([(vertex, 0)], list(vertex.ShortestPathToByWeight(vertex)))

	def test_ShortestPathByWeight_RandomGraphs(self) -> None:
		"""The weight of a path is the smallest one, as computed by relaxing all edges (Bellman-Ford)."""
		random = Random(4711)
		for vertexCount in (5, 10, 30):
			for _ in range(20):
				edges = {
					(random.randrange(vertexCount), random.randrange(vertexCount)): random.randint(0, 20)
					for _ in range(3 * vertexCount)
				}
				with self.subTest(vertexCount=vertexCount, edges=edges):
					graph =    Graph()
					vertices = [Vertex(vertexID=i, graph=graph) for i in range(vertexCount)]
					for (source, destination), weight in edges.items():
						vertices[source].EdgeToVertex(vertices[destination], edgeWeight=weight)

					distances = {0: 0}
					for _ in range(vertexCount):
						for (source, destination), weight in edges.items():
							if source in distances:
								distance =               distances[source] + weight
								distances[destination] = min(distance, distances.get(destination, distance))

					for vertex in vertices:
						if vertex.ID not in distances:
							with self.assertRaises(DestinationNotReachable):
								list(vertices[0].ShortestPathToByWeight(vertex))

							continue

						path = list(vertices[0].ShortestPathToByWeight(vertex))
						self.assertEqual((vertices[0], 0), path[0])
						self.assertEqual((vertex, distances[vertex.ID]), path[-1])
						for (source, sourceDistance), (destination, destinationDistance) in zip(path, path[1:]):
							self.assertEqual(destinationDistance, sourceDistance + edges[(source.ID, destination.ID)])


class GraphToTree(Iterate):
	def test_ConvertToTree(self) -> None:
		g = Graph()
		vList = [Vertex(value=i, graph=g) for i in range(0, self._TREE0.VertexCount)]
		for u, v, w in self._TREE0.Edges:
			vList[u].EdgeToVertex(vList[v], edgeWeight=w)
		root = vList[0]

		tree = root.ConvertToTree()

		self.assertEqual(g.VertexCount, tree.Size)
		self.assertSetEqual(set([v.Value for v in g.IterateLeafs()]), set([n.Value for n in tree.IterateLeafs()]))


class DuplicateIdentifiers(Testcase):
	"""A duplicate identifier is carried by the exception, not only formatted into its message."""

	def test_ADuplicateVertexIDIsCarried(self) -> None:
		graph = Graph()
		Vertex(vertexID="v1", graph=graph)

		with self.assertRaises(DuplicateVertexError) as context:
			Vertex(vertexID="v1", graph=graph)

		self.assertEqual("v1", context.exception.VertexID)

	def test_DuplicateVertexError_MessageOnly(self) -> None:
		"""The vertex ID is required: raising the exception with a message only is a 'TypeError'."""
		with self.assertRaises(TypeError) as context:
			raise DuplicateVertexError("Vertex ID 'v1' already exists in this graph.")

		self.assertIn("'vertexID'", str(context.exception))

	def test_ADuplicateEdgeIDIsCarried(self) -> None:
		graph = Graph()
		first = Vertex(vertexID="v1", graph=graph)
		second = Vertex(vertexID="v2", graph=graph)
		first.EdgeToVertex(second, edgeID="e1")

		with self.assertRaises(DuplicateEdgeError) as context:
			first.EdgeToVertex(second, edgeID="e1")

		self.assertEqual("e1", context.exception.EdgeID)


class EntryAndExitPoints(Testcase):
	"""A graph or subgraph names its entry and exit points; a vertex looks itself up in them."""

	_PROPERTIES = (
		("EntryPoints", "entryPoints"),
		("ExitPoints",  "exitPoints")
	)

	def test_Default(self) -> None:
		graph =    Graph()
		subgraph = Subgraph(graph=graph)
		vertex =   Vertex(graph=graph)

		self.assertIsNone(graph.EntryPoints)
		self.assertIsNone(graph.ExitPoints)
		self.assertIsNone(subgraph.EntryPoints)
		self.assertIsNone(subgraph.ExitPoints)
		self.assertFalse(vertex.IsEntryPoint)
		self.assertFalse(vertex.IsExitPoint)

	def test_EntryPoints(self) -> None:
		graph =    Graph()
		vertices = [Vertex(vertexID=i, graph=graph) for i in range(4)]

		graph.EntryPoints = (vertices[2], vertices[0])

		self.assertListEqual([vertices[2], vertices[0]], list(graph.EntryPoints))
		self.assertIsNone(graph.ExitPoints)
		self.assertListEqual([True, False, True, False], [vertex.IsEntryPoint for vertex in vertices])
		self.assertListEqual([False, False, False, False], [vertex.IsExitPoint for vertex in vertices])

		graph.EntryPoints = None

		self.assertIsNone(graph.EntryPoints)
		self.assertListEqual([False, False, False, False], [vertex.IsEntryPoint for vertex in vertices])

	def test_ExitPoints(self) -> None:
		graph =    Graph()
		vertices = [Vertex(vertexID=i, graph=graph) for i in range(4)]

		graph.ExitPoints = (vertex for vertex in vertices if vertex.ID >= 2)

		self.assertListEqual([vertices[2], vertices[3]], list(graph.ExitPoints))
		self.assertIsNone(graph.EntryPoints)
		self.assertListEqual([False, False, True, True], [vertex.IsExitPoint for vertex in vertices])
		self.assertListEqual([False, False, False, False], [vertex.IsEntryPoint for vertex in vertices])

		graph.ExitPoints = []

		self.assertListEqual([], list(graph.ExitPoints))
		self.assertListEqual([False, False, False, False], [vertex.IsExitPoint for vertex in vertices])

	def test_ReadOnlyView(self) -> None:
		"""The properties return a read-only view in the assigned order; an assignment is the only way to change it."""
		graph =    Graph()
		vertices = [Vertex(vertexID=i, graph=graph) for i in range(4)]

		for propertyName, _ in self._PROPERTIES:
			with self.subTest(property=propertyName):
				setattr(graph, propertyName, [vertices[3], vertices[1]])
				view = getattr(graph, propertyName)

				self.assertIsInstance(view, KeysView)
				self.assertListEqual([vertices[3], vertices[1]], list(view))
				self.assertEqual(2, len(view))
				self.assertIn(vertices[1], view)
				self.assertNotIn(vertices[0], view)
				self.assertFalse(hasattr(view, "append"))
				self.assertFalse(hasattr(view, "remove"))

	def test_EntryPoints_InboundEdges(self) -> None:
		"""An entry point may have inbound edges, an exit point outbound edges."""
		graph = Graph()
		idle =  Vertex(vertexID="Idle", graph=graph)
		busy =  Vertex(vertexID="Busy", graph=graph)
		idle.EdgeToVertex(busy)
		busy.EdgeToVertex(idle)

		graph.EntryPoints = [idle]
		graph.ExitPoints =  [idle]

		self.assertTrue(idle.IsEntryPoint)
		self.assertTrue(idle.IsExitPoint)
		self.assertFalse(idle.IsRoot)
		self.assertFalse(idle.IsLeaf)

	def test_Subgraph(self) -> None:
		graph =    Graph()
		subgraph = Subgraph(graph=graph)
		outer =    Vertex(vertexID="outer", graph=graph)
		inner =    Vertex(vertexID="inner", subgraph=subgraph)

		subgraph.EntryPoints = [inner]
		subgraph.ExitPoints =  [inner]

		self.assertIsNone(graph.EntryPoints)
		self.assertIsNone(graph.ExitPoints)
		self.assertTrue(inner.IsEntryPoint)
		self.assertTrue(inner.IsExitPoint)
		self.assertFalse(outer.IsEntryPoint)
		self.assertFalse(outer.IsExitPoint)

	def test_SingleVertex(self) -> None:
		"""A vertex iterates its key-value-pairs, so it isn't an iterable of vertices."""
		graph =  Graph()
		vertex = Vertex(graph=graph)

		for propertyName, parameterName in self._PROPERTIES:
			with self.subTest(property=propertyName):
				with self.assertRaises(TypeError) as context:
					setattr(graph, propertyName, vertex)

				self.assertEqual(
					f"Parameter '{parameterName}' is a single element, not an iterable of elements.", str(context.exception)
				)
				self.assertListEqual(["Got type 'pyTooling.Graph.Vertex'."], context.exception.__notes__)
				self.assertIsNone(getattr(graph, propertyName))

	def test_NotIterable(self) -> None:
		graph = Graph()

		for propertyName, parameterName in self._PROPERTIES:
			with self.subTest(property=propertyName):
				with self.assertRaises(TypeError) as context:
					setattr(graph, propertyName, 5)

				self.assertEqual(f"Parameter '{parameterName}' is not iterable.", str(context.exception))
				self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
				self.assertIsNone(getattr(graph, propertyName))

	def test_NoneElement(self) -> None:
		graph =  Graph()
		vertex = Vertex(graph=graph)

		for propertyName, parameterName in self._PROPERTIES:
			with self.subTest(property=propertyName):
				with self.assertRaises(ValueError) as context:
					setattr(graph, propertyName, [vertex, None])

				self.assertEqual(f"An element of parameter '{parameterName}' is None.", str(context.exception))
				self.assertIsNone(getattr(graph, propertyName))
				self.assertFalse(vertex.IsEntryPoint)
				self.assertFalse(vertex.IsExitPoint)

	def test_WrongType(self) -> None:
		graph = Graph()

		for propertyName, parameterName in self._PROPERTIES:
			with self.subTest(property=propertyName):
				with self.assertRaises(TypeError) as context:
					setattr(graph, propertyName, ["v1"])

				self.assertEqual(f"An element of parameter '{parameterName}' is not of type 'Vertex'.", str(context.exception))
				self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_OtherGraph(self) -> None:
		graph =  Graph()
		vertex = Vertex(vertexID="v1", graph=Graph())

		for propertyName, parameterName in self._PROPERTIES:
			with self.subTest(property=propertyName):
				with self.assertRaises(NotInSameGraph) as context:
					setattr(graph, propertyName, [vertex])

				self.assertEqual("Vertex <vertex: vertexID='v1'> is not in this graph or subgraph.", str(context.exception))
				self.assertIsInstance(context.exception.__cause__, ValueError)
				self.assertEqual(
					f"An element of parameter '{parameterName}' is not in this graph or subgraph.",
					str(context.exception.__cause__)
				)

	def test_SubgraphVertex(self) -> None:
		"""A vertex of a subgraph is no entry or exit point of the graph, and a vertex of the graph none of a subgraph."""
		graph =    Graph()
		subgraph = Subgraph(graph=graph)
		outer =    Vertex(vertexID="outer", graph=graph)
		inner =    Vertex(vertexID="inner", subgraph=subgraph)

		for propertyName, _ in self._PROPERTIES:
			with self.subTest(property=propertyName, graph="graph"):
				with self.assertRaises(NotInSameGraph):
					setattr(graph, propertyName, [inner])

			with self.subTest(property=propertyName, graph="subgraph"):
				with self.assertRaises(NotInSameGraph):
					setattr(subgraph, propertyName, [outer])

	def test_Twice(self) -> None:
		graph =             Graph()
		vertex1 =           Vertex(vertexID="v1", graph=graph)
		vertex2 =           Vertex(vertexID="v2", graph=graph)
		graph.EntryPoints = [vertex2]
		graph.ExitPoints =  [vertex2]

		for propertyName, parameterName in self._PROPERTIES:
			with self.subTest(property=propertyName):
				with self.assertRaises(ValueError) as context:
					setattr(graph, propertyName, [vertex1, vertex2, vertex1])

				self.assertEqual(f"An element of parameter '{parameterName}' is given twice.", str(context.exception))
				self.assertListEqual(["Got vertex <vertex: vertexID='v1'>."], context.exception.__notes__)
				self.assertListEqual([vertex2], list(getattr(graph, propertyName)))

		self.assertFalse(vertex1.IsEntryPoint)
		self.assertFalse(vertex1.IsExitPoint)

	def test_DeleteVertex(self) -> None:
		graph =                Graph()
		subgraph =             Subgraph(graph=graph)
		vertices =             [Vertex(vertexID=i, graph=graph) for i in range(4)]
		inner =                Vertex(subgraph=subgraph)
		graph.EntryPoints =    [vertices[3], vertices[1], vertices[0]]
		graph.ExitPoints =     [vertices[1], vertices[2]]
		subgraph.EntryPoints = [inner]

		vertices[1].Delete()
		inner.Delete()

		self.assertListEqual([vertices[3], vertices[0]], list(graph.EntryPoints))
		self.assertListEqual([vertices[2]], list(graph.ExitPoints))
		self.assertListEqual([], list(subgraph.EntryPoints))
		self.assertIsNone(subgraph.ExitPoints)
		self.assertFalse(vertices[1].IsEntryPoint)
		self.assertFalse(vertices[1].IsExitPoint)

	def test_DeleteGraph(self) -> None:
		graph =                Graph()
		subgraph =             Subgraph(graph=graph)
		vertex =               Vertex(graph=graph)
		inner =                Vertex(subgraph=subgraph)
		graph.EntryPoints =    [vertex]
		graph.ExitPoints =     [vertex]
		subgraph.EntryPoints = [inner]
		subgraph.ExitPoints =  [inner]

		graph.Delete()

		self.assertIsNone(graph.EntryPoints)
		self.assertIsNone(graph.ExitPoints)
		self.assertIsNone(subgraph.EntryPoints)
		self.assertIsNone(subgraph.ExitPoints)

	def test_CopyVertices(self) -> None:
		"""The copies of entry and exit points are the new graph's entry and exit points, in the same order."""
		graph =             Graph()
		vertices =          [Vertex(vertexID=i, value=i, graph=graph) for i in range(4)]
		unnamed =           Vertex(value=4, graph=graph)
		graph.EntryPoints = [vertices[3], unnamed, vertices[0]]
		graph.ExitPoints =  [vertices[1], vertices[2]]

		copy = graph.CopyVertices()

		self.assertListEqual([3, 4, 0], [vertex.Value for vertex in copy.EntryPoints])
		self.assertListEqual([1, 2], [vertex.Value for vertex in copy.ExitPoints])
		self.assertListEqual([0, 3, 4], sorted(vertex.Value for vertex in copy.IterateVertices() if vertex.IsEntryPoint))
		self.assertListEqual([1, 2], sorted(vertex.Value for vertex in copy.IterateVertices() if vertex.IsExitPoint))

		copy = graph.CopyVertices(predicate=lambda vertex: vertex.Value % 2 == 0)

		self.assertListEqual([4, 0], [vertex.Value for vertex in copy.EntryPoints])
		self.assertListEqual([2], [vertex.Value for vertex in copy.ExitPoints])

		graph.EntryPoints = None
		graph.ExitPoints =  None
		copy =              graph.CopyVertices()

		self.assertIsNone(copy.EntryPoints)
		self.assertIsNone(copy.ExitPoints)

	def test_CopyVertex(self) -> None:
		"""A vertex copied into another graph isn't an entry or exit point there."""
		graph1 =             Graph()
		graph2 =             Graph()
		vertex1 =            Vertex(graph=graph1)
		graph1.EntryPoints = [vertex1]
		graph1.ExitPoints =  [vertex1]

		vertex2 = vertex1.Copy(graph2)

		self.assertFalse(vertex2.IsEntryPoint)
		self.assertFalse(vertex2.IsExitPoint)
		self.assertIsNone(graph2.EntryPoints)
		self.assertIsNone(graph2.ExitPoints)


class Deletion(Testcase):
	"""Deleting a vertex, an edge or a link unregisters it everywhere it was registered."""

	def test_DeleteEdgeTo_NotFound(self) -> None:
		graph = Graph()
		first = Vertex(vertexID="v1", graph=graph)
		second = Vertex(vertexID="v2", graph=graph)

		with self.assertRaises(EdgeNotFoundError) as context:
			first.DeleteEdgeTo(second)

		self.assertIs(first, context.exception.Source)
		self.assertIs(second, context.exception.Destination)

	def test_DeleteEdgeFrom_NotFound(self) -> None:
		graph = Graph()
		first = Vertex(vertexID="v1", graph=graph)
		second = Vertex(vertexID="v2", graph=graph)

		with self.assertRaises(EdgeNotFoundError) as context:
			second.DeleteEdgeFrom(first)

		self.assertTrue(str(context.exception).startswith("No inbound edge found from "))
		self.assertIs(first, context.exception.Source)
		self.assertIs(second, context.exception.Destination)

	def test_DeleteLinkTo_NotFound(self) -> None:
		graph = Graph()
		first = Vertex(vertexID="v1", subgraph=Subgraph(graph=graph))
		second = Vertex(vertexID="v2", subgraph=Subgraph(graph=graph))

		with self.assertRaises(LinkNotFoundError) as context:
			first.DeleteLinkTo(second)

		self.assertIs(first, context.exception.Source)
		self.assertIs(second, context.exception.Destination)

	def test_DeleteLinkFrom_NotFound(self) -> None:
		graph = Graph()
		first = Vertex(vertexID="v1", subgraph=Subgraph(graph=graph))
		second = Vertex(vertexID="v2", subgraph=Subgraph(graph=graph))

		with self.assertRaises(LinkNotFoundError) as context:
			second.DeleteLinkFrom(first)

		self.assertTrue(str(context.exception).startswith("No inbound link found from "))
		self.assertIs(first, context.exception.Source)
		self.assertIs(second, context.exception.Destination)

	def test_EdgeNotFoundError_Bases(self) -> None:
		self.assertTrue(issubclass(EdgeNotFoundError, LookupError))
		self.assertTrue(issubclass(EdgeNotFoundError, GraphError))

	def test_LinkNotFoundError_Bases(self) -> None:
		self.assertTrue(issubclass(LinkNotFoundError, LookupError))
		self.assertTrue(issubclass(LinkNotFoundError, GraphError))

	def test_MessageOnly(self) -> None:
		"""The vertices and the graph are required: raising an exception with a message only is a 'TypeError'."""
		with self.assertRaises(TypeError) as edgeCapture:
			raise EdgeNotFoundError("No edge.")

		self.assertIn("'source'", str(edgeCapture.exception))
		self.assertIn("'destination'", str(edgeCapture.exception))

		with self.assertRaises(TypeError) as linkCapture:
			raise LinkNotFoundError("No link.")

		self.assertIn("'source'", str(linkCapture.exception))
		self.assertIn("'destination'", str(linkCapture.exception))

		with self.assertRaises(TypeError) as graphCapture:
			raise SameGraphError("Same graph.")

		self.assertIn("'graph'", str(graphCapture.exception))

	def test_CycleError_MessageOnly(self) -> None:
		"""A cycle error raised with a message only carries no path."""
		with self.assertRaises(CycleError) as cycleCapture:
			raise CycleError("Cycle.")

		self.assertIsNone(cycleCapture.exception.Path)

	def test_Edge(self) -> None:
		graph = Graph()
		first = Vertex(vertexID="v1", graph=graph)
		second = Vertex(vertexID="v2", graph=graph)
		edge = first.EdgeToVertex(second, edgeID="e1")

		edge.Delete()

		self.assertEqual(0, graph.EdgeCount)
		self.assertEqual(0, len(first.OutboundEdges))
		self.assertEqual(0, len(second.InboundEdges))

	def test_Edge_WithoutID(self) -> None:
		graph = Graph()
		first = Vertex(vertexID="v1", graph=graph)
		second = Vertex(vertexID="v2", graph=graph)
		edge = first.EdgeToVertex(second)

		edge.Delete()

		self.assertEqual(0, graph.EdgeCount)

	def test_Edge_InSubgraph(self) -> None:
		graph = Graph()
		subgraph = Subgraph(graph=graph, name="sub")
		first = Vertex(vertexID="v1", subgraph=subgraph)
		second = Vertex(vertexID="v2", subgraph=subgraph)
		edge = first.EdgeToVertex(second, edgeID="e1")

		edge.Delete()

		self.assertEqual(0, subgraph.EdgeCount)

	def test_Link(self) -> None:
		graph = Graph()
		outer = Subgraph(graph=graph, name="outer")
		inner = Subgraph(graph=graph, name="inner")
		first = Vertex(vertexID="v1", subgraph=outer)
		second = Vertex(vertexID="v2", subgraph=inner)
		link = first.LinkToVertex(second, linkID="l1")

		link.Delete()

		self.assertEqual(0, len(first.OutboundLinks))
		self.assertEqual(0, len(second.InboundLinks))
		self.assertEqual(0, outer.LinkCount)
		self.assertEqual(0, inner.LinkCount)

	def test_Link_WithoutID(self) -> None:
		graph = Graph()
		outer = Subgraph(graph=graph, name="outer")
		inner = Subgraph(graph=graph, name="inner")
		first = Vertex(vertexID="v1", subgraph=outer)
		second = Vertex(vertexID="v2", subgraph=inner)
		link = first.LinkToVertex(second)

		link.Delete()

		self.assertEqual(0, outer.LinkCount)
		self.assertEqual(0, inner.LinkCount)

	def test_Vertex(self) -> None:
		graph = Graph()
		first = Vertex(vertexID="v1", graph=graph)
		second = Vertex(vertexID="v2", graph=graph)
		first.EdgeToVertex(second, edgeID="e1")
		second.EdgeToVertex(first, edgeID="e2")

		second.Delete()

		self.assertEqual(1, graph.VertexCount)
		self.assertFalse(graph.ContainsVertexByID("v2"))
		self.assertEqual(0, graph.EdgeCount)
		self.assertEqual(0, len(first.OutboundEdges))
		self.assertEqual(0, len(first.InboundEdges))

	def test_Vertex_WithoutID(self) -> None:
		graph = Graph()
		first = Vertex(graph=graph)
		second = Vertex(graph=graph)
		first.EdgeToVertex(second)

		second.Delete()

		self.assertEqual(1, graph.VertexCount)
		self.assertEqual(0, graph.EdgeCount)

	def test_Vertex_SelfLoop(self) -> None:
		graph = Graph()
		vertex = Vertex(vertexID="v1", graph=graph)
		vertex.EdgeToVertex(vertex, edgeID="e1")

		vertex.Delete()

		self.assertEqual(0, graph.VertexCount)
		self.assertEqual(0, graph.EdgeCount)

	def test_Vertex_InSubgraph(self) -> None:
		graph = Graph()
		subgraph = Subgraph(graph=graph, name="sub")
		first = Vertex(vertexID="v1", subgraph=subgraph)
		Vertex(vertexID="v2", subgraph=subgraph)

		first.Delete()

		self.assertEqual(1, subgraph.VertexCount)

	def test_Vertex_WithLinks(self) -> None:
		graph = Graph()
		outer = Subgraph(graph=graph, name="outer")
		inner = Subgraph(graph=graph, name="inner")
		first = Vertex(vertexID="v1", subgraph=outer)
		second = Vertex(vertexID="v2", subgraph=inner)
		first.LinkToVertex(second, linkID="l1")

		first.Delete()

		self.assertEqual(0, len(second.InboundLinks))
		self.assertEqual(0, outer.LinkCount)
		self.assertEqual(0, inner.LinkCount)

	def test_Vertex_Component(self) -> None:
		"""A deleted vertex leaves its component; the last one takes the component along."""
		graph =  Graph()
		first =  Vertex(vertexID="v1", graph=graph)
		second = Vertex(vertexID="v2", graph=graph)
		single = Vertex(vertexID="v3", graph=graph)
		first.EdgeToVertex(second)
		component = first.Component

		first.Delete()

		self.assertSetEqual({second}, component.Vertices)
		self.assertSetEqual({component, single.Component}, graph.Components)

		second.Delete()

		self.assertSetEqual(set(), component.Vertices)
		self.assertSetEqual({single.Component}, graph.Components)

	def test_Vertex_Component_InSubgraph(self) -> None:
		graph =    Graph()
		subgraph = Subgraph(graph=graph, name="sub")
		inner =    Vertex(vertexID="v1", subgraph=subgraph)
		outer =    Vertex(vertexID="v2", graph=graph)
		inner.LinkToVertex(outer)
		self.assertEqual(1, graph.ComponentCount)

		inner.Delete()

		self.assertSetEqual({outer}, outer.Component.Vertices)
		self.assertEqual(1, graph.ComponentCount)

	def test_Vertex_Component_NewEdge(self) -> None:
		"""The component of a deleted vertex is merged with another one like before."""
		graph =  Graph()
		first =  Vertex(vertexID="v1", graph=graph)
		second = Vertex(vertexID="v2", graph=graph)
		third =  Vertex(vertexID="v3", graph=graph)
		first.EdgeToVertex(second)

		first.Delete()
		second.EdgeToVertex(third)

		self.assertEqual(1, graph.ComponentCount)
		self.assertSetEqual({second, third}, third.Component.Vertices)

	def test_Vertex_Views(self) -> None:
		graph =  Graph()
		first =  Vertex(vertexID="v1", graph=graph)
		second = Vertex(vertexID="v2", graph=graph)
		both =   View(graph, name="both", vertices=(first, second))
		other =  View(graph, name="other", vertices=(second, ))

		first.Delete()

		self.assertSetEqual({second}, both.Vertices)
		self.assertSetEqual({second}, other.Vertices)

	def test_AttributesAreClearedNotDropped(self) -> None:
		graph = Graph()
		first = Vertex(vertexID="v1", graph=graph)
		second = Vertex(vertexID="v2", graph=graph)
		edge = first.EdgeToVertex(second, edgeID="e1")
		edge["key"] = "value"

		edge.Delete()

		self.assertEqual(0, len(edge))
		self.assertNotIn("key", edge)

	def test_AttributesOfADeletedVertexAreQueryable(self) -> None:
		graph = Graph()
		vertex = Vertex(vertexID="v1", graph=graph)
		vertex["key"] = "value"

		vertex.Delete()

		self.assertEqual(0, len(vertex))
		self.assertNotIn("key", vertex)


class Value:
	"""A weak-referenceable vertex value: a weak reference to it tells if the vertex holding it was freed."""


def _graphHoldingValue(delete: bool) -> ref:
	"""
	Build a graph of a vertex, two edges, a subgraph with a link, a view and attributes, and drop every reference to it.

	:param delete: If ``True``, the graph is deleted before the last reference is dropped.
	:returns:      A weak reference to the value of one of the graph's vertices.
	"""
	value = Value()
	graph = Graph()
	first = Vertex(vertexID="v1", value=value, graph=graph)
	second = Vertex(vertexID="v2", graph=graph)
	first.EdgeToVertex(second, edgeID="e1")
	second.EdgeToVertex(first)
	subgraph = Subgraph(graph=graph, name="sub")
	inner = Vertex(vertexID="v3", subgraph=subgraph)
	other = Subgraph(graph=graph, name="other")
	inner.LinkToVertex(Vertex(vertexID="v4", subgraph=other), linkID="l1")
	View(graph, name="view", vertices=(first, second))
	first["key"] = "value"
	graph["key"] = "value"

	if delete:
		graph.Delete()

	return ref(value)


class GraphDeletion(Testcase):
	"""Deleting a graph deletes all of its elements and disconnects them from each other."""

	def test_Empty(self) -> None:
		graph = Graph()

		graph.Delete()

		self.assertEqual(0, graph.VertexCount)
		self.assertEqual(0, graph.EdgeCount)

	def test_Graph(self) -> None:
		graph = Graph()
		graph["key"] = "value"
		first = Vertex(vertexID="v1", graph=graph)
		second = Vertex(graph=graph)
		first["key"] = "value"
		edge = first.EdgeToVertex(second, edgeID="e1")
		edge["key"] = "value"
		second.EdgeToVertex(first)

		graph.Delete()

		self.assertEqual(0, graph.VertexCount)
		self.assertEqual(0, graph.EdgeCount)
		self.assertEqual(0, graph.ComponentCount)
		self.assertEqual(0, len(graph))
		self.assertEqual(0, len(first.OutboundEdges))
		self.assertEqual(0, len(first.InboundEdges))
		self.assertEqual(0, len(second.OutboundEdges))
		self.assertEqual(0, len(second.InboundEdges))
		self.assertEqual(0, len(first))
		self.assertEqual(0, len(edge))

	def test_Subgraphs(self) -> None:
		graph = Graph()
		outer = Subgraph(graph=graph, name="outer")
		inner = Subgraph(graph=graph, name="inner")
		first = Vertex(vertexID="v1", subgraph=outer)
		second = Vertex(vertexID="v2", subgraph=outer)
		third = Vertex(vertexID="v3", subgraph=inner)
		first.EdgeToVertex(second, edgeID="e1")
		first.LinkToVertex(third, linkID="l1")
		outer["key"] = "value"

		graph.Delete()

		self.assertEqual(0, graph.SubgraphCount)
		self.assertEqual(0, outer.VertexCount)
		self.assertEqual(0, outer.EdgeCount)
		self.assertEqual(0, outer.LinkCount)
		self.assertEqual(0, inner.VertexCount)
		self.assertEqual(0, inner.LinkCount)
		self.assertEqual(0, len(outer))
		self.assertEqual(0, len(first.OutboundEdges))
		self.assertEqual(0, len(first.OutboundLinks))
		self.assertEqual(0, len(third.InboundLinks))

	def test_ViewsAndComponents(self) -> None:
		graph = Graph()
		first = Vertex(vertexID="v1", graph=graph)
		second = Vertex(vertexID="v2", graph=graph)
		Vertex(vertexID="v3", graph=graph)
		first.EdgeToVertex(second)
		view = View(graph, name="view", vertices=(first, second))
		component = first.Component

		graph.Delete()

		self.assertEqual(0, graph.ViewCount)
		self.assertEqual(0, graph.ComponentCount)
		self.assertEqual(0, view.VertexCount)
		self.assertEqual(0, component.VertexCount)

	def test_FilledAgain(self) -> None:
		graph = Graph()
		Vertex(vertexID="v1", graph=graph)

		graph.Delete()
		vertex = Vertex(vertexID="v1", graph=graph)

		self.assertEqual(1, graph.VertexCount)
		self.assertIs(vertex, graph.GetVertexByID("v1"))

	@mark.skipif(CurrentPlatform.IsPyPy, reason="PyPy doesn't count references.")
	def test_ReferenceCounting(self) -> None:
		"""Without the cyclic garbage collector, a deleted graph is freed as soon as the last reference is dropped."""
		wasEnabled = gc_isenabled()
		gc_disable()
		try:
			self.assertIsNone(_graphHoldingValue(delete=True)())
		finally:
			if wasEnabled:
				gc_enable()

	@mark.skipif(CurrentPlatform.IsPyPy, reason="PyPy doesn't count references.")
	def test_ReferenceCounting_WithoutDelete(self) -> None:
		"""Without the cyclic garbage collector, a graph, which wasn't deleted, stays in memory: it has reference cycles."""
		wasEnabled = gc_isenabled()
		gc_disable()
		try:
			self.assertIsNotNone(_graphHoldingValue(delete=False)())
		finally:
			if wasEnabled:
				gc_enable()


class Reversing(Testcase):
	"""Reversing a single edge or link moves it between the inbound and outbound lists of both vertices."""

	def test_Edge(self) -> None:
		graph = Graph()
		first = Vertex(vertexID="v1", graph=graph)
		second = Vertex(vertexID="v2", graph=graph)
		edge = first.EdgeToVertex(second, edgeID="e1")

		edge.Reverse()

		self.assertIs(second, edge.Source)
		self.assertIs(first, edge.Destination)
		self.assertEqual(0, len(first.OutboundEdges))
		self.assertEqual(1, len(first.InboundEdges))
		self.assertEqual(1, len(second.OutboundEdges))
		self.assertEqual(0, len(second.InboundEdges))

	def test_Link(self) -> None:
		graph = Graph()
		outer = Subgraph(graph=graph, name="outer")
		inner = Subgraph(graph=graph, name="inner")
		first = Vertex(vertexID="v1", subgraph=outer)
		second = Vertex(vertexID="v2", subgraph=inner)
		link = first.LinkToVertex(second, linkID="l1")

		link.Reverse()

		self.assertIs(second, link.Source)
		self.assertIs(first, link.Destination)
		self.assertEqual(0, len(first.OutboundLinks))
		self.assertEqual(1, len(first.InboundLinks))
		self.assertEqual(1, len(second.OutboundLinks))
		self.assertEqual(0, len(second.InboundLinks))


class Consistency(Testcase):
	"""Vertices, graph and subgraphs agree on their edges and links after refused and removed ones."""

	def _AssertConsistent(self, graph: Graph) -> None:
		"""
		Assert that each edge and link is registered where it belongs to, and is listed by its two vertices only.

		:param graph: The graph to check.
		"""
		containers = (graph, *graph.Subgraphs)
		vertices =   [vertex for container in containers for vertex in container.IterateVertices()]
		for container in containers:
			for edge in container.IterateEdges():
				self.assertIs(container, graph if edge.Source._subgraph is None else edge.Source._subgraph)

			for link in container.IterateLinks():
				if link.Source._subgraph is None or link.Destination._subgraph is None:
					self.assertIs(container, graph)
				else:
					self.assertIn(container, (link.Source._subgraph, link.Destination._subgraph))

		edges = {edge for container in containers for edge in container.IterateEdges()}
		self.assertSetEqual(edges, {edge for vertex in vertices for edge in vertex.OutboundEdges})
		self.assertSetEqual(edges, {edge for vertex in vertices for edge in vertex.InboundEdges})
		self.assertEqual(len(edges), sum(vertex.OutboundEdgeCount for vertex in vertices))
		self.assertEqual(len(edges), sum(vertex.InboundEdgeCount for vertex in vertices))

		links = {link for container in containers for link in container.IterateLinks()}
		self.assertSetEqual(links, {link for vertex in vertices for link in vertex.OutboundLinks})
		self.assertSetEqual(links, {link for vertex in vertices for link in vertex.InboundLinks})
		self.assertEqual(len(links), sum(vertex.OutboundLinkCount for vertex in vertices))
		self.assertEqual(len(links), sum(vertex.InboundLinkCount for vertex in vertices))

		for vertex in vertices:
			for edge in vertex.OutboundEdges:
				self.assertIs(vertex, edge.Source)

			for edge in vertex.InboundEdges:
				self.assertIs(vertex, edge.Destination)

			for link in vertex.OutboundLinks:
				self.assertIs(vertex, link.Source)

			for link in vertex.InboundLinks:
				self.assertIs(vertex, link.Destination)

	def test_RemoveEdges_Adjacent(self) -> None:
		"""All selected edges are removed, also if they follow each other."""
		for hasID in (False, True):
			with self.subTest(hasID=hasID):
				graph =    Graph()
				vertices = [Vertex(vertexID=i, graph=graph) for i in range(6)]
				for i in range(5):
					vertices[i].EdgeToVertex(vertices[i + 1], edgeID=i if hasID else None, edgeWeight=i)

				graph.RemoveEdges(lambda edge: edge.Weight != 2)

				self.assertListEqual([2], [edge.Weight for edge in graph.IterateEdges()])
				self._AssertConsistent(graph)

	def test_RemoveLinks_Subgraphs(self) -> None:
		"""A link between two subgraphs is removed from both, with and without a predicate."""
		for predicate in (None, lambda link: True):
			for hasID in (False, True):
				with self.subTest(predicate=predicate is not None, hasID=hasID):
					graph =     Graph()
					subgraphs = [Subgraph(graph, name=name) for name in ("sub1", "sub2", "sub3")]
					vertices =  [[Vertex(vertexID=i, subgraph=subgraph) for i in range(4)] for subgraph in subgraphs]
					inGraph =   Vertex(vertexID="v", graph=graph)
					for i in range(4):
						vertices[0][i].LinkToVertex(vertices[1][i], linkID=f"a{i}" if hasID else None)

					kept =    vertices[1][0].LinkToVertex(vertices[2][0], linkID="b" if hasID else None)
					ofGraph = vertices[0][0].LinkToVertex(inGraph, linkID="c" if hasID else None)

					subgraphs[0].RemoveLinks(predicate)

					self.assertEqual(0, subgraphs[0].LinkCount)
					self.assertListEqual([kept], list(subgraphs[1].IterateLinks()))
					self.assertListEqual([ofGraph], list(graph.IterateLinks()))
					self._AssertConsistent(graph)

					graph.RemoveLinks(predicate)

					self.assertEqual(0, graph.LinkCount)
					self.assertEqual(0, inGraph.LinkCount)
					self._AssertConsistent(graph)

	def test_ReverseLinks_Subgraphs(self) -> None:
		"""Reversing the links of a subgraph or graph also updates the vertices outside of it."""
		graph =     Graph()
		subgraphs = [Subgraph(graph, name=name) for name in ("sub1", "sub2")]
		first =     Vertex(vertexID="v1", subgraph=subgraphs[0])
		second =    Vertex(vertexID="v2", subgraph=subgraphs[1])
		third =     Vertex(vertexID="v3", graph=graph)
		links =     [first.LinkToVertex(second), second.LinkToVertex(first, linkID="l2")]
		ofGraph =   first.LinkToVertex(third)

		subgraphs[0].ReverseLinks()

		self.assertListEqual([(second, first), (first, second)], [(link.Source, link.Destination) for link in links])
		self.assertIs(first, ofGraph.Source)
		self._AssertConsistent(graph)

		graph.ReverseLinks()

		self.assertIs(third, ofGraph.Source)
		self._AssertConsistent(graph)

	def test_DuplicateEdgeID(self) -> None:
		"""An edge refused for its ID isn't attached to the vertices, and connects no components."""
		for isInSubgraph in (False, True):
			for methodName in ("EdgeToVertex", "EdgeFromVertex"):
				with self.subTest(isInSubgraph=isInSubgraph, method=methodName):
					graph =                Graph()
					subgraph =             Subgraph(graph, name="sub") if isInSubgraph else None
					first, second, third = (Vertex(vertexID=i, graph=graph, subgraph=subgraph) for i in range(3))
					edge =                 first.EdgeToVertex(second, edgeID="e1")

					with self.assertRaises(DuplicateEdgeError) as context:
						getattr(first, methodName)(third, edgeID="e1")

					container = "subgraph" if isInSubgraph else "graph"
					self.assertEqual(f"Edge ID 'e1' already exists in this {container}.", str(context.exception))
					self.assertListEqual([edge], list((subgraph if isInSubgraph else graph).IterateEdges()))
					self.assertEqual(0, third.EdgeCount)
					self.assertIsNot(first.Component, third.Component)
					self._AssertConsistent(graph)

	def test_DuplicateEdgeID_NewVertex(self) -> None:
		"""If the edge is refused for its ID, no vertex is created."""
		for isInSubgraph in (False, True):
			for methodName in ("EdgeToNewVertex", "EdgeFromNewVertex"):
				with self.subTest(isInSubgraph=isInSubgraph, method=methodName):
					graph =          Graph()
					subgraph =       Subgraph(graph, name="sub") if isInSubgraph else None
					first, second = (Vertex(vertexID=i, graph=graph, subgraph=subgraph) for i in range(2))
					first.EdgeToVertex(second, edgeID="e1")

					with self.assertRaises(DuplicateEdgeError) as context:
						getattr(first, methodName)(vertexID="new", edgeID="e1")

					self.assertEqual("e1", context.exception.EdgeID)
					self.assertEqual(2, (subgraph if isInSubgraph else graph).VertexCount)
					self.assertEqual(1, len(graph.Components))
					self._AssertConsistent(graph)

	def test_SameEdgeID_GraphAndSubgraph(self) -> None:
		"""An edge ID is unique in its graph or subgraph, not across them."""
		for methodName in ("EdgeToVertex", "EdgeFromVertex"):
			with self.subTest(method=methodName):
				graph =    Graph()
				subgraph = Subgraph(graph, name="sub")
				vertices = [Vertex(vertexID=i, graph=graph) for i in range(2)]
				getattr(vertices[0], methodName)(vertices[1], edgeID="e1")
				vertices = [Vertex(vertexID=i, subgraph=subgraph) for i in range(2)]
				getattr(vertices[0], methodName)(vertices[1], edgeID="e1")

				self.assertEqual(1, graph.EdgeCount)
				self.assertEqual(1, subgraph.EdgeCount)
				self._AssertConsistent(graph)

	def test_NewVertex_Subgraph(self) -> None:
		"""A new vertex connected to a vertex of a subgraph is created in that subgraph."""
		graph =    Graph()
		subgraph = Subgraph(graph, name="sub")
		vertex =   Vertex(vertexID="v1", subgraph=subgraph)

		outbound = vertex.EdgeToNewVertex(vertexID="v2", edgeID="e1")
		inbound =  vertex.EdgeFromNewVertex(vertexID="v3")

		self.assertIs(subgraph, outbound.Destination._subgraph)
		self.assertIs(subgraph, inbound.Source._subgraph)
		self.assertEqual(0, graph.VertexCount)
		self.assertEqual(3, subgraph.VertexCount)
		self.assertEqual(2, subgraph.EdgeCount)
		self._AssertConsistent(graph)

	def test_DuplicateLinkID_Components(self) -> None:
		"""A link refused for its ID connects no components."""
		graph =                Graph()
		first, second, third = (Vertex(vertexID="v", subgraph=Subgraph(graph, name=f"sub{i}")) for i in range(3))
		first.LinkToVertex(second, linkID="l1")

		with self.assertRaises(DuplicateLinkError):
			third.LinkToVertex(second, linkID="l1")

		self.assertIsNot(second.Component, third.Component)
		self._AssertConsistent(graph)

	def test_DuplicateVertexID_Components(self) -> None:
		"""A vertex refused for its ID leaves no component behind."""
		graph = Graph()
		Vertex(vertexID="v1", graph=graph)

		with self.assertRaises(DuplicateVertexError):
			Vertex(vertexID="v1", graph=graph)

		self.assertEqual(1, len(graph.Components))

	def test_RandomGraphs(self) -> None:
		"""Random edges and links are removed and reversed in random containers."""
		random = Random(4711)
		for _ in range(50):
			graph =      Graph()
			containers = [graph, *(Subgraph(graph, name=f"sub{i}") for i in range(3))]
			vertices =   []
			for i in range(16):
				container = random.choice(containers)
				vertices.append(Vertex(vertexID=i, graph=graph, subgraph=None if container is graph else container))

			for i in range(60):
				first, second = random.sample(vertices, 2)
				identifier =    i if random.random() < 0.5 else None
				if first._subgraph is second._subgraph:
					first.EdgeToVertex(second, edgeID=identifier, edgeWeight=i)
				else:
					first.LinkToVertex(second, linkID=identifier, linkWeight=i)

			self._AssertConsistent(graph)
			for _ in range(8):
				container = random.choice(containers)
				remainder = random.randrange(4)
				predicate = random.choice((None, lambda element: element.Weight % 4 == remainder))
				method =    random.choice(("RemoveEdges", "RemoveLinks", "ReverseEdges", "ReverseLinks"))
				with self.subTest(method=method, predicate=predicate is not None):
					getattr(container, method)(predicate)

					self._AssertConsistent(graph)

			graph.Delete()
			self.assertEqual(0, sum(vertex.EdgeCount + vertex.LinkCount for vertex in vertices))


class TypeHints(Testcase):
	def test_FieldAnnotations(self) -> None:
		"""The field annotations name every type parameter of the classes they use."""
		import pyTooling.Graph

		for cls in (Vertex, Edge, Link, BaseGraph, BaseWithVertices, Subgraph, View, Component, Graph):
			with self.subTest(cls=cls.__name__):
				get_type_hints(cls, vars(pyTooling.Graph))

	def test_PropertyNamedLikeAClass(self) -> None:
		"""A field's annotation names the class, although the class body has a property of that name."""
		import pyTooling.Graph

		self.assertIs(Graph, get_type_hints(Subgraph, vars(pyTooling.Graph))["_graph"])
		self.assertIs(Graph, get_type_hints(BaseWithVertices, vars(pyTooling.Graph))["_graph"].__origin__)
		self.assertIs(Component, get_type_hints(Vertex, vars(pyTooling.Graph))["_component"])
		self.assertIs(Graph, get_type_hints(SameGraphError, vars(pyTooling.Graph))["_graph"])

	def test_Kind(self) -> None:
		"""An edge's and a link's kind is the last type parameter of its class."""
		self.assertIs(EdgeKindType, Edge.__parameters__[3])
		self.assertIs(LinkKindType, Link.__parameters__[3])
		self.assertIs(EdgeKindType, get_type_hints(BaseEdge.Kind.fget)["return"])

