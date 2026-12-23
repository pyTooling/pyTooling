.. _STRUCT/StateMachine:

StateMachine
############

The :mod:`pyTooling.StateMachine` package provides a data model of finite state machines (FSMs): a
:class:`~pyTooling.StateMachine.StateMachine` contains :class:`~pyTooling.StateMachine.State` objects, identified by an
ID, and the :class:`~pyTooling.StateMachine.Transition` objects between them. A state can carry a value, entry, Moore
and exit actions, and a nested statemachine, which makes it a composite state; a transition carries a condition, a value
and Mealy actions. Values and conditions are of any type, e.g. text or an expression object; targets of actions are
hashable like the outputs they assign. So the model is independent of the language a statemachine was written in or
extracted from. Its terms follow UML state machines, see :ref:`STRUCT/StateMachine/UML`.

.. #contents:: Table of Contents
   :local:
   :depth: 2

.. rubric:: Example Statemachine:
.. mermaid::
   :caption: A statemachine graph.

   %%{init: { "flowchart": { "nodeSpacing": 15, "rankSpacing": 30, "curve": "linear", "useMaxWidth": false } } }%%
   graph TD
     A(Idle); B(Check); C(Prepare); D(Read); E(Finished); F(Write) ; G(Retry); H(WriteWait); I(ReadWait)

     A:::mark1 --> B --> C --> F
     F --> H --> E:::cur
     B --> G --> B
     G -.-> A --> C
     D -.-> A
     C ---> D --> I --> E -.-> A

     classDef node fill:#eee,stroke:#777,font-size:smaller;
     classDef cur fill:#9e9,stroke:#6e6;
     classDef mark1 fill:#69f,stroke:#37f,color:#eee;


.. rubric:: Comprehensive Example:

The following example code demonstrates a few features in a compact form:

.. code-block:: python

   from pyTooling.StateMachine import AssignmentAction, State, StateMachine, Transition

   controller = StateMachine("controller", inputs=["request", "we", "ready"], outputs=["busy", "ack", "error"])
   idle =  State("Idle",  value="00", initial=True, parent=controller)
   read =  State("Read",  value="01", actions=[AssignmentAction("busy", "'1'")], parent=controller)
   write = State("Write", value="10", actions=[AssignmentAction("busy", "'1'")], parent=controller)
   done =  State("Done",  value="11", parent=controller)

   Transition(idle,  read,  "request = '1' and we = '0'")
   Transition(idle,  write, "request = '1' and we = '1'", actions=[AssignmentAction("ack", "'1'")])
   Transition(read,  done,  "ready = '1'")
   Transition(write, done,  "ready = '1'")
   Transition(done,  idle)
   controller.Validate()
   controller.Analyze()

   print(controller.GetState("Read").Value)  # 01
   print(controller.ContainsState("Done"))   # True
   print(controller.Inputs)                  # ('request', 'we', 'ready')
   print(controller.Outputs)                 # ('busy', 'ack', 'error')
   print(controller.UnreachableStates)       # ()
   print(controller.DeadStates)              # ()
   print(controller.UnassignedOutputs)       # ('error',)


.. _STRUCT/StateMachine/Features:

Features
********

* A statemachine contains states with IDs unique within it, and the transitions between its states.
* Every element knows its parent: a state and a transition belong to a statemachine, an action belongs to a state or a
  transition, a nested statemachine belongs to a state.
* Every element carries key-value-pairs.
* A state has an optional name for display, an optional value, entry actions, Moore actions and exit actions.
* A state can contain a nested statemachine: it's a composite state. Statemachines nest to any depth.
* A transition has an optional condition, an optional value, Mealy actions, and can be marked implicit: it stands for
  staying in a state, because nothing assigns another one.
* One of the states is the initial state; :meth:`~pyTooling.StateMachine.StateMachine.Validate` checks it's set, also in
  every nested statemachine.
* The root statemachine declares the inputs and outputs of the whole hierarchy.
* Every exception carries the data it reports as fields, e.g. the ID of a state not found.
* States are looked up by ID; states and transitions are iterated, optionally filtered by a predicate.
* Checks find unreachable states, dead states and declared outputs no action assigns.



.. _STRUCT/StateMachine/MissingFeatures:

Missing Features
================

* Removing states and transitions.



.. _STRUCT/StateMachine/PlannedFeatures:

Planned Features
================

