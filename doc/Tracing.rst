.. _TRACING:

Overview
########

:mod:`pyTooling.Tracing` records a **software execution trace**: a tree of timespans, each with its own duration,
attributes and events, built with ``with``-statements as a program runs.

.. code-block:: python

   from pyTooling.Tracing import Trace, Span, Event

   with Trace("build") as trace:
     trace["version"] = "10.0.0"

     with Span("compile") as compile:
       compile["files"] = 12
       Event("cache miss", parent=compile)

     with Span("link"):
       ...

   print("\n".join(trace.Format()))

A :class:`~pyTooling.Tracing.Trace` is the root; every :class:`~pyTooling.Tracing.Span` inside it attaches to
whichever span is active on the current thread, so the tree follows the program's structure without being wired up
by hand. An :class:`~pyTooling.Tracing.Event` is a point in time rather than a span, and names its span explicitly.

:meth:`~pyTooling.Tracing.Span.Format` renders the tree as indented lines for a terminal. For anything else, the
trace is exported.

.. _TRACING/Model:

Data Model
==========

.. class-tree:: pyTooling.Tracing.TraceElement
   :ancestors:   pyTooling.Tracing.TraceElement
   :descendants: 2

A :class:`~pyTooling.Tracing.TraceElement` has a name, a parent and attributes. An :class:`~pyTooling.Tracing.Event` is
a point in time, attached to a span; a :class:`~pyTooling.Tracing.Span` is a timespan, holding sub-spans and events. A
:class:`~pyTooling.Tracing.Trace` is the root timespan, holding the trace's identifier, and a
:class:`~pyTooling.Tracing.Fragment` is the root of a part of a trace, waiting for its parent.

* Every element has a :attr:`~pyTooling.Tracing.TraceElement.Parent` - the enclosing timespan - and attributes,
  read and written with dictionary syntax: ``span["files"] = 12``.
  :meth:`~pyTooling.DataModel.KeyValuePairsMixin.get` reads one that may not be there.
* A :class:`~pyTooling.Tracing.Trace` is a :class:`~pyTooling.Tracing.Span` without a parent. Its
  :attr:`~pyTooling.Tracing.Trace.TraceID` is shared by every timespan below it, and each timespan has its own
  :attr:`~pyTooling.Tracing.Span.SpanID`. Both are drawn when the element is constructed, so exporting a trace twice
  reports the same identifiers.
* An :class:`~pyTooling.Tracing.Event` names its span with ``parent``; it never attaches to the active span.
* A timespan left by an exception records it in :attr:`~pyTooling.Tracing.Span.Exception`; the exception isn't
  caught and propagates as before. A timespan with an exception has failed.

.. rubric:: The active span of a thread

A ``with``-statement attaches a timespan to the **active span of the current thread**:

#. Entering a :class:`~pyTooling.Tracing.Trace` makes it the thread's active trace and its active span.
#. Entering a :class:`~pyTooling.Tracing.Span` appends it to the active span's sub-spans and makes it the active
   span; leaving it makes its parent the active span again.
#. Leaving the trace ends the tracing on that thread.

:meth:`Span.CurrentSpan() <pyTooling.Tracing.Span.CurrentSpan>` and
:meth:`Trace.CurrentTrace() <pyTooling.Tracing.Trace.CurrentTrace>` return them, or ``None`` outside a trace.

Each thread has an active span of its own, so a thread started inside a trace has none: entering a span there raises
:exc:`~pyTooling.Tracing.TracingError`. A worker thread that wants its timespans in the trace records them with
``parent`` and its own times - see :ref:`TRACING/Recorded`.

.. _TRACING/Recorded:

Recorded Timespans
==================

A timespan that was measured elsewhere - by a CI service, or read from a log file - already has its times. It is
constructed with them, and attached to its parent by the ``parent`` parameter instead of a ``with``-statement:

.. code-block:: python

   from datetime import datetime, timezone
   from pyTooling.Tracing import Trace, Span

   trace = Trace("Pipeline", beginTime=datetime(2026, 9, 15, 6, 35, 21, tzinfo=timezone.utc),
                             endTime=datetime(2026, 9, 15, 6, 44, 30, tzinfo=timezone.utc))
   job =   Span("UnitTesting", parent=trace, beginTime=datetime(2026, 9, 15, 6, 35, 32, tzinfo=timezone.utc),
                                             endTime=datetime(2026, 9, 15, 6, 37, 10, tzinfo=timezone.utc))
   job["runner"] = "ubuntu-26.04"

   print(job.Duration)            # 0:01:38
   print(job.DurationInSeconds)   # 98.0

* ``endTime`` requires ``beginTime``, can't precede it, and both are either time zone aware or naive.
* A source reporting a length instead of an end gives ``duration`` in place of ``endTime``, as a
  :class:`~datetime.timedelta` - what :attr:`~pyTooling.Tracing.Span.Duration` reports - or as a number of
  seconds - :class:`int` for whole, :class:`float` for fractional seconds, as
  :attr:`~pyTooling.Tracing.Span.DurationInSeconds` reports them. It is converted to
  ``endTime``, so every form is stored alike. Giving both ``endTime`` and ``duration`` raises an exception.
