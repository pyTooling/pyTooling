"""Pictures for pyTooling #871 Q4: what a named start vertex does. Run with PYTHONPATH=<variant tree> <out dir> [--probe]."""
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


CASES = {
	# the state machine of doc/DataStructures/StateMachine.rst, start state 'Idle'
	"statemachine": (
		[("Idle", "Check"), ("Check", "Prepare"), ("Check", "Idle"), ("Prepare", "Read"), ("Prepare", "Write"), ("Read", "ReadWait"),
		 ("ReadWait", "Read"), ("ReadWait", "Finished"), ("Write", "WriteWait"), ("WriteWait", "Write"), ("WriteWait", "Finished"),
		 ("Finished", "Idle"), ("Read", "Retry"), ("Retry", "Check")],
		"Idle"
	),
	# a state machine, whose start state 'Idle' is entered from 'PowerOn' and 'Error'
	"poweron": (
		[("PowerOn", "Init"), ("Init", "Idle"), ("Idle", "Run"), ("Run", "Done"), ("Done", "Idle"), ("Run", "Error"), ("Error", "Idle")],
		"Idle"
	),
	# a pipeline, whose start is named in its middle
	"chain": (
		[("A", "B"), ("B", "C"), ("C", "D"), ("D", "E")],
		"C"
	),
}


class Builder(CanvasBuilder):
	def _VertexFill(self, placement):
		return Fill(RGBAColor(255, 230, 150)) if placement.Vertex.ID == START else super()._VertexFill(placement)


for name, (edges, start) in CASES.items():
	START  = start
	layout = LayeredLayout(root=lambda vertex: vertex.ID == start).Compute(build(edges))
	ranks  = sorted(((p.Rank, p.Label) for p in layout.Placements))
	print(f"{name}: reversed={layout.ReversedEdgeCount} ranks={ranks}")
	if "--probe" not in sys.argv:
		MatplotlibRenderer(Builder().Build(layout), dpi=200).Write(OUT / f"{name}.png")
