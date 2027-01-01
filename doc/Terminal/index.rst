.. _TERM:

Terminal
########

.. grid:: 2

   .. grid-item::
      :columns: 6

      A set of helpers to implement a text user interface (TUI) in a terminal.

      The package is built on the idea that a command line program emits **one line of text per message**, and that
      every message has a :ref:`severity <TERM/Severity>`: a normal message, a warning, an error, a debug message, ...
      The severity decides three things at once: whether the message is visible at the configured verbosity, how it is
      formatted and colored, and whether it is written to ``STDOUT`` or ``STDERR``.

      An application derives from :ref:`TerminalApplication <TERM/TerminalApplication>` and writes its messages with the
      matching ``Write*`` method. Coloring is provided by
      :gh:`colorama <tartley/colorama>`, so an application doesn't handle escape sequences itself.

   .. grid-item::
      :columns: 6

      .. code-block:: Python

         from typing               import ClassVar

         from pyTooling.TerminalUI import TerminalApplication

         class Application(TerminalApplication):
           HEADLINE: ClassVar[str] = "My Application"

           def Run(self) -> None:
             self._PrintHeadline()
             self.WriteQuiet("Always visible.")
             self.WriteNormal("A normal message.")
             self.WriteVerbose("Only with --verbose.")
             self.WriteDebug("Only with --debug.")
             self.WriteWarning("A warning.")
             self.ExitOnPreviousWarnings()

         def main() -> NoReturn:
           program = Application()
           program.Configure(verbose=("-v" in argv or "--verbose" in argv))

           try:
             program.Run()
           except BrokenPipeError:
             program.ExitOnBrokenPipe()
           except Exception as ex:
             program.PrintException(ex)

         if __name__ == "__main__":
           main()


.. _TERM/Classes:

Classes at a Glance
*******************

+---------------------------------------------------------------+---------------------------------------------------------------------------+
| **Class**                                                     | **Purpose**                                                               |
+===============================================================+===========================================================================+
| :ref:`TerminalBaseApplication <TERM/TerminalBaseApplication>` | Colors, terminal size, low-level writing, exiting and exception printing. |
+---------------------------------------------------------------+---------------------------------------------------------------------------+
| :ref:`TerminalApplication <TERM/TerminalApplication>`         | Line-based messages with severities, verbosity handling and counters.     |
+---------------------------------------------------------------+---------------------------------------------------------------------------+
| :ref:`Severity <TERM/Severity>`                               | The severity levels a message can have.                                   |
+---------------------------------------------------------------+---------------------------------------------------------------------------+
| :ref:`Mode <TERM/Mode>`                                       | Which stream (``STDOUT``/``STDERR``) a severity is written to.            |
+---------------------------------------------------------------+---------------------------------------------------------------------------+
| :ref:`Line <TERM/Line>`                                       | A single message: text, severity, indentation and timestamp.              |
+---------------------------------------------------------------+---------------------------------------------------------------------------+
| :ref:`ILineTerminal <TERM/ILineTerminal>`                     | Mixin giving any class the ``Write*`` methods of an attached terminal.    |
+---------------------------------------------------------------+---------------------------------------------------------------------------+


.. _TERM/Terminal:
.. _TERM/TerminalBaseApplication:

TerminalBaseApplication
***********************

:class:`~pyTooling.TerminalUI.TerminalBaseApplication` is the base-class of every terminal application. It handles
color support, the terminal's size, writing to the standard streams, and leaving the program.

.. admonition:: Singleton

   The class is created with ``ExtendedType(singleton=True)``, so a class is instantiated **once**: every further
   ``Application()`` returns the same object. That is what allows helper classes to reach the terminal without it being
   passed around, but it also means state - written lines, message counters - survives. In unit tests, give every
   testcase its own derived class instead of instantiating the same class twice.


.. _TERM/Colors:

Colored Output
==============

If ``STDOUT`` is a terminal, colorama is initialized in the constructor. The color palette is offered as a dictionary
in the class variable :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.FOREGROUND`. Besides plain colors (``RED``,
``DARK_RED``, ``GREEN``, ``YELLOW``, ``MAGENTA``, ``BLUE``, ``CYAN``, ``GRAY``, ``WHITE``, ``NOCOLOR``, ...), the
palette contains the semantic entries ``HEADLINE``, ``WARNING`` and ``ERROR``. If colorama isn't installed, every entry
is an empty string, so the same code emits uncolored text.

The constructor decides per stream whether messages are colored, so a redirected output - a pipe, a file - doesn't
contain escape sequences:

+---------------------------------------+------------------------------------------------------------------+
| **Condition**                         | **Colors**                                                       |
+=======================================+==================================================================+
| ``NO_COLOR`` is set and not empty     | Off for ``STDOUT`` and ``STDERR``.                               |
+---------------------------------------+------------------------------------------------------------------+
| ``FORCE_COLOR`` is set and not empty  | On for ``STDOUT`` and ``STDERR``.                                |
+---------------------------------------+------------------------------------------------------------------+
| otherwise                             | On for a stream that is a terminal, off for a redirected stream. |
+---------------------------------------+------------------------------------------------------------------+

``NO_COLOR`` (`no-color.org <https://no-color.org/>`__) is checked first, then ``FORCE_COLOR``
(`force-color.org <https://force-color.org/>`__), as Python itself does for its colored tracebacks.

