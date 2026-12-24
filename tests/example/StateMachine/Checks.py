# Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany
# SPDX-License-Identifier: Apache-2.0
"""Example of the documentation: unreachable and dead states, unassigned outputs."""
from pyTooling.StateMachine import AssignmentAction, State, StateMachine, Transition

machine = StateMachine(outputs=["busy", "error"])
idle =    State("Idle", initial=True, parent=machine)
busy =    State("Busy", actions=[AssignmentAction("busy", "'1'")], parent=machine)
trap =    State("Trap", parent=machine)
Transition(idle, busy)
Transition(busy, idle)
machine.Analyze()

print([state.ID for state in machine.UnreachableStates])  # ['Trap']
print([state.ID for state in machine.DeadStates])         # ['Trap']
print(machine.UnassignedOutputs)                          # ('error',)
