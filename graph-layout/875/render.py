"""
Pictures for pyTooling #875 Q1 (doglegs always / setting) and Q2 (split buses or not).

Run from /work/ghdl/sources (the StopWatch sample needs pyGHDL):
  python3 /work/_scratchpad/agents/layout-work/port-crossings/round3/render.py

Code: the worktree /work/_worktrees/pyTooling-layout-port-crossings (claude/graph-layout-doglegs), patched at runtime by
modes.py: "off" = dogleg step switched off (#874 / dev routing, checked identical to 9c054e28), "on" = the branch,
"bus" = Q2 (b) prototype. Marks: red = dogleg (the line joining the two tracks), orange = two unrelated routes (sharing
neither their first nor their last point) on one line or on parallel lines closer than 5 pt (half the edge spacing).
"""
import sys
from io      import BytesIO
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import modes                                                                    # noqa: E402  (puts the worktree first)
from graphs import *                                                            # noqa: E402,F403

from PIL                                     import Image, ImageDraw, ImageFont  # noqa: E402
from pyTooling.Cartesian2D                   import Point2D                     # noqa: E402
from pyTooling.Cartesian2D.Drawing           import LineSegment2D, Stroke, RGBAColor  # noqa: E402
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer          # noqa: E402
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder               # noqa: E402

OUT =    HERE / "png"
MARGIN = 12
EPS =    1e-6
RED =    Stroke(3, RGBAColor(220, 0, 0, 0.85))
ORANGE = Stroke(5, RGBAColor(255, 140, 0, 0.6))
FONT =   "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD =   "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
OUT.mkdir(parents=True, exist_ok=True)


def channels(layout):
	"""Channel intervals across the ranks (between the rank bands), as Corpus.channelTracks finds them."""
	horizontal = layout.Direction.IsHorizontal
	bands = {}
	for placement in layout.Placements:
		box = placement.BoundingBox
		low, high = (box.MinX, box.MaxX) if horizontal else (box.MinY, box.MaxY)
		old = bands.get(placement.Rank, (low, high))
		bands[placement.Rank] = (min(old[0], low), max(old[1], high))
	ordered = sorted(bands.values())
	return [(ordered[n][1], ordered[n + 1][0]) for n in range(len(ordered) - 1)]


def doglegSegments(layout):
	"""Lines across the ranks, which start and end inside one channel, between two lines along the ranks: doglegs."""
	horizontal = layout.Direction.IsHorizontal
	gaps =       channels(layout)
	found =      set()
	for route in layout.Routes:
		p = [(point.X, point.Y) for point in route.Points]
		for n in range(1, len(p) - 2):
			(ax, ay), (bx, by), (cx, cy), (dx, dy) = p[n - 1], p[n], p[n + 1], p[n + 2]
			if horizontal:
				across = abs(by - cy) < EPS and abs(bx - cx) > EPS
				alongBefore = abs(ax - bx) < EPS and abs(ay - by) > EPS
				alongAfter =  abs(cx - dx) < EPS and abs(cy - dy) > EPS
				low, high = sorted((bx, cx))
			else:
				across = abs(bx - cx) < EPS and abs(by - cy) > EPS
				alongBefore = abs(ay - by) < EPS and abs(ax - bx) > EPS
				alongAfter =  abs(cy - dy) < EPS and abs(cx - dx) > EPS
				low, high = sorted((by, cy))
			if across and alongBefore and alongAfter and any(g0 + EPS < low and high < g1 - EPS for g0, g1 in gaps):
				found.add((round(bx, 3), round(by, 3), round(cx, 3), round(cy, 3)))
	return sorted(found)


