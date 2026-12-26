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
Unit tests for :mod:`pyTooling.Graph.Layout.Compound`: compound vertices of the layered layout, whose box holds the
layouts of subgraphs.
"""
from typing                         import Generator, Optional as Nullable, Sequence

from pyTooling.Cartesian2D          import Size2D, BoundingBox2D
from pyTooling.Graph                import Graph, Subgraph, Vertex, Edge, NotInSameGraph
from pyTooling.Graph.Layout         import LayoutDirection, LayoutError, DuplicateRegionError, PortSide, Port, \
                                           VertexPlacement, RegionPlacement, GraphLayout
from pyTooling.Graph.Layout.Layered import EdgeRouting, GroupLayout, LayeredLayout
from pyTooling.Testing              import Testcase

from tests.unit.Graph.Layout.Corpus import boxOverlaps, routesThroughBoxes, routeOverlaps, endsOffBorders, \
                                           portsOffSides, labelOverlaps, frameErrors


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


EPSILON = 1e-6
"""Tolerance of comparing coordinates."""


def statechart() -> tuple[Graph, dict[str, Vertex]]:
	"""
	Return a DMA controller's statechart: ``Operational`` is a composite state with the regions ``control`` and ``link``.

	``Transfer`` of region ``control`` is a composite state with one region ``burst``. The key ``regions`` of a composite
	state's vertex holds its subgraphs.

	:returns: A 2-tuple consisting of:

	          * The graph.
	          * The vertices by name.
	"""
	graph =   Graph(name="DMA")
	control = Subgraph(graph, name="control")
	link =    Subgraph(graph, name="link")
	burst =   Subgraph(graph, name="burst")
	states =  {}
	for parent, names in (
		(graph,   ("PowerOff", "Operational", "Error")),
		(control, ("Idle", "Fetch", "Transfer")),
		(link,    ("Down", "Up")),
		(burst,   ("Address", "Data"))
	):
		for name in names:
			container =    {"graph": graph} if parent is graph else {"subgraph": parent}
			states[name] = Vertex(vertexID=name, **container)

	for source, destination, event in (
		("PowerOff",    "Operational", "power"),
		("Operational", "PowerOff",    "reset"),
		("Operational", "Error",       "fatal"),
		("Error",       "PowerOff",    "clear"),
		("Idle",        "Fetch",       "start"),
		("Fetch",       "Transfer",    "valid"),
		("Transfer",    "Idle",        "done"),
		("Transfer",    "Transfer",    "next"),
		("Down",        "Up",          "trained"),
		("Up",          "Down",        "loss"),
		("Address",     "Data",        None),
		("Data",        "Address",     None)
	):
		states[source].EdgeToVertex(states[destination], edgeValue=event)

	states["Operational"]["regions"] = (control, link)
	states["Transfer"]["regions"] =    (burst, )
	graph.EntryPoints =   (states["PowerOff"], )
	control.EntryPoints = (states["Idle"], )
	link.EntryPoints =    (states["Down"], )
	burst.EntryPoints =   (states["Address"], )
	return graph, states


def regions(vertex: Vertex) -> Nullable[Sequence[Subgraph]]:
	"""
	Return the subgraphs of a compound vertex: the value of its key ``regions``.

	:param vertex: The vertex.
	:returns:      The subgraphs, or ``None``, if the vertex isn't a compound vertex.
	"""
	return vertex["regions"] if "regions" in vertex else None


def stateGroups(vertex: Vertex) -> Nullable[str]:
	"""
	Return the group of a state of :func:`statechart`: groups on every level, nested ones in region ``burst``.

	``active`` holds the composite state ``Operational``, ``busy`` the composite state ``Transfer``; both regions of
	``Operational`` have a group ``wait``.

	:param vertex: The vertex.
	:returns:      The group's path, or ``None`` for a state outside of groups.
	"""
	return {
		"Operational": "active",
		"Error":       "active",
		"Idle":        "wait",
		"Fetch":       "busy",
		"Transfer":    "busy",
		"Down":        "wait",
		"Address":     "beat",
		"Data":        "beat/data"
	}.get(vertex.ID, None)


def iterateLayouts(layout: GraphLayout) -> Generator[GraphLayout, None, None]:
	"""
	Iterate a layout and the layouts of all regions in it.

	:param layout: The layout.
	:returns:      A generator to iterate the layouts, an enclosing one first.
	"""
	yield layout
	for placement in layout.Placements:
		for region in placement.Regions:
			yield from iterateLayouts(region.Layout)


def inside(inner: BoundingBox2D[float], outer: BoundingBox2D[float], distance: float = 0.0) -> bool:
	"""
	Check, if a box is inside another box, at least a distance away from its border.

	:param inner:    The inner box.
	:param outer:    The outer box.
	:param distance: Optional, the distance. Default: ``0.0``.
	:returns:        ``True``, if the box is inside.
	"""
	return (
		inner.MinX >= outer.MinX + distance - EPSILON and inner.MinY >= outer.MinY + distance - EPSILON and
		inner.MaxX <= outer.MaxX - distance + EPSILON and inner.MaxY <= outer.MaxY - distance + EPSILON
	)


def overlap(first: BoundingBox2D[float], second: BoundingBox2D[float]) -> bool:
	"""
	Check, if two boxes overlap.

	:param first:  The first box.
	:param second: The second box.
	:returns:      ``True``, if the boxes share an area.
	"""
	return (
		min(first.MaxX, second.MaxX) - max(first.MinX, second.MinX) > EPSILON and
		min(first.MaxY, second.MaxY) - max(first.MinY, second.MinY) > EPSILON
	)


class CompoundTestcase(Testcase):
	"""Base-class of the testcases checking a layout with compound vertices."""

	def _Check(self, layout: GraphLayout, padding: float = 16) -> None:
		"""
		Check the invariants of each layout: no box overlaps, no route through a box, or on another one
		without a common end, ends at borders.

		:param layout:  The outermost layout.
		:param padding: Optional, the region padding of the layout. Default: ``16``.
		"""
		for inner in iterateLayouts(layout):
			self.assertEqual([], boxOverlaps(inner))
			self.assertEqual([], routesThroughBoxes(inner))
			self.assertEqual([], routeOverlaps(inner, buses=True))
			self.assertEqual([], endsOffBorders(inner))
			self.assertEqual([], portsOffSides(inner))
			self.assertEqual([], labelOverlaps(inner))
			for placement in inner.Placements:
				self._CheckRegions(placement, layout.Direction, padding)

	def _CheckRegions(self, placement: VertexPlacement, direction: LayoutDirection, padding: float) -> None:
		"""
		Check, that the regions of a placement fill its box below the header, and hold their layouts.

		:param placement: The placement.
		:param direction: The direction of the ranks.
		:param padding:   The region padding.
		"""
		self.assertEqual(len(placement.Regions) > 0, placement.IsCompound)
		if not placement.IsCompound:
			return

		box = placement.BoundingBox
		top = box.MinY + (0 if placement.Header is None else placement.Header)
		x =   box.MinX
		y =   top
		for region in placement.Regions:
			inner = region.BoundingBox
			self.assertIs(placement, region.Parent)
			self.assertIs(region, region.Layout.Parent)
			self.assertIs(region.Graph, region.Layout.Graph)
			self.assertAlmostEqual(x, inner.MinX)
			self.assertAlmostEqual(y, inner.MinY)
			if direction.IsHorizontal:
				self.assertAlmostEqual(box.MaxX, inner.MaxX)
				y = inner.MaxY
			else:
				self.assertAlmostEqual(box.MaxY, inner.MaxY)
				x = inner.MaxX

			if region.Layout.PlacementCount > 0:
				self.assertTrue(inside(region.Layout.BoundingBox, inner, padding))

		if direction.IsHorizontal:
			self.assertAlmostEqual(box.MaxY, y)
		else:
			self.assertAlmostEqual(box.MaxX, x)


class Settings(Testcase):
	def test_RegionPadding(self) -> None:
		self.assertEqual(16, LayeredLayout().RegionPadding)
		self.assertEqual(5, LayeredLayout(regionPadding=5).RegionPadding)

	def test_RegionPadding_Exceptions(self) -> None:
		for value, exceptionType, message in (
			(None, ValueError, "Parameter 'regionPadding' is None."),
			("5",  TypeError,  "Parameter 'regionPadding' is not of type 'float' or 'int'."),
			(-1,   ValueError, "Parameter 'regionPadding' is negative.")
		):
			with self.subTest(value=value):
				with self.assertRaises(exceptionType) as context:
					LayeredLayout(regionPadding=value)

				self.assertEqual(message, str(context.exception))

	def test_Children_NotCallable(self) -> None:
		with self.assertRaises(TypeError) as context:
			LayeredLayout(children=1)

		self.assertEqual("Parameter 'children' is not callable.", str(context.exception))


class Regions(CompoundTestcase):
	def test_Regions(self) -> None:
		"""The composite state holds both regions, the inner composite state one; every state is placed in its layout."""
		graph, states = statechart()
		layout =        LayeredLayout(children=regions).Compute(graph)

		self._Check(layout)
		self.assertIsNone(layout.Parent)
		self.assertEqual(["PowerOff", "Operational", "Error"], [placement.Label for placement in layout.Placements])
		self.assertEqual(4, layout.RouteCount)
		self.assertEqual((), layout.OmittedEdges)

		operational = layout.GetPlacement(states["Operational"])
		self.assertTrue(operational.IsCompound)
		self.assertEqual(18, operational.Header)
		self.assertEqual(["control", "link"], [region.Graph.Name for region in operational.Regions])
		self.assertFalse(layout.GetPlacement(states["Error"]).IsCompound)
		self.assertEqual((), layout.GetPlacement(states["Error"]).Regions)

		control = operational.Regions[0].Layout
		link =    operational.Regions[1].Layout
		self.assertEqual(3, control.PlacementCount)
		self.assertEqual(4, control.RouteCount)
		self.assertEqual(2, link.PlacementCount)
		self.assertEqual(2, link.RouteCount)

		transfer = control.GetPlacement(states["Transfer"])
		self.assertEqual(["burst"], [region.Graph.Name for region in transfer.Regions])
		self.assertEqual(2, transfer.Regions[0].Layout.PlacementCount)

	def test_Order(self) -> None:
		"""The regions follow each other along the ranks: side by side, or below each other for columns."""
		graph, states = statechart()
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(direction=direction, children=regions).Compute(graph)
				self._Check(layout)
				control, link = layout.GetPlacement(states["Operational"]).Regions
				if direction.IsHorizontal:
					self.assertEqual(control.BoundingBox.MaxY, link.BoundingBox.MinY)
				else:
					self.assertEqual(control.BoundingBox.MaxX, link.BoundingBox.MinX)

	def test_EdgeRouting(self) -> None:
		graph, _ = statechart()
		for routing in EdgeRouting:
			with self.subTest(routing=routing.name):
				self._Check(LayeredLayout(edgeRouting=routing, children=regions).Compute(graph))

	def test_EdgeLabels(self) -> None:
		"""Edges inside a region and at the compound vertex have labels; each region keeps its padding from them."""
		graph, states = statechart()
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction, edgeLabel=lambda edge: edge.Value, children=regions
				).Compute(graph)
				self._Check(layout)
				labels = [label.Label for inner in iterateLayouts(layout) for route in inner.Routes for label in route.Labels]
				self.assertEqual(
					["clear", "done", "fatal", "loss", "next", "power", "reset", "start", "trained", "valid"], sorted(labels)
				)

	def test_SameLayout(self) -> None:
		"""A region's content has the same layout as its subgraph has alone, moved into the region."""
		graph, states = statechart()
		layout =        LayeredLayout(children=regions).Compute(graph)
		region =        layout.GetPlacement(states["Operational"]).Regions[1]
		alone =         LayeredLayout().Compute(region.Graph)
		dx =            region.BoundingBox.MinX + 16
		dy =            region.BoundingBox.MinY + 16
		for placement in alone.Placements:
			moved = region.Layout.GetPlacement(placement.Vertex).BoundingBox
			self.assertAlmostEqual(placement.BoundingBox.MinX + dx, moved.MinX)
			self.assertAlmostEqual(placement.BoundingBox.MinY + dy, moved.MinY)

		for route in alone.Routes:
			for point, moved in zip(route.Points, region.Layout.GetRoute(route.Edge).Points):
				self.assertAlmostEqual(point.X + dx, moved.X)
				self.assertAlmostEqual(point.Y + dy, moved.Y)

	def test_RegionPadding(self) -> None:
		graph, _ = statechart()
		for padding in (0, 5, 30):
			with self.subTest(padding=padding):
				self._Check(LayeredLayout(regionPadding=padding, children=regions).Compute(graph), padding)

	def test_Label(self) -> None:
		"""The header is as high as the label; the box is as wide as a long label; without label, there is no header."""
		graph, states = statechart()
		operational =   states["Operational"]
		for label, header in (
			("x" * 200,         18),
			("Operational\nx",  30),
			("",                None)
		):
			with self.subTest(label=label):
				layout = LayeredLayout(
					label=lambda vertex, text=label: text if vertex is operational else vertex.ID, children=regions
				).Compute(graph)
				self._Check(layout)
				placement = layout.GetPlacement(operational)
				self.assertEqual(header, placement.Header)
				self.assertGreaterEqual(placement.BoundingBox.Width, len(label.split("\n")[0]) * 6)

	def test_Size(self) -> None:
		"""A larger size from the size function grows the last region."""
		graph, states = statechart()
		operational =   states["Operational"]
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction, size=lambda vertex: Size2D(900, 800) if vertex is operational else None, children=regions
				).Compute(graph)
				self._Check(layout)
				self.assertAlmostEqual(900, layout.GetPlacement(operational).BoundingBox.Width)
				self.assertAlmostEqual(800, layout.GetPlacement(operational).BoundingBox.Height)

	def test_Ports(self) -> None:
		"""Edges end at the named ports of a compound vertex; the content keeps off the ports' labels."""
		graph, states = statechart()
		operational =   states["Operational"]
		sides =         {side.name: Port(side, label=f"{side.name} side") for side in PortSide}

		def portOf(vertex: Vertex, edge: Edge) -> Nullable[str]:
			"""
			Nested function returning the named port of an edge's end: ``East`` for outbound, ``West`` for inbound edges.

			:param vertex: The vertex.
			:param edge:   The edge.
			:returns:      The name, or ``None`` for a vertex other than the composite state.
			"""
			if vertex is not operational:
				return None

			return "East" if vertex is edge.Source else "West"

		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction,
					ports=lambda vertex: sides if vertex is operational else None,
					edgePort=portOf,
					children=regions
				).Compute(graph)
				self._Check(layout)
				placement = layout.GetPlacement(operational)
				self.assertEqual(["East", "North", "South", "West"], sorted(placement.Ports))
				self.assertIs(placement.Ports["West"], layout.GetRoute(states["PowerOff"].OutboundEdges[0]).DestinationPort)
				for port in placement.Ports.values():
					for region in placement.Regions:
						self.assertFalse(overlap(port.LabelBoundingBox, region.Layout.BoundingBox))

	def test_BorderPorts(self) -> None:
		"""The outermost layout has a frame with border ports; a region has none."""
		graph, states = statechart()
		layout = LayeredLayout(borderPorts=True, children=regions).Compute(
			graph, (states["PowerOff"], states["Operational"])
		)

		self._Check(layout)
		self.assertEqual(2, layout.BorderPortCount)
		self.assertIsNotNone(layout.Frame)
		for region in layout.GetPlacement(states["Operational"]).Regions:
			self.assertIsNone(region.Layout.Frame)

	def test_EmptyRegion(self) -> None:
		"""A region without vertices is as large as its padding; without regions, a vertex is no compound vertex."""
		graph =  Graph()
		empty =  Subgraph(graph)
		first =  Vertex(vertexID="first", graph=graph)
		second = Vertex(vertexID="second", graph=graph)
		layout = LayeredLayout(children=lambda vertex: (empty, ) if vertex is first else ()).Compute(graph)

		self._Check(layout)
		placement = layout.GetPlacement(first)
		self.assertAlmostEqual(18 + 2 * 16, placement.BoundingBox.Height)
		self.assertEqual(0, placement.Regions[0].Layout.PlacementCount)
		self.assertFalse(layout.GetPlacement(second).IsCompound)

	def test_Subgraph(self) -> None:
		"""A subgraph is laid out as the outermost graph, too."""
		graph, states = statechart()
		layout =        LayeredLayout(children=regions).Compute(states["Operational"]["regions"][0])

		self._Check(layout)
		self.assertTrue(layout.GetPlacement(states["Transfer"]).IsCompound)

	def test_Selection(self) -> None:
		"""With selected vertices, a vertex may be drawn without its regions."""
		graph, states = statechart()
		layout = LayeredLayout(
			children=lambda vertex: regions(vertex) if vertex is states["Transfer"] else None
		).Compute(graph, graph.IterateVertices())

		self._Check(layout)
		self.assertFalse(layout.GetPlacement(states["Operational"]).IsCompound)

	def test_Links(self) -> None:
		"""Links aren't routed, but listed in the outermost layout."""
		graph, states = statechart()
		outbound =      states["PowerOff"].LinkToVertex(states["Up"])
		between =       states["Idle"].LinkToVertex(states["Data"])
		layout =        LayeredLayout(children=regions).Compute(graph)

		self._Check(layout)
		self.assertEqual({outbound, between}, set(layout.OmittedEdges))
		self.assertEqual((), layout.GetPlacement(states["Operational"]).Regions[0].Layout.OmittedEdges)
		self.assertEqual((), LayeredLayout().Compute(graph, graph.IterateVertices()).OmittedEdges)


