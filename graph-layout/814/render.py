"""
Pictures and measurements for pyTooling #814 (restacked onto dev), Q1 and Q5.

Run with the tree to measure first on the path (dev has no 'arrowLength' setting):

  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<tree> python3 -I render.py <q1|q5|measure> <label> <out dir>
"""
import sys
from math   import hypot
from pathlib import Path
from random import Random

sys.path.insert(0, sys.argv[4] if len(sys.argv) > 4 else "")  # -I drops PYTHONPATH: the tree comes as 4th argument

from pyTooling.Graph                         import Graph, Vertex
from pyTooling.Graph.Layout                  import LayoutDirection, Port, PortSide
from pyTooling.Graph.Layout.Layered          import LayeredLayout, EdgeRouting
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer
import pyTooling.Graph.Layout as LayoutPackage

case =  sys.argv[1]
label = sys.argv[2]
OUT =   Path(sys.argv[3])
OUT.mkdir(parents=True, exist_ok=True)
HAS_ARROW = "arrowLength" in LayeredLayout.__init__.__code__.co_varnames
print(f"# {label}: pyTooling.Graph.Layout from {LayoutPackage.__file__}", file=sys.stderr)


def layout(graph: Graph, **kwargs):
	if not HAS_ARROW:
		kwargs.pop("arrowLength", None)
	return LayeredLayout(**kwargs).Compute(graph)


def write(name: str, result) -> None:
	MatplotlibRenderer(CanvasBuilder().Build(result), dpi=200).Write(OUT / f"{name}.png")
	box = result.BoundingBox
	print(f"{name}: width={box.Width:g} height={box.Height:g}")


# --------------------------------------------------------------------------------------------------------- graphs
def blockDiagram() -> Graph:
	"""#754 block diagram plus a back edge pins -> cpu (a head on the upper side of a channel)."""
	graph = Graph()
	v = {name: Vertex(vertexID=name, graph=graph) for name in ("clk", "cpu", "ram", "uart", "gpio", "pins")}
	for name in ("ram", "uart", "gpio"):
		v["cpu"].EdgeToVertex(v[name])
	for name in ("uart", "gpio"):
		v[name].EdgeToVertex(v["pins"])
	for name in ("cpu", "ram", "uart", "gpio"):
		v["clk"].EdgeToVertex(v[name])
	v["pins"].EdgeToVertex(v["cpu"])
	return graph


def vertices(n):
	graph = Graph()
	return graph, [Vertex(vertexID=f"v{i}", graph=graph) for i in range(n)]


def chain(n):
	graph, v = vertices(n)
	for a, b in zip(v, v[1:]):
		a.EdgeToVertex(b)
	return graph


def cycle(n):
	graph, v = vertices(n)
	for a, b in zip(v, v[1:] + v[:1]):
		a.EdgeToVertex(b)
	return graph


def longEdge(n):
	graph, v = vertices(n)
	for a, b in zip(v, v[1:]):
		a.EdgeToVertex(b)
	v[0].EdgeToVertex(v[-1])
	return graph


def fan(n, out=True):
	graph, v = vertices(n + 1)
	for x in v[1:]:
		v[0].EdgeToVertex(x) if out else x.EdgeToVertex(v[0])
	return graph


def clique(n):
	graph, v = vertices(n)
	for i in range(n):
		for j in range(i + 1, n):
			v[i].EdgeToVertex(v[j])
	return graph


def bipartite(a, b):
	graph, v = vertices(a + b)
	for x in v[:a]:
		for y in v[a:]:
			x.EdgeToVertex(y)
	return graph


def lattice(k):
	graph, v = vertices(k * k)
	for i in range(k):
		for j in range(k):
			if i + 1 < k:
				v[i * k + j].EdgeToVertex(v[(i + 1) * k + j])
			if j + 1 < k:
				v[i * k + j].EdgeToVertex(v[i * k + j + 1])
	return graph


def selfLoops():
	graph, v = vertices(3)
	v[0].EdgeToVertex(v[1]); v[0].EdgeToVertex(v[1]); v[1].EdgeToVertex(v[1]); v[1].EdgeToVertex(v[1]); v[1].EdgeToVertex(v[2])
	return graph


def docExample():
	graph = Graph()
	v = {n: Vertex(vertexID=n, graph=graph) for n in "ABCDEFGHI"}
	for a, b in ["AB", "BE", "GF", "AC", "CG", "GH", "HD", "DA", "DB", "FB", "IE", "EF", "FD", "AA", "HD"]:
		v[a].EdgeToVertex(v[b])
	return graph


def randomGraph(count, extraEdges, backEdges, seed=4711):
	random =   Random(seed)
	graph, v = vertices(count)
	for number in range(1, count):
		v[random.randrange(max(0, number - 20), number)].EdgeToVertex(v[number])
	for _ in range(extraEdges):
		s, d = random.randrange(count), random.randrange(count)
		if s < d:
			v[s].EdgeToVertex(v[d])
	for _ in range(backEdges):
		s, d = random.randrange(count), random.randrange(count)
		if s > d:
			v[s].EdgeToVertex(v[d])
	return graph


