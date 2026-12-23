# Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany
# SPDX-License-Identifier: Apache-2.0
"""Example of the documentation: parent relations of states and transitions."""
from pyTooling.StateMachine import State, StateMachine, Transition

machine = StateMachine()
idle =    State("Idle", parent=machine)
busy =    machine.AddState(State("Busy"))
start =   Transition(idle, busy)

print(idle.Parent is machine)   # True
print(start.Parent is machine)  # True
