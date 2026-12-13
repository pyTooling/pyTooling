"""
Renderings for pyTooling #877 round 2: Q2 (a) (a labelled edge among merged parallel edges) and Q4 (a) vs. (b) (side of
an edge's label).

Run from anywhere:  PYTHONPATH=/work/_worktrees/pyTooling-layout-edge-labels python3 render.py
Writes PNGs into png/ beside this script.

Q4 (b) is a prototype: this script loads pyTooling.Graph.Layout.Layered's source, patches a side selection into it and
executes it as module 'LayeredQ4b'. Rule (after ELK's edgeLabels.sideSelection SMART_DOWN): in each rank, a run of label
nodes next to each other in the order is split - its left half puts the labels left of their lines, its right half
right of them; the middle label of an odd run goes right (ELK's default side DOWN), unless it is the first node of its
rank, then left.
"""
import sys
from pathlib import Path
from types   import ModuleType

from PIL import Image, ImageDraw, ImageFont

import pyTooling.Graph.Layout.Layered as Layered
from pyTooling.Graph                         import Graph, Vertex
from pyTooling.Graph.Layout                  import LayoutDirection, Port, PortSide
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer

HERE = Path(__file__).parent
OUT =  HERE / "png"
OUT.mkdir(exist_ok=True)
print("# pyTooling from", Layered.__file__, file=sys.stderr)


def loadQ4b() -> ModuleType:
	source = Path(Layered.__file__).read_text()
	patches = (
		(
			"""		ranks =    self._OrderRanks(ranks, upper, lower, self._sweeps)
		position = [0] * len(rank)
		for nodeRank in ranks:
			for order, node in enumerate(nodeRank):
				position[node] = order
""",
			"""		ranks =    self._OrderRanks(ranks, upper, lower, self._sweeps)
		position = [0] * len(rank)
		for nodeRank in ranks:
			for order, node in enumerate(nodeRank):
				position[node] = order

		# Q4 (b) prototype: side selection of the labels.
		labelSide = {}
		isLabelNode = set(labelNodes.values())
		for nodeRank in ranks:
			run = []
			for node in nodeRank + [-1]:
				if node in isLabelNode:
					run.append(node)
					continue
				for index, member in enumerate(run):
					if 2 * index + 1 < len(run):
						labelSide[member] = -1
					elif 2 * index + 1 == len(run):
						labelSide[member] = -1 if member == nodeRank[0] else 1
					else:
						labelSide[member] = 1
				run = []
"""
		),
		(
			"""			rightExtent[node] = self._edgeLabelSpacing + edgeLabels[chainEdges[number][0]][1]
""",
			"""			if labelSide[node] > 0:
				rightExtent[node] = self._edgeLabelSpacing + edgeLabels[chainEdges[number][0]][1]
			else:
				leftExtent[node] = self._edgeLabelSpacing + edgeLabels[chainEdges[number][0]][1]
"""
		),
		(
			"""			chainLabels[number] = (
				text,
				along[node] + self._edgeLabelSpacing,
				middle - labelAcross / 2,
				along[node] + self._edgeLabelSpacing + labelAlong,
				middle + labelAcross / 2
			)
""",
			"""			if labelSide[node] > 0:
				low = along[node] + self._edgeLabelSpacing
			else:
				low = along[node] - self._edgeLabelSpacing - labelAlong
			chainLabels[number] = (text, low, middle - labelAcross / 2, low + labelAlong, middle + labelAcross / 2)
"""
		),
	)
	for old, new in patches:
		if source.count(old) != 1:
			raise RuntimeError(f"Patch anchor not found:\n{old}")
		source = source.replace(old, new)

	module = ModuleType("pyTooling.Graph.Layout.LayeredQ4b")
	module.__file__ = "<Q4b prototype>"
	sys.modules[module.__name__] = module
	exec(compile(source, module.__file__, "exec"), module.__dict__)
	return module


Q4b = loadQ4b()


def render(layout, name: str) -> Path:
	path = OUT / f"{name}.png"
	MatplotlibRenderer(CanvasBuilder(margin=10).Build(layout), dpi=144).Write(path)
	return path


def caption(path: Path, text: str) -> Image.Image:
	image = Image.open(path).convert("RGB")
	try:
		font = ImageFont.truetype("DejaVuSans.ttf", 22)
	except OSError:
		font = ImageFont.load_default()
	height = 40
	result = Image.new("RGB", (max(image.width, 10 + int(font.getlength(text)) + 10), image.height + height), "white")
	ImageDraw.Draw(result).text((10, 8), text, fill="black", font=font)
	result.paste(image, (0, height))
	return result