* Orthogonal states (several regions), pseudo-states, final states, events and transition kinds, following UML state
  machines (see :ref:`STRUCT/StateMachine/UML`).



.. _STRUCT/StateMachine/RejectedFeatures:

Out of Scope
============

* **Language-specific fields.** Fields of a statemachine extracted from a hardware description, like the state signal,
  the clock or the reset, belong to a class deriving from :class:`~pyTooling.StateMachine.StateMachine` next to the
  extraction.
* **Simulation.** A statemachine is a description; it isn't executed.
* **Drawing.** A statechart drawing is made from a statemachine by a front end.



.. _STRUCT/StateMachine/ByFeature:

By Feature
**********

.. danger::

   Accessing internal fields of a statemachine, state or transition is strongly not recommended for users, as it might
   lead to a corrupted data structure. If a power-user wants to access these fields, feel free to use them for achieving
   a higher performance, but you got warned 😉.


.. _STRUCT/StateMachine/Parent:

Parent Relations
================

A :class:`~pyTooling.StateMachine.State` and a :class:`~pyTooling.StateMachine.Transition` belong to a
:class:`~pyTooling.StateMachine.StateMachine`; an :class:`~pyTooling.StateMachine.Action` belongs to a state or a
transition; a nested statemachine belongs to a state. An element gets its parent, when the parent adds it: by parameter
``parent`` of the element, by a parameter of the parent (``states``, ``transitions``, ``actions``, ``onEntryActions``,
``onExitActions``, ``stateMachine``), or by an ``Add...`` method (:meth:`~pyTooling.StateMachine.StateMachine.AddState`,
:meth:`~pyTooling.StateMachine.StateMachine.AddTransition`, :meth:`~pyTooling.StateMachine.ActionsMixin.AddAction`,
:meth:`~pyTooling.StateMachine.EntryExitActionsMixin.AddOnEntryAction`,
:meth:`~pyTooling.StateMachine.EntryExitActionsMixin.AddOnExitAction`,
:meth:`~pyTooling.StateMachine.State.AddStateMachine`). A transition without parameter ``parent`` is added to the
statemachine of its source state, if the source state belongs to one. An element belongs to one parent; adding it to a
second one raises an :exc:`~pyTooling.StateMachine.AlreadyInStateMachineError`.

.. code-block:: python

   machine = StateMachine()
   idle =    State("Idle", parent=machine)
   busy =    machine.AddState(State("Busy"))
   start =   Transition(idle, busy)

   print(idle.Parent is machine)   # True
   print(start.Parent is machine)  # True


.. _STRUCT/StateMachine/State:

State
=====

A state has an ID, unique within its statemachine, e.g. an enumeration literal. It has an optional name for display,
an optional value of any type, e.g. a bit pattern, and three lists of actions, as the behaviors of a UML state:

* entry actions (:attr:`~pyTooling.StateMachine.EntryExitActionsMixin.OnEntryActions`, UML entry behavior): done, when
  the statemachine enters the state,
* Moore actions (:attr:`~pyTooling.StateMachine.ActionsMixin.Actions`, UML do activity): done, while the statemachine is
  in the state,
* exit actions (:attr:`~pyTooling.StateMachine.EntryExitActionsMixin.OnExitActions`, UML exit behavior): done, when the
  statemachine leaves the state.

The Moore actions come from :class:`~pyTooling.StateMachine.ActionsMixin`, which a transition shares for its Mealy
actions; the entry and exit actions from :class:`~pyTooling.StateMachine.EntryExitActionsMixin`, which only a state has.
Each list keeps its actions in the order they were added; an action belongs to one list of one element. A state created
with ``initial=True`` becomes the initial state of its statemachine, when the statemachine adds it; a second such state
raises a :exc:`~pyTooling.StateMachine.DuplicateInitialStateError`. Its inbound and outbound transitions are set, when
the statemachine adds a transition.

.. code-block:: python

   read = State(
     "Read",
     onEntryActions=[AssignmentAction("address", "base")],
     actions=[AssignmentAction("busy", "'1'")],
     onExitActions=[AssignmentAction("busy", "'0'")]
   )

   print(read.OnEntryActionCount)  # 1

.. condensed-class:: pyTooling.StateMachine.State


.. _STRUCT/StateMachine/Composite:

Composite State
---------------