* A sub-timespan attached with ``parent`` has to lie within its parent's range. Only the direct parent is checked,
  because containment is transitive.
* A timespan with a ``beginTime`` but no ``endTime`` is still running: its
  :attr:`~pyTooling.Tracing.Span.Duration` is the time since its recorded begin. Assigning
  :attr:`~pyTooling.Tracing.Span.StopTime` reports an end that is already known, and
  :meth:`~pyTooling.Tracing.Span.Stop` ends a timespan that is still running now. Either accepts the end exactly
  once.
* :attr:`~pyTooling.Tracing.Span.State` tells which times are filled in -
  :attr:`~pyTooling.Tracing.SpanState.Empty`, :attr:`~pyTooling.Tracing.SpanState.Running` or
  :attr:`~pyTooling.Tracing.SpanState.Complete` - regardless of whether they were measured or recorded. Only an
  empty timespan can be entered, so a timespan can't be timed twice.
* Without ``beginTime``, a timespan is timed by its ``with``-statement. A timespan constructed with recorded
  times can't be entered - that raises a :exc:`~pyTooling.Tracing.TracingError`.

.. _TRACING/OTLP:

OTLP/JSON Export
################

A :class:`~pyTooling.Tracing.Trace` converts itself to **OTLP/JSON**, the OpenTelemetry Protocol's JSON encoding.
One format reaches both usual destinations: an OpenTelemetry collector accepts OTLP natively, and Jaeger has
accepted it since v1.35 - so no translation step stands between a trace and a viewer.

.. code-block:: python

   from pathlib import Path

   trace.WriteOTLPJSONFile(Path("trace.json"), serviceName="myProgram")

.. code-block:: bash

   curl -X POST -H "Content-Type: application/json" -d @trace.json http://localhost:4318/v1/traces

Three methods, for the three things a caller does with the document:

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Method
     - Returns
   * - :meth:`~pyTooling.Tracing.Trace.ToOTLPJSON`
     - the document as an :class:`~pyTooling.Tracing.OTLPDocument`, for a caller posting it directly
   * - :meth:`~pyTooling.Tracing.Trace.ToOTLPJSONString`
     - the document encoded as a :class:`str`
   * - :meth:`~pyTooling.Tracing.Trace.WriteOTLPJSONFile`
     - nothing - it writes the document to the given :class:`~pathlib.Path`

A missing directory of that path is created. Before, a :exc:`~pyTooling.Warning.DirectoryCreatedWarning` naming it is
raised to the current :class:`~pyTooling.Warning.WarningCollector`, so a program can report it:

.. code-block:: python

   from pyTooling.Warning import WarningCollector

   with WarningCollector(handler=lambda warning: print(warning)):
     trace.WriteOTLPJSONFile(Path("report/trace.json"))

All three take ``scopeName`` and ``scopeVersion``, which name the **instrumentation scope** - the library the spans
are reported as coming from. They default to :data:`~pyTooling.Tracing.OTLP_SCOPE_NAME` and pyTooling's version, so
a program that wraps this tracing in its own API reports itself by passing them rather than by patching the module.

A :class:`~pyTooling.Tracing.Span` and an :class:`~pyTooling.Tracing.Event` convert themselves too, but not
publicly: a lone span is no OTLP document, because it has no service to be reported under. Each level returns its
own part - ``Span._ToOTLPJSON()`` returns itself and everything below it, flattened - and the trace wraps the
result in the document envelope.

The document is not an untyped mapping: every level of it is a :class:`~typing.TypedDict` named after the OTLP
message it encodes, from :class:`~pyTooling.Tracing.OTLPDocument` down to
:class:`~pyTooling.Tracing.OTLPAnyValue`. A caller can annotate what it received, and a typo in a key is a typing
error rather than a document a collector silently rejects.

.. _TRACING/OTLP/Mapping:

How a trace is mapped
=====================

.. list-table::
   :header-rows: 1
   :widths: 32 68

   * - pyTooling
     - OTLP
   * - the trace
     - one ``resourceSpans`` entry, whose ``service.name`` attribute is ``serviceName`` - or the trace's name
   * - the tree of spans
     - a **flat** list, whose ``parentSpanId`` references carry the hierarchy
   * - :attr:`~pyTooling.Tracing.Trace.TraceID`, drawn when the trace is constructed
     - ``traceId`` on every span of the trace
   * - :attr:`~pyTooling.Tracing.Span.SpanID`, drawn when the timespan is constructed
     - ``spanId``, and the ``parentSpanId`` of everything below it
   * - :attr:`~pyTooling.Tracing.Span.StartTime` and :attr:`~pyTooling.Tracing.Span.DurationInSeconds`
     - ``startTimeUnixNano`` and ``endTimeUnixNano``
   * - a span's attributes
     - ``attributes``, each value wrapped by its type
   * - a span's events
     - ``events``
   * - :attr:`~pyTooling.Tracing.Span.Exception` of a failed span
     - ``status`` with ``code`` 2 (``STATUS_CODE_ERROR``) and the exception's type and message; a successful span has
       no ``status``

Four details of the encoding are easy to get wrong, and each has a testcase:

* **Identifiers are hex, not base64.** OTLP/JSON deviates from proto3's JSON mapping for ``traceId`` (16 bytes)
  and ``spanId`` (8 bytes), and writes them as lower-case hex.
* **64-bit integers are strings.** A JSON number cannot carry 64 bits exactly, so timestamps and ``intValue``
  attributes are strings - that part *is* proto3's mapping.
* **A duration is nanoseconds.** :attr:`~pyTooling.Tracing.Span.DurationInSeconds` is in seconds, and the end
  timestamp is computed from it rather than from :attr:`~pyTooling.Tracing.Span.StopTime`, because the duration
  comes from a nanosecond performance counter while the wall clock has microsecond resolution.
* **A timestamp is converted with integers.** ``timestamp() * 1e9`` goes through a :class:`float`, whose 16
  significant digits leave the nanoseconds of a current timestamp off by up to a few hundred. Seconds and microseconds
  are converted separately, so a timestamp is exact to the microsecond.

.. _TRACING/OTLP/Attributes:

What an attribute may hold
==========================

A timespan and an event carry their attributes like a dictionary (:class:`~pyTooling.DataModel.KeyValuePairsMixin`):
:pycode:`span["key"]`, :pycode:`span["key"] = 1`, :pycode:`"key" in span`, :pycode:`del span["key"]`,
:pycode:`len(span)`, and iteration yielding the keys. :meth:`~pyTooling.Tracing.TraceElement.IterateAttributes`
yields :pycode:`(key, value)` pairs. A key that may not be there is read by
:meth:`~pyTooling.DataModel.KeyValuePairsMixin.get`, which returns a default value instead of raising a
:exc:`KeyError`.

Both are :class:`~pyTooling.Tracing.TraceElement`\ s: a name, the timespan enclosing them, and those attributes.
A :class:`~pyTooling.Tracing.Span` adds the times and what it contains, an :class:`~pyTooling.Tracing.Event` the
moment it happened.

An attribute's value is one of :data:`~pyTooling.Tracing.AttributeValue`: :class:`bool`, :class:`int`,
:class:`float`, :class:`str`, :class:`bytes`, or a :class:`list`, :class:`tuple` or :class:`dict` of those, nested
as deeply as needed. Each maps to the matching field of OTLP's ``AnyValue``, with :class:`bytes` encoded as base64
and a :class:`dict` becoming a ``kvlistValue``.

A value of any other type raises a :exc:`~pyTooling.Tracing.TracingError` when the trace is exported. Rendering it
with :func:`str` instead would put a Python ``repr`` into a document that a backend then indexes and offers as a
searchable field, which is worse than a failed export.

.. note::

   Both identifiers are drawn when the object is **constructed**, so exporting one trace twice reports the same
   ``traceId`` and the same ``spanId`` values, and :attr:`~pyTooling.Tracing.Trace.TraceID` can be handed to another
   process. That is the identifier a distributed trace is grouped by, as the :class:`~pyTooling.Tracing.Trace`
   documentation describes; propagating it between processes is the remaining step.

.. attention::

   An :class:`~pyTooling.Tracing.Event` always carries a timestamp: the constructor stamps the current system time
   when none is given. OTLP has no way to say *unknown* - a missing ``timeUnixNano`` reads as the Unix epoch - so an
   event without a time would be exported as having happened in 1970.


.. _TRACING/OTLP/Import:

OTLP/JSON Import
################

A :class:`~pyTooling.Tracing.Trace` reads itself back from an OTLP/JSON document, so a trace written by one process
- a build step, a worker, an earlier run - can be inspected, formatted or merged by another.

This is the path for a **complete** trace in a document of its own. A document that carries several traces, or only
part of one, is read by a :class:`~pyTooling.Tracing.TraceCollection` - see :ref:`TRACING/OTLP/Collection`.

Reading needs the package ``jsonschema``: install ``pyTooling[tracing]``. Writing needs nothing beyond pyTooling.

.. code-block:: python

   from pathlib import Path
   from pyTooling.Tracing import Trace

   trace = Trace.ReadOTLPJSONFile(Path("trace.json"))
   print("\n".join(trace.Format()))

Three class-methods mirror the three export methods:

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Class-method
     - Reads
   * - :meth:`~pyTooling.Tracing.Trace.FromOTLPJSON`
     - an :class:`~pyTooling.Tracing.OTLPDocument`, as :func:`json.load` returns it
   * - :meth:`~pyTooling.Tracing.Trace.FromOTLPJSONString`
     - the document encoded as a :class:`str`
   * - :meth:`~pyTooling.Tracing.Trace.ReadOTLPJSONFile`
     - the document from the given :class:`~pathlib.Path`

.. _TRACING/OTLP/Import/Tree:

Reassembling the tree
=====================

OTLP has no nesting: a trace is a **flat** list of spans, and the hierarchy lives in the ``parentSpanId`` references.
Reading is therefore not the mirror image of writing - the references have to be resolved:

* The document is validated against the schema :ref:`OTLP-Traces v1.0 <SCHEMAS/OTLP-Traces-v1.0>` first - see
  :ref:`TRACING/OTLP/Import/Validation`.
