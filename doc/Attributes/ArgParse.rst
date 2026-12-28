.. _ATTR/ArgParse:

ArgParse
########

Many people use Python's :mod:`argparse` command line argument parser. This parser
can handle sub-commands like ``git commit -m "message"`` where *commit* is a
sub-command and ``-m <message>`` is an argument of this sub-command parser. It's
possible to assign a callback function to each individual sub-command parser.

.. rubric:: Advantages

* Declarative description instead of imperative form.
* All options from argparse can be used.
* Declare accepted command-line arguments close to the responsible handler method
* Complex parsers can be distributed accross multiple classes and merged via multiple inheritance.
* Pre-defined argument templates like switch parameters (``--help``).


.. _ATTR/ArgParse/Comparison:

Comparison
**********


.. grid:: 2

   .. grid-item:: **pyTooling.Attributes.ArgParse**

      .. code-block:: Python

         class Program:
           @DefaultHandler()
           @FlagArgument(short="-v", long="--verbose", dest="verbose", help="Show verbose messages.")
           def HandleDefault(self, args) -> None:
             pass

           @CommandHandler("new-user", help="Add a new user.")
           @StringArgument(dest="username", metaName="username", help="Name of the new user.")
           @LongValuedFlag("--quota", dest="quota", help="Max usable disk space.")
           def NewUserHandler(self, args) -> None:
             pass

           @CommandHandler("delete-user", help="Delete a user.")
           @StringArgument(dest="username", metaName="username", help="Name of the user.")
           @FlagArgument(short="-f", long="--force", dest="force", help="Ignore internal checks.")
           def DeleteUserHandler(self, args) -> None:
             pass

           @CommandHandler("list-user", help="List all users.")
           def ListUserHandler(self, args) -> None:
             pass

   .. grid-item:: **Traditional ArgParse**

      .. code-block:: Python

         class Program:
           def __init__(self):
             mainParser = argparse.ArgumentParser()
             mainParser.set_defaults(func=self.HandleDefault)
             mainParser.add_argument("-v", "--verbose")
             subParsers = mainParser.add_subparsers()

             newUserParser = subParsers.add_parser("new-user", help="Add a new user.")
             newUserParser.add_argument(dest="username", metaName="username", help="Name of the new user.")
             newUserParser.add_argument("--quota", dest="quota", help="Max usable disk space.")
             newUserParser.set_defaults(func=self.NewUserHandler)

             deleteUserParser = subParsers.add_parser("delete-user", help="Delete a user.")
             deleteUserParser.add_argument(dest="username", metaName="username", help="Name of the user.")
             deleteUserParser.add_argument("-f", "--force", dest="force", help="Ignore internal checks.")
             deleteUserParser.set_defaults(func=self.DeleteUserHandler)

             listUserParser = subParsers.add_parser("list-user", help="List all users.")
             listUserParser.set_defaults(func=self.ListUserHandler)

           def HandleDefault(self, args) -> None:
             pass

           def NewUserHandler(self, args) -> None:
             pass

           def DeleteUserHandler(self, args) -> None:
             pass

           def ListUserHandler(self, args) -> None:
             pass



.. _ATTR/ArgParse/Arguments:

Arguments
*********

An argument attribute is written **on the handler method that receives it**, and each one becomes exactly one
:meth:`~argparse.ArgumentParser.add_argument` call on the parser belonging to that handler. The attribute's
parameters are the ones :mod:`argparse` already uses - :pycode:`dest`, :pycode:`help`, :pycode:`metaName` - so
nothing new has to be learned to say what a parser already knows how to do.

They form a hierarchy, and the leaves are what a program writes:

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Base-class
     - What it stands for
   * - :class:`~pyTooling.Attributes.ArgParse.Argument.NamedArgument`
     - An argument with a **name** - ``--verbose``.
   * - :class:`~pyTooling.Attributes.ArgParse.Argument.ValuedArgument`
     - An argument with a **value**.
   * - :class:`~pyTooling.Attributes.ArgParse.Argument.NamedAndValuedArgument`
     - Both - ``--quota=5GiB``.
   * - :class:`~pyTooling.Attributes.ArgParse.Argument.PositionalArgument`
     - A value with **no** name, identified by its position.
   * - :class:`~pyTooling.Attributes.ArgParse.Argument.DelimiterArgument`
     - The ``--`` that ends option parsing.

