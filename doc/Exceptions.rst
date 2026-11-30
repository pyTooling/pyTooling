.. _EXCEPTION:

Overview
########

.. #contents:: Table of Contents
   :depth: 2

The :mod:`pyTooling.Exceptions` package provides the base-classes every other exception in ``pyTooling`` derives
from, and a small set of predefined exceptions for situations that occur in almost every application: a missing
environment variable, an unsupported platform, an unconfigured setting, an invalid configuration, an optional
dependency that was not installed, and a state the program's design rules out. Common bases classify the errors every
data structure raises - a duplicate, an element already in a hierarchy, an element of another data structure - across
packages.

Packages and frameworks building on ``pyTooling`` are meant to derive from these rather than from
:exc:`Exception <python:Exception>` directly, so an application can catch everything raised by its stack with a
single clause.

.. note::

   Exception classes carry the suffix ``***Error``, following :pep:`8`: *"you should use the suffix `Error` on your
   exception names (if the exception actually is an error)"*. The suffix ``***Exception`` is reserved for a
   package's own base-exception — :exc:`ToolingException` here.


.. _EXCEPTION/Base:

Exception Base Classes
######################


ExceptionBase
*************

The :exc:`ExceptionBase` is the base-class for all exceptions in ``pyTooling`` as well as derived packages and
frameworks.

It hands its message to :exc:`Exception <python:Exception>`, so :pycode:`ex.args` is :pycode:`(message, )` and
:pycode:`str(ex)` returns the message, as for any Python exception. It adds three read-only properties:

* :pycode:`Message` — the message, the first element of :attr:`~BaseException.args`.
* :pycode:`HasNotes` — whether any note attached with :meth:`~BaseException.add_note` exists. :pycode:`__notes__`
  only exists once the first note was added, so testing this property is safer than testing the attribute.
* :pycode:`Notes` — the attached notes as a tuple, empty when there are none.

.. code-block:: Python

   from pyTooling.Exceptions import ExceptionBase

   class MyPackageError(ExceptionBase):
     """Base-exception of all exceptions raised by 'myPackage'."""


ToolingException
****************

The :exc:`ToolingException` is the base-exception for errors raised by ``pyTooling``'s *own* features — the
package-level bases such as :exc:`~pyTooling.Graph.GraphError` and :exc:`~pyTooling.Tree.TreeError` derive from it.

It is the one class that keeps the ``***Exception`` suffix, because it names a package rather than an error.
Applications deriving their own hierarchy use :exc:`ExceptionBase`; :exc:`ToolingException` marks *"this came out
of pyTooling itself"*.


.. _EXCEPTION/CommonBases:

Common Bases
############

Some errors occur in every data structure: an element is added twice, an element is added to a hierarchy while it's
already part of one, an element is used together with an element of another data structure, an element isn't a
direct child of the element it's removed from, an element is removed while other elements still use it, an element is
of an unexpected kind, or several elements match where one is expected. A package raises its own exception for each -
derived from its base-exception - and adds a common base as a second base-class. So a caller catches all duplicates of
all packages by one clause, all errors of one package by its base-exception, or one error by its own class.

.. list-table::
   :header-rows: 1

   * - Common base
     - Raised when
     - In pyTooling
   * - :exc:`DuplicateElementError`
     - an element of the same kind and key exists already.
     - :exc:`~pyTooling.Graph.DuplicateVertexError`, :exc:`~pyTooling.Graph.DuplicateEdgeError`,
       :exc:`~pyTooling.ControlFlow.DuplicateBlockError`, :exc:`~pyTooling.ControlFlow.DuplicateEdgeError`,
       :exc:`~pyTooling.CallGraph.DuplicateFunctionError`
   * - :exc:`AlreadyInHierarchyError`
     - an element is already part of a hierarchy.
     - :exc:`~pyTooling.Tree.AlreadyInTreeError`
   * - :exc:`NotInSameHierarchyError`
     - an element is used together with an element of another data structure: it's valid, but its ownership is wrong.
     - :exc:`~pyTooling.Graph.NotInSameGraph`, :exc:`~pyTooling.Tree.NotInSameTreeError`,
       :exc:`~pyTooling.LinkedList.NotInSameListError`
   * - :exc:`NotAChildError`
     - an element is not a direct child of the element it's removed from: a grandchild is in the same hierarchy, but
       not a child.
     - :exc:`~pyTooling.Tree.NotAChildError`
   * - :exc:`InUseError`
     - an element is removed from a data structure, but other elements still use it.
     - none yet (pyVHDLModel: ``LibraryInUseError``)
   * - :exc:`EmptyError`
     - an operation needs at least one element, but a data structure has none.
     - :exc:`~pyTooling.Cartesian2D.Groups.EmptyGroupError`
   * - :exc:`UnknownKindError`
     - an element is of a kind, which a data structure or an operation doesn't expect at its place.
     - none yet (pyVHDLModel: ``UnknownSymbolKindError``, ``UnknownSecondaryUnitKindError``)
   * - :exc:`AmbiguousError`
     - several elements match, where exactly one is expected.
     - none yet (pyVHDLModel: ``AmbiguousTopLevelError``)
   * - :exc:`InternalError`
     - a program reached a state its design rules out: it has a bug (see :ref:`below <EXCEPTION/InternalError>`).
     - :exc:`~pyTooling.Tree.InternalError`, :exc:`~pyTooling.Graph.InternalError`,
       :exc:`~pyTooling.LinkedList.InternalError`
   * - :exc:`DataInconsistencyError`
     - data violates an invariant the program itself maintains. It's an :exc:`InternalError`.
     - none yet
   * - :exc:`InvalidOperationError`
     - an operation isn't valid for an object, e.g. copying an origin. It's a :exc:`RuntimeError`.
     - raised directly by :meth:`Origin2D.Copy() <pyTooling.Cartesian2D.Origin2D.Copy>` and
       :meth:`Origin3D.Copy() <pyTooling.Cartesian3D.Origin3D.Copy>`

