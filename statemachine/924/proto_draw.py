"""Prototype: draw a nested statemachine via pyTooling.Graph + LayeredLayout groups + edge labels."""
from pyTooling.Graph                import Graph, Vertex
from pyTooling.Graph.Layout.Layered import LayeredLayout
from pyTooling.Graph.Layout.Drawing import CanvasBuilder
from pyTooling.Cartesian2D.Groups   import Canvas2D
from pyTooling.StateMachine         import AssignmentAction, State, StateMachine, Transition

controller = StateMachine("controller", outputs=["busy", "strobe"])
idle =       State("Idle", initial=True, parent=controller)
busy =       State("Busy", parent=controller)
transfer =   StateMachine("transfer", parent=busy)
address =    State("Address", initial=True, parent=transfer)
data =       State("Data", actions=[AssignmentAction("strobe", "'1'")], parent=transfer)
Transition(idle,    busy, "start = '1'")
Transition(busy,    idle, "done = '1'")
Transition(address, data)
Transition(data,    address)

graph =    Graph()
vertices = {}
def addMachine(machine, path):
	for state in machine.IterateStates():
		vertexID = f"{path}/{state.ID}" if path else state.ID
		vertices[state] = Vertex(vertexID=vertexID, value=state, graph=graph)
		if state.HasNestedStateMachine:
			addMachine(state.NestedStateMachine, vertexID)
addMachine(controller, "")
def addTransitions(machine):
	for transition in machine.IterateTransitions():
		vertices[transition.Source].EdgeToVertex(vertices[transition.Destination], edgeValue=transition)
	for state in machine.IterateStates():
		if state.HasNestedStateMachine:
			addTransitions(state.NestedStateMachine)
addTransitions(controller)

layout = LayeredLayout(
	label=lambda vertex: vertex.Value.Name or str(vertex.Value.ID),
	edgeLabel=lambda edge: edge.Value.Condition,
	group=lambda vertex: vertex.ID.rsplit("/", 1)[0] if "/" in vertex.ID else None
).Compute(graph)
canvas = CanvasBuilder(margin=10).Build(layout)
print(type(canvas).__name__, isinstance(canvas, Canvas2D), [g.Path for g in layout.Groups])
from pyTooling.Cartesian2D.Render.SVG import SVGRenderer
from pathlib import Path
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer, MatplotlibFormat
Path("/work/_scratchpad/agents/review924/proto.png").write_bytes(MatplotlibRenderer(canvas).Render(MatplotlibFormat.PNG))
