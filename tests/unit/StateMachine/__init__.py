# ==================================================================================================================== #
#             _____           _ _               ____  _        _       __  __            _     _                       #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  / ___|| |_ __ _| |_ ___|  \/  | __ _  ___| |__ (_)_ __   ___            #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` | \___ \| __/ _` | __/ _ \ |\/| |/ _` |/ __| '_ \| | '_ \ / _ \           #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |_ ___) | || (_| | ||  __/ |  | | (_| | (__| | | | | | | |  __/           #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)____/ \__\__,_|\__\___|_|  |_|\__,_|\___|_| |_|_|_| |_|\___|           #
# |_|    |___/                          |___/                                                                          #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany                                                            #
#                                                                                                                      #
# Licensed under the Apache License, Version 2.0 (the "License");                                                      #
# you may not use this file except in compliance with the License.                                                     #
# You may obtain a copy of the License at                                                                              #
#                                                                                                                      #
#   http://www.apache.org/licenses/LICENSE-2.0                                                                         #
#                                                                                                                      #
# Unless required by applicable law or agreed to in writing, software                                                  #
# distributed under the License is distributed on an "AS IS" BASIS,                                                    #
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.                                             #
# See the License for the specific language governing permissions and                                                  #
# limitations under the License.                                                                                       #
#                                                                                                                      #
# SPDX-License-Identifier: Apache-2.0                                                                                  #
# ==================================================================================================================== #
#
"""
Unit tests for :mod:`pyTooling.StateMachine`: states, transitions and statemachines, their parent relations, lookup and
iteration.
"""
from pyTooling.Exceptions   import AlreadyInHierarchyError, DuplicateElementError, ElementNotFoundError, \
                                   NotInSameHierarchyError, ToolingException
from pyTooling.MetaClasses  import AbstractClassError
from pyTooling.StateMachine import AlreadyInStateMachineError, Base, DuplicateStateError, Element, \
                                   NotInSameStateMachineError, State, StateMachine, StateMachineError, \
                                   StateNotFoundError, Transition
from pyTooling.Testing      import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Exceptions(Testcase):
	def test_StateMachineError(self) -> None:
		self.assertTrue(issubclass(StateMachineError, ToolingException))

	def test_DuplicateStateError(self) -> None:
		ex = DuplicateStateError("Message.", stateName="idle")

		self.assertIsInstance(ex, StateMachineError)
		self.assertIsInstance(ex, DuplicateElementError)
		self.assertEqual("Message.", str(ex))
		self.assertEqual("idle", ex.StateName)

	def test_StateNotFoundError(self) -> None:
		self.assertTrue(issubclass(StateNotFoundError, StateMachineError))
		self.assertTrue(issubclass(StateNotFoundError, ElementNotFoundError))
		self.assertTrue(issubclass(StateNotFoundError, LookupError))

	def test_AlreadyInStateMachineError(self) -> None:
		self.assertTrue(issubclass(AlreadyInStateMachineError, StateMachineError))
		self.assertTrue(issubclass(AlreadyInStateMachineError, AlreadyInHierarchyError))

	def test_NotInSameStateMachineError(self) -> None:
		self.assertTrue(issubclass(NotInSameStateMachineError, StateMachineError))
		self.assertTrue(issubclass(NotInSameStateMachineError, NotInSameHierarchyError))


class Elements(Testcase):
	def test_Base(self) -> None:
		self.assertTrue(issubclass(Element, Base))
		self.assertTrue(issubclass(StateMachine, Base))

	def test_Element(self) -> None:
		with self.assertRaises(AbstractClassError):
			Element()


