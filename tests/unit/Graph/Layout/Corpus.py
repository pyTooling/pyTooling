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
Example graphs for the layout tests, and the metrics measured on their layouts.

The generators build the corpus: corner cases, a block diagram with named ports, a state machine, a control flow graph,
real graphs read from JSON files in :file:`tests/data/Graph/Layout`, and random graphs. :func:`corpus` lists them with
the layout settings each one needs. The metric functions measure a :class:`~pyTooling.Graph.Layout.GraphLayout`; its
width, height and reversed edges are read from the layout itself (``BoundingBox``, ``ReversedEdgeCount``).

The corpus' invariants are tested here: each graph is laid out with every node placement and edge routing.
"""
from functools                      import partial
from json                           import loads
from math                           import hypot
from pathlib                        import Path
from random                         import Random
from sys                            import gettrace
from typing                         import Any, Callable, Hashable, Iterable, Mapping, NamedTuple, Optional as Nullable

from pytest                         import mark

from pyTooling.Cartesian2D          import Point2D, BoundingBox2D
from pyTooling.Cartesian2D.Drawing  import Font
from pyTooling.Graph                import Graph, Vertex, Edge
from pyTooling.Graph.Layout         import LayoutDirection, PortSide, EdgeEnd, Port, VertexPlacement, PortPlacement, \
                                           EdgeRoute, EdgeLabelPlacement, GroupPlacement, BorderPortPlacement, \
                                           GraphLayout
from pyTooling.Graph.Layout.Layered import NodePlacement, EdgeRouting, LayeredLayout
from pyTooling.Testing              import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


DATA_DIRECTORY = Path("tests/data/Graph/Layout")
"""Directory of the real graphs' JSON files, relative to the repository."""

REAL_GRAPHS = ("StopWatch.Hierarchy", "StopWatch.CompileOrder", "StopWatch.Units", "StopWatch.Dependency")
"""Names of the real graphs in :data:`DATA_DIRECTORY`."""

RANDOM_DENSITIES = (1.0, 1.5, 3.0)
"""Edges per vertex of the random graphs."""

EPSILON = 1e-6
"""Distance below which two coordinates are equal."""


def chain(count: int) -> Graph:
	"""
	Return a chain of vertices: each vertex has an edge to the next one.

	:param count: Number of vertices.
	:returns:     The graph. The vertices' IDs are their numbers.
	"""
	graph =    Graph()
	vertices = [Vertex(vertexID=number, graph=graph) for number in range(count)]
	for source, destination in zip(vertices, vertices[1:]):
		source.EdgeToVertex(destination)

	return graph


def ring(count: int) -> Graph:
	"""
	Return a chain of vertices, whose last vertex has an edge back to the first one.

	:param count: Number of vertices.
	:returns:     The graph. The vertices' IDs are their numbers.
	"""
	graph = chain(count)
	graph.GetVertexByID(count - 1).EdgeToVertex(graph.GetVertexByID(0))

	return graph


def longSkipEdge(count: int) -> Graph:
	"""
	Return a chain of vertices and an edge from the first to the last vertex, spanning all ranks.

	:param count: Number of vertices.
	:returns:     The graph. The vertices' IDs are their numbers; the long edge is vertex ``0``'s last outbound edge.
	"""
	graph = chain(count)
	graph.GetVertexByID(0).EdgeToVertex(graph.GetVertexByID(count - 1))

	return graph


def twoCycle() -> Graph:
	"""
	Return two vertices with an edge in each direction.

	:returns: The graph.
	"""
	graph = Graph()
	a =     Vertex(vertexID="A", graph=graph)
	b =     Vertex(vertexID="B", graph=graph)
	a.EdgeToVertex(b)
	b.EdgeToVertex(a)

	return graph


def multiEdges() -> Graph:
	"""
	Return three vertices in a row, with two parallel edges between the first two and two self-loops at the middle one.

	:returns: The graph.
	"""
	graph = Graph()
	a =     Vertex(vertexID="A", graph=graph)
	b =     Vertex(vertexID="B", graph=graph)
	c =     Vertex(vertexID="C", graph=graph)
	a.EdgeToVertex(b)
	a.EdgeToVertex(b)
	b.EdgeToVertex(b)
	b.EdgeToVertex(b)
	b.EdgeToVertex(c)

	return graph


def singleVertex(selfLoop: bool) -> Graph:
	"""
	Return a graph of one vertex.

	:param selfLoop: If ``True``, the vertex has an edge to itself.
	:returns:        The graph.
	"""
	graph =  Graph()
	vertex = Vertex(vertexID="A", graph=graph)
	if selfLoop:
		vertex.EdgeToVertex(vertex)

	return graph


def fan(count: int, outbound: bool = True) -> tuple[Graph, Vertex, list[Vertex]]:
	"""
	Return a vertex with edges to (or from) a number of other vertices.

	:param count:    Number of other vertices.
	:param outbound: Optional, if ``True``, the edges leave the vertex, else they enter it. Default: ``True``.
	:returns:        The graph, the vertex and the other vertices.
	"""
	graph =  Graph()
	center = Vertex(vertexID="c", graph=graph)
	others = [Vertex(vertexID=f"v{number}", graph=graph) for number in range(count)]
	for other in others:
		if outbound:
			center.EdgeToVertex(other)
		else:
			other.EdgeToVertex(center)

	return graph, center, others


def completeBipartite(upperCount: int, lowerCount: int) -> Graph:
	"""
	Return a complete bipartite graph: every upper vertex has an edge to every lower vertex.

	:param upperCount: Number of upper vertices.
	:param lowerCount: Number of lower vertices.
	:returns:          The graph. The vertices' IDs are ``u<number>`` and ``l<number>``.
	"""
	graph = Graph()
	upper = [Vertex(vertexID=f"u{number}", graph=graph) for number in range(upperCount)]
	lower = [Vertex(vertexID=f"l{number}", graph=graph) for number in range(lowerCount)]
	for source in upper:
		for destination in lower:
			source.EdgeToVertex(destination)

	return graph


def crossedMatching(count: int) -> Graph:
	"""
	Return two rows of vertices, each upper vertex with an edge to the lower vertex in the mirrored position.

	In the order of the vertices, every two edges cross; ordered well, none does.

	:param count: Number of vertices per row.
	:returns:     The graph. The vertices' IDs are ``u<number>`` and ``l<number>``.
	"""
	graph = Graph()
	upper = [Vertex(vertexID=f"u{number}", graph=graph) for number in range(count)]
	lower = [Vertex(vertexID=f"l{number}", graph=graph) for number in range(count)]
	for number in range(count):
		upper[number].EdgeToVertex(lower[count - 1 - number])

	return graph


def completeDAG(count: int) -> Graph:
	"""
	Return a complete directed acyclic graph: every vertex has an edge to every later vertex.

	:param count: Number of vertices.
	:returns:     The graph. The vertices' IDs are their numbers.
	"""
	graph =    Graph()
	vertices = [Vertex(vertexID=number, graph=graph) for number in range(count)]
	for number, source in enumerate(vertices):
		for destination in vertices[number + 1:]:
			source.EdgeToVertex(destination)

	return graph


def cliquesInChain(cliqueCount: int, cliqueSize: int, linkLength: int) -> Graph:
	"""
	Return a chain, in which complete directed acyclic graphs alternate with short chains.

	The chain starts and ends with a short chain. A clique's first vertex follows the chain before it, the chain after it
	follows the clique's last vertex.

	:param cliqueCount: Number of cliques.
	:param cliqueSize:  Number of vertices per clique.
	:param linkLength:  Number of vertices per short chain.
	:returns:           The graph. The vertices' IDs are their numbers.
	"""
	graph =    Graph()
	vertices = []
	previous = None
	for part in range(2 * cliqueCount + 1):
		size =  cliqueSize if part % 2 == 1 else linkLength
		start = len(vertices)
		vertices.extend(Vertex(vertexID=start + number, graph=graph) for number in range(size))
		if part % 2 == 1:
			for number in range(start, start + size):
				for later in range(number + 1, start + size):
					vertices[number].EdgeToVertex(vertices[later])
		else:
			for number in range(start, start + size - 1):
				vertices[number].EdgeToVertex(vertices[number + 1])

		if previous is not None:
			previous.EdgeToVertex(vertices[start])

		previous = vertices[-1]

	return graph


