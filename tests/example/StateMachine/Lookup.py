# Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany
# SPDX-License-Identifier: Apache-2.0
"""Example of the documentation: looking up a state and the data of an exception."""
from pyTooling.StateMachine import State, StateMachine, StateNotFoundError

machine = StateMachine()
State("Idle", parent=machine)

print(machine.HasInitialState)  # False
try:
	machine.GetState("Busy")
except StateNotFoundError as ex:
	print(ex.StateID)             # Busy