def foreignOverlaps(layout):
	"""Overlapping pieces of two routes, which share neither their first nor their last point."""
	segments = []
	for route in layout.Routes:
		points = route.Points
		first = (round(points[0].X, 3), round(points[0].Y, 3))
		last =  (round(points[-1].X, 3), round(points[-1].Y, 3))
		for a, b in zip(points, points[1:]):
			segments.append((route, first, last, a.X, a.Y, b.X, b.Y))
	pieces = []
	pairs =  set()
	for i, (r1, f1, l1, x1, y1, x2, y2) in enumerate(segments):
		for r2, f2, l2, x3, y3, x4, y4 in segments[i + 1:]:
			if r1 is r2 or f1 == f2 or l1 == l2:
				continue
			if abs(x1 - x2) < EPS and abs(x3 - x4) < EPS and abs(x1 - x3) < EPS:
				low = max(min(y1, y2), min(y3, y4))
				high = min(max(y1, y2), max(y3, y4))
				if high - low > EPS:
					pieces.append((x1, low, x1, high))
					pairs.add((id(r1), id(r2)))
			elif abs(y1 - y2) < EPS and abs(y3 - y4) < EPS and abs(y1 - y3) < EPS:
				low = max(min(x1, x2), min(x3, x4))
				high = min(max(x1, x2), max(x3, x4))
				if high - low > EPS:
					pieces.append((low, y1, high, y1))
					pairs.add((id(r1), id(r2)))
	return pieces, len(pairs)


def closeLines(layout, near=5.0):
	"""Parallel lines of two unrelated routes, closer than 'near' (half the edge spacing) but not on one line."""
	segments = []
	for route in layout.Routes:
		points = route.Points
		first = (round(points[0].X, 3), round(points[0].Y, 3))
		last =  (round(points[-1].X, 3), round(points[-1].Y, 3))
		for a, b in zip(points, points[1:]):
			segments.append((route, first, last, a.X, a.Y, b.X, b.Y))
	pieces = []
	for i, (r1, f1, l1, x1, y1, x2, y2) in enumerate(segments):
		for r2, f2, l2, x3, y3, x4, y4 in segments[i + 1:]:
			if r1 is r2 or f1 == f2 or l1 == l2:
				continue
			if abs(x1 - x2) < EPS and abs(x3 - x4) < EPS and EPS < abs(x1 - x3) < near:
				low = max(min(y1, y2), min(y3, y4))
				high = min(max(y1, y2), max(y3, y4))
				if high - low > EPS:
					pieces.append(((x1 + x3) / 2, low, (x1 + x3) / 2, high))
			elif abs(y1 - y2) < EPS and abs(y3 - y4) < EPS and EPS < abs(y1 - y3) < near:
				low = max(min(x1, x2), min(x3, x4))
				high = min(max(x1, x2), max(x3, x4))
				if high - low > EPS:
					pieces.append((low, (y1 + y3) / 2, high, (y1 + y3) / 2))
	return pieces


def compute(mode, graph, **kwargs):
	modes.setMode(mode)
	modes.resetStats()
	layout = LayeredLayout(**kwargs).Compute(graph)
	stats =  dict(modes.STATS)
	data =   metrics(layout)
	data.update(stats)
	data["doglegLines"] =      doglegSegments(layout)
	data["foreign"], data["foreignPairs"] = foreignOverlaps(layout)
	data["close"] = closeLines(layout)
	assert len(data["doglegLines"]) == data["doglegs"], (len(data["doglegLines"]), data["doglegs"])
	return layout, data


def draw(layout, data, dpi):
	"""Render a layout with its marks; returns the image and the transform layout coordinates -> pixels."""
	canvas = CanvasBuilder(margin=MARGIN).Build(layout)
	box =    layout.BoundingBox
	dx =     MARGIN - box.MinX
	dy =     MARGIN - box.MinY
	for x1, y1, x2, y2 in (*data["foreign"], *data["close"]):
		LineSegment2D(Point2D(x1 + dx, y1 + dy), Point2D(x2 + dx, y2 + dy), stroke=ORANGE, parent=canvas)
	for x1, y1, x2, y2 in data["doglegLines"]:
		LineSegment2D(Point2D(x1 + dx, y1 + dy), Point2D(x2 + dx, y2 + dy), stroke=RED, parent=canvas)
	image = Image.open(BytesIO(MatplotlibRenderer(canvas, dpi=dpi).Render())).convert("RGB")
	scaleX = image.width / (box.Width + 2 * MARGIN)
	scaleY = image.height / (box.Height + 2 * MARGIN)
	return image, (lambda x, y: ((x + dx) * scaleX, (y + dy) * scaleY))


