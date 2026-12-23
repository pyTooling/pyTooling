"""Render the corner forms with the matplotlib renderer (scratch, PR #917 pictures)."""
import sys
from pathlib import Path

sys.path.insert(0, "/work/_worktrees/pyTooling-rounded-shapes")

from pyTooling.Cartesian2D                   import Point2D, Offset2D, ArcCorner, BezierCorner, ChamferCorner
from pyTooling.Cartesian2D.Groups            import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing           import Stroke, Fill, RGBAColor, LineStyle, Font, Text, TextAlignment, \
                                                    CorneredPolygon, Polyline, Path as DrawablePath
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer
from pyTooling.Graph                         import Graph
from pyTooling.Graph                         import Vertex
from pyTooling.Graph.Layout.Layered          import LayeredLayout
from pyTooling.Graph.Layout.Drawing          import CanvasBuilder

import pyTooling.Cartesian2D as module
assert module.__file__.startswith("/work/_worktrees/pyTooling-rounded-shapes"), module.__file__

out =    Path(__file__).parent
ink =    RGBAColor(0, 0, 0)
stroke = Stroke(1, ink)
fill =   Fill(RGBAColor(70, 130, 180, 0.3))
accent = Stroke(2, RGBAColor(230, 120, 30))
font =   Font("DejaVu Sans", 9)


def caption(text: str, x: float, y: float, parent) -> None:
	Text(Point2D(x, y), text, font=font, alignment=TextAlignment.Center, fill=Fill(ink), parent=parent)


# 1. each form on a rectangle
canvas = Canvas2D(YAxisDirection.Up)
box =    (Point2D(0, 0), Point2D(80, 0), Point2D(80, 50), Point2D(0, 50))
for column, (name, corner) in enumerate((
	("ArcCorner(15)",     ArcCorner(15)),
	("BezierCorner(15)",  BezierCorner(15)),
	("BezierCorner()",    BezierCorner()),
	("ChamferCorner(15)", ChamferCorner(15))
)):
	group = Group2D(Offset2D(column * 110, 0), parent=canvas)
	Polyline(box, closed=True, stroke=Stroke(0.5, ink, LineStyle.Dashed), parent=group)
	CorneredPolygon(box, dict.fromkeys(range(4), corner), stroke=stroke, fill=fill, parent=group)
	caption(name, 40, -14, group)
MatplotlibRenderer(canvas, margin=6).Write(out / "corner-forms.png")

# 2. mixed corners on one rectangle, and a triangle
canvas = Canvas2D(YAxisDirection.Up)
box =    (Point2D(0, 0), Point2D(120, 0), Point2D(120, 70), Point2D(0, 70))
Polyline(box, closed=True, stroke=Stroke(0.5, ink, LineStyle.Dashed), parent=canvas)
CorneredPolygon(
	box, {0: ArcCorner(20), 1: BezierCorner(), 2: ChamferCorner(20)}, stroke=stroke, fill=fill, parent=canvas
)
caption("{0: ArcCorner(20), 1: BezierCorner(), 2: ChamferCorner(20)}", 60, -14, canvas)
triangle = (Point2D(300, 0), Point2D(400, 0), Point2D(350, 70))
Polyline(triangle, closed=True, stroke=Stroke(0.5, ink, LineStyle.Dashed), parent=canvas)
CorneredPolygon(
	triangle, {0: ArcCorner(12), 1: ChamferCorner(12), 2: BezierCorner()}, stroke=stroke, fill=fill, parent=canvas
)
caption("{0: ArcCorner(12), 1: ChamferCorner(12), 2: BezierCorner()}", 350, -28, canvas)
MatplotlibRenderer(canvas, margin=6).Write(out / "mixed-corners.png")

# 3. a polyline cut by each form, and mixed
canvas = Canvas2D(YAxisDirection.Up)
route =  Polyline((Point2D(0, 0), Point2D(60, 0), Point2D(60, 50), Point2D(120, 50), Point2D(120, 0)))
for column, (name, corners) in enumerate((
	("ArcCorner(15)",     dict.fromkeys((1, 2, 3), ArcCorner(15))),
	("BezierCorner()",    dict.fromkeys((1, 2, 3), BezierCorner())),
	("ChamferCorner(15)", dict.fromkeys((1, 2, 3), ChamferCorner(15))),
	("mixed",             {1: ArcCorner(15), 2: BezierCorner(), 3: ChamferCorner(15)})
)):
	group = Group2D(Offset2D(column * 150, 0), parent=canvas)
	Polyline(route.Points, stroke=Stroke(1, ink, LineStyle.Dashed), parent=group)
	DrawablePath(route.CutCorners(corners).Segments, stroke=accent, parent=group)
	caption(name, 60, -14, group)
MatplotlibRenderer(canvas, margin=6).Write(out / "polyline-corners.png")

# 4. a layout with vertexCorner and each edgeCorner
graph =  Graph()
states = {name: Vertex(vertexID=name, value=name, graph=graph) for name in ("Idle", "Start", "Data", "Parity", "Stop")}
for source, destination in (
	("Idle", "Start"), ("Start", "Data"), ("Data", "Parity"), ("Data", "Stop"), ("Parity", "Stop"), ("Start", "Stop"),
	("Stop", "Idle")
):
	states[source].EdgeToVertex(states[destination])

layout = LayeredLayout(label=lambda vertex: vertex.Value).Compute(graph)
for name, edgeCorner in (
	("none",           None),
	("arc",            ArcCorner(8)),
	("bezier-smooth",  BezierCorner()),
	("chamfer",        ChamferCorner(6))
):
	canvas = CanvasBuilder(
		vertexFill=Fill(RGBAColor(70, 130, 180, 0.3)),
		vertexCorner=ArcCorner(6),
		edgeCorner=edgeCorner
	).Build(layout)
	MatplotlibRenderer(canvas, margin=4).Write(out / f"layout-edges-{name}.png")

print("\n".join(str(path) for path in sorted(out.glob("*.png"))))
