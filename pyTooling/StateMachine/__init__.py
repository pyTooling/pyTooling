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
between them. A state can carry a value, Moore actions, entry and exit actions, and a nested statemachine; a transition
a condition, a value and Mealy actions. An :class:`AssignmentAction` assigns a value to a target, a :class:`ResetAction`
resets the statemachine. Values and conditions are of any type, e.g. text or an expression object; targets are hashable
like the outputs they assign. So a statemachine is independent of the language it was written in or extracted from.

The root statemachine declares the inputs and outputs, e.g. signal names or objects of a front end. Every element knows
its parent: a state and a transition belong to a statemachine, an action belongs to a state or a transition, a nested
statemachine belongs to a state. Every element can carry key-value-pairs.

.. hint::

   See :ref:`high-level help <STRUCT/StateMachine>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Graph`
      |rarr| The graph data structure a statemachine is a special case of; :meth:`StateMachine.ToGraph` converts one.
"""
from __future__            import annotations

from typing                import Any, ClassVar, Generator, Hashable, Iterable, Mapping, Optional as Nullable

from pyTooling.Common      import getFullyQualifiedName
from pyTooling.DataModel   import KeyValuePairsMixin, Predicate
from pyTooling.Decorators  import export, readonly
from pyTooling.Exceptions  import AlreadyInHierarchyError, CycleError, DuplicateElementError, ElementNotFoundError, \
                                  NotInSameHierarchyError, ToolingException
from pyTooling.Graph       import Graph, Vertex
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

	_element: Base  #: The element, which belongs to another element already.

	def __init__(self, message: str, /, *, element: Base) -> None:
		"""
		Initializes the exception with the element that belongs to another element already.

		:param message: The exception's message.
		:param element: The element that belongs to another element already.
		"""
		super().__init__(message)
		self._element = element

	@readonly
	def Element(self) -> Base:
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
class DuplicateNestedStateMachineError(StateMachineError):
	"""The exception is raised when a state gets a second nested statemachine."""

	_state: _State  #: The state, which has a nested statemachine already.

	def __init__(self, message: str, /, *, state: _State) -> None:
		"""
		Initializes the exception with the state that has a nested statemachine already.

		:param message: The exception's message.
		:param state:   The state that has a nested statemachine already.
		"""
		super().__init__(message)
		self._state = state

	@readonly
	def State(self) -> _State:
		"""
		Read-only property to access the state that has a nested statemachine already (:attr:`_state`).

		:returns: The state with a nested statemachine.
		"""
		return self._state


@export
class NestedDeclarationError(StateMachineError):
	"""The exception is raised when a nested statemachine should declare inputs or outputs: only the root does."""

	_stateMachine: _StateMachine  #: The nested statemachine, or the statemachine to nest, which can't declare them.

	def __init__(self, message: str, /, *, stateMachine: _StateMachine) -> None:
		"""
		Initializes the exception with the nested statemachine, which can't declare inputs or outputs.

		:param message:      The exception's message.
		:param stateMachine: The nested statemachine, or the statemachine to nest.
		"""
		super().__init__(message)
		self._stateMachine = stateMachine

	@readonly
	def StateMachine(self) -> _StateMachine:
		"""
		Read-only property to access the nested statemachine, which can't declare inputs or outputs (:attr:`_stateMachine`).

		:returns: The nested statemachine, or the statemachine to nest.
		"""
		return self._stateMachine


@export
class StateMachineCycleError(StateMachineError, CycleError):
	"""The exception is raised when a statemachine would be nested in one of its own states."""

	_state: _State  #: The state, which belongs to the statemachine or to one of its nested statemachines.

	def __init__(self, message: str, /, *, state: _State) -> None:
		"""
		Initializes the exception with the state that would contain its own statemachine.

		:param message: The exception's message.
		:param state:   The state that would contain its own statemachine.
		"""
		super().__init__(message)
		self._state = state

	@readonly
	def State(self) -> _State:
		"""
		Read-only property to access the state that would contain its own statemachine (:attr:`_state`).

		:returns: The state closing the cycle.
		"""
		return self._state


@export
@abstractclass
class Base(KeyValuePairsMixin, metaclass=ExtendedType, slots=True):
	"""
	Base-class for all elements of a statemachine diagram, adding a parent and a dictionary of arbitrary key-value-pairs.

	A state and a transition belong to a :class:`StateMachine`, an action to a :class:`State` or a :class:`Transition`,
	a nested statemachine to a state. An element gets its parent, when the parent adds it.

	Every statemachine, state, transition and action can carry data attached by its user:
	:pycode:`state["color"] = "red"`. The element's dunder methods serve this dictionary.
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

	A statemachine can be nested in a state of another statemachine, making it a composite state, whose region in UML
	terms is the nested statemachine. Its :attr:`Parent` is that state, and :attr:`Root` is the topmost statemachine. The
	states of a nested statemachine are its own, so their IDs are unique within it only.
	"""

	_root:              StateMachine                    #: The topmost statemachine; itself, if it isn't nested.
	_name:              Nullable[str]                   #: Name of the statemachine.
	_inputs:            dict[Hashable, None]            #: Declared inputs as keys, in the order they were declared.
	_outputs:           dict[Hashable, None]            #: Declared outputs as keys, in the order they were declared.
	_unassignedOutputs: Nullable[tuple[Hashable, ...]]  #: Declared outputs no assignment action assigns, if computed.
	_states:            dict[Hashable, State]           #: States of the statemachine by ID, in the order they were added.
	_transitions:       list[Transition]                #: Transitions of the statemachine, in the order they were added.
	_initialState:      Nullable[State]                 #: The state the statemachine starts in.
	_unreachableStates: Nullable[tuple[State, ...]]     #: States no path from the initial state reaches, if computed.
	_deadStates:        Nullable[tuple[State, ...]]     #: States without a transition to another state, if computed.

	def __init__(
		self,
		name:          Nullable[str] = None,
		*,
		inputs:        Nullable[Iterable[Hashable]] = None,
		outputs:       Nullable[Iterable[Hashable]] = None,
		states:        Nullable[Iterable[State]] = None,
		transitions:   Nullable[Iterable[Transition]] = None,
		initialState:  Nullable[State] = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[State] = None
	) -> None:
		"""
		Initializes a (finite) state machine (FSM).

		The inputs and outputs are declared first, then the states are added, then the transitions between them; the
		initial state is one of the given states, or the state created with ``initial=True``. With parameter ``parent``,
		the statemachine is nested in that state last.

		:param name:                              Optional, name of the statemachine. Default: ``None``.
		:param inputs:                            Optional, declared inputs of the statemachine. Default: ``None``.
		:param outputs:                           Optional, declared outputs of the statemachine. Default: ``None``.
		:param states:                            Optional, states of the statemachine. Default: ``None``.
		:param transitions:                       Optional, transitions between the given states. Default: ``None``.
		:param initialState:                      Optional, the state the statemachine starts in. Default: ``None``.
		:param keyValuePairs:                     Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:                            Optional, state the statemachine is nested in. Default: ``None``.
		:raises TypeError:                        If parameter 'name' is not of type :class:`str`.
		:raises ValueError:                       If parameter 'name' is empty.
		:raises TypeError:                        If parameter 'inputs' is not iterable.
		:raises ValueError:                       If an element of parameter 'inputs' is ``None``.
		:raises TypeError:                        If an element of parameter 'inputs' is not hashable.
		:raises DuplicateInputError:              If an element of parameter 'inputs' equals an input declared before.
		:raises TypeError:                        If parameter 'outputs' is not iterable.
		:raises ValueError:                       If an element of parameter 'outputs' is ``None``.
		:raises TypeError:                        If an element of parameter 'outputs' is not hashable.
		:raises DuplicateOutputError:             If an element of parameter 'outputs' equals an output declared
		                                          before.
		:raises TypeError:                        If parameter 'states' is not iterable.
		:raises ValueError:                       If an element of parameter 'states' is ``None``.
		:raises TypeError:                        If an element of parameter 'states' is not of type :class:`State`.
		:raises AlreadyInStateMachineError:       If an element of parameter 'states' belongs to a statemachine already.
		:raises DuplicateStateError:              If an element of parameter 'states' has the ID of a state added before.
		:raises DuplicateInitialStateError:       If a second element of parameter 'states' was created with
		                                          ``initial=True``.
		:raises TypeError:                        If parameter 'transitions' is not iterable.
		:raises ValueError:                       If an element of parameter 'transitions' is ``None``.
		:raises TypeError:                        If an element of parameter 'transitions' is not of type
		                                          :class:`Transition`.
		:raises AlreadyInStateMachineError:       If an element of parameter 'transitions' belongs to a statemachine
		                                          already.
		:raises NotInSameStateMachineError:       If the source of an element of parameter 'transitions' isn't a state of
		                                          this statemachine.
		:raises NotInSameStateMachineError:       If the destination of an element of parameter 'transitions' isn't a
		                                          state of this statemachine.
		:raises TypeError:                        If parameter 'initialState' is not of type :class:`State`.
		:raises NotInSameStateMachineError:       If parameter 'initialState' isn't a state of this statemachine. |br|
		                                          Pass it in parameter 'states' too.
		:raises DuplicateInitialStateError:       If parameter 'initialState' is given, while an element of parameter
		                                          'states' was created with ``initial=True``. |br|
		                                          Pass parameter 'initialState' or create a state with 'initial=True', not
		                                          both.
		:raises TypeError:                        If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:                        If parameter 'parent' is not of type :class:`State`.
		:raises DuplicateNestedStateMachineError: If parameter 'parent' has a nested statemachine already.
		:raises StateMachineCycleError:           If parameter 'parent' belongs to this statemachine or to one of its nested
		                                          statemachines.
		:raises NestedDeclarationError:           If parameter 'parent' is given with parameter 'inputs' or 'outputs'. |br|
		                                          Declare them in the root statemachine.
		"""
		super().__init__(keyValuePairs=keyValuePairs, parent=parent)

		if name is not None:
			if not isinstance(name, str):
				ex = TypeError("Parameter 'name' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
				raise ex
			elif name == "":
				raise ValueError("Parameter 'name' is empty.")

		self._root =              self
		self._name =              name
		self._inputs =            {}
		self._outputs =           {}
		self._unassignedOutputs = None
		self._states =            {}
		self._transitions =       []
		self._initialState =      None
		self._unreachableStates = None
		self._deadStates =        None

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

		if parent is not None:
			parent.AddStateMachine(self)

	@readonly
	def Root(self) -> StateMachine:
		"""
		Read-only property to access the topmost statemachine (:attr:`_root`).

		:returns: The topmost statemachine of the hierarchy; this statemachine, if no state of a statemachine contains it.
		"""
		return self._root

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

		:returns: A tuple containing the states, in the order they were added.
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

		:returns: A tuple containing the transitions, in the order they were added.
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

		A state created with ``initial=True`` becomes the initial state. A nested statemachine of the state joins the
		hierarchy of this statemachine. Adding resets the results of :meth:`Analyze`.

		:param state:                       State to add.
		:returns:                           The added state.
		:raises ValueError:                 If parameter 'state' is None.
		:raises TypeError:                  If parameter 'state' is not of type :class:`State`.
		:raises AlreadyInStateMachineError: If parameter 'state' belongs to a statemachine already.
		:raises DuplicateStateError:        If the statemachine contains a state of the same ID already.
		:raises DuplicateInitialStateError: If parameter 'state' was created with ``initial=True``, while the statemachine
		                                    has an initial state. |br|
		                                    Unset it with :pycode:`InitialState = None` first.
		:raises StateMachineCycleError:     If this statemachine is the nested statemachine of parameter 'state' or nested
		                                    in it.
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
		elif state._stateMachine is not None and self._root is state._stateMachine:
			ex = StateMachineCycleError(
				f"State '{state._id}' can't be added to its own nested statemachine.",
				state=state
			)
			ex.add_note("This statemachine is the state's nested statemachine or nested in it.")
			raise ex

		self._states[state._id] = state
		state._parent =           self
		self._ResetAnalysis()

		if state._initial:
			self._initialState = state

		if state._stateMachine is not None:
			state._stateMachine._SetRoot(self._root)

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

		:param input:                   The input to declare.
		:returns:                       The declared input.
		:raises ValueError:             If parameter 'input' is None.
		:raises TypeError:              If parameter 'input' is not hashable.
		:raises DuplicateInputError:    If the statemachine declares this input already.
		:raises NestedDeclarationError: If the statemachine is nested. |br|
		                                Declare it in the root statemachine.
		"""
		if input is None:
			raise ValueError("Parameter 'input' is None.")
		elif not isinstance(input, Hashable):
			ex = TypeError("Parameter 'input' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(input)}'.")
			raise ex
		elif input in self._inputs:
			raise DuplicateInputError(f"Statemachine declares an input '{input}' already.", input=input)
		elif self._parent is not None:
			ex = NestedDeclarationError(f"Nested statemachine can't declare an input '{input}'.", stateMachine=self)
			ex.add_note("Declare it in the root statemachine.")
			raise ex

		self._inputs[input] = None

		return input

	def AddOutput(self, output: Hashable) -> Hashable:
		"""
		Declare an output of the statemachine.

		An output is e.g. a signal name or an object of a front end, which the actions assign. Declaring resets the results
		of :meth:`Analyze`.

		:param output:                  The output to declare.
		:returns:                       The declared output.
		:raises ValueError:             If parameter 'output' is None.
		:raises TypeError:              If parameter 'output' is not hashable.
		:raises DuplicateOutputError:   If the statemachine declares this output already.
		:raises NestedDeclarationError: If the statemachine is nested. |br|
		                                Declare it in the root statemachine.
		"""
		if output is None:
			raise ValueError("Parameter 'output' is None.")
		elif not isinstance(output, Hashable):
			ex = TypeError("Parameter 'output' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(output)}'.")
			raise ex
		elif output in self._outputs:
			raise DuplicateOutputError(f"Statemachine declares an output '{output}' already.", output=output)
		elif self._parent is not None:
			ex = NestedDeclarationError(f"Nested statemachine can't declare an output '{output}'.", stateMachine=self)
			ex.add_note("Declare it in the root statemachine.")
			raise ex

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
		Validate the statemachine and its nested statemachines: each is complete, if it has an initial state.

		The statemachine is validated first, then its nested statemachines in the order of their states.

		:raises MissingInitialStateError: If the statemachine or one of its nested statemachines has no initial state. |br|
		                                  Set it with :attr:`InitialState` or create a state with ``initial=True``.
		"""
		if self._initialState is None:
			ex = MissingInitialStateError("Statemachine has no initial state.")
			ex.add_note("Set it with 'InitialState' or create a state with 'initial=True'.")
			if self._parent is not None:
				ex.add_note(f"Statemachine is nested in state '{self._parent._id}'.")
			raise ex

		for state in self._states.values():
			if state._stateMachine is not None:
				state._stateMachine.Validate()

	def Analyze(self) -> None:
		"""
		Analyze the statemachine and its nested statemachines.

		Each statemachine computes its own unreachable states (:attr:`UnreachableStates`) and dead states
		(:attr:`DeadStates`): the statemachine first, then its nested statemachines in the order of their states. The root
		statemachine computes the unassigned outputs (:attr:`UnassignedOutputs`) of the whole hierarchy. Unreachable or dead
		states and unassigned outputs make a statemachine not optimal, but not invalid.

		:raises MissingInitialStateError: If the statemachine or one of its nested statemachines has no initial state to
		                                  compute reachability from. |br|
		                                  Set it with :attr:`InitialState` or create a state with ``initial=True``.
		"""
		if self._initialState is None:
			ex = MissingInitialStateError("Statemachine has no initial state.")
			ex.add_note("Set it with 'InitialState' or create a state with 'initial=True'.")
			if self._parent is not None:
				ex.add_note(f"Statemachine is nested in state '{self._parent._id}'.")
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

		if self._root is self:
			assigned =      set()
			stateMachines = [self]
			while len(stateMachines) > 0:
				stateMachine = stateMachines.pop()
				for state in stateMachine._states.values():
					for action in (*state._onEntryActions, *state._actions, *state._onExitActions):
						if isinstance(action, AssignmentAction):
							assigned.add(action._target)

					if state._stateMachine is not None:
						stateMachines.append(state._stateMachine)

				for transition in stateMachine._transitions:
					for action in transition._actions:
						if isinstance(action, AssignmentAction):
							assigned.add(action._target)

			self._unassignedOutputs = tuple(output for output in self._outputs if output not in assigned)

		for state in self._states.values():
			if state._stateMachine is not None:
				state._stateMachine.Analyze()

	def _ResetAnalysis(self) -> None:
		"""
		Reset the results of :meth:`Analyze`, after the statemachine changed.

		The unassigned outputs are reset at the root statemachine, which computes them for the whole hierarchy.
		"""
		self._unreachableStates =       None
		self._deadStates =              None
		self._root._unassignedOutputs = None

	@readonly
	def Inputs(self) -> tuple[Hashable, ...]:
		"""
		Read-only property to return the declared inputs (:attr:`_inputs`) of the root statemachine as a tuple.

		Only the root statemachine (:attr:`Root`) declares inputs; a nested statemachine returns those of its root.

		:returns: A tuple containing the inputs, in the order they were declared.
		"""
		return tuple(self._root._inputs)

	@readonly
	def Outputs(self) -> tuple[Hashable, ...]:
		"""
		Read-only property to return the declared outputs (:attr:`_outputs`) of the root statemachine as a tuple.

		Only the root statemachine (:attr:`Root`) declares outputs; a nested statemachine returns those of its root.

		:returns: A tuple containing the outputs, in the order they were declared.
		"""
		return tuple(self._root._outputs)

	@readonly
	def UnreachableStates(self) -> tuple[State, ...]:
		"""
		Read-only property to access the states, which no path of transitions from the initial state reaches
		(:attr:`_unreachableStates`).

		:returns:                 A tuple containing the unreachable states, in the order they were added.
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

		:returns:                 A tuple containing the dead states, in the order they were added.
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

		The assignment actions of the states (entry, Moore and exit actions) and of the transitions (Mealy actions) of the
		root statemachine and of all nested statemachines are searched; outputs and targets are compared as dictionary
		keys. A nested statemachine returns those of its root.

		:returns:                 A tuple containing the unassigned outputs, in the order they were declared.
		:raises NotAnalyzedError: If the unassigned outputs aren't computed. |br|
		                          Compute them with :meth:`Analyze` first.
		"""
		if self._root._unassignedOutputs is None:
			ex = NotAnalyzedError("Unassigned outputs aren't computed.")
			ex.add_note("Compute them with 'Analyze' first.")
			raise ex

		return self._root._unassignedOutputs

	def ToGraph(self, groupKey: Nullable[Hashable] = None) -> Graph:
		"""
		Convert the statemachine and its nested statemachines into a :class:`~pyTooling.Graph.Graph`.

		Every state becomes a :class:`~pyTooling.Graph.Vertex` with the state as :attr:`~pyTooling.Graph.Vertex.Value`.
		Its :attr:`~pyTooling.Graph.Vertex.ID` is the path of state IDs from this statemachine to the state, a tuple: e.g.
		``("Idle", )`` for a state of this statemachine, ``("Busy", "Address")`` for a state of the statemachine nested in
		state ``Busy``. So :meth:`Graph.GetVertexByID <pyTooling.Graph.Graph.GetVertexByID>` finds a state's vertex, also
		if a nested statemachine reuses an ID. Every transition becomes an :class:`~pyTooling.Graph.Edge` from its source's
		vertex to its destination's vertex, with the transition as value. The vertices of a statemachine come before those
		of its nested statemachines, each in the order the states were added; the edges follow the order of the
		transitions.

		The states of a nested statemachine form a group for :mod:`pyTooling.Graph.Layout`: with parameter ``groupKey``,
		their vertices carry a key-value-pair under that key, the group's path, which are the IDs of the composite states
		as text, separated by slashes, e.g. ``"Busy"``. A vertex of this statemachine has none. A layout groups the
		vertices by :pycode:`LayeredLayout(group=lambda vertex: vertex.get("group"))` for ``groupKey="group"``; the frame
		of a nested statemachine is drawn beside its composite state.

		The graph carries a copy of the statemachine's key-value-pairs. The initial states of this statemachine and of the
		nested statemachines, as far as they are set, are the graph's entry points
		(:attr:`~pyTooling.Graph.BaseGraph.EntryPoints`), this statemachine's first; without any, the graph's entry points
		are unknown (``None``).

		:param groupKey:   Optional, if not ``None``, the vertices of nested statemachines carry their group path as a
		                   key-value-pair under this key. Default: ``None``.
		:returns:          The graph, named like the statemachine.
		:raises TypeError: If parameter 'groupKey' is not hashable.
		"""
		if groupKey is not None and not isinstance(groupKey, Hashable):
			ex = TypeError("Parameter 'groupKey' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(groupKey)}'.")
			raise ex

		graph =       Graph(name=self._name, keyValuePairs=self._dict)
		entryPoints = []

		def addStateMachine(stateMachine: StateMachine, path: tuple[Hashable, ...], group: Nullable[str]) -> None:
			"""
			Nested function for recursion.

			:param stateMachine: The statemachine, whose states and transitions are added.
			:param path:         The path of state IDs to the composite state containing the statemachine.
			:param group:        The group path of the statemachine's states, or ``None`` for this statemachine.
			"""
			keyValuePairs = None if group is None or groupKey is None else {groupKey: group}
			vertices =      {}
			for state in stateMachine._states.values():
				vertices[state] = Vertex(vertexID=(*path, state._id), value=state, keyValuePairs=keyValuePairs, graph=graph)

			if stateMachine._initialState is not None:
				entryPoints.append(vertices[stateMachine._initialState])

			for transition in stateMachine._transitions:
				vertices[transition._source].EdgeToVertex(vertices[transition._destination], edgeValue=transition)

			for state in stateMachine._states.values():
				if state._stateMachine is not None:
					nestedGroup = str(state._id) if group is None else f"{group}/{state._id}"
					addStateMachine(state._stateMachine, (*path, state._id), nestedGroup)

		addStateMachine(self, (), None)

		if len(entryPoints) > 0:
			graph.EntryPoints = entryPoints

		return graph

	def _SetRoot(self, root: StateMachine) -> None:
		"""
		Set the topmost statemachine of this statemachine and of its nested statemachines.

		:param root: The topmost statemachine.
		"""
		self._root =              root
		self._unassignedOutputs = None
		for state in self._states.values():
			if state._stateMachine is not None:
				state._stateMachine._SetRoot(root)


_StateMachine = StateMachine
"""Module alias of :class:`StateMachine`, for annotations in classes with a property ``StateMachine``."""


@export
class ActionsMixin(metaclass=ExtendedType, mixin=True, expects=("_parent", )):
	"""
	Mixin-class for elements carrying actions: a state (Moore actions) and a transition (Mealy actions).

	The actions are kept in the order they were added. The host class provides the field ``_parent``: the statemachine
	the element belongs to, whose results of :meth:`StateMachine.Analyze` an added action resets.

	.. seealso::

	   :class:`~pyTooling.StateMachine.EntryExitActionsMixin`
	      |rarr| The entry and exit actions of a state.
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

		:returns: A tuple containing the actions, in the order they were added.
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
class EntryExitActionsMixin(metaclass=ExtendedType, mixin=True, expects=("_parent", )):
	"""
	Mixin-class for elements carrying entry and exit actions: a state.

	The entry actions are done, when the statemachine enters the state (UML entry behavior), the exit actions, when it
	leaves the state (UML exit behavior). Both are kept in the order they were added. The host class provides the field
	``_parent``: the statemachine the element belongs to, whose results of :meth:`StateMachine.Analyze` an added action
	resets.

	.. seealso::

	   :class:`~pyTooling.StateMachine.ActionsMixin`
	      |rarr| The Moore actions of a state and the Mealy actions of a transition.
	"""

	_onEntryActions: list[Action]  #: Entry actions of the element, in the order they were added.
	_onExitActions:  list[Action]  #: Exit actions of the element, in the order they were added.

	def __init__(
		self,
		onEntryActions: Nullable[Iterable[Action]] = None,
		onExitActions:  Nullable[Iterable[Action]] = None
	) -> None:
		"""
		Initializes the entry and exit actions of an element.

		:param onEntryActions:              Optional, entry actions of the element. Default: ``None``.
		:param onExitActions:               Optional, exit actions of the element. Default: ``None``.
		:raises TypeError:                  If parameter 'onEntryActions' is not iterable.
		:raises ValueError:                 If an element of parameter 'onEntryActions' is ``None``.
		:raises TypeError:                  If an element of parameter 'onEntryActions' is not of type :class:`Action`.
		:raises AlreadyInStateMachineError: If an element of parameter 'onEntryActions' belongs to an element already.
		:raises TypeError:                  If parameter 'onExitActions' is not iterable.
		:raises ValueError:                 If an element of parameter 'onExitActions' is ``None``.
		:raises TypeError:                  If an element of parameter 'onExitActions' is not of type :class:`Action`.
		:raises AlreadyInStateMachineError: If an element of parameter 'onExitActions' belongs to an element already.
		"""
		self._onEntryActions = []
		self._onExitActions =  []

		if onEntryActions is not None:
			if not isinstance(onEntryActions, Iterable):
				ex = TypeError("Parameter 'onEntryActions' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(onEntryActions)}'.")
				raise ex

			for action in onEntryActions:
				self.AddOnEntryAction(action)

		if onExitActions is not None:
			if not isinstance(onExitActions, Iterable):
				ex = TypeError("Parameter 'onExitActions' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(onExitActions)}'.")
				raise ex

			for action in onExitActions:
				self.AddOnExitAction(action)

	@readonly
	def OnEntryActions(self) -> tuple[Action, ...]:
		"""
		Read-only property to return the element's entry actions (:attr:`_onEntryActions`) as a tuple.

		They are done, when the statemachine enters the state (UML entry behavior).

		:returns: A tuple containing the entry actions, in the order they were added.
		"""
		return tuple(self._onEntryActions)

	@readonly
	def OnEntryActionCount(self) -> int:
		"""
		Read-only property to return the number of entry actions of the element.

		:returns: The number of entry actions.
		"""
		return len(self._onEntryActions)

	def AddOnEntryAction(self, action: Action) -> Action:
		"""
		Add an entry action, which is done after the entry actions the element has already.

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

		self._onEntryActions.append(action)
		action._parent = self

		if self._parent is not None:
			self._parent._ResetAnalysis()

		return action

	@readonly
	def OnExitActions(self) -> tuple[Action, ...]:
		"""
		Read-only property to return the element's exit actions (:attr:`_onExitActions`) as a tuple.

		They are done, when the statemachine leaves the state (UML exit behavior).

		:returns: A tuple containing the exit actions, in the order they were added.
		"""
		return tuple(self._onExitActions)

	@readonly
	def OnExitActionCount(self) -> int:
		"""
		Read-only property to return the number of exit actions of the element.

		:returns: The number of exit actions.
		"""
		return len(self._onExitActions)

	def AddOnExitAction(self, action: Action) -> Action:
		"""
		Add an exit action, which is done after the exit actions the element has already.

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

		self._onExitActions.append(action)
		action._parent = self

		if self._parent is not None:
			self._parent._ResetAnalysis()

		return action