A state containing a nested statemachine is a composite state; the nested statemachine is its region in UML terms. A
state has one nested statemachine at most (:attr:`~pyTooling.StateMachine.State.NestedStateMachine`,
:attr:`~pyTooling.StateMachine.State.HasNestedStateMachine`): a second one raises a
:exc:`~pyTooling.StateMachine.DuplicateNestedStateMachineError`. The statemachine is nested by parameter ``parent`` of
the statemachine, by parameter ``stateMachine`` of the state, or by
:meth:`~pyTooling.StateMachine.State.AddStateMachine`. Statemachines nest to any depth, built top-down or bottom-up.

* :attr:`~pyTooling.StateMachine.StateMachine.Parent` of a nested statemachine is its state, ``None`` for the topmost
  one. :attr:`~pyTooling.StateMachine.StateMachine.Root` is the topmost statemachine of the hierarchy.
* The states of a nested statemachine are its own: their IDs are unique within it, so a nested statemachine may reuse an
  ID of the statemachine containing it.
* The transitions of a statemachine connect its own states. A transition between states of different levels raises a
  :exc:`~pyTooling.StateMachine.NotInSameStateMachineError`.
* A statemachine can't be nested in one of its own states, or in a state of one of its nested statemachines: a
  :exc:`~pyTooling.StateMachine.StateMachineCycleError` is raised.
* Only the root statemachine declares inputs and outputs; a nested statemachine returns those of its root. Declaring
  one in a nested statemachine, or nesting a statemachine, which declares some, raises a
  :exc:`~pyTooling.StateMachine.NestedDeclarationError`.
* :meth:`~pyTooling.StateMachine.StateMachine.Validate` checks the nested statemachines too, and
  :meth:`~pyTooling.StateMachine.StateMachine.Analyze` computes the unreachable and dead states of each nested
  statemachine. The root statemachine computes the unassigned outputs of the whole hierarchy.

.. code-block:: python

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


.. _STRUCT/StateMachine/Transition:

Transition
==========

A transition connects a source state with a destination state of the same statemachine. It has an optional condition of
any type (``None`` means always), an optional value of any type and Mealy actions: the actions done, when the
statemachine takes the transition. An implicit transition stands for staying in a state, because nothing assigns
another one.

.. condensed-class:: pyTooling.StateMachine.Transition


.. _STRUCT/StateMachine/Action:

Action
======

:class:`~pyTooling.StateMachine.Action` is the abstract base-class of the actions. A state or a transition without
actions does nothing; a change of state isn't an action, but the transition to its destination.

* An :class:`~pyTooling.StateMachine.AssignmentAction` assigns a value to a target, e.g. an output. The target is
  hashable like an output, e.g. a signal name or an object of a front end; the value is of any type, e.g. text or an
  expression object. Two assignment actions are equal, if their targets and values are equal.
* A :class:`~pyTooling.StateMachine.ResetAction` resets the statemachine: the next state is its initial state. All reset
  actions are equal.

A front end writes actions in its own syntax: an action has no text form.

.. condensed-class:: pyTooling.StateMachine.AssignmentAction

.. condensed-class:: pyTooling.StateMachine.ResetAction


.. _STRUCT/StateMachine/StateMachine:

Statemachine
============

A statemachine contains states and transitions in the order they were added. A state is looked up by ID with
:meth:`~pyTooling.StateMachine.StateMachine.GetState` or tested with
:meth:`~pyTooling.StateMachine.StateMachine.ContainsState`; a missing state raises a
:exc:`~pyTooling.StateMachine.StateNotFoundError`, a second state with the same ID a
:exc:`~pyTooling.StateMachine.DuplicateStateError`. IDs are compared as dictionary keys, so text is case-sensitive. A
transition is added only between states of the same statemachine, else a
:exc:`~pyTooling.StateMachine.NotInSameStateMachineError` is raised. The dunder methods of a statemachine serve its
key-value-pairs (:pycode:`machine["clock"]`, :pycode:`"clock" in machine`), not its states.

Reading :attr:`~pyTooling.StateMachine.StateMachine.InitialState` raises a
:exc:`~pyTooling.StateMachine.MissingInitialStateError`, if the statemachine has no initial state;
:attr:`~pyTooling.StateMachine.StateMachine.HasInitialState` tells, whether it has one. Assigning ``None`` unsets the
initial state. :meth:`~pyTooling.StateMachine.StateMachine.Validate` raises a
:exc:`~pyTooling.StateMachine.MissingInitialStateError` too, if the statemachine has no initial state.