def components(count: int, size: int) -> Graph:
	"""
	Return a graph of several chains, which aren't connected to each other.

	:param count: Number of chains.
	:param size:  Number of vertices per chain.
	:returns:     The graph. The vertices' IDs are ``<chain>.<number>``.
	"""
	graph = Graph()
	for component in range(count):
		vertices = [Vertex(vertexID=f"{component}.{number}", graph=graph) for number in range(size)]
		for source, destination in zip(vertices, vertices[1:]):
			source.EdgeToVertex(destination)

	return graph


def binaryTree(count: int) -> Graph:
	"""
	Return a binary tree: vertex ``n`` has edges to the vertices ``2n + 1`` and ``2n + 2``.

	:param count: Number of vertices.
	:returns:     The graph. The vertices' IDs are their numbers.
	"""
	graph =    Graph()
	vertices = [Vertex(vertexID=number, graph=graph) for number in range(count)]
	for number in range(1, count):
		vertices[(number - 1) // 2].EdgeToVertex(vertices[number])

	return graph


def diamondLattice(size: int) -> Graph:
	"""
	Return a square grid of vertices with edges to the right and downwards neighbour: a lattice of diamonds, if ranked.

	:param size: Number of vertices per row and column.
	:returns:    The graph. The vertices' IDs are ``<row>.<column>``.
	"""
	graph =    Graph()
	vertices = [[Vertex(vertexID=f"{row}.{column}", graph=graph) for column in range(size)] for row in range(size)]
	for row in range(size):
		for column in range(size):
			if row + 1 < size:
				vertices[row][column].EdgeToVertex(vertices[row + 1][column])

			if column + 1 < size:
				vertices[row][column].EdgeToVertex(vertices[row][column + 1])

	return graph


def ladder(steps: int) -> Graph:
	"""
	Return two crossing edges per step: a ladder, whose rungs are crossed, if the vertices stay in their order.

	Step ``n`` has the edges ``2n`` to ``2n + 3`` and ``2n + 1`` to ``2n + 2``.

	:param steps: Number of steps.
	:returns:     The graph of ``2 * steps + 2`` vertices. The vertices' IDs are their numbers.
	"""
	graph =    Graph()
	vertices = [Vertex(vertexID=number, graph=graph) for number in range(2 * steps + 2)]
	for number in range(0, 2 * steps, 2):
		vertices[number].EdgeToVertex(vertices[number + 3])
		vertices[number + 1].EdgeToVertex(vertices[number + 2])

	return graph


def exampleGraph() -> Graph:
	"""
	Return the example graph of :mod:`pyTooling.Graph`'s documentation, with three cycles.

	:returns: A graph of 9 vertices and 13 edges.
	"""
	graph =    Graph()
	vertices = {name: Vertex(vertexID=name, graph=graph) for name in "ABCDEFGHI"}
	for source, destination in ("AB", "BE", "GF", "AC", "CG", "GH", "HD", "DA", "DB", "FB", "IE", "EF", "FD"):
		vertices[source].EdgeToVertex(vertices[destination])

	return graph


def stateMachine() -> Graph:
	"""
	Return the state machine of :mod:`pyTooling.StateMachine`'s documentation.

	:returns: A graph of 9 states and 14 transitions; the start state is ``Idle``, each transition's value names its
	          event.
	"""
	graph =  Graph()
	states = {
		name: Vertex(vertexID=name, graph=graph)
		for name in ("Idle", "Check", "Prepare", "Read", "Finished", "Write", "Retry", "WriteWait", "ReadWait")
	}
	for source, destination, event in (
		("Idle",      "Check",     "start"),
		("Check",     "Prepare",   "ok"),
		("Prepare",   "Write",     "write"),
		("Write",     "WriteWait", "sent"),
		("WriteWait", "Finished",  "ack"),
		("Check",     "Retry",     "busy"),
		("Retry",     "Check",     "again"),
		("Retry",     "Idle",      "abort"),
		("Idle",      "Prepare",   "direct"),
		("Read",      "Idle",      "error"),
		("Prepare",   "Read",      "read"),
		("Read",      "ReadWait",  "sent"),
		("ReadWait",  "Finished",  "data"),
		("Finished",  "Idle",      "done")
	):
		states[source].EdgeToVertex(states[destination], edgeValue=event)

	return graph


def controlFlow() -> Graph:
	"""
	Return the control flow graph of a loop containing an if-statement.

	``entry`` leads to block ``3``, the loop's head; the loop's body ``4`` branches to ``5`` and ``6``, both join in
	``7``, which jumps back to ``3``. The loop exits through ``8`` to ``exit``.

	:returns: A graph of 9 blocks and 10 edges; the entry is ``entry``.
	"""
	graph =  Graph()
	blocks = {name: Vertex(vertexID=name, graph=graph) for name in ("entry", "2", "3", "4", "5", "6", "7", "8", "exit")}
	for source, destination in (
		("entry", "2"),
		("2",     "3"),
		("3",     "4"),
		("4",     "5"),
		("4",     "6"),
		("5",     "7"),
		("6",     "7"),
		("7",     "3"),
		("3",     "8"),
		("8",     "exit")
	):
		blocks[source].EdgeToVertex(blocks[destination])

	return graph


def blockDiagram() -> Graph:
	"""
	Return a block diagram: blocks with named ports, connected by signals.

	Each vertex has a key ``ports``: its named ports, inputs on the west side, outputs on the east side. Each edge has
	the keys ``sourcePort`` and ``destinationPort``, the names of the ports it connects. The diagram has ports of fixed
	order and fixed position, unconnected ports, a feedback signal, and a mirrored block (input east, output west). Lay
	it out with :func:`namedPorts` and :func:`edgePort`.

	:returns: A graph of 8 blocks and 9 signals.
	"""
	graph =  Graph()
	blocks = {
		"button":   {"o": Port(PortSide.East)},
		"mirror":   {"i": Port(PortSide.East), "o": Port(PortSide.West)},
		"sync":     {"d": Port(PortSide.West), "q": Port(PortSide.East)},
		"debounce": {"i": Port(PortSide.West), "o": Port(PortSide.East)},
		"control":  {
			"start":    Port(PortSide.West, order=0),
			"overflow": Port(PortSide.West, order=1),
			"enable":   Port(PortSide.East, order=0),
			"reset":    Port(PortSide.East, order=1)
		},
		"counter":  {
			"enable":   Port(PortSide.West, order=0),
			"reset":    Port(PortSide.West, order=1),
			"load":     Port(PortSide.West, order=2),
			"value":    Port(PortSide.East),
			"overflow": Port(PortSide.East)
		},
		"encoder":  {
			"bcd":      Port(PortSide.West),
			"segments": Port(PortSide.East, offset=6),
			"dot":      Port(PortSide.East, offset=14)
		},
		"display":  {"segments": Port(PortSide.West, offset=6), "anodes": Port(PortSide.South)}
	}
	vertices = {}
	for name, ports in blocks.items():
		vertex =          Vertex(vertexID=name, graph=graph)
		vertex["ports"] = ports
		vertices[name] =  vertex

	for source, sourcePort, destination, destinationPort in (
		("button",   "o",        "mirror",   "i"),
		("mirror",   "o",        "sync",     "d"),
		("sync",     "q",        "debounce", "i"),
		("debounce", "o",        "control",  "start"),
		("control",  "enable",   "counter",  "enable"),
		("control",  "reset",    "counter",  "reset"),
		("counter",  "overflow", "control",  "overflow"),
		("counter",  "value",    "encoder",  "bcd"),
		("encoder",  "segments", "display",  "segments")
	):
		edge =                    vertices[source].EdgeToVertex(vertices[destination])
		edge["sourcePort"] =      sourcePort
		edge["destinationPort"] = destinationPort

	return graph


def namedPorts(vertex: Vertex) -> Nullable[Mapping[Hashable, Port]]:
	"""
	Return a vertex' named ports, as :func:`blockDiagram` stores them; a ports function of the layout.

	:param vertex: The vertex.
	:returns:      The named ports, or ``None``.
	"""
	return vertex.get("ports", None)


def edgePort(vertex: Vertex, edge: Edge) -> Nullable[Hashable]:
	"""
	Return the name of the port an edge uses at a vertex, as :func:`blockDiagram` stores it; an edge port function.

	:param vertex: The vertex: the edge's source or destination.
	:param edge:   The edge.
	:returns:      The port's name, or ``None``.
	"""
	return edge.get("sourcePort", None) if vertex is edge.Source else edge.get("destinationPort", None)


def randomGraph(
	count: int,
	extraEdges: int,
	backEdges: int,
	*,
	window: int = 20,
	labelLength: int = 0,
	seed: int = 4711
) -> Graph:
	"""
	Return a connected random graph: a random tree, plus forward edges and edges closing cycles.

	:param count:       Number of vertices.
	:param extraEdges:  Number of tries to add a forward edge.
	:param backEdges:   Number of tries to add an edge closing a cycle.
	:param window:      Optional, number of vertices before a vertex, which can be its parent in the tree. Default:
	                    ``20``.
	:param labelLength: Optional, longest label: each vertex gets a label of 1 to this many characters as its value.
	                    Default: ``0``, no labels; a vertex is labelled by its ID ``v<number>``.
	:param seed:        Optional, seed of the random numbers. Default: ``4711``.
	:returns:           The graph.
	"""
	random = Random(seed)
	graph =  Graph()
	if labelLength == 0:
		vertices = [Vertex(vertexID=f"v{number}", graph=graph) for number in range(count)]
	else:
		vertices = [
			Vertex(vertexID=f"v{number}", value="x" * random.randrange(1, labelLength + 1), graph=graph)
			for number in range(count)
		]

	for number in range(1, count):
		vertices[random.randrange(max(0, number - window), number)].EdgeToVertex(vertices[number])

	for _ in range(extraEdges):
		source =      random.randrange(count)
		destination = random.randrange(count)
		if source < destination:
			vertices[source].EdgeToVertex(vertices[destination])

	for _ in range(backEdges):
		source =      random.randrange(count)
		destination = random.randrange(count)
		if source > destination:
			vertices[source].EdgeToVertex(vertices[destination])

	return graph


def randomCorpusGraph(count: int, density: float) -> Graph:
	"""
	Return a random graph of the corpus: a random tree, forward edges up to about a density, and a few back edges.

	Half of the tries to add an edge succeed; the tree has ``count - 1`` edges.

	:param count:   Number of vertices.
	:param density: Edges per vertex, about.
	:returns:       The graph.
	"""
	return randomGraph(count, round(2 * (density - 1) * count), max(2, count // 15))


def randomGroups(graph: Graph, seed: int = 4711) -> Callable[[Vertex], Nullable[str]]:
	"""
	Return a random group function for a graph: a quarter of the vertices outside of groups, the others in one of three
	groups, half of them in one of two subgroups of their group.

	:param graph: The graph.
	:param seed:  Optional, seed of the random numbers. Default: ``4711``.
	:returns:     The group function.
	"""
	random = Random(seed)
	paths: dict[Vertex, Nullable[str]] = {}
	for vertex in graph.IterateVertices():
		if random.random() < 0.25:
			paths[vertex] = None
		else:
			group =         f"g{random.randrange(3)}"
			paths[vertex] = group if random.random() < 0.5 else f"{group}/s{random.randrange(2)}"

	return paths.__getitem__


def loadGraph(name: str) -> Graph:
	"""
	Return a graph read from a JSON file in :data:`DATA_DIRECTORY`.

	:file:`<name>.json` holds an object with the keys ``vertices`` and ``edges``: the vertex IDs in the graph's order, and
	each edge as the IDs of its source and destination vertex and its weight.

	:param name: The graph's name.
	:returns:    The graph.
	"""
	data =     loads((DATA_DIRECTORY / f"{name}.json").read_text(encoding="utf-8"))
	graph =    Graph(name=name)
	vertices = {vertexID: Vertex(vertexID=vertexID, graph=graph) for vertexID in data["vertices"]}
	for source, destination, weight in data["edges"]:
		vertices[source].EdgeToVertex(vertices[destination], edgeWeight=weight)

	return graph


class CorpusGraph(NamedTuple):
	"""A graph of the corpus: its name and group, a function building it, and the layout settings it needs."""

	Name:     str                      #: Name of the graph, unique in the corpus.
	Group:    str                      #: Group: ``corner``, ``ports``, ``fsm``, ``real``, ``random`` or ``merged``.
	Build:    Callable[[], Graph]      #: Function building the graph.
	Settings: Mapping[str, Any]        #: Keyword arguments of :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout`.


def corpus(randomSizes: Iterable[int] = (5, 30)) -> list[CorpusGraph]:
	"""
	Return the graphs of the corpus.

	:param randomSizes: Optional, vertex counts of the random graphs; each is built with every density of
	                    :data:`RANDOM_DENSITIES`, laid out without and with merged edges. Default: ``(5, 30)``.
	:returns:           The graphs, by group.
	"""
	blocks = {"direction": LayoutDirection.LeftToRight, "ports": namedPorts, "edgePort": edgePort}
	graphs = [
		CorpusGraph("Empty",             "corner", Graph,                             {}),
		CorpusGraph("Single",            "corner", partial(singleVertex, False),      {}),
		CorpusGraph("SelfLoop",          "corner", partial(singleVertex, True),       {}),
		CorpusGraph("Chain5",            "corner", partial(chain, 5),                 {}),
		CorpusGraph("Chain100",          "corner", partial(chain, 100),               {}),
		CorpusGraph("Ring3",             "corner", partial(ring, 3),                  {}),
		CorpusGraph("Ring10",            "corner", partial(ring, 10),                 {}),
		CorpusGraph("TwoCycle",          "corner", twoCycle,                          {}),
		CorpusGraph("MultiEdges",        "corner", multiEdges,                        {}),
		CorpusGraph("MultiEdges.Merged", "corner", multiEdges,                        {"mergeEdges": True}),
		CorpusGraph("FanOut100",         "corner", lambda: fan(100)[0],               {}),
		CorpusGraph("FanIn100",          "corner", lambda: fan(100, False)[0],        {}),
		CorpusGraph("FanOut10.Merged",   "corner", lambda: fan(10)[0],                {"mergeEdges": True}),
		CorpusGraph("K3,3",              "corner", partial(completeBipartite, 3, 3),  {}),
		CorpusGraph("K5,5",              "corner", partial(completeBipartite, 5, 5),  {}),
		CorpusGraph("K3,3.Merged",       "corner", partial(completeBipartite, 3, 3),  {"mergeEdges": True}),
		CorpusGraph("K5,5.Merged",       "corner", partial(completeBipartite, 5, 5),  {"mergeEdges": True}),
		CorpusGraph("CliquesInChain",    "corner", partial(cliquesInChain, 2, 5, 3),  {}),
		CorpusGraph("K10",               "corner", partial(completeDAG, 10),          {}),
		CorpusGraph("K20",               "corner", partial(completeDAG, 20),          {}),
		CorpusGraph("LongSkipEdge20",    "corner", partial(longSkipEdge, 20),         {}),
		CorpusGraph("Components5x4",     "corner", partial(components, 5, 4),         {}),
		CorpusGraph("Tree15",            "corner", partial(binaryTree, 15),           {}),
		CorpusGraph("Tree255",           "corner", partial(binaryTree, 255),          {}),
		CorpusGraph("Lattice6",          "corner", partial(diamondLattice, 6),        {}),
		CorpusGraph("Ladder5",           "corner", partial(ladder, 5),                {}),
		CorpusGraph("CrossedMatching4",  "corner", partial(crossedMatching, 4),       {}),
		CorpusGraph("Example",           "corner", exampleGraph,                      {}),
		CorpusGraph("BlockDiagram",      "ports",  blockDiagram,                      blocks),
		CorpusGraph("StateMachine",      "fsm",    stateMachine,                      {}),
		CorpusGraph("ControlFlow",       "fsm",    controlFlow,                       {})
	]
	for name in REAL_GRAPHS:
		graphs.append(CorpusGraph(name, "real", partial(loadGraph, name), {}))

	for count in randomSizes:
		for density in RANDOM_DENSITIES:
			graphs.append(CorpusGraph(f"Random{count}x{density}", "random", partial(randomCorpusGraph, count, density), {}))

	for count in randomSizes:
		for density in RANDOM_DENSITIES:
			graphs.append(CorpusGraph(
				f"Random{count}x{density}.Merged", "merged", partial(randomCorpusGraph, count, density), {"mergeEdges": True}
			))

	return graphs


def routeSegments(layout: GraphLayout) -> list[tuple[EdgeRoute, float, float, float, float]]:
	"""
	Return the line segments of a layout's routes.

	:param layout: The layout.
	:returns:      Per segment its route, start point and end point: ``(route, x1, y1, x2, y2)``.
	"""
	segments = []
	for route in layout.Routes:
		points = route.Points
		for start, end in zip(points, points[1:]):
			segments.append((route, start.X, start.Y, end.X, end.Y))

	return segments


def crossings(layout: GraphLayout) -> int:
	"""
	Count the crossings of the routes: the pairs of line segments of different routes, which cross properly.

	Segments, which only touch or share a point, don't cross.

	:param layout: The layout.
	:returns:      The number of crossings.
	"""
	def orientation(ax: float, ay: float, bx: float, by: float, cx: float, cy: float) -> float:
		"""
		Nested function returning, on which side of the line from a to b point c lies.

		:param ax: X coordinate of point a.
		:param ay: Y coordinate of point a.
		:param bx: X coordinate of point b.
		:param by: Y coordinate of point b.
		:param cx: X coordinate of point c.
		:param cy: Y coordinate of point c.
		:returns:  Positive left of the line, negative right of it, zero on it.
		"""
		return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)

	segments =      sorted(routeSegments(layout), key=lambda segment: min(segment[1], segment[3]))
	crossingCount = 0
	for number, (route1, x1, y1, x2, y2) in enumerate(segments):
		right =  max(x1, x2)
		bottom = min(y1, y2)
		top =    max(y1, y2)
		for route2, x3, y3, x4, y4 in segments[number + 1:]:
			if min(x3, x4) > right:
				break
			elif route1 is route2 or max(y3, y4) < bottom or min(y3, y4) > top:
				continue

			d1 = orientation(x3, y3, x4, y4, x1, y1)
			d2 = orientation(x3, y3, x4, y4, x2, y2)
			d3 = orientation(x1, y1, x2, y2, x3, y3)
			d4 = orientation(x1, y1, x2, y2, x4, y4)
			if d1 * d2 < -1e-9 and d3 * d4 < -1e-9:
				crossingCount += 1

	return crossingCount


def bends(layout: GraphLayout) -> int:
	"""
	Count the bends of the routes: the points, at which a route changes its direction.

	A point repeated in a route is one point.

	:param layout: The layout.
	:returns:      The number of bends.
	"""
	bendCount = 0
	for route in layout.Routes:
		points = [route.Points[0]]
		for point in route.Points[1:]:
			if abs(point.X - points[-1].X) > EPSILON or abs(point.Y - points[-1].Y) > EPSILON:
				points.append(point)

		for a, b, c in zip(points, points[1:], points[2:]):
			if abs((b.X - a.X) * (c.Y - b.Y) - (b.Y - a.Y) * (c.X - b.X)) > EPSILON:
				bendCount += 1

	return bendCount


def edgeLengths(layout: GraphLayout) -> list[float]:
	"""
	Return the length of each route.

	:param layout: The layout.
	:returns:      The lengths, in the order of the routes.
	"""
	return [
		sum(hypot(end.X - start.X, end.Y - start.Y) for start, end in zip(route.Points, route.Points[1:]))
		for route in layout.Routes
	]


def channelTracks(layout: GraphLayout) -> list[int]:
	"""
	Count the tracks of each channel: the distinct positions of lines running along the ranks between two ranks.

	:param layout: The layout.
	:returns:      The number of tracks per channel, from the first rank's channel to the last one's.
	"""
	horizontal = layout.Direction.IsHorizontal
	bands =      {}
	for placement in layout.Placements:
		box = placement.BoundingBox
		if horizontal:
			low =  box.MinX
			high = box.MaxX
		else:
			low =  box.MinY
			high = box.MaxY

		if placement.Rank in bands:
			bands[placement.Rank] = (min(bands[placement.Rank][0], low), max(bands[placement.Rank][1], high))
		else:
			bands[placement.Rank] = (low, high)

	ordered =  sorted(bands.values())
	channels = [(ordered[number][1], ordered[number + 1][0]) for number in range(len(ordered) - 1)]
	tracks =   [set() for _ in channels]
	for _, x1, y1, x2, y2 in routeSegments(layout):
		if horizontal:
			along =  abs(y1 - y2)
			across = x1 if abs(x1 - x2) < EPSILON else None
		else:
			along =  abs(x1 - x2)
			across = y1 if abs(y1 - y2) < EPSILON else None

		if across is not None and along > EPSILON:
			for number, (low, high) in enumerate(channels):
				if low - EPSILON <= across <= high + EPSILON:
					tracks[number].add(round(across, 3))

	return [len(positions) for positions in tracks]


def boxOverlaps(layout: GraphLayout) -> list[str]:
	"""
	Return the pairs of vertex boxes, which overlap.

	:param layout: The layout.
	:returns:      A description per overlapping pair.
	"""
	placements = sorted(layout.Placements, key=lambda placement: placement.BoundingBox.MinX)
	found =      []
	for number, first in enumerate(placements):
		box = first.BoundingBox
		for second in placements[number + 1:]:
			other = second.BoundingBox
			if other.MinX >= box.MaxX - EPSILON:
				break
			elif (
				min(box.MaxX, other.MaxX) - other.MinX > EPSILON and
				min(box.MaxY, other.MaxY) - max(box.MinY, other.MinY) > EPSILON
			):
				found.append(f"{first!r} overlaps {second!r}")

	return found


def routesThroughBoxes(layout: GraphLayout) -> list[str]:
	"""
	Return the line segments of routes, which pass through the inside of a vertex box.

	:param layout: The layout.
	:returns:      A description per segment and box.
	"""
	found = []
	boxes = [placement.BoundingBox for placement in layout.Placements]
	for route, x1, y1, x2, y2 in routeSegments(layout):
		for box in boxes:
			minX = box.MinX + EPSILON
			maxX = box.MaxX - EPSILON
			minY = box.MinY + EPSILON
			maxY = box.MaxY - EPSILON
			if min(x1, x2) >= maxX or max(x1, x2) <= minX or min(y1, y2) >= maxY or max(y1, y2) <= minY:
				continue

			# Clip the segment's parameter range [0, 1] at the box' four sides; a range left over is inside.
			low =  0.0
			high = 1.0
			for delta, start, minimum, maximum in ((x2 - x1, x1, minX, maxX), (y2 - y1, y1, minY, maxY)):
				if abs(delta) < EPSILON:
					continue

				first =  (minimum - start) / delta
				second = (maximum - start) / delta
				low =    max(low, min(first, second))
				high =   min(high, max(first, second))

			if low < high:
				found.append(f"{route!r} through {box!r}")

	return found


def routeOverlaps(layout: GraphLayout, buses: bool = False) -> list[str]:
	"""
	Return the pairs of routes, which share a part of a line.

	:param layout: The layout.
	:param buses:  Optional, if ``True``, routes sharing an end point (a bus of merged edges) may share lines. Default:
	               ``False``.
	:returns:      A description per pair of overlapping line segments.
	"""
	segments = sorted(routeSegments(layout), key=lambda segment: min(segment[1], segment[3]))
	ends =     {route: {(route.Start.X, route.Start.Y), (route.End.X, route.End.Y)} for route in layout.Routes}
	found =    []
	for number, (route1, x1, y1, x2, y2) in enumerate(segments):
		dx =     x2 - x1
		dy =     y2 - y1
		length = hypot(dx, dy)
		if length < EPSILON:
			continue

		right = max(x1, x2)
		for route2, x3, y3, x4, y4 in segments[number + 1:]:
			if min(x3, x4) > right + EPSILON:
				break
			elif route1 is route2 or (buses and len(ends[route1] & ends[route2]) > 0):
				continue
			elif (
				abs(dx * (y3 - y1) - dy * (x3 - x1)) > EPSILON * length or
				abs(dx * (y4 - y1) - dy * (x4 - x1)) > EPSILON * length
			):
				continue

			start = ((x3 - x1) * dx + (y3 - y1) * dy) / length
			end =   ((x4 - x1) * dx + (y4 - y1) * dy) / length
			if min(length, max(start, end)) - max(0.0, min(start, end)) > EPSILON:
				found.append(f"{route1!r} and {route2!r} at ({x1}, {y1})-({x2}, {y2})")

	return found


def junctionsOffRoutes(layout: GraphLayout) -> list[str]:
	"""
	Return the junctions, which don't lie on their route and on another route of its bus, which shares an end point.

	:param layout: The layout.
	:returns:      A description per junction.
	"""
	def passes(route: EdgeRoute, point: Point2D[float]) -> bool:
		"""
		Nested function checking, if a point lies on a line segment of a route.

		:param route: The route.
		:param point: The point.
		:returns:     ``True``, if the point lies on a line segment of the route.
		"""
		for start, end in zip(route.Points, route.Points[1:]):
			if (
				abs((end.X - start.X) * (point.Y - start.Y) - (end.Y - start.Y) * (point.X - start.X)) <
					EPSILON * max(1.0, hypot(end.X - start.X, end.Y - start.Y)) and
				min(start.X, end.X) - EPSILON <= point.X <= max(start.X, end.X) + EPSILON and
				min(start.Y, end.Y) - EPSILON <= point.Y <= max(start.Y, end.Y) + EPSILON
			):
				return True

		return False

	atEnd: dict[tuple[float, float], list[EdgeRoute]] = {}
	for route in layout.Routes:
		for point in {(route.Start.X, route.Start.Y), (route.End.X, route.End.Y)}:
			atEnd.setdefault(point, []).append(route)

	found = []
	for route in layout.Routes:
		bus = {
			other for point in {(route.Start.X, route.Start.Y), (route.End.X, route.End.Y)} for other in atEnd[point]
			if other is not route
		}
		for junction in route.Junctions:
			if not passes(route, junction):
				found.append(f"{junction!r} of {route!r} is off its route")
			elif not any(passes(other, junction) for other in bus):
				found.append(f"{junction!r} of {route!r} is on no other route of its bus")

	return found


def endsOffBorders(layout: GraphLayout) -> list[str]:
	"""
	Return the route ends, which aren't on the border of their vertex' box, or, at a vertex left out, at its border port.

	An end at a group's vertex may be on the separator below the group's header instead.

	:param layout: The layout.
	:returns:      A description per route end.
	"""
	separators = {
		group.Vertex: group.BoundingBox.MinY + group.Header for group in layout.Groups if group.Header is not None
	}
	found =      []
	for route in layout.Routes:
		for point, vertex in ((route.Start, route.Edge.Source), (route.End, route.Edge.Destination)):
			if not layout.ContainsVertex(vertex):
				position = layout.GetBorderPort(route.Edge).Position
				if abs(point.X - position.X) >= EPSILON or abs(point.Y - position.Y) >= EPSILON:
					found.append(f"{route!r} ends at ({point.X}, {point.Y}) off its border port at {position!r}")

				continue

			box =       layout.GetPlacement(vertex).BoundingBox
			xDistance = min(abs(point.X - box.MinX), abs(point.X - box.MaxX))
			yDistance = min(abs(point.Y - box.MinY), abs(point.Y - box.MaxY))
			if vertex in separators:
				yDistance = min(yDistance, abs(point.Y - separators[vertex]))

			if (
				not box.MinX - EPSILON <= point.X <= box.MaxX + EPSILON or
				not box.MinY - EPSILON <= point.Y <= box.MaxY + EPSILON or
				min(xDistance, yDistance) >= EPSILON
			):
				found.append(f"{route!r} ends at ({point.X}, {point.Y}) off {box!r}")

	return found


def portsOffSides(layout: GraphLayout) -> list[str]:
	"""
	Return the named ports, which aren't on their side of their vertex' box.

	:param layout: The layout.
	:returns:      A description per port.
	"""
	found = []
	for placement in layout.Placements:
		if placement.Ports is None:
			continue

		box = placement.BoundingBox
		for port in placement.Ports.values():
			position = port.Position
			if port.Side is PortSide.North or port.Side is PortSide.South:
				border = box.MinY if port.Side is PortSide.North else box.MaxY
				onSide = abs(position.Y - border) < EPSILON and box.MinX - EPSILON <= position.X <= box.MaxX + EPSILON
			else:
				border = box.MinX if port.Side is PortSide.West else box.MaxX
				onSide = abs(position.X - border) < EPSILON and box.MinY - EPSILON <= position.Y <= box.MaxY + EPSILON

			if not onSide:
				found.append(f"{port!r} off its side of {box!r}")

	return found


def borderPortsOffFrame(layout: GraphLayout) -> list[str]:
	"""
	Return the border ports, which aren't on their side of the frame, or whose label isn't beyond it, outside the frame,
	or overlaps another one's; and the boxes, groups, routes and edge labels outside the frame.

	:param layout: The layout.
	:returns:      A description per border port or element.
	"""
	def overlap(first: BoundingBox2D, second: BoundingBox2D) -> bool:
		"""
		Nested function returning, if two boxes share an area.

		:param first:  The first box.
		:param second: The second box.
		:returns:      ``True``, if the boxes overlap.
		"""
		return (
			min(first.MaxX, second.MaxX) - max(first.MinX, second.MinX) > EPSILON and
			min(first.MaxY, second.MaxY) - max(first.MinY, second.MinY) > EPSILON
		)

	frame =       layout.Frame
	found =       []
	borderPorts = layout.BorderPorts
	for number, borderPort in enumerate(borderPorts):
		position = borderPort.Position
		label =    borderPort.LabelBoundingBox
		if borderPort.Side is PortSide.North:
			onSide = abs(position.Y - frame.MinY) < EPSILON and label.MaxY < frame.MinY
			beyond = label.MinX - EPSILON <= position.X <= label.MaxX + EPSILON
		elif borderPort.Side is PortSide.South:
			onSide = abs(position.Y - frame.MaxY) < EPSILON and label.MinY > frame.MaxY
			beyond = label.MinX - EPSILON <= position.X <= label.MaxX + EPSILON
		elif borderPort.Side is PortSide.West:
			onSide = abs(position.X - frame.MinX) < EPSILON and label.MaxX < frame.MinX
			beyond = label.MinY - EPSILON <= position.Y <= label.MaxY + EPSILON
		else:
			onSide = abs(position.X - frame.MaxX) < EPSILON and label.MinX > frame.MaxX
			beyond = label.MinY - EPSILON <= position.Y <= label.MaxY + EPSILON

		if (
			not onSide or not beyond or not frame.MinX - EPSILON <= position.X <= frame.MaxX + EPSILON or
			not frame.MinY - EPSILON <= position.Y <= frame.MaxY + EPSILON
		):
			found.append(f"{borderPort!r} off its side of {frame!r}")

		for other in borderPorts[number + 1:]:
			if overlap(label, other.LabelBoundingBox):
				found.append(f"{borderPort!r} and {other!r}")

	boxes = [placement.BoundingBox for placement in layout.Placements] + [group.BoundingBox for group in layout.Groups]
	for route in layout.Routes:
		boxes.append(route.BoundingBox)
		boxes.extend(label.BoundingBox for label in route.Labels)

	for box in boxes:
		if (
			box.MinX < frame.MinX - EPSILON or box.MaxX > frame.MaxX + EPSILON or
			box.MinY < frame.MinY - EPSILON or box.MaxY > frame.MaxY + EPSILON
		):
			found.append(f"{box!r} outside of {frame!r}")

	return found


def labelOverlaps(layout: GraphLayout) -> list[str]:
	"""
	Return the edge labels, whose box overlaps a vertex box, another label's box, or a line segment of a route.

	:param layout: The layout.
	:returns:      A description per overlap.
	"""
	def overlap(first: BoundingBox2D, second: BoundingBox2D) -> bool:
		"""
		Nested function returning, if two boxes share an area.

		:param first:  The first box.
		:param second: The second box.
		:returns:      ``True``, if the boxes overlap.
		"""
		return (
			min(first.MaxX, second.MaxX) - max(first.MinX, second.MinX) > EPSILON and
			min(first.MaxY, second.MaxY) - max(first.MinY, second.MinY) > EPSILON
		)

	def crosses(x1: float, y1: float, x2: float, y2: float, box: BoundingBox2D) -> bool:
		"""
		Nested function returning, if a line segment passes through the inside of a box.

		:param x1:  X-coordinate of the segment's start.
		:param y1:  Y-coordinate of the segment's start.
		:param x2:  X-coordinate of the segment's end.
		:param y2:  Y-coordinate of the segment's end.
		:param box: The box.
		:returns:   ``True``, if a part of the segment is inside the box.
		"""
		low =  0.0
		high = 1.0
		for delta, distance in (
			(x1 - x2, x1 - box.MinX - EPSILON),
			(x2 - x1, box.MaxX - EPSILON - x1),
			(y1 - y2, y1 - box.MinY - EPSILON),
			(y2 - y1, box.MaxY - EPSILON - y1)
		):
			if delta == 0:
				if distance < 0:
					return False
			elif delta < 0:
				low = max(low, distance / delta)
			else:
				high = min(high, distance / delta)

		return low < high

	found =    []
	labels =   [label for route in layout.Routes for label in route.Labels]
	segments = routeSegments(layout)
	for number, label in enumerate(labels):
		box = label.BoundingBox
		for placement in layout.Placements:
			if overlap(box, placement.BoundingBox):
				found.append(f"{label!r} and box of {placement!r}")

		for other in labels[number + 1:]:
			if overlap(box, other.BoundingBox):
				found.append(f"{label!r} and {other!r}")

		for route, x1, y1, x2, y2 in segments:
			if crosses(x1, y1, x2, y2, box):
				found.append(f"{label!r} and line of {route!r}")

	return found


def frameErrors(layout: GraphLayout, group: Callable[[Vertex], Nullable[str]]) -> list[str]:
	"""
	Return the vertex boxes outside of their groups' frames or overlapping another group's frame, the subgroups' frames
	outside of their group's frame, and the overlapping frames of other groups.

	:param layout: The layout.
	:param group:  The group function, which the layout used.
	:returns:      A description per vertex and frame, and per pair of frames.
	"""
	def inside(inner: BoundingBox2D, outer: BoundingBox2D) -> bool:
		"""
		Nested function returning, if a box is inside another one.

		:param inner: The inner box.
		:param outer: The outer box.
		:returns:     ``True``, if the inner box is inside.
		"""
		return (
			inner.MinX >= outer.MinX - EPSILON and inner.MaxX <= outer.MaxX + EPSILON and
			inner.MinY >= outer.MinY - EPSILON and inner.MaxY <= outer.MaxY + EPSILON
		)

	def overlap(first: BoundingBox2D, second: BoundingBox2D) -> bool:
		"""
		Nested function returning, if two boxes overlap.

		:param first:  The first box.
		:param second: The second box.
		:returns:      ``True``, if the boxes overlap.
		"""
		return (
			min(first.MaxX, second.MaxX) - max(first.MinX, second.MinX) > EPSILON and
			min(first.MaxY, second.MaxY) - max(first.MinY, second.MinY) > EPSILON
		)

	found =  []
	frames = list(layout.Groups)
	for placement in layout.Placements:
		path =      group(placement.Vertex)
		names =     [] if path is None else [name for name in path.split("/") if name != ""]
		enclosing = {"/".join(names[:depth]) for depth in range(1, len(names) + 1)}
		for frame in frames:
			if frame.Path in enclosing:
				if not inside(placement.BoundingBox, frame.BoundingBox):
					found.append(f"{placement!r} outside of {frame!r}")
			elif overlap(placement.BoundingBox, frame.BoundingBox):
				found.append(f"{placement!r} inside of {frame!r}")

	for number, first in enumerate(frames):
		for second in frames[number + 1:]:
			if second.Path.startswith(f"{first.Path}/"):
				if not inside(second.BoundingBox, first.BoundingBox):
					found.append(f"{second!r} outside of {first!r}")
			elif first.Path.startswith(f"{second.Path}/"):
				if not inside(first.BoundingBox, second.BoundingBox):
					found.append(f"{first!r} outside of {second!r}")
			elif overlap(first.BoundingBox, second.BoundingBox):
				found.append(f"{first!r} overlaps {second!r}")

	return found


class Generators(Testcase):
	def test_Sizes(self) -> None:
		sizes = {graph.Name: graph.Build() for graph in corpus()}
		for name, vertexCount, edgeCount in (
			("Empty",                   0,   0),
			("Single",                  1,   0),
			("SelfLoop",                1,   1),
			("Chain5",                  5,   4),
			("Chain100",              100,  99),
			("Ring3",                   3,   3),
			("Ring10",                 10,  10),
			("TwoCycle",                2,   2),
			("MultiEdges",              3,   5),
			("MultiEdges.Merged",       3,   5),
			("FanOut100",             101, 100),
			("FanIn100",              101, 100),
			("FanOut10.Merged",        11,  10),
			("K3,3",                    6,   9),
			("K5,5",                   10,  25),
			("K3,3.Merged",             6,   9),
			("K5,5.Merged",            10,  25),
			("CliquesInChain",         19,  30),
			("K10",                    10,  45),
			("K20",                    20, 190),
			("LongSkipEdge20",         20,  20),
			("Components5x4",          20,  15),
			("Tree15",                 15,  14),
			("Tree255",               255, 254),
			("Lattice6",               36,  60),
			("Ladder5",                12,  10),
			("CrossedMatching4",        8,   4),
			("Example",                 9,  13),
			("BlockDiagram",            8,   9),
			("StateMachine",            9,  14),
			("ControlFlow",             9,  10),
			("StopWatch.Hierarchy",    15,  14),
			("StopWatch.CompileOrder", 12,  19),
			("StopWatch.Units",        23,  45),
			("StopWatch.Dependency",   65, 218),
			("Random5x1.0",             5,   4),
			("Random5x1.5",             5,   6),
			("Random5x3.0",             5,  13),
			("Random30x1.0",           30,  31),
			("Random30x1.5",           30,  45),
			("Random30x3.0",           30,  83),
			("Random5x1.0.Merged",      5,   4),
			("Random5x1.5.Merged",      5,   6),
			("Random5x3.0.Merged",      5,  13),
			("Random30x1.0.Merged",    30,  31),
			("Random30x1.5.Merged",    30,  45),
			("Random30x3.0.Merged",    30,  83)
		):
			with self.subTest(graph=name):
				self.assertEqual(vertexCount, sizes[name].VertexCount)
				self.assertEqual(edgeCount, sizes[name].EdgeCount)

		self.assertEqual(47, len(sizes))

	def test_RandomGraph_Seed(self) -> None:
		first =  randomGraph(40, 40, 4)
		second = randomGraph(40, 40, 4)
		other =  randomGraph(40, 40, 4, seed=42)

		self.assertEqual(
			[(edge.Source.ID, edge.Destination.ID) for edge in first.IterateEdges()],
			[(edge.Source.ID, edge.Destination.ID) for edge in second.IterateEdges()]
		)
		self.assertNotEqual(
			[(edge.Source.ID, edge.Destination.ID) for edge in first.IterateEdges()],
			[(edge.Source.ID, edge.Destination.ID) for edge in other.IterateEdges()]
		)

	def test_RandomGraph_Labels(self) -> None:
		graph = randomGraph(20, 0, 0, labelLength=5)

		for vertex in graph.IterateVertices():
			self.assertTrue(1 <= len(vertex.Value) <= 5)

	def test_LoadGraph(self) -> None:
		graph = loadGraph("StopWatch.Hierarchy")

		self.assertEqual("StopWatch.Hierarchy", graph.Name)
		self.assertEqual("lib_utilities.counter", next(graph.IterateVertices()).ID)

	def test_BlockDiagram(self) -> None:
		graph = blockDiagram()

		for edge in graph.IterateEdges():
			self.assertIn(edge["sourcePort"], namedPorts(edge.Source))
			self.assertIn(edge["destinationPort"], namedPorts(edge.Destination))
			self.assertEqual(edge["sourcePort"], edgePort(edge.Source, edge))
			self.assertEqual(edge["destinationPort"], edgePort(edge.Destination, edge))


class Metrics(Testcase):
	def _Layout(self, *routes: tuple[tuple[float, float], ...]) -> GraphLayout:
		"""
		Return a layout of two boxes, ``A`` from (0, 0) to (20, 10) and ``B`` from (0, 40) to (20, 50), and routes from A
		to B.

		:param routes: The points of each route.
		:returns:      The layout.
		"""
		graph =  Graph()
		a =      Vertex(vertexID="A", graph=graph)
		b =      Vertex(vertexID="B", graph=graph)
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, Font("monospace", 10), 8)
		VertexPlacement(a, "A", BoundingBox2D(0, 0, 20, 10), 0, 0, parent=layout)
		VertexPlacement(b, "B", BoundingBox2D(0, 40, 20, 50), 1, 0, parent=layout)
		for points in routes:
			EdgeRoute(a.EdgeToVertex(b), [Point2D(x, y) for x, y in points], parent=layout)

		return layout

	def test_Crossings(self) -> None:
		self.assertEqual(1, crossings(self._Layout(((5, 10), (15, 40)), ((15, 10), (5, 40)))))
		self.assertEqual(0, crossings(self._Layout(((5, 10), (5, 40)), ((15, 10), (15, 40)))))

	def test_Crossings_Touching(self) -> None:
		"""Segments sharing a point or touching don't cross."""
		self.assertEqual(0, crossings(self._Layout(((5, 10), (10, 25), (5, 40)), ((15, 10), (10, 25), (15, 40)))))
		self.assertEqual(0, crossings(self._Layout(((5, 10), (5, 25), (15, 25), (15, 40)), ((10, 10), (10, 25)))))

	def test_Crossings_SameRoute(self) -> None:
		self.assertEqual(0, crossings(self._Layout(((5, 10), (15, 30), (15, 20), (5, 40)))))

	def test_Bends(self) -> None:
		self.assertEqual(0, bends(self._Layout(((5, 10), (5, 25), (5, 40)))))
		self.assertEqual(2, bends(self._Layout(((5, 10), (5, 25), (15, 25), (15, 40)))))

	def test_Bends_RepeatedPoint(self) -> None:
		self.assertEqual(1, bends(self._Layout(((5, 10), (5, 25), (5, 25), (15, 25)))))

	def test_EdgeLengths(self) -> None:
		layout = self._Layout(((5, 10), (5, 40)), ((5, 10), (5, 25), (15, 25), (15, 40)))

		self.assertEqual([30, 40], edgeLengths(layout))

	def test_ChannelTracks(self) -> None:
		layout = self._Layout(((5, 10), (5, 20), (15, 20), (15, 40)), ((5, 10), (5, 30), (10, 30), (10, 40)))

		self.assertEqual([2], channelTracks(layout))
		self.assertEqual([0], channelTracks(self._Layout(((5, 10), (5, 40)))))

	def test_BoxOverlaps(self) -> None:
		graph =  Graph()
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, Font("monospace", 10), 8)
		for name, box in (
			("A", BoundingBox2D(0, 0, 20, 10)),
			("B", BoundingBox2D(20, 0, 40, 10)),
			("C", BoundingBox2D(30, 5, 50, 15))
		):
			VertexPlacement(Vertex(vertexID=name, graph=graph), name, box, 0, 0, parent=layout)

		overlaps = boxOverlaps(layout)

		self.assertEqual(1, len(overlaps))
		self.assertIn("'B'", overlaps[0])
		self.assertIn("'C'", overlaps[0])

	def test_RoutesThroughBoxes(self) -> None:
		self.assertEqual([], routesThroughBoxes(self._Layout(((5, 10), (5, 40)))))
		self.assertEqual(1, len(routesThroughBoxes(self._Layout(((5, 10), (5, 25), (30, 25), (30, 45), (10, 45))))))

	def test_RoutesThroughBoxes_Diagonal(self) -> None:
		"""A diagonal line through a box' corner area, but outside of it, doesn't pass through the box."""
		self.assertEqual([], routesThroughBoxes(self._Layout(((20, 5), (30, 5), (30, 38), (18, 55)))))
		self.assertEqual(1, len(routesThroughBoxes(self._Layout(((20, 5), (30, 5), (30, 38), (5, 48))))))

	def test_RouteOverlaps(self) -> None:
		self.assertEqual([], routeOverlaps(self._Layout(((5, 10), (5, 40)), ((15, 10), (15, 40)))))
		self.assertEqual(1, len(routeOverlaps(self._Layout(((5, 10), (5, 30), (15, 30)), ((5, 20), (5, 40))))))
		self.assertEqual([], routeOverlaps(self._Layout(((5, 10), (5, 25)), ((5, 25), (5, 40)))))

	def test_RouteOverlaps_Buses(self) -> None:
		"""Routes sharing an end point may share a line, if they are buses; other routes may not."""
		shared = self._Layout(((5, 10), (5, 30), (15, 30), (15, 40)), ((5, 10), (5, 30), (10, 30), (10, 40)))
		apart =  self._Layout(((5, 10), (5, 30), (15, 30), (15, 40)), ((10, 10), (10, 30), (5, 30), (5, 40)))

		self.assertEqual(2, len(routeOverlaps(shared)))
		self.assertEqual([], routeOverlaps(shared, True))
		self.assertEqual(1, len(routeOverlaps(apart, True)))

	def test_RouteOverlaps_Diagonal(self) -> None:
		self.assertEqual(1, len(routeOverlaps(self._Layout(((0, 10), (20, 30)), ((10, 20), (30, 40))))))
		self.assertEqual([], routeOverlaps(self._Layout(((0, 10), (20, 30)), ((10, 21), (30, 41)))))

	def test_JunctionsOffRoutes(self) -> None:
		"""A junction lies on its route and on another route sharing an end point; one off its route, one alone, don't."""
		graph =  Graph()
		a =      Vertex(vertexID="A", graph=graph)
		b =      Vertex(vertexID="B", graph=graph)
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, Font("monospace", 10), 8)
		VertexPlacement(a, "A", BoundingBox2D(0, 0, 20, 10), 0, 0, parent=layout)
		VertexPlacement(b, "B", BoundingBox2D(0, 40, 20, 50), 1, 0, parent=layout)
		for points, junction in (
			(((5, 10), (5, 30), (15, 30), (15, 40)), (10, 30)),
			(((5, 10), (5, 30), (10, 30), (10, 40)), (10, 30)),
			(((5, 10), (5, 20), (0, 20), (0, 40)),   (5, 25)),
			(((18, 10), (18, 40)),                   (18, 25))
		):
			EdgeRoute(a.EdgeToVertex(b), [Point2D(x, y) for x, y in points], junctions=[Point2D(*junction)], parent=layout)

		found = junctionsOffRoutes(layout)

		self.assertEqual(2, len(found))
		self.assertIn("is off its route", found[0])
		self.assertIn("is on no other route of its bus", found[1])

	def test_EndsOffBorders(self) -> None:
		self.assertEqual([], endsOffBorders(self._Layout(((5, 10), (5, 40)), ((20, 5), (25, 5), (25, 45), (20, 45)))))
		self.assertEqual(1, len(endsOffBorders(self._Layout(((5, 5), (5, 40))))))
		self.assertEqual(1, len(endsOffBorders(self._Layout(((5, 10), (5, 30))))))

	def test_BorderPorts(self) -> None:
		"""A route ends at its border port; a border port off its side and a box outside of the frame are found."""
		graph =  Graph()
		a =      Vertex(vertexID="A", graph=graph)
		b =      Vertex(vertexID="B", graph=graph)
		frame =  BoundingBox2D(0, 0, 20, 50)
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, Font("monospace", 10), 8, frame=frame)
		VertexPlacement(a, "A", BoundingBox2D(0, 0, 20, 10), 0, 0, parent=layout)
		on =  a.EdgeToVertex(b)
		off = a.EdgeToVertex(b)
		BorderPortPlacement(
			on, EdgeEnd.Destination, "B", PortSide.South, Point2D(5, 50), BoundingBox2D(0, 54, 10, 64), parent=layout
		)
		BorderPortPlacement(
			off, EdgeEnd.Destination, "B", PortSide.South, Point2D(15, 40), BoundingBox2D(10, 54, 20, 64), parent=layout
		)
		EdgeRoute(on, (Point2D(5, 10), Point2D(5, 50)), parent=layout)
		EdgeRoute(off, (Point2D(15, 10), Point2D(15, 50)), parent=layout)

		ends =  endsOffBorders(layout)
		found = borderPortsOffFrame(layout)

		self.assertEqual(1, len(ends))
		self.assertIn("off its border port at Point2D(15, 40)", ends[0])
		self.assertEqual(1, len(found))
		self.assertIn("Point2D(15, 40)", found[0])

		VertexPlacement(b, "B", BoundingBox2D(0, 60, 20, 70), 1, 0, parent=layout)

		self.assertEqual(2, len(borderPortsOffFrame(layout)))

	def test_LabelOverlaps(self) -> None:
		"""A label beside its line overlaps nothing; one across two lines and another label overlaps three times."""
		layout =      self._Layout()
		source =      layout.Placements[0].Vertex
		destination = layout.Placements[1].Vertex
		route =       EdgeRoute(source.EdgeToVertex(destination), (Point2D(10, 10), Point2D(10, 40)), parent=layout)
		EdgeLabelPlacement("ok", BoundingBox2D(14, 20, 34, 30), parent=route)

		self.assertEqual([], labelOverlaps(layout))

		route = EdgeRoute(source.EdgeToVertex(destination), (Point2D(5, 10), Point2D(5, 40)), parent=layout)
		EdgeLabelPlacement("on", BoundingBox2D(0, 20, 20, 30), parent=route)

		self.assertEqual(3, len(labelOverlaps(layout)))

	def test_FrameErrors(self) -> None:
		"""Vertex A in frame a, B outside: fine; then C inside a without being in it, and a frame b overlapping a."""
		graph =  Graph()
		layout = GraphLayout(graph, LayoutDirection.TopToBottom, Font("monospace", 10), 8)
		paths =  {"A": "a/x", "B": None, "C": None}
		for name, box in (
			("A", BoundingBox2D(10, 10, 30, 20)),
			("B", BoundingBox2D(50, 10, 70, 20))
		):
			VertexPlacement(Vertex(vertexID=name, graph=graph), name, box, 0, 0, parent=layout)

		GroupPlacement("a", BoundingBox2D(0, 0, 40, 30), parent=layout)
		GroupPlacement("a/x", BoundingBox2D(5, 5, 35, 25), parent=layout)

		self.assertEqual([], frameErrors(layout, lambda vertex: paths[vertex.ID]))

		VertexPlacement(Vertex(vertexID="C", graph=graph), "C", BoundingBox2D(1, 1, 4, 4), 0, 1, parent=layout)
		GroupPlacement("b", BoundingBox2D(36, 0, 45, 30), parent=layout)

		found = frameErrors(layout, lambda vertex: paths[vertex.ID])

		self.assertEqual(2, len(found))
		self.assertIn("'C'", found[0])
		self.assertIn("overlaps", found[1])

	def test_PortsOffSides(self) -> None:
		layout = self._Layout()
		upper =  layout.Placements[0]
		PortPlacement("on", PortSide.South, Point2D(5, 10), parent=upper)
		PortPlacement("off", PortSide.East, Point2D(5, 10), parent=upper)

		found = portsOffSides(layout)

		self.assertEqual(1, len(found))
		self.assertIn("'off'", found[0])