The positional leaves are typed, and the type is what :mod:`argparse` converts the string with - see
:ref:`ATTR/ArgParse/Positional`.


.. _ATTR/ArgParse/Positional:

Positional Arguments
====================

Each typed variant converts and validates the value before the handler sees it, so a handler never parses a string
itself:

.. list-table::
   :header-rows: 1
   :widths: 42 58

   * - Attribute
     - ``args.<dest>`` is
   * - :class:`~pyTooling.Attributes.ArgParse.Argument.StringArgument`
     - a :class:`str`
   * - :class:`~pyTooling.Attributes.ArgParse.Argument.IntegerArgument`
     - an :class:`int`
   * - :class:`~pyTooling.Attributes.ArgParse.Argument.FloatArgument`
     - a :class:`float`
   * - :class:`~pyTooling.Attributes.ArgParse.Argument.PathArgument`
     - a :class:`~pathlib.Path`

All four take :pycode:`(dest, metaName, optional=False, help="")`, and :pycode:`metaName` is the placeholder
``--help`` shows in place of the value.

.. code-block:: Python

   @CommandHandler("create", help="Create a new user.")
   @StringArgument(dest="username", metaName="username", help="Name of the user to create.")
   def HandleCreate(self, args) -> None:
     print(f"Creating user '{args.username}'.")


.. _ATTR/ArgParse/Flags:

Flags
=====

A :class:`~pyTooling.Attributes.ArgParse.Flag.FlagArgument` is a switch: it carries no value, and the handler
receives :class:`bool` - :pycode:`True` when the switch was given, :pycode:`False` otherwise. The attribute sets
:pycode:`action="store_const"` with :pycode:`const=True` and :pycode:`default=False`, which is what makes that
boolean appear.

.. code-block:: Python

   @FlagArgument(short="-v", long="--verbose", dest="verbose", help="Show verbose messages.")
   def HandleDefault(self, args) -> None:
     if args.verbose:
       ...

:class:`~pyTooling.Attributes.ArgParse.Flag.ShortFlag` and
:class:`~pyTooling.Attributes.ArgParse.Flag.LongFlag` are the same switch restricted to one spelling, for a program
that offers only ``-v`` or only ``--verbose``.

A switch that has to express *three* states - on, off, and not given - is a
:class:`~pyTooling.Attributes.ArgParse.BooleanFlag.BooleanFlag`, which registers a pair of option strings.
:class:`~pyTooling.Attributes.ArgParse.BooleanFlag.ShortBooleanFlag`,
:class:`~pyTooling.Attributes.ArgParse.BooleanFlag.LongBooleanFlag` and
:class:`~pyTooling.Attributes.ArgParse.BooleanFlag.WindowsBooleanFlag` differ only in how they spell that pair.


.. _ATTR/ArgParse/ValuedFlags:

ValuedFlags
===========

A :class:`~pyTooling.Attributes.ArgParse.ValuedFlag.ValuedFlag` is a named argument **followed by a value in the
same token** - ``--quota=5GiB``. :pycode:`metaName` is what the help page shows in place of the value.

.. code-block:: Python

   @LongValuedFlag("--quota", dest="quota", metaName="size", help="Max usable disk space.")
   def NewUserHandler(self, args) -> None:
     quota = args.quota

:class:`~pyTooling.Attributes.ArgParse.ValuedFlag.ShortValuedFlag` and
:class:`~pyTooling.Attributes.ArgParse.ValuedFlag.LongValuedFlag` fix the spelling, as with the flags above.

Three variants exist for values that aren't a single string:

* :class:`~pyTooling.Attributes.ArgParse.OptionalValuedFlag.OptionalValuedFlag` - the value **may** be omitted, so
  the option carries a default when it is given bare: ``--color=red`` passes ``"red"``, ``--color`` passes
  ``defaultValue``, and without the option the handler receives ``None``.
