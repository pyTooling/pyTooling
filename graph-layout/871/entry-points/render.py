"""
Pictures for pyTooling #871 (entry and exit points). Entry points yellow, exit points blue.

Usage: PYTHONPATH=/work/_worktrees/pyTooling-layout-roots python3 render.py <out dir> [--probe]
"""
import sys
from pathlib import Path

from pyTooling.Graph                         import Graph, Vertex
from pyTooling.Graph.Layout.Layered          import LayeredLayout
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder
from pyTooling.Cartesian2D.Drawing           import Fill, RGBAColor
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)


def build(edges: list[tuple[str, str]]) -> Graph:
	graph =    Graph()
	vertices = {}
	for source, destination in edges:
		for name in (source, destination):
			if name not in vertices:
				vertices[name] = Vertex(vertexID=name, graph=graph)
		vertices[source].EdgeToVertex(vertices[destination])
	return graph


# doc/DataStructures/StateMachine.rst, edges in the order of the mermaid source
STATEMACHINE = [
	("Idle", "Check"), ("Check", "Prepare"), ("Prepare", "Write"), ("Write", "WriteWait"), ("WriteWait", "Finished"),
	("Check", "Retry"), ("Retry", "Check"), ("Retry", "Idle"), ("Idle", "Prepare"), ("Read", "Idle"),
	("Prepare", "Read"), ("Read", "ReadWait"), ("ReadWait", "Finished"), ("Finished", "Idle")
]
# a loop: 3 is its head, 7 -> 3 its back edge
CFG = [
	("entry", "2"), ("2", "3"), ("3", "4"), ("4", "5"), ("4", "6"), ("5", "7"), ("6", "7"), ("7", "3"), ("3", "8"),
	("8", "exit")
]

CASES = (
	# file name,                 edges,        entry points, exit points,  exitPointsLast
	("statemachine",             STATEMACHINE, ["Idle"],     ["Finished"], False),
	("cfg-exitpointslast-off",   CFG,          ["entry"],    ["exit"],     False),
	("cfg-exitpointslast-on",    CFG,          ["entry"],    ["exit"],     True),
	("statemachine-check-exitpointslast-on", STATEMACHINE, ["Check"], ["Finished"], True),
)


class Builder(CanvasBuilder):
	def _VertexFill(self, placement):
		if placement.Vertex.IsEntryPoint:
			return Fill(RGBAColor(255, 230, 150))
		elif placement.Vertex.IsExitPoint:
			return Fill(RGBAColor(170, 210, 255))

		return super()._VertexFill(placement)


for name, edges, entries, exits, last in CASES:
	graph = build(edges)
	graph.EntryPoints = [graph.GetVertexByID(vertexID) for vertexID in entries]
	graph.ExitPoints =  [graph.GetVertexByID(vertexID) for vertexID in exits]
	layout = LayeredLayout(exitPointsLast=last).Compute(graph)
	ranks = sorted((p.Rank, p.Label) for p in layout.Placements)
	reversedEdges = [f"{r.Edge.Source.ID}->{r.Edge.Destination.ID}" for r in layout.Routes if r.IsReversed]
	print(f"{name}: reversed={reversedEdges} ranks={ranks}")
	if "--probe" not in sys.argv:
		MatplotlibRenderer(Builder().Build(layout), dpi=200).Write(OUT / f"{name}.png")