Each exception carries the data it reports as read-only properties: the state ID, where only the ID is known
(:attr:`~pyTooling.StateMachine.StateNotFoundError.StateID`,
:attr:`~pyTooling.StateMachine.DuplicateStateError.StateID`), the state of another or no statemachine
(:attr:`~pyTooling.StateMachine.NotInSameStateMachineError.State`), the initial state and a second one
(:attr:`~pyTooling.StateMachine.DuplicateInitialStateError.InitialState`,
:attr:`~pyTooling.StateMachine.DuplicateInitialStateError.State`), the input or output declared already
(:attr:`~pyTooling.StateMachine.DuplicateInputError.Input`,
:attr:`~pyTooling.StateMachine.DuplicateOutputError.Output`), the state with a nested statemachine already
(:attr:`~pyTooling.StateMachine.DuplicateNestedStateMachineError.State`), the nested statemachine, which can't declare
inputs or outputs (:attr:`~pyTooling.StateMachine.NestedDeclarationError.StateMachine`), the state that would contain
its own statemachine (:attr:`~pyTooling.StateMachine.StateMachineCycleError.State`), or the element belonging to another
parent already (:attr:`~pyTooling.StateMachine.AlreadyInStateMachineError.Element`).

.. code-block:: python

   machine = StateMachine()
   State("Idle", parent=machine)

   print(machine.HasInitialState)  # False
   try:
     machine.GetState("Busy")
   except StateNotFoundError as ex:
     print(ex.StateID)             # Busy

.. condensed-class:: pyTooling.StateMachine.StateMachine


.. _STRUCT/StateMachine/InputsAndOutputs:

Inputs and Outputs
------------------

A statemachine declares its inputs and outputs by parameters ``inputs`` and ``outputs`` or by
:meth:`~pyTooling.StateMachine.StateMachine.AddInput` and :meth:`~pyTooling.StateMachine.StateMachine.AddOutput`. An
input or output is of any hashable type, e.g. a signal name or an object of the front end, which extracted the
statemachine; inputs and outputs are compared as dictionary keys. Declaring one twice raises a
:exc:`~pyTooling.StateMachine.DuplicateInputError` or :exc:`~pyTooling.StateMachine.DuplicateOutputError`.
:attr:`~pyTooling.StateMachine.StateMachine.Inputs` and :attr:`~pyTooling.StateMachine.StateMachine.Outputs` return
the declared inputs and outputs in the order they were declared: the model can't derive the inputs from the conditions,
which are of any type. The declared outputs no assignment action assigns are computed by
:meth:`~pyTooling.StateMachine.StateMachine.Analyze` (see :ref:`STRUCT/StateMachine/Checks`). With nested
statemachines, only the root statemachine declares inputs and outputs (see :ref:`STRUCT/StateMachine/Composite`).

.. code-block:: python

   machine = StateMachine(inputs=["start"])
   idle =    State("Idle", actions=[AssignmentAction("ready", "'1'")], parent=machine)

   print(machine.Inputs)   # ('start',)
   print(machine.Outputs)  # ()

   machine.AddOutput("ready")
   machine.AddOutput("busy")
   print(machine.Outputs)  # ('ready', 'busy')


.. _STRUCT/StateMachine/Checks:

Checks
------

:meth:`~pyTooling.StateMachine.StateMachine.Validate` checks the statemachine is complete: it has an initial state.
:meth:`~pyTooling.StateMachine.StateMachine.Analyze` computes the unreachable and dead states and the unassigned
outputs, which make a statemachine not optimal, but not invalid:

* :attr:`~pyTooling.StateMachine.StateMachine.UnreachableStates` are the states no path of transitions from the initial
  state reaches.
* :attr:`~pyTooling.StateMachine.StateMachine.DeadStates` are the states without a transition to another state: a
  statemachine reaching such a state stays in it.
* :attr:`~pyTooling.StateMachine.StateMachine.UnassignedOutputs` are the declared outputs, which no assignment action of
  a state (entry, Moore or exit action) or a transition assigns, in the order they were declared. An output and a target
  are compared as dictionary keys. The root statemachine computes them for the whole hierarchy, a nested statemachine
  returns those of its root.