* :class:`~pyTooling.Attributes.ArgParse.KeyValueFlag.NamedKeyValuePairsArgument` - the value is itself a
  ``key=value`` pair, so an option may be repeated to build a mapping, as ``-D name=value`` does for a compiler.
  :class:`~pyTooling.Attributes.ArgParse.KeyValueFlag.ShortKeyValueFlag` and
  :class:`~pyTooling.Attributes.ArgParse.KeyValueFlag.LongKeyValueFlag` are its two spellings.
* :class:`~pyTooling.Attributes.ArgParse.ValuedFlagList.ValuedFlagList` - the option **may be repeated**, and the
  handler receives its values as a :class:`list` in command line order: ``--label=bug --label=uart`` passes
  ``["bug", "uart"]``, and without the option the handler receives an empty list.
  :class:`~pyTooling.Attributes.ArgParse.ValuedFlagList.ShortValuedFlagList` and
  :class:`~pyTooling.Attributes.ArgParse.ValuedFlagList.LongValuedFlagList` are its two spellings.

.. code-block:: Python

   @CommandHandler("add", help="Add an item.")
   @LongValuedFlagList("--label", dest="labels", metaName="LABEL", optional=True, help="Label; repeat for more.")
   def HandleAdd(self, args) -> None:
     for label in args.labels:   # an empty list, if '--label' wasn't given
       ...


.. _ATTR/ArgParse/ValuedTupleFlags:

ValuedTupleFlags
================

A *tuple* flag is a named argument whose value is a **separate token** - ``--width 100`` rather than
``--width=100``, so name and value reach the program as two arguments.

.. attention::

   Only the base-class :class:`~pyTooling.Attributes.ArgParse.Argument.NamedTupledArgument` exists so far. There
   is no concrete :pycode:`ShortTupleFlag` / :pycode:`LongTupleFlag` attribute to apply yet, so this form has to be
   written as a :class:`~pyTooling.Attributes.ArgParse.ValuedFlag.ValuedFlag` with :pycode:`nargs` passed through
   to :mod:`argparse` in the meantime.


.. _ATTR/ArgParse/Lists:

Argument Lists
**************

A :class:`~pyTooling.Attributes.ArgParse.Argument.ListArgument` collects **more than one** value into a list, and
the typed variants convert each element:
:class:`~pyTooling.Attributes.ArgParse.Argument.StringListArgument`,
:class:`~pyTooling.Attributes.ArgParse.Argument.IntegerListArgument`,
:class:`~pyTooling.Attributes.ArgParse.Argument.FloatListArgument` and
:class:`~pyTooling.Attributes.ArgParse.Argument.PathListArgument`.

.. code-block:: Python

   @CommandHandler("build", help="Build the given source files.")
   @PathListArgument(dest="sources", metaName="source", help="Source files to build.")
   def BuildHandler(self, args) -> None:
     for source in args.sources:   # a list of 'Path'
       ...

The handler always receives a :class:`list`, including when the command line named a single value.


.. _ATTR/ArgParse/Formats:

Values naming a format and a file
*********************************

An option that writes a file often accepts more than one format for it. Naming the format **in front of the
path** keeps that to one option instead of two that can disagree:

.. code-block:: bash

   program convert --output=json:report.json     # instead of --output=report.json --output-format=json

:func:`~pyTooling.Attributes.ArgParse.splitFormat` splits such a value into the format and the file. The formats
are a :class:`~pyTooling.Common.StringEnum`, so a member *is* the string the command line spells.

.. code-block:: Python

   class ReportFormat(StringEnum):
     JSON = "json"
     YAML = "yaml"

     DEFAULT = JSON

   @CommandHandler("convert", help="Convert the report.")
   @LongValuedFlag("--output", dest="output", metaName="[format:]file", help="Write the report.")
   def HandleConvert(self, args: Namespace) -> None:
     reportFormat, file = splitFormat(args.output, ReportFormat)

**A colon alone doesn't make a format.** A format is more than one character long and contains no path
separator, so a Windows drive (:file:`C:\\report\\out.json`) and a colon deeper down a path are paths. A prefix
that looks like a format but isn't one raises a :exc:`ValueError` naming the formats that exist, rather than
writing a file with a strange name.


.. _ATTR/ArgParse/Formats/Default:

What a value naming no format gets
==================================

The enumeration's ``DEFAULT`` - see :ref:`COMMON/StringEnum/Default`. An enumeration declaring none insists on
being told: a value without a format raises a :exc:`ValueError`, whose note shows how to write it.

.. code-block:: Python

   splitFormat("report.txt", ReportFormat)         # (ReportFormat.JSON, Path("report.txt"))
   splitFormat("yaml:report.txt", ReportFormat)    # (ReportFormat.YAML, Path("report.txt"))

The format is never read off the file's suffix. Where a format and the file's suffix have to agree, the handler
checks them.


.. _ATTR/ArgParse/Commands:

Commands
********

A **sub-command** is a method marked with
:class:`~pyTooling.Attributes.ArgParse.CommandHandler`, which creates a sub-parser of that name and routes to the
method when the command is used. The argument attributes below it belong to *that* sub-parser, which is what keeps
a command's arguments next to the code handling them.

Exactly one method may be marked :class:`~pyTooling.Attributes.ArgParse.DefaultHandler`. It receives the arguments
of the **main** parser and runs when no sub-command was given. Marking a second one raises
:exc:`~pyTooling.Attributes.ArgParse.ArgParseError` while the class is being constructed, rather than at the first
call.

.. code-block:: Python

   @DefaultHandler()
   @FlagArgument(short="-v", long="--verbose", dest="verbose", help="Show verbose messages.")
   def HandleDefault(self, args) -> None:
     ...

   @CommandHandler("list-user", help="List all users.")
   def ListUserHandler(self, args) -> None:
     ...

.. attention::

   **An argument declared on the default handler is global; an argument declared on a command handler belongs to
   that command.** ``UserManager.py --verbose create alice`` is therefore right and ``UserManager.py create alice
   --verbose`` is not - the same rule :program:`git` follows.

:mod:`argparse` adds ``-h`` and ``--help`` to the main parser and to the parser of each command, so the position of
the switch decides whose help page is shown: **before the command, the main parser's; after it, the command's.** Both
print the page and exit with exit code 0 without running a handler.

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Command line
     - Help page
   * - ``UserManager.py --help``
     - The main parser's: the commands and the global options.
   * - ``UserManager.py --help create``
     - The main parser's as well - the switch belongs to the main parser, ``create`` isn't reached.
   * - ``UserManager.py create --help``
     - The command's: its ``username`` argument and its ``--quota`` option.

.. note::

   An application passing ``add_help=False`` to the mixin-class (see :ref:`TERM/Example`) removes the switch from the
   main parser only; the commands keep theirs. ``UserManager.py --help`` is then an unknown argument - accepted by
   default and ignored -, so the default handler runs, and ``UserManager.py --help create`` runs ``create`` without its
   arguments: :exc:`~argparse.ArgumentError`. ``UserManager.py create --help`` still shows the command's help page.
   Such an application usually offers a ``help [command]`` command instead, whose handler calls
   :meth:`~pyTooling.Attributes.ArgParse.ArgParseHelperMixin._PrintHelp` (see
   :ref:`TUTORIAL/TerminalApplication/Step6`).

The class itself mixes in :class:`~pyTooling.Attributes.ArgParse.ArgParseHelperMixin`, whose constructor builds all
the parsers from the attributes it finds.
:meth:`~pyTooling.Attributes.ArgParse.ArgParseHelperMixin.Run` then parses and dispatches, and
:attr:`~pyTooling.Attributes.ArgParse.ArgParseHelperMixin.MainParser` and
:attr:`~pyTooling.Attributes.ArgParse.ArgParseHelperMixin.SubParsers` expose the underlying
:class:`~argparse.ArgumentParser` objects for anything the attributes don't cover.

.. hint::

   The mixin passes :pycode:`**kwargs` on to :class:`~argparse.ArgumentParser`, and changes two of its defaults:
   :pycode:`allow_abbrev=False`, so an abbreviated option isn't silently accepted, and
   :pycode:`exit_on_error=False`, so a parse error raises :exc:`~argparse.ArgumentError` instead of ending the
   process - see :ref:`ATTR/ArgParse/Run`. The parsers of the commands get the same ``exit_on_error``, unless a command
   sets its own: :pycode:`@CommandHandler("add", help="...", exit_on_error=True)`.