The resulting palettes are :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.StdOutColors` and
:attr:`~pyTooling.TerminalUI.TerminalBaseApplication.StdErrColors`: every entry of
:attr:`~pyTooling.TerminalUI.TerminalBaseApplication.FOREGROUND`, or an empty string for each entry if the stream's
colors are off. The messages of :class:`~pyTooling.TerminalUI.TerminalApplication` and the exception printers use
them. An application writing colored text itself uses them as the keyword arguments of a :meth:`str.format` call:

.. code-block:: Python

   self.WriteLineToStdErr("{RED}[ERROR] {message}{NOCOLOR}".format(message="It failed.", **self.StdErrColors))

.. hint::

   colorama is an optional dependency, installed with the extra ``pyTooling[terminal]``. Without it, the package
   imports as well, but writes uncolored text.


.. _TERM/Size:

Terminal Size
=============

:attr:`~pyTooling.TerminalUI.TerminalBaseApplication.Width` and
:attr:`~pyTooling.TerminalUI.TerminalBaseApplication.Height` return the terminal's size in characters, as determined
once in the constructor by :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.GetTerminalSize`. That static method
supports native Windows (``kernel32.dll:GetConsoleScreenBufferInfo``) as well as Linux, macOS, FreeBSD, MinGW32/64,
UCRT64, Clang64 and Cygwin (``ioctl(TIOCGWINSZ)``, falling back to the environment variables ``COLUMNS`` and ``LINES``).
If the size can't be determined, ``(80, 25)`` is assumed; on an unsupported platform, a
:exc:`~pyTooling.Exceptions.PlatformNotSupportedError` is raised.


.. _TERM/LowLevelWriting:

Low-Level Writing
=================

Four methods write to the standard streams without any formatting, severity handling or verbosity check:
:meth:`~pyTooling.TerminalUI.TerminalBaseApplication.WriteToStdOut`,
:meth:`~pyTooling.TerminalUI.TerminalBaseApplication.WriteLineToStdOut`,
:meth:`~pyTooling.TerminalUI.TerminalBaseApplication.WriteToStdErr` and
:meth:`~pyTooling.TerminalUI.TerminalBaseApplication.WriteLineToStdErr`. They are the escape hatch for output that must
appear regardless of the configured log level - an error message from the topmost exception handler, for example.


.. _TERM/Exiting:

Exiting and Exit Codes
======================

:meth:`~pyTooling.TerminalUI.TerminalBaseApplication.Exit` uninitializes the colors and terminates the program;
:meth:`~pyTooling.TerminalUI.TerminalBaseApplication.FatalExit` does the same, but substitutes
:attr:`~pyTooling.TerminalUI.TerminalBaseApplication.FATAL_EXIT_CODE` when the given exit code is ``0``. The reserved
exit codes are class variables, so an application can override them:

+-------------------------------------------+-----------+-------------------------------------------------------------+
| **Class variable**                        | **Value** | **Used when**                                               |
+===========================================+===========+=============================================================+
| ``ERROR_EXIT_CODE``                       | 1         | A known error ended the application.                        |
+-------------------------------------------+-----------+-------------------------------------------------------------+
| ``COMMAND_LINE_ERROR_EXIT_CODE``          | 2         | The command line is wrong, e.g. a mistyped command.         |
+-------------------------------------------+-----------+-------------------------------------------------------------+
| ``BROKEN_PIPE_EXIT_CODE``                 | 141       | The reader of ``STDOUT`` closed the pipe.                   |
+-------------------------------------------+-----------+-------------------------------------------------------------+
| ``NOT_IMPLEMENTED_EXCEPTION_EXIT_CODE``   | 240       | An unimplemented function or abstract method was called.    |
+-------------------------------------------+-----------+-------------------------------------------------------------+
| ``UNHANDLED_EXCEPTION_EXIT_CODE``         | 241       | An exception reached the topmost exception handler.         |
+-------------------------------------------+-----------+-------------------------------------------------------------+
| ``MISSING_DEPENDENCY_EXIT_CODE``          | 242       | An optional dependency of the application is not installed. |
+-------------------------------------------+-----------+-------------------------------------------------------------+
| ``FATAL_EXIT_CODE``                       | 255       | A fatal message was written, or ``FatalExit()`` was called. |
+-------------------------------------------+-----------+-------------------------------------------------------------+


.. _TERM/ExceptionPrinting:

Printing Exceptions
===================

Three methods render an exception for a human reader instead of a Python traceback dump. Each of them prints the
exception, its notes (:meth:`BaseException.add_note`), the causing exception if there is one, the traceback, and finally
exits:

* :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintException` - for any :exc:`Exception`.
* :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintExceptionBase` - for a
  :exc:`~pyTooling.Exceptions.ExceptionBase`, a *known* exception that was nevertheless not handled.