* The spans of every ``resourceSpans`` and ``scopeSpans`` entry are collected, because nothing requires a producer
  to put one trace into one entry, and they are grouped by their ``traceId``.
* The span **without** a ``parentSpanId`` becomes the :class:`~pyTooling.Tracing.Trace` itself; every other span is
  created as a sub-span of the one it names, keeping the order the document has it in.
* A document holding more than one trace needs the ``traceID`` parameter to say which one to read. Without it, a
  document of several traces is an error rather than a guess.

:meth:`~pyTooling.Tracing.Trace.FromOTLPJSON` reads the document into a :class:`~pyTooling.Tracing.TraceCollection`
and returns the requested trace - a :class:`~pyTooling.Tracing.Trace` of :class:`~pyTooling.Tracing.Span` objects.
A :class:`~pyTooling.Tracing.Span` and an :class:`~pyTooling.Tracing.Event` read themselves too, but not publicly:
``Span._ParseOTLPJSON()`` and ``Event._ParseOTLPJSON()`` construct one level and attach it to its parent, which is
what the collection walks the resolved references with. A lone span cannot be read publicly for the same reason it
cannot be written publicly: it has no trace to belong to.

.. _TRACING/OTLP/Import/RoundTrip:

What a round-trip carries
=========================

Exporting a trace, reading it back and exporting it again produces the **same document**, and there is a testcase
saying so. Identifiers, names, the tree, attributes, events and durations all survive.

Five things do not come back. Four of them are a property of OTLP rather than of this reader, and the fifth is a
Python object no document carries:

.. list-table::
   :header-rows: 1
   :widths: 32 68

   * - Not read back
     - Why
   * - ``service.name``
     - a parameter of :meth:`~pyTooling.Tracing.Trace.ToOTLPJSON`, not a field of the data model
   * - the instrumentation scope
     - the same - the scope names the library that produced the spans
   * - a span's ``kind``
     - every timespan of this data model is ``SPAN_KIND_INTERNAL``
   * - a :class:`tuple` attribute
     - it returns as a :class:`list`, because OTLP has a single ``arrayValue``
   * - a failed span's ``status``
     - it is written from :attr:`~pyTooling.Tracing.Span.Exception`, and an exception can't be rebuilt from its type
       name and message - the read timespan has no exception, so exporting it again writes no ``status``

Two details are worth knowing about the timestamps. A :class:`~datetime.datetime` holds microseconds while the
document holds nanoseconds, so a timestamp is **rounded** to the nearest microsecond rather than truncated - the
export scales a :meth:`~datetime.datetime.timestamp` float by 1e9, whose precision at today's epoch is about 256 ns,
and rounding lands back on the microsecond it came from. The duration, in turn, is the difference of the two
timestamps and stays exact, because the performance counter that measured it ran in another process.

.. _TRACING/OTLP/Import/Validation:

Validation
==========

A document is validated against the JSON schema :ref:`OTLP-Traces v1.0 <SCHEMAS/OTLP-Traces-v1.0>` before anything is
read. Every violation is reported - as one note of a :exc:`~pyTooling.Tracing.TracingError`, naming its position in
the document:

.. code-block:: text

   TracingError: OTLP/JSON document isn't valid according to JSON schema 'OTLP-Traces-v1.0.schema.json'.
     document/resourceSpans/0/scopeSpans/0/spans/0/spanId: 'abc' does not match '^(?!0{16}$)[0-9a-fA-F]{16}$'
     document/resourceSpans/0/scopeSpans/0/spans/0/kind: 'internal' is not of type 'integer'

The schema states what OTLP's JSON encoding requires, and allows fields of unknown names, which a receiver ignores.
What a schema can't state is checked while the document is read, and raises a
:exc:`~pyTooling.Tracing.TracingError` naming the field:

* two spans of a trace with the same ``spanId`` (:exc:`~pyTooling.Tracing.DuplicateSpanError`), or two attributes
  with the same key,
* more than one span of a trace without a ``parentSpanId`` (:exc:`~pyTooling.Tracing.DuplicateTraceError`), or spans
  referencing each other in a cycle (:exc:`~pyTooling.Tracing.SpanCycleError`),
* a span with one timestamp instead of both or neither, or ending before it starts,
* a timestamp a :class:`~datetime.datetime` can't hold,
* a span or an event without a name, an event without ``timeUnixNano``, an attribute without a value - this data
  model has no unnamed timespans, no undated events and no empty attributes.

What is *accepted* although the export never writes it: an upper-case identifier - normalized to lower case, so its
references still resolve - an ``intValue`` or ``timeUnixNano`` written as a JSON number instead of a string, a
``doubleValue`` of ``"NaN"`` or ``"Infinity"``, an integer where a double is expected, an empty ``parentSpanId``
instead of an absent one, a missing list instead of an empty one, base64 in the URL-safe alphabet or without its
padding, and fields of unknown names, which are ignored. Each of those is proto3's JSON mapping being read as it is
written, which is what a document from another producer looks like.


.. _TRACING/OTLP/Collection:

Collecting traces
#################

A document is not a trace. It carries whatever spans a producer had to hand, and two things follow from that:

* it may hold **several traces** at once, and
* it may hold only **part** of a trace. A distributed execution is exported by each process separately, so the
  timespan enclosing a span is often in a different document than the span itself.

A :class:`~pyTooling.Tracing.TraceCollection` holds both cases. It keeps the traces whose root span has arrived, and
the **fragments** - timespans whose ``parentSpanId`` names a span nothing has delivered yet. A fragment is a real
timespan with its own sub-spans; only its place in the tree is unknown. Its root is a
:class:`~pyTooling.Tracing.Fragment`, which keeps the identifiers of its trace and of the parent it is waiting for
(:attr:`~pyTooling.Tracing.Fragment.TraceID`, :attr:`~pyTooling.Tracing.Fragment.ParentSpanID`), and the timespans
below it name the fragment as their :attr:`~pyTooling.Tracing.Span.Trace` until the parent arrives.

.. code-block:: python

   from pathlib import Path
   from pyTooling.Tracing import TraceCollection

   collection = TraceCollection.ReadOTLPJSONFile(Path("frontend.json"))
   collection.AddOTLPJSONFile(Path("worker.json"))
   collection.AddOTLPJSONFile(Path("database.json"))

   for trace in collection:
     print("\n".join(trace.Format()))

   if collection.HasFragments:
     print(f"{collection.FragmentCount} timespans are still waiting for their parent.")

The three documents may be added in **any order**. Each one is linked in both directions: a fragment it brings finds
a parent that arrived earlier, and a span it brings collects the fragments that were waiting for it. When a fragment
is attached, its parent's sub-spans are re-sorted by start time, so the reassembled trace reads like a local one
instead of like the order the files happened to be read in.

.. _TRACING/OTLP/Collection/Lookup:

Looking things up
=================

Both indexes are keyed by identifier, which is what makes the linking possible - and what makes the collection
useful on its own:

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Expression
     - Yields
   * - ``collection[traceID]``
     - the :class:`~pyTooling.Tracing.Trace`, for an identifier of 32 hex digits
   * - ``collection[spanID]``
     - the :class:`~pyTooling.Tracing.Span`, for an identifier of 16 hex digits - fragments included
   * - :attr:`~pyTooling.Tracing.TraceCollection.Traces` / :attr:`~pyTooling.Tracing.TraceCollection.Fragments`
     - the complete traces, and the root timespan of each fragment
   * - :meth:`~pyTooling.Tracing.TraceCollection.TraceIDOfSpan`
     - which trace a timespan belongs to - for a timespan of a fragment too, whose trace's root span hasn't arrived
   * - ``for trace in collection`` / ``len(collection)``
     - the **complete** traces; a fragment is not a trace and is neither iterated nor counted as one

A trace identifier is 32 hex digits and a span identifier is 16, so which of the two indexes ``[...]`` searches
follows from the length. The two can't be confused. An identifier nothing has delivered raises a
:exc:`~pyTooling.Tracing.TraceNotFoundError` or a :exc:`~pyTooling.Tracing.SpanNotFoundError`, both a
:exc:`LookupError`; an identifier of another length raises a :exc:`ValueError`.

.. _TRACING/OTLP/Collection/Writing:

Writing a collection back
=========================

:meth:`~pyTooling.Tracing.TraceCollection.ToOTLPJSON` writes every trace as its own ``resourceSpans`` entry, and a
fragment into the entry of the trace it belongs to - carrying the ``parentSpanId`` it is waiting for, so reading the
document back produces the same fragment rather than a second root span. A trace whose root span never arrived has
no name to report, so its ``service.name`` is its trace identifier.

.. topic:: Which entry point?

   Use :meth:`Trace.FromOTLPJSON <pyTooling.Tracing.Trace.FromOTLPJSON>` when the document holds one complete trace
   and a :class:`~pyTooling.Tracing.Trace` is what the caller wants - it rejects anything else rather than returning
   half a tree. Use :meth:`TraceCollection.FromOTLPJSON <pyTooling.Tracing.TraceCollection.FromOTLPJSON>` when the
   document is whatever a collector handed over.


.. _TRACING/CI:

CI Pipelines
############

:mod:`pyTooling.Tracing.CI` reads the timing of a CI pipeline into a trace, built from
:ref:`recorded timespans <TRACING/Recorded>`. A trace read this way renders and exports like any other, so the time
a pipeline spends waiting for runners and running jobs and steps can be inspected in the same viewers.

A service's reader builds such a trace: :external+pyToolGitHub:ref:`pyTooling.GitHub <VIS/PipelineTrace>` reads a GitHub
Actions workflow run through the GitHub REST API.


.. _TRACING/Render:

Rendering
#########

A trace renders as a **Gantt chart**: one row per timespan, in the tree's order and indented by depth.

.. code-block:: python

   from pathlib import Path
   from pyTooling.Tracing.Render import GanttLayout, StepExclusion, ciSpanFilter
   from pyTooling.Tracing.Render.Matplotlib import MatplotlibRenderer

   layout = GanttLayout(trace, spanFilter=ciSpanFilter(excludeSteps=StepExclusion.Skipped))
   MatplotlibRenderer(layout).Write(Path("report/Pipeline.svg"))

