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
from random                         import Random
from typing                         import Any, Generator, Hashable, NamedTuple, Optional as Nullable, Sequence, Union

from pyTooling.Cartesian2D          import Point2D, Size2D, BoundingBox2D
from pyTooling.Graph                import Graph, Subgraph, Vertex, Edge, Link, NotInSameGraph
from pyTooling.Graph.Layout         import LayoutDirection, LayoutError, DuplicateRegionError, PortSide, Port, \
                                           NotInSameLayoutError, VertexPlacement, PortPlacement, RegionPlacement, \
                                           EdgeRoute, GraphLayout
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


def receiver(connected: Sequence[str] = ("rx", "clk", "rst", "data", "valid")) -> tuple[Graph, dict[str, Vertex]]:
	"""
	Return a UART receiver's block diagram: ``receiver`` is a hierarchical block, connected by links to its inner blocks.

	The key ``pins`` of an edge or link names the pins at its source and destination, or ``None`` for a terminal.

	:param connected: Optional, the pins of ``receiver`` connected to its inner blocks. Default: every pin.
	:returns:         A 2-tuple consisting of:

	                  * The graph.
	                  * The vertices by name.
	"""
	graph =        Graph(name="uart")
	architecture = Subgraph(graph, name="rtl")
	blocks =       {name: Vertex(vertexID=name, graph=graph) for name in ("sync", "receiver", "fifo", "clock", "reset")}
	blocks.update({name: Vertex(vertexID=name, subgraph=architecture) for name in ("baud", "fsm", "shift")})
	for source, sourcePin, destination, destinationPin in (
		("clock",    None,    "sync",     "clk"),
		("clock",    None,    "receiver", "clk"),
		("clock",    None,    "fifo",     "clk"),
		("reset",    None,    "receiver", "rst"),
		("sync",     "q",     "receiver", "rx"),
		("receiver", "data",  "fifo",     "din"),
		("receiver", "valid", "fifo",     "wr"),
		("baud",     "tick",  "fsm",      "tick"),
		("fsm",      "shift", "shift",    "en")
	):
		blocks[source].EdgeToVertex(blocks[destination], keyValuePairs={"pins": (sourcePin, destinationPin)})

	for pin, inner, innerPin in (
		("rx",  "fsm",   "rx"),
		("rx",  "shift", "d"),
		("clk", "baud",  "clk"),
		("clk", "fsm",   "clk"),
		("clk", "shift", "clk"),
		("rst", "baud",  "rst")
	):
		if pin in connected:
			blocks["receiver"].LinkToVertex(blocks[inner], keyValuePairs={"pins": (pin, innerPin)})

	for inner, innerPin, pin in (
		("shift", "q",    "data"),
		("fsm",   "done", "valid")
	):
		if pin in connected:
			blocks["receiver"].LinkFromVertex(blocks[inner], keyValuePairs={"pins": (innerPin, pin)})

	blocks["receiver"]["regions"] = (architecture, )
	return graph, blocks


PINS = {
	"sync":     (("d", "clk"),                      ("q", )),
	"receiver": (("rx", "clk", "rst"),              ("data", "valid")),
	"fifo":     (("din", "wr", "rd", "clk", "rst"), ("dout", "empty")),
	"baud":     (("clk", "rst"),                    ("tick", )),
	"fsm":      (("rx", "tick", "clk"),             ("shift", "done")),
	"shift":    (("d", "en", "clk"),                ("q", ))
}
"""The input and output pins of each block of the UART receiver."""

FIRST_SIDES = {
	LayoutDirection.TopToBottom: (PortSide.North, PortSide.South),
	LayoutDirection.BottomToTop: (PortSide.South, PortSide.North),
	LayoutDirection.LeftToRight: (PortSide.West, PortSide.East),
	LayoutDirection.RightToLeft: (PortSide.East, PortSide.West)
}
"""The sides facing the first and the last rank per direction: the sides of the input and output pins."""