* :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintNotImplementedError` - for a :exc:`NotImplementedError`.

.. code-block:: Python

   program = Application()
   try:
     program.Run()
   except ExceptionBase as ex:
     program.PrintExceptionBase(ex)
   except NotImplementedError as ex:
     program.PrintNotImplementedError(ex)
   except BrokenPipeError:
     program.ExitOnBrokenPipe()
   except Exception as ex:
     program.PrintException(ex)

:meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintException` and
:meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintExceptionBase` report the cause like the exception: its
type, message, notes and where it was raised, and its traceback after the exception's one. This matters for an
exception re-raised in another thread: a :exc:`~pyTooling.Warning.SupervisedThreadError` is raised by
:meth:`ThreadSupervisor.ReRaise() <pyTooling.Warning.ThreadSupervisor.ReRaise>` in the supervising thread, while its
cause's traceback shows where the error happened in the supervised thread.


.. _TERM/BrokenPipe:

Closed Pipes
============

When the reader of a pipe closes it early - ``program list | head -3`` - the output just isn't wanted anymore.
Command line programs like ``cat``, ``grep`` or ``git`` stop quietly then, and so does a
:class:`~pyTooling.TerminalUI.TerminalApplication`: it exits with
:attr:`~pyTooling.TerminalUI.TerminalBaseApplication.BROKEN_PIPE_EXIT_CODE` (141, 128 + ``SIGPIPE``, what a shell
reports for a program ended by ``SIGPIPE``) and writes nothing.

* :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintException` recognizes a :exc:`BrokenPipeError`, which was
  raised while the application wrote to ``STDOUT`` (e.g. :meth:`~pyTooling.TerminalUI.TerminalApplication.WriteNormal`),
  and exits quietly instead of printing it. A broken pipe to anything else, e.g. a subprocess, is printed as any
  exception.
* :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.Exit` flushes ``STDOUT`` first, so output left in its buffer
  can't fail at the end of the interpreter.
* :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.ExitOnBrokenPipe` points ``STDOUT`` to the null device, as the
  `Python documentation recommends <https://docs.python.org/3/library/signal.html#note-on-sigpipe>`__, and exits. The
  topmost exception handler calls it, so a broken pipe while writing to ``STDOUT`` directly, e.g. with :func:`print`,
  ends quietly too:

  .. code-block:: Python

     program = Application()
     try:
       program.Run()
     except BrokenPipeError:
       program.ExitOnBrokenPipe()
     except Exception as ex:
       program.PrintException(ex)


.. _TERM/ExitCodes:

Exit Codes
==========

A :class:`~pyTooling.TerminalUI.TerminalApplication` ends with one of these exit codes. Each one except ``0`` is a class
constant of :class:`~pyTooling.TerminalUI.TerminalBaseApplication`, so a derived class can change it.

.. list-table::
   :header-rows: 1
   :widths: 8 30 30 32

   * - Exit code
     - Constant
     - Meaning
     - Written by
   * - ``0``
     - 
     - success
     - :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.Exit`
   * - ``1``
     - :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.ERROR_EXIT_CODE`
     - a known error ended the application, e.g. an unreadable input file
     - the application itself, by :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.Exit`
   * - ``2``
     - :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.COMMAND_LINE_ERROR_EXIT_CODE`
     - the command line is wrong, e.g. a mistyped command
     - :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintArgumentError`,
       :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintException`
   * - ``141``
     - :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.BROKEN_PIPE_EXIT_CODE`
     - the reader of ``STDOUT`` closed the pipe, e.g. ``| head``
     - :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.ExitOnBrokenPipe`,
       :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintException`,
       :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.Exit`
   * - ``240``
     - :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.NOT_IMPLEMENTED_EXCEPTION_EXIT_CODE`
     - an unimplemented method or code section was called
     - :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintNotImplementedError`
   * - ``241``
     - :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.UNHANDLED_EXCEPTION_EXIT_CODE`
     - an exception reached the topmost exception handler
     - :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintException`,
       :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintExceptionBase`
   * - ``242``
     - :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.MISSING_DEPENDENCY_EXIT_CODE`
     - an optional dependency is missing
     - :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.PrintMissingDependencyError`
   * - ``255``
     - :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.FATAL_EXIT_CODE`
     - a fatal error
     - :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.FatalExit`,
       :meth:`~pyTooling.TerminalUI.TerminalApplication.WriteFatal`,
       :meth:`~pyTooling.TerminalUI.TerminalApplication.ExitOnPreviousErrors` and the other ``ExitOnPrevious***``
       methods

.. admonition:: Conventions for exit codes

   An exit code is 8 bits wide: a process can return 0 to 255 to its parent (`POSIX exit()
   <https://pubs.opengroup.org/onlinepubs/9799919799/functions/exit.html>`__, ``status & 0377``). Some values have a
   common meaning. pyTooling uses ``1`` and ``2`` as usual, and its other exit codes avoid them:

   * ``0`` - success; ``1`` - any other error, also Python's exit code for an uncaught exception; ``2`` - a wrong
     command line (`sys.exit() <https://docs.python.org/3/library/sys.html#sys.exit>`__: *Unix programs generally use 2
     for command line syntax errors and 1 for all other kinds of errors*). :mod:`argparse` exits with ``2``
     (`ArgumentParser.error() <https://docs.python.org/3/library/argparse.html#argparse.ArgumentParser.error>`__).
   * ``64`` to ``78`` - the exit codes of BSD's `sysexits.h <https://man.freebsd.org/cgi/man.cgi?query=sysexits>`__,
     e.g. ``EX_USAGE`` (64) or ``EX_SOFTWARE`` (70).
   * ``126`` - a command isn't executable, ``127`` - a command isn't found, ``128 + N`` - a process was ended by
     signal ``N`` (`Bash: Exit Status <https://www.gnu.org/software/bash/manual/html_node/Exit-Status.html>`__), e.g.
     ``130`` for :kbd:`Ctrl+C` (``SIGINT``) or ``141`` for ``SIGPIPE``. Linux numbers its signals up to ``64``
     (`signal(7) <https://man7.org/linux/man-pages/man7/signal.7.html>`__), so ``129`` to ``192``.
   * ``255`` - ``exit(-1)``; ``ssh`` uses it for its own errors (`ssh(1) <https://man.openbsd.org/ssh>`__).

   :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.BROKEN_PIPE_EXIT_CODE` is ``128 + SIGPIPE`` on purpose: a
   shell reports the same for a program ended by ``SIGPIPE``. ``240`` to ``242`` form a block of pyTooling's own above
   every signal and outside ``sysexits.h``, so a script tells them from an ordinary error and from a crash by signal.
   ``255`` marks a fatal exit, as conventional.


.. _TERM/IssueTracker:

Reporting Bugs: __issue_tracker_url__
=====================================

If the module set as class constant :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.DUNDER_MODULE` defines the
dunder variable ``__issue_tracker_url__``, every exception printed by the methods above ends with an invitation to
report the bug, followed by that URL. If the constant or the variable is ``None``, the invitation is omitted. The
:ref:`version information <TERM/ProgramInformation>` reads the same module, so its ``Issue tracker:`` line and the
invitation name the same URL.