@export
class State(Base, ActionsMixin, EntryExitActionsMixin):
	"""
	Represents a state (node/vertex) in a statemachine diagram (directed graph).

	A state has an ID, unique within its statemachine, an optional name for display, an optional value and three lists of
	actions, as the behaviors of a UML state: the entry actions done when the statemachine enters the state (UML entry
	behavior), the Moore actions done while it is in the state (UML do activity), and the exit actions done when it leaves
	the state (UML exit behavior).

	A state containing a nested statemachine is a composite state; the nested statemachine is its region in UML terms.
	A state without one is a simple state.
	"""

	_PARENT_TYPE: ClassVar[tuple[type, ...]] = (StateMachine, )  #: A state is contained in a statemachine.

	_id:                  Hashable                #: ID of the state, unique within its statemachine.
	_name:                Nullable[str]           #: Name of the state for display.
	_value:               Any                     #: Value of the state.
	_initial:             bool                    #: ``True``, if the state becomes the initial state, when it's added.
	_stateMachine:        Nullable[StateMachine]  #: The nested statemachine, if any.
	_inboundTransitions:  list[Transition]        #: List of inbound transitions.
	_outboundTransitions: list[Transition]        #: List of outbound transitions.

	def __init__(
		self,
		id:             Hashable,
		*,
		name:           Nullable[str] = None,
		value:          Any = None,
		initial:        bool = False,
		actions:        Nullable[Iterable[Action]] = None,
		onEntryActions: Nullable[Iterable[Action]] = None,
		onExitActions:  Nullable[Iterable[Action]] = None,
		stateMachine:   Nullable[StateMachine] = None,
		keyValuePairs:  Nullable[Mapping[Hashable, Any]] = None,
		parent:         Nullable[StateMachine] = None
	) -> None:
		"""
		Initializes a state.

		The ID is e.g. an enumeration literal, the value e.g. a bit pattern like ``"0010"``.

		:param id:                          ID of the state, unique within its statemachine.
		:param name:                        Optional, name of the state for display. Default: ``None``.
		:param value:                       Optional, value of the state. Default: ``None``.
		:param initial:                     Optional, ``True``, if the state becomes the initial state of its
		                                    statemachine. Default: ``False``.
		:param actions:                     Optional, Moore actions of the state (UML do activity). Default: ``None``.
		:param onEntryActions:              Optional, entry actions of the state (UML entry behavior). Default: ``None``.
		:param onExitActions:               Optional, exit actions of the state (UML exit behavior). Default: ``None``.
		:param stateMachine:                Optional, statemachine nested in the state, making it a composite state.
		                                    Default: ``None``.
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
		:raises TypeError:                  If parameter 'onEntryActions' is not iterable.
		:raises ValueError:                 If an element of parameter 'onEntryActions' is ``None``.
		:raises TypeError:                  If an element of parameter 'onEntryActions' is not of type :class:`Action`.
		:raises AlreadyInStateMachineError: If an element of parameter 'onEntryActions' belongs to an element already.
		:raises TypeError:                  If parameter 'onExitActions' is not iterable.
		:raises ValueError:                 If an element of parameter 'onExitActions' is ``None``.
		:raises TypeError:                  If an element of parameter 'onExitActions' is not of type :class:`Action`.
		:raises AlreadyInStateMachineError: If an element of parameter 'onExitActions' belongs to an element already.
		:raises TypeError:                  If parameter 'stateMachine' is not of type :class:`StateMachine`.
		:raises AlreadyInStateMachineError: If parameter 'stateMachine' belongs to a state already.
		:raises TypeError:                  If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:                  If parameter 'parent' is not of type :class:`StateMachine`.
		:raises DuplicateStateError:        If parameter 'parent' contains a state of the same ID already.
		:raises StateMachineCycleError:     If parameter 'parent' is parameter 'stateMachine' or nested in it.
		"""
		super().__init__(keyValuePairs=keyValuePairs, parent=parent)
		ActionsMixin.__init__(self, actions)
		EntryExitActionsMixin.__init__(self, onEntryActions, onExitActions)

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
		self._stateMachine =        None
		self._inboundTransitions =  []
		self._outboundTransitions = []

		if stateMachine is not None:
			self.AddStateMachine(stateMachine)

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

		:returns: A tuple containing the transitions ending in this state.
		"""
		return tuple(self._inboundTransitions)

	@readonly
	def OutboundTransitions(self) -> tuple[Transition, ...]:
		"""
		Read-only property to return the outbound transitions (:attr:`_outboundTransitions`) as a tuple.

		:returns: A tuple containing the transitions starting in this state.
		"""
		return tuple(self._outboundTransitions)

	@readonly
	def NestedStateMachine(self) -> Nullable[StateMachine]:
		"""
		Read-only property to access the statemachine nested in this state (:attr:`_stateMachine`).

		A state with a nested statemachine is a composite state; the nested statemachine is its region in UML terms.

		:returns: The nested statemachine, or ``None`` if the state is a simple state.
		"""
		return self._stateMachine

	@readonly
	def HasNestedStateMachine(self) -> bool:
		"""
		Read-only property to return whether a statemachine is nested in this state (:attr:`_stateMachine`).

		:returns: ``True``, if the state is a composite state.
		"""
		return self._stateMachine is not None

	def AddStateMachine(self, stateMachine: StateMachine) -> StateMachine:
		"""
		Nest a statemachine in this state, making it a composite state.

		The nested statemachine and its own nested statemachines join the hierarchy of this state's statemachine. Nesting
		resets the unassigned outputs of the root statemachine.

		:param stateMachine:                      Statemachine to nest.
		:returns:                                 The nested statemachine.
		:raises ValueError:                       If parameter 'stateMachine' is None.
		:raises TypeError:                        If parameter 'stateMachine' is not of type :class:`StateMachine`.
		:raises AlreadyInStateMachineError:       If parameter 'stateMachine' belongs to a state already.
		:raises DuplicateNestedStateMachineError: If the state has a nested statemachine already.
		:raises StateMachineCycleError:           If the state belongs to parameter 'stateMachine' or to one of its nested
		                                          statemachines. |br|
		                                          A statemachine can't be nested in one of its own states.
		:raises NestedDeclarationError:           If parameter 'stateMachine' declares inputs or outputs. |br|
		                                          Declare them in the root statemachine.
		"""
		if stateMachine is None:
			raise ValueError("Parameter 'stateMachine' is None.")
		elif not isinstance(stateMachine, StateMachine):
			ex = TypeError("Parameter 'stateMachine' is not of type 'StateMachine'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(stateMachine)}'.")
			raise ex
		elif stateMachine._parent is not None:
			raise AlreadyInStateMachineError("Statemachine belongs to a state already.", element=stateMachine)
		elif self._stateMachine is not None:
			raise DuplicateNestedStateMachineError(
				f"State '{self._id}' has a nested statemachine already.",
				state=self
			)
		elif self._parent is not None and self._parent._root is stateMachine:
			ex = StateMachineCycleError(f"Statemachine can't be nested in its own state '{self._id}'.", state=self)
			ex.add_note("A statemachine can't be nested in one of its own states.")
			raise ex
		elif len(stateMachine._inputs) > 0 or len(stateMachine._outputs) > 0:
			ex = NestedDeclarationError("Statemachine to nest declares inputs or outputs.", stateMachine=stateMachine)
			ex.add_note("Declare them in the root statemachine.")
			raise ex

		self._stateMachine =   stateMachine
		stateMachine._parent = self

		if self._parent is not None:
			stateMachine._SetRoot(self._parent._root)
			self._parent._root._unassignedOutputs = None

		return stateMachine


_State = State
"""Module alias of :class:`State`, for annotations in classes with a property ``State``."""


@export
class Transition(Base, ActionsMixin):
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
class Action(Base):
	"""
	Represents the base-class of all actions of a state (entry, Moore or exit action) or a transition (Mealy action).

	A state without actions and a transition without actions do nothing (no-op). A change of state isn't an action: it's
	the transition to its destination.

	.. seealso::

	   :class:`~pyTooling.StateMachine.AssignmentAction`
	      |rarr| An action assigning a value to a target.
	   :class:`~pyTooling.StateMachine.ResetAction`
	      |rarr| An action resetting the statemachine.
	"""

	_PARENT_TYPE: ClassVar[tuple[type, ...]] = (State, Transition)  #: An action belongs to a state or a transition.


StateMachine._PARENT_TYPE = (State, )


@export
class AssignmentAction(Action):
	"""
	Represents an action assigning a value to a target.

	The target is e.g. an output: a signal name like ``"busy"`` or an object of a front end. The value is of any type,
	e.g. text like ``"'1'"`` or an expression object. Two assignment actions are equal, if their targets and values are
	equal.
	"""

	_target: Hashable  #: Target of the assignment.
	_value:  Any       #: Assigned value.

	def __init__(
		self,
		target:        Hashable,
		value:         Any,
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
		:raises TypeError:    If parameter 'target' is not hashable.
		:raises ValueError:   If parameter 'value' is None.
		:raises TypeError:    If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:    If parameter 'parent' is not of type :class:`State` or :class:`Transition`.
		"""
		super().__init__(keyValuePairs=keyValuePairs, parent=parent)

		if target is None:
			raise ValueError("Parameter 'target' is None.")
		elif not isinstance(target, Hashable):
			ex = TypeError("Parameter 'target' is not hashable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(target)}'.")
			raise ex

		if value is None:
			raise ValueError("Parameter 'value' is None.")

		self._target = target
		self._value =  value

		if parent is not None:
			parent.AddAction(self)

	@readonly
	def Target(self) -> Hashable:
		"""
		Read-only property to access the target of the assignment (:attr:`_target`).

		:returns: Target of the assignment.
		"""
		return self._target

	@readonly
	def Value(self) -> Any:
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
		Return a hash value computed from the target.

		:returns: Hash value of the action.
		"""
		return hash(self._target)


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