Reading them before :meth:`~pyTooling.StateMachine.StateMachine.Analyze` raises a
:exc:`~pyTooling.StateMachine.NotAnalyzedError`. A change of the statemachine resets them: adding a state, a
transition, an output or an action of a state or a transition of the statemachine, or assigning
:attr:`~pyTooling.StateMachine.StateMachine.InitialState`; nesting a statemachine or changing a nested one resets the
unassigned outputs of the root statemachine.

.. code-block:: python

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


.. _STRUCT/StateMachine/UML:

Comparison with UML
*******************

The model follows the state machines of UML 2.5.1 (clause 14, behavior state machines) in a simplified form. The
table lists the UML features and their counterpart in :mod:`pyTooling.StateMachine`.

.. list-table::
   :header-rows: 1

   * - UML feature
     - UML element
     - pyTooling.StateMachine
     - Status
   * - State machine
     - ``StateMachine`` (owns regions)
     - :class:`~pyTooling.StateMachine.StateMachine` (owns states and transitions)
     - yes
   * - Region
     - ``Region``
     - none; a statemachine is one implicit region
     - simplified
   * - Simple state
     - ``State`` without region
     - :class:`~pyTooling.StateMachine.State`
     - yes
   * - Composite state
     - ``State`` with one region (``isComposite``)
     - state with a nested statemachine
     - yes
   * - Orthogonal state
     - ``State`` with several regions (``isOrthogonal``)
     - none; one nested statemachine per state
     - no
   * - Submachine state
     - ``State.submachine``
     - none
     - no
   * - Final state
     - ``FinalState``
     - none; :attr:`~pyTooling.StateMachine.StateMachine.DeadStates` finds states without exit
     - no
   * - Initial pseudostate
     - ``Pseudostate`` of kind ``initial``
     - :attr:`~pyTooling.StateMachine.StateMachine.InitialState`, ``initial=True``
     - simplified
   * - History
     - pseudostates ``shallowHistory``, ``deepHistory``
     - none
     - no
   * - Choice, junction
     - pseudostates ``choice``, ``junction``
     - none
     - no
   * - Fork, join
     - pseudostates ``fork``, ``join``
     - none
     - no
   * - Entry and exit points
     - pseudostates ``entryPoint``, ``exitPoint``
     - none
     - no
   * - Terminate
     - pseudostate ``terminate``
     - none; :class:`~pyTooling.StateMachine.ResetAction` resets
     - no
   * - Entry behavior
     - ``State.entry``
     - :attr:`~pyTooling.StateMachine.EntryExitActionsMixin.OnEntryActions`
     - yes
   * - Do activity
     - ``State.doActivity``
     - :attr:`~pyTooling.StateMachine.ActionsMixin.Actions` of a state (Moore actions)
     - yes
   * - Exit behavior
     - ``State.exit``
     - :attr:`~pyTooling.StateMachine.EntryExitActionsMixin.OnExitActions`
     - yes
   * - Transition
     - ``Transition`` (source, target)
     - :class:`~pyTooling.StateMachine.Transition` (source, destination)
     - yes
   * - Trigger, event
     - ``Trigger``, ``Event``
     - none; a condition only
     - no
   * - Guard
     - ``Transition.guard``
     - :attr:`~pyTooling.StateMachine.Transition.Condition`
     - yes
   * - Effect
     - ``Transition.effect``
     - :attr:`~pyTooling.StateMachine.ActionsMixin.Actions` of a transition (Mealy actions)
     - yes
   * - Transition kind
     - ``external``, ``internal``, ``local``
     - none; :attr:`~pyTooling.StateMachine.Transition.IsImplicit` for staying in a state
     - no
   * - Self transition
     - source is target
     - :attr:`~pyTooling.StateMachine.Transition.IsSelfLoop`
     - yes
   * - Completion transition
     - transition without trigger
     - a condition ``None`` means always
     - partial
   * - Deferred events
     - ``State.deferrableTrigger``
     - none
     - no
   * - State invariant
     - ``State.stateInvariant``
     - none
     - no
   * - Protocol state machine
     - ``ProtocolStateMachine``
     - none
     - out of scope
   * - Redefinition, extension
     - ``redefinedState``, ``extendedStateMachine``
     - none
     - out of scope
   * - Key-value data
     - stereotypes, tagged values
     - key-value-pairs on every element
     - yes
   * - Validation
     - well-formedness constraints
     - :meth:`~pyTooling.StateMachine.StateMachine.Validate`: initial state;
       :meth:`~pyTooling.StateMachine.StateMachine.Analyze`: unreachable and dead states
     - partial