def q5Graph():
	"""A self-loop on A; B -> C and A -> C enter C's east side through two lanes."""
	graph = Graph()
	a = Vertex(vertexID="A", graph=graph)
	b = Vertex(vertexID="B", graph=graph)
	c = Vertex(vertexID="C", graph=graph)
	a.EdgeToVertex(a)
	a.EdgeToVertex(b)
	a.EdgeToVertex(c)
	b.EdgeToVertex(c)
	return graph, (lambda vertex, edge: Port(PortSide.East) if vertex is c else None)


# --------------------------------------------------------------------------------------------------------- metrics
def bends(result):
	count = 0
	for route in result.Routes:
		p = route.Points
		for a, b, c in zip(p, p[1:], p[2:]):
			if abs((b.X - a.X) * (c.Y - b.Y) - (b.Y - a.Y) * (c.X - b.X)) > 1e-6:
				count += 1
	return count


def crossedHeads(result, arrowLength):
	"""Arrowheads of 'arrowLength' (clamped to the last segment, as the drawing does), which another line touches or crosses."""
	lines = [(route, a, b) for route in result.Routes for a, b in zip(route.Points, route.Points[1:])]
	found = 0
	for route in result.Routes:
		tip =  route.Points[-1]
		last = route.Points[-2]
		length = hypot(tip.X - last.X, tip.Y - last.Y)
		head = min(arrowLength, length)
		ux, uy = (tip.X - last.X) / length, (tip.Y - last.Y) / length
		bx, by = tip.X - ux * head, tip.Y - uy * head
		for other, a, b in lines:
			if other is route:
				continue
			# axis-parallel heads and lines only (orthogonal routes)
			if abs(ux) < 1e-9 and abs(a.Y - b.Y) < 1e-9:      # vertical head, horizontal line
				if min(a.X, b.X) - 1e-6 <= tip.X <= max(a.X, b.X) + 1e-6 and 1e-6 < abs(a.Y - tip.Y) < head + 1e-6 and (a.Y - tip.Y) * uy < 0:
					found += 1
					break
			elif abs(uy) < 1e-9 and abs(a.X - b.X) < 1e-9:    # horizontal head, vertical line
				if min(a.Y, b.Y) - 1e-6 <= tip.Y <= max(a.Y, b.Y) + 1e-6 and 1e-6 < abs(a.X - tip.X) < head + 1e-6 and (a.X - tip.X) * ux < 0:
					found += 1
					break
	return found


def clamped(result, arrowLength):
	"""Arrowheads, whose last segment is shorter than 'arrowLength' (the drawing shortens them)."""
	count = 0
	for route in result.Routes:
		tip, last = route.Points[-1], route.Points[-2]
		if hypot(tip.X - last.X, tip.Y - last.Y) < arrowLength - 1e-9:
			count += 1
	return count


GRAPHS = (
	("block diagram #754", blockDiagram),
	("doc example", docExample),
	("chain 20", lambda: chain(20)),
	("cycle 10", lambda: cycle(10)),
	("long edge 20", lambda: longEdge(20)),
	("fan-out 20", lambda: fan(20)),
	("fan-in 20", lambda: fan(20, False)),
	("K10", lambda: clique(10)),
	("K5,5", lambda: bipartite(5, 5)),
	("lattice 6x6", lambda: lattice(6)),
	("self-loops", selfLoops),
	("random 60", lambda: randomGraph(60, 60, 8)),
)

if case == "q1":
	if HAS_ARROW:
		for name, margin in (("q1-a-margin15", 15), ("q1-b-margin7", 7), ("q1-c-margin10", 10)):
			write(name, layout(blockDiagram(), arrowLength=8, channelMargin=margin))
	else:
		write("q1-dev-margin15", layout(blockDiagram()))
elif case == "q5":
	graph, port = q5Graph()
	for length in (8, 14):
		write(f"q5-{label}-ortho-arrow{length}", layout(graph, arrowLength=length, port=port))
		write(f"q5-{label}-polyline-arrow{length}", layout(graph, arrowLength=length, edgeRouting=EdgeRouting.Polyline))
elif case == "measure":
	settings = [("dev", {}), ("dev m8", {"channelMargin": 8})] if not HAS_ARROW else [
		(f"{label} m8",  {"channelMargin": 8}),
		(f"{label} m15", {"channelMargin": 15}),
		(f"{label} m7",  {"channelMargin": 7}),
		(f"{label} m10", {"channelMargin": 10}),
	]
	if label == "q5b":
		settings = [("q5b m15 a8", {"channelMargin": 15}), ("q5b m15 a14", {"channelMargin": 15, "arrowLength": 14})]
	elif HAS_ARROW:
		settings.append((f"{label} m15 a14", {"channelMargin": 15, "arrowLength": 14}))
	for graphName, factory in GRAPHS:
		for name, kwargs in settings:
			for routing in (EdgeRouting.Orthogonal, EdgeRouting.Polyline):
				result = layout(factory(), edgeRouting=routing, **kwargs)
				box =    result.BoundingBox
				arrow =  kwargs.get("arrowLength", 8)
				print(
					f"{graphName}\t{name}\t{routing.name}\t{box.Width:g}\t{box.Height:g}\t{bends(result)}\t"
					f"{crossedHeads(result, arrow) if routing is EdgeRouting.Orthogonal else '-'}\t{clamped(result, arrow)}"
				)
