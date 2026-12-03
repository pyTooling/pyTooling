"""Pictures for pyTooling #814 Q1, Q4, Q5. Run: PYTHONPATH=<tree> python3 render.py <case> <out dir>."""
import sys
from pathlib import Path

from pyTooling.Graph                         import Graph, Vertex
from pyTooling.Graph.Layout                  import LayoutDirection, Port, PortSide
from pyTooling.Graph.Layout.Layered          import LayeredLayout, EdgeRouting
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer

case = sys.argv[1]
OUT =  Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)


def write(name: str, layout) -> None:
	MatplotlibRenderer(CanvasBuilder().Build(layout), dpi=200).Write(OUT / f"{name}.png")
	box = layout.BoundingBox
	print(f"{name}: width={box.Width:g} height={box.Height:g}")


def blockDiagram() -> Graph:
	"""q754 block diagram plus a back edge pins -> cpu (an upper-side head)."""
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


def libraries() -> Graph:
	"""The two-library graph of tests/unit/Graph/Layout/Grouping.py, nested one level deeper (a/core)."""
	graph = Graph()
	names = ("a.top", "a/core.mid", "a/core.pkg", "b.util", "b.pkg", "c")
	v = {name: Vertex(vertexID=name, graph=graph) for name in names}
	for source, destination in (
		("a.top", "a/core.mid"), ("a/core.mid", "a/core.pkg"), ("a.top", "b.util"), ("b.util", "b.pkg"),
		("a/core.mid", "b.pkg"), ("a/core.pkg", "c"), ("b.pkg", "c")
	):
		v[source].EdgeToVertex(v[destination])
	return graph


def library(vertex: Vertex):
	return vertex.ID.split(".")[0] if "." in vertex.ID else None


if case == "q1":
	for name, margin in (("q1-a-margin15", 15), ("q1-b-margin7", 7), ("q1-c-margin10", 10)):
		write(name, LayeredLayout(arrowLength=8, channelMargin=margin).Compute(blockDiagram()))
elif case.startswith("q4"):
	write(case, LayeredLayout(group=library).Compute(libraries()))
elif case.startswith("q5"):
	lengths = (8, 14) if case == "q5-a" else (14, )
	for length in lengths:
		graph = Graph()
		a = Vertex(vertexID="A", graph=graph)
		b = Vertex(vertexID="B", graph=graph)
		c = Vertex(vertexID="C", graph=graph)
		a.EdgeToVertex(a)                       # self-loop
		a.EdgeToVertex(b)
		a.EdgeToVertex(c)
		b.EdgeToVertex(c)
		# B -> C enters C on its east side: a lane beside C's box
		port = lambda vertex, edge: Port(PortSide.East) if vertex is c and edge.Source is b else None
		write(f"{case}-ortho-arrow{length}", LayeredLayout(arrowLength=length, port=port).Compute(graph))
		write(f"{case}-polyline-arrow{length}", LayeredLayout(arrowLength=length, edgeRouting=EdgeRouting.Polyline).Compute(graph))
