"""The accumulator block diagram of pyTooling #911 (as in ../pictures/draw.py), shared by the sketches."""
from pyTooling.Graph                import Graph, Vertex
from pyTooling.Graph.Layout         import LayoutDirection, Port, PortSide
from pyTooling.Graph.Layout.Layered import LayeredLayout

BLOCKS = (
	("add",      ("a", "b"),   ("s",)),
	("reg",      ("d", "clk"), ("q",)),
	("clkgen",   (),           ("clk",)),
	("mul",      ("a", "b"),   ("p",)),
	("saturate", ("v",),       ("y",)),
)
NETS = (
	("x",        None,  "add",      "a"),
	("add",      "s",   "reg",      "d"),
	("clkgen",   "clk", "reg",      "clk"),
	("reg",      "q",   "saturate", "v"),
	("reg",      "q",   "mul",      "a"),
	("coef",     None,  "mul",      "b"),
	("mul",      "p",   "add",      "b"),
	("saturate", "y",   "y",        None),
)


def buildGraph():
	graph =  Graph()
	blocks = {}
	pins =   {}
	for name, inputs, outputs in BLOCKS:
		blocks[name] = Vertex(vertexID=name, graph=graph)
		ports = {pin: Port(PortSide.West, order=order, label=pin) for order, pin in enumerate(inputs)}
		ports.update({pin: Port(PortSide.East, order=order, label=pin) for order, pin in enumerate(outputs)})
		pins[blocks[name]] = ports

	terminals = {name: Vertex(vertexID=name, graph=graph) for name in ("x", "coef", "y")}
	for source, sourcePin, destination, destinationPin in NETS:
		start = blocks.get(source, terminals.get(source))
		end =   blocks.get(destination, terminals.get(destination))
		edge =  start.EdgeToVertex(end)
		edge["pins"] = (sourcePin, destinationPin)

	return graph, blocks, pins, terminals


def layoutB(graph, blocks, pins, **keywords):
	settings = dict(
		direction=LayoutDirection.LeftToRight,
		label=lambda vertex: vertex.ID,
		ports=lambda vertex: pins.get(vertex),
		edgePort=lambda vertex, edge: edge["pins"][0] if vertex is edge.Source else edge["pins"][1],
		mergeEdges=True,
		borderPorts=True
	)
	settings.update(keywords)
	return LayeredLayout(**settings).Compute(graph, blocks.values())


def layoutAll(graph, pins, **keywords):
	"""The whole accumulator, terminals included: no border ports."""
	settings = dict(
		direction=LayoutDirection.LeftToRight,
		label=lambda vertex: vertex.ID,
		ports=lambda vertex: pins.get(vertex),
		edgePort=lambda vertex, edge: edge["pins"][0] if vertex is edge.Source else edge["pins"][1],
		mergeEdges=True
	)
	settings.update(keywords)
	return LayeredLayout(**settings).Compute(graph)
