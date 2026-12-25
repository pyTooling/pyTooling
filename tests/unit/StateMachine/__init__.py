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
Unit tests for :mod:`pyTooling.StateMachine`: states, transitions, actions and statemachines, their parent relations,
key-value-pairs, lookup, iteration, validation, checks and nested statemachines.
"""
from pyTooling.Exceptions           import AlreadyInHierarchyError, CycleError, DuplicateElementError, \
                                           ElementNotFoundError, NotInSameHierarchyError, ToolingException
from pyTooling.Graph                import Graph
from pyTooling.Graph.Layout.Layered import LayeredLayout
from pyTooling.MetaClasses          import AbstractClassError
from pyTooling.StateMachine         import Action, ActionsMixin, AlreadyInStateMachineError, AssignmentAction, Base, \
                                           DuplicateInitialStateError, DuplicateInputError, \
                                           DuplicateNestedStateMachineError, DuplicateOutputError, \
                                           DuplicateStateError, EntryExitActionsMixin, MissingInitialStateError, \
                                           NestedDeclarationError, NotAnalyzedError, NotInSameStateMachineError, \
                                           ResetAction, State, StateMachine, StateMachineCycleError, \
                                           StateMachineError, StateNotFoundError, Transition
from pyTooling.Testing              import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Exceptions(Testcase):
	def test_StateMachineError(self) -> None:
		self.assertTrue(issubclass(StateMachineError, ToolingException))

	def test_DuplicateStateError(self) -> None:
		ex = DuplicateStateError("Message.", stateID="idle")

		self.assertIsInstance(ex, StateMachineError)
		self.assertIsInstance(ex, DuplicateElementError)
		self.assertEqual("Message.", str(ex))
		self.assertEqual("idle", ex.StateID)

	def test_DuplicateInitialStateError(self) -> None:
		initial = State("idle")
		second =  State("busy")
		ex =      DuplicateInitialStateError("Message.", initialState=initial, state=second)

		self.assertIsInstance(ex, StateMachineError)
		self.assertEqual("Message.", str(ex))
		self.assertIs(initial, ex.InitialState)
		self.assertIs(second, ex.State)

	def test_DuplicateInputError(self) -> None:
		ex = DuplicateInputError("Message.", input="start")

		self.assertIsInstance(ex, StateMachineError)
		self.assertIsInstance(ex, DuplicateElementError)
		self.assertEqual("Message.", str(ex))
		self.assertEqual("start", ex.Input)

	def test_DuplicateOutputError(self) -> None:
		ex = DuplicateOutputError("Message.", output="busy")

		self.assertIsInstance(ex, StateMachineError)
		self.assertIsInstance(ex, DuplicateElementError)
		self.assertEqual("Message.", str(ex))
		self.assertEqual("busy", ex.Output)

	def test_MissingInitialStateError(self) -> None:
		self.assertTrue(issubclass(MissingInitialStateError, StateMachineError))

	def test_NotAnalyzedError(self) -> None:
		self.assertTrue(issubclass(NotAnalyzedError, StateMachineError))

	def test_StateNotFoundError(self) -> None:
		ex = StateNotFoundError("Message.", stateID="idle")

		self.assertIsInstance(ex, StateMachineError)
		self.assertIsInstance(ex, ElementNotFoundError)
		self.assertIsInstance(ex, LookupError)
		self.assertEqual("Message.", str(ex))
		self.assertEqual("idle", ex.StateID)

	def test_AlreadyInStateMachineError(self) -> None:
		state = State("idle")
		ex =    AlreadyInStateMachineError("Message.", element=state)

		self.assertIsInstance(ex, StateMachineError)
		self.assertIsInstance(ex, AlreadyInHierarchyError)
		self.assertEqual("Message.", str(ex))
		self.assertIs(state, ex.Element)

	def test_NotInSameStateMachineError(self) -> None:
		state = State("idle")
		ex =    NotInSameStateMachineError("Message.", state=state)

		self.assertIsInstance(ex, StateMachineError)
		self.assertIsInstance(ex, NotInSameHierarchyError)
		self.assertEqual("Message.", str(ex))
		self.assertIs(state, ex.State)

	def test_DuplicateNestedStateMachineError(self) -> None:
		state = State("busy")
		ex =    DuplicateNestedStateMachineError("Message.", state=state)

		self.assertIsInstance(ex, StateMachineError)
		self.assertEqual("Message.", str(ex))
		self.assertIs(state, ex.State)

	def test_NestedDeclarationError(self) -> None:
		machine = StateMachine()
		ex =      NestedDeclarationError("Message.", stateMachine=machine)

		self.assertIsInstance(ex, StateMachineError)
		self.assertEqual("Message.", str(ex))
		self.assertIs(machine, ex.StateMachine)

	def test_StateMachineCycleError(self) -> None:
		state = State("busy")
		ex =    StateMachineCycleError("Message.", state=state)

		self.assertIsInstance(ex, StateMachineError)
		self.assertIsInstance(ex, CycleError)
		self.assertEqual("Message.", str(ex))
		self.assertIs(state, ex.State)


class Elements(Testcase):
	def test_Base(self) -> None:
		self.assertTrue(issubclass(StateMachine, Base))
		self.assertTrue(issubclass(State, Base))
		self.assertTrue(issubclass(Transition, Base))
		self.assertTrue(issubclass(Action, Base))

		with self.assertRaises(AbstractClassError):
			Base()

	def test_Base_Derived(self) -> None:
		"""The abstract class marker of 'Base' isn't inherited."""
		idle = State("idle")

		self.assertIsInstance(StateMachine(), Base)
		self.assertIsInstance(idle, Base)
		self.assertIsInstance(Transition(idle, idle), Base)