def sideBySide(parts: list[tuple[Path, str]], name: str) -> Path:
	images = [caption(path, text) for path, text in parts]
	gap = 30
	width = sum(image.width for image in images) + gap * (len(images) - 1)
	height = max(image.height for image in images)
	result = Image.new("RGB", (width, height), "white")
	x = 0
	draw = ImageDraw.Draw(result)
	for number, image in enumerate(images):
		result.paste(image, (x, 0))
		x += image.width
		if number < len(images) - 1:
			draw.line((x + gap // 2, 0, x + gap // 2, height), fill=(200, 200, 200), width=2)
			x += gap
	path = OUT / f"{name}.png"
	result.save(path)
	for image_path, _ in parts:
		image_path.unlink()
	return path


def value(edge):
	return edge.Value


# ---------------------------------------------------------------------------------------------------------------------
# Q2 (a): parallel edges, one labelled, mergeEdges
# ---------------------------------------------------------------------------------------------------------------------
def parallel() -> Graph:
	graph = Graph()
	a = Vertex(vertexID="A", graph=graph)
	b = Vertex(vertexID="B", graph=graph)
	a.EdgeToVertex(b)
	a.EdgeToVertex(b)
	a.EdgeToVertex(b, edgeValue="retry")
	a.EdgeToVertex(b)
	return graph


def bus() -> Graph:
	"""A register's output 'q' feeds three vertices over one named port; one of the edges is labelled."""
	graph = Graph()
	reg = Vertex(vertexID="reg", graph=graph)
	for name, label in (("adder", None), ("mux", "q[3:0]"), ("cmp", None)):
		reg.EdgeToVertex(Vertex(vertexID=name, graph=graph), edgeValue=label)
	return graph


def busPorts(vertex):
	return {"q": Port(PortSide.South)} if vertex.ID == "reg" else None


def busEdgePort(vertex, edge):
	return "q" if vertex.ID == "reg" else None


def q2() -> list[Path]:
	pictures = []
	for routing in Layered.EdgeRouting:
		parts = []
		for merge in (False, True):
			layout = Layered.LayeredLayout(edgeRouting=routing, mergeEdges=merge, edgeLabel=value).Compute(parallel())
			parts.append((render(layout, f"tmp-{routing.name}-{merge}"), f"mergeEdges={merge}"))
		pictures.append(sideBySide(parts, f"q2-parallel-{routing.name.lower()}"))

	for routing in Layered.EdgeRouting:
		parts = []
		for merge in (False, True):
			layout = Layered.LayeredLayout(
				edgeRouting=routing, mergeEdges=merge, edgeLabel=value, ports=busPorts, edgePort=busEdgePort
			).Compute(bus())
			parts.append((render(layout, f"tmp-{routing.name}-{merge}"), f"mergeEdges={merge}"))
		pictures.append(sideBySide(parts, f"q2-bus-{routing.name.lower()}"))

	return pictures


# ---------------------------------------------------------------------------------------------------------------------
# Q4: (a) labels always right of / below their line vs. (b) side selection prototype
# ---------------------------------------------------------------------------------------------------------------------
def twoLabelled() -> Graph:
	graph = Graph()
	a = Vertex(vertexID="A", graph=graph)
	b = Vertex(vertexID="B", graph=graph)
	a.EdgeToVertex(b, edgeValue="read")
	a.EdgeToVertex(b, edgeValue="write")
	a.EdgeToVertex(b, edgeValue="erase")
	return graph


def fan() -> Graph:
	graph = Graph()
	cpu = Vertex(vertexID="CPU", graph=graph)
	for name, event in (("RAM", "load"), ("ROM", "fetch"), ("UART", "tx"), ("GPIO", "set")):
		cpu.EdgeToVertex(Vertex(vertexID=name, graph=graph), edgeValue=event)
	return graph


def stateMachine() -> Graph:
	"""The example of doc/DataStructures/StateMachine.rst, transitions named by their event."""
	graph = Graph()
	names = ("Idle", "Check", "Prepare", "Read", "Finished", "Write", "Retry", "WriteWait", "ReadWait")
	states = {name: Vertex(vertexID=name, graph=graph) for name in names}
	for source, destination, event in (
		("Idle", "Check", "start"), ("Check", "Prepare", "ok"), ("Prepare", "Write", "write"),
		("Write", "WriteWait", "sent"), ("WriteWait", "Finished", "ack"), ("Check", "Retry", "busy"),
		("Retry", "Check", "again"), ("Retry", "Idle", "abort"), ("Idle", "Prepare", "direct"),
		("Read", "Idle", "error"), ("Prepare", "Read", "read"), ("Read", "ReadWait", "sent"),
		("ReadWait", "Finished", "data"), ("Finished", "Idle", "done")
	):
		states[source].EdgeToVertex(states[destination], edgeValue=event)
	return graph


def q4() -> list[Path]:
	pictures = []
	for graphName, factory, routing, directions in (
		("parallel", twoLabelled, Layered.EdgeRouting.Orthogonal, tuple(LayoutDirection)),
		("fan", fan, Layered.EdgeRouting.Polyline, (LayoutDirection.TopToBottom, LayoutDirection.LeftToRight)),
		("statemachine", stateMachine, Layered.EdgeRouting.Orthogonal, (LayoutDirection.TopToBottom, LayoutDirection.LeftToRight)),
		("statemachine", stateMachine, Layered.EdgeRouting.Polyline, (LayoutDirection.TopToBottom, )),
	):
		for direction in directions:
			parts = []
			for option, module in (("(a) fixed side", Layered), ("(b) side selection", Q4b)):
				layout = module.LayeredLayout(
					direction=direction, edgeRouting=module.EdgeRouting[routing.name], edgeLabel=value
				).Compute(factory())
				box = layout.BoundingBox
				parts.append((
					render(layout, f"tmp-{option[1]}"),
					f"{option}  {box.Width:.0f} x {box.Height:.0f}"
				))
			pictures.append(sideBySide(parts, f"q4-{graphName}-{routing.name.lower()}-{direction.name}"))

	return pictures


if __name__ == "__main__":
	for path in (*q2(), *q4()):
		print(path)