def randomHierarchy(seed: int, linkCount: int = 0) -> Graph:
	"""
	Return a random graph of compound vertices, nested up to two levels deep, with links at the compound vertices.

	:param seed:      Seed of the random numbers.
	:param linkCount: Optional, number of links between two vertices of different levels. Default: ``0``.
	:returns:         The graph.
	"""
	random =  Random(seed)
	graph =   Graph()
	members = []

	def fill(container: dict[str, Any], owner: Nullable[Vertex], depth: int) -> None:
		"""
		Nested function for recursion: create the vertices of a level, their edges, links and regions.

		:param container: The keyword argument naming the graph or subgraph of the vertices.
		:param owner:     The compound vertex, or ``None`` for the outermost level.
		:param depth:     The number of levels enclosing the level.
		"""
		vertices = [Vertex(vertexID=f"{depth}.{random.randrange(10**9)}", **container) for _ in range(random.randint(2, 6))]
		for _ in range(random.randint(1, 2 * len(vertices))):
			random.choice(vertices).EdgeToVertex(random.choice(vertices))

		members.extend(vertices)
		if owner is not None:
			for _ in range(random.randint(0, 2)):
				owner.LinkToVertex(random.choice(vertices))

			for _ in range(random.randint(0, 2)):
				owner.LinkFromVertex(random.choice(vertices))

		if depth < 2:
			for vertex in random.sample(vertices, 2):
				vertex["regions"] = subgraphs = tuple(Subgraph(graph) for _ in range(random.randint(1, 2)))
				for subgraph in subgraphs:
					fill({"subgraph": subgraph}, vertex, depth + 1)

	fill({"graph": graph}, None, 0)
	while linkCount > 0:
		source =      random.choice(members)
		destination = random.choice(members)
		if source._subgraph is destination._subgraph:
			continue
		elif destination._subgraph is None:
			destination.LinkFromVertex(source)
		else:
			source.LinkToVertex(destination)

		linkCount -= 1

	return graph


def hierarchyGroups(vertex: Vertex) -> Nullable[str]:
	"""
	Return the group of a vertex of :func:`randomHierarchy`: a third of the vertices of each level is outside of groups.

	:param vertex: The vertex.
	:returns:      The group's path, or ``None``.
	"""
	return (None, None, "a", "b", "a/x", "b/x")[int(vertex.ID.split(".")[1]) % 6]


def blockSettings(direction: LayoutDirection) -> dict[str, Any]:
	"""
	Return the settings of the UART receiver's layout: named ports with labels, inputs facing the first rank.

	:param direction: The direction of the ranks.
	:returns:         The keyword arguments of the layout.
	"""
	inputSide, outputSide = FIRST_SIDES[direction]

	def ports(vertex: Vertex) -> Nullable[dict[Hashable, Port]]:
		"""
		Nested function returning the pins of a block.

		:param vertex: The vertex.
		:returns:      The ports by name, or ``None`` for a terminal.
		"""
		if vertex.ID not in PINS:
			return None

		inputs, outputs = PINS[vertex.ID]
		result = {name: Port(inputSide, order=order, label=name) for order, name in enumerate(inputs)}
		result.update({name: Port(outputSide, order=order, label=name) for order, name in enumerate(outputs)})
		return result

	return {
		"direction": direction,
		"children":  regions,
		"ports":     ports,
		"edgePort":  lambda vertex, edge: edge["pins"][0 if vertex is edge.Source else 1]
	}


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


class Box(NamedTuple):
	"""A box, which no route may cross."""

	BoundingBox: BoundingBox2D[float]  #: The box.


class Elements(NamedTuple):
	"""Boxes and routes of several layouts, checked like one layout."""

	Placements: Sequence[Union[VertexPlacement, Box]]  #: The boxes.
	Routes:     Sequence[EdgeRoute]                    #: The routes.


def enclosing(placement: VertexPlacement) -> set[Vertex]:
	"""
	Return the compound vertices, whose regions hold a placement.

	:param placement: The placement.
	:returns:         The compound vertices.
	"""
	result = set()
	while (region := placement.Parent.Parent) is not None:
		placement = region.Parent
		result.add(placement.Vertex)

	return result


