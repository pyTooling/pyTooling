.. _STRUCT/StateMachine:

StateMachine
############

The :mod:`pyTooling.StateMachine` package provides a data model of finite state machines (FSMs): a
:class:`~pyTooling.StateMachine.StateMachine` contains named :class:`~pyTooling.StateMachine.State` objects and the
:class:`~pyTooling.StateMachine.Transition` objects between them. A transition can carry a condition. Conditions are
text, so the model is independent of the language a statemachine was written in or extracted from.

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

   from pyTooling.StateMachine import State, StateMachine, Transition

   controller = StateMachine("controller")
   idle =  State("Idle",  encoding="00", parent=controller)
   read =  State("Read",  encoding="01", parent=controller)
   write = State("Write", encoding="10", parent=controller)
   done =  State("Done",  encoding="11", parent=controller)

   Transition(idle,  read,  "request = '1' and we = '0'", parent=controller)
   Transition(idle,  write, "request = '1' and we = '1'", parent=controller)
   Transition(read,  done,  "ready = '1'", parent=controller)
   Transition(write, done,  "ready = '1'", parent=controller)
   Transition(done,  idle,  parent=controller)
   controller.InitialState = idle

   print(controller.GetState("Read").Encoding)  # 01
   print("Done" in controller)                   # True
   print(controller.StateCount)                  # 4


.. _STRUCT/StateMachine/Features:

Features
********

* A statemachine contains states with names unique within it, and the transitions between its states.
* Every element knows its parent: a state and a transition belong to a statemachine.
* A state has an optional encoding.
* A transition has an optional condition, and can be marked implicit: it stands for staying in a state, because nothing
  assigns another one.
* One of the states is the initial state.
* States are looked up by name; states and transitions are iterated, optionally filtered by a predicate.



.. _STRUCT/StateMachine/MissingFeatures:

Missing Features
================

* Removing states and transitions.
* Actions of states (Moore) and transitions (Mealy).
* Checks for unreachable and dead states.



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
:class:`~pyTooling.StateMachine.StateMachine`. An element gets its parent, when the parent adds it: by parameter
``parent`` of the element, by a container parameter of the parent (``states``, ``transitions``), or by an ``Add...``
method (:meth:`~pyTooling.StateMachine.StateMachine.AddState`,
:meth:`~pyTooling.StateMachine.StateMachine.AddTransition`). An element belongs to one parent; adding it to a second one
raises an :exc:`~pyTooling.StateMachine.AlreadyInStateMachineError`.

.. code-block:: python

   machine = StateMachine()
   idle =    State("Idle", parent=machine)
   busy =    machine.AddState(State("Busy"))

   print(idle.Parent is machine)  # True


.. _STRUCT/StateMachine/State:

State
=====

A state has a name, unique within its statemachine, and an optional encoding. Its inbound and outbound transitions are
set, when the statemachine adds a transition.

.. condensed-class:: pyTooling.StateMachine.State


.. _STRUCT/StateMachine/Transition:

Transition
==========

A transition connects a source state with a destination state of the same statemachine. It has an optional condition -
``None`` means always. An implicit transition stands for staying in a state, because nothing assigns another one.

.. condensed-class:: pyTooling.StateMachine.Transition


.. _STRUCT/StateMachine/StateMachine:

Statemachine
============

A statemachine contains states and transitions in the order they were added. A state is looked up by name with
:meth:`~pyTooling.StateMachine.StateMachine.GetState` or tested with :pycode:`name in machine`; a missing state raises a
:exc:`~pyTooling.StateMachine.StateNotFoundError`, a second state of the same name a
:exc:`~pyTooling.StateMachine.DuplicateStateError`. Names are compared case-sensitively. A transition is added only
between states of the same statemachine, else a :exc:`~pyTooling.StateMachine.NotInSameStateMachineError` is raised.

.. condensed-class:: pyTooling.StateMachine.StateMachine