An application sets the constant to its own package, whose ``__init__.py`` declares ``__version__`` and the other
dunder variables. A package in a namespace package is imported from its namespace, e.g.
:pycode:`from myNamespace import myPackage`.

.. code-block:: Python

   # myPackage/__init__.py
   __version__ =           "1.0.0"
   __issue_tracker_url__ = "https://GitHub.com/myUser/myPackage/issues"

   # myPackage/CLI/__init__.py
   from pyTooling.TerminalUI import TerminalApplication

   import myPackage

   class Application(TerminalApplication):
     HEADLINE =      "My Application"
     DUNDER_MODULE = myPackage


.. _TERM/LineTerminal:
.. _TERM/TerminalApplication:

TerminalApplication
*******************

:class:`~pyTooling.TerminalUI.TerminalApplication` adds line-based messaging on top of the base-class: a family of
``Write*`` methods, a verbosity setting deciding which of them are visible, message counters, and a recorded history of
everything written.

Each ``Write*`` method takes the message and two optional keyword arguments - ``indent`` and ``appendLinebreak`` - wraps
them in a :ref:`Line <TERM/Line>` and hands it to
:meth:`~pyTooling.TerminalUI.TerminalApplication.WriteLine`. The return value tells whether the message was actually
written, or dropped because its severity is below the current log level.

+-----------------------+---------------------------+----------------------------------------------------------+
| **Method**            | **Severity**              | **Notes**                                                |
+=======================+===========================+==========================================================+
| ``WriteFatal``        | ``Severity.Fatal``        | Exits the application, unless ``immediateExit=False``.   |
+-----------------------+---------------------------+----------------------------------------------------------+
| ``WriteError``        | ``Severity.Error``        | Increments the error counter.                            |
+-----------------------+---------------------------+----------------------------------------------------------+
| ``WriteQuiet``        | ``Severity.Quiet``        | Visible even in quiet mode.                              |
+-----------------------+---------------------------+----------------------------------------------------------+
| ``WriteCritical``     | ``Severity.Critical``     | Increments the critical warning counter.                 |
+-----------------------+---------------------------+----------------------------------------------------------+
| ``WriteCriticalNote`` | ``Severity.CriticalNote`` | Follow-up line of a critical warning, rendered indented. |
+-----------------------+---------------------------+----------------------------------------------------------+
| ``WriteWarning``      | ``Severity.Warning``      | Increments the warning counter.                          |
+-----------------------+---------------------------+----------------------------------------------------------+
| ``WriteWarningNote``  | ``Severity.WarningNote``  | Follow-up line of a warning, rendered indented.          |
+-----------------------+---------------------------+----------------------------------------------------------+
| ``WriteInfo``         | ``Severity.Info``         | Visible at the default log level, like a normal message. |
+-----------------------+---------------------------+----------------------------------------------------------+
| ``WriteNormal``       | ``Severity.Normal``       | The default severity of a message.                       |
+-----------------------+---------------------------+----------------------------------------------------------+
| ``WriteDryRun``       | ``Severity.DryRun``       | For actions skipped in a dry-run.                        |
+-----------------------+---------------------------+----------------------------------------------------------+
| ``WriteVerbose``      | ``Severity.Verbose``      | Visible from ``verbose`` upwards.                        |
+-----------------------+---------------------------+----------------------------------------------------------+
| ``WriteDebug``        | ``Severity.Debug``        | Visible only in ``debug`` mode.                          |
+-----------------------+---------------------------+----------------------------------------------------------+