class KeyValuePairs(Testcase):
	def test_StateMachine(self) -> None:
		machine = StateMachine(keyValuePairs={"clock": "clk"})

		self.assertEqual("clk", machine["clock"])
		self.assertIn("clock", machine)
		self.assertEqual(1, len(machine))

	def test_State(self) -> None:
		state =          State("idle", keyValuePairs={"color": "red"})
		state["shape"] = "circle"

		self.assertEqual("red", state["color"])
		self.assertEqual("circle", state.get("shape"))
		self.assertListEqual(["color", "shape"], list(state))

	def test_Transition(self) -> None:
		transition = Transition(State("idle"), State("busy"), keyValuePairs={"dashed": True})

		self.assertTrue(transition["dashed"])

	def test_AssignmentAction(self) -> None:
		action = AssignmentAction("busy", "'1'", keyValuePairs={"line": 42})

		self.assertEqual(42, action["line"])

	def test_ResetAction(self) -> None:
		action = ResetAction(keyValuePairs={"line": 42})

		self.assertEqual(42, action["line"])

	def test_Equal(self) -> None:
		"""Actions are compared without their key-value-pairs."""
		self.assertEqual(AssignmentAction("busy", "'1'", keyValuePairs={"line": 42}), AssignmentAction("busy", "'1'"))
		self.assertEqual(ResetAction(keyValuePairs={"line": 42}), ResetAction())

	def test_StateMachine_Dunders(self) -> None:
		"""The dunder methods serve the key-value-pairs, not the states."""
		machine = StateMachine()
		State("idle", parent=machine)

		self.assertNotIn("idle", machine)
		self.assertEqual(0, len(machine))

	def test_Checks(self) -> None:
		with self.assertRaises(TypeError) as context:
			StateMachine(keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

		with self.assertRaises(TypeError) as context:
			State("idle", keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

		with self.assertRaises(TypeError) as context:
			Transition(State("idle"), State("busy"), keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

		with self.assertRaises(TypeError) as context:
			AssignmentAction("busy", "'1'", keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

		with self.assertRaises(TypeError) as context:
			ResetAction(keyValuePairs=1)

		self.assertEqual("Parameter 'keyValuePairs' is not a mapping ('dict', ...).", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)


class States(Testcase):
	def test_State(self) -> None:
		state = State("idle")

		self.assertEqual("idle", state.ID)
		self.assertIsNone(state.Name)
		self.assertIsNone(state.Value)
		self.assertIsNone(state.Parent)
		self.assertTupleEqual((), state.InboundTransitions)
		self.assertTupleEqual((), state.OutboundTransitions)

	def test_State_ID(self) -> None:
		state = State(3)

		self.assertEqual(3, state.ID)

	def test_State_Name(self) -> None:
		state = State("idle", name="Idle")

		self.assertEqual("Idle", state.Name)

	def test_State_Value(self) -> None:
		value = ("0", "0", "0", "1")
		state = State("idle", value=value)

		self.assertIs(value, state.Value)

	def test_State_Parent(self) -> None:
		machine = StateMachine()
		state =   State("idle", parent=machine)

		self.assertIs(machine, state.Parent)
		self.assertIs(state, machine.GetState("idle"))

	def test_State_IDCheck(self) -> None:
		with self.assertRaises(ValueError) as context:
			State(None)

		self.assertEqual("Parameter 'id' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			State(["idle"])

		self.assertEqual("Parameter 'id' is not hashable.", str(context.exception))
		self.assertListEqual(["Got type 'list'."], context.exception.__notes__)

	def test_State_NameCheck(self) -> None:
		with self.assertRaises(TypeError) as context:
			State("idle", name=1)

		self.assertEqual("Parameter 'name' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

		with self.assertRaises(ValueError) as context:
			State("idle", name="")

		self.assertEqual("Parameter 'name' is empty.", str(context.exception))

	def test_State_InitialCheck(self) -> None:
		with self.assertRaises(ValueError) as context:
			State("idle", initial=None)

		self.assertEqual("Parameter 'initial' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			State("idle", initial=1)

		self.assertEqual("Parameter 'initial' is not of type 'bool'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_State_ParentCheck(self) -> None:
		with self.assertRaises(TypeError) as context:
			State("idle", parent=State("other"))

		self.assertEqual("Parameter 'parent' is not of type 'StateMachine'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.StateMachine.State'."], context.exception.__notes__)

	def test_State_DuplicateParent(self) -> None:
		machine = StateMachine()
		State("idle", parent=machine)

		with self.assertRaises(DuplicateStateError) as context:
			State("idle", name="Other", parent=machine)

		self.assertEqual("Statemachine contains a state 'idle' already.", str(context.exception))
		self.assertEqual("idle", context.exception.StateID)


class Transitions(Testcase):
	def test_Transition(self) -> None:
		idle =       State("idle")
		busy =       State("busy")
		transition = Transition(idle, busy)

		self.assertIs(idle, transition.Source)
		self.assertIs(busy, transition.Destination)
		self.assertIsNone(transition.Condition)
		self.assertIsNone(transition.Value)
		self.assertFalse(transition.IsImplicit)
		self.assertFalse(transition.IsSelfLoop)
		self.assertIsNone(transition.Parent)
		self.assertTupleEqual((), idle.OutboundTransitions)
		self.assertTupleEqual((), busy.InboundTransitions)

	def test_Transition_Condition(self) -> None:
		transition = Transition(State("idle"), State("busy"), "start = '1'")

		self.assertEqual("start = '1'", transition.Condition)

	def test_Transition_ConditionObject(self) -> None:
		condition =  ("=", "start", "'1'")
		transition = Transition(State("idle"), State("busy"), condition)

		self.assertIs(condition, transition.Condition)

	def test_Transition_Value(self) -> None:
		value =      ("1", "0")
		transition = Transition(State("idle"), State("busy"), value=value)

		self.assertIs(value, transition.Value)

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

	def test_Transition_ParentOfSource(self) -> None:
		"""Without parameter 'parent', a transition joins the statemachine of its source state."""
		machine =    StateMachine()
		idle =       State("idle", parent=machine)
		busy =       State("busy", parent=machine)
		transition = Transition(idle, busy)

		self.assertIs(machine, transition.Parent)
		self.assertTupleEqual((transition, ), machine.Transitions)
		self.assertTupleEqual((transition, ), idle.OutboundTransitions)
		self.assertTupleEqual((transition, ), busy.InboundTransitions)

	def test_Transition_ParentOfSource_NotInSameStateMachine(self) -> None:
		machine = StateMachine()
		idle =    State("idle", parent=machine)

		with self.assertRaises(NotInSameStateMachineError) as context:
			Transition(idle, State("busy"))

		self.assertEqual("Destination state 'busy' isn't a state of this statemachine.", str(context.exception))
		self.assertListEqual(["Add it with 'AddState' first."], context.exception.__notes__)
		self.assertEqual("busy", context.exception.State.ID)

		with self.assertRaises(NotInSameStateMachineError) as context:
			Transition(idle, State("other", parent=StateMachine()))

		self.assertEqual("Destination state 'other' isn't a state of this statemachine.", str(context.exception))
		self.assertEqual("other", context.exception.State.ID)
		self.assertTupleEqual((), machine.Transitions)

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
		self.assertEqual("other", context.exception.State.ID)

		with self.assertRaises(NotInSameStateMachineError) as context:
			Transition(idle, State("busy"), parent=machine)

		self.assertEqual("Destination state 'busy' isn't a state of this statemachine.", str(context.exception))
		self.assertListEqual(["Add it with 'AddState' first."], context.exception.__notes__)
		self.assertEqual("busy", context.exception.State.ID)


class Actions(Testcase):
	def test_Action_Abstract(self) -> None:
		with self.assertRaises(AbstractClassError):
			Action()

	def test_Action(self) -> None:
		action = AssignmentAction("busy", "'1'")

		self.assertEqual("busy", action.Target)
		self.assertEqual("'1'", action.Value)
		self.assertIsNone(action.Parent)

	def test_Action_Equal(self) -> None:
		action = AssignmentAction("busy", "'1'")

		self.assertEqual(AssignmentAction("busy", "'1'"), action)
		self.assertNotEqual(AssignmentAction("busy", "'0'"), action)
		self.assertNotEqual(AssignmentAction("done", "'1'"), action)
		self.assertEqual(hash(AssignmentAction("busy", "'1'")), hash(action))

	def test_Action_EqualType(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = AssignmentAction("busy", "'1'") == "busy"

		self.assertEqual("Second operand is not supported by == operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'str'.", "Supported types for second operand: Action"],
			context.exception.__notes__
		)

	def test_ResetAction(self) -> None:
		state =  State("idle")
		action = ResetAction(parent=state)

		self.assertIs(state, action.Parent)
		self.assertTupleEqual((action, ), state.Actions)
		self.assertEqual(ResetAction(), action)
		self.assertEqual(hash(ResetAction()), hash(action))
		self.assertNotEqual(AssignmentAction("busy", "'1'"), action)
		self.assertNotEqual(action, AssignmentAction("busy", "'1'"))

	def test_ResetAction_EqualType(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = ResetAction() == "reset"

		self.assertEqual("Second operand is not supported by == operator.", str(context.exception))
		self.assertListEqual(
			["Got type 'str'.", "Supported types for second operand: Action"],
			context.exception.__notes__
		)

	def test_ResetAction_Parent(self) -> None:
		with self.assertRaises(TypeError) as context:
			ResetAction(parent=StateMachine())

		self.assertEqual("Parameter 'parent' is not of type 'State' or 'Transition'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.StateMachine.StateMachine'."], context.exception.__notes__)

	def test_Action_Objects(self) -> None:
		"""Target and value can be objects of a front end, an unhashable value too."""
		target = ("a", "b")
		value =  ["'1'", "'0'"]
		action = AssignmentAction(target, value)

		self.assertIs(target, action.Target)
		self.assertIs(value, action.Value)
		self.assertEqual(AssignmentAction(("a", "b"), ["'1'", "'0'"]), action)
		self.assertEqual(hash(AssignmentAction(("a", "b"), ["'1'", "'0'"])), hash(action))

	def test_Action_Parameters(self) -> None:
		with self.assertRaises(ValueError) as context:
			AssignmentAction(None, "'1'")

		self.assertEqual("Parameter 'target' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			AssignmentAction(["a", "b"], "'1'")

		self.assertEqual("Parameter 'target' is not hashable.", str(context.exception))
		self.assertListEqual(["Got type 'list'."], context.exception.__notes__)

		with self.assertRaises(ValueError) as context:
			AssignmentAction("busy", None)

		self.assertEqual("Parameter 'value' is None.", str(context.exception))

	def test_Action_ParentCheck(self) -> None:
		with self.assertRaises(TypeError) as context:
			AssignmentAction("busy", "'1'", parent=StateMachine())

		self.assertEqual("Parameter 'parent' is not of type 'State' or 'Transition'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.StateMachine.StateMachine'."], context.exception.__notes__)

	def test_State_Actions(self) -> None:
		first =  AssignmentAction("busy", "'1'")
		second = AssignmentAction("done", "'0'")
		state =  State("work", actions=[first, second])

		self.assertIsInstance(state, ActionsMixin)
		self.assertTupleEqual((first, second), state.Actions)
		self.assertEqual(2, state.ActionCount)
		self.assertIs(state, first.Parent)
		self.assertIs(state, second.Parent)

	def test_Transition_Actions(self) -> None:
		action =     AssignmentAction("load", "'1'")
		transition = Transition(State("idle"), State("busy"), actions=[action])

		self.assertIsInstance(transition, ActionsMixin)
		self.assertTupleEqual((action, ), transition.Actions)
		self.assertEqual(1, transition.ActionCount)
		self.assertIs(transition, action.Parent)

	def test_Action_Parent(self) -> None:
		state =            State("work")
		transition =       Transition(state, state)
		stateAction =      AssignmentAction("busy", "'1'", parent=state)
		transitionAction = AssignmentAction("load", "'1'", parent=transition)

		self.assertIs(state, stateAction.Parent)
		self.assertTupleEqual((stateAction, ), state.Actions)
		self.assertIs(transition, transitionAction.Parent)
		self.assertTupleEqual((transitionAction, ), transition.Actions)

	def test_AddAction(self) -> None:
		state =  State("work")
		action = AssignmentAction("busy", "'1'")

		self.assertIs(action, state.AddAction(action))
		self.assertIs(state, action.Parent)
		self.assertTupleEqual((action, ), state.Actions)

	def test_AddAction_Checks(self) -> None:
		state = State("work")

		with self.assertRaises(ValueError) as context:
			state.AddAction(None)

		self.assertEqual("Parameter 'action' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			state.AddAction("busy <= '1'")

		self.assertEqual("Parameter 'action' is not of type 'Action'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

		action = AssignmentAction("busy", "'1'", parent=State("other"))
		with self.assertRaises(AlreadyInStateMachineError) as context:
			state.AddAction(action)

		self.assertEqual("Action 'AssignmentAction' belongs to an element already.", str(context.exception))
		self.assertIs(action, context.exception.Element)

	def test_Actions_Iterable(self) -> None:
		with self.assertRaises(TypeError) as context:
			State("work", actions=1)

		self.assertEqual("Parameter 'actions' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

		with self.assertRaises(TypeError) as context:
			Transition(State("idle"), State("busy"), actions=1)

		self.assertEqual("Parameter 'actions' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)


class EntryAndExitActions(Testcase):
	def test_Mixin(self) -> None:
		"""Entry and exit actions come from their own mixin, which only a state has."""
		state =      State("idle")
		transition = Transition(state, state)

		self.assertIsInstance(state, EntryExitActionsMixin)
		self.assertIsInstance(state, ActionsMixin)
		self.assertNotIsInstance(transition, EntryExitActionsMixin)

	def test_State(self) -> None:
		state = State("idle")

		self.assertTupleEqual((), state.OnEntryActions)
		self.assertEqual(0, state.OnEntryActionCount)
		self.assertTupleEqual((), state.OnExitActions)
		self.assertEqual(0, state.OnExitActionCount)

	def test_OnEntryActions(self) -> None:
		first =  AssignmentAction("busy", "'1'")
		second = ResetAction()
		state =  State("work", onEntryActions=[first, second])

		self.assertTupleEqual((first, second), state.OnEntryActions)
		self.assertEqual(2, state.OnEntryActionCount)
		self.assertIs(state, first.Parent)
		self.assertIs(state, second.Parent)

	def test_OnExitActions(self) -> None:
		action = AssignmentAction("busy", "'0'")
		state =  State("work", onExitActions=[action])

		self.assertTupleEqual((action, ), state.OnExitActions)
		self.assertEqual(1, state.OnExitActionCount)
		self.assertIs(state, action.Parent)

	def test_ThreeLists(self) -> None:
		"""Each list keeps its own actions."""
		entryAction = AssignmentAction("busy", "'1'")
		mooreAction = AssignmentAction("load", "'1'")
		exitAction =  AssignmentAction("busy", "'0'")
		state =       State("work", actions=[mooreAction], onEntryActions=[entryAction], onExitActions=[exitAction])

		self.assertTupleEqual((mooreAction, ), state.Actions)
		self.assertTupleEqual((entryAction, ), state.OnEntryActions)
		self.assertTupleEqual((exitAction, ), state.OnExitActions)

	def test_Transition(self) -> None:
		"""A transition has one list of actions."""
		transition = Transition(State("idle"), State("busy"))

		self.assertFalse(hasattr(transition, "OnEntryActions"))
		self.assertFalse(hasattr(transition, "OnExitActions"))

	def test_AddOnEntryAction(self) -> None:
		state =  State("work")
		action = AssignmentAction("busy", "'1'")

		self.assertIs(action, state.AddOnEntryAction(action))
		self.assertIs(state, action.Parent)
		self.assertTupleEqual((action, ), state.OnEntryActions)
		self.assertTupleEqual((), state.Actions)

	def test_AddOnExitAction(self) -> None:
		state =  State("work")
		action = AssignmentAction("busy", "'0'")

		self.assertIs(action, state.AddOnExitAction(action))
		self.assertIs(state, action.Parent)
		self.assertTupleEqual((action, ), state.OnExitActions)
		self.assertTupleEqual((), state.Actions)

	def test_AddOnEntryAction_Checks(self) -> None:
		state = State("work")

		with self.assertRaises(ValueError) as context:
			state.AddOnEntryAction(None)

		self.assertEqual("Parameter 'action' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			state.AddOnEntryAction("busy <= '1'")

		self.assertEqual("Parameter 'action' is not of type 'Action'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

		action = AssignmentAction("busy", "'1'", parent=state)
		with self.assertRaises(AlreadyInStateMachineError) as context:
			state.AddOnEntryAction(action)

		self.assertEqual("Action 'AssignmentAction' belongs to an element already.", str(context.exception))
		self.assertIs(action, context.exception.Element)

	def test_AddOnExitAction_Checks(self) -> None:
		state = State("work")

		with self.assertRaises(ValueError) as context:
			state.AddOnExitAction(None)

		self.assertEqual("Parameter 'action' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			state.AddOnExitAction("busy <= '0'")

		self.assertEqual("Parameter 'action' is not of type 'Action'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

		action = ResetAction()
		state.AddOnEntryAction(action)
		with self.assertRaises(AlreadyInStateMachineError) as context:
			state.AddOnExitAction(action)

		self.assertEqual("Action 'ResetAction' belongs to an element already.", str(context.exception))
		self.assertIs(action, context.exception.Element)

	def test_Iterable(self) -> None:
		with self.assertRaises(TypeError) as context:
			State("work", onEntryActions=1)

		self.assertEqual("Parameter 'onEntryActions' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

		with self.assertRaises(TypeError) as context:
			State("work", onExitActions=1)

		self.assertEqual("Parameter 'onExitActions' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Elements(self) -> None:
		with self.assertRaises(ValueError) as context:
			State("work", onEntryActions=[None])

		self.assertEqual("Parameter 'action' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			State("work", onExitActions=["busy <= '0'"])

		self.assertEqual("Parameter 'action' is not of type 'Action'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)


class Machines(Testcase):
	def test_StateMachine(self) -> None:
		machine = StateMachine()

		self.assertIsNone(machine.Name)
		self.assertFalse(machine.HasInitialState)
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
		self.assertTrue(machine.HasInitialState)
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
		self.assertEqual("idle", context.exception.State.ID)

	def test_StateMachine_Initial(self) -> None:
		idle =    State("idle")
		busy =    State("busy", initial=True)
		machine = StateMachine(states=[idle, busy])

		self.assertIs(busy, machine.InitialState)

	def test_StateMachine_InitialAndInitialState(self) -> None:
		idle =    State("idle", initial=True)
		machine = StateMachine(states=[idle], initialState=idle)

		self.assertIs(idle, machine.InitialState)

		busy = State("busy")
		with self.assertRaises(DuplicateInitialStateError) as context:
			StateMachine(states=[State("wait", initial=True), busy], initialState=busy)

		self.assertEqual("Statemachine has an initial state 'wait' already.", str(context.exception))
		self.assertListEqual(
			["Pass parameter 'initialState' or create a state with 'initial=True', not both."],
			context.exception.__notes__
		)
		self.assertEqual("wait", context.exception.InitialState.ID)
		self.assertEqual("busy", context.exception.State.ID)

	def test_StateMachine_SecondInitial(self) -> None:
		with self.assertRaises(DuplicateInitialStateError) as context:
			StateMachine(states=[State("idle", initial=True), State("busy", initial=True)])

		self.assertEqual("Statemachine has an initial state 'idle' already.", str(context.exception))
		self.assertListEqual(["Unset it with 'InitialState = None' first."], context.exception.__notes__)
		self.assertEqual("idle", context.exception.InitialState.ID)
		self.assertEqual("busy", context.exception.State.ID)

	def test_InitialState(self) -> None:
		machine = StateMachine()
		idle =    State("idle", parent=machine)

		machine.InitialState = idle
		self.assertTrue(machine.HasInitialState)
		self.assertIs(idle, machine.InitialState)

		machine.InitialState = None
		self.assertFalse(machine.HasInitialState)

	def test_InitialState_Missing(self) -> None:
		machine = StateMachine()
		State("idle", parent=machine)

		with self.assertRaises(MissingInitialStateError) as context:
			_ = machine.InitialState

		self.assertEqual("Statemachine has no initial state.", str(context.exception))
		self.assertListEqual(
			["Set it with 'InitialState' or create a state with 'initial=True'."],
			context.exception.__notes__
		)

	def test_InitialState_Initial(self) -> None:
		"""The setter replaces the initial state a state created with 'initial=True' set."""
		machine = StateMachine()
		State("idle", initial=True, parent=machine)
		busy =    State("busy", parent=machine)

		machine.InitialState = busy
		self.assertIs(busy, machine.InitialState)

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
		self.assertEqual("idle", context.exception.State.ID)

	def test_AddState(self) -> None:
		machine = StateMachine()
		idle =    State("idle")

		self.assertIs(idle, machine.AddState(idle))
		self.assertIs(machine, idle.Parent)
		self.assertTupleEqual((idle, ), machine.States)
		self.assertFalse(machine.HasInitialState)

	def test_AddState_Initial(self) -> None:
		machine = StateMachine()
		idle =    machine.AddState(State("idle", initial=True))

		self.assertIs(idle, machine.InitialState)

	def test_AddState_Checks(self) -> None:
		machine = StateMachine()

		with self.assertRaises(ValueError) as context:
			machine.AddState(None)

		self.assertEqual("Parameter 'state' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			machine.AddState("idle")

		self.assertEqual("Parameter 'state' is not of type 'State'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

		other = State("idle", parent=StateMachine())
		with self.assertRaises(AlreadyInStateMachineError) as context:
			machine.AddState(other)

		self.assertEqual("State 'idle' belongs to a statemachine already.", str(context.exception))
		self.assertIs(other, context.exception.Element)

	def test_AddState_Duplicate(self) -> None:
		machine = StateMachine()
		machine.AddState(State("idle"))

		with self.assertRaises(DuplicateStateError) as context:
			machine.AddState(State("idle"))

		self.assertEqual("Statemachine contains a state 'idle' already.", str(context.exception))
		self.assertEqual("idle", context.exception.StateID)

	def test_AddState_SecondInitial(self) -> None:
		machine = StateMachine()
		idle =    State("idle", parent=machine)
		busy =    State("busy", initial=True)

		machine.InitialState = idle
		with self.assertRaises(DuplicateInitialStateError) as context:
			machine.AddState(busy)

		self.assertEqual("Statemachine has an initial state 'idle' already.", str(context.exception))
		self.assertListEqual(["Unset it with 'InitialState = None' first."], context.exception.__notes__)
		self.assertEqual("idle", context.exception.InitialState.ID)
		self.assertEqual("busy", context.exception.State.ID)
		self.assertIsNone(busy.Parent)
		self.assertTupleEqual((idle, ), machine.States)

		with self.assertRaises(DuplicateInitialStateError) as context:
			State("wait", initial=True, parent=machine)

		self.assertEqual("Statemachine has an initial state 'idle' already.", str(context.exception))
		self.assertEqual("wait", context.exception.State.ID)

		machine.InitialState = None
		machine.AddState(busy)
		self.assertIs(busy, machine.InitialState)

	def test_AddState_CaseSensitive(self) -> None:
		machine = StateMachine()
		idle =    machine.AddState(State("idle"))
		upper =   machine.AddState(State("IDLE"))

		self.assertIs(idle, machine.GetState("idle"))
		self.assertIs(upper, machine.GetState("IDLE"))

	def test_AddTransition(self) -> None:
		idle =       State("idle")
		busy =       State("busy")
		transition = Transition(idle, busy)
		machine =    StateMachine(states=[idle, busy])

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

		transition = Transition(idle, idle)
		with self.assertRaises(AlreadyInStateMachineError) as context:
			machine.AddTransition(transition)

		self.assertEqual("Transition belongs to a statemachine already.", str(context.exception))
		self.assertListEqual(
			["A transition created between states of a statemachine belongs to it."],
			context.exception.__notes__
		)
		self.assertIs(transition, context.exception.Element)

	def test_ContainsState(self) -> None:
		machine = StateMachine()
		State("idle", parent=machine)
		State(2, parent=machine)

		self.assertTrue(machine.ContainsState("idle"))
		self.assertTrue(machine.ContainsState(2))
		self.assertFalse(machine.ContainsState("busy"))

	def test_ContainsState_Checks(self) -> None:
		machine = StateMachine()

		with self.assertRaises(ValueError) as context:
			machine.ContainsState(None)

		self.assertEqual("Parameter 'id' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			machine.ContainsState(["idle"])

		self.assertEqual("Parameter 'id' is not hashable.", str(context.exception))
		self.assertListEqual(["Got type 'list'."], context.exception.__notes__)

	def test_GetState(self) -> None:
		machine = StateMachine()
		idle =    State("idle", name="Idle", parent=machine)

		self.assertIs(idle, machine.GetState("idle"))

	def test_GetState_Checks(self) -> None:
		machine = StateMachine()

		with self.assertRaises(ValueError) as context:
			machine.GetState(None)

		self.assertEqual("Parameter 'id' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			machine.GetState(["idle"])

		self.assertEqual("Parameter 'id' is not hashable.", str(context.exception))
		self.assertListEqual(["Got type 'list'."], context.exception.__notes__)

		with self.assertRaises(StateNotFoundError) as context:
			machine.GetState("idle")

		self.assertEqual("Statemachine contains no state 'idle'.", str(context.exception))
		self.assertListEqual(["Add it with 'AddState'."], context.exception.__notes__)
		self.assertEqual("idle", context.exception.StateID)
		self.assertIsInstance(context.exception.__cause__, KeyError)

	def test_IterateStates(self) -> None:
		machine = StateMachine()
		idle =    State("idle", parent=machine)
		busy =    State("busy", value="1", parent=machine)

		self.assertListEqual([idle, busy], list(machine.IterateStates()))
		self.assertListEqual([busy], list(machine.IterateStates(lambda state: state.Value is not None)))

	def test_IterateTransitions(self) -> None:
		machine = StateMachine()
		idle =    State("idle", parent=machine)
		busy =    State("busy", parent=machine)
		start =   Transition(idle, busy)
		hold =    Transition(idle, idle, implicit=True)

		self.assertListEqual([start, hold], list(machine.IterateTransitions()))
		self.assertListEqual([start], list(machine.IterateTransitions(lambda transition: not transition.IsImplicit)))

	def test_Validate(self) -> None:
		machine = StateMachine()
		State("idle", initial=True, parent=machine)

		machine.Validate()

	def test_Validate_NoInitialState(self) -> None:
		machine = StateMachine()
		State("idle", parent=machine)

		with self.assertRaises(MissingInitialStateError) as context:
			machine.Validate()

		self.assertEqual("Statemachine has no initial state.", str(context.exception))
		self.assertListEqual(
			["Set it with 'InitialState' or create a state with 'initial=True'."],
			context.exception.__notes__
		)


class Signal:
	"""A signal object of a front end, hashable by identity."""

	_name: str  #: Name of the signal.

	def __init__(self, name: str) -> None:
		self._name = name

	def __str__(self) -> str:
		return self._name


class InputsAndOutputs(Testcase):
	def test_StateMachine(self) -> None:
		machine = StateMachine()

		self.assertTupleEqual((), machine.Inputs)
		self.assertTupleEqual((), machine.Outputs)

	def test_StateMachine_Parameters(self) -> None:
		machine = StateMachine(inputs=["start", "ready"], outputs=["busy", "ack"])

		self.assertTupleEqual(("start", "ready"), machine.Inputs)
		self.assertTupleEqual(("busy", "ack"), machine.Outputs)

	def test_StateMachine_ParameterChecks(self) -> None:
		with self.assertRaises(TypeError) as context:
			StateMachine(inputs=1)

		self.assertEqual("Parameter 'inputs' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

		with self.assertRaises(ValueError) as context:
			StateMachine(inputs=["start", None])

		self.assertEqual("Parameter 'input' is None.", str(context.exception))

		with self.assertRaises(DuplicateInputError) as context:
			StateMachine(inputs=["start", "start"])

		self.assertEqual("Statemachine declares an input 'start' already.", str(context.exception))
		self.assertEqual("start", context.exception.Input)

		with self.assertRaises(TypeError) as context:
			StateMachine(outputs=1)

		self.assertEqual("Parameter 'outputs' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

		with self.assertRaises(ValueError) as context:
			StateMachine(outputs=["busy", None])

		self.assertEqual("Parameter 'output' is None.", str(context.exception))

		with self.assertRaises(DuplicateOutputError) as context:
			StateMachine(outputs=["busy", "busy"])

		self.assertEqual("Statemachine declares an output 'busy' already.", str(context.exception))
		self.assertEqual("busy", context.exception.Output)

	def test_AddInput(self) -> None:
		machine = StateMachine()

		self.assertEqual("start", machine.AddInput("start"))
		self.assertEqual("ready", machine.AddInput("ready"))
		self.assertTupleEqual(("start", "ready"), machine.Inputs)

	def test_AddInput_Checks(self) -> None:
		machine = StateMachine(inputs=["start"])

		with self.assertRaises(ValueError) as context:
			machine.AddInput(None)

		self.assertEqual("Parameter 'input' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			machine.AddInput(["ready"])

		self.assertEqual("Parameter 'input' is not hashable.", str(context.exception))
		self.assertListEqual(["Got type 'list'."], context.exception.__notes__)

		with self.assertRaises(DuplicateInputError) as context:
			machine.AddInput("start")

		self.assertEqual("Statemachine declares an input 'start' already.", str(context.exception))
		self.assertEqual("start", context.exception.Input)
		self.assertTupleEqual(("start", ), machine.Inputs)

	def test_AddOutput(self) -> None:
		machine = StateMachine()

		self.assertEqual("busy", machine.AddOutput("busy"))
		self.assertEqual("ack", machine.AddOutput("ack"))
		self.assertTupleEqual(("busy", "ack"), machine.Outputs)

	def test_AddOutput_Checks(self) -> None:
		machine = StateMachine(outputs=["busy"])

		with self.assertRaises(ValueError) as context:
			machine.AddOutput(None)

		self.assertEqual("Parameter 'output' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			machine.AddOutput(["ack"])

		self.assertEqual("Parameter 'output' is not hashable.", str(context.exception))
		self.assertListEqual(["Got type 'list'."], context.exception.__notes__)

		with self.assertRaises(DuplicateOutputError) as context:
			machine.AddOutput("busy")

		self.assertEqual("Statemachine declares an output 'busy' already.", str(context.exception))
		self.assertEqual("busy", context.exception.Output)
		self.assertTupleEqual(("busy", ), machine.Outputs)

	def test_Objects(self) -> None:
		start =   Signal("start")
		busy =    Signal("busy")
		machine = StateMachine(inputs=[start], outputs=[busy])

		self.assertTupleEqual((start, ), machine.Inputs)
		self.assertTupleEqual((busy, ), machine.Outputs)

		other = Signal("start")
		self.assertIs(other, machine.AddInput(other))
		self.assertTupleEqual((start, other), machine.Inputs)

		with self.assertRaises(DuplicateInputError) as context:
			machine.AddInput(start)

		self.assertEqual("Statemachine declares an input 'start' already.", str(context.exception))
		self.assertIs(start, context.exception.Input)

	def test_Outputs_Declared(self) -> None:
		"""Outputs returns the declared outputs, not the targets of the assignment actions."""
		machine = StateMachine(outputs=["busy", "ack", "error"])
		idle =    State("idle", actions=[AssignmentAction("ready", "'1'")], parent=machine)
		busy =    State("busy", actions=[AssignmentAction("busy", "'1'")], parent=machine)
		Transition(idle, busy, actions=[AssignmentAction("ack", "'1'")], parent=machine)

		self.assertTupleEqual(("busy", "ack", "error"), machine.Outputs)

	def test_Outputs_NotDeclared(self) -> None:
		"""Without declared outputs, Outputs is empty, even if assignment actions assign targets."""
		machine = StateMachine(inputs=["start"])
		State("idle", actions=[AssignmentAction("ready", "'1'")], parent=machine)

		self.assertTupleEqual((), machine.Outputs)


class Checks(Testcase):
	def test_UnassignedOutputs(self) -> None:
		machine = StateMachine(outputs=["ready", "busy", "load", "error", "ack"])
		idle =    State("idle", initial=True, actions=[AssignmentAction("ready", "'1'")], parent=machine)
		busy =    State("busy", actions=[AssignmentAction("ready", "'0'"), AssignmentAction("busy", "'1'")], parent=machine)
		Transition(idle, busy, actions=[AssignmentAction("load", "'1'"), AssignmentAction("busy", "'1'")], parent=machine)
		machine.Analyze()

		self.assertTupleEqual(("error", "ack"), machine.UnassignedOutputs)

	def test_UnassignedOutputs_EntryAndExit(self) -> None:
		"""Entry and exit actions of a state assign outputs too."""
		machine = StateMachine(outputs=["ready", "clear", "start", "busy", "load", "error"])
		idle =    State(
			"idle",
			initial=True,
			actions=[AssignmentAction("ready", "'1'")],
			onEntryActions=[AssignmentAction("clear", "'1'")],
			onExitActions=[AssignmentAction("start", "'1'")],
			parent=machine
		)
		busy =    State("busy", onEntryActions=[AssignmentAction("busy", "'1'")], parent=machine)
		Transition(idle, busy, actions=[AssignmentAction("load", "'1'")])
		machine.Analyze()

		self.assertTupleEqual(("error", ), machine.UnassignedOutputs)

	def test_UnassignedOutputs_Nested(self) -> None:
		"""The actions of all nested statemachines assign the outputs of the root statemachine."""
		machine = StateMachine(outputs=["busy", "read", "write", "error"])
		busy =    State("busy", initial=True, actions=[AssignmentAction("busy", "'1'")], parent=machine)
		inner =   StateMachine(parent=busy)
		fetch =   State("fetch", initial=True, onEntryActions=[AssignmentAction("read", "'1'")], parent=inner)
		bottom =  StateMachine(parent=fetch)
		store =   State("store", initial=True, parent=bottom)
		Transition(store, store, actions=[AssignmentAction("write", "'1'")])
		machine.Analyze()

		self.assertTupleEqual(("error", ), machine.UnassignedOutputs)
		self.assertTupleEqual(("error", ), inner.UnassignedOutputs)
		self.assertTupleEqual(("error", ), bottom.UnassignedOutputs)

	def test_UnassignedOutputs_NestedAnalyze(self) -> None:
		"""Analyze() of a nested statemachine doesn't compute the unassigned outputs of its root."""
		machine = StateMachine(outputs=["busy"])
		busy =    State("busy", initial=True, parent=machine)
		inner =   StateMachine(parent=busy)
		State("fetch", initial=True, parent=inner)
		inner.Analyze()

		self.assertTupleEqual((), inner.UnreachableStates)

		with self.assertRaises(NotAnalyzedError):
			_ = inner.UnassignedOutputs

	def test_Reset_NestedAction(self) -> None:
		"""Adding an action in a nested statemachine resets the unassigned outputs of the root statemachine."""
		machine = StateMachine(outputs=["read"])
		busy =    State("busy", initial=True, parent=machine)
		inner =   StateMachine(parent=busy)
		fetch =   State("fetch", initial=True, parent=inner)
		machine.Analyze()

		self.assertTupleEqual(("read", ), machine.UnassignedOutputs)

		fetch.AddAction(AssignmentAction("read", "'1'"))

		self.assertTupleEqual((), machine.UnreachableStates)

		with self.assertRaises(NotAnalyzedError):
			_ = machine.UnassignedOutputs

		machine.Analyze()

		self.assertTupleEqual((), machine.UnassignedOutputs)

	def test_Reset_AddStateMachine(self) -> None:
		"""Nesting a statemachine resets the unassigned outputs of the root statemachine."""
		machine = StateMachine(outputs=["read"])
		busy =    State("busy", initial=True, parent=machine)
		machine.Analyze()

		self.assertTupleEqual(("read", ), machine.UnassignedOutputs)

		inner = StateMachine(states=[State("fetch", initial=True, actions=[AssignmentAction("read", "'1'")])])
		busy.AddStateMachine(inner)

		self.assertTupleEqual((), machine.UnreachableStates)

		with self.assertRaises(NotAnalyzedError):
			_ = machine.UnassignedOutputs

		machine.Analyze()

		self.assertTupleEqual((), machine.UnassignedOutputs)

	def test_UnassignedOutputs_AllAssigned(self) -> None:
		machine = StateMachine(outputs=["busy"])
		State("idle", initial=True, actions=[AssignmentAction("busy", "'0'")], parent=machine)
		machine.Analyze()

		self.assertTupleEqual((), machine.UnassignedOutputs)

	def test_UnassignedOutputs_NoOutputs(self) -> None:
		"""Assignment targets, which aren't declared outputs, aren't reported."""
		machine = StateMachine()
		State("idle", initial=True, actions=[AssignmentAction("busy", "'0'")], parent=machine)
		machine.Analyze()

		self.assertTupleEqual((), machine.UnassignedOutputs)

	def test_UnassignedOutputs_ResetAction(self) -> None:
		"""A reset action assigns no output."""
		machine = StateMachine(outputs=["busy", "done"])
		idle =    State("idle", initial=True, parent=machine)
		busy =    State("busy", actions=[AssignmentAction("busy", "'1'")], parent=machine)
		Transition(idle, busy, parent=machine)
		Transition(busy, idle, actions=[ResetAction()], parent=machine)
		machine.Analyze()

		self.assertTupleEqual(("done", ), machine.UnassignedOutputs)

	def test_UnassignedOutputs_Objects(self) -> None:
		"""An output object of a front end is assigned by a target equal to it as dictionary key, not by its name."""
		busy =    Signal("busy")
		done =    Signal("done")
		machine = StateMachine(outputs=[busy, done])
		State("idle", initial=True, actions=[AssignmentAction(busy, "'1'")], parent=machine)
		State("busy", actions=[AssignmentAction("done", "'1'")], parent=machine)
		machine.Analyze()

		self.assertTupleEqual((done, ), machine.UnassignedOutputs)

	def test_UnassignedOutputs_NotComputed(self) -> None:
		machine = StateMachine(outputs=["busy"])
		State("idle", initial=True, parent=machine)

		with self.assertRaises(NotAnalyzedError) as context:
			_ = machine.UnassignedOutputs

		self.assertEqual("Unassigned outputs aren't computed.", str(context.exception))
		self.assertListEqual(["Compute them with 'Analyze' first."], context.exception.__notes__)

	def test_UnreachableStates(self) -> None:
		machine = StateMachine()
		idle =    State("idle", initial=True, parent=machine)
		busy =    State("busy", parent=machine)
		done =    State("done", parent=machine)
		lost =    State("lost", parent=machine)
		orphan =  State("orphan", parent=machine)
		Transition(idle, busy, parent=machine)
		Transition(busy, done, parent=machine)
		Transition(done, idle, parent=machine)
		Transition(lost, idle, parent=machine)
		machine.Analyze()

		self.assertTupleEqual((lost, orphan), machine.UnreachableStates)

	def test_UnreachableStates_NotComputed(self) -> None:
		machine = StateMachine()
		State("idle", initial=True, parent=machine)

		with self.assertRaises(NotAnalyzedError) as context:
			_ = machine.UnreachableStates

		self.assertEqual("Unreachable states aren't computed.", str(context.exception))
		self.assertListEqual(["Compute them with 'Analyze' first."], context.exception.__notes__)

	def test_DeadStates(self) -> None:
		machine = StateMachine()
		idle =    State("idle", initial=True, parent=machine)
		busy =    State("busy", parent=machine)
		trap =    State("trap", parent=machine)
		done =    State("done", parent=machine)
		Transition(idle, busy, parent=machine)
		Transition(busy, idle, parent=machine)
		Transition(busy, trap, parent=machine)
		Transition(trap, trap, parent=machine)
		machine.Analyze()

		self.assertTupleEqual((trap, done), machine.DeadStates)

	def test_DeadStates_NotComputed(self) -> None:
		machine = StateMachine()
		State("idle", initial=True, parent=machine)

		with self.assertRaises(NotAnalyzedError) as context:
			_ = machine.DeadStates

		self.assertEqual("Dead states aren't computed.", str(context.exception))
		self.assertListEqual(["Compute them with 'Analyze' first."], context.exception.__notes__)

	def test_Analyze_NoInitialState(self) -> None:
		"""Without initial state, nothing is computed."""
		machine = StateMachine(outputs=["busy"])
		State("idle", parent=machine)

		with self.assertRaises(StateMachineError):
			machine.Analyze()

		with self.assertRaises(StateMachineError):
			_ = machine.UnreachableStates

		with self.assertRaises(StateMachineError):
			_ = machine.DeadStates

		with self.assertRaises(StateMachineError):
			_ = machine.UnassignedOutputs

	def test_Reset_AddState(self) -> None:
		machine = StateMachine()
		State("idle", initial=True, parent=machine)
		machine.Analyze()

		machine.AddState(State("busy"))

		with self.assertRaises(StateMachineError):
			_ = machine.UnreachableStates

		with self.assertRaises(StateMachineError):
			_ = machine.DeadStates

		with self.assertRaises(StateMachineError):
			_ = machine.UnassignedOutputs

	def test_Validate_AddedInitialState(self) -> None:
		machine = StateMachine()
		idle =    State("idle", initial=True, parent=machine)
		machine.Analyze()

		machine.InitialState = None
		busy =                 machine.AddState(State("busy", initial=True))
		Transition(busy, idle)
		machine.Analyze()

		self.assertTupleEqual((), machine.UnreachableStates)
		self.assertTupleEqual((idle, ), machine.DeadStates)

	def test_Reset_AddTransition(self) -> None:
		machine = StateMachine()
		idle =    State("idle", initial=True, parent=machine)
		busy =    State("busy", parent=machine)
		machine.Analyze()

		self.assertTupleEqual((busy, ), machine.UnreachableStates)

		Transition(idle, busy)

		with self.assertRaises(StateMachineError):
			_ = machine.UnreachableStates

		with self.assertRaises(StateMachineError):
			_ = machine.DeadStates

		with self.assertRaises(StateMachineError):
			_ = machine.UnassignedOutputs

		machine.Analyze()

		self.assertTupleEqual((), machine.UnreachableStates)
		self.assertTupleEqual((busy, ), machine.DeadStates)

	def test_Reset_InitialState(self) -> None:
		machine = StateMachine()
		State("idle", initial=True, parent=machine)
		busy =    State("busy", parent=machine)
		machine.Analyze()

		machine.InitialState = busy

		with self.assertRaises(StateMachineError):
			_ = machine.UnreachableStates

		with self.assertRaises(StateMachineError):
			_ = machine.DeadStates

		with self.assertRaises(StateMachineError):
			_ = machine.UnassignedOutputs

	def test_Reset_AddOutput(self) -> None:
		machine = StateMachine(outputs=["busy"])
		State("idle", initial=True, actions=[AssignmentAction("busy", "'0'")], parent=machine)
		machine.Analyze()

		self.assertTupleEqual((), machine.UnassignedOutputs)

		machine.AddOutput("ack")

		with self.assertRaises(StateMachineError):
			_ = machine.UnreachableStates

		with self.assertRaises(StateMachineError):
			_ = machine.DeadStates

		with self.assertRaises(StateMachineError):
			_ = machine.UnassignedOutputs

		machine.Analyze()

		self.assertTupleEqual(("ack", ), machine.UnassignedOutputs)

	def test_Reset_AddAction_State(self) -> None:
		"""Adding a Moore action to a state of the statemachine resets the results."""
		machine = StateMachine(outputs=["busy"])
		idle =    State("idle", initial=True, parent=machine)
		machine.Analyze()

		self.assertTupleEqual(("busy", ), machine.UnassignedOutputs)

		idle.AddAction(AssignmentAction("busy", "'0'"))

		with self.assertRaises(StateMachineError):
			_ = machine.UnreachableStates

		with self.assertRaises(StateMachineError):
			_ = machine.DeadStates

		with self.assertRaises(StateMachineError):
			_ = machine.UnassignedOutputs

		machine.Analyze()

		self.assertTupleEqual((), machine.UnassignedOutputs)

	def test_Reset_AddAction_Transition(self) -> None:
		"""Adding a Mealy action to a transition of the statemachine resets the results."""
		machine = StateMachine(outputs=["ack"])
		idle =    State("idle", initial=True, parent=machine)
		start =   Transition(idle, idle)
		machine.Analyze()

		self.assertTupleEqual(("ack", ), machine.UnassignedOutputs)

		AssignmentAction("ack", "'1'", parent=start)

		with self.assertRaises(StateMachineError):
			_ = machine.UnreachableStates

		with self.assertRaises(StateMachineError):
			_ = machine.DeadStates

		with self.assertRaises(StateMachineError):
			_ = machine.UnassignedOutputs

		machine.Analyze()

		self.assertTupleEqual((), machine.UnassignedOutputs)

	def test_Reset_AddOnEntryAction(self) -> None:
		"""Adding an entry action to a state of the statemachine resets the results."""
		machine = StateMachine(outputs=["clear"])
		idle =    State("idle", initial=True, parent=machine)
		machine.Analyze()

		idle.AddOnEntryAction(AssignmentAction("clear", "'1'"))

		with self.assertRaises(StateMachineError):
			_ = machine.UnreachableStates

		with self.assertRaises(StateMachineError):
			_ = machine.DeadStates

		with self.assertRaises(StateMachineError):
			_ = machine.UnassignedOutputs

		machine.Analyze()

		self.assertTupleEqual((), machine.UnassignedOutputs)

	def test_Reset_AddOnExitAction(self) -> None:
		"""Adding an exit action to a state of the statemachine resets the results."""
		machine = StateMachine(outputs=["start"])
		idle =    State("idle", initial=True, parent=machine)
		machine.Analyze()

		idle.AddOnExitAction(AssignmentAction("start", "'1'"))

		with self.assertRaises(StateMachineError):
			_ = machine.UnreachableStates

		with self.assertRaises(StateMachineError):
			_ = machine.DeadStates

		with self.assertRaises(StateMachineError):
			_ = machine.UnassignedOutputs

		machine.Analyze()

		self.assertTupleEqual((), machine.UnassignedOutputs)

	def test_AddAction_NoStateMachine(self) -> None:
		"""An action added to a state of no statemachine is counted, when the statemachine adds the state."""
		machine = StateMachine(outputs=["busy"])
		State("idle", initial=True, parent=machine)
		machine.Analyze()

		busy = State("busy")
		busy.AddAction(AssignmentAction("busy", "'1'"))

		self.assertTupleEqual(("busy", ), machine.UnassignedOutputs)

		machine.AddState(busy)
		machine.Analyze()

		self.assertTupleEqual((), machine.UnassignedOutputs)



class Nesting(Testcase):
	def test_StateMachine(self) -> None:
		machine = StateMachine()
		state =   State("idle")

		self.assertIsNone(machine.Parent)
		self.assertIs(machine, machine.Root)
		self.assertIsNone(state.NestedStateMachine)
		self.assertFalse(state.HasNestedStateMachine)

	def test_Parent(self) -> None:
		machine = StateMachine()
		busy =    State("busy", parent=machine)
		inner =   StateMachine("inner", parent=busy)

		self.assertIs(busy, inner.Parent)
		self.assertIs(machine, inner.Root)
		self.assertIs(inner, busy.NestedStateMachine)
		self.assertTrue(busy.HasNestedStateMachine)

	def test_StateMachineParameter(self) -> None:
		inner = StateMachine("inner")
		busy =  State("busy", stateMachine=inner)

		self.assertIs(busy, inner.Parent)
		self.assertIs(inner, inner.Root)
		self.assertIs(inner, busy.NestedStateMachine)

	def test_AddStateMachine(self) -> None:
		machine = StateMachine()
		busy =    State("busy", parent=machine)
		inner =   StateMachine()

		self.assertIs(inner, busy.AddStateMachine(inner))
		self.assertIs(busy, inner.Parent)
		self.assertIs(machine, inner.Root)

	def test_Root(self) -> None:
		"""Built bottom-up, every nested statemachine gets the topmost statemachine as root."""
		bottom = StateMachine("bottom")
		middle = StateMachine("middle", states=[State("fetch", stateMachine=bottom)])
		busy =   State("busy", stateMachine=middle)

		self.assertIs(middle, bottom.Root)
		self.assertIs(middle, middle.Root)

		machine = StateMachine("top", states=[busy])

		self.assertIs(machine, machine.Root)
		self.assertIs(machine, middle.Root)
		self.assertIs(machine, bottom.Root)

	def test_Root_NestedLast(self) -> None:
		"""Built top-down, a statemachine nested last passes the root on to its nested statemachines."""
		machine = StateMachine("top")
		busy =    State("busy", parent=machine)
		middle =  StateMachine("middle")
		fetch =   State("fetch", parent=middle)
		bottom =  StateMachine("bottom", parent=fetch)

		self.assertIs(middle, bottom.Root)

		busy.AddStateMachine(middle)

		self.assertIs(machine, middle.Root)
		self.assertIs(machine, bottom.Root)

	def test_StateIDs(self) -> None:
		"""State IDs are unique per statemachine; a nested statemachine may reuse an ID."""
		machine =   StateMachine()
		outerIdle = State("idle", parent=machine)
		busy =      State("busy", parent=machine)
		inner =     StateMachine(parent=busy)
		innerIdle = State("idle", parent=inner)

		self.assertIs(outerIdle, machine.GetState("idle"))
		self.assertIs(innerIdle, inner.GetState("idle"))
		self.assertFalse(inner.ContainsState("busy"))

	def test_ParentCheck(self) -> None:
		with self.assertRaises(TypeError) as context:
			StateMachine(parent=StateMachine())

		self.assertEqual("Parameter 'parent' is not of type 'State'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.StateMachine.StateMachine'."], context.exception.__notes__)

	def test_StateMachineParameterCheck(self) -> None:
		with self.assertRaises(TypeError) as context:
			State("busy", stateMachine=1)

		self.assertEqual("Parameter 'stateMachine' is not of type 'StateMachine'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_AddStateMachine_Checks(self) -> None:
		busy = State("busy")

		with self.assertRaises(ValueError) as context:
			busy.AddStateMachine(None)

		self.assertEqual("Parameter 'stateMachine' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			busy.AddStateMachine(State("inner"))

		self.assertEqual("Parameter 'stateMachine' is not of type 'StateMachine'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.StateMachine.State'."], context.exception.__notes__)

	def test_AlreadyInStateMachine(self) -> None:
		inner = StateMachine(parent=State("other"))

		with self.assertRaises(AlreadyInStateMachineError) as context:
			State("busy", stateMachine=inner)

		self.assertEqual("Statemachine belongs to a state already.", str(context.exception))
		self.assertIs(inner, context.exception.Element)

	def test_DuplicateNestedStateMachine(self) -> None:
		busy = State("busy", stateMachine=StateMachine())

		with self.assertRaises(DuplicateNestedStateMachineError) as context:
			StateMachine(parent=busy)

		self.assertEqual("State 'busy' has a nested statemachine already.", str(context.exception))
		self.assertIs(busy, context.exception.State)

	def test_Cycle_AddStateMachine(self) -> None:
		"""A statemachine can't be nested in a state of its own or of a nested statemachine."""
		machine = StateMachine()
		idle =    State("idle", parent=machine)
		busy =    State("busy", parent=machine)
		inner =   StateMachine(parent=busy)
		fetch =   State("fetch", parent=inner)

		for state in (idle, fetch):
			with self.assertRaises(StateMachineCycleError) as context:
				state.AddStateMachine(machine)

			self.assertEqual(f"Statemachine can't be nested in its own state '{state.ID}'.", str(context.exception))
			self.assertListEqual(["A statemachine can't be nested in one of its own states."], context.exception.__notes__)
			self.assertIs(state, context.exception.State)

	def test_Cycle_AddState(self) -> None:
		"""A state can't be added to its own nested statemachine or to one nested in it."""
		inner = StateMachine()
		busy =  State("busy", stateMachine=inner)

		with self.assertRaises(StateMachineCycleError) as context:
			inner.AddState(busy)

		self.assertEqual("State 'busy' can't be added to its own nested statemachine.", str(context.exception))
		self.assertListEqual(
			["This statemachine is the state's nested statemachine or nested in it."],
			context.exception.__notes__
		)
		self.assertIs(busy, context.exception.State)

		bottom = StateMachine(parent=State("fetch", parent=inner))
		with self.assertRaises(StateMachineCycleError):
			bottom.AddState(busy)

	def test_Transition_CrossLevel(self) -> None:
		"""The transitions of a statemachine connect its own states, not those of a nested statemachine."""
		machine = StateMachine()
		idle =    State("idle", parent=machine)
		busy =    State("busy", parent=machine)
		inner =   StateMachine(parent=busy)
		fetch =   State("fetch", parent=inner)

		with self.assertRaises(NotInSameStateMachineError) as context:
			Transition(idle, fetch)

		self.assertEqual("Destination state 'fetch' isn't a state of this statemachine.", str(context.exception))
		self.assertIs(fetch, context.exception.State)

		with self.assertRaises(NotInSameStateMachineError) as context:
			Transition(fetch, idle)

		self.assertEqual("Destination state 'idle' isn't a state of this statemachine.", str(context.exception))

		with self.assertRaises(NotInSameStateMachineError) as context:
			Transition(idle, busy, parent=inner)

		self.assertEqual("Source state 'idle' isn't a state of this statemachine.", str(context.exception))
		self.assertTupleEqual((), machine.Transitions)
		self.assertTupleEqual((), inner.Transitions)

	def test_Validate(self) -> None:
		"""Validate() checks the nested statemachines too, but computes nothing."""
		machine = StateMachine()
		busy =    State("busy", initial=True, parent=machine)
		inner =   StateMachine(parent=busy)
		State("fetch", initial=True, parent=inner)
		machine.Validate()

		with self.assertRaises(NotAnalyzedError):
			_ = inner.UnreachableStates

	def test_Validate_NoInitialState(self) -> None:
		"""A nested statemachine without initial state raises; its note names the state containing it."""
		machine = StateMachine()
		busy =    State("busy", initial=True, parent=machine)
		inner =   StateMachine(parent=busy)
		State("fetch", parent=inner)

		with self.assertRaises(MissingInitialStateError) as context:
			machine.Validate()

		self.assertEqual("Statemachine has no initial state.", str(context.exception))
		self.assertListEqual(
			["Set it with 'InitialState' or create a state with 'initial=True'.", "Statemachine is nested in state 'busy'."],
			context.exception.__notes__
		)

	def test_Analyze(self) -> None:
		"""Analyze() computes the unreachable and dead states of each nested statemachine too."""
		machine = StateMachine()
		idle =    State("idle", initial=True, parent=machine)
		busy =    State("busy", parent=machine)
		inner =   StateMachine(parent=busy)
		fetch =   State("fetch", initial=True, parent=inner)
		lost =    State("lost", parent=inner)
		Transition(idle, busy)
		Transition(busy, idle)
		Transition(fetch, fetch)
		machine.Analyze()

		self.assertTupleEqual((), machine.UnreachableStates)
		self.assertTupleEqual((), machine.DeadStates)
		self.assertTupleEqual((lost, ), inner.UnreachableStates)
		self.assertTupleEqual((fetch, lost), inner.DeadStates)

	def test_Analyze_NoInitialState(self) -> None:
		"""A nested statemachine without initial state raises; the statemachines before it keep their results."""
		machine = StateMachine()
		busy =    State("busy", initial=True, parent=machine)
		inner =   StateMachine(parent=busy)
		State("fetch", parent=inner)

		with self.assertRaises(MissingInitialStateError) as context:
			machine.Analyze()

		self.assertEqual("Statemachine has no initial state.", str(context.exception))
		self.assertListEqual(
			["Set it with 'InitialState' or create a state with 'initial=True'.", "Statemachine is nested in state 'busy'."],
			context.exception.__notes__
		)
		self.assertTupleEqual((), machine.UnreachableStates)

		with self.assertRaises(NotAnalyzedError):
			_ = inner.UnreachableStates

	def test_InputsAndOutputs(self) -> None:
		"""A nested statemachine returns the inputs and outputs of its root."""
		machine = StateMachine(inputs=["start"], outputs=["busy"])
		busy =    State("busy", parent=machine)
		inner =   StateMachine(parent=busy)
		bottom =  StateMachine(parent=State("fetch", parent=inner))

		self.assertTupleEqual(("start", ), inner.Inputs)
		self.assertTupleEqual(("busy", ), inner.Outputs)
		self.assertTupleEqual(("start", ), bottom.Inputs)
		self.assertTupleEqual(("busy", ), bottom.Outputs)

		machine.AddOutput("ack")

		self.assertTupleEqual(("busy", "ack"), bottom.Outputs)

	def test_AddInput_Nested(self) -> None:
		inner = StateMachine(parent=State("busy", parent=StateMachine()))

		with self.assertRaises(NestedDeclarationError) as context:
			inner.AddInput("ready")

		self.assertEqual("Nested statemachine can't declare an input 'ready'.", str(context.exception))
		self.assertListEqual(["Declare it in the root statemachine."], context.exception.__notes__)
		self.assertIs(inner, context.exception.StateMachine)
		self.assertTupleEqual((), inner.Inputs)

	def test_AddOutput_Nested(self) -> None:
		inner = StateMachine(parent=State("busy", parent=StateMachine()))

		with self.assertRaises(NestedDeclarationError) as context:
			inner.AddOutput("read")

		self.assertEqual("Nested statemachine can't declare an output 'read'.", str(context.exception))
		self.assertListEqual(["Declare it in the root statemachine."], context.exception.__notes__)
		self.assertIs(inner, context.exception.StateMachine)
		self.assertTupleEqual((), inner.Outputs)

	def test_Declarations_Nested(self) -> None:
		"""A statemachine declaring inputs or outputs can't be nested, neither by 'parent', 'stateMachine' nor nesting."""
		busy = State("busy", parent=StateMachine())

		for inner in (StateMachine(inputs=["ready"]), StateMachine(outputs=["read"])):
			with self.assertRaises(NestedDeclarationError) as context:
				busy.AddStateMachine(inner)

			self.assertEqual("Statemachine to nest declares inputs or outputs.", str(context.exception))
			self.assertListEqual(["Declare them in the root statemachine."], context.exception.__notes__)
			self.assertIs(inner, context.exception.StateMachine)
			self.assertIsNone(inner.Parent)
			self.assertFalse(busy.HasNestedStateMachine)

		with self.assertRaises(NestedDeclarationError):
			StateMachine(outputs=["read"], parent=busy)

		with self.assertRaises(NestedDeclarationError):
			State("idle", stateMachine=StateMachine(inputs=["ready"]))


class GraphConversion(Testcase):
	def test_Empty(self) -> None:
		graph = StateMachine().ToGraph(groupKey="group")

		self.assertIsInstance(graph, Graph)
		self.assertIsNone(graph.Name)
		self.assertEqual(0, graph.VertexCount)
		self.assertEqual(0, graph.EdgeCount)
		self.assertIsNone(graph.EntryPoints)

	def test_NameAndKeyValuePairs(self) -> None:
		"""The graph is named like the statemachine and carries a copy of its key-value-pairs."""
		machine = StateMachine("controller", keyValuePairs={"clock": "clk"})
		graph =   machine.ToGraph(groupKey="group")

		graph["clock"] = "clock"

		self.assertEqual("controller", graph.Name)
		self.assertEqual("clock", graph["clock"])
		self.assertEqual("clk", machine["clock"])

	def test_Vertices(self) -> None:
		"""A vertex per state: the state as value, the path of state IDs as ID, no group."""
		machine = StateMachine()
		idle =    State("idle", keyValuePairs={"color": "red"}, parent=machine)
		busy =    State("busy", parent=machine)
		graph =   machine.ToGraph(groupKey="group")

		vertices = list(graph.IterateVertices())
		self.assertEqual(2, graph.VertexCount)
		self.assertListEqual([("idle", ), ("busy", )], [vertex.ID for vertex in vertices])
		self.assertIs(idle, vertices[0].Value)
		self.assertIs(busy, vertices[1].Value)
		self.assertIs(busy, graph.GetVertexByID(("busy", )).Value)
		for vertex in vertices:
			self.assertEqual(0, len(vertex))

	def test_Vertices_IDs(self) -> None:
		"""An ID of any hashable type is kept in the path."""
		machine = StateMachine()
		first =   State(1, parent=machine)
		graph =   machine.ToGraph(groupKey="group")

		self.assertIs(first, graph.GetVertexByID((1, )).Value)

	def test_Edges(self) -> None:
		"""An edge per transition in their order, the transition as value, also for a self-loop."""
		machine = StateMachine()
		idle =    State("idle", parent=machine)
		busy =    State("busy", parent=machine)
		start =   Transition(idle, busy, "start")
		done =    Transition(busy, idle, "done")
		wait =    Transition(busy, busy, implicit=True)
		graph =   machine.ToGraph(groupKey="group")

		edges = list(graph.IterateEdges())
		self.assertEqual(3, graph.EdgeCount)
		self.assertListEqual([start, done, wait], [edge.Value for edge in edges])
		self.assertIs(idle, edges[0].Source.Value)
		self.assertIs(busy, edges[0].Destination.Value)
		self.assertIs(busy, edges[1].Source.Value)
		self.assertIs(idle, edges[1].Destination.Value)
		self.assertIs(edges[2].Source, edges[2].Destination)
		self.assertIs(busy, edges[2].Source.Value)

	def test_EntryPoints(self) -> None:
		"""The initial state's vertex is the graph's entry point."""
		machine = StateMachine()
		idle =    State("idle", parent=machine)
		busy =    State("busy", initial=True, parent=machine)
		graph =   machine.ToGraph(groupKey="group")

		self.assertListEqual([busy], [vertex.Value for vertex in graph.EntryPoints])
		self.assertFalse(graph.GetVertexByID((idle.ID, )).IsEntryPoint)

	def test_Nested(self) -> None:
		"""Nested statemachines: paths as IDs, a reused ID, groups as text, entry points of every level."""
		controller = StateMachine("controller")
		idle =       State("Idle", initial=True, parent=controller)
		busy =       State("Busy", parent=controller)
		transfer =   StateMachine("transfer", parent=busy)
		address =    State("Address", initial=True, parent=transfer)
		data =       State("Data", parent=transfer)
		burst =      StateMachine("burst", parent=data)
		beat =       State("Beat", parent=burst)
		nestedIdle = State("Idle", parent=burst)
		Transition(idle,    busy)
		Transition(busy,    idle)
		Transition(address, data)
		Transition(beat,    nestedIdle)
		graph = controller.ToGraph(groupKey="group")

		vertices = list(graph.IterateVertices())
		self.assertListEqual(
			[
				("Idle", ), ("Busy", ), ("Busy", "Address"), ("Busy", "Data"), ("Busy", "Data", "Beat"),
				("Busy", "Data", "Idle")
			],
			[vertex.ID for vertex in vertices]
		)
		self.assertListEqual(
			[idle, busy, address, data, beat, nestedIdle],
			[vertex.Value for vertex in vertices]
		)
		self.assertListEqual(
			[None, None, "Busy", "Busy", "Busy/Data", "Busy/Data"],
			[vertex.get("group") for vertex in vertices]
		)
		self.assertListEqual([idle, address], [vertex.Value for vertex in graph.EntryPoints])

		edges = list(graph.IterateEdges())
		self.assertEqual(4, graph.EdgeCount)
		self.assertIs(beat, edges[3].Source.Value)
		self.assertIs(nestedIdle, edges[3].Destination.Value)

	def test_Nested_FromNestedStateMachine(self) -> None:
		"""A nested statemachine converts with paths starting at itself."""
		busy =     State("Busy", parent=StateMachine())
		transfer = StateMachine("transfer", parent=busy)
		address =  State("Address", parent=transfer)
		graph =    transfer.ToGraph(groupKey="group")

		self.assertEqual("transfer", graph.Name)
		self.assertIs(address, graph.GetVertexByID(("Address", )).Value)
		self.assertNotIn("group", graph.GetVertexByID(("Address", )))
		self.assertIsNone(graph.EntryPoints)

	def test_Nested_IDs(self) -> None:
		"""The group path is the text of the composite states' IDs."""
		machine = StateMachine()
		outer =   State(2, parent=machine)
		inner =   State(3, parent=StateMachine(parent=outer))
		State(4, parent=StateMachine(parent=inner))
		graph =   machine.ToGraph(groupKey="group")

		self.assertEqual("2", graph.GetVertexByID((2, 3))["group"])
		self.assertEqual("2/3", graph.GetVertexByID((2, 3, 4))["group"])

	def test_GroupKey_None(self) -> None:
		"""Without parameter 'groupKey', no vertex carries a group path."""
		machine = StateMachine()
		busy =    State("Busy", parent=machine)
		State("Address", parent=StateMachine(parent=busy))
		graph =   machine.ToGraph()

		self.assertEqual(0, len(graph.GetVertexByID(("Busy", "Address"))))

	def test_GroupKey_Caller(self) -> None:
		"""The group path is written under the key the caller names."""
		machine = StateMachine()
		busy =    State("Busy", parent=machine)
		State("Address", parent=StateMachine(parent=busy))
		graph =   machine.ToGraph(groupKey="region")

		self.assertEqual("Busy", graph.GetVertexByID(("Busy", "Address"))["region"])
		self.assertNotIn("group", graph.GetVertexByID(("Busy", "Address")))

	def test_GroupKey_Unhashable(self) -> None:
		with self.assertRaises(TypeError) as context:
			StateMachine().ToGraph(groupKey=["group"])

		self.assertEqual("Parameter 'groupKey' is not hashable.", str(context.exception))
		self.assertListEqual(["Got type 'list'."], context.exception.__notes__)

	def test_Layout(self) -> None:
		"""The key-value-pair 'group' gives a layered layout the groups of the nested statemachines."""
		controller = StateMachine("controller")
		busy =       State("Busy", initial=True, parent=controller)
		data =       State("Data", parent=StateMachine(parent=busy))
		State("Beat", parent=StateMachine(parent=data))

		layout = LayeredLayout(
			label=lambda vertex: vertex.Value.ID,
			group=lambda vertex: vertex.get("group")
		).Compute(controller.ToGraph(groupKey="group"))

		self.assertListEqual(["Busy", "Busy/Data"], [group.Path for group in layout.Groups])