class CompoundTestcase(Testcase):
	"""Base-class of the testcases checking a layout with compound vertices."""

	def _Check(self, layout: GraphLayout, padding: float = 16) -> None:
		"""
		Check the invariants of a layout and the layouts in its regions together.

		No box overlaps another one in its layout, no route passes through a vertex, a label or on another route without a
		common end, only the routes to or from the inside of a compound vertex cross its box, and routes end at borders.

		:param layout:  The outermost layout.
		:param padding: Optional, the region padding of the layout. Default: ``16``.
		"""
		layouts =    list(iterateLayouts(layout))
		placements = {placement.Vertex: placement for inner in layouts for placement in inner.Placements}
		routes =     [route for inner in layouts for route in inner.Routes]
		simple =     Elements([placement for placement in placements.values() if not placement.IsCompound], routes)
		self.assertEqual([], routesThroughBoxes(simple))
		self.assertEqual([], routeOverlaps(simple, buses=True))
		self.assertEqual([], labelOverlaps(simple))

		labels = []
		for inner in layouts:
			self.assertEqual([], boxOverlaps(inner))
			self.assertEqual([], portsOffSides(inner))
			for placement in inner.Placements:
				self._CheckRegions(placement, layout.Direction, padding)
				if not placement.IsCompound:
					continue

				box = placement.BoundingBox
				if placement.Header is not None:
					left =  box.MinX + 5
					width = max(len(line) for line in placement.Label.split("\n")) * 6
					labels.append(Box(
						BoundingBox2D(left, box.MinY + 4, left + width, box.MinY + placement.Header - 4)
					))

				if placement.Ports is not None:
					labels.extend(Box(port.LabelBoundingBox) for port in placement.Ports.values() if port.Label is not None)

		self.assertEqual([], routesThroughBoxes(Elements(labels, routes)))
		for number, label in enumerate(labels):
			for other in labels[number + 1:]:
				self.assertFalse(overlap(label.BoundingBox, other.BoundingBox))

		for route in routes:
			crossed = {route.Edge.Source, route.Edge.Destination} if isinstance(route.Edge, Link) else set()
			for point, vertex in ((route.Start, route.Edge.Source), (route.End, route.Edge.Destination)):
				if vertex in placements:
					self._CheckEnd(point, placements[vertex])
					crossed |= enclosing(placements[vertex])

			others = [
				placement for vertex, placement in placements.items() if placement.IsCompound and vertex not in crossed
			]
			self.assertEqual([], routesThroughBoxes(Elements(others, (route, ))))

	def _CheckEnd(self, point: Point2D[float], placement: VertexPlacement) -> None:
		"""
		Check, that a route ends at the border of its vertex' box, or at the separator of a compound vertex.

		:param point:     The end of the route.
		:param placement: The placement of the vertex.
		"""
		box =       placement.BoundingBox
		distances = [abs(point.X - box.MinX), abs(point.X - box.MaxX), abs(point.Y - box.MinY), abs(point.Y - box.MaxY)]
		if placement.IsCompound and placement.Header is not None:
			distances.append(abs(point.Y - box.MinY - placement.Header))

		self.assertAlmostEqual(0, min(distances))
		self.assertTrue(inside(BoundingBox2D(point.X, point.Y, point.X, point.Y), box))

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

	def test_OmittedLinks(self) -> None:
		"""A link between two regions, and one to a vertex left out, are listed in the outermost layout."""
		graph, states = statechart()
		between = states["Idle"].LinkToVertex(states["Up"])
		leftOut = states["Error"].LinkFromVertex(states["Data"])
		layout =  LayeredLayout(children=regions).Compute(graph, (states["PowerOff"], states["Operational"]))

		self._Check(layout)
		self.assertEqual({between, leftOut}, {edge for edge in layout.OmittedEdges if isinstance(edge, Link)})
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


