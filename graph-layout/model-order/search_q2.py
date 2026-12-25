"""Random FSM-like and DAG-like graphs: mean crossings and order violations per model order variant."""
import random
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "prototype"))

from pyTooling.Graph                import Graph, Vertex
from pyTooling.Graph.Layout         import LayoutDirection
from ModelOrder import ABLATION, CTX, VARIANTS

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "ablation":
	VARIANTS = ABLATION


def fsm(rng, n):
	"""States declared along the main path; each state has a forward edge, some skip/back edges; edges per source."""
	graph = Graph()
	v = [Vertex(vertexID=f"s{i}", value=f"s{i}", graph=graph) for i in range(n)]
	edges = []
	for i in range(n):
		targets = [(i + 1) % n]
		for _ in range(rng.choice((0, 1, 1, 2))):
			j = rng.randrange(n)
			if j != i and j not in targets:
				targets.append(j)
		for j in targets:
			edges.append((i, j))
	for i, j in edges:
		v[i].EdgeToVertex(v[j])
	return graph, LayoutDirection.LeftToRight


def dag(rng, n):
	"""Blocks declared rank by rank; each block feeds 1-3 later blocks."""
	graph = Graph()
	v = [Vertex(vertexID=f"b{i}", value=f"b{i}", graph=graph) for i in range(n)]
	for i in range(n - 1):
		targets = set()
		for _ in range(rng.choice((1, 1, 2, 3))):
			targets.add(rng.randrange(i + 1, min(n, i + 6)))
		for j in sorted(targets):
			v[i].EdgeToVertex(v[j])
	return graph, LayoutDirection.TopToBottom


def run(kind, factory, count, seed):
	rng = random.Random(seed)
	sums = {name: [0, 0, 0, 0, 0] for name in list(VARIANTS) + (["best(post,tie)"] if "post" in VARIANTS else [])}  # crossings, V, E, worse-than-today crossings, better
	for _ in range(count):
		n = rng.randrange(6, 13)
		graph, direction = factory(rng, n)
		results = {}
		for name, cls in VARIANTS.items():
			CTX["stats"].clear()
			cls(direction=direction, label=lambda vertex: vertex.Value).Compute(graph)
			results[name] = tuple(sum(stat[k] for stat in CTX["stats"]) for k in range(3))
		if "post" in results and "tie" in results:
			results["best(post,tie)"] = min(results["post"], results["tie"], key=lambda r: (r[0], r[1] + r[2]))
		for name, (c, v, e) in results.items():
			s = sums[name]
			s[0] += c
			s[1] += v
			s[2] += e
			s[3] += c > results["today"][0]
			s[4] += c < results["today"][0]
	print(f"### {kind}: {count} random graphs, 6-12 vertices (seed {seed})")
	print()
	print("| Variant | Crossings (sum) | V (sum) | E (sum) | V+E (sum) | graphs with more crossings than today | fewer |")
	print("|---|---:|---:|---:|---:|---:|---:|")
	for name, (c, v, e, worse, better) in sums.items():
		print(f"| {name} | {c} | {v} | {e} | {v + e} | {worse} | {better} |")
	print()


def nth(factory, seed, index):
	"""The index-th random graph of a run (0-based)."""
	rng = random.Random(seed)
	for _ in range(index + 1):
		n =      rng.randrange(6, 13)
		result = factory(rng, n)
	return result


if __name__ == "__main__":
	run("FSM-like (left to right)", fsm, 200, 916)
	run("DAG-like (top to bottom)", dag, 200, 917)
