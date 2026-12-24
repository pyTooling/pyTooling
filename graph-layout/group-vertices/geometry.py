from pyTooling.Graph import Graph, Vertex
from pyTooling.Graph.Layout.Layered import LayeredLayout

graph = Graph()
v = {name: Vertex(vertexID=name, graph=graph) for name in ("Idle", "Busy", "A", "B")}
for s, d, label in (("Idle", "Busy", "go"), ("Busy", "A", "enter"), ("A", "B", None), ("B", "Busy", "leave"), ("Busy", "Idle", "done")):
	v[s].EdgeToVertex(v[d], edgeValue=label)
layout = LayeredLayout(
	group=lambda vertex: "Busy" if vertex.ID in ("Busy", "A", "B") else None,
	groupVertex=lambda vertex: vertex.ID == "Busy",
	edgeLabel=lambda edge: edge.Value
).Compute(graph)
for p in layout.Placements:
	print("V", p.Vertex.ID, p.BoundingBox)
for g in layout.Groups:
	print("G", g.Path, g.BoundingBox)
for r in layout.Routes:
	print("R", r.Edge.Source.ID, r.Edge.Destination.ID, [(round(pt.X, 1), round(pt.Y, 1)) for pt in r.Points], [ (l.Label, l.BoundingBox) for l in r.Labels])
print("font", layout.Font.Size, layout.Font.CharacterWidth)