class Groups(CompoundTestcase):
	"""Groups and compound vertices in one layout."""

	def _CheckGroups(self, layout: GraphLayout) -> None:
		"""
		Check the groups of :func:`stateGroups` in each layout: every vertex is inside of its groups' frames only, and the
		frames, vertices and routes of a region are inside of it.

		:param layout: The outermost layout.
		"""
		for inner in iterateLayouts(layout):
			self.assertEqual([], frameErrors(inner, stateGroups))
			paths = {
				"/".join(path.split("/")[:depth]) for placement in inner.Placements
				if (path := stateGroups(placement.Vertex)) is not None for depth in range(1, path.count("/") + 2)
			}
			self.assertEqual(paths, {group.Path for group in inner.Groups})
			for group in inner.Groups:
				self.assertIs(inner, group.Parent)

			if inner.Parent is not None:
				self.assertTrue(inside(inner.BoundingBox, inner.Parent.BoundingBox, 16))

	def test_Groups(self) -> None:
		"""Groups in regions, and compound vertices in groups, on every level and in every direction."""
		graph, _ = statechart()
		for groupLayout in GroupLayout:
			for direction in LayoutDirection:
				with self.subTest(groupLayout=groupLayout.name, direction=direction.name):
					layout = LayeredLayout(
						direction=direction,
						groupLayout=groupLayout,
						edgeLabel=lambda edge: edge.Value,
						group=stateGroups,
						children=regions
					).Compute(graph)
					self._Check(layout)
					self._CheckGroups(layout)
					self.assertEqual(4, len(list(iterateLayouts(layout))))

	def test_EdgeRouting(self) -> None:
		graph, _ = statechart()
		for groupLayout in GroupLayout:
			for routing in EdgeRouting:
				with self.subTest(groupLayout=groupLayout.name, routing=routing.name):
					layout = LayeredLayout(
						edgeRouting=routing, groupLayout=groupLayout, group=stateGroups, children=regions
					).Compute(graph)
					self._Check(layout)
					self._CheckGroups(layout)

	def test_SamePath(self) -> None:
		"""Two regions with a group of the same path: each region has its own group."""
		graph, states = statechart()
		layout =        LayeredLayout(group=stateGroups, children=regions).Compute(graph)
		first, second = layout.GetPlacement(states["Operational"]).Regions

		waitInFirst =  next(group for group in first.Layout.Groups if group.Path == "wait")
		waitInSecond = next(group for group in second.Layout.Groups if group.Path == "wait")
		self.assertIsNot(waitInFirst, waitInSecond)
		self.assertTrue(inside(waitInFirst.BoundingBox, first.BoundingBox, 16))
		self.assertTrue(inside(waitInSecond.BoundingBox, second.BoundingBox, 16))

	def test_SameLayout(self) -> None:
		"""A region's groups have the same frames as its subgraph has alone, moved into the region."""
		graph, states = statechart()
		for groupLayout in GroupLayout:
			with self.subTest(groupLayout=groupLayout.name):
				settings = {"groupLayout": groupLayout, "group": stateGroups, "children": regions}
				region =   LayeredLayout(**settings).Compute(graph).GetPlacement(states["Operational"]).Regions[0]
				alone =    LayeredLayout(**settings).Compute(region.Graph)
				dx =       region.BoundingBox.MinX + 16
				dy =       region.BoundingBox.MinY + 16
				moved =    {group.Path: group.BoundingBox for group in region.Layout.Groups}
				self.assertEqual(["wait", "busy"], [group.Path for group in alone.Groups])
				for group in alone.Groups:
					self.assertAlmostEqual(group.BoundingBox.MinX + dx, moved[group.Path].MinX)
					self.assertAlmostEqual(group.BoundingBox.MinY + dy, moved[group.Path].MinY)
					self.assertAlmostEqual(group.BoundingBox.MaxX + dx, moved[group.Path].MaxX)
					self.assertAlmostEqual(group.BoundingBox.MaxY + dy, moved[group.Path].MaxY)

	def test_GroupVertex(self) -> None:
		"""A group in a region has a vertex, which is drawn as the group's frame."""
		graph, states = statechart()
		address =       states["Address"]
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction, group=stateGroups, groupVertex=lambda vertex: vertex is address, children=regions
				).Compute(graph)
				burst = [inner for inner in iterateLayouts(layout) if inner.Graph.Name == "burst"][0]
				beat =  next(group for group in burst.Groups if group.Path == "beat")
				self.assertIs(address, beat.Vertex)
				self.assertEqual(beat.BoundingBox, burst.GetPlacement(address).BoundingBox)
				self.assertTrue(inside(burst.GetPlacement(states["Data"]).BoundingBox, beat.BoundingBox, 16))
				self.assertTrue(inside(beat.BoundingBox, burst.Parent.BoundingBox, 16))
				self.assertEqual([], endsOffBorders(burst))

	def test_GroupVertex_Compound(self) -> None:
		"""A compound vertex isn't a group's vertex: the group's frame has no box for regions."""
		graph, states = statechart()
		operational =   states["Operational"]
		with self.assertRaises(LayoutError) as context:
			LayeredLayout(
				group=stateGroups, groupVertex=lambda vertex: vertex is operational, children=regions
			).Compute(graph)

		self.assertEqual("Group vertex function returned True for a compound vertex.", str(context.exception))
		self.assertEqual(
			[
				f"Got vertex {operational!r}.",
				"Return False from the group vertex function, or None from the children function."
			],
			context.exception.__notes__
		)

	def test_BorderPorts(self) -> None:
		"""The outermost layout has a frame with border ports; a region with groups has none."""
		graph, states = statechart()
		selection =     (states["PowerOff"], states["Operational"])
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				settings = {"direction": direction, "group": stateGroups, "children": regions}
				layout =   LayeredLayout(borderPorts=True, **settings).Compute(graph, selection)
				unframed = LayeredLayout(**settings).Compute(graph, selection)
				self._Check(layout)
				self._CheckGroups(layout)
				self.assertEqual(2, layout.BorderPortCount)
				self.assertIsNotNone(layout.Frame)
				placement = layout.GetPlacement(states["Operational"])
				expected =  unframed.GetPlacement(states["Operational"]).BoundingBox
				self.assertAlmostEqual(expected.Width, placement.BoundingBox.Width)
				self.assertAlmostEqual(expected.Height, placement.BoundingBox.Height)
				for region in placement.Regions:
					self.assertIsNone(region.Layout.Frame)