class HierarchicalPorts(CompoundTestcase):
	def test_Block(self) -> None:
		"""Every pin of the block is where the links to the inner blocks and the edges outside end."""
		for direction in LayoutDirection:
			for merge in (False, True):
				with self.subTest(direction=direction.name, mergeEdges=merge):
					graph, blocks = receiver()
					layout =        LayeredLayout(mergeEdges=merge, **blockSettings(direction)).Compute(graph)
					self._Check(layout)
					self.assertEqual((), layout.OmittedEdges)

					block = layout.GetPlacement(blocks["receiver"])
					inner = block.Regions[0].Layout
					self.assertEqual(2, inner.RouteCount)
					self.assertEqual(7 + 8, layout.RouteCount)
					for link in blocks["receiver"].OutboundLinks:
						route = layout.GetRoute(link)
						port =  block.Ports[link["pins"][0]]
						self.assertIs(port, route.SourcePort)
						self.assertIs(port.Position, route.Start)
						self.assertIs(FIRST_SIDES[direction][0], route.SourceSide)
						self.assertIs(inner.GetPlacement(link.Destination).Ports[link["pins"][1]], route.DestinationPort)
						self.assertFalse(route.IsReversed)

					for link in blocks["receiver"].InboundLinks:
						route = layout.GetRoute(link)
						port =  block.Ports[link["pins"][1]]
						self.assertIs(port, route.DestinationPort)
						self.assertIs(port.Position, route.End)
						self.assertIs(FIRST_SIDES[direction][1], route.DestinationSide)
						self.assertFalse(route.IsReversed)

					for edge in blocks["receiver"].InboundEdges:
						self.assertIs(block.Ports[edge["pins"][1]], layout.GetRoute(edge).DestinationPort)

	def test_Properties(self) -> None:
		"""A port of a compound vertex is hierarchical; a route inside leaves it at the opposite side."""
		graph, blocks = receiver()
		layout = LayeredLayout(**blockSettings(LayoutDirection.LeftToRight)).Compute(graph)
		ports =  layout.GetPlacement(blocks["receiver"]).Ports

		self.assertTrue(ports["clk"].IsHierarchical)
		self.assertIs(PortSide.West, ports["clk"].Side)
		self.assertIs(PortSide.East, ports["clk"].InnerSide)
		self.assertIs(PortSide.West, ports["data"].InnerSide)

		port = layout.GetPlacement(blocks["sync"]).Ports["clk"]
		self.assertFalse(port.IsHierarchical)
		self.assertIsNone(port.InnerSide)

		port = PortPlacement("a", PortSide.North, Point2D(0, 0))
		self.assertFalse(port.IsHierarchical)
		self.assertIsNone(port.InnerSide)

	def test_InnerSide(self) -> None:
		graph =     Graph()
		box =       BoundingBox2D(0, 0, 40, 20)
		placement = VertexPlacement(Vertex(graph=graph), "", box, 0, 0)
		RegionPlacement(Subgraph(graph), box, parent=placement)
		for side, innerSide in (
			(PortSide.North, PortSide.South),
			(PortSide.East,  PortSide.West),
			(PortSide.South, PortSide.North),
			(PortSide.West,  PortSide.East)
		):
			with self.subTest(side=side.name):
				self.assertIs(innerSide, PortPlacement(side, side, Point2D(0, 0), parent=placement).InnerSide)

	def test_Unconnected(self) -> None:
		"""A port without a link into a region is placed by the layout; the content keeps off its label."""
		graph, blocks = receiver(("rx", ))
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(**blockSettings(direction)).Compute(graph)
				self._Check(layout)
				block =   layout.GetPlacement(blocks["receiver"])
				content = block.Regions[0].Layout.BoundingBox
				self.assertEqual(["clk", "data", "rst", "rx", "valid"], sorted(block.Ports))
				for name in ("clk", "rst", "data", "valid"):
					self.assertFalse(overlap(block.Ports[name].LabelBoundingBox, content))

	def test_Feedback(self) -> None:
		"""A link against the ranks' direction: from an inner block to a port of an input's side."""
		graph, blocks = receiver()
		link =          blocks["receiver"].LinkFromVertex(blocks["shift"], keyValuePairs={"pins": ("q", "rst")})
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(**blockSettings(direction)).Compute(graph)
				self._Check(layout)
				route = layout.GetRoute(link)
				self.assertTrue(route.IsReversed)
				self.assertEqual("q", route.SourcePort.Name)
				self.assertEqual("rst", route.DestinationPort.Name)
				self.assertIs(route.DestinationPort.Position, route.End)

	def test_Nested(self) -> None:
		"""A port of an inner compound vertex is connected to a port of the enclosing one."""
		graph =    Graph()
		outer =    Subgraph(graph, name="outer")
		inner =    Subgraph(graph, name="inner")
		source =   Vertex(vertexID="source", graph=graph)
		top =      Vertex(vertexID="top", graph=graph, keyValuePairs={"regions": (outer, )})
		middle =   Vertex(vertexID="middle", subgraph=outer, keyValuePairs={"regions": (inner, )})
		register = Vertex(vertexID="register", subgraph=inner)
		edge =     source.EdgeToVertex(top)
		first =    top.LinkToVertex(middle)
		second =   middle.LinkToVertex(register)
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				pin =    {"clk": Port(FIRST_SIDES[direction][0], label="clk")}
				layout = LayeredLayout(
					direction=direction,
					children=regions,
					ports=lambda vertex: None if vertex is source else pin,
					edgePort=lambda vertex, edge: None if vertex is source else "clk"
				).Compute(graph)
				self._Check(layout)
				block =   layout.GetPlacement(top)
				nested =  block.Regions[0].Layout
				subunit = nested.GetPlacement(middle)
				self.assertIs(block.Ports["clk"], layout.GetRoute(edge).DestinationPort)
				self.assertIs(block.Ports["clk"], layout.GetRoute(first).SourcePort)
				self.assertIs(subunit.Ports["clk"], layout.GetRoute(first).DestinationPort)
				self.assertIs(subunit.Ports["clk"], nested.GetRoute(second).SourcePort)

	def test_Groups(self) -> None:
		"""The links from the pins of the block cross the frame of the group holding two of the inner blocks."""
		for groupLayout in GroupLayout:
			for direction in LayoutDirection:
				with self.subTest(groupLayout=groupLayout.name, direction=direction.name):
					graph, blocks = receiver()
					groupOf =       {blocks["receiver"]: "core", blocks["fsm"]: "rx", blocks["shift"]: "rx"}
					layout =        LayeredLayout(
						groupLayout=groupLayout, group=lambda vertex: groupOf.get(vertex, None), **blockSettings(direction)
					).Compute(graph)
					self._Check(layout)
					self.assertEqual((), layout.OmittedEdges)

					block = layout.GetPlacement(blocks["receiver"])
					inner = block.Regions[0].Layout
					self.assertEqual(["core"], [group.Path for group in layout.Groups])
					self.assertEqual(["rx"], [group.Path for group in inner.Groups])
					for edges in (blocks["receiver"].OutboundLinks, blocks["receiver"].InboundLinks):
						for link in edges:
							route =    layout.GetRoute(link)
							pin =      link["pins"][0 if link.Source is blocks["receiver"] else 1]
							position = route.Start if link.Source is blocks["receiver"] else route.End
							self.assertIs(block.Ports[pin].Position, position)

	def test_LateralSide(self) -> None:
		"""No rank faces the north side in a left-to-right layout, so no route continues from there."""
		graph, blocks = receiver()
		settings =          blockSettings(LayoutDirection.LeftToRight)
		settings["ports"] = lambda vertex: {name: Port(PortSide.North) for pins in PINS.get(vertex.ID, ()) for name in pins}
		with self.assertRaises(LayoutError) as context:
			LayeredLayout(**settings).Compute(graph)

		self.assertEqual("Link into a region ends at a port, whose side no rank faces.", str(context.exception))
		self.assertIn(
			"Use one of the sides facing the first and last rank of direction 'LeftToRight'.", context.exception.__notes__
		)

	def test_TwoRegions(self) -> None:
		"""A port has one position, so it can't continue into two regions."""
		graph, states = statechart()
		operational =   states["Operational"]
		operational.LinkToVertex(states["Idle"])
		operational.LinkToVertex(states["Down"])
		with self.assertRaises(LayoutError) as context:
			LayeredLayout(
				children=regions,
				ports=lambda vertex: {"entry": Port(PortSide.North)} if vertex is operational else None,
				edgePort=lambda vertex, edge: "entry" if vertex is operational and isinstance(edge, Link) else None
			).Compute(graph)

		self.assertEqual(
			"Links into two regions of a compound vertex end at the same named port.", str(context.exception)
		)