**Laying out and drawing are two objects.** :class:`~pyTooling.Tracing.Render.GanttLayout` arranges the timespans,
and a :class:`~pyTooling.Tracing.Render.Renderer` draws what it arranged - so a second backend draws the same chart
without repeating the arrangement. The layout:

* A bar keeps the times it was built from: :attr:`~pyTooling.Diagram.Gantt.Bar.Begin` and
  :attr:`~pyTooling.Diagram.Gantt.Bar.End` are what the trace recorded, while
  :attr:`~pyTooling.Diagram.Gantt.Bar.BeginSinceOriginInSeconds` and
  :attr:`~pyTooling.Diagram.Gantt.Bar.EndSinceOriginInSeconds` are the same times as seconds after the trace began,
  which is the scale a chart is drawn on. A running timespan ends at the layout's current time.
* The pipeline and a called workflow are a line from their begin to their end, a job is a bar. A job's waiting
  timespan (``queued``) is a light gray bar in front of the job's bar. A job that didn't start yet has only its waiting
  bar, on a row of its own.
* A ``spanFilter`` hides timespans, and a hidden timespan hides its sub-spans. A filter created by
  :func:`~pyTooling.Tracing.Render.ciSpanFilter` hides the steps of CI jobs - all of them, the skipped ones, or none, as
  :class:`~pyTooling.Tracing.Render.StepExclusion` selects - and the jobs that were skipped. Steps outnumber jobs by
  far: a pipeline of 74 jobs has 1653 steps, 635 of them skipped.
* Bars are colored by category. :func:`~pyTooling.Tracing.Render.runnerCategory` names the runner image a job ran on,
  and the MSYS2 environment of a job using one, e.g. ``windows-2025 + UCRT64``, because such a job takes significantly
  longer than a native job on the same runner. The environment is taken from a successful step matching
  :data:`~pyTooling.Tracing.Render.MSYS2_SETUP_STEP`, like ``Setup MSYS2 for UCRT64``.

The legend summarizes the pipeline: when it started and finished, with the time zone; its wall time; its **runner
time** - the time all jobs ran, added up, which runners were occupied for; and per category the number of jobs and
their minimum, average and maximum waiting and running times. These statistics count every job that wasn't skipped,
independently of the filter.

The labels of the rows are aligned to the left and indented, so a step is visibly below its job. The legend is above the
rows, so it doesn't cover a bar. For :class:`~pyTooling.Tracing.Render.Matplotlib.MatplotlibRenderer`, parameter
``legendLocation`` chooses another place:

.. list-table::
   :header-rows: 1

   * - Location
     - Place of the legend
   * - ``outside upper left``, ``outside upper center``, ``outside upper right`` *(default)*
     - Above the rows. The chart is higher by the legend's height.
   * - ``outside lower left``, ``outside lower center``, ``outside lower right``
     - Below the time axis. The chart is higher by the legend's height.
   * - ``outside left upper``, ``outside center left``, ``outside left lower``
     - On the left side of the rows, which get narrower.
   * - ``outside right upper``, ``outside center right``, ``outside right lower``
     - On the right side of the rows, which get narrower.
   * - ``upper right``, ``lower left``, ``best``, ...
     - Within the rows, where the legend can cover bars. All names of matplotlib's parameter ``loc`` are accepted.

The time axis of :class:`~pyTooling.Tracing.Render.Matplotlib.MatplotlibRenderer` has a tick every 1, 2, 5, 10, 15 or
30 seconds or minutes, or every 1, 2, 4, 6 or 12 hours. It takes the smallest distance, which gives at most 12
intervals and keeps the labels of the ticks apart.

The renderer draws the layout. :meth:`~pyTooling.Tracing.Render.Renderer.Write` writes the chart to a file, in the
format the suffix names, and :meth:`~pyTooling.Tracing.Render.Renderer.Render` returns the backend's own object for
further changes - :class:`~pyTooling.Tracing.Render.Matplotlib.MatplotlibRenderer` a :class:`~matplotlib.figure.Figure`,
which isn't registered with :mod:`~matplotlib.pyplot`, so no display is needed. It writes SVG, PNG and PDF, and
matplotlib is an optional dependency, installed by the extra ``pyTooling[diagram]`` together with :term:`plotly`,
which draws the same chart as an interactive HTML page - see :ref:`TRACING/Render/Plotly`.

What no drawing library decides is decided once, on the base-class: the color of every category
(:meth:`~pyTooling.Tracing.Render.Renderer.Color`), the chart's title, and the texts of the legend
(:meth:`~pyTooling.Tracing.Render.Renderer.LegendTitle` and
:meth:`~pyTooling.Tracing.Render.Renderer.LegendLabel`). A renderer for another backend derives from
:class:`~pyTooling.Tracing.Render.Renderer`, names the file formats it writes in
:attr:`~pyTooling.Tracing.Render.Renderer.FORMATS`, and implements two methods:
:meth:`~pyTooling.Tracing.Render.Renderer.Render` and ``_Write``.

