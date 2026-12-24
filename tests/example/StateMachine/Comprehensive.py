# Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany
# SPDX-License-Identifier: Apache-2.0
"""Example of the documentation: a statemachine with inputs, outputs, values, actions and checks."""
from pyTooling.StateMachine import AssignmentAction, State, StateMachine, Transition

controller = StateMachine("controller", inputs=["request", "we", "ready"], outputs=["busy", "ack", "error"])
idle =  State("Idle",  value="00", initial=True, parent=controller)
read =  State("Read",  value="01", actions=[AssignmentAction("busy", "'1'")], parent=controller)
write = State("Write", value="10", actions=[AssignmentAction("busy", "'1'")], parent=controller)
done =  State("Done",  value="11", parent=controller)

Transition(idle,  read,  "request = '1' and we = '0'")
Transition(idle,  write, "request = '1' and we = '1'", actions=[AssignmentAction("ack", "'1'")])
Transition(read,  done,  "ready = '1'")
Transition(write, done,  "ready = '1'")
Transition(done,  idle)
controller.Validate()
controller.Analyze()

print(controller.GetState("Read").Value)  # 01
print(controller.ContainsState("Done"))   # True
print(controller.Inputs)                  # ('request', 'we', 'ready')
print(controller.Outputs)                 # ('busy', 'ack', 'error')
print(controller.UnreachableStates)       # ()
print(controller.DeadStates)              # ()
print(controller.UnassignedOutputs)       # ('error',)