:meth:`~pyTooling.TerminalUI.TerminalApplication.TryWriteLine` answers whether a line *would* be written, without
writing it - useful before assembling an expensive message.

A *note* is a follow-up line belonging to the message above it, rendered with a leading ``>`` at the severity's
indentation. Only warnings and critical warnings have one, although :class:`~pyTooling.TerminalUI.Severity` also
defines ``ExceptionNote``:

.. code-block:: Python

   self.WriteWarning(f"File '{file}' was ignored.")
   self.WriteWarningNote(f"Only '.vhdl' and '.vhd' are read.")


.. _TERM/Verbosity:

Verbosity: Configure
====================

:meth:`~pyTooling.TerminalUI.TerminalApplication.Configure` translates the usual command line switches into a log level.
It takes keyword arguments only, and ``debug`` implies ``verbose``:

.. code-block:: Python

   from sys import argv

   program = Application()
   program.Configure(
     verbose=("-v" in argv or "--verbose" in argv),
     debug=(  "-d" in argv or "--debug"   in argv),
     quiet=(  "-q" in argv or "--quiet"   in argv)
   )

The resulting log level - readable and writable as
:attr:`~pyTooling.TerminalUI.TerminalApplication.LogLevel` - is the minimum severity a message needs to be written:

+-------------------+----------------------+--------------------------------------------------------------------+
| **Configuration** | **Log level**        | **Lowest severity still visible**                                  |
+===================+======================+====================================================================+
| *(default)*       | ``Severity.Normal``  | ``WriteNormal`` and above; verbose, dry-run and debug are dropped. |
+-------------------+----------------------+--------------------------------------------------------------------+
| ``verbose=True``  | ``Severity.Verbose`` | additionally ``WriteDryRun`` and ``WriteVerbose``.                 |
+-------------------+----------------------+--------------------------------------------------------------------+
| ``debug=True``    | ``Severity.Debug``   | everything, including ``WriteDebug``.                              |
+-------------------+----------------------+--------------------------------------------------------------------+
| ``silent=True``   | ``Severity.Silent``  | only warnings, errors and fatal messages.                          |
+-------------------+----------------------+--------------------------------------------------------------------+
| ``quiet=True``    | ``Severity.Quiet``   | only ``WriteQuiet``, errors and fatal messages.                    |
+-------------------+----------------------+--------------------------------------------------------------------+

The chosen mode is also readable as :attr:`~pyTooling.TerminalUI.TerminalApplication.Verbose`,
:attr:`~pyTooling.TerminalUI.TerminalApplication.Debug`,
:attr:`~pyTooling.TerminalUI.TerminalApplication.Silent` and
:attr:`~pyTooling.TerminalUI.TerminalApplication.Quiet`, so an application can skip work whose result would never be
printed.


.. _TERM/Counters:

Counters and Exit Conditions
============================

Writing a warning, a critical warning or an error increments the matching counter:
:attr:`~pyTooling.TerminalUI.TerminalApplication.WarningCount`,
:attr:`~pyTooling.TerminalUI.TerminalApplication.CriticalWarningCount` and
:attr:`~pyTooling.TerminalUI.TerminalApplication.ErrorCount`. Counting happens even when the message itself is
suppressed by the log level.

Three methods end a processing step by those counters, each writing a fatal message and exiting if anything was
counted:

* :meth:`~pyTooling.TerminalUI.TerminalApplication.ExitOnPreviousErrors` - errors only.
* :meth:`~pyTooling.TerminalUI.TerminalApplication.ExitOnPreviousCriticalWarnings` - critical warnings, errors
  included by default.
* :meth:`~pyTooling.TerminalUI.TerminalApplication.ExitOnPreviousWarnings` - warnings, critical warnings and errors
  included by default.

.. code-block:: Python

   def Run(self) -> None:
     self.ParseInputFiles()
     self.ExitOnPreviousErrors()    # don't start processing with unreadable inputs

Every written line is also kept in :attr:`~pyTooling.TerminalUI.TerminalApplication.Lines` as a
:ref:`Line <TERM/Line>` object, which is what makes a terminal application testable: the test configures the
application, runs it and inspects the recorded messages and their severities.


.. _TERM/WriteTable:

Writing Tables
==============

:meth:`~pyTooling.TerminalUI.TerminalApplication.WriteTable` writes a :class:`~pyTooling.Table.Table` as aligned columns
of plain text - findings, labels, repositories - each line as a normal message, so the base indentation and the colors
of the stream apply. A :class:`~pyTooling.Table.Text.TextRenderer` renders the table; another renderer, e.g. with a
separator ``" | "`` or a line below the header rows, is given as the second parameter. See
:ref:`plain-text tables <STRUCT/Table/Text>` for the rules of the renderer.

.. code-block:: Python

   from pyTooling.Table import GroupKind, Cell, Row, Column, RowGroup, ColumnGroup, Table

   table = Table(
     columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column(), Column())), ),
     rowGroups=(
       RowGroup(GroupKind.Header, (Row((Cell("ID"), Cell("PRIORITY"), Cell("TITLE"))), )),
       RowGroup(GroupKind.Body, (
         Row((Cell("VM1"), Cell("high"), Cell("Name resolution ignores context items"))),
         Row((Cell("VM2"), Cell("low"), Cell("Typo")))
       ))
     )
   )

   self.WriteTable(table)  # in a TerminalApplication

