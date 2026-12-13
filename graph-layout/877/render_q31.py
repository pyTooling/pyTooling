"""
Renderings for pyTooling #877 Q3.1: the three options side by side, each panel captioned with width x height, bends and
run time (best of 21).

  (a) as built: once an edge has a label, every edge spans two ranks; polyline gaps and orthogonal channels without
      track are half of rankSpacing.
  (b) every edge spans two ranks, polyline gaps half of rankSpacing, but every orthogonal channel at least 2 x
      channelMargin (prototype: source patch).
  (c) Q3 (a): only labelled edges span two ranks, full rankSpacing (prototype: source patch).

Run:  PYTHONPATH=/work/_worktrees/pyTooling-layout-edge-labels python3 render_q31.py
"""
import sys
from pathlib import Path
from random  import Random
from time    import perf_counter
from types   import ModuleType

import pyTooling.Graph.Layout.Layered as Layered
from pyTooling.Graph                         import Graph, Vertex
from pyTooling.Graph.Layout                  import LayoutDirection
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).parent / "png"
OUT.mkdir(exist_ok=True)

print("# pyTooling from", Layered.__file__, file=sys.stderr)

CHANNELS = (
	"""				if trackCount > 0 or len(edgeLabels) == 0:
					gaps[channel] = 2 * self._channelMargin + max(trackCount - 1, 0) * self._edgeSpacing
""",
	"""				gaps[channel] = 2 * self._channelMargin + max(trackCount - 1, 0) * self._edgeSpacing
"""
)
GAPS = (
	"""		gaps =       [self._rankSpacing if len(edgeLabels) == 0 else self._rankSpacing / 2] * (rankCount - 1)
""",
	"""		gaps =       [self._rankSpacing] * (rankCount - 1)
"""
)
LABELLED_ONLY = (
	"""			for top, bottom in oriented:
				rankPairs.append((top, nodeCount))
""",
	"""			for number, (top, bottom) in enumerate(oriented):
				if pairEdges[number] not in edgeLabels:
					rankPairs.append((top, bottom))
					continue
				rankPairs.append((top, nodeCount))
"""
)


def load(name: str, patches) -> ModuleType:
	source = Path(Layered.__file__).read_text()
	for old, new in patches:
		if source.count(old) != 1:
			raise RuntimeError(f"Patch anchor not found:\n{old}")
		source = source.replace(old, new)

	module = ModuleType(f"pyTooling.Graph.Layout.{name}")
	module.__file__ = f"<{name}>"
	sys.modules[module.__name__] = module
	exec(compile(source, module.__file__, "exec"), module.__dict__)
	return module


OPTIONS = (
	("(a) as built", Layered),
	("(b) channels at full height", load("LayeredQ31b", (CHANNELS, ))),
	("(c) Q3 (a)", load("LayeredQ31c", (CHANNELS, GAPS, LABELLED_ONLY))),
)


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


def bends(layout) -> int:
	count = 0
	for route in layout.Routes:
		points = route.Points
		for a, b, c in zip(points, points[1:], points[2:]):
			if abs((b.X - a.X) * (c.Y - b.Y) - (b.Y - a.Y) * (c.X - b.X)) > 1e-6:
				count += 1
	return count


def value(edge):
	return edge.Value


def chain() -> Graph:
	graph =    Graph()
	vertices = [Vertex(vertexID=f"s{number}", graph=graph) for number in range(12)]
	for number, (source, destination) in enumerate(zip(vertices, vertices[1:])):
		source.EdgeToVertex(destination, edgeValue="next" if number == 5 else None)
	return graph


def stateMachine() -> Graph:
	"""StateMachine.rst's example; only three transitions labelled."""
	graph = Graph()
	names = ("Idle", "Check", "Prepare", "Read", "Finished", "Write", "Retry", "WriteWait", "ReadWait")
	states = {name: Vertex(vertexID=name, graph=graph) for name in names}
	for source, destination, event in (
		("Idle", "Check", "start"), ("Check", "Prepare", None), ("Prepare", "Write", None),
		("Write", "WriteWait", None), ("WriteWait", "Finished", None), ("Check", "Retry", "busy"),
		("Retry", "Check", None), ("Retry", "Idle", None), ("Idle", "Prepare", None),
		("Read", "Idle", "error"), ("Prepare", "Read", None), ("Read", "ReadWait", None),
		("ReadWait", "Finished", None), ("Finished", "Idle", None)
	):
		states[source].EdgeToVertex(states[destination], edgeValue=event)
	return graph


def randomGraph() -> Graph:
	random =   Random(877)
	graph =    Graph()
	vertices = [Vertex(vertexID=f"v{number}", graph=graph) for number in range(16)]
	for number in range(1, 16):
		vertices[random.randrange(max(0, number - 5), number)].EdgeToVertex(
			vertices[number], edgeValue="init" if number == 1 else None
		)
	for _ in range(8):
		source = random.randrange(16)
		destination = random.randrange(16)
		if source < destination:
			vertices[source].EdgeToVertex(vertices[destination])
	return graph


def render(module, routing, factory, direction) -> tuple[Path, str]:
	graph =  factory()
	times =  []
	for _ in range(21):
		start =  perf_counter()
		layout = module.LayeredLayout(
			direction=direction, edgeRouting=module.EdgeRouting[routing], edgeLabel=value
		).Compute(graph)
		times.append(perf_counter() - start)
	box =  layout.BoundingBox
	path = OUT / f"tmp-{id(module)}.png"
	MatplotlibRenderer(CanvasBuilder(margin=10).Build(layout), dpi=144).Write(path)
	return path, f"{box.Width:.0f} x {box.Height:.0f}, {bends(layout)} bends, {min(times) * 1000:.1f} ms"


def main() -> None:
	for name, factory, routing, direction in (
		("chain12", chain, "Orthogonal", LayoutDirection.TopToBottom),
		("chain12", chain, "Polyline", LayoutDirection.TopToBottom),
		("statemachine", stateMachine, "Orthogonal", LayoutDirection.TopToBottom),
		("statemachine", stateMachine, "Polyline", LayoutDirection.TopToBottom),
		("random16", randomGraph, "Orthogonal", LayoutDirection.TopToBottom),
	):
		parts = []
		for option, module in OPTIONS:
			path, numbers = render(module, routing, factory, direction)
			parts.append((path, f"{option}: {numbers}"))
			print(f"{name} {routing} {option}: {numbers}")
		print(sideBySide(parts, f"q31-{name}-{routing.lower()}"))


if __name__ == "__main__":
	main()
