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

A :class:`StateMachine` contains named :class:`State` objects and the :class:`Transition` objects between them. A
transition can carry a condition. Conditions are text, so a statemachine is independent of the language it was written
in or extracted from.

Every element knows its parent: a state and a transition belong to a statemachine.

.. hint::

   See :ref:`high-level help <STRUCT/StateMachine>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Graph`
      |rarr| The graph data structure a statemachine is a special case of.
"""
from __future__            import annotations

from typing                import ClassVar, Generator, Iterable, Optional as Nullable

from pyTooling.Common      import getFullyQualifiedName
from pyTooling.DataModel   import Predicate
from pyTooling.Decorators  import export, readonly
from pyTooling.Exceptions  import AlreadyInHierarchyError, DuplicateElementError, ElementNotFoundError, \
                                  NotInSameHierarchyError, ToolingException
from pyTooling.MetaClasses import ExtendedType, abstractclass


@export
class StateMachineError(ToolingException):
	"""Base-exception of all exceptions raised by :mod:`pyTooling.StateMachine`."""


@export
class DuplicateStateError(StateMachineError, DuplicateElementError):
	"""The exception is raised when a statemachine contains a state of the same name already."""

	_stateName: str  #: Name of the state that already exists in the statemachine.

	def __init__(self, message: str, /, *, stateName: str) -> None:
		"""
		Initializes the exception with the state name that is already taken.

		:param message:   The exception's message.
		:param stateName: The state name that already exists.
		"""
		super().__init__(message)
		self._stateName = stateName

	@readonly
	def StateName(self) -> str:
		"""
		Read-only property to access the state name that already exists (:attr:`_stateName`).

		:returns: The duplicate state name.
		"""
		return self._stateName


@export
class StateNotFoundError(StateMachineError, ElementNotFoundError):
	"""The exception is raised when a state name names no state of a statemachine."""


@export
class AlreadyInStateMachineError(StateMachineError, AlreadyInHierarchyError):
	"""The exception is raised when an element is given to an element of a statemachine, but belongs to one already."""


@export
class NotInSameStateMachineError(StateMachineError, NotInSameHierarchyError):
	"""The exception is raised when a state is used with a statemachine, but the state belongs to none or another one."""


@export
class Base(metaclass=ExtendedType, slots=True):
	"""Base-class for all elements of a statemachine diagram."""


@export
@abstractclass
class Element(Base):
	"""
	Base-class for all elements of a statemachine diagram, which have a parent.

	A state and a transition belong to a :class:`StateMachine`. An element gets its parent, when the parent adds it.
	"""

	_PARENT_TYPE: ClassVar[tuple[type, ...]]  #: Types a parent must have.

	_parent: Nullable[Base]  #: Reference to the containing element.

	def __init__(self, *, parent: Nullable[Base] = None) -> None:
		"""
		Initializes an element of a statemachine diagram.

		The element is added to its parent by the deriving class, after it set its own fields.

		:param parent:     Optional, reference to the containing element. Default: ``None``.
		:raises TypeError: If parameter 'parent' is not of a type this class declares in :attr:`_PARENT_TYPE`.
		"""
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

	A statemachine contains states with unique names and the transitions between its states. One of its states can be
	the initial state.
	"""

	_name:         Nullable[str]     #: Name of the statemachine.
	_states:       dict[str, State]  #: States of this statemachine by name, in the order they were added.
	_transitions:  list[Transition]  #: Transitions of this statemachine, in the order they were added.
	_initialState: Nullable[State]   #: The state the statemachine starts in.

	def __init__(
		self,
		name:         Nullable[str] = None,
		*,
		states:       Nullable[Iterable[State]] = None,
		transitions:  Nullable[Iterable[Transition]] = None,
		initialState: Nullable[State] = None
	) -> None:
		"""
		Initializes a (finite) state machine (FSM).

		The states are added first, then the transitions between them; the initial state is one of the given states.

		:param name:                        Optional, name of the statemachine. Default: ``None``.
		:param states:                      Optional, states of the statemachine. Default: ``None``.
		:param transitions:                 Optional, transitions between the given states. Default: ``None``.
		:param initialState:                Optional, the state the statemachine starts in. Default: ``None``.
		:raises TypeError:                  If parameter 'name' is not of type :class:`str`.
		:raises ValueError:                 If parameter 'name' is empty.
		:raises TypeError:                  If parameter 'states' is not iterable.
		:raises ValueError:                 If an element of parameter 'states' is ``None``.
		:raises TypeError:                  If an element of parameter 'states' is not of type :class:`State`.
		:raises AlreadyInStateMachineError: If an element of parameter 'states' belongs to a statemachine already.
		:raises DuplicateStateError:        If an element of parameter 'states' has the name of a state added before.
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
		"""
		super().__init__()

		if name is not None:
			if not isinstance(name, str):
				ex = TypeError("Parameter 'name' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
				raise ex
			elif name == "":
				raise ValueError("Parameter 'name' is empty.")

		self._name =         name
		self._states =       {}
		self._transitions =  []
		self._initialState = None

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
				ex = NotInSameStateMachineError(f"State '{initialState._name}' isn't a state of this statemachine.")
				ex.add_note("Pass it in parameter 'states' too.")
				raise ex

			self._initialState = initialState

	@readonly
	def Name(self) -> Nullable[str]:
		"""
		Read-only property to access the statemachine's name (:attr:`_name`).

		:returns: Name of the statemachine, or ``None`` if it has none.
		"""
		return self._name

	@property
	def InitialState(self) -> Nullable[State]:
		"""
		Property to access the state the statemachine starts in (:attr:`_initialState`).

		The assigned state must be a state of this statemachine; ``None`` unsets the initial state.

		:returns:                           The initial state, or ``None`` if none is set.
		:raises TypeError:                  If the assigned value is not of type :class:`State`.
		:raises NotInSameStateMachineError: If the assigned state isn't a state of this statemachine. |br|
		                                    Add it with :meth:`AddState` first.
		"""
		return self._initialState

	@InitialState.setter
	def InitialState(self, state: Nullable[State]) -> None:
		if state is not None:
			if not isinstance(state, State):
				ex = TypeError("Parameter 'state' is not of type 'State'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(state)}'.")
				raise ex
			elif state._parent is not self:
				ex = NotInSameStateMachineError(f"State '{state._name}' isn't a state of this statemachine.")
				ex.add_note("Add it with 'AddState' first.")
				raise ex

		self._initialState = state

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

	def __contains__(self, name: str) -> bool:
		"""
		Checks if this statemachine contains a state of that name.

		:param name:        Name of the state.
		:returns:           ``True``, if the statemachine contains a state of that name.
		:raises ValueError: If parameter 'name' is None.
		:raises TypeError:  If parameter 'name' is not of type :class:`str`.
		"""
		if name is None:
			raise ValueError("Parameter 'name' is None.")
		elif not isinstance(name, str):
			ex = TypeError("Parameter 'name' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
			raise ex

		return name in self._states

	def GetState(self, name: str) -> State:
		"""
		Return the state of that name.

		:param name:                Name of the state.
		:returns:                   The state of that name.
		:raises ValueError:         If parameter 'name' is None.
		:raises TypeError:          If parameter 'name' is not of type :class:`str`.
		:raises StateNotFoundError: If the statemachine contains no state of that name. |br|
		                            Add it with :meth:`AddState`.
		"""
		if name is None:
			raise ValueError("Parameter 'name' is None.")
		elif not isinstance(name, str):
			ex = TypeError("Parameter 'name' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
			raise ex

		try:
			return self._states[name]
		except KeyError as cause:
			ex = StateNotFoundError(f"Statemachine contains no state '{name}'.")
			ex.add_note("Add it with 'AddState'.")
			raise ex from cause

	def AddState(self, state: State) -> State:
		"""
		Add a state to the statemachine.

		:param state:                       State to add.
		:returns:                           The added state.
		:raises ValueError:                 If parameter 'state' is None.
		:raises TypeError:                  If parameter 'state' is not of type :class:`State`.
		:raises AlreadyInStateMachineError: If parameter 'state' belongs to a statemachine already.
		:raises DuplicateStateError:        If the statemachine contains a state of the same name already.
		"""
		if state is None:
			raise ValueError("Parameter 'state' is None.")
		elif not isinstance(state, State):
			ex = TypeError("Parameter 'state' is not of type 'State'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(state)}'.")
			raise ex
		elif state._parent is not None:
			raise AlreadyInStateMachineError(f"State '{state._name}' belongs to a statemachine already.")
		elif state._name in self._states:
			raise DuplicateStateError(f"Statemachine contains a state '{state._name}' already.", stateName=state._name)

		self._states[state._name] = state
		state._parent =             self

		return state

	def AddTransition(self, transition: Transition) -> Transition:
		"""
		Add a transition between two states of this statemachine.

		The transition is added to the outbound transitions of its source and to the inbound transitions of its
		destination.

		:param transition:                  Transition to add.
		:returns:                           The added transition.
		:raises ValueError:                 If parameter 'transition' is None.
		:raises TypeError:                  If parameter 'transition' is not of type :class:`Transition`.
		:raises AlreadyInStateMachineError: If parameter 'transition' belongs to a statemachine already.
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
			raise AlreadyInStateMachineError("Transition belongs to a statemachine already.")
		elif transition._source._parent is not self:
			ex = NotInSameStateMachineError(f"Source state '{transition._source._name}' isn't a state of this statemachine.")
			ex.add_note("Add it with 'AddState' first.")
			raise ex
		elif transition._destination._parent is not self:
			ex = NotInSameStateMachineError(
				f"Destination state '{transition._destination._name}' isn't a state of this statemachine."
			)
			ex.add_note("Add it with 'AddState' first.")
			raise ex

		self._transitions.append(transition)
		transition._parent = self
		transition._source._outboundTransitions.append(transition)
		transition._destination._inboundTransitions.append(transition)

		return transition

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

@export
class State(Element):
	"""
	Represents a state (node/vertex) in a statemachine diagram (directed graph).

	A state has a name, unique within its statemachine, and an optional encoding.
	"""

	_PARENT_TYPE: ClassVar[tuple[type, ...]] = (StateMachine, )  #: A state is contained in a statemachine.

	_name:                str               #: Name of the state.
	_encoding:            Nullable[str]     #: Encoding of the state.
	_inboundTransitions:  list[Transition]  #: List of inbound transitions.
	_outboundTransitions: list[Transition]  #: List of outbound transitions.

	def __init__(
		self,
		name:     str,
		*,
		encoding: Nullable[str] = None,
		parent:   Nullable[StateMachine] = None
	) -> None:
		"""
		Initializes a state.

		The encoding is text, e.g. a bit pattern like ``"0010"``.

		:param name:                 Name of the state.
		:param encoding:             Optional, encoding of the state. Default: ``None``.
		:param parent:               Optional, statemachine the state is added to. Default: ``None``.
		:raises ValueError:          If parameter 'name' is None.
		:raises TypeError:           If parameter 'name' is not of type :class:`str`.
		:raises ValueError:          If parameter 'name' is empty.
		:raises TypeError:           If parameter 'encoding' is not of type :class:`str`.
		:raises ValueError:          If parameter 'encoding' is empty.
		:raises TypeError:           If parameter 'parent' is not of type :class:`StateMachine`.
		:raises DuplicateStateError: If parameter 'parent' contains a state of the same name already.
		"""
		super().__init__(parent=parent)

		if name is None:
			raise ValueError("Parameter 'name' is None.")
		elif not isinstance(name, str):
			ex = TypeError("Parameter 'name' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
			raise ex
		elif name == "":
			raise ValueError("Parameter 'name' is empty.")

		if encoding is not None:
			if not isinstance(encoding, str):
				ex = TypeError("Parameter 'encoding' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(encoding)}'.")
				raise ex
			elif encoding == "":
				raise ValueError("Parameter 'encoding' is empty.")

		self._name =                name
		self._encoding =            encoding
		self._inboundTransitions =  []
		self._outboundTransitions = []

		if parent is not None:
			parent.AddState(self)

	@readonly
	def Name(self) -> str:
		"""
		Read-only property to access the state's name (:attr:`_name`).

		:returns: Name of the state.
		"""
		return self._name

	@readonly
	def Encoding(self) -> Nullable[str]:
		"""
		Read-only property to access the state's encoding (:attr:`_encoding`).

		:returns: Encoding of the state, or ``None`` if it has none.
		"""
		return self._encoding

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


@export
class Transition(Element):
	"""
	Represents a transition (edge) in a statemachine diagram (directed graph).

	A transition has a condition. An implicit transition stands for staying in a state, because nothing assigns another
	one.
	"""

	_PARENT_TYPE: ClassVar[tuple[type, ...]] = (StateMachine, )  #: A transition is contained in a statemachine.

	_source:      State          #: Source state.
	_destination: State          #: Destination state.
	_condition:   Nullable[str]  #: Condition of the transition.
	_implicit:    bool           #: ``True`` for an implicit transition.

	def __init__(
		self,
		source:      State,
		destination: State,
		condition:   Nullable[str] = None,
		*,
		implicit:    bool = False,
		parent:      Nullable[StateMachine] = None
	) -> None:
		"""
		Initializes a transition.

		The condition is text, e.g. an expression like ``"start = '1'"``.

		:param source:                      Source state of a transition.
		:param destination:                 Destination state of a transition.
		:param condition:                   Optional, condition of the transition. ``None`` means always. Default:
		                                    ``None``.
		:param implicit:                    Optional, ``True`` for an implicit transition. Default: ``False``.
		:param parent:                      Optional, statemachine the transition is added to. Default: ``None``.
		:raises ValueError:                 If parameter 'source' is None.
		:raises TypeError:                  If parameter 'source' is not of type :class:`State`.
		:raises ValueError:                 If parameter 'destination' is None.
		:raises TypeError:                  If parameter 'destination' is not of type :class:`State`.
		:raises TypeError:                  If parameter 'condition' is not of type :class:`str`.
		:raises ValueError:                 If parameter 'condition' is empty.
		:raises ValueError:                 If parameter 'implicit' is None.
		:raises TypeError:                  If parameter 'implicit' is not of type :class:`bool`.
		:raises TypeError:                  If parameter 'parent' is not of type :class:`StateMachine`.
		:raises NotInSameStateMachineError: If parameter 'parent' doesn't contain the source state.
		:raises NotInSameStateMachineError: If parameter 'parent' doesn't contain the destination state.
		"""
		super().__init__(parent=parent)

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

		if condition is not None:
			if not isinstance(condition, str):
				ex = TypeError("Parameter 'condition' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(condition)}'.")
				raise ex
			elif condition == "":
				raise ValueError("Parameter 'condition' is empty.")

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

		if parent is not None:
			parent.AddTransition(self)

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
	def Condition(self) -> Nullable[str]:
		"""
		Read-only property to access the transition's condition (:attr:`_condition`).

		:returns: Condition of the transition, or ``None`` if it's always taken.
		"""
		return self._condition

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
