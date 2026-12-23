.. _STRUCT/StateMachine:

StateMachine
############

The :mod:`pyTooling.StateMachine` package provides a data model of finite state machines (FSMs): a
:class:`~pyTooling.StateMachine.StateMachine` contains :class:`~pyTooling.StateMachine.State` objects, identified by an
ID, and the :class:`~pyTooling.StateMachine.Transition` objects between them. A state can carry a value and Moore
actions, a transition a condition, a value and Mealy actions. Values and conditions are of any type, e.g. text or an
expression object; targets of actions are hashable like the outputs they assign. So the model is independent of the
language a statemachine was written in or extracted from.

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
  transition.
* Every element carries key-value-pairs.
* A state has an optional name for display, an optional value and Moore actions.
* A transition has an optional condition, an optional value, Mealy actions, and can be marked implicit: it stands for
  staying in a state, because nothing assigns another one.
* One of the states is the initial state; :meth:`~pyTooling.StateMachine.StateMachine.Validate` checks it's set.
* A statemachine declares its inputs and outputs.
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

* Composite states, regions and pseudo-states, following a statechart model.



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
transition. An element gets its parent, when the parent adds it: by parameter ``parent`` of the element, by a container
parameter of the parent (``states``, ``transitions``, ``actions``), or by an ``Add...`` method
(:meth:`~pyTooling.StateMachine.StateMachine.AddState`, :meth:`~pyTooling.StateMachine.StateMachine.AddTransition`,
:meth:`~pyTooling.StateMachine.ActionsMixin.AddAction`). A transition without parameter ``parent`` is added to the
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
an optional value of any type, e.g. a bit pattern, and Moore actions: the actions done while the statemachine is in this
state. A state created with ``initial=True`` becomes the initial state of its statemachine, when the statemachine adds
it; a second such state raises a :exc:`~pyTooling.StateMachine.DuplicateInitialStateError`. Its inbound and outbound
transitions are set, when the statemachine adds a transition.

.. condensed-class:: pyTooling.StateMachine.State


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
:attr:`~pyTooling.StateMachine.DuplicateOutputError.Output`), or the element belonging to another parent already
(:attr:`~pyTooling.StateMachine.AlreadyInStateMachineError.Element`).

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
:meth:`~pyTooling.StateMachine.StateMachine.Analyze` (see :ref:`STRUCT/StateMachine/Checks`).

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
  a state or a transition assigns, in the order they were declared. An output and a target are compared as dictionary
  keys.

Reading them before :meth:`~pyTooling.StateMachine.StateMachine.Analyze` raises a
:exc:`~pyTooling.StateMachine.NotAnalyzedError`. A change of the statemachine resets them: adding a state, a
transition, an output or an action of a state or a transition of the statemachine, or assigning
:attr:`~pyTooling.StateMachine.StateMachine.InitialState`.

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
