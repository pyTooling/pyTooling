"""Render #925 Q3: a group's vertex, dashed group frame with rounded corners (b + c), and the solid UML variant."""
import sys
from pathlib import Path
from pyTooling.Cartesian2D import ArcCorner
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer, MatplotlibFormat
from pyTooling.Graph import Graph, Vertex
from pyTooling.Graph.Layout.Layered import LayeredLayout
from pyTooling.Graph.Layout.Drawing import CanvasBuilder

out = Path(sys.argv[1])
graph =   Graph()
idle =    Vertex(vertexID="Idle", graph=graph)
busy =    Vertex(vertexID="Busy", graph=graph)
address = Vertex(vertexID="Address", graph=graph)
data =    Vertex(vertexID="Data", graph=graph)
idle.EdgeToVertex(busy)
busy.EdgeToVertex(idle)
address.EdgeToVertex(data)
data.EdgeToVertex(address)
layout = LayeredLayout(
	group=lambda vertex: "Busy" if vertex in (busy, address, data) else None,
	groupVertex=lambda vertex: vertex is busy
).Compute(graph)

class UMLBuilder(CanvasBuilder):
	def _GroupVertexStroke(self, group, placement):
		return self._VertexStroke(placement)

for name, builder in (("mixed", CanvasBuilder(margin=10, vertexCorner=ArcCorner(6))), ("uml", UMLBuilder(margin=10, vertexCorner=ArcCorner(6)))):
	(out / f"group-vertex-{name}.png").write_bytes(MatplotlibRenderer(builder.Build(layout)).Render(MatplotlibFormat.PNG))
print("ok")
