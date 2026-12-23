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
# Copyright 2017-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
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
This packages provides a data structure to describe statemachines.

A :class:`StateMachine` contains :class:`State` objects, identified by an ID, and the :class:`Transition` objects
between them. A state can carry a value and Moore actions, a transition a condition, a value and Mealy actions; an
:class:`AssignmentAction` assigns a value to a target, a :class:`ResetAction` resets the statemachine. Values and
conditions are of any type, e.g. text or an expression object; targets and assigned values are text. So a statemachine
is independent of the language it was written in or extracted from.

A statemachine declares its inputs and outputs, e.g. signal names or objects of a front end. Every element knows its
parent: a state and a transition belong to a statemachine, an action belongs to a state or a transition. Every element
can carry key-value-pairs.

.. hint::

   See :ref:`high-level help <STRUCT/StateMachine>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Graph`
      |rarr| The graph data structure a statemachine is a special case of.
"""
from __future__            import annotations

from typing                import Any, ClassVar, Generator, Hashable, Iterable, Mapping, Optional as Nullable

from pyTooling.Common      import getFullyQualifiedName
from pyTooling.DataModel   import KeyValuePairsMixin, Predicate
from pyTooling.Decorators  import export, readonly
from pyTooling.Exceptions  import AlreadyInHierarchyError, DuplicateElementError, ElementNotFoundError, \
                                  NotInSameHierarchyError, ToolingException
from pyTooling.MetaClasses import ExtendedType, abstractclass


@export
class StateMachineError(ToolingException):
	"""Base-exception of all exceptions raised by :mod:`pyTooling.StateMachine`."""


@export
class DuplicateStateError(StateMachineError, DuplicateElementError):
	"""The exception is raised when a statemachine contains a state of the same ID already."""

	_stateID: Hashable  #: ID of the state that already exists in the statemachine.

	def __init__(self, message: str, /, *, stateID: Hashable) -> None:
		"""
		Initializes the exception with the state ID that is already taken.

		:param message: The exception's message.
		:param stateID: The state ID that already exists.
		"""
		super().__init__(message)
		self._stateID = stateID

	@readonly
	def StateID(self) -> Hashable:
		"""
		Read-only property to access the state ID that already exists (:attr:`_stateID`).

		:returns: The duplicate state ID.
		"""
		return self._stateID


@export
class DuplicateInitialStateError(StateMachineError):
	"""The exception is raised when a statemachine gets a second initial state."""

	_initialState: _State  #: The statemachine's initial state.
	_state:        _State  #: The state, which should become a second initial state.

	def __init__(self, message: str, /, *, initialState: _State, state: _State) -> None:
		"""
		Initializes the exception with the initial state and the second one.

		:param message:      The exception's message.
		:param initialState: The statemachine's initial state.
		:param state:        The state, which should become a second initial state.
		"""
		super().__init__(message)
		self._initialState = initialState
		self._state =        state

	@readonly
	def InitialState(self) -> _State:
		"""
		Read-only property to access the statemachine's initial state (:attr:`_initialState`).

		:returns: The initial state.
		"""
		return self._initialState

	@readonly
	def State(self) -> _State:
		"""
		Read-only property to access the state, which should become a second initial state (:attr:`_state`).

		:returns: The second initial state.
		"""
		return self._state


@export
class DuplicateInputError(StateMachineError, DuplicateElementError):
	"""The exception is raised when a statemachine declares an input already."""

	_input: Hashable  #: The input, which the statemachine declares already.

	def __init__(self, message: str, /, *, input: Hashable) -> None:
		"""
		Initializes the exception with the input that is declared already.

		:param message: The exception's message.
		:param input:   The input that is declared already.
		"""
		super().__init__(message)
		self._input = input

	@readonly
	def Input(self) -> Hashable:
		"""
		Read-only property to access the input that is declared already (:attr:`_input`).

		:returns: The duplicate input.
		"""
		return self._input


@export
class DuplicateOutputError(StateMachineError, DuplicateElementError):
	"""The exception is raised when a statemachine declares an output already."""

	_output: Hashable  #: The output, which the statemachine declares already.

	def __init__(self, message: str, /, *, output: Hashable) -> None:
		"""
		Initializes the exception with the output that is declared already.

		:param message: The exception's message.
		:param output:  The output that is declared already.
		"""
		super().__init__(message)
		self._output = output

	@readonly
	def Output(self) -> Hashable:
		"""
		Read-only property to access the output that is declared already (:attr:`_output`).

		:returns: The duplicate output.
		"""
		return self._output


@export
class MissingInitialStateError(StateMachineError):
	"""The exception is raised when a statemachine needs an initial state, but has none."""


@export
class NotAnalyzedError(StateMachineError):
	"""The exception is raised when an analysis result of a statemachine is read before :meth:`StateMachine.Analyze`."""


@export
class StateNotFoundError(StateMachineError, ElementNotFoundError):
	"""The exception is raised when a state ID names no state of a statemachine."""

	_stateID: Hashable  #: ID of the state, which the statemachine doesn't contain.

	def __init__(self, message: str, /, *, stateID: Hashable) -> None:
		"""
		Initializes the exception with the state ID that names no state.

		:param message: The exception's message.
		:param stateID: The state ID that names no state of the statemachine.
		"""
		super().__init__(message)
		self._stateID = stateID

	@readonly
	def StateID(self) -> Hashable:
		"""
		Read-only property to access the state ID that names no state (:attr:`_stateID`).

		:returns: The state ID that wasn't found.
		"""
		return self._stateID


@export
class AlreadyInStateMachineError(StateMachineError, AlreadyInHierarchyError):
	"""The exception is raised when an element is given to an element of a statemachine, but belongs to one already."""

	_element: Element  #: The element, which belongs to another element already.

	def __init__(self, message: str, /, *, element: Element) -> None:
		"""
		Initializes the exception with the element that belongs to another element already.

		:param message: The exception's message.
		:param element: The element that belongs to another element already.
		"""
		super().__init__(message)
		self._element = element

	@readonly
	def Element(self) -> Element:
		"""
		Read-only property to access the element that belongs to another element already (:attr:`_element`).

		:returns: The element, which has a parent already.
		"""
		return self._element


@export
class NotInSameStateMachineError(StateMachineError, NotInSameHierarchyError):
	"""The exception is raised when a state is used with a statemachine, but the state belongs to none or another one."""

	_state: _State  #: The state, which isn't a state of the statemachine.

	def __init__(self, message: str, /, *, state: _State) -> None:
		"""
		Initializes the exception with the state that isn't a state of the statemachine.

		:param message: The exception's message.
		:param state:   The state that isn't a state of the statemachine.
		"""
		super().__init__(message)
		self._state = state

	@readonly
	def State(self) -> _State:
		"""
		Read-only property to access the state that isn't a state of the statemachine (:attr:`_state`).

		:returns: The state of another or no statemachine.
		"""
		return self._state


@export
@abstractclass
class Base(KeyValuePairsMixin, metaclass=ExtendedType, slots=True):
	"""
	Base-class for all elements of a statemachine diagram, adding a dictionary of arbitrary key-value-pairs to them.

	Every statemachine, state, transition and action can carry data attached by its user:
	:pycode:`state["color"] = "red"`. The element's dunder methods serve this dictionary.
	"""


@export
@abstractclass
class Element(Base):
	"""
	Base-class for all elements of a statemachine diagram, which have a parent.

	A state and a transition belong to a :class:`StateMachine`, an action to a :class:`State` or a :class:`Transition`.
	An element gets its parent, when the parent adds it.
	"""

	_PARENT_TYPE: ClassVar[tuple[type, ...]]  #: Types a parent must have.

	_parent: Nullable[Base]  #: Reference to the containing element.

	def __init__(self, *, keyValuePairs: Nullable[Mapping[Hashable, Any]] = None, parent: Nullable[Base] = None) -> None:
		"""
		Initializes an element of a statemachine diagram.

		The element is added to its parent by the deriving class, after it set its own fields.

		:param keyValuePairs: Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:        Optional, reference to the containing element. Default: ``None``.
		:raises TypeError:    If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:    If parameter 'parent' is not of a type this class declares in :attr:`_PARENT_TYPE`.
		"""
		super().__init__(keyValuePairs)

		if parent is not None and not isinstance(parent, self._PARENT_TYPE):
			typeNames = " or ".join(f"'{parentType.__name__}'" for parentType in self._PARENT_TYPE)
			ex =        TypeError(f"Parameter 'parent' is not of type {typeNames}.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
			raise ex

		self._parent = None

	@readonly
	def Parent(self) -> Nullable[Base]:
		"""
		Read-only property to access the containing element (:attr:`_parent`).

		:returns: The containing element, or ``None`` while no element has added it.
		"""
		return self._parent


@export
class StateMachine(Base):
	"""
	Represents a statemachine (graph) in a statemachine diagram (directed graph).

	A statemachine contains states with unique IDs and the transitions between its states. One of its states can be the
	initial state. A statemachine declares its inputs and outputs. :meth:`Validate` checks it's complete, :meth:`Analyze`
	computes the unreachable and dead states and the unassigned outputs; a change of the statemachine resets them.
	"""

	_name:              Nullable[str]                   #: Name of the statemachine.
	_states:            dict[Hashable, State]           #: States of the statemachine by ID, in the order they were added.
	_transitions:       list[Transition]                #: Transitions of the statemachine, in the order they were added.
	_initialState:      Nullable[State]                 #: The state the statemachine starts in.
	_unreachableStates: Nullable[tuple[State, ...]]     #: States no path from the initial state reaches, if computed.
	_deadStates:        Nullable[tuple[State, ...]]     #: States without a transition to another state, if computed.
	_inputs:            dict[Hashable, None]            #: Declared inputs as keys, in the order they were declared.
	_outputs:           dict[Hashable, None]            #: Declared outputs as keys, in the order they were declared.
	_unassignedOutputs: Nullable[tuple[Hashable, ...]]  #: Declared outputs no assignment action assigns, if computed.

	def __init__(
		self,
		name:          Nullable[str] = None,
		*,
		states:        Nullable[Iterable[State]] = None,
		transitions:   Nullable[Iterable[Transition]] = None,
		initialState:  Nullable[State] = None,
		inputs:        Nullable[Iterable[Hashable]] = None,
		outputs:       Nullable[Iterable[Hashable]] = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> None:
		"""
		Initializes a (finite) state machine (FSM).

		The states are added first, then the transitions between them; the initial state is one of the given states, or
		the state created with ``initial=True``.

		:param name:                        Optional, name of the statemachine. Default: ``None``.
		:param states:                      Optional, states of the statemachine. Default: ``None``.
		:param transitions:                 Optional, transitions between the given states. Default: ``None``.
		:param initialState:                Optional, the state the statemachine starts in. Default: ``None``.
		:param inputs:                      Optional, declared inputs of the statemachine. Default: ``None``.
		:param outputs:                     Optional, declared outputs of the statemachine. Default: ``None``.
		:param keyValuePairs:               Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:raises TypeError:                  If parameter 'name' is not of type :class:`str`.
		:raises ValueError:                 If parameter 'name' is empty.
		:raises TypeError:                  If parameter 'states' is not iterable.
		:raises ValueError:                 If an element of parameter 'states' is ``None``.
		:raises TypeError:                  If an element of parameter 'states' is not of type :class:`State`.
		:raises AlreadyInStateMachineError: If an element of parameter 'states' belongs to a statemachine already.
		:raises DuplicateStateError:        If an element of parameter 'states' has the ID of a state added before.
		:raises DuplicateInitialStateError: If a second element of parameter 'states' was created with ``initial=True``.
		:raises TypeError:                  If parameter 'transitions' is not iterable.
		:raises ValueError:                 If an element of parameter 'transitions' is ``None``.
		:raises TypeError:                  If an element of parameter 'transitions' is not of type :class:`Transition`.
		:raises AlreadyInStateMachineError: If an element of parameter 'transitions' belongs to a statemachine already.
		:raises NotInSameStateMachineError: If the source of an element of parameter 'transitions' isn't a state of this
		                                    statemachine.
		:raises NotInSameStateMachineError: If the destination of an element of parameter 'transitions' isn't a state of
		                                    this statemachine.
		:raises TypeError:                  If parameter 'initialState' is not of type :class:`State`.
		:raises NotInSameStateMachineError: If parameter 'initialState' isn't a state of this statemachine. |br|
		                                    Pass it in parameter 'states' too.
		:raises DuplicateInitialStateError: If parameter 'initialState' is given, while an element of parameter 'states'
		                                    was created with ``initial=True``. |br|
		                                    Pass parameter 'initialState' or create a state with 'initial=True', not both.
		:raises TypeError:                  If parameter 'inputs' is not iterable.
		:raises ValueError:                 If an element of parameter 'inputs' is ``None``.
		:raises TypeError:                  If an element of parameter 'inputs' is not hashable.
		:raises DuplicateInputError:        If an element of parameter 'inputs' equals an input declared before.
		:raises TypeError:                  If parameter 'outputs' is not iterable.
		:raises ValueError:                 If an element of parameter 'outputs' is ``None``.
		:raises TypeError:                  If an element of parameter 'outputs' is not hashable.
		:raises DuplicateOutputError:       If an element of parameter 'outputs' equals an output declared before.
		:raises TypeError:                  If parameter 'keyValuePairs' is not a mapping.
		"""
		super().__init__(keyValuePairs)

		if name is not None:
			if not isinstance(name, str):
				ex = TypeError("Parameter 'name' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
				raise ex
			elif name == "":
				raise ValueError("Parameter 'name' is empty.")

		self._name =              name
		self._states =            {}
		self._transitions =       []
		self._initialState =      None
		self._unreachableStates = None
		self._deadStates =        None
		self._inputs =            {}
		self._outputs =           {}
		self._unassignedOutputs = None

		if states is not None:
			if not isinstance(states, Iterable):
				ex = TypeError("Parameter 'states' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(states)}'.")
				raise ex

			for state in states:
				self.AddState(state)

		if transitions is not None:
			if not isinstance(transitions, Iterable):
				ex = TypeError("Parameter 'transitions' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(transitions)}'.")
				raise ex

			for transition in transitions:
				self.AddTransition(transition)

		if initialState is not None:
			if not isinstance(initialState, State):
				ex = TypeError("Parameter 'initialState' is not of type 'State'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(initialState)}'.")
				raise ex
			elif initialState._parent is not self:
				ex = NotInSameStateMachineError(
					f"State '{initialState._id}' isn't a state of this statemachine.",
					state=initialState
				)
				ex.add_note("Pass it in parameter 'states' too.")
				raise ex
			elif self._initialState is not None and self._initialState is not initialState:
				ex = DuplicateInitialStateError(
					f"Statemachine has an initial state '{self._initialState._id}' already.",
					initialState=self._initialState,
					state=initialState
				)
				ex.add_note("Pass parameter 'initialState' or create a state with 'initial=True', not both.")
				raise ex

			self._initialState = initialState

		if inputs is not None:
			if not isinstance(inputs, Iterable):
				ex = TypeError("Parameter 'inputs' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(inputs)}'.")
				raise ex

			for input in inputs:
				self.AddInput(input)

		if outputs is not None:
			if not isinstance(outputs, Iterable):
				ex = TypeError("Parameter 'outputs' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(outputs)}'.")
				raise ex

			for output in outputs:
				self.AddOutput(output)

	@readonly
	def Name(self) -> Nullable[str]:
		"""
		Read-only property to access the statemachine's name (:attr:`_name`).

		:returns: Name of the statemachine, or ``None`` if it has none.
		"""
		return self._name

	@property
	def InitialState(self) -> State:
		"""
		Property to access the state the statemachine starts in (:attr:`_initialState`).

		The assigned state must be a state of this statemachine; ``None`` unsets the initial state. A state created with
		``initial=True`` becomes the initial state, when the statemachine adds it. Use :attr:`HasInitialState` to check,
		if an initial state is set. Assigning resets the results of :meth:`Analyze`.

		:returns:                           The initial state.
		:raises TypeError:                  If the assigned value is not of type :class:`State`.
		:raises NotInSameStateMachineError: If the assigned state isn't a state of this statemachine. |br|
		                                    Add it with :meth:`AddState` first.
		:raises MissingInitialStateError:   If the statemachine has no initial state. |br|
		                                    Set it with :attr:`InitialState` or create a state with ``initial=True``.
		"""
		if self._initialState is None:
			ex = MissingInitialStateError("Statemachine has no initial state.")
			ex.add_note("Set it with 'InitialState' or create a state with 'initial=True'.")
			raise ex

		return self._initialState

	@InitialState.setter
	def InitialState(self, state: Nullable[State]) -> None:
		if state is not None:
			if not isinstance(state, State):
				ex = TypeError("Parameter 'state' is not of type 'State'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(state)}'.")
				raise ex
			elif state._parent is not self:
				ex = NotInSameStateMachineError(f"State '{state._id}' isn't a state of this statemachine.", state=state)
				ex.add_note("Add it with 'AddState' first.")
				raise ex

		self._initialState = state
		self._ResetAnalysis()

	@readonly
	def HasInitialState(self) -> bool:
		"""
		Read-only property to return whether the statemachine has an initial state (:attr:`_initialState`).

		:returns: ``True``, if an initial state is set.
		"""
		return self._initialState is not None

	@readonly
	def States(self) -> tuple[State, ...]:
		"""
		Read-only property to return the states (:attr:`_states`) as a tuple.

		:returns: Tuple of states, in the order they were added.
		"""
		return tuple(self._states.values())

	@readonly
	def StateCount(self) -> int:
		"""
		Read-only property to return the number of states in this statemachine.

		:returns: The number of states.
		"""
		return len(self._states)

	@readonly
	def Transitions(self) -> tuple[Transition, ...]:
		"""
		Read-only property to return the transitions (:attr:`_transitions`) as a tuple.

		:returns: Tuple of transitions, in the order they were added.
		"""
		return tuple(self._transitions)

	@readonly
	def TransitionCount(self) -> int:
		"""
		Read-only property to return the number of transitions in this statemachine.

		:returns: The number of transitions.
		"""
		return len(self._transitions)

	def ContainsState(self, id: Hashable) -> bool:
		"""
		Check if this statemachine contains a state with that ID.

		:param id:          ID of the state.
		:returns:           ``True``, if the statemachine contains a state with that ID.
		:raises ValueError: If parameter 'id' is None.
		:raises TypeError:  If parameter 'id' is not hashable.
		"""
		if id is None:
			raise ValueError("Parameter 'id' is None.")
		elif not isinstance(id, Hashable):
			ex = TypeError("Parameter 'id' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(id)}'.")
			raise ex

		return id in self._states

	def GetState(self, id: Hashable) -> State:
		"""
		Return the state with that ID.

		:param id:                  ID of the state.
		:returns:                   The state with that ID.
		:raises ValueError:         If parameter 'id' is None.
		:raises TypeError:          If parameter 'id' is not hashable.
		:raises StateNotFoundError: If the statemachine contains no state with that ID. |br|
		                            Add it with :meth:`AddState`.
		"""
		if id is None:
			raise ValueError("Parameter 'id' is None.")
		elif not isinstance(id, Hashable):
			ex = TypeError("Parameter 'id' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(id)}'.")
			raise ex

		try:
			return self._states[id]
		except KeyError as cause:
			ex = StateNotFoundError(f"Statemachine contains no state '{id}'.", stateID=id)
			ex.add_note("Add it with 'AddState'.")
			raise ex from cause

	def AddState(self, state: State) -> State:
		"""
		Add a state to the statemachine.

		A state created with ``initial=True`` becomes the initial state. Adding resets the results of :meth:`Analyze`.

		:param state:                       State to add.
		:returns:                           The added state.
		:raises ValueError:                 If parameter 'state' is None.
		:raises TypeError:                  If parameter 'state' is not of type :class:`State`.
		:raises AlreadyInStateMachineError: If parameter 'state' belongs to a statemachine already.
		:raises DuplicateStateError:        If the statemachine contains a state of the same ID already.
		:raises DuplicateInitialStateError: If parameter 'state' was created with ``initial=True``, while the statemachine
		                                    has an initial state. |br|
		                                    Unset it with :pycode:`InitialState = None` first.
		"""
		if state is None:
			raise ValueError("Parameter 'state' is None.")
		elif not isinstance(state, State):
			ex = TypeError("Parameter 'state' is not of type 'State'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(state)}'.")
			raise ex
		elif state._parent is not None:
			raise AlreadyInStateMachineError(f"State '{state._id}' belongs to a statemachine already.", element=state)
		elif state._id in self._states:
			raise DuplicateStateError(f"Statemachine contains a state '{state._id}' already.", stateID=state._id)
		elif state._initial and self._initialState is not None:
			ex = DuplicateInitialStateError(
				f"Statemachine has an initial state '{self._initialState._id}' already.",
				initialState=self._initialState,
				state=state
			)
			ex.add_note("Unset it with 'InitialState = None' first.")
			raise ex

		self._states[state._id] = state
		state._parent =           self
		self._ResetAnalysis()

		if state._initial:
			self._initialState = state

		return state

	def AddTransition(self, transition: Transition) -> Transition:
		"""
		Add a transition between two states of this statemachine.

		The transition is added to the outbound transitions of its source and to the inbound transitions of its
		destination. Adding resets the results of :meth:`Analyze`.

		:param transition:                  Transition to add.
		:returns:                           The added transition.
		:raises ValueError:                 If parameter 'transition' is None.
		:raises TypeError:                  If parameter 'transition' is not of type :class:`Transition`.
		:raises AlreadyInStateMachineError: If parameter 'transition' belongs to a statemachine already. |br|
		                                    A transition created between states of a statemachine belongs to it.
		:raises NotInSameStateMachineError: If the transition's source isn't a state of this statemachine. |br|
		                                    Add it with :meth:`AddState` first.
		:raises NotInSameStateMachineError: If the transition's destination isn't a state of this statemachine. |br|
		                                    Add it with :meth:`AddState` first.
		"""
		if transition is None:
			raise ValueError("Parameter 'transition' is None.")
		elif not isinstance(transition, Transition):
			ex = TypeError("Parameter 'transition' is not of type 'Transition'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(transition)}'.")
			raise ex
		elif transition._parent is not None:
			ex = AlreadyInStateMachineError("Transition belongs to a statemachine already.", element=transition)
			ex.add_note("A transition created between states of a statemachine belongs to it.")
			raise ex
		elif transition._source._parent is not self:
			ex = NotInSameStateMachineError(
				f"Source state '{transition._source._id}' isn't a state of this statemachine.",
				state=transition._source
			)
			ex.add_note("Add it with 'AddState' first.")
			raise ex
		elif transition._destination._parent is not self:
			ex = NotInSameStateMachineError(
				f"Destination state '{transition._destination._id}' isn't a state of this statemachine.",
				state=transition._destination
			)
			ex.add_note("Add it with 'AddState' first.")
			raise ex

		self._transitions.append(transition)
		transition._parent = self
		self._ResetAnalysis()
		transition._source._outboundTransitions.append(transition)
		transition._destination._inboundTransitions.append(transition)

		return transition

	def AddInput(self, input: Hashable) -> Hashable:
		"""
		Declare an input of the statemachine.

		An input is e.g. a signal name or an object of a front end, which the conditions of the transitions read.

		:param input:                The input to declare.
		:returns:                    The declared input.
		:raises ValueError:          If parameter 'input' is None.
		:raises TypeError:           If parameter 'input' is not hashable.
		:raises DuplicateInputError: If the statemachine declares this input already.
		"""
		if input is None:
			raise ValueError("Parameter 'input' is None.")
		elif not isinstance(input, Hashable):
			ex = TypeError("Parameter 'input' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(input)}'.")
			raise ex
		elif input in self._inputs:
			raise DuplicateInputError(f"Statemachine declares an input '{input}' already.", input=input)

		self._inputs[input] = None

		return input

	def AddOutput(self, output: Hashable) -> Hashable:
		"""
		Declare an output of the statemachine.

		An output is e.g. a signal name or an object of a front end, which the actions assign. Declaring resets the results
		of :meth:`Analyze`.

		:param output:                The output to declare.
		:returns:                     The declared output.
		:raises ValueError:           If parameter 'output' is None.
		:raises TypeError:            If parameter 'output' is not hashable.
		:raises DuplicateOutputError: If the statemachine declares this output already.
		"""
		if output is None:
			raise ValueError("Parameter 'output' is None.")
		elif not isinstance(output, Hashable):
			ex = TypeError("Parameter 'output' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(output)}'.")
			raise ex
		elif output in self._outputs:
			raise DuplicateOutputError(f"Statemachine declares an output '{output}' already.", output=output)

		self._outputs[output] = None
		self._ResetAnalysis()

		return output

	def IterateStates(self, predicate: Nullable[Predicate[State]] = None) -> Generator[State, None, None]:
		"""
		Iterate all or selected states of this statemachine.

		If parameter ``predicate`` is not None, the given filter function is used to skip states in the generator.

		:param predicate: Optional, filter function accepting any state and returning a boolean.
		:returns:         A generator to iterate the states, in the order they were added.
		"""
		if predicate is None:
			yield from self._states.values()

		else:
			for state in self._states.values():
				if predicate(state):
					yield state

	def IterateTransitions(self, predicate: Nullable[Predicate[Transition]] = None) -> Generator[Transition, None, None]:
		"""
		Iterate all or selected transitions of this statemachine.

		If parameter ``predicate`` is not None, the given filter function is used to skip transitions in the generator,
		e.g. :pycode:`lambda transition: not transition.IsImplicit` skips the implicit transitions.

		:param predicate: Optional, filter function accepting any transition and returning a boolean.
		:returns:         A generator to iterate the transitions, in the order they were added.
		"""
		if predicate is None:
			yield from self._transitions

		else:
			for transition in self._transitions:
				if predicate(transition):
					yield transition

	def Validate(self) -> None:
		"""
		Validate the statemachine: it's complete, if it has an initial state.

		:raises MissingInitialStateError: If the statemachine has no initial state. |br|
		                                  Set it with :attr:`InitialState` or create a state with ``initial=True``.
		"""
		if self._initialState is None:
			ex = MissingInitialStateError("Statemachine has no initial state.")
			ex.add_note("Set it with 'InitialState' or create a state with 'initial=True'.")
			raise ex

	def Analyze(self) -> None:
		"""
		Analyze the statemachine: compute its unreachable states, dead states and unassigned outputs.

		The results are :attr:`UnreachableStates`, :attr:`DeadStates` and :attr:`UnassignedOutputs`. Unreachable or dead
		states and unassigned outputs make a statemachine not optimal, but not invalid.

		:raises MissingInitialStateError: If the statemachine has no initial state to compute reachability from. |br|
		                                  Set it with :attr:`InitialState` or create a state with ``initial=True``.
		"""
		if self._initialState is None:
			ex = MissingInitialStateError("Statemachine has no initial state.")
			ex.add_note("Set it with 'InitialState' or create a state with 'initial=True'.")
			raise ex

		reached = {self._initialState}
		stack =   [self._initialState]
		while len(stack) > 0:
			for transition in stack.pop()._outboundTransitions:
				destination = transition._destination
				if destination not in reached:
					reached.add(destination)
					stack.append(destination)

		self._unreachableStates = tuple(state for state in self._states.values() if state not in reached)
		self._deadStates =        tuple(
			state for state in self._states.values()
			if all(transition._destination is state for transition in state._outboundTransitions)
		)

		assigned = {
			action._target for element in (*self._states.values(), *self._transitions) for action in element._actions
			if isinstance(action, AssignmentAction)
		}
		self._unassignedOutputs = tuple(output for output in self._outputs if output not in assigned)

	def _ResetAnalysis(self) -> None:
		"""
		Reset the results of :meth:`Analyze`, after the statemachine changed.
		"""
		self._unreachableStates = None
		self._deadStates =        None
		self._unassignedOutputs = None

	@readonly
	def Inputs(self) -> tuple[Hashable, ...]:
		"""
		Read-only property to return the declared inputs (:attr:`_inputs`) as a tuple.

		:returns: Tuple of inputs, in the order they were declared.
		"""
		return tuple(self._inputs)

	@readonly
	def Outputs(self) -> tuple[Hashable, ...]:
		"""
		Read-only property to return the declared outputs (:attr:`_outputs`) as a tuple.

		:returns: Tuple of outputs, in the order they were declared.
		"""
		return tuple(self._outputs)

	@readonly
	def UnreachableStates(self) -> tuple[State, ...]:
		"""
		Read-only property to access the states, which no path of transitions from the initial state reaches
		(:attr:`_unreachableStates`).

		:returns:                 Tuple of unreachable states, in the order they were added.
		:raises NotAnalyzedError: If the unreachable states aren't computed. |br|
		                          Compute them with :meth:`Analyze` first.
		"""
		if self._unreachableStates is None:
			ex = NotAnalyzedError("Unreachable states aren't computed.")
			ex.add_note("Compute them with 'Analyze' first.")
			raise ex

		return self._unreachableStates

	@readonly
	def DeadStates(self) -> tuple[State, ...]:
		"""
		Read-only property to access the states without a transition to another state (:attr:`_deadStates`).

		A statemachine reaching such a state stays in it.

		:returns:                 Tuple of dead states, in the order they were added.
		:raises NotAnalyzedError: If the dead states aren't computed. |br|
		                          Compute them with :meth:`Analyze` first.
		"""
		if self._deadStates is None:
			ex = NotAnalyzedError("Dead states aren't computed.")
			ex.add_note("Compute them with 'Analyze' first.")
			raise ex

		return self._deadStates

	@readonly
	def UnassignedOutputs(self) -> tuple[Hashable, ...]:
		"""
		Read-only property to access the declared outputs, which no assignment action assigns (:attr:`_unassignedOutputs`).

		The assignment actions of the states (Moore actions) and of the transitions (Mealy actions) are searched; outputs
		and targets are compared as dictionary keys.

		:returns:                 Tuple of unassigned outputs, in the order they were declared.
		:raises NotAnalyzedError: If the unassigned outputs aren't computed. |br|
		                          Compute them with :meth:`Analyze` first.
		"""
		if self._unassignedOutputs is None:
			ex = NotAnalyzedError("Unassigned outputs aren't computed.")
			ex.add_note("Compute them with 'Analyze' first.")
			raise ex

		return self._unassignedOutputs


@export
class ActionsMixin(metaclass=ExtendedType, mixin=True, expects=("_parent", )):
	"""
	Mixin-class for elements carrying actions: a state (Moore actions) and a transition (Mealy actions).

	The actions are kept in the order they were added. The host class provides the field ``_parent``: the statemachine
	the element belongs to, whose results of :meth:`StateMachine.Analyze` an added action resets.
	"""

	_actions: list[Action]  #: Actions of the element, in the order they were added.

	def __init__(self, actions: Nullable[Iterable[Action]] = None) -> None:
		"""
		Initializes the actions of an element.

		:param actions:                     Optional, actions of the element. Default: ``None``.
		:raises TypeError:                  If parameter 'actions' is not iterable.
		:raises ValueError:                 If an element of parameter 'actions' is ``None``.
		:raises TypeError:                  If an element of parameter 'actions' is not of type :class:`Action`.
		:raises AlreadyInStateMachineError: If an element of parameter 'actions' belongs to an element already.
		"""
		self._actions = []
		if actions is None:
			return
		elif not isinstance(actions, Iterable):
			ex = TypeError("Parameter 'actions' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(actions)}'.")
			raise ex

		for action in actions:
			self.AddAction(action)

	@readonly
	def Actions(self) -> tuple[Action, ...]:
		"""
		Read-only property to return the element's actions (:attr:`_actions`) as a tuple.

		:returns: Tuple of actions, in the order they were added.
		"""
		return tuple(self._actions)

	@readonly
	def ActionCount(self) -> int:
		"""
		Read-only property to return the number of actions of the element.

		:returns: The number of actions.
		"""
		return len(self._actions)

	def AddAction(self, action: Action) -> Action:
		"""
		Add an action, which is done after the actions the element has already.

		Adding resets the results of :meth:`StateMachine.Analyze` of the statemachine the element belongs to.

		:param action:                      The action to add.
		:returns:                           The added action.
		:raises ValueError:                 If parameter 'action' is None.
		:raises TypeError:                  If parameter 'action' is not of type :class:`Action`.
		:raises AlreadyInStateMachineError: If parameter 'action' belongs to an element already.
		"""
		if action is None:
			raise ValueError("Parameter 'action' is None.")
		elif not isinstance(action, Action):
			ex = TypeError("Parameter 'action' is not of type 'Action'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(action)}'.")
			raise ex
		elif action._parent is not None:
			raise AlreadyInStateMachineError(
				f"Action '{action.__class__.__name__}' belongs to an element already.",
				element=action
			)

		self._actions.append(action)
		action._parent = self

		if self._parent is not None:
			self._parent._ResetAnalysis()

		return action


@export
class State(Element, ActionsMixin):
	"""
	Represents a state (node/vertex) in a statemachine diagram (directed graph).

	A state has an ID, unique within its statemachine, an optional name for display, an optional value and Moore
	actions: the actions done while the statemachine is in this state.
	"""

	_PARENT_TYPE: ClassVar[tuple[type, ...]] = (StateMachine, )  #: A state is contained in a statemachine.

	_id:                  Hashable          #: ID of the state, unique within its statemachine.
	_name:                Nullable[str]     #: Name of the state for display.
	_value:               Any               #: Value of the state.
	_initial:             bool              #: ``True``, if the state becomes the initial state, when it's added.
	_inboundTransitions:  list[Transition]  #: List of inbound transitions.
	_outboundTransitions: list[Transition]  #: List of outbound transitions.

	def __init__(
		self,
		id:            Hashable,
		*,
		name:          Nullable[str] = None,
		value:         Any = None,
		initial:       bool = False,
		actions:       Nullable[Iterable[Action]] = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[StateMachine] = None
	) -> None:
		"""
		Initializes a state.

		The ID is e.g. an enumeration literal, the value e.g. a bit pattern like ``"0010"``.

		:param id:                          ID of the state, unique within its statemachine.
		:param name:                        Optional, name of the state for display. Default: ``None``.
		:param value:                       Optional, value of the state. Default: ``None``.
		:param initial:                     Optional, ``True``, if the state becomes the initial state of its
		                                    statemachine. Default: ``False``.
		:param actions:                     Optional, Moore actions of the state. Default: ``None``.
		:param keyValuePairs:               Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:                      Optional, statemachine the state is added to. Default: ``None``.
		:raises ValueError:                 If parameter 'id' is None.
		:raises TypeError:                  If parameter 'id' is not hashable.
		:raises TypeError:                  If parameter 'name' is not of type :class:`str`.
		:raises ValueError:                 If parameter 'name' is empty.
		:raises ValueError:                 If parameter 'initial' is None.
		:raises TypeError:                  If parameter 'initial' is not of type :class:`bool`.
		:raises DuplicateInitialStateError: If parameter 'initial' is ``True``, while parameter 'parent' has an initial
		                                    state. |br|
		                                    Unset it with :pycode:`InitialState = None` first.
		:raises TypeError:                  If parameter 'actions' is not iterable.
		:raises ValueError:                 If an element of parameter 'actions' is ``None``.
		:raises TypeError:                  If an element of parameter 'actions' is not of type :class:`Action`.
		:raises AlreadyInStateMachineError: If an element of parameter 'actions' belongs to an element already.
		:raises TypeError:                  If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:                  If parameter 'parent' is not of type :class:`StateMachine`.
		:raises DuplicateStateError:        If parameter 'parent' contains a state of the same ID already.
		"""
		super().__init__(keyValuePairs=keyValuePairs, parent=parent)
		ActionsMixin.__init__(self, actions)

		if id is None:
			raise ValueError("Parameter 'id' is None.")
		elif not isinstance(id, Hashable):
			ex = TypeError("Parameter 'id' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(id)}'.")
			raise ex

		if name is not None:
			if not isinstance(name, str):
				ex = TypeError("Parameter 'name' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
				raise ex
			elif name == "":
				raise ValueError("Parameter 'name' is empty.")

		if initial is None:
			raise ValueError("Parameter 'initial' is None.")
		elif not isinstance(initial, bool):
			ex = TypeError("Parameter 'initial' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(initial)}'.")
			raise ex

		self._id =                  id
		self._name =                name
		self._value =               value
		self._initial =             initial
		self._inboundTransitions =  []
		self._outboundTransitions = []

		if parent is not None:
			parent.AddState(self)

	@readonly
	def ID(self) -> Hashable:
		"""
		Read-only property to access the state's ID (:attr:`_id`).

		:returns: ID of the state, unique within its statemachine.
		"""
		return self._id

	@readonly
	def Name(self) -> Nullable[str]:
		"""
		Read-only property to access the state's name for display (:attr:`_name`).

		:returns: Name of the state, or ``None`` if it has none.
		"""
		return self._name

	@readonly
	def Value(self) -> Any:
		"""
		Read-only property to access the state's value (:attr:`_value`).

		:returns: Value of the state, or ``None`` if it has none.
		"""
		return self._value

	@readonly
	def InboundTransitions(self) -> tuple[Transition, ...]:
		"""
		Read-only property to return the inbound transitions (:attr:`_inboundTransitions`) as a tuple.

		:returns: Tuple of transitions ending in this state.
		"""
		return tuple(self._inboundTransitions)

	@readonly
	def OutboundTransitions(self) -> tuple[Transition, ...]:
		"""
		Read-only property to return the outbound transitions (:attr:`_outboundTransitions`) as a tuple.

		:returns: Tuple of transitions starting in this state.
		"""
		return tuple(self._outboundTransitions)


_State = State
"""Module alias of :class:`State`, for annotations in classes with a property ``State``."""


@export
class Transition(Element, ActionsMixin):
	"""
	Represents a transition (edge) in a statemachine diagram (directed graph).

	A transition has a condition, an optional value and Mealy actions: the actions done, when the statemachine takes the
	transition. An implicit transition stands for staying in a state, because nothing assigns another one.
	"""

	_PARENT_TYPE: ClassVar[tuple[type, ...]] = (StateMachine, )  #: A transition is contained in a statemachine.

	_source:      State  #: Source state.
	_destination: State  #: Destination state.
	_condition:   Any    #: Condition of the transition.
	_implicit:    bool   #: ``True`` for an implicit transition.
	_value:       Any    #: Value of the transition.

	def __init__(
		self,
		source:        State,
		destination:   State,
		condition:     Any = None,
		*,
		actions:       Nullable[Iterable[Action]] = None,
		implicit:      bool = False,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[StateMachine] = None
	) -> None:
		"""
		Initializes a transition.

		The condition is e.g. text like ``"start = '1'"`` or an expression object. Without parameter ``parent``, the
		transition is added to the statemachine of its source state, if the source state belongs to one.

		:param source:                      Source state of a transition.
		:param destination:                 Destination state of a transition.
		:param condition:                   Optional, condition of the transition. ``None`` means always. Default:
		                                    ``None``.
		:param actions:                     Optional, Mealy actions of the transition. Default: ``None``.
		:param implicit:                    Optional, ``True`` for an implicit transition. Default: ``False``.
		:param value:                       Optional, value of the transition. Default: ``None``.
		:param keyValuePairs:               Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:                      Optional, statemachine the transition is added to. Default: the statemachine
		                                    of the source state.
		:raises ValueError:                 If parameter 'source' is None.
		:raises TypeError:                  If parameter 'source' is not of type :class:`State`.
		:raises ValueError:                 If parameter 'destination' is None.
		:raises TypeError:                  If parameter 'destination' is not of type :class:`State`.
		:raises TypeError:                  If parameter 'actions' is not iterable.
		:raises ValueError:                 If an element of parameter 'actions' is ``None``.
		:raises TypeError:                  If an element of parameter 'actions' is not of type :class:`Action`.
		:raises AlreadyInStateMachineError: If an element of parameter 'actions' belongs to an element already.
		:raises ValueError:                 If parameter 'implicit' is None.
		:raises TypeError:                  If parameter 'implicit' is not of type :class:`bool`.
		:raises TypeError:                  If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:                  If parameter 'parent' is not of type :class:`StateMachine`.
		:raises NotInSameStateMachineError: If parameter 'parent' doesn't contain the source state.
		:raises NotInSameStateMachineError: If parameter 'parent', or else the source state's statemachine, doesn't
		                                    contain the destination state.
		"""
		super().__init__(keyValuePairs=keyValuePairs, parent=parent)
		ActionsMixin.__init__(self, actions)

		for parameterName, state in (
			("source",      source),
			("destination", destination)
		):
			if state is None:
				raise ValueError(f"Parameter '{parameterName}' is None.")
			elif not isinstance(state, State):
				ex = TypeError(f"Parameter '{parameterName}' is not of type 'State'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(state)}'.")
				raise ex

		if implicit is None:
			raise ValueError("Parameter 'implicit' is None.")
		elif not isinstance(implicit, bool):
			ex = TypeError("Parameter 'implicit' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(implicit)}'.")
			raise ex

		self._source =      source
		self._destination = destination
		self._condition =   condition
		self._implicit =    implicit
		self._value =       value

		statemachine = source._parent if parent is None else parent
		if statemachine is not None:
			statemachine.AddTransition(self)

	@readonly
	def Source(self) -> State:
		"""
		Read-only property to access the source state (:attr:`_source`).

		:returns: The state the transition starts in.
		"""
		return self._source

	@readonly
	def Destination(self) -> State:
		"""
		Read-only property to access the destination state (:attr:`_destination`).

		:returns: The state the transition ends in.
		"""
		return self._destination

	@readonly
	def Condition(self) -> Any:
		"""
		Read-only property to access the transition's condition (:attr:`_condition`).

		:returns: Condition of the transition, or ``None`` if it's always taken.
		"""
		return self._condition

	@readonly
	def Value(self) -> Any:
		"""
		Read-only property to access the transition's value (:attr:`_value`).

		:returns: Value of the transition, or ``None`` if it has none.
		"""
		return self._value

	@readonly
	def IsImplicit(self) -> bool:
		"""
		Read-only property to access whether the transition is implicit (:attr:`_implicit`).

		:returns: ``True``, if the transition stands for staying in a state, because nothing assigns another one.
		"""
		return self._implicit

	@readonly
	def IsSelfLoop(self) -> bool:
		"""
		Read-only property to return whether the transition starts and ends in the same state.

		:returns: ``True``, if source and destination are the same state.
		"""
		return self._source is self._destination


@export
@abstractclass
class Action(Element):
	"""
	Represents the base-class of all actions of a state (Moore action) or a transition (Mealy action).

	A state without actions and a transition without actions do nothing (no-op). A change of state isn't an action: it's
	the transition to its destination.

	.. seealso::

	   :class:`~pyTooling.StateMachine.AssignmentAction`
	      |rarr| An action assigning a value to a target.
	   :class:`~pyTooling.StateMachine.ResetAction`
	      |rarr| An action resetting the statemachine.
	"""

	_PARENT_TYPE: ClassVar[tuple[type, ...]] = (State, Transition)  #: An action belongs to a state or a transition.


@export
class AssignmentAction(Action):
	"""
	Represents an action assigning a value to a target.

	The target is e.g. an output. Target and value are text, e.g. a signal name like ``"busy"`` and an expression like
	``"'1'"``; a composite target is text too, e.g. ``"(a, b)"``. Two assignment actions are equal, if their targets and
	values are equal.
	"""

	_target: str  #: Target of the assignment.
	_value:  str  #: Assigned value.

	def __init__(
		self,
		target:        str,
		value:         str,
		*,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[State | Transition] = None
	) -> None:
		"""
		Initializes an assignment action.

		:param target:        Target of the assignment.
		:param value:         Assigned value.
		:param keyValuePairs: Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:        Optional, state or transition the action is added to. Default: ``None``.
		:raises ValueError:   If parameter 'target' is None.
		:raises TypeError:    If parameter 'target' is not of type :class:`str`.
		:raises ValueError:   If parameter 'target' is empty.
		:raises ValueError:   If parameter 'value' is None.
		:raises TypeError:    If parameter 'value' is not of type :class:`str`.
		:raises ValueError:   If parameter 'value' is empty.
		:raises TypeError:    If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:    If parameter 'parent' is not of type :class:`State` or :class:`Transition`.
		"""
		super().__init__(keyValuePairs=keyValuePairs, parent=parent)

		for parameterName, text in (
			("target", target),
			("value",  value)
		):
			if text is None:
				raise ValueError(f"Parameter '{parameterName}' is None.")
			elif not isinstance(text, str):
				ex = TypeError(f"Parameter '{parameterName}' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(text)}'.")
				raise ex
			elif text == "":
				raise ValueError(f"Parameter '{parameterName}' is empty.")

		self._target = target
		self._value =  value

		if parent is not None:
			parent.AddAction(self)

	@readonly
	def Target(self) -> str:
		"""
		Read-only property to access the target of the assignment (:attr:`_target`).

		:returns: Target of the assignment.
		"""
		return self._target

	@readonly
	def Value(self) -> str:
		"""
		Read-only property to access the assigned value (:attr:`_value`).

		:returns: Assigned value.
		"""
		return self._value

	def __eq__(self, other: Action) -> bool:
		"""
		Compare two actions: assignment actions by target and value.

		:param other:      Second action to compare with.
		:returns:          ``True``, if the other action is an assignment action with equal target and value.
		:raises TypeError: If parameter 'other' is not of type :class:`Action`.
		"""
		if not isinstance(other, Action):
			ex = TypeError("Second operand is not supported by == operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: Action")
			raise ex
		elif not isinstance(other, AssignmentAction):
			return False

		return self._target == other._target and self._value == other._value

	def __hash__(self) -> int:
		"""
		Return a hash value computed from target and value.

		:returns: Hash value of the action.
		"""
		return hash((self._target, self._value))


@export
class ResetAction(Action):
	"""
	Represents an action resetting the statemachine: the next state is its initial state.

	All reset actions are equal.
	"""

	def __init__(
		self,
		*,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[State | Transition] = None
	) -> None:
		"""
		Initializes a reset action.

		:param keyValuePairs: Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:        Optional, state or transition the action is added to. Default: ``None``.
		:raises TypeError:    If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:    If parameter 'parent' is not of type :class:`State` or :class:`Transition`.
		"""
		super().__init__(keyValuePairs=keyValuePairs, parent=parent)

		if parent is not None:
			parent.AddAction(self)

	def __eq__(self, other: Action) -> bool:
		"""
		Compare two actions: every reset action equals every other reset action.

		:param other:      Second action to compare with.
		:returns:          ``True``, if the other action is a reset action.
		:raises TypeError: If parameter 'other' is not of type :class:`Action`.
		"""
		if not isinstance(other, Action):
			ex = TypeError("Second operand is not supported by == operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: Action")
			raise ex

		return isinstance(other, ResetAction)

	def __hash__(self) -> int:
		"""
		Return a hash value shared by all reset actions.

		:returns: Hash value of the action.
		"""
		return hash(ResetAction)