class Exceptions(Testcase):
	def _Raises(self, children: object, exceptionType: type[Exception], message: str) -> None:
		"""
		Check the exception raised by the layout of the statechart.

		:param children:      Return value of the children function for the composite state ``Operational``.
		:param exceptionType: Expected type of the exception.
		:param message:       Expected message of the exception.
		"""
		graph, states = statechart()
		operational =   states["Operational"]
		with self.assertRaises(exceptionType) as context:
			LayeredLayout(
				children=lambda vertex: children(graph, states) if vertex is operational else regions(vertex)
			).Compute(graph)

		self.assertEqual(message, str(context.exception))

	def test_Children_NoSequence(self) -> None:
		message = "Children function returned neither None nor a 'Sequence'."
		self._Raises(lambda graph, states: 1, TypeError, message)
		self._Raises(lambda graph, states: "control", TypeError, message)
		self._Raises(lambda graph, states: graph.Subgraphs, TypeError, message)

	def test_Children_NoSubgraph(self) -> None:
		message = "Children function returned an element, which is no 'Subgraph'."
		self._Raises(lambda graph, states: (graph, ), TypeError, message)
		self._Raises(lambda graph, states: (None, ), TypeError, message)

	def test_Children_OtherGraph(self) -> None:
		self._Raises(
			lambda graph, states: (Subgraph(Graph()), ),
			NotInSameGraph,
			"Children function returned a subgraph of another graph."
		)

	def test_Children_Twice(self) -> None:
		self._Raises(
			lambda graph, states: (states["Operational"]["regions"][0], ) * 2,
			LayoutError,
			"Children function returned a subgraph, which is laid out already."
		)

	def test_Children_Enclosing(self) -> None:
		"""A subgraph, which encloses the vertex, would be laid out without end."""
		graph, states = statechart()
		subgraph =      states["Operational"]["regions"][0]
		with self.assertRaises(LayoutError) as context:
			LayeredLayout(children=lambda vertex: (subgraph, ) if vertex is states["Transfer"] else None).Compute(subgraph)

		self.assertEqual("Children function returned a subgraph, which is laid out already.", str(context.exception))
		self.assertIn("The subgraph is the outermost graph of the layout.", context.exception.__notes__)

	def test_MissingSubgraph(self) -> None:
		graph, states = statechart()
		with self.assertRaises(LayoutError) as context:
			LayeredLayout(children=lambda vertex: None).Compute(graph)

		self.assertEqual("Graph has subgraphs, which no compound vertex holds.", str(context.exception))
		self.assertIn("Got 3 subgraphs: 'burst', 'control', 'link'.", context.exception.__notes__)