class States(Testcase):
	def test_State(self) -> None:
		state = State("idle")

		self.assertEqual("idle", state.Name)
		self.assertIsNone(state.Encoding)
		self.assertIsNone(state.Parent)
		self.assertTupleEqual((), state.InboundTransitions)
		self.assertTupleEqual((), state.OutboundTransitions)

	def test_State_Encoding(self) -> None:
		state = State("idle", encoding="0001")

		self.assertEqual("0001", state.Encoding)

	def test_State_Parent(self) -> None:
		machine = StateMachine()
		state =   State("idle", parent=machine)

		self.assertIs(machine, state.Parent)
		self.assertIs(state, machine.GetState("idle"))

	def test_State_Name(self) -> None:
		with self.assertRaises(ValueError) as context:
			State(None)

		self.assertEqual("Parameter 'name' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			State(1)

		self.assertEqual("Parameter 'name' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

		with self.assertRaises(ValueError) as context:
			State("")

		self.assertEqual("Parameter 'name' is empty.", str(context.exception))

	def test_State_EncodingCheck(self) -> None:
		with self.assertRaises(TypeError) as context:
			State("idle", encoding=1)

		self.assertEqual("Parameter 'encoding' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

		with self.assertRaises(ValueError) as context:
			State("idle", encoding="")

		self.assertEqual("Parameter 'encoding' is empty.", str(context.exception))

	def test_State_ParentCheck(self) -> None:
		with self.assertRaises(TypeError) as context:
			State("idle", parent=State("other"))

		self.assertEqual("Parameter 'parent' is not of type 'StateMachine'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.StateMachine.State'."], context.exception.__notes__)

	def test_State_DuplicateParent(self) -> None:
		machine = StateMachine()
		State("idle", parent=machine)

		with self.assertRaises(DuplicateStateError) as context:
			State("idle", parent=machine)

		self.assertEqual("Statemachine contains a state 'idle' already.", str(context.exception))
		self.assertEqual("idle", context.exception.StateName)


class Transitions(Testcase):
	def test_Transition(self) -> None:
		idle =       State("idle")
		busy =       State("busy")
		transition = Transition(idle, busy)

		self.assertIs(idle, transition.Source)
		self.assertIs(busy, transition.Destination)
		self.assertIsNone(transition.Condition)
		self.assertFalse(transition.IsImplicit)
		self.assertFalse(transition.IsSelfLoop)
		self.assertIsNone(transition.Parent)
		self.assertTupleEqual((), idle.OutboundTransitions)
		self.assertTupleEqual((), busy.InboundTransitions)

	def test_Transition_Condition(self) -> None:
		transition = Transition(State("idle"), State("busy"), "start = '1'")

		self.assertEqual("start = '1'", transition.Condition)

	def test_Transition_Implicit(self) -> None:
		idle =       State("idle")
		transition = Transition(idle, idle, implicit=True)

		self.assertTrue(transition.IsImplicit)
		self.assertTrue(transition.IsSelfLoop)

	def test_Transition_Parent(self) -> None:
		machine =    StateMachine()
		idle =       State("idle", parent=machine)
		busy =       State("busy", parent=machine)
		transition = Transition(idle, busy, parent=machine)

		self.assertIs(machine, transition.Parent)
		self.assertTupleEqual((transition, ), machine.Transitions)
		self.assertTupleEqual((transition, ), idle.OutboundTransitions)
		self.assertTupleEqual((), idle.InboundTransitions)
		self.assertTupleEqual((transition, ), busy.InboundTransitions)
		self.assertTupleEqual((), busy.OutboundTransitions)

	def test_Transition_States(self) -> None:
		with self.assertRaises(ValueError) as context:
			Transition(None, State("busy"))

		self.assertEqual("Parameter 'source' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			Transition("idle", State("busy"))

		self.assertEqual("Parameter 'source' is not of type 'State'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

		with self.assertRaises(ValueError) as context:
			Transition(State("idle"), None)

		self.assertEqual("Parameter 'destination' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			Transition(State("idle"), "busy")

		self.assertEqual("Parameter 'destination' is not of type 'State'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Transition_ConditionCheck(self) -> None:
		with self.assertRaises(TypeError) as context:
			Transition(State("idle"), State("busy"), 1)

		self.assertEqual("Parameter 'condition' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

		with self.assertRaises(ValueError) as context:
			Transition(State("idle"), State("busy"), "")

		self.assertEqual("Parameter 'condition' is empty.", str(context.exception))

	def test_Transition_ImplicitCheck(self) -> None:
		with self.assertRaises(ValueError) as context:
			Transition(State("idle"), State("busy"), implicit=None)

		self.assertEqual("Parameter 'implicit' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			Transition(State("idle"), State("busy"), implicit=1)

		self.assertEqual("Parameter 'implicit' is not of type 'bool'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Transition_ParentCheck(self) -> None:
		with self.assertRaises(TypeError) as context:
			Transition(State("idle"), State("busy"), parent=State("other"))

		self.assertEqual("Parameter 'parent' is not of type 'StateMachine'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.StateMachine.State'."], context.exception.__notes__)

	def test_Transition_NotInSameStateMachine(self) -> None:
		machine = StateMachine()
		idle =    State("idle", parent=machine)
		other =   State("other", parent=StateMachine())

		with self.assertRaises(NotInSameStateMachineError) as context:
			Transition(other, idle, parent=machine)

		self.assertEqual("Source state 'other' isn't a state of this statemachine.", str(context.exception))
		self.assertListEqual(["Add it with 'AddState' first."], context.exception.__notes__)

		with self.assertRaises(NotInSameStateMachineError) as context:
			Transition(idle, State("busy"), parent=machine)

		self.assertEqual("Destination state 'busy' isn't a state of this statemachine.", str(context.exception))
		self.assertListEqual(["Add it with 'AddState' first."], context.exception.__notes__)


class Machines(Testcase):
	def test_StateMachine(self) -> None:
		machine = StateMachine()

		self.assertIsNone(machine.Name)
		self.assertIsNone(machine.InitialState)
		self.assertTupleEqual((), machine.States)
		self.assertEqual(0, machine.StateCount)
		self.assertTupleEqual((), machine.Transitions)
		self.assertEqual(0, machine.TransitionCount)

	def test_StateMachine_Name(self) -> None:
		machine = StateMachine("controller")

		self.assertEqual("controller", machine.Name)

	def test_StateMachine_NameCheck(self) -> None:
		with self.assertRaises(TypeError) as context:
			StateMachine(State("idle"))

		self.assertEqual("Parameter 'name' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.StateMachine.State'."], context.exception.__notes__)

		with self.assertRaises(ValueError) as context:
			StateMachine("")

		self.assertEqual("Parameter 'name' is empty.", str(context.exception))

	def test_StateMachine_Children(self) -> None:
		idle =    State("idle")
		busy =    State("busy")
		start =   Transition(idle, busy)
		finish =  Transition(busy, idle)
		machine = StateMachine("controller", states=[idle, busy], transitions=[start, finish], initialState=idle)

		self.assertTupleEqual((idle, busy), machine.States)
		self.assertEqual(2, machine.StateCount)
		self.assertTupleEqual((start, finish), machine.Transitions)
		self.assertEqual(2, machine.TransitionCount)
		self.assertIs(idle, machine.InitialState)
		self.assertIs(machine, idle.Parent)
		self.assertIs(machine, busy.Parent)
		self.assertIs(machine, start.Parent)
		self.assertIs(machine, finish.Parent)
		self.assertTupleEqual((start, ), idle.OutboundTransitions)
		self.assertTupleEqual((finish, ), idle.InboundTransitions)

	def test_StateMachine_ChildrenCheck(self) -> None:
		with self.assertRaises(TypeError) as context:
			StateMachine(states=1)

		self.assertEqual("Parameter 'states' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

		with self.assertRaises(TypeError) as context:
			StateMachine(transitions=1)

		self.assertEqual("Parameter 'transitions' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_StateMachine_InitialStateCheck(self) -> None:
		with self.assertRaises(TypeError) as context:
			StateMachine(initialState="idle")

		self.assertEqual("Parameter 'initialState' is not of type 'State'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

		with self.assertRaises(NotInSameStateMachineError) as context:
			StateMachine(initialState=State("idle"))

		self.assertEqual("State 'idle' isn't a state of this statemachine.", str(context.exception))
		self.assertListEqual(["Pass it in parameter 'states' too."], context.exception.__notes__)

	def test_InitialState(self) -> None:
		machine = StateMachine()
		idle =    State("idle", parent=machine)

		machine.InitialState = idle
		self.assertIs(idle, machine.InitialState)

		machine.InitialState = None
		self.assertIsNone(machine.InitialState)

	def test_InitialState_Checks(self) -> None:
		machine = StateMachine()

		with self.assertRaises(TypeError) as context:
			machine.InitialState = "idle"

		self.assertEqual("Parameter 'state' is not of type 'State'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

		with self.assertRaises(NotInSameStateMachineError) as context:
			machine.InitialState = State("idle", parent=StateMachine())

		self.assertEqual("State 'idle' isn't a state of this statemachine.", str(context.exception))
		self.assertListEqual(["Add it with 'AddState' first."], context.exception.__notes__)

	def test_AddState(self) -> None:
		machine = StateMachine()
		idle =    State("idle")

		self.assertIs(idle, machine.AddState(idle))
		self.assertIs(machine, idle.Parent)
		self.assertTupleEqual((idle, ), machine.States)

	def test_AddState_Checks(self) -> None:
		machine = StateMachine()

		with self.assertRaises(ValueError) as context:
			machine.AddState(None)

		self.assertEqual("Parameter 'state' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			machine.AddState("idle")

		self.assertEqual("Parameter 'state' is not of type 'State'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

		with self.assertRaises(AlreadyInStateMachineError) as context:
			machine.AddState(State("idle", parent=StateMachine()))

		self.assertEqual("State 'idle' belongs to a statemachine already.", str(context.exception))

	def test_AddState_Duplicate(self) -> None:
		machine = StateMachine()
		machine.AddState(State("idle"))

		with self.assertRaises(DuplicateStateError) as context:
			machine.AddState(State("idle"))

		self.assertEqual("Statemachine contains a state 'idle' already.", str(context.exception))
		self.assertEqual("idle", context.exception.StateName)

	def test_AddState_CaseSensitive(self) -> None:
		machine = StateMachine()
		idle =    machine.AddState(State("idle"))
		upper =   machine.AddState(State("IDLE"))

		self.assertIs(idle, machine.GetState("idle"))
		self.assertIs(upper, machine.GetState("IDLE"))

	def test_AddTransition(self) -> None:
		machine =    StateMachine()
		idle =       State("idle", parent=machine)
		busy =       State("busy", parent=machine)
		transition = Transition(idle, busy)

		self.assertIs(transition, machine.AddTransition(transition))
		self.assertIs(machine, transition.Parent)
		self.assertTupleEqual((transition, ), machine.Transitions)
		self.assertTupleEqual((transition, ), idle.OutboundTransitions)
		self.assertTupleEqual((transition, ), busy.InboundTransitions)

	def test_AddTransition_Checks(self) -> None:
		machine = StateMachine()
		idle =    State("idle", parent=machine)

		with self.assertRaises(ValueError) as context:
			machine.AddTransition(None)

		self.assertEqual("Parameter 'transition' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			machine.AddTransition(idle)

		self.assertEqual("Parameter 'transition' is not of type 'Transition'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.StateMachine.State'."], context.exception.__notes__)

		transition = Transition(idle, idle, parent=machine)
		with self.assertRaises(AlreadyInStateMachineError) as context:
			machine.AddTransition(transition)

		self.assertEqual("Transition belongs to a statemachine already.", str(context.exception))

	def test_Contains(self) -> None:
		machine = StateMachine()
		State("idle", parent=machine)

		self.assertIn("idle", machine)
		self.assertNotIn("busy", machine)

	def test_Contains_Checks(self) -> None:
		machine = StateMachine()

		with self.assertRaises(ValueError) as context:
			_ = None in machine

		self.assertEqual("Parameter 'name' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = State("idle") in machine

		self.assertEqual("Parameter 'name' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.StateMachine.State'."], context.exception.__notes__)

	def test_GetState(self) -> None:
		machine = StateMachine()
		idle =    State("idle", parent=machine)

		self.assertIs(idle, machine.GetState("idle"))

	def test_GetState_Checks(self) -> None:
		machine = StateMachine()

		with self.assertRaises(ValueError) as context:
			machine.GetState(None)

		self.assertEqual("Parameter 'name' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			machine.GetState(1)

		self.assertEqual("Parameter 'name' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

		with self.assertRaises(StateNotFoundError) as context:
			machine.GetState("idle")

		self.assertEqual("Statemachine contains no state 'idle'.", str(context.exception))
		self.assertListEqual(["Add it with 'AddState'."], context.exception.__notes__)
		self.assertIsInstance(context.exception.__cause__, KeyError)

	def test_IterateStates(self) -> None:
		machine = StateMachine()
		idle =    State("idle", parent=machine)
		busy =    State("busy", encoding="1", parent=machine)

		self.assertListEqual([idle, busy], list(machine.IterateStates()))
		self.assertListEqual([busy], list(machine.IterateStates(lambda state: state.Encoding is not None)))

	def test_IterateTransitions(self) -> None:
		machine = StateMachine()
		idle =    State("idle", parent=machine)
		busy =    State("busy", parent=machine)
		start =   Transition(idle, busy, parent=machine)
		hold =    Transition(idle, idle, implicit=True, parent=machine)

		self.assertListEqual([start, hold], list(machine.IterateTransitions()))
		self.assertListEqual([start], list(machine.IterateTransitions(lambda transition: not transition.IsImplicit)))