class OwnerLinks(CompoundTestcase):
	def test_Links(self) -> None:
		"""Without named port, a link starts and ends at the box' border, or at the separator below the header."""
		graph, states = statechart()
		operational = states["Operational"]
		entry =       operational.LinkToVertex(states["Fetch"], linkValue="resume")
		leave =       operational.LinkFromVertex(states["Up"], linkValue="done")
		for direction in LayoutDirection:
			for routing in EdgeRouting:
				with self.subTest(direction=direction.name, routing=routing.name):
					layout = LayeredLayout(
						direction=direction, edgeRouting=routing, edgeLabel=lambda edge: edge.Value, children=regions
					).Compute(graph)
					self._Check(layout)
					self.assertEqual((), layout.OmittedEdges)

					placement = layout.GetPlacement(operational)
					self.assertIsNone(placement.Ports)
					separator = placement.BoundingBox.MinY + placement.Header
					for link, point, side in (
						(entry, layout.GetRoute(entry).Start, layout.GetRoute(entry).SourceSide),
						(leave, layout.GetRoute(leave).End,   layout.GetRoute(leave).DestinationSide)
					):
						self.assertIs(FIRST_SIDES[direction][0 if link is entry else 1], side)
						self.assertEqual([link.Value], [label.Label for label in layout.GetRoute(link).Labels])
						if side is PortSide.North:
							self.assertAlmostEqual(separator, point.Y)

	def test_PortSide(self) -> None:
		"""The port function chooses the side of a link's end at the compound vertex."""
		graph, states = statechart()
		link =          states["Operational"].LinkToVertex(states["Idle"])
		layout =        LayeredLayout(
			children=regions,
			port=lambda vertex, edge: Port(PortSide.South) if edge is link and vertex is edge.Source else None
		).Compute(graph)

		self._Check(layout)
		self.assertIs(PortSide.South, layout.GetRoute(link).SourceSide)
		self.assertTrue(layout.GetRoute(link).IsReversed)

	def test_Random(self) -> None:
		"""Random hierarchies with links at the compound vertices keep the invariants in every direction."""
		for seed in range(20):
			graph = randomHierarchy(seed)
			for direction in LayoutDirection:
				with self.subTest(seed=seed, direction=direction.name):
					self._Check(LayeredLayout(direction=direction, children=regions).Compute(graph))

	def test_Random_Groups(self) -> None:
		"""Random hierarchies with groups on every level keep the invariants; an end point is outside of all groups."""
		for seed in range(20):
			graph = randomHierarchy(seed)
			for groupLayout in GroupLayout:
				for direction in LayoutDirection:
					with self.subTest(seed=seed, groupLayout=groupLayout.name, direction=direction.name):
						layout = LayeredLayout(
							direction=direction, groupLayout=groupLayout, group=hierarchyGroups, children=regions
						).Compute(graph)
						self._Check(layout)
						for inner in iterateLayouts(layout):
							self.assertEqual([], frameErrors(inner, hierarchyGroups))

	def test_GroupVertex(self) -> None:
		"""A link between a compound vertex and a group's vertex in its region ends at the group's frame."""
		graph, states = statechart()
		address =       states["Address"]
		enter =         states["Transfer"].LinkToVertex(address)
		leave =         states["Transfer"].LinkFromVertex(address)
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction, group=stateGroups, groupVertex=lambda vertex: vertex is address, children=regions
				).Compute(graph)
				control =             layout.GetPlacement(states["Operational"]).Regions[0].Layout
				frame =               control.GetPlacement(states["Transfer"]).Regions[0].Layout.GetPlacement(address)
				firstSide, lastSide = FIRST_SIDES[direction]
				self.assertEqual((), layout.OmittedEdges)
				self.assertIs(firstSide, control.GetRoute(enter).DestinationSide)
				self.assertIs(lastSide, control.GetRoute(leave).SourceSide)
				self._CheckEnd(control.GetRoute(enter).End, frame)
				self._CheckEnd(control.GetRoute(leave).Start, frame)


