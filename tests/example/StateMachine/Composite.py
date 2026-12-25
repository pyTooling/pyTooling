# Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany
# SPDX-License-Identifier: Apache-2.0
"""Example of the documentation: a composite state containing a nested statemachine."""
from pyTooling.StateMachine import AssignmentAction, State, StateMachine, Transition

controller = StateMachine("controller", outputs=["busy", "strobe"])
idle =       State("Idle", initial=True, parent=controller)
busy =       State("Busy", parent=controller)
transfer =   StateMachine("transfer", parent=busy)
address =    State("Address", initial=True, parent=transfer)
data =       State("Data", actions=[AssignmentAction("strobe", "'1'")], parent=transfer)

Transition(idle,    busy)
Transition(busy,    idle)
Transition(address, data)
Transition(data,    address)
controller.Validate()
controller.Analyze()

print(transfer.Parent is busy)        # True
print(transfer.Root is controller)    # True
print(transfer.Outputs)               # ('busy', 'strobe')
print(controller.UnassignedOutputs)   # ('busy',)
print(busy.HasNestedStateMachine)     # True
print(data.Parent is transfer)        # True
print(transfer.UnreachableStates)     # ()