def caption(title, data, extra=""):
	text = (
		f"{data['size']} pt, crossings {data['crossings']}, bends {data['bends']}, overlapping pairs {data['overlaps']}"
		f" (unrelated routes: {data['foreignPairs']}), doglegs {data['doglegs']}"
	)
	if data["busDoglegs"]:
		text += f" (on buses: {data['busDoglegs']})"
	text += f", unresolved channel pairs {data['unresolved']}"
	text += f", parallel lines of unrelated routes closer than 5 pt {len(data['close'])}"
	return title, text + extra


def compose(name, panels, heading):
	"""Panels (image, title, text) side by side, captions above, heading on top; written to png/<name>.png."""
	width =    sum(image.width for image, _, _ in panels) + 40 * (len(panels) + 1)
	size =     max(14, min(28, width // 110))
	font =     ImageFont.truetype(FONT, size)
	bold =     ImageFont.truetype(BOLD, size + 2)
	header =   3 * (size + 10) + 10
	lines =    []
	for image, title, text in panels:
		words, line, wrapped = text.split(" "), "", []
		for word in words:
			trial = f"{line} {word}".strip()
			if font.getlength(trial) > max(image.width, 300):
				wrapped.append(line)
				line = word
			else:
				line = trial
		wrapped.append(line)
		lines.append(wrapped)
	captionHeight = (size + 8) * (1 + max(len(w) for w in lines)) + 20
	height = header + captionHeight + max(image.height for image, _, _ in panels) + 30
	sheet =  Image.new("RGB", (width, height), "white")
	pen =    ImageDraw.Draw(sheet)
	pen.text((40, 12), heading, fill="black", font=bold)
	x = 40
	for (image, title, _), wrapped in zip(panels, lines):
		y = header
		pen.text((x, y), title, fill="black", font=bold)
		for line in wrapped:
			y += size + 8
			pen.text((x, y), line, fill=(40, 40, 40), font=font)
		sheet.paste(image, (x, header + captionHeight))
		pen.rectangle((x - 1, header + captionHeight - 1, x + image.width, header + captionHeight + image.height), outline=(200, 200, 200))
		x += image.width + 40
	sheet.save(OUT / f"{name}.png", optimize=True)
	print(f"written {name}.png {sheet.width} x {sheet.height}")


def pair(name, heading, graph, modeA, titleA, modeB, titleB, dpi=144, **kwargs):
	layoutA, dataA = compute(modeA, graph, **kwargs)
	layoutB, dataB = compute(modeB, graph, **kwargs)
	imageA, mapA = draw(layoutA, dataA, dpi)
	imageB, mapB = draw(layoutB, dataB, dpi)
	compose(name, [(imageA, *caption(titleA, dataA)), (imageB, *caption(titleB, dataB))], heading)
	summary = {k: v for k, v in dataA.items() if k not in ("doglegLines", "foreign", "close")} | {"close": len(dataA["close"])}
	summaryB = {k: v for k, v in dataB.items() if k not in ("doglegLines", "foreign", "close")} | {"close": len(dataB["close"])}
	print(f"  {titleA}: {summary}\n  {titleB}: {summaryB}")
	return (imageA, mapA, dataA), (imageB, mapB, dataB)


def crops(name, heading, sideA, titleA, sideB, titleB, radius=160):
	"""Zoom: per dogleg of side B the same region in A and B; A's window follows the nearest vertex (channels may grow)."""
	imageA, mapA, dataA, layoutA = sideA
	imageB, mapB, dataB, layoutB = sideB
	centersA = {p.Vertex.ID: p.BoundingBox for p in layoutA.Placements}
	panels =   []
	for number, mark in enumerate(groups(sorted(dataB["doglegLines"], key=lambda s: (s[1], s[0]))), start=1):
		bx = (mark[0] + mark[2]) / 2
		by = (mark[1] + mark[3]) / 2
		vertex = min(layoutB.Placements, key=lambda p: abs(p.BoundingBox.MinX - bx) + abs(p.BoundingBox.MinY - by))
		other =  centersA[vertex.Vertex.ID]
		shiftX = other.MinX - vertex.BoundingBox.MinX
		shiftY = other.MinY - vertex.BoundingBox.MinY
		ax =     bx + shiftX
		ay =     by + shiftY
		marks =  [((m[0] + m[2]) / 2, (m[1] + m[3]) / 2) for m in (*dataA["foreign"], *dataA["close"])]
		if marks:
			mx, my = min(marks, key=lambda m: abs(m[0] - ax) + abs(m[1] - ay))
			if abs(mx - ax) + abs(my - ay) < 1.5 * radius:
				ax = (ax + mx) / 2
				ay = (ay + my) / 2
				bx = ax - shiftX
				by = ay - shiftY
		for image, mapping, (cx, cy), title in ((imageA, mapA, (ax, ay), titleA), (imageB, mapB, (bx, by), titleB)):
			x, y = mapping(cx, cy)
			r = mapping(radius, 0)[0] - mapping(0, 0)[0]
			window = Image.new("RGB", (int(2 * r), int(2 * r)), "white")
			window.paste(image.crop((max(0, int(x - r)), max(0, int(y - r)), int(x + r), int(y + r))), (max(0, int(r - x)), max(0, int(r - y))))
			panels.append((window, f"{title}, place {number}", f"zoom: {2 * radius} x {2 * radius} pt around the dogleg and the conflict it resolves"))
	compose(name, panels, heading)


def groups(marks, distance=60):
	"""First mark of each cluster of marks closer than 'distance'."""
	result = []
	for mark in marks:
		if all(abs(mark[0] - other[0]) + abs(mark[1] - other[1]) > distance for other in result):
			result.append(mark)
	return result


if __name__ == "__main__":
	LR = LayoutDirection.LeftToRight
	OFF, ON = "without doglegs (#874 / dev)", "with doglegs (#875)"
	small = randomGraph(6, 3, 0, 221)
	pair("q1-small", "Q1: a single dogleg - random graph, 6 vertices, 7 edges (TopToBottom)", small, "off", OFF, "on", ON, dpi=288)
	pair("q1-k33", "Q1: K3,3 (TopToBottom)", bipartite(3, 3), "off", OFF, "on", ON, dpi=216)
	pair("q1-k55", "Q1: K5,5 (TopToBottom)", bipartite(5, 5), "off", OFF, "on", ON, dpi=144)
	graph, ports, edgePort = blockDiagram(40, 40, 6, 5, 6)
	sides = pair(
		"q1-bd40s5", "Q1: block diagram, 40 blocks, 6 named pins per side, seed 5 (LeftToRight)", graph, "off", OFF, "on", ON,
		dpi=108, direction=LR, ports=ports, edgePort=edgePort
	)
	big = [compute(mode, graph, direction=LR, ports=ports, edgePort=edgePort) for mode in ("off", "on")]
	full = [(*draw(layout, data, 288), data, layout) for layout, data in big]
	crops("q1-bd40s5-zoom", "Q1: block diagram 40/5, zoom on the two doglegs", full[0], OFF, full[1], ON, radius=90)
	pair(
		"q1-stopwatch", "Q1: StopWatch dependency graph (#754), LeftToRight", stopwatch(), "off", OFF, "on", ON, dpi=72,
		direction=LR, label=lambda vertex: vertex.ID
	)
	NOW, SPLIT = "mergeEdges=True, as now (Q2 a)", "mergeEdges=True, buses split (Q2 b prototype)"
	pair("q2-k55-merged", "Q2: K5,5 with mergeEdges=True", bipartite(5, 5), "on", NOW, "bus", SPLIT, dpi=288, mergeEdges=True)
	pair("q2-k33-merged", "Q2: K3,3 with mergeEdges=True", bipartite(3, 3), "on", NOW, "bus", SPLIT, dpi=288, mergeEdges=True)
	sides = pair(
		"q2-random300-merged", "Q2: random graph, 300 vertices, mergeEdges=True", randomGraph(300, 300, 10), "on", NOW, "bus",
		SPLIT, dpi=54, mergeEdges=True
	)
	big = [compute(mode, randomGraph(300, 300, 10), mergeEdges=True) for mode in ("on", "bus")]
	full = [(*draw(layout, data, 216), data, layout) for layout, data in big]
	crops("q2-random300-merged-zoom", "Q2: random graph 300, mergeEdges=True - zoom on the two bus pairs", full[0], NOW, full[1], SPLIT, radius=200)
