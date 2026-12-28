# ==================================================================================================================== #
#            _   _   _        _ _           _                 _              ____                                      #
#           / \ | |_| |_ _ __(_) |__  _   _| |_ ___  ___     / \   _ __ __ _|  _ \ __ _ _ __ ___  ___                  #
#          / _ \| __| __| '__| | '_ \| | | | __/ _ \/ __|   / _ \ | '__/ _` | |_) / _` | '__/ __|/ _ \                 #
#   _ _ _ / ___ \ |_| |_| |  | | |_) | |_| | ||  __/\__ \_ / ___ \| | | (_| |  __/ (_| | |  \__ \  __/                 #
#  (_|_|_)_/   \_\__|\__|_|  |_|_.__/ \__,_|\__\___||___(_)_/   \_\_|  \__, |_|   \__,_|_|  |___/\___|                 #
#                                                                      |___/                                           #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2017-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
# Copyright 2007-2016 Patrick Lehmann - Dresden, Germany                                                               #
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
Attributes to describe a command line interface as decorated methods.

An application deriving from :class:`~pyTooling.Attributes.ArgParse.ArgParseHelperMixin` declares its commands and
options as attributes on its handler methods. The mixin translates them into an :mod:`argparse` parser hierarchy, so
the command line's structure is written down once - next to the code implementing it - instead of twice.

.. seealso::

   :class:`~pyTooling.Attributes.ArgParse.DefaultHandler`
      |rarr| Marks the method called when no sub-command was given.
   :class:`~pyTooling.Attributes.ArgParse.CommandHandler`
      |rarr| Marks the method implementing a sub-command.
