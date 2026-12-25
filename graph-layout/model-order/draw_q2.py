"""Render the #916 Q2 examples per model order variant and print crossings / order violations as a Markdown table."""
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "prototype"))

import pyTooling.Graph.Layout
print(pyTooling.Graph.Layout.__file__, file=sys.stderr)

from pyTooling.Graph                         import Graph, Vertex
from pyTooling.Graph.Layout                  import LayoutDirection
from pyTooling.Graph.Layout.Layered          import LayeredLayout
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer, MatplotlibFormat
from pyTooling.StateMachine                  import State, StateMachine, Transition

from ModelOrder import CTX, VARIANTS
from search_q2  import dag, fsm, nth


def uart():
	"""UART receiver FSM, states and transitions in declaration order."""
	fsm =    StateMachine("uart_rx")
	idle =   State("Idle", initial=True, parent=fsm)
	start =  State("Start",  parent=fsm)
	data =   State("Data",   parent=fsm)
	parity = State("Parity", parent=fsm)
	stop =   State("Stop",   parent=fsm)
	error =  State("Error",  parent=fsm)
	Transition(idle,   start,  "rx=0")
	Transition(start,  data,   "mid")
	Transition(start,  idle,   "rx=1 @mid")
	Transition(data,   data,   "bit<7")
	Transition(data,   parity, "bit=7")
	Transition(parity, stop,   "ok")
	Transition(parity, error,  "fail")
	Transition(stop,   idle,   "rx=1")
	Transition(stop,   error,  "rx=0")
	Transition(error,  idle,   "rx=1")
	return fsm.ToGraph(), LayoutDirection.LeftToRight, True


def docs():
	"""Statemachine graph of doc/DataStructures/StateMachine.rst (mermaid example), edges in the order written there."""
	fsm = StateMachine("controller")
	s = {}
	for name in ("Idle", "Check", "Prepare", "Read", "Finished", "Write", "Retry", "WriteWait", "ReadWait"):
		s[name] = State(name, initial=(name == "Idle"), parent=fsm)
	for src, dst in (
		("Idle", "Check"), ("Check", "Prepare"), ("Prepare", "Write"),
		("Write", "WriteWait"), ("WriteWait", "Finished"),
		("Check", "Retry"), ("Retry", "Check"),
		("Retry", "Idle"), ("Idle", "Prepare"),
		("Read", "Idle"),
		("Prepare", "Read"), ("Read", "ReadWait"), ("ReadWait", "Finished"), ("Finished", "Idle"),
	):
		Transition(s[src], s[dst])
	return fsm.ToGraph(), LayoutDirection.LeftToRight, False


def mux():
	"""Block-diagram-like DAG: four inputs in0..in3, each through a register, into a mux; select through a decoder."""
	graph = Graph()
	names = (
		"in0", "in1", "in2", "in3", "sel",
		"reg0", "reg1", "reg2", "reg3", "dec",
		"mux", "out", "valid"
	)
	v = {name: Vertex(vertexID=name, value=name, graph=graph) for name in names}
	for src, dst in (
		("in0", "reg0"), ("in1", "reg1"), ("in2", "reg2"), ("in3", "reg3"),
		("sel", "dec"),
		("reg0", "mux"), ("reg1", "mux"), ("reg2", "mux"), ("reg3", "mux"),
		("dec", "mux"), ("dec", "valid"),
		("mux", "out"),
		("reg3", "valid"),
	):
		v[src].EdgeToVertex(v[dst])
	return graph, LayoutDirection.TopToBottom, False


def fsm117():
	"""Random FSM-like graph 117 of search_q2.py (seed 916): 7 states s0..s6, declared in this order."""
	graph, direction = nth(fsm, 916, 117)
	return graph, direction, False


def dag59():
	"""Random DAG-like graph 59 of search_q2.py (seed 917): 7 blocks b0..b6, declared in this order."""
	graph, direction = nth(dag, 917, 59)
	return graph, direction, False


EXAMPLES = {"uart": uart, "docs": docs, "mux": mux, "fsm117": fsm117, "dag59": dag59}


def label(vertex):
	value = vertex.Value
	return value if isinstance(value, str) else value.ID


def edgeLabel(edge):
	value = edge.Value
	return getattr(value, "Condition", None)


def compute(cls, graph, direction, labels):
	return cls(
		direction=direction,
		label=label,
		edgeLabel=edgeLabel if labels else None,
	).Compute(graph)


def boxes(layout, graph):
	return {vertex.ID: (str(layout.GetPlacement(vertex).BoundingBox)) for vertex in graph.IterateVertices()}


rows = []
for exampleName, factory in EXAMPLES.items():
	graph, direction, labels = factory()

	# 'today' must equal the shipped LayeredLayout.
	base =  compute(LayeredLayout, graph, direction, labels)
	CTX["stats"].clear()
	today = compute(VARIANTS["today"], graph, direction, labels)
	assert boxes(base, graph) == boxes(today, graph), f"{exampleName}: prototype 'today' differs from LayeredLayout"

	for variantName, cls in VARIANTS.items():
		CTX["stats"].clear()
		layout = compute(cls, graph, direction, labels)
		crossings = sum(stat[0] for stat in CTX["stats"])
		vertexInv = sum(stat[1] for stat in CTX["stats"])
		edgeInv =   sum(stat[2] for stat in CTX["stats"])
		rows.append((exampleName, variantName, crossings, vertexInv, edgeInv))
		canvas = CanvasBuilder(margin=10).Build(layout)
		(HERE / f"q2-{exampleName}-{variantName}.png").write_bytes(MatplotlibRenderer(canvas).Render(MatplotlibFormat.PNG))

print("| Example | Variant | Crossings | Vertex order inversions (V) | Edge order inversions (E) |")
print("|---|---|---:|---:|---:|")
for row in rows:
	print("| {} | {} | {} | {} | {} |".format(*row))