.. code-block:: Python

   from pyTooling.Exceptions import DuplicateElementError, ExceptionBase

   class ModelError(ExceptionBase):
     """Base-exception of a data model."""

   class DuplicateItemError(ModelError, DuplicateElementError):
     """The exception is raised when the model already contains an item of the same ID."""

   try:
     model.AddItem(item)
   except DuplicateElementError as ex:
     print(f"Skipped: {ex}")

.. note::

   The common bases derive from :exc:`Exception <python:Exception>` and have no initializer of their own. The
   package's base-exception - :exc:`ExceptionBase` or :exc:`ToolingException` - stores the message, as without the
   common base.


.. _EXCEPTION/Predefined:

Predefined Exceptions
#####################

Predefined exceptions of ``pyTooling.Exceptions``.

.. rubric:: Inheritance diagram:

.. inheritance-diagram:: pyTooling.Exceptions
   :parts: 1


EnvironmentVariableError
************************

The :exc:`EnvironmentVariableError` is raised when an environment variable the program depends on is not set.

Use it where the variable is *required*: a program that cannot proceed without ``JAVA_HOME`` should say so once, by
name, instead of failing later with a path error that does not mention the variable at all.

.. code-block:: Python

   from os import environ
   from pyTooling.Exceptions import EnvironmentVariableError

   if (javaHome := environ.get("JAVA_HOME")) is None:
     raise EnvironmentVariableError("Environment variable 'JAVA_HOME' is not set.")

.. hint::

   Until ``v9.0.0`` this class was called ``EnvironmentException``. It was **not** renamed to ``EnvironmentError``,
   because that name is a builtin — a deprecated alias of :exc:`OSError <python:OSError>` — and would have shadowed
   it on import.


ConfigurationError
******************

The :exc:`ConfigurationError` is raised when a configuration is invalid: an unknown key, a value of the wrong type,
a setting that contradicts another one.

It is the base-exception for configuration problems in ``pyTooling`` **and in packages building on it**, so an
application reading configuration from several sources can catch them all with one clause instead of one per
package. :mod:`pyTooling.Configuration` derives :exc:`~pyTooling.Configuration.KeyNotFoundError`,
:exc:`~pyTooling.Configuration.UnsupportedValueTypeError`, :exc:`~pyTooling.Configuration.InterpolationError` and
:exc:`~pyTooling.Configuration.PathExpressionError` from it.

Attach the details as notes rather than folding them into the message — the value that was rejected, the file it
came from, and the values that would have been accepted are three separate facts:

.. code-block:: Python

   from pyTooling.Exceptions import ConfigurationError

   ex = ConfigurationError(f"Unknown log level '{value}'.")
   ex.add_note(f"Configuration file: {path}")
   ex.add_note(f"Allowed values: {', '.join(levels)}")
   raise ex


PlatformNotSupportedError
*************************

The :exc:`PlatformNotSupportedError` is raised when the program is running on a platform it has no implementation
for — a Windows-only registry lookup on Linux, a ``/proc`` reader on macOS.

Raise it where the branch would otherwise fall through silently, so the message names the platform instead of
leaving a :exc:`NameError <python:NameError>` further down:

.. code-block:: Python

   from pyTooling.Common import CurrentPlatform
   from pyTooling.Exceptions import PlatformNotSupportedError

   if CurrentPlatform.IsNativeWindows:
     ...
   elif CurrentPlatform.IsNativeLinux:
     ...
   else:
     raise PlatformNotSupportedError(f"Platform '{CurrentPlatform}' is not supported.")

.. seealso::

   :mod:`pyTooling.Platform`
      |rarr| Detecting the current platform, and its own
      :exc:`~pyTooling.Platform.UnknownPlatformError` for a platform that could not be identified at all.


NotConfiguredError
******************

The :exc:`NotConfiguredError` is raised when a setting that has no default was never configured — the program knows
the setting exists, and knows it has no value.

It differs from :exc:`ConfigurationError` in *what went wrong*: a configuration error means a value was given and
rejected, while this one means no value was given at all.

.. code-block:: Python

   from pyTooling.Exceptions import NotConfiguredError

   if self._installationDirectory is None:
     raise NotConfiguredError("Installation directory of tool 'GHDL' is not configured.")


MissingDependencyError
**********************

The :exc:`MissingDependencyError` is raised when an *optional* dependency is not installed. It derives from
:exc:`ToolingException` **and** :exc:`ImportError <python:ImportError>`: an ``except ImportError`` around an optional
import still catches it, and so does an ``except ToolingException`` handling pyTooling's own errors. Its
:attr:`~python:ImportError.name` is the missing package.

Some modules need a package ``pyTooling`` does not install by default. Importing such a module without its
dependency raises this exception, and it carries what to install and which extra provides it:

.. code-block:: Python

   from pyTooling.Exceptions import MissingDependencyError

   try:
     from ruamel.yaml import YAML
   except ImportError as ex:  # pragma: no cover
     raise MissingDependencyError(dependency="ruamel.yaml", extra="yaml") from ex

The extra is ``pyTooling``'s by default. A package building on pyTooling raises the exception for its own optional
dependencies too and names itself with parameter ``package``, so the note offers ``VHDLDomain[diagram]`` instead of
``pyTooling[diagram]``:

.. code-block:: Python

   from pyTooling.Exceptions import MissingDependencyError

   try:
     from matplotlib import pyplot
   except ImportError as ex:  # pragma: no cover
     raise MissingDependencyError(dependency="matplotlib", extra="diagram", package="VHDLDomain") from ex

:class:`~pyTooling.TerminalUI.TerminalApplication` prints it with
:meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintMissingDependencyError`, which names the package and
the command that installs it — and, unlike the other exception printers, does *not* invite a bug report, because
nothing is wrong with the program.


.. _EXCEPTION/InternalError:

InternalError
*************

The :exc:`InternalError` is raised when a program reached a state its design rules out: the program has a bug, not
its input. It replaces an ``assert`` statement in normal code - an assertion disappears with ``python -O``, and
without it, the user sees a bare :exc:`AssertionError <python:AssertionError>` that doesn't say so.

Often the check isn't needed at all: a typed accessor - e.g. a method returning only the items of one type - gives the
type-checker what an ``isinstance`` check narrows to. Where no such accessor exists, check and raise:

.. code-block:: Python

   from pyTooling.Exceptions import InternalError

   if not isinstance(item, Question):
     ex = InternalError(f"Item '{item.Id}' isn't a question.")
     ex.add_note("Please report this as a bug.")
     raise ex

It's one of the common bases: it derives from :exc:`Exception <python:Exception>` directly, and a package mixes it into
its own internal error. The internal errors of :mod:`pyTooling.Tree`, :mod:`pyTooling.Graph` and
:mod:`pyTooling.LinkedList`, raised when a data structure corruption is detected, derive from it and from their
package's base-exception, e.g. :exc:`~pyTooling.Tree.InternalError` from :exc:`~pyTooling.Tree.TreeError` and
:exc:`InternalError`. So a caller catches the internal errors of all packages by one clause.

:exc:`DataInconsistencyError` is an :exc:`InternalError` for data violating an invariant the program itself
maintains, e.g. a cross-reference naming an item, which doesn't exist, although the data passed its validation.

The topmost exception handler of a :class:`~pyTooling.TerminalUI.TerminalApplication` passes it to
:meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintException` like any unexpected exception, which prints its
notes, its cause, its traceback and, if the application names an issue tracker, an invitation to report the bug.


OverloadResolutionError
***********************

The :exc:`OverloadResolutionError` is raised when no overload of a dispatched method matches the given arguments.
It derives from :exc:`Exception <python:Exception>` directly, because it reports a call that cannot be resolved
rather than a failure inside a feature.

.. seealso::

   Base exception class :exc:`ExceptionBase`
      Base class for all exceptions.
   Base exception class :exc:`ToolingException`
      Base class for exceptions raised by pyTooling itself.