"""
from argparse              import ArgumentError, ArgumentParser, Namespace
from pathlib               import Path
from typing                import Callable, Any, Sequence, TypeVar, Optional as Nullable
from pyTooling.Decorators  import export, readonly
from pyTooling.MetaClasses import ExtendedType, expects
from pyTooling.Exceptions  import ToolingException
from pyTooling.Common      import firstElement, firstPair, getFullyQualifiedName, StringEnum
from pyTooling.Attributes  import Attribute


M = TypeVar("M", bound=Callable[..., Any])


F = TypeVar("F", bound=StringEnum)


@export
def splitFormat(value: str, formats: type[F]) -> tuple[F, Path]:
	"""
	Split an option's value of the form ``[<format>:]<file>`` into the format and the file.

	An option writing a file often accepts more than one format for it, and naming the format in front of the path
	keeps that to one option instead of two that can disagree - :pycode:`--output=json:report.json` rather than
	:pycode:`--output=report.json --output-format=json`. The formats are a :class:`~pyTooling.Common.StringEnum`, so a
	member is the string the command line spells.

	**The format is optional.** A value naming none gets the enumeration's ``DEFAULT``; an enumeration declaring none
	insists on being told. **A colon alone doesn't make a format** either: a Windows drive letter
	(``C:\\report\\trace.json``) and a path holding a colon deeper down are paths, because a format is more than one
	character long and contains no path separator.

	.. admonition:: ``Program.py``

	   .. code-block:: python

	      class ReportFormat(StringEnum):
	        JSON = "json"
	        YAML = "yaml"

	        DEFAULT = JSON

	      @CommandHandler("convert", help="Convert the report.")
	      @LongValuedFlag("--output", dest="output", metaName="[format:]file", help="Write the report.")
	      def HandleConvert(self, args: Namespace) -> None:
	        reportFormat, file = splitFormat(args.output, ReportFormat)

	:param value:       The option's value, as the command line spelled it.
	:param formats:     The formats this option accepts.
	:returns:           A 2-tuple consisting of:

	                    * The format; the enumeration's ``DEFAULT``, if the value names none.
	                    * The path of the file to write.
	:raises ValueError: If parameter 'value' is ``None``.
	:raises TypeError:  If parameter 'value' is not of type :class:`str`.
	:raises ValueError: If the value names a format this option doesn't accept. |br|
	                    The note lists the formats it accepts.
	:raises ValueError: If the value names no format, and ``formats`` declares no ``DEFAULT``. |br|
	                    The note lists the formats it accepts.
	"""
	if value is None:
		raise ValueError("Parameter 'value' is None.")
	elif not isinstance(value, str):
		ex = TypeError("Parameter 'value' is not of type 'str'.")
		ex.add_note(f"Got type '{getFullyQualifiedName(value)}'.")
		raise ex

	prefix, colon, rest = value.partition(":")
	if colon != "" and len(prefix) >= 2 and "/" not in prefix and "\\" not in prefix:
		return formats.Parse(prefix), Path(rest)
	elif (fileFormat := formats.Parse(None)) is None:
		ex = ValueError(f"'{value}' names no format, and {formats.__name__} has no default.")
		ex.add_note(f"Write '<format>:{value}' with one of: {', '.join(member.value for member in formats)}.")
		raise ex

	return fileFormat, Path(value)


@export
class ArgParseError(ToolingException):
	"""Base-exception of all exceptions raised by :mod:`pyTooling.Attributes.ArgParse`."""


#@abstract
@export
class ArgParseAttribute(Attribute):
	"""
	Base-class for all attributes to describe a :mod:`argparse`-base command line argument parser.
	"""


@export
class _HandlerMixin(metaclass=ExtendedType, mixin=True):
	"""
	A mixin-class that offers a class field for a reference to a handler method and a matching property.
	"""
	_handler: Callable[..., Any] = None   #: Reference to a method that is called to handle e.g. a sub-command.

	@readonly
	def Handler(self) -> Callable[..., Any]:
		"""
		Read-only property to access the handler method (:attr:`_handler`).

		:returns: The method called to handle the command.
		"""
		return self._handler


# FIXME: Is _HandlerMixin needed here, or for commands?
@export
class CommandLineArgument(ArgParseAttribute, _HandlerMixin):
	"""
	Base-class for all *Argument* classes.

	An argument instance can be converted via ``AsArgument`` to a single string value or a sequence of string values
	(tuple) usable e.g. with :class:`subprocess.Popen`. Each argument class implements at least one ``pattern`` parameter
	to specify how argument are formatted.

	There are multiple derived formats supporting:

	* commands |br|
	  |rarr| :class:`~pyTooling.Attributes.ArgParse.CommandHandler`
	* simple names (flags) |br|
	  |rarr| :class:`~pyTooling.Attributes.ArgParse.Flag.FlagArgument`,
	  :class:`~pyTooling.Attributes.ArgParse.BooleanFlag.BooleanFlag`
	* simple values (valued flags) |br|
	  |rarr| :class:`~pyTooling.Attributes.ArgParse.Argument.StringArgument`,
	  :class:`~pyTooling.Attributes.ArgParse.Argument.PathArgument`
	* names and values |br|
	  |rarr| :class:`~pyTooling.Attributes.ArgParse.ValuedFlag.ValuedFlag`,
	  :class:`~pyTooling.Attributes.ArgParse.OptionalValuedFlag.OptionalValuedFlag`
	* repeated names and values |br|
	  |rarr| :class:`~pyTooling.Attributes.ArgParse.ValuedFlagList.ValuedFlagList`
	* key-value pairs |br|
	  |rarr| :class:`~pyTooling.Attributes.ArgParse.KeyValueFlag.NamedKeyValuePairsArgument`
	"""

	# def __init__(self, args: Iterable, kwargs: Mapping) -> None:
	# 	"""
	# 	The constructor expects ``args`` for positional and/or ``kwargs`` for named parameters which are passed without
	# 	modification to :meth:`~ArgumentParser.add_argument`.
	# 	"""
	#
	# 	super().__init__(*args, **kwargs)

	_args:   tuple[Any, ...]  #: Positional parameters forwarded to :meth:`~argparse.ArgumentParser.add_argument`.
	_kwargs: dict[str, Any]   #: Named parameters forwarded to :meth:`~argparse.ArgumentParser.add_argument`.

	def __init__(self, *args: Any, **kwargs: Any) -> None:
		"""
		Initializes a command line argument.

		This base-class collects the parameters :meth:`~argparse.ArgumentParser.add_argument` will be called with; the
		derived classes assemble them from named parameters instead.

		:param args:   Positional parameters forwarded to :meth:`~argparse.ArgumentParser.add_argument`.
		:param kwargs: Named parameters forwarded to :meth:`~argparse.ArgumentParser.add_argument`.
		"""
		super().__init__()
		self._args =   args
		self._kwargs = kwargs

	@readonly
	def Args(self) -> tuple[Any, ...]:
		"""
		A tuple of additional positional parameters (``*args``) passed to the attribute. These additional parameters are
		passed without modification to :class:`~ArgumentParser`.

		:returns: A tuple containing the positional parameters.
		"""
		return self._args

	@readonly
	def KWArgs(self) -> dict[str, Any]:
		"""
		A dictionary of additional named parameters (``**kwargs``) passed to the attribute. These additional parameters are
		passed without modification to :class:`~ArgumentParser`.

		:returns: Dictionary of named parameters.
		"""
		return self._kwargs


