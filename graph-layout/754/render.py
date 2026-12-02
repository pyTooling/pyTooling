"""Pictures for pyTooling #754, Q1 (port APIs) and Q3 (channel height). Run with PYTHONPATH=<top of the layout stack>."""
from pathlib import Path

from pyTooling.Graph                         import Graph, Vertex
from pyTooling.Graph.Layout                  import LayoutDirection, Port, PortSide
from pyTooling.Graph.Layout.Layered          import LayeredLayout
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer, MatplotlibFormat

OUT = Path(__file__).parent / "png"
OUT.mkdir(exist_ok=True)


def blockDiagram() -> tuple[Graph, list]:
	graph = Graph()
	vertices = {name: Vertex(vertexID=name, graph=graph) for name in ("clk", "cpu", "ram", "uart", "gpio", "pins")}
	data =  [vertices["cpu"].EdgeToVertex(vertices[name]) for name in ("ram", "uart", "gpio")]
	data += [vertices[name].EdgeToVertex(vertices["pins"]) for name in ("uart", "gpio")]
	clock = [vertices["clk"].EdgeToVertex(vertices[name]) for name in ("cpu", "ram", "uart", "gpio")]
	return graph, clock


def render(name: str, graph: Graph, **kwargs) -> tuple[float, float]:
	layout = LayeredLayout(direction=LayoutDirection.TopToBottom, **kwargs).Compute(graph)
	canvas = CanvasBuilder().Build(layout)
	MatplotlibRenderer(canvas, dpi=144).Write(OUT / f"{name}.png")
	box = layout.BoundingBox
	return box.Width, box.Height


# Q1 (free): the layout chooses every port
graph, clock = blockDiagram()
print("q1-free", render("q1-free", graph))

# Q1 (a): one function per edge end - the clock enters every block on its west side
graph, clock = blockDiagram()
clockEdges = set(clock)
def portA(vertex, edge):
	if edge in clockEdges:
		return Port(PortSide.West) if edge.Destination is vertex else Port(PortSide.East)
	return None
print("q1-a", render("q1-a", graph, port=portA))

# Q1 (b): a layout-wide constraint, emulated: every port in edge order (FixedOrder), sides from the direction
graph, clock = blockDiagram()
def portB(vertex, edge):
	if edge.Source is vertex:
		return Port(PortSide.South, order=list(vertex.IterateOutboundEdges()).index(edge))
	return Port(PortSide.North, order=list(vertex.IterateInboundEdges()).index(edge))
print("q1-b", render("q1-b", graph, port=portB))

# Q1 (c): per-vertex ports, emulated: the CPU has one data port for its three data edges (a bus), the clock a west port
graph, clock = blockDiagram()
clockEdges = set(clock)
def portC(vertex, edge):
	if edge in clockEdges:
		return Port(PortSide.West) if edge.Destination is vertex else Port(PortSide.East, order=0)
	if vertex.ID == "cpu":
		return Port(PortSide.South, order=0)
	return None
print("q1-c", render("q1-c", graph, port=portC, mergeEdges=True))

# Q3: the channel height - rankSpacing as minimum (today) vs. channels shrinking to their tracks
for name, spacing in (("q3-min30", 30), ("q3-shrink", 1)):
	graph, clock = blockDiagram()
	print(name, render(name, graph, rankSpacing=spacing, channelMargin=8))