.. code-block:: text

   ID   PRIORITY  TITLE
   ----------------------------------------------------
   VM1  high      Name resolution ignores context items
   VM2  low       Typo


.. _TERM/Severity:

Severity Levels
***************

:class:`~pyTooling.TerminalUI.Severity` is an enumeration whose values are ordered - the comparison operators are
implemented, and comparing against anything but another ``Severity`` raises a :exc:`TypeError`. A message is written
when its severity is greater than or equal to the current log level, so the numeric values are the actual policy:

+--------------------+-----------+----------------------------------------------------------------+
| **Severity**       | **Value** | **Meaning**                                                    |
+====================+===========+================================================================+
| ``Exception``      | 120       | An unhandled exception.                                        |
+--------------------+-----------+----------------------------------------------------------------+
| ``ExceptionCause`` | 115       | The exception that caused it.                                  |
+--------------------+-----------+----------------------------------------------------------------+
| ``ExceptionNote``  | 110       | A note attached to an exception.                               |
+--------------------+-----------+----------------------------------------------------------------+
| ``Fatal``          | 100       | The application cannot continue.                               |
+--------------------+-----------+----------------------------------------------------------------+
| ``Error``          | 80        | An error, counted and reported.                                |
+--------------------+-----------+----------------------------------------------------------------+
| ``Quiet``          | 70        | Always visible, even in quiet mode.                            |
+--------------------+-----------+----------------------------------------------------------------+
| ``Critical``       | 60        | A critical warning.                                            |
+--------------------+-----------+----------------------------------------------------------------+
| ``CriticalNote``   | 55        | A follow-up line of a critical warning.                        |
+--------------------+-----------+----------------------------------------------------------------+
| ``Warning``        | 50        | A warning.                                                     |
+--------------------+-----------+----------------------------------------------------------------+
| ``WarningNote``    | 45        | A follow-up line of a warning.                                 |
+--------------------+-----------+----------------------------------------------------------------+
| ``Silent``         | 40        | The threshold of silent mode - not used as a message severity. |
+--------------------+-----------+----------------------------------------------------------------+
| ``Info``           | 20        | An informative message.                                        |
+--------------------+-----------+----------------------------------------------------------------+
| ``Normal``         | 10        | The default message severity.                                  |
+--------------------+-----------+----------------------------------------------------------------+
| ``DryRun``         | 8         | An action that was skipped in a dry-run.                       |
+--------------------+-----------+----------------------------------------------------------------+
| ``Verbose``        | 5         | A verbose message.                                             |
+--------------------+-----------+----------------------------------------------------------------+
| ``Debug``          | 2         | A debug message.                                               |
+--------------------+-----------+----------------------------------------------------------------+
| ``All``            | 0         | The threshold letting every message pass.                      |
+--------------------+-----------+----------------------------------------------------------------+

``Quiet`` sitting between ``Error`` and ``Critical`` is what makes a "quiet" program still print its actual result:
in quiet mode the log level is ``Quiet``, so warnings disappear while a ``WriteQuiet`` message survives.


.. _TERM/Mode:

Message Routing (Mode)
**********************

:class:`~pyTooling.TerminalUI.Mode` decides which stream a severity is written to. It's given to the constructor of
:class:`~pyTooling.TerminalUI.TerminalApplication` and expanded into a routing table, one entry per severity:

+-----------------------------------+---------------------------------------------------------------------------------+
| **Mode**                          | **Routing**                                                                     |
+===================================+=================================================================================+
| ``AllLinearToStdOut`` *(default)* | Everything to ``STDOUT``, so the messages keep their order in a redirected log. |
+-----------------------------------+---------------------------------------------------------------------------------+
| ``TextToStdOut_ErrorsToStdErr``   | Warnings and above to ``STDERR`` - except ``Quiet``, which stays on ``STDOUT``. |
+-----------------------------------+---------------------------------------------------------------------------------+
| ``DataToStdOut_OtherToStdErr``    | Everything to ``STDERR``, leaving ``STDOUT`` free for the program's data.       |
+-----------------------------------+---------------------------------------------------------------------------------+

.. code-block:: Python

   # a program whose result is piped into another program
   app = Application(Mode.DataToStdOut_OtherToStdErr)


.. _TERM/Line:

Line
****

A :class:`~pyTooling.TerminalUI.Line` is a single message: its text
(:attr:`~pyTooling.TerminalUI.Line.Message`), its :attr:`~pyTooling.TerminalUI.Line.Severity`, its
:attr:`~pyTooling.TerminalUI.Line.Indent` level, whether a linebreak is appended
(:attr:`~pyTooling.TerminalUI.Line.AppendLinebreak`), and the timestamp of its creation. Applications rarely construct
one - the ``Write*`` methods do it - but every recorded message in
:attr:`~pyTooling.TerminalUI.TerminalApplication.Lines` is such an object.

:meth:`~pyTooling.TerminalUI.Line.IndentBy` raises the indentation level of an existing line, and ``str(line)`` renders
the message with the severity's prefix (``ERROR: ...``, ``WARNING: ...``, ``DEBUG: ...``) but without colors - the
colored format used when printing lives in ``TerminalApplication`` instead.