@export
class CommandGroupAttribute(ArgParseAttribute):
	"""
	*Experimental* attribute to group sub-commands in groups for better readability in a ``prog.py --help`` call.
	"""
	__groupName: str = None  #: Name of the group the sub-commands are collected in.

	def __init__(self, groupName: str) -> None:
		"""
		Initializes a command group attribute.

		:param groupName: Name of the group the annotated commands are listed under in the help page.
		"""
		super().__init__()
		self.__groupName = groupName

	@readonly
	def GroupName(self) -> str:
		"""
		Read-only property to access the name of the command group (:attr:`_groupName`).

		:returns: Name of the command group.
		"""
		return self.__groupName


# @export
# class _KwArgsMixin(metaclass=ExtendedType, mixin=True):
# 	"""
# 	A mixin-class that offers a class field for named parameters (```**kwargs``) and a matching property.
# 	"""
# 	_kwargs: Dict        #: A dictionary of additional keyword parameters.
#
# 	@readonly
# 	def KWArgs(self) -> Dict:
# 		"""
# 		A dictionary of additional named parameters (``**kwargs``) passed to the attribute. These additional parameters are
# 		passed without modification to :class:`~ArgumentParser`.
# 		"""
# 		return self._kwargs
#
#
# @export
# class _ArgsMixin(_KwArgsMixin, mixin=True):
# 	"""
# 	A mixin-class that offers a class field for positional parameters (```*args``) and a matching property.
# 	"""
#
# 	_args: Tuple  #: A tuple of additional positional parameters.
#
# 	@readonly
# 	def Args(self) -> Tuple:
# 		"""
# 		A tuple of additional positional parameters (``*args``) passed to the attribute. These additional parameters are
# 		passed without modification to :class:`~ArgumentParser`.
# 		"""
# 		return self._args


@export
class DefaultHandler(ArgParseAttribute, _HandlerMixin):
	"""
	Marks a handler method as *default* handler. This method is called if no sub-command is given.

	.. attention::

	   It's an error, if more than one method is annotated with this attribute.
	"""

	def __call__(self, func: Callable[..., Any]) -> Callable[..., Any]:
		"""
		Apply this attribute to the handler method.

		The handler method is stored in :attr:`_handler`.

		:param func: The method handling the case that no sub-command was given.
		:returns:    The same method, now carrying this attribute.
		"""
		self._handler = func
		return super().__call__(func)