.. _ATTR/ArgParse/Run:

Running the Program
*******************

:meth:`~pyTooling.Attributes.ArgParse.ArgParseHelperMixin.Run` parses the command line and calls the handler method
the command selects. Without an argument list, it parses :data:`sys.argv`. A test passes the arguments instead,
without the program name:

.. code-block:: Python

   program = Program()
   program.Run(["new-user", "alice", "--quota=5GiB"], enableAutoComplete=False)

By default, arguments no parser knows are passed to the handler method as list ``unknown``, e.g. for a program
passing arguments on to another tool:

.. code-block:: Python

   @DefaultHandler()
   def HandleDefault(self, args: Namespace) -> None:
     for argument in args.unknown:   # an empty list, if all arguments are known
       ...

**A program created with** :pycode:`allowUnknownArguments=False` **treats them as an error.** ``--qouta=5GiB`` raises
:exc:`~argparse.ArgumentError` with the message ``unrecognized arguments: --qouta=5GiB``, instead of running the command
without the value. A program created with :pycode:`exit_on_error=True` prints its usage and exits with code 2 instead,
as :mod:`argparse` does:

.. code-block:: Python

   class Program(TerminalApplication, ArgParseHelperMixin):
     def __init__(self) -> None:
       super().__init__()
       ArgParseHelperMixin.__init__(self, allowUnknownArguments=False, prog="program")

**A wrong command line ends the program with a message, the usage of the command, and exit code 2.** The raised
:exc:`~argparse.ArgumentError` carries the usage as note;
:meth:`TerminalBaseApplication.PrintException() <pyTooling.TerminalUI.TerminalBaseApplication.PrintException>` prints
both:

.. code-block:: console

   $ program new-usr alice
   [ERROR] argument {new-user,remove-user}: invalid choice: 'new-usr' (choose from new-user, remove-user)
     usage: program [-h] {new-user,remove-user} ...

.. attention::

   On Python 3.11 and 3.12.0 to 3.12.4, :mod:`argparse` exits the program for some errors despite
   :pycode:`exit_on_error=False`, e.g. for a missing required argument. Python 3.12.5 and 3.13 raise
   :exc:`~argparse.ArgumentError` for these too.


.. _ATTR/ArgParse/Grouping:

Grouping Arguments
******************

:class:`~pyTooling.Attributes.ArgParse.CommandGroupAttribute` collects sub-commands under a named group, so a long
``prog.py --help`` lists related commands together instead of in one flat sequence.

.. code-block:: Python

   @CommandGroupAttribute("User management")
   @CommandHandler("new-user", help="Add a new user.")
   def NewUserHandler(self, args) -> None:
     ...

.. attention::

   This attribute is marked **experimental** in the source and affects the help page only - it changes no parsing
   behaviour.


.. _ATTR/ArgParse/Compose:

Reusing Arguments
*****************

A program offering the same options on several commands declares them once and decorates each handler method with
them. Every handler method needs its own attribute instances, so both ways below create the attributes anew for each
method they decorate:

* :class:`~pyTooling.Attributes.ArgParse.ComposeArguments` takes **factories** - callables without parameters, each
  creating one argument attribute - and calls them for every method. Compositions can be nested.
* A **group attribute** (see :ref:`ATTR/Grouping`) is an attribute class, whose :pycode:`__call__` creates the argument
  attributes and attaches them with :meth:`~pyTooling.Attributes.Attribute._AppendAttribute`.

