# Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany
# SPDX-License-Identifier: Apache-2.0
"""Example of the documentation: declared inputs and outputs."""
from pyTooling.StateMachine import AssignmentAction, State, StateMachine

machine = StateMachine(inputs=["start"])
idle =    State("Idle", actions=[AssignmentAction("ready", "'1'")], parent=machine)

print(machine.Inputs)   # ('start',)
print(machine.Outputs)  # ()

machine.AddOutput("ready")
machine.AddOutput("busy")
print(machine.Outputs)  # ('ready', 'busy')