@export
class CommandHandler(ArgParseAttribute, _HandlerMixin):  #, _KwArgsMixin):
	"""
	Marks a handler method as responsible for the given command.

	A sub-command parser is constructed for it with :meth:`~argparse.ArgumentParser.add_subparsers`.
	"""

	_command: str    #: Name of the sub-command this handler is responsible for.
	_help:    str    #: Help text of the sub-command, displayed in the help page.
	# FIXME: extract to mixin?
	_args:    tuple[Any, ...]  #: Positional parameters forwarded to :meth:`~argparse.ArgumentParser.add_subparsers`.
	_kwargs:  dict[str, Any]   #: Named parameters forwarded to :meth:`~argparse.ArgumentParser.add_subparsers`.

	def __init__(self, command: str, help: str = "", **kwargs: Any) -> None:
		"""
		Initializes a command handler attribute.

		:param command: Name of the sub-command on the command line.
		:param help:    Optional, help text shown for the sub-command. Default: ``""``.
		:param kwargs:  Named parameters forwarded to :meth:`~argparse.ArgumentParser.add_subparsers`.
		"""
		super().__init__()
		self._command = command
		self._help = help
		self._args =   tuple()
		self._kwargs = kwargs

		self._kwargs["help"] = help

	def __call__(self, func: M) -> M:
		"""
		Apply this attribute to the handler method.

		The handler method is stored in :attr:`_handler`.

		:param func: The method handling the sub-command.
		:returns:    The same method, now carrying this attribute.
		"""
		self._handler = func
		return super().__call__(func)

	@readonly
	def Command(self) -> str:
		"""
		Read-only property to access the command a sub-command parser adheres to (:attr:`_command`).

		:returns: Name of the command.
		"""
		return self._command

# FIXME: extract to mixin?
	@readonly
	def Args(self) -> tuple[Any, ...]:
		"""
		A tuple of additional positional parameters (``*args``) passed to the attribute. These additional parameters are
		passed without modification to :class:`~ArgumentParser`.

		:returns: A tuple containing the positional parameters.
		"""
		return self._args

	# FIXME: extract to mixin?
	@readonly
	def KWArgs(self) -> dict[str, Any]:
		"""
		A dictionary of additional named parameters (``**kwargs``) passed to the attribute. These additional parameters are
		passed without modification to :class:`~ArgumentParser`.

		:returns: Dictionary of named parameters.
		"""
		return self._kwargs


@export
class ComposeArguments(metaclass=ExtendedType, slots=True):
	"""
	A decorator applying a composition of command line argument attributes to a handler method.

	A program offering the same options on several commands declares them once as a composition, and decorates each
	handler method with it. The composition calls its factories for every handler method it decorates, so each method
	gets its own attribute instances. It applies them in the written order (outermost first), so the help page lists
	them in that order. A composition may contain compositions.

	.. admonition:: ``Program.py``

	   .. code-block:: python

	      RepoOptions = ComposeArguments(
	        lambda: LongValuedFlag("--repo", dest="repo", metaName="NAME", optional=True, help="Repository."),
	        lambda: LongValuedFlag("--dir", dest="dir", metaName="DIR", optional=True, help="Data directory.")
	      )

	      class Program(TerminalApplication, ArgParseHelperMixin):
	        @CommandHandler("list", help="List items.")
	        @RepoOptions
	        def HandleList(self, args: Namespace) -> None:
	          ...
	"""

	_factories: tuple[Callable[..., Any], ...]  #: Attribute factories and nested compositions, outermost first.

	def __init__(self, *factories: Callable[[], CommandLineArgument] | "ComposeArguments") -> None:
		"""
		Initializes a composition of command line argument attributes.

		:param factories:   Callables without parameters, each creating one command line argument attribute, or nested
		                    compositions; outermost first.
		:raises ValueError: If parameter 'factories' is empty.
		:raises TypeError:  If parameter 'factories' contains an attribute instead of a factory creating it. |br|
		                    Write :pycode:`lambda: <Attribute>(...)`, so every method gets its own attribute.
		:raises TypeError:  If parameter 'factories' contains an element, which is not callable.
		"""
		super().__init__()

		if len(factories) == 0:
			raise ValueError("Parameter 'factories' is empty.")

		for factory in factories:
			if isinstance(factory, ArgParseAttribute):
				ex = TypeError("Parameter 'factories' contains an attribute instead of a factory creating it.")
				ex.add_note(f"Got type '{getFullyQualifiedName(factory)}'.")
				ex.add_note("Write 'lambda: <Attribute>(...)', so every method gets its own attribute.")
				raise ex
			elif not callable(factory):
				ex = TypeError("Parameter 'factories' contains an element, which is not callable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(factory)}'.")
				raise ex

		self._factories = factories

	def __call__(self, func: M) -> M:
		"""
		Apply the composed attributes to a handler method.

		Each factory is called to create a new attribute for this method; a nested composition applies its attributes at
		its position.

		:param func:       The handler method.
		:returns:          The same method, now carrying the composed attributes.
		:raises TypeError: If a factory doesn't create a command line argument attribute.
		"""
		for factory in reversed(self._factories):
			if isinstance(factory, ComposeArguments):
				func = factory(func)
			else:
				attribute = factory()
				if not isinstance(attribute, CommandLineArgument):
					ex = TypeError("Factory didn't create a command line argument attribute.")
					ex.add_note(f"Got type '{getFullyQualifiedName(attribute)}'.")
					raise ex

				func = attribute(func)

		return func