class CrossLevelLinks(CompoundTestcase):
	def test_Statechart(self) -> None:
		"""A link leaving two composite states, one entering a composite state, and one within a region."""
		graph, states = statechart()
		fatal =  states["Error"].LinkFromVertex(states["Data"], linkValue="fatal")
		resume = states["PowerOff"].LinkToVertex(states["Up"], linkValue="resume")
		abort =  states["Data"].LinkToVertex(states["Idle"], linkValue="abort")
		into =   states["Fetch"].LinkToVertex(states["Address"], linkValue="into")
		for direction in LayoutDirection:
			for routing in EdgeRouting:
				with self.subTest(direction=direction.name, routing=routing.name):
					layout = LayeredLayout(
						direction=direction, edgeRouting=routing, edgeLabel=lambda edge: edge.Value, children=regions
					).Compute(graph)
					self._Check(layout)
					self.assertEqual((), layout.OmittedEdges)

					control =               layout.GetPlacement(states["Operational"]).Regions[0].Layout
					firstSide, lastSide =   FIRST_SIDES[direction]
					for link, holder in ((fatal, layout), (resume, layout), (abort, control), (into, control)):
						route = holder.GetRoute(link)
						self.assertIs(holder, route.Parent)
						self.assertIs(lastSide, route.SourceSide)
						self.assertIs(lastSide if link is abort else firstSide, route.DestinationSide)
						self.assertIsNone(route.SourcePort)
						self.assertIsNone(route.DestinationPort)
						self.assertEqual([link.Value], [label.Label for label in route.Labels])

					self.assertFalse(layout.GetRoute(fatal).IsReversed)
					self.assertTrue(control.GetRoute(abort).IsReversed)

	def test_Enclosing(self) -> None:
		"""A link between a compound vertex and a vertex two levels inside ends at the border from the inside."""
		graph, states = statechart()
		operational = states["Operational"]
		enter =       operational.LinkToVertex(states["Address"])
		leave =       operational.LinkFromVertex(states["Data"])
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(direction=direction, children=regions).Compute(graph)
				self._Check(layout)
				self.assertIs(FIRST_SIDES[direction][0], layout.GetRoute(enter).SourceSide)
				self.assertIs(FIRST_SIDES[direction][1], layout.GetRoute(leave).DestinationSide)

	def test_NamedPorts(self) -> None:
		"""A link between vertices in two compound vertices ends at their named ports."""
		graph =    Graph()
		vertices = {}
		for name in ("first", "second"):
			subgraph =                  Subgraph(graph, name=name)
			vertices[name] =            Vertex(vertexID=name, graph=graph, keyValuePairs={"regions": (subgraph, )})
			vertices[f"{name}.inner"] = Vertex(vertexID=f"{name}.inner", subgraph=subgraph)

		link =  vertices["first.inner"].LinkToVertex(vertices["second.inner"])
		inner = {vertices["first.inner"], vertices["second.inner"]}
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				firstSide, lastSide = FIRST_SIDES[direction]
				pins =                {"in": Port(firstSide, label="in"), "out": Port(lastSide, label="out")}
				layout =              LayeredLayout(
					direction=direction,
					children=regions,
					ports=lambda vertex: pins if vertex in inner else None,
					edgePort=lambda vertex, edge: "out" if vertex is edge.Source else "in"
				).Compute(graph)
				self._Check(layout)
				route = layout.GetRoute(link)
				self.assertEqual("out", route.SourcePort.Name)
				self.assertEqual("in", route.DestinationPort.Name)
				self.assertEqual("first.inner", route.SourcePort.Parent.Label)
				self.assertIsNone(layout.GetPlacement(vertices["first"]).Ports)

	def test_BorderPorts(self) -> None:
		"""The frame of the outermost layout encloses links into regions."""
		graph, states = statechart()
		link =          states["PowerOff"].LinkToVertex(states["Up"])
		layout =        LayeredLayout(borderPorts=True, children=regions).Compute(
			graph, (states["PowerOff"], states["Operational"])
		)

		self._Check(layout)
		self.assertEqual(2, layout.BorderPortCount)
		self.assertTrue(inside(layout.GetRoute(link).BoundingBox, layout.Frame))

	def test_Random(self) -> None:
		"""Random hierarchies with links between any two levels keep the invariants in every direction."""
		for seed in range(20):
			graph = randomHierarchy(seed, 6)
			for direction in LayoutDirection:
				with self.subTest(seed=seed, direction=direction.name):
					self._Check(LayeredLayout(direction=direction, children=regions).Compute(graph))

	def test_Groups(self) -> None:
		"""Links between vertices in groups of different levels cross the frames of the groups and the compound vertices."""
		graph, states = statechart()
		links =         (
			states["Error"].LinkFromVertex(states["Data"], linkValue="fatal"),
			states["PowerOff"].LinkToVertex(states["Up"], linkValue="resume"),
			states["Error"].LinkToVertex(states["Down"], linkValue="retry"),
			states["Data"].LinkToVertex(states["Idle"], linkValue="abort"),
			states["Operational"].LinkToVertex(states["Address"], linkValue="enter")
		)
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
					self.assertEqual((), layout.OmittedEdges)
					routes = {route.Edge: route for inner in iterateLayouts(layout) for route in inner.Routes}
					for link in links:
						self.assertEqual([link.Value], [label.Label for label in routes[link].Labels])

					for inner in iterateLayouts(layout):
						self.assertEqual([], frameErrors(inner, stateGroups))

	def test_Random_Groups(self) -> None:
		"""Random hierarchies with groups on every level and links between any two levels keep the invariants."""
		for seed in range(20):
			graph = randomHierarchy(seed, 6)
			for groupLayout in GroupLayout:
				for direction in LayoutDirection:
					with self.subTest(seed=seed, groupLayout=groupLayout.name, direction=direction.name):
						layout = LayeredLayout(
							direction=direction, groupLayout=groupLayout, group=hierarchyGroups, children=regions
						).Compute(graph)
						self._Check(layout)
						for inner in iterateLayouts(layout):
							self.assertEqual([], frameErrors(inner, hierarchyGroups))

	def test_BorderPorts_Groups(self) -> None:
		"""A link into a region crosses the frame of the group holding the compound vertex, inside of the layout's frame."""
		graph, states = statechart()
		link =          states["PowerOff"].LinkToVertex(states["Up"])
		for direction in LayoutDirection:
			with self.subTest(direction=direction.name):
				layout = LayeredLayout(
					direction=direction, borderPorts=True, group=stateGroups, children=regions
				).Compute(graph, (states["PowerOff"], states["Operational"]))
				self._Check(layout)
				self.assertEqual(2, layout.BorderPortCount)
				self.assertTrue(inside(layout.GetRoute(link).BoundingBox, layout.Frame))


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

	def test_Region_DuplicateInLayout(self) -> None:
		"""A layout places a subgraph once, also in regions of its regions."""
		graph =     Graph()
		subgraph =  Subgraph(graph)
		enclosing = Subgraph(graph)
		box =       BoundingBox2D(0, 0, 40, 20)
		layout =    GraphLayout(graph, LayoutDirection.TopToBottom, LayeredLayout().Font, 8)
		first =     VertexPlacement(Vertex(graph=graph), "", box, 0, 0, parent=layout)
		second =    VertexPlacement(Vertex(graph=graph), "", box, 0, 1, parent=layout)
		RegionPlacement(subgraph, box, parent=first)
		region = RegionPlacement(enclosing, box, parent=second)
		inner =  GraphLayout(enclosing, layout.Direction, layout.Font, 8, parent=region)
		nested = VertexPlacement(Vertex(subgraph=enclosing), "", box, 0, 0, parent=inner)
		for placement in (second, nested):
			with self.assertRaises(DuplicateRegionError) as context:
				RegionPlacement(subgraph, box, parent=placement)

			self.assertEqual("Subgraph is placed in this layout already.", str(context.exception))

		self.assertFalse(nested.IsCompound)

	def test_Route(self) -> None:
		"""A layout holds the route of a link into its regions; a region's layout doesn't hold a route out of it."""
		graph =    Graph()
		subgraph = Subgraph(graph)
		block =    Vertex(vertexID="block", graph=graph)
		inner =    Vertex(vertexID="inner", subgraph=subgraph)
		link =     block.LinkToVertex(inner)
		layout =   LayeredLayout(
			children=lambda vertex: (subgraph, ) if vertex is block else None,
			ports=lambda vertex: {"a": Port(PortSide.North)},
			edgePort=lambda vertex, edge: "a"
		).Compute(graph)
		route =        layout.GetRoute(link)
		regionLayout = layout.GetPlacement(block).Regions[0].Layout

		self.assertIs(link, route.Edge)
		self.assertIs(layout, route.Parent)
		self.assertEqual(0, regionLayout.RouteCount)

		with self.assertRaises(NotInSameLayoutError) as context:
			EdgeRoute(link, route.Points, sourcePort=route.SourcePort, parent=regionLayout)

		self.assertEqual("Port of parameter 'sourcePort' and the route are not in the same layout.", str(context.exception))

		with self.assertRaises(LayoutError) as context:
			EdgeRoute(link, route.Points, parent=regionLayout)

		self.assertEqual("Edge connects a vertex, which isn't placed in this layout.", str(context.exception))

	def test_Region_WithoutLayout(self) -> None:
		"""A vertex of a region without layout isn't placed."""
		graph =    Graph()
		subgraph = Subgraph(graph)
		block =    Vertex(graph=graph)
		link =     block.LinkToVertex(Vertex(subgraph=subgraph))
		box =      BoundingBox2D(0, 0, 40, 20)
		layout =   GraphLayout(graph, LayoutDirection.TopToBottom, LayeredLayout().Font, 8)
		RegionPlacement(subgraph, box, parent=VertexPlacement(block, "", box, 0, 0, parent=layout))
		with self.assertRaises(LayoutError):
			EdgeRoute(link, (Point2D(0, 0), Point2D(0, 5)), parent=layout)