class DataModel(Testcase):
	def test_Region(self) -> None:
		graph =     Graph()
		subgraph =  Subgraph(graph, name="architecture")
		vertex =    Vertex(vertexID="block", graph=graph)
		box =       BoundingBox2D(0, 0, 40, 20)
		layout =    LayeredLayout().Compute(graph, (vertex, ))
		placement = VertexPlacement(vertex, "block", box, 0, 0)
		region =    RegionPlacement(subgraph, box, parent=placement)

		self.assertIs(subgraph, region.Graph)
		self.assertIs(box, region.BoundingBox)
		self.assertIs(placement, region.Parent)
		self.assertIsNone(region.Layout)
		self.assertEqual((region, ), placement.Regions)
		self.assertTrue(placement.IsCompound)
		self.assertEqual(f"<RegionPlacement 'architecture' {box!r}>", repr(region))

		inner = GraphLayout(subgraph, layout.Direction, layout.Font, layout.ArrowLength, parent=region)
		self.assertIs(inner, region.Layout)
		self.assertIs(region, inner.Parent)

	def test_Region_Exceptions(self) -> None:
		graph =    Graph()
		subgraph = Subgraph(graph)
		box =      BoundingBox2D(0, 0, 40, 20)
		for arguments, parent, exceptionType, message in (
			((None,     box),  None, ValueError, "Parameter 'graph' is None."),
			((graph,    box),  None, TypeError,  "Parameter 'graph' is not of type 'Subgraph'."),
			((subgraph, None), None, ValueError, "Parameter 'boundingBox' is None."),
			((subgraph, 1),    None, TypeError,  "Parameter 'boundingBox' is not of type 'BoundingBox2D'."),
			((subgraph, box),  1,    TypeError,  "Parameter 'parent' is not of type 'VertexPlacement'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					RegionPlacement(*arguments, parent=parent)

				self.assertEqual(message, str(context.exception))

	def test_Region_Duplicate(self) -> None:
		graph =     Graph()
		subgraph =  Subgraph(graph)
		box =       BoundingBox2D(0, 0, 40, 20)
		placement = VertexPlacement(Vertex(graph=graph), "", box, 0, 0)
		RegionPlacement(subgraph, box, parent=placement)
		RegionPlacement(Subgraph(graph), box, parent=placement)
		with self.assertRaises(DuplicateRegionError) as context:
			RegionPlacement(subgraph, box, parent=placement)

		self.assertEqual("Subgraph is placed at this vertex already.", str(context.exception))
		self.assertEqual(2, len(placement.Regions))

	def test_Layout_Exceptions(self) -> None:
		"""A region takes one layout, the one of its subgraph."""
		graph =     Graph()
		subgraph =  Subgraph(graph)
		region =    RegionPlacement(subgraph, BoundingBox2D(0, 0, 40, 20))
		direction = LayoutDirection.TopToBottom
		font =      LayeredLayout().Font
		with self.assertRaises(LayoutError) as context:
			GraphLayout(graph, direction, font, 8, parent=region)

		self.assertEqual("Layout isn't a layout of the region's subgraph.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			GraphLayout(subgraph, direction, font, 8, parent=graph)

		self.assertEqual("Parameter 'parent' is not of type 'RegionPlacement'.", str(context.exception))

		GraphLayout(subgraph, direction, font, 8, parent=region)
		with self.assertRaises(DuplicateRegionError) as context:
			GraphLayout(subgraph, direction, font, 8, parent=region)

		self.assertEqual("Region has a layout already.", str(context.exception))