.. note::

   The indentation is recorded (``indent`` per message plus the application's
   :attr:`~pyTooling.TerminalUI.TerminalApplication.BaseIndent`), but it is not yet applied when a line is printed.


.. _TERM/ILineTerminal:

ILineTerminal
*************

Not every class writing messages is the application itself. :class:`~pyTooling.TerminalUI.ILineTerminal` is a
:ref:`mixin <META/Mixin>` that gives a class the same ``Write*`` methods, forwarding them to an attached terminal - or
silently doing nothing if none is attached. Every method additionally takes ``condition``, so a message can be made
dependent on a check without an ``if`` statement:

.. code-block:: Python

   from pyTooling.TerminalUI import ILineTerminal

   class Parser(ILineTerminal):
     def __init__(self, terminal) -> None:
       super().__init__(terminal)

     def Parse(self, file) -> None:
       self.WriteVerbose(f"Parsing '{file}'...")
       self.WriteWarning(f"File '{file}' is empty.", condition=file.stat().st_size == 0)


.. _TERM/ProgramInformation:

Headline, Help and Version Information
**************************************

Three helper methods print the parts of a program's user interface that look the same in every application:

:meth:`~pyTooling.TerminalUI.TerminalApplication._PrintHeadline` prints the class variable
:attr:`~pyTooling.TerminalUI.TerminalApplication.HEADLINE`, centered between two horizontal lines of the given width
(``0`` meaning the terminal's width):

.. code-block::

   ================================================================
                        Report Service Program
   ================================================================

:meth:`~pyTooling.Attributes.ArgParse.ArgParseHelperMixin._PrintHelp` prints the help page of the argument parser,
or of one subcommand. It belongs to the mixin-class, which owns the parsers, and expects the ``Write***`` methods of
:class:`~pyTooling.TerminalUI.TerminalApplication` - so it is usable in an application combining both classes.

:meth:`~pyTooling.TerminalUI.TerminalApplication._PrintVersion` prints the program's meta data, read from the dunder
variables of the module set as class constant :attr:`~pyTooling.TerminalUI.TerminalBaseApplication.DUNDER_MODULE` (see
:ref:`TERM/IssueTracker`):

+---------------------------+----------------------------------------------------+
| **Dunder variable**       | **Printed as**                                     |
+===========================+====================================================+
| ``__copyright__``         | ``Copyright:``, one line per line of the value.    |
+---------------------------+----------------------------------------------------+
| ``__license__``           | ``License:``                                       |
+---------------------------+----------------------------------------------------+
| ``__author__``            | ``Authors:``, one line per comma-separated author. |
+---------------------------+----------------------------------------------------+
| ``__email__``             | ``Email:``, if present.                            |
+---------------------------+----------------------------------------------------+
| ``__version__``           | ``Version:``                                       |
+---------------------------+----------------------------------------------------+
| ``__project_url__``       | ``Project:``, if present.                          |
+---------------------------+----------------------------------------------------+
| ``__documentation_url__`` | ``Documentation:``, if present.                    |
+---------------------------+----------------------------------------------------+
| ``__issue_tracker_url__`` | ``Issue tracker:``, if present.                    |
+---------------------------+----------------------------------------------------+

A missing copyright, license, author or version is printed in red rather than omitted, because those four are expected
of every program. Without a module (``DUNDER_MODULE`` is ``None``), all four are missing.

If a package name is passed (``packageName``), PyPI is queried for the latest release and the version line reports
whether an update is available:

.. code-block:: Python

   class Application(TerminalApplication):
     HEADLINE =      "My Application"
     DUNDER_MODULE = myPackage

     def HandleVersion(self, _: Namespace) -> None:
       self._PrintHeadline()
       self._PrintVersion("myPackage")

.. code-block::

   Version:       v1.0.0 (Update available: v1.2.0)

The query is given a timeout (1 second by default, ``versionCheckTimeout``) and every failure is absorbed: an
unreachable index prints ``(PyPI timeout)`` instead of raising. Without a package name, no request is made at all.


.. _TERM/Example:

A Complete Application
**********************

A real command line program combines :class:`~pyTooling.TerminalUI.TerminalApplication` with
:class:`~pyTooling.Attributes.ArgParse.ArgParseHelperMixin`, so commands and options are declared as decorated methods
while the messages, the verbosity and the exception reporting come from this package:

.. code-block:: Python

   @export
   class Application(TerminalApplication, ArgParseHelperMixin):
     HEADLINE:      ClassVar[str] =        "My Application"
     DUNDER_MODULE: ClassVar[ModuleType] = myPackage

     def __init__(self) -> None:
       super().__init__()
       ArgParseHelperMixin.__init__(self, prog="myapp", add_help=False)

     def Run(self) -> None:
       ArgParseHelperMixin.Run(self)

The :ref:`Terminal Application tutorial <TUTORIAL/TerminalApplication>` builds such a program step by step - from the
first message to the command handlers, the exception reporting and the unit tests.

Larger programs move their command handlers into mixin-classes, one per group of commands. Such a mixin-class names
the protocol :class:`~pyTooling.TerminalUI.TerminalApplicationProtocol` as what it expects from its host class, so
mixing it into anything but a :class:`~pyTooling.TerminalUI.TerminalApplication` fails on instantiation. Annotating
``self`` with the protocol lets a type-checker check the calls (see :ref:`META/ExpectedMembers/Protocol`):

.. code-block:: Python

   @export
   class PipelineHandlers(metaclass=ExtendedType, mixin=True, expects=TerminalApplicationProtocol):
     @CommandHandler("pipeline", help="Read a pipeline.")
     def HandlePipeline(self: TerminalApplicationProtocol, args: Namespace) -> None:
       self._PrintHeadline()
       self.WriteNormal("...")

   @export
   class Application(TerminalApplication, ArgParseHelperMixin, PipelineHandlers):
     ...


.. _TERM/Competitors:

Competing Solutions
*******************

:mod:`pyTooling.TerminalUI` is the skeleton of a line-based command line program - severities, a log level, the
routing of messages to ``STDOUT`` or ``STDERR``, counters of warnings and errors, and reserved exit codes. It is no
rendering library: its colors come from colorama, and the packages below draw far more than colored lines.


.. _TERM/Competitors/rich:

rich
====

Source: :gh:`rich <Textualize/rich>`, on PyPI as :pypi:`rich`. Version 15.0.0, compared in January 2027.

.. rubric:: Disadvantages

* A message has no severity, and there is no log level deciding whether it is written: a ``Console`` writes every
  message, or none with ``quiet=True``. Levels come from :mod:`logging` and rich's ``RichHandler``.
* Warnings and errors aren't counted, so ending a step because of them, and choosing the exit code, is left to the
  program.

.. rubric:: Standoff

* Both keep what was written: ``Console(record=True)`` exports it as text, :attr:`TerminalApplication.Lines
  <pyTooling.TerminalUI.TerminalApplication.Lines>` holds every message as a :class:`~pyTooling.TerminalUI.Line`.
* Both write to ``STDERR`` on request and print an exception for a human reader - rich with
  ``Console.print_exception()``.
* Both write a table: :meth:`TerminalApplication.WriteTable <pyTooling.TerminalUI.TerminalApplication.WriteTable>`
  writes a :class:`~pyTooling.Table.Table`.

.. rubric:: Advantages

* It renders Markdown, syntax highlighting, progress bars, panels, trees and styled tracebacks.
* A part of the output can be updated in place, e.g. a progress bar or a table, while the program is running.
* The recorded output is exported as HTML and SVG, too.
* It uses true colors, if the terminal supports them.


.. _TERM/Competitors/click:

click
=====

Source: :gh:`click <pallets/click>`, on PyPI as :pypi:`click`. Version 8.5.1, compared in January 2027.

.. rubric:: Disadvantages

* Output is ``click.echo()``, which picks the stream per call (``err=True``). There are no severities, no verbosity
  levels and no counters.

.. rubric:: Standoff

* Both exit with defined codes: click with a ``ClickException``'s ``exit_code``, and ``1`` after ``Abort``;
  :mod:`pyTooling.TerminalUI` reserves ``240`` to ``242`` and ``255`` - see :ref:`TERM/Exiting`.
* It parses the command line - pyTooling does that in :class:`~pyTooling.Attributes.ArgParse.ArgParseHelperMixin`.

.. rubric:: Advantages

* It offers prompts, styled text, progress bars and a pager, without any dependency.
* It completes commands and options in Bash, Zsh, Fish and PowerShell.
* It has a test runner, which calls a command and returns its output and exit code.


.. _TERM/Competitors/FullScreen:

blessed and Textual
===================

Source: :gh:`blessed <jquast/blessed>` and :gh:`Textual <Textualize/textual>`, on PyPI as :pypi:`blessed` and
:pypi:`textual`. Versions 1.53.0 and 8.2.8, compared in January 2027.

.. rubric:: Disadvantages

* A message has no severity, and there are no log level and no counters of warnings and errors.
* A screen drawn by Textual isn't a stream of lines, so it can't be written to a log file or a pipe.

.. rubric:: Standoff

* A different purpose: they control the whole screen - the cursor's position and the keyboard with blessed, widgets
  and layouts with Textual - instead of writing a stream of lines a log file or a pipe takes.
* An application of Textual is a class derived from a base-class, as with
  :class:`~pyTooling.TerminalUI.TerminalApplication`, and can set the program's exit code.

.. rubric:: Advantages

* They allow interactive full-screen programs, which :mod:`pyTooling.TerminalUI` doesn't offer.
* An application of Textual runs in a web browser, too.


.. _TERM/Competitors/colorama:

colorama
========

Source: :gh:`colorama <tartley/colorama>`, on PyPI as :pypi:`colorama`. Version 0.4.6, compared in January 2027.

.. rubric:: Disadvantages

* It offers the codes for colors only: there are no severities, no log level, no routing to ``STDOUT`` or ``STDERR``,
  and no exit codes.

.. rubric:: Standoff

* Not a competitor but the dependency of :mod:`pyTooling.TerminalUI`, installed by the extra ``terminal``: it emits
  the color codes, and makes them work on the console of Windows.

.. rubric:: Advantages

* Any program can use it with :func:`print`, without deriving a class.
* It has no dependency.
* It offers codes for moving the cursor and for clearing the screen or a line.
