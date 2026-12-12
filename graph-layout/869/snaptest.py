"""Variant (d) for #869 Q2: (a) plus the neighbouring route point takes the port's coordinate on an axis-parallel segment."""
from math                            import hypot

from pyTooling.Cartesian2D           import Point2D
from pyTooling.Cartesian2D.Drawing   import Fill, Polygon, Polyline, Circle, Font
from pyTooling.Cartesian2D.Groups    import Group2D
from pyTooling.Graph                 import Graph, Vertex
from pyTooling.Graph.Layout          import LayoutDirection
from pyTooling.Graph.Layout.Layered  import LayeredLayout
from pyTooling.Graph.Layout.Drawing  import CanvasBuilder


class SnapBuilder(CanvasBuilder):
	def _DrawEdge(self, route, start, end, xOffset, yOffset):
		stroke = self._EdgeStroke(route)
		points = route._points
		inner = [Point2D(point._x + xOffset, point._y + yOffset) for point in points[1:-1]]
		if len(inner) > 0:
			if points[0]._x == points[1]._x:
				inner[0] = Point2D(start._x, inner[0]._y)
			if points[0]._y == points[1]._y:
				inner[0] = Point2D(inner[0]._x, start._y)
			if points[-2]._x == points[-1]._x:
				inner[-1] = Point2D(end._x, inner[-1]._y)
			if points[-2]._y == points[-1]._y:
				inner[-1] = Point2D(inner[-1]._x, end._y)
		linePoints = [start, *inner]
		for last in reversed(linePoints):
			dx = end._x - last._x
			dy = end._y - last._y
			length = hypot(dx, dy)
			if length > 0:
				break
		arrowLength = min(self._arrowLength, length)
		ux = dx / length
		uy = dy / length
		baseX = end._x - ux * arrowLength
		baseY = end._y - uy * arrowLength
		halfWidth = self._arrowWidth / 2
		linePoints.append(Point2D(baseX, baseY))
		line = Polyline(linePoints, copyPoints=False, stroke=stroke)
		arrowhead = Polygon((end, Point2D(baseX - uy * halfWidth, baseY + ux * halfWidth), Point2D(baseX + uy * halfWidth, baseY - ux * halfWidth)), copyPoints=False, stroke=stroke, fill=Fill(stroke.Color))
		dots = [Circle(Point2D(j._x + xOffset, j._y + yOffset), self._junctionSize / 2, copyPoints=False, fill=Fill(stroke.Color)) for j in route._junctions]
		return Group2D(None, (line, arrowhead, *dots), value=route._edge)


graph = Graph()
vertices = [Vertex(vertexID=number, graph=graph) for number in range(30)]
for number in range(1, 30):
	vertices[(number * 7) % number].EdgeToVertex(vertices[number])
	vertices[(number * 5) % 30].EdgeToVertex(vertices[number])

for name, builder in (("(a)", CanvasBuilder(margin=7.7)), ("(d)", SnapBuilder(margin=7.7))):
	offPort = offAxis = offAxisLast = slantArrow = total = 0
	for direction in LayoutDirection:
		layout = LayeredLayout(direction=direction, font=Font("sans-serif", 11.3), padding=3.3, portSpacing=7.1).Compute(graph)
		canvas = builder.Build(layout)
		groups = {g.Value: g for g in canvas.Children if isinstance(g.Value, Vertex)}
		for g in canvas.Children:
			if isinstance(g.Value, Vertex):
				continue
			edge = g.Value
			route = layout.GetRoute(edge)
			line, arrowhead = g.Children[0], g.Children[1]
			sp = groups[edge.Source].Ports[(edge, "source") if route.SourcePort is None else route.SourcePort.Name].AbsolutePosition
			dp = groups[edge.Destination].Ports[(edge, "destination") if route.DestinationPort is None else route.DestinationPort.Name].AbsolutePosition
			start, second, tip = line.Points[0].Absolute, line.Points[1].Absolute, arrowhead.Points[0].Absolute
			total += 2
			offPort += (sp.X, sp.Y) != (start.X, start.Y)
			offPort += (dp.X, dp.Y) != (tip.X, tip.Y)
			p0, p1 = route.Points[0], route.Points[1]
			offAxis += (p0.X == p1.X and start.X != second.X) or (p0.Y == p1.Y and start.Y != second.Y)
			q0, q1 = route.Points[-2], route.Points[-1]
			before = line.Points[-2].Absolute
			offAxisLast += (q0.X == q1.X and before.X != tip.X) or (q0.Y == q1.Y and before.Y != tip.Y)
			base = line.Points[-1].Absolute
			slantArrow += (q0.X == q1.X and base.X != tip.X) or (q0.Y == q1.Y and base.Y != tip.Y)
	print(f"{name}: {total} ends, {offPort} off port, {offAxis} first / {offAxisLast} last segments off axis-parallel, {slantArrow} arrow bases slanted")