.. tab-set::

   .. tab-item:: ComposeArguments
      :selected:

      .. code-block:: Python

         RepoOptions = ComposeArguments(
           lambda: LongValuedFlag("--repo", dest="repo", metaName="NAME", optional=True, help="Repository."),
           lambda: LongValuedFlag("--dir", dest="dir", metaName="DIR", optional=True, help="Data directory.")
         )

         ListOptions = ComposeArguments(
           RepoOptions,
           lambda: LongFlag("--all", dest="all", help="Include closed items.")
         )

         class Program(TerminalApplication, ArgParseHelperMixin):
           @CommandHandler("list", help="List items.")
           @ListOptions
           def HandleList(self, args: Namespace) -> None:
             ...

           @CommandHandler("show", help="Show an item.")
           @RepoOptions
           @StringArgument(dest="id", metaName="ID", help="Item to show.")
           def HandleShow(self, args: Namespace) -> None:
             ...

   .. tab-item:: Group attribute

      .. code-block:: Python

         from pyTooling.Attributes import Attribute, Entity

         class RepoOptions(Attribute):
           def __call__(self, entity: Entity) -> Entity:
             # in reverse order: the help page lists '--repo' before '--dir'
             self._AppendAttribute(entity, LongValuedFlag(
               "--dir", dest="dir", metaName="DIR", optional=True, help="Data directory."
             ))
             self._AppendAttribute(entity, LongValuedFlag(
               "--repo", dest="repo", metaName="NAME", optional=True, help="Repository."
             ))

             return entity

         class Program(TerminalApplication, ArgParseHelperMixin):
           @CommandHandler("list", help="List items.")
           @RepoOptions()
           def HandleList(self, args: Namespace) -> None:
             ...

.. attention:: Order of the arguments

   The help page lists the arguments of a command in the order of the method's attributes.
   :meth:`~pyTooling.Attributes.Attribute._AppendAttribute` inserts an attribute **at the front** of the method's
   attributes, as a decorator does - decorators are applied bottom-up. A group attribute appending ``--repo``, then
   ``--dir`` makes the help page list ``[--dir DIR] [--repo NAME]``. To keep the written order, a group attribute
   appends its attributes in **reverse** order, as in the example above.

   :class:`~pyTooling.Attributes.ArgParse.ComposeArguments` keeps the written order by itself: it applies the
   attributes in the written order, at the position of the composition among the method's other decorators.

* A composition may contain compositions, like ``RepoOptions`` in ``ListOptions`` above.
* An attribute instance given to :class:`~pyTooling.Attributes.ArgParse.ComposeArguments` instead of a factory raises a
  :exc:`TypeError` when the composition is created.


.. _ATTR/ArgParse/Mixin:

Split Handlers into multiple classes
************************************

Because the handlers are found through attributes rather than through one constructor that builds every parser, a
parser can be **assembled from several classes**. Each class carries the commands it is responsible for, and the
program inherits from all of them:

.. code-block:: Python

   class UserCommands(metaclass=ExtendedType):
     @CommandHandler("new-user", help="Add a new user.")
     def NewUserHandler(self, args) -> None:
       ...

   class GroupCommands(metaclass=ExtendedType):
     @CommandHandler("new-group", help="Add a new group.")
     def NewGroupHandler(self, args) -> None:
       ...

   class Program(UserCommands, GroupCommands, ArgParseHelperMixin):
     def __init__(self) -> None:
       ArgParseHelperMixin.__init__(self, prog="usermgr")

This is what the *Advantages* list above means by *distributed across multiple classes*, and it is the reason the
attribute lookup is a class query rather than a scan: the meta-class already collected the annotated methods of
every base-class by the time the mixin's constructor runs.


.. _ATTR/ArgParse/Examples:

A complete program
******************

Both programs offer the same command line. The first is written with the attributes of this package, the second with
:mod:`argparse` directly.

.. grid:: 2

   .. grid-item:: **pyTooling.Attributes.ArgParse**

      .. literalinclude:: ../../tests/example/UserManager.py
         :language: python
         :linenos:
         :caption: tests/example/UserManager.py
         :tab-width: 2

   .. grid-item:: **Traditional ArgParse**

      .. literalinclude:: ../../tests/example/OldStyle.py
         :language: python
         :linenos:
         :caption: tests/example/OldStyle.py
         :tab-width: 2


.. _ATTR/ArgParse/Consumers:

Consumers
*********

This package is used by:

* ✅ Command line interface of pyEDAA.Reports. |br|
  `pyEDAA.Reports.CLI <https://edaa-org.github.io/pyEDAA.Reports/>`__
* ✅ Command line interface of pyVersioning. |br|
  `pyVersioning.CLI <https://paebbels.github.io/pyVersioning/>`__