class Invariants(Testcase):
	"""Each graph of the corpus, laid out with every node placement and edge routing."""

	def _Check(self, group: str, randomSizes: Iterable[int] = (5, 30)) -> None:
		"""
		Lay out each graph of a group of the corpus and check the invariants of a layout.

		:param group:       The group.
		:param randomSizes: Optional, vertex counts of the random graphs. Default: ``(5, 30)``.
		"""
		graphs = [graph for graph in corpus(randomSizes) if graph.Group == group]
		self.assertGreater(len(graphs), 0)
		for corpusGraph in graphs:
			graph = corpusGraph.Build()
			for placement in NodePlacement:
				for routing in EdgeRouting:
					with self.subTest(graph=corpusGraph.Name, placement=placement.name, routing=routing.name):
						layout = LayeredLayout(nodePlacement=placement, edgeRouting=routing, **corpusGraph.Settings).Compute(graph)
						again =  LayeredLayout(nodePlacement=placement, edgeRouting=routing, **corpusGraph.Settings).Compute(graph)

						self.assertEqual(graph.VertexCount, layout.PlacementCount)
						self.assertEqual(graph.EdgeCount, layout.RouteCount)
						self.assertEqual([], boxOverlaps(layout))
						self.assertEqual([], routesThroughBoxes(layout))
						self.assertEqual([], endsOffBorders(layout))
						self.assertEqual([], portsOffSides(layout))
						self.assertEqual([], routeOverlaps(layout, corpusGraph.Settings.get("mergeEdges", False)))
						self.assertEqual([], junctionsOffRoutes(layout))

						self.assertEqual(
							[(placement.BoundingBox.MinX, placement.BoundingBox.MinY) for placement in layout.Placements],
							[(placement.BoundingBox.MinX, placement.BoundingBox.MinY) for placement in again.Placements]
						)
						self.assertEqual(
							[[(point.X, point.Y) for point in route.Points] for route in layout.Routes],
							[[(point.X, point.Y) for point in route.Points] for route in again.Routes]
						)

	def test_Corner(self) -> None:
		self._Check("corner")

	def test_Ports(self) -> None:
		self._Check("ports")

	def test_StateMachines(self) -> None:
		self._Check("fsm")

	def test_Real(self) -> None:
		self._Check("real")

	def test_Random(self) -> None:
		self._Check("random")

	@mark.skipif(
		gettrace() is not None,
		reason="A trace function, e.g. coverage on Python < 3.14 or on PyPy, slows the 36 layouts to over an hour."
	)
	def test_Random_300(self) -> None:
		"""The random graphs of 300 vertices: 36 layouts, of which network simplex at density 3 takes about 7 s each."""
		self._Check("random", (300, ))

	def test_Merged(self) -> None:
		self._Check("merged")

	@mark.skipif(
		gettrace() is not None,
		reason="A trace function, e.g. coverage on Python < 3.14 or on PyPy, slows the 36 layouts to over an hour."
	)
	def test_Merged_300(self) -> None:
		"""The random graphs of 300 vertices with merged edges: 36 layouts, as many as :meth:`test_Random_300`."""
		self._Check("merged", (300, ))
