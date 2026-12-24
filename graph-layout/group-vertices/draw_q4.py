"""#925 Q4: draw the three variants of an edge between a group's vertex and a member on the header's side, with
Cartesian2D primitives at the layout's coordinates (geometry.py). (a) today, (b) a UML name compartment, (c) the end
point kept clear of the label."""
import sys
from pathlib import Path
from pyTooling.Cartesian2D import Point2D, Size2D, ArcCorner
from pyTooling.Cartesian2D.Groups import Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing import (Stroke, Fill, RGBAColor, LineStyle, Font, Text, TextAlignment, VerticalAnchor,
                                           Polygon, Polyline, CorneredPolygon, LineSegment2D)
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer, MatplotlibFormat

out = Path(sys.argv[1])
ink =    Fill(RGBAColor(0, 0, 0))
solid =  Stroke(1, RGBAColor(0, 0, 0))
dashed = Stroke(1, RGBAColor(0, 0, 0), LineStyle.Dashed)
red =    Stroke(1.5, RGBAColor(200, 40, 40))
font =   Font("DejaVu Sans Mono", 10)
M =      10  # margin

def P(x, y):
	return Point2D(x + M, y + M)

def box(canvas, x0, y0, x1, y1, label, stroke=solid, corner=ArcCorner(4)):
	CorneredPolygon((P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)), {None: corner}, stroke=stroke, parent=canvas)
	if label is not None:
		Text(P((x0 + x1) / 2, (y0 + y1) / 2), label, font=font, fill=ink, alignment=TextAlignment.Center, anchor=VerticalAnchor.Middle, parent=canvas)

def edge(canvas, points, label=None, labelAt=None, stroke=solid):
	Polyline([P(x, y) for x, y in points[:-1]] + [P(*points[-1])], stroke=stroke, parent=canvas)
	(x0, y0), (x1, y1) = points[-2], points[-1]
	dx = (x1 > x0) - (x1 < x0)
	dy = (y1 > y0) - (y1 < y0)
	tip = (x1, y1)
	back = (x1 - 6 * dx, y1 - 6 * dy)
	side = (3 * dy, 3 * dx)
	Polygon((P(*tip), P(back[0] + side[0], back[1] + side[1]), P(back[0] - side[0], back[1] - side[1])), stroke=stroke, fill=Fill(stroke.Color), parent=canvas)
	if label is not None:
		Text(P(*labelAt), label, font=font, fill=ink, anchor=VerticalAnchor.Top, parent=canvas)

def caption(canvas, text):
	Text(P(50, 268), text, font=font, fill=ink, alignment=TextAlignment.Center, anchor=VerticalAnchor.Top, parent=canvas)

def common(canvas, frameTop=72):
	box(canvas, 25, 0, 57, 18, "Idle")
	box(canvas, 10, 140, 24, 158, "A")
	box(canvas, 10, 180, 24, 198, "B")
	edge(canvas, [(35.7, 18), (35.7, 33), (31.7, 33), (31.7, 72)], "go", (15.7, 40))
	edge(canvas, [(46.3, 72), (46.3, 18)], "done", (50.3, 40))
	edge(canvas, [(17, 158), (17, 180)])
	edge(canvas, [(17, 198), (17, 254)], "leave", (21, 212))

def frame(canvas, right=61):
	box(canvas, 0, 72, right, 254, None, stroke=dashed, corner=ArcCorner(6))
	Text(P(5, 77), "Busy", font=font, fill=ink, anchor=VerticalAnchor.Top, parent=canvas)

variants = []
# (a) today: the edge 'enter' starts at the frame's top border and crosses the label.
a = Canvas2D(YAxisDirection.Down, Size2D(140, 300))
frame(a); common(a)
edge(a, [(17, 72), (17, 140)], "enter", (21, 108), stroke=red)
caption(a, "(a) today")
variants.append(("a-today", a))
# (b) UML name compartment: a separator below the label; 'enter' starts at the separator.
b = Canvas2D(YAxisDirection.Down, Size2D(140, 300))
frame(b); common(b)
LineSegment2D(P(0, 92), P(61, 92), stroke=dashed, parent=b)
edge(b, [(17, 92), (17, 140)], "enter", (21, 108), stroke=red)
caption(b, "(b) compartment")
variants.append(("b-compartment", b))
# (c) the end point on the header's side keeps clear of the label: it starts right of the label and bends to its member.
c = Canvas2D(YAxisDirection.Down, Size2D(140, 300))
frame(c, right=75); common(c)
edge(c, [(37, 72), (37, 126), (17, 126), (17, 140)], "enter", (39, 100), stroke=red)
caption(c, "(c) beside the label")
variants.append(("c-beside", c))

for name, canvas in variants:
	(out / f"q4-{name}.png").write_bytes(MatplotlibRenderer(canvas).Render(MatplotlibFormat.PNG))
print("ok")