@export
class ArgParseHelperMixin(metaclass=ExtendedType, mixin=True):
	"""
	Mixin-class to implement an :mod:`argparse`-base command line argument processor.
	"""
	_mainParser:            ArgumentParser             #: The main argument parser of the application.
	# TODO: Find type
	_formatter:             Any                        #: Help page formatter class used by every parser.
	# TODO: Find type
	_subParser:             Any                        #: The sub-parser action the sub-commands are registered at.
	_subParsers:            dict[str, ArgumentParser]  #: Sub-command name to its argument parser.
	_allowUnknownArguments: bool                       #: If ``True``, unknown arguments are passed to the handler method.

	def __init__(self, allowUnknownArguments: bool = True, **kwargs: Any) -> None:
		"""
		The mixin-constructor expects an optional list of named parameters which are passed without modification to the
		:class:`ArgumentParser` constructor.

		:param allowUnknownArguments: Optional, if ``True``, arguments no parser knows are passed to the handler method
		                              as list ``unknown`` in the :class:`~argparse.Namespace`; otherwise they are an
		                              error. Default: ``True``.
		:param kwargs:                Named parameters forwarded to the :class:`~argparse.ArgumentParser` constructor.
		:raises ValueError:           If parameter 'allowUnknownArguments' is ``None``.
		:raises TypeError:            If parameter 'allowUnknownArguments' is not of type :class:`bool`.
		:raises ArgParseError:        If more than one method is marked as the default handler.
		"""
		from .Argument import CommandLineArgument

		super().__init__()

		if allowUnknownArguments is None:
			raise ValueError("Parameter 'allowUnknownArguments' is None.")
		elif not isinstance(allowUnknownArguments, bool):
			ex = TypeError("Parameter 'allowUnknownArguments' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(allowUnknownArguments)}'.")
			raise ex

		self._allowUnknownArguments = allowUnknownArguments

		self._subParser = None
		self._subParsers = {}
		self._formatter = kwargs["formatter_class"] if "formatter_class" in kwargs else None

		if "formatter_class" in kwargs:
			self._formatter = kwargs["formatter_class"]

		if "allow_abbrev" not in kwargs:
			kwargs["allow_abbrev"] = False

		if "exit_on_error" not in kwargs:
			kwargs["exit_on_error"] = False

		# create a commandline argument parser
		self._mainParser = ArgumentParser(**kwargs)

		# Search for 'DefaultHandler' marked method
		methods = self.GetMethodsWithAttributes(predicate=DefaultHandler)
		if (methodCount := len(methods)) == 1:
			defaultMethod, attributes = firstPair(methods)
			if len(attributes) > 1:
				raise ArgParseError("Marked default handler multiple times with 'DefaultAttribute'.")

			# set default handler for the main parser
			self._mainParser.set_defaults(func=firstElement(attributes).Handler)

			# Add argument descriptions for the main parser
			methodAttributes = defaultMethod.GetAttributes(CommandLineArgument)  # ArgumentAttribute)
			for methodAttribute in methodAttributes:
				self._mainParser.add_argument(*methodAttribute.Args, **methodAttribute.KWArgs)

		elif methodCount > 1:
			raise ArgParseError("Marked more then one handler as default handler with 'DefaultAttribute'.")

		# Search for 'CommandHandler' marked methods
		methods: dict[Callable[..., Any], tuple[CommandHandler]] = self.GetMethodsWithAttributes(predicate=CommandHandler)
		for method, attributes in methods.items():
			if self._subParser is None:
				self._subParser = self._mainParser.add_subparsers(help='sub-command help')

			if len(attributes) > 1:
				raise ArgParseError("Marked command handler multiple times with 'CommandHandler'.")

			# Add a sub parser for each command / handler pair
			attribute = firstElement(attributes)
			kwArgs = attribute.KWArgs.copy()
			if "formatter_class" not in kwArgs and self._formatter is not None:
				kwArgs["formatter_class"] = self._formatter

			kwArgs["allow_abbrev"] = False if "allow_abbrev" not in kwargs else kwargs["allow_abbrev"]

			if "exit_on_error" not in kwArgs:
				kwArgs["exit_on_error"] = kwargs["exit_on_error"]

			subParser = self._subParser.add_parser(attribute.Command, **kwArgs)
			subParser.set_defaults(func=attribute.Handler)

			# Add arguments for the sub-parsers
			methodAttributes = method.GetAttributes(CommandLineArgument)  # ArgumentAttribute)
			for methodAttribute in methodAttributes:
				subParser.add_argument(*methodAttribute.Args, **methodAttribute.KWArgs)

			self._subParsers[attribute.Command] = subParser

	@expects("WriteToStdOut", "WriteWarning", "WriteError")
	def _PrintHelp(self, command: Nullable[str] = None) -> None:
		"""
		Helper method to print the command line parser's help page, or the help page of one sub-command.

		argparse formats the help page, :meth:`~pyTooling.TerminalUI.TerminalBaseApplication.WriteToStdOut` writes it: to
		the application's ``STDOUT`` stream, without a message prefix, and also with ``--quiet``, because the help page is
		what the user asked for. A pipe closed by its reader raises :exc:`BrokenPipeError`, like any other output.

		.. attention::

		   This method writes through the ``Write***`` methods of
		   :class:`~pyTooling.TerminalUI.TerminalApplication`, which this mixin-class does not provide, so the
		   application class has to derive from **both**.

		:param command:                      Optional, the sub-command to print the help page for. If ``None``, the main
		                                     parser's help page is printed. Default: ``None``.
		:raises UnfulfilledExpectationError: If the application class doesn't also derive from
		                                     :class:`~pyTooling.TerminalUI.TerminalApplication`.
		"""
		if command is None:
			self.WriteToStdOut(self._mainParser.format_help())
		elif command == "help":
			self.WriteWarning("This is a recursion ...")
		else:
			try:
				parser = self._subParsers[command]
			except KeyError:
				self.WriteError(f"Command {command} is unknown.")
			else:
				self.WriteToStdOut(parser.format_help())

	def Run(self, argv: Nullable[Sequence[str]] = None, *, enableAutoComplete: bool = True) -> None:
		"""
		Parse the command line arguments and call the handler method the command selects.

		Arguments no parser knows are passed to the handler method as list ``unknown``. An application created with
		``allowUnknownArguments=False`` treats them as an error: ``--lable=bug`` raises :exc:`~argparse.ArgumentError`.

		A :class:`bool` given as the first positional parameter is taken as ``enableAutoComplete``: the call form
		``Run(self, enableAutoComplete)`` of earlier pyTooling versions keeps working.

		:param argv:               Optional, the command line arguments to parse, without the program name. If ``None``,
		                           :data:`sys.argv` is parsed. Default: ``None``.
		:param enableAutoComplete: Optional, if ``True``, register the parser with ``argcomplete``, if that package is
		                           installed. Default: ``True``.
		:raises TypeError:         If parameter 'argv' is not a sequence of strings.
		:raises ValueError:        If parameter 'enableAutoComplete' is ``None``.
		:raises TypeError:         If parameter 'enableAutoComplete' is not of type :class:`bool`.
		:raises ArgumentError:     If a command or an argument's value is wrong.
		:raises ArgumentError:     If the command line contains arguments no parser knows, and unknown arguments aren't
		                           allowed.
		"""
		# WORKAROUND: until pyTooling v11.0.0
		if isinstance(argv, bool):
			enableAutoComplete = argv
			argv =               None

		if argv is not None and (isinstance(argv, str) or not isinstance(argv, Sequence)):
			ex = TypeError("Parameter 'argv' is not a sequence of strings.")
			ex.add_note(f"Got type '{getFullyQualifiedName(argv)}'.")
			raise ex

		if enableAutoComplete is None:
			raise ValueError("Parameter 'enableAutoComplete' is None.")
		elif not isinstance(enableAutoComplete, bool):
			ex = TypeError("Parameter 'enableAutoComplete' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(enableAutoComplete)}'.")
			raise ex

		if enableAutoComplete:
			self._EnabledAutoComplete()

		self._ParseArguments(argv)

	def _EnabledAutoComplete(self) -> None:
		"""
		Register the main parser with ``argcomplete`` for shell completion.

		The package is optional: when it isn't installed, completion is silently unavailable.
		"""
		try:
			from argcomplete  import autocomplete
			autocomplete(self._mainParser)
		except ImportError:  # pragma: no cover
			pass

	def _ParseArguments(self, argv: Nullable[Sequence[str]]) -> None:
		"""
		Parse the command line arguments and route them to the selected handler method.

		If unknown arguments are allowed (:attr:`_allowUnknownArguments`), arguments no parser knows are stored as list
		``unknown`` in the :class:`~argparse.Namespace`. Otherwise, they are reported like
		:meth:`~argparse.ArgumentParser.parse_args` does with the main parser's ``exit_on_error`` setting: as
		:exc:`~argparse.ArgumentError`, or by exiting the program.

		The exception gets the usage of the command's parser as note, or of the main parser, if there is no known command.

		:param argv:           The command line arguments to parse, without the program name. If ``None``,
		                       :data:`sys.argv` is parsed.
		:raises ArgumentError: If a command or an argument's value is wrong.
		:raises ArgumentError: If the command line contains arguments no parser knows, and unknown arguments aren't
		                       allowed.
		"""
		try:
			parsed, unknownArguments = self._mainParser.parse_known_args(argv)
			if self._allowUnknownArguments:
				parsed.unknown = unknownArguments
			elif len(unknownArguments) > 0:
				message = f"unrecognized arguments: {' '.join(unknownArguments)}"
				if self._mainParser.exit_on_error:
					self._mainParser.error(message)
				else:
					raise ArgumentError(None, message)
		except ArgumentError as ex:
			# imported here, as a test might have replaced the list
			from sys import argv as commandLine

			arguments = commandLine[1:] if argv is None else argv
			parser =    next((self._subParsers[item] for item in arguments if item in self._subParsers), self._mainParser)
			ex.add_note(parser.format_usage().rstrip())
			raise

		self._RouteToHandler(parsed)

	def _RouteToHandler(self, args: Namespace) -> None:
		"""
		Call the handler method the parsed arguments select.

		The handler is stored as an unbound function, so it is called with the application object as first parameter.

		:param args: The parsed command line arguments.
		"""
		# because func is a function (unbound to an object), it MUST be called with self as a first parameter
		args.func(self, args)

	@readonly
	def MainParser(self) -> ArgumentParser:
		"""
		Read-only property to access the main argument parser (:attr:`_mainParser`).

		:returns: The main argument parser.
		"""
		return self._mainParser

	@readonly
	def AllowUnknownArguments(self) -> bool:
		"""
		Read-only property to access whether unknown arguments are passed to the handler method
		(:attr:`_allowUnknownArguments`).

		:returns: ``True``, if arguments no parser knows are passed to the handler method as list ``unknown``.
		"""
		return self._allowUnknownArguments

	@readonly
	def SubParsers(self) -> dict[str, ArgumentParser]:
		"""
		Read-only property to access the sub-parsers (:attr:`_subParser`).

		:returns: Dictionary of command names and their sub-parsers.
		"""
		return self._subParsers


# String
# StringList
# Path
# PathList
# Delimiter
# ValuedFlag --option=value
# OptionalValued --option --option=foo
# ValuedTuple