In an SVG file, every bar or line is a group with the identifier ``span-<SpanID>``, a waiting bar
``span-<SpanID>-queued``, the end marks of a line ``span-<SpanID>-ends`` and a row's label ``label-<SpanID>``.
Together with :attr:`~pyTooling.Tracing.Render.GanttRow.ParentSpanID`, a script can find all elements below a called
workflow.

.. _TRACING/Render/Collapsible:

Collapsible SVG
===============

With ``collapsible=True``, :class:`~pyTooling.Tracing.Render.Matplotlib.MatplotlibRenderer` adds a script to an SVG
file: clicking the label, bar or line of a row with sub-rows hides the rows below it - a called workflow's jobs, or a
job's steps - and moves the following rows up. A second click shows them again, and a marker in front of the label
shows the state.

.. code-block:: python

   layout = GanttLayout(trace, spanFilter=ciSpanFilter(excludeSteps=StepExclusion.Skipped))
   MatplotlibRenderer(layout, collapsible=True).Write(Path("report/Pipeline.svg"))

The rows of the kinds in ``collapsedKinds`` start collapsed - jobs by default, so a chart with steps opens as compact
as one without them. The script runs where an SVG file is a document: opened in a browser, or embedded by
``<object>`` or inline. An SVG file shown as an image - by ``<img>``, in Markdown or in a pipeline's job summary - is
static and shows every row expanded.

The script and its stylesheet are resource files, :file:`CollapsibleGantt.js` and :file:`CollapsibleGantt.css` in
:mod:`pyTooling.Resources.Tracing`, whose content is embedded, so the SVG file stays self-contained.
:func:`~pyTooling.Common.getResourceFile` returns their paths, e.g. to use them in a page of your own.


.. _TRACING/Render/Cartesian2D:

SVG, TikZ, PNG and PDF by Cartesian2D
=====================================

:class:`~pyTooling.Tracing.Render.Cartesian2D.Cartesian2DRenderer` draws the chart with :mod:`pyTooling.Cartesian2D`.
:meth:`~pyTooling.Tracing.Render.Cartesian2D.Cartesian2DRenderer.Render` returns a
:class:`~pyTooling.Cartesian2D.Groups.Canvas2D`, to which further shapes can be added.
:meth:`~pyTooling.Tracing.Render.Renderer.Write` writes an SVG image (``.svg``) or a TikZ picture for LaTeX (``.tex``,
``.tikz``) without a third-party package. PNG and PDF files need :term:`matplotlib`.

.. code-block:: python

   from pyTooling.Tracing.Render.Cartesian2D import Cartesian2DRenderer

   layout = GanttLayout(trace, spanFilter=ciSpanFilter(excludeSteps=StepExclusion.Skipped))
   Cartesian2DRenderer(layout, width=900).Write(Path("report/Pipeline.svg"))

.. pytooling:canvas::
   :caption: A pipeline of three jobs and a called workflow, whose last job is still running.

   from ExampleDrawings import drawGanttChart

   canvas = drawGanttChart()

* The names are indented by their depth, and the names of the pipeline and the called workflows are bold.
* The time axis has primary ticks with a label, which are round in seconds, minutes or hours, and secondary ticks
  between them. For a trace shorter than a few seconds, they are parts of a second.
* A waiting bar is gray, and the bar of a running job is hatched in the color of its category.
* The duration is written beside a bar or line, if there is room. It's also in the tooltip, which a browser shows for an
  SVG image embedded inline, together with the begin, the end, and the category.
* The legend is below the chart, so it covers no bars. ``hasLegend=False`` leaves it out.
* Texts, axis and lines have the color of the surrounding text, so an SVG image embedded inline fits a light and a dark
  page. Fonts, lines and stripes are chosen by a :class:`~pyTooling.Cartesian2D.Components.Style.DiagramStyle`.
* The chart is a :class:`~pyTooling.Cartesian2D.Components.Diagram.DiagramBox`. Its parts have CSS classes in the SVG
  image (:ref:`STRUCT/Cartesian2D/Components/DiagramParts`). The bars, lines and names have the same identifiers as in
  the image by matplotlib. The end marks of a line are in the group of the line.

.. attention::

   An SVG image can't have control characters, like the one starting a terminal's escape sequence. In the name of a
   timespan, each is replaced by the character ``U+FFFD``, and an
   :class:`~pyTooling.Cartesian2D.Render.UnsupportedCharacterWarning` is reported to the
   :class:`~pyTooling.Warning.WarningCollector`. A line break is replaced by a space.

   All other characters are written as is, also emoji. A TikZ picture with emoji needs LuaLaTeX, and a font with emoji
   in the document (:ref:`RENDER/Cartesian2D/TikZ/Characters`).


.. _TRACING/Render/Plotly:

Interactive HTML
================

:class:`~pyTooling.Tracing.Render.Plotly.PlotlyRenderer` draws the chart with :term:`plotly` and writes it as an HTML
page, or as the plotly figure's JSON, chosen by the file's suffix. :meth:`~pyTooling.Tracing.Render.Renderer.Render`
returns a plotly figure for further changes. It draws the same layout as the matplotlib renderer, and the colors and
legend come from the same base-class, so both charts look alike.

