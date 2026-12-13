"""Graphs and metrics for the #875 pictures; the generators are those of round 1's measure.py."""
import sys
from random import Random

from pyTooling.Graph                import Graph, Vertex
from pyTooling.Graph.Layout         import LayoutDirection, Port, PortSide
from pyTooling.Graph.Layout.Layered import LayeredLayout, NodePlacement

sys.path.insert(0, "/work/_worktrees/pyTooling-layout-port-crossings")
from tests.unit.Graph.Layout import Corpus  # noqa: E402


def vertices(n):
	graph = Graph()
	return graph, [Vertex(vertexID=f"v{i}", graph=graph) for i in range(n)]


def bipartite(a, b):
	graph, v = vertices(a + b)
	for x in v[:a]:
		for y in v[a:]:
			x.EdgeToVertex(y)
	return graph


def randomGraph(count, extraEdges, backEdges, seed=4711):
	random = Random(seed)
	graph, v = vertices(count)
	for number in range(1, count):
		v[random.randrange(max(0, number - 20), number)].EdgeToVertex(v[number])
	for _ in range(extraEdges):
		source = random.randrange(count)
		destination = random.randrange(count)
		if source < destination:
			v[source].EdgeToVertex(v[destination])
	for _ in range(backEdges):
		source = random.randrange(count)
		destination = random.randrange(count)
		if source > destination:
			v[source].EdgeToVertex(v[destination])
	return graph


def blockDiagram(blocks, edges, feedback, seed, pins=4):
	random = Random(seed)
	graph, v = vertices(blocks)
	for number in range(1, blocks):
		source = v[random.randrange(max(0, number - 6), number)]
		edge = source.EdgeToVertex(v[number])
		edge["pins"] = (f"o{random.randrange(pins)}", f"i{random.randrange(pins)}")
	for _ in range(edges):
		a = random.randrange(blocks)
		b = random.randrange(blocks)
		if a < b:
			edge = v[a].EdgeToVertex(v[b])
			edge["pins"] = (f"o{random.randrange(pins)}", f"i{random.randrange(pins)}")
	for _ in range(feedback):
		a = random.randrange(blocks)
		b = random.randrange(blocks)
		if a > b:
			edge = v[a].EdgeToVertex(v[b])
			edge["pins"] = (f"o{random.randrange(pins)}", f"i{random.randrange(pins)}")
	pinPorts = {
		**{f"i{n}": Port(PortSide.West, order=n) for n in range(pins)},
		**{f"o{n}": Port(PortSide.East, order=n) for n in range(pins)}
	}
	return graph, (lambda vertex: pinPorts), (lambda vertex, edge: edge["pins"][0] if vertex is edge.Source else edge["pins"][1])


def stopwatch():
	sys.path.insert(1, "/work/_scratchpad/agents/layout-rework")
	import samples
	return samples.stopwatch().DependencyGraph


def metrics(layout):
	box = layout.BoundingBox
	return {
		"size":      f"{box.Width:.0f} x {box.Height:.0f}",
		"crossings": Corpus.crossings(layout),
		"bends":     Corpus.bends(layout),
		"overlaps":  len(Corpus.routeOverlaps(layout)),
	}
