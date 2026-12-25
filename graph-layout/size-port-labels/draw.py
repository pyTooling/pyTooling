"""Render the pictures of pyTooling #911: pin labels, a pseudo-state sized by 'size', a label longer than its size."""
from pathlib  import Path
from typing   import Hashable

import pyTooling.Graph.Layout
print(pyTooling.Graph.Layout.__file__)

from pyTooling.Cartesian2D                   import Point2D, Size2D, ArcCorner
from pyTooling.Cartesian2D.Drawing           import Fill, RGBAColor, Square
from pyTooling.Graph                         import Graph, Vertex
from pyTooling.Graph.Layout                  import LayoutDirection, Port, PortSide, VertexPlacement
from pyTooling.Graph.Layout.Layered          import LayeredLayout
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer, MatplotlibFormat

OUT = Path(__file__).parent


class PinBuilder(CanvasBuilder):
	def _PortMarker(self, placement: VertexPlacement, portID: Hashable, side: PortSide):
		if placement.Ports is None or portID not in placement.Ports:
			return None

		return Square(Point2D(-2, -2), Point2D(2, -2), Point2D(2, 2), Point2D(-2, 2), fill=Fill(RGBAColor(0, 0, 0)))


def write(name: str, layout, builder: CanvasBuilder) -> None:
	(OUT / f"{name}.png").write_bytes(MatplotlibRenderer(builder.Build(layout)).Render(MatplotlibFormat.PNG))
	print(f"{name}.png", layout.BoundingBox)


# 1. Accumulator: blocks with pin labels; x, coef and y are left out and drawn as border ports.
graph =  Graph()
blocks = {}
pins =   {}
for name, inputs, outputs in (
	("add",      ("a", "b"),   ("s",)),
	("reg",      ("d", "clk"), ("q",)),
	("clkgen",   (),           ("clk",)),
	("mul",      ("a", "b"),   ("p",)),
	("saturate", ("v",),       ("y",)),
):
	blocks[name] = Vertex(vertexID=name, graph=graph)
	ports = {pin: Port(PortSide.West, order=order, label=pin) for order, pin in enumerate(inputs)}
	ports.update({pin: Port(PortSide.East, order=order, label=pin) for order, pin in enumerate(outputs)})
	pins[blocks[name]] = ports

terminals = {name: Vertex(vertexID=name, graph=graph) for name in ("x", "coef", "y")}
for source, sourcePin, destination, destinationPin in (
	("x",        None,  "add",      "a"),
	("add",      "s",   "reg",      "d"),
	("clkgen",   "clk", "reg",      "clk"),
	("reg",      "q",   "saturate", "v"),
	("reg",      "q",   "mul",      "a"),
	("coef",     None,  "mul",      "b"),
	("mul",      "p",   "add",      "b"),
	("saturate", "y",   "y",        None),
):
	start = blocks.get(source, terminals.get(source))
	end =   blocks.get(destination, terminals.get(destination))
	edge =  start.EdgeToVertex(end)
	edge["pins"] = (sourcePin, destinationPin)

layout = LayeredLayout(
	direction=LayoutDirection.LeftToRight,
	label=lambda vertex: vertex.ID,
	ports=lambda vertex: pins.get(vertex),
	edgePort=lambda vertex, edge: edge["pins"][0] if vertex is edge.Source else edge["pins"][1],
	mergeEdges=True,
	borderPorts=True
).Compute(graph, blocks.values())
write("accumulator-pin-labels", layout, PinBuilder(vertexCorner=ArcCorner(4)))


# 2. UART receiver FSM: the initial pseudo-state is a 12 x 12 box (size), drawn as a filled circle.
class StateBuilder(CanvasBuilder):
	def _VertexFill(self, placement: VertexPlacement):
		if placement.Vertex.ID == "initial":
			return Fill(RGBAColor(0, 0, 0))

		return super()._VertexFill(placement)


graph =  Graph()
states = {name: Vertex(vertexID=name, graph=graph) for name in ("initial", "Idle", "Start", "Data", "Parity", "Stop")}
for source, destination, event in (
	("initial", "Idle",   None),
	("Idle",    "Start",  "rx = '0'"),
	("Start",   "Data",   "tick"),
	("Data",    "Data",   "bit < 7"),
	("Data",    "Parity", "bit = 7"),
	("Parity",  "Stop",   "tick"),
	("Stop",    "Idle",   "rx = '1'"),
):
	states[source].EdgeToVertex(states[destination], edgeValue=event)

graph.EntryPoints = [states["initial"]]
layout = LayeredLayout(
	label=lambda vertex: "" if vertex.ID == "initial" else vertex.ID,
	size=lambda vertex: Size2D(12, 12) if vertex.ID == "initial" else None,
	edgeLabel=lambda edge: edge.Value
).Compute(graph)
write("fsm-pseudo-state-size", layout, StateBuilder(vertexCorner=ArcCorner(6), edgeCorner=ArcCorner(8)))


# 3. States of one minimum size (80 x 30); a longer label grows its box.
graph =  Graph()
states = {name: Vertex(vertexID=name, graph=graph) for name in ("Idle", "Request", "WaitForAcknowledge", "Done")}
for source, destination in (("Idle", "Request"), ("Request", "WaitForAcknowledge"), ("WaitForAcknowledge", "Done"),
                            ("Request", "Done"), ("Done", "Idle")):
	states[source].EdgeToVertex(states[destination])

layout = LayeredLayout(label=lambda vertex: vertex.ID, size=lambda vertex: Size2D(80, 30)).Compute(graph)
for placement in layout.Placements:
	box = placement.BoundingBox
	print(f"  {placement.Label:20} {box.Width:6.1f} x {box.Height:5.1f}")
write("minimum-size-longer-label", layout, CanvasBuilder(vertexCorner=ArcCorner(6)))