.. code-block:: python

   from pyTooling.Tracing.Render.Plotly import PlotlyRenderer

   layout = GanttLayout(trace, spanFilter=ciSpanFilter(excludeSteps=StepExclusion.Skipped))
   PlotlyRenderer(layout).Write(Path("report/Pipeline.html"))

The page can be zoomed and panned. Hovering a bar or line shows the timespan's name, its absolute begin and end, and its
duration, and a click on a legend entry hides or shows a category's bars. The page embeds plotly's JavaScript library -
about 4 MiB - so it works offline, e.g. downloaded from a pipeline's artifacts;
``includePlotlyJS=PlotlyJavaScript.CDN`` (:class:`~pyTooling.Tracing.Render.Plotly.PlotlyJavaScript`) loads the
library from plotly's CDN instead.

The time axis is a date axis showing the time since the trace began as ``hh:mm:ss``, so its ticks adapt when zooming.
For a trace longer than a day, the ticks start again at ``00:00:00``.


.. _TRACING/Competitors:

Competing Solutions
###################

:mod:`pyTooling.Tracing` is no replacement for OpenTelemetry's SDK: it records the timespans a program states itself
and writes them as an OTLP document, which OpenTelemetry's backends read. The packages below are compared for the
three things this package does - recording a trace, reading a CI pipeline into one, and drawing it as a Gantt chart.

Outside Python, a CI pipeline becomes a trace by the GitHub receiver of the OpenTelemetry Collector - fed by GitHub's
webhooks, it traces runs as they happen - or by the GitHub Action ``otel-export-trace-action``, which exports a run to
an OTLP endpoint. A trace exported as OTLP is shown by trace viewers like Jaeger and Perfetto.


.. _TRACING/Competitors/OpenTelemetry:

OpenTelemetry SDK
=================

Source: :gh:`opentelemetry-python <open-telemetry/opentelemetry-python>`, on PyPI as :pypi:`opentelemetry-sdk` and the
OTLP exporters. Version 1.46.2, compared in January 2027.

.. rubric:: Disadvantages

* The SDK and its OTLP/HTTP exporter install 16 packages, among them :pypi:`protobuf`.
* OTLP/JSON is written by separate exporters, which are still beta releases
  (:pypi:`opentelemetry-exporter-otlp-json-http`, :pypi:`opentelemetry-exporter-otlp-json-file`).
* There is no rendering of a trace; a backend - Jaeger, Grafana Tempo - shows it.

.. rubric:: Standoff

* Both write OTLP, so a trace of this package and a trace of the SDK reach the same collector and viewers.
* Both accept times measured elsewhere: the SDK takes a ``start_time`` and an ``end_time`` for a span.
* A ``with``-statement records a timespan and attaches it to the active one.

.. rubric:: Advantages

* It's the standard of the CNCF, with instrumentation for many libraries and frameworks.
* It has context propagation between processes, sampling, batching, and exporters for gRPC and many backends.
* A span can link to spans of other traces.
* It records metrics and logs, too.


.. _TRACING/Competitors/otlp-json:

otlp-json
=========

Source: :pypi:`otlp-json`. Version 1.0.1, compared in January 2027.

.. rubric:: Disadvantages

* It encodes the spans of OpenTelemetry's SDK, so the SDK records them.
* It only writes spans. It doesn't read an OTLP document.

.. rubric:: Standoff

* It writes OTLP/JSON without any dependency of its own.

.. rubric:: Advantages

* A program using OpenTelemetry's SDK already needs to call a single function (``encode_spans()``), and its recorded
  spans, also those of instrumented libraries, are written.


.. _TRACING/Competitors/Profilers:

Profilers
=========

Source: :gh:`VizTracer <gaogaotiantian/viztracer>`, :gh:`pyinstrument <joerick/pyinstrument>`.
Versions 2.0.0 and 5.1.4, compared in January 2027.

.. rubric:: Disadvantages

* They record every function call - or samples of them -, and they don't write OTLP.
* pyinstrument doesn't record timespans named by the program.

.. rubric:: Standoff

* VizTracer records a timespan named by the program in a ``with``-statement, too (``log_event()``).
* pyinstrument writes an HTML page, as this package does for a chart.

.. rubric:: Advantages

* Nothing in the code has to be changed, and each comes with a viewer for its own format.
* They show which function needs the time, without deciding before what to measure.
* VizTracer records threads and child processes without further code.


.. _TRACING/Competitors/Gantt:

Gantt Charts
============

Source: :gh:`plotly <plotly/plotly.py>` (``plotly.express.timeline``), :gh:`matplotlib <matplotlib/matplotlib>`
(``Axes.broken_barh``). Versions 7.3.0 and 3.11.2, compared in January 2027.

.. rubric:: Disadvantages

* A timeline of plotly or matplotlib draws the bars it is given: the rows, their order and indentation, the waiting
  bars, the colors per category and the statistics of the legend are left to the caller.

.. rubric:: Standoff

* The charts of this package are drawn by plotly and matplotlib. So the same file formats are written, and a chart drawn
  by plotly is interactive in a browser.

.. rubric:: Advantages

* They draw a timeline of any data, not only of a trace, e.g. from a table of pandas.
* They draw many other kinds of charts, and combine several of them in one figure.
